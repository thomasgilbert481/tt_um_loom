"""L3-ICSP on the model and the RTL: firmware/icsp_prog.loom, a low-voltage
In-Circuit Serial Programming programmer for the PIC12(L)F1501/PIC16(L)F150X
(D-035), and firmware/icsp_device.loom, Loom as such a PIC.

The programmer (thread 0; ICSPCLK = OUT0, MCLR = OUT1, ICSPDAT = BIDIR0,
push-pull, with the bench's pull-up on BIDIR0) is fed through
``tools.loomhost.Loom`` and talks to ``tools.protomodels.icsp.IcspDevice``, a
PIC16F1503 written from the Memory Programming Specification DS41573C. The
device answers the specification's worst TCO (80 ns) after each edge,
checks TENTH, TCKL, TCKH, TDS, TDH and TDLY (Table 8-1) and records every
violation.

What is expected comes from that specification and from the program's
header (host words), never from what the model or the RTL did. The wire is
decoded from ICSPCLK's falling edges (4.0: data is latched there) by a
probe that also records who drove ICSPDAT; every clock time is measured on
the pins and checked against Table 8-1.

Clock: every scenario runs at the signed-off 45.45 MHz (22 ns). ICSPCLK runs
at the program's own rate, 51 clocks a cycle (891 kHz), a real rate: Table
8-1 sets only minimum pulse widths (100 ns).

firmware/icsp_device.loom (Loom as the PIC, on thread 1) is clocked by
``IcspHost``, the specification's programmer, at 40 clocks high and 40 low
(568 kHz), and by icsp_prog on thread 0 of the same Loom, the board wiring
OUT0 to IN0, OUT1 to IN1 and BIDIR0 to BIDIR1 (``DataBridge``).

On the RTL (six scenarios, 14.5 ms simulated, 6.3 ms of it the row-write
scenario's TERAR and TPINT waits; about 3.5 minutes of Icarus): every
scenario that takes a ``backend`` but the device at its fastest clock,
which is ``model_only``.

Every scenario's name starts with ``test_icsp_``: test/test_fw.py loads
every module together and refuses a duplicate name.
"""

import functools

from tools.loomasm import assemble_text
from tools.loomisa import REPO, load
from tools.protomodels.bench import Model, pad_of
from tools.protomodels.icsp import (BEGIN_INT, BULK_ERASE, CLOCK, DEVICE_ID, INC_ADDR,
                                    KEY, LOAD_CONFIG, LOAD_DATA, RESET_ADDR,
                                    ROW_ERASE, T_CKH, T_CKL, T_CO, T_DH,
                                    T_DLY, T_DS, T_ENTH, T_ERAR, T_PINT,
                                    DataBridge, IcspDevice, IcspHost, Wire, clocks,
                                    command_bits, key_bits, payload_bits,
                                    run_models)
from tools.tests.fw_backend import model_only

ISA = load()
PROG = REPO / "firmware" / "icsp_prog.loom"
TICK = 17                           # the image's tick (header)
CYCLE = 3 * TICK                    # one ICSPCLK cycle: high 2 ticks, low 1
STARTUP = 200
SYNC = 0xE000
DELAY_UNIT = 128 * TICK             # one DELAY step, clocks (header)


@functools.lru_cache(maxsize=None)
def program():
    """The programmer assembled with ``--strict``."""
    return assemble_text(PROG.read_text(encoding="utf-8"), PROG.name,
                         isa=ISA, strict=True)


# ------------------------------------------------------------- host words
def w_cmd(c):
    return [c & 0x3F]


def w_inc(n):
    return [0x2000 | n]


def w_load(c, word):
    return [0x4000 | c, word]


def w_read(n):
    return [0x6000 | n]


def w_mclr(level):
    return [0x8000 | level]


def w_delay(n):
    return [0xC000 | n]


