"""HP-IL (Hewlett-Packard Interface Loop) at the logic side of the line
interface: a model controller around the loop, for firmware/hpil_device.loom.

Written from the protocol's sources, not from the firmware.

Sources. [IS] is HP, "The HP-IL Interface Specification", 82166-90017
(1982); [UM] the HP 1LB3 HP-IL integrated circuit user's manual; [TG] the
HP 82166C HP-IL Interface Kit Technical Guide.

* Frame: 11 bits, three control bits C2 C1 C0 then eight data bits, most
  significant first; the first bit is the sync bit. [IS] section 3.2,
  figure 3-2, p. 3-3.
* Bits: a 1 is a positive pulse then a negative pulse, a 0 the reverse, the
  two back to back ([IS] section 1.3, p. 1-8; figure 3-1, p. 3-2). The sync
  bit is four back-to-back pulses, H L H L for a 1 and L H L H for a 0
  ([IS] figure 3-1; section 3.3, p. 3-3).
* Timing: [IS] figure 3-3, p. 3-4, and section 3.3.1, p. 3-5. A pulse (TW)
  is 950 to 1500 ns, nominally 1 us, and within a frame no pulse is more
  than 10% from the frame's mean width. The idle (TI) from a bit's last
  pulse to the next bit is 1.9 to 10 us. Frames are at least 5 us apart.
  :data:`REST_US` sweeps both ends of TI and the typical 2 us (a 4 us bit,
  [IS] p. 1-9).
* Input filtering: [IS] section 3.4.4, figure 3-10, p. 3-14: one extra
  ringing pulse after a bit is ignored, H L H reads as 1, L H L as 0. The
  ``ring`` fault of :func:`pulses` sends one.
* Frame classes: pyILPer, ``pyilper/pildevbase.py``, ``process()`` lines
  256-261: DOE when ``frame & 0x400 == 0``, CMD when ``frame & 0x700 ==
  0x400``, RDY when it is ``0x500``; IDY is ``0x600`` (line 274, a comment).
* AUTO ADDRESS: the same file, ``__do_rdy__``: a RDY frame whose low byte
  ``n`` is above 127 and below ``0x80 + 31`` is AAD; a device with no
  address keeps ``n`` as its address and returns ``frame + 1``. Every
  other frame an unaddressed device returns unchanged (``return(frame)``).

At the logic side of the 1LB3 the two polarities are taken as two lines,
high while a pulse lasts: :class:`HpilLoop` drives the chip's two inputs and
records its two outputs. That is an inference: [UM] table 4-1, p. 4-4,
gives the chip two receive inputs and two transmit outputs, and [TG]
figure 1 feeds the inputs from a pulse transformer; neither states the
logic levels this model uses.

:func:`spec_faults` holds what the chip sends to TW and TI.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

from tools.protomodels.bench import Drive, Lines, Model, PinSpec, pad_of

CLOCK_HZ = 45_450_000       # the signed-off clock
PULSE_US = 1.0              # TW nominal ([IS] figure 3-3)
TW_US = (0.95, 1.5)         # TW minimum and maximum ([IS] figure 3-3)
TI_US = (1.9, 10.0)         # TI minimum and maximum ([IS] figure 3-3)
REST_US = (1.9, 2.0, 10.0)  # TI swept: both ends and the typical 2 us
FRAME_GAP_US = 250.0        # frame start to frame start: 4 kframe/s, inside
                            # the 3-5 kbyte/s typical of [IS] p. 1-9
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
    both lines at once (polarity 3); ``("ring", k)`` bit k is followed back
    to back by one ringing pulse of its first pulse's polarity ([IS] 3.4.4:
    not a fault, the bit reads as before)."""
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
        elif kind == "ring":
            out[k].append(out[k][0])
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


def spec_faults(frame: "Frame", clock_hz: int = CLOCK_HZ) -> List[str]:
    """What a sent frame breaks of [IS] figure 3-3: every pulse within TW,
    within 10% of the frame's mean width, the pulses of a bit back to back
    (a gap under 0.2 us), the idle after every bit but the last within TI,
    and bits of four pulses (the sync, first) then two. Empty when the frame
    keeps them all."""
    us = 1e6 / clock_hz
    ps = frame.pulses
    out = []
    mean = sum(p.width for p in ps) / len(ps)
    for i, p in enumerate(ps):
        w = p.width * us
        if not TW_US[0] <= w <= TW_US[1]:
            out.append("pulse %d is %.3f us, outside TW" % (i, w))
        if abs(p.width - mean) > 0.1 * mean:
            out.append("pulse %d is more than 10%% from the mean" % i)
    bitlens, n = [], 1
    for a, b in zip(ps, ps[1:]):
        gap = (b.start - a.end) * us
        if gap < 0.2:
            n += 1
            continue
        bitlens.append(n)
        n = 1
        if not TI_US[0] <= gap <= TI_US[1]:
            out.append("idle %.3f us after bit %d, outside TI"
                       % (gap, len(bitlens) - 1))
    bitlens.append(n)
    if bitlens != [4] + [2] * 10:
        out.append("bits of %s pulses" % bitlens)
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
             rest_us: float = 2.0, fault=None) -> int:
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
