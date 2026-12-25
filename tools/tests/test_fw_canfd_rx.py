"""L3 for the CAN FD receiver, on the model and the RTL.

``firmware/canfd_rx.loom`` (thread 0; RX = IN0, ACK = OUT0) receives one
CAN FD base-format data frame with bit-rate switching at a time, checks its
CRC-17, its fixed stuff bits and its CRC delimiter, drives the ACK slot
dominant only for a good frame and reports the frame on OUTQ[0]. The
transmitter is the shipped reference model ``tools.protomodels.canfd.Frame``
(Bosch "CAN with Flexible Data-Rate Specification" 1.0, 2012, non-ISO),
played onto IN0 by a bus model below; canfd_tx cannot run beside the
receiver (both need most of the memory). The bus is the wired AND of the
transmitter and the receiver's ACK pin, as a transceiver pair makes it.

Expected values come from the specification through the model's cited rules
(DLC table, stuffing, fixed stuff bits, CRC, the BRS and CRC delimiter
lengths of Bosch section 8, the ACK slot after the delimiter) and from
SEMANTICS, never from what the model or the RTL did.

Clock and rates. Every scenario counts clocks of the signed-off 45.45 MHz
clock. The tick is a quarter of the data bit; the nominal bit is 8 ticks.
The transmitter's sample points are NSP 6 of 8 and DSP 3 of 4 ticks. Most
scenarios, and all RTL ones, run at the fastest rate the program proves:
a 21-clock tick, data 84 clocks (541 kbit/s), nominal 168 clocks
(270.5 kbit/s); not scaled. One model scenario runs 500 kbit/s with
250 kbit/s (TICK_INT 22, TICK_FRAC 186: 22.73 clocks).

The ACK is checked against the ACK slot where the specification puts it
after the transmitter's SOF edge: dominant at the transmitter's ACK sample
point and released before the ACK delimiter's.

The PHY-GL-SDF candidate is ``test_canfd_rx_eight_bytes_acked``.
"""

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import canfd as C
from tools.protomodels.bench import Model
from tools.tests.fw_backend import model_only

ISA = load()
SRC = REPO / "firmware" / "canfd_rx.loom"
WORDS = 251
TIMING = (8, 6, 4, 3)               # nominal bit, NSP, data bit, DSP, in ticks
TICK = (21, 0)                      # the proved tick: 541 / 270.5 kbit/s
REAL_TICK = (22, 186)               # 22.73 clocks: 500 / 250 kbit/s


class TxBus(Model):
    """The model transmitter on IN0: ``frame.wire()`` with the Bosch
    section 8 bit lengths, started ``lead`` clocks after :meth:`go`;
    recessive before and after. RX = TX AND the receiver's ACK pin. Logs
    the ACK pin's edges ``(cycle, level)`` and the SOF cycle."""

    def __init__(self, rx_pad, ack_pad, frame, tick, flip=None, lead=400):
        self.rx_pad, self.ack_pad = rx_pad, ack_pad
        self.tick, self.lead = tick, lead
        bits = list(frame.wire())
        if flip is not None:
            bits[flip] ^= 1
        self.bits = bits
        self.ends = []
        t = 0.0
        for d in frame.durations(*TIMING):
            t += d * tick
            self.ends.append(t)
        self.sof = None
        self.armed = False
        self.ack = 1
        self.edges = []

    def go(self):
        self.armed = True

    def level(self, cycle):
        if self.sof is None or cycle < self.sof:
            return 1
        t = cycle - self.sof
        for b, e in zip(self.bits, self.ends):
            if t < e:
                return b
        return 1

    def drive(self, drive, cycle):
        drive.set(self.rx_pad, self.level(cycle) & self.ack)

    def observe(self, lines):
        if self.armed and self.sof is None:
            self.sof = lines.cycle + self.lead
        a = lines.get(self.ack_pad)
        if a != self.ack:
            if self.armed:                 # OUT0 resets low; count once armed
                self.edges.append((lines.cycle, a))
            self.ack = a


def bench_for(backend):
    if backend.name == "model":
        return backend.bench(features=("FIFO", "BE", "BEENC", "DMEM"),
                             imem_words=512)
    return backend.bench()


def receive(backend, frame, tick=TICK, flip=None):
    """Load and start the receiver, send ``frame``; returns (words, bus)."""
    ticks = tick[0] + tick[1] / 256.0
    bench = bench_for(backend)
    bus = bench.add(TxBus(bench.pad("IN0"), bench.pad("OUT0"), frame,
                          ticks, flip))
    loom = backend.loom(bench, isa=ISA)
    loom.load(assemble_file(SRC, isa=ISA, strict=True))
    loom.write_csr(0, "TICK_INT", tick[0])
    loom.write_csr(0, "TICK_FRAC", tick[1])
    loom.run(0)
    bench.step(200)
    bus.go()
    words = loom.pop(0, 3 + len(frame.data), max_polls=6000)
    bench.step(64)
    return words, bus, ticks


