"""L3-PROFIBUS on the model and the RTL: firmware/profibus_master.loom and
firmware/profibus_slave.loom, the PROFIBUS DP data link layer (D-035).

The master program (thread 0, TX = OUT0, RX = IN0, DE = OUT2) runs
against ``tools.protomodels.profibus.ProfibusSlave``; the slave program
(thread 2, TX = OUT1, RX = IN1, DE = OUT3) answers ``ProfibusMaster``;
together, both chip nodes sit on one ``ProfibusBus``, the RS-485 line on
the logic side of the transceivers (each node drives it while its DE is
high; every RX hears it).

What is expected comes from the sources ``protomodels.profibus`` cites
(11-bit characters with even parity, the telegram formats, the FCS, the
FC codes, no pause between the characters of a telegram, the 33-bit sync
time, min TSDR of 11 bit times) and from the program headers (host words,
status codes, the slot time, the 11.5-bit answer delay), never from what
the model or the RTL did. Every character the chip sends is decoded from
the line, its parity bit checked, each of its edges held to the nominal
grid of its start edge, and the characters of a telegram held back to
back.

Clock and rate. Every scenario counts clocks of the signed-off clock,
45.45 MHz (22 ns), where a 500 kbit/s bit is 90.9 clocks: the programs'
quarter bit, 22 + 186/256, is a quarter of 90.906 clocks (499.96 kbit/s). Every
scenario, on both backends, runs at that real rate: no scaled build is
needed. 1.5 Mbit/s (30.3 clocks a bit) is not met; one test shows the
deadline checker's verdict on that build. The RTL harness drives a 20 ns
clock; every check counts clocks, so it holds at 45.45 MHz too.

The RTL set is three scenarios (the slave's FDL Status, the master's
time-out, both programs together); the rest are marked model_only.

Every scenario's name starts with ``test_profibus_``: test/test_fw.py
loads every module together and refuses a duplicate name.
"""

import functools

import pytest

from tools.loomasm import AsmError, assemble_text
from tools.loomisa import REPO, load
from tools.protomodels.profibus import (BROADCAST, DATA_EXCHANGE_REQ, FC_DL, FC_FCB,
                                        FC_FCV, FC_OK, FDL_STATUS_REQ, MIN_TSDR_BITS,
                                        SC, SYN_BITS, ProfibusBus, ProfibusMaster,
                                        ProfibusSlave, decode, parity, sd1, sd2, sd4,
                                        telegrams, worst_edge)
from tools.tests.fw_backend import model_only

ISA = load()
MASTERP = REPO / "firmware" / "profibus_master.loom"
SLAVEP = REPO / "firmware" / "profibus_slave.loom"
QBI, QBF = 22, 186
BIT = 4 * (QBI + QBF / 256)      # 90.906 clocks: 500 kbit/s at 45.45 MHz
EDGE_CLOCKS = 2                  # staged edges land on the tick; the divider's
                                 # fractional step moves a tick by under a clock
# profibus_master.loom's header: the status codes and the slot time.
OK, NOREP, CHAR, FRAME, FCSE, CUT, LONG, ADDR = range(8)
SLOT_QUARTER_BITS = 4 * 200      # TMO x UNIT: TSL = 200 bit times
ANSWER_BITS = 11.5               # profibus_slave.loom's header: DLY = 46 quarter bits
TS = 2                           # the master's station address in the tests
SLAVE = 5                        # the slave's
MASTER_PINS = ("OUT0", "IN0", "OUT2")
SLAVE_PINS = ("OUT1", "IN1", "OUT3")
DX = DATA_EXCHANGE_REQ | FC_FCV  # 0x5D: SRD high, FCV set, FCB clear


@functools.lru_cache(maxsize=None)
def program(path, qbi=QBI, qbf=QBF):
    """The program assembled with ``--strict``, for another rate by
    changing its ``.equ QBI`` and ``QBF`` lines."""
    text = path.read_text(encoding="utf-8")
    for name, value in (("QBI", qbi), ("QBF", qbf)):
        old = [l for l in text.splitlines() if l.startswith("        .equ    %s = " % name)]
        assert len(old) == 1, name
        text = text.replace(old[0], "        .equ    %s = %d" % (name, value))
    return assemble_text(text, path.name, isa=ISA, strict=True)


