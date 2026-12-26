"""eBUS reference models: symbols, CRC, telegrams, a decoder and bus devices.

Written on 2026-12-26 from the eBUS specification, not from the firmware:

* "eBUS Specification, Physical Layer - OSI 1, Data Link Layer - OSI 2",
  V1.3.1, 03/2007, eBUS Interest Group (file Spec_Prot_12_V1_3_1_E.pdf,
  read from the mikrocontroller.net mirror, attachment 52240):
  section 2: 2400 baud +/- 1.2 %, standard UART character (8 bits, start
  and stop bit), the bus LOW-active (a 0 is the dominant level), CRC
  polynomial x^8 + x^7 + x^4 + x^3 + x + 1; section 3: start bit (LOW),
  then bit0 .. bit7, then the stop bit; section 4.1/4.2: the master-master
  telegram QQ ZZ PB SB NN DB1..DBn CRC, ACK, SYN and the master-slave
  telegram, which adds after the slave's ACK the slave part NN DB1..DBn
  CRC and the master's ACK; section 4.1.1: a slave address is its master's
  address + 5; section 4.3: broadcast (ZZ = FEh) is not acknowledged;
  section 5.1: SYN = AAh, and AAh inside a telegram is sent as A9h 01h,
  A9h as A9h 00h; section 5.6: 0 <= NN <= 16, counted before expansion;
  section 5.8 and 7: ACK = 00h, NACK = FFh; section 7.2: the CRC is formed
  "over the expanded byte transmission sequence" and may itself be sent
  expanded; section 7.4: a NACKed part is repeated once, no more; section
  7.5: after a good telegram the master sends SYN; section 6.2: arbitration
  on the address byte sent after SYN, masters of the same priority class
  (low nibble) may try again at the next SYN; section 6.2.2.1: master
  addresses have each nibble in {0, 1, 3, 7, F}; section 6.3/10.8: the
  address byte's start edge comes tZmin = 4300 us after the SYN's start
  edge, at most tVmax later (59.93 us at nominal rate, 14.38 us at -1.2 %);
  section 6.4: the lock counter; section 9.1: AUTO-SYN is sent "35 ms
  after uninterrupted HIGH level".
* ebusd (github.com/john30/ebusd, master branch read 2026-12-26):
  src/lib/ebus/symbol.cpp lines 36-39 (the CRC table, "polynom 0x9b")
  and 103-104 (the update ``crc = table[crc] ^ value``: the CRC is the
  remainder of the symbol stream itself, not of the stream times x^8, so
  it is not the common table-driven CRC-8); src/lib/ebus/test/
  test_symbol.cpp lines 71-78 (``10feb5050427a915aa`` unescaped gives
  CRC 77h over the expanded stream); the ebusd wiki page "3.1. TCP client
  commands" lines 569 and 572, two captured telegrams with good CRCs:
  ``1025b50903290000 e4 / 00 / 050000920300 89 / 00`` and
  ``3115b509030d8700 ff / 00 / 0415450000 02 / 00``.
* Not read: the application-layer specification (Spec_Prot_7_V1_6_1);
  nothing here depends on it. The specification does not say who sends
  SYN after a failed telegram; the models here leave it to AUTO-SYN.

:class:`EbusBus` is the bench model: the wired AND of the chip's TX pins
(one clock late, the transceiver loop) and every model device's drive, 1
recessive. :class:`EbusDecoder` turns the bus into symbols;
:func:`telegrams` splits a symbol stream at SYN and parses it.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from tools.protomodels.bench import Drive, Lines, Model, PinSpec, pad_of

CLOCK = 45_450_000          # the signed-off clock of the tests, Hz
BAUD = 2400                 # spec 2
SYN = 0xAA                  # spec 5.1
ESC = 0xA9                  # spec 5.1
ACK = 0x00                  # spec 5.8
NACK = 0xFF                 # spec 7
BROADCAST = 0xFE            # spec 4.3
MAX_NN = 16                 # spec 5.6
TZ_MIN_US = 4300.0          # spec 6.3/10.8: SYN start edge to address start edge
TV_MAX_US = 59.93           # spec 6.3: the window at the nominal rate
TV_MAX_SLOW_US = 14.38      # spec 6.3: the window at -1.2 %
AUTO_SYN_MS = 35.0          # spec 9.1
NIBBLES = (0x0, 0x1, 0x3, 0x7, 0xF)   # spec 6.2.2.1


def bit_us() -> float:
    return 1e6 / BAUD


def is_master(addr: int) -> bool:
    """Spec 6.2.2.1: both nibbles in {0, 1, 3, 7, F}."""
    return (addr >> 4) in NIBBLES and (addr & 15) in NIBBLES


def slave_of(master: int) -> int:
    """Spec 4.1.1: the slave address of a master is its address + 5."""
    return (master + 5) & 0xFF


def _table() -> List[int]:
    table = []
    for i in range(256):
        c = i
        for _ in range(8):
            c = ((c << 1) ^ 0x9B) & 0xFF if c & 0x80 else (c << 1) & 0xFF
        table.append(c)
    return table


CRC_TABLE = _table()        # ebusd symbol.cpp line 39: 00 9b ad 36 c1 5a 6c f7 ...


def crc8(symbols: Iterable[int]) -> int:
    """The eBUS CRC of ``symbols`` as they go on the wire (expanded),
    init 0, ebusd's update ``crc = table[crc] ^ symbol``."""
    crc = 0
    for s in symbols:
        crc = CRC_TABLE[crc] ^ (s & 0xFF)
    return crc


