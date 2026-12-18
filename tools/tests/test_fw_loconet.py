"""L3-LOCONET on the model and the RTL: firmware/loconet_node.loom.

The chip node runs on thread 0 (TX = OUT0, RX = IN0);
``tools.protomodels.loconet.LocoNetBus`` makes the line the wired AND of
the chip's TX pin, model nodes and a jammer that forces a collision on a
chosen bit, seen by the chip's RX pin. The program spills into thread 1's
quarter, so thread 1 stays halted.

Expected values come from "LocoNet Personal Use Edition 1.0" through the
reference model (60 us bits within 1.5 %, the opcode length rule, the XOR
check byte, CARRIER 20 + MASTER 6 + priority bit times of idle before a
start, the 15-bit break, one bit time less priority delay per attempt, 25
attempts) and from the program header (host formats), never from what the
model or the RTL did. Pin timing is measured on the line and on the TX pad:
every edge of every byte against the grid its start edge sets, every bit
interval against 60 us, each start against the access time from the end
of the previous activity, the break against 15 bit times.

Clocks: every test runs at the signed-off 45.45 MHz. The scenarios named
``_60us`` run at LocoNet's own 60 us bits (2,727 clocks, a tick of 1363.5
clocks) and are model only; the ``_fast`` ones run a scaled build of 640
clocks a bit (a tick of 320 clocks, the shortest the program's schedule is
proved for), so the RTL can afford them: every timing rule is the same in
bit times, only the bit is shorter.

Every body takes a ``backend`` (``tools/tests/fw_backend.py``): pytest runs
them on the golden model, ``test/test_fw.py`` on the RTL.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels.loconet import (ATTEMPTS, BIT_TOL, OPC_GPON,
                                       OPC_LOCO_SPD, Jammer, LocoNetBus,
                                       LocoNetNode, LocoNetSniffer,
                                       access_bits, bit_clocks, bit_times,
                                       check_access, check_break,
                                       check_bytes, frame)
from tools.tests.fw_backend import model_only

ISA = load()
NODE = REPO / "firmware" / "loconet_node.loom"
IMEM = 512
CLOCK = 45_450_000                  # the signed-off clock

# A tick is half a bit (program header).
REAL, FAST = "60us", "fast"
TICKS = {REAL: (1363, 128), FAST: (320, 0)}

# The report (program header).
OWN, COLL, CKERR, CUT, OVERRUN, GAVEUP = 1, 2, 4, 8, 16, 32
END = 0x8000
SLOT = 4


def bit_time(rate):
    ti, tf = TICKS[rate]
    return 2 * (ti + tf / 256)


def status(bits, bad_count=0):
    return END | (bad_count << 8) | bits


def config(priority):
    return 0x8000 | priority


_IMAGE = None


def image():
    global _IMAGE
    if _IMAGE is None:
        prog = assemble_file(NODE, isa=ISA, imem_words=IMEM, strict=True)
        assert prog.diagnostics == []
        _IMAGE = prog.words
    return _IMAGE


class TxPad:
    """Records the chip's TX pad (OUT0 = uo_out[0]) as ``(cycle, level)``."""

    def __init__(self):
        self.edges = []
        self.prev = None

    def drive(self, drive, cycle):
        pass

    def observe(self, lines):
        level = lines.uo & 1
        if level != self.prev:
            self.edges.append((lines.cycle, level))
            self.prev = level


def setup(backend, rate, nodes=()):
    """The node on thread 0 at ``rate`` with model ``nodes``, a jammer and
    a sniffer on the line; returns ``(bench, loom, bus, ear, jam, txpad,
    run_cycle)``."""
    if backend.name == "model":
        bench = backend.bench(features=("FIFO", "BE", "DMEM"), imem_words=IMEM)
    else:
        bench = backend.bench()
    T = bit_time(rate)
    loom = backend.loom(bench, isa=ISA)
    # PIN_OUT resets to 0, which holds the line low: the host releases TX
    # first (program header).
    loom.set_pin_out(1 << 8)
    ear = LocoNetSniffer(T)
    jam = Jammer(T)
    bus = bench.add(LocoNetBus(list(nodes) + [ear, jam]))
    txpad = bench.add(TxPad())
    loom.load(image())
    ti, tf = TICKS[rate]
    loom.write_csr(0, "TICK_INT", ti)
    loom.write_csr(0, "TICK_FRAC", tf)
    run_cycle = bench.cycle
    loom.run([0])
    bench.step(64)
    return bench, loom, bus, ear, jam, txpad, run_cycle


