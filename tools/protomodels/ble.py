"""Bluetooth Low Energy (LE 1M PHY) advertising packets at baseband: the
link-layer bit stream, the CRC-24, data whitening, a line recorder with a
timing checker and a parser, and a bit source for a receiver.

Written from the specification, never from ``firmware/ble_adv_*.loom``:

* **Bluetooth Core Specification v5.4**, read 2026-12-25 in the SIG's
  HTML edition (bluetooth.com, Specification/HTML/Core-54):

  - Vol 6 Part B 1.2: fields are little-endian; the LSB is sent first;
    multi-octet fields go least significant octet first, each octet LSB
    first, except the CRC.
  - Vol 6 Part B 1.4.1, Table 1.3: the primary advertising channels are
    physical channel indices 37 (2402 MHz), 38 (2426 MHz) and 39
    (2480 MHz).
  - Vol 6 Part B 2.1.1: on the LE 1M PHY the preamble is 8 alternating
    bits whose first bit (in transmission order) equals the LSB of the
    Access Address.
  - Vol 6 Part B 2.1.2: the Access Address of advertising physical channel
    packets is 0x8E89BED6.
  - Vol 6 Part B 2.3, Figure 2.5: the 16-bit PDU header is, LSB first,
    PDU Type (4 bits), RFU (1), ChSel (1), TxAdd (1), RxAdd (1), Length
    (8 bits, the payload octets). Table 2.3: ADV_NONCONN_IND is PDU Type
    0b0010 (LE 1M only). 2.3.1.3 and Figure 2.8: its payload is AdvA (6
    octets) and AdvData (0 to 31 octets); TxAdd = 1 marks a random AdvA.
  - Vol 6 Part B 3.1.1 and Figure 3.4: CRC-24, x^24 + x^10 + x^9 + x^6 +
    x^4 + x^3 + x + 1, over the PDU in transmitted order (LSB first); the
    register is preset with 0x555555 for these PDUs (position 0 = LSB of
    the value); Figure 3.4: positions 0..23, the feedback is position 23
    xor the data bit, fed into position 0 and xored in before positions 1,
    3, 4, 6, 9 and 10. The CRC is sent from position 23 to position 0.
  - Vol 6 Part B 3.2 and Figure 3.5: whitening covers the PDU and the CRC
    (after the CRC is generated; the receiver de-whitens before checking);
    a 7-bit LFSR, x^7 + x^4 + 1; position 0 is set to 1 and positions 1..6
    to the channel index, its MSB in position 1 and its LSB in position 6.
    Figure 3.5: the output is position 6, xored with the data bit; position
    6 feeds position 0 and is xored in before position 4.
  - Vol 6 Part A 3.1: the symbol timing accuracy shall be better than
    +-50 ppm, and the zero-crossing error less than +-1/8 of a symbol
    period. Part A 1: 1 Msym/s, uncoded data at 1 Mb/s on LE 1M. Part A
    3.1: GFSK, a binary one a positive frequency deviation.
  - Vol 6 Part C 4.1: the first 64 bits of the whitening sequence of every
    channel; 4.2.1: a complete ADV_NONCONN_IND packet (AdvA
    0xC1A2A3A4A5A6, TxAdd 1, AdvData 01 02 03, channel 38), quoted in
    ``tools/tests/test_fw_ble.py``.

* The RevEng CRC catalogue (reveng.sourceforge.io, "CRC-24/BLE"): width
  24, poly 0x00065b, init 0x555555, refin and refout true, check 0xc25a56.

Out of scope: the GFSK modulator and the radio. The data pin carries the
bit stream at baseband, a 1 as a high level, as the data input of a
transmitter that does the modulation would take it; a second pin (TXEN)
is high exactly for the bits of the packet. The data pin idles low.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

from tools.protomodels.bench import Drive, Lines, Model, PinSpec, pad_of

ACCESS_ADDRESS = 0x8E89BED6                    # Part B 2.1.2
ADV_NONCONN_IND = 0b0010                       # Part B Table 2.3
CRC_POLY = 0x00065B                            # Part B 3.1.1 (x^24 implied)
CRC_INIT_ADV = 0x555555                        # Part B 3.1.1
ADV_CHANNELS = (37, 38, 39)                    # Part B Table 1.3
MAX_ADVDATA = 31                               # Part B Figure 2.8
BIT_RATE = 1e6                                 # Part A 1 (LE 1M)
RATE_TOLERANCE = 50e-6                         # Part A 3.1
EDGE_TOLERANCE = 1 / 8                         # Part A 3.1, of a symbol
IDLE_AFTER = 16         # clocks after TXEN falls the data pin may return low


def bit_clocks(clock_hz: float) -> float:
    """Clocks in one bit at ``clock_hz``."""
    return clock_hz / BIT_RATE


def octet_bits(octets: Sequence[int]) -> List[int]:
    """Bits in transmission order, each octet LSB first (Part B 1.2)."""
    return [(o >> i) & 1 for o in octets for i in range(8)]


def bits_octets(bits: Sequence[int]) -> List[int]:
    """The inverse of :func:`octet_bits` (whole octets only)."""
    return [sum(bits[8 * k + i] << i for i in range(8)) for k in range(len(bits) // 8)]


def header(pdu_type: int, length: int, txadd: int = 0, rxadd: int = 0,
           chsel: int = 0) -> List[int]:
    """The two header octets of Figure 2.5."""
    return [(pdu_type & 15) | (chsel & 1) << 5 | (txadd & 1) << 6 | (rxadd & 1) << 7,
            length & 0xFF]


def adv_nonconn_ind(adva: int, advdata: Sequence[int], txadd: int = 0) -> List[int]:
    """The PDU of an ADV_NONCONN_IND: header, AdvA (least significant octet
    first), AdvData."""
    if not 0 <= len(advdata) <= MAX_ADVDATA:
        raise ValueError("AdvData is 0 to 31 octets")
    a = [(adva >> (8 * i)) & 0xFF for i in range(6)]
    return header(ADV_NONCONN_IND, 6 + len(advdata), txadd) + a + list(advdata)


def crc24_register(bits: Sequence[int], init: int = CRC_INIT_ADV) -> int:
    """Figure 3.4's register (position i = bit i) after ``bits``."""
    reg = init
    for d in bits:
        fb = ((reg >> 23) & 1) ^ d
        reg = (reg << 1) & 0xFFFFFF
        if fb:
            reg ^= CRC_POLY
    return reg


