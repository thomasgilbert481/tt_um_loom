"""L3-IBUS on the model and the RTL: firmware/ibus_servo_rx.loom and
ibus_sensor.loom (FlySky i-BUS servo stream and sensor bus).

i-BUS: UART 8N1 at 115200 baud, not inverted (idle high). The servo
stream is 32-byte frames (0x20, 0x40, 14 slots low byte first, a checksum,
0xFFFF minus the sum of the bytes before it, low byte first). The sensor
bus is one wire: the receiver sends a 4-byte poll (0x04, command | address,
checksum; commands 0x80 discover, 0x90 type, 0xA0 value) and the sensor
with that address answers on the same wire. ``tools.protomodels.ibus`` is
the reference model, written from the Betaflight, IBusBM and ArduPilot
sources its docstring cites; its checksum reproduces IBusBM's captured
servo frame and ArduPilot's four worked sensor packets, which these tests
replay byte for byte. Expected values come from those sources through the
model, from the programs' headers (the status words, the table layout,
the INQ words, the answer delay) and from SEMANTICS (slots of 4 clocks,
the two-flop input synchroniser, the tick restart on a TICK_INT write),
never from what the model or the RTL did.

Clocks. Every scenario runs at the chip's signed-off clock, 45.45 MHz
(22 ns), and the real rate, 115200 baud: a bit is 394.57 clocks. Both
programs' tick is half a bit (TICK_INT 197, TICK_FRAC 73). The servo
frames in the RTL scenario come 0.6 ms apart (the gap the program needs
is 0.5 ms, Betaflight's; real receivers leave about 4.2 ms), to keep the
RTL run short; the model scenarios with lost frames use a 7 ms period.

The RTL runs three scenarios: the servo receiver taking IBusBM's captured
frame and rejecting a frame with a bad checksum, the sensor answering
ArduPilot's discover, type and value polls (every bit time of the answers
measured against 115200 baud, the answer delay against the header's), and
a short one, one discover poll answered (the gate-level candidate). The
rest run on the model only, each with its reason.

Every body that takes a ``backend`` (``tools/tests/fw_backend.py``) runs
on the golden model under pytest and on the RTL under ``test/test_fw.py``.
"""

import random

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import ibus
from tools.protomodels.ibus import SensorPoller, ServoSource
from tools.tests.fw_backend import model_only

ISA = load()
IMEM = 512
FW = REPO / "firmware"
SERVO_RX = assemble_file(FW / "ibus_servo_rx.loom", isa=ISA, imem_words=IMEM, strict=True)
SENSOR = assemble_file(FW / "ibus_sensor.loom", isa=ISA, imem_words=IMEM, strict=True)

CLOCK = 1e9 / 22                # 45.45 MHz, the signed-off clock
BIT = CLOCK / ibus.BAUD         # 394.57 clocks
TICK = (197, 73)                # half a bit (both headers)
MS = CLOCK / 1000.0
GAP = 0.6 * MS                  # between frames in these tests (header: > 0.5 ms)
FRAME = 320 * BIT               # 32 bytes of 10 bits

# ibus_servo_rx's data memory and status words (header).
STG, CH, CNTS = 0x160, 0x16E, 0x17C
R_STOP, R_LEN, R_CMD, R_CKS, R_SHORT = 0x01, 0x02, 0x04, 0x08, 0x10

# ibus_sensor's table and answer delay (header). The answer's start edge
# comes 24 half-bits after the middle of the poll's last stop bit, 11.5
# bits after the end of that stop bit, plus what SEMANTICS adds: the
# start edge reaches the thread through the two-flop synchroniser and a
# WAITP (up to 1 + 1 + 4 clocks), the TICK_INT write commits 4 + 2 clocks
# later, and the SHO lands 6 to 9 clocks after its tick, plus a clock for
# the fractional tick: 0 to 23 clocks late.
TAB, BASE = 0x1F8, 0x1FB
DELAY_BITS = 11.5
DELAY_LATE = 23
# Edge placement (SEMANTICS 2 and 4): a SHO lands 0 to 3 clocks after its
# tick's slot grid point, a fractional tick sits within a clock of the
# ideal grid: 4 clocks either way against an edge of the same grid.
EDGE = 4

# IBusBM src/IBusBM.cpp lines 61-80: a captured servo frame.
CAPTURED = [0x20, 0x40, 0xDB, 0x05, 0xDC, 0x05, 0x54, 0x05, 0xDC, 0x05,
            0xE8, 0x03, 0xD0, 0x07, 0xD2, 0x05, 0xE8, 0x03, 0xDC, 0x05,
            0xDC, 0x05, 0xDC, 0x05, 0xDC, 0x05, 0xDC, 0x05, 0xDC, 0x05,
            0xDA, 0xF3]
