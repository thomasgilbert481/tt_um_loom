"""Bell 103 FSK reference models: a phase-continuous originate or answer
modulator that drives a chip input, a zero-crossing demodulator, tone
measurement and a phase-continuity checker for what a chip output sends.

Written from the sources below, not from ``firmware/bell103_*.loom``.

Sources (what was read is cited by place; figures not found are marked
*unchecked*):

* Bell System Practices, Section 591-014-100, "Data Set 103A Type,
  Identification and Operation" (AT&T, January 1967), paragraph 1.03: data
  at rates up to 300 bauds on the switched network; Table A (page 2): the
  103A2 assigns originating mark 1270 Hz, originating space 1070 Hz,
  answering mark 2225 Hz, answering space 2025 Hz (the 103A1, for TWX,
  swaps mark and space in both bands). The practice states no frequency
  tolerance. The Bell System's interface reference for the 103 data set
  was not available to read: no Bell 103 tolerance here is *checked*.
* ITU-T Recommendation V.21 (Blue Book, 1988), the CCITT relative at
  other frequencies (channel 1 980/1180 Hz, channel 2 1650/1850 Hz,
  binary 1 the lower), cited only for what Bell 103 does not state:
  section 2, a modulation rate equal to the data signalling rate, 300 bit/s
  or less; section 3, the transmitter's frequencies within +-6 Hz, and,
  with +-6 Hz assumed for the line, a receiver that tolerates +-12 Hz;
  section 7, channel 1 (the low band) carries the calling station's data,
  as Bell 103's originate band does. V.21 says nothing of phase
  continuity: continuous phase is a property of this modulator (and of
  the FSK modems that synthesise the tone), held as a test, not a
  requirement read from a standard.
* minimodem (github.com/kamalmostafa/minimodem, src/minimodem.c at commit
  bb2f34c, lines 911 to 921): the 300 baud mode is Bell 103, mark 1270 Hz,
  space 1270 - 200 = 1070 Hz, a per-tone filter band of 50 Hz; the
  originate band only by default. A secondary check of the tones.
* TDK/Teridian 73K302L single-chip modem datasheet (2000), page 3: "Bell
  103 mode uses 1270 and 1070 Hz (originate, mark and space) or 2225 and
  2025 Hz (answer, mark and space)". A secondary check of the tones.

Characters are asynchronous 8N1 (start 0, eight data bits LSB first, stop
1), the framing the 103's teletypewriter and terminal users put on it; the
data set itself is transparent to framing (Table A's "rates up to 300").
The signal is modelled at logic level: a square wave whose edges are the
zero crossings of the line's sine (the analog front end is not modelled).
"""

from __future__ import annotations

import bisect
import dataclasses
import random
from collections import deque
from typing import Iterable, List, Optional, Sequence, Tuple

from .bench import Drive, Model, PinSpec, pad_of
from .bell202 import EdgeRecorder, Wire  # noqa: F401  (generic pad models)

ORIGINATE = (1270.0, 1070.0)    # (mark, space), Data Set 103A Table A
ANSWER = (2225.0, 2025.0)
BAUD = 300.0                    # 591-014-100 paragraph 1.03
BIT_S = 1.0 / BAUD
TX_TOL_HZ = 6.0                 # V.21 section 3, transmitter
RX_TOL_HZ = 12.0                # V.21 section 3, receiver (line drift +-6 Hz)


@dataclasses.dataclass
class Char:
    """One received character: the byte, its stop-bit error, where its
    start bit began (seconds)."""
    byte: int
    framing_error: bool
    start_s: float


def char_bits(byte: int, *, stop: int = 1) -> List[int]:
    """Start 0, eight data bits LSB first, the stop bit (``stop`` overrides
    it, to make a framing error)."""
    return [0] + [(byte >> i) & 1 for i in range(8)] + [stop]


def stream_bits(data: Iterable[int], *, lead: int = 3, tail: int = 3,
                gap: int = 0) -> List[int]:
    """Mark for ``lead`` bits, the characters (``gap`` mark bits between
    them), then ``tail`` bits of mark."""
    bits = [1] * lead
    for i, byte in enumerate(data):
        if i:
            bits += [1] * gap
        bits += char_bits(byte)
    return bits + [1] * tail


