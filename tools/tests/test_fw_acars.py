"""L3 for the ACARS programs, on the model and the RTL.

``firmware/acars_tx.loom`` (TX = OUT0, LINE = OUT1, KEY = OUT2) sends a
block from the host's fields as the 2400 bit/s MSK square wave;
``firmware/acars_rx.loom`` (RX = IN0) decodes that wave by edge spacing,
finds the sync, checks every character's parity and the BCS and reports
the block. The reference is ``tools.protomodels.acars``, written from the
public descriptions of ARINC 618 and acarsdec (ARINC 618 itself was not
read): ``frame_bytes`` builds a block, ``msk_halves`` its square wave,
``bits_from_edges`` reads a recorded pin back off the half-bit grid,
``MskSource`` plays a block into the receiver, ``Wire`` joins the two
programs (transmitter thread 0, receiver thread 1).

Expected values come from the specification and SEMANTICS: a staged edge
lands on the exact clock edge of its tick (6.10), so with a whole number
of clocks a half-bit every edge is exactly on ``start + n * half``, a bit
is two half-bits, a 2400 Hz bit has an edge in its middle and a 1200 Hz
bit none.

Scaled time. ACARS at 45.45 MHz is 9468.75 clocks a half-bit; a short block
is about 300 bits, 5.7 million clocks. The RTL scenarios run the same
programs with a half-bit of 256 clocks (the transmitter's schedule is
proved down to 96, the receiver's unit is 8 clocks, 64 a bit): only the
clocks a tick change, every count of half-bits is the real one. One model
scenario runs the real 45.45 MHz rate and checks every edge against the
2400 bit/s grid.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import acars as A
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
IMEM = 512
HALF = 256                                  # clocks a half-bit, scaled (header)
UNIT = 8                                    # the receiver's unit, clocks
CLOCK = 45.45e6
REAL_INT, REAL_FRAC = 9468, 192             # 45.45e6 / 4800 = 9468.75 exactly
HEAD = A.header("2", "N824UA", "H", "10", "D")


def program(name):
    return assemble_file(FIRMWARE / (name + ".loom"), isa=ISA, strict=True)


def acars_bench(backend):
    """The FIFOs, the deadline latch, the bit engine with its CRC, the data
    memory and the 512-word memory; the RTL has them all."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD", "DMEM", "BE"), imem_words=IMEM)
    return backend.bench()


def start(backend, bench, loads):
    """Load ``[(program, thread, host words)]``, run the threads, then push
    each thread its host words."""
    loom = backend.loom(bench, isa=ISA)
    words = {}
    for prog, _, _ in loads:
        words.update(prog.words)
    loom.load(words)
    loom.run([thread for _, thread, _ in loads])
    for _, thread, config in loads:
        loom.push(thread, config)
    return loom


