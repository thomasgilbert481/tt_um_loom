"""L3 for the ARINC 717 programs, on the model and the RTL.

``firmware/a717_tx.loom`` (TX = OUT0) sends 12-bit words in Harvard
bi-phase, LSB first, in subframes that start with their sync words, from
host data; ``firmware/a717_rx.loom`` (RX = IN0) decodes the code by edge
spacing, locks on two sync words a subframe apart and reports every word of
a locked subframe. The reference is ``tools.protomodels.a717``, written from
public descriptions of ARINC 717 and the Holt HI-3717 data sheet (the
specification is not free; see its docstring).

Expected values come from the code and SEMANTICS: a deadline-latched edge
lands on the exact clock edge of its tick (6.10), so with a whole number of
clocks a half-bit every transmitter edge is exactly on the grid
``start + n * half``, and with TICK_FRAC within one clock of it (SEMANTICS 4).

Scaled time, stated plainly. A real subframe is one second (64 to 8192
words); at 45.45 MHz the slowest rate is 29,590 clocks a half-bit. The RTL
and most model scenarios run a 256-clock half-bit (the transmitter is proved
down to 76) and short subframes of N = 3 or 4 words: only the clocks a tick
and the subframe length change, the code and the framing are the ones a
real link sends. One model scenario runs the fastest real rate, 8192 words
a second, at 45.45 MHz (231.17 clocks a half-bit, TICK_INT 231, TICK_FRAC
44), with every edge checked against the real half-bit.
"""

import pytest

from tools.loomasm import assemble_file, assemble_text
from tools.loomisa import REPO, load
from tools.protomodels import a717 as A
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
IMEM = 512
HALF = 256                                  # clocks a half-bit (header)
UNIT = 8                                    # the receiver's unit, clocks
WORD = 2 * A.BITS * HALF                    # clocks a word
CLOCK = 45.45e6                             # the signed-off clock


def program(name, thread=0):
    path = FIRMWARE / (name + ".loom")
    if thread == 0:
        return assemble_file(path, isa=ISA, strict=True)
    text = path.read_text(encoding="utf-8")
    assert text.count(".thread 0") == 1
    text = text.replace(".thread 0", ".thread %d" % thread)
    return assemble_text(text, name + ".loom", isa=ISA, imem_words=IMEM, strict=True)


def a717_bench(backend):
    """The FIFOs, the deadline latch, the data memory and the 512-word
    memory; the RTL has them all."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD", "DMEM"), imem_words=IMEM)
    return backend.bench()


def start(backend, bench, loads):
    """Load ``[(program, thread, host words)]``, run, push the host words."""
    loom = backend.loom(bench, isa=ISA)
    words = {}
    for prog, _, _ in loads:
        words.update(prog.words)
    loom.load(words)
    loom.run([thread for _, thread, _ in loads])
    for _, thread, config in loads:
        loom.push(thread, config)
    return loom


def feed(bench, loom, data, cycles, step, thread=0, rx=None):
    """Step ``cycles`` clocks, keeping ``data`` (a list, consumed) flowing
    into INQ only as room allows; with ``rx`` drain that thread's OUTQ as a host would."""
    got = []
    end = bench.cycle + cycles
    while bench.cycle < end:
        if data:
            room = 4 - loom.fifo_status(thread)["inq"]
            if room > 0:
                loom.push(thread, data[:room])
                del data[:room]
        bench.step(min(step, end - bench.cycle))
        if rx is not None:
            got += loom.pop_available(rx)
    return got


# ------------------------------------------------------------ transmitter
def bits_near(edges, first, half, nbits):
    """The checker for a fractional half-bit: every edge within one clock of
    ``first + n * half`` (SEMANTICS 4: the tick dithers by one clock), one
    at every bit boundary; a 1 has one at its middle."""
    at = {}
    for c, _ in edges:
        n = int(round((c - first) / half))
        assert abs(c - first - n * half) <= 1, "edge at cycle %d is off the grid" % c
        at[n] = c
    bits = []
    for k in range(nbits):
        assert 2 * k in at, "no edge at the start of bit %d" % k
        bits.append(int(2 * k + 1 in at))
    return bits


def tx_run(backend, data, n, words, half=HALF, frac=0):
    """Run the transmitter with N = ``n``, feeding ``data``; returns the
    first ``words`` words' bits read off the grid."""
    bench = a717_bench(backend)
    rec = bench.add(A.EdgeRecorder("OUT0"))
    data = list(data)
    # the first data word goes with the set-up words: it is taken during
    # the first sync word's first bit (program header)
    loom = start(backend, bench, [(program("a717_tx"), 0, [half, frac, n] + data[:1])])
    del data[:1]
    feed(bench, loom, data, 8 * half, half)
    assert rec.edges, "no first edge"
    first = rec.edges[0][0]
    halff = half + frac / 256.0
    feed(bench, loom, data, int(first + 2 * A.BITS * halff * words + halff) - bench.cycle,
         A.BITS * half)
    assert loom.badop() == 0
    assert rec.edges[0][1] == 1                             # the first edge rises
    if frac:
        return bits_near(rec.edges, first, halff, A.BITS * words)
    return A.bits_from_edges(rec.edges, first, half, A.BITS * words)


