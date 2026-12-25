"""Reference model: DCS (Digital-Coded Squelch, CDCSS; Motorola's DPL).

DCS is the sub-audible digital squelch of FM two-way radios: a 23-bit Golay
codeword sent over and over, NRZ, at 134.4 bit/s under the voice; a
receiver opens its squelch when it sees its own code. There is no free
copy of TIA-603 or of Motorola's DPL document. This model is written from
one free primary source and checked against two open-source programs (all
read on 2026-12-24; copies kept outside the repo):

* [ETSI] ETSI TS 103 236 V1.1.1 (2014-01), "Continuous Tone Controlled
  Signalling System (CTCSS) and Digitally Coded Squelch Signalling (DCSS)".
  4.2.1: the codeword is a 23-bit frame sent at 134,4 bit/s; bits 1 to 9
  are the code, "normally expressed as a 3 digit octal number where bit 1
  is the LSB"; bits 12 to 10 are fixed at 100 (binary); bits 13 to 23 are
  check bits of a (23,12) cyclic Golay code; "The LSB is transmitted first
  (bit 1)". 4.2.2 Table 2: the 83 allowed codewords as bit patterns, MSB
  (bit 23) to LSB (bit 1); transcribed below in hex. 4.2.3: NRZ baseband,
  a 0 is a negative and a 1 a positive frequency shift. 5.7: the test
  generator's NRZ stream is 134,4 bit/s +- 0,5 bit/s. 5.8: test codes
  027, 172 and 734. 6.3.3: the encoder's rate within +-2 % of 134,4.
  6.7.3: the DCS decoder response time is less than 350 ms.
* [K5] UV-K5 radio firmware (github.com/DualTachyon/uv-k5-firmware,
  dcs.c lines 66-91): the same encoder as a shift loop (data = code +
  0x800, the generator as 0x08EA), and line 87: an inverted code is the
  codeword XOR 0x7FFFFF. Used only as a cross-check: every Table 2 entry
  below is checked against :func:`codeword`, which is written from the
  algebra, not from that loop.
* [WP] Wikipedia, "Selective calling", section DCS (read 2026-12-24):
  "413 is equivalent to 054 inverted"; "Some equipment uses a 136 Hz
  square wave turn off code", sent for 100 to 300 ms at the end of a
  transmission. [RB] repeater-builder.com, WA1MIK, "Adding a NorComm
  NC113 DPL Board to a Motorola Spectra TAC Receiver": the turn-off code
  "should be a 180msec burst of 134.4 Hz tone" (a bench measurement).

The generator. ETSI names the code but prints no polynomial. The Golay
generator x^11+x^10+x^6+x^5+x^4+x^2+1 (0xC75) reproduces all 83 Table 2
entries with the layout below (:data:`TABLE2` is checked against it by the
tests), so it is the one used; its reciprocal 0xAE3 does not.

The layout, as polynomials: codeword bit i+1 is the coefficient of x^i.
The data d(x) is bits 1 to 12 (the code, then 0, 0, 1: bits 10 to 12 read
100 from bit 12 down), and the check bits r(x) = d(x) x^11 mod g(x) sit in
bits 13 to 23, the coefficient of x^j at bit 13+j. As an integer with bit
1 at bit 0 the codeword for 023 is 0x763813, Table 2's first row.

Inverted codes are the codeword with every bit inverted [K5, WP]. Because
the code is cyclic, every rotation of a codeword is a codeword, and the
receiver joins the stream at any bit: some rotations of one code meet the
100 pattern as another code (the aliases, :func:`aliases`), which is why a
receiver must be told which code to look for.

Not checked: the turn-off code (frequency 134.4 Hz [RB] or 136 Hz [WP],
length 180 ms [RB] in 100 to 300 ms [WP]) is in no document ETSI or a
manufacturer published that was read; the receiver's choice of how many
matching windows open the squelch is not specified anywhere (ETSI 6.7.3
bounds only the response time).
"""

from __future__ import annotations

from typing import Iterable, List, Optional, Sequence, Tuple

from .bell202 import EdgeRecorder, Wire  # noqa: F401  (generic pad models)
from .same import EdgeSource  # noqa: F401  (drives a pad through edges)

BIT_RATE = 134.4                    # ETSI 4.2.1
BIT_S = 1.0 / BIT_RATE              # 7.440 ms
ENC_TOL = 0.02                      # ETSI 6.3.3: encoder rate +-2 %
GEN_TOL_BPS = 0.5                   # ETSI 5.7: test generator +-0.5 bit/s
RESPONSE_S = 0.350                  # ETSI 6.7.3: decoder response < 350 ms
NBITS = 23                          # ETSI 4.2.1
MASK = (1 << NBITS) - 1
GOLAY = 0xC75                       # x^11+x^10+x^6+x^5+x^4+x^2+1 (checked, above)
FIXED = 0b100 << 9                  # bits 12..10 = 100: bit 12 set (ETSI 4.2.1)
TOC_HZ = 134.4                      # turn-off code [RB]; [WP] says 136 Hz: unchecked
TOC_S_RANGE = (0.100, 0.300)        # [WP]; [RB] measured 180 ms: unchecked
TEST_CODES = (0o027, 0o172, 0o734)  # ETSI 5.8

