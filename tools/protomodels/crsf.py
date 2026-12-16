"""CRSF (Crossfire / ExpressLRS) reference models: the CRC-8, the channel
packing, frames, a stream decoder, and line models built on ``uart.py``.

Written from the protocol's sources, never from the firmware. Files and
lines as fetched from each project's default branch on 2026-12-15:

* TBS, "CRSF protocol" specification in markdown,
  ``tbs-fpv/tbs-crsf-spec`` ``crsf.md`` (the official spec, which the
  crsf-wg wiki now says obsoletes its own pages): the frame is
  ``<sync/address> <length> <type> <payload> <CRC>``; the length counts
  the bytes after it ("excluding Sync byte and Frame Length"), "Valid range
  is between 2 and 62 ... out of valid range the frame must be discarded";
  the CRC-8 polynomial ``x^7 + x^6 + x^4 + x^2 + x^0 (0xD5)`` "includes
  Type and Payload" and not the sync byte or the length; multi-byte fields
  are big endian; receiver to flight controller is a two-wire full-duplex
  UART, non-inverted, "416666 baud 8N1"; handset to TX module is single
  wire half duplex at 400 kbaud.
* Betaflight ``src/main/rx/crsf.c``: lines 89-99 "420000 baud", "not
  inverted", "8 Bit", "1 Stop bit", "Big endian"; lines 56-57
  ``CRSF_TIME_NEEDED_PER_FRAME_US 1748``, ``CRSF_TIME_BETWEEN_FRAMES_US
  6667``; lines 59-60 ``CRSF_DIGITAL_CHANNEL_MIN 172``, ``MAX 1811``;
  lines 338-340 the CRC over the type and ``frameLength - 2`` payload
  bytes, from 0; lines 355-359 the length rule 2 .. 62; lines 379-389 the
  position reset on the frame time-out; lines 402-410 the frame length
  ``frameLength + 2`` and the CRC compared with the last byte; line 420
  RC channels taken only when ``deviceAddress ==
  CRSF_ADDRESS_FLIGHT_CONTROLLER``; lines 622-629 the scaling
  ``0.62477120195241 * x + 881`` us (172 -> 988, 992 -> 1500, 1811 ->
  2012).
* Betaflight ``src/main/rx/crsf_protocol.h``: lines 30-36
  ``CRSF_BAUDRATE 420000`` (416666 with ``USE_CRSF_OFFICIAL_SPEC``; "Rev7
  CRSF docs: UART runs at 400000 baud"); line 39 ``CRSF_SYNC_BYTE 0xC8``;
  line 41 ``CRSF_FRAME_SIZE_MAX 64``; lines 110-115 battery 8, link
  statistics 10, RC channels 22 payload bytes; lines 150-155 the addresses
  0xC8 flight controller, 0xEA radio, 0xEC receiver, 0xEE transmitter.
* Betaflight ``src/main/common/crc.c`` lines 63-74: ``crc ^= a`` then
  eight rounds of ``crc = (crc << 1) ^ poly`` when bit 7 is set, i.e.
  MSB first, not reflected, no final XOR; ``crc.h`` line 33
  ``crc8_dvb_s2`` uses 0xD5.
* crsf-wg wiki ``Message-Format`` and ``Physical-Layer`` pages: the RC
  channels are "16x channels packed to 11 bits (LSB-first, little
  endian)", with the worked frame for all channels at 992, ``c8 18 16 e0
  03 1f f8 ... 7c ad`` (CRC 0xAD); "Betaflight / iNav / ExpressLRS use
  420000 baud".
* ExpressLRS ``src/include/crsf_protocol.h`` lines 20-24 the same channel
  range and lines 381-390 the link statistics fields: uplink RSSI 1, RSSI
  2 (dBm x -1), uplink LQ, uplink SNR (int8), active antenna, RF mode,
  uplink TX power, downlink RSSI, LQ, SNR.

**Unchecked**: the CRC-8 check value 0xBC for ``b"123456789"`` is the
catalogue value of CRC-8/DVB-S2 and was computed, not read in the sources
above (the worked frame's 0xAD was); the frame periods used in the tests
(4 ms, ELRS's 250 Hz) are common settings, not figures from the sources.

Line coding: UART 8N1, LSB first, idle high, at 420000 baud by default;
``uart.UartTx`` and ``uart.UartRx`` are the line models. Bit periods are in
core clocks and may be fractional, as in ``uart.py``.
"""

