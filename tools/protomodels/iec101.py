"""IEC 60870-5-101 link layer (frame format FT 1.2, unbalanced mode):
frames, the checksum, the character format, the functions and the
secondary station's frame count bit (FCB) rules.

Reference model for ``firmware/iec101_master.loom`` and
``firmware/iec101_outstation.loom``, written from the sources below, never
from the firmware. Link layer only: the ASDU (application) bytes are
carried, not interpreted.

Sources (read 2027-01-01):

- IEC 60870-5-1 (frame formats), -2 (link transmission procedures) and -101
  (the companion standard) are not free and were not read; no clause of
  them is cited here.
- lib60870 by MZ Automation (github.com/mz-automation/lib60870, branch
  ``master``), ``lib60870-C/src/iec60870/link_layer/link_layer.c``:
  ``ParserHeaderSecondaryUnbalanced`` (a variable frame starts 0x68, its two
  length bytes must agree, a fixed frame starts 0x10, the checksum is the
  sum of the bytes from C up to the checksum, compared with the checksum
  byte; user data start at 5 + the address length); ``checkFCB`` (a frame
  with FCV whose FCB is not the one expected is a repeat, else the expected
  value toggles); ``LinkLayerSecondaryUnbalanced_create`` and the
  ``LL_FC_00_RESET_REMOTE_LINK`` case (the expected FCB is 1 at start and
  after a reset); the REQ UD1 / REQ UD2 cases (a repeat sends the stored
  reply again; no data gives ``LL_FC_09_RESP_NACK_NO_DATA`` or the single
  character); ``SendFixedFrame`` / ``SendVariableLengthFrame`` (PRM 0x40,
  DIR 0x80, ACD 0x20, DFC 0x10 added to the function; the address low byte
  first; END 0x16; L at most 255);
  ``HandleMessageBalancedAndPrimaryUnbalanced`` (the primary also accepts
  the single character 0xE5). ``serial_transceiver_ft_1_2.c``,
  ``SerialTransceiverFT12_readNextMessage``: a fixed frame is 4 + the
  address length bytes, a variable frame L + 6, 0xE5 one byte.
  ``examples/cs101_master_unbalanced/master_example.c``: the serial port is
  9600 baud, 8 data bits, even parity ('E'), 1 stop bit.
  Line numbers were not available to the reader, so functions are cited.
- Wireshark ``epan/dissectors/packet-iec104.c`` (the IEC 101 part):
  IEC101_VAR_LEN 0x68, IEC101_FIXED_LEN 0x10, IEC101_SINGLE_CHAR 0xE5,
  IEC101_STOP_CHAR 0x16; the function tables
  ``iec60870_101_ctrl_func_pri_to_sec_values`` and ``..._sec_to_pri_values``
  (the codes below); the control masks PRM 0x40, FCB 0x20, FCV 0x10, DFC
  0x10, function 0x0F; ``get_iec101_len`` (L + 6; a fixed frame is the
  address length + 4); the link address 0, 1 or 2 octets (a preference,
  default 1). A second, independent source for every code and mask.
- Beckhoff, TF6500 TC3 IEC 60870-5-10x manual, page "IEC 60870-5-101
  telegram structure": four telegrams with a 2-octet link address (in
  ``EXAMPLES``), and the single characters 0xE5 (positive acknowledge) and
  0xA2 (negative acknowledge). lib60870 never sends or accepts 0xA2, so
  0xA2 rests on this one source.
- Wikipedia, "IEC 60870-5": "1 bit each for start, stop and parity, as
  well as 8 data bits" (11-bit characters; even parity from lib60870's
  example).

UNCHECKED: the line idle of at least 33 bit times between frames (FT 1.2)
is in no source read here. The programs keep it as the brief gave it.

The programs' choices: a link address of 2 octets (the Beckhoff telegrams
can then be checked byte for byte, and it covers 65535 stations); the
secondary answers with fixed frames, never the single characters (both
are allowed by lib60870's choice ``useSingleCharACK``); the primary
accepts the single character 0xE5 (as lib60870 does) and not 0xA2.
"""

from typing import Iterable, List, Optional, Tuple

