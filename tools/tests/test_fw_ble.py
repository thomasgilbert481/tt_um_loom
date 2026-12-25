"""L3-BLE: Bluetooth Low Energy advertising packets (LE 1M) at baseband.

``firmware/ble_adv_tx.loom`` (thread 0; bits on OUT0, TXEN on OUT1) and
``firmware/ble_adv_rx.loom`` (thread 2; bits on IN0) are assembled, loaded
and driven through ``tools.loomhost.Loom``. ``tools.protomodels.ble`` is the
reference, written from the Bluetooth Core Specification v5.4 (Vol 6 Parts
A, B and C): :class:`~ble.BitLine` records the transmitter's data and TXEN
pins, checks every edge against the bit grid and the rate against Part A
3.1's +-50 ppm, and parses the packet (access address, de-whitening, the
CRC-24); :class:`~ble.BitSource` plays :func:`~ble.packet_bits` into the
receiver; :class:`~ble.Wire` joins OUT0 to IN0.

The published check is Vol 6 Part C 4.2.1, a complete ADV_NONCONN_IND
packet on channel 38, and Part C 4.1's whitening sequences, quoted below in
transmission order. Expected timings come from the specification and
``docs/SEMANTICS.md``: one bit is one tick, and 6.10 lands every staged
edge on its tick's exact clock, so at 45.45 MHz (a tick of 45 + 116/256
clocks) every edge is within one clock of the ideal grid.

Clock: 45.45 MHz, the signed-off clock. RTL time: each packet is under
20 k clocks to build and under 17.2 k clocks on the line (376 bits at
most), so the RTL runs the published packet, the three advertising
channels, a corrupted packet and the loopback; the rest run on the model.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import ble as B
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
IMEM = 512
TX, RX = 0, 2                                   # threads
CLOCK = 1e9 / 22                                # 45.45 MHz, the signed-off clock
TB = B.bit_clocks(CLOCK)                        # 45.4545 clocks a bit


def S(text):
    """A bit string from the specification, spaces and newlines ignored."""
    return [int(c) for c in text.split() for c in c]


# Vol 6 Part C 4.2.1, "Example: ADV_NONCONN_IND PDU": PDU Type 2, TxAdd 1,
# AdvA 0xC1A2A3A4A5A6, AdvData 0x01 0x02 0x03, channel index 38.
SAMPLE_ADVA = 0xC1A2A3A4A5A6
SAMPLE_DATA = [0x01, 0x02, 0x03]
SAMPLE_CH = 38
SAMPLE_HEADER = S("0100 0 0 1 0 10010000")
SAMPLE_CRC = S("10110101 00101101 11010111")
SAMPLE_PACKET = S("""01010101
01101011 01111101 10010001 01110001
00101001 00110011 01000111 10100001 10111111 10111110 11000010
01110010 01011000 11100101 00110101 11110111 11110011 10100101""")
# Vol 6 Part C 4.1: the first 64 bits of the whitening sequence.
WHITENING = {
    37: S("10110001 01001011 11101010 10000101 10111100 11100101 01100110 00001101"),
    38: S("01101011 10100011 00100010 00000100 10011010 01111011 10000111 11110001"),
    39: S("11111000 11101100 01010010 11111010 10100001 01101111 00111001 01011001"),
}

_PROGRAMS = {}


def program(name):
    if name not in _PROGRAMS:
        _PROGRAMS[name] = assemble_file(FIRMWARE / (name + ".loom"), isa=ISA,
                                        strict=True)
    return _PROGRAMS[name]


def make_bench(backend):
    """FIFOs, the deadline latch, the bit engine's CNT register, LD and
    ST, the 512-word memory; the RTL has them all."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD", "BE", "DMEM"), imem_words=IMEM)
    return backend.bench()


def tick(clocks):
    """``(TICK_INT, TICK_FRAC)`` for a tick of ``clocks`` (SEMANTICS 4)."""
    p = int(round(clocks * 256))
    return p >> 8, p & 0xFF


TICK = tick(TB)                                 # (45, 116)
TICK_CLOCKS = TICK[0] + TICK[1] / 256           # 45.453125


