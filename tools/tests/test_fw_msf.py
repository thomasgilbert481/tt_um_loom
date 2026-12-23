"""L3 for the MSF time code generator and receiver, on the model and the RTL.

``firmware/msf_gen.loom`` (thread 0, MSF = OUT0, high while the carrier is
off) sends the minutes the host queues as a receiver module's baseband
output; ``firmware/msf_rx.loom`` (thread 2, RX = IN0) finds the minute
marker, reads A and B in every second, checks the identifier and the four
odd parities, and reports each minute or the fault that ended it. The
reference is ``tools.protomodels.msf``, written from NPL's "MSF 60 kHz Time
and Date Code" (its docstring cites it by page and heading).

Expected values come from that document, never from what the model or the
RTL did: every second starts on the 1000 ms grid, its off period lasts 100,
200 or 300 ms, or is 100 off, 100 on, 100 off (A = 0, B = 1), and second 0
is 500 ms off; the generator's edges are deadline-latched writes on exact
ticks, so every edge is checked to the tick.

Time. The programs count 1 ms ticks. At the signed-off 45.45 MHz that is
TICK_INT 45450 and a minute is 2.7 G clocks, which no simulator here runs.
So the scenarios run on scaled time: TICK_INT 2, a "millisecond" in 2
clocks, a minute in 120 k clocks; the waveform in ticks is the same and
the programs never see the clock. Real seconds at a realistic resolution
run on the model only, on an 8 kHz board: TICK_INT 8, a tick a real
millisecond, a minute 480 k clocks, with every edge checked.

Every body here is named ``test_msf_*``: test/test_fw.py collects the
bodies of all modules into one namespace.
"""

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import msf as M
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
IMEM = 512


class Board:
    """``ms`` clocks a millisecond of the signal, ``hz`` the clock that makes it."""

    def __init__(self, name, tick):
        self.name, self.tick, self.ms, self.hz = name, tick, tick, tick * 1000.0

    def cycles(self, ms):
        return int(round(ms * self.ms))

    def __repr__(self):
        return self.name


SCALED = Board("scaled", 2)                 # 1 "ms" = 2 clocks (any clock)
REAL = Board("8kHz", 8)                     # real seconds, on a slow board

# 23 December 2026 is a Wednesday (weekday 3); DUT1 values chosen to cover
# both halves of 01B..16B.
T1 = M.MsfTime(year=26, month=12, day=23, weekday=3, hour=4, minute=5, dut1=-3)
T2 = M.MsfTime(year=26, month=12, day=23, weekday=3, hour=4, minute=6, dut1=-3)
# The end of 2016 in UK time (winter: UTC): 31 December 2016 23:59 was a
# Saturday and had the leap second, so its code (that of the minute after
# it, 00:00 on Sunday 1 January 2017) is sent in 61 seconds.
TLEAP = M.MsfTime(year=17, month=1, day=1, weekday=0, hour=0, minute=0, dut1=6)
TNEXT = M.MsfTime(year=17, month=1, day=1, weekday=0, hour=0, minute=1, dut1=6)
# Every field at its largest, both summer flags, DUT1 at +0.8 s.
WILD = M.MsfTime(year=99, month=12, day=31, weekday=6, hour=23, minute=59,
                 dut1=8, warn=True, summer=True)


def program(name):
    return assemble_file(FIRMWARE / (name + ".loom"), isa=ISA, strict=True)


def start(backend, loads, models=()):
    """``loads`` = [(program, thread, tick)]: one bench with ``models``
    (factories of a bench model) on it and OUT0 recorded."""
    if backend.name == "model":
        bench = backend.bench(features=("FIFO", "SETPD"), imem_words=IMEM)
    else:
        bench = backend.bench()
    rec = bench.add(M.EdgeRecorder("OUT0"))
    for make in models:
        bench.add(make())
    loom = backend.loom(bench, isa=ISA)
    words = {}
    for prog, _, _ in loads:
        words.update(prog.words)
    loom.load(words)
    for _, thread, tick in loads:
        loom.write_csr(thread, "TICK_INT", tick)
        loom.write_csr(thread, "TICK_FRAC", 0)
    loom.run([thread for _, thread, _ in loads])
    return bench, loom, rec


def run_ms(bench, board, ms):
    end = bench.cycle + board.cycles(ms)
    bench.run_until(lambda: bench.cycle >= end, end - bench.cycle + 1, every=256)


def symbols(minutes):
    out = []
    for t, leap in minutes:
        out += M.encode(t, leap)
    return out