START_FIXED, START_VAR, STOP = 0x10, 0x68, 0x16
SC_ACK, SC_NACK = 0xE5, 0xA2            # single characters
ADDR_LEN = 2                            # the programs' choice
DIR, PRM, FCB, FCV, ACD, DFC = 0x80, 0x40, 0x20, 0x10, 0x20, 0x10
FUNC = 0x0F

# Primary functions (Wireshark ..._pri_to_sec_values).
RESET_REMOTE_LINK = 0
USER_DATA_CONFIRM = 3
USER_DATA_NO_REPLY = 4
REQUEST_STATUS = 9
REQUEST_CLASS1 = 10
REQUEST_CLASS2 = 11
# Secondary functions (Wireshark ..._sec_to_pri_values).
ACK, NACK_BUSY, USER_DATA, NACK_NO_DATA, STATUS_OF_LINK = 0, 1, 8, 9, 11

IDLE_BITS = 33                          # UNCHECKED (see the docstring)
CHAR_BITS = 11                          # start, 8 data, even parity, stop


def checksum(data: Iterable[int]) -> int:
    """The arithmetic sum modulo 256 of C, A and the user data."""
    return sum(data) & 0xFF


def addr_bytes(addr: int) -> List[int]:
    return [addr & 0xFF, (addr >> 8) & 0xFF]


def control(function: int, *, prm: int = 0, fcb: int = 0, fcv: int = 0,
            acd: int = 0, dfc: int = 0) -> int:
    """A control field: FCB and ACD share bit 5, FCV and DFC bit 4."""
    return ((PRM if prm else 0) | (FCB if (fcb or acd) else 0)
            | (FCV if (fcv or dfc) else 0) | (function & FUNC))


def encode_fixed(c: int, addr: int) -> List[int]:
    body = [c] + addr_bytes(addr)
    return [START_FIXED] + body + [checksum(body), STOP]


def encode_var(c: int, addr: int, data: Iterable[int]) -> List[int]:
    body = [c] + addr_bytes(addr) + list(data)
    length = len(body)
    assert length <= 255
    return [START_VAR, length, length, START_VAR] + body + [checksum(body), STOP]


def even_parity_bit(b: int) -> int:
    """The parity bit that makes the 9 bits' count of ones even."""
    return bin(b & 0xFF).count("1") & 1


def char9(b: int, good: bool = True) -> int:
    """A byte and its parity bit as 9 data bits, LSB first (bit 8 = parity);
    ``good=False`` gives the wrong parity bit."""
    p = even_parity_bit(b) ^ (0 if good else 1)
    return (b & 0xFF) | (p << 8)


def hexbytes(s: str) -> List[int]:
    return [int(t, 16) for t in s.split()]


# Beckhoff's telegrams (link address 0x000C, 2 octets).
EXAMPLES = {
    "request_status": "10 49 0C 00 55 16",
    "status_of_link": "10 0B 0C 00 17 16",
    "user_data_counter": "68 0B 0B 68 08 0C 00 65 01 0A 0C 00 00 00 05 95 16",
    "user_data_totals": "68 0F 0F 68 08 0C 00 0F 01 03 0C 00 81 30 DA 16 00 00 07 DB 16",
}


