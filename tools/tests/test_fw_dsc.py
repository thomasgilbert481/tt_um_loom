"""L3 for the VHF DSC (ITU-R M.493-16) programs, on the model and the RTL.

``firmware/dsc_tx.loom`` (TX = OUT0 the 1 300 / 2 100 Hz FSK square wave,
KEY = OUT1, DATA = OUT2 the bit stream) takes a call's information
characters from the host, builds the whole emission in memory (dot
pattern, phasing, DX and RX copies, ECC, three EOS) and sends it;
``firmware/dsc_rx.loom`` (RX = IN0, a data slicer's output) finds the
phasing, merges each character's two copies, checks the ten-unit code and
the ECC, and reports to the host. The reference is
``tools.protomodels.dsc``, written from M.493-16 Annex 1 (cited there):
its ``slots``/``line_bits`` give the emission the transmitter must send,
``afsk_edges`` the ideal phase-continuous wave, ``receive`` an independent
decoder.

Expected values come from the recommendation (Table A1-1's code, sec 1.2.1's
interleave, sec 3's dot pattern and phasing, secs 9 and 10's EOS and ECC,
sec 1.3.2's tones and rate) and from the program headers' stated tick and
word formats, never from what the model or the RTL did.

Time. The transmitter counts 273 ticks a bit. At the signed-off 45.45 MHz a
real bit (1/1200 s) is 37 875 clocks, TICK_INT 138 + 188/256; a distress
alert is 540 bits, 20 M clocks, beyond both backends in a test. So:
``test_dsc_tx_distress_alert`` runs the real program at its proved floor
(TICK_INT 101, a bit in 27 573 clocks) on both backends for the first 11
bits, every edge checked to the clock, then halts it and reads back the
whole emission it built in memory, word for word against the model;
``test_dsc_tx_real_rate`` runs 40 bits at the real tick on the model with
the bit time and both tones measured against sec 1.3.2; the whole-call and
loopback scenarios run the same code with the oscillator's resolution cut
from 273 to 21 ticks a bit (the K and HALF constants, stated per scenario),
where an edge can no longer fall exactly on a tick and is checked to within
one tick of the ideal wave.

Every body here is named ``test_dsc_*``: test/test_fw.py collects the
bodies of all modules into one namespace.
"""

from fractions import Fraction

import pytest

from tools.loomasm import assemble_file, assemble_text
from tools.loomisa import REPO, load
from tools.protomodels import dsc as D
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
IMEM = 512
F_CLK = 45.45e6                     # the signed-off clock
K = 273                             # ticks a bit (dsc_tx header)
REAL_INT, REAL_FRAC = 138, 188      # dsc_tx header, 45.45 MHz
TX_TICK = 101                       # dsc_tx's proved floor (.tick)
DOTW = 0x2AA                        # ten dot bits, B first
LAST_FLAG = 0x8000                  # host word bit 15: the EOS
COARSE_K = 21                       # the reduced-resolution variant

ALERT = D.distress_alert("211234560", 101, "0525000132", "1234")
# A routine individual call (Table A1-4.9.1); the six frequency characters
# are digit pairs carried as given, not interpreted (dsc model docstring).
CALL = D.individual_call("366123450", "211234560", [90, 0, 16, 90, 0, 16])


def program(name, thread=0, coarse=False):
    """A program from ``firmware/``, moved to ``thread`` if asked; with
    ``coarse`` the transmitter's oscillator resolution is cut to 21 ticks
    a bit (K = 21, HALF = 6 K, the steps unchanged)."""
    text = (FIRMWARE / (name + ".loom")).read_text(encoding="utf-8")
    if coarse:
        for old, new in (("K       = 273", "K       = %d" % COARSE_K),
                         ("HALF    = 1638", "HALF    = %d" % (6 * COARSE_K))):
            assert text.count(old) == 1
            text = text.replace(old, new)
    if thread:
        assert text.count(".thread 0") == 1
        text = text.replace(".thread 0", ".thread %d" % thread)
    return assemble_text(text, name + ".loom", isa=ISA, imem_words=IMEM, strict=True)


