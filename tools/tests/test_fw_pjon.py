"""L3-PJON on the model and the RTL: firmware/pjon_node.loom.

The chip node runs on thread 0 (TX = OUT0, RX = IN0);
``tools.protomodels.pjon.PjonBus`` makes the line the OR of the chip's TX
pin and a model node's drive (the pull-down holds it low otherwise), seen
by the chip's RX pin. The program spills into thread 1's and thread 2's
quarters, so only thread 0 runs.

Expected values come from the PJON repository through the reference model
(PJDL v5.0 mode 1: padding bit 110 us, data bit 44 us, tolerance -5/+17 us,
keep-busy bit 11 us -5/+10 us, 3 pads of frame initializer, two pads before
a response, the 541 us bus-free time of ``can_start``; PJON v4.0 packet
and CRC8 0x97) and from the program header (host formats), never from what
the model or the RTL did. Every run of the line is checked against the
widths the specification gives for its bits.

Clocks: every test runs at the signed-off 45.45 MHz. ``_real`` scenarios
use PJON's own mode 1 (a tick of 500 clocks, 11.0 us) and are model only;
``_fast`` ones run a scaled build with a tick of 128 clocks (the shortest
the program's schedule is proved for, 3.9 times faster than mode 1), so the
RTL can afford them: every rule is the same in ticks, only the tick is
shorter, and the checks scale the microseconds by the same factor.

Every body takes a ``backend`` (``tools/tests/fw_backend.py``): pytest runs
them on the golden model, ``test/test_fw.py`` on the RTL.
"""

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels.pjon import (ACK, CAN_START_US, HEADER_ACK, KEEP_BUSY_US,
                                    PjonBus, PjonNode, check_runs, crc8,
                                    frame_cells, line_runs, packet, runs)
from tools.tests.fw_backend import model_only

ISA = load()
NODE = REPO / "firmware" / "pjon_node.loom"
IMEM = 512
CLOCK = 45_450_000
TICK = {"real": 500, "fast": 128}
OWN = 0x2A                              # the chip's device id
GOOD, ACKED, BAD = 1, 2, 4

_IMAGE = None


def image():
    global _IMAGE
    if _IMAGE is None:
        prog = assemble_file(NODE, isa=ISA, imem_words=IMEM, strict=True)
        assert prog.diagnostics == []
        _IMAGE = prog.words
    return _IMAGE


def cpu(rate):
    """Clocks per protocol microsecond: a tick is 11 us (a quarter bit)."""
    return TICK[rate] / KEEP_BUSY_US


def setup(backend, rate, node):
    if backend.name == "model":
        bench = backend.bench(features=("FIFO", "BE", "DMEM"), imem_words=IMEM)
    else:
        bench = backend.bench()
    loom = backend.loom(bench, isa=ISA)
    bus = bench.add(PjonBus([node]))
    loom.load(image())
    loom.write_csr(0, "TICK_INT", TICK[rate])
    bench.run_cycle = bench.cycle
    loom.run([0])
    loom.push(0, [0x8000 | OWN])
    bench.step(64)
    return bench, loom, bus


def collect(loom, bench, max_rounds=200, step=2000):
    """Thread 0's report up to and including its first status word."""
    got = []
    for _ in range(max_rounds):
        got += loom.pop_available(0)
        if any(w & 0x8000 for w in got):
            return got
        bench.step(step)
    raise AssertionError("no status: %r" % got)


def first_rise(edges, after=0):
    return next(c for c, lv in edges if lv == 1 and c >= after)


def check_frame(bus, start, data, c, pads=3):
    """The frame from the rise at `start`: every run but the last (it may
    merge with a keep-busy bit) checked; returns the cycle the frame ends at
    (the start of its last run plus that run's nominal width)."""
    exp = runs(frame_cells(data, pads))
    got = line_runs(bus.edges, start, len(exp) - 1)
    bad = check_runs(got, exp[:-1], c)
    assert not bad, bad
    last = bus.edges[[e[0] for e in bus.edges].index(start) + len(exp) - 1][0]
    return last + int(exp[-1][1] * c)


# ------------------------------------------------------------ sending
def node_sends(backend, rate, header):
    """The host sends 2 payload bytes to id 12; the model node answers the
    acknowledgement when the header asks for it."""
    c = cpu(rate)
    peer = PjonNode(c)
    bench, loom, bus = setup(backend, rate, peer)
    pkt = packet(12, header, [0x40, 0x41])
    loom.push(0, [0x4002, 12, header, 0x40, 0x41])
    run = bench.run_cycle
    bench.run_until(lambda: bus.edges, int(2000 * c))
    start = first_rise(bus.edges)
    # the bus-free time: low for at least can_start's 541 us from RUN
    assert start - run >= CAN_START_US * c, (start - run) / c
    end = None
    exp_n = len(runs(frame_cells(pkt)))
    bench.run_until(lambda: len(bus.edges) > exp_n, int(4000 * c))
    end = check_frame(bus, start, pkt, c)
    if header & HEADER_ACK:
        peer.arm_response()
    rep = collect(loom, bench)
    assert loom.badop() == 0
    return bus, rep, end, c, pkt


