"""Apple II Disk II track format (DOS 3.3, 16 sectors, 6-and-2 GCR)
reference models, for firmware/disk2_write.loom and disk2_read.loom.

Written from the sources below, never from the firmware (METH-1). Read
2026-12-21:

* [BAD] Don Worth and Pieter Lechner, "Beneath Apple DOS" (Quality
  Software, 1981), chapter 3, "Diskette formatting", in the text
  transcription of the Apple-2-SW/beneath-apple-dos repository on
  git.applefritter.com (file ch03.txt; it carries no page numbers, so the
  sections and figures are named instead):
  - a bit is written "every four cycles" of the 6502, about 4 us; the
    self-sync byte is "a hexadecimal FF" that "is, in fact, a 10 bit byte",
    its two extra bits zeros, written with a 40-cycle loop (figure 3.9);
  - reading: "the hardware requires the first bit of a byte to be a 1", and
    the latch then takes the following seven bits (figure 3.5), so a byte is
    framed by its top bit, not by a clock;
  - 6-and-2 disk bytes: the high bit set, "one (and only one) pair of
    consecutive zero bits", "at least two adjacent bits set, excluding bit
    7"; 69 bytes from $96 to $FF meet that, $AA and $D5 are reserved, and
    64 are used (figure 3.23);
  - address field: prologue $D5 $AA $96, volume, track, sector and a
    checksum "computed by exclusive-ORing the first three", each written
    in 4-and-4 as two disk bytes, "one containing the odd bits, and the
    other containing the even bits" (figures 3.13, 3.15), epilogue $DE $AA
    $EB, the $EB "never verified";
  - data field: prologue $D5 $AA $AD, "342 bytes of encoded data", a
    checksum byte, the same epilogue; the data "exclusive-ORed in pairs"
    before translation (figures 3.20, 3.21);
  - gaps of self-sync bytes: gap 1 at least 40 after INIT, gap 2 five to
    ten, gap 3 14 to 24; "a minimum of five" in every gap.
* [D2W] Thomas Harte, dsk2woz (github.com/TomHarte/dsk2woz), dsk2woz.c,
  cited by function (line numbers were not checked): ``write_sync`` (an FF,
  then two bits left 0), ``write_4_and_4`` (``(value >> 1) | 0xAA``, then
  ``value | 0xAA``), ``encode_6_and_2`` (the 64-byte ``six_and_two_mapping``
  table, the 86 two-bit bytes built from bytes c, c + 86 and c + 172 with
  the two bits swapped by ``bit_reverse = {0, 2, 1, 3}``, bytes 84 and 85
  from two bytes only, then ``src[c] >> 2`` for the 256 six-bit values, the
  chain ``dest[i] ^= dest[i - 1]`` and ``dest[342] = dest[341]``), and
  ``serialise_track`` (16 syncs before the first sector, 7 after each
  address field, 16 after each data field; volume 254).

Not taken from a source read here, and so unchecked: how the Disk II
drive's own WRITE DATA and READ DATA lines carry a transition (the bench
models below use a level that changes at every 1 for the writer and a
short active-low pulse a transition for the reader, as the MFM programs
do), the drive's read pulse width, and the exact cell time (the 6502 cycle
is about 0.98 us, so a cell is nearer 3.91 us than 4; the tests use 4 us,
182 clocks at 45.45 MHz, as the brief asked).
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

from .bench import Lines, Model, PinSpec, pad_of
from .mfm import FluxSource  # noqa: F401  (the same pulse player serves here)

CELL_S = 4e-6                                  # [BAD] a bit every four cycles
PROLOGUE_ADDR = (0xD5, 0xAA, 0x96)             # [BAD] figure 3.13
PROLOGUE_DATA = (0xD5, 0xAA, 0xAD)             # [BAD] data field
EPILOGUE = (0xDE, 0xAA, 0xEB)                  # [BAD] both fields
GAP1, GAP2, GAP3 = 16, 7, 16                   # [D2W] serialise_track
VOLUME = 254                                   # [D2W] serialise_track

#: [D2W] encode_6_and_2, six_and_two_mapping: 6-bit value -> disk byte.
TRANSLATE = (
    0x96, 0x97, 0x9A, 0x9B, 0x9D, 0x9E, 0x9F, 0xA6,
    0xA7, 0xAB, 0xAC, 0xAD, 0xAE, 0xAF, 0xB2, 0xB3,
    0xB4, 0xB5, 0xB6, 0xB7, 0xB9, 0xBA, 0xBB, 0xBC,
    0xBD, 0xBE, 0xBF, 0xCB, 0xCD, 0xCE, 0xCF, 0xD3,
    0xD6, 0xD7, 0xD9, 0xDA, 0xDB, 0xDC, 0xDD, 0xDE,
    0xDF, 0xE5, 0xE6, 0xE7, 0xE9, 0xEA, 0xEB, 0xEC,
    0xED, 0xEE, 0xEF, 0xF2, 0xF3, 0xF4, 0xF5, 0xF6,
    0xF7, 0xF9, 0xFA, 0xFB, 0xFC, 0xFD, 0xFE, 0xFF,
)
INVERSE: Dict[int, int] = {b: v for v, b in enumerate(TRANSLATE)}


def valid_by_rule(byte: int) -> bool:
    """[BAD]'s 6-and-2 rule: top bit set, at most one pair of consecutive
    zero bits, at least two adjacent ones among bits 6..0."""
    if not byte & 0x80:
        return False
    bits = [(byte >> i) & 1 for i in range(7, -1, -1)]
    zero_pairs = sum(1 for a, b in zip(bits, bits[1:]) if a == 0 and b == 0)
    ones = any(a and b for a, b in zip(bits[1:], bits[2:]))
    return zero_pairs <= 1 and ones


def four_and_four(value: int) -> List[int]:
    """[D2W] write_4_and_4: the odd bits, then the even bits, each OR 0xAA."""
    return [(value >> 1) | 0xAA, value | 0xAA]


def from_four_and_four(odd: int, even: int) -> int:
    return ((odd << 1) | 1) & even & 0xFF


def address_field(volume: int, track: int, sector: int) -> List[int]:
    """D5 AA 96, volume, track, sector, checksum in 4-and-4, DE AA EB."""
    out = list(PROLOGUE_ADDR)
    for v in (volume, track, sector, volume ^ track ^ sector):
        out += four_and_four(v)
    return out + list(EPILOGUE)


def six_bit_values(data: Sequence[int]) -> List[int]:
    """[D2W] encode_6_and_2 before the chain: 86 two-bit groups, then 256
    six-bit values."""
    assert len(data) == 256
    rev = (0, 2, 1, 3)
    out = []
    for c in range(86):
        v = rev[data[c] & 3] | (rev[data[c + 86] & 3] << 2)
        if c + 172 < 256:
            v |= rev[data[c + 172] & 3] << 4
        out.append(v)
    return out + [b >> 2 for b in data]


def encode_6_and_2(data: Sequence[int]) -> List[int]:
    """The 343 disk bytes of a data field's body: each value XOR the one
    before it, then the last value as the checksum, translated."""
    vals = six_bit_values(data)
    chained = [vals[0]] + [vals[i] ^ vals[i - 1] for i in range(1, 342)]
    return [TRANSLATE[v] for v in chained + [vals[341]]]


def data_field(data: Sequence[int]) -> List[int]:
    return list(PROLOGUE_DATA) + encode_6_and_2(data) + list(EPILOGUE)


def decode_6_and_2(body: Sequence[int]) -> Tuple[List[int], int]:
    """The 256 bytes from a data field's 343 disk bytes, and a status: bit
    0 the checksum does not match, bit 1 a byte that is not in the table
    (it decodes as 0)."""
    assert len(body) == 343
    status = 0
    vals, prev = [], 0
    for b in body[:342]:
        if b not in INVERSE:
            status |= 2
        prev ^= INVERSE.get(b, 0)
        vals.append(prev)
    if INVERSE.get(body[342], -1) != prev:
        status |= 1
    rev = (0, 2, 1, 3)
    data = []
    for k in range(256):
        two = (vals[k % 86] >> (2 * (k // 86))) & 3
        data.append(((vals[86 + k] << 2) | rev[two]) & 0xFF)
    return data, status


# ------------------------------------------------------------- bit streams
def sector_stream(volume: int, track: int, sector: int, data: Sequence[int],
                  gap1: int = GAP1, gap2: int = GAP2,
                  gap3: int = GAP3) -> List[Tuple[int, int]]:
    """One sector as (byte, bits) pairs: a self-sync is (0xFF, 10)."""
    sync = [(0xFF, 10)]
    out = sync * gap1
    out += [(b, 8) for b in address_field(volume, track, sector)]
    out += sync * gap2
    out += [(b, 8) for b in data_field(data)]
    return out + sync * gap3


def stream_cells(stream: Sequence[Tuple[int, int]]) -> List[int]:
    """Cells MSB first; a self-sync's two extra bits are zeros ([BAD])."""
    cells = []
    for byte, n in stream:
        cells += [(byte >> i) & 1 for i in range(7, -1, -1)] + [0] * (n - 8)
    return cells


