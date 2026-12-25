"""L3 for the DCS (Digital-Coded Squelch) programs, on the model and the RTL.

``firmware/dcs_tx.loom`` (thread 0; NRZ on OUT0, the key on OUT1) sends the
Golay codeword of a code from the host over and over and the turn-off code
on a stop; ``firmware/dcs_rx.loom`` (thread 1, NRZ on IN0) watches for the
code it is given and reports when the squelch opens and closes. The
reference is ``tools.protomodels.dcs``: the codeword (checked against all
83 rows of ETSI TS 103 236 Table 2), the stream at any rotation, and a
reference receiver.

Expected values come from the specification (the model's docstring, ETSI
TS 103 236 V1.1.1) and ``docs/SEMANTICS.md``, never from what the model or
the RTL did: 134,4 bit/s (4.2.1) within +-2 % (6.3.3), bit 1 first, the
turn-off code a 134.4 Hz square (unchecked, see the model), the decoder's
response under 350 ms (6.7.3). The transmitter's tick is an eighth of a
bit and SEMANTICS 6.10 lands every edge on the exact clock of its tick,
so with an integer tick every bit is exactly 8 ticks.

Time. A real bit is 338 169.6 clocks at the signed-off 45.45 MHz (the
transmitter's TICK_INT 42271 + 51/256), so one codeword is 7.8 M clocks:
no simulator here runs many. The scenarios run on scaled time at 45.45
MHz: the transmitter at TICK_INT 32 (its proved floor, a bit in 256
clocks), the receiver at TICK_INT RX_TICK (a sixteenth of a bit). The
same clocks are exactly the real rate on a board clocked at 256 x 134.4
= 34.4064 kHz, which is how the real-rate model scenario reads them
(every bit 7.440 ms). One more model scenario runs the first bits at
45.45 MHz with the real tick.

Every body here is named ``test_dcs_*``: test/test_fw.py collects the
bodies of all modules into one namespace.
"""

import random

import pytest

from tools.loomasm import assemble_file, assemble_text
from tools.loomisa import REPO, load
from tools.protomodels import dcs as D
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
IMEM = 512
TX, RX = 0, 1                        # threads
STOP = 0x8000                        # the transmitter's stop word (its header)
INV = 0x200                          # bit 9: the inverted code (both headers)
CLOCK_HZ = 45_450_000
TX_TICK = 32                         # the transmitter's .tick floor: a bit in 256 clocks
REAL_TICK = (42271, 51)              # an eighth of 1/134.4 s at 45.45 MHz
SLOW_BOARD_HZ = 8 * TX_TICK * D.BIT_RATE   # 34.4064 kHz: TX_TICK is the real rate


def program(name, thread=None):
    """A program from ``firmware/``, moved to ``thread`` if asked."""
    path = FIRMWARE / (name + ".loom")
    if thread is None:
        return assemble_file(path, isa=ISA, strict=True)
    text = path.read_text(encoding="utf-8")
    old = [ln for ln in text.splitlines() if ln.strip().startswith(".thread")]
    assert len(old) == 1
    text = text.replace(old[0], "        .thread %d" % thread)
    return assemble_text(text, name + ".loom", isa=ISA, imem_words=IMEM, strict=True)


def new_bench(backend):
    """FIFOs, the deadline latch, the bit engine (CRC), data memory, the
    512-word memory; the RTL has them all."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD", "BE", "DMEM"),
                             imem_words=IMEM)
    return backend.bench()


def start(backend, bench, loads, ticks, patch=None):
    """Load ``[(program, thread)]`` (with ``patch`` words over them), give
    thread t the tick ``ticks[t]`` = ``(TICK_INT, TICK_FRAC)``, run."""
    loom = backend.loom(bench, isa=ISA)
    words = {}
    for prog, _ in loads:
        words.update(prog.words)
    words.update(patch or {})
    loom.load(words)
    for _, thread in loads:
        ti, tf = ticks[thread]
        loom.write_csr(thread, "TICK_INT", ti)
        loom.write_csr(thread, "TICK_FRAC", tf)
    loom.run([thread for _, thread in loads])
    return loom


def code_word(code, inverted=False):
    """The transmitter's host word for a code (its header)."""
    return code | (INV if inverted else 0)


