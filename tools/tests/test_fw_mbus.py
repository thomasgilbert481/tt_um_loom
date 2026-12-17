"""L3-MBUS on the model and the RTL: firmware/mbus_master.loom and
firmware/mbus_meter.loom, the M-Bus meter bus link layer (D-035).

The master program (thread 0, TX = OUT0, RX = IN0) runs against
``tools.protomodels.mbus.MbusMeter``; the meter program (thread 2, TX =
OUT1, RX = IN1) answers ``MbusMaster``; together, the bench wires OUT0 to
IN1 and OUT1 to IN0 (``MbusLink``), the two lines of the logic side.

What is expected comes from the sources ``protomodels.mbus`` cites (8E1
characters, the frame formats, the check sum, the C fields, the answer
window of 11 bit times to 330 bit times + 50 ms, the master's time-out of
330 bit times + 50 ms, silence on a fault) and from the program headers
(host words, status codes), never from what the model or the RTL did.
Every character the chip sends is decoded from its line, its parity bit
checked, and each of its edges held to the nominal grid of its start edge.

Clock and time scale. Every scenario counts clocks of the signed-off
clock, 45.45 MHz (22 ns), where a 2400-baud bit is 18 937.5 clocks: the
programs' half bit, 9468 + 192/256, is exactly half of it. Two builds,
made by changing the programs' rate lines (``.equ HBI``, ``HBF`` and the
master's ``UNIT``; the deadline checker proves both):

* ``real``: 2400 baud; the master's time-out is 4 x 225 half bits = 450
  bit times = 330 bit times + 50 ms;
* ``rtl``: a 300-clock bit (151.5 kbaud at 45.45 MHz, 1/63 of a real
  bit) and a time-out unit of 45 half bits, so the time-out is 90 bit
  times: shorter than the real 450, stated here plainly. Every other
  time in the programs is in bits and the same in both builds.

On the RTL every scenario runs the ``rtl`` build; on the model the
timing scenarios run ``real`` and the others ``rtl``. The RTL set is three
scenarios (the meter's SND_NKE, the master's time-out, both programs
together); the other shared scenarios passed on the RTL in the first full
run and are marked model_only to keep the set small.

The RTL harness drives a 20 ns clock; every scenario counts clocks, and
the programs' rates are right at 45.45 MHz (22 ns), so the RTL's times in
ns are 20/22 of the real ones while every check in clocks is the same.

Every scenario's name starts with ``test_mbus_``: test/test_fw.py loads
every module together and refuses a duplicate name.
"""

import functools

import pytest

from tools.loomasm import assemble_text
from tools.loomisa import REPO, load
from tools.protomodels.mbus import (ACK, CI_VARIABLE, MAX_DELAY_BITS, MIN_DELAY_BITS,
                                    REQ_UD2, RSP_UD, SND_NKE, TEST_ADDRESS, FCB,
                                    MbusLink, MbusMaster, MbusMeter, decode,
                                    long_frame, record, short_frame, timeout_clocks,
                                    worst_edge)
from tools.tests.fw_backend import model_only

ISA = load()
MASTERP = REPO / "firmware" / "mbus_master.loom"
METERP = REPO / "firmware" / "mbus_meter.loom"
BUILDS = {"real": (9468, 192, 225), "rtl": (150, 0, 45)}
LINES = (".equ    HBI = 9468 ", ".equ    HBF = 192 ", ".equ    UNIT = 225 ")
CLOCK = 45_450_000
MS = CLOCK / 1000
# mbus_master.loom's header: the status codes.
OK, NOREP, CHAR, FRAME, CKSUM, CUT, LONG, ADDR = range(8)
TMO_HALF_BITS = 4                # TMO; times UNIT
EDGE_CLOCKS = 10                 # two slots of the 4-clock grid, + 2: the divider's
                                 # fractional step and a half-clock bit (18 937.5)
METER = 5                        # the meter's primary address in the tests
REC = record()                   # 18 bytes: L = 21, a 27-byte RSP_UD


@functools.lru_cache(maxsize=None)
def program(path, build="real"):
    """The program assembled with ``--strict`` for one of :data:`BUILDS`
    (the meter has no UNIT line)."""
    text = path.read_text(encoding="utf-8")
    for line, value in zip(LINES, BUILDS[build]):
        if line in text:
            assert text.count(line) == 1, line
            text = text.replace(line, line.split("=")[0] + "= %d " % value)
    return assemble_text(text, path.name, isa=ISA, strict=True)


