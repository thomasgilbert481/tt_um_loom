"""L3-ISO7816 on the model and the RTL: firmware/iso7816_card.loom and
iso7816_reader.loom (ISO/IEC 7816-3 contact smart card, T=0).

``tools.protomodels.iso7816`` is the reference: character framing,
parity, the error signal, the ATR builder and parser, the T=0 procedure
bytes, and pin-level reader and card models that live in CLK cycles, as
a card does. Its docstring cites the open sources (SIMtrace2, the CCID
driver) and marks every figure not checked against the standard.
Expected values come from those sources through the model, from the
programs' headers (data layout, output words) and from SEMANTICS (slots
of 4 clocks), never from what the model or the RTL did.

Clocks. Every scenario runs at the chip's signed-off clock, 45.45 MHz
(22 ns). CLK is the chip clock / 40 (1.136 MHz): the reader program
makes it so, and the reader model (testing the card) does the same. One
etu is ETU CLK cycles; the ATR window is in CLK cycles whatever the etu.
The scenarios at the initial etu (372 CLK, 14880 chip clocks) run on the
model; the other scenarios use a test etu of 8 CLK (320 chip clocks), set
in the programs' data words (F = 512, D = 64 is a legal pair, but ISO
7816-3 sends the ATR at the initial etu: a named test rate, used to keep
RTL time to about two minutes).

Every body that takes a ``backend`` (``tools/tests/fw_backend.py``) runs
on the golden model under pytest and on the RTL under ``test/test_fw.py``.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import iso7816 as iso
from tools.protomodels.bench import Model, pad_of
from tools.protomodels.iso7816 import CardModel, IoTrace, ReaderModel
from tools.tests.fw_backend import model_only

ISA = load()
IMEM = 512
FW = REPO / "firmware"
CARD = assemble_file(FW / "iso7816_card.loom", isa=ISA, imem_words=IMEM, strict=True)
READER = assemble_file(FW / "iso7816_reader.loom", isa=ISA, imem_words=IMEM, strict=True)

CLK = 40                        # chip clocks per CLK cycle (reader header)
ETU_TEST = 8                    # the test etu, CLK cycles (the reader's .tick floor)
# iso7816_card's data words (header)
C_ETU, C_CONV, C_ATRD, C_RXERR, C_TXREP, C_FAIL = 0x0DE, 0x0DF, 0x0E0, 0x0E1, 0x0E2, 0x0E3
C_FILE = 0x0F0
CARD_ATR = [0x3B, 0x92, 0x11, 0x00, 0x4C, 0x4D]     # direct (header)
FILE0 = [(7 * k + 3) & 0xFF for k in range(16)]     # (header)
# iso7816_reader's data word: half an etu in chip clocks (header)
R_HALF = 0x1F5
ACTIVATE, COMMAND, DATA_OUT = 0x8000, 0x0000, 0x0001
T_ATR, T_DATA, T_PB, T_SW2, T_END, T_ATREND, T_ERR = 1, 2, 3, 4, 5, 6, 0x0E


def features(backend, **kwargs):
    """FIFOs, the bit engine and LD/ST with the 512-word memory on the
    model; the RTL has all of them."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "BE", "BEENC", "DMEM"),
                             imem_words=IMEM, **kwargs)
    return backend.bench(**kwargs)


def card_words(etu=ETU_TEST, inverse=False):
    words = dict(CARD.words)
    words[C_ETU], words[C_CONV] = etu, int(inverse)
    return words


def reader_words(etu=ETU_TEST):
    words = dict(READER.words)
    words[R_HALF] = etu * CLK // 2
    return words


def start(backend, bench, words, threads):
    loom = backend.loom(bench, isa=ISA)
    loom.load(words)
    loom.run(list(threads), exclusive=True)
    return loom


def memory(loom, addr, count=1):
    loom.halt([0, 1, 2, 3])
    return loom.read_imem(addr, count)


