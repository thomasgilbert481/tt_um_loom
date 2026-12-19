"""L3 for the Oregon Scientific v2.1 programs, on the model and the RTL.

``firmware/oregon_tx.loom`` (thread 0; TX = OUT0) is a THGR122N-style
temperature and humidity sensor: it builds the message from the host's
words, computes the checksum and sends it twice with every data bit
doubled; ``firmware/oregon_rx.loom`` (thread 1; RX = IN1) decodes messages
from a receiver module's data output. The reference is
``tools.protomodels.oregon``, written from the alyer protocol description
and the rtl_433 decoder, and checked there against a message captured from
a real THGR122N (rtl_433_tests ``thgr122n/01/THGR122N_-550_30_ch1``),
which the receiver decodes here nibble for nibble and the transmitter
sends again.

Expected values come from the sources (through the model's cited
constants) and from SEMANTICS, never from what the model or the RTL did.
The transmitter's edges are latched (SEMANTICS 6.10), so every half is a
whole number of ticks to the clock; each pulse is checked against the
sources' figure within half a tick (30.5 us) plus a clock.

Clock and time scale. Every scenario counts clocks of the signed-off
45.45 MHz clock. The programs take their rate from the host (8 ticks a
488.28 us half). At the real rate, TICK_INT 2774 and TICK_FRAC 83, a half
is 22,195 clocks and a message (two copies and the gap) 19.4 M clocks,
beyond the RTL budget; so the scenarios run on a scaled time base,
TICK_INT 16 (a half of 128 clocks, 173.4 times faster), stated here and in
the README: the program's logic is the same at any tick. Pulse lengths on
the scaled base are converted back to real microseconds by the factor
61.035 us a tick (``EQ_HZ``, the clock that would make 16 clocks 61.035
us). One model scenario runs at the real rate (``test_oregon_tx_real_rate``)
and checks every pulse of a copy in real microseconds.

RTL budget, stated: three scenarios run there (tx message, rx of the
captured frame, tx and rx together); the rest are model only, each with
its reason. The PHY-GL-SDF candidate is
``test_oregon_rx_decodes_the_captured_frame``.

Every body here is named ``test_oregon_*``: test/test_fw.py collects the
bodies of all modules into one namespace.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import oregon as O
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
TX_SRC = FIRMWARE / "oregon_tx.loom"
RX_SRC = FIRMWARE / "oregon_rx.loom"
CLOCK = 1e9 / 22                    # 45.45 MHz, the signed-off clock
TICK_US = O.HALF_US / 8             # 61.035 us
REAL_INT, REAL_FRAC = 2774, 83      # 2774.324 clocks at 45.45 MHz
TICK = 16                           # the scaled tick, clocks
EQ_HZ = TICK / (TICK_US * 1e-6)     # scaled clocks per real second
TOL_US = TICK_US / 2 + 1e6 / EQ_HZ  # half a tick, plus one clock

#: The captured message, decoded by the model from [TESTS] (the model's
#: own test checks it against rtl_433's fields): channel 1, rolling code
#: 0xF8, flags 2, -5.5 C, 30 %, nibble 14 0xA, post-amble 2, B.
CAPTURED = O.nibbles_of_hex("1D2018F2550803A942B")


def bench_for(backend):
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD"), imem_words=512)
    return backend.bench()


def word(n, k):
    """Nibbles k..k+3 of ``n``, the first in bits 3:0."""
    return sum(n[k + i] << 4 * i for i in range(4) if k + i < len(n))


def command(n):
    """The five host words of oregon_tx (its header) for message ``n``."""
    return [word(n, 0), word(n, 4), word(n, 8), word(n[:15], 12),
            n[17] | n[18] << 4]


def report(n, bad_pair=0):
    """The five report words of oregon_rx (its header); bit 12 from the
    sources' checksum rule."""
    bad = not O.checksum_ok(n)
    return [bad_pair << 13 | bad << 12 | n[16] | n[17] << 4 | n[18] << 8,
            word(n, 0), word(n, 4), word(n, 8), word(n, 12)]


