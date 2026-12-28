"""L3-DPAUX on the model and the RTL: firmware/dpaux_source.loom and dpaux_sink.loom.

The source (thread 0: TX = OUT0, DE = OUT1, RX = IN0) sends the native AUX
request the host gives it and reports the sink's reply; the sink (thread 2:
TX = OUT2, DE = OUT3, RX = IN1, alone or beside the source) answers from
its DPCD table. ``tools.protomodels.dpaux.AuxLine`` is the AUX line as a
board's differential transceiver gives it: the driving end's level, 0 when
nobody drives.

Expected values come from the VESA DisplayPort Standard 1.1a through the
reference model (the bytes of each transaction, the line code, the
preamble, sync and STOP, the UI limits, the time-outs, the DPCD), and from
the program headers (the host command and report formats), never from what
the model or the RTL did. Timing is measured on the line: every run of
every transaction the chip sends against the UI window of table 3-3, the
sink's reply against its 300 us, the source's give-up against 400 us.

Everything runs at the signed-off clock, 45.45 MHz, and at the real bit
rate: a read of 12 bytes is about 14,000 clocks.

Every body takes a ``backend`` (``tools/tests/fw_backend.py``): pytest runs
them on the golden model, ``test/test_fw.py`` on the RTL.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import dpaux as A
from tools.tests.fw_backend import model_only

ISA = load()
SOURCE = REPO / "firmware" / "dpaux_source.loom"
SINK = REPO / "firmware" / "dpaux_sink.loom"
IMEM = 512
US = 45.45                      # clocks a microsecond at the signed-off clock
TX_UI = 24                      # clocks a UI the programs send (headers)

# the source's report (program header)
TOUT, ERR = 0x0400, 0x0800


def aux_bench(backend):
    """FIFOs, the bit engine with its encoders, data memory, 512 words."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "BE", "BEENC", "DMEM"), imem_words=IMEM)
    return backend.bench()


def start(backend, bench, words, threads=(0,)):
    loom = backend.loom(bench, isa=ISA)
    loom.load(words)
    loom.run(list(threads))
    return loom


def source_setup(backend, **sink_kw):
    """The chip source with a model sink on the line."""
    bench = aux_bench(backend)
    sink = A.AuxSinkNode(US, **sink_kw)
    line = bench.add(A.AuxLine(nodes=[sink]))
    prog = assemble_file(SOURCE, isa=ISA, strict=True)
    loom = start(backend, bench, prog.words)
    return bench, loom, line, sink


def host_words(req):
    """The source's host command for request bytes ``req`` (header)."""
    words = [(req[0] << 8) | req[1], (req[2] << 8) | req[3]]
    return words + list(req[4:])


