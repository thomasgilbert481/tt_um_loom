"""ISO/IEC 7816-3 (contact smart cards, T=0) reference models: character
framing at an etu, parity, the error signal, the ATR builder and parser,
the T=0 procedure bytes, and pin-level reader, card and line models for
the bench.

Written from the protocol's sources, never from the firmware. The
standard itself is not open; the figures come from open code that
implements it, fetched on 2026-12-16 from each project's default branch
(raw files; the fetch gave no line numbers, so each is cited by file and
function or definition):

* osmocom SIMtrace2 ``firmware/libcommon/source/iso7816_fidi.c``: ISO
  7816-3 Table 7 (Fi: 372, 372, 558, 744, 1116, 1488, 1860, RFU, RFU,
  512, 768, 1024, 1536, 2048) and Table 8 (Di: RFU, 1, 2, 4, 8, 16, 32,
  64, 12, 20); an etu is F / D clock cycles.
* SIMtrace2 ``firmware/libcommon/source/card_emu.c``: the ATR is sent at
  the default Fi_index = Di_index = 1, "the initial ETU is Fd=372/Dd=1
  clock cycles long"; "the ATR should only be sent 400 to 40k clock
  cycles after the RESET"; ``ISO7816_3_PB_NULL 0x60``, the NULL procedure
  byte; the header ``uint8_t hdr[5]; /* CLA INS P1 P2 P3 */``;
  ``emu_update_wt``: "WT = WI x 960 x Fi / f", i.e. WI x 960 x D etu, with
  ``ISO7816_3_DEFAULT_WI 10``.
* pcsc-lite CCID driver ``src/towitoko/atr.c``: ``ATR_GetConvention``,
  TS 0x3B direct and 0x3F inverse; the ATR parse: K = T0 & 0x0F, TA, TB,
  TC, TD present by bits 0x10, 0x20, 0x40, 0x80 of T0 or TDi, the protocol
  T in the low nibble of TDi, and ``(atr->TCK).present = ((TDi & 0x0F) !=
  ATR_PROTOCOL_TYPE_T0)``: a TCK follows when any T other than 0 is
  indicated; ``atr.h`` ``ATR_DEFAULT_N 0`` (no extra guard time).

**Unchecked** (the widely published ISO 7816-3 / EMV Book 1 figures, not
read in a source above): the character frame of a start bit (low), 8 data
bits and an even parity bit, 1 etu each, followed by a guard time of 2 etu
(12 etu from start to start); the bit order and levels of the two
conventions (direct: high = 1, LSB first; inverse: low = 1, MSB first,
which makes 0x3F read as 0x03 in the direct one); the T=0 error signal
(the receiver pulls I/O low at 10.5 +- 0.2 etu for 1 to 2 etu, the sender
looks at 11 +- 0.2 etu and repeats the character at least 2 etu after);
16 etu between the leading edges of characters in opposite directions;
the procedure bytes ACK = INS, INS xor 0xFF (one byte), SW1 = 0x6X (not
0x60) or 0x9X; RST held low at least 400 CLK cycles; CLK 1 to 5 MHz; the
status words 90 00, 67 00 (wrong length) and 6D 00 (INS not supported);
the 0.2 etu tolerance the tests use for every edge.

Times in the line models are in CLK cycles (the card's only clock) or in
chip clocks (the bench's cycle), as each docstring says.
"""

from __future__ import annotations

import bisect
import dataclasses
from typing import Dict, Iterator, List, Optional, Sequence, Tuple

from .bench import Model, pad_of

FI = (372, 372, 558, 744, 1116, 1488, 1860, 0, 0, 512, 768, 1024, 1536, 2048, 0, 0)
DI = (0, 1, 2, 4, 8, 16, 32, 64, 12, 20, 0, 0, 0, 0, 0, 0)
FD_DEFAULT = 372                # F / D of the initial etu
ATR_MIN_CLK, ATR_MAX_CLK = 400, 40000
RST_MIN_CLK = 400               # unchecked
WI_DEFAULT = 10
TS_DIRECT, TS_INVERSE = 0x3B, 0x3F
TS_INVERSE_AS_DIRECT = 0x03     # 0x3F read in the direct convention
NULL = 0x60
CHAR_ETU = 10                   # start, 8 data, parity
GUARD_ETU = 12                  # start to start, one direction (unchecked)
TURN_ETU = 16                   # start to start, opposite directions (unchecked)
ERR_AT, ERR_MIN, ERR_MAX = 10.5, 1.0, 2.0   # error signal, etu (unchecked)
ERR_CHECK = 11.0                # the sender looks at I/O (unchecked)
REPEAT_AFTER = 2.0              # etu after the error signal is seen (unchecked)
TOL = 0.2                       # etu (unchecked)
SW_OK, SW_WRONG_LENGTH, SW_INS = (0x90, 0x00), (0x67, 0x00), (0x6D, 0x00)