CAPTURED_SLOTS = [0x5DB, 0x5DC, 0x554, 0x5DC, 0x3E8, 0x7D0, 0x5D2, 0x3E8,
                  0x5DC, 0x5DC, 0x5DC, 0x5DC, 0x5DC, 0x5DC]


def good(count):
    return count & 0xFF


def lost(count):
    return 0x4000 | (count & 0xFF)


def bad(reasons, count):
    return 0x8000 | (reasons << 10) | (count & 0xFF)


def features(backend, **kwargs):
    """FIFOs, the bit engine and LD/ST with the 512-word memory on the
    model; the RTL has all of them."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "BE", "BEENC", "DMEM"),
                             imem_words=IMEM, **kwargs)
    return backend.bench(**kwargs)


def start(backend, bench, images, ticks, threads):
    """Load ``images`` (merged), set each thread's tick, run ``threads``."""
    words = {}
    for image in images:
        words.update(image)
    loom = backend.loom(bench, isa=ISA)
    loom.load(words)
    for thread, (tick_int, tick_frac) in ticks.items():
        loom.write_csr(thread, "TICK_INT", tick_int)
        loom.write_csr(thread, "TICK_FRAC", tick_frac)
    loom.run(list(threads), exclusive=True)
    return loom


def memory(loom, addr, count=1):
    """Data memory words, read with every thread halted (IMEM space)."""
    loom.halt([0, 1, 2, 3])
    return loom.read_imem(addr, count)


# ========================================================== ibus_servo_rx
def boot_rx(backend, bit=BIT):
    """ibus_servo_rx on thread 0 with a servo source on IN0 (idle high)."""
    bench = features(backend)
    src = bench.add(ServoSource("IN0", bit))
    loom = start(backend, bench, [SERVO_RX.words], {0: TICK}, [0])
    return bench, loom, src


def settle(bench, src, extra=GAP):
    """Run until the source has sent everything and ``extra`` more clocks
    (the receiver decides a frame at its 32nd byte, a short one at the gap)."""
    bench.run_until(lambda: not src.busy, int(src.end - bench.cycle + 100), every=500)
    bench.step(int(extra))


def slots(seed):
    rng = random.Random(seed)
    return [rng.randrange(0x10000) for _ in range(ibus.CHANNELS)]


def test_ibus_rx_takes_the_captured_frame_and_rejects_a_bad_checksum(backend):
    """IBusBM's captured frame (14 slots 0x5DB .. 0x5DC, checksum DA F3) is
    taken channel for channel; a frame whose checksum is one off is
    rejected with the checksum reason and leaves CH as it was."""
    bench, loom, src = boot_rx(backend)
    assert ibus.decode_servo(CAPTURED) == (CAPTURED_SLOTS, True)
    src.send_bytes(CAPTURED, 1.0 * MS)          # after the receiver's first gap
    frame = ibus.servo_frame(slots(1))
    frame[30] ^= 0x01
    src.send_bytes(frame, GAP)
    settle(bench, src)
    assert loom.pop_available(0) == [good(1), bad(R_CKS, 1)]
    assert memory(loom, CH, 14) == CAPTURED_SLOTS
    assert [ibus.channel12(s) for s in memory(loom, CH, 14)] == CAPTURED_SLOTS
    assert memory(loom, CNTS, 3) == [1, 1, 0]
    assert loom.badop() == 0


@model_only("7 ms silences; the RTL scenario runs the same receiver")
def test_ibus_rx_flags_lost_frames(backend):
    """Two frames 0.6 ms apart, then 16 ms of silence: one lost-frame word 7
    ms after the last stop bit and one 7 ms later (two missing frames at a
    7 ms period), then a frame is taken again."""
    bench, loom, src = boot_rx(backend)
    a, b, c = slots(2), slots(3), slots(4)
    src.send(a, 1.0 * MS)
    src.send(b, GAP)
    settle(bench, src)
    assert loom.pop_available(0) == [good(1), good(2)]
    quiet = src.end
    bench.run_until(lambda: bench.cycle > quiet + 6.9 * MS, int(7 * MS), every=1000)
    assert loom.pop_available(0) == []          # not yet: 7 ms is the bound
    bench.step(int(0.2 * MS))
    assert loom.pop_available(0) == [lost(1)]
    bench.step(int(7 * MS))
    assert loom.pop_available(0) == [lost(2)]
    src.send(c, 16 * MS - (bench.cycle - quiet))
    settle(bench, src)
    assert loom.pop_available(0) == [good(3)]
    assert memory(loom, CH, 14) == c
    assert memory(loom, CNTS, 3) == [3, 0, 2]


