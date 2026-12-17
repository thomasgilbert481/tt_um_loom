"""L3-SIO on the model and the RTL: firmware/sio_device.loom and
sio_computer.loom (the Atari 8-bit SIO peripheral bus).

SIO: DATA OUT (computer to devices) and DATA IN (devices to computer),
8N1 at 19,040 baud from an NTSC POKEY, and COMMAND, low while the
computer sends a five-byte command frame (device ID, command, aux1, aux2,
the end-around-carry checksum). The addressed device answers ACK or NAK
once COMMAND rises, then Complete or Error and, for a read, a data frame;
a write's data frame goes from the computer after the ACK and is ACKed
itself. ``tools.protomodels.atari_sio`` is the reference model (frames,
checksum, the windows of the Altirra Hardware Reference Manual's Figure
18, a line decoder, a computer and a device), written from the sources
its docstring cites. Expected values come from those sources through the
model, from the programs' headers (the INQ and OUTQ words, the delays in
ticks) and from SEMANTICS (slots of 4 clocks, the two-flop input
synchroniser, the tick restart on a TICK_INT write), never from what the
model or the RTL did.

Clocks. Every scenario runs at the chip's signed-off clock, 45.45 MHz
(22 ns), and 19,040 baud: a bit is 2387.3 clocks. Both programs tick at
half a bit (TICK_INT 1193, TICK_FRAC 169); their deadline pairs are
proved for ticks of 100 clocks and up, so they meet their timing at
45.45 MHz with room to spare.

Pins. sio_device (thread 0): DATA OUT in on IN0, COMMAND in on IN1, DATA
IN out on BIDIR0, released when idle (the bench's pull-up on BIDIR0 is
the bus pull-up). sio_computer (thread 2): DATA OUT on OUT2, COMMAND on
OUT3, DATA IN in on IN2 (a ``ui`` pad: the model device, or the board
wire, drives it high when idle).

The RTL runs two scenarios, each one Status command (about 400 k clocks
each): the device answering a model computer, every bit and every
window measured; and the computer and the device on two threads through
the board wires, the computer's own windows measured. The read and write
sectors, the rejections, the NAKs, the rate errors and the timeouts run
on the model only.

Every body that takes a ``backend`` (``tools/tests/fw_backend.py``) runs
on the golden model under pytest and on the RTL under ``test/test_fw.py``.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import atari_sio as sio
from tools.protomodels.atari_sio import DataInBus, SioComputer, SioDevice, SioLine
from tools.protomodels.bench import Model, pad_of
from tools.tests.fw_backend import model_only

ISA = load()
IMEM = 512
FW = REPO / "firmware"
DEVICE = assemble_file(FW / "sio_device.loom", isa=ISA, imem_words=IMEM, strict=True)
COMPUTER = assemble_file(FW / "sio_computer.loom", isa=ISA, imem_words=IMEM, strict=True)

CLOCK = 1e9 / 22                # 45.45 MHz, the signed-off clock
BIT = CLOCK / sio.BAUD_NTSC     # 2387.3 clocks
TICK = (1193, 169)              # both programs: half a bit (headers)
T = 1193 + 169 / 256            # one tick in clocks
US = CLOCK / 1e6                # clocks per microsecond
L = 16                          # the sector length the tests set
# Edge placement (SEMANTICS 2 and 4): a SHO lands 2 to 5 clocks after its
# WAITD's X cycle, which is 0 to 3 clocks after the tick, and a
# fractional tick sits within a clock of the ideal grid: every edge of a
# byte (or of bytes sent back to back) is within 5 clocks of the grid
# that starts at the first start edge.
EDGE = 5
# An input reaches a thread through the two-flop synchroniser (2 clocks)
# and a wait that completes on the thread's 4-clock grid: the program
# sees an edge 2 to 6 clocks after it; a SETD then anchors on the NOW
# that ticked up to one tick before. So a delay of k ticks "after an
# edge" is (k - 1) T to k T after it, plus the slots to the SETD and the
# SHO's landing (under 40 clocks in these programs).
SLOP = 40


def features(backend, **kwargs):
    """FIFOs, the bit engine and LD/ST with the 512-word memory on the
    model; the RTL has all of them."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "BE", "BEENC", "DMEM"),
                             imem_words=IMEM, **kwargs)
    return backend.bench(**kwargs)


