"""L3-MAPLE on the model and the RTL: firmware/maple_host.loom, a host for
the Sega Dreamcast Maple bus (D-035).

The host (thread 1, SDCKA = BIDIR0, SDCKB = BIDIR1) is fed through
``tools.loomhost.Loom`` and talks to ``tools.protomodels.maple.MapleDevice``,
a model controller on port A, on the same two pads (the bench resolves the
wired lines; both have pull-ups). A ``LineRecorder`` keeps every edge of the
two lines, and ``maple.decode`` reads both frames back from it.

What is expected comes from the sources ``protomodels.maple`` cites
(Comstedt's wire page: 0.5 us phases, the data held at least 0.25 us after
its clock fall, the start and end patterns, MSB first, each word's bytes
reversed, the XOR checksum; his bus page: the header, the commands, the
addresses) and from the program header (the host words, the error codes,
the 24-clock phase), never from what the model or the RTL did. Every clock
fall of the host's frame is measured on the pads: falls exactly 24 clocks
apart, every hold at least 0.25 us.

Everything runs at the real rate at the signed-off clock (45.45 MHz): the
host sends 528 ns phases and the model device answers with Comstedt's 0.5
us (23 clocks, the fall 11 clocks into the phase). A transaction with the
28-word device information is about 60000 clocks with the host's polling;
on the RTL only the two Get Condition scenarios run (host 113 to 215
s, device 178 s on a shared machine); the device information both ways
(287 and 276 s on the RTL once each, passed), the error cases and the
sweeps run on the model only. The device scenarios play the host with
``MapleHost`` at Comstedt's 0.5 us phases.
"""

import functools

import pytest

from tools.loomasm import assemble_text
from tools.loomisa import REPO, load
from tools.protomodels import maple
from tools.protomodels.maple import (CTRL_A, HOST_A, LineRecorder, MapleDevice,
                                     check_bits, wire_bytes)
from tools.tests.fw_backend import model_only

ISA = load()
HOST = REPO / "firmware" / "maple_host.loom"
CLOCK = 45_454_545                # the signed-off clock, 22 ns
NS = 1e9 / CLOCK
STARTUP = 400                     # clocks for the program's set-up after RUN
THREAD = 1
PHASE = 24                        # the host's phase in clocks (its header)
E_NORESP, E_SYNC, E_LEN, E_CSUM = range(1, 5)
MODEL_ONLY = "a case its RTL siblings already cover: %s"

DEVREQ = [0x0120, 0x0000]                       # command 1 to 0x20, N = 0
GETCOND = [0x0920, 0x0001, 0x0100, 0x0000]      # command 9, function 1


@functools.lru_cache(maxsize=None)
def program():
    return assemble_text(HOST.read_text(encoding="utf-8"), HOST.name, isa=ISA,
                         strict=True)


def setup(backend, device=None):
    """The host program on thread 1, a model device on the lines."""
    kwargs = dict(pullups=0b11)
    if backend.name == "model":
        kwargs.update(features=("FIFO", "BE", "SETPD", "DMEM"), imem_words=512)
    bench = backend.bench(**kwargs)
    rec = bench.add(LineRecorder("BIDIR0", "BIDIR1"))
    if device is not None:
        bench.add(device)
    loom = backend.loom(bench, isa=ISA)
    loom.load(program())
    loom.run(THREAD)
    bench.step(STARTUP)
    return bench, rec, loom


def halfwords(wire):
    """The host's report words for a reply: the wire bytes without the
    checksum, two a word, the first in bits 15:8."""
    body = wire[:-1]
    return [body[i] << 8 | body[i + 1] for i in range(0, len(body), 2)]


def transact(loom, words, nreply):
    loom.push(THREAD, words)
    return loom.pop(THREAD, nreply + 1, max_polls=20_000)


def check_host_frame(fr, expected_frame):
    """A host frame: the bytes, the checksum, the start and end patterns,
    and W's windows; the clock falls exactly PHASE apart (latched)."""
    assert fr["complete"] and fr["cs_ok"], fr
    assert fr["frame"] == expected_frame
    result = check_bits(fr, clock=CLOCK)
    assert result["violations"] == [], result
    assert result["periods"] == [PHASE]
    assert result["min_hold"] * NS >= maple.HOLD_MIN_NS
    return result


