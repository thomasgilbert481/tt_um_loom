"""The Ethernet receiver of ``docs/SEMANTICS.md`` 6.13 (D-037), feature ``"ERX"``.

One shared receive block: it samples RXD (and, with ``OCT = 1``, the three
delayed copies RXD1..RXD3) at both clock edges, recovers the bit phase with a
digital PLL, finds the preamble and the SFD, decodes the Manchester bits,
checks the CRC-32, finds the end of the frame and delivers the frame as
16-bit words through a 4-entry FIFO read by ``CSRR ERX_DATA``, followed by
one end word (6.13.6).  It drives no pad.

This file is a literal transcription of the normative 6.13.2 (the sampler),
6.13.4 (CSRs and status pins), 6.13.5 (every cycle, sample by sample through
``step(v)``, the reference form) and 6.13.6 (end of frame, the FIFO, the CSR
writes).  6.13.5a's closed form is for the RTL and is not used here.  Step 1
of 6.13.5 is sequential ("``<=`` means is set to, for the rules and samples
that follow"), so it mutates ``self`` in the order the text gives; the few
quantities the text fixes at the start of the cycle (``CR``, ``ph0``, the
mode bits, ``RXC(k)``) are taken before any rule runs.  Written from
SEMANTICS only, never from ``src/`` (``docs/VERIFICATION.md``, METH-1).  State
names are those of 6.13.3 in lower case.

Where the text left something open the reading taken is marked ``W-181 Qn``
(the questions are in the W-181 scratch ``QUESTIONS.md``; draft 0.12 writes
the rulings on them into the text).  Brought to draft 0.12 (2026-12-04) by
W-188: the halving of ``RFRQ`` at every lock with ``OCT = 1``, the ``Q_SFD``
hit whatever ``|t|``, the octet counter ``RLEN`` and the end word's bit 8
``LONG``; readings marked ``W-188 Qn`` (W-188 scratch ``QUESTIONS.md``).
"""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

#: Phases (``RPH``), 6.13.3.
Q_OFF, Q_HUNT, Q_SFD, Q_DATA, Q_E1, Q_E2 = range(6)
PHASE_NAMES = ("Q_OFF", "Q_HUNT", "Q_SFD", "Q_DATA", "Q_E1", "Q_E2")

#: CSR numbers, 6.13.4 (also in ``isa/isa.yaml``).
CSR_ERX_CTRL = 0x1B
CSR_ERX_STAT = 0x1C
CSR_ERX_DATA = 0x1D
ERX_CSRS = frozenset((CSR_ERX_CTRL, CSR_ERX_STAT, CSR_ERX_DATA))

#: Status pins, 6.13.4.
PIN_RRDY = 15
PIN_REND = 22

#: Pad bits of ``ui_in`` the block reads (6.13.1): RXD, RXC, RXD1..RXD3.
UI_RXD, UI_RXC, UI_RXD1, UI_RXD2, UI_RXD3 = 0, 1, 2, 3, 7
#: The same five as bits of the 13-bit synchroniser word (pin indices 8..12).
SYNC_RXD, SYNC_RXC, SYNC_RXD1, SYNC_RXD2, SYNC_RXD3 = 8, 9, 10, 11, 12
#: The four falling-edge data inputs, ``i`` = 0, 2, 3, 7 of 6.13.2.
FALL_PADS = (UI_RXD, UI_RXD1, UI_RXD2, UI_RXD3)

CRC32_POLY = 0x04C11DB7
CRC32_INIT = 0xFFFFFFFF
CRC32_RESIDUE = 0xC704DD7B
SFD = 0xD5
FIFO_ENTRIES = 4
NLOCK = 41
RFRQ_MAX = 8191
RLOW_MAX = 8
RQT_HOLDOFF = 16
#: ``RLEN`` saturates here (6.13.3, 6.13.5 part (b)); the end word's ``LONG``
#: is ``RLEN == RLEN_MAX``: more than 1518 whole octets after the SFD (6.13.6).
RLEN_MAX = 1519


