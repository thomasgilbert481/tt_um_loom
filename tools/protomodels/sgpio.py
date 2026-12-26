"""SGPIO, the Serial GPIO bus of SFF-8485 Rev 0.7 (drive-bay LEDs), as a reference model.

Written on 2026-12-26 from SFF-8485 Rev 0.7 "Serial GPIO (SGPIO) Bus" (SFF
Committee, published 2006-02-01; read in full from the SNIA SFF copy), never
from the Loom firmware. Section, table and figure numbers below are that
document's.

The bus (clause 6 and 7):

* four open-drain lines with 2 kohm pull-ups at both ends (6.2): SClock,
  SLoad and SDataOut from the initiator, SDataIn from the target;
* Table 5: TSCLK 10 000 ns minimum (100 kHz) to 31.25 ms (32 Hz), TSCLKH
  >= 4 400 ns, TSCLKL >= 4 700 ns, set-up TSU >= 200 ns and hold TH >=
  4 400 ns, both to the FALLING edge of SClock;
* 7.2: transmitters change SLoad, SDataOut (initiator) and SDataIn (target)
  on the RISING edge; the target latches SLoad and SDataOut and the
  initiator latches SDataIn on the FALLING edge;
* 7.1: a bit stream holds at least 4 drives' worth of bits and may end on
  any bit from drive 3 bit 2 on (Figure 7); 7.3: SLoad is 1 in the last
  clock of a bit stream, carries the vendor-specific L0..L3 in the next four
  clocks (bits 0..3 of the next stream), then 0; a target finds the start as
  SLoad 0 for 5 or more bits and then 1; the initiator should restart only
  on a drive's third bit and should not set L0 in the first stream; 8.3:
  in the normal mode L is 0000b;
* 7.4: three SDataOut bits per drive, ODn.0 activity, ODn.1 and ODn.2
  vendor specific, used by clause 8 for locate and error; 7.5: three
  SDataIn bits per drive, IDn.0..2, vendor specific;
* 7.1: a target that sees SClock, SLoad and SDataOut all 1 for 64 ms turns
  off every indicator SDataOut controls.

The LED patterns are those of the clause 8 register interface (8.4.2.3 and
8.4.4): Table 25 (activity: 000b off, 001b on, 010b/011b blink generator A
in or out of phase, 100b/101b "briefly enable" on an end or start of
activity, stretched by Table 20, 110b/111b generator B), Table 26 (locate:
off, on, A, A inverted), Table 27 (error: as Table 25 with 100b "enable"
and 101b undefined). Table 16 gives a blink generator rate of (code+1)/8 s;
the document does not say whether that is the period or the half-cycle.
This model reads it as the period (each half (code+1)/16 s), the reading
of the open intel/ledmon tool (src/lib/smp.c: BLINK_GEN_1HZ 8, 2HZ 4,
4HZ 2, which treats the field as a period in 1/8 s, without the +1 of
Table 16). Table 20: STRETCH ACTIVITY ON (code+1)/64 s, default 1/64 s.
"""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

from tools.protomodels.bench import Model, pad_of

CLOCK = 45_450_000                  # the signed-off clock, Hz

# Table 5 (ns)
TSCLK_MIN, TSCLK_MAX = 10_000, 31_250_000
TSCLKH_MIN, TSCLKL_MIN = 4_400, 4_700
TSU_MIN, TH_MIN = 200, 4_400
RESET_MS = 64                       # 7.1
MIN_DRIVES = 4                      # 7.1
START_ZEROS = 5                     # 7.3


def ns(clocks: float) -> float:
    """Clocks of the signed-off clock in nanoseconds."""
    return clocks * 1e9 / CLOCK


# ------------------------------------------------------------ bit streams
def sload_bits(n_bits: int, lbits: int = 0) -> List[int]:
    """SLoad over one bit stream of ``n_bits`` bits (7.3, Figure 8): L0..L3
    (bit 0 of ``lbits`` is L0) in bits 0..3, 1 in the last bit, else 0."""
    if n_bits < 3 * MIN_DRIVES:
        raise ValueError("a bit stream holds at least 4 drives (7.1)")
    bits = [0] * n_bits
    for k in range(4):
        bits[k] = (lbits >> k) & 1
    bits[-1] = 1
    return bits


def od_bits(drives: Sequence[Tuple[int, int, int]]) -> List[int]:
    """SDataOut bits of one stream from ``(activity, locate, error)`` per
    drive (7.4, Figure 9): ODn.0, ODn.1, ODn.2, drive 0 first."""
    out: List[int] = []
    for act, loc, err in drives:
        out += [act & 1, loc & 1, err & 1]
    return out