# ------------------------------------------------------------- transmitter
def tx_run(backend, tick, plan, toc_cycles=24, step_bits=8):
    """The transmitter alone: ``plan`` is ``[(host word, bits to wait)]``
    pushed in turn (a stop last); runs until the key is down. Returns
    ``(txd, key, bench, loom)`` recorders of OUT0 and OUT1."""
    bench = new_bench(backend)
    txd = bench.add(D.EdgeRecorder("OUT0"))
    key = bench.add(D.EdgeRecorder("OUT1"))
    prog = program("dcs_tx")
    loom = start(backend, bench, [(prog, TX)], {TX: tick},
                 patch={prog.symbols["cfg"]: toc_cycles})
    bit = 8 * (tick[0] + tick[1] / 256.0)
    for word, wait_bits in plan:
        loom.push(TX, [word])
        bench.step(int(wait_bits * bit))
    left = int((toc_cycles + 3) * bit)
    while len(key.edges) < 2 and left > 0:
        n = min(left, int(step_bits * bit))
        bench.step(n)
        left -= n
    assert len(key.edges) == 2, "the key never went down"
    return txd, key, bench, loom


def check_tx(txd, key, bit, codes, toc_cycles, tol=0.0):
    """The pins against ETSI 4.2.1: the key up a bit before the first bit,
    every data edge on the bit grid, the bits the stream of ``codes`` (each
    ``(code, inverted)`` from its bit 1, a change at some bit boundary),
    then the turn-off code: ``toc_cycles`` cycles of a square with a level
    every half bit, high first, the key down at the end of its last low
    half, and the line low after. Returns the data bit count of each code."""
    (k_up, v_up), (k_down, v_down) = key.edges
    assert (v_up, v_down) == (1, 0)
    start = k_up + bit
    toc = k_down - toc_cycles * bit
    nbits = (toc - start) / bit
    assert abs(nbits - round(nbits)) * bit <= tol + 1e-6
    nbits = int(round(nbits))
    for t, _ in txd.edges:
        if t < toc - tol - 0.5:
            assert t >= start - tol - 0.5
            off = (t - start) / bit
            assert abs(off - round(off)) * bit <= tol + 1e-6, (t, off)
        else:
            assert t <= k_down + tol + 0.5
            off = (t - toc) / (bit / 2)
            assert abs(off - round(off)) * bit / 2 <= tol + 1e-6, (t, off)
    got = D.sample(txd.edges, int(start), bit, nbits)
    split = []
    for n1 in range(nbits + 1):             # where the code changed
        want = []
        parts = [n1, nbits - n1] if len(codes) == 2 else [nbits]
        for (c, inv), n in zip(codes, parts):
            want += D.stream(c, n, inverted=inv)
        if got == want:
            split = parts
            break
        if len(codes) == 1:
            break
    assert split, "the bits are not the codes' stream"
    halves = D.sample(txd.edges, int(toc), bit / 2, 2 * toc_cycles)
    assert halves == [1, 0] * toc_cycles
    assert D.sample(txd.edges, int(k_down), bit, 4) == [0, 0, 0, 0]
    return split


def test_dcs_tx_codes_and_turn_off(backend):
    """Scaled time (TICK_INT 32, a bit in 256 clocks at 45.45 MHz; exactly
    134.4 bit/s on a 34.4064 kHz board): code 023 for about two codewords,
    then 754 inverted for one, then stop with a 4-cycle turn-off code (the
    real 24 on the model scenarios). Bit-exact against the model's
    codewords (023 is ETSI Table 2's 0x763813), every data edge exactly on
    the 256-clock grid, the turn-off square on the 128-clock grid, the key
    up a bit before the first bit and down at the end of the last half."""
    tick = (TX_TICK, 0)
    txd, key, bench, loom = tx_run(
        backend, tick, [(code_word(0o023), 47), (code_word(0o754, True), 24),
                        (STOP, 0)], toc_cycles=4)
    split = check_tx(txd, key, 8 * TX_TICK, [(0o023, False), (0o754, True)], 4)
    assert split[0] >= 46 and split[1] >= 23      # the waits asked for
    assert loom.badop() == 0


