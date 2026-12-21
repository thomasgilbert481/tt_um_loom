"""LocalTalk (LLAP over FM-0) reference models for firmware/ltalk_node.loom
and firmware/ltalk_send.loom.

Written from Apple, "Inside AppleTalk", second edition (1990), never from
the firmware or the engine. Read in the text transcription of the 1990 book
(github.com/ObsoleteMadness/Inside-AppleTalk, which gives the PDF pages of
the vintageapple.org scan; the printed page numbers were not checked):

* chapter 1, "LLAP packet" and "LLAP frame" (PDF pp. 62-77): a packet is the
  destination node ID, the source node ID, the LLAP type and 0 to 600 data
  octets; control types lapENQ 0x81, lapACK 0x82, lapRTS 0x84, lapCTS 0x85
  carry no data; the frame is 2 or more flags 0x7E, the packet, the 16-bit
  FCS, one flag and the abort sequence of 12 to 18 1s; a 0 is inserted
  after five consecutive 1s between the flags. Destination 255 is the
  broadcast ID.
* chapter 1, "Transmission dialogs": the interframe gap (IFG) is at most
  200 us, measured "from the end of the abort sequence of the previous
  frame's trailer to the end of the current frame's destination address
  byte"; dialogs are separated by an interdialog gap of at least 400 us.
  A synchronization pulse is "a transition on the link, followed by an idle
  period greater than 2 bit-times", the driver enabled "for at least 1
  bit-time".
* appendix A, "Bit encoding and decoding" (PDF p. 517): FM-0 (biphase
  space), each bit cell (nominally 4.34 us) has a transition at each end,
  and a 0 has one more at midcell; "Signal transmission and reception":
  230.4 kbit/s.
* appendix B (PDF pp. 524-545): bitTime 4.34 us, maxIFGtime 200 us,
  minIDGtime 400 us; TransmitFrame sends two opening flags, the packet, the
  FCS, the trailing flag and "12 1's"; "CRC-CCITT calculation": G(x) = x^16
  + x^12 + x^5 + 1, the dividend preset to all ones, the FCS the ones
  complement of the remainder sent x^15 first, and a good frame leaves
  0001110100001111 (x^15..x^0) at the receiver.

The FCS is CRC-16/IBM-SDLC of the RevEng catalogue (reveng.sourceforge.io,
crc-catalogue/16.htm: poly 0x1021, init 0xFFFF, refin and refout true,
xorout 0xFFFF, check 0x906E, residue 0xF0B8, which is Apple's
0001110100001111 bit-reversed). Octets go least significant bit first
(SDLC); the same is done by the open TashTalk firmware
(github.com/lampmerchant/tashtalk, firmware/one-chip.asm, SendByte at line
1043: "btfss LT_BUF,0" ... "Invert LocalTalk pin to signal a zero", a
transition every cell and a second for a 0, bit 0 first).

Not specified by the book and chosen here (marked unchecked): the line's
level with no driver on (the bench biases it to 1, a fail-safe receiver),
and a rate tolerance (none is given; the tests use +-1 %).
"""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

from tools.protomodels.bench import Drive, Lines, Model, PinSpec, pad_of
from tools.protomodels.manchester import EdgeLog

RATE = 230_400                  # bit/s (appendix A)
BIT_US = 4.34                   # appendix A, appendix B bitTime
IFG_US = 200.0                  # appendix B maxIFGtime
IDG_US = 400.0                  # appendix B minIDGtime
FLAG = 0x7E
LAP_ENQ, LAP_ACK, LAP_RTS, LAP_CTS = 0x81, 0x82, 0x84, 0x85
BROADCAST = 0xFF
CHECK_INPUT, CHECK_FCS, RESIDUE = b"123456789", 0x906E, 0xF0B8


# --------------------------------------------------------------- the FCS
def crc_ccitt(data: Sequence[int], reg: int = 0xFFFF) -> int:
    """The register after ``data``, bits LSB first (the reflected form of
    appendix B's division; 0x8408 is 0x1021 bit-reversed)."""
    for byte in data:
        reg ^= byte & 0xFF
        for _ in range(8):
            reg = (reg >> 1) ^ 0x8408 if reg & 1 else reg >> 1
    return reg


