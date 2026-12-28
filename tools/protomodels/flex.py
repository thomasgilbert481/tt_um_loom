"""FLEX paging (Motorola), 1600 bit/s 2-level FSK, one frame: reference
model of the frame, the BCH(31,21) words, the block interleaver, a numeric
page to a short address, a line recorder and a decoder.

The FLEX standard (ARIB STD-43A, TIA-1074) is not free and was not read.
Written from the open implementations in multimon-ng (github.com/EliasOenal/
multimon-ng, master as fetched 2026-12-27; demod_flex.c at commit 1885e75),
never from ``firmware/flex_*.loom``. Line numbers are of those files:

* ``demod_flex.c`` (the decoder, adapted from GNU Radio's gr-pager):
  - 122 the sync marker ``0xA6C6AAAA``; 341-366 the 64-bit sync is
    ``AAAA:A6C6AAAA:CCCC`` with ``CCCC = ~AAAA``; 398 ``AAAA = 0x870C`` is
    1600 bit/s 2-level; 370-375 a sync bit is 1 for the low symbols
    (``sym < 2``) while a data bit is 1 for the high ones (424-427,
    1260): the sync is sent inverted relative to the data bits.
  - 1386-1393 16 bits of dotting after the sync, then the 32-bit frame
    information word (FIW), least significant bit first (424-427).
  - 432-450 the FIW: checksum 3:0, cycle 7:4, frame 14:8, bits 20:15;
    the four nibbles 3:0..19:16 plus bit 20 sum to 0xF (mod 16).
  - 459 a frame is 4 * 60 / 128 s = 1.875 s (128 frames in a 4-minute
    cycle). 1411 sync 2 is 25 ms (40 bits at 1600). 1426 the data part is
    1760 ms (2816 bits = 88 words of 32).
  - 1273 the interleaver: data bit ``n`` goes to word
    ``(n >> 5 & ~7) | (n & 7)``, each word filling from its bit 0: 11
    blocks of 8 words, bit ``b`` of words 0..7 of a block, then bit
    ``b + 1``.
  - 1047-1048 the block information word (BIW): the address field starts
    at word ``((biw >> 8) & 3) + 1`` and the vector field at
    ``(biw >> 10) & 0x3F``. 999 a short address is ``capcode + 0x8000``.
    1091 the vector type is bits 6:4 (3 = standard numeric, enum at 141).
  - 716-800 a numeric page: message start in vector bits 13:7, words - 1
    in bits 16:14; 4-bit digits least significant bit first from bit 2 of
    the first message word (784: skip 2), across words; 718 the digit
    table; ``0xC`` is the space used as fill.
* ``demod_flex_next.c`` (the newer decoder, which cites ARIB STD-43A by
  section; the sections were not read): 2412 the digit table
  ``0123456789.U -][``; 2417-2420 and 2456 the numeric K checksum, K3-K0
  in vector bits 20:17 and K5K4 in bits 1:0 of the first message word;
  2466-2499 its formula; 3207-3216 the BIW fields (priority 7:4, carry
  17:16, collapse 20:18); 3201 the BIW carries a 4-bit checksum (its rule
  is taken to be the FIW's: unchecked, only gen_flex.c's vector shows it).
* ``gen_flex.c`` (multimon-ng's own FLEX generator, public domain):
  56-64 a word is 21 data bits, 10 BCH bits 30:21, even parity bit 31;
  166-187 the vector checksum (the FIW's rule); 292-298 the sync goes out
  most significant bit first, inverted, after alternating bits starting
  with 0; 300-302 dotting ``0101...``; 307-313 sync 2 is BS2 ``0101``,
  ``C = 0xED84``, ``1010``, ``0x127B`` (also demod_flex_next.c 205-210,
  "ARIB STD-43A Table 3.2-6"); 316-320 the interleaved data; 372 and 401
  idle words ``0x0AAAAA`` (even word numbers) and ``0x155555`` (odd).
  gen_flex.c sends 960 preamble bits and 64 trailing bits (its own choice
  for its decoder); a 1.875 s frame leaves 3000 - 2968 = 32 bits before
  the sync (derived here, unchecked against the standard).
* ``bch.c``: 33-50 the code is BCH(31,21) over GF(2^5) with x^5+x^2+1;
  140-176 and 355-395 data bit 0 enters the divider first and parity bit
  21 is the remainder's highest coefficient. The generator is
  x^10+x^9+x^8+x^6+x^5+x^3+1, POCSAG's (checked below by building it the
  way bch.c does).

Figures only one source gives: the 32-bit preamble (derived), the sync 2
C pattern (gen_flex.c and demod_flex_next.c, same author line), the idle
words (gen_flex.c), the BIW checksum rule (assumed).
"""

