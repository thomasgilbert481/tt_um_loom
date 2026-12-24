"""L3-DXL on the model and the RTL: firmware/dxl_servo.loom, a ROBOTIS
DYNAMIXEL Protocol 2.0 servo on the one half-duplex wire, and
dxl_master.loom, the main controller.

DYNAMIXEL Protocol 2.0: half-duplex UART 8N1, idle high, held by a
pull-up while no one drives. Packets are FF FF FD 00, ID, a 16-bit length,
the instruction, the parameters (byte-stuffed) and a CRC-16/UMTS, low
byte first; the servo answers after its Return Delay Time (2 us units).
``tools.protomodels.dynamixel`` is the reference model, written from the
ROBOTIS e-Manual ("DYNAMIXEL Protocol 2.0", "CRC Calculation", the
XM430-W210 control table) and the RevEng CRC catalogue, which its
docstring cites. Expected values come from those sources through the
model (the e-Manual's example packets byte for byte), from the program's
header (the settings, the report word, the table layout, the answer delay)
and from SEMANTICS (slots of 4 clocks, the two-flop input synchroniser, the
tick restart on a TICK_INT write), never from what the model or the RTL
did.

Clocks. Every scenario runs at the signed-off clock, 45.45 MHz (22 ns).
The program's tick is half a bit; its deadline pairs are proved for ticks
of 60 clocks or more. The real rates run on the model: 57600 baud (the
default, a half-bit of 394.57 clocks) with the default Return Delay Time
of 250 (500 us), and 115200. The RTL runs a scaled bit time, 128 clocks a
bit (355 kbit/s, not a DYNAMIXEL rate: the RTL cannot afford 7,900 clocks
a byte), with a Return Delay Time of 40 (80 us), and the byte-to-byte
limit at its real 1.5 ms. 1 Mbit/s (45.45 clocks a bit) is under the
program's shortest bit and is not offered (the program's header says why).

The bench has a pull-up on BIDIR0; the model controller drives push-pull
while it sends and lets go after its last stop bit, as the e-Manual's
direction-switch example does.

The two programs need 456 and 288 words, so they cannot share an image:
each runs against a model of the other (``DxlController`` and
``DxlServo``). The RTL runs three scenarios: a WRITE whose data holds FF
FF FD (stuffed on the wire) and a READ of it back (the status stuffed by
the program), every answer edge and the Return Delay Time measured; a
packet with a bad CRC (error 0x03), another servo's packet (silence), a
broadcast WRITE of the LED (executed, silent, the LED pin set) and the
e-Manual's broadcast PING; and the master's PING, stuffed WRITE and READ
against the model servo. The rest run on the model.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import dynamixel as dxl
from tools.protomodels.bench import Lines, Model, pad_of
from tools.protomodels.dynamixel import DxlController
from tools.tests.fw_backend import model_only

ISA = load()
IMEM = 512
FW = REPO / "firmware"
SERVO = assemble_file(FW / "dxl_servo.loom", isa=ISA, imem_words=IMEM, strict=True)

CLOCK = 1e9 / 22                # 45.45 MHz, the signed-off clock
US = CLOCK / 1e6                # clocks a microsecond
TAB = 0x001                     # data memory (header)
SET = TAB + 23 + 12             # T2I, T2F, GAPW
T2US = (90, 233)                # the 2-us tick at 45.45 MHz (header)
RTL_BIT = 128                   # the scaled RTL bit, clocks
TABLE_ADDRS = [a for a, _, _ in dxl.ITEMS]      # TAB order (header)


def half_bit(baud):
    """TICK_INT, TICK_FRAC for half a bit at ``baud``, and the bit in clocks."""
    h = CLOCK / baud / 2
    i = int(h)
    return i, int(round((h - i) * 256)), 2 * (i + int(round((h - i) * 256)) / 256)


def gap_ticks(bit):
    """The byte-to-byte limit, 1.5 ms, in half-bit ticks counted from the
    middle of a stop bit (header: half a bit more than the idle time)."""
    return int(dxl.BYTE_GAP_US * US / (bit / 2)) + 2


class PinLog(Model):
    """Records every change of one pad (the LED)."""

    def __init__(self, pin):
        self.pad = pad_of(pin)
        self.level = None
        self.changes = []

    def observe(self, lines: Lines) -> None:
        v = lines.get(self.pad)
        if v != self.level:
            self.changes.append((lines.cycle, v))
            self.level = v


def features(backend, **kwargs):
    """FIFOs, the bit engine and LD/ST with the 512-word memory on the
    model; the RTL has all of them. A pull-up on BIDIR0."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "BE", "BEENC", "DMEM"),
                             imem_words=IMEM, pullups=1, **kwargs)
    return backend.bench(pullups=1, **kwargs)


