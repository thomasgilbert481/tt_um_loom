"""L3 for the Philips RC-MM infrared programs, on the model and the RTL.

``firmware/rcmm_tx.loom`` (thread 0, LED = OUT0) makes the 36 kHz carrier and
the RC-MM envelope itself; ``firmware/rcmm_rx.loom`` (RX = IN0) decodes a
receiver module's output and tells 12-, 24- and 32-bit messages apart. The
reference is ``tools.protomodels.rcmm``, written from SB-Projects' RC-MM
page, Linux's ir-rcmm-decoder.c and IRremoteESP8266's ir_RCMM.cpp and its
tests (Philips's document is not public). The carrier analyser,
``TsopModel`` and ``IrSource`` are ``ir_nec``'s.

Expected values come from those sources and the program headers' stated
choices, never from what the model or the RTL did:

* transmitter: the carrier within 0.1 % of 36 kHz in every burst, duty 1/3,
  15 carrier cycles in the header burst and 6 in every symbol and final
  burst, every burst-start to burst-start time within 0.2 % of the sources'
  mark plus space (15 + 10 periods, 6 + 10/16/22/28), the symbols decoded by
  Linux's rules equal to IRremoteESP8266's test messages, and 1000 periods
  (27.778 ms) from one message's start to the next;
* receiver: the report words of the program header for 12-, 24- and 32-bit
  messages, IRremoteESP8266's real Issue 281 capture replayed at its
  measured widths, and a symbol space outside Linux's +-83 us rejected.

Time scale. At 45.45 MHz the transmitter's tick (a third of a carrier
period) is 420 + 213/256 clocks and the receiver's (one period) 1262 + 128/256;
a 32-bit message is about 16 ms, 730 k clocks. The RTL scenarios run the same
programs on a board clocked at 1.728 MHz, where the ticks are exactly 16 and
48 clocks: the same waveform in microseconds, 26.3 times fewer clocks. The
45.45 MHz bodies are ``model_only``.

The PHY-GL-SDF candidate is ``test_rcmm_loopback_12bit``. Every body here is
named ``test_rcmm_*``: test/test_fw.py collects the bodies of all modules
into one namespace.
"""

import pytest

from tools.loomasm import assemble_file, assemble_text
from tools.loomisa import REPO, load
from tools.protomodels import ir_nec as N
from tools.protomodels import rcmm as R
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
IMEM = 512


class Board:
    """A clock and the tick values the program headers give for it."""

    def __init__(self, name, clock_hz, tx_tick, rx_tick):
        self.name, self.clock_hz = name, float(clock_hz)
        self.tx_tick, self.rx_tick = tx_tick, rx_tick

    def cycles(self, us):
        return int(round(us * self.clock_hz / 1e6))

    def __repr__(self):
        return self.name


B1728 = Board("1728kHz", 1_728_000, (16, 0), (48, 0))
B45 = Board("45MHz", 45_450_000, (420, 213), (1262, 128))


def program(name, thread=0):
    """A program from ``firmware/``, moved to ``thread`` if asked."""
    path = FIRMWARE / (name + ".loom")
    if thread == 0:
        return assemble_file(path, isa=ISA, strict=True)
    text = path.read_text(encoding="utf-8")
    assert text.count(".thread 0") == 1
    text = text.replace(".thread 0", ".thread %d" % thread)
    return assemble_text(text, name + ".loom", isa=ISA, imem_words=IMEM, strict=True)


