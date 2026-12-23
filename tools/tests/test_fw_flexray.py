"""L3 for the FlexRay programs, on the model and the RTL.

``firmware/flexray_tx.loom`` (TxD = OUT0, TxEN = OUT1) codes the frames the
host pushes at 2.5 Mbit/s and appends the frame CRC;
``firmware/flexray_rx.loom`` (RxD = IN0) decodes frames and checks both
CRCs. The reference is ``tools.protomodels.flexray``, written from the
FlexRay Protocol Specification 2.1 Rev. A (its docstring cites the
sections) and checked against the RevEng catalogue's check values and its
five conformance-test codewords.

Expected values come from the specification: the coded bit stream of
3.2.1.1.6, the specification's own decoder (3.2.2, 3.2.3: 8 samples a
bit, majority of 5, strobe at sample 5) run on the transmitter's recorded
TxD, both CRCs of 4.5, and SEMANTICS for the slot grid (every TxD edge
lies 6 to 9 clocks after its tick, sections 2 and 6.4; the latched TxEN
edges lie on their ticks, 6.10). Every scenario runs at the real rate,
2.5 Mbit/s at the signed-off 45.45 MHz: 18.18 clocks a bit (TICK_INT 18,
TICK_FRAC 46, 18.1797 clocks).
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import flexray as F
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
IMEM = 512
CLOCK = 45.45e6
TICK = 18 + 46 / 256.0                          # clocks a bit, programmed
CW1 = list(bytes.fromhex(F.CODEWORDS_A[0]))     # header CRC right too
CW3 = list(bytes.fromhex(F.CODEWORDS_A[2]))     # length 3, a wrong header CRC


def program(name):
    return assemble_file(FIRMWARE / (name + ".loom"), isa=ISA, strict=True)


def fr_bench(backend):
    """The FIFOs, the bit engine, the deadline latch, the data memory and
    the 512-word memory; the RTL has them all."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "BE", "SETPD", "DMEM"), imem_words=IMEM)
    return backend.bench()


def feed(bench, loom, data, cycles, step, thread=0, rx=None):
    """Step ``cycles`` clocks, keeping ``data`` (consumed) flowing into INQ
    only as room allows; with ``rx`` drain that thread's OUTQ."""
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
def tx_run(backend, frames, tss=3, channel="A"):
    """Send ``frames`` (header and payload bytes); returns the TxD and TxEN
    recorders."""
    bench = fr_bench(backend)
    txd = bench.add(F.EdgeRecorder("OUT0"))
    txen = bench.add(F.EdgeRecorder("OUT1"))
    loom = backend.loom(bench, isa=ISA)
    loom.load(program("flexray_tx").words)
    loom.run([0])
    data = [tss | (0x8000 if channel == "B" else 0)]
    for fr in frames:
        data += F.tx_words(fr)
    need = sum(int(len(F.coded_bits(fr + [0, 0, 0], tss)) * TICK) + 160 * len(fr) + 600
               for fr in frames)
    while len(txen.edges) < 1 + 2 * len(frames) and need > 0:
        feed(bench, loom, data, 400, 200)       # the host's words, then the frames
        need -= 400 if not data else 0
    assert not data and loom.badop() == 0
    return txd, txen