def boot(backend, bench, names):
    """Load ``names`` (program -> thread), give each a one-bit tick, run."""
    loom = backend.loom(bench, isa=ISA)
    for name, thread in names:
        loom.load(program(name).words)
        loom.write_csr(thread, "TICK_INT", TICK[0])
        loom.write_csr(thread, "TICK_FRAC", TICK[1])
    loom.run([t for _, t in names])
    return loom


def command(channel, adva, advdata, txadd=0):
    """The transmitter's INQ words for one packet (its header)."""
    return ([channel | txadd << 6, len(advdata)]
            + [(adva >> (8 * i)) & 0xFF for i in range(6)] + list(advdata))


def pop_until(bench, loom, thread, n, budget, chunk=2048):
    words, spent = [], 0
    while len(words) < n and spent < budget:
        bench.step(chunk)
        spent += chunk
        words += loom.pop_available(thread)
    return words


# ------------------------------------------------------- the model alone
def test_ble_model_matches_the_published_packet():
    """Part C 4.2.1: header, CRC and the complete packet bit for bit; the
    RevEng check value of CRC-24/BLE; the parser finds it with a good CRC."""
    pdu = B.adv_nonconn_ind(SAMPLE_ADVA, SAMPLE_DATA, txadd=1)
    assert B.octet_bits(pdu[:2]) == SAMPLE_HEADER
    assert B.crc_bits(pdu) == SAMPLE_CRC
    assert B.packet_bits(pdu, SAMPLE_CH) == SAMPLE_PACKET
    assert B.reveng_crc24(b"123456789") == 0xC25A56
    p = B.parse_bits([0, 1] + SAMPLE_PACKET + [0, 0], SAMPLE_CH)
    assert p.crc_ok and p.pdu == pdu and p.length == 9 and p.txadd == 1


def test_ble_model_whitening_of_the_three_channels():
    """Part C 4.1's sequences for channels 37, 38 and 39; a flipped bit
    fails the CRC; the wrong channel's de-whitening fails it too."""
    for ch, bits in WHITENING.items():
        assert B.whitening_bits(ch, 64) == bits
    bad = list(SAMPLE_PACKET)
    bad[100] ^= 1
    assert not B.parse_bits(bad, SAMPLE_CH).crc_ok
    p = B.parse_bits(SAMPLE_PACKET, 37)
    assert p is None or not p.crc_ok


# ------------------------------------------------------- the transmitter
def tx_packets(backend, cmds):
    """Send each command; return the line and the reports once all are in."""
    bench = make_bench(backend)
    line = bench.add(B.BitLine("OUT0", "OUT1"))
    loom = boot(backend, bench, [("ble_adv_tx", TX)])
    reports = []
    for c in cmds:
        loom.push(TX, c)                        # waits while INQ is full
        reports += loom.pop_available(TX)
    reports += pop_until(bench, loom, TX, len(cmds) - len(reports), 60_000 * len(cmds))
    bench.step(200)
    return bench, line, loom, reports


def check_tx(line, packets):
    """Every edge within one clock of the bit grid (and Part A 3.1's 1/8
    bit), the tick's bit period within +-50 ppm of 1 us, the bits of each
    packet exactly ``packet_bits`` of its PDU and channel."""
    assert line.check(TICK_CLOCKS, tol_clocks=1.0, nominal=TB) == []
    got = line.bits(TICK_CLOCKS)
    assert len(got) == len(packets)
    for bits, (pdu, ch) in zip(got, packets):
        assert bits == B.packet_bits(pdu, ch)
        p = B.parse_bits(bits, ch)
        assert p.crc_ok and p.pdu == pdu


def test_ble_tx_published_packet(backend):
    """Part C 4.2.1's ADV_NONCONN_IND on channel 38: the line carries the
    published complete packet bit for bit (preamble, AA, whitened PDU and
    CRC), TXEN is high for exactly its 152 bits, every edge on the grid;
    the host gets 9 + 2 = 11 PDU octets back."""
    pdu = B.adv_nonconn_ind(SAMPLE_ADVA, SAMPLE_DATA, txadd=1)
    bench, line, loom, reports = tx_packets(
        backend, [command(SAMPLE_CH, SAMPLE_ADVA, SAMPLE_DATA, txadd=1)])
    assert line.bits(TICK_CLOCKS) == [SAMPLE_PACKET]
    check_tx(line, [(pdu, SAMPLE_CH)])
    rise, fall = line.windows()[0]
    assert round((fall - rise) / TB) == len(SAMPLE_PACKET) == 152
    assert reports == [11] and loom.badop() == 0
    assert line.level == 0 and line.en == 0


