"""L3-XTKBD on the model and the RTL: firmware/xt_kbd.loom (the keyboard)
and firmware/xt_host.loom (the computer) of the IBM PC/XT keyboard link.

``tools.protomodels.xt_kbd`` is the reference: the framing, a computer
model (the far end for the keyboard program) and a keyboard model (the
far end for the computer program), written from the IBM PC XT Technical
Reference (as quoted on the TMK wiki) and TMK's XT code, as its docstring
cites line by line. Each model checks every edge the program makes and
records a breach in ``violations``; a test asserts that list is empty as
well as the bytes. Expected values come from those sources through the
model, from the programs' headers (pins, tick, host words, the reset
threshold) and from SEMANTICS (ticks), never from what the model or the
RTL did.

Clock. Every scenario runs at the chip's signed-off clock, 45.45 MHz
(22 ns). Both programs tick at Q = 909 clocks, 20.0 us: a bit is five
ticks (100 us), a ten-bit frame 1.0 ms, 45.5 k clocks. A reset holds
CLK for 20 ms (909 k clocks): those scenarios run on the model only.

Pins. xt_kbd (thread 1): CLK = BIDIR0, DATA = BIDIR1. xt_host (thread
0): CLK = BIDIR2, DATA = BIDIR3. Open drain on all four, the bench's
pull-ups on all four (``pullups=0b1111``). On two threads the
:class:`Board` wires BIDIR0 to BIDIR2 and BIDIR1 to BIDIR3.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels.bench import Model, pad_of
from tools.protomodels.xt_kbd import (RESET_ANSWER, XtHostModel,
                                      XtKeyboardModel, brk, frame_bits)
from tools.tests.fw_backend import model_only

ISA = load()
IMEM = 512
FW = REPO / "firmware"
KBD = assemble_file(FW / "xt_kbd.loom", isa=ISA, imem_words=IMEM,
                    strict=True)
HOST = assemble_file(FW / "xt_host.loom", isa=ISA, imem_words=IMEM,
                     strict=True)

CLOCK_HZ = 45.45e6
Q = 909                         # clocks per tick, both programs (headers)
FRAME = 10 * 5 * Q              # ten bits of five ticks: 1.0 ms
MS = 45_450                     # clocks in a millisecond
KB, HT = 1, 0                   # the keyboard's and the computer's threads
A_MAKE = 0x1E                   # "A" in scan code set 1
A_BREAK = brk(A_MAKE)           # 0x9E


def us(clocks):
    return clocks * 1e6 / CLOCK_HZ


class Board(Model):
    """The board wires of a keyboard and a computer on one chip: CLK
    (BIDIR0 to BIDIR2) and DATA (BIDIR1 to BIDIR3), each with its pull-up.
    A pad the chip pulls low pulls its partner one clock later (the
    chip's own pulls only, from ``uio_oe`` and ``uio_out``)."""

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


def check_windows(host):
    """The keyboard program's edges against the sources, as the computer
    model measured them: CLK low 40 us (the manual: 25 to 50), high 60
    (about 60, unchecked), a bit 100 us, DATA set 20 us before the fall
    and held 40 us after the rise (the manual: at least 2.5 each)."""
    assert host.violations == []
    m = host.measured
    for what, lo, hi in (("CLK low", 39.5, 40.5), ("CLK high", 59.5, 60.5),
                         ("CLK fall to fall", 99.5, 100.5),
                         ("DATA set-up before fall", 19.5, 20.5)):
        assert lo <= m[what][0] <= m[what][1] <= hi, (what, m[what])
    assert 25.0 <= m["CLK low"][0] and m["CLK low"][1] <= 50.0
    if "DATA hold after rise" in m:
        assert m["DATA hold after rise"][0] >= 39.5


# ============================================================ keyboard
def keyboard(backend, **host):
    """xt_kbd on thread 1, a computer model on BIDIR0/1."""
    bench = new_bench(backend)
    comp = bench.add(XtHostModel("BIDIR0", "BIDIR1", **host))
    loom = start(backend, bench, KBD, [KB])
    bench.step(4 * Q)
    return bench, comp, loom


def test_xt_kbd_make_and_break(backend):
    """"A" pressed and released: 0x1E then 0x9E, each as start(0),
    start(1) and eight bits LSB first, every edge in the windows."""
    bench, comp, loom = keyboard(backend)
    loom.push(KB, [A_MAKE, A_BREAK])
    until(bench, lambda: len(comp.bytes) == 2, 3 * FRAME)
    bench.step(4 * Q)
    assert comp.bytes == [A_MAKE, A_BREAK]
    assert [f["form"] for f in comp.frames] == ["ibm", "ibm"]
    assert [f["bits"] for f in comp.frames] == [
        frame_bits(A_MAKE), frame_bits(A_BREAK)]
    check_windows(comp)
    assert loom.badop() == 0


@model_only("eight frames: 400 k clocks; the RTL sends 0x1E and 0x9E")
def test_xt_kbd_every_bit_position(backend):
    codes = [1 << i for i in range(8)]
    bench, comp, loom = keyboard(backend)
    loom.push(KB, codes[:4])
    until(bench, lambda: len(comp.bytes) == 4, 6 * FRAME)
    loom.push(KB, codes[4:])
    until(bench, lambda: len(comp.bytes) == 8, 6 * FRAME)
    assert comp.bytes == codes
    check_windows(comp)


@model_only("a 2 ms busy hold: 4 frames' time; the RTL busy case is the "
            "computer program's")
def test_xt_kbd_waits_while_busy(backend):
    """The computer holds DATA low for 2 ms after the first frame: the
    second frame's first fall comes after the release, and nothing is
    lost."""
    bench, comp, loom = keyboard(backend, busy_us=2000.0, busy_frames={0})
    loom.push(KB, [A_MAKE, A_BREAK])
    until(bench, lambda: len(comp.bytes) == 2, 6 * FRAME)
    assert comp.bytes == [A_MAKE, A_BREAK]
    (b0, b1), = comp.busy
    assert 1999.0 <= us(b1 - b0) <= 2001.0
    assert comp.frames[1]["falls"][0] > b1
    check_windows(comp)


@model_only("a 20 ms reset hold: 909 k clocks")
def test_xt_kbd_reset_answers_aa(backend):
    """A 1 ms CLK pull is ignored (under the header's 10 ms threshold);
    the BIOS's 20 ms pull is a reset, answered with 0xAA about 1 ms
    (the header's 50 ticks) after the release."""
    bench, comp, loom = keyboard(backend)
    comp.reset(hold_ms=1.0)
    bench.step(5 * MS)
    assert comp.bytes == []
    comp.reset()
    until(bench, lambda: len(comp.bytes) == 1, 25 * MS)
    assert comp.bytes == [RESET_ANSWER]
    (_, end), (r0, r1) = comp.resets
    assert 19.99 <= us(r1 - r0) / 1000 <= 20.01
    lag = us(comp.frames[0]["falls"][0] - r1)
    assert 999.0 <= lag <= 1041.0   # 50 ticks, a tick to align, a tick to the fall
    check_windows(comp)


# ============================================================ computer
def computer(backend, **kbd):
    """xt_host on thread 0, a keyboard model on BIDIR2/3."""
    bench = new_bench(backend)
    kb = bench.add(XtKeyboardModel("BIDIR2", "BIDIR3", **kbd))
    loom = start(backend, bench, HOST, [HT])
    bench.step(4 * Q)
    return bench, kb, loom


def test_xt_host_make_and_break(backend):
    """An IBM keyboard model (two start bits, start(0) let go 5 us after
    the first fall) sends 0x1E and 0x9E: two OUTQ[0] words; the computer
    never pulls a line while OUTQ has room."""
    bench, kb, loom = computer(backend)
    kb.send(A_MAKE, A_BREAK)
    until(bench, lambda: not kb.busy, 3 * FRAME)
    bench.step(4 * Q)
    assert loom.pop_available(HT) == [A_MAKE, A_BREAK]
    assert kb.violations == [] and kb.busy_pulls == [] and kb.holds == []
    assert loom.badop() == 0


@pytest.mark.parametrize("form, scale", [("ibm", 0.9), ("ibm", 1.1),
                                         ("clone", 1.0), ("clone", 0.9)])
@model_only("timing and start-bit variants; the RTL runs the IBM form at "
            "nominal timing")
def test_xt_host_start_forms_and_timing(backend, form, scale):
    """A clone (one start bit) and keyboards at -10 % and +10 % timing
    (a chosen figure: the manual's CLK low band, 25 to 50 us, is wider)."""
    codes = [0x01, 0x80, 0x55, 0xAA]
    bench, kb, loom = computer(backend, form=form, scale=scale)
    kb.send(*codes)
    until(bench, lambda: not kb.busy, 6 * FRAME)
    bench.step(4 * Q)
    assert loom.pop_available(HT) == codes
    assert kb.violations == []


@model_only("six frames and a drain: 350 k clocks")
def test_xt_host_holds_data_while_outq_is_full(backend):
    """Six codes, nobody reading: four fill OUTQ[0], the fifth is read
    and then DATA is held low, so the keyboard keeps the sixth. Draining
    OUTQ lets DATA go; the sixth follows. Nothing lost, order kept."""
    codes = [0x10, 0x11, 0x12, 0x13, 0x14, 0x15]
    bench, kb, loom = computer(backend)
    kb.send(*codes)
    until(bench, lambda: len(kb.sent) == 5 and kb.state == "idle", 8 * FRAME)
    bench.step(3 * MS)
    assert len(kb.sent) == 5 and kb.wait_from is not None
    assert kb.busy_pulls == [] and kb.dat_from is not None
    got = loom.pop_available(HT)
    until(bench, lambda: not kb.busy, 3 * FRAME)
    bench.step(4 * Q)
    got += loom.pop_available(HT)
    assert got == codes
    assert len(kb.busy_pulls) == 1 and kb.waits[5] > 3 * MS - FRAME
    assert kb.violations == []


@model_only("a 20 ms reset hold: 909 k clocks")
def test_xt_host_reset_command(backend):
    """A word in INQ[0]: CLK held low 20 ms (the BIOS's figure); the
    keyboard model resets and answers 0xAA, which comes out of OUTQ."""
    bench, kb, loom = computer(backend)
    loom.push(HT, [1])
    until(bench, lambda: kb.holds != [], 25 * MS)
    assert 19.98 <= us(kb.holds[0]) / 1000 <= 20.02  # 1000 ticks, the first short
    until(bench, lambda: kb.sent and not kb.busy, 3 * FRAME)
    bench.step(4 * Q)
    assert loom.pop_available(HT) == [RESET_ANSWER]
    assert kb.violations == []


# =========================================================== two threads
def two_threads(backend):
    image = dict(HOST.words)
    assert not set(image) & set(KBD.words)
    image.update(KBD.words)
    bench = new_bench(backend)
    bench.add(Board())
    probe = bench.add(XtHostModel("BIDIR0", "BIDIR1"))
    loom = start(backend, bench, image, [HT])
    bench.step(4 * Q)               # one thread at a time: both set
    loom.run([KB])                  # OD_MASK by a read-modify-write
    bench.step(4 * Q)
    return bench, probe, loom


def test_xt_kbd_to_host_on_two_threads(backend):
    """xt_host (thread 0) and xt_kbd (thread 1) in one image, the board's
    wires between them; a listening computer model on the keyboard's pins
    checks every edge. "A" down and up go across."""
    bench, probe, loom = two_threads(backend)
    loom.push(KB, [A_MAKE, A_BREAK])
    until(bench, lambda: len(probe.bytes) == 2, 3 * FRAME)
    bench.step(4 * Q)
    assert loom.pop_available(HT) == [A_MAKE, A_BREAK]
    assert probe.bytes == [A_MAKE, A_BREAK]
    check_windows(probe)
    assert loom.badop() == 0


@model_only("a 20 ms reset hold: 909 k clocks")
def test_xt_reset_on_two_threads(backend):
    """The computer program resets the keyboard program: 0xAA arrives."""
    bench, probe, loom = two_threads(backend)
    loom.push(HT, [1])
    until(bench, lambda: len(probe.bytes) == 1, 25 * MS)
    bench.step(4 * Q)
    assert loom.pop_available(HT) == [RESET_ANSWER]
    assert probe.bytes == [RESET_ANSWER]
    assert len(probe.holds_seen) == 1
    assert 19.98 <= us(probe.holds_seen[0]) / 1000 <= 20.02
    check_windows(probe)


def test_xt_programs_assemble_strict_and_fit_together():
    """Both clean under --strict, each in its thread's quarter."""
    assert all(0x000 <= a < 0x080 for a in HOST.words)
    assert all(0x080 <= a < 0x100 for a in KBD.words)
    assert frame_bits(0x1E) == [0, 1, 0, 1, 1, 1, 1, 0, 0, 0]
