"""L3 for the PT2262 / EV1527 remote-control programs, on the model and the
RTL.

``firmware/pt2262_tx.loom`` (thread 0; TX = OUT0) is the key fob: it sends
a PT2262 word (twelve tri-state pins as pulse pairs, then the sync) or an
EV1527 word (the preamble, then 24 pulse cycles) the given number of times
at the oscillator period the host set; ``firmware/pt2262_rx.loom`` (thread
1; RX = IN1) is the receiver: it finds a sync, takes the oscillator period
from it, reads the 24 pulse cycles, accepts a word when two consecutive
words match (the PT2272's rule) and reports it, as PT2262 tri-state bits
when every pulse pair is a PT2262 bit, else as an EV1527 code. The
reference is ``tools.protomodels.pt2262``, written from the PT2262, PT2272
and RT1527/EV1527 data sheets and rtl_433, and checked there against a
word captured from a real PT2262 remote and one from a real EV1527 remote
(rtl_433_tests), which the receiver decodes here.

Expected values come from the data sheets (through the model's cited
constants) and from SEMANTICS, never from what the model or the RTL did.

Clock and time scale. Every scenario counts clocks of the signed-off
45.45 MHz clock. The transmitter's tick is alpha, set by the host; the
receiver's tick is its time base for measuring, also set by the host. At
the captured PT2262 remote's alpha (123.3 us, TICK_INT 5606) a word is
512 alpha, 63 ms, 2.9 M clocks, beyond the RTL budget; so the scenarios
run with alpha = 32 clocks (TX TICK_INT 32) and the receiver's tick 4
clocks, a time base 175 times faster, stated here and in the README: the
programs' logic is the same at any alpha. One model scenario
(``test_pt2262_tx_real_alpha``) runs at the captured remote's alpha and
checks every pulse in real microseconds, and the receiver decodes the
captured words at a real-rate tick on the model.

RTL budget, stated: four scenarios run there (tx PT2262 word, rx of the
captured EV1527 word, a corrupted word, tx and rx together); the rest are
model only, each with its reason. The PHY-GL-SDF candidate is
``test_pt2262_rx_decodes_the_captured_ev1527_word``.

Every body here is named ``test_pt2262_*``: test/test_fw.py collects the
bodies of all modules into one namespace.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import pt2262 as P
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
TX_SRC = FIRMWARE / "pt2262_tx.loom"
RX_SRC = FIRMWARE / "pt2262_rx.loom"
CLOCK = 1e9 / 22                    # 45.45 MHz, the signed-off clock
ALPHA = 32                          # scaled alpha, clocks (TX TICK_INT)
RX_TICK = 4                         # scaled receiver tick, clocks
REAL_ALPHA = 5606                   # the captured PT2262 remote: 123.33 us
REAL_RX_TICK = 455                  # 10.01 us
CLK_US = 1e6 / CLOCK
ALPHA_US = ALPHA * CLK_US           # 0.704 us on the scaled base
TX_WORDS, RX_WORDS = 86, 161       # words, the receiver's 8 data words included
RX_SPILL = 64                       # receiver words in thread 2's quarter

PT_CAP = "PT2262/01/gfile001"
EV_CAP = "EV1527-Universal-Remote/g018"
#: The captured words as the model decodes them (its own test checks them
#: against rtl_433's .json): the PT2262 remote's A0 floating, A1 high, the
#: rest floating; the EV1527 remote's 24 cycles.
PT_TRITS = "f1ffffffffff"
EV_PULSES = [int(c) for c in "011011110011110010110001"]


def bench_for(backend):
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD", "DMEM"), imem_words=512)
    return backend.bench()


def test_pt2262_programs_assemble_strict_with_no_diagnostic():
    """L2-DEADLINE: both programs clean under --strict, the transmitter's
    every pair proved at the .tick of 32 clocks with no late staged edge,
    nothing unbounded on a timed path. The transmitter is in thread 0's
    quarter; the receiver in thread 1's, with its report code spilled into
    thread 2's (0x100..), so the pair runs on threads 0 and 1 and leaves
    thread 3's quarter free."""
    tx = assemble_file(TX_SRC, isa=ISA, strict=True)
    rx = assemble_file(RX_SRC, isa=ISA, strict=True)
    for prog, thread, words in ((tx, 0, TX_WORDS), (rx, 1, RX_WORDS)):
        assert prog.diagnostics == [] and list(prog.threads) == [thread]
        rep = prog.deadlines[thread]
        assert not rep.infeasible and not rep.unbounded
        assert len(prog.words) == words
    assert all(a < 128 for a in tx.words)
    assert all(128 <= a < 128 + 128 + RX_SPILL for a in rx.words)
    assert len([a for a in rx.words if a >= 256]) == RX_SPILL
    rep = tx.deadlines[0]
    assert rep.period == ALPHA and rep.pairs and rep.worst_slack >= 5


