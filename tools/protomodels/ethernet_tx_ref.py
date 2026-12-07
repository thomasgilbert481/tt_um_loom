"""A reference 10BASE-T transmitter and line, from IEEE 802.3 only.

Written for D-037 gate 5 (``firmware/eth_rx.loom``) from the standard, not
from ``docs/SEMANTICS.md`` 6.13 nor from the RTL: it knows nothing of Loom's
receiver. Clause numbers are IEEE 802.3-2022; items marked [S] are recalled
from the standard rather than re-read tonight and are unchecked.

* The MAC frame (clause 3.1.1, 3.2): destination, source, length/type, data
  padded to the 46-octet minimum (``minFrameSize`` 512 bits, 4.4.2), FCS. The
  FCS is CRC-32 (3.2.9), sent complemented, first octet the CRC's low eight
  bits; ``zlib.crc32`` gives exactly that value, sent low octet first.
* The preamble, 7 octets 10101010, and the SFD 10101011 (3.2.1, 3.2.2), in
  transmission order; every octet goes least significant bit first (3.3).
* Manchester coding (7.3.1.1, used by 14.2.1.1 [S]): each bit cell has a
  transition in its middle; the first half is the complement of the bit and
  the second half the bit, so a 1 is a rise of TD+ - TD- at mid cell. Bit
  time 100 ns at 10 Mb/s, +- 0.01 % (7.3.2 / 14.2.1 [S]).
* TP_IDL (14.3.1.2.1 [S]): after the last bit the line stays positive for at
  least 250 ns, then falls to zero (here: at once, a clean idle).
* Normal link pulses (14.2.1.1 [S]): one positive pulse of about 100 ns,
  every 16 ms +- 8 ms while there is no data.
* Jitter: a receiver must take a signal whose zero crossings are displaced
  by up to 13.5 ns (14.3.1.3.1 [S]). The line displaces every crossing of a
  frame by an amount drawn per edge: ``uniform`` in +-J, or ``two`` (+J or
  -J, a fair coin).
* Dribble bits (4.2.4.2.1, 4.2.9 [S]): optional bits after the FCS, which a
  receiving MAC drops, judging the FCS at the last whole octet.

The line is two board signals (the front end of a 10BASE-T receiver, which a
test chooses to map to pins): ``rxd``, the zero-crossing (data) comparator,
1 while the pair is positive, and ``rxc``, the squelch comparator, 1 while
the pair's magnitude is above the squelch level. Both are kept as sorted
transition lists in integer picoseconds (a grid of 1 ps, finer than the
1.25 ns asked for). On the idle line ``rxd`` is the value the comparator
held last (an idle pair sits inside its hysteresis); noise pulses below the
squelch level move ``rxd`` only.
"""

from __future__ import annotations

import bisect
import random
import zlib
from typing import Iterable, List, Optional, Sequence, Tuple

BIT_PS = 100_000                 # 10 Mb/s
HALF_PS = BIT_PS // 2
IFG_BITS = 96                    # 4.4.2: interPacketGap
MIN_FRAME = 64                   # 4.4.2: minFrameSize, the FCS included
PREAMBLE = bytes([0x55] * 7)     # 10101010 in line order, LSB first
SFD = 0xD5                       # 10101011 in line order
TP_IDL_PS = 300_000              # positive after the last bit, >= 250 ns [S]
NLP_PS = 100_000                 # a link test pulse, 100 ns [S]
NLP_PERIOD_PS = 16_000_000_000   # 16 ms [S]


def fcs(data: bytes) -> bytes:
    """The four FCS octets in transmission order (3.2.9)."""
    return (zlib.crc32(data) & 0xFFFFFFFF).to_bytes(4, "little")


def mac_frame(dst: bytes, src: bytes, ltype: int, data: bytes, *, pad: bool = True) -> bytes:
    """Destination, source, length/type, data (padded to 46 octets), FCS."""
    body = bytes(dst) + bytes(src) + ltype.to_bytes(2, "big") + bytes(data)
    if pad and len(body) < MIN_FRAME - 4:
        body += bytes(MIN_FRAME - 4 - len(body))
    return body + fcs(body)


