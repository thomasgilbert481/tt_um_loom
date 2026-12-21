"""SD memory card reference models: the SD bus (1 bit), card identification.

Written from the specification, not from the firmware. Sources read in this
session (SD Association, "Physical Layer Simplified Specification", version
3.01 of 2010-05-18 and version 6.00 of 2017):

* 4.2.1 to 4.2.3.1: CMD0 resets the card to the idle state; CMD8 (Table
  4-16: VHS in argument bits 11:8, 0001b = 2.7-3.6 V, a check pattern in
  bits 7:0, 10101010b recommended) is answered with R7 only when the card
  accepts the voltage; ACMD41 is CMD55 then CMD41; ACMD41's argument
  (Figure 4-3): bit 30 HCS, bits 23:0 the voltage window; R3 (Figure 4-4):
  bit 31 busy (0 while initialising), bit 30 CCS; "If HCS is set to 0, SDHC
  and SDXC Cards never return ready status"; CMD2 (ready -> ident) answers
  the CID; CMD3 (ident or stby -> stby) publishes a new RCA.
* 4.5: CRC7, G(x) = x^7 + x^3 + 1, over the 40 bits of a command or
  response before the CRC and over CID[127:8]; the examples CMD0 ->
  ...1001010 (0x4A, the frame 40 00 00 00 00 95), CMD17 (argument 0) ->
  0101010, and the response of CMD17 (00 010001 00000000000000000000100100000000)
  -> 0110011. CRC16, G(x) = x^16 + x^12 + x^5 + 1, with the example "512
  bytes with 0xFF data -> CRC16 = 0x7FA1".
* 4.6.1: a command whose CRC fails gets no response and sets COM_CRC_ERROR;
  an illegal command gets no response and sets ILLEGAL_COMMAND.
* 4.7.2 Table 4-17 (the command), 4.9 Tables 4-30 to 4-35 (R1, R2, R3, R6,
  R7), Table 4-36 (card status: 23 COM_CRC_ERROR, 22 ILLEGAL_COMMAND,
  19 ERROR, 12:9 CURRENT_STATE as the card was when it received the
  command, 5 APP_CMD), 5.1 Table 5-1 (OCR: bits 23:15 2.7 to 3.6 V, 30 CCS,
  31 busy), 5.2 Table 5-2 (CID fields, CRC7 in bits 7:1, bit 0 always 1).
* 4.4 of 6.00: during ACMD41 polling a continuous clock of 100 to 400 kHz
  (or ACMD41 at most 50 ms apart); 6.4.1.1 of 6.00: at least 74 clocks with
  CMD high before the first command; 6.6.6 of 6.00 (Figures 6-10, 6-11):
  CLK high and low at least 10 ns, card input set-up and hold 5 ns, card
  output valid at most 14 ns after the falling edge.

Checked against the RevEng CRC catalogue (read): CRC-7/MMC (width 7, poly
0x09, init 0, check 0x75) and CRC-16/XMODEM (poly 0x1021, init 0, check
0x31C3); ``tools/tests/test_fw_sdcard.py`` checks both and the 4.5 examples.

Not in the Simplified Specification: its section 4.12 ("Timings", with
N_CR, N_ID, N_CC, N_RC) is blank in both versions read. Used here:
N_CR at most 64 clocks and N_ID = 5 clocks, from Microchip's PIC32CZ
CA70/MC70 data sheet 39.14.6 (HSMCI_CMDR MAXLAT, "5-cycle" or "64-cycle max
latency") and 39.8.1 (Table 39-5, "NID cycles ==> 5 cycles"); N_CR at least
2 and N_CC, N_RC at least 8 clocks are the commonly quoted figures and are
**unchecked** (no free document stating them was read).

Counting: a command's end bit is clocked in at rise E; a response with
delay N starts with the bit clocked in at rise E + N + 1 (N clock cycles
lie between them). The card changes CMD ``delay`` clocks after a falling
edge and holds it to the next falling edge.

What is here: frame helpers (:func:`crc7`, :func:`crc16`,
:func:`command_bits`, :func:`make_cid`), :class:`SdCard` (a card on CLK and
CMD with error injection) and :class:`SdMonitor` (a bus analyser that
decodes every frame off the pads and checks the timings above). Times are
in core clocks.
"""

