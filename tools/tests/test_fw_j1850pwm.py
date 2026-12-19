"""L3-J1850PWM on the model and the RTL: firmware/j1850_pwm.loom, SAE J1850 PWM.

One copy of the program serves every node: thread 0 drives BUS+ and BUS-
on OUT0 and OUT1, thread 2 (whose reset vector jumps to the same code) on
OUT2 and OUT3, and both receive the bus on IN0.
``tools.protomodels.j1850pwm.PwmBus`` is the wire: a wired OR of the
chip's BUS+ pins and the model nodes, fed back to IN0 one clock later, as
two transceivers on one bus would do; it also records every cycle at which
a BUS- pin is not the complement of its BUS+.

Expected values come from the J1850 PWM frame layout, coding and timing
through the reference model (and the sources its docstring names) and from
the program header (host words and report format), never from what the
model or the RTL did. Pin timing is measured on the bus: every pulse and
bit time the chip transmits against the transmit windows
(``j1850pwm.check_tx``: nominals from avrobdii, the +-1 us tolerances
unchecked), and the receive side is driven at the edges of avrobdii's
receive windows.

Clock: every body runs at the signed-off clock, 45.45 MHz (22 ns), at the
real bit rate (TICK_INT 22, TICK_FRAC 186: a 0.5 us tick), except
``test_pwm_tx_at_50mhz``, a named extra scenario at 50 MHz (TICK_INT 25).
A 24 us bit is about 1,090 clocks, so the real rate fits the RTL.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import j1850pwm as P
from tools.tests.fw_backend import model_only

ISA = load()
SOURCE = REPO / "firmware" / "j1850_pwm.loom"
IMEM = 512
US = P.US_45                        # clocks a microsecond, 45.45 MHz
TICK = (P.TICK_INT, P.TICK_FRAC)    # 0.5 us there

# report (j1850_pwm.loom header)
F_CRC, F_SYM, F_OVF, F_IFR, F_SENT, F_LOST, F_RX = 1, 2, 4, 8, 16, 32, 0x8000

OBD_REQ = [0x61, 0x6A, 0xF1, 0x01, 0x00]        # mode 1 PID 0, ELM320's header
ECU_RSP = [0x41, 0x6B, 0x10, 0x41, 0x00, 0xBE, 0x3F, 0xB8, 0x10]
TESTER = (0x6B << 8) | 0xF1     # acknowledge frames to 6B with the byte F1
ECU_ADDR = 0x10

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


PAIRS = (("OUT0", "OUT1"), ("OUT2", "OUT3"))


def setup(backend, nodes=(), threads=(0,), cfg=None, us=US, tick=TICK):
    """The chip on a bus with model ``nodes``, ``threads`` running the
    program, each with its configuration word (``cfg[t]``, default 0: no
    IFR). Returns ``(bench, loom, bus)``."""
    bus = P.PwmBus(us, nodes, pairs=[PAIRS[t // 2] for t in threads], rx=("IN0",))
    if backend.name == "model":
        bench = backend.bench(features=("FIFO", "BE", "BEENC", "DMEM"),
                              imem_words=IMEM)
    else:
        bench = backend.bench()
    bench.add(bus)
    loom = backend.loom(bench, isa=ISA)
    loom.load(image())
    for t in threads:
        loom.write_csr(t, "TICK_INT", tick[0])
        loom.write_csr(t, "TICK_FRAC", tick[1])
        loom.push(t, [(cfg or {}).get(t, 0)])
    loom.run(list(threads))
    bench.step(int(100 * us))
    bus.not_complement.clear()          # from here on BUS- is driven
    return bench, loom, bus


def send(loom, thread, data):
    """Queue a frame (header and data, no CRC) on a chip node."""
    loom.push(thread, [len(data)] + [b & 0xFF for b in data])


def polls(us_time, us=US):
    return int(us_time * us) // 40 + 2000


def report(loom, thread, within_us=4000, us=US):
    """``(status, bytes)`` of a node's next report."""
    status = loom.pop(thread, 1, max_polls=polls(within_us, us))[0]
    n = loom.pop(thread, 1, max_polls=polls(500, us))[0]
    data = loom.pop(thread, n, max_polls=polls(1000, us)) if n else []
    assert all(0 <= b <= 0xFF for b in data)
    return status, list(data)


def assert_tx_timing(frame, us=US):
    assert P.check_tx(frame, us) == [], P.check_tx(frame, us)


