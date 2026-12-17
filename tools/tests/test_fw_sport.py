"""L3-SPORT on the model and the RTL: firmware/sport_sensor.loom and
sport_poller.loom (FrSky S.Port, SmartPort).

S.Port: one wire, inverted UART 8N1 at 57600 baud (idle low); the poller
sends 0x7E and an ID byte (a 5-bit physical ID and three check bits), the
polled sensor answers with 8 bytes (frame type 0x10, data ID and value
low byte first, a checksum), 0x7E and 0x7D stuffed as 0x7D, b ^ 0x20.
``tools.protomodels.sport`` is the reference model (check bits, packet,
checksum, stuffing, a wire decoder, a poller and a sensor), written from
the Betaflight, EdgeTX and FrSky S-Port library sources its docstring
cites. Expected values come from those sources through the model, from
the programs' headers (the INQ words, the record layout, the answer
delay, the windows) and from SEMANTICS (slots of 4 clocks, the two-flop
input synchroniser, the tick restart on a TICK_INT write), never from
what the model or the RTL did.

Clocks. Every scenario runs at the chip's signed-off clock, 45.45 MHz
(22 ns), and the real rate, 57600 baud: a bit is 789.14 clocks. The
sensor's tick is half a bit (TICK_INT 394, TICK_FRAC 146), the poller's
an eighth (98, 164); both programs' deadline pairs are proved for those
ticks (floors 80 and 48 clocks), so they meet their timing at 45.45 MHz.

The bench has no pull-up on the wire: a released wire reads low, the
S.Port idle level. The two programs sit on BIDIR0 (sensor) and BIDIR1
(poller); the two-thread scenario joins those pads with a board wire.

The RTL runs three scenarios: the sensor answering a poll whose value
needs stuffing (every bit time measured), the poller with a model sensor
that answers and a silent ID (a record and a timeout, the interval
measured), and the poller and the sensor on two threads through the
wire. The rejections, the rate errors, the update path, the bad checksum
and the late answer run on the model only.

Every body that takes a ``backend`` (``tools/tests/fw_backend.py``) runs
on the golden model under pytest and on the RTL under ``test/test_fw.py``.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import sport
from tools.protomodels.bench import Model, pad_of
from tools.protomodels.sport import SportPoller, SportSensor, SportWire
from tools.tests.fw_backend import model_only

ISA = load()
IMEM = 512
FW = REPO / "firmware"
SENSOR = assemble_file(FW / "sport_sensor.loom", isa=ISA, imem_words=IMEM, strict=True)
POLLER = assemble_file(FW / "sport_poller.loom", isa=ISA, imem_words=IMEM, strict=True)

CLOCK = 1e9 / 22                # 45.45 MHz, the signed-off clock
BIT = CLOCK / sport.BAUD        # 789.14 clocks
S_TICK = (394, 146)             # sport_sensor: half a bit (header)
P_TICK = (98, 164)              # sport_poller: an eighth of a bit (header)
P_TICK_CLOCKS = 98 + 164 / 256
ANSW, GAPW = 320, 80            # sport_poller's windows, ticks (header)
TIMEOUT, CKERR, BROKEN = 0x20, 0x40, 0x80   # record status bits (header)
# Edge placement (SEMANTICS 2 and 4): a SHO lands 0 to 3 clocks after its
# tick's slot grid point, a fractional tick sits within a clock of the
# ideal grid: 4 clocks either way against an edge of the same grid.
EDGE = 4
# The sensor's answer delay (its header: the start edge half a bit after
# the end of the ID byte's stop bit), plus what SEMANTICS adds: the start
# edge reaches the thread through the two-flop synchroniser and a WAITP
# (up to 1 + 1 + 4 clocks), the TICK_INT write commits 4 + 2 clocks
# later, and the answer's SHO lands 6 to 9 clocks after its tick, plus a
# clock for the fractional tick: 0 to 23 clocks late.
DELAY_LATE = 23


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


def halves(value):
    return [value & 0xFFFF, (value >> 16) & 0xFFFF]


# ============================================================ sport_sensor
def boot_sensor(backend, ident, data_id, value, bit=BIT):
    """sport_sensor on thread 0 with a model poller on BIDIR0, configured."""
    bench = features(backend)
    poller = bench.add(SportPoller("BIDIR0", bit))
    loom = start(backend, bench, [SENSOR.words], {0: S_TICK}, [0])
    loom.push(0, [ident, data_id] + halves(value))
    bench.step(int(2 * BIT))
    return bench, loom, poller


def poll_and_listen(bench, poller, id_byte, n):
    """Poll ``id_byte``; run until ``n`` answer bytes have come or the
    time they would take has passed, then the last stop bit."""
    end = poller.poll(id_byte)
    budget = int(end - bench.cycle + (10 * n + 3) * BIT)
    bench.run_until(lambda: len(poller.answer_bytes()) >= n, budget, every=200)
    bench.step(int(2 * BIT))
    return end


def check_answer(bench, poller, end, pkt):
    """The answer is ``pkt`` stuffed, framed, back to back on one bit grid
    (every edge within EDGE of it), starting half a bit after the poll's
    stop bit (0 to DELAY_LATE clocks late), with the wire released after
    it and never driven both ways."""
    wire = poller.answer_bytes()
    assert [b.value for b in wire] == sport.stuff(pkt)
    assert all(b.framing_ok for b in wire)
    assert poller.answer() == (pkt, True)
    delay = wire[0].start - end
    assert 0.5 * BIT <= delay <= 0.5 * BIT + DELAY_LATE, delay
    for b in wire:
        offs = poller.wire.edge_offsets(wire[0], b)
        assert all(abs(o) <= EDGE for o in offs), offs
    assert bench.contentions == []
    assert bench.lines.uio_oe & 1 == 0


def test_sensor_answers_a_poll_with_stuffing(backend):
    """Physical ID 3 (ID byte 0x83), data ID 0x0210, value 0x7D7E0105: the
    answer is 10 10 02 05 01 7D 5E 7D 5D and the checksum (12 bytes with
    the stuffing), every edge on the 57600-baud grid, the start half a
    bit after the poll."""
    pkt = sport.packet(0x0210, 0x7D7E0105)
    bench, loom, poller = boot_sensor(backend, 3, 0x0210, 0x7D7E0105)
    end = poll_and_listen(bench, poller, sport.phys_id(3), len(sport.stuff(pkt)))
    assert sport.phys_id(3) == 0x83
    check_answer(bench, poller, end, pkt)
    assert loom.badop() == 0


@model_only("rejections; the RTL scenario runs the same receiver")
def test_sensor_ignores_other_ids_and_bad_check_bits(backend):
    """Polls for ID 4, for ID 3 with b7 flipped, for ID 3 without check
    bits, and an ID byte 0x83 after 0x55 instead of 0x7E: silence
    (nothing on the wire for 30 bits after each). Then a good poll is
    answered."""
    pkt = sport.packet(0x0110, 1234)
    bench, loom, poller = boot_sensor(backend, 3, 0x0110, 1234)
    for byte in (sport.phys_id(4), 0x83 ^ 0x80, 0x03):
        poll_and_listen(bench, poller, byte, 1)
        bench.step(int(30 * BIT))
        assert poller.answer_bytes() == []
    poller.queue([0x55, 0x83], bench.cycle + 1)
    bench.step(int(52 * BIT))
    assert poller.wire.values(after=bench.cycle - int(52 * BIT)) == [0x55, 0x83]
    end = poll_and_listen(bench, poller, 0x83, len(sport.stuff(pkt)))
    check_answer(bench, poller, end, pkt)


@model_only("the update path; the RTL scenario answers from the first value")
def test_sensor_takes_an_update_between_polls(backend):
    """A poll answers value A; the host pushes data ID 0x0600 and value
    0x7E7D7E7D (all four bytes stuffed); the next poll answers them."""
    bench, loom, poller = boot_sensor(backend, 20, 0x0100, 0x00012345)
    pkt = sport.packet(0x0100, 0x00012345)
    end = poll_and_listen(bench, poller, sport.phys_id(20), len(sport.stuff(pkt)))
    check_answer(bench, poller, end, pkt)
    loom.push(0, [0x0600] + halves(0x7E7D7E7D))
    bench.step(int(20 * BIT))
    pkt = sport.packet(0x0600, 0x7E7D7E7D)
    end = poll_and_listen(bench, poller, sport.phys_id(20), len(sport.stuff(pkt)))
    check_answer(bench, poller, end, pkt)


@model_only("rate errors; the RTL scenarios run at the nominal rate")
@pytest.mark.parametrize("error", [-0.02, 0.02])
def test_sensor_follows_a_poller_off_rate(backend, error):
    """A poller 2 % slow or fast: the sensor locks to each start edge and
    still answers (at its own, nominal, rate), after the poller's stop
    bit has ended, with no contention."""
    pkt = sport.packet(0xF101, 0x80FF7E01)
    bench, loom, poller = boot_sensor(backend, 27, 0xF101, 0x80FF7E01, bit=BIT * (1 + error))
    end = poll_and_listen(bench, poller, sport.phys_id(27), len(sport.stuff(pkt)))
    wire = poller.answer_bytes()
    assert poller.answer() == (pkt, True)
    assert wire[0].start > end
    assert bench.contentions == []


# ============================================================ sport_poller
def boot_poller(backend, sensors, mask, interval):
    """sport_poller on thread 1 with model sensors on BIDIR1, configured;
    ``wire`` decodes everything on the wire at the nominal rate."""
    bench = features(backend)
    wire = bench.add(SportWire("BIDIR1", BIT))
    for s in sensors:
        bench.add(s)
    loom = start(backend, bench, [POLLER.words], {1: P_TICK}, [1])
    loom.push(1, [mask & 0xFFFF, (mask >> 16) & 0xFFFF, interval])
    return bench, loom, wire


def polls(wire):
    """The polls on the wire: (0x7E byte, ID byte) pairs back to back."""
    out, b = [], wire.bytes
    for i in range(len(b) - 1):
        if b[i].value == sport.START and abs(b[i + 1].start - b[i].start - 10 * BIT) <= EDGE:
            out.append((b[i], b[i + 1]))
    return out


def check_poll(poll, ident):
    """A poll: 0x7E and ``ident``'s ID byte, framed, every edge within
    EDGE of the 8-tick bit grid from its start edge."""
    first, idb = poll
    assert (first.value, idb.value) == (sport.START, sport.phys_id(ident))
    assert first.framing_ok and idb.framing_ok
    grid = 8 * P_TICK_CLOCKS
    for b in poll:
        offs = [(c - first.start) - round((c - first.start) / grid) * grid for c, _ in b.edges]
        assert all(abs(o) <= EDGE for o in offs), offs


def record(ident, pkt, flags=0):
    """sport_poller's four record words for an answer (header)."""
    return [(pkt[0] << 8) | flags | ident, pkt[1] | pkt[2] << 8,
            pkt[3] | pkt[4] << 8, pkt[5] | pkt[6] << 8]


