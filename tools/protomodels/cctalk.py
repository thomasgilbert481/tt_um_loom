"""ccTalk reference models: the bus, a host, a device, a byte decoder and a
timing checker (D-035).

ccTalk is Money Controls' (now Crane Payment Innovations') serial protocol
for coin acceptors, note validators and hoppers. Written from public
descriptions, never from the firmware. The specification, "ccTalk Serial
Communication Protocol, Generic Specification", issue 4.7, is public but
its download (cranepi.com/en/files/download/1249) answers 404 and the
archived copy could not be fetched here, so every figure below is
**secondary**, with its source; the director should check them against
the specification's Part 1 before anything quotes them as its own:

* [WP] Wikipedia, "ccTalk" (read 2026-12-17): 8N1 bytes; 9600 baud (the
  first releases 4800); TTL levels, idle and logic 1 at +5 V, start bit
  0 V; one data line driven through an open-collector transistor, with
  the pull-up resistor at the host;
* [LIB] libcctalk 0.1.0 (bitandpin, ESP-IDF component registry,
  components.espressif.com/components/bitandpin/libcctalk, README,
  "Configuration", read 2026-12-17): ``interbyte_timeout_ms`` 50, "Longest
  gap allowed inside a packet"; ``answer_timeout_ms`` 1000, "Time allowed
  for a reply to start"; half-duplex local echo "compared with the
  transmitted packet (Part 4 section 1.2.11)"; checksum per Part 1
  section 7; multi-drop addressing per Part 1 section 20.2;
* [HAD] Hackaday.io project 194826, log 227719 (read 2026-12-17) and the
  ``cc_talk_core`` crate's ``checksum.rs`` (docs.rs, 0.0.4): the simple
  checksum, 256 minus the byte sum, and the simple poll to a coin
  acceptor ``02 00 01 FE FF``.

What the models take as the protocol:

* the line is one wire with a pull-up: released 1, pulled 0, every node
  can pull it low and every node hears it, its own bytes included [WP];
* bytes are 8N1, LSB first, at :data:`BAUD` [WP]. The bit-rate tolerance
  is not in these sources (unchecked); the tests run a device 2 % off and
  hold the chip's own edges to its grid within :data:`EDGE_TOL`;
* a message is destination, n, source, header, n data bytes and a
  checksum making the sum of all n + 5 bytes 0 modulo 256 [HAD, LIB];
  the host is address 1, a coin acceptor's default address 2, 0 is
  broadcast; a reply goes to the request's source with header 0 (ACK)
  [HAD and common usage; unchecked]; 5 is NAK (unchecked);
* a gap of more than :data:`GAP_MS` (50 ms) between two bytes of one
  message ends it: the receiver drops what it has [LIB];
* the host waits up to :data:`ANSWER_MS` for a reply to start [LIB's
  default, not a figure of the specification: unchecked]. No source here
  gives a minimum reply delay; the models need the request's stop bit
  to have ended;
* commands used by the tests: 254 simple poll (no data, ACK with no
  data), 245 request equipment category id (reply: ASCII, "Coin
  Acceptor" for a coin acceptor), 229 read buffered credit or error codes
  (reply: an event counter and five pairs of result A, result B: 11
  bytes). Headers and reply shapes from common usage; unchecked.

Every time here is in clocks. A test runs the firmware's scaled builds by
giving the models the same scale: ``bit`` (clocks per bit) and ``ms``
(clocks per ms of the build). At the signed-off clock, 45.45 MHz, a bit is
4734.375 clocks and a ms 45450.

:class:`CcTalkBus` is the bench model (the line is the AND of the chip's
TX pins one clock earlier, the buffer's loop, and every model node).
:class:`CcTalkHost` and :class:`CcTalkDevice` are nodes; :func:`decode`
turns the line's edges into bytes with their timing.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from tools.protomodels.bench import Drive, Lines, Model, PinSpec, pad_of

BAUD = 9600
HOST = 1
COIN = 2
BROADCAST = 0
ACK = 0
NAK = 5
POLL = 254
CATEGORY = 245
CREDIT = 229
GAP_MS = 50.0
ANSWER_MS = 1000.0
EDGE_TOL = 0.01                         # of a bit; an assumption, see above


def bit_clocks(clock: float = 45_450_000, baud: float = BAUD) -> float:
    return clock / baud


def checksum(body: Iterable[int]) -> int:
    """The simple checksum: makes the byte sum 0 modulo 256 [HAD]."""
    return -sum(body) & 0xFF


def message(dest: int, src: int, header: int, data: Sequence[int] = ()) -> List[int]:
    """A whole message: destination, n, source, header, data, checksum."""
    body = [dest & 0xFF, len(data) & 0xFF, src & 0xFF, header & 0xFF]
    body += [d & 0xFF for d in data]
    return body + [checksum(body)]


def parse(msg: Sequence[int]) -> Optional[Tuple[int, int, int, List[int]]]:
    """``(dest, src, header, data)`` of a well-formed message, else None."""
    if len(msg) < 5 or len(msg) != msg[1] + 5 or sum(msg) & 0xFF:
        return None
    return msg[0], msg[2], msg[3], list(msg[4:-1])


def frame_bits(value: int) -> List[int]:
    """Start bit, eight data bits LSB first, stop bit."""
    return [0] + [(value >> i) & 1 for i in range(8)] + [1]


# ---------------------------------------------------------------- the line
class CcTalkBus(Model):
    """The data line on the bench: a wired AND with the pull-up.

    The level of cycle ``c`` is low if any of the chip's TX pins was 1 in
    cycle ``c - 1`` (each drives an NPN transistor's base: 1 pulls the
    line low; the clock is the transistor's delay) or any node pulls it
    low; every chip RX pin sees it and every node is clocked with it.
    :attr:`edges` records each change as ``(cycle, level)``.
    """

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
            chip &= 1 - lines.get(pad)
        self._chip = chip
        for node in self.nodes:
            node.clock(self.level, lines.cycle)


# ---------------------------------------------------------------- the nodes
@dataclass
class RxByte:
    value: int
    start: int                          # the start bit's falling edge
    end: int                            # the stop bit's end, by the node's bit
    ok: bool                            # start low and stop high mid-bit
    echo: bool                          # heard while the node was sending


class _Node:
    """An 8N1 transmitter and receiver at ``bit`` clocks a bit on the line.

    :meth:`queue` sends bytes back to back from a cycle on; the receiver
    samples each bit in its middle, timed from the start bit's falling
    edge, and hands every byte to :meth:`on_byte`, its own echo included
    (flagged). :attr:`level` is the node's drive (1 = released).
    """

    def __init__(self, bit: float, ms: float) -> None:
        self.bit, self.ms = float(bit), float(ms)
        self.level = 1
        self.now = 0
        self._txq: List[Tuple[int, int]] = []         # (byte, not before)
        self._tx: Optional[Tuple[List[int], float]] = None
        self._prev = 1
        self._rx: Optional[Tuple[float, List[int]]] = None
        self.heard: List[RxByte] = []

    def queue(self, data: Sequence[int], at: int) -> None:
        for d in data:
            self._txq.append((d & 0xFF, at))

    @property
    def sending(self) -> bool:
        return self._tx is not None or bool(self._txq)

    def clock(self, level: int, cycle: int) -> None:
        self.now = cycle
        if self._tx is None and self._txq and cycle >= self._txq[0][1]:
            byte, _ = self._txq.pop(0)
            self._tx = (frame_bits(byte), float(cycle))
        if self._tx is not None:
            bits, t0 = self._tx
            k = int((cycle + 1 - t0) // self.bit)   # the level from the next cycle
            if k >= 10:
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
                if len(got) == 10:
                    value = sum(b << i for i, b in enumerate(got[1:9]))
                    rx = RxByte(value, int(t0), int(t0 + 10 * self.bit),
                                got[0] == 0 and got[9] == 1,
                                self._tx is not None)
                    self._rx = None
                    self.heard.append(rx)
                    self.on_byte(rx)
        self._prev = level

    def on_byte(self, rx: RxByte) -> None:
        """A byte was heard (in the middle of its stop bit)."""


def default_table() -> Dict[int, List[int]]:
    """A coin acceptor's answers to the three commands the tests use."""
    return {POLL: [],
            CATEGORY: list(b"Coin Acceptor"),
            CREDIT: [3, 1, 0, 2, 0, 0, 0, 0, 0, 0, 0]}   # event 3: coins 1, 2


class CcTalkDevice(_Node):
    """A ccTalk device at ``address`` answering the headers in ``table``
    with an ACK and that data, ``delay`` bits after the request's stop bit.
    It follows every message on the line by its length byte, drops a
    message after a gap of more than :data:`GAP_MS` or a framing error,
    and ignores bad checksums, other addresses and its own echo.
    :attr:`messages` holds every complete message heard, :attr:`requests`
    the good ones to it as ``(header, data)``. For the host's error paths
    ``corrupt`` sends every reply with its checksum's bit 0 flipped and
    ``truncate`` sends only that many of its bytes; ``source`` is the
    source address its replies give (another than its own is a fault)."""

    def __init__(self, address: int = COIN, *, bit: float, ms: float,
                 table: Optional[Dict[int, Sequence[int]]] = None,
                 delay: float = 1.0, corrupt: bool = False,
                 truncate: Optional[int] = None,
                 source: Optional[int] = None) -> None:
        super().__init__(bit, ms)
        self.address = address
        self.table = default_table() if table is None else dict(table)
        self.delay = delay
        self.corrupt, self.truncate = corrupt, truncate
        self.source = address if source is None else source
        self.buf: List[int] = []
        self.last_end = 0
        self.messages: List[List[int]] = []
        self.requests: List[Tuple[int, List[int]]] = []

    def on_byte(self, rx: RxByte) -> None:
        if rx.echo:
            return
        if not rx.ok:
            self.buf = []
            return
        if self.buf and rx.start - self.last_end > GAP_MS * self.ms:
            self.buf = []
        self.buf.append(rx.value)
        self.last_end = rx.end
        if len(self.buf) >= 2 and len(self.buf) == self.buf[1] + 5:
            msg, self.buf = self.buf, []
            self.messages.append(msg)
            p = parse(msg)
            if p is None or p[0] != self.address:
                return
            _, src, header, data = p
            self.requests.append((header, data))
            if header in self.table:
                reply = message(src, self.source, ACK, self.table[header])
                if self.corrupt:
                    reply[-1] ^= 1
                if self.truncate is not None:
                    reply = reply[:self.truncate]
                self.queue(reply, int(rx.end + self.delay * self.bit))


class CcTalkHost(_Node):
    """A ccTalk host: :meth:`send` queues a message; :meth:`reply` is
    every byte heard since that was not the host's own echo."""

    def __init__(self, *, bit: float, ms: float) -> None:
        super().__init__(bit, ms)
        self._mark = 0

    def send(self, msg: Sequence[int], at: int) -> None:
        self._mark = len(self.heard)
        self.queue(msg, at)

    def reply(self) -> List[int]:
        return [b.value for b in self.heard[self._mark:] if not b.echo]


# ------------------------------------------------------------- the decoder
@dataclass
class Byte:
    """A byte on the line with its timing, from :func:`decode`."""
    value: int
    start: int                          # cycle of the start bit's falling edge
    ok: bool                            # stop bit high in its middle
    edges: List[float] = field(default_factory=list)   # in bits from start


def decode(edges: Sequence[Tuple[int, int]], bit: float, since: int = 0,
           until: Optional[int] = None) -> List[Byte]:
    """The 8N1 bytes on the line, sampled mid-bit on ``bit`` from each start
    edge; every edge inside a byte (up to its stop bit) is kept, as its
    distance from the start edge in nominal bits, for the timing checks."""
    out: List[Byte] = []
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
        bits = [level_at(c + (k + 0.5) * bit, i) for k in range(10)]
        value = sum(b << k for k, b in enumerate(bits[1:9]))
        stop_mid = c + 9.5 * bit
        inner = [(e - c) / bit for e, _ in ev[i + 1:] if e < stop_mid]
        out.append(Byte(value, c, bits[9] == 1, inner))
        j = i + 1
        while j < len(ev) and ev[j][0] < stop_mid:
            j += 1
        i = j
    return out


def worst_edge(byte: Byte) -> float:
    """The largest distance, in bits, of an edge from the nominal grid."""
    return max((abs(e - round(e)) for e in byte.edges), default=0.0)