def start(backend, bench, images, threads):
    """Load ``images`` (merged), set each thread's tick, run ``threads``."""
    words = {}
    for image in images:
        words.update(image)
    loom = backend.loom(bench, isa=ISA)
    loom.load(words)
    for thread in threads:
        loom.write_csr(thread, "TICK_INT", TICK[0])
        loom.write_csr(thread, "TICK_FRAC", TICK[1])
    loom.run(list(threads), exclusive=True)
    return loom


def check_grid(line, first, byte):
    """Every edge of ``byte`` within EDGE of the bit grid from ``first``."""
    offs = line.edge_offsets(first, byte)
    assert all(abs(o) <= EDGE for o in offs), offs


def check_bytes(line, wire):
    """``wire`` framed, each byte on its own bit grid, and bytes that
    follow each other with no gap on one grid."""
    assert all(b.framing_ok for b in wire)
    first = wire[0]
    for prev, b in zip([None] + wire, wire):
        if prev is not None and abs(b.start - prev.end) > 2 * EDGE:
            first = b                   # a gap: a new grid
        check_grid(line, first, b)


# ============================================================= sio_device
def boot_device(backend, ident=sio.DISK1, length=L, bit=BIT):
    """sio_device on thread 0 with a model computer (DATA OUT on IN0,
    COMMAND on IN1, DATA IN from BIDIR0 with the bus pull-up)."""
    bench = features(backend, pullups=0b1)
    pc = bench.add(SioComputer("IN0", "IN1", "BIDIR0", bit, CLOCK))
    loom = start(backend, bench, [DEVICE.words], [0])
    loom.push(0, [ident, length])
    bench.step(int(2 * BIT))
    return bench, loom, pc


def run_command(bench, pc, n, budget_ms=30):
    """Step until ``n`` answer bytes have come after the last command, or
    ``budget_ms`` has passed; then a further bit."""
    bench.run_until(lambda: len(pc.answers()) >= n, int(budget_ms * 1000 * US), every=500)
    bench.step(int(BIT))
    return pc.answers()


def record(answer, cmd, aux1=0, aux2=0):
    """sio_device's two record words (header)."""
    return [(answer << 8) | cmd, (aux2 << 8) | aux1]


def check_ack(tr, ack):
    """T2 (Figure 18): the answer starts 0 to 16 ms after COMMAND rises;
    the program's header puts it 2 T after the rise it saw (SLOP)."""
    d = ack.start - tr.cmd_rise
    assert sio.T2[0] * US <= d <= sio.T2[1] * US, d
    assert T <= d <= 2 * T + SLOP, d


def test_device_answers_status(backend):
    """Status (S) to D1: ACK, then Complete and the host's four status
    bytes with their checksum. Every byte framed with every edge within
    EDGE of its bit grid; the bit time within 0.1 % of 19,040 baud; T2
    (the ACK 0 to 16 ms after COMMAND's rise), T5 (Complete 250 us or
    more after the ACK's end; 10 T by the header) and the data frame
    back to back after Complete; the record in OUTQ; DATA IN released
    after the last stop bit, never driven both ways."""
    status = [0x10, 0xFF, 0xE0, 0x00]
    bench, loom, pc = boot_device(backend)
    loom.push(0, [sio.COMPLETE] + status[:3])     # INQ holds four words
    tr = pc.command(sio.DISK1, sio.STATUS)
    bench.run_until(lambda: len(pc.answers()) >= 1, int(20000 * US), every=500)
    loom.push(0, status[3:])
    wire = run_command(bench, pc, 7)
    assert [b.value for b in wire] == [sio.ACK, sio.COMPLETE] + sio.data_frame(status)
    check_bytes(pc.rx, wire)
    ack, comp, data = wire[0], wire[1], wire[2:]
    check_ack(tr, ack)
    dead = comp.start - ack.end
    assert dead >= sio.T5[0] * US, dead
    assert 9 * T <= dead <= 10 * T + SLOP, dead
    assert abs(data[0].start - comp.end) <= 2 * EDGE     # back to back
    last = data[-1].edges[-1][0] - comp.start       # the bit time, measured
    assert abs(last / round(last / BIT) / BIT - 1) <= 0.001, last
    assert loom.pop(0, 2) == record(sio.ACK, sio.STATUS)
    bench.step(int(BIT))
    assert bench.lines.uio_oe & 1 == 0
    assert bench.contentions == []
    assert loom.badop() == 0


