"""ROBOTIS DYNAMIXEL Protocol 2.0 reference models: the CRC, byte
stuffing, instruction and status packets, a small control table with the
servo's answer to PING, READ and WRITE, an 8N1 wire decoder, a controller
(the bus master) and a servo that sit on one half-duplex pad. Written from
ROBOTIS's published documents, never from the firmware.

Sources, read on 2026-12-23 (Eastern), copies kept with the work:
* ROBOTIS e-Manual, "DYNAMIXEL Protocol 2.0"
  (emanual.robotis.com/docs/en/dxl/protocol2/):
  - "DYNAMIXEL Protocol": half-duplex 8-bit asynchronous serial, 1 stop
    bit, no parity; one bus for both directions, the controller switches
    direction after its last stop bit has left.
  - "Byte to Byte Time": at most 1.5 ms between the bytes of an
    instruction packet; after a longer gap the servo waits for the next
    header (0xFF 0xFF 0xFD).
  - "Instruction Packet": ``FF FF FD 00 ID LEN_L LEN_H INST P1..PN CRC_L
    CRC_H``; ID 0 .. 252, broadcast 254 (0xFE); "Length = the number of
    Parameters + 3" (INST, parameters, CRC); the instruction table (PING
    0x01, READ 0x02, WRITE 0x03, ..., status 0x55); the CRC is over "the
    Header (FF FF FD 00) to the Parameters", sent low byte first.
  - "Status Packet": ``FF FF FD 00 ID LEN_L LEN_H 0x55 ERR P1..PN CRC_L
    CRC_H``; ERR bit 7 the alert, bits 6:0 the error number: 0x01 result
    fail, 0x02 instruction error, 0x03 CRC error, 0x04 data range, 0x05
    data length, 0x06 data limit, 0x07 access error.
  - The broadcast ID returns status packets only for Ping, Sync Read and
    Bulk Read.
  - "Packet Process": transmission builds the packet, applies byte
    stuffing ("When the byte pattern 0xFF 0xFF 0xFD appears in a packet,
    byte stuffing adds 0xFD to the end of the pattern"), updates the
    length to include the stuffed bytes, then computes the CRC over the
    stuffed packet. Reception finds the header ignoring ``FF FF FD FD``,
    takes Length bytes, checks the CRC over the packet as received
    (stuffing included), then removes the stuffing and executes.
  - Ping (0x01): always answered, whatever the Status Return Level, and
    by every servo for the broadcast ID; status parameters model number
    low, high, firmware version. Example 1 (ID 1, XM430-W210, model 1030,
    firmware 38): ``PING_EXAMPLE`` and ``PING_STATUS_EXAMPLE`` below.
  - Read (0x02): parameters address low, high, length low, high; not
    executed for the broadcast ID; an address outside the table gets an
    access error and no parameters. Example: ``READ_EXAMPLE``.
  - Write (0x03): parameters address low, high, then the bytes. Example:
    ``WRITE_EXAMPLE`` and the 4-byte status ``WRITE_STATUS_EXAMPLE``.
* ROBOTIS e-Manual, "CRC Calculation" (emanual.robotis.com/docs/en/dxl/crc/):
  polynomial x^16 + x^15 + x^2 + 1 (0x8005), ``update_crc(0, ...)``: a
  256-entry table, ``i = ((crc >> 8) ^ byte) & 0xFF; crc = (crc << 8) ^
  table[i]``, so most significant bit first, not reflected, initial 0, no
  final XOR.
* RevEng CRC catalogue, 16-bit page (reveng.sourceforge.io/crc-catalogue/
  16.htm): CRC-16/UMTS, width 16, poly 0x8005, init 0, refin false, refout
  false, xorout 0, check 0xFEE8, residue 0; alias CRC-16/BUYPASS,
  CRC-16/VERIFONE. ``crc16(b"123456789") == 0xFEE8`` is tested.
* ROBOTIS e-Manual, "XM430-W210" control table
  (emanual.robotis.com/docs/en/dxl/x/xm430-w210/): Model Number (0, 2
  bytes, R, 1030), Model Information (2, 4, R), Firmware Version (6, R),
  ID (7, RW, 1, 0 .. 252), Baud Rate (8, RW, 1 = 57600; 3 = 1 Mbit/s),
  Return Delay Time (9, RW, 250, 0 .. 254, unit 2 us: "it will return the
  Status Packet after the time of the set Return Delay Time(9)" from the
  receipt of the instruction packet), Drive Mode (10, 0), Operating Mode
  (11, 3), Secondary ID (12, 255), Protocol Type (13, 2), Torque Enable
  (64, 0), LED (65, 0), Status Return Level (68, 2: 0 PING only, 1 PING
  and READ, 2 all; never READ or WRITE for the broadcast ID), Registered
  Instruction (69, R, 0), Hardware Error Status (70, R, 0), Goal Position
  (116, 4 bytes, RW). The EEPROM area (below 64) can be written only while
  Torque Enable is 0. The margin note: under 3 % baud error does not
  affect communication.

Not in the documents read (unchecked, and chosen here): how several servos
avoid colliding when all answer a broadcast PING (this servo answers it
after its Return Delay Time, as a direct PING); whether a packet with a
bad CRC is answered (this servo answers its own ID with error 0x03 and no
parameters, without executing it, since the error table defines that
error for status packets); which Return Delay Time a WRITE to address 9
answers after (the new one here); READ of length 0 (an access error here);
whether stuffing could span the header fields (it cannot in a packet whose
ID is at most 0xFE and whose length is under 0xFF00, so the models stuff
INST through the last parameter, as the brief reads the page).
"""

