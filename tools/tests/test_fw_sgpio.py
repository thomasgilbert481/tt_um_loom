"""L3-SGPIO on the model and the RTL: firmware/sgpio_init.loom (and the target).

The initiator runs in thread 0 with SClock, SLoad, SDataOut on BIDIR0..2
(open drain) and SDataIn on BIDIR3; the board's pull-ups are the bench's.
``tools.protomodels.sgpio`` gives the backplane (``SgpioTarget``, which
latches at the SClock fall and drives SDataIn at the rise, SFF-8485 Rev 0.7
7.2) and a line monitor that checks Table 5 on the wire.

What is expected comes from SFF-8485 Rev 0.7 (the frame of 7.1 and 7.3,
the bits of 7.4 and 7.5, the timing of Table 5, the per-drive codes of
Tables 24 to 27, the rates of Tables 16 and 20) and from the program
header (the host words, the 1/64 s jiffy of 3115 ticks), never from what
the model or the RTL did.

Time is scaled on the RTL: a 1/64 s jiffy is 710 000 clocks, so the blink
and stretch scenarios rewrite the JT data word (ticks per jiffy) from 3115
to 24 before RUN, which makes one jiffy one 4-drive stream (12 bits, 24
ticks); the bit rate stays the real 99.7 kHz. One model scenario runs the
real 1/64 s stretch.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels.sgpio import (CLOCK, TH_MIN, TSCLK_MIN, TSCLKH_MIN, TSCLKL_MIN,
                                     TSU_MIN, SgpioMonitor, SgpioTarget, od_bits, parse,
                                     runs, sload_bits, state_byte, stretch_on_s)
from tools.tests.fw_backend import model_only

ISA = load()
INIT = REPO / "firmware" / "sgpio_init.loom"
VARS, ROW0 = 0x100, 0x110               # program header
NBITS, LBITS, JT = 0, 1, 2
HALF = 228                              # clocks, half an SClock period
JIFFY_TICKS = 3115                      # ticks per 1/64 s jiffy (header)
STREAM4 = 12 * 2 * HALF                 # one 4-drive stream, clocks
STARTUP = 200


def init_program():
    return assemble_file(INIT, isa=ISA, strict=True)


def setup(backend, jt=None, ids=None, words=None):
    """Load and run the initiator; put a target model and a monitor on it."""
    kwargs = dict(pullups=0b1111)
    if backend.name == "model":
        kwargs.update(features=("FIFO", "BE", "DMEM"), imem_words=512)
    bench = backend.bench(**kwargs)
    image = dict(init_program().words)
    if jt is not None:
        image[VARS + JT] = jt
    if words:
        image.update(words)
    loom = backend.loom(bench, isa=ISA)
    loom.load(image)
    tgt = bench.add(SgpioTarget(ids=ids))
    mon = bench.add(SgpioMonitor())
    loom.run(0)
    bench.step(STARTUP)
    return bench, loom, tgt, mon


def wait_streams(bench, tgt, n, per=STREAM4):
    """Step until the target has seen ``n`` more whole streams."""
    goal = len(tgt.streams) + n
    assert bench.run_until(lambda: len(tgt.streams) >= goal, (n + 2) * per + 20_000,
                           every=64), "only %d streams" % len(tgt.streams)


def check_timing(mon):
    """Table 5 on the wire: period, high, low, set-up and hold to the fall."""
    per, high, low, su, ho = mon.timing()
    assert per >= TSCLK_MIN and high >= TSCLKH_MIN and low >= TSCLKL_MIN, (per, high, low)
    assert su >= TSU_MIN and ho >= TH_MIN, (su, ho)
    return per, high, low, su, ho


# ------------------------------------------------------------- the program
def test_sgpio_init_assembles_strict_with_no_diagnostic():
    """L2-DEADLINE: all three WAITD pairs proved at 228 clocks a tick; code
    0x000..0x0AF (176 words, thread 1's quarter entered), data 0x100..0x14F."""
    p = init_program()
    assert p.diagnostics == []
    code = sorted(a for a in p.words if a < VARS)
    assert code == list(range(0, 0xB0))
    assert sorted(a for a in p.words if a >= VARS) == list(range(VARS, 0x150))
    assert p.words[VARS + NBITS] == 12 and p.words[VARS + JT] == JIFFY_TICKS


def test_sgpio_jiffy_and_rate_against_the_document():
    """Table 5: 2 x 228 clocks at 45.45 MHz is 10.03 us, over the 10 us
    minimum; Table 20's 1/64 s against 3115 ticks of 5.016 us."""
    tick_ns = HALF * 1e9 / CLOCK
    assert 2 * tick_ns >= TSCLK_MIN and tick_ns >= TSCLKL_MIN
    jiffy = JIFFY_TICKS * HALF / CLOCK
    assert stretch_on_s(0) <= jiffy < stretch_on_s(0) * 1.001


def test_sgpio_frame_model_round_trip():
    """7.3: L0..L3 in bits 0..3, SLoad 1 in the last bit; parse() finds the
    stream after 5 or more zeros and a 1."""
    od = od_bits([(1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 1)])
    sl = sload_bits(12, 0b1010)
    assert sl == [0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1]
    lead = [(i, 0, 0, 0) for i in range(6)] + [(6, 1, 0, 0)]
    bits = [(7 + i, s, d, 0) for i, (s, d) in enumerate(zip(sl + sl, od + od))]
    streams = parse(lead + bits)
    assert len(streams) == 2 and streams[1].od == od and streams[1].lbits == 0b1010


# ------------------------------------------------------- frames on the wire
FOUR = [(1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 1)]
EIGHT = FOUR + [(0, 1, 1), (1, 1, 0), (1, 1, 1), (0, 0, 0)]


def set_drives(loom, drives):
    """Host words 0x1dss with codes 001b (on) or 000b (off) per LED."""
    loom.push(0, [0x1000 | d << 8 | state_byte(a, l, e)
                  for d, (a, l, e) in enumerate(drives)])


def test_sgpio_init_four_drives_bit_for_bit(backend):
    """A 4-drive stream (the minimum, 7.1): every SDataOut bit is the drive's
    code (Tables 25 to 27, 000b off, 001b on), SLoad is 1 only in the last
    bit and L is 0000b (8.3), the edges meet Table 5, and SDataIn latched
    at the fall is read back by drive (0x6dxx). The gate-level candidate."""
    ids = [1, 0, 0, 0, 1, 0, 1, 1, 0, 0, 0, 1]
    bench, loom, tgt, mon = setup(backend, ids=ids)
    set_drives(loom, FOUR)
    wait_streams(bench, tgt, 3)
    s = tgt.streams[-1]
    assert len(s.od) == 12 and s.od == od_bits(FOUR) and s.lbits == 0
    assert [x[1] for x in mon.samples[-12:]] == sload_bits(12, 0)
    loom.push(0, [0x6000 | d << 8 for d in range(4)])
    got = loom.pop(0, 4)
    want = [0x6000 | d << 8 | ids[3 * d] | ids[3 * d + 1] << 1 | ids[3 * d + 2] << 2
            for d in range(4)]
    assert got == want
    per, high, low, su, ho = check_timing(mon)
    assert high == low == pytest.approx(HALF * 1e9 / CLOCK)
    su, ho = mon.timing(lines=(1, 2))[3:]          # the initiator's own lines
    assert su == ho == pytest.approx(HALF * 1e9 / CLOCK)
    assert bench.contention_free()


def test_sgpio_init_eight_drives_and_vendor_bits(backend):
    """0x308L: an 8-drive stream (24 bits, 9.3) with L3..L0 = 0110b on SLoad
    after each stream end (7.3), at least 5 zeros before the next end."""
    bench, loom, tgt, mon = setup(backend)
    set_drives(loom, EIGHT)
    loom.push(0, [0x3086])
    wait_streams(bench, tgt, 3, per=2 * STREAM4)
    s = tgt.streams[-1]
    assert len(s.od) == 24 and s.od == od_bits(EIGHT) and s.lbits == 0b0110
    assert [x[1] for x in mon.samples[-24:]] == sload_bits(24, 0b0110)
    check_timing(mon)
    assert bench.contention_free()


# ------------------------------------------------------------- LED patterns
def drive_bits(tgt, d, k, first=0):
    return [s.od[3 * d + k] for s in tgt.streams[first:] if len(s.od) > 3 * d + k]


def test_sgpio_init_blink_generators(backend):
    """Tables 25 to 27 with Table 16: generator A at code 0 and B at code 1
    give half-cycles of 1/16 and 2/16 s (the period reading), 4 and 8
    jiffies; locate 010b (A) and error 011b (A inverted) are complements,
    activity 110b follows B. JT scaled to 24 ticks (one stream a jiffy)."""
    bench, loom, tgt, mon = setup(backend, jt=24)
    loom.push(0, [0x4010, 0x1000 | state_byte(6, 2, 3)])
    wait_streams(bench, tgt, 2)
    first = len(tgt.streams)
    wait_streams(bench, tgt, 26)
    loc, err, act = (drive_bits(tgt, 0, k, first) for k in (1, 2, 0))
    assert all(a != b for a, b in zip(loc, err))
    ra = [n for v, n in runs(loc)][1:-1]
    rb = [n for v, n in runs(act)][1:-1]
    assert ra and all(n == 4 for n in ra), runs(loc)
    assert rb and all(n == 8 for n in rb), runs(act)


def test_sgpio_init_activity_stretch(backend):
    """Table 25 101b with Table 20: one event (0x20xx) holds ODn.0 at 1 for
    at least (code+1) jiffies; here code 2 (3/64 s), JT scaled to 24
    ticks: at least 3 and at most 4 streams, then 0 again."""
    bench, loom, tgt, mon = setup(backend, jt=24)
    loom.push(0, [0x5002, 0x1100 | state_byte(5, 0, 0)])
    wait_streams(bench, tgt, 3)
    first = len(tgt.streams)
    assert drive_bits(tgt, 1, 0, first - 1) == [0]
    loom.push(0, [0x2100])
    wait_streams(bench, tgt, 8)
    act = drive_bits(tgt, 1, 0, first)
    r = [x for x in runs(act) if x[0]]
    assert len(r) == 1 and act[-1] == 0, runs(act)   # one stretch, then off
    assert 3 <= r[0][1] <= 4, runs(act)


@model_only("the real 1/64 s jiffy: about 0.9 M clocks")
def test_sgpio_init_activity_stretch_real_rate(backend):
    """Table 20's default 1/64 s with the real JT of 3115 ticks: ODn.0 stays
    1 for at least 15.625 ms of streams after one event, at most 2 jiffies."""
    bench, loom, tgt, mon = setup(backend)
    loom.push(0, [0x1000 | state_byte(5, 0, 0)])
    wait_streams(bench, tgt, 3)
    first = len(tgt.streams)
    loom.push(0, [0x2000])
    jiffy = JIFFY_TICKS * HALF
    bench.run_until(lambda: False, 3 * jiffy, every=4096)
    on = [s.start for s in tgt.streams[first:] if s.od[0]]
    assert on, "no activity"
    span = on[-1] - on[0] + STREAM4
    assert stretch_on_s(0) * CLOCK <= span <= 2 * jiffy + STREAM4, span


# ------------------------------------------------------------- the target
TARGET = REPO / "firmware" / "sgpio_target.loom"
TDATA, IDTAB, LIVE = 0x0F0, 0x0C0, 0x0F8   # program header
WATCH_TICKS = 255                       # SETD 255 before each fall wait
TICKW = 11454                           # clocks per watch tick (header)


def target_program():
    return assemble_file(TARGET, isa=ISA, strict=True)


def test_sgpio_target_assembles_strict_with_no_diagnostic():
    """No WAITD: the timed wait runs against a SETD deadline, so there is no
    pair to prove. Code 0x180..0x1FA, data 0x0C0..0x0FA; it loads together
    with sgpio_init.loom (no shared word)."""
    p = target_program()
    assert p.diagnostics == []
    code = sorted(a for a in p.words if a >= 0x180)
    assert code == list(range(0x180, 0x1FB))
    assert sorted(a for a in p.words if a < 0x180) == list(range(IDTAB, 0x0FB))
    assert not set(p.words) & set(init_program().words)
    assert p.words[TDATA] == TICKW


def test_sgpio_target_reset_watch_against_the_document():
    """7.1: 64 ms of SClock, SLoad and SDataOut at 1. SETD 255 waits 254 to
    255 whole ticks of TICKW clocks; the lines went high one SClock high
    time (5.016 us) after the last fall at the soonest."""
    soonest = (WATCH_TICKS - 1) * TICKW / CLOCK - HALF / CLOCK
    assert 0.064 <= soonest and WATCH_TICKS * TICKW / CLOCK < 0.0645


def target_setup(backend, tickw=None, both=False):
    kwargs = dict(pullups=0b1111)
    if backend.name == "model":
        kwargs.update(features=("FIFO", "BE", "DMEM"), imem_words=512)
    bench = backend.bench(**kwargs)
    image = dict(target_program().words)
    if both:
        image.update(init_program().words)
    if tickw is not None:
        image[TDATA] = tickw
    loom = backend.loom(bench, isa=ISA)
    loom.load(image)
    return bench, loom


def target_words(loom):
    """LEN, LSH and the three SDataOut words through the host (0x0Fi0), one
    request at a time (an answer that finds OUTQ full is dropped)."""
    out = []
    for i in range(1, 6):
        loom.push(3, [0x0F00 | i << 4])
        out += loom.pop(3, 1)
    return out


def packed(bits):
    return [sum(b << j for j, b in enumerate(bits[16 * w:16 * w + 16])) for w in range(3)]


def test_sgpio_target_streams_leds_and_sdatain(backend):
    """A model initiator at 99.7 kHz sends four 4-drive streams and two
    8-drive ones with L = 0110b. The target keeps each stream (LEN, L and
    the SDataOut words), lights OUT0..OUT5 with drives 0 and 1, and drives
    SDataIn with the bits the host set, inside Table 5's set-up and hold."""
    from tools.protomodels.sgpio import SgpioInitiator
    bench, loom = target_setup(backend)
    loom.run(3)
    bench.step(STARTUP)
    ids = [(k * 5 + 1) % 3 & 1 for k in range(24)]
    streams = [(od_bits(FOUR), 0)] * 4 + [(od_bits(EIGHT), 0b0110)] * 2
    ini = bench.add(SgpioInitiator(streams, start=bench.cycle + 100))
    mon = bench.add(SgpioMonitor())
    loom.push(3, [0x0C00 | k << 4 | v for k, v in enumerate(ids)])
    assert bench.run_until(lambda: ini.done, 80 * 2 * HALF * 2, every=256)
    bench.step(2 * HALF)
    got = ini.ids()
    assert got[-24:] == ids
    words = target_words(loom)
    assert words[:2] == [24, 0b0110]
    assert words[2:] == packed(od_bits(EIGHT))
    assert bench.lines.uo & 0x3F == sum(b << j for j, b in enumerate(od_bits(EIGHT)[:6]))
    su, ho = mon.timing(lines=(3,))[3:]
    assert su >= TSU_MIN and ho >= TH_MIN, (su, ho)
    assert bench.contention_free()


def test_sgpio_target_reset_turns_leds_off(backend):
    """7.1 and 7.2: an initiator that parks SClock low (present, not
    exchanging) leaves the LEDs as they are; one that releases all three
    lines (high) for the watch turns them off and LEN reads 0. TICKW
    scaled from 11454 to 16 clocks (a 255-tick watch of 4080 clocks)."""
    from tools.protomodels.sgpio import SgpioInitiator
    bench, loom = target_setup(backend, tickw=16)
    loom.run(3)
    bench.step(STARTUP)
    ini = bench.add(SgpioInitiator([(od_bits(EIGHT[:4]), 0)] * 2, start=bench.cycle + 100))
    assert bench.run_until(lambda: ini.done, 40 * 2 * HALF, every=256)
    bench.step(3 * WATCH_TICKS * 16)
    leds = sum(b << j for j, b in enumerate(od_bits(EIGHT[:4])[:6]))
    assert bench.lines.uo & 0x3F == leds                    # parked low: kept
    bench.remove(ini)
    ini2 = bench.add(SgpioInitiator([(od_bits(EIGHT[:4]), 0)] * 2, release=True,
                                    start=bench.cycle + 100))
    assert bench.run_until(lambda: ini2.done, 40 * 2 * HALF, every=256)
    assert bench.lines.uo & 0x3F == leds
    t0 = bench.cycle
    assert bench.run_until(lambda: bench.lines.uo & 0x3F == 0, 2 * WATCH_TICKS * 16, every=8)
    assert (WATCH_TICKS - 1) * 16 - 2 * HALF <= bench.cycle - t0 <= WATCH_TICKS * 16 + 64
    assert target_words(loom)[0] == 0


# ------------------------------------------------- initiator and target
def test_sgpio_loopback_initiator_to_target(backend):
    """Both programs in one image on the same four pads: sgpio_init in
    thread 0, sgpio_target in thread 3 (started after it: both set OD_MASK
    by read-modify-write). Eight drives, L = 0110b; the target's stream
    words and LEDs match the initiator's drive codes, and the initiator
    reads back the SDataIn bits the target was given."""
    bench, loom = target_setup(backend, both=True)
    mon = bench.add(SgpioMonitor())
    loom.run(0)
    bench.step(STARTUP)
    loom.run(3)
    ids = [(k * 7 + 2) % 5 & 1 for k in range(24)]
    loom.push(3, [0x0C00 | k << 4 | v for k, v in enumerate(ids)])
    set_drives(loom, EIGHT)
    loom.push(0, [0x3086])
    goal = lambda: len([s for s in mon.streams() if len(s.od) == 24]) >= 3
    assert bench.run_until(goal, 10 * 2 * STREAM4 + 50_000, every=256)
    s = mon.streams()[-1]
    assert s.od == od_bits(EIGHT) and s.lbits == 0b0110 and s.ids == ids
    words = target_words(loom)
    assert words == [24, 0b0110] + packed(od_bits(EIGHT))
    assert bench.lines.uo & 0x3F == sum(b << j for j, b in enumerate(od_bits(EIGHT)[:6]))
    got = []
    for half in (0, 4):                 # OUTQ holds 4: ask 4 at a time
        loom.push(0, [0x6000 | d << 8 for d in range(half, half + 4)])
        got += loom.pop(0, 4)
    assert got == [0x6000 | d << 8 | ids[3 * d] | ids[3 * d + 1] << 1
                              | ids[3 * d + 2] << 2 for d in range(8)]
    check_timing(mon)
    assert bench.contention_free()
