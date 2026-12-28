"""DNP3 data link layer (serial): frames, the block CRCs, the functions and
the secondary station's frame count bit (FCB) rules.

Reference model for ``firmware/dnp3_master.loom`` and
``firmware/dnp3_outstation.loom``, written from the sources below, never
from the firmware. Link layer only: no transport or application layer.

Sources (read 2026-12-28):

- IEEE 1815 (the DNP3 standard). Its IEEE Xplore page did not serve a
  document to an automated reader, so whether the IEEE GET program offers it
  free could not be checked; no clause of it is cited here.
- opendnp3, branch ``release`` (github.com/dnp3/opendnp3):
  ``cpp/lib/src/link/LinkLayerConstants.h`` (LPDU_MIN_LENGTH 5,
  LPDU_MAX_LENGTH 255, LPDU_HEADER_SIZE 10, LPDU_DATA_BLOCK_SIZE 16,
  LPDU_CRC_SIZE 2; the header indices LI_START_05 0, LI_START_64 1,
  LI_LENGTH 2, LI_CONTROL 3, LI_DESTINATION 4, LI_SOURCE 6, LI_CRC 8; the
  control masks DIR 0x80, PRM 0x40, FCB 0x20, FCV 0x10, FUNC 0x0F);
  ``LinkHeader.cpp`` (LENGTH = 5 + user data bytes; addresses 16-bit little
  endian; the header CRC over bytes 0 .. 7); ``LinkFrame.cpp`` (each block of
  up to 16 user data bytes followed by its own CRC, the last block short;
  FCV set for CONFIRMED USER DATA and TEST LINK STATES only);
  ``CRC.cpp`` (table CRC, init 0, the result complemented, written low byte
  first); ``cpp/lib/include/opendnp3/gen/LinkFunction.h`` (the function
  codes below); ``SecLinkLayerStates.cpp`` and ``LinkContext.h`` (the
  secondary rules in :class:`Secondary`); ``cpp/tests/unit/TestLinkFrame.cpp``
  and ``cpp/tests/unit/utils/LinkHex.cpp`` (the frames in ``EXAMPLES``).
  Line numbers were not available to the reader that fetched these files,
  so they are cited by file and function.
- Wireshark ``epan/dissectors/packet-dnp.c`` (DNP3_CTL_* and DL_FUNC_*):
  the same bits and codes, a second independent source.
- The RevEng CRC catalogue (reveng.sourceforge.io/crc-catalogue/16.htm),
  CRC-16/DNP: width=16 poly=0x3d65 init=0x0000 refin=true refout=true
  xorout=0xffff check=0xea82 residue=0x66c5.

Physical layer: DNP3 over RS-232/485 is asynchronous serial; 8 data bits,
no parity, one stop bit, LSB first is the programs' choice and is not
checked against IEEE 1815 (unchecked).
"""

from typing import Iterable, List, Optional, Tuple

START = (0x05, 0x64)
BLOCK = 16                      # user data bytes per block
MIN_LENGTH = 5                  # CONTROL, DEST and SOURCE
MAX_LENGTH = 255

DIR, PRM, FCB, FCV, DFC = 0x80, 0x40, 0x20, 0x10, 0x10
FUNC = 0x0F

# Primary functions (low nibble; LinkFunction.h gives them with PRM set).
RESET_LINK_STATES = 0x0
TEST_LINK_STATES = 0x2
CONFIRMED_USER_DATA = 0x3
UNCONFIRMED_USER_DATA = 0x4
REQUEST_LINK_STATUS = 0x9
# Secondary functions.
ACK, NACK, LINK_STATUS, NOT_SUPPORTED = 0x0, 0x1, 0xB, 0xF

POLY = 0x3D65
CHECK = 0xEA82                  # CRC-16/DNP of b"123456789" (catalogue)
RESIDUE = 0x66C5                # the catalogue's residue (unreflected form)


def _reflect16(v: int) -> int:
    return int("{:016b}".format(v)[::-1], 2)


def crc16_dnp(data: Iterable[int]) -> int:
    """CRC-16/DNP, bitwise from the catalogue's parameters: reflected input
    and output, poly 0x3D65, init 0, the result complemented."""
    rpoly = _reflect16(POLY)                    # 0xA6BC
    crc = 0
    for b in data:
        crc ^= b & 0xFF
        for _ in range(8):
            crc = (crc >> 1) ^ rpoly if crc & 1 else crc >> 1
    return crc ^ 0xFFFF


def serial_register(data: Iterable[int], init: int = 0) -> int:
    """The register of a serial, MSB-first CRC unit (fb = R[15] ^ x;
    R = (R << 1) ^ (fb ? POLY : 0)) fed every byte LSB first, as the bit
    engine does when it shifts a UART character (SEMANTICS 6.9). Its
    bit-reverse is the reflected CRC before the final complement, and after
    a block and its own CRC it holds the catalogue's residue."""
    r = init
    for b in data:
        for i in range(8):
            fb = ((r >> 15) ^ (b >> i)) & 1
            r = ((r << 1) & 0xFFFF) ^ (POLY if fb else 0)
    return r


