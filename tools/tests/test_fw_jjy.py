"""L3 for the JJY time code generator and receiver, on the model and the RTL.

``firmware/jjy_gen.loom`` (thread 0, JJY = OUT0, high at full carrier) takes
the time once from the host and sends minute after minute, counting the time
up itself. The reference is ``tools.protomodels.jjy``: its encoder makes each
minute's 60 symbols from the time (with PA1, PA2 and the call-sign minutes),
``next_minute`` counts the calendar, ``edges_ms`` gives every edge of the
pin, and ``pin_symbols`` / ``decode_run`` read the pin back.

Expected values come from the specification (the model's docstring: NICT's
JJY pages and its two time code figures), never from what the model or the
RTL did: every second rises on the 1000 ms grid and falls exactly 200 ms (a
marker), 500 ms (a 1) or 800 ms (a 0) later, well inside NICT's +-5 ms, the
edges being deadline-latched writes on exact ticks. The call sign's Morse
unit (90 ms) is the program's choice, not NICT's (the model says why).

Time. The program counts 1 ms ticks. At the signed-off 45.45 MHz that is
TICK_INT 45450 and a minute is 2.7 G clocks, more than any simulator here
runs. So the scenarios run on scaled time: TICK_INT 2, a "millisecond" in 2
clocks, a minute in 120 k clocks; the waveform in ticks is the same and the
program never sees the clock. Real seconds at a realistic resolution run on
the model only, on an 8 kHz board (TICK_INT 8, a tick a real millisecond).

Every body here is named ``test_jjy_*``: test/test_fw.py collects the
bodies of all modules into one namespace.
"""

import dataclasses

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import jjy as J
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
IMEM = 512


class Board:
    """``ms`` clocks a millisecond of the signal, ``hz`` clocks a second."""

    def __init__(self, name, tick):
        self.name, self.tick, self.ms, self.hz = name, tick, tick, tick * 1000.0

    def cycles(self, ms):
        return int(round(ms * self.ms))

    def __repr__(self):
        return self.name


SCALED = Board("scaled", 2)                 # 1 "ms" = 2 clocks (any clock)
REAL = Board("8kHz", 8)                     # real seconds, on a slow board

# NICT's two figures [NICT-TC1], [NICT-TC2]: 17:25 and 17:15 JST on day 92
# of 2004 (1 April), a Thursday (4); read off the figures' colours.
EXAMPLE = J.JjyTime(minute=25, hour=17, day=92, year=4, dow=4)
EXAMPLE_CALL = J.JjyTime(minute=15, hour=17, day=92, year=4, dow=4)
FIG1 = ("RGYGGGYGYRGGGYGGYYYRGGGGGYGGYR" "GGYGGGGYGRGGGGGGYGGRYGGGGGGGGR")
FIG2 = ("RGGYGGYGYRGGGYGGYYYRGGGGGYGGYR" "GGYGGGGYGR" + "c" * 9 + "RGGGGGGGGGR")
# The minute before a call sign (it carries the year and day of week).
T14 = J.JjyTime(minute=14, hour=17, day=92, year=4, dow=4, st=0b011101)


def letters(sym):
    return "".join({J.MARK: "R", J.ZERO: "G", J.ONE: "Y", J.CALL: "c"}[s] for s in sym)


def setup(backend, board):
    """The generator alone on thread 0, the pin recorded."""
    if backend.name == "model":
        bench = backend.bench(features=("FIFO", "SETPD"), imem_words=IMEM)
    else:
        bench = backend.bench()
    rec = bench.add(J.EdgeRecorder("OUT0"))
    loom = backend.loom(bench, isa=ISA)
    loom.load(assemble_file(FIRMWARE / "jjy_gen.loom", isa=ISA, strict=True).words)
    loom.write_csr(0, "TICK_INT", board.tick)
    loom.write_csr(0, "TICK_FRAC", 0)
    loom.run([0])
    return bench, loom, rec


def run_ms(bench, board, ms):
    end = bench.cycle + board.cycles(ms)
    bench.run_until(lambda: bench.cycle >= end, end - bench.cycle + 1, every=256)


def counted(t, n):
    """``t`` and the n - 1 minutes after it, by the model's calendar."""
    out = [t]
    while len(out) < n:
        out.append(J.next_minute(out[-1]))
    return out


def want_edges(minutes):
    """The starting P0 (one marker second), then the minutes from M."""
    return [(0.0, 1), (J.WIDTH_MS[J.MARK], 0)] + [
        (ms + J.SECOND_MS, lv) for ms, lv in J.edges_ms(minutes)]


