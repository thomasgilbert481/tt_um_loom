"""UPDI reference models: a target (a tinyAVR's UPDI port) and a wire decoder.

UPDI is Microchip's Unified Program and Debug Interface, the one-wire
program and debug link of the tinyAVR 0/1/2, megaAVR 0 and AVR DA/DB parts.
Written from the data sheet, never from ``firmware/updi_host.loom``:

Microchip, "tinyAVR 1-series ATtiny3216/3217 Automotive" data sheet, online
edition (onlinedocs.microchip.com), chapter 34 "UPDI", sections read:

* 34.3.1: the frame is 1 start bit (low), 8 data bits, 1 even parity bit, 2
  stop bits (high); incorrect parity or stop bits are detected; IDLE is 12
  high bits; BREAK is 12 low bits and resets the UPDI; SYNCH comes before
  every instruction and after a BREAK; ACK after ST and STS.
* 34.3.1.1: no baud register, the baud is taken from each SYNCH and used to
  receive and to send; Table 34-1 (225 kbps at most at the default 4 MHz
  UPDI clock); Table 34-2 (the receiver's tolerance, +4.76/-3.61 % total,
  +-1.5 % recommended).
* 34.3.1.2: a BREAK is seen only when the UPDI is idle; one that comes while
  it receives makes a frame error, so a debugger sends two (a double BREAK).
* 34.3.1.3: SYNCH is 0x55.
* 34.3.2.3: parity, frame and contention errors put the UPDI in an error
  state in which it ignores everything but a BREAK; recovery is BREAK,
  SYNCH, LDCS of STATUSB (PESIG).
* 34.3.2.4: the guard time is GTVAL idle bits before the start bit of the
  first byte the UPDI sends after receiving; it is the least idle time the
  debugger sees.
* 34.3.3.1 LDS (direct address, data after the guard time; with REPEAT the
  address is sent again each time), 34.3.3.2 STS (address, ACK, data,
  ACK), 34.3.3.5 LDCS (one byte from the CS space after the guard time),
  34.3.3.7 REPEAT (the next instruction RPT_0 + 1 times, at most 255; LD
  data comes out continuously, the guard time on the first byte only).
* 34.5.1 STATUSA: UPDIREV in bits 7:4, reset 0x10. 34.5.2 STATUSB: PESIG in
  bits 2:0, cleared when read (Table 34-7: 1 parity, 2 frame, 3 access
  time-out, 4 clock recovery, 6 bus, 7 contention). 34.5.3 CTRLA: IBDLY
  (bit 7, two idle bits between bytes of a multi-byte LD/LDS), PARD (bit
  5), DTD (bit 4), RSD (bit 3, no ACKs), GTVAL (bits 2:0: 128, 64, 32, 16,
  8, 4, 2 idle bits; 7 reserved). The section headings say "cycles"; 34.3.2.4
  calls them idle bits, which is the reading taken here (unchecked).
* 7.7 Signature Bytes, Table 7-4: ATtiny3216 is 0x1E 0x95 0x21.

The instruction encodings sit in figures the online edition shows only as
pictures, so they are taken from pymcuprog (Microchip's own tool),
``pymcuprog/serialupdi/constants.py`` lines 5-45, and agree with
mraardvark/pyupdi ``updi/constants.py``: LDS 0x00, STS 0x40, LD 0x20, ST
0x60, LDCS 0x80, STCS 0xC0, REPEAT 0xA0, KEY 0xE0; pointer modes *ptr 0,
*ptr++ 4, ptr 8; address size 1/2/3 bytes as 0/4/8; data size 1/2 bytes as
0/1; SYNCH 0x55, ACK 0x40. Addresses go least significant byte first
(``serialupdi/link.py`` lines 272-273). Where the signature row sits in the
data space, 0x1100, and the SRAM, 0x3800 .. 0x3FFF, come from pymcuprog
``deviceinfo/devices/attiny3216.py`` lines 42-43 and 60 (the data sheet's
memory map is a picture: unchecked). The BREAK's recommended length, about
24.6 ms (12 bits at about 488 baud), is from ElTangas/jtag2updi
``source/updi_io.cpp`` lines 74-79, which attributes it to the data sheet;
the chapter read does not state it: unchecked.

Not modelled: the enable sequence of 34.3.2.1, KEY and the SIB, the access
layer's time-out, NVM programming, the ASI registers beyond reading 0.

* :class:`UpdiTarget` is an :class:`~tools.protomodels.onewire.Agent` on a
  :class:`~tools.protomodels.onewire.OneWireBus` (the open-drain wire and its
  pull-up). It measures the baud from each SYNCH, receives frames by
  sampling the middle of every bit, checks parity and both stop bits, runs
  the instruction, and answers after the guard time at the measured baud.
* :func:`decode_frames` turns the wire's edges into UART frames and gives,
  for every edge, how far it lies from the frame's ideal bit grid, so a test
  can hold a sender's bit times to a window.
"""