@model_only("rejections; the RTL scenario rejects a bad checksum")
def test_ibus_rx_rejects_bad_headers_short_frames_and_stop_bits(backend):
    """A length byte 0x1F, a command 0x41 (both with a good checksum), a
    frame cut after 20 bytes, a 4-byte sensor poll (04 81 7A FF, ArduPilot's
    discover) and a frame whose last stop bit is low are each rejected
    with their reason; CH keeps the one good frame sent first."""
    bench, loom, src = boot_rx(backend)
    first = slots(5)
    src.send(first, 1.0 * MS)
    settle(bench, src, 0)
    f = ibus.servo_frame(slots(6))
    src.send_bytes(ibus.with_checksum([0x1F] + f[1:30]), GAP)
    src.send_bytes(ibus.with_checksum([0x20, 0x41] + f[2:30]), GAP)
    src.send_bytes(f[:20], GAP)
    src.send_bytes(ibus.poll(ibus.CMD_DISCOVER, 1), GAP)
    settle(bench, src, 0)
    src.send_bytes(f, GAP, low_stop=[31])
    settle(bench, src)
    assert ibus.poll(ibus.CMD_DISCOVER, 1) == [0x04, 0x81, 0x7A, 0xFF]
    assert loom.pop_available(0) == [good(1), bad(R_LEN, 1), bad(R_CMD, 2), bad(R_SHORT, 3)]
    assert loom.pop_available(0) == []
    # the last two words were dropped while OUTQ was full; the counters hold them
    assert memory(loom, CNTS, 3) == [1, 5, 0]
    assert memory(loom, CH, 14) == first


@model_only("rejections, popped as they come")
def test_ibus_rx_reports_a_poll_and_a_low_stop_bit(backend):
    """The two rejections OUTQ had no room for above, popped one by one:
    the sensor poll is a short frame with a wrong length and command byte, the low stop
    bit is a framing error."""
    bench, loom, src = boot_rx(backend)
    src.send_bytes(ibus.poll(ibus.CMD_DISCOVER, 1), 1.0 * MS)
    settle(bench, src)
    assert loom.pop_available(0) == [bad(R_LEN | R_CMD | R_SHORT, 1)]
    src.send_bytes(ibus.servo_frame(slots(7)), GAP, low_stop=[31])
    settle(bench, src)
    assert loom.pop_available(0) == [bad(R_STOP, 2)]
    assert memory(loom, CNTS, 3) == [0, 2, 0]


@model_only("sync; the RTL scenario starts on an idle line")
def test_ibus_rx_ignores_a_frame_it_did_not_see_begin(backend):
    """The receiver is started while a frame is already on the line: that
    frame is ignored (no word), the next one, after a gap, is taken."""
    bench, loom, src = boot_rx(backend)
    src.send(slots(8), 100)
    b = slots(9)
    src.send(b, GAP)
    settle(bench, src)
    assert loom.pop_available(0) == [good(1)]
    assert memory(loom, CH, 14) == b


@model_only("rate errors; the RTL scenario runs at the nominal rate")
@pytest.mark.parametrize("error", [-0.02, 0.02])
def test_ibus_rx_at_a_7ms_period_with_a_rate_error(backend, error):
    """A receiver 2 % slow or fast, frames every 7 ms: both taken."""
    bench, loom, src = boot_rx(backend, bit=BIT * (1 + error))
    a, b = slots(10), slots(11)
    src.send(a, 1.0 * MS)
    src.send(b, 7 * MS - FRAME * (1 + error))
    settle(bench, src)
    assert loom.pop_available(0) == [good(1), good(2)]
    assert memory(loom, CH, 14) == b


# ============================================================ ibus_sensor
def sensor_table(base, sensors):
    """The data-memory words the host writes before RUN: ``sensors`` is
    ``[(type, length, value), ...]`` for sensor 0 and 1."""
    words = {BASE: base}
    for i, (stype, length, value) in enumerate(sensors):
        words[TAB + 4 * i] = stype | (length << 8)
        words[TAB + 4 * i + 1] = value & 0xFFFF
        words[TAB + 4 * i + 2] = (value >> 16) & 0xFFFF
    return words


def boot_sensor(backend, base, sensors, bit=BIT):
    """ibus_sensor on thread 1 with a model receiver on BIDIR0 (pulled up)."""
    bench = features(backend, pullups=0b1)
    poller = bench.add(SensorPoller("BIDIR0", bit))
    loom = start(backend, bench, [SENSOR.words, sensor_table(base, sensors)], {1: TICK}, [1])
    bench.step(int(2 * BIT))
    return bench, loom, poller


