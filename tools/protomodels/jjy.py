"""JJY (Japan, 40 kHz and 60 kHz) time code at baseband: encoder, decoder,
the minute count, the call-sign minute and a timing check.

Written from the specification, not from ``firmware/jjy_gen.loom`` or
``firmware/jjy_rx.loom``.

Sources (read 2026-12-25):

* [NICT] NICT, "The Method of Emitting Standard Time and Frequency Signal
  Emission", jjy.nict.go.jp/jjy/trans/index-e.html: carriers 40 kHz
  (Ohtakadoyayama) and 60 kHz (Haganeyama); the modulation is 100 % and
  10 % (outside the call sign); "The start of each second corresponds to the
  rising of the leading edge of the pulse signal"; marker M and position
  markers P0..P5 0.2 s +-5 ms, binary 0 0.8 s +-5 ms, binary 1 0.5 s +-5 ms;
  M "corresponds to the exact minute", P1..P5 at the starts of seconds 9,
  19, 29, 39, 49 and P0 at 59 (60 at a positive leap second, 58 at a
  negative one); "The time (the year, the total days, the hour, the minute)
  of the head marker of one period is encoded"; BCD hour 20..1, minute
  40..1, day of year 200..1 (1 January is day 1), year 80..1 (last two
  digits), day of week 4w 2w 1w (0 Sunday .. 6 Saturday); PA1 and PA2 even
  parity over the hour and the minute bits; SU1, SU2 always 0; LS1 LS2 00
  none, 11 insertion, 10 deletion; ST1..ST6 the service interruption notice
  (ST1..ST3 when, ST4 daytime only, ST5..ST6 how long). JST = UTC + 9 h.
* [NICT-TC1] the figure timecode1-e.png of jjy.nict.go.jp/jjy/trans/
  timecode1-e.html ("Time code", all minutes but 15 and 45), read as an
  image: the second-by-second table in FIELDS below (0 M; 1..8 minute 40 20
  10 "0" 8 4 2 1; 9 P1; 10, 11 "0"; 12..18 hour 20 10 "0" 8 4 2 1; 19 P2;
  20, 21 "0"; 22..28 day 200 100 "0" 80 40 20 10; 29 P3; 30..33 day 8 4 2
  1; 34, 35 "0"; 36 PA1; 37 PA2; 38 SU1; 39 P4; 40 SU2; 41..48 year 80 ..
  1; 49 P5; 50..52 day of week 4 2 1; 53 LS1; 54 LS2; 55..58 "0"; 59 P0).
* [NICT-TC2] the figure timecode2-e.png of timecode2-e.html ("Time code on
  call sign sending out (15 minutes and 45 minutes of per hour)"): seconds
  0..37 as in [NICT-TC1], 38 "0", 39 P4, 40..48 "Call sign" (a hatched
  block), 49 P5, 50..55 ST1..ST6, 56..58 "0", 59 P0; "The modulation
  degree of call sign part is 0-100%." The figure's example is 17:15, day
  92, PA1 0 and PA2 1 (used in the tests as EXAMPLE_CALL).
* [WP] Wikipedia, "JJY" (read 2026-12-25): the same table; the call sign is
  sent "in Morse code twice using on-off keying during seconds 40 through
  48".

Not published in what was read: the Morse speed (element length) of the call
sign. CALL_UNIT_MS below is this model's and the firmware's choice, not
NICT's (unchecked): "JJY JJY" in standard Morse proportions (dot 1, dash 3,
element gap 1, letter gap 3, word gap 7 units) is 97 units, and 100 units
of 90 ms fill seconds 40.0 to 49.0 exactly, so the last letter's trailing
gap ends at P5. A baseband pin has two levels, so the call sign's off (0 %)
and the time code's reduced level (10 %) are the same level on the pin.

Leap seconds are not modelled (the program does not insert or delete one);
LS1 and LS2 are carried as given.
"""

import dataclasses
from typing import List, Optional, Sequence, Tuple

from .bench import Drive, Model, PinSpec, pad_of
from .dcf77 import EdgeRecorder, Receiver  # noqa: F401  (re-exported for the tests)