def test_poller_polls_records_and_times_out(backend):
    """IDs 3 and 5 polled at an interval of 1200 ticks (150 bits, room
    for the longest answer): a model sensor on ID 3 answers data ID
    0x0300 value 0x127E7D00 (two bytes stuffed), ID 5 is silent. Records:
    ID 3's four words, then ID 5 with the timeout bit alone. On the wire:
    polls for 3 and 5 with every edge on the bit grid, their start edges
    exactly 1200 ticks apart (within EDGE), and no contention."""
    s3 = SportSensor("BIDIR1", BIT, 3, 0x0300, 0x127E7D00)
    bench, loom, wire = boot_poller(backend, [s3], 1 << 3 | 1 << 5, 1200)
    assert bench.run_until(lambda: len(polls(wire)) >= 2, int(200 * BIT), every=500)
    bench.step(int((20 + ANSW / 8 + 4) * BIT))
    got = polls(wire)
    for poll, ident in zip(got, (3, 5)):
        check_poll(poll, ident)
    assert abs(got[1][0].start - got[0][0].start - 1200 * P_TICK_CLOCKS) <= EDGE
    assert s3.polls == 1
    assert loom.pop(1, 5) == record(3, s3.packet()) + [5 | TIMEOUT]
    assert bench.contentions == []
    assert loom.badop() == 0