def etu_clk(fi_index: int = 1, di_index: int = 1) -> float:
    """CLK cycles in an etu, F / D, from the TA1 indices."""
    return FI[fi_index] / DI[di_index]


def wt_etu(wi: int = WI_DEFAULT, d: int = 1) -> int:
    """The work waiting time in etu, WI x 960 x D (card_emu.c)."""
    return wi * 960 * d


def parity(byte: int) -> int:
    """The even-parity bit: makes the 1s of the byte and the bit even."""
    return bin(byte & 0xFF).count("1") & 1


def char_levels(byte: int, inverse: bool = False) -> List[int]:
    """The 10 line levels of a character, start bit first (1 = high)."""
    bits = [(byte >> k) & 1 for k in range(8)]
    if inverse:
        bits = bits[::-1]
    bits.append(parity(byte))
    if inverse:
        bits = [1 - b for b in bits]
    return [0] + bits


def decode_levels(levels: Sequence[int], inverse: bool = False) -> Tuple[int, bool]:
    """The byte and parity-good of the 9 levels after a start bit."""
    bits = [1 - v for v in levels] if inverse else list(levels)
    data = bits[:8][::-1] if inverse else bits[:8]
    byte = sum(b << k for k, b in enumerate(data))
    return byte, (sum(bits[:9]) & 1) == 0


def procedure(pb: int, ins: int) -> str:
    """What a T=0 procedure byte means: 'null', 'all' (ACK = INS), 'one'
    (INS xor 0xFF), 'sw1', or 'bad'."""
    if pb == NULL:
        return "null"
    if pb == ins:
        return "all"
    if pb == ins ^ 0xFF:
        return "one"
    if (pb & 0xF0) in (0x60, 0x90):
        return "sw1"
    return "bad"


# --------------------------------------------------------------------- ATR
def build_atr(*, inverse: bool = False, groups: Sequence[Dict[str, int]] = (),
              hist: Sequence[int] = ()) -> List[int]:
    """An ATR, TS first. ``groups[i]`` holds the interface bytes of group
    i + 1 as ``{"TA": .., "TB": .., "TC": ..}`` and ``"T"``, the protocol
    the TD before the next group indicates (TD is made from the next
    group's keys); TCK is added when any T other than 0 is indicated."""
    def y(g):
        return sum(bit for key, bit in (("TA", 0x10), ("TB", 0x20), ("TC", 0x40))
                   if key in g)
    out = [TS_INVERSE if inverse else TS_DIRECT]
    groups = list(groups)
    first = groups[0] if groups else {}
    t0 = y(first) | (0x80 if len(groups) > 1 else 0) | (len(hist) & 0x0F)
    out.append(t0)
    protocols = []
    for i, g in enumerate(groups):
        for key in ("TA", "TB", "TC"):
            if key in g:
                out.append(g[key] & 0xFF)
        if i + 1 < len(groups):
            nxt = groups[i + 1]
            t = g.get("T", 0)
            protocols.append(t)
            out.append(y(nxt) | (0x80 if i + 2 < len(groups) else 0) | t)
    out.extend(h & 0xFF for h in hist)
    if any(p != 0 for p in protocols):
        tck = 0
        for b in out[1:]:
            tck ^= b
        out.append(tck)
    return out


@dataclasses.dataclass
class Atr:
    inverse: bool
    t0: int
    interface: List[Dict[str, int]]     # per group: TA/TB/TC/TD present
    hist: List[int]
    protocols: List[int]
    tck: Optional[int]
    length: int                         # bytes, TS to TCK

    @property
    def tck_ok(self) -> bool:
        return self.tck is None or self.xor == 0

    xor: int = 0