from typing import List, Optional, Sequence, Tuple

from tools.protomodels.bench import Lines, Model, PinSpec, pad_of
from tools.protomodels.pocsag import Player, Wire        # noqa: F401 (the same NRZ pin models)

BIT_RATE = 1600
SYNC_MARKER = 0xA6C6AAAA
MODE_1600_2 = 0x870C
SYNC2_C = 0xED84
WORDS = 88
BLOCKS = 11
FRAME_BITS = 3000                              # 1.875 s at 1600 bit/s
PREAMBLE = 32                                  # 3000 - 2968 (derived)
IDLE_EVEN, IDLE_ODD = 0x0AAAAA, 0x155555
ADDR_OFFSET = 0x8000
TYPE_NUMERIC = 3
DIGITS = "0123456789.U -]["
SPACE = 0xC
MSG_START = 3                                  # BIW, address, vector, message
MAX_MSG_WORDS = 5                              # the message stays in block 0


# --------------------------------------------------------- BCH (bch.c)
def _gf_tables():
    exp, log, e = [0] * 32, [0] * 32, 1
    for i in range(31):
        exp[i], log[e] = e, i
        e <<= 1
        if e & 0x20:
            e ^= 0x25
    return exp, log


def _generator() -> int:
    """g(x) from the roots alpha^1..alpha^4 and their conjugates, as
    bch.c's build_generator_poly does; returned as a bit mask."""
    exp, log = _gf_tables()
    mul = lambda a, b: 0 if not (a and b) else exp[(log[a] + log[b]) % 31]
    roots, seen = [], set()
    for r in range(1, 5):
        v = r
        while v not in seen:
            seen.add(v)
            roots.append(v)
            v = (v * 2) % 31
    g = [1] + [0] * 10
    for deg, r in enumerate(roots):
        a = exp[r]
        for j in range(deg + 1, 0, -1):
            g[j] = g[j - 1] ^ mul(g[j], a)
        g[0] = mul(g[0], a)
    assert all(c in (0, 1) for c in g)
    return sum(c << j for j, c in enumerate(g))


GENERATOR = _generator()
assert GENERATOR == 0x769


def bch_parity(data21: int) -> int:
    """The 10 check bits (codeword bits 30:21) of 21 data bits: data bit 0
    is the coefficient of x^30, bit 20 of x^10 (bch.c, data bit 0 enters
    first); parity bit 21 + p is the remainder's x^(9 - p)."""
    r = 0
    for k in range(21):
        fb = ((data21 >> k) & 1) ^ ((r >> 9) & 1)
        r = (r << 1) & 0x3FF
        if fb:
            r ^= GENERATOR & 0x3FF
    return sum(((r >> (9 - p)) & 1) << p for p in range(10))


def ones(v: int) -> int:
    return bin(v).count("1")


def word(data21: int) -> int:
    """A 32-bit FLEX word: data 20:0, BCH 30:21, even parity 31."""
    cw = (data21 & 0x1FFFFF) | (bch_parity(data21 & 0x1FFFFF) << 21)
    return cw | ((ones(cw) & 1) << 31)


def is_valid(w: int) -> bool:
    return word(w & 0x1FFFFF) == w


def correct(w: int) -> Tuple[Optional[int], int]:
    """(corrected word, bit errors) for up to two errors in bits 30:0 (as
    bch.c corrects) plus the parity bit; (None, -1) beyond that."""
    for n, flips in ((0, [0]), (1, [1 << i for i in range(32)]),
                     (2, [(1 << i) | (1 << j) for i in range(32) for j in range(i)])):
        for f in flips:
            if is_valid(w ^ f):
                return w ^ f, n
    return None, -1


# --------------------------------------------------------- the words
def checksum4(data21: int) -> int:
    """Set bits 3:0 so that the nibbles 3:0 .. 19:16 and bit 20 sum to 0xF
    mod 16 (demod_flex.c 432-450 for the FIW; gen_flex.c 166-187 for the
    vector; assumed for the BIW)."""
    d = data21 & 0x1FFFF0
    s = sum((d >> (4 * i)) & 0xF for i in range(1, 5)) + ((d >> 20) & 1)
    return d | ((0xF - s) & 0xF)


