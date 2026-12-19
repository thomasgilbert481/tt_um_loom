"""L3-M0110 on the model and the RTL: firmware/m0110_kbd.loom (the
keyboard) and firmware/m0110_host.loom (the Mac side) of the Macintosh
128K/512K/Plus keyboard link.

``tools.protomodels.m0110`` is the reference: a Mac model (the far end for
the keyboard program) and a keyboard model (the far end for the Mac
program), written from the sources its docstring cites (Apple's 128K/512K
Technical Information p. 20 as quoted by the TMK wiki, TMK's m0110.h and
m0110.c, the CLK emulator). Each model checks every edge the program makes
and records a breach in ``violations``; a test asserts that list is empty
as well as the bytes, and checks the measured figures against the
sources' nominal values here. Expected values come from those sources,
from the programs' headers (pins, tick, host words) and from SEMANTICS
(slots of 4 clocks), never from what the model or the RTL did.

Clock. Every scenario runs at the signed-off clock, 45.45 MHz (22 ns), at
the link's real rate: both programs tick at 10.0 us (TICK_INT 454,
TICK_FRAC 128). A command and its reply take about 6 ms, 270 k clocks.
The Inquiry's 0.25 s wait (11.4 M clocks) runs on the model only.

Pins. m0110_kbd (thread 1): CLOCK = BIDIR0, DATA = BIDIR1. m0110_host
(thread 0): CLOCK = BIDIR2, DATA = BIDIR3. Open drain, the bench's
pull-ups on all four (``pullups=0b1111``). On two threads :class:`Board`
wires BIDIR0 to BIDIR2 and BIDIR1 to BIDIR3.
"""

from tools.loomasm import assemble_file, assemble_text
from tools.loomisa import REPO, load
from tools.protomodels.bench import Model, pad_of
from tools.protomodels.m0110 import (ACK, INQUIRY, INSTANT, M0110_MODEL,
                                     MODEL_CMD, NULL, TEST, M0110KeyboardModel,
                                     MacModel, key)
from tools.tests.fw_backend import model_only

ISA = load()
IMEM = 512
FW = REPO / "firmware"
KBD = assemble_file(FW / "m0110_kbd.loom", isa=ISA, imem_words=IMEM,
                    strict=True)
HOST = assemble_file(FW / "m0110_host.loom", isa=ISA, imem_words=IMEM,
                     strict=True)

CLOCK_HZ = 45.45e6
TICK = 454.5                    # clocks per tick, both programs (headers)
EXCHANGE = int(7e-3 * CLOCK_HZ)     # request, command, reply, with margin
KB, HT = 1, 0                   # the keyboard's and the Mac's threads
KEY_DOWN, KEY_UP = key(0x05), key(0x05, up=True)    # 0x0B, 0x8B
NO_KBD, STOPPED = 0x100, 0x200  # m0110_host's OUTQ error bits (header)
AFTER = int(250e-6 * CLOCK_HZ)  # the host's word comes 200 us after the last rise


def us(clocks):
    return clocks * 1e6 / CLOCK_HZ


class Board(Model):
    """The board wires of a keyboard and a Mac on one chip: CLOCK (BIDIR0
    to BIDIR2) and DATA (BIDIR1 to BIDIR3), each with its pull-up. A pad
    the chip pulls low pulls its partner one clock later (the chip's own
    pulls only, so the wire never latches itself low)."""

    PAIRS = ((0, 2), (1, 3))

    def __init__(self):
        self.low = 0

    def drive(self, drive, cycle):
        for a, b in self.PAIRS:
            if self.low >> a & 1:
                drive.pull_low(pad_of("BIDIR%d" % b))
            if self.low >> b & 1:
                drive.pull_low(pad_of("BIDIR%d" % a))

    def observe(self, lines):
        self.low = lines.uio_oe & ~lines.uio_out & 0xF


class Probe(Model):
    """A passive probe on the Mac's pins (BIDIR2, BIDIR3): every CLOCK
    edge and every DATA edge, as (cycle, level) lists."""

    def __init__(self):
        self.clk, self.dat = pad_of("BIDIR2"), pad_of("BIDIR3")
        self.c = self.d = 1
        self.clk_edges, self.dat_edges = [], []

    def observe(self, lines):
        c, d = lines.get(self.clk), lines.get(self.dat)
        if c != self.c:
            self.clk_edges.append((lines.cycle, c))
        if d != self.d:
            self.dat_edges.append((lines.cycle, d))
        self.c, self.d = c, d


def until(bench, predicate, limit):
    assert bench.run_until(predicate, limit, every=64)


def new_bench(backend):
    if backend.name == "model":
        return backend.bench(pullups=0b1111, imem_words=IMEM)
    return backend.bench(pullups=0b1111)