def crc_bits(pdu: Sequence[int], init: int = CRC_INIT_ADV) -> List[int]:
    """The 24 CRC bits in transmission order: position 23 first (3.1.1)."""
    reg = crc24_register(octet_bits(pdu), init)
    return [(reg >> (23 - k)) & 1 for k in range(24)]


def reveng_crc24(data: Sequence[int]) -> int:
    """CRC-24/BLE as the RevEng catalogue states it (refin, refout): for its
    check value 0xc25a56 over b"123456789"."""
    reg = crc24_register(octet_bits(data))
    return int("".join(str((reg >> k) & 1) for k in range(24)), 2)


def whitening_bits(channel: int, n: int) -> List[int]:
    """``n`` bits of Figure 3.5's whitening sequence for ``channel``."""
    if not 0 <= channel <= 39:
        raise ValueError("channel index 0..39")
    pos = [1] + [(channel >> (5 - i)) & 1 for i in range(6)]   # positions 0..6
    out = []
    for _ in range(n):
        w = pos[6]
        out.append(w)
        pos = [w, pos[0], pos[1], pos[2], pos[3] ^ w, pos[4], pos[5]]
    return out


def whiten(bits: Sequence[int], channel: int) -> List[int]:
    """Whitening and de-whitening are the same xor (3.2)."""
    return [b ^ w for b, w in zip(bits, whitening_bits(channel, len(bits)))]


def preamble_bits(aa: int = ACCESS_ADDRESS) -> List[int]:
    """Eight alternating bits, the first equal to the AA's LSB (2.1.1)."""
    first = aa & 1
    return [first ^ (k & 1) for k in range(8)]


def aa_bits(aa: int = ACCESS_ADDRESS) -> List[int]:
    return [(aa >> k) & 1 for k in range(32)]


def packet_bits(pdu: Sequence[int], channel: int,
                aa: int = ACCESS_ADDRESS) -> List[int]:
    """The whole LE 1M packet in transmission order: preamble, AA, then the
    PDU and CRC whitened."""
    body = octet_bits(pdu) + crc_bits(pdu)
    return preamble_bits(aa) + aa_bits(aa) + whiten(body, channel)


@dataclass
class Packet:
    """A packet found in a bit stream."""

    start: int                      # index of the first AA bit
    pdu: List[int]
    crc_ok: bool
    pdu_type: int
    txadd: int
    length: int
    crc: List[int] = field(default_factory=list)   # received, transmission order


def find_aa(bits: Sequence[int], aa: int = ACCESS_ADDRESS, start: int = 0) -> int:
    """Index of the first bit of the first exact AA in ``bits``, or -1."""
    want = aa_bits(aa)
    for i in range(start, len(bits) - 31):
        if list(bits[i:i + 32]) == want:
            return i
    return -1


def parse_bits(bits: Sequence[int], channel: int,
               aa: int = ACCESS_ADDRESS) -> Optional[Packet]:
    """Find the AA, de-whiten, read the header's Length, check the CRC.
    ``None`` when there is no AA or the stream ends inside the packet."""
    i = find_aa(bits, aa)
    if i < 0:
        return None
    body = list(bits[i + 32:])
    if len(body) < 16:
        return None
    head = bits_octets(whiten(body[:16], channel))
    n = 8 * (2 + head[1]) + 24
    if len(body) < n:
        return None
    clear = whiten(body[:n], channel)
    pdu = bits_octets(clear[:-24])
    crc = clear[-24:]
    return Packet(start=i, pdu=pdu, crc_ok=crc == crc_bits(pdu),
                  pdu_type=pdu[0] & 15, txadd=(pdu[0] >> 6) & 1,
                  length=pdu[1], crc=crc)