class Rig:
    """dxl_servo on thread 0, a model controller on BIDIR0, a log of LED."""

    def __init__(self, backend, baud=dxl.BAUD, tick=None, table=None):
        if tick is None:
            ti, tf, bit = half_bit(baud)
        else:
            (ti, tf), bit = tick, 2 * (tick[0] + tick[1] / 256)
        self.bit = bit
        self.table = dxl.ControlTable(**(table or {}))   # the reference servo
        image = dict(SERVO.words)
        for k, a in enumerate(TABLE_ADDRS):
            ro = 0x100 if a in self.table.ro else 0
            image[TAB + k] = self.table.value[a] | ro
        image[SET + 0], image[SET + 1] = T2US
        image[SET + 2] = gap_ticks(bit)
        self.bench = features(backend)
        self.ctl = self.bench.add(DxlController("BIDIR0", CLOCK / baud if tick is None else bit))
        self.led = self.bench.add(PinLog("OUT0"))
        self.loom = backend.loom(self.bench, isa=ISA)
        self.loom.load(image)
        self.loom.write_csr(0, "TICK_INT", ti)
        self.loom.write_csr(0, "TICK_FRAC", tf)
        self.loom.run([0], exclusive=True)
        self.bench.step(int(4 * bit))

    def exchange(self, pkt, gaps=None):
        """Send ``pkt``; the reference servo says what should come back.
        Run until that many bytes have come or the time they would take
        has passed (plus the Return Delay Time and 4 bits)."""
        expect, rep = dxl.respond(self.table, pkt)
        n = len(expect) if expect else 0
        end = self.ctl.send(pkt, gaps=gaps)
        rdt = self.table.rdt * dxl.RDT_UNIT_US * US
        budget = int(end - self.bench.cycle + rdt + (10 * n + 4) * self.bit)
        if n:
            self.bench.run_until(lambda: len(self.ctl.answer_bytes()) >= n,
                                 budget, every=100)
        else:
            self.bench.step(budget)
        self.bench.step(int(2 * self.bit))
        return end, expect, rep

    def table_words(self):
        """TAB read with the thread halted, then run again (the program is
        in its hunt loop, waiting for a start bit)."""
        self.loom.halt([0])
        words = self.loom.read_imem(TAB, len(TABLE_ADDRS))
        self.loom.run([0])
        return {a: w & 0xFF for a, w in zip(TABLE_ADDRS, words)}


# Edge placement (SEMANTICS 2 and 4): an OUT lands 6 to 9 clocks after its
# tick (the WAITD completes 0 to 3 clocks after it, the OUT is the next
# slot, the pad changes 2 clocks after its X cycle); the first start edge
# is the OEP 8 clocks after the restart (two slots after the TICK_FRAC
# write commits), and a fractional tick sits within a clock of the ideal
# grid: measured against the grid that starts at the first start edge,
# every edge is within 2 + 1 + 1 clocks.
EDGE = 4
# The Return Delay Time (header): from the end of the last stop bit of the
# instruction to the first start edge of the status. The controller's
# edges land on whole clocks (half a clock either way of its ideal grid).
# The last start edge reaches the thread through the two-flop
# synchroniser 2 clocks after the pad, the WAITP sees it at its next X
# cycle (0 to 3 more) and the TICK_INT write in the slot after commits 6
# clocks after that: the receive grid starts 8 to 11 clocks late, and its
# twentieth half-bit tick, the end of the stop bit, lands within a clock
# of 20 half-bits after that. The WAITD 1 there completes 0 to 3 clocks
# after its tick and the TICK_FRAC write that restarts the 2-us tick
# commits 10 clocks after that X cycle: the anchor. The deadline tick
# comes RDT * 90.910 clocks after it (TICK 90 + 233/256), on the first
# whole clock (up to 1 more; 2 us is 90.909 clocks, so 0.27 clocks more
# at RDT 254); its WAITD 0 completes 0 to 3 clocks after, and the first
# start edge is the OEP 18 clocks after that X cycle. In all 35.5 to 47.8
# clocks late: allowed 0 to 48 (1.06 us, about half a unit).
RDT_LATE = 48