def escape(data: Iterable[int]) -> List[int]:
    """Spec 5.1: A9h -> A9h 00h, AAh -> A9h 01h."""
    out: List[int] = []
    for b in data:
        if b in (ESC, SYN):
            out += [ESC, b - ESC]
        else:
            out.append(b)
    return out


def unescape(symbols: Sequence[int]) -> List[int]:
    out: List[int] = []
    it = iter(symbols)
    for s in it:
        if s == ESC:
            out.append(ESC + next(it))
        else:
            out.append(s)
    return out


def with_crc(data: Sequence[int]) -> List[int]:
    """Expanded symbols of ``data`` followed by its CRC, itself expanded."""
    syms = escape(data)
    return syms + escape([crc8(syms)])


def master_part(qq: int, zz: int, pb: int, sb: int, data: Sequence[int]) -> List[int]:
    """QQ ZZ PB SB NN DB.. CRC on the wire (spec 4.2)."""
    assert len(data) <= MAX_NN
    return with_crc([qq, zz, pb, sb, len(data)] + list(data))


def slave_part(data: Sequence[int]) -> List[int]:
    """NN DB.. CRC on the wire (spec 4.2)."""
    assert len(data) <= MAX_NN
    return with_crc([len(data)] + list(data))


def byte_bits(value: int) -> List[int]:
    """Spec 3: start bit (LOW), bit0 .. bit7, stop bit."""
    return [0] + [(value >> i) & 1 for i in range(8)] + [1]


# ------------------------------------------------------------------ decoding
@dataclass
class Symbol:
    """One character as a receiver saw it: its start edge, value, whether
    the stop bit was high, and every bus edge from the start edge to the
    stop bit's sample as ``(cycle, level)``."""

    start: int
    T: float
    value: int = 0
    framing_ok: bool = True
    edges: List[Tuple[int, int]] = field(default_factory=list)

    @property
    def end(self) -> float:
        """The end of the stop bit at the receiver's bit time."""
        return self.start + 10 * self.T


class EbusDecoder:
    """Decodes the bus at ``T`` clocks a bit: each character from its
    start edge, each bit sampled at its middle (spec 3)."""

    def __init__(self, T: float) -> None:
        self.T = float(T)
        self.symbols: List[Symbol] = []
        self.prev = 1
        self.last_low = -1
        self._sym: Optional[Symbol] = None
        self._samples: List[int] = []
        self._next = 0.0

    def feed(self, level: int, cycle: int) -> Optional[Symbol]:
        """The bus level during ``cycle``; returns a symbol completed now."""
        if level == 0:
            self.last_low = cycle
        if level != self.prev:
            if self._sym is not None:
                self._sym.edges.append((cycle, level))
            elif level == 0:
                self._sym = Symbol(cycle, self.T, edges=[(cycle, 0)])
                self._samples = []
                self._next = cycle + 0.5 * self.T
            self.prev = level
        if self._sym is not None and cycle >= self._next:
            return self._sample(level)
        return None

    @property
    def busy(self) -> bool:
        return self._sym is not None

    def idle_since(self) -> float:
        end = self.symbols[-1].end if self.symbols else -1e9
        return max(end, self.last_low + 1.0)

    def _sample(self, level: int) -> Optional[Symbol]:
        sym = self._sym
        self._samples.append(level)
        k = len(self._samples)
        if k == 1 and level:
            self._sym = None                    # a glitch
            return None
        if k < 10:
            self._next = sym.start + (k + 0.5) * self.T
            return None
        sym.value = sum(b << i for i, b in enumerate(self._samples[1:9]))
        sym.framing_ok = level == 1
        self._sym = None
        self.symbols.append(sym)
        return sym

    def values(self) -> List[int]:
        return [s.value for s in self.symbols]