from __future__ import annotations

import dataclasses
from typing import Iterable, List, Optional, Sequence

from .uart import UartRx, UartTx

BAUD = 420000                   # Betaflight, iNav, ExpressLRS
BAUD_TBS = 416666               # TBS spec, receiver to flight controller
BAUD_REV7 = 400000              # Rev7 docs (Betaflight crsf_protocol.h)
POLY = 0xD5
ADDR_FC, ADDR_RADIO, ADDR_RX, ADDR_TX = 0xC8, 0xEA, 0xEC, 0xEE
SYNC = ADDR_FC
LEN_MIN, LEN_MAX = 2, 62
FRAME_MAX = 64
TYPE_BATTERY, TYPE_LINK_STATS, TYPE_RC = 0x08, 0x14, 0x16
RC_PAYLOAD, LINK_STATS_PAYLOAD, BATTERY_PAYLOAD = 22, 10, 8
CHANNELS, CH_BITS = 16, 11
CH_MIN, CH_MID, CH_MAX = 172, 992, 1811
FRAME_TIMEOUT_US = 1748         # Betaflight: time a frame may take
BITS_PER_BYTE = 10              # start, 8 data, stop


def crc8(data: Iterable[int], crc: int = 0) -> int:
    """CRC-8/DVB-S2 (polynomial 0xD5, MSB first, no reflection, no final
    XOR), Betaflight's ``crc8_dvb_s2``."""
    for byte in data:
        crc ^= byte & 0xFF
        for _ in range(8):
            crc = ((crc << 1) ^ POLY) & 0xFF if crc & 0x80 else (crc << 1) & 0xFF
    return crc


def pack_channels(channels: Sequence[int]) -> List[int]:
    """16 channels of 11 bits into 22 bytes, channel k in bits 11k ..
    11k + 10 of the little-endian field (values taken mod 2048)."""
    assert len(channels) == CHANNELS
    field = 0
    for k, v in enumerate(channels):
        field |= (v & 0x7FF) << (CH_BITS * k)
    return [(field >> (8 * i)) & 0xFF for i in range(RC_PAYLOAD)]


def unpack_channels(payload: Sequence[int]) -> List[int]:
    assert len(payload) == RC_PAYLOAD
    field = sum(b << (8 * i) for i, b in enumerate(payload))
    return [(field >> (CH_BITS * k)) & 0x7FF for k in range(CHANNELS)]


def frame(ftype: int, payload: Sequence[int], addr: int = ADDR_FC) -> List[int]:
    """A whole frame: address, length (type + payload + CRC), type,
    payload, CRC-8 over the type and the payload."""
    body = [ftype] + list(payload)
    return [addr, len(body) + 1] + body + [crc8(body)]


def rc_frame(channels: Sequence[int], addr: int = ADDR_FC) -> List[int]:
    return frame(TYPE_RC, pack_channels(channels), addr)


def link_stats_frame(fields: Sequence[int], addr: int = ADDR_FC) -> List[int]:
    """Type 0x14: the ten one-byte fields, in ExpressLRS's order."""
    assert len(fields) == LINK_STATS_PAYLOAD
    return frame(TYPE_LINK_STATS, [f & 0xFF for f in fields], addr)


def battery_frame(decivolts: int, deciamps: int, mah: int, percent: int,
                  addr: int = ADDR_FC) -> List[int]:
    """Type 0x08, big endian: voltage and current in 0.1 units (16 bits),
    capacity used in mAh (24 bits), remaining in per cent."""
    payload = [(decivolts >> 8) & 0xFF, decivolts & 0xFF, (deciamps >> 8) & 0xFF,
               deciamps & 0xFF, (mah >> 16) & 0xFF, (mah >> 8) & 0xFF, mah & 0xFF,
               percent & 0xFF]
    return frame(TYPE_BATTERY, payload, addr)


