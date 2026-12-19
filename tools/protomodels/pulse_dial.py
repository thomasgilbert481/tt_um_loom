"""Rotary-dial pulse dialing (loop-disconnect, decadic) reference models.

For firmware/pulse_dial_tx.loom and pulse_dial_rx.loom; written from the
sources below, never from the firmware. Every figure names where it was
read; those marked UNCHECKED were not read in a primary source.

* CEPT Recommendation T/CS 49-02 (Ostend 1979, revised 1982 and 1984;
  edition of 15 May 1986), "System L1 decadic pulsing interregister
  signalling", free from ETSI (etsi.org/deliver/cept/49/4902CS.PDF, read
  2026-12-19). It is written for dial pulses carried between a PABX and
  the network as tone-on pulses, but its limits are on the break periods
  of the dial pulses themselves:

  - section 2.1: adjacent digits are separated by an inter-digit pause,
    which "is not specified in this Recommendation" and is agreed between
    the parties;
  - section 2.2, Table 2 (sending): break 45 to 112 ms at 7 pulses a
    second, 45 to 81 at 9, 45 to 61 at 11, 45 to 52 at 12
    (:data:`SEND_TABLE`); a PABX that makes the digits itself sends either
    10 +- 0.5 pulses a second with a break of 60 to 68 % or 10 +- 1 with
    58 to 66 % (:data:`PABX_SEND`);
  - section 2.3, Table 3 (detecting): breaks of 35 to 122 ms at 7, 35 to 91
    at 9, 35 to 71 at 11 and 35 to 62 at 12 shall be accepted
    (:data:`RECV_TABLE`), adjacent pulses may differ in speed and length,
    and breaks shorter than 25 ms shall not be accepted
    (:data:`RECV_REJECT_MS`). The persistence time before a level is
    recognised is "not given in these specifications".

  The tables give four speeds only; for a speed between two columns
  :func:`table_window` interpolates the maximum linearly (this module's
  reading, not the Recommendation's).

* Linux DAHDI (github.com/asterisk/dahdi-linux, master, read 2026-12-19),
  an open-source exchange-side driver: include/dahdi/kernel.h lines 664 to
  666, the sender's defaults (break 50 ms, make 50 ms, 750 ms "between
  dial pulse digits"), lines 668 to 676 (a break is counted if 15 to 200
  ms, ``DAHDI_PULSETIMEOUT`` = 200 + 50); drivers/dahdi/dahdi-base.c lines
  8544 to 8556 (a break is measured when the line goes off hook again and
  counted if inside that window; a longer one is a flash), lines 10204 to
  10223 (the digit ends when the pulse timer, set to
  ``DAHDI_PULSETIMEOUT`` at each counted break, runs out; 10 breaks are 0,
  11 and 12 are * and #, more is an error), lines 3813 to 3818 (the
  sender: 0 is 10 breaks). That the pulse timer counts milliseconds (one
  decrement per 8-sample chunk at 8 kHz) is this module's reading of the
  receive path, UNCHECKED.

* Wikipedia, "Pulse dialing" (read 2026-12-19), a secondary source: most
  systems use 10 pulses a second; Bell System dials were adjusted to 9.5 to
  10.5 and the switches took 8 to 11; the UK Post Office standard was 10
  pulses a second (7 to 12 allowed) with a 66 % break (63 to 72 %); digit
  n is n pulses and 0 is ten (Sweden and New Zealand differ). All
  UNCHECKED against a primary source; the US 60/40 ratio of the task
  description is UNCHECKED too (Wikipedia does not give it).

* Contact bounce: no source read gives a figure for a dial's pulse
  contacts. :class:`Dial` chatters for a few milliseconds at each
  transition (``bounce_ms``), an UNCHECKED, deliberately harsh choice.

Logic levels are the chip's: the sender's ``BRK`` pin is 1 while it opens
the loop; the loop-current detector gives 1 while current flows (the loop
made). Times are in clocks; ``ms`` is clocks per millisecond (45 450 at the
signed-off 45.45 MHz; the RTL tests scale it down).
"""

