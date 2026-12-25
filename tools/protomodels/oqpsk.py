"""IEEE 802.15.4 2450 MHz O-QPSK PHY reference model, at baseband: the
symbol-to-chip table, PPDU building, the I and Q chip streams with their
half-chip offset, a correlating receiver that tolerates chip errors, a
two-pin chip-line recorder with a timing checker, and a two-pin chip
source for a receiver.

Written from the standard, never from ``firmware/oqpsk_*.loom``:

* **IEEE Std 802.15.4-2006**, read 2026-12-25 through its text layer (the
  2006 PDF at people.ece.ubc.ca/~edc/7860/data/802.15.4-2006.pdf, the copy
  ``ieee802154.py`` cites):

  - 6.3, Figure 16: the PPDU is SHR (Preamble, SFD), PHR (7-bit frame
    length, 1 reserved bit), PSDU.
  - 6.3.1, Table 19: the 2400-2483.5 MHz O-QPSK preamble is 4 octets,
    8 symbols, 128 us, all bits zero.
  - 6.3.2, Table 20, Figure 17: the SFD is 1 octet, 2 symbols, bits 0..7 =
    1 1 1 0 0 1 0 1 (0xA7).
  - 6.5.1: 250 kb/s.
  - 6.5.2.2: the 4 LSBs (b0..b3) of each octet make one symbol and the 4
    MSBs (b4..b7) the next; octets go in order from the preamble to the
    last PSDU octet.
  - 6.5.2.3, Table 24: each symbol is one of 16 32-chip PN sequences
    (c0 c1 ... c31); they are related by cyclic shifts and conjugation
    (inversion of the odd-indexed chips).
  - 6.5.2.4, Figure 19: even-indexed chips on I, odd-indexed chips on Q;
    the chip rate is nominally 2.0 Mchip/s (32 times the symbol rate);
    the Q chips are delayed by Tc, the inverse of the chip rate. Each
    chip lasts 2Tc on its own rail (Figure 19, and the half-sine pulse of
    6.5.2.5, equation (1), which spans 0 <= t <= 2Tc).
  - 6.5.2.6: c0 is sent first, c31 last.
  - 6.5.3.2: 62.5 ksymbol/s +-40 ppm.
  - 7.2.1.9: the FCS (``ieee802154.fcs_octets``, the same clause and the
    same model as the 868 MHz programs).

* An independent implementation, read for the table:
  gr-ieee802-15-4 (bastibl, branch maint-3.10), ``lib/packet_sink.cc``,
  ``CHIP_MAPPING[]``. Its 16 words are the table in an MSK-equivalent
  31-bit form (the receiver demodulates O-QPSK as MSK), so they are not a
  bit-for-bit copy of Table 24 and are not compared here; the table is
  checked instead against the structure 6.5.2.3 states
  (:func:`table_structure_ok`).

Out of scope, and stated in the programs' headers: the half-sine pulse
shaping (6.5.2.5), the carrier and the RF. The two pins carry the I and Q
chip streams at baseband, a chip 1 high and a chip 0 low, as the inputs of
an external O-QPSK modulator would take them (each rail shaped by a
half-sine over 2Tc and mixed onto its carrier). Both lines idle low.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

from tools.protomodels.bench import Lines, Model, PinSpec, pad_of
from tools.protomodels.ieee802154 import fcs_ok, with_fcs  # 7.2.1.9

# Table 24, c0 first, one string a symbol (symbol 0..15).
TABLE24 = (
    "11011001110000110101001000101110",
    "11101101100111000011010100100010",
    "00101110110110011100001101010010",
    "00100010111011011001110000110101",
    "01010010001011101101100111000011",
    "00110101001000101110110110011100",
    "11000011010100100010111011011001",
    "10011100001101010010001011101101",
    "10001100100101100000011101111011",
    "10111000110010010110000001110111",
    "01111011100011001001011000000111",
    "01110111101110001100100101100000",
    "00000111011110111000110010010110",
    "01100000011101111011100011001001",
    "10010110000001110111101110001100",
    "11001001011000000111011110111000",
)
CHIPS = tuple(tuple(int(c) for c in s) for s in TABLE24)
NCHIP = 32
PREAMBLE_OCTETS = 4                    # Table 19
SFD = 0xA7                             # Figure 17
MAX_PSDU = 127                         # 6.4.1 Table 22 (aMaxPHYPacketSize)
CHIP_RATE = 2.0e6                      # 6.5.2.4
SYMBOL_RATE = 62.5e3                   # 6.5.3.2
RATE_TOLERANCE = 40e-6                 # 6.5.3.2


def chip_clocks(clock_hz: float) -> float:
    """Tc in clocks: 22.73 at the signed-off 22 ns clock."""
    return clock_hz / CHIP_RATE


def table_structure_ok() -> bool:
    """6.5.2.3, checked on Table 24 as typed: symbol n (1..7) is symbol 0
    cyclically shifted by 4n chips (its c0..c(4n-1) are symbol 0's last
    4n chips), and symbols 8..15 are symbols 0..7 with the odd-indexed
    chips inverted."""
    s0 = CHIPS[0]
    for n in range(8):
        k = 4 * n
        if CHIPS[n] != s0[NCHIP - k:] + s0[:NCHIP - k]:
            return False
        conj = tuple(c ^ (i & 1) for i, c in enumerate(CHIPS[n]))
        if CHIPS[n + 8] != conj:
            return False
    return True


def ppdu_octets(psdu: Sequence[int]) -> List[int]:
    """Preamble, SFD, PHR (length, reserved 0), PSDU (6.3)."""
    if len(psdu) > MAX_PSDU:
        raise ValueError("PSDU of %d octets: aMaxPHYPacketSize is 127" % len(psdu))
    return [0] * PREAMBLE_OCTETS + [SFD, len(psdu)] + list(psdu)


def octet_symbols(octets: Sequence[int]) -> List[int]:
    """6.5.2.2: low nibble first."""
    out: List[int] = []
    for o in octets:
        out += [o & 0xF, (o >> 4) & 0xF]
    return out


def symbols_octets(symbols: Sequence[int]) -> List[int]:
    return [symbols[2 * k] | symbols[2 * k + 1] << 4 for k in range(len(symbols) // 2)]


def symbol_chips(symbols: Sequence[int]) -> List[int]:
    out: List[int] = []
    for s in symbols:
        out.extend(CHIPS[s])
    return out


def ppdu_chips(psdu: Sequence[int]) -> List[int]:
    return symbol_chips(octet_symbols(ppdu_octets(psdu)))


def split_iq(chips: Sequence[int]) -> Tuple[List[int], List[int]]:
    """6.5.2.4: even-indexed chips to I, odd-indexed to Q."""
    return list(chips[0::2]), list(chips[1::2])


def merge_iq(i: Sequence[int], q: Sequence[int]) -> List[int]:
    out: List[int] = []
    for a, b in zip(i, q):
        out += [a, b]
    return out


def rail_words(symbol: int) -> Tuple[int, int]:
    """The symbol's 16 I chips and 16 Q chips as 16-bit words, the first
    chip of each rail (c0, c1) in bit 0."""
    i, q = split_iq(CHIPS[symbol])
    return (sum(b << k for k, b in enumerate(i)), sum(b << k for k, b in enumerate(q)))


# ------------------------------------------------------- the receiver
def correlate(chips: Sequence[int]) -> Tuple[int, int]:
    """The symbol whose sequence is nearest to 32 ``chips`` (fewest chips
    different, the lowest symbol on a tie) and that distance."""
    best = (NCHIP + 1, 0)
    for s, seq in enumerate(CHIPS):
        d = sum(a != b for a, b in zip(chips, seq))
        if d < best[0]:
            best = (d, s)
    return best[1], best[0]


def min_distance() -> int:
    """The smallest chip distance between two sequences of Table 24."""
    return min(sum(a != b for a, b in zip(CHIPS[x], CHIPS[y]))
               for x in range(16) for y in range(x + 1, 16))


@dataclass
class Frame:
    """A decoded PPDU. ``chip_errors`` is the most chips any symbol had
    away from its nearest sequence."""
    length: int
    reserved: int
    psdu: List[int]
    fcs_ok: bool
    chip_errors: int
    problems: List[str] = field(default_factory=list)


def decode_chips(chips: Sequence[int]) -> Optional[Frame]:
    """Decode a chip stream that starts at c0 of the first preamble symbol."""
    n = len(chips) // NCHIP
    head = 2 * (PREAMBLE_OCTETS + 2)
    if n < head:
        return None
    got = [correlate(chips[NCHIP * k:NCHIP * (k + 1)]) for k in range(n)]
    syms = [s for s, _ in got]
    problems = []
    if any(syms[:2 * PREAMBLE_OCTETS]):
        problems.append("preamble not all zero symbols")
    if symbols_octets(syms[2 * PREAMBLE_OCTETS:head - 2]) != [SFD]:
        problems.append("SFD is not 0xA7")
    phr = symbols_octets(syms[head - 2:head])[0]
    length = phr & 0x7F
    end = head + 2 * length
    if n < end:
        problems.append("stream ends inside the PSDU")
        end = n - (n - head) % 2
    psdu = symbols_octets(syms[head:end])
    worst = max(d for _, d in got[:end])
    return Frame(length, phr >> 7, psdu, fcs_ok(psdu) and len(psdu) == length,
                 worst, problems)


def flip_chips(chips: Sequence[int], per_symbol: int, seed: int = 1,
               skip_symbols: int = 0) -> List[int]:
    """Invert ``per_symbol`` distinct chips, at random, in every symbol from
    symbol ``skip_symbols`` on."""
    rng = random.Random(seed)
    out = list(chips)
    for k in range(skip_symbols, len(chips) // NCHIP):
        for i in rng.sample(range(NCHIP), per_symbol):
            out[NCHIP * k + i] ^= 1
    return out


# --------------------------------------------------------- pin models
class IQLine(Model):
    """Records the I and Q lines of a transmitter and checks them.

    A frame starts at a rising edge of I after both lines have idled low
    (c0 of the first preamble symbol is a 1). With ``t0`` that edge, I
    chip k (chip 2k of the stream) is read at ``t0 + (k + 1/2) 2Tc`` and Q
    chip k (chip 2k + 1) at ``t0 + Tc + (k + 1/2) 2Tc`` (6.5.2.4)."""

    def __init__(self, pin_i: PinSpec, pin_q: PinSpec) -> None:
        self.pads = (pad_of(pin_i), pad_of(pin_q))
        self.edges: Tuple[List[Tuple[int, int]], List[Tuple[int, int]]] = ([], [])
        self.level = [0, 0]

    def observe(self, lines: Lines) -> None:
        for r in (0, 1):
            v = lines.get(self.pads[r])
            if v != self.level[r]:
                self.level[r] = v
                self.edges[r].append((lines.cycle, v))

    @staticmethod
    def _sample(edges, t_first: float, period: float, n: int) -> List[int]:
        out, j, level = [], 0, 0
        for k in range(n):
            t = t_first + (k + 0.5) * period
            while j < len(edges) and edges[j][0] <= t:
                level = edges[j][1]
                j += 1
            out.append(level)
        return out

    def starts(self, tc: float) -> List[int]:
        """``t0`` of every frame: an I rising edge that comes after the
        previous frame's last chip."""
        out: List[int] = []
        end = -1.0
        for c, v in self.edges[0]:
            if v and c > end:
                out.append(c)
                f = self._decode_at(c, tc)
                n = 2 * (PREAMBLE_OCTETS + 2 + (f.length if f else 0))
                end = c + n * NCHIP * tc + tc / 2
        return out

    def chips_at(self, t0: int, tc: float, nsym: int) -> List[int]:
        i = self._sample(self.edges[0], t0, 2 * tc, 16 * nsym)
        q = self._sample(self.edges[1], t0 + tc, 2 * tc, 16 * nsym)
        return merge_iq(i, q)

    def _decode_at(self, t0: int, tc: float) -> Optional[Frame]:
        head = decode_chips(self.chips_at(t0, tc, 2 * (PREAMBLE_OCTETS + 2)))
        if head is None:
            return None
        return decode_chips(self.chips_at(t0, tc, 2 * (PREAMBLE_OCTETS + 2 + head.length)))

    def frames(self, tc: float) -> List[Frame]:
        return [f for f in (self._decode_at(t0, tc) for t0 in self.starts(tc)) if f]

    def frame_edges(self, t0: int, tc: float) -> Tuple[List[Tuple[int, int]], List[Tuple[int, int]]]:
        f = self._decode_at(t0, tc)
        n = 2 * (PREAMBLE_OCTETS + 2 + (f.length if f else 0))
        end = t0 + n * NCHIP * tc + 2 * tc
        return tuple([e for e in self.edges[r] if t0 <= e[0] <= end] for r in (0, 1))

    def q_offsets(self, tc: float) -> List[float]:
        """Every Q edge's distance after the I chip grid point before it,
        in clocks: Tc (22.73 at 22 ns) for an exact 6.5.2.4 offset."""
        out: List[float] = []
        for t0 in self.starts(tc):
            _, qe = self.frame_edges(t0, tc)
            for c, _ in qe:
                k = int((c - t0) // (2 * tc))
                out.append(c - t0 - k * 2 * tc)
        return out

    def measured_tc(self, t0: int, tc: float) -> Optional[float]:
        """Tc measured over a frame: the least-squares slope of its I edge
        times against their chip numbers, halved (one rail chip is 2Tc).
        A fit, so an edge's clock rounding does not swamp a short frame."""
        ie = self.frame_edges(t0, tc)[0]
        pts = [(round((c - t0) / (2 * tc)), c - t0) for c, _ in ie]
        if len(pts) < 2:
            return None
        km = sum(k for k, _ in pts) / len(pts)
        cm = sum(c for _, c in pts) / len(pts)
        den = sum((k - km) ** 2 for k, _ in pts)
        if not den:
            return None
        return sum((k - km) * (c - cm) for k, c in pts) / den / 2

    def check(self, tc: float, tol_i: float = 1.0, tol_q: float = 1.5,
              nominal: Optional[float] = None) -> List[str]:
        """Every I edge on the I chip grid ``t0 + k 2Tc`` within ``tol_i``
        clocks, every Q edge on the Q grid ``t0 + Tc + k 2Tc`` within
        ``tol_q`` (6.5.2.4's Tc delay), no pulse on a rail shorter than 2Tc
        (less twice the tolerance), and the chip rate measured over each
        frame's I edges (:meth:`measured_tc`) within 6.5.3.2's +-40 ppm of ``nominal``."""
        nominal = tc if nominal is None else nominal
        bad: List[str] = []
        for t0 in self.starts(tc):
            for r, (off, tol) in enumerate(((0.0, tol_i), (tc, tol_q))):
                edges = self.frame_edges(t0, tc)[r]
                for (a, _), (b, _) in zip(edges, edges[1:]):
                    if b - a < 2 * tc - 2 * tol:
                        bad.append("%s pulse of %d clocks at %d: shorter than 2Tc"
                                   % ("IQ"[r], b - a, a))
                for c, _ in edges:
                    k = round((c - t0 - off) / (2 * tc))
                    err = c - t0 - off - k * 2 * tc
                    if abs(err) > tol:
                        bad.append("%s edge at %d is %.2f clocks off its grid"
                                   % ("IQ"[r], c, err))
            measured = self.measured_tc(t0, tc)
            if measured is not None:
                if abs(measured / nominal - 1) > RATE_TOLERANCE:
                    bad.append("chip %.4f clocks, %.2e from %.4f"
                               % (measured, measured / nominal - 1, nominal))
        return bad


class IQSource(Model):
    """Drives a receiver's I and Q inputs with a chip stream at baseband:
    Tc of ``tc`` clocks, made ``ppm`` fast, the Q rail ``tc + q_skew``
    after I (6.5.2.4 has ``q_skew`` 0). Each rail's chip lasts 2Tc. Edges
    sit at rounded running sums, so long streams do not drift. Both lines
    idle low before and after."""

    def __init__(self, pin_i: PinSpec, pin_q: PinSpec) -> None:
        self.pads = (pad_of(pin_i), pad_of(pin_q))
        self.level = [0, 0]
        self._events: List[Tuple[int, int, int]] = []     # (cycle, rail, value)
        self._now = 0

    def play(self, chips: Sequence[int], tc: float, *, ppm: float = 0.0,
             q_skew: float = 0.0, lead: int = 16) -> int:
        """Queue ``chips``; returns the cycle both lines are idle again."""
        t = tc / (1.0 + ppm * 1e-6)
        t0 = max(self._now, self._events[-1][0] if self._events else 0) + lead
        i, q = split_iq(chips)
        ev = []
        for r, rail, off in ((0, i, 0.0), (1, q, t + q_skew)):
            level = 0
            for k, c in enumerate(list(rail) + [0]):
                if c != level:
                    ev.append((int(round(t0 + off + k * 2 * t)), r, c))
                    level = c
        ev.sort()
        self._events += ev
        return ev[-1][0] if ev else t0

    def drive(self, drive, cycle: int) -> None:
        self._now = cycle
        while self._events and self._events[0][0] <= cycle:
            _, r, v = self._events.pop(0)
            self.level[r] = v
        for r in (0, 1):
            drive.set(self.pads[r], self.level[r])

    def idle(self) -> bool:
        return not self._events
