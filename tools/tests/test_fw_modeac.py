"""L3 for SSR Mode A/C at baseband, on the model and the RTL.

``firmware/modeac_xpdr.loom`` (thread 0; RX = IN0 interrogation, TX = OUT2
reply) is a transponder; ``firmware/modeac_rx.loom`` (thread 1; RX = IN1)
decodes replies. The reference is ``tools.protomodels.modeac``, written
from the Honeywell KT 76C installation manual's Table 1-1, Wikipedia's
ATCRBS and Gillham code articles and dump1090 (``mode_ac.c``,
``demod_2400.c``); every expected time and window here comes from those
through the model's cited constants, never from what the model or the
RTL did.

Clock and rate. Every scenario runs at the signed-off 45.45 MHz clock and
at the real rate (no scaled time base): the transponder's tick is 1.45 us
/ 6, TICK_INT 10 and TICK_FRAC 252 (10.984 clocks); the receiver's is
1.45 us / 12, TICK_INT 5 and TICK_FRAC 126 (5.492 clocks). An
interrogation and its reply take about 47 us (Mode C), 2.1 k clocks.

RTL budget, stated: five scenarios run there (Mode A with SPI, Mode C
with a Gillham altitude, P2 suppression, the receiver on a 7500 reply,
and the loopback of both programs): 0.84, 0.85, 0.84, 0.50 and 1.27 ms
simulated (4.30 ms in all, 51 s of Icarus), most
of it the host's image load. The sweeps (spacings, widths, phases,
tolerances, altitudes, suppression time, a code change) are model only,
each with its reason. The PHY-GL-SDF candidate is
``test_modeac_xpdr_answers_mode_a_with_spi``.

Every body here is named ``test_modeac_*``: test/test_fw.py collects the
bodies of all modules into one namespace.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import modeac as M
from tools.tests.fw_backend import MODEL, model_only

ISA = load()
XPDR = REPO / "firmware" / "modeac_xpdr.loom"
RX = REPO / "firmware" / "modeac_rx.loom"
CLOCK = 1e9 / 22                    # 45.45 MHz, the signed-off clock
TICK_INT, TICK_FRAC = 10, 252       # transponder: 10.984 clocks, 1.45 us / 6
RX_TICK_INT, RX_TICK_FRAC = 5, 126  # receiver: 5.492 clocks, 1.45 us / 12
XPDR_WORDS = 122
MODE_C = 0x4000                     # host word: a Mode C code
SPI = 0x8000                        # host word: SPI (Mode A only)
X_BIT = 0x1000                      # host word: the X pulse
SUPPRESSED = 0x2000                 # report: P2 suppressed an interrogation


def us(clocks):
    return clocks / CLOCK * 1e6


def bench_for(backend):
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD", "DMEM", "BE"),
                             imem_words=512)
    return backend.bench()


def start_xpdr(backend, words=()):
    """The transponder running with the host's code words taken."""
    bench = bench_for(backend)
    player = bench.add(M.Player("IN0"))
    log = bench.add(M.EdgeLog("OUT2"))
    loom = backend.loom(bench, isa=ISA)
    loom.load(assemble_file(XPDR, isa=ISA, strict=True))
    loom.write_csr(0, "TICK_INT", TICK_INT)
    loom.write_csr(0, "TICK_FRAC", TICK_FRAC)
    if words:
        loom.push(0, list(words))
    loom.run(0)
    bench.step(800)                         # the words are taken and permuted
    return bench, player, log, loom


def interrogate(bench, player, pulses, after=200):
    """Queue ``pulses`` from ``after`` clocks on; give the cycle of each
    rising edge (the pad changes at that cycle)."""
    player.t = max(player.t, bench.cycle) + after
    n = len(player.edges)
    player.play(pulses, CLOCK)
    return [c for c, v in player.edges[n:] if v]


