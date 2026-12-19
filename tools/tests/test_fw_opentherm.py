"""L3-OPENTHERM on the model and the RTL: firmware/opentherm_master.loom and opentherm_slave.loom.

The master (thread 0, TX = OUT0, RX = IN0) sends the host's request and
reads the slave's answer; the slave (thread 0 alone, or thread 2 beside the
master on OUT1 and IN1) hands each request to the host and sends the host's
answer. ``tools.protomodels.opentherm.OtLink`` is the point-to-point link:
one wire each way, driven by a chip pin or a model node and decoded.

Expected values come from the OpenTherm Protocol Specification v2.2 and
the ihormelnyk library through the reference model (frame coding, parity,
message types, timing windows, with the sources and the UNCHECKED figures
it names) and from the program headers (host word formats), never from
what the model or the RTL did. Pin timing is measured on the wires: every
bit of every frame the chip sends against the v2.2 bit and half-bit
windows (``check_tx``) and the library receiver's 750 us rule
(``check_library_rx``), every answer against the slave's 20 to 800 ms
window and every request against the master's 100 ms gap.

Clocks and rates: the programs count ticks of 62.5 us (eight a half-bit).
At the signed-off 45.45 MHz that is TICK_INT 2840, TICK_FRAC 160 (2840.625
clocks, exact; ``STD``), and a 34 ms frame is about 1.5 million clocks, so
the standard rate runs on the model only (one master scenario). The other
bodies run the whole link at a scaled bit time, TICK 24 (``FAST``, a
half-bit of 192 clocks, 0.384 clocks to the microsecond), with every time
in the model nodes scaled with it (``scale_for``); the clock frequency does
not enter, only clocks are counted. The 800 ms time-out at the scaled rate
is still 307,200 clocks, so it runs on the model only.

Every body takes a ``backend`` (``tools/tests/fw_backend.py``): pytest runs
them on the golden model, ``test/test_fw.py`` on the RTL.
"""

import pytest

from tools.loomasm import assemble_file, assemble_text
from tools.loomisa import REPO, load
from tools.protomodels import opentherm as O
from tools.tests.fw_backend import model_only

ISA = load()
MASTER = REPO / "firmware" / "opentherm_master.loom"
SLAVE = REPO / "firmware" / "opentherm_slave.loom"
IMEM = 512

# a sixteenth of a bit a tick (program headers): 45.45 MHz and the test rate
STD = (2840, 160)
FAST = (24, 0)

# status bits (program headers)
PARITY, MANCH, TIMEOUT, MISSED = 1, 2, 4, 8

# READ-DATA of data id 0 with the master's status (CH and DHW enabled)
STATUS_REQ = O.make_frame(O.READ_DATA, O.STATUS, 0x0300)


def tick(rate):
    ti, tf = rate
    return ti + tf / 256


def us_of(rate):
    """Clocks per microsecond with the link scaled to ``rate``."""
    return O.scale_for(8 * tick(rate))


def ot_bench(backend):
    """FIFOs, the bit engine with slice A's encoders and the 512-word
    memory on the model; the RTL has all of them and takes no keyword."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "BE", "BEENC"), imem_words=IMEM)
    return backend.bench()


def start(backend, bench, image, rate, threads=(0,)):
    loom = backend.loom(bench, isa=ISA)
    loom.load(image)
    for t in threads:
        loom.write_csr(t, "TICK_INT", rate[0])
        loom.write_csr(t, "TICK_FRAC", rate[1])
    loom.run(list(threads))
    return loom


def polls(rate, ms):
    """Host polls (about 40 clocks each) for ``ms`` milliseconds of link."""
    return int(ms * 1000 * us_of(rate)) // 40 + 2000


def host_words(frame):
    """A frame as the host gives it: the high word with the parity bit
    cleared (the firmware computes it), then the low word."""
    return [(frame >> 16) & 0x7FFF, frame & 0xFFFF]


def split(frame):
    return (frame >> 16) & 0xFFFF, frame & 0xFFFF


def assert_sent_well(frames, us):
    """Every bit of every frame inside the v2.2 windows and the library
    receiver's rule."""
    for f in frames:
        assert f.valid, f
        assert O.check_tx(f, us) == [], (hex(f.value), O.check_tx(f, us))
        assert O.check_library_rx(f, us) == [], hex(f.value)


