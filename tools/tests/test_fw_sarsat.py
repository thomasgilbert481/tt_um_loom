"""L3 for the COSPAS-SARSAT 406 MHz beacon message programs, on the model and the RTL.

``firmware/sarsat_tx.loom`` (thread 0; DATA = OUT0, MOD = OUT1, KEY = OUT2)
is a first-generation distress beacon's digital message generator: it takes
the message bits from the host, computes both BCH codes, adds bit and frame
sync and sends the burst biphase-L after 160 ms of carrier, then repeats it
after a randomised period. ``firmware/sarsat_rx.loom`` (thread 1; RX = IN0)
decodes bursts from a phase demodulator's data output. The reference is
``tools.protomodels.sarsat``, written from C/S T.001 (Issue 4 Rev. 7) and
checked against the document's two worked BCH examples (Annex B1, B2).

Expected values come from the document (through the model's cited
constants) and from SEMANTICS, never from what the model or the RTL did.

Clock and time scale. Every scenario counts clocks of the signed-off
45.45 MHz clock. The transmitter takes its rate from the host: one tick is
a half bit. At the real rate (400 bps, a half of 1.25 ms) TICK_INT 56818
and TICK_FRAC 47 give 56818.18 clocks; a long burst is 520 ms, 23.6 M
clocks, far beyond an RTL run. The RTL scenarios therefore run on a scaled
time base, TICK_INT 64 (a half of 64 clocks, 887.8 times faster), stated
here and in the README: the program's logic is the same at any tick. One
model scenario (``test_sarsat_tx_real_rate``) runs the real tick and checks
the carrier and every bit time of a whole short burst in real
milliseconds.

Every body here is named ``test_sarsat_*``: test/test_fw.py collects the
bodies of all modules into one namespace.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import sarsat as S
from tools.protomodels.somfy import EdgeLog, Player, Wire, merge
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
TX_SRC = FIRMWARE / "sarsat_tx.loom"
RX_SRC = FIRMWARE / "sarsat_rx.loom"
CLOCK = 1e9 / 22                    # 45.45 MHz, the signed-off clock
REAL_INT, REAL_FRAC = 56818, 47     # 56818.18 clocks: a half of 1.25 ms
TICK = 64                           # the scaled tick (a half), clocks
TAB = 0x1E0                         # sarsat_tx's table (its header)


def bench_for(backend):
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD", "BE", "BEENC", "DMEM"),
                             imem_words=512)
    return backend.bench()


def words_of(bits, n):
    """``bits`` packed MSB first into ``n`` 16-bit words, zero padded."""
    bits = list(bits) + [0] * (16 * n - len(bits))
    return [S.bits_value(bits[16 * k:16 * k + 16]) for k in range(n)]


def command(m, base, mask=0, self_test=None):
    """sarsat_tx's nine host words (its header) for message ``m`` (bits 1
    onwards): the control word, PDF-1 in four words, the tail in two, the
    period's base in ticks and the jitter mask."""
    st = m[15:24] == S.SELF_TEST_SYNC if self_test is None else self_test
    tail = m[106:132] if m[24] else m[106:112]
    return [int(st)] + words_of(m[24:85], 4) + words_of(tail, 2) + [base, mask]


def test_sarsat_model_matches_the_document():
    """The model against C/S T.001: Annex B1's BCH-1 of the worked short
    message (bits 86-106 of its hex are the printed code), Annex B2's BCH-2
    of the worked PDF-2, both generators as the products of their printed
    factors, B2's PDF-2 rebuilt from its position (43 deg 33.63' N, 1 deg
    28.85' E, internal), and the parsed B1 message: country 366, short,
    BCH-1 good. The frame syncs differ in their last eight bits (2.2.4.2)."""
    b = S.bits_of_hex(S.B1_HEX, 88)
    assert S.bch(b[:61], S.BCH1_G) == S.bits_of_str(S.B1_BCH) == b[61:82]
    assert S.bch(S.bits_of_str(S.B2_PDF2), S.BCH2_G) == S.bits_of_str(S.B2_BCH)
    assert S.gf2_mul(S.gf2_mul(S.M1, S.M3), S.M5) == S.BCH1_G
    assert S.gf2_mul(*S.B2_FACTORS) == S.BCH2_G
    assert S.user_location_pdf2(43, 33.63, 1, 28.85) == S.bits_of_str(S.B2_PDF2)
    p = S.parse(S.b1_message())
    assert (p["country"], p["long"], p["bch1_ok"], p["bch2_ok"]) == (366, False, True, None)
    assert S.message(b[:61], b[82:88])[24:112] == b
    assert [x ^ y for x, y in zip(S.FRAME_SYNC, S.SELF_TEST_SYNC)] == [0] + [1] * 8
    q = S.parse(S.b2_long_message(True))
    assert q["self_test"] and q["long"] and q["bch1_ok"] and q["bch2_ok"]
    assert len(S.halves(S.b1_message())) == 224 and S.CARRIER_HALVES == 128


