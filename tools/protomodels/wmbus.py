"""Wireless M-Bus mode T1 frames at baseband (EN 13757-4, meter to other,
3-out-of-6 chips, frame format A): the reference for
``firmware/wmbus_t_tx.loom`` and ``firmware/wmbus_t_rx.loom``.

Written from the sources below, not from the firmware. EN 13757-4 itself
is a paid standard and was not read; no clause number of it is cited.
Every constant names the free document it was read from:

  [AN067]  Texas Instruments, "AN067: Wireless MBUS Implementation with
           CC1101 and MSP430", SWRA234A (P. Seem, 2008/2009), whose
           Physical and Data Link layer figures it says are "taken from the
           wireless MBUS specification". Read: Table 1 (T-mode meter to
           other is radio link B), Table 6 (link B transmit: 90 / 100 / 110
           kbaud, drift +-1 %), Table 7 (link B receive: 88 / 100 / 112
           kbaud), Table 8 (link B is "3 out of 6 coding", data / baud
           rate 2/3), Table 9 (link B: preamble n*(01), 19 <= n; sync word
           00 0011 1101; postamble n*(01), 2 <= n <= 4; "not data coded"),
           Tables 10-12 (block 1: L, C, M (2), A (6), CRC (2); block 2: CI
           and 15 bytes or less, CRC; further blocks of 16 bytes or less,
           CRC; L counts neither the CRC fields nor itself), 5.4 (the CRC
           polynomial x^16+x^13+x^12+x^11+x^10+x^8+x^6+x^5+x^2+1, initial
           value 0, the final CRC complemented).
  [RTL433] rtl_433, src/devices/m_bus.c (master, read 2026-12-24): lines
           33-55 (the 3-of-6 table, 6 chips to a nibble), 61-75 (high
           nibble first, 12 chips a byte), 79-90 (CRC poly 0x3D65, init 0,
           complemented, the CRC sent high byte first), 1043-1062 (block 1
           is 10 bytes and its CRC covers L to A; M and the A-field
           identification are little-endian), 1064-1082 (data blocks of 16
           bytes, the last (L-9) mod 16), 1228 (mode T search pattern 0x54
           0x3D: the last preamble chips and the sync word), 1491-1500
           (modes C1 and T1 meter to other: 100 kbps, NRZ).
  [CBSIGMA] github.com/cB-Sigma/mbus, wireless/link.go lines 185-189 (the
           same 3-of-6 table) and 191-216 (code words taken MSB first, the
           high nibble first).
  [REVENG] Greg Cook, CRC RevEng catalogue, 16-bit page, entry
           CRC-16/EN-13757 (width 16, poly 0x3d65, init 0, refin and refout
           false, xorout 0xffff, check 0xc2b7, residue 0xa366; class
           confirmed) and its codewords (:data:`REVENG_CODEWORDS`).
  [TESTS]  rtl_433_tests, tests/m-bus/04/g001_868.9M_1000k.json (a mode T
           frame, "mic" : "CRC") and tests/m-bus/01/g020_868.95M_1200k.json
           (a block-1-only frame received in mode C, "mic" : "CRC"): the
           decoded link-layer content without the CRC fields, which rtl_433
           checked. The CRCs are put back by :func:`frame` (the captures
           themselves, .cu8 radio samples, are not used).

Baseband: the pin carries the chip stream as a logic level, a 1 chip high,
at 100 kchip/s; no radio, no FSK. Unchecked: whether a 1 chip is the upper
or the lower FSK tone ([AN067] does not say), and EN 13757-4's own wording
of every figure above, which reached this model only through [AN067].
"""

from __future__ import annotations

import re
from typing import List, Optional, Sequence, Tuple

from tools.protomodels.somfy import EdgeLog, Player, Wire  # noqa: F401

CHIP_RATE = 100_000             # [AN067] Table 6, typical (meter transmit)
TX_RATE_MIN, TX_RATE_MAX = 90_000, 110_000      # [AN067] Table 6
RX_RATE_MIN, RX_RATE_MAX = 88_000, 112_000      # [AN067] Table 7
TX_DRIFT = 0.01                 # [AN067] Table 6: baud rate drift +-1 %
PREAMBLE_MIN = 19               # [AN067] Table 9: n*(01), 19 <= n
SYNC = "0000111101"             # [AN067] Table 9: 00 0011 1101
POSTAMBLE_MIN, POSTAMBLE_MAX = 2, 4             # [AN067] Table 9
SEARCH_T = 0x543D               # [RTL433] line 1228: ...01 01 01 + SYNC
BLOCK1 = 10                     # [AN067] Table 10; [RTL433] line 1062
BLOCK = 16                      # [AN067] Tables 11, 12
L_MIN = 9                       # C, M, A: block 1 alone ([RTL433] line 1065)
CRC_POLY, CRC_INIT, CRC_XOR = 0x3D65, 0x0000, 0xFFFF    # [AN067] 5.4; [REVENG]
CRC_CHECK = 0xC2B7              # [REVENG]: the CRC of b"123456789"

#: nibble -> 6-chip code word, MSB first ([RTL433] lines 37-52; [CBSIGMA]).
CODE = (0x16, 0x0D, 0x0E, 0x0B, 0x1C, 0x19, 0x1A, 0x13,
        0x2C, 0x25, 0x26, 0x23, 0x34, 0x31, 0x32, 0x29)
DECODE = {c: n for n, c in enumerate(CODE)}

