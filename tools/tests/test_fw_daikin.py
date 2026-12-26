"""L3 for the Daikin air-conditioner infrared programs, on the model and the RTL.

``firmware/daikin_tx.loom`` (thread 0, LED = OUT0) keeps the 35-byte state of
a DAIKIN (ARC433) remote in data memory, takes byte and bit-field edits from
the host, and sends the leader and three frames with their sums on a 38 kHz
carrier it makes itself; ``firmware/daikin_rx.loom`` (RX = IN0) decodes a
receiver module's output frame by frame and checks each sum. The
references are ``tools.protomodels.daikin``, written from IRremoteESP8266
(ir_Daikin.h / .cpp and its unit tests) and ToniA's arduino-heatpumpir;
Daikin publishes no specification. The carrier analyser, ``TsopModel`` and
``IrSource`` are ``ir_nec``'s.

Expected values come from those sources and the program headers' stated
choices, never from what the model or the RTL did:

* transmitter: the carrier within 1 % of 38 kHz in every burst, duty 1/3,
  every mark and space within 0.5 % of IRremoteESP8266's nominal (the
  program's ticks are at most 0.43 % off), the frames decoded byte for byte
  against IRremoteESP8266's test states (TestDaikinClass.MessageConstuction
  and TestDecodeDaikin.RealExample) with the sums recomputed, the field
  edits;
* receiver: the reports of the program header for the leader and each
  frame, OK only when the sum holds, and ToniA's times accepted.

Time scale. At 45.45 MHz the transmitter's tick (a third of a carrier
period) is 398 + 175/256 clocks and a whole message (about 50 k ticks,
441 ms) is 20 M clocks, far past the RTL budget. The RTL scenarios run the
same programs with integer ticks of 16 (transmitter) and 48 (receiver)
clocks: the same waveform in ticks, 24.9 times faster, so their checks are
in "scaled microseconds" (a board clocked at 1.824 MHz would make them real
ones). They send only the leader and the first frame, or short frames. The
real tick and whole messages run on the model only.

The PHY-GL-SDF candidate is ``test_daikin_rx_bad_sum_short_frames``.
Every body here is named ``test_daikin_*``: test/test_fw.py collects the
bodies of all modules into one namespace.
"""

import pytest

from tools.loomasm import assemble_file, assemble_text
from tools.loomisa import REPO, load
from tools.protomodels import daikin as D
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
IMEM = 512


class Board:
    """A clock and the tick values the program headers give for it."""

    def __init__(self, name, clock_hz, tx_tick, rx_tick):
        self.name, self.clock_hz = name, float(clock_hz)
        self.tx_tick, self.rx_tick = tx_tick, rx_tick

    def cycles(self, us):
        return int(round(us * self.clock_hz / 1e6))

    def __repr__(self):
        return self.name


SCALED = Board("scaled", 16 * 114_000, (16, 0), (48, 0))   # the RTL ticks
B45 = Board("45MHz", 45_450_000, (398, 175), (1196, 13))


def program(name, thread=0):
    """A program from ``firmware/``, moved to ``thread`` if asked."""
    path = FIRMWARE / (name + ".loom")
    if thread == 0:
        return assemble_file(path, isa=ISA, strict=True)
    text = path.read_text(encoding="utf-8")
    assert text.count(".thread 0") == 1
    text = text.replace(".thread 0", ".thread %d" % thread)
    return assemble_text(text, name + ".loom", isa=ISA, imem_words=IMEM, strict=True)


