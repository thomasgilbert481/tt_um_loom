"""L3-BDM on the model and the RTL: firmware/bdm_host.loom and
firmware/bdm_target.loom, the single-wire background debug interface of the
Freescale/NXP HCS08 (the BDC on BKGD; D-035).

The host (thread 0, BKGD = BIDIR0, open drain) is fed through
``tools.loomhost.Loom`` and runs against ``tools.protomodels.bdm.BdmTarget``;
the target (thread 1, BKGD = BIDIR1) answers ``BdmHost``. Together, the host
on BIDIR0 and the target on BIDIR1 are one line: the bench joins the two
pads (``OneWireBus``), as two Loom threads never share a pin.

What is expected comes from the MC9S08GB/GT Data Sheet Rev. 2.3 chapter 15
and the S12BDMV4 Block Guide as ``protomodels.bdm`` cites them (16 cycles a
bit, the sample at 10, a target 0 of 13 cycles, SYNC and its 128-cycle
answer 16 cycles after the rise, Table 15-1's coding structures, the ACK
pulse) and from the program headers (host words, result codes, a host 1
low 4 cycles and a 0 13, cells of 16 and 17 cycles), never from what the
model or the RTL did. Every low the chip makes is measured on the pad.

Clock: every scenario runs at the signed-off 45.45 MHz (22 ns), at real BDC
clocks, nothing scaled. The host meets the HCS08's alternate BDC clock,
about 8 MHz (5.68 clocks a cycle), and 4 and 1 MHz targets (model). The
chip target runs at 4 MHz (it serves up to 5 MHz, bdm_target.loom's
header), and at 1, 2 and 5 MHz on the model.

On the RTL (about 9.1 ms simulated in all): the host's reads and writes,
its ACK handshake and no target; the target's reads and writes; host and
target together (the PHY-GL-SDF candidate). The rest is ``model_only``
with its reason.

Every scenario's name starts with ``test_bdm_``: test/test_fw.py loads every
module together and refuses a duplicate name.
"""

import functools

import pytest

from tools.loomasm import assemble_text
from tools.loomisa import REPO, load
from tools.protomodels.bdm import (ACK_DISABLE, ACK_ENABLE, BACKGROUND, BDMACT,
                                   ENBDM, HOST_LOW0, HOST_LOW1, READ_BYTE,
                                   READ_STATUS, SAMPLE, SYNC_DELAY, SYNC_RESP,
                                   TARGET_LOW0, WRITE_BYTE, WRITE_CONTROL,
                                   BdmHost, BdmTarget, OneWireBus,
                                   command_bits)
from tools.tests.fw_backend import model_only

ISA = load()
HOST = REPO / "firmware" / "bdm_host.loom"
TARGET = REPO / "firmware" / "bdm_target.loom"
CLOCK = 45_450_000                  # the signed-off clock
STARTUP = 200
# bdm_host.loom's header: host words and results.
W_SYNC = 0x8000
F_WORD, F_WD, F_D, F_ACK = 0x100, 0x200, 0x400, 0x800
DONE = 0x4000
NO_SYNC, NO_ACK, TOO_FAST, STUCK = 0x8001, 0x8002, 0x8003, 0x8004
RAM = {0x0080 + i: 0x30 + i for i in range(8)}


@functools.lru_cache(maxsize=None)
def program(path):
    """The program assembled with ``--strict``."""
    return assemble_text(path.read_text(encoding="utf-8"), path.name,
                         isa=ISA, strict=True)


def w_cmd(cc, word=None, wd=None, d=False, ack=False, rd=0):
    """The host words of a command (bdm_host.loom header)."""
    flags = (F_WORD if word is not None else 0) | (F_WD if wd is not None else 0)
    flags |= (F_D if d or ack else 0) | (F_ACK if ack else 0) | rd << 12
    out = [flags | cc]
    if word is not None:
        out.append(word)
    if wd is not None:
        out.append(wd)
    return out


def background(ack=False):
    return w_cmd(BACKGROUND, d=True, ack=ack)


def read_status():
    return w_cmd(READ_STATUS, rd=1)


def write_control(v):
    return w_cmd(WRITE_CONTROL, wd=v)


