"""L3-UPDI on the model and the RTL: firmware/updi_host.loom, a programmer for
Microchip's UPDI one-wire program and debug interface (D-035).

The programmer (thread 0, UPDI = BIDIR0, open drain) is fed through
``tools.loomhost.Loom`` and talks to ``tools.protomodels.updi.UpdiTarget``,
a tinyAVR's UPDI port, on a ``OneWireBus`` (the wire and its pull-up).

What is expected comes from the data sheet chapter that
``tools.protomodels.updi`` cites (the frame of 34.3.1, SYNCH of 34.3.1.3,
BREAK of 34.3.1.2, the guard time of 34.3.2.4 and 34.5.3, the instructions
of 34.3.3, STATUSA and STATUSB of 34.5.1-2, the signature of 7.7) and from
the program's header (host words, status codes, the frame timing), never
from what the model or the RTL did. Every frame the programmer sends is
decoded from the wire's edges and held to the frame of 34.3.1, to its own
bit grid (every edge staged, so exact) and to the receiver's tolerance of
Table 34-2 against the nominal baud.

Clock: every scenario runs at the signed-off 45.45 MHz (22 ns). The baud
is the real 115200 (half a bit 197 clocks, a bit 394 clocks, 0.14 % slow),
except the time-out scenario, which sets 227 kbaud (half a bit 100 clocks)
with the BAUD word to keep its 1024-tick wait short on the RTL.

On the RTL (about 600 k clocks): the CS-space and signature reads with the
guard time changed, the SRAM write and read-back, and the parity error,
time-out and BREAK recovery. The rest is ``model_only`` with its reason.

Every scenario's name starts with ``test_updi_``: test/test_fw.py loads
every module together and refuses a duplicate name.
"""

import functools

import pytest

from tools.loomasm import assemble_text
from tools.loomisa import REPO, load
from tools.protomodels.onewire import Agent
from tools.protomodels.updi import (ACK, BREAK_MS, CTRLA, FRAME_BITS, LD,
                                    LDCS, LDS, PTR_ADDR, PTR_INC, REPEAT,
                                    SIG_ADDR, SIGNATURE, SRAM, ST, STATUSA,
                                    STATUSB, STCS, STS, ADDR16, DATA16,
                                    OneWireBus, UpdiTarget, decode_frames,
                                    guard_bits)
from tools.tests.fw_backend import model_only

ISA = load()
HOST = REPO / "firmware" / "updi_host.loom"
CLOCK = 45_450_000                  # the signed-off clock
BAUD = 115_200
HALF = 197                          # the image's half bit (header)
BIT = 2 * HALF                      # a sent bit, clocks: edges on the tick
STARTUP = 400
TO = 1024                           # the answer time-out, half bits (header)
DONE = 0x4000
E_PAR, E_FRAME, E_TO, E_START, E_CONT = 0x8001, 0x8002, 0x8003, 0x8004, 0x8007


@functools.lru_cache(maxsize=None)
def program():
    """The program assembled with ``--strict``."""
    return assemble_text(HOST.read_text(encoding="utf-8"), HOST.name,
                         isa=ISA, strict=True)


# ------------------------------------------------------------- host words
def w_break(bits):
    return [0x8000 | bits]


def w_baud(half):
    return [0x4000 | half]


def w_instr(*data, r=0, sync=True):
    """One instruction word (header): SYNCH if ``sync``, the bytes
    ``data`` (1 to 4), then ``r`` answer bytes read."""
    assert 1 <= len(data) <= 4 and 0 <= r <= 7
    head = (sync << 13) | ((len(data) - 1) << 11) | (r << 8) | data[0]
    return [head] + list(data[1:])


def ldcs(reg):
    return w_instr(LDCS | reg, r=1)


def stcs(reg, value):
    return w_instr(STCS | reg, value)


def lds16(addr):
    return w_instr(LDS | ADDR16, addr & 0xFF, addr >> 8, r=1)


def sts16(addr, value):
    """STS with a 16-bit address: the address, its ACK; then the data
    byte without SYNCH, its ACK (34.3.3.2)."""
    return (w_instr(STS | ADDR16, addr & 0xFF, addr >> 8, r=1)
            + w_instr(value, r=1, sync=False))


def st_ptr16(addr):
    return w_instr(ST | PTR_ADDR | DATA16, addr & 0xFF, addr >> 8, r=1)


def repeat(n):
    return w_instr(REPEAT, n - 1)


def ld_inc(n):
    return w_instr(LD | PTR_INC, r=n)


