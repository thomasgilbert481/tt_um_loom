"""L3 for the Nexa / HomeEasy self-learning remote programs, on the model
and the RTL.

``firmware/nexa_tx.loom`` (thread 0; TX = OUT0) is the remote: it sends a
32-bit command from the host's words as sync, pulse-position symbol pairs,
stop pulse and pause, the given number of times, with the dim symbol and
level when asked; ``firmware/nexa_rx.loom`` (thread 1; RX = IN1) decodes
frames from a receiver module's data output. The reference is
``tools.protomodels.nexa``, written from rtl_433's proove.c, nexa.c and
newkaku.c, NexaCtrl and NewRemoteSwitch, and checked there against two
frames captured from real remotes (rtl_433_tests ``newkaku/01/gfile001``
and ``proove/01/gfile002``), which the receiver decodes here and the
transmitter sends again.

Expected values come from the sources (through the model's cited
constants) and from SEMANTICS, never from what the model or the RTL did.
The transmitter's edges are latched (SEMANTICS 6.10), so every pulse and
gap is a whole number of ticks to the clock.

Clock and time scale. Every scenario counts clocks of the signed-off
45.45 MHz clock. The programs take their rate from the host (a tick is
T/2, 130 us, with T = 260 us). At the real rate, TICK_INT 5909 and
TICK_FRAC 23, a frame is 80.21 ms, 3.6 M clocks, beyond the RTL budget for
more than one; so the scenarios run on a scaled time base, TICK_INT 32 (a
tick of 32 clocks, 184.7 times faster), stated here and in the README: the
program's logic is the same at any tick. Lengths on the scaled base are
converted back to real microseconds by the factor 130 us a tick
(``EQ_HZ``, the clock that would make 32 clocks 130 us). One model
scenario runs at the real rate (``test_nexa_tx_real_rate``) and checks
every pulse and gap of a frame in real microseconds.

RTL budget, stated: three scenarios run there (tx command, rx of a
captured frame, tx and rx together); the rest are model only, each with
its reason. The PHY-GL-SDF candidate is ``test_nexa_rx_decodes_the_captured_kaku_frame``.

Every body here is named ``test_nexa_*``: test/test_fw.py collects the
bodies of all modules into one namespace.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import nexa as N
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
TX_SRC = FIRMWARE / "nexa_tx.loom"
RX_SRC = FIRMWARE / "nexa_rx.loom"
CLOCK = 1e9 / 22                    # 45.45 MHz, the signed-off clock
TICK_US = N.T_US / 2                # 130 us
REAL_INT, REAL_FRAC = 5909, 23      # 5909.090 clocks at 45.45 MHz
TICK = 32                           # the scaled tick, clocks
EQ_HZ = TICK / (TICK_US * 1e-6)     # scaled clocks per real second
CLK_US = 1e6 / EQ_HZ                # one clock on the scaled base, in us

KAKU = "newkaku/01/gfile001"
PROOVE = "proove/01/gfile002"
#: The captured KAKU remote's command, as the model decodes it from
#: [TESTS] (its own test checks it against rtl_433's .json): house code
#: 19529034, group 0, on, unit 0.
KAKU_FRAME = N.frame_of(19529034, 0, 1, 0)
PROOVE_FRAME = N.frame_of(55067306, 0, 1, 15)
RX_WORDS = 79


def bench_for(backend):
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD"), imem_words=512)
    return backend.bench()


def command(frame, repeats, dim=False, level=0):
    """The three host words of nexa_tx (its header)."""
    return [repeats | dim << 8 | level << 12, frame >> 16, frame & 0xFFFF]


def test_nexa_programs_assemble_strict_with_no_diagnostic():
    """L2-DEADLINE: both programs clean under --strict, every pair proved
    at the .tick of 32 clocks, nothing unbounded, no ``.bounded`` and no
    late staged edge; in threads 0 and 1, so they fit together."""
    tx = assemble_file(TX_SRC, isa=ISA, strict=True)
    rx = assemble_file(RX_SRC, isa=ISA, strict=True)
    for prog, thread, words in ((tx, 0, 73), (rx, 1, RX_WORDS)):
        assert prog.diagnostics == [] and list(prog.threads) == [thread]
        rep = prog.deadlines[thread]
        assert rep.period == TICK and not rep.infeasible
        assert not rep.unbounded
        assert len(prog.words) == words
        assert all(thread * 128 <= a < thread * 128 + 128 for a in prog.words)
    assert tx.deadlines[0].pairs and tx.deadlines[0].worst_slack >= 12


def test_nexa_model_matches_the_sources():
    """The model against its sources: each capture decodes, every pair
    good, to the fields rtl_433 printed for it ([TESTS] .json, through
    [PROOVE] L76-80 and [KAKU] L51-55), and rtl_433's own slicer windows
    take it; the model's waveform of the same command passes the same
    windows ([PROOVE] L110-115) and decodes back; a frame is 308.5T,
    80.21 ms ([NRS])."""
    for name, frame, fn in ((KAKU, KAKU_FRAME, N.kaku_fields),
                            (PROOVE, PROOVE_FRAME, N.proove_fields)):
        p = N.capture_pulses(name)
        got = N.decode(p)
        assert got == [dict(frame=frame, dim=False, level=None, good=True)]
        assert fn(frame) == {k: N.CAPTURES[name]["json"][k] for k in fn(frame)}
        assert [N.rtl433_proove(r) for r in N.rtl433_rows(p)] == [frame]
        model = N.frame_pulses(frame)
        assert [N.rtl433_proove(r) for r in N.rtl433_rows(model)] == [frame]
        assert N.decode(model)[0]["frame"] == frame
    assert abs(sum(us for _, us in N.frame_pulses(KAKU_FRAME)) - 308.5 * 260) < 1e-6
    dim = N.decode(N.frame_pulses(KAKU_FRAME, True, 9))
    assert dim == [dict(frame=KAKU_FRAME & ~0x10, dim=True, level=9, good=True)]


# ------------------------------------------------------------ transmitter
def start_tx(backend, tick=TICK, frac=0, extra=(), with_rx=False):
    bench = bench_for(backend)
    log = bench.add(N.EdgeLog("OUT0"))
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


def run_out(bench, log, want, hz):
    """Run until every pulse of ``want`` has started and the last (the
    pause) is over."""
    assert bench.run_until(lambda: len(log.edges) >= len(want),
                           int(sum(us for _, us in want) * 1e-6 * hz * 1.05),
                           every=256)
    bench.step(int(want[-1][1] * 1e-6 * hz) + 64)
    return N.pulses_of_edges(log.edges, hz, end=bench.cycle)


def test_nexa_tx_sends_the_captured_command(backend):
    """The captured KAKU remote's command (house code 19529034, on, unit
    0) twice: on the pin, two frames, every pulse and gap exactly the
    model's (T = 260 us: pulse T, gaps T and 5T, sync 10.5T, pause 40T)
    to the clock, on the tick grid; each frame decodes to the command,
    every pair good, and passes rtl_433's windows ([PROOVE] L110-115)."""
    bench, log, loom = start_tx(backend)
    want = N.command_pulses(KAKU_FRAME, 2)
    loom.push(0, command(KAKU_FRAME, 2))
    got = run_out(bench, log, want, EQ_HZ)
    assert N.mismatches(got, want, CLK_US) == []
    assert all((b - a) % TICK == 0 for (a, _), (b, _) in zip(log.edges, log.edges[1:]))
    frames = N.decode([(0, 2000.0)] + got)
    assert frames == [dict(frame=KAKU_FRAME, dim=False, level=None, good=True)] * 2
    rows = N.rtl433_rows([(0, 4000.0)] + got)
    assert [N.rtl433_proove(r) for r in rows] == [KAKU_FRAME] * 2