ZERO, ONE, MARK, CALL = 0, 1, 2, 3          # CALL: a second of the call sign
WIDTH_MS = {MARK: 200.0, ONE: 500.0, ZERO: 800.0}    # [NICT], +-5 ms
TOL_MS = 5.0                                          # [NICT]
SECOND_MS = 1000.0
MARKERS = (0, 9, 19, 29, 39, 49, 59)                 # [NICT], [NICT-TC1]
FIELDS = {                                           # [NICT-TC1]
    "minute": [(1, 40), (2, 20), (3, 10), (5, 8), (6, 4), (7, 2), (8, 1)],
    "hour": [(12, 20), (13, 10), (15, 8), (16, 4), (17, 2), (18, 1)],
    "day": [(22, 200), (23, 100), (25, 80), (26, 40), (27, 20), (28, 10),
            (30, 8), (31, 4), (32, 2), (33, 1)],
    "year": [(41, 80), (42, 40), (43, 20), (44, 10), (45, 8), (46, 4),
             (47, 2), (48, 1)],
    "dow": [(50, 4), (51, 2), (52, 1)],
}
PA1, PA2, SU1, SU2, LS1, LS2 = 36, 37, 38, 40, 53, 54   # [NICT-TC1]
ST = (50, 51, 52, 53, 54, 55)                          # [NICT-TC2] ST1..ST6
CALL_MINUTES = (15, 45)                                # [NICT], [NICT-TC2]
CALL_SECONDS = range(40, 49)                           # [NICT-TC2], [WP]
CALL_UNIT_MS = 90.0                 # the model's choice (see the docstring)
MORSE = {"J": ".---", "Y": "-.--"}
# The receiver's windows on a full-carrier time, ms (the model's choice,
# halfway between the nominal widths).
WINDOWS = {MARK: (100.0, 350.0), ONE: (350.0, 650.0), ZERO: (650.0, 950.0)}


@dataclasses.dataclass(frozen=True)
class JjyTime:
    minute: int
    hour: int
    day: int                    # day of year, 1..366 ([NICT]: 1 January is 1)
    year: int                   # last two digits, 0..99
    dow: int                    # 0 Sunday .. 6 Saturday
    ls1: bool = False
    ls2: bool = False
    st: int = 0                 # ST1..ST6, ST1 the most significant of six bits


def is_call_minute(t: JjyTime) -> bool:
    return t.minute in CALL_MINUTES


def _bcd_bits(value: int, spec) -> List[Tuple[int, int]]:
    out, rest = [], value
    for second, weight in spec:
        b = 1 if rest >= weight else 0
        rest -= weight * b
        out.append((second, b))
    assert rest == 0, "%d does not fit %s" % (value, spec)
    return out


def parity(value: int, spec) -> int:
    """The even-parity bit over a field's bits ([NICT]: PA1 over the hour,
    PA2 over the minute): 1 when the field holds an odd number of 1s."""
    return sum(b for _, b in _bcd_bits(value, spec)) & 1


def encode(t: JjyTime) -> List[int]:
    """The 60 symbols of one minute, second 0 (M) first; in minutes 15 and
    45 seconds 40..48 are CALL and 50..55 carry ST1..ST6 ([NICT-TC2])."""
    sym = [ZERO] * 60
    for s in MARKERS:
        sym[s] = MARK
    for name in ("minute", "hour", "day"):
        for s, b in _bcd_bits(getattr(t, name), FIELDS[name]):
            sym[s] = b
    sym[PA1] = parity(t.hour, FIELDS["hour"])
    sym[PA2] = parity(t.minute, FIELDS["minute"])
    if is_call_minute(t):
        for s in CALL_SECONDS:
            sym[s] = CALL
        for j, s in enumerate(ST):
            sym[s] = (t.st >> (5 - j)) & 1
    else:
        for name in ("year", "dow"):
            for s, b in _bcd_bits(getattr(t, name), FIELDS[name]):
                sym[s] = b
        sym[LS1], sym[LS2] = int(t.ls1), int(t.ls2)
    return sym


def _field(sym: Sequence[int], spec) -> int:
    return sum(w for s, w in spec if sym[s] == ONE)


