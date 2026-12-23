"""L3-SRXL2 on the model and the RTL: firmware/srxl2_device.loom (a
Spektrum SRXL2 bus device in the flight-controller role) and
srxl2_master.loom (the receiver side, the bus master).

SRXL2: one half-duplex wire, UART 8N1 at 115200 baud, idle high, held by
pull-ups while no one drives it. Packets are 0xA6, the type, the whole
length, the payload and a CRC-16/XMODEM, high byte first.
``tools.protomodels.srxl2`` is the reference model (CRC, packets, a wire
decoder, a bus master, a bus device), written from Spektrum's specification (Rev K) and
reference code, which its docstring cites by section and line. Expected
values come from those sources through the model, from the programs'
header (the INQ words, the status words, the data-memory layout, the
answer delay) and from SEMANTICS (slots of 4 clocks, the two-flop input
synchroniser, the tick restart on a TICK_INT write), never from what the
model or the RTL did.

Clocks. Every scenario runs at the chip's signed-off clock, 45.45 MHz
(22 ns), and the real rate, 115200 baud: a bit is 394.57 clocks. The
programs' tick is half a bit (TICK_INT 197, TICK_FRAC 73); their deadline
pairs are proved for ticks of 190 clocks or more.

The bench has a pull-up on BIDIR0 (the specification's weak pull-ups,
section 5); every model and program drives push-pull while it sends and
lets go after its last stop bit. The two programs need 370 + 40 and
337 + 40 words, so they cannot share an image: each runs against a model
of the other.

The RTL runs three scenarios: a handshake addressed to the device and
its answer (every edge measured); a control packet with a bad CRC
(ignored, counted) followed by a good one that asks for telemetry (the
answer measured, the channels read back); and the master's handshake, the
model device's answer and the broadcast. The rest run on the model.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import srxl2
from tools.protomodels.srxl2 import SrxlMaster
from tools.tests.fw_backend import model_only

ISA = load()
IMEM = 512
FW = REPO / "firmware"
DEVICE = assemble_file(FW / "srxl2_device.loom", isa=ISA, imem_words=IMEM, strict=True)

CLOCK = 1e9 / 22                # 45.45 MHz, the signed-off clock
BIT = CLOCK / srxl2.BAUD        # 394.57 clocks
D_TICK = (197, 73)              # srxl2_device: half a bit (header)
ME = 0x31                       # a flight controller with unit ID 1
UID = 0x4C4F4F4D                # the header's UID
TPK, HPK = 0x180, 0x194         # data memory (header)
BUF = HPK + 12
CH = BUF + 40
INFO = CH + 32                  # FLOSS, MASKLO, MASKHI, BADC
# Edge placement (SEMANTICS 2 and 4): an OUT lands 0 to 3 clocks after its
# tick's slot grid point, a fractional tick sits within a clock of the
# ideal grid either way: measured against the grid that starts at the
# first start edge (itself 0 to 3 clocks late), two edges differ by at
# most 3 + 1 + 1 clocks.
EDGE = 5
# The answer delay (header: the first start edge 1.5 bits after the end
# of the master's last stop bit), plus what SEMANTICS adds: the master's
# last start edge reaches the thread through the two-flop synchroniser
# and a WAITP (up to 2 + 4 clocks), the TICK_INT write commits 4 + 2
# clocks later (the restart up to 12 clocks after the edge); each answer
# edge is the OUT in the slot after its WAITD, which completes 0 to 3
# clocks after its tick, and lands on the pad 2 clocks after its X cycle
# (6 to 9 clocks after the tick); plus a clock for the fractional tick:
# at most 22 clocks late, allowed 23.
DELAY_LATE = 23


def features(backend, **kwargs):
    """FIFOs, the bit engine and LD/ST with the 512-word memory on the
    model; the RTL has all of them. A pull-up on BIDIR0."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "BE", "BEENC", "DMEM"),
                             imem_words=IMEM, pullups=1, **kwargs)
    return backend.bench(pullups=1, **kwargs)