class BitLine(Model):
    """Records a transmitter's data pin and its TXEN pin and checks them.

    A packet is one high interval of TXEN; its bit k is the data pin at
    mid-bit, ``t0 + (k + 1/2) Tb``, with ``t0`` the cycle TXEN went high."""

    def __init__(self, data: PinSpec, txen: PinSpec) -> None:
        self.data_pad = pad_of(data)
        self.en_pad = pad_of(txen)
        self.edges: List[Tuple[int, int]] = []      # data pin (cycle, level)
        self.en_edges: List[Tuple[int, int]] = []
        self.level = 0
        self.en = 0

    def observe(self, lines: Lines) -> None:
        v = lines.get(self.data_pad)
        if v != self.level:
            self.level = v
            self.edges.append((lines.cycle, v))
        e = lines.get(self.en_pad)
        if e != self.en:
            self.en = e
            self.en_edges.append((lines.cycle, e))

    def windows(self) -> List[Tuple[int, int]]:
        """``(rise, fall)`` of every completed TXEN pulse."""
        out, rise = [], None
        for c, v in self.en_edges:
            if v:
                rise = c
            elif rise is not None:
                out.append((rise, c))
                rise = None
        return out

    def level_at(self, t: float) -> int:
        level = 0
        for c, v in self.edges:
            if c > t:
                break
            level = v
        return level

    def bits(self, tb: float) -> List[List[int]]:
        """The bits of every packet, sampled at mid-bit."""
        out = []
        for rise, fall in self.windows():
            n = int(round((fall - rise) / tb))
            out.append([self.level_at(rise + (k + 0.5) * tb) for k in range(n)])
        return out

    def packets(self, tb: float, channels: Sequence[int]) -> List[Optional[Packet]]:
        return [parse_bits(b, ch) for b, ch in zip(self.bits(tb), channels)]

    def check(self, tb: float, tol_clocks: float = 1.0,
              nominal: Optional[float] = None) -> List[str]:
        """Every data edge inside a packet, and TXEN's fall, on the bit
        grid from TXEN's rise within ``tol_clocks`` (and within Part A
        3.1's 1/8 bit); the bit period ``tb`` within +-50 ppm of
        ``nominal`` (Part A 3.1); no data edge outside a packet but the
        return to idle low after it."""
        nominal = tb if nominal is None else nominal
        bad: List[str] = []
        if abs(tb / nominal - 1) > RATE_TOLERANCE:
            bad.append("bit period %.4f clocks is %.1f ppm off %.4f"
                       % (tb, (tb / nominal - 1) * 1e6, nominal))
        tol = min(tol_clocks, EDGE_TOLERANCE * nominal)
        wins = self.windows()
        for rise, fall in wins:
            k = round((fall - rise) / tb)
            if abs(fall - rise - k * tb) > tol:
                bad.append("TXEN fall at %d is %.2f clocks off the grid"
                           % (fall, fall - rise - k * tb))
        for c, v in self.edges:
            win = [w for w in wins if w[0] <= c <= w[1]]
            if not win:
                if v == 0 and any(f <= c <= f + IDLE_AFTER for _, f in wins):
                    continue                    # the return to idle low
                bad.append("data edge at %d outside a packet" % c)
                continue
            rise, fall = win[0]
            if c == fall:
                continue
            k = round((c - rise) / tb)
            if abs(c - rise - k * tb) > tol:
                bad.append("data edge at %d is %.2f clocks off the grid" % (c, c - rise - k * tb))
        return bad


class BitSource(Model):
    """Plays bits on an input pin at ``tb`` clocks a bit (with a rate error
    in ppm), starting ``delay`` cycles after :meth:`play`; idles low."""

    def __init__(self, pin: PinSpec) -> None:
        self.pad = pad_of(pin)
        self.queue: List[Tuple[float, List[int], float]] = []
        self.t0: Optional[float] = None
        self.cycle = 0
        self.level = 0

    def play(self, bits: Sequence[int], tb: float, *, ppm: float = 0.0,
             delay: int = 0) -> None:
        self.queue.append((tb * (1 + ppm * 1e-6), list(bits), delay))

    def idle(self) -> bool:
        return not self.queue

    def drive(self, drive: Drive, cycle: int) -> None:
        drive.set(self.pad, self.level)

    def observe(self, lines: Lines) -> None:
        self.cycle = c = lines.cycle + 1
        self.level = 0
        if not self.queue:
            return
        tb, bits, delay = self.queue[0]
        if self.t0 is None:
            self.t0 = c + delay
        k = int((c - self.t0) // tb) if c >= self.t0 else -1
        if k >= len(bits):
            self.queue.pop(0)
            self.t0 = None
        elif k >= 0:
            self.level = bits[k]


class Wire(Model):
    """A board wire from an output pin to an input pin."""

    def __init__(self, src: PinSpec, dst: PinSpec) -> None:
        self.src, self.dst = pad_of(src), pad_of(dst)
        self.level = 0

    def drive(self, drive: Drive, cycle: int) -> None:
        drive.set(self.dst, self.level)

    def observe(self, lines: Lines) -> None:
        self.level = lines.get(self.src)
