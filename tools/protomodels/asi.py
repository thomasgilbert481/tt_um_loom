"""AS-Interface reference models for firmware/asi_master.loom and asi_slave.loom.

Written from open descriptions of AS-i (EN 50295 / IEC 62026-2), never from
the firmware. The standard and the AS-International "Complete
Specification" are not free; no figure below was read in them, and no
section number of theirs is cited. Every figure names where it was read;
those marked UNCHECKED were found in no open source and must be checked
against the standard.

* Bit time 6 us and the telegram lengths: the IDT ASI4U / ASI4U-E / ASI4U-F
  data sheet (Integrated Device Technology, 26 January 2016, renesas.com,
  read 2026-12-19), section 4.12.1: the end pulse comes "n = 13 (i.e., 78
  us)" after the first pulse in a master request and n = 6 (36 us) in a
  slave answer, and pulses come at multiples of 3 us (a half-bit). Also the
  Lenze E84DGFCA AS-i manual, section 7.1 (read): "1 bit time = 6 us",
  master calls of 14 bit times, slave answers of 7.
* Line code at the modem's logic side: ASI4U section 4.12.2 (read): idle
  is the high level; the information is a falling (0) or rising (1)
  transition in the middle of every bit; a telegram starts with the falling
  edge in the middle of its start bit and ends with the rising edge in the
  middle of its end bit. That is IEEE 802.3 Manchester (0 high then low,
  1 low then high). On the cable every transition becomes a current pulse
  (the alternating pulse modulation), negative for a falling edge: section
  4.12.1 (read) says the first pulse after a pause is negative and
  consecutive pulses alternate.
* Telegram fields: ASI4U Table 3.2 (read), in this column order: master
  request ST CB A4 A3 A2 A1 A0 I4 I3 I2 I1 I0 PB EB, slave answer ST I3 I2
  I1 I0 PB EB; data exchange is CB = 0, I4 = 0, I3..I0 the outputs (I3 is
  the select bit in extended address mode), the answer's I3..I0 the
  inputs. That the columns are the order on the wire is the reading this
  model takes (UNCHECKED against the standard). Parity, section 4.12.1
  (read): the sum of all information bits, start and end bits excluded and
  the parity bit included, is even.
* Receiver checks, ASI4U section 4.12.1 (read): Start_bit_error (the first
  pulse must be negative), Alternating_error, Timing_error (every pulse
  within -0.875 / +1.5 us of n * 3 us after the first), No_information_error
  (a pulse within -0.875 / +1.5 us of every n * 6 us), Parity_error,
  End_bit_error (the pulse at 78 or 36 us is positive) and Length_error (no
  signal in the bit time after a master request's end bit for a
  synchronised slave, in the three bit times after it for one that is not,
  and in the bit time after a slave answer's end bit). Section 4.12.2 gives
  the logic-level tolerance for the slave's addressing input: transitions
  within -1.0 / +2.0 us of n * 6 us after the first.
* Pauses. Lenze section 7.1 (read): the pause after the master call is
  typically 16 us for a synchronised slave and the master, when no answer
  has started by then, takes it as none; the pause after the answer is
  about 9 to 12 us (1.5 to 2 bit times). The master pause of 3 to 10 bit
  times (end of the request to the start of the answer) is UNCHECKED: no
  open source gave it. Its 3-bit lower end agrees with the ASI4U's length
  check for a slave that is not yet synchronised (bit times 15 to 17
  quiet); the Lenze typical 16 us is under it (an open point, listed in the
  firmware README). Wikipedia (AS-Interface, read): a 5 ms cycle for 31 slaves.

Levels: the models work on the Manchester-II level of the logic side, 1 =
idle (``line``). The chip's pins carry it inverted (the modem's active-high
setting, ASI4U Tables 4.6 and 4.21: 0 with no communication), and
:class:`AsiLink` does the inversion.

Time: every model works in clocks, and ``us`` is clocks per microsecond
(45.45 at the signed-off clock).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Optional, Sequence, Tuple

from tools.protomodels.bench import Drive, Lines, Model, pad_of

BIT_US = 6.0                        # ASI4U 4.12.1, Lenze 7.1 (read)
HALF_US = 3.0
REQUEST_BITS = 14                   # ST CB A4..A0 I4..I0 PB EB
ANSWER_BITS = 7                     # ST I3..I0 PB EB
PULSE_TOL = (-0.875, 1.5)           # ASI4U 4.12.1, every pulse (read)
LOGIC_TOL = (-1.0, 2.0)             # ASI4U 4.12.2, mid-bit transitions (read)
MASTER_PAUSE = (3 * BIT_US, 10 * BIT_US)    # end of request to answer (UNCHECKED)
SLAVE_PAUSE = (9.0, 12.0)           # end of answer to next request (Lenze 7.1, read)
LENZE_PAUSE1 = 16.0                 # typical master pause, synchronised slave (read)
NOSYNC_QUIET = 3 * BIT_US           # quiet after a request, unsynchronised slave (read)


def parity(bits: Sequence[int]) -> int:
    """1 when ``bits`` hold an odd number of 1s."""
    return sum(bits) & 1


def bits_of(value: int, n: int) -> List[int]:
    """``n`` bits of ``value``, most significant first."""
    return [(value >> (n - 1 - i)) & 1 for i in range(n)]


def request_bits(cb: int, address: int, info: int, flip_parity: bool = False) -> List[int]:
    """The 14 bits of a master request, ST first, parity made even."""
    body = [cb & 1] + bits_of(address, 5) + bits_of(info, 5)
    return [0] + body + [parity(body) ^ int(flip_parity), 1]


def answer_bits(data: int, flip_parity: bool = False) -> List[int]:
    """The 7 bits of a slave answer, ST first, parity made even."""
    body = bits_of(data, 4)
    return [0] + body + [parity(body) ^ int(flip_parity), 1]


def data_exchange(address: int, outputs: int) -> Tuple[int, int, int]:
    """``(cb, address, info)`` of a data exchange request: CB = 0, I4 = 0."""
    return 0, address & 31, outputs & 15


def host_word(cb: int, address: int, info: int) -> int:
    """The master's host command word (asi_master header): CB, A, I in 10:0."""
    return ((cb & 1) << 10) | ((address & 31) << 5) | (info & 31)


