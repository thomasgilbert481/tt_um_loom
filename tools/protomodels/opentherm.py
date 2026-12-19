"""OpenTherm reference models for firmware/opentherm_master.loom and opentherm_slave.loom.

Written from the OpenTherm Protocol Specification v2.2 and an open
implementation, never from the firmware. The specification is published to
members of the OpenTherm Association only (opentherm.eu, checked
2026-12-18); the copies said to circulate could not be fetched, so no
figure below was read in it. Every figure names where it was read, and
those marked UNCHECKED are the author's recollection of v2.2 (section
numbers included) and must be checked against the document:

* Line code, read in the ihormelnyk OpenTherm Arduino library
  (github.com/ihormelnyk/opentherm_library, src/OpenTherm.cpp, master
  branch, read 2026-12-18): ``sendBit`` drives a 1 as the active state for
  500 us then idle for 500 us, a 0 the other way round, so the mid-bit
  transition is active to idle for a 1 (Manchester, bi-phase-L; v2.2
  section 4.3.1, UNCHECKED); ``sendRequestAsync`` sends a start bit 1, the
  32 bits from bit 31 down, a stop bit 1, then idles.
* Frame, read in the same file: parity in bit 31, message type
  ``(frame >> 28) & 7``, data id ``(frame >> 16) & 0xFF``, the value in
  bits 15:0; ``parity()`` counts the 1s, ``buildRequest`` sets bit 31 when
  the count is odd and ``isValidResponse`` wants an even count: even parity
  over all 32 bits. Bits 27:24 are spare (v2.2 section 4.2, UNCHECKED).
  Message types (v2.2 section 4.2.1, UNCHECKED; the library's enum is in
  OpenTherm.h, not read): master to slave READ-DATA 0, WRITE-DATA 1,
  INVALID-DATA 2; slave to master READ-ACK 4, WRITE-ACK 5, DATA-INVALID 6,
  UNKNOWN-DATAID 7. Data id 0 (v2.2 section 5.3.1, UNCHECKED): the master
  status in the high byte, the slave status in the low byte of a READ-ACK.
* Bit timing (v2.2 section 4.3.1, UNCHECKED): 1000 bit/s; mid-bit
  transitions 900 to 1150 us apart; a transition at a bit boundary 400 to
  650 us after the mid-bit transition before it. The library's receiver
  (``handleInterrupt``, read) takes an edge more than 750 us after the last
  mid-bit edge as the next mid-bit edge and ignores the edges between;
  :func:`check_library_rx` applies that rule.
* Communication timing (v2.2 section 4.3.2, UNCHECKED): the master sends
  a request at least once a second; the slave answers 20 to 800 ms after
  the end of the request; the master waits at least 100 ms after an answer
  before the next request; a frame with a parity or coding error is not
  answered. The library (``process``, read) waits 100 ms after an answer
  as master and 20 ms as slave, and times out after 1 s, not 800 ms.

Polarity: every model works on the logic level of the interface, 1 the
active state (the master's high current, the slave's high voltage), 0 idle,
which is what the chip's pins carry (program headers).

Time: every model works in clocks, and ``us`` is clocks per microsecond. At
the standard rate on the signed-off 45.45 MHz clock ``us = 45.45``; the RTL
tests run the whole link faster, with every figure scaled
(:func:`scale_for`).

:class:`OtLink` is the bench model: the two wires of the point-to-point
link, master to slave (``down``) and slave to master (``up``), each driven
by a chip pin or a model node and decoded by an :class:`OtDecoder`.
:class:`OtMasterNode` and :class:`OtSlaveNode` are the two ends as models.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from tools.protomodels.bench import Drive, Lines, Model, PinSpec, pad_of

HALF_US = 500.0                     # 1000 bit/s
BIT_US = 1000.0
MID_PERIOD = (900.0, 1150.0)        # mid-bit to mid-bit (UNCHECKED)
BOUNDARY = (400.0, 650.0)           # mid-bit to a boundary edge (UNCHECKED)
LIBRARY_GAP = 750.0                 # the library receiver's threshold (read)
SLAVE_ANSWER = (20_000.0, 800_000.0)    # end of request to answer (UNCHECKED)
MASTER_GAP = 100_000.0              # answer to next request, least (UNCHECKED)
REQUEST_PERIOD = 1_000_000.0        # request to request, most (UNCHECKED)
NBITS = 34                          # start, 32, stop

READ_DATA, WRITE_DATA, INVALID_DATA = 0, 1, 2
READ_ACK, WRITE_ACK, DATA_INVALID, UNKNOWN_DATAID = 4, 5, 6, 7
STATUS = 0                          # data id 0


def scale_for(half_clocks: float) -> float:
    """Clocks per microsecond for a link whose half-bit is ``half_clocks``."""
    return half_clocks / HALF_US


def parity(value: int) -> int:
    """1 when the 32-bit ``value`` has an odd number of 1s."""
    return bin(value & 0xFFFFFFFF).count("1") & 1


def make_frame(msg_type: int, data_id: int, value: int, spare: int = 0) -> int:
    """A 32-bit frame with the parity bit set for even parity."""
    f = ((msg_type & 7) << 28) | ((spare & 15) << 24) | ((data_id & 0xFF) << 16) \
        | (value & 0xFFFF)
    return f | (parity(f) << 31)


def msg_type(frame: int) -> int:
    return (frame >> 28) & 7


def data_id(frame: int) -> int:
    return (frame >> 16) & 0xFF


def frame_bits(frame: int) -> List[int]:
    """Start bit, 32 bits from bit 31 down, stop bit."""
    return [1] + [(frame >> (31 - i)) & 1 for i in range(32)] + [1]


def half_levels(bits: Sequence[int]) -> List[int]:
    """Two levels per bit: a 1 is active then idle, a 0 idle then active."""
    out: List[int] = []
    for b in bits:
        out += [1, 0] if b else [0, 1]
    return out


# ----------------------------------------------------------------- frames
@dataclass
class Frame:
    """One frame as seen on a wire.

    ``edges`` are ``(cycle, level after)``, the first the start bit's rise;
    ``intervals`` are ``(clocks, halves)`` between consecutive edges (halves
    1 or 2 as read, 0 a violation); ``mids`` the cycles of the mid-bit edges
    and ``bounds`` ``(cycle, previous mid-bit cycle)`` for every bit-boundary
    edge after the first; ``end`` the end of the last bit (its mid-bit edge
    plus a nominal half-bit)."""

    start: int
    edges: List[Tuple[int, int]] = field(default_factory=list)
    bits: List[int] = field(default_factory=list)
    intervals: List[Tuple[int, int]] = field(default_factory=list)
    mids: List[int] = field(default_factory=list)
    bounds: List[Tuple[int, int]] = field(default_factory=list)
    violation: bool = False
    end: int = 0

    @property
    def valid(self) -> bool:
        """34 bits, start and stop bits 1, no violation."""
        return (not self.violation and len(self.bits) == NBITS
                and self.bits[0] == 1 and self.bits[-1] == 1)

    @property
    def value(self) -> int:
        v = 0
        for b in self.bits[1:33]:
            v = (v << 1) | b
        return v

    @property
    def parity_ok(self) -> bool:
        return parity(self.value) == 0


class OtDecoder:
    """Turns a wire's level, clock by clock, into :class:`Frame`s.

    Idle is 0, so a frame starts at a rise, on a bit boundary. An interval
    under 1.5 nominal half-bits is one half-bit, under 2.5 two (only from a
    mid-bit edge), anything else a violation; the level after a mid-bit edge
    is the bit inverted. A frame closes when the wire has been idle for 1.5
    nominal bits (the next frame is 20 ms or more away)."""

    def __init__(self, us: float) -> None:
        self.us = us
        self.half = HALF_US * us
        self.frames: List[Frame] = []
        self.on_frame: Optional[Callable[[Frame], None]] = None
        self._level = 0
        self._cur: Optional[Frame] = None
        self._mid = False

    def clock(self, level: int, cycle: int) -> None:
        cur = self._cur
        if level != self._level:
            self._level = level
            if cur is None:
                if level == 1:
                    self._cur = Frame(start=cycle, edges=[(cycle, 1)])
                    self._mid = False
                return
            self._edge(cur, level, cycle)
        elif cur is not None and level == 0 and \
                cycle - cur.edges[-1][0] >= 3 * self.half:
            self._close(cur)
        elif cur is not None and cycle - cur.edges[-1][0] >= 3 * self.half:
            cur.violation = True            # held active

    def _edge(self, cur: Frame, level: int, cycle: int) -> None:
        d = cycle - cur.edges[-1][0]
        cur.edges.append((cycle, level))
        if cur.violation:
            cur.intervals.append((d, 0))
            return
        n = 1 if d < 1.5 * self.half else 2 if d < 2.5 * self.half else 0
        if n == 0 or (n == 2 and not self._mid):
            cur.violation = True
            cur.intervals.append((d, 0))
            return
        cur.intervals.append((d, n))
        if n == 1:
            self._mid = not self._mid
        if self._mid:
            cur.mids.append(cycle)
            cur.bits.append(1 - level)
        else:
            cur.bounds.append((cycle, cur.mids[-1]))

    def _close(self, cur: Frame) -> None:
        last = cur.edges[-1][0]
        cur.end = int(round(last + self.half)) if self._mid else last
        self.frames.append(cur)
        self._cur = None
        if self.on_frame is not None:
            self.on_frame(cur)


def check_tx(frame: Frame, us: float) -> List[str]:
    """Every bit time of ``frame`` against v2.2 section 4.3.1 (UNCHECKED
    figures, module docstring): mid-bit to mid-bit in ``MID_PERIOD``, every
    boundary edge (the start bit's rise included, measured to its mid-bit
    edge) within ``BOUNDARY`` of the mid-bit edge next to it."""
    faults = []
    if not frame.valid:
        return ["not a valid frame"]
    for i, (a, b) in enumerate(zip(frame.mids, frame.mids[1:])):
        t = (b - a) / us
        if not MID_PERIOD[0] <= t <= MID_PERIOD[1]:
            faults.append("bit %d: mid-bit period %.1f us" % (i + 1, t))
    first = (frame.mids[0] - frame.start) / us
    if not BOUNDARY[0] <= first <= BOUNDARY[1]:
        faults.append("start bit: first half %.1f us" % first)
    for c, mid in frame.bounds:
        t = (c - mid) / us
        if not BOUNDARY[0] <= t <= BOUNDARY[1]:
            faults.append("boundary at %d: %.1f us after mid-bit" % (c, t))
    return faults


def check_library_rx(frame: Frame, us: float) -> List[str]:
    """The ihormelnyk receiver's rule (read): every mid-bit edge more than
    750 us after the one before, every boundary edge less than 750 us after
    its mid-bit edge, the first mid-bit edge less than 750 us after the
    start bit's rise."""
    faults = []
    if (frame.mids[0] - frame.start) / us >= LIBRARY_GAP:
        faults.append("start bit too long")
    for a, b in zip(frame.mids, frame.mids[1:]):
        if (b - a) / us <= LIBRARY_GAP:
            faults.append("mid-bit edges %.1f us apart" % ((b - a) / us))
    for c, mid in frame.bounds:
        if (c - mid) / us >= LIBRARY_GAP:
            faults.append("boundary %.1f us after mid-bit" % ((c - mid) / us))
    return faults


