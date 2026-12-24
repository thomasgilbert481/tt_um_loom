"""L3 for the Qi wireless-power packet programs, on the model and the RTL.

``firmware/qi_rx_tx.loom`` (thread 0; TX = OUT0) is the power receiver's
side: it turns host words into Qi packets (preamble, header, message,
checksum; 11-bit bytes in the differential bi-phase code) on one pin, the
logic-level control of the load modulator, repeated with a gap as a real
receiver repeats its Control Error and Received Power packets.
``firmware/qi_decode.loom`` (thread 1; RX = IN0) is the power transmitter's
side, reading a demodulated copy of that signal. The reference is
``tools.protomodels.qi``, written from the WPC Qi Communications Physical
Layer v1.3 and the Qi v1.2.3 Interface Definitions.

Expected values come from the specification (through the model's cited
constants) and from SEMANTICS, never from what the model or the RTL did.

Clock and time scale. Every scenario counts clocks of the signed-off
45.45 MHz clock. One tick of both programs is half a bit. At the real
2 kbit/s a half-bit is 250 us, 11,363.6 clocks (TICK_INT 11363, TICK_FRAC
163), and one Control Error packet is 1 M clocks, beyond the RTL budget;
so the RTL scenarios run the transmitter at 72 clocks a half-bit (1.58
us, a bit rate 158 times the real one) and the decoder at 96 clocks a
quarter-bit (192 a half-bit, 59 times the real rate; the decoder needs a
half-bit over about 152 clocks, see its header), stated here and in the
README: the programs' logic is the same at any tick. ``test_qi_tx_real_rate_every_half_bit`` runs the real
rate on the model and checks every half-bit against the specification.

Every body here is named ``test_qi_*``: test/test_fw.py collects the bodies
of all modules into one namespace.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import qi as Q
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
TX_SRC = FIRMWARE / "qi_rx_tx.loom"
DEC_SRC = FIRMWARE / "qi_decode.loom"
CLOCK = 1e9 / 22                    # 45.45 MHz, the signed-off clock
HALF = 72                           # scaled half-bit on the RTL, clocks
REAL_INT, REAL_FRAC = 11363, 163    # 250.000 us at 45.45 MHz
REAL_HALF = REAL_INT + REAL_FRAC / 256.0
TX_WORDS = 149                      # 120 code and data words + the 29-word buffer
BUF = 0x1E3


def bench_for(backend):
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD", "DMEM"), imem_words=512)
    return backend.bench()


def test_qi_programs_assemble_strict_with_no_diagnostic():
    """L2-DEADLINE: the transmitter is clean under --strict, every pair
    proved at its .tick of 72 clocks with no late staged edge and nothing
    unbounded; its code is in thread 0's quarter, its 29-word packet buffer
    at the top of thread 3's (0x1E3..0x1FF)."""
    tx = assemble_file(TX_SRC, isa=ISA, strict=True)
    assert tx.diagnostics == [] and list(tx.threads) == [0]
    rep = tx.deadlines[0]
    assert not rep.infeasible and not rep.unbounded and rep.pairs
    assert rep.period == HALF and rep.worst_slack >= 5
    assert len(tx.words) == TX_WORDS
    assert all(a < 128 or BUF <= a < 512 for a in tx.words)
    assert len([a for a in tx.words if a >= 128]) == 29


def test_qi_model_matches_the_spec():
    """The model against [CPL]: Figure 4's byte 0x35 (start 0, 1010 1100
    LSB first, parity 1 for four ONEs, stop 1); Table 5's sizes at every
    boundary; the checksum is the XOR (2.4.3); a ONE has two edges and a
    ZERO one (2.2); an odd number of bytes leaves the modulator on, so
    switching it off adds an edge (2.4.5); the decoder reads back what the
    coder made and finds a parity and a checksum error."""
    assert Q.byte_bits(0x35) == [0, 1, 0, 1, 0, 1, 1, 0, 0, 1, 1]
    sizes = {0x00: 1, 0x1F: 1, 0x20: 2, 0x2F: 2, 0x30: 3, 0x7F: 7, 0x80: 8,
             0x87: 8, 0x88: 9, 0xDF: 19, 0xE0: 20, 0xE3: 20, 0xE4: 21, 0xFF: 27}
    assert {h: Q.message_size(h) for h in sizes} == sizes
    for h in (0x01, 0x02, 0x03, 0x04): assert Q.message_size(h) == 1
    assert Q.message_size(0x31) == 3 and Q.message_size(0x51) == 5
    assert Q.message_size(0x71) == 7
    assert Q.packet_bytes(0x03, [0xFB]) == [0x03, 0xFB, 0xF8]
    edges = Q.line_edges([1, 0])
    assert edges == [(0, 1), (1, 0), (2, 1), (4, 0)]
    for h, msg in ((0x03, [0x05]), (0x20, [0x00, 0x01])):
        e = Q.line_edges(Q.packet_bits(11, h, msg))
        odd = len(Q.packet_bytes(h, msg)) % 2
        assert (e[-1][0] == 2 * len(Q.packet_bits(11, h, msg))) == bool(odd)
        got = Q.decode_edges(e, 1.0)
        assert [(g["ok"], g["header"], g["message"]) for g in got] == [(True, h, msg)]
    bad = Q.decode_edges(Q.line_edges(Q.packet_bits(11, 3, [5], bad_parity=1)), 1.0)
    assert bad[0]["error"] == "parity" and not bad[0]["ok"]
    bad = Q.decode_edges(Q.line_edges(Q.packet_bits(11, 3, [5], check=0)), 1.0)
    assert bad[0]["error"] == "checksum"


