"""L3-IEBUS on the model and the RTL: firmware/iebus_node.loom, NEC IEBus
(Toyota AVC-LAN, NEC mode 1) at logic level.

One copy of the program serves every node: thread 0 drives its transceiver
input on OUT0, thread 2 (whose reset vector jumps to the same code) on
OUT1, and both read the bus on IN0. ``tools.protomodels.iebus.Bus`` is the
wire: a wired OR of the chip's TX pins and the model units (1 = the bus
driven, its logic-0 state), fed back to IN0 one clock later, as two
transceivers on one bus would.

Expected values come from the IEBus frame layout (Renesas SH7264 manual
section 21, NEC uPD6708) through the reference model and from the program
header (host words and report format), never from what the model or the
RTL did. Pin timing is measured on the chip's own TX pin against the
model's transmit windows (``iebus.check_tx``: AVC-LAN measurements, the
tolerances unchecked).

Clock: every body runs at the signed-off clock, 45.45 MHz (22 ns). The
real bit is 39 us, about 1,770 clocks, and a one-byte frame about 2.3 ms,
too long for several frames on the RTL, so the bodies run on a scaled bit
time: TICK_INT 11, TICK_FRAC 93, a tick of 0.25 us instead of 0.5 us,
every protocol time halved (a 19.5 us bit), and the model units scaled
with it (``US_S`` clocks for each microsecond of protocol time). The
program's deadlines are proved at that tick (``.tick 11``).
``test_iebus_real_rate`` runs the program at the real tick (0.5 us) on the
model and checks every bit time against the windows.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import iebus as P
from tools.tests.fw_backend import model_only

ISA = load()
SOURCE = REPO / "firmware" / "iebus_node.loom"
IMEM = 512
US = P.US_45                        # clocks a microsecond, 45.45 MHz
TICK = (P.TICK_INT, P.TICK_FRAC)    # 0.5 us there: the real rate
US_S = US / 2                       # clocks a protocol microsecond, scaled
TICK_S = (11, 93)                   # 0.25 us at 45.45 MHz: the scaled rate

# report (iebus_node.loom header)
F_NAK, F_ERR, F_PARE, F_SHORT, F_ACKED = 0x40, 0x80, 0x100, 0x200, 0x400
F_LOST, F_RX = 0x2000, 0x8000

CHIP, OTHER = 0x190, 0x1D8          # addresses (12 bits)
TX_PINS = ("OUT0", "OUT1")          # thread 0, thread 2

_IMAGE = None


def image():
    """The program, assembled with --strict, every word."""
    global _IMAGE
    if _IMAGE is None:
        prog = assemble_file(SOURCE, isa=ISA, strict=True)
        assert prog.diagnostics == []
        assert max(prog.words) < 0x180, "code runs into the node data"
        _IMAGE = prog.words
    return _IMAGE


def setup(backend, nodes=(), threads=(0,), addr=None, us=US_S, tick=TICK_S):
    """The chip on a bus with model ``nodes``, ``threads`` running the
    program, each with its address (``addr[t]``, default CHIP). Returns
    ``(bench, loom, bus)``."""
    bus = P.Bus(us, nodes, tx=[TX_PINS[t // 2] for t in threads], rx=("IN0",))
    if backend.name == "model":
        bench = backend.bench(features=("FIFO", "DMEM"), imem_words=IMEM)
    else:
        bench = backend.bench()
    bench.add(bus)
    loom = backend.loom(bench, isa=ISA)
    loom.load(image())
    for t in threads:
        loom.write_csr(t, "TICK_INT", tick[0])
        loom.write_csr(t, "TICK_FRAC", tick[1])
        loom.push(t, [(addr or {}).get(t, CHIP)])
    loom.run(list(threads))
    bench.step(int(150 * us))
    return bench, loom, bus


def send(loom, thread, m):
    """Queue a frame on a chip node (host words, program header)."""
    loom.push(thread, [(m.control << 12) | m.slave,
                       ((m.broadcast == P.BROADCAST) << 15) | len(m.data)]
              + list(m.data))


def polls(us_time, us):
    return int(us_time * us) // 40 + 2000


def report(loom, thread, us=US_S, within_us=6000):
    """``(status, fields)`` of a node's next report."""
    status = loom.pop(thread, 1, max_polls=polls(within_us, us))[0]
    m = loom.pop(thread, 1, max_polls=polls(500, us))[0]
    fields = loom.pop(thread, m, max_polls=polls(1000, us)) if m else []
    return status, list(fields)


