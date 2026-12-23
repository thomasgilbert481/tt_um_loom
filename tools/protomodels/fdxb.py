"""ISO 11784/11785 FDX-B animal identification: the telegram, a tag, a reader.

ISO 11784 (the code) and ISO 11785 (the air interface) are sold by ISO and
were not read. This model is written from free secondary sources, read on
2026-12-22, and every item below names the one it comes from:

* **Proxmark3** (RfidResearchGroup, ``client/src/cmdlffdxb.c``, master):
  lines 33-55, the format comment: "BIPHASE, inverted, rf/32, with
  preamble of 00000000001 (128bits)", "8 databits + 1 parity (1)", then 38
  ID bits, 10 country code bits, 1 extra application (data block) bit, 14
  reserved bits, 1 animal bit, the 16-bit "ccitt CRC chksum over 64bit ID
  CODE" and 24 application (extension) bits; lines 69-70 "every 9th bit is
  0x01"; line 99 the data bytes at bits 11 + 9 i (eight data bits, then the
  control bit); lines 102-104 the CRC, its low byte at bit 83 and its high
  byte at bit 92, each LSB first.
* **Proxmark3** ``common/crc16.c`` (about lines 329-338): "FDX-B
  ISO11784/85) uses KERMIT/CCITT"; ``crc16_fdxb`` is init 0, refin false
  on bytes packed MSB first from the LSB-first stream, refout true, which
  is CRC-16/KERMIT on the data as sent.
* **RevEng CRC catalogue** (``crc-catalogue/16.htm``): CRC-16/KERMIT,
  width 16, poly 0x1021, init 0, refin and refout true, xorout 0, check
  0x2189, residue 0; its entry cites Atmel application note ATAN0086
  ("Using Atmel ATA5577 in Animal Identification Application according to
  ISO11784/85"), which was not read.
* **Flipper Zero** (``lib/lfrfid/protocols/protocol_fdx_b.c``, dev):
  the encoder, "one long pulse for 1" and "two short pulses for 0", the
  level toggling at the end of every pulse (so a transition at every bit
  boundary and one in the middle of a 0); control bits set to 1; the field
  offsets in the 64 data bits (national code 0-37, country 38-47, data
  block flag 48, animal flag 63; bits 49-62 are split there into RUDI,
  visual start digit, reserved, user information and replacement number,
  all passed through here as 14 "reserved" bits).
* **US 7,432,825 B2** (Google Patents text): FDX-B "is transmitted at
  134.2 kHz", "modified differential bi-phase (DBP) encoding", "a bit rate
  of 4194 bits/second", pulse widths 119.2 us and 238.5 us; the header
  00000000001; 64 identification bits with 8 control bits, 16 CRC bits with
  2, 24 trailer bits with 3: "The total structure is thus 128 bits".

So a bit is 32 field periods (Proxmark "rf/32"; 238.5 us x 134.2 kHz = 32.0,
this module's arithmetic), a half-bit 16. Not found in any source read, and
chosen here: which field edge the tag counts (here a half-bit is 16 rising
edges of RF, as ``em4100.py`` chose), the absolute line polarity (the code
is differential, so it carries none), and any lag from a field edge to the
modulator edge. No published example tag with its raw telegram was found
(Proxmark lines 111-113 list two raw byte strings with no CRC beside
them); the CRC is checked against the catalogue's check value instead.

Logic-level pins, as in ``firmware/fdxb_tag.loom``: ``RF`` is the field as
a square wave, ``MOD`` the load modulator; a reader's ``DEMOD`` is the
envelope, so a bench wire from MOD to DEMOD is the whole air interface.
"""

from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

from tools.protomodels.bench import Drive, Lines, Model, PinSpec, pad_of
from tools.protomodels.em4100 import EdgeLog, Wire  # noqa: F401  (shared bench models)

