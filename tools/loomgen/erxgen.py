"""The receive line and the receiver's owner for the random co-simulation
(``docs/SEMANTICS.md`` 6.13, D-037 gate 3).

Written from IEEE 802.3 clauses 3, 7 and 14 (the frame, Manchester coding,
10BASE-T's line, TP_IDL and link pulses) and from SEMANTICS 6.13.1, 6.13.2,
6.13.4, 6.13.7 and 6.13.10 for the board, the sampler, the CSRs and the
limits; nothing here reads ``tools/loomsim`` or ``src/`` (METH-1).

The line
--------

A :class:`LinePlan` is a seeded, deterministic run of a 10BASE-T receive
pair as the board's comparators show it (6.13.1): ``RXD`` (``ui[0]``), the
data comparator, 1 while the pair is positive; ``RXC`` (``ui[1]``), the
squelch comparator, 1 while the pair carries signal, low for a few ns around
each zero crossing; and the delay line's taps ``RXD1..3`` (``ui[2]``,
``ui[3]``, ``ui[7]``), ``RXD`` delayed by ``d1 < d2 < d3``.

It is built in **line time**, nanoseconds against the receiver's 40 MHz
clock (25 ns, 6.13.1), whatever clock the simulation runs: the chip sees the
line only through its samples, so the plan gives, for every cycle ``k``, the
five pad values at the rising edge ``k + 1`` (rise) and at the falling edge
inside cycle ``k`` (fall). The harness drives the fall value at the
quarter-cycle point before the falling edge and the rise value at the one
after it (6.13.10, W-181 Q3), and passes both to the model.

Frames (clause 3, 7.2, 7.3): preamble ``1010...`` (56 bits less 0 .. 16
lost at the front, 6.13.7 "Preamble"), SFD ``10101011``, octets LSB first,
the FCS (clause 3.2.9: CRC-32 of the octets, complemented, ``x^31`` term
first), good or bad; truncated frames, odd bit counts (dribble), long
frames. Manchester (7.3.1.1): the first half of a cell is the complement of
the bit, the second half the bit, so a 1 crosses upward at mid-cell. After
the last bit, TP_IDL (14.3.1.2.1): the line positive for 250 .. 350 ns,
then idle (``RXD`` at either value: the comparator has no offset, 6.13.1).
Between frames: normal link pulses (14.2.1.1, one positive pulse about 100
ns wide), FLP bursts (28.2.1.1: 17 to 33 pulses, clock pulses 125 us apart
with data pulses between them) and comparator noise. The standard spaces
NLPs 16 +- 8 ms and FLP pulses 62.5 us; the co-simulation compresses those
gaps (``compress``), which only shortens idle time (6.13.7: link pulses
cannot start a frame at any spacing of 3 cells or more).

Jitter (6.13.7 "Jitter tolerance"): shapes ``uni`` (each crossing uniform in
+-J), ``two`` (each at +J or -J), ``dcd`` (rising crossings +J, falling -J),
``pat+``/``pat-`` (the preamble at one limit, the data ``uni``) and ``dtw``
(``two`` plus pulse-width distortion D, ``J + D`` within the limit); J up to
13.5 ns, the limit, and sometimes 14.0. The sender's rate is off by up to
+-200 ppm (sometimes +-500), and changes between runs of frames; the
receiver corner is a duty of 45, 50 or 55 % and taps within +-1 ns of
3.125, 6.25, 9.375 ns (6.13.1).
"""

from __future__ import annotations

import bisect
import random
from typing import Dict, List, Optional, Sequence, Tuple

#: The receiver's clock period (6.13.1: 40 MHz) and one bit time (7.3.2).
CLK_NS = 25.0
BT_NS = 100.0
#: 6.13.7: the measured jitter limit, and the largest J the source draws.
J_LIMIT_NS = 13.5
J_MAX_NS = 14.0
#: 6.13.7 "Preamble": the receiver may lose up to 16 of the 56 bits.
PREAMBLE_BITS = 56
MAX_LOST_BITS = 16
SFD_BITS = (1, 0, 1, 0, 1, 0, 1, 1)
#: 802.3 4.4.2 maxBasicFrameSize, as 6.13.6 uses it for LONG.
MAX_BASIC_OCTETS = 1518
#: Pad bits of ui_in: RXD, RXC, RXD1, RXD2, RXD3 (6.13.1).
UI_RXD, UI_RXC, UI_RXD1, UI_RXD2, UI_RXD3 = 0, 1, 2, 3, 7
LINE_BITS = (1 << UI_RXD) | (1 << UI_RXC) | (1 << UI_RXD1) | (1 << UI_RXD2) \
    | (1 << UI_RXD3)