def test_sarsat_tx_assembles_strict_with_no_diagnostic():
    """L2-DEADLINE: clean under --strict, every pair proved at the .tick of
    64 clocks, nothing unbounded, no ``.bounded``; 126 words of code in
    thread 0's quarter and 15 table words at the top of thread 3's."""
    tx = assemble_file(TX_SRC, isa=ISA, strict=True)
    assert tx.diagnostics == [] and sorted(tx.threads) == [0, 3]
    rep = tx.deadlines[0]
    assert rep.period == TICK and rep.pairs and not rep.infeasible
    assert not rep.unbounded and rep.worst_slack > 0
    code = [a for a in tx.words if a < 128]
    assert len(code) == 126 and len(tx.words) == 141
    assert all(a < 128 or TAB <= a < 0x200 for a in tx.words)


# ------------------------------------------------------------ transmitter
def start_tx(backend, tick=TICK, frac=0, extra=(), with_rx=None):
    bench = bench_for(backend)
    logs = [bench.add(EdgeLog(p)) for p in ("OUT0", "OUT1", "OUT2")]
    for m in extra:
        bench.add(m)
    loom = backend.loom(bench, isa=ISA)
    loom.load(assemble_file(TX_SRC, isa=ISA, strict=True))
    loom.write_csr(0, "TICK_INT", tick)
    if frac:
        loom.write_csr(0, "TICK_FRAC", frac)
    if with_rx is not None:
        loom.load(assemble_file(RX_SRC, isa=ISA, strict=True))
        loom.write_csr(1, "TICK_INT", with_rx)
        loom.run([0, 1])
    else:
        loom.run(0)
    return bench, logs, loom


def level_at(edges, t, initial=0):
    lv = initial
    for c, v in edges:
        if c > t:
            break
        lv = v
    return lv


def burst_at(logs, k, half, nbits):
    """The ``k``-th burst on the logs: its halves sampled mid-half from the
    first DATA edge after MOD rose, and its times in clocks."""
    data, mod, key = (lg.edges for lg in logs)
    key_rise, key_fall = key[2 * k][0], key[2 * k + 1][0]
    mod_rise, mod_fall = mod[2 * k][0], mod[2 * k + 1][0]
    assert key[2 * k][1] == 1 and mod[2 * k][1] == 1
    t0 = next(c for c, _ in data if c >= mod_rise)
    lv = [level_at(data, t0 + (i + 0.5) * half) for i in range(2 * nbits)]
    inside = [c for c, _ in data if t0 <= c < t0 + 2 * nbits * half - half / 2]
    return dict(key_rise=key_rise, key_fall=key_fall, mod_rise=mod_rise,
                mod_fall=mod_fall, t0=t0, halves=lv, inside=inside)


def check_burst(b, m, half, jitter):
    """One burst against [T001]: the halves are biphase-L of the message
    (2.3.5) and every DATA edge is a whole number of halves from the first
    (within ``jitter`` clocks: the slot grid's dither on a fractional
    tick); 160 ms of carrier +1 percent before the first half (2.2.3) and
    440 or 520 ms +1 percent of KEY in all (2.2.2), converted from clocks
    at 1.25 ms a half (2.2.4: 400 bps); MOD high for the message only."""
    n = len(m)
    assert b["halves"] == S.halves(m)
    for c in b["inside"]:
        k = round((c - b["t0"]) / half)
        assert abs(c - b["t0"] - k * half) <= jitter
    ms = S.HALF_US / 1000.0 / half                  # real ms per clock
    carrier = (b["t0"] - b["key_rise"]) * ms
    total = (b["key_fall"] - b["key_rise"]) * ms
    assert S.CARRIER_MS <= carrier <= S.CARRIER_MS * 1.01
    assert S.TOTAL_MS[n] <= total <= S.TOTAL_MS[n] * 1.01
    assert 0 < b["t0"] - b["mod_rise"] <= 8
    assert -jitter <= b["mod_fall"] - (b["t0"] + 2 * n * half) <= 16