def gen_run(bench, loom, board, minutes):
    """Queue one or two minutes at once (INQ holds the second while the
    first goes out) and run past the last one's second 59."""
    assert len(minutes) <= 2
    for t, leap in minutes:
        loom.push(0, M.host_words(t, leap))
    run_ms(bench, board, 2_000 + sum(60_000 + 1_000 * leap for _, leap in minutes) + 1_000)


def gen_check(rec, board, minutes):
    """Every edge exact against [NPL]'s figure, read back by the spec's own
    reading of the pin, and decoded to the times sent."""
    want = symbols(minutes)
    assert M.check_timing(rec.edges, board.hz, want) == []
    got = M.pin_symbols(rec.edges, board.hz)
    assert got == want
    k = 0
    for t, leap in minutes:
        n = 61 if leap else 60
        assert M.decode(got[k:k + n]) == (t, "")
        k += n


# ------------------------------------------------------------ the model
def test_msf_model_code():
    """The model against [NPL] worked by hand for T1 (26-12-23, Wednesday,
    04:05, DUT1 -0.3 s): the identifier 01111110 on 52A..59A and nowhere
    else in A; DUT1 -3 as 09B, 10B, 11B; the parities (year 26 has three
    ones, so 54B = 0; month 12 and day 23 have five, 55B = 0; weekday 3 has
    two, 56B = 1; hour 04 and minute 05 have three, 57B = 0); decoded back,
    and a 61-second minute decoded the same."""
    sym = M.encode(T1)
    a = [s[0] if s else None for s in sym]
    b = [s[1] if s else None for s in sym]
    assert a[52:60] == [0, 1, 1, 1, 1, 1, 1, 0]
    assert "".join(map(str, a[1:60])).count("0111111") == 1
    assert [s for s in range(1, 60) if b[s]] == [9, 10, 11, 56]
    assert a[17:25] == [0, 0, 1, 0, 0, 1, 1, 0]                 # year 26
    assert a[36:39] == [0, 1, 1]                                # Wednesday
    assert M.decode(sym) == (T1, "")
    assert M.decode(M.encode(T1, True)) == (T1, "")
    assert M.decode(M.with_a_flipped(sym, 40)) == (None, "parity 57")
    assert M.host_words(T1) == [0x2694, 0x6C40, 0xA013]


def test_msf_model_shapes():
    """[NPL] p. 1's figure: the pin of each of the four bit pairs and of
    the marker, in ms from the second's start."""
    assert M.segments([M.MARKER]) == [(1, 500.0), (0, 500.0)]
    assert M.segments([(0, 0)]) == [(1, 100.0), (0, 900.0)]
    assert M.segments([(1, 0)]) == [(1, 200.0), (0, 800.0)]
    assert M.segments([(1, 1)]) == [(1, 300.0), (0, 700.0)]
    assert M.segments([(0, 1)]) == [(1, 100.0), (0, 100.0), (1, 100.0), (0, 700.0)]


# ------------------------------------------------------------ the generator
def gen_setup(backend, board):
    return start(backend, [(program("msf_gen"), 0, board.tick)])


def test_msf_gen_minute(backend):
    """One minute (T1): the lead-in on the carrier, the marker and seconds
    1..59, every edge on its exact tick, read back and decoded."""
    bench, loom, rec = gen_setup(backend, SCALED)
    gen_run(bench, loom, SCALED, [(T1, False)])
    gen_check(rec, SCALED, [(T1, False)])
    assert loom.badop() == 0


@model_only("two minutes, 0.25 M clocks; the RTL runs one generator minute")
def test_msf_gen_leap_second_and_next(backend):
    """A 61-second minute (the extra second at 17, every starred second one
    later) and the next minute on the grid with no gap."""
    bench, loom, rec = gen_setup(backend, SCALED)
    gen_run(bench, loom, SCALED, [(TLEAP, True), (TNEXT, False)])
    gen_check(rec, SCALED, [(TLEAP, True), (TNEXT, False)])


@model_only("two minutes and an outage, 0.4 M clocks")
def test_msf_gen_outage_and_restart(backend):
    """No next minute by 300 ms into second 59: the carrier stays on (no
    edge) until the words come; the marker follows 1.5 s after them."""
    bench, loom, rec = gen_setup(backend, SCALED)
    gen_run(bench, loom, SCALED, [(T1, False)])
    run_ms(bench, SCALED, 3_000)
    first = len(rec.edges)
    assert first == len(M.expected_edges(M.encode(T1)))
    loom.push(0, M.host_words(T2))
    pushed = bench.cycle
    run_ms(bench, SCALED, 63_000)
    rest = rec.edges[first:]
    lead = (rest[0][0] - pushed) / SCALED.ms
    assert 1_490 <= lead <= 1_510                # SETD 1, then 1500 ticks
    assert M.check_timing(rest, SCALED.hz, M.encode(T2)) == []