def new_bench(backend):
    """FIFOs, the deadline latch and the data memory; the RTL has them all."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD", "DMEM"), imem_words=IMEM)
    return backend.bench()


def start(backend, bench, loads, ticks):
    """Load ``[(program, thread)]``, give thread t ``ticks[t]`` =
    (TICK_INT, TICK_FRAC), run them."""
    loom = backend.loom(bench, isa=ISA)
    words = {}
    for prog, _ in loads:
        words.update(prog.words)
    loom.load(words)
    for _, thread in loads:
        tint, tfrac = ticks[thread]
        loom.write_csr(thread, "TICK_INT", tint)
        loom.write_csr(thread, "TICK_FRAC", tfrac)
    loom.run([thread for _, thread in loads])
    return loom


def host_words(info):
    """dsc_tx's host words: one per character, bit 15 on the EOS."""
    return list(info[:-1]) + [info[-1] | LAST_FLAG]


def feed(bench, loom, thread, words, done, budget):
    """Push ``words`` into INQ[thread] only into free room, then run until
    ``done()`` or ``budget`` clocks."""
    words, end = list(words), bench.cycle + budget
    while words and bench.cycle < end:
        st = loom.fifo_status(thread)
        free = st["depth"] - st["inq"]
        if free > 0:
            loom.push(thread, words[:free])
            words = words[free:]
        bench.step(256)
    assert not words
    return bench.run_until(done, max(1, end - bench.cycle), every=64)


def tx_setup(backend, tick=(TX_TICK, 0), coarse=False, thread=0):
    bench = new_bench(backend)
    tx, key, data = (bench.add(D.Recorder(p)) for p in ("OUT0", "OUT1", "OUT2"))
    loom = start(backend, bench, [(program("dsc_tx", thread, coarse), thread)],
                 {thread: tick})
    return bench, loom, tx, key, data


def stream_words(info):
    """The emission buffer the header describes: two dot words, every slot's
    ten-bit word in air order, the end marker."""
    return [DOTW, DOTW] + [D.word(s) for _, s in D.slots(info)] + [LAST_FLAG]


def stream_at():
    """dsc_tx's emission buffer: the label after its code (header, Memory)."""
    return program("dsc_tx").symbols["STREAM"]


def check_edges(edges, ideal, tick_clocks, k, nbits, tol):
    """``edges`` (cycle, level) against the ideal wave's crossings before
    bit ``nbits``: the first crossing fixes the offset, every other must
    land within ``tol`` clocks of offset + t * k * tick. Returns the
    offset (the cycle of the ideal wave's time 0)."""
    want = [(t, lv) for t, lv in ideal if t < nbits]
    got = edges[:len(want)]
    assert [lv for _, lv in got] == [lv for _, lv in want]
    per = Fraction(tick_clocks) * k             # clocks a bit, exact
    c0 = got[0][0] - want[0][0] * per
    worst = max(abs(c - (c0 + t * per)) for (c, _), (t, _) in zip(got, want))
    assert worst <= tol, worst
    return float(c0)


def data_leads(data_edges, c0, bitc, tick, nbits):
    """Every DATA change in the first ``nbits`` bits comes after its bit
    boundary's decision tick and no later than the wave's boundary (header:
    DATA leads the tone by less than one tick)."""
    for c, _ in data_edges:
        b = round((c - c0) / bitc)
        if b < nbits:
            assert 0 <= c0 + b * bitc - c <= tick, (c, b)


# ------------------------------------------------------------ transmitter
def test_dsc_tx_distress_alert(backend):
    """A VHF distress alert (Table A1-4.1: 112, self-ID, nature 101, the
    coordinates, UTC, 100, EOS 127). The real program at its proved floor,
    TICK_INT 101 (a bit in 27 573 clocks), for the first 11 bits (the dot
    pattern and the first ten-bit word, past the first LD): every tone edge
    exactly on its tick of the ideal phase-continuous wave (B = 2 100 Hz,
    Y = 1 300 Hz), DATA the bits. Then the thread is halted and the whole
    emission it built in memory is read back: the two dot words, every
    slot of Fig. A1-1b's sequence as its ten-bit word, the end marker."""
    n = 11
    bench, loom, tx, key, data = tx_setup(backend)
    bitc = K * TX_TICK
    assert feed(bench, loom, 0, host_words(ALERT), lambda: bool(key.edges), 200_000)
    bench.step(n * bitc + 4 * TX_TICK)
    loom.halt([0])
    bits = D.line_bits(ALERT)
    assert tx.edges[0][1] == 1                      # the wave starts high
    c0 = check_edges(tx.edges[1:], D.afsk_edges(bits[:n]), TX_TICK, K, n, 0)
    assert key.edges[0][0] <= tx.edges[0][0] <= c0
    assert D.sample(data.edges, c0, bitc, n) == bits[:n]
    data_leads(data.edges, c0, bitc, TX_TICK, n)
    want = stream_words(ALERT)
    assert loom.read_imem(stream_at(), len(want)) == want