def ir_bench(backend):
    """FIFOs, the deadline latch, data memory and the 512-word memory; the
    RTL has them all and ``RtlBench`` takes neither keyword."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD", "DMEM"), imem_words=IMEM)
    return backend.bench()


def start(backend, bench, loads):
    """Load ``[(program, thread, (TICK_INT, TICK_FRAC))]`` and run the threads."""
    loom = backend.loom(bench, isa=ISA)
    words = {}
    for prog, _, _ in loads:
        words.update(prog.words)
    loom.load(words)
    for _, thread, (tint, tfrac) in loads:
        loom.write_csr(thread, "TICK_INT", tint)
        loom.write_csr(thread, "TICK_FRAC", tfrac)
    loom.run([thread for _, thread, _ in loads])
    return loom


# ------------------------------------------------------------ host words
SEND = 0x8000


def byte_write(index, value):
    return (index & 63) << 8 | (value & 0xFF)


def field_write(index, mask, value):
    return [0x4000 | (index & 63) << 8 | (mask & 0xFF), value & 0xFF]


def writes_for(state, base=D.RESET_STATE):
    """Byte writes that turn ``base`` into ``state`` (sum bytes skipped:
    the program computes them)."""
    return [byte_write(i, v) for i, (v, b) in enumerate(zip(state, base))
            if v != b and i not in D.SUM_BYTES]


# ------------------------------------------------- the model's own checks
# IRremoteESP8266 test/ir_Daikin_test.cpp lines 751-791, the expected output
# of TestDaikinClass.MessageConstuction (after its "f38000d50").
IRR_MESSAGE_CONSTRUCTION = (
    "m428s428m428s428m428s428m428s428m428s428m428s29428m3650s1623m428s128"
    "0m428s428m428s428m428s428m428s1280m428s428m428s428m428s428m428s428m4"
    "28s1280m428s428m428s1280m428s1280m428s428m428s1280m428s1280m428s1280"
    "m428s1280m428s1280m428s428m428s428m428s1280m428s428m428s428m428s428m"
    "428s428m428s428m428s428m428s428m428s428m428s428m428s428m428s1280m428"
    "s428m428s1280m428s428m428s428m428s428m428s1280m428s1280m428s428m428s"
    "428m428s428m428s428m428s428m428s428m428s428m428s428m428s428m428s428m"
    "428s428m428s428m428s428m428s428m428s428m428s428m428s1280m428s1280m42"
    "8s1280m428s428m428s1280m428s428m428s1280m428s1280m428s29428m3650s162"
    "3m428s1280m428s428m428s428m428s428m428s1280m428s428m428s428m428s428m"
    "428s428m428s1280m428s428m428s1280m428s1280m428s428m428s1280m428s1280"
    "m428s1280m428s1280m428s1280m428s428m428s428m428s1280m428s428m428s428"
    "m428s428m428s428m428s428m428s428m428s428m428s428m428s428m428s428m428"
    "s428m428s1280m428s428m428s428m428s428m428s428m428s1280m428s428m428s4"
    "28m428s428m428s428m428s428m428s428m428s428m428s428m428s428m428s428m4"
    "28s428m428s428m428s428m428s428m428s428m428s428m428s428m428s428m428s4"
    "28m428s1280m428s428m428s1280m428s428m428s1280m428s428m428s29428m3650"
    "s1623m428s1280m428s428m428s428m428s428m428s1280m428s428m428s428m428s"
    "428m428s428m428s1280m428s428m428s1280m428s1280m428s428m428s1280m428s"
    "1280m428s1280m428s1280m428s1280m428s428m428s428m428s1280m428s428m428"
    "s428m428s428m428s428m428s428m428s428m428s428m428s428m428s428m428s428"
    "m428s428m428s428m428s428m428s428m428s428m428s428m428s428m428s428m428"
    "s1280m428s428m428s428m428s1280m428s1280m428s1280m428s428m428s428m428"
    "s428m428s1280m428s1280m428s428m428s1280m428s1280m428s428m428s428m428"
    "s428m428s428m428s428m428s428m428s428m428s428m428s428m428s428m428s428"
    "m428s428m428s428m428s428m428s1280m428s1280m428s428m428s428m428s1280m"
    "428s1280m428s1280m428s1280m428s428m428s428m428s428m428s428m428s428m4"
    "28s428m428s428m428s428m428s428m428s428m428s428m428s428m428s428m428s1"
    "280m428s1280m428s428m428s428m428s428m428s428m428s428m428s428m428s428"
    "m428s428m428s428m428s428m428s1280m428s1280m428s428m428s428m428s428m4"
    "28s428m428s428m428s428m428s428m428s428m428s428m428s428m428s428m428s4"
    "28m428s428m428s428m428s428m428s428m428s428m428s428m428s428m428s428m4"
    "28s428m428s428m428s428m428s1280m428s1280m428s428m428s428m428s428m428"
    "s428m428s428m428s428m428s428m428s428m428s428m428s428m428s428m428s428"
    "m428s428m428s428m428s428m428s428m428s428m428s1280m428s1280m428s428m4"
    "28s428m428s1280m428s1280m428s1280m428s29428")


def test_daikin_model_reproduces_irremote_send_test():
    """The model's message for MessageConstuction's state is IRremoteESP8266's
    expected sender output, pulse for pulse."""
    got = D.irr_string(D.message_pulses(D.MESSAGE_CONSTRUCTION, gap_after_last=True))
    assert got == IRR_MESSAGE_CONSTRUCTION


def test_daikin_model_checksums():
    """The test states carry valid sums; SendDataOnly's do not (see the
    model); stateReset's sums are D7 54 4F."""
    assert D.valid(D.REAL_EXAMPLE) and D.valid(D.MESSAGE_CONSTRUCTION)
    assert not D.valid(D.SEND_DATA_ONLY)
    assert [D.RESET_STATE[i] for i in D.SUM_BYTES] == [0xD7, 0x54, 0x4F]
    frames = D.decode_pulses(D.message_pulses(D.REAL_EXAMPLE))
    assert frames == D.frames_of(D.REAL_EXAMPLE)
    assert [f.ok for f in frames] == [False, True, True, True]