def fiw(cycle: int, frame: int) -> int:
    return checksum4(((cycle & 0xF) << 4) | ((frame & 0x7F) << 8))


def biw(aoffset: int = 1, voffset: int = 2) -> int:
    """Address field from word ``aoffset`` (the field holds aoffset - 1),
    vector field from ``voffset``; priority, carry and collapse 0."""
    return checksum4(((aoffset - 1) & 3) << 8 | (voffset & 0x3F) << 10)


def address(capcode: int) -> int:
    """A short address (demod_flex.c 989-999): 0x8001 .. 0x1E0000."""
    aw = capcode + ADDR_OFFSET
    assert 0x8001 <= aw <= 0x1E0000, "not a short address"
    return aw


def numeric_codes(text: str) -> List[int]:
    return [DIGITS.index(c) for c in text]


def numeric_words(codes: Sequence[int]) -> Tuple[List[int], int]:
    """The message words of a standard numeric page and its 6-bit K: two
    K bits, then the digits least significant bit first, spaces to the end
    of the last word (demod_flex.c 716-800); K over the words with K5K4
    zero (demod_flex_next.c 2466-2499). K5K4 go in bits 1:0 of word 0."""
    bits = [0, 0]
    for c in codes:
        bits += [(c >> i) & 1 for i in range(4)]
    n = (len(bits) + 20) // 21
    while len(bits) < 21 * n:
        bits += [(SPACE >> (i % 4)) & 1 for i in range(4)][: 21 * n - len(bits)]
    words = [sum(b << i for i, b in enumerate(bits[21 * k: 21 * k + 21])) for k in range(n)]
    s = sum((w & 0xFF) + ((w >> 8) & 0xFF) + ((w >> 16) & 0x1F) for w in words) & 0xFF
    k = ~((s & 0x3F) + (s >> 6)) & 0x3F
    words[0] |= k >> 4
    return words, k


def vector_numeric(start: int, nwords: int, k: int) -> int:
    return checksum4(TYPE_NUMERIC << 4 | (start & 0x7F) << 7
                     | ((nwords - 1) & 7) << 14 | (k & 0xF) << 17)


def frame_data(capcode: int, codes: Sequence[int]) -> List[int]:
    """The 88 data words (21 bits each) of a frame carrying one numeric
    page: BIW, address, vector, the message, idle fill."""
    msg, k = numeric_words(codes)
    assert 1 <= len(msg) <= MAX_MSG_WORDS
    words = [biw(1, 2), address(capcode), vector_numeric(MSG_START, len(msg), k)] + msg
    words += [IDLE_EVEN if i % 2 == 0 else IDLE_ODD for i in range(len(words), WORDS)]
    return words


def interleave(words: Sequence[int]) -> List[int]:
    """88 words (32 bits) to 2816 bits: per block, bit b of words 0..7."""
    out = []
    for blk in range(BLOCKS):
        for b in range(32):
            out += [(words[8 * blk + w] >> b) & 1 for w in range(8)]
    return out