def frame(cells: Sequence[int]) -> List[int]:
    """[BAD]'s read rule: zeros into an empty latch are lost; the first 1
    starts a byte, which is whole when that 1 reaches the top bit."""
    out, reg = [], 0
    for c in cells:
        reg = (reg << 1) | c
        if reg & 0x80:
            out.append(reg)
            reg = 0
    return out


def find_sector(nibbles: Sequence[int], track: int, sector: int) -> Optional[dict]:
    """What RWTS would find: the first address field whose checksum holds
    and whose track and sector match, then the next data field."""
    n = list(nibbles)
    i = 0
    while i + 3 <= len(n):
        if tuple(n[i:i + 3]) != PROLOGUE_ADDR:
            i += 1
            continue
        f = [from_four_and_four(n[i + 3 + 2 * j], n[i + 4 + 2 * j]) for j in range(4)]
        i += 11
        if f[0] ^ f[1] ^ f[2] ^ f[3] or (f[1], f[2]) != (track, sector):
            continue
        j = i
        while j + 3 <= len(n) and tuple(n[j:j + 3]) not in (PROLOGUE_DATA, PROLOGUE_ADDR):
            j += 1
        if tuple(n[j:j + 3]) != PROLOGUE_DATA or j + 3 + 345 > len(n):
            return None
        body = n[j + 3:j + 346]
        data, status = decode_6_and_2(body)
        if tuple(n[j + 346:j + 348]) != EPILOGUE[:2]:
            status |= 4
        return {"volume": f[0], "data": data, "status": status}
    return None