CLOCK = 45_450_000          # the signed-off chip clock
FIELD = 134_200             # the activation field (US 7,432,825)
BIT_PERIODS = 32            # field periods a bit (Proxmark rf/32)
HALF_PERIODS = 16
TELEGRAM_BITS = 128
HEADER = [0] * 10 + [1]
GROUPS = 13                 # 8 ID, 2 CRC, 3 extension bytes
POLY, CHECK = 0x1021, 0x2189    # CRC-16/KERMIT (RevEng)


# ------------------------------------------------------------------- CRC
def crc_kermit(bits: Sequence[int]) -> int:
    """CRC-16/KERMIT over ``bits`` in the order they are sent (reflected:
    each byte LSB first), init 0, xorout 0."""
    crc = 0
    for b in bits:
        fb = (crc ^ b) & 1
        crc >>= 1
        if fb:
            crc ^= 0x8408               # 0x1021 reflected
    return crc


def bytes_bits(data: bytes) -> List[int]:
    return [(byte >> i) & 1 for byte in data for i in range(8)]


def crc_kermit_bytes(data: bytes) -> int:
    return crc_kermit(bytes_bits(data))


# -------------------------------------------------------------- the code
@dataclass
class Code:
    """The 64-bit animal code and the 24 extension bits."""

    national: int                   # 38 bits
    country: int                    # 10 bits
    data_block: int = 0             # bit 48
    reserved: int = 0               # bits 49..62, 14 bits
    animal: int = 0                 # bit 63
    extension: int = 0              # 24 bits

    def data(self) -> int:
        """The 64 data bits as a number, bit 0 sent first."""
        if not (0 <= self.national < 1 << 38 and 0 <= self.country < 1 << 10
                and 0 <= self.reserved < 1 << 14 and 0 <= self.extension < 1 << 24):
            raise ValueError("a field is out of range")
        return (self.national | self.country << 38 | (self.data_block & 1) << 48
                | self.reserved << 49 | (self.animal & 1) << 63)

    @classmethod
    def from_data(cls, data: int, extension: int = 0) -> "Code":
        return cls(data & ((1 << 38) - 1), (data >> 38) & 0x3FF, (data >> 48) & 1,
                   (data >> 49) & 0x3FFF, (data >> 63) & 1, extension)

    def words(self) -> List[int]:
        """Six 16-bit words, LSB first: data[15:0] .. data[63:48], then
        extension[15:0], extension[23:16] (the tag's host words)."""
        d = self.data()
        return [(d >> s) & 0xFFFF for s in (0, 16, 32, 48)] + [
            self.extension & 0xFFFF, self.extension >> 16]


def payload_bits(code: Code) -> List[int]:
    """The 104 bits after the header, control bits left out: 64 data bits,
    the CRC (LSB first), the 24 extension bits, each LSB first."""
    data = [(code.data() >> i) & 1 for i in range(64)]
    crc = crc_kermit(data)
    return (data + [(crc >> i) & 1 for i in range(16)]
            + [(code.extension >> i) & 1 for i in range(24)])


def telegram(code: Code, flip: Optional[int] = None,
             control: Optional[int] = None) -> List[int]:
    """The 128 bits in the order sent. ``flip`` inverts payload bit
    ``flip`` (0..103) after the CRC was computed (a CRC error, or a wrong
    extension); ``control`` clears the control bit of group ``control``
    (0..12)."""
    pay = payload_bits(code)
    if flip is not None:
        pay[flip] ^= 1
    bits = list(HEADER)
    for g in range(GROUPS):
        bits += pay[8 * g:8 * g + 8] + [0 if g == control else 1]
    assert len(bits) == TELEGRAM_BITS
    return bits


@dataclass
class TelegramCheck:
    """What a reader finds in 128 bits that start with the header."""

    code: Optional[Code]            # the code if every check passed
    header_ok: bool
    bad_controls: List[int]         # groups whose control bit is 0
    crc_ok: bool
    crc: int                        # the CRC as received
    payload: List[int]

    @property
    def ok(self) -> bool:
        return self.code is not None