# ------------------------------------------------------------------ master
def master_setup(backend, rate, **slave_kw):
    """The chip master at ``rate`` with a model slave; returns ``(bench,
    loom, link, slave)``."""
    us = us_of(rate)
    bench = ot_bench(backend)
    slave = O.OtSlaveNode(us, **slave_kw)
    link = bench.add(O.OtLink(us, ("OUT0", "IN0"), slave))
    loom = start(backend, bench, assemble_file(MASTER, isa=ISA, strict=True).words, rate)
    return bench, loom, link, slave


def request(loom, rate, frame, ms=200):
    """One request through the chip master: ``(status, high, low, delay)``."""
    loom.push(0, host_words(frame))
    return tuple(loom.pop(0, 4, max_polls=polls(rate, ms)))


def assert_exchange(bench, link, rate, delay, answer_us):
    """The request and the answer on the wires (once the answer's frame has
    closed): the request sent well, the answer where the model slave put
    it, and the reported delay within two ticks of what the wires show."""
    us = us_of(rate)
    bench.step(int(2000 * us))
    req, ans = link.down.frames[-1], link.up.frames[-1]
    assert_sent_well([req], us)
    gap = O.gap_us(req, ans, us)
    assert abs(gap - answer_us) <= 2 * tick(rate) / us
    assert abs(delay * tick(rate) / us - gap) <= 2 * tick(rate) / us, (delay, gap)


def test_master_reads_the_status_answer(backend):
    """At the test rate: READ-DATA of data id 0 to a model slave that
    answers 25 ms later. The request on the wire is the host's frame with
    even parity added, every bit inside the windows; the result is the
    slave's READ-ACK, status 0, with the delay the wires show."""
    bench, loom, link, slave = master_setup(backend, FAST, answer_us=25_000.0)
    status, hi, lo, delay = request(loom, FAST, STATUS_REQ)
    want = slave.state.answer(STATUS_REQ)
    assert O.msg_type(want) == O.READ_ACK and want & 0xFF00 == 0x0300
    assert status == 0, hex(status)
    assert (hi, lo) == split(want)
    assert [f.value for f in link.down.frames] == [STATUS_REQ]
    assert_exchange(bench, link, FAST, delay, 25_000.0)
    assert link.up.frames[-1].value == want
    assert loom.badop() == 0


@model_only("1000 bit/s at 45.45 MHz: about 4.3 million clocks")
def test_master_at_the_standard_rate(backend):
    """At 1000 bit/s on the signed-off 45.45 MHz clock (TICK 2840 +
    160/256): the same exchange, every half-bit of the request within 0.2
    us of 500 us, every bit inside the windows."""
    us = us_of(STD)
    assert abs(us - 45.45) < 1e-9
    bench, loom, link, slave = master_setup(backend, STD, answer_us=25_000.0)
    status, hi, lo, delay = request(loom, STD, STATUS_REQ)
    assert (status, hi, lo) == (0,) + split(slave.state.answer(STATUS_REQ))
    req = link.down.frames[0]
    for d, n in req.intervals:
        assert abs(d / us - n * O.HALF_US) < 0.2, d
    assert_exchange(bench, link, STD, delay, 25_000.0)


@model_only("the flag path; the decoder is the one the RTL runs in the exchange")
def test_master_flags_a_parity_error(backend):
    """The slave's answer has its parity bit inverted: PARITY, with the
    frame as received."""
    bench, loom, link, slave = master_setup(backend, FAST, flip_parity=True)
    status, hi, lo, _ = request(loom, FAST, STATUS_REQ)
    bad = slave.state.answer(STATUS_REQ) ^ (1 << 31)
    assert status == PARITY and (hi, lo) == split(bad)


@model_only("the flag path; the decoder is the one the RTL runs in the exchange")
@pytest.mark.parametrize("bad_half", [(20, 1500.0), (66, 1300.0)])
def test_master_flags_a_manchester_error(backend, bad_half):
    """A half-bit of 1.5 ms inside the answer, or the stop bit's active
    first half held 1.3 ms: either is a coding violation, so MANCH, and the
    frame words are 0."""
    bench, loom, link, slave = master_setup(backend, FAST, bad_half=bad_half)
    assert request(loom, FAST, STATUS_REQ)[:3] == (MANCH, 0, 0)