from __future__ import annotations

import bisect
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from tools.protomodels.bench import Drive, Lines, Model, PinSpec, pad_of

# CEPT T/CS 49-02 Tables 2 and 3: speed (pulses a second) -> break (ms)
SEND_TABLE: Dict[int, Tuple[float, float]] = {
    7: (45.0, 112.0), 9: (45.0, 81.0), 11: (45.0, 61.0), 12: (45.0, 52.0)}
RECV_TABLE: Dict[int, Tuple[float, float]] = {
    7: (35.0, 122.0), 9: (35.0, 91.0), 11: (35.0, 71.0), 12: (35.0, 62.0)}
RECV_REJECT_MS = 25.0                   # 2.3: shorter breaks not accepted
# CEPT 2.2: digits made in the PABX: (speed range, break fraction range)
PABX_SEND = (((9.5, 10.5), (0.60, 0.68)), ((9.0, 11.0), (0.58, 0.66)))

# DAHDI kernel.h
DAHDI_BREAK_MS, DAHDI_MAKE_MS, DAHDI_AFTER_MS = 50.0, 50.0, 750.0
DAHDI_MIN_MS, DAHDI_MAX_MS = 15.0, 200.0
DAHDI_TIMEOUT_MS = DAHDI_MAX_MS + 50.0

# Wikipedia (UNCHECKED)
UK_SPEED, UK_BREAK = (7.0, 12.0), (0.63, 0.72)
BELL_SWITCH_SPEED = (8.0, 11.0)


def pulses_of(digit: int) -> int:
    """Breaks for a digit: 1..9 that many, 0 ten (DAHDI dahdi-base.c 3815;
    Wikipedia)."""
    if not 0 <= digit <= 9:
        raise ValueError(digit)
    return 10 if digit == 0 else digit


def digit_of(count: int) -> Optional[int]:
    """The digit a count of breaks is (DAHDI 10208 to 10221), or None."""
    if 1 <= count <= 9:
        return count
    return 0 if count == 10 else None


def table_window(table: Dict[int, Tuple[float, float]], pps: float) -> Tuple[float, float]:
    """The break window (ms) at ``pps`` from a CEPT table, interpolating the
    maximum between columns; ValueError outside 7..12."""
    speeds = sorted(table)
    if not speeds[0] <= pps <= speeds[-1]:
        raise ValueError("%.2f pulses a second is outside the table" % pps)
    for lo, hi in zip(speeds, speeds[1:]):
        if lo <= pps <= hi:
            f = (pps - lo) / (hi - lo)
            mx = table[lo][1] + f * (table[hi][1] - table[lo][1])
            return table[lo][0], mx
    return table[speeds[-1]]


# ------------------------------------------------------------- the dial
#: Chatter at each transition of a dial contact, ms after the transition:
#: the contact returns at the odd entries and settles at the even ones
#: (UNCHECKED: no source read gives a figure; harsh on purpose).
BOUNCE_MS = (0.5, 1.0, 1.8, 2.5)


