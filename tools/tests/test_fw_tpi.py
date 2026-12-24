"""L3-TPI on the model and the RTL: firmware/tpi_host.loom, a programmer for
the AVR Tiny Programming Interface of the ATtiny4/5/9/10 (D-035).

The programmer (thread 0; TPICLK = OUT0, RESET = OUT1, TPIDATA = BIDIR0,
push-pull, with the bench's pull-up on BIDIR0) is fed through
``tools.loomhost.Loom`` and talks to ``tools.protomodels.tpi.TpiTarget``, an
ATtiny10's TPI written from the data sheet (DS40002060A chapters 15 and 16,
Tables 17-4 and 17-9). The target changes TPIDATA the data sheet's worst
200 ns after each falling edge of TPICLK, checks the programmer's setup
(50 ns), hold (100 ns), clock pulses (200 ns) and period (500 ns) and the
enable sequence (tRST, 16 cycles high), and records every violation.

What is expected comes from that data sheet and from the program's header
(host words, status codes), never from what the model or the RTL did. The
wire is decoded from TPICLK's rising edges (15.3.6: data is sampled there)
by a probe that also records who drove TPIDATA, and the guard time is
measured on it: the idle bits between the programmer's second stop bit and
the target's start bit must be GT + 2 (15.3.10, Table 15-13).

Clock: every scenario runs at the signed-off 45.45 MHz (22 ns). TPICLK runs
at the program's own rate, 51 clocks a cycle (891 kHz), which is a real
rate: Table 17-9 sets only a maximum, 2 MHz. One model scenario sets a
slower rate with the RATE word.

On the RTL (about 525 k clocks): for tpi_host the enable, guard-time and
signature scenario, the Flash read and word write, and the parity-error
recovery; for firmware/tpi_target.loom (Loom as the ATtiny, clocked by
``TpiHost`` at 227 kHz) the identification reads and the error, key and
RESET scenario. The rest is ``model_only`` with its reason.

Every scenario's name starts with ``test_tpi_``: test/test_fw.py loads every
module together and refuses a duplicate name.
"""

import functools

from tools.loomasm import assemble_text
from tools.loomisa import REPO, load
from tools.protomodels.bench import Model, pad_of
from tools.protomodels.tpi import (CHIP_ERASE, FLASH_ADDR, KEY_BYTES, NVMBSY,
                                   NVMCMD, NVMCSR, NVMEN, SIG_ADDR, SIGNATURE,
                                   SKEY, SLD_INC, SLDCS, SIN, SOUT, SST,
                                   SST_INC, SSTCS, SSTPR, T_CLCH_MIN,
                                   T_CLCL_MIN, TPIIR, TPIIR_CODE, TPIPCR,
                                   TPISR, WORD_WRITE, TpiHost, TpiTarget,
                                   guard_bits, parity, run_models, sio_opcode)
from tools.tests.fw_backend import model_only

ISA = load()
HOST = REPO / "firmware" / "tpi_host.loom"
CLOCK = 45_450_000                  # the signed-off clock
TICK = 17                           # the image's tick (header)
CYCLE = 3 * TICK                    # one TPICLK cycle: low 2 ticks, high 1
STARTUP = 200
DONE = 0x4000
E_PAR, E_FRAME, E_TO = 0x8001, 0x8002, 0x8003


@functools.lru_cache(maxsize=None)
def program():
    """The program assembled with ``--strict``."""
    return assemble_text(HOST.read_text(encoding="utf-8"), HOST.name,
                         isa=ISA, strict=True)


# ------------------------------------------------------------- host words
def send(*data):
    return [b & 0xFF for b in data]


def read(op):
    return [0x0100 | op]


def w_reset(level):
    return [0x2000 | level]


def w_idle(n):
    return [0x4000 | n]


W_SYNC, W_BREAK = [0x6000], [0x8000]


def w_rate(t):
    return [0xA000 | t]


ENABLE = w_reset(0) + w_idle(16)                           # 15.3.1
KEY = send(SKEY, *KEY_BYTES)                               # 15.5.8, 15.6


def set_pr(addr):
    return send(SSTPR | 0, addr & 0xFF, SSTPR | 1, addr >> 8)


