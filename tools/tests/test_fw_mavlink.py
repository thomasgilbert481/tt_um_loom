"""L3-MAVLink on the model and the RTL: firmware/mavlink_node.loom and
mavlink_gcs.loom.

MAVLink 2 over a UART (8N1, idle high): frames of 0xFD, len, incompat and
compat flags, seq, sysid, compid, a 24-bit msgid, a payload whose trailing
zeros the sender strips, and a CRC-16/MCRF4XX over the frame after 0xFD
and the message's CRC_EXTRA. ``tools.protomodels.mavlink`` is the
reference model (CRC, CRC_EXTRA computed from the XML definitions, the
three messages, frames, a parser with the C library's drop rules, line
models), written from mavlink.io, the C library and the XML its docstring
cites. Expected values come from those sources through the model, from
the programs' headers (status words, counters, data layout, the heartbeat
unit) and from SEMANTICS (one slot every 4 clocks), never from what the
model or the RTL did.

Clocks. Every scenario runs at the chip's signed-off clock, 45.45 MHz
(22 ns). The RTL scenarios and most model ones run at 230400 baud (197.3
clocks a bit): MAVLink fixes no rate, 230400 is one flight stacks offer,
and the common telemetry-radio rate, 57600 baud (789.1 clocks a bit),
would make a frame four times as long in Icarus. One model scenario runs
the node and the GCS at 57600 baud with every edge checked. The GCS tick
is a quarter bit, the node's a bit, as the headers say.

The RTL runs three scenarios: the node's first HEARTBEAT received by the
GCS (checked byte for byte against the model's encoding, every edge
measured, and published by the GCS), a COMMAND_LONG answered with a
COMMAND_ACK (byte for byte, and the arm state in the next HEARTBEAT's
data), and the GCS alone dropping a bad CRC and filling a truncated
payload with zeros. The rest run on the model only.

Every body that takes a ``backend`` (``tools/tests/fw_backend.py``) runs
on the golden model under pytest and on the RTL under ``test/test_fw.py``.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import mavlink as mav
from tools.protomodels.bench import Model, pad_of
from tools.protomodels.mavlink import MavRx, MavTx
from tools.tests.fw_backend import model_only

ISA = load()
IMEM = 512
FW = REPO / "firmware"
NODE = assemble_file(FW / "mavlink_node.loom", isa=ISA, imem_words=IMEM, strict=True)
GCS = assemble_file(FW / "mavlink_gcs.loom", isa=ISA, imem_words=IMEM, strict=True)

CLOCK = 1e9 / 22                # 45.45 MHz, the signed-off clock
BIT = CLOCK / mav.BAUD_FAST     # 197.3 clocks
BIT_SLOW = CLOCK / mav.BAUD     # 789.1 clocks
UNIT = 256                      # bit times in a heartbeat unit (node header)
NODE_T, GCS_T = 1, 2            # the threads (headers)

# Data memory (headers).
HBF, ACKF = 0x000, 0x015
SEQ, HBK = 0x02B, 0x02C
BUFA = 0x055
GOOD = 0x1CE                    # GOOD, BCRC, UNK, INCOMPAT, FERR, LOST, CUR
BCRC, UNK, INCOMPAT, FERR, LOST, CUR = range(GOOD + 1, GOOD + 7)
BUFB = CUR + 1
BUFN = 43
RGOOD, RCRC, RUNK, RINC = 0, 1, 2, 3
GCS_SYS, GCS_COMP = 255, mav.COMP_MISSIONPLANNER


def tick(bit, per_bit):
    """TICK_INT, TICK_FRAC for ``per_bit`` ticks a bit."""
    return divmod(int(round(bit / per_bit * 256)), 256)


def status(msgid, reason=RGOOD):
    """mavlink_gcs's status word (header)."""
    return (reason << 8) | (msgid & 0xFF)


def features(backend, **kwargs):
    if backend.name == "model":
        return backend.bench(features=("FIFO", "BE", "BEENC", "DMEM"),
                             imem_words=IMEM, **kwargs)
    return backend.bench(**kwargs)


class Wire(Model):
    """The board wire from OUT0 to IN0, one clock late; high before the
    first cycle."""

    def __init__(self, src="OUT0", dst="IN0"):
        self.src, self.dst, self.level = pad_of(src), pad_of(dst), 1

    def drive(self, drive, cycle):
        drive.set(self.dst, self.level)

    def observe(self, lines):
        self.level = lines.get(self.src)


