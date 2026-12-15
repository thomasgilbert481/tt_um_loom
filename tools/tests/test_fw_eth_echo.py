"""L3-ECHO: ``firmware/eth_echo.loom``, receive and send back, on the model and the RTL.

Thread 0 receives (``eth_rx.loom``'s loop), thread 1 sends (``eth_tx.loom``'s
feed): every good frame of 64 bytes or more comes back on TD+/TD- with the
two addresses swapped and a fresh FCS. The line in comes from the 802.3
reference transmitter ``tools/protomodels/ethernet_tx_ref.py`` through the
board of ``test_fw_eth_rx`` (6.13.1, OCT = 1, falling-edge values given with
``Drive.set_fall``); the line out is decoded by the reference receiver
``tools/protomodels/ethernet.py`` (``test_fw_eth_tx.Trace``). Expected bytes
come from the frame sent and ``zlib.crc32``, never from the model.
"""

from __future__ import annotations

import pytest

from tools.loomasm import assemble
from tools.loomisa import REPO, load
from tools.protomodels import ethernet_tx_ref as ref
from tools.tests import test_fw_eth_rx as erx
from tools.tests import test_fw_eth_tx as etx

ISA = load()
IMEM = 512
SRC = (REPO / "firmware" / "eth_echo.loom").read_text()
ECHO = assemble(SRC, isa=ISA, strict=True)
assert ECHO.diagnostics == [], ECHO.diagnostics
BUF, MAXB = ECHO.symbols["BUF"], ECHO.symbols["MAXB"]
P_LINK = 10                          # link pulses every 40 us, as test_fw_eth_tx on the RTL


def boot(backend):
    """Both threads running, link pulses at P = 10."""
    if backend.name == "model":
        bench = backend.bench(features=("FIFO", "SETPD", "DMEM", "ETX", "ERX"),
                              imem_words=IMEM)
    else:
        bench = backend.bench()
    board = bench.add(erx.Board())
    trace = bench.add(etx.Trace())
    loom = backend.loom(bench, isa=ISA)
    loom.load(dict(ECHO.words))
    loom.run([0, 1])
    loom.push(1, [0x4000 | P_LINK])
    bench.step(100)
    return bench, board, trace, loom


def swapped(f):
    """The frame without its FCS, destination and source exchanged."""
    return f[6:12] + f[0:6] + f[12:-4]


def echoes(trace):
    return [f for f in trace.frames()]


def test_eth_echo_one_frame(backend):
    """A 64-byte frame at +-13.5 ns jitter after noise and a link pulse:
    OUTQ[0] reports it good, OUTQ[1] the send good (0x8004), and TD+/TD-
    carry it back with the addresses swapped, a good FCS and TP_IDL, with
    link pulses before it."""
    f = erx.frame_of(64, 61)
    bench, board, trace, loom = boot(backend)
    line = erx.noisy(61)
    line.frame(f, jitter_ps=erx.J135).idle(140_000_000)     # the echo: about 60 us
    erx.play(bench, board, line, loom)
    assert erx.results(loom, 1) == [(64, erx.good(64))]
    (e,) = echoes(trace)
    etx.check_frame(e, swapped(f))
    assert loom.pop(1) == [etx.GOOD]
    assert any(k == "nlp" for _, _, k in trace.segments())


def test_eth_echo_largest_frame_then_a_short_one(backend):
    """MAXB (512) bytes with the FCS, two-level jitter, then 65 bytes once the
    first echo is done: both reported good and both sent back swapped, the
    second at least 96 bit times after the first (eth_tx's gap)."""
    fs = [erx.frame_of(MAXB, 62), erx.frame_of(65, 63)]
    bench, board, trace, loom = boot(backend)
    line = erx.noisy(62)
    line.frame(fs[0], jitter_ps=erx.J135, shape="two").idle(500_000_000)
    line.noise(3).nlp().idle(2_000_000)
    line.frame(fs[1], jitter_ps=erx.J135).idle(140_000_000)
    erx.play(bench, board, line, loom)
    assert erx.results(loom, 2) == [(len(f), erx.good(len(f))) for f in fs]
    e1, e2 = echoes(trace)
    etx.check_frame(e1, swapped(fs[0]))
    etx.check_frame(e2, swapped(fs[1]))
    assert e2.decoded.start - etx.last_bit_end(e1) >= etx.IFG
    assert loom.pop(1, 2) == [etx.GOOD, etx.GOOD]


