"""COSPAS-SARSAT 406 MHz distress beacon message (first generation) at baseband.

Reference model for ``firmware/sarsat_tx.loom`` and ``firmware/sarsat_rx.loom``,
written from the specification, never from the firmware.

Source ([T001]): C/S T.001, "Specification for COSPAS-SARSAT 406 MHz Distress
Beacons", Issue 4 - Revision 7, March 2021 (Cospas-Sarsat Council CSC-64),
a free public document of the Cospas-Sarsat Secretariat. Read from the copy
the Thai mission control centre publishes (sar.mot.go.th, 91 pages). The body
of this copy prints the digital-message subsections as 2.2.8.1 to 2.2.8.4
while its table of contents lists them as 2.2.4.1 to 2.2.4.4; the table of
contents' numbers are used here. Every constant below cites the section and
page it was read from.

- [T001] 2.2.1, p. 2-1: repetition period randomised around a mean of 50 s,
  intervals uniformly distributed on 47.5 to 52.5 s (ELT(DT) schedules are
  not modelled).
- [T001] 2.2.2, p. 2-3: total transmission 440 ms (short) or 520 ms (long),
  +1 percent.
- [T001] 2.2.3, p. 2-3: the first 160 ms +1 percent are unmodulated carrier.
- [T001] 2.2.4, p. 2-3: short message 112 bits in the final 280 ms, long 144
  bits in the final 360 ms, 400 bps +-1 percent.
- [T001] 2.2.4.1 and 2.2.4.2, p. 2-4: bit sync is fifteen 1s (bits 1-15);
  frame sync is bits 16-24, 000101111, or 011010000 in self-test (the last
  eight bits complemented).
- [T001] 2.2.4.3, p. 2-4: bit 25 is the format flag, 0 short, 1 long.
- [T001] 2.3.5 and Figure 2.5, p. 2-7 and 2-8: biphase-L; a 1 is +1.1 rad in
  the first half of the bit and -1.1 rad in the second, a 0 the reverse.
  2.3.6, p. 2-8: +-1.1 +-0.1 rad peak, positive = phase advance.
- [T001] 3.1, p. 3-1: PDF-1 is bits 25-85 (61), BCH-1 bits 86-106 (21);
  short: bits 107-112 unprotected; long: PDF-2 bits 107-132 (26), BCH-2 bits
  133-144 (12).
- [T001] Annex B1, p. B-1 to B-3: BCH(82,61), shortened BCH(127,106),
  g(X) = m1 m3 m5 with m1 = X^7+X^3+1, m3 = X^7+X^3+X^2+X+1,
  m5 = X^7+X^4+X^3+X^2+1, g = 1001101101100111100011; the code is the
  remainder of m(X) X^21 / g(X), m(X) = b1 X^60 + ... + b61 (b1 = bit 25).
  Worked example: the short user-protocol serial message, country 366,
  bits 25-112 = 56E68 04002 20200 96552 50 (hex), BCH-1 =
  001011001010101001001.
- [T001] Annex B2, p. B-4 and B-5: BCH(38,26), shortened BCH(63,51),
  g(x) = (1+x+x^6)(1+x+x^2+x^4+x^6) = 1+x^3+x^4+x^5+x^8+x^10+x^12.
  Worked example: the user-location protocol's PDF-2 for 43 deg 32' N,
  1 deg 28' E, internal source: bits 107-132 = 10 0101 0111 0000 0000
  0001 0111, BCH-2 = 0001 0101 0001.
- [T001] A1.2, p. A-2: bit 26 is the protocol flag, bits 27-36 the country
  code, in every protocol.
- [T001] A3.3.4.3, p. A-23: the user-location protocol's PDF-2: bit 107 the
  position source (1 internal), bit 108 N/S (S = 1), bits 109-115 latitude
  degrees, 116-119 minutes / 4, bit 120 E/W (W = 1), bits 121-128 longitude
  degrees, 129-132 minutes / 4; default (no position) 0 1111111 0000 and
  0 11111111 0000.

No open decoder was used as a cross-check: the two worked examples of
Annex B are checked bit for bit instead (``test_sarsat_model_matches_the_document``).
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence

# --------------------------------------------------------------- constants
BIT_RATE = 400                          # [T001] 2.2.4
BIT_US = 1e6 / BIT_RATE                 # 2500 us
HALF_US = BIT_US / 2                    # 1250 us: the transmitter's tick
CARRIER_MS = 160                        # [T001] 2.2.3
CARRIER_HALVES = int(CARRIER_MS * 1000 / HALF_US)   # 128
SHORT_BITS, LONG_BITS = 112, 144        # [T001] 2.2.4
TOTAL_MS = {SHORT_BITS: 440, LONG_BITS: 520}        # [T001] 2.2.2
BIT_SYNC = [1] * 15                     # [T001] 2.2.4.1
FRAME_SYNC = [0, 0, 0, 1, 0, 1, 1, 1, 1]            # [T001] 2.2.4.2
SELF_TEST_SYNC = [0, 1, 1, 0, 1, 0, 0, 0, 0]
REP_MEAN_S, REP_MIN_S, REP_MAX_S = 50.0, 47.5, 52.5  # [T001] 2.2.1

BCH1_G = 0b1001101101100111100011       # [T001] B1, degree 21
BCH2_G = 0b1010100111001                # [T001] B2, degree 12
M1, M3, M5 = 0b10001001, 0b10001111, 0b10011101     # [T001] B1
B2_FACTORS = (0b1000011, 0b1010111)     # x^6+x+1, x^6+x^4+x^2+x+1 [T001] B2

#: [T001] B1: bits 25-112 of the worked short message, and its BCH-1.
B1_HEX = "56E6804002202009655250"
B1_BCH = "001011001010101001001"
#: [T001] B2: bits 107-132 of the worked PDF-2, and its BCH-2.
B2_PDF2 = "10010101110000000000010111"
B2_BCH = "000101010001"


def bits_of_str(s: str) -> List[int]:
    return [int(c) for c in s if c in "01"]


def bits_of_hex(h: str, n: Optional[int] = None) -> List[int]:
    b = bits_of_str(bin(int(h, 16))[2:].zfill(4 * len(h)))
    return b if n is None else b[:n]


def gf2_mul(a: int, b: int) -> int:
    """Carry-less product of two GF(2) polynomials as integers."""
    r = 0
    while b:
        if b & 1:
            r ^= a
        a <<= 1
        b >>= 1
    return r


def bch(bits: Sequence[int], g: int) -> List[int]:
    """The remainder of m(X) X^r / g(X), r = deg g, MSB first ([T001] B1)."""
    r = g.bit_length() - 1
    rem = 0
    for b in list(bits) + [0] * r:
        rem = (rem << 1) | b
        if rem >> r:
            rem ^= g
    return [(rem >> (r - 1 - i)) & 1 for i in range(r)]


def syndrome(codeword: Sequence[int], g: int) -> int:
    """The remainder of the whole codeword divided by g: 0 iff it is a codeword."""
    r = g.bit_length() - 1
    rem = 0
    for b in codeword:
        rem = (rem << 1) | b
        if rem >> r:
            rem ^= g
    return rem


# ---------------------------------------------------------------- messages
def user_location_pdf2(lat_deg: int, lat_min: int, lon_deg: int, lon_min: int,
                       south: bool = False, west: bool = False,
                       internal: bool = True) -> List[int]:
    """PDF-2 of the user-location protocol ([T001] A3.3.4.3), the minutes
    rounded to the nearest 4 minutes as Annex B2's example does."""
    def mins(m):
        return min(int(round(m / 4.0)), 15)
    v = [int(internal), int(south)]
    v += [(lat_deg >> (6 - i)) & 1 for i in range(7)]
    v += [(mins(lat_min) >> (3 - i)) & 1 for i in range(4)]
    v += [int(west)] + [(lon_deg >> (7 - i)) & 1 for i in range(8)]
    v += [(mins(lon_min) >> (3 - i)) & 1 for i in range(4)]
    return v


