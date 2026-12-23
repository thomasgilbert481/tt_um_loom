"""L3 for the USB Power Delivery sink, on the model and the RTL.

``firmware/usbpd_sink.loom`` is the logic side of a sink's CC transceiver:
thread 0 receives BMC on IN0 (RX), checks the SOP, the 4b5b symbols, the
length and the CRC-32, answers a good message with a GoodCRC and reports it
on OUTQ[0]; thread 1 sends the GoodCRC, or a message the host pushed to
INQ[1], on OUT0 (TX) with OUT1 (TXEN) high while it sends.

The far end is ``tools.protomodels.usbpd``, written from Chromium EC's
software PD PHY and the RevEng CRC catalogue (its docstring): it plays a
source's messages onto the wire and decodes what the sink sends.

Clock and rate. Every scenario runs the chip at 45.45 MHz, the signed-off
clock (22 ns), and the line at the real 300 kbit/s (151.5 clocks a bit): a
message of one data object is about 29,000 clocks, so the RTL scenarios are
not scaled. The bit-rate window 270 to 330 kbit/s, tEndDriveBMC and
tHoldLowBMC are from the TI TUSB422 data sheet (SLLSEW6C 6.6); the GoodCRC
deadline tTransmit = 195 us (8,863 clocks) is from memory, unchecked (the
specification was not read).
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import usbpd as U
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
IMEM = 512
THREADS = [0, 1]
T_TRANSMIT = round(195e-6 * U.CLOCK_HZ)     # 8,863 clocks (unchecked figure)
PDO_5V3A = 0x0001912C                       # fixed 5 V (100 x 50 mV), 3 A (300 x 10 mA)
PDO_9V2A = 0x0002D0C8                       # fixed 9 V (180 x 50 mV), 2 A
RDO = 0x1304B12C                            # object 1, 3 A operating and maximum


def pd_bench(backend):
    """FIFOs, the bit engine with its encoders, the data memory, 512 words."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "BE", "BEENC", "DMEM"),
                             imem_words=IMEM)
    return backend.bench()


def start(backend):
    bench = pd_bench(backend)
    line = bench.add(U.CcLine())
    loom = backend.loom(bench, isa=ISA)
    prog = assemble_file(FIRMWARE / "usbpd_sink.loom", isa=ISA, strict=True)
    loom.load(prog.words)
    loom.run(THREADS)
    return bench, line, loom


def run_until(bench, loom, done, limit, words):
    """Step in chunks, draining OUTQ[0] into ``words``, until ``done()``."""
    end = bench.cycle + limit
    while bench.cycle < end and not done():
        bench.step(256)
        words += loom.pop_available(0)
    assert done(), "timed out at cycle %d" % bench.cycle


def check_sink_line(line, after):
    """Every interval between the sink's edges is a half-bit or a bit of
    300 kbit/s give or take the 4-clock slot grid (75.75 or 151.5 clocks,
    each edge 0 to 3 clocks late), well inside 270 to 330 kbit/s; the
    sink never drives while the source does. After the EOP (TUSB422 data
    sheet SLLSEW6C 6.6, CC pins in PD mode): TXEN falls at most
    tEndDriveBMC = 23 us after the end of the frame's last bit, and 1 to 23
    us (tHoldLowBMC) after the final high-to-low transition, the line's
    last edge. Returns (end drive, hold low) in clocks."""
    edges = line.sink_edges(after)
    for a, b in zip(edges, edges[1:]):
        n = round((b - a) / (U.BIT / 2))
        assert n in (1, 2) and abs((b - a) - n * U.BIT / 2) <= 4, (a, b)
    assert not line.collisions, line.collisions[:3]
    assert [lv for c, lv, who in line.edges if who == "sink"][-1] == 0
    nbits = len(U.decode_edges(edges))
    frame_end = edges[0] + nbits * U.BIT          # the end of the EOP's last bit
    fall = [c for c in line.txen_falls if c > edges[-1]][0]
    end_drive, hold = fall - frame_end, fall - edges[-1]
    us = U.CLOCK_HZ / 1e6
    assert end_drive <= 23 * us, end_drive
    assert 1 * us <= hold <= 23 * us, hold
    return end_drive, hold


def source_sends(backend, hdr, objects, crc_flip=0, bit=U.BIT):
    """The source sends one message; run until the sink has answered (or
    for long enough that it would have). Returns (bench, line, words,
    cycle of the source's last edge)."""
    bench, line, loom = start(backend)
    bench.step(400)
    edges = line.send(U.message_bits(hdr, objects, crc_flip), bench.cycle + 200, bit)
    last = edges[-1][0]
    words = []
    if crc_flip:
        run_until(bench, loom, lambda: bench.cycle > last + T_TRANSMIT + 2000
                  and len(words) >= 1, last + 3 * T_TRANSMIT - bench.cycle, words)
    else:
        run_until(bench, loom, lambda: line.txen_falls and len(words) >= 2 + 2 * len(objects),
                  last + 4 * T_TRANSMIT - bench.cycle, words)
    assert loom.badop() == 0
    return bench, line, words, last


def test_usbpd_source_caps_goodcrc(backend):
    """A Source_Capabilities with one PDO (MessageID 3): the sink answers
    GoodCRC with MessageID 3, sink and UFP, the source's revision, a right
    CRC, its first edge within tTransmit of the source's last, every edge
    on the 300 kbit/s grid; the host gets status 0x9001 (GoodCRC sent, one
    object), the header and the PDO."""
    hdr = U.header(U.SOURCE_CAP, 1, 3, rev=1, power_role=1, data_role=1)
    bench, line, words, last = source_sends(backend, hdr, [PDO_5V3A])
    assert words == [0x9001, hdr, PDO_5V3A & 0xFFFF, PDO_5V3A >> 16]
    reply = line.sink_message(last)
    assert reply.crc_ok and reply.error is None, reply
    assert reply.header == U.header(U.GOODCRC, 0, 3, rev=1)
    assert reply.preamble == U.PREAMBLE_BITS
    first = line.sink_edges(last)[0]
    assert 0 < first - last <= T_TRANSMIT, first - last
    check_sink_line(line, last)


