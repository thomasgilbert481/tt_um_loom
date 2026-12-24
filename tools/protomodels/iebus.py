"""IEBus (NEC; Toyota's AVC-LAN) reference model for firmware/iebus_node.loom.

Written from the protocol documents, never from the firmware. Read on
2026-12-24:

* Renesas SH7262/SH7264 Group hardware manual (R01UH0134EJ0400), section 21
  "IEBus Controller", the most complete free NEC-lineage text: the frame is
  a start bit, the broadcast bit (0 = broadcast, 1 = normal), the master
  address (12 bits, parity), the slave address (12 bits, parity,
  acknowledge), the control bits (4, parity, acknowledge), the message
  length (8, parity, acknowledge) and the data bytes (8, parity,
  acknowledge each); every field is sent most significant bit first;
  parity is even ("when the number of bits having the value 1 is odd, the
  parity bit is 1"); acknowledge 0 = ACK, 1 = NAK; "the IEBus is
  configured with wired AND", so a logic 0 wins, and arbitration runs on
  the broadcast bit and the master address (the smallest address wins,
  H'000 the highest priority; a loser "stops its transfer and enters the
  receive state"); broadcast frames are not acknowledged; table 21.2: at
  most 16 / 32 / 128 bytes a frame in modes 0 / 1 / 2; table 21.3: length
  H'00 means 256; table 21.4, the control bits (bit 3 = 1: the master
  writes; H'F write data, H'E write command, H'7 read data, ...); the frame
  times, about 2090 + 410 N us in mode 1 and 1590 + 300 N us in mode 2.
* NEC uPD6708 data sheet: logic 0 is the driven bus level (at least 120 mV
  between BUS+ and BUS-), logic 1 the idle level; clock tolerance +-1.5 %
  in modes 0 and 1.
* NEC uPD72042B data sheet: the same frame and the mode 0 and 1 frame times.

None of these gives the length of the bit's periods (preparation,
synchronisation, data, stop) or of the start bit in microseconds. Those
come from measurements of Toyota AVC-LAN, which runs NEC mode 1 at 6 MHz
(flux242.blogspot.com, "AVCLan (IEBus) sniffer and device emulator
project", 2007: "Toyota uses Mode 1 at 6MHz"; a start bit of about 170 us
then 20 us; a 1 driven 20 us then 20 us idle, a 0 driven 33 us then 7 us)
and from github.com/halleysfifthinc/Toyota-AVC-LAN, src/avclan/timing.h:
start 169.0 us driven then 20.6 us; a 1 driven 19.7 us then 18.1 us; a 0
driven 32.85 us then 6.2 us; a bit read as 1 if driven under 26.0 us;
at most 39.1 us a bit. The model rounds them to a 39 us bit (the two
sources give 37.8 to 40 us), a 1 driven 20 us, a 0 driven 33 us, a start
bit driven 170 us of 190 us, and samples each bit 26 us after its rise.
These are SECONDARY (measured hobby figures, not NEC's); the transmit
tolerances in :data:`TX_WIN` (+-1 us, +-2 us for the start bit) are
UNCHECKED. The brief named the bus "mode 2": the documents say AVC-LAN is
NEC mode 1 (32 bytes, about 17 kbit/s), and this model follows them.

At logic level a 1 on the bus model means "driven" (the transceiver puts
the bus in its logic-0 state): the short drive is a logic 1, the long one
a logic 0, and the long drive wins. Time is in clocks through ``us``
(clocks per microsecond: 45.45 at the signed-off clock, less for a scaled
run, which then scales every figure here).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from tools.protomodels.bench import Drive, Lines, Model, PinSpec, pad_of

US_45 = 45.45                               # clocks per us at 45.45 MHz
TICK_INT, TICK_FRAC = 22, 186               # the firmware's 0.5 us tick there

ONE_US, ZERO_US, BIT_US = 20.0, 33.0, 39.0  # driven part of a 1, of a 0; the bit
START_US, START_ACT_US = 190.0, 170.0       # the start bit and its driven part
SAMPLE_US = 26.0                            # driven under this: a 1 (halleys)
START_MIN_US = 100.0                        # a drive this long is a start bit
EOF_US = 60.0                               # no rise this long after one: over
MAX_BYTES = 32                              # mode 1 (Renesas table 21.2)

# Transmit windows (min, max) in us. Nominals SECONDARY, tolerances UNCHECKED.
TX_WIN = {"one": (19.0, 21.0), "zero": (32.0, 34.0), "bit": (38.0, 40.0),
          "start_act": (168.0, 172.0), "start": (188.0, 192.0)}

BROADCAST, NORMAL = 0, 1
ACK, NAK = 0, 1


def parity(v: int) -> int:
    """Even parity: 1 when the number of ones in ``v`` is odd."""
    return bin(v).count("1") & 1


def bits_of(v: int, n: int) -> List[int]:
    return [(v >> (n - 1 - i)) & 1 for i in range(n)]


@dataclass
class Message:
    """A frame's contents: broadcast bit, addresses, control, data bytes."""

    master: int
    slave: int
    control: int = 0xF
    data: List[int] = field(default_factory=list)
    broadcast: int = NORMAL


