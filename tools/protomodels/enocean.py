"""EnOcean Radio Protocol 1 (ERP1) reference model: the subtelegram and its
hash, the 8/12 line code with its sync bits, the frame at baseband (the
data input of an ASK transmitter, or the data output of an ASK receiver),
the subtelegram timing, and a port of rtl_433's decoder as a cross-check.

Written from the documents below, never from ``firmware/enocean_*.loom``.
Every figure is quoted by document, section and page, read 2026-12-28:

* [ERP1] EnOcean GmbH, "EnOcean Radio Protocol 1", V1.2, November 9, 2020,
  16 pages (www.enocean.com/erp1/, free). p5 s2: the subtelegram is RORG,
  DATA (1..X), TXID (4), STATUS (1), HASH (1), "The length is determined by
  counting the number of bytes starting with RORG and ending with HASH",
  "The maximal valid total length for ERP1 telegrams is 21bytes". p6 s3
  table: ASK, data rate 124.875 / 125 / 125.125 kbps, coding 8/12, packet
  length by EOF, preamble 8 bit, SOF 4 bit, duration of a bit 7.5 / 8 / 8.5
  us, pre-preamble emission 8 to 48 us. p7 s1.6: receivers tolerate 5 %
  data rate error. p7 s1.7: "The protocol is inverted on the air interface:
  A one is transmitted as low power a zero is transmitted as high power."
  p9 table: the 12 coded bits of a byte are bit7 bit6 bit5 !bit5 bit4 bit3
  bit2 !bit2 bit1 bit0 Sync !Sync; Sync "01" another byte follows, "10"
  (EOF) this was the last byte. p9 s1.8: preamble "10101010", first bit low
  power. p9 s1.9: SOF variant 1 (a code violation) and variant 2 "1 0 0 1"
  (four bit times, 1 for one, 0 for two, 1 for one); "New transmitters
  shall use variant 2 only"; receivers shall recognise both. p10 s1.11: an
  emission before the preamble, no stronger than a "1". p10 s1.12: the
  complete frame examples. p11-12 s4.2, Table 1: TX maturity 40 ms, RX
  maturity 100 ms; at most 3 subtelegrams; 1 ms slots numbered 0..39;
  Table 2, original telegram: 1st subtelegram slot 0, 2nd 1...9, 3rd
  20...39; "A second or third subtelegram transmission may only start if
  the previous subtelegram transmission has been completed". p13 s4.3,
  Table 3: STATUS bit 7 = 0 the 8 bit checksum, = 1 the 8 bit CRC; s4.3.2
  the sum of every byte but HASH ignoring overflow; s4.3.3 CRC with
  generator x^8 + x^2 + x + 1 from RORG to the byte before HASH (no
  initial value is named: the first byte is divided as it is, so init 0).
  p15 s5.2.3 Table 4: STATUS bits 3..0 the repeater level, 0000 original.
* [EEP] EnOcean Alliance, "EnOcean Equipment Profiles (EEP)" 2.6.7, May
  20, 2017. p11 s1.6.1: RPS status bits T21 (1 = PTM2xx) and NU (1 = N-
  message); s1.6.2: a 4BS sends DB_3 first, DB_0 last. p15-16, F6-02-01
  (Light and Blind Control, Application Style 1): status field offset 2
  T21 = 1, offset 3 NU (status bits 5 and 4); NU = 1: DB0.7..5 R1 (0 AI,
  1 A0, 2 BI, 3 B0), DB0.4 EB (1 pressed), DB0.3..1 R2, DB0.0 SA; NU = 0:
  DB0.7..5 the number of buttons (0 none), DB0.4 EB. p28 (A5-02-xx):
  DB0.3 the LRN bit, 1 = data telegram.
* [ESP3] EnOcean, "EnOcean Serial Protocol 3", v1.58, July 2025
  (www.enocean.com/esp). s3.2.1 p109: a RADIO_ERP1 packet whose DATA is
  the telegram D2 DD DD DD DD DD DD DD DD DD 00 80 35 C4 00 (VLD, nine
  data bytes, sender 008035C4, status 00; the radio adds HASH) with CRC8H
  2B and CRC8D 36; s3.2.3 CO_WR_RESET header CRC 70, data CRC 0E; "CRC8
  calculation" p111: the CRC8 polynomial x^8 + x^2 + x + 1, start value 0. These
  published CRCs check :func:`crc8` (the same polynomial as [ERP1] s4.3.3).
* [PTM] EnOcean, "PTM 210 / PTM 215 User Manual", March 2022. s4.1.1
  p21-22: the switch sends a 6-byte "normal mode ULP" frame with a 4-bit
  checksum that receivers extend to the 8-byte RPS frame (F6, DATA, TXID,
  STATUS, HASH); the ULP layout itself is in the Alliance's Air Interface
  Certification, not read. s4.3 p24: normal-mode data telegrams use 3
  redundant subtelegrams, "100% identical".
* [RTL433] merbanan/rtl_433 ``src/devices/enocean_erp1.c`` (Christoph M.
  Wintersteiger, 2021, GPL-2.0-or-later): L14-19 "868.3Mhz ASK, 125kbps,
  inverted, 8/12 coding"; L53-58 the bit buffer inverted, then the 11-bit
  search pattern 0x55 0x20 (01010101 001: the preamble's last seven bits
  and the SOF); L21-46 ``decode_8of12`` (bits 3 and 7 of each 12 must be
  the inverse of bits 2 and 6, bits 10-11 returned); L66-69 continue while
  they are 01; L74-76 CRC-8 polynomial 0x07 init 0 over all but the last
  byte, always (the decoder does not look at STATUS bit 7). No capture of
  EnOcean is in rtl_433_tests (none found).

Finding, from [ERP1] p9 alone: the preamble with SOF variant 2,
10101010 1001, is exactly the 12-bit code of the byte 0xB6 with Sync 0
("another byte follows"): 101 0 101 0 10 01, the bits 101 101 10 being
0xB6. :func:`frame_bits` builds it
that way and the test checks it against the two figures.

Unchecked: no published ERP1 frame with its HASH was found ([ESP3] gives a
telegram without HASH; [PTM] gives no hex); a PTM switch's ULP frame is not
modelled. SOF variant 1 is not built (a code violation, old transmitters).
"""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

