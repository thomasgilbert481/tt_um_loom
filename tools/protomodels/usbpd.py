"""USB Power Delivery on CC: BMC line, 4b5b symbols, CRC-32, messages.

Reference model for ``firmware/usbpd_sink.loom``, written from the sources
below, never from the firmware.

Sources (read 2026-12-23):

* Chromium EC, branch firmware-samus-6300.B, ``chip/stm32/usb_pd_phy.c``:
  ``PD_DATARATE 300000`` (Hz); ``PD_PREAMBLE 0xB4B4B4B4`` "starts with 0,
  ends with 1" (a preamble of alternating bits); ``pd_write_preamble`` (64
  bits); ``pd_write_sym`` (one 5-bit symbol is 10 BMC half-cells);
  ``pd_write_last_edge`` ("a final edge and a trailing 0").
* Chromium EC, same branch, ``common/usb_pd_protocol.c``: the table
  ``bmc4b5b[]`` (data symbols, K-codes Sync-1 11000, Sync-2 10001, RST-1
  00111, RST-2 11001, EOP 01101), ``prepare_message`` (preamble, Sync-1 x3,
  Sync-2, header, data objects, CRC, EOP), ``analyze_rx`` and
  ``decode_short`` (symbols are received least significant symbol and bit
  first; the CRC covers the header and data objects only).
* Chromium EC, same branch, ``common/crc.c``: CRC-32 with polynomial
  0x04C11DB7, reflected table, ``CRC32_INITIAL 0xFFFFFFFF``, result XORed
  with 0xFFFFFFFF. RevEng CRC catalogue, CRC-32/ISO-HDLC: width 32, poly
  0x04c11db7, init 0xffffffff, refin/refout true, xorout 0xffffffff, check
  0xcbf43926, residue 0xdebb20e3 (checked by :func:`selftest`).
* Chromium EC master ``include/usb_pd.h`` and Linux
  ``include/linux/usb/pd.h``: the message header (type 4:0, data role 5,
  revision 7:6, power role 8, message ID 11:9, number of data objects
  14:12, extended 15), GoodCRC = control type 1, Source_Capabilities = data
  type 1, Request = data type 2.

* USB Power Delivery Specification, Revision 3.3, Version 1.0 (October
  2026, usb.org), read 2026-12-23: Table 5.9, fBitRate 270 / 300 / 330
  kbit/s; Table 5.10, tEndDriveBMC (time to cease driving after the end
  of the last bit of the frame) at most 23 us, tHoldLowBMC (time to cease
  driving after the final high-to-low transition) at least 1 us,
  tInterFrameGap at least 25 us, tStartDrive -1 to 1 us; 5.3.4.9, the
  next frame's transmitter waits tInterFrameGap after a frame it sent or
  received, a GoodCRC reply included; Table 7.10 and 7.31.1, tTransmit at
  most 195 us, from the last bit of the received EOP to the first bit of
  the GoodCRC's preamble; 5.3.2.2, a receiver Shall take four right SOP
  K-codes as valid and May take three (this model and the firmware
  require four, as the specification recommends).
* TI TUSB422 data sheet, SLLSEW6C, 6.6 Timing Requirements, "CC pins in PD
  mode": the same bit rate, tEndDriveBMC and tHoldLowBMC (1 to 23 us),
  and an inter-frame gap of at least 25 us.
"""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

from tools.protomodels.bench import Model

CLOCK_HZ = 45.45e6
BIT_RATE = 300_000
BIT = CLOCK_HZ / BIT_RATE              # 151.5 clocks at 45.45 MHz
PREAMBLE_BITS = 64

#: 4b5b data symbols, nibble -> 5-bit code (bmc4b5b[], value written MSB first).
ENC = [0x1E, 0x09, 0x14, 0x15, 0x0A, 0x0B, 0x0E, 0x0F,
       0x12, 0x13, 0x16, 0x17, 0x1A, 0x1B, 0x1C, 0x1D]
SYNC1, SYNC2, RST1, RST2, EOP, SYNC3 = 0x18, 0x11, 0x07, 0x19, 0x0D, 0x06
KCODES = {SYNC1: "Sync-1", SYNC2: "Sync-2", RST1: "RST-1", RST2: "RST-2",
          EOP: "EOP", SYNC3: "Sync-3"}
SOP = (SYNC1, SYNC1, SYNC1, SYNC2)
DEC = {code: n for n, code in enumerate(ENC)}

GOODCRC, SOURCE_CAP, REQUEST = 1, 1, 2


