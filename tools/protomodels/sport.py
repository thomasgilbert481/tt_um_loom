"""FrSky S.Port (SmartPort) reference models: the physical-ID check bits,
the data packet, its checksum and byte stuffing, a wire decoder, and a
poller and a sensor that sit on a single-wire pad.

Written from the protocol's sources, never from the firmware. S.Port has
no published formal standard; every figure below is from open
implementations, fetched from each project's default branch on
2026-12-17 (UTC):

* Betaflight ``src/main/telemetry/smartport.h``: lines 38-43
  ``FSSP_START_STOP = 0x7E``, ``FSSP_DLE = 0x7D``, ``FSSP_DLE_XOR = 0x20``,
  ``FSSP_DATA_FRAME = 0x10``; lines 48-52 sensor IDs 0x1B, 0x0D, 0x34,
  0x67 and (53-54) the comment "there are 32 ID's polled by smartport master,
  remaining 3 bits are crc"; lines 57-61 the payload: ``uint8_t
  frameId; uint16_t valueId; uint32_t data``, packed (so the data ID and
  the value go out little endian).
* Betaflight ``src/main/telemetry/smartport.c``: line 183
  ``SMARTPORT_BAUD 57600``; lines 215-278 the receiver: 0x7E starts a
  frame, the next byte is the sensor ID, then 0x7D marks a stuffed byte
  (``c ^= FSSP_DLE_XOR``), the checksum starts after the ID, sums the
  payload and the checksum byte with the carries folded and the packet
  is good when the sum is 0xFF; lines 280-297 the sender stuffs 0x7D and
  0x7E as 0x7D followed by the byte xor 0x20; lines 300-308 every payload
  byte and the checksum byte are stuffed; lines 490-492 "On SmartPort,
  SERIAL_INVERTED is default".
* Betaflight ``src/main/rx/frsky_crc.c`` lines 28-40: the checksum is the
  byte sum, folded (``(c & 0xFF) + (c >> 8)``) until it fits a byte, then
  ``0xFF - c``.
* EdgeTX ``radio/src/telemetry/frsky_sport.cpp`` lines 122-132
  ``checkSportPacket``: bytes 1 .. 7 of the 8-byte packet (the ID byte
  excluded), the sum folded at every byte, good when 0xFF; lines 258-262
  the physical ID is ``packet[0] & 0x1F``, then the frame type, the
  16-bit data ID and the 32-bit value. ``radio/src/telemetry/frsky.h``
  lines 82-84 ``START_STOP 0x7E``, ``BYTE_STUFF 0x7D``, ``STUFF_MASK
  0x20``.
* marhar/FrSkySportTelemetry (a copy of the pawelsky FrSky S-Port
  telemetry library, last commit 2020-05-24) ``FrSkySportSensor.h``
  lines 19-23: the 28 polled IDs "including the CRC", ID1 = 0x00, ID2 =
  0xA1, ... ID28 = 0x1B; ``FrSkySportSingleWireSerial.cpp`` lines 30-44
  ``SERIAL_8N1_RXINV_TXINV`` at 57600, lines 177-187 a poll is 0x7E then
  the ID byte, the line turned to receive after it, lines 189-217 the
  stuffing and the folded checksum ``0xFF - crc``, lines 219-237 a data
  frame 0x10, the data ID and the value low byte first;
  ``FrSkySportPolling.h`` line 19 ``POLLING_ID_POLL_TIME 12`` (ms), line
  14 ``FRSKY_POLLED_ID_COUNT 28``.

The check bits. No source states a formula; this model uses
``b5 = i0^i1^i2``, ``b6 = i2^i3^i4``, ``b7 = i0^i2^i4`` (``i`` the 5-bit ID),
which reproduces all 28 IDs of the table above and Betaflight's four
(``SENSOR_IDS`` below; ``tools/tests/test_fw_sport.py`` checks every
one). **Unchecked**: IDs 28 to 31 are outside the table, so their check
bits are the formula's extrapolation.

**Unchecked**: the poll interval (12 ms is the library's, not a receiver
maker's figure), and the answer window: no source gives the time a
sensor has to start its answer or the gap allowed between its bytes. The
library's sensor answers as soon as it has read the ID byte, the poller
turns its line round right after the ID byte. The figures this model
uses (``ANSWER_BITS`` and ``GAP_BITS``) are the programs' choices.

Line coding: UART 8N1, LSB first, at 57600 baud, inverted: the line idles
low, a start bit is high, a stop bit low. Bit periods are in core clocks
and may be fractional (789.14 clocks at 45.45 MHz).
"""

from __future__ import annotations

import dataclasses
from collections import deque
from typing import Iterable, List, Optional, Sequence, Tuple

from .bench import Drive, Lines, Model, PinSpec, pad_of

