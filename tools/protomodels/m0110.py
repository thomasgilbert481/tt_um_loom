"""Macintosh M0110 keyboard link reference model: a model Mac and a model
keyboard.

The Macintosh 128K, 512K and Plus talk to their keyboard (M0110, M0110A)
on two open-collector lines, CLOCK and DATA, both pulled up and idle high.
This is not ADB (``tools/protomodels/adb.py``). The keyboard always drives
CLOCK. The Mac pulls DATA low to ask for the clock; the keyboard clocks a
one-byte command in and then a one-byte reply out, most significant bit
first. :class:`MacModel` is the Mac (the far end for
``firmware/m0110_kbd.loom``), :class:`M0110KeyboardModel` the keyboard (the
far end for ``firmware/m0110_host.loom``). Each checks every edge the other
end makes against the figures below and records a breach in
``violations``; ``measured`` keeps the range of every timed interval.

Sources (written from these, never from the firmware):

[TI]   Apple, "Macintosh 128K/512K Computer Technical Information", p. 20
       (keyboard), as quoted on the TMK firmware wiki page "Apple M0110
       Keyboard Protocol" (github.com/tmk/tmk_keyboard/wiki), read
       2026-12-19. Second-hand: the Apple document was not read.
[TMKH] TMK keyboard firmware, tmk_core/protocol/m0110.h, the M0110_*
       defines (about lines 58 to 67 and 75), read 2026-12-19.
[TMKC] TMK keyboard firmware, tmk_core/protocol/m0110.c: the signalling
       diagram in the top comment and m0110_send(), read 2026-12-19.
[CLK]  Thomas Harte's CLK emulator, Machines/Apple/Macintosh/Keyboard.hpp
       (applefritter mirror, commit 09132306), read 2026-12-19.
Not read: Apple's "Macintosh Keyboard Specification" (Nov. 1983; the
bitsavers copy refused the fetch), "Guide to the Macintosh Family
Hardware" and Inside Macintosh. So every figure below is unchecked against
Apple's own text.

===========================================  ==================  ===========
Figure                                       Value               From
===========================================  ==================  ===========
bit order                                    most significant    [TI] [TMKC]
                                             bit first
keyboard to Mac: cycle                       330 us              [TI] [CLK]
  CLOCK low / high                           160 us / 170 us     [TI] [CLK]
                                             (TMKC's diagram:
                                             180 high)
  DATA set before CLOCK falls                40 us               [TI] [CLK]
  DATA held                                  330 us              [TI]
  Mac latches DATA                           on the rise         [TI] [CLK]
Mac to keyboard: cycle                       400 us              [TI] [CLK]
  CLOCK low / high                           180 us / 220 us     [TI] [CLK]
  Mac changes DATA                           on the fall         [TI] [CLK]
  keyboard reads DATA                        80 us after rise    [TI] [CLK]
request to send                              Mac pulls DATA low  [TI] [CLK]
request to first fall (a real keyboard)      840 us              [TMKC] diag.
ready for the reply                          Mac sets DATA high  [TI]
Mac holds the last bit                       80 us (comment),    [TMKC]
                                             100 us (code)
Inquiry 0x10, Instant 0x14, Model 0x16,      codes               [TMKH] [CLK]
Test 0x36
Null 0x7B, Keypad 0x79, ACK 0x7D, NAK 0x77   codes               [TMKH] [CLK]
Inquiry with no key: Null after              0.25 s              [CLK]
model number byte                            bit 0 = 1, bits 3:1 [TI] (wiki)
                                             model, 6:4 next
                                             device, 7 chained
M0110 (GS536) model number                   0x03                wiki table
key transition                               bit 7 = 1 key up,   [TI]
                                             bit 0 = 1
===========================================  ==================  ===========

The TMK wiki's own command table gives Instant 0x12, Model 0x14 and Test
0x16; its code ([TMKH]) and [CLK] agree on 0x14, 0x16 and 0x36, which
this model uses.

Tolerances. The sources give nominal figures and no limits. The models
accept each half-cycle and setup figure within ``TOL`` (10 per cent) of
nominal, plus 1 us for the synchroniser and the slot grid; that band is
this model's reading, not the sources', and every violation message says
so. Setup and hold are checked as minimums: DATA must not change while
CLOCK is low (either direction), the keyboard's reply bit must be on DATA
at least 40 us (less the band) before the fall, and the Mac's command bit
must be stable from 10 us after the fall through the keyboard's read 80 us
after the rise.

The models count in core clocks (``clock_hz``, 45.45 MHz by default, the
signed-off clock) and convert every figure with :meth:`_Timed.us`. Each
model runs its side as a small coroutine of waits (see ``_Proc``).
"""

from __future__ import annotations

from typing import Dict, List, Optional

