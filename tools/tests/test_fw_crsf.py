"""L3-CRSF on the model and the RTL: firmware/crsf_rx.loom and crsf_tx.loom.

CRSF (Crossfire / ExpressLRS): UART 8N1 at 420000 baud, frames of an
address, a length, a type, a payload and a CRC-8 (0xD5) over the type and
the payload; the RC-channels frame (0x16) carries 16 channels of 11 bits.
``tools.protomodels.crsf`` is the reference model (CRC-8, channel packing,
frames, a stream decoder, the line sender and receiver), written from the
TBS spec and the Betaflight and ExpressLRS sources its docstring cites.
Expected values come from those sources through the model, from the
programs' headers (the status words, the counters, the data layout, the
frame period) and from SEMANTICS (one slot every 4 clocks), never from
what the model or the RTL did.

Clocks. Every scenario runs at the chip's signed-off clock, 45.45 MHz
(22 ns), and the real rate, 420000 baud: a bit is 108.2 clocks. The
receiver's tick is a quarter bit (TICK_INT 27, TICK_FRAC 14), the
transmitter's a bit (108, 57); both programs' deadline pairs are proved
for those ticks, so they meet their timing at 45.45 MHz. One model
scenario repeats the receiver at 50 MHz (119.05 clocks a bit).

The RTL runs three scenarios: the receiver fed by the model (an RC frame,
a link-statistics frame back to back, then a second RC frame), the
transmitter alone (an RC frame and its link statistics, every edge
measured), and the two on two threads with OUT0 wired to IN0. The
rejections, the out-of-sync start, the rate variants and the period run on
the model only.

Every body that takes a ``backend`` (``tools/tests/fw_backend.py``) runs
on the golden model under pytest and on the RTL under ``test/test_fw.py``.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import crsf
from tools.protomodels.bench import Model, pad_of
from tools.protomodels.crsf import CrsfRx, CrsfTx
from tools.tests.fw_backend import model_only

ISA = load()
IMEM = 512
FW = REPO / "firmware"
RX = assemble_file(FW / "crsf_rx.loom", isa=ISA, imem_words=IMEM, strict=True)
TX = assemble_file(FW / "crsf_tx.loom", isa=ISA, imem_words=IMEM, strict=True)

CLOCK = 1e9 / 22                # 45.45 MHz, the signed-off clock
BIT = CLOCK / crsf.BAUD         # 108.2 clocks
RX_TICK = (27, 14)              # crsf_rx: a quarter bit (header)
TX_TICK = (108, 57)             # crsf_tx: a bit (header)
RX_TICK_50 = (29, 195)          # crsf_rx at 50 MHz (header)
GAP_BITS = 50                   # crsf_rx's frame gap (header)

# crsf_rx's data memory and status word (header).
TABA, TABB, GOOD, CUR = 0x100, 0x110, 0x120, 0x125
RCRC, RLEN, RTRUNC, RFERR = 1, 2, 3, 4


def status(ftype, rc=False, reason=0):
    """crsf_rx's status word (header): the type, bit 8 for a channels
    frame for the flight controller, the reason in bits 15:12."""
    return (reason << 12) | (0x100 if rc else 0) | ftype


def features(backend, **kwargs):
    """FIFOs, the bit engine and LD/ST with the 512-word memory on the
    model; the RTL has all of them."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "BE", "BEENC", "DMEM"),
                             imem_words=IMEM, **kwargs)
    return backend.bench(**kwargs)


class Wire(Model):
    """The board wire from OUT0 to IN0, one clock late; high (UART idle)
    before the first cycle."""

    def __init__(self, src="OUT0", dst="IN0"):
        self.src, self.dst, self.level = pad_of(src), pad_of(dst), 1

    def drive(self, drive, cycle):
        drive.set(self.dst, self.level)

    def observe(self, lines):
        self.level = lines.get(self.src)


def start(backend, bench, images, ticks, threads):
    """Load ``images`` (merged), set each thread's tick, run ``threads``."""
    words = {}
    for image in images:
        words.update(image)
    loom = backend.loom(bench, isa=ISA)
    loom.load(words)
    for thread, (tick_int, tick_frac) in ticks.items():
        loom.write_csr(thread, "TICK_INT", tick_int)
        loom.write_csr(thread, "TICK_FRAC", tick_frac)
    loom.run(list(threads), exclusive=True)
    return loom