@model_only("error paths; the RTL scenario runs the good one")
def test_poller_flags_a_bad_checksum_and_a_broken_answer(backend):
    """ID 1's sensor sends a checksum one off: its record has the
    checksum bit and the data. ID 2's sensor answers at 0.8 times the
    bit time, so its bytes break: one word with the broken bit. ID 4
    answers well. Mask {1, 2, 4}, interval 1300; the host pops as the
    records come (the pushes wait for room, header)."""
    s1 = SportSensor("BIDIR1", BIT, 1, 0x0101, 0x11223344, corrupt=True)
    s2 = SportSensor("BIDIR1", BIT * 0.8, 2, 0x0202, 0x55667788, hear_clocks=BIT,
                     delay_bits=3)
    s4 = SportSensor("BIDIR1", BIT, 4, 0x0404, 0x99AABBCC)
    bench, loom, wire = boot_poller(backend, [s1, s2, s4], 0b10110, 1300)
    words = []

    def four_polls():
        words.extend(loom.pop_available(1))
        return len(polls(wire)) >= 4
    assert bench.run_until(four_polls, int(700 * BIT), every=5000)
    assert [p[1].value for p in polls(wire)] == [sport.phys_id(i) for i in (1, 2, 4, 1)]
    assert words[:4] == record(1, s1.packet(), CKERR)
    assert words[4] == 2 | BROKEN
    assert words[5:9] == record(4, s4.packet())
    assert bench.contentions == []