from __future__ import annotations

from collections import deque
from typing import Deque, Dict, List, Optional, Sequence, Tuple

from .bench import Drive, Lines, Model, PinSpec, pad_of

# Commands used in identification (4.7.4)
CMD0, CMD2, CMD3, CMD8, CMD55, ACMD41 = 0, 2, 3, 8, 55, 41
# CURRENT_STATE (Table 4-36)
IDLE, READY, IDENT, STBY = 0, 1, 2, 3
INACTIVE = -1                                   # not a CURRENT_STATE value
# Card status bits (Table 4-36)
COM_CRC_ERROR, ILLEGAL_COMMAND, ERROR, APP_CMD = 1 << 23, 1 << 22, 1 << 19, 1 << 5
# OCR (Table 5-1, Figure 4-4)
OCR_BUSY, OCR_CCS, OCR_VDD = 1 << 31, 1 << 30, 0x00FF8000
HCS = 1 << 30                                   # ACMD41 argument (Figure 4-3)
CHECK_PATTERN = 0xAA                            # 4.3.13 application note
VHS_27_36 = 0x1                                 # Table 4-16

# Timings (see the docstring for what is checked)
INIT_CLOCKS = 74                                # 6.4.1.1
NCR_MIN, NCR_MAX, NID = 2, 64, 5
NCC_MIN = NRC_MIN = 8                           # unchecked
FOD_MAX_HZ = 400e3                              # 4.4


def crc7(bits: Sequence[int]) -> int:
    """CRC7 of 4.5: remainder of M(x) * x^7 / (x^7 + x^3 + 1), first bit
    highest."""
    crc = 0
    for b in bits:
        fb = ((crc >> 6) & 1) ^ (b & 1)
        crc = (crc << 1) & 0x7F
        if fb:
            crc ^= 0x09
    return crc


def crc16(bits: Sequence[int]) -> int:
    """CRC16 of 4.5: remainder of M(x) * x^16 / (x^16 + x^12 + x^5 + 1)."""
    crc = 0
    for b in bits:
        fb = ((crc >> 15) & 1) ^ (b & 1)
        crc = (crc << 1) & 0xFFFF
        if fb:
            crc ^= 0x1021
    return crc


def to_bits(value: int, width: int) -> List[int]:
    return [(value >> (width - 1 - i)) & 1 for i in range(width)]


def from_bits(bits: Sequence[int]) -> int:
    v = 0
    for b in bits:
        v = (v << 1) | (b & 1)
    return v


def command_bits(index: int, arg: int) -> List[int]:
    """The 48 bits of a command (Table 4-17): 0, 1, index, argument, CRC7, 1."""
    head = [0, 1] + to_bits(index, 6) + to_bits(arg, 32)
    return head + to_bits(crc7(head), 7) + [1]


def response48(field6: int, content: int, crc: bool = True) -> List[int]:
    """R1, R3, R6, R7 (Tables 4-30, 4-32, 4-33, 4-34): 0, 0, six bits (the
    index, or 111111 for R3), 32 bits, CRC7 (1111111 for R3), 1."""
    head = [0, 0] + to_bits(field6, 6) + to_bits(content, 32)
    tail = to_bits(crc7(head), 7) if crc else [1] * 7
    return head + tail + [1]