def boot(backend, *, node=True, gcs=True, bit=BIT, hbk=None, wire=False,
         garbage=False):
    """Load the programs, set their ticks, optionally the heartbeat
    period and a buffer full of garbage (to see the zero fill), run."""
    bench = features(backend)
    tx = rx = None
    if wire:
        bench.add(Wire())
    else:
        tx = bench.add(MavTx("IN0", bit))
    rx = bench.add(MavRx("OUT0", bit))
    words = {}
    for prog, on in ((NODE, node), (GCS, gcs)):
        if on:
            assert not set(words) & set(prog.words)
            words.update(prog.words)
    if hbk is not None:
        words[HBK] = hbk
    if garbage:
        for k in range(BUFN):
            words[BUFA + k] = words[BUFB + k] = 0xAA
    loom = backend.loom(bench, isa=ISA)
    loom.load(words)
    threads = []
    if node:
        ti, tf = tick(bit, 1)
        loom.write_csr(NODE_T, "TICK_INT", ti)
        loom.write_csr(NODE_T, "TICK_FRAC", tf)
        threads.append(NODE_T)
    if gcs:
        ti, tf = tick(bit, 4)
        loom.write_csr(GCS_T, "TICK_INT", ti)
        loom.write_csr(GCS_T, "TICK_FRAC", tf)
        threads.append(GCS_T)
    loom.run(threads, exclusive=True)
    if tx is not None:
        tx.idle_until(bench.cycle + 20 * bit)
    return bench, loom, tx, rx


def memory(loom, addr, count=1):
    loom.halt([0, 1, 2, 3])
    return loom.read_imem(addr, count)


def published(loom):
    """The frame CUR points at: indices 0 .. 42."""
    cur = memory(loom, CUR)[0]
    assert cur in (BUFA, BUFB), hex(cur)
    return memory(loom, cur, BUFN)


def settle(bench, cond, bit=BIT, limit=400000):
    assert bench.run_until(cond, limit, every=200)
    bench.step(int(2 * bit))


def check_edges(rx, frames, bit=BIT, tol=4.0):
    """Every edge of each byte within ``tol`` clocks of its bit grid, and
    the bytes of one frame back to back, 10 bits apart (each start edge
    within ``tol`` of the grid of the frame's first)."""
    for f in frames:
        for _, off in rx.edge_offsets(f):
            assert abs(off) <= tol, (f.value, off)
    t0 = frames[0].start
    for k, f in enumerate(frames):
        assert abs(f.start - t0 - 10 * k * bit) <= tol, (k, f.start - t0)


def hb_frame(seq, base_mode=0):
    """The node's HEARTBEAT (node header: quadrotor, generic autopilot,
    standby, sysid 1, compid 1), as the model encodes it."""
    return mav.frame(mav.MSG_HEARTBEAT, mav.heartbeat(base_mode=base_mode),
                     seq=seq, sysid=1, compid=1)


def cmd_frame(command, params, seq=0, tsys=1, tcomp=1):
    """A COMMAND_LONG from the ground station (sysid 255, compid 190)."""
    return mav.frame(mav.MSG_COMMAND_LONG,
                     mav.command_long(command, params, target_system=tsys,
                                      target_component=tcomp),
                     seq=seq, sysid=GCS_SYS, compid=GCS_COMP)


def ack_frame(command, result, seq):
    return mav.frame(mav.MSG_COMMAND_ACK,
                     mav.command_ack(command, result, target_system=GCS_SYS,
                                     target_component=GCS_COMP),
                     seq=seq, sysid=1, compid=1)


# ======================================================== RTL scenarios
def test_mavlink_heartbeat_node_to_gcs(backend):
    """The node's first HEARTBEAT, one unit (256 bit times) after RUN, on
    OUT0 wired to the GCS's IN0: byte for byte the model's encoding (CRC
    with CRC_EXTRA 50), every edge on the 230400-baud grid, and the GCS
    publishes it (status word, GOOD, the frame in CUR's buffer)."""
    bench, loom, _, rx = boot(backend, hbk=1, wire=True)
    want = hb_frame(0)
    assert len(want) == 21
    settle(bench, lambda: len(rx.frames) >= 21)
    got = rx.frames[:21]
    assert [f.value for f in got] == want
    assert not any(f.framing_error for f in got)
    check_edges(rx, got)
    assert loom.pop(GCS_T, 1) == [status(mav.MSG_HEARTBEAT)]
    assert memory(loom, GOOD, 6) == [1, 0, 0, 0, 0, 0]
    assert published(loom)[1:19] == want[1:19]   # len .. payload
    assert memory(loom, SEQ)[0] & 0xFF == 1


