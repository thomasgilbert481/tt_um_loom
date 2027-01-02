"""OSDP (Open Supervised Device Protocol) reference model: packets, CRC, SQN.

OSDP carries access-control traffic between a control panel (CP) and its
peripheral devices (PD, card readers) on a half-duplex RS-485 bus. It is
SIA's standard, also IEC 60839-11-5. The SIA specification is sold, not
free, and no version of it was read for this model. Everything here comes
from the open implementation LibOSDP (Apache-2.0,
github.com/goToMain/libosdp, master 862e6b9, read 2027-01-01), which states
that it follows OSDP v2.2 and quotes the specification in its protocol
pages. Figures found only there are marked "libosdp" below, and the one
behaviour that is only LibOSDP's (silence on a bad CRC) is said to be.

Sources, by file:

* ``doc/pages/protocol/introduction.md``: 8 data bits, 1 stop bit, no
  parity, at 9600, 19200, 38400, 57600, 115200 or 230400 baud; only the CP
  starts a message; a transmitter leaves at least two character times of
  idle line before it drives the bus; the PD replies to each addressed
  message within 200 ms, typically in under 3 ms (REPLY_DELAY); a receiver
  aborts a message on an inter-character timeout, nominally 20 ms, and
  resynchronises on SOM.
* ``doc/pages/protocol/packet-structure.md``: an optional mark byte 0xFF
  before the packet (not part of it); SOM 0x53; ADDR 0x00..0x7E, 0x7F the
  broadcast, bit 7 set in a PD's reply; LEN, low byte first; CTRL with the
  SQN in bits 1:0, bit 2 set for a 16-bit CRC (clear: an 8-bit checksum)
  and bit 3 for a security block; the command or reply code, its data;
  the CRC, low byte first (or the one checksum byte).
* ``src/osdp_phy.c``: ``osdp_phy_finalize_packet`` (LEN counts the whole
  packet from SOM through the check bytes, not the mark byte),
  ``osdp_compute_checksum`` (the two's complement of the byte sum),
  ``phy_get_next_seq_number`` (SQN runs 1, 2, 3, 1, ...; 0 restarts),
  ``phy_check_packet`` (a PD that sees the SQN of its last command again
  resends its last reply; another unexpected SQN gets NAK code 4).
* ``src/osdp_common.c`` ``osdp_compute_crc16``: ``crc16_itu_t(0x1D0F, ...)``,
  which c-utils ``src/crc16.c`` computes MSB first with the polynomial
  0x1021. That is the RevEng catalogue's CRC-16/SPI-FUJITSU (alias
  CRC-16/AUG-CCITT): width 16, poly 0x1021, init 0x1D0F, not reflected,
  xorout 0, check 0xE5CC (reveng.sourceforge.io/crc-catalogue/16.htm).
* ``src/osdp_pd.c``: ``osdp_pd_update`` resets and sends nothing on a bad
  CRC (libosdp's behaviour); an unknown command gets NAK with code 3
  (``OSDP_PD_NAK_CMD_UNKNOWN``, include/osdp.h); osdp_PDID is 12 bytes
  (vendor code 3 bytes LE, model, version, serial 4 bytes LE, firmware 3
  bytes); osdp_RAW is reader number, format, bit count (2 bytes LE), data.
  ``CMD_ID_DATA_LEN`` 1, ``CMD_LED_DATA_LEN`` 14 (osdp_common.h).
* ``src/osdp_cp.c``: a retry repeats the command with its original SQN.
* Vectors, ``tests/unit-tests/test-cp-phy.c``: osdp_ID to address 0x65,
  ``53 65 09 00 04 61 00 D9 7A`` (line 159); osdp_POLL with a CRC,
  ``53 65 08 00 04 60 60 90`` (line 930), with a checksum
  ``53 65 07 00 00 60 E1``; ACK and NAK replies with checksums,
  ``53 E5 07 00 01 40 80`` and ``53 E5 07 00 01 41 7F`` (line 727).
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

MARK = 0xFF
SOM = 0x53
BROADCAST = 0x7F
REPLY_BIT = 0x80
CTRL_SQN = 0x03
CTRL_CRC = 0x04
CTRL_SCB = 0x08

# Command and reply codes (osdp_common.h).
POLL, ID, CAP, LED = 0x60, 0x61, 0x62, 0x69
ACK, NAK, PDID, PDCAP, RAW, BUSY = 0x40, 0x41, 0x45, 0x46, 0x50, 0x79
# NAK codes (include/osdp.h, enum osdp_pd_nak_code_e).
NAK_MSG_CHK, NAK_CMD_LEN, NAK_CMD_UNKNOWN, NAK_SEQ_NUM, NAK_SC_UNSUP = 1, 2, 3, 4, 5
# Card formats of osdp_RAW (include/osdp.h).
FMT_UNSPECIFIED, FMT_WIEGAND = 0, 1

CRC_POLY, CRC_INIT, CRC_CHECK = 0x1021, 0x1D0F, 0xE5CC
BAUDS = (9600, 19200, 38400, 57600, 115200, 230400)
CHAR_BITS = 10                      # start, 8 data, stop
TURNAROUND_CHARS = 2                # idle line before a transmitter drives
REPLY_MAX_MS = 200.0
REPLY_TYPICAL_MS = 3.0
INTERCHAR_MS = 20.0
ID_LEN, LED_LEN = 1, 14


def crc16(data: Sequence[int], init: int = CRC_INIT) -> int:
    """CRC-16/SPI-FUJITSU, bit by bit, MSB first (the catalogue's definition)."""
    crc = init
    for byte in data:
        crc ^= (byte & 0xFF) << 8
        for _ in range(8):
            crc = ((crc << 1) ^ CRC_POLY) if crc & 0x8000 else (crc << 1)
            crc &= 0xFFFF
    return crc


def checksum(data: Sequence[int]) -> int:
    """The 8-bit checksum: the two's complement of the byte sum."""
    return (-sum(data)) & 0xFF


def build(addr: int, sqn: int, code: int, data: Sequence[int] = (), *,
          use_crc: bool = True, reply: bool = False, scb: bool = False) -> List[int]:
    """One packet, SOM through the check bytes (no mark byte)."""
    body = [SOM, (addr & 0x7F) | (REPLY_BIT if reply else 0), 0, 0,
            (sqn & CTRL_SQN) | (CTRL_CRC if use_crc else 0) | (CTRL_SCB if scb else 0),
            code] + [d & 0xFF for d in data]
    n = len(body) + (2 if use_crc else 1)
    body[2], body[3] = n & 0xFF, n >> 8
    if use_crc:
        c = crc16(body)
        return body + [c & 0xFF, c >> 8]
    return body + [checksum(body)]


def check_ok(packet: Sequence[int]) -> bool:
    """LEN matches and the CRC or checksum the CTRL byte names is right."""
    if len(packet) < 7 or packet[0] != SOM:
        return False
    if packet[2] | (packet[3] << 8) != len(packet):
        return False
    if packet[4] & CTRL_CRC:
        c = crc16(packet[:-2])
        return packet[-2] == (c & 0xFF) and packet[-1] == (c >> 8)
    return checksum(packet[:-1]) == packet[-1]


def parse(packet: Sequence[int]) -> Tuple[int, int, int, List[int]]:
    """``(addr, sqn, code, data)`` of a packet whose check is good."""
    assert check_ok(packet), packet
    tail = 2 if packet[4] & CTRL_CRC else 1
    return packet[1], packet[4] & CTRL_SQN, packet[5], list(packet[6:len(packet) - tail])


def next_sqn(sqn: int) -> int:
    """The SQN after ``sqn``: 1, 2, 3, 1, ... (0 is only the restart)."""
    return 1 if sqn >= 3 else sqn + 1


def bad_crc(packet: Sequence[int]) -> List[int]:
    out = list(packet)
    out[-1] ^= 0x01
    return out


# --------------------------------------------------------------- devices
def pdid_data(vendor: int, model: int, version: int, serial: int, firmware: int) -> List[int]:
    """osdp_PDID's 12 bytes (osdp_pd.c, REPLY_PDID): vendor code 3 bytes LE,
    model, version, serial number 4 bytes LE, firmware version 3 bytes BE."""
    return ([(vendor >> (8 * i)) & 0xFF for i in range(3)] + [model & 0xFF, version & 0xFF]
            + [(serial >> (8 * i)) & 0xFF for i in range(4)]
            + [(firmware >> (8 * i)) & 0xFF for i in (2, 1, 0)])


def raw_data(bits: int, card: Sequence[int], fmt: int = FMT_WIEGAND, reader: int = 0) -> List[int]:
    """osdp_RAW's data (osdp_pd.c, REPLY_RAW): reader, format, bit count LE,
    then ceil(bits / 8) bytes of the card, first bit in bit 7 of the first."""
    n = (bits + 7) // 8
    assert len(card) == n
    return [reader & 0xFF, fmt & 0xFF, bits & 0xFF, bits >> 8] + [c & 0xFF for c in card]


class ReferencePD:
    """What a PD at ``address`` answers, command by command.

    ``handle(packet)`` returns the reply packet, or None for silence. The
    rules, with their sources (module docstring): a packet whose check
    fails is not answered (libosdp); a packet for another address is not
    answered; the broadcast address is answered with the PD's own address;
    SQN 0 restarts the sequence; a repeat of the last command's SQN gets
    the last reply again, unchanged; any other SQN but the next gets NAK 4;
    a security block gets NAK 5 (this PD has no secure channel); osdp_POLL
    gets osdp_RAW if a card is queued, else osdp_ACK; osdp_ID gets
    osdp_PDID; osdp_LED gets osdp_ACK; anything else NAK 3. ``length_naks``
    adds NAK 2 for a POLL with data, an ID without exactly one byte, or an
    LED that is not whole 14-byte records (libosdp ``pd_decode_command``).
    A reply uses the check (CRC or checksum) of the command it answers.
    At power-up, and after a NAK 4, the PD takes only SQN 0 (a restart):
    that is this model's reading (the specification was not read; LibOSDP
    NAKs the SQN and leaves its own count alone), the safe one on the wire.

    The flags turn off what a small PD may leave out, each then silence:
    ``broadcast`` (answer 0x7F), ``checksum`` (answer checksum mode),
    ``scb_nak`` (NAK 5 for a security block rather than silence) and
    ``length_naks``.
    """

    def __init__(self, address: int, pdid: Sequence[int], *, length_naks: bool = True,
                 broadcast: bool = True, checksum: bool = True, scb_nak: bool = True) -> None:
        self.address = address
        self.pdid = list(pdid)
        self.length_naks = length_naks
        self.broadcast = broadcast
        self.checksum = checksum
        self.scb_nak = scb_nak
        self.cards: List[List[int]] = []        # queued osdp_RAW data
        self.last_sqn: Optional[int] = None
        self.last_reply: Optional[List[int]] = None
        self.leds: List[List[int]] = []         # the LED records received

    def handle(self, packet: Sequence[int]) -> Optional[List[int]]:
        if not check_ok(packet):
            return None
        addr, ctrl, code = packet[1], packet[4], packet[5]
        if addr != self.address and not (self.broadcast and addr == BROADCAST):
            return None
        use_crc = bool(ctrl & CTRL_CRC)
        if (not use_crc and not self.checksum) or (ctrl & CTRL_SCB and not self.scb_nak):
            return None
        data = list(packet[6:len(packet) - (2 if use_crc else 1)])
        sqn = ctrl & CTRL_SQN

        def reply(rcode, rdata=()):
            return build(self.address, sqn, rcode, rdata, use_crc=use_crc, reply=True)

        if sqn == 0:
            self.last_sqn, self.last_reply = None, None
        elif self.last_reply is not None and sqn == self.last_sqn:
            return list(self.last_reply)
        elif self.last_sqn is None or sqn != next_sqn(self.last_sqn):
            self.last_sqn, self.last_reply = None, None
            return reply(NAK, [NAK_SEQ_NUM])
        if ctrl & CTRL_SCB:
            out = reply(NAK, [NAK_SC_UNSUP])
        elif code == POLL and not (self.length_naks and data):
            out = reply(RAW, self.cards.pop(0)) if self.cards else reply(ACK)
        elif code == ID and not (self.length_naks and len(data) != ID_LEN):
            out = reply(PDID, self.pdid)
        elif code == LED and not (self.length_naks and (not data or len(data) % LED_LEN)):
            self.leds.append(data)
            out = reply(ACK)
        elif code in (POLL, ID, LED):
            out = reply(NAK, [NAK_CMD_LEN])
        else:
            out = reply(NAK, [NAK_CMD_UNKNOWN])
        self.last_sqn, self.last_reply = sqn, out
        return list(out)


# ------------------------------------------------------------ line models
import dataclasses                                          # noqa: E402
from collections import deque                               # noqa: E402

from tools.protomodels.bench import Drive, Lines, Model, PinSpec, pad_of   # noqa: E402


def bit_clocks(baud: float, clock_hz: float = 45.45e6) -> float:
    return clock_hz / baud


def char_levels(value: int) -> List[int]:
    """One 8N1 character: start 0, eight data bits LSB first, stop 1."""
    return [0] + [(value >> i) & 1 for i in range(8)] + [1]


class UartTx(Model):
    """Drives 8N1 characters onto a pad (a model CP or PD on a chip input).

    :meth:`send` queues bytes back to back from ``start`` (or as soon as the
    line is free) and returns the cycle of the first start bit. ``bad_stop``
    lists character indices whose stop bit is sent low.
    """

    def __init__(self, pin: Optional[PinSpec], bit: float) -> None:
        self.pad = None if pin is None else pad_of(pin)
        self.bit = bit
        self.level = 1
        self.now = 0
        self._changes: deque = deque()
        self._free_at = 0.0

    def send(self, data: Sequence[int], *, start: Optional[float] = None,
             bad_stop: Sequence[int] = ()) -> int:
        t = max(self._free_at, float(self.now + 2))
        if start is not None:
            t = max(t, float(start))
        t0 = t
        for i, value in enumerate(data):
            levels = char_levels(value)
            if i in bad_stop:
                levels[-1] = 0
            for k, level in enumerate(levels):
                self._changes.append((int(round(t + k * self.bit)), level))
            t += CHAR_BITS * self.bit
            self._changes.append((int(round(t)), 1))
        self._free_at = t
        return int(round(t0))

    @property
    def busy(self) -> bool:
        return bool(self._changes)

    @property
    def free_at(self) -> int:
        return int(round(self._free_at))

    def drive(self, drive: Drive, cycle: int) -> None:
        self.now = cycle
        while self._changes and self._changes[0][0] <= cycle:
            self.level = self._changes.popleft()[1]
        if self.pad is not None:
            drive.set(self.pad, self.level)


@dataclasses.dataclass
class Char:
    value: int
    start: int                      # cycle the start bit was first seen low
    end: float                      # start + 10 bits: the stop bit's end
    levels: List[int]
    edges: List[int]

    @property
    def stop_ok(self) -> bool:
        return self.levels[-1] == 1


class UartRx(Model):
    """Decodes and times the 8N1 characters on a pad or on a bus, and the
    driver enable on a second pad. A character starts at the first cycle
    the line is seen low after being high; its ten bits are sampled at
    their middles with the nominal ``bit``."""

    def __init__(self, pin: Optional[PinSpec] = None, bit: float = 1.0, *,
                 bus=None, de: Optional[PinSpec] = None) -> None:
        if (pin is None) == (bus is None):
            raise ValueError("give a pin or a bus")
        self.pad = None if pin is None else pad_of(pin)
        self.bus = bus
        self.de_pad = None if de is None else pad_of(de)
        self.bit = bit
        self.chars: List[Char] = []
        self.de_edges: List[Tuple[int, int]] = []
        self._prev = 1
        self._de = 0
        self._cur: Optional[Char] = None

    def observe(self, lines: Lines) -> None:
        c = lines.cycle
        level = self.bus.level if self.bus is not None else lines.get(self.pad)
        if self.de_pad is not None:
            d = lines.get(self.de_pad)
            if d != self._de:
                self.de_edges.append((c, d))
                self._de = d
        cur = self._cur
        if cur is None:
            if level == 0 and self._prev == 1:
                self._cur = Char(0, c, c + CHAR_BITS * self.bit, [], [c])
        else:
            if level != self._prev:
                cur.edges.append(c)
            k = len(cur.levels)
            if c >= cur.start + (k + 0.5) * self.bit:
                cur.levels.append(level)
                if len(cur.levels) == CHAR_BITS:
                    cur.value = sum(b << i for i, b in enumerate(cur.levels[1:9]))
                    self.chars.append(cur)
                    self._cur = None
        self._prev = level

    def packets(self, since: int = 0) -> List[List[Char]]:
        """The characters from ``since`` on, cut into packets by SOM and LEN
        (the framing a receiver uses: bytes before a SOM, such as the mark
        byte, are skipped)."""
        out: List[List[Char]] = []
        cur: List[Char] = []
        for ch in (c for c in self.chars if c.start >= since):
            if not cur and ch.value != SOM:
                continue
            cur.append(ch)
            if len(cur) >= 4 and len(cur) == (cur[2].value | (cur[3].value << 8)):
                out.append(cur)
                cur = []
        return out

    def edge_errors(self, chars: Sequence[Char], tol: float) -> List[str]:
        """Stop bits low, edges more than ``tol`` clocks off a bit boundary,
        and gaps between characters (this transmitter sends back to back)."""
        bad = []
        for i, ch in enumerate(chars):
            if not ch.stop_ok:
                bad.append("char %d: stop bit low" % i)
            for e in ch.edges:
                off = (e - ch.start) / self.bit
                if abs(off - round(off)) * self.bit > tol:
                    bad.append("char %d: edge at +%d" % (i, e - ch.start))
            if i and abs(ch.start - chars[i - 1].end) > tol:
                bad.append("char %d: gap of %.0f clocks" % (i, ch.start - chars[i - 1].end))
        return bad

    def de_window(self, chars: Sequence[Char]) -> Tuple[Optional[int], Optional[int]]:
        """``(rise, fall)``: the DE edges around a packet."""
        on = [c for c, d in self.de_edges if d == 1 and c <= chars[0].start]
        off = [c for c, d in self.de_edges if d == 0 and c > chars[0].start]
        return (on[-1] if on else None), (off[0] if off else None)


class ModelPD(Model):
    """A model PD on a CP's pins: a :class:`UartRx` on the CP's TX (or on a
    bus), a :class:`ReferencePD`, and a :class:`UartTx` that answers on the
    CP's RX ``delay`` clocks after the command's last stop bit (at least
    the two idle characters of the introduction's Timing section).
    ``silent`` is how many of the next replies to drop; ``corrupt`` how
    many to send with a bad CRC. ``commands`` keeps every packet seen."""

    def __init__(self, rx_pin: Optional[PinSpec], tx_pin: Optional[PinSpec], bit: float,
                 pd: ReferencePD, *, delay: Optional[float] = None, bus=None) -> None:
        self.rx = UartRx(rx_pin, bit, bus=bus) if bus is not None else UartRx(rx_pin, bit)
        self.tx = UartTx(tx_pin, bit)
        self.pd = pd
        self.delay = TURNAROUND_CHARS * CHAR_BITS * bit if delay is None else delay
        self.silent = 0
        self.corrupt = 0
        self.commands: List[Tuple[int, List[int]]] = []   # (end cycle, packet)
        self.replies: List[Tuple[int, List[int]]] = []    # (start cycle, packet)
        self._done = 0

    def drive(self, drive: Drive, cycle: int) -> None:
        self.tx.drive(drive, cycle)

    def observe(self, lines: Lines) -> None:
        self.rx.observe(lines)
        pkts = self.rx.packets()
        if len(pkts) == self._done:
            return
        chars = pkts[self._done]
        self._done += 1
        packet = [c.value for c in chars]
        self.commands.append((int(chars[-1].end), packet))
        if not all(c.stop_ok for c in chars):
            return
        out = self.pd.handle(packet)
        if out is None:
            return
        if self.silent:
            self.silent -= 1
            return
        if self.corrupt:
            self.corrupt -= 1
            out = bad_crc(out)
        start = self.tx.send(out, start=chars[-1].end + self.delay)
        self.replies.append((start, out))
