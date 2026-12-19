"""SAE J1850 PWM reference model for firmware/j1850_pwm.loom.

Written from the protocol as public secondary sources describe it, never
from the firmware. SAE J1850 itself is not free and was not read; every
figure below is SECONDARY (read 2026-12-18):

* The avrobdii J1850 PWM driver (github.com/rookie/avrobdii,
  ``code/J1850.c``): lines 48-57, the bit time 24 us and the parameters
  TP1 = 8 us (a 1's active pulse), TP2 = 16 us (a 0's), TP3 = 24 us (the
  bit), TP4 = 48 us (SOF and EOD), TP5 = 72 us (EOF), TP7 = 32 us (SOF's
  active part), 96 us to idle; lines 225-247, its receiver: a pulse 7 to
  19.5 us long is a bit, a 1 if it is at most 12 us, and a SOF's active
  part is 30 to 33 us (:data:`RX_BIT`, :data:`RX_ONE_MAX`, :data:`RX_SOF`).
* OnBoardDiagnostics.com, "OBD-II Network Standards", J1850 PWM section:
  41.6 kbit/s, two-wire differential, BUS+ high and BUS- low when active;
  a 1 active for 8 us and a 0 for 16 us of a 24 us bit; up to 12 message
  bytes. It gives the SOF as "active for 48 us", which disagrees with
  avrobdii's 32 us active part of a 48 us SOF; the model follows avrobdii.
* The ELM320 data sheet (Elm Electronics, the PWM OBD interpreter): page 2,
  pin 7, one active-low bus output whose complement the board makes for
  the other line; page 5, AR and SR: responses are acknowledged with an
  IFR when they are sent to the node's receive address (for functional
  addressing, the second header byte plus one), and the default header
  61 6A F1.
* Intel, "Implementing the J1850 Protocol" (D. J. Oliver): the header's
  K bit (bit 3 of the first byte, 0 = IFR required) and the IFR types
  (type 1: one byte from one responder).
* The CRC is J1850's CRC-8, shared with VPW: :mod:`tools.protomodels.j1850`
  (polynomial x^8 + x^4 + x^3 + x^2 + 1, preset all ones, sent inverted,
  residue 0xC4).

UNCHECKED (from memory, no open source read): the transmit tolerances in
:data:`TX_WIN` (each nominal +-1 us); that the first IFR bit rises TP4 =
48 us after the last data bit's rise (no normalization bit in PWM); that
the IFR byte is the responder's physical address; and IFS = 96 us after
the last rise (avrobdii's "idle" time).

Time here is in clocks, from microseconds through ``us`` (clocks per
microsecond): 45.45 at the signed-off clock.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from tools.protomodels.bench import Drive, Lines, Model, PinSpec, pad_of
from tools.protomodels.j1850 import CRC_RESIDUE, crc8, residue, with_crc

__all__ = ["crc8", "residue", "with_crc"]

US_45 = 45.45                               # clocks per us at 45.45 MHz
TICK_INT, TICK_FRAC = 22, 186               # the firmware's 0.5 us tick there

# Transmit windows, microseconds (min, nominal, max). Nominals: avrobdii
# lines 48-57; the +-1 us tolerances are UNCHECKED.
ONE, ZERO, BIT, SOF_ACT, SOF, IFR_GAP = "one", "zero", "bit", "sof_act", "sof", "ifr_gap"
TX_WIN = {ONE: (7.0, 8.0, 9.0), ZERO: (15.0, 16.0, 17.0),
          BIT: (23.0, 24.0, 25.0), SOF_ACT: (31.0, 32.0, 33.0),
          SOF: (47.0, 48.0, 49.0), IFR_GAP: (47.0, 48.0, 49.0)}
EOF_US = 72.0                               # TP5: no rise this long after the last
IFS_US = 96.0                               # avrobdii's idle time, after the last rise
# Receive windows (avrobdii lines 225-247).
RX_BIT = (7.0, 19.5)                        # an active pulse that is a bit
RX_ONE_MAX = 12.0                           # a 1 up to this
RX_SOF = (30.0, 33.0)                       # SOF's active part
EOD_US = 36.0                               # rise-to-rise gap past a bit: EOD (mid of 24..48)


def nominal(name: str) -> float:
    return TX_WIN[name][1]


def bits_of(data: Sequence[int]) -> List[int]:
    """The bits of ``data``, most significant first."""
    return [(b >> (7 - i)) & 1 for b in data for i in range(8)]


def pulses(data: Sequence[int], one: float = 8.0, zero: float = 16.0,
           bit: float = 24.0) -> List[Tuple[float, float]]:
    """``(active, period)`` in microseconds for the bits of ``data``."""
    return [(one if b else zero, bit) for b in bits_of(data)]


def frame_pulses(data: Sequence[int], sof: Tuple[float, float] = (32.0, 48.0),
                 **kw) -> List[Tuple[float, float]]:
    """SOF then the bits of ``data`` (CRC already in it)."""
    return [sof] + pulses(data, **kw)


# ------------------------------------------------------------------ decoder
@dataclass
class Frame:
    """A frame as the bus carried it: every pulse ``(rise, fall)`` in clocks
    from SOF on, the bytes before EOD (``data``, CRC included), the IFR
    bytes, and the index of the IFR's first pulse (None without one)."""

    start: int
    pulses: List[Tuple[int, int]] = field(default_factory=list)
    data: List[int] = field(default_factory=list)
    ifr: List[int] = field(default_factory=list)
    ifr_at: Optional[int] = None
    errors: List[str] = field(default_factory=list)
    nbits: int = 0
    acc: int = 0

    def crc_ok(self) -> bool:
        return len(self.data) >= 2 and residue(self.data) == CRC_RESIDUE