def decode(sym: Sequence[int], year: int = 0, dow: int = 0
           ) -> Tuple[Optional[JjyTime], str]:
    """One minute's symbols (second 0 first) to its time, or (None, why): a
    marker out of place, a data second that is a marker, a parity error. A
    call-sign minute carries no year, day of week or LS bits: ``year`` and
    ``dow`` stand in for them (a receiver keeps them from earlier minutes)."""
    for s in range(60):
        if s in CALL_SECONDS and sym[s] == CALL:
            continue
        if (sym[s] == MARK) != (s in MARKERS):
            return None, "second %d" % s
    minute, hour = _field(sym, FIELDS["minute"]), _field(sym, FIELDS["hour"])
    if (sum(sym[s] == ONE for s, _ in FIELDS["hour"]) + (sym[PA1] == ONE)) & 1:
        return None, "PA1"
    if (sum(sym[s] == ONE for s, _ in FIELDS["minute"]) + (sym[PA2] == ONE)) & 1:
        return None, "PA2"
    day = _field(sym, FIELDS["day"])
    if minute in CALL_MINUTES:
        st = sum((sym[s] == ONE) << (5 - j) for j, s in enumerate(ST))
        return JjyTime(minute, hour, day, year, dow, st=st), ""
    return JjyTime(minute, hour, day, _field(sym, FIELDS["year"]),
                   _field(sym, FIELDS["dow"]), sym[LS1] == ONE,
                   sym[LS2] == ONE), ""


def leap_year(year: int) -> bool:
    """Two-digit year in 2000..2099: every fourth year is a leap year (the
    Gregorian rule; 2000 is one, 2100, outside the range, would not be)."""
    return year % 4 == 0


def next_minute(t: JjyTime) -> JjyTime:
    """The time one minute later: minute, hour, day of year (365 or 366 by
    leap_year), year (99 wraps to 00) and day of week; flags kept."""
    m, h, d, y, w = t.minute + 1, t.hour, t.day, t.year, t.dow
    if m == 60:
        m, h = 0, h + 1
    if h == 24:
        h, d, w = 0, d + 1, (w + 1) % 7
    if d > (366 if leap_year(y) else 365):
        d, y = 1, (y + 1) % 100
    return dataclasses.replace(t, minute=m, hour=h, day=d, year=y, dow=w)


def call_units() -> List[int]:
    """The call sign's 100 keying units of CALL_UNIT_MS from second 40.0
    (1 carrier on): "JJY JJY", each letter followed by its 3-unit gap, 4
    more units after the first "JJY" (the 7-unit word gap), then 3 trailing
    units off to second 49.0. 97 units keyed, 100 in all."""
    out: List[int] = []
    for word in ("JJY", "JJY"):
        for ch in word:
            for k, el in enumerate(MORSE[ch]):
                out += [1] * (1 if el == "." else 3)
                out += [0] * (1 if k < len(MORSE[ch]) - 1 else 3)
        out += [0] * 4
    out = out[:100]
    assert len(out) == 100 and sum(out) > 0
    return out


def edges_sym(sym: Sequence[int], stretch_ms: float = 0.0
              ) -> List[Tuple[float, int]]:
    """The pin's edges ``[(ms, level)]`` for a run of symbols from 0 ms (1 =
    full carrier): every second rises at its start ([NICT]) and falls after
    its symbol's width plus ``stretch_ms``; a run of CALL seconds is keyed
    from its first second at CALL_UNIT_MS a unit (call_units)."""
    level, out = 0, []

    def put(ms, lv):
        nonlocal level
        if lv != level:
            out.append((ms, lv))
            level = lv
    for s, k in enumerate(sym):
        t0 = s * SECOND_MS
        if k == CALL:
            if s == 0 or sym[s - 1] != CALL:
                for u, b in enumerate(call_units()):
                    put(t0 + u * CALL_UNIT_MS, b)
            continue
        put(t0, 1)
        put(t0 + WIDTH_MS[k] + stretch_ms, 0)
    return out


def edges_ms(minutes: Sequence[JjyTime]) -> List[Tuple[float, int]]:
    """The pin's edges for minutes sent back to back, from the first
    minute's M rise at 0 (edges_sym of their encodings)."""
    return edges_sym([k for t in minutes for k in encode(t)])


