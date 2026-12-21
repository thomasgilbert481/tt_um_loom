"""L3 for the Commodore 64 Datasette programs, on the model and the RTL.

``firmware/c64tape_save.loom`` (WRITE = OUT0) writes a KERNAL tape block;
``firmware/c64tape_load.loom`` (READ = IN0) reads one. The references are
``tools.protomodels.c64tape``: its encoder makes the periods the loader is
fed (``ReadSource``: the read line, the write signal inverted), its decoder
reads the saver's pin, and ``Deck`` joins the two programs when they run
together (saver on thread 0, loader on thread 2: each spills past its
quarter, the saver by 5 words and the loader by 43).

Expected values come from the format's sources (the model's docstring: the
KERNAL listing and C64-Wiki) and the program headers' stated windows, never
from what the model or the RTL did:

* saver: every half period on the pin exactly the table's length in clocks
  (176, 256 and 336 us), the leader count asked for, each byte a marker
  (long, medium), eight bit pairs LSB first and the odd parity bit, the
  countdown $89 .. $81 then $09 .. $01, the XOR checksum, the end mark
  (long), GAP short pulses after each copy, then the line low;
* loader: the data bytes and checksum of the first good copy, the end
  words, the parity and checksum faults, the second copy used when the
  first is bad, at nominal speed and 5 % off with jitter.

Two boards. At the signed-off 45.45 MHz a byte is 8.96 ms, 407 k clocks, so
the RTL runs both programs on a board clocked at 1.5 MHz instead (one
microsecond is 1.5 clocks: the saver's halves 264, 384 and 504 clocks, the
loader's tick one clock and its windows times 1.5). Every scenario shortens
the leader (the host's P), GAP and the loader's NPIL; a KERNAL header's 27136
leader pulses are 14.3 M clocks even at 1.5 MHz. The 45.45 MHz bodies are
``model_only``.

Every body here is named ``test_c64tape_*``: test/test_fw.py collects the
bodies of all modules into one namespace.
"""

import pytest

from tools.loomasm import assemble_file, assemble_text
from tools.loomisa import REPO, load
from tools.protomodels import c64tape as C
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
IMEM = 512


class Board:
    """A clock and the ticks and tables the program headers give for it."""

    def __init__(self, name, clock_hz, save_halves, load_tick, load_table):
        self.name, self.clock_hz = name, float(clock_hz)
        self.halves = dict(zip("SML", save_halves))   # clocks
        self.load_tick = load_tick
        self.load_table = load_table                  # PMIN PSM PML PMAX

    def cycles(self, us):
        return int(round(us * self.clock_hz / 1e6))

    def __repr__(self):
        return self.name


B45 = Board("45MHz", 1e9 / 22, [8000, 11636, 15273], (45, 116),
            [200, 432, 592, 1000])
B15 = Board("1500kHz", 1_500_000, [264, 384, 504], (1, 0),
            [300, 648, 888, 1500])


def program(name, thread=0):
    """A program from ``firmware/``, moved to ``thread`` if asked."""
    path = FIRMWARE / (name + ".loom")
    if thread == 0:
        return assemble_file(path, isa=ISA, strict=True)
    text = path.read_text(encoding="utf-8")
    assert text.count(".thread 0") == 1
    text = text.replace(".thread 0", ".thread %d" % thread)
    return assemble_text(text, name + ".loom", isa=ISA, imem_words=IMEM, strict=True)


def save_image(board, gap=6, thread=0):
    """The saver with its table for ``board`` and GAP shortened."""
    prog = program("c64tape_save", thread)
    words, tbl = dict(prog.words), prog.symbols["tbl"]
    h = board.halves
    for i, v in enumerate([h["S"], h["M"], h["L"], h["S"] + h["M"], gap]):
        words[tbl + i] = v
    return words


def load_image(board, npil=4, thread=0):
    """The loader with its windows for ``board``, NPIL shortened."""
    prog = program("c64tape_load", thread)
    words, tbl = dict(prog.words), prog.symbols["tbl"]
    for i, v in enumerate(board.load_table + [npil]):
        words[tbl + i] = v
    return words