def parse_atr(data: Sequence[int]) -> Atr:
    """Parse an ATR given as logical bytes (TS 0x3B or 0x3F), the way the
    CCID driver's atr.c does: T0, then each group's TA TB TC TD by the
    presence bits of T0 or the TD before it, K historical bytes, and a TCK
    when a T other than 0 was indicated. Extra bytes are ignored."""
    ts = data[0]
    if ts not in (TS_DIRECT, TS_INVERSE):
        raise ValueError("TS 0x%02X is neither 0x3B nor 0x3F" % ts)
    i = 1
    t0 = data[i]
    i += 1
    y, k = t0 >> 4, t0 & 0x0F
    groups: List[Dict[str, int]] = []
    protocols: List[int] = []
    while True:
        g: Dict[str, int] = {}
        for key, bit in (("TA", 1), ("TB", 2), ("TC", 4), ("TD", 8)):
            if y & bit:
                g[key] = data[i]
                i += 1
        groups.append(g)
        if "TD" not in g:
            break
        protocols.append(g["TD"] & 0x0F)
        y = g["TD"] >> 4
    hist = list(data[i:i + k])
    i += k
    tck = None
    if any(p != 0 for p in protocols):
        tck = data[i]
        i += 1
    xor = 0
    for b in data[1:i]:
        xor ^= b
    return Atr(ts == TS_INVERSE, t0, groups, hist, protocols, tck, i, xor)


def atr_length(prefix: Sequence[int]) -> Optional[int]:
    """How many bytes, TS to TCK, the ATR that starts with ``prefix`` has,
    or None while the prefix does not tell yet (T0 and every TD so far)."""
    if len(prefix) < 2:
        return None
    y, k, i, tck = prefix[1] >> 4, prefix[1] & 0x0F, 2, False
    while True:
        i += bin(y & 7).count("1")
        if not y & 8:
            break
        if len(prefix) <= i:
            return None
        td = prefix[i]
        i += 1
        tck = tck or bool(td & 0x0F)
        y = td >> 4
    return i + k + (1 if tck else 0)


# ------------------------------------------------------------------ T=0
def t0_card_answer(header: Sequence[int], data_in: Sequence[int],
                   file: List[int]) -> Tuple[List[int], List[int]]:
    """A small T=0 card (the reference for iso7816_card.loom's command
    table, from its header): READ BINARY (B0) and UPDATE BINARY (D6) on a
    file, P3 of 1 .. len(file) bytes from offset P2 (mod the file); 67 00
    for another P3, 6D 00 for another INS. Returns (the bytes the card
    sends after the header, procedure byte included; the bytes it takes),
    and updates ``file``."""
    cla, ins, p1, p2, p3 = header
    n = len(file)
    if ins not in (0xB0, 0xD6):
        return list(SW_INS), []
    if not 1 <= p3 <= n:
        return list(SW_WRONG_LENGTH), []
    if ins == 0xB0:
        return [ins] + [file[(p2 + k) % n] for k in range(p3)] + list(SW_OK), []
    for k in range(p3):
        file[(p2 + k) % n] = data_in[k] & 0xFF
    return [ins] + list(SW_OK), list(data_in[:p3])


