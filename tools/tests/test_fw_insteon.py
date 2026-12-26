"""L3 for the INSTEON programs, on the model and the RTL.

``firmware/insteon_tx.loom`` (thread 0, spilling into thread 1's quarter;
ZC = IN0, TX = OUT0) sends INSTEON powerline messages as a BPSK carrier
at the zero crossings; ``firmware/insteon_rx.loom`` (thread 2; RX = IN2)
receives them from a demodulator's bit output. The references are
``tools.protomodels.insteon``, written from "INSTEON: The Details" ([DET]
there) and, for the CRC function only, from an RF reverse-engineering
note ([SHP] there).

Time scale. At 45.45 MHz the programs' tick (a sixth of a 131.65 kHz
carrier period) is 57.54 clocks and a 60 Hz half-cycle 378,750 clocks; a
Standard message is 7 to 8 half-cycles, about 3 M clocks, far past the RTL
budget. The RTL scenarios therefore run a scaled line: an integer tick of
TICK clocks and a half-cycle of HALF ticks (60 Hz) instead of 6582. The
packet keeps its real shape in ticks (60 a bit, 1440 a packet, starting
632 ticks before the crossing, [DET] p.34), so every check there is in
ticks and comes from [DET]. The real rate (tick 57 + 138/256, 60 Hz) runs on
the model only, with carrier frequency, bit time, packet length and the
800 us lead checked in microseconds.

The PHY-GL-SDF candidate is ``test_insteon_tx_first_packet_at_the_crossing``.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import insteon as I
from tools.protomodels.x10 import EdgeLog, Mains
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
TX_SRC = FIRMWARE / "insteon_tx.loom"
RX_SRC = FIRMWARE / "insteon_rx.loom"
CLOCK = 45.45e6
IMEM = 512

TICK = 18                           # scaled TX tick, clocks (.tick is 17)
HALF = 1600                         # scaled 60 Hz half-cycle, ticks
HALF_50 = 1920                      # the same scaled for 50 Hz
LEAD = I.LEAD_TICKS                 # 632
STD = I.message(0x1A2B3C, 0x0D0E0F, I.flags(0, False, 3, 3), 0x11, 0xFF)
STD2 = I.message(0x123456, 0x654321, I.flags(0, False, 2, 3), 0x13, 0x00)
EXT = I.message(0x0A0B0C, 0x102030, I.flags(0, True, 3, 3), 0x2E, 0x00,
                list(range(1, 15)))


def bench_for(backend):
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD", "DMEM"), imem_words=IMEM)
    return backend.bench()


def words_of(msg):
    """The host's words for one message: two bytes each, high byte first,
    the CRC left out (its byte is sent as 0 and replaced by the program)."""
    b = list(msg[:-1]) + [0]
    return [b[i] << 8 | b[i + 1] for i in range(0, len(b), 2)]


def ack_of(msg):
    return len(I.packets(msg)) << 8 | msg[-1]


def start_tx(backend, half=HALF, tick=TICK, frac=0, extra=()):
    bench = bench_for(backend)
    mains = bench.add(Mains(["IN0"], half * (tick + frac / 256.0), first=200))
    log = bench.add(EdgeLog("OUT0"))
    for m in extra:
        bench.add(m)
    loom = backend.loom(bench, isa=ISA)
    loom.load(assemble_file(TX_SRC, isa=ISA, strict=True))
    loom.write_csr(0, "TICK_INT", tick)
    if frac:
        loom.write_csr(0, "TICK_FRAC", frac)
    return bench, mains, log, loom


def tx_packets(log, tick):
    """The packets on the line: ``(start cycle, edges relative to it)``."""
    out = []
    for p in I.split_packets(log.edges, 10 * tick):
        t0 = p[0][0]
        out.append((t0, [(c - t0, v) for c, v in p]))
    return out


def check_packet(rel_edges, bits, tick):
    """Every carrier edge where [DET] p.33 and the gradual phase change put
    it, exact to the clock (staged edges land on ticks)."""
    assert rel_edges == [(t * tick, v) for t, v in I.packet_edges(bits)]
    assert I.demodulate(rel_edges, tick) == bits


def check_positions(starts, zc, tick, lead=LEAD):
    """Packet k begins ``lead`` ticks before crossing k and the crossings
    are consecutive: one packet each zero crossing ([DET] p.34). The program
    counts from the NOW it read on seeing the crossing, which is up to one
    tick early (NOW is the tick count) and up to 12 clocks late (synchroniser
    and slot grid), so a start lands within one tick of its ideal."""
    first = min(i for i, e in enumerate(zc) if e > starts[0])
    for k, s in enumerate(starts):
        late = s - (zc[first + k] - lead * tick)
        assert -tick <= late <= 12, (k, late)
    return first


def test_insteon_tx_assembles_strict_with_no_diagnostic():
    """L2-DEADLINE: TX clean under --strict, every pair proved at its .tick
    of 17 clocks with 5 clocks of slack (every staged edge exact), nothing
    unbounded, no ``.bounded``; 180 words, spilling into thread 1's quarter."""
    tx = assemble_file(TX_SRC, isa=ISA, strict=True)
    assert tx.diagnostics == [] and list(tx.threads) == [0]
    rep = tx.deadlines[0]
    assert rep.period == 17 and rep.pairs and not rep.infeasible
    assert not rep.unbounded and rep.worst_slack >= 5
    assert len(tx.words) == 180 and all(0 <= a < 0xB4 for a in tx.words)