def send(backend, m, base=1000, mask=0, bursts=1, tick=TICK, frac=0):
    bench, logs, loom = start_tx(backend, tick, frac)
    loom.push(0, command(m, base, mask))
    half = tick + frac / 256.0
    limit = int((bursts * max(base + mask, 600) + 200) * half)
    assert bench.run_until(lambda: len(logs[2].edges) >= 2 * bursts, limit, every=64)
    return logs, half


def test_sarsat_tx_sends_the_document_example(backend):
    """Annex B1's worked message (short, user protocol, serial, country
    366) as host words: on DATA, bit sync, frame sync 000101111, the
    message's bits 25-112 with the BCH-1 the firmware computed, which is
    the document's 001011001010101001001, every half biphase-L and on the
    tick to the clock; carrier and burst lengths inside 2.2.2 and 2.2.3."""
    m = S.b1_message()
    logs, half = send(backend, m)
    b = burst_at(logs, 0, half, len(m))
    check_burst(b, m, half, 0)
    got = S.unbiphase(b["halves"])
    assert got[85:106] == S.bits_of_str(S.B1_BCH)
    assert S.parse(got)["country"] == 366 and not S.parse(got)["self_test"]


def lfsr_steps(seed=0xACE1):
    """sarsat_tx's jitter source: a 16-bit Galois LFSR, right shift, taps
    0xB400 (its header); yields the state after each step."""
    s = seed
    while True:
        s = (s >> 1) ^ (0xB400 if s & 1 else 0)
        yield s


def test_sarsat_tx_long_self_test_and_repeats(backend):
    """A long user-location message (B1's PDF-1 with the format flag set,
    B2's PDF-2) in self-test: frame sync 011010000 (2.2.4.2), BCH-2 the
    firmware computed on the CRC unit equal to the model's, and the burst
    sent again with no new command after the host's period of 450 halves
    from KEY rise to KEY rise, to the clock (mask 0: no jitter)."""
    m = S.b2_long_message(self_test=True)
    logs, half = send(backend, m, base=450, bursts=2)
    b0, b1 = (burst_at(logs, k, half, len(m)) for k in (0, 1))
    for b in (b0, b1):
        check_burst(b, m, half, 0)
    assert b1["key_rise"] - b0["key_rise"] == 450 * half
    assert S.unbiphase(b0["halves"])[15:24] == S.SELF_TEST_SYNC


@model_only("four bursts, 110 k clocks; the RTL checks a repeat to the clock in "
            "test_sarsat_tx_long_self_test_and_repeats")
def test_sarsat_tx_randomises_the_period(backend):
    """The repetition period is randomised ([T001] 2.2.1): with mask 63
    the k-th repeat comes base + j_k halves after the previous KEY rise,
    j = (LFSR & mask) - ((LFSR & mask) >> 5) from the header's LFSR, to
    the clock, and the periods differ. With the real constants (base 38000
    halves, mask 0x0FFF) j spans 0 to 3968 halves: 47.5 to 52.46 s,
    inside 2.2.1's 47.5 to 52.5 s."""
    m = S.b1_message()
    logs, half = send(backend, m, base=400, mask=63, bursts=4)
    rises = [c for c, v in logs[2].edges if v == 1]
    lf = lfsr_steps()
    want = []
    for _ in range(3):
        j = next(lf) & 63
        want.append(400 + j - (j >> 5))
    assert [b - a for a, b in zip(rises, rises[1:])] == [w * half for w in want]
    assert len(set(want)) > 1
    jmax = 0x0FFF - (0x0FFF >> 5)
    lo, hi = 38000 * S.HALF_US / 1e6, (38000 + jmax) * S.HALF_US / 1e6
    assert S.REP_MIN_S <= lo and hi <= S.REP_MAX_S and (lo, round(hi, 3)) == (47.5, 52.46)


