"""Reference model: VHF Digital Selective Calling (DSC), ITU-R M.493, at baseband.

DSC is the maritime selective-calling system: distress alerts, all-ships
and individual calls sent by a ship's radio on VHF channel 70 (and on MF/HF
calling frequencies). Written from the free ITU-R recommendation,
downloaded from itu.int and read on 2026-12-25 (copy kept outside the repo):

* [M493] ITU-R M.493-16 (12/2023), "Digital selective-calling system for
  use in the maritime mobile service", Annex 1.
  - Sec 1.1.1: a ten-bit error-detecting code (Table A1-1). Bits 1 to 7 are
    information; bits 8, 9, 10 give, as a binary number, how many B
    elements the seven information bits hold; Y is binary 1 and B binary 0.
    Information bits go out least significant bit first, the check bits
    most significant bit first.
  - Sec 1.2.1: apart from the phasing characters every character is sent
    twice: the first transmission (DX), then four other characters, then
    the retransmission (RX); 33 1/3 ms apart on VHF.
  - Sec 1.3.2: VHF: FM with a sub-carrier shifted between 1 300 and 2 100
    Hz, tones +-10 Hz, modulation rate 1 200 bit/s * (1 +- 30e-6).
    Sec 1.3.1: MF/HF: 100 bit/s, 170 Hz shift, J2B audio 1 700 Hz +- 85 Hz.
  - Sec 1.4: the higher frequency is the B state, the lower the Y state.
    So on VHF 2 100 Hz = B = 0 and 1 300 Hz = Y = 1.
  - Sec 3.2: the phasing sequence: six DX characters, symbol 125; the RX
    positions carry 111, 110, 109, 108, 107, 106, 105, 104 in that order.
    Sec 3.3: phasing is achieved on two DX and one RX, two RX and one DX, or
    three RX in their right positions. Sec 3.1 note 1: character sync from
    character recognition, not from the end of the dot pattern.
  - Sec 3.4: a dot pattern (alternating B-Y or Y-B) before the phasing:
    20 bits "at VHF for all calls" (3.4.2); 200 bits on MF/HF for distress
    alerts and some others (3.4.1).
  - Fig. A1-1b: the slot sequence: DX and RX alternate, DX first; the last
    two RX phasing symbols (105, 104) fall beside the two DX copies of the
    format specifier; the tail is DX EOS, ECC, EOS, EOS and the last
    character sent is the RX copy of the ECC.
  - Sec 9: EOS is symbol 117 (acknowledge RQ), 122 (acknowledge BQ) or 127
    (all other calls), sent three times in DX and once in RX.
  - Sec 10.2: the ECC's seven information bits are the modulo-2 sum of the
    corresponding bits of all information characters; the format specifier
    and the EOS count once each; phasing and RX characters do not. The ECC
    is sent in DX and RX.
  - Table A1-2 and its note 1: a ten-digit field goes out as five
    characters, each two decimal digits as the symbol of that number,
    most significant pair first ("Character 1 is the last character
    transmitted"); a nine-digit MMSI gets a tenth digit 0 (the
    self-identification note on page 12).
  - Table A1-4.1 (distress alert, VHF): format specifier 112 (2
    identical), self-ID (5), nature of distress (100 to 110), distress
    coordinates (5), time UTC (2), subsequent communications 100, EOS 127,
    ECC, EOS 127 (2 identical). Sec 8.1.2: coordinates are a quadrant digit
    (0 NE, 1 NW, 2 SE, 3 SW), four digits of latitude and five of
    longitude in degrees and minutes; ten 9s when unknown.
  - Table A1-4.9.1 (routine individual call, VHF): format specifier 120 (2
    identical), address (5), category 100, self-ID (5), first telecommand
    (100 for all-mode RT), second telecommand 126, frequency or position (6
    or 8 characters), EOS 117, ECC, EOS 117 (2 identical).

Cross-check, an open decoder (read through a research pass, not copied):
SDRangel's sdrbase/util/dsc.cpp decodes the same ten-bit code (seven
information bits LSB first, then the number of B states MSB first), checks
the ECC as the XOR of one format specifier through the EOS, and expects the
phasing 125 / 111..104 in the same positions.

What the model holds. A symbol is an integer 0..127. Its ten-bit word is
held in transmission order, bit 0 first. A call is given as its
information characters ``[fs, ..., eos]`` (the format specifier once);
:func:`dx_chars` builds the DX lane (phasing, the format specifier twice,
the body, EOS, ECC, EOS, EOS) and :func:`slots` the interleaved emission,
in which RX slot j carries 111 - j for j < 8 and DX(j - 2) after that, so a
character's RX copy is five slots after its DX copy (sec 1.2.1, four other
characters between). The emission ends with the RX copy of the ECC.

Choices that are the model's (and the programs'), not the recommendation's:
the dot pattern starts with B (sec 3.4 allows either); the AFSK square wave
starts high at the first bit with phase 0 and is phase-continuous across
bit boundaries (the recommendation states tones and rate, not phase
behaviour). Frequency fields are carried as given, not interpreted.
"""

