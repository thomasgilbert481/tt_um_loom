"""L3 for the EnOcean ERP1 programs, on the model and the RTL.

``firmware/enocean_tx.loom`` (thread 0; TX = OUT0, EN = OUT1) builds an ERP1
subtelegram from the host's bytes (RORG .. STATUS), adds the HASH, codes it
8/12 behind the preamble and SOF and sends it at 125 kbit/s, up to three
times in the subtelegram slots; ``firmware/enocean_rx.loom`` (thread 1; RX =
IN1) decodes frames from an ASK receiver's data output, checks the sync
bits and the HASH, drops repeats and reports. The reference is
``tools.protomodels.enocean``, written from EnOcean's ERP1 V1.2, the EEP
2.6.7 and ESP3 v1.58 documents, and cross-checked with a port of rtl_433's
decoder.

Expected values come from the documents (through the model's cited
constants) and from SEMANTICS, never from what the model or the RTL did.
The transmitter's edges are latched (SEMANTICS 6.10), so every edge lies
on a tick edge of the fractional divider; each is checked within one clock
of a whole number of bit times after EN's rise.

Clock and time scale. Every scenario counts clocks of the signed-off
45.45 MHz clock. The transmitter's single-subtelegram scenarios run at the
real rate on both backends (TICK_INT 363, TICK_FRAC 154: 363.60 clocks, a
bit of 8.000 us; one RPS subtelegram is about 41 k clocks). The three-
subtelegram scenario runs on the model only, on a scaled time base (a bit
of 128 clocks, 2.84 times faster) with the real 125-bit slot, because the
third subtelegram starts up to 36 ms after the first.

Every body here is named ``test_enocean_*``: test/test_fw.py collects the
bodies of all modules into one namespace.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import enocean as E
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
TX_SRC = FIRMWARE / "enocean_tx.loom"
RX_SRC = FIRMWARE / "enocean_rx.loom"
CLOCK = 1e9 / 22                    # 45.45 MHz, the signed-off clock
TX_INT, TX_FRAC = 363, 154          # a bit: 363.60 clocks = 8.000 us
TX_BIT = TX_INT + TX_FRAC / 256.0
SLOT = 125                          # bits in 1 ms at 125 kbit/s
TXID = 0x01A2B3C4

#: A press of button AI (F6-02-01, [EEP] p15-16): RORG, DB0, TXID, STATUS.
DB0_AI, ST_PRESS = E.rps_f6_02_01(0)
RPS_AI = E.subtelegram(E.RORG_RPS, [DB0_AI], TXID, ST_PRESS)
#: A 4BS data telegram (LRN bit DB0.3 = 1, [EEP] p28) with STATUS bit 7
#: set, so its HASH is the CRC-8 ([ERP1] p13 Table 3).
FOURBS_CRC = E.subtelegram(E.RORG_4BS, [0x00, 0x00, 0x7F, 0x08], TXID, 0x80)


def bench_for(backend):
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD", "BE", "DMEM"), imem_words=512)
    return backend.bench()


def command(body, count=1, slot=SLOT):
    """enocean_tx's words (its header) for RORG .. STATUS ``body``."""
    body = list(body)
    words = [count << 8 | len(body), slot]
    for i in range(0, len(body), 2):
        lo = body[i + 1] if i + 1 < len(body) else 0
        words.append(body[i] << 8 | lo)
    return words