def gap_us(before: Frame, after: Frame, us: float) -> float:
    """From the end of ``before``'s stop bit to ``after``'s first edge."""
    return (after.start - before.end) / us


# ------------------------------------------------------------- model nodes
class _Sender:
    """A node's own drive: a schedule of level changes, idle (0) between."""

    def __init__(self, us: float) -> None:
        self.us = us
        self.level = 0
        self._plan: List[Tuple[int, int]] = []

    def schedule(self, start: int, levels: Sequence[int],
                 halves_us: Sequence[float]) -> int:
        """Drive ``levels``, one per half-bit of ``halves_us``, from cycle
        ``start``, then idle. Returns the end cycle."""
        t = float(start)
        for lvl, h in zip(levels, halves_us):
            self._plan.append((int(round(t)), lvl))
            t += h * self.us
        end = int(round(t))
        self._plan.append((end, 0))
        self._plan.sort(key=lambda e: e[0])
        return end

    def busy(self) -> bool:
        return bool(self._plan)

    def clock(self, cycle: int) -> None:
        while self._plan and self._plan[0][0] <= cycle + 1:
            self.level = self._plan.pop(0)[1]


def send_frame(tx: _Sender, frame: int, start: int, half_us: float = HALF_US,
               bad_half: Optional[Tuple[int, float]] = None) -> int:
    """Schedule the 34-bit frame of the 32-bit ``frame`` (sent as given,
    parity included); ``bad_half = (i, us)`` makes half-bit ``i`` that long."""
    levels = half_levels(frame_bits(frame))
    halves = [half_us] * len(levels)
    if bad_half is not None:
        halves[bad_half[0]] = bad_half[1]
    return tx.schedule(start, levels, halves)


