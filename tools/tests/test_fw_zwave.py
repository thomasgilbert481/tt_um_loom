"""L3 for the Z-Wave programs, on the model and the RTL.

``firmware/zwave_tx.loom`` (thread 0; ZW = OUT0) sends a singlecast MPDU
from host words as the baseband data line of an FSK radio module, R2 (40
kbit/s NRZ) or R1 (9.6 kbit/s Manchester); ``firmware/zwave_rx.loom``
(thread 1; RX = IN1) finds the start of frame, reads the MPDU by its
length field, checks the checksum and reports. The reference is
``tools.protomodels.zwave``, written from ITU-T G.9959 (01/2015) and
checked against the example frame of waving-z (wave-out.cpp lines 59-68),
whose checksum it reproduces; no over-the-air Z-Wave capture exists in
rtl_433_tests.

Expected values come from G.9959 (through the model's cited constants) and
from SEMANTICS, never from what the model or the RTL did. Every scenario
runs at the real bit rate on the signed-off 45.45 MHz clock: R2 is 1136.36
clocks a bit (TICK_INT 1136, TICK_FRAC 93 for the transmitter; 142 + 12/256
for the receiver's eighth of a symbol), R1 2367.42 clocks a symbol (2367 +
109/256; 295 + 238/256). The transmitter's edges are staged (SEMANTICS
6.10), so each lands on its tick's exact clock; every edge is checked
against its nominal time, n symbols after the first, within G.9959 Table
7-2's 27 ppm plus one clock.

RTL budget, stated: three scenarios run there, all R2 at the real rate
(the waving-z frame sent, the waving-z frame received, a 10-octet ACK MPDU
with a corrupted checksum and a 2-octet preamble received), about 600 k
clocks with the image loads. R1 (a frame is about 1 M clocks) and the
error and tolerance cases run on the model only, each with its reason.
The PHY-GL-SDF candidate is ``test_zwave_rx_flags_a_bad_checksum`` (the
shortest: a 2.6 ms frame after 0.3 ms of idle line, plus the load).

Every body here is named ``test_zwave_*``: test/test_fw.py collects the
bodies of all modules into one namespace.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import zwave as Z
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
TX_SRC = FIRMWARE / "zwave_tx.loom"
RX_SRC = FIRMWARE / "zwave_rx.loom"
TX, RX = 0, 1
CLOCK = 1e9 / 22                        # 45.45 MHz, the signed-off clock
#: (TICK_INT, TICK_FRAC) a symbol (transmitter) and an eighth of one
#: (receiver), from the clock and Table 7-2's rates.
TX_TICK = {"R2": (1136, 93), "R1": (2367, 109)}
RX_TICK = {"R2": (142, 12), "R1": (295, 238)}
R1_FLAG = 0x8000                        # zwave_tx header word: R1

#: An ACK MPDU (Table 8-14 header type 3, no payload): 10 octets, the
#: shortest MPDU (MIN_LEN).
ACK_MPDU = Z.mpdu(0xD6B26208, 0x03, 0x01, [], Z.frame_control(Z.ACK, seq=0xF))


def sym_clocks(rate):
    return CLOCK / (Z.R2_BPS if rate == "R2" else Z.R1_BAUD)


def bench_for(backend):
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD", "BE", "BEENC"), imem_words=512)
    return backend.bench()


def header(frame, rate="R2", preamble=0):
    """zwave_tx's words for an MPDU: the header word, then every octet but
    the length field (index 7) and the checksum (its header)."""
    f = list(frame)
    flag = R1_FLAG if rate == "R1" else 0
    return [flag | preamble << 8 | len(f)] + f[:7] + f[8:-1]


def rx_words(frame, flags=0x8000):
    """What zwave_rx's header says it reports for a whole MPDU."""
    return list(frame) + [flags | frame[7]]


