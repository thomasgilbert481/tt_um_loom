"""L3-GBPRINTER on the model and the RTL: firmware/gbprinter_dev.loom (a
Game Boy Printer on the link port) and firmware/gbprinter_host.loom (the
console side, clock master) (D-035).

The printer (thread 1: SCK = IN2, SIN = IN3, SOUT = OUT2) answers
``tools.protomodels.gbprinter.GbConsole``; the host (thread 0: SCK = OUT0,
SOUT = OUT1, SIN = IN0) drives ``gbprinter.GbPrinter``; for two Loom
threads ``psx.Wire`` joins OUT0 to IN2, OUT1 to IN3 and OUT2 to IN0 (two
Loom threads never share a pin). IN0 idles high where nothing drives it,
the console's pull-up (Pan Docs: a disconnected master reads FFh).

What is expected comes from the sources ``protomodels.gbprinter`` cites
(Pan Docs "Game Boy Printer" [P] and "Serial Data Transfer" [S]; the
arduino-gameboy-printer-emulator [E]): the packet and its checksum, the
answer 81h and the status with bit 0 for a bad checksum, $00 on every
other byte, MSB first, data changing on the SCK fall and sampled on the
rise, SCK idling high, 8192 Hz; and from the program headers (the host
words), never from what the model or the RTL did.

Clock: every scenario runs at the signed-off 45.45 MHz (22 ns a clock).
Both programs' tick is 1.000 us (TICK_INT 45, TICK_FRAC 115). The real
port is slow (122 us a bit, a 650-byte data packet takes about 0.8 s), so
the RTL scenarios run a scaled bit time, stated in each: 2 us halves (250
kHz, near the Game Boy Color's 262 kHz fast clock, [S]) and 10 us between
bytes, with short data packets (one tile, 16 bytes, where a camera sends
640). One model scenario runs each program at the real rate, 8192 Hz, with
every clock edge checked against [S].
"""

import functools

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels.bench import CS_N_BIT
from tools.protomodels.gbprinter import (ACK, DATA, HALF_US, INIT, PRINT,
                                         STATUS, ST_BUSY, ST_SUM, ST_UNPROC,
                                         GbConsole, GbPrinter, band, check,
                                         packet, parse, reply, split)
from tools.protomodels.psx import Monitor, Wire
from tools.tests.fw_backend import model_only

ISA = load()
DEV = REPO / "firmware" / "gbprinter_dev.loom"
HOST = REPO / "firmware" / "gbprinter_host.loom"
US = 45.45                         # clocks per microsecond at 45.45 MHz
TICK = 45 + 115 / 256              # both programs' tick, clocks
HEAD, END, LOST = 0x2000, 0x4000, 0x0100     # printer program's words
STARTUP = 400
POLLS = 400_000
IDLE = CS_N_BIT | 0b1101           # IN0 pulled up; IN2 (SCK), IN3 idle high
#: SCK, SO (console out), SI (console in) as the monitor reads them
DEV_SIDE = dict(SCK="IN2", SO="IN3", SI="OUT2")
HOST_SIDE = dict(SCK="OUT0", SO="OUT1", SI="IN0")
PAIR_SIDE = dict(SCK="OUT0", SO="OUT1", SI="OUT2")
PAIR_WIRES = [("OUT0", "IN2"), ("OUT1", "IN3"), ("OUT2", "IN0")]
TILE = [0xFF, 0x00, 0x7E, 0xFF, 0x85, 0x81, 0x89, 0x83,
        0x93, 0x85, 0xA5, 0x8B, 0xC9, 0x97, 0x7E, 0xFF]   # one 2bpp tile
FAST = dict(half_us=2.0, gap_us=10.0, idle_us=50.0)    # the scaled RTL rate


@functools.lru_cache(maxsize=None)
def program(path):
    return assemble_file(path, isa=ISA, strict=True)


def bench_for(backend, **kwargs):
    if backend.name == "model":
        kwargs.update(features=("FIFO", "SETPD", "BE"), imem_words=512)
    return backend.bench(**kwargs)


