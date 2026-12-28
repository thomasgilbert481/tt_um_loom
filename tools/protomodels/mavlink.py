"""MAVLink 2 reference models: the CRC-16/MCRF4XX with CRC_EXTRA, the
three messages the programs know, frames with payload truncation, a stream
parser that drops what the C library drops, and the line models.

Written from the protocol's documents, never from the firmware. Fetched
on 2026-12-28:

* mavlink.io, "Packet Serialization" (``en/guide/serialization.html``):
  the MAVLink 2 frame is ``magic 0xFD``, ``len`` (payload length, "may be
  reduced by truncation"), ``incompat_flags`` (a packet with a flag the
  receiver does not understand must be discarded; 0x01 is
  ``MAVLINK_IFLAG_SIGNED``, the only one defined), ``compat_flags`` (may be
  ignored), ``seq``, ``sysid``, ``compid``, a 24-bit ``msgid`` low byte
  first, the payload, the checksum "CRC-16/MCRF4XX" low byte first, and an
  optional 13-byte signature. The checksum covers the frame after the
  magic byte up to the payload, then the message's CRC_EXTRA byte; it does
  not cover the signature. CRC_EXTRA is the same CRC over the message name
  and each base field's type and name in wire order (array length for
  arrays), folded ``(crc & 0xFF) ^ (crc >> 8)``; extension fields are left
  out. Fields are sent sorted by size, largest first, stable; extensions
  follow the base fields in declaration order. Senders strip trailing zero
  bytes of the payload but never the first byte.
* MAVLink ``c_library_v2`` ``mavlink_helpers.h`` (master): the length is
  trimmed by ``_mav_trim_payload`` (``while (length > 1 &&
  payload[length-1] == 0) length--``); a frame with an unknown incompat
  flag is a parse error and the parser goes idle; a msgid with no entry in
  the CRC_EXTRA table goes to the bad-CRC state (the frame is dropped);
  the payload is zero-filled (``memset``) from the received length up to
  the message's length; after a bad CRC the parser goes idle and restarts
  only if the byte is 0xFD.
* ``c_library_v2`` ``minimal/mavlink_msg_heartbeat.h`` lines 6-24:
  HEARTBEAT id 0, length 9, CRC 50; offsets custom_mode 0 (uint32), type
  4, autopilot 5, base_mode 6, system_status 7, mavlink_version 8 (packed
  as 3). ``common/mavlink_msg_command_long.h``: COMMAND_LONG id 76, length
  33, CRC 152; param1..7 at 0..24 (float), command 28 (uint16),
  target_system 30, target_component 31, confirmation 32.
  ``common/mavlink_msg_command_ack.h``: COMMAND_ACK id 77, length 10,
  minimum length 3, CRC 143; command 0 (uint16), result 2, then the
  extensions progress 3, result_param2 4 (int32), target_system 8,
  target_component 9.
* ``message_definitions/v1.0/minimal.xml`` and ``common.xml`` (master):
  the field declarations the CRC_EXTRA below is computed from, and the
  values MAV_CMD_COMPONENT_ARM_DISARM 400 (param1 1 arms, 0 disarms;
  "Values not equal to 0 or 1 are invalid"), MAV_RESULT_ACCEPTED 0,
  DENIED 2 ("one or more parameter values are invalid"), UNSUPPORTED 3
  ("Command is not supported (unknown)"), MAV_TYPE_QUADROTOR 2,
  MAV_TYPE_GCS 6, MAV_AUTOPILOT_GENERIC 0, MAV_AUTOPILOT_INVALID 8,
  MAV_MODE_FLAG_SAFETY_ARMED 128, MAV_STATE_STANDBY 3,
  MAV_COMP_ID_AUTOPILOT1 1, MAV_COMP_ID_MISSIONPLANNER 190.
* RevEng CRC catalogue, CRC-16/MCRF4XX: ``width=16 poly=0x1021
  init=0xffff refin=true refout=true xorout=0x0000 check=0x6f91``.
* mavlink.io, "Heartbeat Protocol": "components typically publish their
  heartbeat at 1 Hz".

**Unchecked**: the baud rates. 57600 is the rate commonly used on SiK
telemetry radios and 230400 is one of the rates flight stacks offer; no
MAVLink document fixes a rate, and neither figure was read in a document
for this model. Signing (incompat flag 0x01) is not modelled beyond
dropping the frame and its 13 signature bytes.

Line coding: UART 8N1, LSB first, idle high; ``uart.UartTx`` and
``uart.UartRx`` are the line models, with bit periods in core clocks.
"""

from __future__ import annotations

import dataclasses
import struct
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from .uart import UartRx, UartTx

MAGIC = 0xFD
HEADER = 10                     # magic .. msgid
IFLAG_SIGNED = 0x01
SIGNATURE = 13
BAUD = 57600                    # unchecked (docstring)
BAUD_FAST = 230400              # unchecked (docstring)
BITS_PER_BYTE = 10

