"""Spektrum SRXL2 reference models: the CRC, the packets (handshake,
control data with channel data, telemetry), a wire decoder and a bus
master (a receiver) and a bus device that sit on one half-duplex pad.

Written from Spektrum's published documents, never from the firmware.
Sources, read on 2026-12-23 (Eastern) from the SpektrumRC/SRXL2
repository on GitHub (default branch):

* ``Docs/SRXL2 Specification.pdf``, "Specification for Spektrum SRXL2",
  Rev K:
  - section 5 (Electrical Data): 3.3 V UART levels, 3.3 V the idle line;
    the bus is normally high impedance, held up by the devices' weak
    internal pull-ups.
  - 6.1 (UART Configuration): 115200 baud (default) or 400000, 8N1.
  - 6.2 (Communication Rules): a) the bus is not driven while idle; b)
    the master sends one Control Data packet per RF frame, "typically
    every 5.5ms or 11ms"; f) a non-master talks only after 2 characters of
    idle and only if the master did not ask anyone for a reply; i) after a
    missing master packet the bus stays idle 50 ms; k) at most 80 bytes a
    packet including the 3-byte header and the 2-byte CRC; l) a device
    does not answer a message that is irrelevant to it.
  - 7.1 (Overview): ``<0xA6><Packet_Type><Length><Data_bytes><CRC_Hi>
    <CRC_Lo>``, Length the whole packet (5 .. 80); the CRC is "a 16-bit
    XMODEM CRC in big endian byte order" over all preceding bytes;
    multi-byte payload fields are little endian (7.1.2 note).
  - 7.1.1 (Device IDs, Table 1): upper nibble the device type, lower the
    unit ID; receiver 0x21 .. 0x2F, flight controller 0x30 .. 0x3F; 0x00
    no device, 0xFF broadcast; a unit ID of 0 tells the device to send a
    handshake at start-up without being polled.
  - 7.1.2 (Table 2): Handshake 0x21 (14 bytes), Bind Info 0x41 (21),
    Parameter Configuration 0x50, Signal Quality 0x55 (10), Telemetry
    Sensor Data 0x80 (22), Control Data 0xCD (5 to 80).
  - 7.2 (Handshake Packet): ``<0xA6><0x21><Length><SrcID><DestID>
    <Priority><BaudRate><Info><UID><CRC>``, Length 14; DestID 0 for an
    unprompted announcement, 0xFF for the master's baud-rate broadcast;
    Priority 1 .. 100 (typical 10); BaudRate 0 = 115200 only, 1 = 400000
    supported; Info bits 0 .. 2; UID 32 bits.
  - 7.2.1 (Handshake Protocol): steps 1 to 6; step 5: "When a Handshake
    packet is received where the DestID matches its Device ID, a
    Handshake packet reply should be sent".
  - 7.6 (Telemetry Sensor Data Packet): ``<0xA6><0x80><Length><DestID>
    <16-byte telemetry packet><CRC>``, Length 22; DestID the receiver that
    should send the telemetry over RF, 0xFF if the device has not had a
    handshake.
  - 7.7 (Control Data Packet): ``<0xA6><0xCD><Length><Command><ReplyID>
    <Payload><CRC>``; commands 0x00 channel data, 0x01 failsafe, 0x02 VTX;
    ReplyID the device the master wants a reply from, 0 for none.
  - 7.7.1 (Channel Data Payload): ``int8 rssi; uint16 frameLosses; uint32
    channelMask; uint16 channelData[N]``, N the set bits of the mask, bit
    0 channel 1; values 0 .. 0xFFFC, 0x8000 the centre, low 2 bits 0;
    channels not sent hold their last value. The packet example there is
    ``EXAMPLE_CHANNELS`` below (the specification leaves its CRC out).
  - 8.1 (CRC Computation): polynomial 0x1021, initial value 0.
* ``Source/spm_srxl.c``: lines 137-147 the CRC loop (``crc ^= byte << 8``,
  then 8 shifts with ``^ 0x1021``, initial 0, over ``packet[2] - 2``
  bytes); lines 665-669 the CRC written high byte first; line 548 the
  channel-data length ``7 + 7 + 2N``; lines 574-584 a handshake reply
  carries ``destDevID = replyID``, set at line 952 to the source ID of the
  handshake being answered; lines 585-603 a telemetry packet's DestID is
  the telemetry receiver, or 0xFF before any handshake.
* ``Source/spm_srxl.h`` lines 228-243 the packed handshake struct; lines
  330-336 the channel data struct.

The CRC was checked against the RevEng CRC catalogue (reveng.sourceforge.io,
crc-catalogue/16.htm): CRC-16/XMODEM, ``width=16 poly=0x1021 init=0x0000
refin=false refout=false xorout=0x0000 check=0x31c3 residue=0x0000``;
:func:`crc16` gives 0x31C3 for "123456789" (``tools/tests/test_fw_srxl2.py``
checks it).

**Unchecked**: the specification gives no time within which an addressed
device must start its answer, and no minimum turnaround after the
master's last stop bit (the reference code answers as soon as it has
parsed the packet). ``ANSWER_BITS`` below is the bus master model's
window, a choice of this model; the device program's delay is its own.
The specification says nothing of open drain or push-pull drive.

Line coding: UART 8N1, LSB first, not inverted: the line idles high, a
start bit is low, a stop bit high. Bit periods are in core clocks and may
be fractional (394.57 clocks at 45.45 MHz and 115200 baud).
"""