def tx_run(backend, head, text="", etb=False, tick=(HALF, 0), half=HALF):
    """Send one block; returns the recorded TX, LINE and KEY edges, the
    first TX edge's cycle and the bits expected on the wire."""
    bench = acars_bench(backend)
    tx = bench.add(A.EdgeRecorder("OUT0"))
    line = bench.add(A.EdgeRecorder("OUT1"))
    key = bench.add(A.EdgeRecorder("OUT2"))
    loom = start(backend, bench, [(program("acars_tx"), 0,
                                   list(tick) + A.tx_words(head, text, etb))])
    bits = A.frame_bits(head, text, etb)
    assert bench.run_until(lambda: tx.edges, 40 * half + 4000, every=max(1, int(half) // 4)), \
        "no first edge"
    first = tx.edges[0][0]
    bench.run_until(lambda: key.edges and key.edges[-1][1] == 0,
                    int(2 * half * (len(bits) + 4)) + 1000, every=max(1, int(half) // 4))
    assert loom.badop() == 0
    return tx, line, key, first, bits


def check_tx(tx, line, key, first, bits, half=HALF):
    """Every TX edge on the half-bit grid, the bits read back by the NRZI
    rule equal to the model's, the edge that ends the last bit, KEY high
    over the whole block."""
    n = len(bits)
    edges = [e for e in tx.edges]
    got = A.bits_from_edges(edges[:-1], first, half, n)
    assert got == bits
    assert A.bytes_of(got) == A.bytes_of(bits)
    # the closing edge ends the last bit, exactly a bit after its start
    assert edges[-1][0] == first + int(round(2 * n * half))
    # KEY: up before the first edge, down after the closing edge
    assert key.edges[0][1] == 1 and key.edges[0][0] < first
    assert key.edges[-1][1] == 0 and key.edges[-1][0] > edges[-1][0]
    # LINE carries the data bits, one change at most per bit, on the grid
    for c, _ in line.edges[1:]:
        assert (c - first) % int(2 * half) in range(0, 16), c


def test_acars_tx_block(backend):
    """A block with text: the wire bit for bit as the model builds it, the
    BCS good by acarsdec's check, 13 symbols of 1200 Hz after the pre-key;
    measured on the pin, the edge spacings are a half-bit (2400 Hz) or a
    bit (1200 Hz) only and the levels alternate (no phase jump)."""
    tx, line, key, first, bits = tx_run(backend, HEAD, "TEST 123")
    check_tx(tx, line, key, first, bits)
    gaps = {b[0] - a[0] for a, b in zip(tx.edges, tx.edges[1:])}
    assert gaps == {HALF, 2 * HALF}
    assert all(a[1] != b[1] for a, b in zip(tx.edges, tx.edges[1:]))
    blk = A.parse(A.bytes_of(bits))
    assert blk.bcs_ok and blk.parity_errors == 0 and blk.text.startswith(HEAD)
    s = A.symbols(bits)
    assert s[128:130] == [1, 1] and s[130:143] == [0] * 13


@model_only("a second short block; test_acars_tx_block measures the same spacings on the RTL")
def test_acars_tx_tones_and_phase(backend):
    """Measured on the pin: edge spacings are one half-bit or one bit only
    (2400 Hz half-cycles and 1200 Hz half-cycles), every bit boundary has
    an edge (no phase jump at a tone change), and the levels alternate."""
    tx, line, key, first, bits = tx_run(backend, HEAD, "", False)
    gaps = {b[0] - a[0] for a, b in zip(tx.edges, tx.edges[1:])}
    assert gaps == {HALF, 2 * HALF}
    assert all(a[1] != b[1] for a, b in zip(tx.edges, tx.edges[1:]))
    check_tx(tx, line, key, first, bits)
    # no text: ETX in STX's place, right after the block id
    assert A.bytes_of(bits)[16 + 5 + 12] == A.parity(A.ETX)


@model_only("a 41-character block, 560 bits, 290,000 clocks; the framing runs on the RTL")
def test_acars_tx_etb_odd_text(backend):
    """An odd text length (the last word's high byte is padding), ETB as the
    suffix, characters whose parity bit must be set and some that must not,
    bit 7 of the host's characters ignored."""
    text = "#DFB8/S82944,2944,3008/S92944,2944,3EZ7a"   # 40 characters
    text = text + "!"
    tx, line, key, first, bits = tx_run(backend, HEAD, text, etb=True)
    check_tx(tx, line, key, first, bits)
    blk = A.parse(A.bytes_of(bits))
    assert blk.bcs_ok and blk.parity_errors == 0
    assert blk.data[-1] == A.parity(A.ETB) and len(blk.data) == 12 + 1 + 41 + 1


@model_only("the real rate: 9468.75 clocks a half-bit, 3.5 million clocks")
def test_acars_tx_real_rate(backend):
    """45.45 MHz, TICK_INT 9468 and TICK_FRAC 192: every edge within one
    clock of the ideal 2400 bit/s grid (1/4800 s a half-bit), never
    drifting; the spacings are 1/4800 s (2400 Hz) and 1/2400 s (1200 Hz)."""
    half = CLOCK / 4800.0
    assert half == REAL_INT + REAL_FRAC / 256.0
    tx, line, key, first, bits = tx_run(backend, HEAD, "", tick=(REAL_INT, REAL_FRAC),
                                        half=half)
    n = len(bits)
    levels = A.msk_halves(bits)
    # the expected edges: half-bit indices where the level changes
    want = [k for k in range(2 * n) if levels[k] != (levels[k - 1] if k else levels[0] ^ 1)]
    got = [c for c, _ in tx.edges[:-1]]
    assert len(got) == len(want)
    for c, k in zip(got, want):
        assert abs((c - first) - k * half) <= 1.0, (k, c - first, k * half)
    end = tx.edges[-1][0] - first
    assert abs(end - 2 * n * half) <= 1.0
    spacing = {round((b - a) / half) for a, b in zip(got, got[1:])}
    assert spacing == {1, 2}


# --------------------------------------------------------------- receiver
def rx_host(unit=UNIT, frac=0, bit=2 * HALF // UNIT):
    return [unit, frac, bit]


def run_reading(bench, loom, cycles, thread=1, chunk=2 * HALF * 8):
    """Step ``cycles`` clocks, draining OUTQ as a host would."""
    got = []
    end = bench.cycle + cycles
    while bench.cycle < end:
        bench.step(min(chunk, end - bench.cycle))
        got += loom.pop_available(thread)
    return got


def blocks_of(words):
    """Split the reports at each end word."""
    out, cur = [], []
    for w in words:
        cur.append(w)
        if w & 0x8000:
            out.append(cur)
            cur = []
    assert not cur, cur
    return out


def rx_run(backend, streams, half=HALF, speed=1.0, gap=8):
    """Play each byte stream (a whole frame from the model) into the
    receiver, ``gap`` bits of silence between them; returns the reports."""
    bench = acars_bench(backend)
    src = bench.add(A.MskSource("IN0"))
    loom = start(backend, bench, [(program("acars_rx"), 1, rx_host())])
    bench.step(64 * UNIT)
    at = bench.cycle + 4 * half
    for s in streams:
        src.send(A.bits_of(s), half, at=at, speed=speed)
        at = src.free_at + int(2 * half * gap)
    got = run_reading(bench, loom, src.free_at + 8 * half - bench.cycle)
    assert loom.badop() == 0
    return blocks_of(got)


def expect(stream):
    blk = A.parse(stream)
    return A.rx_words(blk.data, blk.bcs)


@model_only("RTL budget: test_acars_rx_parity_and_bcs_errors reads two blocks on the RTL (passed there 2026-12-26, 4,452,365 ns)")
def test_acars_rx_reads_model(backend):
    """A block from the model: every character from mode to ETX reported,
    parity right, the BCS good."""
    fb = A.frame_bytes(HEAD, "TEST 123")
    got = rx_run(backend, [fb])
    assert got == [expect(fb)]
    assert got[0][-1] == 0x8000


def corrupt(fb, index, mask, fix_bcs):
    """``fb`` with byte ``index`` (counted from mode) XORed with ``mask``;
    the BCS recomputed over the bad byte if ``fix_bcs``."""
    fb = list(fb)
    m = 16 + 5 + index
    fb[m] ^= mask
    if fix_bcs:
        n = len(fb) - 3                                 # BCS lo, hi, DEL
        bcs = A.crc_kermit(fb[21:n])
        fb[n], fb[n + 1] = bcs & 0xFF, bcs >> 8
    return fb


def test_acars_rx_parity_and_bcs_errors(backend):
    """Two blocks: one with a character's parity bit flipped (the BCS sent
    over the bad byte, so only parity fails: bit 8 on that character, the
    count 1 in the end word), one with a data bit flipped after the BCS was
    computed (parity and BCS both fail)."""
    good = A.frame_bytes(HEAD, "PAR")
    bad_par = corrupt(good, 14, 0x80, True)             # text "A": parity bit
    bad_bcs = corrupt(good, 3, 0x01, False)             # a data bit, BCS stale
    got = rx_run(backend, [bad_par, bad_bcs])
    assert got == [expect(bad_par), expect(bad_bcs)]
    assert got[0][14] & 0x100 and got[0][-1] == 0x8001
    assert got[1][-1] == 0x8000 | 0x4000 | 1


def loopback(backend, text, half):
    bench = acars_bench(backend)
    bench.add(A.Wire("OUT0", "IN0"))
    key = bench.add(A.EdgeRecorder("OUT2"))
    unit = half // 32                                   # 64 units a bit
    loom = start(backend, bench, [(program("acars_tx"), 0, [half, 0]),
                                  (program("acars_rx"), 1, [unit, 0, 64])])
    loom.push(0, A.tx_words(HEAD, text))
    fb = A.frame_bytes(HEAD, text)
    got = run_reading(bench, loom, 2 * half * (8 * len(fb) + 16), chunk=16 * half)
    assert key.edges and key.edges[-1][1] == 0                  # keyed and done
    assert loom.badop() == 0
    assert blocks_of(got) == [expect(fb)]


@model_only("RTL budget: test_acars_loopback_short runs the loopback on the RTL (this one passed there 2026-12-26, 5,265,805 ns)")
def test_acars_loopback(backend):
    """acars_tx.loom on thread 0 wired to acars_rx.loom on thread 1 on the
    board (OUT0 to IN0): a block with text, sent and received whole."""
    loopback(backend, "LOOM 42", HALF)


def test_acars_loopback_short(backend):
    """The gate-level candidate: the same loopback with no text at a
    half-bit of 128 clocks (the transmitter is proved down to 96, the
    receiver stamps every edge in its own slot down to 128)."""
    loopback(backend, "", 128)


@model_only("a silence test; the RTL runs the full blocks")
def test_acars_rx_signal_lost(backend):
    """The signal stops in the middle of the text: the characters read so
    far, then an end word with bit 13 (stopped) and no BCS verdict."""
    fb = A.frame_bytes(HEAD, "CUT HERE")
    cut = fb[:16 + 5 + 16]                              # mode .. 3 text chars
    got = rx_run(backend, [cut])
    want = [b | (0 if A.parity_ok(b) else 0x100) for b in cut[21:]]
    assert got == [want + [0xA000]]


@model_only("rate tolerance, two blocks of 300 bits each")
@pytest.mark.parametrize("speed", [0.9, 1.1])
def test_acars_rx_rate_offset(backend, speed):
    """A transmitter 10 % slow or fast against the nominal: still read."""
    fb = A.frame_bytes(HEAD, "SPEED")
    assert rx_run(backend, [fb], speed=speed) == [expect(fb)]


@model_only("the real rate: 9468.75 clocks a half-bit, 2.8 million clocks")
def test_acars_rx_real_rate(backend):
    """45.45 MHz, a unit of 1/64 bit (TICK_INT 295, TICK_FRAC 230, T = 64)."""
    bench = acars_bench(backend)
    src = bench.add(A.MskSource("IN0"))
    loom = start(backend, bench, [(program("acars_rx"), 1, [295, 230, 64])])
    bench.step(2000)
    fb = A.frame_bytes(HEAD, "")
    half = CLOCK / 4800.0
    src.send(A.bits_of(fb), half, at=bench.cycle + 1000)
    got = run_reading(bench, loom, src.free_at + 4 * int(half) - bench.cycle, chunk=40000)
    assert blocks_of(got) == [expect(fb)]