def read_byte(a, ack=False):
    return w_cmd(READ_BYTE, word=a, d=True, ack=ack, rd=1)


def write_byte(a, v, ack=False):
    return w_cmd(WRITE_BYTE, word=a, wd=v, d=True, ack=ack)


def bdm_bench(backend, bus):
    """The chip with the FIFOs, the bit engine, the latch, the data memory
    and the 512-word memory (the RTL has all of them)."""
    kwargs = dict(pullups=bus.pullups)
    if backend.name == "model":
        kwargs.update(features=("FIFO", "BE", "SETPD", "DMEM"), imem_words=512)
    bench = backend.bench(**kwargs)
    bench.add(bus)
    return bench


# ------------------------------------------------------------------ host
def host_setup(backend, target=None):
    """The host program on thread 0 (BIDIR0), a model target on the line."""
    bus = OneWireBus(["BIDIR0"], clock=CLOCK)
    if target is not None:
        bus.add(target)
    bench = bdm_bench(backend, bus)
    loom = backend.loom(bench, isa=ISA)
    loom.load(program(HOST))
    loom.run(0)
    bench.step(STARTUP)
    return bench, bus, loom


def results(loom, n):
    return loom.pop(0, n, max_polls=100_000)


def sync_ok(word, hz):
    """SYNC: the response's 128 cycles in clocks, within 2 % (the fall and
    the rise each seen on the 4-clock slot grid)."""
    return abs(word - SYNC_RESP * CLOCK / hz) <= 0.02 * SYNC_RESP * CLOCK / hz


def host_stream(bus, tick, pin="BIDIR0"):
    """The chip host's lows, measured: each bit low 4 ticks (a 1 or a read
    slot) or 13 (a 0), within a clock (the latched edges land on the tick's
    clock); a fall 16 ticks after a 4-tick low's fall and 17 after a
    13-tick one when they are in the same run of bits, within a clock;
    every sync request over 128 cycles of 1 MHz (5,818 clocks). In cycles,
    a 1 is inside 2..7 (15.3.2, Figure 15-3: before the speedup at 7) and
    a 0 inside 11..16. Returns the bits (read slots as 1s), the sync
    requests dropped."""
    pulls = [p for p in bus.intervals(bus.chip_name(pin)) if p[1] is not None]
    bits, prev = [], None
    for fall, rise in pulls:
        low = rise - fall
        if low > 5000:
            assert low >= SYNC_RESP * CLOCK / 1e6, low
            prev = None
            continue
        if abs(low - HOST_LOW1 * tick) <= 1:
            bit = 1
        else:
            assert abs(low - HOST_LOW0 * tick) <= 1, (fall, low, tick)
            bit = 0
        if prev is not None and fall - prev[0] < 20 * tick:
            want = 16 if prev[1] else 17
            assert abs(fall - prev[0] - want * tick) <= 1, (fall, fall - prev[0])
        prev = (fall, bit)
        bits.append(bit)
    return bits


def tick_of(sync_word):
    """The host's tick after SYNC: 2L/256 clocks (bdm_host.loom header)."""
    return 2 * sync_word / 256


