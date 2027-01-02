"""u-blox UBX reference models: the 8-bit Fletcher checksum, frames, the
messages the programs use (ACK-ACK, ACK-NAK, CFG-MSG, CFG-PRT, NAV-PVT and
polls), NMEA sentences, a splitter for a stream that mixes UBX frames, NMEA
sentences and junk, and the line models.

Written from the protocol's documents, never from the firmware. Read on
2027-01-01:

* u-blox, "u-blox 8 / u-blox M8 Receiver description, Including protocol
  specification", UBX-13003221, revision R28 (30 January 2023):
  - 32.2 "UBX Frame Structure": two synchronization characters 0xB5 0x62,
    a 1-byte class, a 1-byte message id, a 2-byte length of the payload
    only, "Little-Endian unsigned 16-bit", the payload, CK_A and CK_B.
  - 32.4 "UBX Checksum": computed over the frame from the class field up to
    but not including the checksum, with the 8-bit Fletcher algorithm:
    ``CK_A = CK_A + Buffer[I]; CK_B = CK_B + CK_A``, both masked to 8 bits.
  - 32.5.1 "Acknowledgement": messages of class CFG are answered with
    UBX-ACK-ACK or UBX-ACK-NAK, "depending on whether or not the message was
    processed correctly".
  - 32.5.2 "Polling Mechanism": a periodic message (classes MON, NAV, RXM)
    is polled by sending it "without a payload"; the receiver answers with
    the same message with the payload populated.
  - 32.6 "UBX Class IDs": NAV 0x01, RXM 0x02, INF 0x04, ACK 0x05, CFG 0x06,
    UPD 0x09, MON 0x0A.
  - 32.8.1 UBX-ACK-ACK (0x05 0x01) and 32.8.2 UBX-ACK-NAK (0x05 0x00):
    length 2, payload clsID and msgID of the (not) acknowledged message,
    sent "as soon as possible but at least within one second".
  - 32.10.18 UBX-CFG-MSG (0x06 0x01): poll (2 bytes msgClass, msgID), set
    rates on 6 ports (8 bytes) or set the rate on the current port (3
    bytes). 32.10.25 UBX-CFG-PRT (0x06 0x00), 32.10.27 UBX-CFG-RATE (0x06
    0x08), 32.16.13 UBX-MON-VER (0x0A 0x04).
  - 32.17.17 UBX-NAV-PVT (0x01 0x07): length 92; iTOW U4 at 0, year U2 at
    4, month 6, day 7, hour 8, min 9, sec 10, valid X1 at 11, tAcc U4 at
    12, nano I4 at 16, fixType U1 at 20 (0 no fix, 1 dead reckoning only,
    2 2D, 3 3D, 4 GNSS + dead reckoning, 5 time only), flags X1 at 21,
    flags2 X1 at 22, numSV U1 at 23, lon I4 at 24 and lat I4 at 28 (scaling
    1e-7, degrees), height I4 at 32, hMSL I4 at 36, and on to 91.
  - 11.3 "UART Ports": 8 data bits, no parity, 1 stop bit at 4800 to
    460800 baud; Appendix C.15.1 "UART 1 Default Settings": baudRate 9600,
    inProtoMask inUbx, inNmea (and inRtcm), outProtoMask outUbx, outNmea:
    UBX and NMEA share the port by default.
* pyubx2 (semuconsulting/pyubx2, master, read 2027-01-01), an independent
  open parser, for test vectors: ``tests/test_parse.py`` ``testAck``
  (ACK-ACK for CFG-MSG: ``b5 62 05 01 02 00 06 01 0f 38``) and
  ``testCfg*`` (a CFG-MSG 8-byte set); ``tests/pygpsdata-MIXED3.log``
  with its expected parse in ``tests/test_stream.py`` ``testMIXED``: a
  NAV-PVT (iTOW 08:02:47, fixType 3, gnssFixOk 1, numSV 7, lon -2.2402308,
  lat 53.4507167) followed by $GPGGA and $GPGSA sentences;
  ``tests/pygpsdata-MIXED.log`` opens with a u-blox M8030's start-up
  sentences, among them ``$GNTXT,01,01,02,GPS;GLO;GAL;BDS*77``.
* NMEA sentence framing ('$', fields, '*', two hex digits of the XOR of the
  characters between '$' and '*', CR LF) is as ``bridge_nmea_lcd`` cites
  it (SiRF NMEA Reference Manual 1050-0042 Rev 2.1); NMEA 0183 itself is
  not free.

Not modelled: UBX messages the programs never use, RTCM, and what a real
receiver does with a configuration (the stand-in acknowledges it but
changes nothing; see ``firmware/ubx_gnss.loom``).
"""