class Dial:
    """A model dial's pulse contacts: the loop level (1 made) against time.

    ``pulses(start_ms, [(break_ms, make_ms), ...])`` schedules breaks;
    :meth:`dial` schedules digits at ``pps`` pulses a second with break
    fraction ``ratio`` and ``pause_ms`` between digits. Every nominal
    transition chatters as ``bounce_ms`` says (none if empty). ``breaks``
    keeps the nominal ``(start, length)`` of every break, in clocks.
    """

    def __init__(self, ms: float, bounce_ms: Sequence[float] = ()) -> None:
        self.ms = ms
        self.bounce_ms = tuple(bounce_ms)
        self._t: List[int] = []         # edge cycles, sorted
        self._v: List[int] = []         # level from that cycle on
        self.breaks: List[Tuple[int, int]] = []
        self.end = 0                    # cycle the last scheduled make starts

    def _edge(self, cycle: int, level: int) -> None:
        if self._t and cycle <= self._t[-1]:
            raise ValueError("edges out of order at %d" % cycle)
        self._t.append(cycle)
        self._v.append(level)

    def _transition(self, cycle: int, level: int) -> None:
        self._edge(cycle, level)
        for k, b in enumerate(self.bounce_ms):
            self._edge(cycle + int(round(b * self.ms)), level ^ ((k + 1) & 1))

    def pulses(self, start_ms: float, pulses: Sequence[Tuple[float, float]]) -> float:
        """Schedule breaks from ``start_ms``; returns the ms after the last
        make's length."""
        t = start_ms
        for brk, mk in pulses:
            a, b = int(round(t * self.ms)), int(round((t + brk) * self.ms))
            self._transition(a, 0)
            self._transition(b, 1)
            self.breaks.append((a, b - a))
            self.end = b
            t += brk + mk
        return t

    def dial(self, start_ms: float, digits: Sequence[int], pps: float = 10.0,
             ratio: float = 0.6, pause_ms: float = 750.0) -> float:
        """Schedule ``digits``; returns the ms when the last pause ends."""
        period = 1000.0 / pps
        brk, mk = ratio * period, (1 - ratio) * period
        t = start_ms
        for d in digits:
            n = pulses_of(d)
            t = self.pulses(t, [(brk, mk)] * (n - 1) + [(brk, pause_ms)])
        return t

    def level(self, cycle: int) -> int:
        i = bisect.bisect_right(self._t, cycle) - 1
        return 1 if i < 0 else self._v[i]


# ------------------------------------------------------------- the line
class LoopLine(Model):
    """The subscriber loop between a sender and a loop-current detector.

    Current flows (level 1) when the dial's contacts (``dial``, or none)
    are made and the chip's ``brk`` pin, if given, is 0. The level drives
    the chip's ``loop`` input, if given. Edges are recorded in clocks:
    ``brk_edges`` of the chip's pin, ``loop_edges`` of the current.
    """

    def __init__(self, ms: float, brk: Optional[PinSpec] = None,
                 loop: Optional[PinSpec] = None, dial: Optional[Dial] = None) -> None:
        self.ms = ms
        self.brk = pad_of(brk) if brk is not None else None
        self.loop = pad_of(loop) if loop is not None else None
        self.dial = dial
        self._brk = 0
        self.brk_edges: List[Tuple[int, int]] = []
        self.loop_edges: List[Tuple[int, int]] = []
        self._level = 1

    def current(self, cycle: int) -> int:
        made = self.dial.level(cycle) if self.dial is not None else 1
        return made & (self._brk ^ 1)

    def drive(self, drive: Drive, cycle: int) -> None:
        if self.loop is not None:
            drive.set(self.loop, self.current(cycle))

    def observe(self, lines: Lines) -> None:
        cur = self.current(lines.cycle)
        if cur != self._level:
            self._level = cur
            self.loop_edges.append((lines.cycle, cur))
        if self.brk is not None:
            b = lines.get(self.brk)
            if b != self._brk:
                self._brk = b
                self.brk_edges.append((lines.cycle, b))


# ------------------------------------------------------------- analysis
@dataclass
class Train:
    """One digit as seen on a line: break lengths, the makes between them,
    all in clocks, and the cycles of the first break's start and the last
    break's end."""

    breaks: List[int] = field(default_factory=list)
    makes: List[int] = field(default_factory=list)
    start: int = 0
    end: int = 0

    @property
    def count(self) -> int:
        return len(self.breaks)


