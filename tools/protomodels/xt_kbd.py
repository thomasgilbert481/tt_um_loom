"""IBM PC/XT keyboard link reference model: both ends, and the framing.

The PC and PC/XT keyboard (model F, scan code set 1) sends to the
computer on two open-collector lines, CLK and DATA, both pulled up. The
keyboard owns the clock and is the only end that sends; the computer can
only hold DATA low (busy) or hold CLK low (a reset request).
:class:`XtHostModel` is the computer (the far end for
``firmware/xt_kbd.loom``), :class:`XtKeyboardModel` the keyboard (the
far end for ``firmware/xt_host.loom``). Both check every edge the other
end makes against the windows below and record each breach in
``violations``.

Sources, read 2026-12-18:

* [TR] IBM Personal Computer XT Technical Reference (March 1986),
  "Keyboard Data Output", "Clock and Data Signals", p. 4-33, and the
  BIOS listing of the PC XT Technical Reference (p. 5-98 KBD_RESET,
  p. 5-32), NOT read in the original: quoted from the TMK wiki page
  "IBM PC XT Keyboard Protocol" (github.com/tmk/tmk_keyboard/wiki),
  sections "References" and "Keyboard soft reset". Every [TR] figure is
  therefore second-hand, marked (via TMK wiki).
* [TMK-XT] TMK, tmk_core/protocol/xt_interrupt.c (master): line 59 to
  67 the hard and soft reset ("pull clock line down for 20ms"), 91 to 97
  the frame ("start(0), start(1), bit0 ... bit7", "read on falling edge
  of clock", "Original IBM XT keyboard sends start(0) bit while some of
  clones don't"), 112 to 114 start(0) ignored, 125 "XT_DATA_LO(); //
  inhibit keyboard sending".
* [TMK-CONV] TMK, converter/xt_usb/matrix.c: lines 105 to 108, a code
  below 0x80 is a make, a code with bit 7 set the break of code & 0x7F.

==========================================  =========================  ==========
Figure                                      Value                      From
==========================================  =========================  ==========
frame                                       start(0), start(1), 8 data [TMK-XT] 91-97
                                            bits LSB first; no parity,
                                            no stop bit
one start bit                               clones send start(1) only  [TMK-XT] 96
start(0) on the IBM keyboard                DATA low at the first      TMK wiki
                                            fall, released about 5 us
                                            later (unchecked)
host reads DATA                             at the CLK fall            [TMK-XT] 92
CLK low                                     25 to 50 us                [TR] 4-33 (via TMK wiki)
CLK high                                    about 60 us                unchecked, no source
DATA valid                                  2.5 us before the fall to  [TR] 4-33 (via TMK wiki)
                                            2.5 us after the rise
busy                                        host holds DATA low; the   [TR] 4-33, [TMK-XT] 125
                                            keyboard waits
reset                                       host holds CLK low 20 ms   [TR] 5-98 (via TMK wiki),
                                                                       [TMK-XT] 64-67
reset answer                                0xAA                       [TR] 5-32 (via TMK wiki)
break code                                  make | 0x80                [TMK-CONV] 105-108
==========================================  =========================  ==========

Bands that are this model's own reading, not a source's: CLK high 40 to
80 us (round "about 60", no source found); a bit period 75 to 125 us; a
keyboard's reset threshold of 10 ms (the keyboard model resets on a CLK
hold of 10 ms or more; the source gives only the BIOS's 20 ms); the
keyboard model's 1 ms from the release of a reset to its 0xAA; the
+-10 % timing of the off-nominal keyboard scenario. Each is marked in the
violation text.

The model counts in core clocks (``clock_hz``, 45.45 MHz by default, the
chip's signed-off clock) and converts every figure in :meth:`us`.
"""

from __future__ import annotations

from typing import Dict, List, Optional

from .bench import Drive, Lines, Model, PinSpec, pad_of

CLOCK_HZ = 45.45e6

LOW_LO, LOW_HI = 25.0, 50.0             # [TR] 4-33 (via TMK wiki)
HIGH_LO, HIGH_HI = 40.0, 80.0           # the model's band round "about 60"
BIT_LO, BIT_HI = 75.0, 125.0            # the model's band
VALID_US = 2.5                          # [TR] 4-33: before fall, after rise
RESET_MS = 20.0                         # [TR] 5-98, [TMK-XT] 64-67
RESET_MIN_MS = 10.0                     # the keyboard model's threshold
RESET_ANSWER = 0xAA                     # [TR] 5-32
FRAME_GAP_US = 500.0                    # a pause this long ends a frame


