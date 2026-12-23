"""L3 for firmware/vitc_enc.loom: vertical interval time code (VITC,
Recommendation ITU-R BR.780-2 6.15 to 6.20) on composite_ntsc's raster.

``tools.protomodels.vitc.VitcMonitor`` watches the pins: it is
``CompositeMonitor`` (SMPTE 170M: every sync pulse, the fields, the
interlace, no white in the blanking except the code word on lines 14 and
277) and it reads the word off those lines the way an NRZ reader must,
from each group's sync fall (6.17), then checks the word: nine "1 0" sync
pairs (6.16.5), the CRC (6.16.6, X^8 + 1), the field flag (6.16.4.1), the
bit period against 1/(115 fH) +-2 % (6.18), every edge within 50 ns of a
uniform grid (the model's choice), and the window of 6.19.1.

The program runs at composite_ntsc's 50 MHz board clock (its tick and
counts are for 50 MHz), not at the signed-off 45.45 MHz: the whole raster
is counted in its ticks.

On the RTL one scenario runs, from the program's start to the H reference
of line 15 of the first field (24 sync pulses, about 2.3 ms simulated
with the host load, 22 s of Icarus): the host's start time on line 14 of
field 1. Line 14 is the 14th line of the
field, so no scaling or shortcut is needed to reach it, and the bits go
out at the real rate. Field 2 (line 277) and the frame count need 17 ms
and more, so they run on the model only: two and a half frames from
23:59:59:28, through the wrap to 00:00:00:00, every field's word read and
checked.

Expected values come from BR.780-2 (the word, the CRC, the field flag,
the timing), LTC's time fields (``ltc.py``) and the program header's host
contract, never from what the model or the RTL happens to do.
"""

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels.composite import CLOCK, HALVES, LINE_S, VI_PULSES
from tools.protomodels.ltc import R30, Time, frame_bits, words
from tools.protomodels.vitc import (BITS, EDGE_TOL_S, END_MARGIN_S, FIELD_FLAG,
                                    START_MIN_S, TE_S, TE_TOL, WORD_S, VitcMonitor,
                                    code_word, crc_byte, crc_ok, data_bytes,
                                    time_words, vitc_index, window_ok, word_of)
from tools.tests.fw_backend import model_only

ISA = load()
PROGRAM = REPO / "firmware" / "vitc_enc.loom"
BOOT = 6000                         # clocks of host load before RUN, at most
USER = 0x8421FEDC                   # user groups 1 .. 8, all eight nonzero
START = Time(12, 34, 56, 27)
WRAP = Time(23, 59, 59, 28)


def ffmpeg_crc(line):
    """FFmpeg libavfilter/vf_readvitc.c ``get_vitc_crc`` (lines 64 to 80),
    transcribed: the CRC byte from the eight data bytes."""
    m = 0xFF
    crc = 0x01 | (line[0] << 2) & m
    crc ^= (line[0] >> 6) | 0x04 | (line[1] << 4) & m
    crc ^= (line[1] >> 4) | 0x10 | (line[2] << 6) & m
    crc ^= (line[2] >> 2) | 0x40
    crc ^= line[3]
    crc ^= 0x01 | (line[4] << 2) & m
    crc ^= (line[4] >> 6) | 0x04 | (line[5] << 4) & m
    crc ^= (line[5] >> 4) | 0x10 | (line[6] << 6) & m
    crc ^= (line[6] >> 2) | 0x40
    crc ^= line[7]
    crc ^= 0x01
    return ((crc >> 2) | (crc << 6)) & m