@model_only("real rate: a short burst is 20 M clocks at 45.45 MHz (about 6.5 minutes on the model)")
def test_sarsat_tx_real_rate(backend):
    """At 45.45 MHz with TICK_INT 56818, TICK_FRAC 47 (a half of 1.25 ms,
    [T001] 2.2.4's 400 bps): Annex B1's message, its halves biphase-L, every
    DATA edge within 3 clocks (66 ns) of a whole number of halves from the
    first, 160 ms of carrier and 440 ms in all within 2.2.2 and 2.2.3's
    +1 percent, and the bit rate 400 bps within 0.01 percent (2.2.4 allows
    1 percent)."""
    m = S.b1_message()
    logs, half = send(backend, m, base=40000, tick=REAL_INT, frac=REAL_FRAC)
    b = burst_at(logs, 0, half, len(m))
    check_burst(b, m, half, 3)
    span = b["inside"][-1] - b["inside"][0]
    k = round(span / half)
    rate = CLOCK / (2 * span / k)
    assert abs(rate - S.BIT_RATE) / S.BIT_RATE < 1e-4


# --------------------------------------------------------------- receiver
RX_TICK = 32                        # an eighth of a bit (sarsat_rx's header)
RX_HALF = 4 * RX_TICK               # 128 clocks: the scaled half for the receiver
RX_EQ_HZ = RX_HALF / (S.HALF_US * 1e-6)
RX_REAL_INT, RX_REAL_FRAC = 14204, 140   # 14204.55 clocks at 45.45 MHz


def test_sarsat_rx_assembles_strict_with_no_diagnostic():
    """L2-DEADLINE: clean under --strict with no deadline pair (its waits
    time out on SETD deadlines), nothing unbounded; 127 words in thread
    1's quarter, so it runs beside sarsat_tx; its buffer is 0x1C0-0x1C7."""
    rx = assemble_file(RX_SRC, isa=ISA, strict=True)
    assert rx.diagnostics == [] and list(rx.threads) == [1]
    assert not rx.deadlines[1].unbounded and not rx.deadlines[1].infeasible
    assert len(rx.words) == 127 and all(128 <= a < 256 for a in rx.words)


