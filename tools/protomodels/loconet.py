"""LocoNet reference models: the bus, a node, a decoder and timing checks.

Written from the specification, not from the firmware:

* Digitrax, "LocoNet Personal Use Edition 1.0" (LOCOPE1.PDF, 15 pages):
  page 3, "NETWORK Timing": 1 start bit, 8 data bits LSB first, 1 stop
  bit; "bit times are 60.0 uSecs" (16.66 kbaud) +- 1.5 %; bytes may be
  sent back to back. Page 3, "Electrical": a wired-OR open-collector line,
  idle high (MARK = 1), one pull-up. Page 4: carrier detect is active on
  any low level and times out 20 bit times (CD BACKOFF) after it; a node
  seizes the line once CD BACKOFF has elapsed "from the last space level
  seen", plus 6 bit times (MASTER delay) for every device but the master,
  plus on a first attempt a PRIORITY delay of up to 20 bit times, which
  is decremented by 1 bit time for each further attempt; every
  transmitter checks its transmit echo, bit by bit or byte by byte, and on
  a difference forces a BREAK of 15 bit times low and decrements its
  attempt count; receivers treat the break as bad framing and reset their
  message parsers; a device makes at least 25 attempts. Page 6: a byte with
  bit 7 set is an opcode and only the first byte of a message has it;
  opcode bits 6:5 give the length (2, 4 or 6 bytes with the check byte,
  or "N bytes, where next byte in message is a 7 bit BYTE COUNT"); the
  check byte is the ones' complement of the XOR of the other bytes, so
  the XOR of a good message is 0xFF. Page 8: OPC_GPON 0x83 (global power
  on); page 10: OPC_LOCO_SPD 0xA0, <A0><SLOT><SPD><CHK>.
* The MRRwA LocoNet library (github.com/mrrwa/LocoNet): LocoNet.h lines
  102-107 (LN_CARRIER_TICKS 20, LN_MASTER_DELAY 6, LN_INITIAL_PRIO_DELAY
  20, LN_BACKOFF_MIN 26, LN_BACKOFF_INITIAL 46, LN_BACKOFF_MAX 56, in bit
  times); utility/ln_sw_uart.h lines 150-151 (LN_COLLISION_TICKS 15,
  LN_TX_RETRIES_MAX 25); utility/ln_sw_uart.cpp about lines 315-387 (a
  collision drives TX low until LN_COLLISION_TICKS bit times have passed,
  then counts carrier-detect back-off again); LocoNet.cpp send(), about
  lines 237-265 (up to LN_TX_RETRIES_MAX tries, the priority delay one
  less after each failed try, not below LN_BACKOFF_MIN). The .cpp line
  numbers were counted by hand: unchecked to +- a few lines.
* Not checked against the text: the count byte is the whole message
  length with the opcode and the check byte (the page-6 wording says only
  "7 bit BYTE COUNT"; the MRRwA length function was not read), and the
  point the idle time is measured from is taken as the later of the end
  of the last low level and the end of the last stop bit (the
  specification says the last low level; the later point is never
  shorter).

:class:`LocoNetBus` is the bench model: the line is the AND of the chip's
TX pins (as registered one clock earlier, the driver loop delay), every
model node's drive and a :class:`Jammer`, which forces a collision by
pulling the line low over one chosen bit of a chosen byte. Every chip RX
pin sees the line. :class:`LocoNetNode` is a peer with its own clock that
follows the access rules above; :class:`LocoNetDecoder` turns the line
into bytes, breaks and messages; the ``check_*`` functions are the timing
checks the tests apply.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Deque, Iterable, List, Optional, Sequence, Tuple

from tools.protomodels.bench import Drive, Lines, Model, PinSpec, pad_of

BIT_US = 60.0               # page 3
BIT_TOL = 0.015             # page 3: +- 1.5 %
CARRIER_BITS = 20           # page 4, CD BACKOFF; LocoNet.h l.102
MASTER_BITS = 6             # page 4; LocoNet.h l.103
PRIORITY_MAX = 20           # page 4, "up to 20"; LocoNet.h l.104
BREAK_BITS = 15             # page 4; ln_sw_uart.h l.150
ATTEMPTS = 25               # page 4, "at least 25"; ln_sw_uart.h l.151
OPC_GPON = 0x83             # page 8
OPC_LOCO_SPD = 0xA0         # page 10


def bit_clocks(clock: float) -> float:
    """One 60 us bit in clocks of ``clock`` Hz."""
    return clock * BIT_US * 1e-6


def access_bits(priority: int) -> int:
    """Bit times of idle a non-master node needs before it starts, with a
    priority delay of ``priority`` bit times (page 4)."""
    return CARRIER_BITS + MASTER_BITS + priority


def check_byte(data: Iterable[int]) -> int:
    """The check byte: the ones' complement of the XOR of ``data`` (page 6)."""
    x = 0
    for b in data:
        x ^= b
    return (~x) & 0xFF