def status(code, n=0):
    return 0x8000 | code << 12 | n


def pb_bench(backend, *, master=False, slave=False, address=SLAVE):
    """The chip with the chosen programs on ``ProfibusBus``; returns
    ``(bench, loom, bus)``. The master program gets TS, the slave
    ``address``."""
    chips = ([MASTER_PINS] if master else []) + ([SLAVE_PINS] if slave else [])
    bus = ProfibusBus(chips)
    if backend.name == "model":
        bench = backend.bench(features=("FIFO", "SETPD", "DMEM"), imem_words=512)
    else:
        bench = backend.bench()
    bench.add(bus)
    loom = backend.loom(bench, isa=ISA)
    words = {}
    for on, path in ((master, MASTERP), (slave, SLAVEP)):
        if on:
            words.update(program(path).words)
    loom.load(words, verify=backend.name == "model")
    loom.run(([0] if master else []) + ([2] if slave else []))
    if master:
        loom.push(0, [TS])
    if slave:
        loom.push(2, [address])
    bench.step(200)
    return bench, loom, bus


def drain(bench, loom, thread, done, max_clocks, chunk=500):
    """Step the bench, popping ``OUTQ[thread]`` every ``chunk`` clocks,
    until ``done(words)``; returns the words."""
    words = []
    spent = 0
    while not done(words):
        assert spent < max_clocks, ("timed out", [hex(w) for w in words])
        bench.step(chunk)
        spent += chunk
        words += loom.pop_available(thread)
    return words


def has_status(words):
    return any(w & 0x8000 for w in words)


def chip_telegram(bus, since=0, until=None, bit=BIT):
    """The one telegram the chip put on the line in the window: every
    character with its even parity bit right and a high stop bit, every
    edge within EDGE_CLOCKS of the grid of its start edge, the characters
    back to back (each start bit 11 bits after the last one's, no idle
    bit: [WP])."""
    chars = decode(bus.edges, bit, since, until)
    assert chars, "nothing sent"
    for c in chars:
        assert c.ok, c
        assert worst_edge(c) * bit <= EDGE_CLOCKS + 1e-6, (c, worst_edge(c) * bit)
    for a, b in zip(chars, chars[1:]):
        assert abs(b.start - a.start - 11 * bit) <= EDGE_CLOCKS, (a, b)
    return chars


def de_covers(de_edges, first, last, bit=BIT):
    """DE rises before the first start bit (a bit or so) and falls within a
    bit after the last stop bit's end: the driver is on for the whole
    telegram and off soon after."""
    rises = [c for c, v in de_edges if v == 1 and c <= first]
    falls = [c for c, v in de_edges if v == 0 and c >= last + 11 * bit - EDGE_CLOCKS]
    assert rises and first - rises[-1] <= 2 * bit, (de_edges, first)
    assert falls and falls[0] - (last + 11 * bit) <= bit, (de_edges, last)


# ------------------------------------------------------------- the programs
@pytest.mark.parametrize("path,thread,lo,hi", [(MASTERP, 0, 0x000, 0x0DE),
                                               (SLAVEP, 2, 0x100, 0x1E0)])
def test_profibus_programs_assemble_strict_with_no_diagnostic(path, thread, lo, hi):
    """L2-DEADLINE: every pair proved at the 22-clock tick (a quarter bit at 500 kbit/s);
    nothing unbounded; no staged edge late. Each program spills into the
    next thread's quarter (threads 1 and 3 stay stopped) and keeps its
    buffers above its code, so the two load together."""
    prog = program(path)
    assert prog.diagnostics == []
    assert list(prog.threads) == [thread]
    report = prog.deadlines[thread]
    assert report.period == 22
    assert report.pairs and not report.infeasible and not report.unbounded
    assert report.worst_slack >= 5          # every staged edge exact
    code = [a for a in prog.words if a < hi]
    assert lo <= min(code) and max(code) < hi
    assert all(a >= hi for a in prog.words if a not in code)


