"""L3 for firmware/fdxb_tag.loom and firmware/fdxb_reader.loom.

FDX-B (ISO 11784/11785) is the 134.2 kHz animal identification microchip:
the tag counts the reader's field and sends a 128-bit telegram (the header
00000000001, then thirteen groups of eight bits LSB first and a control 1:
the 64-bit code, its CRC-16/KERMIT, 24 extension bits) in differential
biphase at 32 field periods a bit, over and over. ``tools.protomodels.fdxb``
is written from free secondary sources (the ISO texts are not free; the
model's docstring names each source): the telegram and its checks, a model
reader that drives a field and reads MOD back on the field's own time base,
a model tag clocked by the field, and a wire.

Scenarios: the chip's tag read by the model reader; the model tag read by
the chip's reader; telegrams with a CRC error, a broken control bit and a
missing bit-boundary transition rejected; both programs on one chip.

Expected values come from the sources (the telegram, the code, 16 field
periods a half-bit) and from SEMANTICS, never from what the model or the
RTL did. The tag's timing requirement is the protocol's: every MOD edge on
a half-bit boundary counted in field cycles (``Decoded.offsets`` all 0);
its lag behind the field rise, 12 to 15 clocks, is SEMANTICS 2 and 3
arithmetic (the tag program's header). The chip reader's field is checked
edge by edge: SEMANTICS 6.10 puts each latched edge on its tick.

Rates: the clock is 45.45 MHz. The real field, 134.2 kHz, is 338.7 clocks
a period, so a telegram is 1.39 M clocks: that runs on the model only. The
RTL scenarios scale the bit time down by running a faster field: 32 clocks
a period under the chip's tag (131,072 clocks a telegram) and a half period
of P = 20 from the chip's reader (163,840 clocks a telegram).

Every scenario's name starts with ``test_fdxb_``: test/test_fw.py loads
every module together and refuses a duplicate name.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels.fdxb import (CHECK, CLOCK, FIELD, HALF_PERIODS,
                                    TELEGRAM_BITS, Code, EdgeLog, ModelReader,
                                    TagModel, Wire, check_telegram,
                                    crc_kermit_bytes, halves, telegram)
from tools.tests.fw_backend import model_only

ISA = load()
TAG = REPO / "firmware" / "fdxb_tag.loom"
READER = REPO / "firmware" / "fdxb_reader.loom"
TAG_THREAD = 2
# pins: the reader's RF_CLK and DEMOD, the tag's RF and MOD
RF_CLK, DEMOD, TAG_RF, TAG_MOD = "OUT0", "IN0", "IN1", "OUT1"
REAL = CLOCK / FIELD            # 338.67 clocks per field period
FAST = 32                       # clocks per field period, model field, RTL
READER_P = 20                   # the chip reader's half period in the RTL runs
LAG = (12, 15)                  # field rise to MOD edge, clocks (tag header)
BUILD = 6_000                   # clocks the tag may take to build its telegram
# a pet: country 985, national code 121004515220, animal flag set
PET = Code(national=121004515220, country=985, animal=1)
# every field at its extreme, and an extension
ALL = Code(national=(1 << 38) - 1, country=1023, data_block=1,
           reserved=0x2AAA, animal=0, extension=0xC0FFEE)
CRC_ERR, CONTROL, BOUNDARY = 1, 2, 4    # reader status bits (program header)


def fdxb_bench(backend):
    """The latch (``SETPD``), slice A (``BE``, ``BEENC``), slice B (``DMEM``),
    the FIFOs and the 512-word memory; the RTL has all of them and
    ``RtlBench`` takes neither keyword."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD", "BE", "BEENC", "DMEM"),
                             imem_words=512)
    return backend.bench()


def telegram_clocks(period, bits=TELEGRAM_BITS):
    return int(bits * 2 * HALF_PERIODS * period)


def load_programs(backend, bench, *programs):
    loom = backend.loom(bench, isa=ISA)
    words = {}
    for path in programs:
        words.update(assemble_file(path, isa=ISA, strict=True).words)
    loom.load(words)
    return loom