def frame_bits(code: int, form: str = "ibm") -> List[int]:
    """The logical bits of a frame in wire order [TMK-XT] 91-97."""
    data = [(code >> i) & 1 for i in range(8)]
    return ([0, 1] if form == "ibm" else [1]) + data


def make(code: int) -> int:
    return code & 0x7F


def brk(code: int) -> int:
    """The break code of a make code [TMK-CONV] 105-108."""
    return (code & 0x7F) | 0x80


class _Timed(Model):
    """Shared clock arithmetic and the violation and measurement records."""

    def __init__(self, clock_hz: float) -> None:
        self.clock_hz = clock_hz
        self.violations: List[str] = []
        self.measured: Dict[str, List[float]] = {}

    def us(self, micro: float) -> int:
        return int(round(micro * self.clock_hz / 1e6))

    def to_us(self, clocks: int) -> float:
        return clocks * 1e6 / self.clock_hz

    def _window(self, what: str, clocks: int, lo: float, hi: float,
                src: str) -> None:
        t = self.to_us(clocks)
        m = self.measured.setdefault(what, [t, t])
        m[0], m[1] = min(m[0], t), max(m[1], t)
        if not lo <= t <= hi:
            self.violations.append("%s %.2f us not in %g..%g us %s"
                                   % (what, t, lo, hi, src))