@model_only("800 ms at the scaled rate is 307,200 clocks a time-out")
def test_master_flags_a_time_out_and_keeps_the_gap(backend):
    """A silent slave: TIMEOUT after the 800 ms window. The next request
    starts no sooner than 800 + 100 ms after the first one's end; the
    slave, speaking again, answers it, and a third request waits 100 ms
    after that answer."""
    us = us_of(FAST)
    bench, loom, link, slave = master_setup(backend, FAST, silent=True)
    assert request(loom, FAST, STATUS_REQ, ms=1000) == (TIMEOUT, 0, 0, 0)
    slave.silent = False
    second = O.make_frame(O.READ_DATA, 25, 0)
    assert request(loom, FAST, second)[0] == 0
    assert request(loom, FAST, STATUS_REQ)[0] == 0
    d, u = link.down.frames, link.up.frames
    assert [f.value for f in d] == [STATUS_REQ, second, STATUS_REQ]
    window = (d[1].start - d[0].end) / us
    assert O.SLAVE_ANSWER[1] + O.MASTER_GAP <= window <= O.SLAVE_ANSWER[1] + O.MASTER_GAP + 1000
    assert O.MASTER_GAP <= O.gap_us(u[0], d[2], us) <= O.MASTER_GAP + 1000
    assert_sent_well(d, us)


# ------------------------------------------------------------------- slave
def slave_setup(backend, rate, half_us=O.HALF_US):
    """The chip slave (thread 0) with a model master; returns ``(bench,
    loom, link, master)``."""
    us = us_of(rate)
    bench = ot_bench(backend)
    master = O.OtMasterNode(us, half_us=half_us)
    link = bench.add(O.OtLink(us, master, ("OUT0", "IN0")))
    loom = start(backend, bench, assemble_file(SLAVE, isa=ISA, strict=True).words, rate)
    bench.step(int(3000 * us))                  # past its 2 ms of quiet
    return bench, loom, link, master


def after_gap(link, master):
    """A cycle 100 ms after the last frame on either wire (the master's
    gap), or now."""
    frames = link.down.frames + link.up.frames
    at = master.cycle + 2
    if frames:
        at = max(at, max(f.end for f in frames) + int(O.MASTER_GAP * master.us))
    return at


def report(loom, rate, ms=60):
    return tuple(loom.pop(0, 3, max_polls=polls(rate, ms)))


def assert_answered(bench, link, answer, rate):
    """Runs until the answer is over; it is ``answer``, sent well, 20 to 800
    ms after the request."""
    us = us_of(rate)
    bench.step(int(60_000 * us))
    req, ans = link.down.frames[-1], link.up.frames[-1]
    assert ans.value == answer, (hex(ans.value), hex(answer))
    assert_sent_well([ans], us)
    assert O.SLAVE_ANSWER[0] <= O.gap_us(req, ans, us) <= O.SLAVE_ANSWER[1]


def test_slave_answers_and_rejects_a_parity_error(backend):
    """At the test rate: READ-DATA of data id 0 from a model master is
    reported to the host, which answers with the model boiler's READ-ACK
    (parity bit left clear: the firmware sets it); the answer is sent well,
    20 ms or more after the request. A request with odd parity 100 ms
    later is reported as PARITY and not answered."""
    us = us_of(FAST)
    bench, loom, link, master = slave_setup(backend, FAST)
    master.send(STATUS_REQ, at=after_gap(link, master))
    assert report(loom, FAST) == (0,) + split(STATUS_REQ)
    answer = O.BoilerState().answer(STATUS_REQ)
    loom.push(0, host_words(answer))
    assert_answered(bench, link, answer, FAST)
    bad = O.make_frame(O.READ_DATA, 25, 0) ^ (1 << 31)
    master.send(bad, at=after_gap(link, master))
    assert report(loom, FAST, ms=160) == (PARITY,) + split(bad)
    bench.step(int(40_000 * us))
    assert len(link.up.frames) == 1
    assert loom.badop() == 0