# ------------------------------------------------------------ transmitter
def start_tx(backend, real=False, extra=()):
    bench = bench_for(backend)
    log = bench.add(Q.EdgeLog("OUT0"))
    for m in extra:
        bench.add(m)
    loom = backend.loom(bench, isa=ISA)
    loom.load(assemble_file(TX_SRC, isa=ISA, strict=True))
    loom.write_csr(0, "TICK_INT", REAL_INT if real else HALF)
    if real:
        loom.write_csr(0, "TICK_FRAC", REAL_FRAC)
    return bench, log, loom


def want_edges(packets, gap):
    """The expected edges in half-bits from the first, for packets sent one
    after the other with ``gap`` half-bits from one's last bit to the next
    one's first edge: [(half, level)]."""
    out, base = [], 0
    for bits in packets:
        out += [(base + h, v) for h, v in Q.line_edges(bits)]
        base += 2 * len(bits) + gap
    return out


def run_edges(bench, log, n, half, budget_halves):
    assert bench.run_until(lambda: len(log.edges) >= n,
                           int(budget_halves * half) + 4000, every=64)
    bench.step(int(4 * half))
    return log.edges


def check_exact(edges, want, half):
    """Every edge at its half-bit from the first, to the clock (integer
    tick: SEMANTICS 6.10 lands each staged edge on its tick's edge), with
    the level the code gives; nothing else on the pin."""
    t0 = edges[0][0]
    got = [((c - t0) / half, v) for c, v in edges]
    assert [v for _, v in got] == [v for _, v in want]
    assert [h for h, _ in got] == [float(h) for h, _ in want]


def test_qi_tx_sends_a_control_error_packet(backend):
    """A Control Error packet, value -5 ([P12] Table 30, header 0x03),
    with the shortest preamble (11 ONEs, [CPL] 2.4): 3 bytes, 44 bits, on
    the pin to the clock; 3 is odd, so the modulator switching off adds the
    edge at the end of the final stop bit ([CPL] 2.4.5); a transmitter's
    reading gives the packet back with a good checksum (0x03 ^ 0xFB)."""
    h, msg = Q.control_error(-5)
    bits = Q.packet_bits(11, h, msg)
    bench, log, loom = start_tx(backend)
    loom.run(0)
    loom.push(0, Q.tx_command(11, h, msg))
    want = want_edges([bits], 0)
    edges = run_edges(bench, log, len(want), HALF, 2 * len(bits) + 200)
    check_exact(edges, want, HALF)
    assert want[-1] == (88, 0)
    got = Q.decode_edges(edges, HALF)
    assert [(g["ok"], g["header"], g["message"], g["pre"]) for g in got] == [(True, 3, [0xFB], 11)]
    assert bench.lines.get(bench.pad("OUT0")) == 0


def test_qi_tx_repeats_with_a_gap(backend):
    """An 8-bit Received Power packet ([P12] Table 31, header 0x04, value
    0x80) three times with 25 preamble ONEs (the longest, [CPL] 2.4) and a
    gap of 30 half-bits from each packet's last bit to the next preamble:
    every edge of all three to the clock, three good packets read back."""
    h, msg = Q.received_power_8(0x80)
    bits = Q.packet_bits(25, h, msg)
    bench, log, loom = start_tx(backend)
    loom.run(0)
    loom.push(0, Q.tx_command(25, h, msg, repeats=3, gap=30))
    want = want_edges([bits] * 3, 30)
    edges = run_edges(bench, log, len(want), HALF, 3 * (2 * len(bits) + 30) + 200)
    check_exact(edges, want, HALF)
    got = Q.decode_edges(edges, HALF)
    assert [(g["ok"], g["header"], g["message"], g["pre"]) for g in got] == [(True, 4, [0x80], 25)] * 3


