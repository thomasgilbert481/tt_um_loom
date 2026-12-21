"""Mode S / ADS-B reference model at baseband: the reply's pulse-position
waveform, the CRC-24 parity, an encoder for test frames, a checking
decoder, and a bench model that plays a waveform into a pin.

Written from the sources below, never from ``firmware/adsb_rx.loom``.
Read 2026-12-21:

* [RIDDLE] Junzi Sun, "The 1090 Megahertz Riddle" (2nd ed., TU Delft,
  mode-s.org/1090mhz), free online:
  - Introduction, "Mode S replies": every reply starts with an 8 us
    preamble, given as the half-microsecond pattern 1010000101000000
    (pulses of 0.5 us starting at 0, 1.0, 3.5 and 4.5 us); one bit is
    sent each microsecond, pulse-position modulated: a 1 is 0.5 us of
    pulse followed by 0.5 us flat, a 0 the reverse.
  - Introduction, "Mode S format" table: DF 0, 4, 5, 11 are 56-bit
    replies; DF 16, 17, 18, 19, 20, 21, 24 are 112-bit.
  - ADS-B basics, "Example of ADS-B message structure": the DF17 frame
    8D4840D6202CC371C32CE0576098 (CA 5, ICAO 4840D6, type code 4).
  - ADS-B, "Error control in ADS-B", "ADS-B parity": the generator
    1111111111111010000001001 (0x1FFF409); the remainder is the message
    divided by the generator by long division ("FOR i FROM 0 TO
    (112-24)", XOR the generator where the leading bit is 1), the last
    24 bits; "The message is correct if all final 24 remainder bits are
    zeros". Worked example: 8D406B902015A678D4D220 with 24 zero bits
    appended gives remainder AA4BDA; the pyModeS examples there give
    remainder 0 for 8D406B902015A678D4D220AA4BDA and 16 for
    8D4CA251204994B1C36E60A5343D.
* [DUMP1090] flightaware/dump1090 (master, read 2026-12-21; the fetch
  gave no line numbers, so functions are named instead): ``crc.c``,
  ``#define MODES_GENERATOR_POLY 0xfff409U`` (the same generator without
  its x^24 term); ``mode_s.c``, ``modesMessageLenByType``: ``(type &
  0x10) ? MODES_LONG_MSG_BITS : MODES_SHORT_MSG_BITS``, "All known DF's
  16 or greater are long"; ``demod_2400.c``, ``demodulate2400``: the
  preamble test on 2.4 MHz samples (many samples a half bit; Loom takes
  one).

Unchecked: ICAO Annex 10 Volume IV was not read, so the pulse width and
position tolerances of a real transponder (and its rise and fall times)
are not modelled; the waveform here is ideal 0.5 us pulses, and the
tolerance tests use widths and offsets stated as the test's own choice.
"""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

from tools.protomodels.bench import Drive, Model, PinSpec, pad_of

GENERATOR = 0x1FFF409           # [RIDDLE] ADS-B parity; [DUMP1090] crc.c
PREAMBLE = "1010000101000000"   # [RIDDLE] Mode S replies, 0.5 us chips
CHIP_US = 0.5                   # [RIDDLE]: one bit a microsecond, two halves
PREAMBLE_US = 8.0               # [RIDDLE]: 16 chips
LONG_BITS, SHORT_BITS = 112, 56
RIDDLE_DF17 = "8D4840D6202CC371C32CE0576098"        # [RIDDLE] ADS-B basics
RIDDLE_PARITY = ("8D406B902015A678D4D220", 0xAA4BDA)  # [RIDDLE] worked example
PYMODES_REMAINDERS = (("8D406B902015A678D4D220AA4BDA", 0),
                      ("8D4CA251204994B1C36E60A5343D", 16))  # [RIDDLE] parity

Pulses = List[Tuple[int, float]]        # (level, microseconds)


def bits_of(frame: bytes) -> List[int]:
    """The frame's bits in transmission order (first byte's MSB first)."""
    return [(b >> (7 - i)) & 1 for b in frame for i in range(8)]


def remainder(bits: Sequence[int]) -> int:
    """[RIDDLE]'s long division: XOR the 25-bit generator under every 1
    from the first bit to the 25th from the end; the last 24 bits."""
    data = list(bits)
    g = [(GENERATOR >> (24 - i)) & 1 for i in range(25)]
    for i in range(len(data) - 24):
        if data[i]:
            for j in range(25):
                data[i + j] ^= g[j]
    out = 0
    for b in data[-24:]:
        out = out << 1 | b
    return out


def frame_remainder(frame: bytes) -> int:
    """The remainder of a whole received frame (parity included)."""
    return remainder(bits_of(frame))


def length_of_df(df: int) -> int:
    """[DUMP1090] modesMessageLenByType: DF 16 and over are long."""
    return LONG_BITS if df & 0x10 else SHORT_BITS