def xor_ok(message: Iterable[int]) -> bool:
    x = 0
    for b in message:
        x ^= b
    return x == 0xFF


def frame(data: Sequence[int]) -> List[int]:
    """Opcode and data with the check byte appended."""
    return list(data) + [check_byte(data)]


def length_of(opcode: int, count: Optional[int] = None) -> Optional[int]:
    """The whole length of a message with ``opcode`` (page 6); for the
    0xE0..0xFF group the count byte, or None while it is not known."""
    code = (opcode >> 5) & 3
    if code < 3:
        return 2 * code + 2
    return count


def byte_bits(value: int) -> List[int]:
    """The ten line levels of one byte: start, 8 data bits LSB first, stop."""
    return [0] + [(value >> i) & 1 for i in range(8)] + [1]


# ---------------------------------------------------------------- decoding
@dataclass
class ByteOnBus:
    """One byte as it crossed the line: its start edge, every edge in it
    (``(cycle, level)``), its value and whether its stop bit was high."""

    start: int
    T: float
    edges: List[Tuple[int, int]] = field(default_factory=list)
    value: int = 0
    framing_ok: bool = True

    @property
    def end(self) -> float:
        """Where its stop bit ends."""
        return self.start + 10 * self.T


@dataclass
class Message:
    """Bytes the page-6 rules group into one message, and the verdict:
    ``good``, ``ckerr`` (XOR not 0xFF) or ``cut`` (an opcode before the
    last byte, a count under 3, a break, or a data byte outside any
    message)."""

    bytes: List[ByteOnBus]
    status: str = "open"

    @property
    def values(self) -> List[int]:
        return [b.value for b in self.bytes]

    @property
    def start(self) -> int:
        return self.bytes[0].start

    @property
    def end(self) -> float:
        return self.bytes[-1].end