from __future__ import annotations

import dataclasses
from collections import deque
from typing import Iterable, List, Optional, Sequence, Tuple

from .bench import Drive, Lines, Model, PinSpec, pad_of

BAUD = 115200                   # 6.1, the default
BAUD_FAST = 400000              # 6.1, optional
SYNC = 0xA6                     # 7.1
HANDSHAKE = 0x21                # 7.1.2 Table 2
TELEMETRY = 0x80
CONTROL = 0xCD
CMD_CHANNELS, CMD_FAILSAFE, CMD_VTX = 0x00, 0x01, 0x02      # 7.7 Table 7
MAX_LEN = 80                    # 6.2 k
RECEIVER, FLIGHT_CONTROLLER = 0x21, 0x30    # 7.1.1 Table 1 default IDs
BROADCAST = 0xFF
CENTRE = 0x8000                 # 7.7.1
ANSWER_BITS = 20                # the master model's answer window (unchecked)

#: 7.7.1's example: channel data, reply wanted from the FC (0x30), RSSI
#: 88 %, 11 frames lost, channels 1, 2, 3, 5, 6, 10 and 11 (CRC not given).
EXAMPLE_CHANNELS = [0xA6, 0xCD, 0x1C, 0x00, 0x30, 0x58, 0x0B, 0x00, 0x37,
                    0x06, 0x00, 0x00, 0xA0, 0x2A, 0x00, 0x80, 0x04, 0x80,
                    0xFC, 0x7F, 0x54, 0xD5, 0xA0, 0x2A, 0xA0, 0x2A]


def crc16(data: Iterable[int], crc: int = 0) -> int:
    """CRC-16/XMODEM (spm_srxl.c 137-147): MSB first, polynomial 0x1021."""
    for b in data:
        crc ^= (b & 0xFF) << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else (crc << 1)
            crc &= 0xFFFF
    return crc


def packet(ptype: int, payload: Sequence[int]) -> List[int]:
    """A whole packet: 0xA6, the type, the length, the payload, the CRC
    high byte first (7.1)."""
    body = [SYNC, ptype & 0xFF, len(payload) + 5] + [b & 0xFF for b in payload]
    if body[2] > MAX_LEN:
        raise ValueError("packet of %d bytes, over 80" % body[2])
    c = crc16(body)
    return body + [c >> 8, c & 0xFF]


def check(data: Sequence[int]) -> bool:
    """Whether ``data`` is one whole packet: 0xA6, its length byte equal
    to its size (5 .. 80), a good CRC."""
    return (len(data) >= 5 and data[0] == SYNC and data[2] == len(data)
            and 5 <= len(data) <= MAX_LEN and crc16(data) == 0)