@pytest.mark.parametrize("path", [MASTERP, SLAVEP])
def test_profibus_1m5_is_not_met(path):
    """At 1.5 Mbit/s the quarter bit is 7 + 147/256 clocks: the deadline
    checker finds pairs it cannot meet (the headers say so), so --strict
    refuses that build."""
    with pytest.raises(AsmError) as err:
        program(path, 7, 147)
    assert "deadline cannot be met" in str(err.value), str(err.value)[:400]


# ------------------------------------------------------- the slave program
def slave_exchange(backend, frames, n_answer, *, rate=1.0, spacing=None, flip=(),
                   inputs=(), max_bits=400, lead=40):
    """A model master sends ``frames`` to the slave program: the first
    ``lead`` bits after set-up, each next one ``spacing`` bits after the
    last one's start (or back to back), ``flip`` flipping the parity of
    those characters (indices into all of them); the host first pushes
    ``inputs`` (INQ words). Steps until ``n_answer`` characters came back,
    then 30 bits more. Returns ``(bench, loom, bus, m, t0)``, ``t0`` the
    cycle after set-up."""
    bench, loom, bus = pb_bench(backend, slave=True)
    if inputs:
        loom.push(2, list(inputs))
    t0 = bench.cycle
    m = ProfibusMaster(bit=BIT * rate)
    bus.attach(m)
    if spacing is None:
        m.send([b for f in frames for b in f], at=t0 + int(lead * BIT), flip=flip)
    else:
        k = 0
        for i, f in enumerate(frames):
            m.queue(f, at=t0 + int((lead + i * spacing) * BIT * rate),
                    flip=[j - k for j in flip if k <= j < k + len(f)])
            k += len(f)
    spent = 0
    while len(m.answer()) < n_answer:
        assert spent < max_bits * BIT, m.answer()
        bench.step(int(5 * BIT))
        spent += int(5 * BIT)
    bench.step(int(30 * BIT))
    return bench, loom, bus, m, t0


def answer_after(bus, m, req_frame_len):
    """The chip's answer on the line: the characters after the model
    master's last request character, checked by :func:`chip_telegram`,
    and the time from the end of that character's stop bit to the
    answer's start edge."""
    req_last = m.sent_starts[-1]
    ans = chip_telegram(bus, req_last + int(11 * BIT))
    return ans, ans[0].start - (req_last + 11 * BIT * (m.bit / BIT))


def test_profibus_slave_answers_fdl_status(backend):
    """The PHY-GL-SDF candidate. FDL Status (SD1, FC 0x49) from master 2 to
    slave 5: 10 05 02 49 50 16, sent after 40 idle bits, gets the SD1
    status answer 10 02 05 00 07 16 (FC 0x00: a slave, OK). At 500 kbit/s
    on both backends: every character's parity bit is even, every edge
    lies within 2 clocks of its grid (90.9 clocks a bit), the six go back
    to back, the answer starts at least min TSDR (11 bit times) after the
    request's last stop bit and within a bit of the programmed 11.5, and DE
    covers the answer."""
    bench, loom, bus, m, t0 = slave_exchange(backend, [sd1(SLAVE, TS, FDL_STATUS_REQ)], 6)
    assert m.answer() == sd1(TS, SLAVE, FC_OK) and m.answer_ok()
    ans, delay = answer_after(bus, m, 6)
    assert [c.value for c in ans] == sd1(TS, SLAVE, FC_OK)
    assert MIN_TSDR_BITS * BIT <= delay <= (ANSWER_BITS + 1) * BIT, delay / BIT
    de_covers(bus.de_edges[0], ans[0].start, ans[-1].start)
    assert bus.collisions == []
    assert loom.pop_available(2) == []          # FDL Status reports nothing