# ------------------------------------------------------------ transmit
def test_pwm_tx_gets_ifr(backend):
    """The chip sends the OBD-II request 61 6A F1 01 00 to a model ECU that
    acknowledges frames to 6A with its address 10: the bus carries exactly
    those bytes and the CRC the model computes, then the IFR byte 10; every
    pulse and bit time the chip sent (SOF's active part and length, each
    bit's pulse by its value, each bit's rise-to-rise time) is inside the
    transmit windows, and BUS- is BUS+'s complement on every cycle. The
    report is our own frame, no arbitration lost, F_IFR and the byte 10."""
    ecu = P.PwmNode(US, target=0x6A, ifr_byte=ECU_ADDR)
    bench, loom, bus = setup(backend, nodes=[ecu])
    send(loom, 0, OBD_REQ)
    assert report(loom, 0) == (F_IFR, [ECU_ADDR])
    fs = bus.frames()
    assert len(fs) == 1
    f = fs[0]
    assert f.data == P.with_crc(OBD_REQ) and f.crc_ok()
    assert f.ifr == [ECU_ADDR] and len(ecu.answered) == 1
    assert_tx_timing(f)
    assert len(f.pulses) == 1 + 8 * len(f.data) + 8
    assert bus.not_complement == []
    assert loom.badop() == 0


@model_only("a second clock; the RTL runs every timing at 45.45 MHz")
def test_pwm_tx_at_50mhz(backend):
    """A named extra scenario at 50 MHz (TICK_INT 25, a 0.5 us tick): the
    same request, every pulse and bit time inside the transmit windows and
    within 0.25 us of nominal."""
    us = 50.0
    bench, loom, bus = setup(backend, us=us, tick=(25, 0))
    send(loom, 0, OBD_REQ)
    assert report(loom, 0, us=us) == (0, [])
    f = bus.frames()[0]
    assert f.data == P.with_crc(OBD_REQ)
    assert_tx_timing(f, us)
    for i, (r, fall) in enumerate(f.pulses[1:], 1):
        act = (fall - r) / us
        nom = 8.0 if act <= P.RX_ONE_MAX else 16.0
        assert abs(act - nom) <= 0.25, (i, act)
        if i + 1 < len(f.pulses):
            assert abs((f.pulses[i + 1][0] - r) / us - 24.0) <= 0.25


# ------------------------------------------------------------ receive
def test_pwm_rx_good_and_bad_crc(backend):
    """The chip as a tester (acknowledges frames to 6B with F1). A model ECU
    sends 41 6B 10 41 00 BE 3F B8 10 and its CRC: the chip reports a
    received frame of 10 bytes with no error and answers with the IFR byte
    F1, its first rise 48 us after the last data bit's, inside the
    windows. Then the same frame with the CRC byte off by one bit: the chip
    reports F_CRC, the bytes as they came, and sends no IFR."""
    ecu = P.PwmNode(US)
    good = P.with_crc(ECU_RSP)
    bad = list(good)
    bad[-1] ^= 0x01
    bench, loom, bus = setup(backend, nodes=[ecu], cfg={0: TESTER})
    ecu.send(P.frame_pulses(good))
    st, data = report(loom, 0)
    assert st == F_RX | F_SENT | (len(good) << 8), hex(st)
    assert data == good
    ecu.send(P.frame_pulses(bad))
    st, data = report(loom, 0)
    assert st == F_RX | F_CRC | (len(bad) << 8), hex(st)
    assert data == bad
    fs = bus.frames()
    assert [f.data for f in fs] == [good, bad]
    assert fs[0].ifr == [0xF1] and fs[1].ifr == []
    assert_tx_timing(fs[0])             # the IFR gap and the chip's IFR bits
    assert bus.not_complement == []


EDGES = {   # microseconds: (a 1's pulse, a 0's, SOF active, bit period)
    "low": (7.0, 13.0, 30.0, 23.0),     # avrobdii accepts 7..19.5, 1 <= 12
    "high": (11.0, 19.0, 33.0, 25.0),   # and a SOF of 30..33 us
}


@model_only("the RTL receives nominal frames in test_pwm_rx_good_and_bad_crc")
@pytest.mark.parametrize("edge", ["low", "high"])
def test_pwm_rx_window_edges(backend, edge):
    """A model frame whose every pulse sits at one end of avrobdii's receive
    windows (and the bit period at an end of the transmit window): the
    chip receives it intact. Its samples are at 5, 12 and 20 us after each
    rise, a tick (0.5 us) or so late."""
    one, zero, sof, bit = EDGES[edge]
    ecu = P.PwmNode(US)
    frame = P.with_crc(OBD_REQ)
    bench, loom, bus = setup(backend, nodes=[ecu])
    ecu.send(P.frame_pulses(frame, sof=(sof, 48.0), one=one, zero=zero, bit=bit))
    st, data = report(loom, 0)
    assert st == F_RX | (len(frame) << 8), hex(st)
    assert data == frame