def c64_bench(backend):
    """FIFOs, the latch, the data memory, 512 words; the RTL has them all."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD", "DMEM"), imem_words=IMEM)
    return backend.bench()


def start(backend, bench, loads):
    """Load ``[(words, thread, (TICK_INT, TICK_FRAC))]`` and run the threads."""
    loom = backend.loom(bench, isa=ISA)
    words = {}
    for w, _, _ in loads:
        words.update(w)
    loom.load(words)
    for _, thread, (tint, tfrac) in loads:
        loom.write_csr(thread, "TICK_INT", tint)
        loom.write_csr(thread, "TICK_FRAC", tfrac)
    loom.run([thread for _, thread, _ in loads])
    return loom


# -------------------------------------------------------------------- saver
def save_setup(backend, board, gap=6):
    bench = c64_bench(backend)
    rec = bench.add(C.EdgeRecorder("OUT0"))
    loom = start(backend, bench, [(save_image(board, gap), 0, (1, 0))])
    return bench, loom, rec


def block_us(data, leader, gap):
    return sum(C.periods(C.block_symbols(data, leader, gap)))


def want_halves(board, symbols):
    """Every half period in clocks: two per pulse, then the lone last high
    half (a short half; program header)."""
    out = []
    for s in symbols:
        out += [board.halves[s]] * 2
    return out + [board.halves["S"]]


def check_save(rec, board, data, leader, gap):
    """The pin against the format: every half period exactly its table length
    in clocks, the copies read back by the model's decoder, then low."""
    sym = C.block_symbols(data, leader, gap)
    cyc = [c for c, _ in rec.edges]
    got = [b - a for a, b in zip(cyc, cyc[1:])]
    want = want_halves(board, sym)
    assert got == want, [(i, a, b) for i, (a, b) in enumerate(zip(got, want)) if a != b][:6]
    assert rec.edges[0][1] == 1 and rec.edges[-1][1] == 0
    rises = rec.rises()
    us = [(b - a) * 1e6 / board.clock_hz for a, b in zip(rises, rises[1:])]
    copies = C.decode(C.classify(us), min_leader=min(leader, gap))
    assert [c.ok for c in copies] == [True, True]
    assert [c.first for c in copies] == [True, False]
    assert copies[0].leader == leader and copies[1].leader == gap
    for c in copies:
        assert c.bytes == list(data) + [C.checksum(data)]


def test_c64tape_save_block(backend):
    """About 300 k clocks at the 1.5 MHz board: one data byte, a
    four-pulse leader, GAP 6; both copies judged on the pin, and the
    checksum word in OUTQ."""
    bench, loom, rec = save_setup(backend, B15)
    data = [0x3C]
    loom.push(0, [4, len(data)] + data + data)
    bench.step(B15.cycles(block_us(data, 4, 6) + 2000))
    check_save(rec, B15, data, 4, 6)
    assert loom.pop_available(0) == [C.checksum(data)] == [0x3C]
    assert loom.badop() == 0


@model_only("0.5 M clocks at 45.45 MHz; the 1.5 MHz board runs on the RTL")
def test_c64tape_save_exact_at_45mhz(backend):
    """At 45.45 MHz every half period is the whole number of clocks nearest
    176, 256 and 336 us: 8000, 11636 and 15273 (program header), with no
    drift; checked over the leader and the first countdown byte ($89)."""
    assert B45.halves == {"S": 8000, "M": 11636, "L": 15273}
    bench, loom, rec = save_setup(backend, B45)
    loom.push(0, [4, 0])
    sym = "S" * 4 + C.byte_symbols(0x89)
    bench.step(B45.cycles(sum(C.periods(sym)) + 200))
    cyc = [c for c, _ in rec.edges]
    got = [b - a for a, b in zip(cyc, cyc[1:])]
    assert got[:2 * len(sym)] == want_halves(B45, sym)[:2 * len(sym)]
    assert abs(B45.cycles(C.BYTE_US) - sum(want_halves(B45, C.byte_symbols(0x89))[:40])) <= 10