def test_daikin_tx_image_holds_the_reset_state():
    """The transmitter's image starts with stateReset, sums included."""
    prog = program("daikin_tx")
    base = prog.symbols["state"]
    assert [prog.words[base + i] for i in range(D.STATE_LENGTH)] == D.RESET_STATE
    assert base + D.STATE_LENGTH <= 128


# ------------------------------------------------------------ transmitter
TX_TOL = 0.005                      # marks and spaces against IRremoteESP8266
CARRIER_TOL = 0.01
DUTY = 1.0 / 3.0


def tx_edges(state, frames):
    """Edges on the LED pin for the leader and ``frames`` - 1 frames: two
    per carrier cycle, 17 cycles a bit or footer mark, 139 a header mark
    (program header)."""
    marks = [us for lv, us in D.message_pulses(state)[:_pulse_count(frames)] if lv == D.MARK]
    return 2 * sum(139 if us == D.HDR_MARK_US else 17 for us in marks)


def _pulse_count(frames):
    """Pulses (marks and spaces, no final gap) in the first ``frames`` frames."""
    count = 2 * D.LEADER_BITS + 1
    for _, length in D.SECTIONS[:frames - 1]:
        count += 1 + 2 + 2 * 8 * length + 1        # gap, header, bits, footer
    return count


def run_collect(bench, loom, board, done, budget_us, thread=None, chunk_us=2000.0):
    """Run until ``done()``, popping OUTQ[thread] every ``chunk_us`` so it
    never fills; returns the words."""
    words, end = [], bench.cycle + board.cycles(budget_us)
    while not done():
        assert bench.cycle < end, "not done after %.0f us" % budget_us
        stop = min(end, bench.cycle + board.cycles(chunk_us))
        bench.run_until(lambda: bench.cycle >= stop or done(), stop - bench.cycle + 1,
                        every=256)
        if thread is not None:
            words += loom.pop_available(thread)
    return words


def tx_done(bench, rec, board, edges, quiet_us=2000.0):
    quiet = board.cycles(quiet_us)
    return lambda: (len(rec.edges) >= edges and bench.cycle - rec.edges[-1][0] > quiet)


def check_tx(rec, board, state, frames):
    """The carrier and the envelope of the leader and ``frames`` - 1 frames."""
    ca = D.CarrierAnalysis(rec.edges, board.clock_hz)
    for b in ca.bursts:
        assert abs(ca.frequency(b) / D.CARRIER_HZ - 1) < CARRIER_TOL, ca.frequency(b)
        assert abs(ca.duty(b) - DUTY) < 0.01, ca.duty(b)
        assert b.cycles in (17, 139)
    got = ca.pulses()
    want = D.message_pulses(state)[:_pulse_count(frames)]
    assert len(got) == len(want), (len(got), len(want))
    for k, ((lv, us), (wl, wus)) in enumerate(zip(got, want)):
        assert lv == wl and abs(us / wus - 1) < TX_TOL, (k, lv, us, wl, wus)
    assert D.decode_pulses(got) == D.frames_of(state)[:frames]
    return ca