from __future__ import annotations

import dataclasses
from collections import deque
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from .bench import Drive, Lines, Model, PinSpec, pad_of

HEADER = [0xFF, 0xFF, 0xFD, 0x00]
BROADCAST = 0xFE
MAX_ID = 252
PING, READ, WRITE, STATUS = 0x01, 0x02, 0x03, 0x55
ERR_RESULT, ERR_INST, ERR_CRC = 0x01, 0x02, 0x03
ERR_RANGE, ERR_LENGTH, ERR_LIMIT, ERR_ACCESS = 0x04, 0x05, 0x06, 0x07
BAUD = 57600                    # Baud Rate (8) = 1, the default
RDT_UNIT_US = 2.0               # Return Delay Time (9) unit
RDT_DEFAULT = 250               # 500 us
BYTE_GAP_US = 1500.0            # "Byte to Byte Time"

# The e-Manual's Protocol 2.0 examples, byte for byte.
PING_EXAMPLE = [0xFF, 0xFF, 0xFD, 0x00, 0x01, 0x03, 0x00, 0x01, 0x19, 0x4E]
PING_STATUS_EXAMPLE = [0xFF, 0xFF, 0xFD, 0x00, 0x01, 0x07, 0x00, 0x55, 0x00,
                       0x06, 0x04, 0x26, 0x65, 0x5D]
PING_BCAST_EXAMPLE = [0xFF, 0xFF, 0xFD, 0x00, 0xFE, 0x03, 0x00, 0x01, 0x31, 0x42]
READ_EXAMPLE = [0xFF, 0xFF, 0xFD, 0x00, 0x01, 0x07, 0x00, 0x02, 0x84, 0x00,
                0x04, 0x00, 0x1D, 0x15]
READ_STATUS_EXAMPLE = [0xFF, 0xFF, 0xFD, 0x00, 0x01, 0x08, 0x00, 0x55, 0x00,
                       0xA6, 0x00, 0x00, 0x00, 0x8C, 0xC0]
WRITE_EXAMPLE = [0xFF, 0xFF, 0xFD, 0x00, 0x01, 0x09, 0x00, 0x03, 0x74, 0x00,
                 0x00, 0x02, 0x00, 0x00, 0xCA, 0x89]
WRITE_STATUS_EXAMPLE = [0xFF, 0xFF, 0xFD, 0x00, 0x01, 0x04, 0x00, 0x55, 0x00,
                        0xA1, 0x0C]


def crc16(data: Iterable[int], crc: int = 0) -> int:
    """CRC-16/UMTS: poly 0x8005, MSB first, initial 0, no final XOR (the
    e-Manual's update_crc, bit by bit)."""
    for byte in data:
        crc ^= (byte & 0xFF) << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x8005) if crc & 0x8000 else (crc << 1)
            crc &= 0xFFFF
    return crc


