"""L3 for the Apple II Disk II programs, on the model and the RTL.

``firmware/disk2_write.loom`` (WD = OUT0, WREQ = OUT1) writes one DOS 3.3
sector, 6-and-2 GCR, as a transition stream; ``firmware/disk2_read.loom``
(RD = IN0) frames disk bytes from the transitions by their top bit, finds
the address field asked for, decodes the data field and checks both
checksums. The reference is ``tools.protomodels.disk2``, written from
"Beneath Apple DOS" chapter 3 and dsk2woz.c: ``sector_stream`` lays a
sector out, ``frame`` is the hardware's read rule, ``find_sector`` is what
RWTS finds, ``Disk2Drive`` records the writer's transitions and
``FluxSource`` (from the MFM models) plays a cell stream onto the reader's
pin as short pulses.

Expected values come from the sources and SEMANTICS: a cell is 4 us
(Beneath Apple DOS: a bit every four cycles), 181.8 clocks at the
signed-off 45.45 MHz (tick 181 + 205/256); deadline-latched edges land on
their tick (6.10), so every interval between two transitions is k ticks,
k = 1, 2 or 3 (at most two 0 cells in a row, the 6-and-2 rule and the
self-sync), to within the one clock a fractional tick dithers.

RTL time: a whole sector is 3302 cells, about 600 k clocks; the RTL runs
one sector of each program (over the usual two-minute budget: the brief
asks for the real 4 us cell and a data checksum needs the whole data
field) and a short lost field (about 75 k clocks). Everything else runs
on the model only.
"""

import random

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import disk2 as D
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
IMEM = 512
CLOCK = 45.45e6                             # the signed-off clock
TICK = (181, 205)                           # 4 us at 45.45 MHz
CELL = D.CELL_S * CLOCK                     # 181.8 clocks
PAY = 0x180                                 # the writer's payload (header)


def program(name):
    return assemble_file(FIRMWARE / (name + ".loom"), isa=ISA, strict=True)


def disk2_bench(backend):
    """FIFOs, the deadline latch and the data memory; the RTL has them all
    and ``RtlBench`` takes neither keyword."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD", "BE", "DMEM"), imem_words=IMEM)
    return backend.bench()


def pack(data):
    """Two bytes a word, the first in the high half (writer header)."""
    return [(data[i] << 8) | data[i + 1] for i in range(0, len(data), 2)]


def payload(kind, seed=1):
    if kind == "count":
        return [i & 0xFF for i in range(256)]
    if kind == "zeros":
        return [0] * 256
    r = random.Random(seed)
    return [r.randrange(256) for _ in range(256)]


# ------------------------------------------------------------------- writer
def write_sector(backend, data, vts=(254, 17, 5), tick=TICK, clock=CLOCK):
    """Write one sector; returns the drive model and the report word."""
    bench = disk2_bench(backend)
    drive = bench.add(D.Disk2Drive("OUT0", "OUT1"))
    loom = backend.loom(bench, isa=ISA)
    image = dict(program("disk2_write").words)
    image.update({PAY + i: w for i, w in enumerate(pack(data))})
    loom.load(image)
    loom.run(0)
    v, t, s = vts
    loom.push(0, list(tick) + [(v << 8) | t, s, PAY])
    cell = D.CELL_S * clock
    budget = int(cell * (3302 + 200)) + 60000
    done = bench.run_until(lambda: len(drive.req_edges) >= 2, budget,
                           every=int(64 * cell))
    assert done, "WRITE REQUEST never went off"
    (report,) = loom.pop(0, 1)
    assert loom.badop() == 0
    return drive, report


def check_written(drive, data, vts, clock):
    """Every interval k cells to within a clock, k in 1..3; the cells those
    of the model's sector from its first 1 to its last; RWTS's reading of
    them finds the sector with both checksums good."""
    cell = D.CELL_S * clock
    assert drive.outside == 0
    assert [g for _, g in drive.req_edges] == [0, 1]
    on, off = drive.req_edges[0][0], drive.req_edges[1][0]
    assert drive.edges[0] - on >= cell - 1           # one cell before the first
    for d in drive.intervals():
        k = round(d / cell)
        assert k in (1, 2, 3) and abs(d - k * cell) <= 1, (d, k)
    want = D.stream_cells(D.sector_stream(*vts, data))
    first, last = want.index(1), len(want) - 1 - want[::-1].index(1)
    got = drive.cells(clock)
    assert got == want[first:last + 1]
    assert off - drive.edges[-1] >= (len(want) - 1 - last) * cell - 1
    found = D.find_sector(D.frame(got), vts[1], vts[2])
    assert found == {"volume": vts[0], "data": list(data), "status": 0}


def report_word(data, vts):
    v, t, s = vts
    return ((v ^ t ^ s) << 8) | D.six_bit_values(data)[341]


def test_disk2_write_sector(backend):
    """A whole DOS 3.3 sector at the real 4 us cell, random payload."""
    data = payload("random", seed=5)
    drive, report = write_sector(backend, data)
    check_written(drive, data, (254, 17, 5), CLOCK)
    assert report == report_word(data, (254, 17, 5))


@model_only("a second whole sector: the RTL writes one")
@pytest.mark.parametrize("kind", ["count", "zeros"])
def test_disk2_write_more_sectors(backend, kind):
    """A count and all zeros (the chain then is mostly 0, the table's
    first entry), other volume, track and sector numbers."""
    data = payload(kind)
    vts = (1, 34, 15)
    drive, report = write_sector(backend, data, vts)
    check_written(drive, data, vts, CLOCK)
    assert report == report_word(data, vts)


@model_only("50 MHz, the same program with a 200-clock tick")
def test_disk2_write_at_50mhz(backend):
    data = payload("random", seed=9)
    drive, _ = write_sector(backend, data, (254, 0, 0), tick=(200, 0), clock=50e6)
    check_written(drive, data, (254, 0, 0), 50e6)


# ------------------------------------------------------------------- reader
UNIT = (22, 186)                            # 0.5 us, a cell / 8, at 45.45 MHz
PULSE = 45                                  # 1 us read pulses (unchecked width)


def read_sector(backend, cells, cmds, clock=CLOCK, unit=UNIT, jitter=0.0,
                seed=1, expect=129):
    """Run the reader on thread 0, give it its commands, play ``cells`` on
    IN0 as one pulse a 1 and return the words it reports."""
    cell = D.CELL_S * clock
    bench = disk2_bench(backend)
    flux = bench.add(D.FluxSource("IN0", pulse=PULSE))
    loom = backend.loom(bench, isa=ISA)
    loom.load(program("disk2_read"))
    loom.run(0)
    loom.push(0, list(unit) + list(cmds))
    start = bench.cycle + 2000
    times = flux.send(cells, cell, start, jitter=jitter, seed=seed)
    bench.step(int(times[-1] + 8 * cell) - bench.cycle)
    got = []
    for _ in range(400):
        got += loom.pop_available(0)
        if len(got) >= expect:
            break
        bench.step(2000)
    assert loom.badop() == 0
    return got


def expected(cells, track, sector):
    """The report RWTS's reading of ``cells`` gives (reader header)."""
    found = D.find_sector(D.frame(cells), track, sector)
    return [(found["status"] << 8) | found["volume"]] + pack(found["data"])