from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from .onewire import Agent, OneWireBus  # noqa: F401  (OneWireBus: the wire)

CLOCK = 45_450_000          # the signed-off clock, 22 ns

SYNCH, ACK = 0x55, 0x40
LDS, STS, LD, ST, LDCS, STCS, REPEAT, KEY = (0x00, 0x40, 0x20, 0x60,
                                             0x80, 0xC0, 0xA0, 0xE0)
PTR, PTR_INC, PTR_ADDR = 0x00, 0x04, 0x08
ADDR8, ADDR16, ADDR24 = 0x00, 0x04, 0x08
DATA8, DATA16 = 0x00, 0x01
STATUSA, STATUSB, CTRLA, CTRLB = 0, 1, 2, 3
CS_RESET = {STATUSA: 0x10, STATUSB: 0x00, CTRLA: 0x00, CTRLB: 0x00}
IBDLY, PARD, RSD = 0x80, 0x20, 0x08
GUARD_BITS = (128, 64, 32, 16, 8, 4, 2)            # GTVAL 0 .. 6 (34.5.3)
PESIG = dict(parity=1, frame=2, timeout=3, clock=4, bus=6, contention=7)
FRAME_BITS = 12                                     # 1 + 8 + 1 + 2 (34.3.1)
BREAK_BITS = 12                                     # 34.3.1
BREAK_MS = 24.6                                     # jtag2updi (unchecked)
SIG_ADDR = 0x1100
SIGNATURE = (0x1E, 0x95, 0x21)                      # ATtiny3216, Table 7-4
SRAM = (0x3800, 0x0800)


def parity(byte: int) -> int:
    """The even-parity bit: 1 if ``byte`` has an odd number of ones."""
    return bin(byte & 0xFF).count("1") & 1


def frame_levels(byte: int, bad_parity: bool = False) -> List[int]:
    """The 12 levels of one frame, start bit first (34.3.1)."""
    p = parity(byte) ^ (1 if bad_parity else 0)
    return [0] + [(byte >> i) & 1 for i in range(8)] + [p, 1, 1]


def guard_bits(ctrla: int) -> int:
    """Idle bits before the UPDI's first answer byte, from CTRLA.GTVAL."""
    gtval = ctrla & 7
    return GUARD_BITS[gtval] if gtval < 7 else 2    # 7 is reserved


def _level_at(edges: Sequence[Tuple[int, int]], times: List[int], t: float) -> int:
    """The wire's level at time ``t`` (high before the first edge)."""
    import bisect
    i = bisect.bisect_right(times, t) - 1
    return 1 if i < 0 else edges[i][1]