# ------------------------------------------------------------ bench models
class Disk2Drive(Model):
    """The drive end of the writer: WRITE DATA, a level that changes at the
    start of every 1 cell (unchecked convention, module docstring), and
    WRITE REQUEST, active low. Records every change of WRITE DATA while
    WRITE REQUEST is low, in clocks."""

    def __init__(self, wd: PinSpec, wreq: PinSpec) -> None:
        self.wd, self.wreq = pad_of(wd), pad_of(wreq)
        self.level: Optional[int] = None
        self.edges: List[int] = []
        self.req_edges: List[Tuple[int, int]] = []
        self.outside = 0
        self._req = 1
        self._armed = False

    def observe(self, lines: Lines) -> None:
        req = lines.get(self.wreq)
        if not self._armed:
            # until the program has driven WRITE REQUEST high nothing counts
            self._armed = req == 1
            self.level = lines.get(self.wd)
            return
        if req != self._req:
            self.req_edges.append((lines.cycle, req))
            self._req = req
        level = lines.get(self.wd)
        if level != self.level:
            if req == 0:
                self.edges.append(lines.cycle)
            else:
                self.outside += 1
            self.level = level

    def intervals(self) -> List[int]:
        return [b - a for a, b in zip(self.edges, self.edges[1:])]

    def cells(self, clock_hz: float) -> List[int]:
        """The cells from the first transition to the last."""
        cell = CELL_S * clock_hz
        out = [1]
        for d in self.intervals():
            out += [0] * (int(round(d / cell)) - 1) + [1]
        return out