@model_only("a whole message at the real tick is 20 M clocks; the RTL runs the leader and frame 1 scaled")
def test_daikin_tx_whole_message_at_45mhz(backend):
    """At 45.45 MHz with the real tick: the host turns stateReset into
    MessageConstuction's state with field edits (mode, fan, swing) and one
    byte write (27 C), plus two writes to an index past the state, which
    are ignored; the whole message goes out frame for frame, with the sums
    recomputed, every time within 0.5 % of IRremoteESP8266's."""
    board = B45
    bench = ir_bench(backend)
    rec = bench.add(D.EdgeRecorder("OUT0"))
    loom = start(backend, bench, [(program("daikin_tx"), 0, board.tx_tick)])
    words = (field_write(21, 0x70, 0x30) + [byte_write(22, 0x36)]
             + field_write(24, 0xF0, 0x3A) + field_write(25, 0x0F, 0xFF)
             + [byte_write(35, 0x55)] + field_write(40, 0xFF, 0x00) + [SEND])
    loom.push(0, words)
    state = D.MESSAGE_CONSTRUCTION
    run_collect(bench, loom, board, tx_done(bench, rec, board, tx_edges(state, 4)),
                500_000.0, chunk_us=50_000.0)
    ca = check_tx(rec, board, state, 4)
    # Edges on the exact tick: every high is 398 or 399 clocks.
    assert {h for b in ca.bursts for h in b.highs} <= {398, 399}


# ---------------------------------------------------------------- receiver
H, OK, E = 0x4000, 0x08, 0x10       # status bits (program header)


def status(header, nbytes, ok=False, err=False, extra=0):
    return 0x8000 | (H if header else 0) | (nbytes & 31) << 8 | (OK if ok else 0) \
        | (E if err else 0) | extra


def rx_reports(frames):
    """The receiver's words for decoded frames (program header)."""
    out = []
    for f in frames:
        out += f.data
        if f.extra_bits:
            out.append(sum(b << k for k, b in enumerate(f.extra_bits)))
        out.append(status(f.header, len(f.data), f.ok, False, len(f.extra_bits)))
    return out


def with_sum6(state):
    s = list(state)
    s[6] |= 0x10                    # Comfort on (ir_Daikin.h, byte 6 bit 4)
    return D.checksum(s)


def loopback(backend, board, words, state, frames, tsop=None, budget_us=150_000.0):
    """Transmitter on thread 0, receiver on thread 1 behind a receiver-module
    model; the host sends ``words``. Checks the pin against ``state``'s
    first ``frames`` frames and returns the receiver's words."""
    bench = ir_bench(backend)
    rec = bench.add(D.EdgeRecorder("OUT0"))
    bench.add(D.TsopModel("OUT0", "IN0", board.clock_hz, **(tsop or {})))
    loom = start(backend, bench, [(program("daikin_tx"), 0, board.tx_tick),
                                  (program("daikin_rx", 1), 1, board.rx_tick)])
    loom.push(0, words)
    got = run_collect(bench, loom, board,
                      tx_done(bench, rec, board, tx_edges(state, frames), 3000.0),
                      budget_us, thread=1)
    check_tx(rec, board, state, frames)
    return got + loom.pop_available(1)


def test_daikin_loopback_leader_and_frame_1(backend):
    """Scaled ticks: one field edit (Comfort, byte 6 bit 4), then send. The
    leader and frame 1 go out with frame 1's sum recomputed (0xE7), the
    carrier and every time checked; the receiver behind a receiver-module
    model reports the leader (0x0000, 0x8005) and frame 1's 8 bytes, OK."""
    state = with_sum6(D.RESET_STATE)
    assert state[7] == 0xE7
    got = loopback(backend, SCALED, field_write(6, 0x10, 0xFF) + [SEND], state, 2)
    assert got == rx_reports(D.frames_of(state)[:2])


@model_only("a whole message is 0.8 M clocks scaled; the RTL runs the leader and frame 1")
def test_daikin_loopback_whole_real_example(backend):
    """Scaled ticks: the host writes TestDecodeDaikin.RealExample's state
    byte by byte (sums left to the program) and sends it; the module model
    stretches each mark by 4 carrier periods with 5 us of jitter. The whole
    message is checked on the pin and all four frames are reported, the
    three sections OK."""
    words = writes_for(D.REAL_EXAMPLE) + [SEND]
    got = loopback(backend, SCALED, words, D.REAL_EXAMPLE, 4,
                   tsop=dict(delta=4.0, jitter_us=5.0, seed=3), budget_us=600_000.0)
    assert got == rx_reports(D.frames_of(D.REAL_EXAMPLE))
    assert [w for w in got if w & 0x8000] == [0x8005, 0xC808, 0xC808, 0xD308]


