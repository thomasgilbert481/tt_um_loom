"""ARINC 717 flight data reference models, for firmware/a717_tx.loom and
a717_rx.loom.

Written from public descriptions of ARINC 717, not from the firmware. The
ARINC 717 specification is not free and was not read: every figure below
is **secondary**, read 2026-12-21. Where only one source gives a figure it
says so; where no source read gives it, it is marked **unchecked**.

* A word is 12 bits (Astronics, "Avionics Databus Tutorials", section
  "What is ARINC 717?": "Words are 12 bits long"; one source).
* Rates: 64 and 256 words a second nominal, 128 and 512 also permitted
  (Astronics, same section); 32 to 8192 words a second, 384 to 98,304 bit/s
  (Holt HI-3717A product page, holtic.com, read 2026-12-21; one source).
  So the bit rate is 12 times the word rate (derived) and the half-bit is
  1 / (24 x words a second).
* Framing: the bus is a continuous stream with no gaps; a subframe is one
  second long, a frame is four subframes; the first word of each subframe
  has a fixed value; a recorder finds subframe 1's sync word, waits one
  second and checks for subframe 2's, and so on (D. Koppel, Excalibur
  Systems, "Why is ARINC 717 Different from Most Avionics Communication
  Specifications?", 1553couplers.com; one source). So a subframe holds as
  many words as the rate gives a second, its sync word included (derived).
* Harvard bi-phase: "a phase transition in the middle of the bit cell
  indicates that the bit is 1. No transition indicates that the bit is 0",
  and "a phase transition at the start of each bit cell" (Wikipedia,
  "Harvard biphase", section FDR; one source, secondary). This is the same
  code as SMPTE biphase mark (``tools.protomodels.ltc``).
* The sync words of subframes 1 to 4, 0x247, 0x5B8, 0xA47 and 0xDB8 (octal
  1107, 2670, 5107, 6670): Holt Integrated Circuits, "HI-3717 ARINC 717 Protocol IC with SPI Interface", DS3717 Rev. B, 2011 (text extracted from the PDF and read by the
  director, 2026-12-21), page 7 (status register and the SYNC1..SYNC4 code
  table) and page 10 (normal synchronization mode, "in the correct
  sequential order"); page 9's figure prints the second as 2507, a typo
  against the three places that say 2670. The sync word is the first word
  of a subframe, sent least significant bit first, and up to 8191 data
  words follow within the second (page 9); 32 to 8192 words a second
  (page 10, with the Holt HI-3717A product page: two sources). Holt's
  software synchronization mode locks on two consecutive valid sync marks
  one second apart in the proper order, the first need not be 1107 (pages
  7 and 10): the rule ``receive`` follows.
  Note that 0x247 and 0xA47 differ only in bit 11, and 0x5B8 and 0xDB8 too;
  0x5B8 is 0xA47 inverted (derived).
* No source read gives a bit-rate tolerance, electrical levels or a loss
  of sync rule: the receiver is tested at the nominal rate and at 2 % off,
  a figure chosen here, not a specified window.
"""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

from .bench import Drive, Model, PinSpec, pad_of
from .irig import EdgeRecorder, Wire                     # noqa: F401 (re-exported)

BITS = 12
SYNC = (0x247, 0x5B8, 0xA47, 0xDB8)                     # subframes 1..4 (DS3717 p. 7, 10)
RATES = (32, 64, 128, 256, 512, 1024, 2048, 4096, 8192)  # words a second (Holt)


def half_bit_clocks(wps: int, clock_hz: float) -> float:
    """Clocks in a half-bit at ``wps`` words a second (derived: 12 bits a
    word, two halves a bit)."""
    return clock_hz / (24.0 * wps)


def word_bits(word: int) -> List[int]:
    """A 12-bit word on the wire, least significant bit first (DS3717 p. 9)."""
    return [(word >> i) & 1 for i in range(BITS)]


def bits_word(bits: Sequence[int]) -> int:
    return sum((b & 1) << i for i, b in enumerate(bits))