def check_answer(rig, end, expect):
    """The answer is ``expect``, framed, back to back on one bit grid
    (every edge within EDGE of it), its first start edge RDT * 2 us after
    the end of the instruction's last stop bit (0 to RDT_LATE clocks
    late), the wire released after it and never driven both ways."""
    wire = rig.ctl.answer_bytes()
    assert [b.value for b in wire] == expect
    assert all(b.framing_ok for b in wire)
    p = dxl.parse(expect)
    assert p is not None and p.crc_ok
    rdt = rig.table.rdt * dxl.RDT_UNIT_US * US
    delay = wire[0].start - end
    assert rdt <= delay <= rdt + RDT_LATE, (delay, rdt)
    for b in wire:
        offs = rig.ctl.wire.edge_offsets(wire[0], b)
        assert all(abs(o) <= EDGE for o in offs), offs
    assert rig.bench.contentions == []
    assert rig.bench.lines.uio_oe & 1 == 0
    return delay - rdt


def report(rig, n=1):
    return rig.loom.pop(0, n)


def test_dxl_crc_and_examples():
    """The model against the RevEng catalogue's CRC-16/UMTS check value,
    the CRC the program's CRC_INIT holds (the header's), and the
    e-Manual's example packets rebuilt byte for byte."""
    assert dxl.crc16(b"123456789") == 0xFEE8
    assert dxl.crc16(dxl.HEADER) == 0x0E28
    assert dxl.ping(1) == dxl.PING_EXAMPLE
    assert dxl.ping(dxl.BROADCAST) == dxl.PING_BCAST_EXAMPLE
    assert dxl.status(1, 0, [0x06, 0x04, 0x26]) == dxl.PING_STATUS_EXAMPLE
    assert dxl.read(1, 132, 4) == dxl.READ_EXAMPLE
    assert dxl.status(1, 0, [0xA6, 0, 0, 0]) == dxl.READ_STATUS_EXAMPLE
    assert dxl.write(1, 116, dxl.le(512, 4)) == dxl.WRITE_EXAMPLE
    assert dxl.status(1) == dxl.WRITE_STATUS_EXAMPLE
    assert dxl.stuff([0xFF, 0xFF, 0xFD, 0xFF, 0xFF, 0xFD]) == \
        [0xFF, 0xFF, 0xFD, 0xFD, 0xFF, 0xFF, 0xFD, 0xFD]
    body = [0xFF, 0xFF, 0xFD, 0xFD, 0xFF, 0xFF, 0xFF, 0xFD, 0x00]
    assert dxl.unstuff(dxl.stuff(body)) == body


@model_only("the real default rate and delay; the RTL runs the same PING scaled")
def test_dxl_ping_example_57600(backend):
    """57600 baud, Return Delay Time 250: the e-Manual's PING example
    (ID 1) gets its example status byte for byte (model number 1030,
    firmware 38), 500 us after the instruction; report 0x2001."""
    rig = Rig(backend)
    end, expect, _ = rig.exchange(dxl.PING_EXAMPLE)
    assert expect == dxl.PING_STATUS_EXAMPLE
    check_answer(rig, end, expect)
    assert report(rig) == [0x2001]
    assert rig.loom.badop() == 0


RTL_TICK = (64, 0)              # half of the 128-clock RTL bit
RTL_RDT = 40                    # 80 us: the work fits (header, Timing)
STUFFED = [0xFF, 0xFF, 0xFD, 0x00]              # goal position 0x00FDFFFF