def boot(backend, ident=ME, bit=BIT, telem=None):
    """srxl2_device on thread 0 with a model master on BIDIR0."""
    bench = features(backend)
    master = bench.add(SrxlMaster("BIDIR0", bit))
    loom = backend.loom(bench, isa=ISA)
    loom.load(DEVICE.words)
    loom.write_csr(0, "TICK_INT", D_TICK[0])
    loom.write_csr(0, "TICK_FRAC", D_TICK[1])
    loom.run([0], exclusive=True)
    loom.push(0, [ident] + [(k << 8) | b for k, b in enumerate(telem or [])])
    bench.step(int(4 * BIT))
    return bench, loom, master


def exchange(bench, master, pkt, n):
    """Send ``pkt``; run until ``n`` answer bytes have come or the time
    they would take has passed, then two bits more."""
    end = master.send(pkt)
    budget = int(end - bench.cycle + (10 * n + 4) * BIT)
    if n:
        bench.run_until(lambda: len(master.answer_bytes()) >= n, budget, every=200)
    else:
        bench.step(budget)
    bench.step(int(2 * BIT))
    return end


def check_answer(bench, master, end, expect):
    """The answer is ``expect``, framed, back to back on one bit grid
    (every edge within EDGE of it), its first start edge 1.5 bits after
    the master's last stop bit (0 to DELAY_LATE clocks late), the wire
    released after it and never driven both ways."""
    wire = master.answer_bytes()
    assert [b.value for b in wire] == expect
    assert all(b.framing_ok for b in wire)
    assert srxl2.check(expect)
    delay = wire[0].start - end
    assert 1.5 * BIT <= delay <= 1.5 * BIT + DELAY_LATE, delay
    for b in wire:
        offs = master.wire.edge_offsets(wire[0], b)
        assert all(abs(o) <= EDGE for o in offs), offs
    assert bench.contentions == []
    assert bench.lines.uio_oe & 1 == 0


def test_srxl2_crc_is_xmodem():
    """The model's CRC against the RevEng catalogue's CRC-16/XMODEM check
    value and residue, and the specification's channel example."""
    assert srxl2.crc16(b"123456789") == 0x31C3
    pkt = srxl2.EXAMPLE_CHANNELS + [0, 0]
    c = srxl2.crc16(srxl2.EXAMPLE_CHANNELS)
    pkt[-2:] = [c >> 8, c & 0xFF]
    assert srxl2.crc16(pkt) == 0 and srxl2.check(pkt)
    rssi, losses, mask, ch = srxl2.parse_channels(srxl2.parse(pkt).payload[2:])
    assert (rssi, losses, mask) == (88, 11, 0x637)
    assert ch == {1: 0x2AA0, 2: 0x8000, 3: 0x8004, 5: 0x7FFC, 6: 0xD554,
                  10: 0x2AA0, 11: 0x2AA0}
    assert pkt == srxl2.channels_packet(0x30, ch, rssi=88, losses=11)


def test_srxl2_handshake_answered(backend):
    """The receiver (0x21) sends a handshake to 0x31; the device answers
    with its own: SrcID 0x31, DestID 0x21, priority 10, 115200 only, info
    0, the UID, every edge on the 115200-baud grid; status 0x1021."""
    bench, loom, master = boot(backend)
    end = exchange(bench, master, srxl2.handshake(0x21, ME, uid=0x12345678), 14)
    check_answer(bench, master, end,
                 srxl2.handshake(ME, 0x21, priority=10, baud=0, info=0, uid=UID))
    assert loom.pop(0, 1) == [0x1021]
    assert loom.badop() == 0


TELEM = list(range(0x10, 0x20))         # 16 telemetry bytes
CHANS = {1: 0x2AA0, 2: 0x8000, 4: 0xD554, 17: 0x1234, 32: 0xFFFC}


def table(loom):
    """CH as {channel: value} for the non-zero entries, and INFO, read
    with the thread halted (IMEM space) while the line is idle, then run
    again: the program is in its idle loop, which re-anchors every tick."""
    loom.halt([0])
    ch = loom.read_imem(CH, 32)
    info = loom.read_imem(INFO, 4)
    loom.run([0])
    return {k + 1: v for k, v in enumerate(ch) if v}, info