def make_cid(mid: int = 0x1D, oid: str = "LM", pnm: str = "LOOM1",
             prv: int = 0x10, psn: int = 0x12345678, mdt: int = 0x1AC) -> int:
    """A 128-bit CID (Table 5-2) with its CRC7 in bits 7:1 and bit 0 = 1.
    Fixed test values; MID and OID are not real assignments."""
    v = mid
    v = (v << 16) | (ord(oid[0]) << 8) | ord(oid[1])
    for ch in pnm:
        v = (v << 8) | ord(ch)
    v = (v << 8) | prv
    v = (v << 32) | psn
    v = (v << 4)                                # reserved
    v = (v << 12) | mdt
    return (v << 8) | (crc7(to_bits(v, 120)) << 1) | 1


def response136(cid: int) -> List[int]:
    """R2 (Table 4-31): 0, 0, 111111, CID[127:1], end bit 1."""
    return [0, 0, 1, 1, 1, 1, 1, 1] + to_bits(cid >> 1, 127) + [1]


def r6_status(status: int) -> int:
    """R6's low 16 bits (Table 4-33): card status bits 23, 22, 19, 12:0."""
    return (((status >> 23) & 1) << 15 | ((status >> 22) & 1) << 14
            | ((status >> 19) & 1) << 13 | (status & 0x1FFF))


