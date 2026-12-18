"""L3-MM: the Maerklin-Motorola central and decoder, on the model and the RTL.

``firmware/mm_central.loom`` (thread 0, the track signal on OUT0) and
``firmware/mm_decoder.loom`` (thread 1, the track signal on IN0) are
assembled, loaded and driven through ``tools.loomhost.Loom``.
``tools.protomodels.mm.MmRx`` times every pulse the central sends and holds
it to the figures the model cites (a 208 us bit, a 26 us or 182 us high
part, the double send with its gap and pause; the figures marked unchecked
there are the brief's); ``MmPlayer`` plays copies, settable and faulty, into
the decoder; ``Wire`` joins OUT0 to IN0 for the two programs together.
Every body that takes a ``backend`` runs here on the golden model and under
cocotb on the RTL (``test/test_fw.py``).

Clocks. Every test runs at the signed-off 45.45 MHz. Both programs count
in 2 us ticks. ``REAL`` is the real rate: TICK_INT 90, TICK_FRAC 230 (90.898
clocks a tick), so a packet pair and its pause are about 590 k clocks; it
runs on the model only. ``FAST`` is the scaled build the RTL runs: a tick
of 16 clocks, so the line runs 5.68 times faster than a real track (a
program microsecond is 8 clocks). The programs are the same words; only
the tick changes, and every expected width is the same number of ticks.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import mm as M
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
IMEM = 512


class Board:
    """The tick the programs get, and the clocks in one program microsecond."""

    def __init__(self, name, tick_int, tick_frac, clocks_per_us):
        self.name, self.tick = name, (tick_int, tick_frac)
        self.cpu = clocks_per_us

    def clocks(self, us):
        return int(round(us * self.cpu))

    def __repr__(self):
        return self.name


REAL = Board("real", 90, 230, 45.45)     # 45.45 MHz, 2 us ticks
FAST = Board("fast", 16, 0, 8.0)         # 45.45 MHz, 16-clock ticks (scaled)

_PROGRAMS = {}


def program(name):
    if name not in _PROGRAMS:
        _PROGRAMS[name] = assemble_file(FIRMWARE / (name + ".loom"), isa=ISA,
                                        strict=True)
    return _PROGRAMS[name]


def make_bench(backend):
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD", "BE", "BEENC", "DMEM"),
                             imem_words=IMEM)
    return backend.bench()


def addr_word(bits):
    """The decoder's `addr`: the packet's bits 0..7 (its header)."""
    return M.host_words(bits)[0] >> 2


def boot(backend, bench, board, central=False, decoder=None):
    """Load the programs asked for (``decoder`` is the address packet's
    bits, or None), set their ticks, start them."""
    loom = backend.loom(bench, isa=ISA)
    threads = []
    if central:
        loom.load(program("mm_central"))
        threads.append(0)
    if decoder is not None:
        dec = program("mm_decoder")
        words = dict(dec.words)
        words[dec.symbols["addr"]] = addr_word(decoder)
        loom.load(words)
        threads.append(1)
    for t in threads:
        loom.write_csr(t, "TICK_INT", board.tick[0])
        loom.write_csr(t, "TICK_FRAC", board.tick[1])
    loom.run(threads)
    return loom


COUNTERS = ("cok", "cmis", "cbad", "clost")


def counters(loom):
    loom.halt()
    sym = program("mm_decoder").symbols
    return {name: loom.read_imem(sym[name])[0] for name in COUNTERS}


# Packets: MM1 locomotive 24 forward at step 7 with the function on; MM1
# locomotive 5 stopped; MM2 locomotive 24 backward at step 3 (Laserlicht
# lines 102-137 for every field).
A = M.loco_bits(24, True, 8)
B = M.loco_bits(5, False, 0)
C = M.mm2_bits(24, False, 4, forward=False)
X = M.loco_bits(24, False, 3)


def pair_us():
    return 2 * BITS_US + M.GAP_US + M.PAUSE_US


BITS_US = M.BITS * M.BIT_US


# ------------------------------------------------------- the central
def central_setup(backend, board):
    bench = make_bench(backend)
    rx = bench.add(M.MmRx("OUT0", clocks_per_us=board.cpu))
    return bench, rx, boot(backend, bench, board, central=True)


def run_copies(bench, rx, n, board):
    """Step until ``rx`` has ``n`` closed copies (the last needs 500 us of
    low after it)."""
    budget = board.clocks(n * (BITS_US + M.PAUSE_US) + 2000)
    assert bench.run_until(lambda: len(rx.closed()) >= n, budget, every=512), \
        [k.bits for k in rx.copies]


def test_mm_central_sends_a_packet_twice(backend):
    """FAST. One MM1 packet: two copies of its 18 bits, every high part
    26 or 182 us and every bit 208 us within 1 %, 1248 us of extra low
    between the copies."""
    board = FAST
    bench, rx, loom = central_setup(backend, board)
    loom.push(0, M.host_words(A))
    run_copies(bench, rx, 2, board)
    assert rx.packets() == [A, A]
    rx.check(0.01)
    k = rx.closed()[0]
    assert sorted(set(round(h, 3) for h in k.highs)) == [M.SHORT_US, M.LONG_US]
    assert loom.badop() == 0


@model_only("the real rate: two pairs are 1.2 M clocks; FAST runs the same words on the RTL")
def test_mm_central_at_the_real_rate(backend):
    """REAL, 45.45 MHz and 2 us ticks: an MM1 and an MM2 packet, each sent
    twice, every pulse within 0.1 % of its figure, the pause between the
    pairs at least 4160 us."""
    board = REAL
    bench, rx, loom = central_setup(backend, board)
    loom.push(0, M.host_words(A) + M.host_words(C))
    run_copies(bench, rx, 4, board)
    assert rx.packets() == [A, A, C, C]
    rx.check(0.001)
    assert M.decode(C).mm2 and M.decode(C).mm2_code == 10


@model_only("INQ empty; the RTL scenarios start with a packet queued")
def test_mm_central_holds_the_line_low_with_nothing_to_send(backend):
    """FAST. With INQ empty no packet is sent and OUT0 stays low; a packet
    pushed later goes out twice."""
    board = FAST
    bench, rx, loom = central_setup(backend, board)
    bench.step(board.clocks(20000))
    assert rx.copies == [] and bench.lines.get(("uo", 0)) == 0
    loom.push(0, M.host_words(B))
    run_copies(bench, rx, 2, board)
    assert rx.packets() == [B, B]
    rx.check(0.01)


# ------------------------------------------------------- the decoder
def decoder_setup(backend, board, address=A):
    bench = make_bench(backend)
    player = bench.add(M.MmPlayer("IN0", clocks_per_us=board.cpu))
    loom = boot(backend, bench, board, decoder=address)
    return bench, player, loom


def collect(bench, loom, board, us, chunk_us=3000):
    """Step ``us`` of program time, emptying OUTQ every ``chunk_us`` (less
    than a pair, so the host keeps a report's room)."""
    out, left = [], board.clocks(us)
    while left > 0:
        step = min(left, board.clocks(chunk_us))
        bench.step(step)
        left -= step
        out += loom.pop_available(1)
    return out


def play(bench, player, loom, board, pulses, lead_us=1200):
    """``lead_us`` of low (the decoder's 500 us hunt), then ``pulses``, then
    1000 us more; returns the reports as bit lists."""
    bench.step(board.clocks(lead_us))
    player.queue(pulses)
    total = sum(h + l for h, l in pulses) + 1000
    return M.parse_reports(collect(bench, loom, board, total))


def single(bits, after=M.PAUSE_US, **kw):
    return M.pair_pulses(bits, copies=1, pause=after, **kw)


def test_mm_decoder_pairs_copies_and_filters_the_address(backend):
    """FAST. A single copy of X (address 24, not repeated), then A twice,
    then B (address 5) twice: only A is reported; X counts as a mismatch
    against A (a single copy is never delivered), the B pair is received
    and not reported."""
    board = FAST
    bench, player, loom = decoder_setup(backend, board)
    pulses = (single(X, after=600.0) + M.pair_pulses(A, pause=600.0)
              + M.pair_pulses(B, pause=600.0))
    assert play(bench, player, loom, board, pulses) == [A]
    c = counters(loom)
    assert c == dict(cok=2, cmis=1, cbad=0, clost=0), c
    assert loom.badop() == 0


@model_only("the +-5 % central; the RTL runs the nominal widths")
@pytest.mark.parametrize("scale", [0.95, 1.05])
def test_mm_decoder_takes_a_central_off_by_five_percent(backend, scale):
    """REAL. Every width (high parts, bit, gap) scaled by 0.95 or 1.05: the
    MM1 and MM2 pairs are both reported, nothing dropped. (Five per cent is
    the brief's figure; no source gives a tolerance.)"""
    board = REAL
    bench, player, loom = decoder_setup(backend, board, address=C)
    kw = dict(short=M.SHORT_US * scale, long=M.LONG_US * scale, bit=M.BIT_US * scale,
              gap=M.GAP_US * scale, pause=M.PAUSE_US * scale)
    assert play(bench, player, loom, board,
                M.pair_pulses(A, **kw) + M.pair_pulses(C, **kw)) == [A, C]
    assert counters(loom) == dict(cok=2, cmis=0, cbad=0, clost=0)


@model_only("bad bits and gaps; the RTL runs the pairing and the filter")
def test_mm_decoder_drops_bad_bits_and_bad_gaps(backend):
    """FAST. A copy with a 4 us high part (under the 8 us floor), a copy
    with a 600 us high part, two copies 300 us apart (no 500 us gap): each
    counted in cbad; then single copies of A and X: X counts against A
    and the first copy of the A pair after it against X (cmis 2, as the
    pairing rule in the decoder's header has it); that pair is reported."""
    board = FAST
    bench, player, loom = decoder_setup(backend, board)
    pulses = (single(A, override={3: 4.0}) + single(A, override={7: 600.0})
              + M.pair_pulses(A, gap=300.0 - M.BIT_US + M.LONG_US)
              + single(A, after=700.0) + single(X, after=700.0)
              + M.pair_pulses(A))
    assert play(bench, player, loom, board, pulses) == [A]
    c = counters(loom)
    assert (c["cbad"], c["cmis"], c["cok"]) == (3, 2, 1), c


@model_only("OUTQ full; the RTL host empties OUTQ")
def test_mm_decoder_counts_pairs_lost_to_a_full_outq(backend):
    """FAST. Four pairs for the address and a host that reads nothing:
    two reports fill OUTQ (4 words), the other two are counted in clost."""
    board = FAST
    bench, player, loom = decoder_setup(backend, board)
    bench.step(board.clocks(1200))
    pulses = M.pair_pulses(A) * 4
    player.queue(pulses)
    bench.step(board.clocks(sum(h + l for h, l in pulses) + 1000))
    assert M.parse_reports(loom.pop_available(1)) == [A, A]
    c = counters(loom)
    assert (c["cok"], c["clost"]) == (4, 2), c


# ------------------------------------------------- the two together
def two_threads(backend, board, sends, address):
    """The central (thread 0) on OUT0, wired by the bench to the decoder
    (thread 1) on IN0; every packet in ``sends`` pushed at the start (two
    words each; INQ holds 4, so at most two packets) once the decoder has
    seen 500 us of low line (its hunt), as a decoder powered first does."""
    bench = make_bench(backend)
    bench.add(M.Wire("OUT0", "IN0"))
    rx = bench.add(M.MmRx("OUT0", clocks_per_us=board.cpu))
    loom = boot(backend, bench, board, central=True, decoder=address)
    bench.step(board.clocks(600))          # the decoder's 500 us hunt, line low
    loom.push(0, [w for d in sends for w in M.host_words(d)])
    reports = []
    budget = len(sends) * (2 * BITS_US + M.GAP_US + M.PAUSE_US) + 1000
    while len(rx.closed()) < 2 * len(sends) and budget > 0:
        reports += collect(bench, loom, board, 3000)
        budget -= 3000
    reports += collect(bench, loom, board, 600)
    assert rx.packets() == [d for d in sends for _ in (0, 1)]
    rx.check(0.01)
    return rx, M.parse_reports(reports), counters(loom)


def test_mm_central_and_decoder_on_two_threads(backend):
    """FAST. The central sends A twice; the decoder at A's address pairs
    the copies and reports A, nothing dropped."""
    rx, reports, c = two_threads(backend, FAST, [A], address=A)
    assert reports == [A]
    assert c == dict(cok=1, cmis=0, cbad=0, clost=0), c


@model_only("two packets, MM2 and another address; the RTL runs one")
def test_mm_central_and_decoder_mm2_and_another_address(backend):
    """FAST. B (address 5) then the MM2 packet C (address 24): the decoder
    at 24 receives both pairs and reports C whole, MM2 bits included."""
    rx, reports, c = two_threads(backend, FAST, [B, C], address=C)
    assert reports == [C] and M.decode(reports[0]).mm2_code == 10
    assert c == dict(cok=2, cmis=0, cbad=0, clost=0), c


# ------------------------------------------------------- the programs
@pytest.mark.parametrize("name, thread, words, pairs, bounded", [
    ("mm_central", 0, 53, 24, []),
    ("mm_decoder", 1, 96, 0, ["PUSH"]),
])
def test_mm_assembles_strict_with_no_diagnostic(name, thread, words, pairs, bounded):
    """L2-DEADLINE: the central's every edge pair proved at the declared
    8-clock tick; the decoder has no WAITD (it follows the line)."""
    prog = program(name)
    assert prog.diagnostics == []
    assert list(prog.threads) == [thread]
    report = prog.deadlines[thread]
    assert report.period == 8
    assert not report.infeasible and not report.unbounded
    assert len(report.pairs) == pairs
    assert [d.name for d in report.declarations] == bounded
    assert len(prog.words) == words


def test_mm_programs_fit_together():
    """Each program inside its own quarter of the 512-word memory."""
    ce, dec = program("mm_central"), program("mm_decoder")
    assert max(ce.words) < 128
    assert min(dec.words) == 128 and max(dec.words) < 256
    assert not ce.unstartable and not dec.unstartable


# ------------------------------------------------------ the model itself
def test_mm_model_encoding_follows_the_source():
    """Laserlicht lines 58-110: address 24 is trits 0 2 2 0 (00 10 10 00),
    the function trit 11, speed code 8 in the first bits of trits 5..8,
    least significant first; MM1 repeats each speed bit; decode inverts."""
    assert A[:8] == [0, 0, 1, 0, 1, 0, 0, 0]
    assert A[8:10] == [1, 1]
    assert A[10:] == [0, 0, 0, 0, 0, 0, 1, 1]
    for bits, addr, fn, s in ((A, 24, True, 8), (B, 5, False, 0), (X, 24, False, 3)):
        d = M.decode(bits)
        assert (d.address, d.function, d.speed_code, d.mm2, d.valid) == (addr, fn, s, False, True)
    d = M.decode(C)
    assert (d.address, d.speed_code, d.mm2, d.mm2_code) == (24, 4, True, 10)
    assert M.bits_of_words(*M.host_words(C)) == C
    assert M.trits_of_address(80) == [2, 2, 2, 2]


def test_mm_model_receiver_checks_the_widths():
    """A nominal pair passes ``MmRx.check``; a 30 us short high fails it."""
    from tools.protomodels.bench import Lines

    def feed(pulses):
        rx = M.MmRx("OUT0", clocks_per_us=8.0)
        p = M.MmPlayer(("ui", 0), clocks_per_us=8.0)
        p.queue(pulses)
        lines, c = Lines(), 0
        while not p.idle:
            lines.cycle, lines.uo = c, p.level
            p.observe(lines)
            rx.observe(lines)
            c += 1
        return rx
    rx = feed(M.pair_pulses(A))
    assert rx.packets() == [A, A]
    rx.check(0.01)
    rx = feed(M.pair_pulses(A, short=30.0))
    with pytest.raises(AssertionError):
        rx.check(0.01)
