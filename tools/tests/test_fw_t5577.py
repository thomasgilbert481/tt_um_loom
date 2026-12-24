"""L3 for firmware/t5577_writer.loom: writing a T5577 (ATA5577C) RFID tag.

The T5577 is the rewritable 125 kHz tag used to clone EM4100 and HID cards.
The reader writes it by switching its field off for short gaps (the
fixed bit length downlink of the ATA5577C data sheet, DS70005357B, 4.12
and Table 4-5); the tag programs the block and sends it back in the
modulation and rate of its configuration block. ``tools.protomodels.t5577``
is written from the data sheet: the configuration word, the command bit
counts, a tag that measures every gap and every gap separation against
Table 4-5's windows (under both readings of where a separation is
measured, the model's docstring), programs, refuses and answers.

Scenarios: a standard write read back (RTL and model); a protected write
with the right and the wrong password; a write to a locked block; a direct
access of the configuration block; a write of the configuration block; no
tag in the field; and the whole write at the real field, 125 kHz at the
signed-off 45.45 MHz clock, with every gap and separation in microseconds.

Expected values come from the data sheet and SEMANTICS, never from what the
model or the RTL did: the gaps and separations are measured on the FIELD
pad and held to Table 4-5; the latched edges (SEMANTICS 6.10) make each
one a whole number of thread 0's ticks, so the only slack allowed is the
one clock a fractional tick dithers by.

Rates: the RTL scenario runs the field clock TC at 16 chip clocks (2.84
MHz at 45.45 MHz) instead of 363.6, so a write and its answer is about
63,000 clocks; every time in the protocol is counted in TC, so the tag
model and the windows scale with it. The real field runs on the model.

Every scenario's name starts with ``test_t5577_``: test/test_fw.py loads
every module together and refuses a duplicate name.
"""

import math

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels.em4100 import Wire
from tools.protomodels.t5577 import (D0, D1, DELIVERY, EXIT_TC, PROG_TC, SGAP,
                                     WGAP, Config, PadLog, TagModel,
                                     config_word, direct_bits, gap_widths,
                                     manchester_halves, write_bits,
                                     ReaderModel)
from tools.tests.fw_backend import model_only

ISA = load()
WRITER = REPO / "firmware" / "t5577_writer.loom"
FIELD, MOD = "OUT0", "IN0"
CLOCK = 45_450_000              # the signed-off clock
REAL_TC = CLOCK / 125_000       # 363.6 clocks a field clock
FAST_TC = 16                    # the RTL's field clock, clocks
ON0, ON1, GAP, START = 19, 51, 10, 15   # the writer's widths in TC (its header)
OK, LEAD, VIOL, NOANS, DIFF = 0, 1, 2, 4, 8      # report status bits


def t_bench(backend):
    """The latch, slice A, the data memory, the FIFOs and the 512-word
    memory; the RTL has all of them and ``RtlBench`` takes no keyword."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD", "BE", "BEENC", "DMEM"),
                             imem_words=512)
    return backend.bench()


def tick(clocks):
    """``(TICK_INT, TICK_FRAC)`` for a period of ``clocks`` (SEMANTICS 4)."""
    units = round(clocks * 256)
    return units // 256, units % 256


def control(block, page=0, lock=0, pwd=False, direct=False):
    """w0 (program header)."""
    return block | page << 3 | lock << 4 | pwd << 5 | direct << 6


def command(block, data, page=0, lock=0, password=None, direct=False):
    """The INQ[0] words of one command."""
    words = [control(block, page, lock, password is not None, direct),
             data >> 16, data & 0xFFFF]
    if password is not None:
        words += [password >> 16, password & 0xFFFF]
    return words


class Writer:
    """The writer on a bench with a tag model and a FIELD log."""

    def __init__(self, backend, tc, rate=32, tag=True, **tag_kwargs):
        self.bench = t_bench(backend)
        self.tc, self.rate = tc, rate
        self.log = self.bench.add(PadLog(FIELD))
        self.tag = (self.bench.add(TagModel(FIELD, MOD, tc, **tag_kwargs))
                    if tag else None)
        self.loom = backend.loom(self.bench, isa=ISA)
        self.loom.load(assemble_file(WRITER, isa=ISA, strict=True).words)
        for thread, period in ((0, tc), (1, tc * rate / 4)):
            i, f = tick(period)
            self.loom.write_csr(thread, "TICK_INT", i)
            self.loom.write_csr(thread, "TICK_FRAC", f)
        # twice the end of the command and the typical programming time
        self.loom.push(1, [math.ceil(2 * (EXIT_TC + PROG_TC) / (rate / 4))])
        self.loom.run([0, 1])

    def send(self, words, budget=None):
        """Push one command and return its report ``(status, word, word)``."""
        self.loom.push(0, words)
        budget = budget or int(self.tc * (400 + 80 * 72 + 2 * (EXIT_TC + PROG_TC)
                                          + 40 * self.rate))
        spent, every = 0, 2048
        while self.loom.fifo_status(1)["outq"] < 3:
            assert spent < budget, "no report in %d clocks" % budget
            self.bench.step(every)
            spent += every
        return tuple(self.loom.pop(1, 3))


def held_to_table_4_5(w, bits):
    """Every gap and gap separation on the FIELD pad, in TC: the writer's
    own widths to one chip clock (a fractional tick dithers by one), and
    inside Table 4-5's windows under both readings of a separation."""
    starts, writes, seps = gap_widths(w.log.edges, w.tc)
    near = lambda x, want: abs(x - want) * w.tc <= 1.0 + 1e-9    # noqa: E731
    assert starts and all(near(g, START) and SGAP[0] <= g <= SGAP[2] for g in starts), starts
    assert all(near(g, GAP) and WGAP[0] <= g <= WGAP[2] for g in writes), sorted(set(writes))
    assert len(seps) == len(bits), (len(seps), len(bits))
    for (on, both), b in zip(seps, bits):
        lo, _, hi = D1 if b else D0
        assert near(on, ON1 if b else ON0), (on, b)
        assert lo <= on <= hi and lo <= both <= hi, (on, both, b)
    if w.tag is not None:
        assert all(b.value is not None for b in w.tag.bits)