@model_only("real seconds: 0.5 M clocks at 8 kHz")
def test_msf_gen_real_seconds(backend):
    """The program at a real 1 ms tick (8 kHz board, TICK_INT 8): every
    field at its largest, both summer bits, DUT1 +0.8 s; every edge exact."""
    bench, loom, rec = gen_setup(backend, REAL)
    gen_run(bench, loom, REAL, [(WILD, False)])
    gen_check(rec, REAL, [(WILD, False)])


# ------------------------------------------------------------ the receiver
RX = 2                                      # msf_rx.loom's thread


def reports(loom):
    """Everything in OUTQ[2], by kind (bits 15:14 of the first word)."""
    out, words = [], loom.pop_available(RX)
    while words:
        w = words.pop(0)
        if w >> 14 == 1:
            while len(words) < 3:
                words += loom.pop(RX, 3 - len(words))
            out.append(("minute", w, words.pop(0), words.pop(0), words.pop(0)))
        elif w >> 14 == 3:
            out.append(("error", w))
        else:
            out.append(("bad", w))
        if not words:
            words = loom.pop_available(RX)
    return out


def minute_report(t, leap=False):
    return ("minute",) + tuple(M.rx_words(M.encode(t, leap)))


def error_report(fault, second):
    return ("error", M.error_word(fault, second))


def rx_setup(backend, board):
    src = M.MsfSource("IN0", board.ms)
    bench, loom, _ = start(backend, [(program("msf_rx"), RX, board.tick)], [lambda: src])
    return bench, loom, src


def rx_send(bench, loom, src, board, syms, lead_ms=1_500.0, tail_ms=1_000.0):
    """The carrier on for ``lead_ms``, then the symbols' waveform, then the
    carrier on; run to ``tail_ms`` after the last symbol, popping reports."""
    pulses = [(M.IDLE, lead_ms)] + M.segments(syms)
    src.send(pulses, at=bench.cycle)
    total = lead_ms + 1_000.0 * len(syms) + tail_ms
    out, done = [], 0.0
    while done < total:
        step = min(5_000.0, total - done)
        run_ms(bench, board, step)
        done += step
        out += reports(loom)
    return out


def test_msf_rx_minute(backend):
    """T1 between two markers: the receiver hunts, starts at the first
    marker, and at the next one reports T1's minute: A of 17..48, 49..51,
    B of 53..59 and DUT1's 01B..16B, as [NPL] lays them out. The signal
    then stops: no second 1 by 1100 ms after the marker is a second
    missing, found in second 0."""
    bench, loom, src = rx_setup(backend, SCALED)
    got = rx_send(bench, loom, src, SCALED, M.encode(T1) + [M.MARKER])
    assert got == [minute_report(T1), error_report(M.MISSING, 0)]
    assert M.decode(M.encode(T1)) == (T1, "")
    assert loom.badop() == 0


def test_msf_rx_parity_error(backend):
    """T1 with A of second 40 (an hour bit) inverted after the parities
    were made: 57B no longer makes 39A..51A odd. Reported at the marker as
    a parity fault with bit 2 (57B) set, and no minute."""
    bench, loom, src = rx_setup(backend, SCALED)
    bad = M.with_a_flipped(M.encode(T1), 40)
    got = rx_send(bench, loom, src, SCALED, bad + [M.MARKER])
    assert got == [error_report(M.PARITY_ERR, 0b000100)]


def with_glitch(segs, at_ms, width_ms):
    """The waveform with the level inverted for ``width_ms`` at ``at_ms``."""
    out, t = [], 0.0
    for lv, ms in segs:
        if t <= at_ms < t + ms:
            out += [(lv, at_ms - t), (1 - lv, width_ms), (lv, t + ms - at_ms - width_ms)]
        else:
            out.append((lv, ms))
        t += ms
    return out


def rx_wave(bench, loom, src, board, segs, tail_ms=1_000.0):
    """``rx_send`` for a waveform given as segments."""
    src.send([(M.IDLE, 1_500.0)] + segs, at=bench.cycle)
    total = 1_500.0 + sum(ms for _, ms in segs) + tail_ms
    out, done = [], 0.0
    while done < total:
        step = min(5_000.0, total - done)
        run_ms(bench, board, step)
        done += step
        out += reports(loom)
    return out