@model_only("a dim command; the plain command runs on the RTL")
def test_nexa_tx_sends_a_dim_command(backend):
    """A dim command (group 0, unit 3, level 9) once: the on/off bit as
    two short gaps ([NRS] cpp L65-73, [NCTRL] L84-85), then the level
    most significant first: 72 data symbols, the model's waveform to the
    clock, decoded as dim, level 9."""
    frame = N.frame_of(0x2ABCDEF, 0, 1, 3)
    bench, log, loom = start_tx(backend)
    want = N.command_pulses(frame, 1, True, 9)
    loom.push(0, command(frame, 1, dim=True, level=9))
    got = run_out(bench, log, want, EQ_HZ)
    assert N.mismatches(got, want, CLK_US) == []
    assert N.decode([(0, 2000.0)] + got) == [
        dict(frame=frame & ~0x10, dim=True, level=9, good=True)]


@model_only("a group command and the 0-frames rule; the plain command runs on the RTL")
def test_nexa_tx_group_off_and_zero_frames(backend):
    """Group off for house code 1 with 0 frames asked (taken as 1, the
    header's rule), then on for unit 15 once: two frames, the model's
    waveform to the clock, each decoded. Between the two commands the
    line is low for the pause, then the second command's LEAD (2 ticks)
    and up to one more tick to the tick grid, plus the slots that take
    the words (the header)."""
    a, b = N.frame_of(1, 1, 0, 0), N.frame_of(0x3FFFFFF, 0, 1, 15)
    bench, log, loom = start_tx(backend)
    one = N.command_pulses(a, 1)
    want = N.merge(one + N.command_pulses(b, 1))
    loom.push(0, command(a, 0))
    loom.push(0, command(b, 1))
    got = run_out(bench, log, want, EQ_HZ)
    k = len(one) - 1                        # the pause after the first command
    lo = N.PAUSE_T * N.T_US + 2 * TICK_US
    assert got[k][0] == 0 and lo <= got[k][1] <= lo + TICK_US + 64 * CLK_US
    got[k] = want[k]
    assert N.mismatches(got, want, CLK_US) == []
    assert [f["frame"] for f in N.decode([(0, 2000.0)] + got)] == [a, b]


