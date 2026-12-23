"""Vertical interval time code (VITC) on composite NTSC: the 90-bit code
word a time should make, its CRC, and a reader that takes the word back off
two Loom pins and checks its timing against the recommendation.

Written from the documents below, not from the firmware, for
``firmware/vitc_enc.loom`` (D-035). SMPTE ST 12-1 (12M), the standard that
defines VITC, is sold and was not read; nothing here cites it.

Sources (read on 2026-12-23):

* Recommendation ITU-R BR.780-2 (04/2005), "Time and control code
  standards ...", which restates the time code for 525, 625 and 1125 line
  systems (read as the PDF R-REC-BR.780-2-200504-I, 24 pages):

  - 6.15: 90 bits, numbered 0 to 89, nine groups of 10; each group a sync
    pair, a 1 then a 0, and 8 data bits; the first eight groups hold the 64
    time and control bits, the ninth the CRC; bit 0 is always 1, so the word
    starts with a rising edge (note 1);
  - 6.16.1, 6.16.3, Tables 6 and 7: the time and binary group bits, the
    lowest numbered bit of each group the least significant;
  - Table 8, 30-frame column: drop frame 14, colour frame 15, field flag 35,
    BGF0 55, BGF1 74, BGF2 75;
  - 6.16.4.1 (525/59.94): the field flag is 0 in field 1 and 1 in field 2;
  - 6.16.5: sync bits 0, 10, .. 80 are 1, bits 1, 11, .. 81 are 0;
  - 6.16.6, Table 9: CRC G(X) = X^8 + 1, initial value all zeros, over bits
    0 to 81, the remainder in bits 82 to 89; bits 0 to 89 then divide by
    G(X) with a zero remainder;
  - 6.17: NRZ, time compressed into the non-blanked part of a line;
  - 6.18: bit period Te = 1/(115 Fh) +-2 %; 6.18.1 Table 10 (525/59.94):
    a logical one 70 to 90 IRE, a zero 0 to 10 IRE; 6.18.2 rise and fall
    200 +-50 ns;
  - 6.19.1 (525/59.94): the leading edge of bit 0 no earlier than 10.0 us
    after the leading edge of H sync, the trailing edge of bit 89 no later
    than 2.1 us before the next one (Figure 4a draws 2 us MIN; the text's
    2.1 us is used); Figure 4a: the word 49.739 us nominal (90 Te);
  - 6.20.1 (525/59.94): line 14 (277), and optionally 16 (279).

* Indian Standard IS 12429 (Part 2): 1988, the 625-line VITC (from IEC
  461), read for its worked CRC: Appendix A divides by X^8 + 1 the same way,
  and 4.4 says the whole word then leaves a zero remainder. Its 625-line
  figures (116 Fh, 11.2 us, line numbers) are not used here.

* FFmpeg libavfilter/vf_readvitc.c (git master, read 2026-12-23), an open
  VITC reader: ``get_vitc_crc`` (lines 64 to 80) computes the CRC byte from
  the eight data bytes; ``read_vitc_line`` (lines 86 to 136) finds each
  group by its white-then-black sync pair and reads the 8 data bits lsb
  first; ``make_vitc_tc_string`` (lines 145 to 155) takes the time fields
  from the bytes as LTC's layout does. The test checks :func:`crc_byte`
  against a transcription of ``get_vitc_crc``.

The 64 time and control bits are LTC's bits 0 to 63 (``ltc.py``) in the
same order, LTC bit n going to VITC bit 10 (n // 8) + 2 + n % 8, with the
field flag (VITC 35) where LTC has its polarity bit (27); Table 8 and the
LTC table give the same places for the other flags. So the host or the
firmware can keep a time in LTC's four 16-bit words.

Levels: composite_ntsc's two pins and resistor DAC (``composite.py``)
make sync tip, blanking (0 IRE) and white (100 IRE). A VITC 0 is blanking
(inside Table 10's 0 to 10 IRE); a VITC 1 is white, 100 IRE, above Table
10's 70 to 90 IRE. That is a limit of the board, stated in the firmware
header; a slicer half way between the two levels reads the bits.

Timing checks, and the tolerances that are this model's choice: every edge
of the word within :data:`EDGE_TOL_S` (50 ns, a quarter of the 200 ns rise
time) of a uniform grid whose period is measured from the word itself; the
measured period within +-2 % of 1/(115 Fh); the window of 6.19.1.
"""

from __future__ import annotations

import bisect
import dataclasses
from typing import Dict, List, Optional, Sequence, Tuple

from .bench import PinSpec
from .composite import CLOCK, DEFAULT_PINS, LINE_S, CompositeMonitor, line_of
from .ltc import R30, Time, frame_bits, words