@model_only("the RTL set is kept to three scenarios; the together scenario runs a Data_Exchange with SD2 both ways on the RTL")
def test_profibus_slave_data_exchange_sd2_both_ways(backend):
    """Data_Exchange (SD2, FC 0x5D: SRD high, FCV) with three output
    bytes, the host's INQ word 0xBBAA: the answer is SD2 with FC 0x08 (DL)
    and the input bytes AA BB, back to back, inside the window; OUTQ gets
    the outputs packed two to a word, then the status d = 1, n = 3."""
    req = sd2(SLAVE, TS, DX, [0x11, 0x22, 0x33])
    bench, loom, bus, m, t0 = slave_exchange(backend, [req], 11, inputs=[0xBBAA])
    want = sd2(TS, SLAVE, FC_DL, [0xAA, 0xBB])
    assert m.answer() == want and m.answer_ok()
    ans, delay = answer_after(bus, m, len(req))
    assert [c.value for c in ans] == want
    assert MIN_TSDR_BITS * BIT <= delay <= (ANSWER_BITS + 1) * BIT
    de_covers(bus.de_edges[0], ans[0].start, ans[-1].start)
    assert loom.pop_available(2) == [0x2211, 0x0033, 0x8000 | 0x100 | 3]


@model_only("SC path; the RTL runs the SD1 and SD2 answers")
def test_profibus_slave_answers_sc_without_inputs(backend):
    """Data_Exchange with no input word in INQ gets SC (0xE5) with a good
    parity bit; the outputs and a status with d = 0 still reach OUTQ. A
    Data_Exchange in SD1 form (no outputs, FC 0x7D: FCB set) with no
    input word gets SC too, status n = 0."""
    req = sd2(SLAVE, TS, DX, [0x5A, 0xA5])
    bench, loom, bus, m, t0 = slave_exchange(backend, [req], 1)
    assert m.answer() == [SC] and m.answer_ok()
    ans, delay = answer_after(bus, m, len(req))
    assert [c.value for c in ans] == [SC]
    assert MIN_TSDR_BITS * BIT <= delay <= (ANSWER_BITS + 1) * BIT
    assert loom.pop_available(2) == [0xA55A, 0x8000 | 2]
    bench, loom, bus, m, t0 = slave_exchange(backend, [sd1(SLAVE, TS, DX | FC_FCB)], 1)
    assert m.answer() == [SC]
    assert loom.pop_available(2) == [0x8000]


@model_only("error paths; the RTL runs the good exchanges")
def test_profibus_slave_ignores_bad_and_foreign_telegrams(backend):
    """Each 200 bits after the last one's start (a sync time apart): an FDL Status with
    a bad FCS, one with a flipped parity bit, one to address 6, one to
    broadcast 127, one to slave 5 through a SAP (DA 0x85), one from a
    master with a SAP (SA 0x82), an SD4 token frame to 5, a request with
    an unknown FC (0x4E) and a Data_Exchange with too many outputs (5):
    no answer to any. Then FDL Status to 5: one answer."""
    bad = sd1(SLAVE, TS, FDL_STATUS_REQ)
    bad[4] ^= 1
    frames = [bad, sd1(SLAVE, TS, FDL_STATUS_REQ), sd1(6, TS, FDL_STATUS_REQ),
              sd1(BROADCAST, TS, FDL_STATUS_REQ), sd1(SLAVE | 0x80, TS, FDL_STATUS_REQ),
              sd1(SLAVE, TS | 0x80, FDL_STATUS_REQ), sd4(SLAVE, TS),
              sd1(SLAVE, TS, 0x4E), sd2(SLAVE, TS, DX, [1, 2, 3, 4, 5]),
              sd1(SLAVE, TS, FDL_STATUS_REQ)]
    n_before = sum(len(f) for f in frames[:1])
    bench, loom, bus, m, t0 = slave_exchange(backend, frames, 6, spacing=200,
                                             flip=[n_before + 2], max_bits=2400)
    assert m.answer() == sd1(TS, SLAVE, FC_OK)
    chars = decode(bus.edges, BIT, t0)
    groups = telegrams(chars, BIT)
    assert len(groups) == len(frames) + 1           # one answer, after the last
    assert [c.value for c in groups[-1]] == sd1(TS, SLAVE, FC_OK)
    assert loom.pop_available(2) == []