# ------------------------------------------------------------- the program
def test_maple_host_assembles_strict_with_no_diagnostic():
    """L2-DEADLINE: every pair proved at the 4-clock tick (TICK_INT 4); the
    staged falls' allowance is the declared 5 clocks; nothing unbounded, no
    ``.bounded``. 341 words: the 64-word buffer at 0x000, the code from
    0x080 spilling into threads 2 and 3's quarters (the header)."""
    prog = program()
    assert prog.diagnostics == []
    report = prog.deadlines[THREAD]
    assert report.period == 4
    assert report.pairs and not report.infeasible and not report.unbounded
    assert report.worst_slack >= 0
    assert list(prog.threads) == [THREAD] and len(prog.words) == 341
    assert max(prog.words) < 512


def test_maple_example_frame_from_the_sources():
    """The Device Request of the sources: header bytes 01 20 00 00 (M), sent
    00 00 20 01 (W's reversal, K's order), checksum 0x21 (W's XOR)."""
    assert maple.EXAMPLE == bytes([0x00, 0x00, 0x20, 0x01, 0x21])
    get = wire_bytes(maple.frame(9, CTRL_A, HOST_A, maple.be32(1)))
    assert get == bytes([0x01, 0x00, 0x20, 0x09, 0x01, 0x00, 0x00, 0x00, 0x29])


# ------------------------------------------------------------------ host
@model_only("287 s on the RTL (2026-12-20): the same receive path as the Get "
            "Condition scenario, longer; RTL time is kept for that one")
def test_maple_host_reads_device_info(backend):
    """Device Request (command 1) to port A's controller: the host's frame
    decodes on the pads with the right bytes and checksum, falls exactly 24
    clocks apart and every hold at least 0.25 us; the device answers with
    the 28-word device information (command 5) and the host reports its 58
    halfwords and status 58, error 0."""
    device = MapleDevice(clock=CLOCK)
    bench, rec, loom = setup(backend, device)
    reply = device_reply = wire_bytes(maple.frame(5, HOST_A, CTRL_A, maple.DEVINFO))
    got = transact(loom, DEVREQ, 58)
    assert got == halfwords(device_reply) + [58]
    frames = rec.frames()
    assert len(frames) == 2
    check_host_frame(frames[0], maple.frame(1, CTRL_A, HOST_A))
    assert frames[1]["wire"] == reply and frames[1]["cs_ok"]
    assert [f["frame"] for f in device.received] == [maple.frame(1, CTRL_A, HOST_A)]
    assert bench.contention_free() and loom.badop() == 0


def test_maple_host_get_condition(backend):
    """Get Condition (command 9, function 1): one parameter word sent as
    01 00 00 00; the device answers data transfer (command 8) with the
    function word and its condition (buttons 0xFFFE: C pressed, C's table);
    the host reports the 8 halfwords, status 8."""
    cond = bytes([0xFE, 0xFF, 0x10, 0x20, 0x30, 0x40, 0x80, 0x80])
    device = MapleDevice(clock=CLOCK, cond=cond)
    bench, rec, loom = setup(backend, device)
    reply = wire_bytes(maple.frame(8, HOST_A, CTRL_A, maple.be32(1) + cond))
    assert transact(loom, GETCOND, 8) == halfwords(reply) + [8]
    frames = rec.frames()
    check_host_frame(frames[0], maple.frame(9, CTRL_A, HOST_A, maple.be32(1)))
    assert frames[1]["wire"] == reply
    assert bench.contention_free() and loom.badop() == 0


@model_only(MODEL_ONLY % "the timeouts; 1.31 ms of waiting")
def test_maple_host_with_no_device(backend):
    """Nothing on the bus: the frame goes out whole, no SDCKA fall comes
    within 1.31 ms (the Linux driver's timeout) and the host reports
    E_NORESP with nothing received; the next command goes out too."""
    bench, rec, loom = setup(backend)
    assert transact(loom, DEVREQ, 0) == [E_NORESP << 8]
    assert transact(loom, GETCOND, 0) == [E_NORESP << 8]
    frames = rec.frames()
    assert len(frames) == 2
    check_host_frame(frames[1], maple.frame(9, CTRL_A, HOST_A, maple.be32(1)))
    assert loom.badop() == 0


