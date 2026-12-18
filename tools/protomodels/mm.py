"""Maerklin-Motorola (MM1/MM2) track format: encoder, pin player and receiver.

Written from the sources below, never from the Loom firmware
(``firmware/mm_central.loom``, ``firmware/mm_decoder.loom``).

Sources, and what each settles:

* Laserlicht, ``MaerklinMotorola`` Arduino library, file
  ``MaerklinMotorola.cpp`` (BSD-2, commit 6e7eab1 of
  github.com/Laserlicht/MaerklinMotorola), an open decoder:
  - lines 49-50: a bit is a high pulse then a low; it is a 1 when the high
    part is longer than half the bit period, else a 0;
  - lines 58-95: a trit is two bits: 00 = 0, 11 = 1, 10 = open (value 2);
    01 never occurs in the first five trits (an invalid packet) and occurs
    only in MM2's last four;
  - line 102: the address is trits 0..3, least significant first:
    ``T3 * 27 + T2 * 9 + T1 * 3 + T0``;
  - line 105: trit 4 is the function (1 = on);
  - lines 107-110: the speed is the first bit of trits 5..8, least
    significant first (bits 10, 12, 14, 16); 0 = stop, 1 = change of
    direction (MM1), s = speed step s - 1;
  - lines 111-155: MM2 carries direction and functions in the second bits
    (``B17 + 2 B15 + 4 B13 + 8 B11``): 4 or 5 forward, 10 or 11 backward;
  - line 100: a bit period under 150 us is an accessory packet, else a
    locomotive packet;
  - lines 198 and 219: a low longer than 500 us separates packets (the
    receiver resynchronises on it);
  - line 99: a packet, from the first edge after that low to its 35th
    edge, lasts 1300 .. 4200 us;
  - line 177: a packet counts only when it equals the one before it (the
    double send).
* The brief's figures, NOT checked against a datasheet or a published
  specification (the MC145026 datasheet and Dr. Koenig's page could not be
  fetched on 2026-12-18): a locomotive bit lasts 208 us, its high part 26 us
  for a 0 and 182 us for a 1 (``BIT_US``, ``SHORT_US``, ``LONG_US``); an
  accessory bit 104 us; the gap between the two copies of a packet
  (``GAP_US`` = 6 bit times) and the pause after a pair (``PAUSE_US`` = 20
  bit times) are this model's choices, each over the 500 us that the
  Laserlicht receiver needs, and both unchecked.
* The MM2 choice of B17 inside a direction code (4 or 5, 10 or 11) is not
  settled by the source (it decodes both); this model sends B17 = B16, the
  MM1 value of that bit (unchecked).

Bits here are in time order, ``bits[0]`` first, 18 to a packet.
"""

from __future__ import annotations

import dataclasses
from typing import Dict, List, Optional, Sequence, Tuple

from tools.protomodels.bench import Drive, Lines, Model, PinSpec, pad_of

BIT_US = 208.0             # locomotive bit (unchecked)
SHORT_US = 26.0            # high part of a 0 (unchecked)
LONG_US = 182.0            # high part of a 1 (unchecked)
ACC_BIT_US = 104.0         # accessory bit (unchecked; Laserlicht line 100: < 150)
GAP_US = 6 * BIT_US        # between the two copies (this model's choice)
PAUSE_US = 20 * BIT_US     # after a pair (this model's choice)
SYNC_US = 500.0            # a low this long separates packets (Laserlicht 198, 219)
BITS = 18
TRIT = {0: (0, 0), 1: (1, 1), 2: (1, 0)}       # Laserlicht lines 58-95