def test_enocean_model_matches_the_sources():
    """The model against the documents: crc8 gives CRC-8/SMBUS's check
    value 0xF4 (RevEng) and the four CRCs [ESP3] publishes (s3.2.1 header
    2B and data 36, s3.2.3 header 70 and data 0E), so it is the CRC of
    [ERP1] s4.3.3; the preamble and SOF variant 2 are code12(0xB6) with
    Sync 01 ([ERP1] p9); the coded bytes follow p9's table; decoding and
    rtl_433's decoder, ported, read a frame back."""
    assert E.crc8(b"123456789") == 0xF4
    assert E.crc8([0x00, 0x0F, 0x07, 0x01]) == 0x2B
    assert E.crc8(E.ESP3_TELEGRAM + bytes.fromhex("03FFFFFFFF4D00")) == 0x36
    assert E.crc8([0x00, 0x01, 0x00, 0x05]) == 0x70 and E.crc8([0x02]) == 0x0E
    assert E.code12(0xB6, False) == E.PREAMBLE + E.SOF2
    # bit7 bit6 bit5 !bit5 bit4 bit3 bit2 !bit2 bit1 bit0 Sync !Sync
    assert E.code12(0b10110010, True) == [1, 0, 1, 0, 1, 0, 0, 1, 1, 0, 1, 0]
    assert RPS_AI == [0xF6, 0x10, 0x01, 0xA2, 0xB3, 0xC4, 0x30, 0x50]
    assert sum(RPS_AI[:-1]) & 0xFF == RPS_AI[-1]
    bits = E.frame_bits(FOURBS_CRC)
    assert E.decode_bits(bits[12:]) == ("ok", FOURBS_CRC) and E.check(FOURBS_CRC)
    assert E.rtl433_decode([1] * 5 + bits + [1] * 5) == FOURBS_CRC
    assert len(bits) == E.subtelegram_bits(len(FOURBS_CRC)) == 144


def test_enocean_tx_assembles_strict_with_no_diagnostic():
    """L2-DEADLINE: clean under --strict, every pair proved at the .tick
    of 128 clocks, nothing unbounded; 135 words: 109 in thread 0's quarter
    and 26 at 448..473, below its data block at 480..506."""
    tx = assemble_file(TX_SRC, isa=ISA, strict=True)
    assert tx.diagnostics == [] and list(tx.threads) == [0]
    rep = tx.deadlines[0]
    assert rep.period == 128 and rep.pairs and not rep.infeasible
    assert not rep.unbounded and rep.worst_slack > 0
    assert len(tx.words) == 135
    assert sum(1 for a in tx.words if a < 128) == 109
    assert all(a < 128 or 448 <= a < 480 for a in tx.words)


# ------------------------------------------------------------ transmitter
def start_tx(backend, tick=TX_INT, frac=TX_FRAC, extra=(), rx=None):
    bench = bench_for(backend)
    tx = bench.add(E.EdgeLog("OUT0"))
    en = bench.add(E.EdgeLog("OUT1"))
    for m in extra:
        bench.add(m)
    loom = backend.loom(bench, isa=ISA)
    loom.load(assemble_file(TX_SRC, isa=ISA, strict=True))
    loom.write_csr(0, "TICK_INT", tick)
    loom.write_csr(0, "TICK_FRAC", frac)
    if rx is not None:
        loom.load(assemble_file(RX_SRC, isa=ISA, strict=True))
        loom.write_csr(1, "TICK_INT", rx[0])
        loom.write_csr(1, "TICK_FRAC", rx[1])
        loom.run([0, 1])
    else:
        loom.run(0)
    return bench, tx, en, loom


def frames_of(tx_edges, en_edges, bit):
    """For each EN-high window: (rise, fall, the TX level in each bit from
    two bits after the rise), every TX edge checked to lie within one clock
    of a whole number of bits after the rise."""
    out = []
    for (rise, v1), (fall, v0) in zip(en_edges[::2], en_edges[1::2]):
        assert (v1, v0) == (1, 0)
        inside = [(c, lv) for c, lv in tx_edges if rise < c < fall]
        n_bits = int(round((fall - rise) / bit)) - 3     # emission and tail
        levels, lv, k = [], 0, 0
        for n in range(n_bits):
            t = rise + (n + 2) * bit
            while k < len(inside) and inside[k][0] <= t + 1:
                c, lv = inside[k]
                assert abs((c - rise) / bit - round((c - rise) / bit)) * bit <= 1.0
                k += 1
            levels.append(lv)
        assert k == len(inside) - 1 and inside[-1][1] == 0     # TX low at the end
        out.append((rise, fall, levels))
    return out