class Stream:
    """One bit stream as seen at the falling edges of SClock."""

    def __init__(self, od: List[int], lbits: int, ids: List[int], start: int):
        self.od = od                # SDataOut bits, bit 0 first
        self.lbits = lbits          # L0 in bit 0
        self.ids = ids              # SDataIn bits
        self.start = start          # cycle of the first bit's falling edge

    @property
    def drives(self) -> int:
        return len(self.od) // 3

    def drive(self, d: int) -> Tuple[int, int, int]:
        return tuple(self.od[3 * d:3 * d + 3])

    def id(self, d: int) -> Tuple[int, int, int]:
        return tuple(self.ids[3 * d:3 * d + 3])

    def __repr__(self) -> str:
        return "Stream(%d bits, L=%X, od=%s, id=%s)" % (
            len(self.od), self.lbits, "".join(map(str, self.od)),
            "".join(map(str, self.ids)))


def parse(samples: Sequence[Tuple[int, int, int, int]]) -> List[Stream]:
    """Split ``(cycle, sload, sdataout, sdatain)`` samples taken at falling
    edges into whole bit streams (7.3): a stream starts after an SLoad 1
    that followed 5 or more SLoad 0s and ends with the next such 1, which
    is its own last bit. Bits before the first start are dropped."""
    streams: List[Stream] = []
    zeros, cur = 0, None
    for cyc, sl, do, di in samples:
        if cur is not None:
            cur.append((cyc, sl, do, di))
        if sl and zeros >= START_ZEROS:
            if cur:
                bits = cur
                lb = sum(bits[k][1] << k for k in range(min(4, len(bits))))
                streams.append(Stream([b[2] for b in bits], lb,
                                      [b[3] for b in bits], bits[0][0]))
            cur = []
        zeros = zeros + 1 if not sl else 0
    return streams


# ------------------------------------------------------------ LED patterns
def blink_half_s(code: int) -> float:
    """One half-cycle of a blink generator for a Table 16 rate code."""
    return (code + 1) / 16.0


def stretch_on_s(code: int) -> float:
    """Table 20: the minimum time an activity event keeps ODn.0 at 1."""
    return (code + 1) / 64.0


def level(code: int, kind: str, gen_a: int, gen_b: int, active: bool) -> int:
    """The ODn bit a per-drive code gives (Tables 25, 26, 27). ``gen_a`` and
    ``gen_b`` are the generators' outputs (1 in the first half-cycle),
    ``active`` whether an activity stretch is running (codes 100b, 101b)."""
    if kind == "locate":
        code &= 3
    if code == 0:
        return 0
    if code == 1:
        return 1
    if code == 2:
        return gen_a
    if code == 3:
        return 1 - gen_a
    if code == 6:
        return gen_b
    if code == 7:
        return 1 - gen_b
    if kind == "activity":
        return int(active)
    return 1 if code == 4 else 0    # Table 27: 100b enable, 101b undefined


def state_byte(act: int, loc: int, err: int) -> int:
    """One drive's byte of the GPIO_TX register (Table 24)."""
    return (act & 7) << 5 | (loc & 3) << 3 | (err & 7)


def runs(values: Sequence[int]) -> List[Tuple[int, int]]:
    """``[(value, length)]`` of the runs in ``values``."""
    out: List[Tuple[int, int]] = []
    for v in values:
        if out and out[-1][0] == v:
            out[-1] = (v, out[-1][1] + 1)
        else:
            out.append((v, 1))
    return out


# ------------------------------------------------------------ pin models
class SgpioMonitor(Model):
    """Watches the four lines; samples at every SClock fall (7.2) and checks
    Table 5 on the resolved lines: period, high and low times, and each
    SLoad/SDataOut/SDataIn change against the set-up before the next fall
    and the hold after the previous fall."""

    def __init__(self, sclock="BIDIR0", sload="BIDIR1", sdo="BIDIR2", sdi="BIDIR3"):
        self.p = [pad_of(x) for x in (sclock, sload, sdo, sdi)]
        self.prev = None
        self.samples: List[Tuple[int, int, int, int]] = []
        self.rises: List[int] = []
        self.falls: List[int] = []
        self.changes: List[Tuple[int, int]] = []    # (cycle, line 1..3)
        self.high = 0                                # cycles all three held 1

    def drive(self, drive, cycle):
        pass

    def observe(self, lines):
        v = [lines.get(p) for p in self.p]
        c = lines.cycle
        if self.prev is not None:
            if v[0] and not self.prev[0]:
                self.rises.append(c)
            if self.prev[0] and not v[0]:
                self.falls.append(c)
                # the value latched at the fall: the lines before it
                self.samples.append((c, self.prev[1], self.prev[2], self.prev[3]))
            for i in (1, 2, 3):
                if v[i] != self.prev[i]:
                    self.changes.append((c, i))
        self.high = self.high + 1 if v[0] and v[1] and v[2] else 0
        self.prev = v

    def streams(self) -> List[Stream]:
        return parse(self.samples)

    def timing(self, lines=(1, 2, 3)):
        """``(min period, min high, min low, min set-up, min hold)`` in ns
        over the capture (set-up to the next fall, hold from the previous
        fall, for changes on ``lines`` after the first rise)."""
        import bisect
        r, f = self.rises, self.falls
        per = min(b - a for a, b in zip(r, r[1:]))
        high = min(f[j] - x for x in r
                   for j in [bisect.bisect_right(f, x)] if j < len(f))
        low = min(r[j] - x for x in f
                  for j in [bisect.bisect_right(r, x)] if j < len(r))
        su = ho = 1 << 30
        for c, i in self.changes:
            if i not in lines or c < r[0]:
                continue
            j = bisect.bisect_left(f, c)
            if j < len(f):
                su = min(su, f[j] - c)
            if j > 0:
                ho = min(ho, c - f[j - 1])
        return ns(per), ns(high), ns(low), ns(su), ns(ho)