@model_only("real rate: a frame is 3.6 M clocks at 45.45 MHz")
def test_nexa_tx_real_rate(backend):
    """At 45.45 MHz with TICK_INT 5909, TICK_FRAC 23 (a tick of 130 us):
    one frame of the captured Proove command; every pulse and gap in real
    microseconds within half a tick plus a clock of [NRS]'s T multiples,
    and inside rtl_433's windows; the frame decodes."""
    bench, log, loom = start_tx(backend, tick=REAL_INT, frac=REAL_FRAC)
    want = N.command_pulses(PROOVE_FRAME, 1)
    loom.push(0, command(PROOVE_FRAME, 1))
    got = run_out(bench, log, want, CLOCK)
    assert N.mismatches(got, want, TICK_US / 2 + 1e6 / CLOCK) == []
    assert N.mismatches(got, want, 1e6 / CLOCK) == []   # in fact to the clock
    rows = N.rtl433_rows([(0, 4000.0)] + got)
    assert [N.rtl433_proove(r) for r in rows] == [PROOVE_FRAME]


# --------------------------------------------------------------- receiver
def start_rx(backend):
    bench = bench_for(backend)
    player = bench.add(N.Player("IN1"))
    loom = backend.loom(bench, isa=ISA)
    loom.load(assemble_file(RX_SRC, isa=ISA, strict=True))
    loom.write_csr(1, "TICK_INT", TICK)
    loom.run(1)
    return bench, player, loom


def rx_reports(backend, pulses, sizes, hz=EQ_HZ):
    """Play ``pulses`` (real us, on the scaled base) into nexa_rx; pop
    reports of ``sizes`` words as they come (OUTQ holds four), then
    return them and whatever else it pushed."""
    bench, player, loom = start_rx(backend)
    player.t = bench.cycle + 200            # after the host's loading
    player.play(pulses, hz)
    got = [loom.pop(1, k) for k in sizes]
    if player.t > bench.cycle:
        bench.step(player.t - bench.cycle)
    bench.step(40 * TICK)
    return got, loom.pop_available(1)


def report(frame, dim=False, level=None, bad=False):
    """The three report words of nexa_rx (its header)."""
    flags = dim | (level is not None) << 1 | bad << 2 | (level or 0) << 4
    return [flags, frame >> 16, frame & 0xFFFF]


def test_nexa_rx_decodes_the_captured_kaku_frame(backend):
    """The first frame captured from a real KlikAanKlikUit APA3-1500R
    ([TESTS] newkaku/01/gfile001, its own pulse and gap lengths, its own
    pause): one report, every flag clear, house code 19529034, group 0,
    on, unit 0 (rtl_433's .json)."""
    got, rest = rx_reports(backend, N.capture_pulses(KAKU), [3])
    assert got == [report(KAKU_FRAME)] and rest == []
    f = N.fields(got[0][1] << 16 | got[0][2])
    assert f == dict(house=19529034, group=0, on=1, unit=0)


@model_only("a second capture; the first runs on the RTL")
def test_nexa_rx_decodes_the_captured_proove_frames(backend):
    """Three frames captured from a real Proove sensor ([TESTS]
    proove/01/gfile002, 246 us pulses, a 10.3 ms pause): three reports,
    id 55067306, on, unit and channel bits 15 (rtl_433's channel 0, unit
    0 after its inversion, [PROOVE] L79-80)."""
    got, rest = rx_reports(backend, N.capture_pulses(PROOVE, frames=3), [3, 3, 3])
    assert got == [report(PROOVE_FRAME)] * 3 and rest == []
    assert N.proove_fields(got[0][1] << 16 | got[0][2])["unit"] == 0