def ir_bench(backend):
    """The FIFOs, the deadline latch and the 512-word memory; the RTL has
    them all and ``RtlBench`` takes neither keyword."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD"), imem_words=IMEM)
    return backend.bench()


def start(backend, bench, loads):
    """Load ``[(program, thread, (TICK_INT, TICK_FRAC))]`` and run the threads."""
    loom = backend.loom(bench, isa=ISA)
    words = {}
    for prog, _, _ in loads:
        words.update(prog.words)
    loom.load(words)
    for _, thread, (tint, tfrac) in loads:
        loom.write_csr(thread, "TICK_INT", tint)
        loom.write_csr(thread, "TICK_FRAC", tfrac)
    loom.run([thread for _, thread, _ in loads])
    return loom


def words_for(value, nbits):
    """The host words of a message (both program headers: the transmitter
    takes them, the receiver reports them)."""
    if nbits == 12:
        return [0x4000 | (value & 0xFFF)]
    if nbits == 24:
        return [0x8000 | (value >> 16 & 0xFF), value & 0xFFFF]
    return [0xC000, value >> 16 & 0xFFFF, value & 0xFFFF]


# ------------------------------------------------------------ transmitter
CARRIER_TOL = 0.001
TX_TOL = 0.002


def tx_setup(backend, board):
    bench = ir_bench(backend)
    rec = bench.add(N.EdgeRecorder("OUT0"))
    loom = start(backend, bench, [(program("rcmm_tx"), 0, board.tx_tick)])
    return bench, loom, rec


def edges_of(msgs):
    """Carrier edges in the messages ``[(value, nbits)]``."""
    return sum(2 * (R.HEADER_MARK + R.SYMBOL_MARK * (n // 2 + 1)) for _, n in msgs)


def tx_run(bench, rec, board, edges, budget_ms):
    """Run until ``edges`` edges have gone out and the line has been low 2 ms."""
    quiet = board.cycles(2000)
    done = lambda: (len(rec.edges) >= edges
                    and bench.cycle - rec.edges[-1][0] > quiet)
    assert bench.run_until(done, board.cycles(budget_ms * 1000), every=256), (
        "%d of %d edges after %d ms" % (len(rec.edges), edges, budget_ms))


def groups(ca):
    """The bursts grouped into messages: a space over 5 ms separates two
    (the longest space inside a message is 778 us)."""
    out, cur = [], [ca.bursts[0]]
    for a, b in zip(ca.bursts, ca.bursts[1:]):
        if ca.us(b.start - a.end) > 5000:
            out.append(cur)
            cur = []
        cur.append(b)
    out.append(cur)
    return out


def check_tx(rec, board, msgs):
    """Every message of ``msgs`` ``[(value, nbits)]`` on the pin, against the
    sources: carrier, duty, cycles per burst, start-to-start times, the
    decoded value. Returns the carrier analysis."""
    ca = N.CarrierAnalysis(rec.edges, board.clock_hz)
    for b in ca.bursts:
        assert abs(ca.frequency(b) / R.CARRIER_HZ - 1) <= CARRIER_TOL, ca.frequency(b)
        assert abs(ca.duty(b) - 1 / 3.0) <= 0.01, ca.duty(b)
    got = groups(ca)
    assert len(got) == len(msgs), [len(g) for g in got]
    for bursts, (value, nbits) in zip(got, msgs):
        syms = R.symbols(value, nbits)
        assert [b.cycles for b in bursts] == \
            [R.HEADER_MARK] + [R.SYMBOL_MARK] * (len(syms) + 1)
        nominal = [R.HEADER_MARK + R.HEADER_SPACE] + \
            [R.SYMBOL_MARK + R.SYMBOL_SPACE[v] for v in syms]
        for k, (a, b) in enumerate(zip(bursts, bursts[1:])):
            us = ca.us(b.start - a.start)
            assert abs(us / R.periods(nominal[k]) - 1) <= TX_TOL, (k, us, nominal[k])
        pulses = []
        for a, b in zip(bursts, bursts[1:] + [None]):
            pulses.append((N.MARK, ca.us(a.end - a.start)))
            if b is not None:
                pulses.append((N.SPACE, ca.us(b.start - a.end)))
        m = R.decode_pulses(pulses)
        assert m is not None and (m.nbits, m.value) == (nbits, value)
    return ca


GRID_PATH_CLOCKS = 27 * 4 + 3      # program header: 27 slots after a WAITD's grace


def check_grid(ca, board, first, second):
    """Message ``second`` starts 1000 periods after message ``first``, late
    only by the whole ticks the program header's 27-slot path spans (none
    when it fits in one tick, as at 45.45 MHz)."""
    tick = board.tx_tick[0] + board.tx_tick[1] / 256.0
    starts = [g[0].start for g in groups(ca)]
    late = starts[second] - starts[first] - 3 * R.REPEAT_PERIODS * tick
    assert -1 <= late <= tick * (GRID_PATH_CLOCKS // tick) + 1, late


def test_rcmm_model_matches_sources():
    """The model against IRremoteESP8266's expected send strings (test lines
    17-21 and 26-30) and its real Issue 281 capture (lines 242-254)."""
    def text(pulses):
        return "".join(("m%d" if lv == N.MARK else "s%d") % int(us) for lv, us in pulses)
    assert text(R.encode(0xE0A600, 24)) == (
        "m416s277" "m166s777m166s611m166s277m166s277"
        "m166s611m166s611m166s444m166s611m166s277m166s277m166s277m166s277" "m166")
    assert text(R.encode(0x28E0A600, 32)) == (
        "m416s277" "m166s277m166s611m166s611m166s277m166s777m166s611m166s277m166s277"
        "m166s611m166s611m166s444m166s611m166s277m166s277m166s277m166s277" "m166")
    m = R.decode_pulses(R.from_raw(R.ISSUE_281_RAW))
    assert (m.nbits, m.value) == (32, R.ISSUE_281_VALUE)
    for value, nbits in ((0x600, 12), (0xE0A600, 24), (0x28E0A600, 32)):
        m = R.decode_pulses(R.encode(value, nbits))
        assert (m.nbits, m.value) == (nbits, value)


def test_rcmm_tx_32bit(backend):
    """IRremoteESP8266's 32-bit test message 0x28E0A600 at the 1.728 MHz
    board: carrier, duty, cycles per burst, every start-to-start time, the
    value decoded by Linux's rules."""
    bench, loom, rec = tx_setup(backend, B1728)
    loom.push(0, words_for(0x28E0A600, 32))
    tx_run(bench, rec, B1728, edges_of([(0, 32)]), 30)
    check_tx(rec, B1728, [(0x28E0A600, 32)])
    assert loom.badop() == 0


