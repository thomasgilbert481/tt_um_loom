"""SSR Mode A/C reference model at baseband: the interrogation (P1, P2,
P3) and reply (F1, code pulses, X, F2, SPI) pulse trains as logic levels,
the transponder's accept and suppress rules, a reply decoder, the Gillham
(Mode C) altitude code, and bench models (a wire and an edge log).

Written from the sources below, never from ``firmware/modeac_xpdr.loom``
or ``firmware/modeac_rx.loom``. Read 2026-12-25:

* [KT76C] Honeywell BendixKing KT 76C installation manual, IM
  006-10545-0003 Rev 3 (May 2004), Table 1-1 "Technical
  Characteristics", pages 1-3 to 1-5 (read on manualslib.com, manual
  1067821, viewer pages 9 to 11). A product data sheet that states the
  transponder requirements the unit meets:
  - page 1-3: each reply pulse, F2 included, within +-0.10 us of its
    position from F1; any pulse within +-0.15 us of any other.
  - page 1-4: reply delay, P3 leading edge to F1 leading edge, 3.0 +-0.5
    us; jitter of the first reply pulse against P3 at most +-0.10 us;
    "All reply pulses and SPI pulses will be 0.45 usec +/- 0.10 usec";
    positions from F1 (us): C1 1.45, A1 2.90, C2 4.35, A2 5.8, C4 7.25,
    A4 8.70, B1 11.60, D1 13.05, B2 14.50, D2 15.95, B4 17.40, D4 18.85,
    F2 20.30, SPI 24.65; SPI +-0.10 us from F2; SPI not sent in Mode C
    replies.
  - page 1-5: side-lobe suppression: P2 at or above P1 and 2.0 +-0.15 us
    after it, at most 1 % of interrogations answered; P1 9 dB or more
    above P2 (or P2 = P1 at 1.3 or 2.7 us), at least 90 % answered. P1 to
    P3 within +-0.2 us of nominal answered; 1.0 us or more off nominal
    not answered. P1 and P3 of 0.7 to 0.9 us accepted.
* [WIKI-ATCRBS] Wikipedia, "Air traffic control radar beacon system"
  (read 2026-12-25): P1, P2, P3 each 0.8 us; P1 to P3 8.0 us for Mode
  3/A and 21 us for Mode C; P2 2 us after P1; the reply 3.0 us after the
  interrogation, 1.45 us slots with 0.45 us pulses, F1 to F2 20.3 us,
  pulse order "F1 C1 A1 C2 A2 C4 A4 X B1 D1 B2 D2 B4 D4 F2 SPI", SPI
  4.35 us after F2; the article quotes TSO C74c for suppression lasting
  35 +-10 us.
* [DUMP1090] flightaware/dump1090 (master, read 2026-12-25; the fetch gave
  no line numbers, so functions are named): ``demod_2400.c``,
  ``demodulate2400AC``: "F2 is 20.3us / 14 bit periods after F1", one bit
  period 1.45 us = 87 cycles of a 60 MHz clock, bit layout F1 at 0, code
  bits 1..13 in the order C1 A1 C2 A2 C4 A4 (X) B1 D1 B2 D2 B4 D4, F2 at
  14, SPI at 17, quiet positions 7 (X), 15, 16, 18, 19; ``mode_ac.c``,
  ``internalModeAToModeC``: the Gillham decoder ported below (input
  layout 00:A4:A2:A1:00:B4:B2:B1:00:C4:C2:C1:00:D4:D2:D1, result in
  units of 100 ft).
* [WIKI-GILLHAM] Wikipedia, "Gillham code" (read 2026-12-25): bits
  D2 D4 A1 A2 A4 B1 B2 B4 (500 ft reflected Gray code from -1000 ft) and
  C1 C2 C4 (100 ft, five states, mirrored by the parity of the 500 ft
  code); D1 always 0; table rows, used as checks:
  -1000 ft 000 000 000 010, -900 ft 000 000 000 110, 0 ft 000 000 011
  010, 100 ft 000 000 011 110, 500 ft 000 000 010 010, 1000 ft 000 000
  110 010 (bits D1 D2 D4 A1 A2 A4 B1 B2 B4 C1 C2 C4).

Not read: ICAO Annex 10 Volume IV, RTCA DO-181 and FAA Order 1010.51A
(not free, or refused to the fetch). Every figure above is from the
documents named; none is from memory. The "at baseband" reading is this
model's: a pulse present is a high level; side-lobe suppression compares
amplitudes, which a logic level cannot carry, so the bench's detector is
taken to pass a pulse at the P2 position only when it is at least as
strong as P1 (an SLS comparator referenced to P1). A weaker P2 is no
pulse at all.

The 12-bit code is written as the host and the pilot write it, four
octal digits ABCD: bits 11:9 A4 A2 A1, 8:6 B4 B2 B1, 5:3 C4 C2 C1, 2:0
D4 D2 D1 (squawk 7500 is 0o7500).
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

from tools.protomodels.adsb import Player  # noqa: F401  (re-exported for tests)
from tools.protomodels.bench import Drive, Lines, Model, PinSpec, pad_of

# ------------------------------------------------------------- constants
P_WIDTH_US = 0.8                # [WIKI-ATCRBS]; [KT76C] accepts 0.7..0.9
P2_AFTER_P1_US = 2.0            # [WIKI-ATCRBS]; [KT76C] 2.0 +-0.15
P3_AFTER_P1_US = {"A": 8.0, "C": 21.0}     # [WIKI-ATCRBS]
ACCEPT_TOL_US = 0.2             # [KT76C] p. 1-5: answered within +-0.2
REJECT_OFF_US = 1.0             # [KT76C] p. 1-5: not answered at >= 1.0
SUPPRESS_US = (25.0, 45.0)      # [WIKI-ATCRBS] quoting TSO C74c: 35 +-10
REPLY_DELAY_US = (2.5, 3.5)     # [KT76C] p. 1-4: 3.0 +-0.5
JITTER_US = 0.10                # [KT76C] p. 1-4: +-0.10
PULSE_US = 0.45                 # [KT76C], [WIKI-ATCRBS]
PULSE_TOL_US = 0.10             # [KT76C] p. 1-4
SLOT_US = 1.45                  # [KT76C] positions; [DUMP1090] 87 / 60 MHz
POS_TOL_US = 0.10               # [KT76C] p. 1-3, from F1 (SPI: from F2)
F2_POS, SPI_POS = 14, 17        # [DUMP1090]; [KT76C] 20.30 and 24.65 us
# positions 1..13 from F1: the code bit each carries ("X" the spare)
ORDER = ("C1", "A1", "C2", "A2", "C4", "A4", "X",
         "B1", "D1", "B2", "D2", "B4", "D4")    # [WIKI-ATCRBS], [DUMP1090]
BIT_OF = {"A4": 11, "A2": 10, "A1": 9, "B4": 8, "B2": 7, "B1": 6,
          "C4": 5, "C2": 4, "C1": 3, "D4": 2, "D2": 1, "D1": 0}

Pulses = List[Tuple[int, float]]        # (level, microseconds)


# ------------------------------------------------------------ the reply
def positions(code: int, x: int = 0, spi: bool = False) -> List[int]:
    """The reply's pulse positions (0 = F1, slots of 1.45 us)."""
    out = [0]
    for i, name in enumerate(ORDER, start=1):
        bit = x if name == "X" else (code >> BIT_OF[name]) & 1
        if bit:
            out.append(i)
    out.append(F2_POS)
    if spi:
        out.append(SPI_POS)
    return out