def le(value: int, n: int) -> List[int]:
    return [(value >> (8 * k)) & 0xFF for k in range(n)]


def handshake(src: int, dest: int, priority: int = 10, baud: int = 0,
              info: int = 0, uid: int = 0) -> List[int]:
    """7.2: SrcID, DestID, Priority, BaudRate, Info, UID (little endian)."""
    return packet(HANDSHAKE, [src, dest, priority, baud, info] + le(uid, 4))


def channels_packet(reply: int, channels: dict, rssi: int = 100,
                    losses: int = 0, command: int = CMD_CHANNELS) -> List[int]:
    """7.7 and 7.7.1: ``channels`` maps a channel number (1 .. 32) to its
    16-bit value; the mask and the values go out little endian, in channel
    order."""
    mask = 0
    for ch in channels:
        mask |= 1 << (ch - 1)
    payload = [command, reply, rssi & 0xFF] + le(losses, 2) + le(mask, 4)
    for ch in sorted(channels):
        payload += le(channels[ch], 2)
    return packet(CONTROL, payload)


def telemetry(dest: int, data: Sequence[int]) -> List[int]:
    """7.6: DestID and the 16-byte telemetry packet."""
    if len(data) != 16:
        raise ValueError("telemetry payload must be 16 bytes")
    return packet(TELEMETRY, [dest] + list(data))


@dataclasses.dataclass
class Parsed:
    ptype: int
    length: int
    payload: List[int]


def parse(data: Sequence[int]) -> Optional[Parsed]:
    """The packet's type and payload if it passes :func:`check`."""
    if not check(data):
        return None
    return Parsed(data[1], data[2], list(data[3:-2]))


def parse_channels(payload: Sequence[int]) -> Tuple[int, int, int, dict]:
    """A control-data channel payload (after Command and ReplyID): rssi
    (signed), frame losses, the mask and {channel: value}."""
    rssi = payload[0] - 256 if payload[0] & 0x80 else payload[0]
    losses = payload[1] | payload[2] << 8
    mask = sum(payload[3 + k] << (8 * k) for k in range(4))
    out, pos = {}, 7
    for ch in range(32):
        if mask >> ch & 1:
            out[ch + 1] = payload[pos] | payload[pos + 1] << 8
            pos += 2
    return rssi, losses, mask, out


def wire_bits(byte: int) -> List[int]:
    """The ten levels of one 8N1 byte: start low, data LSB first, stop high."""
    return [0] + [(byte >> k) & 1 for k in range(8)] + [1]


@dataclasses.dataclass
class WireByte:
    value: int
    start: int                          # cycle of the falling start edge
    framing_ok: bool                    # the stop bit was high at its middle
    edges: List[Tuple[int, int]]        # (cycle, level) of every edge in the byte


class SrxlWire(Model):
    """Decodes every 8N1 byte on a pad (idle high), sampling each bit at
    its middle from the start edge; never drives. The start bit must still
    be low at its middle (else a glitch); a low stop bit is recorded as a
    framing error."""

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

    def after(self, cycle: float) -> List[WireByte]:
        return [b for b in self.bytes if b.start > cycle]

    def edge_offsets(self, first: WireByte, byte: WireByte) -> List[float]:
        """Every edge of ``byte``, in clocks off the nominal bit grid that
        starts at ``first``'s start edge (bytes sent back to back)."""
        out = []
        for cycle, _ in byte.edges:
            pos = (cycle - first.start) / self.bit_clocks
            out.append((cycle - first.start) - round(pos) * self.bit_clocks)
        return out


class _Sender(Model):
    """Push-pull drive of 8N1 bytes on a pad while sending, released (not
    driven: the bench's pull-up holds the idle high) otherwise; bytes back
    to back at ``bit_clocks``."""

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


