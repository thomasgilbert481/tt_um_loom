"""L3 for the WWVB time code generator, on the model and the RTL.

``firmware/wwvb_gen.loom`` (thread 0, WWVB = OUT0, high while the carrier
is reduced) sends the minutes the host queues as a receiver module's
baseband output. The reference is ``tools.protomodels.wwvb``: its encoder
makes each minute's 60 (61 at a leap second) symbols from the time, its
timing check holds the pin to the second grid and the widths, and its
decoder reads the pin back (frame reference = two markers in a row).

Expected values come from the specification (the model's docstring: NBS SP
432 section 3A for the widths, the NIST table as Wikipedia gives it for the
seconds), never from what the model or the RTL did: every pulse starts on
the 1000 ms grid and lasts exactly 200 ms (a 0), 500 ms (a 1) or 800 ms (a
marker), the edges being deadline-latched writes on exact ticks.

Time. The program counts 1 ms ticks. At the signed-off 45.45 MHz that is
TICK_INT 45450 and a minute is 2.7 G clocks: no simulator here runs that
(the model runs about 14 k clocks a second, so one real minute would take
about two days). So the scenarios run on scaled time: TICK_INT 2, a
"millisecond" in 2 clocks, a minute in 120 k clocks (about 19 s of RTL);
the waveform in ticks is the same and the program never sees the clock.
Real seconds at a realistic resolution run on the model only, on an 8 kHz
board: TICK_INT 8, a tick a real millisecond, a minute 480 k clocks.

Every body here is named ``test_wwvb_*``: test/test_fw.py collects the
bodies of all modules into one namespace.
"""

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import wwvb as W
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
IMEM = 512


class Board:
    """A clock and the tick that makes one tick a millisecond: ``ms``
    clocks a millisecond, ``hz`` clocks a signal second."""

    def __init__(self, name, tick):
        self.name, self.tick, self.ms, self.hz = name, tick, tick, tick * 1000.0

    def cycles(self, ms):
        return int(round(ms * self.ms))

    def __repr__(self):
        return self.name


SCALED = Board("scaled", 2)                 # 1 "ms" = 2 clocks (any clock)
REAL = Board("8kHz", 8)                     # real seconds, on a slow board

# The source's example frame [WP]: 07:30 UTC, day 66 (6 March) of 2008,
# DUT1 -0.3 s, a leap year, no DST, no leap second pending.
EXAMPLE = W.WwvbTime(minute=30, hour=7, day=66, year=8, dut1=-3, lyi=True)
T1 = W.WwvbTime(minute=59, hour=23, day=365, year=26, dut1=4)
T2 = W.WwvbTime(minute=0, hour=0, day=1, year=27, dut1=4, dst57=True)
# The end of 2016's leap second as WWVB would carry it: 23:59 on day 366,
# warning set, then 00:00 on day 1 of 2017 (DST bits as in winter).
TLEAP = W.WwvbTime(minute=59, hour=23, day=366, year=16, dut1=-4, lyi=True, lsw=True)
TNEXT = W.WwvbTime(minute=0, hour=0, day=1, year=17, dut1=6)
WILD = W.WwvbTime(minute=47, hour=19, day=299, year=99, dut1=9,
                  lsw=True, dst57=True, dst58=True)


def setup(backend, board):
    """The generator alone on thread 0, the pin recorded."""
    if backend.name == "model":
        bench = backend.bench(features=("FIFO", "SETPD"), imem_words=IMEM)
    else:
        bench = backend.bench()
    rec = bench.add(W.EdgeRecorder("OUT0"))
    loom = backend.loom(bench, isa=ISA)
    loom.load(assemble_file(FIRMWARE / "wwvb_gen.loom", isa=ISA, strict=True).words)
    loom.write_csr(0, "TICK_INT", board.tick)
    loom.write_csr(0, "TICK_FRAC", 0)
    loom.run([0])
    return bench, loom, rec


def run_ms(bench, board, ms):
    end = bench.cycle + board.cycles(ms)
    bench.run_until(lambda: bench.cycle >= end, end - bench.cycle + 1, every=256)