def test_dsc_tx_individual_call_stream(backend):
    """A routine individual call (Table A1-4.9.1: 120, address, category
    100, self-ID, telecommands 100 and 126, six frequency characters, EOS
    117): the emission the program builds before the first bit, read back
    when KEY rises (the load phase only, a few thousand clocks)."""
    bench, loom, tx, key, data = tx_setup(backend)
    assert feed(bench, loom, 0, host_words(CALL), lambda: bool(key.edges), 200_000)
    loom.halt([0])
    want = stream_words(CALL)
    got = loom.read_imem(stream_at(), len(want))
    assert got == want
    slots = D.slots(CALL)
    # Fig. A1-1b's tail: DX EOS, RX G2, DX ECC, RX G3, DX EOS, RX EOS, DX EOS, RX ECC
    eos, e = CALL[-1], D.ecc(CALL)
    assert slots[-8:] == [("DX", eos), ("RX", CALL[-3]), ("DX", e), ("RX", CALL[-2]),
                          ("DX", eos), ("RX", eos), ("DX", eos), ("RX", e)]
    assert D.receive(D.line_bits(CALL))["info"] == CALL


@model_only("40 bits at the real 45.45 MHz tick, 1.5 M clocks; the RTL runs "
            "the same code at TICK_INT 101 in test_dsc_tx_distress_alert")