@model_only(MODEL_ONLY % "the checksum compare")
def test_maple_host_reports_a_bad_checksum(backend):
    """The device's checksum byte with one bit flipped: the halfwords are
    reported as received and the status says E_CSUM."""
    device = MapleDevice(clock=CLOCK, corrupt=True)
    bench, rec, loom = setup(backend, device)
    reply = wire_bytes(maple.frame(8, HOST_A, CTRL_A, maple.be32(1) + maple.IDLE_COND))
    assert transact(loom, GETCOND, 8) == halfwords(reply) + [E_CSUM << 8 | 8]


@model_only(MODEL_ONLY % "a header-only reply")
def test_maple_host_unknown_command(backend):
    """Command 0x0E (not in the device's set): the reply is the header
    alone, command -3 (0xFD, M), length 0: two halfwords, status 2."""
    device = MapleDevice(clock=CLOCK)
    bench, rec, loom = setup(backend, device)
    reply = wire_bytes(maple.frame(0xFD, HOST_A, CTRL_A))
    assert reply == bytes([0x00, 0x20, 0x00, 0xFD, 0xDD])
    assert transact(loom, [0x0E20, 0x0000], 2) == halfwords(reply) + [2]


@model_only(MODEL_ONLY % "the length check")
def test_maple_host_reports_a_cut_reply(backend):
    """A device that stops after the header's first three bytes and goes
    quiet: every wait times out, the host reports E_LEN with what it got."""
    class Cut(MapleDevice):
        def _frame_end(self, cycle):
            super()._frame_end(cycle)
            if self.plan:                   # drop everything after 24 bits
                keep = 11 + 2 * 24             # the start pattern, 24 bits
                self.plan = self.plan[:keep] + [(self.plan[keep][0] + 50, 1, 1)]
    bench, rec, loom = setup(backend, Cut(clock=CLOCK))
    got = transact(loom, DEVREQ, 1)
    assert got[-1] >> 8 == E_LEN and loom.badop() == 0


# ---------------------------------------------------------------- device
DEV = REPO / "firmware" / "maple_dev.loom"
DEV_INIT = 30_000                 # clocks: the device information packed at start


@functools.lru_cache(maxsize=None)
def dev_program():
    return assemble_text(DEV.read_text(encoding="utf-8"), DEV.name, isa=ISA,
                         strict=True)


def test_maple_dev_assembles_strict_with_no_diagnostic():
    """L2-DEADLINE for the device, as for the host: the same sender, 19
    pairs at the 4-clock tick, the declared 5 clocks of staged lateness;
    472 words, the device information's 117-word table at 0x18B."""
    prog = dev_program()
    assert prog.diagnostics == []
    report = prog.deadlines[THREAD]
    assert report.period == 4
    assert report.pairs and not report.infeasible and not report.unbounded
    assert list(prog.threads) == [THREAD] and len(prog.words) == 472


def dev_setup(backend, cond=None):
    """The device program on thread 1 and a model host on the lines."""
    kwargs = dict(pullups=0b11)
    if backend.name == "model":
        kwargs.update(features=("FIFO", "BE", "SETPD", "DMEM"), imem_words=512)
    bench = backend.bench(**kwargs)
    rec = bench.add(LineRecorder("BIDIR0", "BIDIR1"))
    host = bench.add(maple.MapleHost(clock=CLOCK))
    loom = backend.loom(bench, isa=ISA)
    loom.load(dev_program())
    loom.run(THREAD)
    if cond is not None:
        loom.push(THREAD, cond)
    bench.step(DEV_INIT)
    return bench, rec, host, loom


def ask(bench, rec, host, frame_bytes, *, wait=40_000, corrupt=False):
    """The model host sends one frame; returns the frames on the lines after
    it (the device's answer, if any) once the bus has been quiet."""
    before = len(rec.frames())
    end = host.send(frame_bytes, bench.cycle + 10, corrupt=corrupt)
    bench.step(end - bench.cycle + wait)
    return rec.frames()[before:]


def check_dev_answer(fr, expected_frame):
    """The device's answer: bytes, checksum, both patterns, W's windows,
    falls exactly PHASE apart; as the host's frame."""
    return check_host_frame(fr, expected_frame)


@model_only("276 s on the RTL (2026-12-21): the sender and the receiver its "
            "Get Condition sibling runs there, with a longer answer")
