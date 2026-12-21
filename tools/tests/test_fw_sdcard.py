"""L3 for the SD bus host, on the model and the RTL.

``firmware/sd_host.loom`` (CLK = OUT0, CMD = BIDIR0 with the bench's
pull-up) is the command engine; the host side of these tests runs card
identification with it as an SD host driver would: CMD0, CMD8, CMD55 +
ACMD41 until the card is ready, CMD2 and CMD3. The references are
``tools.protomodels.sdcard``: ``SdCard`` answers from the Physical Layer
Simplified Specification's state machine and frames, ``SdMonitor`` decodes
the bus and checks its timings. Expected timings come from the
specification (and, for the response window, the data sheet the model's
docstring names) and from the program header's stated schedule, never from
what the model or the RTL did.

Rates: the signed-off clock, 45.45 MHz (22 ns). Identification is specified
at 100 to 400 kHz (4.4); ``test_sdcard_identifies_a_card_at_400_khz`` runs
there (TICK_INT 58, a 116-clock CLK period, 391.8 kHz) with every CLK
period checked against 400 kHz, on the model only: one command exchange is
about 13,000 clocks at that rate. The RTL scenarios run on a scaled clock,
TICK_INT 12 (a 24-clock period, 1.89 MHz), the fastest the program's
schedule is proved for; the card model does not care about the rate, and
nothing else in the program changes with it.

The PHY-GL-SDF candidate is ``test_sdcard_reports_a_corrupted_response_crc``:
CMD0 and CMD8 at TICK_INT 12, the card's R7 with one CRC7 bit flipped,
0.88 ms simulated (about 40,000 clocks with the host transfers) on the RTL.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import sdcard as S
from tools.tests.fw_backend import model_only

ISA = load()
HOST = REPO / "firmware" / "sd_host.loom"
CLOCK_HZ = 45.45e6
FAST = 12                       # TICK_INT: half a CLK period, the proved floor
ID_TICK = 58                    # 116-clock period: 391.8 kHz at 45.45 MHz
NONE, R48, R3, R2 = 0, 1, 2, 3  # response kinds (the program header)
NO_RESPONSE = 0x0001            # status bit 0
ACMD41_ARG = S.HCS | S.OCR_VDD  # HCS, 2.7 to 3.6 V (Figure 4-3, Table 5-1)
CMD8_ARG = (S.VHS_27_36 << 8) | S.CHECK_PATTERN


def program():
    return assemble_file(HOST, isa=ISA, strict=True)


def setup(backend, tick=FAST, max_hz=None, **card):
    if backend.name == "model":
        bench = backend.bench(features=("FIFO", "BE"), imem_words=512, pullups=0b1)
    else:
        bench = backend.bench(pullups=0b1)
    sd = bench.add(S.SdCard("OUT0", "BIDIR0", **card))
    mon = bench.add(S.SdMonitor("OUT0", "BIDIR0", clock_hz=CLOCK_HZ, max_hz=max_hz))
    loom = backend.loom(bench, isa=ISA)
    loom.load(program())
    loom.write_csr(0, "TICK_INT", tick)
    loom.run(0)
    return bench, sd, mon, loom


def command(loom, index, arg, kind):
    """One command through the program: ``(response value or None, status)``."""
    loom.push(0, [0x4000 | (index << 8) | kind, arg >> 16, arg & 0xFFFF])
    first = loom.pop(0, 1, max_polls=100_000)[0]
    if first & 0x8000:
        return None, first                          # status only
    words = [first] + loom.pop(0, 8 if kind == R2 else 2, max_polls=100_000)
    status = loom.pop(0, 1, max_polls=100_000)[0]
    value = 0
    for w in words[:-1]:
        value = (value << 16) | w
    last = 8 if kind == R2 else 16
    value = (value << last) | (words[-1] & ((1 << last) - 1))
    return value, status


def crc_ok(status):
    return status & 0x80FF == 0x8000


def identify(loom, polls=10, hcs=True):
    """The host driver's identification (4.2): a dict of what it found."""
    out = {}
    v, st = command(loom, S.CMD0, 0, NONE)
    assert (v, st) == (None, 0x8000)
    v, st = command(loom, S.CMD8, CMD8_ARG, R48)
    out["r7"], out["r7_status"] = v, st
    arg = ACMD41_ARG if hcs and v is not None else S.OCR_VDD
    for n in range(1, polls + 1):
        v, st = command(loom, S.CMD55, 0, R48)
        assert v is not None and crc_ok(st), hex(st)
        assert (v >> 40) & 0x3F == S.CMD55 and (v >> 8) & S.APP_CMD
        v, st = command(loom, S.ACMD41, arg, R3)
        assert v is not None and st & 1 == 0
        assert (v >> 40) & 0xFF == 0x3F and (v >> 1) & 0x7F == 0x7F and v & 1
        if (v >> 8) & S.OCR_BUSY:
            break
    out["polls"], out["ocr"] = n, (v >> 8) & 0xFFFFFFFF
    v, st = command(loom, S.CMD2, 0, R2)
    out["r2"], out["r2_status"] = v, st
    v, st = command(loom, S.CMD3, 0, R48)
    out["r6"], out["r6_status"] = v, st
    return out