@model_only("even and long packets on the transmitter; the odd short one and the repeats run on the RTL")
def test_qi_tx_even_and_long_packets(backend):
    """A Specific Request (0x20, 2 bytes: 4 in all, even, so no edge after
    the final stop bit, [CPL] 2.4.5), then an Identification packet (0x71,
    7 message bytes, [P12] Table 26) and a proprietary 0xE2 packet of 20
    (Table 5), queued back to back: each to the clock, each read back."""
    cmds = [(13, 0x20, [0x00, 0x01]),
            (11, 0x71, [0x11, 0x00, 0x2A, 0x80, 0x12, 0x34, 0x56]),
            (19, 0xE2, list(range(0xA0, 0xB4)))]
    gap = 40
    packets = [Q.packet_bits(p, h, m) for p, h, m in cmds]
    bench, log, loom = start_tx(backend)
    loom.run(0)
    for p, h, m in cmds:
        loom.push(0, Q.tx_command(p, h, m, gap=gap))
    edges = run_edges(bench, log, sum(len(Q.line_edges(b)) for b in packets), HALF,
                      sum(2 * len(b) + 400 for b in packets))
    got = Q.decode_edges(edges, HALF)
    assert [(g["ok"], g["header"], g["message"], g["pre"]) for g in got] == \
        [(True, h, m, p) for p, h, m in cmds]
    first = Q.line_edges(packets[0])
    assert first[-1] == (2 * len(packets[0]) - 1, 0)      # even: ends on the stop bit's middle
    check_exact(edges[:len(first)], first, HALF)


@model_only("a host-given checksum; the decoder's checksum test runs on the RTL")
def test_qi_tx_raw_checksum(backend):
    """With RAW the host's checksum byte goes out in place of the computed
    one: a transmitter reading it finds the checksum inconsistent ([CPL]
    2.4.3) and discards the packet, while every byte's parity is good."""
    h, msg = Q.control_error(10)
    bench, log, loom = start_tx(backend)
    loom.run(0)
    loom.push(0, Q.tx_command(11, h, msg, check=0x55))
    want = Q.line_edges(Q.packet_bits(11, h, msg, check=0x55))
    edges = run_edges(bench, log, len(want), HALF, 300)
    check_exact(edges, want, HALF)
    got = Q.decode_edges(edges, HALF)
    assert [(g["error"], g["bytes"]) for g in got] == [("checksum", [3, 10, 0x55])]


@model_only("the real 2 kbit/s: a half-bit is 11,363.6 clocks, two packets are 2.5 M clocks")
def test_qi_tx_real_rate_every_half_bit(backend):
    """At the real rate (TICK_INT 11363, TICK_FRAC 163: 250.000 us) a
    Control Error packet (+3) twice, the gap 24 half-bits (6 ms, the least
    tsilent, [P12] Table 17). Every edge lands within one clock of its
    place on the 250 us grid (the fractional tick dithers by a clock,
    SEMANTICS 4), so the bit clock is 2.000 kHz, inside 2 kHz +- 4 %
    ([CPL] 2.2); every interval between edges is a half or a whole bit,
    at least tS = 150 us ([CPL] Table 4); the silence between the packets
    is at least 6 ms, counted from the reference end of the first packet,
    the middle of its final stop bit ([CPL] 2.4.5: the edge after it is the
    modulator switching off); both read back."""
    h, msg = Q.control_error(3)
    bits = Q.packet_bits(11, h, msg)
    bench, log, loom = start_tx(backend, real=True)
    loom.run(0)
    loom.push(0, Q.tx_command(11, h, msg, repeats=2, gap=24))
    want = want_edges([bits] * 2, 24)
    edges = run_edges(bench, log, len(want), REAL_HALF, 2 * (2 * len(bits) + 24) + 8)
    t0 = edges[0][0]
    assert [v for _, v in edges] == [v for _, v in want]
    for (c, _), (hw, _) in zip(edges, want):
        assert abs((c - t0) - hw * REAL_HALF) <= 1.0
    us = 1e6 / CLOCK
    span = (edges[-1][0] - t0) * us / want[-1][0] * 2          # one bit, us
    assert abs(1e6 / span - Q.F_CLK) <= Q.F_CLK * Q.F_TOL / 100
    ivs = [(b - a) * us for (a, _), (b, _) in zip(edges, edges[1:])]
    assert min(ivs) >= Q.T_S_MIN_US
    end1 = len(Q.line_edges(bits))
    silent_ms = (edges[end1][0] - edges[end1 - 2][0]) * us / 1000   # from the stop bit's middle
    assert silent_ms >= Q.T_SILENT_MIN_MS
    got = Q.decode_edges(edges, REAL_HALF)
    assert [(g["ok"], g["message"]) for g in got] == [(True, [3])] * 2


