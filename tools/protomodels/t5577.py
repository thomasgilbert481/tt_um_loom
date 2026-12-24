"""T5577 (ATA5577C) read/write 125 kHz RFID reference models: a tag and a reader.

Written from the data sheet, not from the firmware: Microchip, "ATA5577C
Read/Write LF RFID IDIC 100 to 150 kHz", DS70005357B (2020), 55 pages, read
from ww1.microchip.com on 2026-12-24. Every figure below names its place:

* **Memory** (3.12, Fig. 3-2): 11 blocks of 33 bits, page 0 blocks 0..7,
  page 1 blocks 0..3 (1 and 2 traceability, 3 the AFE options); "Bit '0'
  of every block is the lock bit"; "Once locked, the block (including the
  lock bit itself) is not reprogrammable via the RF field". Block 7 of
  page 0 "may be used as a protection password".
* **Configuration** (Fig. 4-2, block 0 page 0, basic mode; bit 1 is the
  first bit sent, the MSB of the 32-bit word): master key bits 1..4, data
  bit rate bits 12..14 (RF/8, 16, 32, 40, 50, 64, 100, 128 for 0..7),
  modulation bits 16..20 (00000 direct, 01000 Manchester, 10000
  bi-phase, others FSK/PSK), PSK CF 21..22, AOR 23, MAXBLK 25..27, PWD
  28, ST 29, init delay 32. Table 8-3: delivered as 0x00088040, "RF/32,
  Manchester, Maxblock = 2".
* **Uplink** (Table 4-1): "Manchester 0 = falling edge, 1 = rising edge";
  "Bi-phase 1 = creates an additional mid-bit change"; "NRZ 1 = damping
  on". 4.11.1: Regular-Read sends block 1 bit 1 to block MAXBLK bit 32
  and cycles; "Every time the ATA5577C enters Regular or Block-Read mode,
  the first bit transmitted is a logical '0'"; MAXBLK 0 sends block 0.
  4.11.2: direct access (opcode, a 0, 3 address bits) reads one block
  over and over (Block-Read).
* **Downlink** (4.12, Table 4-4, Table 4-5, fixed bit length protocol,
  normal downlink, TC = 8 us at 125 kHz): start gap Sgap 8..50 TC (typ
  15), write gap Wgap 8..20 TC (typ 10), "gap separation" d0 16..32 TC
  (typ 24) for a 0 and d1 48..64 TC (typ 56) for a 1; "When there is no
  gap for more than 64 field clocks after a previous gap, the ATA5577C
  exits the Downlink mode".
* **Commands** (4.12.2, Fig. 4-15, Table 5-1): opcode '1p' for page p,
  '00' reset, '01' test (refused here); standard write = opcode, lock bit,
  32 data bits, 3 address bits (38 bits); with PWD = 1 the 32-bit
  password follows the opcode (70 bits); direct access = opcode, 0, address
  (6 bits; 38 with the password); 2 bits = reset or page regular read.
  "The data bits are read in the same order as written."
* **Password** (4.8): "compared bit-by-bit with the contents of block 7";
  on a mismatch the tag "restarts in Regular-Read mode".
* **Errors** (5.1): a bad gap separation, a wrong password or a wrong bit
  count send the tag to Regular-Read "starting with block 1 of the page
  defined in the command sequence"; (5.2) a write to a locked block is
  not programmed and the tag sends the addressed block in Block-Read.
* **Programming** (4.13, Fig. 4-23): "Typical programming time is 5.6 ms",
  then Block-Read of the block just programmed.
* **Power-up** (4.5, 4.12.1): init 192 TC plus POR, "~3 ms"; "A start gap
  is accepted at any time after the Mode register is loaded (>= 3 ms)";
  "Any field gap occurring during this initialization phase, restarts the
  complete sequence".

Not in the data sheet, so chosen here and marked as such:

* where "gap separation" is measured. Fig. 4-17 does not draw it, and
  since a start gap may be 50 TC it cannot run from the start of the
  previous gap (a first 1 would be at least 58 + 48 TC). The two readings
  left are the field-on time between two gaps and that time plus the gap
  that ends it. :class:`TagModel` with ``strict=True`` (the default)
  accepts a bit only when **both** fall in the window, so a reader that
  passes it is right under either reading;
* a fixed POR delay (none) and the moment the first uplink bit starts (the
  tick after init or programming), and no modulation during the downlink
  or programming (Fig. 4-23 draws none);
* the sequence terminator (ST) and the FSK, PSK and NRZ encoders are not
  modelled: a configuration that asks for them raises ``NotImplementedError``.

Logic-level pins (the brief's baseband): ``FIELD`` is the reader's field as
a level, 1 on and 0 in a gap; ``MOD`` is the tag's modulator, 1 = damping
on (Table 4-1, NRZ). The tag model counts its field clocks on the bench's
clock at ``tc`` clocks per TC, the nominal field, as the reader that made
the field does.

Bench models (``tools.protomodels.bench.Model``): :class:`TagModel` under
a chip's field; :class:`ReaderModel`, which drives a field with commands
as gaps (by default at the widths ``firmware/t5577_writer.loom`` uses,
valid under both readings) and reads a chip tag's Manchester answer;
:class:`PadLog` and :func:`gap_widths`, which measure every gap on the
FIELD pad.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from tools.protomodels.bench import Drive, Lines, Model, PinSpec, pad_of

FIELD_HZ = 125_000              # Table 4-4 note: TC = 1/fC = 8 us at 125 kHz
TC_US = 8
#: Table 4-5, fixed bit length protocol, normal downlink, in TC: (min, typ, max)
SGAP = (8, 15, 50)
WGAP = (8, 10, 20)
D0 = (16, 24, 32)
D1 = (48, 56, 64)
EXIT_TC = 64                    # 4.12: no gap for more than 64 TC ends the command
INIT_TC = 375                   # 4.12.1: a start gap is accepted after >= 3 ms
PROG_TC = 700                   # 4.13: typical programming time 5.6 ms = 700 TC
#: Fig. 4-2, data bit rate bits 12..14 -> field clocks per bit
RATES = (8, 16, 32, 40, 50, 64, 100, 128)
MANCHESTER, BIPHASE = 0b01000, 0b10000      # Fig. 4-2, bits 16..20
DELIVERY = 0x00088040           # Table 8-3: RF/32, Manchester, MAXBLK 2


@dataclass(frozen=True)
class Config:
    """Block 0 page 0 in basic mode (Fig. 4-2); bit k of the figure is
    ``(word >> (32 - k)) & 1``."""
    word: int

    def field(self, first: int, last: int) -> int:
        width = last - first + 1
        return (self.word >> (32 - last)) & ((1 << width) - 1)

    @property
    def rate(self) -> int:              # field clocks per bit
        return RATES[self.field(12, 14)]

    @property
    def modulation(self) -> int:
        return self.field(16, 20)

    @property
    def maxblk(self) -> int:
        return self.field(25, 27)

    @property
    def pwd(self) -> bool:
        return bool(self.field(28, 28))

    @property
    def st(self) -> bool:
        return bool(self.field(29, 29))


def config_word(rate: int, modulation: int = MANCHESTER, maxblk: int = 2,
                pwd: bool = False) -> int:
    """The configuration word for the fields this model knows (Fig. 4-2)."""
    word = RATES.index(rate) << (32 - 14)
    word |= modulation << (32 - 20)
    word |= maxblk << (32 - 27)
    word |= int(pwd) << (32 - 28)
    return word


# --------------------------------------------------------------- commands
def _bits(value: int, width: int) -> List[int]:
    return [(value >> (width - 1 - i)) & 1 for i in range(width)]


def write_bits(page: int, block: int, data: int, lock: int = 0,
               password: Optional[int] = None) -> List[int]:
    """Standard write (38 bits) or, with ``password``, protected write (70
    bits): opcode '1p', [password], lock bit, data bit 1 first, address
    (4.12.2, Fig. 4-15)."""
    pw = [] if password is None else _bits(password, 32)
    return [1, page & 1] + pw + [lock & 1] + _bits(data, 32) + _bits(block, 3)


def direct_bits(page: int, block: int, password: Optional[int] = None) -> List[int]:
    """Direct access (6 bits, or 38 with the password): opcode, 0, address."""
    pw = [] if password is None else _bits(password, 32)
    return [1, page & 1] + pw + [0] + _bits(block, 3)


# ----------------------------------------------------------------- uplink
def manchester_halves(bits: Sequence[int]) -> List[int]:
    """Table 4-1: a 0 is a falling edge in mid-bit (1 then 0), a 1 a rising
    edge (0 then 1); MOD 1 is damping on."""
    out: List[int] = []
    for b in bits:
        out += [1 - b, b]
    return out


class Uplink:
    """The half-bit levels a read mode sends: a leading 0 (4.11.1), then
    ``cycle`` over and over, in the configured code. Bi-phase (Table 4-1):
    the level changes at every bit boundary and a 1 adds a change in
    mid-bit; the level before the first bit is taken as 0 (MOD idle)."""

    def __init__(self, cycle: Sequence[int], modulation: int) -> None:
        if modulation not in (MANCHESTER, BIPHASE):
            raise NotImplementedError("modulation %05b is not modelled" % modulation)
        if not cycle:
            raise ValueError("nothing to send")
        self.cycle = list(cycle)
        self.modulation = modulation
        self.halves: List[int] = []
        self.sent = 0               # bits encoded so far, the leading 0 included
        self._level = 0

    def bit(self, index: int) -> int:
        return 0 if index == 0 else self.cycle[(index - 1) % len(self.cycle)]

    def level(self, half: int) -> int:
        while len(self.halves) <= half:
            b = self.bit(self.sent)
            self.sent += 1
            if self.modulation == MANCHESTER:
                self.halves += [1 - b, b]
            else:
                self._level ^= 1
                first = self._level
                if b:
                    self._level ^= 1
                self.halves += [first, self._level]
        return self.halves[half]


# -------------------------------------------------------------------- tag
@dataclass
class Bit:
    """One downlink bit as the tag measured it, in TC."""
    value: Optional[int]        # None: in neither window
    on: float                   # field-on time between the two gaps
    gap: float                  # the gap that ended it


@dataclass
class Command:
    """One command the tag received and what it did with it."""
    bits: List[int]
    start_gap: float
    action: str                 # 'write', 'locked', 'read', 'regular', 'reset', 'error: ...'
    page: int = 0
    block: int = 0
    data: Optional[int] = None


class TagModel(Model):
    """An ATA5577C under a logic-level field on ``field_pin`` (a chip output)
    that answers on ``mod_pin`` (a chip input), counting ``tc`` clocks per
    field clock. ``blocks[(page, n)] = (lock, data)``; unset blocks are 0
    and unlocked, page 1 blocks 1 and 2 locked (3.12)."""

    def __init__(self, field_pin: PinSpec, mod_pin: PinSpec, tc: float,
                 config: int = DELIVERY, strict: bool = True,
                 blocks: Optional[Dict[Tuple[int, int], Tuple[int, int]]] = None) -> None:
        self.fpad = pad_of(field_pin)
        self.mpad = pad_of(mod_pin)
        self.tc = float(tc)
        self.strict = strict
        self.blocks: Dict[Tuple[int, int], Tuple[int, int]] = {
            (p, n): (0, 0) for p in (0, 1) for n in range(8)}
        self.blocks[(1, 1)] = (1, 0xE0150000)       # Fig. 3-3: ACL E0h, MFC 15h
        self.blocks[(1, 2)] = (1, 0x00000000)
        self.blocks[(0, 0)] = (0, config)
        self.blocks.update(blocks or {})
        self.state = "off"
        self.before = "off"         # the state a gap interrupted
        self._lock = 0
        self.page = 0
        self.now = -1
        self.field = 0
        self.edge = 0               # cycle of the last field edge
        self.until = 0              # end of init or programming
        self.pending: Optional[Command] = None
        self.uplink: Optional[Uplink] = None
        self.t0 = 0
        self.half = 0.0
        self.mod = 0
        self.bits: List[Bit] = []
        self.start_gap = 0.0
        self.on_tc = 0.0
        self.commands: List[Command] = []
        self.gaps: List[Tuple[str, float]] = []     # ('start'|'write'|'other', TC)
        self.log: List[Tuple[int, str]] = []
        self.mod_edges: List[Tuple[int, int]] = []

    # ------------------------------------------------------------ helpers
    @property
    def config(self) -> Config:
        return Config(self.blocks[(0, 0)][1])

    def data(self, page: int, n: int) -> int:
        if n == 0:
            return self.blocks[(0, 0)][1]           # 3.12: block 0 is always page 0's
        if page == 1 and n >= 4:
            return 0                                # 4.11.2 note
        return self.blocks[(page, n)][1]

    def _read(self, cycle: List[int], why: str) -> None:
        cfg = self.config
        self.state = "read"
        self.uplink = Uplink(cycle, cfg.modulation)
        self.t0 = self.now + 1
        self.half = cfg.rate * self.tc / 2
        self.log.append((self.now, why))

    def regular_read(self) -> None:
        cfg = self.config
        last = cfg.maxblk
        blocks = [0] if last == 0 else list(range(1, last + 1))
        self._read([b for n in blocks for b in _bits(self.data(self.page, n), 32)],
                   "regular read page %d" % self.page)

    def block_read(self, n: int) -> None:
        self._read(_bits(self.data(self.page, n), 32), "block read %d/%d" % (self.page, n))

    def classify(self, on: float, gap: float) -> Optional[int]:
        """Table 4-5's windows, under both readings of "gap separation"
        when ``strict`` (module docstring)."""
        reads = (on, on + gap) if self.strict else (on,)
        for value, (lo, _, hi) in ((0, D0), (1, D1)):
            if all(lo <= r <= hi for r in reads):
                return value
        return None

    def execute(self) -> None:
        """The command just ended (64 TC with no gap): Table 5-1, 4.8, 5.1, 5.2."""
        bits = [b.value for b in self.bits]
        cmd = Command(bits=[b if b is not None else -1 for b in bits],
                      start_gap=self.start_gap, action="")
        self.commands.append(cmd)

        def error(why: str) -> None:
            cmd.action = "error: " + why
            if len(bits) >= 2 and bits[0] == 1 and bits[1] is not None:
                self.page = bits[1]
            self.regular_read()

        if None in bits:
            return error("a gap separation in neither window")
        n, cfg = len(bits), self.config
        if n == 2:
            if bits == [0, 0]:
                cmd.action = "reset"
                self.state, self.until = "init", self.now + INIT_TC * self.tc
                return
            if bits[0] == 1:
                cmd.action, self.page = "regular", bits[1]
                return self.regular_read()
            return error("opcode 01 (test mode) is not modelled")
        if bits[0] != 1:
            return error("opcode %d%d" % tuple(bits[:2]))
        page, rest = bits[1], bits[2:]
        kinds = {70: "write", 38: "direct"} if cfg.pwd else {38: "write", 6: "direct"}
        if n not in kinds:
            return error("%d bits with PWD = %d" % (n, cfg.pwd))
        if cfg.pwd:
            pw = int("".join(map(str, rest[:32])), 2)
            rest = rest[32:]
            if pw != self.blocks[(0, 7)][1]:
                return error("password")
        self.page = cmd.page = page
        if kinds[n] == "direct":
            if rest[0] != 0:
                return error("direct access without its 0 bit")
            cmd.block = int("".join(map(str, rest[1:4])), 2)
            cmd.action = "read"
            return self.block_read(cmd.block)
        cmd.block = int("".join(map(str, rest[33:36])), 2)
        cmd.data = int("".join(map(str, rest[1:33])), 2)
        target = (0, 0) if cmd.block == 0 else (page, cmd.block)
        if self.blocks[target][0]:
            cmd.action = "locked"
            return self.block_read(cmd.block)
        cmd.action = "write"
        self.pending = cmd
        self._lock = rest[0]
        self.state, self.until = "prog", self.now + PROG_TC * self.tc
        self.log.append((self.now, "programming %d/%d" % (page, cmd.block)))

    # ------------------------------------------------------------- clock
    def drive(self, drive: Drive, cycle: int) -> None:
        drive.set(self.mpad, self.mod)

    def _power_up(self) -> None:
        self.state, self.until = "init", self.now + INIT_TC * self.tc
        self.page = 0
        self.log.append((self.now, "power-up"))

    def _field_edge(self, f: int) -> None:
        off = (self.now - self.edge) / self.tc
        if f == 0:                                  # a gap starts
            if self.state == "downlink":
                self.on_tc = off
            self.before = self.state
            self.state = "gap"
            return
        before = self.before                        # the field is back
        if before in ("off", "init", "prog") or off > SGAP[2]:
            if before == "prog":
                self.log.append((self.now, "gap while programming: power lost"))
            return self._power_up()
        if before == "read":
            if off < SGAP[0]:
                self.gaps.append(("other", off))
                self.state = "read"                 # too short to be a start gap
                return
            self.gaps.append(("start", off))
            self.start_gap, self.bits, self.state = off, [], "downlink"
            return
        self.gaps.append(("write", off))            # before == "downlink"
        value = self.classify(self.on_tc, off)
        if not WGAP[0] <= off <= WGAP[2]:
            value = None
        self.bits.append(Bit(value, self.on_tc, off))
        self.state = "downlink"

    def observe(self, lines: Lines) -> None:
        self.now = lines.cycle
        f = lines.get(self.fpad)
        if f != self.field:
            self._field_edge(f)
            self.field, self.edge = f, self.now
        elif self.state == "init" and self.now >= self.until:
            self.regular_read()
        elif (self.state == "downlink" and f
              and (self.now - self.edge) / self.tc > EXIT_TC):
            self.execute()
        elif self.state == "prog" and self.now >= self.until:
            cmd = self.pending
            target = (0, 0) if cmd.block == 0 else (cmd.page, cmd.block)
            self.blocks[target] = (self._lock, cmd.data)
            self.block_read(cmd.block)
        mod = 0
        if self.state == "read" and self.now + 1 >= self.t0:
            mod = self.uplink.level(int((self.now + 1 - self.t0) / self.half))
        if mod != self.mod:
            self.mod_edges.append((self.now + 1, mod))
        self.mod = mod


class PadLog(Model):
    """Records every change of one pad as ``(cycle, level)``; the first
    entry is the level in cycle 0."""

    def __init__(self, pin: PinSpec) -> None:
        self.pad = pad_of(pin)
        self.edges: List[Tuple[int, int]] = []

    def observe(self, lines: Lines) -> None:
        v = lines.get(self.pad)
        if not self.edges or self.edges[-1][1] != v:
            self.edges.append((lines.cycle, v))


def gap_widths(edges: Sequence[Tuple[int, int]], tc: float
               ) -> Tuple[List[float], List[float], List[Tuple[float, float]]]:
    """From a FIELD log, in TC: the start gaps (a gap after more than 64 TC
    of field), the write gaps, and for every field-on interval that ends in
    a write gap ``(on, on + that gap)``, the two readings of "gap
    separation" (module docstring)."""
    starts: List[float] = []
    writes: List[float] = []
    seps: List[Tuple[float, float]] = []
    rise = None
    for (c, v), nxt in zip(edges, list(edges[1:]) + [None]):
        if v == 1:
            rise = c
            continue
        if rise is None or nxt is None:             # the reset level, or no end
            continue
        on, gap = (c - rise) / tc, (nxt[0] - c) / tc
        if on > EXIT_TC:
            starts.append(gap)
        else:
            writes.append(gap)
            seps.append((on, on + gap))
    return starts, writes, seps