def test_mavlink_command_long_answered(backend):
    """A COMMAND_LONG to arm (MAV_CMD_COMPONENT_ARM_DISARM, param1 1.0,
    truncated to 32 bytes by the sender) on IN0: the node answers with a
    COMMAND_ACK, MAV_RESULT_ACCEPTED, addressed to the sender, byte for
    byte the model's encoding (CRC_EXTRA 143) after the first HEARTBEAT,
    and the HEARTBEAT frame in data memory now has base_mode SAFETY_ARMED."""
    bench, loom, tx, rx = boot(backend)
    cmd = cmd_frame(mav.CMD_ARM_DISARM, [1.0])
    assert cmd[1] == 32                     # the confirmation byte is trimmed
    tx.send_bytes(cmd)
    # The first HEARTBEAT (seq 0) goes out one unit after RUN, while the
    # command is still coming in; the ACK follows with seq 1.
    want = hb_frame(0) + ack_frame(mav.CMD_ARM_DISARM, mav.RESULT_ACCEPTED, seq=1)
    settle(bench, lambda: len(rx.frames) >= len(want))
    assert [f.value for f in rx.frames] == want
    check_edges(rx, rx.frames[21:])
    assert loom.pop(GCS_T, 1) == [status(mav.MSG_COMMAND_LONG)]
    assert memory(loom, HBF + 16)[0] == mav.MODE_SAFETY_ARMED


def test_mavlink_gcs_bad_crc_and_truncated_payload(backend):
    """The GCS alone, its buffers full of garbage: a COMMAND_ACK with one
    payload bit flipped (bad CRC: dropped, status reason 1, BCRC), then a
    COMMAND_ACK truncated to 2 payload bytes: good, published with the
    payload filled with zeros to the buffer's end."""
    bench, loom, tx, _ = boot(backend, node=False, garbage=True)
    bad = mav.frame(mav.MSG_COMMAND_ACK, mav.command_ack(400, 0),
                    seq=8, sysid=1, compid=1)
    bad[10] ^= 0x04                         # command 400 -> 404: the CRC no longer fits
    ack = mav.frame(mav.MSG_COMMAND_ACK, mav.command_ack(400, 0),
                    seq=9, sysid=1, compid=1)
    assert ack[1] == 2                      # 0x90 0x01, the rest trimmed
    tx.send_bytes(bad + ack)
    settle(bench, lambda: not tx.busy)
    assert loom.pop(GCS_T, 2) == [status(mav.MSG_COMMAND_ACK, RCRC),
                                  status(mav.MSG_COMMAND_ACK)]
    assert memory(loom, GOOD, 6) == [1, 1, 0, 0, 0, 0]
    buf = published(loom)
    assert buf[1:12] == ack[1:12]           # len .. the two payload bytes
    assert buf[12:] == [0] * (BUFN - 12)


# ================================================ model-only scenarios
def gcs_feed(backend, data, **kw):
    """The GCS alone fed ``data`` (a list of byte lists sent back to back,
    or with ``gap`` bits between them); returns loom and the status words."""
    gap = kw.pop("gap", 0)
    bench, loom, tx, _ = boot(backend, node=False, **kw)
    for chunk in data:
        tx.send_bytes(chunk)
        tx.idle_until(tx.end + gap * BIT)
    settle(bench, lambda: not tx.busy)
    return bench, loom, loom.pop_available(GCS_T)


@model_only("the drop rules and the sync: the RTL runs a bad CRC already")
def test_mavlink_gcs_unknown_incompat_and_noise(backend):
    """Noise and a MAVLink 1 frame (0xFE) between frames are skipped; a
    frame with an unknown msgid (1) is read to its end and dropped (reason
    2); a frame with incompat flag 0x01 (signed) is dropped at that byte
    (reason 3) and its signature bytes are searched for 0xFD; a HEARTBEAT
    after each is good. The model's parser agrees frame for frame."""
    mav1 = [0xFE, 9, 0, 1, 1, 0] + mav.heartbeat() + [0x12, 0x34]
    unknown = mav.frame(1, list(range(1, 20)), seq=7, extra=0x77)
    signed = mav.frame(mav.MSG_HEARTBEAT, mav.heartbeat(), seq=8,
                       incompat=mav.IFLAG_SIGNED) + [0x55] * mav.SIGNATURE
    stream = [[0x00, 0x13, 0xFC] + mav1, hb_frame(1), unknown, hb_frame(2),
              signed, hb_frame(3)]
    _, loom, words = gcs_feed(backend, stream)
    # OUTQ holds four words and nobody pops it during the run: the fifth
    # frame is counted but its word is dropped (header).
    assert words == [status(0), status(1, RUNK), status(0), status(0, RINC)]
    assert memory(loom, GOOD, 6) == [3, 0, 1, 1, 0, 0]
    p = mav.Parser()
    p.feed([b for chunk in stream for b in chunk])
    assert [(f.msgid, f.reason) for f in p.frames] == \
        [(0, None), (1, "unknown"), (0, None), (0, None)]
    assert p.incompat_drops == 1