# ------------------------------------------------------------ line models
class _ClkActor(Model):
    """A party on the I/O line that lives in CLK cycles, as a card does.

    The protocol is a generator (``self.script``) that yields
    ``("wait", n)`` (n CLK rises; the line is then ``self.line``, as it was
    just before the n-th rise) or ``("fall", n)`` (until a rise at which
    I/O reads low, at most n rises; sends back True, or False on time-out).
    I/O is open drain: ``self.low`` pulls it low from the next cycle.
    """

    def __init__(self, io, etu: int) -> None:
        self.io = pad_of(io)
        self.etu = etu
        self.low = False
        self.line = 1
        self.rises = 0
        self._gen: Optional[Iterator] = None
        self._wait = 0
        self._fall = -1
        self.log: List[Tuple[str, int]] = []    # what the actor saw or did

    def start(self, gen: Iterator) -> None:
        self._gen, self._wait, self._fall = gen, 1, -1

    @property
    def busy(self) -> bool:
        return self._gen is not None

    def drive(self, drive, cycle) -> None:
        if self.low:
            drive.pull_low(self.io)

    def _rise(self, line: int) -> None:
        self.rises += 1
        self.line = line
        if self._gen is None:
            return
        value = None
        if self._fall >= 0:
            if line == 0:
                value, self._fall = True, -1
            else:
                self._fall -= 1
                if self._fall > 0:
                    return
                value, self._fall = False, -1
        else:
            self._wait -= 1
            if self._wait > 0:
                return
        self._step(value)

    def _step(self, value) -> None:
        while True:
            try:
                kind, n = self._gen.send(value)
            except StopIteration:
                self._gen = None
                return
            if n > 0:
                break
            value = self.line if kind == "wait" else (self.line == 0)
        if kind == "wait":
            self._wait = n
        else:
            self._fall = n

    # ---- the character layer, in CLK rises from the rise "now"
    def send_char(self, byte: int, inverse: bool, *, bad_parity: int = 0,
                  tries: int = 5):
        """Send ``byte``; the first ``bad_parity`` tries go with the parity
        bit flipped. At 11 etu a low I/O is an error signal: again after 2
        etu and a released line. Returns the error signals seen."""
        errors = 0
        for attempt in range(tries):
            levels = char_levels(byte, inverse)
            if attempt < bad_parity:
                levels[9] ^= 1
            for level in levels:
                self.low = level == 0
                yield ("wait", self.etu)
            self.low = False
            yield ("wait", self.etu)                    # 11 etu
            if self.line:
                yield ("wait", self.etu)                # 12 etu
                self.log.append(("sent", byte))
                return errors
            errors += 1
            self.log.append(("error_signal", byte))
            yield ("wait", 2 * self.etu)                # 13 etu
            while not self.line:
                yield ("wait", 1)
        self.log.append(("gave_up", byte))
        return errors

    def recv_char(self, inverse: bool, *, timeout: int, signal: int = 0,
                  hold: float = 1.5, check: bool = True):
        """Receive a character: start at the rise where I/O is first low,
        samples at 0.5 .. 9.5 etu. On bad parity, or for the first
        ``signal`` copies, the error signal from 10.5 etu for ``hold`` etu,
        and the repetition is taken. Returns (byte, error signals sent),
        or None on time-out; leaves the actor at 9.5 etu."""
        sent = 0
        half = self.etu // 2
        while True:
            got = yield ("fall", timeout)
            if not got:
                return None
            yield ("wait", half)
            if self.line:
                continue                                # a glitch
            levels = []
            for _ in range(9):
                yield ("wait", self.etu)
                levels.append(self.line)
            byte, good = decode_levels(levels, inverse)
            if (good or not check) and sent >= signal:
                self.log.append(("got", byte))
                return byte, sent
            sent += 1
            self.log.append(("signalled", byte))
            yield ("wait", self.etu)                    # 10.5 etu
            self.low = True
            yield ("wait", int(hold * self.etu))
            self.low = False


