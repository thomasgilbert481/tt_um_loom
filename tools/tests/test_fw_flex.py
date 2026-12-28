"""L3-FLEX: the FLEX paging transmitter and receiver (1600 bit/s, 2-level),
on the model and the RTL.

``firmware/flex_tx.loom`` (thread 0; data on OUT0, the transmitter key on
OUT1) and ``firmware/flex_rx.loom`` (thread 2; a receiver's data slicer on
IN0) are assembled, loaded and driven through ``tools.loomhost.Loom``.
``tools.protomodels.flex`` supplies the reference, written from
multimon-ng's FLEX decoders and generator: :func:`~flex.transmission`
builds a frame, :func:`~flex.decode` decodes one, :class:`~flex.Line`
records the transmitter's pins and checks every edge against the bit
grid; :class:`~flex.Player` plays a frame into the receiver and
:class:`~flex.Wire` joins OUT0 to IN0 for the two together.

Expected numbers come from the sources and ``docs/SEMANTICS.md``: the
transmitter's tick is one bit and SEMANTICS 6.10 lands every edge on the
exact clock of its tick, so with an integer tick every edge sits on the
bit grid with no error at all, and with a fractional one within a clock.

Clocks. Every scenario runs at the signed-off 45.45 MHz clock. A FLEX bit
at 1600 bit/s is 28 406.25 clocks there, and a frame 3000 bits (1.875 s,
85 M clocks), far beyond the RTL budget, so the RTL scenarios scale the
bit time to 112 clocks (the transmitter alone) and 320 (with the receiver): the
same program, a shorter tick. One model scenario runs the first 300 bits
at the real rate and checks every bit time against 28 406.25 clocks.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import flex as F
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
IMEM = 512
TX, RX = 0, 2                                   # threads
CLOCK = 45.45e6
REAL_BIT = CLOCK / F.BIT_RATE                   # 28 406.25 clocks
TXB = 112                                       # the scaled transmitter bit (RTL): the .tick floor
CAP = 1234567                                   # address word 0x135687 (a carry into bit 16)
TEXT = "5551234"
MAXCAP = 1933312                                # the last short address, 0x1E0000

_PROGRAMS = {}


def program(name):
    if name not in _PROGRAMS:
        _PROGRAMS[name] = assemble_file(FIRMWARE / (name + ".loom"), isa=ISA,
                                        strict=True)
    return _PROGRAMS[name]


def make_bench(backend):
    """FIFOs, the deadline latch, the bit engine (CRC), data memory, the
    512-word memory; the RTL has them all."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD", "BE", "BEENC", "DMEM"),
                             imem_words=IMEM)
    return backend.bench()


def tick(clocks):
    """``(TICK_INT, TICK_FRAC)`` for a tick of ``clocks`` (SEMANTICS 4)."""
    p = int(round(clocks * 256))
    return p >> 8, p & 0xFF


def boot(backend, bench, *, tx_bit=None, rx_bit=None, preamble=None):
    """Load the programs asked for: the transmitter's tick is one bit of
    ``tx_bit`` clocks, the receiver's a sixteenth of ``rx_bit``; patch the
    preamble length; start them."""
    loom = backend.loom(bench, isa=ISA)
    threads = []
    if tx_bit:
        prog = program("flex_tx")
        words = dict(prog.words)
        if preamble is not None:
            words[prog.symbols["cfg"]] = preamble // 2      # bit pairs
        loom.load(words)
        ti, tf = tick(tx_bit)
        loom.write_csr(TX, "TICK_INT", ti)
        loom.write_csr(TX, "TICK_FRAC", tf)
        threads.append(TX)
    if rx_bit:
        loom.load(dict(program("flex_rx").words))
        ti, tf = tick(rx_bit / 16)
        loom.write_csr(RX, "TICK_INT", ti)
        loom.write_csr(RX, "TICK_FRAC", tf)
        threads.append(RX)
    loom.run(threads)
    return loom


# ------------------------------------------------------- the transmitter
def tx_frame(backend, bit, capcode, text, *, cycle=0, frame=0, preamble=F.PREAMBLE,
             budget_bits=None):
    """Send one frame; return the line once the key is down again (or
    after ``budget_bits`` bit times)."""
    bench = make_bench(backend)
    line = bench.add(F.Line("OUT0", "OUT1"))
    loom = boot(backend, bench, tx_bit=bit, preamble=preamble)
    codes = F.numeric_codes(text)
    loom.push(TX, F.tx_host_words(capcode, codes, cycle, frame))
    want = F.transmission(capcode, codes, cycle, frame, preamble)
    if budget_bits is None:
        budget = int((len(want) + 4) * bit) + 60_000            # the host load and push first
        assert bench.run_until(line.done, budget, every=256)
    else:
        bench.step(int(budget_bits * bit) + 60_000)
    return bench, line, loom, want