# ------------------------------------------------------- the model alone
def test_zwave_model_checks_the_wavingz_frame():
    """waving-z's example (wave-out.cpp lines 59-68): its last octet 0x6B
    is the 8.1.3.8 checksum of the twelve before it, its length field 13
    counts the whole MPDU (8.1.3.4), and the model builds the same octets
    from the fields the help text lists (frame control 0x410F: ACK Req,
    singlecast, sequence 15, Figure 8-11)."""
    f = Z.WAVINGZ_FRAME
    assert Z.checksum(f[:12]) == 0x6B == f[12] and Z.checksum(f) == 0
    assert Z.frame_control(Z.SINGLECAST, ack=True, seq=0xF) == (0x41, 0x0F)
    assert Z.mpdu(0xD6B26208, 0x01, 0x03, [0x25, 0x01, 0xFF], (0x41, 0x0F)) == f
    p = Z.parse(f)
    assert p["length"] == 13 and p["fcs_ok"] and p["dst"] == 3 and p["header_type"] == 1
    assert len(ACK_MPDU) == Z.MIN_LEN and Z.parse(ACK_MPDU)["fcs_ok"]


def test_zwave_model_line_coding_round_trip():
    """Figure 7-6 (R2): the preamble is 0101..., the SOF 11110000; Figure
    7-5 (R1): a 0 is low then high, a 1 high then low, and 7.1.3.5's EOF
    follows. Both decode back to the MPDU."""
    bits = Z.ppdu_bits(Z.WAVINGZ_FRAME)
    assert bits[:8] == [0, 1, 0, 1, 0, 1, 0, 1] and bits[80:88] == [1, 1, 1, 1, 0, 0, 0, 0]
    assert Z.symbols([0, 1], "R1")[:4] == [0, 1, 1, 0]
    assert Z.symbols([1], "R1")[2:] == [0] * 16
    for rate in ("R2", "R1"):
        sym = Z.symbols_of_pulses(Z.frame_pulses(Z.WAVINGZ_FRAME, rate), Z.symbol_us(rate))
        assert Z.decode(sym, rate) == Z.WAVINGZ_FRAME


def test_zwave_programs_assemble_strict_with_no_diagnostic():
    """L2-DEADLINE: both programs clean under --strict, every pair proved
    (the transmitter at a 100-clock symbol, the receiver at a 142-clock
    eighth of one), one .bounded each, no late staged edge; 88 and 78
    words in threads 0 and 1, so they fit together."""
    tx = assemble_file(TX_SRC, isa=ISA, strict=True)
    rx = assemble_file(RX_SRC, isa=ISA, strict=True)
    for prog, thread, words, period in ((tx, 0, 88, 100), (rx, 1, 78, 142)):
        assert prog.diagnostics == [] and list(prog.threads) == [thread]
        rep = prog.deadlines[thread]
        assert rep.period == period and rep.pairs and not rep.infeasible
        assert not rep.unbounded and rep.worst_slack >= 5
        assert len(prog.words) == words
        assert all(thread * 128 <= a < thread * 128 + 128 for a in prog.words)


# ------------------------------------------------------------ the bench
def boot(backend, bench, tx=None, rx=None):
    """Load and start the programs: ``tx`` and ``rx`` name their rates."""
    loom = backend.loom(bench, isa=ISA)
    threads = []
    for rate, src, thread, ticks in ((tx, TX_SRC, TX, TX_TICK), (rx, RX_SRC, RX, RX_TICK)):
        if rate is None:
            continue
        loom.load(assemble_file(src, isa=ISA, strict=True))
        loom.write_csr(thread, "TICK_INT", ticks[rate][0])
        loom.write_csr(thread, "TICK_FRAC", ticks[rate][1])
        threads.append(thread)
    if rx is not None:
        loom.push(RX, [1 if rx == "R1" else 0])         # the rate word
    loom.run(threads)
    return loom


def frame_clocks(frame, rate, preamble=Z.MIN_PREAMBLE):
    """The PPDU's length in clocks (R1 with its EOF)."""
    return len(Z.symbols(Z.ppdu_bits(frame, preamble), rate)) * sym_clocks(rate)