def sout(addr, value):
    return send(sio_opcode(SOUT, addr), value)


# ------------------------------------------------------------------ benches
class Probe(Model):
    """TPICLK's edges and, at each rise, TPIDATA and whether the chip drove
    it (``uio_oe``)."""

    def __init__(self):
        self.clk, self.data = pad_of("OUT0"), pad_of("BIDIR0")
        self.prev = 0
        self.rises, self.falls = [], []     # rises: (cycle, data, host)

    def observe(self, lines):
        clk = lines.get(self.clk)
        if clk != self.prev:
            self.prev = clk
            if clk:
                self.rises.append((lines.cycle, lines.get(self.data),
                                   lines.uio_oe & 1))
            else:
                self.falls.append(lines.cycle)


class Spoiler(Model):
    """Pulls TPIDATA low for the parity bit of the programmer's frame number
    ``k`` (0 the first), so the target sees a parity error (15.3.7)."""

    def __init__(self, k):
        self.k, self.clk, self.data = k, pad_of("OUT0"), pad_of("BIDIR0")
        self.prev, self.frame, self.bit, self.low = 0, -1, None, False

    def drive(self, drive, cycle):
        if self.low:
            drive.pull_low(self.data)

    def observe(self, lines):
        clk = lines.get(self.clk)
        if clk == self.prev:
            return
        self.prev = clk
        if clk:                                   # a rise: follow the frame
            if self.bit is None:
                if lines.uio_oe & 1 and lines.get(self.data) == 0:
                    self.frame, self.bit = self.frame + 1, 0
            else:
                self.bit += 1
                if self.bit == 11:
                    self.bit = None
        else:                                     # a fall: the next bit
            self.low = self.frame == self.k and self.bit == 8


def setup(backend, target=None, extra=()):
    """The programmer on thread 0 with ``target`` on the wire."""
    kwargs = dict(pullups=0b1)
    if backend.name == "model":
        kwargs.update(features=("FIFO", "BE", "SETPD"), imem_words=512)
    bench = backend.bench(**kwargs)
    probe = bench.add(Probe())
    for m in ([target] if target is not None else []) + list(extra):
        bench.add(m)
    loom = backend.loom(bench, isa=ISA)
    loom.load(program())
    loom.run(0)
    bench.step(STARTUP)
    return bench, probe, loom


def transact(loom, words):
    """Push ``words``, popping each READ's answer as soon as it is due (the
    OUTQ holds 4: never more than one answer outstanding here). Returns the
    answers and SYNC words in order."""
    out, batch = [], []
    for w in words:
        batch.append(w)
        if w & 0xE100 == 0x0100 or w == 0x6000:
            loom.push(0, batch)
            batch = []
            out += loom.pop(0, 1, max_polls=400_000)
    if batch:
        loom.push(0, batch)
    return out


# ------------------------------------------------------------- the wire
def decode(rises):
    """Frames on the wire from the samples at TPICLK's rises: a list of
    dicts with ``at`` (index of the start bit's rise), ``byte``,
    ``parity_ok``, ``stops`` (SP1, SP2) and ``host`` (the chip drove the
    start bit). A run of 12 zeros is a ``break``."""
    frames, i = [], 0
    while i < len(rises):
        if rises[i][1] == 1:
            i += 1
            continue
        bits = [r[1] for r in rises[i:i + 12]]
        if len(bits) < 12:
            break
        byte = sum(bits[1 + j] << j for j in range(8))
        frames.append(dict(at=i, byte=byte, host=rises[i][2],
                           brk=not any(bits),
                           parity_ok=bits[9] == parity(byte),
                           stops=(bits[10], bits[11])))
        i += 12
        if not any(bits):
            while i < len(rises) and rises[i][1] == 0:
                i += 1
    return frames


def guards(frames):
    """For each target frame: the idle bits since the end of the
    programmer's frame before it."""
    out = []
    for a, b in zip(frames, frames[1:]):
        if a["host"] and not b["host"]:
            out.append(b["at"] - (a["at"] + 11) - 1)
    return out