def reply_pulses(code: int, x: int = 0, spi: bool = False, *,
                 width_us: float = PULSE_US, lead_us: float = 2.0) -> Pulses:
    """The reply as (level, us) for a :class:`Player`: ``lead_us`` low,
    then the pulses at their positions, low after."""
    out: Pulses = [(0, lead_us)]
    t = 0.0
    for p in positions(code, x, spi):
        start = p * SLOT_US
        if start > t:
            out.append((0, start - t))
        out.append((1, width_us))
        t = start + width_us
    return out


def decode_pulses(starts_us: Sequence[float]) -> Optional[Dict[str, int]]:
    """A reply from its pulse start times (us, any origin): F1 is the
    first pulse; each later pulse is put in the nearest 1.45 us slot and
    must lie within +-0.10 us of it ([KT76C]); F2 must be present. Gives
    ``code`` (ABCD), ``x``, ``spi``; None if not a reply."""
    if not starts_us:
        return None
    f1 = starts_us[0]
    slots = set()
    for s in starts_us[1:]:
        k = round((s - f1) / SLOT_US)
        if abs(s - f1 - k * SLOT_US) > POS_TOL_US:
            return None
        slots.add(k)
    if F2_POS not in slots:
        return None
    code = 0
    for i, name in enumerate(ORDER, start=1):
        if i in slots and name != "X":
            code |= 1 << BIT_OF[name]
    return {"code": code, "x": int(7 in slots), "spi": int(SPI_POS in slots)}