def start(backend, *, dev=False, host=False, models=(), monitor=None, status=()):
    """Bench, Loom, monitor: the printer program on thread 1 (``status``
    words pushed before it runs) and/or the host on thread 0."""
    bench = bench_for(backend, ui_idle=IDLE)
    for m in models:
        bench.add(m)
    mon = bench.add(Monitor(monitor))
    loom = backend.loom(bench, isa=ISA)
    image = {}
    for on, path in ((host, HOST), (dev, DEV)):
        if on:
            assert not set(image) & set(program(path).words)
            image.update(program(path).words)
    loom.load(image)
    if dev:
        for w in status:
            loom.push(1, [w])
        loom.run(1)
        bench.step(STARTUP)
    if host:
        loom.run(0)
        bench.step(STARTUP)
    return bench, loom, mon


def dev_words(sent, status=0, lost=False):
    """The printer program's OUTQ words for one packet (header)."""
    p = parse(sent)
    return ([HEAD | p["comp"] << 8 | p["cmd"]] + p["data"]
            + [END | (LOST if lost else 0) | reply(sent, status)[-1]])


def wire(mon, *, us=US):
    """``gbprinter.check`` on the monitor: no violation."""
    result = check(mon.edges, us)
    assert result["violations"] == [], result["violations"][:4]
    return result


def done(bench, cond, cycles=2_000_000):
    assert bench.run_until(cond, cycles, every=256)


# ------------------------------------------------------------- the programs
def test_gbprinter_programs_assemble_strict_with_no_diagnostic():
    """L2-DEADLINE: both assemble under --strict with no diagnostic. The
    printer keeps no schedule (no pair: every wait is on the console's
    clock); every pair of the host is proved. 128 words in thread 1's
    quarter and the host's in thread 0's: they load together."""
    dev, host = program(DEV), program(HOST)
    assert dev.diagnostics == [] and host.diagnostics == []
    assert list(dev.threads) == [1] and len(dev.words) == 128
    assert list(host.threads) == [0] and len(host.words) <= 128
    assert all(128 <= a < 256 for a in dev.words)
    assert all(a < 128 for a in host.words)
    assert dev.deadlines[1].pairs == []
    rep = host.deadlines[0]
    assert rep.pairs and not rep.infeasible and not rep.unbounded
    assert rep.worst_slack >= 0 and rep.period == 45


def dev_timing_ok(result, half_us):
    """The printer's side against the sources: SI changes only in the low
    half ([E]: change on the fall), within 0.5 us of the fall (the header;
    the console samples half_us later)."""
    for b in result["bytes"]:
        assert all(lag <= 0.5 * US for lag in b["si_lag"]), b["si_lag"]
        assert 0.5 < half_us


# -------------------------------------------- the printer, model console
def test_gbprinter_dev_answers_a_model_console(backend):
    """Scaled rate (2 us halves, 10 us between bytes; module docstring).
    A stray 00h 88h, then INIT, a one-tile DATA packet (16 bytes, short
    where a camera sends 640) and, after the host sets 'unprocessed data'
    (08h), a STATUS packet with its checksum one too high. The printer
    sends 00h on every byte but the last two of each packet, then 81h and
    the status: 00h, 00h, then 09h (08h from the host, bit 0 the checksum
    error, [P]); the host gets each command, every data byte and the end
    word. The stray bytes are skipped (hunting for 88h 33h)."""
    con = GbConsole(US, **FAST)
    bench, loom, mon = start(backend, dev=True, models=[con], monitor=DEV_SIDE)
    p_init, p_data = packet(INIT), packet(DATA, TILE)
    con.send([0x00, 0x88] + p_init)
    con.send(p_data)
    want = dev_words(p_init) + dev_words(p_data)
    assert loom.pop(1, len(want), max_polls=POLLS) == want
    done(bench, lambda: not con.busy)
    loom.push(1, [ST_UNPROC])
    bench.step(1000)
    p_bad = packet(STATUS, bad=True)
    con.send(p_bad)
    assert loom.pop(1, 2, max_polls=POLLS) == dev_words(p_bad, ST_UNPROC)
    done(bench, lambda: not con.busy)
    assert con.got[0] == [0, 0] + reply(p_init)
    assert con.got[1] == reply(p_data)
    assert con.got[2] == reply(p_bad, ST_UNPROC)
    assert con.got[2][-2:] == [ACK, ST_UNPROC | ST_SUM]
    result = wire(mon)
    assert result["so"] == [0x00, 0x88] + p_init + p_data + p_bad
    dev_timing_ok(result, 2.0)
    assert bench.contention_free() and loom.badop() == 0


# ------------------------------------------------- the host, model printer
SEND, HALF, GAP, BADSUM = 0x1000, 0x2000, 0x3000, 0x0800   # host commands