#: Normal link pulse (14.2.1.1) and FLP (28.2.1.1) timing, standard values.
NLP_INTERVAL_NS = (8.0e6, 24.0e6)
LINK_PULSE_NS = 100.0
FLP_CLOCK_NS = (111.0e3, 139.0e3)
FLP_DATA_NS = (55.5e3, 69.5e3)
FLP_PULSES = (17, 33)

CRC_POLY = 0x04C11DB7

#: 6.13.10's long frames: octets after the SFD, FCS included (``2000+``:
#: 2000 to 2104).
LONG_KINDS = ("1518", "1518+drib", "1519", "2000+")
LONG_OCTETS = {"1518": 1518, "1518+drib": 1518, "1519": 1519, "2000+": 2104}


# ------------------------------------------------------------------ clause 3
def crc32_bits(bits: Sequence[int]) -> int:
    """Clause 3.2.9: the register preset to all ones, each bit in
    transmission order shifted in at ``x^31`` with the generator
    ``0x04C11DB7``; returns the register (not yet complemented)."""
    c = 0xFFFFFFFF
    for b in bits:
        fb = ((c >> 31) & 1) ^ (b & 1)
        c = ((c << 1) & 0xFFFFFFFF) ^ (CRC_POLY if fb else 0)
    return c


def octet_bits(octets: Sequence[int]) -> List[int]:
    """Clause 3.3: each octet least significant bit first."""
    return [(o >> i) & 1 for o in octets for i in range(8)]


def fcs_bits(octets: Sequence[int]) -> List[int]:
    """Clause 3.2.9: the complemented CRC, ``x^31`` coefficient first."""
    c = crc32_bits(octet_bits(octets)) ^ 0xFFFFFFFF
    return [(c >> (31 - i)) & 1 for i in range(32)]


def fcs_octets(octets: Sequence[int]) -> List[int]:
    """The four FCS octets as they appear on the wire (each sent LSB first)."""
    bits = fcs_bits(octets)
    return [sum(bits[8 * j + i] << i for i in range(8)) for j in range(4)]


def frame_bits(octets: Sequence[int], fcs: str = "good", lost: int = 0,
               dribble: int = 0, cut: Optional[int] = None,
               rng: Optional[random.Random] = None) -> List[int]:
    """The bits of one frame in transmission order (clause 7.2.3.2,
    3.2.1): ``56 - lost`` preamble bits, the SFD, the octets, the FCS
    (``good``, ``bad``: one bit flipped, or ``none``), ``dribble`` extra
    bits, and at most ``cut`` bits after the SFD if given."""
    if not 0 <= lost <= PREAMBLE_BITS:
        raise ValueError("lost must be 0..56")
    body = octet_bits(octets)
    if fcs != "none":
        f = fcs_bits(octets)
        if fcs == "bad":
            i = (rng or random).randrange(32)
            f[i] ^= 1
        body += f
    if dribble:
        r = rng or random
        body += [r.randrange(2) for _ in range(dribble)]
    if cut is not None:
        body = body[:cut]
    pre = [1 - (i % 2) for i in range(PREAMBLE_BITS)][lost:]
    return pre + list(SFD_BITS) + body


# ------------------------------------------------------------------ the line
class Wave:
    """A logic level against line time: ``init`` before the first change."""

    def __init__(self, init: int = 0):
        self.init = init & 1
        self.times: List[float] = []
        self.levels: List[int] = []

    @property
    def last(self) -> int:
        return self.levels[-1] if self.levels else self.init

    def set(self, t: float, level: int) -> None:
        """The level from ``t`` on; ``t`` never goes back in time."""
        level &= 1
        if self.times and t < self.times[-1]:
            raise ValueError("wave time went back: %.3f < %.3f" % (t, self.times[-1]))
        if level != self.last:
            self.times.append(t)
            self.levels.append(level)

    def at(self, t: float) -> int:
        i = bisect.bisect_right(self.times, t) - 1
        return self.levels[i] if i >= 0 else self.init

    def edges(self) -> List[Tuple[float, int]]:
        return list(zip(self.times, self.levels))


SHAPES = ("uni", "two", "dcd", "pat+", "pat-", "dtw")