# Bit kinds in a frame's bit list.
ARB, FLD, PAR, ACKB = "arb", "field", "parity", "ack"


def layout(n: int) -> List[Tuple[str, int]]:
    """``(kind, field index)`` of each bit of a frame with ``n`` data bytes.
    Field 0 broadcast, 1 master, 2 slave, 3 control, 4 length, 5.. data."""
    out = [(ARB, 0)] + [(ARB, 1)] * 12 + [(PAR, 1)]
    for f, w in ((2, 12), (3, 4), (4, 8)) + tuple((5 + i, 8) for i in range(n)):
        out += [(FLD, f)] * w + [(PAR, f), (ACKB, f)]
    return out


def frame_bits(m: Message, corrupt: Optional[int] = None) -> List[int]:
    """The master's bits of ``m``: every field and parity; an acknowledge
    slot is a 1 (the master lets the receiver pull it to 0). ``corrupt``
    flips the parity bit of that field index (a parity error)."""
    n = len(m.data)
    vals = [(m.broadcast, 1), (m.master, 12), (m.slave, 12),
            (m.control, 4), (n & 0xFF, 8)] + [(d, 8) for d in m.data]
    out: List[int] = []
    for f, (v, w) in enumerate(vals):
        out += bits_of(v, w)
        if f == 0:
            continue                    # the broadcast bit has no parity
        out.append(parity(v) ^ int(corrupt == f))
        if f >= 2:
            out.append(1)
    return out


# ------------------------------------------------------------------ decoder
@dataclass
class Frame:
    """A frame as the bus carried it: the start bit's ``(rise, fall)`` and
    every bit's, in clocks, and the bits read (driven under
    :data:`SAMPLE_US`: 1)."""

    start: Tuple[int, int]
    pulses: List[Tuple[int, int]] = field(default_factory=list)
    bits: List[int] = field(default_factory=list)

    def parse(self) -> Dict[str, object]:
        """The fields read from :attr:`bits`: ``broadcast``, ``master``,
        ``slave``, ``control``, ``length``, ``data``; ``acks`` (field index
        to its acknowledge bit) and ``parity_ok`` (field index to bool), for
        as far as the bits go."""
        b = self.bits
        out: Dict[str, object] = {"acks": {}, "parity_ok": {}, "data": []}
        pos = 0

        def take(n: int) -> Optional[int]:
            nonlocal pos
            if pos + n > len(b):
                pos = len(b) + 1
                return None
            v = 0
            for x in b[pos:pos + n]:
                v = (v << 1) | x
            pos += n
            return v

        out["broadcast"] = take(1)
        names = ["master", "slave", "control", "length"]
        widths = [12, 12, 4, 8]
        f = 1
        while True:
            if f <= 4:
                w, name = widths[f - 1], names[f - 1]
            else:
                n = out.get("length")
                if n is None or f - 5 >= (n or 256):
                    break
                w, name = 8, None
            v = take(w)
            p = take(1)
            if v is None or p is None:
                break
            if name:
                out[name] = v
            else:
                out["data"].append(v)
            out["parity_ok"][f] = parity(v) == p
            if f >= 2:
                a = take(1)
                if a is None:
                    break
                out["acks"][f] = a
            f += 1
        return out


class Decoder:
    """Clocked with the bus level (1 driven) every cycle; collects
    :attr:`frames`. A drive of :data:`START_MIN_US` or more opens a frame;
    each later drive is a bit, 1 if it lasted under :data:`SAMPLE_US`; an
    idle bus for :data:`EOF_US` closes the frame."""

    def __init__(self, us: float) -> None:
        self.us = us
        self.level = 0
        self.rise = -10 ** 9
        self.fall = -10 ** 9
        self.frames: List[Frame] = []
        self.open: Optional[Frame] = None

    def clock(self, level: int, cycle: int) -> None:
        if level and not self.level:
            self.rise = cycle
        elif self.level and not level:
            self.fall = cycle
            w = (cycle - self.rise) / self.us
            if w >= START_MIN_US:
                if self.open is not None:
                    self.frames.append(self.open)
                self.open = Frame((self.rise, cycle))
            elif self.open is not None:
                self.open.pulses.append((self.rise, cycle))
                self.open.bits.append(int(w < SAMPLE_US))
        elif (self.open is not None and not level
              and cycle - self.fall > EOF_US * self.us):
            self.frames.append(self.open)
            self.open = None
        self.level = level

    def all_frames(self) -> List[Frame]:
        return self.frames + ([self.open] if self.open is not None else [])