def rx_run(backend, board, lists, gap_us=D.ZERO_SPACE_US + D.GAP_US):
    """The receiver on thread 0 fed demodulated pulse lists ``gap_us``
    apart, the first 2 ms after RUN; returns its words."""
    bench = ir_bench(backend)
    src = bench.add(D.IrSource("IN0", board.clock_hz, gap_us=gap_us))
    loom = start(backend, bench, [(program("daikin_rx"), 0, board.rx_tick)])
    for i, pulses in enumerate(lists):
        src.send(pulses, at=bench.cycle + board.cycles(2000) if i == 0 else None)
    end = src.free_at + board.cycles(3000)
    budget_us = 1e6 * (end - bench.cycle) / board.clock_hz + 1000.0
    return run_collect(bench, loom, board, lambda: bench.cycle >= end, budget_us,
                       thread=0)


SHORT = [[0x12, 0x34], [0x12, 0x12]]        # a bad sum (0x12 expected), a good one


def _bad_sum_short_frames(backend, board):
    # 5 ms apart: past the 1.9 ms (72-tick) end of a frame, shorter than a
    # real gap, to keep the RTL run short.
    got = rx_run(backend, board, [D.frame_pulses(d) for d in SHORT], gap_us=5000.0)
    assert got == [0x12, 0x34, status(True, 2), 0x12, 0x12, status(True, 2, ok=True)]


def test_daikin_rx_bad_sum_short_frames(backend):
    """Scaled ticks: two two-byte frames with headers, the first with a
    wrong sum: both reported byte for byte, OK only on the second."""
    _bad_sum_short_frames(backend, SCALED)


@model_only("the real receiver tick is 1196 clocks; the scaled case runs on the RTL")
def test_daikin_rx_bad_sum_short_frames_at_45mhz(backend):
    """The same two frames at 45.45 MHz with the real tick."""
    _bad_sum_short_frames(backend, B45)


@model_only("a whole message; the receiver's RTL cases are the loopback and the short frames")
def test_daikin_rx_tonia_times(backend):
    """Scaled ticks: ToniA's DaikinHeatpumpIR template sent with its own
    times (3360 / 1760 / 360 / 520 / 1370 us, 32.3 ms gaps, no leader),
    up to 20 % from IRremoteESP8266's: all three frames reported OK."""
    st = D.TONIA_TEMPLATE
    lists = [D.frame_pulses(st[f:f + n], times=D.TONIA_TIMES) for f, n in D.SECTIONS]
    got = rx_run(backend, SCALED, lists, gap_us=D.TONIA_GAP_US)
    assert got == rx_reports(D.frames_of(st)[1:])


def _scaled(pulses, k):
    return [(lv, us * k) for lv, us in pulses]


@model_only("window edges; the RTL runs nominal times")
@pytest.mark.parametrize("k", [0.70, 1.30])
def test_daikin_rx_times_off_by_30_percent(backend, k):
    """Scaled ticks: RealExample's frame 2 with every mark and space 30 %
    short or long (IRremoteESP8266 accepts 35 %): reported OK."""
    data = D.REAL_EXAMPLE[8:16]
    got = rx_run(backend, SCALED, [_scaled(D.frame_pulses(data), k)])
    assert got == data + [status(True, 8, ok=True)]


@model_only("error paths; the RTL runs the good and bad-sum frames")
def test_daikin_rx_errors_and_noise(backend):
    """Scaled ticks: a 60 us low pulse (noise, ignored silently); a frame
    cut off by an 11th mark of 1000 us (between the bit and header
    windows): one whole byte, the 2 bits after it, E; then a good frame."""
    data = [0xA5, 0x3C, 0xE1]
    bad = D.frame_pulses(data)
    k = 2 + 2 * 10                  # header, 10 bits: the 11th bit's mark
    assert bad[k] == (D.MARK, D.BIT_MARK_US)
    bad = bad[:k] + [(D.MARK, 1000.0)]
    got = rx_run(backend, SCALED, [[(D.MARK, 60.0)], bad, D.frame_pulses(data)])
    extra = (0x3C & 0b11)
    want = [0xA5, extra, status(True, 1, err=True, extra=2)]
    want += data + [status(True, 3, ok=(sum(data[:-1]) & 0xFF) == data[-1])]
    assert got == want