class Mode:
    """The mode constants of 6.13.3 for one value of ``OCT``."""

    def __init__(self, spb, pm, pa, pb, ks, kd, nrec, nwalk):
        self.spb, self.pm, self.pa, self.pb = spb, pm, pa, pb
        self.ks, self.kd, self.nrec, self.nwalk = ks, kd, nrec, nwalk


#: ``MODES[OCT]``: the table of 6.13.3 (``PA = PM - SPB/4``, ``PB = PM +
#: SPB/4 - 1``).
MODES = (Mode(8, 4, 2, 5, 1024, 2048, 41, 41),
         Mode(32, 16, 8, 23, 1024, 2048, 9, 33))


def crc32_step(crc: int, v: int) -> int:
    """The update of 6.12.3, which 6.13.5 applies to ``RCRC``."""
    fb = ((crc >> 31) & 1) ^ (v & 1)
    crc = (crc << 1) & 0xFFFFFFFF
    return crc ^ CRC32_POLY if fb else crc


def sgn(value: int) -> int:
    return (value > 0) - (value < 0)


def clamp(value: int, low: int, high: int) -> int:
    return max(low, min(high, value))


def hunt_gear(r: int) -> int:
    """The geared limit ``K`` of ``Q_HUNT`` (6.13.5, phase detector)."""
    if r <= 1:
        return 16
    if r <= 7:
        return 32
    if r <= 15:
        return 64
    if r <= 23:
        return 128
    return 256


def freq_vote(rfrq: int, shift: int) -> int:
    """``f = floor((RFRQ + 2^(S-1)) / 2^S)``: ``RFRQ / 2^S`` rounded, halves up."""
    return (rfrq + (1 << (shift - 1))) >> shift


def midpoint(t: int) -> int:
    """``m``: ``t / 2`` rounded to the nearest integer, halves away from zero."""
    return (t + 1) >> 1 if t >= 0 else -((1 - t) >> 1)


def halve(rfrq: int) -> int:
    """The lock's halving of ``RFRQ`` (draft 0.12, 6.13.5 chain rule):
    ``RFRQ - (RFRQ >>> 1)``, half rounded toward plus infinity (+1 stays 1,
    -1 becomes 0, +8191 becomes 4096, -8191 becomes -4095)."""
    return rfrq - (rfrq >> 1)


def offset_load(dl: int, dh: int) -> int:
    """``dm`` of the offset load (6.13.5, chain rule): the one of ``dl``, ``dh``
    nearer 0, or 0 if either is 0 or they have opposite signs."""
    if dl == 0 or dh == 0 or (dl < 0) != (dh < 0):
        return 0
    return min(dl, dh) if dl > 0 else max(dl, dh)