def test_dsc_tx_real_rate(backend):
    """The header's real tick, TICK_INT 138 + 188/256 at 45.45 MHz: 40 bits
    (the dot pattern and two phasing characters). Every edge within one
    clock of the ideal wave on the fractional tick grid; the bit rate from
    the first to the last edge within sec 1.3.2's 1 200 bit/s +- 30 in
    10^6; every half-period inside a run of equal bits gives its tone
    within sec 1.3.2's +-10 Hz of 1 300 Hz (Y) or 2 100 Hz (B)."""
    n = 40
    tick = REAL_INT + REAL_FRAC / 256
    bench, loom, tx, key, data = tx_setup(backend, (REAL_INT, REAL_FRAC))
    assert feed(bench, loom, 0, host_words(ALERT), lambda: bool(key.edges), 200_000)
    bench.step(int(n * K * tick) + 4 * REAL_INT)
    bits = D.line_bits(ALERT)
    ideal = [(t, lv) for t, lv in D.afsk_edges(bits[:n]) if t < n]
    check_edges(tx.edges[1:], ideal, tick, K, n, 1)
    got = tx.edges[1:1 + len(ideal)]
    span = (got[-1][0] - got[0][0]) / float(ideal[-1][0] - ideal[0][0])
    assert abs(F_CLK / span / D.RATE_VHF - 1) <= D.RATE_TOL
    seen = set()
    for (c1, _), (c2, _), (t1, _), (t2, _) in zip(got, got[1:], ideal, ideal[1:]):
        run = bits[int(t1):-(-t2.numerator // t2.denominator)]
        if len(set(run)) == 1:
            f = F_CLK / (2 * (c2 - c1))
            assert abs(f - (D.F_Y if run[0] else D.F_B)) <= D.TONE_TOL, (t1, f)
            seen.add(run[0])
    assert seen == {0, 1}


@model_only("a whole distress alert, 540 bits, about 1.2 M clocks")
def test_dsc_tx_whole_alert_coarse(backend):
    """The whole distress alert at TICK_INT 101 with the oscillator cut to
    21 ticks a bit (stated in the module docstring): DATA carries exactly
    the model's bit stream (dot pattern, phasing, both diversity copies,
    EOS, ECC, EOS, EOS, the RX copy of the ECC last); every tone edge within
    one tick of the ideal wave; TX ends low and KEY drops after the last
    bit; the reference receiver decodes the call with a good ECC."""
    bench, loom, tx, key, data = tx_setup(backend, coarse=True)
    bitc = COARSE_K * TX_TICK
    bits = D.line_bits(ALERT)
    assert feed(bench, loom, 0, host_words(ALERT),
                lambda: len(key.edges) >= 2, len(bits) * bitc + 300_000)
    c0 = check_edges(tx.edges[1:], D.afsk_edges(bits), TX_TICK, COARSE_K,
                     len(bits), TX_TICK)
    assert D.sample(data.edges, c0, bitc, len(bits)) == bits
    data_leads(data.edges, c0, bitc, TX_TICK, len(bits))
    end = c0 + len(bits) * bitc
    assert tx.level == 0 and tx.edges[-1][0] <= end + TX_TICK
    assert key.edges[1][0] >= end and key.edges[1][1] == 0
    got = D.receive(D.sample(data.edges, c0, bitc, len(bits)))
    assert got["info"] == ALERT and got["ecc_ok"] and not got["errors"]


@pytest.mark.parametrize("n", [3])
def test_dsc_tx_first_bits(backend, n):
    """The gate-level candidate: the distress alert's load phase and its
    first three bits at TICK_INT 101 (B, Y, B of the dot pattern: both
    tones and two tone changes), every edge on its exact tick."""
    bench, loom, tx, key, data = tx_setup(backend)
    assert feed(bench, loom, 0, host_words(ALERT), lambda: bool(key.edges), 200_000)
    bench.step(n * K * TX_TICK + 2 * TX_TICK)
    bits = D.line_bits(ALERT)
    c0 = check_edges(tx.edges[1:], D.afsk_edges(bits[:n]), TX_TICK, K, n, 0)
    assert D.sample(data.edges, c0, K * TX_TICK, n) == bits[:n]


# --------------------------------------------------------------- receiver
RX_THREAD = 2
RX_TICK = 34                        # dsc_rx's proved floor (.tick)
RX_REAL = (2367, 48)                # dsc_rx header, 45.45 MHz
TPB = 16                            # dsc_rx: ticks a bit
LOST, FROM_RX, ECC_WORD, ECC_BAD, ECC_LOST = 0x0100, 0x0200, 0x8000, 0x8100, 0x8180


def expected_words(got):
    """dsc_rx's OUTQ words (header, Result format) for the reference
    receiver's decode ``got``."""
    word = lambda sym, src: LOST if sym is None else (FROM_RX | sym if src == "RX" else sym)
    out = [word(*got["fs"][0]), word(*got["fs"][1])]     # both copies (sec 4.2)
    out += [word(*c) for c in got["chars"][1:]]
    e = got["ecc"]
    ok = got["ecc_ok"] and got["fs"][0][0] is not None   # the ECC uses DX 6's copy
    out.append(ECC_LOST if e is None else (ECC_WORD | e if ok else ECC_BAD | e))
    return out


def rx_run(backend, bits, bit_clocks, flips=(), tick=(RX_TICK, 0), lead=3000):
    """Drive ``bits`` on IN0 at ``bit_clocks`` (after ``lead`` clocks of
    idle 0) into dsc_rx on thread 2; return the host words up to the ECC
    word."""
    bench = new_bench(backend)
    src = bench.add(D.LineSource("IN0", bits, bench.cycle + lead, bit_clocks, flips))
    loom = start(backend, bench, [(program("dsc_rx"), RX_THREAD)], {RX_THREAD: tick})
    src.start = bench.cycle + lead
    got, end = [], bench.cycle + lead + int(len(bits) * bit_clocks) + 200_000
    while not (got and got[-1] & 0x8000) and bench.cycle < end:
        bench.run_until(lambda: False, 4096)
        got += loom.pop_available(RX_THREAD)
    return got


def corrupt(bits, slot, bit, dots=D.DOTS_VHF):
    """The index of bit ``bit`` of slot ``slot`` in a line_bits stream."""
    return dots + 10 * slot + bit


def test_dsc_rx_distress_alert(backend):
    """The distress alert's clean bit stream at the scaled bit (16 ticks of
    TICK_INT 34, 544 clocks): every character from its DX copy, the ECC
    good (sec 10.2)."""
    bits = D.line_bits(ALERT)
    want = expected_words(D.receive(bits))
    assert want == ALERT[:1] + ALERT + [ECC_WORD | D.ecc(ALERT)]
    assert rx_run(backend, bits, TPB * RX_TICK) == want


def test_dsc_rx_copy_recovered(backend):
    """One bit wrong in four DX copies (the second format specifier, the
    nature of distress, a coordinate, the EOS) and in one RX copy: each
    character is taken from its other copy (sec 1.2.1) and the ECC is still
    good."""
    bits = D.line_bits(ALERT)
    dx = lambda k: 2 * k
    flips = [corrupt(bits, dx(7), 3), corrupt(bits, dx(13), 0), corrupt(bits, dx(16), 9),
             corrupt(bits, dx(22), 5), corrupt(bits, dx(10) + 5, 2)]
    line = [b ^ (i in flips) for i, b in enumerate(bits)]
    ref = D.receive(line)
    want = expected_words(ref)
    assert ref["info"] == ALERT and ref["ecc_ok"]
    assert sum(1 for w in want if w & FROM_RX) == 4   # fs copy 2, nature, coordinate, EOS
    assert rx_run(backend, bits, TPB * RX_TICK, flips) == want


def ecc_line(info, e):
    """``line_bits(info)`` with a wrong ECC ``e`` in both its copies."""
    out = list(D.line_bits(info, 0))
    for i, (_, s) in enumerate(D.slots(info)):
        if i in (2 * (len(D.dx_chars(info)) - 3), 2 * len(D.dx_chars(info)) - 1):
            assert s == D.ecc(info)
            out[10 * i:10 * i + 10] = D.encode(e)
    return [j & 1 for j in range(D.DOTS_VHF)] + out


def test_dsc_rx_bad_ecc(backend):
    """The individual call with a wrong ECC in both copies (the characters
    all good): reported as 0x8100 | e (sec 10.2, 10.3)."""
    e = D.ecc(CALL) ^ 0x11
    bits = ecc_line(CALL, e)
    ref = D.receive(bits)
    assert ref["info"] == CALL and ref["ecc"] == e and not ref["ecc_ok"]
    want = expected_words(ref)
    assert want[-1] == ECC_BAD | e
    assert rx_run(backend, bits, TPB * RX_TICK) == want


@model_only("the lost-character path is untimed code; 290 k clocks")
def test_dsc_rx_lost_character(backend):
    """Both copies of one coordinate character wrong: it is reported lost
    (0x0100) and the ECC verdict is 0x8100 | e, the ECC itself good."""
    bits = D.line_bits(ALERT)
    flips = [corrupt(bits, 2 * 15, 1), corrupt(bits, 2 * 15 + 5, 6)]
    line = [b ^ (i in flips) for i, b in enumerate(bits)]
    ref = D.receive(line)
    want = expected_words(ref)
    assert ref["errors"] == [15] and want.count(LOST) == 1
    assert want[-1] == ECC_BAD | D.ecc(ALERT)
    assert rx_run(backend, bits, TPB * RX_TICK, flips) == want


@model_only("two runs of a whole distress alert, about 600 k clocks")
@pytest.mark.parametrize("ppm", [-5000, 5000])
def test_dsc_rx_sender_off_rate(backend, ppm):
    """A sender 0.5 % slow or fast (167 times sec 1.3.2's 30 in 10^6): the
    early/late gate follows it through the whole call."""
    bits = D.line_bits(ALERT)
    got = rx_run(backend, bits, TPB * RX_TICK * (1 + ppm * 1e-6))
    assert got == expected_words(D.receive(bits))


class Wire(D.Model):
    """OUT2 (DATA) to IN0 through one register, as a board wire."""

    def __init__(self):
        self.src, self.dst, self.level = D.pad_of("OUT2"), D.pad_of("IN0"), 0

    def drive(self, drive, cycle):
        drive.set(self.dst, self.level)

    def observe(self, lines):
        self.level = lines.get(self.src)


@model_only("two programs through a whole distress alert, about 1.2 M clocks")
def test_dsc_tx_rx_loopback(backend):
    """dsc_tx on thread 0 (oscillator cut to 21 ticks a bit, TICK_INT 101: a
    bit in 2 121 clocks) and dsc_rx on thread 2 at the same bit time (16
    ticks of 132 + 144/256 clocks), DATA wired to RX: the call the host
    sends is the call the host reads back, ECC good. Then the individual
    call through the same pair, to show the receiver returns to hunting."""
    bench = new_bench(backend)
    bench.add(Wire())
    key = bench.add(D.Recorder("OUT1"))
    loom = start(backend, bench, [(program("dsc_tx", coarse=True), 0),
                                  (program("dsc_rx"), RX_THREAD)],
                 {0: (TX_TICK, 0), RX_THREAD: (132, 144)})
    for info in (ALERT, CALL):
        got, words = [], host_words(info)
        end = bench.cycle + (len(info) + 12) * 20 * COARSE_K * TX_TICK + 200_000
        while not (got and got[-1] & 0x8000) and bench.cycle < end:
            st = loom.fifo_status(0)
            n = st["depth"] - st["inq"]
            if words and n > 0:
                loom.push(0, words[:n])
                words = words[n:]
            bench.run_until(lambda: False, 4096)
            got += loom.pop_available(RX_THREAD)
        assert not words
        assert got == list(info[:1]) + list(info) + [ECC_WORD | D.ecc(info)]


# ---------------------------------------------------- tables and arithmetic
def test_dsc_code_table():
    """Table A1-1's printed examples (B = 0, Y = 1, bit 1 first): 00 is
    BBBBBBBYYY, 01 YBBBBBBYYB, 125 YBYYYYYBBY, 126 BYYYYYYBBY, 127
    YYYYYYYBBB; every single-bit error in any of the 128 words is detected
    (sec 1.1.1's count of B elements); the programs' constants are the
    model's words."""
    yb = lambda w: [1 if c == "Y" else 0 for c in w]
    for s, w in ((0, "BBBBBBBYYY"), (1, "YBBBBBBYYB"), (125, "YBYYYYYBBY"),
                 (126, "BYYYYYYBBY"), (127, "YYYYYYYBBB")):
        assert D.encode(s) == yb(w)
    for s in range(128):
        for i in range(10):
            bad = D.encode(s)
            bad[i] ^= 1
            assert not D.decode_char(bad)[1]
    rx = program("dsc_rx").symbols
    assert [rx[n] for n in ("DXW", "W117", "W122", "W127")] == \
        [D.word(s) for s in (125, 117, 122, 127)]
    img = program("dsc_rx").words
    assert [img[rx["PHT"] + i] for i in range(8)] == [D.word(104 + i) for i in range(8)]
    assert program("dsc_tx").symbols["DOTW"] == sum(b << i for i, b in
                                                    enumerate(D.line_bits(ALERT)[:10]))


def test_dsc_tick_arithmetic():
    """The headers' real-rate ticks at 45.45 MHz: dsc_tx's 273 ticks of 138
    + 188/256 clocks are within sec 1.3.2's 30 in 10^6 of 1/1200 s, and its
    tones (13 and 21 units of a 1638-unit half-cycle a tick) are 1 300 and
    2 100 Hz times the same factor (well within +-10 Hz); dsc_rx's 16 ticks
    of 2367 + 48/256 are 37 875 clocks exactly. 273 = 13 * 21 and 1638 =
    6 * 273: the two half-periods are whole ticks (126 and 78)."""
    tick = REAL_INT + REAL_FRAC / 256
    rate = F_CLK / (K * tick)
    assert abs(rate / D.RATE_VHF - 1) <= D.RATE_TOL
    for step, f in ((13, D.F_Y), (21, D.F_B)):
        tone = F_CLK / tick * step / 1638 / 2
        assert abs(tone - f) <= 0.05
        assert Fraction(1638, step).denominator == 1
    assert K == 13 * 21 and 1638 == 6 * K
    assert TPB * (RX_REAL[0] + RX_REAL[1] / 256) == F_CLK / D.RATE_VHF
