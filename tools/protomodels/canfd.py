"""CAN FD frames (Bosch "CAN with Flexible Data-Rate", version 1.0), reference model.

Written from the specification, never from the firmware. Sources, read for this
module:

- Robert Bosch GmbH, "CAN with Flexible Data-Rate Specification", Version 1.0,
  17 April 2012 (the free PDF). Section 3.1.1 (page 11-12): the CAN FD base
  format control field is IDE, EDL, r0, BRS, ESI, DLC; r1 replaces RTR and is
  dominant; EDL is recessive; r0 dominant; BRS recessive switches the bit rate;
  ESI dominant for an error-active node. The DLC table (page 12): codes 0-8 are
  0-8 bytes, 9..15 are 12, 16, 20, 24, 32, 48, 64 bytes. Data bytes go MSB
  first. CRC SEQUENCE (page 13-14): CRC_17 (0x3685B, with the x^17 term) for
  up to 16 data bytes, CRC_21 (0x302899) above; the register starts at 0;
  "In CAN FD format frames, STUFF-BITS are included in the relevant bit stream
  for CRC calculation"; the relevant stream is SOF to the end of the data
  field. CRC delimiter: the transmitter sends one recessive bit; a receiver
  accepts two. Bit stuffing (section 5, page 22): five equal bits are followed
  by a complementary stuff bit from SOF to the end of the data field; in the
  CRC SEQUENCE of a CAN FD frame the stuff bits are at fixed positions, one
  before the first CRC bit "even if the last bits of the preceding field do
  not fulfill the CAN stuff condition" and one after each fourth CRC bit, each
  the inverse of the bit before it. Bit timing (section 8, page 27): the bit
  rate switches "immediately after the SAMPLE POINT" of the BRS bit and of the
  CRC delimiter, so those two bits have intermediate lengths whose sum is one
  nominal plus one data bit.
- The RevEng CRC catalogue (reveng.sourceforge.io/crc-catalogue/17plus.htm):
  CRC-17/CAN-FD poly 0x1685b init 0 check 0x04f03; CRC-21/CAN-FD poly
  0x102899 init 0 check 0x0ed841, both citing the Bosch document. The check
  values are asserted in the tests.

This is the Bosch 1.0 frame, which controllers call "non-ISO CAN FD". ISO
11898-1:2015 ("ISO CAN FD") adds a stuff-bit count before the CRC and a
non-zero CRC initial value; that standard is not free and was not read, so
none of it is modelled here.

Reading taken where the text leaves a choice (the safest on the wire): a
dynamic stuff bit that would fall right after the last data-field bit is not
sent; the fixed stuff bit before the CRC takes its place (it is the inverse of
the bit before it, so it also breaks the run).
"""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

DLC_LEN = (0, 1, 2, 3, 4, 5, 6, 7, 8, 12, 16, 20, 24, 32, 48, 64)

CRC17_POLY = 0x1685B          # without the x^17 term (Bosch: 0x3685B)
CRC21_POLY = 0x102899         # without the x^21 term (Bosch: 0x302899)


def dlc_of(n: int) -> int:
    """The smallest DLC whose length holds ``n`` bytes."""
    for code, length in enumerate(DLC_LEN):
        if length >= n:
            return code
    raise ValueError("a CAN FD frame holds at most 64 bytes")


def crc_bits(bits: Sequence[int], width: int, poly: int) -> int:
    """The Bosch section 3.2.1 shift register, initialised to 0."""
    top = 1 << (width - 1)
    mask = (1 << width) - 1
    reg = 0
    for b in bits:
        nxt = b ^ (1 if reg & top else 0)
        reg = (reg << 1) & mask
        if nxt:
            reg ^= poly
    return reg


def crc_bytes(data: bytes, width: int, poly: int) -> int:
    """MSB-first CRC of bytes (for the catalogue check values)."""
    bits = [(byte >> (7 - i)) & 1 for byte in data for i in range(8)]
    return crc_bits(bits, width, poly)


def crc_for(dlc: int) -> Tuple[int, int]:
    """(width, poly) for a frame of this DLC."""
    return (17, CRC17_POLY) if DLC_LEN[dlc] <= 16 else (21, CRC21_POLY)


def _int_bits(value: int, n: int) -> List[int]:
    return [(value >> (n - 1 - i)) & 1 for i in range(n)]


