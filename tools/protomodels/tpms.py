"""Toyota tyre-pressure sensor (Pacific Industrial PMV-C210) reference model:
the 72-bit frame, its CRC-8, the differential Manchester waveform at
baseband (the data input of an FSK transmitter), a port of rtl_433's
decoder, and two frames recorded from real sensors.

Written from the sources below, never from ``firmware/tpms_*.loom``.
There is no maker document: the format is reverse-engineered, by Christian
W. Zuckschwerdt and the rtl_433 contributors of issue 706 (2018). Every
figure is from the open implementation or its test corpus, named by file
and line, read 2026-12-26:

* [RTL433] merbanan/rtl_433 master, ``src/devices/tpms_toyota.c``:
  L11-26 (header): "14 bits sync followed by 72 bits manchester encoded
  data and 3 bits trailer", the example "01010101001111 00110011 [...]";
  the first 4 bytes the id, then a 1-bit state, 8-bit pressure, 8-bit
  temperature, 7-bit state, 8-bit inverted pressure, "then the a CRC-8
  with 0x07 truncated poly and init 0x80" (L24); temperature offset 40 C
  (L25); pressure 1/4 PSI offset -7 PSI (L26). L41-45: differential Manchester decode
  of up to 80 bits; at least 144 raw bits. L47-50: ``crc8(b, 8, 0x07, 0x80)``
  against b[8]. L52-62: the field extraction and the pressure check.
  L85-101: the search pattern 0xa9 0xe0 (12 bits, the preamble's last 11
  bits and the data's first half), decode from bitpos + 11. L118-121:
  FSK_PULSE_PCM, ``short_width = 52`` ("12-13 samples @250k", L119),
  ``reset_limit = 150`` us.
* [BITBUF] rtl_433 ``src/bitbuffer.c`` L303-354,
  ``bitbuffer_differential_manchester_decode``: a level change at every
  bit boundary (else "clock missing, abort"); two equal halves are a 1,
  two different halves a 0. ``src/bit_util.c`` L278-294 ``crc8``: MSB
  first, no reflection, no final xor.
* [I706] rtl_433 issue 706, a post by GitHub user yuret relaying a RAV4
  forum write-up: "10KHz bit rate", "8ms approx transmission time, 72 data
  bits", "Repeat approx 90s, while stationary", "30 rapid transmissions on
  deflation"; zuckschwerdt: "It's DMC not MC".
* [TESTS] merbanan/rtl_433_tests ``tests/Toyota_TPMS/02/``: README (four
  PMV-C210 sensors on a Toyota) and ``0d5aee3_g007_433.92M_250k`` and
  ``0d68194_g008_433.92M_250k`` (.cu8 recordings at 250 k samples/s and
  rtl_433's .json output: id f0d5aee3, status 128, 34.25 PSI, 29 C; id
  f0d68194, status 128, 33.25 PSI, 23 C). :data:`CAPTURES` holds each
  burst as raw half-bit levels, FM-demodulated here (phase difference,
  3-sample average, threshold half way between the 10th and 90th
  percentiles); runs measured: short 49.63 and 49.53 us (86 each), long
  101.83 and 102.06 us. Each burst is the preamble, 72 data bits and one
  more bit, a 1 (two halves high), then the carrier stops.

Unchecked: the half-bit. [RTL433] L119 gives 52 us, [I706] 10 kbit/s
(50 us halves), the captures 49.5 to 51 us; this model uses 50 us. The
"3 bits trailer" of [RTL433] L18 is not what the captures show (one data
bit); the model sends the captures' one bit. The CRC is not a named CRC:
the RevEng catalogue's three CRC-8s with polynomial 0x07 have init 0x00
or 0xFF; :func:`crc8` is checked with init 0 against CRC-8/SMBUS's check
value 0xF4 and with init 0x80 against the two captured frames. The
burst repetition is the sensor's (about 90 s, [I706]); it is the host's
schedule here, not the firmware's.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

from tools.protomodels.somfy import EdgeLog, Player, Wire, merge  # noqa: F401
from tools.protomodels.somfy import mismatches, pulses_of_edges  # noqa: F401

Pulses = List[Tuple[int, float]]

HALF_US = 50.0              # [I706] 10 kbit/s; [RTL433] L119 says 52 us
PREAMBLE = "01010101001111"  # [RTL433] L18, L85
CRC_POLY = 0x07             # [RTL433] L24, L48
CRC_INIT = 0x80
TEMP_OFFSET = 40            # [RTL433] L25, L73
DATA_BITS = 72              # [RTL433] L17
TRAILER = [1]               # [TESTS] both bursts; see "Unchecked"


def crc8(data: Sequence[int], poly: int = CRC_POLY, init: int = CRC_INIT) -> int:
    """[BITBUF] bit_util.c L278-294."""
    r = init
    for byte in data:
        r ^= byte
        for _ in range(8):
            r = ((r << 1) ^ poly) & 0xFF if r & 0x80 else (r << 1) & 0xFF
    return r


def frame(ident: int, status: int, pressure: int, temp: int) -> List[int]:
    """The nine bytes for raw fields ([RTL433] L52-56 inverted): ``status``
    as rtl_433 prints it (bit 7 the state bit, bits 6:0 the 7-bit state),
    ``pressure`` and ``temp`` raw 8-bit values."""
    b = [ident >> 24 & 0xFF, ident >> 16 & 0xFF, ident >> 8 & 0xFF, ident & 0xFF,
         (status & 0x80) | (pressure >> 1),
         (pressure & 1) << 7 | (temp >> 1),
         (temp & 1) << 7 | (status & 0x7F),
         pressure ^ 0xFF]
    return b + [crc8(b)]


def raw_of(psi: float, temp_c: float) -> Tuple[int, int]:
    """Raw pressure and temperature of [RTL433] L72-73's units."""
    return int(round((psi + 7.0) * 4)), int(round(temp_c + TEMP_OFFSET))


