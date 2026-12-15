"""The Ethernet receiver on the golden model: ``docs/SEMANTICS.md`` 6.13
(D-037), feature ``"ERX"``.

Expected values come from the text and from IEEE 802.3, never from the
model.  Frames are built here from 802.3 (clause 3.2: seven octets 0x55 and
the SFD 0xD5, the data, the FCS ``zlib.crc32`` sent low octet first; clause
3.3 / 7.3.1.1 bit order, LSB first; a bit ``v`` is ``~v`` then ``v`` on the
line, 6.12.3) and driven onto the pads at both clock edges as the harness of
6.13.10 would: at 40 MHz a bit is 4 clocks, so the line is described in units
of an eighth of a clock (3.125 ns) and the eight samples of cycle ``k`` are the
line at the eight such points before rising edge ``k - 1`` (6.13.2's table,
nominal taps and 50 % duty).  The FIFO words follow from the octets (6.13.5:
``RSW[RWB] <= b`` from bit 0, so a word is ``{B1, B0}``), the end word from
6.13.6's table, and cycle-exact facts from 6.13.4 to 6.13.6 on states set up
directly (the state is the model's, the expected next state is the text's).
"""

import random
import zlib

import pytest

from tools.loomisa import load
from tools.loomsim import Machine
from tools.loomsim import erx as E

ISA = load()
CSR = ISA.csr_by_name
CTRL, STAT, DATA = (CSR[n] for n in ("ERX_CTRL", "ERX_STAT", "ERX_DATA"))
ERX = ("ERX",)
REN, OCT, NOCD, FLUSH, FOFF = 1, 2, 4, 8, 16
# ERX_STAT bits (6.13.4).
S_RRDY, S_REND, S_RLCK, S_RFRM, S_RCR = 8, 16, 32, 64, 128
S_OVFL, S_ELOST, S_FALSC = 256, 512, 1024

UNITS = 8                 # line units (3.125 ns) a clock
HALF = 16                 # units a half bit at 10 Mb/s and 40 MHz (2 clocks)


# --------------------------------------------------------- 802.3 frames
def octet_bits(data):
    """The bits of ``data`` on the wire, each octet LSB first."""
    return [(b >> i) & 1 for b in data for i in range(8)]


def with_fcs(payload):
    """``payload`` followed by its FCS, ``zlib.crc32`` low octet first."""
    crc = zlib.crc32(bytes(payload))
    return bytes(payload) + bytes((crc >> (8 * i)) & 0xFF for i in range(4))


def frame_line_bits(octets, preamble=7):
    """Preamble octets 0x55, the SFD 0xD5, then ``octets``: bits in line order."""
    return octet_bits(bytes([0x55] * preamble) + b"\xd5" + bytes(octets))


def words_of(octets):
    """The FIFO data words of a frame of ``octets`` (6.13.6): ``{B1, B0}``
    pairs, a last odd octet alone in bits 7:0."""
    out = []
    for i in range(0, len(octets), 2):
        pair = octets[i:i + 2]
        out.append(pair[0] | ((pair[1] << 8) if len(pair) == 2 else 0))
    return out


def end_word(drib=0, one=0, fcsok=0, wlost=0, cause=0, long=0):
    """``EW`` of 6.13.6: ``{LONG, CAUSE[7:6], WLOST, FCSOK, ONE, DRIB[2:0]}``
    (``LONG`` in bit 8 since draft 0.12, bits 15:9 zero)."""
    return ((drib & 7) | (one << 3) | (fcsok << 4) | (wlost << 5)
            | (cause << 6) | (long << 8))


