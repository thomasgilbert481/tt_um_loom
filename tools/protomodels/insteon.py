"""INSTEON powerline messages: reference model for the INSTEON programs.

Written from the specification, not from the firmware
(``firmware/insteon_tx.loom``, ``firmware/insteon_rx.loom``).

Sources, read 2026-12-26:

[DET] "INSTEON: The Details", Smarthome Technology, August 11, 2005
      (the free SmartLabs white paper), cited by its printed page number:

      * p.15-17: message fields, in this order: From Address (3 bytes),
        To Address (3), Message Flags (1), Command 1, Command 2, then for
        an Extended message 14 bytes of User Data, then the CRC: 10 bytes
        Standard, 24 Extended.
      * p.17-18: the flags byte: bit 7 Broadcast/NAK, bit 6 Group, bit 5
        Acknowledge (together the message type), bit 4 Extended, bits 3-2
        Hops Left, bits 1-0 Max Hops.
      * p.20 "Message Integrity Byte": a one-byte CRC "over all the bytes in
        a message beginning with the From Address", "a software-implemented
        7-bit linear-feedback shift register with taps at the two
        most-significant bits", 9 bytes for Standard and 23 for Extended.
        The paper gives no polynomial, initial value or worked example.
      * p.30-31: a Start Packet is 8 sync bits 10101010, the start code
        1001 and 12 data bits; a Body Packet is 2 sync bits 10, the start
        code 1001 and 18 data bits. A Standard message is 5 packets (84 data
        bits; "the last four data bits ... are ignored"), an Extended
        message 11 packets (192 data bits).
      * p.32: carrier 131.65 kHz; bytes most-significant byte first, bits
        most-significant bit first.
      * p.33: BPSK, 10 carrier cycles a bit; a one begins with a
        positive-going carrier cycle, a zero with a negative-going one;
        the phase reverses only where the bit value changes (NRZ); the
        transmitter makes the change gradual by "inserting 1.5 cycles of
        carrier at 1.5 times the 131.65 KHz frequency".
      * p.34: 24 bits a packet, 240 carrier cycles, 1.823 ms; "INSTEON
        packets begin 800 microseconds before a zero crossing and last
        until 1023 microseconds after the zero crossing"; one packet at
        each zero crossing.
      * p.35-36: after a Standard message the sender waits one more zero
        crossing (a timeslot of 6 crossings), after an Extended message two
        (13 crossings).
      * Only 60 Hz mains is described; no 50 Hz figure is given.

[SHP] Peter Shipley, github.com/evilpete/insteonrf, Doc/pkt_format.txt:
      the CRC as reverse-engineered from INSTEON RF packets ("not a true
      shift register"): ``r ^= b; r ^= ((r ^ (r << 1)) & 0x0F) << 4`` per
      byte from r = 0, and the worked RF packet 0B E5 3F 16 80 25 13 11 BF
      with CRC 5F. [DET] p.39 says the RF CRC is the same message integrity
      byte. RF sends the fields in another order (flags first, addresses
      low byte first); applying [SHP]'s function to the powerline byte
      order of [DET] p.15-17 is this model's reading and is UNCHECKED
      against a powerline capture (none was found).

Readings of this model where [DET] is silent:

* Message bits run on continuously across packets: packet 0 carries data
  bits 0-11, packet k >= 1 bits 12 + 18 (k - 1) onwards; the four ignored
  bits of a Standard message are sent as zeros.
* The gradual phase change occupies the first carrier period of the new
  bit: three half-cycles of two thirds of a normal half-cycle, starting
  with the level the old phase would have had. With a tick of one sixth
  of a carrier period, a normal half-cycle is 3 ticks, a changing one 2.
"""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

from tools.protomodels.bench import Drive, Lines, Model, pad_of