def ask(loom, req, thread=0):
    """One request through the chip source: ``(status, reply bytes)``."""
    loom.push(thread, host_words(req))
    (status,) = loom.pop(thread, 1, max_polls=40000)
    if status & (TOUT | ERR):
        return status, []
    n = (status & 0x1F) + 1
    words = loom.pop(thread, (n + 1) // 2, max_polls=4000)
    data = []
    for w in words:
        data += [w >> 8, w & 0xFF]
    assert data[0] >> 4 == status >> 12
    return status, data[:n]


def assert_sent_well(tr):
    """A transaction the chip sent: whole, 32 zeros, every run a whole
    number of 24-clock UI exactly (0.528 us, inside table 3-3's 0.4 to 0.6
    us, with no variation against its 0.04 UI)."""
    assert tr.ok, tr
    assert tr.zeros == 32
    assert A.TOTAL_ZEROS[0] <= tr.zeros <= A.TOTAL_ZEROS[1]
    assert all(ui == TX_UI for ui in tr.ui), sorted(set(tr.ui))
    assert A.UI_US[0] <= TX_UI / US <= A.UI_US[2]


def test_dpaux_source_reads_receiver_caps(backend):
    """A native read of the 12 receiver capability bytes at 00000h from a
    model sink: the request on the line is 90 00 00 0B, sent well; the
    report is ACK and the 12 bytes, checked bit for bit."""
    bench, loom, line, sink = source_setup(backend)
    req = A.request(A.NATIVE_READ, 0x00000, 12)
    status, data = ask(loom, req)
    assert status == (A.ACK << 12) | 12, hex(status)
    assert data == A.reply(A.ACK, A.RECEIVER_CAPS)
    req_tr, rep_tr = line.decoder.done[:2]
    assert req_tr.data == [0x90, 0x00, 0x00, 0x0B]
    assert_sent_well(req_tr)
    assert rep_tr.data == data
    assert line.contention == 0
    assert loom.badop() == 0


# a table whose bytes put every pair of neighbouring bits on the line
PATTERN = (0x00, 0xFF, 0x55, 0xAA, 0x0F, 0xF0, 0x33, 0xCC,
           0x01, 0x80, 0x7E, 0x81, 0x96, 0x69, 0xE7, 0x18)


@pytest.mark.parametrize("ui_us", [A.UI_US[0]])
def test_dpaux_source_reads_at_the_ui_limits(backend, ui_us):
    """A sink sending at 0.4 or 0.6 us a UI, the ends of table 3-3: the
    source measures the UI from the preamble and reads 16 bytes of every
    bit pattern back exactly."""
    bench, loom, line, sink = source_setup(backend, dpcd=A.Dpcd(PATTERN), ui_us=ui_us)
    status, data = ask(loom, A.request(A.NATIVE_READ, 0x00000, 16))
    assert status == (A.ACK << 12) | 16, hex(status)
    assert data == A.reply(A.ACK, PATTERN)
    rep = line.decoder.done[1]
    assert abs(rep.u / US - ui_us) < 0.02


@model_only("the slow end of table 3-3; the fast end, where the receive window is tightest, runs on the RTL")
def test_dpaux_source_reads_at_the_slow_ui_limit(backend):
    """As above with a sink at 0.6 us a UI."""
    test_dpaux_source_reads_at_the_ui_limits(backend, A.UI_US[2])


def test_dpaux_source_write_ack_and_nack(backend):
    """A write of two bytes to LINK_BW_SET (00100h) is ACKed and lands in the
    sink; a write to 00000h (read only) is NACKed with M = 0 (2.4.1.2)."""
    bench, loom, line, sink = source_setup(backend)
    status, data = ask(loom, A.request(A.NATIVE_WRITE, 0x00100, data=[0x0A, 0x84]))
    assert (status, data) == ((A.ACK << 12) | 0, [0x00])
    assert sink.dpcd.link[:2] == [0x0A, 0x84]
    status, data = ask(loom, A.request(A.NATIVE_WRITE, 0x00000, data=[0x12, 0x34]))
    assert (status, data) == ((A.NACK << 12) | 1, [0x10, 0x00])
    reqs = [t for t in line.decoder.done if t.data[:1] == [0x80]]
    assert [t.data for t in reqs] == [[0x80, 0x01, 0x00, 0x01, 0x0A, 0x84],
                                      [0x80, 0x00, 0x00, 0x01, 0x12, 0x34]]
    for t in reqs:
        assert_sent_well(t)


def test_dpaux_source_defer(backend):
    """A sink that is not ready answers AUX_DEFER (2.4.4); the source reports
    it, and the retry the host then asks for is ACKed."""
    bench, loom, line, sink = source_setup(backend, defer=1)
    req = A.request(A.NATIVE_READ, 0x00002, 1)
    assert ask(loom, req) == ((A.DEFER << 12) | 0, [0x20])
    assert ask(loom, req) == ((A.ACK << 12) | 1, [0x00, 0x84])


def test_dpaux_source_reply_timeout(backend):
    """No reply: the source gives up and reports TOUT, and its next request
    starts at least 400 us after the end of the STOP before (2.4.2)."""
    bench, loom, line, sink = source_setup(backend, silent=True)
    req = A.request(A.NATIVE_READ, 0x00000, 1)
    loom.push(0, host_words(req))
    assert loom.pop(0, 1, max_polls=40000) == [TOUT]
    sink.silent = False
    assert ask(loom, req) == ((A.ACK << 12) | 1, [0x00, 0x11])
    first, second = line.decoder.done[:2]
    assert first.data == second.data == req
    gap = (second.start - first.stop_end) / US
    assert gap >= A.REPLY_TIMEOUT_US, gap


@model_only("the late answer is read by the receiver the other bodies run on the RTL")
def test_dpaux_source_takes_a_late_reply(backend):
    """A sink answering 290 us after the STOP (inside its 300 us) is read."""
    bench, loom, line, sink = source_setup(backend, delay_us=290.0)
    assert ask(loom, A.request(A.NATIVE_READ, 0x00001, 2)) == \
        ((A.ACK << 12) | 2, [0x00, 0x0A, 0x84])


# -------------------------------------------------------------------- sink
SINK_END = ("OUT2", "OUT3", "IN1")       # the sink's pins (header)
SINK_TABLE = 0x0DD                       # its DPCD table (header)


def sink_setup(backend, ui_us=A.UI_US[1]):
    """The chip sink (thread 2) with a model source on the line."""
    bench = aux_bench(backend)
    src = A.AuxSourceNode(US, ui_us=ui_us)
    line = bench.add(A.AuxLine(ends=[SINK_END], nodes=[src]))
    prog = assemble_file(SINK, isa=ISA, strict=True)
    loom = start(backend, bench, prog.words, threads=(2,))
    return bench, loom, line, src


def transact(bench, line, src, req, max_us=1500):
    """The model source sends ``req``; returns ``(request, reply)`` as seen
    on the line (reply None if none came)."""
    k = len(line.decoder.done)
    src.request(req, bench.cycle + 100)
    bench.run_until(lambda: len(line.decoder.done) >= k + 2, int(max_us * US), every=200)
    done = line.decoder.done[k:]
    return done[0], (done[1] if len(done) > 1 else None)


def assert_answered(rq, rp, data):
    """A reply that is ``data``, sent well, starting inside 300 us of the
    request's STOP and at least 10 ns after it (2.4.2, 3.4.1)."""
    assert rp is not None and rp.data == data, rp
    assert_sent_well(rp)
    gap = (rp.start - rq.stop_end) / US
    assert 0.01 <= gap <= A.REPLY_START_US, gap


def test_dpaux_sink_answers_receiver_caps(backend):
    """A model source reads the 12 receiver capability bytes at 00000h: the
    reply is ACK and table 2-52's bytes, bit for bit."""
    bench, loom, line, src = sink_setup(backend)
    rq, rp = transact(bench, line, src, A.request(A.NATIVE_READ, 0x00000, 12))
    assert rq.ok
    assert_answered(rq, rp, A.reply(A.ACK, A.RECEIVER_CAPS))
    assert line.contention == 0
    assert loom.badop() == 0


def test_dpaux_sink_writes_reads_and_nacks(backend):
    """LINK_BW_SET and LANE_COUNT_SET written (ACK) and read back; a write
    running past 00103h NACKed with M = the bytes written; a write to the
    read-only 00000h NACKed with M = 0; a read of an address the sink does
    not hold ACKed with zeros (2.4.1.2, 2.4.4)."""
    bench, loom, line, src = sink_setup(backend)
    cases = [(A.request(A.NATIVE_WRITE, 0x00100, data=[0x0A, 0x84]), A.reply(A.ACK)),
             (A.request(A.NATIVE_READ, 0x000FF, 4), A.reply(A.ACK, [0, 0x0A, 0x84, 0])),
             (A.request(A.NATIVE_WRITE, 0x00102, data=[1, 2, 3]), A.reply(A.NACK, [2])),
             (A.request(A.NATIVE_WRITE, 0x00000, data=[0x12]), A.reply(A.NACK, [0])),
             (A.request(A.NATIVE_READ, 0x00200, 2), A.reply(A.ACK, [0, 0]))]
    for req, want in cases:
        rq, rp = transact(bench, line, src, req)
        assert_answered(rq, rp, want)
    loom.halt([2])
    assert loom.read_imem(SINK_TABLE + 12, 4) == [0x0A, 0x84, 1, 2]


def test_dpaux_sink_defers_while_busy(backend):
    """With the host's busy flag (SFLAGS bit 0) set the sink answers
    AUX_DEFER; cleared, the same read is ACKed."""
    bench, loom, line, src = sink_setup(backend)
    loom.set_sflags(1)
    req = A.request(A.NATIVE_READ, 0x00001, 1)
    rq, rp = transact(bench, line, src, req)
    assert_answered(rq, rp, A.reply(A.DEFER))
    loom.clear_sflags(1)
    rq, rp = transact(bench, line, src, req)
    assert_answered(rq, rp, A.reply(A.ACK, [0x0A]))


@pytest.mark.parametrize("ui_us", [A.UI_US[0]])
def test_dpaux_sink_hears_the_ui_limits(backend, ui_us):
    """A source sending at 0.4 or 0.6 us a UI writes 4 bytes and reads them
    back."""
    bench, loom, line, src = sink_setup(backend, ui_us=ui_us)
    data = [0x55, 0xAA, 0x0F, 0xF0]
    rq, rp = transact(bench, line, src, A.request(A.NATIVE_WRITE, 0x00100, data=data))
    assert_answered(rq, rp, A.reply(A.ACK))
    rq, rp = transact(bench, line, src, A.request(A.NATIVE_READ, 0x00100, 4))
    assert_answered(rq, rp, A.reply(A.ACK, data))


@model_only("the slow end of table 3-3; the fast end, where the receive window is tightest, runs on the RTL")
def test_dpaux_sink_hears_the_slow_ui_limit(backend):
    """As above with a source at 0.6 us a UI."""
    test_dpaux_sink_hears_the_ui_limits(backend, A.UI_US[2])


# ---------------------------------------------------------------- together
SOURCE_BUF = (0x0C7, 0x0DC)              # the source's buffer (header)
SINK_DATA = (0x0DD, 0x0FF)               # the sink's table and buffer (header)


def together_image():
    """Both programs as they are (source thread 0, sink thread 2), one image."""
    src = assemble_file(SOURCE, isa=ISA, strict=True)
    snk = assemble_file(SINK, isa=ISA, strict=True)
    assert not set(src.words) & set(snk.words)
    return {**src.words, **snk.words}


def test_dpaux_memory_map():
    """The buffers the programs store into hold no code or table of either
    program, so the two run together (headers: memory)."""
    src = assemble_file(SOURCE, isa=ISA, strict=True)
    snk = assemble_file(SINK, isa=ISA, strict=True)
    assert src.diagnostics == [] and snk.diagnostics == []
    assert max(src.words) < SOURCE_BUF[0]
    table = set(range(SINK_TABLE, SINK_TABLE + 16))
    assert set(a for a in snk.words if a < 0x100) == table
    assert min(a for a in snk.words if a >= 0x100) == 0x100 and max(snk.words) <= 0x1FF
    stores = set(range(SOURCE_BUF[0], SOURCE_BUF[1] + 1)) | set(range(SINK_TABLE + 16, SINK_DATA[1] + 1))
    assert not stores & (set(src.words) | set(snk.words))


def test_dpaux_source_and_sink_together(backend):
    """The source on thread 0 (OUT0, OUT1, IN0) and the sink on thread 2
    (OUT2, OUT3, IN1), the bench wiring both ends to one line: the host
    reads the receiver capabilities through the source, writes the link
    configuration and reads it back, and sees a DEFER while the sink's busy
    flag is set. Every transaction on the line is sent well."""
    bench = aux_bench(backend)
    line = bench.add(A.AuxLine(ends=[("OUT0", "OUT1", "IN0"), SINK_END]))
    loom = start(backend, bench, together_image(), threads=(0, 2))
    assert ask(loom, A.request(A.NATIVE_READ, 0x00000, 12)) == \
        ((A.ACK << 12) | 12, A.reply(A.ACK, A.RECEIVER_CAPS))
    assert ask(loom, A.request(A.NATIVE_WRITE, 0x00100, data=[0x06, 0x81])) == \
        ((A.ACK << 12) | 0, [0x00])
    loom.set_sflags(1)
    assert ask(loom, A.request(A.NATIVE_READ, 0x00100, 2)) == ((A.DEFER << 12) | 0, [0x20])
    loom.clear_sflags(1)
    assert ask(loom, A.request(A.NATIVE_READ, 0x00100, 2)) == \
        ((A.ACK << 12) | 2, [0x00, 0x06, 0x81])
    bench.step(int(20 * US))
    trs = line.decoder.done
    assert len(trs) == 8
    for rq, rp in zip(trs[::2], trs[1::2]):
        assert_sent_well(rq)
        assert_answered(rq, rp, rp.data)
    assert line.contention == 0
    assert loom.badop() == 0