def host_words(cmd, data=(), comp=0, bad=False):
    """The host program's INQ words for one packet (header)."""
    return [SEND | (BADSUM if bad else 0) | comp << 8 | cmd, len(data)] + list(data)


def host_timing_ok(result, h, g, late=False):
    """The host's side against the sources and its header: SCK halves of H
    ticks (staged edges: within one clock of H x 45.45), SO changing
    within 0.3 us of the fall ([E]: change on the fall), and the next
    byte's first fall H + G to H + G + 2 ticks after a byte's last rise
    (``late``: or later, a data byte the host pushed late; the header says
    a late byte stretches the gap). Returns the longest gap, in us."""
    bs = result["bytes"]
    for b in bs:
        falls, rises = b["falls"], b["rises"]
        assert len(falls) == len(rises) == 8
        for a, r in zip(falls, rises):
            assert abs(r - a - h * TICK) < 1, (a, r)
        for r, a in zip(rises, falls[1:]):
            assert abs(a - r - h * TICK) < 1, (r, a)
        assert all(lag <= 0.3 * US for lag in b["so_lag"]), b["so_lag"]
    longest = 0
    for b0, b1 in zip(bs, bs[1:]):
        gap = b1["falls"][0] - b0["rises"][-1]
        if gap < 1000 * US:                  # inside one packet
            assert (h + g) * TICK - 1 <= gap, gap
            assert late or gap <= (h + g + 2) * TICK + 1, gap
            longest = max(longest, gap / US)
    return longest


def pump(loom, feed, n_host, n_dev=0, polls=POLLS):
    """Feed ``feed`` into INQ[0] only as room frees up, while draining
    OUTQ[0] (``n_host`` words) and OUTQ[1] (``n_dev``)."""
    host, dev, idle = [], [], 0
    while feed or len(host) < n_host or len(dev) < n_dev:
        moved = False
        if feed:
            st = loom.fifo_status(0)
            free = st["depth"] - st["inq"]
            if free > 0:
                loom.push(0, feed[:free], check=False)
                feed, moved = feed[free:], True
        for t, got in ((0, host), (1, dev)):
            new = loom.pop_available(t)
            got += new
            moved = moved or bool(new)
        idle = 0 if moved else idle + 1
        assert idle < polls, (len(feed), host, dev)
    return host, dev


@model_only("the host's RTL run is the pair, which also sends a bad checksum")
def test_gbprinter_host_drives_a_model_printer(backend):
    """Scaled rate (H = 2, G = 10). The host sends INIT, a one-tile DATA
    packet and a STATUS packet with E set (checksum one too high) to a
    model printer that reports 'busy' (02h): it reports 8100h | 02h,
    8102h, then 8103h (bit 0, the checksum error, [P]); the printer parsed
    exactly the three packets, the last with a bad checksum."""
    prn = GbPrinter(US, state=ST_BUSY)
    bench, loom, mon = start(backend, host=True, models=[prn], monitor=HOST_SIDE)
    feed = ([HALF | 2, GAP | 10] + host_words(INIT) + host_words(DATA, TILE)
            + host_words(STATUS, bad=True))
    host, _ = pump(loom, feed, 3)
    assert host == [ACK << 8 | ST_BUSY, ACK << 8 | ST_BUSY,
                    ACK << 8 | ST_BUSY | ST_SUM]
    assert [(p["cmd"], p["data"], p["ok"]) for p in prn.packets] == [
        (INIT, [], True), (DATA, TILE, True), (STATUS, [], False)]
    result = wire(mon)
    sent = packet(INIT) + packet(DATA, TILE) + packet(STATUS, bad=True)
    assert result["so"] == sent
    assert result["si"][-2:] == [ACK, ST_BUSY | ST_SUM]
    host_timing_ok(result, 2, 10)
    assert bench.contention_free() and loom.badop() == 0


@model_only("no printer at all; the RTL runs the pair")
def test_gbprinter_host_with_no_printer_reads_ffff(backend):
    """Pan Docs' detection packet (88 33 0F 00 00 00 0F 00, then 00h 00h)
    with nothing on SIN: the pull-up gives FFh in both answer slots, so
    the host reports FFFFh, which is not 81h: no printer ([P])."""
    bench, loom, mon = start(backend, host=True, monitor=HOST_SIDE)
    host, _ = pump(loom, [HALF | 2, GAP | 10] + host_words(STATUS), 1)
    assert host == [0xFFFF]
    result = wire(mon)
    assert result["so"] == [0x88, 0x33, 0x0F, 0, 0, 0, 0x0F, 0, 0, 0]
    host_timing_ok(result, 2, 10)
    assert bench.contention_free() and loom.badop() == 0