# ETSI 4.2.2 Table 2, the bit patterns as hex (bit 23 .. bit 1).
TABLE2 = {
    0o023: 0x763813, 0o025: 0x6B7815, 0o026: 0x65D816, 0o031: 0x51F819,
    0o032: 0x5F581A, 0o043: 0x5B6823, 0o047: 0x0FD827, 0o051: 0x7CA829,
    0o054: 0x6F482C, 0o065: 0x5D1835, 0o071: 0x679839, 0o072: 0x69383A,
    0o073: 0x2E683B, 0o074: 0x74783C, 0o114: 0x35E84C, 0o115: 0x72B84D,
    0o116: 0x7C184E, 0o125: 0x07B855, 0o131: 0x3D3859, 0o132: 0x33985A,
    0o134: 0x2ED85C, 0o143: 0x37A863, 0o152: 0x1EC86A, 0o155: 0x44D86D,
    0o156: 0x4A786E, 0o162: 0x6BC872, 0o165: 0x31D875, 0o172: 0x05F87A,
    0o174: 0x18B87C, 0o205: 0x6E9885, 0o223: 0x68E893, 0o226: 0x7B0896,
    0o243: 0x45B8A3, 0o244: 0x1FA8A4, 0o245: 0x58F8A5, 0o251: 0x6278A9,
    0o261: 0x1778B1, 0o263: 0x5E88B3, 0o265: 0x43C8B5, 0o271: 0x7948B9,
    0o306: 0x0CF8C6, 0o311: 0x38D8C9, 0o315: 0x6C68CD, 0o331: 0x23E8D9,
    0o343: 0x2978E3, 0o346: 0x3A98E6, 0o351: 0x0EB8E9, 0o364: 0x6858F4,
    0o365: 0x2F08F5, 0o371: 0x1588F9, 0o411: 0x776909, 0o412: 0x79C90A,
    0o413: 0x3E990B, 0o423: 0x4B9913, 0o431: 0x6C5919, 0o432: 0x62F91A,
    0o445: 0x7B8925, 0o464: 0x27E934, 0o465: 0x60B935, 0o466: 0x6E1936,
    0o503: 0x3C6943, 0o506: 0x2F8946, 0o516: 0x41B94E, 0o532: 0x0E395A,
    0o546: 0x19E966, 0o565: 0x0C7975, 0o606: 0x5D9986, 0o612: 0x67198A,
    0o624: 0x0F5994, 0o627: 0x01F997, 0o631: 0x728999, 0o632: 0x7C299A,
    0o654: 0x4C39AC, 0o662: 0x2479B2, 0o664: 0x3939B4, 0o703: 0x22B9C3,
    0o712: 0x0BD9CA, 0o723: 0x3989D3, 0o731: 0x1E49D9, 0o732: 0x10E9DA,
    0o734: 0x0DA9DC, 0o743: 0x14D9E3, 0o754: 0x20F9EC,
}


# ----------------------------------------------------------------- the code
def polymod(value: int, poly: int = GOLAY) -> int:
    """``value(x) mod poly(x)`` over GF(2), bit k the coefficient of x^k."""
    deg = poly.bit_length() - 1
    while value.bit_length() > deg:
        value ^= poly << (value.bit_length() - 1 - deg)
    return value


def data_word(code: int) -> int:
    """Bits 1 to 12 of the codeword (bit 1 at bit 0): the 9-bit code and the
    fixed 100 of bits 12..10 (ETSI 4.2.1)."""
    if not 0 <= code < 512:
        raise ValueError("a DCS code is 9 bits (three octal digits)")
    return code | FIXED


def check_bits(data: int) -> int:
    """r(x) = d(x) x^11 mod g(x): the 11 check bits, bit j = codeword bit 13+j."""
    return polymod(data << 11)


def codeword(code: int, inverted: bool = False) -> int:
    """The 23-bit codeword, codeword bit 1 at bit 0 (the first bit sent)."""
    data = data_word(code)
    word = data | check_bits(data) << 12
    return word ^ MASK if inverted else word


def is_codeword(word: int) -> bool:
    """A word of the cyclic Golay code: g(x) divides d(x) x^11 + r(x), which
    for any rotation is the same test on the rotated word."""
    data, r = word & 0xFFF, word >> 12
    return polymod((data << 11) ^ r) == 0