def clean(edges: Sequence[Tuple[int, int]], ms: float, persist_ms: float,
          level0: int = 1) -> List[Tuple[int, int]]:
    """``edges`` (cycle, level) debounced: a change counts only from an
    edge after which the new level holds ``persist_ms`` or more, and is
    dated at that edge (where the chatter settled). Shorter excursions
    either way are dropped."""
    out: List[Tuple[int, int]] = []
    level = level0
    for k, (c, v) in enumerate(edges):
        nxt = edges[k + 1][0] if k + 1 < len(edges) else None
        if v != level and (nxt is None or nxt - c >= persist_ms * ms):
            out.append((c, v))
            level = v
    return out


def trains(edges: Sequence[Tuple[int, int]], ms: float, pause_ms: float,
           break_level: int = 0, persist_ms: float = 0.0) -> List[Train]:
    """Digits from a line's edges: a break is ``break_level`` (0 on the
    loop current, 1 on the sender's BRK pin); a make of ``pause_ms`` or
    more ends a digit. With ``persist_ms`` the edges are debounced first."""
    if persist_ms:
        edges = clean(edges, ms, persist_ms, level0=break_level ^ 1)
    out: List[Train] = []
    cur: Optional[Train] = None
    start = None
    for c, v in edges:
        if v == break_level:
            if cur is not None and c - cur.end >= pause_ms * ms:
                out.append(cur)
                cur = None
            if cur is not None:
                cur.makes.append(c - cur.end)
            start = c
        elif start is not None:
            if cur is None:
                cur = Train(start=start)
            cur.breaks.append(c - start)
            cur.end = c
            start = None
    if cur is not None:
        out.append(cur)
    return out


def check_send(digits: Sequence[Train], ms: float, speed: Tuple[float, float],
               ratio: Tuple[float, float], pause_min_ms: float) -> List[str]:
    """Problems with a sent digit train: every pulse (a break and the make
    after it) inside ``speed`` (pulses a second) and ``ratio`` (break
    fraction), every break inside CEPT Table 2 at its speed, the last
    break of a digit as long as the one before it, and every inter-digit
    pause at least ``pause_min_ms``. Empty when all is well."""
    bad = []
    for n, d in enumerate(digits):
        for i, br in enumerate(d.breaks):
            if i < len(d.makes):
                period = br + d.makes[i]
                pps = 1000.0 * ms / period
                frac = br / period
                if not speed[0] <= pps <= speed[1]:
                    bad.append("digit %d pulse %d: %.3f pulses a second" % (n, i, pps))
                if not ratio[0] <= frac <= ratio[1]:
                    bad.append("digit %d pulse %d: break %.4f" % (n, i, frac))
                lo, hi = table_window(SEND_TABLE, min(max(pps, 7.0), 12.0))
                if not lo <= br / ms <= hi:
                    bad.append("digit %d pulse %d: break %.2f ms outside Table 2"
                               % (n, i, br / ms))
            elif i and br != d.breaks[i - 1]:
                bad.append("digit %d: last break %d clocks, not %d" % (n, br, d.breaks[i - 1]))
        if n + 1 < len(digits):
            gap = (digits[n + 1].start - d.end) / ms
            if gap < pause_min_ms:
                bad.append("pause after digit %d: %.2f ms" % (n, gap))
    return bad


def receive(edges: Sequence[Tuple[int, int]], ms: float, persist_ms: float = 5.0,
            accept_ms: Tuple[float, float] = (RECV_REJECT_MS, RECV_TABLE[7][1]),
            end_ms: float = DAHDI_TIMEOUT_MS) -> List[Tuple[int, bool]]:
    """A reference receiver on loop-current edges: debounced by
    ``persist_ms``, a digit's count of breaks inside ``accept_ms`` and
    whether any break fell outside it, the digit ending on a make of
    ``end_ms`` (DAHDI's 250 ms by default)."""
    out = []
    for t in trains(edges, ms, end_ms, break_level=0, persist_ms=persist_ms):
        ok = [accept_ms[0] <= b / ms <= accept_ms[1] for b in t.breaks]
        out.append((sum(ok), not all(ok)))
    return out