MSG_HEARTBEAT, MSG_COMMAND_LONG, MSG_COMMAND_ACK = 0, 76, 77
CMD_ARM_DISARM = 400
RESULT_ACCEPTED, RESULT_DENIED, RESULT_UNSUPPORTED = 0, 2, 3
TYPE_QUADROTOR, TYPE_GCS = 2, 6
AUTOPILOT_GENERIC, AUTOPILOT_INVALID = 0, 8
MODE_SAFETY_ARMED = 128
STATE_STANDBY = 3
COMP_AUTOPILOT1, COMP_MISSIONPLANNER = 1, 190

# Base fields in XML declaration order (type, name, array length), from
# minimal.xml and common.xml; extensions are not part of CRC_EXTRA.
DEFINITIONS: Dict[int, Tuple[str, List[Tuple[str, str, int]]]] = {
    MSG_HEARTBEAT: ("HEARTBEAT", [
        ("uint8_t", "type", 0), ("uint8_t", "autopilot", 0),
        ("uint8_t", "base_mode", 0), ("uint32_t", "custom_mode", 0),
        ("uint8_t", "system_status", 0),
        ("uint8_t_mavlink_version", "mavlink_version", 0)]),
    MSG_COMMAND_LONG: ("COMMAND_LONG", [
        ("uint8_t", "target_system", 0), ("uint8_t", "target_component", 0),
        ("uint16_t", "command", 0), ("uint8_t", "confirmation", 0)]
        + [("float", "param%d" % k, 0) for k in range(1, 8)]),
    MSG_COMMAND_ACK: ("COMMAND_ACK", [
        ("uint16_t", "command", 0), ("uint8_t", "result", 0)]),
}
# The C headers' figures (docstring), which crc_extra() must reproduce.
CRC_EXTRA = {MSG_HEARTBEAT: 50, MSG_COMMAND_LONG: 152, MSG_COMMAND_ACK: 143}
LENGTH = {MSG_HEARTBEAT: 9, MSG_COMMAND_LONG: 33, MSG_COMMAND_ACK: 10}

_SIZE = {"double": 8, "int64_t": 8, "uint64_t": 8, "float": 4, "int32_t": 4,
         "uint32_t": 4, "int16_t": 2, "uint16_t": 2, "int8_t": 1,
         "uint8_t": 1, "char": 1}


def crc16(data: Iterable[int], crc: int = 0xFFFF) -> int:
    """CRC-16/MCRF4XX: polynomial 0x1021 reflected (0x8408), initial
    0xFFFF, input and output reflected, no final XOR."""
    for byte in data:
        crc ^= byte & 0xFF
        for _ in range(8):
            crc = (crc >> 1) ^ 0x8408 if crc & 1 else crc >> 1
    return crc


def _base_type(ftype: str) -> str:
    return "uint8_t" if ftype == "uint8_t_mavlink_version" else ftype


def wire_order(fields):
    """Base fields sorted by element size, largest first, stable."""
    return sorted(fields, key=lambda f: -_SIZE[_base_type(f[0])])


def crc_extra(msgid: int) -> int:
    """CRC_EXTRA computed from the definition as the serialization page
    says: the name and a space, then each base field's type, a space, its
    name, a space (and the array length for arrays), in wire order."""
    name, fields = DEFINITIONS[msgid]
    crc = crc16((name + " ").encode())
    for ftype, fname, alen in wire_order(fields):
        crc = crc16((_base_type(ftype) + " ").encode(), crc)
        crc = crc16((fname + " ").encode(), crc)
        if alen:
            crc = crc16([alen], crc)
    return (crc & 0xFF) ^ (crc >> 8)


def trim(payload: Sequence[int]) -> List[int]:
    """MAVLink 2 truncation: trailing zero bytes off, never the first."""
    out = list(payload)
    while len(out) > 1 and out[-1] == 0:
        out.pop()
    return out


def frame(msgid: int, payload: Sequence[int], *, seq: int = 0,
          sysid: int = 1, compid: int = 1, incompat: int = 0,
          compat: int = 0, extra: Optional[int] = None,
          truncate: bool = True) -> List[int]:
    """A whole MAVLink 2 frame (no signature)."""
    body = trim(payload) if truncate else list(payload)
    head = [len(body), incompat, compat, seq & 0xFF, sysid, compid,
            msgid & 0xFF, (msgid >> 8) & 0xFF, (msgid >> 16) & 0xFF]
    crc = crc16(head + body)
    crc = crc16([CRC_EXTRA[msgid] if extra is None else extra], crc)
    return [MAGIC] + head + body + [crc & 0xFF, crc >> 8]