from tools.protomodels.somfy import EdgeLog, Player, Wire, merge  # noqa: F401
from tools.protomodels.somfy import mismatches, pulses_of_edges  # noqa: F401

Pulses = List[Tuple[int, float]]

BIT_US = 8.0                    # [ERP1] p6: 125 kbps, a bit 7.5 / 8 / 8.5 us
BIT_US_MIN, BIT_US_MAX = 7.5, 8.5
RATE_TOL = 0.05                 # [ERP1] p7 s1.6, receivers
PREAMBLE = [1, 0, 1, 0, 1, 0, 1, 0]    # [ERP1] p9 s1.8
SOF2 = [1, 0, 0, 1]             # [ERP1] p9 s1.9, variant 2
MAX_LEN = 21                    # [ERP1] p5, RORG..HASH
PRE_EMISSION_US = (8.0, 48.0)   # [ERP1] p6, p10 s1.11
SLOT_US = 1000.0                # [ERP1] p12, 1 ms slots
SLOTS_ORIGINAL = [(0, 0), (1, 9), (20, 39)]   # [ERP1] p12 Table 2
TX_MATURITY_US = 40000.0        # [ERP1] p12 Table 1
RX_MATURITY_US = 100000.0
CRC_POLY = 0x07                 # [ERP1] s4.3.3, [ESP3] p111
RORG_RPS, RORG_1BS, RORG_4BS, RORG_VLD = 0xF6, 0xD5, 0xA5, 0xD2  # [ESP3] s2.1.3
ESP3_TELEGRAM = bytes.fromhex("D2DDDDDDDDDDDDDDDDDD008035C400")  # [ESP3] 3.2.1


# ------------------------------------------------------------- the subtelegram
def sum_hash(data: Sequence[int]) -> int:
    """[ERP1] s4.3.2: the byte sum ignoring overflow."""
    return sum(data) & 0xFF


def crc8(data: Sequence[int], poly: int = CRC_POLY, init: int = 0) -> int:
    """[ERP1] s4.3.3, [ESP3] p111: MSB first, no reflection, no final xor."""
    c = init
    for b in data:
        c ^= b
        for _ in range(8):
            c = ((c << 1) ^ poly) & 0xFF if c & 0x80 else (c << 1) & 0xFF
    return c


def hash_of(body: Sequence[int]) -> int:
    """HASH of RORG..STATUS: CRC if STATUS bit 7, else the sum ([ERP1] p13
    Table 3)."""
    return crc8(body) if body[-1] & 0x80 else sum_hash(body)