class PwmDecoder:
    """Clocked with the bus level every cycle; collects :attr:`frames`.

    A pulse whose active part is in SOF's receive window (avrobdii, 30 to
    33 us) opens a frame. Each later pulse whose rise comes less than
    :data:`EOD_US` after the previous rise is a bit: a 1 if its active part
    is at most 12 us, else a 0, and it must be 7 to 19.5 us long. A later
    rise after EOD starts the IFR. No rise for :data:`EOF_US` after the last
    one closes the frame (EOF)."""

    def __init__(self, us: float) -> None:
        self.us = us
        self.level = 0
        self.rise = -10 ** 9                # the last rising edge
        self.fall = -10 ** 9
        self.frames: List[Frame] = []
        self.open: Optional[Frame] = None

    def clock(self, level: int, cycle: int) -> None:
        if level and not self.level:
            self.rise = cycle
        elif self.level and not level:
            self.fall = cycle
            self._pulse(self.rise, cycle)
        elif (self.open is not None and not level
              and cycle - self.rise > EOF_US * self.us):
            self.frames.append(self.open)
            self.open = None
        self.level = level

    def _pulse(self, rise: int, fall: int) -> None:
        us = self.us
        width = (fall - rise) / us
        f = self.open
        if f is None:
            if RX_SOF[0] <= width <= RX_SOF[1]:
                self.open = Frame(rise, [(rise, fall)])
            return
        gap = (rise - f.pulses[-1][0]) / us
        f.pulses.append((rise, fall))
        if len(f.pulses) == 2:              # the first bit, 48 us after SOF
            if not EOD_US <= gap <= 60.0:
                f.errors.append("first bit %.1f us after SOF" % gap)
        elif gap >= EOD_US:
            if f.ifr_at is not None:
                f.errors.append("rise %.1f us after the last" % gap)
                return
            if f.nbits:
                f.errors.append("EOD after %d bits of a byte" % f.nbits)
            f.ifr_at = len(f.pulses) - 1
            f.nbits = f.acc = 0
        if not RX_BIT[0] <= width <= RX_BIT[1]:
            f.errors.append("pulse %d: %.2f us" % (len(f.pulses) - 1, width))
        f.acc = (f.acc << 1) | int(width <= RX_ONE_MAX)
        f.nbits += 1
        if f.nbits == 8:
            (f.data if f.ifr_at is None else f.ifr).append(f.acc)
            f.acc = f.nbits = 0

    def all_frames(self) -> List[Frame]:
        return self.frames + ([self.open] if self.open is not None else [])


# ------------------------------------------------------------------ checks
def _win(name: str, t: float, lo: float, hi: float) -> List[str]:
    return [] if lo <= t <= hi else ["%s %.2f us outside %s..%s" % (name, t, lo, hi)]


def check_tx(frame: Frame, us: float) -> List[str]:
    """Every pulse of ``frame`` against the transmit windows: SOF's active
    part and its rise-to-rise time, each bit's active part by its value and
    its rise-to-rise time to the next bit of the same field, and the gap
    from the last data bit's rise to the IFR's first. Empty if all pass."""
    out = list(frame.errors)
    p = frame.pulses
    end = frame.ifr_at if frame.ifr_at is not None else len(p)
    for i, (r, f) in enumerate(p):
        act = (f - r) / us
        nxt = p[i + 1][0] if i + 1 < len(p) else None
        if i == 0:
            out += _win("SOF active", act, *TX_WIN[SOF_ACT][::2])
            if nxt is not None:
                out += _win("SOF", (nxt - r) / us, *TX_WIN[SOF][::2])
            continue
        cls = ONE if act <= RX_ONE_MAX else ZERO
        out += _win("bit %d (%s)" % (i, cls), act, *TX_WIN[cls][::2])
        if nxt is None:
            continue
        if i + 1 == end:
            out += _win("IFR gap", (nxt - r) / us, *TX_WIN[IFR_GAP][::2])
        else:
            out += _win("bit %d period" % i, (nxt - r) / us, *TX_WIN[BIT][::2])
    return out