def check(rec, board, minutes):
    """Every edge exact, the symbols those of the minutes, decoded back
    (the recording may run on into the next minute)."""
    end = J.SECOND_MS * (1 + 60 * len(minutes))
    got = [e for e in rec.edges if e[0] < rec.edges[0][0] + end * board.ms]
    assert J.check_edges(got, board.hz, want_edges(minutes)) == []
    sym = J.pin_symbols(rec.edges, board.hz)
    want = [J.MARK] + [s for t in minutes for s in J.encode(t)]
    assert sym[:len(want)] == want
    got = J.decode_run(sym)
    assert [(t.minute, t.hour, t.day) for t in got] == \
        [(t.minute, t.hour, t.day) for t in minutes]
    for g, t in zip(got, minutes):
        if not J.is_call_minute(t):
            assert g == dataclasses.replace(t, st=0)


def check_until(rec, board, minutes, until_ms):
    """The pin up to ``until_ms`` after the starting P0's rise: exactly the
    edges ``want_edges`` lists before that time."""
    want = [e for e in want_edges(minutes) if e[0] < until_ms]
    assert J.check_edges(rec.edges, board.hz, want) == []


# ------------------------------------------------------------ model only
def test_jjy_model_nict_figures():
    """The model against NICT's two figures, second by second: 17:25 and
    17:15 (the call sign minute: seconds 40..48 the call sign, 50..55 ST1..
    ST6 all 0) on day 92 of 2004, PA1 0 (hour 17 has four 1s), PA2 1
    (minutes 25 and 15 have three); decoded back."""
    assert letters(J.encode(EXAMPLE)) == FIG1
    assert letters(J.encode(EXAMPLE_CALL)) == FIG2
    assert J.decode(J.encode(EXAMPLE)) == (EXAMPLE, "")
    assert J.decode(J.encode(EXAMPLE_CALL), 4, 4) == (EXAMPLE_CALL, "")
    assert J.host_words(EXAMPLE) == [0x1725, 0x092, 0x04 | 4 << 10, 0]


def test_jjy_model_parity_and_calendar():
    """A flipped minute bit fails PA2 and a flipped hour bit PA1; the count
    crosses midnight, a leap year's day 366 and 99 to 00."""
    sym = J.encode(EXAMPLE)
    bad = list(sym)
    bad[6] ^= 1                                  # minute 4s: 25 -> 21
    assert J.decode(bad) == (None, "PA2")
    bad = list(sym)
    bad[18] ^= 1                                 # hour 1s
    assert J.decode(bad) == (None, "PA1")
    assert J.next_minute(J.JjyTime(59, 23, 365, 4, 5)) == J.JjyTime(0, 0, 366, 4, 6)
    assert J.next_minute(J.JjyTime(59, 23, 366, 4, 6)) == J.JjyTime(0, 0, 1, 5, 0)
    assert J.next_minute(J.JjyTime(59, 23, 365, 99, 3)) == J.JjyTime(0, 0, 1, 0, 4)
    assert len(J.call_units()) == 100 and J.CALL_UNIT_MS * 100 == 9 * J.SECOND_MS


# ------------------------------------------------------------ generator
def test_jjy_gen_first_minute(backend):
    """The host sets 17:25 on day 92 of 2004 (NICT's figure): P0, then the
    figure's minute second by second with every edge exact, then the next
    M. The gate-level candidate: 61.5 scaled seconds, 123 k clocks."""
    bench, loom, rec = setup(backend, SCALED)
    loom.push(0, J.host_words(EXAMPLE))
    run_ms(bench, SCALED, 61_700)
    check_until(rec, SCALED, counted(EXAMPLE, 2), 61_500)
    assert J.pin_symbols(rec.edges, SCALED.hz)[:61] == [J.MARK] + J.encode(EXAMPLE)
    assert loom.badop() == 0


def test_jjy_gen_call_sign_minute(backend):
    """17:14 from the host with ST1..ST6 = 011101, then 17:15 counted by the
    program: the call-sign minute (Morse "JJY JJY" from 40.0 s in 90 ms
    units, ST bits at 50..55 in place of the day of week and LS)."""
    bench, loom, rec = setup(backend, SCALED)
    loom.push(0, J.host_words(T14))
    run_ms(bench, SCALED, 121_500)
    check(rec, SCALED, counted(T14, 2))


@model_only("three minutes across midnight and a leap year's end: 0.36 M clocks")
def test_jjy_gen_calendar(backend):
    """23:58 on day 366 of 2024 (a leap year: 31 December, a Tuesday), LS1
    and LS2 set: the program counts 23:59, then 00:00 on day 1 of 2025, a
    Wednesday, the LS bits carried."""
    t = J.JjyTime(minute=58, hour=23, day=366, year=24, dow=2, ls1=True, ls2=True)
    bench, loom, rec = setup(backend, SCALED)
    loom.push(0, J.host_words(t))
    run_ms(bench, SCALED, 1_000 + 3 * 60_000 + 500)
    check(rec, SCALED, counted(t, 3))
    assert counted(t, 3)[2] == J.JjyTime(0, 0, 1, 25, 3, True, True)