# ---------------------------------------------------------- two threads
def test_gbprinter_host_and_printer_on_two_loom_threads(backend):
    """The host on thread 0 drives the printer program on thread 1 through
    the board wires (one clock each), scaled rate (H = 2, G = 10): INIT
    and a one-tile DATA packet (short, stated) answered 8100h; then the
    printer's host sets 'unprocessed data' (08h) and a STATUS packet with
    its checksum one too high is answered 8109h. The printer's host gets
    the commands, the 16 data bytes and the end words. Both programs'
    edges are checked at the source pins; the test's host feeds INQ[0]
    over the SPI port more slowly than a byte's 44 us, so a gap may be
    stretched by a late data byte (the header's stated behaviour), never
    shortened. The PHY-GL-SDF candidate (about 3.3 ms simulated)."""
    bench, loom, mon = start(backend, dev=True, host=True,
                             models=[Wire(PAIR_WIRES)], monitor=PAIR_SIDE)
    p_init, p_data, p_bad = packet(INIT), packet(DATA, TILE), packet(STATUS, bad=True)
    feed = [HALF | 2, GAP | 10] + host_words(INIT) + host_words(DATA, TILE)
    want = dev_words(p_init) + dev_words(p_data)
    host, dev = pump(loom, feed, 2, len(want))
    assert host == [ACK << 8, ACK << 8] and dev == want
    loom.push(1, [ST_UNPROC])
    bench.step(1000)
    host, dev = pump(loom, host_words(STATUS, bad=True), 1, 2)
    assert host == [ACK << 8 | ST_UNPROC | ST_SUM]
    assert dev == dev_words(p_bad, ST_UNPROC)
    result = wire(mon)
    assert result["so"] == p_init + p_data + p_bad
    assert result["si"] == reply(p_init) + reply(p_data) + reply(p_bad, ST_UNPROC)
    assert host_timing_ok(result, 2, 10, late=True) < 1000
    dev_timing_ok(result, 2.0)
    assert bench.contention_free() and loom.badop() == 0


# ------------------------------------------------------------ model only
@model_only("the real rate, 8192 Hz: about 1.3 M clocks")
def test_gbprinter_dev_at_the_real_rate(backend):
    """A model console at [S]'s 8192 Hz (61.04 us halves) with [E]'s
    measured 229 us between bytes: Pan Docs' detection packet (STATUS) is
    answered 81h 00h, then a PRINT packet (one sheet, margins 13h,
    palette E4h, exposure 40h, [P]'s camera values) 81h 00h."""
    con = GbConsole(US)
    bench, loom, mon = start(backend, dev=True, models=[con], monitor=DEV_SIDE)
    p_st, p_pr = packet(STATUS), packet(PRINT, [1, 0x13, 0xE4, 0x40])
    con.send(p_st)
    con.send(p_pr)
    want = dev_words(p_st) + dev_words(p_pr)
    assert loom.pop(1, len(want), max_polls=POLLS) == want
    done(bench, lambda: not con.busy, 4_000_000)
    assert con.got == [reply(p_st), reply(p_pr)]
    result = wire(mon)
    assert result["so"] == p_st + p_pr
    dev_timing_ok(result, HALF_US)
    assert bench.contention_free() and loom.badop() == 0


@model_only("the real rate, 8192 Hz: about 1.1 M clocks")
def test_gbprinter_host_at_the_real_rate(backend):
    """The host after reset (H = 61, G = 229, no command) against a model
    printer: INIT and STATUS answered 8100h. Every half is 61 ticks, a
    122 us period, within 0.1 per cent of [S]'s 8192 Hz (122.07 us);
    the gaps are 290 to 292 ticks after a byte's last rise."""
    prn = GbPrinter(US)
    bench, loom, mon = start(backend, host=True, models=[prn], monitor=HOST_SIDE)
    host, _ = pump(loom, host_words(INIT) + host_words(STATUS), 2)
    assert host == [ACK << 8, ACK << 8]
    assert [p["cmd"] for p in prn.packets] == [INIT, STATUS]
    result = wire(mon)
    assert result["so"] == packet(INIT) + packet(STATUS)
    host_timing_ok(result, 61, 229)
    assert abs(2 * 61 * TICK / US - 1e6 / 8192) < 0.001 * 1e6 / 8192
    assert bench.contention_free() and loom.badop() == 0