@model_only("a 16-byte sector; the RTL scenario runs Status through the same loop")
def test_device_reads_a_sector(backend):
    """Read (R) sector 0x0168 (aux1 0x68, aux2 0x01): ACK, the record,
    then Complete and the host's 16 bytes, pushed as the program pops
    them, with their checksum, all on one grid."""
    sector = [(7 * i + 0x7E) & 0xFF for i in range(L)]
    bench, loom, pc = boot_device(backend)
    pc.command(sio.DISK1, sio.READ, 0x68, 0x01)
    bench.run_until(lambda: len(pc.answers()) >= 1, int(20000 * US), every=500)
    assert loom.pop(0, 2) == record(sio.ACK, sio.READ, 0x68, 0x01)
    loom.push(0, [sio.COMPLETE] + sector)
    wire = run_command(bench, pc, 2 + L + 1)
    assert [b.value for b in wire] == [sio.ACK, sio.COMPLETE] + sio.data_frame(sector)
    check_bytes(pc.rx, wire)
    assert bench.contentions == []


@model_only("a 16-byte write; the RTL scenarios run the read side")
def test_device_takes_a_write(backend):
    """Write (W) sector 3: ACK and the record; the model computer sends
    16 bytes and their checksum T3 after the ACK; the program ACKs the
    frame within T4 (850 us to 16 ms; 35 T after its end by the header),
    then Complete 250 us or more later. OUTQ: the record, the 16 bytes,
    ('A' << 8) | 'C'."""
    data = [0x00, 0xFF, 0x7E, 0x80] * 4
    bench, loom, pc = boot_device(backend)
    tr = pc.command(sio.DISK1, sio.WRITE, 3, 0, write=data)
    words = []

    def done():
        words.extend(loom.pop_available(0))
        return len(pc.answers()) >= 3
    assert bench.run_until(done, int(60000 * US), every=2000)
    bench.step(int(BIT))
    words.extend(loom.pop_available(0))
    wire = pc.answers()
    assert [b.value for b in wire] == [sio.ACK, sio.ACK, sio.COMPLETE]
    check_bytes(pc.rx, wire)
    check_ack(tr, wire[0])
    assert sio.T3[0] * US <= tr.write_start - wire[0].end <= sio.T3[1] * US
    t4 = wire[1].start - tr.write_end
    assert sio.T4[0] * US <= t4 <= sio.T4[1] * US, t4
    assert 35 * T - SLOP <= t4 <= 36 * T + SLOP, t4
    assert wire[2].start - wire[1].end >= sio.T5[0] * US
    assert words == record(sio.ACK, sio.WRITE, 3) + data + [(sio.ACK << 8) | sio.COMPLETE]
    assert bench.contentions == []


@model_only("a data frame with a bad checksum")
def test_device_naks_a_bad_write_frame(backend):
    """Put (P): the data frame's checksum one off: the frame is NAKed in
    the T4 window and no Complete follows; OUTQ: the record and
    ('N' << 8) alone."""
    data = list(range(L))
    bench, loom, pc = boot_device(backend)
    tr = pc.command(sio.DISK1, sio.PUT, 9, 0, write=data)
    tr.write = tr.write[:-1] + [(tr.write[-1] + 1) & 0xFF]
    bench.run_until(lambda: len(pc.answers()) >= 2, int(60000 * US), every=2000)
    bench.step(int(20000 * US))
    assert pc.rx.values(after=tr.cmd_fall) == [sio.ACK, sio.NAK]
    assert loom.pop_available(0) == record(sio.ACK, sio.PUT, 9) + [sio.NAK << 8]


