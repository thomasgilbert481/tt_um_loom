"""Reference model: NAVTEX, the SITOR mode B (CCIR 476 FEC) data link, at baseband.

NAVTEX broadcasts maritime safety information on 518 kHz as narrow-band
direct-printing telegraphy in the collective B-mode. Written from three free
ITU-R recommendations, downloaded from itu.int and read on 2026-12-24
(copies kept outside the repo):

* [M476] ITU-R M.476-5 (1995), "Direct-printing telegraph equipment in the
  maritime mobile service". Annex 1 sec 1.2: 100 Bd, the modulation clock
  better than 30 parts in 10^6. Sec 1.4: F1B/J2B, a 170 Hz shift (the RF
  side, not modelled here). Table 1: the 32 traffic signals, each an
  International Telegraph Alphabet No. 2 combination and its emitted 7-unit
  signal; note 1: "B represents the higher emitted frequency and Y the
  lower". Table 2: the service signals; phasing signal 1 is idle signal
  alpha (BBBBYYY), phasing signal 2 is signal repetition (YBBYYBB).
  Sec 3.2.1.1: each character twice, the first transmission (DX) followed
  by four other characters, then the retransmission (RX), "280 ms time
  space". Sec 3.2.1.2: phasing signal 1 in the RX and phasing signal 2 in
  the DX position, at least four pairs. Sec 3.2.4.1: the receiver prints an
  unmutilated DX or RX character, or an error symbol or space if both are
  mutilated. Sec 3.2.7.2: the end of emission signal is three consecutive
  idle signals alpha in the DX position only, immediately after the last
  traffic signal in the DX position.
* [M625] ITU-R M.625-4 (2012), the same system for new equipment. Table 1
  is M.476's (checked entry by entry) and its note 3 gives the bit order:
  "The bit in bit position 1 is transmitted first; B = 0, Y = 1". Sec 4.2:
  the DX/RX rule, "280 ms (4 x 70 ms)". Sec 4.3: use the unmutilated copy;
  "When both signals appear as unmutilated but different, then both
  signals should be considered as mutilated". Sec 4.4.2: at least sixteen
  phasing pairs. Sec 4.4.3: the receiver phases on phasing signal 1 then 2
  (or 2 then 1), phasing 2 marking DX and phasing 1 marking RX, and at
  least two further phasing signals in position. Sec 4.6.2: during breaks
  in the information flow the sender sends phasing signals 1 and 2 in the
  RX and DX positions. Sec 4.6.5: print combination No. 31 (space) or a
  user-defined error character when both copies are mutilated or differ.
  Sec 4.6.7.1: end with at least 2 s of consecutive idle signals alpha.
* [M540] ITU-R M.540-2 (1990), NAVTEX operational and technical
  characteristics. Annex II sec 2: the collective B-mode of M.476/M.625.
  Sec 3, Figure 1: phasing signals for at least 10 s, ZCZC, one space,
  B1B2B3B4, carriage return + line feed, the message, NNNN, carriage
  return + 2 line feeds, and at the end idle signals alpha for at least
  2 s. B1: a letter A-Z for the transmitter area; B2: a letter A-Z for the
  message type; B3B4: a two-figure serial number (sec 2.2). Sec 7: extra
  (redundant) letter and figure shifts in the message.

What the model takes from them. A signal is seven bits, bit position 1
first; a bit is 10 ms. A signal is held here as an integer with bit
position 1 in bit 0 and Y = 1, so every valid signal has exactly three 1
bits (the 3Y/4B ratio, M476 sec 3.2.3.2). The emission is a sequence of
signal slots, DX and RX alternating, DX first; the RX slot after DX(k)
carries the repeat of DX(k-2), which puts the repeat of a signal five slots
(35 bits, 350 ms start to start, 280 ms after the DX copy ends) after it.
An RX slot whose DX(k-2) was phasing signal 2, or before the first DX, sends
phasing signal 1 (M476 Figure 3 shows the RX lane in phasing signal 1 until
the first traffic repeats arrive). The emission ends after the last DX
signal of the end of emission, so the RX copies of the end signal's alphas
are not sent (M476 3.2.7.2, "in the DX position only").

Baseband, stated: the model is the 100 Bd bit stream as a logic level
(B = 0, Y = 1, M625 Table 1 note 3). The 170 Hz FSK, the 518 kHz carrier
and the 1700 Hz audio centre (M476 sec 1.4) are out of scope.

Not checked against a document: the line level when no emission is going
(the programs hold 0 with the key output low; there is no carrier then);
the order "ZCZC" after phasing without the CR LF that M625 4.6.1 puts
before the first traffic signals (M540 Figure 1, the NAVTEX format, is
followed: it has no CR LF before ZCZC).
"""

