"""PS/2 reference model, host side: the far end for a PS/2 *device* program.

:class:`Ps2HostModel` is a PS/2 host (the keyboard controller of a PC) on
two open-collector lines, CLK and DATA, both pulled up by the board. It
does what a host does and checks every edge the device makes against the
timing windows of the sources below; ``tools/protomodels/ps2.py`` is the
other way round (a device model for ``ps2_host.loom``).

Sources. [C] Adam Chapweske, "The PS/2 Mouse/Keyboard Protocol" (1999, as
mirrored at burtonsys.com/ps2_chapweske.htm, read 2026-12-16): sections
"Communication: General Description", "Device-to-Host" and "Host-to-Device
Communication". [IBM] IBM PS/2 Hardware Interface Technical Reference,
keyboard and auxiliary device chapters: not read here; the figure taken
from it is marked unchecked.

==========================================  =========================  =====
Figure                                      Value                      From
==========================================  =========================  =====
CLK frequency                               10 to 16.7 kHz             [C]
CLK high, CLK low (each half)               30 to 50 us                [C]
device to host: CLK rise to DATA change     at least 5 us              [C]
device to host: DATA change to CLK fall     5 to 25 us                 [C]
CLK high before a device may transmit       at least 50 us             [C]
host inhibit: CLK held low                  at least 100 us            [C]
abort and re-send if inhibited              before the 11th pulse [C];
                                            before the 10th bit [IBM,
                                            unchecked]
request to send                             CLK low >= 100 us, DATA    [C]
                                            low, CLK released
device checks for a request                 at most every 10 ms        [C]
device starts clocking after CLK low        within 15 ms               [C]
whole host-to-device packet                 within 2 ms                [C]
host changes DATA                           while CLK is low           [C]
device reads DATA                           while CLK is high          [C]
ack                                         device pulls DATA low,     [C]
                                            changing while CLK is high,
                                            and gives an 11th pulse
host holds DATA low past the 11th clock     device clocks on until     [C]
                                            released, then an error
==========================================  =========================  =====

The model counts in core clocks (``clock_hz``, 45.45 MHz by default, the
chip's signed-off clock) and converts every figure once, in
:meth:`Ps2HostModel.us`. What it checks is recorded in
:attr:`Ps2HostModel.violations` (one string per breach, with the cycle),
so a test asserts that list is empty rather than trusting the bytes alone.
The model takes its own actions on fixed, legal timings: the request to
send holds CLK low for ``RTS_CLK_US`` and pulls DATA ``RTS_DATA_US`` into
it; a data bit is set ``HOST_SET_US`` after the device's falling edge.
"""

from __future__ import annotations

from typing import Dict, List, Optional

from .bench import Drive, Lines, Model, PinSpec, pad_of

CLOCK_HZ = 45.45e6

CLK_HZ_MIN, CLK_HZ_MAX = 10_000, 16_700         # [C]
HALF_US_MIN, HALF_US_MAX = 30, 50               # [C] CLK high and CLK low
HOLD_US_MIN = 5                                 # [C] CLK rise -> DATA change
SETUP_US_MIN, SETUP_US_MAX = 5, 25              # [C] DATA change -> CLK fall
IDLE_US_MIN = 50                                # [C] CLK high before a frame
INHIBIT_US_MIN = 100                            # [C]
RTS_START_US_MAX = 15_000                       # [C] CLK low -> first pulse
PACKET_US_MAX = 2_000                           # [C] the whole packet

RTS_CLK_US = 120            # the model's request: CLK low this long (>= 100)
RTS_DATA_US = 100           # DATA pulled low this far into it
HOST_SET_US = 5             # DATA set this long after a device falling edge


def odd_parity(value: int) -> int:
    """The parity bit that makes the ones in the nine bits odd."""
    return 1 - (bin(value & 0xFF).count("1") & 1)


def frame_bits(value: int) -> List[int]:
    """The eleven bits of a frame: start 0, data LSB first, parity, stop 1."""
    value &= 0xFF
    return [0] + [(value >> i) & 1 for i in range(8)] + [odd_parity(value), 1]