def finish(bench, actor, limit=4_000_000):
    """Run until the model's script ends, then 4 of its etu more (the last
    character's guard time on the trace)."""
    assert bench.run_until(lambda: not actor.busy, limit, every=64), actor.log[-6:]
    bench.step(4 * actor.etu * CLK)


# ================================================================ the card
def boot_card(backend, *, etu=ETU_TEST, inverse=False, clk_clocks=CLK):
    """iso7816_card on thread 0, a reader model on IN0 (CLK), IN1 (RST)
    and BIDIR1 (I/O, pulled up), and a trace of the line."""
    bench = features(backend, pullups=0b10)
    reader = bench.add(ReaderModel(clk="IN0", rst="IN1", io="BIDIR1",
                                   clk_clocks=clk_clocks, etu=etu))
    trace = bench.add(IoTrace("BIDIR1", clk="IN0", rst="IN1"))
    loom = start(backend, bench, card_words(etu, inverse), [0])
    return bench, loom, reader, trace


def script(reader, *commands):
    """Activation, then each (header, data) command in turn; the
    responses collected per command."""
    out = []

    def run():
        yield from reader.activate()
        for header, data in commands:
            yield from reader.command(header, data)
            out.append(list(reader.response))
    reader.start(run())
    return out


@model_only("the RTL runs an ATR and a READ in test_card_parity_errors_both_ways, an UPDATE in the loop")
def test_card_atr_read_and_update(backend):
    """Activation: the card's ATR (3B 92 11 00 4C 4D, direct; parsed: TA1
    0x11, TD1 T=0, two historical bytes, no TCK). Then READ BINARY of 4
    bytes from offset 14 (wrapping the 16-byte file), UPDATE BINARY of 3
    bytes at offset 1 (data to the card after its procedure byte), and
    READ BINARY of those 3 back: data and 90 00 each, no error counted."""
    bench, loom, reader, trace = boot_card(backend)
    done = script(reader, ([0x00, 0xB0, 0x00, 14, 4], []),
                  ([0x00, 0xD6, 0x00, 1, 3], [0xA5, 0x00, 0xFF]),
                  ([0x00, 0xB0, 0x00, 1, 3], []))
    finish(bench, reader)
    assert reader.atr == CARD_ATR
    atr = iso.parse_atr(reader.atr)
    assert (atr.inverse, atr.interface[0], atr.hist, atr.tck) == (
        False, {"TA": 0x11, "TD": 0x00}, [0x4C, 0x4D], None)
    file = list(FILE0)
    assert done == [[file[14], file[15], file[0], file[1], 0x90, 0x00],
                    [0x90, 0x00], [0xA5, 0x00, 0xFF, 0x90, 0x00]]
    assert reader.errors_seen == 0
    assert memory(loom, C_RXERR, 3) == [0, 0, 0]
    assert memory(loom, C_FILE + 1, 3) == [0xA5, 0x00, 0xFF]


def check_char_timing(chars, etu_clocks):
    """Every edge of every character within TOL etu of a whole number of
    etu from its start bit's falling edge (the unchecked 0.2 etu); the
    worst deviation in etu."""
    worst = 0.0
    for c in chars:
        for cycle, _ in c.edges[1:]:
            off = (cycle - c.start) / etu_clocks
            dev = abs(off - round(off))
            assert 1 <= round(off) <= 10 and dev <= iso.TOL, (c, off)
            worst = max(worst, dev)
    return worst


def check_spacing(chars, etu_clocks, turns):
    """Start to start: at least 12 etu, and 16 etu where the direction
    turns (before the characters whose indices are in ``turns``)."""
    for k in range(1, len(chars)):
        gap = (chars[k].start - chars[k - 1].start) / etu_clocks
        need = iso.TURN_ETU if k in turns else iso.GUARD_ETU
        assert gap >= need - iso.TOL, (k, gap, need)