def vitc_bench(backend):
    """A bench whose chip has the latch (6.10), the FIFOs and LD/ST."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD", "DMEM"), imem_words=512)
    return backend.bench()


def boot(backend, start=START, user=USER):
    bench = vitc_bench(backend)
    mon = bench.add(VitcMonitor())
    loom = backend.loom(bench, isa=ISA)
    loom.load(assemble_file(PROGRAM, isa=ISA, strict=True))
    ws = time_words(start, user)
    loom.push(0, ws)
    loom.run(0)
    return bench, mon, loom, ws


def run_pulses(bench, mon, count):
    budget = BOOT + int((count + 4) * LINE_S * CLOCK)
    assert bench.run_until(lambda: len(mon.pulses) >= count, budget, every=256), \
        "only %d pulses in %d clocks: %s" % (len(mon.pulses), budget, mon.report())


def run_fields(bench, mon, fields, lines):
    """Run until field index ``fields`` has ``lines`` H syncs after its
    vertical interval."""
    budget = BOOT + int((fields * HALVES / 2 + lines + 12) * LINE_S * CLOCK)

    def done():
        return len(mon.fields) > fields and sum(
            1 for p in mon.pulses[-(lines + VI_PULSES + 4):]
            if p.field == fields and p.kind == "H") >= lines
    assert bench.run_until(done, budget, every=1024), mon.report()


def check_raster(mon, loom):
    assert mon.violations == [], mon.report()
    assert mon.bad_level == 0
    t = mon.timing()
    assert abs(t["ppm"]) <= t["ppm_limit"] and t["jitter_ns"] <= 25, t
    assert loom.badop() == 0


def check_word(v, ws, flag):
    """The word read is the one BR.780-2 makes of the host's words and the
    field flag, on time."""
    assert v.word == word_of(ws, flag), (data_bytes(v.word), data_bytes(word_of(ws, flag)))
    assert v.crc_ok and v.field_flag == flag
    assert all(v.word[10 * g] == 1 and v.word[10 * g + 1] == 0 for g in range(9))
    assert abs(v.te_s / TE_S - 1) <= TE_TOL                     # 6.18
    assert v.worst_s <= EDGE_TOL_S
    assert window_ok(v), (v.start_s, v.end_margin_s)            # 6.19.1


# ---------------------------------------------------------------- no backend
def test_vitc_program_assembles_strict_with_no_diagnostic():
    """No diagnostic, every deadline pair proved; 254 words in threads 0
    and 1's quarters (header), threads 2 and 3 free."""
    prog = assemble_file(PROGRAM, isa=ISA, strict=True)
    assert prog.diagnostics == []
    assert sorted(prog.threads) == [0]
    assert len(prog.words) == 254 and max(prog.words) < 0x100
    rep = prog.deadlines[0]
    assert rep.pairs and not rep.unbounded and not rep.infeasible
    assert rep.worst_slack >= 2          # covers the .tick 2 rounding (header)


