"""Allen-Bradley DF1 full-duplex link layer: framing, checks and a model node.

Reference model for ``firmware/df1_node.loom``, written from the sources
below, never from the firmware.

Sources, and what was read in each:

* Rockwell Automation, "DF1 Protocol and Command Set Reference Manual",
  publication 1770-6.5.16. NOT READ: the download returned HTTP 403 when
  this was written (2026-12-19), so no section of it is cited here.
* github.com/reyanvaldes/Df1 (a C DF1 driver for SLC 500 and MicroLogix,
  forked from leicht/Df1), read by function (the fetch dropped line
  numbers):
    - ``src/df1.h``: DLE 0x10, STX 0x02, ETX 0x03, ENQ 0x05, ACK 0x06,
      NAK 0x15.
    - ``src/df1.c`` ``get_symbol``: DLE DLE is one data byte 0x10.
    - ``src/df1.c`` ``calc_crc``/``compute_crc``: the CRC runs over the
      message bytes, DLE doubling removed, then ETX; STX is not in it; the
      reflected polynomial 0xA001 with initial value 0.
    - ``src/df1.c`` ``rcv_DF1``: the two CRC bytes are read raw (not
      through ``get_symbol``, so not DLE-doubled) and combined as
      ``bytes2word(low, high)``: low byte first. A good message is
      answered DLE ACK; a bad CRC, or a control symbol other than ETX
      ending the data, DLE NAK; DLE ENQ is answered with the last
      response, NAK at the start.
    - ``src/df1.c`` ``send_DF1``: after a time-out (``TIME_OUT``, 1 s) the
      sender sends DLE ENQ, at most 3 times; after a NAK it sends the
      message again, at most 3 times.
    - ``src/serial.c`` ``Df1_open_device``: 8 data bits; parity and stop
      bits are the caller's (8N1 is used here).
* RevEng CRC catalogue (reveng.sourceforge.io/crc-catalogue/16.htm),
  CRC-16/ARC: width 16, poly 0x8005, init 0x0000, refin and refout true,
  xorout 0x0000, check 0xBB3D. :func:`crc16_arc` is checked against it in
  ``tools/tests/test_fw_df1.py``.

UNCHECKED (no source read gives it; the driver above has only the CRC):
the BCC. Taken here as the two's complement of the 8-bit sum of the
message bytes, DLE doubling removed, ETX not included, one byte, not
doubled; a receiver adds it to the sum and expects 0 mod 256.
"""

from __future__ import annotations

from typing import Iterable, List, Optional, Tuple

DLE, STX, ETX, ENQ, ACK, NAK = 0x10, 0x02, 0x03, 0x05, 0x06, 0x15
BCC, CRC = 0, 1                     # the check, as the firmware's setting

#: RevEng CRC-16/ARC: the CRC of b"123456789".
ARC_CHECK = 0xBB3D


def crc16_arc(data: Iterable[int], crc: int = 0) -> int:
    """CRC-16/ARC (RevEng): reflected poly 0x8005 (0xA001), init 0, no xorout."""
    for byte in data:
        crc ^= byte & 0xFF
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc


def bcc(data: Iterable[int]) -> int:
    """The BCC (UNCHECKED, module docstring): minus the byte sum, mod 256."""
    return (-sum(b & 0xFF for b in data)) & 0xFF


def check_bytes(data: List[int], check: int) -> List[int]:
    """The check field after DLE ETX: BCC one byte, CRC two (low first)."""
    if check == BCC:
        return [bcc(data)]
    crc = crc16_arc(list(data) + [ETX])
    return [crc & 0xFF, crc >> 8]


def stuff(data: Iterable[int]) -> List[int]:
    """Every DLE in the data doubled."""
    out: List[int] = []
    for b in data:
        out += [b, b] if b == DLE else [b]
    return out


def encode_frame(data: List[int], check: int = CRC) -> List[int]:
    """DLE STX, the data with DLEs doubled, DLE ETX, the check field."""
    return [DLE, STX] + stuff(data) + [DLE, ETX] + check_bytes(data, check)


def symbol(code: int) -> List[int]:
    """A two-byte response or request symbol: DLE ACK, DLE NAK, DLE ENQ."""
    return [DLE, code]


class Parser:
    """A DF1 receiver's byte-level view of a stream, as ``get_symbol`` and
    ``rcv_DF1`` of the driver read it.

    :meth:`feed` returns the events a byte completes: ``("ACK",)``,
    ``("NAK",)``, ``("ENQ",)``, ``("MSG", data, good)`` (``good``: the
    check passed), or ``("BADSYM", data)`` for DLE and a symbol that has no
    place in a message. Bytes outside any DLE symbol are ``("JUNK", b)``.
    """

    def __init__(self, check: int = CRC) -> None:
        self.check = check
        self.state = "idle"
        self.data: List[int] = []
        self.tail: List[int] = []

    def feed(self, b: int) -> List[Tuple]:
        st = self.state
        if st == "idle":
            if b == DLE:
                self.state = "dle"
                return []
            return [("JUNK", b)]
        if st == "dle":
            self.state = "idle"
            name = {ACK: "ACK", NAK: "NAK", ENQ: "ENQ"}.get(b)
            if b == STX:
                self.state, self.data = "msg", []
                return []
            return [(name,)] if name else [("JUNK", b)]
        if st == "msg":
            if b == DLE:
                self.state = "msgdle"
            else:
                self.data.append(b)
            return []
        if st == "msgdle":
            if b == DLE:
                self.data.append(DLE)
                self.state = "msg"
                return []
            if b == ETX:
                self.state, self.tail = "check", []
                return []
            self.state = "idle"
            return [("BADSYM", list(self.data))]
        # st == "check"
        self.tail.append(b)
        if len(self.tail) < (1 if self.check == BCC else 2):
            return []
        self.state = "idle"
        good = self.tail == check_bytes(self.data, self.check)
        return [("MSG", list(self.data), good)]