@model_only("three codewords and the full 24-cycle turn-off code, 0.1 M clocks")
def test_dcs_tx_real_rate_full_turn_off(backend):
    """The real rate, read on a 34.4064 kHz board (the clocks of TICK_INT
    32): ETSI test code 172 (5.8) for three codewords, then stop with the
    full turn-off code. Every bit is 7.440 ms to the clock (134.4 bit/s,
    inside 6.3.3's +-2 % and 5.7's +-0.5 bit/s), every bit the codeword's,
    and the turn-off code 24 cycles of 134.4 Hz, 178.6 ms, inside the
    100 to 300 ms a wiki gives (unchecked, see the model)."""
    tick = (TX_TICK, 0)
    txd, key, bench, loom = tx_run(backend, tick, [(code_word(0o172), 70), (STOP, 0)])
    bit = 8 * TX_TICK
    split = check_tx(txd, key, bit, [(0o172, False)], 24)
    assert split[0] >= 69
    bit_s = bit / SLOW_BOARD_HZ
    assert bit_s == pytest.approx(D.BIT_S, rel=1e-12)
    rate = 1 / bit_s
    assert abs(rate - D.BIT_RATE) <= D.GEN_TOL_BPS
    assert abs(rate / D.BIT_RATE - 1) <= D.ENC_TOL
    toc_s = 24 * bit / SLOW_BOARD_HZ
    assert D.TOC_S_RANGE[0] <= toc_s <= D.TOC_S_RANGE[1]
    assert 1 / (bit / SLOW_BOARD_HZ) == pytest.approx(D.TOC_HZ)   # a cycle a bit
    assert loom.badop() == 0


@model_only("1.7 M clocks of the real tick at 45.45 MHz")
def test_dcs_tx_real_tick_45mhz(backend):
    """The real tick at the signed-off 45.45 MHz: TICK_INT 42271 + 51/256,
    an eighth of a bit. Code 023 for three bits, stop, one turn-off cycle.
    A bit is 8 x 42271.199 = 338 169.59 clocks, 7.440000 ms (134.40000
    bit/s, 1.5e-7 fast), and every edge lands within one clock of the
    fractional grid (SEMANTICS 4 and 6.10)."""
    txd, key, bench, loom = tx_run(backend, REAL_TICK,
                                   [(code_word(0o023), 2), (STOP, 0)],
                                   toc_cycles=1, step_bits=1)
    bit = 8 * (REAL_TICK[0] + REAL_TICK[1] / 256.0)
    split = check_tx(txd, key, bit, [(0o023, False)], 1, tol=1.0)
    assert split[0] >= 2
    rate = CLOCK_HZ / bit
    assert abs(rate - D.BIT_RATE) < 1e-4
    assert loom.badop() == 0


# ---------------------------------------------------------------- receiver
RX_TICK = 184                        # the receiver's .tick floor: a bit in 2944 clocks
RX_BIT = 16 * RX_TICK
OPEN, CLOSE = 0x8000, 0x4000         # the receiver's OUTQ words (its header)