def memory(loom, addr, count=1):
    """Data memory words, read with every thread halted (IMEM space)."""
    loom.halt([0, 1, 2, 3])
    return loom.read_imem(addr, count)


def channels(seed):
    """Sixteen 11-bit values that differ in every bit position, with the
    two ends of the field and the CRSF range among them."""
    vals = [(seed * 131 + k * 389 + (k << 7)) % 2048 for k in range(16)]
    vals[seed % 16] = 0
    vals[(seed + 5) % 16] = 2047
    vals[(seed + 9) % 16] = crsf.CH_MIN
    vals[(seed + 13) % 16] = crsf.CH_MAX
    return vals


def published(loom):
    """The table CUR points at (crsf_rx header)."""
    cur = memory(loom, CUR)[0]
    assert cur in (TABA, TABB), hex(cur)
    return memory(loom, cur, 16)


# ================================================================ crsf_rx
def boot_rx(backend, *, bit=BIT, tick=RX_TICK):
    """crsf_rx on thread 0 with a CRSF sender on IN0, running; the line
    idles long enough for the receiver's first gap."""
    bench = features(backend)
    tx = bench.add(CrsfTx("IN0", bit))
    loom = start(backend, bench, [RX.words], {0: tick}, [0])
    tx.idle_until(bench.cycle + (GAP_BITS + 10) * bit)
    return bench, loom, tx


def settle(bench, tx, bit=BIT):
    """Run until the sender is done and the last frame is reported (a
    quarter bit after its stop bit, then the report's 15 slots)."""
    assert bench.run_until(lambda: not tx.busy, 2000000, every=200)
    bench.step(int(4 * bit))


def gap(tx, bit=BIT, bits=GAP_BITS + 10):
    tx.idle_until(tx.end + bits * bit)


def test_crsf_rx_takes_rc_frames_back_to_back_with_telemetry(backend):
    """After a gap: RC frame A, a link-statistics frame back to back with
    it, then after a gap RC frame B: three good-frame words (the RC ones
    with bit 8), B's channels in the table CUR points at, GOOD = 3 and no
    error counted. The link-statistics frame's word is pushed in its first
    start bit (back to back), so all three arrive."""
    bench, loom, tx = boot_rx(backend)
    a, b = channels(1), channels(2)
    tx.send_bytes(crsf.rc_frame(a) + crsf.link_stats_frame([60, 70, 100, 12, 0, 4, 3, 55, 98, 9]))
    gap(tx)
    tx.send_bytes(crsf.rc_frame(b))
    settle(bench, tx)
    assert loom.pop(0, 3) == [status(0x16, True), status(0x14), status(0x16, True)]
    assert published(loom) == b
    assert memory(loom, GOOD, 5) == [3, 0, 0, 0, 0]
    assert loom.badop() == 0


@model_only("eight frames, each with one fault; the RTL scenario runs the same receiver")
def test_crsf_rx_rejects_bad_frames_and_counts_them(backend):
    """A good RC frame A, then: B with a payload bit flipped (CRC), length
    bytes 1 and 63 (out of 2 .. 62), B cut after 12 bytes (a gap inside
    it), B with a low stop bit in its payload, B from address 0xEE (good
    but not for the flight controller), and a 0x16 frame of length 25
    (good, not taken): one word each with exactly its reason, every
    counter as the header lays them out, and the published channels A's."""
    bench, loom, tx = boot_rx(backend)
    a, b = channels(3), channels(4)
    fb = crsf.rc_frame(b)
    flipped = list(fb)
    flipped[10] ^= 0x10
    long16 = crsf.frame(crsf.TYPE_RC, crsf.pack_channels(b) + [0x55])
    words = []
    for data, kwargs in ((crsf.rc_frame(a), {}), (flipped, {}),
                         ([0xC8, 1, 0x16, 0x00], {}), ([0xC8, 63, 0x16], {}),
                         (fb[:12], {}), (fb, {"stop_low": [9]}),
                         (crsf.rc_frame(b, addr=crsf.ADDR_TX), {}), (long16, {})):
        tx.send_bytes(data, **kwargs)
        gap(tx)
        settle(bench, tx)
        bench.step(int(GAP_BITS * BIT))
        words.extend(loom.pop_available(0))
    assert words == [status(0x16, True), status(0x16, True, RCRC), status(0, False, RLEN),
                     status(0, False, RLEN), status(0x16, True, RTRUNC),
                     status(0x16, True, RFERR), status(0x16), status(0x16)], \
        [hex(w) for w in words]
    assert memory(loom, GOOD, 5) == [3, 1, 2, 1, 1]
    assert published(loom) == a


