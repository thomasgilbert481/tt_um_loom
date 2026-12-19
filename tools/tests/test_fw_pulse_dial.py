"""L3-PULSE-DIAL on the model and the RTL: firmware/pulse_dial_tx.loom and pulse_dial_rx.loom.

The sender (thread 0, BRK = OUT0, 1 opens the loop) dials the host's
digits; the receiver (thread 0 alone, or thread 1 beside the sender, LOOP
= IN0 from the loop-current detector) counts the breaks and reports each
digit. ``tools.protomodels.pulse_dial.LoopLine`` is the subscriber loop:
the chip's BRK pin and a model ``Dial``'s contacts in series, and the
detector that drives LOOP.

Expected values come from the sources through the reference model (CEPT
T/CS 49-02 Tables 2 and 3 and section 2.2, DAHDI's receiver and sender
figures, the UK figures marked UNCHECKED there) and from the program
headers (host word formats, the receiver's windows), never from what the
model or the RTL did. Pin timing is measured on the wires: every break,
make and pause the sender makes against CEPT's sending limits
(``check_send``), and every digit the receiver reports against the
reference receiver run on the same loop current.

Clocks and rates: both programs count ticks of 1 ms. At the signed-off
45.45 MHz that is TICK_INT 45450 (exact; ``STD``), and one dial pulse is
4.5 million clocks, so the standard rate runs on the model only, one short
sender scenario. Every other body runs at a scaled time base, a tick of 80
clocks (``FAST``, the shortest tick the deadline checker proves for both
programs), with every time in the model dial scaled with it: 80 clocks
stand for a millisecond. The clock frequency does not enter, only clocks
are counted. Three bodies run on the RTL (about 380 k clocks in all,
image loads included; the testbench's 20 ns clock period does not enter).

Every body takes a ``backend`` (``tools/tests/fw_backend.py``): pytest runs
them on the golden model, ``test/test_fw.py`` on the RTL.
"""

import pytest

from tools.loomasm import assemble_text
from tools.loomisa import REPO, load
from tools.protomodels import pulse_dial as P
from tools.tests.fw_backend import model_only

ISA = load()
TX = REPO / "firmware" / "pulse_dial_tx.loom"
RX = REPO / "firmware" / "pulse_dial_rx.loom"
IMEM = 512

STD = 45450                 # TICK_INT for 1 ms at 45.45 MHz (headers)
FAST = 80                   # the scaled time base: 80 clocks a "ms"

# host words (pulse_dial_tx header)
T_BREAK, T_MAKE, T_PAUSE = 0x4000, 0x8000, 0xC000
# report flags (pulse_dial_rx header)
SHORT, LONG, LOST = 0x100, 0x200, 0x400
# the receiver's windows (pulse_dial_rx header), ms
RX_DEB, RX_BMIN, RX_BMAX, RX_END = 5, 30, 130, 200


def times_for(pps, ratio):
    """Whole-ms break and make for ``pps`` pulses a second at break
    fraction ``ratio``, as a host would set them."""
    period = 1000.0 / pps
    brk = int(round(ratio * period))
    return brk, int(round(period)) - brk


def image_of(*parts):
    """One image from ``(path, thread, pin edits)`` parts, each assembled
    with --strict for the 512-word memory with only its ``.thread`` line
    and pins changed."""
    words = {}
    for path, thread, edits in parts:
        text = path.read_text(encoding="utf-8")
        for old, new in ((".thread 0", ".thread %d" % thread),) + tuple(edits):
            assert text.count(old) == 1, old
            text = text.replace(old, new)
        prog = assemble_text(text, path.name, isa=ISA, imem_words=IMEM, strict=True)
        assert prog.diagnostics == []
        assert not set(words) & set(prog.words)
        words.update(prog.words)
    return words


def start(backend, bench, image, tick, threads=(0,)):
    loom = backend.loom(bench, isa=ISA)
    loom.load(image)
    for t in threads:
        loom.write_csr(t, "TICK_INT", tick)
        loom.write_csr(t, "TICK_FRAC", 0)
    loom.run(list(threads))
    return loom


