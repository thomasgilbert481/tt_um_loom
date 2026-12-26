"""ACARS (Aircraft Communications Addressing and Reporting System) VHF
air-ground link at baseband: reference models for firmware/acars_tx.loom
and acars_rx.loom.

Written from public descriptions of ARINC 618, not from the firmware.
ARINC 618 itself is not free and was **not read**. What was read
(2026-12-26), and what each source gives:

* Wavecom decoder online help, "ACARS" page
  (wavecom.ch/content/ext/DecoderOnlineHelp/worddocuments/acars.htm): the
  block layout (pre-key of 16 characters of binary ones; bit sync "+" "*";
  character sync SYN SYN; SOH; mode 1; address 7; technical acknowledgement
  1; label 2; block identifier 1; STX, or ETX if there is no text; text, at
  most 220 characters; suffix ETX for a single or last block, else ETB; a
  16-bit block check sequence; BCS suffix DEL), "2400 bps NRZI coded
  coherent audio frequency MSK ... on AM", centre 1800 Hz, shift 1200 Hz,
  7-bit ASCII with bit 8 an odd parity bit, LSB first, and "The pre-key
  sequence and the BCS have no parity bits".
* Stanford EE179 Lab 8 (web.stanford.edu/~pauly/ee179/Lab8.html): a
  1200 Hz symbol is a half sine and a 2400 Hz symbol a whole sine of one
  2400 Hz symbol period, joined without discontinuities and decodable in
  either polarity; NRZI: a 2400 Hz symbol means the bit is the same as the
  one before, 1200 Hz that it flipped, the decoder starting from 1; bytes
  LSB first; parity odd ("contrary to many web sources"); the frame start
  "+" "*" SYN SYN SOH, and 13 symbols of 1200 Hz after the pre-key.
* acarsdec (github.com/TLeconte/acarsdec), acars.c and syndrom.h: the
  receiver's state machine waits for SYN (or its complement, an inverted
  line) twice, then SOH, then stores every byte up to and including ETX
  (0x83 with its parity bit) or ETB (0x97), then two BCS bytes, and ignores
  the byte after them (the DEL). The BCS check runs ``crc = 0`` and
  ``update_crc`` (``crc = (crc >> 8) ^ table[(crc ^ c) & 0xff]``, table entry
  1 = 0x1189, the reflected polynomial 0x1021) over every stored byte,
  parity bits included, then over the two BCS bytes; the block is good iff
  the result is 0. A byte with an even number of ones is a parity error.
  That is CRC-16/KERMIT (RevEng catalogue: width 16, poly 0x1021, init 0,
  refin and refout true, xorout 0, check 0x2189, residue 0), the low byte
  of the BCS sent first.

Derived here, not stated by any source: with the phase continuous and a
symbol of 2400 Hz one whole cycle and of 1200 Hz one half cycle, the
phase advances by a multiple of pi in every symbol, so every symbol
boundary is a zero crossing, and a 2400 Hz symbol has one more in its
middle. The sign of the wave, the square wave a limiter or the transmitter
sees, therefore has a transition at every bit boundary and one in the
middle of every bit that equals the bit before it: biphase mark code of
``s_k = not (b_k xor b_k-1)``. The "13 symbols of 1200 Hz" of the Stanford
page follow from it (``frame_bits`` below), which checks the reading.

Unchecked (no free source): the time from the transmitter keying to the
first pre-key bit, and the field contents (mode characters, address
padding, labels); the models take what they are given. The pre-key is sent
as 16 bytes of 0xFF (128 ones), the reading of "binary ones".
"""

from __future__ import annotations

import dataclasses
from typing import List, Optional, Sequence, Tuple

from .bench import Drive, Model, PinSpec, pad_of
from .irig import EdgeRecorder, Wire                     # noqa: F401 (re-exported)

SOH, STX, ETX, ETB, SYN, DEL = 0x01, 0x02, 0x03, 0x17, 0x16, 0x7F
PLUS, STAR = 0x2B, 0x2A
PREKEY = 16                     # characters of binary ones
TEXT_MAX = 220
HEADER = 12                     # mode 1, address 7, ack 1, label 2, block id 1
BIT_RATE = 2400