def collect(bench, loom, thread, until, budget, chunk=4096):
    """Step, popping OUTQ[thread] as it fills, until ``until(words)``."""
    words, spent = [], 0
    while spent < budget and not until(words):
        bench.step(chunk)
        spent += chunk
        words += loom.pop_available(thread)
    return words


def edge_problems(edges, rate):
    """Every edge n symbols after the first edge, n a whole number, within
    27 ppm (Table 7-2) of n symbol times plus one clock."""
    sym = sym_clocks(rate)
    t0 = edges[0][0]
    bad = []
    for t, lv in edges:
        n = round((t - t0) / sym)
        if abs(t - t0 - n * sym) > Z.RATE_PPM * 1e-6 * n * sym + 1:
            bad.append("edge to %d at %d: %.2f clocks off %d symbols" % (lv, t, t - t0 - n * sym, n))
    return bad


def line_frame(log, rate, end):
    """The MPDU a slicer at the nominal rate reads from the logged line."""
    from tools.protomodels.somfy import pulses_of_edges
    got = pulses_of_edges(log.edges, CLOCK, end=end)
    return Z.decode(Z.symbols_of_pulses(got, Z.symbol_us(rate)), rate)


# ------------------------------------------------------- the transmitter
def tx_send(backend, frames, rate="R2", preamble=0):
    """Send each MPDU; return the edge log, the reports and the bench."""
    bench = bench_for(backend)
    log = bench.add(Z.EdgeLog("OUT0"))
    loom = boot(backend, bench, tx=rate)
    todo = [w for f in frames for w in header(f, rate, preamble)]
    budget = 60_000 + int(sum(frame_clocks(f, rate, max(preamble, 10)) for f in frames))
    reports = feed(bench, loom, todo, TX, lambda w: len(w) >= len(frames), budget)
    return log, reports, bench, loom


def feed(bench, loom, todo, thread, until, budget, chunk=2048):
    """Feed ``todo`` into INQ[TX] as it drains (a blocking push would poll
    the host port past its limit while the program sends a frame), popping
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


def test_zwave_tx_r2_sends_the_wavingz_frame(backend):
    """R2 at the real rate: waving-z's example frame. Every edge on the
    25 us symbol grid within 27 ppm; the line read back at 40 kbaud gives
    ten preamble octets, the SOF and the thirteen octets with the length
    field and the checksum 0x6B the program filled in; the line ends low
    at the end of the last bit; the host gets 13 back."""
    log, reports, bench, loom = tx_send(backend, [Z.WAVINGZ_FRAME])
    assert reports == [13] and loom.badop() == 0
    assert edge_problems(log.edges, "R2") == []
    assert line_frame(log, "R2", bench.cycle) == Z.WAVINGZ_FRAME
    first, last = log.edges[0][0], log.edges[-1]
    nbits = len(Z.ppdu_bits(Z.WAVINGZ_FRAME))
    assert last[1] == 0                  # the checksum ends in a 1: it falls
    assert round((last[0] - first) / sym_clocks("R2")) == nbits - 1   # preamble bit 0 is idle low


@model_only("R1 at the real rate: a frame is about 1 M clocks")
def test_zwave_tx_r1_sends_manchester_and_eof(backend):
    """R1 at the real rate (19.2 kbaud): waving-z's frame as Figure 7-5's
    Manchester symbols, every edge on the 52.08 us symbol grid within 27
    ppm, the frame read back, the line low after it (the EOF of 7.1.3.5);
    the report comes after the EOF's 8 bit times."""
    log, reports, bench, loom = tx_send(backend, [Z.WAVINGZ_FRAME], "R1")
    assert reports == [13]
    assert edge_problems(log.edges, "R1") == []
    assert line_frame(log, "R1", bench.cycle) == Z.WAVINGZ_FRAME
    assert log.edges[-1][1] == 0


