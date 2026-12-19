"""L3-PSX on the model and the RTL: firmware/psx_pad.loom (a PlayStation
controller) and firmware/psx_host.loom (the console side of its port)
(D-035).

The pad (thread 1: DAT = BIDIR0 and /ACK = BIDIR1 open drain, ATT = IN2,
CLK = IN3, CMD = IN4) answers ``tools.protomodels.psx.PsxConsole``; the
host (thread 0: ATT = OUT0, CLK = OUT1, CMD = OUT2, DAT = IN0, /ACK = IN1)
reads ``psx.PsxPad``; for two Loom threads ``psx.Wire`` joins OUT0-2 to
IN2-4 and BIDIR0-1 to IN0-1 (two Loom threads never share a pin), with the
pull-ups on BIDIR0 and BIDIR1. Where no model drives IN0 and IN1 they idle
high, the console's pull-ups.

What is expected comes from the sources ``protomodels.psx`` cites (psx-spx
"Controllers and Memory Cards", [N]; PsxNewLib, [P]): the frame and its
bytes, LSB first, data changing on the CLK fall and sampled on the rise,
/ACK at least 2 us wide, after every byte but the last, within the 100 us
time-out and after the 3 us blanking (``psx.check`` measures every edge
and fails any of these), 250 kHz and 50 us from ATT to the first clock;
and from the program headers (the host words, the time-out), never from
what the model or the RTL did.

Clock: every scenario runs at the signed-off 45.45 MHz (22 ns a clock), at
the protocol's real rate (the port is fast enough for the RTL: a read
frame is about 0.3 ms). The pad's tick is 1.000 us (TICK_INT 45, TICK_FRAC
115), the host's 0.500 us (TICK_INT 22, TICK_FRAC 186).
"""

import functools

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels.bench import CS_N_BIT
from tools.protomodels.psx import (ACK_BLANK_US, ACK_MIN_US, ACK_TIMEOUT_US,
                                   Monitor, PsxConsole, PsxPad, Wire, check,
                                   read_command, reply_bytes)
from tools.tests.fw_backend import model_only

ISA = load()
PAD = REPO / "firmware" / "psx_pad.loom"
HOST = REPO / "firmware" / "psx_host.loom"
US = 45.45                         # clocks per microsecond at 45.45 MHz
HTICK = 22 + 186 / 256             # the host's tick, clocks
POLL, HALF = 0x8000, 0x4000        # host commands
LAST, TMO = 0x100, 0x8000          # reply word flags
STARTUP = 400
POLLS = 100_000
PULL = CS_N_BIT | 0b11             # IN0, IN1 pulled up on the console side
#: (start, select, CLK, CMD, DAT, /ACK) pads as the monitor reads them
PAD_SIDE = dict(ATT="IN2", CLK="IN3", CMD="IN4", DAT="BIDIR0", ACK="BIDIR1")
HOST_SIDE = dict(ATT="OUT0", CLK="OUT1", CMD="OUT2", DAT="IN0", ACK="IN1")
PAIR_SIDE = dict(ATT="OUT0", CLK="OUT1", CMD="OUT2", DAT="BIDIR0", ACK="BIDIR1")
UP, CROSS, START, SQUARE, L3 = 0x0010, 0x4000, 0x0008, 0x8000, 0x0002


@functools.lru_cache(maxsize=None)
def program(path):
    return assemble_file(path, isa=ISA, strict=True)


def bench_for(backend, **kwargs):
    if backend.name == "model":
        kwargs.update(features=("FIFO", "SETPD", "BE"), imem_words=512)
    return backend.bench(**kwargs)


def start(backend, *, pad=False, host=False, models=(), monitor=None, records=()):
    """Bench, Loom, monitor: the pad program on thread 1 (fed ``records``
    before it runs) and/or the host on thread 0."""
    bench = bench_for(backend, pullups=0b11, ui_idle=PULL)
    for m in models:
        bench.add(m)
    mon = bench.add(Monitor(monitor))
    loom = backend.loom(bench, isa=ISA)
    image = {}
    for on, path in ((host, HOST), (pad, PAD)):
        if on:
            assert not set(image) & set(program(path).words)
            image.update(program(path).words)
    loom.load(image)
    if pad:
        for rec in records:
            loom.push(1, rec)
        loom.run(1)
        bench.step(STARTUP)
    if host:
        loom.run(0)
        bench.step(STARTUP)
    return bench, loom, mon


def record(buttons, analog=False, right=0x8080, left=0x8080):
    """Host words for the pad (program header)."""
    return [1, buttons, right, left] if analog else [0, buttons]