def message(pdf1: Sequence[int], tail: Sequence[int], self_test: bool = False) -> List[int]:
    """The whole message, bits 1 to 112 or 144 ([T001] 2.2.4, 3.1). ``pdf1``
    is bits 25-85 (bit 25 the format flag); ``tail`` is bits 107-112 (6,
    short) or PDF-2, bits 107-132 (26, long)."""
    pdf1, tail = list(pdf1), list(tail)
    assert len(pdf1) == 61 and len(tail) == (26 if pdf1[0] else 6)
    m = BIT_SYNC + (SELF_TEST_SYNC if self_test else FRAME_SYNC)
    m += pdf1 + bch(pdf1, BCH1_G) + tail
    if pdf1[0]:
        m += bch(tail, BCH2_G)
    assert len(m) == (LONG_BITS if pdf1[0] else SHORT_BITS)
    return m


def halves(bits: Sequence[int]) -> List[int]:
    """Biphase-L ([T001] 2.3.5, Figure 2.5): 1 is high (+1.1 rad) then low,
    0 is low then high. The levels of the data line, one a half bit."""
    out: List[int] = []
    for b in bits:
        out += [1, 0] if b else [0, 1]
    return out


def unbiphase(levels: Sequence[int]) -> Optional[List[int]]:
    """Bits from halves; None if a bit has no mid-bit transition."""
    out = []
    for a, b in zip(levels[0::2], levels[1::2]):
        if a == b:
            return None
        out.append(a)
    return out


def bits_value(bits: Sequence[int]) -> int:
    v = 0
    for b in bits:
        v = (v << 1) | b
    return v


def parse(m: Sequence[int]) -> Dict[str, object]:
    """Decode a message (bits 1 onwards, [T001] 2.2.4 and 3.1): the frame
    kind, the format, the protected fields and both BCH checks."""
    m = list(m)
    sync = m[15:24]
    out: Dict[str, object] = {
        "bit_sync": m[:15] == BIT_SYNC,
        "self_test": sync == SELF_TEST_SYNC,
        "frame_sync_ok": sync in (FRAME_SYNC, SELF_TEST_SYNC),
        "long": bool(m[24]),
        "pdf1": m[24:85],
        "bch1_ok": syndrome(m[24:106], BCH1_G) == 0,
        "protocol_flag": m[25],
        "country": bits_value(m[26:36]),
        "tail": m[106:132] if m[24] else m[106:112],
    }
    out["bch2_ok"] = syndrome(m[106:144], BCH2_G) == 0 if m[24] else None
    return out


def b1_message(self_test: bool = False) -> List[int]:
    """Annex B1's worked short message, bits 1-112, from its bits 25-112."""
    b = bits_of_hex(B1_HEX, 88)
    return message(b[:61], b[82:88], self_test)


def b2_long_message(self_test: bool = False) -> List[int]:
    """A long user-location message: B1's PDF-1 with the format flag set
    (the user-location protocols are long, [T001] A3.3.4.1) and B2's PDF-2."""
    pdf1 = bits_of_hex(B1_HEX, 61)
    pdf1[0] = 1
    return message(pdf1, bits_of_str(B2_PDF2), self_test)