def start(backend, bench, image, threads):
    loom = backend.loom(bench, isa=ISA)
    loom.load(image)
    loom.run(list(threads), exclusive=True)
    return loom


def near(value, nominal, slack=1.0):
    return nominal - slack <= value <= nominal + slack


# ============================================================ keyboard
def keyboard(backend, **mac):
    """m0110_kbd on thread 1, a Mac model on BIDIR0/1."""
    bench = new_bench(backend)
    m = bench.add(MacModel("BIDIR0", "BIDIR1", **mac))
    loom = start(backend, bench, KBD, [KB])
    bench.step(int(4 * TICK))
    return bench, m, loom


def check_keyboard(mac, slack=1.0):
    """Every half-cycle the keyboard made against [TI]'s nominal figure
    (to within 1 us: the slot grid and the synchroniser): command 180 us
    low and 220 us high, reply 160 low and 170 high, the reply bit on DATA
    40 us before the fall and held 130 us past the rise."""
    assert mac.violations == []
    for what, nominal in (("command CLOCK low", 180.0),
                          ("command CLOCK high", 220.0),
                          ("reply CLOCK low", 160.0),
                          ("reply CLOCK high", 170.0)):
        lo, hi = mac.measured[what]
        assert near(lo, nominal, slack) and near(hi, nominal, slack), (what, lo, hi)
    assert near(mac.measured["reply DATA set-up to CLOCK fall"][0], 40.0, slack)
    if "reply CLOCK rise to DATA change" in mac.measured:
        lo, hi = mac.measured["reply CLOCK rise to DATA change"]
        assert near(lo, 130.0, slack) and near(hi, 130.0, slack)


def test_m0110_kbd_inquiry_with_a_key_waiting(backend):
    """A key transition waits in INQ[1]; the Mac model sends Inquiry
    (0x10) and gets it back at once. OUTQ[1] reports the command. The first
    fall comes within a tick of the request (header), the reply's first
    fall 40 us after its first bit, within two ticks of DATA high."""
    bench, mac, loom = keyboard(backend)
    loom.push(KB, [KEY_DOWN])
    mac.send(INQUIRY)
    until(bench, lambda: not mac.busy, EXCHANGE)
    assert mac.answers == [KEY_DOWN]
    assert loom.pop_available(KB) == [INQUIRY]
    check_keyboard(mac)
    assert us(mac.latency[0]) <= 11.0
    assert 40.0 <= us(mac.reply_delay[0]) <= 61.0
    assert loom.badop() == 0


@model_only("five exchanges: 1.4 M clocks; the RTL runs an Inquiry")
def test_m0110_kbd_instant_model_test_and_unknown(backend):
    """Instant with nothing waiting: Null 0x7B at once. Instant with a key:
    the key. Model: 0x03. Test: ACK 0x7D. 0x20, none of the four: no reply
    (the Mac model gives up after 5 ms) and a report with bit 8 set."""
    bench, mac, loom = keyboard(backend, reply_timeout_us=5000.0)
    got = []
    for cmd, pre in ((INSTANT, None), (INSTANT, KEY_UP), (MODEL_CMD, None),
                     (TEST, None), (0x20, None)):
        if pre is not None:
            loom.push(KB, [pre])
        mac.send(cmd)
        until(bench, lambda: not mac.busy, 2 * EXCHANGE)    # 0x20: 5 ms more
        got += loom.pop_available(KB)
    assert mac.answers == [NULL, KEY_UP, M0110_MODEL, ACK, None]
    assert got == [INSTANT, INSTANT, MODEL_CMD, TEST, 0x120]
    check_keyboard(mac)
    assert all(us(d) <= 61.0 for d in mac.reply_delay)


# The quarter-second waits on a slower board: 4.545 MHz, where the same
# 10 us tick is 45.45 clocks (TICK_INT 45, TICK_FRAC 115), so 0.25 s is
# 1.1 M clocks instead of 11.4 M. Only the two tick lines of the source
# change; the models run at that clock, so every figure is in real time.
SLOW_HZ = 4.545e6


def slow(prog):
    text = (FW / (prog + ".loom")).read_text()
    for old, new in (("Q = 454 ", "Q = 45  "), ("TICK_FRAC, 128", "TICK_FRAC, 115")):
        assert text.count(old) == 1
        text = text.replace(old, new)
    return assemble_text(text, prog + "_slow.loom", isa=ISA, imem_words=IMEM,
                         strict=True)