BAUD = 57600
START = 0x7E                    # FSSP_START_STOP
STUFF = 0x7D                    # FSSP_DLE
XOR = 0x20                      # FSSP_DLE_XOR
DATA_FRAME = 0x10               # FSSP_DATA_FRAME
POLL_MS = 12                    # library poll period (unchecked)
#: FrSkySportSensor.h lines 20-23: ID1 .. ID28 with their check bits.
SENSOR_IDS = [0x00, 0xA1, 0x22, 0x83, 0xE4, 0x45, 0xC6, 0x67, 0x48, 0xE9,
              0x6A, 0xCB, 0xAC, 0x0D, 0x8E, 0x2F, 0xD0, 0x71, 0xF2, 0x53,
              0x34, 0x95, 0x16, 0xB7, 0x98, 0x39, 0xBA, 0x1B]
ANSWER_BITS = 40                # the programs' answer window (unchecked)
GAP_BITS = 10                   # the programs' gap between answer bytes (unchecked)


def phys_id(ident: int) -> int:
    """The ID byte for a 5-bit physical ID: the ID and three check bits."""
    i = [(ident >> k) & 1 for k in range(5)]
    if not 0 <= ident < 32:
        raise ValueError("physical ID %r outside 0..31" % ident)
    b5, b6, b7 = i[0] ^ i[1] ^ i[2], i[2] ^ i[3] ^ i[4], i[0] ^ i[2] ^ i[4]
    return ident | b5 << 5 | b6 << 6 | b7 << 7


def id_valid(byte: int) -> bool:
    """Whether an ID byte's check bits match its low five bits."""
    return phys_id(byte & 0x1F) == byte


def fold_sum(data: Iterable[int]) -> int:
    """The byte sum with every carry added back (frsky_crc.c 28-36)."""
    c = 0
    for b in data:
        c += b & 0xFF
        c = (c & 0xFF) + (c >> 8)
    return c


def checksum(payload: Sequence[int]) -> int:
    """The checksum byte of a 7-byte payload: 0xFF minus the folded sum."""
    return 0xFF - fold_sum(payload)


def packet(data_id: int, value: int, frame: int = DATA_FRAME) -> List[int]:
    """The 8 unstuffed bytes of an answer: frame type, data ID and value
    little endian, checksum."""
    payload = [frame & 0xFF, data_id & 0xFF, (data_id >> 8) & 0xFF]
    payload += [(value >> (8 * k)) & 0xFF for k in range(4)]
    return payload + [checksum(payload)]


def packet_ok(data: Sequence[int]) -> bool:
    """EdgeTX checkSportPacket on the 8 bytes after the ID."""
    return len(data) == 8 and fold_sum(data) == 0xFF


def stuff(data: Iterable[int]) -> List[int]:
    """The bytes on the wire: 0x7E and 0x7D sent as 0x7D, byte ^ 0x20."""
    out: List[int] = []
    for b in data:
        out += [STUFF, b ^ XOR] if b in (START, STUFF) else [b]
    return out


def unstuff(data: Iterable[int]) -> Tuple[List[int], bool]:
    """The bytes of an answer from the wire bytes, and whether the
    stuffing was well formed (no raw 0x7E, no 0x7D at the end)."""
    out: List[int] = []
    esc = False
    for b in data:
        if b == START:
            return out, False
        if esc:
            out.append(b ^ XOR)
            esc = False
        elif b == STUFF:
            esc = True
        else:
            out.append(b)
    return out, not esc


def wire_bits(byte: int) -> List[int]:
    """The ten wire levels of one inverted 8N1 byte: start high, the data
    bits LSB first inverted, stop low."""
    return [1] + [1 - ((byte >> k) & 1) for k in range(8)] + [0]


@dataclasses.dataclass
class WireByte:
    value: int
    start: int                          # cycle of the rising start edge
    framing_ok: bool                    # the stop bit was low at its middle
    edges: List[Tuple[int, int]]        # (cycle, level) of every edge in the byte


class SportWire(Model):
    """Decodes every inverted 8N1 byte on a pad, sampling each bit at its
    middle from the start edge; never drives. A byte starts on a rising
    edge from the idle low; the start bit must still be high at its middle
    (else it was a glitch); a high stop bit is recorded as a framing error.
    """

    def __init__(self, pin: PinSpec, bit_clocks: float) -> None:
        self.pad = pad_of(pin)
        self.bit_clocks = float(bit_clocks)
        self.prev = 1                   # armed once the line has been low
        self.bytes: List[WireByte] = []
        self.edges: List[Tuple[int, int]] = []
        self._start: Optional[int] = None
        self._samples: List[int] = []
        self._next = 0
        self._frame_edges: List[Tuple[int, int]] = []

    def _at(self, k: int) -> int:
        return self._start + int(round((k + 0.5) * self.bit_clocks))

    def observe(self, lines: Lines) -> None:
        v, cycle = lines.get(self.pad), lines.cycle
        if v != self.prev:
            self.edges.append((cycle, v))
            if self._start is not None:
                self._frame_edges.append((cycle, v))
        if self._start is None:
            if self.prev == 0 and v == 1:
                self._start, self._samples = cycle, []
                self._frame_edges = [(cycle, 1)]
                self._next = self._at(0)
        elif cycle >= self._next:
            self._samples.append(v)
            k = len(self._samples)
            if k == 1 and v != 1:
                self._start = None      # a glitch
            elif k == 10:
                value = sum((1 - b) << i for i, b in enumerate(self._samples[1:9]))
                self.bytes.append(WireByte(value, self._start, v == 0,
                                           list(self._frame_edges)))
                self._start = None
            else:
                self._next = self._at(k)
        self.prev = v

    def values(self, after: int = -1) -> List[int]:
        return [b.value for b in self.bytes if b.start > after]

    def edge_offsets(self, first: WireByte, byte: WireByte) -> List[float]:
        """Every edge of ``byte``, in clocks off the nominal bit grid that
        starts at ``first``'s start edge (bytes sent back to back)."""
        out = []
        for cycle, _ in byte.edges:
            pos = (cycle - first.start) / self.bit_clocks
            out.append((cycle - first.start) - round(pos) * self.bit_clocks)
        return out