def bit_of(build):
    hbi, hbf, _ = BUILDS[build]
    return 2 * (hbi + hbf / 256)


def master_timeout(build):
    """The master program's time-out in clocks: TMO x UNIT half bits."""
    hbi, hbf, unit = BUILDS[build]
    return TMO_HALF_BITS * unit * (hbi + hbf / 256)


def status(code, n=0):
    return 0x8000 | code << 12 | n


def mbus_bench(backend, *, master=False, meter=False, build="rtl",
               address=METER, data=REC):
    """The chip with the chosen programs on ``MbusLink``; returns
    ``(bench, loom, link)``. The meter program gets ``address`` and
    ``data``."""
    link = MbusLink(master_pins=("OUT0", "IN0") if master else None,
                    meter_pins=("OUT1", "IN1") if meter else None)
    if backend.name == "model":
        bench = backend.bench(features=("FIFO", "DMEM"), imem_words=512)
    else:
        bench = backend.bench()
    bench.add(link)
    loom = backend.loom(bench, isa=ISA)
    words = {}
    for on, path in ((master, MASTERP), (meter, METERP)):
        if on:
            words.update(program(path, build).words)
    loom.load(words, verify=backend.name == "model")
    loom.run(([0] if master else []) + ([2] if meter else []))
    if meter:
        loom.push(2, [address, len(data)] + list(data))
    bench.step(200)
    return bench, loom, link


def drain(bench, loom, thread, done, max_clocks, chunk=2000):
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


def chip_chars(edges, bit, since=0, until=None):
    """The characters on a line the chip drives: each with a good parity
    and stop bit, each edge on the grid, back to back."""
    out = decode(edges, bit, since, until)
    for c in out:
        assert c.ok, c
        assert worst_edge(c) * bit <= EDGE_CLOCKS + 1e-6, (c, worst_edge(c) * bit)
    for a, b in zip(out, out[1:]):
        assert 11 * bit <= b.start - a.start <= 11 * bit + 0.25 * bit, (a, b)
    return out


# ------------------------------------------------------------- the programs
@pytest.mark.parametrize("path,thread,lo,hi", [(MASTERP, 0, 0x000, 0x0DF),
                                               (METERP, 2, 0x100, 0x1E7)])
def test_mbus_programs_assemble_strict_with_no_diagnostic(path, thread, lo, hi):
    """L2-DEADLINE: every pair proved at the 100-clock tick in both builds;
    nothing unbounded. Each program spills into the next thread's quarter
    (threads 1 and 3 stay stopped) and keeps its buffer at the top of that
    quarter, so the two load together."""
    for build in BUILDS:
        prog = program(path, build)
        assert prog.diagnostics == []
        assert list(prog.threads) == [thread]
        report = prog.deadlines[thread]
        assert report.period == 100
        assert report.pairs and not report.infeasible and not report.unbounded
        assert report.worst_slack >= 0
        assert lo <= min(prog.words) and max(prog.words) < hi


# ------------------------------------------------------- the meter program
def meter_exchange(backend, build, frames, n_answer, *, rate=1.0, spacing=None,
                   flip=(), max_bits=900):
    """A model master sends ``frames`` (back to back, or each ``spacing``
    bits after the last one's start) to the meter program, ``flip``
    flipping the parity of those characters (indices into all of them);
    steps until ``n_answer`` characters came back, then 40 bits more.
    Returns ``(bench, loom, link, master, t0)``, ``t0`` the cycle after
    set-up."""
    bit = bit_of(build)
    bench, loom, link = mbus_bench(backend, meter=True, build=build)
    t0 = bench.cycle
    m = MbusMaster(bit=bit * rate, ms=MS)
    link.attach(master=m)
    if spacing is None:
        m.send([b for f in frames for b in f], at=t0 + int(bit), flip=flip)
    else:
        k = 0
        for i, f in enumerate(frames):
            m.queue(f, at=t0 + int(bit + i * spacing * bit * rate),
                    flip=[j - k for j in flip if k <= j < k + len(f)])
            k += len(f)
    spent = 0
    while len(m.answer()) < n_answer:
        assert spent < max_bits * bit, m.answer()
        bench.step(int(10 * bit))
        spent += int(10 * bit)
    bench.step(int(40 * bit))
    return bench, loom, link, m, t0


def answer_delay(link, bit, t0):
    """Clocks from the end of the request's last stop bit to the answer's
    start edge."""
    req = decode(link.down_edges, bit, t0)
    ans = decode(link.up_edges, bit, t0)
    return ans[0].start - (req[-1].start + 11 * bit)