# ------------------------------------------------------------- the program
def test_t5577_writer_assembles_strict_with_no_diagnostic():
    """L2-DEADLINE: both threads proved at 16 clocks a tick, nothing
    unbounded, no declaration; thread 0 and its mailbox in the first
    quarter, thread 1 in the second."""
    prog = assemble_file(WRITER, isa=ISA, strict=True)
    assert prog.diagnostics == []
    assert sorted(prog.threads) == [0, 1]
    assert all(a < 0x100 for a in prog.words)
    assert prog.threads[1].entry == 0x080
    assert prog.symbols["MAIL"] == 0x07E and 0x07E in prog.words and 0x07F in prog.words
    for thread in (0, 1):
        rep = prog.deadlines[thread]
        assert rep.period == 16 and rep.pairs
        assert not rep.infeasible and not rep.unbounded and not rep.declarations
        assert rep.worst_slack >= 0


def test_t5577_model_matches_the_data_sheet():
    """Table 8-3's delivered configuration decodes as Fig. 4-2 says (RF/32,
    Manchester, MAXBLK 2); Table 5-1's bit counts; Table 4-1's Manchester;
    the tag's windows are Table 4-5's."""
    cfg = Config(DELIVERY)
    assert (cfg.rate, cfg.modulation, cfg.maxblk, cfg.pwd) == (32, 0b01000, 2, False)
    assert config_word(32) == DELIVERY == 0x00088040
    assert Config(config_word(64, maxblk=1, pwd=True)).word == 0x00148030
    assert len(write_bits(0, 1, 0)) == 38 and len(write_bits(0, 1, 0, password=1)) == 70
    assert len(direct_bits(0, 1)) == 6 and len(direct_bits(0, 1, password=1)) == 38
    assert write_bits(1, 6, 0x80000001, lock=1)[:4] == [1, 1, 1, 1]
    assert write_bits(1, 6, 0x80000001)[-4:] == [1, 1, 1, 0]
    assert manchester_halves([0, 1]) == [1, 0, 0, 1]
    tag = TagModel(FIELD, MOD, 1)
    assert [tag.classify(on, GAP) for on in (5, 16, 19, 22, 23, 38, 48, 51, 54, 55)] == \
        [None, 0, 0, 0, None, None, 1, 1, 1, None]
    assert TagModel(FIELD, MOD, 1, strict=False).classify(25, GAP) == 0


# ---------------------------------------------------- write and read back
def test_t5577_write_and_read_back(backend):
    """A standard write of block 1, page 0, at TC = 16 clocks and RF/32 (the
    delivered configuration): every gap and separation held to Table 4-5,
    the tag programs the block, and the writer reads it back with status
    0."""
    data = 0x1234ABCD
    w = Writer(backend, FAST_TC)
    assert w.send(command(1, data)) == (OK, data >> 16, data & 0xFFFF)
    held_to_table_4_5(w, write_bits(0, 1, data))
    assert [c.action for c in w.tag.commands] == ["write"]
    assert w.tag.blocks[(0, 1)] == (0, data)


