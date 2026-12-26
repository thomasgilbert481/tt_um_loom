"""FlySky i-BUS reference models: the servo frame, the sensor bus's polls
and answers, the checksum, a non-inverted UART 8N1 wire decoder, a servo
stream sender and a receiver's sensor poller on a single-wire pad.

Written from the protocol's sources, never from the firmware. i-BUS has no
published formal standard; every figure below is from open
implementations, fetched from each project's default branch on
2026-12-26 (UTC), and named by file and line:

* Betaflight ``src/main/rx/ibus.c``: line 57 ``IBUS_MAX_SLOTS 14`` (14
  two-byte channel slots), line 58 ``IBUS_BUFFSIZE 32``, line 61
  ``IBUS_FRAME_GAP 500`` (microseconds; lines 95-97 restart the frame
  when more than that passes between two bytes), line 63 ``IBUS_BAUDRATE
  115200``, lines 80-83 a frame's first byte is its length, 4 (a sensor
  packet) or 32 (a servo frame), lines 155-165 channel ``i`` is
  ``ibus[2 + 2i] + ((ibus[3 + 2i] & 0x0F) << 8)`` and the four high bits
  of three slots make one more channel (channels 15 to 18), line 228 the
  line is not inverted unless configured so.
* Betaflight ``src/main/telemetry/ibus_shared.c``: lines 70-72 the
  commands ``0x80`` discover, ``0x90`` sensor type, ``0xA0`` measurement;
  lines 494-503 the checksum is ``0xFFFF`` minus every byte before it
  (``checksum -= ibusPacket[i]`` for ``length - 2`` bytes); lines 505-512
  it goes out low byte first; lines 195-209 the discover answer is
  ``04, 0x80 | adr`` and the type answer ``06, 0x90 | adr, type, length``;
  lines 432-439 the measurement answer is ``4 + length, 0xA0 | adr``
  then the value; lines 441-449 the command is the high nibble of the
  second byte, the address the low nibble; lines 160-176 a value is 2 or
  4 bytes. ``ibus_shared.h`` lines 37-79 the sensor types (0x01
  temperature, 0x03 external voltage, ... 0x41 pressure, 0x80 .. 0x84
  four-byte GPS and altitude values).
* Betaflight ``src/main/telemetry/ibus.c`` lines 71-73: a poll is 4 bytes
  (``IBUS_MAX_RX_LEN 4``) and an answer at most 6 (Betaflight's own
  sensors are 2-byte ones); lines 116-119 every byte received is shifted
  into a 4-byte window that is tested as a poll.
* bmellink/IBusBM ``src/IBusBM.cpp`` lines 61-80: a captured servo frame,
  ``20 40 DB 05 DC 05 54 05 ...  DA F3``, the checksum "calculated by
  adding up all previous bytes, total must be FFFF"; lines 202-207 command
  0x40 sets the servos; lines 215-258 the sensor answers, after
  ``delayMicroseconds(100)``; ``IBusBM.h`` lines 67-74 length 0x20, 14
  channels, ``PROTOCOL_TIMEGAP 3`` with the comment "Packets are received
  very ~7ms".
* ArduPilot ``libraries/AP_RCProtocol/AP_RCProtocol_IBUS.cpp`` lines
  28-31: a servo frame is good only with ``frame[0] == 0x20`` and
  ``frame[1] == 0x40``; lines 34-43 the channels and the checksum (all 32
  bytes sum to 0xFFFF); line 69 a frame gap of 2000 us.
  ``libraries/AP_IBus_Telem/AP_IBus_Telem.cpp`` lines 401-410 address 0 is
  never answered and an address past the last sensor gets no answer;
  lines 429-500 worked packets: discover ``04 81 7A FF``, type poll
  ``04 91 6A FF`` answered ``06 91 03 02 63 FF``, value poll ``04 A1 5A
  FF`` answered ``06 A1 D4 30 54 FE`` (12500). ``AP_IBus_Telem.h`` line
  115 ``PROTOCOL_TIMEGAP = 3`` "Packets are received very ~7ms".

Confirmed in two or more sources: 115200 baud, 8N1, not inverted; the
32-byte servo frame ``20 40``, 14 little-endian slots, checksum; the
4-byte polls and the answers' layout and checksum; commands 0x80, 0x90,
0xA0 with the address in the low nibble.

**Unchecked**: the frame period (about 7 ms is a comment in two
libraries, not a measurement either names; this model's sender uses
whatever period a test gives); the inter-frame gap a receiver needs
(Betaflight 500 us, ArduPilot 2000 us: ``FRAME_GAP_US`` here is
Betaflight's); and the answer window: no source gives how soon a sensor
must answer. IBusBM waits 100 us after the poll before writing its
answer (``ANSWER_DELAY_US``); Betaflight answers from a 1 ms task. The
sensor bus's electrical side (one wire, idle high, receiver and sensor
each driving it in turn) is from the libraries' wiring comments, not from
a FlySky document.
"""