def check_reply(pulses, p3, want_positions):
    """The reply ``pulses`` ((rise, width) clocks) against [KT76C]: F1
    3.0 +-0.5 us after P3's rise, every pulse 0.45 +-0.10 us, every
    position within +-0.10 us of its slot from F1 (SPI from F2), and the
    positions the code asks for. Gives the F1 delay in us."""
    assert pulses, "no reply"
    f1 = pulses[0][0]
    delay = us(f1 - p3)
    lo, hi = M.REPLY_DELAY_US
    assert lo <= delay <= hi, delay
    slot = {round(us(r - f1) / M.SLOT_US): r for r, _ in pulses}
    assert sorted(slot) == want_positions
    for rise, width in pulses:
        assert abs(us(width) - M.PULSE_US) <= M.PULSE_TOL_US, us(width)
    for k, rise in slot.items():
        ref, n = (slot[M.F2_POS], k - M.F2_POS) if k == M.SPI_POS else (f1, k)
        off = us(rise - ref) - n * M.SLOT_US
        assert abs(off) <= M.POS_TOL_US, (k, off)
    return delay


def test_modeac_xpdr_assembles_strict_with_no_diagnostic():
    """L2-DEADLINE: clean under --strict at the 10-clock tick; 125 words,
    all in thread 0's quarter."""
    prog = assemble_file(XPDR, isa=ISA, strict=True)
    assert prog.diagnostics == [] and list(prog.threads) == [0]
    rep = prog.deadlines[0]
    assert rep.period == 10 and rep.pairs and not rep.infeasible
    assert not rep.unbounded
    assert len(prog.words) == XPDR_WORDS
    assert all(0 <= a < 0x80 for a in prog.words)


def test_modeac_model_matches_the_sources():
    """Gillham rows of [WIKI-GILLHAM] through the [DUMP1090] decoder and
    back; the reply positions of [KT76C] Table 1-1; the decoder reads a
    reply built from them."""
    rows = {-1000: 0o0020, -900: 0o0030, 0: 0o0620, 100: 0o0630,
            500: 0o0220, 1000: 0o0320}      # octal = the table's bits, ABCD
    for feet, code in rows.items():
        assert M.gillham_to_altitude(code) == feet
        assert M.altitude_to_gillham(feet) == code
    assert M.gillham_to_altitude(0o0000) is None
    kt76c = {"C1": 1.45, "A1": 2.90, "C2": 4.35, "A2": 5.8, "C4": 7.25,
             "A4": 8.70, "B1": 11.60, "D1": 13.05, "B2": 14.50,
             "D2": 15.95, "B4": 17.40, "D4": 18.85}
    for i, name in enumerate(M.ORDER, start=1):
        if name != "X":
            assert abs(i * M.SLOT_US - kt76c[name]) < 1e-9
    assert abs(M.F2_POS * M.SLOT_US - 20.30) < 1e-9
    assert abs(M.SPI_POS * M.SLOT_US - 24.65) < 1e-9
    d = M.decode_pulses([p * M.SLOT_US for p in M.positions(0o7500, 1, True)])
    assert d == {"code": 0o7500, "x": 1, "spi": 1}


# ------------------------------------------------------------ transponder
def answer(backend, words, pulses, settle=3000):
    """Interrogate once; give (reply pulses, P3 rise cycle, reports)."""
    bench, player, log, loom = start_xpdr(backend, words)
    rises = interrogate(bench, player, pulses)
    bench.step(player.t + settle - bench.cycle)
    return log.pulses(), rises[-1], loom.pop_available(0)


SQUAWK = 0o7500
ALT_FT = 35000


def test_modeac_xpdr_answers_mode_a_with_spi(backend):
    """Squawk 7500 with SPI (ident), a Mode A interrogation (P1, P3 at
    8.0 us, 0.8 us pulses, no P2): F1, the code pulses, F2 and SPI at
    their [KT76C] positions and widths, 3.0 +-0.5 us after P3; the report
    is the host's word."""
    word = SPI | SQUAWK
    got, p3, rep = answer(backend, [word], M.interrogation_pulses("A"))
    check_reply(got, p3, M.positions(SQUAWK, spi=True))
    assert rep == [word]


