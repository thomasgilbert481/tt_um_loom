"""L3-ERX: 10BASE-T frames into ``firmware/eth_rx.loom``, on the model and the RTL.

The program (thread 0) enables the Ethernet receiver (``docs/SEMANTICS.md``
6.13, D-037) with ``OCT = 1``, moves every data word into its buffer and
reports ``LEN, STATUS`` per frame in OUTQ[0] (its header). The line comes
from ``tools/protomodels/ethernet_tx_ref.py``, a 10BASE-T transmitter written
from IEEE 802.3 alone: preamble, SFD, Manchester, an FCS from ``zlib.crc32``,
TP_IDL, link pulses, noise below the squelch level, and per-edge jitter up to
the 13.5 ns a receiver must take (802.3 14.3.1.3.1 [S]).

The board of 6.13.1 maps the line onto the pads: IN0 = RXD (the data
comparator), IN1 = RXC (squelch), IN2, IN3, IN4 (``ui[7]``) = RXD delayed by
3.125, 6.25 and 9.375 ns (the tapped delay). Each pad is sampled at every
rising edge and, for the data pads, at the falling edge too (6.13.2): the
board gives both values (``Drive.set_fall``); the model takes the falling one as
``ui_fall`` (section 10), ``RtlBench`` puts it on the pads before the falling
edge and the rising one a quarter clock later. The clock is the board's
40 MHz (25 ns, 50 % duty) in line time, whatever the RTL bench's own period.

Expected values come from 802.3 and the program's header: LEN is the frame's
length with the FCS, STATUS 0x0010 (0x0018 when LEN is odd) for a good frame,
and the bytes in the buffer are the frame's, first octet low (6.13.5).
"""

from __future__ import annotations

import re
import zlib

import pytest

from tools.loomasm import assemble
from tools.loomisa import REPO, load
from tools.protomodels import ethernet_tx_ref as ref
from tools.protomodels.bench import Model, pad_of
from tools.tests.fw_backend import model_only

ISA = load()
IMEM = 512
T_PS = 25_000                       # the 40 MHz board clock
HIGH_PS = T_PS // 2                 # 50 % duty: the falling edge mid cycle
TAPS_PS = (3_125, 6_250, 9_375)     # RXD1, RXD2, RXD3 behind RXD (6.13.1)
J135 = 13_500                       # 802.3 14.3.1.3.1 [S]
SRC = (REPO / "firmware" / "eth_rx.loom").read_text()


def program(src=SRC):
    prog = assemble(src, isa=ISA, strict=True)
    assert prog.diagnostics == [], prog.diagnostics
    return prog


RX = program()
BUF, MAXB, RES = RX.symbols["BUF"], RX.symbols["MAXB"], RX.symbols["RES"]
FCSOK, ONE, ERR, TRUNC = 0x0010, 0x0008, 0x8000, 0x1000
WLOST, LONG, OVFL, ELOST, FALSC = 0x0020, 0x0100, 0x0200, 0x0400, 0x0800


def cause(status):
    return (status >> 6) & 3


def slow_program(pause=120):
    """The reader slowed on purpose: ``DLY pause`` after every pop, so words
    arrive (one each 64 clocks) faster than it takes them."""
    src, n = re.subn(r"(?m)^(word:\s+CSRR\s+r6, ERX_DATA.*)$",
                     r"\1\n        DLY     %d" % pause, SRC)
    assert n == 1
    return program(src)


# ------------------------------------------------------------- the board
class Board(Model):
    """The front end of 6.13.1 between ``ref.Line`` and the pads."""

    def __init__(self, isa=ISA):
        self.pads = [pad_of(p, isa) for p in ("IN0", "IN1", "IN2", "IN3", "IN4")]
        self.mask = 0
        for port, bit in self.pads:
            self.mask |= 1 << bit
        self.line = None
        self.at = 0                 # the cycle whose rising edge is line time 0

    def attach(self, line, cycle):
        self.line, self.at = line, cycle

    def bits(self, t):
        """``ui`` bits of the five pads at line time ``t`` (ps)."""
        ln = self.line
        if ln is None or t < 0:
            return 0
        v = [ln.rxd(t), ln.rxc(t)] + [ln.rxd(t - d) for d in TAPS_PS]
        out = 0
        for (port, bit), x in zip(self.pads, v):
            out |= x << bit
        return out

    def rise(self, cycle):
        """The pads at rising edge ``cycle + 1``, which ends cycle ``cycle``."""
        return self.bits((cycle + 1 - self.at) * T_PS)

    def fall(self, cycle):
        """The pads at the falling edge inside cycle ``cycle``."""
        return self.bits((cycle - self.at) * T_PS + HIGH_PS)

    def drive(self, drive, cycle):
        """The rising-edge value, and the falling-edge value apart
        (``Drive.set_fall``): the line moves within a clock."""
        v, f = self.rise(cycle), self.fall(cycle)
        for pad in self.pads:
            bit = pad[1]
            drive.set(pad, (v >> bit) & 1)
            drive.set_fall(pad, (f >> bit) & 1)