def start_tag(loom, code):
    loom.run([TAG_THREAD])
    loom.push(TAG_THREAD, code.words())     # into free room: six words, depth 4


def held_to_the_field(d, telegrams=1):
    """The protocol's timing: every MOD edge on the half-bit grid counted
    in field cycles, each 12 to 15 clocks after its field rise, a
    transition at every bit boundary, and whole telegrams read."""
    assert d.offsets and set(d.offsets) == {0}, sorted(set(d.offsets))
    assert LAG[0] <= min(d.lags) and max(d.lags) <= LAG[1], (min(d.lags), max(d.lags))
    assert not d.violations, d.violations[:8]
    assert len(d.telegrams) >= telegrams, (len(d.bits), d.telegrams)


# ------------------------------------------------------------- the programs
def test_fdxb_model_crc_is_kermit():
    """The catalogue's check value, and the telegram's CRC residue."""
    assert crc_kermit_bytes(b"123456789") == CHECK == 0x2189
    bits = telegram(PET)
    assert len(bits) == 128 and bits[:11] == [0] * 10 + [1]
    assert [bits[11 + 9 * g + 8] for g in range(13)] == [1] * 13
    check = check_telegram(bits)
    assert check.ok and check.code == PET
    assert not check_telegram(telegram(PET, flip=5)).crc_ok
    assert check_telegram(telegram(PET, control=4)).bad_controls == [4]


def test_fdxb_model_line_code():
    """Flipper's encoder: a 1 is one long level, a 0 two short ones, the
    level changing at every bit boundary."""
    assert halves([1, 0, 0, 1], level=1) == [0, 0, 1, 0, 1, 0, 1, 1]
    assert halves([1, 0, 0, 1], level=0)[:2] == [1, 1]


def test_fdxb_programs_assemble_strict_with_no_diagnostic():
    """L2-DEADLINE. The tag has no deadline pair (it keeps no time of its
    own) and sits in thread 2's quarter with its telegram buffer; the
    reader's field thread is proved at P = 20 and its decoder at its
    ``.tick``, with nothing unbounded and no ``.bounded`` declaration."""
    tag = assemble_file(TAG, isa=ISA, strict=True)
    assert tag.diagnostics == []
    assert sorted(tag.threads) == [TAG_THREAD] and not tag.deadlines[TAG_THREAD].pairs
    assert all(0x100 <= a < 0x170 for a in tag.words)        # below the buffer
    if READER.exists():
        reader = assemble_file(READER, isa=ISA, strict=True)
        assert reader.diagnostics == []
        assert sorted(reader.threads) == [0, 1]
        assert max(reader.words) < 0x100
        assert reader.threads[1].entry == 0x080
        for thread in (0, 1):
            rep = reader.deadlines[thread]
            assert rep.pairs and not rep.infeasible and not rep.unbounded
            assert not rep.declarations and rep.worst_slack >= 0
        assert reader.deadlines[0].period == READER_P
        assert not set(tag.words) & set(reader.words)


# ----------------------------------------------------- chip tag, model reader
def tag_run(backend, code, period, telegrams=1):
    """The chip's tag under a model reader's field of ``period`` clocks;
    the model reader's decode after ``telegrams`` whole telegrams."""
    bench = fdxb_bench(backend)
    reader = bench.add(ModelReader(TAG_RF, TAG_MOD, period))
    loom = load_programs(backend, bench, TAG)
    start_tag(loom, code)
    bench.step(BUILD + telegram_clocks(period, TELEGRAM_BITS * telegrams + 12))
    return reader.decoded()


def tag_checks(d, code, telegrams=1):
    held_to_the_field(d, telegrams)
    assert [check.code for _, check in d.telegrams] == [code] * len(d.telegrams)
    starts = [i for i, _ in d.telegrams]
    assert all(b - a == TELEGRAM_BITS for a, b in zip(starts, starts[1:]))


def test_fdxb_tag_to_model_reader(backend):
    """The chip's tag sends a pet's code under a fast field (32 clocks):
    the model reader finds a whole telegram with the right code and CRC,
    and every MOD edge on the field's half-bit grid."""
    tag_checks(tag_run(backend, PET, FAST), PET)


