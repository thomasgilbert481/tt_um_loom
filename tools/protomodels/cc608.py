"""Line 21 closed-caption data (the EIA/CEA-608 waveform) on composite NTSC:
the waveform a byte pair should make, and a decoder that reads it back from
two Loom pins and checks every edge against the FCC's figure.

Written from the documents below, not from the firmware, for
``firmware/cc608_enc.loom`` (D-035). CEA-608 itself is sold and was not
read; nothing here cites it.

Sources (all read on 2026-12-23):

* 47 CFR 15.119, the closed-caption decoder rule the brief named, is
  [Reserved] since 2016-12-15 (eCFR versioner API, part 15, section 15.119).
  Its text moved to 47 CFR 79.101, itself [Reserved] since 2025-10-03; the
  text read is the eCFR point-in-time version of 2025-01-01:

  - 79.101(b): captions are sent "on line 21 of field 1 of the vertical
    blanking interval ... in accordance with 73.682(a)(22)";
  - 79.101(i)(1): a non-printing first byte in the range 00h to 0Fh is
    ignored on its own (so 0x00, which is 0x80 with odd parity, is the
    filler sent when there is nothing to say);
  - 79.101(j): invalid data is "any data that fails to pass a check for
    odd parity".

* 47 CFR 73.682(a)(22)(i) (eCFR point-in-time 2023-03-30; the analogue
  paragraphs are reserved now): the line 21 data signal "shall conform to
  the format described in figure 17 of 73.699".

* 47 CFR 73.699 Figure 17, "Line 21 field data signal format", read as an
  image from the 2015 CFR (govinfo, CFR-2015-title47-vol4-sec73-699.pdf,
  page 18). Times from the H reference (the 50 % point of the falling edge
  of H sync, as in SMPTE 170M Table 2):

  ======================================  ==========================  ======
  Figure 17                               value                       here
  ======================================  ==========================  ======
  run-in start                            10.074 us (0.16 H)          checked
  run-in                                  7 cycles of 0.503 MHz       checked
  run-in, first rise to last peak         12.910 us (0.20 H)          derived
  the two start-bit 0 cells               3.972 us (0.06 H)           checked
  third start bit (a 1)                   27.452 us (0.43 H)          checked
  start bit and 16 data bits              33.764 us (0.53 H)          checked
  run-in start to data end                51.268 us (0.8 H)           see below
  H reference to data end                 61.342 us (0.965 H)         see below
  note 1: data levels                     "1" = 50 IRE, "0" = 0       see below
  note 2: data pulse rise time            2T bar rise time            not modelled
  note 3: data time base                  32 fH (0.50349650 MHz)      checked
  note 4: data bit interval               H/32 (1.986 us)             checked
  note 5: negative-going zero crossings of the clock are coherent with
          the data transitions                                        checked
  note 6: data and clock run-in coherent with H                       checked
  ======================================  ==========================  ======

  The run-in is drawn from 0 to 50 IRE about a dashed slice line at 25 IRE,
  starting from blanking at 10.074 us. A sine 25 - 25 cos(2 pi (t - t0)/T)
  from t0 = 10.074 us crosses the slice line downwards at t0 + (k + 3/4) T
  and upwards at t0 + (k + 1/4) T. Note 5 puts the data transitions on the
  downward crossings: the start bit's 1 begins at t0 + 8.75 T = 27.452 us
  exactly, which is the figure's own number, and the two 0 start bits are
  the 2 T before it (3.972 us). The figure says "horizontal dimensions not
  to scale", and one of its numbers does not fit the others: 27.452 + 17 T
  is 61.216 us, while it prints 61.342 us (and 51.268 = 61.342 - 10.074).
  The model keeps the grid that notes 4 to 6 and the 10.074 and 27.452
  marks agree on, and reads the data end as 61.216 us (:data:`DATA_END_S`).

* Bit order: Linux kernel, Documentation/userspace-api/media/v4l/
  dev-sliced-vbi, section 4.7.3.2, V4L2_SLICED_CAPTION_525 (line 21 field 1,
  and 284): "Two bytes in transmission order, including parity bit, lsb
  first transmitted." So a byte goes b0 .. b6 and then its parity bit b7.

Two pins and the resistor DAC of ``composite_ntsc`` (see ``composite.py``)
make three levels: sync tip, blanking (0 IRE) and white (100 IRE). There is
no 50 IRE level and no sine: the waveform here is the square rendition of
Figure 17, high (white) where the figure's signal is above its 25 IRE slice
line, so a data 1 and a run-in crest are 100 IRE. A slicer set from the
run-in (half way between its two levels) cuts at 50 IRE and reads the same
bits; a slicer fixed at 25 IRE does too. That the levels are twice the
figure's is a limit of the board, not hidden: the firmware header and the
firmware README say what a third resistor would need.

Tolerance: Figure 17 prints none. The decoder holds every edge to within
:data:`EDGE_TOL_S` of the ideal grid, 0.10 us, a twentieth of a bit cell;
that number is this model's choice (``composite.py`` holds the equalising
pulse and the serration, which 170M also prints with no tolerance, to the
same 0.10 us).
"""