def segments(values: Sequence[int]) -> List[List[int]]:
    """The symbol stream split at SYN, empty pieces dropped: one list per
    bus access (a telegram and its answers, or an arbitration that went
    nowhere)."""
    out: List[List[int]] = []
    cur: List[int] = []
    for v in values:
        if v == SYN:
            if cur:
                out.append(cur)
            cur = []
        else:
            cur.append(v)
    if cur:
        out.append(cur)
    return out


def check_symbols(syms: Sequence[Symbol], T: float, *, tol: float = 0.01,
                  slack: float = 8) -> List[str]:
    """Every edge of every symbol on the bit grid its start edge sets
    (within ``tol`` of the elapsed time plus ``slack`` clocks) and every
    stop bit high. An empty list means good."""
    bad = []
    for s in syms:
        if not s.framing_ok:
            bad.append("framing at %d" % s.start)
        for cycle, _ in s.edges:
            k = round((cycle - s.start) / T)
            off = cycle - s.start - k * T
            if abs(off) > tol * k * T + slack:
                bad.append("edge %d of symbol at %d off by %.1f" % (k, s.start, off))
    return bad


def address_delays(syms: Sequence[Symbol], T: float) -> List[float]:
    """For every SYN followed by a character within 11 bit times of its
    start edge, that character's start edge after the SYN's, in
    microseconds at ``T`` clocks a bit (spec 6.3/10.8 window)."""
    out = []
    for a, b in zip(syms, syms[1:]):
        if a.value == SYN and b.value != SYN and b.start - a.start < 11 * T:
            out.append((b.start - a.start) / T * bit_us())
    return out


# ---------------------------------------------------------------- devices
class _Device:
    """A model device on the bus: a decoder, a character transmitter at its
    own bit time, and :meth:`on_symbol` called for every character it did
    not send itself."""

    def __init__(self, T: float) -> None:
        self.T = float(T)
        self.decoder = EbusDecoder(self.T)
        self.level = 1
        self._bits: List[Tuple[float, int]] = []    # (start cycle, level)
        self._own = 0                               # own characters to skip

    def transmit(self, start: float, symbols: Sequence[int]) -> None:
        """Send ``symbols`` back to back from ``start``."""
        t = float(start)
        for v in symbols:
            for b in byte_bits(v):
                self._bits.append((t, b))
                t += self.T
        self._own += len(symbols)

    @property
    def sending(self) -> bool:
        return bool(self._bits) or self._own > 0

    def on_symbol(self, sym: Symbol) -> None:      # pragma: no cover
        pass

    def idle(self, bus: int, cycle: int) -> None:
        pass

    def clock(self, bus: int, cycle: int) -> None:
        sym = self.decoder.feed(bus, cycle)
        if sym is not None:
            if self._own:
                self._own -= 1
            else:
                self.on_symbol(sym)
        while len(self._bits) > 1 and self._bits[1][0] <= cycle + 1:
            self._bits.pop(0)
        if self._bits and self._bits[0][0] <= cycle + 1:
            if self._bits[0][0] + self.T <= cycle + 1:
                self._bits.pop(0)
                self.level = 1
            else:
                self.level = self._bits[0][1]
        else:
            self.level = 1
        if not self.sending:
            self.idle(bus, cycle)