def test_pt2262_model_matches_the_sources():
    """The model against its sources: each captured word, repeated as the
    remote repeats it, decodes to one accepted word, and rtl_433's own
    readings of it ([RTL433] generic_remote.c, smoke_gs558.c) give the
    .json's fields; the model's own waveform of the same code decodes back;
    a word is 512 alpha ([PT2262] p4-5), the PT2262 sync 4:124."""
    got = P.decode(P.capture_pulses(PT_CAP, 4))
    assert [g["trits"] for g in got] == [PT_TRITS]
    assert P.rtl433_generic(got[0]["pulses"]) == P.CAPTURES[PT_CAP]["json"]
    assert abs(got[0]["s_us"] / 128 - 123.3) < 0.2          # alpha
    got = P.decode(P.capture_pulses(EV_CAP, 3))
    assert [g["pulses"] for g in got] == [EV_PULSES]
    assert got[0]["fmt"] == P.EV1527 and got[0]["trits"] is None
    assert P.gs558_code(EV_PULSES) == P.CAPTURES[EV_CAP]["json"]["code"]
    pt = P.pulses_of_trits(PT_TRITS)
    assert sum(a for _, a in P.word_alpha(pt, P.PT2262)) == P.WORD == 512
    assert P.decode(P.burst(pt, P.PT2262, 4, 123.3))[0]["trits"] == PT_TRITS
    assert P.decode(P.burst(EV_PULSES, P.EV1527, 2, 86.0))[0]["pulses"] == EV_PULSES


# ------------------------------------------------------------ transmitter
def start_tx(backend, tick=ALPHA, extra=(), with_rx=False, rx_tick=RX_TICK):
    bench = bench_for(backend)
    log = bench.add(P.EdgeLog("OUT0"))
    for m in extra:
        bench.add(m)
    loom = backend.loom(bench, isa=ISA)
    loom.load(assemble_file(TX_SRC, isa=ISA, strict=True))
    loom.write_csr(0, "TICK_INT", tick)
    if with_rx:
        loom.load(assemble_file(RX_SRC, isa=ISA, strict=True))
        loom.write_csr(1, "TICK_INT", rx_tick)
        loom.run([0, 1])
    else:
        loom.run(0)
    return bench, log, loom


def run_out(bench, log, want, clocks_per_us):
    """Run until every pulse of ``want`` has started and the last is over;
    the pin's pulses in us."""
    total = sum(us for _, us in want)
    assert bench.run_until(lambda: len(log.edges) >= len(want),
                           int(total * clocks_per_us * 1.05) + 2000, every=256)
    bench.step(int(want[-1][1] * clocks_per_us) + 64)
    return P.pulses_of_edges(log.edges, clocks_per_us * 1e6, end=bench.cycle)


def test_pt2262_tx_sends_a_pt2262_word(backend):
    """Pins "01f10f01f1f0" ([PT2262] p4: 0 tied low, 1 high, f floating)
    twice: on the pin 48 pulse cycles of 4:12 or 12:4 alpha, each pair the
    pin's ([PT2272] p6), each word ended by the 4:124 sync ([PT2262] p5),
    every pulse to the clock and on the alpha grid; the two words decode to
    the pins (the first word is not, as no sync came before it)."""
    trits = "01f10f01f1f0"
    pt = P.pulses_of_trits(trits)
    bench, log, loom = start_tx(backend)
    want = P.burst(pt, P.PT2262, 2, ALPHA_US)
    loom.push(0, P.tx_command(P.PT2262, 2, pt))
    got = run_out(bench, log, want, 1 / CLK_US)
    assert P.mismatches(got, want, CLK_US / 2) == []
    assert all((b - a) % ALPHA == 0 for (a, _), (b, _) in zip(log.edges, log.edges[1:]))
    assert [g["trits"] for g in P.decode(got + P.burst(pt, P.PT2262, 1, ALPHA_US))] == [trits]