def tone(bit: int, band=ORIGINATE, offset_hz: float = 0.0) -> float:
    return (band[0] if bit else band[1]) + offset_hz


def fsk_crossings(bits: Sequence[int], *, band=ORIGINATE,
                  offset_hz: float = 0.0, baud: float = BAUD,
                  phase0: float = 0.0) -> Tuple[List[float], float]:
    """Ideal continuous-phase FSK: the zero-crossing times (seconds from the
    start of the first bit) of ``bits`` and the stream's length. The phase
    is counted in half-cycles from ``phase0``; the square wave is high while
    ``floor(phase)`` is even. ``offset_hz`` moves both tones (a line or
    transmitter frequency error, V.21's drift); ``baud`` is the bit rate."""
    bit_s = 1.0 / baud
    times: List[float] = []
    phase = phase0
    n = int(phase0) + 1
    t = 0.0
    for bit in bits:
        rate = 2.0 * tone(bit, band, offset_hz)
        end = phase + rate * bit_s
        while n <= end + 1e-9:
            times.append(t + (n - phase) / rate)
            n += 1
        phase = end
        t += bit_s
    return times, t


class FskSource(Model):
    """Drives a phase-continuous Bell 103 square wave onto a pad, as a
    comparator after the receive filter would. ``bits`` start ``start_us``
    after cycle 0 (the pad is high before). ``jitter_us`` moves every edge
    by an independent uniform offset in +-``jitter_us`` (seeded)."""

    def __init__(self, pin: PinSpec, clock_hz: float, bits: Sequence[int], *,
                 band=ORIGINATE, offset_hz: float = 0.0, baud: float = BAUD,
                 jitter_us: float = 0.0, seed: int = 103,
                 start_us: float = 500.0) -> None:
        self.pad = pad_of(pin)
        self.clock_hz = float(clock_hz)
        times, length = fsk_crossings(bits, band=band, offset_hz=offset_hz,
                                      baud=baud)
        rng = random.Random(seed)
        start = start_us * 1e-6
        cycles: List[int] = []
        for t in times:
            if jitter_us:
                t += rng.uniform(-jitter_us, jitter_us) * 1e-6
            c = int(round((start + t) * self.clock_hz))
            if cycles and c <= cycles[-1]:
                c = cycles[-1] + 1
            cycles.append(c)
        self.end_cycle = int(round((start + length) * self.clock_hz))
        self.edges = cycles
        self._next = deque(cycles)
        self.level = 1

    def drive(self, drive: Drive, cycle: int) -> None:
        while self._next and self._next[0] <= cycle:
            self._next.popleft()
            self.level ^= 1
        drive.set(self.pad, self.level)


# ----------------------------------------------------------- measurement
def half_periods(times: Sequence[float]) -> List[Tuple[float, float]]:
    """``(start, length)`` of every half-period between two edges."""
    return [(a, b - a) for a, b in zip(times, times[1:])]


def threshold_s(band=ORIGINATE) -> float:
    """The half-period midway between the band's two tones' (a choice of
    this model's: any value between them would do)."""
    return (0.25 / band[0] + 0.25 / band[1])


def tone_of(length_s: float, band=ORIGINATE) -> int:
    """1 (mark, the higher tone in Bell 103) for a short half-period."""
    return 1 if length_s < threshold_s(band) else 0


def steady_runs(times: Sequence[float], band=ORIGINATE,
                min_half: int = 6) -> List[Tuple[int, float]]:
    """``(tone, mean frequency in Hz)`` of every run of at least
    ``min_half`` half-periods of one tone, the half-periods next to a tone
    change dropped (a frequency counter gated on whole half-cycles)."""
    hp = half_periods(times)
    tones = [tone_of(n, band) for _, n in hp]
    runs, i = [], 0
    while i < len(hp):
        j = i
        while j + 1 < len(hp) and tones[j + 1] == tones[i]:
            j += 1
        a, b = i + 1, j - 1                  # drop the run's two ends
        if b - a + 1 >= min_half:
            span = hp[b][0] + hp[b][1] - hp[a][0]
            runs.append((tones[i], (b - a + 1) / (2.0 * span)))
        i = j + 1
    return runs