def crc_bytes(data: Iterable[int]) -> List[int]:
    c = crc16_dnp(data)
    return [c & 0xFF, c >> 8]


def control(func: int, *, dir: int = 0, prm: int = 0, fcb: int = 0, fcv: int = 0) -> int:
    """A CONTROL byte; for a secondary frame ``fcv`` is the DFC bit."""
    return ((DIR if dir else 0) | (PRM if prm else 0) | (FCB if fcb else 0)
            | (FCV if fcv else 0) | (func & FUNC))


def encode_frame(ctrl: int, dest: int, src: int, data: Iterable[int] = ()) -> List[int]:
    """05 64, LENGTH, CONTROL, DEST and SOURCE (low byte first), the header
    CRC, then the user data in blocks of 16, each with its own CRC."""
    data = [b & 0xFF for b in data]
    length = MIN_LENGTH + len(data)
    assert length <= MAX_LENGTH
    head = [START[0], START[1], length, ctrl & 0xFF,
            dest & 0xFF, dest >> 8, src & 0xFF, src >> 8]
    out = head + crc_bytes(head)
    for i in range(0, len(data), BLOCK):
        blk = data[i:i + BLOCK]
        out += blk + crc_bytes(blk)
    return out


def frame_size(n: int) -> int:
    """Bytes on the wire for ``n`` user data bytes."""
    full, part = divmod(n, BLOCK)
    return 10 + full * 18 + (part + 2 if part else 0)


class Parser:
    """A receiver's byte view: hunts 05 64, reads the header and checks its
    CRC, then reads LENGTH - 5 data bytes in blocks and checks each CRC.

    :meth:`feed` returns completed events: ``("FRAME", ctrl, dest, src,
    data)`` for a frame whose every CRC passed, ``("BADHDR",)`` for a header
    whose CRC failed or whose LENGTH is under 5, and ``("BADBLOCK", ctrl,
    dest, src)`` for a frame with a bad block CRC (all discarded by a real
    station)."""

    def __init__(self) -> None:
        self.buf: List[int] = []

    def feed(self, b: int) -> List[Tuple]:
        buf = self.buf
        buf.append(b & 0xFF)
        if len(buf) == 1:
            if buf[0] != START[0]:
                buf.clear()
            return []
        if len(buf) == 2:
            if buf[1] != START[1]:
                buf[:] = [buf[1]] if buf[1] == START[0] else []
            return []
        if len(buf) < 10:
            return []
        if len(buf) == 10:
            if buf[8:10] != crc_bytes(buf[:8]) or buf[2] < MIN_LENGTH:
                buf.clear()
                return [("BADHDR",)]
        n = buf[2] - MIN_LENGTH
        if len(buf) < frame_size(n):
            return []
        ctrl, dest, src = buf[3], buf[4] | buf[5] << 8, buf[6] | buf[7] << 8
        body, data, good = buf[10:], [], True
        while body:
            take = min(BLOCK, n - len(data))
            blk, crc, body = body[:take], body[take:take + 2], body[take + 2:]
            good &= crc == crc_bytes(blk)
            data += blk
        buf.clear()
        if not good:
            return [("BADBLOCK", ctrl, dest, src)]
        return [("FRAME", ctrl, dest, src, data)]


def parse(stream: Iterable[int]) -> List[Tuple]:
    p = Parser()
    out: List[Tuple] = []
    for b in stream:
        out += p.feed(b)
    return out


class Secondary:
    """The secondary (outstation) link rules of opendnp3's
    ``SecLinkLayerStates.cpp`` for frames addressed to ``addr``:

    - REQUEST LINK STATUS: LINK STATUS, in either state;
    - RESET LINK STATES: ACK, the link is reset and the next FCB expected is
      1 (``ResetReadFCB``);
    - CONFIRMED USER DATA before a reset: ignored, no answer; after it: ACK
      always; the data is delivered and the expected FCB toggled only when
      the frame's FCB is the one expected (otherwise it is a repeat);
    - TEST LINK STATES after a reset: ACK and toggle when the FCB is the
      one expected, no answer otherwise; before a reset: ignored;
    - UNCONFIRMED USER DATA: delivered, no answer.

    Frames from a secondary (PRM 0) and other functions are ignored. Every
    answer has DIR 0, PRM 0 and DFC 0, and goes to the frame's SOURCE.
    :meth:`take` returns ``(answer_ctrl or None, delivered data or None,
    repeat)``."""

    def __init__(self, addr: int) -> None:
        self.addr = addr
        self.reset = False
        self.expect = 0

    def take(self, ctrl: int, dest: int, data: List[int]):
        if dest != self.addr or not ctrl & PRM:
            return None, None, False
        f, fcb = ctrl & FUNC, 1 if ctrl & FCB else 0
        if f == REQUEST_LINK_STATUS:
            return LINK_STATUS, None, False
        if f == RESET_LINK_STATES:
            self.reset, self.expect = True, 1
            return ACK, None, False
        if f == UNCONFIRMED_USER_DATA:
            return None, list(data), False
        if not self.reset:
            return None, None, False
        if f == CONFIRMED_USER_DATA:
            if fcb == self.expect:
                self.expect ^= 1
                return ACK, list(data), False
            return ACK, None, True
        if f == TEST_LINK_STATES and fcb == self.expect:
            self.expect ^= 1
            return ACK, None, False
        return None, None, False