def test_srxl2_bad_crc_ignored_then_telemetry(backend):
    """A channel packet asking 0x31 for telemetry with its CRC low byte
    wrong: no answer, nothing taken, BADC 1. The same packet with its
    CRC: the telemetry answer (DestID 0xFF: no handshake yet, 7.6; the
    host's 16 bytes), the five channels (1, 2, 4, 17, 32) in CH, the
    frame losses and the mask in INFO, status 0x3264."""
    bench, loom, master = boot(backend, telem=TELEM)
    good = srxl2.channels_packet(ME, CHANS, rssi=100, losses=7)
    bad = good[:-1] + [good[-1] ^ 0x01]
    exchange(bench, master, bad, 0)
    assert master.answer_bytes() == []
    assert table(loom) == ({}, [0, 0, 0, 1])
    end = exchange(bench, master, good, 22)
    check_answer(bench, master, end, srxl2.telemetry(0xFF, TELEM))
    assert loom.pop(0, 1) == [0x3264]
    assert table(loom) == (CHANS, [7, 0x000B, 0x8001, 1])
    assert loom.badop() == 0


@model_only("the specification's example; the RTL scenarios cover both packet kinds")
def test_srxl2_spec_example_after_handshake(backend):
    """Device 0x30: a handshake from 0x21 is answered; then 7.7.1's
    example packet (ReplyID 0x30, RSSI 88 %, 11 frames lost, channels 1,
    2, 3, 5, 6, 10, 11) gets telemetry addressed to 0x21, and its seven
    values land in CH."""
    bench, loom, master = boot(backend, ident=0x30, telem=TELEM)
    end = exchange(bench, master, srxl2.handshake(0x21, 0x30), 14)
    check_answer(bench, master, end, srxl2.handshake(0x30, 0x21, uid=UID))
    c = srxl2.crc16(srxl2.EXAMPLE_CHANNELS)
    pkt = srxl2.EXAMPLE_CHANNELS + [c >> 8, c & 0xFF]
    end = exchange(bench, master, pkt, 22)
    check_answer(bench, master, end, srxl2.telemetry(0x21, TELEM))
    assert loom.pop(0, 2) == [0x1021, 0x3258]
    _, _, _, ch = srxl2.parse_channels(pkt[5:-2])
    assert table(loom) == (ch, [11, 0x0637, 0, 0])


@model_only("rejections; the RTL scenarios run the same receiver")
def test_srxl2_stays_silent_when_not_asked(backend):
    """No answer to: channel data for another ReplyID (channels taken,
    status without 0x0200), VTX data naming this device (7.7), a
    handshake to 0x40, a channel packet whose length does not match its
    mask (status 0x0400, nothing taken). Then channels hold their values."""
    bench, loom, master = boot(backend, telem=TELEM)
    exchange(bench, master, srxl2.channels_packet(0x32, CHANS, rssi=0x50), 0)
    vtx = srxl2.packet(srxl2.CONTROL, [srxl2.CMD_VTX, ME, 1, 3, 0, 2, 0xFF, 0xFF, 0])
    exchange(bench, master, vtx, 0)
    exchange(bench, master, srxl2.handshake(0x21, 0x40), 0)
    short = srxl2.channels_packet(0, {1: 0x1000, 2: 0x2000, 3: 0x3000}, rssi=0x51)
    body = short[:12] + short[12:16]          # three in the mask, two values
    body[2] = len(body) + 2
    c = srxl2.crc16(body)
    exchange(bench, master, body + [c >> 8, c & 0xFF], 0)
    assert master.wire.after(0) and all(b.start < master.sent_end
                                        for b in master.wire.bytes)
    assert loom.pop(0, 2) == [0x3050, 0x3451]
    assert table(loom)[0] == CHANS
    assert bench.contentions == []


@model_only("the broadcast and the update path; the RTL answers from the first values")
def test_srxl2_broadcast_then_updated_telemetry(backend):
    """The master's baud broadcast (DestID 0xFF, rate 0) from 0x22:
    status 0x2000, and the next telemetry goes to 0x22; a telemetry
    update pushed while the line is idle (byte 3 = 0xAB) is in it."""
    bench, loom, master = boot(backend, telem=TELEM)
    exchange(bench, master, srxl2.handshake(0x22, 0xFF, baud=0), 0)
    assert master.answer_bytes() == []
    loom.push(0, [(3 << 8) | 0xAB])
    bench.step(int(20 * BIT))
    end = exchange(bench, master, srxl2.channels_packet(ME, {1: 0x8000}), 22)
    t = list(TELEM)
    t[3] = 0xAB
    check_answer(bench, master, end, srxl2.telemetry(0x22, t))
    assert loom.pop(0, 2) == [0x2000, 0x3264]


