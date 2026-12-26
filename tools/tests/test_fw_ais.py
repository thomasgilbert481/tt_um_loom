"""L3-AIS on the model and the RTL: firmware/ais_tx.loom and ais_rx.loom (D-035).

ais_tx (thread 0) sends each message the host pushes to INQ[0] as one AIS
transmission packet (ITU-R M.1371-6 Annex 2) on TXD = OUT0, NRZI, with
TXEN = OUT1 high for the burst; ais_rx (thread 3) takes a GMSK data
slicer's output on IN0, finds the training sequence and the start flag,
removes the stuff bits, checks the FCS and reports each packet on OUTQ[3].
``tools.protomodels.ais`` is the reference: it builds the expected bits from
the standard and decodes what TXD carried independently of the chip.

Expected values come from M.1371-6 (A2-2.4 to A2-3.3.7, Table 12, Figure 8)
and pyais's test vector, through the reference model, and from the program
headers (word formats), never from what the golden model or the RTL did.

Rates, at the signed-off 45.45 MHz: the real rate, 9 600 bit/s (TICK_INT
4734, TICK_FRAC 96: 4 734.375 clocks a bit), in the model-only scenarios
that check Figure 8's times in milliseconds; and a scaled bit of 200 clocks
(TICK_INT 200; the receiver's tick 25, eight a bit) for the scenarios that
also run on the RTL, where one 256-bit slot is 51 200 clocks instead of
1.21 million. The programs are the same; only the host's divider differs.
"""

import random

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import ais as A
from tools.protomodels.hdlc import recover
from tools.tests.fw_backend import model_only

ISA = load()
TX = REPO / "firmware" / "ais_tx.loom"
RX = REPO / "firmware" / "ais_rx.loom"
CLOCK = 45_450_000
#: rate name -> (bit time in clocks, TX TICK_INT/FRAC, RX TICK_INT/FRAC)
RATES = {"9600": (CLOCK / 9600, (4734, 96), (591, 204)),
         "scaled": (200.0, (200, 0), (25, 0))}
BAD_FCS, ABORT, TOO_LONG, NOT_OCTETS = 0x8000, 0x4000, 0x2000, 0x1000
GRID = 4                    # edges land 0 to 3 clocks after their tick


def vector_message():
    """pyais test_msg_type_1_a's message, as the 21 bytes A2-3.3.7 groups."""
    return A.bits_to_bytes(A.unarmor(A.VECTOR_PAYLOAD))


def ais_bench(backend):
    if backend.name == "model":
        return backend.bench(features=("FIFO", "BE", "BEENC", "DMEM"),
                             imem_words=512)
    return backend.bench()


def setup(backend, rate="scaled", node=None, rx=False):
    """Load ais_tx (and ais_rx), set the dividers, run."""
    bit, (ti, tf), (ri, rf) = RATES[rate]
    bench = ais_bench(backend)
    line = bench.add(A.AisLine(node))
    loom = backend.loom(bench, isa=ISA, max_polls=3000)
    words = dict(assemble_file(TX, isa=ISA, strict=True).words)
    if rx:
        words.update(assemble_file(RX, isa=ISA, strict=True).words)
    loom.load(words, verify=False)
    threads = [0, 3] if rx else [0]
    loom.write_csr(0, "TICK_INT", ti)
    loom.write_csr(0, "TICK_FRAC", tf)
    if rx:
        loom.write_csr(3, "TICK_INT", ri)
        loom.write_csr(3, "TICK_FRAC", rf)
    loom.run(threads)
    bench.step(int(4 * bit))
    return bench, loom, line


def command(msg):
    """The INQ[0] words for one message (ais_tx.loom header)."""
    msg = bytes(msg)
    words = [len(msg)]
    for i in range(0, len(msg), 2):
        words.append(msg[i] | ((msg[i + 1] << 8) if i + 1 < len(msg) else 0))
    return words


def burst(bench, line, bit, since):
    """Wait for one burst on TXEN after ``since``; return (T0, fall, bits),
    the bits recovered from TXD between them by an ideal receiver."""
    budget = int((A.SLOT_BITS * (A.MAX_SLOTS + 1) + 64) * bit)
    assert bench.run_until(
        lambda: len(line.txen_log.edges_in(since, 1 << 62)) >= 2,
        budget, every=64), "no whole burst on TXEN"
    (t0, up), (t3, down) = line.txen_log.edges_in(since, 1 << 62)[:2]
    assert (up, down) == (1, 0)
    bits, offsets, first = recover(line.txd_log, bit, t0, int(t3 - bit / 2))
    off = [o for o in offsets if abs(o) > GRID]
    assert not off, "TXD edges off the bit grid (clocks): %r" % off[:8]
    return t0, t3, bits, first