@model_only("an out-of-sync start; the RTL scenario starts on an idle line")
def test_crsf_rx_ignores_a_frame_it_did_not_see_begin(backend):
    """A frame that starts at once after RUN, before the receiver has seen
    50 bits of idle, is not taken and not reported; the next, after a gap,
    is."""
    bench = features(backend)
    tx = bench.add(CrsfTx("IN0", BIT))
    loom = start(backend, bench, [RX.words], {0: RX_TICK}, [0])
    a, b = channels(5), channels(6)
    tx.send_bytes(crsf.rc_frame(a)[5:] + crsf.rc_frame(a))
    gap(tx)
    tx.send_bytes(crsf.rc_frame(b))
    settle(bench, tx)
    assert loom.pop_available(0) == [status(0x16, True)]
    assert published(loom) == b and memory(loom, GOOD, 5) == [1, 0, 0, 0, 0]


@model_only("rate variants of the scenario the RTL runs")
@pytest.mark.parametrize("baud, clock, tick", [
    (crsf.BAUD_TBS, CLOCK, RX_TICK),            # TBS's 416666 with the 420000 setting
    (crsf.BAUD * 1.02, CLOCK, RX_TICK),         # a sender 2 % fast
    (crsf.BAUD * 0.98, CLOCK, RX_TICK),         # 2 % slow
    (crsf.BAUD, 50e6, RX_TICK_50),              # the 50 MHz tick
])
def test_crsf_rx_rates(backend, baud, clock, tick):
    """Three RC frames back to back from a sender at ``baud``, with the
    receiver's tick for ``clock``: all three taken."""
    bit = clock / baud
    bench, loom, tx = boot_rx(backend, bit=bit, tick=tick)
    frames = [channels(7), channels(8), [0] * 16]
    tx.send_bytes(sum((crsf.rc_frame(c) for c in frames), []))
    settle(bench, tx, bit)
    assert loom.pop(0, 3) == [status(0x16, True)] * 3
    assert published(loom) == frames[-1]


@model_only("a sweep of the idle time between frames")
def test_crsf_rx_any_idle_between_frames(backend):
    """Pairs of RC frames with 0 to 4 bit times of idle between them, in
    steps of a quarter bit (the receiver's tick), and at 49 to 51 bits
    (either side of its 50-bit gap): every frame taken. The idle after a
    frame's CRC byte is where the receiver reports it, testing the line
    between the steps (header)."""
    bench, loom, tx = boot_rx(backend)
    idles = [q / 4 for q in range(17)] + [49, 50, 51]
    for k, idle in enumerate(idles):
        a, b = channels(20 + k), channels(40 + k)
        tx.send_bytes(crsf.rc_frame(a))
        tx.idle_until(tx.end + idle * BIT)
        tx.send_bytes(crsf.rc_frame(b))
        gap(tx)
        settle(bench, tx)
        assert loom.pop_available(0) == [status(0x16, True)] * 2, idle
        assert published(loom) == b, idle
        loom.run([0], exclusive=True)
    assert memory(loom, GOOD, 5) == [2 * len(idles), 0, 0, 0, 0]


@model_only("the channel extremes, one frame each")
def test_crsf_rx_channel_values_across_the_field(backend):
    """All channels 0, all 2047, all 992 (the worked frame, CRC 0xAD) and
    alternating 0 / 2047: each table exact."""
    bench, loom, tx = boot_rx(backend)
    for vals in ([0] * 16, [2047] * 16, [crsf.CH_MID] * 16, [0, 2047] * 8):
        tx.send_bytes(crsf.rc_frame(vals))
        gap(tx)
        settle(bench, tx)
        assert loom.pop(0, 1) == [status(0x16, True)]
        assert published(loom) == vals
        loom.run([0], exclusive=True)


# ================================================================ crsf_tx
# crsf_tx's data memory (header).
CHT, LSF, PERW, LSNW = 0x180, 0x190, 0x19A, 0x19B
TX_TICK_CLOCKS = TX_TICK[0] + TX_TICK[1] / 256
EDGE_WINDOW = 4                 # clocks an edge may sit off the bit grid (below)
LINK = [58, 61, 100, 11, 1, 5, 2, 70, 97, 8]