from __future__ import annotations

import dataclasses
from typing import Iterable, List, Optional, Sequence, Tuple

from . import baudot
from .bench import Drive, Lines, Model, PinSpec, pad_of

BAUD = 100                          # M476 Annex 1 sec 1.2
BIT_S = 1.0 / BAUD                  # 10 ms
CLOCK_TOL = 30e-6                   # M476 sec 1.2: better than 30 in 10^6
SIGNAL_BITS = 7                     # M476 sec 1.1: the 7-unit code
SIGNAL_S = SIGNAL_BITS * BIT_S      # 70 ms (M625 4.2: 4 x 70 ms)
ONES = 3                            # Y elements in a valid signal (3Y/4B)
RX_LAG = 5                          # slots from DX(k) to its RX (M476 3.2.1.1)
GAP_S = 0.280                       # M476 3.2.1.1, M625 4.2
MIN_PHASING_PAIRS = 16              # M625 4.4.2 (M476 3.2.1.2 says four)
NAVTEX_PHASING_S = 10.0             # M540 Annex II Figure 1: at least 10 s
NAVTEX_END_S = 2.0                  # M540 Figure 1, M625 4.6.7.1: at least 2 s
END_ALPHAS = 3                      # M476 3.2.7.2: three alphas in DX


def signal(text: str) -> int:
    """A 7-unit signal written as in the Tables ("BBBYYYB": position 1
    first) as an integer: position 1 in bit 0, B = 0, Y = 1 (M625 Table 1
    note 3)."""
    assert len(text) == SIGNAL_BITS and set(text) <= {"B", "Y"}
    return sum(1 << i for i, ch in enumerate(text) if ch == "Y")


def ita2_code(text: str) -> int:
    """An ITA2 combination written as in the Tables ("ZZAAA": element 1
    first) as baudot.py holds it: element 1 in bit 0, Z (stop polarity) = 1."""
    assert len(text) == 5 and set(text) <= {"A", "Z"}
    return sum(1 << i for i, ch in enumerate(text) if ch == "Z")


# M476-5 Table 1 (= M625-4 Table 1), combinations No. 1 to 32 in order:
# (ITA2 code, emitted 7-unit signal). 1-26 are A-Z; 27 CR, 28 LF, 29 letter
# shift, 30 figure shift, 31 space, 32 unperforated tape.
_TABLE1 = """
ZZAAA BBBYYYB  ZAAZZ YBYYBBB  AZZZA BYBBBYY  ZAAZA BBYYBYB  ZAAAA YBBYBYB
ZAZZA BBYBBYY  AZAZZ BYBYBBY  AAZAZ BYYBYBB  AZZAA BYBBYYB  ZZAZA BBBYBYY
ZZZZA YBBBBYY  AZAAZ BYBYYBB  AAZZZ BYYBBBY  AAZZA BYYBBYB  AAAZZ BYYYBBB
AZZAZ BYBBYBY  ZZZAZ YBBBYBY  AZAZA BYBYBYB  ZAZAA BBYBYYB  AAAAZ YYBYBBB
ZZZAA YBBBYYB  AZZZZ YYBBBBY  ZZAAZ BBBYYBY  ZAZZZ YBYBBBY  ZAZAZ BBYBYBY
ZAAAZ BBYYYBB  AAAZA YYYBBBB  AZAAA YYBBYBB  ZZZZZ YBYBBYB  ZZAZZ YBBYBBY
AAZAA YYBBBYB  AAAAA YBYBYBB
""".split()
TABLE1: List[Tuple[int, int]] = [(ita2_code(a), signal(s))
                                 for a, s in zip(_TABLE1[0::2], _TABLE1[1::2])]
ENCODE = {code: sig for code, sig in TABLE1}        # ITA2 -> 7-unit
DECODE = {sig: code for code, sig in TABLE1}        # 7-unit -> ITA2

# M476-5 Table 2, the service signals (mode B names in the last column).
ALPHA = signal("BBBBYYY")           # idle signal alpha = phasing signal 1
BETA = signal("BBYYBBY")            # idle signal beta
REP = signal("YBBYYBB")             # signal repetition = phasing signal 2
PHASING1, PHASING2 = ALPHA, REP