def test_maple_dev_answers_device_request(backend):
    """Device Request from the model host (Comstedt's 0.5 us phases): the
    device reports 0x0120 and answers with command 5, its 28 words of
    device information and the right checksum, every fall 24 clocks apart
    and every hold at least 0.25 us. About 100000 clocks with the load."""
    bench, rec, host, loom = dev_setup(backend)
    frames = ask(bench, rec, host, maple.frame(1, CTRL_A, HOST_A))
    assert len(frames) == 2 and frames[0]["frame"] == maple.frame(1, CTRL_A, HOST_A)
    check_dev_answer(frames[1], maple.frame(5, HOST_A, CTRL_A, maple.DEVINFO))
    assert loom.pop(THREAD, 1) == [0x0120]
    assert bench.contention_free() and loom.badop() == 0


def test_maple_dev_answers_get_condition(backend):
    """The host interface gives a condition (Y and START pressed, triggers
    0x40 and 0x10, sticks at 0x20, 0xE0, 0x80, 0x80); Get Condition gets it
    back in a data transfer (command 8) after the function word."""
    cond = bytes([0xF7, 0xFD, 0x40, 0x10, 0x20, 0xE0, 0x80, 0x80])
    w = wire_bytes(maple.frame(8, 0, 0, cond))[4:-1]
    words = [w[i] << 8 | w[i + 1] for i in range(0, 8, 2)]
    bench, rec, host, loom = dev_setup(backend, cond=words)
    frames = ask(bench, rec, host, maple.frame(9, CTRL_A, HOST_A, maple.be32(1)))
    assert len(frames) == 2
    check_dev_answer(frames[1], maple.frame(8, HOST_A, CTRL_A, maple.be32(1) + cond))
    assert loom.pop(THREAD, 1) == [0x0920]
    assert bench.contention_free() and loom.badop() == 0


@model_only(MODEL_ONLY % "the dispatch's other arms")
def test_maple_dev_other_frames(backend):
    """With the idle condition: an unknown command (0x0E) gets -3 (0xFD)
    with no words; a frame for another address (0x01, sub-peripheral 1)
    is reported and not answered; a bad checksum is reported as 0xE001
    and not answered; Get Condition then answers the idle condition."""
    bench, rec, host, loom = dev_setup(backend)
    frames = ask(bench, rec, host, maple.frame(0x0E, CTRL_A, HOST_A))
    check_dev_answer(frames[1], maple.frame(0xFD, HOST_A, CTRL_A))
    assert len(ask(bench, rec, host, maple.frame(1, 0x01, HOST_A))) == 1
    assert len(ask(bench, rec, host, maple.frame(1, CTRL_A, HOST_A), corrupt=True)) == 1
    frames = ask(bench, rec, host, maple.frame(9, CTRL_A, HOST_A, maple.be32(1)))
    check_dev_answer(frames[1], maple.frame(8, HOST_A, CTRL_A, maple.be32(1) + maple.IDLE_COND))
    assert loom.pop(THREAD, 4) == [0x0E20, 0x0101, 0xE001, 0x0920]
    assert bench.contention_free() and loom.badop() == 0


@model_only("a sweep of the receiver's limits: eight transactions")
@pytest.mark.parametrize("phase,fall", [(20, 10), (23, 15)])
@pytest.mark.parametrize("shift", [0, 1, 2, 3])
def test_maple_host_receive_limits(backend, phase, fall, shift):
    """The receiver's limits from the program header, at each of the four
    clock offsets of the reply against the host's slot grid: clock falls
    20 clocks apart (the store's segment has 5 slots between waits), and a
    hold of 8 clocks (the data read 4 to 7 clocks after the pad's fall,
    plus the clock the edge may fall into). Comstedt's figures (0.5 us,
    22.7 clocks, and 0.25 us, 11.4 clocks) leave about 2.7 and 3.4 clocks
    of margin. (On the model 19 clocks fails at one offset and a hold of
    7 at all four.)"""
    cond = bytes([0xFE, 0xFF, 0x10, 0x20, 0x30, 0x40, 0x80, 0x80])
    device = MapleDevice(clock=CLOCK, cond=cond, phase=phase, fall=fall,
                         reply_us=maple.REPLY_US + shift * NS / 1000)
    bench, rec, loom = setup(backend, device)
    reply = wire_bytes(maple.frame(8, HOST_A, CTRL_A, maple.be32(1) + cond))
    assert transact(loom, GETCOND, 8) == halfwords(reply) + [8]
