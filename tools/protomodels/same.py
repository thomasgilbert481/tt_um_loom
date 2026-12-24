"""Reference model: NOAA Weather Radio SAME / US Emergency Alert System headers.

Specific Area Message Encoding (SAME) starts every NOAA Weather Radio (NWR)
alert, and the Emergency Alert System (EAS) uses the same protocol on US
broadcast stations. Written from two free primary sources, read on
2026-12-24 (copies kept outside the repo):

* [CFR] 47 CFR 11.31, "EAS protocol", eCFR (current as of 2026-12-01).
  11.31(a)(1): AFSK at 520.83 bit/s, mark 2083.3 Hz, space 1562.5 Hz, mark
  and space time 1.92 ms; seven-bit ASCII with an eighth null bit.
  11.31(b): the dash and plus are reserved; unused characters are spaces; a
  call sign uses "/" for its dash. 11.31(c): the format
  "[PREAMBLE]ZCZC-ORG-EEE-PSSCCC+TTTT-JJJHHMM-LLLLLLLL-" three times with a
  one-second pause, the attention signal (853 and 960 Hz together, 8 to 25
  s), the message, then "[PREAMBLE]NNNN" three times; the preamble is
  sixteen bytes of 0xAB; up to 31 location codes; the field definitions.
  11.31(d) table 1: the originator codes; 11.31(e) table 2: the event codes.
* [NWSI] NWS Instruction 10-1712, "NOAA Weather Radio All Hazards (NWR)
  Specific Area Message Encoding (SAME)", 2022-04-20. A.1.1: one-second
  pause (+-5 %) between bursts. A.1.1.1: sixteen bytes of 0xAB, "the least
  significant bit (LSB) is sent first" for all bytes. A.1.1.2: bit period
  1920 us (+- 1 us), logic zero 1562.5 Hz, logic one 2083.3 Hz. A.1.2: no
  start, stop or parity bits, phase continuous at the bit boundary, the
  eighth bit always 0, a burst at most 268 bytes. A.2.9: +TTTT in 15-minute
  steps to one hour, then 30-minute steps. Appendix B.3: a receiver should
  confirm that two of the three headers are identical, else take each bit
  from two of the three copies. B.4: an EOM is valid on the preamble and at
  least one N.

What the model takes from them: a bit is 1.92 ms, so mark is exactly four
cycles of 2083 1/3 Hz and space exactly three of 1562.5 Hz; both tones start
a bit at the same phase, which is what makes the stream phase continuous.
The signal is modelled at logic level: a square wave whose edges are the
zero crossings of the tone (the program's output; a front-end filter makes
the sine). Here a bit starts with a rising edge and each cycle is a high
then a low half; a burst ends after its last low half, and silence (no
carrier) is a steady low.

Not checked: CFR 11.31 does not state the bit order (NWSI A.1.1.1 does);
the CFR's tolerance on the bit rate is not given (NWSI's +-1 us on 1920 us
is used); the one-second pause's tolerance is NWSI's +-5 %. The three-copy
vote follows NWSI B.3 (a recommendation, not a requirement).
"""

from __future__ import annotations

import dataclasses
import re
from collections import deque
from typing import List, Optional, Sequence, Tuple

from .bench import Drive, Model, PinSpec, pad_of
from .bell202 import EdgeRecorder, Wire  # noqa: F401  (generic pad models)

BIT_S = 1.92e-3                     # NWSI A.1.1.2; CFR 11.31(a)(1)
BIT_TOL_S = 1e-6                    # NWSI A.1.1.2: +- one microsecond
BAUD = 1.0 / BIT_S                  # 520.833... bit/s (CFR: 520.83)
MARK_HZ = 4.0 / BIT_S               # 2083.333... Hz (CFR: 2083.3), logic one
SPACE_HZ = 3.0 / BIT_S              # 1562.5 Hz, logic zero
UNITS = 24                          # a bit in 1/24 parts: the half-cycles are whole
MARK_HALF = 3                       # 1 / (2 * 2083.33 Hz) = 240 us = 3/24 bit
SPACE_HALF = 4                      # 1 / (2 * 1562.5 Hz) = 320 us = 4/24 bit
PAUSE_S = 1.0                       # CFR 11.31(c); NWSI A.1.1
PAUSE_TOL = 0.05                    # NWSI A.1.1: +-5 %
PREAMBLE = bytes([0xAB] * 16)       # CFR 11.31(c); NWSI A.1.1.1
EOM = b"NNNN"                       # CFR 11.31(c); NWSI A.1.6
MAX_BURST = 268                     # NWSI A.1.2: bytes in one burst, preamble included
MAX_LOCATIONS = 31                  # CFR 11.31(c); NWSI A.2.8
ORIGINATORS = ("EAS", "CIV", "WXR", "PEP")      # CFR 11.31(d)(1) table 1
EVENTS = frozenset((                            # CFR 11.31(e) table 2
    "EAN NIC NPT RMT RWT ADR AVW AVA BZW BLU CAE CDW CEM CFW CFA DSW EQW EVI "
    "EWW FRW FFW FFA FFS FLW FLA FLS HMW HWW HWA HUW HUA HLS LEW LAE MEP NMN "
    "TOE NUW DMO RHW SVR SVA SVS SPW SMW SPS SSA SSW TOR TOA TRW TRA TSW TSA "
    "VOW WSW WSA").split())


