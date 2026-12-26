"""L3 for the Toyota tyre-pressure sensor programs, on the model and the RTL.

``firmware/tpms_tx.loom`` (thread 0; TX = OUT0, EN = OUT1) is a PMV-C210
sensor at baseband: it builds the 72-bit frame from the host's words,
computes the CRC-8 and sends one burst in differential Manchester;
``firmware/tpms_rx.loom`` (thread 1; RX = IN1) decodes bursts from an FSK
receiver's data output. The reference is ``tools.protomodels.tpms``,
written from rtl_433's decoder (``src/devices/tpms_toyota.c``,
``src/bitbuffer.c``) and checked there against two bursts recorded from
real sensors (rtl_433_tests ``tests/Toyota_TPMS/02``), which it rebuilds
half for half from rtl_433's decoded fields.

Expected values come from the sources (through the model's cited
constants) and from SEMANTICS, never from what the model or the RTL did.
The transmitter's edges are latched (SEMANTICS 6.10), so every half is a
whole number of ticks to the clock; each run is checked against the
source's figure within one clock.

Clock and time scale. Every scenario counts clocks of the signed-off
45.45 MHz clock. The programs take their rate from the host (one tick a
50 us half). At the real rate, TICK_INT 2272 and TICK_FRAC 186, a half is
2272.7 clocks and a burst 364 k clocks; the RTL scenarios run on a scaled
time base, TICK_INT 64 (a half of 64 clocks, 35.5 times faster), stated
here and in the README: the program's logic is the same at any tick. Run
lengths on the scaled base are converted back to real microseconds by the
factor 50 us a tick (``EQ_HZ``). One model scenario runs at the real rate
(``test_tpms_tx_real_rate``) and checks every run in real microseconds.

Every body here is named ``test_tpms_*``: test/test_fw.py collects the
bodies of all modules into one namespace.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import tpms as T
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
TX_SRC = FIRMWARE / "tpms_tx.loom"
RX_SRC = FIRMWARE / "tpms_rx.loom"
CLOCK = 1e9 / 22                    # 45.45 MHz, the signed-off clock
REAL_INT, REAL_FRAC = 2272, 186     # 2272.727 clocks at 45.45 MHz
TICK = 64                           # the scaled tick (a half), clocks
EQ_HZ = TICK / (T.HALF_US * 1e-6)   # scaled clocks per real second
CLK_US = 1e6 / EQ_HZ                # one scaled clock in real us

#: The first recorded sensor ([TESTS] 0d5aee3_g007): rtl_433's fields.
CAP_PCM, CAP_FIELDS = T.CAPTURES["0d5aee3_g007"]


def fields_frame(f):
    """The nine bytes the model builds from rtl_433's printed fields."""
    p, t = T.raw_of(f["pressure_PSI"], f["temperature_C"])
    return T.frame(int(f["id"], 16), f["status"], p, t)


def command(f):
    """The four host words of tpms_tx (its header) for fields ``f``."""
    ident = int(f["id"], 16)
    p, t = T.raw_of(f["pressure_PSI"], f["temperature_C"])
    return [ident >> 16, ident & 0xFFFF, p << 8 | t, f["status"]]


def bench_for(backend):
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD"), imem_words=512)
    return backend.bench()


def test_tpms_model_matches_the_sources():
    """The model against its sources: crc8 with init 0 gives CRC-8/SMBUS's
    check value 0xF4 (RevEng); each recorded burst, through the port of
    rtl_433's decoder, gives the fields rtl_433 printed for it ([TESTS]
    .json); the frame built from those fields (CRC 0x88 and 0xB2) is sent
    as exactly the recorded 160 halves."""
    assert T.crc8(b"123456789", 0x07, 0x00) == 0xF4
    crcs = {"0d5aee3_g007": 0x88, "0d68194_g008": 0xB2}
    for name, (pcm, f) in T.CAPTURES.items():
        assert T.rtl433_decode(pcm) == [f]
        b = fields_frame(f)
        assert b[8] == crcs[name] and T.parse(b) == f
        assert "".join(map(str, T.burst_halves(b))) == pcm


def test_tpms_tx_assembles_strict_with_no_diagnostic():
    """L2-DEADLINE: clean under --strict, every pair proved at the .tick
    of 64 clocks, nothing unbounded, no ``.bounded`` and no late staged
    edge; 100 words in thread 0's quarter."""
    tx = assemble_file(TX_SRC, isa=ISA, strict=True)
    assert tx.diagnostics == [] and list(tx.threads) == [0]
    rep = tx.deadlines[0]
    assert rep.period == TICK and rep.pairs and not rep.infeasible
    assert not rep.unbounded and rep.worst_slack > 0
    assert len(tx.words) == 100 and all(0 <= a < 128 for a in tx.words)