# ----------------------------------------------------------------- reader
class ReaderModel(Model):
    """A reader: drives the field as a level on ``field_pin`` (a chip
    input), on from cycle 0, sends commands as gaps, and records the tag's
    MOD (a chip output). Widths in TC: a start gap ``sgap``, every bit
    ``on0``/``on1`` of field and then a ``wgap`` gap (the writer's
    widths by default, valid under both readings of a separation)."""

    def __init__(self, field_pin: PinSpec, mod_pin: PinSpec, tc: float,
                 sgap: float = 15, wgap: float = 10, on0: float = 19,
                 on1: float = 51) -> None:
        self.fpad = pad_of(field_pin)
        self.mpad = pad_of(mod_pin)
        self.tc = float(tc)
        self.widths = (sgap, wgap, on0, on1)
        self.offs: List[Tuple[int, int]] = []       # (first cycle off, first cycle on)
        self.mod_edges: List[Tuple[int, int]] = []
        self.level = 0
        self.now = -1

    def send(self, bits: Sequence[int], at: int) -> int:
        """Schedule a command whose start gap begins at cycle ``at``;
        returns the cycle the last gap ends (the field stays on after)."""
        sgap, wgap, on0, on1 = self.widths
        t = float(at)
        self.offs.append((round(t), round(t + sgap * self.tc)))
        t += sgap * self.tc
        for b in bits:
            t += (on1 if b else on0) * self.tc
            self.offs.append((round(t), round(t + wgap * self.tc)))
            t += wgap * self.tc
        return round(t)

    def field_off(self, at: int, until: int) -> None:
        self.offs.append((at, until))

    def drive(self, drive: Drive, cycle: int) -> None:
        on = not any(a <= cycle < b for a, b in self.offs)
        drive.set(self.fpad, int(on))

    def observe(self, lines: Lines) -> None:
        v = lines.get(self.mpad)
        if v != self.level:
            self.mod_edges.append((lines.cycle, v))
            self.level = v

    def answer(self, after: int, rate: int, nbits: int) -> List[Optional[int]]:
        """Manchester bits from the first rising MOD edge after cycle
        ``after`` (the start of the leading 0, 4.11.1): each bit's halves
        sampled at a quarter and three quarters of it (``None``: no mid-bit
        transition). The leading 0 is the first bit returned."""
        rise = next((c for c, v in self.mod_edges if c > after and v == 1), None)
        if rise is None:
            return []
        out: List[Optional[int]] = []
        for k in range(nbits):
            a = self.level_at(rise + (k + 0.25) * rate * self.tc)
            b = self.level_at(rise + (k + 0.75) * rate * self.tc)
            out.append(b if a != b else None)
        return out

    def level_at(self, cycle: float) -> int:
        level = 0
        for c, v in self.mod_edges:
            if c > cycle:
                break
            level = v
        return level