def octet_bits(octets: Iterable[int]) -> List[int]:
    """Every octet least significant bit first (3.3)."""
    return [(o >> i) & 1 for o in octets for i in range(8)]


def frame_bits(frame: bytes, preamble_octets: int = 7) -> List[int]:
    """Preamble, SFD and the frame, in line order."""
    return octet_bits(bytes([0x55] * preamble_octets) + bytes([SFD]) + bytes(frame))


def manchester(bits: Sequence[int]) -> List[int]:
    """Two half-bit levels a bit, +1 / -1: the complement first (7.3.1.1)."""
    out: List[int] = []
    for b in bits:
        out += ([-1, +1] if b else [+1, -1])
    return out


class Line:
    """The receive pair as two comparator outputs, built segment by segment.

    ``ppm`` offsets the sender's bit clock from 10 MHz. ``seed`` drives the
    jitter and the noise. Times are integer picoseconds from 0; every segment
    starts at ``self.t``, the end of the previous one.
    """

    def __init__(self, *, seed: int = 1, ppm: float = 0.0, idle_rxd: int = 0) -> None:
        self.rng = random.Random(seed)
        self.half = HALF_PS * (1.0 + ppm * 1e-6)
        self.t = 0
        self.rxd_t: List[int] = [0]
        self.rxd_v: List[int] = [idle_rxd & 1]
        self.rxc_t: List[int] = [0]
        self.rxc_v: List[int] = [0]
        self.frames: List[Tuple[int, int, bytes]] = []    # (first edge, end, frame)
        self.nlps: List[int] = []

    # ------------------------------------------------------------ building
    @staticmethod
    def _put(ts: List[int], vs: List[int], t: int, v: int) -> None:
        t = max(t, ts[-1])
        if vs[-1] == v:
            return
        if ts[-1] == t and len(ts) > 1:
            ts.pop()
            vs.pop()
            if vs[-1] == v:
                return
        ts.append(t)
        vs.append(v)

    def idle(self, ps: int) -> "Line":
        self.t += int(ps)
        return self

    def gap(self, bits: int = IFG_BITS) -> "Line":
        return self.idle(round(bits * 2 * self.half))

    def nlp(self) -> "Line":
        """A normal link pulse: positive for 100 ns, then idle (14.2.1.1 [S])."""
        t = self.t
        self.nlps.append(t)
        for ts, vs in ((self.rxd_t, self.rxd_v), (self.rxc_t, self.rxc_v)):
            self._put(ts, vs, t, 1)
            self._put(ts, vs, t + NLP_PS, 0)
        self.t = t + NLP_PS
        return self

    def noise(self, count: int, width_ps: Tuple[int, int] = (2_000, 30_000),
              space_ps: Tuple[int, int] = (50_000, 400_000)) -> "Line":
        """``count`` pulses below the squelch level: RXD moves, RXC does not."""
        for _ in range(count):
            self.t += self.rng.randint(*space_ps)
            v = self.rxd_v[-1]
            self._put(self.rxd_t, self.rxd_v, self.t, 1 - v)
            self.t += self.rng.randint(*width_ps)
            self._put(self.rxd_t, self.rxd_v, self.t, v)
        return self

    def _jit(self, j_ps: int, shape: str) -> int:
        if not j_ps:
            return 0
        if shape == "uniform":
            return self.rng.randint(-j_ps, j_ps)
        if shape == "two":
            return j_ps if self.rng.random() < 0.5 else -j_ps
        raise ValueError(shape)

    def frame(self, frame: bytes, *, jitter_ps: int = 0, shape: str = "uniform",
              preamble_octets: int = 7, cut_bits: Optional[int] = None,
              dropout_ps: int = 0, squelch_bits: Optional[int] = None,
              dribble: Sequence[int] = ()) -> "Line":
        """Preamble, SFD, ``frame`` (its FCS included) and TP_IDL.

        ``dribble``: bits sent after the last FCS octet and before TP_IDL,
        each Manchester coded like any other (1 to 7 of them make a frame
        that is not a whole number of octets). An 802.3 MAC never sends them;
        the line can add them (a repeater, a slow carrier drop), and 4.2.4.2.1
        and 4.2.9 [S] tell the receiving MAC to cut the frame to its last
        whole octet and judge the FCS there: good, the frame is received;
        bad, ``alignmentError`` when bits were cut, else ``frameCheckError``.

        ``cut_bits``: stop after that many bits of the whole stream (preamble
        included), with no TP_IDL: the pair goes quiet and the carrier drops
        (a frame cut short). ``dropout_ps``: RXC low for that long around
        every zero crossing, as a level comparator is near each crossing.
        ``squelch_bits``: RXC falls after that many bits and stays low while
        the data comparator still sees every crossing (a signal that sinks
        below the squelch level mid frame).
        """
        halves = manchester(frame_bits(frame, preamble_octets) + [b & 1 for b in dribble])
        if cut_bits is not None:
            halves = halves[:2 * cut_bits]
        t0 = self.t
        prev = 0
        first = None
        for i, lv in enumerate(halves):
            if lv == prev:
                continue
            nominal = t0 + round(i * self.half)
            t = nominal + self._jit(jitter_ps, shape)
            if first is None:
                first = t
                self._put(self.rxc_t, self.rxc_v, t, 1)
            elif squelch_bits is not None and i >= 2 * squelch_bits:
                self._put(self.rxc_t, self.rxc_v, t0 + round(2 * squelch_bits * self.half), 0)
            elif dropout_ps:
                self._put(self.rxc_t, self.rxc_v, t - dropout_ps // 2, 0)
                self._put(self.rxc_t, self.rxc_v, t + dropout_ps - dropout_ps // 2, 1)
            self._put(self.rxd_t, self.rxd_v, t, 1 if lv > 0 else 0)
            prev = lv
        end = t0 + round(len(halves) * self.half)
        if cut_bits is None:
            if prev < 0:
                self._put(self.rxd_t, self.rxd_v, end + self._jit(jitter_ps, shape), 1)
            end += TP_IDL_PS
        self._put(self.rxc_t, self.rxc_v, end, 0)
        self.frames.append((first if first is not None else t0, end, bytes(frame)))
        self.t = end
        return self

    # ------------------------------------------------------------- reading
    def rxd(self, t: int) -> int:
        return self.rxd_v[bisect.bisect_right(self.rxd_t, t) - 1]

    def rxc(self, t: int) -> int:
        return self.rxc_v[bisect.bisect_right(self.rxc_t, t) - 1]

    # ------------------------------------------------- a recorded transmitter
    def pair(self, tdp: Sequence[int], tdn: Sequence[int], step_ps: int, *,
             jitter_ps: int = 0, shape: str = "uniform") -> "Line":
        """Replay a transmitter's two outputs sampled every ``step_ps`` (TD+
        and TD- as logic levels) as the pair would carry them: positive when
        TD+ alone is high, negative when TD- alone is, quiet otherwise. Every
        crossing of the data comparator is moved by the jitter; RXC is high
        while the pair is driven. Not 802.3: the loopback of a test."""
        t0 = self.t
        prev = 0
        for i, (p, n) in enumerate(zip(tdp, tdn)):
            lv = (1 if p and not n else -1 if n and not p else 0)
            if lv == prev:
                continue
            t = t0 + i * step_ps
            if lv and not prev:
                self._put(self.rxc_t, self.rxc_v, t, 1)
            if not lv:
                self._put(self.rxc_t, self.rxc_v, t, 0)
            else:
                j = self._jit(jitter_ps, shape) if prev else 0
                self._put(self.rxd_t, self.rxd_v, t + j, 1 if lv > 0 else 0)
            prev = lv
        self.t = t0 + len(tdp) * step_ps
        return self