class BoilerState:
    """A slave's answers (v2.2 section 4.2.1 and 5, UNCHECKED): READ-DATA of
    a known id is READ-ACK with its value, of data id 0 READ-ACK with the
    master's status byte echoed high and the slave's status low; WRITE-DATA
    of a known id is WRITE-ACK with the value written; any other id is
    UNKNOWN-DATAID with the request's value."""

    def __init__(self, values: Optional[Dict[int, int]] = None,
                 slave_status: int = 0x0A) -> None:
        self.values = dict(values or {25: 0x3C80})      # id 25 boiler water temp
        self.slave_status = slave_status & 0xFF

    def answer(self, request: int) -> int:
        t, i, v = msg_type(request), data_id(request), request & 0xFFFF
        if i == STATUS and t == READ_DATA:
            return make_frame(READ_ACK, i, (v & 0xFF00) | self.slave_status)
        if i in self.values and t == READ_DATA:
            return make_frame(READ_ACK, i, self.values[i])
        if i in self.values and t == WRITE_DATA:
            self.values[i] = v
            return make_frame(WRITE_ACK, i, v)
        return make_frame(UNKNOWN_DATAID, i, v)


@dataclass
class Transfer:
    """A request a model master sent, and the answer that came back."""

    request: int
    start: int
    end: int
    reply: Optional[Frame] = None