def _win(name: str, t: float, lo: float, hi: float) -> List[str]:
    return [] if lo <= t <= hi else ["%s %.2f us outside %s..%s" % (name, t, lo, hi)]


def check_tx(edges: Sequence[Tuple[int, int]], us: float) -> List[str]:
    """A transmitter's own pin edges ``(cycle, value)`` for one frame (from
    its start bit's rise) against :data:`TX_WIN`: the start bit's driven
    part and length, each bit's driven part by its kind and the time from
    its rise to the next. Empty if all pass."""
    rises = [c for c, v in edges if v]
    falls = [c for c, v in edges if not v]
    out: List[str] = []
    for i, (r, f) in enumerate(zip(rises, falls)):
        act = (f - r) / us
        nxt = rises[i + 1] if i + 1 < len(rises) else None
        if i == 0:
            out += _win("start driven", act, *TX_WIN["start_act"])
            if nxt is not None:
                out += _win("start", (nxt - r) / us, *TX_WIN["start"])
            continue
        kind = "one" if act < SAMPLE_US else "zero"
        out += _win("bit %d %s" % (i, kind), act, *TX_WIN[kind])
        if nxt is not None:
            out += _win("bit %d period" % i, (nxt - r) / us, *TX_WIN["bit"])
    return out


# ------------------------------------------------------------------ devices
def should_ack(fields: Dict[str, object], f: int, me: Optional[int]) -> bool:
    """Whether a slave at address ``me`` acknowledges field ``f`` (2 slave
    address, 3 control, 4 length, 5.. data) of a frame read so far: only a
    normal (not broadcast) frame to ``me``, every field with good parity;
    the control only for a write (bit 3 set, Renesas table 21.4: the model
    slave takes writes only), the length only for 1 to 32 bytes (mode 1)."""
    if me is None or fields.get("broadcast") != NORMAL or fields.get("slave") != me:
        return False
    if not all(fields["parity_ok"].get(g, False) for g in range(1, f + 1)):
        return False
    if f >= 3 and not (fields.get("control") or 0) & 8:
        return False
    if f >= 4 and not 1 <= (fields.get("length") or 0) <= MAX_BYTES:
        return False
    return True


