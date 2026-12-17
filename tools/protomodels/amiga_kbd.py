"""Amiga keyboard link reference model: both ends, and the encoding.

The Amiga keyboard talks to the computer on two open-collector lines,
KCLK and KDAT, both pulled up. The keyboard owns the clock and sends
bytes; the computer answers each byte with a handshake pulse on KDAT.
:class:`AmigaComputerModel` is the computer (the far end for
``firmware/amiga_kbd.loom``), :class:`AmigaKeyboardModel` the keyboard
(the far end for ``firmware/amiga_host.loom``). Both check every edge the
other end makes against the windows below and record each breach in
``violations``.

Source. [HRM] Amiga Hardware Reference Manual, 3rd edition (Commodore-
Amiga, 1991), appendix H "Keyboard Interface", read 2026-12-17 as mirrored
at amigarealm.com/computing/knowledge/hardref/aph.htm (the ADCD 2.1 mirror
at amigadev.elowar.com did not load: expired certificate). Sections
"Keyboard Communications", "Keycodes", "Out-of-Sync Condition", "Power-Up
Sequence" and "Special Codes". No open implementation was read: the TMK
repository has no Amiga converter under ``converter/``, and the MiSTer
Minimig source was not opened; nothing here is taken from either.

==========================================  =========================  =====
Figure                                      Value                      From
==========================================  =========================  =====
bit order on the wire                       6 5 4 3 2 1 0 7 (the byte  [HRM]
                                            rotated left by one, most
                                            significant bit first)
level                                       active low: KDAT low = 1   [HRM]
up/down flag                                bit 7, 1 = key released    [HRM]
KDAT set before KCLK falls                  about 20 us                [HRM]
KCLK low                                    about 20 us                [HRM]
KCLK high, then KDAT may change             about 20 us                [HRM]
bit rate                                    about 60 us a bit,         [HRM]
                                            17 kbit/s
computer samples KDAT                       on the rise of KCLK        [HRM]
                                            (the CIA serial port)
handshake                                   computer pulls KDAT low    [HRM]
                                            after the eighth bit
handshake the keyboard must detect          1 us and longer            [HRM]
handshake software must give                at least 85 us             [HRM]
handshake timeout                           143 ms after the last      [HRM]
                                            clock of the byte
resync                                      clock out a 1, wait 143 ms [HRM]
                                            for a handshake, repeat
after resync                                0xF9 (lost sync), then the [HRM]
                                            byte again; no 0xF9 after
                                            the power-up sync
power-up                                    sync with 1 bits (at most  [HRM]
                                            eight clocks when the
                                            computer runs), then 0xFD,
                                            keys held, 0xFE
special codes                               0x78 reset warning, 0xF9,  [HRM]
                                            0xFA overflow, 0xFC self-
                                            test failed, 0xFD, 0xFE;
                                            sent with the same bit
                                            order, no up flag meaning
==========================================  =========================  =====

Tolerances. The manual gives the three 20 us figures as "about", with no
limits. The model accepts 15 to 25 us for each (``HALF_LO``, ``HALF_HI``)
and 45 to 75 us for a bit: that band is this model's reading, not the
manual's, and is marked so in every violation message. The timeout is
checked as at least 143 ms (a keyboard that waits longer is still in
spec for a computer that handshakes at all) and at most 10 % more.

The model counts in core clocks (``clock_hz``, 45.45 MHz by default, the
chip's signed-off clock) and converts every figure in :meth:`us`. Every
action the models take is on a fixed, legal timing: the keyboard model
uses 20 us halves, the computer model a handshake of ``handshake_us``
(100 us by default) starting ``reply_us`` after the eighth rise.
"""

from __future__ import annotations

from typing import Dict, List, Optional

from .bench import Drive, Lines, Model, PinSpec, pad_of

CLOCK_HZ = 45.45e6

HALF_US = 20.0                          # [HRM] each of the three phases
HALF_LO, HALF_HI = 15.0, 25.0           # this model's reading of "about"
BIT_LO, BIT_HI = 45.0, 75.0             # three phases
HS_DETECT_US = 1.0                      # [HRM] keyboard must see this
HS_MIN_US = 85.0                        # [HRM] software must give this
TIMEOUT_MS = 143.0                      # [HRM]
LOST_SYNC, POWER_UP, POWER_END = 0xF9, 0xFD, 0xFE   # [HRM] special codes
RESET_WARN, OVERFLOW, SELFTEST_FAIL = 0x78, 0xFA, 0xFC