from .bench import Drive, Lines, Model, PinSpec, pad_of

CLOCK_HZ = 45.45e6

INQUIRY, INSTANT, MODEL_CMD, TEST = 0x10, 0x14, 0x16, 0x36     # [TMKH]
NULL, KEYPAD, ACK, NAK = 0x7B, 0x79, 0x7D, 0x77                 # [TMKH]
M0110_MODEL = 0x03                      # wiki table, M0110 (GS536)

K2M_LOW, K2M_HIGH, K2M_SETUP = 160.0, 170.0, 40.0               # [TI]
K2M_HOLD = K2M_HIGH - K2M_SETUP         # 130 us: DATA held past the rise [TI]
M2K_LOW, M2K_HIGH, M2K_READ = 180.0, 220.0, 80.0                # [TI]
RTS_US = 840.0                          # [TMKC] diagram
INQUIRY_WAIT_US = 250_000.0             # [CLK]
HOLD_US = 100.0                         # [TMKC] code
TOL, SLACK_US = 0.10, 1.0               # this model's band
BAND = "(nominal [TI]; the 10 per cent band is the model's)"


def key(code: int, up: bool = False) -> int:
    """A raw key transition: the key number (0 to 63) in bits 6:1 as
    the keyboard sends it ([TI]: bit 7 up, bit 0 always 1)."""
    return ((code & 0x3F) << 1) | 1 | (0x80 if up else 0)


def bits_msb(byte: int) -> List[int]:
    return [(byte >> (7 - i)) & 1 for i in range(8)]


class _Timed(Model):
    """The clock arithmetic, the records and a coroutine runner.

    A model's behaviour is a generator that yields what it waits for: an
    int (the bench cycle from which its next drive applies) or a callable
    (true once the lines allow it to go on). :meth:`observe` updates the
    lines and edges of the cycle that just ran, runs the subclass's
    checks, then resumes the generator as far as it can; what it sets
    then is driven from the next cycle."""

    def __init__(self, clk: PinSpec, dat: PinSpec, clock_hz: float) -> None:
        self.clk_pad, self.dat_pad = pad_of(clk), pad_of(dat)
        self.clock_hz = clock_hz
        self.violations: List[str] = []
        self.measured: Dict[str, List[float]] = {}
        self.now = 0                      # the next cycle to be driven
        self.clk = self.dat = 1
        self.fell = self.rose = self.dchg = False
        self.pull_clk = self.pull_dat = False
        self._gen = self._main()
        self._wait = None

    # ------------------------------------------------------------ helpers
    def us(self, micro: float) -> int:
        """Microseconds to core clocks (rounded)."""
        return int(round(micro * self.clock_hz / 1e6))

    def to_us(self, clocks: int) -> float:
        return clocks * 1e6 / self.clock_hz

    def _record(self, what: str, clocks: int) -> float:
        t = self.to_us(clocks)
        m = self.measured.setdefault(what, [t, t])
        m[0], m[1] = min(m[0], t), max(m[1], t)
        return t

    def _window(self, what: str, clocks: int, nominal: float) -> None:
        """Nominal figure within the model's band."""
        t = self._record(what, clocks)
        lo = nominal * (1 - TOL) - SLACK_US
        hi = nominal * (1 + TOL) + SLACK_US
        if not lo <= t <= hi:
            self.violations.append("cycle %d: %s %.2f us not in %.1f..%.1f us %s"
                                   % (self.now, what, t, lo, hi, BAND))

    def _at_least(self, what: str, clocks: int, minimum: float) -> None:
        t = self._record(what, clocks)
        if t < minimum:
            self.violations.append("cycle %d: %s %.2f us, under %.1f us %s"
                                   % (self.now, what, t, minimum, BAND))

    def _fail(self, text: str) -> None:
        self.violations.append("cycle %d: %s" % (self.now, text))

    # -------------------------------------------------------------- bench
    def drive(self, drive: Drive, cycle: int) -> None:
        if self.pull_clk:
            drive.pull_low(self.clk_pad)
        if self.pull_dat:
            drive.pull_low(self.dat_pad)

    def observe(self, lines: Lines) -> None:
        clk, dat = lines.get(self.clk_pad), lines.get(self.dat_pad)
        self.now = lines.cycle + 1
        self.fell, self.rose = self.clk and not clk, clk and not self.clk
        self.dchg = dat != self.dat
        self.clk, self.dat = clk, dat
        if self.fell or self.rose or self.dchg:
            self._edges()
        self._resume()

    def _resume(self) -> None:
        while self._gen is not None:
            w = self._wait
            if w is not None and not (self.now >= w if isinstance(w, int) else w()):
                return
            try:
                self._wait = next(self._gen)
            except StopIteration:
                self._gen = None

    def _edges(self) -> None:           # pragma: no cover - overridden
        pass

    def _main(self):                    # pragma: no cover - overridden
        yield None


