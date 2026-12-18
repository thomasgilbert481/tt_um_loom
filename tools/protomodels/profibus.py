"""PROFIBUS DP data link layer (FDL) reference models: the RS-485 bus, a
master, a DP slave, a character decoder and the timing figures (D-035).

PROFIBUS DP is IEC 61158 / IEC 61784 communication profile family 3 (EN
50170 volume 2): RS-485 at 9.6 kbit/s to 12 Mbit/s, the FDL of IEC
61158-4-3 above it. Written from public descriptions, never from the
firmware. The standards are paid documents and were not read here; every
figure below comes from these secondary sources, and the director should
check them against IEC 61158-4-3 before anything quotes them as the
standard's own:

* [FDL] pyprofibus (github.com/mbuesch/pyprofibus, master 7b6fa3c, read
  2026-12-17), ``pyprofibus/fdl.py``: lines 146 to 153 the start
  delimiters ``SD1 = 0x10`` (no data unit), ``SD2 = 0x68`` (variable),
  ``SD3 = 0xA2`` (8 octets), ``SD4 = 0xDC`` (token), ``SC = 0xE5`` (short
  acknowledgement) and ``ED = 0x16``; lines 156 to 159 ``ADDRESS_MASK
  0x7F``, ``ADDRESS_EXT 0x80`` (DAE/SAE present), ``ADDRESS_MCAST 127``;
  lines 167 to 206 the frame control byte: ``FC_REQ 0x40``, request
  functions (``FC_FDL_STAT 0x09``, ``FC_SRD_LO 0x0C``, ``FC_SRD_HI
  0x0D``, ...), ``FC_FCV 0x10``, ``FC_FCB 0x20``, response functions
  (``FC_OK 0x00``, ``FC_DL 0x08``, ``FC_NR 0x09``, ``FC_DH 0x0A``, ...)
  and station types (``FC_SLAVE 0x00`` ...); lines 293 to 295 ``calcFCS``,
  the byte sum modulo 256; lines 297 to 327 the telegram layout (SD2 LE LE
  SD2 DA SA FC data FCS ED with LE = 3 + the data unit, FCS over DA ..
  data); lines 343 to 415 the receiver's checks (SD1 length 6 and ED and
  FCS; SD2 LE = LEr, 3 <= LE <= 249, the repeated SD2, ED, FCS; SD3; SD4
  three octets; SC one); lines 469 to 485 the FDL Status request (FC_REQ |
  FC_FDL_STAT = 0x49) and its confirmation (FC_OK | FC_SLAVE = 0x00).
  ``pyprofibus/dp.py`` lines 230 to 246: Data_Exchange is a request with
  FC_SRD_HI | FC_REQ and no SAPs, answered with FC_DL; lines 75 to 86 the
  DP service SAPs (Slave_Diag 60, Set_Prm 61, Chk_Cfg 62, ...). The line
  numbers were read from a download of the file and are checked.
* [WP] Wikipedia, "Profibus", section "Data link layer (OSI-Layer 2)"
  (read 2026-12-17): each byte has even parity and goes asynchronously with
  a start and a stop bit; there may be no pause between a stop bit and the
  next start bit within a telegram; a new telegram is marked by a SYN pause
  of at least 33 bits at the idle level (logical 1); the FCS is the byte
  sum without overflow; bit rates 9.6 kbit/s to 12 Mbit/s.
* [TSDR] Schneider Electric, CODESYS PROFIBUS master help, "PROFIBUS
  Master - General", and Beckhoff Information System, "Bus Parameters
  (DP)" (both read 2026-12-17): min TSDR, the shortest time a station may
  answer in, is 11 bit times at least, settable 11 to 255.

Unchecked here (no source read gives a figure): the bit-rate tolerance,
+-0.3 % (:data:`RATE_TOLERANCE`, the figure the work order quotes; the
tests run a peer at +-0.3 % and at +-2 %); the slot time default
(:data:`SLOT_BITS`, 200 bit times at 500 kbit/s, the program's own choice,
in line with the usual configuration tools' defaults but not read from
one); max TSDR (no check needs it: the slave answers at 11.5 bit times);
and how long a pause inside a telegram a receiver takes as its end
(:data:`GAP_BITS`, the models' and the programs' own choice).

Every time here is in clocks. At the signed-off clock, 45.45 MHz, a
500 kbit/s bit is 90.9 clocks.

:class:`ProfibusBus` is the bench model: one RS-485 line, on the logic
side of the transceivers. Each chip node is three pins (TX, RX, DE), each
model node a :class:`_Node`. :class:`ProfibusSlave` and
:class:`ProfibusMaster` are nodes; :func:`decode` turns the line's edges
into characters with their timing.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

from tools.protomodels.bench import Drive, Lines, Model, PinSpec, pad_of

SD1 = 0x10                              # [FDL] 146
SD2 = 0x68
SD3 = 0xA2
SD4 = 0xDC
SC = 0xE5
ED = 0x16                               # [FDL] 153
ADDRESS_EXT = 0x80                      # [FDL] 157
BROADCAST = 127                         # [FDL] 159
FC_REQ = 0x40                           # [FDL] 167
FC_FCV = 0x10
FC_FCB = 0x20
FC_FDL_STAT = 0x09
FC_SRD_LO = 0x0C
FC_SRD_HI = 0x0D
FC_OK = 0x00                            # response, with FC_SLAVE = 0x00
FC_DL = 0x08                            # response data low
FDL_STATUS_REQ = FC_REQ | FC_FDL_STAT   # 0x49, [FDL] 474
DATA_EXCHANGE_REQ = FC_REQ | FC_SRD_HI  # 0x4D, [FDL] dp.py 235
SYN_BITS = 33.0                         # [WP]
MIN_TSDR_BITS = 11.0                    # [TSDR]
SLOT_BITS = 200.0                       # unchecked: see the docstring
GAP_BITS = 1.5                          # unchecked: see the docstring
RATE_TOLERANCE = 0.003                  # unchecked: see the docstring


def bit_clocks(clock: float = 45_450_000, baud: float = 500_000) -> float:
    return clock / baud


def fcs(body: Sequence[int]) -> int:
    """The byte sum modulo 256 over DA .. data [FDL 293, WP]."""
    return sum(body) & 0xFF


def sd1(da: int, sa: int, fc: int) -> List[int]:
    return [SD1, da & 0xFF, sa & 0xFF, fc & 0xFF, fcs([da, sa, fc]), ED]


def sd2(da: int, sa: int, fc: int, data: Sequence[int] = ()) -> List[int]:
    body = [da & 0xFF, sa & 0xFF, fc & 0xFF] + [d & 0xFF for d in data]
    le = len(body)
    return [SD2, le, le, SD2] + body + [fcs(body), ED]


def sd4(da: int, sa: int) -> List[int]:
    return [SD4, da & 0xFF, sa & 0xFF]


def parity(value: int) -> int:
    """The even parity bit of a byte [WP]."""
    return bin(value & 0xFF).count("1") & 1


def char_bits(value: int, flip_parity: bool = False) -> List[int]:
    """Start bit, eight data bits LSB first, even parity, stop bit."""
    return ([0] + [(value >> i) & 1 for i in range(8)]
            + [parity(value) ^ int(flip_parity), 1])


def parse(frame: Sequence[int]):
    """A complete, well-formed telegram [FDL 343 to 415] as ``("sc",)``,
    ``("sd1", da, sa, fc)``, ``("sd2", da, sa, fc, data)``,
    ``("sd3", da, sa, fc, data)`` or ``("sd4", da, sa)``, else None."""
    f = list(frame)
    if f == [SC]:
        return ("sc",)
    if len(f) == 3 and f[0] == SD4:
        return ("sd4", f[1], f[2])
    if len(f) == 6 and f[0] == SD1 and f[5] == ED and fcs(f[1:4]) == f[4]:
        return ("sd1", f[1], f[2], f[3])
    if len(f) == 14 and f[0] == SD3 and f[13] == ED and fcs(f[1:12]) == f[12]:
        return ("sd3", f[1], f[2], f[3], f[4:12])
    if (len(f) >= 9 and f[0] == SD2 and f[3] == SD2 and f[1] == f[2]
            and 3 <= f[1] <= 249 and len(f) == f[1] + 6 and f[-1] == ED
            and fcs(f[4:-2]) == f[-2]):
        return ("sd2", f[4], f[5], f[6], f[7:-2])
    return None


def frame_length(f: Sequence[int]) -> Optional[int]:
    """The length a telegram that starts with ``f`` will have, once that
    can be told, else None; 0 for a start that is no telegram."""
    if not f:
        return None
    n = {SC: 1, SD4: 3, SD1: 6, SD3: 14}.get(f[0])
    if n is not None:
        return n
    if f[0] == SD2:
        return f[1] + 6 if len(f) >= 2 else None
    return 0


# ---------------------------------------------------------------- the bus
class ProfibusBus(Model):
    """One RS-485 line on the logic side of the transceivers; 1 is idle
    (the line's fail-safe bias holds it there when nobody drives).

    ``chips`` lists the chip's nodes as (TX, RX, DE) pins: a node drives
    the line with TX while DE is 1, and its RX always hears the line. A
    pin seen in cycle ``c`` sets the line from cycle ``c + 1`` (the
    transceiver's delay is one clock). Model nodes join with
    :meth:`attach`. :attr:`edges` records each change of the line as
    ``(cycle, level)``, :attr:`de_edges` each chip node's DE changes, and
    :attr:`collisions` every cycle in which two drivers were on.
    """

    def __init__(self, chips: Sequence[Sequence[PinSpec]] = ()) -> None:
        self.chips = [[pad_of(p) for p in c] for c in chips]
        self.nodes: List["_Node"] = []
        self.level = self._level = 1
        self.edges: List[Tuple[int, int]] = []
        self.de_edges: List[List[Tuple[int, int]]] = [[] for _ in self.chips]
        self._de = [0] * len(self.chips)
        self.collisions: List[int] = []

    def attach(self, *nodes: "_Node") -> None:
        self.nodes.extend(nodes)

    def drive(self, drive: Drive, cycle: int) -> None:
        if self._level != self.level:
            self.edges.append((cycle, self._level))
        self.level = self._level
        for c in self.chips:
            drive.set(c[1], self.level)

    def observe(self, lines: Lines) -> None:
        drivers = []
        for i, (tx, _, de) in enumerate(self.chips):
            d = lines.get(de)
            if d != self._de[i]:
                self.de_edges[i].append((lines.cycle, d))
                self._de[i] = d
            if d:
                drivers.append(lines.get(tx))
        for n in self.nodes:
            n.clock(self.level, lines.cycle)
            if n.de:
                drivers.append(n.level)
        if len(drivers) > 1:
            self.collisions.append(lines.cycle)
        self._level = min(drivers) if drivers else 1


# ---------------------------------------------------------------- the nodes
@dataclass
class RxChar:
    value: int
    start: int                          # the start bit's falling edge
    end: int                            # the stop bit's end, by the node's bit
    ok: bool                            # start, parity and stop bits right


class _Node:
    """An 11-bit character transmitter and receiver at ``bit`` clocks a
    bit [WP]. :meth:`queue` sends characters back to back from a cycle
    on, with :attr:`de` 1 from the first start bit to the last stop bit's
    end; the receiver is off while :attr:`de` is 1 (RE tied to DE) and
    otherwise samples each bit in its middle, timed from the start bit's
    falling edge, handing every character to :meth:`on_char`.
    """

    def __init__(self, bit: float) -> None:
        self.bit = float(bit)
        self.level = 1
        self.de = 0
        self.now = 0
        self._txq: List[Tuple[int, int, bool]] = []    # (byte, not before, flip)
        self._tx: Optional[Tuple[List[int], float]] = None
        self._prev = 1
        self._rx: Optional[Tuple[float, List[int]]] = None
        self.heard: List[RxChar] = []
        self.last_low = -10 ** 9        # the last cycle the line was 0
        self.sent_starts: List[int] = []

    def queue(self, data: Sequence[int], at: int, flip: Sequence[int] = ()) -> None:
        for i, d in enumerate(data):
            self._txq.append((d & 0xFF, at, i in flip))

    def clock(self, level: int, cycle: int) -> None:
        self.now = cycle
        if self._tx is not None:
            bits, t0 = self._tx
            k = int((cycle + 1 - t0) // self.bit)   # the level from the next cycle
            if k >= 11:
                self._tx = None
                if self._txq and cycle >= self._txq[0][1]:
                    t0 += 11 * self.bit             # the next one back to back
                    byte, _, flip = self._txq.pop(0)
                    self._tx = (char_bits(byte, flip), t0)
                    self.sent_starts.append(int(t0))
                    self.level = 0
                else:
                    self.level, self.de = 1, 0
            else:
                self.level = bits[k]
        elif self._txq and cycle >= self._txq[0][1]:
            byte, _, flip = self._txq.pop(0)
            self._tx = (char_bits(byte, flip), float(cycle + 1))
            self.sent_starts.append(cycle + 1)
            self.level, self.de = 0, 1
        if level == 0:
            self.last_low = cycle
        if self.de:
            self._rx = None
        elif self._rx is None:
            if self._prev == 1 and level == 0:
                self._rx = (float(cycle), [])
        else:
            t0, got = self._rx
            if cycle >= t0 + (len(got) + 0.5) * self.bit:
                got.append(level)
                if len(got) == 11:
                    value = sum(b << i for i, b in enumerate(got[1:9]))
                    ok = got[0] == 0 and got[9] == parity(value) and got[10] == 1
                    rx = RxChar(value, int(t0), int(t0 + 11 * self.bit), ok)
                    self._rx = None
                    self.heard.append(rx)
                    self.on_char(rx)
        self._prev = level

    def on_char(self, rx: RxChar) -> None:
        """A character was heard (in the middle of its stop bit)."""


class _Framer:
    """Gathers characters into telegrams. A telegram's first character
    counts only after the line was idle :data:`SYN_BITS` (``sync``); a
    fault, a start that is no telegram or a pause of more than
    :data:`GAP_BITS` inside one drops what it has [WP]."""

    def __init__(self, sync: bool) -> None:
        self.sync = sync
        self.buf: List[int] = []
        self.last_end = -10 ** 9

    def push(self, rx: RxChar, bit: float) -> Optional[List[int]]:
        idle = rx.start - self.last_end
        self.last_end = rx.end
        if not rx.ok:
            self.buf = []
            return None
        if self.buf and idle > GAP_BITS * bit:
            self.buf = []
        if not self.buf and self.sync and idle < SYN_BITS * bit:
            return None
        self.buf.append(rx.value)
        n = frame_length(self.buf)
        if n == 0:
            self.buf = []
        elif n is not None and len(self.buf) == n:
            f, self.buf = self.buf, []
            return f
        return None


class ProfibusSlave(_Node):
    """A DP slave at ``address`` [FDL 469 to 485, dp.py 230 to 246]: an
    SD1 FDL Status request (FC 0x49) gets SD1 with FC 0x00; a Data_Exchange
    (SRD low or high, FCB and FCV either way, SD1 or SD2, no SAPs) gets SD2
    with FC 0x08 (DL) and ``inputs``, or SC if ``inputs`` is None; both
    ``delay`` bit times after the request's last stop bit. Another DA, a
    SAP (an address extension bit) and every faulty or unsynchronised
    telegram get nothing. :attr:`requests` holds ``(fc, data)`` of each
    request answered. For the master's error paths: ``flip`` flips the
    parity bit of those answer characters (by index), ``corrupt`` adds one
    to the FCS, ``source`` is the SA its answers give, ``silent`` answers
    nothing."""

    def __init__(self, address: int, *, bit: float, inputs: Optional[Sequence[int]] = (0, 0),
                 delay: float = 20.0, flip: Sequence[int] = (), corrupt: bool = False,
                 source: Optional[int] = None, silent: bool = False) -> None:
        super().__init__(bit)
        self.address, self.delay = address, delay
        self.inputs = None if inputs is None else list(inputs)
        self.flip, self.corrupt, self.silent = tuple(flip), corrupt, silent
        self.source = address if source is None else source
        self.framer = _Framer(sync=True)
        self.requests: List[Tuple[int, List[int]]] = []

    def answer_to(self, p) -> Optional[List[int]]:
        if p[0] not in ("sd1", "sd2"):
            return None
        da, sa, fc = p[1], p[2], p[3]
        data = list(p[4]) if p[0] == "sd2" else []
        if da != self.address or sa & ADDRESS_EXT:
            return None
        if fc & 0xCF == FDL_STATUS_REQ and p[0] == "sd1":
            f = sd1(sa, self.source, FC_OK)
        elif fc & 0xCE == FC_REQ | FC_SRD_LO:
            f = [SC] if self.inputs is None else sd2(sa, self.source, FC_DL, self.inputs)
        else:
            return None
        self.requests.append((fc, data))
        if self.corrupt and len(f) > 1:
            f[-2] = (f[-2] + 1) & 0xFF
        return f

    def on_char(self, rx: RxChar) -> None:
        f = self.framer.push(rx, self.bit)
        p = parse(f) if f is not None else None
        if p is None:
            return
        reply = self.answer_to(p)
        if reply is not None and not self.silent:
            self.queue(reply, int(rx.end + self.delay * self.bit), self.flip)


class ProfibusMaster(_Node):
    """A master: :meth:`send` queues a telegram; :meth:`answer` is every
    character heard since, :meth:`frames` the telegrams in it."""

    def __init__(self, *, bit: float) -> None:
        super().__init__(bit)
        self._mark = 0

    def send(self, frame: Sequence[int], at: int, flip: Sequence[int] = ()) -> None:
        self._mark = len(self.heard)
        self.queue(frame, at, flip)

    def answer(self) -> List[int]:
        return [c.value for c in self.heard[self._mark:]]

    def answer_ok(self) -> bool:
        return all(c.ok for c in self.heard[self._mark:])


# ------------------------------------------------------------- the decoder
@dataclass
class Char:
    """A character on the line with its timing, from :func:`decode`."""
    value: int
    start: int                          # cycle of the start bit's falling edge
    parity_ok: bool
    stop_ok: bool
    edges: List[float] = field(default_factory=list)   # in bits from start

    @property
    def ok(self) -> bool:
        return self.parity_ok and self.stop_ok


def decode(edges: Sequence[Tuple[int, int]], bit: float, since: int = 0,
           until: Optional[int] = None) -> List[Char]:
    """The 11-bit characters on a line, sampled mid-bit on ``bit`` from
    each start edge; every edge inside a character (up to the middle of
    its stop bit) is kept, as its distance from the start edge in nominal
    bits, for the timing checks."""
    out: List[Char] = []
    ev = [(c, v) for c, v in edges if c >= since and (until is None or c < until)]

    def level_at(t: float, i0: int) -> int:
        lvl = 1 if i0 == 0 else ev[i0 - 1][1]
        for c, v in ev[i0:]:
            if c > t:
                break
            lvl = v
        return lvl

    i = 0
    while i < len(ev):
        c, v = ev[i]
        if v != 0:
            i += 1
            continue
        bits = [level_at(c + (k + 0.5) * bit, i) for k in range(11)]
        value = sum(b << k for k, b in enumerate(bits[1:9]))
        stop_mid = c + 10.5 * bit
        inner = [(e - c) / bit for e, _ in ev[i + 1:] if e < stop_mid]
        out.append(Char(value, c, bits[9] == parity(value), bits[10] == 1, inner))
        j = i + 1
        while j < len(ev) and ev[j][0] < stop_mid:
            j += 1
        i = j
    return out


def worst_edge(ch: Char) -> float:
    """The largest distance, in bits, of an edge from the nominal grid."""
    return max((abs(e - round(e)) for e in ch.edges), default=0.0)


def telegrams(chars: Sequence[Char], bit: float) -> List[List[Char]]:
    """Characters grouped into telegrams: a new group after any pause
    longer than :data:`GAP_BITS` between one stop bit's end and the next
    start bit."""
    out: List[List[Char]] = []
    for c in chars:
        if out and c.start - (out[-1][-1].start + 11 * bit) <= GAP_BITS * bit:
            out[-1].append(c)
        else:
            out.append([c])
    return out