class EbusSynGen(_Device):
    """Sends AUTO-SYN when the bus has been HIGH for 35 ms (spec 9.1),
    counted in bit times so that it scales with ``T``; ``first`` (bit
    times; a test may overwrite :attr:`first` in clocks) sets the wait for
    the first one only, to save test time."""

    def __init__(self, T: float, *, first: Optional[float] = None) -> None:
        super().__init__(T)
        self.wait = AUTO_SYN_MS * 1000 / bit_us() * self.T
        self.first = None if first is None else first * self.T
        self.sent = 0

    def idle(self, bus: int, cycle: int) -> None:
        wait = self.wait
        if self.first is not None and not self.sent:
            wait = self.first           # a test's shortcut to the first SYN
        if bus and not self.decoder.busy and \
                cycle + 1 - self.decoder.idle_since() >= wait:
            self.transmit(cycle + 1, [SYN])
            self.sent += 1


def _complete(raw: Sequence[int], head: int) -> Optional[Tuple[List[int], int]]:
    """``(unescaped bytes, raw symbols before the CRC)`` once ``raw`` holds
    ``head`` bytes, NN data bytes and the CRC (``head`` is 5 for a master
    part, 1 for a slave part); None while incomplete."""
    try:
        u = unescape(raw)
    except StopIteration:
        return None
    if len(u) < head:
        return None
    total = head + u[head - 1] + 1
    if len(u) < total:
        return None
    crc_raw = 2 if u[total - 1] in (ESC, SYN) else 1
    return u[:total], len(raw) - crc_raw


class EbusSlave(_Device):
    """A slave at ``addr``: answers a master part to it with a good CRC by
    ACK and ``data`` (spec 4.2), a bad one by NACK; repeats its answer once
    after the master's NACK (spec 7.4). ``spoil`` answers have their CRC
    flipped, ``nack`` good master parts are NACKed anyway. ``gap`` is the
    idle time in bit times before it answers. :attr:`seen` holds every
    master part it took, unescaped, with whether its CRC was good."""

    def __init__(self, T: float, addr: int, data: Sequence[int] = (), *,
                 spoil: int = 0, nack: int = 0, gap: float = 1.0) -> None:
        super().__init__(T)
        self.addr, self.data = addr, list(data)
        self.spoil, self.nack, self.gap = spoil, nack, gap
        self.seen: List[Tuple[List[int], bool]] = []
        self.answers = 0
        self._raw: List[int] = []
        self._state = "head"        # head, ack (waiting for the master's), skip

    def _answer(self, at: float) -> None:
        part = slave_part(self.data)
        if self.spoil:
            self.spoil -= 1
            raw = escape([len(self.data)] + self.data)
            part = raw + escape([crc8(raw) ^ 0x01])
        self.transmit(at, [ACK] + part)
        self.answers += 1

    def on_symbol(self, sym: Symbol) -> None:
        at = sym.end + self.gap * self.T
        if sym.value == SYN:
            self._raw, self._state = [], "head"
            return
        if self._state == "skip":
            return
        if self._state == "ack":
            if sym.value == NACK and not self._repeated:
                self._repeated = True
                self.transmit(at, slave_part(self.data))
                self.answers += 1
            else:
                self._state = "skip"
            return
        self._raw.append(sym.value)
        done = _complete(self._raw, 5)
        if done is None:
            return
        u, n = done
        good = crc8(self._raw[:n]) == u[-1]
        if u[1] != self.addr:
            self._state = "skip"
            return
        self.seen.append((u, good))
        self._raw = []
        if good and self.nack:
            self.nack -= 1
            good = False
        if not good:
            self.transmit(at, [NACK])           # the master repeats from QQ
            return
        self._answer(at)
        self._repeated = False
        self._state = "ack"


@dataclass
class Job:
    """A telegram a model master was asked to send and what became of it."""

    master: List[int]               # QQ ZZ PB SB NN DB.. unescaped
    spoil: int = 0                  # master parts still to send with a bad CRC
    answer: Optional[List[int]] = None   # the slave's NN DB.., unescaped
    acks: List[int] = field(default_factory=list)   # every ACK/NACK received
    done: bool = False
    starts: List[int] = field(default_factory=list)