def check_identified(out, sd, mon, polls):
    """What 4.2 says identification yields, decoded off the responses."""
    r7 = out["r7"]
    assert crc_ok(out["r7_status"])
    assert (r7 >> 40) == S.CMD8 and (r7 >> 8) & 0xFFF == CMD8_ARG and r7 & 1
    assert out["polls"] == polls
    assert out["ocr"] == S.OCR_BUSY | S.OCR_CCS | S.OCR_VDD
    assert crc_ok(out["r2_status"])
    assert (out["r2"] >> 128) == 0x3F                       # 0, 0, 111111
    assert (out["r2"] | 0) & ((1 << 128) - 1) == sd.cid      # CID[127:1], end bit
    r6 = out["r6"]
    assert crc_ok(out["r6_status"]) and (r6 >> 40) == S.CMD3 and r6 & 1
    assert (r6 >> 24) & 0xFFFF == sd.rca
    assert (r6 >> 8) & 0xFFFF == S.IDENT << 9               # state when received
    assert sd.state == S.STBY
    assert all(ok for _, _, ok in sd.commands)
    assert mon.violations == []
    host = [f for f in mon.frames if f["who"] == "host"]
    assert [f["index"] for f in host] == \
        [0, 8] + [55, 41] * polls + [2, 3]
    assert all(f["crc_ok"] for f in host)
    assert host[0]["bits"] == S.command_bits(0, 0)          # 40 00 00 00 00 95


def clk_times(mon):
    """``(highs, lows, periods)`` of CLK in clocks."""
    r, f = mon.rise_cycles, mon.fall_cycles
    highs = [b - a for a, b in zip(r, f)]
    lows = [b - a for a, b in zip(f, r[1:])]
    periods = [b - a for a, b in zip(r, r[1:])]
    return highs, lows, periods


# ------------------------------------------------------------- reference
def test_sdcard_crcs_match_the_catalogue_and_the_specification():
    """CRC-7/MMC check 0x75 and CRC-16/XMODEM check 0x31C3 (RevEng
    catalogue); the 4.5 examples: CMD0 -> 1001010 (the frame 40 00 00 00 00
    95), CMD17 -> 0101010, the response of CMD17 -> 0110011, 512 bytes of
    0xFF -> CRC16 0x7FA1."""
    msg = [b for ch in b"123456789" for b in S.to_bits(ch, 8)]
    assert S.crc7(msg) == 0x75 and S.crc16(msg) == 0x31C3
    cmd0 = S.command_bits(0, 0)
    assert S.from_bits(cmd0) == 0x400000000095
    assert S.command_bits(17, 0)[40:47] == [0, 1, 0, 1, 0, 1, 0]
    resp = [0, 0] + S.to_bits(17, 6) + S.to_bits(0x00000900, 32)
    assert S.to_bits(S.crc7(resp), 7) == [0, 1, 1, 0, 0, 1, 1]
    assert S.crc16([1] * 4096) == 0x7FA1
    cid = S.make_cid()
    assert S.crc7(S.to_bits(cid >> 8, 120)) == (cid >> 1) & 0x7F and cid & 1


def test_sdcard_program_assembles_strict_with_no_diagnostic():
    """L2-DEADLINE: every pair proved at the .tick of 12 clocks, nothing
    unbounded, no .bounded; 119 words inside thread 0's quarter."""
    prog = program()
    assert prog.diagnostics == [] and list(prog.threads) == [0]
    report = prog.deadlines[0]
    assert report.period == FAST
    assert report.pairs and not report.infeasible and not report.unbounded
    assert report.worst_slack >= 0
    assert len(prog.words) == 119 and max(prog.words) < 0x80


# ------------------------------------------------------------ the host
def test_sdcard_identifies_a_card(backend):
    """CMD0, CMD8 (R7 echoes VHS and 0xAA), CMD55 + ACMD41 twice (busy,
    then ready with CCS), CMD2 (the CID, CRC7 over CID[127:1]), CMD3 (the
    RCA, state ident). Scaled clock, TICK_INT 12. Every frame on the bus is
    well formed and every timing inside the specification's windows; the
    program's own schedule (its header): CLK high exactly a tick less 4
    clocks (8), low at least a tick and 4 (16), every period at least two
    ticks (24), the 80 power-up clocks before CMD0."""
    bench, sd, mon, loom = setup(backend, busy_polls=1, ncr=2)
    out = identify(loom)
    check_identified(out, sd, mon, polls=2)
    highs, lows, periods = clk_times(mon)
    assert set(highs) == {FAST - 4} and min(lows) == FAST + 4
    assert min(periods) == 2 * FAST
    assert mon.frames[0]["start"] == 81                     # after 80 clocks
    host = [f for f in mon.frames if f["who"] == "host"]
    assert min(min(f["setups"]) for f in host) == 4         # SHO a slot early
    assert [f["ncr"] for f in mon.frames if f["who"] == "card"] == \
        [2] * (1 + 2 * 2) + [S.NID, 2]
    assert bench.contention_free() and loom.badop() == 0