class LocoNetDecoder:
    """Decodes the line at a bit time of ``T`` clocks as a LocoNet
    receiver: each byte from the falling edge of its start bit, each bit
    sampled at its middle; a stop bit read low is a framing error (a break),
    after which the line must go high again before a start bit counts.
    :attr:`lows` lists every low run as ``(first cycle, first high cycle)``."""

    def __init__(self, T: float) -> None:
        self.T = float(T)
        self.bytes: List[ByteOnBus] = []
        self.messages: List[Message] = []
        self.lows: List[Tuple[int, int]] = []
        self.prev = 1
        self.last_low = -1             # the line counts as idle from cycle 0
        self._low_from = 0
        self._byte: Optional[ByteOnBus] = None
        self._samples: List[int] = []
        self._next = 0.0
        self._wait_high = False
        self._msg: Optional[Message] = None
        self._len: Optional[int] = None

    def feed(self, level: int, cycle: int) -> None:
        """The line level during ``cycle``."""
        if level == 0:
            self.last_low = cycle
        if level != self.prev:
            if level == 0:
                self._low_from = cycle
            else:
                self.lows.append((self._low_from, cycle))
                self._wait_high = False
            if self._byte is not None:
                self._byte.edges.append((cycle, level))
            elif level == 0 and not self._wait_high:
                self._byte = ByteOnBus(cycle, self.T, edges=[(cycle, 0)])
                self._samples = []
                self._next = cycle + 0.5 * self.T
            self.prev = level
        if self._byte is not None and cycle >= self._next:
            self._sample(level)

    @property
    def busy(self) -> bool:
        """A byte is being received, or the line is held low."""
        return self._byte is not None or self.prev == 0

    def idle_since(self) -> float:
        """Where the current idle began: the end of the last stop bit or
        the end of the last low level, whichever is later."""
        end = self.bytes[-1].end if self.bytes else -1e9
        return max(end, self.last_low + 1.0)

    def breaks(self, min_bits: float = 10.0) -> List[Tuple[int, int]]:
        """Low runs of at least ``min_bits`` bit times: longer than any byte."""
        return [(a, b) for a, b in self.lows if b - a >= min_bits * self.T]

    def _sample(self, level: int) -> None:
        byte = self._byte
        self._samples.append(level)
        k = len(self._samples)
        if k == 1 and level:
            self._byte = None                   # a glitch, not a start bit
            return
        if k < 10:
            self._next = byte.start + (k + 0.5) * self.T
            return
        byte.value = sum(bit << i for i, bit in enumerate(self._samples[1:9]))
        byte.framing_ok = level == 1
        self._byte = None
        self.bytes.append(byte)
        if not byte.framing_ok:
            self._wait_high = level == 0
            self._close("cut")
            return
        self._parse(byte)

    def _close(self, status: str) -> None:
        if self._msg is not None:
            self._msg.status = status
            self.messages.append(self._msg)
        self._msg = None
        self._len = None

    def _parse(self, byte: ByteOnBus) -> None:
        b = byte.value
        if b & 0x80:
            if self._msg is not None:
                self._close("cut")
            self._msg = Message([byte])
            self._len = length_of(b)
            return
        if self._msg is None:
            self._msg = Message([byte])
            self._close("cut")
            return
        self._msg.bytes.append(byte)
        n = len(self._msg.bytes)
        if self._len is None and n == 2:
            self._len = b
            if b < 3:
                self._close("cut")
                return
        if self._len is not None and n == self._len:
            self._close("good" if xor_ok(self._msg.values) else "ckerr")


# ------------------------------------------------------------------ checks
def check_bytes(msg: Message, T: float, *, tol: float = BIT_TOL,
                slack: float = 8) -> List[str]:
    """What is wrong with the bytes of ``msg`` as one sender's message at a
    bit time of ``T`` clocks: every edge of every byte on the bit grid its
    start edge sets, within ``tol`` of the elapsed time plus ``slack``
    clocks (the sender's slot grid); every stop bit high. An empty list
    means it is good."""
    bad = []
    for byte in msg.bytes:
        if not byte.framing_ok:
            bad.append("framing at %d" % byte.start)
        for cycle, _ in byte.edges:
            k = round((cycle - byte.start) / T)
            off = cycle - byte.start - k * T
            if abs(off) > tol * k * T + slack:
                bad.append("edge %d of byte at %d off by %.1f" % (k, byte.start, off))
    return bad


def bit_times(msg: Message, T: float) -> List[float]:
    """Every interval between two edges inside the bytes of ``msg``, in
    clocks per bit (each interval divided by its whole number of bits)."""
    out = []
    for byte in msg.bytes:
        cycles = [c for c, _ in byte.edges]
        for a, b in zip(cycles, cycles[1:]):
            n = round((b - a) / T)
            if n:
                out.append((b - a) / n)
    return out


def check_access(idle_from: float, start: int, priority: int, T: float) -> bool:
    """A message whose start edge is ``start`` waited at least its access
    time (CARRIER + MASTER + ``priority`` bit times) after the line went
    idle at ``idle_from``."""
    return start - idle_from >= access_bits(priority) * T