def report(m):
    """sarsat_rx's report (its header) for message ``m`` from the model's
    parse: the status word, then bits 25 onwards packed MSB first in 16-bit
    words, the last word's low eight bits zero."""
    p = S.parse(m)
    status = (p["self_test"] << 15 | p["long"] << 14 | (not p["bch1_ok"]) << 13
              | (p["bch2_ok"] is False) << 12 | p["country"])
    d = list(m[24:])
    return [status] + words_of(d, (len(d) + 15) // 16)


def start_rx(backend, tick=RX_TICK, frac=0):
    bench = bench_for(backend)
    player = bench.add(Player("IN0"))
    loom = backend.loom(bench, isa=ISA)
    loom.load(assemble_file(RX_SRC, isa=ISA, strict=True))
    loom.write_csr(1, "TICK_INT", tick)
    if frac:
        loom.write_csr(1, "TICK_FRAC", frac)
    loom.run(1)
    return bench, player, loom


def burst_pulses(m, half_us=S.HALF_US, lead_us=10000.0):
    """The data line for message ``m``: low for ``lead_us`` (the carrier's
    end, MOD low), the halves, then low."""
    return merge([(0, lead_us)] + [(lv, half_us) for lv in S.halves(m)] + [(0, 20000.0)])


def rx_reports(backend, pulses, sizes, hz=RX_EQ_HZ, tick=RX_TICK, frac=0):
    """Play ``pulses`` (real us) into sarsat_rx; pop reports of ``sizes``
    words, then return them and whatever else it pushed."""
    bench, player, loom = start_rx(backend, tick, frac)
    player.t = bench.cycle + 200            # after the host's loading
    player.play(pulses, hz)
    got = [loom.pop(1, k) for k in sizes]
    if player.t > bench.cycle:
        bench.step(player.t - bench.cycle)
    bench.step(32 * tick)
    return got, loom.pop_available(1)


def test_sarsat_rx_decodes_the_self_test_example(backend):
    """Annex B1's worked message with the self-test frame sync (2.2.4.2):
    one report of seven words, status bit 15 (self-test), short, both
    flags of the BCH checks clear, country 366 (bits 27-36), then bits
    25-112 as sent."""
    m = S.b1_message(self_test=True)
    got, rest = rx_reports(backend, burst_pulses(m), [7])
    assert got == [report(m)] and rest == []
    assert got[0][0] == 0x8000 | 366


def test_sarsat_rx_reports_bch_errors(backend):
    """A long user-location message with one bit of PDF-1 (bit 40) and
    one of PDF-2 (bit 120) flipped on the line: the report says both BCH
    checks failed (bits 13 and 12) and gives the bits as received."""
    m = S.b2_long_message()
    bad = list(m)
    bad[39] ^= 1
    bad[119] ^= 1
    got, rest = rx_reports(backend, burst_pulses(bad), [9])
    p = S.parse(bad)
    assert not p["bch1_ok"] and p["bch2_ok"] is False
    assert got == [report(bad)] and rest == []
    assert got[0][0] >> 12 == 0b0111


def test_sarsat_rx_reports_a_broken_burst(backend):
    """A long burst cut off after bit 60 (the line stays low): one word,
    bit 11 set and the 36 bits after bit 24 that were received."""
    m = S.b2_long_message()
    pulses = merge([(0, 10000.0)] + [(lv, S.HALF_US) for lv in S.halves(m)[:120]]
                   + [(0, 20000.0)])
    got, rest = rx_reports(backend, pulses, [1])
    assert got == [[0x0800 | 36]] and rest == []


@model_only("rate margins: the RTL runs the nominal rate")
@pytest.mark.parametrize("rate", [0.99, 1.01, 0.85, 1.15])
def test_sarsat_rx_decodes_off_rate_bursts(backend, rate):
    """[T001] 2.2.4 allows 400 bps +-1 percent: at 396 and 404 bps the long
    message decodes, and so it does 15 percent off (the receiver re-times
    every bit on its mid-bit edge, a window of 6 to 10 eighths of a bit)."""
    m = S.b2_long_message()
    got, rest = rx_reports(backend, burst_pulses(m, half_us=S.HALF_US / rate), [9])
    assert got == [report(m)] and rest == []


@model_only("rate margins: the RTL runs the nominal rate")
@pytest.mark.parametrize("rate", [0.7, 1.4])
def test_sarsat_rx_refuses_far_off_rate_bursts(backend, rate):
    """30 percent slow or 40 percent fast: the mid-bit edges fall outside the
    window and nothing is reported as a good frame."""
    m = S.b2_long_message()
    bench, player, loom = start_rx(backend)
    player.t = bench.cycle + 200
    player.play(burst_pulses(m, half_us=S.HALF_US / rate), RX_EQ_HZ)
    bench.step(player.t - bench.cycle + 64 * RX_TICK)
    got = loom.pop_available(1)
    assert len(got) <= 1 and all(w & 0x0800 for w in got)


TX_LOOP_TICK = 2 * RX_HALF // 2     # the transmitter's half at the receiver's rate


def test_sarsat_tx_and_rx_together(backend):
    """sarsat_tx (thread 0, a half of 128 clocks) into sarsat_rx (thread 1,
    an eighth of a bit of 32 clocks) over a board wire OUT0 to IN0: the
    long user-location message sent with its BCH codes computed by the
    transmitter is received with both checks good, country 366, PDF-2 the
    position of Annex B2."""
    m = S.b2_long_message()
    wire = Wire("OUT0", "IN0")
    bench, logs, loom = start_tx(backend, TX_LOOP_TICK, extra=[wire], with_rx=RX_TICK)
    loom.push(0, command(m, 1000))
    got = loom.pop(1, 9)
    assert got == report(m) and got[0] == 0x4000 | 366
    rx_bits = sum(([(w >> (15 - i)) & 1 for i in range(16)] for w in got[1:8]), [])
    assert rx_bits[82:108] == S.bits_of_str(S.B2_PDF2)