class Frame:
    """One CAN FD base-format data frame on the wire.

    ``bits`` is the physical bit sequence from SOF to the CRC delimiter
    (stuff bits included); ``brs`` and ``delim`` are the indices of the BRS
    bit and of the CRC delimiter in it. Bits ``brs + 1 .. delim - 1`` are
    the data phase (ESI to the last CRC bit) when BRS is recessive.
    """

    def __init__(self, ident: int, data: bytes, dlc: Optional[int] = None,
                 brs: int = 1, esi: int = 0, crc_flip: int = 0) -> None:
        if not 0 <= ident < 1 << 11:
            raise ValueError("base format: 11-bit identifier")
        if dlc is None:
            dlc = dlc_of(len(data))
        if DLC_LEN[dlc] != len(data):
            raise ValueError("DLC %d needs %d bytes" % (dlc, DLC_LEN[dlc]))
        self.ident, self.data, self.dlc = ident, bytes(data), dlc
        self.brs_bit, self.esi = brs, esi
        self.width, self.poly = crc_for(dlc)
        logical = ([0] + _int_bits(ident, 11) + [0, 0, 1, 0, brs, esi]
                   + _int_bits(dlc, 4)
                   + [(byte >> (7 - i)) & 1 for byte in self.data for i in range(8)])
        self.brs_logical = 16             # SOF, ID x11, r1, IDE, EDL, r0
        bits: List[int] = []
        stuff: List[int] = []
        run, rval = 0, -1
        brs_phys = -1
        for i, b in enumerate(logical):
            if i == self.brs_logical:
                brs_phys = len(bits)
            bits.append(b)
            run = run + 1 if b == rval else 1
            rval = b
            if run == 5 and i != len(logical) - 1:
                stuff.append(len(bits))
                bits.append(1 - b)
                run, rval = 1, 1 - b
        # Stuff bits are part of the CRC's bit stream (Bosch 3.2.1).
        self.crc = crc_bits(bits, self.width, self.poly) ^ crc_flip
        self.fixed: List[int] = []
        cbits = _int_bits(self.crc, self.width)
        for j, b in enumerate(cbits):
            if j % 4 == 0:
                self.fixed.append(len(bits))
                bits.append(1 - bits[-1])
            bits.append(b)
        self.delim = len(bits)
        bits.append(1)
        self.bits, self.stuff, self.brs = bits, stuff, brs_phys

    def wire(self) -> List[int]:
        """SOF to the end of EOF as the transmitter drives it (ACK slot,
        ACK delimiter and EOF recessive)."""
        return self.bits + [1] * 9

    def durations(self, nbt: int, nsp: int, dbt: int, dsp: int) -> List[int]:
        """Length of each bit of :meth:`wire` in time units: ``nbt``/``dbt``
        the nominal and data bit, ``nsp``/``dsp`` their sample points from
        the bit start (Bosch section 8: the switch is right after the sample
        point, so BRS is ``nsp + dbt - dsp`` and the CRC delimiter ``dsp +
        nbt - nsp``)."""
        out = []
        for i in range(len(self.wire())):
            if not self.brs_bit:
                out.append(nbt)
            elif i < self.brs or i > self.delim:
                out.append(nbt)
            elif i == self.brs:
                out.append(nsp + dbt - dsp)
            elif i == self.delim:
                out.append(dsp + nbt - nsp)
            else:
                out.append(dbt)
        return out


class Decoded:
    """What a receiver makes of a bit sequence (see :func:`decode`)."""

    def __init__(self) -> None:
        self.ident = self.dlc = -1
        self.edl = self.brs = self.esi = -1
        self.data = b""
        self.crc_rx = self.crc_calc = -1
        self.stuff_error = False      # six equal bits in the dynamic part
        self.fixed_error = False      # a fixed stuff bit equal to its predecessor
        self.form_error = False       # a dominant CRC delimiter
        self.delim = -1               # index of the CRC delimiter in the input
        self.brs_index = -1

    @property
    def crc_ok(self) -> bool:
        return self.crc_rx == self.crc_calc and self.crc_rx >= 0

    @property
    def ok(self) -> bool:
        return (self.crc_ok and not self.stuff_error and not self.fixed_error
                and not self.form_error)