from fractions import Fraction
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from tools.protomodels.bench import Drive, Lines, Model, PinSpec, pad_of

RATE_VHF = 1200                   # bit/s (sec 1.3.2)
F_Y, F_B = 1300, 2100             # Hz: Y = 1 = lower tone, B = 0 = higher (secs 1.3.2, 1.4)
RATE_TOL = 30e-6                  # sec 1.3.2
TONE_TOL = 10                     # Hz, sec 1.3.2
DOTS_VHF = 20                     # sec 3.4.2
PHASING_DX = 125                  # sec 3.2.1
PHASING_RX = [111, 110, 109, 108, 107, 106, 105, 104]   # sec 3.2.2
FS_DISTRESS, FS_INDIVIDUAL = 112, 120                   # sec 4.1 / Tables A1-4
EOS_RQ, EOS_BQ, EOS_OTHER = 117, 122, 127               # sec 9
EOS_SET = (EOS_RQ, EOS_BQ, EOS_OTHER)
SLOT_GAP = 5                      # slots from a DX copy to its RX copy (sec 1.2.1)


def encode(sym: int) -> List[int]:
    """The ten bits of a symbol in transmission order (sec 1.1.1)."""
    assert 0 <= sym < 128
    info = [(sym >> i) & 1 for i in range(7)]            # LSB first
    b = info.count(0)                                    # number of B elements
    return info + [(b >> 2) & 1, (b >> 1) & 1, b & 1]    # check MSB first


def word(sym: int) -> int:
    """The ten bits as an integer, bit 0 sent first."""
    return sum(bit << i for i, bit in enumerate(encode(sym)))


def decode_char(bits: Sequence[int]) -> Tuple[int, bool]:
    """``(symbol, ok)`` for ten received bits: ok when the check bits match."""
    sym = sum(b << i for i, b in enumerate(bits[:7]))
    return sym, list(bits) == encode(sym)


def ecc(info: Sequence[int]) -> int:
    """Sec 10.2: XOR of the information characters (fs and EOS once each)."""
    x = 0
    for s in info:
        x ^= s
    return x


def digits_to_chars(digits: str) -> List[int]:
    """A field of decimal digits as symbols, two digits each, most
    significant pair first (Table A1-2)."""
    assert len(digits) % 2 == 0 and digits.isdigit()
    return [int(digits[i:i + 2]) for i in range(0, len(digits), 2)]


def mmsi_chars(mmsi: str) -> List[int]:
    """A nine-digit MMSI as five characters, the tenth digit 0."""
    assert len(mmsi) == 9
    return digits_to_chars(mmsi + "0")


def distress_alert(self_id: str, nature: int, position: str, utc: str,
                   subsequent: int = 100) -> List[int]:
    """Table A1-4.1, VHF: the information characters, fs once."""
    assert 100 <= nature <= 110 and len(position) == 10 and len(utc) == 4
    return ([FS_DISTRESS] + mmsi_chars(self_id) + [nature] + digits_to_chars(position)
            + digits_to_chars(utc) + [subsequent, EOS_OTHER])


def individual_call(address: str, self_id: str, frequency: Sequence[int],
                    category: int = 100, tc1: int = 100, tc2: int = 126,
                    eos: int = EOS_RQ) -> List[int]:
    """Table A1-4.9.1, VHF routine individual call: fs once."""
    assert len(frequency) in (6, 8)
    return ([FS_INDIVIDUAL] + mmsi_chars(address) + [category] + mmsi_chars(self_id)
            + [tc1, tc2] + list(frequency) + [eos])


def dx_chars(info: Sequence[int]) -> List[int]:
    """The DX lane: six phasing 125, fs twice, the body, EOS, ECC, EOS, EOS."""
    fs, eos = info[0], info[-1]
    assert eos in EOS_SET
    return ([PHASING_DX] * 6 + [fs, fs] + list(info[1:-1])
            + [eos, ecc(info), eos, eos])


def slots(info: Sequence[int]) -> List[Tuple[str, int]]:
    """The emission as ``(lane, symbol)`` slots, DX first (Fig. A1-1b)."""
    d = dx_chars(info)
    out = []
    for k in range(len(d)):
        out.append(("DX", d[k]))
        out.append(("RX", PHASING_RX[k] if k < 8 else d[k - 2]))
    return out


def line_bits(info: Sequence[int], dots: int = DOTS_VHF) -> List[int]:
    """The whole bit stream: the dot pattern (B first), then every slot."""
    bits = [i & 1 for i in range(dots)]
    for _, s in slots(info):
        bits += encode(s)
    return bits


# ------------------------------------------------------------------ the line
def afsk_edges(bits: Sequence[int], f_y: int = F_Y, f_b: int = F_B,
               rate: int = RATE_VHF) -> List[Tuple[Fraction, int]]:
    """The ideal phase-continuous FSK square wave for ``bits``: every level
    change as ``(time in bit periods from the first bit, new level)``. The
    wave is high from time 0 with phase 0; Y = 1 sends ``f_y``, B = 0
    ``f_b``; a crossing every half-cycle of the tone in force."""
    out, cum = [], Fraction(0)               # half-cycles done
    for i, b in enumerate(bits):
        v = Fraction(2 * (f_y if b else f_b), rate)     # half-cycles a bit
        end = cum + v
        m = int(cum) + 1                     # next crossing number
        while m <= end:
            if m != cum:                     # a crossing exactly at a boundary counts once
                out.append((i + (m - cum) / v, 0 if m % 2 else 1))
            m += 1
        cum = end
    return out