class Line:
    """A Manchester line: ``bits`` from line time ``start`` (in units), each
    half bit ``HALF * scale`` units, ``before`` and ``after`` the idle levels.
    ``carrier`` is RXC: 1 from ``start`` to the end of the bits plus
    ``tail`` units, unless overridden by ``rxc``."""

    def __init__(self, bits, start=400, scale=1.0, before=0, after=1,
                 tail=64, rxc=None, tpidl=None, halves=None):
        self.halves = halves if halves is not None else             [h for v in bits for h in ((~v) & 1, v)]
        self.start, self.scale = start, scale
        self.before, self.after, self.tail, self.rxc = before, after, tail, rxc
        self.tpidl = tpidl
        self.end = start + len(self.halves) * HALF * scale

    def level(self, t):
        if t < self.start:
            return self.before
        i = int((t - self.start) // (HALF * self.scale))
        if i < len(self.halves):
            return self.halves[i]
        if self.tpidl is not None:              # TP_IDL high, then idle low
            return int(t < self.end + self.tpidl)
        return self.after

    def carrier(self, t):
        if self.rxc is not None:
            return self.rxc(t)
        return int(self.start <= t < self.end + self.tail)


def drive(machine, line):
    """Pads for the edge that ends the coming cycle ``c`` (at line time
    ``T = 8 (c + 1)``): ``ui[0]`` RXD, ``ui[1]`` RXC, ``ui[2,3,7]`` the taps
    one, two and three units late, at the rising edge and at the falling
    edge four units earlier (6.13.1, 6.13.2)."""
    t = UNITS * (machine.cycle + 1)

    def taps(u):
        return (line.level(u) | (line.level(u - 1) << 2)
                | (line.level(u - 2) << 3) | (line.level(u - 3) << 7))
    machine.set_pad_inputs(ui_in=taps(t) | (line.carrier(t) << 1),
                           ui_fall=taps(t - UNITS // 2))


# ------------------------------------------------------------ the owner
#: Thread 0: write ERX_CTRL from r1, then read every word: ``pin_in(15)``
#: (RRDY) to a data read at 4, ``pin_in(22)`` (REND) to an end read at 6.
READER = [("CSRW", dict(csr=CTRL, ra=1)),
          ("JP", dict(pin=E.PIN_RRDY, val=1, rel=2)),
          ("JP", dict(pin=E.PIN_REND, val=1, rel=3)),
          ("JMP", dict(abs=1)),
          ("CSRR", dict(rd=2, csr=DATA)),
          ("JMP", dict(abs=1)),
          ("CSRR", dict(rd=3, csr=DATA)),
          ("JMP", dict(abs=1))]
PC_DATA, PC_END = 4, 6


def machine(program=READER, features=ERX, regs=None, run=1):
    image = {i: ISA.encode(n, **o) for i, (n, o) in enumerate(program)}
    m = Machine(image, features=features, isa=ISA)
    for name, value in (regs or {}).items():
        m.host_write_debug(0, name, value)
    if run:
        m.host_set_run(1)
    return m


def receive(line, ctrl, cycles=None, m=None):
    """Run the reader against ``line``; returns the machine, the data words
    and the end words read, in order, as ``(pc, value)``."""
    if m is None:
        m = machine(regs={"r1": ctrl})
    if cycles is None:
        cycles = int(line.end * 1.01) // UNITS + 200
    reads = []
    for _ in range(cycles):
        drive(m, line)
        record = m.step_cycle()
        if record is not None and record.mnemonic == "CSRR":
            reads.append((record.pc, record.val))
    return m, reads


def split(reads):
    """The reads as frames: ``[(data words, end word), ...]``."""
    frames, words = [], []
    for pc, value in reads:
        if pc == PC_DATA:
            words.append(value)
        else:
            frames.append((words, value))
            words = []
    assert not words, "data words after the last end word"
    return frames


def idle(m, cycles, ui=0, ui_fall=None):
    for _ in range(cycles):
        m.set_pad_inputs(ui_in=ui, ui_fall=ui if ui_fall is None else ui_fall)
        m.step_cycle()


def csr_program(*steps):
    """A straight-line program of ``(mnemonic, ops)`` steps ending in HALT."""
    return list(steps) + [("HALT", {})]


def run_records(m, cycles):
    out = []
    for _ in range(cycles):
        record = m.step_cycle()
        if record is not None:
            out.append(record)
    return out


# ------------------------------------------------- build, reset, CSR bits
def test_caps_and_version_with_the_receiver():
    """Section 5: 0x9EBA with the receiver (the 512-word M2 build with slices
    A and B, the serializer and the receiver); 6.13: VERSION reads 6."""
    full = ("FIFO", "BE", "BEENC", "DMEM", "SETPD", "ETX", "ERX")
    m = Machine(features=full, imem_words=512, fifo_depth=4, isa=ISA)
    assert m.caps == 0x9EBA
    assert m.host_read_ctrl("CAPS") == 0x9EBA
    assert m.host_read_ctrl("VERSION") == 6
    m = Machine(features=ERX, isa=ISA)
    assert m.caps & (1 << 11)
    assert m.host_read_ctrl("VERSION") == 6
    assert not Machine(features=("ETX",), isa=ISA).caps & (1 << 11)


def test_reset_values():
    """6.13.3/6.13.4: ERX_CTRL and ERX_STAT read 0 after reset, the FIFO is
    empty (ERX_DATA 0), pins 15 and 22 read 0, RLOW is 8 so RCR is 0."""
    m = machine(run=0)
    e = m.erx
    assert (e.ctrl, e.stat, e.data, e.rqn) == (0, 0, 0, 0)
    assert e.rph == E.Q_OFF and e.rlow == 8 and e.cr == 0
    assert (m.pin_in(15), m.pin_in(22)) == (0, 0)
    program = csr_program(("CSRR", dict(rd=1, csr=CTRL)),
                          ("CSRR", dict(rd=2, csr=STAT)),
                          ("CSRR", dict(rd=3, csr=DATA)),
                          ("IN", dict(rd=4)))
    m = machine(program, regs={})
    m.host_write_debug(0, "INGRP", (8 << 5) | 15)       # pins 15 .. 22
    vals = [r.val for r in run_records(m, 40) if r.we]
    assert vals == [0, 0, 0, 0]


@pytest.mark.parametrize("features", [(), ("ETX",), ("FIFO", "BE", "ETX")])
def test_unbuilt_receiver_reads_zero(features):
    """6.6/6.13: without ERX the CSRs read 0, writes are ignored, no BADOP,
    and pin_in(15), pin_in(22) read 0, whatever the pads do."""
    program = csr_program(("CSRW", dict(csr=CTRL, ra=1)),
                          ("CSRW", dict(csr=STAT, ra=1)),
                          ("CSRR", dict(rd=2, csr=CTRL)),
                          ("CSRR", dict(rd=3, csr=STAT)),
                          ("CSRR", dict(rd=4, csr=DATA)),
                          ("IN", dict(rd=5)))
    m = machine(program, features=features, regs={"r1": 0xFFFF})
    m.host_write_debug(0, "INGRP", (8 << 5) | 15)
    vals = []
    for _ in range(60):
        m.set_pad_inputs(ui_in=0x8F, ui_fall=0x8F)
        r = m.step_cycle()
        if r is not None and r.we:
            vals.append(r.val)
    assert vals == [0, 0, 0, 0]
    assert m.badop == 0
    assert m.erx.rph == E.Q_OFF and m.erx.ren == 0


# ------------------------------------------- the block alone, edge by edge
def block(**state):
    """An :class:`Erx` with ``state`` set by name (``fifo`` as ``(RQE, RQD)``)."""
    b = E.Erx()
    for name, value in state.items():
        setattr(b, name, value)
    return b


def edge(b, write=None, pop=False, sync2=0, fall=0):
    b.edge(sync2, fall, write, pop)
    return b


def test_ctrl_bits_and_flush_read_zero():
    """6.13.4: bits 4 and 2:0 stored, bit 3 (FLUSH) reads 0; REN enters
    Q_HUNT with its hold-off, REN = 0 leaves the block in Q_OFF."""
    b = edge(block(), (CTRL, 0xFFFF))
    assert b.ctrl == 0x17
    assert (b.ren, b.oct, b.nocd, b.foff) == (1, 1, 1, 1)
    assert b.rph == E.Q_HUNT and b.rhld == 1 and b.rqt == 0
    for value in (REN, OCT, NOCD, FOFF):
        assert edge(block(), (CTRL, value)).ctrl == value
    b = edge(b, (CTRL, OCT | NOCD))
    assert b.ctrl == OCT | NOCD and b.rph == E.Q_OFF


def test_stat_bits_and_write_one_to_clear():
    """6.13.4: ERX_STAT {FALSC, ELOST, OVFL, RCR, RFRM, RLCK, REND, RRDY,
    RQN}; bits 10:8 written as 1 clear the sticky bits, the rest ignored."""
    b = block(falsc=1, elost=1, ovfl=1, rlow=0, rph=E.Q_DATA,
              fifo=[(0, 0x1234), (1, 0x10)])
    assert b.stat == (S_FALSC | S_ELOST | S_OVFL | S_RCR | S_RFRM | S_RLCK
                      | S_RRDY | 2)
    assert b.data == 0x1234
    edge(b, (STAT, 0x00FF))                 # bits 7:0 ignored
    assert b.stat & 0x700 == 0x700 and b.rqn == 2
    edge(b, (STAT, S_OVFL))
    assert (b.falsc, b.elost, b.ovfl) == (1, 1, 0)
    edge(b, (STAT, S_FALSC | S_ELOST))
    assert (b.falsc, b.elost, b.ovfl) == (0, 0, 0)
    b = block(rph=E.Q_SFD, fifo=[(1, 0x55)])
    assert b.stat & (S_RLCK | S_RFRM | S_REND | S_RRDY | 7) == S_RLCK | S_REND | 1
    b = edge(block(), (DATA, 0xFFFF))       # ERX_DATA ignores writes
    assert b.stat == 0 and b.ctrl == 0


def test_sticky_set_wins_over_clear():
    """6.13.6: a sticky bit whose set condition occurs at the clearing edge
    is 1 after it: FALSC at a false start (carrier lost in Q_SFD), OVFL at a
    refused data push, ELOST at a refused end push."""
    b = block(rph=E.Q_SFD, ren=1, rlow=8)          # CR == 0: cycle rule 1
    edge(b, (STAT, 0x700))
    assert b.falsc == 1 and b.rph == E.Q_HUNT
    full3 = [(0, 1), (0, 2), (0, 3)]
    b = block(rph=E.Q_DATA, nocd=1, rev=1, rbit=1, rwb=15, fifo=list(full3))
    edge(b, (STAT, 0x700))
    assert b.ovfl == 1 and b.rovf == 1 and b.rqn == 3
    b = block(rph=E.Q_E2, fifo=full3 + [(1, 0)])
    edge(b, (STAT, 0x700))
    assert b.elost == 1 and b.rqn == 4
    b = block(rph=E.Q_E2, fifo=list(full3), ovfl=1)
    edge(b, (STAT, 0x700))                  # a push accepted: OVFL clears
    assert (b.ovfl, b.elost, b.rqn) == (0, 0, 4)


def test_fifo_acceptance_pop_and_flush():
    """6.13.6: a data push is accepted iff RQN < 3 and an end push iff
    RQN < 4, decided from RQN before the edge whatever the pop or FLUSH do;
    FLUSH empties first, a pop at its edge does nothing, a push lands after."""
    three = [(0, 1), (0, 2), (0, 3)]
    b = block(rph=E.Q_DATA, nocd=1, rev=1, rbit=0, rwb=15, rsw=0x7FFF,
              fifo=list(three))
    edge(b, pop=True)                       # n = 3: refused although popped
    assert b.fifo == [(0, 2), (0, 3)] and b.ovfl == 1
    b = block(rph=E.Q_E2, fifo=list(three))
    edge(b, pop=True)                       # end push at n = 3: accepted
    assert b.fifo == [(0, 2), (0, 3), (1, 0)]
    b = block(rph=E.Q_E2, ren=1, rwb=8, roct=1, rcrcb=1, fifo=list(three))
    edge(b, (CTRL, REN | FLUSH))
    assert b.fifo == [(1, end_word(one=1, fcsok=1))]
    b = block(fifo=list(three))
    edge(b, (CTRL, FLUSH))
    assert b.fifo == [] and b.rph == E.Q_OFF
    b = block(fifo=[])
    edge(b, pop=True)
    assert b.fifo == [] and b.stat == 0
    b = block(rph=E.Q_DATA, nocd=1, rev=1, rbit=1, rwb=15, rsw=0x0001,
              fifo=[(0, 9)])
    edge(b, pop=True)                       # pop and push at one edge
    assert b.fifo == [(0, 0x8001)]


def test_ctrl_write_restarts_the_receiver():
    """6.13.6: a write in Q_DATA ends the frame (CAUSE 2) and the end
    sequence runs (one-byte word, end word, then Q_HUNT or Q_OFF by the new
    REN); in Q_SFD or Q_HUNT it re-enters Q_HUNT with no FALSC; in Q_E1 and
    Q_E2 the phase is unchanged."""
    b = block(rph=E.Q_DATA, nocd=1, ren=1, rwb=9, rsw=0x01A5, roct=1, rcrcb=1)
    edge(b, (CTRL, NOCD))                   # REN = 0 from here
    assert b.rph == E.Q_E1 and b.rcause == 2
    edge(b)
    assert b.rph == E.Q_E2 and b.fifo == [(0, 0xA5)]
    edge(b)
    assert b.rph == E.Q_OFF
    assert b.fifo[-1] == (1, end_word(drib=1, one=1, fcsok=1, cause=2))
    b = block(rph=E.Q_SFD, ren=1, nocd=1, rng=41, rpos=7, rmc=1, radj=1,
              rvote=300, rwlk=3, rev=1)
    edge(b, (CTRL, REN | NOCD))
    assert b.rph == E.Q_HUNT and b.falsc == 0 and b.rhld == 1
    assert (b.rng, b.rpos, b.rmc, b.radj, b.rvote, b.rwlk, b.rev) == (0,) * 7
    b = block(rph=E.Q_E1, ren=1, nocd=1)
    edge(b, (CTRL, NOCD))
    assert b.rph == E.Q_E2 and b.ren == 0
    edge(b)
    assert b.rph == E.Q_OFF                 # the end sequence read the new REN


def test_ctrl_write_frequency_and_offset_clears():
    """6.13.6: RFRQ is cleared by a write that changes OCT or writes FOFF = 1,
    RDO only by one that changes OCT; otherwise both are kept."""
    cases = [(0, REN, 500, 48), (0, REN | OCT, 0, 0), (0, REN | FOFF, 0, 48),
             (1, REN | OCT, 500, 48), (1, REN, 0, 0), (1, REN | OCT | FOFF, 0, 48)]
    for oct_mode, value, rfrq, rdo in cases:
        b = edge(block(oct=oct_mode, rfrq=500, rdo=48), (CTRL, value))
        assert (b.rfrq, b.rdo) == (rfrq, rdo), (oct_mode, value)


def test_csrr_pops_at_its_commit_edge():
    """6.13.4: a CSRR ERX_DATA in X cycle x reads the head in cycle x and,
    since RQN > 0 was visible, removes it at edge x + 2; on an empty FIFO it
    reads 0 and pops nothing."""
    program = csr_program(("CSRR", dict(rd=1, csr=DATA)),
                          ("CSRR", dict(rd=2, csr=DATA)),
                          ("CSRR", dict(rd=3, csr=DATA)))
    m = machine(program)
    m.erx.fifo = [(0, 0xBEEF), (1, 0x0010)]
    seen = {}
    for _ in range(40):
        seen[m.cycle] = m.erx.rqn
        r = m.step_cycle()
        if r is not None and r.we:
            seen[("x", r.rd)] = r.x_cycle
            seen[("v", r.rd)] = r.val
    assert [seen[("v", rd)] for rd in (1, 2, 3)] == [0xBEEF, 0x0010, 0]
    x1, x2, x3 = (seen[("x", rd)] for rd in (1, 2, 3))
    assert seen[x1 + 1] == 2 and seen[x1 + 2] == 1
    assert seen[x2 + 1] == 1 and seen[x2 + 2] == 0
    assert seen[x3 + 2] == 0 and m.erx.stat == 0


def test_status_pins_15_and_22():
    """6.13.4: pin_in(15) = RRDY, pin_in(22) = REND, as visible in the cycle,
    through IN and JP; PIN_IN (CSR 0x13) keeps bits 15:13 at 0."""
    m = machine(csr_program(("IN", dict(rd=1)),
                            ("CSRR", dict(rd=2, csr=CSR["PIN_IN"]))), run=0)
    m.host_write_debug(0, "INGRP", (8 << 5) | 15)
    m.erx.fifo = [(0, 1)]
    m.host_set_run(1)
    assert [r.val for r in run_records(m, 30) if r.we] == [0x01, 0]
    m = machine(csr_program(("IN", dict(rd=1))), run=0)
    m.host_write_debug(0, "INGRP", (8 << 5) | 15)
    m.erx.fifo = [(1, 0x10)]
    m.host_set_run(1)
    assert [r.val for r in run_records(m, 30) if r.we] == [0x80]
    assert (m.pin_in(15), m.pin_in(22)) == (0, 1)


class Train:
    """Several :class:`Line` frames one after another on one pair."""

    def __init__(self, lines):
        self.lines = lines
        self.end = lines[-1].end

    def level(self, t):
        current = self.lines[0]
        for line in self.lines:
            if line.start <= t:
                current = line
        return current.level(t)

    def carrier(self, t):
        return int(any(line.carrier(t) for line in self.lines))


# --------------------------------------------- timing from the text alone
def cycle_of(t):
    """The cycle whose samples include line time ``t`` (in units): cycle
    ``k`` holds the samples at ``8 (k - 1) - 7 .. 8 (k - 1)`` (6.13.2)."""
    return (t + 7) // UNITS + 1


def mid(line, j):
    """Line time of bit ``j``'s mid-bit transition (scale 1)."""
    return line.start + 2 * HALF * j + HALF


def decision_offset(oct_mode):
    """Units from a cell's mid sample to its decision sample ``PB``: one
    sample (4 units) at ``OCT = 0``, ``PB - PM = 7`` samples of 1 unit at 1."""
    return 7 if oct_mode else 4


def acts_at(line, j, oct_mode):
    """The edge at which the decision of cell ``j`` acts: it is recorded in
    the cycle holding its ``PB`` sample and applied two edges later (6.13.5)."""
    return cycle_of(mid(line, j) + decision_offset(oct_mode)) + 2


def writer(ctrl):
    """Thread 0 writes ERX_CTRL once and halts; the block runs on its own."""
    return machine(csr_program(("CSRW", dict(csr=CTRL, ra=1))),
                   regs={"r1": ctrl})


def trace(m, line, cycles):
    """``(rlck, rfrm, rqn, rph)`` of every cycle, indexed by cycle number."""
    out = []
    for _ in range(cycles):
        e = m.erx
        out.append((e.rlck, e.rfrm, e.rqn, e.rph))
        drive(m, line)
        m.step_cycle()
    return out


def first(series, predicate):
    return next(k for k, v in enumerate(series) if predicate(v))


# ------------------------------------------------ frames on a clean line
@pytest.mark.parametrize("oct_mode", [0, 1])
def test_lock_sfd_words_and_end_cycle_exact(oct_mode):
    """A clean preamble locks at its 41st mid crossing (NLOCK, 6.13.5: the
    first starts the chain), the SFD is found when the decision of bit 63
    acts, each word is pushed when its 16th bit's decision acts, and the
    missing transition after the FCS ends the frame: Q_E1 at that edge, the
    end word one edge after Q_E2 (6.13.5 "Timing that follows")."""
    octets = with_fcs(b"\x12\x34")
    line = Line(frame_line_bits(octets))
    m = writer(REN | NOCD | (OCT if oct_mode else 0))
    tr = trace(m, line, cycle_of(int(line.end)) + 40)
    lock = cycle_of(mid(line, 40)) + 1
    assert first(tr, lambda s: s[0]) == lock
    assert tr[lock][3] == E.Q_SFD
    assert first(tr, lambda s: s[1]) == acts_at(line, 63, oct_mode)
    for w in range(3):
        e = acts_at(line, 64 + 16 * w + 15, oct_mode)
        assert (tr[e - 1][2], tr[e][2]) == (w, w + 1), w
    k = acts_at(line, 64 + 8 * len(octets), oct_mode)
    assert [s[3] for s in tr[k - 1:k + 3]] == [E.Q_DATA, E.Q_E1, E.Q_E2, E.Q_HUNT]
    assert [s[2] for s in tr[k:k + 3]] == [3, 3, 4]
    assert m.erx.fifo == ([(0, w) for w in words_of(octets)]
                          + [(1, end_word(fcsok=1))])
    assert m.erx.stat & 0x700 == 0


def payload(n, seed):
    rng = random.Random(seed)
    return bytes(rng.randrange(256) for _ in range(n))


@pytest.mark.parametrize("oct_mode", [0, 1])
@pytest.mark.parametrize("size", [64, 1518, 1519, 2000])
def test_frames_read_word_by_word(size, oct_mode):
    """A 64-octet frame, a maximum-length 1518-octet one (802.3's largest
    untagged frame, 4.4.2), a 1519-octet one and a 2000-octet one are read
    through the FIFO by the owner's loop: every octet in order, two a word,
    then the end word with FCSOK.  Draft 0.12: delivery is unchanged, and
    the end word's LONG is 1 exactly for more than 1518 octets after the
    SFD (6.13.6)."""
    octets = with_fcs(payload(size - 4, size + oct_mode))
    line = Line(frame_line_bits(octets), tpidl=96)
    m, reads = receive(line, REN | NOCD | (OCT if oct_mode else 0))
    assert split(reads) == [(words_of(octets),
                             end_word(one=size % 2, fcsok=1,
                                      long=int(size > 1518)))]
    assert m.erx.stat & 0x700 == 0 and m.erx.rph == E.Q_HUNT


@pytest.mark.parametrize("oct_mode", [0, 1])
def test_bad_crc_and_odd_lengths(oct_mode):
    """FCSOK is the residue at the last octet boundary (6.13.6): a flipped
    data bit clears it; dribble bits after the FCS are dropped (DRIB) and keep
    it; an odd octet count gives ONE and its octet alone in bits 7:0."""
    ctrl = REN | NOCD | (OCT if oct_mode else 0)
    good = with_fcs(payload(60, 7))
    bad = bytes([good[0] ^ 0x08]) + good[1:]
    m, reads = receive(Line(frame_line_bits(bad)), ctrl)
    assert split(reads) == [(words_of(bad), end_word())]
    odd = with_fcs(payload(61, 8))
    m, reads = receive(Line(frame_line_bits(odd)), ctrl)
    assert split(reads) == [(words_of(odd), end_word(one=1, fcsok=1))]
    for octs, extra in ((good, [1, 0, 1]), (odd, [0, 0, 1, 1, 0, 1, 0])):
        bits = frame_line_bits(octs) + extra
        m, reads = receive(Line(bits), ctrl)
        assert split(reads) == [(words_of(octs),
                                 end_word(drib=len(extra), one=len(octs) % 2,
                                          fcsok=1))]


# ------------------------------------------- overflow, carrier, false starts
def test_fifo_overflow_and_lost_end_word():
    """Nobody reads (a halted owner, 6.13.8): a 7-octet frame fills three
    entries, its one-byte last word is refused (OVFL, and WLOST in its end
    word, which still fits); the next frame finds four entries, so its data
    words and its end word are refused (OVFL, ELOST)."""
    first_frame = with_fcs(b"abc")
    one = Line(frame_line_bits(first_frame), tpidl=96)
    two = Line(frame_line_bits(with_fcs(b"wxyz")), start=int(one.end) + 2000,
               tpidl=96)
    m = writer(REN | NOCD)
    for _ in range(int(one.end) // UNITS + 100):
        drive(m, one)
        m.step_cycle()
    expected = [(0, w) for w in words_of(first_frame)[:3]]
    expected.append((1, end_word(one=1, fcsok=1, wlost=1)))
    assert m.erx.fifo == expected
    assert m.erx.stat & 0x700 == S_OVFL
    train = Train([one, two])
    for _ in range(int(two.end) // UNITS + 100 - m.cycle):
        drive(m, train)
        m.step_cycle()
    assert m.erx.fifo == expected
    assert m.erx.stat & 0x700 == S_OVFL | S_ELOST


@pytest.mark.parametrize("oct_mode", [0, 1])
def test_carrier_lost_in_data(oct_mode):
    """RXC low from rising edge ``e0`` on: RXC(k) is 0 from cycle e0 + 1,
    RLOW reaches 8 at edge e0 + 9, so CR is 0 in cycle e0 + 9 and cycle rule 1
    ends the frame at edge e0 + 10 (CAUSE 1).  Decisions acting at that edge
    or before are delivered; the end word says how many bits (DRIB, ONE)."""
    octets = with_fcs(payload(60, 3))
    line0 = Line(frame_line_bits(octets))
    e0 = cycle_of(mid(line0, 64 + 8 * 21 + 3))         # mid-octet in word 10
    line = Line(frame_line_bits(octets),
                rxc=lambda t: int(line0.start - 64 <= t < UNITS * e0))
    m = writer(REN | (OCT if oct_mode else 0))
    tr = trace(m, line, e0 + 40)
    end = e0 + 10
    assert tr[end - 1][3] == E.Q_DATA and tr[end][3] == E.Q_E1
    bits = sum(1 for j in range(64, 64 + 8 * len(octets))
               if acts_at(line, j, oct_mode) <= end)
    words = [w for w in words_of(octets)][:bits // 16]
    rwb = bits % 16
    if rwb >= 8:
        words.append(octets[2 * (bits // 16)])
    expected = [(0, w) for w in words][:3]
    assert m.erx.ovfl == (len(words) > 3)
    ew = end_word(drib=rwb % 8, one=int(rwb >= 8), cause=1,
                  wlost=int(len(words) > 3))
    assert m.erx.fifo == expected + [(1, ew)]
    assert m.erx.stat & S_RCR == 0
    ew = end_word(drib=rwb % 8, one=int(rwb >= 8), cause=1)
    m, reads = receive(line, REN | (OCT if oct_mode else 0), e0 + 40)
    assert split(reads) == [(words, ew)]


def comparator_rxc(line, gap=6):
    """RXC as a level comparator (6.13.1): high while the pair carries the
    frame, but low for ``gap`` units around each zero crossing."""
    edges = [line.start + HALF * i for i in range(1, len(line.halves))
             if line.halves[i] != line.halves[i - 1]]
    edges.append(line.start)

    def rxc(t):
        if not line.start <= t < line.end + 64:
            return 0
        return int(all(abs(t - x) * 2 >= gap for x in edges))
    return rxc


@pytest.mark.parametrize("oct_mode", [0, 1])
def test_carrier_from_a_level_comparator(oct_mode):
    """With NOCD = 0 the block takes carrier as RXC high within the last 8
    cycles, so the comparator's drop around each crossing does not end the
    frame; RCR (ERX_STAT bit 7) follows CR and falls 8 cycles after RXC."""
    octets = with_fcs(payload(60, 11))
    line = Line(frame_line_bits(octets))
    line.rxc = comparator_rxc(line)
    m, reads = receive(line, REN | (OCT if oct_mode else 0))
    assert split(reads) == [(words_of(octets), end_word(fcsok=1))]
    assert m.erx.stat & S_RCR == 0


def test_rcr_follows_rxc_from_reset():
    """6.13.4: RCR reads 1 from the cycle after the first edge whose RXC(k)
    is 1, at the earliest cycle 3 (RXC(k) = R1(k - 1), 0 in cycles 0, 1);
    it falls when RLOW reaches 8, eight edges after RXC(k) was last 1."""
    m = machine(run=0)
    rcr = []
    for c in range(30):
        rcr.append(m.erx.stat >> 7 & 1)
        rxc = 1 if c < 10 else 0            # held at edges 1 .. 10
        m.set_pad_inputs(ui_in=rxc << 1)
        m.step_cycle()
    # R1(e) = 1 for e = 1 .. 10, RXC(k) = 1 for k = 2 .. 11: RLOW = 0 after
    # edges 3 .. 12, then 1 .. 8 after edges 13 .. 20.
    assert rcr == [0] * 3 + [1] * 17 + [0] * 10


@pytest.mark.parametrize("oct_mode", [0, 1])
def test_false_starts(oct_mode):
    """6.13.5: a missing transition decided in Q_SFD and the carrier lost in
    Q_SFD are false starts (FALSC, back to Q_HUNT, nothing pushed)."""
    ctrl = REN | NOCD | (OCT if oct_mode else 0)
    # 48 preamble bits, then a cell held high (no mid transition: a code
    # violation), then more preamble.
    halves = [h for v in [1, 0] * 24 for h in (1 - v, v)] + [1, 1]         + [h for v in [1, 0] * 8 for h in (1 - v, v)]
    line = Line(None, halves=halves, after=0)
    m, reads = receive(line, ctrl)
    assert reads == [] and m.erx.falsc == 1 and m.erx.rph == E.Q_HUNT
    k = acts_at(line, 48, oct_mode)       # the held cell's PB decides it
    m = writer(ctrl)
    tr = trace(m, line, k + 5)
    assert tr[k - 1][3] == E.Q_SFD and tr[k][3] == E.Q_HUNT
    line = Line([1, 0] * 32, rxc=lambda t: int(400 - 64 <= t < 400 + 32 * 50))
    m, reads = receive(line, REN | (OCT if oct_mode else 0))
    assert reads == [] and m.erx.falsc == 1 and m.erx.rph == E.Q_HUNT


# ---------------------------------------------------------- the sampler
def test_sampling_order():
    """6.13.2: in cycle k the samples are q0 .. q7 = F7, F3, F2, F0, R7, R3,
    R2, R0 of edge k - 1 with OCT = 1, and q3, q7 with OCT = 0; RXC(k) =
    R1(k - 1); all are 0 in cycles 0 and 1.  R(e) is what the pads hold at
    rising edge e, F(e) what they hold at the falling edge before it."""
    rng = random.Random(5)
    m = machine(run=0)
    rise, fall = {}, {}
    for c in range(200):
        k = m.cycle
        q8 = E.Erx.samples(1, m._ff2, m.erx.fc)
        q2 = E.Erx.samples(0, m._ff2, m.erx.fc)
        if k < 2:
            assert q8 == [0] * 8 and q2 == [0, 0] and (m._ff2 >> 9) & 1 == 0
        else:
            r, f = rise[k - 1], fall[k - 1]
            want = [f >> 7 & 1, f >> 3 & 1, f >> 2 & 1, f & 1,
                    r >> 7 & 1, r >> 3 & 1, r >> 2 & 1, r & 1]
            assert q8 == want and q2 == [want[3], want[7]]
            assert (m._ff2 >> 9) & 1 == r >> 1 & 1
        rise[k + 1], fall[k + 1] = rng.randrange(256), rng.randrange(256)
        m.set_pad_inputs(ui_in=rise[k + 1], ui_fall=fall[k + 1])
        m.step_cycle()


def test_ui_fall_defaults_to_ui_in():
    """A caller that gives only ``ui_in`` holds the pad over the whole cycle
    (W-181 Q3): the falling sample is the value given for the coming edge."""
    m = machine(run=0)
    m.set_pad_inputs(ui_in=0x85)
    assert m.ui_fall == 0x85
    m.set_pad_inputs(ui_fall=0x01)
    assert (m.ui_in, m.ui_fall) == (0x85, 0x01)


@pytest.mark.parametrize("oct_mode", [0, 1])
def test_hold_off(oct_mode):
    """Entering Q_HUNT holds the cell rules off until 16 consecutive cycles
    without a crossing (6.13.5 (d) rule 2); a crossing restarts the count."""
    m = writer(REN | NOCD | (OCT if oct_mode else 0))
    while m.erx.rph != E.Q_HUNT:
        idle(m, 1)
    entry = m.cycle                          # the entry edge's cycle: RQT 0
    rqt = {}
    for j in range(30):
        rqt[j] = (m.erx.rqt, m.erx.rhld)
        # The pads hold all four data inputs high at edge entry + 6 only
        # (and at the falling edge before it): crossings in the samples of
        # cycles entry + 7 (rise) and entry + 8 (fall).
        idle(m, 1, ui=0x8D if j == 5 else 0)
    assert [rqt[j] for j in range(8)] == [(j, 1) for j in range(8)]
    assert rqt[8] == (0, 1) and rqt[9] == (0, 1)
    assert [rqt[j] for j in range(10, 25)] == [(j - 9, 1) for j in range(10, 25)]
    assert rqt[25] == (16, 0) and rqt[29] == (16, 0)
    assert m.erx.rng == 0 and m.erx.rph == E.Q_HUNT


# ------------------------------------- 6.13.5 rule by rule, on set states
def feed(b, q, rxc=1, write=None, pop=False):
    """One edge whose cycle's samples are ``q`` (2 or 8 values, 6.13.2)."""
    if len(q) == 2:
        fc, s2 = q[0], q[1] << E.SYNC_RXD
    else:
        fc = q[0] << 7 | q[1] << 3 | q[2] << 2 | q[3]
        s2 = (q[4] << E.SYNC_RXD3 | q[5] << E.SYNC_RXD2
              | q[6] << E.SYNC_RXD1 | q[7] << E.SYNC_RXD)
    b.fc = fc
    b.edge(s2 | (rxc << E.SYNC_RXC), 0, write, pop)
    return b


def hunt(**state):
    base = dict(rph=E.Q_HUNT, ren=1, nocd=1, rhld=0, rqt=16)
    base.update(state)
    return block(**base)


def test_chain_start_and_hunt_votes():
    """Rule 2/3 in Q_HUNT (OCT = 0): a crossing outside the window starts a
    chain at PM; a mid crossing votes 16 err against the geared K and counts."""
    b = feed(hunt(rpos=0, rng=0, rpv=0, rvote=9, rwlk=2, radj=1), [1, 1])
    assert (b.rng, b.rmc, b.radj, b.rvote, b.rwlk, b.rva, b.rpos) == \
        (1, 1, 0, 0, 0, 0, 6)
    b = feed(hunt(rpos=3, rng=5, rpv=0, rvote=20), [1, 1])     # err -1, K 32
    assert (b.rng, b.rmc, b.rvote, b.radj, b.rpos) == (6, 1, 4, 0, 5)
    # err +2, K 32: vs = 62, RADJ +1, RVOTE 30; the next sample is the cell
    # end, which takes the +1 as a repeated visit of position 7.
    b = feed(hunt(rpos=6, rng=7, rpv=1, rvote=30), [0, 0])
    assert (b.rvote, b.radj, b.rng, b.rpos, b.rmc) == (30, 0, 8, 7, 1)
    b = feed(hunt(rpos=2, rng=30, rpv=1, rvote=-250), [0, 0])  # err -2, K 256
    assert (b.rvote, b.radj) == (max(-282 + 256, -255), -1)
    b = feed(hunt(rpos=3, rng=12, rpv=0, rvote=0, nocd=0, rlow=8), [1, 1])
    assert (b.rng, b.rwlk, b.rmc) == (0, 0, 0)                 # CR == 0


def test_cell_end_steps_and_break():
    """Rule 5 (OCT = 0): RADJ +1 repeats position SPB - 1 (RMC kept), -1
    restarts at 1, 0 at 0; a cell with no mid crossing breaks the chain."""
    b = feed(hunt(rpos=7, rmc=1, radj=1, rng=9), [0, 0])
    assert (b.rpos, b.radj, b.rmc, b.rng) == (0, 0, 0, 9)
    b = feed(hunt(rpos=7, rmc=1, radj=-1, rng=9), [0, 0])
    assert (b.rpos, b.radj, b.rmc, b.rng) == (2, 0, 0, 9)
    b = feed(hunt(rpos=7, rmc=0, radj=0, rng=9, rwlk=-3), [0, 0])
    assert (b.rpos, b.rng, b.rwlk) == (1, 0, 0)


def test_walk_steps_oct1():
    """Rule 5's walk (OCT = 1): a positive RWLK is taken whole at one cell
    end, one repeated visit a step; a negative one a sample a cell end."""
    b = feed(hunt(oct=1, rpos=31, rmc=1, rwlk=3, rng=35), [0] * 8)
    assert (b.rpos, b.rwlk, b.radj, b.rmc) == (4, 0, 0, 0)
    b = feed(hunt(oct=1, rpos=31, rmc=1, rwlk=-2, rng=35), [0] * 8)
    assert (b.rpos, b.rwlk, b.radj, b.rmc) == (8, -1, 0, 0)
    b = feed(hunt(oct=1, rpos=31, rmc=1, rwlk=2, radj=-1, rng=35), [0] * 8)
    assert (b.rpos, b.rwlk) == (8, 2)                # RADJ != 0: it waits


@pytest.mark.parametrize("dl_dh, rdo", [((2, 3), 32), ((3, 2), 32), ((-5, -3), -48),
                                        ((-3, -5), -48), ((-1, 2), 0), ((2, -1), 0),
                                        ((0, 4), 0), ((4, 4), 64), ((20, 18), 224),
                                        ((-18, -30), -224)])
def test_lock_and_offset_load(dl_dh, rdo):
    """Chain rule (OCT = 1): the 41st crossing locks (Q_SFD, RSFR 0, RBK 0,
    RWLK kept, RFRQ halved since draft 0.12: 77 becomes ceil(77 / 2) = 39)
    and loads RDO = 16 * clamp(dm, -14, 14), dm the one of
    dl = RU0 - RD0, dh = RU1 - RD1 nearer 0, or 0 if one is 0 or the signs
    differ; rules 4 and 5 then run in Q_SFD with p unchanged."""
    dl, dh = dl_dh
    b = hunt(oct=1, rpos=15, rng=40, rpv=0, rmc=0, rfrq=77, rwlk=-2, rbk=5,
             rsfr=0x3C, ru0=dl, rd0=0, ru1=dh + 1, rd1=1, rdo=-100)
    feed(b, [1] * 8)                         # a crossing at p = 15, err -1
    assert (b.rph, b.rsfr, b.rbk, b.rfrq, b.rwlk, b.rng) == \
        (E.Q_SFD, 0, 0, 39, -2, 41)
    assert b.rdo == rdo and b.rpos == 23 and b.rev == 0
    b = hunt(oct=1, rpos=20, rng=40, rpv=0, rmc=0, rva=0)
    feed(b, [1] * 8)                         # lock at p = 20; PB = 23 follows
    assert b.rph == E.Q_SFD and (b.rev, b.rbit) == (1, 1)


def test_midrange_record_and_walk_value():
    """Midrange lock (OCT = 1): r == NREC starts the record and the
    direction pairs, NREC < r < NWALK widens them, r == NWALK - 1 writes RWLK
    = the midpoint rounded away from zero; the phase is not voted."""
    b = hunt(oct=1, rpos=18, rng=9, rpv=1, rmc=0, rvote=5, rup=0, rdn=1,
             rd0=4, rd1=4)
    feed(b, [0] * 8)                         # falling, err +2
    assert (b.rmn, b.rmx, b.rup, b.rdn, b.rd0, b.rd1) == (2, 2, 0, 1, 2, 2)
    assert (b.rvote, b.radj, b.rng) == (5, 0, 10)
    feed_at = dict(rpos=13, rng=10, rpv=0, rmc=0)
    for name, value in feed_at.items():
        setattr(b, name, value)
    feed(b, [1] * 8)                         # rising, err -3: first rising
    assert (b.rmn, b.rmx, b.rup, b.rdn) == (-3, 2, 1, 1)
    assert (b.ru0, b.ru1, b.rd0, b.rd1) == (-3, -3, 2, 2)
    for t, m in ((-3, -2), (3, 2), (-1, -1), (1, 1), (0, 0), (-4, -2), (5, 3)):
        lo, hi = min(t, 0), max(t, 0)        # a crossing with err 0 keeps them
        b = hunt(oct=1, rpos=16, rng=32, rpv=0, rmc=0, rmn=lo, rmx=hi,
                 rup=1, rdn=1, rvote=7)
        feed(b, [1] * 8)
        assert (b.rwlk, b.rng, b.rvote) == (m, 33, 7), t


def data_block(**state):
    base = dict(rph=E.Q_DATA, ren=1, nocd=1, oct=1, rmc=0, rpv=0, rva=0)
    base.update(state)
    return block(**base)


def test_block_detector_one_direction_end():
    """Q_DATA, OCT = 1: the 16th run of a block with rising runs only takes
    t = RMN + RMX - dc, dc = floor((RDO + 8) / 16), votes RVOTE + 256 t + f
    (f from RFRQ before the run) and learns RFRQ + 64 t."""
    b = data_block(rpos=17, rbk=15, rmn=-2, rmx=3, rup=1, rdn=0, ru0=-2,
                   ru1=3, rdo=40, rvote=100, rfrq=300)
    feed(b, [1] * 8)                         # rising at p = 17: err +1
    t = (-2 + 3) - ((40 + 8) >> 4)           # -2
    f = (300 + 128) >> 8                     # 1
    assert (b.rbk, b.rmn, b.rmx, b.ru0, b.ru1) == (0, -2, 3, -2, 3)
    assert b.rvote == 100 + 256 * t + f and b.radj == 0
    assert b.rfrq == 300 + 64 * t and b.rdo == 40
    b = data_block(rpos=17, rbk=15, rmn=-2, rmx=3, rup=1, rdn=0, ru0=-2,
                   ru1=3, rdo=40, rvote=100, rfrq=300, foff=1)
    feed(b, [1] * 8)
    assert b.rfrq == 300                     # FOFF holds RFRQ
    b = data_block(rpos=17, rbk=15, rmn=-3, rmx=1, rup=0, rdn=1, rd0=-3,
                   rd1=1, rdo=-9, rvote=0, rfrq=0, rpv=1)
    feed(b, [0] * 8)                         # falling, err +1: t = -2 + dc
    assert b.rvote == 256 * (-2 + ((-9 + 8) >> 4))


def test_block_detector_two_directions_and_hits():
    """A two-direction block end moves RDO by floor((8 (tU - tD) - RDO + 8)
    / 16) and leaves t; a block end with t > 0 and RMX at +7 is a hit
    (RADJ +1, RVOTE 0); in Q_SFD a block with |t| > 6 votes no phase (d = 0)
    and, since draft 0.12, is still a hit when it touched the edge it leans
    toward (6.13.5; draft 0.11 gave no hit)."""
    b = data_block(rpos=17, rbk=15, rmn=-4, rmx=5, rup=1, rdn=1, ru0=1,
                   ru1=5, rd0=-4, rd1=-1, rdo=10, rvote=0, rfrq=0)
    feed(b, [1] * 8)                         # rising, err +1
    tu, td = 1 + 5, -4 + -1
    assert b.rdo == 10 + ((8 * (tu - td) - 10 + 8) >> 4)
    assert b.rvote == 256 * (-4 + 5)
    b = data_block(rpos=23, rbk=15, rmn=-2, rmx=6, rup=1, rdn=1, ru0=-2,
                   ru1=6, rd0=-2, rd1=6, rvote=-900, rfrq=-5000)
    feed(b, [1] * 8)                         # err +7: RMX 7, t 5 > 0: a hit
    assert (b.radj, b.rvote) == (1, 0)
    assert b.rfrq == -5000 + 64 * 5
    b = block(rph=E.Q_SFD, ren=1, nocd=1, oct=1, rpos=23, rpv=0, rmc=0,
              rbk=7, rmn=2, rmx=6, rvote=40, rfrq=1000)
    feed(b, [1] * 8)                         # t = 9 > 6, RMX 7: a hit (0.12)
    assert (b.radj, b.rvote, b.rbk, b.rfrq) == (1, 0, 0, 1000)
    b = block(rph=E.Q_SFD, ren=1, nocd=1, oct=1, rpos=21, rpv=0, rmc=0,
              rbk=7, rmn=2, rmx=6, rvote=40, rfrq=1000)
    feed(b, [1] * 8)                         # err +5: t = 8 > 6, RMX 6: d = 0
    assert (b.radj, b.rvote, b.rbk) == (0, 40 + ((1000 + 256) >> 9), 0)
    b = block(rph=E.Q_SFD, ren=1, nocd=1, oct=1, rpos=23, rpv=0, rmc=0,
              rbk=7, rmn=-1, rmx=6, rvote=40, rfrq=1000)
    feed(b, [1] * 8)                         # t = 6, RMX 7 after: a hit
    assert (b.radj, b.rvote, b.rfrq) == (1, 0, 1000)


@pytest.mark.parametrize("rfrq, f8, f9", [(127, 0, 0), (128, 1, 0), (255, 1, 0),
                                          (256, 1, 1), (-128, 0, 0), (-129, -1, 0),
                                          (-256, -1, 0), (-257, -1, -1),
                                          (8191, 32, 16), (-8191, -32, -16)])
def test_frequency_vote_rounding(rfrq, f8, f9):
    """f = floor((RFRQ + 2^(S-1)) / 2^S), S = 8 in Q_DATA, 9 in Q_SFD."""
    assert (E.freq_vote(rfrq, 8), E.freq_vote(rfrq, 9)) == (f8, f9)
    b = block(rph=E.Q_DATA, ren=1, nocd=1, rpos=4, rpv=0, rmc=0, rfrq=rfrq)
    feed(b, [1, 1])                          # OCT = 0, err 0
    assert b.rvote == f8 and b.rfrq == rfrq
    b = block(rph=E.Q_SFD, ren=1, nocd=1, rpos=4, rpv=0, rmc=0, rfrq=rfrq)
    feed(b, [1, 1])
    assert b.rvote == f9


def test_decisions_sfd_and_words():
    """Rule 4 at PB records a decision, applied at the next edge's part (b):
    in Q_SFD bits shift into RSFR until 0xD5, which starts Q_DATA; in Q_DATA
    bits fill RSW from bit 0 and a 16th bit pushes the word."""
    b = block(rph=E.Q_SFD, ren=1, nocd=1, rpos=5, rva=0, rpv=1, rmc=1)
    feed(b, [1, 1])
    assert (b.rev, b.rbit) == (1, 1)
    b = block(rph=E.Q_SFD, ren=1, nocd=1, rpos=5, rva=1, rpv=1, rmc=1)
    feed(b, [1, 1])
    assert b.rev == 2
    b = block(rph=E.Q_SFD, ren=1, nocd=1, rev=1, rbit=1, rsfr=0xAA)
    feed(b, [0, 0])
    assert b.rph == E.Q_DATA and b.rcrc == 0xFFFFFFFF and b.rwb == 0
    b = block(rph=E.Q_SFD, ren=1, nocd=1, rev=1, rbit=0, rsfr=0xAA)
    feed(b, [0, 0])
    assert b.rph == E.Q_SFD and b.rsfr == 0x55
    b = block(rph=E.Q_DATA, ren=1, nocd=1, rcrc=0xFFFFFFFF)
    for bit in octet_bits(b"\xA5\x3C"):
        b.rev, b.rbit = 1, bit
        feed(b, [0, 0])
    assert b.fifo == [(0, 0x3CA5)] and b.rwb == 0 and b.roct == 1


# ------------------------------------------------- an imperfect sender
class JitterLine(Line):
    """A line ``ppm`` off the receiver's clock whose crossings each move by
    a random amount in ``-jitter .. +jitter`` units (3.125 ns each)."""

    def __init__(self, bits, ppm=0, jitter=0, seed=0, **kwargs):
        super().__init__(bits, scale=1 + ppm * 1e-6, **kwargs)
        rng = random.Random(seed)
        self.shift = [rng.uniform(-jitter, jitter) for _ in self.halves]

    def level(self, t):
        if t < self.start:
            return self.before
        span = HALF * self.scale
        i = int((t - self.start) // span)
        if i >= len(self.halves):
            return self.after
        if i + 1 < len(self.halves) and t - self.start >= (i + 1) * span + self.shift[i + 1]:
            return self.halves[i + 1]
        if i > 0 and t - self.start < i * span + self.shift[i]:
            return self.halves[i - 1]
        return self.halves[i]


@pytest.mark.parametrize("oct_mode", [0, 1])
@pytest.mark.parametrize("ppm", [-200, 200])
def test_frame_from_a_sender_200_ppm_off_with_jitter(oct_mode, ppm):
    """A 1518-octet frame 200 ppm fast or slow, the first after reset
    (RFRQ 0), crossings jittered uniformly well inside 6.13.7's claims
    (+-4.7 ns at OCT = 0, where +-6.5 ns is claimed; +-9.4 ns at OCT = 1,
    where +-13.5 ns is): every word arrives and the FCS checks.  A sanity
    check of the loop, not a tolerance measurement."""
    octets = with_fcs(payload(1514, 99 + ppm))
    jitter = 3.0 if oct_mode else 1.5
    line = JitterLine(frame_line_bits(octets), ppm=ppm, jitter=jitter,
                      seed=oct_mode)
    m, reads = receive(line, REN | NOCD | (OCT if oct_mode else 0))
    assert split(reads) == [(words_of(octets), end_word(fcsok=1))]


# ------------------------------------- 6.13.5a's closed form against step(v)
# A transcription of 6.13.5a (CF-1 to CF-5), written from that subsection's
# text for this test only, compared with the model's part (c) (6.13.5's
# step(v) applied in order) on random states of ERX-10 (ERX-12).
#: Draft 0.12's two changes to CF-3 and CF-4; the negative controls switch
#: one off (``cf_variant``) and must then differ from ``step(v)``.
SFD_HIT_ANY_T = True
LOCK_HALVES = True

CF_REGS = ("rph", "rpv", "rpos", "rng", "rmc", "rva", "radj", "rvote", "rfrq",
           "rwlk", "rev", "rbit", "rsfr", "rbk", "rup", "rdn", "ru0", "ru1",
           "rd0", "rd1", "rdo", "rmn", "rmx")


def cf_vote(vs, k):
    """The three cases: ``(RADJ or None for unchanged, RVOTE)``."""
    if vs >= k:
        return 1, min(vs - k, k - 1)
    if vs <= -k:
        return -1, max(vs + k, 1 - k)
    return None, vs


def cf_detector(s, err, up, r, m):
    """One detector evaluation from the registers in ``s`` (CF-3, CF-4)."""
    o = {}
    if s["rph"] == E.Q_HUNT and r < m.nrec:
        o["radj"], o["rvote"] = cf_vote(s["rvote"] + 16 * err, E.hunt_gear(r))
    elif s["rph"] == E.Q_HUNT:
        if r == m.nrec:
            o["rmn"] = o["rmx"] = err
        elif r < m.nwalk:
            o["rmn"], o["rmx"] = min(s["rmn"], err), max(s["rmx"], err)
        if m.nrec <= r < m.nwalk:
            if r == m.nrec:
                o["rup"], o["rdn"], fresh = up, 1 - up, True
            else:
                fresh = not (s["rup"] if up else s["rdn"])
                o["rup"], o["rdn"] = s["rup"] | up, s["rdn"] | (1 - up)
            lo, hi = ("ru0", "ru1") if up else ("rd0", "rd1")
            o[lo], o[hi] = (err, err) if fresh else (min(s[lo], err), max(s[hi], err))
        if r == m.nwalk - 1:
            o["rwlk"] = E.midpoint(o["rmn"] + o["rmx"])
    elif not s["oct"]:
        sfd = s["rph"] == E.Q_SFD
        f = (s["rfrq"] + (256 if sfd else 128)) >> (9 if sfd else 8)
        o["radj"], o["rvote"] = cf_vote(s["rvote"] + 16 * err + f,
                                        m.ks if sfd else m.kd)
        if not sfd and not s["foff"]:
            o["rfrq"] = max(-8191, min(8191, s["rfrq"] + err))
    else:
        o.update(cf_block(s, err, up, m))
    return o


def cf_block(s, err, up, m):
    """CF-3's block detector for ``OCT = 1`` in ``Q_SFD`` and ``Q_DATA``."""
    o = {}
    data = s["rph"] == E.Q_DATA
    blen = 16 if data else 8
    first_run = s["rbk"] == 0
    if first_run:
        o["rmn"] = o["rmx"] = err
    else:
        o["rmn"], o["rmx"] = min(s["rmn"], err), max(s["rmx"], err)
    if data:
        if first_run:
            o["rup"], o["rdn"] = up, 1 - up
        else:
            o["rup"], o["rdn"] = s["rup"] | up, s["rdn"] | (1 - up)
        lo, hi = ("ru0", "ru1") if up else ("rd0", "rd1")
        if first_run or not (s["rup"] if up else s["rdn"]):
            o[lo], o[hi] = err, err
        else:
            o[lo], o[hi] = min(s[lo], err), max(s[hi], err)
    o["rbk"] = (s["rbk"] + 1) % blen
    d, hit, t = 0, False, 0
    if s["rbk"] == blen - 1:
        t = o["rmn"] + o["rmx"]
        if data:
            pairs = {k: o.get(k, s[k]) for k in ("ru0", "ru1", "rd0", "rd1")}
            if o["rup"] and o["rdn"]:
                tu, td = pairs["ru0"] + pairs["ru1"], pairs["rd0"] + pairs["rd1"]
                o["rdo"] = s["rdo"] + ((8 * (tu - td) - s["rdo"] + 8) >> 4)
            else:
                dc = (s["rdo"] + 8) >> 4
                t = t - dc if o["rup"] else t + dc
            d = 256 * t
            if not s["foff"]:
                o["rfrq"] = max(-8191, min(8191, s["rfrq"] + 64 * t))
        elif abs(t) <= 6:
            d = 256 * t
        # CF-3, draft 0.12: "in Q_SFD 0 if |t| > 6"; the hit "in both phases
        # and whatever |t|".  Draft 0.11 (the negative control) had no hit
        # in Q_SFD with |t| > 6.
        hit = (SFD_HIT_ANY_T or data or abs(t) <= 6) and (
            (t > 0 and o["rmx"] == m.pb - m.pm)
            or (t < 0 and o["rmn"] == m.pa + 1 - m.pm))
    if hit:
        o["radj"], o["rvote"] = (1 if t > 0 else -1), 0
    else:
        shift, k = (8, m.kd) if data else (9, m.ks)
        f = (s["rfrq"] + (1 << (shift - 1))) >> shift
        o["radj"], o["rvote"] = cf_vote(s["rvote"] + d + f, k)
    return o


def cf_visits(ae, we):
    """CF-1: ``u`` repeated visits after ``ce`` and the terminal step ``st``."""
    u = int(ae == 1) + (we if ae != -1 and we > 0 else 0)
    st = -1 if ae == -1 or (ae != -1 and we < 0) else 0
    return u, st


def cf_steps(ae, we, ce, u, before):
    """CF-1's walk steps taken at visit indices below ``before``."""
    if ae != -1 and we > 0:
        lo, hi = ce + int(ae == 1), ce + u - 1
        return max(0, min(hi, before - 1) - lo + 1)
    if ae != -1 and we < 0:
        return int(ce + u < before)
    return 0


def cf_end(o, m, n, ce, ae, we, iv=None):
    """CF-1 after the cycle when the cell end is in it: RPOS, RADJ, RMC and
    RWLK (We less the steps of this cycle); ``iv`` cuts the visits (CF-5).
    ``o["rmc"]`` must hold RMC as it enters the cell end (``M``, or 1 after
    a run); it is kept while the visits run into the next cycle."""
    u, st = cf_visits(ae, we)
    steps = cf_steps(ae, we, ce, u, n if iv is None else iv)
    if iv is not None:
        u, st = iv - ce, 0
    o["rwlk"] = we - (1 if we > 0 else -1) * steps if steps else we
    o["radj"] = 0
    if n - 1 < ce + u:
        o["rpos"] = m.spb - 1
    else:
        o["rpos"] = n - ce - u - 1 + int(st == -1)
        o["rmc"] = 0
    return ce + u, st


def cf_position(m, p, ce, u, st, i):
    """The position of sample ``i`` with no chain start (CF-1)."""
    if i <= ce:
        return p + i
    if i <= ce + u:
        return m.spb - 1
    return i - ce - u - 1 + int(st == -1)


def cf_chain_start(o, m, n, q, iz):
    o.update(rng=1, rmc=1, radj=0, rvote=0, rwlk=0, rva=1 - q[iz],
             rpos=m.pm + n - iz)


def cf_cycle(s, q, cr):
    """Part (c) of one cycle by 6.13.5a; ``s`` the registers after part (b)."""
    m = E.MODES[s["oct"]]
    n = len(q)
    c = [q[0] != s["rpv"]] + [q[i] != q[i - 1] for i in range(1, n)]
    o = dict(s)
    o["rpv"] = q[-1]
    hunt = s["rph"] == E.Q_HUNT
    if not (s["rph"] in (E.Q_SFD, E.Q_DATA) or (hunt and not s["rhld"])):
        return o, any(c)
    p, a, mc, w = s["rpos"], s["radj"], s["rmc"], s["rwlk"]
    ce = m.spb - 1 - p                       # cell end in the cycle iff ce <= n-1
    o["rev"] = 0
    if 0 <= m.pa - p <= n - 1:               # CF-2, rule 1 (no chain start yet)
        o["rva"] = q[m.pa - p]
    crossings = [i for i in range(n) if c[i]]
    if not hunt:                             # CF-3
        run = next((i for i in crossings
                    if m.pa + 1 <= p + i <= m.pb and mc == 0), None)
        if run is not None:
            det = cf_detector(s, p + run - m.pm, q[run], None, m)
            o.update({k: v for k, v in det.items() if v is not None})
            o["rmc"] = 1
        if ce <= n - 1:
            cf_end(o, m, n, ce, a, w)
        else:
            o["rpos"] = p + n
        if 0 <= m.pb - p <= n - 1:           # CF-2, rule 4
            v = q[m.pb - p]
            o["rev"] = 2 if s["rva"] == v else 1
            if o["rev"] == 1:
                o["rbit"] = v
        return o, any(c)
    if not cr:                               # CF-5
        if ce <= n - 1:
            we = 0 if (mc == 0 or any(c[: ce + 1])) else w
            u, _ = cf_visits(a, we)
            iv = next((i for i in crossings if ce < i <= min(ce + u, n - 1)), None)
            cf_end(o, m, n, ce, a, we, iv=iv)
        else:
            o["rpos"] = p + n
        if crossings or (ce <= n - 1 and mc == 0):
            o["rng"], o["rwlk"] = 0, 0
        return o, any(c)
    return cf_hunt(s, o, m, q, c, crossings, ce, n)


def cf_hunt(s, o, m, q, c, crossings, ce, n):
    """CF-4: Q_HUNT with RHLD == 0 and CR == 1."""
    p, a, mc, w, g = s["rpos"], s["radj"], s["rmc"], s["rwlk"], s["rng"]
    end_in = ce <= n - 1
    brk = end_in and mc == 0
    if not crossings:
        if end_in:
            cf_end(o, m, n, ce, a, 0 if brk else w)
        else:
            o["rpos"] = p + n
        if brk:
            o["rng"], o["rwlk"] = 0, 0
        return o, False
    i1 = crossings[0]
    # Entering i1 (CF-4): its position, RMC and RNG.
    if not end_in or i1 <= ce:
        pos, rmc_in, rng_in = p + i1, mc, g
    else:
        u, st = cf_visits(a, 0 if brk else w)
        pos = cf_position(m, p, ce, u, st, i1)
        rmc_in = mc if i1 <= ce + u else 0
        rng_in = 0 if brk else g
    is_run = 1 <= pos <= m.spb - 1 and rmc_in == 0 and rng_in >= 1
    if not is_run:                           # every crossing a chain start
        cf_chain_start(o, m, n, q, crossings[-1])
        return o, True
    r = rng_in
    det = cf_detector(s, pos - m.pm, q[i1], r, m)
    for k in ("rmn", "rmx", "rup", "rdn", "ru0", "ru1", "rd0", "rd1"):
        if k in det:
            o[k] = det[k]
    a_run = det.get("radj")                  # None: the vote left RADJ
    v_run = det.get("rvote", s["rvote"])
    w_run = det.get("rwlk")
    o["rng"], o["rmc"], o["rvote"] = r + 1, 1, v_run
    lock = r + 1 == E.NLOCK
    later = [i for i in crossings if i > i1]
    if not lock and later:
        cf_chain_start(o, m, n, q, later[-1])
        return o, True
    if lock:
        o.update(rph=E.Q_SFD, rsfr=0, rbk=0)
        if s["oct"] and LOCK_HALVES:         # CF-4, draft 0.12: F - (F >>> 1)
            o["rfrq"] = s["rfrq"] - (s["rfrq"] >> 1)
        if s["oct"]:
            dm = E.offset_load(s["ru0"] - s["rd0"], s["ru1"] - s["rd1"])
            o["rdo"] = 16 * max(-14, min(14, dm))
        if i1 <= m.pb - p <= n - 1:          # the lock cell's decision
            v = q[m.pb - p]
            o["rev"] = 2 if s["rva"] == v else 1
            if o["rev"] == 1:
                o["rbit"] = v
    if not end_in:
        o["rpos"] = p + n
        o["radj"] = a if a_run is None else a_run
        o["rwlk"] = w if w_run is None else w_run
    elif i1 <= ce:                           # the cell end reads A's results
        ae = a if a_run is None else a_run
        we = w if w_run is None else w_run
        cf_end(o, m, n, ce, ae, we)
    else:                                    # A after the terminal visit
        cf_end(o, m, n, ce, a, w)
        o["rmc"] = 1
        o["radj"] = 0 if a_run is None else a_run
        if w_run is not None:
            o["rwlk"] = w_run
    return o, True


def erx10_state(rng):
    """A random state of ERX-10's invariants, part (b) done (REV 0)."""
    oct_mode = rng.randrange(2)
    m = E.MODES[oct_mode]
    rph = rng.choice((E.Q_HUNT, E.Q_HUNT, E.Q_SFD, E.Q_DATA))
    s = {k: 0 for k in CF_REGS}
    s.update(oct=oct_mode, foff=int(rng.random() < 0.2), rph=rph,
             rhld=int(rph == E.Q_HUNT and rng.random() < 0.05),
             rpv=rng.randrange(2), rva=rng.randrange(2), rbit=rng.randrange(2),
             rsfr=rng.randrange(256), rpos=rng.randrange(m.spb),
             rmc=rng.randrange(2), rfrq=rng.randint(-8191, 8191),
             rdo=rng.randint(-224, 224))
    if rng.random() < 0.5:                   # near a cell end
        s["rpos"] = rng.randrange(max(0, m.spb - 10), m.spb)
    s["radj"] = rng.choice((-1, 0, 1)) if s["rmc"] else 0
    limit = {E.Q_SFD: m.ks, E.Q_DATA: m.kd}.get(rph, 64 if oct_mode else 256)
    s["rvote"] = rng.randint(1 - limit, limit - 1)
    s["rwlk"] = rng.randint(-15, 15) if oct_mode and rng.random() < 0.5 else 0
    hunt_rng = rng.choice((0, 1, 2, rng.randint(0, 40), m.nrec, m.nrec + 1,
                           m.nwalk - 1, m.nwalk, 39, 40))
    s["rng"] = min(hunt_rng, 40) if rph == E.Q_HUNT else 41
    s["rbk"] = rng.randrange(8 if (rph == E.Q_SFD and oct_mode) else 16)
    if rng.random() < 0.3:
        s["rbk"] = (8 if rph == E.Q_SFD else 16) - 1
    lim = 7 if rph in (E.Q_SFD, E.Q_DATA) and oct_mode and s["rbk"] else 15

    def pair(lo_lim):
        x, y = rng.randint(-lo_lim, lo_lim), rng.randint(-lo_lim, lo_lim)
        return min(x, y), max(x, y)
    s["rmn"], s["rmx"] = pair(lim)
    s["ru0"], s["ru1"] = pair(lim)
    s["rd0"], s["rd1"] = pair(lim)
    s["rup"], s["rdn"] = rng.randrange(2), rng.randrange(2)
    if rph == E.Q_DATA and oct_mode and s["rbk"] and not (s["rup"] | s["rdn"]):
        s["rup"] = 1
    # Draft 0.12 (6.13.5a's pending check): RFRQ odd and of each sign, and
    # its corners, at a lock; Q_SFD block ends leaning to one edge (|t| > 6).
    if rph == E.Q_HUNT and s["rng"] == 40 and rng.random() < 0.5:
        s["rfrq"] = rng.choice((1, -1, 0, 2, -2, 3, -3, 8191, -8191, 8190,
                                -8190, 2 * rng.randint(-4095, 4095) + 1))
    if rph == E.Q_SFD and oct_mode and s["rbk"] == 7 and rng.random() < 0.5:
        hi = rng.randint(3, 7)
        lo = rng.randint(0, hi)
        s["rmn"], s["rmx"] = (lo, hi) if rng.random() < 0.5 else (-hi, -lo)
    if rph == E.Q_HUNT and oct_mode:
        if s["rng"] == m.nrec + 1:
            s["rup"], s["rdn"] = s["rpv"], 1 - s["rpv"]
        elif s["rng"] >= m.nrec + 2:
            s["rup"] = s["rdn"] = 1
    return s


def samples_for(rng, n):
    level, out = rng.randrange(2), []
    flip = rng.choice((0.0, 0.1, 0.25, 0.5))
    for _ in range(n):
        if rng.random() < flip:
            level ^= 1
        out.append(level)
    return out


def model_part_c(s, q, cr):
    b = E.Erx()
    for k, v in s.items():
        setattr(b, k, v)
    b._ran, anyx, m = False, False, b.mode
    for v in q:
        anyx = b._step(v, m, cr) or anyx
    return {k: getattr(b, k) for k in s}, anyx


def compared(o, s):
    keys = [k for k in CF_REGS if k not in ("rmn", "rmx")]
    hunt_rec = o["rph"] == E.Q_HUNT and o["rng"] > E.MODES[s["oct"]].nrec
    block = o["rph"] in (E.Q_SFD, E.Q_DATA) and s["oct"] and o["rbk"]
    return keys + (["rmn", "rmx"] if hunt_rec or block else [])


def erx16_holds(f, after):
    """ERX-16 at a lock with ``OCT = 1`` and no write: ``F - (F >>> 1)``,
    size at most ``ceil(|F| / 2)``, never the other sign."""
    return (after == f - (f >> 1) and abs(after) <= (abs(f) + 1) // 2
            and after * f >= 0)


def cf_compare(seed, cases, stop=True):
    """Run ``cases`` random ERX-10 states; returns the counts (``differ``,
    the states where 6.13.5a and step(v) disagree, and ``erx16``, the locks
    where ERX-16 fails on the model) and the first differing cases."""
    rng = random.Random(seed)
    n = dict(states=0, differ=0, erx16=0, locks=0, locks_odd_neg=0,
             locks_odd_pos=0, sfd_ends=0, sfd_wide=0, sfd_wide_hits=0)
    bad = []
    for case in range(cases):
        s = erx10_state(rng)
        q = samples_for(rng, 8 if s["oct"] else 2)
        cr = int(rng.random() < 0.85)
        want, wx = cf_cycle(dict(s), q, cr)
        got, gx = model_part_c(dict(s), q, cr)
        n["states"] += 1
        diff = {k: (want[k], got[k]) for k in compared(got, s) if want[k] != got[k]}
        if diff or wx != gx:
            n["differ"] += 1
            bad.append((case, s, q, cr, diff))
            assert not stop, bad[-1]
        if s["oct"] and s["rph"] == E.Q_HUNT and got["rph"] == E.Q_SFD:
            f = s["rfrq"]
            n["locks"] += 1
            n["locks_odd_neg"] += f < 0 and f % 2 == 1
            n["locks_odd_pos"] += f > 0 and f % 2 == 1
            n["erx16"] += not erx16_holds(f, got["rfrq"])
        if s["oct"] and s["rph"] == E.Q_SFD and got["rbk"] == 0 and s["rbk"] == 7:
            t = got["rmn"] + got["rmx"]
            n["sfd_ends"] += 1
            if abs(t) > 6:
                n["sfd_wide"] += 1
                n["sfd_wide_hits"] += (got["rmx"] == 7 if t > 0
                                       else got["rmn"] == -7)
    return n, bad[:5]


@pytest.mark.parametrize("seed", range(4))
def test_closed_form_equals_step_on_erx10_states(seed):
    """ERX-12: 6.13.5a's closed form (transcribed above from its text, draft
    0.12) and step(v) applied in order agree on every register it names, on
    random states of ERX-10 in both modes; ERX-16 holds at every lock."""
    n, _ = cf_compare(seed, 5000)
    assert n["differ"] == 0 and n["erx16"] == 0
    assert n["locks_odd_neg"] and n["locks_odd_pos"] and n["sfd_wide_hits"]


@pytest.mark.parametrize("switch", ["LOCK_HALVES", "SFD_HIT_ANY_T"])
def test_closed_form_negative_controls(switch, monkeypatch):
    """With either of draft 0.12's two changes taken out of the closed form
    (back to draft 0.11's text) the comparison must find states that
    differ: the check can see each change."""
    monkeypatch.setitem(globals(), switch, False)
    n, _ = cf_compare(11, 20000, stop=False)
    assert n["differ"] > 0


@pytest.mark.parametrize("oct_mode", [0, 1])
def test_tp_idl_end_and_back_to_back_frames(oct_mode):
    """Three frames with TP_IDL (TD+ high 6 half bits after the last bit,
    6.12.2, then the idle line) and the 802.3 interframe gap of 96 bit times
    (4.4.2) between them, carrier from a level comparator (NOCD = 0): each
    ends by its missing transition (CAUSE 0), and after each the hold-off and
    the hunt find the next one."""
    gap = 96 * 2 * HALF                        # 9.6 us in units
    frames, lines, start = [], [], 400
    for i, size in enumerate((64, 65, 100)):
        octets = with_fcs(payload(size - 4, 50 + i))
        line = Line(frame_line_bits(octets), start=start, tpidl=6 * HALF,
                    tail=6 * HALF)
        line.rxc = comparator_rxc(line)
        frames.append((words_of(octets), end_word(one=size % 2, fcsok=1)))
        lines.append(line)
        start = int(line.end) + 6 * HALF + gap
    m, reads = receive(Train(lines), REN | (OCT if oct_mode else 0))
    assert split(reads) == frames
    assert m.erx.stat & 0x700 == 0


def test_loopback_from_the_serializer():
    """Thread 1 sends a frame with the serializer (6.12: N = 2, preamble,
    FCS, TP_IDL), TD+ is wired to RXD (ui[0], OCT = 0, NOCD = 1), and thread
    0 reads it: the octets sent and the 802.3 FCS of them, FCSOK."""
    data = payload(12, 77)
    words = words_of(data)
    # The sender waits until the receiver is hunting: its hold-off needs 16
    # quiet cycles after the ERX_CTRL write (6.13.5 (d) rule 2).
    sender = [("DLY", dict(imm=100))]
    for i, word in enumerate(words):
        last = i == len(words) - 1
        sender += [("WAITP", dict(pin=13, val=1, tmo=0)),
                   ("CSRW", dict(csr=CSR["ETX_LAST" if last else "ETX_DATA"],
                                 ra=i + 1))]
    sender.append(("HALT", {}))
    image = {i: ISA.encode(n, **o) for i, (n, o) in enumerate(READER)}
    image.update({0x100 + i: ISA.encode(n, **o) for i, (n, o) in enumerate(sender)})
    m = Machine(image, features=("ETX", "ERX"), isa=ISA)
    m.host_write_debug(0, "r1", REN | NOCD)
    for i, word in enumerate(words):
        m.host_write_debug(1, "r%d" % (i + 1), word)
    m.host_set_run(0b11)
    reads = []
    for _ in range(4 * 8 * (8 + len(data) + 4) + 2000):
        level = m.uo_out & 1 if m.etx.busy else 0      # TD+; idle reads 0
        m.set_pad_inputs(ui_in=level)
        record = m.step_cycle()
        if record is not None and record.thread == 0 and record.mnemonic == "CSRR":
            reads.append((record.pc, record.val))
    assert split(reads) == [(words_of(with_fcs(data)), end_word(fcsok=1))]


# -------------------------------------------------- draft 0.12 (W-188)
def locking(oct_mode, **state):
    """A Q_HUNT state whose next cycle's first sample is the 41st mid
    crossing (r = 40): at OCT = 1 a rising crossing at p = 15 (err -1), at
    OCT = 0 at p = 3 (err -1, a hunt vote with K(40) = 256)."""
    base = dict(oct=oct_mode, rpos=15 if oct_mode else 3, rng=40, rpv=0,
                rmc=0)
    base.update(state)
    return hunt(**base)


@pytest.mark.parametrize("rfrq, half", [(0, 0), (1, 1), (-1, 0), (2, 1),
                                        (-2, -1), (3, 2), (-3, -1), (77, 39),
                                        (-78, -39), (8191, 4096),
                                        (-8191, -4095), (8190, 4095)])
def test_lock_halves_rfrq(rfrq, half):
    """6.13.5 chain rule, draft 0.12: a lock with OCT = 1 sets RFRQ <= RFRQ -
    (RFRQ >>> 1), ceil(RFRQ / 2) (the text's own values: 3 -> 2, -3 -> -1,
    +1 stays 1, -1 -> 0, +-8191 -> 4096, -4095); with OCT = 0 the lock
    leaves RFRQ alone.  ERX-16: never larger than ceil(|RFRQ| / 2), never
    the other sign."""
    b = feed(locking(1, rfrq=rfrq), [1] * 8)
    assert b.rph == E.Q_SFD and b.rfrq == half
    assert abs(half) <= (abs(rfrq) + 1) // 2 and half * rfrq >= 0
    b = feed(locking(0, rfrq=rfrq), [1, 1])
    assert b.rph == E.Q_SFD and b.rfrq == rfrq


@pytest.mark.parametrize("w, rph, rfrq, rdo", [
    (REN | OCT | NOCD, E.Q_HUNT, -150, 32),      # OCT kept, FOFF 0: halved
    (OCT | NOCD, E.Q_OFF, -150, 32),             # the same, to Q_OFF
    (REN | NOCD, E.Q_HUNT, 0, 0),                # OCT changed: both cleared
    (REN | OCT | NOCD | FOFF, E.Q_HUNT, 0, 32)])  # FOFF = 1: RFRQ cleared
def test_ctrl_write_at_the_edge_of_a_lock(w, rph, rfrq, rdo):
    """6.13.6, draft 0.12: a lock with OCT = 1 at the edge where an ERX_CTRL
    write commits still halves RFRQ (-301 -> -150) and loads RDO (dl 2, dh
    3: 32) in step 1, then the write restarts the hunt; RFRQ is the halved
    value if the write keeps OCT with w[4] == 0, else 0; RDO is cleared
    only by a change of OCT."""
    b = locking(1, rfrq=-301, ru0=2, rd0=0, ru1=3, rd1=0, rdo=-100)
    feed(b, [1] * 8, write=(E.CSR_ERX_CTRL, w))
    assert (b.rph, b.rfrq, b.rdo) == (rph, rfrq, rdo)
    assert (b.rhld, b.rqt, b.rng) == (1, 0, 0)


def test_sfd_block_hit_at_minus_7_whatever_t():
    """6.13.5, draft 0.12: a Q_SFD block end that reached -7 with t = -9 <
    -6 is a hit (RADJ -1, RVOTE 0), where draft 0.11 gave no hit; RFRQ is
    not touched in Q_SFD."""
    b = block(rph=E.Q_SFD, ren=1, nocd=1, oct=1, rpos=9, rpv=0, rmc=0,
              rbk=7, rmn=-6, rmx=-2, rvote=40, rfrq=1000)
    feed(b, [1] * 8)                         # crossing at p = 9: err -7
    assert (b.rmn, b.rmx, b.rbk) == (-7, -2, 0)
    assert (b.radj, b.rvote, b.rfrq) == (-1, 0, 1000)


def test_rlen_clears_at_the_sfd_and_counts_octets():
    """6.13.3 / 6.13.5 part (b), draft 0.12: RLEN is 0 after reset, cleared
    when the SFD is found, plus 1 at every completed octet in Q_DATA (old
    RWB 7 or 15) and held at 1519."""
    assert E.Erx().rlen == 0
    b = block(rph=E.Q_SFD, ren=1, nocd=1, rev=1, rbit=1, rsfr=0xAA, rlen=1519)
    feed(b, [0, 0])
    assert b.rph == E.Q_DATA and b.rlen == 0
    for start, after in ((0, (1, 2)), (1517, (1518, 1519)), (1518, (1519, 1519)),
                         (1519, (1519, 1519))):
        b = block(rph=E.Q_DATA, ren=1, nocd=1, rcrc=0xFFFFFFFF, rlen=start)
        seen = []
        for bit in octet_bits(b"\x5A\xC3"):
            b.rev, b.rbit = 1, bit
            feed(b, [0, 0])
            seen.append(b.rlen)
        assert seen == [start] * 7 + [after[0]] * 8 + [after[1]], start


@pytest.mark.parametrize("phase", [E.Q_HUNT, E.Q_SFD, E.Q_E1, E.Q_E2])
@pytest.mark.parametrize("w", [REN | NOCD, NOCD | FLUSH, REN | OCT | NOCD | FOFF])
def test_rlen_kept_by_ctrl_writes(phase, w):
    """6.13.6, draft 0.12: an ERX_CTRL write clears nothing but what it
    lists, so RLEN keeps its value (it is cleared at the SFD and by rst_n
    only): in Q_HUNT and Q_SFD after a long frame it stays 1519, and in
    Q_E1 / Q_E2 of a long frame the end word still reads LONG = 1."""
    b = block(rph=phase, ren=1, nocd=1, rlen=1519, rhld=1)
    feed(b, [0, 0], write=(E.CSR_ERX_CTRL, w))
    assert b.rlen == 1519
    while b.rph in (E.Q_E1, E.Q_E2):
        feed(b, [0, 0])
    if phase in (E.Q_E1, E.Q_E2):
        assert b.last_push[0] == 1 and b.last_push[1] >> 8 == 1


@pytest.mark.parametrize("rlen, long", [(1519, 1), (1518, 0), (0, 0)])
@pytest.mark.parametrize("cause", [0, 1, 2])
def test_end_word_long_bit(rlen, long, cause):
    """6.13.6, draft 0.12: the end word pushed in the Q_E2 cycle has bit 8
    LONG = (RLEN == 1519), whatever ended the frame, and bits 15:9 zero."""
    b = block(rph=E.Q_E2, ren=1, nocd=1, rlen=rlen, rcause=cause, rwb=3,
              roct=1, rcrcb=1)
    feed(b, [0, 0])
    assert b.fifo == [(1, end_word(drib=3, fcsok=1, cause=cause, long=long))]


@pytest.mark.parametrize("before, long", [(1518, 1), (1517, 0)])
@pytest.mark.parametrize("event", ["carrier", "write", "write+flush"])
def test_octet_completed_at_the_ending_edge(before, long, event):
    """6.13.10's bins, draft 0.12: the 1,519th (or 1,518th) octet completed
    by part (b) at the edge where the carrier is lost (cycle rule 1, CR == 0
    in the cycle) or where an ERX_CTRL write commits, with and without
    FLUSH: part (b) comes first, so RLEN counts it and the end word reads
    LONG = 1 (0 for the 1,518th), with CAUSE 1 or 2."""
    write = None
    if event == "carrier":
        b = block(rph=E.Q_DATA, ren=1, nocd=0, rlow=8, rwb=7, rlen=before)
    else:
        b = block(rph=E.Q_DATA, ren=1, nocd=1, rwb=7, rlen=before)
        write = (E.CSR_ERX_CTRL,
                 REN | NOCD | (FLUSH if event == "write+flush" else 0))
    b.rev, b.rbit, b.roct = 1, 1, 1
    feed(b, [0, 0], rxc=0, write=write)
    assert b.rph == E.Q_E1 and b.rlen == before + 1
    feed(b, [0, 0], rxc=0)                   # Q_E1: the lone octet
    feed(b, [0, 0], rxc=0)                   # Q_E2: the end word
    rqe, ew = b.last_push
    assert rqe == 1 and ew >> 8 == long
    assert (ew >> 6) & 3 == (1 if event == "carrier" else 2)
    assert ew & 0xF == 8                     # ONE, DRIB 0


@pytest.mark.parametrize("drib", [1, 7])
def test_1518_octets_with_dribble_bits_is_not_long(drib):
    """6.13.6, draft 0.12: dribble bits do not count, so a 1,518-octet frame
    with 1 to 7 more bits reads LONG = 0 (and FCSOK, DRIB as before)."""
    octets = with_fcs(payload(1514, 40 + drib))
    bits = frame_line_bits(octets) + [1, 0, 1, 1, 0, 0, 1][:drib]
    m, reads = receive(Line(bits), REN | NOCD | OCT)
    assert split(reads) == [(words_of(octets), end_word(drib=drib, fcsok=1))]


def test_long_frame_cut_by_the_carrier_then_a_short_frame():
    """A 1,530-octet frame whose carrier drops in its 1,526th octet ends
    with CAUSE 1 and LONG = 1 (more than 1,518 whole octets decoded before
    the end, 6.13.6), every decoded word delivered; the next frame, 64
    octets, starts RLEN from 0 at its SFD and reads LONG = 0."""
    octets = with_fcs(payload(1526, 5))
    line0 = Line(frame_line_bits(octets))
    e0 = cycle_of(mid(line0, 64 + 8 * 1525 + 3))
    one = Line(frame_line_bits(octets),
               rxc=lambda t: int(line0.start - 64 <= t < UNITS * e0))
    short = with_fcs(payload(60, 6))
    two = Line(frame_line_bits(short), start=int(one.end) + 2000)
    m, reads = receive(Train([one, two]), REN | OCT)
    end = e0 + 10                            # as test_carrier_lost_in_data
    bits = sum(1 for j in range(64, 64 + 8 * len(octets))
               if acts_at(one, j, 1) <= end)
    assert 8 * 1519 <= bits < 8 * 1526
    words = words_of(octets)[:bits // 16]
    if bits % 16 >= 8:
        words.append(octets[2 * (bits // 16)])
    ew = end_word(drib=bits % 8, one=int(bits % 16 >= 8), cause=1, long=1)
    assert split(reads) == [(words, ew), (words_of(short), end_word(fcsok=1))]


# ERX-15 and ERX-16 (6.13.11, proposed by draft 0.12) over whole edges of the
# model (parts (a) to (d), the FIFO, the CSR write) on random states.
def edge_state(rng):
    """A random whole-block state: ERX-10's line registers (as above) and
    part (b)'s, the FIFO, the carrier filter and the end sequence."""
    s = erx10_state(rng)
    s["rph"] = rng.choice((s["rph"],) * 3 + (E.Q_OFF, E.Q_E1, E.Q_E2))
    s.update(ren=rng.randrange(2), nocd=rng.randrange(2),
             rlow=rng.choice((0, 3, 7, 8, 8)), rqt=rng.randrange(17),
             rlen=rng.choice((0, 1, 700, 1517, 1518, 1519, 1519,
                              rng.randint(0, 1519))),
             rev=rng.choice((0, 1, 1, 2)), rwb=rng.choice((7, 15, rng.randrange(16))),
             rsw=rng.randrange(1 << 16), rcrc=rng.randrange(1 << 32),
             roct=rng.randrange(2), rcrcb=rng.randrange(2), rovf=rng.randrange(2),
             rcause=rng.randrange(3))
    if s["rph"] == E.Q_SFD and rng.random() < 0.5:
        s["rsfr"] = rng.choice((0xAA, 0xAB))         # one bit from the SFD
    if s["rph"] not in (E.Q_SFD, E.Q_DATA):
        s["rev"] = 0
    return s


def random_write(rng):
    kind = rng.random()
    if kind < 0.7:
        return None
    if kind < 0.9:
        return (E.CSR_ERX_CTRL, rng.randrange(32))
    return (E.CSR_ERX_STAT, rng.randrange(1 << 11))


def erx15_16_compare(seed, cases):
    """Counts of edges where ERX-15 or ERX-16 fails on the model, and of the
    events they cover."""
    rng = random.Random(seed)
    n = dict(edges=0, erx15=0, erx16=0, sfd=0, octets=0, saturated=0,
             ends=0, long_ends=0, locks=0, locks_written=0)
    for _ in range(cases):
        s = edge_state(rng)
        q = samples_for(rng, 8 if s["oct"] else 2)
        rxc, write = rng.randrange(2), random_write(rng)
        fifo = [(rng.randrange(2), rng.randrange(1 << 16))
                for _ in range(rng.choice((0, 0, 1, 2, 3, 4)))]
        bare = block(**s, fifo=list(fifo))       # the same edge, no write
        feed(bare, q, rxc)
        b = block(**s, fifo=list(fifo))
        feed(b, q, rxc, write)
        n["edges"] += 1
        # ERX-15 from the text: part (b) is the only writer of RLEN.
        sfd = (s["rph"] == E.Q_SFD and s["rev"] == 1
               and ((s["rbit"] << 7) | (s["rsfr"] >> 1)) == E.SFD)
        octet = s["rph"] == E.Q_DATA and s["rev"] == 1 and s["rwb"] in (7, 15)
        want = 0 if sfd else (min(s["rlen"] + 1, 1519) if octet else s["rlen"])
        n["sfd"] += sfd
        n["octets"] += octet
        n["saturated"] += octet and s["rlen"] == 1519
        ok15 = b.rlen == want and 0 <= b.rlen <= 1519
        if b.last_push is not None and b.last_push[0] == 1:
            n["ends"] += 1
            n["long_ends"] += s["rlen"] == 1519
            ok15 &= b.last_push[1] >> 8 == int(s["rlen"] == 1519)
        n["erx15"] += not ok15
        # ERX-16: a lock with OCT = 1 in step 1 (seen on the bare edge).
        if s["oct"] and s["rph"] == E.Q_HUNT and bare.rph == E.Q_SFD:
            f, half = s["rfrq"], s["rfrq"] - (s["rfrq"] >> 1)
            n["locks"] += 1
            if write is not None and write[0] == E.CSR_ERX_CTRL:
                n["locks_written"] += 1
                w = write[1]
                want16 = half if ((w >> 1) & 1) == s["oct"] and not (w >> 4) & 1 else 0
            else:
                want16 = half
            n["erx16"] += not (b.rfrq == want16 and erx16_holds(f, bare.rfrq))
    return n


@pytest.mark.parametrize("seed", range(2))
def test_erx15_erx16_on_random_edges(seed):
    """ERX-15 (RLEN changes only at the SFD, to 0, and at a completed octet
    in Q_DATA, by 1 up to 1519; every end word's bit 8 is RLEN == 1519 in
    its Q_E2 cycle and bits 15:9 are 0) and ERX-16 (a lock with OCT = 1
    halves RFRQ; with an ERX_CTRL write at that edge it is halved if the
    write keeps OCT and has w[4] == 0, else 0) on random states."""
    n = erx15_16_compare(seed, 5000)
    assert n["erx15"] == 0 and n["erx16"] == 0, n
    assert n["sfd"] and n["saturated"] and n["long_ends"] and n["locks_written"]
