"""L3-ASI on the model and the RTL: firmware/asi_master.loom and asi_slave.loom.

The master (thread 0, TX = OUT0, RX = IN0) sends the host's AS-i requests
and reads the slave answers; the slave (thread 0 alone, or thread 2 beside
the master on OUT1 and IN1) reports every request and answers data exchange
to its address. ``tools.protomodels.asi.AsiLink`` is the logic side of the
modem: one wire each way, driven by a chip pin or a model node and decoded.

Expected values come from the open sources the reference model cites (the
IDT ASI4U data sheet for the line code, the telegram fields, the parity and
the receiver's timing rules; the Lenze manual for the bit time and the
pauses; the master pause of 3 to 10 bit times is UNCHECKED) and from the
program headers (host word formats), never from what the model or the RTL
did. Pin timing is measured on the wires: every edge of every telegram the
chip sends against the ASI4U receiver's windows (``check_tx``), every
answer the chip slave sends against the master pause, every request the
chip master sends after an answer against the slave pause.

Clock: every body runs at the real AS-i rate on the signed-off 45.45 MHz
clock: a tick of a quarter bit, TICK_INT 68 and TICK_FRAC 45 (68.176
clocks, 1.50002 us; ``STD``), so a bit is about 273 clocks and an exchange
about 7,000. The wires are read at 45.45 clocks a microsecond (``US``);
the RTL harness counts clocks only.

Every body takes a ``backend`` (``tools/tests/fw_backend.py``): pytest runs
them on the golden model, ``test/test_fw.py`` on the RTL.
"""

import pytest

from tools.loomasm import assemble_file, assemble_text
from tools.loomisa import REPO, load
from tools.protomodels import asi as A
from tools.tests.fw_backend import model_only

ISA = load()
MASTER = REPO / "firmware" / "asi_master.loom"
SLAVE = REPO / "firmware" / "asi_slave.loom"
IMEM = 512

STD = (68, 45)                      # a quarter bit at 45.45 MHz (headers)
US = 45.45                          # clocks per microsecond
TICK_US = A.BIT_US / 4

# master status bits and slave report bits (program headers)
PARITY, MANCH, NONE = 1 << 8, 1 << 9, 1 << 10
ANSWERED, S_PARITY, S_MANCH = 1 << 13, 1 << 14, 1 << 15