class MacModel(_Timed):
    """The Mac: sends each command of :meth:`send` and latches the reply,
    checking the keyboard's clock and DATA against [TI].

    ``hold_us`` (default 100, [TMKC]'s code) is how long the last command
    bit stays on DATA past the eighth rise before the Mac sets DATA high.
    ``reply_timeout_us`` (default 0.3 s; no source gives the Mac's) ends
    the wait for a reply with ``None``. Results: ``answers`` (one per
    command: the reply byte or ``None``), ``latency`` (clocks from the
    request to the first fall), ``reply_delay`` (clocks from DATA high to
    the reply's first fall)."""

    def __init__(self, clk: PinSpec, dat: PinSpec, *,
                 clock_hz: float = CLOCK_HZ, hold_us: float = HOLD_US,
                 reply_timeout_us: float = 300_000.0) -> None:
        self.hold_us, self.timeout_us = hold_us, reply_timeout_us
        self.queue: List[int] = []
        self.answers: List[Optional[int]] = []
        self.latency: List[int] = []
        self.reply_delay: List[int] = []
        self.reply_falls: List[int] = []     # cycle of each reply's first fall
        self.phase = "idle"
        self.t_fall = self.t_rise = self.t_data = None
        self.nbit = 0
        super().__init__(clk, dat, clock_hz)

    def send(self, *commands: int) -> None:
        self.queue.extend(c & 0xFF for c in commands)

    @property
    def busy(self) -> bool:
        return bool(self.queue) or self.phase != "idle"

    def _main(self):
        while True:
            yield lambda: bool(self.queue)
            cmd = self.queue.pop(0)
            yield lambda: self.clk == 1 and self.dat == 1
            t_req = self.now
            self.phase, self.nbit, self.t_fall, self.t_data = "cmd", 0, None, None
            self.pull_dat = True                        # the request [TI]
            for b in bits_msb(cmd):
                yield lambda: self.fell
                if self.nbit == 0:
                    self.latency.append(self.now - t_req)
                self.pull_dat = not b                   # on the fall [TI]
                yield lambda: self.rose
                self.nbit += 1
            self.phase = "hold"
            yield self.now + self.us(self.hold_us)
            self.pull_dat = False                       # ready [TI]
            t_ready = self.now
            self.phase, self.nbit = "wait", 0
            end = t_ready + self.us(self.timeout_us)
            yield lambda: self.fell or self.now >= end
            if not self.fell:
                self.answers.append(None)
                self.phase = "idle"
                continue
            self.reply_delay.append(self.now - t_ready)
            self.reply_falls.append(self.now)
            self.phase, val = "reply", 0
            for i in range(8):
                if i:
                    yield lambda: self.fell
                yield lambda: self.rose
                val = (val << 1) | self.dat             # latched on the rise
                self.nbit += 1
            self.answers.append(val)
            self.phase = "after"
            yield lambda: self.dat == 1 or self.fell
            self.phase = "idle"

    def _edges(self) -> None:
        c, ph = self.now, self.phase
        if self.fell:
            if ph == "hold" or (ph == "wait" and self.pull_dat):
                self._fail("CLOCK fell before the Mac set DATA high")
            if self.t_rise is not None and ph == "cmd" and self.nbit:
                self._window("command CLOCK high", c - self.t_rise, M2K_HIGH)
            if self.t_rise is not None and ph == "reply" and self.nbit:
                self._window("reply CLOCK high", c - self.t_rise, K2M_HIGH)
            if ph in ("wait", "reply") and self.t_data is not None:
                # the last DATA change (or the Mac's own release, for a
                # first bit of 1): at least the 40 us set-up
                self._at_least("reply DATA set-up to CLOCK fall",
                               c - self.t_data,
                               K2M_SETUP * (1 - TOL) - SLACK_US)
            if ph == "after" or ph == "idle":
                self._fail("a falling edge with no request")
            self.t_fall = c
        if self.rose and self.t_fall is not None:
            what = "command CLOCK low" if ph in ("cmd", "hold") else "reply CLOCK low"
            self._window(what, c - self.t_fall,
                         M2K_LOW if ph in ("cmd", "hold") else K2M_LOW)
            self.t_rise = c
        if self.dchg and ph in ("wait", "reply", "after") and not self.pull_dat:
            if not self.clk and not self.fell:
                self._fail("DATA changed while CLOCK was low")
            if ph in ("reply", "after") and self.t_rise is not None:
                self._window("reply CLOCK rise to DATA change",
                             c - self.t_rise, K2M_HOLD)
            self.t_data = c


