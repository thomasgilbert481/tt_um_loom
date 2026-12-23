"""MSF 60 kHz time code at baseband: encoder, decoder, timing check, host words.

Written from the specification, not from ``firmware/msf_gen.loom`` or
``firmware/msf_rx.loom``.

Source (read 2026-12-23):

* [NPL] NPL Time & Frequency Services, "MSF 60 kHz Time and Date Code", two
  pages, (c) Crown Copyright March 2019 (the PDF linked from
  npl.co.uk/msf-signal; its file title reads CTM001v02). The document has
  no numbered sections or tables, so it is cited by page and heading:

  - page 1, figure: second 00 (the minute marker) has the carrier off from
    0 to 500 ms; seconds 01-59 have it off from 0 to 100 ms, then bit A
    from 100 to 200 ms and bit B from 200 to 300 ms, "bit polarity: 0=on,
    1=off"; the footnote allows 61 seconds (a positive leap second, the
    extra one numbered 60) or 59;
  - page 1, text: on-off carrier keying; every second is marked by an 'off'
    preceded by at least 500 ms of carrier, to better than +-1 ms; seconds
    01-59 begin with at least 100 ms off and end with at least 700 ms of
    carrier; the code is UK clock time (UTC in winter, UTC+1 h in summer
    time) and "relates to the minute following that in which it is
    transmitted"; bits 01A-16A, 17B-51B, 52B and 59B are reserved, set to 0;
  - page 1, "Minute Identifier": 53A..58A are 1, 52A and 59A are 0, so A
    reads 01111110 in seconds 52..59 and nowhere else;
  - page 1, the asterisk note: in a 61- or 59-second minute every starred
    position (17 and later) moves by one second, up or down;
  - page 2, "DUT Code": DUT1 to the nearest 100 ms within +-800 ms, +n
    tenths as 01B..0nB set, -n tenths as 09B..(08+n)B set;
  - page 2, the BCD table: year 17A..24A (80 40 20 10 8 4 2 1), month
    25A..29A (10 8 4 2 1), day of month 30A..35A (20 10 8 4 2 1), day of
    week 36A..38A (4 2 1; 0 = Sunday), hour 39A..44A (20 10 8 4 2 1),
    minute 45A..51A (40 20 10 8 4 2 1), most significant first;
  - page 2, "Parity Bits": 54B with 17A..24A, 55B with 25A..35A, 56B with
    36A..38A, 57B with 39A..51A, each "provides an odd number of bits set
    to '1'";
  - page 2, "Summer Time": 58B is 1 in summer time; 53B is 1 in the 61
    minutes before a change.

Readings of this model (not stated by [NPL]): the extra second of a
61-second minute is placed at second 17 (the unstarred 01..16 keep their
place, every starred one moves up by one) and carries A = 0, B = 0, as the
reserved bits around it do. The rise and fall times are the transmitter's
([NPL] p. 1); at baseband an edge is a logic edge.

Pin convention (the receiver module's logic output, as for DCF77 in this
repository): high (PULSE) while the carrier is off.
"""

import dataclasses
from typing import List, Optional, Sequence, Tuple

from .dcf77 import DcfSource as MsfSource, EdgeRecorder  # noqa: F401 (for the tests)

PULSE, IDLE = 1, 0
SECOND_MS = 1000.0
MARKER = None                       # second 00
# name: (first starred second, weights MSB first)  [NPL] p. 2
FIELDS = {
    "year": (17, (80, 40, 20, 10, 8, 4, 2, 1)),
    "month": (25, (10, 8, 4, 2, 1)),
    "day": (30, (20, 10, 8, 4, 2, 1)),
    "weekday": (36, (4, 2, 1)),
    "hour": (39, (20, 10, 8, 4, 2, 1)),
    "minute": (45, (40, 20, 10, 8, 4, 2, 1)),
}
PARITY = {54: (17, 24), 55: (25, 35), 56: (36, 38), 57: (39, 51)}   # [NPL] p. 2
IDENT = (0, 1, 1, 1, 1, 1, 1, 0)    # 52A..59A  [NPL] p. 1
WARN, SUMMER = 53, 58               # B bits  [NPL] p. 2


