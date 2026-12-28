"""L3 for the 9600 baud G3RUH packet radio programs, on the model and the RTL.

``firmware/g3ruh_tx.loom`` (threads 0 and 1; TX = OUT0, the scrambled line,
LINE = OUT1 the NRZI line before the scrambler) sends a UI frame from host
words; ``firmware/g3ruh_rx.loom`` (thread 3; RX = IN0) receives the line
and reports frames on OUTQ[3]. The references are ``tools.protomodels.g3ruh``
(scrambler, unscrambler, the line chain, the NRZ source) and
``tools.protomodels.ax25`` (the frame, FCS-16, HDLC).

Expected values come from the sources (the models' docstrings) and the
program headers, never from what the model or the RTL did:

* transmitter: the sampled TX line is, bit for bit, the G3RUH scrambler
  (from zeros) applied to the sampled LINE delayed one bit (the header's
  latency); the reference receiver finds exactly one frame, good, the UI
  frame the AX.25 model builds, with its stuff bits where 3.6 puts them;
  every TX edge within one clock of one ideal 9600 bit/s grid;
* receiver: the octets of every frame, the FCS octets, then the report
  ax25_rx.loom's header defines; it locks from a wrong unscrambler state
  within the 17 bits G3RUH gives; a bad FCS is reported.

Boards. At 45.45 MHz a bit is 4734.375 clocks, so a short frame is over a
million clocks: the RTL runs a scaled bit of 512 clocks (TX tick 512, RX
tick 32), the same program with a shorter tick; the model runs the real
rate too. Every body here is
named ``test_g3ruh_*``.
"""

import random

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import ax25 as A
from tools.protomodels import bell202 as B
from tools.protomodels import g3ruh as G
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
CLOCK_HZ = 45_450_000                   # the signed-off clock


class Board:
    """A bit time in clocks and the ticks the program headers give for it."""

    def __init__(self, name, bit_cycles, tx_tick, rx_tick):
        self.name, self.bit = name, float(bit_cycles)
        self.tx_tick, self.rx_tick = tx_tick, rx_tick

    def __repr__(self):
        return self.name


REAL = Board("9600", CLOCK_HZ / G.BAUD, (4734, 96), (295, 230))
SCALED = Board("512clk", 512, (512, 0), (32, 0))

TX = assemble_file(FIRMWARE / "g3ruh_tx.loom", isa=ISA, strict=True)
RX = assemble_file(FIRMWARE / "g3ruh_rx.loom", isa=ISA, strict=True)


def test_g3ruh_board_ticks_match_the_rate():
    """The header ticks give exactly 9600 bit/s at 45.45 MHz: TX one tick a
    bit, RX sixteen."""
    assert REAL.bit == 4734.375
    assert REAL.tx_tick[0] + REAL.tx_tick[1] / 256 == REAL.bit
    assert 16 * (REAL.rx_tick[0] + REAL.rx_tick[1] / 256) == REAL.bit
    assert 16 * SCALED.rx_tick[0] == SCALED.tx_tick[0] == SCALED.bit