def test_enocean_tx_sends_a_rocker_press(backend):
    """At the real rate, an F6-02-01 press of AI by 0x01A2B3C4 ([EEP]
    p15-16: DB0 0x10, STATUS 0x30, so the HASH is the sum, 0x50), one
    subtelegram: on TX the inverted ([ERP1] p7) preamble, SOF and the
    9 x 12 coded bits of [ERP1] p9 bit for bit; every edge on a whole
    bit of 8.000 us (inside 7.5 to 8.5 us); EN up two bits (16 us, inside
    the 8 to 48 us pre-preamble emission) before the first bit and down
    one bit after TX's last fall."""
    bench, tx, en, loom = start_tx(backend)
    loom.push(0, command(RPS_AI[:-1]))
    assert bench.run_until(lambda: len(en.edges) >= 2, 200 * 364, every=256)
    (rise, fall, levels), = frames_of(tx.edges, en.edges, TX_BIT)
    want = E.air_levels(E.frame_bits(RPS_AI))
    assert levels == want and len(want) == 108
    assert abs((fall - rise) - (108 + 3) * TX_BIT) <= 1
    assert E.BIT_US_MIN <= TX_BIT / CLOCK * 1e6 <= E.BIT_US_MAX
    assert abs(TX_BIT / CLOCK * 1e6 - E.BIT_US) < 0.001
    bits = [b ^ 1 for b in levels]
    assert E.decode_bits(bits[12:]) == ("ok", RPS_AI)


@model_only("a 4BS and a 15-byte VLD at the real rate; the RPS runs on the RTL")
def test_enocean_tx_sends_crc_and_long_telegrams(backend):
    """A 4BS with STATUS bit 7 set: the firmware's HASH is the CRC-8 the
    model computes ([ERP1] s4.3.3), the frame bit for bit and rtl_433's
    decoder (which always checks the CRC) reads it; then [ESP3] s3.2.1's
    published VLD telegram (D2, nine DD, 008035C4, STATUS 00: the sum),
    16 bytes with HASH, 204 bits."""
    bench, tx, en, loom = start_tx(backend)
    loom.push(0, command(FOURBS_CRC[:-1]))
    assert bench.run_until(lambda: len(en.edges) >= 2, 300 * 364, every=256)
    esp3 = list(E.ESP3_TELEGRAM) + [E.sum_hash(E.ESP3_TELEGRAM)]
    loom.push(0, command(E.ESP3_TELEGRAM))
    assert bench.run_until(lambda: len(en.edges) >= 4, 400 * 364, every=256)
    (_, _, a), (_, _, b) = frames_of(tx.edges, en.edges, TX_BIT)
    assert a == E.air_levels(E.frame_bits(FOURBS_CRC))
    assert E.rtl433_decode([1] * 4 + [x ^ 1 for x in a] + [1] * 4) == FOURBS_CRC
    assert b == E.air_levels(E.frame_bits(esp3)) and len(b) == 204


@model_only("three subtelegrams span up to 36 ms; scaled bit, real slot")
@pytest.mark.parametrize("body", [RPS_AI[:-1], FOURBS_CRC[:-1]], ids=["rps", "4bs"])
def test_enocean_tx_sends_three_subtelegrams_in_their_slots(backend, body):
    """Four commands of three subtelegrams each, a bit of 128 clocks and
    the real slot of 125 bits (1 ms): every subtelegram identical ([PTM]
    s4.3), the second starting (EN's rise) in slots 1 to 9 and the third
    in 20 to 39 after the first ([ERP1] p12 Table 2), all three inside the
    40 ms TX maturity (Table 1), none before the previous one ended, and
    the drawn slots not all the same."""
    sub = list(body) + [E.hash_of(body)]
    bench, tx, en, loom = start_tx(backend, tick=128, frac=0)
    starts = []
    for k in range(4):
        loom.push(0, command(body, count=3))
        assert bench.run_until(lambda: len(en.edges) >= 6 * (k + 1), 40 * SLOT * 128 + 50000,
                               every=1024)
    frames = frames_of(tx.edges, en.edges, 128)
    want = E.air_levels(E.frame_bits(sub))
    for k in range(4):
        (r1, f1, l1), (r2, f2, l2), (r3, f3, l3) = frames[3 * k:3 * k + 3]
        assert l1 == l2 == l3 == want
        s2, s3 = (r2 - r1) // (SLOT * 128), (r3 - r1) // (SLOT * 128)
        assert 1 <= s2 <= 9 and 20 <= s3 <= 39 and r2 > f1 and r3 > f2
        assert f3 - r1 < 40 * SLOT * 128
        starts.append((s2, s3))
    assert len(set(starts)) > 1