@model_only("100 ms of silence is 4.5 M clocks")
def test_gbprinter_dev_drops_a_packet_after_100_ms(backend):
    """[P]'s packet time-out: a console that stops after the length's low
    byte of a DATA packet and is silent for 105 ms. The printer drops the
    packet (its header word came, no end word follows) and answers the
    next packet, a STATUS, normally: 81h 00h."""
    con = GbConsole(US, half_us=2.0, gap_us=10.0, idle_us=105_000.0)
    bench, loom, mon = start(backend, dev=True, models=[con], monitor=DEV_SIDE)
    con.send([0x88, 0x33, DATA, 0x00, 0x10])
    p_st = packet(STATUS)
    con.send(p_st)
    assert loom.pop(1, 1, max_polls=POLLS) == [HEAD | DATA]
    done(bench, lambda: not con.busy, 12_000_000)
    assert loom.pop(1, 2, max_polls=POLLS) == dev_words(p_st)
    assert con.got[1] == reply(p_st)
    wire(mon)
    assert bench.contention_free() and loom.badop() == 0


@model_only("a full 640-byte band: about 1.5 M clocks")
def test_gbprinter_a_full_band_through_the_pair(backend):
    """The two programs on two threads, scaled rate (H = 2, G = 10), the
    sequence [P] gives: INIT, one full DATA band (640 bytes, 40 tiles),
    an empty DATA packet, PRINT, STATUS. The printer's host keeps up (it
    drains OUTQ[1] while the band comes) and sets 'unprocessed data' (08h)
    after the band; every byte arrives, every packet is answered 81h and
    nothing is dropped. The test's host feeds INQ[0] over the model SPI
    port more slowly than 44 us a byte, so some gaps are stretched by a
    late data byte (the header's stated behaviour); none is short."""
    bench, loom, mon = start(backend, dev=True, host=True,
                             models=[Wire(PAIR_WIRES)], monitor=PAIR_SIDE)
    data = band(7)
    pk = [packet(INIT), packet(DATA, data)]
    feed = [HALF | 2, GAP | 10] + host_words(INIT) + host_words(DATA, data)
    want = dev_words(pk[0]) + dev_words(pk[1])
    host, dev = pump(loom, feed, 2, len(want))
    assert host == [ACK << 8] * 2 and dev == want
    loom.push(1, [ST_UNPROC])
    bench.step(1000)
    more = [packet(DATA), packet(PRINT, [1, 0x13, 0xE4, 0x40]), packet(STATUS)]
    feed = (host_words(DATA) + host_words(PRINT, [1, 0x13, 0xE4, 0x40])
            + host_words(STATUS))
    want = [w for p in more for w in dev_words(p, ST_UNPROC)]
    host, dev = pump(loom, feed, 3, len(want))
    assert host == [ACK << 8 | ST_UNPROC] * 3 and dev == want
    result = wire(mon)
    assert split(result["so"]) == pk + more
    assert host_timing_ok(result, 2, 10, late=True) < 1000
    assert bench.contention_free() and loom.badop() == 0


@model_only("a host that falls behind; the RTL runs one that keeps up")
def test_gbprinter_dev_flags_words_a_slow_host_lost(backend):
    """The printer's host does not read OUTQ[1] during a one-tile DATA
    packet: four words fit (the header and three data bytes), the rest are
    dropped, never waited for, so the printer still answers 81h 00h on
    time. The next end word the host gets (after a STATUS packet) carries
    L = 0100h; the one after it is clean again."""
    con = GbConsole(US, **FAST)
    bench, loom, mon = start(backend, dev=True, models=[con], monitor=DEV_SIDE)
    p_data, p_st = packet(DATA, TILE), packet(STATUS)
    con.send(p_data)
    done(bench, lambda: not con.busy)
    assert con.got[0] == reply(p_data)
    assert loom.pop(1, 4, max_polls=POLLS) == [HEAD | DATA] + TILE[:3]
    con.send(p_st)
    assert loom.pop(1, 2, max_polls=POLLS) == dev_words(p_st, lost=True)
    con.send(p_st)
    assert loom.pop(1, 2, max_polls=POLLS) == dev_words(p_st)
    wire(mon)
    assert bench.contention_free() and loom.badop() == 0
