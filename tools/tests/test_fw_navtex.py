"""L3 for the NAVTEX (SITOR collective B-mode, CCIR 476 FEC) programs, on the
model and the RTL.

``firmware/navtex_tx.loom`` (TX = OUT0, KEY = OUT1) sends ITA2 combinations
from the host as 7-unit signals with time diversity, phasing first and idle
alphas at the end; ``firmware/navtex_rx.loom`` (RX = IN0) recovers the bit
clock, phases, pairs each DX signal with its RX repeat five slots later,
takes the unmutilated copy and reports to the host. The reference is
``tools.protomodels.navtex`` (ITU-R M.476-5, M.625-4 and M.540-2, cited in
its docstring): its ``emission`` gives the slot sequence the transmitter
must send, its ``receive`` decodes a line independently of the firmware,
its ``LineSource`` drives the receiver.

Expected values come from the recommendations (100 Bd, seven elements a
signal, bit position 1 first, B = 0 and Y = 1, the repeat five slots after
the first copy, phasing 2 in DX and phasing 1 in RX, the end alphas in DX
only, the receiver's choice rule of M.625 4.3 and 4.6.5) and from the
program headers' stated tick and word formats, never from what the model or
the RTL did. The transmitter's edges are latched (SEMANTICS 6.10), so every
bit must be exactly 16 ticks, to the clock.

Time. The programs count 16 ticks a bit. At the signed-off 45.45 MHz a real
bit (10 ms) is 454 500 clocks, TICK_INT 28406 and TICK_FRAC 64; a NAVTEX
message with its 10 s of phasing is about 6 G clocks, beyond both backends.
So most scenarios run on a scaled bit: TICK_INT 10 for the transmitter (its
proved floor, a bit in 160 clocks) and the receiver's own floor for it,
stated per scenario; the program logic is the same at any rate, only the
tick changes. ``test_navtex_tx_real_rate`` runs the transmitter at the real
tick on the model with every bit time checked against 10 ms and M.476's 30
in 10^6. The NAVTEX phasing (10 s) is shortened to 16 pairs (M.625 4.4.2's
minimum) or fewer on the scaled scenarios, stated per scenario.

Every body here is named ``test_navtex_*``: test/test_fw.py collects the
bodies of all modules into one namespace.
"""

import pytest

from tools.loomasm import assemble_file, assemble_text
from tools.loomisa import REPO, load
from tools.protomodels import baudot as B
from tools.protomodels import navtex as N
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
IMEM = 512
TPB = 16                            # ticks a bit (both headers)
F_CLK = 45.45e6                     # the signed-off clock
REAL_INT, REAL_FRAC = 28406, 64     # 10 ms / 16 at 45.45 MHz (headers)
TX_TICK = 10                        # the transmitter's proved floor
PHASE_CMD, END_CMD = 0x8000, 0x4000  # host words (navtex_tx header)
MSG = N.navtex_text("S", "A", 1, "HI\r\n")


def program(name, thread=0):
    """A program from ``firmware/``, moved to ``thread`` if asked."""
    path = FIRMWARE / (name + ".loom")
    if thread == 0:
        return assemble_file(path, isa=ISA, imem_words=IMEM, strict=True)
    text = path.read_text(encoding="utf-8")
    assert text.count(".thread 0") == 1
    text = text.replace(".thread 0", ".thread %d" % thread)
    return assemble_text(text, name + ".loom", isa=ISA, imem_words=IMEM, strict=True)


def new_bench(backend):
    """FIFOs, the deadline latch and the data memory (LD); the RTL has them all."""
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


def feed_run(bench, loom, thread, words, done, budget, chunk=1024):
    """Keep INQ[thread] topped up from ``words`` (only into free room) while
    running until ``done()`` holds with every word sent, or ``budget``
    clocks pass."""
    words, end = list(words), bench.cycle + budget
    while True:
        if words:
            st = loom.fifo_status(thread)
            free = st["depth"] - st["inq"]
            if free > 0:
                loom.push(thread, words[:free])
                words = words[free:]
        if not words and done():
            return True
        if bench.cycle >= end:
            return False
        bench.run_until(done if not words else (lambda: False),
                        max(1, min(chunk, end - bench.cycle)), every=64)