def _tone_near(times: Sequence[float], t: float, half: float,
               band=ORIGINATE) -> Optional[int]:
    """The tone around ``t``: the mean half-period of the edges inside
    ``t +- half`` against the band's threshold (an averaging discriminator,
    not a single half-period); None with fewer than three edges."""
    lo = bisect.bisect_left(times, t - half)
    hi = bisect.bisect_right(times, t + half)
    if hi - lo < 3:
        return None
    mean = (times[hi - 1] - times[lo]) / (hi - lo - 1)
    return tone_of(mean, band)


def demodulate(times: Sequence[float], band=ORIGINATE,
               baud: float = BAUD) -> List[Char]:
    """A reference receiver: a character starts where the first space
    half-period after mark starts; each bit is the mean half-period over the
    middle half of its nominal bit time (an averaging discriminator), from
    the start bit's centre to the stop bit's, with no re-timing."""
    bit_s = 1.0 / baud
    hp = half_periods(times)
    chars: List[Char] = []
    busy_until = -1.0
    for i in range(1, len(hp)):
        t0, n = hp[i]
        if t0 < busy_until or tone_of(n, band) or not tone_of(hp[i - 1][1], band):
            continue
        sample = [_tone_near(times, t0 + (k + 0.5) * bit_s, bit_s / 4, band)
                  for k in range(10)]
        if None in sample:
            break
        if sample[0] != 0:
            continue
        byte = sum(b << k for k, b in enumerate(sample[1:9]))
        chars.append(Char(byte, sample[9] != 1, t0))
        busy_until = t0 + 9.5 * bit_s
    return chars


def bits_from_chars(chars: Sequence[Char], baud: float = BAUD) -> List[int]:
    """The bit stream the characters make from the first start bit on, mark
    between them, on a whole-bit grid from the first one's start."""
    bits: List[int] = []
    if not chars:
        return bits
    for ch in chars:
        k = int(round((ch.start_s - chars[0].start_s) * baud))
        bits += [1] * (k - len(bits))
        bits += char_bits(ch.byte, stop=0 if ch.framing_error else 1)
    return bits


# ------------------------------------------------------- phase continuity
def phase_at(t: float, t0: float, bits: Sequence[int], band=ORIGINATE,
             baud: float = BAUD) -> Tuple[float, float]:
    """The ideal phase in half-cycles at ``t`` (0 at ``t0``, where ``bits``
    start, mark before and after them) and its rate there."""
    bit_s = 1.0 / baud
    x = t - t0
    k = int(x // bit_s) if x >= 0 else -1
    if k < 0:
        rate = 2.0 * band[0]
        return rate * x, rate
    base = sum(2.0 * tone(b, band) * bit_s for b in bits[:min(k, len(bits))])
    if k >= len(bits):
        rate = 2.0 * band[0]
        return base + rate * (x - len(bits) * bit_s), rate
    rate = 2.0 * tone(bits[k], band)
    return base + rate * (x - k * bit_s), rate


def phase_error(times: Sequence[float], bits: Sequence[int], t0: float,
                band=ORIGINATE, baud: float = BAUD) -> float:
    """The worst distance in seconds of an edge from where a continuous-
    phase modulator sending ``bits`` from ``t0`` puts its crossing: edge i
    is half-cycle i plus one constant, taken midway between the extremes."""
    res = []
    for i, t in enumerate(times):
        phase, rate = phase_at(t, t0, bits, band, baud)
        res.append((phase - i, rate))
    lo = min(r for r, _ in res)
    hi = max(r for r, _ in res)
    c = (lo + hi) / 2.0
    return max(abs(r - c) / rate for r, rate in res)


def check_phase_continuity(times: Sequence[float], bits: Sequence[int],
                           t0_hint: float, band=ORIGINATE,
                           baud: float = BAUD) -> Tuple[float, float]:
    """Fit the bit grid of ``bits`` to ``times``: ``(t0, worst error s)``.
    A continuous-phase modulator misses by no more than its edge rounding;
    one that restarts its wave at a bit boundary misses by a large part of
    a half-period."""
    bit_s = 1.0 / baud

    def best(lo, hi, n):
        cand = [lo + j * (hi - lo) / n for j in range(n + 1)]
        return min((phase_error(times, bits, t, band, baud), t) for t in cand)

    err, t0 = best(t0_hint - bit_s / 4, t0_hint + bit_s / 4, 100)
    err, t0 = best(t0 - bit_s / 200, t0 + bit_s / 200, 40)
    return t0, err
