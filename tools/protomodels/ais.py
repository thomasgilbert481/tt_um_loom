"""AIS (ship Automatic Identification System) reference models, at baseband,
for firmware/ais_tx.loom and firmware/ais_rx.loom (D-035).

Written from Recommendation ITU-R M.1371-6 (02/2026), read 2026-12-25 (the
-5 edition the batch was briefed on is no longer served by itu.int; -6
supersedes it and its Annex 2 text below is what was read), never from the
firmware or the engine:

* A2-2.4: 9 600 bit/s +- 50 ppm.
* A2-2.5 and A2-3.2.2.3: a 24-bit training sequence of alternating 0s and 1s
  ("010101010..."), not stuffed; A2-2.5 says it "may begin with a 1 or a 0
  since NRZI encoding is used" (these models and the program begin with 0).
* A2-2.6: NRZI, "a change in the level when a zero (0) is encountered".
* A2-3.2.2.1: between the flags, a 0 is inserted after five consecutive 1s;
  the receiver removes the first 0 after five 1s.
* A2-3.2.2.2: the packet is HDLC (ISO/IEC 13239) with the control field
  omitted: ramp up, training sequence, start flag, data, FCS, end flag,
  buffer; 256 bits in all, one slot (Table 12: 8 + 24 + 8 + 168 + 16 + 8 +
  24).
* A2-3.2.2.4 and 3.2.2.7: start and end flag 01111110 (7Eh), not stuffed.
* A2-3.2.2.6: FCS, the CRC-16 of ISO/IEC 13239, preset to ones, over the
  data portion only. Its bit order and complement are HDLC's; the RevEng
  catalogue's CRC-16/IBM-SDLC (width 16, poly 0x1021, init 0xFFFF, refin and
  refout true, xorout 0xFFFF, check 0x906E, residue 0xF0B8) is that CRC, and
  an open decoder checks AIS the same way: AIS-catcher
  Source/Marine/AIS.cpp, Decoder::CRC16 (reflected poly 0x8408, init 0xFFFF,
  every received bit after destuffing fed in air order, FCS included, and
  the register compared with ~0x0F47 = 0xF0B8).
* A2-3.2.2.10, Figure 8 table: T0 0 ms slot start, RF power on; TTS
  0.833 ms the training sequence begins; T2 3.333 ms the start flag; Ts
  4.167 ms end of the start flag, the data begin; T3 24.167 ms end of
  transmission with no stuff bits; T5 26.667 ms the next slot. At 9 600
  bit/s these are bit 8, 32, 40, 232 and 256 of the slot.
* A2-3.2.2.11: a long packet takes at most five consecutive slots, with one
  overhead (ramp, training, flags, FCS, buffer) and no filler.
* A2-3.3.7: message fields are defined most significant bit first and
  grouped top to bottom into bytes; "Each byte should be output with least
  significant bit first"; unused bits of the last byte are zero. So a field
  is not sent MSB first on the air: the six-bit message ID of Table 17's
  example goes out as the byte's bit 0 first. These models keep a message as
  its bytes in table order (bit 7 of byte 0 is the message's first bit), and
  the air order is :func:`air_bits` of them.
* A7-3.1, Table 46: Messages 1, 2, 3, the position report, 168 bits. In -6
  the field after the special manoeuvre indicator is 2 spare bits and a
  1-bit transmit power flag (gpsd's AIVDM table, written from an older
  edition, has 3 spare bits there; the bit positions are the same).

Test vector: the AIVDM payload "15M67FC000G?ufbE`FepT@3n00Sa" from pyais
tests/test_decode.py, test_msg_type_1_a, whose asserted fields are mmsi
366053209, status 3, turn 0, speed 0.0, accuracy 0, lon -122.341618, lat
37.802118, course 219.3, heading 1, second 59, maneuver 0, raim 0, radio
2281. The payload armour is gpsd's AIVDM.html: each character less 48, and
less 8 more if the result is over 40, gives six bits, most significant
first. An AIVDM sentence carries no FCS, so the FCS of that message comes
from :func:`fcs_octets`, whose CRC is held to the catalogue's check value.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

from tools.protomodels.bench import Drive, Lines, Model, PinSpec, pad_of
from tools.protomodels.manchester import EdgeLog

BIT_RATE = 9600             # A2-2.4
RAMP_BITS = 8               # Table 12
TRAIN_BITS = 24             # A2-2.5
FLAG = 0x7E                 # A2-3.2.2.4
DATA_BITS = 168             # A2-3.2.2.5, the default packet
BUFFER_BITS = 24            # A2-3.2.2.8
SLOT_BITS = 256             # A2-3.2.2.2
MAX_SLOTS = 5               # A2-3.2.2.11
#: Figure 8's events, in bits from the slot start at 9 600 bit/s.
T_TS, T_2, T_S, T_3, T_5 = 8, 32, 40, 232, 256
#: Figure 8's times in milliseconds, as the table gives them.
T_MS = {"TTS": 0.833, "T2": 3.333, "Ts": 4.167, "T3": 24.167, "T5": 26.667}
GOOD_RESIDUE = 0xF0B8       # RevEng CRC-16/IBM-SDLC residue (reflected)
CHECK_INPUT, CHECK_FCS = b"123456789", 0x906E

#: pyais tests/test_decode.py, test_msg_type_1_a.
VECTOR_PAYLOAD = "15M67FC000G?ufbE`FepT@3n00Sa"
VECTOR_FIELDS = {"type": 1, "repeat": 0, "mmsi": 366053209, "status": 3,
                 "turn": 0, "speed": 0, "accuracy": 0, "lon": -122.341618,
                 "lat": 37.802118, "course": 2193, "heading": 1, "second": 59,
                 "maneuver": 0, "raim": 0, "radio": 2281}

#: A7-3.1 Table 46 (M.1371-6), (name, bits, signed), top to bottom.
TYPE1_FIELDS: Tuple[Tuple[str, int, bool], ...] = (
    ("type", 6, False), ("repeat", 2, False), ("mmsi", 30, False),
    ("status", 4, False), ("turn", 8, True), ("speed", 10, False),
    ("accuracy", 1, False), ("lon", 28, True), ("lat", 27, True),
    ("course", 12, False), ("heading", 9, False), ("second", 6, False),
    ("maneuver", 2, False), ("spare", 2, False), ("txpower", 1, False),
    ("raim", 1, False), ("radio", 19, False))
assert sum(f[1] for f in TYPE1_FIELDS) == DATA_BITS


# ------------------------------------------------------------------- FCS
def fcs16(data: Sequence[int], fcs: int = 0xFFFF) -> int:
    """The ISO/IEC 13239 register after ``data`` (bytes in table order, each
    sent LSB first, so the reflected byte-wise form is the bit-serial CRC in
    air order). Not complemented."""
    for byte in data:
        fcs ^= byte & 0xFF
        for _ in range(8):
            fcs = (fcs >> 1) ^ 0x8408 if fcs & 1 else fcs >> 1
    return fcs


def fcs_octets(data: Sequence[int]) -> bytes:
    """The two FCS octets as sent after ``data``: the complement, low octet
    first, each LSB first (the x^15 coefficient first)."""
    f = fcs16(data) ^ 0xFFFF
    return bytes([f & 0xFF, f >> 8])


def crc_bits(bits: Sequence[int], crc: int = 0xFFFF) -> int:
    """AIS-catcher's Decoder::CRC16 loop: the register after ``bits`` in air
    order. Over data and FCS a good packet leaves :data:`GOOD_RESIDUE`."""
    for b in bits:
        crc = (crc >> 1) ^ 0x8408 if (b ^ crc) & 1 else crc >> 1
    return crc


# ------------------------------------------------------- message and bits
def unarmor(payload: str, fill: int = 0) -> List[int]:
    """gpsd AIVDM.html: the message bits of an armoured payload, first first."""
    bits: List[int] = []
    for ch in payload:
        v = ord(ch) - 48
        if v > 40:
            v -= 8
        assert 0 <= v < 64, ch
        bits += [(v >> (5 - i)) & 1 for i in range(6)]
    return bits[:len(bits) - fill] if fill else bits


def bits_to_bytes(bits: Sequence[int]) -> bytes:
    """Message bits (table order) grouped into bytes, the first bit in bit 7;
    unused bits of the last byte zero (A2-3.3.7)."""
    padded = list(bits) + [0] * (-len(bits) % 8)
    return bytes(sum(b << (7 - i) for i, b in enumerate(padded[k:k + 8]))
                 for k in range(0, len(padded), 8))


def bytes_to_bits(data: Sequence[int]) -> List[int]:
    """Inverse of :func:`bits_to_bytes`: table order, bit 7 of each first."""
    return [(byte >> (7 - i)) & 1 for byte in data for i in range(8)]


def fields(bits: Sequence[int], table=TYPE1_FIELDS) -> Dict[str, int]:
    """The fields of a message (raw integers, signed ones two's complement)."""
    out: Dict[str, int] = {}
    pos = 0
    for name, n, signed in table:
        v = 0
        for b in bits[pos:pos + n]:
            v = (v << 1) | b
        if signed and v >> (n - 1):
            v -= 1 << n
        out[name] = v
        pos += n
    return out


def build(values: Dict[str, int], table=TYPE1_FIELDS) -> List[int]:
    """Message bits from raw field values (missing ones 0)."""
    bits: List[int] = []
    for name, n, _ in table:
        v = values.get(name, 0) & ((1 << n) - 1)
        bits += [(v >> (n - 1 - i)) & 1 for i in range(n)]
    return bits


def air_bits(data: Sequence[int]) -> List[int]:
    """Bytes in air order: each least significant bit first (A2-3.3.7)."""
    return [(byte >> i) & 1 for byte in data for i in range(8)]


FLAG_BITS = air_bits([FLAG])                    # 0 1 1 1 1 1 1 0
TRAIN = [i & 1 for i in range(TRAIN_BITS)]      # 0 1 0 1 ... (A2-3.2.2.3)


def stuff(bits: Sequence[int]) -> Tuple[List[int], List[int]]:
    """A2-3.2.2.1: a 0 after every five consecutive 1s. Returns the stuffed
    bits and the index of every inserted 0 in them."""
    out: List[int] = []
    where: List[int] = []
    ones = 0
    for b in bits:
        out.append(b)
        ones = ones + 1 if b else 0
        if ones == 5:
            where.append(len(out))
            out.append(0)
            ones = 0
    return out, where


def packet_bits(data: Sequence[int], *, flip: Optional[int] = None,
                fcs_xor: int = 0) -> List[int]:
    """Everything sent after the ramp: training sequence, start flag, data
    and FCS stuffed, end flag. ``flip`` inverts that bit of the data (before
    the FCS is computed over the true data: a line error); ``fcs_xor`` is
    XORed into the transmitted FCS value."""
    data = bytes(data)
    f = (fcs16(data) ^ 0xFFFF) ^ fcs_xor
    body = air_bits(data)
    if flip is not None:
        body[flip] ^= 1
    body += air_bits([f & 0xFF, f >> 8])
    return TRAIN + FLAG_BITS + stuff(body)[0] + FLAG_BITS


def burst_bits(n_octets: int, stuff_bits: int) -> int:
    """Bits from the slot start to the end of transmission (T3 for no stuff
    bits): ramp, training, flags, data, FCS and the stuff bits."""
    return RAMP_BITS + TRAIN_BITS + 8 + 8 * n_octets + 16 + stuff_bits + 8


def slots(n_octets: int) -> int:
    """Slots a packet of ``n_octets`` data octets holds: Table 12's overhead
    (88 bits with the 24-bit buffer) and the data, in whole slots."""
    return -(-(8 * n_octets + RAMP_BITS + TRAIN_BITS + 16 + 16 + BUFFER_BITS)
             // SLOT_BITS)


def nrzi(bits: Sequence[int], level: int = 0) -> List[int]:
    """A2-2.6: line levels from ``level``; a 0 changes the level."""
    out: List[int] = []
    for b in bits:
        if not b:
            level ^= 1
        out.append(level)
    return out


def un_nrzi(levels: Sequence[int], level: int = 0) -> List[int]:
    """Inverse of :func:`nrzi`: 1 where the level did not change."""
    out: List[int] = []
    for lv in levels:
        out.append(1 if lv == level else 0)
        level = lv
    return out


# --------------------------------------------------------------- deframe
@dataclass
class Packet:
    """What a receiver finds between a start flag and an end flag."""

    start: int                  # index of the first bit after the start flag
    end: int                    # index of the end flag's last bit
    bits: List[int]             # destuffed data and FCS bits, air order

    @property
    def whole(self) -> bool:
        return len(self.bits) % 8 == 0 and len(self.bits) >= 24

    @property
    def good(self) -> bool:
        return self.whole and crc_bits(self.bits) == GOOD_RESIDUE

    @property
    def octets(self) -> bytes:
        """Data and FCS as octets (each assembled LSB first)."""
        b = self.bits[:len(self.bits) - len(self.bits) % 8]
        return bytes(sum(x << i for i, x in enumerate(b[k:k + 8]))
                     for k in range(0, len(b), 8))

    @property
    def data(self) -> bytes:
        """The message bytes in table order (FCS dropped)."""
        return self.octets[:-2]


def deframe(stream: Sequence[int]) -> List[Packet]:
    """Every packet in a decoded (un-NRZI'd) bit stream: a flag (0, six 1s,
    0), then bits destuffed until the next flag; seven 1s abandon it. A flag
    followed at once by another is not a packet."""
    out: List[Packet] = []
    i, n = 0, len(stream)
    flag = list(FLAG_BITS)
    while i + 8 <= n:
        if list(stream[i:i + 8]) != flag:
            i += 1
            continue
        j = start = i + 8
        bits: List[int] = []
        ones = 0
        closed = False
        while j < n:
            b = stream[j]
            if b:
                ones += 1
                if ones == 7:
                    break
                bits.append(1)
            else:
                if ones == 6:                   # a flag: drop its 0 + six 1s
                    del bits[-6:]
                    if bits and bits[-1] == 0:
                        bits.pop()
                    closed = True
                    break
                if ones != 5:
                    bits.append(0)
                ones = 0
            j += 1
        if closed and bits:
            out.append(Packet(start, j, bits))
            i = j - 7
        elif closed:
            i = j - 7
        else:
            i = j
    return out


# ---------------------------------------------------------------- the line
class AisNode:
    """A baseband AIS sender (a GMSK demodulator's data slicer as the chip's
    receiver sees it): it puts NRZI levels on the line with its own bit
    clock, ``rate * (1 + offset)``; bit ``i`` of a burst starts
    ``ceil(i * period)`` clocks after the burst's start. Between bursts the
    line holds its level (the slicer of a quiet channel is not modelled)."""

    def __init__(self, clock: float, rate: float = BIT_RATE, *,
                 offset: float = 0.0, level: int = 0) -> None:
        self.period = clock / (rate * (1.0 + offset))
        self._level = level
        self._levels: List[int] = []
        self._t0 = 0
        self.done = True

    def send(self, bits: Sequence[int], at: int) -> None:
        """NRZI-code ``bits`` (decoded bits) and start them at cycle ``at``."""
        self._levels = nrzi(bits, self._level)
        self._t0 = at
        self.done = False

    def level(self, cycle: int) -> int:
        if not self.done:
            k = int((cycle - self._t0) // self.period)
            if k >= len(self._levels):
                self._level = self._levels[-1] if self._levels else self._level
                self.done = True
            elif k >= 0:
                return self._levels[k]
        return self._level


class AisLine(Model):
    """The chip's pins: TXD (NRZI data to the GMSK modulator) and TXEN are
    recorded; RX gets TXD of the cycle before (a wire, the loopback) or the
    node's line."""

    def __init__(self, node: Optional[AisNode] = None, *, txd: PinSpec = "OUT0",
                 txen: PinSpec = "OUT1", rx: PinSpec = "IN0") -> None:
        self.node = node
        self.txd_pad = pad_of(txd)
        self.txen_pad = pad_of(txen)
        self.rx_pad = pad_of(rx)
        self.txd_log = EdgeLog(0)
        self.txen_log = EdgeLog(0)
        self.rx_log = EdgeLog(0)
        self._tx = 0

    def drive(self, drive: Drive, cycle: int) -> None:
        drive.set(self.rx_pad, self._tx if self.node is None
                  else self.node.level(cycle))

    def observe(self, lines: Lines) -> None:
        self._tx = lines.get(self.txd_pad)
        self.txd_log.add(lines.cycle, self._tx)
        self.txen_log.add(lines.cycle, lines.get(self.txen_pad))
        self.rx_log.add(lines.cycle, lines.get(self.rx_pad))


def sample(log: EdgeLog, t0: float, period: float, n: int) -> List[int]:
    """The line's level at the middle of bits 0..n-1 of a grid from ``t0``."""
    return [log.level_at(int(t0 + (k + 0.5) * period)) for k in range(n)]