def check_clock(probe):
    """Every TPICLK edge exact: low 2 ticks, high 1 tick; and inside Table
    17-9 (pulses >= 200 ns, period >= 500 ns) at the bench clock."""
    edges = sorted([(r[0], 1) for r in probe.rises] + [(f, 0) for f in probe.falls])
    lows, highs = set(), set()
    for (t0, v0), (t1, v1) in zip(edges, edges[1:]):
        assert v0 != v1
        if v0 == 0:
            lows.add(t1 - t0)           # every fall is followed by its rise
        else:
            highs.add(t1 - t0)          # longer between host words: a pause
    assert lows == {2 * TICK} and min(highs) == TICK
    assert TICK >= T_CLCH_MIN * CLOCK
    assert CYCLE / CLOCK >= T_CLCL_MIN and TICK / CLOCK >= T_CLCH_MIN


# ---------------------------------------------------------------- scenarios
def test_tpi_program_assembles_strict_with_no_diagnostic():
    """L2-DEADLINE: every pair proved at the declared tick of 17 clocks,
    every staged edge exact; nothing unbounded, no ``.bounded``; 127
    words, all in thread 0's quarter."""
    prog = program()
    assert prog.diagnostics == []
    report = prog.deadlines[0]
    assert report.period == TICK
    assert report.pairs and not report.infeasible and not report.unbounded
    assert report.worst_slack >= 0
    assert list(prog.threads) == [0] and len(prog.words) == 127
    assert max(prog.words) < 128


def test_tpi_clock_inside_table_17_9():
    """Table 17-9 at 45.45 MHz: TPICLK's period (51 clocks, 1.122 us, 891
    kHz) >= 500 ns, its high (17 clocks, 374 ns) and low (34 clocks, 748
    ns) pulses >= 200 ns. The header's setup (>= 25 clocks) and hold (>= 23
    clocks) against 50 and 100 ns, and its sampling point, 20 to 23 clocks
    after the fall, after the target's 200 ns."""
    assert CYCLE / CLOCK >= 500e-9 and CLOCK / CYCLE <= 2e6
    assert TICK / CLOCK >= 200e-9 and 2 * TICK / CLOCK >= 200e-9
    assert 25 / CLOCK >= 50e-9 and 23 / CLOCK >= 100e-9
    assert 20 / CLOCK > 200e-9 and 23 < 2 * TICK


def test_tpi_model_target_answers_the_model_host():
    """The reference models alone, no chip: the data sheet's host
    (``TpiHost``) enables the target, sets GT +0, reads TPIIR (0x80, Table
    15-12), sends the key, polls NVMEN, reads the signature (Table 16-8),
    then sends a frame with a wrong parity bit: the target takes the error
    state and answers nothing until a BREAK (15.3.7, 15.4.2)."""
    ops = ([("reset", 0), ("idle", 16), ("send", SSTCS | TPIPCR), ("send", 7),
            ("send", SLDCS | TPIIR), ("read",)]
           + [("send", b) for b in KEY] + [("send", SLDCS | TPISR), ("read",)] * 2
           + [("send", b) for b in set_pr(SIG_ADDR)] + [("send", SLD_INC), ("read",)] * 3
           + [("send", SLDCS | TPIIR, True), ("send", SLDCS | TPIIR), ("read",),
              ("break",), ("break",), ("send", SLDCS | TPIIR), ("read",)])
    host = TpiHost(ops, half=24)
    target = TpiTarget(clk=("ui", 0), reset=("ui", 1), nvmen_after=30)
    run_models([target, host], 300_000)
    assert host.done
    assert host.answers == [(TPIIR_CODE, True), (0, True), (NVMEN, True)] + \
        [(b, True) for b in SIGNATURE] + [(None, "timeout"), (TPIIR_CODE, True)]
    assert [k for _, k in target.errors] == ["parity", "break", "break"]
    assert target.timing == []


def host_bytes(frames):
    return [f["byte"] for f in frames if f["host"] and not f["brk"]]


def enter(loom, gt=None):
    """15.3.1 and 15.6: RESET low, 16 idle cycles; TPIPCR = ``gt`` if given;
    the key; NVMEN polled (at most 10 reads, as avrdude does). Returns the
    TPISR values read."""
    words = ENABLE + ([] if gt is None else send(SSTCS | TPIPCR, gt)) + KEY
    transact(loom, words)
    polls = []
    while not polls or not polls[-1] & NVMEN:
        polls += transact(loom, read(SLDCS | TPISR))
        assert len(polls) <= 10
    return polls