@model_only("three messages on the 27.778 ms grid: 75 ms, about 130 k clocks; the 32-bit body runs on the RTL")
def test_rcmm_tx_12_24_32_grid(backend):
    """A 12-, a 24- and a 32-bit message queued at once go out bit for bit,
    each 1000 carrier periods after the one before; a word with length bits
    00 is dropped."""
    bench, loom, rec = tx_setup(backend, B1728)
    msgs = [(0x600, 12), (0xE0A600, 24), (0x28E0A600, 32)]
    loom.push(0, [0x0123] + words_for(*msgs[0]))
    loom.push(0, words_for(*msgs[1]) + words_for(*msgs[2]))
    tx_run(bench, rec, B1728, edges_of(msgs), 90)
    ca = check_tx(rec, B1728, msgs)
    check_grid(ca, B1728, 0, 1)
    check_grid(ca, B1728, 1, 2)
    assert loom.badop() == 0


@model_only("45.45 MHz with the real tick: 2.6 M clocks")
def test_rcmm_tx_45mhz(backend):
    """The real tick at the signed-off clock: a 12-bit message of all ones
    (every space the longest) and a 32-bit one of all zeros (every space the
    shortest), on the grid."""
    bench, loom, rec = tx_setup(backend, B45)
    msgs = [(0xFFF, 12), (0x00000000, 32)]
    loom.push(0, words_for(*msgs[0]) + words_for(*msgs[1]))
    tx_run(bench, rec, B45, edges_of(msgs), 60)
    ca = check_tx(rec, B45, msgs)
    check_grid(ca, B45, 0, 1)
    assert loom.badop() == 0


# --------------------------------------------------------------- receiver
I_HEAD, I_SPACE = 8, 4                  # program header: error word bits
E_SHORT, E_LONG, E_LEN = 1, 2, 3


def err(n, item, fault):
    return n << 8 | item | fault


def rx_setup(backend, board, thread=0):
    bench = ir_bench(backend)
    src = bench.add(N.IrSource("IN0", board.clock_hz, gap_us=5_000.0))
    loom = start(backend, bench, [(program("rcmm_rx", thread), thread, board.rx_tick)])
    return bench, loom, src


def rx_feed(bench, loom, src, board, lists, thread=0):
    """Send the pulse lists 5 ms apart (the first after 2 ms of idle line);
    after each, run 2 ms more (the end of a message is decided 37 periods
    after its final mark) and collect the reports, so OUTQ never fills."""
    out = []
    for i, pulses in enumerate(lists):
        src.send(pulses, at=bench.cycle + board.cycles(2000) if i == 0 else None)
        assert bench.run_until(lambda: not src.busy, board.cycles(200_000), every=256)
        bench.step(board.cycles(2_000))
        out += loom.pop_available(thread)
    return out


def with_space(pulses, symbol, us):
    """``pulses`` with the space after symbol ``symbol``'s mark set to ``us``."""
    out = list(pulses)
    out[3 + 2 * symbol] = (N.SPACE, us)
    return out


def hexes(words):
    return [hex(w) for w in words]


def test_rcmm_rx_12_and_32(backend):
    """IRremoteESP8266's 12-bit 0x600 and a 32-bit message of every symbol
    value (0x1B1B_E4E4) at nominal timing, reported in the header's words."""
    bench, loom, src = rx_setup(backend, B1728)
    got = rx_feed(bench, loom, src, B1728,
                  [R.encode(0x600, 12), R.encode(0x1B1BE4E4, 32)])
    assert got == words_for(0x600, 12) + words_for(0x1B1BE4E4, 32), hexes(got)
    assert loom.badop() == 0


def test_rcmm_rx_space_outside_tolerance(backend):
    """A symbol space 100 us short of a 00 (beyond Linux's 83 us) is an error
    after the one symbol before it; a space 120 us longer than a 11 ends the
    message after three symbols, a length that is not 6, 12 or 16; a message
    after each is received whole."""
    bench, loom, src = rx_setup(backend, B1728)
    good = R.encode(0x0A5, 12)                       # symbols 0 0 2 2 1 1
    got = rx_feed(bench, loom, src, B1728, [
        with_space(good, 1, R.periods(10) - 100.0), good,
        with_space(R.encode(0xFFF, 12), 3, R.periods(28) + 120.0), good])
    assert got == [err(1, I_SPACE, E_SHORT), words_for(0x0A5, 12)[0],
                   err(3, 0, E_LEN), words_for(0x0A5, 12)[0]], hexes(got)