def dial_bench(backend):
    """FIFOs, the deadline-latched SETP and the 512-word memory on the
    model; the RTL has all of them and takes no keyword."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD"), imem_words=IMEM)
    return backend.bench()


def polls(ms):
    """Host polls (about 40 clocks each) for ``ms`` scaled milliseconds."""
    return int(ms * FAST) // 40 + 500


# ------------------------------------------------------------ the sender
CEPT_B = ((9.0, 11.0), (0.58, 0.66))    # CEPT 2.2 (b), digits made in a PABX
UK = (P.UK_SPEED, P.UK_BREAK)           # Wikipedia, UNCHECKED


def sent(line, pause_ms):
    """The digit trains on the BRK pin, a make of ``pause_ms`` ending one."""
    return P.trains(line.brk_edges, line.ms, pause_ms, break_level=1)


def test_sender_into_receiver(backend):
    """At the scaled rate, the sender on thread 0 dials 3 1 at its defaults
    (60 ms break, 40 ms make, 750 ms pause) into the receiver on thread 1
    over the loop. On the BRK pin every pulse is inside CEPT 2.2 (b), 9 to
    11 pulses a second with a 58 to 66 % break, and Table 2; every break
    is exactly 60 ms and every make 40 ms, the pause exactly 750 ms (the
    header's defaults; staged edges land on the tick), longer than
    DAHDI's 250 ms digit end. The sender echoes each digit; the receiver
    reports 3 and 1 with no flag, as the reference receiver reads the
    loop."""
    bench = dial_bench(backend)
    line = bench.add(P.LoopLine(FAST, brk="OUT0", loop="IN0"))
    loom = start(backend, bench, image_of((TX, 0, ()), (RX, 1, ())), FAST,
                 threads=(0, 1))
    loom.push(0, [3, 1])
    assert loom.pop(0, 2, max_polls=polls(2000)) == [3, 1]
    assert loom.pop(1, 2, max_polls=polls(1000)) == [3, 1]
    ds = sent(line, P.DAHDI_TIMEOUT_MS)
    assert [d.count for d in ds] == [3, 1]
    assert P.check_send(ds, FAST, *CEPT_B, pause_min_ms=P.DAHDI_TIMEOUT_MS) == []
    for d in ds:
        assert set(d.breaks) == {60 * FAST}, d
        assert set(d.makes) <= {40 * FAST}, d
    assert ds[1].start - ds[0].end == 750 * FAST
    assert P.receive(line.loop_edges, FAST) == [(3, False), (1, False)]
    assert bench.contention_free()
    assert loom.badop() == 0


@model_only("the timing words at three rates; the RTL runs the defaults above")
@pytest.mark.parametrize("pps, ratio, window", [
    (8, 0.66, UK), (10, 0.60, CEPT_B), (12, 0.60, CEPT_B)])
def test_sender_at_set_rates(backend, pps, ratio, window):
    """At the scaled rate, the host sets the break, make and pause (400
    ms) for ``pps`` pulses a second at break fraction ``ratio`` in whole
    ms, then dials 9 0. Every break and make is exactly what was set;
    every pulse is within 1 % of the speed asked, inside the source's
    break window (CEPT 2.2 (b) for 60/40, the UK's 63 to 72 % for 66/33)
    and inside CEPT Table 2 at its speed; the pause is exactly 400 ms."""
    brk, mk = times_for(pps, ratio)
    bench = dial_bench(backend)
    line = bench.add(P.LoopLine(FAST, brk="OUT0"))
    loom = start(backend, bench, image_of((TX, 0, ())), FAST)
    loom.push(0, [T_BREAK | brk, T_MAKE | mk, T_PAUSE | 400, 9, 0])
    assert loom.pop(0, 2, max_polls=polls(4000)) == [9, 0]
    ds = sent(line, P.DAHDI_TIMEOUT_MS)
    assert [d.count for d in ds] == [9, 10]
    speed = (pps * 0.99, pps * 1.01)
    assert P.check_send(ds, FAST, speed, window[1], pause_min_ms=400) == []
    for d in ds:
        assert set(d.breaks) == {brk * FAST} and set(d.makes) == {mk * FAST}
    assert ds[1].start - ds[0].end == 400 * FAST


@model_only("1 ms is 45 450 clocks: one break is 2.7 million clocks")
def test_sender_at_the_standard_rate(backend):
    """On the signed-off 45.45 MHz clock (TICK_INT 45450, 1 ms a tick):
    the digit 1 at the defaults. Its break is 60.000 ms to the clock,
    inside CEPT Table 2 at 10 pulses a second (45 to 71 ms, interpolated
    between the 9 and 11 columns) and 60 % of the 100 ms period the
    defaults make, inside CEPT 2.2 (b)'s 58 to 66 %."""
    ms = STD
    bench = dial_bench(backend)
    line = bench.add(P.LoopLine(ms, brk="OUT0"))
    loom = start(backend, bench, image_of((TX, 0, ())), STD)
    loom.push(0, [1])
    assert loom.pop(0, 1, max_polls=80 * ms // 40) == [1]
    (d,) = sent(line, P.DAHDI_TIMEOUT_MS)
    assert d.breaks == [60 * ms] and d.makes == []
    lo, hi = P.table_window(P.SEND_TABLE, 10.0)
    assert lo <= d.breaks[0] / ms <= hi
    assert CEPT_B[1][0] <= d.breaks[0] / (100 * ms) <= CEPT_B[1][1]


# ---------------------------------------------------------- the receiver
def now_ms(bench):
    """The bench time in scaled ms."""
    return bench.cycle / FAST


def rx_setup(backend, dial):
    """The receiver on thread 0 at the scaled rate, LOOP = IN0 from the
    loop that the model ``dial`` breaks; returns ``(bench, loom, line)``."""
    bench = dial_bench(backend)
    line = bench.add(P.LoopLine(FAST, loop="IN0", dial=dial))
    loom = start(backend, bench, image_of((RX, 0, ())), FAST)
    return bench, loom, line


def accepted(pps, brk_ms):
    """CEPT Table 3's window at ``pps`` holds this break (so the receiver
    must count it)."""
    lo, hi = P.table_window(P.RECV_TABLE, pps)
    return lo <= brk_ms <= hi


def expect_reads(backend, pps, ratio, digits, bounce, pause_ms):
    """A model dial sends ``digits`` at ``pps`` and ``ratio`` with
    ``bounce``: the receiver reports each digit's count and no flag, and
    the reference receiver reads the same loop the same way."""
    period = 1000.0 / pps
    assert accepted(pps, ratio * period)            # the sources' window
    assert (1 - ratio) * period > 2 * RX_DEB        # a make it can see
    dial = P.Dial(FAST, bounce_ms=bounce)
    bench, loom, line = rx_setup(backend, dial)
    t0 = now_ms(bench) + 20.0
    end = dial.dial(t0, digits, pps=pps, ratio=ratio, pause_ms=pause_ms)
    want = [P.pulses_of(d) for d in digits]
    got = loom.pop(0, len(digits), max_polls=polls(end - t0 + 2 * RX_END))
    assert got == want, [hex(w) for w in got]
    assert P.receive(line.loop_edges, FAST, end_ms=RX_END) == [(n, False) for n in want]
    assert loom.badop() == 0


def test_receiver_reads_a_bouncing_dial(backend):
    """At the scaled rate, a model dial at 12 pulses a second, 66/33,
    whose contacts chatter for 2.5 ms at every transition, dials 3 1 with a
    400 ms pause: the breaks (55.6 ms) are inside CEPT Table 3 at 12
    pulses a second (35 to 62 ms), the makes 27.8 ms. The receiver
    reports 3 and 1 with no flag."""
    expect_reads(backend, 12, 2 / 3, [3, 1], P.BOUNCE_MS, 400.0)


@model_only("the rate and ratio sweep; the RTL runs the fastest, bouncing case")
@pytest.mark.parametrize("pps", [8, 10, 12])
@pytest.mark.parametrize("ratio", [0.6, 2 / 3])
def test_receiver_at_rates_and_ratios(backend, pps, ratio):
    """At the scaled rate, a bouncing model dial at 8, 10 and 12 pulses a
    second, at 60/40 and 66/33, dials 0 5 with a 500 ms pause; every
    break is inside CEPT Table 3 at its speed. The receiver reports 10 and
    5 with no flag."""
    expect_reads(backend, pps, ratio, [0, 5], P.BOUNCE_MS, 500.0)


def test_receiver_flags_breaks_out_of_window(backend):
    """At the scaled rate, three two-pulse digits at 10 pulses a second
    with 300 ms pauses, each with one odd break: a 15 ms break, under
    CEPT 2.3's 25 ms (not to be accepted), reads as 2 with SHORT; a 160
    ms break, over Table 3's longest (122 ms at 7 pulses a second), reads
    as 2 with LONG; a 3 ms break, shorter than the 5 ms debounce, is no
    break at all, so 2 with no flag. The reference receiver (CEPT's
    window, the same 5 ms persistence) sees the same."""
    dial = P.Dial(FAST)
    bench, loom, line = rx_setup(backend, dial)
    t0 = now_ms(bench) + 20.0
    t = dial.pulses(t0, [(60, 40), (15, 40), (60, 300)])
    t = dial.pulses(t, [(60, 40), (160, 40), (60, 300)])
    end = dial.pulses(t, [(60, 20), (3, 17), (60, 300)])
    got = loom.pop(0, 3, max_polls=polls(end - t0 + RX_END))
    assert got == [2 | SHORT, 2 | LONG, 2], [hex(w) for w in got]
    assert P.receive(line.loop_edges, FAST, end_ms=RX_END) == [
        (2, True), (2, True), (2, False)]
    assert loom.badop() == 0


@model_only("the on-hook and full-queue flag paths")
def test_receiver_reports_on_hook_and_lost_digits(backend):
    """At the scaled rate: the loop open for 1 s from the start (on hook,
    far over Table 3's 122 ms) then made reads as a count of 0 with LONG.
    Then six digits 1 with 300 ms pauses while the host reads nothing:
    with the on-hook word they fill OUTQ (four words), the last three are
    dropped, and the next digit, a 2 read after the host has emptied
    OUTQ, carries LOST."""
    dial = P.Dial(FAST)
    bench, loom, line = rx_setup(backend, dial)
    t0 = now_ms(bench) + 20.0
    t = dial.pulses(t0, [(1000, 300)])
    for _ in range(6):
        t = dial.pulses(t, [(60, 300)])
    t += 1000.0
    end = dial.pulses(t, [(60, 40), (60, 300)])
    bench.step(int((t - 500) * FAST) - bench.cycle)
    assert loom.pop(0, 4, max_polls=polls(100)) == [LONG, 1, 1, 1]
    assert loom.pop(0, 1, max_polls=polls(end - t + RX_END)) == [2 | LOST]