@model_only("rate errors; the RTL scenarios run at the nominal rate")
@pytest.mark.parametrize("error", [-0.02, 0.02])
def test_poller_takes_a_sensor_off_rate(backend, error):
    """A sensor 2 % slow or fast, its value stuffed: a good record."""
    s = SportSensor("BIDIR1", BIT * (1 + error), 9, 0x0700, 0x7D7D7E7E)
    bench, loom, wire = boot_poller(backend, [s], 1 << 9, 1300)
    assert bench.run_until(lambda: len(polls(wire)) >= 2, int(400 * BIT), every=1000)
    assert loom.pop_available(1)[:4] == record(9, s.packet())


@model_only("the scan over the whole mask")
def test_poller_scans_the_mask_in_order_and_wraps(backend):
    """Mask {0, 15, 16, 27, 31}, nobody answering, interval 600: polls
    for 0, 15, 16, 27, 31, 0, every one a timeout record, every start
    600 ticks after the last."""
    ids = (0, 15, 16, 27, 31)
    mask = sum(1 << i for i in ids)
    bench, loom, wire = boot_poller(backend, [], mask, 600)
    words = []

    def six_polls():
        words.extend(loom.pop_available(1))
        return len(polls(wire)) >= 6
    assert bench.run_until(six_polls, int(500 * BIT), every=5000)
    got = polls(wire)
    for poll, ident in zip(got, ids + (0,)):
        check_poll(poll, ident)
    for a, b in zip(got, got[1:]):
        assert abs(b[0].start - a[0].start - 600 * P_TICK_CLOCKS) <= EDGE
    assert words[:5] == [i | TIMEOUT for i in ids]


@model_only("an interval shorter than the answer")
def test_poller_polls_at_once_after_a_late_answer(backend):
    """Interval 400 ticks (50 bits), shorter than a poll and an answer:
    each next poll starts as soon as the record is pushed (the host pops
    at once): within 3 bits of the answer's last stop bit (header: the
    record, a scan of up to 32 mask bits, about 1.5 bits at 9 slots each,
    and the anchor 2 ticks on, the start edge 8 after it); records good."""
    s = SportSensor("BIDIR1", BIT, 6, 0x0606, 0x01020304)
    bench, loom, wire = boot_poller(backend, [s], 1 << 6, 400)
    words = []

    def three_polls():
        words.extend(loom.pop_available(1))
        return len(polls(wire)) >= 3
    assert bench.run_until(three_polls, int(500 * BIT), every=200)
    got = polls(wire)
    ans = [b for b in wire.bytes if got[0][1].start < b.start < got[1][0].start]
    gap = got[1][0].start - (ans[-1].start + 10 * BIT)
    assert 0 <= gap <= 3 * BIT, gap
    assert words[:8] == record(6, s.packet()) * 2