@model_only("sequence gaps over five frames; the RTL checks one sender's first frame")
def test_mavlink_gcs_sequence_gaps(backend):
    """Good frames from sysid 1 compid 1 with seq 5, 6, 9, then one from
    another sender (seq 0: no gap), then sysid 1 again with seq 10 (the
    tracked sender changed, so no gap), then seq 12: LOST = 2 + 1 = 3, as
    the model's rule counts it."""
    frames = [hb_frame(5), hb_frame(6), hb_frame(9),
              mav.frame(0, mav.heartbeat(mtype=mav.TYPE_GCS,
                                         autopilot=mav.AUTOPILOT_INVALID),
                        seq=0, sysid=GCS_SYS, compid=GCS_COMP),
              hb_frame(10), hb_frame(12)]
    _, loom, words = gcs_feed(backend, frames, gap=3)
    assert words[:4] == [status(0)] * 4
    p = mav.Parser()
    p.feed([b for f in frames for b in f])
    assert p.lost == 3
    assert memory(loom, LOST)[0] == p.lost
    assert memory(loom, GOOD)[0] == 6


@model_only("an edge case of the C library's restart rule")
def test_mavlink_gcs_bad_crc_ending_in_magic_restarts(backend):
    """A frame whose (wrong) last checksum byte is 0xFD: dropped, and that
    byte starts the next frame, whose own 0xFD is missing (the C library's
    rule): the HEARTBEAT after it is good."""
    bad = hb_frame(4)
    bad[-2:] = [0x00, 0xFD]
    good = hb_frame(5)
    stream = [bad, good[1:]]
    _, loom, words = gcs_feed(backend, stream)
    assert words == [status(0, RCRC), status(0)]
    p = mav.Parser()
    p.feed([b for c in stream for b in c])
    assert [f.ok for f in p.frames] == [False, True]
    assert published(loom)[1:19] == good[1:19]


@model_only("a framing error; the RTL frames are all well formed")
def test_mavlink_gcs_framing_error_drops_frame(backend):
    """A low stop bit inside a HEARTBEAT drops it (FERR), and the next one,
    after the line is high again, is good."""
    bench, loom, tx, _ = boot(backend, node=False)
    f = hb_frame(1)
    for k, b in enumerate(f):
        tx.send_frame(b, stop=0 if k == 6 else 1)
    tx.idle_until(tx.end + 4 * BIT)
    tx.send_bytes(hb_frame(2))
    settle(bench, lambda: not tx.busy)
    assert loom.pop_available(GCS_T) == [status(0)]
    assert memory(loom, GOOD, 6) == [1, 0, 0, 0, 1, 0]
    assert published(loom)[4] == 2


@model_only("three frames back to back at 230400 baud")
def test_mavlink_gcs_back_to_back(backend):
    """Three HEARTBEATs and a COMMAND_LONG with no idle between them: the
    report after each frame's last stop bit leaves the next start bit in
    time; all four are good and the last is published."""
    cmd = cmd_frame(mav.CMD_ARM_DISARM, [0.0], seq=4)
    _, loom, words = gcs_feed(backend, [hb_frame(1), hb_frame(2), hb_frame(3), cmd])
    assert words == [status(0)] * 3 + [status(76)]
    assert memory(loom, GOOD, 6) == [4, 0, 0, 0, 0, 0]
    buf = published(loom)
    payload = mav.command_long(mav.CMD_ARM_DISARM, [0.0])
    assert buf[1] == len(mav.trim(payload))
    assert buf[10:10 + 33] == payload


@model_only("a 2 % fast and a 2 % slow sender")
@pytest.mark.parametrize("err", [-0.02, 0.02])
def test_mavlink_gcs_rate_tolerance(backend, err):
    """A sender 2 % off 230400 baud, frames back to back: both good."""
    bench, loom, tx, _ = boot(backend, node=False)
    tx.bit_clocks = BIT * (1 + err)
    tx.send_bytes(hb_frame(1) + hb_frame(2))
    settle(bench, lambda: not tx.busy)
    assert loom.pop_available(GCS_T) == [status(0)] * 2