class EbusMaster(_Device):
    """A master that sends queued telegrams: after a SYN it starts the
    address byte ``tz`` microseconds after the SYN's start edge (default
    the middle of the spec 6.3 window), sends the master part, repeats it
    once after a NACK, takes the slave part, ACKs or NACKs it (one repeat
    asked for at most) and ends with SYN (spec 4.2, 7.4, 7.5). After a
    second NACK, or with no answer, it sends nothing more and leaves the
    SYN to AUTO-SYN, which also ends the job. It does not arbitrate (the
    tests use it alone with a chip slave)."""

    def __init__(self, T: float, *, tz_us: float = TZ_MIN_US + TV_MAX_SLOW_US / 2,
                 gap: float = 1.0) -> None:
        super().__init__(T)
        self.tz = tz_us / bit_us() * self.T
        self.gap = gap
        self.queue: List[Job] = []
        self._job: Optional[Job] = None
        self._raw: List[int] = []
        self._state = "wait"        # wait (for SYN), ack, slave, skip

    def send(self, qq: int, zz: int, pb: int, sb: int, data: Sequence[int] = (),
             *, spoil: int = 0) -> Job:
        job = Job([qq, zz, pb, sb, len(data)] + list(data), spoil=spoil)
        self.queue.append(job)
        return job

    def _part(self, job: Job) -> List[int]:
        syms = escape(job.master)
        crc = crc8(syms)
        if job.spoil:
            job.spoil -= 1
            crc ^= 0x01
        return syms + escape([crc])

    def _finish(self, at: Optional[float]) -> None:
        if at is not None:
            self.transmit(at, [SYN])
        self._job.done = True
        self.queue.pop(0)
        self._job, self._state = None, "wait"

    def on_symbol(self, sym: Symbol) -> None:
        at = sym.end + self.gap * self.T
        job = self._job
        if job is not None and sym.value == SYN:
            self._finish(None)          # AUTO-SYN: no answer came
            job = None
        if job is None:
            if sym.value == SYN and self.queue:
                job = self._job = self.queue[0]
                start = sym.start + self.tz
                job.starts.append(int(start))
                self.transmit(start, self._part(job))
                self._state, self._tries = "ack", 1
            return
        zz = job.master[1]
        if self._state == "ack":
            if zz == BROADCAST:
                return
            job.acks.append(sym.value)
            if sym.value == ACK:
                if is_master(zz):
                    self._finish(sym.end)
                else:
                    self._state, self._raw, self._stries = "slave", [], 1
            elif self._tries == 1:
                self._tries = 2
                self.transmit(at, self._part(job))
            else:
                self._finish(None)
            return
        if self._state == "slave":
            self._raw.append(sym.value)
            done = _complete(self._raw, 1)
            if done is None:
                return
            u, n = done
            raw, self._raw = self._raw, []
            if crc8(raw[:n]) == u[-1]:
                job.answer = u[:-1]
                self.transmit(at, [ACK])
                self._finish(at + 10 * self.T)
            elif self._stries == 1:
                self._stries = 2
                self.transmit(at, [NACK])
            else:
                self.transmit(at, [NACK])
                self._finish(at + 10 * self.T)

    def idle(self, bus: int, cycle: int) -> None:
        # a broadcast ends with SYN as soon as its own part has gone out
        job = self._job
        if job is not None and job.master[1] == BROADCAST and self._state == "ack":
            self._finish(cycle + 1)


# ----------------------------------------------------------------------- bus
class EbusListener(_Device):
    """A device that only listens (the tests' ear on the bus)."""


class EbusBus(Model):
    """The bus on the bench: a wired AND, 1 (HIGH) recessive (spec 2).

    The level of cycle ``c`` is the AND of the chip's TX pins as they were
    in cycle ``c - 1`` (the transceiver loop) and of every device's drive;
    every chip RX pin sees it. :attr:`edges` records every change."""

    def __init__(self, devices: Iterable = (), tx: Sequence[PinSpec] = ("OUT0",),
                 rx: Sequence[PinSpec] = ("IN0",)) -> None:
        self.devices = list(devices)
        self.tx_pads = [pad_of(p) for p in tx]
        self.rx_pads = [pad_of(p) for p in rx]
        self.level = 1
        self.edges: List[Tuple[int, int]] = []
        self._chip = 1

    def add(self, device) -> None:
        self.devices.append(device)

    def drive(self, drive: Drive, cycle: int) -> None:
        level = self._chip
        for d in self.devices:
            level &= d.level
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
        for d in self.devices:
            d.clock(self.level, lines.cycle)