# --------------------------------------------------------------- receiver
RX_INT, RX_FRAC = 90, 230           # a quarter bit: 90.898 clocks
WINDOW = 12500                      # 100 ms RX maturity ([ERP1] p12) in bits
RPS_REL = E.subtelegram(E.RORG_RPS, [0x00], TXID, 0x20)   # the release


def test_enocean_rx_assembles_strict_with_no_diagnostic():
    """L2-DEADLINE: clean under --strict with no deadline pair (no WAITD:
    its waits time out on SETD deadlines), nothing unbounded; 148 words,
    128 in thread 1's quarter and 20 at 256..275 in thread 2's, below its
    data block at 320..380."""
    rx = assemble_file(RX_SRC, isa=ISA, strict=True)
    assert rx.diagnostics == [] and list(rx.threads) == [1]
    rep = rx.deadlines[1]
    assert not rep.unbounded and not rep.infeasible and not rep.pairs
    assert len(rx.words) == 148 and all(128 <= a < 276 for a in rx.words)


def report(sub):
    """enocean_rx's words (its header) for a good subtelegram ``sub``."""
    words = [len(sub)]
    for i in range(0, len(sub), 2):
        words.append(sub[i] << 8 | (sub[i + 1] if i + 1 < len(sub) else 0))
    return words


def start_rx(backend, window=WINDOW):
    bench = bench_for(backend)
    player = bench.add(E.Player("IN1"))
    loom = backend.loom(bench, isa=ISA)
    loom.load(assemble_file(RX_SRC, isa=ISA, strict=True))
    loom.write_csr(1, "TICK_INT", RX_INT)
    loom.write_csr(1, "TICK_FRAC", RX_FRAC)
    loom.run(1)
    loom.push(1, [window])
    player.t = bench.cycle + 200
    return bench, player, loom


def play_frames(player, frames, gap_us=200.0, bit_us=E.BIT_US):
    """Each frame (bytes, or logical bits) with ``gap_us`` of silence
    before and after."""
    for f in frames:
        bits = f if f and f[0] in (0, 1) and len(f) > 30 else E.frame_bits(f)
        pulses = [(0, gap_us)] + [(b ^ 1, bit_us) for b in bits] + [(0, gap_us)]
        player.play(E.merge(pulses), CLOCK)


def finish(bench, player, loom):
    if player.t > bench.cycle:
        bench.step(player.t - bench.cycle)
    bench.step(2000)
    return loom.pop_available(1)


def test_enocean_rx_decodes_a_rocker_press(backend):
    """At the real rate (8 us bits), the F6-02-01 press of AI by
    0x01A2B3C4 as an ASK receiver gives it: one report, n = 8, the bytes
    F6 10 01A2B3C4 30 and the sum 50, nothing more."""
    bench, player, loom = start_rx(backend)
    play_frames(player, [RPS_AI])
    assert loom.pop(1, 5) == report(RPS_AI) == [8, 0xF610, 0x01A2, 0xB3C4, 0x3050]
    assert finish(bench, player, loom) == []


def test_enocean_rx_reports_a_bad_sync_bit_and_a_bad_hash(backend):
    """The press with the !b2 complement of its fourth byte (A2) inverted:
    a sync error after 3 bytes (0x9003). Then the release (DB0 00, STATUS
    20) with its HASH off by one: a HASH error, n = 8 (0xA008)."""
    bad = E.frame_bits(RPS_AI)
    k = 12 * (1 + 3) + 7                    # byte 3's !b2
    bad[k] ^= 1
    rel = list(RPS_REL)
    rel[-1] = (rel[-1] + 1) & 0xFF
    bench, player, loom = start_rx(backend)
    play_frames(player, [bad, rel])
    assert loom.pop(1, 2) == [0x9003, 0xA008]
    assert finish(bench, player, loom) == []


