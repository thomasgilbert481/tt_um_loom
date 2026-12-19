"""L3-TILINK on the model and the RTL: firmware/tilink_node.loom, one end of
the TI graphing-calculator link (D-035).

The node (thread 0, TIP = BIDIR0, RING = BIDIR1) is fed through
``tools.loomhost.Loom`` and talks to ``tools.protomodels.tilink.TiCalc`` on
a ``TiBus``; for two Loom threads a second copy runs in thread 1 on BIDIR2
and BIDIR3 and the bench joins 0-2 and 1-3 (two Loom threads never share a
pin).

What is expected comes from the sources ``protomodels.tilink`` cites (the
TI Link Guide, libticables' ``link_par.cc``, libticalcs' ``dbus_pkt.cc``):
the bit handshake and its order (``tilink.check`` decodes every bit from
the wire and fails any other order), LSB first, the packet layout, the
checksum and ACK 0x56 / checksum error 0x5A; and from the program header
(the host words, the time-out per bit), never from what the model or the
RTL did.

Clock: every scenario runs at the signed-off 45.45 MHz (22 ns a clock) and
the node's tick is TICK_INT 45 (0.99 us). The link has no bit rate (it is
self-timed), so the RTL runs it at the speed of the slower end, and the
time-outs are shortened (100 ticks on the RTL instead of [G]'s 2 s), which
changes when a time-out fires, not what happens. One model scenario runs
the real 2 s time-out with a 1 ms tick.
"""

import functools

import pytest

from tools.loomasm import assemble_text
from tools.loomisa import REPO, load
from tools.protomodels.tilink import (C_ACK, C_ERR, C_DATA, C_RTS, C_CTS, MID_83P,
                                      MID_PC_83P, TiBus, TiCalc, check, packet,
                                      parse, stream)
from tools.tests.fw_backend import model_only

ISA = load()
NODE = REPO / "firmware" / "tilink_node.loom"
US = 45.45                         # clocks per microsecond at 45.45 MHz
TICK = 45                          # TICK_INT: one tick 0.99 us
TMO = 100                          # time-out per bit, ticks (RTL scale)
PKT = 0x100                        # mode word: packet mode
LAST = 0x100                       # host word: last byte of a block
SENT, GOOD = 0x4000, 0x4100
E_SEND, E_RECV, E_SUM = 0x8100, 0x8200, 0x8300
STARTUP = 200
GUARD = 10                         # ticks idle after a received byte: [L]'s 10 us
POLLS = 100_000
A, B = "chip:uio0", "chip:uio2"    # the Loom senders as the bus names them


@functools.lru_cache(maxsize=None)
def program(thread=0):
    """The node assembled with ``--strict``; thread 1's copy moved to
    BIDIR2/BIDIR3 and its spill to thread 3's quarter."""
    text = NODE.read_text(encoding="utf-8")
    pins = None
    if thread == 1:
        for old, new in ((".thread 0", ".thread 1"), ("SPILL = 0x100", "SPILL = 0x180")):
            assert text.count(old) == 1
            text = text.replace(old, new)
        pins = {"TIP": "BIDIR2", "RING": "BIDIR3"}
    return assemble_text(text, NODE.name, isa=ISA, strict=True, pins=pins)


def block(data):
    """Host words for one block: bit 8 on the last byte."""
    return list(data[:-1]) + [data[-1] | LAST]


def setup(backend, *, mode=0, tmo=TMO, tick=TICK, calc=None, two=False, words=None,
          guard=GUARD):
    """The node on thread 0 (and with ``two`` a second on thread 1, started
    after the first: both set OD_MASK by read-modify-write), a model
    calculator ``calc`` on the bus if given."""
    bus = TiBus(["BIDIR0", "BIDIR2"] if two else ["BIDIR0"],
                ["BIDIR1", "BIDIR3"] if two else ["BIDIR1"])
    if calc is not None:
        bus.add(calc)
    kwargs = dict(pullups=bus.pullups)
    if backend.name == "model":
        kwargs.update(features=("FIFO", "BE"), imem_words=512)
    bench = backend.bench(**kwargs)
    bench.add(bus)
    loom = backend.loom(bench, isa=ISA)
    image = dict(program(0).words)
    if two:
        other = program(1).words
        assert not set(image) & set(other)
        image.update(other)
    loom.load(image)
    for t, m in ([(0, mode), (1, words)] if two else [(0, mode)]):
        loom.push(t, [tick, tmo, m | guard << 9])
    loom.run(0)
    bench.step(STARTUP)
    if two:
        loom.run(1)
        bench.step(STARTUP)
    return bench, bus, loom


