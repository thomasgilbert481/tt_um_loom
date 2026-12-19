"""Oregon Scientific protocol v2.1 reference model (THGR122N-style
temperature and humidity sensor): the message, its checksum, the
doubled-bit Manchester waveform, a checking decoder, and a frame captured
from a real sensor.

Written from the sources below, never from ``firmware/oregon_*.loom``.
Oregon Scientific publishes no specification of its 433 MHz protocols;
every figure is from a reverse-engineered description or an open
implementation, named by document and page or file and line, read
2026-12-19:

* [OS] "Oregon Scientific RF Protocol Description (Versions 1.0, 2.1,
  3.0)", June 2011, wmrx00.sourceforge.net/Arduino/
  OregonScientific-RF-Protocols.pdf (the alyer document). p1: OOK,
  Manchester, "normal" polarity: a zero is an off-to-on transition in the
  middle of the clock period (the bit equals the RF state before it);
  v2.1 runs at 1024 Hz; each data bit is sent twice, inverted first ("a
  one bit is sent as a 01 sequence"), and the whole message is sent
  twice. p2: a gap of about 10.9 ms between the copies of a THGR122NX;
  RF pulses shortened by about 93 us at their end (p4's table: -96 us).
  p3: preamble of 16 "1" bits (32 alternating Manchester bits), a sync
  nibble "0101" in order of transmission (0xA, nibbles are sent LSB
  first), the payload, a 2-nibble checksum and a 2-nibble post-amble of
  unknown content. p5: interval tables (v2.1 on 396/884 us, off 581/1069
  us; thresholds on 200-615-1100, off 400-850-1400). p8: nibbles 0-3 the
  sensor id, 4 the channel, 5-6 the rolling code, 7 the flags (0x4
  battery low), then BCD data LSD first, the checksum the 8-bit sum of
  the nibbles before it. p11: id 1D20 has 17 nibbles with the checksum;
  temperature in nibbles 10..8, LSD 0.1 C. p13: two THGR122NX messages,
  1D20485C480882835 (-8.4 C, 28 %, checksum 0x53) and 1D2016B1091073A14
  (19.0 C, 37 %, 0x41); the channel nibble is 1 << (channel - 1).
  p17-19: the preamble ends "01", the sync appears as "10011001", every
  pair is "01" or "10". p19-20: the second copy follows after about ten
  clock periods of silence.
* [RTL433] merbanan/rtl_433 master, ``src/devices/oregon_scientific.c``
  (fetched 2026-12-19): L20 ``ID_THGR122N 0x1d20``; L52-61 the
  temperature (nibbles 8, 9, 10; 0x8 of nibble 11 the sign); L82-87 the
  humidity (nibbles 12, 13); L151-177 the checksum (the sum of nibbles
  0..14, low nibble first in nibbles 15, 16); L201-202 the preamble seen
  as 0x55 or 0xAA bytes; L213-232 the sync 0x99 after 0x55 and the
  Manchester pairs from there; L240-243 channel nibble 4, the "id" =
  nibble 5 | nibble 6 << 4, battery bit 0x4 of nibble 7; L246-252 76
  bits after the sync for a THGR122N (the last byte not in the
  checksum); L1072-1075 ``OOK_PULSE_MANCHESTER_ZEROBIT``, "Nominal 1024 Hz
  (488 us), but pulses are shorter than pauses". ``src/pulse_slicer.c``
  L459-534: a falling mid-bit edge is a 1, a rising one a 0.
  ``src/bitbuffer.c`` L270-295: the second bit of each pair is kept.
* [TESTS] merbanan/rtl_433_tests, ``tests/oregon_scientific/thgr122n/01/
  THGR122N_-550_30_ch1.cu8`` and ``.json`` (fetched 2026-12-19): a
  THGR122N recorded at 250 k samples/s, decoded by rtl_433 as id 248,
  channel 1, battery ok, -5.5 C, 30 %. :data:`CAPTURE` holds its first
  copy as on/off runs, demodulated here (magnitude, 32 us average,
  threshold half way between noise and peak); the test decodes it. The
  same capture gives the copy length, 384 halves (96 data bits: preamble,
  sync, 76 bits), and the gap: the low run between the copies is 53232
  us, which holds the first copy's last half (low), the end cut from its
  last pulse (93 us, [OS] p2) and the second copy's first half (low), so
  the silence between the copies' halves is 52162 us; rtl_433's two
  decode times in the .json, 0.058136 s and 0.297828 s, are 239.69 ms
  apart, one copy (187.5 ms) plus 52.2 ms, which agrees.

Unchecked: no figure was checked against Oregon Scientific documents
(none are public). The gap between copies is 10.9 ms in [OS] p2 but 53.2
ms in [TESTS] (52.16 ms between halves, above); this model uses the
capture's figure, rounded to 52160 us. [OS] p17 shows a
wake-up pulse before the 32 preamble bits that the capture does not have
(it starts with the 16 preamble pulses); the model sends none. The
pulse shortening (93 or 96 us) is modelled only in the receiver's tests.
The post-amble's content is unknown ([OS] p3); the capture's is used.
"""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