@model_only("134.2 kHz: 1.39 M clocks a telegram, about six minutes in Icarus")
def test_fdxb_tag_at_134khz(backend):
    """The real field, 338.67 clocks a period at 45.45 MHz: two telegrams
    back to back, every bit 32 field periods (every edge on the 16-period
    half-bit grid), every field at its extreme and an extension."""
    tag_checks(tag_run(backend, ALL, REAL, telegrams=2), ALL, telegrams=2)


@model_only("a sweep of short field periods; the RTL runs the 32-clock field")
@pytest.mark.parametrize("period", [24, 25.5, 28])
def test_fdxb_tag_shortest_field_period(backend, period):
    """The header's bound: a field of 24 clocks a period still gives every
    edge on the grid (the five-slot path, tag header)."""
    tag_checks(tag_run(backend, PET, period), PET)


# ----------------------------------------------------- model tag, chip reader
def report_words(code):
    """The reader's good report (fdxb_reader.loom header)."""
    d = code.data()
    return [0, code.country, code.national >> 32, (code.national >> 16) & 0xFFFF,
            code.national & 0xFFFF, d >> 48, code.extension >> 16,
            code.extension & 0xFFFF]


def start_reader(loom, half_period):
    """TICK_INT (and TICK_FRAC) of both threads: P and Q = 16 P."""
    for thread, period in ((0, half_period), (1, 16 * half_period)):
        whole = int(period)
        loom.write_csr(thread, "TICK_INT", whole)
        frac = int(round((period - whole) * 256))
        if frac:
            loom.write_csr(thread, "TICK_FRAC", frac)
    loom.run([0, 1])


def wait_report(bench, loom, budget, every=4096):
    """Step until OUTQ[1] has a word, pop the status and, for status 0,
    the seven words after it (the reader pushes them as room frees)."""
    spent = 0
    while loom.fifo_status(1)["outq"] == 0:
        assert spent < budget, "no report from the reader in %d clocks" % budget
        bench.step(every)
        spent += every
    words = loom.pop(1, 1)
    if words[0] != 0:
        return words
    while len(words) < 8:
        bench.step(64)
        have = loom.fifo_status(1)["outq"]
        if have:
            words += loom.pop(1, min(have, 8 - len(words)))
    return words


def reader_bench(backend, code, half_period, **tag_kwargs):
    bench = fdxb_bench(backend)
    tag = bench.add(TagModel(RF_CLK, DEMOD, code, **tag_kwargs))
    loom = load_programs(backend, bench, READER)
    start_reader(loom, half_period)
    return bench, loom, tag