def tx_words(codes, pairs, end):
    """The transmitter's host words: phasing, the codes, the end."""
    return [PHASE_CMD | pairs] + list(codes) + [END_CMD | end]


# ------------------------------------------------------------ transmitter
def tx_setup(backend, tick=(TX_TICK, 0)):
    bench = new_bench(backend)
    tx, key = bench.add(N.Recorder("OUT0")), bench.add(N.Recorder("OUT1"))
    loom = start(backend, bench, [(program("navtex_tx"), 0)], {0: tick})
    return bench, loom, tx, key


def key_fell(key):
    return lambda: len(key.edges) >= 2 and key.edges[-1][1] == 0


def check_tx(tx, key, bit_clocks, slots):
    """The pin against the slot sequence the recommendations give
    (``N.emission``): every edge exactly on the bit grid, the line 0 after
    the last bit, the key high around the whole emission. Returns the
    sampled bits and the grid's first cycle."""
    bits = N.bits_of(s for _, s in slots)
    first_one = bits.index(1)
    c0 = tx.edges[0][0] - first_one * bit_clocks
    want, level = [], 0
    for i, b in enumerate(bits + [0]):
        if b != level:
            want.append((c0 + i * bit_clocks, b))
            level = b
    assert tx.edges == want, next((i, e, w) for i, (e, w) in
                                  enumerate(zip(tx.edges + [None] * len(want), want))
                                  if e != w)
    assert [lv for _, lv in key.edges] == [1, 0]
    assert key.edges[0][0] <= c0 and key.edges[1][0] >= c0 + len(bits) * bit_clocks
    return N.sample(tx.edges, c0, bit_clocks, len(bits)), c0


def test_navtex_tx_message(backend):
    """A NAVTEX message (M.540 Figure 1: ZCZC SA01, CR LF, the text, NNNN,
    CR LF LF) after 16 phasing pairs (M.625 4.4.2's minimum; NAVTEX's 10 s
    shortened, stated), with three end alphas (M.476 3.2.7.2). Scaled bit:
    TICK_INT 10, 160 clocks. Every edge on its exact clock; the reference
    receiver reads the message back."""
    codes = N.navtex_codes(MSG)
    bench, loom, tx, key = tx_setup(backend)
    bit = TX_TICK * TPB
    dx = N.dx_signals(codes, 16, 3)
    budget = (2 * len(dx) + 4) * N.SIGNAL_BITS * bit
    assert feed_run(bench, loom, 0, tx_words(codes, 16, 3), key_fell(key), budget)
    bits, _ = check_tx(tx, key, bit, N.emission(dx))
    events = N.receive(bits)
    assert events[0].kind == "sync" and events[-1].kind == "end"
    assert all(e.source == "DX" for e in events if e.kind == "char")
    assert N.text_of(events) == MSG


def slots_of(bits):
    """Received bits cut into signals (position 1 first), DX first."""
    n = len(bits) // N.SIGNAL_BITS
    return [sum(bits[N.SIGNAL_BITS * j + i] << i for i in range(N.SIGNAL_BITS))
            for j in range(n)]


@model_only("about 200 k clocks with a host pause in the middle; the message "
            "scenario covers the same code paths on the RTL except the empty-INQ fill")
