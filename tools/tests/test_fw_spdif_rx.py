"""L3 for the S/PDIF receiver, on the model and the RTL.

``firmware/spdif_rx.loom`` reads IEC 60958 consumer frames on IN0: thread 2
samples every half-cell (UI) with the bit engine's NRZI decoder on a fixed
slot schedule re-anchored on a cell-boundary edge every 16 UI, thread 3
locks onto the preambles, checks the biphase mark code and the parity and
pushes three words a frame to OUTQ[3]: the left sample, the right sample,
the status word (header of the program).

The source and the reference decoder are ``tools.protomodels.spdif_rx``,
written from the public descriptions of IEC 60958 / AES3 (EBU Tech 3250-E):
the expected words are the reference decoder's fields, packed in the
status layout the program documents.

Clock. Every scenario runs the chip at 45.45 MHz, the signed-off clock
(22 ns), and the line at 32 kHz: a UI is 45.45e6 / (32000 * 128) = 11.096
clocks. The source's edges land on whole clocks, so even a clean source
has up to one clock of edge quantisation, which the receiver must absorb.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import spdif as S
from tools.protomodels import spdif_rx as R
from tools.protomodels.bench import Model
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
IMEM = 512
UI = R.ui_clocks(32000)                     # 11.096 clocks at 45.45 MHz
FRAME = S.UI_FRAME * UI                     # 1420.3 clocks
THREADS = [2, 3]
OUTQ = 3
#: The sampler's slots for half-cells 0..15, from the WAITE that saw the
#: anchoring edge (header of firmware/spdif_rx.loom).
J = [1, 4, 7, 9, 12, 15, 18, 20, 23, 26, 29, 32, 34, 37, 40, 43]
STATUS = [0x04, 0x00, 0x00, 0x03, 0x02]     # consumer, copy permitted, 32 kHz
LOCK_FRAMES = 14                            # the hunt: at most 16 slips of 6 words


def rx_bench(backend):
    """FIFOs, the bit engine with its encoders, the data memory, 512 words."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "BE", "BEENC", "DMEM"),
                             imem_words=IMEM)
    return backend.bench()


def nibble(d):
    """V, U, C, parity ok: the status word's 4 bits for one subframe."""
    return d.v | d.u << 1 | d.c << 2 | int(d.parity_ok) << 3


def expected_frames(levels):
    """The reference decoder's frames, each as the program's three words,
    with the sticky BMC bit (status bit 0) set from the first violation on."""
    subs = R.decode(levels)
    out, bmc = [], 0
    i = next(k for k, d in enumerate(subs) if d.pre in "BM")
    while i + 1 < len(subs):
        left, right = subs[i], subs[i + 1]
        assert left.pre in "BM" and right.pre == "W"
        if not (left.bmc_ok and right.bmc_ok):
            bmc = 1
        status = (bmc | int(left.pre == "B") << 3 | nibble(left) << 4
                  | nibble(right) << 8)
        out.append([left.sample, right.sample, status])
        i += 2
    return out


def run_rx(backend, frames, first_frame=0, ppm=0.0, jitter=0.0, seed=1,
           ui=UI, lead=300):
    """Load the receiver, run it, play ``frames`` (plus two trailing frames
    so the last real one is flushed) into IN0 and drain OUTQ[3] as fast as
    the host link allows (a status read and a FIFO read take about 900
    clocks; the program pushes three words every 1420). Returns (received words, the levels played)."""
    bench = rx_bench(backend)
    loom = backend.loom(bench, isa=ISA)
    prog = assemble_file(FIRMWARE / "spdif_rx.loom", isa=ISA, strict=True)
    loom.load(prog.words)
    loom.run(THREADS)
    pad = [(R.Sub(), R.Sub())] * 2
    levels = R.stream_levels(list(frames) + pad, first_frame)
    src = bench.add(R.Source("IN0", levels, ui, start=bench.cycle + lead,
                             ppm=ppm, jitter=jitter, seed=seed))
    words = []
    while bench.cycle < src.end:
        bench.step(32)
        words += loom.pop_available(OUTQ)
    words += loom.pop_available(OUTQ)
    assert loom.badop() == 0
    return words, levels