DATA = [0x001, 0x800, 0xFFF, 0x000, 0x555, 0xAAA, 0x123, 0x456,
        0x789, 0xABC, 0xDEF, 0x7FE]


def test_a717_tx_to_model(backend):
    """N = 4: subframes 1, 2, 3, 4 and 1 again, each its sync word then
    three host words, LSB first, every edge exactly on the half-bit grid."""
    bits = tx_run(backend, DATA + DATA[:3], 4, 17)
    assert bits == A.stream_bits(A.subframes(DATA + DATA[:3], 4))[:A.BITS * 17]
    words = [A.bits_word(bits[i:i + A.BITS]) for i in range(0, len(bits), A.BITS)]
    assert words[0::4] == [0x247, 0x5B8, 0xA47, 0xDB8, 0x247]


@model_only("a 2.4-subframe underrun check, 60,000 clocks; the stream runs on the RTL")
def test_a717_tx_underrun_sends_zero(backend):
    """The host stops after three words: subframe 2 keeps its time and its
    sync word, its data slots carry 0x000."""
    bits = tx_run(backend, DATA[:3], 4, 9)
    want = [0x247] + DATA[:3] + [0x5B8, 0, 0, 0, 0xA47]
    assert bits == A.stream_bits(want)


# --------------------------------------------------------------- receiver
def rx_run(backend, words, n, half=HALF, unit=UNIT, frac=0, nominal=None):
    """Play ``words`` (Harvard bi-phase from the model) into the receiver
    with N = ``n``; returns the reports and the bits played."""
    bench = a717_bench(backend)
    src = bench.add(A.HbpSource("IN0"))
    nominal = nominal or round(2 * half / unit)
    loom = start(backend, bench, [(program("a717_rx"), 0, [unit, frac, nominal, n])])
    bench.step(64 * unit)
    bits = A.stream_bits(words)
    # one bit more: the edge that ends the last word's last bit
    src.send(bits + [0], half, at=bench.cycle + 4 * half)
    got = feed(bench, loom, [], src.free_at + 4 * int(half) - bench.cycle, WORD // 2, rx=0)
    assert loom.badop() == 0
    return got, bits


def rep(word, sf, flag=0):
    return word | (sf - 1) << 12 | flag


X = 0x123                                   # a data word where S3 belongs


def test_a717_rx_lost_sync(backend):
    """N = 3. Subframe 1 is a candidate, subframe 2's sync word locks it and
    is the first report; subframe 3's sync word is replaced by data: lost
    sync, with the word found; the reader hunts, takes subframe 4's sync
    word as a candidate and locks again on subframe 1's."""
    words = [0x247, 0x000, 0xFFF, 0x5B8, 0x0F0, 0xF0F, X, 0x000, 0xFFF,
             0xDB8, 0xFFF, 0x000, 0x247, 0x00F, 0xFF0, 0x5B8, 0x000, 0xFFF]
    got, bits = rx_run(backend, words, 3)
    want = [rep(0x5B8, 2, A.SYNC_FLAG), rep(0x0F0, 2), rep(0xF0F, 2),
            rep(X, 3, A.LOST_FLAG),
            rep(0x247, 1, A.SYNC_FLAG), rep(0x00F, 1), rep(0xFF0, 1),
            rep(0x5B8, 2, A.SYNC_FLAG), rep(0x000, 2), rep(0xFFF, 2)]
    assert A.receive(bits, 3) == want                       # the model agrees
    assert got == want


def test_a717_rx_off_rate(backend):
    """N = 4, the line 2 % fast against the host's nominal (a figure chosen
    here: no source read gives a tolerance): every word of subframes 2 to 4
    reported."""
    words = A.subframes(DATA, 4)
    got, _ = rx_run(backend, words, 4, half=HALF / 1.02)
    want = []
    for k in range(1, 4):
        want += [rep(words[4 * k], k + 1, A.SYNC_FLAG)]
        want += [rep(w, k + 1) for w in words[4 * k + 1:4 * k + 4]]
    assert got == want


# ----------------------------------------------------------------- together
def both_run(backend, data, n, words, half=HALF, frac=0, unit=UNIT):
    """The transmitter on thread 0 wired to the receiver on thread 1; the
    transmitter's bits off the grid and the receiver's reports."""
    bench = a717_bench(backend)
    tx = bench.add(A.EdgeRecorder("OUT0"))
    bench.add(A.Wire("OUT0", "IN0"))
    data = list(data)
    nominal = round(2 * (half + frac / 256.0) / unit)
    loom = start(backend, bench, [(program("a717_rx", 1), 1, [unit, 0, nominal, n]),
                                  (program("a717_tx"), 0, [half, frac, n] + data[:1])])
    del data[:1]
    halff = half + frac / 256.0
    got = feed(bench, loom, data, 8 * half, half, rx=1)
    assert tx.edges, "no first edge"
    first = tx.edges[0][0]
    got += feed(bench, loom, data, int(first + 2 * A.BITS * halff * words + 3 * halff)
                - bench.cycle, A.BITS * half, rx=1)
    assert loom.badop() == 0
    if frac:
        return bits_near(tx.edges, first, halff, A.BITS * words), got
    return A.bits_from_edges(tx.edges, first, half, A.BITS * words), got


def expect_locked(words, n, start_sf=2):
    """What the receiver reports for a clean stream from subframe 1: from
    subframe 2's sync word on, every word with its subframe."""
    out = []
    for i, w in enumerate(words[n:], start=n):
        sf = (i // n) % 4 + 1
        out.append(rep(w, sf, A.SYNC_FLAG if i % n == 0 else 0))
    return out


def test_a717_together(backend):
    """a717_tx.loom into a717_rx.loom, N = 3, four subframes and the next
    sync word: the receiver locks on subframe 2 and reports every word the
    transmitter sends from there."""
    data = DATA[:8]
    bits, got = both_run(backend, data, 3, 13)
    words = A.subframes(data, 3) + [0x247]
    assert bits == A.stream_bits(words)
    assert got == expect_locked(words, 3)


@model_only("8192 words a second at 45.45 MHz, four subframes of N = 4, 90,000 clocks")
def test_a717_together_real_rate(backend):
    """The fastest real rate, 8192 words a second, at the signed-off clock:
    half-bit 231.17 clocks (TICK_INT 231, TICK_FRAC 44, 231.17 programmed);
    every transmitter edge within one clock of that grid, and the receiver
    (unit 8 clocks, nominal bit 58 units) reports every word from
    subframe 2."""
    assert abs(A.half_bit_clocks(8192, CLOCK) - (231 + 44 / 256)) < 0.01
    data = DATA
    bits, got = both_run(backend, data, 4, 17, half=231, frac=44)
    words = A.subframes(data, 4) + [0x247]
    assert bits == A.stream_bits(words)
    assert got == expect_locked(words, 4)


# ------------------------------------------------- assembly and the model
def test_a717_programs_assemble_strict_with_no_diagnostic():
    """Both programs, --strict, no diagnostic; the transmitter's 12 pairs
    are proved at its .tick of 76 clocks with one declared-bounded POP; the
    two fit threads 0 and 1 of the 512-word memory together."""
    tx, rx = program("a717_tx"), program("a717_rx")
    for prog in (tx, rx):
        assert prog.diagnostics == []
        assert max(prog.words) < IMEM // 4
    assert len(tx.words) == 52 and len(rx.words) == 128
    rep_ = tx.deadlines[0]
    assert rep_.period == 76 and len(rep_.pairs) == 12
    assert not rep_.infeasible and not rep_.unbounded and rep_.worst_slack >= 0
    assert not rx.deadlines[0].pairs                        # no WAITD (header)
    rx1 = program("a717_rx", 1)
    assert min(rx1.words) >= IMEM // 4 and max(rx1.words) < IMEM // 2


def test_a717_model_sync_words_and_code():
    """The sync words in octal as Holt DS3717 lists them (1107, 2670, 5107,
    6670; pages 7 and 10), the pairs that differ in bit 11,
    LSB first, and the Harvard bi-phase levels: an edge at every bit start
    and one mid-bit for a 1."""
    assert [oct(w) for w in A.SYNC] == ["0o1107", "0o2670", "0o5107", "0o6670"]
    assert A.SYNC[0] ^ A.SYNC[2] == 0x800 and A.SYNC[1] ^ A.SYNC[3] == 0x800
    assert A.SYNC[1] == ~A.SYNC[2] & 0xFFF
    assert A.word_bits(0x247) == [1, 1, 1, 0, 0, 0, 1, 0, 0, 1, 0, 0]
    assert A.hbp_levels([0, 1, 1, 0], 0) == [1, 1, 0, 1, 0, 1, 0, 0]
    assert A.bits_word(A.word_bits(0xABC)) == 0xABC
    assert [round(A.half_bit_clocks(r, CLOCK)) for r in (64, 8192)] == [29590, 231]


def test_a717_model_receiver_false_sync():
    """The reference receiver: a data word equal to a sync word while
    hunting becomes a candidate; the true sync word inside that subframe is
    not searched (the stated simplification), so lock comes one subframe
    later than a full search would give."""
    words = [0x000, 0x5B8, 0x000, 0x247, 0x000, 0x5B8, 0x000, 0xA47, 0x000]
    # N = 2: 0x5B8 at word 1 is a candidate for subframe 2; word 3 must be
    # 0xA47 but is 0x247: it fails quietly and the hunt restarts there, a
    # candidate for subframe 1; 0x5B8 at word 5 locks.
    got = A.receive(A.stream_bits(words), 2)
    assert got == [rep(0x5B8, 2, A.SYNC_FLAG), rep(0x000, 2), rep(0xA47, 3, A.SYNC_FLAG),
                   rep(0x000, 3)]