def check_tx(line, bit, capcode, text, want, cycle=0, frame=0, tol=0.0):
    """Bit-exact against the model's frame, decoded by the model decoder,
    every edge on the grid, the key up one bit before the first bit and
    down at the end of the last."""
    assert line.check(bit, tol_clocks=tol) == []
    got = line.bits(bit)
    assert got == want
    f = F.decode(got)
    assert (f.cycle, f.frame) == (cycle, frame)
    assert all(e == 0 for e in f.errors)
    assert [(p.capcode, p.text(), p.k_ok) for p in f.pages] == [(capcode, text, True)]


def first_bits(line, bit, n):
    """The first ``n`` bits from one bit after the key's rise, read at
    mid-bit, and every edge so far within a clock of the ``bit`` grid."""
    t0 = line.key_edges[0][0]
    for c, _ in line.edges:
        k = round((c - t0) / bit)
        assert abs(c - t0 - k * bit) <= 1.0
    got, j, level = [], 0, 0
    for k in range(n):
        t = t0 + (k + 1.5) * bit
        while j < len(line.edges) and line.edges[j][0] <= t:
            level = line.edges[j][1]
            j += 1
        got.append(level)
    return got


def test_flex_tx_block0(backend):
    """The gate-level candidate: the first 504 bits at 112 clocks a bit
    (the .tick floor), the preamble, sync 1, dotting, the FIW (cycle 3,
    frame 17), sync 2, block 0 with a 7-digit page to capcode 1234567, and
    the first 64 bits of block 1, read from the idle word with the odd
    words inverted: bit-exact, every edge exactly on the grid."""
    n = F.bit_index(8, 8)                       # block 1, bit position 8: 64 bits in
    assert n == 504
    bench, line, loom, want = tx_frame(backend, TXB, CAP, TEXT, cycle=3, frame=17,
                                       budget_bits=n + 2)
    t0 = line.key_edges[0][0]
    assert all((c - t0) % TXB == 0 for c, _ in line.edges)
    assert first_bits(line, TXB, n) == want[:n]
    assert loom.badop() == 0


@model_only("the whole 3000-bit frame: 336 k clocks; the RTL runs block 0 and the idle block's start")
def test_flex_tx_frame(backend):
    """A 7-digit page (two message words) to capcode 1234567 in cycle 3,
    frame 17, at 112 clocks a bit: bit-exact against the model's 3000-bit
    frame (32-bit preamble, sync 1, dotting, FIW, sync 2, 11 interleaved
    blocks), every edge exactly on the 112-clock grid, the key one bit
    early and down at the end of the frame's last bit."""
    bench, line, loom, want = tx_frame(backend, TXB, CAP, TEXT, cycle=3, frame=17)
    assert len(want) == F.FRAME_BITS
    check_tx(line, TXB, CAP, TEXT, want, 3, 17)
    assert line.key_edges[1][0] - line.key_edges[0][0] == (F.FRAME_BITS + 1) * TXB
    assert loom.badop() == 0


@model_only("25 digits (five message words) and one digit: 672 k clocks; the RTL block-0 scenario covers the code")
@pytest.mark.parametrize("text", ["0123456789-U []0123456789", "7"])
def test_flex_tx_longest_and_shortest(backend, text):
    """The longest page that stays in block 0 (25 digits, five message
    words, K over all five) and the shortest (one digit, one word), each
    bit-exact and decoded by the model with K correct."""
    bench, line, loom, want = tx_frame(backend, TXB, MAXCAP, text, cycle=14, frame=127)
    check_tx(line, TXB, MAXCAP, text, want, 14, 127)


@model_only("the real rate: 28 406.25 clocks a bit, 8.6 M clocks for 300 bits")
def test_flex_tx_real_rate(backend):
    """1600 bit/s at 45.45 MHz (tick 28406 + 64/256, exact): the first 300
    bits (preamble, sync 1, dotting, FIW, sync 2 and the first 116 bits of
    block 0) bit-exact, and every edge within one clock of the ideal
    28 406.25-clock grid from the key's rise."""
    bench, line, loom, want = tx_frame(backend, REAL_BIT, CAP, TEXT, budget_bits=301)
    assert first_bits(line, REAL_BIT, 300) == want[:300]