from __future__ import annotations

import bisect
import dataclasses
from typing import Dict, List, Optional, Tuple

from .bench import Lines, Model, PinSpec, pad_of
from .composite import CLOCK, DEFAULT_PINS, LINE_S

BIT_S = LINE_S / 32                 # note 4: H/32, 1.98609 us
FREQ_HZ = 1 / BIT_S                 # note 3: 32 fH, 503.4965 kHz
RUNIN_START_S = 10.074e-6           # Figure 17, 0.16 H
RUNIN_CYCLES = 7                    # Figure 17
START_BIT_S = 27.452e-6             # Figure 17, 0.43 H: the start bit's 1
START_CELLS = 2                     # the two 0 start bits (3.972 us = 2 T)
DATA_BITS = 16                      # two 7-bit characters with parity each
DATA_END_S = START_BIT_S + (1 + DATA_BITS) * BIT_S      # 61.216 us
DATA_END_PRINTED_S = 61.342e-6      # Figure 17 as printed (see the docstring)
EDGE_TOL_S = 0.10e-6                # the model's choice (docstring)
LINE = 21                           # 79.101(b): line 21 of field 1
NULL = 0x80                         # 0x00 with odd parity (79.101(i)(1))


def odd_parity(char: int) -> int:
    """A 7-bit character with its parity bit in b7, so that the byte has an
    odd number of 1s (79.101(j))."""
    char &= 0x7F
    return char | (0x80 if bin(char).count("1") % 2 == 0 else 0)


def parity_ok(byte: int) -> bool:
    """79.101(j): a byte passes when its eight bits hold an odd count of 1s."""
    return bin(byte & 0xFF).count("1") % 2 == 1


def bits_of(b1: int, b2: int) -> List[int]:
    """The 16 data bits of a pair in line order: b1's b0 .. b7, then b2's
    (V4L2 4.7.3.2: lsb first, the parity bit last)."""
    return [(b1 >> i) & 1 for i in range(8)] + [(b2 >> i) & 1 for i in range(8)]


def ideal_edges(b1: int, b2: int) -> List[Tuple[float, int]]:
    """The square rendition of Figure 17 for the bytes ``b1``, ``b2`` (parity
    bits included, as sent): ``[(seconds after the H reference, new level)]``,
    level 1 meaning above the 25 IRE slice line. The run-in is high from
    t0 + (k + 1/4) T to t0 + (k + 3/4) T, k = 0 .. 6; the start bit's 1 and
    the data cells follow on the grid that starts at 27.452 us (docstring)."""
    t0, t = RUNIN_START_S, BIT_S
    out: List[Tuple[float, int]] = []
    for k in range(RUNIN_CYCLES):
        out += [(t0 + (k + 0.25) * t, 1), (t0 + (k + 0.75) * t, 0)]
    level = 0
    cells = [1] + bits_of(b1, b2) + [0]         # start bit, data, back to blank
    for i, bit in enumerate(cells):
        if bit != level:
            out.append((START_BIT_S + i * t, bit))
            level = bit
    return out