# ------------------------------------------------------------------ header
@dataclasses.dataclass(frozen=True)
class Header:
    """The fields of one header, CFR 11.31(c)."""

    org: str                        # ORG, table 1
    event: str                      # EEE, table 2
    locations: Tuple[str, ...]      # PSSCCC, 1 to 31
    purge: str                      # TTTT: hours and minutes, +HHMM
    issued: str                     # JJJHHMM: day of year, UTC hours, minutes
    sender: str                     # LLLLLLLL: eight characters


def check_purge(tttt: str) -> None:
    """+TTTT: 15-minute steps up to one hour, then 30-minute steps (CFR
    11.31(c), NWSI A.2.9; the upper limit is not checked: NWSI's footnote
    says it moves from 6 to 99 hours 30)."""
    if not re.fullmatch(r"\d{4}", tttt):
        raise ValueError("TTTT %r: four digits" % tttt)
    hh, mm = int(tttt[:2]), int(tttt[2:])
    steps = (0, 15, 30, 45) if hh == 0 else (0, 30)
    if mm not in steps or (hh == 0 and mm == 0):
        raise ValueError("TTTT %r: not a valid purge time" % tttt)


def check(h: Header) -> None:
    """Every field against CFR 11.31 and NWSI A.2; raises ValueError."""
    if h.org not in ORIGINATORS:
        raise ValueError("ORG %r not in table 1" % h.org)
    if h.event not in EVENTS:
        raise ValueError("EEE %r not in table 2" % h.event)
    if not 1 <= len(h.locations) <= MAX_LOCATIONS:
        raise ValueError("%d location codes: 1 to 31" % len(h.locations))
    for loc in h.locations:
        if not re.fullmatch(r"\d{6}", loc):          # P 0-9, SS, CCC
            raise ValueError("PSSCCC %r: six digits" % loc)
    check_purge(h.purge)
    m = re.fullmatch(r"(\d{3})(\d{2})(\d{2})", h.issued)
    if not m or not 1 <= int(m.group(1)) <= 366 or int(m.group(2)) > 23 \
            or int(m.group(3)) > 59:
        raise ValueError("JJJHHMM %r" % h.issued)
    if len(h.sender) != 8 or any(c in "-+" or not 32 <= ord(c) < 127
                                 for c in h.sender):
        raise ValueError("LLLLLLLL %r: eight printable characters, no - or +"
                         % h.sender)


def build(h: Header) -> bytes:
    """The header's ASCII bytes (no preamble), after ``check``."""
    check(h)
    text = "ZCZC-%s-%s-%s+%s-%s-%s-" % (h.org, h.event, "-".join(h.locations),
                                        h.purge, h.issued, h.sender)
    data = text.encode("ascii")
    assert len(PREAMBLE) + len(data) <= MAX_BURST
    return data


_HEADER = re.compile(r"ZCZC-([A-Z]{3})-([A-Z]{3})-((?:\d{6}-)*\d{6})\+(\d{4})-"
                     r"(\d{7})-([^-+]{8})-")


def parse(data: bytes) -> Header:
    """The fields of a received header (no preamble); raises ValueError on
    anything ``check`` would refuse, or on a byte with bit 7 set (A.1.2)."""
    if any(b & 0x80 for b in data):
        raise ValueError("a byte with its eighth bit set")
    m = _HEADER.fullmatch(data.decode("ascii"))
    if not m:
        raise ValueError("not a SAME header: %r" % data)
    h = Header(m.group(1), m.group(2), tuple(m.group(3).split("-")),
               m.group(4), m.group(5), m.group(6))
    check(h)
    return h