from __future__ import annotations

import dataclasses
from collections import deque
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from tools.protomodels.bench import Drive, Lines, Model, PinSpec, pad_of

BAUD = 115200
SERVO_LEN = 0x20                # length byte of a servo frame
SERVO_CMD = 0x40                # command byte: set servos
CHANNELS = 14
CMD_DISCOVER = 0x80
CMD_TYPE = 0x90
CMD_VALUE = 0xA0
POLL_LEN = 4
FRAME_GAP_US = 500              # Betaflight rx/ibus.c line 61
PERIOD_MS = 7                   # unchecked: library comments
ANSWER_DELAY_US = 100           # IBusBM.cpp: delayMicroseconds(100)

# Sensor types (Betaflight ibus_shared.h lines 37-79; a few of them).
TYPE_TEMPERATURE = 0x01
TYPE_EXTERNAL_VOLTAGE = 0x03
TYPE_PRES = 0x41
TYPE_ALT = 0x83


def checksum(data: Iterable[int]) -> int:
    """0xFFFF minus the sum of ``data``, 16 bits (ibus_shared.c 494-503)."""
    c = 0xFFFF
    for b in data:
        c = (c - (b & 0xFF)) & 0xFFFF
    return c


def with_checksum(data: Sequence[int]) -> List[int]:
    """``data`` followed by its checksum, low byte first."""
    c = checksum(data)
    return list(data) + [c & 0xFF, c >> 8]


def packet_ok(packet: Sequence[int]) -> bool:
    """The last two bytes are the checksum of the rest, low byte first."""
    if len(packet) < 3:
        return False
    c = checksum(packet[:-2])
    return packet[-2] == (c & 0xFF) and packet[-1] == (c >> 8)


def servo_frame(channels: Sequence[int], cmd: int = SERVO_CMD) -> List[int]:
    """A 32-byte servo frame: 0x20, ``cmd``, 14 slots little endian, checksum."""
    assert len(channels) == CHANNELS
    body = [SERVO_LEN, cmd]
    for v in channels:
        body += [v & 0xFF, (v >> 8) & 0xFF]
    return with_checksum(body)


def decode_servo(frame: Sequence[int]) -> Tuple[List[int], bool]:
    """The 14 raw 16-bit slots and whether the frame is good (32 bytes,
    0x20 0x40, checksum), as ArduPilot's ``ibus_decode`` decides."""
    slots = [frame[2 + 2 * k] | (frame[3 + 2 * k] << 8) for k in range(CHANNELS)]
    good = (len(frame) == 32 and frame[0] == SERVO_LEN and frame[1] == SERVO_CMD
            and packet_ok(frame))
    return slots, good


def channel12(slot: int) -> int:
    """A channel's value: the low 12 bits of its slot (rx/ibus.c line 160)."""
    return slot & 0x0FFF


def poll(cmd: int, addr: int) -> List[int]:
    """A 4-byte poll: 0x04, ``cmd | addr``, checksum."""
    return with_checksum([POLL_LEN, (cmd & 0xF0) | (addr & 0x0F)])


def answer(cmd: int, addr: int, stype: int = 0, length: int = 2,
           value: int = 0) -> List[int]:
    """The sensor's answer to a poll ``cmd | addr`` (ibus_shared.c 195-209,
    432-439)."""
    a = (cmd & 0xF0) | (addr & 0x0F)
    if cmd == CMD_DISCOVER:
        return with_checksum([4, a])
    if cmd == CMD_TYPE:
        return with_checksum([6, a, stype, length])
    if cmd == CMD_VALUE:
        return with_checksum([4 + length, a] + [(value >> (8 * k)) & 0xFF
                                                for k in range(length)])
    raise ValueError("unknown command 0x%02X" % cmd)


def wire_bits(byte: int) -> List[int]:
    """The ten line levels of one 8N1 byte, not inverted: start low, the
    data bits LSB first, stop high."""
    return [0] + [(byte >> k) & 1 for k in range(8)] + [1]


@dataclasses.dataclass
class WireByte:
    value: int
    start: int                          # cycle of the falling start edge
    framing_ok: bool                    # the stop bit was high at its middle
    edges: List[Tuple[int, int]]        # (cycle, level) of every edge in the byte