def tx_image(chans=None, period=None, lsn=None):
    """crsf_tx's image with its table, PERIOD and LSN (and LSC) replaced."""
    words = dict(TX.words)
    if chans is not None:
        words.update({CHT + k: v for k, v in enumerate(chans)})
    words.update({LSF + k: v for k, v in enumerate(LINK)})
    if period is not None:
        words[PERW] = period
    if lsn is not None:
        words[LSNW], words[LSNW + 1] = lsn, lsn
    return words


def bytes_ok(rx, n):
    """The first ``n`` bytes on OUT0: no framing error, and every edge of
    every byte within EDGE_WINDOW clocks of the nominal grid measured from
    its start edge. The window: each edge is the SHO after its WAITD, 0 to
    3 clocks after its tick (SEMANTICS 2), and the ticks of a fractional
    divider sit within a clock of the ideal grid (SEMANTICS 4), so 3 + 1
    clocks, 3.7 % of a bit; a UART samples mid-bit, half a bit (54 clocks)
    from either edge."""
    got = rx.frames[:n]
    assert len(got) == n, len(got)
    for f in got:
        assert not f.framing_error
        assert all(abs(off) <= EDGE_WINDOW for _, off in rx.edge_offsets(f)), rx.edge_offsets(f)
    return got


def test_crsf_tx_sends_channels_and_link_statistics(backend):
    """The image's channels (both ends of the field and the CRSF range
    among them) and LSN 1: a channels frame, then a link-statistics frame
    back to back with it, every byte back to back (each start edge 10
    bits after the last, to the grid) and every edge on the bit grid; the
    decoded frames good, with the channels and the ten bytes."""
    a = channels(10)
    bench = features(backend)
    rx = bench.add(CrsfRx("OUT0", TX_TICK_CLOCKS))
    loom = start(backend, bench, [tx_image(a, lsn=1)], {1: TX_TICK}, [1])
    assert bench.run_until(lambda: len(rx.frames) >= 40, int(600 * BIT), every=500)
    got = bytes_ok(rx, 40)
    for prev, nxt in zip(got, got[1:]):
        assert abs(nxt.start - prev.start - 10 * TX_TICK_CLOCKS) <= EDGE_WINDOW
    frames = rx.crsf_frames()
    assert [f.verdict for f in frames] == ["good", "good"]
    assert frames[0].channels == a
    assert (frames[1].ftype, frames[1].payload) == (crsf.TYPE_LINK_STATS, LINK)
    assert [b.value for b in got] == crsf.rc_frame(a) + crsf.link_stats_frame(LINK)
    assert loom.badop() == 0


@model_only("4 ms frames are 182 k clocks each")
@pytest.mark.parametrize("period", [1680, 700])
def test_crsf_tx_period(backend, period):
    """PERIOD 1680 (the image's, 4 ms at 420000 baud) and 700: three
    channels frames whose start edges are PERIOD ticks apart (within the
    edge window), no telemetry (LSN 0)."""
    bench = features(backend)
    rx = bench.add(CrsfRx("OUT0", TX_TICK_CLOCKS))
    start(backend, bench, [tx_image(period=None if period == 1680 else period)],
          {1: TX_TICK}, [1])
    assert bench.run_until(lambda: len(rx.frames) >= 78, int((200 + 3 * period) * BIT), every=1000)
    got = bytes_ok(rx, 78)
    starts = [got[26 * k].start for k in range(3)]
    for s0, s1 in zip(starts, starts[1:]):
        assert abs(s1 - s0 - period * TX_TICK_CLOCKS) <= EDGE_WINDOW
    assert [f.channels for f in rx.crsf_frames()] == [[crsf.CH_MID] * 16] * 3


@model_only("a sweep below the build time")
def test_crsf_tx_raises_a_short_period(backend):
    """PERIOD 300 with LSN 1: frames 563 ticks apart (400 sent, 163 the
    header's build and spare)."""
    bench = features(backend)
    rx = bench.add(CrsfRx("OUT0", TX_TICK_CLOCKS))
    start(backend, bench, [tx_image(period=300, lsn=1)], {1: TX_TICK}, [1])
    assert bench.run_until(lambda: len(rx.frames) >= 120, int(2000 * BIT), every=1000)
    got = bytes_ok(rx, 120)
    assert abs(got[80].start - got[40].start - 563 * TX_TICK_CLOCKS) <= EDGE_WINDOW
    assert [f.verdict for f in rx.crsf_frames()][:6] == ["good"] * 6