def deinterleave(bits: Sequence[int]) -> List[int]:
    words = [0] * (len(bits) // 32)
    for n, v in enumerate(bits):
        words[((n >> 5) & ~7) | (n & 7)] |= v << ((n >> 3) & 31)
    return words


def msb(value: int, n: int) -> List[int]:
    return [(value >> (n - 1 - i)) & 1 for i in range(n)]


def lsb(value: int, n: int) -> List[int]:
    return [(value >> i) & 1 for i in range(n)]


SYNC1 = [1 - b for b in msb(MODE_1600_2 << 48 | SYNC_MARKER << 16 | (MODE_1600_2 ^ 0xFFFF), 64)]
DOTTING = [i & 1 for i in range(16)]
SYNC2 = [0, 1, 0, 1] + msb(SYNC2_C, 16) + [1, 0, 1, 0] + msb(SYNC2_C ^ 0xFFFF, 16)


def transmission(capcode: int, codes: Sequence[int], cycle: int = 0, frame: int = 0,
                 preamble: int = PREAMBLE) -> List[int]:
    """The line bits of one frame (1 = the high symbol)."""
    words = [word(d) for d in frame_data(capcode, codes)]
    return ([i & 1 for i in range(preamble)] + SYNC1 + DOTTING
            + lsb(word(fiw(cycle, frame)), 32) + SYNC2 + interleave(words))


def tx_host_words(capcode: int, codes: Sequence[int], cycle: int = 0, frame: int = 0) -> List[int]:
    """The transmitter's INQ words: capcode 15:0; digits in 15:8 and
    capcode 20:16 in 4:0; the FIW fields (cycle 7:4, frame 14:8); then the
    digits four to a word, the first in bits 3:0 (unused nibbles anything)."""
    out = [capcode & 0xFFFF, len(codes) << 8 | (capcode >> 16), fiw(cycle, frame) & 0x7FF0]
    for i in range(0, len(codes), 4):
        out.append(sum(c << (4 * j) for j, c in enumerate(codes[i:i + 4])))
    return out


# --------------------------------------------------------- the decoder
class Page:
    def __init__(self, capcode: int, kind: int, words: List[int], k_ok: bool) -> None:
        self.capcode, self.kind, self.words, self.k_ok = capcode, kind, words, k_ok

    def digits(self) -> List[int]:
        bits = [b for w in self.words for b in lsb(w, 21)][2:]
        return [sum(b << i for i, b in enumerate(bits[j:j + 4])) for j in range(0, len(bits) - 3, 4)]

    def text(self) -> str:
        """The digits, trailing spaces (the fill) removed."""
        return "".join(DIGITS[d] for d in self.digits()).rstrip(" ")


class Frame:
    def __init__(self) -> None:
        self.fiw: Optional[int] = None
        self.words: List[Optional[int]] = []
        self.errors: List[int] = []
        self.pages: List[Page] = []

    @property
    def cycle(self) -> int:
        return (self.fiw >> 4) & 0xF

    @property
    def frame(self) -> int:
        return (self.fiw >> 8) & 0x7F


def find_sync(bits: Sequence[int], start: int = 0) -> Optional[int]:
    """Index of the first bit after a 1600 bit/s 2-level sync 1, with
    fewer than 4 errors in the marker and in the mode code (as
    demod_flex.c 341-366 accepts)."""
    for i in range(start + 64, len(bits) + 1):
        v = 0
        for b in bits[i - 64:i]:
            v = (v << 1) | (1 - b)
        marker, hi, lo = (v >> 16) & 0xFFFFFFFF, v >> 48, (v & 0xFFFF) ^ 0xFFFF
        if ones(marker ^ SYNC_MARKER) < 4 and ones(hi ^ lo) < 4 and ones(hi ^ MODE_1600_2) < 4:
            return i
    return None


def decode(bits: Sequence[int]) -> Optional[Frame]:
    """Decode the first frame in ``bits`` (as many blocks as are there)."""
    i = find_sync(bits)
    if i is None:
        return None
    f = Frame()
    raw = sum(b << k for k, b in enumerate(bits[i + 16:i + 48]))
    fw, _ = correct(raw)
    if fw is None or (sum((fw >> (4 * k)) & 0xF for k in range(5)) + ((fw >> 20) & 1)) & 0xF != 0xF:
        return f
    f.fiw = fw & 0x1FFFFF
    data = list(bits[i + 48 + 40:i + 48 + 40 + 2816])
    data = data[: len(data) // 256 * 256]
    for w in deinterleave(data):
        c, n = correct(w)
        f.words.append(None if c is None else c & 0x1FFFFF)
        f.errors.append(n)
    f.pages = pages(f.words)
    return f


def pages(words: Sequence[Optional[int]]) -> List[Page]:
    """The numeric pages of a frame's words (demod_flex.c 1003-1180)."""
    out: List[Page] = []
    if not words or words[0] is None or words[0] in (0, 0x1FFFFF):
        return out
    b = words[0]
    aoff, voff = ((b >> 8) & 3) + 1, (b >> 10) & 0x3F
    for i in range(aoff, voff):
        j = voff + i - aoff
        if j >= len(words) or words[i] is None or words[j] is None:
            continue
        v = words[j]
        if (v >> 4) & 7 != TYPE_NUMERIC:
            continue
        w1, n = (v >> 7) & 0x7F, ((v >> 14) & 7) + 1
        body = words[w1:w1 + n]
        if len(body) < n or any(w is None for w in body):
            continue
        z = [body[0] & ~3] + list(body[1:])
        s = sum((w & 0xFF) + ((w >> 8) & 0xFF) + ((w >> 16) & 0x1F) for w in z) & 0xFF
        k_ok = (~((s & 0x3F) + (s >> 6)) & 0x3F) == ((body[0] & 3) << 4 | (v >> 17) & 0xF)
        out.append(Page(words[i] - ADDR_OFFSET, TYPE_NUMERIC, list(body), k_ok))
    return out


def bits_from_samples(samples: Sequence[int], rate: float, baud: float = BIT_RATE) -> List[int]:
    """Bits from a baseband recording (positive = 1), read at mid-bit from
    the first transition, for multimon-ng's generated test samples."""
    t0 = next(i for i in range(1, len(samples)) if (samples[i] > 0) != (samples[i - 1] > 0))
    sp = rate / baud
    out, k = [], 0
    while True:
        t = int(t0 + (k + 0.5) * sp)
        if t >= len(samples):
            return out
        out.append(1 if samples[t] > 0 else 0)
        k += 1


def rx_host_words(capcode: int, codes: Sequence[int], cycle: int = 0, frame: int = 0,
                  status: int = 0) -> List[int]:
    """The receiver's OUTQ words for a frame from :func:`transmission`:
    the FIW's bits 15:0; the status (bit k: word k of block 0 failed, bit
    8: the FIW); capcode 15:0; capcode 20:16 and the message words n in
    10:8; then the D = (21 n - 2) // 4 whole digits of the message (fill
    spaces included) four to a word, the first in 3:0, nibbles past D 0xC."""
    msg, _ = numeric_words(codes)
    n = len(msg)
    bits = [b for w in msg for b in lsb(w, 21)][2:]
    d = (21 * n - 2) // 4
    digits = [sum(b << i for i, b in enumerate(bits[4 * j:4 * j + 4])) for j in range(d)]
    digits += [SPACE] * (-d % 4)
    out = [fiw(cycle, frame) & 0xFFFF, status, capcode & 0xFFFF, n << 8 | capcode >> 16]
    out += [sum(c << (4 * j) for j, c in enumerate(digits[i:i + 4])) for i in range(0, d, 4)]
    return out


def bit_index(word_no: int, bit: int, preamble: int = PREAMBLE) -> int:
    """Index in :func:`transmission` of bit ``bit`` of data word
    ``word_no`` (block 0 to 10, interleaved)."""
    return preamble + 64 + 16 + 32 + 40 + 256 * (word_no // 8) + 8 * bit + word_no % 8


# --------------------------------------------------------- pin models


class Line(Model):
    """Records a transmitter's data line and key line. The first bit
    starts one bit time after the key goes up (the program's choice: the
    preamble begins with a 0, so the data line gives no edge there); bits
    are read at mid-bit while the key is up."""

    def __init__(self, data: PinSpec, key: PinSpec) -> None:
        self.pad, self.key_pad = pad_of(data), pad_of(key)
        self.edges: List[Tuple[int, int]] = []
        self.key_edges: List[Tuple[int, int]] = []
        self.level = self.key = 0

    def observe(self, lines: Lines) -> None:
        v, k = lines.get(self.pad), lines.get(self.key_pad)
        if v != self.level:
            self.level = v
            self.edges.append((lines.cycle, v))
        if k != self.key:
            self.key = k
            self.key_edges.append((lines.cycle, k))

    def done(self) -> bool:
        return len(self.key_edges) >= 2

    def t0(self, bit_clocks: float) -> float:
        return self.key_edges[0][0] + bit_clocks

    def bits(self, bit_clocks: float) -> List[int]:
        t0 = self.t0(bit_clocks)
        n = int((self.key_edges[1][0] - t0) / bit_clocks + 0.25)
        out, j, level = [], 0, 0
        for k in range(n):
            t = t0 + (k + 0.5) * bit_clocks
            while j < len(self.edges) and self.edges[j][0] <= t:
                level = self.edges[j][1]
                j += 1
            out.append(level)
        return out

    def check(self, bit_clocks: float, tol_clocks: float = 0.0) -> List[str]:
        """Every data edge while the key is up, and the key's fall, on the
        grid of ``bit_clocks`` from the key's rise, within ``tol_clocks``."""
        bad = []
        t0, off = self.key_edges[0][0], self.key_edges[1][0]
        on_air = [e for e in self.edges if e[0] < off]      # the key down: not sent
        for c, _ in on_air + self.key_edges[1:2]:
            k = round((c - t0) / bit_clocks)
            if abs(c - t0 - k * bit_clocks) > tol_clocks + 0.5:
                bad.append("edge at %d is %.1f clocks off the grid (bit %d)"
                           % (c, c - t0 - k * bit_clocks, k))
        return bad