def decode_frames(edges: Sequence[Tuple[int, int]], bit: float,
                  after: int = 0) -> List[dict]:
    """The UART frames and BREAKs on a wire, from its ``(cycle, level)`` edges
    (``OneWireBus.edges``), for a bit of ``bit`` clocks.

    A low that starts while the wire is idle begins a frame: the levels at
    the middle of its 12 bits give ``byte``, ``parity_ok`` and ``stop_ok``,
    and ``edge_errors`` holds, for every edge inside the frame, its distance
    in clocks from the nearest boundary of the ideal grid ``start + k *
    bit``. A low longer than ``BREAK_BITS`` bits is a ``break`` with its
    ``low`` length in clocks. Edges before ``after`` are skipped."""
    times = [c for c, _ in edges]
    out: List[dict] = []
    i, n = 0, len(edges)
    while i < n:
        t0, lv = edges[i]
        if lv != 0 or t0 < after:
            i += 1
            continue
        rise = next((c for c, v in edges[i + 1:] if v == 1), None)
        if rise is None or rise - t0 > BREAK_BITS * bit:
            out.append(dict(kind="break", start=t0, low=None if rise is None else rise - t0))
            if rise is None:
                break
            i = times.index(rise, i)
            continue
        levels = [_level_at(edges, times, t0 + (k + 0.5) * bit) for k in range(FRAME_BITS)]
        byte = sum(levels[1 + k] << k for k in range(8))
        end = t0 + FRAME_BITS * bit
        errs = []
        j = i
        while j < n and edges[j][0] < end - bit / 2:
            off = (edges[j][0] - t0) / bit
            errs.append(edges[j][0] - (t0 + round(off) * bit))
            j += 1
        out.append(dict(kind="frame", start=t0, byte=byte, levels=levels,
                        start_ok=levels[0] == 0, parity_ok=levels[9] == parity(byte),
                        stop_ok=levels[10] == 1 and levels[11] == 1, edge_errors=errs))
        i = j
    return out