def short_sector(vts, data, edit=None):
    """A sector with the shortest gaps [BAD] allows (five syncs), ``edit``
    (index into the sector's bytes from the first, value) applied."""
    stream = D.sector_stream(*vts, data, gap1=5, gap2=5, gap3=5)
    if edit is not None:
        k, v = edit
        stream[k] = (v, 8)
    return stream


CK = 5 + 14 + 5 + 3 + 342                   # the data checksum byte's index


def test_disk2_read_bad_data_checksum(backend):
    """The real 4 us cell; the data field's checksum byte replaced by
    another table byte: status 1, the 256 bytes as decoded, volume 254."""
    data = payload("random", seed=3)
    good = D.encode_6_and_2(data)[342]
    other = D.TRANSLATE[(D.INVERSE[good] + 1) & 63]
    cells = D.stream_cells(short_sector((254, 17, 5), data, (CK, other)))
    got = read_sector(backend, cells, [(17 << 8) | 5])
    assert got == expected(cells, 17, 5)
    assert got[0] == (1 << 8) | 254 and got[1:] == pack(data)


@model_only("a whole good sector with jitter: the RTL reads the bad-checksum one")
@pytest.mark.parametrize("jitter", [0.0, 0.15])
def test_disk2_read_finds_its_sector(backend, jitter):
    """Three sectors: sector 5 with its address checksum broken, sector 3,
    then sector 5. The reader skips the first two and reads the third:
    status 0. Jitter 0.15 moves every transition by up to 0.15 cell (0.6
    us) either way, so an interval by up to 0.3 cell (1.2 us), inside the
    reader's window of half a cell less the unit, 1.5 us (header). At 0.2
    (an interval off by up to 1.6 us) the model run of this scenario gave
    status 1, a checksum error: the window is the limit the header states."""
    data = payload("random", seed=11)
    bad = short_sector((7, 9, 5), [0] * 256, (5 + 9, 0xFF))   # checksum odd byte
    cells = D.stream_cells(bad + short_sector((7, 9, 3), [1] * 256)
                           + short_sector((7, 9, 5), data))
    got = read_sector(backend, cells, [(9 << 8) | 5], jitter=jitter, seed=4)
    assert got == [7] + pack(data)


