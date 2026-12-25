"""L3-SMBUS on the model and the RTL: firmware/smbus_device.loom.

The device program runs in thread 0 (device A, SDA on BIDIR1) and, for the
ARP scenarios, also in thread 2 (device B, SDA on BIDIR5); SCL is BIDIR0
for both. ``WireNet`` joins the two SDA pins into one board wire with a
pull-up. ``tools.protomodels.smbus.SmbusHost`` is the host, timed by the
SMBus specification 3.1, Table 2 (100 kHz class: SCL low 214, high 241
clocks at 45.45 MHz; 400 kHz class: low 60, high 54), with SDA changing in
the clock SCL falls (tHD:DAT 0); every bit the device drives must be on SDA
tSU:DAT before the rise (the specification has no tVD) and stay until the
fall. ``SmbusDevice`` (the same module) is a second, model ARP device.

What is expected comes from the specification (PEC = CRC-8/SMBUS over the
whole message, 6.4; the protocols of 6.5; ARP of 6.6.3; the timeout window
of Table 2 and 4.2.2) and from the program header (the command map, the
data block, the illustrative UDIDs), never from what the model or the RTL
did.

The RTL runs the 400 kHz class (Table 2's other column, which the program
meets) to keep the clock count down, and its timeout scenario shortens the
device's tick from 45450 clocks (1 ms) to 32 clocks by rewriting the data
block's TICK word before RUN; the 100 kHz rate and the real 25 to 35 ms
timeout run on the model (``model_only``).
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels.i2c import I2cMonitor
from tools.protomodels.smbus import (CLOCK, BusTiming, SmbusDevice, SmbusHost, WireNet,
                                     pec, pec_ok, udid_bytes)
from tools.tests.fw_backend import model_only

ISA = load()
PROGRAM = REPO / "firmware" / "smbus_device.loom"
BLOCK_A, BLOCK_B = 0x180, 0x1C0          # the data blocks (program header)
TICKW, UDID = 0, 9                       # offsets in a block
ADDR_A, ADDR_B = 0x30, 0x31              # default slave addresses (image)
UDID_A = 0x81081234_4C4D0005_00000000_00000001     # program header
UDID_B = 0x81081234_4C4D0005_00000000_00000000
TMO = 30                                 # timeout in ticks (program header)
STARTUP = 400


def program():
    return assemble_file(PROGRAM, isa=ISA, strict=True)


def setup(backend, rate=400_000, two=False, tick=None, model_dev=None):
    """Load and run the device(s); put a host and a monitor on the bus."""
    kwargs = dict(pullups=0b100011)
    if backend.name == "model":
        kwargs.update(features=("FIFO", "BE", "DMEM"), imem_words=512)
    bench = backend.bench(**kwargs)
    words = dict(program().words)
    if tick is not None:
        words[BLOCK_A + TICKW] = tick
        words[BLOCK_B + TICKW] = tick
    loom = backend.loom(bench, isa=ISA)
    loom.load(words)
    loom.run(0)
    bench.step(STARTUP)
    sda = ["BIDIR1"]
    if two:
        loom.run(2)                      # after thread 0: OD_MASK is read-modify-write
        bench.step(STARTUP)
        sda = ["BIDIR1", "BIDIR5"]
        bench.add(WireNet(sda))
    host = bench.add(SmbusHost("BIDIR0", sda, rate=rate))
    mon = bench.add(I2cMonitor("BIDIR0", "BIDIR1"))
    resp = bench.add(Response("BIDIR0", sda))
    return bench, loom, host, mon, resp


class Response:
    """The latest the chip moves an SDA pin after an SCL fall, in clocks
    (its own drive, ``uio_oe`` and ``uio_out``, not the wired line)."""

    def __init__(self, scl, sdas):
        from tools.protomodels.bench import pad_of
        self.scl = pad_of(scl)
        self.mask = sum(1 << pad_of(p)[1] for p in sdas)
        self.prev_scl, self.prev_low, self.fall = 1, 0, None
        self.worst = 0

    def drive(self, drive, cycle):
        pass

    def observe(self, lines):
        scl = lines.get(self.scl)
        low = lines.uio_oe & ~lines.uio_out & self.mask
        if self.prev_scl and not scl:
            self.fall = lines.cycle
        if low != self.prev_low and not scl and self.fall is not None:
            self.worst = max(self.worst, lines.cycle - self.fall)
        self.prev_scl, self.prev_low = scl, low


def run(bench, host, tr, budget=None):
    t = host.t
    budget = budget or 40 * 9 * t.period + 20_000
    assert bench.run_until(lambda: tr.done, budget, every=16), \
        "transaction not finished: %r" % (tr,)
    return tr


def clean(bench, host, resp):
    assert host.violations == [], host.violations[:5]
    assert bench.contention_free()
    assert resp.worst <= host.t.vd, (resp.worst, host.t.vd)


# ------------------------------------------------------------- the program
def test_smbus_device_assembles_strict_with_no_diagnostic():
    """L2-DEADLINE: the host owns SCL; the timed waits run against SETD
    deadlines and there is no WAITD, so there is no pair to prove. Code in
    0x000..0x0FF and 0x100..0x17F (thread 2's entry first), data blocks in
    thread 3's quarter."""
    p = program()
    assert p.diagnostics == []
    code = [a for a in p.words if a < BLOCK_A]
    assert max(code) < BLOCK_A and 0x100 in code
    assert sorted(a for a in p.words if a >= BLOCK_A) == list(range(BLOCK_A, 0x200))
    assert p.words[BLOCK_A + 8] == 0x11
    assert [p.words[BLOCK_A + UDID + i] for i in range(16)] == udid_bytes(UDID_A)
    assert [p.words[BLOCK_B + UDID + i] for i in range(16)] == udid_bytes(UDID_B)


def test_smbus_pec_is_the_catalogue_crc8():
    """6.4.1.3: x^8+x^2+x+1, init 0, MSB first; RevEng CRC-8/SMBUS check."""
    assert pec(b"123456789") == 0xF4
    assert pec([0x5A, 0x03, 0xA5, pec([0x5A, 0x03, 0xA5])]) == 0


# ------------------------------------------------- one device, the protocols
def test_smbus_byte_with_pec_and_a_bad_pec(backend):
    """Write Byte and Read Byte with PEC (6.5.4, 6.5.5); a Write Byte whose
    PEC is wrong is NACKed at the PEC and not applied (6.4.1). The
    gate-level candidate: three short transactions at 400 kHz."""
    bench, loom, host, mon, resp = setup(backend)
    tr = run(bench, host, host.write_byte(ADDR_A, 0x03, 0xA5))
    assert tr.acks == [True] * 4
    tr = run(bench, host, host.write_byte(ADDR_A, 0x03, 0x5A, bad_pec=True))
    assert tr.acks == [True, True, True, False]
    tr = run(bench, host, host.read_byte(ADDR_A, 0x03))
    assert tr.acks == [True] * 3 and tr.data[0] == 0xA5 and pec_ok(tr)
    clean(bench, host, resp)
    assert mon.kinds().count("rstart") == 1


@model_only("the 100 kHz twin of the byte and word scenarios, 4x the clocks")
def test_smbus_all_protocols_100k(backend):
    _all_protocols(backend, 100_000)


@model_only("covered on the RTL by the byte, ARP and timeout scenarios")
def test_smbus_all_protocols_400k(backend):
    _all_protocols(backend, 400_000)


def _all_protocols(backend, rate):
    bench, loom, host, mon, resp = setup(backend, rate)
    tr = run(bench, host, host.write_word(ADDR_A, 0x14, 0xBEEF))    # R[4], R[5]
    assert tr.acks == [True] * 5
    tr = run(bench, host, host.read_word(ADDR_A, 0x14))
    assert tr.data[:2] == [0xEF, 0xBE] and pec_ok(tr)                # low byte first
    tr = run(bench, host, host.read_byte(ADDR_A, 0x05))
    assert tr.data[0] == 0xBE and pec_ok(tr)
    tr = run(bench, host, host.block_write(ADDR_A, 0x20, [1, 2, 3, 4, 5]))
    assert tr.acks == [True] * 9
    tr = run(bench, host, host.block_read(ADDR_A, 0x20))
    assert tr.data[:6] == [5, 1, 2, 3, 4, 5] and pec_ok(tr)
    tr = run(bench, host, host.process_call(ADDR_A, 0x30, 0x1234))
    assert tr.acks == [True] * 5 and tr.data[:2] == [0xCB, 0xED] and pec_ok(tr)
    tr = run(bench, host, host.write_byte(ADDR_A, 0x07, 0x42, use_pec=False))
    assert tr.acks == [True] * 3                                     # applied at STOP
    tr = run(bench, host, host.read_byte(ADDR_A, 0x07, use_pec=False))
    assert tr.data == [0x42]
    tr = run(bench, host, host.block_write(ADDR_A, 0x20, [9, 9], bad_pec=True))
    assert tr.acks[-1] is False
    tr = run(bench, host, host.block_read(ADDR_A, 0x20))
    assert tr.data[0] == 0 and pec_ok(tr)                            # header: emptied
    tr = run(bench, host, host.write_byte(ADDR_A, 0x40, 0))          # no such command
    assert tr.acks == [True, False]
    tr = run(bench, host, host.write_byte(0x50, 0x00, 0))            # another address
    assert tr.acks == [False]
    clean(bench, host, resp)


# ------------------------------------------------------------------- ARP
def udid_of(tr):
    return int.from_bytes(bytes(tr.data[1:17]), "big")


def test_smbus_arp_two_loom_devices(backend):
    """6.6.3: two Loom devices (threads 0 and 2, one copy of the code)
    whose UDIDs differ only in the last bit. Prepare to ARP; Get UDID: both
    send, device A loses at the last bit (it sent 1, the line read 0) and
    device B's UDID and address come back whole, with a right PEC; Assign
    Address moves B; the next Get UDID returns A; after A's assignment no
    device answers Get UDID (AR set: the command byte is NACKed). Both then
    answer at their new addresses and not at the old ones."""
    bench, loom, host, mon, resp = setup(backend, two=True)
    tr = run(bench, host, host.prepare_to_arp())
    assert tr.acks == [True] * 3
    tr = run(bench, host, host.get_udid())
    assert tr.data[:18] == [0x11] + udid_bytes(UDID_B) + [(ADDR_B << 1) | 1]
    assert pec_ok(tr)
    tr = run(bench, host, host.assign_address(UDID_B, 0x40))
    assert tr.acks == [True] * 21
    tr = run(bench, host, host.get_udid())
    assert tr.data[:18] == [0x11] + udid_bytes(UDID_A) + [(ADDR_A << 1) | 1]
    assert pec_ok(tr)
    tr = run(bench, host, host.assign_address(UDID_A, 0x41))
    assert tr.acks == [True] * 21
    tr = run(bench, host, host.get_udid())
    assert tr.acks == [True, False]
    tr = run(bench, host, host.write_byte(0x40, 0x01, 0xB0))
    assert tr.acks == [True] * 4
    tr = run(bench, host, host.read_byte(0x41, 0x01))
    assert tr.acks == [True] * 3 and tr.data[0] == 0 and pec_ok(tr)
    tr = run(bench, host, host.write_byte(ADDR_A, 0x01, 0))
    assert tr.acks == [False]
    clean(bench, host, resp)


@model_only("a Loom device against the model ARP device at 100 kHz: model only")
def test_smbus_arp_against_a_model_device(backend):
    """The Loom device (thread 0) and ``SmbusDevice`` with a lower UDID:
    the model wins the first Get UDID, the Loom device the second. An
    Assign Address with another UDID is NACKed at the first differing byte;
    one with a wrong PEC is NACKed at the PEC and changes nothing (6.6.3.5
    note 8). A directed Get UDID (Table 10: odd command, address << 1 | 1)
    returns the UDID even with AR set; Reset Device sends the device back to
    its default address."""
    bench, loom, host, mon, resp = setup(backend, rate=100_000)
    other = bench.add(SmbusDevice("BIDIR0", "BIDIR1", UDID_B))
    run(bench, host, host.prepare_to_arp())
    tr = run(bench, host, host.get_udid())
    assert udid_of(tr) == UDID_B and tr.data[17] == 0xFF and pec_ok(tr)
    run(bench, host, host.assign_address(UDID_B, 0x22))
    assert other.addr == 0x22
    tr = run(bench, host, host.get_udid())
    assert udid_of(tr) == UDID_A and pec_ok(tr)
    tr = run(bench, host, host.assign_address(UDID_A ^ (1 << 64), 0x23))
    assert tr.acks == [True] * 10 + [False]         # UDID byte 8 differs
    tr = run(bench, host, host.assign_address(UDID_A, 0x23, bad_pec=True))
    assert tr.acks == [True] * 20 + [False]
    tr = run(bench, host, host.read_byte(ADDR_A, 0x00))
    assert tr.acks == [True] * 3                    # still at the default
    tr = run(bench, host, host.assign_address(UDID_A, 0x23))
    assert tr.acks == [True] * 21
    tr = run(bench, host, host.block_read(0x61, (0x23 << 1) | 1))
    assert udid_of(tr) == UDID_A and tr.data[17] == (0x23 << 1) | 1 and pec_ok(tr)
    tr = run(bench, host, host.send_byte(0x61, 0x02))   # Reset Device (general)
    assert tr.acks == [True] * 3
    tr = run(bench, host, host.read_byte(ADDR_A, 0x00))
    assert tr.acks == [True] * 3
    assert other.lost == 0                          # it won; the Loom device lost
    clean(bench, host, resp)


# --------------------------------------------------------------- timeout
class SdaRelease:
    """The cycle the chip lets go of an SDA pin it was pulling low."""

    def __init__(self, sda):
        from tools.protomodels.bench import pad_of
        self.bit = 1 << pad_of(sda)[1]
        self.prev = 0
        self.releases = []

    def drive(self, drive, cycle):
        pass

    def observe(self, lines):
        low = lines.uio_oe & ~lines.uio_out & self.bit
        if self.prev and not low:
            self.releases.append(lines.cycle)
        self.prev = low


def _held_read(bench, host, hold):
    """Read Byte of R[3] (0x00, so the device drives SDA low for its first
    bit) with SCL held low ``hold`` clocks right after the read address."""
    from tools.protomodels.smbus import rd, wr
    rel = bench.add(SdaRelease("BIDIR1"))
    tr = host._q([("start", None), ("write", wr(ADDR_A)), ("write", 0x03),
                  ("start", None), ("write", rd(ADDR_A)), ("hold", hold)])
    run(bench, host, tr, budget=hold + 50_000)
    assert tr.acks == [True] * 3
    after = [c for c in rel.releases if c > tr.hold_start]
    assert after, "the device never let go of SDA"
    return after[0] - tr.hold_start


@model_only("the real 1 ms tick: 1.4 M clocks of SCL held low")
def test_smbus_timeout_real_window(backend):
    """Table 2 note 3 and 4.2.2: SCL held low 40 ms while the device drives
    a 0. The device lets go of SDA between tTIMEOUT,MIN (25 ms) and
    tTIMEOUT,MAX (35 ms) after the fall, and answers the next message."""
    bench, loom, host, mon, resp = setup(backend, rate=100_000)
    t = host.t
    dt = _held_read(bench, host, int(40e-3 * CLOCK))
    assert t.timeout_min <= dt <= t.timeout_max, (dt, t.timeout_min, t.timeout_max)
    tr = run(bench, host, host.read_byte(ADDR_A, 0x03))
    assert tr.acks == [True] * 3 and tr.data[0] == 0 and pec_ok(tr)


def test_smbus_timeout_scaled(backend):
    """The same on a 32-clock tick (the test rewrites the TICK word): by
    SEMANTICS 4 and 6.4 the deadline SETD sets at the fall is reached after
    TMO - 1 to TMO ticks; it is set up to 8 slots after the fall and the
    release follows 3 slots after it is reached (64 clocks allowed). Then the
    device answers the next message."""
    tick = 32
    bench, loom, host, mon, resp = setup(backend, tick=tick)
    dt = _held_read(bench, host, 3 * TMO * tick)
    assert (TMO - 1) * tick <= dt <= TMO * tick + 64, dt
    tr = run(bench, host, host.read_byte(ADDR_A, 0x03))
    assert tr.acks == [True] * 3 and tr.data[0] == 0 and pec_ok(tr)


# ================================================================ the host
HOST_PROGRAM = REPO / "firmware" / "smbus_host.loom"
OP_START, OP_WRITE, OP_READ, OP_STOP, OP_PEC, OP_CRC, OP_TICK = range(1, 8)


class HostOps:
    """The PC side of smbus_host.loom: one INQ word per bus operation, one
    OUTQ word back (the program header's table)."""

    def __init__(self, loom):
        self.loom = loom

    def op(self, op, arg=0):
        self.loom.push(0, [(op << 8) | (arg & 0xFF)])
        word = self.loom.pop(0, 1)[0]
        assert word >> 8 == (OP_WRITE if op == OP_PEC else op), hex(word)
        return word & 0xFF

    def write(self, byte):
        return self.op(OP_WRITE, byte) == 1

    def message(self, addr, writes, nread=0, use_pec=True, bad_pec=False):
        """START, address W, ``writes``; then a repeated START and ``nread``
        bytes (+ the PEC) if ``nread``, else the PEC (+1 if ``bad_pec``).
        Returns (acks, data, crc after the read PEC)."""
        acks, data, crc = [], [], None
        self.op(OP_START)
        for b in [addr << 1] + list(writes):
            acks.append(self.write(b))
        if nread:
            self.op(OP_START)
            acks.append(self.write((addr << 1) | 1))
            n = nread + int(use_pec)
            data = [self.op(OP_READ, int(i + 1 < n)) for i in range(n)]
            crc = self.op(OP_CRC)
        elif use_pec:
            if bad_pec:
                p = self.op(OP_CRC) ^ 1
                acks.append(self.write(p))
            else:
                acks.append(self.op(OP_PEC) == 1)
        self.op(OP_STOP)
        return acks, data, crc

    def block_read(self, addr, cmd):
        self.op(OP_START)
        acks = [self.write(addr << 1), self.write(cmd)]
        self.op(OP_START)
        acks.append(self.write((addr << 1) | 1))
        count = self.op(OP_READ, 1)
        data = [count] + [self.op(OP_READ, 1) for _ in range(count)]
        data.append(self.op(OP_READ, 0))                # the PEC, NACKed
        crc = self.op(OP_CRC)
        self.op(OP_STOP)
        return acks, data, crc


def setup_host(backend, devices, tick=None, rate=100_000):
    bench = backend.bench(pullups=0b11, **({"features": ("FIFO", "BE")}
                                           if backend.name == "model" else {}))
    loom = backend.loom(bench, isa=ISA)
    loom.load(dict(assemble_file(HOST_PROGRAM, isa=ISA, strict=True).words))
    loom.run(0)
    bench.step(200)
    devs = [bench.add(SmbusDevice("BIDIR0", "BIDIR1", u, addr=a)) for u, a in devices]
    timing = bench.add(BusTiming("BIDIR0", "BIDIR1", rate=rate))
    ops = HostOps(loom)
    if tick is not None:
        ops.op(OP_TICK, tick)
    return bench, ops, devs, timing


def test_smbus_host_assembles_strict_with_every_pair_proved():
    """L2-DEADLINE: the bit schedule is proved at 60 clocks a tick, the
    fastest the PC may set; 136 words, 8 of them in thread 1's quarter."""
    p = assemble_file(HOST_PROGRAM, isa=ISA, strict=True)
    assert p.diagnostics == []
    report = p.deadlines[0]
    assert report.period == 60 and report.pairs
    assert not report.infeasible and not report.unbounded and report.worst_slack >= 0
    assert sorted(p.words) == list(range(136))


def test_smbus_host_byte_and_pec_to_a_model_device(backend):
    """The host program against ``SmbusDevice`` at 0x22, at the 400 kHz
    class (tick 60 clocks, the RTL's rate): Write Byte with PEC, a bad PEC
    NACKed by the device, Read Byte with the device's PEC checked by the
    CRC unit (0 after it). Every interval on the wire meets Table 2."""
    bench, ops, (dev,), timing = setup_host(backend, [(UDID_B, 0x22)], tick=60,
                                            rate=400_000)
    acks, _, _ = ops.message(0x22, [0x05, 0x6C])
    assert acks == [True] * 4 and dev.regs[5] == 0x6C
    acks, _, _ = ops.message(0x22, [0x05, 0x11], bad_pec=True)
    assert acks == [True, True, True, False] and dev.regs[5] == 0x6C
    acks, data, crc = ops.message(0x22, [0x05], nread=1)
    assert acks == [True] * 3 and data[0] == 0x6C
    assert data[1] == pec([0x44, 0x05, 0x45, 0x6C]) and crc == 0
    assert timing.violations() == [], timing.violations()[:5]
    assert bench.contention_free()


@model_only("ARP enumeration through the host program: about 100 bus bytes")
def test_smbus_host_enumerates_two_model_devices(backend):
    """The PC runs the ARP enumeration (6.6.3.11's order) through the host
    program at 100 kHz: Prepare to ARP, then Get UDID and Assign Address
    until Get UDID is NACKed. Two ``SmbusDevice`` with UDIDs differing in
    the last bit: the lower (B) comes first. Every PEC the devices send is
    checked by the CRC unit; Table 2 holds on the wire."""
    bench, ops, devs, timing = setup_host(backend, [(UDID_A, None), (UDID_B, None)])
    acks, _, _ = ops.message(0x61, [0x01])
    assert acks == [True] * 3
    found = []
    for new in (0x40, 0x41, 0x42):
        ops.op(OP_START)
        a = [ops.write(0xC2), ops.write(0x03)]
        if not a[1]:
            ops.op(OP_STOP)
            break
        ops.op(OP_START)
        a.append(ops.write(0xC3))
        count = ops.op(OP_READ, 1)
        body = [ops.op(OP_READ, 1) for _ in range(count)]
        ops.op(OP_READ, 0)                                # the PEC
        assert ops.op(OP_CRC) == 0 and count == 0x11
        ops.op(OP_STOP)
        udid = int.from_bytes(bytes(body[:16]), "big")
        found.append(udid)
        acks, _, _ = ops.message(0x61, [0x04, 0x11] + body[:16] + [new << 1])
        assert acks == [True] * 21
    assert found == [UDID_B, UDID_A]
    assert [d.addr for d in devs] == [0x41, 0x40]
    assert timing.violations() == [], timing.violations()[:5]