@model_only("rejections; the RTL scenarios run the accepted path")
def test_device_ignores_other_ids_and_bad_checksums(backend):
    """A Status frame for D2: ($32), one for D1: with its checksum one
    off, and one whose COMMAND rises in the middle (four bytes): silence
    on DATA IN for 12 ms after each (page 223: no NAK for another ID or a
    checksum error) and nothing in OUTQ. Then a good Status is ACKed."""
    bench, loom, pc = boot_device(backend)
    bad = sio.command_frame(sio.DISK1, sio.STATUS)
    bad[4] = (bad[4] + 1) & 0xFF
    for kwargs in ({"frame": sio.command_frame(0x32, sio.STATUS)}, {"frame": bad},
                   {"frame": sio.command_frame(sio.DISK1, sio.STATUS)[:4]}):
        pc.command(0, 0, **kwargs)
        bench.step(int(12000 * US))
        assert pc.answers() == []
    assert loom.pop_available(0) == []
    loom.push(0, [sio.COMPLETE, 1, 2, 3])
    pc.command(sio.DISK1, sio.STATUS)
    bench.run_until(lambda: len(pc.answers()) >= 1, int(20000 * US), every=500)
    loom.push(0, [4])
    assert [b.value for b in run_command(bench, pc, 7)] == \
        [sio.ACK, sio.COMPLETE] + sio.data_frame([1, 2, 3, 4])


@model_only("the NAK path")
def test_device_naks_an_unknown_command(backend):
    """Format ($21), which this device does not know: NAK in the T2
    window, nothing after it, the record with 'N'."""
    bench, loom, pc = boot_device(backend)
    tr = pc.command(sio.DISK1, 0x21, 1, 0)
    wire = run_command(bench, pc, 1)
    bench.step(int(10000 * US))
    assert pc.rx.values(after=tr.cmd_fall) == [sio.NAK]
    check_ack(tr, wire[0])
    assert loom.pop_available(0) == record(sio.NAK, 0x21, 1)
    assert bench.lines.uio_oe & 1 == 0


@model_only("rate errors; the RTL scenarios run at the nominal rate")
@pytest.mark.parametrize("error", [-0.02, 0.02])
def test_device_follows_a_computer_off_rate(backend, error):
    """A computer 2 % slow or fast: the device locks to each start edge,
    takes the frame and answers Status at its own rate, which the
    computer reads (an 8N1 receiver tolerates the 2 %)."""
    bench, loom, pc = boot_device(backend, bit=BIT * (1 + error))
    loom.push(0, [sio.COMPLETE, 9, 8, 7])
    pc.command(sio.DISK1, sio.STATUS)
    bench.run_until(lambda: len(pc.answers()) >= 1, int(20000 * US), every=500)
    loom.push(0, [6])
    wire = run_command(bench, pc, 7)
    assert [b.value for b in wire] == [sio.ACK, sio.COMPLETE] + sio.data_frame([9, 8, 7, 6])
    assert all(b.framing_ok for b in wire)


# =========================================================== sio_computer
ACKED, NAKED, TIMEOUT, BADDATA, DATANAK = 0x100, 0x200, 0x400, 0x800, 0x1000  # header


def boot_computer(backend, devices):
    """sio_computer on thread 2 with model devices (hearing OUT2 and
    OUT3, driving IN2); ``line`` decodes DATA OUT and COMMAND."""
    bench = features(backend)
    for d in devices:
        bench.add(d)
    if len(devices) > 1:
        bench.add(DataInBus("IN2", devices))
    do = bench.add(SioLine("OUT2", BIT))
    cmd = bench.add(SioLine("OUT3", BIT))
    loom = start(backend, bench, [COMPUTER.words], [2])
    return bench, loom, do, cmd