@model_only("the real capture and the 24-bit vectors: the 12- and 32-bit bodies run on the RTL")
def test_rcmm_rx_vectors_and_real_capture(backend):
    """IRremoteESP8266's 24-bit 0xE0A600 at nominal timing (top bits 1110, a
    mode SB-Projects does not list: reported raw), an OEM message (000011,
    customer 100000 as SB-Projects gives for Nokia's 9800 series, payload
    0x5A5), and the real Issue 281 capture at its measured widths."""
    bench, loom, src = rx_setup(backend, B1728)
    oem = 0b000011 << 18 | 0b100000 << 12 | 0x5A5
    got = rx_feed(bench, loom, src, B1728, [
        R.encode(0xE0A600, 24), R.encode(oem, 24), R.from_raw(R.ISSUE_281_RAW)])
    assert got == (words_for(0xE0A600, 24) + words_for(oem, 24)
                   + words_for(R.ISSUE_281_VALUE, 32)), hexes(got)
    f = R.fields((got[2] & 0xFF) << 16 | got[3], 24)
    assert (f["customer"], f["payload"]) == (0b100000, 0x5A5)


@model_only("timing margins, six 32-bit messages: the window edges are model checks")
def test_rcmm_rx_windows(backend):
    """Symbol spaces 2.4 periods (67 us) inside Linux's +-83 us on both
    sides are accepted; a receiver-module distortion that lengthens every
    mark by 4 periods (111 us; the header allows marks of 2 to 11) and
    shortens the space after it by as much is accepted (the program times
    mark start to mark start); a 15 us glitch in a space is ignored; a
    symbol mark of 12 periods is an error after the two symbols before it."""
    bench, loom, src = rx_setup(backend, B1728)
    value = 0x1B1BE4E4
    base = R.encode(value, 32)
    d = R.periods(2.4)
    early = [(lv, us - d if (lv == N.SPACE and k > 1) else us)
             for k, (lv, us) in enumerate(base)]
    late = [(lv, us + d if (lv == N.SPACE and k > 1) else us)
            for k, (lv, us) in enumerate(base)]
    tsop = N.tsop_distort(base, R.periods(4))
    glitchy = N.glitch(base, N.start_of(base, 5) + 100.0, 15.0)
    longmark = list(base)
    longmark[6] = (N.MARK, R.periods(12))
    longmark[7] = (N.SPACE, longmark[7][1] - R.periods(6))
    got = rx_feed(bench, loom, src, B1728, [early, late, tsop, glitchy, longmark, base])
    w = words_for(value, 32)
    assert got == w * 4 + [err(2, 0, E_LONG)] + w, hexes(got)


@model_only("45.45 MHz with the real tick: 1.5 M clocks")
def test_rcmm_rx_45mhz(backend):
    """The real tick at the signed-off clock: a 12-bit message and the
    Issue 281 capture."""
    bench, loom, src = rx_setup(backend, B45)
    got = rx_feed(bench, loom, src, B45,
                  [R.encode(0xA5C, 12), R.from_raw(R.ISSUE_281_RAW)])
    assert got == words_for(0xA5C, 12) + words_for(R.ISSUE_281_VALUE, 32), hexes(got)


# ---------------------------------------------------------------- loopback
def test_rcmm_loopback_12bit(backend):
    """The transmitter (thread 0, OUT0) through a receiver-module model to
    the receiver (thread 1, IN0) at the 1.728 MHz board: a 12-bit message
    sent is the 12-bit message reported. The module model passes 6-cycle
    bursts (td = 3 periods; see the program headers on receiver modules)."""
    bench = ir_bench(backend)
    tsop = bench.add(N.TsopModel("OUT0", "IN0", B1728.clock_hz, td=3.0,
                                 delta=1.0, f0=R.CARRIER_HZ))
    loom = start(backend, bench, [(program("rcmm_tx"), 0, B1728.tx_tick),
                                  (program("rcmm_rx", 1), 1, B1728.rx_tick)])
    loom.push(0, words_for(0x9C3, 12))
    end = bench.cycle + B1728.cycles(10_000)
    bench.run_until(lambda: bench.cycle >= end, end - bench.cycle + 1, every=256)
    assert loom.pop_available(1) == words_for(0x9C3, 12)
    assert len(tsop.events) == 2 * 8
    assert loom.badop() == 0