class SrxlMaster(_Sender):
    """A bus master (a receiver, 0x21 by default): :meth:`send` puts a
    whole packet on the wire and releases it after the last stop bit;
    ``wire`` decodes everything on the pad, and :meth:`answer` gives the
    bytes that started after the last packet sent, as a packet."""

    def __init__(self, pin: PinSpec, bit_clocks: float, ident: int = RECEIVER) -> None:
        super().__init__(pin, bit_clocks)
        self.ident = ident
        self.wire = SrxlWire(pin, bit_clocks)
        self.sent_end = 0.0

    def send(self, data: Sequence[int], at: Optional[float] = None) -> float:
        self.sent_end = self.queue(data, self.now + 1 if at is None else at)
        return self.sent_end

    def observe(self, lines: Lines) -> None:
        self.wire.observe(lines)

    def answer_bytes(self) -> List[WireByte]:
        return self.wire.after(self.sent_end - self.bit_clocks)

    def answer(self) -> List[int]:
        return [b.value for b in self.answer_bytes()]


class SrxlDevice(_Sender):
    """A bus device (a flight controller, 0x31 by default) following
    7.2.1 steps 4 to 6 and 7.6: it answers a handshake whose DestID is its
    ID with its own (DestID the sender), takes the master's ID from it or
    from a broadcast, and answers channel or failsafe data whose ReplyID
    is its ID with telemetry (DestID the master, 0xFF before a handshake),
    ``delay_bits`` after the master's last stop bit. ``corrupt`` breaks its
    answers' CRC, ``mute`` makes it never answer. A gap of more than 20 bit
    times inside a packet drops it."""

    def __init__(self, pin: PinSpec, bit_clocks: float, ident: int = 0x31,
                 telem: Sequence[int] = tuple(range(16)), *,
                 delay_bits: float = 1.5, corrupt: bool = False,
                 mute: bool = False) -> None:
        super().__init__(pin, bit_clocks)
        self.wire = SrxlWire(pin, bit_clocks)
        self.ident, self.telem = ident, list(telem)
        self.delay_bits, self.corrupt, self.mute = delay_bits, corrupt, mute
        self.master: Optional[int] = None
        self.channels: dict = {}
        self.heard: List[List[int]] = []        # good packets heard
        self.answers: List[List[int]] = []
        self._rx: List[int] = []
        self._last = 0
        self._seen = 0
        self._own = (0.0, 0.0)                  # its own answer, on the wire

    def _answer(self, pkt: List[int], end: float) -> None:
        if self.corrupt:
            pkt = pkt[:-1] + [pkt[-1] ^ 0xFF]
        self.answers.append(pkt)
        if not self.mute:
            start = end + self.delay_bits * self.bit_clocks
            self._own = (start - 1, self.queue(pkt, start))

    def _packet(self, data: List[int], end: float) -> None:
        p = parse(data)
        if p is None:
            return
        self.heard.append(list(data))
        if p.ptype == HANDSHAKE and len(p.payload) == 9:
            src, dest = p.payload[0], p.payload[1]
            if dest == BROADCAST:
                self.master = src
            elif dest == self.ident:
                self.master = src
                self._answer(handshake(self.ident, src), end)
        elif p.ptype == CONTROL and p.payload[0] in (CMD_CHANNELS, CMD_FAILSAFE):
            _, _, _, ch = parse_channels(p.payload[2:])
            self.channels.update(ch)
            if p.payload[1] == self.ident:
                dest = BROADCAST if self.master is None else self.master
                self._answer(telemetry(dest, self.telem), end)

    def observe(self, lines: Lines) -> None:
        self.wire.observe(lines)
        got = self.wire.bytes
        while self._seen < len(got):
            b = got[self._seen]
            self._seen += 1
            if self._own[0] <= b.start < self._own[1]:
                continue                        # its own answer
            if self._rx and b.start - self._last > 30 * self.bit_clocks:
                self._rx = []                   # a gap of more than 20 bits
            self._last = b.start
            if not b.framing_ok or (not self._rx and b.value != SYNC):
                self._rx = []
                continue
            self._rx.append(b.value)
            if len(self._rx) >= 3 and (self._rx[2] < 5 or self._rx[2] > MAX_LEN):
                self._rx = []
            elif len(self._rx) >= 3 and len(self._rx) == self._rx[2]:
                data, self._rx = self._rx, []
                self._packet(data, b.start + 10 * self.bit_clocks)