def device(ident=sio.DISK1, **kwargs):
    return SioDevice("OUT2", "OUT3", "IN2", BIT, CLOCK, ident, **kwargs)


def words(device_id, cmd, aux1=0, aux2=0, length=0, write=False, windows=8):
    """sio_computer's four command words (header)."""
    return [device_id | cmd << 8, aux1 | aux2 << 8,
            length | (0x8000 if write else 0), windows]


def collect(bench, loom, thread, n, ms):
    """Pop OUTQ[thread] as words come until ``n`` have, or ``ms`` of bench
    time have passed; returns what came."""
    got = []

    def enough():
        got.extend(loom.pop_available(thread))
        return len(got) >= n
    bench.run_until(enough, int(ms * 1000 * US), every=4000)
    return got


def check_frame(do, cmd, frame, after=-1):
    """The command frame on DATA OUT: framed, back to back on one grid,
    COMMAND low over it with T0 and T1 in Figure 18's windows (and at the
    header's 38 T and 30 T). Returns (fall, first byte, rise)."""
    falls = [c for c, v in cmd.edges if v == 0 and c > after]
    rises = [c for c, v in cmd.edges if v == 1 and c > falls[0]]
    fall, rise = falls[0], rises[0]
    got = [b for b in do.bytes if fall < b.start < rise]
    assert [b.value for b in got] == frame
    check_bytes(do, got)
    assert all(abs(b.start - a.end) <= 2 * EDGE for a, b in zip(got, got[1:]))
    t0 = got[0].start - fall
    assert sio.T0[0] * US <= t0 <= sio.T0[1] * US, t0
    assert 37 * T <= t0 <= 38 * T + SLOP, t0
    t1 = rise - got[-1].end
    assert sio.T1[0] * US <= t1 <= sio.T1[1] * US, t1
    assert abs(t1 - 30 * T) <= SLOP, t1
    return fall, got[0], rise


@model_only("a 20 ms timeout; the two-thread scenario runs the computer on the RTL")
def test_computer_reads_status_and_times_out(backend):
    """Status to D1: (a model device answering 4 bytes): the frame with
    T0 and T1 measured, then the 4 bytes and the status word ACKed |
    'C'. Then Status to D2:, which nobody answers: the timeout bit after
    the 3-window ACK wait."""
    st = [0x18, 0x00, 0xE0, 0x00]
    d1 = device(status=st)
    bench, loom, do, cmd = boot_computer(backend, [d1])
    loom.push(2, words(sio.DISK1, sio.STATUS, length=4))
    assert collect(bench, loom, 2, 5, 80) == st + [ACKED | sio.COMPLETE]
    check_frame(do, cmd, sio.command_frame(sio.DISK1, sio.STATUS))
    assert d1.frames == [sio.command_frame(sio.DISK1, sio.STATUS)]
    loom.push(2, words(0x32, sio.STATUS, length=4))
    assert collect(bench, loom, 2, 1, 80) == [TIMEOUT]
    assert loom.badop() == 0


@model_only("a 16-byte sector read and a bad one")
def test_computer_reads_a_sector_and_flags_a_bad_frame(backend):
    """Read sector 0x02D0 from D1: (16 bytes): the bytes and ACKed | 'C'.
    Then D3:, whose data checksum is one off: no bytes, ACKed | 'C' |
    the bad-frame bit. Then D4:, which answers Error: its bytes (the
    frame follows E, page 224) and ACKed | 'E'."""
    sector = [(31 * i + 3) & 0xFF for i in range(L)]
    d1 = device(sector=sector)
    d3 = device(0x33, sector=sector, corrupt=True)
    d4 = device(0x34, sector=sector, complete=sio.ERROR)
    bench, loom, do, cmd = boot_computer(backend, [d1, d3, d4])
    loom.push(2, words(sio.DISK1, sio.READ, 0xD0, 0x02, length=L))
    assert collect(bench, loom, 2, L + 1, 80) == sector + [ACKED | sio.COMPLETE]
    check_frame(do, cmd, sio.command_frame(sio.DISK1, sio.READ, 0xD0, 0x02))
    loom.push(2, words(0x33, sio.READ, length=L))
    assert collect(bench, loom, 2, 1, 80) == [ACKED | BADDATA | sio.COMPLETE]
    loom.push(2, words(0x34, sio.READ, length=L))
    assert collect(bench, loom, 2, L + 1, 80) == sector + [ACKED | sio.ERROR]