def test_ble_tx_three_channels(backend):
    """The same advertisement on channels 37, 38 and 39, as an advertising
    event sends it: each whitened with its own channel's sequence (Part C
    4.1, checked through the model's parse and bit for bit), an even and
    an odd AdvData length."""
    adva, data = 0x123456789ABC, [0x02, 0x01, 0x06, 0x03, 0xFF, 0x4C, 0x00]
    packets, cmds = [], []
    for ch in B.ADV_CHANNELS:
        d = data if ch != 38 else data[:6]
        packets.append((B.adv_nonconn_ind(adva, d), ch))
        cmds.append(command(ch, adva, d))
    bench, line, loom, reports = tx_packets(backend, cmds)
    check_tx(line, packets)
    for bits, ch in zip(line.bits(TICK_CLOCKS), B.ADV_CHANNELS):
        n = len(bits) - 40
        body = B.whiten(bits[40:], ch)
        assert [a ^ b for a, b in zip(bits[40:], body)] == B.whitening_bits(ch, n)
    assert reports == [15, 14, 15]


@model_only("the longest packet: 376 bits; the RTL runs the published one")
def test_ble_tx_longest_advdata(backend):
    """31 octets of AdvData (Figure 2.8's maximum) and then none: 376 and
    128 bits, both exact."""
    adva = 0xF0E1D2C3B4A5
    big = list(range(0x40, 0x40 + 31))
    packets = [(B.adv_nonconn_ind(adva, big, txadd=1), 39), (B.adv_nonconn_ind(adva, []), 37)]
    bench, line, loom, reports = tx_packets(
        backend, [command(39, adva, big, txadd=1), command(37, adva, [])])
    check_tx(line, packets)
    assert [len(b) for b in line.bits(TICK_CLOCKS)] == [376, 128]
    assert reports == [39, 8]


@model_only("a check of the host words with nothing on the line")
def test_ble_tx_refuses_bad_commands(backend):
    """Channel 40, a W0 with bit 7 set and 32 octets of AdvData are refused
    (0xA000) and nothing goes out; a good command after them is sent."""
    bench = make_bench(backend)
    line = bench.add(B.BitLine("OUT0", "OUT1"))
    loom = boot(backend, bench, [("ble_adv_tx", TX)])
    loom.push(TX, [40, 0])
    loom.push(TX, [0x80 | 37, 0])
    loom.push(TX, [37, 32])
    assert pop_until(bench, loom, TX, 3, 20_000) == [0xA000] * 3
    assert line.edges == [] and line.en_edges == []
    loom.push(TX, command(37, 1, [7]))
    assert pop_until(bench, loom, TX, 1, 60_000) == [9]
    check_tx(line, [(B.adv_nonconn_ind(1, [7]), 37)])


# ------------------------------------------------------- the receiver
def rx_words(pdu, ok=True):
    """What the receiver's header says it reports for ``pdu``."""
    return list(pdu) + [(0x8000 if ok else 0xC000) | len(pdu)]


def collect(bench, loom, n_reports, budget, chunk=2048):
    """Step, popping OUTQ[RX], until ``n_reports`` status words are in."""
    words, spent = [], 0
    while spent < budget and sum(1 for w in words if w & 0x8000) < n_reports:
        bench.step(chunk)
        spent += chunk
        words += loom.pop_available(RX)
    return words


def rx_play(backend, packets, ppm=0.0, lead=600):
    """Play each ``(bits, channel)`` into IN0 after giving the receiver its
    channel; return the reports, one list a packet."""
    bench = make_bench(backend)
    src = bench.add(B.BitSource("IN0"))
    loom = boot(backend, bench, [("ble_adv_rx", RX)])
    out = []
    for bits, ch in packets:
        loom.push(RX, [ch])
        src.play([0] * 4 + list(bits) + [0] * 8, TB, ppm=ppm, delay=lead)
        out.append(collect(bench, loom, 1, 60_000))
    return out, loom