class ReaderModel(_ClkActor):
    """A reader for a card program: CLK (period ``clk_clocks`` chip clocks,
    50 % duty) and RST pushed onto ``ui`` pins, I/O open drain. Its
    scripts: :meth:`activate` (RST low ``rst_clk`` CLK, then the ATR) and
    :meth:`command`. Error injection: ``tx_bad[k]`` tries of sent character
    k go with bad parity; ``rx_signal[k]`` error signals greet received
    character k (k counts each direction from 0 over the model's life)."""

    def __init__(self, *, clk="IN0", rst="IN1", io="BIDIR1", clk_clocks=40,
                 etu=FD_DEFAULT, rst_clk=500) -> None:
        super().__init__(io, etu)
        self.clk, self.rst_pad = pad_of(clk), pad_of(rst)
        self.period, self.phase = clk_clocks, 0
        self.rst, self.rst_clk = 0, rst_clk
        self.inverse = False
        self.tx_bad: Dict[int, int] = {}
        self.rx_signal: Dict[int, int] = {}
        self.ntx = self.nrx = 0
        self.atr: List[int] = []
        self.response: List[int] = []
        self.errors_seen = 0            # error signals the card sent

    def drive(self, drive, cycle) -> None:
        drive.set(self.clk, 1 if self.phase < self.period // 2 else 0)
        drive.set(self.rst_pad, self.rst)
        super().drive(drive, cycle)

    def observe(self, lines) -> None:
        self.phase = (self.phase + 1) % self.period
        if self.phase == 0:
            self._rise(lines.get(self.io))

    def _tx(self, byte):
        n = self.ntx
        self.ntx += 1
        errs = yield from self.send_char(byte, self.inverse,
                                         bad_parity=self.tx_bad.get(n, 0))
        self.errors_seen += errs

    def _rx(self, timeout=None, check=True):
        n = self.nrx
        self.nrx += 1
        got = yield from self.recv_char(self.inverse, check=check,
                                        timeout=timeout or wt_etu() * self.etu,
                                        signal=self.rx_signal.get(n, 0))
        return None if got is None else got[0]

    def activate(self):
        """RST low ``rst_clk`` CLK, then high; the ATR into ``self.atr``
        (TS as 0x3B or 0x3F), its length from T0 and the TDi chain."""
        self.rst = 0
        yield ("wait", self.rst_clk)
        self.rst = 1
        self.log.append(("rst_high", self.rises))
        ts = yield from self._rx(timeout=ATR_MAX_CLK + 2000, check=False)
        if ts is None:
            return
        self.inverse = ts == TS_INVERSE_AS_DIRECT
        self.atr = [TS_INVERSE if self.inverse else ts]
        while True:
            n = atr_length(self.atr)
            if n is not None and len(self.atr) >= n:
                return
            b = yield from self._rx()
            if b is None:
                return
            self.atr.append(b)

    def turn(self):
        """From 9.5 etu after a received start to 16 etu."""
        yield ("wait", self.etu * 13 // 2)

    def command(self, header: Sequence[int], data: Sequence[int] = ()):
        """A T=0 command 16 etu after the last character received: the
        header, then each procedure byte's bidding. ``self.response``
        gets the data and SW1 SW2 (procedure bytes not included)."""
        self.response = []
        yield ("wait", self.etu * TURN_ETU)
        for b in header:
            yield from self._tx(b)
        left, out = header[4], list(data)
        ins = header[1]
        while True:
            pb = yield from self._rx()
            if pb is None:
                return
            kind = procedure(pb, ins)
            if kind == "null":
                continue
            if kind == "sw1":
                sw2 = yield from self._rx()
                self.response += [pb, sw2]
                return
            if kind == "bad":
                self.response.append(("bad", pb))
                return
            n = left if kind == "all" else min(1, left)
            left -= n
            if out:
                yield from self.turn()
                for _ in range(n):
                    yield from self._tx(out.pop(0))
            else:
                for _ in range(n):
                    b = yield from self._rx()
                    self.response.append(b)


class CardModel(_ClkActor):
    """A card for a reader program: CLK and RST seen on chip outputs, I/O
    open drain. After RST rises it waits ``atr_delay`` CLK and sends
    ``atr`` (logical bytes, TS first; its TS picks the convention), then
    answers T=0 headers with :func:`t0_card_answer` on ``file``, sending
    ``nulls`` NULL bytes before each first procedure byte, and, with
    ``one_by_one``, taking or giving data one byte at a time (INS xor
    0xFF before each). Error injection as in :class:`ReaderModel`."""

    def __init__(self, *, clk="OUT0", rst="OUT1", io="BIDIR0", etu=FD_DEFAULT,
                 atr=(TS_DIRECT, 0x00), atr_delay=500, file=None, nulls=0,
                 one_by_one=False) -> None:
        super().__init__(io, etu)
        self.clk, self.rst_pad = pad_of(clk), pad_of(rst)
        self.clk_level, self.rst = 0, 0
        self.atr, self.atr_delay = list(atr), atr_delay
        self.inverse = atr[0] == TS_INVERSE
        self.file = list(file) if file is not None else [(7 * k + 3) & 0xFF for k in range(16)]
        self.nulls, self.one_by_one = nulls, one_by_one
        self.tx_bad: Dict[int, int] = {}
        self.rx_signal: Dict[int, int] = {}
        self.ntx = self.nrx = 0
        self.headers: List[List[int]] = []
        self.taken: List[int] = []
        self.rst_rise_at: Optional[int] = None
        self.start(self.session())

    def observe(self, lines) -> None:
        self.rst = lines.get(self.rst_pad)
        clk = lines.get(self.clk)
        rise = clk and not self.clk_level
        self.clk_level = clk
        if rise:
            self._rise(lines.get(self.io))

    def _tx(self, byte):
        n = self.ntx
        self.ntx += 1
        yield from self.send_char(byte, self.inverse, bad_parity=self.tx_bad.get(n, 0))

    def _rx(self):
        n = self.nrx
        self.nrx += 1
        got = yield from self.recv_char(self.inverse, timeout=1 << 30,
                                        signal=self.rx_signal.get(n, 0))
        return got[0]

    def session(self):
        while not self.rst:
            yield ("wait", 1)
        self.rst_rise_at = self.rises
        yield ("wait", self.atr_delay)
        for b in self.atr:
            yield from self._tx(b)
        while True:
            header = []
            for _ in range(5):
                b = yield from self._rx()
                header.append(b)
            self.headers.append(header)
            ins, p3 = header[1], header[4]
            yield ("wait", self.etu * 13 // 2)          # 16 etu
            for _ in range(self.nulls):
                yield from self._tx(NULL)
            answer, _ = t0_card_answer(header, [0] * p3, list(self.file))
            if answer[0] != ins:                        # a status word at once
                for b in answer:
                    yield from self._tx(b)
                continue
            if ins == 0xD6:
                for k in range(p3):
                    if self.one_by_one or k == 0:
                        if k:                           # after a byte taken: the turn
                            yield ("wait", self.etu * 13 // 2)
                        yield from self._tx(ins ^ 0xFF if self.one_by_one else ins)
                    b = yield from self._rx()
                    self.taken.append(b)
                    self.file[(header[3] + k) % len(self.file)] = b
                yield ("wait", self.etu * 13 // 2)
                for b in SW_OK:
                    yield from self._tx(b)
                continue
            data = answer[1:-2]
            if not self.one_by_one:
                yield from self._tx(ins)
            for b in data:
                if self.one_by_one:
                    yield from self._tx(ins ^ 0xFF)
                yield from self._tx(b)
            for b in SW_OK:
                yield from self._tx(b)


@dataclasses.dataclass
class Char:
    """A character seen on the line, times in chip clocks."""
    start: int                  # the start bit's falling edge
    value: int                  # logical byte
    parity_ok: bool
    error_signal: bool          # I/O low at 11 etu
    edges: List[Tuple[int, int]]    # (cycle, level) of every edge from start to 10 etu
    err_edges: List[Tuple[int, int]]    # the error signal's fall and rise, if any


class IoTrace(Model):
    """Records every edge of the resolved I/O line, CLK rises and RST
    edges, with their bench cycles (chip clocks); drives nothing."""

    def __init__(self, io, clk=None, rst=None) -> None:
        self.io = pad_of(io)
        self.clk = pad_of(clk) if clk is not None else None
        self.rst = pad_of(rst) if rst is not None else None
        self.edges: List[Tuple[int, int]] = []
        self.clk_rises: List[int] = []
        self.rst_edges: List[Tuple[int, int]] = []
        self._io, self._clk, self._rst = 1, 0, 0

    def observe(self, lines) -> None:
        v = lines.get(self.io)
        if v != self._io:
            self.edges.append((lines.cycle, v))
            self._io = v
        if self.clk is not None:
            c = lines.get(self.clk)
            if c and not self._clk:
                self.clk_rises.append(lines.cycle)
            self._clk = c
        if self.rst is not None:
            r = lines.get(self.rst)
            if r != self._rst:
                self.rst_edges.append((lines.cycle, r))
            self._rst = r

    def level_at(self, cycle: float) -> int:
        i = bisect.bisect_right([e[0] for e in self.edges], cycle)
        return self.edges[i - 1][1] if i else 1

    def clk_count(self, a: int, b: int) -> int:
        """CLK rises in cycles (a, b]."""
        return (bisect.bisect_right(self.clk_rises, b)
                - bisect.bisect_right(self.clk_rises, a))

    def chars(self, etu_clocks: float, inverse: bool = False, after: int = -1) -> List[Char]:
        """The characters on the line after cycle ``after``: each from a
        falling edge with the line idle, sampled at (k + 0.5) etu; the
        error signal is I/O low at 11 etu. The next start is looked for
        from 11.5 etu on (past an error signal's fall)."""
        out: List[Char] = []
        times = [e[0] for e in self.edges]
        i = bisect.bisect_right(times, after)
        while i < len(self.edges):
            t, v = self.edges[i]
            if v != 0:
                i += 1
                continue
            levels = [self.level_at(t + (k + 0.5) * etu_clocks) for k in range(1, 10)]
            value, ok = decode_levels(levels, inverse)
            err = self.level_at(t + ERR_CHECK * etu_clocks) == 0
            j = bisect.bisect_right(times, t + 10.25 * etu_clocks)
            k2 = bisect.bisect_left(times, t + 11.5 * etu_clocks)
            nxt = bisect.bisect_left(times, t + 12.5 * etu_clocks) if err else k2
            out.append(Char(t, value, ok, err, self.edges[i:j],
                            self.edges[j:nxt] if err else []))
            i = nxt
        return out