def test_mbus_meter_acks_snd_nke(backend):
    """The PHY-GL-SDF candidate. SND_NKE to address 5 (10 40 05 45 16) is
    answered with the single character 0xE5. On the model at 2400 baud
    (the rtl build on the RTL): its parity bit is even, every edge lies
    within 10 clocks (two slots, the divider's fractional step and the
    half-clock bit) of its nominal grid (18 937.5 clocks a bit at 45.45
    MHz), and its start edge comes inside the answer window, at least 11
    bit times and at most 330 bit times + 50 ms after the request's last
    stop bit [MB 5.4]."""
    build = "real" if backend.name == "model" else "rtl"
    bit = bit_of(build)
    bench, loom, link, m, t0 = meter_exchange(backend, build,
                                              [short_frame(SND_NKE, METER)], 1)
    assert m.answer() == [ACK] and m.answer_ok()
    sent = chip_chars(link.up_edges, bit, t0)
    assert [c.value for c in sent] == [ACK]
    assert sent[0].parity_ok and sent[0].edges
    delay = answer_delay(link, bit, t0)
    hi = timeout_clocks(bit, MS) if build == "real" else MAX_DELAY_BITS * bit
    assert MIN_DELAY_BITS * bit <= delay <= hi, delay / bit


@model_only("the RTL set is kept to three scenarios; this one passed on the RTL in the first full run (2026-12-17); the together scenario reads an RSP_UD from the meter program")
def test_mbus_meter_answers_req_ud2(backend):
    """REQ_UD2 (0x5B) gets the RSP_UD long frame 68 15 15 68 08 05 72,
    the host's 18 bytes, the check sum and 16; every character's parity
    and edges hold, back to back, inside the answer window."""
    meter_req_ud2(backend, REQ_UD2)


@model_only("the same path with the other FCB; the RTL runs 0x5B")
def test_mbus_meter_answers_req_ud2_with_fcb_set(backend):
    """REQ_UD2 with FCB = 1 (0x7B) gets the same RSP_UD: the meter does
    not track the FCB (its header says so)."""
    meter_req_ud2(backend, REQ_UD2 | FCB)


def meter_req_ud2(backend, c):
    bit = bit_of("rtl")
    bench, loom, link, m, t0 = meter_exchange(backend, "rtl", [short_frame(c, METER)], 27)
    assert m.answer() == long_frame(RSP_UD, METER, CI_VARIABLE, REC)
    assert len(chip_chars(link.up_edges, bit, t0)) == 27
    assert MIN_DELAY_BITS * bit <= answer_delay(link, bit, t0) <= MAX_DELAY_BITS * bit


@model_only("one RSP_UD at 2400 baud: 5.6 M clocks; the RTL runs the rtl build")
def test_mbus_meter_answers_req_ud2_at_2400_baud(backend):
    """The same RSP_UD at 2400 baud: every edge on the 18 937.5-clock grid."""
    bit = bit_of("real")
    bench, loom, link, m, t0 = meter_exchange(backend, "real",
                                              [short_frame(REQ_UD2, METER)], 27)
    assert m.answer() == long_frame(RSP_UD, METER, CI_VARIABLE, REC)
    chip_chars(link.up_edges, bit, t0)
    assert MIN_DELAY_BITS * bit <= answer_delay(link, bit, t0) <= timeout_clocks(bit, MS)


@model_only("the RTL set is kept to three scenarios; this one passed on the RTL in the first full run (2026-12-17)")
def test_mbus_meter_ignores_bad_frames_and_other_addresses(backend):
    """A bad check sum, a character with its parity bit flipped, another
    address (6) and broadcast (255), each started 80 bits after the last: no answer to any
    (the link layer's slave stays silent). Then SND_NKE to 5: one 0xE5."""
    bad = short_frame(SND_NKE, METER)
    bad[3] ^= 1
    frames = [bad, short_frame(SND_NKE, METER), short_frame(SND_NKE, 6),
              short_frame(SND_NKE, 255), short_frame(SND_NKE, METER)]
    bench, loom, link, m, t0 = meter_exchange(backend, "rtl", frames, 1,
                                              spacing=80, flip=[7])
    assert m.answer() == [ACK]
    ans = decode(link.up_edges, bit_of("rtl"), t0)
    req = decode(link.down_edges, bit_of("rtl"), t0)
    assert len(ans) == 1 and ans[0].start > req[-1].start