def wire_ok(bus, *, partial=False):
    """Every bit in the handshake order of [G]; with ``partial`` the
    violations a time-out leaves are allowed (returned, not failed)."""
    result = check(bus.edges, US)
    if not partial:
        assert result["violations"] == [], result["violations"][:4]
        assert all(b["end"] is not None and b["receiver"] for b in result["bits"])
    return result


def done(bench, cond, cycles=400_000):
    assert bench.run_until(cond, cycles, every=64)


# ------------------------------------------------------------- the program
def test_tilink_node_assembles_strict_with_no_diagnostic():
    """L2-DEADLINE: no diagnostic under --strict, and no deadline pair at
    all, by design (the link is self-timed: every wait is on the partner,
    with the time-out). 120 words in the thread's quarter and 92 in the
    quarter two threads on; the two copies load together."""
    for thread in (0, 1):
        prog = program(thread)
        assert prog.diagnostics == []
        assert list(prog.threads) == [thread] and len(prog.words) == 212
        report = prog.deadlines[thread]
        assert report.pairs == [] and not report.infeasible
        lo = thread * 128
        assert sum(lo <= a < lo + 128 for a in prog.words) == 120
        assert sum(lo + 256 <= a < lo + 384 for a in prog.words) == 92
    assert not set(program(0).words) & set(program(1).words)


def senders_ok(result, sender, receiver):
    """Every bit ``sender`` started was acknowledged by ``receiver``."""
    for b in result["bits"]:
        if b["sender"] == sender:
            assert b["receiver"] == receiver, b


# ------------------------------------------------------- with a calculator
def test_tilink_bytes_both_ways_with_a_model_calculator(backend):
    """Bytes only: the node sends a block (0x00, 0xFF and two mixed bytes,
    so both lines lead), the calculator receives exactly those; then the
    calculator sends three and the node pushes them. On the wire every bit
    goes idle, one line, both, the first line released, idle ([G]), the
    sender's line says the bit (red 0, white 1), LSB first."""
    calc = TiCalc(us=US)
    bench, bus, loom = setup(backend, calc=calc)
    out = [0x00, 0xFF, 0xA5, 0x3C]
    loom.push(0, block(out), max_polls=POLLS)
    assert loom.pop(0, 1, max_polls=POLLS) == [SENT | 0x3C]
    assert calc.received == out
    back = [0x5A, 0x81, 0x01]
    calc.send(back)
    assert loom.pop(0, 3, max_polls=POLLS) == back
    result = wire_ok(bus)
    assert stream(result, A) == out and stream(result, "calc") == back
    assert len(result["bytes"]) == 7 and len(result["bits"]) == 56
    senders_ok(result, A, "calc")
    senders_ok(result, "calc", A)
    assert bench.contention_free() and loom.badop() == 0


def test_tilink_partner_that_stops_answering_raises_the_time_out(backend):
    """A calculator that acknowledges ten bits and then hangs: the node's
    eleventh bit (byte 0x34, bit 2) waits the time-out per bit, then the
    node lets go, reports 0x81 with the byte and drops the rest of the
    block (0x56 never goes out). The line is held for the time-out: TMO
    ticks of TICK clocks from the arm (SEMANTICS 4: TD = NOW + TMO is
    reached between TMO - 1 and TMO ticks later), plus the few slots
    between the arm and the pull and between the time-out and the
    release (program header)."""
    calc = TiCalc(us=US, mute_after=10)
    bench, bus, loom = setup(backend, calc=calc)
    loom.push(0, block([0x12, 0x34, 0x56]), max_polls=POLLS)
    assert loom.pop(0, 1, max_polls=POLLS) == [E_SEND | 0x34]
    assert calc.received == [0x12]
    result = wire_ok(bus, partial=True)
    last = result["bits"][-1]
    assert len(result["bits"]) == 11 and last["sender"] == A and last["ack"] is None
    end = [c for c, tip, ring, *_ in bus.edges if c > last["start"] and (tip, ring) == (1, 1)]
    held = end[0] - last["start"]
    assert (TMO - 1) * TICK - 16 <= held <= TMO * TICK + 64, held
    assert [v for v in result["violations"] if v[0] != end[0]] == []
    assert bus.level == (1, 1)
    bench.step(4 * TMO * TICK)
    assert loom.pop_available(0) == [] and len(check(bus.edges, US)["bits"]) == 11
    assert bench.contention_free() and loom.badop() == 0