def check_break(low: Tuple[int, int], T: float, *, slack: float = 0.6) -> bool:
    """A low run is a break of 15 bit times: at least 15, at most 15 +
    ``slack`` (the sender's grid)."""
    n = (low[1] - low[0]) / T
    return BREAK_BITS <= n <= BREAK_BITS + slack


# --------------------------------------------------------------------- nodes
@dataclass
class Sent:
    """A message a model node was asked to send and what became of it."""

    values: List[int]
    priority: int
    collisions: int = 0
    starts: List[int] = field(default_factory=list)  # every attempt's start edge
    done: bool = False
    gave_up: bool = False


class LocoNetNode:
    """A LocoNet node with its own clock: its bit is ``T (1 + clock_error)``
    clocks. :meth:`send` queues a message; the node starts it once the line
    has been idle for CARRIER + MASTER + its priority delay, reads every bit
    back at its middle and, on a difference, holds the line low for the
    15-bit break, lowers its priority delay by one bit time (to 0) and tries
    again after the next access time, giving up after :data:`ATTEMPTS`. It
    decodes the line in :attr:`decoder`."""

    def __init__(self, T: float, *, clock_error: float = 0.0,
                 priority: int = PRIORITY_MAX) -> None:
        self.T = float(T) * (1 + clock_error)
        self.priority = priority
        self.decoder = LocoNetDecoder(self.T)
        self.queue: Deque[Sent] = deque()
        self.sent: List[Sent] = []
        self.level = 1                  # what the node drives next cycle
        self._prio = priority
        self._bits: List[Tuple[float, float, int]] = []  # (start, middle, bit)
        self._current: Optional[Sent] = None
        self._k = 0
        self._break_until: Optional[float] = None

    def send(self, data: Sequence[int], *, checksum_error: bool = False,
             raw: bool = False) -> Sent:
        """Queue ``data`` with its check byte (spoiled on request), or the
        bytes of ``data`` exactly as given with ``raw``."""
        values = list(data) if raw else frame(data)
        if checksum_error:
            values[-1] ^= 0x01
        job = Sent(values, self.priority)
        if not self.queue and self._current is None:
            self._prio = self.priority
        self.queue.append(job)
        return job

    def _start(self, t0: float, job: Sent) -> None:
        self._current = job
        job.starts.append(int(round(t0)))
        t = t0
        bits: List[Tuple[float, float, int]] = []
        for value in job.values:
            for bit in byte_bits(value):
                bits.append((t, t + 0.5 * self.T, bit))
                t += self.T
        self._bits = bits
        self._k = 0

    def _collide(self, cycle: int) -> None:
        job = self._current
        job.collisions += 1
        self._bits = []
        self._current = None
        self._break_until = cycle + 1 + BREAK_BITS * self.T
        self.level = 0
        self._prio = max(self._prio - 1, 0)
        if job.collisions >= ATTEMPTS:
            job.gave_up = True
            self.queue.popleft()
            self._prio = self.priority

    def clock(self, bus: int, cycle: int) -> None:
        """Take the line level of ``cycle``; set the drive for ``cycle + 1``."""
        self.decoder.feed(bus, cycle)
        if self._break_until is not None:
            if cycle + 1 >= self._break_until:
                self._break_until = None
                self.level = 1
            return
        job = self._current
        if job is not None:
            while self._k < len(self._bits) and self._bits[self._k][1] <= cycle:
                bit = self._bits[self._k][2]
                self._k += 1
                if bit != bus:                  # read back: a collision
                    self._collide(cycle)
                    return
            while self._bits and self._bits[0][0] + self.T <= cycle + 1:
                self._bits.pop(0)               # over: no longer driven
                self._k -= 1
            if self._k >= len(self._bits):     # every bit read back
                job.done = True
                self.sent.append(job)
                self.queue.popleft()
                self._current = None
                self._prio = self.priority
                self.level = 1
                return
        elif self.queue and bus == 1 and not self.decoder.busy:
            wait = access_bits(self._prio) * self.T
            if cycle + 1 - self.decoder.idle_since() >= wait:
                self._start(cycle + 1, self.queue[0])
        level = 1
        nxt = cycle + 1
        for start, _, bit in self._bits:
            if start + self.T > nxt:
                level = bit if start <= nxt else 1
                break
        self.level = level