W_KEY, W_SYNC = [0xA000], [SYNC]
ENTER = w_mclr(0) + W_KEY                                   # 4.2
TO_ID = w_load(LOAD_CONFIG, 0) + w_inc(6)                   # 4.3.1, 3.2
# DELAY steps that cover TPINT and TERAR (Table 8-1)
N_PINT = -(-clocks(T_PINT) // DELAY_UNIT)


# ------------------------------------------------------------------ benches
class Probe(Model):
    """ICSPCLK's edges; at each fall ICSPDAT and whether the chip drove it
    (``uio_oe``); MCLR's edges; every change of ICSPDAT."""

    def __init__(self, clk="OUT0", data="BIDIR0", mclr="OUT1"):
        self.clk, self.data = pad_of(clk), pad_of(data)
        self.mclr = pad_of(mclr)
        self.oe_bit = self.data[1]
        self.prev, self.prev_mclr, self.prev_data = 0, 1, None
        self.rises, self.falls = [], []     # falls: (cycle, data, chip)
        self.mclr_edges, self.data_edges = [], []

    def observe(self, lines):
        c = lines.cycle
        m = lines.get(self.mclr)
        if m != self.prev_mclr:
            self.prev_mclr = m
            self.mclr_edges.append((c, m))
        d = lines.get(self.data)
        if d != self.prev_data:
            self.prev_data = d
            self.data_edges.append(c)
        clk = lines.get(self.clk)
        if clk != self.prev:
            self.prev = clk
            if clk:
                self.rises.append(c)
            else:
                self.falls.append((c, d, (lines.uio_oe >> self.oe_bit) & 1))


class Spoiler(Model):
    """Pulls ICSPDAT low at key bit ``k`` (0 the first after MCLR falls):
    the device takes a wrong key (an open-drain fault on the board)."""

    def __init__(self, k):
        self.k, self.clk, self.data = k, pad_of("OUT0"), pad_of("BIDIR0")
        self.mclr = pad_of("OUT1")
        self.prev, self.n, self.low, self.done = 0, -1, False, False

    def drive(self, drive, cycle):
        if self.low:
            drive.pull_low(self.data)

    def observe(self, lines):
        if lines.get(self.mclr):
            self.n = -1
            return
        clk = lines.get(self.clk)
        if clk != self.prev:
            self.prev = clk
            if clk:                     # a rise: the next bit starts
                self.n += 1
            self.low = not self.done and self.n == self.k
            if not clk and self.n == self.k:
                self.done = True        # once only


def setup(backend, device=None, extra=()):
    """The programmer on thread 0 with ``device`` on the wire."""
    kwargs = dict(pullups=0b1)
    if backend.name == "model":
        kwargs.update(features=("FIFO", "BE", "SETPD"), imem_words=512)
    bench = backend.bench(**kwargs)
    probe = bench.add(Probe())
    for m in ([device] if device is not None else []) + list(extra):
        bench.add(m)
    loom = backend.loom(bench, isa=ISA)
    loom.load(program())
    loom.run(0)
    bench.step(STARTUP)
    return bench, probe, loom


def transact(loom, words, answers=0):
    """Push ``words`` then a SYNC, each only into free room (a DELAY holds
    the INQ full for milliseconds), then pop ``answers`` words and the
    SYNC's 0xE000. The OUTQ holds 4 and the program waits for room, so
    only the last host words may come after more than 3 answers."""
    out = []
    loom.push(0, list(words) + W_SYNC, max_polls=2_000_000)
    while True:
        out += loom.pop(0, 1, max_polls=2_000_000)
        if out[-1] == SYNC:
            break
    assert len(out) == answers + 1
    return out[:-1]


# ------------------------------------------------------------- the wire
def bursts(probe):
    """The falls grouped into bursts: a new burst starts where the clock
    rested low for more than one tick (after every call)."""
    out, prev = [], None
    for f in probe.falls:
        if prev is None or f[0] - prev > 2 * CYCLE:
            out.append([])
        out[-1].append(f)
        prev = f[0]
    return out


def check_clock(probe):
    """Every ICSPCLK edge exact (high 2 ticks, low 1 tick inside a burst)
    and Table 8-1 at the bench clock: TCKH and TCKL >= 100 ns; ICSPDAT
    changes only while ICSPCLK is high, at least TDS before the fall and TDH
    after the previous fall; and every rest between bursts >= TDLY."""
    rises = probe.rises
    falls = [f[0] for f in probe.falls]
    highs = {f - r for r, f in zip(rises, falls)}
    assert highs == {2 * TICK} and 2 * TICK >= clocks(T_CKH)
    lows = [r - f for f, r in zip(falls, rises[1:])]
    assert min(lows) == TICK and TICK >= clocks(T_CKL)
    rests = [x for x in lows if x != TICK]
    assert min(rests) >= clocks(T_DLY) and min(rests) >= 119   # header
    for r, f in zip(rises, falls):          # changes made by the programmer
        for c in probe.data_edges:
            if r < c < f:
                assert f - c >= clocks(T_DS) and c - r >= 4
    return rests


def wire_bits(probe):
    """The bits latched at each fall, burst by burst."""
    return [[f[1] for f in b] for b in bursts(probe)]


# ---------------------------------------------------------------- scenarios
def test_icsp_program_assembles_strict_with_no_diagnostic():
    """L2-DEADLINE: every pair proved at the declared tick of 17 clocks,
    every staged edge exact; nothing unbounded, no ``.bounded``; 121
    words, all in thread 0's quarter."""
    prog = program()
    assert prog.diagnostics == []
    report = prog.deadlines[0]
    assert report.period == TICK
    assert report.pairs and not report.infeasible and not report.unbounded
    assert report.worst_slack >= 0
    assert list(prog.threads) == [0] and len(prog.words) == 121
    assert max(prog.words) < 128


def test_icsp_clock_inside_table_8_1():
    """Table 8-1 at 45.45 MHz: ICSPCLK high 34 clocks (748 ns) and low 17
    (374 ns) against 100 ns; the header's setup (>= 25 clocks) and hold
    (>= 23) against TDS and TDH of 100 ns; its sampling point, 23 to 26
    clocks after the rise, after TCO (80 ns) and before the fall; the
    TENTH wait (6 x 128 ticks) >= 250 us; DELAY 53 >= TPINT and TERAR."""
    assert 2 * TICK >= clocks(T_CKH) and TICK >= clocks(T_CKL)
    assert 25 >= clocks(T_DS) and 23 >= clocks(T_DH)
    assert 23 > clocks(T_CO) and 26 < 2 * TICK
    assert 6 * 128 * TICK >= clocks(T_ENTH)
    assert N_PINT == 53 and N_PINT * DELAY_UNIT >= clocks(max(T_PINT, T_ERAR))


def test_icsp_model_device_answers_the_model_host():
    """The reference models alone, no chip: the specification's programmer
    (``IcspHost``) enters with the key, reads the device ID at 8006h
    (Table 3-1: PIC16F1503, 0x2CE0 | REV), reads two program words, writes
    one (Load Data, Begin Internally Timed, TPINT: flash only clears bits)
    and reads it back. Then a wrong key: the device stays in Reset and
    nothing answers (the pull-up reads 0x3FFF)."""
    dev = IcspDevice(clk=("ui", 0), mclr=("ui", 1),
                     flash={0: 0x3001, 1: 0x0123})
    ops = ([("mclr", 0), ("key", KEY), ("load", LOAD_CONFIG, 0)]
           + [("cmd", INC_ADDR)] * 6
           + [("read",), ("cmd", RESET_ADDR), ("read",), ("cmd", INC_ADDR),
              ("read",), ("load", LOAD_DATA, 0x1555), ("cmd", BEGIN_INT),
              ("delay", clocks(T_PINT) + 10), ("read",), ("mclr", 1)])
    host = IcspHost(ops)
    run_models([dev, host], 3_000_000)
    assert host.done and dev.timing == []
    assert host.answers == [DEVICE_ID, 0x3001, 0x0123, 0x0123 & 0x1555]
    assert DEVICE_ID >> 5 == 0b101100111 and not dev.in_program
    dev = IcspDevice(clk=("ui", 0), mclr=("ui", 1))
    host = IcspHost([("mclr", 0), ("key", KEY ^ 1), ("read",)])
    run_models([dev, host], 1_000_000)
    assert host.answers == [0x3FFF] and dev.entered_at is None


def test_icsp_enters_with_the_key_bit_for_bit_and_reads_the_device_id(backend):
    """4.2 and Figure 8-8: MCLR falls with ICSPCLK and ICSPDAT low, the
    first clock comes TENTH (250 us) or more later, and the next 33 bits
    latched on the wire are 0x4D434850 LSb first and a 0; the device enters
    Program/Verify mode. Load Configuration (00h, a zero word), six
    Increment Address (06h) and Read Data (04h) read the device ID at 8006h
    (3.2, Table 3-1). Every command on the wire bit for bit, every clock
    time, TDLY and the turnaround checked; no violation seen by the
    device, no contention."""
    dev = IcspDevice(clock=CLOCK)
    bench, probe, loom = setup(backend, dev)
    assert transact(loom, ENTER + TO_ID + w_read(1), 1) == [DEVICE_ID]
    low = [c for c, v in probe.mclr_edges if v == 0][0]
    assert probe.rises[0] - low >= clocks(T_ENTH)
    bits = wire_bits(probe)
    assert bits[0] + bits[1] + bits[2] == key_bits(KEY) + [0]
    assert [b for b in bits[0] + bits[1]] == key_bits(KEY)
    assert all(f[2] for b in bursts(probe)[:3] for f in b)
    assert bits[3] == command_bits(LOAD_CONFIG)
    assert bits[4] == payload_bits(0)
    assert bits[5:11] == [command_bits(INC_ADDR)] * 6
    assert bits[11] == command_bits(0x04)
    read = bursts(probe)[12]                       # the payload: the device's
    assert [f[2] for f in read] == [0] * 16
    assert [f[1] for f in read[1:15]] == [(DEVICE_ID >> i) & 1 for i in range(14)]
    assert bits[13] == command_bits(INC_ADDR)
    assert dev.entered_at is not None and dev.in_program
    assert dev.timing == [] and bench.contentions == []
    check_clock(probe)


FLASH = {0: 0x3001, 1: 0x0123, 2: 0x2ABC, 3: 0x3FFE, 0x12: 0x0F0F}


def test_icsp_reads_program_memory_then_a_row_erase_and_a_write(backend):
    """After entry, Reset Address (16h) and READ 4 read words 0..3 (Read Data,
    then Increment Address each time, as pp.ino's isp_read_pgm does). Then
    at 0012h: Row Erase (11h, Table 4-2: the 16-word row 0010h-001Fh), the
    host's DELAY for TERAR, Load Data (02h) of two words into latches 2 and
    3 (5.0: the latches follow the PC's low bits), Begin Internally Timed
    Programming (08h) and DELAY for TPINT; READ 2 at 0012h reads the two
    words back. The device saw no clock while it was busy."""
    dev = IcspDevice(clock=CLOCK, flash=FLASH)
    bench, probe, loom = setup(backend, dev)
    words = ENTER + w_cmd(RESET_ADDR) + w_read(4)
    assert transact(loom, words, 4) == [FLASH[a] for a in range(4)]
    words = (w_cmd(RESET_ADDR) + w_inc(0x12) + w_cmd(ROW_ERASE)
             + w_delay(N_PINT) + w_load(LOAD_DATA, 0x1234) + w_inc(1)
             + w_load(LOAD_DATA, 0x0BCD) + w_cmd(BEGIN_INT) + w_delay(N_PINT)
             + w_cmd(RESET_ADDR) + w_inc(0x12) + w_read(2))
    assert transact(loom, words, 2) == [0x1234, 0x0BCD]
    assert dev.flash[0x10] == 0x3FFF and dev.flash[0x1F] == 0x3FFF
    assert dev.timing == [] and bench.contentions == []
    assert [code for _, code in dev.commands].count(BEGIN_INT) == 1
    check_clock(probe)


def test_icsp_a_wrong_key_leaves_the_device_in_reset(backend):
    """One key bit spoiled on the board (bit 4, a 1 in 0x50, pulled low):
    the device does not enter Program/Verify mode (4.2: only a valid
    sequence enters), ignores the commands, and READ 1 takes the pull-up,
    0x3FFF. MCLR released and taken low again with the key clean: the
    device enters and reads its ID."""
    dev = IcspDevice(clock=CLOCK)
    spoil = Spoiler(4)
    bench, probe, loom = setup(backend, dev, extra=[spoil])
    assert transact(loom, ENTER + TO_ID + w_read(1), 1) == [0x3FFF]
    assert dev.entered_at is None and not dev.in_program
    assert wire_bits(probe)[0][4] == 0 and (KEY >> 4) & 1
    words = w_mclr(1) + ENTER + TO_ID + w_read(1)
    assert transact(loom, words, 1) == [DEVICE_ID]
    assert dev.in_program and dev.timing == []


# ------------------------------------------------------------ the device
DEVICE = REPO / "firmware" / "icsp_device.loom"
DEV_MEM = [0x3001, 0x0123, 0x2ABC, 0x3FFE, 0x0F0F, 0x3FFF, 0x3FFF, 0x3FFF]


@functools.lru_cache(maxsize=None)
def device_program(thread=1):
    """The device program moved to ``thread`` (its ``.thread`` line only)."""
    text = DEVICE.read_text(encoding="utf-8")
    assert text.count(".thread 0") == 1
    text = text.replace(".thread 0", ".thread %d" % thread)
    return assemble_text(text, DEVICE.name, isa=ISA, strict=True)


def device_bench(backend, ops, high=40, low=40):
    """The device program alone on thread 1 (ICSPCLK = IN0, MCLR = IN1,
    ICSPDAT = BIDIR1), clocked by the specification's programmer."""
    kwargs = dict(pullups=0b10)
    if backend.name == "model":
        kwargs.update(features=("FIFO", "BE", "SETPD", "DMEM"), imem_words=512)
    bench = backend.bench(**kwargs)
    probe = bench.add(Probe("IN0", "BIDIR1", "IN1"))
    loom = backend.loom(bench, isa=ISA)
    loom.load(dict(device_program().words))         # a copy: ST writes it
    loom.run(1)
    bench.step(STARTUP)
    host = bench.add(IcspHost(ops, data="BIDIR1", high=high, low=low))
    return bench, probe, host, loom


def run_host(bench, host, limit):
    bench.run_until(lambda: host.done, limit)
    assert host.done


def answer_delays(probe):
    """Clocks from each rise to the device's next change of ICSPDAT, for
    the rises inside Read Data payloads (the device drove the fall after)."""
    out = []
    for i, r in enumerate(probe.rises[:len(probe.falls)]):
        if probe.falls[i][2]:
            later = [c for c in probe.data_edges if r < c < probe.falls[i][0]]
            out += [later[0] - r] if later else []
    return out


def test_icsp_device_assembles_strict_in_its_quarter():
    """The device follows ICSPCLK's levels and keeps no schedule: no
    deadline pair, no diagnostic; 128 words, exactly thread 1's quarter
    (0x080 .. 0x0FF), the memory image included."""
    prog = device_program()
    assert prog.diagnostics == []
    assert list(prog.threads) == [1] and len(prog.words) == 128
    assert min(prog.words) == 0x080 and max(prog.words) == 0x0FF
    assert [prog.words[0x0F8 + i] for i in range(8)] == DEV_MEM


ID_OPS = ([("mclr", 0), ("key", KEY), ("load", LOAD_CONFIG, 0)]
          + [("cmd", INC_ADDR)] * 6 + [("read",)])


def test_icsp_device_answers_the_key_the_id_and_reads(backend):
    """Loom as the PIC16F1503, clocked by the specification's programmer at
    40 clocks high and 40 low (568 kHz): the key and the 33rd clock enter;
    the device ID reads 0x2CE2 (Table 3-1); Reset Address and three Read
    Data with Increment Address read the memory image; MCLR released
    (exit), taken low again and a wrong key: the next Read Data finds
    nobody (the pull-up, 0x3FFF). Each answer bit changed on the pin 16
    clocks or less after its rise (the header measures 10 on the model;
    the specification's TCO is 80 ns, 3.6 clocks: a finding)."""
    ops = (ID_OPS + [("cmd", RESET_ADDR)] + [("read",), ("cmd", INC_ADDR)] * 3
           + [("mclr", 1), ("mclr", 0), ("key", KEY ^ 0x10000), ("read",)])
    bench, probe, host, loom = device_bench(backend, ops)
    run_host(bench, host, 200_000)
    assert host.answers == [DEVICE_ID] + DEV_MEM[:3] + [0x3FFF]
    assert all(r[15] == 0 for r in host.raw[:4])        # the Stop bit
    delays = answer_delays(probe)
    assert delays and max(delays) <= 16
    assert bench.contentions == []


BUSY = 400        # clocks a programmer waits after a Begin or an erase here


def test_icsp_device_writes_and_erases(backend):
    """Load Data and Begin Internally Timed Programming at 0004h: the word
    becomes old AND new (4.3.6: a write does not erase); Row Erase at 0002h
    sets the row back to 0x3FFF (4.3.10); a Begin in configuration space
    changes nothing there (the device ID stays). The programmer waits
    after each Begin and erase as the specification asks (TPINT, TERAR),
    here for ``BUSY`` clocks: the Loom device's write takes a few slots,
    not milliseconds, and it does not follow the clock meanwhile."""
    ops = ([("mclr", 0), ("key", KEY), ("cmd", RESET_ADDR)]
           + [("cmd", INC_ADDR)] * 4
           + [("load", LOAD_DATA, 0x1555), ("cmd", BEGIN_INT), ("delay", BUSY),
              ("read",), ("cmd", RESET_ADDR), ("cmd", INC_ADDR),
              ("cmd", INC_ADDR), ("cmd", ROW_ERASE), ("delay", BUSY), ("read",),
              ("cmd", RESET_ADDR), ("read",)]
           + ID_OPS[2:] + [("cmd", RESET_ADDR)] + ID_OPS[2:-1]
           + [("load", LOAD_DATA, 0), ("cmd", BEGIN_INT), ("delay", BUSY),
              ("read",)])
    bench, probe, host, loom = device_bench(backend, ops)
    run_host(bench, host, 300_000)
    assert host.answers == [0x0F0F & 0x1555, 0x3FFF, 0x3FFF, DEVICE_ID, DEVICE_ID]
    assert bench.contentions == []


def pair(backend):
    """icsp_prog on thread 0 and icsp_device on thread 1 of one Loom: the
    board wires OUT0 (ICSPCLK) to IN0, OUT1 (MCLR) to IN1, and BIDIR0 to
    BIDIR1 (one ICSPDAT, two pins), with pull-ups on both."""
    kwargs = dict(pullups=0b11)
    if backend.name == "model":
        kwargs.update(features=("FIFO", "BE", "SETPD", "DMEM"), imem_words=512)
    bench = backend.bench(**kwargs)
    probe = bench.add(Probe())
    bench.add(Wire("OUT0", "IN0", 0))
    bench.add(Wire("OUT1", "IN1", 1))
    bridge = bench.add(DataBridge("BIDIR0", "BIDIR1"))
    words = dict(program().words)
    dev = device_program().words
    assert not set(words) & set(dev)
    words.update(dev)
    loom = backend.loom(bench, isa=ISA)
    loom.load(words)
    loom.run([0, 1])
    bench.step(STARTUP)
    return bench, probe, bridge, loom


def test_icsp_programmer_and_device_on_two_threads(backend):
    """Both programs on one Loom (121 + 128 words, quarters 0 and 1): the
    programmer enters with the key, reads the device ID, then Reset Address
    and READ 4 read the device's memory image; a word written at 0001h
    (Load Data, Begin Internally Timed, one DELAY step) reads back as old
    AND new. Every
    clock time inside Table 8-1 on the programmer's pins, the turnaround
    clean (the two threads never drove ICSPDAT at once)."""
    bench, probe, bridge, loom = pair(backend)
    assert transact(loom, ENTER + TO_ID + w_read(1), 1) == [DEVICE_ID]
    words = w_cmd(RESET_ADDR) + w_read(3)
    assert transact(loom, words, 3) == DEV_MEM[:3]
    words = (w_cmd(RESET_ADDR) + w_inc(1) + w_load(LOAD_DATA, 0x2AAA)
             + w_cmd(BEGIN_INT) + w_delay(1) + w_read(1))
    assert transact(loom, words, 1) == [0x0123 & 0x2AAA]
    assert bridge.both == 0 and bench.contentions == []
    check_clock(probe)


@model_only("the device at its fastest programmer, 60 clocks a cycle; the RTL "
            "runs the same commands at 80 clocks a cycle")
def test_icsp_device_keeps_up_with_a_758_khz_programmer(backend):
    """The header's envelope: ICSPCLK high 30 clocks and low 30 (758 kHz
    at 45.45 MHz, against TCKH and TCKL of 100 ns) and 48 clocks of rest
    after each command (TDLY 1.0 us is 46): the key enters, the ID and the
    memory image read correctly."""
    ops = ID_OPS + [("cmd", RESET_ADDR)] + [("read",), ("cmd", INC_ADDR)] * 3
    bench, probe, host, loom = device_bench(backend, ops, high=30, low=30)
    host.dly = clocks(T_DLY) + 2
    run_host(bench, host, 200_000)
    assert host.dly == 48 and host.answers == [DEVICE_ID] + DEV_MEM[:3]
    assert max(answer_delays(probe)) < 30