@model_only("the error path; the decoder is the one the RTL runs")
@pytest.mark.parametrize("bad_half", [(9, 1500.0), (30, 250.0)])
def test_slave_rejects_a_manchester_error(backend, bad_half):
    """A half-bit of 1.5 ms or of 250 us in the request: MANCH, not
    answered; the next request, 100 ms later, is answered as usual."""
    bench, loom, link, master = slave_setup(backend, FAST)
    master.send(STATUS_REQ, at=after_gap(link, master), bad_half=bad_half)
    assert report(loom, FAST) == (MANCH, 0, 0)
    bench.step(int(40_000 * us_of(FAST)))
    assert link.up.frames == []
    master.send(STATUS_REQ, at=after_gap(link, master))
    assert report(loom, FAST, ms=160) == (0,) + split(STATUS_REQ)
    answer = O.BoilerState().answer(STATUS_REQ)
    loom.push(0, host_words(answer))
    assert_answered(bench, link, answer, FAST)


@model_only("750 ms at the scaled rate is 288,000 clocks")
def test_slave_reports_a_missed_answer_and_drops_it(backend):
    """The host does not answer within 750 ms: a MISSED record and no answer
    on the wire. Its answer, given late, is dropped when the next request
    arrives, and that request gets its own answer."""
    us = us_of(FAST)
    bench, loom, link, master = slave_setup(backend, FAST)
    master.send(STATUS_REQ, at=after_gap(link, master))
    assert report(loom, FAST) == (0,) + split(STATUS_REQ)
    assert report(loom, FAST, ms=800) == (MISSED, 0, 0)
    loom.push(0, host_words(O.BoilerState().answer(STATUS_REQ)))     # too late
    bench.step(int(100_000 * us))
    assert link.up.frames == []
    req = O.make_frame(O.READ_DATA, 25, 0)
    master.send(req, at=after_gap(link, master))
    assert report(loom, FAST) == (0,) + split(req)
    answer = O.BoilerState().answer(req)
    loom.push(0, host_words(answer))
    assert_answered(bench, link, answer, FAST)


# ---------------------------------------------------------------- together
def together_image():
    """The master on thread 0 (OUT0, IN0) and the slave on thread 2 (OUT1,
    IN1): the slave's file with only its ``.thread`` and ``.pins`` lines
    changed, both assembled for the 512-word memory, as one image. Each
    spills into the next quarter (program headers), so threads 1 and 3
    stay stopped."""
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


def test_master_and_slave_together(backend):
    """The master on thread 0 and the slave on thread 2, each with its own
    TX and RX pins, the bench wiring master TX to slave RX and slave TX to
    master RX. Two exchanges, READ-DATA of data id 0 and of data id 25,
    the slave's host answering from the model boiler: both programs report
    what the model says, and on the wires every bit is inside the windows,
    every answer 20 to 800 ms after its request and the second request
    100 ms or more after the first answer."""
    us = us_of(FAST)
    bench = ot_bench(backend)
    link = bench.add(O.OtLink(us, ("OUT0", "IN0"), ("OUT1", "IN1")))
    loom = start(backend, bench, together_image(), FAST, threads=(0, 2))
    boiler = O.BoilerState()
    reqs = [STATUS_REQ, O.make_frame(O.READ_DATA, 25, 0)]
    answers = []
    for req in reqs:
        loom.push(0, host_words(req))
        assert tuple(loom.pop(2, 3, max_polls=polls(FAST, 200))) == (0,) + split(req)
        answers.append(boiler.answer(req))
        loom.push(2, host_words(answers[-1]))
        status, hi, lo, delay = loom.pop(0, 4, max_polls=polls(FAST, 100))
        assert (status, hi, lo) == (0,) + split(answers[-1])
        assert O.SLAVE_ANSWER[0] <= delay * 62.5 <= O.SLAVE_ANSWER[1]
    d, u = link.down.frames, link.up.frames
    assert [f.value for f in d] == reqs
    assert [f.value for f in u] == answers
    assert_sent_well(d + u, us)
    for req, ans in zip(d, u):
        assert O.SLAVE_ANSWER[0] <= O.gap_us(req, ans, us) <= O.SLAVE_ANSWER[1]
    assert O.gap_us(u[0], d[1], us) >= O.MASTER_GAP
    assert loom.badop() == 0