def channel_us(value: int) -> float:
    """Betaflight's scaling of a channel value to microseconds."""
    return 0.62477120195241 * value + 881


@dataclasses.dataclass
class Frame:
    addr: int
    length: int
    ftype: Optional[int]
    payload: List[int]
    crc: Optional[int]
    verdict: str            # "good", "crc", "length", "truncated"

    @property
    def channels(self) -> Optional[List[int]]:
        """The channels Betaflight takes: a good 0x16 frame of length 24
        from address 0xC8."""
        if (self.verdict == "good" and self.ftype == TYPE_RC and self.addr == ADDR_FC
                and self.length == RC_PAYLOAD + 2):
            return unpack_channels(self.payload)
        return None


def decode(data: Sequence[int], *, ends: Sequence[int] = ()) -> List[Frame]:
    """Split a byte stream into frames by their length bytes. ``ends`` are
    the indices before which the line was idle long enough to end a frame
    (a gap; Betaflight's frame time-out plays this part): a frame not
    complete there is truncated and the next byte starts a new one. A
    length outside 2 .. 62 is discarded (TBS); here, as in a receiver that
    then waits for idle, the bytes up to the next gap are dropped."""
    frames: List[Frame] = []
    ends = set(ends)
    i, n = 0, len(data)
    while i < n:
        start = i
        nxt_gap = min([e for e in ends if e > start] + [n])
        if start + 1 >= nxt_gap:
            frames.append(Frame(data[start], 0, None, [], None, "truncated"))
            i = nxt_gap
            continue
        length = data[start + 1]
        if not LEN_MIN <= length <= LEN_MAX:
            frames.append(Frame(data[start], length, None, [], None, "length"))
            i = nxt_gap
            continue
        end = start + 2 + length
        if end > nxt_gap:
            body = list(data[start + 2:nxt_gap])
            frames.append(Frame(data[start], length, body[0] if body else None,
                                body[1:], None, "truncated"))
            i = nxt_gap
            continue
        body = list(data[start + 2:end - 1])
        crc = data[end - 1]
        frames.append(Frame(data[start], length, body[0], body[1:], crc,
                            "good" if crc8(body) == crc else "crc"))
        i = end
    return frames


class CrsfTx(UartTx):
    """An 8N1 sender of CRSF bytes (idle high) with error injection."""

    def __init__(self, pin, bit_clocks: float) -> None:
        super().__init__(pin, bit_clocks, idle=1)

    def send_bytes(self, data: Iterable[int], *, start: Optional[float] = None,
                   stop_low: Sequence[int] = ()) -> int:
        """Queue ``data`` back to back; byte ``k`` in ``stop_low`` has a low
        stop bit. Returns the first start edge's cycle."""
        first = None
        for k, value in enumerate(data):
            t = self.send_frame(value, stop=0 if k in stop_low else 1,
                                start=start if k == 0 else None)
            first = t if first is None else first
        return first

    def idle_until(self, cycle: float) -> None:
        self._free_at = max(self._free_at, float(cycle))

    @property
    def end(self) -> float:
        """The cycle the last queued stop bit ends."""
        return self._free_at


class CrsfRx(UartRx):
    """Decodes 8N1 bytes on a chip output and splits them into frames; a
    gap of ``gap_bits`` bit times between bytes ends a frame."""

    def __init__(self, pin, bit_clocks: float, *, gap_bits: float = 20) -> None:
        super().__init__(pin, bit_clocks)
        self.gap_bits = gap_bits

    def crsf_frames(self) -> List[Frame]:
        """Every byte received so far, framing errors included, as frames."""
        got = self.frames
        ends = [k for k in range(1, len(got))
                if got[k].start - got[k - 1].start
                > (BITS_PER_BYTE + self.gap_bits) * self.bit_clocks]
        return decode([f.value for f in got], ends=ends)