def sample(edges: Sequence[Tuple[int, int]], start: int, bit_clocks: float,
           n: int, level: int = 0) -> List[int]:
    """The level at the middle of each of ``n`` bits from ``start``."""
    out, j = [], 0
    for k in range(n):
        t = start + (k + 0.5) * bit_clocks
        while j < len(edges) and edges[j][0] <= t:
            level = edges[j][1]
            j += 1
        out.append(level)
    return out


# --------------------------------------------------------- reference receiver
def receive(bits: Sequence[int]) -> Optional[Dict]:
    """Decode a bit stream independently of the firmware. Phasing (sec 3.3):
    the first bit offset at which three of the phasing characters decode
    correctly in their positions, at least one of them an RX (the DX
    phasing characters are all 125, so DX alone cannot fix the position). Then each DX character k >= 6 is paired
    with its RX copy five slots later; the copy whose check bits are right
    is taken, DX first (sec 1.2.1, 10.3). Reads to the first EOS and the ECC
    after it. Returns None if no phasing is found, else a dict: ``chars``
    the format specifier (DX 6, or DX 7 if both copies of DX 6 fail), the
    body and the EOS as ``(symbol, "DX" | "RX")``, ``(None, None)`` when
    both copies fail; ``info`` their symbols; ``fs`` DX 6 and DX 7 merged
    apart (sec 4.2: a distress or all-ships decoder must see the format
    specifier twice); ``ecc`` the ECC symbol or None; ``ecc_ok``;
    ``errors`` the DX positions lost."""
    bits = list(bits)

    def char(o, s):
        seg = bits[o + 10 * s:o + 10 * s + 10]
        return decode_char(seg) if len(seg) == 10 else (None, False)

    for o in range(0, max(0, len(bits) - 160) + 1):
        hits = [0, 0]                          # DX, RX
        for s in range(16):
            want = PHASING_DX if s % 2 == 0 else PHASING_RX[s // 2]
            if s % 2 == 0 and s >= 12:
                continue                      # DX 6, 7 are the format specifier
            sym, ok = char(o, s)
            hits[s % 2] += ok and sym == want
        if hits[1] >= 1 and sum(hits) >= 3:   # an RX pins the position
            break
    else:
        return None

    def merged(k):
        d, dok = char(o, 2 * k)
        r, rok = char(o, 2 * k + SLOT_GAP)
        if dok:
            return d, "DX"
        if rok:
            return r, "RX"
        return None, None

    out = {"offset": o, "info": [], "errors": [], "chars": [], "ecc": None,
           "fs": [merged(6), merged(7)]}
    first = merged(6)
    if first[0] is None:
        first = merged(7)                    # the second format specifier
    if first[0] is None:
        out["errors"].append(6)
    out["chars"].append(first)
    k = 8
    while o + 10 * (2 * k + 1) <= len(bits):
        sym, src = merged(k)
        if sym is None:
            out["errors"].append(k)
        out["chars"].append((sym, src))
        if sym in EOS_SET:
            out["ecc"] = merged(k + 1)[0]
            break
        k += 1
    out["info"] = [c for c, _ in out["chars"]]
    good = None not in out["info"]
    out["ecc_ok"] = good and out.get("ecc") == ecc(out["info"])
    return out


# ------------------------------------------------------------- bench models
class LineSource(Model):
    """Drives ``bits`` on a pad from cycle ``start``, each ``bit_clocks``
    long; ``idle`` before and after. ``flips``: bit indices sent inverted."""

    def __init__(self, pin: PinSpec, bits: Sequence[int], start: int,
                 bit_clocks: float, flips: Iterable[int] = (), idle: int = 0) -> None:
        self.pad, flips = pad_of(pin), set(flips)
        self.bits = [b ^ (i in flips) for i, b in enumerate(bits)]
        self.start, self.bit_clocks, self.idle = start, float(bit_clocks), idle
        self.end_cycle = start + int(round(len(bits) * self.bit_clocks))

    def drive(self, drive: Drive, cycle: int) -> None:
        i = int((cycle - self.start) // self.bit_clocks) if cycle >= self.start else -1
        drive.set(self.pad, self.bits[i] if 0 <= i < len(self.bits) else self.idle)


class Recorder(Model):
    """Every change of one pad as ``(cycle, level)``, starting from level 0."""

    def __init__(self, pin: PinSpec) -> None:
        self.pad, self.level, self.edges = pad_of(pin), 0, []

    def observe(self, lines: Lines) -> None:
        level = lines.get(self.pad)
        if level != self.level:
            self.edges.append((lines.cycle, level))
            self.level = level