CR = baudot.lookup("\r")[0]
LF = baudot.lookup("\n")[0]
SPACE_CODE = baudot.lookup(" ")[0]  # combination 31: M625 4.6.5's error print


def weight(sig: int) -> int:
    return bin(sig & 0x7F).count("1")


def valid(sig: int) -> bool:
    """Unmutilated: exactly three Y (1) elements in seven (constant ratio)."""
    return 0 <= sig < 1 << SIGNAL_BITS and weight(sig) == ONES


# ------------------------------------------------------------ transmitter
def dx_signals(codes: Iterable[int], phasing_pairs: int = MIN_PHASING_PAIRS,
               end_alphas: int = END_ALPHAS) -> List[int]:
    """The DX lane of one emission: phasing signal 2 for ``phasing_pairs``
    (M476 3.2.1.2), the ITA2 ``codes`` as Table 1 signals, then
    ``end_alphas`` idle signals alpha (M476 3.2.7.2)."""
    return ([PHASING2] * phasing_pairs + [ENCODE[c] for c in codes]
            + [ALPHA] * end_alphas)


def emission(dx: Sequence[int]) -> List[Tuple[str, int]]:
    """``[("DX" | "RX", signal)]`` in time order. The RX slot after DX(k)
    repeats DX(k-2) (M476 3.2.1.1: four other signals between the copies),
    or sends phasing signal 1 where DX(k-2) was phasing signal 2 or does
    not exist (3.2.1.2, Figure 3). The emission ends with the last DX
    signal (3.2.7.2: the end alphas in the DX position only)."""
    slots: List[Tuple[str, int]] = []
    for k, sig in enumerate(dx):
        slots.append(("DX", sig))
        if k == len(dx) - 1:
            break
        old = dx[k - 2] if k >= 2 else PHASING2
        slots.append(("RX", PHASING1 if old == PHASING2 else old))
    return slots


def bits_of(signals: Iterable[int]) -> List[int]:
    """The line bits, bit position 1 of each signal first (M625 note 3)."""
    return [(s >> i) & 1 for s in signals for i in range(SIGNAL_BITS)]


def navtex_text(b1: str, b2: str, serial: int, body: str) -> str:
    """One NAVTEX message as text, M540 Annex II Figure 1: ZCZC, one space,
    B1B2B3B4, CR LF, the message, NNNN, CR and two LF. ``body`` carries its
    own line ends."""
    assert len(b1) == len(b2) == 1 and b1.isupper() and b2.isupper()
    assert 0 <= serial <= 99                    # M540 2.2: two figures
    return "ZCZC %s%s%02d\r\n%sNNNN\r\n\n" % (b1, b2, serial, body)


def navtex_codes(text: str) -> List[int]:
    """ITA2 codes with the shifts (baudot.encode, ITU-T S.1 4.4); every
    character must have a code."""
    codes, dropped = baudot.encode(text)
    assert not dropped, dropped
    return codes


# --------------------------------------------------------------- receiver
@dataclasses.dataclass
class Decision:
    """One DX position's outcome: ``sig`` the chosen signal (None: both
    copies mutilated or different, M625 4.6.5), ``source`` "DX", "RX" or
    "" for an error."""

    sig: Optional[int]
    source: str


def choose(dx: int, rx: Optional[int]) -> Decision:
    """M625 4.3 / 4.6.5 (M476 3.2.4.1): the unmutilated copy; both
    mutilated, or both unmutilated but different, is an error. ``rx`` None
    is a copy that was never sent (mutilated)."""
    dv, rv = valid(dx), rx is not None and valid(rx)
    if dv and rv:
        return Decision(dx, "DX") if dx == rx else Decision(None, "")
    if dv:
        return Decision(dx, "DX")
    if rv:
        return Decision(rx, "RX")
    return Decision(None, "")


def phase(slots: Sequence[int]) -> Optional[int]:
    """The index of the first DX slot after phasing is found, M625 4.4.3: a
    phasing signal 1 then 2 (or 2 then 1) with phasing 2 in DX, and two
    further phasing signals in position. ``slots`` are the received
    signals on the right slot grid; None if never found."""
    for j in range(len(slots) - 3):
        a, b, c, d = slots[j:j + 4]
        if (a, b, c, d) == (PHASING2, PHASING1, PHASING2, PHASING1):
            return j + 4
        if (a, b, c, d) == (PHASING1, PHASING2, PHASING1, PHASING2):
            return j + 5
    return None