def rotl(byte: int) -> int:
    return ((byte << 1) | (byte >> 7)) & 0xFF


def rotr(byte: int) -> int:
    return ((byte >> 1) | ((byte & 1) << 7)) & 0xFF


def wire_bits(byte: int) -> List[int]:
    """The eight logical bits in wire order: the byte rotated left by one,
    most significant first (6 5 4 3 2 1 0 7) [HRM]."""
    raw = rotl(byte & 0xFF)
    return [(raw >> (7 - i)) & 1 for i in range(8)]


def wire_levels(byte: int) -> List[int]:
    """KDAT's level for each bit: active low [HRM]."""
    return [1 - b for b in wire_bits(byte)]


def decode(bits: List[int]) -> int:
    """Eight logical bits in wire order back to the byte."""
    raw = 0
    for b in bits:
        raw = (raw << 1) | (b & 1)
    return rotr(raw)


def key(code: int, up: bool = False) -> int:
    """A key code (0 to 0x77) and its flag as the byte that is sent."""
    return (code & 0x7F) | (0x80 if up else 0)


class _Timed(Model):
    """Shared clock arithmetic and the violation and measurement records."""

    def __init__(self, clock_hz: float) -> None:
        self.clock_hz = clock_hz
        self.violations: List[str] = []
        self.measured: Dict[str, List[float]] = {}

    def us(self, micro: float) -> int:
        """Microseconds to core clocks (rounded)."""
        return int(round(micro * self.clock_hz / 1e6))

    def to_us(self, clocks: int) -> float:
        return clocks * 1e6 / self.clock_hz

    def _window(self, what: str, clocks: int, lo: float, hi: float,
                src: str = "[HRM] about 20 us; band is the model's") -> None:
        t = self.to_us(clocks)
        m = self.measured.setdefault(what, [t, t])
        m[0], m[1] = min(m[0], t), max(m[1], t)
        if not lo <= t <= hi:
            self.violations.append("%s %.2f us not in %g..%g us %s"
                                   % (what, t, lo, hi, src))