# --------------------------------------------------------------- two nodes
def test_tilink_two_loom_threads_exchange_packets(backend):
    """Thread 0 as the computer (machine id 0x23) sends a DATA packet to
    thread 1 as the calculator (0x73): thread 1 reports the ten bytes and a
    good packet and answers ACK, which thread 0 reports as a packet without
    data (and does not answer). Then the same packet with its checksum
    spoiled: thread 1 reports a bad checksum and answers 0x5A ([G83]). The
    PHY-GL-SDF candidate."""
    bench, bus, loom = setup(backend, mode=PKT | MID_PC_83P, two=True,
                             words=PKT | MID_83P, tmo=1000, guard=1)
    data = [0x01, 0x02, 0x03, 0xFE]
    for bad, verdict, answer in ((False, GOOD | C_DATA, C_ACK),
                                 (True, E_SUM | C_DATA, C_ERR)):
        pkt = packet(MID_PC_83P, C_DATA, data, bad_sum=bad)
        loom.push(0, block(pkt), max_polls=POLLS)
        assert loom.pop(1, 11, max_polls=POLLS) == pkt + [verdict]
        reply = [MID_83P, answer, 0, 0]
        assert loom.pop(0, 6, max_polls=POLLS) == [SENT | pkt[-1]] + reply + [GOOD | answer]
    result = wire_ok(bus)
    assert parse(stream(result, A))[0] == [
        dict(mid=MID_PC_83P, cid=C_DATA, length=4, data=data, sum_ok=ok,
             bytes=packet(MID_PC_83P, C_DATA, data, bad_sum=not ok)) for ok in (True, False)]
    assert stream(result, B) == [MID_83P, C_ACK, 0, 0, MID_83P, C_ERR, 0, 0]
    senders_ok(result, A, B)
    senders_ok(result, B, A)
    bench.step(2000)
    assert loom.pop_available(0) == [] and loom.pop_available(1) == []
    assert bench.contention_free() and loom.badop() == 0


# ------------------------------------------------------- model only
@model_only("a slow partner: about 0.4 ms a bit, 24 bits")
def test_tilink_slow_partner_still_works(backend):
    """A calculator that takes 200 us to acknowledge, holds every line
    150 us longer than it must and waits 100 us before each bit it sends:
    the node waits for it at every step (the link has no rate, [G]), with
    a 2 ms time-out per bit, and both directions get through. Measured:
    the calculator's delays show on the wire as set, and the node's
    acknowledge of the calculator's bits comes within 160 clocks (3.5 us;
    no source gives a window: the program header's poll of 32 clocks plus
    the path to the SETP)."""
    calc = TiCalc(us=US, ack_us=200, hold_us=150, gap_us=100)
    bench, bus, loom = setup(backend, calc=calc, tmo=2000)
    loom.push(0, block([0x96, 0x0F]), max_polls=POLLS)
    assert loom.pop(0, 1, max_polls=POLLS) == [SENT | 0x0F]
    calc.send([0xE1])
    assert loom.pop(0, 1, max_polls=POLLS) == [0xE1]
    result = wire_ok(bus)
    assert stream(result, A) == [0x96, 0x0F] and stream(result, "calc") == [0xE1]
    for b in result["bits"]:
        if b["sender"] == A:
            assert b["ack"] - b["start"] >= 200 * US - 2
            assert b["end"] - b["release"] >= 150 * US - 2
        else:
            assert b["ack"] - b["start"] <= 160
    starts = [b["start"] for b in result["bits"] if b["sender"] == "calc"]
    ends = [b["end"] for b in result["bits"] if b["sender"] == "calc"]
    assert all(s - e >= 100 * US for s, e in zip(starts[1:], ends))
    assert bench.contention_free() and loom.badop() == 0