def poll_and_listen(bench, poller, data, n):
    """Send the poll ``data``; run until ``n`` answer bytes have come or the
    time they would take has passed, then two more bits."""
    end = poller.send_poll(data)
    budget = int(end - bench.cycle + (DELAY_BITS + 10 * n + 3) * BIT)
    bench.run_until(lambda: len(poller.answer_bytes()) >= n, budget, every=200)
    bench.step(int(2 * BIT))
    return end


def check_answer(bench, poller, end, expect):
    """The answer is ``expect``, framed, back to back on one 115200-baud bit
    grid (every edge within EDGE of it), starting DELAY_BITS after the
    poll's stop bit (0 to DELAY_LATE clocks late), the wire released after
    it and never driven both ways."""
    wire = poller.answer_bytes()
    assert [b.value for b in wire] == expect
    assert all(b.framing_ok for b in wire)
    assert ibus.packet_ok(expect)
    delay = wire[0].start - end
    assert DELAY_BITS * BIT <= delay <= DELAY_BITS * BIT + DELAY_LATE, delay
    for b in wire:
        offs = poller.wire.edge_offsets(wire[0], b)
        assert all(abs(o) <= EDGE for o in offs), offs
    assert bench.contentions == []
    assert bench.lines.uio_oe & 1 == 0


def silent(bench, poller, data):
    """Send ``data``; nothing answers within 30 bits of its end."""
    end = poller.send_poll(data)
    bench.step(int(end - bench.cycle + 30 * BIT))
    assert poller.answer_bytes() == []


def test_ibus_sensor_answers_discover_type_and_value(backend):
    """Sensor 1 an external voltage of 12500 (2 bytes), sensor 2 a pressure
    of 100000 Pa (4 bytes). ArduPilot's worked packets byte for byte:
    04 81 7A FF -> 04 81 7A FF, 04 91 6A FF -> 06 91 03 02 63 FF,
    04 A1 5A FF -> 06 A1 D4 30 54 FE; then sensor 2's 4-byte value, and
    no answer for address 3 (no sensor there). Every edge on the 115200
    grid, every answer 11.5 bits after its poll."""
    bench, loom, poller = boot_sensor(
        backend, 1, [(ibus.TYPE_EXTERNAL_VOLTAGE, 2, 12500), (ibus.TYPE_PRES, 4, 100000)])
    cases = [([0x04, 0x81, 0x7A, 0xFF], [0x04, 0x81, 0x7A, 0xFF]),
             ([0x04, 0x91, 0x6A, 0xFF], [0x06, 0x91, 0x03, 0x02, 0x63, 0xFF]),
             ([0x04, 0xA1, 0x5A, 0xFF], [0x06, 0xA1, 0xD4, 0x30, 0x54, 0xFE]),
             (ibus.poll(ibus.CMD_VALUE, 2),
              ibus.answer(ibus.CMD_VALUE, 2, ibus.TYPE_PRES, 4, 100000))]
    for data, expect in cases:
        assert data == ibus.poll(data[1] & 0xF0, data[1] & 0x0F)
        end = poll_and_listen(bench, poller, data, len(expect))
        check_answer(bench, poller, end, expect)
    assert cases[3][1] == [0x08, 0xA2, 0xA0, 0x86, 0x01, 0x00, 0x2E, 0xFE]
    silent(bench, poller, ibus.poll(ibus.CMD_DISCOVER, 3))
    assert loom.badop() == 0


def test_ibus_sensor_answers_a_discover(backend):
    """The short scenario (the gate-level candidate): sensor 1 answers
    ArduPilot's discover poll 04 81 7A FF with the same four bytes, on the
    115200 grid, 11.5 bits after the poll."""
    bench, loom, poller = boot_sensor(backend, 1, [(ibus.TYPE_EXTERNAL_VOLTAGE, 2, 12500),
                                                   (0, 2, 0)])
    end = poll_and_listen(bench, poller, [0x04, 0x81, 0x7A, 0xFF], 4)
    check_answer(bench, poller, end, [0x04, 0x81, 0x7A, 0xFF])
    assert loom.badop() == 0