def test_dxl_stuffed_write_then_read(backend):
    """Scaled bit, Return Delay Time 40: a WRITE of goal position (116)
    whose four bytes are FF FF FD 00 goes out stuffed (FF FF FD FD 00,
    LEN 10) and is answered with the plain 4-byte status; the table holds
    0x00FDFFFF. A READ of it back is answered with the stuffed status (LEN
    9, the CRC over the stuffed bytes). Every answer edge on the bit grid,
    both Return Delay Times measured; reports 0x2003, 0x2002."""
    rig = Rig(backend, tick=RTL_TICK, table={"rdt": RTL_RDT})
    pkt = dxl.write(1, dxl.ADDR_GOAL, STUFFED)
    assert pkt[5] == 10 and pkt[10:15] == [0xFF, 0xFF, 0xFD, 0xFD, 0x00]
    end, expect, _ = rig.exchange(pkt)
    assert expect == dxl.WRITE_STATUS_EXAMPLE
    check_answer(rig, end, expect)
    end, expect, _ = rig.exchange(dxl.read(1, dxl.ADDR_GOAL, 4))
    assert expect[5] == 9 and expect[9:14] == [0xFF, 0xFF, 0xFD, 0xFD, 0x00]
    check_answer(rig, end, expect)
    assert report(rig, 2) == [0x2003, 0x2002]
    assert rig.table_words()[dxl.ADDR_GOAL + 2] == 0xFD
    assert rig.table.goal() == 0x00FDFFFF
    assert rig.loom.badop() == 0


def test_dxl_bad_crc_other_id_broadcast(backend):
    """Scaled bit, Return Delay Time 40. A PING to ID 1 with its CRC high
    byte wrong: a status with error 0x03 and no parameters (report
    0x3301). A PING to ID 2: silence (0x8001). A broadcast WRITE of 1 to
    the LED (65): executed, no status, the LED pin set (0x0803). The
    e-Manual's broadcast PING: answered as its example (0x2801)."""
    rig = Rig(backend, tick=RTL_TICK, table={"rdt": RTL_RDT})
    bad = dxl.ping(1)
    bad[-1] ^= 0x10
    end, expect, _ = rig.exchange(bad)
    assert expect == dxl.status(1, dxl.ERR_CRC)
    check_answer(rig, end, expect)
    end, expect, _ = rig.exchange(dxl.ping(2))
    assert expect is None
    assert rig.led.changes[-1][1] == 0
    end, expect, _ = rig.exchange(dxl.write(dxl.BROADCAST, dxl.ADDR_LED, [1]))
    assert expect is None
    assert rig.ctl.answer_bytes() == []
    assert rig.led.changes[-1][1] == 1
    assert end < rig.led.changes[-1][0] < end + RTL_RDT * 2 * US
    end, expect, _ = rig.exchange(dxl.PING_BCAST_EXAMPLE)
    assert expect == dxl.PING_STATUS_EXAMPLE
    check_answer(rig, end, expect)
    assert report(rig, 4) == [0x3301, 0x8001, 0x0803, 0x2801]
    assert rig.loom.badop() == 0


@model_only("the e-Manual's WRITE example at the real rate; the RTL writes and reads scaled")
def test_dxl_write_read_examples_57600(backend):
    """57600 baud, Return Delay Time 250: the e-Manual's WRITE example (512
    to goal position) gets its example status; a READ of goal position
    gets 00 02 00 00; the e-Manual's READ example asks for Present
    Position (132), which this table does not have: an access error, no
    parameters. Reports 0x2003, 0x2002, 0x2702."""
    rig = Rig(backend)
    end, expect, _ = rig.exchange(dxl.WRITE_EXAMPLE)
    assert expect == dxl.WRITE_STATUS_EXAMPLE
    check_answer(rig, end, expect)
    end, expect, _ = rig.exchange(dxl.read(1, dxl.ADDR_GOAL, 4))
    assert dxl.parse(expect).params == [0, 0x00, 0x02, 0x00, 0x00]
    check_answer(rig, end, expect)
    end, expect, _ = rig.exchange(dxl.READ_EXAMPLE)
    assert expect == dxl.status(1, dxl.ERR_ACCESS)
    check_answer(rig, end, expect)
    assert report(rig, 3) == [0x2003, 0x2002, 0x2702]
    assert rig.table_words()[dxl.ADDR_GOAL + 1] == 2