def check_burst(t0, t3, bits, first, bit, msg):
    """The packet bit for bit and its place in the slot (Figure 8)."""
    want = A.packet_bits(msg)
    assert bits == want, "TXD carried other bits than M.1371's packet"
    stuffed = len(want) - (A.TRAIN_BITS + 16 + 8 * len(msg) + 16)
    # the training sequence's first bit (a 0: the first edge) at TTS
    assert abs((first - t0) - A.T_TS * bit) <= GRID, (first - t0) / bit
    # TXEN falls when the end flag is over: T3, plus a bit per stuff bit
    end = A.burst_bits(len(msg), stuffed)
    assert abs((t3 - t0) - end * bit) <= GRID, ((t3 - t0) / bit, end)
    return stuffed


# ------------------------------------------------------------- no backend
def test_ais_tx_assembles_strict_with_no_diagnostic():
    """L2-DEADLINE for ais_tx.loom: every pair proved at 64 clocks a tick,
    nothing unbounded, nothing declared. The code is 149 words: thread 0's
    quarter and on to 0x094 in thread 1's, which no AIS program uses."""
    program = assemble_file(TX, isa=ISA, strict=True)
    assert program.diagnostics == []
    rep = program.deadlines[0]
    assert rep.period == 64
    assert rep.pairs and not rep.infeasible and not rep.unbounded
    assert not rep.declarations
    assert sorted(program.threads) == [0]
    assert len(program.words) == 149 and max(program.words) == 0x094


def test_ais_model_vector_and_check_values():
    """pyais's type 1 vector decodes to its asserted fields through gpsd's
    armour rule and Table 46; the FCS is CRC-16/IBM-SDLC (check 0x906E,
    residue 0xF0B8); the model's packet deframes to the same message."""
    bits = A.unarmor(A.VECTOR_PAYLOAD)
    assert len(bits) == A.DATA_BITS
    f = A.fields(bits)
    for name in ("type", "repeat", "mmsi", "status", "turn", "speed",
                 "accuracy", "course", "heading", "second", "maneuver",
                 "raim", "radio"):
        assert f[name] == A.VECTOR_FIELDS[name], name
    assert round(f["lon"] / 600000.0, 6) == A.VECTOR_FIELDS["lon"]
    assert round(f["lat"] / 600000.0, 6) == A.VECTOR_FIELDS["lat"]
    assert A.build(f) == bits
    assert A.fcs16(A.CHECK_INPUT) ^ 0xFFFF == A.CHECK_FCS
    msg = vector_message()
    assert A.crc_bits(A.air_bits(msg + A.fcs_octets(msg))) == A.GOOD_RESIDUE
    pk = A.deframe(A.packet_bits(msg))
    assert len(pk) == 1 and pk[0].good and pk[0].data == msg
    assert A.slots(21) == 1 and A.burst_bits(21, 0) == A.T_3
    # Table 12 sums to one slot; A2-3.2.2.11's five slots hold 149 octets
    assert 8 + 24 + 8 + 168 + 16 + 8 + 24 == A.SLOT_BITS
    assert A.slots(149) == 5 and A.slots(150) == 6


def stuff_heavy():
    """A type 1 message with long runs of 1s: MMSI 2^30 - 1 and the radio
    field all ones; with its FCS it needs many stuff bits."""
    return A.bits_to_bytes(A.build({"type": 1, "mmsi": (1 << 30) - 1,
                                    "status": 15, "turn": -128, "speed": 1023,
                                    "lon": 0x6791AC0, "lat": 0x3412140,
                                    "course": 3600, "heading": 511,
                                    "second": 63, "radio": (1 << 19) - 1}))


# ---------------------------------------------------------------- transmit
def test_ais_tx_vector_then_next_slot(backend):
    """pyais's position report goes out bit for bit as M.1371's packet:
    training 0101... from TTS (bit 8 of the slot), start flag, data LSB first
    per byte, FCS, end flag, stuffing and NRZI; TXEN falls at T3 (bit 232).
    A second message pushed at once (stuff-heavy) starts exactly one slot
    (256 bits) after the first: the burst never leaves its slot. Scaled bit
    (200 clocks), two slots, about 110 k clocks."""
    bench, loom, line = setup(backend)
    bit = RATES["scaled"][0]
    m1, m2 = vector_message(), stuff_heavy()
    since = bench.cycle
    loom.push(0, command(m1) + command(m2))
    t0, t3, bits, first = burst(bench, line, bit, since)
    assert check_burst(t0, t3, bits, first, bit, m1) == 0
    u0, u3, bits2, first2 = burst(bench, line, bit, t3 + 1)
    assert check_burst(u0, u3, bits2, first2, bit, m2) > 4
    assert abs((u0 - t0) - A.SLOT_BITS * bit) <= GRID, (u0 - t0) / bit