# ------------------------------------------------------------ transmitter
def start_tx(backend, tick=TICK, frac=0, extra=(), with_rx=False, rx_tick=TICK):
    bench = bench_for(backend)
    log = bench.add(T.EdgeLog("OUT0"))
    en = bench.add(T.EdgeLog("OUT1"))
    for m in extra:
        bench.add(m)
    loom = backend.loom(bench, isa=ISA)
    loom.load(assemble_file(TX_SRC, isa=ISA, strict=True))
    loom.write_csr(0, "TICK_INT", tick)
    if frac:
        loom.write_csr(0, "TICK_FRAC", frac)
    if with_rx:
        loom.load(assemble_file(RX_SRC, isa=ISA, strict=True))
        loom.write_csr(1, "TICK_INT", rx_tick)
        loom.run([0, 1])
    else:
        loom.run(0)
    return bench, log, en, loom


def send(backend, f, tick=TICK, frac=0, hz=EQ_HZ):
    """One command; run until EN has fallen; the TX runs in real us, the
    EN edges, and the clocks a half took."""
    bench, log, en, loom = start_tx(backend, tick, frac)
    loom.push(0, command(f))
    half = tick + frac / 256.0
    assert bench.run_until(lambda: len(en.edges) >= 2, int(200 * half), every=64)
    bench.step(int(2 * half))
    got = T.pulses_of_edges(log.edges, hz, end=bench.cycle)
    return got, en.edges, log.edges, half


def check_burst(got, en_edges, tx_edges, b, half, tol_us):
    """Every run of the burst against the source's halves; EN high from one
    half before the first half to one half after the last (162 halves)."""
    want = T.burst_pulses(b, tail_us=2 * T.HALF_US)[1:]     # the first half is low
    assert T.mismatches(got, want, tol_us) == []
    (rise, v1), (fall, v0) = en_edges
    assert (v1, v0) == (1, 0)
    assert abs((fall - rise) - 162 * half) <= 1
    assert abs((tx_edges[0][0] - rise) - 2 * half) <= 1    # EN, the low half, the rise
    pcm = T.pcm_of_pulses([(0, 4 * T.HALF_US)] + got)
    assert T.rtl433_decode(pcm) == [T.parse(b)]


def test_tpms_tx_sends_the_recorded_frame(backend):
    """The recorded sensor's fields (id f0d5aee3, status 128, 34.25 PSI,
    29 C) as host words: on the pin, the recorded burst's 160 halves bit
    for bit (the CRC 0x88 computed by the firmware), every run a whole
    number of 50 us halves to the clock; rtl_433's decoder, ported, reads
    the fields back; EN frames the burst."""
    b = fields_frame(CAP_FIELDS)
    got, en_edges, tx_edges, half = send(backend, CAP_FIELDS)
    check_burst(got, en_edges, tx_edges, b, half, CLK_US)
    assert all((e1 - e0) % TICK == 0 for (e0, _), (e1, _) in zip(tx_edges, tx_edges[1:]))
    levels = "".join(str(lv) * int(round(us / T.HALF_US)) for lv, us in got[:-1])
    assert "0" + levels == CAP_PCM


@model_only("real rate: a burst is 364 k clocks at 45.45 MHz")
def test_tpms_tx_real_rate(backend):
    """At 45.45 MHz with TICK_INT 2272, TICK_FRAC 186 (a half of 50 us,
    [I706]'s 10 kbit/s): the second recorded sensor's fields (f0d68194,
    33.25 PSI, 23 C); every run in real microseconds within one clock of
    a whole number of halves; the shortest run 50.0 us, inside the 48 to
    52 us of rtl_433's "12-13 samples @250k"."""
    f = T.CAPTURES["0d68194_g008"][1]
    b = fields_frame(f)
    got, en_edges, tx_edges, half = send(backend, f, REAL_INT, REAL_FRAC, CLOCK)
    check_burst(got, en_edges, tx_edges, b, half, 1e6 / CLOCK)
    short = min(us for _, us in got[:-1])
    assert 48.0 <= short <= 52.0 and abs(short - 50.0) < 0.03


# --------------------------------------------------------------- receiver
RX_TICK = 16                        # an eighth of a half (tpms_rx's header)
RX_HALF = 8 * RX_TICK               # 128 clocks: the scaled half for the receiver
RX_EQ_HZ = RX_HALF / (T.HALF_US * 1e-6)
RX_REAL_INT, RX_REAL_FRAC = 284, 23  # 284.09 clocks at 45.45 MHz