@model_only("an EV1527 word on the transmitter; tx and rx together runs it on the RTL")
def test_pt2262_tx_sends_an_ev1527_word(backend):
    """Code 0x5A3C1, data 0x9 three times ([RT1527] p2): each word the
    4:124 preamble then C0..C19, D0..D3 as 12:4 (a 1) or 4:12 cycles, to
    the clock; the burst ends low after the last cycle, with no preamble
    after it; decoded to the code."""
    ev = P.pulses_of_ev1527(0x5A3C1, 0x9)
    bench, log, loom = start_tx(backend)
    want = P.burst(ev, P.EV1527, 3, ALPHA_US) + [(0, 300 * ALPHA_US)]
    loom.push(0, P.tx_command(P.EV1527, 3, ev))
    got = run_out(bench, log, P.merge(want), 1 / CLK_US)
    assert P.mismatches(got, P.merge(want), CLK_US / 2) == []
    assert len(log.edges) == 2 * 25 * 3
    assert [g["pulses"] for g in P.decode(got)] == [ev]


@model_only("the 0-words rule and two commands; the plain command runs on the RTL")
def test_pt2262_tx_zero_words_is_a_code_frame_then_ev1527(backend):
    """A PT2262 command with 0 words is one code frame of four words
    ([PT2262] p6); then an EV1527 command of 2 words: the pin carries both,
    each pulse to the clock; between them the line is low for the PT2262
    sync, then LEAD (2 alpha) and up to one more alpha to the grid."""
    pt = P.pulses_of_trits("1111ffff0000")
    ev = P.pulses_of_ev1527(0xFFFFF, 0x0)
    bench, log, loom = start_tx(backend)
    one = P.burst(pt, P.PT2262, 4, ALPHA_US)
    want = P.merge(one + P.burst(ev, P.EV1527, 2, ALPHA_US))
    loom.push(0, P.tx_command(P.PT2262, 0, pt))
    loom.push(0, P.tx_command(P.EV1527, 2, ev))
    got = run_out(bench, log, want, 1 / CLK_US)
    k = len(one) - 1
    lo = (P.SYNC_LO + 2) * ALPHA_US
    assert got[k][0] == 0 and lo - CLK_US <= got[k][1] <= lo + ALPHA_US + 64 * CLK_US
    got[k] = want[k]
    assert P.mismatches(got, want, CLK_US / 2) == []


@model_only("real alpha: a word is 2.9 M clocks at 45.45 MHz")
def test_pt2262_tx_real_alpha(backend):
    """At 45.45 MHz with TICK_INT 5606 (alpha 123.33 us, the captured
    remote's 123.3): the captured remote's code, two words; every pulse in
    real us exactly 4, 12 or 124 alpha to the clock ([PT2272] p6-7), and
    inside rtl_433's windows ([RTL433] L84-89: pulses 464 and 1404 us +-200,
    the sync's low beyond the 1800 us reset)."""
    pt = P.pulses_of_trits(PT_TRITS)
    a_us = REAL_ALPHA * CLK_US
    bench, log, loom = start_tx(backend, tick=REAL_ALPHA)
    want = P.burst(pt, P.PT2262, 2, a_us)
    loom.push(0, P.tx_command(P.PT2262, 2, pt))
    got = run_out(bench, log, want, 1 / CLK_US)
    assert P.mismatches(got, want, CLK_US / 2) == []
    highs = [us for lv, us in got if lv == 1]
    lows = [us for lv, us in got[:-1] if lv == 0]
    assert all(abs(h - 464) <= 200 or abs(h - 1404) <= 200 for h in highs)
    assert all(abs(lo - 464) <= 200 or abs(lo - 1404) <= 200 or lo > 1800 for lo in lows)
    assert sorted({round(us / a_us, 3) for _, us in got[:-1]}) == [4, 12, 124]