def crc32(nibbles: Sequence[int], crc: int = 0xFFFFFFFF) -> int:
    """The CRC register (reflected, no final XOR) after ``nibbles``, each
    entering least significant bit first, as they are sent."""
    for n in nibbles:
        for i in range(4):
            fb = (crc ^ (n >> i)) & 1
            crc >>= 1
            if fb:
                crc ^= 0xEDB88320
    return crc


def bytes_nibbles(data: bytes) -> List[int]:
    out = []
    for b in data:
        out += [b & 15, b >> 4]
    return out


def word_nibbles(value: int, bits: int) -> List[int]:
    return [(value >> (4 * i)) & 15 for i in range(bits // 4)]


def header(mtype: int, nobj: int, msg_id: int, rev: int = 1,
           power_role: int = 0, data_role: int = 0) -> int:
    return (mtype & 31 | data_role << 5 | (rev & 3) << 6 | power_role << 8
            | (msg_id & 7) << 9 | (nobj & 7) << 12)


def payload_nibbles(hdr: int, objects: Sequence[int]) -> List[int]:
    out = word_nibbles(hdr, 16)
    for obj in objects:
        out += word_nibbles(obj, 32)
    return out


def message_symbols(hdr: int, objects: Sequence[int] = (),
                    crc_flip: int = 0) -> List[int]:
    """SOP, header, objects, CRC (XOR ``crc_flip`` to corrupt it), EOP."""
    pay = payload_nibbles(hdr, objects)
    crc = (crc32(pay) ^ 0xFFFFFFFF) ^ crc_flip
    return list(SOP) + [ENC[n] for n in pay + word_nibbles(crc, 32)] + [EOP]


def message_bits(hdr: int, objects: Sequence[int] = (), crc_flip: int = 0) -> List[int]:
    """Preamble (64 alternating bits from 0) then every symbol LSB first."""
    bits = [i & 1 for i in range(PREAMBLE_BITS)]
    for sym in message_symbols(hdr, objects, crc_flip):
        bits += [(sym >> i) & 1 for i in range(5)]
    return bits


# ------------------------------------------------------------- the BMC line
def bmc_edges(bits: Sequence[int], start: float, bit: float = BIT) -> List[Tuple[int, int]]:
    """(cycle, level) of every edge of ``bits`` in BMC from an idle low
    line: an edge at the start of every bit, one more in the middle of a 1;
    then the final edge at the end of the last bit and, if that leaves the
    line high, a fall half a bit later (pd_write_last_edge: "a final edge
    and a trailing 0"; TUSB422 tEndDriveBMC and tHoldLowBMC bound it)."""
    out, level = [], 0
    for k, b in enumerate(list(bits) + [0]):
        level ^= 1
        out.append((round(start + k * bit), level))
        if b and k < len(bits):
            level ^= 1
            out.append((round(start + (k + 0.5) * bit), level))
    if level:
        out.append((round(start + (len(bits) + 0.5) * bit), 0))
    return out


def decode_edges(edges: Sequence[int], bit: float = BIT) -> List[int]:
    """Bits from the cycle numbers of successive edges, the first a bit
    boundary: an interval over 3/4 bit is a 0, two short ones are a 1."""
    bits, k = [], 0
    while k + 1 < len(edges):
        if edges[k + 1] - edges[k] > 0.75 * bit:
            bits.append(0)
            k += 1
        elif k + 2 < len(edges):
            bits.append(1)
            k += 2
        else:
            break
    return bits


class Message:
    """A parsed message: ``header``, ``objects``, ``crc_ok`` and why not."""

    def __init__(self, header=None, objects=(), crc_ok=False, error=None,
                 preamble=0):
        self.header, self.objects, self.crc_ok = header, list(objects), crc_ok
        self.error, self.preamble = error, preamble

    @property
    def msg_id(self) -> int:
        return (self.header >> 9) & 7

    @property
    def mtype(self) -> int:
        return self.header & 31

    @property
    def nobj(self) -> int:
        return (self.header >> 12) & 7

    def __repr__(self) -> str:
        return "Message(%s, %s, crc_ok=%s, error=%s)" % (
            None if self.header is None else hex(self.header),
            [hex(o) for o in self.objects], self.crc_ok, self.error)


def parse_bits(bits: Sequence[int]) -> Message:
    """Find the SOP after the preamble, then 4b5b symbols up to the EOP."""
    sop = []
    for s in SOP:
        sop += [(s >> i) & 1 for i in range(5)]
    at = next((i for i in range(len(bits) - 19) if list(bits[i:i + 20]) == sop), None)
    if at is None:
        return Message(error="no SOP")
    syms, i = [], at + 20
    while i + 5 <= len(bits):
        syms.append(sum(bits[i + j] << j for j in range(5)))
        i += 5
        if syms[-1] == EOP:
            break
    if not syms or syms[-1] != EOP:
        return Message(error="no EOP", preamble=at)
    if any(s not in DEC for s in syms[:-1]):
        return Message(error="bad symbol", preamble=at)
    nib = [DEC[s] for s in syms[:-1]]
    if len(nib) < 12 or len(nib) % 8 != 4:
        return Message(error="length", preamble=at)
    words = [sum(nib[k + j] << (4 * j) for j in range(4)) for k in range(0, len(nib), 4)]
    hdr = words[0]
    objs = [words[k] | words[k + 1] << 16 for k in range(1, len(words) - 2, 2)]
    m = Message(hdr, objs, crc_ok=crc32(nib) == RESIDUE, preamble=at)
    if len(objs) != m.nobj:
        m.error = "length"
    return m


#: The register after a whole message with a right CRC (RevEng residue).
RESIDUE = 0xDEBB20E3


def selftest() -> None:
    """CRC-32/ISO-HDLC check value and residue (RevEng), and a round trip."""
    nib = bytes_nibbles(b"123456789")
    assert crc32(nib) ^ 0xFFFFFFFF == 0xCBF43926
    crc = crc32(nib) ^ 0xFFFFFFFF
    assert crc32(nib + word_nibbles(crc, 32)) == RESIDUE
    hdr = header(SOURCE_CAP, 1, 3, power_role=1)
    m = parse_bits(message_bits(hdr, [0x0801912C]))
    assert m.crc_ok and m.header == hdr and m.objects == [0x0801912C]


# ------------------------------------------------------------ bench models
class CcLine(Model):
    """The CC wire seen from the logic side of two transceivers.

    The far end (a source, played from an edge list) and the sink (the
    chip's ``tx`` level, driven onto the wire while ``txen`` is high) share
    one wire; the chip reads it on ``rx``. Idle (nobody drives) is low.
    Both driving at once is recorded in :attr:`collisions`. Every wire edge
    is recorded in :attr:`edges` as ``(cycle, level, who)``, ``who`` being
    "src" or "sink". One clock from a chip output to the wire."""

    def __init__(self, rx=("ui", 0), tx=("uo", 0), txen=("uo", 1)):
        self.rx, self.tx, self.txen = rx, tx, txen
        self.sched: List[Tuple[int, int]] = []
        self.src_level = 0
        self.src_busy_until = -1
        self.sink_level = 0
        self.sink_en = 0
        self.wire = 0
        self.edges: List[Tuple[int, int, str]] = []
        self.collisions: List[int] = []
        self.txen_rises: List[int] = []
        self.txen_falls: List[int] = []

    def send(self, bits: Sequence[int], start: int, bit: float = BIT) -> List[Tuple[int, int]]:
        """Schedule a source transmission of ``bits`` from cycle ``start``."""
        e = bmc_edges(bits, start, bit)
        self.sched += e
        self.sched.sort()
        self.src_busy_until = max(self.src_busy_until, e[-1][0])
        return e

    def src_end(self) -> int:
        return self.src_busy_until

    def drive(self, drive, cycle):
        while self.sched and self.sched[0][0] <= cycle:
            self.src_level = self.sched.pop(0)[1]
        level = self.src_level | (self.sink_level & self.sink_en)
        if self.sink_en and cycle <= self.src_busy_until:
            self.collisions.append(cycle)
        if level != self.wire:
            self.edges.append((cycle, level, "sink" if self.sink_en else "src"))
            self.wire = level
        drive.set(self.rx, level)

    def observe(self, lines):
        en = lines.get(self.txen)
        if en and not self.sink_en:
            self.txen_rises.append(lines.cycle)
        if self.sink_en and not en:
            self.txen_falls.append(lines.cycle)
        self.sink_en = en
        self.sink_level = lines.get(self.tx)

    def sink_edges(self, after: int = 0) -> List[int]:
        return [c for c, _, who in self.edges if who == "sink" and c >= after]

    def sink_message(self, after: int = 0) -> Message:
        """Decode the sink's transmission after cycle ``after``."""
        return parse_bits(decode_edges(self.sink_edges(after)))