def decode(bits: Sequence[int]) -> Decoded:
    """Decode a CAN FD base frame from its physical bits, SOF first: destuff,
    take the fields, check the fixed stuff bits, the CRC and the delimiter.
    Written as a receiver would (Bosch sections 3.1.1, 3.2.1 and 5), separate
    from :class:`Frame`'s transmitter so each checks the other."""
    d = Decoded()
    pos = 0
    run, rval = 0, -1
    crcstream: List[int] = []
    logical: List[int] = []

    def take() -> int:
        nonlocal pos, run, rval
        b = bits[pos]
        pos += 1
        crcstream.append(b)
        if run == 5:                       # this one is a stuff bit
            if b == rval:
                d.stuff_error = True
            run, rval = 1, b
            return take()
        run = run + 1 if b == rval else 1
        rval = b
        logical.append(b)
        return b

    def field(n: int) -> int:
        v = 0
        for _ in range(n):
            v = (v << 1) | take()
        return v

    try:
        field(1)                                         # SOF
        d.ident = field(11)
        field(2)                                         # r1, IDE
        d.edl = field(1)
        field(1)                                         # r0
        d.brs_index = pos
        d.brs = field(1)
        d.esi = field(1)
        d.dlc = field(4)
        d.data = bytes(field(8) for _ in range(DLC_LEN[d.dlc]))
        if d.stuff_error:
            return d
        width, poly = crc_for(d.dlc)
        d.crc_calc = crc_bits(crcstream, width, poly)
        crc = 0
        prev = bits[pos - 1]
        for j in range(width):
            if j % 4 == 0:
                if bits[pos] == prev:
                    d.fixed_error = True
                pos += 1
            prev = bits[pos]
            crc = (crc << 1) | prev
            pos += 1
        d.crc_rx = crc
        d.delim = pos
        d.form_error = bits[pos] != 1
    except IndexError:
        d.form_error = True
    return d


# ----------------------------------------------------------- bench models
from tools.protomodels.bench import Model   # noqa: E402  (pin models below)


class Bus(Model):
    """The CAN bus seen through a transceiver: RX = TX (one clock later, a
    registered loop) AND an acknowledging receiver. When ``frame`` and the
    bit timing are given and ``ack`` is set, the receiver drives the ACK
    slot dominant for one nominal bit from where the spec puts it after the
    SOF edge it saw on TX (Bosch 3.1.1: a receiver sends its ACK after the
    first CRC delimiter bit). It also logs every TX edge ``(cycle, level)``."""

    def __init__(self, tx_pad, rx_pad, frame: Optional[Frame] = None,
                 timing: Optional[Tuple[int, int, int, int]] = None,
                 tick: float = 1.0, ack: bool = True) -> None:
        self.tx_pad, self.rx_pad = tx_pad, rx_pad
        self.frame, self.timing, self.tick, self.ack = frame, timing, tick, ack
        self.tx = 1
        self.armed = False            # TX resets low; edges count once it is high
        self.edges: List[Tuple[int, int]] = []
        self.window: Optional[Tuple[float, float]] = None

    def drive(self, drive, cycle: int) -> None:
        level = self.tx if self.armed else 1
        if self.window and self.window[0] <= cycle < self.window[1]:
            level = 0
        drive.set(self.rx_pad, level)

    def observe(self, lines) -> None:
        tx = lines.get(self.tx_pad)
        if not self.armed:
            self.armed = tx == 1
            return
        if tx != self.tx:
            self.edges.append((lines.cycle, tx))
            if (tx == 0 and self.window is None and self.ack
                    and self.frame is not None and self.timing is not None):
                dur = self.frame.durations(*self.timing)
                start = lines.cycle + sum(dur[:self.frame.delim + 1]) * self.tick
                self.window = (start, start + self.timing[0] * self.tick)
            self.tx = tx


def sample(edges: Sequence[Tuple[int, int]], durations: Sequence[float],
           sp: Sequence[float]) -> List[int]:
    """The TX level at each bit's sample point, timed from the first edge
    (SOF): bit ``i`` starts at ``sum(durations[:i])`` and is read ``sp[i]``
    into it."""
    t0 = edges[0][0]
    out, start, k = [], 0.0, 0
    level = 1
    for d, s in zip(durations, sp):
        at = t0 + start + s
        while k < len(edges) and edges[k][0] <= at:
            level = edges[k][1]
            k += 1
        out.append(level)
        start += d
    return out


def ideal_edges(frame: Frame, timing, tick: float) -> List[Tuple[float, int]]:
    """Where the spec puts each TX edge, in clocks after SOF: ``(time,
    level)`` for every change of :meth:`Frame.wire`."""
    dur = frame.durations(*timing)
    out, t, prev = [], 0.0, 1
    for b, d in zip(frame.wire(), dur):
        if b != prev:
            out.append((t * tick, b))
            prev = b
        t += d
    return out