def check(words, levels, nframes, sticky=0):
    """The received words are whole frames of the reference, in order and
    contiguous, starting within LOCK_FRAMES of the start and running to the
    last frame played (the trailing pad frames may or may not appear).
    ``sticky`` is ORed into the status of every expected frame. Returns
    the index of the first frame received."""
    want = expected_frames(levels)
    assert len(words) % 3 == 0, words
    got = [words[k:k + 3] for k in range(0, len(words), 3)]
    assert got, "no frame received"
    first = next((k for k in range(LOCK_FRAMES + 1)
                  if [w[:2] for w in want[k:k + 3]] == [g[:2] for g in got[:3]]),
                 None)
    assert first is not None, "first frames %r match none of %r" % (got[:3], want[:LOCK_FRAMES + 3])
    for k, g in enumerate(got):
        w = list(want[first + k])
        w[2] |= sticky
        assert g == w, "frame %d: got %s, want %s" % (
            first + k, [hex(x) for x in g], [hex(x) for x in w])
    assert first + len(got) >= nframes, "%d frames from %d of %d" % (len(got), first, nframes)
    return first


#: 16-bit samples across the range: both extremes, mid-scale, alternating
#: bits (every symbol pattern of a word), single bits at each end.
SAMPLES = [0x0000, 0xFFFF, 0x8000, 0x7FFF, 0x5555, 0xAAAA, 0x0001, 0x8001,
           0x00FF, 0xFF00, 0x1234, 0xEDCB, 0x0F0F, 0xF0F0, 0x4000, 0xC000]


def make_frames(n, first_frame=0):
    """``n`` frames: samples from SAMPLES with nonzero slots 4..11 (the
    receiver must read, check and drop them), V and U varied per channel,
    C from STATUS (the same C bit on both channels, consumer)."""
    cbits = S.status_bits(STATUS)
    out = []
    for k in range(n):
        c = cbits[(first_frame + k) % S.FRAMES]
        left = R.Sub(audio=SAMPLES[k % 16] << 8 | (k * 0x37) & 0xFF,
                     v=int(k % 3 == 0), u=int(k % 5 == 0), c=c)
        right = R.Sub(audio=SAMPLES[(k + 5) % 16] << 8 | 0xA5,
                      v=int(k % 4 == 1), u=k & 1, c=c)
        out.append((left, right))
    return out


def test_spdif_rx_audio(backend):
    """45.45 MHz, 32 kHz, nominal rate: lock within a few frames, then
    every frame: both samples across the range, V, U, C, parity ok, and
    the B preamble of frame 192 flagged in status bit 3."""
    frames = make_frames(14, first_frame=186)
    words, levels = run_rx(backend, frames, first_frame=186)
    first = check(words, levels, len(frames))
    assert first <= 5                       # B (frame 6 here) is received
    statuses = [words[k + 2] for k in range(0, len(words), 3)]
    assert [s >> 3 & 1 for s in statuses].count(1) == 1
    assert statuses[6 - first] >> 3 & 1