def check_frame(txd, txen, k, data, tss, channel="A"):
    """Frame ``k`` on the pins: TxEN LOW for exactly the coded bits (on
    ticks), every TxD edge 6 to 9 clocks after a tick (one more for the
    fractional tick's rounding), the levels the coded bit stream, and the
    specification's decoder gets the frame back. Returns the TxD edge
    offsets from their ticks."""
    want = F.frame_crc(data, channel)
    full = data + [want >> 16, want >> 8 & 0xFF, want & 0xFF]
    bits = F.coded_bits(full, tss)
    fall, rise = txen.edges[2 * k + 1][0], txen.edges[2 * k + 2][0]
    assert txen.edges[2 * k + 1][1] == 0 and txen.edges[2 * k + 2][1] == 1
    assert abs(rise - fall - len(bits) * TICK) <= 1, "TxEN LOW for %d clocks" % (rise - fall)
    offs = []
    edges = [(c, lv) for c, lv in txd.edges if fall <= c <= rise + 8]
    for c, lv in edges:
        n = int((c - fall - 2) // TICK)
        off = c - fall - n * TICK
        assert 5 <= off <= 10, "TxD edge at %d is %.2f clocks after its tick" % (c, off)
        assert bits[n] == lv and (n == 0 or bits[n - 1] != lv)
        offs.append(off)
    got = [lv for lv in F.sample(txd.edges, fall + 6 + TICK / 2, TICK, len(bits))]
    assert got == bits
    for phase in range(8):                      # the receiver's sample clock
        start = fall - 20 * TICK + phase * TICK / 8
        samples = F.sample(txd.edges, start, TICK / 8, 8 * (len(bits) + 40))
        assert F.decode([1] * 8 * 12 + samples) == (full, "ok")
    return offs


def test_flexray_tx_codeword(backend):
    """The conformance codeword 18 02 02 09 88 00 00 (frame ID 2, sync and
    startup frame, length 1, cycle 8): the frame CRC the transmitter
    appends is the codeword's F3 39 C1, a TSS of 3 bits."""
    txd, txen = tx_run(backend, [CW1[:-3]])
    check_frame(txd, txen, 0, CW1[:-3], 3)
    assert len(txen.edges) == 3                 # the rise at start-up, the frame


@model_only("two frames and channel B, 6,000 clocks; the codeword frame runs on the RTL")
def test_flexray_tx_two_frames_channel_b(backend):
    """Channel B's CRC (0xABCDEF), a 15-bit TSS, then a second frame with
    an empty payload."""
    a = F.frame(0x7FF, [0xA5, 0x5A, 0xFF, 0x00], cycle=63, channel="B")[:-3]
    b = F.frame(1, [], cycle=0, channel="B")[:-3]
    txd, txen = tx_run(backend, [a, b], tss=15, channel="B")
    check_frame(txd, txen, 0, a, 15, "B")
    check_frame(txd, txen, 1, b, 15, "B")


# --------------------------------------------------------------- receiver
LINE_BIT = CLOCK / F.BIT_RATE                   # 18.1818 clocks: the line's exact bit


def rx_run(backend, lines, bit=LINE_BIT, channel="A", gap=None, words=0):
    """Play each coded bit stream of ``lines`` into RxD at ``bit`` clocks a
    bit, ``gap`` idle bits apart (by default twice the frame: the checks
    after a frame, the host popping the report over SPI while the PUSHes
    wait, and 11 idle bits); returns the words the receiver pushed, waiting
    for ``words``."""
    bench = fr_bench(backend)
    src = bench.add(F.LineSource("IN0"))
    loom = backend.loom(bench, isa=ISA)
    loom.load(program("flexray_rx").words)
    loom.run([0])
    loom.push(0, [0x8000 if channel == "B" else 0])
    at = bench.cycle + int(20 * bit)
    for bits in lines:
        pause = gap if gap is not None else 2 * len(bits)
        at = src.send(bits, bit, at) + int((len(bits) + pause) * bit)
    got = []
    while bench.cycle < at or (len(got) < words and bench.cycle < at + 20000):
        bench.step(100)
        got += loom.pop_available(0)
    assert loom.badop() == 0
    return got


def expect(bits_list, channel="A"):
    """The reports the specification's decoder gives for the same lines,
    sampled 8 times a bit."""
    out = []
    for bits in bits_list:
        samples = [b for b in [1] * 12 + bits + [1] * 12 for _ in range(8)]
        line, result = F.decode(samples)
        out += F.report(line, result, channel)
    return out


def test_flexray_rx_codeword(backend):
    """The conformance codeword 18 02 02 09 88 00 00 F3 39 C1 at 2.5
    Mbit/s: both CRCs right, the ten bytes reported."""
    bits = F.coded_bits(CW1, 3)
    got = rx_run(backend, [bits], words=6)
    assert got == [5 << 8] + F.pack(CW1) == expect([bits])


def test_flexray_rx_crc_error_and_broken_bss(backend):
    """Two frames: the first with one payload bit flipped after its CRC was
    computed (frame CRC error only), the second with the BSS before its
    seventh byte broken (its LOW bit sent HIGH): a coding error with the
    six bytes before it, and the receiver back for the next frame."""
    good = F.frame(0x123, [0x11, 0x22, 0x33, 0x44], cycle=5)
    bad = list(good)
    bad[6] ^= 0x10
    one = F.coded_bits(bad, 5)
    two = F.coded_bits(good, 5)
    k = 5 + 1 + 6 * 10 + 1                      # the 7th BSS's LOW bit
    assert two[k - 1:k + 1] == [1, 0]
    two[k] = 1
    want = expect([one, two])
    got = rx_run(backend, [one, two], words=len(want))
    assert want[0] == 6 << 8 | F.FCRC_ERR and want[7] == 3 << 8 | F.CODE_ERR
    assert got == want


@model_only("the codeword whose header CRC is wrong, 3,500 clocks; the CRC checks run on the RTL")
def test_flexray_rx_header_crc_error(backend):
    """The catalogue's third codeword (frame ID 86, length 3): its frame CRC
    is right, its header CRC (801) is not the one 4.5.2 gives (0x%03X), so
    only the header CRC error is flagged."""
    f = F.fields(CW3)
    assert F.header_crc(f["sync"], f["startup"], f["frame_id"], f["length"]) != f["hcrc"]
    bits = F.coded_bits(CW3, 3)
    got = rx_run(backend, [bits], words=8)
    assert got == [7 << 8 | F.HCRC_ERR] + F.pack(CW3) == expect([bits])


@model_only("eight phases and two clock offsets of a 40-byte frame, 120,000 clocks")
@pytest.mark.parametrize("ppm", [-1500, 1500])
def test_flexray_rx_clock_offset(backend, ppm):
    """The line's bit 1500 ppm (cClockDeviationMax) long or short, its
    start at eight phases of the clock: every frame decoded, both CRCs
    right (32 payload bytes, so 40 bytes and 4 BSS resynchronisations a
    word pair)."""
    fr = F.frame(1000, list(range(0x80, 0xA0)), cycle=33, sync=1)
    bits = F.coded_bits(fr, 9)
    bit = LINE_BIT * (1 + ppm * 1e-6)
    lines = [bits] * 8
    got = rx_run(backend, lines, bit=bit, words=8 * 21)
    assert got == ([20 << 8] + F.pack(fr)) * 8


@model_only("protocol errors, 20,000 clocks; a broken BSS runs on the RTL")
def test_flexray_rx_coding_and_length_errors(backend):
    """A frame two bytes short of its length (FES early): length error with
    the bytes; the FES's HIGH bit missing: coding error; a TSS of 17 bits (16 at most, 3.2.5):
    coding error with nothing; then a good frame."""
    fr = F.frame(7, [1, 2, 3, 4], cycle=1)
    short = F.coded_bits(fr[:-2], 3)
    nofes = F.coded_bits(fr, 3)[:-1] + [0, 0, 1]
    longtss = [0] * 17 + F.coded_bits(fr, 3)[3:]
    good = F.coded_bits(fr, 3)
    want = expect([short, nofes, longtss, good])
    assert want[0] == 5 << 8 | F.LEN_ERR and want[6] == 6 << 8 | F.CODE_ERR
    assert want[13] == F.CODE_ERR
    got = rx_run(backend, [short, nofes, longtss, good], words=len(want))
    assert got == want
    assert want[-7:] == [6 << 8] + F.pack(fr)


@model_only("the transmitter's recorded TxD replayed into the receiver, 30,000 clocks")
def test_flexray_tx_into_rx(backend):
    """flexray_tx's TxD, as recorded on the pin (with its 0 to 3 clocks of
    slot jitter), replayed into flexray_rx: the frame comes back with both
    CRCs right. The two programs do not fit the memory together."""
    data = F.frame(0x2A, [0xDE, 0xAD, 0xBE, 0xEF, 0, 0xFF], cycle=12, sync=1, startup=1)[:-3]
    txd, txen = tx_run(backend, [data], tss=7)
    fall = txen.edges[1][0]
    full = data + [0, 0, 0]
    c = F.frame_crc(data)
    full[-3:] = [c >> 16, c >> 8 & 0xFF, c & 0xFF]
    bench = fr_bench(backend)
    src = bench.add(F.LineSource("IN0"))
    loom = backend.loom(bench, isa=ISA)
    loom.load(program("flexray_rx").words)
    loom.run([0])
    loom.push(0, [0])
    shift = bench.cycle + 400 - fall
    src.changes = [(c0 + shift, lv) for c0, lv in txd.edges if c0 >= fall]
    end = txen.edges[2][0] + shift
    got = []
    while bench.cycle < end + 6000 and len(got) < 8:
        bench.step(100)
        got += loom.pop_available(0)
    assert got == [7 << 8] + F.pack(full)


# ------------------------------------------------- assembly and the model
def test_flexray_programs_assemble_strict_with_no_diagnostic():
    """Both programs, --strict, no diagnostic. The transmitter's 26 deadline
    pairs are proved at its .tick of 18 clocks; the receiver has none (its
    byte blocks are timed in slots, its waits re-anchored). Each is a
    whole-chip program whose code ends below its frame buffer."""
    tx, rx = program("flexray_tx"), program("flexray_rx")
    for prog in (tx, rx):
        assert prog.diagnostics == []
    assert len(tx.words) == 212 and max(tx.words) < 255
    assert len(rx.words) == 276 and max(rx.words) < 279
    rep = tx.deadlines[0]
    assert rep.period == 18 and len(rep.pairs) == 26
    assert not rep.infeasible and not rep.unbounded and rep.worst_slack >= 0
    assert not rx.deadlines[0].pairs


def test_flexray_model_crcs_and_codewords():
    """RevEng's check values over "123456789" (CRC-11/FLEXRAY 0x5A3,
    CRC-24/FLEXRAY-A 0x7979BD, -B 0x1F23B8); every catalogue codeword's
    last three bytes are the frame CRC of the rest; the first codeword's
    header CRC is right, the other four's are not; the coded stream and the
    specification's decoder agree at every sample phase."""
    msg = F.byte_bits(b"123456789")
    assert F.crc(msg, 11, F.HCRC_POLY, F.HCRC_INIT) == 0x5A3
    assert F.crc(msg, 24, F.FCRC_POLY, F.FCRC_INIT["A"]) == 0x7979BD
    assert F.crc(msg, 24, F.FCRC_POLY, F.FCRC_INIT["B"]) == 0x1F23B8
    ok = []
    for cw in F.CODEWORDS_A:
        b = list(bytes.fromhex(cw))
        f = F.fields(b)
        assert F.frame_crc(b[:-3]) == b[-3] << 16 | b[-2] << 8 | b[-1]
        assert len(b) == 8 + 2 * f["length"]
        ok.append(F.header_crc(f["sync"], f["startup"], f["frame_id"], f["length"]) == f["hcrc"])
    assert ok == [True, False, False, False, False]
    assert F.frame(2, [0, 0], cycle=8, sync=1, startup=1, nfi=0) == CW1
    bits = [1] * 12 + F.coded_bits(CW1, 3) + [1] * 12
    for phase in range(8):
        assert F.decode([b for b in bits for _ in range(8)][phase:]) == (CW1, "ok")