# ------------------------------------------------------------------ benches
def setup(backend, target=None, agents=()):
    """The programmer on thread 0 (BIDIR0) with ``target`` on the wire."""
    bus = OneWireBus(["BIDIR0"], clock=CLOCK)
    for agent in ([target] if target is not None else []) + list(agents):
        bus.add(agent)
    kwargs = dict(pullups=bus.pullups)
    if backend.name == "model":
        kwargs.update(features=("FIFO", "BE", "SETPD"), imem_words=512)
    bench = backend.bench(**kwargs)
    bench.add(bus)
    loom = backend.loom(bench, isa=ISA)
    loom.load(program())
    loom.run(0)
    bench.step(STARTUP)
    return bench, bus, loom


def results(loom, n):
    return loom.pop(0, n, max_polls=200_000)


# ------------------------------------------------------------- the wire
def wire(bus, target=None, bit=BIT):
    """The wire decoded (``decode_frames``): the programmer's frames held to
    34.3.1 (start low, even parity, two stop bits) and to their own grid
    (every edge within 1 clock of ``start + k * bit``); the target's
    frames to 34.3.1 but for their parity. Returns (programmer bytes, BREAK lows, frames)."""
    frames = decode_frames(bus.edges, bit)
    answers = {s for s, _ in target.tx} if target is not None else set()
    sent, lows = [], []
    for f in frames:
        if f["kind"] == "break":
            lows.append(f["low"])
            continue
        assert f["start_ok"] and f["stop_ok"], f
        if any(abs(f["start"] - s) <= 2 for s in answers):
            continue                    # (a bad_parity answer is meant)
        assert f["parity_ok"], f
        assert all(abs(e) <= 1 for e in f["edge_errors"]), f
        sent.append(f["byte"])
    return sent, lows, frames


def gaps(frames, target, bit=BIT):
    """For each first answer byte after programmer frames: the idle time
    from the end of the programmer's last frame (its start + 12 bits) to
    the answer's start bit, in clocks."""
    answers = {s for s, _ in target.tx}
    out, last = [], None
    for f in frames:
        if f["kind"] != "frame":
            continue
        mine = not any(abs(f["start"] - s) <= 2 for s in answers)
        if not mine and last is not None:
            out.append(f["start"] - (last + FRAME_BITS * bit))
            last = None
        elif mine:
            last = f["start"]
    return out


def test_updi_program_assembles_strict_with_no_diagnostic():
    """L2-DEADLINE: every pair proved at the declared half bit of 100
    clocks; nothing unbounded, no ``.bounded``; 127 words, all in thread
    0's quarter."""
    prog = program()
    assert prog.diagnostics == []
    report = prog.deadlines[0]
    assert report.period == 100
    assert report.pairs and not report.infeasible and not report.unbounded
    assert report.worst_slack >= 0
    assert list(prog.threads) == [0] and len(prog.words) == 127
    assert max(prog.words) < 128


def test_updi_bit_time_inside_the_receivers_tolerance():
    """Table 34-2: a UPDI receiver takes +4.76/-3.61 % in all and +-1.5 %
    is recommended; the image's bit, 394 clocks at 45.45 MHz, is 0.14 %
    slower than 115200 baud. The time-out scenario's 220 clocks (206.6
    kbaud) is under Table 34-1's 225 kbps at the default UPDI clock."""
    assert abs(CLOCK / BIT / BAUD - 1) < 0.015
    assert CLOCK / 220 < 225_000


def test_updi_reads_statusa_and_the_signature_with_the_guard_time_set(backend):
    """LDCS STATUSA answers 0x10 (34.5.1) after the reset guard time of 128
    bits (GTVAL 0, 34.5.3); STCS CTRLA = 0x06 sets 2 bits, which LDCS
    CTRLA shows on the wire; then ST ptr = 0x1100, REPEAT 3 and LD *ptr++
    read the signature 0x1E 0x95 0x21 (7.7), the three bytes back to back.
    Every programmer frame is exact on the wire and SYNCH-prefixed."""
    target = UpdiTarget(clock=CLOCK)
    bench, bus, loom = setup(backend, target)
    loom.push(0, ldcs(STATUSA) + stcs(CTRLA, 0x06) + ldcs(CTRLA))
    assert results(loom, 4) == [0x10, DONE, DONE, 0x06]
    assert results(loom, 1) == [DONE]
    loom.push(0, st_ptr16(SIG_ADDR) + repeat(3))
    assert results(loom, 3) == [ACK, DONE, DONE]
    loom.push(0, ld_inc(3))
    assert results(loom, 4) == list(SIGNATURE) + [DONE]
    bench.step(4 * BIT)
    sent, lows, frames = wire(bus, target)
    assert sent == [0x55, 0x80, 0x55, 0xC2, 0x06, 0x55, 0x82,
                    0x55, 0x69, 0x00, 0x11, 0x55, 0xA0, 0x02, 0x55, 0x24]
    assert lows == [] and target.errors == []
    assert [b for _, b in target.syncs] == [BIT] * 6
    g = gaps(frames, target)
    assert len(g) == 4
    assert abs(g[0] - 128 * BIT) <= 2                  # GTVAL 0
    assert all(abs(x - 2 * BIT) <= 2 for x in g[1:])   # GTVAL 6
    s = [t for t, _ in target.tx[-3:]]
    assert s[1] - s[0] == s[2] - s[1] == FRAME_BITS * BIT