def test_modeac_xpdr_answers_mode_c_with_gillham(backend):
    """35000 ft as its Gillham code, a Mode C interrogation (P3 at 21 us):
    the code's pulses, no SPI (bit 15 of a Mode C word is ignored and not
    reported), the report is the word with bit 15 clear."""
    code = M.altitude_to_gillham(ALT_FT)
    words = [SPI | SQUAWK, SPI | MODE_C | code]
    got, p3, rep = answer(backend, words, M.interrogation_pulses("C"))
    check_reply(got, p3, M.positions(code))
    assert rep == [MODE_C | code]
    assert M.gillham_to_altitude(code) == ALT_FT


def test_modeac_xpdr_is_suppressed_by_p2(backend):
    """P1 and a P2 at 2.0 us as strong as P1 (so the detector passes it),
    then P3 at 8.0 us: no reply, the report 0x2000."""
    got, p3, rep = answer(backend, [SQUAWK], M.interrogation_pulses("A", p2=True))
    assert got == [] and rep == [SUPPRESSED]


@model_only("spacing sweep: the nominal spacings run on the RTL")
@pytest.mark.parametrize("mode,off", [("A", -0.2), ("A", 0.2),
                                      ("C", -0.2), ("C", 0.2)])
def test_modeac_xpdr_answers_within_0_2_us(backend, mode, off):
    """[KT76C] p. 1-5: P1 to P3 within +-0.2 us of nominal is answered."""
    sp = M.P3_AFTER_P1_US[mode] + off
    word = MODE_C if mode == "C" else SQUAWK
    got, p3, rep = answer(backend, [word], M.interrogation_pulses(spacing_us=sp))
    check_reply(got, p3, M.positions(word & 0xFFF))
    assert rep == [word] and M.transponder_answers(sp) == mode


@model_only("spacing sweep: the nominal spacings run on the RTL")
@pytest.mark.parametrize("sp", [7.0, 9.0, 20.0, 22.0, 5.0, 14.0])
def test_modeac_xpdr_ignores_a_wrong_spacing(backend, sp):
    """[KT76C] p. 1-5: 1.0 us or more off nominal is not answered (7.0,
    9.0, 20.0, 22.0); also Mode 2's 5 us ([WIKI-ATCRBS]) and 14 us."""
    got, p3, rep = answer(backend, [SQUAWK], M.interrogation_pulses(spacing_us=sp))
    assert got == [] and rep == [] and M.transponder_answers(sp) is None


@model_only("pulse-width corners: the nominal 0.8 us runs on the RTL")
@pytest.mark.parametrize("width", [0.7, 0.9])
def test_modeac_xpdr_accepts_0_7_to_0_9_us_pulses(backend, width):
    """[KT76C] p. 1-5: P1 and P3 of 0.7 to 0.9 us are accepted."""
    got, p3, rep = answer(backend, [SQUAWK],
                          M.interrogation_pulses("A", width_us=width))
    check_reply(got, p3, M.positions(SQUAWK))


@model_only("phase sweep: the RTL runs one phase per scenario")
def test_modeac_xpdr_reply_delay_jitter_over_phases(backend):
    """The interrogation moved by 0..10 clocks (one tick): F1 always 3.0
    +-0.5 us after P3 and the spread of delays within the +-0.10 us
    jitter of [KT76C] p. 1-4 (0.20 us end to end)."""
    delays = []
    for phase in range(11):
        bench, player, log, loom = start_xpdr(backend, [SQUAWK])
        rises = interrogate(bench, player, M.interrogation_pulses("A"),
                            after=200 + phase)
        bench.step(player.t + 3000 - bench.cycle)
        delays.append(check_reply(log.pulses(), rises[-1], M.positions(SQUAWK)))
    assert max(delays) - min(delays) <= 2 * M.JITTER_US, delays