@model_only("the gap rule; the RTL scenarios send whole packets")
def test_srxl2_gap_drops_a_packet(backend):
    """A handshake to 0x31 cut after 8 bytes, the rest 30 bit times later:
    dropped (more than 20 bits of idle), no answer; the next whole one is
    answered."""
    bench, loom, master = boot(backend)
    pkt = srxl2.handshake(0x21, ME)
    end = master.send(pkt[:8])
    master.send(pkt[8:], at=end + 30 * BIT)
    bench.step(int(end - bench.cycle + 110 * BIT))      # the rest ends at 90
    assert master.answer_bytes() == []
    end = exchange(bench, master, pkt, 14)
    check_answer(bench, master, end, srxl2.handshake(ME, 0x21, uid=UID))


@model_only("rate errors and the longest packet; the RTL scenarios run at the nominal rate")
@pytest.mark.parametrize("error", [-0.02, 0.0, 0.02])
def test_srxl2_full_packet_off_rate(backend, error):
    """A 78-byte channel packet (all 32 channels, the longest) back to
    back from a master 2 % fast, exact or 2 % slow: the device takes every byte,
    answers with telemetry after the master's last stop bit, and all 32
    values land."""
    chans = {k: (0x400 * k) & 0xFFFC for k in range(1, 33)}
    bench, loom, master = boot(backend, bit=BIT * (1 + error), telem=TELEM)
    pkt = srxl2.channels_packet(ME, chans)
    assert len(pkt) == 78                   # 14 + 2 * 32, the longest
    end = exchange(bench, master, pkt, 22)
    wire = master.answer_bytes()
    assert [b.value for b in wire] == srxl2.telemetry(0xFF, TELEM)
    assert wire[0].start > end
    assert bench.contentions == []
    assert loom.pop(0, 1) == [0x3264]       # pushed after the 32 copies
    assert table(loom)[0] == {k: v for k, v in chans.items() if v}


# ============================================================ srxl2_master
MASTER = assemble_file(FW / "srxl2_master.loom", isa=ISA, imem_words=IMEM, strict=True)
M_UID = 0x324C5852              # srxl2_master's UID (header)
M_TEL = 0x180 + 12 + 28 + 8 + 40        # TEL in data memory (header)


def boot_master(backend, **dev):
    """srxl2_master on thread 0 (master 0x21, device 0x31) with a model
    device on BIDIR0; ``wire`` decodes everything on the pad."""
    bench = features(backend)
    wire = bench.add(srxl2.SrxlWire("BIDIR0", BIT))
    device = bench.add(srxl2.SrxlDevice("BIDIR0", BIT, ME, TELEM, **dev))
    loom = backend.loom(bench, isa=ISA)
    loom.load(MASTER.words)
    loom.write_csr(0, "TICK_INT", D_TICK[0])
    loom.write_csr(0, "TICK_FRAC", D_TICK[1])
    loom.run([0], exclusive=True)
    loom.push(0, [0x2100 | ME])
    return bench, loom, wire, device


def packets(wire):
    """The wire's bytes cut into packets by their length bytes, with the
    start cycle of each packet's first byte."""
    out, b, i = [], wire.bytes, 0
    while i + 2 < len(b):
        n = b[i + 2].value
        if b[i].value != srxl2.SYNC or i + n > len(b):
            i += 1
            continue
        out.append((b[i].start, [x.value for x in b[i:i + n]], b[i:i + n]))
        i += n
    return out


def check_grid(wire, byte_list):
    """Every edge of a packet within EDGE of the grid of its first start
    edge (bytes back to back), every stop bit high."""
    for b in byte_list:
        assert b.framing_ok
        offs = wire.edge_offsets(byte_list[0], b)
        assert all(abs(o) <= EDGE for o in offs), offs


