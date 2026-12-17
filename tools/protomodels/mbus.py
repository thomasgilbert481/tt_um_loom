"""M-Bus (Meter-Bus) link-layer reference models: the two lines, a master,
a meter, a character decoder and a timing checker (D-035).

M-Bus is the wired meter bus of EN 13757-2 (physical and link layer) and
EN 13757-3 (application layer). Written from public descriptions, never
from the firmware. EN 13757-2 itself is a paid standard and was not read
here; every figure below comes from these secondary sources, which follow
the standard, and the director should check them against EN 13757-2
before anything quotes them as the standard's own:

* [MB] m-bus.com, "The M-Bus: A Documentation", Rev. 4.8, chapter 5 "Data
  Link Layer" (m-bus.com/documentation-wired/05-data-link-layer, read
  2026-12-17; the page says it follows the late-1990s specification):
  5.1 the character: a start bit (space), eight data bits LSB first, an
  even parity bit, a stop bit (mark), 300 to 9600 baud; 5.2 the telegram
  formats: single character 0xE5, short frame 0x10 C A CS 0x16, long
  frame 0x68 L L 0x68 C A CI data CS 0x16 with L = the user data + 3;
  5.3 the check sum, the arithmetic sum without carry of C, A, CI and
  the data; C fields SND_NKE 0x40, REQ_UD2 0x5B/0x7B, RSP_UD 0x08 (with
  ACD and DFC 0x18, 0x28, 0x38); FCB bit 5 and FCV bit 4 of the master's
  C; primary addresses 1 .. 250, 0 unconfigured, 253 the network layer,
  254 the test address (every slave answers with its own address), 255
  broadcast (no slave answers); 5.4 the slave waits at least 11 bit times
  and at most 330 bit times + 50 ms before its answer; the master takes
  no answer within 330 bit times + 50 ms as a fault and repeats a
  telegram up to twice; an idle time of at least 33 bit times after a
  failure; "There must be no pauses within a telegram, not even after a
  stop bit"; a receiver checks start, parity and stop bit of every
  character and start, stop character, check sum, the repeated L field
  and the length of every frame, and a slave sends no answer to a
  telegram with a fault;
* [LIB] libmbus (github.com/rscada/libmbus, master branch, read
  2026-12-17), ``mbus/mbus-protocol.h``: lines 318 to 322
  ``MBUS_FRAME_ACK_START 0xE5``, ``MBUS_FRAME_SHORT_START 0x10``,
  ``MBUS_FRAME_LONG_START 0x68``, ``MBUS_FRAME_STOP 0x16``; lines 342 to
  349 ``MBUS_CONTROL_MASK_SND_NKE 0x40``, ``REQ_UD2 0x5B``, ``RSP_UD
  0x08``, ``FCB 0x20``, ``FCV 0x10``; lines 361 to 363 the addresses
  0xFE, 0xFF, 0xFD; line 418 ``MBUS_CONTROL_INFO_RESP_VARIABLE 0x72``;
  lines 187 to 193 the variable data structure's fixed header
  (identification number 4 BCD bytes, manufacturer 2, version, medium,
  access number, status, signature 2). The line numbers were read through
  a fetching tool and are unchecked.

Unchecked here (no source gives a figure): the bit rate tolerance (the
tests run a peer 2 % fast and slow); how long a pause inside a telegram
a receiver must take as the end of it (:data:`GAP_BITS`, the models' and
the programs' own choice, 11 bit times); the record's DIF 0x04 VIF 0x13
(32-bit integer, volume in litres) is EN 13757-3 coding as libmbus and
[MB] chapter 6 describe it, not checked against EN 13757-3.

Every time here is in clocks. A test runs the firmware's scaled build by
giving the models the same ``bit`` (clocks per bit). At the signed-off
clock, 45.45 MHz, a 2400-baud bit is 18 937.5 clocks.

:class:`MbusLink` is the bench model: the master's line (master TX to
meter RX) and the meter's line (meter TX to master RX), each side either
the chip's pins or a model node. :class:`MbusMaster` and
:class:`MbusMeter` are nodes; :func:`decode` turns a line's edges into
characters with their timing.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

from tools.protomodels.bench import Drive, Lines, Model, PinSpec, pad_of

BAUD = 2400
ACK = 0xE5
SHORT = 0x10
LONG = 0x68
STOP = 0x16
SND_NKE = 0x40
REQ_UD2 = 0x5B
FCB = 0x20
FCV = 0x10
RSP_UD = 0x08
CI_VARIABLE = 0x72
TEST_ADDRESS = 254
BROADCAST = 255
MIN_DELAY_BITS = 11.0                   # [MB] 5.4
MAX_DELAY_BITS = 330.0                  # [MB] 5.4, plus MAX_DELAY_MS
MAX_DELAY_MS = 50.0
IDLE_BITS = 33.0                        # [MB] 5.4, after a failure
GAP_BITS = 11.0                         # unchecked: see the docstring


def bit_clocks(clock: float = 45_450_000, baud: float = BAUD) -> float:
    return clock / baud


def timeout_clocks(bit: float, ms: float) -> float:
    """330 bit times + 50 ms [MB 5.4], for ``bit`` and ``ms`` in clocks."""
    return MAX_DELAY_BITS * bit + MAX_DELAY_MS * ms


def checksum(body: Sequence[int]) -> int:
    """The arithmetic sum without carry [MB 5.3]."""
    return sum(body) & 0xFF


def short_frame(c: int, a: int) -> List[int]:
    return [SHORT, c & 0xFF, a & 0xFF, checksum([c, a]), STOP]


def long_frame(c: int, a: int, ci: int, data: Sequence[int] = ()) -> List[int]:
    body = [c & 0xFF, a & 0xFF, ci & 0xFF] + [d & 0xFF for d in data]
    n = len(body)
    return [LONG, n, n, LONG] + body + [checksum(body), STOP]


def parity(value: int) -> int:
    """The even parity bit of a byte [MB 5.1]."""
    return bin(value & 0xFF).count("1") & 1


def char_bits(value: int, flip_parity: bool = False) -> List[int]:
    """Start bit, eight data bits LSB first, even parity, stop bit."""
    return ([0] + [(value >> i) & 1 for i in range(8)]
            + [parity(value) ^ int(flip_parity), 1])


def parse(frame: Sequence[int]):
    """A complete, well-formed telegram as ``("ack",)``, ``("short", c, a)``
    or ``("long", c, a, ci, data)``, else None [MB 5.2, 5.4]."""
    f = list(frame)
    if f == [ACK]:
        return ("ack",)
    if len(f) == 5 and f[0] == SHORT and f[4] == STOP and checksum(f[1:3]) == f[3]:
        return ("short", f[1], f[2])
    if (len(f) >= 9 and f[0] == LONG and f[3] == LONG and f[1] == f[2]
            and f[1] >= 3 and len(f) == f[1] + 6 and f[-1] == STOP
            and checksum(f[4:-2]) == f[-2]):
        return ("long", f[4], f[5], f[6], f[7:-2])
    return None


def frame_length(f: Sequence[int]) -> Optional[int]:
    """The length a telegram that starts with ``f`` will have, once that
    can be told, else None; 0 for a start that is no telegram."""
    if not f:
        return None
    if f[0] == ACK:
        return 1
    if f[0] == SHORT:
        return 5
    if f[0] == LONG:
        return f[1] + 6 if len(f) >= 2 else None
    return 0


def record(volume_l: int = 12345, access: int = 1) -> List[int]:
    """The tests' user data: the 12-byte fixed header [LIB 187 to 193] for
    identification number 12345678, manufacturer code 0x2C2D, version 1,
    medium 0x07 (water), then DIF 0x04 VIF 0x13 and the volume, 4 bytes
    LSB first."""
    return ([0x78, 0x56, 0x34, 0x12, 0x2D, 0x2C, 0x01, 0x07, access & 0xFF, 0x00,
             0x00, 0x00, 0x04, 0x13] + list((volume_l & 0xFFFFFFFF).to_bytes(4, "little")))


# ---------------------------------------------------------------- the lines
class MbusLink(Model):
    """The two lines on the bench, on the logic side of the level
    converters: ``down`` from the master's TX to the meter's RX, ``up``
    from the meter's TX to the master's RX; 1 is a mark.

    Each side is a model node (:meth:`attach`) or the chip's pins
    (``master_pins`` = (TX, RX), ``meter_pins`` likewise). A chip TX pin
    seen in cycle ``c`` sets the line from cycle ``c + 1`` (the converter's
    delay is one clock). A side with no node and no pins idles at mark.
    :attr:`down_edges` and :attr:`up_edges` record each change as
    ``(cycle, level)``.
    """

    def __init__(self, master_pins: Optional[Sequence[PinSpec]] = None,
                 meter_pins: Optional[Sequence[PinSpec]] = None) -> None:
        self.master_pins = [pad_of(p) for p in master_pins] if master_pins else None
        self.meter_pins = [pad_of(p) for p in meter_pins] if meter_pins else None
        self.master = None
        self.meter = None
        self.down = self.up = 1
        self._down = self._up = 1
        self.down_edges: List[Tuple[int, int]] = []
        self.up_edges: List[Tuple[int, int]] = []

    def attach(self, master=None, meter=None) -> None:
        if master is not None:
            self.master = master
        if meter is not None:
            self.meter = meter

    def drive(self, drive: Drive, cycle: int) -> None:
        if self._down != self.down:
            self.down_edges.append((cycle, self._down))
        if self._up != self.up:
            self.up_edges.append((cycle, self._up))
        self.down, self.up = self._down, self._up
        if self.master_pins:
            drive.set(self.master_pins[1], self.up)
        if self.meter_pins:
            drive.set(self.meter_pins[1], self.down)

    def observe(self, lines: Lines) -> None:
        if self.master is not None:
            self.master.clock(self.up, lines.cycle)
            self._down = self.master.level
        elif self.master_pins:
            self._down = lines.get(self.master_pins[0])
        if self.meter is not None:
            self.meter.clock(self.down, lines.cycle)
            self._up = self.meter.level
        elif self.meter_pins:
            self._up = lines.get(self.meter_pins[0])


# ---------------------------------------------------------------- the nodes
@dataclass
class RxChar:
    value: int
    start: int                          # the start bit's falling edge
    end: int                            # the stop bit's end, by the node's bit
    ok: bool                            # start, parity and stop bits right


class _Node:
    """An 8E1 transmitter and receiver at ``bit`` clocks a bit [MB 5.1].

    :meth:`queue` sends characters back to back from a cycle on; the
    receiver samples each bit in its middle, timed from the start bit's
    falling edge, and hands every character to :meth:`on_char`.
    :attr:`level` is the node's TX (1 = mark).
    """

    def __init__(self, bit: float, ms: float) -> None:
        self.bit, self.ms = float(bit), float(ms)
        self.level = 1
        self.now = 0
        self._txq: List[Tuple[int, int, bool]] = []    # (byte, not before, flip)
        self._tx: Optional[Tuple[List[int], float]] = None
        self._prev = 1
        self._rx: Optional[Tuple[float, List[int]]] = None
        self.heard: List[RxChar] = []
        self.sent_starts: List[int] = []

    def queue(self, data: Sequence[int], at: int, flip: Sequence[int] = ()) -> None:
        for i, d in enumerate(data):
            self._txq.append((d & 0xFF, at, i in flip))

    def clock(self, level: int, cycle: int) -> None:
        self.now = cycle
        if self._tx is None and self._txq and cycle >= self._txq[0][1]:
            byte, _, flip = self._txq.pop(0)
            self._tx = (char_bits(byte, flip), float(cycle))
            self.sent_starts.append(cycle + 1)
        if self._tx is not None:
            bits, t0 = self._tx
            k = int((cycle + 1 - t0) // self.bit)   # the level from the next cycle
            if k >= 11:
                self._tx = None
                self.level = 1
            else:
                self.level = bits[k]
        if self._rx is None:
            if self._prev == 1 and level == 0:
                self._rx = (float(cycle), [])
        else:
            t0, got = self._rx
            if cycle >= t0 + (len(got) + 0.5) * self.bit:
                got.append(level)
                if len(got) == 11:
                    value = sum(b << i for i, b in enumerate(got[1:9]))
                    ok = got[0] == 0 and got[9] == parity(value) and got[10] == 1
                    rx = RxChar(value, int(t0), int(t0 + 11 * self.bit), ok)
                    self._rx = None
                    self.heard.append(rx)
                    self.on_char(rx)
        self._prev = level

    def on_char(self, rx: RxChar) -> None:
        """A character was heard (in the middle of its stop bit)."""


class _Framer:
    """Gathers characters into telegrams: a fault, a start that is no
    telegram or a pause of more than :data:`GAP_BITS` drops what it has."""

    def __init__(self) -> None:
        self.buf: List[int] = []
        self.last_end = 0

    def push(self, rx: RxChar, bit: float) -> Optional[List[int]]:
        if not rx.ok:
            self.buf = []
            return None
        if self.buf and rx.start - self.last_end > GAP_BITS * bit:
            self.buf = []
        self.buf.append(rx.value)
        self.last_end = rx.end
        n = frame_length(self.buf)
        if n == 0:
            self.buf = []
        elif n is not None and len(self.buf) == n:
            f, self.buf = self.buf, []
            return f
        return None


class MbusMeter(_Node):
    """A meter at ``address`` [MB 5.3, 5.4]: SND_NKE gets 0xE5, REQ_UD2
    (FCV = 1) an RSP_UD with CI 0x72 and ``data``, ``delay`` bits after
    the request's stop bit; to the test address 254 it answers with its
    own address; broadcast 255 and every faulty telegram get nothing.
    :attr:`requests` holds ``(c, a)`` of every short frame it answered.
    For the master's error paths: ``flip`` flips the parity bit of those
    answer characters (by index), ``corrupt`` adds one to the check sum,
    ``source`` is the address its answers give, ``silent`` answers
    nothing."""

    def __init__(self, address: int, *, bit: float, ms: float,
                 data: Sequence[int] = (), delay: float = 20.0,
                 flip: Sequence[int] = (), corrupt: bool = False,
                 source: Optional[int] = None, silent: bool = False) -> None:
        super().__init__(bit, ms)
        self.address, self.data, self.delay = address, list(data), delay
        self.flip, self.corrupt, self.silent = tuple(flip), corrupt, silent
        self.source = address if source is None else source
        self.framer = _Framer()
        self.requests: List[Tuple[int, int]] = []

    def answer_to(self, c: int, a: int) -> Optional[List[int]]:
        if a not in (self.address, TEST_ADDRESS):
            return None
        if c == SND_NKE:
            return [ACK]
        if c & ~FCB & 0xFF == REQ_UD2:
            f = long_frame(RSP_UD, self.source, CI_VARIABLE, self.data)
            if self.corrupt:
                f[-2] = (f[-2] + 1) & 0xFF
            return f
        return None

    def on_char(self, rx: RxChar) -> None:
        f = self.framer.push(rx, self.bit)
        p = parse(f) if f is not None else None
        if p is None or p[0] != "short":
            return
        reply = self.answer_to(p[1], p[2])
        if reply is None:
            return
        self.requests.append((p[1], p[2]))
        if not self.silent:
            self.queue(reply, int(rx.end + self.delay * self.bit), self.flip)


class MbusMaster(_Node):
    """A master: :meth:`send` queues a telegram; :meth:`answer` is every
    character heard since, :meth:`frames` the telegrams in it."""

    def __init__(self, *, bit: float, ms: float) -> None:
        super().__init__(bit, ms)
        self._mark = 0

    def send(self, frame: Sequence[int], at: int, flip: Sequence[int] = ()) -> None:
        self._mark = len(self.heard)
        self.queue(frame, at, flip)

    def answer(self) -> List[int]:
        return [c.value for c in self.heard[self._mark:]]

    def answer_ok(self) -> bool:
        return all(c.ok for c in self.heard[self._mark:])


# ------------------------------------------------------------- the decoder
@dataclass
class Char:
    """A character on a line with its timing, from :func:`decode`."""
    value: int
    start: int                          # cycle of the start bit's falling edge
    parity_ok: bool
    stop_ok: bool
    edges: List[float] = field(default_factory=list)   # in bits from start

    @property
    def ok(self) -> bool:
        return self.parity_ok and self.stop_ok


def decode(edges: Sequence[Tuple[int, int]], bit: float, since: int = 0,
           until: Optional[int] = None) -> List[Char]:
    """The 8E1 characters on a line, sampled mid-bit on ``bit`` from each
    start edge; every edge inside a character (up to the middle of its
    stop bit) is kept, as its distance from the start edge in nominal
    bits, for the timing checks."""
    out: List[Char] = []
    ev = [(c, v) for c, v in edges if c >= since and (until is None or c < until)]

    def level_at(t: float, i0: int) -> int:
        lvl = 1 if i0 == 0 else ev[i0 - 1][1]
        for c, v in ev[i0:]:
            if c > t:
                break
            lvl = v
        return lvl

    i = 0
    while i < len(ev):
        c, v = ev[i]
        if v != 0:
            i += 1
            continue
        bits = [level_at(c + (k + 0.5) * bit, i) for k in range(11)]
        value = sum(b << k for k, b in enumerate(bits[1:9]))
        stop_mid = c + 10.5 * bit
        inner = [(e - c) / bit for e, _ in ev[i + 1:] if e < stop_mid]
        out.append(Char(value, c, bits[9] == parity(value), bits[10] == 1, inner))
        j = i + 1
        while j < len(ev) and ev[j][0] < stop_mid:
            j += 1
        i = j
    return out


def worst_edge(ch: Char) -> float:
    """The largest distance, in bits, of an edge from the nominal grid."""
    return max((abs(e - round(e)) for e in ch.edges), default=0.0)