class M0110KeyboardModel(_Timed):
    """The keyboard: clocks each command in, answers it, and checks the
    Mac's DATA against [TI].

    ``rts_us`` (default 840, [TMKC]'s diagram) is how long after DATA goes
    low the first fall comes. ``inquiry_wait_us`` (default 0.25 s, [CLK]):
    an Inquiry with no key in :meth:`press` gets Null after it.
    ``model``: the Model reply (0x03, the M0110). ``stop_after``: clock
    only that many bits of the next reply, then fall silent (a keyboard
    pulled out); one-shot. Results: ``commands``, ``replies`` (the bytes
    sent whole), ``ready_hold`` (clocks from the eighth command rise to the
    Mac's DATA high), ``stops``."""

    def __init__(self, clk: PinSpec, dat: PinSpec, *,
                 clock_hz: float = CLOCK_HZ, rts_us: float = RTS_US,
                 inquiry_wait_us: float = INQUIRY_WAIT_US,
                 model: int = M0110_MODEL,
                 stop_after: Optional[int] = None) -> None:
        self.rts_us, self.wait_us = rts_us, inquiry_wait_us
        self.model, self.stop_after = model, stop_after
        self.keys: List[int] = []
        self.commands: List[int] = []
        self.replies: List[int] = []
        self.ready_hold: List[int] = []
        self.stops = 0
        self.phase = "idle"
        self.t_fall: Optional[int] = None
        super().__init__(clk, dat, clock_hz)

    def press(self, *codes: int) -> None:
        """Key transitions for the next Inquiries and Instants."""
        self.keys.extend(c & 0xFF for c in codes)

    @property
    def busy(self) -> bool:
        return self.phase != "idle"

    def _answer(self, cmd: int):
        if cmd == INSTANT:
            return self.keys.pop(0) if self.keys else NULL
        if cmd == MODEL_CMD:
            return self.model
        if cmd == TEST:
            return ACK
        return None                     # no source gives a reply

    def _main(self):
        us = self.us
        while True:
            self.phase = "idle"
            yield self.now + 2                  # our own release reaches the line
            yield lambda: self.dat == 0
            yield self.now + us(self.rts_us)
            if self.dat:
                self._fail("the Mac let DATA go before the clock started")
                continue
            self.phase, cmd, t0 = "cmd", 0, self.now
            for i in range(8):
                t = t0 + i * us(M2K_LOW + M2K_HIGH)
                yield t
                self.t_fall, self.pull_clk = self.now, True
                yield t + us(M2K_LOW)
                self.pull_clk = False
                last_rise = self.now
                yield t + us(M2K_LOW + M2K_READ)
                cmd = (cmd << 1) | self.dat             # [TI]: 80 us after
            self.phase = "ready"
            yield lambda: self.dat == 1
            self.ready_hold.append(self.now - last_rise)
            self._at_least("last command rise to DATA high",
                           self.now - last_rise, M2K_READ)
            self.commands.append(cmd)
            if cmd == INQUIRY:
                end = self.now + us(self.wait_us)
                yield lambda: bool(self.keys) or self.now >= end
                reply = self.keys.pop(0) if self.keys else NULL
            else:
                reply = self._answer(cmd)
            if reply is None:
                continue
            self.phase, t0, whole = "reply", self.now, True
            for i, b in enumerate(bits_msb(reply)):
                if self.stop_after is not None and i >= self.stop_after:
                    whole = False
                    break
                t = t0 + i * us(K2M_LOW + K2M_HIGH)
                yield t
                self.pull_dat = not b                   # 40 us before the fall
                yield t + us(K2M_SETUP)
                self.pull_clk = True
                yield t + us(K2M_SETUP + K2M_LOW)
                self.pull_clk = False                   # the Mac latches
            else:
                yield t0 + 8 * us(K2M_LOW + K2M_HIGH)   # held 130 us
            self.pull_dat = self.pull_clk = False
            if whole:
                self.replies.append(reply)
            else:
                self.stops += 1
                self.stop_after = None

    def _edges(self) -> None:
        c, ph = self.now, self.phase
        if self.fell and not self.pull_clk:
            self._fail("CLOCK pulled low by the Mac (only the keyboard drives it)")
        if not self.dchg:
            return
        if ph == "cmd":
            d = None if self.t_fall is None else c - self.t_fall
            if d is None or self.to_us(d) > 10.0 + SLACK_US:
                self._fail("command DATA changed %s after the fall (the Mac "
                           "changes it on the fall [TI]; the model allows 10 us)"
                           % ("-" if d is None else "%.1f us" % self.to_us(d)))
            else:
                self._record("command CLOCK fall to DATA change", d)
        elif ph == "ready" and not self.dat:
            self._fail("DATA pulled low again before the reply")
        elif ph == "reply" and not self.dat and not self.pull_dat:
            self._fail("DATA pulled low by the Mac during the reply")