def test_oregon_programs_assemble_strict_with_no_diagnostic():
    """L2-DEADLINE: both programs clean under --strict, every pair proved
    at the .tick of 16 clocks, nothing unbounded, no ``.bounded`` and no
    late staged edge; 93 and 92 words, in threads 0 and 1, so they fit
    together."""
    tx = assemble_file(TX_SRC, isa=ISA, strict=True)
    rx = assemble_file(RX_SRC, isa=ISA, strict=True)
    for prog, thread, words in ((tx, 0, 93), (rx, 1, 92)):
        assert prog.diagnostics == [] and list(prog.threads) == [thread]
        rep = prog.deadlines[thread]
        assert rep.period == TICK and rep.pairs and not rep.infeasible
        assert not rep.unbounded and rep.worst_slack >= 5
        assert len(prog.words) == words
        assert all(thread * 128 <= a < thread * 128 + 128 for a in prog.words)


def test_oregon_model_matches_the_sources():
    """The model against its sources: [OS] p13's two THGR122NX messages
    have good checksums (0x53, 0x41); the capture decodes, every pair
    good, to the fields rtl_433 printed for it ([TESTS] .json); the model
    builds the same nineteen nibbles from those fields."""
    for text, cs in (("1D20485C480882835", 0x53), ("1D2016B1091073A14", 0x41)):
        n = O.nibbles_of_hex(text)
        assert O.checksum(n) == cs and O.checksum_ok(n)
    got, good = O.decode(O.capture_pulses())
    assert good and got == CAPTURED and O.checksum_ok(got)
    assert O.fields(got) == O.CAPTURE_FIELDS
    assert O.thgr122n(1, 0xF8, 2, -55, 30, 0xA, (2, 0xB)) == CAPTURED
    assert len(O.halves(O.data_bits(CAPTURED))) == 384


# ------------------------------------------------------------ transmitter
def start_tx(backend, tick=TICK, frac=0, extra=(), with_rx=False):
    bench = bench_for(backend)
    log = bench.add(O.EdgeLog("OUT0"))
    for m in extra:
        bench.add(m)
    loom = backend.loom(bench, isa=ISA)
    loom.load(assemble_file(TX_SRC, isa=ISA, strict=True))
    loom.write_csr(0, "TICK_INT", tick)
    if frac:
        loom.write_csr(0, "TICK_FRAC", frac)
    if with_rx:
        loom.load(assemble_file(RX_SRC, isa=ISA, strict=True))
        loom.write_csr(1, "TICK_INT", tick)
        loom.run([0, 1])
    else:
        loom.run(0)
    return bench, log, loom


def run_out(bench, log, want, hz, tick):
    """Run until every pulse of ``want`` has started and the last is over."""
    assert bench.run_until(lambda: len(log.edges) >= len(want),
                           int(sum(us for _, us in want) * 1e-6 * hz * 1.05),
                           every=256)
    bench.step(int(want[-1][1] * 1e-6 * hz) + 4 * tick)
    return O.pulses_of_edges(log.edges, hz, end=bench.cycle)


def test_oregon_tx_sends_the_captured_message(backend):
    """The captured sensor's fields (id 1D20, channel 1, rolling code 0xF8,
    flags 2, -5.5 C, 30 %, nibble 14 0xA, post-amble 2 B) as host words:
    on the pin, both copies with the gap between them, every half within
    half a tick of 488.28 us ([OS] p1) and a whole number of ticks; each
    copy decodes ([OS] p6-7's method) to the captured nibbles, the
    checksum 0x49 computed by the firmware, every pair good."""
    bench, log, loom = start_tx(backend)
    want = O.message_pulses(CAPTURED, tail_us=4 * O.HALF_US)[1:]
    loom.push(0, command(CAPTURED))
    got = run_out(bench, log, want, EQ_HZ, TICK)
    assert O.mismatches(got, want, TOL_US) == []
    assert all((b - a) % TICK == 0 for (a, _), (b, _) in zip(log.edges, log.edges[1:]))
    quiet = [i for i, (lv, us) in enumerate(got) if lv == 0 and us > 10000]
    assert len(quiet) == 1                          # the gap
    for part in (got[:quiet[0]], got[quiet[0] + 1:-1]):
        assert O.decode([(0, 2000.0)] + part + [(0, 5000.0)]) == (CAPTURED, True)


