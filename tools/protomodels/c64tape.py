"""Commodore 64 Datasette (KERNAL tape format): encoder, decoder, pin models.

Written from the format's descriptions and the KERNAL source, never from the
firmware (``firmware/c64tape_save.loom``, ``firmware/c64tape_load.loom``).
Sources, read 2026-12-21:

* [KERNAL] the C64 KERNAL source with Commodore's own comments, as collected
  in mist64/c64ref, ``src/c64disasm/c64disasm_cbm.txt``. WRITE ($FBA6): the
  bit in carry picks the timer value, short for a clear bit; the second
  pulse of each "dipole" flips the bit (WRTN2, $FBFD), so a 0 is short then
  medium and a 1 medium then short. WRTN ($FBCD): "WRITE A LONG BIT" then
  WRTW (a medium) before every byte: the byte marker. NEWCH ($FB97): "SET
  UP FOR 8 BITS+PARITY". WRT4 ($FC4E): the parity bit is PRTY EOR #1. WRTS
  ($FC16): nine countdown characters (CNTDN 9 .. 1), ORA #$80 while FSBLK is
  2 (the first copy). WRT7 ($FC3F): "UPDATE BCC", the XOR of the data bytes,
  written after the last one. WRTL3 ($FBC8) and WRTN: at the end a long,
  then WRNC/WREND ($FC57): "PUT 80 CASSETTE SYNCS AT END" (short pulses),
  after which a second copy follows if FSBLK is not yet 0 ($FC84). Leader
  counts: LDA #$69 into SHCNH before a header ($F7BA), LDA #20 "BETWEEN
  BLOCK SHORTS" (TWRT, $F867); WRTZ ($FC6A) counts one per low half-wave and
  256 per SHCNH step, so 0x6A x 256 = 27136 and 21 x 256 = 5376 (my count
  from the listing, unchecked on a real machine).
* [WIKI] C64-Wiki, "Datassette Encoding": every pulse is "one full period";
  NTSC short 2840 Hz (176 us high, 176 us low), medium 1953 Hz, long 1488
  Hz; PAL halves 182.7, 265.7 and 348.8 us; LSB first; byte duration 8.96 ms;
  "write pulses are timed between rising edges, read pulses between falling
  edges", the read signal being inverted.
* [ROMTXT] "ROM Loader" (R. Storer, B. Castricum, T. Kac), geocities.ws/
  SiliconValley/Platform/8224/c64tape/rom.txt: header leader "around 25000"
  waves, data "around 6000", 79 before each repeat, trailer "78 or 79"
  (measured on tapes; the KERNAL listing gives 80, used here).

A pulse here is one whole period. The write line rises at the start of each
pulse and falls halfway through it; the read line is that signal inverted
(it falls where the write line rises). Lengths are in microseconds.
"""

from __future__ import annotations

import dataclasses
import random
from typing import List, Optional, Sequence

from .bench import Drive, Lines, Model, PinSpec, pad_of


@dataclasses.dataclass(frozen=True)
class Timings:
    """Whole periods in microseconds [WIKI, NTSC nominal] and counts [KERNAL]."""

    short: float = 1e6 / 2840 * 1.0     # 352.1
    medium: float = 1e6 / 1953          # 512.0
    long: float = 1e6 / 1488            # 672.0
    leader_header: int = 27136
    leader_data: int = 5376
    gap: int = 80


NTSC = Timings()
#: nominal periods, rounded as the program header states them (us)
NOMINAL_US = (352.0, 512.0, 672.0)
#: [WIKI] byte duration: marker + nine bit pairs
BYTE_US = 8960.0


def parity_bit(byte: int) -> int:
    """1 XOR the eight bits [KERNAL WRT4]: the nine bits have odd parity."""
    return 1 ^ (bin(byte & 0xFF).count("1") & 1)


def checksum(data: Sequence[int]) -> int:
    """The XOR of the data bytes [KERNAL WRT7]."""
    x = 0
    for b in data:
        x ^= b & 0xFF
    return x


def countdown(first: bool) -> List[int]:
    """$89 .. $81 for the first copy, $09 .. $01 for the second [KERNAL WRTS]."""
    return [(0x80 if first else 0) | c for c in range(9, 0, -1)]


def byte_symbols(byte: int) -> str:
    """'L','M' marker, then nine bits LSB first (8 data, parity), each 'SM'
    for 0 or 'MS' for 1."""
    out = "LM"
    bits = [(byte >> i) & 1 for i in range(8)] + [parity_bit(byte)]
    for b in bits:
        out += "MS" if b else "SM"
    return out


def copy_symbols(data: Sequence[int], first: bool, gap: int = 80) -> str:
    """One copy: countdown, data, checksum, the end mark's long, ``gap`` shorts."""
    out = ""
    for b in countdown(first) + [d & 0xFF for d in data] + [checksum(data)]:
        out += byte_symbols(b)
    return out + "L" + "S" * gap


def block_symbols(data: Sequence[int], leader: int, gap: int = 80) -> str:
    """A whole block as written: the leader, then both copies."""
    return "S" * leader + copy_symbols(data, True, gap) + copy_symbols(data, False, gap)


def periods(symbols: str, t: Timings = NTSC, nominal: bool = True) -> List[float]:
    """Symbols to periods in us (``nominal``: 352, 512, 672 exactly)."""
    s, m, l = NOMINAL_US if nominal else (t.short, t.medium, t.long)
    table = {"S": s, "M": m, "L": l}
    return [table[c] for c in symbols]