def rx_run(backend, code, bits, bit_clocks=RX_BIT, lead_bits=4, tail_bits=2):
    """The receiver alone on thread 1, told ``code``, fed ``bits`` (NRZ at
    ``bit_clocks``) by an EdgeSource on IN0 after ``lead_bits`` of low
    line. Polls OUTQ every half bit; returns ``[(word, bits since the
    first bit began)]`` and the loom."""
    bench = new_bench(backend)
    prog = program("dcs_rx")
    loom = start(backend, bench, [(prog, RX)], {RX: (RX_TICK, 0)},
                 patch={prog.symbols["cfg"]: code})
    t0 = bench.cycle + lead_bits * RX_BIT
    edges, end = D.nrz_edges(bits, bit_clocks, t0=t0)
    src = bench.add(D.EdgeSource("IN0", edges))
    got = []
    while bench.cycle < end + tail_bits * RX_BIT:
        bench.step(RX_BIT // 2)
        for w in loom.pop_available(RX):
            got.append((w, (bench.cycle - t0) / bit_clocks))
    assert src.done
    return got, loom


def check_events(got, code, bits, inverted=False, lead_bits=4):
    """The decoder's words against the reference receiver fed the same
    line (the low lead first: its zeros can complete a window early), each
    word seen in the bit after the sample of the bit the reference decided
    on; the squelch opens under
    ETSI 6.7.3's 350 ms (47.04 bits) from the first bit."""
    ref = D.Receiver(code, 24, 46).feed([0] * lead_bits + bits)
    flag = INV if inverted else 0
    want = [(OPEN if e == "open" else CLOSE) | flag | code for _, e, _ in ref.events]
    assert [w for w, _ in got] == want
    for (i, _, _), (_, at) in zip(ref.events, got):
        mid = i - lead_bits + 0.5               # the sample of the deciding bit
        assert mid <= at < mid + 1, (i, at)     # (the host polls every half bit)
    assert got[0][1] < D.RESPONSE_S / D.BIT_S
    return ref


def test_dcs_rx_rotation_bit_error_and_loss(backend):
    """Scaled time (a bit in 2944 clocks, TICK_INT 184; exactly 134.4 bit/s
    on a 395.67 kHz board): code 023 joined at a rotation drawn with a
    fixed seed, 70 bits with one bit wrong after the squelch opens, then
    the line low. The decoder opens within ETSI 6.7.3's 350 ms (46 bits),
    rejects the bad bit without closing (it spoils 23 windows, fewer than
    the 46 that close), and closes on the 46th failing window in a row.
    The reference receiver gives the same two events."""
    rot = random.Random(35023).randrange(1, D.NBITS)
    bits = D.stream(0o023, 70, start=rot, errors=[55]) + [0] * 50
    ref = D.Receiver(0o023, 24, 46).feed(bits)
    # On the bits alone: open on bit 46 (index 45); the bad bit 56 (index
    # 55) starts the failing windows and the line goes low before they end,
    # so the 46th failing window in a row is index 100.
    assert ref.events == [(45, "open", False), (100, "close", False)]
    got, loom = rx_run(backend, 0o023, bits, tail_bits=4)
    assert [w for w, _ in got] == [OPEN | 0o023, CLOSE | 0o023]
    check_events(got, 0o023, bits)
    assert loom.badop() == 0


def longest_run(bits):
    best = cur = 1
    for x, y in zip(bits, bits[1:]):
        cur = cur + 1 if x == y else 1
        best = max(best, cur)
    return best


@model_only("two codewords and a loss at each of two rates, 0.4 M clocks each")
@pytest.mark.parametrize("code, inverted, scale",
                         [(0o023, False, 0.98), (0o734, True, 1.02)])
def test_dcs_rx_rate_window(backend, code, inverted, scale):
    """ETSI 6.3.3's encoder window, the source 2 % fast (bits 0.98 as long)
    and 2 % slow (1.02), joined at bit 10. 023 has the longest run of any
    Table 2 code (6 equal bits, a group 4 code in 4.2.2): 2 % fast moves
    the edge after it 1.9 ticks early, to 6.1/16 of a bit after the
    sample, just inside the decoder's watch from 6/16. ETSI test code 734
    goes inverted, 2 % slow. Both open and close as at the nominal rate,
    with the inverted flag where sent. (Codes outside Table 2 can have runs
    of 11; the window is not claimed for them.)"""
    assert max(longest_run(D.stream(c, 46)) for c in D.TABLE2) == 6
    bits = D.stream(code, 60, inverted=inverted, start=10) + [0] * 50
    if code == 0o023:
        assert longest_run(D.stream(code, 46)) == 6
    got, loom = rx_run(backend, code, bits, bit_clocks=RX_BIT * scale, tail_bits=4)
    flag = INV if inverted else 0
    assert [w for w, _ in got] == [OPEN | flag | code, CLOSE | flag | code]
    assert got[0][1] < D.RESPONSE_S / D.BIT_S
    assert loom.badop() == 0


@model_only("three streams of 60 bits, 0.6 M clocks")
def test_dcs_rx_inverse_alias_and_other_code(backend):
    """What a decoder told one code sees: 054 inverted is the same stream
    as 413 (a rotation of it; Wikipedia's "413 is equivalent to 054
    inverted"), so a decoder told 413 opens on it as normal 413; ETSI's
    other test code 027 never opens a decoder told 172."""
    bits = D.stream(0o054, 60, inverted=True, start=3)
    got, _ = rx_run(backend, 0o413, bits, tail_bits=1)
    assert [w for w, _ in got] == [OPEN | 0o413]
    got, _ = rx_run(backend, 0o172, D.stream(0o027, 60), tail_bits=1)
    assert got == []
    bits = D.stream(0o172, 60, start=22)
    got, loom = rx_run(backend, 0o172, bits, tail_bits=1)
    assert [w for w, _ in got] == [OPEN | 0o172]
    check_events(got, 0o172, bits)
    assert loom.badop() == 0


# ---------------------------------------------------------------- together
@model_only("a whole transmission through both programs, 0.45 M clocks")
def test_dcs_together(backend):
    """The encoder on thread 0 (TICK_INT 368, a bit in 2944 clocks) and the
    decoder on thread 1 (TICK_INT 184), the bench's wire from OUT0 to IN0:
    ETSI test code 027 for about three codewords, then stop. The decoder
    opens under 350 ms after the first bit, holds through the code, and
    closes once the turn-off code and the quiet line after it have failed
    46 windows in a row; the encoder's pin passes check_tx."""
    bench = new_bench(backend)
    txd = bench.add(D.EdgeRecorder("OUT0"))
    key = bench.add(D.EdgeRecorder("OUT1"))
    bench.add(D.Wire("OUT0", "IN0"))
    tx, rx = program("dcs_tx"), program("dcs_rx")
    assert not set(tx.words) & set(rx.words)
    loom = start(backend, bench, [(tx, TX), (rx, RX)],
                 {TX: (2 * RX_TICK, 0), RX: (RX_TICK, 0)},
                 patch={tx.symbols["cfg"]: 24, rx.symbols["cfg"]: 0o027})
    loom.push(TX, [code_word(0o027)])
    got = []
    for n in range(150):
        if n == 72:
            loom.push(TX, [STOP])
        bench.step(RX_BIT)
        got += [(w, bench.cycle) for w in loom.pop_available(RX)]
    assert [w for w, _ in got] == [OPEN | 0o027, CLOSE | 0o027]
    first_bit = key.edges[0][0] + RX_BIT
    assert (got[0][1] - first_bit) / RX_BIT < D.RESPONSE_S / D.BIT_S + 1  # + the poll
    split = check_tx(txd, key, RX_BIT, [(0o027, False)], 24)
    assert split[0] >= 69
    toc_start = key.edges[1][0] - 24 * RX_BIT
    assert got[1][1] > toc_start + 40 * RX_BIT     # 46 failing windows (the turn-off code)
    assert loom.badop() == 0


# ------------------------------------------------------ the reference itself
def test_dcs_reference_table2_and_generator():
    """Every row of ETSI 4.2.2 Table 2 is the codeword of x^11+x^10+x^6+
    x^5+x^4+x^2+1 with 4.2.1's layout (023 is 0x763813); the reciprocal
    0xAE3 gives other words; rotations and inverses stay in the code."""
    assert len(D.TABLE2) == 83
    for code, word in D.TABLE2.items():
        assert D.codeword(code) == word
        assert D.has_format(word) and (word >> 9) & 7 == 0b100
    assert D.codeword(0o023) == 0x763813
    assert D.polymod((D.data_word(0o023) << 11), 0xAE3) != D.check_bits(D.data_word(0o023))
    for code in D.TEST_CODES + (0o054, 0o413):
        for k in range(D.NBITS):
            for inv in (False, True):
                assert D.is_codeword(D.rotate(D.codeword(code, inv), k))
    assert D.bits_of(0x763813)[:12] == [1, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 1]


def test_dcs_reference_inverse_and_aliases():
    """Wikipedia's 413 = 054 inverted holds as a rotation; 023's normal
    rotations also read as 340 and 766, which is why the decoder is told
    its code; no Table 2 code aliases another Table 2 code in normal
    polarity."""
    assert D.match(D.rotate(D.codeword(0o054, True), 7), 0o413) is False
    assert (0o413, False) in D.aliases(0o054, True)
    normal = [c for c, inv in D.aliases(0o023) if not inv]
    assert normal == [0o023, 0o340, 0o766]
    for code in D.TABLE2:
        others = [c for c, inv in D.aliases(code) if not inv and c != code]
        assert not set(others) & set(D.TABLE2)


def test_dcs_rx_search_shortcut_is_exact():
    """dcs_rx.loom's search: the first rotation whose low 16 bits equal the
    window's (or their inverse) decides, and its high seven bits are the
    low seven of the rotation 16 places on. For all 512 codes, both
    polarities and all 23 rotations, that finds the true polarity, so a
    clean window is never missed."""
    for code in range(512):
        word = D.codeword(code)
        lo = [D.rotate(word, k) & 0xFFFF for k in range(D.NBITS)]
        for k in range(D.NBITS):
            assert D.rotate(word, k) >> 16 == lo[(k + 16) % D.NBITS] & 0x7F
        for inv in (False, True):
            for k in range(D.NBITS):
                win = D.rotate(word, k) ^ (D.MASK if inv else 0)
                wl, wh = win & 0xFFFF, win >> 16
                j, pol = next((j, p) for j in range(D.NBITS)
                              for p in (False, True)
                              if lo[j] == (wl ^ (0xFFFF if p else 0)))
                assert pol == inv
                assert lo[(j + 16) % D.NBITS] & 0x7F ^ (0x7F if pol else 0) == wh