def test_ble_rx_published_packet(backend):
    """Part C 4.2.1's packet into IN0 on channel 38: the receiver finds the
    AA, de-whitens, and reports the 11 PDU octets and a good CRC."""
    pdu = B.adv_nonconn_ind(SAMPLE_ADVA, SAMPLE_DATA, txadd=1)
    out, loom = rx_play(backend, [(SAMPLE_PACKET, SAMPLE_CH)])
    assert out == [rx_words(pdu)]
    assert loom.badop() == 0


def test_ble_rx_corrupted_bit_fails_crc(backend):
    """The same packet with one bit of AdvA flipped on the line: the octet
    is reported as received (that bit flipped after de-whitening) and the
    status says the CRC is wrong (0xC000 | 11)."""
    pdu = B.adv_nonconn_ind(SAMPLE_ADVA, SAMPLE_DATA, txadd=1)
    bad = list(SAMPLE_PACKET)
    bad[40 + 8 * 4 + 3] ^= 1                    # PDU octet 4 (AdvA), bit 3
    got = list(pdu)
    got[4] ^= 1 << 3
    out, _ = rx_play(backend, [(bad, SAMPLE_CH)])
    assert out == [rx_words(got, ok=False)]


@model_only("rate offsets: the loopback on the RTL runs both ends at the same rate")
@pytest.mark.parametrize("ppm", [-100, 100, -1000, 1500])
def test_ble_rx_rate_offsets(backend, ppm):
    """Part A 3.1 allows +-50 ppm a side, so +-100 ppm between the two: the
    longest packet (376 bits) at +-100 ppm, and at -1000 and +1500 ppm, the
    ends of the window the single sync meets (measured on the model: -1200
    and +2000 ppm fail; the sample point sits a little after mid-bit)."""
    pdu = B.adv_nonconn_ind(0x0A0B0C0D0E0F, list(range(31)), txadd=1)
    out, _ = rx_play(backend, [(B.packet_bits(pdu, 39), 39)], ppm=ppm)
    assert out == [rx_words(pdu)]


@model_only("refusals and the wrong channel: no new code path on the RTL")
def test_ble_rx_long_length_and_wrong_channel(backend):
    """A Length of 40 (above a legacy advertising PDU's 37) is reported as
    0xA000 | 40 and not taken; the published packet de-whitened with
    channel 37 fails (a garbled Length or a bad CRC); channel 40 is refused."""
    long_pdu = B.header(B.ADV_NONCONN_IND, 40) + list(range(40))
    bench = make_bench(backend)
    src = bench.add(B.BitSource("IN0"))
    loom = boot(backend, bench, [("ble_adv_rx", RX)])
    loom.push(RX, [38])
    src.play(B.packet_bits(long_pdu, 38) + [0] * 8, TB, delay=600)
    assert collect(bench, loom, 1, 60_000) == [0xA000 | 40]
    while not src.idle():                       # the rest of the long packet
        bench.step(1024)
    loom.push(RX, [37])
    src.play(SAMPLE_PACKET + [0] * 8, TB, delay=600)
    words = collect(bench, loom, 1, 80_000)
    assert words and (words[-1] & 0xE000) in (0xA000, 0xC000)
    loom.push(RX, [40])
    assert collect(bench, loom, 1, 10_000) == [0xA000 | 0x40]


def test_ble_loopback_three_channels(backend):
    """ble_adv_tx (thread 0) wired to ble_adv_rx (thread 2), OUT0 to IN0:
    one advertisement on channels 37, 38 and 39; each comes back whole with
    a good CRC, and the line checks as in the transmitter tests."""
    bench = make_bench(backend)
    bench.add(B.Wire("OUT0", "IN0"))
    line = bench.add(B.BitLine("OUT0", "OUT1"))
    loom = boot(backend, bench, [("ble_adv_tx", TX), ("ble_adv_rx", RX)])
    adva, data = 0x665544332211, [0x02, 0x01, 0x06, 0x05, 0x09, 0x4C, 0x6F, 0x6F, 0x6D]
    pdu = B.adv_nonconn_ind(adva, data, txadd=1)
    for ch in B.ADV_CHANNELS:
        loom.push(RX, [ch])
        bench.step(400)
        loom.push(TX, command(ch, adva, data, txadd=1))
        assert collect(bench, loom, 1, 80_000) == rx_words(pdu)
    assert loom.pop_available(TX) == [len(pdu)] * 3
    check_tx(line, [(pdu, ch) for ch in B.ADV_CHANNELS])