# ---------------------------------------------------------------- decoder
DQ = 96                             # decoder quarter-bit on the RTL, clocks
DHALF = 2 * DQ                      # the line's half-bit there: 192 clocks
REAL_QINT, REAL_QFRAC = 5681, 210   # 125.000 us at 45.45 MHz
DEC_WORDS = 157                     # 128 code words + the 29-word buffer
DBUF = 0x163


def test_qi_decoder_assembles_strict_and_fits_beside_the_transmitter():
    """The decoder is clean under --strict (it has no WAITD, so no pair to
    prove); its code fills thread 1's quarter exactly, its buffer sits at
    the top of thread 2's (0x163..0x17F); with the transmitter (thread 0,
    buffer at the top of thread 3's) no word overlaps."""
    dec = assemble_file(DEC_SRC, isa=ISA, strict=True)
    tx = assemble_file(TX_SRC, isa=ISA, strict=True)
    assert dec.diagnostics == [] and list(dec.threads) == [1]
    assert len(dec.words) == DEC_WORDS
    assert sorted(a for a in dec.words if a < 256) == list(range(128, 256))
    assert sorted(a for a in dec.words if a >= 256) == list(range(DBUF, DBUF + 29))
    assert not set(dec.words) & set(tx.words)


def start_dec(backend, quarter=DQ, frac=0, packets=None, half=DHALF, gap=40,
              with_tx=False, tx_half=DHALF):
    """The decoder on thread 1; with ``packets`` a line model plays them on
    IN0 from three bits after RUN (the decoder first waits for two bits
    of silence); with ``with_tx`` the transmitter runs on
    thread 0 and OUT0 is wired to IN0. Returns (bench, loom, line)."""
    bench = bench_for(backend)
    loom = backend.loom(bench, isa=ISA)
    loom.load(assemble_file(DEC_SRC, isa=ISA, strict=True))
    loom.write_csr(1, "TICK_INT", quarter)
    if frac:
        loom.write_csr(1, "TICK_FRAC", frac)
    threads = [1]
    if with_tx:
        bench.add(Q.Wire("OUT0", "IN0"))
        loom.load(assemble_file(TX_SRC, isa=ISA, strict=True))
        loom.write_csr(0, "TICK_INT", tx_half)
        threads = [0, 1]
    loom.run(threads)
    line = None
    if packets is not None:
        line = bench.add(Q.QiLine("IN0", packets, half,
                                 start=bench.cycle + int(6 * half), gap=gap))
    return bench, loom, line


def read_report(loom):
    status = loom.pop(1, 1, max_polls=10 ** 4)[0]
    n = status & 0xFF
    return [status] + (loom.pop(1, n, max_polls=10 ** 4) if n else [])


def test_qi_decode_reads_the_transmitter(backend):
    """The two programs together, OUT0 wired to IN0 (a board wire, one
    clock): the transmitter sends a Control Error packet (-5) twice with
    11 preamble bits and a 30 half-bit gap, then a Configuration packet
    ([P12] Table 26: 0x51, 5 bytes, 7 in all, odd); the decoder reports
    each, received correctly: status = bytes, no flag, then the bytes.
    The host reads the reports as they come: the decoder's pushes block
    while OUTQ is full, so a host that fell behind could make it miss a
    packet (the program says so)."""
    h, msg = Q.control_error(-5)
    cfg = [0x0A, 0x00, 0x00, 0x00, 0x00]
    bench, loom, _ = start_dec(backend, with_tx=True)
    loom.push(0, Q.tx_command(11, h, msg, repeats=2, gap=30))
    want_ce = [3, 0x03, 0xFB, 0xF8]
    assert read_report(loom) == want_ce
    assert read_report(loom) == want_ce
    loom.push(0, Q.tx_command(12, 0x51, cfg, gap=30))
    assert read_report(loom) == [7, 0x51] + cfg + [Q.checksum(0x51, cfg)]


