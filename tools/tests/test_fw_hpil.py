"""L3-HPIL on the model and the RTL: firmware/hpil_device.loom.

The chip is one device in an HP-IL loop, at the logic side of the line
interface: ``tools.protomodels.hpil.HpilLoop`` is the controller around the
loop, driving positive and negative pulses into IN0 and IN1 and recording
the pulses the chip retransmits on OUT0 and OUT1. Thread 0 reports every
frame on OUTQ[0] (the program header has the format).

Expected values come from the sources named in ``tools/protomodels/hpil.py``
(the frame layout, the bit shapes and the timing from HP, "The HP-IL
Interface Specification", 82166-90017 (1982); the classes and AUTO ADDRESS
from pyILPer's ``pildevbase.py``) and from SEMANTICS, never from what the
model or the RTL did. Every retransmitted frame is held to the
specification's pulse width and idle (``spec_faults``: TW 950-1500 ns, TI
1.9-10 us, figure 3-3) and to the program's grid: a pulse a tick (48
clocks, 1.056 us), three ticks of rest after every bit, every edge within
4 clocks of its place (SEMANTICS 2: 0 to 3 clocks late of the deadline).
The controller sends with a 2 us idle between bits unless a test says.

Everything runs at the real rate and the signed-off clock, 45.45 MHz: a
pulse is about 45 clocks, so no scaled bit time is needed.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels.hpil import (CLOCK_HZ, FRAME_GAP_US, NEG, POS, REST_US,
                                    TW_US, HpilLoop, device_answer,
                                    frame_class, spec_faults)
from tools.tests.fw_backend import model_only

ISA = load()
PROGRAM = REPO / "firmware" / "hpil_device.loom"
TICK = 48                           # the program's tick: one pulse, 1.056 us
BAD, TOOK = 0x8000, 0x4000          # report flags (program header)
LONG, SHAPE = BAD | 1, BAD | 2      # the two malformed reports
# one frame of every class: DOE, CMD, RDY (not AAD), IDY, and the extremes
FRAMES = [0x000, 0x0A5, 0x3FF, 0x420, 0x43F, 0x540, 0x5A0, 0x600, 0x7FF]
WIDTHS = (TW_US[0], 1.0, TW_US[1])      # us: TW minimum, nominal, maximum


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
    """A retransmitted frame's pulses: inside TW and TI (``spec_faults``),
    and on the grid: sync a b a b, then pairs, each pulse one tick, three
    ticks of rest after every bit; within 4 clocks."""
    assert spec_faults(frame) == []
    p0 = frame.pulses[0].start
    slots = [0, 1, 2, 3] + [7 + 5 * (j // 2) + j % 2 for j in range(20)]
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
    assert rep.period == 48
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
    and the shortest idle (TI 1.9 us): each is reported as received and
    retransmitted unchanged, inside TW and TI and on the program's grid."""
    bench, loom, loop = setup(backend)
    reports, sent = through(bench, loom, loop, [(f, None) for f in FRAMES[:6]],
                            rest_us=REST_US[0])
    check_through(reports, sent, FRAMES[:6])


@model_only("the pulse-width and rest sweep: nine runs of nine frames; the "
            "nominal case runs on the RTL")
@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("rest", REST_US)
def test_hpil_every_width_and_rest(backend, width, rest):
    """Pulses of 0.95, 1.0 and 1.5 us (TW minimum, nominal, maximum) with
    1.9, 2.0 and 10 us between bits (TI minimum, typical, maximum; [IS]
    figure 3-3 and p. 1-9): every frame decoded and passed through. The 10
    us idle shows the receiver cuts no legal frame."""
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


def test_hpil_ringing_pulse_ignored(backend):
    """RTL scenario. [IS] 3.4.4, figure 3-10: one extra ringing pulse after
    a bit is ignored, H L H reads as 1, L H L as 0. Rings after a one-sync,
    a zero-sync, a 1 data bit, a 0 data bit and the last bit: each frame is
    reported as sent and retransmitted without the ring."""
    bench, loom, loop = setup(backend)
    frames = [(0x4A5, ("ring", 0)), (0x0C3, ("ring", 0)),
              (0x4A5, ("ring", 3)), (0x4A5, ("ring", 4)),
              (0x0C3, ("ring", 10))]
    reports, sent = through(bench, loom, loop, frames, rest_us=REST_US[0])
    check_through(reports, sent, [f for f, _ in frames])


@model_only("framing by the sync: one short scenario on the receiver path the "
            "RTL scenarios run")
def test_hpil_frame_after_cut_frame_5us(backend):
    """A frame cut after six bits, then the next frame's sync 5 us later
    (the least idle between frames, [IS] 3.3.1): the receiver frames by the
    sync, not by a quiet time, so it reports the cut frame and receives the
    next one whole."""
    bench, loom, loop = setup(backend)
    t0 = bench.cycle + 100
    end = loop.send(0x4A5, t0, fault=("cut", 6))
    loop.send(0x0C3, end + loop.clocks(5.0))
    reports = [loom.pop(0, 1)[0] for _ in range(2)]
    stop = end + loop.clocks(200.0)
    bench.run_until(lambda: bench.cycle >= stop, stop - bench.cycle + 10,
                    every=256)
    assert reports == [SHAPE, 0x0C3], [hex(r) for r in reports]
    sent = loop.sent_frames(since=t0)
    assert [f.value for f in sent] == [0x0C3]
    on_grid(sent[0])