def test_pjon_sends_with_ack_fast(backend):
    bus, rep, end, c, pkt = node_sends(backend, "fast", HEADER_ACK)
    assert rep == [0xC001], [hex(w) for w in rep]
    # the response on the line: two pads and the byte 6
    rises = [e[0] for e in bus.edges if e[0] > end and e[1] == 1]
    check_frame(bus, rises[0], [ACK], c, pads=1)


@model_only("mode 1 at its real rate: 3.9 times the RTL clocks of _fast")
def test_pjon_sends_without_ack_real(backend):
    bus, rep, end, c, pkt = node_sends(backend, "real", 0)
    assert rep == [0xC000], [hex(w) for w in rep]
    assert [e for e in bus.edges if e[0] > end and e[1]] == []   # no keep-busy


@model_only("the timeout path; the acknowledged path runs on the RTL")
def test_pjon_no_ack_reported_fast(backend):
    c = cpu("fast")
    peer = PjonNode(c)                        # never answers
    bench, loom, bus = setup(backend, "fast", peer)
    loom.push(0, [0x4001, 12, HEADER_ACK, 0x55])
    rep = collect(loom, bench)
    assert rep == [0xC002], [hex(w) for w in rep]
    # keep-busy for at least the response timeout, 20 us a byte + 13 us
    pkt = packet(12, HEADER_ACK, [0x55])
    end = check_frame(bus, first_rise(bus.edges), pkt, c)
    last = bus.edges[-1][0]
    assert last - end >= (20 * len(pkt) + 13 - KEEP_BUSY_US) * c
    # every keep-busy bit after the first (which may merge with the last
    # bit): 11 us, -5/+10 us
    tail = [e for e in bus.edges if e[0] > end]
    pulses = [(tail[i + 1][0] - tail[i][0]) for i in range(len(tail) - 1)
              if tail[i][1] == 1]
    assert len(pulses) >= 2
    for p in pulses[1:]:
        assert (KEEP_BUSY_US - 5) * c <= p <= (KEEP_BUSY_US + 10) * c, p / c


# ------------------------------------------------------------ receiving
def node_receives(backend, rate, pkt, keep_busy=False):
    c = cpu(rate)
    peer = PjonNode(c)
    bench, loom, bus = setup(backend, rate, peer)
    bench.step(int(600 * c))
    peer.send(pkt, bench.cycle + 10, keep_busy=keep_busy)
    return bench, loom, bus, peer, c


def test_pjon_receives_with_ack_fast(backend):
    pkt = packet(OWN, HEADER_ACK, [0x11, 0x22, 0x33])
    bench, loom, bus, peer, c = node_receives(backend, "fast", pkt, True)
    rep = collect(loom, bench)
    assert rep == pkt + [0x8000 | GOOD | ACKED], [hex(w) for w in rep]
    assert peer.saw_response
    end = check_frame(bus, first_rise(bus.edges), pkt, c)
    # the chip's response: after a keep-busy bit, two pads and 6, each run
    # within the specification's widths
    rises = [e[0] for e in bus.edges if e[0] >= end and e[1] == 1]
    resp = next(r for r, n in zip(rises, rises[1:] + [10 ** 12])
                if n - r > 60 * c)
    check_frame(bus, resp, [ACK], c, pads=1)
    assert loom.badop() == 0


@model_only("reception without acknowledgement; the RTL runs the ack case")
def test_pjon_ignores_another_id_then_takes_broadcast_fast(backend):
    other = packet(OWN + 1, 0, [0x99])
    bench, loom, bus, peer, c = node_receives(backend, "fast", other)
    bench.step(int(4500 * c))                    # the whole frame and quiet
    assert loom.pop_available(0) == []
    bcast = packet(0, HEADER_ACK, [0x77])        # ACK asked, never given
    peer.send(bcast, bench.cycle + 10)
    rep = collect(loom, bench)
    assert rep == bcast + [0x8000 | GOOD], [hex(w) for w in rep]


@model_only("a CRC check; the RTL runs the good-frame case")
def test_pjon_rejects_bad_end_crc_fast(backend):
    pkt = packet(OWN, HEADER_ACK, [0x10, 0x20])
    pkt[-1] ^= 0x01
    bench, loom, bus, peer, c = node_receives(backend, "fast", pkt, True)
    rep = collect(loom, bench)
    assert rep == pkt + [0x8000 | BAD], [hex(w) for w in rep]
    assert not peer.saw_response                 # no acknowledgement


@model_only("medium access while another node sends; long on the RTL")
def test_pjon_waits_while_bus_busy_fast(backend):
    c = cpu("fast")
    peer = PjonNode(c)
    bench, loom, bus = setup(backend, "fast", peer)
    bench.step(int(600 * c))
    theirs = packet(OWN + 1, 0, [1, 2, 3, 4])
    peer.send(theirs, bench.cycle + 10)
    bench.step(int(300 * c))                     # mid-frame
    loom.push(0, [0x4000, 12, 0])
    rep = collect(loom, bench)
    assert rep == [0xC000]
    start = first_rise(bus.edges)
    their_end = check_frame(bus, start, theirs, c)
    ours = [e[0] for e in bus.edges if e[0] > their_end and e[1] == 1][0]
    assert ours - their_end >= CAN_START_US * c, (ours - their_end) / c
    check_frame(bus, ours, packet(12, 0, []), c)