@model_only("a second real rate; the RTL runs the scaled bit")
def test_dxl_ping_read_115200(backend):
    """115200 baud (Baud Rate 2), Return Delay Time 250: PING and a READ
    of the Return Delay Time itself (address 9, one byte: 250)."""
    rig = Rig(backend, baud=115200)
    end, expect, _ = rig.exchange(dxl.ping(1))
    check_answer(rig, end, expect)
    end, expect, _ = rig.exchange(dxl.read(1, dxl.ADDR_RDT, 1))
    assert dxl.parse(expect).params == [0, 250]
    check_answer(rig, end, expect)
    assert report(rig, 2) == [0x2001, 0x2002]


@model_only("table rules; the RTL scenarios cover the paths they share")
def test_dxl_access_and_instruction_errors(backend):
    """Access error (0x07), no parameters, nothing changed: a READ at 14
    (outside the table), a READ of length 0, a WRITE to the model number
    (read-only), a WRITE of 4 bytes at 12 (runs past 13), and, with
    torque on, a WRITE of the ID (EEPROM area); the LED (RAM) can still
    be written then. Instruction error (0x02): a Reboot (0x08), which
    this servo does not implement, and a PING with a parameter."""
    rig = Rig(backend, baud=115200, table={"rdt": 60})
    cases = [
        (dxl.read(1, 14, 1), 0x2702),
        (dxl.read(1, 7, 0), 0x2702),
        (dxl.write(1, 0, [0x12, 0x34]), 0x2703),
        (dxl.write(1, 12, [0, 0, 0, 0]), 0x2703),
        (dxl.write(1, 64, [1]), 0x2003),
        (dxl.write(1, 7, [9]), 0x2703),
        (dxl.write(1, 65, [1]), 0x2003),
        (dxl.instruction(1, 0x08), 0x2208),
        (dxl.instruction(1, dxl.PING, [0]), 0x2201),
    ]
    for pkt, rep in cases:
        end, expect, _ = rig.exchange(pkt)
        check_answer(rig, end, expect)
        assert report(rig) == [rep], hex(rep)
    words = rig.table_words()
    assert words[0] == 1030 & 0xFF and words[dxl.ADDR_ID] == 1
    assert words[dxl.ADDR_TORQUE] == 1 and words[dxl.ADDR_LED] == 1
    assert rig.led.changes[-1][1] == 1


@model_only("Status Return Level paths; the RTL scenarios answer at level 2")
def test_dxl_status_return_level(backend):
    """Status Return Level 1: a WRITE is executed without a status, a
    READ answered. Then level 0 (written over the bus, unanswered): a
    READ gets no status, a PING still does (the e-Manual: always)."""
    rig = Rig(backend, baud=115200, table={"rdt": 60, "srl": 1})
    end, expect, _ = rig.exchange(dxl.write(1, dxl.ADDR_GOAL, [7, 0, 0, 0]))
    assert expect is None and rig.ctl.answer_bytes() == []
    end, expect, _ = rig.exchange(dxl.read(1, dxl.ADDR_GOAL, 1))
    check_answer(rig, end, expect)
    end, expect, _ = rig.exchange(dxl.write(1, dxl.ADDR_SRL, [0]))
    assert expect is None
    assert report(rig, 3) == [0x0003, 0x2002, 0x0003]   # OUTQ holds 4
    end, expect, _ = rig.exchange(dxl.read(1, dxl.ADDR_GOAL, 1))
    assert expect is None and rig.ctl.answer_bytes() == []
    end, expect, _ = rig.exchange(dxl.ping(1))
    check_answer(rig, end, expect)
    assert report(rig, 2) == [0x0002, 0x2001]