@model_only("the RTL runs these checks in test_card_parity_errors_both_ways")
def test_card_timing_on_the_pins(backend):
    """The ATR's TS starts 400 to 40000 CLK after RST rises (the card's
    500); every edge of the ATR, a 5-byte header and a 2-byte READ answer
    sits within 0.2 etu of its place; 12 etu between characters one way,
    16 where the direction turns; every character's parity even."""
    bench, loom, reader, trace = boot_card(backend)
    done = script(reader, ([0x00, 0xB0, 0x00, 0, 2], []))
    finish(bench, reader)
    assert done == [[FILE0[0], FILE0[1], 0x90, 0x00]]
    etu = ETU_TEST * CLK
    chars = trace.chars(etu)
    assert [c.value for c in chars] == CARD_ATR + [0, 0xB0, 0, 0, 2, 0xB0,
                                                   FILE0[0], FILE0[1], 0x90, 0x00]
    assert all(c.parity_ok and not c.error_signal for c in chars), [
        (k, c.value, c.parity_ok, c.error_signal) for k, c in enumerate(chars)
        if not c.parity_ok or c.error_signal]
    rst_rise = [t for t, v in trace.rst_edges if v][-1]
    delay = trace.clk_count(rst_rise, chars[0].start)
    assert iso.ATR_MIN_CLK <= delay <= iso.ATR_MAX_CLK, delay
    assert 500 <= delay <= 503, delay           # ATRD = 500 (header)
    worst = check_char_timing(chars, etu)
    check_spacing(chars, etu, turns={6, 11})
    print("ATR after %d CLK; worst edge %.3f etu" % (delay, worst))


def test_card_parity_errors_both_ways(backend):
    """T=0 repetition, both directions, measured on the line. The reader
    sends P1 of a READ with its parity bit flipped: the card's error
    signal starts 10.5 +- 0.2 etu after that start bit and lasts 1 to 2
    etu, and the reader's repetition (13 etu after the start) is taken.
    Then the reader signals an error on the card's first data byte: the
    card sends it again, starting at least 13 etu after the first copy
    (2 etu after the error signal is seen at 11). The command completes;
    the card counts one of each (RXERR, TXREP). Every edge within 0.2 etu, the
    spacing 12 etu one way and 16 where the direction turns, the ATR 400
    to 40000 CLK after RST."""
    bench, loom, reader, trace = boot_card(backend)
    reader.tx_bad = {2: 1}                      # P1 of the header, once
    reader.rx_signal = {len(CARD_ATR) + 1: 1}   # the first data byte, once
    done = script(reader, ([0x00, 0xB0, 0x00, 5, 2], []))
    finish(bench, reader)
    assert done == [[FILE0[5], FILE0[6], 0x90, 0x00]]
    assert reader.errors_seen == 1
    assert memory(loom, C_RXERR, 3) == [1, 1, 0]
    etu = ETU_TEST * CLK
    chars = trace.chars(etu)
    bad = [k for k, c in enumerate(chars) if c.error_signal]
    assert bad == [8, 13], [(c.value, c.error_signal) for c in chars]
    for k in bad:
        fall, rise = chars[k].err_edges[0][0], chars[k].err_edges[1][0]
        at, width = (fall - chars[k].start) / etu, (rise - fall) / etu
        assert abs(at - iso.ERR_AT) <= iso.TOL, at
        assert iso.ERR_MIN <= width <= iso.ERR_MAX, width
        assert chars[k + 1].value == chars[k].value
        assert (chars[k + 1].start - chars[k].start) / etu >= iso.ERR_CHECK + iso.REPEAT_AFTER - iso.TOL
    assert not chars[8].parity_ok and chars[9].parity_ok
    check_char_timing(chars, etu)
    check_spacing(chars, etu, turns={6, 12})
    rst_rise = [t for t, v in trace.rst_edges if v][-1]
    assert iso.ATR_MIN_CLK <= trace.clk_count(rst_rise, chars[0].start) <= iso.ATR_MAX_CLK