def stuff(body: Sequence[int]) -> List[int]:
    """Byte stuffing: an 0xFD after every FF FF FD (Packet Process). The
    stuffed 0xFD ends the pattern: the next FF FF FD is counted afresh."""
    out: List[int] = []
    run: List[int] = []                 # the bytes since the last stuff, last three
    for b in body:
        b &= 0xFF
        out.append(b)
        run = (run + [b])[-3:]
        if run == [0xFF, 0xFF, 0xFD]:
            out.append(0xFD)
            run = []
    return out


def unstuff(body: Sequence[int]) -> List[int]:
    """Remove the stuffing: the 0xFD that follows FF FF FD is dropped."""
    out: List[int] = []
    run: List[int] = []
    for b in body:
        if run == [0xFF, 0xFF, 0xFD] and b == 0xFD:
            run = []
            continue
        out.append(b)
        run = (run + [b])[-3:]
    return out


def packet(ident: int, inst: int, params: Sequence[int] = ()) -> List[int]:
    """A whole packet: header, ID, length (stuffed bytes included), INST
    and parameters stuffed, the CRC over all of it, low byte first."""
    body = stuff([inst] + [p & 0xFF for p in params])
    n = len(body) + 2
    pkt = HEADER + [ident & 0xFF, n & 0xFF, n >> 8] + body
    c = crc16(pkt)
    return pkt + [c & 0xFF, c >> 8]


def instruction(ident: int, inst: int, params: Sequence[int] = ()) -> List[int]:
    return packet(ident, inst, params)


def status(ident: int, err: int = 0, params: Sequence[int] = ()) -> List[int]:
    """A status packet: INST 0x55, then ERR, then the parameters."""
    return packet(ident, STATUS, [err] + list(params))


def le(value: int, n: int) -> List[int]:
    return [(value >> (8 * k)) & 0xFF for k in range(n)]


def ping(ident: int) -> List[int]:
    return instruction(ident, PING)


def read(ident: int, addr: int, length: int) -> List[int]:
    return instruction(ident, READ, le(addr, 2) + le(length, 2))


def write(ident: int, addr: int, data: Sequence[int]) -> List[int]:
    return instruction(ident, WRITE, le(addr, 2) + list(data))


@dataclasses.dataclass
class Parsed:
    ident: int
    inst: int
    params: List[int]               # unstuffed; for a status, ERR first
    crc_ok: bool


def parse(data: Sequence[int]) -> Optional[Parsed]:
    """One whole packet, as received (Packet Process): the header, the
    length, the CRC over the stuffed bytes, then the stuffing removed."""
    data = list(data)
    if len(data) < 10 or data[:4] != HEADER:
        return None
    n = data[5] | data[6] << 8
    if n < 3 or len(data) != 7 + n:
        return None
    crc = data[-2] | data[-1] << 8
    body = unstuff(data[7:-2])
    return Parsed(data[4], body[0], body[1:], crc16(data[:-2]) == crc)


# ------------------------------------------------------------ control table
#: (address, initial value, read-only) of the items this model keeps: the
#: XM430-W210 table's 0 .. 13, 64, 65, 68 .. 70 and 116 .. 119. Every other
#: address is outside the table (an access error).
ITEMS: List[Tuple[int, int, bool]] = (
    [(0, 1030 & 0xFF, True), (1, 1030 >> 8, True)]
    + [(a, 0, True) for a in range(2, 6)]
    + [(6, 38, True), (7, 1, False), (8, 1, False), (9, RDT_DEFAULT, False),
       (10, 0, False), (11, 3, False), (12, 255, False), (13, 2, False),
       (64, 0, False), (65, 0, False), (68, 2, False), (69, 0, True),
       (70, 0, True)]
    + [(a, 0, False) for a in range(116, 120)])
ADDR_ID, ADDR_RDT, ADDR_TORQUE, ADDR_LED, ADDR_SRL = 7, 9, 64, 65, 68
ADDR_GOAL = 116
EEPROM_END = 64