def test_spdif_rx_parity_and_bmc(backend):
    """Faults after lock: P inverted in frame 7's left and frame 8's right
    subframe (parity ok bit 7, resp. 11, clear there only); in frame 10's
    left subframe slot 17 sent with no bit-boundary transition, a BMC
    violation outside a preamble: status bit 0 from that frame on, sticky."""
    frames = make_frames(13)
    frames[7] = (R.Sub(**{**vars(frames[7][0]), "bad_parity": True}), frames[7][1])
    frames[8] = (frames[8][0], R.Sub(**{**vars(frames[8][1]), "bad_parity": True}))
    frames[10] = (R.Sub(**{**vars(frames[10][0]), "violate": 17}), frames[10][1])
    words, levels = run_rx(backend, frames)
    first = check(words, levels, len(frames))
    assert first <= 6
    st = {first + k // 3: words[k + 2] for k in range(0, len(words), 3)}
    assert not st[7] & 0x80 and st[7] & 0x800
    assert st[8] & 0x80 and not st[8] & 0x800
    assert st[9] & 0x880 == 0x880 and not st[9] & 1
    assert all(st[f] & 1 for f in st if f >= 10)
    assert all(not st[f] & 6 for f in st)


@pytest.mark.parametrize("ppm", [-1000, 1000])
def test_spdif_rx_rate(backend, ppm):
    """The consumer rate tolerance, level II (+-1000 ppm, unchecked), at
    both ends (``ppm`` is the UI's length error), with +-0.25 clock of random edge jitter on top of the
    clock quantisation: every frame after lock, no error bit."""
    frames = make_frames(9)
    words, levels = run_rx(backend, frames, ppm=ppm, jitter=0.25, seed=ppm & 0xFF)
    check(words, levels, len(frames))


@model_only("two B preambles: 216 frames, 307,000 clocks; the RTL sees one B in test_spdif_rx_audio")
def test_spdif_rx_block(backend):
    """A whole channel status block: B flagged every 192 frames and nowhere
    else, and the 24 status bytes assembled from the left C bits (status
    bit 6) from one B to the next equal the block sent, the right C bits
    (bit 10) being the same (consumer)."""
    frames = make_frames(216, first_frame=176)
    words, levels = run_rx(backend, frames, first_frame=176)
    first = check(words, levels, len(frames))
    st = [words[k + 2] for k in range(0, len(words), 3)]
    starts = [first + k for k, s in enumerate(st) if s & 8]
    assert starts == [16, 208]
    block = st[16 - first:208 - first]
    assert all((s >> 6 & 1) == (s >> 10 & 1) for s in block)
    cs = [0] * 24
    for k, s in enumerate(block):
        cs[k // 8] |= (s >> 6 & 1) << (k % 8)
    assert cs == STATUS + [0] * 19
    assert S.consumer_status(cs)["fs"] == 32000


@model_only("a jitter sweep, 4 x 30 frames; the RTL runs 0.25 clock in test_spdif_rx_rate")
@pytest.mark.parametrize("ppm", [-1000, 1000])
def test_spdif_rx_jitter(backend, ppm):
    """The measured jitter tolerance: +-0.5 clock (0.045 UI) of uniform
    random edge jitter on top of the clock quantisation decodes every frame
    at both rate ends. At +-0.75 clock some frames go wrong, but the BMC
    check sees it (status bit 0): the receiver does not pass bad samples
    silently. Both well under the 0.25 UI p-p (2.8 clocks) the standard's
    receivers tolerate (EBU 6.3.6, unchecked): the program's weak spot."""
    frames = make_frames(30)
    words, levels = run_rx(backend, frames, ppm=ppm, jitter=0.5, seed=7)
    check(words, levels, len(frames))
    if ppm > 0:
        return
    words, levels = run_rx(backend, frames, ppm=ppm, jitter=0.75, seed=7)
    want = expected_frames(levels)
    got = [words[k:k + 3] for k in range(0, len(words), 3)]
    bad = [g for g in got if g not in want]
    assert bad and all(g[2] & 1 for g in got[got.index(bad[0]):])


@model_only("a lock loss and relock, 24 frames; the RTL runs the lock at start in every scenario")
def test_spdif_rx_lock_loss(backend):
    """A BMC violation at a window boundary (slot 15 of frame 10's left
    subframe, the edge the sampler re-anchors on): WAITE takes the next
    edge, the window slips by two half-cells and the two symbols of the
    violation are never sampled into a word, so status bit 0 stays clear;
    the next preamble is not where it should be, status bit 1 (lock lost)
    rises, the decoder hunts and locks again, and every frame after that
    is right, with bit 1 sticky. A violation the sampler does see sets
    bit 0 (test_spdif_rx_parity_and_bmc)."""
    frames = make_frames(24)
    frames[10] = (R.Sub(**{**vars(frames[10][0]), "violate": 15}), frames[10][1])
    words, levels = run_rx(backend, frames)
    want = expected_frames(levels)
    got = [words[k:k + 3] for k in range(0, len(words), 3)]
    first = next(k for k in range(LOCK_FRAMES) if want[k][:2] == got[0][:2])
    k = 0
    while k < len(got) and first + k < 10:
        assert got[k] == want[first + k]
        k += 1
    rest = got[k:]
    again = next(f for f in range(11, 11 + LOCK_FRAMES) if want[f][:2] == rest[0][:2])
    for n, g in enumerate(rest):
        w = list(want[again + n])
        w[2] = w[2] & ~1 | 2
        assert g == w, (again + n, [hex(x) for x in g], [hex(x) for x in w])
    assert again + len(rest) >= len(frames)


@model_only("shows rates the program refuses; nothing to prove on the RTL")
@pytest.mark.parametrize("fs", [44100, 48000])
def test_spdif_rx_faster_rates_refused(backend, fs):
    """44.1 and 48 kHz at 45.45 MHz (a UI of 8.05 and 7.40 clocks, under
    the 8-clock capture window): the receiver never locks and pushes
    nothing, rather than wrong samples."""
    words, _ = run_rx(backend, make_frames(16), ui=R.ui_clocks(fs))
    assert words == []


def test_spdif_rx_schedule_margins():
    """The model alone: the sampler's slots J keep every half-cell's
    4-cycle capture span at least one clock inside its half-cell, over all
    phases of the anchoring edge, for a UI from 1000 ppm short to 1.3 %
    long at 45.45 MHz (``ppm`` is the UI's length error: negative is a fast
    line); a span may touch a half-cell's edge from 0.8 % short to 1.4 %
    long, and leaves it beyond (-0.9 %, +2.2 %). A 45.1584 MHz board clock
    (-0.64 %) is inside, with no clock of margin. And no schedule can do
    it at 44.1 kHz: a capture span of 4 cycles, wherever the anchoring edge
    falls, leaves no clock of margin anywhere in its 8.05-clock UI
    (and at 48 kHz, 7.40 clocks, some half-cell cannot be caught at all),
    and the best schedule has SHIs two slots apart throughout, so the
    two-slot ST that hands the symbols on has nowhere to go."""
    for ppm in (-1000, 0, 1000, 13000):
        assert min(R.capture_window(UI, J, ppm)) >= 1
    for ppm in (-8000, -6400, 13500):
        assert min(R.capture_window(UI, J, ppm)) >= 0
    for ppm in (-9000, 22000):
        assert min(R.capture_window(UI, J, ppm)) < 0
    for fs, want in ((44100, 0), (48000, -1)):
        ui = R.ui_clocks(fs)
        js, margins = [], []
        for n in range(16):
            m, j = max((min(min(R.capture_window(ui, [0] * n + [j], p)[n:])
                            for p in (-1000, 1000)), j) for j in range(1, 60))
            js.append(j)
            margins.append(m)
        assert min(margins) == want
        assert max(b - a for a, b in zip(js, js[1:])) == 2  # one spare slot at most


class Wire(Model):
    """A board wire from OUT0 to IN0, one clock of delay."""

    def __init__(self):
        self.level = 0

    def drive(self, drive, cycle):
        drive.set(("ui", 0), self.level)

    def observe(self, lines):
        self.level = lines.get(("uo", 0))


@model_only("records a finding: the loopback does not work; 25 frames")
def test_spdif_rx_tx_loopback_out_of_range(backend):
    """spdif_tx (threads 0 and 1) and spdif_rx (threads 2 and 3) load
    together in 512 words (TX 0x000..0x0D6, RX 0x100..0x1EE), with OUT0
    wired to IN0. The transmitter's half-cell is 3 slots, so its UI is at
    least 12 clocks (TICK 12); the receiver's schedule takes 11.0 to 11.25
    clocks. At TICK 12 the line is 8 % slow for it (a 32 kHz line at 45.45 MHz is
    11.096): the receiver never locks and pushes nothing. A loopback needs
    either side on the other's clock, which the slot grid forbids."""
    bench = rx_bench(backend)
    bench.add(Wire())
    rec = bench.add(S.EdgeRecorder("OUT0"))
    loom = backend.loom(bench, isa=ISA)
    tx = assemble_file(FIRMWARE / "spdif_tx.loom", isa=ISA, strict=True)
    rx = assemble_file(FIRMWARE / "spdif_rx.loom", isa=ISA, strict=True)
    assert not set(tx.words) & set(rx.words)
    loom.load({**tx.words, **rx.words})
    loom.run([0, 1, 2, 3])
    loom.push(0, [12, 0])
    words = []
    end = bench.cycle + 25 * S.UI_FRAME * 12
    while bench.cycle < end:
        bench.step(64)
        words += loom.pop_available(OUTQ)
    assert loom.badop() == 0
    assert len(S.receive(rec.edges, 12).frames) >= 20   # the line is good
    assert words == []