@model_only("a header option; the RTL run uses the default preamble")
def test_zwave_tx_long_preamble_and_ack_frame(backend):
    """A header asking for 20 preamble octets (Table 7-10's multicast
    figure) and an ACK MPDU, the shortest (10 octets): 20 octets of 0x55
    before the SOF, the frame read back, 10 reported."""
    log, reports, bench, loom = tx_send(backend, [ACK_MPDU], preamble=20)
    assert reports == [10] and edge_problems(log.edges, "R2") == []
    assert line_frame(log, "R2", bench.cycle) == ACK_MPDU
    first, last = log.edges[0][0], log.edges[-1][0]
    nbits = len(Z.ppdu_bits(ACK_MPDU, 20))
    last_one = max(i for i, b in enumerate(Z.ppdu_bits(ACK_MPDU, 20)) if b)
    want = last_one + 1 if Z.ppdu_bits(ACK_MPDU, 20)[-1] == 0 else nbits
    assert round((last - first) / sym_clocks("R2")) + 1 == want


@model_only("a length check with nothing on the line")
def test_zwave_tx_refuses_bad_lengths(backend):
    """L = 9 and L = 65 are outside 10..64 (Table 7-27, Figure 8-5):
    refused (0xA000) and the line stays low."""
    bench = bench_for(backend)
    log = bench.add(Z.EdgeLog("OUT0"))
    loom = boot(backend, bench, tx="R2")
    loom.push(TX, [9, 65])
    assert loom.pop(TX, 2) == [0xA000, 0xA000]
    assert log.edges == []


@model_only("a host that stops feeding octets")
def test_zwave_tx_underrun_is_reported(backend):
    """L = 13 but only 3 octets: the frame is cut at the end of the bit
    that found INQ empty, the line low again, and the report says 3 host
    octets went (0xC000 | 3)."""
    bench = bench_for(backend)
    log = bench.add(Z.EdgeLog("OUT0"))
    loom = boot(backend, bench, tx="R2")
    loom.push(TX, [13, 0xD6, 0xB2, 0x62])
    words = collect(bench, loom, TX, lambda w: len(w) >= 1, 400_000)
    assert words == [0xC000 | 3] and log.edges[-1][1] == 0
    sent = round((log.edges[-1][0] - log.edges[0][0]) / sym_clocks("R2")) + 1
    assert (11 + 3) * 8 - 8 <= sent <= (11 + 3) * 8


# --------------------------------------------------------------- receiver
def rx_play(backend, pulses, nwords, rate="R2", pop=True):
    """Play ``pulses`` (us, idle low before and after) into the receiver;
    return the words it reported."""
    bench = bench_for(backend)
    player = bench.add(Z.Player("IN1"))
    loom = boot(backend, bench, rx=rate)
    player.t = bench.cycle + 2000
    player.play([(0, 300.0)] + list(pulses), CLOCK)
    budget = player.t - bench.cycle + 60_000
    if not pop:
        bench.step(budget)
        return loom.pop(RX, nwords), loom
    return collect(bench, loom, RX, lambda w: len(w) >= nwords, budget), loom


def test_zwave_rx_r2_receives_the_wavingz_frame(backend):
    """R2 at the real rate: waving-z's frame as the model's NRZ line: the
    thirteen octets as they arrive, then a good report (0x8000 | 13)."""
    words, loom = rx_play(backend, Z.frame_pulses(Z.WAVINGZ_FRAME), 14)
    assert words == rx_words(Z.WAVINGZ_FRAME) and loom.badop() == 0


def test_zwave_rx_flags_a_bad_checksum(backend):
    """The 10-octet ACK MPDU with its checksum's last bit flipped, behind
    a preamble of 2 octets (the receiver needs one with the SOF; Table
    7-10's 10 are there to let a receiver scan channels, 7.1.3.2), which
    keeps this the short scenario for gate level: the octets as
    received, then the report with bit 14 set (0xC000 | 10)."""
    bad = ACK_MPDU[:-1] + bytes([ACK_MPDU[-1] ^ 1])
    words, loom = rx_play(backend, Z.frame_pulses(bad, preamble=2), 11)
    assert words == rx_words(bad, 0xC000)