class OtMasterNode:
    """A master as a model: sends requests with a settable half-bit and
    injected errors, and attaches the first frame from the slave after a
    request's end to its :class:`Transfer`."""

    def __init__(self, us: float, half_us: float = HALF_US) -> None:
        self.us = us
        self.half_us = half_us
        self.tx = _Sender(us)
        self.decoder = OtDecoder(us)
        self.decoder.on_frame = self._frame
        self.transfers: List[Transfer] = []
        self.cycle = 0

    @property
    def level(self) -> int:
        return self.tx.level

    def send(self, frame: int, at: Optional[int] = None,
             bad_half: Optional[Tuple[int, float]] = None) -> Transfer:
        start = self.cycle + 2 if at is None else at
        end = send_frame(self.tx, frame, start, self.half_us, bad_half)
        tr = Transfer(frame, start, end)
        self.transfers.append(tr)
        return tr

    def _frame(self, frame: Frame) -> None:
        for tr in reversed(self.transfers):
            if tr.end <= frame.start:
                if tr.reply is None:
                    tr.reply = frame
                break

    def clock(self, level: int, cycle: int) -> None:
        self.cycle = cycle
        self.decoder.clock(level, cycle)
        self.tx.clock(cycle)


class OtSlaveNode:
    """A slave as a model (:class:`BoilerState`): answers every valid
    request with even parity and a master-to-slave message type,
    ``answer_us`` after the end of its stop bit, with half-bits of
    ``half_us``; frames with an error are not answered. ``flip_parity``
    sends the answer with its parity bit inverted, ``bad_half = (i, us)``
    makes its half-bit ``i`` that long, ``silent`` sends none. ``requests`` lists ``(frame, answer or None)``."""

    def __init__(self, us: float, answer_us: float = 30_000.0,
                 half_us: float = HALF_US, state: Optional[BoilerState] = None,
                 flip_parity: bool = False, silent: bool = False,
                 bad_half: Optional[Tuple[int, float]] = None) -> None:
        self.us = us
        self.answer_us = answer_us
        self.half_us = half_us
        self.state = state or BoilerState()
        self.flip_parity = flip_parity
        self.silent = silent
        self.bad_half = bad_half
        self.tx = _Sender(us)
        self.decoder = OtDecoder(us)
        self.decoder.on_frame = self._frame
        self.requests: List[Tuple[Frame, Optional[int]]] = []

    @property
    def level(self) -> int:
        return self.tx.level

    def _frame(self, frame: Frame) -> None:
        answer = None
        if frame.valid and frame.parity_ok and msg_type(frame.value) < 4 \
                and not self.silent:
            answer = self.state.answer(frame.value)
            sent = answer ^ (1 << 31) if self.flip_parity else answer
            start = frame.end + int(round(self.answer_us * self.us))
            send_frame(self.tx, sent, start, self.half_us, self.bad_half)
        self.requests.append((frame, answer))

    def clock(self, level: int, cycle: int) -> None:
        self.decoder.clock(level, cycle)
        self.tx.clock(cycle)


class OtLink(Model):
    """The link on the bench: two wires, master to slave (``down``) and
    slave to master (``up``).

    ``master`` and ``slave`` are each a model node or the chip, given as its
    ``(tx, rx)`` pins. A wire from a chip pin carries in cycle ``c`` the pin
    as it was in cycle ``c - 1`` (the interface's delay, a clock here); the
    chip's RX pin sees the other wire. :attr:`down` and :attr:`up` decode
    the two wires (:class:`OtDecoder`)."""

    def __init__(self, us: float, master, slave) -> None:
        self.master, self.slave = master, slave
        self._pads = {}
        for name, end in (("master", master), ("slave", slave)):
            if isinstance(end, tuple):
                self._pads[name] = (pad_of(end[0]), pad_of(end[1]))
        self.down = OtDecoder(us)
        self.up = OtDecoder(us)
        self._chip = {"master": 0, "slave": 0}
        self.down_level = self.up_level = 0

    def _source(self, name: str, end) -> int:
        return self._chip[name] if name in self._pads else end.level

    def drive(self, drive: Drive, cycle: int) -> None:
        self.down_level = self._source("master", self.master)
        self.up_level = self._source("slave", self.slave)
        if "slave" in self._pads:
            drive.set(self._pads["slave"][1], self.down_level)
        if "master" in self._pads:
            drive.set(self._pads["master"][1], self.up_level)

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