@model_only("two commands of 70 bits; the RTL runs the standard write")
def test_t5577_protected_write(backend):
    """PWD = 1 (Fig. 4-2 bit 28) and the password in block 7 (3.12): the
    70-bit protected write with the right password programs the block; the
    wrong one is refused (4.8) and the tag sends block 1 from Regular-Read
    (5.1), which the writer reports as a mismatch; the block keeps its
    data."""
    pw, data, other = 0x5EC12E7A, 0xCAFEF00D, 0x0BADC0DE
    cfg = config_word(32, maxblk=1, pwd=True)
    w = Writer(backend, FAST_TC, config=cfg, blocks={(0, 7): (0, pw)})
    assert w.send(command(1, data, password=pw)) == (OK, data >> 16, data & 0xFFFF)
    held_to_table_4_5(w, write_bits(0, 1, data, password=pw))
    status, hi, lo = w.send(command(1, other, password=pw ^ 1))
    assert status == DIFF and (hi << 16 | lo) == data
    assert [c.action for c in w.tag.commands] == ["write", "error: password"]
    assert w.tag.blocks[(0, 1)] == (0, data)


@model_only("a refusal; the RTL runs the standard write")
def test_t5577_locked_block_is_not_written(backend):
    """A write with the lock bit set, then a second write to the same
    block: the tag does not program it and sends it in Block-Read (5.2), so
    the writer reads the first data back and reports a mismatch."""
    first, second = 0x13579BDF, 0x2468ACE0
    w = Writer(backend, FAST_TC)
    assert w.send(command(5, first, lock=1)) == (OK, first >> 16, first & 0xFFFF)
    assert w.send(command(5, second)) == (DIFF, first >> 16, first & 0xFFFF)
    assert [c.action for c in w.tag.commands] == ["write", "locked"]
    assert w.tag.blocks[(0, 5)] == (1, first)


@model_only("a 6-bit command; the RTL runs the standard write")
def test_t5577_direct_access_reads_the_configuration(backend):
    """Direct access to block 0 (opcode, 0, address: 4.11.2) reads the
    configuration, here the delivered 0x00088040, with no programming."""
    w = Writer(backend, FAST_TC)
    assert w.send(command(0, DELIVERY, direct=True)) == (OK, 0x0008, 0x8040)
    held_to_table_4_5(w, direct_bits(0, 0))
    assert [c.action for c in w.tag.commands] == ["read"]


@model_only("a configuration write; the RTL runs the standard write")
def test_t5577_writes_the_configuration(backend):
    """Block 0 written with MAXBLK 7 and PWD 0, same rate and code: the tag
    reloads its Mode register and sends block 0 back; a later direct access
    of block 0 on page 1 also reads block 0 of page 0 (4.11.2 note)."""
    cfg = config_word(32, maxblk=7)
    w = Writer(backend, FAST_TC)
    assert w.send(command(0, cfg)) == (OK, cfg >> 16, cfg & 0xFFFF)
    assert w.tag.config.maxblk == 7
    assert w.send(command(0, cfg, page=1, direct=True)) == (OK, cfg >> 16, cfg & 0xFFFF)


@model_only("waits out the timeout; nothing new on the RTL")
def test_t5577_no_tag_in_the_field(backend):
    """No tag: the writer still sends the whole command and reports status
    4 with two zero words when the timeout runs out."""
    w = Writer(backend, FAST_TC, tag=False)
    assert w.send(command(2, 0xFFFF0000)) == (NOANS, 0, 0)
    held_to_table_4_5(w, write_bits(0, 2, 0xFFFF0000))


@model_only("a tag in bi-phase; the writer reads Manchester only")
def test_t5577_biphase_answer_is_not_decoded(backend):
    """A tag configured for bi-phase (Fig. 4-2, 10000) programs the block,
    but its answer is not Manchester: the writer reports a nonzero status,
    which is the limit its header states."""
    w = Writer(backend, FAST_TC, config=config_word(32, modulation=0b10000))
    status, _, _ = w.send(command(1, 0x0F0F0F0F))
    assert status != OK
    assert [c.action for c in w.tag.commands] == ["write"]