# ------------------------------------------------------ the interrogation
def interrogation_pulses(mode: str = "A", *, p2: bool = False,
                         spacing_us: Optional[float] = None,
                         width_us: float = P_WIDTH_US,
                         lead_us: float = 2.0) -> Pulses:
    """P1, (P2 at 2.0 us when ``p2``: a P2 as strong as P1, see the module
    docstring), P3 at the mode's spacing or ``spacing_us``."""
    sp = P3_AFTER_P1_US[mode] if spacing_us is None else spacing_us
    starts = [0.0] + ([P2_AFTER_P1_US] if p2 else []) + [sp]
    out: Pulses = [(0, lead_us)]
    t = 0.0
    for s in starts:
        if s > t:
            out.append((0, s - t))
        out.append((1, width_us))
        t = s + width_us
    return out


def transponder_answers(spacing_us: float, p2: bool = False) -> Optional[str]:
    """[KT76C]'s rules as a reference: the mode a P1-P3 spacing is answered
    as ("A" or "C"), None if it must not be answered (suppressed, or 1.0
    us or more off both nominals). Spacings between 0.2 and 1.0 us off are
    the transponder's choice; this gives None there too, so a test of
    them must not use this function."""
    if p2:
        return None
    for mode, nom in P3_AFTER_P1_US.items():
        if abs(spacing_us - nom) <= ACCEPT_TOL_US + 1e-9:
            return mode
    return None


# --------------------------------------------------------- Gillham code
INVALID = None


def _to_dump1090(code: int) -> int:
    """ABCD octal to [DUMP1090]'s hex layout 0A 0B 0C 0D."""
    return ((code >> 9 & 7) << 12 | (code >> 6 & 7) << 8
            | (code >> 3 & 7) << 4 | (code & 7))


def gillham_to_altitude(code: int) -> Optional[int]:
    """Feet, or None: [DUMP1090] ``internalModeAToModeC``, line for line,
    on the ABCD code (a result in 100 ft units, times 100)."""
    m = _to_dump1090(code)
    if (m & 0xFFFF8889) != 0 or (m & 0x000000F0) == 0:
        return INVALID
    one = 0
    if m & 0x0010: one ^= 0x007   # noqa: E701  C1
    if m & 0x0020: one ^= 0x003   # noqa: E701  C2
    if m & 0x0040: one ^= 0x001   # noqa: E701  C4
    if (one & 5) == 5:
        one ^= 2
    if one > 5:
        return INVALID
    five = 0
    for bit, mask in ((0x0002, 0x0FF), (0x0004, 0x07F),     # D2 D4
                      (0x1000, 0x03F), (0x2000, 0x01F),     # A1 A2
                      (0x4000, 0x00F), (0x0100, 0x007),     # A4 B1
                      (0x0200, 0x003), (0x0400, 0x001)):    # B2 B4
        if m & bit:
            five ^= mask
    if five & 1:
        one = 6 - one
    return (five * 5 + one - 13) * 100


_ENC: Dict[int, int] = {}
for _c in range(4096):
    _a = gillham_to_altitude(_c)
    if _a is not None:
        _ENC.setdefault(_a, _c)


def altitude_to_gillham(feet: int) -> int:
    """The ABCD code of a pressure altitude (a multiple of 100 ft), by
    inverting the decoder over all 4096 codes (as [DUMP1090] builds its
    table). KeyError outside the code's range."""
    return _ENC[feet]


# ------------------------------------------------------------ bench models
class Wire(Model):
    """A board wire from chip output ``src`` to chip input ``dst``, one
    clock late (the input sees in cycle c what ``src`` had in c - 1)."""

    def __init__(self, src: PinSpec, dst: PinSpec) -> None:
        self.src, self.dst = pad_of(src), pad_of(dst)
        self.value = 0

    def drive(self, drive: Drive, cycle: int) -> None:
        drive.set(self.dst, self.value)

    def observe(self, lines: Lines) -> None:
        self.value = lines.get(self.src)


class EdgeLog(Model):
    """Every change of one pad as ``(cycle, new level)``."""

    def __init__(self, pin: PinSpec) -> None:
        self.pad = pad_of(pin)
        self.level: Optional[int] = None
        self.edges: List[Tuple[int, int]] = []

    def observe(self, lines: Lines) -> None:
        v = lines.get(self.pad)
        if self.level is not None and v != self.level:
            self.edges.append((lines.cycle, v))
        self.level = v

    def pulses(self) -> List[Tuple[int, int]]:
        """(rise cycle, width in clocks) of every complete pulse."""
        out, rise = [], None
        for c, v in self.edges:
            if v:
                rise = c
            elif rise is not None:
                out.append((rise, c - rise))
                rise = None
        return out