# ------------------------------------------------------------- messages
def heartbeat(*, mtype: int = TYPE_QUADROTOR, autopilot: int = AUTOPILOT_GENERIC,
              base_mode: int = 0, custom_mode: int = 0,
              system_status: int = STATE_STANDBY) -> List[int]:
    """HEARTBEAT payload, 9 bytes (mavlink_version packed as 3)."""
    return list(struct.pack("<IBBBBB", custom_mode, mtype, autopilot,
                            base_mode, system_status, 3))


def command_long(command: int, params: Sequence[float] = (), *,
                 target_system: int = 1, target_component: int = 1,
                 confirmation: int = 0) -> List[int]:
    """COMMAND_LONG payload, 33 bytes before truncation."""
    p = list(params) + [0.0] * (7 - len(params))
    return list(struct.pack("<7fHBBB", *p, command, target_system,
                            target_component, confirmation))


def command_ack(command: int, result: int, *, progress: int = 0,
                result_param2: int = 0, target_system: int = 0,
                target_component: int = 0) -> List[int]:
    """COMMAND_ACK payload with its extensions, 10 bytes before truncation."""
    return list(struct.pack("<HBBiBB", command, result, progress,
                            result_param2, target_system, target_component))


# --------------------------------------------------------------- parser
@dataclasses.dataclass
class Frame:
    msgid: int
    sysid: int
    compid: int
    seq: int
    wire_len: int
    payload: List[int]              # as received, zero-filled to LENGTH
    ok: bool
    reason: Optional[str] = None    # None, 'crc', 'unknown'


class Parser:
    """A MAVLink 2 stream parser with the C library's drop rules: bytes
    other than 0xFD between frames are skipped; a frame with any incompat
    flag is dropped at that byte and the search for 0xFD resumes with the
    next byte; a frame with a msgid not in ``known`` is read to its end and
    dropped; a bad CRC drops the frame, and if its last byte is 0xFD that
    byte starts a new frame. MAVLink 1 frames (0xFE) are skipped as noise.

    Sequence gaps (the programs' rule): for a good frame from the same
    sysid and compid as the previous good frame, ``lost`` grows by
    ``(seq - previous seq - 1) mod 256``."""

    def __init__(self, known: Iterable[int] = CRC_EXTRA) -> None:
        self.known = set(known)
        self.frames: List[Frame] = []
        self.incompat_drops = 0
        self.lost = 0
        self._last: Optional[Tuple[int, int, int]] = None
        self._buf: List[int] = []

    def feed(self, data: Iterable[int]) -> List[Frame]:
        out = []
        for c in data:
            f = self._byte(c & 0xFF)
            if f is not None:
                out.append(f)
                self.frames.append(f)
        return out

    def _byte(self, c: int) -> Optional[Frame]:
        b = self._buf
        if not b:
            if c == MAGIC:
                b.append(c)
            return None
        b.append(c)
        if len(b) == 3 and c != 0:
            self.incompat_drops += 1
            self._buf = []
            return None
        if len(b) < HEADER or len(b) < HEADER + b[1] + 2:
            return None
        n = b[1]
        msgid = b[7] | (b[8] << 8) | (b[9] << 16)
        body = b[HEADER:HEADER + n]
        self._buf = []
        fr = Frame(msgid, b[5], b[6], b[4], n, list(body), False)
        if msgid not in self.known:
            fr.reason = "unknown"
            return fr
        fr.payload = (body + [0] * LENGTH[msgid])[:max(n, LENGTH[msgid])]
        crc = crc16(b[1:HEADER + n] + [CRC_EXTRA[msgid]])
        if crc != b[HEADER + n] | (b[HEADER + n + 1] << 8):
            fr.reason = "crc"
            if c == MAGIC:
                self._buf = [MAGIC]
            return fr
        fr.ok = True
        if self._last is not None and self._last[:2] == (fr.sysid, fr.compid):
            self.lost += (fr.seq - self._last[2] - 1) & 0xFF
        self._last = (fr.sysid, fr.compid, fr.seq)
        return fr


def decode(data: Iterable[int], known: Iterable[int] = CRC_EXTRA) -> List[Frame]:
    p = Parser(known)
    p.feed(data)
    return p.frames


# ----------------------------------------------------------- line models
class MavTx(UartTx):
    """An 8N1 sender of MAVLink bytes (idle high)."""

    def __init__(self, pin, bit_clocks: float) -> None:
        super().__init__(pin, bit_clocks, idle=1)

    def send_bytes(self, data: Iterable[int], *, start: Optional[float] = None) -> int:
        first = None
        for k, value in enumerate(data):
            t = self.send_frame(value, start=start if k == 0 else None)
            first = t if first is None else first
        return first

    def idle_until(self, cycle: float) -> None:
        self._free_at = max(self._free_at, float(cycle))

    @property
    def end(self) -> float:
        return self._free_at


class MavRx(UartRx):
    """Decodes 8N1 bytes on a chip output and parses them as MAVLink 2."""

    def mav_frames(self, known: Iterable[int] = CRC_EXTRA) -> List[Frame]:
        return decode(self.data, known)