def test_insteon_tx_first_packet_at_the_crossing(backend):
    """The Start Packet of a Standard message: 24 bits, 10 carrier cycles
    a bit, every edge on its tick (phase flips as 1.5 cycles at 1.5 times
    the carrier), starting 632 ticks before the second crossing after the
    host's words arrive."""
    bench, mains, log, loom = start_tx(backend)
    loom.run(0)
    loom.push(0, words_of(STD))
    assert bench.run_until(lambda: len(log.edges) > 400 and
                           bench.cycle - log.edges[-1][0] > 20 * TICK,
                           8 * HALF * TICK, every=500)
    pk = tx_packets(log, TICK)
    check_packet(pk[0][1], I.packets(STD)[0], TICK)
    check_positions([pk[0][0]], mains.edges, TICK)


def send(backend, msgs, half=HALF, tick=TICK, frac=0, extra=()):
    """Run the TX with ``msgs`` queued; return its packets, the crossings,
    the host acknowledgements and the loom."""
    bench, mains, log, loom = start_tx(backend, half, tick, frac, extra)
    loom.run(0)
    acks = []
    for m in msgs:
        loom.push(0, words_of(m))
    n = sum(len(I.packets(m)) for m in msgs)
    p = tick + frac / 256.0
    assert bench.run_until(lambda: len(I.split_packets(log.edges, 10 * p)) >= n
                           and bench.cycle - log.edges[-1][0] > 20 * p,
                           int((n + 4 * len(msgs) + 4) * half * p), every=500)
    acks = loom.pop(0, len(msgs))
    return tx_packets(log, p), mains, acks, loom


def check_message(pk, msg, zc, tick):
    ref = I.packets(msg)
    assert len(pk) == len(ref)
    for (t0, rel), bits in zip(pk, ref):
        check_packet(rel, bits, tick)
    return check_positions([t0 for t0, _ in pk], zc, tick)


@model_only("the loopback runs the same five packets on the RTL, edge for edge")
def test_insteon_tx_standard_message_bit_for_bit(backend):
    """A Standard message: five packets (Start, then four Body), each bit
    for bit and edge for edge, one at each of five consecutive crossings,
    each 632 ticks before its crossing; the host gets packets << 8 | CRC."""
    pk, mains, acks, _ = send(backend, [STD])
    check_message(pk, STD, mains.edges, TICK)
    assert acks == [ack_of(STD)]
    assert I.depacketize([I.demodulate(r, TICK) for _, r in pk]) == ("ok", STD)


@model_only("eleven packets and a second message: the Standard case runs on the RTL")
def test_insteon_tx_extended_then_standard_keep_the_timeslot(backend):
    """An Extended message (11 packets, 24 bytes) and then a Standard one:
    the second message's first packet is 13 crossings after the first's
    ([DET] p.35-36: two more crossings after an Extended message)."""
    pk, mains, acks, _ = send(backend, [EXT, STD2])
    a = check_message(pk[:11], EXT, mains.edges, TICK)
    b = check_message(pk[11:], STD2, mains.edges, TICK)
    assert b - a == 13 and acks == [ack_of(EXT), ack_of(STD2)]


@model_only("two messages: one runs on the RTL")
def test_insteon_tx_two_standard_messages_six_crossings_apart(backend):
    """Back to back Standard messages: a timeslot of 6 crossings ([DET]
    p.35: one more crossing after the five packets)."""
    pk, mains, acks, _ = send(backend, [STD, STD2])
    a = check_message(pk[:5], STD, mains.edges, TICK)
    b = check_message(pk[5:], STD2, mains.edges, TICK)
    assert b - a == 6 and acks == [ack_of(STD), ack_of(STD2)]