@model_only("the 1.5 ms byte gap at the real rate")
def test_dxl_byte_to_byte_gap(backend):
    """57600 baud, Return Delay Time 60: a PING with 1.7 ms of idle before
    its LEN_H byte is dropped (no status, no report: the servo waits for
    the next header); the same PING with 1.3 ms of idle there is
    answered."""
    rig = Rig(backend, table={"rdt": 60})
    end = rig.ctl.send(dxl.ping(1), gaps={6: 1700 * US})
    rig.bench.step(int(end - rig.bench.cycle + 40 * rig.bit))
    assert rig.ctl.answer_bytes() == []
    assert rig.loom.pop_available(0) == []
    end, expect, _ = rig.exchange(dxl.ping(1), gaps={6: 1300 * US})
    check_answer(rig, end, expect)
    assert report(rig) == [0x2001]


@model_only("writes that change the answer; the RTL scenarios cover WRITE")
def test_dxl_write_rdt_and_id(backend):
    """115200 baud, Return Delay Time 100: a WRITE of 50 to it is answered
    100 us after the packet (the new value, not 200 us); a WRITE of 7 to the ID is
    answered from ID 7; then a PING to ID 1 is silent and a PING to ID 7
    answered."""
    rig = Rig(backend, baud=115200, table={"rdt": 100})
    end, expect, _ = rig.exchange(dxl.write(1, dxl.ADDR_RDT, [50]))
    check_answer(rig, end, expect)
    end, expect, _ = rig.exchange(dxl.write(1, dxl.ADDR_ID, [7]))
    assert dxl.parse(expect).ident == 7
    check_answer(rig, end, expect)
    end, expect, _ = rig.exchange(dxl.ping(1))
    assert expect is None and rig.ctl.answer_bytes() == []
    end, expect, _ = rig.exchange(dxl.ping(7))
    check_answer(rig, end, expect)
    assert report(rig, 4) == [0x2003, 0x2003, 0x8001, 0x2001]


# ------------------------------------------------------------ dxl_master
MASTER = assemble_file(FW / "dxl_master.loom", isa=ISA, imem_words=IMEM, strict=True)
M_SET = 0x001                   # TMO, GAPW (dxl_master's header)


class MasterRig:
    """dxl_master on thread 0, a model servo (``dxl.DxlServo``) on BIDIR0."""

    def __init__(self, backend, baud=dxl.BAUD, tick=None, table=None,
                 tmo_us=None, **servo):
        if tick is None:
            ti, tf, bit = half_bit(baud)
        else:
            (ti, tf), bit = tick, 2 * (tick[0] + tick[1] / 256)
        self.bit = bit
        self.servo_table = dxl.ControlTable(**(table or {}))
        rdt_us = self.servo_table.rdt * dxl.RDT_UNIT_US
        tmo = (tmo_us if tmo_us is not None else rdt_us + 200) * US / (bit / 2)
        image = dict(MASTER.words)
        image[M_SET + 0] = int(tmo)
        image[M_SET + 1] = gap_ticks(bit)
        self.bench = features(backend)
        self.servo = self.bench.add(dxl.DxlServo("BIDIR0", bit, US,
                                                 table=self.servo_table, **servo))
        self.loom = backend.loom(self.bench, isa=ISA)
        self.loom.load(image)
        self.loom.write_csr(0, "TICK_INT", ti)
        self.loom.write_csr(0, "TICK_FRAC", tf)
        self.loom.run([0], exclusive=True)
        self.bench.step(int(4 * bit))

    def transact(self, ident, inst, params=(), nres=1):
        """Push one instruction; run until the model servo has heard it
        and finished any answer; pop ``nres`` result words."""
        heard, answered = len(self.servo.heard), len(self.servo.answers)
        self.loom.push(0, [inst << 8 | ident, len(params)] + list(params))
        pkt = dxl.instruction(ident, inst, params)
        self.bench.run_until(lambda: len(self.servo.heard) > heard,
                             int((len(pkt) + 20) * 10 * self.bit), every=100)
        if len(self.servo.answers) > answered:
            self.bench.run_until(lambda: not self.servo.busy,
                                 int(60 * 10 * self.bit + 600 * US), every=100)
        return pkt, self.loom.pop(0, nres), self.servo.heard[heard:]