# ------------------------------------------------------- the receiver
RXB = 320                                       # clocks a bit at the receiver: tick 20


def rx_frame(backend, capcode, text, *, flips=(), cycle=0, frame=0, rxb=RXB, count=None):
    """Play one frame into the receiver; return its OUTQ words."""
    bench = make_bench(backend)
    player = bench.add(F.Player("IN0"))
    loom = boot(backend, bench, rx_bit=rxb)
    codes = F.numeric_codes(text)
    bits = F.transmission(capcode, codes, cycle, frame)
    want = F.rx_host_words(capcode, codes, cycle, frame)
    n = len(want) if count is None else count
    bench.step(2000)
    player.play(bits[:F.bit_index(7, 31) + 8], rxb, flips=flips)
    got = collect(bench, loom, lambda w: len(w) >= n, int((F.bit_index(7, 31) + 40) * rxb))
    return got, want, loom


def collect(bench, loom, until, budget, chunk=4096):
    """Step, popping OUTQ[RX] as it fills, until ``until(words)``."""
    words = []
    spent = 0
    while spent < budget and not until(words):
        bench.step(chunk)
        spent += chunk
        words += loom.pop_available(RX)
    return words


@model_only("the loopback and the error scenario run the same decoder on the RTL")
def test_flex_rx_from_model_frame(backend):
    """A frame from the model (7 digits to capcode 1234567, cycle 3, frame
    17) at 320 clocks a bit: the FIW, a clean status, the capcode, two
    message words and the 9 whole digits (7 and two fill spaces) with
    three more spaces to fill the last word."""
    got, want, loom = rx_frame(backend, CAP, TEXT, cycle=3, frame=17)
    assert got == want
    assert loom.badop() == 0


def test_flex_rx_bch_error_reported(backend):
    """One bit error in a check bit of the address word (word 1, bit 25)
    and one in the message's word 4 (bit 9, a digit bit): status bits 1
    and 4 set (the receiver detects, it does not correct); the address
    still decodes (its data bits are clean) and the digits come out with
    the damaged one changed, exactly as received."""
    flips = (F.bit_index(1, 25), F.bit_index(4, 9))
    got, want, loom = rx_frame(backend, CAP, TEXT, flips=flips)
    assert got[1] == 0b10010
    assert got[0] == want[0] and got[2:4] == want[2:4]
    msg, _ = F.numeric_words(F.numeric_codes(TEXT))
    bits = [b for w in msg for b in F.lsb(w, 21)]
    bits[21 + 9] ^= 1                           # word 4 is the second message word
    digits = [sum(b << i for i, b in enumerate(bits[2 + 4 * j:6 + 4 * j])) for j in range(10)]
    digits += [F.SPACE] * 2
    assert got[4:] == [sum(c << (4 * j) for j, c in enumerate(digits[i:i + 4])) for i in (0, 4, 8)]


@model_only("a second frame shape for the receiver; the RTL frames cover the code")
def test_flex_rx_longest_page(backend):
    """The 25-digit page (five message words, words 3 to 7) to the last
    short address: 26 whole digits (25 and one fill space), two more
    spaces to the end of the last word."""
    text = "0123456789-U []0123456789"
    got, want, loom = rx_frame(backend, MAXCAP, text, cycle=14, frame=127)
    assert got == want and len(want) == 4 + 7


# ------------------------------------------------------- together
def test_flex_tx_to_rx_loopback(backend):
    """The transmitter (thread 0) on OUT0 wired to the receiver (thread 2)
    on IN0, both at 320 clocks a bit: the receiver reports exactly what
    the model says the page is. The two programs fill the memory together
    (flex_tx 0x000-0x0FF and 0x1EC-0x1FD, flex_rx 0x100-0x1E6)."""
    bench = make_bench(backend)
    bench.add(F.Wire("OUT0", "IN0"))
    loom = boot(backend, bench, tx_bit=RXB, rx_bit=RXB, preamble=F.PREAMBLE)
    codes = F.numeric_codes("911")
    loom.push(TX, F.tx_host_words(CAP, codes, 5, 64))
    want = F.rx_host_words(CAP, codes, 5, 64)
    got = collect(bench, loom, lambda w: len(w) >= len(want),
                  int((F.bit_index(7, 31) + 40) * RXB) + 60_000)
    assert got == want
    assert loom.badop() == 0