@model_only("the real rate: 1.2 M clocks a slot, about three minutes of Icarus")
def test_ais_tx_real_rate_figure8(backend):
    """At 9 600 bit/s (4 734.375 clocks a bit at 45.45 MHz) pyais's message
    goes out with Figure 8's times: the training sequence 0.833 ms after
    TXEN rises (TTS), the start flag's first edge at 3.333 ms (T2, a flag
    begins with a 0), TXEN falling at 24.167 ms (T3), each within one clock
    slot (4 clocks = 0.09 us); every edge on a 9 600 bit/s grid within 4
    clocks, so the rate is A2-2.4's 9 600 bit/s with no drift (50 ppm of a
    224-bit burst would be 53 clocks)."""
    bench, loom, line = setup(backend, "9600")
    bit = RATES["9600"][0]
    msg = vector_message()
    since = bench.cycle
    loom.push(0, command(msg), max_polls=100_000)
    t0, t3, bits, first = burst(bench, line, bit, since)
    check_burst(t0, t3, bits, first, bit, msg)
    ms = lambda c: (c - t0) * 1000.0 / CLOCK
    tol = GRID * 1000.0 / CLOCK
    assert abs(ms(first) - A.T_MS["TTS"]) <= 0.0005 + tol
    flag0 = line.txd_log.edges_in(int(t0 + (A.T_2 - 0.5) * bit), 1 << 62)[0][0]
    assert abs(ms(flag0) - A.T_MS["T2"]) <= 0.0005 + tol
    assert abs(ms(t3) - A.T_MS["T3"]) <= 0.0005 + tol


@model_only("5 slots and random messages: 330 k clocks on top of the RTL set")
def test_ais_tx_long_and_random(backend):
    """A2-3.2.2.11's longest packet, 149 octets in five slots, then three
    random messages of 1 to 40 octets, each bit for bit; each burst starts on
    the slot grid: S = 5 slots after the long one, 1 or 2 after the others."""
    rng = random.Random(1371)
    bench, loom, line = setup(backend)
    bit = RATES["scaled"][0]
    msgs = [bytes(rng.randrange(256) for _ in range(149))]
    msgs += [bytes(rng.randrange(256) for _ in range(rng.randrange(1, 41)))
             for _ in range(3)]
    since, prev = bench.cycle, None
    for m in msgs:
        loom.push(0, command(m), max_polls=20_000)
        t0, t3, bits, first = burst(bench, line, bit, since)
        check_burst(t0, t3, bits, first, bit, m)
        if prev is not None:
            pt0, pm = prev
            k = (t0 - pt0) / (A.SLOT_BITS * bit)
            assert abs(k - round(k)) * A.SLOT_BITS * bit <= GRID, k
            assert round(k) >= A.slots(len(pm)), (k, len(pm))
        prev, since = (t0, m), t3 + 1


