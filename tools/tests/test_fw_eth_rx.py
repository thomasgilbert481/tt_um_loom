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
model gets the falling values as ``ui_fall`` (section 10), the RTL bench here
writes the pads a quarter clock before each edge. The clock is the board's
40 MHz (25 ns, 50 % duty) in line time, whatever the RTL bench's own period.

Expected values come from 802.3 and the program's header: LEN is the frame's
length with the FCS, STATUS 0x0010 (0x0018 when LEN is odd) for a good frame,
and the bytes in the buffer are the frame's, first octet low (6.13.5).
"""

from __future__ import annotations

import re
import sys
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
        v = self.rise(cycle)
        for port, bit in self.pads:
            drive.set((port, bit), (v >> bit) & 1)


# ---------------------------------------------------- benches with falling samples
def _model_bench(backend, board):
    """The model's bench, with ``ui_fall`` from the board at every cycle."""
    bench = backend.bench(features=("FIFO", "DMEM", "ERX"), imem_words=IMEM)
    m = bench.machine
    plain = m.set_pad_inputs

    def set_pad_inputs(ui_in=None, uio_in=None, ui_fall=None):
        if ui_in is not None and ui_fall is None:
            ui_fall = (ui_in & ~board.mask) | board.fall(m.cycle)
        plain(ui_in=ui_in, uio_in=uio_in, ui_fall=ui_fall)

    m.set_pad_inputs = set_pad_inputs
    return bench


def _rtl_bench(backend, board):
    """``RtlBench`` with every cycle split in quarters: the rising value is
    written a quarter after the falling edge, the falling value a quarter
    after the rising edge, so each edge samples its own value (6.13.2)."""
    mod = sys.modules[type(backend).__module__]
    from cocotb.triggers import Timer

    class ErxRtlBench(mod.RtlBench):
        async def _cycles(self, count):
            dut = self.dut
            clk, ui_in, uio_drv = dut.clk, dut.ui_in, dut.uio_drv
            q = Timer(mod.HALF_NS // 2, unit="ns")
            d, lines = self._drive, self.lines
            for _ in range(count):
                await q                         # a quarter after the falling edge
                cycle = self._cycle
                uo = mod._pads(dut.uo_out)
                out = mod._int(dut.uio_out)
                oe = mod._int(dut.uio_oe)
                d.clear()
                for model in self.models:
                    model.drive(d, cycle)
                ui, uio, conflict = mod.resolve_pads(d, out, oe, self.pullups, self.ui_idle)
                if conflict:
                    self.contentions.append((cycle, conflict))
                ui_in.value = ui
                if uio != self._uio:
                    uio_drv.value = uio
                    self._uio = uio
                record = self._record(cycle) if self.observers else None
                lines.cycle, lines.ui, lines.uio = cycle, ui, uio
                lines.uo, lines.uio_out, lines.uio_oe = uo, out, oe
                for model in self.models:
                    model.observe(lines)
                for fn in self.observers:
                    fn(record)
                self._cycle = cycle + 1
                await q
                clk.value = 1                   # edge cycle + 1 samples ``ui``
                await q
                fall = (ui & ~board.mask) | board.fall(cycle + 1)
                ui_in.value = fall
                self._ui = fall
                await q
                clk.value = 0                   # the falling edge inside cycle + 1

    return ErxRtlBench(backend.dut)


# ------------------------------------------------------------------ setup
def boot(backend, prog=RX):
    """Load the program, run thread 0 and let it enable the receiver."""
    board = Board()
    bench = (_model_bench if backend.name == "model" else _rtl_bench)(backend, board)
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


@model_only("512 octets is 17 k clocks; the 64-octet cases prove the path on the RTL")
@pytest.mark.parametrize("shape", ["uniform", "two"])
def test_eth_rx_512_bytes(backend, shape):
    f = frame_of(512, 5)
    bench, board, loom = boot(backend)
    line = noisy(11)
    line.frame(f, jitter_ps=J135, shape=shape).idle(1_000_000)
    play(bench, board, line, loom)
    check_good(loom, [f], results(loom, 1))
    assert buffer(loom, 512) == f


@model_only("768 octets is 25 k clocks")
def test_eth_rx_largest_frame_and_sender_offset(backend):
    """MAXB (768) octets from a sender 100 ppm fast (7.3.2 [S]) at 13.5 ns,
    with the carrier comparator dropping 20 ns around each crossing."""
    f = frame_of(MAXB, 9)
    bench, board, loom = boot(backend)
    line = noisy(13, ppm=100.0)
    line.frame(f, jitter_ps=J135, dropout_ps=20_000).idle(1_000_000)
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


@model_only("800 octets: 27 k clocks; control flow beyond the buffer")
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