def check_telegram(bits: Sequence[int]) -> TelegramCheck:
    if len(bits) != TELEGRAM_BITS:
        raise ValueError("a telegram is 128 bits")
    header_ok = list(bits[:11]) == HEADER
    pay: List[int] = []
    bad = []
    for g in range(GROUPS):
        grp = bits[11 + 9 * g:11 + 9 * g + 9]
        pay += list(grp[:8])
        if grp[8] != 1:
            bad.append(g)
    crc = sum(b << i for i, b in enumerate(pay[64:80]))
    crc_ok = crc_kermit(pay[:80]) == 0          # residue 0 (RevEng)
    data = sum(b << i for i, b in enumerate(pay[:64]))
    ext = sum(b << i for i, b in enumerate(pay[80:]))
    good = header_ok and not bad and crc_ok
    return TelegramCheck(Code.from_data(data, ext) if good else None,
                         header_ok, bad, crc_ok, crc, pay)


def halves(bits: Sequence[int], level: int = 1) -> List[int]:
    """Line levels, two per bit, differential biphase: the level changes
    at every bit boundary and in the middle of a 0 (Flipper's encoder).
    ``level`` is the level before the first boundary."""
    out: List[int] = []
    for b in bits:
        level ^= 1
        out.append(level)
        if not b:
            level ^= 1
        out.append(level)
    return out