class Sender:
    """One station's transmitter as the receiver sees it: its rate offset
    (ppm) and its line shape. ``mirror`` swaps the sign of the pulse-width
    distortion (W-166 MF-1's change of sender, 6.13.10)."""

    def __init__(self, ppm: float, shape: str, j: float, d: float = 0.0,
                 notch: float = 10.0):
        if shape not in SHAPES:
            raise ValueError("unknown shape %r" % shape)
        self.ppm, self.shape, self.j, self.d, self.notch = ppm, shape, j, d, notch
        self.bt = BT_NS / (1.0 + ppm * 1e-6)

    def mirror(self) -> "Sender":
        shape = {"pat+": "pat-", "pat-": "pat+"}.get(self.shape, self.shape)
        return Sender(self.ppm, shape, self.j, -self.d, self.notch)

    def shift(self, rng: random.Random, rising: bool, preamble: bool) -> float:
        """The jitter of one crossing (6.13.7's shapes)."""
        j, s = self.j, self.shape
        if s == "uni":
            return rng.uniform(-j, j)
        if s == "two":
            return j if rng.random() < 0.5 else -j
        if s == "dcd":
            return j if rising else -j
        if s in ("pat+", "pat-"):
            if preamble:
                return j if s == "pat+" else -j
            return rng.uniform(-j, j)
        # dtw: two-level jitter plus pulse-width distortion
        return (j if rng.random() < 0.5 else -j) + (self.d if rising else -self.d)

    def describe(self) -> str:
        return "%s J=%.2f D=%.2f %+.0fppm" % (self.shape, self.j, self.d, self.ppm)


class LineBuilder:
    """Builds ``RXD`` and ``RXC`` in line time, event after event."""

    def __init__(self, rng: random.Random, t0: float = 0.0, idle_level: int = 0):
        self.rng = rng
        self.t = t0
        self.rxd = Wave(idle_level)
        self.carrier: List[Tuple[float, float]] = []     # RXC high intervals
        self.notches: List[Tuple[float, float]] = []     # RXC low inside them
        self.events: List[Dict] = []

    # -------------------------------------------------------------- RXC
    def rxc(self) -> Wave:
        """``RXC``: high inside a carrier interval and outside every notch."""
        marks = []
        for a, b in self.carrier:
            marks += [(a, 0, 1), (b, 0, -1)]
        for a, b in self.notches:
            marks += [(a, 1, 1), (b, 1, -1)]
        marks.sort()
        on = notch = 0
        w = Wave(0)
        for t, kind, step in marks:
            if kind == 0:
                on += step
            else:
                notch += step
            w.set(t, 1 if on > 0 and notch == 0 else 0)
        return w

    # -------------------------------------------------------------- idle
    def idle(self, dur: float, noise: float = 0.0) -> None:
        """``dur`` ns of idle line; with ``noise`` > 0 the data comparator
        toggles on noise about every ``noise`` ns (the squelch stays shut)."""
        end = self.t + dur
        if noise > 0:
            t = self.t + self.rng.uniform(0, noise)
            while t < end:
                self.rxd.set(t, 1 - self.rxd.last)
                t += self.rng.uniform(0.3 * noise, 1.7 * noise)
        self.t = end

    def link_pulse(self, width: float = LINK_PULSE_NS, undershoot: bool = True) -> None:
        """14.2.1.1: one positive pulse; RXC sees it (6.13.1), and its
        undershoot may pull RXD low behind it."""
        t, rng = self.t, self.rng
        w = width * rng.uniform(0.6, 2.0) if width == LINK_PULSE_NS else width
        self.rxd.set(t, 1)
        self.carrier.append((t + rng.uniform(2.0, 8.0), t + w - rng.uniform(2.0, 8.0)))
        if undershoot and rng.random() < 0.7:
            self.rxd.set(t + w, 0)
        self.t = t + w + 60.0

    def flp_burst(self, clock_ns: float, data_ns: float, pulses: int,
                  bits: Optional[Sequence[int]] = None) -> None:
        """28.2.1.1: ``pulses`` clock pulses ``clock_ns`` apart, a data pulse
        ``data_ns`` after each clock pulse where the code word has a 1."""
        start = self.t
        for i in range(pulses):
            self.t = max(self.t, start + i * clock_ns)
            self.link_pulse()
            if bits is None or bits[i % len(bits)]:
                self.t = max(self.t, start + i * clock_ns + data_ns)
                self.link_pulse()
        self.events.append({"kind": "flp", "t0": start, "t1": self.t, "pulses": pulses})

    # -------------------------------------------------------------- frame
    def frame(self, sender: Sender, bits: Sequence[int], info: Dict,
              n_pre: int, end: str = "tpidl",
              glitches: Sequence[Tuple[int, float]] = ()) -> Dict:
        """One frame of ``bits`` (``n_pre`` of them preamble and SFD) from
        ``sender``, Manchester coded (7.3.1.1), starting now.

        ``end``: ``tpidl`` (14.3.1.2.1, positive 250 .. 350 ns after the last
        cell, then the squelch closes) or ``vanish`` (the signal stops after
        the last cell: RXD holds, RXC drops). ``glitches``: ``(bit, ns)``,
        the squelch drops for ``ns`` from the middle of bit ``bit`` while
        the data goes on (a weak signal, 6.13.1)."""
        rng, bt = self.rng, sender.bt
        # The first crossing may come up to J + D early; hold the frame
        # back so it never lands before the line's last event (a noise
        # toggle or link-pulse undershoot just before it).
        t0 = self.t
        if self.rxd.times:
            t0 = max(t0, self.rxd.times[-1] + abs(sender.j) + abs(sender.d) + 1.0)
        first_cross = None
        prev = self.rxd.last
        crossings = []
        for j, b in enumerate(bits):
            ts = t0 + j * bt
            pre = j < n_pre
            first_half = 1 - b
            if first_half != prev:                    # a boundary crossing
                crossings.append((ts + sender.shift(rng, first_half == 1, pre), first_half))
            crossings.append((ts + bt / 2 + sender.shift(rng, b == 1, pre), b))
            prev = b
        for t, level in crossings:
            self.rxd.set(t, level)
        first_cross = crossings[0][0] if crossings else t0
        t_last = t0 + len(bits) * bt                  # end of the last cell
        notch = sender.notch
        for t, _ in crossings:
            if notch > 0:
                w = rng.uniform(0.5, 1.0) * notch
                self.notches.append((t - w / 2, t + w / 2))
        if end == "tpidl":
            t_hi = t_last + rng.uniform(250.0, 350.0)
            if self.rxd.last == 0:
                self.rxd.set(t_last + sender.shift(rng, True, False), 1)
            t_off = t_hi
        else:
            t_off = t_last + rng.uniform(0.0, 0.25 * bt)
        self.carrier.append((first_cross + rng.uniform(0.0, 20.0), t_off))
        for bit, dur in glitches:
            a = t0 + (bit + 0.5) * bt
            self.notches.append((a, a + dur))
        self.t = t_off + 50.0
        ev = dict(info)
        ev.update({"kind": "frame", "t0": t0, "t_sfd": t0 + n_pre * bt,
                   "t_last": t_last, "t1": self.t, "end": end,
                   "nbits": len(bits) - n_pre, "glitches": list(glitches),
                   "sender": sender.describe()})
        self.events.append(ev)
        return ev