def asi_bench(backend):
    """FIFOs, the bit engine with slice A's encoders and the 512-word
    memory on the model; the RTL has all of them and takes no keyword."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "BE", "BEENC"), imem_words=IMEM)
    return backend.bench()


def start(backend, bench, image, threads=(0,)):
    loom = backend.loom(bench, isa=ISA)
    loom.load(image)
    for t in threads:
        loom.write_csr(t, "TICK_INT", STD[0])
        loom.write_csr(t, "TICK_FRAC", STD[1])
    loom.run(list(threads))
    return loom


def polls(us_of_link):
    """Host polls (about 40 clocks each) for ``us_of_link`` microseconds."""
    return int(us_of_link * US) // 40 + 2000


def status_of(data, flags=0):
    """A master status word for an answer with inputs ``data``, read whole."""
    return flags | (A.parity(A.bits_of(data, 4)) << 4) | data


def assert_sent_well(frames):
    for f in frames:
        assert A.check_tx(f) == [], (f.bits, A.check_tx(f))


# ------------------------------------------------------------------ master
def master_setup(backend, **slave_kw):
    """The chip master with a model slave at address 5; returns ``(bench,
    loom, link, slave)``."""
    bench = asi_bench(backend)
    slave = A.AsiSlaveNode(US, address=5, **slave_kw)
    link = bench.add(A.AsiLink(US, ("OUT0", "IN0"), slave))
    loom = start(backend, bench, assemble_file(MASTER, isa=ISA, strict=True).words)
    return bench, loom, link, slave


def exchange(loom, outputs, address=5):
    """One data exchange through the chip master: ``(status, delay)``."""
    loom.push(0, [A.host_word(*A.data_exchange(address, outputs))])
    return tuple(loom.pop(0, 2, max_polls=polls(400)))


def test_master_exchange_parity_and_no_answer(backend):
    """Data exchange to a model slave at address 5 that answers inputs 0x7
    18 us (3 bit times) after the request: status 0x17, the delay the wire
    shows; the next request (odd payload: PB = 1), already queued, 7
    ticks after the answer.
    Then the slave answers with its parity bit inverted (PARITY, the bits
    as received) and then not at all (NONE after the window, 10 bit times
    and a half-bit). Every request is sent well, with even parity."""
    bench, loom, link, slave = master_setup(backend, inputs=0x7)
    words = [A.host_word(*A.data_exchange(5, o)) for o in (0xA, 0x2)]
    loom.push(0, words)
    status, delay = loom.pop(0, 2, max_polls=polls(400))
    assert status == status_of(0x7) == 0x17, hex(status)
    assert abs(delay * TICK_US - (A.MASTER_PAUSE[0] + A.HALF_US)) <= TICK_US
    assert tuple(loom.pop(0, 2, max_polls=polls(400)))[0] == 0x17
    assert slave.outputs == 0x2
    d, u = link.down.frames, link.up.frames
    assert [f.bits for f in d] == [A.request_bits(*A.data_exchange(5, o)) for o in (0xA, 0x2)]
    assert abs(A.pause_us(d[0], u[0]) - A.MASTER_PAUSE[0]) < 0.1
    gap = A.pause_us(u[0], d[1])
    assert A.SLAVE_PAUSE[0] <= gap <= A.SLAVE_PAUSE[1], gap
    slave.flip_parity = True
    bad = A.answer_bits(0x7, flip_parity=True)
    assert exchange(loom, 0x5)[0] == PARITY | (bad[5] << 4) | 0x7
    slave.silent = True
    assert exchange(loom, 0x5) == (NONE, 0)
    bench.step(int(40 * US))
    d = link.down.frames
    assert len(d) == 4 and all(f.valid and f.parity_ok for f in d)
    assert_sent_well(d)
    assert loom.badop() == 0


@model_only("the error path; the receiver is the one the RTL runs in the exchange")
@pytest.mark.parametrize("fault", [{"no_mid": 2}, {"no_mid": 6}, {"extra_bit": True}])
def test_master_flags_a_manchester_or_length_error(backend, fault):
    """An answer with no transition in the middle of I2 or of the end bit,
    or one bit too long: MANCH, the data 0; the next exchange, with a good
    answer, is read as usual."""
    bench, loom, link, slave = master_setup(backend, inputs=0x9, **fault)
    assert exchange(loom, 0x1)[0] == MANCH
    slave.no_mid, slave.extra_bit = None, False
    assert exchange(loom, 0x1)[0] == status_of(0x9)


@model_only("the window's edges; NONE itself runs on the RTL")
@pytest.mark.parametrize("pause_bits, ok", [(10, True), (11, False)])
def test_master_window_ends_at_ten_bit_times(backend, pause_bits, ok):
    """A slave answering after a master pause of 10 bit times is read; one
    answering after 11 is not (NONE)."""
    bench, loom, link, slave = master_setup(backend, inputs=0x4,
                                            pause_us=pause_bits * A.BIT_US)
    status, delay = exchange(loom, 0x2)
    if ok:
        assert status == status_of(0x4)
        assert abs(delay * TICK_US - (pause_bits * A.BIT_US + A.HALF_US)) <= TICK_US
    else:
        assert (status, delay) == (NONE, 0)


# ------------------------------------------------------------------- slave
def slave_setup(backend, address=7, inputs=0x9):
    """The chip slave (thread 0) at ``address`` with ``inputs``, and a
    model master; returns ``(bench, loom, link, master)``."""
    bench = asi_bench(backend)
    master = A.AsiMasterNode(US)
    link = bench.add(A.AsiLink(US, master, ("OUT0", "IN0")))
    loom = start(backend, bench, assemble_file(SLAVE, isa=ISA, strict=True).words)
    loom.push(0, [(address << 4) | inputs])
    bench.step(int(20 * US))
    return bench, loom, link, master


def send(bench, master, link, bits, **kw):
    """A request from the model master 20 us after the last telegram on
    either wire (a slave pause and more), then the time for an answer."""
    frames = link.down.frames + link.up.frames
    at = master.cycle + 2
    if frames:
        at = max(at, max(f.end for f in frames) + int(20 * US))
    tr = master.send(bits, at=at, **kw)
    bench.step(tr.end - master.cycle + int(120 * US))
    return tr


def report(loom):
    return loom.pop(0, 1, max_polls=polls(200))[0]


def test_slave_answers_and_rejects(backend):
    """The chip slave at address 7 with inputs 0x9. A data exchange to it
    (outputs 0xC) is reported ANSWERED and answered with 0x9, sent well,
    its start bit 3 bit times after the request (inside the master pause,
    3 to 10 bit times). The same request with its parity bit inverted is
    reported PARITY; one with no transition in the middle of A2 MANCH; a
    data exchange to address 8 and a write parameter (I4 = 1) to address 7
    are reported and not answered. Then the host sets inputs 0x2 and the
    next data exchange is answered with them."""
    bench, loom, link, master = slave_setup(backend)
    dexg = A.data_exchange(7, 0xC)
    tr = send(bench, master, link, A.request_bits(*dexg))
    assert report(loom) == ANSWERED | (7 << 5) | 0xC
    assert tr.reply is not None and tr.reply.bits == A.answer_bits(0x9)
    assert_sent_well([tr.reply])
    pause = A.pause_us(link.down.frames[-1], tr.reply)
    assert A.MASTER_PAUSE[0] <= pause <= A.MASTER_PAUSE[0] + 0.5, pause
    assert send(bench, master, link, A.request_bits(*dexg, flip_parity=True)).reply is None
    assert report(loom) == S_PARITY | (7 << 5) | 0xC
    assert send(bench, master, link, A.request_bits(*dexg), no_mid=4).reply is None
    assert report(loom) == S_MANCH
    for cb, addr, info in ((0, 8, 0xC), (0, 7, 0x1C)):
        assert send(bench, master, link, A.request_bits(cb, addr, info)).reply is None
        assert report(loom) == (addr << 5) | info
    loom.push(0, [(7 << 4) | 0x2])
    tr = send(bench, master, link, A.request_bits(*dexg))
    assert report(loom) == ANSWERED | (7 << 5) | 0xC
    assert tr.reply.bits == A.answer_bits(0x2)
    assert len(link.up.frames) == 2
    assert loom.badop() == 0


@model_only("the error path; the receiver is the one the RTL runs")
@pytest.mark.parametrize("fault", [{"extra_bit": True}, {"no_mid": 13}])
def test_slave_rejects_a_long_request_or_a_bad_end_bit(backend, fault):
    """A request one bit too long, or with no transition in the middle of
    its end bit: MANCH, not answered; the next request is answered."""
    bench, loom, link, master = slave_setup(backend)
    bits = A.request_bits(*A.data_exchange(7, 0x1))
    assert send(bench, master, link, bits, **fault).reply is None
    assert report(loom) == S_MANCH
    assert send(bench, master, link, bits).reply.bits == A.answer_bits(0x9)
    assert report(loom) == ANSWERED | (7 << 5) | 0x1


# ---------------------------------------------------------------- together
def together_image():
    """The master on thread 0 (OUT0, IN0) and the slave on thread 2 (OUT1,
    IN1): the slave's file with only its ``.thread`` and ``.pins`` lines
    changed, both assembled for the 512-word memory, as one image."""
    words = {}
    for path, edits in ((MASTER, ()),
                        (SLAVE, ((".thread 0", ".thread 2"),
                                 (".pins   TX = OUT0, RX = IN0",
                                  ".pins   TX = OUT1, RX = IN1")))):
        text = path.read_text(encoding="utf-8")
        for old, new in edits:
            assert text.count(old) == 1, old
            text = text.replace(old, new)
        prog = assemble_text(text, path.name, isa=ISA, imem_words=IMEM, strict=True)
        assert prog.diagnostics == []
        overlap = set(words) & set(prog.words)
        assert not overlap, "the programs overlap at %s" % sorted(overlap)[:4]
        words.update(prog.words)
    return words


def test_asi_master_and_slave_together(backend):
    """The master on thread 0 and the slave (address 12, inputs 0xB) on
    thread 2, each with its own pins, the bench wiring master TX to slave
    RX and slave TX to master RX. Three requests queued at once: data
    exchange to 12, to 13 (no slave: NONE) and to 12 again. Both programs
    report what the headers say; on the wires every telegram is sent well,
    the answers 3 bit times after their requests and every request after
    an answer one slave pause (9 to 12 us) later."""
    bench = asi_bench(backend)
    link = bench.add(A.AsiLink(US, ("OUT0", "IN0"), ("OUT1", "IN1")))
    loom = start(backend, bench, together_image(), threads=(0, 2))
    loom.push(2, [(12 << 4) | 0xB])
    bench.step(int(20 * US))
    reqs = [A.data_exchange(a, o) for a, o in ((12, 0x6), (13, 0x1), (12, 0x8))]
    loom.push(0, [A.host_word(*r) for r in reqs])
    got = [tuple(loom.pop(0, 2, max_polls=polls(400))) for _ in reqs]
    assert [g[0] for g in got] == [status_of(0xB), NONE, status_of(0xB)]
    reports = loom.pop(2, 3, max_polls=polls(200))
    assert reports == [ANSWERED | (12 << 5) | 0x6, (13 << 5) | 0x1,
                       ANSWERED | (12 << 5) | 0x8]
    bench.step(int(40 * US))
    d, u = link.down.frames, link.up.frames
    assert [f.bits for f in d] == [A.request_bits(*r) for r in reqs]
    assert [f.bits for f in u] == [A.answer_bits(0xB)] * 2
    assert_sent_well(d + u)
    for req, ans in ((d[0], u[0]), (d[2], u[1])):
        assert A.MASTER_PAUSE[0] <= A.pause_us(req, ans) <= A.MASTER_PAUSE[0] + 0.5
    gap = A.pause_us(u[0], d[1])
    assert A.SLAVE_PAUSE[0] <= gap <= A.SLAVE_PAUSE[1], gap
    assert loom.badop() == 0
