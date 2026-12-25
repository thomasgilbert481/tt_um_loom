"""Reference model: the CCSDS telecommand CLTU with BCH coding.

Written from the primary source, read on 2026-12-25 (a copy kept outside the
repo): CCSDS 231.0-B-4, "TC Synchronization and Channel Coding",
Recommended Standard (Blue Book), issue 4, July 2021, free from ccsds.org.

* 1.6.2: the first bit of a field to be transmitted is "Bit 0"; a binary
  value is sent most significant bit first.
* 3.2.1, figure 3-1: a BCH codeword is 8 octets: 56 information bits, the
  complements of the 7 parity bits P0..P6 (3.2.2), and a filler bit F0
  that is always 0 (3.2.3).
* 3.3.2: the (63,56) modified BCH code, g(x) = x^7 + x^6 + x^2 + 1; figure
  3-2's encoder starts from zero and shifts the 56 information bits in,
  P0 (the x^6 stage, the highest degree) is sent first.
* 3.4.1, 3.4.2: fill bits complete the last codeword, alternating ones and
  zeros starting with a zero (the octet 0x55); 3.4.3: added either before
  or after randomization (this model and the programs add it after: the
  fill is not randomized).
* 3.5: a decoder works in triple-error-detecting (TED) or single-error-
  correcting (SEC) mode; SEC corrects one bit and detects two.
* 5.2.2.2: the start sequence, 16 bits 1110 1011 1001 0000 (0xEB90).
* 5.2.4.1: the tail sequence, 64 bits, "C5C5 C5C5 C5C5 C579" in the note.
  The bit drawing above that note shows nine octets (eight 11000101 and
  01111001), which is 72 bits and contradicts both the text's "64-bit
  pattern" and the note; this model follows the text and the note.
* 5.3, tables 5-1 and 5-2: the receiver searches bit by bit (S2), decodes
  codewords (S3) until one is rejected (E4); with a tail sequence the
  search may resume at the end of the rejected codeword. Note 1: no error
  is allowed in the start sequence in TED mode, one in SEC mode (also
  table 8-2, "Allowed Number of Errors in Start Sequence 0,1"). Note 2:
  with BCH it is standard practice to stop on codeword rejection at the
  tail.
* 6.2: the pseudo-randomizer h(x) = x^8 + x^6 + x^4 + x^3 + x^2 + x + 1,
  period 255, first 40 bits 1111 1111 0011 1001 1001 1110 0101 1010 0110
  1000; 6.3.1: preset to all ones at the start of the transfer frame and
  XORed with the frame only (randomization precedes encoding); 6.3.3:
  removed after decoding, preset at the start sequence and after any
  rejected codeword.
* 7.2.2: the acquisition sequence alternates ones and zeros, preferred
  minimum 16 octets; 7.2.4: the idle sequence alternates too; 7.5.2:
  PLOP-2 recommends at least one idle octet between CLTUs.

Independent check of the code (not of this model's reading): Yamcs,
yamcs-core/src/test/java/org/yamcs/tctm/ccsds/error/BchCltuGeneratorTest.java
(read 2026-12-25), ``testBch`` (four codewords with their parity octets)
and ``testCltu2`` (a 36-octet frame, not randomized, to a whole CLTU).
:data:`YAMCS_BCH` and :data:`YAMCS_CLTU2` hold those vectors.

The physical layer is outside 231.0 (it leaves it to CCSDS 401, which was
not read). Loom's programs use a synchronous baseband: NRZ-L data and a
bit clock, data changing on the clock's falling edge and sampled on its
rising edge, as a bit synchronizer hands a decoder its output (231.0
table 5-2, E1: the decoder starts once "bit lock is achieved"). That
choice is Loom's, not the standard's.
"""

from __future__ import annotations

from collections import deque
from typing import Dict, List, Optional, Sequence, Tuple

from tools.protomodels.bench import Drive, Lines, Model, PinSpec, pad_of

START = 0xEB90                                  # 5.2.2.2
TAIL = bytes.fromhex("C5C5C5C5C5C5C579")        # 5.2.4.1 (note)
FILL = 0x55                                     # 3.4.2
ALT = 0x55                                      # 7.2.2, 7.2.4 (one choice)
G = 0b11000101                                  # 3.3.2: x^7 + x^6 + x^2 + 1
BTG_FIRST40 = "1111111100111001100111100101101001101000"   # 6.2
INFO = 7                                        # octets of information
CRC_POLY = (G & 0x7F) << 9                      # the CRC unit's register form

YAMCS_BCH = [bytes.fromhex(h) for h in (
    "22F600FF00421A12", "8CC00E010D19065A", "301B000900820054",
    "10E4C1555555553E")]
YAMCS_FRAME2 = bytes.fromhex(
    "22F60023008200 0F001DFF000000 000F001EFF0000 00000F001FFF00"
    "0000000FAC8F00 68".replace(" ", ""))
YAMCS_CLTU2 = bytes.fromhex(
    "EB90 22F60023008200 24 0F001DFF000000 34 000F001EFF0000 10"
    "00000F001FFF00 D8 0000000FAC8F00 90 68555555555555 06"
    "C5C5C5C5C5C5C579".replace(" ", ""))


