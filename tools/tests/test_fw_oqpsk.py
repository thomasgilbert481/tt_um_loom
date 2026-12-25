"""L3-OQPSK: the IEEE 802.15.4 2450 MHz O-QPSK PHY (baseband chips).

``firmware/oqpsk_tx.loom`` (thread 0 the I rail on OUT0, thread 1 the
framer, thread 3 the Q rail on OUT1) is assembled, loaded and driven
through ``tools.loomhost.Loom``. ``tools.protomodels.oqpsk`` is the
reference, written from IEEE Std 802.15.4-2006: :class:`~oqpsk.IQLine`
records both rails, checks every I edge against the I chip grid, every Q
edge against the Q grid (6.5.2.4's Tc delay) and the chip rate against
6.5.3.2's +-40 ppm, and decodes the PPDU by correlation against Table 24
(:func:`~oqpsk.decode_chips`).

Expected numbers come from the standard and ``docs/SEMANTICS.md``: each
rail's tick is 2Tc and SEMANTICS 6.10 lands every staged edge on its
tick's exact clock, so every I edge is within one clock of the grid of the
tick the program runs; the Q grid starts 23 clocks after the I grid (the
X-cycle phase of threads 0 and 3, SEMANTICS 2, and the slots the program
counts), against 6.5.2.4's Tc = 22.73 clocks at 22 ns.

Clock: 22 ns (45.45 MHz), the signed-off clock: Tc = 22.73 clocks, the
tick 45 + 116/256 (2Tc, 31 ppm fast). One model scenario runs at 50 MHz.
``firmware/oqpsk_rx.loom`` (thread 2; I on IN0, Q on IN1) runs at a tenth
of the real chip rate (its header says why): Tc = 212 clocks, its tick
106. :class:`~oqpsk.IQSource` plays model PPDUs into it with wrong chips,
a Q offset error and a chip-rate error; one scenario wires the
transmitter, run at the receiver's rate, to it.

RTL time: three scenarios, 8.3 ms simulated (377 k clocks with the image
loads): the transmitter's example frame (7.2.1.9's MHR as a 5-octet PSDU,
22 symbols, 352 us), its two back-to-back frames, and the receiver's
example frame. The rest run on the model only.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import oqpsk as O
from tools.protomodels.ieee802154 import Wire
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
IMEM = 512
TXI, FRAMER, TXQ = 0, 1, 3                      # threads
CLK22 = 1e9 / 22                                # the signed-off clock
TC22 = O.chip_clocks(CLK22)                     # 22.73 clocks
TC50 = O.chip_clocks(50e6)                      # 25.0
EXAMPLE_MHR = [0x02, 0x00, 0x6A]                # 7.2.1.9's worked example
MPDU = [0x41, 0x88, 0x2C, 0xCD, 0xAB, 0xFF, 0xFF, 0x34, 0x12, 0x4C, 0x6F, 0x6F, 0x6D]
Q_OFFSET = 23                                   # clocks, the program's I-to-Q grid offset

_PROGRAMS = {}


def program(name):
    if name not in _PROGRAMS:
        _PROGRAMS[name] = assemble_file(FIRMWARE / (name + ".loom"), isa=ISA,
                                        strict=True)
    return _PROGRAMS[name]


def make_bench(backend):
    """FIFOs, the deadline latch, the bit engine (CRC), the data memory,
    512 words; the RTL has them all."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD", "BE", "DMEM"), imem_words=IMEM)
    return backend.bench()


def tick(clocks):
    """``(TICK_INT, TICK_FRAC)`` for a tick of ``clocks`` (SEMANTICS 4)."""
    p = int(round(clocks * 256))
    return p >> 8, p & 0xFF


def run_tc(tc):
    """Tc as the program runs it: half its 2Tc tick."""
    ti, tf = tick(2 * tc)
    return (ti + tf / 256) / 2


def boot_tx(backend, bench, tc):
    loom = backend.loom(bench, isa=ISA)
    loom.load(program("oqpsk_tx").words)
    ti, tf = tick(2 * tc)
    for t in (TXI, TXQ):
        loom.write_csr(t, "TICK_INT", ti)
        loom.write_csr(t, "TICK_FRAC", tf)
    loom.run([TXI, FRAMER, TXQ])
    return loom


def frame_clocks(psdu_len, tc):
    return 2 * (O.PREAMBLE_OCTETS + 2 + psdu_len) * O.NCHIP * tc