def test_navtex_tx_break_fills_phasing(backend):
    """The host stops feeding in mid-message: the transmitter fills the DX
    positions with phasing signal 2 and the RX positions with phasing 1
    (M.625 4.6.2), and the stream stays a valid emission of the DX lane it
    sent (N.emission), with every character once in DX and once five slots
    later in RX."""
    first, second = N.navtex_codes("ZCZC "), B.encode("AB\r\n", state=B.LETTERS_CASE)[0]
    bench, loom, tx, key = tx_setup(backend)
    bit = TX_TICK * TPB
    loom.push(0, [PHASE_CMD | 4] + first)
    bench.step(30 * 2 * N.SIGNAL_BITS * bit)                # ~30 DX positions
    assert feed_run(bench, loom, 0, list(second) + [END_CMD | 3], key_fell(key),
                    20 * 2 * N.SIGNAL_BITS * bit)
    bits = N.sample(tx.edges, tx.edges[0][0], bit,
                    (key.edges[1][0] - tx.edges[0][0]) // bit)
    got = slots_of(bits)
    dx = got[0::2]
    assert [("DX" if i % 2 == 0 else "RX", s) for i, s in enumerate(got)] == N.emission(dx)
    traffic = [s for s in dx if s not in (N.REP, N.ALPHA)]
    assert traffic == [N.ENCODE[c] for c in first + second]
    gap = dx.index(N.ENCODE[second[0]]) - dx.index(N.ENCODE[first[-1]]) - 1
    assert gap > 20 and dx[dx.index(N.ENCODE[first[-1]]) + 1] == N.REP
    assert dx[-3:] == [N.ALPHA] * 3
    check_tx(tx, key, bit, N.emission(dx))


@model_only("3.2 M clocks at the real 45.45 MHz tick: about a minute on the model")
def test_navtex_tx_real_rate(backend):
    """The real rate at the signed-off clock: TICK_INT 28406, TICK_FRAC 64
    (headers) give a 10 ms bit (100 Bd, M.476 Annex 1 sec 1.2). The first
    signal (phasing signal 2, YBBYYBB) is checked bit by bit: every edge on
    the exact 454 500-clock grid, which is 10 ms to well inside M.476's 30
    parts in 10^6."""
    bench, loom, tx, key = tx_setup(backend, (REAL_INT, REAL_FRAC))
    loom.push(0, [PHASE_CMD | 1, END_CMD | 1])
    bit = TPB * (REAL_INT + REAL_FRAC / 256)
    assert bit == 454_500 and abs(bit / F_CLK - N.BIT_S) / N.BIT_S < 1e-9
    bench.run_until(lambda: len(tx.edges) >= 4, int(8 * bit), every=256)
    c0 = tx.edges[0][0]
    # YBBYYBB: Y at positions 1, 4, 5: edges at 0 (up), 1 (down), 3 (up), 5 (down)
    assert tx.edges[:4] == [(c0, 1), (c0 + bit, 0), (c0 + 3 * bit, 1), (c0 + 5 * bit, 0)]
    for (a, _), (b, _) in zip(tx.edges, tx.edges[1:4]):
        n = round((b - a) / bit)
        assert abs((b - a) / F_CLK - n * N.BIT_S) <= n * N.BIT_S * N.CLOCK_TOL
    assert key.edges[0] == (key.edges[0][0], 1) and key.edges[0][0] < c0


# --------------------------------------------------------------- receiver
RX_TICK = 48                        # the receiver's proved floor (header)
SYNC, ERR, FROM_RX, OVR, END, LOST = 0x8000, 0x100, 0x200, 0x400, 0xC000, 0xC001


def expected_words(events):
    """The receiver's report words (navtex_rx header) for reference events."""
    out = []
    for e in events:
        if e.kind == "char":
            out.append(ERR if e.sig is None else e.sig | (FROM_RX if e.source == "RX" else 0))
        else:
            out.append({"sync": SYNC, "end": END, "lost": LOST}[e.kind])
    return out


def dx_bit(k, i=0):
    """Bit index of element ``i`` of DX(k)'s first copy (slot 2k)."""
    return N.SIGNAL_BITS * 2 * k + i


def rx_bit(k, i=0):
    """Bit index of element ``i`` of DX(k)'s RX copy (slot 2k + 5)."""
    return N.SIGNAL_BITS * (2 * k + N.RX_LAG) + i


def rx_run(backend, bits, bit_clocks, flips=(), tick=(RX_TICK, 0), tail_pairs=4):
    """Drive ``bits`` (``flips`` inverted) into navtex_rx and collect every
    word it reports until ``tail_pairs`` pairs after the line goes quiet."""
    bench = new_bench(backend)
    loom = start(backend, bench, [(program("navtex_rx"), 0)], {0: tick})
    src = bench.add(N.LineSource("IN0", bits, bench.cycle + 997, bit_clocks, flips))
    end = src.end_cycle + tail_pairs * 2 * N.SIGNAL_BITS * bit_clocks
    got = []
    while bench.cycle < end:
        bench.run_until(lambda: False, min(8192, int(end - bench.cycle) + 1))
        got += loom.pop_available(0)
    return got


def corrupt_case():
    """A short emission with two mutilations (M.476 3.2.4.1, M.625 4.6.5):
    a single element of one character's DX copy (recovered from its RX
    copy) and one element of each copy of another (an error)."""
    codes = N.navtex_codes("ZCZC NA")
    pairs = 6
    dx = N.dx_signals(codes, pairs, 3)
    bits = N.bits_of(s for _, s in N.emission(dx))
    one, both = pairs + 2, pairs + 5                    # the first C, the space
    flips = {dx_bit(one, 3), dx_bit(both, 1), rx_bit(both, 6)}
    return bits, flips, one, both


def test_navtex_rx_recovers(backend):
    """Six phasing pairs (shortened, stated), "ZCZC NA" and three end
    alphas, with one character's DX copy mutilated and another's both
    copies: the receiver phases, takes the first from its RX copy, reports
    the second as an error, and ends (two DX alphas). Scaled bit: TICK_INT
    48, 768 clocks."""
    bits, flips, one, both = corrupt_case()
    sent = [0 if i not in flips else 1 for i in range(len(bits))]
    line = [b ^ s for b, s in zip(bits, sent)]
    want = expected_words(N.receive(line + [0] * 4 * 14))
    assert want.count(ERR) == 1 and sum(1 for w in want if w & FROM_RX) == 1
    assert want[0] == SYNC and want[-1] == END
    got = rx_run(backend, bits, RX_TICK * TPB, flips)
    assert got == want


def host_text(words):
    """The host's side of navtex_rx: Table 1 back to ITA2, then the shifts
    (baudot.decode); an error prints as "*" (M.625 4.6.5's user-defined
    error character)."""
    events = [N.Event("char", None if w == ERR else w & 0x7F) for w in words
              if w & 0x8000 == 0]
    return N.text_of(events)


@pytest.mark.parametrize("rate", [-0.01, -0.005, 0.0, 0.005, 0.01])
@model_only("a whole NAVTEX message, about 90 k bits of line model a run on the "
            "model; the short scenario covers the same code on the RTL")
def test_navtex_rx_message_off_rate(backend, rate):
    """A whole NAVTEX message (M.540 Figure 1) with 16 phasing pairs and 17
    end alphas (the 2 s of M.540 and M.625 4.6.7.1: 2 x 17 - 5 = 29
    consecutive alpha slots, 2.03 s), the sender's bit off by ``rate``
    (2 %, far outside M.476's 30 in 10^6) and starting at an odd phase: the
    early/late gate keeps the slot grid, every character comes from DX."""
    codes = N.navtex_codes(MSG)
    dx = N.dx_signals(codes, 16, 17)
    slots = N.emission(dx)
    run = [s for _, s in slots[-29:]]
    assert run == [N.ALPHA] * 29 and slots[-30][1] != N.ALPHA
    bits = N.bits_of(s for _, s in slots)
    got = rx_run(backend, bits, RX_TICK * TPB * (1 + rate) + 0.37)
    assert got == expected_words(N.receive(bits + [0] * 4 * 14))
    assert got[0] == SYNC and got[-1] == END
    assert host_text(got) == MSG


@model_only("a variant of the short scenario's line; the error path runs on the RTL there")
def test_navtex_rx_lost_after_cut(backend):
    """The emission stops in mid-message without the end signal: the
    receiver reads mutilated signals from the quiet line and returns to
    stand-by after four errors in a row (the program's count; M.625 4.6.6),
    after delivering every character whose copies arrived."""
    codes = N.navtex_codes("ZCZC NA01")
    dx = N.dx_signals(codes, 6, 0)
    bits = N.bits_of(s for _, s in N.emission(dx))
    want = expected_words(N.receive(bits + [0] * 10 * 14))
    assert want[-1] == LOST and want.count(ERR) == 3
    got = rx_run(backend, bits, RX_TICK * TPB, tail_pairs=10)
    assert got == want


class Wire(N.Model):
    """OUT0 to IN0 through one register, as a board wire seen by the pads."""

    def __init__(self):
        self.src, self.dst, self.level = N.pad_of("OUT0"), N.pad_of("IN0"), 0

    def drive(self, drive, cycle):
        drive.set(self.dst, self.level)

    def observe(self, lines):
        self.level = lines.get(self.src)


@model_only("two programs through a whole NAVTEX message, about 1.3 M clocks")
def test_navtex_tx_rx_loopback(backend):
    """navtex_tx on thread 2 (its words at 0x100) and navtex_rx on thread 0
    (155 words, into thread 1's quarter, which is not started), OUT0 wired
    to IN0, both at TICK_INT 48: the message the host sends is the message
    the host reads back."""
    codes = N.navtex_codes(MSG)
    bench = new_bench(backend)
    bench.add(Wire())
    key = bench.add(N.Recorder("OUT1"))
    loom = start(backend, bench, [(program("navtex_rx"), 0), (program("navtex_tx", 2), 2)],
                 {0: (RX_TICK, 0), 2: (RX_TICK, 0)})
    got, words, end = [], tx_words(codes, 16, 3), bench.cycle + 3_000_000
    while not (got and got[-1] == END) and bench.cycle < end:
        st = loom.fifo_status(2)                # feed only into free room
        n = st["depth"] - st["inq"]
        if words and n > 0:
            loom.push(2, words[:n])
            words = words[n:]
        bench.run_until(lambda: False, 4096)
        got += loom.pop_available(0)            # read as the host would
    assert not words
    assert got[0] == SYNC and all(w & (ERR | FROM_RX | OVR) == 0 for w in got[1:-1])
    assert host_text(got) == MSG
    assert [lv for _, lv in key.edges] == [1, 0]


# ---------------------------------------------------- tables and arithmetic
def test_navtex_table_and_ratio():
    """M.476 Table 1's ITA2 column is the ITA2 code of tools.protomodels.baudot
    (ITU-T S.1) for every letter, and the 7-unit code is constant ratio:
    the 32 traffic and 3 service signals are exactly the 35 seven-bit words
    with three Y elements, so no single error turns one into another."""
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    for no, ch in enumerate(letters):
        assert N.TABLE1[no][0] == B.lookup(ch)[0]
    assert [c for c, _ in N.TABLE1[26:31]] == [B.lookup(ch)[0] for ch in "\r\n"] + \
        [B.LTRS, B.FIGS, B.lookup(" ")[0]]
    every = {s for _, s in N.TABLE1} | {N.ALPHA, N.BETA, N.REP}
    assert every == {v for v in range(128) if bin(v).count("1") == 3}
    assert all(not N.valid(s ^ (1 << i)) for s in every for i in range(7))


def test_navtex_tick_arithmetic():
    """The headers' real-rate tick: 16 ticks of TICK_INT 28406 + 64/256 at
    45.45 MHz are 454 500 clocks, 10 ms exactly (100 Bd, M.476 Annex 1 sec
    1.2); a signal is 70 ms and the copies 280 ms apart (M.625 4.2)."""
    tick = REAL_INT + REAL_FRAC / 256
    assert REAL_INT < 1 << 16 and TPB * tick == 454_500
    assert abs(TPB * tick / F_CLK - N.BIT_S) < 1e-15
    assert abs(N.SIGNAL_S - 0.070) < 1e-12
    assert abs((N.RX_LAG - 1) * N.SIGNAL_S - N.GAP_S) < 1e-12