CARRIER_HZ = 131650.0                  # [DET] p.32
CYCLES_PER_BIT = 10                    # [DET] p.33
BITS_PER_PACKET = 24                   # [DET] p.34
TICKS_PER_CYCLE = 6                    # the programs' tick: 1/6 carrier period
TICKS_PER_BIT = TICKS_PER_CYCLE * CYCLES_PER_BIT          # 60
TICKS_PER_PACKET = TICKS_PER_BIT * BITS_PER_PACKET        # 1440
LEAD_US = 800.0                        # [DET] p.34: start before the crossing
AFTER_US = 1023.0                      # [DET] p.34: end after the crossing
LEAD_TICKS = int(round(LEAD_US * 1e-6 * CARRIER_HZ * TICKS_PER_CYCLE))   # 632
START_SYNC, BODY_SYNC = (1, 0, 1, 0, 1, 0, 1, 0), (1, 0)  # [DET] p.30
START_CODE = (1, 0, 0, 1)
START_DATA, BODY_DATA = 12, 18
STANDARD_PACKETS, EXTENDED_PACKETS = 5, 11
EXTENDED_FLAG = 0x10                   # [DET] p.17-18, flags bit 4


def tick_clocks(clock_hz: float) -> float:
    """The programs' tick at ``clock_hz``: one sixth of a carrier period."""
    return clock_hz / (CARRIER_HZ * TICKS_PER_CYCLE)


def crc(data: Sequence[int]) -> int:
    """The message integrity byte over ``data`` ([SHP]'s function)."""
    r = 0
    for b in data:
        r ^= b & 0xFF
        r ^= ((r ^ (r << 1)) & 0x0F) << 4
        r &= 0xFF
    return r


def flags(msg_type: int = 0, extended: bool = False, hops_left: int = 3,
          max_hops: int = 3) -> int:
    """A flags byte ([DET] p.17-18); ``msg_type`` is bits 7..5."""
    return (msg_type & 7) << 5 | (EXTENDED_FLAG if extended else 0) \
        | (hops_left & 3) << 2 | (max_hops & 3)


def message(frm: int, to: int, flag: int, cmd1: int, cmd2: int,
            data: Optional[Sequence[int]] = None) -> List[int]:
    """The bytes of one message with its CRC: 10 (Standard) or 24."""
    body = [frm >> 16 & 0xFF, frm >> 8 & 0xFF, frm & 0xFF,
            to >> 16 & 0xFF, to >> 8 & 0xFF, to & 0xFF, flag, cmd1, cmd2]
    if flag & EXTENDED_FLAG:
        data = list(data or [])
        assert len(data) == 14
        body += data
    return body + [crc(body)]


def is_extended(msg: Sequence[int]) -> bool:
    return bool(msg[6] & EXTENDED_FLAG)


def data_bits(msg: Sequence[int]) -> List[int]:
    """Message bits MSB first; a Standard message padded to 84 bits."""
    bits = [b >> (7 - i) & 1 for b in msg for i in range(8)]
    n = 192 if is_extended(msg) else 84
    return bits + [0] * (n - len(bits))


def packets(msg: Sequence[int]) -> List[List[int]]:
    """The 24-bit packets of one message ([DET] p.30-31)."""
    bits = data_bits(msg)
    out = [list(START_SYNC + START_CODE) + bits[:START_DATA]]
    pos = START_DATA
    while pos < len(bits):
        out.append(list(BODY_SYNC + START_CODE) + bits[pos:pos + BODY_DATA])
        pos += BODY_DATA
    assert all(len(p) == BITS_PER_PACKET for p in out)
    return out


def depacketize(pkts: Sequence[Sequence[int]]) -> Tuple[str, List[int]]:
    """Message bytes from received packets: ``("ok" | "crc" | "sync", bytes)``.
    The first packet must be a Start Packet, the rest Body Packets; the
    flags byte says how many packets and bytes the message has."""
    bits: List[int] = []
    for k, p in enumerate(pkts):
        head = START_SYNC + START_CODE if k == 0 else BODY_SYNC + START_CODE
        if tuple(p[:len(head)]) != head:
            return "sync", []
        bits += list(p[len(head):])
    nbytes = len(bits) // 8
    msg = [int("".join(map(str, bits[8 * i:8 * i + 8])), 2) for i in range(nbytes)]
    n = 24 if len(msg) > 6 and is_extended(msg) else 10
    msg = msg[:n]
    return ("ok" if crc(msg[:-1]) == msg[-1] else "crc"), msg