def half_levels(bits: Sequence[int]) -> List[int]:
    """Two line levels per bit: a 0 high then low, a 1 low then high."""
    out: List[int] = []
    for b in bits:
        out += [0, 1] if b else [1, 0]
    return out


# ----------------------------------------------------------------- frames
@dataclass
class Frame:
    """One telegram as seen on a wire, in line levels.

    ``first`` is the cycle of its first edge (the falling edge in the middle
    of the start bit), ``edges`` every ``(cycle, level after)`` from it on,
    ``bits`` the bits read (the start bit first), ``faults`` what the
    decoder found wrong. ``begin`` is the start of the start bit (half a
    bit before ``first``), ``end`` the end of the end bit (half a bit after
    its middle)."""

    first: int
    us: float
    edges: List[Tuple[int, int]] = field(default_factory=list)
    bits: List[int] = field(default_factory=list)
    faults: List[str] = field(default_factory=list)

    @property
    def begin(self) -> int:
        return int(round(self.first - HALF_US * self.us))

    @property
    def end(self) -> int:
        n = max(len(self.bits), 1)
        return int(round(self.first + ((n - 1) * BIT_US + HALF_US) * self.us))

    @property
    def valid(self) -> bool:
        """No fault, 7 or 14 bits, start bit 0, end bit 1."""
        return (not self.faults and len(self.bits) in (ANSWER_BITS, REQUEST_BITS)
                and self.bits[0] == 0 and self.bits[-1] == 1)

    @property
    def payload(self) -> int:
        """The bits between ST and PB: CB, A4..A0, I4..I0 or I3..I0."""
        v = 0
        for b in self.bits[1:-2]:
            v = (v << 1) | b
        return v

    @property
    def parity_ok(self) -> bool:
        return parity(self.bits[1:-1]) == 0

    def offsets_us(self) -> List[Tuple[float, int]]:
        """``(us after the first edge, level after)`` for every edge."""
        return [((c - self.first) / self.us, lvl) for c, lvl in self.edges]