@model_only("rejections; the RTL scenario runs the same poll path")
def test_ibus_sensor_ignores_what_is_not_its_poll(backend):
    """Base address 5, sensor 6 absent (type 0): no answer to a poll with a
    bad checksum, to address 0, 4, 6 (no sensor) or 7, to a command 0xB0,
    or to a 6-byte answer from another sensor; a junk byte just before a
    good poll does not hide it."""
    bench, loom, poller = boot_sensor(backend, 5, [(ibus.TYPE_TEMPERATURE, 2, 400 + 215),
                                                   (0, 2, 0)])
    bad = ibus.poll(ibus.CMD_DISCOVER, 5)
    bad[2] ^= 0x10
    for data in (bad, ibus.poll(ibus.CMD_DISCOVER, 0), ibus.poll(ibus.CMD_DISCOVER, 4),
                 ibus.poll(ibus.CMD_DISCOVER, 6), ibus.poll(ibus.CMD_TYPE, 7),
                 ibus.with_checksum([4, 0xB5]),
                 ibus.answer(ibus.CMD_TYPE, 3, ibus.TYPE_TEMPERATURE, 2)):
        silent(bench, poller, data)
    data = [0x04] + ibus.poll(ibus.CMD_VALUE, 5)
    expect = ibus.answer(ibus.CMD_VALUE, 5, ibus.TYPE_TEMPERATURE, 2, 615)
    end = poll_and_listen(bench, poller, data, len(expect))
    check_answer(bench, poller, end, expect)


@model_only("the update path; the RTL scenario answers from the table")
def test_ibus_sensor_takes_an_update_between_polls(backend):
    """A value poll answers 0x1234; the host pushes sensor 0's new value
    0xFFFE and the next poll answers it; then sensor 1's 0x12345678. Each
    update is taken after the next poll's first byte (header), so the host
    pushes one at a time (INQ holds 4 words)."""
    bench, loom, poller = boot_sensor(backend, 1, [(ibus.TYPE_EXTERNAL_VOLTAGE, 2, 0x1234),
                                                   (ibus.TYPE_ALT, 4, 0)])
    expect = ibus.answer(ibus.CMD_VALUE, 1, 0, 2, 0x1234)
    end = poll_and_listen(bench, poller, ibus.poll(ibus.CMD_VALUE, 1), len(expect))
    check_answer(bench, poller, end, expect)
    for addr, length, value in ((1, 2, 0xFFFE), (2, 4, 0x12345678)):
        loom.push(1, [addr - 1, value & 0xFFFF, value >> 16])
        expect = ibus.answer(ibus.CMD_VALUE, addr, 0, length, value)
        end = poll_and_listen(bench, poller, ibus.poll(ibus.CMD_VALUE, addr), len(expect))
        check_answer(bench, poller, end, expect)


@model_only("rate errors; the RTL scenario runs at the nominal rate")
@pytest.mark.parametrize("error", [-0.02, 0.02])
def test_ibus_sensor_follows_a_receiver_off_rate(backend, error):
    """A receiver 2 % slow or fast: the sensor locks to each start edge and
    still answers, at its own nominal rate, after the poll has ended."""
    bench, loom, poller = boot_sensor(backend, 1, [(ibus.TYPE_EXTERNAL_VOLTAGE, 2, 1450),
                                                   (0, 2, 0)], bit=BIT * (1 + error))
    poller.wire.bit_clocks = BIT                  # the answer comes at the sensor's rate
    expect = ibus.answer(ibus.CMD_VALUE, 1, 0, 2, 1450)
    end = poll_and_listen(bench, poller, ibus.poll(ibus.CMD_VALUE, 1), len(expect))
    assert poller.answer() == expect
    assert poller.answer_bytes()[0].start > end
    assert bench.contentions == []


@model_only("two programs at once; each runs alone on the RTL")
def test_ibus_servo_and_sensor_together(backend):
    """ibus_servo_rx on thread 0 and ibus_sensor on thread 1 from one image:
    a servo frame is taken while a sensor poll is answered."""
    bench = features(backend, pullups=0b1)
    src = bench.add(ServoSource("IN0", BIT))
    poller = bench.add(SensorPoller("BIDIR0", BIT))
    sensors = [(ibus.TYPE_EXTERNAL_VOLTAGE, 2, 12500), (0, 2, 0)]
    assert not set(SERVO_RX.words) & set(SENSOR.words)
    loom = start(backend, bench, [SERVO_RX.words, SENSOR.words, sensor_table(1, sensors)],
                 {0: TICK, 1: TICK}, [0, 1])
    a = slots(12)
    src.send(a, 1.0 * MS)
    bench.step(int(1.5 * MS))
    expect = [0x06, 0xA1, 0xD4, 0x30, 0x54, 0xFE]
    end = poll_and_listen(bench, poller, [0x04, 0xA1, 0x5A, 0xFF], len(expect))
    check_answer(bench, poller, end, expect)
    settle(bench, src)
    assert loom.pop_available(0) == [good(1)]
    assert memory(loom, CH, 14) == a