class SgpioTarget(Model):
    """A backplane (target) model: latches SLoad and SDataOut at each SClock
    fall, finds stream starts as 7.3 says, keeps each whole stream in
    :attr:`streams` and its bits in :attr:`leds`, and drives SDataIn open
    drain from :attr:`ids` (one bit per stream position, missing positions
    released), changing it at the SClock rise (7.2). All three initiator
    lines at 1 for 64 ms turns the LEDs off (7.1)."""

    def __init__(self, sclock="BIDIR0", sload="BIDIR1", sdo="BIDIR2", sdi="BIDIR3",
                 ids: Optional[List[int]] = None):
        self.p = [pad_of(x) for x in (sclock, sload, sdo, sdi)]
        self.ids = list(ids or [])
        self.streams: List[Stream] = []
        self.leds: List[int] = []
        self.resets: List[int] = []
        self.prev = None
        self.zeros, self.cur, self.k = 0, None, None
        self.out = 1
        self.high = 0

    def drive(self, drive, cycle):
        if not self.out:
            drive.pull_low(self.p[3])

    def observe(self, lines):
        v = [lines.get(p) for p in self.p]
        if self.prev is not None:
            if v[0] and not self.prev[0] and self.k is not None:
                self.out = self.ids[self.k] if self.k < len(self.ids) else 1
            if self.prev[0] and not v[0]:
                sl, do = self.prev[1], self.prev[2]
                if self.cur is not None:
                    self.cur.append((lines.cycle, sl, do))
                    self.k += 1
                if sl and self.zeros >= START_ZEROS:
                    if self.cur:
                        b = self.cur
                        lb = sum(b[k][1] << k for k in range(4))
                        self.streams.append(Stream([x[2] for x in b], lb, [], b[0][0]))
                        self.leds = [x[2] for x in b]
                    self.cur, self.k = [], 0
                self.zeros = self.zeros + 1 if not sl else 0
        self.high = self.high + 1 if v[0] and v[1] and v[2] else 0
        if self.high == RESET_MS * CLOCK // 1000:
            self.leds = [0] * len(self.leds)
            self.resets.append(lines.cycle)
            self.cur, self.k, self.zeros, self.out = None, None, 0, 1
        self.prev = v


class SgpioInitiator(Model):
    """An initiator model: clocks the given streams (each ``(od bits,
    lbits)``) with SClock ``half`` clocks high and low, SLoad and SDataOut
    changing with the rise (7.2), SDataIn latched at the fall. Before the
    first stream it sends ``lead`` bits of SLoad 0 and one SLoad 1 (the end
    of a stream the target may not have seen whole). After the last stream
    it parks SClock low (7.2: present, not exchanging), or releases every
    line if ``release`` (7.2: not using the bus)."""

    def __init__(self, streams, half=228, sclock="BIDIR0", sload="BIDIR1",
                 sdo="BIDIR2", sdi="BIDIR3", lead=6, release=False, start=50):
        self.p = [pad_of(x) for x in (sclock, sload, sdo, sdi)]
        bits = [(0, 0)] * lead + [(1, 0)]
        for od, lb in streams:
            sl = sload_bits(len(od), lb)
            bits += list(zip(sl, od))
        self.bits, self.half, self.release, self.start = bits, half, release, start
        self.sampled: List[int] = []
        self.done = False
        self.lines = (1, 1, 1)

    def drive(self, drive, cycle):
        t = cycle - self.start
        if t < 0:
            return
        k, ph = divmod(t, 2 * self.half)
        if k >= len(self.bits):
            self.done = True
            if not self.release:
                drive.pull_low(self.p[0])
                drive.pull_low(self.p[1])
                drive.pull_low(self.p[2])
            return
        sl, do = self.bits[k]
        clk = 1 if ph < self.half else 0
        for pad, val in zip(self.p, (clk, sl, do)):
            if not val:
                drive.pull_low(pad)

    def observe(self, lines):
        t = lines.cycle - self.start
        if t >= 0 and t % (2 * self.half) == self.half - 1 \
                and t // (2 * self.half) < len(self.bits):
            self.sampled.append(lines.get(self.p[3]))

    def ids(self) -> List[int]:
        """SDataIn as latched at each fall, from bit 0 of the first stream."""
        return self.sampled[self.bits.index((1, 0)) + 1:]