class UartWire(Model):
    """Decodes every 8N1 byte on a pad (idle high), sampling each bit at its
    middle from the start edge; never drives. A byte starts on a falling
    edge from high; the start bit must still be low at its middle (else it
    was a glitch); a low stop bit is recorded as a framing error."""

    def __init__(self, pin: PinSpec, bit_clocks: float) -> None:
        self.pad = pad_of(pin)
        self.bit_clocks = float(bit_clocks)
        self.prev = 0                   # armed once the line has been high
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
            if self.prev == 1 and v == 0:
                self._start, self._samples = cycle, []
                self._frame_edges = [(cycle, 0)]
                self._next = self._at(0)
        elif cycle >= self._next:
            self._samples.append(v)
            k = len(self._samples)
            if k == 1 and v != 0:
                self._start = None      # a glitch
            elif k == 10:
                value = sum(b << i for i, b in enumerate(self._samples[1:9]))
                self.bytes.append(WireByte(value, self._start, v == 1,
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


class UartSender(Model):
    """Push-pull drive of 8N1 bytes on a pad while sending; between sends
    the pad is released (``hold_idle`` False: the bench's pull-up holds a
    shared wire high) or driven high (``hold_idle`` True: a receiver's
    servo output, which always drives its line). Bytes back to back at
    ``bit_clocks``."""

    def __init__(self, pin: PinSpec, bit_clocks: float, hold_idle: bool = False) -> None:
        self.pad = pad_of(pin)
        self.bit_clocks = float(bit_clocks)
        self.hold_idle = hold_idle
        self.level: Optional[int] = 1 if hold_idle else None
        self.now = 0
        self._changes: deque = deque()          # (cycle, level or None)
        self.sent: List[Tuple[int, List[int]]] = []   # (start cycle, bytes)

    def queue(self, data: Sequence[int], start: float,
              bit_clocks: Optional[float] = None, low_stop: Iterable[int] = ()) -> float:
        """Send ``data`` from cycle ``start``; returns the end of the last
        stop bit, where the pad goes idle. The bytes whose indices are in
        ``low_stop`` go out with a low stop bit (a framing error)."""
        bc = self.bit_clocks if bit_clocks is None else float(bit_clocks)
        low = set(low_stop)
        t = max(float(start), float(self.now + 1))
        self.sent.append((int(round(t)), list(data)))
        for i, byte in enumerate(data):
            bits = wire_bits(byte)
            if i in low:
                bits[9] = 0
            for k, bit in enumerate(bits):
                self._changes.append((int(round(t + k * bc)), bit))
            t += 10 * bc
        self._changes.append((int(round(t)), 1 if self.hold_idle else None))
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


class ServoSource(UartSender):
    """A receiver's i-BUS servo output: ``send(channels)`` queues one frame
    (or ``send_bytes`` any bytes) at ``gap`` clocks after the last one
    ended; the line is driven high between frames."""

    def __init__(self, pin: PinSpec, bit_clocks: float) -> None:
        super().__init__(pin, bit_clocks, hold_idle=True)
        self.end = 0.0

    def send_bytes(self, data: Sequence[int], gap: float,
                   bit_clocks: Optional[float] = None, low_stop: Iterable[int] = ()) -> float:
        self.end = self.queue(data, max(self.end, self.now) + gap, bit_clocks, low_stop)
        return self.end

    def send(self, channels: Sequence[int], gap: float) -> float:
        return self.send_bytes(servo_frame(channels), gap)


class SensorPoller(UartSender):
    """A receiver's sensor port: ``poll(cmd, addr)`` sends a 4-byte poll and
    releases the wire; ``wire`` decodes everything on the pad and
    :meth:`answer_bytes` gives the bytes that started after the last poll
    ended."""

    def __init__(self, pin: PinSpec, bit_clocks: float) -> None:
        super().__init__(pin, bit_clocks, hold_idle=False)
        self.wire = UartWire(pin, bit_clocks)
        self.poll_end = 0.0

    def send_poll(self, data: Sequence[int], at: Optional[float] = None) -> float:
        self.poll_end = self.queue(data, self.now + 1 if at is None else at)
        return self.poll_end

    def poll(self, cmd: int, addr: int, at: Optional[float] = None) -> float:
        return self.send_poll(poll(cmd, addr), at)

    def observe(self, lines: Lines) -> None:
        self.wire.observe(lines)

    def answer_bytes(self) -> List[WireByte]:
        return [b for b in self.wire.bytes if b.start > self.poll_end - self.bit_clocks]

    def answer(self) -> List[int]:
        return [b.value for b in self.answer_bytes()]