# ------------------------------------------------------------------ devices
class PwmNode:
    """A model node on the bus. :meth:`send` queues a transmission, a list
    of ``(active, period)`` pulses in microseconds (:func:`frame_pulses`),
    driven open loop from the first cycle at which the bus has been passive
    for IFS since its last rise, or from ``at``, or (``join``) from the
    cycle after the next rise that follows 50 us or more of passive bus
    (another node's SOF: the two then send together and arbitrate; this
    node does not itself drop out, so the tests give it the winning
    header). With ``target`` it answers a frame whose second byte is
    ``target``, whose CRC is good and whose K bit is 0 with the one-byte
    IFR ``ifr_byte``, its first rise 48 us after the last data bit's."""

    def __init__(self, us: float, target: Optional[int] = None,
                 ifr_byte: int = 0) -> None:
        self.us = us
        self.target, self.ifr_byte = target, ifr_byte
        self.decoder = PwmDecoder(us)
        self.queue: List[Tuple[List[Tuple[float, float]], Optional[int], bool]] = []
        self.sent: List[int] = []           # start cycles of what it sent
        self.answered: List[int] = []       # first IFR rises
        self.level = 0
        self._active: List[Tuple[float, float]] = []
        self._end = 0.0
        self._answered_frame: Optional[Frame] = None

    def send(self, plist: Sequence[Tuple[float, float]], at: Optional[int] = None,
             join: bool = False) -> None:
        self.queue.append((list(plist), at, join))

    def _plan(self, plist, t0: float) -> None:
        t = t0
        for act, period in plist:
            self._active.append((t, t + act * self.us))
            t += period * self.us
        self._end = t

    def clock(self, level: int, cycle: int) -> None:
        d = self.decoder
        prev_fall = d.fall
        was = d.level
        d.clock(level, cycle)
        us = self.us
        if cycle >= self._end and self.queue:
            plist, at, join = self.queue[0]
            go = False
            if at is not None:
                go = cycle >= at
            elif join:
                go = (level and not was and cycle - prev_fall >= 50 * us)
            else:
                go = not level and cycle - d.rise >= IFS_US * us
            if go:
                self.queue.pop(0)
                self.sent.append(cycle + 1)
                self._plan(plist, cycle + 1)
        f = d.open
        if (self.target is not None and f is not None and f is not self._answered_frame
                and f.ifr_at is None and not level and len(f.pulses) > 1
                and cycle - d.rise >= EOD_US * us):
            self._answered_frame = f
            k = (f.data[0] >> 3) & 1 if f.data else 1
            if (len(f.data) >= 3 and f.nbits == 0 and f.data[1] == self.target
                    and k == 0 and f.crc_ok()):
                t0 = d.rise + nominal(IFR_GAP) * us
                self.answered.append(int(t0))
                self._plan(pulses([self.ifr_byte]), t0)
        nxt = cycle + 1
        self._active = [p for p in self._active if p[1] > nxt]
        self.level = 1 if any(a <= nxt < b for a, b in self._active) else 0


class PwmBus(Model):
    """The J1850 PWM pair on the bench, at logic level: a wired OR, active
    (1) dominant.

    ``pairs`` are the chip's ``(BUS+, BUS-)`` OUT pins, one pair per node;
    every ``rx`` pin (a ``ui`` input) gets the bus level, as each
    transceiver's receive output would. The bus in cycle ``c`` is active if
    a chip BUS+ pin was 1 in cycle ``c - 1`` (the board wire's one clock) or
    a model node drives it. :attr:`decoder` decodes the bus;
    :attr:`edges` holds each BUS+ pin's own edges ``(cycle, value)``, and
    :attr:`not_complement` every cycle at which a pair's BUS- was not the
    complement of its BUS+."""

    def __init__(self, us: float, nodes: Iterable[PwmNode] = (),
                 pairs: Sequence[Tuple[PinSpec, PinSpec]] = (("OUT0", "OUT1"),),
                 rx: Sequence[PinSpec] = ("IN0",)) -> None:
        self.us = us
        self.nodes = list(nodes)
        self.pairs = [(pad_of(p), pad_of(m)) for p, m in pairs]
        self.rx = [pad_of(p) for p in rx]
        self.decoder = PwmDecoder(us)
        self.level = 0
        self.edges: Dict[Tuple[str, int], List[Tuple[int, int]]] = {
            p: [] for p, _ in self.pairs}
        self.not_complement: List[Tuple[int, Tuple[str, int]]] = []
        self._last = {p: 0 for p, _ in self.pairs}

    def add(self, node: PwmNode) -> PwmNode:
        self.nodes.append(node)
        return node

    def drive(self, drive: Drive, cycle: int) -> None:
        for pad in self.rx:
            drive.set(pad, self.level)

    def observe(self, lines: Lines) -> None:
        cycle = lines.cycle
        self.decoder.clock(self.level, cycle)
        for node in self.nodes:
            node.clock(self.level, cycle)
        chip = 0
        for plus, minus in self.pairs:
            v = lines.get(plus)
            if v != self._last[plus]:
                self.edges[plus].append((cycle, v))
                self._last[plus] = v
            if lines.get(minus) == v and len(self.not_complement) < 100:
                self.not_complement.append((cycle, plus))
            chip |= v
        self.level = int(bool(chip) or any(n.level for n in self.nodes))

    def frames(self) -> List[Frame]:
        return [f for f in self.decoder.all_frames() if len(f.pulses) > 1]

    def edges_of(self, pin: PinSpec) -> List[Tuple[int, int]]:
        return self.edges[pad_of(pin)]
