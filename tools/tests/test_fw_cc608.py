"""L3 for firmware/cc608_enc.loom: closed captions (the line 21 data signal
of 47 CFR 73.699 Figure 17) on composite_ntsc's NTSC raster.

Two models watch the pins. ``tools.protomodels.composite.CompositeMonitor``
(SMPTE 170M) checks the raster as for composite_ntsc: every sync pulse, the
fields, the interlace, no white in the blanking. ``tools.protomodels.cc608.
Cc608Decoder`` (Figure 17, 79.101, the V4L2 bit order; its docstring cites
each) reads line 21 of every field 1: seven run-in cycles, two 0 start bits
and a 1, 16 data cells sampled at their centres, every edge within 0.10 us
of Figure 17's grid (a tolerance that is the model's choice: the figure
prints none), and checks odd parity.

The program runs at composite_ntsc's 50 MHz board clock (its tick and
counts are for 50 MHz), not at the signed-off 45.45 MHz: the whole raster
is counted in its ticks.

On the RTL three scenarios run, each from the program's start to the H
reference of line 22 (or 23) of the first field 1 (31 or 32 sync pulses,
about 2.2 ms simulated with the host load): a host pair, no word (the null
pair), and the pair read back by ``firmware/cc608_dec.loom`` on thread 2
through board wires OUT0 -> IN0 and OUT1 -> IN1. Line 21 is the 21st line
of the field, so no scaling or shortcut is needed to reach it. The model
also runs two frames and the start of a third (about 3.4 M clocks, model
only), for the encoder and for the encoder with the decoder: a pair, the
null pair, a second pair pushed late, and field 2 untouched.

Expected values come from Figure 17 (the decoder's grid), 79.101(j) (odd
parity), the V4L2 bit order and the program header's host contract, never
from what the model or the RTL happens to do.
"""

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels.cc608 import (BIT_S, EDGE_TOL_S, NULL, RUNIN_CYCLES,
                                     RUNIN_START_S, START_BIT_S, Cc608Decoder,
                                     bits_of, ideal_edges, odd_parity, parity_ok)
from tools.protomodels.bell202 import Wire
from tools.protomodels.composite import CLOCK, HALVES, LINE_S, VI_PULSES, CompositeMonitor
from tools.tests.fw_backend import model_only

ISA = load()
PROGRAM = REPO / "firmware" / "cc608_enc.loom"
BOOT = 6000                         # clocks of host load before RUN, at most
NBLANK = 11                         # lines 10 .. 20
BARS = ([1] * 8 + [0] * 8) * 4      # composite_ntsc's bars as 64 columns
#: 'A' (two 1s: parity set) and 'C' (three 1s) with a junk bit 15 the
#: program must drop
PAIR_AC = 0xC341
#: a control-code-like pair, 0x14 (two 1s) and 0x2C (three 1s)
PAIR_CTRL = 0x2C14


def cc_bench(backend):
    """A bench whose chip has the latch (6.10) and the FIFOs."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD"), imem_words=512)
    return backend.bench()


def boot(backend, word=None):
    bench = cc_bench(backend)
    mon = bench.add(CompositeMonitor())
    dec = bench.add(Cc608Decoder(mon))
    loom = backend.loom(bench, isa=ISA)
    loom.load(assemble_file(PROGRAM, isa=ISA, strict=True))
    if word is not None:
        loom.push(0, [word])
    loom.run(0)
    return bench, mon, dec, loom


def run_pulses(bench, mon, count):
    budget = BOOT + int((count + 4) * LINE_S * CLOCK)
    assert bench.run_until(lambda: len(mon.pulses) >= count, budget, every=256), \
        "only %d pulses in %d clocks: %s" % (len(mon.pulses), budget, mon.report())


def run_fields(bench, mon, fields, lines):
    """Run until field index ``fields`` has ``lines`` H syncs after its
    vertical interval."""
    budget = BOOT + int((fields * HALVES / 2 + lines + 12) * LINE_S * CLOCK)

    def done():
        return len(mon.fields) > fields and sum(
            1 for p in mon.pulses[-(lines + VI_PULSES + 4):]
            if p.field == fields and p.kind == "H") >= lines
    assert bench.run_until(done, budget, every=1024), mon.report()


def expect(word):
    """The pair the header promises for a host word (None: the null pair)."""
    if word is None:
        return NULL, NULL
    return odd_parity(word & 0x7F), odd_parity((word >> 8) & 0x7F)


def check_line21(dec, field, word):
    """Line 21 of ``field`` carries ``word``'s pair, with odd parity, and
    every edge measured on the pins sits on Figure 17's grid."""
    cap = dec.decode(field)
    assert (cap.b1, cap.b2) == expect(word), (hex(cap.b1), hex(cap.b2))
    assert cap.ok1 and cap.ok2
    assert cap.worst_s <= EDGE_TOL_S
    # the run-in and start bits, measured: rises a bit interval apart
    refs = dec.monitor.line_refs(field)
    us = [(c - refs[21]) / CLOCK for c in dec.edges if refs[21] <= c < refs[22]]
    rises, falls = us[0:2 * RUNIN_CYCLES:2], us[1:2 * RUNIN_CYCLES:2]
    assert len(rises) == RUNIN_CYCLES
    for a, b in zip(rises, rises[1:]):
        assert abs(b - a - BIT_S) <= 2 * EDGE_TOL_S, (a, b)
    assert abs(rises[0] - (RUNIN_START_S + BIT_S / 4)) <= EDGE_TOL_S
    assert abs(us[2 * RUNIN_CYCLES] - START_BIT_S) <= EDGE_TOL_S          # the 1
    assert abs(us[2 * RUNIN_CYCLES] - falls[-1] - 2 * BIT_S) <= 2 * EDGE_TOL_S
    return cap