def test_srxl2_master_handshakes(backend):
    """The master sends a handshake to 0x31 (SrcID 0x21, priority 10,
    baud 0, info 0, its UID), the model device answers, the master reports
    0x1031 and broadcasts the baud rate (DestID 0xFF, baud 0); every edge
    of its packets on the 115200-baud grid, no contention."""
    bench, loom, wire, device = boot_master(backend)
    bench.run_until(lambda: len(packets(wire)) >= 3, int(60 * 10 * BIT), every=400)
    bench.step(int(4 * BIT))
    p = packets(wire)
    assert p[0][1] == srxl2.handshake(0x21, ME, uid=M_UID)
    assert p[1][1] == srxl2.handshake(ME, 0x21)
    assert p[2][1] == srxl2.handshake(0x21, 0xFF, baud=0, uid=M_UID)
    check_grid(wire, p[0][2])
    check_grid(wire, p[2][2])
    assert device.master == 0x21
    assert loom.pop(0, 1) == [0x1000 | ME]
    assert bench.contentions == []
    assert bench.lines.uio_oe & 1 == 0
    assert loom.badop() == 0


def master_tel(loom):
    """TEL as 16 bytes, read with the thread halted, then run again."""
    loom.halt([0])
    words = loom.read_imem(M_TEL, 8)
    loom.run([0])
    return [x for w in words for x in (w & 0xFF, w >> 8)]


@model_only("frames take 5.5 ms each; the RTL scenario runs the handshake")
def test_srxl2_master_frames_telemetry_and_updates(backend):
    """After the handshakes, control packets with channels 1 .. 8 at the
    centre and ReplyID 0x31; the device's telemetry is taken (status
    0x3021, TEL its 16 bytes); a channel update (channel 3 = 0x7FF, so
    0xFFE0) is in a later packet; frames about 5.5 ms apart (the header:
    the exchange and IDLE, 217 ticks)."""
    bench, loom, wire, device = boot_master(backend)
    bench.run_until(lambda: len(packets(wire)) >= 5, int(200 * 10 * BIT), every=400)
    bench.step(int(4 * BIT))
    p = packets(wire)
    centre = {k: srxl2.CENTRE for k in range(1, 9)}
    assert p[3][1] == srxl2.channels_packet(ME, centre, rssi=100, losses=0)
    assert p[4][1] == srxl2.telemetry(0x21, TELEM)
    check_grid(wire, p[3][2])
    assert loom.pop(0, 2) == [0x1000 | ME, 0x3021]
    assert master_tel(loom) == TELEM
    loom.push(0, [(2 << 11) | 0x7FF])
    bench.run_until(lambda: len(packets(wire)) >= 9, int(400 * 10 * BIT), every=400)
    p = packets(wire)
    assert p[7][1] == srxl2.channels_packet(ME, {**centre, 3: 0xFFE0}, rssi=100)
    period = (p[5][0] - p[3][0]) * 22e-9
    assert 5.0e-3 <= period <= 6.0e-3, period
    assert bench.contentions == []


@model_only("the no-answer and bad-answer paths")
def test_srxl2_master_silent_and_broken_devices(backend):
    """A mute device: status 0x1F00 and the handshake again after the
    idle time, nothing else. A device that answers the handshake, then
    sends telemetry with a broken CRC (0x3E00), then none (0x3F00)."""
    bench, loom, wire, device = boot_master(backend, mute=True)
    bench.run_until(lambda: len(packets(wire)) >= 2, int(200 * 10 * BIT), every=400)
    p = packets(wire)
    assert [x[1] for x in p[:2]] == [srxl2.handshake(0x21, ME, uid=M_UID)] * 2
    assert loom.pop(0, 2) == [0x1F00, 0x1F00]
    bench, loom, wire, device = boot_master(backend)
    bench.run_until(lambda: len(packets(wire)) >= 3, int(60 * 10 * BIT), every=400)
    device.corrupt = True
    bench.run_until(lambda: len(packets(wire)) >= 4, int(200 * 10 * BIT), every=400)
    bench.step(int(60 * BIT))
    device.mute = True
    bench.run_until(lambda: len(packets(wire)) >= 6, int(400 * 10 * BIT), every=400)
    bench.step(int(60 * BIT))
    assert loom.pop(0, 3) == [0x1000 | ME, 0x3E00, 0x3F00]
    assert bench.contentions == []