@model_only("a dim frame; the plain frames run on the RTL")
def test_nexa_rx_decodes_a_dim_frame(backend):
    """A dim command ([NRS] cpp L56-83: group 0, the dim symbol, unit 2,
    level 12): one report, bit 0 and bit 1 set, level 12, the on/off bit
    read as 0."""
    frame = N.frame_of(0x155AA55, 0, 0, 2)
    got, rest = rx_reports(backend, N.command_pulses(frame, 1, True, 12), [3])
    assert got == [report(frame, dim=True, level=12)] and rest == []


@model_only("an error path; the good-frame paths run on the RTL")
def test_nexa_rx_flags_bad_pairs(backend):
    """Bit 3 sent as two long gaps, then (another frame) bit 27 as two long
    gaps (rtl_433 newkaku.c L35's reading of dim): both reported with bit
    2 set, each bad bit read as 1 (its first gap long)."""
    frame = N.frame_of(0, 0, 0, 0)
    out = []
    for k in (3, 27):
        lv = N.frame_pulses(frame)
        at = 3 + 4 * k                      # the bit's first gap (a 0: "SL")
        lv[at] = (0, N.LONG_T * N.T_US)
        out += lv
    got, rest = rx_reports(backend, [(0, 2000.0)] + N.merge(out), [3, 3])
    assert got == [report(1 << 28, bad=True), report(1 << 4, bad=True)]
    assert rest == []


@model_only("an error path; the good-frame paths run on the RTL")
def test_nexa_rx_reports_a_broken_frame(backend):
    """A frame cut after 40 symbols (the line stays low): one word, bit 15
    set and 40 the symbols received, then a good frame decoded."""
    lv = N.frame_pulses(KAKU_FRAME)[:2 + 2 * 40 + 1] + [(0, 20000.0)]
    pulses = N.merge([(0, 2000.0)] + lv + N.frame_pulses(KAKU_FRAME))
    got, rest = rx_reports(backend, pulses, [1, 3])
    assert got == [[0x8000 | 40], report(KAKU_FRAME)] and rest == []


@model_only("timing tolerance on the model; the RTL runs the nominal rate")
@pytest.mark.parametrize("t_us", [200.0, 320.0])
def test_nexa_rx_decodes_off_rate_frames(backend, t_us):
    """T of 200 and 320 us (the sources give 260 to 300; the header's
    windows take 2T, 6T and 11.5T rise to rise for T from about 195 to
    325 us, the sync the narrowest): two frames, both decoded."""
    frame = N.frame_of(0x1234567, 1, 1, 9)
    got, rest = rx_reports(backend, N.command_pulses(frame, 2, t_us=t_us), [3, 3])
    assert got == [report(frame)] * 2 and rest == []


@model_only("a transmitter variant; the nominal frames run on the RTL")
def test_nexa_rx_takes_nexactrl_frames(backend):
    """NexaCtrl's frame ([NCTRL] L163-214): a 275 us pulse and 9900 us
    low first, then the sync of 2675 us, lows of 275 and 1225 us, a stop
    pulse with 2675 us low and 10 ms: the lead-in is skipped, the frame
    decoded."""
    frame = N.frame_of(0x0ABCDEF, 0, 1, 5)
    lv = [(1, 275.0), (0, 9900.0), (1, 275.0), (0, 2675.0)]
    for s in N.symbols(frame):
        lv += [(1, 275.0), (0, 275.0 if s == "S" else 1225.0)]
    lv += [(1, 275.0), (0, 2675.0), (0, 10000.0)]
    got, rest = rx_reports(backend, N.merge([(0, 2000.0)] + lv), [3])
    assert got == [report(frame)] and rest == []


# -------------------------------------------------------------- together
def test_nexa_tx_and_rx_together(backend):
    """nexa_tx on thread 0 sends group on for house code 0x3A5C3A5 twice;
    OUT0 is wired to IN1, nexa_rx on thread 1: two reports, the command,
    every flag clear."""
    frame = N.frame_of(0x3A5C3A5, 1, 1, 0)
    wire = N.Wire("OUT0", "IN1")
    bench, log, loom = start_tx(backend, extra=[wire], with_rx=True)
    loom.push(0, command(frame, 2))
    assert loom.pop(1, 3) == report(frame)
    assert loom.pop(1, 3) == report(frame)
    bench.step(100 * TICK)
    assert loom.pop_available(1) == []