def fcs_octets(packet: Sequence[int]) -> bytes:
    """The FCS as sent: the ones complement, low octet first (x^15 first)."""
    f = crc_ccitt(packet) ^ 0xFFFF
    return bytes([f & 0xFF, f >> 8])


def frame_ok(octets: Sequence[int]) -> bool:
    """Packet and FCS leave the receiver's register at the residue."""
    return crc_ccitt(octets) == RESIDUE


# -------------------------------------------------------------- the bits
def octet_bits(data: Sequence[int]) -> List[int]:
    return [(b >> i) & 1 for b in data for i in range(8)]


def bits_octets(bits: Sequence[int]) -> bytes:
    return bytes(sum(bits[i + k] << k for k in range(8))
                 for i in range(0, len(bits) - 7, 8))


def stuff(bits: Sequence[int]) -> List[int]:
    """A 0 after every five consecutive 1s (chapter 1, "LLAP frame")."""
    out, run = [], 0
    for b in bits:
        out.append(b)
        run = run + 1 if b else 0
        if run == 5:
            out.append(0)
            run = 0
    return out


def packet(dst: int, src: int, lap_type: int, data: Sequence[int] = b"") -> bytes:
    """An LLAP packet. Data packets carry the 2-octet length field first
    (chapter 1: the low 10 bits of the data field's first two octets, most
    significant first, count the data field including themselves); give it
    in ``data``, or use :func:`data_packet`."""
    return bytes([dst & 0xFF, src & 0xFF, lap_type & 0xFF]) + bytes(data)


def data_packet(dst: int, src: int, lap_type: int, payload: Sequence[int]) -> bytes:
    n = len(payload) + 2
    return packet(dst, src, lap_type, bytes([n >> 8, n & 0xFF]) + bytes(payload))


def frame_bits(pkt: Sequence[int], *, flags: int = 2, ones: int = 12,
               bad_fcs: bool = False) -> List[int]:
    """The bits of one frame in sending order: ``flags`` opening flags, the
    stuffed packet and FCS, the closing flag and ``ones`` 1s (appendix B
    TransmitFrame sends 2 flags and 12 1s). ``bad_fcs`` flips the FCS's
    first bit."""
    fcs = bytearray(fcs_octets(pkt))
    if bad_fcs:
        fcs[0] ^= 1
    body = stuff(octet_bits(bytes(pkt) + bytes(fcs)))
    flag = octet_bits([FLAG])
    return flag * flags + body + flag + [1] * ones


def fm0(bits: Sequence[int], level: int = 1) -> List[int]:
    """Half-bit levels of FM-0 from the line at ``level``: every cell starts
    with a transition, a 0 has a second one at midcell (appendix A)."""
    out = []
    for b in bits:
        level ^= 1
        out.append(level)
        if not b:
            level ^= 1
        out.append(level)
    return out


def decode_fm0(edges: Sequence[int], bit: float) -> Tuple[List[int], List[float]]:
    """Bits from the edge cycles of one transmission (the first edge is a
    cell boundary). An edge less than 3/4 of a bit after the last boundary
    is a midcell edge: a 0. Stops at the first gap of more than 1.5 bits.
    Returns the bits and each boundary's offset from the ideal grid that
    starts at the first edge."""
    bits: List[int] = []
    offs: List[float] = [0.0]
    if not edges:
        return bits, offs
    t0 = edges[0]
    last, mid = t0, False
    for e in edges[1:]:
        d = e - last
        if d > 1.5 * bit:
            break
        if d < 0.75 * bit and not mid:
            mid = True
            continue
        bits.append(0 if mid else 1)
        mid = False
        last = e
        offs.append(e - (t0 + len(bits) * bit))
    return bits, offs


class Frame:
    """A frame found between two flags: ``octets`` packet and FCS."""

    def __init__(self, octets: bytes, whole: bool):
        self.octets, self.whole = octets, whole

    @property
    def good(self) -> bool:
        return self.whole and len(self.octets) >= 5 and frame_ok(self.octets)

    @property
    def packet(self) -> bytes:
        return self.octets[:-2]

    def __repr__(self) -> str:
        return "Frame(%s, good=%s)" % (self.octets.hex(), self.good)