def collect(loom, n, max_rounds=6000):
    """Pops thread 0's report until it has given ``n`` statuses; returns
    ``[(bytes, status word)]``."""
    got, cur = [], []
    for _ in range(max_rounds):
        if len(got) >= n:
            return got
        for w in loom.pop_available(0):
            if w & END:
                got.append((cur, w))
                cur = []
            else:
                assert w >> 8 == 0, hex(w)
                cur.append(w)
    raise AssertionError("report incomplete: %r %r" % (got, cur))


def assert_on_wire(msg, T, nominal):
    """Good on the line: every edge on its byte's grid and every bit
    interval within 1.5 % of the nominal 60 us bit (``nominal`` clocks)."""
    bad = check_bytes(msg, T)
    assert not bad, bad
    for b in bit_times(msg, T):
        assert abs(b - nominal) <= BIT_TOL * nominal, (b, nominal)


def nominal(rate):
    """The bit the line is checked against: 60 us at 45.45 MHz, or the
    scaled build's 640 clocks."""
    return bit_clocks(CLOCK) if rate == REAL else bit_time(FAST)


# ------------------------------------------------------------ sending
GPON = [OPC_GPON]                               # global power on, 2 bytes
SPD = [OPC_LOCO_SPD, 0x05, 0x40]                # slot 5 to speed 0x40, 4 bytes


def node_sends(backend, rate, priority=3):
    """OPC_GPON then OPC_LOCO_SPD from the host; a model node reads both."""
    T = bit_time(rate)
    peer = LocoNetNode(T)
    bench, loom, bus, ear, jam, txpad, run_cycle = setup(backend, rate, [peer])
    loom.push(0, [config(priority)] + GPON)
    loom.push(0, SPD)
    rep = collect(loom, 2)
    assert rep == [(frame(GPON), status(OWN)), (frame(SPD), status(OWN))], rep
    msgs = ear.decoder.messages
    assert [(m.values, m.status) for m in msgs] == \
        [(frame(GPON), "good"), (frame(SPD), "good")]
    assert [m.values for m in peer.decoder.messages] == [m.values for m in msgs]
    for m in msgs:
        assert_on_wire(m, T, nominal(rate))
    # the idle wait: the first from RUN (the node counts the line busy
    # until then), the second from the end of the first; each within a
    # tick and a few slots of its access time (the idle loop looks once a
    # tick, the start bit goes out on the next tick)
    assert check_access(run_cycle, msgs[0].start, priority, T)
    assert check_access(msgs[0].end, msgs[1].start, priority, T)
    wait = msgs[1].start - msgs[0].end
    assert wait <= (access_bits(priority) + 1.5) * T + 16 * SLOT, wait / T
    assert not bench.contentions and loom.badop() == 0
    return msgs


def test_loconet_sends_gpon_and_speed_fast(backend):
    """A 2-byte OPC_GPON and a 4-byte OPC_LOCO_SPD from the chip, on the
    bit grid, each after its access time (scaled build, RTL set)."""
    node_sends(backend, FAST)


@model_only("60 us bits: about 420,000 clocks")
def test_loconet_sends_gpon_and_speed_60us(backend):
    """The same at LocoNet's own 60 us bits: every bit interval within
    1.5 % of 2,727 clocks."""
    msgs = node_sends(backend, REAL, priority=20)
    T = bit_time(REAL)
    assert T == bit_clocks(CLOCK)


# ---------------------------------------------------------- receiving
def node_receives(backend, rate, sends, statuses, *, clock_error=0.0):
    """A model node (priority delay 0) sends each ``(data, kwargs)`` of
    ``sends``; returns the chip's report (``statuses`` of them) and the
    sniffer's messages."""
    peer = LocoNetNode(bit_time(rate), clock_error=clock_error, priority=0)
    bench, loom, bus, ear, jam, txpad, run_cycle = setup(backend, rate, [peer])
    jobs = [peer.send(data, **kw) for data, kw in sends]
    rep = collect(loom, statuses)
    assert all(j.done for j in jobs)
    assert not bench.contentions and loom.badop() == 0
    return rep, ear.decoder.messages


GOOD = [([0xB0, 0x12, 0x30], {}),                         # OPC_SW_REQ, 4 bytes
        ([0xE5, 0x08, 0x01, 0x02, 0x03, 0x04, 0x05], {}),  # count byte: 8 bytes
        (GPON, {})]