@model_only("the convention variant; the reader's inverse ATR is model-only too")
def test_card_inverse_convention(backend):
    """With CONV = 1 the card sends TS 0x3F (read as 0x03 in the direct
    convention) and everything after it in the inverse one: the reader
    model reads the same ATR bytes and a READ of 3 bytes."""
    bench, loom, reader, trace = boot_card(backend, inverse=True)
    done = script(reader, ([0x00, 0xB0, 0x00, 9, 3], []))
    finish(bench, reader)
    assert reader.inverse and reader.atr == [0x3F] + CARD_ATR[1:]
    assert done == [FILE0[9:12] + [0x90, 0x00]]
    chars = trace.chars(ETU_TEST * CLK, inverse=True)
    assert chars[0].value == iso.TS_INVERSE and all(c.parity_ok for c in chars)
    assert trace.chars(ETU_TEST * CLK)[0].value == iso.TS_INVERSE_AS_DIRECT


@model_only("error status words, four commands")
def test_card_status_words_for_bad_commands(backend):
    """An unknown INS gets 6D 00, a READ of 0 or 17 bytes 67 00, at once
    (no procedure byte); a good READ after them still works."""
    bench, loom, reader, trace = boot_card(backend)
    done = script(reader, ([0x00, 0xA4, 0x00, 0, 2], []), ([0x00, 0xB0, 0, 0, 0], []),
                  ([0x00, 0xD6, 0, 0, 17], []), ([0x80, 0xB0, 0, 3, 1], []))
    finish(bench, reader)
    assert done == [[0x6D, 0x00], [0x67, 0x00], [0x67, 0x00], [FILE0[3], 0x90, 0x00]]


@model_only("the initial etu, 372 CLK: 46 times the test etu")
def test_card_at_the_initial_etu(backend):
    """ETU = 372 (Fi 372, Di 1), the image's value: the ATR and a READ of
    one byte, every edge within 0.2 etu, the ATR 400 to 40000 CLK after
    RST."""
    bench, loom, reader, trace = boot_card(backend, etu=iso.FD_DEFAULT)
    done = script(reader, ([0x00, 0xB0, 0x00, 7, 1], []))
    finish(bench, reader, limit=20_000_000)
    assert reader.atr == CARD_ATR and done == [[FILE0[7], 0x90, 0x00]]
    chars = trace.chars(iso.FD_DEFAULT * CLK)
    check_char_timing(chars, iso.FD_DEFAULT * CLK)
    check_spacing(chars, iso.FD_DEFAULT * CLK, turns={6, 11})
    rst_rise = [t for t, v in trace.rst_edges if v][-1]
    assert iso.ATR_MIN_CLK <= trace.clk_count(rst_rise, chars[0].start) <= iso.ATR_MAX_CLK


@model_only("CLK rates the card program allows besides the reader program's")
@pytest.mark.parametrize("clk_clocks", [32, 48, 64, 100])
def test_card_follows_other_clocks(backend, clk_clocks):
    """CLK at the chip clock / 32 (1.42 MHz at 45.45 MHz, the program's
    bound), / 48, / 64 and / 100 (946, 710 and 455 kHz
    at 45.45 MHz; the card counts CLK, so the etu stretches with it): the
    ATR and a READ of 2 bytes."""
    bench, loom, reader, trace = boot_card(backend, clk_clocks=clk_clocks)
    done = script(reader, ([0x00, 0xB0, 0x00, 4, 2], []))
    finish(bench, reader)
    assert reader.atr == CARD_ATR and done == [FILE0[4:6] + [0x90, 0x00]]


# ============================================================== the reader
def w(tag, byte, errors=0):
    """iso7816_reader's output word (header): bits 14:12 the error
    signals the character took, 11:8 the tag, 7:0 the byte."""
    return (errors << 12) | (tag << 8) | byte