@model_only("the Inquiry's 0.25 s wait: 1.1 M clocks on the 4.545 MHz board")
def test_m0110_kbd_inquiry_waits_a_quarter_second(backend):
    """On the 4.545 MHz board. Inquiry with no key: Null after 0.25 s
    ([CLK]; the header: from the command's end, plus a poll tick and the
    40 us set-up). A second Inquiry gets a key pushed 50 ms into the wait
    as soon as it comes."""
    bench = new_bench(backend)
    mac = bench.add(MacModel("BIDIR0", "BIDIR1", clock_hz=SLOW_HZ))
    loom = start(backend, bench, slow("m0110_kbd"), [KB])
    bench.step(200)
    mac.send(INQUIRY)
    until(bench, lambda: not mac.busy, int(0.26 * SLOW_HZ))
    assert mac.answers == [NULL]
    assert 250_020.0 <= mac.to_us(mac.reply_delay[0]) <= 250_080.0
    mac.send(INQUIRY)
    until(bench, lambda: mac.phase == "wait", int(0.01 * SLOW_HZ))
    bench.step(int(0.05 * SLOW_HZ))
    loom.push(KB, [KEY_DOWN])
    pushed = bench.cycle                    # the push's SPI transfer is over
    until(bench, lambda: not mac.busy, int(0.01 * SLOW_HZ))
    assert mac.answers == [NULL, KEY_DOWN]
    assert mac.to_us(mac.reply_delay[1]) >= 50_000.0
    assert 0 < mac.to_us(mac.reply_falls[1] - pushed) <= 61.0 + 4.0
    check_keyboard(mac, slack=4.0)          # a 4-clock slot is 0.88 us here


# ================================================================ Mac
def mac_side(backend, **kbd):
    """m0110_host on thread 0, a keyboard model on BIDIR2/3."""
    bench = new_bench(backend)
    kb = bench.add(M0110KeyboardModel("BIDIR2", "BIDIR3", **kbd))
    loom = start(backend, bench, HOST, [HT])
    bench.step(int(4 * TICK))
    return bench, kb, loom


def check_mac(kb):
    """The Mac program's DATA against [TI]: each command bit changes
    within a microsecond of the fall (the keyboard model allows 10 us and
    reads 80 us after the rise), and DATA goes high for the reply 90 to
    100 us after the eighth rise (the header), after the keyboard's read."""
    assert kb.violations == []
    lo, hi = kb.measured["command CLOCK fall to DATA change"]
    assert 0.0 <= lo <= hi <= 1.0, (lo, hi)
    assert all(90.0 <= us(h) <= 101.0 for h in kb.ready_hold), kb.ready_hold


def test_m0110_host_inquiry(backend):
    """A key transition is waiting in the keyboard model; the host pushes
    Inquiry (0x10): the keyboard model clocks it in 840 us after the
    request ([TMKC]'s diagram) and replies with the key: one OUTQ[0]
    word, the key with no error bit."""
    bench, kb, loom = mac_side(backend)
    kb.press(KEY_DOWN)
    loom.push(HT, [INQUIRY])
    until(bench, lambda: len(kb.replies) == 1 and not kb.busy, EXCHANGE)
    bench.step(AFTER)
    assert loom.pop_available(HT) == [KEY_DOWN]
    assert kb.commands == [INQUIRY]
    check_mac(kb)
    assert loom.badop() == 0


@model_only("three exchanges: 0.8 M clocks; the RTL runs an Inquiry")
def test_m0110_host_model_test_instant(backend):
    """Model, Test and Instant (nothing waiting): 0x03, ACK 0x7D, Null
    0x7B, in that order in OUTQ[0]."""
    bench, kb, loom = mac_side(backend)
    loom.push(HT, [MODEL_CMD, TEST, INSTANT])
    until(bench, lambda: len(kb.replies) == 3 and not kb.busy, 3 * EXCHANGE)
    bench.step(AFTER)
    assert loom.pop_available(HT) == [M0110_MODEL, ACK, NULL]
    assert kb.commands == [MODEL_CMD, TEST, INSTANT]
    check_mac(kb)


@model_only("the RTL meets 'no keyboard' in the two-thread scenario")
def test_m0110_host_no_keyboard(backend):
    """Nothing on the lines: after 2.55 ms with no falling edge the host
    reports bit 8 and lets DATA go (the bench's pull-up reads high)."""
    bench = new_bench(backend)
    loom = start(backend, bench, HOST, [HT])
    bench.step(int(4 * TICK))
    loom.push(HT, [INQUIRY])
    bench.step(int(3e-3 * CLOCK_HZ))
    assert loom.pop_available(HT) == [NO_KBD]
    assert bench.lines.get(pad_of("BIDIR3")) == 1


