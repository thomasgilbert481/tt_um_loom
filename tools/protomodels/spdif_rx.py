"""S/PDIF (IEC 60958 consumer) source and reference decoder, for
firmware/spdif_rx.loom.

Written from the standard's public descriptions, not from the firmware. The
coding facts are those ``tools.protomodels.spdif`` already cites and this
module reuses (EBU Tech 3250-E, read 2026-11-07 for W-104; IEC 60958-1 and
-3 themselves were not read, so their clause numbers below are unchecked):

* 2.1.13 the unit interval (UI) is half a time slot, 128 UI a frame
  (IEC 60958-1 4.1, unchecked); at 32 kHz a UI is 1 / (32000 * 128) =
  244.14 ns, 11.096 clocks of 45.45 MHz; at 44.1 kHz 177.15 ns (8.05
  clocks), at 48 kHz 162.76 ns (7.40 clocks);
* 2.2.1 the subframe: slots 0..3 preamble, 4..7 auxiliary, 4..27 the
  24-bit audio word LSB first (a 16-bit sample is slots 12..27), 28 V,
  29 U, 30 C, 31 P, slots 4..31 carry an even number of ones;
* 2.2.2 B (Z) once every 192 frames, else M (X) on the first subframe,
  W (Y) on the second; 2.3 biphase mark: a transition at every bit
  boundary, one more in the middle of a 1; 2.4 the preambles (``spdif.
  PREAMBLES``), which break the bit-boundary rule twice each;
* 6.2.5.1 transmitter intrinsic jitter below 0.025 UI peak; 6.3.6, Fig. 11,
  receiver jitter tolerance 0.25 UI peak to peak at high frequency (from a
  summary of the figure, unchecked);
* sample-rate accuracy, consumer: level II +-1000 ppm (IEC 60958-3, the
  channel status clock-accuracy field; the figure is from memory,
  unchecked), level I +-50 ppm, level III variable pitch.

:class:`Source` drives a pin with that code at a UI of any real number of
clocks, with a rate error in ppm and a random edge jitter, the edge of each
half-cell landing on the first clock at or after its ideal time (the pin is
sampled on clock edges). :func:`subframe_levels` can inject a parity error
or a missing bit-boundary transition (a BMC violation). :func:`decode` is
the reference receiver: half-cell levels to subframes, flagging what the
standard forbids instead of asserting.
"""

from __future__ import annotations

import bisect
import dataclasses
import math
import random
from typing import List, Optional, Sequence, Tuple

from tools.protomodels import spdif as S
from tools.protomodels.bench import Drive, Lines, Model, PinSpec, pad_of

FRAMES = S.FRAMES                   # 192 frames a block
UI_SUB = S.UI_SUB                   # 64 UI a subframe
CLK_HZ = 45_450_000                 # the signed-off clock, 22 ns
RATES = (32000, 44100, 48000)       # the standard consumer rates


def ui_clocks(fs: int, clk_hz: float = CLK_HZ) -> float:
    """Clocks a UI: a frame is 128 UI (EBU 2.1.13)."""
    return clk_hz / (fs * S.UI_FRAME)


@dataclasses.dataclass
class Sub:
    """One subframe to send: the 24-bit audio field (slots 4..27), V, U, C,
    and the faults to inject."""

    audio: int = 0
    v: int = 0
    u: int = 0
    c: int = 0
    bad_parity: bool = False        # send P inverted
    violate: Optional[int] = None   # slot (4..31) with no bit-boundary transition

    @classmethod
    def sample(cls, s: int, **kw) -> "Sub":
        """A 16-bit sample in slots 12..27."""
        return cls(audio=S.sample16(s), **kw)


def subframe_levels(pre: str, sub: Sub, last: int) -> List[int]:
    """64 half-cell levels of one subframe after the level ``last``."""
    slots = S.subframe_bits(sub.audio, sub.v, sub.u, sub.c)
    if sub.bad_parity:
        slots[-1] ^= 1
    cells = [p ^ last for p in S.PREAMBLES[pre]]
    level = cells[-1]
    for j, b in enumerate(slots, start=4):
        if j != sub.violate:
            level ^= 1              # the bit-boundary transition
        cells.append(level)
        level ^= b                  # a 1: one in the middle
        cells.append(level)
    return cells


def stream_levels(frames: Sequence[Tuple[Sub, Sub]], first_frame: int = 0,
                  last: int = 0) -> List[int]:
    """Half-cell levels of consecutive frames, the first being frame
    ``first_frame`` of its block (B there, else M; W second)."""
    out: List[int] = []
    for k, (left, right) in enumerate(frames):
        pre = "B" if (first_frame + k) % FRAMES == 0 else "M"
        for p, sub in ((pre, left), ("W", right)):
            cells = subframe_levels(p, sub, last)
            out += cells
            last = cells[-1]
    return out