def bits_of(data: bytes) -> List[int]:
    """Octets to bits, most significant first (1.6.2)."""
    return [(b >> (7 - i)) & 1 for b in data for i in range(8)]


def bytes_of(bits: Sequence[int]) -> bytes:
    assert len(bits) % 8 == 0
    return bytes(sum(bits[i + j] << (7 - j) for j in range(8))
                 for i in range(0, len(bits), 8))


def btg(n: int) -> List[int]:
    """The first ``n`` bits of the pseudo-random sequence (6.2): the
    register preset to all ones, a[k+8] = a[k+6]^a[k+4]^a[k+3]^a[k+2]^
    a[k+1]^a[k], which h(x) gives and the 40 bits of 6.2 confirm."""
    a = [1] * 8
    while len(a) < n:
        k = len(a) - 8
        a.append(a[k + 6] ^ a[k + 4] ^ a[k + 3] ^ a[k + 2] ^ a[k + 1] ^ a[k])
    return a[:n]


def randomize(data: bytes) -> bytes:
    """XOR with the sequence from its start (6.3.1); its own inverse."""
    return bytes_of([b ^ r for b, r in zip(bits_of(data), btg(8 * len(data)))])


def bch_remainder(bits: Sequence[int]) -> int:
    """The remainder of bits(x) * x^7 by g(x), figure 3-2's register,
    as 7 bits with P0 (the x^6 coefficient) in bit 6."""
    r = 0
    for x in bits:
        fb = ((r >> 6) & 1) ^ x
        r = (r << 1) & 0x7F
        if fb:
            r ^= G & 0x7F
    return r


def encode_block(info: bytes) -> bytes:
    """Seven octets to a codeword: the complemented parity and F0 = 0."""
    assert len(info) == INFO
    return bytes(info) + bytes([((~bch_remainder(bits_of(info))) & 0x7F) << 1])


def syndrome(block: bytes) -> int:
    """The 7-bit syndrome of a received codeword (F0 ignored): 0 when the
    remainder of the information matches the uncomplemented parity."""
    return bch_remainder(bits_of(block[:INFO])) ^ ((~block[INFO] >> 1) & 0x7F)


def single_error_syndromes() -> Dict[int, int]:
    """syndrome -> transmitted bit index t (0..55 information, 56..62
    parity) of the one error that gives it: x^(62 - t) mod g(x)."""
    out = {}
    for t in range(63):
        bits = [0] * 63
        bits[t] = 1
        s = bch_remainder(bits[:56]) ^ int("".join(map(str, bits[56:])), 2)
        assert s not in out
        out[s] = t
    return out