@model_only("suppression timing: the P2 case runs on the RTL")
def test_modeac_xpdr_suppression_lasts_25_to_45_us(backend):
    """After a P2-suppressed interrogation, a good Mode A interrogation
    whose P1 is 20 us after the suppressing P1 is not answered, one at
    50 us is ([WIKI-ATCRBS] quoting TSO C74c: 35 +-10 us)."""
    for gap, answered in ((20.0, False), (50.0, True)):
        bench, player, log, loom = start_xpdr(backend, [SQUAWK])
        first = interrogate(bench, player, M.interrogation_pulses("A", p2=True))
        p1 = first[0]
        player.t = p1 + round(gap * 1e-6 * CLOCK)
        rises = interrogate(bench, player, M.interrogation_pulses("A", lead_us=0),
                            after=0)
        bench.step(player.t + 3000 - bench.cycle)
        if answered:
            check_reply(log.pulses(), rises[-1], M.positions(SQUAWK))
        else:
            assert log.pulses() == []
        assert loom.pop_available(0) == [SUPPRESSED] + ([SQUAWK] if answered else [])


@model_only("a code change and the X pulse: the reply path runs on the RTL")
def test_modeac_xpdr_takes_a_new_code_and_the_x_pulse(backend):
    """Two Mode A interrogations: the first answered with 1200, then the
    host pushes 7700 with X; the second reply carries 7700 and the X
    pulse at position 7."""
    bench, player, log, loom = start_xpdr(backend, [0o1200])
    r1 = interrogate(bench, player, M.interrogation_pulses("A"))
    bench.step(player.t + 3000 - bench.cycle)
    check_reply(log.pulses(), r1[-1], M.positions(0o1200))
    loom.push(0, [X_BIT | 0o7700])
    bench.step(3500)                    # the hunt looks at INQ every 62 us
    n = len(log.pulses())
    r2 = interrogate(bench, player, M.interrogation_pulses("A"))
    bench.step(player.t + 3000 - bench.cycle)
    check_reply(log.pulses()[n:], r2[-1], M.positions(0o7700, x=1))
    assert loom.pop_available(0) == [0o1200, X_BIT | 0o7700]


# --------------------------------------------------------------- receiver
RX_WORDS = 64


def rx_report(code, x=0, spi=False, quiet_bad=False):
    """The receiver's report (its header): bit 15 SPI, bit 13 a pulse in
    position 15 or 16, bit 12 X, bits 11:0 the code ABCD."""
    return spi << 15 | quiet_bad << 13 | x << 12 | code


def test_modeac_rx_assembles_strict_with_no_diagnostic():
    """L2-DEADLINE: clean under --strict at the 5-clock tick; 64 words in
    thread 1's quarter; the transponder and the receiver fit together."""
    prog = assemble_file(RX, isa=ISA, strict=True)
    assert prog.diagnostics == [] and list(prog.threads) == [1]
    rep = prog.deadlines[1]
    assert rep.period == 5 and rep.pairs and not rep.infeasible
    assert not rep.unbounded
    assert len(prog.words) == RX_WORDS
    assert all(0x80 <= a < 0x100 for a in prog.words)


def start_rx(backend):
    bench = bench_for(backend)
    player = bench.add(M.Player("IN1"))
    loom = backend.loom(bench, isa=ISA)
    loom.load(assemble_file(RX, isa=ISA, strict=True))
    loom.write_csr(1, "TICK_INT", RX_TICK_INT)
    loom.write_csr(1, "TICK_FRAC", RX_TICK_FRAC)
    loom.run(1)
    bench.step(100)
    return bench, player, loom


def rx(backend, pulses):
    bench, player, loom = start_rx(backend)
    interrogate(bench, player, pulses)
    bench.step(player.t + 1500 - bench.cycle)
    return loom.pop_available(1)


def test_modeac_rx_decodes_7500_with_spi(backend):
    """A reply of squawk 7500 with SPI at [KT76C]'s nominal positions and
    0.45 us widths: one report, the code and the SPI bit."""
    assert rx(backend, M.reply_pulses(SQUAWK, spi=True)) == \
        [rx_report(SQUAWK, spi=True)]