def subtelegram(rorg: int, data: Sequence[int], txid: int, status: int) -> List[int]:
    """RORG, DATA, TXID (MSB first), STATUS, HASH ([ERP1] p5)."""
    body = [rorg] + list(data) + [(txid >> s) & 0xFF for s in (24, 16, 8, 0)] + [status]
    assert len(body) + 1 <= MAX_LEN
    return body + [hash_of(body)]


def rps_f6_02_01(rocker: Optional[int]) -> Tuple[int, int]:
    """(DB0, STATUS) of an F6-02-01 telegram ([EEP] p15-16): ``rocker`` 0..3
    (AI, A0, BI, B0) pressed, an N-message (T21 = NU = 1, EB = 1); None the
    release, a U-message with no button and EB = 0 (T21 = 1, NU = 0)."""
    if rocker is None:
        return 0x00, 0x20
    return (rocker << 5) | 0x10, 0x30


# ------------------------------------------------------------ the line code
def code12(byte: int, last: bool) -> List[int]:
    """The 12 coded bits of one byte, logical levels ([ERP1] p9)."""
    b = [(byte >> k) & 1 for k in range(7, -1, -1)]
    s = 1 if last else 0
    return b[0:3] + [b[2] ^ 1] + b[3:6] + [b[5] ^ 1] + b[6:8] + [s, s ^ 1]


def frame_bits(sub: Sequence[int]) -> List[int]:
    """Preamble, SOF variant 2 and the coded bytes, logical levels. The
    preamble and SOF are built as code12(0xB6, more): see the finding."""
    out = code12(0xB6, False)
    assert out == PREAMBLE + SOF2
    for i, byte in enumerate(sub):
        out += code12(byte, i == len(sub) - 1)
    return out


def air_levels(bits: Sequence[int]) -> List[int]:
    """Logical bits to carrier power, 1 = high ([ERP1] p7 s1.7)."""
    return [b ^ 1 for b in bits]


def decode_bits(bits: Sequence[int]) -> Tuple[str, List[int]]:
    """Decode logical bits that start right after SOF: ("ok", bytes) at EOF,
    ("sync", bytes so far) on a wrong complement or Sync pair, ("long", ...)
    past MAX_LEN bytes, ("short", ...) if the bits end first."""
    out: List[int] = []
    for k in range(0, len(bits) - 11, 12):
        g = bits[k:k + 12]
        if g[3] != g[2] ^ 1 or g[7] != g[6] ^ 1 or g[11] != g[10] ^ 1:
            return "sync", out
        out.append(int("".join(map(str, g[0:3] + g[4:7] + g[8:10])), 2))
        if g[10] == 1:
            return "ok", out
        if len(out) >= MAX_LEN:
            return "long", out
    return "short", out


def check(sub: Sequence[int]) -> bool:
    """The HASH of a decoded subtelegram."""
    return len(sub) >= 3 and hash_of(sub[:-1]) == sub[-1]


def rtl433_decode(bits: Sequence[int]) -> Optional[List[int]]:
    """A port of [RTL433] L50-76 on logical bits (its inverted buffer):
    find 01010101001, decode 8-of-12 while the tail is 01, CRC-8 over all
    but the last byte. None where it fails."""
    s = "".join(map(str, bits))
    start = s.find("01010101001")
    if start < 0:
        return None
    pos, out = start + 11, []
    while pos + 12 <= len(bits):
        g = bits[pos:pos + 12]
        if g[2] == g[3] or g[6] == g[7]:
            return None
        out.append(int("".join(map(str, g[0:3] + g[4:7] + g[8:10])), 2))
        pos += 12
        if (g[10], g[11]) != (0, 1):
            break
    if len(out) < 2 or crc8(out[:-1]) != out[-1]:
        return None
    return out


# --------------------------------------------------------------- waveforms
def frame_pulses(sub: Sequence[int], bit_us: float = BIT_US, lead_us: float = 0.0,
                 tail_us: float = 0.0) -> Pulses:
    """The frame as carrier levels (1 = high power), with quiet lead and
    tail: what an ASK receiver's data output gives."""
    lv = [(0, lead_us)] + [(b, bit_us) for b in air_levels(frame_bits(sub))] + [(0, tail_us)]
    return merge([p for p in lv if p[1] > 0])


def subtelegram_bits(n_bytes: int) -> int:
    """Bit times of one frame: preamble, SOF and 12 a byte."""
    return 12 * (n_bytes + 1)
