"""HP-IL (Hewlett-Packard Interface Loop) at the logic side of the line
interface: a model controller around the loop, for firmware/hpil_device.loom.

Written from the protocol's sources, not from the firmware.

Sources.

* Frame: 11 bits, three control bits C2 C1 C0 then eight data bits, most
  significant first; the first bit is the sync bit. From the brief's summary
  of Kane, Harper and Ushijima, "The HP-IL System" (Osborne/McGraw-Hill 1982)
  and HP's "HP-IL Interface Specification" (82166-90017, 1982). Neither scan
  was read for this model (the HP Journal of January 1983, Quick and Harper,
  "HP-IL: A Low-Cost Digital Interface for Portable Applications", was too
  large to fetch): the frame layout is consistent with the open
  implementation below, the pulse figures are UNCHECKED.
* Frame classes: pyILPer, ``pyilper/pildevbase.py``, ``process()`` lines
  256-261: DOE when ``frame & 0x400 == 0``, CMD when ``frame & 0x700 ==
  0x400``, RDY when it is ``0x500``; IDY is ``0x600`` (line 274, a comment).
* AUTO ADDRESS: the same file, ``__do_rdy__``: a RDY frame whose low byte
  ``n`` is above 127 and below ``0x80 + 31`` is AAD; a device with no
  address keeps ``n`` as its address and returns ``frame + 1``. Every
  other frame an unaddressed device returns unchanged (``return(frame)``).
* Pulses (UNCHECKED, from the brief's summary of the HP sources): a 1 is a
  positive pulse then a negative pulse, a 0 the reverse, each pulse about
  1 us; the sync bit sends its pulse pair twice (this model's reading of "a
  double pulse"); frames are spaced so the loop carries a few kilobytes a
  second. The rest between bits is not in what was read: the model sends
  bits with a rest that the tests sweep (:data:`REST_US`).

At the logic side of an interface chip (the HP 1LB3) the two polarities are
two lines, high while a pulse lasts: :class:`HpilLoop` drives the chip's two
inputs and records its two outputs.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

from tools.protomodels.bench import Drive, Lines, Model, PinSpec, pad_of

CLOCK_HZ = 45_450_000       # the signed-off clock
PULSE_US = 1.0              # a pulse, about 1 us (UNCHECKED)
REST_US = (0.5, 1.0, 4.25)  # rests between bits the tests sweep (UNCHECKED)
FRAME_GAP_US = 250.0        # frame start to frame start: 4 kframe/s, "a few
                            # kilobytes a second" (UNCHECKED)
POS, NEG = 1, 2             # the two polarities, as line numbers

DOE, CMD, RDY, IDY = "DOE", "CMD", "RDY", "IDY"


def frame_class(frame: int) -> str:
    """pildevbase.py process(): bit 10 clear is DOE, else bits 10:8."""
    if frame & 0x400 == 0:
        return DOE
    return {0x400: CMD, 0x500: RDY}.get(frame & 0x700, IDY)


def device_answer(frame: int, addr: int) -> Tuple[int, int]:
    """An unaddressed loop device (pildevbase.py): ``(frame out, address)``.
    ``addr`` 0 is no address; AAD is taken only then."""
    n = frame & 0xFF
    if frame_class(frame) == RDY and 0x80 <= n < 0x80 + 31 and addr == 0:
        return frame + 1, n
    return frame, addr


def bits(frame: int) -> List[int]:
    """C2 C1 C0 D7..D0, most significant first."""
    return [(frame >> (10 - i)) & 1 for i in range(11)]


def pulses(frame: int, *, fault: Optional[Tuple[str, int]] = None
           ) -> List[List[int]]:
    """The frame as one list of polarities per bit. ``fault``:
    ``("same", k)`` bit k's second pulse has the first one's polarity;
    ``("nosync", 0)`` the sync bit sends its pair once; ``("cut", k)`` the
    frame stops after bit k - 1; ``("both", k)`` bit k's first pulse is on
    both lines at once (polarity 3)."""
    out = []
    for i, b in enumerate(bits(frame)):
        a = POS if b else NEG
        pair = [a, 3 - a]
        out.append(pair * 2 if i == 0 else pair)
    if fault:
        kind, k = fault
        if kind == "same":
            out[k][1] = out[k][0]
        elif kind == "nosync":
            out[0] = out[0][:2]
        elif kind == "cut":
            out = out[:k]
        elif kind == "both":
            out[k][0] = 3
        else:
            raise ValueError(kind)
    return out


@dataclass
class Pulse:
    pol: int                # POS, NEG (or 3: both lines)
    start: int              # first cycle high
    end: int                # first cycle low again

    @property
    def width(self) -> int:
        return self.end - self.start


@dataclass
class Frame:
    """One frame read off a pair of pulse lines."""
    pulses: List[Pulse]
    value: Optional[int]    # None when the pulses are not a well-formed frame

    @property
    def start(self) -> int:
        return self.pulses[0].start


def read_frames(pulses: Sequence[Pulse], gap: int) -> List[Frame]:
    """Split pulses into frames where no pulse starts for ``gap`` cycles and
    decode each: sync a b a b, then ten pairs a b; a = POS is a 1."""
    groups: List[List[Pulse]] = []
    for p in pulses:
        if groups and p.start - groups[-1][-1].end < gap:
            groups[-1].append(p)
        else:
            groups.append([p])
    out = []
    for g in groups:
        pols = [p.pol for p in g]
        value = None
        if len(pols) == 24 and pols[0] in (POS, NEG) and \
                pols[:4] == [pols[0], 3 - pols[0]] * 2:
            pairs = [pols[:2]] + [pols[i:i + 2] for i in range(4, 24, 2)]
            if all(a in (POS, NEG) and b == 3 - a for a, b in pairs):
                value = 0
                for a, _ in pairs:
                    value = (value << 1) | (a == POS)
        out.append(Frame(g, value))
    return out


class HpilLoop(Model):
    """The loop around the chip: a controller sends frames into RXP/RXN, and
    every pulse on TXP/TXN is recorded. ``send`` queues one frame's pulses
    from ``at`` (a cycle) with ``pulse_us`` per pulse and ``rest_us`` between
    bits, pulses of one bit back to back."""

    def __init__(self, clock_hz: int = CLOCK_HZ,
                 rxp: PinSpec = "IN0", rxn: PinSpec = "IN1",
                 txp: PinSpec = "OUT0", txn: PinSpec = "OUT1") -> None:
        self.clock_hz = clock_hz
        self.rx = (pad_of(rxp), pad_of(rxn))
        self.tx = (pad_of(txp), pad_of(txn))
        self.sched: List[Pulse] = []        # what the controller drives
        self.out: List[Pulse] = []          # what the chip sent
        self._open = [None, None]           # start cycle of an open TX pulse
        self.cycle = 0

    def clocks(self, us: float) -> int:
        return round(us * self.clock_hz / 1e6)

    def send(self, frame: int, at: int, *, pulse_us: float = PULSE_US,
             rest_us: float = 1.0, fault=None) -> int:
        """Queue a frame; returns the cycle its last pulse ends."""
        t = at
        w = self.clocks(pulse_us)
        shape = None if fault and fault[0] == "long" else fault
        for i, bit in enumerate(pulses(frame, fault=shape)):
            if i:
                t += self.clocks(rest_us)
            for pol in bit:
                if fault and fault[0] == "long" and fault[1] == i:
                    w2 = self.clocks(6.0)
                else:
                    w2 = w
                self.sched.append(Pulse(pol, t, t + w2))
                t += w2
        return t

    def level(self, cycle: int) -> Tuple[int, int]:
        p = n = 0
        for s in self.sched:
            if s.start <= cycle < s.end:
                p |= s.pol & 1
                n |= (s.pol >> 1) & 1
        return p, n

    def drive(self, drive: Drive, cycle: int) -> None:
        while self.sched and self.sched[0].end < cycle - 1:
            self.sched.pop(0)
        p, n = self.level(cycle)
        drive.set(self.rx[0], p)
        drive.set(self.rx[1], n)

    def observe(self, lines: Lines) -> None:
        self.cycle = lines.cycle
        for i, pad in enumerate(self.tx):
            v = lines.get(pad)
            if v and self._open[i] is None:
                self._open[i] = lines.cycle
            elif not v and self._open[i] is not None:
                self.out.append(Pulse(i + 1, self._open[i], lines.cycle))
                self._open[i] = None

    def sent_frames(self, since: int = 0) -> List[Frame]:
        """The frames the chip retransmitted, from cycle ``since``."""
        ps = sorted((p for p in self.out if p.start >= since),
                    key=lambda p: p.start)
        return read_frames(ps, gap=self.clocks(8.0))