def boot_reader(backend, *, etu=ETU_TEST, **card_kwargs):
    """iso7816_reader on threads 1 (CLK) and 2, a card model on OUT0 (CLK),
    OUT1 (RST) and BIDIR0 (I/O, pulled up), and a trace of the line."""
    bench = features(backend, pullups=0b01)
    card = bench.add(CardModel(clk="OUT0", rst="OUT1", io="BIDIR0", etu=etu, **card_kwargs))
    trace = bench.add(IoTrace("BIDIR0", clk="OUT0", rst="OUT1"))
    loom = start(backend, bench, reader_words(etu), [1, 2])
    return bench, loom, card, trace


def activate(loom, atr, flags):
    loom.push(2, [ACTIVATE])
    got = loom.pop(2, len(atr) + 1, max_polls=10**6)
    assert got == [w(T_ATR, b) for b in atr] + [w(T_ATREND, flags)], [hex(x) for x in got]


@model_only("the RTL loop runs the reader's ATR and READ against the card program")
def test_reader_atr_and_read(backend):
    """The reader's CLK is the chip clock / 40 exactly (1.136 MHz at
    45.45 MHz) and RST rises after at least 400 CLK; it reads the card's
    ATR (direct, no TCK) and a READ BINARY of 3 bytes: the procedure
    byte (tag 3), the data, SW1, SW2 and an end word with no repetition."""
    bench, loom, card, trace = boot_reader(backend, atr=CARD_ATR)
    activate(loom, CARD_ATR, 0)
    loom.push(2, [COMMAND, 0x00, 0xB0, 0x00, 2, 3])
    got = loom.pop(2, 7)
    assert got == [w(T_PB, 0xB0)] + [w(T_DATA, b) for b in FILE0[2:5]] + [
        w(T_PB, 0x90), w(T_SW2, 0x00), w(T_END, 0)], [hex(x) for x in got]
    assert card.headers == [[0x00, 0xB0, 0x00, 2, 3]]
    rises = trace.clk_rises[1:]                 # from the end of its first period
    gaps = {b - a for a, b in zip(rises, rises[1:])}
    assert gaps == {CLK}, [(k, b - a) for k, (a, b) in enumerate(zip(trace.clk_rises, trace.clk_rises[1:])) if b - a != CLK][:5]
    rst_rise = [t for t, v in trace.rst_edges if v][0]
    assert trace.clk_count(-1, rst_rise) >= iso.RST_MIN_CLK


def test_reader_update_with_errors_both_ways(backend):
    """UPDATE BINARY of 3 bytes: the header and data go after the card's
    procedure byte. The card signals an error on the reader's second data
    byte (the reader sends it again: end word 0x0501), and sends SW1 with
    its parity flipped once (the reader's error signal, 10.5 +- 0.2 etu
    after its start, 1 to 2 etu long; the repeat taken and flagged with
    one error signal in bits 14:12)."""
    bench, loom, card, trace = boot_reader(backend, atr=CARD_ATR)
    activate(loom, CARD_ATR, 0)
    card.rx_signal = {6: 1}                     # header 5, then data byte 2
    card.tx_bad = {len(CARD_ATR) + 1: 1}        # SW1 (after the procedure byte)
    loom.push(2, [COMMAND | DATA_OUT, 0x00, 0xD6, 0x00, 6, 3, 0x11, 0x22, 0x33])
    got = loom.pop(2, 4)
    assert got == [w(T_PB, 0xD6), w(T_PB, 0x90, 1), w(T_SW2, 0x00), w(T_END, 1)], \
        [hex(x) for x in got]
    assert card.taken == [0x11, 0x22, 0x33] and card.file[6:9] == [0x11, 0x22, 0x33]
    etu = ETU_TEST * CLK
    chars = trace.chars(etu)
    err = [k for k, c in enumerate(chars) if c.error_signal]
    assert len(err) == 2, [(c.value, c.error_signal) for c in chars]
    k = err[1]                                  # the reader's error signal
    fall, rise = chars[k].err_edges[0][0], chars[k].err_edges[1][0]
    assert abs((fall - chars[k].start) / etu - iso.ERR_AT) <= iso.TOL
    assert iso.ERR_MIN <= (rise - fall) / etu <= iso.ERR_MAX
    sent = chars[len(CARD_ATR):len(CARD_ATR) + 5]     # the header
    worst = check_char_timing(sent, etu)
    check_spacing(sent, etu, turns=set())
    print("reader edges: worst %.3f etu" % worst)