def test_eth_echo_frames_during_the_echo_dropped(backend):
    """Frame A; frame B starts 20 us after A ends, while A's echo is on the
    wire, and is still arriving when the buffer comes back; frame C comes
    later. A and C are reported and echoed; B is dropped whole (no report,
    no echo), and C's bytes are C's, not B's tail."""
    a, b, c = erx.frame_of(64, 64), erx.frame_of(64, 65), erx.frame_of(100, 66)
    bench, board, trace, loom = boot(backend)
    line = erx.noisy(64)
    line.frame(a, jitter_ps=erx.J135).idle(20_000_000)
    line.frame(b, jitter_ps=erx.J135).idle(150_000_000)
    line.frame(c, jitter_ps=erx.J135).idle(160_000_000)
    erx.play(bench, board, line, loom)
    assert erx.results(loom, 2) == [(64, erx.good(64)), (100, erx.good(100))]
    ea, ec = echoes(trace)
    etx.check_frame(ea, swapped(a))
    etx.check_frame(ec, swapped(c))
    assert loom.pop(1, 2) == [etx.GOOD, etx.GOOD]


def test_eth_echo_bad_and_short_frames_not_sent(backend):
    """A bad FCS, and a 60-byte frame with a good FCS (shorter than 802.3's
    64-byte minimum, 4.4.2): both reported, neither echoed; then a good one
    is."""
    bad = bytearray(erx.frame_of(64, 67))
    bad[25] ^= 4
    runt, ok = erx.frame_of(60, 68), erx.frame_of(64, 69)
    bench, board, trace, loom = boot(backend)
    line = erx.noisy(67)
    for f in (bytes(bad), runt):
        line.frame(f, jitter_ps=erx.J135).gap(200)
    line.frame(ok, jitter_ps=erx.J135).idle(140_000_000)
    erx.play(bench, board, line, loom)
    (l1, s1), (l2, s2), (l3, s3) = erx.results(loom, 3)
    assert l1 == 64 and s1 & erx.ERR and not s1 & erx.FCSOK
    assert (l2, s2) == (60, erx.good(60))
    assert (l3, s3) == (64, erx.good(64))
    (e,) = echoes(trace)
    etx.check_frame(e, swapped(ok))
    assert loom.pop(1) == [etx.GOOD]


def test_eth_echo_link_pulse_period_kept(backend):
    """The echo test in the pulse wait costs two slots a unit; the waits
    count from the deadline: pulses stay exactly P * 160 clocks apart, 4 clocks wide, and the
    first after an echo rises P * 160 clocks after its TP_IDL ends
    (eth_tx's contract)."""
    f = erx.frame_of(64, 70)
    bench, board, trace, loom = boot(backend)
    pulse = P_LINK * etx.UNIT
    etx.wait_for(bench, trace, "nlp", 3, 4 * pulse + 4000)
    line = ref.Line(seed=70)
    line.frame(f, jitter_ps=erx.J135).idle(4 * pulse * erx.T_PS)
    erx.play(bench, board, line, loom)
    (e,) = echoes(trace)
    etx.check_frame(e, swapped(f))
    pulses = trace.nlps()
    for a, b in pulses:
        etx.check_nlp(trace, a, b)
    before = [a for a, _ in pulses if a < e.decoded.start]
    after = [a for a, _ in pulses if a > e.decoded.idle_at]
    assert len(before) >= 3 and len(after) >= 3
    etx.check_period(before, P_LINK)
    etx.check_period(after, P_LINK)
    assert after[0] - e.decoded.idle_at == pulse