def g_bench(backend):
    """FIFOs, the bit engine with its encoders, the deadline latch, LD/ST
    and the 512-word memory; the RTL has them all."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "BE", "BEENC", "SETPD", "DMEM"),
                             imem_words=512)
    return backend.bench()


def start(backend, bench, board, threads, images=None):
    """Load both images, give each thread its tick, run ``threads``."""
    loom = backend.loom(bench, isa=ISA)
    words = {}
    for image in images or (TX, RX):
        words.update(image.words)
    loom.load(words)
    for t in threads:
        tick = board.rx_tick if t == 3 else board.tx_tick
        loom.write_csr(t, "TICK_INT", tick[0])
        loom.write_csr(t, "TICK_FRAC", tick[1])
    loom.run(threads)
    return loom


def run_drain(bench, loom, board, nbits, thread=3):
    """Run ``nbits`` bit times, draining OUTQ[thread] every 24 bits (the RX
    header: within four octets, 32 bits)."""
    got = []
    left = int(nbits * board.bit)
    chunk = int(24 * board.bit)
    while left > 0:
        n = min(chunk, left)
        bench.step(n)
        left -= n
        got += loom.pop_available(thread)
    return got


def report(octets, bad=False, partial=False, abort=False):
    """The RX report word (its header)."""
    return (0x8000 | (0x4000 if bad else 0) | (0x2000 if partial else 0)
            | (0x1000 if abort else 0) | octets)


def expected_rx(frame):
    """A good frame on OUTQ[3]: its octets, the FCS octets, the report."""
    full = A.with_fcs(frame)
    return list(full) + [report(len(full))]


# ------------------------------------------------------------ transmitter
def tx_run(backend, board, dest, src, info, *, rx=True, tail_bits=16):
    """The transmitter on threads 0 and 1 (and the receiver on thread 3,
    wired OUT0 to IN0, if ``rx``) sending one UI frame. Returns ``(tx edges,
    line edges, rx words, loom, frame, nbits)``."""
    bench = g_bench(backend)
    rec = bench.add(B.EdgeRecorder("OUT0"))
    line = bench.add(B.EdgeRecorder("OUT1"))
    if rx:
        bench.add(B.Wire("OUT0", "IN0"))
    loom = start(backend, bench, board, [0, 1, 3] if rx else [0, 1])
    words = A.host_words(dest[0], dest[1], src[0], src[1], info)
    loom.push(0, words)
    frame = A.ui_frame(dest[0], dest[1], src[0], src[1], info)
    nstuffed = len(A.stuff(A.octet_bits(A.with_fcs(frame))))
    # the header: one word a bit while idle flags go out, the frame two
    # flags after the last word; then the closing flag and a margin
    nbits = len(words) + 8 + 16 + nstuffed + 8 + tail_bits
    got = run_drain(bench, loom, board, nbits)
    return rec.edges, line.edges, got, loom, frame, nbits


def check_tx(tx_edges, line_edges, board, frame, nbits):
    """The line against G3RUH and AX.25 2.2 (module docstring)."""
    assert len(tx_edges) > 20
    e0 = tx_edges[0][0]
    worst = 0.0
    for c, _ in tx_edges:                       # one ideal 9600 bit/s grid
        r = (c - e0) / board.bit
        worst = max(worst, abs(r - round(r)) * board.bit)
    assert worst <= 1.0, "TX edge %.2f clocks off the bit grid" % worst
    # bit centres on that grid, from 20 bits before the first edge (the line
    # and the scrambler are at zeros there) to the last TX edge
    first = e0 - 20 * board.bit
    n = 20 + int((tx_edges[-1][0] - e0) / board.bit)
    tx = G.sample_edges(tx_edges, first, board.bit, n)
    ln = G.sample_edges(line_edges, first, board.bit, n)
    # bit for bit: TX[k + 1] is the scrambler of LINE[k], from zeros
    assert tx[1:] == G.scramble(ln[:-1])[0], "TX is not LINE scrambled"
    assert tx[0] == 0
    bits, frames = G.receive(tx)
    full = A.with_fcs(frame)
    assert [f.octets for f in frames] == [full], [f.octets.hex() for f in frames]
    assert frames[0].good
    stuffed = A.FLAG_BITS + A.stuff(A.octet_bits(full)) + A.FLAG_BITS
    assert "".join(map(str, bits)).count("".join(map(str, stuffed))) == 1
    return worst


def test_g3ruh_loopback_short_frame(backend):
    """The first RTL scenario: a UI frame from N0CALL
    to APRS with no information (the shortest UI frame), sent by threads 0
    and 1 at the scaled 512-clock bit and received by thread 3 over the
    wire OUT0 to IN0; about 108 k clocks. The line is LINE scrambled bit
    for bit, it decodes to the frame, and thread 3 delivers the octets,
    the FCS and a good report."""
    tx, ln, got, loom, frame, nbits = tx_run(backend, SCALED, ("APRS", 0),
                                             ("N0CALL", 7), b"")
    check_tx(tx, ln, SCALED, frame, nbits)
    assert got == expected_rx(frame), [hex(w) for w in got]
    assert loom.badop() == 0


@model_only("the real 9600 bit/s rate, 1.2 M clocks")
def test_g3ruh_loopback_real_rate(backend):
    """At 45.45 MHz and 9600 bit/s (ticks 4734 + 96/256 and 295 + 230/256):
    information with long runs of 1s (stuff bits) and text. Every TX edge
    within one clock of the ideal grid, TX the scrambled LINE bit for bit,
    the frame decoded by the reference and by thread 3."""
    info = bytes([0xFF, 0xFF, 0x7E, 0x3E]) + b">Loom 9k6"
    tx, ln, got, loom, frame, nbits = tx_run(backend, REAL, ("CQ", 0),
                                             ("KB1XYZ", 15), info)
    check_tx(tx, ln, REAL, frame, nbits)
    assert got == expected_rx(frame), [hex(w) for w in got]
    assert loom.badop() == 0


# --------------------------------------------------------------- receiver
def rx_run(backend, board, line, *, rate=1.0, jitter=0.0, seed=17):
    """The receiver alone on thread 3, an ``NrzSource`` on IN0 sending the
    line bits ``line`` from 8 bits after RUN; only the receiver's image is
    loaded. Returns ``(words, loom)``."""
    bench = g_bench(backend)
    loom = start(backend, bench, board, [3], images=(RX,))
    first = bench.cycle + int(8 * board.bit)
    bench.add(G.NrzSource("IN0", line, board.bit, first, rate=rate,
                          jitter=jitter, seed=seed, idle=line[0]))
    # the line ends in FILL idle flags, so the host's transfers, which clock
    # the bench on past the run, never meet a held line (a held line
    # unscrambles into junk octets: the receiver cannot tell it from data)
    words = run_drain(bench, loom, board, 8 + (len(line) - FILL) / rate + 1)
    return words, loom


FILL = 16 * 8                           # idle flags after every test line


FRAME = A.ui_frame("APRS", 0, "N0CALL", 7, b"!")


def wrong_state_line(frames_bits, seed):
    """The line of ``frames_bits`` from a scrambler in a random state and a
    random NRZI level: the receiver's unscrambler, starting at zeros, is
    wrong until 17 bits are in. FILL bits of idle flags follow."""
    rng = random.Random(seed)
    state = rng.getrandbits(17) | 1
    return G.line_bits(list(frames_bits) + A.FLAG_BITS * (FILL // 8),
                       level=rng.getrandbits(1), state=state)


def test_g3ruh_rx_locks_from_wrong_state(backend):
    """The second RTL scenario: the line starts with the sender's scrambler
    in a random state, and after only four flags (32 bits: 17 for the
    unscrambler, one more for NRZI, then one whole flag needs 26) comes the
    frame. Thread 3, whose unscrambler starts at zeros, delivers the frame
    and a good report (the closing flag ends the run: idle flags follow it
    on the line); about 0.1 M clocks at the scaled bit, only the receiver
    loaded. The PHY-GL-SDF candidate."""
    bits = A.frame_line_bits(A.with_fcs(FRAME), lead_flags=4, tail_flags=1)
    words, loom = rx_run(backend, SCALED, wrong_state_line(bits, 5))
    # before the lock the receiver may deliver junk octets, but no good
    # report closes them (an abort or a bad FCS does): the host drops them
    exp = expected_rx(FRAME)
    assert words[len(words) - len(exp):] == exp, [hex(w) for w in words]
    junk = words[:len(words) - len(exp)]
    assert all(w & 0x7000 for w in junk if w & 0x8000), [hex(w) for w in junk]
    assert not junk or junk[-1] & 0x8000, [hex(w) for w in junk]
    assert loom.badop() == 0


@model_only("one frame a case at the real rate, 1.1 M clocks each; the RTL "
            "receives in the two scaled scenarios")
@pytest.mark.parametrize("rate,jitter", [(1.01, 0.05), (0.99, 0.05)])
def test_g3ruh_rx_tolerance(backend, rate, jitter):
    """At 45.45 MHz, a sender 1 % fast or slow with every bit boundary moved
    up to 5 % of a bit: thread 3 delivers the frame, its FCS and a good
    report."""
    bits = A.frame_line_bits(A.with_fcs(FRAME), lead_flags=4, tail_flags=3)
    words, loom = rx_run(backend, REAL, wrong_state_line(bits, 9),
                         rate=rate, jitter=jitter)
    assert words == expected_rx(FRAME), [hex(w) for w in words]
    assert loom.badop() == 0


@model_only("two frames, 0.2 M clocks at the scaled bit")
def test_g3ruh_rx_bad_fcs_and_shared_flag(backend):
    """Two frames sharing one flag (AX.25 3.1): the first with one
    information bit flipped after its FCS was computed, so its report says
    bad FCS; the second, opened by the first's closing flag, good."""
    full = bytearray(A.with_fcs(FRAME))
    full[16] ^= 0x04
    second = A.ui_frame("CQ", 0, "KB1XYZ", 1, b"ok")
    bits = (A.FLAG_BITS * 4 + A.stuff(A.octet_bits(full)) + A.FLAG_BITS
            + A.stuff(A.octet_bits(A.with_fcs(second))) + A.FLAG_BITS * 3)
    words, loom = rx_run(backend, SCALED, wrong_state_line(bits, 3))
    assert words == list(full) + [report(len(full), bad=True)] + expected_rx(second), \
        [hex(w) for w in words]
    assert loom.badop() == 0