# ----------------------------------------------------------------- receive
def report(loom, max_polls=None):
    """One report from OUTQ[3]: ``(status, bytes)`` (ais_rx.loom header)."""
    status = loom.pop(3, 1, max_polls=max_polls)[0]
    m = status & 0x1FF
    words = loom.pop(3, (m + 1) // 2)
    out = bytearray()
    for w in words:
        out += bytes([w & 0xFF, w >> 8])
    if m % 2:
        assert out[-1] == 0, "15:8 of an odd last word must be 0: %r" % words
    return status, bytes(out[:m])


def node_sends(bench, node, bits):
    """The node puts a burst (decoded bits, from the training on) on IN0."""
    node.send(bits, bench.cycle + 64)
    budget = int((len(bits) + 16) * node.period) + 20_000
    assert bench.run_until(lambda: node.done, budget, every=64)


def test_ais_rx_assembles_strict_with_no_diagnostic():
    """L2-DEADLINE for ais_rx.loom: every pair proved at 19 clocks a tick
    (eight a bit), nothing unbounded, nothing declared; the code in thread
    3's quarter and the report block between ais_tx.loom's message buffer
    (to 0x14A) and its slot-end word (0x17F); the receive buffer, 0x0A0 to
    0x0EB, clear of ais_tx.loom's code (to 0x094)."""
    program = assemble_file(RX, isa=ISA, strict=True)
    assert program.diagnostics == []
    rep = program.deadlines[3]
    assert rep.period == 19
    assert rep.pairs and not rep.infeasible and not rep.unbounded
    assert not rep.declarations
    assert sorted(program.threads) == [3]
    assert all(0x180 <= a < 0x200 or 0x14B <= a < 0x17F for a in program.words)
    tx = assemble_file(TX, isa=ISA, strict=True)
    assert not set(tx.words) & set(program.words)
    assert max(tx.words) < 0x0A0 and 0x0A0 + 76 <= 0x100


def test_ais_loopback_vector(backend):
    """OUT0 wired to IN0: pyais's position report goes out from thread 0 and
    thread 3 reports it good, m = 21, with the same 21 bytes in table order
    (so its six-bit message ID, 1, is bits 7:2 of the first byte). Scaled
    bit, one slot, about 60 k clocks: the PHY-GL-SDF candidate."""
    bench, loom, line = setup(backend, rx=True)
    msg = vector_message()
    loom.push(0, command(msg))
    status, data = report(loom)
    assert status == len(msg) == 21 and data == msg, (hex(status), data.hex())
    assert data[0] >> 2 == 1
    assert A.fields(A.bytes_to_bits(data))["mmsi"] == 366053209


def test_ais_rx_corrupted_crc_then_good(backend):
    """A sender's burst with one FCS bit wrong is reported BAD_FCS with its
    21 bytes (A2-3.2.3: the host takes no further action); the next burst,
    good and stuff-heavy, is reported good. The node runs 50 ppm slow, the
    edge of A2-2.4's tolerance. Scaled bit, about 110 k clocks."""
    node = A.AisNode(200.0 * 9600, offset=-50e-6)
    bench, loom, line = setup(backend, node=node, rx=True)
    msg, m2 = vector_message(), stuff_heavy()
    node_sends(bench, node, A.packet_bits(msg, fcs_xor=0x0400))
    status, data = report(loom)
    assert status == BAD_FCS | 21 and data == msg, hex(status)
    node_sends(bench, node, A.packet_bits(m2))
    status, data = report(loom)
    assert status == 21 and data == m2, hex(status)


@model_only("a sweep of sender clocks: the RTL runs the 50 ppm case above")
@pytest.mark.parametrize("offset", [-0.03, -0.01, 0.01, 0.02])
def test_ais_rx_clock_offset(backend, offset):
    """The receiver re-phases on every edge, so a sender far outside
    A2-2.4's 50 ppm still decodes: 1 % and 3 % slow, 1 % and 2 % fast, the
    stuff-heavy message and three random ones, every one good."""
    rng = random.Random(int(offset * 1000) + 7)
    node = A.AisNode(200.0 * 9600, offset=offset)
    bench, loom, line = setup(backend, node=node, rx=True)
    msgs = [stuff_heavy()] + [bytes(rng.randrange(256)
                                    for _ in range(rng.randrange(3, 30)))
                              for _ in range(3)]
    for m in msgs:
        node_sends(bench, node, A.packet_bits(m))
        status, data = report(loom)
        assert status == len(m) and data == m, (hex(status), len(m))


@model_only("the abort and the length limit: 200 k clocks on top of the RTL set")
def test_ais_rx_abort_and_too_long(backend):
    """A burst cut off after 40 data bits (the line then holds: seven 1s) is
    reported ABORT with m = 0; one with 160 data bytes, past the five slots
    of A2-3.2.2.11, is reported TOO_LONG; a good packet after each is good."""
    node = A.AisNode(200.0 * 9600)
    bench, loom, line = setup(backend, node=node, rx=True)
    msg = vector_message()
    cut = A.packet_bits(msg)[:A.TRAIN_BITS + 8 + 40]
    node_sends(bench, node, cut + [1] * 10)
    assert report(loom) == (ABORT, b"")
    node_sends(bench, node, A.packet_bits(msg))
    assert report(loom) == (21, msg)
    node_sends(bench, node, A.packet_bits(bytes(range(160))))
    assert report(loom) == (TOO_LONG, b"")
    node_sends(bench, node, A.packet_bits(msg))
    assert report(loom) == (21, msg)


@model_only("the real rate: 1.2 M clocks a slot")
def test_ais_loopback_real_rate(backend):
    """At 9 600 bit/s and 45.45 MHz (receiver tick 591 + 204/256, eight a
    bit) the loopback delivers pyais's message good."""
    bench, loom, line = setup(backend, "9600", rx=True)
    msg = vector_message()
    loom.push(0, command(msg), max_polls=100_000)
    assert report(loom, max_polls=100_000) == (21, msg)