def parse(stream: Iterable[int], check: int = CRC) -> List[Tuple]:
    """Every event of a byte stream (:class:`Parser`)."""
    p = Parser(check)
    out: List[Tuple] = []
    for b in stream:
        out += p.feed(b)
    return out


# ------------------------------------------------------------------ the bench
from .bench import Drive, Lines, Model, PinSpec          # noqa: E402
from .uart import UartRx, UartTx                         # noqa: E402


class Df1Peer(Model):
    """A model DF1 node on two pads: it drives ``tx`` (the chip's RX) with
    8N1 characters and decodes ``rx`` (the chip's TX).

    It answers as ``rcv_DF1`` does: each complete message gets the next
    entry of ``answers`` (``"ACK"``, ``"NAK"`` or ``None`` for silence;
    after the list, ``default``) or, with ``answers`` unset, DLE ACK when
    the check passes and DLE NAK when it fails; DLE and a misplaced symbol
    get DLE NAK; DLE ENQ gets the last response (NAK at the start). An
    answer starts ``delay_bits`` bit times after the byte that called for
    it (``answer_enq = False`` makes it ignore ENQ). ``events`` lists ``(cycle, event)`` with the cycle at which the
    byte that completed it began (its start edge).
    """

    def __init__(self, tx: PinSpec, rx: PinSpec, bit_clocks: float, *,
                 check: int = CRC, answers: Optional[List] = None,
                 default: Optional[str] = "ACK", delay_bits: float = 2.0) -> None:
        self.bit = float(bit_clocks)
        self.tx = UartTx(tx, bit_clocks)
        self.rx = UartRx(rx, bit_clocks)
        self.parser = Parser(check)
        self.check = check
        self.answers = list(answers) if answers is not None else None
        self.default = default
        self.delay = delay_bits * self.bit
        self.last = NAK
        self.answer_enq = True          # False: a node that has gone away
        self.events: List[Tuple[int, Tuple]] = []
        self.answered: List[Tuple[int, str]] = []
        self._seen = 0

    def send(self, data: Iterable[int], start: Optional[int] = None) -> int:
        """Queue raw bytes (a frame or a symbol); returns the first start."""
        data = list(data)
        first = self.tx.send_frame(data[0], start=start)
        for b in data[1:]:
            self.tx.send_frame(b)
        return first

    def send_message(self, data: List[int], check: Optional[int] = None,
                     corrupt: bool = False, start: Optional[int] = None) -> int:
        frame = encode_frame(data, self.check if check is None else check)
        if corrupt:
            frame[-1] ^= 0x01
        return self.send(frame, start)

    @property
    def free_at(self) -> float:
        return self.tx._free_at

    def _answer(self, cycle: int, code: Optional[int]) -> None:
        if code is None:
            return
        self.last = code
        start = int(cycle + 10 * self.bit + self.delay)
        self.answered.append((start, {ACK: "ACK", NAK: "NAK"}[code]))
        self.send(symbol(code), start=start)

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
                if ev[0] == "MSG":
                    if self.answers is None:
                        code = ACK if ev[2] else NAK
                    else:
                        pick = self.answers.pop(0) if self.answers else self.default
                        code = {"ACK": ACK, "NAK": NAK, None: None}[pick]
                    self._answer(f.start, code)
                elif ev[0] == "BADSYM":
                    self._answer(f.start, NAK)
                elif ev[0] == "ENQ" and self.answer_enq:
                    self._answer(f.start, self.last)

    def kinds(self) -> List[str]:
        """The event names in order (``MSG`` events as ``MSG+`` or ``MSG-``)."""
        out = []
        for _, ev in self.events:
            out.append(ev[0] + ("+" if ev[2] else "-") if ev[0] == "MSG" else ev[0])
        return out

    def messages(self) -> List[List[int]]:
        return [ev[1] for _, ev in self.events if ev[0] == "MSG"]


class Wire(Model):
    """A board wire: ``dst`` follows ``src`` one clock later (one node's TX
    to the other node's RX when both run on one chip)."""

    def __init__(self, src: PinSpec, dst: PinSpec) -> None:
        from .bench import pad_of
        self.src, self.dst = pad_of(src), pad_of(dst)
        self.level = 1

    def drive(self, drive: Drive, cycle: int) -> None:
        drive.set(self.dst, self.level)

    def observe(self, lines: Lines) -> None:
        self.level = lines.get(self.src)