def vote(copies: Sequence[bytes]) -> bytes:
    """NWSI B.3: two identical copies win; else each bit from two of three.
    A bitwise two-of-three vote gives both (where two copies agree in every
    bit, it returns them). The length is the median of the three."""
    a, b, c = copies
    n = sorted(len(x) for x in copies)[1]
    pad = lambda x: x[:n] + bytes(max(0, n - len(x)))  # noqa: E731
    a, b, c = pad(a), pad(b), pad(c)
    return bytes((x & y) | (x & z) | (y & z) for x, y, z in zip(a, b, c))


# -------------------------------------------------------------------- AFSK
def bits_of(data: bytes) -> List[int]:
    """Eight bits a byte, least significant first (NWSI A.1.1.1), with no
    start, stop or parity bits (A.1.2)."""
    return [(b >> i) & 1 for b in data for i in range(8)]


def burst(payload: bytes) -> bytes:
    """One burst: the preamble, then the header or NNNN."""
    return PREAMBLE + payload


def burst_edges(bits: Sequence[int]) -> List[Tuple[int, int]]:
    """``(time, level)`` of every edge of a burst, the time in 1/24 bit from
    its start: each bit a rising edge, then a cycle of high and low halves of
    3 (mark, 1) or 4 (space, 0) units, 4 or 3 cycles; the last low half ends
    in silence, with no edge."""
    edges, t = [], 0
    for bit in bits:
        half, cycles = (MARK_HALF, 4) if bit else (SPACE_HALF, 3)
        for _ in range(cycles):
            edges.append((t, 1))
            edges.append((t + half, 0))
            t += 2 * half
        assert t % UNITS == 0
    return edges


def message_edges(bursts: Sequence[bytes], pause_units: int
                  ) -> List[Tuple[int, int]]:
    """The bursts one after another, each ``pause_units`` (1/24 bit) of
    silence after the last, in 1/24-bit units from the first burst's start."""
    edges, t = [], 0
    for b in bursts:
        bits = bits_of(burst(b))
        edges += [(t + u, v) for u, v in burst_edges(bits)]
        t += len(bits) * UNITS + pause_units
    return edges


@dataclasses.dataclass
class Burst:
    """One burst as received: its first edge, its end, and its bytes after
    the preamble (``None`` if the preamble was not found)."""

    start_s: float
    end_s: float
    data: Optional[bytes]


def demodulate(times: Sequence[float], bit_s: float = BIT_S) -> List[Burst]:
    """A reference receiver for a square wave starting low: bursts are
    separated by more than two bit times of silence; each half-period is mark
    if shorter than the midpoint of the two half-periods; a bit is complete
    when 24 units have passed (3 a mark half, 4 a space half), and is the
    tone that filled more of it. A burst's last half has no closing edge:
    the bits end at the last whole bit plus the final half. Bytes LSB first,
    the preamble checked and removed."""
    unit = bit_s / UNITS
    thresh = (MARK_HALF + SPACE_HALF) / 2.0 * unit
    groups: List[List[float]] = []
    for t in times:
        if not groups or t - groups[-1][-1] > 2 * bit_s:
            groups.append([])
        groups[-1].append(t)
    out = []
    for g in groups:
        halves = [b - a for a, b in zip(g, g[1:])]
        if halves:
            halves.append(halves[-1])             # the unterminated last half
        bits, acc, score = [], 0, 0
        for h in halves:
            mark = h < thresh
            acc += MARK_HALF if mark else SPACE_HALF
            score += MARK_HALF if mark else -SPACE_HALF
            if acc >= UNITS:
                bits.append(1 if score > 0 else 0)
                acc, score = acc - UNITS, 0
        nbytes = len(bits) // 8
        raw = bytes(sum(bits[8 * i + j] << j for j in range(8))
                    for i in range(nbytes))
        data = raw[len(PREAMBLE):] if raw[:len(PREAMBLE)] == PREAMBLE else None
        end = g[-1] + (halves[-1] if halves else 0.0)
        out.append(Burst(g[0], end, data))
    return out


class EdgeSource(Model):
    """Drives a pad low, then through ``edges`` (``(cycle, level)`` pairs),
    as a SAME transmitter's limited audio would (the decoder's input)."""

    def __init__(self, pin: PinSpec, edges: Sequence[Tuple[int, int]]) -> None:
        self.pad = pad_of(pin)
        self._next = deque(sorted(edges))
        self.level = 0
        self.end_cycle = self._next[-1][0] if self._next else 0

    def drive(self, drive: Drive, cycle: int) -> None:
        while self._next and self._next[0][0] <= cycle:
            self.level = self._next.popleft()[1]
        drive.set(self.pad, self.level)

    @property
    def done(self) -> bool:
        return not self._next