def test_enocean_rx_drops_repeats(backend):
    """Three identical subtelegrams of the press 300 us apart (inside the
    100 ms window): one report. Then the release, a different telegram:
    reported."""
    bench, player, loom = start_rx(backend)
    play_frames(player, [RPS_AI] * 3 + [RPS_REL], gap_us=150.0)
    assert loom.pop(1, 5) == report(RPS_AI)
    bench.step(max(0, player.t - bench.cycle))      # play the rest first
    assert loom.pop(1, 5) == report(RPS_REL)
    assert finish(bench, player, loom) == []


@model_only("rate tolerance on the model; the RTL runs the nominal rate")
@pytest.mark.parametrize("off", [-0.08, -0.05, 0.05, 0.07])
def test_enocean_rx_decodes_off_rate_frames(backend, off):
    """Bits 5 % short and long ([ERP1] p7 s1.6 asks receivers for 5 %),
    8 % short and 7 % long: the 4BS with its CRC and [ESP3] s3.2.1's
    16-byte VLD telegram both reported, nothing else. (Found while writing:
    8 % long and 10 % either way fail, the receiver's window is about -8 to
    +7 %.)"""
    esp3 = list(E.ESP3_TELEGRAM) + [E.sum_hash(E.ESP3_TELEGRAM)]
    bench, player, loom = start_rx(backend)
    play_frames(player, [FOURBS_CRC, esp3], bit_us=E.BIT_US * (1 + off))
    assert loom.pop(1, 7) == report(FOURBS_CRC)
    assert loom.pop(1, 9) == report(esp3)
    assert finish(bench, player, loom) == []


@model_only("error and window paths on the model")
def test_enocean_rx_length_errors_and_the_window(backend):
    """With a window of 400 bits: a frame of 22 bytes with no EOF is a
    length error at 21 (0xB015); a good 7-byte frame (under the 8 of RORG,
    one data byte, TXID, STATUS, HASH) a length error (0xB007); the press,
    reported; its repeat 300 us later dropped; the press again 3.5 ms (437
    bits) after that report, the window run out: reported again."""
    bench, player, loom = start_rx(backend, window=400)
    long_bits = E.code12(0xB6, False)
    for i in range(22):
        long_bits += E.code12(0x55, False)
    short = [0xD5, 0x01, 0xC4, 0x30]
    short = short + [0x00, 0x00, E.sum_hash(short + [0x00, 0x00])]
    play_frames(player, [long_bits, short, RPS_AI, RPS_AI])
    play_frames(player, [RPS_AI], gap_us=1500.0)
    assert loom.pop(1, 2) == [0xB015, 0xB007]
    assert loom.pop(1, 5) == report(RPS_AI)
    assert loom.pop(1, 5) == report(RPS_AI)
    assert finish(bench, player, loom) == []


# -------------------------------------------------------------- together
def test_enocean_tx_and_rx_together(backend):
    """enocean_tx on thread 0 sends the release (F6 00, STATUS 20) of
    0x01A2B3C4 as one subtelegram; OUT0 is wired to IN1 and enocean_rx on
    thread 1 decodes it, both at the real rate: one report, the bytes the
    model builds, HASH included."""
    wire = E.Wire("OUT0", "IN1")
    bench, tx, en, loom = start_tx(backend, extra=[wire], rx=(RX_INT, RX_FRAC))
    loom.push(1, [WINDOW])
    loom.push(0, command(RPS_REL[:-1]))
    assert loom.pop(1, 5) == report(RPS_REL)
    bench.step(4000)
    assert loom.pop_available(1) == []


@model_only("three subtelegrams span up to 36 ms at the real rate")
def test_enocean_tx_and_rx_three_subtelegrams(backend):
    """The 4BS (CRC) as three subtelegrams in their slots, TX wired to RX at
    the real rate: one report (the two repeats dropped), then nothing."""
    wire = E.Wire("OUT0", "IN1")
    bench, tx, en, loom = start_tx(backend, extra=[wire], rx=(RX_INT, RX_FRAC))
    loom.push(1, [WINDOW])
    loom.push(0, command(FOURBS_CRC[:-1], count=3))
    assert loom.pop(1, 7) == report(FOURBS_CRC)
    assert bench.run_until(lambda: len(en.edges) >= 6, 40 * SLOT * 364, every=4096)
    bench.step(4000)
    assert loom.pop_available(1) == [] and len(en.edges) == 6