@model_only("R1 at the real rate: a frame is about 1 M clocks")
def test_zwave_rx_r1_receives_the_wavingz_frame(backend):
    """R1 at the real rate: the frame as Figure 7-5's Manchester symbols
    with the EOF: the start of frame found on the SOF's sixteen symbols,
    the engine's Manchester decoder (with INV) takes the MPDU: thirteen
    octets and a good report."""
    words, _ = rx_play(backend, Z.frame_pulses(Z.WAVINGZ_FRAME, "R1"), 14, "R1")
    assert words == rx_words(Z.WAVINGZ_FRAME)


#: 40 octets of 0x00 then 0xFF: NRZ runs of 300 and more bits with no
#: edge, the receiver's worst case.
RUNS = Z.mpdu(0x00000000, 0x00, 0x00, [0x00] * 40 + [0xFF] * 14)


@model_only("rate tolerance on the model; the RTL runs the nominal rate")
@pytest.mark.parametrize("rate,scale", [("R2", 1 - 100e-6), ("R2", 1 + 100e-6),
                                        ("R1", 0.99), ("R1", 1.01)])
def test_zwave_rx_off_rate(backend, rate, scale):
    """Symbol times off by 100 ppm (R2, nearly four times Table 7-2's 27
    ppm) with a 64-octet MPDU of long equal runs, and by 1 % (R1, an edge
    every bit): every octet and a good report."""
    frame = RUNS if rate == "R2" else Z.WAVINGZ_FRAME
    words, _ = rx_play(backend, Z.frame_pulses(frame, rate, scale=scale),
                       len(frame) + 1, rate)
    assert words == rx_words(frame)


@model_only("an error path; the good-frame paths run on the RTL")
def test_zwave_rx_refuses_a_bad_length(backend):
    """A length field of 5, under the 10 octets of header and checksum:
    the eight octets up to it, then a report with bit 13 set (0xA005), and
    the receiver hunts again: the waving-z frame after it is received."""
    bad = bytearray(Z.WAVINGZ_FRAME)
    bad[7] = 5
    pulses = Z.frame_pulses(bytes(bad)) + [(0, 1000.0)] + Z.frame_pulses(Z.WAVINGZ_FRAME)
    words, _ = rx_play(backend, pulses, 9 + 14)
    assert words == list(bad[:8]) + [0xA005] + rx_words(Z.WAVINGZ_FRAME)


@model_only("a host that does not pop")
def test_zwave_rx_reports_an_overflow(backend):
    """Nothing popped during the frame: OUTQ (4 words) takes the first
    four octets, the rest are dropped; the report (bit 12, checksum still
    good: it covers the dropped octets) waits for room."""
    words, _ = rx_play(backend, Z.frame_pulses(Z.WAVINGZ_FRAME), 5, pop=False)
    assert words == list(Z.WAVINGZ_FRAME[:4]) + [0x9000 | 13]


# -------------------------------------------------------------- together
@model_only("both ends on one wire: the RTL runs each end alone")
@pytest.mark.parametrize("rate", ["R2", "R1"])
def test_zwave_tx_and_rx_together(backend, rate):
    """zwave_tx on thread 0 sends the waving-z frame and then the ACK
    MPDU; OUT0 is wired to IN1, zwave_rx on thread 1 at the same rate:
    both frames reported good, octet for octet."""
    bench = bench_for(backend)
    bench.add(Z.Wire("OUT0", "IN1"))
    loom = boot(backend, bench, tx=rate, rx=rate)
    frames = [Z.WAVINGZ_FRAME, ACK_MPDU]
    want = rx_words(frames[0]) + rx_words(frames[1])
    todo = header(frames[0], rate) + header(frames[1], rate)
    budget = 100_000 + int(sum(frame_clocks(f, rate) for f in frames))
    words = feed(bench, loom, todo, RX, lambda w: len(w) >= len(want), budget)
    assert words == want
    assert loom.pop(TX, 2) == [13, 10]