@model_only("a 16-byte write, its windows measured")
def test_computer_writes_a_sector(backend):
    """Write sector 5 to D1: with 16 bytes: the data frame on DATA OUT
    T3 after the end of the ACK (1.0 to 1.8 ms; 45 T by the header),
    back to back with its checksum; status ACKed | 'C'; the device got
    the bytes. Then Put to D2:, which NAKs the data frame: the data-NAK
    bit with 'N'."""
    data = [0x55, 0xAA, 0x7E, 0x7D] * 4
    d1 = device(sector=[0] * L)
    d2 = device(0x32, sector=[0] * L, nak_data=True)
    bench, loom, do, cmd = boot_computer(backend, [d1, d2])
    di = bench.add(SioLine("IN2", BIT))
    loom.push(2, words(sio.DISK1, sio.WRITE, 5, length=L, write=True) + data)
    assert collect(bench, loom, 2, 1, 80) == [ACKED | sio.COMPLETE]
    assert d1.written == [data]
    fall, first, rise = check_frame(do, cmd, sio.command_frame(sio.DISK1, sio.WRITE, 5))
    frame = [b for b in do.bytes if b.start > rise]
    assert [b.value for b in frame] == sio.data_frame(data)
    check_bytes(do, frame)
    assert all(abs(b.start - a.end) <= 2 * EDGE for a, b in zip(frame, frame[1:]))
    t3 = frame[0].start - di.after(rise)[0].end
    assert sio.T3[0] * US <= t3 <= sio.T3[1] * US, t3
    assert 45 * T - SLOP <= t3 <= 46 * T + SLOP, t3
    loom.push(2, words(0x32, sio.PUT, length=L, write=True) + data)
    assert collect(bench, loom, 2, 1, 80) == [ACKED | DATANAK | sio.NAK]


@model_only("NAK and a device off rate")
@pytest.mark.parametrize("error", [-0.02, 0.02])
def test_computer_takes_a_nak_and_a_device_off_rate(backend, error):
    """A device 2 % slow or fast: Status is read right. Format ($21),
    which it NAKs: the NAKed bit with 'N' and nothing more."""
    st = [1, 2, 3, 4]
    d = SioDevice("OUT2", "OUT3", "IN2", BIT * (1 + error), CLOCK, sio.DISK1,
                  status=st, hear_clocks=BIT)
    bench, loom, do, cmd = boot_computer(backend, [d])
    loom.push(2, words(sio.DISK1, sio.STATUS, length=4))
    assert collect(bench, loom, 2, 5, 80) == st + [ACKED | sio.COMPLETE]
    loom.push(2, words(sio.DISK1, 0x21))
    assert collect(bench, loom, 2, 1, 80) == [NAKED | sio.NAK]


# ================================================ the two programs together
class Board(Model):
    """The SIO bus between sio_computer (thread 2) and sio_device (thread
    0), one clock late: IN0 follows OUT2 (DATA OUT), IN1 follows OUT3
    (COMMAND), IN2 follows the DATA IN line on BIDIR0 (the device's
    drive, or the bus pull-up when it is released)."""

    def __init__(self):
        self.do = self.cmd = self.di = 1

    def drive(self, drive, cycle):
        drive.set(pad_of("IN0"), self.do)
        drive.set(pad_of("IN1"), self.cmd)
        drive.set(pad_of("IN2"), self.di)

    def observe(self, lines):
        self.do = (lines.uo >> 2) & 1
        self.cmd = (lines.uo >> 3) & 1
        self.di = lines.uio & 1