class Parser:
    """A byte-by-byte FT 1.2 receiver. :meth:`feed` takes each character
    with ``ok`` False for a parity or stop bit error; :meth:`gap` tells it
    the line has been idle for the character time-out. Events:

    - ``("SC", 0xE5)`` or ``("SC", 0xA2)``: a single character;
    - ``("FIXED", c, addr)`` and ``("VAR", c, addr, data)``: a good frame;
    - ``("ERR", kind)``: a frame begun with 0x10 or 0x68 spoilt by a bad
      character (``"PARITY"``), its length bytes (``"LENGTH"``: the two L
      differ, the fourth byte is not 0x68, or L is under 3 or over 3 +
      ``max_ud``), its checksum (``"CHECKSUM"``) or its end byte
      (``"STOP"``), checked in that order as the bytes arrive; after an
      error, bytes are ignored until :meth:`gap`.

    A gap inside a frame drops it without an event. Between frames, bytes
    that start nothing (and bad characters) are ignored."""

    def __init__(self, max_ud: int = 255 - 3) -> None:
        self.max_ud = max_ud
        self.state = "hunt"
        self.buf: List[int] = []

    def gap(self) -> None:
        self.state, self.buf = "hunt", []

    def _err(self, kind: str) -> List[Tuple]:
        self.state, self.buf = "skip", []
        return [("ERR", kind)]

    def feed(self, b: int, ok: bool = True) -> List[Tuple]:
        if self.state == "skip":
            return []
        if self.state == "hunt":
            if not ok:
                return []
            if b in (SC_ACK, SC_NACK):
                return [("SC", b)]
            if b in (START_FIXED, START_VAR):
                self.state, self.buf = ("fixed" if b == START_FIXED else "var"), []
            return []
        if not ok:
            return self._err("PARITY")
        buf = self.buf
        buf.append(b)
        if self.state == "var" and len(buf) <= 3:
            n = buf[0]
            if len(buf) == 1 and not 3 <= n <= 3 + self.max_ud:
                return self._err("LENGTH")
            if len(buf) == 2 and b != n:
                return self._err("LENGTH")
            if len(buf) == 3 and b != START_VAR:
                return self._err("LENGTH")
            return []
        body_len = 1 + ADDR_LEN if self.state == "fixed" else buf[0]
        skip = 0 if self.state == "fixed" else 3
        body = buf[skip:skip + body_len]
        if len(buf) == skip + body_len + 1:
            if b != checksum(body):
                return self._err("CHECKSUM")
            return []
        if len(buf) == skip + body_len + 2:
            kind = self.state
            self.gap()
            if b != STOP:
                return self._err("STOP")
            c, addr = body[0], body[1] | (body[2] << 8)
            if kind == "fixed":
                return [("FIXED", c, addr)]
            return [("VAR", c, addr, body[3:])]
        return []


def parse(stream: Iterable[int]) -> List[Tuple]:
    p = Parser()
    out: List[Tuple] = []
    for b in stream:
        out += p.feed(b)
    return out


class Secondary:
    """The secondary (outstation) rules, unbalanced mode, after lib60870's
    ``link_layer.c`` (``checkFCB``, the RESET REMOTE LINK and REQ UD1/UD2
    cases), for good frames from a primary (PRM 1) to ``addr``; the
    function alone decides (a fixed frame has no user data, a variable
    frame's user data go with any function):

    - RESET OF REMOTE LINK: ACK; the FCB expected next is 1 (as at start);
    - REQUEST STATUS OF LINK: STATUS OF LINK;
    - USER DATA, NO REPLY: delivered, no answer;
    - USER DATA, CONFIRM EXPECTED, REQUEST CLASS 1 or CLASS 2 DATA, with
      FCV: when the FCB is the one expected, it toggles and the frame is
      answered: ACK and the data delivered, or, for a class request, the
      first ASDU of ``queue`` as USER DATA, or NACK (REQUESTED DATA NOT
      AVAILABLE) when the queue is empty; when the FCB is not the one
      expected, the frame is a repeat: the last reply again, nothing
      delivered (no answer if there has been no reply yet);
    - anything else (other functions, FCV 0 on the three above): ignored.

    The programs' reduced choices, to fit both in the 512 words: one queue
    serves both classes (the class of a request is not matched against the
    data), and ACD and DFC are always 0. "The last reply" is the last frame
    this station sent, whatever it answered: a primary repeats a frame only
    when it got no reply to it and sends nothing in between. :meth:`take`
    returns ``(reply bytes or None, delivered data or None, repeat)``."""

    def __init__(self, addr: int) -> None:
        self.addr = addr
        self.expect = 1
        self.last: Optional[List[int]] = None
        self.queue: List[List[int]] = []

    def take(self, c: int, addr: int, data: Optional[List[int]] = None):
        if addr != self.addr or not c & PRM:
            return None, None, False
        data = list(data or [])
        f, fcb, fcv = c & FUNC, 1 if c & FCB else 0, 1 if c & FCV else 0
        deliver, reply = None, None
        if f == USER_DATA_NO_REPLY:
            return None, data, False
        if f == RESET_REMOTE_LINK:
            self.expect = 1
            reply = encode_fixed(control(ACK), self.addr)
        elif f == REQUEST_STATUS:
            reply = encode_fixed(control(STATUS_OF_LINK), self.addr)
        elif f in (USER_DATA_CONFIRM, REQUEST_CLASS1, REQUEST_CLASS2) and fcv:
            if fcb != self.expect:
                return (self.last, None, True) if self.last else (None, None, False)
            self.expect ^= 1
            if f == USER_DATA_CONFIRM:
                deliver = data
                reply = encode_fixed(control(ACK), self.addr)
            elif self.queue:
                reply = encode_var(control(USER_DATA), self.addr, self.queue.pop(0))
            else:
                reply = encode_fixed(control(NACK_NO_DATA), self.addr)
        else:
            return None, None, False
        self.last = reply
        return reply, deliver, False