@model_only("a test-address path; the RTL runs SND_NKE at the meter's own address")
def test_mbus_meter_answers_the_test_address_with_its_own(backend):
    """REQ_UD2 to 254 gets the RSP_UD with A = 5, the meter's address."""
    bench, loom, link, m, t0 = meter_exchange(backend, "rtl",
                                              [short_frame(REQ_UD2, TEST_ADDRESS)], 27)
    assert m.answer() == long_frame(RSP_UD, METER, CI_VARIABLE, REC)


@model_only("a long telegram to pass over; the RTL runs the short ignores")
def test_mbus_meter_lets_a_long_frame_pass(backend):
    """A SND_UD long frame to the meter (not served) whose data holds the
    bytes of SND_NKE to 5, then 20 bit times later a real SND_NKE: the
    meter lets the long frame pass while the line is busy, so only the
    real one is answered, once."""
    snd = long_frame(0x53, METER, 0x51, short_frame(SND_NKE, METER))
    bench, loom, link, m, t0 = meter_exchange(backend, "rtl",
                                              [snd, short_frame(SND_NKE, METER)], 1,
                                              spacing=14 * 11 + 20)
    assert m.answer() == [ACK]
    bench.step(int(60 * bit_of("rtl")))
    assert m.answer() == [ACK]


@model_only("the master program's 2 % scenarios cover the same receive routine")
@pytest.mark.parametrize("rate", [0.98, 1.02])
def test_mbus_meter_with_a_master_2_percent_off(backend, rate):
    """The model master's bit is 2 % short or long: SND_NKE and REQ_UD2
    are both answered."""
    bench, loom, link, m, t0 = meter_exchange(
        backend, "rtl", [short_frame(SND_NKE, METER), short_frame(REQ_UD2, METER)],
        28, rate=rate, spacing=100)
    assert m.answer() == [ACK] + long_frame(RSP_UD, METER, CI_VARIABLE, REC)


# ------------------------------------------------------ the master program
def master_exchange(backend, build, meter, cmd, max_bits=700):
    """The master program sends ``cmd`` ({C, A}) to the model ``meter``;
    returns ``(bench, link, words, t0)`` with the words up to the status."""
    bench, loom, link = mbus_bench(backend, master=True, build=build)
    t0 = bench.cycle
    if meter is not None:
        link.attach(meter=meter)
    loom.push(0, [cmd])
    bit = bit_of(build)
    words = drain(bench, loom, 0, has_status, int(max_bits * bit), chunk=int(10 * bit))
    return bench, link, words, t0


@model_only("the RTL set is kept to three scenarios; this one passed on the RTL in the first full run (2026-12-17); the together scenario sends SND_NKE from the master on the RTL")
def test_mbus_master_snd_nke_gets_the_ack(backend):
    """SND_NKE to 5: the chip sends 10 40 05 45 16, every character's
    parity bit even and every edge within 10 clocks of its nominal grid
    (2400 baud on the model, the rtl build on the RTL), back to back; the
    model meter's 0xE5 comes back with status good, n = 1."""
    build = "real" if backend.name == "model" else "rtl"
    bit = bit_of(build)
    meter = MbusMeter(METER, bit=bit, ms=MS)
    bench, link, words, t0 = master_exchange(backend, build, meter, SND_NKE << 8 | METER)
    assert words == [ACK, status(OK, 1)], [hex(w) for w in words]
    sent = chip_chars(link.down_edges, bit, t0)
    assert [c.value for c in sent] == short_frame(SND_NKE, METER)
    assert meter.requests == [(SND_NKE, METER)]


@model_only("a 27-byte answer; the RTL reads it in the together scenario")

def test_mbus_master_req_ud2_reads_rsp_ud(backend):
    """REQ_UD2 (0x7B, FCB set) to 5: the 27 bytes of the RSP_UD reach
    OUTQ, then status good, n = 27."""
    build = "rtl"
    bit = bit_of(build)
    meter = MbusMeter(METER, bit=bit, ms=MS, data=REC)
    bench, link, words, t0 = master_exchange(backend, build, meter,
                                             (REQ_UD2 | FCB) << 8 | METER)
    assert words == long_frame(RSP_UD, METER, CI_VARIABLE, REC) + [status(OK, 27)]