# ================================================ the two programs together
class Board(Model):
    """The S.Port wire between BIDIR0 (sport_sensor) and BIDIR1
    (sport_poller), one clock late: each pad is driven with the level the
    chip drives on the other, and is not driven while the other is
    released (the wire then reads low, as with no pull-up)."""

    def __init__(self):
        self.d0 = self.d1 = None

    def drive(self, drive, cycle):
        if self.d1 is not None:
            drive.set(pad_of("BIDIR0"), self.d1)
        if self.d0 is not None:
            drive.set(pad_of("BIDIR1"), self.d0)

    def observe(self, lines):
        oe, out = lines.uio_oe, lines.uio_out
        self.d0 = out & 1 if oe & 1 else None
        self.d1 = (out >> 1) & 1 if oe & 2 else None


def test_poller_to_sensor_on_two_threads_through_a_wire(backend):
    """sport_sensor (thread 0, ID 13, data ID 0x0400, value 0x7E00007D)
    and sport_poller (thread 1, mask {13}, interval 1300) in one image,
    the wire between their pads: one poll, the sensor's answer stuffed
    on the wire, the poller's record with the value, and no contention
    (the turn-around both ways is clean)."""
    pkt = sport.packet(0x0400, 0x7E00007D)
    bench = features(backend)
    bench.add(Board())
    wire = bench.add(SportWire("BIDIR1", BIT))
    assert not set(SENSOR.words) & set(POLLER.words)
    loom = start(backend, bench, [SENSOR.words, POLLER.words], {0: S_TICK, 1: P_TICK}, [0])
    loom.push(0, [13, 0x0400] + halves(0x7E00007D))
    loom.run([0, 1], exclusive=True)
    loom.push(1, [1 << 13, 0, 1300])
    n = 2 + len(sport.stuff(pkt))
    assert bench.run_until(lambda: len(wire.bytes) >= n, int(200 * BIT), every=500)
    bench.step(int(3 * BIT))
    assert wire.values() == [sport.START, sport.phys_id(13)] + sport.stuff(pkt)
    assert all(b.framing_ok for b in wire.bytes)
    assert loom.pop(1, 4) == record(13, pkt)
    assert bench.contentions == []
    assert loom.badop() == 0


# ============================================================ static checks
def test_check_bits_reproduce_the_library_table():
    """The model's check-bit formula against the 28 IDs of the FrSky
    S-Port library and Betaflight's four sensor IDs (sport.py)."""
    assert [sport.phys_id(i) for i in range(28)] == sport.SENSOR_IDS
    assert [sport.phys_id(i) for i in (27, 13, 20, 7)] == [0x1B, 0x0D, 0x34, 0x67]
    assert sport.packet_ok(sport.packet(0x0210, 0x7D7E0105))
    assert sport.unstuff(sport.stuff([0x7E, 0x7D, 0x20])) == ([0x7E, 0x7D, 0x20], True)


def test_sport_programs_assemble_strict_with_every_pair_proved():
    """--strict and no diagnostic; every pair proved for the .tick floors
    (80 and 48 clocks, under the 394.6 and 98.6 the programs run at,
    57600 baud at 45.45 MHz); the layouts the headers give, with no word
    shared (they run together)."""
    for prog, thread, period, size in ((SENSOR, 0, 80, 119), (POLLER, 1, 48, 159)):
        assert prog.diagnostics == []
        report = prog.deadlines[thread]
        assert report.period == period
        assert report.pairs and not report.infeasible and not report.unbounded
        assert report.worst_slack >= 0
        assert prog.threads[thread].size == size
    assert sorted(SENSOR.words) == list(range(0, 119))
    assert sorted(POLLER.words) == list(range(0x80, 0x80 + 159))
    assert (POLLER.symbols["MASKW"], POLLER.symbols["BUF"]) == (0x130, 0x138)
    assert S_TICK[0] >= 80 and P_TICK[0] >= 48