class SdCard(Model):
    """A card on CLK (any pad) and CMD (a ``uio`` pad, push-pull while it
    answers, released otherwise). It clocks a command in at each CLK rise
    (the CMD level of the cycle before the rise), checks its transmission
    bit, CRC7 and end bit, runs the identification state machine of 4.2,
    and answers ``ncr`` clocks after the end bit (``NID`` for CMD2),
    changing CMD ``delay`` clocks after each falling edge.

    ``busy_polls``: ACMD41s answered busy before ready. ``ccs``: an SDHC or
    SDXC card (never ready if the host's HCS is 0). Error injection:
    ``absent`` (never answers), ``v1`` (no answer to CMD8, as a card before
    version 2.00), ``bad_crc`` (indices whose response CRC7 gets one bit
    flipped), ``ncr`` out of 2..64 to test the host's window.
    Seen commands go to ``commands`` as ``(index, arg, ok)``.
    """

    def __init__(self, clk: PinSpec, cmd: PinSpec, *, rca: int = 0xB368,
                 cid: Optional[int] = None, ocr_vdd: int = OCR_VDD,
                 busy_polls: int = 1, ccs: bool = True, ncr: int = 2,
                 delay: int = 1, absent: bool = False, v1: bool = False,
                 bad_crc: Sequence[int] = ()) -> None:
        self.clk_pad, self.cmd_pad = pad_of(clk), pad_of(cmd)
        self.rca, self.cid = rca, make_cid() if cid is None else cid
        self.ocr_vdd, self.busy_polls, self.ccs = ocr_vdd, busy_polls, ccs
        self.ncr, self.delay = ncr, delay
        self.absent, self.v1, self.bad_crc = absent, v1, set(bad_crc)
        self.state, self.app, self.status = IDLE, False, 0
        self.polls, self.cmd8 = 0, False
        self.ready = False
        self.commands: List[Tuple[int, int, bool]] = []
        self.prev_clk, self.prev_cmd = 0, 1
        self.rises = 0
        self.bits: Optional[List[int]] = None
        self.reply: List[int] = []
        self.first = 0                              # rise that clocks reply[0]
        self.due: Deque[Tuple[int, Optional[int]]] = deque()
        self.out: Optional[int] = None

    def drive(self, drive: Drive, cycle: int) -> None:
        if self.out is not None:
            drive.set(self.cmd_pad, self.out)

    # ------------------------------------------------------------ commands
    def _r1(self, index: int, state: int, extra: int = 0) -> List[int]:
        status = self.status | (state << 9) | extra
        self.status = 0                             # reported: cleared (B, C)
        return response48(index, status)

    def _command(self, index: int, arg: int) -> Optional[List[int]]:
        """Run one command (4.2, 4.6.1); the response bits, or None."""
        app, self.app = self.app, False
        state = self.state
        if state == INACTIVE:
            return None
        if index == CMD0:
            self.state, self.ready, self.polls, self.status = IDLE, False, 0, 0
            self.cmd8 = False
            return None
        if index == CMD8 and state == IDLE and not self.v1:
            self.cmd8 = True
            vhs = (arg >> 8) & 0xF
            if vhs != VHS_27_36:
                return None                         # voltage not accepted
            return response48(CMD8, (vhs << 8) | (arg & 0xFF))
        if index == CMD55:
            self.app = True
            return self._r1(CMD55, state, APP_CMD)
        if index == ACMD41 and app and state == IDLE:
            if arg & 0xFFFFFF == 0:                 # inquiry: OCR only
                return response48(0x3F, self.ocr_vdd, crc=False)
            if not arg & self.ocr_vdd:
                self.state = INACTIVE
                return None
            self.polls += 1
            hcs_ok = not self.ccs or (arg & HCS and self.cmd8)
            if self.polls > self.busy_polls and hcs_ok:
                self.ready, self.state = True, READY
            ocr = self.ocr_vdd
            if self.ready:
                ocr |= OCR_BUSY | (OCR_CCS if self.ccs else 0)
            return response48(0x3F, ocr, crc=False)
        if index == CMD2 and state == READY:
            self.state = IDENT
            return response136(self.cid)
        if index == CMD3 and state in (IDENT, STBY):
            self.state = STBY
            status = self.status | (state << 9)
            self.status = 0
            return response48(CMD3, (self.rca << 16) | r6_status(status))
        self.status |= ILLEGAL_COMMAND
        return None

    def _received(self, bits: List[int]) -> None:
        index, arg = from_bits(bits[2:8]), from_bits(bits[8:40])
        ok = (bits[1] == 1 and bits[47] == 1
              and crc7(bits[:40]) == from_bits(bits[40:47]))
        self.commands.append((index, arg, ok))
        if not ok:
            self.status |= COM_CRC_ERROR            # 4.6.1: no response
            return
        reply = self._command(index, arg)
        if reply is None or self.absent:
            return
        if index in self.bad_crc:
            reply = list(reply)
            reply[-2] ^= 1                          # one CRC7 bit wrong
        self.reply = reply
        self.first = self.rises + (NID if index == CMD2 else self.ncr) + 1

    def _replying(self, rise: int) -> bool:
        return bool(self.reply) and rise <= self.first + len(self.reply) - 1

    def observe(self, lines: Lines) -> None:
        cyc = lines.cycle
        while self.due and self.due[0][0] <= cyc:
            self.out = self.due.popleft()[1]
        clk, cmd = lines.get(self.clk_pad), lines.get(self.cmd_pad)
        if clk and not self.prev_clk:
            self.rises += 1
            bit = self.prev_cmd
            if not self._replying(self.rises):
                if self.bits is None:
                    if bit == 0:
                        self.bits = [0]
                else:
                    self.bits.append(bit)
                    if len(self.bits) == 48:
                        bits, self.bits = self.bits, None
                        self._received(bits)
        elif not clk and self.prev_clk and self.reply:
            nxt = self.rises + 1                    # the rise after this fall
            when = cyc + max(self.delay, 1) - 1
            if self.first <= nxt < self.first + len(self.reply):
                self.due.append((when, self.reply[nxt - self.first]))
            elif nxt == self.first + len(self.reply):
                self.due.append((when, None))       # let go after the end bit
                self.reply = []
        self.prev_clk, self.prev_cmd = clk, cmd