def field_checks(tag, half_period):
    """SEMANTICS 6.10: every RF_CLK edge on thread 0's tick, so each half
    period is P clocks (one of the two integers around a fractional P)."""
    cycles = [c for c, _ in tag.field.edges][2:]
    gaps = {b - a for a, b in zip(cycles, cycles[1:])}
    assert gaps <= {int(half_period), -(-half_period // 1)}, sorted(gaps)
    mean = (cycles[-1] - cycles[0]) / (len(cycles) - 1)
    assert abs(mean - half_period) < 0.01, mean


# the model tag starts at bit 119 of a telegram: the extension's last byte
# and the control 1 at bit 127, on which the reader finds the bit phase
START = 119


def test_fdxb_model_tag_to_reader(backend):
    """The chip's reader (P = 20, a 40-clock field) reads the model tag's
    telegram: the right country, national code, flags and extension."""
    bench, loom, tag = reader_bench(backend, PET, READER_P, start_bit=START)
    budget = telegram_clocks(2 * READER_P, TELEGRAM_BITS + 16)
    assert wait_report(bench, loom, budget) == report_words(PET)
    field_checks(tag, READER_P)


def test_fdxb_reader_rejects_a_crc_error(backend):
    """One CRC bit inverted (bit 70 of the payload): status 1."""
    bench, loom, tag = reader_bench(backend, PET, READER_P, start_bit=START,
                                    flip=70)
    budget = telegram_clocks(2 * READER_P, TELEGRAM_BITS + 16)
    assert wait_report(bench, loom, budget) == [CRC_ERR]


def test_fdxb_reader_rejects_a_broken_control_bit(backend):
    """The control bit of group 9 (after the CRC's high byte) is 0: status
    2 | 9 << 4."""
    bench, loom, tag = reader_bench(backend, PET, READER_P, start_bit=START,
                                    control=9)
    budget = telegram_clocks(2 * READER_P, TELEGRAM_BITS + 16)
    assert wait_report(bench, loom, budget) == [CONTROL | 9 << 4]


@model_only("three telegrams in a row; the RTL runs each bad case alone")
def test_fdxb_reader_recovers_after_bad_telegrams(backend):
    """A CRC error is status 1; a control bit of 0 in group 9 is status
    2 | 9 << 4; then the good telegram is read again: the reader hunts
    afresh after every report."""
    bench, loom, tag = reader_bench(backend, PET, READER_P, start_bit=START,
                                    flip=70)
    budget = telegram_clocks(2 * READER_P, TELEGRAM_BITS + 16)
    assert wait_report(bench, loom, budget) == [CRC_ERR]
    tag.flip, tag.control = None, 9             # from the next telegram on
    assert wait_report(bench, loom, 2 * budget) == [CONTROL | 9 << 4]
    tag.control = None
    assert wait_report(bench, loom, 2 * budget) == report_words(PET)


@model_only("134.2 kHz: 1.39 M clocks a telegram; the RTL runs P = 20")
def test_fdxb_reader_at_134khz(backend):
    """The real field: P = 169.33 clocks (TICK_INT 169, TICK_FRAC 85), the
    field within 0.01 clock of the ideal half period on average and every
    edge on the tick; the code with every field at its extreme."""
    half = round(REAL / 2 * 256) / 256
    bench, loom, tag = reader_bench(backend, ALL, half, start_bit=START)
    budget = telegram_clocks(2 * half, TELEGRAM_BITS + 16)
    assert wait_report(bench, loom, budget) == report_words(ALL)
    field_checks(tag, half)
    assert abs(CLOCK / (2 * half) - FIELD) < 10        # Hz


@model_only("a third bad-telegram case; the RTL runs the CRC and control ones")
def test_fdxb_reader_rejects_a_missing_boundary_change(backend):
    """Bit 50 of the telegram (a data bit) keeps its level through its
    boundary: status 4."""
    bench, loom, tag = reader_bench(backend, PET, READER_P, start_bit=START,
                                    no_boundary=50)
    budget = telegram_clocks(2 * READER_P, TELEGRAM_BITS + 16)
    assert wait_report(bench, loom, budget) == [BOUNDARY]


@model_only("starts from the very first bit; the RTL scenario starts at bit 119")
def test_fdxb_reader_from_the_start_of_a_telegram(backend):
    """A tag that starts at bit 0, after an idle line: the reader takes its
    first edge as a boundary and reads a whole telegram within two."""
    bench, loom, tag = reader_bench(backend, ALL, READER_P)
    budget = telegram_clocks(2 * READER_P, 2 * TELEGRAM_BITS + 16)
    assert wait_report(bench, loom, budget) == report_words(ALL)


# ------------------------------------------------------------ one chip, both
@model_only("up to two telegrams; each program runs on the RTL against a model")
def test_fdxb_tag_and_reader_on_one_chip(backend):
    """fdxb_tag.loom on thread 2 and fdxb_reader.loom on threads 0 and 1,
    joined by two board wires (RF_CLK to RF, MOD to DEMOD), P = 20."""
    bench = fdxb_bench(backend)
    bench.add(Wire(RF_CLK, TAG_RF))
    bench.add(Wire(TAG_MOD, DEMOD, initial=1))
    loom = load_programs(backend, bench, READER, TAG)
    start_reader(loom, READER_P)
    start_tag(loom, ALL)
    budget = BUILD + telegram_clocks(2 * READER_P, 2 * TELEGRAM_BITS + 16)
    assert wait_report(bench, loom, budget) == report_words(ALL)