@model_only("an aborted frame and a good one, 0.2 M clocks")
def test_g3ruh_rx_abort(backend):
    """A frame cut after its address field by fifteen 1s (AX.25 3.10), then
    flags and a good frame: the 14 address octets, an abort report counting
    them, then the good frame."""
    head = A.with_fcs(FRAME)[:14]
    bits = (A.FLAG_BITS * 4 + A.stuff(A.octet_bits(head)) + [1] * 15
            + A.FLAG_BITS * 3 + A.stuff(A.octet_bits(A.with_fcs(FRAME)))
            + A.FLAG_BITS * 3)
    words, loom = rx_run(backend, SCALED, wrong_state_line(bits, 4))
    assert words == list(head) + [report(14, abort=True)] + expected_rx(FRAME), \
        [hex(w) for w in words]
    assert loom.badop() == 0


# ---------------------------------------------------- the references alone
def shift_register_scrambler(bits, reg):
    """G3RUH's own description, built independently of the model: a 17-stage
    shift register of the bits sent, ``reg[0]`` the last; three EXOR gates
    form the data bit ^ stage 12 ^ stage 17."""
    reg, out = list(reg), []
    for b in bits:
        s = b ^ reg[11] ^ reg[16]
        reg = [s] + reg[:16]
        out.append(s)
    return out