def parity(c: int) -> int:
    """The 7-bit character ``c`` with its odd parity bit in bit 7."""
    c &= 0x7F
    return c | (0x80 if bin(c).count("1") % 2 == 0 else 0)


def parity_ok(b: int) -> bool:
    return bin(b & 0xFF).count("1") % 2 == 1


def crc_kermit(data: Sequence[int], crc: int = 0) -> int:
    """CRC-16/KERMIT, the BCS, bit by bit (reflected 0x1021 = 0x8408)."""
    for byte in data:
        crc ^= byte & 0xFF
        for _ in range(8):
            crc = (crc >> 1) ^ (0x8408 if crc & 1 else 0)
    return crc


assert crc_kermit(b"123456789") == 0x2189              # the catalogue check


def header(mode: str, address: str, ack: str, label: str, block_id: str) -> str:
    """The 12 header characters; the address is right-aligned in 7
    characters, padded with '.' as decoders print it (unchecked)."""
    assert len(mode) == 1 and len(ack) == 1 and len(label) == 2 and len(block_id) == 1
    assert len(address) <= 7
    return mode + address.rjust(7, ".") + ack + label + block_id


def block_bytes(head: str, text: str = "", etb: bool = False) -> List[int]:
    """Mode .. the end character, parity set: what the BCS covers."""
    assert len(head) == HEADER and len(text) <= TEXT_MAX
    chars = [ord(c) for c in head]
    if text:
        chars += [STX] + [ord(c) for c in text] + [ETB if etb else ETX]
    else:
        chars += [ETX]
    return [parity(c) for c in chars]


def frame_bytes(head: str, text: str = "", etb: bool = False) -> List[int]:
    """Every byte on the wire: pre-key, + * SYN SYN SOH, the block, the
    BCS (low byte first, no parity) and DEL."""
    blk = block_bytes(head, text, etb)
    bcs = crc_kermit(blk)
    return ([0xFF] * PREKEY + [parity(c) for c in (PLUS, STAR, SYN, SYN, SOH)]
            + blk + [bcs & 0xFF, bcs >> 8, parity(DEL)])


def bits_of(data: Sequence[int]) -> List[int]:
    return [(b >> i) & 1 for b in data for i in range(8)]