def test_tpi_enables_reads_tpiir_with_both_guard_times_and_the_signature(backend):
    """Enable (RESET low, tRST, 16 cycles high: 15.3.1); SLDCS TPIIR reads
    0x80 (Table 15-12) after the reset guard time, measured on the wire as
    130 idle bits (128 + 2, 15.3.10); SSTCS TPIPCR = 6 sets +2, and the next
    SLDCS TPIIR comes 4 idle bits after the instruction; SKEY with the key
    of Table 15-10, NVMEN polled until set (15.6); the PR set to 0x3FC0 with
    SSTPR and three SLD+ read 0x1E 0x90 0x03 (Table 16-8); NVMEN cleared and
    RESET released (16.6.2), which disables the TPI (15.3.2). Every TPICLK
    edge exact, every host frame correct on the wire, no timing violation
    seen by the target, no contention."""
    target = TpiTarget(clock=CLOCK, nvmen_after=20)
    bench, probe, loom = setup(backend, target)
    words = ENABLE + read(SLDCS | TPIIR) + send(SSTCS | TPIPCR, 6) + read(SLDCS | TPIIR)
    assert transact(loom, words) == [TPIIR_CODE, TPIIR_CODE]
    loom.push(0, KEY)
    polls = []
    while not polls or not polls[-1] & NVMEN:
        polls += transact(loom, read(SLDCS | TPISR))
        assert len(polls) <= 10
    assert polls[-1] == NVMEN and polls[0] == 0
    words = set_pr(SIG_ADDR) + read(SLD_INC) * 3
    assert transact(loom, words) == list(SIGNATURE)
    assert transact(loom, send(SSTCS | TPISR, 0) + w_reset(1) + W_SYNC) == [DONE]
    bench.step(2 * CYCLE)
    assert not target.enabled and not target.nvmen
    frames = decode(probe.rises)
    assert all(f["parity_ok"] and f["stops"] == (1, 1) for f in frames)
    assert host_bytes(frames) == [0x8F, 0xC2, 6, 0x8F] + KEY + [0x80] * len(polls) \
        + set_pr(SIG_ADDR) + [SLD_INC] * 3 + [0xC0, 0]
    assert [f["byte"] for f in frames if not f["host"]] == \
        [0x80, 0x80] + polls + list(SIGNATURE)
    assert guards(frames) == [130] + [4] * (1 + len(polls) + 3)
    assert target.errors == [] and target.timing == []
    assert target.received[:4] == [0x8F, 0xC2, 6, 0x8F]
    check_clock(probe)
    assert bench.contentions == []


def nvm_wait(loom):
    """SIN NVMCSR until NVMBSY clears (16.4.3: wait until NVMBSY is
    cleared). Returns the number of reads."""
    n = 0
    while True:
        n += 1
        v, = transact(loom, read(sio_opcode(SIN, NVMCSR)))
        if not v & NVMBSY:
            return n
        assert n < 50