def host_words(t: JjyTime) -> List[int]:
    """The four INQ words of jjy_gen.loom's header format (BCD fields)."""
    def bcd(v):
        return int(str(v), 16)
    return [bcd(t.minute) | bcd(t.hour) << 8, bcd(t.day),
            bcd(t.year) | int(t.ls2) << 8 | int(t.ls1) << 9 | t.dow << 10,
            t.st & 63]


def check_edges(edges, clock_hz: float, want: Sequence[Tuple[float, int]],
                tol_ms: float = 0.0) -> List[str]:
    """An EdgeRecorder's ``[(cycle, level)]`` against ``edges_ms``: the same
    edges in the same order, each within ``tol_ms`` of its time measured
    from the first rise. Empty when good."""
    rises = [c for c, lv in edges if lv == 1]
    if not rises:
        return ["no edge"]
    got = [((c - rises[0]) * 1e3 / clock_hz, lv) for c, lv in edges if c >= rises[0]]
    bad = []
    if len(got) != len(want):
        bad.append("%d edges for %d" % (len(got), len(want)))
    for j, ((gm, gl), (wm, wl)) in enumerate(zip(got, want)):
        if gl != wl or abs(gm - wm) > tol_ms:
            bad.append("edge %d: %s at %.3f ms, want %s at %.3f" % (j, gl, gm, wl, wm))
            if len(bad) > 8:
                break
    return bad


def classify(ms: float) -> Optional[int]:
    """A full-carrier time to its symbol by WINDOWS, None outside them."""
    for k, (lo, hi) in WINDOWS.items():
        if lo <= ms < hi:
            return k
    return None


def pin_symbols(edges, clock_hz: float) -> List[Optional[int]]:
    """Read the pin back as a receiver would: one symbol per second on the
    grid of the first rise; a second whose rise is not on the grid (the
    call sign's keying) reads as CALL."""
    rises = [c for c, lv in edges if lv == 1]
    falls = [c for c, lv in edges if lv == 0]
    ms = lambda c: (c - rises[0]) * 1e3 / clock_hz   # noqa: E731
    out: dict = {}
    for r in rises:
        f = min((x for x in falls if x > r), default=None)
        if f is None:
            break
        s, off = divmod(ms(r), SECOND_MS)
        s = int(s)
        if off < 1.0 or off > SECOND_MS - 1.0:
            s = int(round(ms(r) / SECOND_MS))
            k = classify(ms(f) - ms(r))
            out.setdefault(s, CALL if k is None else k)
        else:
            out[s] = CALL
    n = max(out) + 1 if out else 0
    return [out.get(s, CALL) for s in range(n)]


def decode_run(symbols: Sequence[Optional[int]]) -> List[JjyTime]:
    """A run of symbols to the minutes in it: a minute starts at the second
    of two markers in a row (P0 at 59, then M at 0: [NICT]). A call-sign
    minute takes its year and day of week from the minute before it."""
    out: List[JjyTime] = []
    i = 1
    while i + 60 <= len(symbols):
        if symbols[i] == MARK and symbols[i - 1] == MARK:
            prev = out[-1] if out else None
            t, _ = decode(symbols[i:i + 60], prev.year if prev else 0,
                          prev.dow if prev else 0)
            if t is not None:
                out.append(t)
            i += 59
        else:
            i += 1
    return out


class JjySource(Model):
    """Drives a receiver pin as a JJY module's output (1 = full carrier):
    ``send`` queues ``[(ms, level)]`` edges from cycle ``at`` (default: where
    the previous run ended, ``end_ms`` after its start)."""

    def __init__(self, pin: PinSpec, ms_clocks: float) -> None:
        self.pad, self.ms_clocks = pad_of(pin), float(ms_clocks)
        self.level, self.free_at = 0, 0
        self._changes: List[Tuple[int, int]] = []

    def send(self, edges: Sequence[Tuple[float, int]], end_ms: float,
             at: Optional[int] = None) -> int:
        start = self.free_at if at is None else int(at)
        for ms, lv in edges:
            self._changes.append((start + int(round(ms * self.ms_clocks)), lv))
        self._changes.sort(key=lambda c: c[0])
        self.free_at = start + int(round(end_ms * self.ms_clocks))
        return start

    def drive(self, drive: Drive, cycle: int) -> None:
        while self._changes and self._changes[0][0] <= cycle:
            self.level = self._changes.pop(0)[1]
        drive.set(self.pad, self.level)