# ------------------------------------------------------------- the scenario
PAYLOADS = ("random", "random", "random", "bcast", "zeros46", "ones", "zeros",
            "fill55")


def payload(rng: random.Random, kind: str, n: int) -> List[int]:
    """6.13.10's payloads: random; destination ``FF`` x 6 then random; 14
    random octets then zeros; all ``FF``; all ``00``; ``0x55`` fill."""
    if kind == "bcast":
        return ([0xFF] * 6 + [rng.randrange(256) for _ in range(max(0, n - 6))])[:n]
    if kind == "zeros46":
        return ([rng.randrange(256) for _ in range(14)] + [0] * max(0, n - 14))[:n]
    if kind == "ones":
        return [0xFF] * n
    if kind == "zeros":
        return [0] * n
    if kind == "fill55":
        return [0x55] * n
    return [rng.randrange(256) for _ in range(n)]


#: 6.13.7's limits by mode and shape (J in ns, the measured figures):
#: ``OCT = 1``: +-13.5 ns uniform, two-level and pulse-width ("Jitter
#: tolerance"; 14.0 ns measured with no loss at gate 5 for these three),
#: ``pat`` 9.0 ns (the bound ``J <= (25 - q) / 2`` is 9.8 to 10.9 ns, measured
#: 9.0 / 9.5); ``OCT = 0``: +-6.5 ns uniform, +-4 ns every other shape.
J_LIMITS = {1: {"uni": 13.5, "two": 13.5, "dcd": 13.5, "dtw": 13.5,
                "pat+": 9.0, "pat-": 9.0},
            0: {"uni": 6.5, "two": 4.0, "dcd": 4.0, "dtw": 4.0,
                "pat+": 4.0, "pat-": 4.0}}


def random_sender(rng: random.Random, prev: Optional[Sender] = None,
                  oct_mode: int = 1) -> Sender:
    """A sender within the 6.13.7 limits of the receiver's mode
    (:data:`J_LIMITS`): +-200 ppm (sometimes 450 to 500, 6.13.10's RFRQ
    saturation line), a shape, J up to its limit (at ``OCT = 1`` sometimes
    14.0 ns for ``uni``/``two``/``dcd``), and the squelch notch around each
    crossing (0 to 27 ns, 6.13.1)."""
    if prev is not None and rng.random() < 0.25:
        return prev.mirror()
    if rng.random() < 0.08:
        ppm = rng.choice((-1, 1)) * rng.uniform(450.0, 500.0)
    else:
        ppm = rng.choice((-200.0, 200.0, 0.0)) if rng.random() < 0.3 \
            else rng.uniform(-200.0, 200.0)
    shape = rng.choice(SHAPES)
    lim = J_LIMITS[1 if oct_mode else 0][shape]
    d = 0.0
    if shape == "dtw":
        j = rng.choice((0.3, 0.45, 0.65)) * lim
        d = min(lim - j, rng.choice((0.5, 1.0, 1.5)) * j / 2) * rng.choice((-1, 1))
    else:
        j = rng.choice((0.0, 0.25 * lim, 0.5 * lim, 0.75 * lim, lim, lim))
        if oct_mode and shape in ("uni", "two", "dcd") and rng.random() < 0.1:
            j = J_MAX_NS
    return Sender(ppm, shape, j, d, notch=rng.uniform(0.0, 27.0))