@model_only("a sync-time path; the RTL runs requests after a long idle")
def test_profibus_slave_honours_the_sync_time(backend):
    """An SD4 token frame, then 20 idle bits, then FDL Status to 5: not
    taken (the line was idle less than TSYN, 33 bit times, before it).
    Then, 40 idle bits after that request, the same request: answered."""
    tok = sd4(9, TS)
    req = sd1(SLAVE, TS, FDL_STATUS_REQ)
    bench, loom, bus = pb_bench(backend, slave=True)
    t0 = bench.cycle
    m = ProfibusMaster(bit=BIT)
    bus.attach(m)
    start = t0 + int(40 * BIT)
    m.queue(tok, at=start)
    m.queue(req, at=start + int((3 * 11 + 20) * BIT))
    m.queue(req, at=start + int((3 * 11 + 20 + 6 * 11 + 40) * BIT))
    bench.step(int(400 * BIT))
    groups = telegrams(decode(bus.edges, BIT, t0), BIT)
    assert [[c.value for c in g] for g in groups] == [tok, req, req, sd1(TS, SLAVE, FC_OK)]
    idle = groups[2][0].start - (groups[1][-1].start + 11 * BIT)
    assert idle >= SYN_BITS * BIT


@model_only("the peer-rate sweep; the RTL runs the nominal rate")
@pytest.mark.parametrize("rate", [0.997, 1.003, 0.98, 1.02])
def test_profibus_slave_with_a_master_off_rate(backend, rate):
    """The model master's bit is 0.3 % short or long (the bit-rate
    tolerance the work order quotes; unchecked, see protomodels.profibus),
    and 2 % to show the margin: FDL Status and Data_Exchange are both
    answered."""
    bench, loom, bus, m, t0 = slave_exchange(
        backend, [sd1(SLAVE, TS, FDL_STATUS_REQ), sd2(SLAVE, TS, DX, [7])], 6 + 11,
        rate=rate, spacing=200, inputs=[0x0201], max_bits=600)
    assert m.answer() == sd1(TS, SLAVE, FC_OK) + sd2(TS, SLAVE, FC_DL, [1, 2])


# ------------------------------------------------------ the master program
def master_exchange(backend, slave, words, max_bits=600):
    """The master program sends the request ``words`` (INQ words after TS)
    to the model ``slave`` (None: nobody answers); returns ``(bench, bus,
    out, t0)`` with ``out`` the OUTQ words up to the status."""
    bench, loom, bus = pb_bench(backend, master=True)
    t0 = bench.cycle
    if slave is not None:
        bus.attach(slave)
    loom.push(0, list(words))
    out = drain(bench, loom, 0, has_status, int(max_bits * BIT), chunk=int(5 * BIT))
    return bench, bus, out, t0


def request_on_line(bus, t0, want):
    """The chip's request: the first telegram on the line after ``t0``,
    checked by :func:`chip_telegram`, its values ``want``, DE covering it
    and the line idle at least TSYN (33 bit times) before it."""
    first = telegrams(decode(bus.edges, BIT, t0), BIT)[0]
    req = chip_telegram(bus, first[0].start, first[-1].start + int(11 * BIT))
    assert [c.value for c in req] == want
    de_covers(bus.de_edges[0], req[0].start, req[-1].start)
    before = [c for c, v in bus.edges if c < req[0].start]
    idle_from = max(before + [t0 - 200])
    assert req[0].start - idle_from >= SYN_BITS * BIT
    return req


@model_only("the RTL set is kept to three scenarios; the together scenario sends FDL Status from the master program on the RTL")
def test_profibus_master_fdl_status(backend):
    """FDL Status to 5: the chip sends 10 05 02 49 50 16 after the sync
    time, every parity bit even and every edge within 2 clocks of its
    grid, back to back, DE around it; the model slave's SD1 answer comes
    back with status good, n = 6."""
    slave = ProfibusSlave(SLAVE, bit=BIT)
    bench, bus, out, t0 = master_exchange(backend, slave, [FDL_STATUS_REQ << 8 | SLAVE, 0])
    assert out == sd1(TS, SLAVE, FC_OK) + [status(OK, 6)], [hex(w) for w in out]
    request_on_line(bus, t0, sd1(SLAVE, TS, FDL_STATUS_REQ))
    assert slave.requests == [(FDL_STATUS_REQ, [])]