# ------------------------------------------------------------------ setup
def boot(backend, prog=RX):
    """Load the program, run thread 0 and let it enable the receiver."""
    board = Board()
    bench = backend.bench(features=("FIFO", "DMEM", "ERX"), imem_words=IMEM) \
        if backend.name == "model" else backend.bench()
    bench.add(board)
    loom = backend.loom(bench, isa=ISA)
    loom.load(dict(prog.words))
    loom.run([0])
    bench.step(100)
    return bench, board, loom


def play(bench, board, line, loom, tail=2000):
    """Put ``line`` on the pads from the next cycle and run it to its end,
    taking OUTQ[0]'s words as they come (the FIFO holds only a few: the
    program drops a report it cannot push, its header), as a host would."""
    board.attach(line, bench.cycle + 1)
    end = bench.cycle + 1 + -(-line.t // T_PS) + tail
    got = loom.__dict__.setdefault("erx_words", [])
    while bench.cycle < end:
        bench.step(min(2500, end - bench.cycle))
        got += loom.pop_available(0)


def results(loom, n):
    """``n`` (LEN, STATUS) pairs from OUTQ[0]: those taken during ``play``
    first; exactly ``n``, no more."""
    got = loom.__dict__.setdefault("erx_words", [])
    if len(got) < 2 * n:
        got += loom.pop(0, 2 * n - len(got))
    assert len(got) == 2 * n, [hex(w) for w in got]
    w, loom.erx_words = got, []
    return list(zip(w[0::2], w[1::2]))


def buffer(loom, nbytes):
    """The first ``nbytes`` of the buffer (thread 0 halted)."""
    loom.halt([0])
    words = loom.read_imem(BUF, (nbytes + 1) // 2)
    return b"".join(w.to_bytes(2, "little") for w in words)[:nbytes]


def frame_of(length, seed):
    """A frame of ``length`` octets, the FCS included, with a good FCS."""
    body = (bytes.fromhex("021122334455") + bytes.fromhex("020000000001")
            + (length - 18).to_bytes(2, "big")
            + bytes((seed + 13 * i) & 0xFF for i in range(length - 18)))
    return body + ref.fcs(body)


def good(length):
    return FCSOK | (ONE if length % 2 else 0)


def noisy(seed, ppm=0.0):
    """A line that opens with link pulses and noise, as between frames."""
    line = ref.Line(seed=seed, ppm=ppm)
    line.idle(2_000_000).noise(4).nlp().idle(1_000_000).noise(3).idle(10_000_000)
    return line


# --------------------------------------------------------------- good frames
def check_good(loom, frames, got):
    assert got == [(len(f), good(len(f))) for f in frames]


@pytest.mark.parametrize("length", [64, 65, 128])
def test_eth_rx_frame_at_the_jitter_limit(backend, length):
    """One frame after link pulses and noise, every crossing displaced
    uniformly within +-13.5 ns: LEN = the frame with its FCS, STATUS good,
    the buffer holds the frame's bytes."""
    f = frame_of(length, length)
    bench, board, loom = boot(backend)
    line = noisy(length)
    line.frame(f, jitter_ps=J135).idle(2_000_000).nlp().idle(500_000)
    play(bench, board, line, loom)
    check_good(loom, [f], results(loom, 1))
    assert buffer(loom, length) == f
    assert zlib.crc32(f[:-4]).to_bytes(4, "little") == f[-4:]
    assert loom.badop() == 0


def test_eth_rx_two_level_jitter_back_to_back(backend):
    """Three frames 96 bit times apart (4.4.2), every crossing moved by
    +13.5 or -13.5 ns: three reports, in order, all good."""
    fs = [frame_of(64, 1), frame_of(65, 2), frame_of(66, 3)]
    bench, board, loom = boot(backend)
    line = noisy(7)
    for f in fs:
        line.frame(f, jitter_ps=J135, shape="two").gap()
    line.idle(1_000_000)
    play(bench, board, line, loom)
    check_good(loom, fs, results(loom, 3))
    assert buffer(loom, 66) == fs[2]


def between(line):
    """What a 10BASE-T pair carries between frames: the gap, noise below the
    squelch level, a link pulse (14.2.1.1 [S]), more noise, then quiet."""
    return line.gap().noise(3).idle(2_000_000).nlp().idle(2_000_000).noise(3).idle(3_000_000)


def test_eth_rx_link_pulses_and_noise_between_frames(backend):
    """The reference sender (b): three frames with noise and a link pulse in
    every gap, the jitter shapes alternating at 13.5 ns: three good reports
    (the pulse and the noise are no frame and no error) and the last
    frame's bytes in the buffer."""
    fs = [frame_of(64, 21), frame_of(97, 22), frame_of(70, 23)]
    bench, board, loom = boot(backend)
    line = noisy(41)
    for i, f in enumerate(fs):
        line.frame(f, jitter_ps=J135, shape=("uniform", "two")[i % 2])
        between(line)
    play(bench, board, line, loom)
    check_good(loom, fs, results(loom, 3))
    assert buffer(loom, 70) == fs[2]


# ------------------------------------------------------------ dribble bits
def dribble_of(k, seed):
    return [(seed >> i) & 1 for i in range(k)]


def test_eth_rx_dribble_bits_good_fcs(backend):
    """Frames with 1 to 7 bits after the FCS (the reference sender's
    ``dribble``). 802.3 4.2.4.2.1 / 4.2.9 [S]: the MAC cuts a frame to its
    last whole octet and checks the FCS there, and a good one is received.
    eth_rx's header: LEN the whole octets, STATUS FCSOK with DRIB = the
    bits cut, ERR clear (6.13.6 delivers whole octets only)."""
    fs = [frame_of(64 + (k % 2), 30 + k) for k in range(1, 8)]
    bench, board, loom = boot(backend)
    line = noisy(43)
    for k, f in enumerate(fs, 1):
        line.frame(f, jitter_ps=J135, shape=("uniform", "two")[k % 2],
                   dribble=dribble_of(k, 0x5A + k)).gap()
    line.idle(1_000_000)
    play(bench, board, line, loom)
    got = results(loom, 7)
    assert got == [(len(f), good(len(f)) | k) for k, f in enumerate(fs, 1)]
    assert buffer(loom, len(fs[-1])) == fs[-1]


def test_eth_rx_dribble_bits_bad_fcs(backend):
    """1 to 7 dribble bits on frames whose FCS is bad at the last whole octet:
    802.3's alignmentError (4.2.4.2.1 [S]). eth_rx: FCSOK 0, ERR, CAUSE 0,
    DRIB = the bits cut, LEN the whole octets; the host tells an alignment
    error (DRIB != 0) from an FCS error (DRIB = 0)."""
    fs = []
    for k in range(1, 8):
        f = bytearray(frame_of(64 + (k % 2), 50 + k))
        f[30 + k] ^= 1 << k
        fs.append(bytes(f))
    bench, board, loom = boot(backend)
    line = noisy(47)
    for k, f in enumerate(fs, 1):
        line.frame(f, jitter_ps=J135, dribble=dribble_of(k, 0xA5 ^ k)).gap()
    line.idle(1_000_000)
    play(bench, board, line, loom)
    got = results(loom, 7)
    assert got == [(len(f), ERR | (ONE if len(f) % 2 else 0) | k)
                   for k, f in enumerate(fs, 1)]


@pytest.mark.parametrize("shape", ["uniform", "two"])
def test_eth_rx_512_bytes(backend, shape):
    """512 octets at 13.5 ns, both jitter shapes (17 k clocks a frame)."""
    f = frame_of(512, 5)
    bench, board, loom = boot(backend)
    line = noisy(11)
    line.frame(f, jitter_ps=J135, shape=shape).idle(1_000_000)
    play(bench, board, line, loom)
    check_good(loom, [f], results(loom, 1))
    assert buffer(loom, 512) == f


@pytest.mark.parametrize("shape", ["uniform", "two"])
def test_eth_rx_largest_frame_and_sender_offset(backend, shape):
    """MAXB (768) octets from a sender 100 ppm fast (7.3.2 [S]) at 13.5 ns,
    both jitter shapes, with the carrier comparator dropping 20 ns around
    each crossing (25 k clocks a frame)."""
    f = frame_of(MAXB, 9)
    bench, board, loom = boot(backend)
    line = noisy(13, ppm=100.0)
    line.frame(f, jitter_ps=J135, shape=shape, dropout_ps=20_000).idle(1_000_000)
    play(bench, board, line, loom)
    check_good(loom, [f], results(loom, 1))
    assert buffer(loom, MAXB) == f


# ------------------------------------------------------------------ errors
def test_eth_rx_bad_fcs_reported(backend):
    """One bit of the payload flipped after the FCS was computed: FCSOK = 0
    and ERR, LEN still the frame's; then a good frame is good."""
    bad = bytearray(frame_of(64, 4))
    bad[20] ^= 0x10
    ok = frame_of(64, 6)
    bench, board, loom = boot(backend)
    line = noisy(17)
    line.frame(bytes(bad), jitter_ps=J135).gap(200).frame(ok, jitter_ps=J135).idle(1_000_000)
    play(bench, board, line, loom)
    (l1, s1), (l2, s2) = results(loom, 2)
    assert l1 == 64 and s1 & ERR and not s1 & FCSOK and cause(s1) == 0
    assert (l2, s2) == (64, good(64))


def test_eth_rx_frame_cut_short_reported(backend):
    """The pair goes quiet after 64 + 30 * 8 + 5 bits (mid octet 31, no
    TP_IDL). The decoder misses the next mid-cell crossing within a cell,
    before the carrier filter (RXC high within 8 clocks, 200 ns) lets go,
    so the frame ends as a missing transition (6.13.5, 6.13.6: CAUSE 0):
    LEN 30 (the whole octets), DRIB 5, no FCSOK, ERR; the next frame is
    good."""
    cut = frame_of(64, 8)
    ok = frame_of(64, 10)
    bench, board, loom = boot(backend)
    line = noisy(19)
    line.frame(cut, jitter_ps=J135, cut_bits=64 + 30 * 8 + 5).gap(200)
    line.frame(ok, jitter_ps=J135).idle(1_000_000)
    play(bench, board, line, loom)
    (l1, s1), (l2, s2) = results(loom, 2)
    assert (l1, s1) == (30, ERR | 5)
    assert (l2, s2) == (64, good(64))


def test_eth_rx_carrier_lost_reported(backend):
    """RXC falls after 64 + 20 * 8 bits while the data comparator still
    sees every crossing (the signal sinks below the squelch level): the
    frame ends as carrier lost (CAUSE 1) with ERR and no FCSOK, about 20
    octets delivered. The rest of the frame, with no carrier, may count as
    a false start (FALSC, which is not an error); the next frame is good."""
    lost = frame_of(64, 16)
    ok = frame_of(64, 18)
    bench, board, loom = boot(backend)
    line = noisy(37)
    line.frame(lost, jitter_ps=J135, squelch_bits=64 + 20 * 8).gap(200)
    line.frame(ok, jitter_ps=J135).idle(1_000_000)
    play(bench, board, line, loom)
    (l1, s1), (l2, s2) = results(loom, 2)
    assert s1 & ERR and not s1 & FCSOK and cause(s1) == 1
    assert 20 <= l1 <= 22                    # the carrier filter's 200 ns
    assert (l2, s2 & ~FALSC) == (64, good(64))


def test_eth_rx_fifo_overflow_reported(backend):
    """The slowed reader (DLY 120 after every pop, one word each 64
    clocks): words are dropped, the report has WLOST, OVFL and ERR."""
    f = frame_of(64, 12)
    bench, board, loom = boot(backend, slow_program())
    line = noisy(23)
    line.frame(f, jitter_ps=J135).idle(1_000_000)
    play(bench, board, line, loom, tail=6000)
    ((n, s),) = results(loom, 1)
    assert s & WLOST and s & OVFL and s & ERR
    assert n < 64


def test_eth_rx_beyond_the_buffer_truncated(backend):
    """800 octets: LEN counts all of them, STATUS has TRUNC and ERR (FCSOK
    stays 1: the frame itself was good), the buffer holds the first 768."""
    f = frame_of(800, 14)
    bench, board, loom = boot(backend)
    line = noisy(29)
    line.frame(f, jitter_ps=J135).idle(1_000_000)
    play(bench, board, line, loom)
    ((n, s),) = results(loom, 1)
    assert n == 800 and s & TRUNC and s & ERR and s & FCSOK
    assert buffer(loom, MAXB) == f[:MAXB]


# ---------------------------------------------------------------- loopback
@pytest.mark.parametrize("length", [42, 101])
def test_eth_rx_loopback_from_eth_tx(backend, length):
    """``firmware/eth_tx.loom`` on the golden model sends a frame (an ARP
    request padded to 60, or 101 bytes); its TD+/TD- pads, sampled each
    clock, are replayed on the pair with +-13.5 ns uniform jitter on every
    crossing, between noise and link pulses, into ``eth_rx.loom`` on this
    backend. LEN = the padded frame plus its FCS, STATUS good, and the
    buffer holds the frame and the FCS that ``zlib.crc32`` gives."""
    from tools.tests import test_fw_eth_tx as etx
    from tools.tests.fw_backend import MODEL

    data = etx.arp_request() if length == 42 else etx.sample_frame(length, 3)
    tb, trace, tl = etx.boot(MODEL, data)
    tl.push(0, [0x8000 | len(data)])
    etx.wait_for(tb, trace, "frame", 1, etx.frame_clocks(length) + 3000)
    assert tl.pop(0) == [etx.GOOD]
    padded = data + bytes(max(0, 60 - len(data)))
    f = padded + ref.fcs(padded)
    (a, b, kind), = [s for s in trace.segments() if s[2] == "frame"]
    bench, board, loom = boot(backend)
    line = noisy(31)
    line.pair(trace.tdp[a - 8:b + 8], trace.tdn[a - 8:b + 8], T_PS, jitter_ps=J135)
    line.idle(2_000_000).nlp().idle(500_000)
    play(bench, board, line, loom)
    check_good(loom, [f], results(loom, 1))
    assert buffer(loom, len(f)) == f


P_LINK = 10          # eth_tx's link pulse period, 40 us (its RTL scaling of 16 ms)


def replay(line, trace, jitter_ps, noise=3):
    """Every driven run of ``trace`` (link pulses and frames) on the pair with
    ``jitter_ps`` on each data crossing, the quiet between them kept as long
    as eth_tx left it, with ``noise`` pulses below the squelch level in the
    middle third of every quiet stretch of 4 us or more."""
    last = None
    for a, b, kind in trace.segments():
        if last is not None:
            gap = (a - last) * T_PS
            end = line.t + gap
            if gap >= 4_000_000 and noise:
                line.idle(gap // 3).noise(noise)
            line.idle(max(0, end - line.t))
        line.pair(trace.tdp[a:b + 8], trace.tdn[a:b + 8], T_PS, jitter_ps=jitter_ps)
        last = b + 8


@pytest.mark.parametrize("length", [64, 512, MAXB])
def test_eth_rx_loopback_link_pulses_and_noise(backend, length):
    """Sender (a): ``eth_tx.loom`` on the golden model with link pulses on
    (P = 10) sends two frames of ``length`` octets with the FCS (the first
    from its buffer, the second loaded through INQ), link pulses before,
    between and after. Its pads are replayed on the pair with +-13.5 ns
    uniform jitter on every crossing and noise in every quiet stretch, into
    ``eth_rx.loom`` on this backend: two good reports and the second frame,
    FCS included, in the buffer."""
    from tools.tests import test_fw_eth_tx as etx
    from tools.tests.fw_backend import MODEL

    d1, d2 = etx.sample_frame(length - 4, 1), etx.sample_frame(length - 4, 2)
    tb, trace, tl = etx.boot(MODEL, d1, period=P_LINK)
    pulse = P_LINK * etx.UNIT
    etx.wait_for(tb, trace, "nlp", 2, 3 * pulse + 4000)
    tl.push(0, [0x8000 | len(d1)])
    etx.wait_for(tb, trace, "frame", 1, etx.frame_clocks(length) + pulse + 4000)
    etx.wait_for(tb, trace, "nlp", trace.done["nlp"] + 2, 3 * pulse)
    w = etx.words_of(d2)
    tl.push(0, [len(w)] + w + [0x8000 | len(d2)])
    etx.wait_for(tb, trace, "frame", 2, etx.frame_clocks(length) + 40 * len(w) + 20000)
    etx.wait_for(tb, trace, "nlp", trace.done["nlp"] + 1, 2 * pulse)
    assert tl.pop(0, 2) == [etx.GOOD, etx.GOOD]
    kinds = [k for _, _, k in trace.segments()]
    i, j = kinds.index("frame"), len(kinds) - 1 - kinds[::-1].index("frame")
    assert "nlp" in kinds[:i] and "nlp" in kinds[i:j] and "nlp" in kinds[j:]
    fs = [d + ref.fcs(d) for d in (d1, d2)]
    bench, board, loom = boot(backend)
    line = noisy(53)
    replay(line, trace, J135)
    line.idle(1_000_000)
    play(bench, board, line, loom)
    check_good(loom, fs, results(loom, 2))
    assert buffer(loom, length) == fs[1]