def test_tpi_reads_flash_then_chip_erase_and_a_word_write(backend):
    """With NVM programming enabled (GT +0): SLD+ reads four Flash bytes at
    0x4000 (Figure 6-1); CHIP_ERASE (Table 16-10) written to NVMCMD with
    SOUT, a dummy byte stored to a high byte in the code section, NVMBSY
    polled with SIN (16.4.3.1): the Flash reads 0xFF; WORD_WRITE, the low
    byte then the high byte with SST+ (16.4.3.3), NVMBSY polled; SLD+ reads
    the word back. The Flash write itself takes the model's 40 TPICLK
    cycles (not in the data sheet), so NVMBSY reads 1 at least once."""
    flash = {0: 0x12, 1: 0x34, 2: 0x56, 3: 0x78, 0x10: 0x00}
    target = TpiTarget(clock=CLOCK, nvmen_after=10, busy_cycles=40, flash=flash)
    bench, probe, loom = setup(backend, target)
    enter(loom, gt=7)
    assert transact(loom, set_pr(FLASH_ADDR) + read(SLD_INC) * 4) == \
        [0x12, 0x34, 0x56, 0x78]
    transact(loom, sout(NVMCMD, CHIP_ERASE) + set_pr(FLASH_ADDR + 1) + send(SST, 0xFF))
    assert nvm_wait(loom) >= 2
    assert target.flash[0x10] == 0xFF and target.flash[0] == 0xFF
    transact(loom, sout(NVMCMD, WORD_WRITE) + set_pr(FLASH_ADDR + 0x10)
             + send(SST_INC, 0xA5, SST_INC, 0x5A))
    assert nvm_wait(loom) >= 2
    words = set_pr(FLASH_ADDR + 0x0F) + read(SLD_INC) * 3
    assert transact(loom, words) == [0xFF, 0xA5, 0x5A]
    frames = decode(probe.rises)
    assert all(f["parity_ok"] and f["stops"] == (1, 1) for f in frames)
    assert set(guards(frames)) == {2}                     # GT +0: 2 bits
    assert target.errors == [] and target.timing == []
    assert bench.contentions == []
    check_clock(probe)


def test_tpi_parity_errors_both_ways_and_two_breaks_recover(backend):
    """The target's answer sent with a wrong parity bit: the programmer
    pushes 0x8001. Then the programmer's own SLDCS frame spoiled on the
    wire (its parity bit pulled low): the target takes the error state
    (15.3.7) and does not answer, so the programmer pushes the time-out
    0x8003 after 255 idle cycles; two BREAKs (15.4.2), each 12 cycles low
    on the wire, bring it back and SLDCS TPIIR reads 0x80."""
    target = TpiTarget(clock=CLOCK, bad_parity={0})
    spoil = Spoiler(3)
    bench, probe, loom = setup(backend, target, [spoil])
    words = ENABLE + send(SSTCS | TPIPCR, 7) + read(SLDCS | TPIIR)
    assert transact(loom, words) == [E_PAR]
    assert transact(loom, read(SLDCS | TPIIR)) == [E_TO]
    assert [k for _, k in target.errors] == ["parity"]
    words = W_BREAK + W_BREAK + read(SLDCS | TPIIR)
    assert transact(loom, words) == [TPIIR_CODE]
    assert [k for _, k in target.errors] == ["parity", "break", "break"]
    frames = decode(probe.rises)
    brks = [f for f in frames if f["brk"]]
    assert len(brks) == 2 and all(f["host"] for f in brks)
    for f in brks:                                       # 12 lows, then high
        r = probe.rises[f["at"]:f["at"] + 13]
        assert [b for _, b, _ in r] == [0] * 12 + [1]
    assert target.timing == []
    check_clock(probe)


@model_only("eight guard settings, the 128-bit one again: the RTL measures "
            "+128 and +2 in the enable scenario")
def test_tpi_guard_time_every_tpipcr_setting(backend):
    """Table 15-13: for GT[2:0] = 0 .. 7 the answer to SLDCS TPIPCR (which
    reads back GT, 15.7.2) starts GT + 2 idle bits after the instruction:
    130, 66, 34, 18, 10, 6, 4, 2 (15.3.10)."""
    target = TpiTarget(clock=CLOCK)
    bench, probe, loom = setup(backend, target)
    transact(loom, ENABLE)
    order = [1, 2, 3, 4, 5, 6, 7, 0]
    words = []
    for gt in order:
        words += send(SSTCS | TPIPCR, gt) + read(SLDCS | TPIPCR)
    assert transact(loom, words) == order
    assert guards(decode(probe.rises)) == [guard_bits(g) + 2 for g in order]
    assert [guard_bits(g) for g in range(8)] == [128, 64, 32, 16, 8, 4, 2, 0]
    assert target.errors == [] and target.timing == []


@model_only("time-out and a frame error alone; the RTL covers the time-out "
            "in the parity scenario")