@model_only("125 kHz at 45.45 MHz: about 1.6 M clocks")
def test_t5577_write_at_125khz(backend):
    """The real field: TC = 363.6 clocks (TICK_INT 363, TICK_FRAC 154),
    RF/64. Every gap and separation in microseconds against Table 4-5."""
    data = 0xA5C3F00F
    w = Writer(backend, REAL_TC, rate=64, config=config_word(64))
    assert w.send(command(3, data, page=0)) == (OK, data >> 16, data & 0xFFFF)
    held_to_table_4_5(w, write_bits(0, 3, data))
    starts, writes, seps = gap_widths(w.log.edges, w.tc)
    us = 8.0                            # one TC at 125 kHz
    assert all(abs(g * us - 120) < 0.05 for g in starts)
    assert all(abs(g * us - 80) < 0.05 for g in writes)
    assert {round(on * us) for on, _ in seps} == {152, 408}


# ----------------------------------------------------------------- the tag
TAG = REPO / "firmware" / "t5577_tag.loom"
TAG_FIELD, TAG_MOD = "IN1", "OUT1"
TAG_TC = 32                     # the tag's proved floor, clocks a TC
BLK, LOCKS = 0x164, 0x174       # the tag's memory map (its header)
INIT = 400                      # TC before a reader may send (>= 375 + margin)


def blk_words(blocks, locks=0):
    """``{address: word}`` for the tag's blocks ``{n: data}``."""
    words = {}
    for n, data in blocks.items():
        words[BLK + 2 * n] = data >> 16
        words[BLK + 2 * n + 1] = data & 0xFFFF
    words[LOCKS] = locks
    return words


class Tag:
    """The chip's tag under a model reader."""

    def __init__(self, backend, tc=TAG_TC, blocks=None, locks=0, **reader_kwargs):
        self.bench = t_bench(backend)
        self.tc = tc
        self.reader = self.bench.add(ReaderModel(TAG_FIELD, TAG_MOD, tc, **reader_kwargs))
        self.loom = backend.loom(self.bench, isa=ISA)
        words = dict(assemble_file(TAG, isa=ISA, strict=True).words)
        words.update(blk_words(blocks or {}, locks))
        self.loom.load(words)
        for thread in (2, 3):
            i, f = tick(tc)
            self.loom.write_csr(thread, "TICK_INT", i)
            self.loom.write_csr(thread, "TICK_FRAC", f)
        self.loom.run([2, 3])
        self.t0 = self.bench.cycle

    def run_to(self, cycle):
        self.bench.step(max(0, int(cycle) - self.bench.cycle))

    def command(self, bits, rate=32, nbits=33, prog=True):
        """Send ``bits`` now and return the answer's first ``nbits`` bits."""
        end = self.reader.send(bits, self.bench.cycle + 2 * int(self.tc))
        start = end + (EXIT_TC + (PROG_TC if prog else 0)) * self.tc
        self.run_to(start + (nbits + 3) * rate * self.tc)
        return self.reader.answer(end, rate, nbits)


def bits_of(*words):
    return [b for w in words for b in ((w >> (31 - i)) & 1 for i in range(32))]


def test_t5577_tag_regular_read(backend):
    """The delivered configuration (RF/32, Manchester, MAXBLK 2): after the
    3 ms init the chip's tag sends a leading 0 and then blocks 1 and 2 over
    and over (4.11.1), read by the model reader at RF/32."""
    b1, b2 = 0x0123ABCD, 0xF0E1D2C3
    t = Tag(backend, blocks={1: b1, 2: b2})
    t.run_to(t.t0 + (INIT + 32 * 70) * t.tc)
    got = t.reader.answer(t.t0, 32, 1 + 64 + 2)
    assert got == [0] + bits_of(b1, b2) + bits_of(b1)[:2]


@model_only("a write and a 5.6 ms programming wait; the RTL runs the pair together")
def test_t5577_tag_write_and_answer(backend):
    """A standard write of block 4 from the model reader: the tag programs
    it (700 TC), answers with a leading 0 and the block in Block-Read
    (4.13), and the block is in its memory."""
    data = 0x8BADF00D
    t = Tag(backend, blocks={1: 0x11111111})
    t.run_to(t.t0 + INIT * t.tc)
    assert t.command(write_bits(0, 4, data), nbits=1 + 64) == [0] + bits_of(data, data)
    t.loom.halt([2, 3])
    assert t.loom.read_imem(BLK + 8, 2) == [data >> 16, data & 0xFFFF]
    assert t.loom.read_imem(LOCKS, 1) == [0]


@model_only("refusals; the RTL runs the pair together")
def test_t5577_tag_locks_and_direct_access(backend):
    """A write with the lock bit, a refused second write (5.2: the tag sends
    the block, not programmed), and a direct access of block 0 (the
    configuration, 4.11.2)."""
    first, second = 0x600DCAFE, 0x0BADBEEF
    t = Tag(backend)
    t.run_to(t.t0 + INIT * t.tc)
    assert t.command(write_bits(0, 6, first, lock=1)) == [0] + bits_of(first)
    assert t.command(write_bits(0, 6, second), prog=False) == [0] + bits_of(first)
    assert t.command(direct_bits(0, 0), prog=False) == [0] + bits_of(DELIVERY)
    t.loom.halt([2, 3])
    assert t.loom.read_imem(LOCKS, 1) == [1 << 6]