@model_only("year 99 to 00 on a common year's day 365: two minutes, 0.24 M clocks")
def test_jjy_gen_century(backend):
    """23:59 on day 365 of 2099 (31 December, a Thursday): 00:00 on day 1 of
    "00", a Friday (the two-digit year wraps; see the header's limit)."""
    t = J.JjyTime(minute=59, hour=23, day=365, year=99, dow=4)
    bench, loom, rec = setup(backend, SCALED)
    loom.push(0, J.host_words(t))
    run_ms(bench, SCALED, 1_000 + 2 * 60_000 + 500)
    check(rec, SCALED, counted(t, 2))
    assert counted(t, 2)[1] == J.JjyTime(0, 0, 1, 0, 5)


@model_only("a new time from the host mid-run: three minutes, 0.36 M clocks")
def test_jjy_gen_host_sets_new_time(backend):
    """Four new words queued during a minute replace the count at its P0."""
    a = J.JjyTime(minute=7, hour=9, day=200, year=26, dow=1)
    b = J.JjyTime(minute=44, hour=12, day=31, year=27, dow=3, st=0b100110)
    bench, loom, rec = setup(backend, SCALED)
    loom.push(0, J.host_words(a))
    run_ms(bench, SCALED, 1_000 + 30_000)
    loom.push(0, J.host_words(b))
    run_ms(bench, SCALED, 30_000 + 2 * 60_000 + 500)
    check(rec, SCALED, [a] + counted(b, 2))


@model_only("real seconds: 1 M clocks at 8 kHz")
def test_jjy_gen_real_seconds(backend):
    """The same program at a 1 ms tick in real time (8 kHz board, TICK_INT
    8): the call-sign minute 17:45 and the minute after it, every pulse
    checked against NICT's widths."""
    t = J.JjyTime(minute=45, hour=17, day=359, year=26, dow=5, st=0b111111)
    bench, loom, rec = setup(backend, REAL)
    loom.push(0, J.host_words(t))
    run_ms(bench, REAL, 1_000 + 2 * 60_000 + 500)
    check(rec, REAL, counted(t, 2))


# ------------------------------------------------------------ receiver
RX = 2


def setup_rx(backend, board, loopback=False, **receiver):
    """jjy_rx on thread 2 reading IN0: from a JjySource, or (loopback) from
    jjy_gen on thread 0 through a receiver-module stand-in OUT0 -> IN0."""
    if backend.name == "model":
        bench = backend.bench(features=("FIFO", "SETPD"), imem_words=IMEM)
    else:
        bench = backend.bench()
    if loopback:
        src = bench.add(J.Receiver("OUT0", "IN0", board.ms, **receiver))
    else:
        src = bench.add(J.JjySource("IN0", board.ms))
    loom = backend.loom(bench, isa=ISA)
    words = dict(assemble_file(FIRMWARE / "jjy_rx.loom", isa=ISA, strict=True).words)
    threads = [RX]
    if loopback:
        words.update(assemble_file(FIRMWARE / "jjy_gen.loom", isa=ISA, strict=True).words)
        threads = [0, RX]
    loom.load(words)
    for t in threads:
        loom.write_csr(t, "TICK_INT", board.tick)
        loom.write_csr(t, "TICK_FRAC", 0)
    loom.run(threads)
    return bench, loom, src


def collect(bench, loom, board, ms, step_ms=20_000):
    """Run ``ms`` and read every report as it comes (OUTQ holds one)."""
    got, left = [], ms
    while left > 0:
        run_ms(bench, board, min(step_ms, left))
        left -= step_ms
        got += loom.pop_available(RX)
    return [tuple(got[i:i + 4]) for i in range(0, len(got), 4)]


def rx_words(minutes):
    """What jjy_rx reports for each minute (its header format): a call-sign
    minute repeats the year, LS and day of week of the minute before it and
    sets bit 15 of word 3."""
    out, w2 = [], 0
    for t in minutes:
        h = J.host_words(t)
        if J.is_call_minute(t):
            out.append((h[0], h[1], w2, 0x8000 | h[3]))
        else:
            w2 = h[2]
            out.append((h[0], h[1], h[2], 0))
    return out


def send_symbols(bench, src, sym, stretch_ms=0.0, edges=None):
    """P0, then the symbols (seconds from M), then one second idle, from
    now (the host's image load has moved the clock on) or after the last."""
    run = [J.MARK] + list(sym)
    if edges is None:
        edges = J.edges_sym(run, stretch_ms)
    src.send(edges, (len(run) + 1) * J.SECOND_MS,
             at=max(src.free_at, bench.cycle) + 1000)