@model_only("the address test of the IFR path; the RTL runs the answer itself")
def test_pwm_no_ifr_for_others(backend):
    """The tester chip and a frame to 6C, and one to 6B with K = 1: no IFR
    on the bus, both reported without F_SENT."""
    ecu = P.PwmNode(US)
    bench, loom, bus = setup(backend, nodes=[ecu], cfg={0: TESTER})
    for d in ([0x41, 0x6C, 0x10, 0x41, 0x00], [0x41 | 0x08, 0x6B, 0x10, 0x41, 0x00]):
        ecu.send(P.frame_pulses(P.with_crc(d)))
        st, got = report(loom, 0)
        assert st == F_RX | (6 << 8) and got == P.with_crc(d), hex(st)
    assert all(f.ifr_at is None for f in bus.frames())


@model_only("an error case; the bit sampling is that of the RTL bodies")
def test_pwm_bad_pulse(backend):
    """A frame whose fourth bit is a 22 us pulse, longer than any bit: the
    chip reports F_SYM and waits for EOF."""
    ecu = P.PwmNode(US)
    plist = P.frame_pulses(P.with_crc(OBD_REQ))
    plist[4] = (22.0, 24.0)
    bench, loom, bus = setup(backend, nodes=[ecu])
    ecu.send(plist)
    st, data = report(loom, 0)
    assert st & (F_RX | F_SYM) == F_RX | F_SYM, hex(st)


# ------------------------------------------------------------ arbitration
@model_only("the RTL runs arbitration between two chip nodes")
def test_pwm_lost_to_model(backend):
    """A model node joins the chip's SOF with the lower header 41 6B 10:
    the first difference is the third bit (the chip's 1 against its 0), so
    the chip loses there, having sent SOF and three pulses; the bus carries
    the model's frame intact, then the chip's retry once the bus has been
    passive again, inside the windows; the report says one loss."""
    node = P.PwmNode(US)
    win = P.with_crc([0x41, 0x6B, 0x10, 0x41, 0x00])
    bench, loom, bus = setup(backend, nodes=[node])
    node.send(P.frame_pulses(win), join=True)
    send(loom, 0, OBD_REQ)
    assert report(loom, 0) == (1 << 8, [])
    fs = bus.frames()
    assert [f.data for f in fs] == [win, P.with_crc(OBD_REQ)]
    assert_tx_timing(fs[1])
    assert fs[1].start - fs[0].pulses[-1][0] >= P.IFS_US * US
    mine = [v for c, v in bus.edges_of("OUT0") if c < fs[0].pulses[-1][0]]
    assert mine == [1, 0] * 4, mine     # SOF and bits 1 to 3 only


def test_pwm_two_nodes_arbitrate(backend):
    """Thread 0 (OUT0/OUT1) and thread 2 (OUT2/OUT3) start frames together;
    thread 2's header 41 is lower than thread 0's 61, and the first
    difference is the third bit (0 against 1). One node joins the other's
    SOF; thread 0 loses at the third bit and stops driving; the bus
    carries thread 2's frame intact, then thread 0's retry after the bus
    has been idle again, both inside the windows (the first with both
    nodes driving the SOF and first bits). Reports: thread 2 no loss,
    thread 0 one loss (12:8 = 1)."""
    bench, loom, bus = setup(backend, threads=(0, 2))
    loom.halt([0, 2])                   # queue both, then start together
    a, b = [0x61, 0x6A, 0xF1], [0x41, 0x6B, 0x10]   # 4 words: INQ holds them
    send(loom, 0, a)
    send(loom, 2, b)
    loom.run([0, 2])
    assert report(loom, 2) == (0, [])
    assert report(loom, 0) == (1 << 8, [])
    fs = bus.frames()
    assert [f.data for f in fs] == [P.with_crc(b), P.with_crc(a)]
    for f in fs:
        assert_tx_timing(f)
    assert fs[1].start - fs[0].pulses[-1][0] >= P.IFS_US * US
    lost = [v for c, v in bus.edges_of("OUT0") if c < fs[0].pulses[-1][0]]
    assert lost == [1, 0] * 4, lost     # SOF and bits 1 to 3 only
    assert bus.not_complement == []