BITS = 90                           # 6.15
GROUPS = 9                          # 6.15
TE_S = LINE_S / 115                 # 6.18: 0.55266 us
TE_TOL = 0.02                       # 6.18: +-2 %
WORD_S = BITS * TE_S                # Figure 4a: 49.739 us
START_MIN_S = 10.0e-6               # 6.19.1: bit 0 no earlier than this
END_MARGIN_S = 2.1e-6               # 6.19.1: bit 89 ends this before the next H
LINES = (14, 277)                   # 6.20.1: line 14 (277)
FIELD_FLAG = 35                     # Table 8, 30-frame column
DROP_FLAG, COLOUR_FLAG = 14, 15     # Table 8
EDGE_TOL_S = 50e-9                  # the model's choice (docstring)
CRC_POLY = 0x101                    # 6.16.6: X^8 + 1


def vitc_index(ltc_bit: int) -> int:
    """The VITC bit that carries LTC bit ``ltc_bit`` (0..63)."""
    return 10 * (ltc_bit // 8) + 2 + ltc_bit % 8


def crc_remainder(bits: Sequence[int]) -> List[int]:
    """6.16.6: divide the polynomial of ``bits`` (bit 0 the highest power),
    times X^8, by G(X) = X^8 + 1 from an all-zero start; the 8 remainder
    coefficients, highest power first, which go out in bits 82 .. 89."""
    reg = 0
    for b in list(bits) + [0] * 8:
        reg = (reg << 1) | (b & 1)
        if reg & 0x100:
            reg ^= CRC_POLY
    return [(reg >> (7 - j)) & 1 for j in range(8)]


def crc_ok(word: Sequence[int]) -> bool:
    """6.16.6: the received bits 0 .. 89 divide by G(X) with no remainder."""
    reg = 0
    for b in word:
        reg = (reg << 1) | (b & 1)
        if reg & 0x100:
            reg ^= CRC_POLY
    return len(word) == BITS and reg == 0


def code_word(data: Sequence[int], field_flag: int) -> List[int]:
    """The 90 bits of a code word, bit 0 first, for the 64 time and control
    bits ``data`` (in LTC's order, LTC bit 27 ignored) and the field flag
    (0 field 1, 1 field 2: 6.16.4.1)."""
    assert len(data) >= 64
    word = [0] * BITS
    for g in range(GROUPS):
        word[10 * g], word[10 * g + 1] = 1, 0               # 6.16.5
    for n in range(64):
        word[vitc_index(n)] = data[n] & 1
    word[FIELD_FLAG] = field_flag & 1
    word[82:] = crc_remainder(word[:82])
    return word


def data_bytes(word: Sequence[int]) -> List[int]:
    """The nine 8-bit groups (eight data, then the CRC), lsb the lowest
    numbered bit, as vf_readvitc.c's ``line_data`` holds them."""
    return [sum(word[10 * g + 2 + k] << k for k in range(8)) for g in range(GROUPS)]


def crc_byte(data8: Sequence[int]) -> int:
    """The CRC group as a byte (bit 82 in bit 0) of the word whose eight
    data bytes are ``data8``: :func:`code_word`'s CRC in closed form. A sync
    1 sits on every bit 10 g; the bits of a group g byte move 2 g places."""
    word = [0] * 82
    for g in range(8):
        word[10 * g] = 1
        for k in range(8):
            word[10 * g + 2 + k] = (data8[g] >> k) & 1
    word[80] = 1
    return sum(b << j for j, b in enumerate(crc_remainder(word)))


def time_words(t: Time, user: int = 0, drop: bool = False) -> List[int]:
    """The four LTC words (``ltc.words``) of time ``t`` at 30 frames, user
    groups ``user``, the polarity bit left 0 (VITC has a field flag there)."""
    bits = frame_bits(t, R30, user, fix_polarity=False)
    bits[DROP_FLAG - 4] = int(drop)             # LTC bit 10 is VITC bit 14
    return words(bits)


def word_of(ws: Sequence[int], field_flag: int) -> List[int]:
    """The code word for the four LTC words ``ws``."""
    data = [(ws[n // 16] >> (n % 16)) & 1 for n in range(64)]
    return code_word(data, field_flag)


def ideal_edges(word: Sequence[int], te: float = TE_S) -> List[Tuple[float, int]]:
    """``[(seconds after bit 0's leading edge, new level)]`` for a word sent
    as NRZ (6.17) with bit period ``te``, ending at blanking."""
    out, level = [], 0
    for i, b in enumerate(list(word) + [0]):
        if b != level:
            out.append((i * te, b))
            level = b
    return out


@dataclasses.dataclass
class Vitc:
    """One code word read off a line: where, the 90 bits, and what was
    measured (seconds)."""

    field: int                      # index into the monitor's fields
    line: int
    word: List[int]
    te_s: float                     # bit period, measured
    start_s: float                  # H ref to bit 0's leading edge
    end_margin_s: float             # bit 89's trailing edge to the next H ref
    worst_s: float                  # largest edge error from the uniform grid

    @property
    def data(self) -> List[int]:
        """The 64 time and control bits in LTC's order."""
        return [self.word[vitc_index(n)] for n in range(64)]

    @property
    def ltc_words(self) -> List[int]:
        return words(self.data)

    @property
    def field_flag(self) -> int:
        return self.word[FIELD_FLAG]

    @property
    def crc_ok(self) -> bool:
        return crc_ok(self.word)

    @property
    def time(self) -> Time:
        from .ltc import decode_frame
        return decode_frame(self.data).time


class VitcMonitor(CompositeMonitor):
    """``CompositeMonitor`` (SMPTE 170M) that also reads VITC. White on the
    VITC lines (14 and 277, 6.20.1) is the code word, not a fault, so the
    parent's "white in the vertical blanking" finding is dropped for those
    lines only; every other check of the parent stands. :meth:`read` takes
    the word off a line the way an NRZ reader must (6.17): it finds each
    group's sync fall, the one edge every group has, and samples the 8 data
    bits from it at the nominal period."""

    def __init__(self, pins: Optional[Dict[str, PinSpec]] = None,
                 clock: float = CLOCK, lines: Sequence[int] = LINES) -> None:
        super().__init__(pins, clock)
        self.vitc_lines = tuple(lines)

    def _line_at(self, cycle: int) -> Optional[int]:
        hs = [p for p in self.pulses[-4:] if p.kind == "H" and p.fall <= cycle]
        if not hs or hs[-1].field is None:
            return None
        f = self.fields[hs[-1].field]
        return line_of(f.parity, hs[-1].half) if f.parity is not None else None

    def _check_white(self, s: int, e: int, nxt: int) -> None:
        before = len(self.violations)
        super()._check_white(s, e, nxt)
        if self._line_at(s) in self.vitc_lines:
            self.violations[before:] = [v for v in self.violations[before:]
                                        if "vertical blanking" not in v]

    def _edges(self, a: int, b: int) -> List[Tuple[int, int]]:
        i, j = bisect.bisect_left(self.white_s, a), bisect.bisect_left(self.white_s, b)
        out = []
        for k in range(i, j):
            out += [(self.white_s[k], 1), (self.white_e[k], 0)]
        return out

    def read(self, field: int, line: Optional[int] = None) -> Vitc:
        """Read the code word on ``line`` (default: this field's VITC line)
        of field index ``field``. Raises AssertionError with the reason when
        the line does not hold a well-formed word on time."""
        f = self.fields[field]
        if line is None:
            line = self.vitc_lines[0] if f.parity == 1 else self.vitc_lines[1]
        refs = self.line_refs(field)
        assert line in refs and line + 1 in refs, (
            "line %d of field %d not seen whole" % (line, field))
        href, nxt = refs[line], refs[line + 1]
        edges = self._edges(href, nxt)
        assert edges, "line %d of field %d: no code word" % (line, field)
        t0 = edges[0][0]
        te = TE_S * self.clock
        falls = [c for c, v in edges if v == 0]
        sync_falls, word = [], []
        expect = t0 + te
        for g in range(GROUPS):
            near = min(falls, key=lambda c: abs(c - expect))
            assert abs(near - expect) <= te / 2, (
                "line %d: no sync fall of group %d near %.3f us"
                % (line, g, (expect - href) / self.clock * 1e6))
            sync_falls.append(near)
            assert self.is_white(near - te / 2) and not self.is_white(near + te / 2), (
                "line %d: group %d does not start with the 1 0 sync pair" % (line, g))
            word += [1, 0] + [int(self.is_white(near + (k + 1.5) * te)) for k in range(8)]
            expect = near + 10 * te
        te_meas = (sync_falls[-1] - sync_falls[0]) / (10 * (GROUPS - 1))
        assert abs(te_meas / te - 1) <= TE_TOL, (
            "bit period %.4f us, 6.18: %.4f us +-2 %%" % (te_meas / self.clock * 1e6, TE_S * 1e6))
        want = ideal_edges(word, te_meas)
        got = [((c - t0), v) for c, v in edges]
        assert len(got) == len(want), (
            "line %d: %d edges, the word has %d" % (line, len(got), len(want)))
        worst = 0.0
        for (cg, vg), (sw, vw) in zip(got, want):
            err = abs(cg - sw) / self.clock
            assert vg == vw and err <= EDGE_TOL_S + 1e-12, (
                "line %d: edge to %d %.1f ns off the uniform grid (+-%.0f ns)"
                % (line, vg, err * 1e9, EDGE_TOL_S * 1e9))
            worst = max(worst, err)
        start = (t0 - href) / self.clock
        margin = (nxt - (t0 + BITS * te_meas)) / self.clock
        return Vitc(field, line, word, te_meas / self.clock, start, margin, worst)

    def words_read(self) -> List[Vitc]:
        """Every field whose VITC line has run whole, read in order."""
        out = []
        for n, f in enumerate(self.fields):
            if f.parity is None:
                continue
            line = self.vitc_lines[0] if f.parity == 1 else self.vitc_lines[1]
            if line + 1 in self.line_refs(n):
                out.append(self.read(n))
        return out


def window_ok(v: Vitc) -> bool:
    """6.19.1: bit 0 no earlier than 10.0 us after H, bit 89 over 2.1 us or
    more before the next H."""
    return v.start_s >= START_MIN_S - 1e-12 and v.end_margin_s >= END_MARGIN_S - 1e-12