def test_jjy_rx_parity_error_and_call_sign(backend):
    """17:14 with PA2 flipped (rejected), then 17:15, the call-sign minute
    (Morse stepped over, ST1..ST6 = 011101 reported, bit 15 set). The year
    and day of week reported with it are the last the receiver read, here
    the rejected minute's: PA1 and PA2 cover only the hour and the minute
    ([NICT]), so the year and day of week of that minute are as good as any."""
    t15 = J.next_minute(T14)
    bad = J.encode(T14)
    bad[J.PA2] ^= 1
    bench, loom, src = setup_rx(backend, SCALED)
    send_symbols(bench, src, bad + J.encode(t15) + [J.MARK])
    got = collect(bench, loom, SCALED, 123_500)
    assert got == [(0x1715, 0x092, J.host_words(T14)[2], 0x8000 | 0b011101)]


@model_only("two minutes from a source, 0.25 M clocks; the RTL runs the parity and call-sign pair")
def test_jjy_rx_nict_minutes(backend):
    """NICT's figure minute 17:25 and the next, 17:26: both reported, in the
    generator's host layout; then the same pair with PA1 flipped in the
    first: only the second is reported."""
    mins = counted(EXAMPLE, 2)
    bench, loom, src = setup_rx(backend, SCALED)
    send_symbols(bench, src, [k for t in mins for k in J.encode(t)] + [J.MARK])
    assert collect(bench, loom, SCALED, 123_500) == rx_words(mins)
    bad = J.encode(mins[0])
    bad[J.PA1] ^= 1
    send_symbols(bench, src, bad + J.encode(mins[1]) + [J.MARK])
    assert collect(bench, loom, SCALED, 123_500) == rx_words(mins)[1:]


@model_only("a lost second and the resync, 0.37 M clocks")
def test_jjy_rx_resync(backend):
    """A minute whose second 20 has no pulse (the pin stays low) is not
    reported; the receiver finds the next P0 and M and reports on."""
    mins = counted(EXAMPLE, 3)
    sym = [k for t in mins for k in J.encode(t)] + [J.MARK]
    edges = [e for e in J.edges_sym([J.MARK] + sym)
             if not 21_000 <= e[0] < 22_000]          # second 20 of the first minute
    bench, loom, src = setup_rx(backend, SCALED)
    send_symbols(bench, src, sym, edges=edges)
    assert collect(bench, loom, SCALED, 183_500) == rx_words(mins)[1:]


@model_only("real seconds: 2 M clocks at 8 kHz")
def test_jjy_rx_real_seconds_tolerance(backend):
    """Real seconds (8 kHz board): every pulse 5 ms longer, then every pulse
    5 ms shorter, NICT's +-5 ms; then 140 ms longer, the receiver's own
    margin (its thresholds are 150 ms from each nominal width)."""
    mins = counted(J.JjyTime(minute=44, hour=23, day=1, year=27, dow=5, st=0b000110), 2)
    sym = [k for t in mins for k in J.encode(t)] + [J.MARK]
    bench, loom, src = setup_rx(backend, REAL)
    for stretch in (5.0, -5.0, 140.0):
        send_symbols(bench, src, sym, stretch)
        assert collect(bench, loom, REAL, 123_500) == rx_words(mins), stretch


@model_only("generator and receiver together, three minutes, 0.37 M clocks")
def test_jjy_loopback(backend):
    """jjy_gen (thread 0) into jjy_rx (thread 2) through a module stand-in
    (3 ms late, pulses 15 ms long): 17:13 set by the host, 17:14 and the
    call-sign minute 17:15 counted by the generator, all reported."""
    t = dataclasses.replace(T14, minute=13)
    bench, loom, src = setup_rx(backend, SCALED, loopback=True, delay_ms=3.0, stretch_ms=15.0)
    loom.push(0, J.host_words(t))
    got = collect(bench, loom, SCALED, 1_000 + 3 * 60_000 + 500)
    assert got == rx_words(counted(t, 3))


def test_jjy_gen_first_seconds(backend):
    """The gate-level candidate, short: the host's 17:25 on day 92 of 2004,
    P0, M and seconds 1..19 (the minute, P1, the hour with PA1's source
    bits, P2), every edge exact: 20.5 scaled seconds, 41 k clocks."""
    bench, loom, rec = setup(backend, SCALED)
    loom.push(0, J.host_words(EXAMPLE))
    run_ms(bench, SCALED, 20_700)
    check_until(rec, SCALED, [EXAMPLE], 20_500)