# --------------------------------------------------------------- receiver
def start_rx(backend, tick=RX_TICK):
    bench = bench_for(backend)
    player = bench.add(P.Player("IN1"))
    loom = backend.loom(bench, isa=ISA)
    loom.load(assemble_file(RX_SRC, isa=ISA, strict=True))
    loom.write_csr(1, "TICK_INT", tick)
    loom.run(1)
    return bench, player, loom


def rx_reports(backend, pulses, count, tick=RX_TICK, hz=CLOCK):
    """Play ``pulses`` (us at ``hz`` clocks a second) into pt2262_rx and
    run to the end of them; then pop ``count`` three-word reports (one
    fits OUTQ, so the program never blocks) and return them with whatever
    else it pushed."""
    assert count == 1
    bench, player, loom = start_rx(backend, tick)
    player.t = bench.cycle + 200            # after the host's loading
    player.play(pulses, hz)
    bench.step(player.t - bench.cycle + 2000)
    got = [loom.pop(1, 3) for _ in range(count)]
    return got, loom.pop_available(1)


def check_report(got, want_rep, tick_us):
    """Format and code exact; the sync period within 2 % (the stamps are
    late by up to two slots and a tick, the header)."""
    want = P.rx_report(want_rep, tick_us)
    assert got[:2] == want[:2]
    assert abs(got[2] - want[2]) <= max(3, want[2] // 50)


def test_pt2262_rx_decodes_the_captured_ev1527_word(backend):
    """The word captured from a real EV1527 key fob ([TESTS]
    EV1527-Universal-Remote/g018, its own pulse widths, 352 and 1056 us,
    lck about 86 us), three times, on a time base 120 times faster (lck
    32.6 clocks, near the scaled alpha of the module docstring): one
    report, format EV1527 (pairs long-short occur), C0..C19 and D0..D3 as captured (rtl_433's GS 558 code 8d3cf6), and a
    sync period of 128 lck."""
    scale = 120.0
    pulses = [(lv, us / scale) for lv, us in P.capture_pulses(EV_CAP, 3)]
    got, rest = rx_reports(backend, pulses, 1)
    rep = dict(fmt=P.EV1527, pulses=EV_PULSES, trits=None,
               s_us=(352 + 10536) / scale)
    check_report(got[0], rep, RX_TICK * CLK_US)
    assert got[0][0] >> 15 == 0 and rest == []


@model_only("real-rate tick; the scaled EV1527 capture runs on the RTL")
def test_pt2262_rx_decodes_the_captured_words_at_the_real_rate(backend):
    """Both captures at their own speed with the receiver's tick at
    10.01 us (TICK_INT 455): the PT2262 remote's four words give one report,
    format PT2262, A1 tied high and the other eleven pins floating
    (rtl_433's "Z1ZZZZZZZZZZ"), sync 128 x 123.3 us; the EV1527 remote's
    three words its code. Each burst is reported once."""
    tick_us = REAL_RX_TICK * CLK_US
    got, rest = rx_reports(backend, P.capture_pulses(PT_CAP, 4), 1, tick=REAL_RX_TICK)
    rep = dict(fmt=P.PT2262, pulses=P.pulses_of_trits(PT_TRITS), trits=PT_TRITS,
               s_us=492 + 15300)
    check_report(got[0], rep, tick_us)
    assert got[0][:2] == [0x8000 | 0x400, 0xBFF] and rest == []
    got, rest = rx_reports(backend, P.capture_pulses(EV_CAP, 3), 1, tick=REAL_RX_TICK)
    check_report(got[0], dict(fmt=P.EV1527, pulses=EV_PULSES, trits=None,
                              s_us=352 + 10536), tick_us)
    assert rest == []


def scaled(pulses, fmt, words, alpha=ALPHA):
    """A burst in us on the scaled base (alpha in clocks)."""
    return P.burst(pulses, fmt, words, alpha * CLK_US)


def test_pt2262_rx_rejects_a_corrupted_word(backend):
    """An EV1527 burst of three words whose middle word has a 1 alpha
    glitch for cycle 7's pulse (below the 2 alpha floor): the first and
    third words are not consecutive, so nothing is accepted; then, after
    a pause, a clean burst of two words is reported once ([PT2272] p8: a
    word is accepted after two consecutive valid words)."""
    ev = P.pulses_of_ev1527(0x0F0F0, 0x6)
    good = P.word_alpha(ev, P.EV1527)
    bad = list(good)
    k = 2 + 2 * 6                               # cycle 7's high, after the preamble
    bad[k], bad[k + 1] = (1, 1), (0, P.CYCLE - 1)
    a_us = ALPHA * CLK_US
    burst1 = [(lv, a * a_us) for lv, a in good + bad + good]
    pulses = P.merge([(0, 100.0)] + burst1 + [(0, 400 * a_us)] + scaled(ev, P.EV1527, 2))
    assert len(P.decode(pulses)) == 1
    got, rest = rx_reports(backend, pulses, 1)
    check_report(got[0], dict(fmt=P.EV1527, pulses=ev, trits=None, s_us=128 * a_us),
                 RX_TICK * CLK_US)
    assert rest == []


@model_only("PT2262 words at other alphas; tx and rx together runs PT2262 on the RTL")
@pytest.mark.parametrize("alpha", [24, 80])
def test_pt2262_rx_takes_any_alpha(backend, alpha):
    """The receiver knows no alpha: PT2262 bursts of four words at alpha 24
    and 80 clocks (0.75 and 2.5 times the scaled 32), the receiver's tick
    unchanged at 4 clocks: each reported once, its pins and its own sync
    period (128 alpha)."""
    trits = "10f0f1101ff0"
    pt = P.pulses_of_trits(trits)
    got, rest = rx_reports(backend, [(0, 100.0)] + scaled(pt, P.PT2262, 4, alpha), 1)
    rep = dict(fmt=P.PT2262, pulses=pt, trits=trits, s_us=128 * alpha * CLK_US)
    check_report(got[0], rep, RX_TICK * CLK_US)
    assert rest == []


@model_only("format edge cases; the plain formats run on the RTL")
def test_pt2262_rx_formats_and_a_broken_last_word(backend):
    """An EV1527 code with no long-short pair is a valid PT2262 word on
    the wire and is reported as PT2262 (the header's rule; rtl_433 prints
    such a code as tri-state too, [RTL433] L49-57); a burst whose last
    word stops after two cycles (as both captures do, the key let go) is
    still reported from its first two words, once."""
    ev = P.pulses_of_ev1527(0b00110111000000001111, 0b0011)
    assert P.trits_of_pulses(ev) == "01f100001101"
    a_us = ALPHA * CLK_US
    tail = [(lv, a * a_us) for lv, a in P.SYNC + P.cycle(0) + P.cycle(1)]
    pulses = P.merge([(0, 100.0)] + scaled(ev, P.EV1527, 2) + tail + [(0, 300 * a_us)])
    got, rest = rx_reports(backend, pulses, 1)
    check_report(got[0], dict(fmt=P.PT2262, pulses=ev, trits="01f100001101",
                              s_us=128 * a_us), RX_TICK * CLK_US)
    assert rest == []


# -------------------------------------------------------------- together
def test_pt2262_tx_and_rx_together(backend):
    """pt2262_tx on thread 0 sends pins "0f1f0f1f0f1f" as three PT2262
    words; OUT0 is wired to IN1, pt2262_rx on thread 1: the first word has
    no sync before it, the next two match: one report, the pins, a sync
    period of 128 alpha."""
    trits = "0f1f0f1f0f1f"
    pt = P.pulses_of_trits(trits)
    wire = P.Wire("OUT0", "IN1")
    bench, log, loom = start_tx(backend, extra=[wire], with_rx=True)
    loom.push(0, P.tx_command(P.PT2262, 3, pt))
    got = loom.pop(1, 3, max_polls=10 ** 6)
    rep = dict(fmt=P.PT2262, pulses=pt, trits=trits, s_us=128 * ALPHA * CLK_US)
    check_report(got, rep, RX_TICK * CLK_US)
    bench.step(200 * ALPHA)
    assert loom.pop_available(1) == []