@model_only("50 Hz: the 60 Hz scaled case runs on the RTL")
def test_insteon_tx_at_50_hz_scaled(backend):
    """The same message on a 50 Hz line (a half-cycle 1.2 times as long):
    the program measures the half-cycle, so the packets still start 632
    ticks before each crossing. [DET] describes 60 Hz only; this is the
    program's choice for 50 Hz."""
    pk, mains, acks, _ = send(backend, [STD2], half=HALF_50)
    check_message(pk, STD2, mains.edges, TICK)


@model_only("the real rate: about 3 M clocks")
@pytest.mark.parametrize("hz", [60, 50])
def test_insteon_tx_real_rate(backend, hz):
    """At 45.45 MHz with the real tick (57 + 138/256 clocks) on a 60 Hz or
    50 Hz line: carrier 131.65 kHz, a bit 75.96 us, a packet 1.823 ms
    ([DET] p.33-34), starting 800 us before each crossing and ending
    about 1023 us after it. The half-cycle is measured once, in whole ticks
    (6582.4 at 60 Hz), so packet k may be off by up to k + 1 ticks (1.27 us
    each): the window below."""
    tick = I.tick_clocks(CLOCK)
    frac = int(round((tick - 57) * 256))
    half = CLOCK / (2 * hz) / (57 + frac / 256.0)
    pk, mains, acks, _ = send(backend, [STD], half=half, tick=57, frac=frac)
    p = 57 + frac / 256.0
    us = 1e6 / CLOCK
    assert len(pk) == 5 and acks == [ack_of(STD)]
    first = min(i for i, e in enumerate(mains.edges) if e > pk[0][0])
    for k, (t0, rel) in enumerate(pk):
        assert I.demodulate(rel, p) == I.packets(STD)[k]
        rises = [c for c, v in rel if v]
        steady = [b - a for a, b in zip(rises, rises[1:]) if abs(b - a - 6 * p) < 2]
        f = 1e6 / (sum(steady) / len(steady) * us)
        assert abs(f - I.CARRIER_HZ) < 0.001 * I.CARRIER_HZ
        # a packet ending in phase one ends low with no edge, 3 ticks on
        end = rel[-1][0] + (3 * p if I.packets(STD)[k][-1] else 0)
        assert abs(end * us - 1823.0) < 1.0
        zc = mains.edges[first + k]
        assert abs((zc - t0) * us - 800.0) <= (k + 1) * p * us + 0.3
        assert abs((t0 + end - zc) * us - 1023.0) <= (k + 1) * p * us + 1.0


# --------------------------------------------------------------- receiver
BIT = I.TICKS_PER_BIT * TICK        # scaled bit, clocks
RX_TICK = BIT // 8                  # RX samples in eighths of a bit
GOOD = 0x8000


def rx_expect(msg):
    """The receiver's report: every byte, then 0x8000 | (computed CRC xor
    received CRC): 0x8000 when the CRC matches."""
    return list(msg) + [GOOD | (I.crc(msg[:-1]) ^ msg[-1])]


def start_rx(backend, bench=None):
    bench = bench or bench_for(backend)
    sender = bench.add(I.BitSender("IN2", BIT))
    loom = backend.loom(bench, isa=ISA)
    loom.load(assemble_file(RX_SRC, isa=ISA, strict=True))
    loom.write_csr(2, "TICK_INT", RX_TICK)
    loom.run(2)
    return bench, sender, loom


def rx_send(backend, pkts, n, spacing=1500):
    """Packets from a reference demodulator output, ``spacing`` ticks apart
    (the receiver does not use the crossings); pop ``n`` reports."""
    bench, sender, loom = start_rx(backend)
    t0 = bench.cycle + 2000
    sender.sched += [(t0 + k * spacing * TICK, p) for k, p in enumerate(pkts)]
    got = loom.pop(2, n)
    end = t0 + len(pkts) * spacing * TICK
    bench.run_until(lambda: bench.cycle > end, end + 10, every=1000)
    return got, loom.pop_available(2)


def corrupt(msg, byte, bit):
    bad = list(msg)
    bad[byte] ^= 1 << bit
    return bad


def test_insteon_rx_assembles_strict_with_no_diagnostic():
    """L2-DEADLINE: RX clean under --strict, every pair proved at its
    .tick of 20 clocks; its three PUSHes are each guarded by a WAITB."""
    rx = assemble_file(RX_SRC, isa=ISA, strict=True)
    assert rx.diagnostics == [] and list(rx.threads) == [2]
    rep = rx.deadlines[2]
    assert rep.period == 20 and rep.pairs and not rep.infeasible
    assert not rep.unbounded
    assert len(rx.words) == 94 and all(256 <= a < 384 for a in rx.words)