@model_only("an error path, 0.45 M clocks; the RTL runs the good block")
def test_c64tape_save_underrun(backend):
    """A data word not queued when its turn comes (two promised, one sent):
    the line goes low at once, 0x8000 is reported, the block's late words
    (one of the first copy, two of the second) are dropped as they come,
    and the next block goes out whole."""
    bench, loom, rec = save_setup(backend, B15)
    loom.push(0, [4, 2, 0x11])
    sym = "S" * 4 + "".join(C.byte_symbols(b) for b in C.countdown(True) + [0x11])
    bench.step(B15.cycles(sum(C.periods(sym)) + 3000))
    assert loom.pop_available(0) == [0x8000]
    assert rec.edges[-1][1] == 0
    loom.push(0, [0x22, 0x11, 0x22])            # the late three: dropped
    bench.step(1000)
    rec.edges[:] = []
    rec.level = 0
    data = [0x5A]
    loom.push(0, [4, 1] + data + data)
    bench.step(B15.cycles(block_us(data, 4, 6) + 2000))
    check_save(rec, B15, data, 4, 6)
    assert loom.pop_available(0) == [0x5A]


# ------------------------------------------------------------------- loader
OK, CKS, PAR, FAULT, SECOND = 0x4000, 0x8000, 0xA000, 0xC000, 0x1000


def load_setup(backend, board, npil=4):
    bench = c64_bench(backend)
    src = bench.add(C.ReadSource("IN0"))
    loom = start(backend, bench, [(load_image(board, npil), 0, board.load_tick)])
    return bench, loom, src


def play(bench, src, board, ps, lead_us=500.0):
    """Play periods (us) from ``lead_us`` on, then 2 ms of rest (the loader's
    timeout is 1000 us)."""
    last = src.play(ps, bench.cycle + board.cycles(lead_us), board.clock_hz)
    bench.step(last - bench.cycle + board.cycles(2000))


def flip_pair(sym, at):
    """The pulse pair at ``at`` read the other way ('SM' <-> 'MS')."""
    pr = sym[at:at + 2]
    assert pr in ("SM", "MS")
    return sym[:at] + pr[::-1] + sym[at + 2:]


def data_pair(leader, k, bit):
    """Index in a block's symbols of bit ``bit`` (8: parity) of data byte
    ``k`` in the first copy: leader, nine countdown bytes of 20 pulses, the
    marker."""
    return leader + 20 * (9 + k) + 2 + 2 * bit


def test_c64tape_load_parity(backend):
    """About 300 k clocks at the 1.5 MHz board: the first copy's data byte
    has its parity bit read the other way, so the loader abandons that copy (0xA000: no byte after the countdown yet) and
    reports the second copy's byte, its checksum and 0x5002 (second copy,
    good, two bytes)."""
    bench, loom, src = load_setup(backend, B15)
    data = [0xA5]
    sym = flip_pair(C.block_symbols(data, 8, 8), data_pair(8, 0, 8))
    play(bench, src, B15, C.periods(sym))
    assert loom.pop_available(0) == [PAR | 0, 0xA5, 0xA5, OK | SECOND | 2]
    assert loom.badop() == 0


def test_c64tape_load_fault(backend):
    """The PHY-GL-SDF candidate (about 35 k clocks at the 1.5 MHz board):
    the second countdown byte's first bit is two shorts, not a bit; the
    loader abandons the copy with 0xC000 (first copy, no byte after the
    countdown) and hunts again."""
    bench, loom, src = load_setup(backend, B15)
    sym = "S" * 8 + C.byte_symbols(0x89) + C.byte_symbols(0x88)
    at = 8 + 20 + 2
    assert sym[at:at + 2] == "SM"
    sym = sym[:at + 1] + "S" + sym[at + 2:]
    play(bench, src, B15, C.periods(sym))
    assert loom.pop_available(0) == [FAULT | 0]
    assert loom.badop() == 0