class Source(Model):
    """Drives ``pin`` with ``levels``, one per UI of ``ui`` clocks scaled by
    ``1 + ppm / 1e6`` (``ppm`` is the UI's length error: negative is a
    line faster than nominal), from cycle ``start``. Each edge is moved by a uniform
    random amount within +-``jitter`` clocks (``seed`` fixes the draw); the
    pin changes in the first cycle at or after the edge's time. Before
    ``start`` and after the last level the pin holds ``idle`` and the last
    level. ``edges`` lists ``(cycle, level)`` of every change it makes."""

    def __init__(self, pin: PinSpec, levels: Sequence[int], ui: float,
                 start: int = 0, ppm: float = 0.0, jitter: float = 0.0,
                 seed: int = 1, idle: int = 0) -> None:
        self.pad = pad_of(pin)
        self.ui = ui * (1.0 + ppm * 1e-6)
        rng = random.Random(seed)
        self.edges: List[Tuple[int, int]] = []
        level = idle
        for k, lv in enumerate(levels):
            if lv == level:
                continue
            t = start + k * self.ui + (rng.uniform(-jitter, jitter) if jitter else 0.0)
            cyc = max(math.ceil(t), self.edges[-1][0] + 1 if self.edges else 0)
            self.edges.append((cyc, lv))
            level = lv
        self._cycles = [c for c, _ in self.edges]
        self.idle = idle
        self.end = start + len(levels) * self.ui

    def level_at(self, cycle: int) -> int:
        i = bisect.bisect_right(self._cycles, cycle)
        return self.edges[i - 1][1] if i else self.idle

    def drive(self, drive: Drive, cycle: int) -> None:
        drive.set(self.pad, self.level_at(cycle))


@dataclasses.dataclass
class Decoded:
    """A subframe as the reference receiver reads it."""

    pre: str                        # "B", "M" or "W"
    audio: int                      # slots 4..27
    v: int
    u: int
    c: int
    parity_ok: bool                 # slots 4..31 even
    bmc_ok: bool                    # a transition at every bit boundary 4..31

    @property
    def sample(self) -> int:
        """Slots 12..27, the 16-bit sample, unsigned."""
        return (self.audio >> 8) & 0xFFFF


def _preamble(levels: Sequence[int], i: int) -> Optional[str]:
    seg = tuple(levels[i:i + 8])
    for name, pat in S.PREAMBLES.items():
        if seg == pat or seg == tuple(1 - p for p in pat):
            return name
    return None


def decode(levels: Sequence[int]) -> List[Decoded]:
    """Every whole subframe from the first preamble on, 64 UI apart. A
    subframe whose preamble is not B, M or W ends the decode. Biphase mark:
    a bit is 1 when its two halves differ (EBU 2.3); a bit boundary with no
    transition is a violation, reported, not asserted."""
    start = next((i for i in range(len(levels) - 8) if _preamble(levels, i)), None)
    out: List[Decoded] = []
    if start is None:
        return out
    i = start
    while i + UI_SUB <= len(levels):
        pre = _preamble(levels, i)
        if pre is None:
            break
        bits, bmc = [], True
        for j in range(4, 32):
            a, b = levels[i + 2 * j], levels[i + 2 * j + 1]
            bmc &= a != levels[i + 2 * j - 1]
            bits.append(int(a != b))
        audio = sum(b << k for k, b in enumerate(bits[:24]))
        out.append(Decoded(pre, audio, bits[24], bits[25], bits[26],
                           sum(bits) % 2 == 0, bmc))
        i += UI_SUB
    return out


def status_block(lefts: Sequence[Decoded]) -> List[int]:
    """The 24 channel status bytes from the C bits of 192 left subframes
    starting at a B: C bit k is bit k % 8 of byte k // 8 (consumer)."""
    assert len(lefts) >= FRAMES and lefts[0].pre == "B"
    out = [0] * 24
    for k in range(FRAMES):
        out[k // 8] |= lefts[k].c << (k % 8)
    return out


def capture_window(ui: float, j: Sequence[int], ppm: float = 0.0,
                   steps: int = 256) -> List[int]:
    """For a receiver that anchors on a cell-boundary edge and samples
    half-cell n in the thread slot ``j[n]`` after the slot that saw the edge
    (4 clocks a slot, a sample reading the pad two cycles back, SEMANTICS
    2 and 3), the worst clear margin in clocks between each half-cell's
    4-cycle capture span and the half-cell's edges, over every phase of the
    anchoring edge. Negative means a sample can land in the wrong UI."""
    u = ui * (1.0 + ppm * 1e-6)
    out = []
    for n, jn in enumerate(j):
        worst = None
        for k in range(steps):
            f = k / steps                   # the edge's time before its cycle
            lo = math.ceil(n * u - f)
            hi = math.ceil((n + 1) * u - f) - 1
            m = min(4 * jn - lo, hi - (4 * jn + 3))
            worst = m if worst is None else min(worst, m)
        out.append(worst)
    return out