@model_only("decoder corners: the nominal reply runs on the RTL")
@pytest.mark.parametrize("code,x", [(0o0000, 0), (0o7777, 1), (0o1234, 0),
                                    (0o4321, 1)])
def test_modeac_rx_decodes_every_position(backend, code, x):
    """Every code position alone and together, and the X pulse."""
    assert rx(backend, M.reply_pulses(code, x)) == [rx_report(code, x)]


@model_only("decoder tolerance: the nominal reply runs on the RTL")
@pytest.mark.parametrize("width,shift", [(0.35, 0.1), (0.35, -0.1), (0.55, 0.0),
                                         (0.45, 0.1), (0.45, -0.1)])
def test_modeac_rx_within_kt76c_tolerances(backend, width, shift):
    """Pulses 0.45 +-0.10 us wide, and every pulse after F1 moved by
    +-0.10 us ([KT76C] p. 1-3 and 1-4): the same report."""
    pulses = M.reply_pulses(0o7777, spi=True, width_us=width)
    if shift:
        lead, f1 = pulses[0], pulses[1]
        rest = pulses[2:]
        gap = rest[0][1] + shift
        pulses = [lead, f1, (0, gap)] + rest[1:]
    assert rx(backend, pulses) == [rx_report(0o7777, spi=True)]


@model_only("not-a-reply paths")
def test_modeac_rx_ignores_pulses_without_f2(backend):
    """Pulses with no F2 at 20.3 us (a lone pulse; a train cut after D4)
    give no report; a pulse in position 15 sets bit 13."""
    assert rx(backend, [(0, 2.0), (1, 0.45)]) == []
    cut = M.reply_pulses(0o7777)[:-2]
    assert rx(backend, cut) == []
    bad = M.reply_pulses(0o1200) + [(0, 1.45 - 0.45), (1, 0.45)]
    assert rx(backend, bad) == [rx_report(0o1200, quiet_bad=True)]


@model_only("altitudes: the loopback runs one on the RTL")
@pytest.mark.parametrize("feet", [-1000, 0, 100, 500, 1000, 12300, 62700,
                                  126700])
def test_modeac_rx_altitude_through_gillham(backend, feet):
    """A Mode C reply of each altitude's Gillham code: the report's code,
    decoded by the reference (the firmware reports the code; the Gillham
    decoding is the model's), gives the altitude back."""
    code = M.altitude_to_gillham(feet)
    got = rx(backend, M.reply_pulses(code))
    assert got == [rx_report(code)]
    assert M.gillham_to_altitude(got[0] & 0xFFF) == feet


def test_modeac_loopback_mode_c_altitude(backend):
    """Transponder (thread 0) and receiver (thread 1) together, OUT2 wired
    to IN1: a Mode C interrogation, the transponder answers 35000 ft, the
    receiver reports the code and it decodes to 35000 ft."""
    code = M.altitude_to_gillham(ALT_FT)
    bench = bench_for(backend)
    player = bench.add(M.Player("IN0"))
    bench.add(M.Wire("OUT2", "IN1"))
    loom = backend.loom(bench, isa=ISA)
    prog = assemble_file(XPDR, isa=ISA, strict=True)
    loom.load(prog)
    loom.load(assemble_file(RX, isa=ISA, strict=True))
    for t, ti, tf in ((0, TICK_INT, TICK_FRAC), (1, RX_TICK_INT, RX_TICK_FRAC)):
        loom.write_csr(t, "TICK_INT", ti)
        loom.write_csr(t, "TICK_FRAC", tf)
    loom.push(0, [MODE_C | code])
    loom.run([0, 1])
    bench.step(800)
    interrogate(bench, player, M.interrogation_pulses("C"))
    bench.step(player.t + 3000 - bench.cycle)
    assert loom.pop_available(0) == [MODE_C | code]
    got = loom.pop_available(1)
    assert got == [rx_report(code)]
    assert M.gillham_to_altitude(got[0] & 0xFFF) == ALT_FT