@model_only("the together scenario runs a Data_Exchange from the master program on the RTL")
def test_profibus_master_data_exchange_sd2_both_ways(backend):
    """Data_Exchange (FC 0x5D) with two output bytes: the chip sends
    SD2 68 05 05 68 05 02 5D 11 22 97 16; the model slave's SD2 answer with
    inputs AA BB reaches OUTQ (11 bytes) with status good."""
    slave = ProfibusSlave(SLAVE, bit=BIT, inputs=[0xAA, 0xBB])
    bench, bus, out, t0 = master_exchange(backend, slave,
                                          [DX << 8 | SLAVE, 2, 0x11, 0x22])
    assert out == sd2(TS, SLAVE, FC_DL, [0xAA, 0xBB]) + [status(OK, 11)]
    request_on_line(bus, t0, sd2(SLAVE, TS, DX, [0x11, 0x22]))
    assert slave.requests == [(DX, [0x11, 0x22])]


@model_only("SC path; the RTL runs the SD1 and SD2 answers")
def test_profibus_master_reads_sc(backend):
    """A slave with no inputs answers SC: one byte, status good."""
    slave = ProfibusSlave(SLAVE, bit=BIT, inputs=None)
    bench, bus, out, t0 = master_exchange(backend, slave, [DX << 8 | SLAVE, 1, 0x42])
    assert out == [SC, status(OK, 1)]


def test_profibus_master_times_out(backend):
    """Nobody answers: after the slot time, TMO x UNIT quarter bits = 200
    bit times after the end of the request's last stop bit, the status is
    no answer, n = 0; it comes no sooner, and the host has read it within
    20 bits after (the drain's 5-bit step and the SPI read of OUTQ)."""
    bench, bus, out, t0 = master_exchange(backend, None, [FDL_STATUS_REQ << 8 | SLAVE, 0],
                                          max_bits=500)
    assert out == [status(NOREP)]
    req = request_on_line(bus, t0, sd1(SLAVE, TS, FDL_STATUS_REQ))
    end = req[-1].start + 11 * BIT
    tsl = SLOT_QUARTER_BITS * BIT / 4
    assert tsl == pytest.approx(200 * BIT)
    assert end + tsl <= bench.cycle <= end + tsl + 20 * BIT, (bench.cycle - end) / BIT


@model_only("error paths; the time-out runs on the RTL")
@pytest.mark.parametrize("fault,code,want", [
    ("parity", CHAR, [0x10, TS]), ("corrupt", FCSE, None), ("source", ADDR, None),
    ("late", NOREP, []), ("long", LONG, [0x68, 11])])
def test_profibus_master_reports_a_bad_answer(backend, fault, code, want):
    """An FDL Status answer whose third character has a flipped parity bit
    (2 bytes kept, the rest let pass), one with a wrong FCS, one from
    address 6, one that starts after the slot time (250 bit times), and a
    Data_Exchange answer with 8 input bytes (more than MAXB - 9 = 7: the
    master keeps SD2 and LE and lets the rest pass): each reported with
    the status that names the fault."""
    kw = {"parity": {"flip": [2]}, "corrupt": {"corrupt": True}, "source": {"source": 6},
          "late": {"delay": 250}, "long": {"inputs": list(range(8))}}[fault]
    slave = ProfibusSlave(SLAVE, bit=BIT, **kw)
    fc = DX if fault == "long" else FDL_STATUS_REQ
    bench, bus, out, t0 = master_exchange(backend, slave, [fc << 8 | SLAVE, 0])
    if want is None:
        want = sd1(TS, slave.source, FC_OK)
        if fault == "corrupt":
            want[4] = (want[4] + 1) & 0xFF
    assert out == want + [status(code, len(want))], [hex(w) for w in out]