def test_tpms_rx_assembles_strict_with_no_diagnostic():
    """L2-DEADLINE: clean under --strict with no deadline pair (no WAITD:
    its waits time out on SETD deadlines), nothing unbounded; 112 words in
    thread 1's quarter, so it runs beside tpms_tx."""
    rx = assemble_file(RX_SRC, isa=ISA, strict=True)
    assert rx.diagnostics == [] and list(rx.threads) == [1]
    assert not rx.deadlines[1].unbounded and not rx.deadlines[1].infeasible
    assert len(rx.words) == 112 and all(128 <= a < 256 for a in rx.words)


def report(b):
    """tpms_rx's five words (its header) for frame bytes ``b``: the flags
    from the sources' CRC and pressure rules, then tpms_tx's command."""
    crc_bad = T.crc8(b[:8]) != b[8]
    p = (b[4] & 0x7F) << 1 | b[5] >> 7
    t = (b[5] & 0x7F) << 1 | b[6] >> 7
    p_bad = p != b[7] ^ 0xFF
    return [crc_bad << 14 | p_bad << 13 | b[8], b[0] << 8 | b[1], b[2] << 8 | b[3],
            p << 8 | t, (b[4] & 0x80) | (b[6] & 0x7F)]


def start_rx(backend, tick=RX_TICK, frac=0):
    bench = bench_for(backend)
    player = bench.add(T.Player("IN1"))
    loom = backend.loom(bench, isa=ISA)
    loom.load(assemble_file(RX_SRC, isa=ISA, strict=True))
    loom.write_csr(1, "TICK_INT", tick)
    if frac:
        loom.write_csr(1, "TICK_FRAC", frac)
    loom.run(1)
    return bench, player, loom


def rx_reports(backend, pulses, sizes, hz=RX_EQ_HZ, tick=RX_TICK, frac=0):
    """Play ``pulses`` (real us) into tpms_rx; pop reports of ``sizes``
    words, then return them and whatever else it pushed."""
    bench, player, loom = start_rx(backend, tick, frac)
    player.t = bench.cycle + 200            # after the host's loading
    player.play(pulses, hz)
    got = [loom.pop(1, k) for k in sizes]
    if player.t > bench.cycle:
        bench.step(player.t - bench.cycle)
    bench.step(32 * tick)
    return got, loom.pop_available(1)


def pcm_pulses(pcm, half_us=T.HALF_US):
    """A PCM string of halves as pulses, with a quiet lead and tail."""
    return T.merge([(0, 500.0)] + [(int(c), half_us) for c in pcm] + [(0, 500.0)])


def test_tpms_rx_decodes_the_recorded_burst(backend):
    """The first recorded burst ([TESTS] 0d5aee3_g007, its 160 halves as
    demodulated, at 50 us): one report, flags clear, the CRC byte 0x88,
    and words that are rtl_433's fields: id f0d5aee3, P 165 (34.25 PSI),
    T 69 (29 C), status 128."""
    got, rest = rx_reports(backend, pcm_pulses(CAP_PCM), [5])
    assert got == [[0x88, 0xF0D5, 0xAEE3, 165 << 8 | 69, 128]] and rest == []
    assert got[0][1:] == command(CAP_FIELDS)


def test_tpms_rx_reports_a_crc_error(backend):
    """The recorded frame with data bit 30 (byte 3's bit 1) inverted and
    the CRC byte kept: one report, bit 14 set (the CRC fails), bit 13
    clear, the words as received."""
    b = fields_frame(CAP_FIELDS)
    b[3] ^= 0x02
    pulses = T.burst_pulses(b, lead_us=500.0, tail_us=500.0)
    got, rest = rx_reports(backend, pulses, [5])
    assert got == [report(b)] and got[0][0] >> 13 == 2 and rest == []


@model_only("an error path; the CRC error runs on the RTL")
def test_tpms_rx_reports_a_pressure_check_failure(backend):
    """Byte 7 not the pressure inverted (0x5B for 0x5A) with a CRC made
    good over the changed bytes: bit 13 set, bit 14 clear."""
    b = fields_frame(CAP_FIELDS)
    b[7] ^= 0x01
    b[8] = T.crc8(b[:8])
    got, rest = rx_reports(backend, T.burst_pulses(b, lead_us=500.0, tail_us=500.0), [5])
    assert got == [report(b)] and got[0][0] >> 13 == 1 and rest == []