def test_mbus_master_times_out(backend):
    """Nothing answers: after the time-out the status is no answer, n = 0.
    It comes no sooner than the program's time-out after the end of the
    request's last stop bit (rtl build: 90 bit times; the real build's
    330 bit times + 50 ms is checked on the model), and within 10 bits
    after it."""
    for build in (("rtl", "real") if backend.name == "model" else ("rtl",)):
        bit = bit_of(build)
        bench, link, words, t0 = master_exchange(backend, build, None,
                                                 SND_NKE << 8 | METER, max_bits=1000)
        assert words == [status(NOREP)]
        end = chip_chars(link.down_edges, bit, t0)[-1].start + 11 * bit
        tmo = master_timeout(build)
        if build == "real":
            assert tmo == pytest.approx(timeout_clocks(bit, MS))
        assert end + tmo <= bench.cycle <= end + tmo + 10 * bit + 10 * bit


@model_only("error paths; the time-out runs on the RTL")
@pytest.mark.parametrize("fault,code,n", [
    ("parity", CHAR, 2), ("corrupt", CKSUM, 27), ("source", ADDR, 27),
    ("late", NOREP, 0)])
def test_mbus_master_reports_a_bad_answer(backend, fault, code, n):
    """An RSP_UD whose third character has a flipped parity bit (2 bytes
    kept, the rest let pass), one with a wrong check sum, one from
    address 6, and one that starts after the time-out are each reported
    with the status that names the fault."""
    bit = bit_of("rtl")
    kw = {"parity": {"flip": [2]}, "corrupt": {"corrupt": True},
          "source": {"source": 6}, "late": {"delay": 100}}[fault]
    meter = MbusMeter(METER, bit=bit, ms=MS, data=REC, **kw)
    bench, link, words, t0 = master_exchange(backend, "rtl", meter, REQ_UD2 << 8 | METER)
    assert words[-1] == status(code, n), [hex(w) for w in words]
    assert len(words) == n + 1


@model_only("the RTL set is kept to three scenarios; this one passed on the RTL in the first full run (2026-12-17)")
@pytest.mark.parametrize("rate", [0.98, 1.02])
def test_mbus_master_with_a_meter_2_percent_off(backend, rate):
    """The model meter's bit is 2 % short or long: the master resyncs on
    every start edge and reads the ACK (on the model the RSP_UD too)."""
    bit = bit_of("rtl")
    meter = MbusMeter(METER, bit=bit * rate, ms=MS, data=REC)
    bench, link, words, t0 = master_exchange(backend, "rtl", meter, SND_NKE << 8 | METER)
    assert words == [ACK, status(OK, 1)]
    if backend.name == "model":
        meter = MbusMeter(METER, bit=bit * rate, ms=MS, data=REC)
        bench, link, words, t0 = master_exchange(backend, "rtl", meter,
                                                 REQ_UD2 << 8 | METER)
        assert words == long_frame(RSP_UD, METER, CI_VARIABLE, REC) + [status(OK, 27)]


# ---------------------------------------------------------- both programs
def test_mbus_master_and_meter_together(backend):
    """The master program (thread 0) sends SND_NKE then REQ_UD2 to the
    meter program (thread 2, address 5, the 18-byte record): the ACK and
    the RSP_UD come back with status good. Both programs' characters
    decode with good parity, on their grids, and the meter's answers
    start inside the answer window."""
    bit = bit_of("rtl")
    bench, loom, link = mbus_bench(backend, master=True, meter=True)
    t0 = bench.cycle
    loom.push(0, [SND_NKE << 8 | METER])
    words = drain(bench, loom, 0, has_status, int(200 * bit), chunk=int(10 * bit))
    assert words == [ACK, status(OK, 1)]
    loom.push(0, [REQ_UD2 << 8 | METER])
    words = drain(bench, loom, 0, has_status, int(500 * bit), chunk=int(10 * bit))
    assert words == long_frame(RSP_UD, METER, CI_VARIABLE, REC) + [status(OK, 27)]
    up = decode(link.up_edges, bit, t0)
    assert len(up) == 28
    chip_chars(link.up_edges, bit, t0, until=up[1].start)       # the ACK
    chip_chars(link.up_edges, bit, up[1].start)                 # the RSP_UD
    down = (chip_chars(link.down_edges, bit, t0, until=up[0].start)
            + chip_chars(link.down_edges, bit, up[0].start))
    assert [c.value for c in down] == (short_frame(SND_NKE, METER)
                                       + short_frame(REQ_UD2, METER))
    for req_end, ans in ((down[4].start + 11 * bit, up[0]), (down[9].start + 11 * bit, up[1])):
        assert MIN_DELAY_BITS * bit <= ans.start - req_end <= MAX_DELAY_BITS * bit
