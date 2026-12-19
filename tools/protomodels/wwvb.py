"""WWVB amplitude-modulated time code at baseband: encoder, decoder, timing check.

Written from the specification, not from ``firmware/wwvb_gen.loom``.

Sources (read 2026-12-19):

* [SP432] NBS Special Publication 432, "NBS Time and Frequency Dissemination
  Services" (1976 edition), section 3A "WWVB Time Code": the carrier power
  is reduced at the beginning of each second and restored 200 ms later for
  a binary zero, 500 ms later for a binary one and 800 ms later for a
  reference marker or position identifier; BCD groups weighted 8-4-2-1,
  most significant digit first.
* [NIST-TC] NIST, "WWVB Time Code Format" (nist.gov, time-distribution /
  radio-station-wwvb). The page is a figure; its text could not be read
  here, so the second-by-second table below was taken from [WP], which
  reproduces it. Unchecked against the figure itself.
* [WP] Wikipedia, "WWVB", section on the amplitude-modulated time code
  (read 2026-12-19): the table of seconds (minutes 1..8, hours 12..18, day
  of year 22..33, DUT1 sign 36..38 "if +, bits 36 and 38 are set; if -,
  bit 37 is set", DUT1 value 40..43, year 45..53, leap year 55, leap second
  warning 56, DST 57 and 58, markers at 0, 9, 19, 29, 39, 49, 59); a leap
  second is three markers in a row (59, 60, 0), the third starting the
  minute; the example frame (07:30 UTC, day 66 of 2008, DUT1 -0.3 s, leap
  year, no DST, no leap second pending), used in the tests as EXAMPLE.

No open decoder was read in this batch (no time): the decoder below is this
model's own, with its windows stated in WINDOWS.
"""

import dataclasses
from typing import List, Optional, Sequence, Tuple

from .dcf77 import EdgeRecorder  # noqa: F401  (re-exported for the tests)

ZERO, ONE, MARK = 0, 1, 2
WIDTH_MS = {ZERO: 200.0, ONE: 500.0, MARK: 800.0}      # [SP432] 3A
SECOND_MS = 1000.0
MARKERS = (0, 9, 19, 29, 39, 49, 59)                   # [WP]
# name: [(second, weight)], most significant first [SP432], positions [WP]
FIELDS = {
    "minute": [(1, 40), (2, 20), (3, 10), (5, 8), (6, 4), (7, 2), (8, 1)],
    "hour": [(12, 20), (13, 10), (15, 8), (16, 4), (17, 2), (18, 1)],
    "day": [(22, 200), (23, 100), (25, 80), (26, 40), (27, 20), (28, 10),
            (30, 8), (31, 4), (32, 2), (33, 1)],
    "dut1": [(40, 8), (41, 4), (42, 2), (43, 1)],      # tenths of a second
    "year": [(45, 80), (46, 40), (47, 20), (48, 10), (50, 8), (51, 4),
             (52, 2), (53, 1)],
}
SIGN = (36, 37, 38)                                    # + 1 0 1, - 0 1 0
LYI, LSW, DST57, DST58 = 55, 56, 57, 58
# The decoder's windows on a reduced-power time, ms (the model's choice,
# halfway between the nominal widths).
WINDOWS = {ZERO: (100.0, 350.0), ONE: (350.0, 650.0), MARK: (650.0, 950.0)}


@dataclasses.dataclass(frozen=True)
class WwvbTime:
    minute: int
    hour: int
    day: int                    # day of year, 1..366
    year: int                   # 0..99
    dut1: int = 0               # tenths of a second, -9..9
    lyi: bool = False
    lsw: bool = False
    dst57: bool = False
    dst58: bool = False


def _bcd_bits(value: int, spec) -> List[Tuple[int, int]]:
    out, rest = [], value
    for second, weight in spec:
        b = 1 if rest >= weight else 0
        rest -= weight * b
        out.append((second, b))
    assert rest == 0, "%d does not fit %s" % (value, spec)
    return out


def encode(t: WwvbTime, leap: bool = False) -> List[int]:
    """The symbols of one minute, second 0 first: 60, or 61 with a leap
    second (second 60 a marker)."""
    sym = [ZERO] * 60
    for s in MARKERS:
        sym[s] = MARK
    for name in ("minute", "hour", "day", "year"):
        for s, b in _bcd_bits(getattr(t, name), FIELDS[name]):
            sym[s] = b
    for s, b in _bcd_bits(abs(t.dut1), FIELDS["dut1"]):
        sym[s] = b
    neg = t.dut1 < 0
    sym[36], sym[37], sym[38] = (0, 1, 0) if neg else (1, 0, 1)
    sym[LYI], sym[LSW] = int(t.lyi), int(t.lsw)
    sym[DST57], sym[DST58] = int(t.dst57), int(t.dst58)
    return sym + ([MARK] if leap else [])