def test_updi_writes_a_byte_with_sts_and_reads_it_back(backend):
    """STS to SRAM 0x3800: the address, ACK 0x40, the data byte (no
    SYNCH), ACK (34.3.3.2); LDS from 0x3800 reads it back (34.3.3.1)."""
    target = UpdiTarget(clock=CLOCK)
    bench, bus, loom = setup(backend, target)
    loom.push(0, stcs(CTRLA, 0x06))
    assert results(loom, 1) == [DONE]
    loom.push(0, sts16(SRAM[0], 0xA5))
    assert results(loom, 4) == [ACK, DONE, ACK, DONE]
    loom.push(0, lds16(SRAM[0]))
    assert results(loom, 2) == [0xA5, DONE]
    assert target.memory[SRAM[0]] == 0xA5
    assert ("STS", SRAM[0], [0xA5]) in target.log
    sent, _, _ = wire(bus, target)
    assert sent == [0x55, 0xC2, 0x06, 0x55, 0x44, 0x00, 0x38, 0xA5,
                    0x55, 0x04, 0x00, 0x38]


def test_updi_parity_error_then_double_break_recovers(backend):
    """The target's answer to LDCS sent with the wrong parity: the
    programmer reports 0x8001 (PESIG 1's code). A double BREAK of 24 bits
    each (34.3.1.2; 34.3.1 asks 12 low bits at least) resets the target,
    and the next LDCS STATUSA reads 0x10. Each BREAK's low is exactly 24
    bits on the wire."""
    target = UpdiTarget(clock=CLOCK, cs={CTRLA: 0x06}, bad_parity={0})
    bench, bus, loom = setup(backend, target)
    loom.push(0, ldcs(STATUSA))
    assert results(loom, 1) == [E_PAR]
    loom.push(0, w_break(24) + w_break(24))
    assert results(loom, 2) == [DONE, DONE]
    loom.push(0, ldcs(STATUSA))
    assert results(loom, 2) == [0x10, DONE]
    sent, lows, _ = wire(bus, target)
    assert lows == [24 * BIT, 24 * BIT]
    assert len(target.breaks) == 2
    assert sent == [0x55, 0x80, 0x55, 0x80]


def test_updi_no_target_times_out(backend):
    """No target on the wire: BAUD sets half a bit of 110 clocks (206.6
    kbaud), and LDCS STATUSA ends in 0x8003 (no start bit within TO = 1024
    half bits, 512 bits: more than the longest guard time, 128 bits, and a
    frame). The time-out is checked against the cycles it took: the error
    word comes no sooner than TO ticks after the LDCS frame ends."""
    bench, bus, loom = setup(backend)
    loom.push(0, w_baud(110))
    assert results(loom, 1) == [DONE]
    loom.push(0, ldcs(STATUSA))
    assert results(loom, 1) == [E_TO]
    end = bench.cycle
    sent, lows, frames = wire(bus, bit=220)
    assert sent == [0x55, 0x80] and lows == []
    assert end - (frames[-1]["start"] + 10.5 * 220) >= TO * 110


# ------------------------------------------------------------ model only
class Responder(Agent):
    """A faulty party on the wire: after it has seen ``falls`` falls of the
    line, it waits for the line to have been high ``idle`` clocks, then
    drives ``levels``, a list of ``(level, clocks)``, once."""

    name = "responder"

    def __init__(self, levels, falls, idle=4 * BIT):
        self.levels, self.falls, self.idle = list(levels), falls, idle
        self.seen, self.prev, self.high_since, self.t = 0, 1, 0, None
        self.pull = False

    def clock(self, level, cycle):
        if self.prev == 1 and level == 0 and not self.pull:
            self.seen += 1
        if level == 1 and self.prev == 0:
            self.high_since = cycle
        self.prev = level
        if self.t is None and self.seen >= self.falls and level == 1 \
                and cycle - self.high_since >= self.idle:
            self.t = cycle
        if self.t is not None and self.levels:
            lv, n = self.levels[0]
            self.pull = lv == 0
            if cycle >= self.t + n - 1:
                self.levels.pop(0)
                self.t = cycle + 1
        else:
            self.pull = False
        self.wake = cycle + 1
        return self.pull