@model_only("the initial etu, 372 CLK: 46 times the test etu")
def test_reader_at_the_initial_etu(backend):
    """ETUW = 7440 clocks (half of 372 CLK), the image's value: the card
    model's ATR and a READ of one byte, the reader's header edges within
    0.2 etu and 12 etu apart."""
    bench, loom, card, trace = boot_reader(backend, etu=iso.FD_DEFAULT, atr=CARD_ATR)
    activate(loom, CARD_ATR, 0)
    loom.push(2, [COMMAND, 0x00, 0xB0, 0x00, 7, 1])
    assert loom.pop(2, 5, max_polls=10**6) == [w(T_PB, 0xB0), w(T_DATA, FILE0[7]), w(T_PB, 0x90),
                                               w(T_SW2, 0), w(T_END, 0)]
    etu = iso.FD_DEFAULT * CLK
    sent = trace.chars(etu)[len(CARD_ATR):len(CARD_ATR) + 5]
    assert [c.value for c in sent] == [0x00, 0xB0, 0x00, 7, 1]
    check_char_timing(sent, etu)
    check_spacing(sent, etu, turns=set())


@model_only("ATR variants and procedure-byte variants of the RTL scenarios")
@pytest.mark.parametrize("atr, flags", [
    (iso.build_atr(groups=[{"TA": 0x11, "T": 0}, {"T": 1}, {"TA": 0x20, "TB": 0x45}],
                   hist=[1, 2, 3]), 2),
    ([0x3F] + CARD_ATR[1:], 1),
    (iso.build_atr(inverse=True, groups=[{"TC": 0x02, "T": 1}, {"TA": 0x20}]), 3),
    ([0x3B, 0x00], 0),
])
def test_reader_parses_atrs(backend, atr, flags):
    """ATRs with three groups and a TCK (T=1 offered), the card's in the
    inverse convention, an inverse one with a TCK, and the shortest (3B
    00): every byte out, then the end word's flags (bit 0 inverse, bit 1
    TCK); a READ of one byte after each works in that convention."""
    assert iso.parse_atr(atr).length == len(atr)
    bench, loom, card, trace = boot_reader(backend, atr=atr)
    activate(loom, atr, flags)
    loom.push(2, [COMMAND, 0x00, 0xB0, 0x00, 1, 1])
    assert loom.pop(2, 5) == [w(T_PB, 0xB0), w(T_DATA, FILE0[1]), w(T_PB, 0x90),
                              w(T_SW2, 0), w(T_END, 0)]


@model_only("a variant of the RTL's READ")
def test_reader_nulls_and_one_byte_procedure(backend):
    """A card that sends two NULL bytes first and then gives and takes data
    one byte at a time (INS xor 0xFF before each): a READ of 2 and an
    UPDATE of 2 both complete; every procedure byte is output (tag 3)."""
    bench, loom, card, trace = boot_reader(backend, atr=CARD_ATR, nulls=2, one_by_one=True)
    activate(loom, CARD_ATR, 0)
    loom.push(2, [COMMAND, 0x00, 0xB0, 0x00, 0, 2])
    one = 0xB0 ^ 0xFF
    assert loom.pop(2, 9) == [w(T_PB, 0x60), w(T_PB, 0x60), w(T_PB, one), w(T_DATA, FILE0[0]),
                              w(T_PB, one), w(T_DATA, FILE0[1]), w(T_PB, 0x90),
                              w(T_SW2, 0), w(T_END, 0)]
    loom.push(2, [COMMAND | DATA_OUT, 0x00, 0xD6, 0x00, 0, 2, 0x5A, 0xC3])
    one = 0xD6 ^ 0xFF
    assert loom.pop(2, 7) == [w(T_PB, 0x60), w(T_PB, 0x60), w(T_PB, one), w(T_PB, one),
                              w(T_PB, 0x90), w(T_SW2, 0), w(T_END, 0)]
    assert card.taken == [0x5A, 0xC3]