# ------------------------------------------------------------------ the bench
from .bench import Drive, Lines, Model, PinSpec          # noqa: E402
from .uart import UartRx, UartTx                         # noqa: E402


class Iec101Peer(Model):
    """A model IEC 101 station on two pads: it drives ``tx`` (the chip's RX)
    with 8E1 characters (9 data bits on the UART models: the byte, then
    its parity bit) and decodes ``rx`` (the chip's TX) into :class:`Parser`
    events, kept in ``events`` as ``(cycle, event)`` with the start edge of
    the character that completed it. A character is bad when its parity
    bit is wrong or its stop bit low; a silence of ``gap_bits`` bit times
    between characters ends a partial frame.

    With ``outstation`` set to an address it answers as :class:`Secondary`
    does, its first start bit ``delay_bits`` bit times after the stop bit
    of the frame's last character (the line idle); ``answers`` overrides
    the next answers in order (a list of bytes: sent instead, ``None``:
    silence, ``"rule"``: the rule's own). ``delivered`` lists the user data
    it delivered, ``repeats`` counts repeated frames, ``bad_chars`` counts
    characters with a wrong parity or stop bit."""

    def __init__(self, tx: PinSpec, rx: PinSpec, bit_clocks: float, *,
                 outstation: Optional[int] = None, answers: Optional[List] = None,
                 delay_bits: float = IDLE_BITS, gap_bits: float = 3 * CHAR_BITS) -> None:
        self.bit = float(bit_clocks)
        self.tx = UartTx(tx, bit_clocks, data_bits=9)
        self.rx = UartRx(rx, bit_clocks, data_bits=9)
        self.parser = Parser()
        self.sec = Secondary(outstation) if outstation is not None else None
        self.answers = list(answers or [])
        self.delay = delay_bits * self.bit
        self.gap = gap_bits * self.bit
        self.events: List[Tuple[int, Tuple]] = []
        self.delivered: List[List[int]] = []
        self.sent_replies: List[List[int]] = []
        self.repeats = 0
        self.bad_chars = 0
        self._seen = 0
        self._last_start: Optional[int] = None

    def send(self, data: Iterable[int], start: Optional[int] = None,
             bad: Iterable[int] = ()) -> int:
        """Queue bytes as 8E1 characters, those at the indices in ``bad``
        with the wrong parity bit; returns the first start bit's cycle."""
        data, bad = list(data), set(bad)
        first = None
        for i, b in enumerate(data):
            t = self.tx.send_frame(char9(b, i not in bad), start=start if i == 0 else None)
            first = t if first is None else first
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
            if self._last_start is not None and f.start - self._last_start > self.gap:
                self.parser.gap()
            self._last_start = f.start
            b, par = f.value & 0xFF, (f.value >> 8) & 1
            ok = not f.framing_error and par == even_parity_bit(b)
            self.bad_chars += not ok
            for ev in self.parser.feed(b, ok):
                self.events.append((f.start, ev))
                if self.sec is not None and ev[0] in ("FIXED", "VAR"):
                    self._answer(f.start, ev)

    def _answer(self, cycle: int, ev: Tuple) -> None:
        c, addr = ev[1], ev[2]
        data = ev[3] if ev[0] == "VAR" else []
        reply, got, rep = self.sec.take(c, addr, data)
        if got is not None:
            self.delivered.append(got)
        self.repeats += rep
        if addr != self.sec.addr:
            return
        if self.answers:
            pick = self.answers.pop(0)
            if pick != "rule":
                reply = pick
        if not reply:
            return
        start = int(cycle + CHAR_BITS * self.bit + self.delay)
        self.sent_replies.append(list(reply))
        self.send(reply, start=start)

    def frames(self) -> List[Tuple]:
        return [ev for _, ev in self.events]