@dataclasses.dataclass
class Caption:
    """One decoded line 21: its field, H reference (clock), the two bytes as
    received (parity bits included), whether each passed parity, and the
    largest edge error from the ideal grid in seconds."""

    field: int
    href: int
    b1: int
    b2: int
    ok1: bool
    ok2: bool
    worst_s: float

    @property
    def chars(self) -> Tuple[int, int]:
        return self.b1 & 0x7F, self.b2 & 0x7F

    @property
    def is_null(self) -> bool:
        return self.b1 == NULL and self.b2 == NULL


class Cc608Decoder(Model):
    """A line 21 decoder on the composite pins. It records every edge of the
    picture level (SYNC high, VIDEO high: the only level above the slice
    line) and, for a field the composite monitor has placed, reads its line
    21: the seven run-in cycles, the two 0 start bits and the 1, then the 16
    data cells sampled at their centres, every edge checked against
    :func:`ideal_edges` of the bytes read to within :data:`EDGE_TOL_S`.

    ``monitor`` is the :class:`tools.protomodels.composite.CompositeMonitor`
    on the same pins; it supplies the H references and field parity."""

    def __init__(self, monitor, pins: Optional[Dict[str, PinSpec]] = None,
                 clock: float = CLOCK) -> None:
        pins = dict(DEFAULT_PINS if pins is None else pins)
        self.sync_pad = pad_of(pins["SYNC"])
        self.video_pad = pad_of(pins["VIDEO"])
        self.monitor = monitor
        self.clock = clock
        self.edges: List[int] = []              # clocks of every level change
        self.levels: List[int] = []             # the level from that clock on
        self._last = 0

    def observe(self, lines: Lines) -> None:
        hi = int(bool(lines.get(self.sync_pad)) and bool(lines.get(self.video_pad)))
        if hi != self._last:
            self.edges.append(lines.cycle)
            self.levels.append(hi)
            self._last = hi

    def level_at(self, cycle: float) -> int:
        i = bisect.bisect_right(self.edges, cycle) - 1
        return self.levels[i] if i >= 0 else 0

    def decode(self, field: int) -> Caption:
        """Read line 21 of ``field`` (an index into the monitor's fields,
        which must be a field 1). Raises AssertionError with the reason when
        the line is not a well-formed caption line."""
        f = self.monitor.fields[field]
        assert f.parity == 1, "field %d is field %s: captions ride on field 1" % (field, f.parity)
        refs = self.monitor.line_refs(field)
        assert LINE in refs and LINE + 1 in refs, "line 21 of field %d not seen whole" % field
        href, nxt = refs[LINE], refs[LINE + 1]
        sec = lambda c: (c - href) / self.clock           # noqa: E731
        i0 = bisect.bisect_left(self.edges, href)
        i1 = bisect.bisect_left(self.edges, nxt)
        got = [(sec(self.edges[i]), self.levels[i]) for i in range(i0, i1)]
        bits = [self.level_at(href + (START_BIT_S + (i + 1.5) * BIT_S) * self.clock)
                for i in range(DATA_BITS)]
        b1 = sum(b << i for i, b in enumerate(bits[:8]))
        b2 = sum(b << i for i, b in enumerate(bits[8:]))
        want = ideal_edges(b1, b2)
        assert len(got) == len(want), "line 21: %d edges, Figure 17 wants %d: %s" % (
            len(got), len(want), [(round(t * 1e6, 3), v) for t, v in got])
        worst = 0.0
        for (tg, vg), (tw, vw) in zip(got, want):
            assert vg == vw, "line 21: edge to %d at %.3f us, want %d at %.3f us" % (
                vg, tg * 1e6, vw, tw * 1e6)
            worst = max(worst, abs(tg - tw))
            assert abs(tg - tw) <= EDGE_TOL_S + 1e-12, (
                "line 21: edge at %.3f us, Figure 17's grid %.3f us (+-%.2f us)"
                % (tg * 1e6, tw * 1e6, EDGE_TOL_S * 1e6))
        return Caption(field, href, b1, b2, parity_ok(b1), parity_ok(b2), worst)

    def captions(self) -> List[Caption]:
        """Every field 1 whose line 21 has run, decoded in order."""
        out = []
        for n, f in enumerate(self.monitor.fields):
            refs = self.monitor.line_refs(n) if f.parity == 1 else {}
            if LINE + 1 in refs:
                out.append(self.decode(n))
        return out