def answer(byte, *, parity=None, stop=1):
    """One answer frame as Responder levels, one bit each."""
    p = bin(byte).count("1") & 1 if parity is None else parity
    lv = [0] + [(byte >> i) & 1 for i in range(8)] + [p, stop, 1]
    return [(v, BIT) for v in lv]


@model_only("24.6 ms is 1.1 M clocks; the RTL runs 24-bit BREAKs")
def test_updi_break_at_the_recommended_24_6_ms(backend):
    """A double BREAK of the length jtag2updi attributes to the data sheet,
    24.6 ms (12 bits at about 488 baud; unchecked): L = 2838 bits of 394
    clocks, 24.60 ms to 24.61 ms on the wire. The target resets on each and
    answers LDCS STATUSA after."""
    bits = -(-int(BREAK_MS * 1e-3 * CLOCK) // BIT)
    target = UpdiTarget(clock=CLOCK, cs={CTRLA: 0x06})
    bench, bus, loom = setup(backend, target)
    loom.push(0, w_break(bits) + w_break(bits) + ldcs(STATUSA))
    assert results(loom, 4) == [DONE, DONE, 0x10, DONE]
    _, lows, _ = wire(bus, target)
    assert lows == [bits * BIT] * 2
    assert all(BREAK_MS <= low / CLOCK * 1e3 < BREAK_MS + BIT / CLOCK * 1e3 for low in lows)
    assert len(target.breaks) == 2


@model_only("the RTL shows GTVAL 0 and 6; the sweep repeats it")
@pytest.mark.parametrize("gtval", range(7))
def test_updi_guard_time_every_gtval(backend, gtval):
    """34.5.3: GTVAL 0 .. 6 are 128 .. 2 idle bits before the answer; the
    programmer waits through each (its time-out is 512 bits) and reads
    STATUSA."""
    target = UpdiTarget(clock=CLOCK)
    bench, bus, loom = setup(backend, target)
    loom.push(0, stcs(CTRLA, gtval) + ldcs(STATUSA))
    assert results(loom, 3) == [DONE, 0x10, DONE]
    _, _, frames = wire(bus, target)
    (gap,) = gaps(frames, target)
    assert abs(gap - guard_bits(gtval) * BIT) <= 2


@model_only("error paths beside the RTL's parity error; the RTL budget")
@pytest.mark.parametrize("fault,code", [("stop", E_FRAME), ("start", E_START),
                                        ("contention", E_CONT)])
def test_updi_frame_start_and_contention_errors(backend, fault, code):
    """A stop bit low in the answer is a frame error (0x8002); a low of a
    quarter bit, gone by the start bit's middle, is a bad start bit
    (0x8004, PESIG 4 "start bit sampled incorrectly"); a party pulling the
    wire low while the programmer sends its LDCS byte is contention
    (0x8007: the read-back differs). After each the programmer takes the
    next host word."""
    if fault == "stop":
        agent = Responder(answer(0x10, stop=0), falls=6)
    elif fault == "start":
        agent = Responder([(0, BIT // 4)], falls=6)
    else:
        agent = Responder([(0, 3 * BIT)], falls=5, idle=BIT // 2)
    bench, bus, loom = setup(backend, agents=[agent])
    loom.push(0, ldcs(STATUSA))
    assert results(loom, 1) == [code]
    loom.push(0, w_break(13))
    assert results(loom, 1) == [DONE]


@model_only("a phase sweep of the BREAK; the RTL runs two BREAKs")
def test_updi_break_length_exact_at_every_phase(backend):
    """Twenty BREAKs of 24 bits, each taken at a different phase of the half-bit
    tick (the host word arrives 0 to 190 clocks into it): every low on the
    wire is exactly 24 bits. (A fall staged right after its SETD could land on
    the SETD's own deadline, one tick early, when that tick came between the
    staging and the WAITD; the program waits for a tick first.)"""
    bench, bus, loom = setup(backend)
    for k in range(20):
        bench.step(1 + 10 * k)
        loom.push(0, w_break(24))
        assert results(loom, 1) == [DONE]
    _, lows, _ = wire(bus)
    assert lows == [24 * BIT] * 20