@model_only("INQ updates over three frames")
def test_crsf_tx_takes_channels_period_and_telemetry_from_inq(backend):
    """After the first frame (PERIOD 700) the host pushes channel 1 = 0,
    channel 16 = 2047, PERIOD 600 (75 * 8) and LSN 2. They are taken in the
    idle ticks before the second frame, which was built before them
    (header: a channel goes out in that frame or the next): the second
    frame has the old channels and starts 700 ticks after the first, the
    third has the new ones and starts 600 ticks after the second, and link
    statistics follow the third (LSC 2 at the update: the second frame
    counts it down, the third sends)."""
    bench = features(backend)
    rx = bench.add(CrsfRx("OUT0", TX_TICK_CLOCKS))
    loom = start(backend, bench, [tx_image(period=700)], {1: TX_TICK}, [1])
    assert bench.run_until(lambda: len(rx.frames) >= 26, int(1000 * BIT), every=500)
    for word in ((0 << 11) | 0, (15 << 11) | 2047, (16 << 11) | 75, (17 << 11) | 2):
        loom.push(1, [word])
    assert bench.run_until(lambda: len(rx.frames) >= 26 * 3 + 14, int(3000 * BIT), every=1000)
    got = bytes_ok(rx, 26 * 3 + 14)
    frames = rx.crsf_frames()
    want = [crsf.CH_MID] * 16
    want[0], want[15] = 0, 2047
    assert [f.ftype for f in frames[:4]] == [0x16, 0x16, 0x16, 0x14]
    assert frames[1].channels == [crsf.CH_MID] * 16 and frames[2].channels == want
    assert abs(got[26].start - got[0].start - 700 * TX_TICK_CLOCKS) <= EDGE_WINDOW
    assert abs(got[52].start - got[26].start - 600 * TX_TICK_CLOCKS) <= EDGE_WINDOW


# ============================================== crsf_rx and crsf_tx together
def test_crsf_tx_to_rx_on_two_threads_through_a_wire(backend):
    """crsf_tx on thread 1 (channels A, PERIOD 600, LSN 1) drives OUT0,
    wired to IN0, where crsf_rx on thread 0 takes the frames: two channels
    frames, each followed back to back by link statistics; four good-frame
    words, A published, GOOD 4."""
    a = channels(11)
    bench = features(backend)
    bench.add(Wire())
    rx = bench.add(CrsfRx("OUT0", TX_TICK_CLOCKS))
    loom = start(backend, bench, [RX.words, tx_image(a, 600, 1)],
                 {0: RX_TICK, 1: TX_TICK}, [0, 1])
    assert bench.run_until(lambda: len(rx.frames) >= 80, int(1500 * BIT), every=1000)
    bench.step(int(4 * BIT))
    assert [f.verdict for f in rx.crsf_frames()] == ["good"] * 4
    assert loom.pop(0, 4) == [status(0x16, True), status(0x14)] * 2
    assert published(loom) == a
    assert memory(loom, GOOD, 5) == [4, 0, 0, 0, 0]
    assert loom.badop() == 0


def test_crsf_programs_assemble_strict_with_every_pair_proved():
    """--strict and no diagnostic; every pair proved for the ticks the
    headers give (27 and 108 clocks: 420000 baud at 45.45 MHz); the
    layouts the headers give, with no word shared (they run together)."""
    for prog, thread, period in ((RX, 0, 27), (TX, 1, 108)):
        assert prog.diagnostics == []
        report = prog.deadlines[thread]
        assert report.period == period
        assert report.pairs and not report.infeasible and not report.unbounded
        assert report.worst_slack >= 0
    assert sorted(RX.threads) == [0] and sorted(TX.threads) == [1]
    assert not set(RX.words) & set(TX.words)
    assert max(a for a in RX.words if a < 0x100) < 0x80
    assert min(a for a in RX.words if a >= 0x100) == TABA and max(RX.words) < 0x180
    assert min(TX.words) == 0x80 and min(a for a in TX.words if a >= 0x100) == CHT
    assert (RX.symbols["GOOD"], RX.symbols["CUR"]) == (GOOD, CUR)
    assert (TX.symbols["CHT"], TX.symbols["PERW"], TX.symbols["LSNW"]) == (CHT, PERW, LSNW)