LOSS = 4        # consecutive errors that send the receiver back to stand-by
                # (M625 4.6.6 leaves the count to the equipment: this
                # receiver's choice, the same in firmware/navtex_rx.loom)


@dataclasses.dataclass
class Event:
    """What a receiver reports: "sync" (phasing found, M625 4.4.3), "char"
    (a decision for one DX position that carried traffic), "end" (two DX
    idle signals alpha, M625 4.6.7.2) or "lost" (LOSS errors running)."""

    kind: str
    sig: Optional[int] = None
    source: str = ""


def receive(bits: Sequence[int]) -> List[Event]:
    """A reference receiver over a sampled bit stream, independent of the
    firmware's method: it tries every bit offset for the slot grid and
    takes the earliest phasing. For each DX position it pairs DX(k) with
    the slot five later and :func:`choose`s. A DX position that is
    phasing signal 2 or alpha (unmutilated), or a mutilated DX whose RX is
    alpha (an RX copy of phasing), is not traffic and gives no event."""
    best = None
    for off in range(SIGNAL_BITS):
        n = (len(bits) - off) // SIGNAL_BITS
        slots = [sum(bits[off + SIGNAL_BITS * j + i] << i for i in range(SIGNAL_BITS))
                 for j in range(n)]
        first = phase(slots)
        if first is not None and (best is None or off + SIGNAL_BITS * first < best[0]):
            best = (off + SIGNAL_BITS * first, slots, first)
    if best is None:
        return []
    _, slots, i = best
    events, errors = [Event("sync")], 0
    while i < len(slots):
        dx = slots[i]
        if i >= 2 and dx == ALPHA and slots[i - 2] == ALPHA:
            events.append(Event("end"))
            break
        rx = slots[i + RX_LAG] if i + RX_LAG < len(slots) else None
        i += 2
        if valid(dx) and dx in (PHASING2, ALPHA):
            continue
        if not valid(dx) and rx == PHASING1:
            continue
        d = choose(dx, rx)
        errors = errors + 1 if d.sig is None else 0
        if errors == LOSS:                      # the LOSS-th error is
            events.append(Event("lost"))        # reported as the loss
            break
        events.append(Event("char", d.sig, d.source))
    return events


def text_of(events: Iterable[Event], error: str = "*") -> str:
    """The characters of the "char" events through ITA2 (baudot.decode),
    ``error`` for each error (M625 4.6.5 allows a user-defined one)."""
    out, run = [], []
    for e in events:
        if e.kind != "char":
            continue
        if e.sig is None or e.sig not in DECODE:
            out.append(baudot.decode(run)), out.append(error)
            run = []
        else:
            run.append(DECODE[e.sig])
    out.append(baudot.decode(run))
    return "".join(out)


# ------------------------------------------------------------- pin models
class LineSource(Model):
    """Drives ``bits`` on a pad from cycle ``start``, each ``bit_clocks``
    long (a float, so a sender off rate can be modelled), 0 before and
    after. ``flips`` is a set of bit indices sent inverted (a mutilated
    element)."""

    def __init__(self, pin: PinSpec, bits: Sequence[int], start: int,
                 bit_clocks: float, flips: Iterable[int] = ()) -> None:
        self.pad = pad_of(pin)
        flips = set(flips)
        self.bits = [b ^ (i in flips) for i, b in enumerate(bits)]
        self.start, self.bit_clocks = start, float(bit_clocks)
        self.end_cycle = start + int(round(len(bits) * self.bit_clocks))

    def drive(self, drive: Drive, cycle: int) -> None:
        i = int((cycle - self.start) // self.bit_clocks) if cycle >= self.start else -1
        drive.set(self.pad, self.bits[i] if 0 <= i < len(self.bits) else 0)


class Recorder(Model):
    """Every change of one pad as ``(cycle, level)``, the level before the
    first change being 0."""

    def __init__(self, pin: PinSpec) -> None:
        self.pad, self.level, self.edges = pad_of(pin), 0, []

    def observe(self, lines: Lines) -> None:
        level = lines.get(self.pad)
        if level != self.level:
            self.edges.append((lines.cycle, level))
            self.level = level


def sample(edges: Sequence[Tuple[int, int]], start: int, bit_clocks: float,
           n: int) -> List[int]:
    """The level at the middle of each of ``n`` bits from ``start``."""
    out, j, level = [], 0, 0
    for k in range(n):
        t = start + (k + 0.5) * bit_clocks
        while j < len(edges) and edges[j][0] <= t:
            level = edges[j][1]
            j += 1
        out.append(level)
    return out