class Node:
    """A model IEBus unit. As a slave (``address``) it acknowledges, by
    holding the bus driven for a 0's length from each acknowledge bit's
    rise, every field :func:`should_ack` allows. As a master, :meth:`send`
    queues a :class:`Message`; it starts when the bus has been idle for
    ``idle_us`` after a frame, or at ``at``, or (``join``) together with the
    next start bit another unit begins; it drives each bit on its own
    39 us grid and reads the bus 26 us after each bit's start: a 1 of its
    own read as 0 in the broadcast bit or master address loses the
    arbitration (it stops driving), a NAK in a normal frame or any other
    difference stops the frame (``results``: "ok", "lost", "nak <field>",
    "error <bit>")."""

    def __init__(self, us: float, address: Optional[int] = None,
                 idle_us: float = 100.0) -> None:
        self.us = us
        self.address = address
        self.idle_us = idle_us
        self.decoder = Decoder(us)
        self.queue: List[Tuple[Message, Optional[int], bool, Optional[int]]] = []
        self.results: List[str] = []
        self.acked: List[int] = []          # cycles of the ACK drives started
        self.level = 0
        self._drive: List[Tuple[float, float]] = []
        self._tx: Optional[dict] = None

    def send(self, m: Message, at: Optional[int] = None, join: bool = False,
             corrupt: Optional[int] = None) -> None:
        self.queue.append((m, at, join, corrupt))

    def _start(self, m: Message, t0: float, corrupt: Optional[int]) -> None:
        bits = frame_bits(m, corrupt)
        lay = layout(len(m.data))
        us = self.us
        self._drive.append((t0, t0 + START_ACT_US * us))
        starts = [t0 + (START_US + k * BIT_US) * us for k in range(len(bits))]
        self._tx = {"m": m, "bits": bits, "lay": lay, "starts": starts, "k": 0}
        self._plan_bit()

    def _plan_bit(self) -> None:
        tx = self._tx
        k = tx["k"]
        if k >= len(tx["bits"]):
            self.results.append("ok")
            self._tx = None
            return
        s = tx["starts"][k]
        self._drive.append((s, s + (ONE_US if tx["bits"][k] else ZERO_US) * self.us))

    def clock(self, level: int, cycle: int) -> None:
        d = self.decoder
        was, last_rise = d.level, d.rise
        d.clock(level, cycle)
        us = self.us
        tx = self._tx
        if tx is not None and cycle >= tx["starts"][tx["k"]] + SAMPLE_US * us:
            k = tx["k"]
            got = 0 if level else 1
            kind, f = tx["lay"][k]
            sent = tx["bits"][k]
            stop = None
            if kind == ARB and sent == 1 and got == 0:
                stop = "lost"
            elif kind == ACKB and got == NAK and tx["m"].broadcast == NORMAL:
                stop = "nak %d" % f
            elif kind != ACKB and got != sent:
                stop = "error %d" % k
            if stop:
                self.results.append(stop)
                self._tx = None
                self._drive = [p for p in self._drive if p[0] <= cycle]
            else:
                tx["k"] = k + 1
                self._plan_bit()
        if self._tx is None and self.queue and not self._busy(cycle):
            m, at, join, corrupt = self.queue[0]
            if at is not None:
                go = cycle >= at
            elif join:
                go = level and not was and d.open is None
            else:
                go = (not level and d.open is None
                      and cycle - last_rise >= self.idle_us * us)
            if go:
                self.queue.pop(0)
                self._start(m, cycle + 1, corrupt)
        f = d.open
        if (level and not was and f is not None and self.address is not None):
            idx = len(f.bits)
            fields = f.parse()
            n = fields.get("length") or 0
            lay = layout(min(n, MAX_BYTES)) if "length" in fields else layout(0)
            if idx < len(lay) and lay[idx][0] == ACKB and should_ack(fields, lay[idx][1], self.address):
                self.acked.append(cycle)
                self._drive.append((cycle + 1, cycle + 1 + ZERO_US * us))
        nxt = cycle + 1
        self._drive = [p for p in self._drive if p[1] > nxt]
        self.level = 1 if any(a <= nxt < b for a, b in self._drive) else 0

    def _busy(self, cycle: int) -> bool:
        return any(b > cycle for a, b in self._drive)


class Bus(Model):
    """The IEBus pair on the bench, at logic level: driven (1) dominates.

    ``tx`` are the chip's transmit pins (1 = the transceiver drives the bus
    to its logic-0 state), one per node; every ``rx`` pin (a ``ui`` input)
    gets the bus level, as each transceiver's receive output would (1 while
    the bus is driven). The bus in cycle ``c`` is driven if a chip pin was 1
    in cycle ``c - 1`` (the board wire's one clock) or a model node drives
    it. :attr:`decoder` decodes the bus; :attr:`edges` holds each chip
    pin's own edges ``(cycle, value)``."""

    def __init__(self, us: float, nodes: Iterable[Node] = (),
                 tx: Sequence[PinSpec] = ("OUT0",),
                 rx: Sequence[PinSpec] = ("IN0",)) -> None:
        self.us = us
        self.nodes = list(nodes)
        self.tx = [pad_of(p) for p in tx]
        self.rx = [pad_of(p) for p in rx]
        self.decoder = Decoder(us)
        self.level = 0
        self.edges: Dict[Tuple[str, int], List[Tuple[int, int]]] = {p: [] for p in self.tx}
        self._last = {p: 0 for p in self.tx}

    def drive(self, drive: Drive, cycle: int) -> None:
        for pad in self.rx:
            drive.set(pad, self.level)

    def observe(self, lines: Lines) -> None:
        cycle = lines.cycle
        self.decoder.clock(self.level, cycle)
        for node in self.nodes:
            node.clock(self.level, cycle)
        chip = 0
        for p in self.tx:
            v = lines.get(p)
            if v != self._last[p]:
                self.edges[p].append((cycle, v))
                self._last[p] = v
            chip |= v
        self.level = int(bool(chip) or any(n.level for n in self.nodes))

    def frames(self) -> List[Frame]:
        return self.decoder.all_frames()

    def edges_of(self, pin: PinSpec, lo: int = 0, hi: int = 1 << 62) -> List[Tuple[int, int]]:
        return [(c, v) for c, v in self.edges[pad_of(pin)] if lo <= c < hi]