def vary(ps: Sequence[float], k: float = 1.0, jitter: float = 0.0,
         seed: int = 1) -> List[float]:
    """Every period times ``k`` (above 1: the tape runs slow), each moved by
    an independent uniform error of up to ``jitter`` us."""
    rng = random.Random(seed)
    return [p * k + (rng.uniform(-jitter, jitter) if jitter else 0.0) for p in ps]


# ------------------------------------------------------------------ decoder
def classify(ps: Sequence[float], t: Timings = NTSC, tol: float = 0.1) -> str:
    """Periods (us) to 'S', 'M', 'L', or '?' when none is within ``tol``
    (relative) of its nominal length: the format's own rule, not a loader's."""
    out = ""
    for p in ps:
        for c, n in zip("SML", NOMINAL_US):
            if abs(p / n - 1.0) <= tol:
                out += c
                break
        else:
            out += "?"
    return out


@dataclasses.dataclass
class Copy:
    """One copy read by :func:`decode`."""

    leader: int                     # short pulses before its first marker
    countdown: List[int]
    bytes: List[int]                # data then checksum, as read
    parity_ok: bool
    ended: bool                     # its end mark (long, short) was read
    error: Optional[str] = None

    @property
    def first(self) -> bool:
        return bool(self.countdown) and self.countdown[0] & 0x80 != 0

    @property
    def ok(self) -> bool:
        return (self.ended and self.error is None and self.parity_ok
                and self.countdown == countdown(self.first)
                and len(self.bytes) >= 1 and checksum(self.bytes) == 0)


def decode(symbols: str, min_leader: int = 4) -> List[Copy]:
    """Every copy in a symbol string: a run of at least ``min_leader`` shorts,
    then bytes (marker 'LM' and nine pairs) until the end mark 'LS'."""
    out: List[Copy] = []
    i, n = 0, len(symbols)
    while i < n:
        run = 0
        while i < n and symbols[i] == "S":
            run, i = run + 1, i + 1
        if i >= n:
            break
        if run < min_leader or symbols[i] != "L":
            i += 1
            continue
        got: List[int] = []
        par, ended, err = True, False, None
        while True:
            mk = symbols[i:i + 2]
            if mk == "LS":
                ended, i = True, i + 1          # the short is the trailer's first
                break
            if mk != "LM" or i + 20 > n:
                err = "no marker at %d" % i
                break
            pairs = symbols[i + 2:i + 20]
            bits = []
            for j in range(0, 18, 2):
                pr = pairs[j:j + 2]
                if pr not in ("SM", "MS"):
                    err = "pair %r at %d" % (pr, i + 2 + j)
                    break
                bits.append(1 if pr == "MS" else 0)
            if err:
                break
            byte = sum(b << k for k, b in enumerate(bits[:8]))
            par = par and bits[8] == parity_bit(byte)
            got.append(byte)
            i += 20
        out.append(Copy(run, got[:9], got[9:], par, ended, err))
        if err:
            i += 1
    return out


# --------------------------------------------------------------- pin models
def write_edges(ps: Sequence[float], start: int, clock_hz: float) -> List[tuple]:
    """The write line for periods ``ps`` (us) from ``start``: (cycle, level),
    a rise at each period's start, a fall halfway, a fall after the last."""
    out, at = [], 0.0
    cyc = lambda us: start + int(round(us * clock_hz / 1e6))
    for p in ps:
        out += [(cyc(at), 1), (cyc(at + p / 2.0), 0)]
        at += p
    return out


class EdgeRecorder(Model):
    """Every change of one pad: ``edges`` holds ``(cycle, level)``, the cycle
    being the first with the new level. The level before the first is 0."""

    def __init__(self, pin: PinSpec) -> None:
        self.pad = pad_of(pin)
        self.level = 0
        self.edges: List[tuple] = []

    def observe(self, lines: Lines) -> None:
        level = lines.get(self.pad)
        if level != self.level:
            self.edges.append((lines.cycle, level))
            self.level = level

    def rises(self) -> List[int]:
        return [c for c, v in self.edges if v]


class ReadSource(Model):
    """The Datassette's read line on an input pad: the write signal inverted
    [WIKI], so high at rest, falling where a written pulse starts."""

    def __init__(self, pin: PinSpec) -> None:
        self.pad = pad_of(pin)
        self.level = 1
        self.edges: List[tuple] = []
        self._next = 0

    def play(self, ps: Sequence[float], start: int, clock_hz: float) -> int:
        """Queue periods (us) from cycle ``start``; returns the last edge's cycle."""
        new = [(c, 1 - v) for c, v in write_edges(ps, start, clock_hz)]
        assert not self.edges or new[0][0] > self.edges[-1][0]
        self.edges += new
        return new[-1][0]

    def drive(self, drive: Drive, cycle: int) -> None:
        while self._next < len(self.edges) and self.edges[self._next][0] <= cycle:
            self.level = self.edges[self._next][1]
            self._next += 1
        drive.set(self.pad, self.level)


class Deck(Model):
    """The saver's write pin recorded and played back into the loader's read
    pin: inverted [WIKI], one clock later."""

    def __init__(self, src: PinSpec, dst: PinSpec) -> None:
        self.src, self.dst = pad_of(src), pad_of(dst)
        self.level = 1

    def drive(self, drive: Drive, cycle: int) -> None:
        drive.set(self.dst, self.level)

    def observe(self, lines: Lines) -> None:
        self.level = 1 - lines.get(self.src)