class Jammer:
    """Forces a collision: after :meth:`arm`, it pulls the line low over bit
    ``bit`` (0 the start bit, 1..8 the data bits LSB first, 9 the stop bit)
    of the ``byte``-th byte (from 0) that starts on the line, once, or
    again after every jam while :attr:`repeat` is set."""

    def __init__(self, T: float) -> None:
        self.T = float(T)
        self.level = 1
        self.prev = 1
        self.repeat = False
        self._armed: Optional[Tuple[int, int]] = None
        self._seen = 0
        self._busy_until = -1.0
        self._window: Optional[Tuple[float, float]] = None
        self.fired: List[Tuple[int, int]] = []   # (first low cycle, released)

    def arm(self, byte: int, bit: int) -> None:
        self._armed = self._last = (byte, bit)
        self._seen = 0

    def clock(self, bus: int, cycle: int) -> None:
        if self._armed is not None and bus == 0 and self.prev == 1 \
                and cycle >= self._busy_until:
            byte, bit = self._armed
            if self._seen == byte:              # a start edge of the byte wanted
                a = cycle + bit * self.T
                self._window = (a, a + self.T)
                self._armed = None
            self._seen += 1
            self._busy_until = cycle + 9.5 * self.T
        self.prev = bus
        self.level = 1
        if self._window is not None:
            a, b = self._window
            if a <= cycle + 1 < b:
                self.level = 0
                if not self.fired or self.fired[-1][1] != -1:
                    self.fired.append((cycle + 1, -1))
            elif cycle + 1 >= b:
                self._window = None
                self.fired[-1] = (self.fired[-1][0], cycle + 1)
                if self.repeat:
                    self.arm(*self._last)


class LocoNetSniffer:
    """A node that only listens, for tests that time the chip."""

    level = 1

    def __init__(self, T: float) -> None:
        self.decoder = LocoNetDecoder(T)

    def clock(self, bus: int, cycle: int) -> None:
        self.decoder.feed(bus, cycle)


# ----------------------------------------------------------------------- bus
class LocoNetBus(Model):
    """The line on the bench: a wired AND, 1 released (MARK), pulled high.

    The level of cycle ``c`` is the AND of the chip's TX pins as they were
    in cycle ``c - 1`` (the line driver's loop delay) and of every node's
    drive; all the chip's RX pins see it and every node is clocked with
    it. :attr:`edges` records every change as ``(cycle, level)``."""

    def __init__(self, nodes: Iterable = (), tx: Sequence[PinSpec] = ("OUT0",),
                 rx: Sequence[PinSpec] = ("IN0",)) -> None:
        self.nodes = list(nodes)
        self.tx_pads = [pad_of(p) for p in tx]
        self.rx_pads = [pad_of(p) for p in rx]
        self.level = 1
        self.edges: List[Tuple[int, int]] = []
        self._chip = 1

    def add(self, node) -> None:
        self.nodes.append(node)

    def drive(self, drive: Drive, cycle: int) -> None:
        level = self._chip
        for node in self.nodes:
            level &= node.level
        if level != self.level:
            self.edges.append((cycle, level))
        self.level = level
        for pad in self.rx_pads:
            drive.set(pad, level)

    def observe(self, lines: Lines) -> None:
        chip = 1
        for pad in self.tx_pads:
            chip &= lines.get(pad)
        self._chip = chip
        for node in self.nodes:
            node.clock(self.level, lines.cycle)