@dataclasses.dataclass(frozen=True)
class MsfTime:
    """The UK clock time a minute carries (that of the following minute)."""
    year: int                       # 0..99
    month: int                      # 1..12
    day: int                        # 1..31
    weekday: int                    # 0 = Sunday .. 6
    hour: int
    minute: int
    dut1: int = 0                   # tenths of a second, -8..8
    warn: bool = False              # 53B, a summer-time change within 61 minutes
    summer: bool = False            # 58B


def _bcd(value: int, weights: Sequence[int]) -> List[int]:
    out = []
    for w in weights:
        digit = 1 if value >= w else 0
        value -= w * digit
        out.append(digit)
    assert value == 0
    return out


def nominal_bits(t: MsfTime) -> Tuple[List[int], List[int]]:
    """A and B of the nominal seconds 0..59 (index = starred number)."""
    a, b = [0] * 60, [0] * 60
    for name, (first, weights) in FIELDS.items():
        for k, bit in enumerate(_bcd(getattr(t, name), weights)):
            a[first + k] = bit
    a[52:60] = IDENT
    n = abs(t.dut1)
    assert n <= 8
    for k in range(n):
        b[(1 if t.dut1 > 0 else 9) + k] = 1
    b[WARN], b[SUMMER] = int(t.warn), int(t.summer)
    for p, (lo, hi) in PARITY.items():
        b[p] = 1 - sum(a[lo:hi + 1]) % 2      # odd with the field
    return a, b


def encode(t: MsfTime, leap: bool = False) -> List[Optional[Tuple[int, int]]]:
    """The minute's symbols from its marker: MARKER, then (A, B) a second;
    61 entries with a leap second (the extra one at second 17, 0 0)."""
    a, b = nominal_bits(t)
    out: List[Optional[Tuple[int, int]]] = [MARKER]
    out += [(a[s], b[s]) for s in range(1, 17)]
    if leap:
        out.append((0, 0))
    out += [(a[s], b[s]) for s in range(17, 60)]
    return out


def decode(symbols: Sequence[Optional[Tuple[int, int]]]) -> Tuple[Optional[MsfTime], str]:
    """One minute's symbols from its marker (60 or 61) back to the time; the
    starred seconds are read from the end, so a leap second needs no flag.
    Returns (time, "") or (None, the reason)."""
    if len(symbols) not in (60, 61) or symbols[0] is not MARKER:
        return None, "length"
    a, b = [0] * 60, [0] * 60
    shift = len(symbols) - 60
    for s in range(1, 60):
        a[s], b[s] = symbols[s + shift if s >= 17 else s]
    if tuple(a[52:60]) != IDENT:
        return None, "identifier"
    for p, (lo, hi) in PARITY.items():
        if (sum(a[lo:hi + 1]) + b[p]) % 2 != 1:
            return None, "parity %d" % p
    plus, minus = b[1:9], b[9:17]
    n = sum(plus) + sum(minus)
    if (plus if sum(plus) else minus) != [1] * n + [0] * (8 - n) or (sum(plus) and sum(minus)):
        return None, "dut1"
    f = {name: sum(w * a[first + k] for k, w in enumerate(ws))
         for name, (first, ws) in FIELDS.items()}
    return MsfTime(dut1=sum(plus) - sum(minus), warn=bool(b[WARN]),
                   summer=bool(b[SUMMER]), **f), ""


# ------------------------------------------------------------- waveform
def segments(symbols) -> List[Tuple[int, float]]:
    """The pin as ``[(level, ms)]`` for the symbols, from the first second's
    start, equal neighbours merged: [NPL] p. 1's figure."""
    out: List[Tuple[int, float]] = []
    for sym in symbols:
        if sym is MARKER:
            parts = [(PULSE, 500.0), (IDLE, 500.0)]
        else:
            parts = [(PULSE, 100.0), (sym[0], 100.0), (sym[1], 100.0), (IDLE, 700.0)]
        for lv, ms in parts:
            if out and out[-1][0] == lv:
                out[-1] = (lv, out[-1][1] + ms)
            else:
                out.append((lv, ms))
    return out


def expected_edges(symbols) -> List[Tuple[float, int]]:
    """``[(ms from the first rise, level)]`` of every edge the symbols make."""
    out, t = [], 0.0
    for lv, ms in segments(symbols):
        out.append((t, lv))
        t += ms
    return out