def bits_of_halves(h: Sequence[int], before: int) -> Tuple[List[int], List[int]]:
    """``(bits, violations)`` from half levels whose first is the first
    half of a bit; ``before`` the level before it. A violation is a bit
    boundary with no transition."""
    bits, viol = [], []
    prev = before
    for i in range(0, len(h) - 1, 2):
        if h[i] == prev:
            viol.append(i // 2)
        bits.append(1 if h[i] == h[i + 1] else 0)
        prev = h[i + 1]
    return bits, viol


def find_telegrams(bits: Sequence[int]) -> List[Tuple[int, TelegramCheck]]:
    """Every header (ten 0s then a 1) with 128 bits to read."""
    out = []
    for i in range(len(bits) - TELEGRAM_BITS + 1):
        if list(bits[i:i + 11]) == HEADER:
            out.append((i, check_telegram(bits[i:i + TELEGRAM_BITS])))
    return out


# ----------------------------------------------------------------- decode
@dataclass
class Decoded:
    """MOD read back on the field's own time base (:func:`decode`)."""

    lags: List[int] = field(default_factory=list)       # clocks, field rise to MOD edge
    offsets: List[int] = field(default_factory=list)    # field cycles off the half-bit grid
    halves: List[int] = field(default_factory=list)
    bits: List[int] = field(default_factory=list)
    violations: List[int] = field(default_factory=list)
    telegrams: List[Tuple[int, TelegramCheck]] = field(default_factory=list)


def decode(edges: Sequence[Tuple[int, int]], rises: Sequence[int],
           n: int = HALF_PERIODS) -> Decoded:
    """Read a tag's telegrams from its MOD ``edges`` (``(cycle, level)``)
    and the field's ``rises``, at ``n`` field periods per half-bit.

    Each edge is placed on the field: the last rise at or before it gives
    its lag in clocks and its field-cycle index; ``offsets`` is that
    index's distance from the half-bit grid the first edge starts. Halves
    are sampled at the rise in their middle. Leading edges up to the first
    fall are dropped (the line idles at 1, no load, until the tag's first
    half-bit, which is low); that fall is taken as a half-bit boundary;
    the bit phase is the one with fewer boundary violations."""
    out = Decoded()
    edges = list(edges)
    while edges and edges[0][1] != 0:       # the idle 1 (no load) before the first half
        edges.pop(0)
    if not edges:
        return out
    index = []
    for cycle, _ in edges:
        k = bisect_right(rises, cycle) - 1
        if k < 0:
            raise ValueError("a MOD edge at cycle %d before any field rise" % cycle)
        index.append(k)
        out.lags.append(cycle - rises[k])
    base = index[0]
    out.offsets = [(k - base + n // 2) % n - n // 2 for k in index]
    cycles = [c for c, _ in edges]

    def level_at(cycle: int) -> int:
        i = bisect_right(cycles, cycle) - 1
        return 1 - edges[0][1] if i < 0 else edges[i][1]

    j = 0
    while base + j * n + n // 2 < len(rises):
        out.halves.append(level_at(rises[base + j * n + n // 2]))
        j += 1
    best = None
    for phase in (0, 1):
        before = 1 - edges[0][1] if phase == 0 else out.halves[0]
        bits, viol = bits_of_halves(out.halves[phase:], before)
        if best is None or len(viol) < len(best[1]):
            best = (bits, viol)
    out.bits, out.violations = best
    out.telegrams = find_telegrams(out.bits)
    return out


# ------------------------------------------------------------ bench models
class ModelReader(Model):
    """A reader: a 50 % square field of ``period`` clocks (any float) on
    chip input ``rf``, low before ``start``; records the chip's MOD edges
    and the field's rises. :meth:`decoded` reads them back."""

    def __init__(self, rf: PinSpec, mod: PinSpec, period: float,
                 start: int = 0) -> None:
        self.rf_pad = pad_of(rf)
        self.mod = EdgeLog(mod)
        self.period = float(period)
        self.start = start
        self.rises: List[int] = []
        self._level = 0

    def field_level(self, cycle: int) -> int:
        if cycle < self.start:
            return 0
        return 1 if ((cycle - self.start) / self.period) % 1.0 < 0.5 else 0

    def drive(self, drive: Drive, cycle: int) -> None:
        level = self.field_level(cycle)
        if level and not self._level:
            self.rises.append(cycle)
        self._level = level
        drive.set(self.rf_pad, level)

    def observe(self, lines: Lines) -> None:
        self.mod.observe(lines)

    def decoded(self) -> Decoded:
        return decode(self.mod.edges, self.rises, HALF_PERIODS)


class TagModel(Model):
    """An FDX-B tag: counts the rising edges of the field on chip output
    ``rf`` and drives its modulator on chip input ``demod``.

    The line holds ``idle`` until the first 16th rise; from then on every 16
    rises it moves to the next half-bit of :func:`halves` of the telegram,
    telegram after telegram. ``flip`` and ``control`` corrupt the telegram
    as :func:`telegram` does; ``start_bit`` begins the first telegram part
    way through, to save simulated time; ``no_boundary`` is a bit whose
    boundary transition is left out, in every telegram while it is set.
    Records the field's edges and the cycle each telegram starts at."""

    def __init__(self, rf: PinSpec, demod: PinSpec, code: Code,
                 flip: Optional[int] = None, control: Optional[int] = None,
                 start_bit: int = 0, no_boundary: Optional[int] = None,
                 idle: int = 1) -> None:
        self.rf_pad, self.demod_pad = pad_of(rf), pad_of(demod)
        self.code, self.flip, self.control = code, flip, control
        self.no_boundary = no_boundary
        self.half = 2 * start_bit - 1               # -1: not started
        self.level = idle
        self.count = 0
        self.levels = self._levels()
        self.telegram_starts: List[int] = []
        self.field = EdgeLog(rf)

    def _levels(self, before: int = 1) -> List[int]:
        bits = telegram(self.code, self.flip, self.control)
        h = halves(bits, before)
        if self.no_boundary is not None:
            # the bit keeps the previous level through its boundary
            i = 2 * self.no_boundary
            h = h[:i] + [x ^ 1 for x in h[i:]]
        return h

    def drive(self, drive: Drive, cycle: int) -> None:
        drive.set(self.demod_pad, self.level)

    def observe(self, lines: Lines) -> None:
        before = self.field.level
        self.field.observe(lines)
        if before == 0 and self.field.level == 1:
            self.count += 1
            if self.count == HALF_PERIODS:
                self.count = 0
                self.half = (self.half + 1) % (2 * TELEGRAM_BITS)
                if self.half == 0:            # joins on the level it ends on
                    self.levels = self._levels(self.level)
                    self.telegram_starts.append(lines.cycle)
                self.level = self.levels[self.half]