def _field(sym: Sequence[int], spec) -> int:
    return sum(w for s, w in spec if sym[s] == ONE)


def decode(sym: Sequence[int]) -> Tuple[Optional[WwvbTime], str]:
    """One minute's symbols (second 0 first) to its time, or (None, why):
    a marker out of place, a data second that is a marker, a sign pattern
    that is neither + nor -."""
    for s in range(60):
        if (sym[s] == MARK) != (s in MARKERS):
            return None, "second %d" % s
    sign = tuple(sym[s] for s in SIGN)
    if sign not in ((1, 0, 1), (0, 1, 0)):
        return None, "sign"
    dut = _field(sym, FIELDS["dut1"]) * (-1 if sign == (0, 1, 0) else 1)
    return WwvbTime(_field(sym, FIELDS["minute"]), _field(sym, FIELDS["hour"]),
                    _field(sym, FIELDS["day"]), _field(sym, FIELDS["year"]), dut,
                    bool(sym[LYI]), bool(sym[LSW]), bool(sym[DST57]),
                    bool(sym[DST58])), ""


def classify(ms: float) -> Optional[int]:
    """A reduced-power time to its symbol by WINDOWS, None outside them."""
    for k, (lo, hi) in WINDOWS.items():
        if lo <= ms < hi:
            return k
    return None


def decode_symbols(symbols: Sequence[int]) -> List[Tuple[WwvbTime, bool]]:
    """A run of symbols to ``[(time, leap)]``: a frame starts at the second
    of two (or, at a leap second, the third of three) markers in a row."""
    out, i = [], 1
    while i < len(symbols):
        if symbols[i] == MARK and symbols[i - 1] == MARK:
            if i + 1 < len(symbols) and symbols[i + 1] == MARK:
                i += 1                      # three in a row: a leap second before
                continue
            frame = list(symbols[i:i + 60])
            if len(frame) < 60:
                break
            t, _ = decode(frame)
            if t is not None:
                leap = i + 61 < len(symbols) and symbols[i + 59] == MARK \
                    and symbols[i + 60] == MARK and symbols[i + 61] == MARK
                out.append((t, leap))
            i += 59
        else:
            i += 1
    return out


def host_words(t: WwvbTime, leap: bool = False) -> List[int]:
    """The four INQ words of wwvb_gen.loom's header format (BCD fields)."""
    def bcd(v):
        return int(str(v), 16)
    flags = (int(t.dst58) | int(t.dst57) << 1 | int(t.lsw) << 2 |
             int(t.lyi) << 3 | int(t.dut1 < 0) << 4 | int(leap) << 5)
    return [bcd(t.minute) | bcd(t.hour) << 8, bcd(t.day),
            bcd(t.year) | abs(t.dut1) << 8, flags]


def edges_symbols(edges: Sequence[Tuple[int, int]], clock_hz: float):
    """An EdgeRecorder's ``[(cycle, level)]`` (1 = reduced power) to
    ``[(start ms, width ms)]`` per reduced-power pulse, from the first rise."""
    rises = [c for c, lv in edges if lv == 1]
    falls = [c for c, lv in edges if lv == 0 and rises and c > rises[0]]
    ms = lambda c: (c - rises[0]) * 1e3 / clock_hz   # noqa: E731
    return [(ms(r), (f - r) * 1e3 / clock_hz) for r, f in zip(rises, falls)]


def check_timing(edges, clock_hz: float, symbols: Sequence[int],
                 tol_ms: float = 0.0) -> List[str]:
    """The pin against a symbol run sent back to back: a pulse at the start
    of every second on the grid of the first, each lasting 200, 500 or 800
    ms as its symbol says ([SP432] 3A). Empty when good."""
    got = edges_symbols(edges, clock_hz)
    if len(got) != len(symbols):
        return ["%d pulses for %d seconds" % (len(got), len(symbols))]
    bad = []
    for j, ((st, w), k) in enumerate(zip(got, symbols)):
        if abs(st - j * SECOND_MS) > tol_ms:
            bad.append("second %d starts at %.3f ms" % (j, st))
        if abs(w - WIDTH_MS[k]) > tol_ms:
            bad.append("second %d lasts %.3f ms, not %.0f" % (j, w, WIDTH_MS[k]))
    return bad