def test_vitc_model_crc_against_ffmpeg_and_the_division():
    """6.16.6: the CRC of X^8 + 1 over bits 0 .. 81 leaves the whole word
    divisible; it equals vf_readvitc.c's get_vitc_crc on the data bytes, and
    each CRC bit is the parity of the bits 8 apart before it (bit 82 = 74 ^
    66 ^ .. ^ 2)."""
    import random
    r = random.Random(2026)
    for _ in range(500):
        d = [r.randrange(256) for _ in range(8)]
        data = [(d[n // 8] >> (n % 8)) & 1 for n in range(64)]
        flag = r.randrange(2)
        w = code_word(data, flag)
        b = data_bytes(w)
        assert crc_ok(w) and b[8] == ffmpeg_crc(b[:8]) == crc_byte(b[:8])
        for j in range(8):
            assert w[82 + j] == sum(w[i] for i in range((j + 2) % 8, 82, 8)) % 2
        bad = list(w)
        bad[r.randrange(BITS)] ^= 1
        assert not crc_ok(bad)


def test_vitc_model_layout_matches_br780():
    """Tables 6 to 8 against LTC's places: the time digits, drop and colour
    flags (14, 15), field flag (35, LTC's polarity bit 27), BGF0..2 (55, 74,
    75); 90 bits of 1/(115 fH) are Figure 4a's 49.739 us."""
    assert [vitc_index(n) for n in (0, 8, 10, 11, 16, 24, 27, 32, 40, 43, 48, 56, 58, 59)] == \
        [2, 12, 14, 15, 22, 32, 35, 42, 52, 55, 62, 72, 74, 75]
    assert FIELD_FLAG == vitc_index(27) == 35
    assert abs(WORD_S - 49.739e-6) < 0.5e-9
    assert abs(LINE_S - START_MIN_S - END_MARGIN_S - WORD_S) > 0      # room on the line
    ws = time_words(START, USER)
    assert ws == words(frame_bits(START, R30, USER, fix_polarity=False))
    w = word_of(ws, 1)
    b = data_bytes(w)
    # vf_readvitc.c make_vitc_tc_string: hh mm ss ff from the bytes
    assert (b[7] & 3) * 10 + (b[6] & 15) == 12 and (b[5] & 7) * 10 + (b[4] & 15) == 34
    assert (b[3] & 7) * 10 + (b[2] & 15) == 56 and (b[1] & 3) * 10 + (b[0] & 15) == 27
    assert b[3] & 0x08                                                  # the field flag


# ---------------------------------------------------------------- the RTL
def test_vitc_line14_field1(backend):
    """From the start to line 15: the raster clean, line 14 of field 1 the
    host's start time 12:34:56:27 with its user bits, field flag 0, a good
    CRC, BR.780-2's timing; line 13 and 15 blank."""
    bench, mon, loom, ws = boot(backend)
    run_pulses(bench, mon, VI_PULSES + 6)
    check_raster(mon, loom)
    assert len(mon.fields) == 1 and mon.fields[0].parity == 1
    v = mon.read(0)
    check_word(v, ws, 0)
    assert v.time == START
    refs = mon.line_refs(0)
    assert not any(refs[13] <= s < refs[14] or refs[15] <= s for s in mon.white_s)


# ---------------------------------------------------------------- the model
@model_only("5 M clocks, about 45 minutes of Icarus; the RTL runs line 14 of field 1")
def test_vitc_frames_count_through_midnight(backend):
    """Two and a half frames from 23:59:59:28: every field's word (lines 14
    and 277) read off the pins; both fields of a frame the same time with
    field flags 0 and 1 (6.16.4.1); the time steps once a frame, 30 frames
    a second without drop frame, through 23:59:59:29 to 00:00:00:00; the
    user bits pass; the raster clean, the bars on every picture line."""
    bench, mon, loom, ws = boot(backend, WRAP)
    run_fields(bench, mon, 4, lines=6)              # field 5's line 14 has run
    check_raster(mon, loom)
    assert [f.parity for f in mon.fields] == [1, 2, 1, 2, 1], mon.report()
    got = mon.words_read()
    assert [(v.field, v.line) for v in got] == [(0, 14), (1, 277), (2, 14), (3, 277), (4, 14)]
    t = WRAP
    for v in got:
        flag = v.field % 2
        check_word(v, time_words(t, USER), flag)
        assert v.time == t
        if flag:
            t = t.next(R30)
    assert got[-1].time == Time(0, 0, 0, 0)
    assert all(not v.data[10] for v in got)          # drop flag stays 0
    one, two = mon.picture(0), mon.picture(1)
    assert sorted(one) == list(range(21, 263)) and sorted(two) == list(range(284, 526))


@model_only("one frame and a half, 2.6 M clocks")
def test_vitc_bit_cells_against_br780(backend):
    """At the real rate, field 1 and field 2: the bit period measured from
    the sync falls is 1/(115 fH) +-2 % (6.18), every edge within 50 ns of
    the uniform grid, bit 0 no earlier than 10.0 us after H and bit 89 ending
    2.1 us or more before the next H (6.19.1); the word on the pins is
    centred in that window within a tick."""
    bench, mon, loom, ws = boot(backend)
    run_fields(bench, mon, 1, lines=6)
    check_raster(mon, loom)
    for f, line in ((0, 14), (1, 277)):
        v = mon.read(f)
        assert v.line == line
        check_word(v, ws, f)
        slack_lo = v.start_s - START_MIN_S
        slack_hi = v.end_margin_s - END_MARGIN_S
        assert slack_lo > 0 and slack_hi > 0
        assert abs(slack_lo - slack_hi) < 2 * 511 / 256 / CLOCK + 20e-9