def test_usbpd_request_sent(backend):
    """The host pushes a Request (header and RDO) to INQ[1]: the sink sends
    it with TXEN high, a 64-bit preamble, SOP, a right CRC and EOP, every
    edge on the 300 kbit/s grid; the source answers GoodCRC (MessageID 0)
    20 us later, the sink reports it (status 0x8000: no object, no GoodCRC
    sent, no error, then the header) and does not answer it."""
    bench, line, loom = start(backend)
    bench.step(400)
    req = U.header(U.REQUEST, 1, 0, rev=1)
    t0 = bench.cycle
    loom.push(1, [req, RDO & 0xFFFF, RDO >> 16])
    words = []
    run_until(bench, loom, lambda: line.txen_falls, 40000, words)
    msg = line.sink_message(t0)
    assert msg.crc_ok and msg.error is None, msg
    assert (msg.header, msg.objects, msg.preamble) == (req, [RDO], U.PREAMBLE_BITS)
    check_sink_line(line, t0)
    gc = U.header(U.GOODCRC, 0, 0, rev=1, power_role=1, data_role=1)
    end = line.send(U.message_bits(gc), bench.cycle + 900)[-1][0]
    run_until(bench, loom, lambda: len(words) >= 2 and bench.cycle > end + T_TRANSMIT,
              end + 2 * T_TRANSMIT - bench.cycle, words)
    assert words == [0x8000, gc]
    assert len(line.txen_rises) == 1                # no GoodCRC for a GoodCRC
    assert loom.badop() == 0


def test_usbpd_crc_error(backend):
    """A Source_Capabilities whose CRC has one bit wrong: no GoodCRC (TXEN
    never rises within tTransmit and long after), and the host gets one
    status word with the CRC error bit (0x8101)."""
    hdr = U.header(U.SOURCE_CAP, 1, 5, rev=1, power_role=1, data_role=1)
    bench, line, words, last = source_sends(backend, hdr, [PDO_5V3A], crc_flip=1 << 7)
    assert words == [0x8101]
    assert line.txen_rises == []


@model_only("rate corners, 2 x 2 messages; the RTL runs 300 kbit/s")
@pytest.mark.parametrize("kbps", [270, 330])
def test_usbpd_rate_corners(backend, kbps):
    """The ends of the bit-rate window (270 and 330 kbit/s, TUSB422 6.6):
    a Source_Capabilities with two PDOs, MessageID 6, is received and
    answered as at 300 kbit/s."""
    hdr = U.header(U.SOURCE_CAP, 2, 6, rev=1, power_role=1, data_role=1)
    pdos = [PDO_5V3A, PDO_9V2A]
    bench, line, words, last = source_sends(backend, hdr, pdos,
                                            bit=U.CLOCK_HZ / (kbps * 1000))
    assert words == [0x9002, hdr] + [w for p in pdos for w in (p & 0xFFFF, p >> 16)]
    reply = line.sink_message(last)
    assert reply.crc_ok and reply.header == U.header(U.GOODCRC, 0, 6, rev=1)
    assert 0 < line.sink_edges(last)[0] - last <= T_TRANSMIT


@model_only("seven objects, 49,000 clocks; the RTL runs one object")
def test_usbpd_seven_objects(backend):
    """The longest message, seven data objects (17 words in the buffer):
    received, answered and reported whole."""
    pdos = [PDO_5V3A + k for k in range(7)]
    hdr = U.header(U.SOURCE_CAP, 7, 1, rev=2, power_role=1, data_role=1)
    bench, line, words, last = source_sends(backend, hdr, pdos)
    assert words == [0x9007, hdr] + [w for p in pdos for w in (p & 0xFFFF, p >> 16)]
    assert line.sink_message(last).header == U.header(U.GOODCRC, 0, 1, rev=2)


@model_only("a bad symbol; the RTL runs the CRC error")
def test_usbpd_bad_symbol(backend):
    """A message with a reserved 5-bit code (00000) in place of a data
    symbol: no GoodCRC, status 0x8200 (symbol error)."""
    hdr = U.header(U.SOURCE_CAP, 1, 2, rev=1, power_role=1, data_role=1)
    bits = U.message_bits(hdr, [PDO_5V3A])
    at = U.PREAMBLE_BITS + 20 + 5 * 6         # the third symbol of the PDO
    bits[at:at + 5] = [0] * 5
    bench, line, loom = start(backend)
    bench.step(400)
    last = line.send(bits, bench.cycle + 200)[-1][0]
    words = []
    run_until(bench, loom, lambda: words and bench.cycle > last + T_TRANSMIT,
              last + 2 * T_TRANSMIT - bench.cycle, words)
    assert words == [0x8200] and line.txen_rises == []


def test_usbpd_model_selftest():
    """The model alone: CRC-32/ISO-HDLC check value 0xCBF43926 and residue
    0xDEBB20E3 (RevEng), and a message round trip through bits and edges."""
    U.selftest()
    hdr = U.header(U.SOURCE_CAP, 1, 4, power_role=1)
    bits = U.message_bits(hdr, [PDO_5V3A])
    edges = [c for c, _ in U.bmc_edges(bits, 1000)]
    m = U.parse_bits(U.decode_edges(edges))
    assert m.crc_ok and m.header == hdr and m.preamble == 64