@model_only("a minute, 0.13 M clocks; the RTL runs a clean minute")
def test_msf_rx_glitches(backend):
    """Spikes of 6 ms, shorter than the 10 ms filter, in the carrier (at
    600 ms of second 5), in an off period (at 50 ms of second 30) and in
    the marker (at 250 ms): ignored, the minute reported (then the signal
    stops: a second missing after second 0)."""
    bench, loom, src = rx_setup(backend, SCALED)
    syms = M.encode(T2) + [M.MARKER]
    segs = M.segments(syms)
    for at in (5_600.0, 30_050.0, 60_250.0):
        segs = with_glitch(segs, at, 6.0)
    got = rx_wave(bench, loom, src, SCALED, segs)
    assert got == [minute_report(T2), error_report(M.MISSING, 0)]


@model_only("a minute, 0.13 M clocks")
def test_msf_rx_missing_second(backend):
    """Second 20 sent as carrier only: no start 1100 ms after second 19's
    is a second missing, reported with the last second seen (19); then the
    receiver hunts, takes the next marker and reports the minute after it
    (then the signal stops)."""
    bench, loom, src = rx_setup(backend, SCALED)
    syms = M.encode(T1)
    segs = M.segments(syms[:20]) + [(M.IDLE, 1_000.0)] + M.segments(syms[21:])
    segs += M.segments(M.encode(T2) + [M.MARKER])
    got = rx_wave(bench, loom, src, SCALED, segs)
    assert got == [error_report(M.MISSING, 19), minute_report(T2),
                   error_report(M.MISSING, 0)]


@model_only("a minute, 0.13 M clocks")
def test_msf_rx_identifier_and_marker_errors(backend):
    """A of second 55 cleared (the identifier 01101110, which no parity
    covers): an identifier fault at the marker that ends the minute
    (second 60). The receiver hunts, so the next minute is skipped (its
    marker was the one that ended the bad minute) and it starts at the one
    after; that minute is cut short (a marker in place of second 30): a
    marker before second 60."""
    bench, loom, src = rx_setup(backend, SCALED)
    syms = M.encode(T1)
    a, b = syms[55]
    bad_id = syms[:55] + [(0, b)] + syms[56:]
    short = M.encode(T2)[:30]
    got = rx_send(bench, loom, src, SCALED, bad_id + M.encode(T2) + short + [M.MARKER],
                  tail_ms=-100.0)
    assert got == [error_report(M.IDENT_ERR, 60), error_report(M.NOMARK, 30)]


# ------------------------------------------------------------ together
@model_only("three minutes of both programs, 0.38 M clocks")
def test_msf_gen_to_rx_with_leap_second(backend):
    """msf_gen on thread 0 and msf_rx on thread 2 of one Loom, OUT0 wired to
    IN0 through a stand-in receiver module (3 ms late, each off period 15
    ms longer): T1, the 61-second minute TLEAP and TNEXT. The receiver
    syncs on T1's marker, reports T1 and TLEAP (bit 13 set), and when the
    host stops sending, the generator holds the carrier and the receiver
    reports second 60 of TNEXT missing (the last second seen, 59)."""
    from tools.protomodels.dcf77 import Receiver
    loads = [(program("msf_gen"), 0, SCALED.tick), (program("msf_rx"), RX, SCALED.tick)]
    bench, loom, rec = start(backend, loads, [
        lambda: Receiver("OUT0", "IN0", SCALED.ms, delay_ms=3.0, stretch_ms=15.0)])
    loom.push(0, M.host_words(T1))
    loom.push(0, M.host_words(TLEAP, True))
    out = []
    for k in range(37):                     # 185 s
        if k == 8:
            loom.push(0, M.host_words(TNEXT))
        run_ms(bench, SCALED, 5_000)
        out += reports(loom)
    assert out == [minute_report(T1), minute_report(TLEAP, True),
                   error_report(M.MISSING, 59)]
    want = M.encode(T1) + M.encode(TLEAP, True) + M.encode(TNEXT)
    assert M.check_timing(rec.edges, SCALED.hz, want) == []


@model_only("real seconds: 0.5 M clocks at 8 kHz")
def test_msf_rx_real_seconds(backend):
    """The receiver at a real 1 ms tick (8 kHz board, TICK_INT 8): WILD
    (every field at its largest, both summer bits, DUT1 +0.8 s) reported."""
    bench, loom, src = rx_setup(backend, REAL)
    got = rx_send(bench, loom, src, REAL, M.encode(WILD) + [M.MARKER])
    assert got == [minute_report(WILD), error_report(M.MISSING, 0)]