def bytes_of(bits: Sequence[int]) -> List[int]:
    return [sum(bits[8 * k + i] << i for i in range(8)) for k in range(len(bits) // 8)]


def symbols(bits: Sequence[int], prev: int = 1) -> List[int]:
    """1 for a 2400 Hz symbol (bit equals the one before), 0 for 1200 Hz."""
    out = []
    for b in bits:
        out.append(int(b == prev))
        prev = b
    return out


def msk_halves(bits: Sequence[int], level: int = 0, prev: int = 1) -> List[int]:
    """The sign wave, one level per half-bit: a toggle at every bit start,
    and in the middle of every 2400 Hz bit."""
    out = []
    for s in symbols(bits, prev):
        level ^= 1
        out.append(level)
        if s:
            level ^= 1
        out.append(level)
    return out


def frame_bits(head: str, text: str = "", etb: bool = False) -> List[int]:
    return bits_of(frame_bytes(head, text, etb))


# the Stanford page's check: after the pre-key's ones, 2 symbols of 2400 Hz
# then 13 of 1200 Hz ("+" 0xAB, "*" 0x2A, LSB first)
_s = symbols(bits_of([0xFF, parity(PLUS), parity(STAR)]))[8:]
assert _s[:15] == [1, 1] + [0] * 13 and _s[15] == 1, _s


# ---------------------------------------------------------------- the line
class MskSource(Model):
    """Drives a receiver pin with the sign wave of ``bits`` at ``half``
    clocks a half-bit (a float; edges rounded from the burst's start, so
    they do not drift), each half-bit scaled by ``1 / speed`` (1.01 is a
    transmitter 1 % fast). :attr:`edges` lists every edge's cycle."""

    def __init__(self, pin: PinSpec, level: int = 0) -> None:
        self.pad = pad_of(pin)
        self.level = level
        self.free_at = 0
        self.edges: List[int] = []
        self._changes: List[Tuple[int, int]] = []

    def send(self, bits: Sequence[int], half: float, at: int, speed: float = 1.0,
             prev: int = 1) -> int:
        start = max(int(at), self.free_at)
        level = self._changes[-1][1] if self._changes else self.level
        when = float(start)
        for lv in msk_halves(bits, level, prev):
            c = start + int(round(when - start))
            if lv != level:
                self._changes.append((c, lv))
                self.edges.append(c)
                level = lv
            when += half / speed
        # the edge that ends the last bit, so its length can be measured
        c = start + int(round(when - start))
        self._changes.append((c, level ^ 1))
        self.edges.append(c)
        self.free_at = c
        return start

    def drive(self, drive: Drive, cycle: int) -> None:
        changes = self._changes
        while changes and changes[0][0] <= cycle:
            self.level = changes.pop(0)[1]
        drive.set(self.pad, self.level)


def bits_from_edges(edges: Sequence[Tuple[int, int]], start: int, half: float,
                    nbits: int, prev: int = 1) -> List[int]:
    """The strict checker for a transmitter: every edge must be on the
    half-bit grid ``start + n * half`` (rounded to the clock), with one at
    every bit boundary; a bit with an edge in its middle is a 2400 Hz
    symbol, the same bit as the one before, else the bit flipped (NRZI,
    starting from ``prev``). Raises AssertionError at the first edge off
    the grid or a missing boundary edge."""
    grid = {start + int(round(n * half)): n for n in range(2 * nbits + 1)}
    for c, _ in edges:
        assert c in grid, "edge at cycle %d is off the half-bit grid" % c
    at = {c for c, _ in edges}
    bits = []
    for k in range(nbits):
        b0 = start + int(round(2 * k * half))
        assert b0 in at, "no edge at the start of bit %d (cycle %d)" % (k, b0)
        same = (start + int(round((2 * k + 1) * half))) in at
        prev = prev if same else prev ^ 1
        bits.append(prev)
    return bits


# ------------------------------------------------------------ the receiver
@dataclasses.dataclass
class Block:
    """A received block: the bytes from mode to the end character as sent
    (parity bits in place), the BCS as received, and the checks."""

    data: List[int]
    bcs: int

    @property
    def parity_errors(self) -> int:
        return sum(not parity_ok(b) for b in self.data)

    @property
    def bcs_ok(self) -> bool:
        return crc_kermit(self.data + [self.bcs & 0xFF, self.bcs >> 8]) == 0

    @property
    def text(self) -> str:
        return "".join(chr(b & 0x7F) for b in self.data)


def parse(stream: Sequence[int]) -> Optional[Block]:
    """acarsdec's reading of a byte stream: SYN SYN, SOH, bytes up to ETX
    or ETB (parity stripped for the test), two BCS bytes."""
    for i in range(len(stream) - 2):
        if stream[i] == SYN and stream[i + 1] == SYN and stream[i + 2] == SOH:
            j = i + 3
            while j < len(stream) and (stream[j] & 0x7F) not in (ETX, ETB):
                j += 1
            if j + 2 >= len(stream):
                return None
            return Block(list(stream[i + 3:j + 1]), stream[j + 1] | stream[j + 2] << 8)
    return None


def rx_words(data: Sequence[int], bcs: int) -> List[int]:
    """What acars_rx.loom reports for a block: one word per byte from mode
    to the end character, the byte as received with bit 8 set if its
    parity is wrong; then the end word, 0x8000 | 0x4000 if the BCS is wrong
    | the count of parity errors."""
    blk = Block(list(data), bcs)
    out = [b | (0 if parity_ok(b) else 0x100) for b in data]
    return out + [0x8000 | (0 if blk.bcs_ok else 0x4000) | blk.parity_errors]


def tx_words(head: str, text: str = "", etb: bool = False) -> List[int]:
    """acars_tx.loom's host words for one block: the command (bits 7:0 the
    text length, bit 8 ETB), six header words, the text two characters a
    word (first in bits 7:0)."""
    def pairs(s: str) -> List[int]:
        s = s + ("\0" if len(s) % 2 else "")
        return [ord(s[k]) | ord(s[k + 1]) << 8 for k in range(0, len(s), 2)]
    return [len(text) | (0x100 if etb else 0)] + pairs(head) + (pairs(text) if text else [])
