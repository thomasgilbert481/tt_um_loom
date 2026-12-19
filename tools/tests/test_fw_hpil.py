"""L3-HPIL on the model and the RTL: firmware/hpil_device.loom.

The chip is one device in an HP-IL loop, at the logic side of the line
interface: ``tools.protomodels.hpil.HpilLoop`` is the controller around the
loop, driving positive and negative pulses into IN0 and IN1 and recording
the pulses the chip retransmits on OUT0 and OUT1. Thread 0 reports every
frame on OUTQ[0] (the program header has the format).

Expected values come from the sources named in ``tools/protomodels/hpil.py``
(the frame layout, the classes and AUTO ADDRESS from pyILPer's
``pildevbase.py``; the pulse shape and widths, UNCHECKED, from the HP
sources as summarised there) and from SEMANTICS, never from what the model
or the RTL did. Retransmitted pulses are held to 1 us each (the source's
"about 1 us"; the program's tick is 45 clocks), every edge within 4
clocks of its place on that grid (SEMANTICS 2: 0 to 3 clocks late of the
deadline; the grid is 0.99 us a pulse).

Everything runs at the real rate and the signed-off clock, 45.45 MHz: a
pulse is about 45 clocks, so no scaled bit time is needed.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels.hpil import (CLOCK_HZ, FRAME_GAP_US, NEG, POS, REST_US,
                                    HpilLoop, device_answer, frame_class)
from tools.tests.fw_backend import model_only

ISA = load()
PROGRAM = REPO / "firmware" / "hpil_device.loom"
TICK = 45                           # the program's tick: one pulse, 0.99 us
BAD, TOOK = 0x8000, 0x4000          # report flags (program header)
LONG, SHAPE = BAD | 1, BAD | 2      # the two malformed reports
# one frame of every class: DOE, CMD, RDY (not AAD), IDY, and the extremes
FRAMES = [0x000, 0x0A5, 0x3FF, 0x420, 0x43F, 0x540, 0x5A0, 0x600, 0x7FF]
WIDTHS = (0.7, 1.0, 1.5)                # us, around "about 1 us" (UNCHECKED)


def setup(backend):
    if backend.name == "model":
        bench = backend.bench(features=("FIFO",), imem_words=512)
    else:
        bench = backend.bench()
    loop = bench.add(HpilLoop())
    loom = backend.loom(bench, isa=ISA)
    loom.load(assemble_file(PROGRAM, isa=ISA, strict=True).words)
    loom.run([0])
    bench.step(200)
    return bench, loom, loop


def through(bench, loom, loop, frames, **kw):
    """The controller sends ``frames`` FRAME_GAP_US apart; returns the
    reports popped from OUTQ[0] and the frames read off OUT0/OUT1."""
    gap = loop.clocks(FRAME_GAP_US)
    t0 = bench.cycle + 100
    for i, (f, fault) in enumerate(frames):
        loop.send(f, t0 + i * gap, fault=fault, **kw)
    reports = [loom.pop(0, 1)[0] for _ in frames]
    end = t0 + len(frames) * gap
    bench.run_until(lambda: bench.cycle >= end, end - bench.cycle + 10, every=256)
    return reports, loop.sent_frames(since=t0)


def on_grid(frame):
    """A retransmitted frame's pulses: sync a b a b, then pairs, each pulse
    one tick, one tick of rest after every bit; within 4 clocks."""
    p0 = frame.pulses[0].start
    slots = [0, 1, 2, 3] + [5 + 3 * (j // 2) + j % 2 for j in range(20)]
    assert len(frame.pulses) == len(slots)
    for p, s in zip(frame.pulses, slots):
        assert abs(p.start - p0 - s * TICK) <= 4, (s, p.start - p0)
        assert abs(p.width - TICK) <= 4, (s, p.width)
        assert p.pol in (POS, NEG)


# ------------------------------------------------------------- the program
def test_hpil_assembles_strict_with_no_diagnostic():
    """L2-DEADLINE: every pair proved at the 45-clock tick, nothing
    unbounded, no ``.bounded``; the program stays in thread 0's quarter."""
    program = assemble_file(PROGRAM, isa=ISA, strict=True)
    assert program.diagnostics == []
    rep = program.deadlines[0]
    assert rep.period == 45
    assert not rep.infeasible and not rep.unbounded and not rep.declarations
    assert sorted(program.threads) == [0]
    assert max(program.words) < 0x080