from tools.protomodels.somfy import EdgeLog, Player, Wire, merge  # noqa: F401
from tools.protomodels.somfy import mismatches, pulses_of_edges  # noqa: F401

HALF_US = 1e6 / 2048        # [OS] p1 1024 Hz; [RTL433] L1073 "488 us"
PREAMBLE_BITS = 16          # [OS] p3, p17
SYNC = 0xA                  # [OS] p3 "0101" in order of transmission
SHORTEN_US = 93.0           # [OS] p2 (p4's table says 96)
COPY_GAP_US = 52160.0       # [TESTS] between the copies' halves (see above)
THGR122N_ID = (0x1, 0xD, 0x2, 0x0)   # [OS] p10, p13; [RTL433] L20
CHECKSUM_NIBBLES = 15       # [RTL433] L246 validate(..., 15); [OS] p11
MESSAGE_NIBBLES = 19        # [RTL433] L252: 76 bits after the sync

Pulses = List[Tuple[int, float]]        # (level, microseconds)


def checksum(nibbles: Sequence[int]) -> int:
    """[RTL433] L151-177, [OS] p8: the 8-bit sum of nibbles 0..14."""
    return sum(nibbles[:CHECKSUM_NIBBLES]) & 0xFF


def thgr122n(channel: int, rolling: int, flags: int, temp_tenths: int,
             humidity: int, unknown: int = 0, post: Tuple[int, int] = (0, 0)
             ) -> List[int]:
    """The 19 nibbles after the sync: id 1D20, channel code 1 << (ch - 1)
    ([OS] p13), rolling code ([RTL433] L242: nibble 5 its low nibble),
    flags, temperature BCD LSD first with 0x8 in nibble 11 when negative
    ([RTL433] L52-61), humidity BCD LSD first ([RTL433] L82-87), one
    nibble of unknown use ([OS] p13: 8 and A), the checksum low nibble
    first, the two post-amble nibbles."""
    t = abs(temp_tenths)
    n = list(THGR122N_ID) + [1 << (channel - 1), rolling & 0xF, rolling >> 4,
                             flags & 0xF, t % 10, t // 10 % 10, t // 100 % 10,
                             8 if temp_tenths < 0 else 0, humidity % 10,
                             humidity // 10 % 10, unknown & 0xF]
    c = checksum(n)
    return n + [c & 0xF, c >> 4, post[0] & 0xF, post[1] & 0xF]


def nibbles_of_hex(text: str) -> List[int]:
    """[OS] p13's notation: nibbles in order of transmission."""
    return [int(ch, 16) for ch in text]


def data_bits(nibbles: Sequence[int]) -> List[int]:
    """Preamble, sync and the nibbles, each nibble LSB first ([OS] p3)."""
    bits = [1] * PREAMBLE_BITS + [SYNC >> i & 1 for i in range(4)]
    for nb in nibbles:
        bits += [nb >> i & 1 for i in range(4)]
    return bits


def halves(bits: Sequence[int]) -> List[int]:
    """Each data bit d as two Manchester bits, ~d then d ([OS] p1); each
    Manchester bit b as two halves, b then ~b ([OS] p1: the bit is the RF
    state before the mid-bit transition): d = 1 is off, on, on, off."""
    out: List[int] = []
    for d in bits:
        out += [1 - d, d, d, 1 - d]
    return out


def frame_pulses(nibbles: Sequence[int], *, half_us: float = HALF_US,
                 shorten_us: float = 0.0, lead_us: Optional[float] = None
                 ) -> Pulses:
    """One copy as ``(level, us)``, with ``lead_us`` of silence before it
    (default one half) and none after; ``shorten_us`` cuts the end of
    every RF pulse as a real sensor does ([OS] p2)."""
    levels = [(lv, half_us) for lv in halves(data_bits(nibbles))]
    out = merge([(0, half_us if lead_us is None else lead_us)] + levels)
    if shorten_us:
        cut: Pulses = []
        for lv, us in out:
            if lv == 1:
                cut += [(1, us - shorten_us), (0, shorten_us)]
            else:
                cut.append((lv, us))
        out = merge(cut)
    return out


def message_pulses(nibbles: Sequence[int], *, gap_us: float = COPY_GAP_US,
                   tail_us: float = 2 * COPY_GAP_US, **kw) -> Pulses:
    """The message as sent: a half of silence, one copy, ``gap_us`` of
    silence after its last half, the same copy again ([OS] p1, p19), then
    ``tail_us`` low."""
    one = frame_pulses(nibbles, lead_us=0.0, **kw)
    lead = [(0, kw.get("half_us", HALF_US))]
    return merge(lead + one + [(0, gap_us)] + one + [(0, tail_us)])


# --------------------------------------------------------------- decoding
def manchester_of_pulses(pulses: Sequence[Tuple[int, float]],
                         half_us: float = HALF_US) -> List[int]:
    """[OS] p6-7's half-time decoder: from the first rising edge (a 0 at a
    mid-bit, as [RTL433] pulse_slicer.c L485-486 assumes), classify each
    interval as one half or two by [OS] p5's thresholds (scaled to
    ``half_us``); at an even half-time the bit is the level before the
    edge. Stops at a violation or a silence."""
    k = half_us / HALF_US
    lim = {1: (200 * k, 615 * k, 1100 * k), 0: (400 * k, 850 * k, 1400 * k)}
    i = 0
    while i < len(pulses) and pulses[i][0] != 1:
        i += 1
    bits, ht = [0], 0
    for lv, us in pulses[i:]:
        lo, mid, hi = lim[lv]
        if us < lo or us > hi:
            break
        step = 1 if us < mid else 2
        if step == 2 and ht % 2 == 1:
            break                           # no mid-bit edge: a violation
        ht += step
        if ht % 2 == 0:
            bits.append(lv)
    return bits


def decode(pulses: Sequence[Tuple[int, float]], half_us: float = HALF_US,
           nibbles: int = MESSAGE_NIBBLES) -> Optional[Tuple[List[int], bool]]:
    """The nibbles after the sync of the first copy in ``pulses`` and
    whether every pair was "01" or "10" ([OS] p13); None without a
    preamble of at least 8 Manchester bits and the sync (the 0x55, 0x99 of
    [RTL433] L201-217)."""
    m = manchester_of_pulses(pulses, half_us)
    s = "".join(map(str, m))
    at = s.find("01010101" + "10011001")
    if at < 0:
        return None
    body = m[at + 16:at + 16 + 8 * nibbles]
    if len(body) < 8 * nibbles:
        return None
    good, bits = True, []
    for a, b in zip(body[0::2], body[1::2]):
        good &= a != b
        bits.append(b)                      # [RTL433] bitbuffer.c L291
    return [sum(bits[4 * n + i] << i for i in range(4))
            for n in range(nibbles)], good


def checksum_ok(nibbles: Sequence[int]) -> bool:
    return checksum(nibbles) == nibbles[15] | nibbles[16] << 4


# ------------------------------------------------- the captured frame
#: [TESTS] THGR122N_-550_30_ch1.cu8, the first copy: on/off runs in us
#: from its first rise to its last fall, high first (the pulses keep the
#: shortening of [OS] p2: on runs near 400 and 890 us, off near 570 and
#: 1060).
CAPTURE = [
    896, 1060, 900, 1060, 892, 1068, 884, 1048, 908, 1064, 888, 1076, 872,
    1088, 868, 1060, 896, 1056, 896, 1064, 888, 1052, 904, 1056, 892,
    1064, 892, 1080, 876, 1060, 892, 564, 412, 1052, 412, 572, 892, 584,
    392, 1064, 400, 576, 892, 1072, 880, 568, 408, 1064, 892, 1064, 888,
    1076, 388, 568, 896, 572, 404, 1064, 400, 564, 904, 1056, 896, 576,
    400, 1056, 408, 584, 884, 572, 404, 1068, 884, 1060, 892, 1088, 868,
    1056, 896, 1056, 896, 1056, 408, 604, 860, 572, 412, 1068, 880, 1064,
    896, 1060, 892, 1064, 888, 1060, 892, 1060, 404, 568, 896, 1064, 888,
    1076, 876, 1084, 872, 1060, 892, 568, 408, 1064, 400, 584, 884, 564,
    412, 1064, 888, 1068, 396, 572, 896, 584, 388, 1064, 400, 596, 872,
    580, 400, 1060, 404, 580, 884, 572, 404, 1060, 408, 564, 900, 564,
    412, 1068, 884, 1060, 892, 1056, 900, 1064, 884, 1060, 896, 1064, 888,
    1060, 892, 1056, 412, 572, 892, 564, 412, 1068, 888, 1068, 884, 1088,
    864, 1064, 400, 576, 892, 1072, 880, 576, 400, 1052, 900, 1048, 904,
    1084, 380, 572, 896, 572, 404, 1056, 412, 596, 868, 1060, 892, 576,
    400, 1056, 900, 1056, 408, 564, 900, 576, 400, 1048, 904, 1068, 396,
    572, 896, 568, 408, 1052, 900, 1076, 388, 568, 896, 572, 408, 1052,
    900, 1060, 404, 584, 880, 1064, 892, 576, 396, 1060, 412, 576, 888,
]

#: What [TESTS]'s .json says rtl_433 decoded from it.
CAPTURE_FIELDS = dict(id=248, channel=1, battery_ok=1, temperature_C=-5.5,
                      humidity=30)


def capture_pulses(lead_us: float = 2000.0, tail_us: float = 5000.0) -> Pulses:
    """:data:`CAPTURE` as ``(level, us)`` with silence around it."""
    runs = [(1 - i % 2, float(us)) for i, us in enumerate(CAPTURE)]
    return [(0, lead_us)] + runs + [(0, tail_us)]


def fields(nibbles: Sequence[int]) -> dict:
    """[RTL433] L240-243, L52-61, L82-87: the fields rtl_433 reports."""
    n = nibbles
    t = (n[10] * 100 + n[9] * 10 + n[8]) / 10.0
    return dict(id=n[5] | n[6] << 4, channel=n[4].bit_length(),
                battery_ok=int(not n[7] & 4),
                temperature_C=-t if n[11] & 8 else t,
                humidity=n[13] * 10 + n[12])