class XtHostModel(_Timed):
    """The computer: reads DATA at each CLK fall [TMK-XT] 92, also at the
    rise (the two must agree, but for the IBM start(0)), frames bytes and
    checks the keyboard's timing against [TR].

    ``busy_us``: after each frame's last rise, hold DATA low this long
    (0: never; ``busy_frames`` limits it to those frame indices). The
    keyboard must not start a frame meanwhile. :meth:`reset` holds CLK
    low (20 ms by default). Results: ``bytes``, ``frames`` (per frame:
    form, bits, fall and rise cycles), ``busy`` (start, end cycles of each
    hold), ``resets`` (start, end)."""

    def __init__(self, clk: PinSpec, dat: PinSpec, *,
                 clock_hz: float = CLOCK_HZ, busy_us: float = 0.0,
                 busy_frames=None) -> None:
        super().__init__(clock_hz)
        self.clk, self.dat = pad_of(clk), pad_of(dat)
        self.busy_len = self.us(busy_us)
        self.busy_frames = None if busy_frames is None else set(busy_frames)
        self.bytes: List[int] = []
        self.frames: List[Dict] = []
        self.busy: List[List[int]] = []
        self.resets: List[List[int]] = []
        self.holds_seen: List[int] = []     # CLK holds by another computer
        self.cur: Optional[Dict] = None
        self.c_lvl = self.d_lvl = 1
        self.last_fall = self.last_rise = self.last_change = None
        self.pull_dat = self.pull_clk = False
        self.dat_to = self.clk_to = -1
        self.quiet_to = -1               # our own release settling
        self.reset_req: Optional[float] = None

    def reset(self, hold_ms: float = RESET_MS) -> None:
        self.reset_req = hold_ms

    @property
    def holding(self) -> bool:
        return self.pull_clk or self.pull_dat or self.reset_req is not None

    def drive(self, drive: Drive, cycle: int) -> None:
        if self.pull_clk:
            drive.pull_low(self.clk)
        if self.pull_dat:
            drive.pull_low(self.dat)

    def observe(self, lines: Lines) -> None:
        c = lines.cycle
        if self.reset_req is not None and not self.pull_clk:
            self.pull_clk, self.clk_to = True, c + 1 + self.us(
                self.reset_req * 1000)
            self.resets.append([c + 1, None])
            self.reset_req, self.cur = None, None
        if self.pull_clk and c + 1 >= self.clk_to:
            self.pull_clk, self.quiet_to = False, c + 8
            self.resets[-1][1] = c + 1
        if self.pull_dat and c + 1 >= self.dat_to:
            self.pull_dat, self.quiet_to = False, c + 8
            self.busy[-1][1] = c + 1
        clk, dat = lines.get(self.clk), lines.get(self.dat)
        mine = self.pull_clk or self.pull_dat or c < self.quiet_to
        if dat != self.d_lvl and not mine:
            self._data_edge(c, clk, dat)
        if clk != self.c_lvl and not (self.pull_clk or c < self.quiet_to):
            (self._rise if clk else self._fall)(c, dat)
        self.c_lvl, self.d_lvl = clk, dat

    def _data_edge(self, c: int, clk: int, dat: int) -> None:
        cur = self.cur
        if not clk and cur is not None:
            if (len(cur["bits"]) == 1 and cur["bits"][0] == 0 and dat
                    and len(cur["rises"]) == 0):
                cur["start0_us"] = self.to_us(c - self.last_fall)
            else:
                self.violations.append(
                    "cycle %d: DATA changed while CLK low [TR] 4-33" % c)
        elif cur is not None and self.last_rise is not None \
                and self.last_rise >= cur["falls"][0]:
            self._window("DATA hold after rise", c - self.last_rise,
                          VALID_US, 1e9, "[TR] 4-33 (via TMK wiki)")
        self.last_change = c

    def _fall(self, c: int, dat: int) -> None:
        if self.pull_dat:
            self.violations.append("cycle %d: CLK fell while DATA held busy "
                                   "[TR] 4-33" % c)
        cur = self.cur
        if cur is not None and c - self.last_rise > self.us(FRAME_GAP_US):
            self.violations.append("cycle %d: frame cut after %d bits"
                                   % (c, len(cur["bits"])))
            cur = self.cur = None
        if cur is None:
            cur = self.cur = {"bits": [], "falls": [], "rises": [],
                              "form": "ibm" if not dat else "clone"}
        else:
            self._window("CLK high", c - self.last_rise, HIGH_LO, HIGH_HI,
                         "(about 60 us, unchecked; band is the model's)")
            self._window("CLK fall to fall", c - self.last_fall, BIT_LO,
                         BIT_HI, "(band is the model's)")
        if self.last_change is not None and (
                self.last_rise is None or self.last_change > self.last_rise):
            self._window("DATA set-up before fall", c - self.last_change,
                         VALID_US, 1e9, "[TR] 4-33 (via TMK wiki)")
        cur["bits"].append(dat)
        cur["falls"].append(c)
        self.last_fall = c

    def _rise(self, c: int, dat: int) -> None:
        cur = self.cur
        self.last_rise = c
        if cur is None or self.last_fall is None:
            return
        if (c - self.last_fall > self.us(FRAME_GAP_US) and not cur["rises"]):
            # another computer's CLK hold (a reset), seen by a listener
            self.holds_seen.append(c - self.last_fall)
            self.cur = None
            return
        self._window("CLK low", c - self.last_fall, LOW_LO, LOW_HI,
                     "[TR] 4-33 (via TMK wiki)")
        i = len(cur["rises"])
        cur["rises"].append(c)
        if dat != cur["bits"][i] and not (i == 0 and cur["form"] == "ibm"):
            self.violations.append("cycle %d: bit %d reads %d at the fall, "
                                   "%d at the rise" % (c, i, cur["bits"][i], dat))
        need = 10 if cur["form"] == "ibm" else 9
        if len(cur["rises"]) < need:
            return
        bits = cur["bits"]
        if cur["form"] == "ibm" and bits[1] != 1:
            self.violations.append("cycle %d: start(0) not followed by "
                                   "start(1)" % c)
        data = bits[-8:]
        cur["byte"] = sum(b << k for k, b in enumerate(data))
        self.bytes.append(cur["byte"])
        self.frames.append(cur)
        self.cur = None
        n = len(self.frames) - 1
        if self.busy_len and (self.busy_frames is None or n in self.busy_frames):
            self.pull_dat, self.dat_to = True, c + 1 + self.busy_len
            self.busy.append([c + 1, None])