def decode_block(block: bytes, mode: str = "SEC") -> Tuple[str, bytes]:
    """3.5: ("ok" | "corrected" | "rejected", the seven octets)."""
    s = syndrome(block)
    if s == 0:
        return "ok", bytes(block[:INFO])
    if mode == "TED":
        return "rejected", bytes(block[:INFO])
    t = single_error_syndromes().get(s)
    if t is None:
        return "rejected", bytes(block[:INFO])
    info = bytearray(block[:INFO])
    if t < 56:
        info[t // 8] ^= 0x80 >> (t % 8)
    return "corrected", bytes(info)


def build(frame: bytes, randomized: bool = True) -> bytes:
    """The CLTU (5.2): start, codewords, tail. Randomization before the
    encoding (6.3.1), fill after it (3.4.3)."""
    data = randomize(frame) if randomized else bytes(frame)
    data += bytes([FILL]) * (-len(data) % INFO)
    out = START.to_bytes(2, "big")
    for i in range(0, len(data), INFO):
        out += encode_block(data[i:i + INFO])
    return out + TAIL


def line_bits(frame: bytes, randomized: bool = True, acq: int = 16,
              idle: int = 1) -> List[int]:
    """What a sender puts on the line for one CLTU under PLOP-2 (7.5):
    ``acq`` octets of the alternating acquisition sequence, the CLTU,
    ``idle`` octets of idle sequence."""
    return bits_of(bytes([ALT]) * acq + build(frame, randomized)
                   + bytes([ALT]) * idle)


class Received:
    """One CLTU as the receiver of 5.3 saw it."""

    def __init__(self, start_bit: int, start_errors: int) -> None:
        self.start_bit = start_bit          # bit index of the first codeword
        self.start_errors = start_errors
        self.blocks: List[Tuple[str, bytes]] = []   # accepted codewords
        self.end_syndrome: Optional[int] = None     # of the rejected one

    @property
    def data(self) -> bytes:
        return b"".join(info for _, info in self.blocks)


def receive(bits: Sequence[int], mode: str = "SEC",
            randomized: bool = True) -> List[Received]:
    """The CLTU reception logic of 5.3 over a bit stream: search bit by
    bit (one start-sequence error allowed in SEC, none in TED), decode
    until a codeword is rejected, then search again from the end of that
    codeword; derandomize the accepted information (6.3.3)."""
    tol = 1 if mode == "SEC" else 0
    out: List[Received] = []
    i, n = 0, len(bits)
    window = fresh = 0
    while i < n:
        window = ((window << 1) | bits[i]) & 0xFFFF
        i += 1
        fresh += 1                  # bits since the search (re)started
        if fresh < 16 or bin(window ^ START).count("1") > tol:
            continue
        cltu = Received(i, bin(window ^ START).count("1"))
        out.append(cltu)
        rnd = btg(56 * ((n - i) // 64 + 1)) if randomized else None
        k = 0
        while i + 64 <= n:
            block = bytes_of(bits[i:i + 64])
            i += 64
            status, info = decode_block(block, mode)
            if status == "rejected":    # E4; the search resumes here
                cltu.end_syndrome = syndrome(block)
                break
            if rnd is not None:
                info = bytes_of([b ^ r for b, r in
                                 zip(bits_of(info), rnd[56 * k:56 * k + 56])])
            cltu.blocks.append((status, info))
            k += 1
        window = fresh = 0
    return out


def sec_table() -> List[int]:
    """cltu_rx.loom's correction table: entry ``s >> 1`` for every odd-
    weight syndrome ``s`` (one error always gives odd weight, since g(x)
    has the factor x + 1): the information bit index t (0..55), 62 for
    an error in a parity bit, 63 for the one odd syndrome no single
    error gives (the tail's, 0x43). 64 entries, packed two a word, entry
    2i in bits 7:0."""
    single = single_error_syndromes()
    entries = []
    for half in range(64):
        s = half << 1 | (bin(half).count("1") & 1 ^ 1)   # odd weight
        t = single.get(s)
        entries.append(63 if t is None else (t if t < 56 else 62))
    return [entries[i] | entries[i + 1] << 8 for i in range(0, 64, 2)]


# ------------------------------------------------------------ pin models
class SyncSource(Model):
    """A synchronous sender: drives ``data`` and ``clock`` from ``bits``,
    a bit every ``2 * half`` clocks from cycle ``t0``: the clock falls and
    the data changes at the bit's start, the clock rises ``half`` later.
    Clock low and data ``idle`` before and after."""

    def __init__(self, data: PinSpec, clock: PinSpec, bits: Sequence[int],
                 half: int, t0: int, idle: int = 0) -> None:
        self.dpad, self.cpad = pad_of(data), pad_of(clock)
        self.bits, self.half, self.t0, self.idle = list(bits), half, t0, idle
        self.end_cycle = t0 + 2 * half * len(self.bits)

    def drive(self, drive: Drive, cycle: int) -> None:
        k, r = divmod(cycle - self.t0, 2 * self.half)
        if cycle < self.t0 or k >= len(self.bits):
            drive.set(self.dpad, self.idle)
            drive.set(self.cpad, 0)
            return
        drive.set(self.dpad, self.bits[k])
        drive.set(self.cpad, 1 if r >= self.half else 0)

    @property
    def done(self) -> bool:
        return False


class SyncRecorder(Model):
    """Watches a data pad and a clock pad: ``bits`` are the data levels
    at every rising clock edge (the first cycle the clock is high),
    ``rises``/``falls`` the cycles of the clock edges and ``changes`` the
    cycles where the data changed."""

    def __init__(self, data: PinSpec, clock: PinSpec) -> None:
        self.dpad, self.cpad = pad_of(data), pad_of(clock)
        self.bits: List[int] = []
        self.rises: List[int] = []
        self.falls: List[int] = []
        self.changes: List[int] = []
        self._c = self._d = 0

    def observe(self, lines: Lines) -> None:
        c, d = lines.get(self.cpad), lines.get(self.dpad)
        if d != self._d:
            self.changes.append(lines.cycle)
        if c and not self._c:
            self.rises.append(lines.cycle)
            self.bits.append(d)
        if self._c and not c:
            self.falls.append(lines.cycle)
        self._c, self._d = c, d


class Wire(Model):
    """A board wire: ``dst`` follows ``src`` one clock later."""

    def __init__(self, src: PinSpec, dst: PinSpec) -> None:
        self.src, self.dst = pad_of(src), pad_of(dst)
        self.level = 0

    def drive(self, drive: Drive, cycle: int) -> None:
        drive.set(self.dst, self.level)

    def observe(self, lines: Lines) -> None:
        self.level = lines.get(self.src)


def find_cltus(bits: Sequence[int]) -> List[bytes]:
    """Every CLTU in a recorded bit stream, as octets from the start
    sequence to the end of the tail: an exact start match, then octets to
    the first exact tail (a checker for a sender, not a receiver)."""
    out, i, raw = [], 0, list(bits)
    start = bits_of(START.to_bytes(2, "big"))
    tail = bits_of(TAIL)
    while i + 16 <= len(raw):
        if raw[i:i + 16] != start:
            i += 1
            continue
        j = i + 16
        while j + 64 <= len(raw) and raw[j:j + 64] != tail:
            j += 64
        if j + 64 > len(raw):
            break
        out.append(bytes_of(raw[i:j + 64]))
        i = j + 64
    return out