@model_only("0.3 M clocks; the RTL runs the parity case, which covers it")
def test_c64tape_load_block(backend):
    """A good block: the first copy's data and checksum and 0x4002; the
    second copy checked, not pushed: 0x5002."""
    bench, loom, src = load_setup(backend, B15)
    data = [0x5A]
    play(bench, src, B15, C.periods(C.block_symbols(data, 8, 8)))
    assert loom.pop_available(0) == [0x5A, 0x5A, OK | 2, OK | SECOND | 2]


@model_only("0.3 M clocks, an error path")
def test_c64tape_load_bad_checksum(backend):
    """Bits 0 and 1 of the data byte read the other way in both copies (the
    parity still right): each copy's bytes as they came, then 0x8002 and
    0x9002."""
    bench, loom, src = load_setup(backend, B15)
    data = [0x18]
    sym = C.block_symbols(data, 8, 8)
    second = 8 + len(C.copy_symbols(data, True, 8))
    for base in (0, second - 8):
        sym = flip_pair(flip_pair(sym, base + data_pair(8, 0, 0)), base + data_pair(8, 0, 1))
    ps = C.periods(sym)
    t0 = bench.cycle + B15.cycles(500)
    last = src.play(ps, t0, B15.clock_hz)
    bench.step(t0 + B15.cycles(sum(ps[:second])) - bench.cycle)
    got = loom.pop_available(0)                 # OUTQ holds four: read between copies
    bench.step(last - bench.cycle + B15.cycles(2000))
    assert got + loom.pop_available(0) == [0x1B, 0x18, CKS | 2, 0x1B, 0x18, CKS | SECOND | 2]


@model_only("0.6 M clocks; the RTL runs nominal speed")
@pytest.mark.parametrize("k", [0.95, 1.05])
def test_c64tape_load_tape_speed(backend, k):
    """The tape 5 % fast and 5 % slow, each period with up to 15 us of
    jitter of its own: read whole."""
    bench, loom, src = load_setup(backend, B15)
    data = [0x6E]
    play(bench, src, B15, C.vary(C.periods(C.block_symbols(data, 8, 8)), k, 15.0))
    assert loom.pop_available(0) == [0x6E, 0x6E, OK | 2, OK | SECOND | 2]


@model_only("the window edges, 0.6 M clocks")
@pytest.mark.parametrize("k", [0.90, 1.14])
def test_c64tape_load_speed_limits(backend, k):
    """Inside the stated tolerance (0.89 .. 1.15, program header) at both
    ends; data 0x00 reads every bit value of the parity and countdown."""
    bench, loom, src = load_setup(backend, B15)
    data = [0x00]
    play(bench, src, B15, C.vary(C.periods(C.block_symbols(data, 8, 8)), k))
    assert loom.pop_available(0) == [0x00, 0x00, OK | 2, OK | SECOND | 2]


# ----------------------------------------------------------------- together
@model_only("0.3 M clocks; each program runs on the RTL alone")
def test_c64tape_save_and_load_together(backend):
    """The saver (thread 0, OUT0) recorded and played into the loader
    (thread 2, IN0) through ``Deck`` (inverted): the loader reports the byte,
    the checksum, 0x4002 and 0x5002; the saver its checksum."""
    bench = c64_bench(backend)
    bench.add(C.Deck("OUT0", "IN0"))
    loom = start(backend, bench, [(save_image(B15, gap=8), 0, (1, 0)),
                                  (load_image(B15, thread=2), 2, B15.load_tick)])
    data = [0xC3]
    loom.push(0, [8, 1] + data + data)
    bench.step(B15.cycles(block_us(data, 8, 8) + 3000))
    assert loom.pop_available(0) == [0xC3]
    assert loom.pop_available(2) == [0xC3, 0xC3, OK | 2, OK | SECOND | 2]
    assert loom.badop() == 0