@model_only("the command's other answers; the RTL runs the arm case")
@pytest.mark.parametrize("command, params, tsys, tcomp, result, mode", [
    (mav.CMD_ARM_DISARM, [0.0], 1, 1, mav.RESULT_ACCEPTED, 0),
    (mav.CMD_ARM_DISARM, [1.0], 1, 0, mav.RESULT_ACCEPTED, mav.MODE_SAFETY_ARMED),
    (mav.CMD_ARM_DISARM, [0.5], 1, 1, mav.RESULT_DENIED, None),
    (mav.CMD_ARM_DISARM, [2.0], 1, 1, mav.RESULT_DENIED, None),
    (401, [1.0], 1, 1, mav.RESULT_UNSUPPORTED, None),
    (mav.CMD_ARM_DISARM, [1.0], 2, 1, None, None),
    (mav.CMD_ARM_DISARM, [1.0], 1, 2, None, None),
])
def test_mavlink_node_command_answers(backend, command, params, tsys, tcomp,
                                      result, mode):
    """Disarm and arm (target_component 0 is every component) are
    accepted; param1 not 0 or 1 is denied; another command is unsupported;
    a command for another system or component gets no answer. The arm
    state starts disarmed; ``mode`` None means it does not change."""
    bench, loom, tx, rx = boot(backend)
    tx.send_bytes(cmd_frame(command, params, tsys=tsys, tcomp=tcomp))
    settle(bench, lambda: not tx.busy)
    bench.step(int(30 * 10 * BIT))          # the ACK, if any, is out
    want = hb_frame(0)
    if result is not None:
        want += mav.frame(mav.MSG_COMMAND_ACK,
                          mav.command_ack(command, result, target_system=GCS_SYS,
                                          target_component=GCS_COMP),
                          seq=1, sysid=1, compid=1)
    assert [f.value for f in rx.frames] == want
    assert memory(loom, HBF + 16)[0] == (0 if mode is None else mode)


@model_only("two heartbeat periods: 1,000 bit times of idle")
def test_mavlink_node_heartbeat_period(backend):
    """HBK = 2: HEARTBEATs exactly 2 x 256 bit times apart (start edges
    within a tick of the grid), seq 0, 1, 2; an arm command between them
    shows in the next one's base_mode."""
    bench, loom, tx, rx = boot(backend, hbk=2)
    settle(bench, lambda: len(rx.frames) >= 21)
    tx.send_bytes(cmd_frame(mav.CMD_ARM_DISARM, [1.0]))
    settle(bench, lambda: len(rx.frames) >= 21 * 3 + 22, limit=2000000)
    frames = mav.decode(rx.data)
    assert [(f.msgid, f.seq) for f in frames] == [(0, 0), (77, 1), (0, 2), (0, 3)] or \
        [(f.msgid, f.seq) for f in frames] == [(0, 0), (0, 1), (77, 2), (0, 3)]
    hbs = [k for k, f in enumerate(frames) if f.msgid == 0]
    starts = []
    pos = 0
    for f in frames:
        starts.append(rx.frames[pos].start)
        pos += 12 + f.wire_len
    t = [starts[k] for k in hbs]
    for a, b in zip(t, t[1:]):
        assert abs((b - a) - 2 * UNIT * BIT) <= BIT / 1 + 4, (b - a) / BIT
    assert frames[hbs[-1]].payload[6] == mav.MODE_SAFETY_ARMED
    assert all(f.ok for f in frames)


@model_only("the real telemetry-radio rate, 57600 baud: four times the RTL's clocks")
def test_mavlink_node_to_gcs_57600(backend):
    """Node and GCS at 57600 baud (789.1 clocks a bit; ticks a bit and a
    quarter bit): the first HEARTBEAT byte for byte with every edge within
    4 clocks of the 57600-baud grid, and the GCS publishes it."""
    bench, loom, _, rx = boot(backend, hbk=1, wire=True, bit=BIT_SLOW)
    want = hb_frame(0)
    settle(bench, lambda: len(rx.frames) >= 21, bit=BIT_SLOW, limit=1000000)
    got = rx.frames[:21]
    assert [f.value for f in got] == want
    check_edges(rx, got, bit=BIT_SLOW)
    assert loom.pop(GCS_T, 1) == [status(0)]
    assert published(loom)[1:19] == want[1:19]