class Erx:
    """The receiver's global state (6.13.3), its sampler flops (6.13.2) and
    its edge function (6.13.5, 6.13.6)."""

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        """``rst_n``: the reset column of 6.13.3 and the sampler's ``FBi``,
        ``FCi``.  Nothing else resets the block (not ``CTRL.RESET``, not the
        host).  The FIFO entries ``RQ[0..3]`` are not reset; the model keeps
        only the occupied ones, in order, so an empty FIFO reads 0."""
        self.ren = self.oct = self.nocd = self.foff = 0
        self.rph = Q_OFF
        self.rhld = self.rqt = self.rpv = self.rpos = self.rng = 0
        self.rmc = self.rva = self.radj = self.rvote = self.rfrq = 0
        self.rmn = self.rmx = self.rbk = 0
        self.ru0 = self.ru1 = self.rd0 = self.rd1 = self.rup = self.rdn = 0
        self.rdo = self.rwlk = 0
        self.rlow = RLOW_MAX
        self.rev = self.rbit = self.rsfr = self.rsw = self.rwb = 0
        self.roct = self.rcrc = self.rcrcb = self.rovf = self.rcause = 0
        self.rlen = 0                            # draft 0.12; reset by rst_n only
        self.fifo: List[Tuple[int, int]] = []        # (RQE, RQD), head first
        self.ovfl = self.elost = self.falsc = 0
        # 6.13.2: FBi and FCi (i = 0, 2, 3, 7), reset to 0, kept as ui-bit masks.
        self.fb = 0
        self.fc = 0
        #: Diagnostics only (not architectural): the pushes of the last edge.
        self.last_push: Optional[Tuple[int, int]] = None

    # ------------------------------------------------------------ views
    @property
    def mode(self) -> Mode:
        return MODES[self.oct & 1]

    @property
    def rqn(self) -> int:
        return len(self.fifo)

    @property
    def cr(self) -> int:
        """``CR = NOCD | (RLOW < 8)``, the filtered carrier (6.13.5 (a))."""
        return int(bool(self.nocd) or self.rlow < RLOW_MAX)

    @property
    def rrdy(self) -> int:
        return int(bool(self.fifo) and self.fifo[0][0] == 0)

    @property
    def rend(self) -> int:
        return int(bool(self.fifo) and self.fifo[0][0] == 1)

    @property
    def rlck(self) -> int:
        return int(self.rph in (Q_SFD, Q_DATA))

    @property
    def rfrm(self) -> int:
        return int(self.rph == Q_DATA)

    @property
    def ctrl(self) -> int:
        """``ERX_CTRL``: ``{FOFF}`` in bit 4, ``{NOCD, OCT, REN}`` in 2:0."""
        return ((self.foff & 1) << 4) | ((self.nocd & 1) << 2) \
            | ((self.oct & 1) << 1) | (self.ren & 1)

    @property
    def stat(self) -> int:
        """``ERX_STAT``: ``{FALSC, ELOST, OVFL, RCR, RFRM, RLCK, REND, RRDY,
        RQN[2:0]}`` in bits 10:0."""
        return (((self.falsc & 1) << 10) | ((self.elost & 1) << 9)
                | ((self.ovfl & 1) << 8) | (self.cr << 7) | (self.rfrm << 6)
                | (self.rlck << 5) | (self.rend << 4) | (self.rrdy << 3)
                | (self.rqn & 7))

    @property
    def data(self) -> int:
        """``ERX_DATA``: ``RQD`` of the head entry if ``RQN > 0``, else 0."""
        return self.fifo[0][1] & 0xFFFF if self.fifo else 0

    def read(self, csr: int) -> int:
        """The read value of an ERX CSR in this cycle (no pop: the machine
        commits the pop of a ``CSRR ERX_DATA`` at the slot's W edge)."""
        if csr == CSR_ERX_CTRL:
            return self.ctrl
        if csr == CSR_ERX_STAT:
            return self.stat
        if csr == CSR_ERX_DATA:
            return self.data
        return 0

    def phase_name(self) -> str:
        return PHASE_NAMES[self.rph]

    @staticmethod
    def samples(oct_mode: int, sync2: int, fc: int) -> List[int]:
        """The cycle's samples (6.13.2) from the synchroniser's second flops
        ``sync2`` (pin bits 0..12, ``R(k-1)``) and ``FCi`` (``F(k-1)``):
        ``q0 .. q7`` with ``OCT = 1``, ``q3, q7`` with ``OCT = 0``."""
        q3 = (fc >> UI_RXD) & 1
        q7 = (sync2 >> SYNC_RXD) & 1
        if not oct_mode:
            return [q3, q7]
        return [(fc >> UI_RXD3) & 1, (fc >> UI_RXD2) & 1, (fc >> UI_RXD1) & 1,
                q3, (sync2 >> SYNC_RXD3) & 1, (sync2 >> SYNC_RXD2) & 1,
                (sync2 >> SYNC_RXD1) & 1, q7]

    # ------------------------------------------------------------ the edge
    def edge(self, sync2: int, ui_fall: int,
             write: Optional[Tuple[int, int]] = None, pop: bool = False) -> None:
        """Apply one rising edge ``e`` (6.13.5's three steps, then the sampler).

        ``sync2`` is the synchroniser's second-flop word of cycle ``e - 1``
        (pin bits 0..12, so bit 8 is ``R0(e - 2)``); ``ui_fall`` is ``ui_in``
        as sampled at the falling edge inside cycle ``e - 1`` (``Fi(e)``, what
        ``FAi`` holds); ``write`` is ``(csr, value)`` of the ERX write
        committing at ``e``; ``pop`` is a ``CSRR ERX_DATA`` committing at
        ``e`` that saw ``RQN > 0`` in its X cycle (6.13.4).
        """
        q = self.samples(self.oct, sync2, self.fc)
        rxc = (sync2 >> SYNC_RXC) & 1
        self._sets = set()                       # sticky bits set at this edge
        self._push: Optional[Tuple[int, int]] = None
        self._line(q, rxc)                                         # step 1
        csr, value = write if write is not None else (None, 0)
        flush = csr == CSR_ERX_CTRL and bool((value >> 3) & 1)
        self._fifo_edge(pop, flush)                                # step 2
        if csr == CSR_ERX_CTRL:                                    # step 3
            self._ctrl_write(value)
        elif csr == CSR_ERX_STAT:
            for bit, name in ((10, "falsc"), (9, "elost"), (8, "ovfl")):
                if (value >> bit) & 1 and name not in self._sets:
                    setattr(self, name, 0)
        # 6.13.2: FBi <= FAi and FCi <= FBi at every rising edge.
        mask = sum(1 << i for i in FALL_PADS)
        self.fc = self.fb
        self.fb = ui_fall & mask

    def _set(self, name: str) -> None:
        setattr(self, name, 1)
        self._sets.add(name)

    def _push_entry(self, rqe: int, rqd: int) -> None:
        if self._push is not None:
            raise AssertionError("two ERX pushes at one edge (6.13.5 (d))")
        self._push = (rqe & 1, rqd & 0xFFFF)

    # ------------------------------------------------------------ step 1
    def _line(self, q: Sequence[int], rxc: int) -> None:
        """Step 1 of 6.13.5: parts (a) to (d), in order."""
        m = self.mode                             # OCT as in cycle k
        cr = self.cr                              # (a), fixed for step 1
        ph0 = self.rph
        if self.rev != 0 and self.rph in (Q_SFD, Q_DATA):      # (b)
            self._apply_decision()
        self.rev = 0
        self._ran = False                         # "a detector run earlier in this cycle"
        anyx = False
        for v in q:                                              # (c)
            anyx = self._step(v, m, cr) or anyx
        # (d) the cycle rules, in order.
        if self.rph == Q_SFD and not cr:                         # 1
            self._false_start()
        elif self.rph == Q_DATA and not cr:
            self._end_frame(1)
        if ph0 == Q_HUNT and self.rph == Q_HUNT and self.rhld:   # 2
            self.rqt = 0 if anyx else self.rqt + 1
            if self.rqt == RQT_HOLDOFF:
                self.rhld, self.rng, self.rwlk = 0, 0, 0
        if ph0 == Q_E1:                                          # 3
            if self.rwb >= 8:
                self._push_entry(0, self.rsw & 0xFF)
            self.rph = Q_E2
        if ph0 == Q_E2:                                          # 4
            self._push_entry(1, self.end_word())
            if self.ren:
                self._enter_hunt()
            else:
                # RPH <= Q_OFF "and nothing else" (draft 0.12, W-181 Q5).
                self.rph = Q_OFF
        self.rlow = 0 if rxc else min(self.rlow + 1, RLOW_MAX)   # 5

    def end_word(self) -> int:
        """``EW`` of 6.13.6 from the current state: ``DRIB``, ``ONE``,
        ``FCSOK``, ``WLOST``, ``CAUSE`` and (draft 0.12) bit 8 ``LONG =
        (RLEN == 1519)``; bits 15:9 are 0."""
        return ((self.rwb % 8) | (int(self.rwb >= 8) << 3)
                | ((self.roct & self.rcrcb & 1) << 4) | ((self.rovf & 1) << 5)
                | ((self.rcause & 3) << 6) | (int(self.rlen == RLEN_MAX) << 8))

    def _enter_hunt(self) -> None:
        """**Entering ``Q_HUNT``** (6.13.5)."""
        self.rph = Q_HUNT
        self.rhld, self.rqt, self.rng, self.rev = 1, 0, 0, 0
        self.rpos, self.rmc, self.radj, self.rvote, self.rwlk = 0, 0, 0, 0, 0

    def _false_start(self) -> None:
        self._enter_hunt()
        self._set("falsc")

    def _end_frame(self, cause: int) -> None:
        """**End of frame** (6.13.6): ``RCAUSE`` and ``RPH <= Q_E1``."""
        self.rcause = cause & 3
        self.rph = Q_E1

    def _apply_decision(self) -> None:
        """**Applying a decision** (part (b); ``RPH`` is ``Q_SFD`` or ``Q_DATA``)."""
        if self.rev == 2:
            if self.rph == Q_DATA:
                self._end_frame(0)
            else:
                self._false_start()
            return
        b = self.rbit & 1
        if self.rph == Q_SFD:
            self.rsfr = ((b << 7) | (self.rsfr >> 1)) & 0xFF
            if self.rsfr == SFD:
                self.rph = Q_DATA
                self.rcrc = CRC32_INIT
                self.rsw = self.rwb = self.roct = self.rcrcb = 0
                self.rovf = self.rbk = 0
                self.rlen = 0                    # draft 0.12
            return
        old = self.rwb
        self.rsw = (self.rsw & ~(1 << old) | (b << old)) & 0xFFFF
        self.rcrc = crc32_step(self.rcrc, b)
        self.rwb = (old + 1) % 16
        if old in (7, 15):
            self.roct = 1
            self.rcrcb = int(self.rcrc == CRC32_RESIDUE)
            if self.rlen < RLEN_MAX:             # draft 0.12: saturates at 1519
                self.rlen += 1
        if old == 15:
            self._push_entry(0, self.rsw)

    # ------------------------------------------------------------ step(v)
    def _step(self, v: int, m: Mode, cr: int) -> bool:
        """``step(v)`` of 6.13.5 part (c); returns ``cross``."""
        cross = v != self.rpv
        if self.rph in (Q_SFD, Q_DATA) or (self.rph == Q_HUNT and not self.rhld):
            p = self.rpos
            if p == m.pa:                                        # rule 1
                self.rva = v
            hunt = self.rph == Q_HUNT
            if hunt:
                in_window = 1 <= p <= m.spb - 1
            else:
                in_window = m.pa + 1 <= p <= m.pb
            mid = False
            if (cross and in_window and not self.rmc
                    and (not hunt or (cr and not self._ran))):   # rule 2
                mid = True
                self.rmc = 1
                # W-181 Q1: every mid crossing in Q_HUNT counts as "a detector
                # run" for the once-a-cycle rule, r >= NWALK included.
                self._ran = True
                self._detector(v, p - m.pm, self.rng, m)
            if self.rph == Q_HUNT and cross:                     # rule 3
                p = self._chain_rule(v, mid, cr, p, m)
            if self.rph in (Q_SFD, Q_DATA) and p == m.pb:        # rule 4
                if self.rva == v:
                    self.rev = 2
                else:
                    self.rev, self.rbit = 1, v
            if p < m.spb - 1:                                    # rule 5
                self.rpos = p + 1
            else:
                self._cell_end(m)
        self.rpv = v
        return cross

    def _cell_end(self, m: Mode) -> None:
        """Rule 5 at ``p >= SPB - 1``: the break, a walk step, the step."""
        if self.rph == Q_HUNT and self.rmc == 0:
            self.rng, self.rwlk = 0, 0
        if self.radj == 0 and self.rwlk != 0:
            s = sgn(self.rwlk)
            self.radj = s
            self.rwlk -= s
        if self.radj == 1:
            self.rpos, self.radj = m.spb - 1, 0
        elif self.radj == -1:
            self.rpos, self.radj, self.rmc = 1, 0, 0
        else:
            self.rpos, self.rmc = 0, 0

    def _chain_rule(self, v: int, mid: bool, cr: int, p: int, m: Mode) -> int:
        """**Chain rule** (rule 3); returns ``p`` for rules 4 and 5."""
        if not cr:
            self.rng, self.rwlk = 0, 0
            return p
        if self.rng == 0 or not mid:                             # chain start
            self.rng, self.rmc, self.radj, self.rvote, self.rwlk = 1, 1, 0, 0, 0
            self.rva = (~v) & 1
            return m.pm
        self.rng += 1
        if self.rng == NLOCK:                                    # lock
            self.rph = Q_SFD
            self.rsfr = 0
            self.rbk = 0
            if self.oct:
                # Draft 0.12, the halving: RFRQ - (RFRQ >>> 1), ceil(RFRQ / 2).
                # With OCT = 0 RFRQ keeps its value.  A CSR write at this edge
                # that changes OCT or writes FOFF = 1 clears it after (step 3).
                self.rfrq = halve(self.rfrq)
                dm = offset_load(self.ru0 - self.rd0, self.ru1 - self.rd1)
                self.rdo = 16 * clamp(dm, -14, 14)               # offset load
        return p

    # ------------------------------------------------------------ detectors
    def _vote(self, vs: int, k: int) -> None:
        """The three cases of the vote (6.13.5, phase detector)."""
        if vs >= k:
            self.radj = 1
            self.rvote = min(vs - k, k - 1)
        elif vs <= -k:
            self.radj = -1
            self.rvote = max(vs + k, 1 - k)
        else:
            self.rvote = vs

    def _detector(self, v: int, err: int, r: int, m: Mode) -> None:
        """The **phase detector** of rule 2, with ``r`` = ``RNG`` before rule 3."""
        if self.rph == Q_HUNT and r >= m.nrec:
            self._midrange(v, err, r, m)
            return
        if self.rph != Q_HUNT and self.oct:
            self._block(v, err, m)
            return
        if self.rph == Q_HUNT:
            k, f = hunt_gear(r), 0
        elif self.rph == Q_SFD:
            k, f = m.ks, freq_vote(self.rfrq, 9)
        else:
            k, f = m.kd, freq_vote(self.rfrq, 8)
        self._vote(self.rvote + 16 * err + f, k)
        if self.rph == Q_DATA and not self.oct and not self.foff:
            self.rfrq = clamp(self.rfrq + err, -RFRQ_MAX, RFRQ_MAX)

    def _pair(self, up: int, err: int, fresh: bool) -> None:
        """The pair of direction ``up`` becomes ``err, err`` if ``fresh``, else
        the min and max of the pair with ``err``; the other pair is unchanged."""
        if up:
            self.ru0, self.ru1 = ((err, err) if fresh else
                                  (min(self.ru0, err), max(self.ru1, err)))
        else:
            self.rd0, self.rd1 = ((err, err) if fresh else
                                  (min(self.rd0, err), max(self.rd1, err)))

    def _midrange(self, v: int, err: int, r: int, m: Mode) -> None:
        """**Midrange lock** (rule 2 in ``Q_HUNT`` with ``r >= NREC``)."""
        if r == m.nrec:
            self.rmn = self.rmx = err
        elif r < m.nwalk:
            self.rmn, self.rmx = min(self.rmn, err), max(self.rmx, err)
        if m.nrec <= r < m.nwalk:
            up = v & 1
            if r == m.nrec:
                self.rup, self.rdn = up, 1 - up
                self._pair(up, err, True)
            else:
                flag = self.rup if up else self.rdn
                self.rup, self.rdn = self.rup | up, self.rdn | (1 - up)
                self._pair(up, err, not flag)
        if r == m.nwalk - 1:
            self.rwlk = midpoint(self.rmn + self.rmx)

    def _block(self, v: int, err: int, m: Mode) -> None:
        """**Block detectors** (rule 2 in ``Q_SFD`` and ``Q_DATA`` with ``OCT = 1``)."""
        data = self.rph == Q_DATA
        f_before = self.rfrq                     # F: RFRQ before the run
        blen = 16 if data else 8                 # B
        up = v & 1
        if data:
            flag = self.rup if up else self.rdn
            self._pair(up, err, self.rbk == 0 or not flag)
        if self.rbk == 0:
            self.rmn = self.rmx = err
            if data:
                self.rup, self.rdn = up, 1 - up
        else:
            self.rmn, self.rmx = min(self.rmn, err), max(self.rmx, err)
            if data:
                self.rup, self.rdn = self.rup | up, self.rdn | (1 - up)
        self.rbk = (self.rbk + 1) % blen
        d, hit, t = 0, False, 0
        if self.rbk == 0:                                        # a block end
            # (6.13.5's form; CF-3's RBK == B - 1 before the run agrees on
            # ERX-10's states, which draft 0.12 now says: W-181 Q6.)
            t = self.rmn + self.rmx
            if data:
                if self.rup and self.rdn:
                    tu, td = self.ru0 + self.ru1, self.rd0 + self.rd1
                    self.rdo += (8 * (tu - td) - self.rdo + 8) >> 4
                else:
                    dc = (self.rdo + 8) >> 4
                    if self.rup:
                        t -= dc
                    if self.rdn:
                        t += dc
                d = 256 * t
                if not self.foff:
                    self.rfrq = clamp(f_before + 64 * t, -RFRQ_MAX, RFRQ_MAX)
            elif abs(t) <= 6:                    # Q_SFD: the clip, d only
                d = 256 * t
            # Draft 0.12 (sfdnc): the hit in both phases and whatever |t|; a
            # Q_SFD block with |t| > 6 has d = 0 but is a hit if it touched
            # the window edge it leans toward.
            hit = ((t > 0 and self.rmx == m.pb - m.pm)
                   or (t < 0 and self.rmn == m.pa + 1 - m.pm))
        if hit:
            self.radj = sgn(t)
            self.rvote = 0
        else:
            shift, k = (8, m.kd) if data else (9, m.ks)
            self._vote(self.rvote + d + freq_vote(f_before, shift), k)

    # ------------------------------------------------------------ steps 2, 3
    def _fifo_edge(self, pop: bool, flush: bool) -> None:
        """Step 2 (6.13.6): this edge's push, the pop and ``FLUSH``."""
        n = len(self.fifo)
        push = self._push
        accepted = False
        if push is not None:
            accepted = n < (3 if push[0] == 0 else FIFO_ENTRIES)
            if not accepted:
                if push[0] == 0:
                    self._set("ovfl")
                    self.rovf = 1
                else:
                    self._set("elost")
        if flush:
            self.fifo = []
        elif pop and n > 0:
            self.fifo.pop(0)
        if accepted:
            self.fifo.append(push)
        self.last_push = push

    def _ctrl_write(self, w: int) -> None:
        """Step 3: an ``ERX_CTRL`` write of ``w`` (6.13.6)."""
        old_oct = self.oct
        self.ren, self.oct = w & 1, (w >> 1) & 1
        self.nocd, self.foff = (w >> 2) & 1, (w >> 4) & 1
        if self.oct != old_oct or self.foff:
            self.rfrq = 0
        if self.oct != old_oct:
            self.rdo = 0
        if self.rph == Q_DATA:
            self._end_frame(2)
        elif self.rph in (Q_E1, Q_E2):
            pass                       # the end sequence completes, then reads REN
        elif self.ren:
            self._enter_hunt()
        else:
            # "the writes of Entering Q_HUNT with RPH <= Q_OFF in place of
            # Q_HUNT": the seven clears and RHLD <= 1, RQT <= 0 (draft 0.12).
            self._enter_hunt()
            self.rph = Q_OFF
        # Not cleared here: the FIFO (unless FLUSH), the sticky bits, RLOW,
        # RPV, RLEN, RFRQ and RDO except as above (a lock's halving and
        # offset load at this edge stand unless cleared above).