@model_only("an error path; the good-burst paths run on the RTL")
def test_tpms_rx_reports_a_broken_burst(backend):
    """The recorded burst cut after 40 data bits (the line then stays low):
    one word, bit 15 set and the bits received, then nothing. A bit is
    known at the edge that ends it, so bit 40 counts only if the line is
    high at its end (the tail's fall ends it): 40 or 39. And a burst
    whose bit 12 has a whole-bit interval after a first half (a coding
    violation): bit 15 and the 11 bits before it."""
    cut = CAP_PCM[:14 + 2 * 40]
    got, rest = rx_reports(backend, pcm_pulses(cut), [1])
    assert got == [[0x8000 | (40 if cut[-1] == "1" else 39)]] and rest == []
    h = [int(c) for c in CAP_PCM]
    at = 14 + 2 * 11                        # bit 12's first half
    bad = T.merge([(0, 500.0)] + [(lv, T.HALF_US) for lv in h[:at + 1]]  # its first half
                  + [(h[at] ^ 1, 2 * T.HALF_US), (h[at], 4 * T.HALF_US), (0, 500.0)])
    got, rest = rx_reports(backend, bad, [1])
    assert got == [[0x8000 | 11]] and rest == []


@model_only("rate tolerance on the model; the RTL runs the nominal rate")
@pytest.mark.parametrize("half_us", [44.0, 48.0, 52.0, 55.0])
def test_tpms_rx_decodes_off_rate_bursts(backend, half_us):
    """The second recorded sensor's frame (f0d68194) with halves of 44,
    48, 52 (rtl_433's figure) and 55 us, inside the about 44 to 56 us the
    receiver's header derives: decoded, flags clear."""
    b = fields_frame(T.CAPTURES["0d68194_g008"][1])
    pulses = T.burst_pulses(b, half_us=half_us, lead_us=500.0, tail_us=500.0)
    got, rest = rx_reports(backend, pulses, [5])
    assert got == [report(b)] and got[0][0] == 0xB2 and rest == []


@model_only("off-rate refusals on the model")
@pytest.mark.parametrize("half_us", [42.0, 58.0])
def test_tpms_rx_refuses_far_off_rate_bursts(backend, half_us):
    """Halves of 42 and 58 us, outside the windows: the preamble's high
    run is out of 28..35 ticks, so no report at all."""
    b = fields_frame(CAP_FIELDS)
    pulses = T.burst_pulses(b, half_us=half_us, lead_us=500.0, tail_us=500.0)
    bench, player, loom = start_rx(backend)
    player.t = bench.cycle + 200
    player.play(pulses, RX_EQ_HZ)
    bench.step(player.t - bench.cycle + 64 * RX_TICK)
    assert loom.pop_available(1) == []


@model_only("real rate: a burst is 364 k clocks at 45.45 MHz")
def test_tpms_rx_real_rate(backend):
    """At 45.45 MHz with TICK_INT 284, TICK_FRAC 23 (an eighth of a 50 us
    half): both recorded bursts back to back, 2 ms apart: two reports,
    rtl_433's fields each."""
    pulses = []
    for pcm, f in T.CAPTURES.values():
        pulses += pcm_pulses(pcm)[:-1] + [(0, 2000.0)]
    want = [report(fields_frame(f)) for _, f in T.CAPTURES.values()]
    got, rest = rx_reports(backend, T.merge(pulses), [5, 5], hz=CLOCK,
                           tick=RX_REAL_INT, frac=RX_REAL_FRAC)
    assert got == want and rest == []


# -------------------------------------------------------------- together
def test_tpms_tx_and_rx_together(backend):
    """tpms_tx on thread 0 (a half of 128 clocks) sends id 0x12345678,
    status 0x93 (both state fields set), 30.0 PSI (P 148), -5 C (T 35);
    OUT0 is wired to IN1, tpms_rx on thread 1 (TICK_INT 16): one report,
    flags clear, the CRC the model computes, words equal to the command."""
    f = dict(id="12345678", status=0x93, pressure_PSI=30.0, temperature_C=-5.0)
    b = fields_frame(f)
    wire = T.Wire("OUT0", "IN1")
    bench, log, en, loom = start_tx(backend, tick=RX_HALF, extra=[wire], with_rx=True,
                                    rx_tick=RX_TICK)
    loom.push(0, command(f))
    got = loom.pop(1, 5)
    assert got == report(b) and got[0] == b[8] and got[1:] == command(f)
    bench.step(8 * RX_HALF)
    assert loom.pop_available(1) == []