@model_only("the loopback runs a Standard message through the RX on the RTL")
def test_insteon_rx_standard_message(backend):
    """Five packets of a Standard message: ten bytes, then status 0x8000."""
    got, rest = rx_send(backend, I.packets(STD), 11)
    assert got == rx_expect(STD) and rest == []


def test_insteon_rx_reports_a_crc_error(backend):
    """Cmd 2 with one bit flipped and the old CRC kept: the ten bytes as
    received, then 0x8000 | the syndrome (nonzero)."""
    bad = corrupt(STD, 8, 3)
    got, rest = rx_send(backend, I.packets(bad), 11)
    assert got == rx_expect(bad) and got[-1] != GOOD and rest == []
    assert I.depacketize(I.packets(bad))[0] == "crc"


@model_only("eleven packets: the Standard cases run on the RTL")
def test_insteon_rx_extended_message(backend):
    """An Extended message: the flags byte's bit 4 makes it 24 bytes over
    11 packets ([DET] p.17-18, p.30-31)."""
    got, rest = rx_send(backend, I.packets(EXT), 25)
    assert got == rx_expect(EXT) and rest == []


@model_only("error path: the CRC error runs on the RTL")
def test_insteon_rx_rejects_a_bad_start_code(backend):
    """A Start Packet whose start code reads 1011: status 0x8200 (no bytes);
    then a good message is received in full."""
    pk = I.packets(STD)
    first = list(pk[0])
    first[10] = 1
    got, rest = rx_send(backend, [first] + pk, 12)
    assert got == [0x8200] + rx_expect(STD) and rest == []


# -------------------------------------------------------------- together
def loopback(backend, msgs, half=HALF):
    """insteon_tx on thread 0 and insteon_rx on thread 2: the TX carrier
    (OUT0) through a reference BPSK demodulator to the RX bit input (IN2)."""
    demod = I.Demod("OUT0", "IN2", TICK)
    bench, mains, log, loom = start_tx(backend, half, extra=[demod])
    loom.load(assemble_file(RX_SRC, isa=ISA, strict=True))
    loom.write_csr(2, "TICK_INT", RX_TICK)
    loom.run([0, 2])
    got = []
    for m in msgs:                  # the host drains RX before the next push
        loom.push(0, words_of(m))
        got += loom.pop(2, len(m) + 1)
    acks = loom.pop(0, len(msgs))
    return got, acks, tx_packets(log, TICK), mains, loom


def test_insteon_tx_and_rx_together(backend):
    """A Standard message from thread 0 to thread 2 over the carrier: the
    five packets on the line edge for edge and each 632 ticks before its
    crossing; the receiver reports the ten bytes and status 0x8000; the
    transmitter acknowledges with packets << 8 | CRC."""
    got, acks, pk, mains, loom = loopback(backend, [STD])
    check_message(pk, STD, mains.edges, TICK)
    assert got == rx_expect(STD) and acks == [ack_of(STD)]
    assert loom.pop_available(2) == []


@model_only("an Extended message and a second message: the Standard case runs on the RTL")
def test_insteon_tx_and_rx_together_extended_then_standard(backend):
    """An Extended message, then a Standard one, at 50 Hz (scaled): both
    received in full with good CRCs."""
    got, acks, pk, mains, _ = loopback(backend, [EXT, STD2], half=HALF_50)
    assert got == rx_expect(EXT) + rx_expect(STD2)
    assert acks == [ack_of(EXT), ack_of(STD2)]


@model_only("the real rate: about 2 M clocks")
def test_insteon_rx_real_rate(backend):
    """At 45.45 MHz with the real RX tick (431 + 139/256 clocks, an eighth
    of a 75.96 us bit, [DET] p.34) from a demodulator output at the real bit
    time, packets one 60 Hz half-cycle (8.333 ms) apart."""
    bench = bench_for(backend)
    bit = CLOCK * I.CYCLES_PER_BIT / I.CARRIER_HZ
    sender = bench.add(I.BitSender("IN2", bit))
    loom = backend.loom(bench, isa=ISA)
    loom.load(assemble_file(RX_SRC, isa=ISA, strict=True))
    loom.write_csr(2, "TICK_INT", 431)
    loom.write_csr(2, "TICK_FRAC", 139)
    loom.run(2)
    t0, half = bench.cycle + 2000, CLOCK / 120
    sender.sched += [(int(t0 + k * half), p) for k, p in enumerate(I.packets(STD2))]
    assert loom.pop(2, 11) == rx_expect(STD2)