from __future__ import annotations

import dataclasses
from typing import Iterable, List, Optional, Sequence, Tuple

from .uart import UartRx, UartTx

SYNC1, SYNC2 = 0xB5, 0x62
CLS_NAV, CLS_RXM, CLS_INF, CLS_ACK, CLS_CFG, CLS_MON = 0x01, 0x02, 0x04, 0x05, 0x06, 0x0A
ID_NAV_PVT = 0x07
ID_ACK_NAK, ID_ACK_ACK = 0x00, 0x01
ID_CFG_PRT, ID_CFG_MSG, ID_CFG_RATE = 0x00, 0x01, 0x08
PVT_LEN = 92
PVT_FIXTYPE, PVT_FLAGS, PVT_NUMSV, PVT_LON, PVT_LAT = 20, 21, 23, 24, 28
FIX_NONE, FIX_DR, FIX_2D, FIX_3D, FIX_GNSS_DR, FIX_TIME = range(6)
FLAG_GNSS_FIX_OK = 0x01         # flags bit 0 (32.17.17)
BAUD = 9600                     # Appendix C.15.1 default
ACK_TIMEOUT_S = 1.0             # 32.8.1: "at least within one second"


def checksum(data: Iterable[int]) -> Tuple[int, int]:
    """The 8-bit Fletcher checksum of 32.4 over ``data`` (class .. payload)."""
    a = b = 0
    for x in data:
        a = (a + x) & 0xFF
        b = (b + a) & 0xFF
    return a, b


def frame(cls: int, mid: int, payload: Sequence[int] = ()) -> List[int]:
    """A whole UBX frame: sync, class, id, length (LE), payload, CK_A, CK_B."""
    n = len(payload)
    body = [cls & 0xFF, mid & 0xFF, n & 0xFF, n >> 8] + [p & 0xFF for p in payload]
    return [SYNC1, SYNC2] + body + list(checksum(body))


def poll(cls: int, mid: int) -> List[int]:
    """A poll request: the message with an empty payload (32.5.2)."""
    return frame(cls, mid, [])


def ack(cls: int, mid: int, ok: bool = True) -> List[int]:
    """UBX-ACK-ACK (ok) or UBX-ACK-NAK for the message ``cls``, ``mid``."""
    return frame(CLS_ACK, ID_ACK_ACK if ok else ID_ACK_NAK, [cls, mid])


def cfg_msg(msg_cls: int, msg_id: int, rate: int) -> List[int]:
    """UBX-CFG-MSG, "Set message rate" for the current port (3 bytes)."""
    return frame(CLS_CFG, ID_CFG_MSG, [msg_cls, msg_id, rate])


def _le(value: int, n: int) -> List[int]:
    return [(value >> (8 * k)) & 0xFF for k in range(n)]


def nav_pvt(*, fix_type: int = FIX_3D, num_sv: int = 0, lon: int = 0,
            lat: int = 0, flags: int = FLAG_GNSS_FIX_OK, itow: int = 0,
            rest: Optional[Sequence[int]] = None) -> List[int]:
    """A 92-byte NAV-PVT payload with the named fields (lon, lat in 1e-7
    degrees, signed); every other byte from ``rest`` (92 bytes) or 0."""
    p = list(rest) if rest is not None else [0] * PVT_LEN
    assert len(p) == PVT_LEN
    p[0:4] = _le(itow, 4)
    p[PVT_FIXTYPE] = fix_type
    p[PVT_FLAGS] = flags
    p[PVT_NUMSV] = num_sv
    p[PVT_LON:PVT_LON + 4] = _le(lon & 0xFFFFFFFF, 4)
    p[PVT_LAT:PVT_LAT + 4] = _le(lat & 0xFFFFFFFF, 4)
    return p


def _s32(data: Sequence[int]) -> int:
    v = sum(b << (8 * k) for k, b in enumerate(data))
    return v - (1 << 32) if v & 0x80000000 else v