def test_tpi_no_answer_times_out_and_a_low_stop_bit_is_a_frame_error(backend):
    """With no target the READ clocks 255 idle cycles (more than the
    longest guard time, 130 bits) and pushes 0x8003; then with a target
    whose first answer has SP2 low, the programmer pushes 0x8002."""
    bench, probe, loom = setup(backend)
    assert transact(loom, ENABLE + read(SLDCS | TPIIR)) == [E_TO]
    idle = [b for _, b, h in probe.rises[16 + 12:]]
    assert len(idle) == 255 + 2 and all(idle)
    target = TpiTarget(clock=CLOCK, bad_stop={0})
    bench, probe, loom = setup(backend, target)
    words = ENABLE + send(SSTCS | TPIPCR, 7) + read(SLDCS | TPIIR) + read(SLDCS | TPIIR)
    assert transact(loom, words) == [E_FRAME, TPIIR_CODE]


@model_only("the same program at half the clock rate: the RTL runs the "
            "image's rate")
def test_tpi_rate_word_halves_tpiclk(backend):
    """RATE t = 34: TPICLK low 68 and high 34 clocks (446 kHz); the target
    still answers TPIIR and the signature."""
    target = TpiTarget(clock=CLOCK, nvmen_after=10)
    bench, probe, loom = setup(backend, target)
    transact(loom, w_rate(34) + W_SYNC)
    enter(loom, gt=6)
    assert transact(loom, read(SLDCS | TPIIR) + set_pr(SIG_ADDR) + read(SLD_INC) * 3) \
        == [TPIIR_CODE] + list(SIGNATURE)
    r = [t for t, _, _ in probe.rises]
    assert set(b - a for a, b in zip(probe.falls, r[1:]) if b - a < 200) <= {68}
    assert 34 in set(f - a for a, f in zip(r, probe.falls))
    assert target.errors == [] and target.timing == []


# ------------------------------------------- firmware/tpi_target.loom
TARGET = REPO / "firmware" / "tpi_target.loom"
HALF = 100                          # the bench host's TPICLK half period


@functools.lru_cache(maxsize=None)
def target_program():
    return assemble_text(TARGET.read_text(encoding="utf-8"), TARGET.name,
                         isa=ISA, strict=True)


class DriveProbe(Model):
    """Cycles of TPICLK's falls (IN0) and of each change of the chip's own
    drive of TPIDATA (``uio_oe`` bit 0: open drain pulls or lets go)."""

    def __init__(self):
        self.clk = pad_of("IN0")
        self.prev_clk, self.prev_oe = 0, 0
        self.falls, self.changes = [], []

    def observe(self, lines):
        clk = lines.get(self.clk)
        if clk != self.prev_clk:
            self.prev_clk = clk
            if not clk:
                self.falls.append(lines.cycle)
        oe = lines.uio_oe & 1
        if oe != self.prev_oe:
            self.prev_oe = oe
            self.changes.append(lines.cycle)


def run_target(backend, ops, half=HALF, timeout=255, max_cycles=2_000_000):
    """``tpi_target`` on thread 0 with the data sheet's host (``TpiHost``)
    on IN0 (TPICLK), IN1 (RESET) and BIDIR0 (TPIDATA, pull-up)."""
    kwargs = dict(pullups=0b1)
    if backend.name == "model":
        kwargs.update(features=("FIFO", "BE", "DMEM"), imem_words=512)
    bench = backend.bench(**kwargs)
    probe = bench.add(DriveProbe())
    loom = backend.loom(bench, isa=ISA)
    loom.load(target_program())
    loom.run(0)
    bench.step(STARTUP)
    host = bench.add(TpiHost(ops, clk="IN0", reset="IN1", half=half,
                             timeout=timeout))
    assert bench.run_until(lambda: host.done, max_cycles, every=500)
    return bench, host, probe


def test_tpi_target_assembles_strict_and_spills_into_thread_1():
    """``--strict`` with no diagnostic; no deadline pair (the program follows
    the host's TPICLK and keeps no schedule of its own, as spi_slave); 199
    words from 0x000, so it runs alone: thread 1's quarter holds its
    tail."""
    prog = target_program()
    assert prog.diagnostics == []
    assert prog.deadlines[0].pairs == []
    assert list(prog.threads) == [0] and len(prog.words) == 199
    assert min(prog.words) == 0 and max(prog.words) == 198