def test_computer_to_device_on_two_threads(backend):
    """sio_device (thread 0, D1:, L 16) and sio_computer (thread 2) in
    one image, the board wires between their pins: Status to D1:. The
    computer's frame with T0 and T1 measured on its pins, the device's
    ACK in T2 and Complete after T5 on BIDIR0, the computer's OUTQ: the
    host's four status bytes and ACKed | 'C'; the device's record; no
    contention."""
    st = [0x10, 0x00, 0x01, 0x00]
    bench = features(backend, pullups=0b1)
    bench.add(Board())
    do = bench.add(SioLine("OUT2", BIT))
    cmd = bench.add(SioLine("OUT3", BIT))
    di = bench.add(SioLine("BIDIR0", BIT))
    assert not set(DEVICE.words) & set(COMPUTER.words)
    loom = start(backend, bench, [DEVICE.words, COMPUTER.words], [0, 2])
    loom.push(0, [sio.DISK1, L])
    loom.push(0, [sio.COMPLETE] + st[:3])
    loom.push(2, words(sio.DISK1, sio.STATUS, length=4))
    assert bench.run_until(lambda: len(di.bytes) >= 1, int(20000 * US), every=500)
    loom.push(0, st[3:])
    assert collect(bench, loom, 2, 5, 80) == st + [ACKED | sio.COMPLETE]
    fall, first, rise = check_frame(do, cmd, sio.command_frame(sio.DISK1, sio.STATUS))
    wire = di.after(rise)
    assert [b.value for b in wire] == [sio.ACK, sio.COMPLETE] + sio.data_frame(st)
    check_bytes(di, wire)
    t2 = wire[0].start - rise
    assert sio.T2[0] * US <= t2 <= sio.T2[1] * US, t2
    assert wire[1].start - wire[0].end >= sio.T5[0] * US
    assert loom.pop(0, 2) == record(sio.ACK, sio.STATUS)
    assert bench.contentions == []
    assert loom.badop() == 0


# ============================================================ static checks
def test_checksum_and_frames():
    """The end-around-carry sum (page 218) on hand-worked frames: D1:
    Status is $31 $53 $00 $00 $84; $FF + $FF = $1FE folds to $FF; a
    frame of 128 $FF bytes sums to $FF."""
    assert sio.command_frame(0x31, 0x53) == [0x31, 0x53, 0x00, 0x00, 0x84]
    assert sio.checksum([0xFF, 0xFF]) == 0xFF
    assert sio.checksum([0x80, 0x80]) == 0x01
    assert sio.checksum([0xFF] * 128) == 0xFF
    assert sio.frame_ok(sio.data_frame([1, 2, 3]))
    assert round(1789773 / (2 * (0x28 + 7))) == sio.BAUD_NTSC


def test_sio_programs_assemble_strict_with_every_pair_proved():
    """--strict and no diagnostic; every pair proved for the .tick floor
    of 100 clocks (under the 1193.66 the programs run at); the layouts
    the headers give, with no word shared (they run together on threads
    0 and 2)."""
    for prog, thread, size in ((DEVICE, 0, 182), (COMPUTER, 2, 173)):
        assert prog.diagnostics == []
        report = prog.deadlines[thread]
        assert report.period == 100
        assert report.pairs and not report.infeasible and not report.unbounded
        assert report.worst_slack >= 0
        assert prog.threads[thread].size == size
    assert sorted(DEVICE.words) == list(range(0, 182))
    assert sorted(COMPUTER.words) == list(range(0x100, 0x100 + 173))
    assert (DEVICE.symbols["FRAME"], DEVICE.symbols["BUF"]) == (0xD8, 0xE0)
    assert (COMPUTER.symbols["TMO"], COMPUTER.symbols["BUF"]) == (0x1DF, 0x1E0)
    assert TICK[0] >= 100