class Ps2HostModel(Model):
    """A PS/2 host on CLK and DATA (``uio`` pads with pull-ups).

    It receives the device's frames (DATA sampled at each CLK falling
    edge), inhibits on request (:meth:`inhibit`), and sends bytes with the
    request-to-send sequence (:meth:`send`). Actions are queued and run in
    order; a send waits for a device frame in progress to finish.

    Records: :attr:`received` (bytes of good frames), :attr:`frames` (every
    complete device frame, with its bits and edge cycles), :attr:`aborted`
    (device frames cut short, with the bits seen), :attr:`sends` (one dict
    per host-to-device transfer: ``value``, ``falls``, ``ack``,
    ``start_us``, ``packet_us``), :attr:`violations`, and
    :attr:`measured` (the extremes of every window checked).
    """

    def __init__(self, clk: PinSpec, data: PinSpec, *,
                 clock_hz: float = CLOCK_HZ) -> None:
        self.clk_pad = pad_of(clk)
        self.data_pad = pad_of(data)
        self.clock_hz = float(clock_hz)
        self.pull_clk = self.pull_data = False
        self.clk = self.data = 1
        self.cycle = 0
        self.last_rise = self.last_fall = self.last_data = -10 ** 9
        self.mode = "idle"          # idle, inhibit, rts, h2d
        self.bits: List[int] = []   # the device frame in progress
        self.falls: List[int] = []
        self._jobs: List[Dict] = []
        self._timers: List = []     # (cycle, callable), sorted
        self._job: Optional[Dict] = None
        self.received: List[int] = []
        self.frames: List[Dict] = []
        self.aborted: List[Dict] = []
        self.sends: List[Dict] = []
        self.violations: List[str] = []
        #: ``{window name: (least, most)}`` in us, over every check made
        self.measured: Dict[str, tuple] = {}

    # ---------------------------------------------------------- figures
    def us(self, micro: float) -> int:
        """Microseconds to core clocks (rounded)."""
        return int(round(micro * self.clock_hz / 1e6))

    def to_us(self, clocks: int) -> float:
        return clocks * 1e6 / self.clock_hz

    def _window(self, what: str, clocks: int, lo: float, hi: float) -> None:
        t = self.to_us(clocks)
        old = self.measured.get(what, (t, t))
        self.measured[what] = (min(old[0], t), max(old[1], t))
        if not lo <= t <= hi:
            self.violations.append("cycle %d: %s %.2f us outside %s .. %s us"
                                   % (self.cycle, what, t, lo, hi))

    # ------------------------------------------------------------ actions
    def inhibit(self, at: int, micro: float = 150) -> None:
        """Hold CLK low from cycle ``at`` for ``micro`` us (>= 100: legal)."""
        assert micro >= INHIBIT_US_MIN
        self._jobs.append({"kind": "inhibit", "at": int(at), "us": micro})

    def send(self, value: int, *, at: int = 0, bad_parity: bool = False,
             hold_stop: int = 0, cut_after: Optional[int] = None) -> None:
        """Send one byte to the device.

        ``bad_parity`` flips the parity bit; ``hold_stop=n`` keeps DATA low
        for the stop bit and ``n`` pulses more before releasing it (a host
        that is late to let go); ``cut_after=k`` pulls CLK low for 120 us
        after the device's k-th falling edge, abandoning the transfer.
        """
        value &= 0xFF
        bits = [(value >> i) & 1 for i in range(8)]
        bits.append(odd_parity(value) ^ int(bad_parity))
        self._jobs.append({"kind": "send", "at": int(at), "value": value,
                           "bits": bits, "hold": int(hold_stop),
                           "cut": cut_after})

    @property
    def busy(self) -> bool:
        return bool(self._jobs or self._job or self._timers or self.bits)

    def _at(self, cycle: int, fn) -> None:
        self._timers.append((cycle, fn))
        self._timers.sort(key=lambda t: t[0])

    def _set_clk(self, pull: bool) -> None:
        if pull:                    # the next low half is the host's, not timed
            self.last_fall = -10 ** 9
        self.pull_clk = pull

    def _set_data(self, pull: bool) -> None:
        self.pull_data = pull

    # -------------------------------------------------------------- bench
    def drive(self, drive: Drive, cycle: int) -> None:
        if self.pull_clk:
            drive.pull_low(self.clk_pad)
        if self.pull_data:
            drive.pull_low(self.data_pad)

    def observe(self, lines: Lines) -> None:
        c = self.cycle = lines.cycle
        clk, data = lines.get(self.clk_pad), lines.get(self.data_pad)
        if data != self.data:
            self._data_edge(c, data)
            self.last_data = c
        if clk != self.clk:
            if clk:
                self._rise(c)
                self.last_rise = c
            else:
                self._fall(c, data)
                if not self.pull_clk:               # the device's edges only
                    self.last_fall = c
        self.clk, self.data = clk, data
        while self._timers and self._timers[0][0] <= c + 1:
            self._timers.pop(0)[1]()
        self._idle_checks(c)
        if self._job is None and self._jobs and c + 1 >= self._jobs[0]["at"]:
            if self._jobs[0]["kind"] == "inhibit" or not self.bits:
                self._start(self._jobs.pop(0), c + 1)

    # ------------------------------------------------- device-to-host side
    def _data_edge(self, c: int, data: int) -> None:
        if self.mode != "idle" or self.pull_clk:
            if self.mode == "inhibit" and not data and not self.bits:
                self.violations.append("cycle %d: DATA pulled low while the "
                                       "host inhibits" % c)
            return
        if not self.clk:
            self.violations.append("cycle %d: DATA changed while CLK is low" % c)
        elif self.bits or not data:
            if self.bits:
                self._window("CLK rise to DATA change", c - self.last_rise,
                             HOLD_US_MIN, 1e9)
            else:                                   # the start bit
                self._window("CLK high before the frame", c - self.last_rise,
                             IDLE_US_MIN, 1e9)

    def _fall(self, c: int, data: int) -> None:
        if self.pull_clk:
            return
        if self.mode == "h2d":
            self._h2d_fall(c, data)
            return
        if self.mode != "idle":
            return
        if self.last_data > self.last_rise:         # DATA moved this half
            self._window("DATA change to CLK fall", c - self.last_data,
                         SETUP_US_MIN, SETUP_US_MAX)
        if self.bits:
            self._window("CLK high", c - self.last_rise,
                         HALF_US_MIN, HALF_US_MAX)
            self._window("CLK period", c - self.falls[-1],
                         1e6 / CLK_HZ_MAX, 1e6 / CLK_HZ_MIN)
        self.bits.append(data)
        self.falls.append(c)
        if len(self.bits) == 11:
            bits = self.bits
            value = sum(b << i for i, b in enumerate(bits[1:9]))
            ok = (bits[0] == 0 and bits[10] == 1
                  and sum(bits[1:10]) % 2 == 1)
            self.frames.append({"byte": value, "bits": bits, "ok": ok,
                                "falls": self.falls})
            if ok:
                self.received.append(value)
            self.bits, self.falls = [], []

    def _rise(self, c: int) -> None:
        if self.mode in ("idle", "h2d") and not self.pull_clk \
                and self.last_fall > self.last_rise:
            self._window("CLK low", c - self.last_fall,
                         HALF_US_MIN, HALF_US_MAX)

    def _idle_checks(self, c: int) -> None:
        # a device frame with no edge for longer than a slow period is dead
        if self.bits and c - self.falls[-1] > self.us(1e6 / CLK_HZ_MIN * 2):
            self._abort_frame(c, "stalled")
        # a transfer to the device ends when both lines have been released
        # for 50 us after the stop bit: longer than a CLK high half, so the
        # ack pulse (if any) is over, and no longer than a device must wait
        # before its next frame
        job = self._job
        if self.mode == "h2d" and job["rec"]["falls"] >= 10 + job["hold"] \
                and self.clk and self.data:
            last = max(self.last_rise, self.last_data)
            if c - last > self.us(IDLE_US_MIN):
                job["last"] = last
                self._h2d_done(c)

    def _abort_frame(self, c: int, why: str) -> None:
        self.aborted.append({"cycle": c, "bits": self.bits, "why": why})
        self.bits, self.falls = [], []

    # ------------------------------------------------------------- the host
    def _start(self, job: Dict, t0: int) -> None:
        self._job = job
        job["t0"] = t0
        if self.bits:                               # cut a device frame
            self._abort_frame(t0, "inhibited")
        self._set_clk(True)
        if job["kind"] == "inhibit":
            self.mode = "inhibit"
            self._at(t0 + self.us(job["us"]), self._end_inhibit)
            return
        self.mode = "rts"
        rec = {"value": job["value"], "falls": 0, "ack": False,
               "start_us": None, "packet_us": None, "cut": False}
        job["rec"] = rec
        self.sends.append(rec)
        self._at(t0 + self.us(RTS_DATA_US), lambda: self._set_data(True))
        self._at(t0 + self.us(RTS_CLK_US), self._release_rts)

    def _end_inhibit(self) -> None:
        self._set_clk(False)
        self.mode = "idle"
        self._job = None

    def _release_rts(self) -> None:
        self._set_clk(False)
        self.mode = "h2d"
        job = self._job
        job["released"] = self.cycle + 1
        # the device must clock within 15 ms of CLK going low [C]
        self._at(job["t0"] + self.us(RTS_START_US_MAX), self._check_started)

    def _check_started(self) -> None:
        job = self._job
        if job is not None and job.get("rec", {}).get("falls") == 0 \
                and self.mode == "h2d":
            self.violations.append("cycle %d: no device clock %d us after "
                                   "the request" % (self.cycle, RTS_START_US_MAX))
            self._finish()

    def _h2d_fall(self, c: int, data: int) -> None:
        job = self._job
        rec = job["rec"]
        rec["falls"] += 1
        k = rec["falls"]
        if k == 1:
            rec["start_us"] = self.to_us(c - job["t0"])
            job["first"] = c
        else:
            self._window("CLK high", c - self.last_rise,
                         HALF_US_MIN, HALF_US_MAX)
            self._window("CLK period", c - self.last_fall,
                         1e6 / CLK_HZ_MAX, 1e6 / CLK_HZ_MIN)
        if job["cut"] is not None and k == job["cut"]:
            rec["cut"] = True
            self._set_clk(True)
            self._at(c + self.us(HOST_SET_US), lambda: self._set_data(False))
            self._at(c + self.us(RTS_CLK_US), self._finish)
            self.mode = "cut"
            return
        stop_at = 10 + job["hold"]                  # the fall that frees DATA
        if k <= 9:
            level = job["bits"][k - 1]
        elif k <= stop_at:
            level = 1 if k == stop_at else 0
        else:
            # past the stop bit: an ack is DATA low at this fall, and it
            # must have fallen while CLK was high (after the last rise)
            if not data:
                rec["ack"] = True
                if not self.last_rise < self.last_data < c:
                    self.violations.append("cycle %d: the ack did not change "
                                           "while CLK was high" % c)
            return
        self._at(c + self.us(HOST_SET_US),
                 lambda lv=level: self._set_data(not lv))

    def _finish(self) -> None:
        self._timers = []                           # all were the job's
        self._set_clk(False)
        self._set_data(False)
        self.mode = "idle"
        self._job = None

    def _h2d_done(self, c: int) -> None:
        job = self._job
        rec = job["rec"]
        if "first" in job:
            rec["packet_us"] = self.to_us(job["last"] - job["first"])
            if rec["packet_us"] > PACKET_US_MAX:
                self.violations.append("cycle %d: packet took %.0f us"
                                       % (c, rec["packet_us"]))
        self._finish()