def test_loconet_receives_good_and_bad_fast(backend):
    """From a model node: a 4-byte, a variable-length (count 8) and a 2-byte
    message, accepted; then a spoiled check byte (CKERR), an OPC_LOCO_SPD
    cut short by an opcode (CUT, and the opcode's own message accepted) and
    a count byte of 2 (CUT); the bad count counts them (scaled build, RTL
    set)."""
    bad = [([0xA0, 0x01, 0x02], {"checksum_error": True}),
           ([0xA0, 0x01] + frame(GPON), {"raw": True}),
           ([0xE0, 0x02], {"raw": True})]
    rep, msgs = node_receives(backend, FAST, GOOD + bad, 7)
    want = [(frame(d), status(0)) for d, _ in GOOD]
    spoiled = frame([0xA0, 0x01, 0x02])
    spoiled[-1] ^= 1
    want += [(spoiled, status(CKERR, 1)),
             ([0xA0, 0x01], status(CUT, 2)),
             (frame(GPON), status(0, 2)),
             ([0xE0, 0x02], status(CUT | CKERR, 3))]
    assert rep == want, rep
    assert [m.status for m in msgs] == ["good"] * 3 + ["ckerr", "cut", "good", "cut"]
    assert [(m.values) for m in msgs] == [w[0] for w in want]


@model_only("60 us bits, a sender 1.5 % off: about 1,100,000 clocks")
@pytest.mark.parametrize("clock_error", [-BIT_TOL, BIT_TOL])
def test_loconet_receives_60us_off_rate(backend, clock_error):
    """The good messages at 60 us bits from a sender whose bit is 1.5 %
    (the specification's tolerance) short or long."""
    rep, msgs = node_receives(backend, REAL, GOOD, 3, clock_error=clock_error)
    assert rep == [(frame(d), status(0)) for d, _ in GOOD], rep
    assert [m.status for m in msgs] == ["good"] * 3


# ---------------------------------------------------------- collisions
def low_runs(edges):
    """``(fall, rise)`` pairs of a pad's edge list."""
    runs, fall = [], None
    for cycle, level in edges:
        if level == 0:
            fall = cycle
        elif fall is not None:
            runs.append((fall, cycle))
            fall = None
    return runs


def test_loconet_collision_break_and_resend_fast(backend):
    """The bench pulls the line low over data bit 2 of the second byte of
    an OPC_LOCO_SPD (a 1 there): the node stops in that bit, holds TX low
    for 15 bit times, reports the fragment with COLL, waits the access time
    of a priority delay one bit time lower from the end of the break, and
    sends the message whole (scaled build, RTL set)."""
    T = bit_time(FAST)
    priority = 3
    bench, loom, bus, ear, jam, txpad, run_cycle = setup(backend, FAST)
    jam.arm(byte=1, bit=3)                      # start bit, then data bits 0, 1, 2
    loom.push(0, [config(priority)] + SPD)
    rep = collect(loom, 2)
    assert rep == [([OPC_LOCO_SPD], status(COLL, 1)),
                   (frame(SPD), status(OWN, 1))], rep
    (jam_at, jam_end), = jam.fired
    breaks = [r for r in low_runs(txpad.edges) if r[1] - r[0] > 10 * T]
    assert len(breaks) == 1, breaks
    brk = breaks[0]
    # the node finds the collision at the bit's middle (the jam began at
    # its start) and pulls TX low within a few slots: its edges go out 2
    # slots after its ticks and it reads back on the tick, so the middle
    # it reads at is up to 3 slots before the line's
    assert -3 * SLOT <= brk[0] - (jam_at + 0.5 * T) <= 4 * SLOT, (brk[0] - jam_at) / T
    assert check_break(brk, T), (brk[1] - brk[0]) / T
    msgs = ear.decoder.messages
    assert [(m.values, m.status) for m in msgs] == \
        [([OPC_LOCO_SPD], "cut"), (frame(SPD), "good")]
    assert_on_wire(msgs[1], T, nominal(FAST))
    line_free = brk[1] + 1                      # the bus model's one-clock loop delay
    assert check_access(line_free, msgs[1].start, priority - 1, T)
    wait = msgs[1].start - line_free
    assert wait <= (access_bits(priority - 1) + 1.5) * T + 16 * SLOT, wait / T
    assert not bench.contentions and loom.badop() == 0