class AmigaComputerModel(_Timed):
    """The computer: samples KDAT at each KCLK rise, decodes every eight
    bits, answers with a handshake and checks the keyboard's timing.

    ``handshake_us`` (default 100, the manual asks at least 85) and
    ``reply_us`` (the pull starts that long after the eighth rise) set the
    answer. ``miss_bits``: indices (counted from 0 over the whole run) of
    rises the computer does not see, to lose sync on purpose. ``preload``:
    bits already counted at start (a computer that ran before the keyboard
    came up). ``passive``: never pull, only watch (a probe beside another
    computer). Results: ``bytes`` (decoded), ``frames`` (per byte: bits,
    rise cycles, handshake start), ``gaps`` (clocks from a KCLK
    rise to the next fall when over 1 ms: the waits for a handshake)."""

    def __init__(self, kclk: PinSpec, kdat: PinSpec, *,
                 clock_hz: float = CLOCK_HZ, handshake_us: float = 100.0,
                 reply_us: float = 2.0, miss_bits=(), preload: int = 0,
                 passive: bool = False) -> None:
        super().__init__(clock_hz)
        self.kclk, self.kdat = pad_of(kclk), pad_of(kdat)
        self.hs_len, self.reply = self.us(handshake_us), self.us(reply_us)
        self.miss = set(miss_bits)
        self.passive = passive
        self.bits: List[int] = [1] * preload
        self.rises: List[int] = []
        self.bytes: List[int] = []
        self.frames: List[Dict] = []

        self.handshakes: List[int] = []
        self.nrise = 0
        self.clk = self.dat = 1
        self.pull_from: Optional[int] = None
        self.pull_to = -1
        self.pulling = False
        self.last_rise = self.last_fall = self.last_change = None
        self.gaps: List[int] = []
        self.watch_hs = None             # probe: False armed, int pull start
        self.dat_now = 1

    @property
    def busy(self) -> bool:
        return self.pull_from is not None

    def drive(self, drive: Drive, cycle: int) -> None:
        if self.pulling:
            drive.pull_low(self.kdat)

    def observe(self, lines: Lines) -> None:
        c = lines.cycle
        clk, dat = lines.get(self.kclk), lines.get(self.kdat)
        if self.pull_from is not None and c + 1 >= self.pull_from:
            if c + 1 < self.pull_to:
                self.pulling = True
            else:
                self.pulling = False
                self.handshakes.append(self.pull_to - self.pull_from)
                self.pull_from = None
                self.hs_end = c
        self.dat_now = dat
        if dat != self.dat and self.pull_from is None and not self.pulling:
            self._data_edge(c, clk)
        if clk != self.clk:
            (self._rise if clk else self._fall)(c, dat)
        self.clk, self.dat = clk, dat

    def _data_edge(self, c: int, clk: int) -> None:
        if getattr(self, "hs_end", None) is not None and c - self.hs_end < 4:
            return                              # our own release settling
        if self.passive and self.watch_hs is not None:
            # A probe: after a byte, the keyboard's release and another
            # computer's handshake are not data. The pull's end re-arms.
            if not self.dat_now and self.watch_hs is False:
                self.watch_hs = c
            elif self.dat_now and self.watch_hs is not False:
                self.handshakes.append(c - self.watch_hs)
                self.watch_hs, self.last_change = None, None
            return
        if not clk:
            self.violations.append("cycle %d: KDAT changed while KCLK low" % c)
        elif (self.last_rise is not None and len(self.bits) % 8
              and c - self.last_rise < self.us(1000)):   # not a resync 1
            self._window("KCLK rise to KDAT change", c - self.last_rise,
                         HALF_LO, HALF_HI)
        self.last_change = c

    def _fall(self, c: int, dat: int) -> None:
        if self.last_rise is not None and c - self.last_rise > self.us(1000):
            self.gaps.append(c - self.last_rise)
        if self.last_change is not None and (
                self.last_rise is None or self.last_change > self.last_rise):
            self._window("KDAT change to KCLK fall", c - self.last_change,
                         HALF_LO, HALF_HI)
        if (self.last_fall is not None and len(self.bits) % 8
                and c - self.last_fall < self.us(1000)):
            self._window("KCLK fall to fall", c - self.last_fall,
                         BIT_LO, BIT_HI, "[HRM] about 60 us; band is the model's")
        self.last_fall = c

    def _rise(self, c: int, dat: int) -> None:
        if self.last_fall is not None:
            self._window("KCLK low", c - self.last_fall, HALF_LO, HALF_HI)
        idx, self.nrise = self.nrise, self.nrise + 1
        self.last_rise = c
        if idx in self.miss:
            return
        self.bits.append(1 - dat)               # active low [HRM]
        self.rises.append(c)
        if len(self.bits) % 8:
            return
        byte = decode(self.bits[-8:])
        self.bytes.append(byte)
        frame = {"byte": byte, "bits": self.bits[-8:], "rise": c, "hs": None}
        self.frames.append(frame)
        if self.passive:
            # under a 1 (KDAT already low) a pull hides: time it from the rise
            self.watch_hs = False if dat else c
        else:
            self.pull_from = c + self.reply
            self.pull_to = self.pull_from + self.hs_len
            frame["hs"] = self.pull_from