def parse(b: Sequence[int]) -> Optional[Dict[str, object]]:
    """[RTL433] L47-62: None on a CRC or pressure-check failure, else the
    fields rtl_433 prints."""
    if crc8(b[:8]) != b[8]:
        return None
    p1 = (b[4] & 0x7F) << 1 | b[5] >> 7
    temp = (b[5] & 0x7F) << 1 | b[6] >> 7
    if p1 != b[7] ^ 0xFF:
        return None
    ident = b[0] << 24 | b[1] << 16 | b[2] << 8 | b[3]
    return {"id": "%08x" % ident, "status": (b[4] & 0x80) | (b[6] & 0x7F),
            "pressure_PSI": p1 * 0.25 - 7.0, "temperature_C": temp - 40.0}


def bits_of(b: Sequence[int]) -> List[int]:
    """Bytes to bits, most significant first ([BITBUF] rows are MSB first)."""
    return [x >> (7 - i) & 1 for x in b for i in range(8)]


def dm_halves(bits: Sequence[int], level: int = 1) -> List[int]:
    """[BITBUF] L339-354 in reverse: every bit starts with a change of
    level; a 1 keeps it for the second half, a 0 changes again. ``level``
    is the line before the first bit (the preamble ends high)."""
    out = []
    for bit in bits:
        level ^= 1
        out.append(level)
        if not bit:
            level ^= 1
        out.append(level)
    return out


def burst_halves(b: Sequence[int]) -> List[int]:
    """The preamble's 14 halves, the 72 data bits and the trailer bit."""
    return [int(c) for c in PREAMBLE] + dm_halves(bits_of(b) + TRAILER)


def burst_pulses(b: Sequence[int], half_us: float = HALF_US, lead_us: float = 0.0,
                 tail_us: float = 0.0) -> Pulses:
    """``(level, us)`` runs of one burst, with optional low lead and tail."""
    levels = [(0, lead_us)] if lead_us else []
    levels += [(lv, half_us) for lv in burst_halves(b)]
    if tail_us:
        levels.append((0, tail_us))
    return merge(levels)


def pcm_of_pulses(pulses: Sequence[Tuple[int, float]], half_us: float = HALF_US) -> str:
    """Raw PCM bits as rtl_433's FSK_PULSE_PCM slicer gives them: each run
    as its length in halves, rounded."""
    return "".join(str(lv) * int(round(us / half_us)) for lv, us in pulses)


def _dm_decode(pcm: str, ipos: int, maxbits: int = 80) -> Tuple[int, List[int]]:
    """[BITBUF] L303-354, line for line: (end position, bits)."""
    n = len(pcm)
    if maxbits and n > ipos + maxbits * 2:
        n = ipos + maxbits * 2
    bit = lambda i: int(pcm[i]) if i < len(pcm) else 0  # noqa: E731
    out: List[int] = []
    bit2 = 0
    while ipos < n:
        bit1 = bit(ipos); bit2 = bit(ipos + 1); bit3 = bit(ipos + 2)  # noqa: E702
        ipos += 2
        if bit1 != bit2:
            if bit2 != bit3:
                out.append(0)
            else:
                bit2 = bit1
                ipos -= 1
                break
        else:
            bit2 = 1 - bit1
            ipos -= 2
            break
    while ipos < n:
        bit1 = bit(ipos)
        ipos += 1
        if bit1 == bit2:
            break
        bit2 = bit(ipos)
        ipos += 1
        out.append(1 if bit1 == bit2 else 0)
    return ipos, out


def rtl433_decode(pcm: str) -> List[Dict[str, object]]:
    """[RTL433] L85-101 and L37-62 on a PCM string: every frame found."""
    found = []
    pos = pcm.find("101010011110")
    while pos >= 0 and pos + 156 <= len(pcm):
        start = pos + 11
        end, bits = _dm_decode(pcm, start)
        if end - start >= 144 and len(bits) >= 72:
            b = [int("".join(map(str, bits[k:k + 8])), 2) for k in range(0, 72, 8)]
            got = parse(b)
            if got is not None:
                found.append(got)
        pos = pcm.find("101010011110", pos + 2)
    return found


#: [TESTS] both bursts as raw half-bit levels (demodulated here, see above).
CAPTURES = {
    "0d5aee3_g007": (
        "01010101001111001100110101010100110100101101001101001011001101001100"
        "10101011001100101101010010110100101010110100101010101010101011010011"
        "010010110101010010101011",
        dict(id="f0d5aee3", status=128, pressure_PSI=34.25, temperature_C=29.0)),
    "0d68194_g008": (
        "01010101001111001100110101010100110100101100101101010101010100110101"
        "00101101010011010010101010110101001100110011010101010101010100101100"
        "110010110100110101001011",
        dict(id="f0d68194", status=128, pressure_PSI=33.25, temperature_C=23.0)),
}