class ControlTable:
    """The servo's table: values and the read-only flags of ``ITEMS``."""

    def __init__(self, **overrides: int) -> None:
        self.value: Dict[int, int] = {a: v for a, v, _ in ITEMS}
        self.ro = {a for a, _, r in ITEMS if r}
        for name, v in overrides.items():
            self.value[{"ident": ADDR_ID, "rdt": ADDR_RDT, "srl": ADDR_SRL,
                        "led": ADDR_LED, "torque": ADDR_TORQUE}[name]] = v

    @property
    def ident(self) -> int:
        return self.value[ADDR_ID]

    @property
    def rdt(self) -> int:
        return self.value[ADDR_RDT]

    def defined(self, addr: int, n: int) -> bool:
        return n > 0 and all(a in self.value for a in range(addr, addr + n))

    def read(self, addr: int, n: int) -> Tuple[int, List[int]]:
        if not self.defined(addr, n):
            return ERR_ACCESS, []
        return 0, [self.value[a] for a in range(addr, addr + n)]

    def write(self, addr: int, data: Sequence[int]) -> int:
        n = len(data)
        if not self.defined(addr, n) or any(a in self.ro for a in range(addr, addr + n)):
            return ERR_ACCESS
        if addr < EEPROM_END and self.value[ADDR_TORQUE] & 1:
            return ERR_ACCESS           # the EEPROM area while torque is on
        for k, v in enumerate(data):
            self.value[addr + k] = v & 0xFF
        return 0

    def goal(self) -> int:
        return sum(self.value[ADDR_GOAL + k] << (8 * k) for k in range(4))


# Report bits of the servo program (firmware/dxl_servo.loom's header).
REP_BCAST, REP_CRC, REP_SENT, REP_OTHER = 0x0800, 0x1000, 0x2000, 0x8000


def respond(table: ControlTable, data: Sequence[int]) -> Tuple[Optional[List[int]], int]:
    """What a servo with ``table`` does with one received packet: the
    status packet it sends (None for none) and the report word the servo
    program gives its host. ``table`` is changed by a WRITE."""
    p = parse(data)
    if p is None:
        return None, 0
    me, bcast = table.ident, p.ident == BROADCAST
    if p.ident != me and not bcast:
        return None, REP_OTHER | p.inst
    rep = p.inst | (REP_BCAST if bcast else 0)
    if not p.crc_ok:
        if bcast:
            return None, rep | REP_CRC
        return status(me, ERR_CRC), rep | REP_CRC | REP_SENT | ERR_CRC << 8
    srl = table.value[ADDR_SRL]
    err, params, answer = 0, [], False
    if p.inst == PING and not p.params:
        params = table.read(0, 2)[1] + table.read(6, 1)[1]
        answer = True                   # always, broadcast too
    elif p.inst == READ and len(p.params) == 4:
        if bcast:
            return None, rep
        addr, n = p.params[0] | p.params[1] << 8, p.params[2] | p.params[3] << 8
        err, params = table.read(addr, n)
        answer = srl >= 1
    elif p.inst == WRITE and len(p.params) >= 3:
        addr = p.params[0] | p.params[1] << 8
        err = table.write(addr, p.params[2:])
        answer = srl >= 2 and not bcast
    else:
        err = ERR_INST                  # unknown, or a length it does not allow
        answer = srl >= 2 and not bcast
    rep |= err << 8
    if not answer:
        return None, rep
    return status(table.ident, err, params), rep | REP_SENT


# --------------------------------------------------------------- the wire
def wire_bits(byte: int) -> List[int]:
    """The ten levels of one 8N1 byte: start low, data LSB first, stop high."""
    return [0] + [(byte >> k) & 1 for k in range(8)] + [1]


@dataclasses.dataclass
class WireByte:
    value: int
    start: int                          # cycle of the falling start edge
    framing_ok: bool                    # the stop bit was high at its middle
    edges: List[Tuple[int, int]]        # (cycle, level) of every edge in the byte


class DxlWire(Model):
    """Decodes every 8N1 byte on a pad (idle high), sampling each bit at
    its middle from the start edge; never drives."""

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
    """Push-pull drive of 8N1 bytes on a pad while sending, released (the
    bench's pull-up holds the idle high) otherwise; bytes back to back at
    ``bit_clocks``, or with ``gap`` extra clocks before chosen bytes."""

    def __init__(self, pin: PinSpec, bit_clocks: float) -> None:
        self.pad = pad_of(pin)
        self.bit_clocks = float(bit_clocks)
        self.level: Optional[int] = None        # None: released
        self.now = 0
        self._changes: deque = deque()          # (cycle, level or None)
        self.sent: List[Tuple[int, List[int]]] = []   # (start cycle, bytes)

    def queue(self, data: Sequence[int], start: float,
              gaps: Optional[Dict[int, float]] = None) -> float:
        """Send ``data`` from cycle ``start`` (``gaps[k]`` idle clocks
        before byte k); returns the end of the last stop bit, where the
        pad is released."""
        t = max(float(start), float(self.now + 1))
        self.sent.append((int(round(t)), list(data)))
        for k, byte in enumerate(data):
            t += (gaps or {}).get(k, 0.0)
            for j, bit in enumerate(wire_bits(byte)):
                self._changes.append((int(round(t + j * self.bit_clocks)), bit))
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