class XtKeyboardModel(_Timed):
    """The keyboard: sends queued scan codes with CLK low ``low_us`` (40)
    and high ``high_us`` (60), DATA set ``setup_us`` (20) before each fall
    and held to the same point of the next bit, all times ``scale``. The
    ``form`` "ibm" sends start(0) and lets DATA go ``start0_us`` (5,
    TMK wiki) after the first fall; "clone" sends start(1) only.

    Before a frame it waits for DATA high (the computer not busy) and
    ``gap_us`` of quiet. It checks the computer: DATA never pulled during
    a frame before its last rise, CLK never pulled during a frame. A CLK
    hold by the computer of ``RESET_MIN_MS`` or more is a reset: the queue
    is cleared and ``RESET_ANSWER`` is sent ``answer_us`` after the
    release. Results: ``sent`` (codes clocked out), ``frame_start`` and
    ``frame_end`` cycles, ``waits`` (clocks waited on a busy computer per
    frame), ``holds`` (clocks of each computer CLK hold), ``busy_pulls``
    (start, end of each computer DATA pull)."""

    def __init__(self, clk: PinSpec, dat: PinSpec, *,
                 clock_hz: float = CLOCK_HZ, form: str = "ibm",
                 scale: float = 1.0, low_us: float = 40.0,
                 high_us: float = 60.0, setup_us: float = 20.0,
                 start0_us: float = 5.0, gap_us: float = 200.0,
                 answer_us: float = 1000.0) -> None:
        super().__init__(clock_hz)
        self.clk, self.dat = pad_of(clk), pad_of(dat)
        self.form = form
        self.low, self.high = self.us(low_us * scale), self.us(high_us * scale)
        self.setup = self.us(setup_us * scale)
        self.start0 = self.us(start0_us)
        self.gap, self.answer = self.us(gap_us), self.us(answer_us)
        self.queue: List[int] = []
        self.sent: List[int] = []
        self.frame_start: List[int] = []
        self.frame_end: List[int] = []
        self.waits: List[int] = []
        self.holds: List[int] = []
        self.busy_pulls: List[List[int]] = []
        self.events: List = []
        self.pclk = self.pdat = False
        self.state = "idle"
        self.free_at = 0
        self.wait_from: Optional[int] = None
        self.last_rise = 0
        self.hold_from: Optional[int] = None
        self.dat_from: Optional[int] = None

    @property
    def busy(self) -> bool:
        return self.state != "idle" or bool(self.queue)

    def send(self, *codes: int) -> None:
        self.queue.extend(c & 0xFF for c in codes)

    def _clock_out(self, t0: int, code: int) -> None:
        bits = frame_bits(code, self.form)
        period = self.low + self.high
        t = t0
        for i, b in enumerate(bits):
            fall = t + self.setup
            self.events += [(t, "dat", b == 0), (fall, "clk", True),
                            (fall + self.low, "clk", False)]
            if i == 0 and self.form == "ibm":
                self.events.append((fall + self.start0, "dat", False))
            t += period
        self.last_rise = t - period + self.setup + self.low
        self.events += [(t, "dat", False), (t, "end", None)]
        self.sent.append(code)
        self.frame_start.append(t0)
        self.state = "frame"

    def drive(self, drive: Drive, cycle: int) -> None:
        if self.pclk:
            drive.pull_low(self.clk)
        if self.pdat:
            drive.pull_low(self.dat)

    def _chip(self, lines: Lines, pad) -> bool:
        port, bit = pad
        if port == "uio":
            return bool(((lines.uio_oe & ~lines.uio_out) >> bit) & 1)
        return not lines.get(pad)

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
                    self.state, self.free_at = "idle", t + self.gap
                    self.frame_end.append(t)
            self.events = rest
        ck, dk = self._chip(lines, self.clk), self._chip(lines, self.dat)
        if self.state == "frame":
            if ck:
                self.violations.append("cycle %d: CLK pulled during a frame" % c)
            if dk and c < self.last_rise:
                self.violations.append("cycle %d: DATA pulled during a frame "
                                       "[TR] 4-33" % c)
        if dk and self.dat_from is None:
            self.dat_from = c
        elif not dk and self.dat_from is not None:
            self.busy_pulls.append([self.dat_from, c])
            self.dat_from = None
        if ck and self.hold_from is None and self.state != "frame":
            self.hold_from = c
        elif not ck and self.hold_from is not None:
            width = c - self.hold_from
            self.hold_from = None
            self.holds.append(width)
            if self.to_us(width) >= RESET_MIN_MS * 1000:
                self.queue = [RESET_ANSWER]
                self.free_at = c + self.answer
        if self.state != "idle" or not self.queue or c + 1 < self.free_at:
            return
        if self.hold_from is not None or not lines.get(self.dat):
            if self.wait_from is None:
                self.wait_from = c          # the computer is busy
            return
        self.waits.append(0 if self.wait_from is None else c - self.wait_from)
        self.wait_from = None
        self._clock_out(c + 1, self.queue.pop(0))