@model_only("a keyboard pulled out mid-reply: 0.5 M clocks")
def test_m0110_host_keyboard_stops_mid_reply(backend):
    """The keyboard model clocks three bits of the Model reply and goes
    quiet: after 500 us with no edge the host reports bit 9. The next
    command (Test) works."""
    bench, kb, loom = mac_side(backend, stop_after=3)
    loom.push(HT, [MODEL_CMD])
    until(bench, lambda: kb.stops == 1, EXCHANGE)
    bench.step(int(1e-3 * CLOCK_HZ))
    assert loom.pop_available(HT) == [STOPPED]
    loom.push(HT, [TEST])
    until(bench, lambda: len(kb.replies) == 1 and not kb.busy, EXCHANGE)
    bench.step(AFTER)
    assert loom.pop_available(HT) == [ACK]
    check_mac(kb)


@model_only("the Inquiry's 0.25 s: 1.1 M clocks on the 4.545 MHz board")
def test_m0110_host_waits_out_an_inquiry(backend):
    """On the 4.545 MHz board (see :func:`slow`). Inquiry with no key:
    the keyboard model answers Null after its 0.25 s, inside the host's
    0.3 s; OUTQ[0] holds 0x7B with no error bit."""
    bench = new_bench(backend)
    kb = bench.add(M0110KeyboardModel("BIDIR2", "BIDIR3", clock_hz=SLOW_HZ))
    loom = start(backend, bench, slow("m0110_host"), [HT])
    bench.step(200)
    loom.push(HT, [INQUIRY])
    until(bench, lambda: len(kb.replies) == 1 and not kb.busy,
          int(0.27 * SLOW_HZ))
    bench.step(int(250e-6 * SLOW_HZ))
    assert loom.pop_available(HT) == [NULL]
    assert kb.violations == []


# =========================================================== two threads
def test_m0110_host_and_kbd_on_two_threads(backend):
    """m0110_host (thread 0) and m0110_kbd (thread 1) in one image, the
    board's wires between them. The Mac program runs alone first and
    sends Inquiry to nobody: no keyboard (bit 8). Then the keyboard
    program starts (after the host's OD_MASK write), a key waits in its
    INQ[1], and Inquiry comes back with it; the keyboard reports the
    command. A probe on the Mac's pins checks every CLOCK half-cycle and
    the reply's DATA set-up against [TI]."""
    image = dict(HOST.words)
    assert not set(image) & set(KBD.words)
    image.update(KBD.words)
    bench = new_bench(backend)
    bench.add(Board())
    probe = bench.add(Probe())
    loom = start(backend, bench, image, [HT])
    bench.step(int(4 * TICK))
    loom.push(HT, [INQUIRY])
    bench.step(int(3e-3 * CLOCK_HZ))
    assert loom.pop_available(HT) == [NO_KBD]
    loom.run([KB])
    bench.step(int(4 * TICK))
    loom.push(KB, [KEY_DOWN])
    probe.clk_edges, probe.dat_edges = [], []
    loom.push(HT, [INQUIRY])
    until(bench, lambda: len(probe.clk_edges) == 32, EXCHANGE)
    bench.step(int(300e-6 * CLOCK_HZ))
    assert loom.pop_available(HT) == [KEY_DOWN]
    assert loom.pop_available(KB) == [INQUIRY]
    e = [c for c, _ in probe.clk_edges]
    assert [v for _, v in probe.clk_edges] == [0, 1] * 16
    for half, (low, high) in ((e[:16], (180.0, 220.0)),
                              (e[16:], (160.0, 170.0))):
        lows = [us(half[i + 1] - half[i]) for i in range(0, 16, 2)]
        highs = [us(half[i + 1] - half[i]) for i in range(1, 15, 2)]
        assert all(near(t, low) for t in lows), lows
        assert all(near(t, high) for t in highs), highs
    # DATA after the command: the Mac's release (Inquiry ends in a 0) 90
    # to 100 us after the eighth rise (m0110_host's header), then the
    # reply's edges, each 40 us before a fall (set-up) or 130 us after a
    # rise (the release after the last bit)
    d = [c for c, _ in probe.dat_edges if c > e[15]]
    assert 90.0 <= us(d[0] - e[15]) <= 101.0 and d[0] < e[16]
    for c in d[1:]:
        before = [f for f in e[16::2] if f > c]
        after = [r for r in e[17::2] if r < c]
        assert ((before and near(us(before[0] - c), 40.0))
                or (after and near(us(c - after[-1]), 130.0))), c
    assert loom.badop() == 0


def test_m0110_programs_assemble_strict_and_fit_together():
    """Both clean under --strict (every deadline pair proved), each in its
    thread's quarter of the 512-word build: 71 and 89 words."""
    assert all(0x000 <= a < 0x080 for a in HOST.words)
    assert all(0x080 <= a < 0x100 for a in KBD.words)
    assert len(HOST.words) == 71 and len(KBD.words) == 89