class _Sender(Model):
    """Push-pull drive of inverted 8N1 bytes on a pad while sending,
    released (not driven) otherwise; bytes back to back at ``bit_clocks``."""

    def __init__(self, pin: PinSpec, bit_clocks: float) -> None:
        self.pad = pad_of(pin)
        self.bit_clocks = float(bit_clocks)
        self.level: Optional[int] = None        # None: released
        self.now = 0
        self._changes: deque = deque()          # (cycle, level or None)
        self.sent: List[Tuple[int, List[int]]] = []   # (start cycle, bytes)

    def queue(self, data: Sequence[int], start: float) -> float:
        """Send ``data`` from cycle ``start``; returns the end of the last
        stop bit, where the pad is released."""
        t = max(float(start), float(self.now + 1))
        self.sent.append((int(round(t)), list(data)))
        for byte in data:
            for k, bit in enumerate(wire_bits(byte)):
                self._changes.append((int(round(t + k * self.bit_clocks)), bit))
            t += 10 * self.bit_clocks
        self._changes.append((int(round(t)), None))
        return t

    @property
    def busy(self) -> bool:
        return bool(self._changes)

    def drive(self, drive: Drive, cycle: int) -> None:
        self.now = cycle
        while self._changes and self._changes[0][0] <= cycle:
            self.level = self._changes.popleft()[1]
        if self.level is not None:
            drive.set(self.pad, self.level)


class SportPoller(_Sender):
    """A receiver's poll side: ``poll(byte)`` sends 0x7E and an ID byte,
    then releases the line; ``wire`` decodes everything on the pad, and
    :meth:`answer` gives the bytes that started after the last poll."""

    def __init__(self, pin: PinSpec, bit_clocks: float) -> None:
        super().__init__(pin, bit_clocks)
        self.wire = SportWire(pin, bit_clocks)
        self.poll_end = 0.0

    def poll(self, id_byte: int, at: Optional[float] = None) -> float:
        self.poll_end = self.queue([START, id_byte], self.now + 1 if at is None else at)
        return self.poll_end

    def observe(self, lines: Lines) -> None:
        self.wire.observe(lines)

    def answer_bytes(self) -> List[WireByte]:
        return [b for b in self.wire.bytes if b.start > self.poll_end - self.bit_clocks]

    def answer(self) -> Tuple[List[int], bool]:
        """The unstuffed answer to the last poll and whether its stuffing
        was well formed."""
        return unstuff(b.value for b in self.answer_bytes())


class SportSensor(_Sender):
    """A sensor: answers a poll for its ID (0x7E, then the ID byte with
    its check bits) with the data packet, stuffed, ``delay_bits`` after
    the ID byte's stop bit, at its own ``bit_clocks`` (so a sensor whose
    clock is off answers off rate). ``corrupt`` adds 1 to the checksum;
    ``mute`` makes it hear polls and never answer; ``hear_clocks`` is the
    bit time it listens at, if not its own."""

    def __init__(self, pin: PinSpec, bit_clocks: float, ident: int,
                 data_id: int, value: int, *, delay_bits: float = 0.5,
                 corrupt: bool = False, mute: bool = False,
                 hear_clocks: Optional[float] = None) -> None:
        super().__init__(pin, bit_clocks)
        self.wire = SportWire(pin, hear_clocks or bit_clocks)
        self.ident, self.data_id, self.value = ident, data_id, value
        self.delay_bits, self.corrupt, self.mute = delay_bits, corrupt, mute
        self.polls = 0                  # polls for this sensor seen
        self.answers: List[List[int]] = []   # unstuffed packets sent
        self._seen = 0

    def packet(self) -> List[int]:
        pkt = packet(self.data_id, self.value)
        if self.corrupt:
            pkt[7] = (pkt[7] + 1) & 0xFF
        return pkt

    def observe(self, lines: Lines) -> None:
        self.wire.observe(lines)
        got = self.wire.bytes
        while self._seen < len(got):
            b = got[self._seen]
            self._seen += 1
            if (self._seen >= 2 and b.framing_ok and b.value == phys_id(self.ident)
                    and got[self._seen - 2].value == START and not self.busy):
                self.polls += 1
                if not self.mute:
                    pkt = self.packet()
                    self.answers.append(pkt)
                    self.queue(stuff(pkt), b.start + (10 + self.delay_bits) * self.bit_clocks)
