"""L3 for the wireless M-Bus mode T1 programs, on the model and the RTL.

``firmware/wmbus_t_tx.loom`` (thread 0; W = OUT0) sends a frame format A
telegram from host words as the 100 kchip/s chip stream of a mode T1
meter: preamble, sync word, 3-out-of-6 code words, a CRC-16 after every
block. ``firmware/wmbus_t_rx.loom`` (thread 1; RX = IN1) finds the sync
word, decodes the code words, checks every block's CRC and reports. The
reference is ``tools.protomodels.wmbus``, written from TI AN067 (which
quotes EN 13757-4), rtl_433's m_bus.c and the RevEng catalogue, and
checked against seven RevEng codewords and two frames from rtl_433_tests
(m-bus/04, a mode T Techem frame; m-bus/01 g020, a block-1-only Kamstrup
frame received in mode C). The frames are replayed from their decoded
content (rtl_433's "data" field) with the CRCs the model computes, which
rtl_433 had checked ("mic" : "CRC"); the radio captures are not used.

Expected values come from the sources (through the model's cited
constants) and from SEMANTICS, never from what the model or the RTL did.
The real rate is 100 kchip/s, 454.55 clocks a chip on the signed-off
45.45 MHz clock (TICK_INT 454, TICK_FRAC 140 for the transmitter). The
transmitter's edges are staged (SEMANTICS 6.10), so each lands within a
clock of its place on the ideal chip grid; AN067 Table 6 allows 90 to
110 kchip/s with 1 % drift, which the tests check as well.

RTL budget, stated: five scenarios run there, 15.4 ms simulated with the
image loads (about 700 k clocks): the Kamstrup frame (196 chips) at the
real rate through the transmitter, and into the receiver whole, with a
code word that is not in the table, and with a bad CRC; and the Techem
frame (760 chips) through the transmitter with a scaled chip of 200
clocks (said so in its name), which runs at the real rate on the model.
The receiver's tick (1/8 chip) cannot be scaled below its proved 56
clocks, so it runs only the short frame on the RTL. The error, option,
rate and two-ended cases run on the model only, each with its reason.
The PHY-GL-SDF candidate is ``test_wmbus_rx_flags_a_bad_code_word``.
Every body here is named ``test_wmbus_*``: test/test_fw.py
collects the bodies of all modules into one namespace.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import wmbus as W
from tools.protomodels.somfy import pulses_of_edges
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
TX_SRC = FIRMWARE / "wmbus_t_tx.loom"
RX_SRC = FIRMWARE / "wmbus_t_rx.loom"
TX, RX = 0, 1
CLOCK = 1e9 / 22                        # 45.45 MHz, the signed-off clock
REAL = (454, 140)                       # 100 kchip/s: 454 + 140/256 clocks
SCALED = (200, 0)                       # the scaled RTL chip: 200 clocks
RX_TICK = (56, 210)                     # the receiver: 1/8 of a 100 kchip/s chip


def chip_clocks(tick):
    return tick[0] + tick[1] / 256


def bench_for(backend):
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD", "BE", "BEENC", "DMEM"),
                             imem_words=512)
    return backend.bench()


def tx_words(content, preamble=0):
    """wmbus_t_tx's words: the header (preamble pairs, L), then the L
    bytes after the L-field."""
    return [preamble << 8 | content[0]] + list(content[1:])


# ------------------------------------------------------- the model alone
def test_wmbus_model_crc_matches_the_catalogue():
    """CRC-16/EN-13757 (RevEng): check 0xC2B7 over "123456789"; every
    RevEng codeword's last two bytes are the CRC of the rest, high byte
    first, and the whole codeword leaves the residue 0xA366 (before the
    final XOR)."""
    assert W.crc16(b"123456789") == W.CRC_CHECK
    for cw in W.REVENG_CODEWORDS:
        assert W.crc16(cw[:-2]) == cw[-2] << 8 | cw[-1]
        assert W.crc16(cw) ^ W.CRC_XOR == 0xA366


def test_wmbus_model_code_and_frames():
    """The 3-out-of-6 table has 16 distinct words of three ones; the end of
    a 19-pair preamble and the sync word are rtl_433's search pattern
    0x543D; both rtl_433_tests frames go through frame, chips and receive
    unchanged, with every block's CRC good; the Techem frame (L = 50) has
    blocks of 10, 16, 16 and 9 bytes, 59 bytes on the wire."""
    assert len(set(W.CODE)) == 16 and all(bin(c).count("1") == 3 for c in W.CODE)
    assert int(("01" * W.PREAMBLE_MIN + W.SYNC)[-16:], 2) == W.SEARCH_T
    assert W.block_sizes(W.TCH_FRAME[0]) == [10, 16, 16, 9]
    assert len(W.frame(W.TCH_FRAME)) == W.frame_bytes(50) == 59
    for f in (W.TCH_FRAME, W.KAM_FRAME):
        assert W.receive("000" + W.chips(f) + "000") == (f, [True] * len(W.block_sizes(f[0])), None)
    bad = "01" * 19 + W.SYNC + W.encode(W.frame(W.KAM_FRAME))
    bad = bad[:48 + 30] + "111" + bad[48 + 33:]           # byte 2: four ones
    assert W.receive(bad)[2] == 2


def test_wmbus_programs_assemble_strict_with_no_diagnostic():
    """L2-DEADLINE: both programs clean under --strict, every pair proved
    (slack 5 or more; the transmitter's staged edges exact), one .bounded
    each; 127 words in thread 0's quarter, and 155 for the receiver: 123 in
    thread 1's quarter and its 32-word decode table at 0x100, the start of
    thread 2's, so the pair fits together with thread 2 unused."""
    tx = assemble_file(TX_SRC, isa=ISA, strict=True)
    rx = assemble_file(RX_SRC, isa=ISA, strict=True)
    assert set(tx.words) & set(rx.words) == set()
    assert sorted(a for a in rx.words if a >= 0x100) == list(range(0x100, 0x120))
    for prog, thread, words, period in ((tx, 0, 127, 160), (rx, 1, 155, 56)):
        assert prog.diagnostics == [] and list(prog.threads) == [thread]
        rep = prog.deadlines[thread]
        assert rep.period == period and rep.pairs and not rep.infeasible
        assert not rep.unbounded and rep.worst_slack >= 5
        assert len(prog.words) == words
        assert all(thread * 128 <= a < thread * 128 + 128 for a in prog.words if a < 0x100)


# ------------------------------------------------------------ the bench
def boot(backend, bench, tx=None, rx=None):
    """Load and start the programs; ``tx`` and ``rx`` are their ticks."""
    loom = backend.loom(bench, isa=ISA)
    threads = []
    for tick, src, thread in ((tx, TX_SRC, TX), (rx, RX_SRC, RX)):
        if tick is None:
            continue
        loom.load(assemble_file(src, isa=ISA, strict=True))
        loom.write_csr(thread, "TICK_INT", tick[0])
        loom.write_csr(thread, "TICK_FRAC", tick[1])
        threads.append(thread)
    loom.run(threads)
    return loom


def collect(bench, loom, thread, until, budget, chunk=4096):
    """Step, popping OUTQ[thread] as it fills, until ``until(words)``."""
    words, spent = [], 0
    while spent < budget and not until(words):
        bench.step(chunk)
        spent += chunk
        words += loom.pop_available(thread)
    return words


def feed(bench, loom, todo, thread, until, budget, chunk=2048):
    """Feed ``todo`` into INQ[TX] only into free room (a blocking push
    would poll the host port while the program sends), popping
    OUTQ[thread] meanwhile, until ``until(words)``."""
    todo, words, spent = list(todo), [], 0
    while spent < budget and not until(words):
        free = 4 - loom.fifo_status(TX)["inq"]
        if todo and free > 0:
            loom.push(TX, todo[:free])
            todo = todo[free:]
        bench.step(chunk)
        spent += chunk
        words += loom.pop_available(thread)
    assert todo == []
    return words


def edge_problems(edges, chip):
    """Every edge n chips after the first edge (n a whole number) within a
    clock of n chip times (the fractional tick, SEMANTICS 4 and 6.10), and
    the mean rate inside AN067 Table 6 (90..110 kchip/s) scaled to ``chip``."""
    t0, bad = edges[0][0], []
    for t, lv in edges:
        n = round((t - t0) / chip)
        if abs(t - t0 - n * chip) > 1.0:
            bad.append("edge to %d at %d: %.2f clocks off %d chips" % (lv, t, t - t0 - n * chip, n))
    n = round((edges[-1][0] - t0) / chip)
    rate = CLOCK / ((edges[-1][0] - t0) / n) * chip / (CLOCK / W.CHIP_RATE)
    if not W.TX_RATE_MIN <= rate <= W.TX_RATE_MAX:
        bad.append("mean rate %.0f chips/s (scaled)" % rate)
    return bad


def line_chips(log, chip, end):
    """The chip string a slicer at ``chip`` clocks reads from the line."""
    return W.chips_of_pulses(pulses_of_edges(log.edges, CLOCK, end=end), chip * 1e6 / CLOCK)


def frame_clocks(content, chip, preamble=W.PREAMBLE_MIN):
    return len(W.chips(content, preamble)) * chip


# ------------------------------------------------------- the transmitter
def tx_send(backend, frames, tick=REAL, preamble=0):
    """Send each frame's content; return the edge log, reports, bench."""
    bench = bench_for(backend)
    log = bench.add(W.EdgeLog("OUT0"))
    loom = boot(backend, bench, tx=tick)
    todo = [w for f in frames for w in tx_words(f, preamble)]
    chip = chip_clocks(tick)
    budget = 30_000 + int(sum(frame_clocks(f, chip, max(preamble, 19)) for f in frames))
    reports = feed(bench, loom, todo, TX, lambda w: len(w) >= len(frames), budget)
    return log, reports, bench, loom


def check_tx(log, bench, content, chip, preamble=W.PREAMBLE_MIN):
    """The line: on the chip grid, read back whole, and exactly the
    reference chip stream from its first rising edge (preamble chip 1) to
    the fall after the postamble's last 1."""
    assert edge_problems(log.edges, chip) == []
    want = W.chips(content, preamble)
    got = line_chips(log, chip, None)
    assert got == want[1:]                  # chip 0 of the preamble is idle low
    assert W.receive("0" + got + "0") == (content, [True] * len(W.block_sizes(content[0])), None)
    assert log.edges[-1][1] == 0
    assert round((log.edges[-1][0] - log.edges[0][0]) / chip) == len(want) - 1


def test_wmbus_tx_sends_the_kam_frame(backend):
    """The real rate: the Kamstrup frame (L = 9, block 1 only): 19
    preamble pairs, the sync word, 12 bytes in 3-out-of-6 code (the CRC
    0x5E26 put in by the program), the postamble 0101; every edge within a
    clock of the 100 kchip/s grid; 9 reported."""
    log, reports, bench, loom = tx_send(backend, [W.KAM_FRAME])
    assert reports == [9] and loom.badop() == 0
    check_tx(log, bench, W.KAM_FRAME, chip_clocks(REAL))


def test_wmbus_tx_sends_the_tch_frame_scaled(backend):
    """Scaled chip (200 clocks, stated): the Techem mode T frame (L = 50,
    four blocks, four CRCs computed by the program), every chip in place;
    50 reported."""
    log, reports, bench, loom = tx_send(backend, [W.TCH_FRAME], SCALED)
    assert reports == [50]
    check_tx(log, bench, W.TCH_FRAME, chip_clocks(SCALED))


@model_only("the real rate on a 760-chip frame: about 350 k clocks")
def test_wmbus_tx_sends_the_tch_frame_real_rate(backend):
    """The real rate: the Techem frame, every edge within a clock of the
    100 kchip/s grid, read back with four good CRCs."""
    log, reports, bench, loom = tx_send(backend, [W.TCH_FRAME])
    assert reports == [50]
    check_tx(log, bench, W.TCH_FRAME, chip_clocks(REAL))


@model_only("a header option; the RTL run uses the default preamble")
def test_wmbus_tx_long_preamble_then_a_second_frame(backend):
    """A header asking for 40 preamble pairs, then a second frame with the
    default: both on the line in order, 9 and 50 reported."""
    log, reports, bench, loom = tx_send(backend, [W.KAM_FRAME, W.TCH_FRAME], SCALED, 40)
    assert reports == [9, 50]
    line = line_chips(log, chip_clocks(SCALED), bench.cycle)
    assert line.startswith(W.chips(W.KAM_FRAME, 40)[1:])
    assert W.chips(W.TCH_FRAME, 40) in line


@model_only("a length check with nothing on the line")
def test_wmbus_tx_refuses_a_short_l_field(backend):
    """L = 8 is shorter than C, M and A (block 1, AN067 Table 10):
    refused (0xA000), the line stays low."""
    bench = bench_for(backend)
    log = bench.add(W.EdgeLog("OUT0"))
    loom = boot(backend, bench, tx=REAL)
    loom.push(TX, [8, 0])
    assert loom.pop(TX, 2) == [0xA000, 0xA000]
    assert log.edges == []


@model_only("a host that stops feeding bytes")
def test_wmbus_tx_underrun_is_reported(backend):
    """L = 50 but only 3 bytes: the frame is cut at the end of the chip
    that found INQ empty, the line low again, 0xC000 | 3 reported."""
    bench = bench_for(backend)
    log = bench.add(W.EdgeLog("OUT0"))
    loom = boot(backend, bench, tx=SCALED)
    loom.push(TX, [50, 0x44, 0x68, 0x50])
    words = collect(bench, loom, TX, lambda w: len(w) >= 1, 200_000)
    assert words == [0xC000 | 3] and log.edges[-1][1] == 0
    sent = round((log.edges[-1][0] - log.edges[0][0]) / chip_clocks(SCALED)) + 1
    assert sent == 2 * 19 + 10 + 4 * 12 - 1     # preamble, sync, L and 3 bytes


# --------------------------------------------------------------- receiver
def rx_words(content, flags=0):
    """What wmbus_t_rx's header says it reports for a frame: the content
    bytes, then 0x8000 | L << 4 | flags."""
    return list(content) + [0x8000 | content[0] << 4 | flags]


def rx_play(backend, levels, nwords, scale=1.0, pop=True):
    """Play a chip string (idle low before and after) into IN1 at 100
    kchip/s times 1/``scale``; return the words the receiver reported."""
    bench = bench_for(backend)
    player = bench.add(W.Player("IN1"))
    loom = boot(backend, bench, rx=RX_TICK)
    player.t = bench.cycle + 2000
    player.play([(0, 200.0)] + W.pulses(levels, W.chip_us() * scale), CLOCK)
    budget = player.t - bench.cycle + 30_000
    if not pop:
        bench.step(budget)
        return loom.pop(RX, nwords), loom
    return collect(bench, loom, RX, lambda w: len(w) >= nwords, budget), loom


def bad_word_chips(content, byte, low=False, word="000111"):
    """The frame's chips with one code word replaced (``word``: three ones,
    so only the table tells it apart; it is not one of the 16)."""
    line = W.chips(content)
    at = 2 * W.PREAMBLE_MIN + len(W.SYNC) + 12 * byte + (6 if low else 0)
    return line[:at] + word + line[at + 6:]


def test_wmbus_rx_receives_the_kam_frame(backend):
    """The real rate: the Kamstrup frame (L = 9) as the model's chip
    stream: its ten content bytes, then a good report (0x8090)."""
    words, loom = rx_play(backend, W.chips(W.KAM_FRAME), 11)
    assert words == rx_words(W.KAM_FRAME) and loom.badop() == 0


def test_wmbus_rx_flags_a_bad_code_word(backend):
    """The real rate: the Kamstrup frame with the high nibble of byte 4
    (A, first byte) sent as 000111, a balanced word not in the table: the
    byte reported with nibble 0 (as rtl_433 decodes it), the CRC fails, the
    report carries bits 1 and 0 (0x8093)."""
    line = bad_word_chips(W.KAM_FRAME, 4)
    content, oks, bad = W.receive(line)
    assert bad == 4 and oks == [False] and content[4] == W.KAM_FRAME[4] & 0x0F
    words, _ = rx_play(backend, line, 11)
    assert words == rx_words(content, 0b11)


def test_wmbus_rx_flags_a_bad_block_crc(backend):
    """The real rate: the Kamstrup frame with its CRC's last byte off by
    one (every code word valid): the bytes, then bit 0 (0x8091)."""
    data = bytearray(W.frame(W.KAM_FRAME))
    data[-1] ^= 0x01
    line = "01" * W.PREAMBLE_MIN + W.SYNC + W.encode(data) + "0101"
    assert W.receive(line) == (W.KAM_FRAME, [False], None)
    words, _ = rx_play(backend, line, 11)
    assert words == rx_words(W.KAM_FRAME, 0b01)


@model_only("the real rate on a 760-chip frame: about 350 k clocks")
def test_wmbus_rx_receives_the_tch_frame(backend):
    """The real rate: the Techem mode T frame (L = 50): 51 content bytes,
    four blocks each checked by its residue, a good report (0x8320)."""
    words, _ = rx_play(backend, W.chips(W.TCH_FRAME), 52)
    assert words == rx_words(W.TCH_FRAME)


@model_only("rate tolerance on the model; the RTL runs the nominal rate")
@pytest.mark.parametrize("kchips", [99, 101, 92, 106])
def test_wmbus_rx_off_rate(backend, kchips):
    """Chips at 99 and 101 kchip/s (AN067 Table 6's 1 % drift) and at 92
    and 106 kchip/s, near the limits the receiver's header states (91 to
    106): the Techem frame, every byte and a good report."""
    words, _ = rx_play(backend, W.chips(W.TCH_FRAME), 52, 100 / kchips)
    assert words == rx_words(W.TCH_FRAME)


@model_only("an error path; the good-frame paths run on the RTL")
def test_wmbus_rx_refuses_a_short_l_field_then_hunts(backend):
    """A frame whose L-field is 5 (shorter than block 1): the refused
    report 0x8058 alone; the Kamstrup frame after it is received."""
    line = "01" * 19 + W.SYNC + W.encode([5, 0x44]) + "0" * 40 + W.chips(W.KAM_FRAME)
    words, _ = rx_play(backend, line, 1 + 11)
    assert words == [0x8000 | 5 << 4 | 8] + rx_words(W.KAM_FRAME)


@model_only("a host that does not pop")
def test_wmbus_rx_reports_an_overflow(backend):
    """Nothing popped during the Techem frame: OUTQ (4 words) takes the
    first four bytes, the rest are dropped; the report (bit 2; the CRCs
    still good: they cover the dropped bytes) waits for room."""
    words, _ = rx_play(backend, W.chips(W.TCH_FRAME), 5, pop=False)
    assert words == list(W.TCH_FRAME[:4]) + [0x8000 | 50 << 4 | 4]


# -------------------------------------------------------------- together
@model_only("both ends on one wire: the RTL runs each end alone")
def test_wmbus_tx_and_rx_together(backend):
    """wmbus_t_tx on thread 0 sends the Techem frame and then the Kamstrup
    frame at the real rate; OUT0 is wired to IN1, wmbus_t_rx on thread 1:
    both frames reported good, byte for byte, and the transmitter reports
    50 and 9."""
    bench = bench_for(backend)
    bench.add(W.Wire("OUT0", "IN1"))
    loom = boot(backend, bench, tx=REAL, rx=RX_TICK)
    frames = [W.TCH_FRAME, W.KAM_FRAME]
    want = rx_words(frames[0]) + rx_words(frames[1])
    todo = tx_words(frames[0]) + tx_words(frames[1])
    budget = 60_000 + int(sum(frame_clocks(f, chip_clocks(REAL)) for f in frames))
    words = feed(bench, loom, todo, RX, lambda w: len(w) >= len(want), budget)
    assert words == want
    assert loom.pop(TX, 2) == [50, 9]