@model_only("window edges; the RTL runs the pair together")
@pytest.mark.parametrize("on0,on1,good", [(17, 49, True), (31, 63, True),
                                          (14, 51, False), (19, 45, False)])
def test_t5577_tag_gap_windows(backend, on0, on1, good):
    """The tag's windows are Table 4-5's on the field-on time (a 0 16..32
    TC, a 1 48..64): separations 1 TC inside each edge are taken, 2 TC
    outside are refused (5.1: Regular-Read from block 1, no programming)."""
    data, b1 = 0x5A5AA5A5, 0x12345678
    t = Tag(backend, blocks={1: b1}, on0=on0, on1=on1)
    t.run_to(t.t0 + INIT * t.tc)
    want = [0] + bits_of(data if good else b1)
    assert t.command(write_bits(0, 3, data), prog=good) == want


@model_only("a 70-bit command; this tag has no password mode")
def test_t5577_tag_refuses_a_password_command(backend):
    """The tag does not build PWD: a 70-bit protected write is a wrong
    bit count (Table 5-1 with PWD = 0) and the tag goes back to
    Regular-Read (5.1)."""
    b1 = 0x0F1E2D3C
    t = Tag(backend, blocks={1: b1})
    t.run_to(t.t0 + INIT * t.tc)
    assert t.command(write_bits(0, 2, 0xFFFFFFFF, password=0x1234), prog=False) == \
        [0] + bits_of(b1)


# ------------------------------------------------------ both on one chip
class Pair(Writer):
    """The writer (threads 0, 1) and the tag (threads 2, 3) on one chip,
    wired by the bench: FIELD OUT0 to the tag's IN1, the tag's OUT1 to MOD
    IN0 (the programs' headers)."""

    def __init__(self, backend, tc, blocks=None, locks=0):
        self.bench = t_bench(backend)
        self.tc, self.rate, self.tag = tc, 32, None
        self.log = self.bench.add(PadLog(FIELD))
        self.bench.add(Wire(FIELD, TAG_FIELD))
        self.bench.add(Wire(TAG_MOD, MOD))
        self.loom = backend.loom(self.bench, isa=ISA)
        words = dict(assemble_file(WRITER, isa=ISA, strict=True).words)
        words.update(assemble_file(TAG, isa=ISA, strict=True).words)
        words.update(blk_words(blocks or {}, locks))
        self.loom.load(words)
        i, f = tick(tc)
        qi, qf = tick(tc * 32 / 4)
        for thread, (a, b) in ((0, (i, f)), (1, (qi, qf)), (2, (i, f)), (3, (i, f))):
            self.loom.write_csr(thread, "TICK_INT", a)
            self.loom.write_csr(thread, "TICK_FRAC", b)
        self.loom.push(1, [math.ceil(2 * (EXIT_TC + PROG_TC) / 8)])
        self.loom.run([0, 1, 2, 3])


def test_t5577_writer_and_tag_together(backend):
    """Both programs on one chip at TC = 32 clocks: the writer writes block
    3 of the chip's tag, the tag programs it and answers, and the writer
    reads it back with status 0; then a direct access of block 3. Every gap
    held to Table 4-5."""
    data = 0xC0FFEE42
    p = Pair(backend, TAG_TC, blocks={1: 0x01010101})
    assert p.send(command(3, data)) == (OK, data >> 16, data & 0xFFFF)
    assert p.send(command(3, data, direct=True)) == (OK, data >> 16, data & 0xFFFF)
    held_to_table_4_5(p, write_bits(0, 3, data) + direct_bits(0, 3))


@model_only("125 kHz at 45.45 MHz: about 2.5 M clocks")
def test_t5577_writer_and_tag_at_125khz(backend):
    """The same pair at the real field, TC = 363.6 clocks."""
    data = 0x7E57DA7A
    p = Pair(backend, REAL_TC)
    assert p.send(command(5, data, lock=1)) == (OK, data >> 16, data & 0xFFFF)
    assert p.send(command(5, ~data & 0xFFFFFFFF)) == (DIFF, data >> 16, data & 0xFFFF)
    held_to_table_4_5(p, write_bits(0, 5, data, lock=1) + write_bits(0, 5, ~data & 0xFFFFFFFF))