def fields_of(m):
    """The report's fields for a frame ``m`` carried whole: the broadcast
    bit (12) with the master address, slave, control, length, data."""
    return [(m.broadcast << 12) | m.master, m.slave, m.control,
            len(m.data)] + list(m.data)


def assert_frame(f, m, acks):
    """The bus frame ``f`` carries ``m`` with every parity good and the
    acknowledge bits ``acks`` (one value for every acknowledged field)."""
    got = f.parse()
    assert got["broadcast"] == m.broadcast and got["master"] == m.master
    assert got["slave"] == m.slave and got["control"] == m.control
    assert got["length"] == len(m.data) and got["data"] == list(m.data)
    assert all(got["parity_ok"].values()), got
    assert got["acks"] == {f_: acks for f_ in range(2, 5 + len(m.data))}, got


# ------------------------------------------------------------ transmit
def test_iebus_tx_write(backend):
    """The chip (address 190) writes one byte A5 to a model slave at 1D8
    (control F, write data): the bus carries exactly that frame, every
    parity good and every acknowledge bit 0 (the slave's ACK); the chip's
    own pulses (start bit, every bit by its value, every bit time) are
    inside the transmit windows. The report: our frame, complete, and its
    five fields."""
    slave = P.Node(US_S, address=OTHER)
    bench, loom, bus = setup(backend, nodes=[slave])
    m = P.Message(CHIP, OTHER, 0xF, [0xA5])
    send(loom, 0, m)
    assert report(loom, 0) == (0, fields_of(m))
    fs = bus.frames()
    assert len(fs) == 1
    assert_frame(fs[0], m, P.ACK)
    assert len(slave.acked) == 4
    assert P.check_tx(bus.edges_of("OUT0"), US_S) == []
    assert loom.badop() == 0


@model_only("the RTL runs the scaled rate; this checks the real bit times")
def test_iebus_real_rate(backend):
    """The same write at the real rate (a 0.5 us tick, a 39 us bit) with
    two data bytes: the frame is intact and every pulse and bit time the
    chip sent is inside the windows (start driven 170 us of 190 us; a 1
    driven 20 us, a 0 33 us, every bit 39 us, each within the unchecked
    +-1 us); the frame takes about NEC mode 1's 2090 + 410 N us."""
    slave = P.Node(US, address=OTHER)
    bench, loom, bus = setup(backend, nodes=[slave], us=US, tick=TICK)
    m = P.Message(CHIP, OTHER, 0xF, [0x12, 0x34])
    send(loom, 0, m)
    assert report(loom, 0, us=US) == (0, fields_of(m))
    f = bus.frames()[0]
    assert_frame(f, m, P.ACK)
    edges = bus.edges_of("OUT0")
    assert P.check_tx(edges, US) == []
    rises = [c for c, v in edges if v]
    for a, b in zip(rises[1:], rises[2:]):
        assert abs((b - a) / US - P.BIT_US) <= 0.5
    total = (f.pulses[-1][0] - f.start[0]) / US + P.BIT_US
    assert abs(total - (2090 + 410 * 2)) < 0.1 * (2090 + 410 * 2), total


@model_only("a second broadcast case; the RTL runs the normal frames")
def test_iebus_broadcast(backend):
    """A broadcast (broadcast bit 0) to FFF with two bytes and a model unit
    on the bus: nobody acknowledges (every acknowledge bit 1) and the chip
    does not stop at the NAKs; the report is complete."""
    other = P.Node(US_S, address=OTHER)
    bench, loom, bus = setup(backend, nodes=[other])
    m = P.Message(CHIP, 0xFFF, 0xF, [0x01, 0x02], broadcast=P.BROADCAST)
    send(loom, 0, m)
    assert report(loom, 0) == (0, fields_of(m))
    assert_frame(bus.frames()[0], m, P.NAK)
    assert other.acked == []


def test_iebus_nak_no_slave(backend):
    """A write to 2AA with no unit there: the slave address is NAKed (the
    bus stays idle in the acknowledge bit) and the chip stops sending. The
    report: F_NAK and F_SHORT, the two fields the bus carried."""
    bench, loom, bus = setup(backend)
    m = P.Message(CHIP, 0x2AA, 0xF, [0x55])
    send(loom, 0, m)
    assert report(loom, 0) == (F_NAK | F_SHORT, fields_of(m)[:2])
    f = bus.frames()[0]
    assert len(f.bits) == 1 + 12 + 1 + 12 + 1 + 1
    assert f.parse()["acks"] == {2: P.NAK}