def tx_frames(backend, tc, mpdus):
    """Send each MPDU (the program appends the FCS); return the line, the
    host reports and the loom once every report is in."""
    bench = make_bench(backend)
    line = bench.add(O.IQLine("OUT0", "OUT1"))
    loom = boot_tx(backend, bench, tc)
    for m in mpdus:
        loom.push(FRAMER, [len(m) + 2] + list(m))  # waits while INQ is full
    budget = 20_000 + int(sum(frame_clocks(len(m) + 2, tc) for m in mpdus))
    reports, spent = [], 0
    while len(reports) < len(mpdus) and spent < budget:
        bench.step(2048)
        spent += 2048
        reports += loom.pop_available(FRAMER)
    return bench, line, loom, reports


def check_tx(line, tc, mpdus):
    """Every edge on its rail's grid at the program's tick (I within one
    clock; Q within 1.5, the 23-clock offset against Tc), the chip rate
    within 40 ppm of 2 Mchip/s, every frame chip for chip the model's
    PPDU, decoded with no wrong chip and a good FCS."""
    rt = run_tc(tc)
    assert line.check(rt, tol_i=1.0, tol_q=1.5, nominal=tc) == []
    starts = line.starts(rt)
    assert len(starts) == len(mpdus)
    for t0, m in zip(starts, mpdus):
        psdu = O.with_fcs(m)
        want = O.ppdu_chips(psdu)
        assert line.chips_at(t0, rt, len(want) // O.NCHIP) == want
    frames = line.frames(rt)
    assert [f.psdu for f in frames] == [O.with_fcs(m) for m in mpdus]
    for f in frames:
        assert f.fcs_ok and f.chip_errors == 0 and f.problems == [] and f.reserved == 0


# ------------------------------------------------------- the model alone
def test_oqpsk_model_table_and_correlation():
    """Table 24 as typed has the structure 6.5.2.3 states (cyclic shifts
    by 4 chips, conjugation of the odd chips), symbol 0 is the sequence
    11011001110000110101001000101110, any two sequences differ in at
    least 12 chips, so 5 wrong chips a symbol still decode."""
    assert O.table_structure_ok()
    assert "".join(map(str, O.CHIPS[0])) == "11011001110000110101001000101110"
    assert O.min_distance() == 12
    psdu = O.with_fcs(EXAMPLE_MHR)
    chips = O.ppdu_chips(psdu)
    assert len(chips) == 2 * (4 + 2 + 5) * 32
    assert chips[:8 * 32] == list(O.CHIPS[0]) * 8             # Table 19
    assert chips[8 * 32:10 * 32] == list(O.CHIPS[7] + O.CHIPS[10])  # 0xA7, low nibble first
    f = O.decode_chips(O.flip_chips(chips, 5, seed=3))
    assert f.psdu == psdu and f.fcs_ok and f.chip_errors == 5 and f.problems == []


# ------------------------------------------------------- the transmitter
def test_oqpsk_tx_example_frame(backend):
    """22 ns: 7.2.1.9's example MHR as a 5-octet PSDU. Both rails chip for
    chip the model's PPDU (even chips on I, odd on Q), every I edge within
    one clock of the I grid, every Q edge 23 clocks after the I grid (Tc
    is 22.73), the chip rate within 40 ppm, the host gets L back."""
    bench, line, loom, reports = tx_frames(backend, TC22, [EXAMPLE_MHR])
    check_tx(line, TC22, [EXAMPLE_MHR])
    assert reports == [5]
    offs = line.q_offsets(run_tc(TC22))
    assert offs and all(abs(o - Q_OFFSET) <= 1.0 for o in offs)
    assert abs(sum(offs) / len(offs) - TC22) < 1.0
    assert line.edges[0][-1][1] == 0 and line.edges[1][-1][1] == 0
    assert loom.badop() == 0


def test_oqpsk_tx_two_frames_back_to_back(backend):
    """22 ns: a 15-octet data frame, then the example ACK, pushed together
    (the host waits on a full INQ). Both chip for chip, both reports."""
    mpdus = [MPDU, EXAMPLE_MHR]
    bench, line, loom, reports = tx_frames(backend, TC22, mpdus)
    check_tx(line, TC22, mpdus)
    assert reports == [15, 5]


@model_only("the longest PSDU, 127 octets: 194 k clocks of line, a rate check")
def test_oqpsk_tx_longest_frame(backend):
    """22 ns: aMaxPHYPacketSize, 127 octets (125 from the host). Over 266
    symbols the I edges stay on the program's grid and the chip rate is
    within 6.5.3.2's 40 ppm of 2 Mchip/s."""
    mpdu = [(7 * k + 3) & 0xFF for k in range(125)]
    bench, line, loom, reports = tx_frames(backend, TC22, [mpdu])
    check_tx(line, TC22, [mpdu])
    assert reports == [127]


@model_only("a second clock, 50 MHz: Tc is 25 clocks, the tick exact")
def test_oqpsk_tx_50mhz(backend):
    """50 MHz: tick 50 (2Tc exact). The Q offset is still 23 clocks (Tc is
    25 here), inside the 1.5-clock grid tolerance only at 22 ns, so the Q
    grid is checked with 2.5 clocks; I edges exact."""
    bench, line, loom, reports = tx_frames(backend, TC50, [EXAMPLE_MHR])
    rt = run_tc(TC50)
    assert line.check(rt, tol_i=0.0, tol_q=2.5, nominal=TC50) == []
    assert [f.psdu for f in line.frames(rt)] == [O.with_fcs(EXAMPLE_MHR)]
    assert set(line.q_offsets(rt)) == {Q_OFFSET}
    assert reports == [5]


@model_only("a length check with nothing on the line")
def test_oqpsk_tx_refuses_bad_lengths(backend):
    """Lengths 1 and 128 are outside 2..127 (6.3.3, Table 22): refused
    (0xA000), both lines stay low; a 2-octet PSDU (the FCS of nothing)
    still goes out."""
    bench = make_bench(backend)
    line = bench.add(O.IQLine("OUT0", "OUT1"))
    loom = boot_tx(backend, bench, TC22)
    loom.push(FRAMER, [1, 128])
    assert loom.pop(FRAMER, 2) == [0xA000, 0xA000]
    assert line.edges == ([], [])
    loom.push(FRAMER, [2])
    bench.step(int(frame_clocks(2, TC22)) + 4000)
    assert loom.pop(FRAMER, 1) == [2]
    assert [f.psdu for f in line.frames(run_tc(TC22))] == [[0, 0]]


@model_only("a host that stops feeding octets")
def test_oqpsk_tx_late_octet_is_reported(backend):
    """L = 10 but only 3 octets: the frame still goes out at its length,
    zeros in place of the missing octets and the FCS inverted, so the
    model's decoder rejects it, and the report is 0x4000 | 10."""
    bench = make_bench(backend)
    line = bench.add(O.IQLine("OUT0", "OUT1"))
    loom = boot_tx(backend, bench, TC22)
    loom.push(FRAMER, [10, 1, 2, 3])
    assert loom.pop(FRAMER, 1, max_polls=4000) == [0x4000 | 10]
    f = line.frames(run_tc(TC22))
    assert len(f) == 1 and f[0].length == 10 and f[0].psdu[:8] == [1, 2, 3, 0, 0, 0, 0, 0]
    assert not f[0].fcs_ok and f[0].chip_errors == 0


# ------------------------------------------------------- the receiver
RX = 2                                          # thread
RX_TICK = 106                                   # Tc / 2: the program's proved floor
RX_TC = 2 * RX_TICK                             # 212 clocks a chip, 214 kchip/s at 22 ns


def boot_rx(backend, bench, loom=None):
    loom = loom or backend.loom(bench, isa=ISA)
    loom.load(program("oqpsk_rx").words)
    loom.write_csr(RX, "TICK_INT", RX_TICK)
    loom.write_csr(RX, "TICK_FRAC", 0)
    return loom


def rx_words(psdu, worst):
    """What the receiver's header says it reports for ``psdu``."""
    return list(psdu) + [0x8000 | worst << 8 | len(psdu)]


def collect(bench, loom, until, budget, chunk=4096):
    """Step, popping OUTQ[RX] as it fills, until ``until(words)``."""
    words, spent = [], 0
    while spent < budget and not until(words):
        bench.step(chunk)
        spent += chunk
        words += loom.pop_available(RX)
    return words


def rx_play(backend, chips, *, tc=RX_TC, q_skew=0.0, ppm=0.0, frames=1):
    """Play ``chips`` into the receiver; return the words it reported."""
    bench = make_bench(backend)
    src = bench.add(O.IQSource("IN0", "IN1"))
    loom = boot_rx(backend, bench)
    loom.run([RX])
    src.play(chips, tc, q_skew=q_skew, ppm=ppm, lead=2000)
    ends = lambda w: sum(1 for x in w if x & 0x8000) >= frames
    return collect(bench, loom, ends, int(len(chips) * tc) + 40_000)


def test_oqpsk_rx_from_model_source(backend):
    """22 ns, Tc 212 clocks: 7.2.1.9's example MHR as a 5-octet PSDU from
    the model, 3 of 32 chips wrong in every symbol after the first (the
    receiver syncs on the first symbol's c0): all five octets, and an end
    word with W = 3 and L = 5."""
    psdu = O.with_fcs(EXAMPLE_MHR)
    chips = O.flip_chips(O.ppdu_chips(psdu), 3, seed=2, skip_symbols=1)
    assert rx_play(backend, chips) == rx_words(psdu, 3)


@model_only("5 wrong chips a symbol, a 15-octet frame: 300 k clocks")
def test_oqpsk_rx_five_chip_errors(backend):
    """5 wrong chips in every symbol after the first, the most Table 24's
    distance of 12 always corrects: every octet right, W = 5."""
    psdu = O.with_fcs(MPDU)
    chips = O.flip_chips(O.ppdu_chips(psdu), 5, seed=7, skip_symbols=1)
    assert O.decode_chips(chips).psdu == psdu
    assert rx_play(backend, chips) == rx_words(psdu, 5)


@pytest.mark.parametrize("q_skew", [-100, 100])
@model_only("the Q offset window, a sweep point each")
def test_oqpsk_rx_tolerates_q_offset_error(backend, q_skew):
    """The Q rail 100 clocks early or late against 6.5.2.4's Tc (0.47 Tc):
    tolerated, the frame decodes clean (W = 0)."""
    psdu = O.with_fcs(EXAMPLE_MHR)
    assert rx_play(backend, O.ppdu_chips(psdu), q_skew=q_skew) == rx_words(psdu, 0)


@model_only("a 50 MHz clock and a 40 ppm chip-rate error")
def test_oqpsk_rx_chip_rate_error(backend):
    """The source 40 ppm fast and 40 ppm slow (6.5.3.2's limits) over a
    15-octet frame: every octet right."""
    psdu = O.with_fcs(MPDU)
    for ppm in (40, -40):
        assert rx_play(backend, O.ppdu_chips(psdu), ppm=ppm) == rx_words(psdu, 0)


@model_only("transmitter and receiver together: 300 k clocks")
def test_oqpsk_loopback_tx_to_rx(backend):
    """oqpsk_tx at the receiver's rate (its tick 2Tc = 424 clocks), OUT0
    wired to IN0 and OUT1 to IN1: the 15-octet frame arrives whole. The
    transmitter's Q offset stays 23 clocks at this rate (Tc is 212), and
    the receiver tolerates that."""
    bench = make_bench(backend)
    bench.add(Wire("OUT0", "IN0"))
    bench.add(Wire("OUT1", "IN1"))
    line = bench.add(O.IQLine("OUT0", "OUT1"))
    loom = backend.loom(bench, isa=ISA)
    loom.load(program("oqpsk_rx").words)            # both images, then the ticks
    loom.load(program("oqpsk_tx").words)
    ti, tf = tick(2 * RX_TC)
    for t in (TXI, TXQ):
        loom.write_csr(t, "TICK_INT", ti)
        loom.write_csr(t, "TICK_FRAC", tf)
    loom.write_csr(RX, "TICK_INT", RX_TICK)
    loom.write_csr(RX, "TICK_FRAC", 0)
    loom.run([TXI, FRAMER, RX, TXQ])
    todo = [len(MPDU) + 2] + MPDU
    words, spent = [], 0
    while spent < 400_000 and not any(x & 0x8000 for x in words):
        st = loom.fifo_status(FRAMER)              # feed INQ only into free room,
        room = st["depth"] - st["inq"]
        if todo and room > 0:                       # so OUTQ[RX] is popped meanwhile
            loom.push(FRAMER, todo[:room])
            todo = todo[room:]
        bench.step(4096)
        spent += 4096
        words += loom.pop_available(RX)
    assert words == rx_words(O.with_fcs(MPDU), 0)
    assert loom.pop(FRAMER, 1) == [15]