@dataclasses.dataclass
class Pvt:
    """The NAV-PVT fields the host program reports."""
    fix_type: int
    flags: int
    num_sv: int
    lon: int                    # 1e-7 degrees
    lat: int


def parse_pvt(payload: Sequence[int]) -> Pvt:
    assert len(payload) == PVT_LEN
    return Pvt(payload[PVT_FIXTYPE], payload[PVT_FLAGS], payload[PVT_NUMSV],
               _s32(payload[PVT_LON:PVT_LON + 4]), _s32(payload[PVT_LAT:PVT_LAT + 4]))


def nmea(body: str) -> List[int]:
    """``$body*hh`` CR LF, hh the XOR of the characters of ``body``."""
    x = 0
    for ch in body:
        x ^= ord(ch)
    return list(("$%s*%02X\r\n" % (body, x)).encode("ascii"))


# ------------------------------------------------------- stream splitter
@dataclasses.dataclass
class Frame:
    cls: int
    mid: int
    payload: List[int]
    ok: bool                    # checksum good


class Parser:
    """Picks UBX frames out of a byte stream that mixes them with NMEA
    sentences and junk, byte by byte.

    Rules: between frames every byte is skipped until 0xB5; after 0xB5 a
    0x62 starts a frame, another 0xB5 is taken as the first sync character
    again, and any other byte goes back to skipping. The header, payload
    and checksum follow (32.2); a frame whose checksum differs (32.4) is
    counted and dropped, and the search resumes at the byte after it. With
    ``max_len`` a frame whose length field exceeds it is dropped at that
    field (so a false 0xB5 0x62 in junk cannot swallow a long stretch of
    the stream): the search resumes at the next byte. The UBX document
    gives no length limit; ``max_len`` is a receiver's choice.

    NMEA sentences ('$' to LF, between frames) are collected in
    ``sentences`` for the tests; they play no part in the UBX rules.
    """

    def __init__(self, max_len: Optional[int] = None) -> None:
        self.max_len = max_len
        self.frames: List[Frame] = []
        self.sentences: List[str] = []
        self.bad = 0
        self.oversize = 0
        self.skipped = 0
        self._state = "hunt"
        self._buf: List[int] = []
        self._need = 0
        self._text: Optional[List[str]] = None

    def feed(self, data: Iterable[int]) -> List[Frame]:
        start = len(self.frames)
        for c in data:
            self._byte(c & 0xFF)
        return self.frames[start:]

    def _byte(self, c: int) -> None:
        st = self._state
        if st == "hunt":
            if c == SYNC1:
                self._state = "sync2"
                self._text = None
                return
            self.skipped += 1
            if c == ord("$"):
                self._text = []
            elif self._text is not None:
                if c == 0x0A:
                    self.sentences.append("".join(self._text).rstrip("\r"))
                    self._text = None
                else:
                    self._text.append(chr(c))
            return
        if st == "sync2":
            if c == SYNC2:
                self._state, self._buf = "head", []
            elif c != SYNC1:
                self._state = "hunt"
                self.skipped += 2
            else:
                self.skipped += 1
            return
        self._buf.append(c)
        n = len(self._buf)
        if st == "head":
            if n == 4:
                length = self._buf[2] | (self._buf[3] << 8)
                if self.max_len is not None and length > self.max_len:
                    self.oversize += 1
                    self._state = "hunt"
                    return
                self._need = 4 + length + 2
                self._state = "body"
            return
        if n == self._need:
            body, ck = self._buf[:-2], tuple(self._buf[-2:])
            ok = checksum(body) == ck
            self.frames.append(Frame(body[0], body[1], body[4:], ok))
            if not ok:
                self.bad += 1
            self._state = "hunt"


def decode(data: Iterable[int], max_len: Optional[int] = None) -> List[Frame]:
    p = Parser(max_len)
    p.feed(data)
    return p.frames


# ----------------------------------------------------------- line models
class UbxTx(UartTx):
    """An 8N1 sender of UBX and NMEA bytes (idle high)."""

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


class UbxRx(UartRx):
    """Decodes 8N1 bytes on a chip output and splits them as UBX and NMEA."""

    def parser(self, max_len: Optional[int] = None) -> Parser:
        p = Parser(max_len)
        p.feed(self.data)
        return p