def packet_halves(bits: Sequence[int]) -> List[int]:
    """The carrier half-cycles of one packet, in ticks: 3 for a normal
    half-cycle, 2 for the three of a gradual phase change ([DET] p.33,
    and this model's reading of where the change sits)."""
    halves: List[int] = []
    phase = 1                        # the first bit is a sync 1
    for b in bits:
        halves += [3] * 20 if b == phase else [2, 2, 2] + [3] * 18
        phase = b
    return halves


def packet_edges(bits: Sequence[int]) -> List[Tuple[int, int]]:
    """``(tick, level)`` of every carrier edge of one packet from its start
    (tick 0, a rise: a one begins positive-going), ending low at tick 1440."""
    edges, t, level = [], 0, 1
    for h in packet_halves(bits):
        edges.append((t, level))
        t += h
        level ^= 1
    assert t == TICKS_PER_PACKET
    if edges[-1][1] == 1:
        edges.append((t, 0))
    return edges


def demodulate(edges: Sequence[Tuple[float, int]], tick: float) -> List[int]:
    """Bits of one packet from its carrier edges (cycles, level): each bit
    read from the phase of the rise nearest its middle ([DET] p.33: the
    phase of a one is the phase of the first bit)."""
    rises = [c for c, v in edges if v]
    t0, period = rises[0], TICKS_PER_CYCLE * tick
    out = []
    for k in range(BITS_PER_PACKET):
        mid = t0 + (k + 0.5) * TICKS_PER_BIT * tick
        r = min(rises, key=lambda c: abs(c - mid))
        off = ((r - t0) / period) % 1.0
        out.append(1 if off < 0.25 or off > 0.75 else 0)
    return out


def split_packets(edges: Sequence[Tuple[int, int]], quiet: float):
    """Carrier edges grouped into packets: a stretch longer than ``quiet``
    clocks with no edge ends a packet."""
    out: List[List[Tuple[int, int]]] = []
    for e in edges:
        if out and e[0] - out[-1][-1][0] <= quiet:
            out[-1].append(e)
        else:
            out.append([e])
    return out


class Demod(Model):
    """A BPSK demodulator between the TX carrier pin and the RX bit pin:
    0 while there is no carrier; at the first rise after silence it takes
    that rise as phase one and drives 1; at every later rise it drives 1 if
    the rise is within a quarter period of phase one's grid and 0 if it
    is nearer the opposite phase (a rise inside a gradual phase change
    counts for the nearer one). Silence of ``quiet`` clocks drives 0."""

    def __init__(self, tx, rx, tick: float, quiet: Optional[float] = None):
        self.tx, self.rx = pad_of(tx), pad_of(rx)
        self.period = TICKS_PER_CYCLE * float(tick)
        self.quiet = quiet if quiet is not None else 2 * self.period
        self.last, self.level, self.out, self.ref = None, 0, 0, None

    def drive(self, drive: Drive, cycle: int) -> None:
        if self.last is not None and cycle - self.last > self.quiet:
            self.out, self.ref = 0, None
        drive.set(self.rx, self.out)

    def observe(self, lines: Lines) -> None:
        v = lines.get(self.tx)
        if v == self.level:
            return
        self.level, self.last = v, lines.cycle
        if not v:
            return
        if self.ref is None:
            self.ref, self.out = lines.cycle, 1
            return
        off = ((lines.cycle - self.ref) / self.period) % 1.0
        if off < 0.25 or off > 0.75:
            self.out = 1
        elif 0.25 < off < 0.75:
            self.out = 0


class BitSender(Model):
    """A demodulator's output for given packets: packet ``k`` drives its
    24 bits, ``bit`` clocks each, from cycle ``starts[k]``; 0 otherwise."""

    def __init__(self, pin, bit: float):
        self.pad, self.bit = pad_of(pin), float(bit)
        self.sched: List[Tuple[int, Sequence[int]]] = []

    def drive(self, drive: Drive, cycle: int) -> None:
        v = 0
        for start, bits in self.sched:
            k = int((cycle - start) // self.bit)
            if cycle >= start and k < len(bits):
                v = bits[k]
                break
        drive.set(self.pad, v)