class AmigaKeyboardModel(_Timed):
    """The keyboard: sends queued bytes with the manual's 20 us phases,
    releases KDAT 20 us after the eighth rise, waits for the handshake
    (``timeout_ms``, 143 by default) and resyncs as the manual says (a 1
    every timeout until a handshake, then 0xF9 and the byte again).

    It checks the computer: the handshake at least 85 us (``HS_MIN_US``)
    and KDAT never pulled while a byte is on the wire. ``short_next``:
    the next byte is sent with only that many clocks (a bit the computer
    never saw, to lose sync on purpose). Results: ``delivered`` (bytes
    handshaken, 0xF9 included), ``hs_widths`` and ``hs_delays`` (clocks:
    the pull's length, and its start after the last rise), ``timeouts``."""

    def __init__(self, kclk: PinSpec, kdat: PinSpec, *,
                 clock_hz: float = CLOCK_HZ, timeout_ms: float = TIMEOUT_MS,
                 gap_us: float = 40.0) -> None:
        super().__init__(clock_hz)
        self.kclk, self.kdat = pad_of(kclk), pad_of(kdat)
        self.h = self.us(HALF_US)
        self.timeout = self.us(timeout_ms * 1000)
        self.gap = self.us(gap_us)
        self.queue: List[int] = []
        self.delivered: List[int] = []
        self.hs_widths: List[int] = []
        self.hs_delays: List[int] = []
        self.timeouts = 0
        self.short_next: Optional[int] = None
        self.events: List = []            # (cycle, "clk"/"dat", pull)
        self.pclk = self.pdat = False
        self.state = "idle"
        self.current: Optional[int] = None
        self.resync = False
        self.wait_from = 0
        self.last_rise = 0
        self.hs_start: Optional[int] = None
        self.free_at = 0

    @property
    def busy(self) -> bool:
        return self.state != "idle" or bool(self.queue)

    def send(self, *values: int) -> None:
        self.queue.extend(v & 0xFF for v in values)

    def _clock_out(self, t0: int, levels: List[int]) -> None:
        h = self.h
        for i, lv in enumerate(levels):
            t = t0 + 3 * h * i
            self.events += [(t, "dat", lv == 0), (t + h, "clk", True),
                            (t + 2 * h, "clk", False)]
        end = t0 + 3 * h * len(levels)
        self.last_rise = end - h
        self.events.append((end, "dat", False))
        self.events.append((end, "wait", None))
        self.state = "byte"

    def drive(self, drive: Drive, cycle: int) -> None:
        if self.pclk:
            drive.pull_low(self.kclk)
        if self.pdat:
            drive.pull_low(self.kdat)

    def observe(self, lines: Lines) -> None:
        c = lines.cycle
        if self.events:
            rest = []
            for ev in self.events:
                t, what, pull = ev
                if t > c + 1:
                    rest.append(ev)
                elif what == "clk":
                    self.pclk = pull
                elif what == "dat":
                    self.pdat = pull
                else:
                    self.state, self.wait_from = "wait", t
            self.events = rest
        # The computer's own pull on KDAT (the chip's pad drive), so the
        # handshake is timed from its start even under the keyboard's pull.
        port, bit = self.kdat
        chip = bool(((lines.uio_oe & ~lines.uio_out) >> bit) & 1) \
            if port == "uio" else not lines.get(self.kdat)
        if chip and self.hs_start is None:
            if self.state == "byte" and c < self.last_rise:
                self.violations.append("cycle %d: KDAT pulled during a byte" % c)
            elif self.state in ("byte", "wait"):
                self.hs_start = c
                self.hs_delays.append(c - self.last_rise)
        elif not chip and self.hs_start is not None and self.hs_end is None:
            self.hs_end = c
            width = c - self.hs_start
            self.hs_widths.append(width)
            if self.to_us(width) < HS_MIN_US:
                self.violations.append("cycle %d: handshake %.1f us, under "
                                       "the 85 us [HRM] asks" % (c, self.to_us(width)))
        if self.state == "wait":
            if self.hs_end is not None and lines.get(self.kdat):
                self._handshaken(c)
            elif self.hs_start is None and c - self.wait_from >= self.timeout:
                self.timeouts += 1
                self.resync = True
                self._clock_out(c + 1, [0])           # a 1: KDAT low
        elif self.state == "idle" and self.queue and c + 1 >= self.free_at:
            self.current = self.queue.pop(0)
            levels = wire_levels(self.current)
            if self.short_next is not None:
                levels, self.short_next = levels[:self.short_next], None
            self._clock_out(c + 1, levels)

    hs_end: Optional[int] = None

    def _handshaken(self, c: int) -> None:
        if self.resync:
            self.resync = False
            self.queue[:0] = [LOST_SYNC, self.current]
        else:
            self.delivered.append(self.current)
        self.hs_start = self.hs_end = None
        self.state, self.free_at = "idle", c + self.gap