class SdMonitor(Model):
    """A bus analyser on CLK and CMD. Every frame is decoded off the pads
    (the CMD level of the cycle before each CLK rise) into ``frames``:
    dicts with ``who`` ("host" or "card", from the transmission bit),
    ``bits``, ``setups`` (clocks CMD was stable before each rise), ``start`` and ``end`` (rise numbers), and for host frames
    ``index``, ``arg`` and ``crc_ok``. A card frame is 136 bits after CMD2,
    48 otherwise. ``violations`` lists every breach of: at least 74 rises
    with CMD high before the first command (6.4.1.1); no CMD change in the
    cycle CLK rises (5 ns set-up and hold, 6.6.6, at a clock of 20 ns or
    more); a response 2 to 64 clocks after the command (N_ID = 5 for CMD2);
    at least 8 clocks from the end of one exchange to the next command
    (N_CC, N_RC; unchecked figures); and, if ``max_hz`` is given, no CLK
    period shorter than ``clock_hz / max_hz`` clocks (fOD, 4.4)."""

    def __init__(self, clk: PinSpec, cmd: PinSpec, *, clock_hz: float = 45.45e6,
                 max_hz: Optional[float] = None) -> None:
        self.clk_pad, self.cmd_pad = pad_of(clk), pad_of(cmd)
        self.min_period = clock_hz / max_hz if max_hz else 0.0
        self.frames: List[Dict] = []
        self.violations: List[str] = []
        self.rise_cycles: List[int] = []
        self.fall_cycles: List[int] = []
        self.prev_clk, self.prev_cmd = 0, 1
        self.rises = 0
        self.high_before = 0                        # rises with CMD high, no frame yet
        self.cur: Optional[Dict] = None
        self.last_index = -1
        self.last_end = None                        # end rise of the last exchange
        self.last_change = 0                        # cycle CMD last changed

    def _bad(self, text: str) -> None:
        self.violations.append("rise %d: %s" % (self.rises, text))

    def _start(self, rise: int, setup: int) -> None:
        self.cur = {"bits": [0], "start": rise, "setups": [setup]}

    def _bit(self, bit: int) -> None:
        f = self.cur
        f["bits"].append(bit)
        if len(f["bits"]) == 2:
            f["who"] = "host" if bit else "card"
            if f["who"] == "host":
                if not self.frames and self.high_before < INIT_CLOCKS:
                    self._bad("%d clocks before the first command" % self.high_before)
                if self.last_end is not None and f["start"] - self.last_end - 1 < NCC_MIN:
                    self._bad("command %d clocks after the last exchange"
                              % (f["start"] - self.last_end - 1))
            else:
                gap = f["start"] - self.last_end - 1 if self.last_end is not None else -1
                lo, hi = (NID, NID) if self.last_index == CMD2 else (NCR_MIN, NCR_MAX)
                f["ncr"] = gap
                if not lo <= gap <= hi:
                    self._bad("response %d clocks after the command" % gap)
        want = 136 if f.get("who") == "card" and self.last_index == CMD2 else 48
        if len(f["bits"]) == want:
            f["end"] = self.rises
            b = f["bits"]
            if f["who"] == "host":
                f["index"], f["arg"] = from_bits(b[2:8]), from_bits(b[8:40])
                f["crc_ok"] = crc7(b[:40]) == from_bits(b[40:47]) and b[47] == 1
                self.last_index = f["index"]
            self.frames.append(f)
            self.last_end, self.cur = self.rises, None

    def observe(self, lines: Lines) -> None:
        clk, cmd = lines.get(self.clk_pad), lines.get(self.cmd_pad)
        if clk and not self.prev_clk:
            self.rises += 1
            cyc = lines.cycle
            if self.rise_cycles and cyc - self.rise_cycles[-1] < self.min_period:
                self._bad("CLK period %d clocks" % (cyc - self.rise_cycles[-1]))
            self.rise_cycles.append(cyc)
            if cmd != self.prev_cmd:
                self._bad("CMD changed in the cycle CLK rose")
            bit = self.prev_cmd
            setup = cyc - self.last_change          # clocks CMD was stable
            if self.cur is not None:
                self.cur["setups"].append(setup)
                self._bit(bit)
            elif bit == 0:
                self._start(self.rises, setup)
            elif not self.frames:
                self.high_before += 1
        elif not clk and self.prev_clk:
            self.fall_cycles.append(lines.cycle)
        if cmd != self.prev_cmd:
            self.last_change = lines.cycle
        self.prev_clk, self.prev_cmd = clk, cmd