class AsiDecoder:
    """Turns a wire's line level, clock by clock, into :class:`Frame`s.

    Idle is 1, so a telegram starts at a fall. Every edge is placed on the
    half-bit grid from the first one (``n = round(t / 3 us)``); an even
    ``n`` is the middle of bit ``n / 2``, whose value is the level after it.
    A bit with no middle edge, two edges on one grid point or a first edge
    that rises is a fault. A telegram closes after two quiet bit times at
    the idle level (the shortest pause is 1.5 bit times plus the half-bits
    on either side, 2.5)."""

    def __init__(self, us: float) -> None:
        self.us = us
        self.frames: List[Frame] = []
        self.on_frame: Optional[Callable[[Frame], None]] = None
        self._level = 1
        self._cur: Optional[Frame] = None

    def clock(self, level: int, cycle: int) -> None:
        cur = self._cur
        if level != self._level:
            self._level = level
            if cur is None:
                if level == 0:
                    self._cur = Frame(first=cycle, us=self.us, edges=[(cycle, 0)])
                return
            cur.edges.append((cycle, level))
        elif cur is not None and cycle - cur.edges[-1][0] >= 2 * BIT_US * self.us:
            if level == 0:
                cur.faults.append("held active")
            self._close(cur)

    def _close(self, cur: Frame) -> None:
        mids = {}
        for c, lvl in cur.edges[1:]:
            n = int(round((c - cur.first) / self.us / HALF_US))
            if n % 2 == 0:
                if n // 2 in mids:
                    cur.faults.append("two edges at bit %d" % (n // 2))
                mids[n // 2] = lvl
        last = max(mids) if mids else 0
        cur.bits = [0] + [mids.get(k, -1) for k in range(1, last + 1)]
        for k, b in enumerate(cur.bits):
            if b < 0:
                cur.faults.append("bit %d: no transition in its middle" % k)
        self.frames.append(cur)
        self._cur = None
        if self.on_frame is not None:
            self.on_frame(cur)


def check_tx(frame: Frame) -> List[str]:
    """Every edge of a telegram the chip sent against the ASI4U receiver's
    rules (section 4.12.1, module docstring): every edge within -0.875 /
    +1.5 us of a multiple of 3 us after the first, every mid-bit edge also
    within section 4.12.2's -1.0 / +2.0 us of its multiple of 6 us, a
    middle in every bit, the end bit's edge rising at 78 us (a request) or
    36 us (an answer)."""
    if not frame.valid:
        return ["not a valid telegram: %s %s" % (frame.bits, frame.faults)]
    faults = []
    for t, lvl in frame.offsets_us()[1:]:
        n = int(round(t / HALF_US))
        dev = t - n * HALF_US
        if not PULSE_TOL[0] <= dev <= PULSE_TOL[1]:
            faults.append("edge at %.3f us: %.3f us from %g" % (t, dev, n * HALF_US))
        if n % 2 == 0 and not LOGIC_TOL[0] <= dev <= LOGIC_TOL[1]:
            faults.append("mid-bit edge at %.3f us" % t)
    last = (len(frame.bits) - 1) * BIT_US
    t, lvl = frame.offsets_us()[-1]
    if abs(t - last) > PULSE_TOL[1] or lvl != 1:
        faults.append("end bit: last edge at %.3f us, level %d" % (t, lvl))
    return faults


def pause_us(before: Frame, after: Frame) -> float:
    """From the end of ``before``'s end bit to the start of ``after``'s
    start bit (half a bit before its first edge)."""
    return (after.begin - before.end) / before.us


# ------------------------------------------------------------- model nodes
class _Sender:
    """A node's own drive, in line levels: a schedule of level changes,
    idle (1) between telegrams."""

    def __init__(self, us: float) -> None:
        self.us = us
        self.level = 1
        self._plan: List[Tuple[int, int]] = []

    def send(self, begin: int, bits: Sequence[int], no_mid: Optional[int] = None,
             extra_bit: bool = False) -> int:
        """Drive ``bits`` from cycle ``begin`` (the start of the start bit),
        then idle; ``no_mid = k`` holds bit ``k``'s first-half level through
        its second half (no transition in its middle), ``extra_bit`` sends a
        0 after the end bit (a telegram one bit too long). Returns the end
        of the last bit."""
        levels = half_levels(list(bits) + ([0] if extra_bit else []))
        if no_mid is not None:
            levels[2 * no_mid + 1] = levels[2 * no_mid]
        t = float(begin)
        for lvl in levels:
            self._plan.append((int(round(t)), lvl))
            t += HALF_US * self.us
        end = int(round(t))
        self._plan.append((end, 1))
        self._plan.sort(key=lambda e: e[0])
        return end

    def clock(self, cycle: int) -> None:
        while self._plan and self._plan[0][0] <= cycle + 1:
            self.level = self._plan.pop(0)[1]


@dataclass
class Transfer:
    """A request a model master sent, and the answer that came back."""

    bits: List[int]
    begin: int
    end: int
    reply: Optional[Frame] = None


class AsiMasterNode:
    """A master as a model: sends requests (with injected errors) and
    attaches the first telegram from the slave after a request's end to its
    :class:`Transfer`."""

    def __init__(self, us: float) -> None:
        self.us = us
        self.tx = _Sender(us)
        self.decoder = AsiDecoder(us)
        self.decoder.on_frame = self._frame
        self.transfers: List[Transfer] = []
        self.cycle = 0

    @property
    def level(self) -> int:
        return self.tx.level

    def send(self, bits: Sequence[int], at: Optional[int] = None, **kw) -> Transfer:
        begin = self.cycle + 2 if at is None else at
        end = self.tx.send(begin, bits, **kw)
        tr = Transfer(list(bits), begin, end)
        self.transfers.append(tr)
        return tr

    def _frame(self, frame: Frame) -> None:
        for tr in reversed(self.transfers):
            if tr.end <= frame.first:
                if tr.reply is None:
                    tr.reply = frame
                break

    def clock(self, level: int, cycle: int) -> None:
        self.cycle = cycle
        self.decoder.clock(level, cycle)
        self.tx.clock(cycle)


class AsiSlaveNode:
    """A slave as a model at ``address`` with input bits ``inputs``: answers
    every valid, even-parity data exchange request to its address (CB = 0,
    I4 = 0) with ``inputs``, its start bit ``pause_us`` after the end of the
    request; anything else is not answered. ``flip_parity``, ``no_mid`` and
    ``extra_bit`` spoil the answer, ``silent`` sends none. ``requests``
    lists ``(frame, inputs answered or None)``; ``outputs`` the last I3..I0
    received."""

    def __init__(self, us: float, address: int, inputs: int = 0,
                 pause_us: float = 3 * BIT_US, flip_parity: bool = False,
                 no_mid: Optional[int] = None, extra_bit: bool = False,
                 silent: bool = False) -> None:
        self.us = us
        self.address = address
        self.inputs = inputs
        self.pause_us = pause_us
        self.flip_parity = flip_parity
        self.no_mid = no_mid
        self.extra_bit = extra_bit
        self.silent = silent
        self.outputs: Optional[int] = None
        self.tx = _Sender(us)
        self.decoder = AsiDecoder(us)
        self.decoder.on_frame = self._frame
        self.requests: List[Tuple[Frame, Optional[int]]] = []

    @property
    def level(self) -> int:
        return self.tx.level

    def _frame(self, frame: Frame) -> None:
        answer = None
        p = frame.payload
        if frame.valid and len(frame.bits) == REQUEST_BITS and frame.parity_ok \
                and (p >> 10) == 0 and ((p >> 5) & 31) == self.address \
                and (p >> 4) & 1 == 0:
            self.outputs = p & 15
            if not self.silent:
                answer = self.inputs
                begin = frame.end + int(round(self.pause_us * self.us))
                self.tx.send(begin, answer_bits(answer, self.flip_parity),
                             no_mid=self.no_mid, extra_bit=self.extra_bit)
        self.requests.append((frame, answer))

    def clock(self, level: int, cycle: int) -> None:
        self.decoder.clock(level, cycle)
        self.tx.clock(cycle)


class AsiLink(Model):
    """The modem's logic side on the bench: master to slave (``down``) and
    slave to master (``up``), each driven by a chip pin or a model node and
    decoded (:class:`AsiDecoder`).

    ``master`` and ``slave`` are each a model node or the chip, given as its
    ``(tx, rx)`` pins. The pins carry the line level inverted (the modem's
    active-high setting, module docstring). A wire from a chip pin carries
    in cycle ``c`` the pin as it was in cycle ``c - 1``; the chip's RX pin
    sees the other wire."""

    def __init__(self, us: float, master, slave) -> None:
        self.master, self.slave = master, slave
        self._pads = {}
        for name, end in (("master", master), ("slave", slave)):
            if isinstance(end, tuple):
                self._pads[name] = (pad_of(end[0]), pad_of(end[1]))
        self.down = AsiDecoder(us)
        self.up = AsiDecoder(us)
        self._chip = {"master": 0, "slave": 0}
        self.down_level = self.up_level = 1

    def _source(self, name: str, end) -> int:
        return 1 - self._chip[name] if name in self._pads else end.level

    def drive(self, drive: Drive, cycle: int) -> None:
        self.down_level = self._source("master", self.master)
        self.up_level = self._source("slave", self.slave)
        if "slave" in self._pads:
            drive.set(self._pads["slave"][1], 1 - self.down_level)
        if "master" in self._pads:
            drive.set(self._pads["master"][1], 1 - self.up_level)

    def observe(self, lines: Lines) -> None:
        for name, (tx, _) in self._pads.items():
            self._chip[name] = lines.get(tx)
        c = lines.cycle
        self.down.clock(self.down_level, c)
        self.up.clock(self.up_level, c)
        if "master" not in self._pads:
            self.master.clock(self.up_level, c)
        if "slave" not in self._pads:
            self.slave.clock(self.down_level, c)