@model_only("real rate: a copy is 8.5 M clocks at 45.45 MHz")
def test_oregon_tx_real_rate(backend):
    """At 45.45 MHz with TICK_INT 2774, TICK_FRAC 83 (a tick of 61.035
    us): [OS] p13's second message (19.0 C, 37 %) with a post-amble of 0;
    every pulse of the first copy in real microseconds within half a tick
    plus a clock of the sources' halves; the copy decodes."""
    n = O.nibbles_of_hex("1D2016B1091073A14") + [0, 0]
    bench, log, loom = start_tx(backend, tick=REAL_INT, frac=REAL_FRAC)
    want = O.merge(O.frame_pulses(n)[1:] + [(0, 4 * O.HALF_US)])
    loom.push(0, command(n))
    got = run_out(bench, log, want, CLOCK, REAL_INT)
    assert O.mismatches(got, want, TICK_US / 2 + 1e6 / CLOCK) == []
    assert O.decode([(0, 2000.0)] + got[:-1] + [(0, 5000.0)]) == (n, True)


# --------------------------------------------------------------- receiver
def start_rx(backend):
    bench = bench_for(backend)
    player = bench.add(O.Player("IN1"))
    loom = backend.loom(bench, isa=ISA)
    loom.load(assemble_file(RX_SRC, isa=ISA, strict=True))
    loom.write_csr(1, "TICK_INT", TICK)
    loom.run(1)
    return bench, player, loom


def rx_reports(backend, pulses, sizes):
    """Play ``pulses`` (real us, on the scaled base) into oregon_rx; pop
    reports of ``sizes`` words as they come (OUTQ holds four), then
    return them and whatever else it pushed."""
    bench, player, loom = start_rx(backend)
    player.t = bench.cycle + 200            # after the host's loading
    player.play(pulses, EQ_HZ)
    got = [loom.pop(1, k) for k in sizes]
    if player.t > bench.cycle:
        bench.step(player.t - bench.cycle)
    bench.step(40 * TICK)
    return got, loom.pop_available(1)


def test_oregon_rx_decodes_the_captured_frame(backend):
    """The first copy captured from a real THGR122N ([TESTS], its own
    pulse lengths, shortened as a sensor sends them): one report, every
    pair good, the checksum good, the nibbles the model decoded, which
    are rtl_433's id 248, channel 1, -5.5 C and 30 %."""
    got, rest = rx_reports(backend, O.capture_pulses(), [5])
    assert got == [report(CAPTURED)] and rest == []
    assert got[0][0] >> 12 == 0
    n = [w >> 4 * i & 0xF for w in got[0][1:] for i in range(4)]
    assert O.fields(n) == O.CAPTURE_FIELDS


def shortened(n, **kw):
    """Both copies of ``n`` with every RF pulse cut by 93 us ([OS] p2)."""
    return O.message_pulses(n, shorten_us=O.SHORTEN_US, **kw)


@model_only("the sources' example messages; the capture runs on the RTL")
@pytest.mark.parametrize("text", ["1D20485C480882835", "1D2016B1091073A14"])
def test_oregon_rx_decodes_the_sources_examples(backend, text):
    """[OS] p13's two THGR122NX messages (post-amble 0), shortened pulses,
    both copies: two reports, each the message with every flag clear."""
    n = O.nibbles_of_hex(text) + [0, 0]
    got, rest = rx_reports(backend, shortened(n), [5, 5])
    assert got == [report(n), report(n)] and rest == []