SIG_READ = ([("send", b) for b in set_pr(SIG_ADDR)]
            + [("send", SLD_INC), ("read",)] * 3 + [("send", 0x20), ("read",)])


def test_tpi_target_answers_tpiir_guard_key_and_signature(backend):
    """The data sheet's host, frames back to back at 227 kHz: enable;
    SLDCS TPIIR reads 0x80 after 130 idle bits (GT 0, 15.3.10); SSTCS
    TPIPCR = 6, SLDCS TPIPCR reads 6 after 4 idle bits; TPISR reads 0, SKEY
    with the key, TPISR reads NVMEN (2); SSTPR 0x3FC0, three SLD+ read
    0x1E 0x90 0x03, SLD at 0x3FC3 reads 0xFF. Every answer bit changes at
    most 10 clocks (220 ns) after its falling edge."""
    ops = ([("reset", 0), ("idle", 16), ("send", SLDCS | TPIIR), ("read",),
            ("send", SSTCS | TPIPCR), ("send", 6), ("send", SLDCS | TPIPCR), ("read",),
            ("send", SLDCS | TPISR), ("read",)] + [("send", b) for b in KEY]
           + [("send", SLDCS | TPISR), ("read",)] + SIG_READ)
    bench, host, probe = run_target(backend, ops)
    assert host.answers == [(b, True) for b in
                            [TPIIR_CODE, 6, 0, NVMEN] + list(SIGNATURE) + [0xFF]]
    assert host.gaps == [130] + [4] * 7
    delays = [c - max(f for f in probe.falls if f < c) for c in probe.changes]
    assert delays and max(delays) <= 10 and min(delays) >= 6
    assert bench.contentions == []


def test_tpi_target_parity_error_wrong_key_break_and_reset(backend):
    """GT +0 first (2 idle bits, Table 15-13). A frame with a wrong parity
    bit: the program takes the error state and does not answer the next
    SLDCS (the host's time-out); two BREAKs (15.4.2) bring it back and
    TPIIR reads 0x80. A wrong key leaves NVMEN 0; the right one sets it;
    SSTCS TPISR = 0 clears it; RESET high then leaves TPI (15.3.2): the
    next SLDCS after RESET high gets no answer."""
    ops = ([("reset", 0), ("idle", 16), ("send", SSTCS | TPIPCR), ("send", 7),
            ("send", SLDCS | TPIIR, True), ("send", SLDCS | TPIIR), ("read",),
            ("break",), ("break",), ("send", SLDCS | TPIIR), ("read",)]
           + [("send", b) for b in send(SKEY, *KEY_BYTES[:7], 0x13)]
           + [("send", SLDCS | TPISR), ("read",)]
           + [("send", b) for b in KEY] + [("send", SLDCS | TPISR), ("read",)]
           + [("send", SSTCS | TPISR), ("send", 0), ("send", SLDCS | TPISR), ("read",),
              ("reset", 1), ("send", SLDCS | TPIIR), ("read",)])
    bench, host, probe = run_target(backend, ops, timeout=24)
    assert host.answers == [(None, "timeout"), (TPIIR_CODE, True), (0, True),
                            (NVMEN, True), (0, True), (None, "timeout")]
    assert host.gaps == [2] * 4
    assert bench.contentions == []


@model_only("the fastest TPICLK the header claims, 176 clocks a cycle (258 "
            "kHz); the RTL runs 200")
def test_tpi_target_keeps_up_at_its_fastest_tpiclk(backend):
    """The worst decode paths, back to back at a TPICLK high and low of 88
    clocks each: SSTPR then SLD (the longest answer path), SSTCS TPIPCR,
    the key; every answer right and on time."""
    ops = ([("reset", 0), ("idle", 16), ("send", SSTCS | TPIPCR), ("send", 5)]
           + [("send", b) for b in KEY] + [("send", SLDCS | TPISR), ("read",),
                                           ("send", SLDCS | TPIPCR), ("read",)]
           + SIG_READ)
    bench, host, probe = run_target(backend, ops, half=88)
    assert host.answers == [(b, True) for b in [NVMEN, 5] + list(SIGNATURE) + [0xFF]]
    assert host.gaps == [6] * 6