def test_hpil_model_answers_from_the_source():
    """The reference model itself, against pildevbase.py."""
    assert [frame_class(f) for f in (0x0FF, 0x400, 0x5FF, 0x600)] == \
        ["DOE", "CMD", "RDY", "IDY"]
    assert device_answer(0x580, 0) == (0x581, 0x80)
    assert device_answer(0x59E, 0) == (0x59F, 0x9E)
    assert device_answer(0x59F, 0) == (0x59F, 0)        # past AAD 30
    assert device_answer(0x583, 0x81) == (0x583, 0x81)  # addressed already


# ----------------------------------------------------------- pass-through
def check_through(reports, sent, frames):
    assert reports == frames, [hex(r) for r in reports]
    assert [f.value for f in sent] == frames, [f.value for f in sent]
    for f in sent:
        on_grid(f)


def test_hpil_frames_pass_through(backend):
    """RTL scenario. One frame of every class at the nominal pulse (1 us)
    and rest (1 us): each is reported as received and retransmitted
    unchanged, on its 1 us grid, with the sync bit's pair doubled."""
    bench, loom, loop = setup(backend)
    reports, sent = through(bench, loom, loop, [(f, None) for f in FRAMES[:6]])
    check_through(reports, sent, FRAMES[:6])


@model_only("the pulse-width and rest sweep: nine runs of nine frames; the "
            "nominal case runs on the RTL")
@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("rest", REST_US)
def test_hpil_every_width_and_rest(backend, width, rest):
    """Pulses of 0.6, 1.0 and 1.5 us with 0.5, 1.0 and 4.25 us between bits
    (4.25 us is the rest that makes a bit 6.25 us, the 160 kbit/s of the
    usual summaries; all UNCHECKED): every frame decoded and passed through
    with the chip's own 1 us pulses."""
    bench, loom, loop = setup(backend)
    reports, sent = through(bench, loom, loop, [(f, None) for f in FRAMES],
                            pulse_us=width, rest_us=rest)
    check_through(reports, sent, FRAMES)


# ------------------------------------------------------------ AUTO ADDRESS
def test_hpil_auto_address(backend):
    """RTL scenario. AAD 1 (RDY 0x81): the device takes it, reports it with
    the flag and sends AAD 2 on (pildevbase.py: frame + 1). A second AAD
    passes unchanged: the device has its address."""
    bench, loom, loop = setup(backend)
    frames = [0x581, 0x585, 0x0A5]
    reports, sent = through(bench, loom, loop, [(f, None) for f in frames])
    out, addr = [], 0
    for f in frames:
        o, addr = device_answer(f, addr)
        out.append(o)
    assert out == [0x582, 0x585, 0x0A5]
    assert reports == [0x581 | TOOK, 0x585, 0x0A5], [hex(r) for r in reports]
    assert [f.value for f in sent] == out
    for f in sent:
        on_grid(f)


# --------------------------------------------------------------- malformed
FAULTS = [("same", 3), ("nosync", 0), ("cut", 6), ("both", 2), ("long", 4),
          ("same", 0)]


@model_only("six malformed frames, each followed by a clean one; the receiver "
            "path is the one the RTL scenarios run")
@pytest.mark.parametrize("fault", FAULTS, ids=["%s%d" % f for f in FAULTS])
def test_hpil_malformed_frame_flagged(backend, fault):
    """A second pulse of the wrong polarity, a sync bit with one pair, a
    frame cut after six bits, a pulse on both lines, a 6 us pulse: reported
    with the malformed flag (the long pulse as too long, the rest as a wrong
    shape) and not retransmitted; the next frame is clean."""
    bench, loom, loop = setup(backend)
    reports, sent = through(bench, loom, loop, [(0x4A5, fault), (0x0C3, None)])
    assert reports[0] == (LONG if fault[0] == "long" else SHAPE), hex(reports[0])
    assert reports[1] == 0x0C3
    assert [f.value for f in sent] == [0x0C3]