def check_ack(frame, bus, ticks):
    """The ACK slot: it starts after the CRC delimiter (Bosch 3.1.1, 8);
    the receiver's dominant must cover the transmitter's ACK sample point
    (NSP into the slot) and end before the ACK delimiter's sample point.
    Returns (fall, rise) in clocks relative to the slot's start."""
    nbt, nsp = TIMING[0], TIMING[1]
    start = bus.sof + bus.ends[frame.delim]
    assert [lv for _, lv in bus.edges] == [0, 1], bus.edges
    fall, rise = bus.edges[0][0] - start, bus.edges[1][0] - start
    assert fall < nsp * ticks and rise > nsp * ticks
    assert rise < (nbt + nsp) * ticks
    assert fall > -(nbt * ticks)          # after the delimiter began
    return fall, rise


def check_report(words, frame, status):
    assert words[0] == status, hex(words[0])
    assert words[1] == (frame.ident << 5) | 0b00101   # r1 0, IDE 0, EDL 1, r0 0, BRS 1
    assert words[2] == (frame.esi << 4) | frame.dlc
    assert bytes(w for w in words[3:]) == frame.data


def test_canfd_rx_assembles_strict_with_no_diagnostic():
    """L2-DEADLINE: clean under --strict, every pair proved at the 21-clock
    tick, nothing unbounded on a timed path, thread 0 only, 251 words
    (code 0x000..0x0EA, DLC table 0x180..0x18F)."""
    prog = assemble_file(SRC, isa=ISA, strict=True)
    assert prog.diagnostics == [] and list(prog.threads) == [0]
    rep = prog.deadlines[0]
    assert not rep.infeasible and not rep.unbounded
    assert rep.period == 21 and rep.pairs and rep.worst_slack >= 0
    assert len(prog.words) == WORDS and max(prog.words) == 0x18F


def test_canfd_rx_eight_bytes_acked(backend):
    """8 bytes, CRC-17: acknowledged, reported, the ACK in the ACK slot."""
    f = C.Frame(0x123, bytes([0x11, 0x22, 0x33, 0x44, 0x55, 0x66, 0x77, 0x88]))
    words, bus, ticks = receive(backend, f)
    check_report(words, f, 1)
    check_ack(f, bus, ticks)


def test_canfd_rx_zero_bytes_acked(backend):
    """DLC 0: the first fixed stuff bit follows d0 at once."""
    f = C.Frame(0x7F0, b"", esi=1)
    words, bus, ticks = receive(backend, f)
    check_report(words, f, 1)
    check_ack(f, bus, ticks)


def test_canfd_rx_sixteen_bytes_acked(backend):
    """16 bytes (DLC 10), the largest CRC-17 frame, with stuff bits in the
    data field (runs of 0x00 and 0xFF)."""
    f = C.Frame(0x000, bytes([0, 0, 0xFF, 0xFF] + list(range(12))))
    assert f.stuff                                 # dynamic stuff bits present
    words, bus, ticks = receive(backend, f)
    check_report(words, f, 1)
    check_ack(f, bus, ticks)


def test_canfd_rx_corrupted_data_bit_no_ack(backend):
    """One data bit inverted on the wire: no ACK, an error reported."""
    f = C.Frame(0x2A5, bytes([0xA5, 0x5A, 0x3C, 0xC3]))
    flip = f.brs + 1 + 5 + 9                       # inside the second byte
    words, bus, ticks = receive(backend, f, flip=flip)
    assert words[0] & 1 == 0 and words[0] & 0x1E, hex(words[0])
    assert bus.edges == []


@model_only("a 20-byte frame; the CRC-21 path is a status bit only")
def test_canfd_rx_crc21_frame_not_checked(backend):
    """20 bytes (DLC 11, CRC-21): bytes reported, CRC not checked (bit 5),
    no ACK."""
    f = C.Frame(0x155, bytes(range(20)))
    words, bus, ticks = receive(backend, f)
    assert words[0] & 0x21 == 0x20, hex(words[0])
    assert words[2] == f.dlc and bytes(words[3:]) == f.data
    assert bus.edges == []


@model_only("the 500/250 kbit/s pair; the RTL runs the proved 21-clock tick")
def test_canfd_rx_real_rate_500k_acked(backend):
    """500 kbit/s data, 250 kbit/s nominal, 12 bytes: acked in the slot."""
    f = C.Frame(0x3C3, bytes(range(0x40, 0x4C)))
    words, bus, ticks = receive(backend, f, tick=REAL_TICK)
    check_report(words, f, 1)
    check_ack(f, bus, ticks)