@model_only("a sync-time path; the RTL runs requests from an idle line")
def test_profibus_master_honours_the_sync_time(backend):
    """Another station's token frames (SD4) keep the line busy, 20 idle
    bits apart, until 150 bits after the host's request word: the chip's
    request starts no sooner than TSYN, 33 bit times, after the last of
    them ends (the program waits 34 and sends one bit after DE)."""
    bench, loom, bus = pb_bench(backend, master=True)
    t0 = bench.cycle
    other = ProfibusMaster(bit=BIT)
    bus.attach(other)
    for k in range(5):
        other.queue(sd4(9, 7), at=t0 + int(k * 53 * BIT))
    loom.push(0, [FDL_STATUS_REQ << 8 | SLAVE, 0])
    out = drain(bench, loom, 0, has_status, int(700 * BIT), chunk=int(5 * BIT))
    assert out == [status(NOREP)]
    groups = telegrams(decode(bus.edges, BIT, t0), BIT)
    assert [[c.value for c in g] for g in groups] == [sd4(9, 7)] * 5 + [
        sd1(SLAVE, TS, FDL_STATUS_REQ)]
    idle = groups[5][0].start - (groups[4][-1].start + 11 * BIT)
    assert idle >= SYN_BITS * BIT, idle / BIT
    assert bus.collisions == []


@model_only("the peer-rate sweep; the RTL runs the nominal rate")
@pytest.mark.parametrize("rate", [0.997, 1.003, 0.98, 1.02])
def test_profibus_master_with_a_slave_off_rate(backend, rate):
    """The model slave's bit is 0.3 % (and 2 %) short or long: the master
    resyncs on every start edge and reads its SD2 answer."""
    slave = ProfibusSlave(SLAVE, bit=BIT * rate, inputs=[0x81, 0x7E])
    bench, bus, out, t0 = master_exchange(backend, slave, [DX << 8 | SLAVE, 1, 0x33])
    assert out == sd2(TS, SLAVE, FC_DL, [0x81, 0x7E]) + [status(OK, 11)]


# ---------------------------------------------------------- both programs
def test_profibus_master_and_slave_together(backend):
    """The master program (thread 0, TS 2) and the slave program (thread
    2, address 5) on one bus: FDL Status, then Data_Exchange with outputs
    11 22 and the slave host's inputs 0xBBAA. The master's OUTQ gets the
    status answer and the SD2 answer with status good; the slave's OUTQ
    the outputs and its status. Every telegram on the line decodes with
    good parity and edges on its grid, back to back; each answer starts
    at least min TSDR after its request; the second request waits TSYN
    after the first answer; no two drivers are ever on at once."""
    bench, loom, bus = pb_bench(backend, master=True, slave=True)
    t0 = bench.cycle
    loom.push(0, [FDL_STATUS_REQ << 8 | SLAVE, 0])
    out = drain(bench, loom, 0, has_status, int(400 * BIT), chunk=int(5 * BIT))
    assert out == sd1(TS, SLAVE, FC_OK) + [status(OK, 6)], [hex(w) for w in out]
    loom.push(2, [0xBBAA])
    loom.push(0, [DX << 8 | SLAVE, 2, 0x11, 0x22])
    out = drain(bench, loom, 0, has_status, int(400 * BIT), chunk=int(5 * BIT))
    assert out == sd2(TS, SLAVE, FC_DL, [0xAA, 0xBB]) + [status(OK, 11)]
    assert loom.pop_available(2) == [0x2211, 0x8000 | 0x100 | 2]
    groups = telegrams(decode(bus.edges, BIT, t0), BIT)
    want = [sd1(SLAVE, TS, FDL_STATUS_REQ), sd1(TS, SLAVE, FC_OK),
            sd2(SLAVE, TS, DX, [0x11, 0x22]), sd2(TS, SLAVE, FC_DL, [0xAA, 0xBB])]
    assert [[c.value for c in g] for g in groups] == want
    for g in groups:
        chip_telegram(bus, g[0].start, g[-1].start + int(11 * BIT))
    for req, ans in ((groups[0], groups[1]), (groups[2], groups[3])):
        delay = ans[0].start - (req[-1].start + 11 * BIT)
        assert MIN_TSDR_BITS * BIT <= delay <= (ANSWER_BITS + 1) * BIT, delay / BIT
    assert groups[2][0].start - (groups[1][-1].start + 11 * BIT) >= SYN_BITS * BIT
    de_covers(bus.de_edges[0], groups[2][0].start, groups[2][-1].start)
    de_covers(bus.de_edges[1], groups[3][0].start, groups[3][-1].start)
    assert bus.collisions == []