# Frames from opendnp3's unit tests (TestLinkFrame.cpp, LinkHex.cpp): master
# address 1024, outstation address 1. The REQUEST LINK STATUS example has
# DIR 0 (CONTROL 0x49), the reset and the user data DIR 1.
EXAMPLES = {
    "reset": "05 64 05 C0 01 00 00 04 E9 21",
    "request_status": "05 64 05 49 01 00 00 04 D2 36",
    "ack_outstation": "05 64 05 00 00 04 01 00 19 A6",
    "ack_outstation_dfc": "05 64 05 10 00 04 01 00 8B 0C",
    "confirmed_fcb1": "05 64 14 F3 01 00 00 04 0A 3B C0 C3 01 3C 02 06 3C 03"
                      " 06 3C 04 06 3C 01 06 9A 12",
}


def hexbytes(s: str) -> List[int]:
    return [int(t, 16) for t in s.split()]


# ------------------------------------------------------------------ the bench
from .bench import Drive, Lines, Model, PinSpec          # noqa: E402
from .uart import UartRx, UartTx                         # noqa: E402


class Dnp3Peer(Model):
    """A model DNP3 station on two pads: it drives ``tx`` (the chip's RX)
    with 8N1 characters and decodes ``rx`` (the chip's TX) into
    :class:`Parser` events, kept in ``events`` as ``(cycle, event)`` with
    the start edge of the byte that completed it.

    With ``outstation`` set to an address it answers as :class:`Secondary`
    does, ``delay_bits`` bit times after the frame's last byte; ``answers``
    overrides the next answers in order (an int: that secondary function,
    ``None``: silence, ``"rule"``: the rule's own answer). ``delivered``
    lists the user data it delivered and ``repeats`` counts repeated
    frames."""

    def __init__(self, tx: PinSpec, rx: PinSpec, bit_clocks: float, *,
                 outstation: Optional[int] = None, answers: Optional[List] = None,
                 delay_bits: float = 2.0) -> None:
        self.bit = float(bit_clocks)
        self.tx = UartTx(tx, bit_clocks)
        self.rx = UartRx(rx, bit_clocks)
        self.parser = Parser()
        self.sec = Secondary(outstation) if outstation is not None else None
        self.answers = list(answers or [])
        self.delay = delay_bits * self.bit
        self.events: List[Tuple[int, Tuple]] = []
        self.delivered: List[List[int]] = []
        self.repeats = 0
        self._seen = 0

    def send(self, data: Iterable[int], start: Optional[int] = None) -> int:
        """Queue raw bytes; returns the first start bit's cycle."""
        data = list(data)
        first = self.tx.send_frame(data[0], start=start)
        for b in data[1:]:
            self.tx.send_frame(b)
        return first

    @property
    def free_at(self) -> float:
        return self.tx._free_at

    def drive(self, drive: Drive, cycle: int) -> None:
        self.tx.drive(drive, cycle)

    def observe(self, lines: Lines) -> None:
        self.rx.observe(lines)
        frames = self.rx.frames
        while self._seen < len(frames):
            f = frames[self._seen]
            self._seen += 1
            for ev in self.parser.feed(f.value):
                self.events.append((f.start, ev))
                if ev[0] == "FRAME" and self.sec is not None:
                    self._answer(f.start, ev)

    def _answer(self, cycle: int, ev: Tuple) -> None:
        _, ctrl, dest, src, data = ev
        code, got, rep = self.sec.take(ctrl, dest, data)
        if got is not None:
            self.delivered.append(got)
        self.repeats += rep
        if dest != self.sec.addr:
            return
        if self.answers:
            pick = self.answers.pop(0)
            if pick != "rule":
                code = pick
        if code is None:
            return
        start = int(cycle + 10 * self.bit + self.delay)
        self.send(encode_frame(control(code), src, self.sec.addr), start=start)

    def frames(self) -> List[Tuple]:
        return [ev for _, ev in self.events]