class UpdiTarget(Agent):
    """A tinyAVR's UPDI port on the wire (module doc).

    ``memory`` adds bytes to the data space (the signature row is there
    already, at ``SIG_ADDR``); writes land only in ``SRAM``. ``baud`` is
    the bit before the first SYNCH (used only to judge a BREAK). ``cs``
    overrides control and status registers (CTRLA = 0x06 for a guard time
    of 2 bits). ``access_bits`` idle bits are added to the guard time (the
    data bus's access time). ``bad_parity`` holds the indices of answer
    bytes, counted from 0 over the whole run, sent with the wrong parity.

    Records: ``syncs`` ``(cycle, bit)`` for each SYNCH (the measured bit in
    clocks), ``rx`` ``(start, byte)`` for each frame received, ``tx``
    ``(start, byte)`` for each frame sent, ``log`` one tuple per
    instruction, ``breaks`` the cycles of the BREAKs seen, ``errors``
    ``(cycle, PESIG)``."""

    name = "updi"

    def __init__(self, memory: Optional[Dict[int, int]] = None, *,
                 clock: int = CLOCK, baud: float = 115200,
                 cs: Optional[Dict[int, int]] = None, access_bits: float = 0,
                 bad_parity: Iterable[int] = (),
                 signature: Sequence[int] = SIGNATURE) -> None:
        self.clock_hz = clock
        self.bit = clock / baud
        self.cs = dict(CS_RESET)
        self.cs.update(cs or {})
        self.memory = {SIG_ADDR + i: b for i, b in enumerate(signature)}
        self.memory.update(memory or {})
        self.access_bits = access_bits
        self.bad_parity = set(bad_parity)
        self.syncs: List[Tuple[int, float]] = []
        self.rx: List[Tuple[int, int]] = []
        self.tx: List[Tuple[int, int]] = []
        self.log: List[tuple] = []
        self.breaks: List[int] = []
        self.errors: List[Tuple[int, int]] = []
        self.pull = False
        self.error = False
        self.ptr = 0
        self.repeat = 0
        self._prev = 1
        self._low_since: Optional[int] = None
        self._low_idle = False
        self._frame: Optional[dict] = None        # a frame being received
        self._edges: List[Tuple[float, int]] = []  # scheduled drive changes
        self._checks: List[float] = []            # mid-bit times we release
        self._rx_end = 0.0
        self._sent = 0
        self._tx_end: Optional[float] = None      # the end of what it sends
        self._restart()

    # ----------------------------------------------------------------- PHY
    def clock(self, level: int, cycle: int) -> bool:
        fall, rise = self._prev == 1 and level == 0, self._prev == 0 and level == 1
        self._prev = level
        if fall:
            self._low_since = cycle
            self._low_idle = self.error or (self._frame is None and self._tx_end is None)
        elif rise and self._low_since is not None:
            low, self._low_since = cycle - self._low_since, None
            if self._low_idle and low >= BREAK_BITS * self.bit:
                self._break(cycle)                     # 34.3.1.2
                self.wake = cycle + 1
                return self.pull
        if self._tx_end is not None:
            self._drive(level, cycle)
        elif not self.error and self._want:
            self._receive(fall, level, cycle)
        self.wake = self._next_wake(cycle)
        return self.pull

    def _drive(self, level: int, cycle: int) -> None:
        while self._edges and self._edges[0][0] <= cycle + 1:
            self.pull = self._edges.pop(0)[1] == 0     # effective next clock
        while self._checks and self._checks[0] <= cycle:
            self._checks.pop(0)
            if level == 0:                             # released, yet low
                self._fail(cycle, "contention")
                return
        if not self._edges and not self._checks and cycle >= self._tx_end:
            self._tx_end = None
            self._handle(self._proc.send(None))

    def _receive(self, fall: bool, level: int, cycle: int) -> None:
        f = self._frame
        if f is None:
            if fall and self._want == "sync":
                self._frame = dict(kind="sync", falls=[cycle])
            elif fall:
                self._frame = dict(kind="byte", start=cycle, k=0, levels=[], bit=self.bit)
            return
        if "start" not in f:                           # a SYNCH, being measured
            if fall:
                f["falls"].append(cycle)
                if len(f["falls"]) == 5:               # 0x55: a fall every 2 bits
                    bit = (f["falls"][4] - f["falls"][0]) / 8
                    f.update(start=f["falls"][0], k=9, levels=[0] * 9, bit=bit)
            return
        while f["k"] < FRAME_BITS and cycle >= f["start"] + (f["k"] + 0.5) * f["bit"]:
            f["levels"].append(level)
            f["k"] += 1
        if f["k"] == FRAME_BITS:
            self._frame = None
            self._end_frame(f, cycle)

    def _end_frame(self, f: dict, cycle: int) -> None:
        lv = f["levels"]
        byte = sum(lv[1 + k] << k for k in range(8))
        if f["kind"] == "sync":
            byte = SYNCH
        if lv[0] != 0:
            return self._fail(cycle, "clock")
        if not self.cs[CTRLA] & PARD and lv[9] != parity(byte):
            return self._fail(cycle, "parity")
        if lv[10] != 1 or lv[11] != 1:
            return self._fail(cycle, "frame")
        self._rx_end = f["start"] + FRAME_BITS * f["bit"]
        if f["kind"] == "sync":
            self.bit = f["bit"]
            self.syncs.append((f["start"], f["bit"]))
            self._handle(self._proc.send(None))
        else:
            self.rx.append((f["start"], byte))
            self._handle(self._proc.send(byte))

    def _send(self, data: Sequence[int]) -> None:
        """Frames at the measured baud: the first after the guard time
        (34.3.2.4), the rest back to back, or two idle bits apart with
        CTRLA.IBDLY (34.5.3)."""
        bit, level = self.bit, 1
        t = self._rx_end + (guard_bits(self.cs[CTRLA]) + self.access_bits) * bit
        for n, b in enumerate(data):
            if n and self.cs[CTRLA] & IBDLY:
                t += 2 * bit
            self.tx.append((int(round(t)), b))
            for k, v in enumerate(frame_levels(b, self._sent in self.bad_parity)):
                if v != level:
                    self._edges.append((t + k * bit, v))
                    level = v
                if v:
                    self._checks.append(t + (k + 0.5) * bit)
            self._sent += 1
            t += FRAME_BITS * bit
        self._tx_end = t
        self._want = None

    def _fail(self, cycle: int, what: str) -> None:
        """The error state of 34.3.2.3: everything but a BREAK ignored."""
        self.error = True
        self.cs[STATUSB] = PESIG[what]
        self.errors.append((cycle, PESIG[what]))
        self._frame, self._edges, self._checks = None, [], []
        self._tx_end, self.pull, self._want = None, False, None

    def _break(self, cycle: int) -> None:
        self.breaks.append(cycle)
        self.error = False
        self._frame, self._edges, self._checks = None, [], []
        self._tx_end, self.pull, self.repeat = None, False, 0
        self._restart()

    def _next_wake(self, cycle: int) -> int:
        times = []
        if self._edges:
            times.append(self._edges[0][0] - 1)
        if self._checks:
            times.append(self._checks[0])
        if self._tx_end is not None:
            times.append(self._tx_end)
        f = self._frame
        if f is not None and "start" in f:
            times.append(f["start"] + (f["k"] + 0.5) * f["bit"])
        if not times:
            return cycle + (1 << 40)
        return max(cycle + 1, int(-(-min(times) // 1)))

    # ------------------------------------------------------------ protocol
    def _restart(self) -> None:
        self._proc = self._run()
        self._want = None
        self._handle(next(self._proc))

    def _handle(self, req: tuple) -> None:
        if req[0] == "tx":
            self._send(req[1])
        else:
            self._want = req[0]

    def _rx_bytes(self, n: int):
        out = []
        for _ in range(n):
            out.append((yield ("rx",)))
        return out

    def _run(self):
        """The data link layer (34.3.3): one instruction per SYNCH."""
        while True:
            yield ("sync",)
            op = yield ("rx",)
            rpt, self.repeat = self.repeat, 0
            kind, a_size, d_size = op >> 5, ((op >> 2) & 3) + 1, (op & 3) + 1
            if op & 0xF0 == LDCS:
                v = self._cs_read(op & 0x0F)
                self.log.append(("LDCS", op & 0x0F, v))
                yield ("tx", [v])
            elif op & 0xF0 == STCS:
                v = yield ("rx",)
                self._cs_write(op & 0x0F, v)
                self.log.append(("STCS", op & 0x0F, v))
            elif op & 0xE0 == REPEAT:
                cnt = yield from self._rx_bytes(d_size)
                self.repeat = cnt[0] if d_size == 1 else cnt[0] | cnt[1] << 8
                self.log.append(("REPEAT", self.repeat))
            elif kind == LDS >> 5:
                for _ in range(rpt + 1):
                    addr = _le((yield from self._rx_bytes(a_size)))
                    data = [self.read(addr + i) for i in range(d_size)]
                    self.log.append(("LDS", addr, data))
                    yield ("tx", data)
            elif kind == STS >> 5:
                for _ in range(rpt + 1):
                    addr = _le((yield from self._rx_bytes(a_size)))
                    if not self.cs[CTRLA] & RSD:
                        yield ("tx", [ACK])
                    data = yield from self._rx_bytes(d_size)
                    for i, b in enumerate(data):
                        self.write(addr + i, b)
                    self.log.append(("STS", addr, data))
                    if not self.cs[CTRLA] & RSD:
                        yield ("tx", [ACK])
            elif kind == LD >> 5:
                if op & 0x0C == PTR_ADDR:
                    data = [(self.ptr >> (8 * i)) & 0xFF for i in range(d_size)]
                else:
                    data = []
                    for _ in range(rpt + 1):
                        data += [self.read(self.ptr + i) for i in range(d_size)]
                        if op & 0x0C == PTR_INC:
                            self.ptr += d_size
                self.log.append(("LD", op, data))
                yield ("tx", data)
            elif kind == ST >> 5:
                if op & 0x0C == PTR_ADDR:
                    self.ptr = _le((yield from self._rx_bytes(d_size)))
                    self.log.append(("ST ptr", self.ptr))
                    yield ("tx", [ACK])
                else:
                    for _ in range(rpt + 1):
                        data = yield from self._rx_bytes(d_size)
                        for i, b in enumerate(data):
                            self.write(self.ptr + i, b)
                        self.log.append(("ST", self.ptr, data))
                        if op & 0x0C == PTR_INC:
                            self.ptr += d_size
                        if not self.cs[CTRLA] & RSD:
                            yield ("tx", [ACK])
            else:
                self.log.append(("KEY", op))           # not modelled

    def _cs_read(self, a: int) -> int:
        v = self.cs.get(a, 0)
        if a == STATUSB:
            self.cs[STATUSB] = 0                       # cleared on read (34.5.2)
        return v

    def _cs_write(self, a: int, v: int) -> None:
        if a not in (STATUSA, STATUSB):
            self.cs[a] = v & 0xFF

    def read(self, addr: int) -> int:
        return self.memory.get(addr & 0xFFFFFF, 0)

    def write(self, addr: int, value: int) -> None:
        if SRAM[0] <= addr < SRAM[0] + SRAM[1]:
            self.memory[addr] = value & 0xFF


def _le(data: Sequence[int]) -> int:
    return sum(b << (8 * i) for i, b in enumerate(data))