class Corner:
    """The receiver's side (6.13.1): clock phase against the line, duty
    (``t_hi / 25 ns``) and the taps at the sampling flops."""

    def __init__(self, rng: random.Random):
        self.phase = rng.uniform(0.0, CLK_NS)
        self.duty = rng.choice((0.45, 0.50, 0.55, rng.uniform(0.45, 0.55)))
        nominal = (3.125, 6.25, 9.375)
        if rng.random() < 0.5:
            self.taps = tuple(n + rng.choice((-1.0, 0.0, 1.0)) for n in nominal)
        else:
            self.taps = tuple(n + rng.uniform(-1.0, 1.0) for n in nominal)

    @property
    def t_lo(self) -> float:
        return CLK_NS * (1.0 - self.duty)

    def to_obj(self) -> Dict:
        return {"phase": self.phase, "duty": self.duty, "taps": list(self.taps)}


class LinePlan:
    """A seeded receive line for ``cycles`` cycles (module docstring).

    ``rise(k)`` and ``fall(k)`` are the ``ui_in`` line bits (``LINE_BITS``)
    at the rising edge that ends cycle ``k`` and at the falling edge inside
    it. ``events`` lists what was sent, with ``c0``/``c1`` the cycles it
    spans, for the coverage report."""

    VERSION = 2

    def __init__(self, seed: int, cycles: int, compress: float = 1e-3,
                 flp_compress: float = 0.02, long_ok: Optional[bool] = None,
                 oct_mode: int = 1):
        self.seed, self.cycles = int(seed), int(cycles)
        #: The receiver mode the line is drawn for (6.13.7 limits by mode).
        self.oct = 1 if oct_mode else 0
        self.compress, self.flp_compress = compress, flp_compress
        self.long_ok = (cycles >= 60000) if long_ok is None else bool(long_ok)
        rng = random.Random("erxline|%d|%d|%r|%r|%d|%d" % (
            self.seed, self.cycles, compress, flp_compress, int(self.long_ok),
            self.oct))
        self.corner = Corner(rng)
        self._build(rng)
        self._rise: Optional[bytearray] = None
        self._fall: Optional[bytearray] = None

    # ----------------------------------------------------------- schedule
    def _build(self, rng: random.Random) -> None:
        end = (self.cycles + 16) * CLK_NS + self.corner.phase
        b = LineBuilder(rng, idle_level=rng.randrange(2))
        b.idle(rng.uniform(3000.0, 12000.0), noise=rng.choice((0.0, 0.0, 150.0)))
        sender = random_sender(rng, oct_mode=self.oct)
        self.senders = [sender.describe()]
        # Long frames (6.13.10 LONG bins): the four kinds in an order turned by
        # the seed, as many as fit.
        longs = list(LONG_KINDS[self.seed % 4:] + LONG_KINDS[:self.seed % 4]) \
            if self.long_ok else []
        while b.t < end:
            roll = rng.random()
            if roll < 0.07:
                sender = random_sender(rng, sender, self.oct)
                self.senders.append(sender.describe())
                b.events.append({"kind": "sender", "t0": b.t, "t1": b.t,
                                 "sender": sender.describe()})
            elif roll < 0.15:
                gap = rng.uniform(*NLP_INTERVAL_NS) * self.compress
                b.events.append({"kind": "nlp", "t0": b.t, "t1": b.t + 160.0})
                b.link_pulse()
                b.idle(gap, noise=rng.choice((0.0, 0.0, 200.0)))
            elif roll < 0.19:
                fc = rng.uniform(*FLP_CLOCK_NS) * self.flp_compress
                fd = rng.uniform(*FLP_DATA_NS) * self.flp_compress
                bits = [rng.randrange(2) for _ in range(16)]
                b.flp_burst(fc, fd, rng.randint(*FLP_PULSES) // 2 + 1, bits)
                b.idle(rng.uniform(*NLP_INTERVAL_NS) * self.compress)
            elif roll < 0.25:
                b.events.append({"kind": "noise", "t0": b.t})
                b.idle(rng.uniform(500.0, 6000.0), noise=rng.uniform(20.0, 400.0))
                b.events[-1]["t1"] = b.t
            else:
                long_now = ""
                if longs and rng.random() < 0.6 and end - b.t > \
                        (LONG_OCTETS[longs[0]] + 40) * 8 * sender.bt + 20000.0:
                    long_now = longs.pop(0)
                self._frame(rng, b, sender, long_now)
                b.idle(rng.choice((rng.uniform(400.0, 3000.0),
                                   rng.uniform(3000.0, 12000.0),
                                   9600.0 + rng.uniform(0.0, 600.0))),
                       noise=rng.choice((0.0, 0.0, 0.0, 300.0)))
        self.rxd = b.rxd
        self.rxc_wave = b.rxc()
        self.events = b.events
        for ev in self.events:
            ev["c0"] = self.cycle_of(ev["t0"])
            ev["c1"] = self.cycle_of(ev.get("t1", ev["t0"]))
            for key in ("t_sfd", "t_last"):
                if key in ev:
                    ev["c" + key[1:]] = self.cycle_of(ev[key])

    def cycle_of(self, t: float) -> int:
        """The cycle whose closing rising edge first samples line time ``t``."""
        return max(0, int((t - self.corner.phase) // CLK_NS))

    def _frame(self, rng: random.Random, b: LineBuilder, sender: Sender,
               long_now: str) -> None:
        kind = rng.choice(PAYLOADS)
        fcs = rng.choices(("good", "bad", "none"), (8, 1, 1))[0]
        dribble = rng.randint(1, 7) if rng.random() < 0.15 else 0
        label = long_now
        if long_now:
            n = LONG_OCTETS[label] - 4 if label != "2000+" else rng.randint(1996, 2100)
            fcs, dribble = "good", (rng.randint(1, 7) if label == "1518+drib" else 0)
        else:
            n = rng.choices((60, rng.randint(46, 100), rng.randint(1, 45),
                             rng.randint(0, 3)), (8, 6, 2, 1))[0]
        lost = rng.choice((0, 0, MAX_LOST_BITS, MAX_LOST_BITS, 9,
                           rng.randint(1, MAX_LOST_BITS - 1)))
        octets = payload(rng, kind, n)
        body = 8 * n + (32 if fcs != "none" else 0) + dribble
        cut = rng.randrange(1, body) if (body > 1 and not long_now
                                         and rng.random() < 0.1) else None
        bits = frame_bits(octets, fcs=fcs, lost=lost, dribble=dribble, cut=cut, rng=rng)
        n_pre = PREAMBLE_BITS - lost + len(SFD_BITS)
        end = "tpidl" if rng.random() < 0.85 else "vanish"
        glitches = []
        if rng.random() < 0.12 and len(bits) > n_pre + 2:
            at = rng.randrange(n_pre // 2, len(bits) - 1)
            dur = rng.choice((rng.uniform(20.0, 190.0), rng.uniform(250.0, 1500.0)))
            glitches.append((at, dur))
        info = {"payload": kind, "octets": n, "fcs": fcs, "lost": lost,
                "dribble": dribble, "cut": cut, "long": label,
                "body_bits": len(bits) - n_pre}
        b.frame(sender, bits, info, n_pre, end=end, glitches=glitches)

    # ----------------------------------------------------------- sampling
    def _sample(self) -> None:
        n = self.cycles + 8
        rise, fall = bytearray(n), bytearray(n)
        c = self.corner
        d1, d2, d3 = c.taps
        rxd, rxc = self.rxd.at, self.rxc_wave.at
        prev_rxc = 0
        for k in range(n):
            tr = (k + 1) * CLK_NS + c.phase              # rising edge k + 1
            tf = tr - c.t_lo                             # the falling edge in cycle k
            r = rxd(tr) | rxd(tr - d1) << UI_RXD1 | rxd(tr - d2) << UI_RXD2 \
                | rxd(tr - d3) << UI_RXD3 | rxc(tr) << UI_RXC
            f = rxd(tf) | rxd(tf - d1) << UI_RXD1 | rxd(tf - d2) << UI_RXD2 \
                | rxd(tf - d3) << UI_RXD3 | prev_rxc << UI_RXC
            rise[k], fall[k] = r, f
            prev_rxc = (r >> UI_RXC) & 1
        self._rise, self._fall = rise, fall

    def rise(self, k: int) -> int:
        """Line bits of ``ui_in`` held at the rising edge ``k + 1``."""
        if self._rise is None:
            self._sample()
        return self._rise[k] if 0 <= k < len(self._rise) else self._rise[-1]

    def fall(self, k: int) -> int:
        """Line bits of ``ui_in`` at the falling edge inside cycle ``k``.
        RXC is not sampled there (6.13.2): it holds its previous value, so
        the harness changes it only at the quarter point after the fall."""
        if self._fall is None:
            self._sample()
        return self._fall[k] if 0 <= k < len(self._fall) else self._fall[-1]

    # ----------------------------------------------------------- storage
    def to_obj(self) -> Dict:
        return {"version": self.VERSION, "seed": self.seed, "cycles": self.cycles,
                "compress": self.compress, "flp_compress": self.flp_compress,
                "long_ok": self.long_ok, "oct": self.oct}

    @staticmethod
    def from_obj(obj: Dict) -> "LinePlan":
        if int(obj.get("version", 1)) != LinePlan.VERSION:
            raise ValueError("line plan version %r" % obj.get("version"))
        return LinePlan(int(obj["seed"]), int(obj["cycles"]),
                        float(obj["compress"]), float(obj["flp_compress"]),
                        bool(obj["long_ok"]), int(obj.get("oct", 1)))

    def summary(self) -> str:
        frames = [e for e in self.events if e["kind"] == "frame"]
        return ("line seed %d: %d frames, %d NLP, %d FLP, senders %s, corner duty "
                "%.3f taps %s" % (self.seed, len(frames),
                                  sum(e["kind"] == "nlp" for e in self.events),
                                  sum(e["kind"] == "flp" for e in self.events),
                                  "; ".join(self.senders), self.corner.duty,
                                  ",".join("%.2f" % t for t in self.corner.taps)))


# ------------------------------------------------------------ the programs
#: The receiver's status pins (6.13.4): RRDY and REND.
PIN_RRDY, PIN_REND = 15, 22
#: ERX_CTRL bits (6.13.4).
CTRL_REN, CTRL_OCT, CTRL_NOCD, CTRL_FLUSH, CTRL_FOFF = 1, 2, 4, 8, 16
#: ERX_STAT write values: bits 10:8 clear FALSC, ELOST, OVFL; the rest is
#: ignored.
STAT_VALUES = (0x700, 0x700, 0x100, 0x200, 0x400, 0x7FF, 0x0FF, 0x000, 0x300)


def ctrl_value(rng: random.Random, enable: Optional[bool] = None,
               oct_mode: int = 1, keep_mode: bool = False) -> int:
    """A random ``ERX_CTRL`` write: mostly enabled; both modes; ``NOCD``,
    ``FOFF`` and ``FLUSH`` sometimes; now and then bits 15:5 set (not
    stored)."""
    ren = (rng.random() < 0.85) if enable is None else enable
    # The mode the line was drawn for (6.13.7 limits), changed now and then
    # (the OCT change bins).
    keep = keep_mode or rng.random() < 0.92
    v = (CTRL_REN if ren else 0) | (CTRL_OCT if bool(oct_mode) == keep else 0)
    if rng.random() < 0.4:
        v |= CTRL_NOCD
    if rng.random() < 0.15:
        v |= CTRL_FOFF
    if rng.random() < 0.15:
        v |= CTRL_FLUSH
    if rng.random() < 0.12:
        v |= rng.randrange(1, 1 << 11) << 5
    return v


def enable_block(b) -> List:
    """The owner's first write: the receiver on, in a random mode."""
    return b.load_scratch(ctrl_value(b.rng, enable=True, oct_mode=b.erx_oct, keep_mode=True)) + [
        b.enc("CSRW", csr=b.csr["ERX_CTRL"], ra=7)]


def drain_block(b, pops: Optional[int] = None) -> List:
    """Drain the data words, then the end word: guarded pops, unrolled (the
    generator allows no backward JP, so every loop is bounded)."""
    data = b.csr["ERX_DATA"]
    words = []
    for _ in range(pops or b.rng.randint(2, 4)):
        words += [b.enc("JP", pin=PIN_RRDY, val=0, rel=1),
                  b.enc("CSRR", rd=b.reg(), csr=data)]
    return words + [b.enc("JP", pin=PIN_REND, val=0, rel=1),
                    b.enc("CSRR", rd=b.reg(), csr=data)]


def disrupt_block(b) -> List:
    """An unguarded ``ERX_CTRL`` write for a "disrupt" seed: whatever phase
    the receiver is in (6.13.6: in ``Q_DATA`` it ends the frame, CAUSE 2),
    with ``FLUSH``, ``FOFF``, a change of ``OCT`` or off-drain-on often."""
    rng, csr = b.rng, b.csr

    def write(value):
        return b.load_scratch(value) + [b.enc("CSRW", csr=csr["ERX_CTRL"], ra=7)]

    v = ctrl_value(rng, True, oct_mode=b.erx_oct)
    roll = rng.random()
    if roll < 0.2:
        return write(v & ~CTRL_REN) + drain_block(b, 2) + write(v)
    if roll < 0.4:
        v |= CTRL_FLUSH
    elif roll < 0.55:
        v |= CTRL_FOFF
    elif roll < 0.7:
        v ^= CTRL_OCT
    return write(v)


def owner_block(b) -> List:
    """One piece of the owner's loop (6.13.7 "Pace"): drain loops guarded by
    pins 15 and 22, guarded single pops, raw pops (some on an empty FIFO),
    paced ``WAITP``s, status reads and clears, and now and then an
    ``ERX_CTRL`` write (restart, ``FLUSH``, a mode change, a disable)."""
    rng, csr = b.rng, b.csr
    data = csr["ERX_DATA"]
    if getattr(b, "erx_disrupt", False) and rng.random() < 0.125:
        return disrupt_block(b)
    roll = rng.random()
    if roll < 0.30:
        return drain_block(b)
    if roll < 0.42:                     # one guarded pop
        pin = rng.choice((PIN_RRDY, PIN_REND))
        return [b.enc("JP", pin=pin, val=0, rel=1), b.enc("CSRR", rd=b.reg(), csr=data)]
    if roll < 0.50:                     # raw pops, empty or not
        return [b.enc("CSRR", rd=b.reg(), csr=data) for _ in range(rng.randint(1, 3))]
    if roll < 0.62:                     # paced on a status pin, with a timeout
        pin = rng.choice((PIN_RRDY, PIN_REND, PIN_REND))
        return [b.enc("SETD", imm=rng.choice((8, 16, 32, 64))),
                b.enc("WAITP", pin=pin, val=1, tmo=1),
                b.enc("JP", pin=pin, val=0, rel=1),
                b.enc("CSRR", rd=b.reg(), csr=data)]
    if roll < 0.78:
        return [b.enc("CSRR", rd=b.reg(), csr=csr["ERX_STAT"])]
    if roll < 0.88:
        return b.load_scratch(rng.choice(STAT_VALUES)) + [
            b.enc("CSRW", csr=csr["ERX_STAT"], ra=7)]
    if roll < 0.94:
        return [b.enc("CSRR", rd=b.reg(), csr=csr["ERX_CTRL"])]
    # An ERX_CTRL write restarts the receiver and ends a frame in Q_DATA
    # (6.13.6), and the owner runs about a hundred blocks a frame: almost
    # every write is therefore guarded, made only while an end word is at the
    # head (the receiver is then in Q_E2 or in Q_HUNT's hold-off), and about
    # one block in 300 writes unguarded (CAUSE 2, writes in Q_DATA, Q_SFD).
    def ctrl_write(enable):
        return b.load_scratch(ctrl_value(rng, enable, oct_mode=b.erx_oct)) + [
            b.enc("CSRW", csr=csr["ERX_CTRL"], ra=7)]

    if roll < 0.997 and rng.random() < 0.2:
        # Off, drain with REN = 0 (6.13.6), on again: a guarded write never
        # leaves the receiver off, or nothing would ever turn it back on.
        write = ctrl_write(False) + drain_block(b, 2) + ctrl_write(True)
    else:
        write = ctrl_write(True if roll < 0.997 else None)
    if roll < 0.997:
        return [b.enc("SETD", imm=rng.choice((16, 32, 64))),
                b.enc("WAITP", pin=PIN_REND, val=1, tmo=1),
                b.enc("JP", pin=PIN_REND, val=0, rel=len(write))] + write
    return write


def observer_block(b) -> List:
    """A read by a thread that does not own the receiver: ``ERX_STAT``,
    ``ERX_CTRL``, ``IN`` over indices 15 and 22, ``JP`` and timed ``WAITP``
    on them. Never ``ERX_DATA`` (it pops, 6.13.4) and never a write."""
    rng, csr = b.rng, b.csr
    roll = rng.random()
    if roll < 0.3:
        return [b.enc("CSRR", rd=b.reg(), csr=csr["ERX_STAT"])]
    if roll < 0.4:
        return [b.enc("CSRR", rd=b.reg(), csr=csr["ERX_CTRL"])]
    if roll < 0.6:
        base, count = rng.choice(((15, 8), (15, 1), (22, 1), (8, 16), (14, 9)))
        return b.load_scratch(base | count << 5) + [
            b.enc("CSRW", csr=csr["INGRP"], ra=7), b.enc("IN", rd=b.reg())]
    if roll < 0.8:
        return [b.fixup("rel6", "JP", "fwd", pin=rng.choice((PIN_RRDY, PIN_REND)),
                        val=rng.randrange(2))]
    return [b.enc("SETD", imm=rng.choice((2, 4, 8, 16, 32))),
            b.enc("WAITP", pin=rng.choice((PIN_RRDY, PIN_REND)),
                  val=rng.randrange(2), tmo=1)]