def check_timing(edges: Sequence[Tuple[int, int]], clock_hz: float, symbols,
                 tol_ms: float = 0.0) -> List[str]:
    """A recorded pin (``[(cycle, level)]``, an EdgeRecorder's) against the
    symbols: every edge from the first rise at its time on the 1000 ms grid,
    within ``tol_ms``. Empty when good. The last IDLE edge may be missing
    if the recording ends inside the last second's carrier."""
    k = next((j for j, (_, lv) in enumerate(edges) if lv == PULSE), None)
    if k is None:
        return ["no rise"]
    got = [((c - edges[k][0]) * 1e3 / clock_hz, lv) for c, lv in edges[k:]]
    want = expected_edges(symbols)
    if len(got) != len(want):
        return ["%d edges, %d expected" % (len(got), len(want))]
    bad = []
    for j, ((tg, lg), (tw, lw)) in enumerate(zip(got, want)):
        if lg != lw or abs(tg - tw) > tol_ms:
            bad.append("edge %d: %d at %.3f ms, expected %d at %.0f" % (j, lg, tg, lw, tw))
    return bad


def pin_symbols(edges: Sequence[Tuple[int, int]], clock_hz: float):
    """A spec reading of a recorded pin: a second starts at a rise after at
    least 500 ms of carrier ([NPL] p. 1); then the line at 50, 150, 250 and
    400 ms gives off, A, B and, still off at 400, the minute marker."""
    ms = [(c * 1e3 / clock_hz, lv) for c, lv in edges]

    def level(t):
        lv = IDLE
        for te, le in ms:
            if te > t:
                break
            lv = le
        return lv
    out, last_fall = [], None
    for j, (t, lv) in enumerate(ms):
        if lv == PULSE and (last_fall is None or t - last_fall >= 500.0 - 1e-6):
            out.append(MARKER if level(t + 400) == PULSE else (level(t + 150), level(t + 250)))
        if lv == IDLE:
            last_fall = t
    return out


# ------------------------------------------------------------- the programs' words
def _stream(bits: Sequence[int]) -> int:
    """Bits most significant first into one 16-bit word (short: left-aligned)."""
    w = 0
    for k, bit in enumerate(bits):
        w |= bit << (15 - k)
    return w


def host_words(t: MsfTime, leap: bool = False) -> List[int]:
    """msf_gen.loom's three INQ words for a minute: the A bits of seconds
    17..32 and 33..48, then 49..51 at bits 15:13 with the flags (bits 3:0
    |DUT1| in tenths, 4 DUT1 negative, 5 53B, 6 58B, 7 a leap second at
    second 17). The program makes the parity bits and the identifier."""
    a, _ = nominal_bits(t)
    flags = abs(t.dut1) | (t.dut1 < 0) << 4 | int(t.warn) << 5 | int(t.summer) << 6 | int(leap) << 7
    return [_stream(a[17:33]), _stream(a[33:49]), _stream(a[49:52]) | flags]


def rx_words(symbols) -> List[int]:
    """What msf_rx.loom pushes for a good minute (its header): a header
    (bits 15:14 = 01, bit 13 a 61-second minute, bits 10:8 the A bits of
    starred 49..51, bits 6:0 the B bits of starred 53..59), the A bits of
    starred 17..32 and 33..48, and the B bits of seconds 1..16 (DUT1, 01B
    at bit 15)."""
    shift = len(symbols) - 60
    a = {s: symbols[s + shift if s >= 17 else s][0] for s in range(1, 60)}
    b = {s: symbols[s + shift if s >= 17 else s][1] for s in range(1, 60)}
    head = 0x4000 | shift << 13 | _stream([a[s] for s in (49, 50, 51)]) >> 5
    head |= _stream([b[s] for s in range(53, 60)]) >> 9
    return [head, _stream([a[s] for s in range(17, 33)]),
            _stream([a[s] for s in range(33, 49)]), _stream([b[s] for s in range(1, 17)])]


# Faults msf_rx.loom reports (bits 11:8 of an error word, bits 15:14 = 11,
# bits 5:0 the second it was found in).
SHORT, LONG, EARLY, MISSING, PARITY_ERR, IDENT_ERR, NOMARK = 1, 2, 3, 4, 5, 6, 7


def error_word(fault: int, second: int) -> int:
    return 0xC000 | fault << 8 | second


def with_a_flipped(symbols, second: int):
    """The symbols with bit A of physical second ``second`` inverted (a
    parity error, the parities having been made from the good bits)."""
    out = list(symbols)
    a, b = out[second]
    out[second] = (1 - a, b)
    return out