@model_only("packets with the model calculator; the RTL runs two nodes")
def test_tilink_packets_with_a_model_calculator(backend):
    """The node as the computer (0x23) and a model TI-83+ (0x73): an RTS
    packet with data goes out and the calculator answers ACK, which the
    node reports and does not answer; the calculator sends CTS (no data)
    and the node answers ACK; then a DATA packet, good (ACK) and with a
    bad checksum (0x5A) ([G83], [P])."""
    calc = TiCalc(us=US, answer=True, mid=MID_83P)
    bench, bus, loom = setup(backend, mode=PKT | MID_PC_83P, calc=calc, tmo=1000)
    rts = packet(MID_PC_83P, C_RTS, [0x0B, 0x00, 0x05, ord("A")] + [0] * 7)
    loom.push(0, block(rts), max_polls=POLLS)
    ack = [MID_83P, C_ACK, 0, 0]
    assert loom.pop(0, 6, max_polls=POLLS) == [SENT | rts[-1]] + ack + [GOOD | C_ACK]
    assert calc.packets[0]["cid"] == C_RTS and calc.packets[0]["sum_ok"]
    calc.send(packet(MID_83P, C_CTS))
    assert loom.pop(0, 5, max_polls=POLLS) == [MID_83P, C_CTS, 0, 0, GOOD | C_CTS]
    for n, (bad, verdict, answer) in enumerate(((False, GOOD, C_ACK), (True, E_SUM, C_ERR))):
        data = packet(MID_83P, C_DATA, [0x80, 0x7F, 0xFF], bad_sum=bad)
        calc.send(data)
        assert loom.pop(0, 10, max_polls=POLLS) == data + [verdict | C_DATA]
        done(bench, lambda: len(calc.packets) == 3 + n, 100_000)
        assert calc.packets[-1]["cid"] == answer and calc.packets[-1]["mid"] == MID_PC_83P
    assert [p["cid"] for p in calc.packets] == [C_RTS, C_ACK, C_ACK, C_ERR]
    result = wire_ok(bus)
    # Every answer starts at least GUARD ticks after the last bit it answers.
    bits = result["bits"]
    turns = [(a, b) for a, b in zip(bits, bits[1:]) if a["sender"] == "calc" and b["sender"] == A]
    assert len(turns) == 3
    assert all(b["start"] - a["end"] >= (GUARD - 1) * TICK for a, b in turns)
    bench.step(2000)
    assert loom.pop_available(0) == []
    assert bench.contention_free() and loom.badop() == 0


@model_only("one injected fault per error word; the RTL runs the send time-out")
def test_tilink_partner_that_stops_sending_raises_the_receive_time_out(backend):
    """A calculator that sends one byte and four bits of the next, then
    goes silent with both lines released: the node pushes the byte, waits
    the time-out per bit for the fifth, reports 0x82 with four bits done,
    and takes the next byte from another sender."""
    calc = TiCalc(us=US, quit_after=12)
    bench, bus, loom = setup(backend, calc=calc)
    calc.send([0xC3, 0x99])
    assert loom.pop(0, 2, max_polls=POLLS) == [0xC3, E_RECV | 4]
    late = TiCalc(us=US, name="calc2")
    bus.add(late)
    late.send([0x42])
    assert loom.pop(0, 1, max_polls=POLLS) == [0x42]
    result = wire_ok(bus, partial=True)
    assert result["violations"] == []
    assert stream(result, "calc2") == [0x42]
    assert bench.contention_free() and loom.badop() == 0


class _Abort(object):
    """Both lines pulled together for ``low`` cycles ([G]: an error)."""

    name = "abort"

    def __init__(self, start, low):
        self.start, self.low = start, low

    def clock(self, tip, ring, cycle):
        on = self.start <= cycle < self.start + self.low
        return on, on


@model_only("one injected fault per error word; the RTL runs the send time-out")
def test_tilink_both_lines_low_is_reported_as_an_abort(backend):
    """Both lines low together for 250 us ([G]'s error signal): the node
    reports 0x82 with the both-lines bit and no bit done, waits until both
    lines are high, and then receives as before."""
    calc = TiCalc(us=US)
    bench, bus, loom = setup(backend, calc=calc)
    bus.add(_Abort(bench.cycle + 100, int(250 * US)))
    assert loom.pop(0, 1, max_polls=POLLS) == [E_RECV | 0x10]
    bench.step(int(300 * US))
    calc.send([0x5C])
    assert loom.pop(0, 1, max_polls=POLLS) == [0x5C]
    assert calc.events[-1] == ("tx", 0x5C)
    assert bench.contention_free() and loom.badop() == 0


@model_only("a 1 ms tick: about 140000 clocks")
def test_tilink_time_out_on_a_one_millisecond_tick(backend):
    """The tick the header gives for real time-outs, TICK_INT 45450 (1 ms
    at 45.45 MHz; [G]'s 2 s is 2000 of them): with a 3-tick time-out a
    partner that hangs after 3 bits is given up 2 to 3 ms after the arm."""
    calc = TiCalc(us=US, mute_after=3)
    bench, bus, loom = setup(backend, calc=calc, tick=45450, tmo=3, guard=0)
    loom.push(0, block([0xF0]), max_polls=POLLS)
    assert loom.pop(0, 1, max_polls=POLLS * 4) == [E_SEND | 0xF0]
    result = check(bus.edges, US)
    last = result["bits"][-1]
    end = [c for c, tip, ring, *_ in bus.edges if c > last["start"] and (tip, ring) == (1, 1)]
    assert 2 * 45450 - 16 <= end[0] - last["start"] <= 3 * 45450 + 64
    assert bench.contention_free() and loom.badop() == 0