def subframes(data: Sequence[int], n: int, first: int = 0) -> List[int]:
    """The word stream: each subframe its sync word then ``n - 1`` words
    from ``data`` (12 bits each), subframes 1, 2, 3, 4, 1, .. from subframe
    ``first + 1``. ``data`` must fill whole subframes."""
    assert n >= 2 and len(data) % (n - 1) == 0
    out: List[int] = []
    for k in range(len(data) // (n - 1)):
        out.append(SYNC[(first + k) % 4])
        out += [w & 0xFFF for w in data[k * (n - 1):(k + 1) * (n - 1)]]
    return out


def stream_bits(words: Sequence[int]) -> List[int]:
    out: List[int] = []
    for w in words:
        out += word_bits(w)
    return out


def hbp_levels(bits: Sequence[int], level: int = 0) -> List[int]:
    """Harvard bi-phase: the line level in each half-bit, two a bit. The
    line changes at the start of every bit and in the middle of a 1."""
    out = []
    for b in bits:
        level ^= 1
        out.append(level)
        if b:
            level ^= 1
        out.append(level)
    return out


class HbpSource(Model):
    """Drives a receiver pin with Harvard bi-phase. :meth:`send` queues bits
    at ``half`` clocks a half-bit (a float; edges are rounded from the start
    of the burst, so they do not drift). :attr:`free_at` is the cycle after
    the last half-bit."""

    def __init__(self, pin: PinSpec, level: int = 0) -> None:
        self.pad = pad_of(pin)
        self.level = level
        self.free_at = 0
        self._changes: List[Tuple[int, int]] = []

    def send(self, bits: Sequence[int], half: float, at: int) -> int:
        start = max(int(at), self.free_at)
        level = self._changes[-1][1] if self._changes else self.level
        for n, lv in enumerate(hbp_levels(bits, level)):
            if lv != level:
                self._changes.append((start + int(round(n * half)), lv))
                level = lv
        self.free_at = start + int(round(2 * len(bits) * half))
        return start

    def drive(self, drive: Drive, cycle: int) -> None:
        changes = self._changes
        while changes and changes[0][0] <= cycle:
            self.level = changes.pop(0)[1]
        drive.set(self.pad, self.level)


def bits_from_edges(edges: Sequence[Tuple[int, int]], start: int, half: int,
                    nbits: int) -> List[int]:
    """The strict checker for a transmitter: every edge of the recorded pin
    must be exactly on the half-bit grid ``start + n * half``, with one at
    every bit boundary; a 1 is a bit with an edge at its middle."""
    at = {c for c, _ in edges}
    for c in at:
        assert (c - start) % half == 0, "edge at cycle %d is off the grid" % c
    bits = []
    for k in range(nbits):
        b0 = start + 2 * k * half
        assert b0 in at, "no edge at the start of bit %d (cycle %d)" % (k, b0)
        bits.append(int(b0 + half in at))
    return bits


# Receiver reports (a717_rx.loom's host interface, checked against this).
SYNC_FLAG = 0x4000
LOST_FLAG = 0x8000


def receive(bits: Sequence[int], n: int) -> List[int]:
    """A reference receiver, written from the framing above: hunt for any
    sync word bit by bit; a candidate locks when the next subframe's sync
    word stands ``n`` words later; while locked every word is reported with
    its subframe (``SYNC_FLAG`` on the sync word), and a wrong word in a
    sync word's place is reported with ``LOST_FLAG`` and the hunt starts
    again at that word. A candidate is not searched past (the firmware's
    stated simplification)."""
    out: List[int] = []
    state, sf, left, inword = 0, 0, 0, 0
    win: List[int] = []
    for b in bits:
        win = (win + [b])[-BITS:]
        w = bits_word(win) if len(win) == BITS else -1
        if state:
            inword -= 1
            if inword:
                continue
            inword, left = BITS, left - 1
            if left:
                if state == 2:
                    out.append(w | sf << 12)
                continue
            sf = (sf + 1) % 4
            if w == SYNC[sf]:
                state, left = 2, n
                out.append(w | sf << 12 | SYNC_FLAG)
                continue
            if state == 2:
                out.append(w | sf << 12 | LOST_FLAG)
            state = 0
        if w in SYNC:
            state, sf, left, inword = 1, SYNC.index(w), n, BITS
    return out