def deframe(bits: Sequence[int]) -> List[Frame]:
    """Frames in a bit stream: flags delimit, a 0 after five 1s is dropped,
    seven 1s abort (chapter 1 and ISO SDLC framing)."""
    frames: List[Frame] = []
    run, cur, inside = 0, [], False
    for b in bits:
        if b:
            run += 1
            if run == 7:
                inside, cur = False, []
            continue
        if run == 6:                        # a flag ends here
            if inside and len(cur) > 1:
                data = cur[:-1]             # drop the flag's leading 0
                frames.append(Frame(bits_octets(data), len(data) % 8 == 0))
            inside, cur, run = True, [], 0
            continue
        if run == 5:                        # a stuff 0
            run = 0
            if inside:
                cur += [1] * 5
            continue
        if inside:
            cur += [1] * run + [0]
        run = 0
    return frames


# ------------------------------------------------------------ bench models
class Partner:
    """Another LocalTalk node's line driver: :meth:`send` puts bits on the
    line from the next cycle, FM-0 coded at ``bit`` clocks a bit (times
    ``1 + offset``), after a synchronization pulse if ``sync`` (driver on at
    0 for 1.5 bits, then off for 2.5: chapter 1 asks at least 1 bit-time
    on and more than 2 off), then the driver goes off. The driver starts at
    the idle level 1, so the first cell's boundary transition is a fall."""

    def __init__(self, bit: float, *, offset: float = 0.0) -> None:
        self.bit = bit * (1.0 + offset)
        self.cycle = 0
        self.points: List[Tuple[int, int, int]] = []   # (cycle, en, level)
        self.end = 0

    def send(self, bits: Sequence[int], *, sync: bool = True) -> int:
        """Schedule ``bits``; returns the cycle the driver goes off."""
        t = float(self.cycle + 1)
        pts = []
        if sync:
            pts.append((int(t), 1, 0))
            t += 1.5 * self.bit
            pts.append((int(t), 0, 1))
            t += 2.5 * self.bit
        pts.append((int(t), 1, 1))
        t += 0.5 * self.bit                 # driver on at 1 for half a bit
        for i, lvl in enumerate(fm0(bits, 1)):
            pts.append((int(t + i * self.bit / 2), 1, lvl))
        t += len(bits) * self.bit
        pts.append((int(t), 0, 1))
        self.points = pts
        self.end = int(t)
        return self.end

    @property
    def done(self) -> bool:
        return self.cycle >= self.end

    def state(self, cycle: int) -> Tuple[int, int]:
        en, lvl = 0, 1
        for c, e, v in self.points:
            if c > cycle:
                break
            en, lvl = e, v
        return en, lvl


class Bus(Model):
    """The RS-422 line between the chip and :class:`Partner`: the chip's TX
    pin through its driver while TXEN is high, the partner's driver while it
    is on, else the bias level 1 (an assumption: a fail-safe receiver). The
    receiver drives RX one cycle later. Logs the line (``line``), the chip's
    driven transmissions (``chip``: edges while TXEN is high, and ``en``,
    the TXEN edges) and every cycle both drivers were on (``collisions``)."""

    def __init__(self, partner: Optional[Partner] = None, *, tx: PinSpec = "OUT0",
                 txen: PinSpec = "OUT1", rx: PinSpec = "IN0") -> None:
        self.partner = partner
        self.tx, self.txen, self.rx = pad_of(tx), pad_of(txen), pad_of(rx)
        self.level = 1
        self.line = EdgeLog(1)
        self.chip = EdgeLog(1)
        self.en = EdgeLog(0)
        self.collisions = 0
        self._pt = 0

    def drive(self, drive: Drive, cycle: int) -> None:
        drive.set(self.rx, self.level)

    def observe(self, lines: Lines) -> None:
        c = lines.cycle
        p = self.partner
        pen, plvl = 0, 1
        if p is not None:
            p.cycle = c
            pts = p.points
            while self._pt < len(pts) and pts[self._pt][0] <= c:
                self._pt += 1
            if p.points is not getattr(self, "_seen", None):
                self._seen, self._pt = p.points, 0
                while self._pt < len(pts) and pts[self._pt][0] <= c:
                    self._pt += 1
            if self._pt:
                _, pen, plvl = pts[self._pt - 1]
        cen, ctx = lines.get(self.txen), lines.get(self.tx)
        self.en.add(c, cen)
        if cen:
            self.chip.add(c, ctx)
        if cen and pen:
            self.collisions += 1
        self.level = ctx if cen else (plvl if pen else 1)
        self.line.add(c, self.level)