def trits_of_address(address: int) -> List[int]:
    """Four trits, least significant first (Laserlicht line 102)."""
    if not 0 <= address <= 80:
        raise ValueError("an MM address is 0 .. 80")
    return [(address // 3 ** i) % 3 for i in range(4)]


def loco_bits(address: int, function: bool, s: int,
              mm2_code: Optional[int] = None) -> List[int]:
    """18 bits of a locomotive packet. ``s`` is the 4-bit speed code (0
    stop, 1 change of direction, 2..15 steps 1..14). MM1 (``mm2_code``
    None) repeats each speed bit; MM2 puts ``mm2_code`` (B17 + 2 B15 + 4
    B13 + 8 B11, Laserlicht line 114) in the second bits."""
    if not 0 <= s <= 15:
        raise ValueError("speed code is 4 bits")
    bits: List[int] = []
    for t in trits_of_address(address):
        bits += TRIT[t]
    bits += TRIT[1 if function else 0]
    for i in range(4):
        first = (s >> i) & 1
        if mm2_code is None:
            second = first
        else:
            second = (mm2_code >> (3 - i)) & 1     # B11 is the code's bit 3
        bits += [first, second]
    return bits


def mm2_bits(address: int, function: bool, s: int, forward: bool) -> List[int]:
    """An MM2 packet with its direction: code 4 or 5 forward, 10 or 11
    backward (Laserlicht lines 124-137), B17 = B16 (unchecked choice)."""
    base = 4 if forward else 10
    return loco_bits(address, function, s, mm2_code=base | ((s >> 3) & 1))


@dataclasses.dataclass
class Decoded:
    address: int
    function: bool
    speed_code: int
    mm2: bool
    mm2_code: int
    valid: bool


def decode(bits: Sequence[int]) -> Decoded:
    """Laserlicht ``Parse`` for a locomotive packet (lines 49-155)."""
    assert len(bits) == BITS
    trits, valid, mm2 = [], True, False
    for i in range(9):
        pair = (bits[2 * i], bits[2 * i + 1])
        if pair == (0, 0):
            trits.append(0)
        elif pair == (1, 1):
            trits.append(1)
        elif pair == (1, 0):
            trits.append(2)
            mm2 = mm2 or i >= 5
        else:
            if i < 5:
                valid = False
            trits.append(3)
            mm2 = True
    address = trits[3] * 27 + trits[2] * 9 + trits[1] * 3 + trits[0]
    s = bits[10] + 2 * bits[12] + 4 * bits[14] + 8 * bits[16]
    code = bits[17] + 2 * bits[15] + 4 * bits[13] + 8 * bits[11]
    return Decoded(address, trits[4] == 1, s, mm2, code, valid)


def host_words(bits: Sequence[int]) -> List[int]:
    """The two-word form both programs use: bits 0..9 in word 0 (bit 0 of
    the packet in bit 9), bits 10..17 in word 1 (bit 10 in bit 7)."""
    w0 = w1 = 0
    for b in bits[:10]:
        w0 = w0 << 1 | b
    for b in bits[10:]:
        w1 = w1 << 1 | b
    return [w0, w1]


def bits_of_words(w0: int, w1: int) -> List[int]:
    return [(w0 >> (9 - i)) & 1 for i in range(10)] + [(w1 >> (7 - i)) & 1 for i in range(8)]


def parse_reports(words: Sequence[int]) -> List[List[int]]:
    """The decoder's OUTQ words, two a packet, back into bit lists."""
    assert len(words) % 2 == 0, words
    return [bits_of_words(words[i], words[i + 1]) for i in range(0, len(words), 2)]


# ------------------------------------------------------------ the line
def copy_pulses(bits: Sequence[int], *, short: float = SHORT_US, long: float = LONG_US,
                bit: float = BIT_US, override: Optional[Dict[int, float]] = None
                ) -> List[Tuple[float, float]]:
    """``(high, low)`` in us for every bit of one copy; ``override`` sets
    the high part of chosen bits (a fault)."""
    out = []
    for i, b in enumerate(bits):
        h = long if b else short
        if override and i in override:
            h = override[i]
        out.append((h, bit - h if bit > h else 1.0))
    return out


def pair_pulses(bits: Sequence[int], *, gap: float = GAP_US, pause: float = PAUSE_US,
                copies: int = 2, **kw) -> List[Tuple[float, float]]:
    """A packet sent ``copies`` times: ``gap`` of extra low after each copy
    but the last, ``pause`` after the last."""
    out: List[Tuple[float, float]] = []
    for k in range(copies):
        c = copy_pulses(bits, **kw)
        h, l = c[-1]
        c[-1] = (h, l + (gap if k < copies - 1 else pause))
        out += c
    return out


class MmPlayer(Model):
    """Drives a line with ``(high, low)`` pulses in us; low when idle. The
    edges sit at the rounded running sum, so a stream does not drift."""

    def __init__(self, pin: PinSpec, *, clocks_per_us: float) -> None:
        self.pad = pad_of(pin)
        self.cpu = clocks_per_us
        self.level = 0
        self._edges: List[int] = []
        self._t = None
        self._now = 0

    def queue(self, pulses: Sequence[Tuple[float, float]]) -> None:
        if self._t is None:
            self._t = (self._now + 8) / self.cpu
        for h, l in pulses:
            self._edges.append(int(round(self._t * self.cpu)))
            self._t += h
            self._edges.append(int(round(self._t * self.cpu)))
            self._t += l
        self._edges.append(int(round(self._t * self.cpu)))   # the end (no edge)
        self._end = self._edges.pop()

    @property
    def idle(self) -> bool:
        return not self._edges and self._now >= getattr(self, "_end", 0)

    def drive(self, drive: Drive, cycle: int) -> None:
        drive.set(self.pad, self.level)

    def observe(self, lines: Lines) -> None:
        self._now = lines.cycle + 1
        while self._edges and self._edges[0] <= self._now:
            self._edges.pop(0)
            self.level ^= 1


class Wire(Model):
    """The board wire from a chip output to a chip input, one clock late."""

    def __init__(self, src: PinSpec, dst: PinSpec) -> None:
        self.src, self.dst = pad_of(src), pad_of(dst)
        self.level = 0

    def drive(self, drive: Drive, cycle: int) -> None:
        drive.set(self.dst, self.level)

    def observe(self, lines: Lines) -> None:
        self.level = lines.get(self.src)


# ------------------------------------------------------------ the receiver
@dataclasses.dataclass
class Copy:
    """One copy of a packet on the line: its bits, the high and low part
    of every bit in us (the last low runs to the next copy's first rise,
    ``None`` while it is still open) and the clock of its first rise."""
    start: int
    highs: List[float]
    lows: List[Optional[float]]

    @property
    def bits(self) -> List[int]:
        return [1 if h > BIT_US / 2 else 0 for h in self.highs]   # Laserlicht line 50


class MmRx(Model):
    """Times every pulse on a line and groups the pulses into copies: a low
    of ``SYNC_US`` or more ends a copy (Laserlicht lines 198, 219).

    ``check(tol)`` holds a central to the figures above: every copy 18 bits,
    every high part within ``tol`` (a fraction) of 26 or 182 us, every bit
    inside a copy within ``tol`` of 208 us, copies in identical pairs with
    a gap of ``GAP_US`` between the two and at least ``PAUSE_US`` after."""

    def __init__(self, pin: PinSpec, *, clocks_per_us: float) -> None:
        self.pad = pad_of(pin)
        self.cpu = clocks_per_us
        self.copies: List[Copy] = []
        self._level = 0
        self._rise: Optional[int] = None
        self._fall: Optional[int] = None
        self._cur: Optional[Copy] = None
        self._now = 0

    def observe(self, lines: Lines) -> None:
        self._now = lines.cycle
        v = lines.get(self.pad)
        if v == self._level:
            return
        self._level = v
        c = lines.cycle
        if v:                                  # a rise
            if self._fall is not None and self._cur is not None:
                low = (c - self._fall) / self.cpu
                self._cur.lows[-1] = low
                if low >= SYNC_US:
                    self._cur = None
            if self._cur is None:
                self._cur = Copy(c, [], [])
                self.copies.append(self._cur)
            self._rise = c
        else:                                  # a fall
            if self._cur is not None and self._rise is not None:
                self._cur.highs.append((c - self._rise) / self.cpu)
                self._cur.lows.append(None)
            self._fall = c

    def closed(self) -> List[Copy]:
        """Copies whose gap after them has been seen to reach SYNC_US."""
        quiet = (self._cur is not None and self._level == 0 and self._fall is not None
                 and (self._now - self._fall) / self.cpu >= SYNC_US)
        return [k for k in self.copies if k is not self._cur or quiet]

    def packets(self) -> List[List[int]]:
        """The bits of every closed copy, a list a copy."""
        return [k.bits for k in self.closed()]

    def check(self, tol: float = 0.01, *, gap: float = GAP_US, pause: float = PAUSE_US,
              slack_us: float = 0.0) -> None:
        """Assert the transmit figures on every closed copy (see the class)."""
        ks = self.closed()
        assert ks, "no complete copy on the line"
        for n, k in enumerate(ks):
            assert len(k.highs) == BITS, (n, len(k.highs))
            for i, h in enumerate(k.highs):
                nominal = LONG_US if h > BIT_US / 2 else SHORT_US
                assert abs(h - nominal) <= tol * nominal, (n, i, h)
                if i < BITS - 1:
                    p = h + k.lows[i]
                    assert abs(p - BIT_US) <= tol * BIT_US, (n, i, p)
            if k.lows[-1] is None:             # the line has stayed low since
                continue
            last = k.highs[-1] + k.lows[-1] - BIT_US
            if n % 2 == 0:
                assert k.bits == ks[n + 1].bits if n + 1 < len(ks) else True, n
                assert abs(last - gap) <= tol * gap, (n, last)
            else:
                assert last >= pause * (1 - tol) - slack_us, (n, last)