# ------------------------------------------------------------ receive
def test_iebus_rx_ack(backend):
    """A model master at 110 writes 5A to the chip (190): the chip holds
    every acknowledge bit at 0 (slave address, control, length, data), so
    the master finishes; the report is a received frame, F_ACKED, its five
    fields."""
    master = P.Node(US_S)
    bench, loom, bus = setup(backend, nodes=[master])
    m = P.Message(0x110, CHIP, 0xF, [0x5A])
    master.send(m)
    assert report(loom, 0) == (F_RX | F_ACKED, fields_of(m))
    assert master.results == ["ok"]
    assert_frame(bus.frames()[0], m, P.ACK)


def test_iebus_rx_parity_nak(backend):
    """The model master's data byte with its parity bit flipped: the chip
    acknowledges the header fields and NAKs the data byte; the master
    stops there. Report: received, F_ACKED, F_PARE, every field as the bus
    carried it."""
    master = P.Node(US_S)
    bench, loom, bus = setup(backend, nodes=[master])
    m = P.Message(0x110, CHIP, 0xF, [0x5A])
    master.send(m, corrupt=5)
    assert report(loom, 0) == (F_RX | F_ACKED | F_PARE, fields_of(m))
    assert master.results == ["nak 5"]
    got = bus.frames()[0].parse()
    assert got["acks"] == {2: P.ACK, 3: P.ACK, 4: P.ACK, 5: P.NAK}
    assert got["parity_ok"][5] is False


@model_only("the address and control checks; the RTL runs the ACK path itself")
def test_iebus_rx_not_ours(backend):
    """A frame to another address (no slave there: NAK on the slave
    address) and one to the chip with a read control (7, read data, which
    the chip does not serve: NAK on the control): the chip reports both,
    acknowledges neither."""
    master = P.Node(US_S)
    bench, loom, bus = setup(backend, nodes=[master])
    a = P.Message(0x110, 0x123, 0xF, [0x01])
    master.send(a)
    assert report(loom, 0) == (F_RX | F_SHORT, fields_of(a)[:2])
    b = P.Message(0x110, CHIP, 0x7, [0x01])
    master.send(b)
    assert report(loom, 0) == (F_RX | F_ACKED | F_SHORT, fields_of(b)[:3])
    assert master.results == ["nak 2", "nak 3"]


# ------------------------------------------------------------ arbitration
@model_only("the RTL runs arbitration between two chip nodes")
def test_iebus_lost_to_model(backend):
    """A model master at 100 (higher priority) joins the chip's start bit
    with a write to the chip. The first difference is master address bit 7
    (the chip's 1 against its 0): the chip lets go there, receives the rest
    of the frame and acknowledges it, and reports the frame with F_LOST
    and F_ACKED; its own frame is dropped (the host sends it again)."""
    master = P.Node(US_S)
    bench, loom, bus = setup(backend, nodes=[master])
    win = P.Message(0x100, CHIP, 0xF, [0xC3])
    master.send(win, join=True)
    send(loom, 0, P.Message(CHIP, OTHER, 0xF, [0x11]))
    assert report(loom, 0) == (F_RX | F_LOST | F_ACKED, fields_of(win))
    assert master.results == ["ok"]
    assert_frame(bus.frames()[0], win, P.ACK)
    rises = [c for c, v in bus.edges_of("OUT0") if v]
    first = bus.frames()[0].pulses
    # the chip drove the start bit, the broadcast bit and address bits 11..7
    assert sum(1 for c in rises if c < first[7][0] + 30 * US_S) == 1 + 1 + 5 + 1


def test_iebus_two_nodes_arbitrate(backend):
    """Thread 0 (190, OUT0) and thread 2 (150, OUT1) start frames together;
    thread 2's address is lower (first difference: address bit 7), so
    thread 0 loses there. Thread 2's frame is a write to thread 0, which
    receives it and acknowledges every field. Reports: thread 2 its own
    frame complete; thread 0 the received frame with F_LOST and F_ACKED."""
    bench, loom, bus = setup(backend, threads=(0, 2), addr={0: CHIP, 2: 0x150})
    loom.halt([0, 2])                   # queue both, then start together
    a = P.Message(CHIP, OTHER, 0xF, [0x11])
    b = P.Message(0x150, CHIP, 0xF, [0x22])
    send(loom, 0, a)
    send(loom, 2, b)
    loom.run([0, 2])
    assert report(loom, 2) == (0, fields_of(b))
    assert report(loom, 0) == (F_RX | F_LOST | F_ACKED, fields_of(b))
    fs = bus.frames()
    assert len(fs) == 1
    assert_frame(fs[0], b, P.ACK)
    assert P.check_tx(bus.edges_of("OUT1"), US_S) == []