def send(bench, loom, board, minutes):
    """Queue one or two ``[(time, leap)]`` at once (INQ holds the second
    while the first goes out) and run to 2 s past the last second 59."""
    assert len(minutes) <= 2
    for m in minutes:
        loom.push(0, W.host_words(*m))
    run_ms(bench, board, 1_000 + sum(60_000 + 1_000 * leap for _, leap in minutes) + 2_000)


def expected(minutes):
    """The symbols from the first rise: the start's marker, then each minute
    from its frame reference (second 0)."""
    out = [W.MARK]
    for t, leap in minutes:
        out += W.encode(t, leap)
    return out


def check(rec, board, minutes):
    want = expected(minutes)
    assert W.check_timing(rec.edges, board.hz, want) == []
    got = [W.classify(w) for _, w in W.edges_symbols(rec.edges, board.hz)]
    assert got == want
    assert W.decode_symbols(got) == list(minutes)


# ------------------------------------------------------------ model only
def test_wwvb_model_example_frame():
    """The model against the source's example frame [WP]: markers at 0, 9,
    19, 29, 39, 49, 59; minute 30 (seconds 2 and 3, the 20 and the 10), hour
    07, day 066, DUT1 minus (only second 37 of 36..38) 0.3
    (seconds 42 and 43), year 08 (second 50), leap year (55); decoded back."""
    sym = W.encode(EXAMPLE)
    assert [s for s in range(60) if sym[s] == W.MARK] == list(W.MARKERS)
    ones = [s for s in range(60) if sym[s] == W.ONE]
    assert ones == [2, 3, 16, 17, 18, 26, 27, 31, 32, 37, 42, 43, 50, 55]
    assert W.decode(sym) == (EXAMPLE, "")
    assert W.host_words(EXAMPLE) == [0x0730, 0x066, 0x308, 0b11000]


def test_wwvb_gen_example_minute(backend):
    """The example frame from the source: the start's marker, then the
    frame reference and seconds 1..59, every edge exact, decoded back."""
    bench, loom, rec = setup(backend, SCALED)
    send(bench, loom, SCALED, [(EXAMPLE, False)])
    check(rec, SCALED, [(EXAMPLE, False)])
    assert loom.badop() == 0


def test_wwvb_gen_leap_second_and_next(backend):
    """A minute with a leap second (markers at 59, 60 and 0: 61 seconds),
    then the next minute on the grid with no gap; DUT1 sign both ways."""
    bench, loom, rec = setup(backend, SCALED)
    send(bench, loom, SCALED, [(TLEAP, True), (TNEXT, False)])
    check(rec, SCALED, [(TLEAP, True), (TNEXT, False)])


@model_only("two minutes, 0.25 M clocks; the leap scenario runs two minutes on the RTL")
def test_wwvb_gen_two_minutes(backend):
    """23:59 on day 365 of 2026, then 00:00 on day 1 of 2027, back to back."""
    bench, loom, rec = setup(backend, SCALED)
    send(bench, loom, SCALED, [(T1, False), (T2, False)])
    check(rec, SCALED, [(T1, False), (T2, False)])


@model_only("an outage and a restart, 0.27 M clocks")
def test_wwvb_gen_outage_and_restart(backend):
    """No next minute by second 59's fall: the line stays at full power
    (no pulse at all) until the words come, then two markers and the
    minute."""
    bench, loom, rec = setup(backend, SCALED)
    send(bench, loom, SCALED, [(T1, False)])
    run_ms(bench, SCALED, 3_000)
    first = len(rec.edges)
    assert first == 2 * 61
    loom.push(0, W.host_words(T2))
    pushed = bench.cycle
    run_ms(bench, SCALED, 63_000)
    rest = rec.edges[first:]
    assert rest[0][0] - pushed <= SCALED.cycles(202)
    assert W.check_timing(rest, SCALED.hz, expected([(T2, False)])) == []


@model_only("real seconds: 0.5 M clocks at 8 kHz")
def test_wwvb_gen_real_seconds(backend):
    """The same program at a 1 ms tick in real time (8 kHz board, TICK_INT
    8): one minute with every flag and the largest digits, exact."""
    bench, loom, rec = setup(backend, REAL)
    send(bench, loom, REAL, [(WILD, False)])
    check(rec, REAL, [(WILD, False)])