def wire(mon, *, allowed=()):
    """``psx.check`` on the monitor; no violation but ``allowed`` texts."""
    result = check(mon.edges, US)
    bad = [v for v in result["violations"] if not any(a in v[1] for a in allowed)]
    assert bad == [], bad[:4]
    return result


def done(bench, cond, cycles=200_000):
    assert bench.run_until(cond, cycles, every=64)


# ------------------------------------------------------------- the programs
def test_psx_programs_assemble_strict_with_no_diagnostic():
    """L2-DEADLINE: both assemble under --strict with no diagnostic. The
    pad keeps no schedule (no pair: every wait is on the console); every
    pair of the host is proved, with no late staged edge. 115 words in
    thread 1's quarter and 93 in thread 0's: they load together."""
    pad, host = program(PAD), program(HOST)
    assert pad.diagnostics == [] and host.diagnostics == []
    assert list(pad.threads) == [1] and len(pad.words) == 115
    assert list(host.threads) == [0] and len(host.words) == 93
    assert all(128 <= a < 256 for a in pad.words)
    assert all(a < 128 for a in host.words)
    assert pad.deadlines[1].pairs == []
    rep = host.deadlines[0]
    assert rep.pairs and not rep.infeasible and not rep.unbounded
    assert rep.worst_slack >= 0 and rep.period == 22


def pad_timing_ok(result):
    """The pad's side of every frame against the sources: DAT changes only
    in the low half, early enough (0.7 us after the fall at most, so 1.3 us
    of setup before the rise at 250 kHz; [N] gives no setup figure); each
    /ACK 3.5 to 5.5 us after the byte's last rise (the header's 4 to 5, inside
    [N]'s 3 to 100 us) and 2 to 3.3 us wide ([N] at least 2 us; "around
    100 clk cycles", 2.95 us)."""
    for f in result["frames"]:
        assert all(lag <= 0.7 * US for lag in f["dat_lag"]), f["dat_lag"]
        for _, delay, width in f["acks"]:
            assert 3.5 * US <= delay <= 5.5 * US, delay
            assert ACK_BLANK_US * US <= delay <= ACK_TIMEOUT_US * US
            assert ACK_MIN_US * US <= width <= 3.3 * US, width


# -------------------------------------------------- the pad, model console
def test_psx_pad_answers_a_model_console(backend):
    """The pad with Up and Cross pressed, read by a model console at the
    kernel's 250 kHz ([N]) with [P]'s 50 us from ATT to the first clock:
    FFh 41h 5Ah and the buttons 0 = pressed, an /ACK after the first four
    bytes and none after the fifth. A memory card's address (81h) leaves
    DAT and /ACK alone, so the console times out on the first byte. New
    buttons from the host (Start, Square) show in the next read."""
    con = PsxConsole(US)
    bench, loom, mon = start(backend, pad=True, models=[con], monitor=PAD_SIDE,
                             records=[record(UP | CROSS)])
    con.poll()
    con.poll([0x81, 0x42, 0x00, 0x00, 0x00])
    done(bench, lambda: not con.busy)
    loom.push(1, record(START | SQUARE))
    bench.step(2000)
    con.poll()
    done(bench, lambda: not con.busy)
    f0, f1, f2 = con.frames
    assert f0["got"] == reply_bytes(UP | CROSS) and f0["timeout"] is None
    assert f0["sent"] == read_command(5) and len(f0["acks"]) == 4
    assert f1["got"] == [0xFF] and f1["timeout"] == 0 and f1["acks"] == []
    assert f2["got"] == reply_bytes(START | SQUARE) and len(f2["acks"]) == 4
    result = wire(mon)
    frames = result["frames"]
    assert [f["cmd"] for f in frames] == [read_command(5), [0x81], read_command(5)]
    assert [f["dat"] for f in frames] == [f0["got"], [0xFF], f2["got"]]
    assert frames[1]["dat_lag"] == [] and frames[1]["acks"] == []
    pad_timing_ok(result)
    assert bench.contention_free() and loom.badop() == 0


def host_timing_ok(result, h=4):
    """The host's side of every frame against the sources: CLK halves of H
    ticks (4: 2 us, a 4 us period, [N]'s 250 kHz; the staged edges land on
    ticks of 22.73 clocks, so a half is 90 or 91 clocks), CMD changing
    within 0.3 us of the fall ([N]: out on the fall), ATT to the first
    fall 50 us ([P] ATTN_DELAY), ATT up H + 1 to H + 3 ticks after the last
    rise (header: a full high half, then the work after the byte)."""
    for f in result["frames"]:
        falls, rises = f["falls"], f["rises"]
        for a, b in zip(falls, rises):
            assert abs(b - a - h * HTICK) < 1, (a, b)
        for i, (a, b) in enumerate(zip(rises, falls[1:])):
            if (i + 1) % 8:                          # inside a byte
                assert abs(b - a - h * HTICK) < 1, (a, b)
        assert all(lag <= 0.3 * US for lag in f["cmd_lag"]), f["cmd_lag"]
        assert abs(f["first_fall"] - f["att"][0] - 100 * HTICK) < 1
        assert abs(f["first_fall"] - f["att"][0] - 50 * US) < 0.05 * US
        if f["att"][1] is not None:
            end = f["att"][1] - rises[-1]
            assert (h + 1) * HTICK - 1 <= end <= (h + 3) * HTICK + 1, end