def test_g3ruh_reference_scrambler():
    """The model's scrambler equals the shift-register construction from a
    random state; with no data it is a maximal-length sequence, period
    2^17 - 1 = 131 071 (G3RUH: a 17-bit maximal length LFSR, the K9NG
    polynomial); the unscrambler inverts it."""
    rng = random.Random(1988)
    data = [rng.getrandbits(1) for _ in range(500)]
    reg = [rng.getrandbits(1) for _ in range(17)]
    state = sum(b << i for i, b in enumerate(reg))
    assert G.scramble(data, state)[0] == shift_register_scrambler(data, reg)
    seq, _ = G.scramble([0] * (2 * 131071), 1)
    period = next(p for p in range(1, 131072) if seq[p:p + 200] == seq[:200])
    assert period == 2 ** 17 - 1
    line, end = G.scramble(data, state)
    assert G.descramble(line, state)[0] == data


def test_g3ruh_reference_unscrambler_needs_17_bits():
    """From any wrong state the unscrambler is right from the 18th bit on
    (index 17), and a state wrong only in its newest stage (the last bit
    sent) gives wrong bits at indices 11 and 16 only: 17 bits, as G3RUH
    says, and not fewer."""
    rng = random.Random(17)
    data = [rng.getrandbits(1) for _ in range(300)]
    for _ in range(20):
        good, bad = rng.getrandbits(17), rng.getrandbits(17)
        out = G.descramble(G.scramble(data, good)[0], bad)[0]
        assert out[17:] == data[17:]
    good = 0
    out = G.descramble(G.scramble(data, good)[0], 1)[0]
    assert [i for i in range(len(data)) if out[i] != data[i]] == [11, 16]


def test_g3ruh_reference_round_trip_and_errors():
    """The chain (frame, stuffing, NRZI, scrambler) decodes with the
    reference receiver from a wrong state; one flipped line bit corrupts
    three descrambled bits (G3RUH: the unscrambler's error extension) and
    the frame then fails its FCS."""
    full = A.with_fcs(A.ui_frame("CQ", 0, "KB1XYZ", 15, bytes([0xFF, 0x7E, 0x3F])))
    bits = A.frame_line_bits(full, lead_flags=4, tail_flags=2)
    line = G.line_bits(bits, level=1, state=0x1ACE5)
    _, frames = G.receive(line)
    assert [f.octets for f in frames if f.good] == [full]
    d0, _ = G.descramble(line, 0x1ACE5)
    k = 100
    bad = list(line)
    bad[k] ^= 1
    d1, _ = G.descramble(bad, 0x1ACE5)
    assert [i for i in range(len(d0)) if d0[i] != d1[i]] == [k, k + 12, k + 17]
    _, frames = G.receive(bad)
    assert not any(f.good for f in frames)


def test_g3ruh_reference_polarity_does_not_matter():
    """A receiver whose slicer has the other polarity sees every line bit
    inverted; the unscrambler's three inputs are all inverted, so its output
    is inverted, and NRZI, which codes in changes, cancels that: the frame
    decodes either way (why the program's choice of high = 1 is safe)."""
    full = A.with_fcs(A.ui_frame("APRS", 0, "N0CALL", 7, b"!"))
    line = G.line_bits(A.frame_line_bits(full, lead_flags=4, tail_flags=2))
    _, frames = G.receive([b ^ 1 for b in line], state=0x1FFFF)
    assert [f.octets for f in frames if f.good] == [full]