def test_bdm_programs_assemble_strict_with_no_diagnostic():
    """L2-DEADLINE: every pair proved at 5 clocks a tick (the fastest
    target the host accepts, 9.09 MHz); nothing unbounded, no
    ``.bounded``. The host's main quarter plus its spill quarter."""
    prog = program(HOST)
    assert prog.diagnostics == []
    report = prog.deadlines[0]
    assert report.period == 5
    assert report.pairs and not report.infeasible and not report.unbounded
    assert {a // 128 for a in prog.words} == {0, 2}


def test_bdm_host_syncs_then_reads_and_writes(backend):
    """At 8 MHz: SYNC measures the target's 128 cycles (727 clocks) 16
    cycles after the request's rise; WRITE_CONTROL ENBDM, BACKGROUND (the
    target goes active), READ_STATUS (ENBDM | BDMACT), WRITE_BYTE 0x0081
    and READ_BYTE 0x0081 and 0x0080, each bit for bit on the pad as Table
    15-1 builds it, every low exact to the header and inside the data
    sheet's windows; the model target found no violation (bit times, the
    d before a read, the host's 1s before the speedup)."""
    target = BdmTarget(dict(RAM))
    bench, bus, loom = host_setup(backend, target)
    loom.push(0, [W_SYNC] + write_control(ENBDM))
    res = results(loom, 2)
    loom.push(0, background() + read_status())
    res += results(loom, 3)
    loom.push(0, write_byte(0x0081, 0xA5))
    res += results(loom, 1)
    loom.push(0, read_byte(0x0081) + read_byte(0x0080))
    res += results(loom, 4)
    assert sync_ok(res[0], 8e6)
    assert res[1:] == [DONE, DONE, ENBDM | BDMACT, DONE, DONE, 0xA5, DONE, 0x30, DONE]
    want = (command_bits(WRITE_CONTROL, wd=ENBDM) + command_bits(BACKGROUND)
            + command_bits(READ_STATUS) + [1] * 8
            + command_bits(WRITE_BYTE, 0x0081, 0xA5)
            + command_bits(READ_BYTE, 0x0081) + [1] * 8
            + command_bits(READ_BYTE, 0x0080) + [1] * 8)
    assert host_stream(bus, tick_of(res[0])) == want
    assert target.log == [(WRITE_CONTROL, None, ENBDM, []), (BACKGROUND, None, None, []),
                          (READ_STATUS, None, None, [ENBDM | BDMACT]),
                          (WRITE_BYTE, 0x0081, 0xA5, []), (READ_BYTE, 0x0081, None, [0xA5]),
                          (READ_BYTE, 0x0080, None, [0x30])]
    assert target.memory[0x0081] == 0xA5 and target.violations == []
    assert target.aborts == [(target.aborts[0][0], "sync")] and len(target.syncs) == 1


def test_bdm_host_ack_handshake(backend):
    """ACK_ENABLE (itself ACKed), then READ_BYTE and WRITE_BYTE with the ACK
    in place of the d, BACKGROUND with ACK, ACK_DISABLE (not ACKed: the host
    waits the plain d) and a READ_BYTE with the d. The target ACKs 40
    cycles after each command's last cell (at least 32, S12BDMV4 4.7); the
    host waits for each ACK and reads after it; the four ACKs, every
    result and the pad's bits as Table 15-1 builds them."""
    target = BdmTarget(dict(RAM), bdcscr=ENBDM)
    bench, bus, loom = host_setup(backend, target)
    loom.push(0, [W_SYNC] + w_cmd(ACK_ENABLE, ack=True))
    res = results(loom, 2)
    loom.push(0, read_byte(0x0083, ack=True) + write_byte(0x0084, 0x5C, ack=True))
    res += results(loom, 3)
    loom.push(0, background(ack=True) + w_cmd(ACK_DISABLE, d=True))
    res += results(loom, 2)
    loom.push(0, read_byte(0x0084))
    res += results(loom, 2)
    assert sync_ok(res[0], 8e6)
    assert res[1:] == [DONE, 0x33, DONE, DONE, DONE, DONE, 0x5C, DONE]
    assert len(target.acks) == 4 and target.violations == []
    assert target.bdcscr & BDMACT and not target.ack
    want = (command_bits(ACK_ENABLE) + command_bits(READ_BYTE, 0x0083) + [1] * 8
            + command_bits(WRITE_BYTE, 0x0084, 0x5C) + command_bits(BACKGROUND)
            + command_bits(ACK_DISABLE) + command_bits(READ_BYTE, 0x0084) + [1] * 8)
    assert host_stream(bus, tick_of(res[0])) == want


@model_only("slower targets: the same code on longer ticks; 1 MHz is a 6,000-clock sync")
@pytest.mark.parametrize("hz", [4e6, 1e6])
def test_bdm_host_follows_a_slower_target(backend, hz):
    """A target whose BDC clock is 4 MHz or 1 MHz (the bus clock as BDC
    clock, 15.3.2's CLKSW): SYNC measures its 128 cycles, the host's tick
    becomes its cycle, and a write and a read work with every low exact in
    the target's own cycles."""
    target = BdmTarget(dict(RAM), bdc_hz=hz)
    bench, bus, loom = host_setup(backend, target)
    loom.push(0, [W_SYNC] + write_byte(0x0085, 0x96))
    res = results(loom, 2)
    loom.push(0, read_byte(0x0085) + read_status())
    res += results(loom, 4)
    assert sync_ok(res[0], hz) and res[1:] == [DONE, 0x96, DONE, 0x00, DONE]
    assert host_stream(bus, tick_of(res[0])) == (
        command_bits(WRITE_BYTE, 0x0085, 0x96) + command_bits(READ_BYTE, 0x0085)
        + [1] * 8 + command_bits(READ_STATUS) + [1] * 8)
    assert target.violations == []


def test_bdm_host_reports_no_target(backend):
    """Nothing on the line: SYNC gives NO SYNC 2,000 clocks after the
    request's release, the tick goes back to 8 MHz's; a target attached
    then answers the next SYNC and a read."""
    bench, bus, loom = host_setup(backend)
    loom.push(0, [W_SYNC])
    assert results(loom, 1) == [NO_SYNC]
    target = bus.add(BdmTarget(dict(RAM)))
    loom.push(0, [W_SYNC] + read_byte(0x0086))
    res = results(loom, 3)
    assert sync_ok(res[0], 8e6) and res[1:] == [0x36, DONE]
    assert target.violations == []


@model_only("the timeouts and the too-fast refusal; the ACK timeout is 2 ms")
def test_bdm_host_ack_timeout_and_too_fast_target(backend):
    """A target with ACK off while the host waits for an ACK: NO ACK after
    ACKTO ticks; the host goes on. A 12 MHz target: TOO FAST (its sync,
    469 clocks, is under 640), and the tick goes back to 8 MHz's."""
    target = BdmTarget(dict(RAM))
    bench, bus, loom = host_setup(backend, target)
    loom.push(0, [W_SYNC] + write_byte(0x0087, 0x11, ack=True))
    res = results(loom, 2)
    assert sync_ok(res[0], 8e6) and res[1] == NO_ACK
    assert target.memory[0x0087] == 0x11
    fast = BdmTarget(dict(RAM), bdc_hz=12e6)
    bench, bus, loom = host_setup(backend, fast)
    loom.push(0, [W_SYNC])
    assert results(loom, 1) == [TOO_FAST]


# ---------------------------------------------------------------- target
# bdm_target.loom's header: the reports, the memory.
R_SYNC, R_TO = 0x2000, 0x3000
TARGET_HZ = 4e6                     # the target's BDC clock (header: up to 5 MHz)
MEM = {0x0080 + i: 0x30 + i for i in range(32)}


def tick_word(hz):
    """The target's tick, one BDC cycle, {TICK_INT, TICK_FRAC} (header)."""
    return round(CLOCK / hz * 256)


def target_setup(backend, ops, hz=TARGET_HZ):
    """The target program on thread 1 (BIDIR1) at a BDC clock ``hz``, the
    model pod running ``ops`` on the line."""
    bus = OneWireBus(["BIDIR1"], clock=CLOCK)
    bench = bdm_bench(backend, bus)
    loom = backend.loom(bench, isa=ISA)
    loom.load(program(TARGET))
    loom.run(1)
    loom.push(1, [tick_word(hz)])
    bench.step(STARTUP)
    host = bus.add(BdmHost(ops, clock=CLOCK, bdc_hz=hz, start=bench.cycle + 100))
    return bench, bus, loom, host


def run_ops(bench, host, ms=3):
    assert bench.run_until(lambda: host.done, int(ms * CLOCK / 1000), every=500)


def target_lows(bus, hz, pin="BIDIR1"):
    """The chip target's lows against the host's falls, in its own cycles
    (the tick is the word's, within a clock): the sync answer 128 ticks
    and its fall 16 after the request's rise, each ACK 16 ticks, each 0
    released 11 to 13 cycles after the host's fall (header: A + 11, A up
    to a cycle after the fall; the host samples at 10) and pulled before
    the host let go (the chip's low starts inside the host's). Returns a
    list of "sync", "ack" and 0."""
    tick = tick_word(hz) / 256
    host = [p for p in bus.intervals("host") if p[1] is not None]
    out = []
    for fall, rise in [p for p in bus.intervals(bus.chip_name(pin)) if p[1] is not None]:
        low = rise - fall
        mine = [h for h in host if h[0] <= fall <= h[1]]
        if not mine:                                # the target's own fall
            prior = max(h[1] for h in host if h[1] <= fall)
            if abs(low - SYNC_RESP * tick) <= 1:
                assert abs(fall - prior - SYNC_DELAY * tick) <= 2 * tick, (fall, prior)
                out.append("sync")
            else:
                assert abs(low - 16 * tick) <= 1, (fall, low)
                out.append("ack")
            continue
        hfall = mine[0][0]
        assert 11 <= (rise - hfall) / tick <= 13, (hfall, rise)
        out.append(0)
    return out




def zeros(*data):
    return sum(8 - bin(b).count("1") for b in data)


OPS = [("sync",), ("cmd", WRITE_CONTROL, None, ENBDM), ("cmd", BACKGROUND),
       ("cmd", READ_STATUS), ("cmd", WRITE_BYTE, 0x0085, 0x5A),
       ("cmd", READ_BYTE, 0x0085), ("cmd", READ_BYTE, 0x009F),
       ("cmd", READ_BYTE, 0x1234)]
WANT = [("cmd", WRITE_CONTROL, []), ("cmd", BACKGROUND, []),
        ("cmd", READ_STATUS, [ENBDM | BDMACT]), ("cmd", WRITE_BYTE, []),
        ("cmd", READ_BYTE, [0x5A]), ("cmd", READ_BYTE, [0x4F]), ("cmd", READ_BYTE, [0x00])]
ACK_OPS = [("cmd", ACK_ENABLE, None, None, True), ("cmd", READ_BYTE, 0x0081, None, True),
           ("cmd", WRITE_BYTE, 0x0082, 0x77, True), ("cmd", BACKGROUND, None, None, True),
           ("cmd", ACK_DISABLE), ("cmd", READ_BYTE, 0x0082)]
ACK_WANT = [("cmd", ACK_ENABLE, []), ("cmd", READ_BYTE, [0x31]), ("cmd", WRITE_BYTE, []),
            ("cmd", BACKGROUND, []), ("cmd", ACK_DISABLE, []), ("cmd", READ_BYTE, [0x77])]


def sync_measured(host, hz):
    return host.results[0][0] == "sync" and abs(
        host.results[0][1] - SYNC_RESP * tick_word(hz) / 256) <= 1


def test_bdm_target_answers_sync_and_serves_reads_and_writes(backend):
    """At 4 MHz against the model pod (16-cycle bits, a 1 held 4 cycles):
    its SYNC measures the chip's 128 cycles, 16 after its request's rise;
    WRITE_CONTROL ENBDM, BACKGROUND, READ_STATUS (ENBDM | BDMACT, its first
    bit one bit time after the command), WRITE_BYTE 0x0085, READ_BYTE
    0x0085, 0x009F and an address outside the memory (0x00). The pod's
    model found no early or late bit; every chip low is a sync answer or a
    0 inside its window; the chip reported the SYNC."""
    bench, bus, loom, host = target_setup(backend, OPS)
    run_ops(bench, host)
    assert sync_measured(host, TARGET_HZ) and host.results[1:] == WANT
    assert host.violations == []
    assert loom.pop_available(1) == [R_SYNC]
    assert target_lows(bus, TARGET_HZ) == ["sync"] + [0] * zeros(ENBDM | BDMACT, 0x5A, 0x4F, 0)


@model_only("the ACK handshake on the target: the together scenario runs ACK on the RTL")
def test_bdm_target_ack_handshake(backend):
    """ACK_ENABLE (ACKed), READ_BYTE, WRITE_BYTE and BACKGROUND with the ACK
    in place of the d, ACK_DISABLE (not ACKed) and a READ_BYTE with the d:
    four ACK pulses, each 16 cycles and at least 32 after the command's
    last bit (the pod's model checks both), and the data."""
    bench, bus, loom, host = target_setup(backend, OPS[:1] + ACK_OPS)
    run_ops(bench, host)
    assert sync_measured(host, TARGET_HZ) and host.results[1:] == ACK_WANT
    assert host.violations == []
    assert target_lows(bus, TARGET_HZ) == (["sync", "ack", "ack"] + [0] * zeros(0x31)
                                           + ["ack", "ack"] + [0] * zeros(0x77))


@model_only("other BDC clocks: the same code on other ticks")
@pytest.mark.parametrize("hz", [1e6, 2e6, 5e6])
def test_bdm_target_at_other_bdc_clocks(backend, hz):
    """The target at 1, 2 and 5 MHz (the highest it serves against a pod
    that keeps to the data sheet's shortest bit): every command of both
    lists right, no violation."""
    bench, bus, loom, host = target_setup(backend, OPS + ACK_OPS, hz)
    run_ops(bench, host, ms=12)
    assert sync_measured(host, hz) and host.results[1:] == WANT + ACK_WANT
    assert host.violations == []


@model_only("the timeout and the SYNC abort take 512-cycle waits")
def test_bdm_target_times_out_and_is_resynced(backend):
    """A command cut short (READ_BYTE and 3 address bits, then nothing for
    200 us, over 512 cycles): the chip drops it and reports 0x3000; a read
    works. Then READ_STATUS cut by a SYNC after 3 of its SS bits: the chip
    answers the SYNC (the read is aborted) and a read works."""
    ops = [("sync",), ("bits", command_bits(READ_BYTE)[:8] + [0, 0, 0]),
           ("pause", 200), ("cmd", READ_BYTE, 0x0083),
           ("bits", command_bits(READ_STATUS) + [1, 1, 1]), ("sync",),
           ("cmd", READ_BYTE, 0x0084)]
    bench, bus, loom, host = target_setup(backend, ops)
    run_ops(bench, host, ms=6)
    assert sync_measured(host, TARGET_HZ)
    assert host.results[1:] == [("cmd", READ_BYTE, [0x33]), host.results[2],
                                ("cmd", READ_BYTE, [0x34])]
    assert host.results[2][0] == "sync"
    assert loom.pop_available(1) == [R_SYNC, R_TO, R_SYNC]


# ------------------------------------------------------------- together
def test_bdm_host_and_target_together(backend):
    """Both programs under one RUN, one line (BIDIR0 and BIDIR1 joined), the
    target at 4 MHz: the host's SYNC measures it (about 1,454 clocks) and
    takes its cycle as its tick; WRITE_CONTROL ENBDM, BACKGROUND, READ_STATUS,
    WRITE_BYTE, READ_BYTE, then ACK_ENABLE and a READ_BYTE with the ACK.
    The host's pad exact to its header in the target's cycles, the
    target's 0s and ACKs in their windows, no contention."""
    bus = OneWireBus(["BIDIR0", "BIDIR1"], clock=CLOCK)
    bench = bdm_bench(backend, bus)
    loom = backend.loom(bench, isa=ISA)
    words = dict(program(HOST).words)
    target = program(TARGET).words
    assert not set(words) & set(target)
    words.update(target)
    loom.load(words)
    loom.run([0, 1])
    loom.push(1, [tick_word(TARGET_HZ)])
    bench.step(STARTUP)
    loom.push(0, [W_SYNC] + write_control(ENBDM))
    res = results(loom, 2)
    loom.push(0, background() + read_status())
    res += results(loom, 3)
    loom.push(0, write_byte(0x0088, 0x99))
    res += results(loom, 1)
    loom.push(0, read_byte(0x0088) + w_cmd(ACK_ENABLE, ack=True))
    res += results(loom, 3)
    loom.push(0, read_byte(0x0081, ack=True))
    res += results(loom, 2)
    assert sync_ok(res[0], TARGET_HZ)
    assert res[1:] == [DONE, DONE, ENBDM | BDMACT, DONE, DONE, 0x99, DONE, DONE, 0x31, DONE]
    assert host_stream(bus, tick_of(res[0])) == (
        command_bits(WRITE_CONTROL, wd=ENBDM) + command_bits(BACKGROUND)
        + command_bits(READ_STATUS) + [1] * 8 + command_bits(WRITE_BYTE, 0x0088, 0x99)
        + command_bits(READ_BYTE, 0x0088) + [1] * 8 + command_bits(ACK_ENABLE)
        + command_bits(READ_BYTE, 0x0081) + [1] * 8)
    assert loom.pop_available(1) == [R_SYNC]
    assert not bench.contentions