#: [REVENG] codewords: data then its CRC, high byte first.
REVENG_CODEWORDS = [bytes.fromhex(h) for h in (
    "EE449ACE010000802307AABC", "7A4700E0A535E79CFAA94D07B173BC101496",
    "021CCB0127DCF516FF4EA8BC0A4851744D3D", "7D8067CD9D1076", "D0F1E6C2C3962E",
    "F0649A4E111111110000E9CA", "A12F2F2F2F2F2F2F2F2F2F2F2F2F2F2F4A08")]

#: [TESTS] m-bus/04: a Techem (TCH) meter, id 30717777, mode T, L = 50.
TCH_FRAME = bytes.fromhex(
    "32446850777771306980a011de264401e03406003b0839080600000000051009120d0a"
    "1123282718161d0f120a040000000000")
#: [TESTS] m-bus/01 g020: a Kamstrup (KAM) heat meter, L = 9, block 1 only
#: (received in mode C; the link layer is the same frame format A).
KAM_FRAME = bytes.fromhex("09472d2c84293771340c")


# ------------------------------------------------------------- the CRC
def crc16(data: Sequence[int]) -> int:
    """CRC-16/EN-13757: MSB first, poly 0x3D65, init 0, complemented."""
    crc = CRC_INIT
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ CRC_POLY if crc & 0x8000 else crc << 1) & 0xFFFF
    return crc ^ CRC_XOR


def block_sizes(L: int) -> List[int]:
    """Data bytes in each CRC block of a format A frame with L-field ``L``
    ([AN067] Tables 10-12): 10 (L to A), then 16, ..., then the rest."""
    sizes, rest = [BLOCK1], L - L_MIN
    while rest > 0:
        sizes.append(min(BLOCK, rest))
        rest -= BLOCK
    return sizes


def frame(content: Sequence[int]) -> bytes:
    """The link-layer frame for ``content`` (L, C, M, A, CI, data: what
    rtl_433 prints as "data"), a CRC (high byte first) after each block."""
    content = bytes(content)
    assert len(content) == content[0] + 1 and content[0] >= L_MIN
    out, at = bytearray(), 0
    for n in block_sizes(content[0]):
        blk = content[at:at + n]
        at += n
        crc = crc16(blk)
        out += blk + bytes([crc >> 8, crc & 0xFF])
    return bytes(out)


def unframe(data: Sequence[int]) -> Tuple[bytes, List[bool]]:
    """The content of a frame and each block's CRC verdict; the length
    comes from the L-field (the frame may be longer, never shorter)."""
    data = bytes(data)
    content, oks, at = bytearray(), [], 0
    for n in block_sizes(data[0]):
        blk, crc = data[at:at + n], data[at + n:at + n + 2]
        at += n + 2
        content += blk
        oks.append(crc16(blk) == (crc[0] << 8 | crc[1]))
    return bytes(content), oks


def frame_bytes(L: int) -> int:
    """Bytes on the wire (after the sync word) for an L-field ``L``."""
    return L + 1 + 2 * len(block_sizes(L))


# -------------------------------------------------- 3-out-of-6 and chips
def encode(data: Sequence[int]) -> str:
    """12 chips a byte: the high nibble's code word, then the low one's."""
    return "".join(format(CODE[b >> 4], "06b") + format(CODE[b & 15], "06b")
                   for b in data)


def decode(chips: str) -> Tuple[bytes, Optional[int]]:
    """Bytes from whole 12-chip groups, and the index of the first byte
    with a code word not in the table (None if every word is in it)."""
    out, bad = bytearray(), None
    for i in range(0, len(chips) - 11, 12):
        hi, lo = DECODE.get(int(chips[i:i + 6], 2)), DECODE.get(int(chips[i + 6:i + 12], 2))
        if hi is None or lo is None:
            bad = len(out) if bad is None else bad
            hi, lo = hi or 0, lo or 0
        out.append(hi << 4 | lo)
    return bytes(out), bad


def chips(content: Sequence[int], preamble: int = PREAMBLE_MIN,
          postamble: int = POSTAMBLE_MIN) -> str:
    """The whole chip stream: preamble, sync word, coded frame, postamble
    ([AN067] Table 9; the preamble and postamble are not coded)."""
    return "01" * preamble + SYNC + encode(frame(content)) + "01" * postamble


def chip_us(rate: float = CHIP_RATE) -> float:
    return 1e6 / rate


def pulses(levels: str, us: float) -> List[Tuple[int, float]]:
    """Merge equal neighbouring chips into ``(level, us)`` pulses."""
    out: List[Tuple[int, float]] = []
    for c in levels:
        lv = int(c)
        if out and out[-1][0] == lv:
            out[-1] = (lv, out[-1][1] + us)
        else:
            out.append((lv, us))
    return out


def chips_of_pulses(got: Sequence[Tuple[int, float]], us: float) -> str:
    """The chip string a slicer at ``us`` a chip reads from pulses."""
    return "".join(str(lv) * max(1, int(round(t / us))) for lv, t in got)


def receive(line: str) -> Optional[Tuple[bytes, List[bool], Optional[int]]]:
    """What a mode T receiver gets from a chip string: find "01" and the
    sync word (the pattern of [RTL433] line 1228), decode the L-field's
    bytes, return (content, CRC verdicts, first bad code word). None when
    no sync is found or the L-field cannot be decoded."""
    m = re.search("01" + SYNC, line)
    if m is None:
        return None
    rest = line[m.end():]
    first, bad = decode(rest[:12])
    if bad is not None or not first or first[0] < L_MIN:
        return None
    data, bad = decode(rest[:12 * frame_bytes(first[0])])
    if len(data) < frame_bytes(first[0]):
        return None
    content, oks = unframe(data)
    return content, oks, bad