def test_sdcard_reports_a_corrupted_response_crc(backend):
    """Error injection: the card's R7 carries one wrong CRC7 bit. The
    program still returns the 48 bits and says so in the status (a
    remainder that is not 0); the frame itself is otherwise right."""
    bench, sd, mon, loom = setup(backend, bad_crc=[S.CMD8])
    assert command(loom, S.CMD0, 0, NONE) == (None, 0x8000)
    v, st = command(loom, S.CMD8, CMD8_ARG, R48)
    assert v is not None and st & 0x8001 == 0x8000 and st & 0xFE != 0
    assert (v >> 8) & 0xFFF == CMD8_ARG
    expected = S.response48(S.CMD8, CMD8_ARG)
    assert S.to_bits(v, 48) != expected
    assert S.to_bits(v ^ 2, 48) == expected                 # the flipped bit
    assert mon.violations == [] and bench.contention_free()


@model_only("the real 400 kHz rate: over 100,000 clocks of bus time; the RTL "
            "runs the same program and sequence at TICK_INT 12")
def test_sdcard_identifies_a_card_at_400_khz(backend):
    """Identification at the rate 4.4 specifies, 100 to 400 kHz: TICK_INT
    58 at 45.45 MHz. Every CLK period at least 113.6 clocks (400 kHz), and
    inside each part of a frame 116 (391.8 kHz); high a tick less 4 clocks
    and low a tick and 4, give or take the 0 to 3 clocks a 58-clock tick
    dithers by (SEMANTICS 2), and never under 10 ns (6.6.6); the card is busy for two ACMD41s, and answers 64 clocks after
    each command, the end of the response window."""
    bench, sd, mon, loom = setup(backend, tick=ID_TICK, max_hz=S.FOD_MAX_HZ,
                                 busy_polls=2, ncr=S.NCR_MAX)
    out = identify(loom)
    check_identified(out, sd, mon, polls=3)
    highs, lows, periods = clk_times(mon)
    assert min(periods) == 2 * ID_TICK and min(periods) >= CLOCK_HZ / S.FOD_MAX_HZ
    assert all(abs(h - (ID_TICK - 4)) <= 3 for h in highs)
    assert min(lows) >= ID_TICK + 4 - 3 and min(highs + lows) >= 1
    assert bench.contention_free() and loom.badop() == 0


@model_only("error path of the window; the RTL scenarios cover the response side")
def test_sdcard_reports_no_response_and_a_version_1_card(backend):
    """A card before version 2.00 does not answer CMD8 (4.2.2): status bit
    0 and no words, after the whole window. The host then initialises with
    HCS = 0 (4.2.3) and the standard-capacity card (CCS 0) becomes ready."""
    bench, sd, mon, loom = setup(backend, v1=True, ccs=False, busy_polls=0)
    out = identify(loom)
    assert out["r7"] is None and out["r7_status"] == 0x8000 | NO_RESPONSE
    assert out["polls"] == 1 and out["ocr"] == S.OCR_BUSY | S.OCR_VDD
    assert crc_ok(out["r2_status"]) and crc_ok(out["r6_status"])
    assert sd.state == S.STBY and mon.violations == []
    acmd41 = [f for f in mon.frames if f["who"] == "host" and f["index"] == 41]
    assert acmd41[0]["arg"] == S.OCR_VDD                    # HCS 0


@model_only("error path of the window; the RTL scenarios cover the response side")
def test_sdcard_gives_up_after_the_response_window(backend):
    """No card at all: CMD8 and CMD55 both end with the status alone, bit 0,
    after the 66 clocks the program waits (the 64 of the window and two
    more); the next command still goes out at least 8 clocks later."""
    bench, sd, mon, loom = setup(backend, absent=True)
    assert command(loom, S.CMD0, 0, NONE) == (None, 0x8000)
    assert command(loom, S.CMD8, CMD8_ARG, R48) == (None, 0x8000 | NO_RESPONSE)
    assert command(loom, S.CMD55, 0, R48) == (None, 0x8000 | NO_RESPONSE)
    host = [f for f in mon.frames if f["who"] == "host"]
    assert [f["index"] for f in host] == [0, 8, 55]
    assert host[2]["start"] - host[1]["end"] - 1 == 66 + 8
    assert mon.violations == [] and bench.contention_free()