@model_only("an error path")
def test_reader_rejects_a_bad_ts(backend):
    """A first character that is neither 3B nor 3F (read directly): the
    error word 0x0E02, and I/O released."""
    bench, loom, card, trace = boot_reader(backend, atr=[0x55, 0x00])
    loom.push(2, [ACTIVATE])
    assert loom.pop(2, 1) == [w(T_ERR, 2)]


# ======================================================= reader -> card
class Board(Model):
    """The board between the two programs, one clock late: OUT0 (CLK) to
    IN0, OUT1 (RST) to IN1, and the I/O wire joining BIDIR0 (reader) and
    BIDIR1 (card) with its pull-up (``pullups`` 0b11): each pad is pulled
    low when the chip pulls the other one low."""

    def __init__(self):
        self.clk = self.rst = 0
        self.low0 = self.low1 = False

    def drive(self, drive, cycle):
        drive.set(pad_of("IN0"), self.clk)
        drive.set(pad_of("IN1"), self.rst)
        if self.low1:
            drive.pull_low(pad_of("BIDIR0"))
        if self.low0:
            drive.pull_low(pad_of("BIDIR1"))

    def observe(self, lines):
        self.clk, self.rst = lines.get(pad_of("OUT0")), lines.get(pad_of("OUT1"))
        pulled = lines.uio_oe & ~lines.uio_out
        self.low0, self.low1 = bool(pulled & 1), bool(pulled & 2)


def boot_pair(backend, *, etu=ETU_TEST, inverse=False):
    bench = features(backend, pullups=0b11)
    bench.add(Board())
    trace = bench.add(IoTrace("BIDIR1", clk="IN0", rst="IN1"))
    words = card_words(etu, inverse)
    rwords = reader_words(etu)
    assert not set(words) & set(rwords)
    words.update(rwords)
    loom = start(backend, bench, words, [0, 1, 2])
    return bench, loom, trace


def test_reader_and_card_on_two_programs(backend):
    """iso7816_reader (threads 1 and 2) and iso7816_card (thread 0) in one
    image, wired by the board: activation and the card's ATR, an UPDATE
    BINARY of 2 bytes and a READ BINARY of them back, every character
    on the shared line with even parity and no error signal, the ATR 400
    to 40000 CLK after RST, and the line's timing within 0.2 etu."""
    bench, loom, trace = boot_pair(backend)
    activate(loom, CARD_ATR, 0)
    loom.push(2, [COMMAND | DATA_OUT, 0x00, 0xD6, 0x00, 8, 2, 0xC0, 0x01])
    assert loom.pop(2, 4) == [w(T_PB, 0xD6), w(T_PB, 0x90), w(T_SW2, 0), w(T_END, 0)]
    loom.push(2, [COMMAND, 0x00, 0xB0, 0x00, 8, 2])
    assert loom.pop(2, 6) == [w(T_PB, 0xB0), w(T_DATA, 0xC0), w(T_DATA, 0x01),
                              w(T_PB, 0x90), w(T_SW2, 0), w(T_END, 0)]
    bench.step(4 * ETU_TEST * CLK)
    etu = ETU_TEST * CLK
    chars = trace.chars(etu)
    assert len(chars) == 6 + 5 + 1 + 2 + 2 + 5 + 5
    assert all(c.parity_ok and not c.error_signal for c in chars)
    rst_rise = [t for t, v in trace.rst_edges if v][-1]
    assert iso.ATR_MIN_CLK <= trace.clk_count(rst_rise, chars[0].start) <= iso.ATR_MAX_CLK
    check_char_timing(chars, etu)
    check_spacing(chars, etu, turns={6, 11, 12, 14, 16, 21})
    assert memory(loom, C_FILE + 8, 2) == [0xC0, 0x01]