@model_only("25 collisions in a row: about 800,000 clocks")
def test_loconet_gives_up_after_25_attempts_fast(backend):
    """Every attempt is jammed: the node makes 25, the priority delay one
    bit time lower each time down to 0, and gives the message up on the
    25th (COLL | GAVEUP); the next message then goes out."""
    T = bit_time(FAST)
    priority = 3
    bench, loom, bus, ear, jam, txpad, run_cycle = setup(backend, FAST)
    jam.repeat = True
    jam.arm(byte=0, bit=8)                      # the opcode's bit 7, always 1
    loom.push(0, [config(priority)] + SPD)
    rep = collect(loom, ATTEMPTS)
    want = [([], status(COLL, k + 1)) for k in range(ATTEMPTS - 1)]
    want.append(([], status(COLL | GAVEUP, ATTEMPTS)))
    assert rep == want, rep
    breaks = [r for r in low_runs(txpad.edges) if r[1] - r[0] > 10 * T]
    assert len(breaks) == ATTEMPTS and all(check_break(b, T) for b in breaks)
    starts = [f for f, _ in low_runs(txpad.edges) if f > breaks[0][1]]
    for k, (brk, nxt) in enumerate(zip(breaks, breaks[1:])):
        start = min(f for f in starts if f > brk[1])
        assert check_access(brk[1] + 1, start, max(priority - 1 - k, 0), T), k
    jam.repeat = False
    jam._armed = None
    loom.push(0, GPON)
    assert collect(loom, 1) == [(frame(GPON), status(OWN, ATTEMPTS))]
    assert loom.badop() == 0


# ------------------------------------------------- the idle wait, again
@model_only("covered on the RTL by the send and collision scenarios")
def test_loconet_waits_for_another_nodes_message_fast(backend):
    """The host's message arrives while a model node's 16-byte message is
    on the line: the chip receives it whole, then starts its own no sooner
    than its access time after the end of that message."""
    T = bit_time(FAST)
    priority = 7
    peer = LocoNetNode(T, priority=0)
    bench, loom, bus, ear, jam, txpad, run_cycle = setup(backend, FAST, [peer])
    long = [0xE5, 0x10] + list(range(1, 14))
    job = peer.send(long)
    bench.run_until(lambda: ear.decoder.busy, 200 * T)
    bench.step(int(3 * T))
    loom.push(0, [config(priority)] + GPON)
    rep = collect(loom, 2)
    assert job.done and rep == [(frame(long), status(0)), (frame(GPON), status(OWN))]
    msgs = ear.decoder.messages
    assert [m.status for m in msgs] == ["good", "good"]
    assert check_access(msgs[0].end, msgs[1].start, priority, T)
    wait = msgs[1].start - msgs[0].end
    assert wait <= (access_bits(priority) + 1.5) * T + 16 * SLOT, wait / T
    assert loom.badop() == 0


@model_only("a host format check, no line timing")
def test_loconet_refuses_a_count_over_16_fast(backend):
    """A variable-length message with a count of 17 is dropped with its
    other words, and the message after it goes out."""
    bench, loom, bus, ear, jam, txpad, run_cycle = setup(backend, FAST)
    loom.push(0, [config(0), 0xE5, 17] + [1] * 14)
    loom.push(0, GPON)
    assert collect(loom, 1) == [(frame(GPON), status(OWN))]
    assert [m.values for m in ear.decoder.messages] == [frame(GPON)]


# ----------------------------------------------------- the model itself
def test_loconet_model_nodes():
    """The reference model alone: of two nodes queued together, the one
    with the shorter priority delay goes first and the other waits its own
    access time after it; a node jammed in its first byte sends the break,
    lowers its priority delay and sends again (no chip involved)."""
    from tools.protomodels.bench import Bench
    T = 100.0
    x, y = LocoNetNode(T, priority=5), LocoNetNode(T, priority=1)
    ear, jam = LocoNetSniffer(T), Jammer(T)
    bench = Bench(image={}, features=("FIFO",))
    bench.add(LocoNetBus([x, y, ear, jam], tx=(), rx=()))
    sx, sy = x.send(SPD), y.send(GPON)
    bench.step(int(150 * T))
    assert sx.done and sy.done and not sx.collisions and not sy.collisions
    m = ear.decoder.messages
    assert [v.values for v in m] == [sy.values, sx.values]
    assert check_access(m[0].end, m[1].start, 5, T)
    assert m[1].start - m[0].end <= (access_bits(5) + 1) * T
    jam.arm(byte=0, bit=8)
    sz = x.send(GPON)
    bench.step(int(150 * T))
    assert sz.done and sz.collisions == 1
    brk, = ear.decoder.breaks()
    assert check_break((jam.fired[-1][0] + 0.5 * T, brk[1]), T, slack=0.1)
    assert check_access(brk[1], sz.starts[1], 4, T)