def test_qi_decode_rejects_parity_and_checksum_errors(backend):
    """A line model plays three packets ([CPL] 2.4.4): a Signal Strength
    packet whose message byte has its parity bit inverted (reported with
    the parity flag and the header only, the bad byte not kept); a Control
    Error packet whose checksum byte is wrong (all three bytes, the
    checksum flag); and a good End Power Transfer packet (0x02, code
    0x01, charge complete), which shows the decoder is back in step."""
    pk = [Q.packet_bits(11, 0x01, [0x80], bad_parity=1),
          Q.packet_bits(11, 0x03, [0x10], check=0x00),
          Q.packet_bits(11, 0x02, [0x01])]
    bench, loom, line = start_dec(backend, packets=pk)
    assert read_report(loom) == [Q.ST_PARITY | 1, 0x01]
    assert read_report(loom) == [Q.ST_CHECKSUM | 3, 0x03, 0x10, 0x00]
    assert read_report(loom) == [3, 0x02, 0x01, 0x03]
    for p in pk[:2]:
        rep = Q.dec_report(Q.decode_edges(Q.line_edges(p), 1.0)[0])
        assert rep[0] & 0xF00 in (Q.ST_PARITY, Q.ST_CHECKSUM)


@pytest.mark.parametrize("rate", [0.96, 1.04])
def test_qi_decode_bit_rate_offset(backend, rate):
    """fCLK may be 4 % off 2 kHz ([CPL] 2.2): an Identification packet
    (0x71, 7 bytes, [P12] Table 26) with 25 preamble bits, played 4 %
    slow and 4 % fast against the decoder's nominal tick, is received
    correctly; the line's own edges are checked to be off by that rate."""
    ident = [0x11, 0x00, 0x2A, 0x80, 0x12, 0x34, 0x56]
    bits = Q.packet_bits(25, 0x71, ident)
    bench, loom, line = start_dec(backend, packets=[bits], half=DHALF / rate)
    assert read_report(loom) == [9, 0x71] + ident + [Q.checksum(0x71, ident)]
    span = line.edges[-1][0] - line.edges[0][0]
    assert abs(span / (Q.line_edges(bits)[-1][0] * DHALF) - 1 / rate) < 0.002


@model_only("a 3-bit preamble and a 27-byte packet; the error and rate cases run on the RTL")
def test_qi_decode_short_preamble_and_longest_packet(backend):
    """A packet with only 3 preamble bits is not received ([CPL] 2.4: at
    least 4 before the start bit) and reports nothing; the next one, a
    proprietary 0xFF packet of 27 message bytes (Table 5's largest, 29
    bytes in all, odd), is reported whole and correct."""
    big = [(7 * i + 3) & 0xFF for i in range(27)]
    pk = [Q.packet_bits(3, 0x03, [0x01]), Q.packet_bits(11, 0xFF, big)]
    bench, loom, line = start_dec(backend, packets=pk)
    assert read_report(loom) == [29, 0xFF] + big + [Q.checksum(0xFF, big)]
    assert loom.pop_available(1) == []
    got = Q.decode_edges(Q.line_edges(pk[0]), 1.0)
    assert got[0]["error"] == "short preamble"


@model_only("the real 2 kbit/s: two packets are 2.6 M clocks")
def test_qi_decode_real_rate(backend):
    """At the real rate (decoder tick 125.000 us: TICK_INT 5681, TICK_FRAC
    210) the line model plays a Control Error packet (+1) and a 24-bit
    Received Power packet ([P12] Table 26: 0x31, 3 bytes), 7 ms apart
    (28 half-bits, past tsilent's 6 ms, Table 17): both reported."""
    rp = [0x00, 0x40, 0x12]
    pk = [Q.packet_bits(11, 0x03, [0x01]), Q.packet_bits(14, 0x31, rp)]
    bench, loom, line = start_dec(backend, quarter=REAL_QINT, frac=REAL_QFRAC,
                                  packets=pk, half=REAL_HALF, gap=28)
    assert read_report(loom) == [3, 0x03, 0x01, 0x02]
    assert read_report(loom) == [5, 0x31] + rp + [Q.checksum(0x31, rp)]


@model_only("a framing error; parity and checksum errors run on the RTL")
def test_qi_decode_framing_error(backend):
    """The message byte's start bit sent as a ONE (a middle edge where a
    ZERO has none, [CPL] 2.3 and 2.4.4): reported with the framing flag
    and the header only; the reference decoder calls it a start error."""
    bits = Q.packet_bits(11, 0x03, [0x22])
    bits[11 + 11] = 1                   # preamble 11, header 11: the next start bit
    bench, loom, line = start_dec(backend, packets=[bits])
    assert read_report(loom) == [Q.ST_FRAMING | 1, 0x03]
    assert Q.decode_edges(Q.line_edges(bits), 1.0)[0]["error"] == "start"