def encode(body: bytes, overlay: int = 0) -> bytes:
    """A frame from its 4 or 11 bytes before the parity: the parity is the
    remainder of the body with 24 zero bits appended ([RIDDLE]), XORed
    with ``overlay`` (an address or interrogator code; 0 for DF17)."""
    assert len(body) in (4, 11)
    p = remainder(bits_of(bytes(body) + b"\0\0\0")) ^ overlay
    return bytes(body) + p.to_bytes(3, "big")


def chips_of(frame: bytes) -> str:
    """The reply as 0.5 us chips: the preamble, then 10 for a 1 and 01
    for a 0 ([RIDDLE])."""
    return PREAMBLE + "".join("10" if b else "01" for b in bits_of(frame))


def pulses_of_chips(chips: str, chip_us: float = CHIP_US) -> Pulses:
    """Chips as (level, us) runs."""
    out: Pulses = []
    for c in chips:
        lv = int(c)
        if out and out[-1][0] == lv:
            out[-1] = (lv, out[-1][1] + chip_us)
        else:
            out.append((lv, chip_us))
    return out


def frame_pulses(frame: bytes, *, width_us: float = CHIP_US,
                 lead_us: float = 0.0) -> Pulses:
    """The reply as pulses of ``width_us`` (0.5 us nominal) each starting
    at the start of its chip, after ``lead_us`` low; low at the end."""
    out: Pulses = [(0, lead_us)] if lead_us else []
    chips = chips_of(frame)
    i = 0
    while i < len(chips):
        if chips[i] == "1":
            out.append((1, width_us))
            out.append((0, CHIP_US - width_us))
        else:
            out.append((0, CHIP_US))
        i += 1
    merged: Pulses = []
    for lv, us in out:
        if us <= 0:
            continue
        if merged and merged[-1][0] == lv:
            merged[-1] = (lv, merged[-1][1] + us)
        else:
            merged.append((lv, us))
    return merged


class Decoded:
    """What :func:`decode_chips` read: the frame bytes, whether every bit's
    two halves differed, DF and the remainder."""

    def __init__(self, frame: bytes, pairs_ok: bool) -> None:
        self.frame = frame
        self.pairs_ok = pairs_ok
        self.df = frame[0] >> 3
        self.remainder = frame_remainder(frame)

    @property
    def crc_ok(self) -> bool:
        return self.remainder == 0


def decode_chips(chips: str) -> Optional[Decoded]:
    """A checking decoder on 0.5 us chip samples: the preamble at the
    start, DF from the first five bits, 56 or 112 bits by DF, each bit its
    first half (a pair of equal halves noted). ``None`` without a
    preamble or with too few chips."""
    if not chips.startswith(PREAMBLE):
        return None
    data = chips[len(PREAMBLE):]
    if len(data) < 10:
        return None
    df = int("".join(data[0:10:2]), 2)
    n = length_of_df(df)
    if len(data) < 2 * n:
        return None
    bits = [int(data[2 * i]) for i in range(n)]
    ok = all(data[2 * i] != data[2 * i + 1] for i in range(n))
    frame = bytes(int("".join(map(str, bits[k:k + 8])), 2) for k in range(0, n, 8))
    return Decoded(frame, ok)


def chips_of_pulses(pulses: Sequence[Tuple[int, float]], at_us: float = 0.25) -> str:
    """Sample a pulse train once a chip, ``at_us`` into each chip from the
    first rise: the decoder's view of a waveform."""
    edges, t = [], 0.0
    for lv, us in pulses:
        edges.append((t, t + us, lv))
        t += us
    start = next(a for a, _, lv in edges if lv)
    out, k = [], 0
    while True:
        s = start + k * CHIP_US + at_us
        if s >= t:
            return "".join(out)
        out.append(str(next(lv for a, b, lv in edges if a <= s < b)))
        k += 1


# ------------------------------------------------------------ bench model
class Player(Model):
    """The detector and comparator's output: drives ``pin`` with
    ``(level, us)`` pulses from cycle ``t``, low before and after."""

    def __init__(self, pin: PinSpec, start: int = 0) -> None:
        self.pad = pad_of(pin)
        self.edges: List[Tuple[int, int]] = []
        self.t = start
        self.level = 0

    def play(self, pulses: Sequence[Tuple[int, float]], clock_hz: float) -> None:
        """Queue pulses after what is queued, rounded to whole clocks
        without drift."""
        acc = self.t * 1e6 / clock_hz
        for level, us in pulses:
            self.edges.append((int(round(acc * clock_hz / 1e6)), level))
            acc += us
        self.t = int(round(acc * clock_hz / 1e6))
        self.edges.append((self.t, 0))

    def drive(self, drive: Drive, cycle: int) -> None:
        while self.edges and self.edges[0][0] <= cycle:
            self.level = self.edges.pop(0)[1]
        drive.set(self.pad, self.level)