class DxlController(_Sender):
    """The main controller: sends whole instruction packets and lets go of
    the wire after the last stop bit; ``wire`` decodes everything on the
    pad, :meth:`answer` the bytes that started after the packet sent."""

    def __init__(self, pin: PinSpec, bit_clocks: float) -> None:
        super().__init__(pin, bit_clocks)
        self.wire = DxlWire(pin, bit_clocks)
        self.sent_end = 0.0

    def send(self, data: Sequence[int], at: Optional[float] = None,
             gaps: Optional[Dict[int, float]] = None) -> float:
        self.sent_end = self.queue(data, self.now + 1 if at is None else at, gaps)
        return self.sent_end

    def observe(self, lines: Lines) -> None:
        self.wire.observe(lines)

    def answer_bytes(self) -> List[WireByte]:
        return self.wire.after(self.sent_end - self.bit_clocks)

    def answer(self) -> List[int]:
        return [b.value for b in self.answer_bytes()]


class DxlServo(_Sender):
    """A servo on the wire: finds packets by their header (ignoring the
    stuffed ``FF FF FD FD``), drops a packet after a gap over 1.5 ms
    (``gap_clocks``), answers through :func:`respond` with its first start
    edge ``rdt * 2 us`` (``us_clocks`` clocks a microsecond) after the end
    of the instruction's last stop bit. ``corrupt`` flips the last CRC
    byte of its answers; ``mute`` keeps it silent."""

    def __init__(self, pin: PinSpec, bit_clocks: float, us_clocks: float,
                 table: Optional[ControlTable] = None, corrupt: bool = False,
                 mute: bool = False) -> None:
        super().__init__(pin, bit_clocks)
        self.wire = DxlWire(pin, bit_clocks)
        self.us = float(us_clocks)
        self.table = table or ControlTable()
        self.gap = BYTE_GAP_US * self.us
        self.corrupt, self.mute = corrupt, mute
        self.heard: List[List[int]] = []
        self.answers: List[List[int]] = []
        self.reports: List[int] = []
        self._rx: List[int] = []
        self._last = 0.0
        self._seen = 0
        self._own = (0.0, 0.0)

    def observe(self, lines: Lines) -> None:
        self.wire.observe(lines)
        got = self.wire.bytes
        while self._seen < len(got):
            b = got[self._seen]
            self._seen += 1
            if self._own[0] <= b.start < self._own[1]:
                continue                        # its own answer
            if self._rx and b.start - self._last > self.gap + 10 * self.bit_clocks:
                self._rx = []
            self._last = b.start
            if not b.framing_ok:
                self._rx = []
                continue
            self._rx.append(b.value)
            if len(self._rx) <= 4:
                if self._rx != HEADER[:len(self._rx)]:
                    # keep the longest tail that can still begin a header
                    while self._rx and self._rx != HEADER[:len(self._rx)]:
                        self._rx.pop(0)
                continue
            if len(self._rx) >= 7:
                n = self._rx[5] | self._rx[6] << 8
                if len(self._rx) == 7 + n:
                    data, self._rx = self._rx, []
                    self._packet(data, b.start + 10 * self.bit_clocks)

    def _packet(self, data: List[int], end: float) -> None:
        self.heard.append(list(data))
        pkt, rep = respond(self.table, data)
        self.reports.append(rep)
        if pkt is None:
            return
        if self.corrupt:
            pkt = pkt[:-1] + [pkt[-1] ^ 0x01]
        self.answers.append(pkt)
        if not self.mute:
            start = end + self.table.rdt * RDT_UNIT_US * self.us
            self._own = (start - 1, self.queue(pkt, start))