def has_format(word: int) -> bool:
    """Bits 12..10 read 100 and the check bits are right (ETSI 4.2.1)."""
    return (word >> 9) & 7 == 4 and codeword(word & 0x1FF) == word


def rotate(word: int, k: int) -> int:
    """The window seen ``k`` bits later in a stream of repeated ``word``:
    bit 0 is the oldest bit (rotate right by k)."""
    k %= NBITS
    return ((word >> k) | (word << (NBITS - k))) & MASK


def bits_of(word: int) -> List[int]:
    """The 23 bits in the order sent: bit 1 first (ETSI 4.2.1)."""
    return [(word >> i) & 1 for i in range(NBITS)]


def aliases(code: int, inverted: bool = False) -> List[Tuple[int, bool]]:
    """Every ``(code, inverted)`` whose codeword is a rotation of this one's,
    including itself: what a receiver that knew no code list could report."""
    out = []
    word = codeword(code, inverted)
    for k in range(NBITS):
        w = rotate(word, k)
        for inv, cand in ((False, w), (True, w ^ MASK)):
            if has_format(cand):
                out.append((cand & 0x1FF, inv))
    return sorted(set(out))


def match(window: int, code: int) -> Optional[bool]:
    """``False`` if the 23-bit window is a rotation of ``code``'s codeword,
    ``True`` if of its inverse, ``None`` if neither."""
    word = codeword(code)
    for k in range(NBITS):
        r = rotate(word, k)
        if window == r:
            return False
        if window == r ^ MASK:
            return True
    return None


def stream(code: int, nbits: int, inverted: bool = False, start: int = 0,
           errors: Iterable[int] = ()) -> List[int]:
    """``nbits`` of the continuous stream, joined ``start`` bits into the
    codeword, with the bits at the indices in ``errors`` flipped."""
    word = bits_of(codeword(code, inverted))
    out = [word[(start + i) % NBITS] for i in range(nbits)]
    for e in errors:
        out[e] ^= 1
    return out


# ----------------------------------------------------------------- the line
def nrz_edges(bits: Sequence[int], bit_clocks: float, t0: int = 0,
              level: int = 0) -> Tuple[List[Tuple[int, int]], int]:
    """``(cycle, level)`` for an NRZ stream starting at clock ``t0`` from a
    line at ``level`` (a 1 high: ETSI 4.2.3's positive shift), and the clock
    the last bit ends."""
    edges = []
    for i, b in enumerate(bits):
        if b != level:
            edges.append((t0 + int(round(i * bit_clocks)), b))
            level = b
    return edges, t0 + int(round(len(bits) * bit_clocks))


def sample(edges: Sequence[Tuple[int, int]], start: int, bit_clocks: float,
           nbits: int, initial: int = 0) -> List[int]:
    """The level at the middle of each of ``nbits`` bit times from ``start``."""
    out, level, j = [], initial, 0
    for i in range(nbits):
        t = start + (i + 0.5) * bit_clocks
        while j < len(edges) and edges[j][0] <= t:
            level = edges[j][1]
            j += 1
        out.append(level)
    return out


class Receiver:
    """A reference squelch decoder on ideal bits: it keeps the last 23 bits
    and, after every bit, asks :func:`match` whether the window is a
    rotation of ``code`` (or of its inverse). ``n_open`` matches of one
    polarity in a row open it, ``n_close`` windows in a row that do not
    match that polarity close it. Both numbers are a decoder's choice (no
    document fixes them); ETSI 6.7.3 bounds only the response time.
    ``events`` holds ``(bit index, 'open' | 'close', inverted)``."""

    def __init__(self, code: int, n_open: int, n_close: int) -> None:
        self.code, self.n_open, self.n_close = code, n_open, n_close
        self.window, self.count, self.last, self.opened = 0, 0, None, None
        self.index = -1
        self.events: List[Tuple[int, str, bool]] = []

    def bit(self, b: int) -> None:
        self.index += 1
        self.window = (self.window >> 1) | (b << (NBITS - 1))
        m = match(self.window, self.code) if self.index >= NBITS - 1 else None
        if self.opened is None:
            self.count = self.count + 1 if (m is not None and m == self.last) else (
                0 if m is None else 1)
            self.last = m
            if self.count == self.n_open:
                self.opened, self.count = m, 0
                self.events.append((self.index, "open", m))
        else:
            self.count = 0 if m == self.opened else self.count + 1
            if self.count == self.n_close:
                self.events.append((self.index, "close", self.opened))
                self.opened, self.count, self.last = None, 0, None

    def feed(self, bits: Iterable[int]) -> "Receiver":
        for b in bits:
            self.bit(b)
        return self