@model_only("50 MHz: unit 25 clocks")
def test_disk2_read_at_50mhz(backend):
    data = payload("count")
    cells = D.stream_cells(short_sector((254, 0, 0), data))
    got = read_sector(backend, cells, [0], clock=50e6, unit=(25, 0), jitter=0.15)
    assert got == [254] + pack(data)


@model_only("error statuses: model")
def test_disk2_read_bad_byte_and_epilogue(backend):
    """A data byte replaced by D5 (not in the table): status 2 (and 1, the
    chain is broken); the epilogue's DE replaced: status 4."""
    data = payload("random", seed=2)
    cells = D.stream_cells(short_sector((254, 1, 2), data, (5 + 14 + 5 + 3 + 100, 0xD5)))
    got = read_sector(backend, cells, [(1 << 8) | 2])
    assert got == expected(cells, 1, 2) and got[0] >> 8 == 3
    cells = D.stream_cells(short_sector((254, 1, 2), data, (CK + 1, 0xDF)))
    got = read_sector(backend, cells, [(1 << 8) | 2])
    assert got == [(4 << 8) | 254] + pack(data)


def test_disk2_read_lost_field(backend):
    """The stream stops 20 bytes into the data field: after 3.5 cells with
    no transition the reader reports status 8, the volume, no words. The
    short RTL scenario (about 1.6 ms of line), the gate-level candidate."""
    stream = short_sector((33, 4, 6), payload("count"))[:5 + 14 + 5 + 3 + 20]
    got = read_sector(backend, D.stream_cells(stream), [(4 << 8) | 6], expect=1)
    assert got == [(8 << 8) | 33]


@model_only("writer to reader through the model's cell stream")
def test_disk2_write_then_read(backend):
    """What disk2_write wrote, played back to disk2_read with jitter 0.1:
    the same 256 bytes, status 0."""
    data = payload("random", seed=21)
    drive, _ = write_sector(backend, data, (100, 20, 12))
    got = read_sector(backend, [0] * 8 + drive.cells(CLOCK), [(20 << 8) | 12],
                      jitter=0.1)
    assert got == [100] + pack(data)


# -------------------------------------------------------------------- model
def test_disk2_model_table_follows_the_rule():
    """The 64 bytes of dsk2woz's table are exactly the bytes [BAD]'s rule
    allows as this model reads it (top bit, at most one pair of 0s, two
    adjacent 1s below bit 7); D5 and AA are not among them. [BAD] counts 69
    bytes before taking out D5, AA and three more: the reading here is
    stricter and lands on the table itself."""
    rule = [b for b in range(256) if D.valid_by_rule(b)]
    assert rule == sorted(D.TRANSLATE) == list(D.TRANSLATE)
    assert 0xD5 not in rule and 0xAA not in rule


def test_disk2_model_round_trip_and_framing():
    """6-and-2 and 4-and-4 invert; a sector framed by the top-bit rule
    gives back its bytes, sync bytes included; no more than two 0 cells in
    a row anywhere."""
    for seed in range(5):
        data = payload("random", seed)
        assert D.decode_6_and_2(D.encode_6_and_2(data)) == (data, 0)
        stream = D.sector_stream(254, seed, 15 - seed, data)
        cells = D.stream_cells(stream)
        assert D.frame(cells) == [b for b, _ in stream]
        assert "000" not in "".join(map(str, cells))
    for v in range(256):
        assert D.from_four_and_four(*D.four_and_four(v)) == v


# ----------------------------------------------------------------- assembly
@pytest.mark.parametrize("name,words", [("disk2_write", 265), ("disk2_read", 330)])
def test_disk2_assembles_strict_and_staged_clean(name, words):
    """--strict and --staged-edges with no diagnostic at all. The writer's
    pairs are proved at a 181-clock tick (4 us at 45.45 MHz, rounded down);
    the reader has no WAITD. Both spill past a quarter and run alone
    (headers): the writer's code ends below AUX (0x110), the reader's below
    BUF (0x154)."""
    prog = assemble_file(FIRMWARE / (name + ".loom"), isa=ISA, strict=True,
                         staged_check=True)
    assert prog.diagnostics == [] and list(prog.threads) == [0]
    assert len(prog.words) == words
    rep = prog.deadlines[0]
    if name == "disk2_write":
        assert max(prog.words) < 0x110
        assert rep.period == 181 and rep.pairs
        assert not rep.unbounded and not rep.infeasible and rep.worst_slack >= 5
    else:
        assert max(prog.words) < 0x154
        assert rep.pairs == []