def check_raster(mon, loom):
    assert mon.violations == [], mon.report()
    assert mon.bad_level == 0
    t = mon.timing()
    assert abs(t["ppm"]) <= t["ppm_limit"] and t["jitter_ns"] <= 25, t
    assert loom.badop() == 0


# ---------------------------------------------------------------- no backend
def test_cc608_program_assembles_strict_with_no_diagnostic():
    """No diagnostic, every deadline pair proved; thread 0's code spills into
    thread 1's quarter (header), and no further."""
    prog = assemble_file(PROGRAM, isa=ISA, strict=True)
    assert prog.diagnostics == []
    assert sorted(prog.threads) == [0]
    assert len(prog.words) == 152 and max(prog.words) < 0x100
    rep = prog.deadlines[0]
    assert rep.pairs and not rep.unbounded and not rep.infeasible
    assert rep.worst_slack >= 0


def test_cc608_model_parity_and_bit_order():
    """79.101(j) odd parity over all 128 characters; V4L2: lsb first, the
    parity bit last."""
    for c in range(128):
        assert parity_ok(odd_parity(c)) and odd_parity(c) & 0x7F == c
        assert not parity_ok(odd_parity(c) ^ 0x80)
    assert odd_parity(0) == NULL == 0x80
    assert bits_of(0xC1, 0x43) == [1, 0, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 1, 0]


def test_cc608_model_grid_matches_figure_17():
    """The decoder's grid against the figure's printed numbers: the start
    bit's 1 at 27.452 us is t0 + 8.75 H/32 from the run-in start 10.074 us,
    the two 0 start bits 3.972 us, start bit and data 33.764 us, 32 fH."""
    assert abs(1 / BIT_S - 0.50349650e6) < 1.0                          # note 3
    assert abs(BIT_S - 1.986e-6) < 0.5e-9                               # note 4
    assert abs(RUNIN_START_S + 8.75 * BIT_S - START_BIT_S) < 1e-9
    assert abs(2 * BIT_S - 3.972e-6) < 1e-9
    assert abs(17 * BIT_S - 33.764e-6) < 1e-9
    assert abs(6.5 * BIT_S - 12.910e-6) < 1e-9                         # to the 7th crest
    e = ideal_edges(NULL, NULL)
    assert len(e) == 2 * RUNIN_CYCLES + 6        # null: start, b7 of each, end
    assert [v for _, v in e[:2 * RUNIN_CYCLES]] == [1, 0] * RUNIN_CYCLES
    assert e[2 * RUNIN_CYCLES] == (START_BIT_S, 1)


# ---------------------------------------------------------------- the RTL
def test_cc608_line21_pair(backend):
    """From the start to line 22: the raster clean, line 21 of field 1 the
    host's 'A' 'C' with parity (0xC1 0x43, junk bit 15 dropped) on Figure
    17's grid, line 22 the bars."""
    bench, mon, dec, loom = boot(backend, PAIR_AC)
    run_pulses(bench, mon, VI_PULSES + NBLANK + 3)
    check_raster(mon, loom)
    assert len(mon.fields) == 1 and mon.fields[0].parity == 1
    cap = check_line21(dec, 0, PAIR_AC)
    assert cap.chars == (ord("A"), ord("C"))
    pic = mon.picture(0)
    assert pic[21] != BARS and pic[22] == BARS, pic