# ---------------------------------------------------- the host, model pad
def test_psx_host_reads_a_model_pad(backend):
    """POLL against a model digital pad with Left, L1 and Circle pressed:
    the host clocks 01h 42h 00h 00h 00h (5 bytes, from the ID 41h) and
    reports FFh 41h 5Ah swlo swhi, the last with bit 8; the pad saw exactly
    the read command. Every edge is checked (``host_timing_ok``)."""
    buttons = 0x0080 | 0x0400 | 0x2000
    pad = PsxPad(US, buttons=buttons)
    bench, loom, mon = start(backend, host=True, models=[pad], monitor=HOST_SIDE)
    loom.push(0, [POLL])
    words = loom.pop(0, 5, max_polls=POLLS)
    want = reply_bytes(buttons)
    assert words == want[:-1] + [want[-1] | LAST]
    assert pad.frames == [read_command(5)]
    result = wire(mon)
    (f,) = result["frames"]
    assert f["cmd"] == read_command(5) and f["dat"] == want
    assert [a[0] for a in f["acks"]] == [0, 1, 2, 3]
    host_timing_ok(result)
    assert bench.contention_free() and loom.badop() == 0


def test_psx_host_with_no_pad_times_out(backend):
    """No pad: DAT and /ACK stay at the pull-up. The host sends the
    address, waits for /ACK, gives up and reports 0x80FF (no /ACK after
    byte 0, the Hi-Z FFh) with ATT high. ATT rises 100 us after the
    address byte's last rise ([N]: the kernel's time-out; the header's 2
    us high half plus TMO = 196 ticks), within 1 us."""
    bench, loom, mon = start(backend, host=True, monitor=HOST_SIDE)
    loom.push(0, [POLL])
    assert loom.pop(0, 1, max_polls=POLLS) == [TMO | 0xFF]
    result = wire(mon)
    (f,) = result["frames"]
    assert f["cmd"] == [0x01] and f["dat"] == [0xFF] and f["acks"] == []
    waited = f["att"][1] - f["rises"][-1]
    assert abs(waited - ACK_TIMEOUT_US * US) <= 1 * US, waited
    assert bench.contention_free() and loom.badop() == 0


# ---------------------------------------------------------- two threads
PAIR_WIRES = [("OUT0", "IN2"), ("OUT1", "IN3"), ("OUT2", "IN4"),
              ("BIDIR0", "IN0"), ("BIDIR1", "IN1")]


def test_psx_host_and_pad_on_two_loom_threads(backend):
    """The host on thread 0 reads the pad on thread 1 through the board
    wires (one clock each). First in analog mode (L3 and Cross, right
    stick at 40C0h, left at 10F0h): 9 bytes, FFh 73h 5Ah swlo swhi RX RY
    LX LY, /ACK after the first eight; then digital (Triangle): 5 bytes.
    Both programs' sides are checked on every edge, at the source pins.
    The PHY-GL-SDF candidate."""
    bench, loom, mon = start(backend, pad=True, host=True,
                             models=[Wire(PAIR_WIRES)], monitor=PAIR_SIDE,
                             records=[record(L3 | CROSS, True, 0x40C0, 0x10F0)])
    loom.push(0, [POLL])
    want = reply_bytes(L3 | CROSS, True, 0x40C0, 0x10F0)
    assert loom.pop(0, 9, max_polls=POLLS) == want[:-1] + [want[-1] | LAST]
    loom.push(1, record(0x1000))
    bench.step(2000)
    loom.push(0, [POLL])
    want2 = reply_bytes(0x1000)
    assert loom.pop(0, 5, max_polls=POLLS) == want2[:-1] + [want2[-1] | LAST]
    result = wire(mon)
    f0, f1 = result["frames"]
    assert f0["cmd"] == read_command(9) and f0["dat"] == want
    assert f1["cmd"] == read_command(5) and f1["dat"] == want2
    assert [a[0] for a in f0["acks"]] == list(range(8))
    pad_timing_ok(result)
    host_timing_ok(result)
    assert bench.contention_free() and loom.badop() == 0