def check_packet(rig, pkt):
    """The instruction packet on the wire is ``pkt``, framed, back to back
    on one bit grid (every edge within EDGE of the grid of its first start
    edge), and nothing was driven both ways."""
    wire = rig.servo.wire.bytes
    start = [k for k in range(len(wire) - len(pkt) + 1)
             if [b.value for b in wire[k:k + len(pkt)]] == pkt]
    assert start, [b.value for b in wire]
    first = wire[start[-1]]
    for b in wire[start[-1]:start[-1] + len(pkt)]:
        assert b.framing_ok
        offs = rig.servo.wire.edge_offsets(first, b)
        assert all(abs(o) <= EDGE for o in offs), offs
    assert rig.bench.contentions == []


def test_dxl_master_ping_write_read(backend):
    """dxl_master, scaled bit, against a model servo (ID 1, Return Delay
    Time 40): a PING goes out as the e-Manual's example and gets 0x0300,
    ID 1 and the model number and firmware (06 04 26); a WRITE of FF FF
    FD 00 to goal position goes out stuffed (the program stuffs it: LEN
    10) and gets 0x0000, ID 1; a READ of it back gets the stuffed status,
    unstuffed: 0x0400, ID 1, FF FF FD 00. Every packet on the bit grid; the wire let go."""
    rig = MasterRig(backend, tick=RTL_TICK, table={"rdt": RTL_RDT})
    pkt, res, heard = rig.transact(1, dxl.PING, nres=5)
    assert pkt == dxl.PING_EXAMPLE and heard == [pkt]
    check_packet(rig, pkt)
    assert res == [0x0300, 1, 0x06, 0x04, 0x26]
    pkt, res, heard = rig.transact(1, dxl.WRITE, [dxl.ADDR_GOAL, 0] + STUFFED, nres=2)
    assert pkt[5] == 10 and heard == [pkt]
    check_packet(rig, pkt)
    assert res == [0x0000, 1]
    assert rig.servo_table.goal() == 0x00FDFFFF
    pkt, res, heard = rig.transact(1, dxl.READ, [dxl.ADDR_GOAL, 0, 4, 0], nres=6)
    assert rig.servo.answers[-1][9:14] == [0xFF, 0xFF, 0xFD, 0xFD, 0x00]
    assert res == [0x0400, 1] + STUFFED
    assert rig.bench.lines.uio_oe & 1 == 0
    assert rig.loom.badop() == 0


@model_only("the real default rate; the RTL scenario runs the same exchanges scaled")
def test_dxl_master_57600_examples(backend):
    """57600 baud, a model servo with the initial Return Delay Time (250):
    the e-Manual's WRITE example goes out byte for byte and gets 0x0000
    from ID 1; the broadcast PING example gets the servo's status (0x0300,
    ID 1, 06 04 26);
    a broadcast WRITE gets 0xFD00 at once (no status expected) and the
    servo takes it."""
    rig = MasterRig(backend)
    pkt, res, heard = rig.transact(1, dxl.WRITE, [116, 0] + dxl.le(512, 4), nres=2)
    assert pkt == dxl.WRITE_EXAMPLE and heard == [pkt]
    check_packet(rig, pkt)
    assert res == [0x0000, 1]
    pkt, res, heard = rig.transact(dxl.BROADCAST, dxl.PING, nres=5)
    assert pkt == dxl.PING_BCAST_EXAMPLE
    assert res == [0x0300, 1, 0x06, 0x04, 0x26]
    pkt, res, heard = rig.transact(dxl.BROADCAST, dxl.WRITE, [dxl.ADDR_LED, 0, 1])
    assert res == [0xFD00] and heard == [pkt]
    assert rig.servo_table.value[dxl.ADDR_LED] == 1


@model_only("failure paths of the master")
@pytest.mark.parametrize("fault, word", [("mute", 0xFF00), ("corrupt", 0xFE00)])
def test_dxl_master_no_or_bad_status(backend, fault, word):
    """A servo that does not answer: 0xFF00 after the timeout. A servo
    whose status has a bad CRC: 0xFE00. Then a PING to another ID (no
    servo there): 0xFF00."""
    rig = MasterRig(backend, baud=115200, table={"rdt": 50}, **{fault: True})
    pkt, res, heard = rig.transact(1, dxl.PING)
    assert heard == [pkt] and res == [word]
    pkt, res, heard = rig.transact(5, dxl.PING)
    assert res == [0xFF00]