def test_cc608_null_pair(backend):
    """No host word: line 21 carries the null pair 0x80 0x80."""
    bench, mon, dec, loom = boot(backend)
    run_pulses(bench, mon, VI_PULSES + NBLANK + 2)
    check_raster(mon, loom)
    assert check_line21(dec, 0, None).is_null


# ---------------------------------------------------------------- the model
@model_only("3.4 M clocks, about half an hour of Icarus; the RTL runs line 21 twice")
def test_cc608_three_frames(backend):
    """Frame 1 the host's pair, frame 2 the null pair (nothing queued at its
    line 1), frame 3 a pair pushed during frame 2; field 2 all bars with no
    caption; the interlace and fH as composite_ntsc's."""
    bench, mon, dec, loom = boot(backend, PAIR_AC)
    run_fields(bench, mon, 2, lines=2)                  # frame 2 has taken nothing
    loom.push(0, [PAIR_CTRL])
    run_fields(bench, mon, 4, lines=NBLANK + 3)         # frame 3, lines 10 .. 23
    check_raster(mon, loom)
    assert [f.parity for f in mon.fields] == [1, 2, 1, 2, 1], mon.report()
    caps = dec.captions()
    assert [c.field for c in caps] == [0, 2, 4]
    for f, word in ((0, PAIR_AC), (2, None), (4, PAIR_CTRL)):
        check_line21(dec, f, word)
    assert caps[2].b1 == 0x94 and caps[2].b2 == 0x2C
    one, two = mon.picture(0), mon.picture(1)
    assert sorted(one) == list(range(21, 263)) and sorted(two) == list(range(284, 526))
    assert all(one[ln] == BARS for ln in range(22, 263))
    assert all(row == BARS for row in two.values())
    assert sum(p.kind == "H" for p in mon.pulses if p.field == 0) == 254


# ---------------------------------------------------------------- the decoder
DECODER = REPO / "firmware" / "cc608_dec.loom"


def test_cc608_decoder_assembles_strict_and_fits_beside_the_encoder():
    """cc608_dec on thread 2 (0x100 ..), clear of the encoder's spill."""
    dec = assemble_file(DECODER, isa=ISA, strict=True)
    enc = assemble_file(PROGRAM, isa=ISA, strict=True)
    assert dec.diagnostics == [] and sorted(dec.threads) == [2]
    assert len(dec.words) == 54 and 0x100 <= min(dec.words) and max(dec.words) < 0x180
    assert not set(dec.words) & set(enc.words)
    rep = dec.deadlines[2]
    assert rep.pairs and not rep.unbounded and not rep.infeasible
    assert rep.worst_slack >= 0


def together(backend, words=()):
    """The encoder on thread 0, the decoder on thread 2, the board's wires
    OUT0 -> IN0 (CSYNC) and OUT1 -> IN1 (CVID), both models on the pins."""
    bench = cc_bench(backend)
    mon = bench.add(CompositeMonitor())
    dec = bench.add(Cc608Decoder(mon))
    bench.add(Wire("OUT0", "IN0"))
    bench.add(Wire("OUT1", "IN1"))
    loom = backend.loom(bench, isa=ISA)
    image = dict(assemble_file(PROGRAM, isa=ISA, strict=True).words)
    image.update(assemble_file(DECODER, isa=ISA, strict=True).words)
    loom.load(image)
    if words:
        loom.push(0, list(words))
    loom.run([0, 2])
    return bench, mon, dec, loom


def test_cc608_encoder_to_decoder(backend):
    """The decoder firmware reads line 21 of field 1 from the encoder's pins
    and pushes the pair the model decoder reads: 0xC1 0x43 for 'A' 'C'."""
    bench, mon, dec, loom = together(backend, [PAIR_AC])
    run_pulses(bench, mon, VI_PULSES + NBLANK + 2)
    check_raster(mon, loom)
    cap = check_line21(dec, 0, PAIR_AC)
    assert loom.pop_available(2) == [cap.b1 | cap.b2 << 8]
    assert loom.badop() == 0


@model_only("3.4 M clocks; the RTL runs the decoder on one frame")
def test_cc608_decoder_three_frames(backend):
    """One word a frame, field 2 ignored: the pair, the null pair, a pair
    pushed late, each equal to what the model decoder reads."""
    bench, mon, dec, loom = together(backend, [PAIR_AC])
    run_fields(bench, mon, 2, lines=2)
    loom.push(0, [PAIR_CTRL])
    got = loom.pop_available(2)
    run_fields(bench, mon, 4, lines=NBLANK + 3)
    got += loom.pop_available(2)
    check_raster(mon, loom)
    caps = dec.captions()
    assert got == [c.b1 | c.b2 << 8 for c in caps] == [0x43C1, 0x8080, 0x2C94]