@model_only("an error path; the good-message paths run on the RTL")
def test_oregon_rx_flags_a_bad_checksum(backend):
    """The captured message with the checksum's low nibble off by one:
    reported with bit 12 set, bit 13 clear, the nibbles as sent."""
    n = list(CAPTURED)
    n[15] ^= 1
    got, rest = rx_reports(backend, O.frame_pulses(n) + [(0, 5000.0)], [5])
    assert got == [report(n)] and got[0][0] >> 12 == 1 and rest == []


@model_only("an error path; the good-message paths run on the RTL")
def test_oregon_rx_flags_a_pair_not_inverted(backend):
    """Data bit 9 (nibble 2's bit 1, a 1) sent as two equal Manchester bits
    (on, off, on, off: still a mid-bit edge in every window): bit 13 set;
    the bit is taken from the first Manchester bit, a 0, so nibble 2 reads
    0 and the checksum fails too (bit 12)."""
    h = O.halves(O.data_bits(CAPTURED))
    at = 4 * (20 + 9)                       # preamble 16, sync 4, then bit 9
    assert h[at:at + 4] == [0, 1, 1, 0]
    h[at:at + 4] = [1, 0, 1, 0]
    pulses = O.merge([(0, O.HALF_US)] + [(lv, O.HALF_US) for lv in h]
                     + [(0, 5000.0)])
    bad = list(CAPTURED)
    bad[2] = 0
    got, rest = rx_reports(backend, pulses, [5])
    assert got == [report(bad, bad_pair=1)] and got[0][0] >> 12 == 3
    assert rest == []


@model_only("timing tolerance on the model; the RTL runs the nominal rate")
@pytest.mark.parametrize("scale, cut", [(0.91, O.SHORTEN_US), (1.07, O.SHORTEN_US),
                                        (0.82, 0.0), (1.16, 0.0)])
def test_oregon_rx_decodes_off_rate_messages(backend, scale, cut):
    """Halves of 488.28 us times 0.91 and 1.07 with pulses cut by 93 us,
    and 0.82 and 1.16 exact, inside the tolerances the receiver's header
    derives (0.90 to 1.09 and 0.80 to 1.18): both copies decoded."""
    n = O.thgr122n(2, 0x3C, 0, 231, 47, 0, (0, 0))
    pulses = O.message_pulses(n, half_us=O.HALF_US * scale, shorten_us=cut)
    got, rest = rx_reports(backend, pulses, [5, 5])
    assert got == [report(n), report(n)] and rest == []


@model_only("an error path; the good-message paths run on the RTL")
def test_oregon_rx_reports_a_broken_message(backend):
    """A copy cut off after 40 data bits (the line stays low): one word,
    bit 15 set and 40 the bits received, then nothing."""
    h = O.halves(O.data_bits(CAPTURED))[:4 * (20 + 40)]
    pulses = O.merge([(0, O.HALF_US)] + [(lv, O.HALF_US) for lv in h]
                     + [(0, 5000.0)])
    got, rest = rx_reports(backend, pulses, [1])
    assert got == [[0x8000 | 40]] and rest == []


# -------------------------------------------------------------- together
def test_oregon_tx_and_rx_together(backend):
    """oregon_tx on thread 0 sends a message (channel 3, rolling code
    0x85, battery low, -8.4 C, 28 %: [OS] p13's first example); OUT0 is
    wired to IN1, oregon_rx on thread 1: two reports, one per copy, each
    the message the model builds, every flag clear."""
    n = O.thgr122n(3, 0x58, 0xC, -84, 28, 8, (1, 2))
    assert n[:17] == O.nibbles_of_hex("1D20485C480882835")
    wire = O.Wire("OUT0", "IN1")
    bench, log, loom = start_tx(backend, extra=[wire], with_rx=True)
    loom.push(0, command(n))
    assert loom.pop(1, 5) == report(n)
    assert loom.pop(1, 5) == report(n)
    bench.step(8 * 8 * TICK)
    assert loom.pop_available(1) == []