# ------------------------------------------------------------ model only
@model_only("timing corner of the pad; the RTL runs the kernel's timing")
def test_psx_pad_follows_a_console_that_does_not_wait_for_ack_release(backend):
    """A console that starts the next byte 1.5 us after the /ACK fall,
    while the pad still holds /ACK (it reacts to the edge): the pad lets
    /ACK go at that byte's first fall and misses no bit. The /ACKs are then
    about 1.5 us wide, under [N]'s 2 us: the one weakness the header
    states, and the only thing the checker reports."""
    con = PsxConsole(US, gap_us=1.5)
    bench, loom, mon = start(backend, pad=True, models=[con], monitor=PAD_SIDE,
                             records=[record(SQUARE | 0x0001)])
    con.poll()
    done(bench, lambda: not con.busy)
    (f,) = con.frames
    assert f["got"] == reply_bytes(SQUARE | 0x0001) and len(f["acks"]) == 4
    result = check(mon.edges, US)
    assert len(result["violations"]) == 4
    assert all("/ACK low only" in v[1] for v in result["violations"])
    for _, _, width in result["frames"][0]["acks"]:
        assert 1.5 * US <= width <= 2.0 * US, width
    assert bench.contention_free() and loom.badop() == 0


@model_only("protocol corners of the pad; one RTL scenario covers the read")
def test_psx_pad_ends_its_part_on_other_commands_and_short_frames(backend):
    """43h (the DualShock's config command, not done) gets the ID but no
    /ACK after it, so the console times out on byte 1; a console that
    raises ATT after two bytes leaves the pad ready for the next frame,
    which reads normally; the fastest console clock the header claims
    (0.75 us halves, 667 kHz) still reads correctly."""
    con = PsxConsole(US)
    bench, loom, mon = start(backend, pad=True, models=[con], monitor=PAD_SIDE,
                             records=[record(START)])
    con.poll([0x01, 0x43, 0x00, 0x01, 0x00])
    con.poll([0x01, 0x42])
    con.poll()
    done(bench, lambda: not con.busy)
    fast = PsxConsole(US, half_us=0.75)
    bench.remove(con)
    bench.add(fast)
    fast.poll()
    done(bench, lambda: not fast.busy)
    f0, f1, f2 = con.frames
    assert f0["got"] == [0xFF, 0x41] and f0["timeout"] == 1
    assert f1["got"] == [0xFF, 0x41] and len(f1["acks"]) == 1
    assert f2["got"] == reply_bytes(START)
    assert fast.frames[0]["got"] == reply_bytes(START)
    result = wire(mon)
    assert all(len(f["acks"]) == n for f, n in zip(result["frames"], (1, 1, 4, 4)))
    pad_timing_ok(result)
    assert bench.contention_free() and loom.badop() == 0


@model_only("the host's clock sweep; the RTL runs 250 kHz")
def test_psx_host_at_other_clock_speeds(backend):
    """H = 2 (1 us halves, 500 kHz, faster than the kernel; [N]: some pads
    work faster) and H = 63 (31.5 us halves, 7.9 kHz, slower than [P]'s 40
    us period by 1.6 times): the edges follow H ticks exactly and the
    model pad's answer comes through."""
    pad = PsxPad(US, buttons=UP)
    bench, loom, mon = start(backend, host=True, models=[pad], monitor=HOST_SIDE)
    want = reply_bytes(UP)
    for n, h in enumerate((2, 63)):
        loom.push(0, [HALF | h, POLL])
        assert loom.pop(0, 5, max_polls=POLLS * 4) == want[:-1] + [want[-1] | LAST]
        result = wire(mon)
        host_timing_ok(dict(frames=result["frames"][n:n + 1]), h)
    assert bench.contention_free() and loom.badop() == 0


@model_only("one more time-out case; the RTL runs no pad at all")
def test_psx_host_reports_a_pad_that_stops_acknowledging(backend):
    """A pad that answers the address and the read and then hangs (no
    /ACK after 5Ah): the host reports FFh, 41h, then 805Ah (no /ACK after
    that byte), raises ATT, and reads a good pad normally afterwards."""
    pad = PsxPad(US, buttons=CROSS, mute_after=2)
    bench, loom, mon = start(backend, host=True, models=[pad], monitor=HOST_SIDE)
    loom.push(0, [POLL])
    assert loom.pop(0, 3, max_polls=POLLS) == [0xFF, 0x41, TMO | 0x5A]
    pad.mute_after = None
    loom.push(0, [POLL])
    want = reply_bytes(CROSS)
    assert loom.pop(0, 5, max_polls=POLLS) == want[:-1] + [want[-1] | LAST]
    result = wire(mon)
    assert [len(f["cmd"]) for f in result["frames"]] == [3, 5]
    assert bench.contention_free() and loom.badop() == 0
