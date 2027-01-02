"""L3-UBX on the model and the RTL: firmware/ubx_host.loom and
ubx_gnss.loom.

The u-blox UBX binary protocol over a UART (8N1, idle high, 9600 baud by
default), sharing the line with NMEA sentences: frames of 0xB5 0x62,
class, id, a little-endian 16-bit length, the payload and the 8-bit
Fletcher checksum CK_A CK_B. ``tools.protomodels.ubx`` is the reference
model (checksum, frames, ACK-ACK/NAK, CFG-MSG, NAV-PVT, NMEA, the mixed
stream splitter, line models), written from u-blox UBX-13003221 R28 and
checked against pyubx2's test vectors, as its docstring cites. Expected
values come from those sources through the model, from the programs'
headers (the host interface words, the data layout, the time-out unit)
and from SEMANTICS (one slot every 4 clocks), never from what the model
or the RTL did.

Published frames replayed byte for byte (pyubx2, master, read
2027-01-01): the ACK-ACK for CFG-MSG of ``tests/test_parse.py``
``testAck`` and the 8-byte CFG-MSG of ``testCfg*``; the first NAV-PVT of
``tests/pygpsdata-MIXED3.log`` (100 bytes, below) with the $GPGSA sentence
that follows it there; ``tests/test_stream.py`` ``testMIXED`` gives the
decoded fields checked here (fixType 3, gnssFixOk 1, numSV 7, lon
-2.2402308, lat 53.4507167). The capture file itself is not copied.

Clocks. Every scenario runs at the chip's signed-off clock, 45.45 MHz
(22 ns). The RTL scenarios and most model ones run on a scaled bit of 200
clocks (227273 baud, a rate u-blox UARTs offer, 230400, is 1.3 % away):
the default 9600 baud is 4734.8 clocks a bit and would make a NAV-PVT frame
24 times as long in Icarus. One model scenario runs at 9600 baud with
every edge checked against that grid. The host's thread 0 tick is a bit,
thread 1's a quarter bit, as the header says; ubx_gnss's threads the same.

Every body that takes a ``backend`` (``tools/tests/fw_backend.py``) runs
on the golden model under pytest and on the RTL under ``test/test_fw.py``.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import ubx
from tools.protomodels.bench import Model, pad_of
from tools.protomodels.ubx import UbxRx, UbxTx
from tools.tests.fw_backend import model_only

ISA = load()
IMEM = 512
FW = REPO / "firmware"
HOST = assemble_file(FW / "ubx_host.loom", isa=ISA, imem_words=IMEM, strict=True)
GNSS = assemble_file(FW / "ubx_gnss.loom", isa=ISA, imem_words=IMEM, strict=True)

CLOCK = 1e9 / 22                # 45.45 MHz, the signed-off clock
BIT = 200.0                     # the scaled bit (clocks)
BIT_9600 = CLOCK / ubx.BAUD     # 4734.8 clocks
CTL_T, RX_T = 0, 1              # ubx_host's threads (header)
GTX_T, GRX_T = 2, 3             # ubx_gnss's threads (header)

# Data memory (headers).
BUFA, TMO, CUR, ACKW, ACKK, BADCK = 0x06A, 0x07A, 0x07B, 0x07C, 0x07D, 0x07E
BUFB = 0x1F0
PVTB, PER = 0x14A, 0x1EE

# Published frames (pyubx2; module docstring).
PYUBX2_ACK = bytes.fromhex("b5620501020006010f38")
PYUBX2_CFG_MSG = bytes.fromhex("b56206010800f0010001010100000336")
MIXED3_PVT = bytes.fromhex(
    "b56201075c00a8fe060ce607011208022f3725000000ef52fdff0301ea07fc2aaafe"
    "9feedb1faa4c0100468f0000df2200005d1c000093fffffffcffffff070000006d00"
    "00000000000068030000dc6c9e00f4000000ee134f2f00000000000000003f6f")
MIXED3_GSA = b"$GPGSA,A,3,02,13,20,07,05,30,09,,,,,,2.44,1.63,1.82*05\r\n"


def tick(bit, per_bit):
    """TICK_INT, TICK_FRAC for ``per_bit`` ticks a bit."""
    return divmod(int(round(bit / per_bit * 256)), 256)


def result(code):
    """ubx_host's outcome word (header): 1 ACK, 2 NAK, 3 time-out, 0 poll."""
    return 0x4000 | code


def report(pvt):
    """ubx_host's five NAV-PVT words (header) for a ``ubx.Pvt``."""
    lon, lat = pvt.lon & 0xFFFFFFFF, pvt.lat & 0xFFFFFFFF
    return [0x8000 | (pvt.flags & 1) << 12 | pvt.fix_type << 8 | pvt.num_sv,
            lon & 0xFFFF, lon >> 16, lat & 0xFFFF, lat >> 16]


def command(msg_cls, msg_id, payload=()):
    """The INQ[0] words for one message (header)."""
    return [msg_cls << 8 | msg_id, len(payload)] + list(payload)


def features(backend, **kwargs):
    if backend.name == "model":
        return backend.bench(features=("FIFO", "BE", "BEENC", "DMEM"),
                             imem_words=IMEM, **kwargs)
    return backend.bench(**kwargs)


class Wire(Model):
    """A board wire from a chip output to a chip input, one clock late;
    high before the first cycle."""

    def __init__(self, src, dst):
        self.src, self.dst, self.level = pad_of(src), pad_of(dst), 1

    def drive(self, drive, cycle):
        drive.set(self.dst, self.level)

    def observe(self, lines):
        self.level = lines.get(self.src)


def set_rate(loom, ctl, rx, bit):
    ti, tf = tick(bit, 1)
    loom.write_csr(ctl, "TICK_INT", ti)
    loom.write_csr(ctl, "TICK_FRAC", tf)
    ti, tf = tick(bit, 4)
    loom.write_csr(rx, "TICK_INT", ti)
    loom.write_csr(rx, "TICK_FRAC", tf)


def boot_host(backend, *, bit=BIT, tmo=None):
    """ubx_host alone: a UART model drives IN0 (the receiver's TX), another
    decodes OUT0 (the host's TX)."""
    bench = features(backend)
    tx = bench.add(UbxTx("IN0", bit))
    rx = bench.add(UbxRx("OUT0", bit))
    words = dict(HOST.words)
    if tmo is not None:
        words[TMO] = tmo
    loom = backend.loom(bench, isa=ISA)
    loom.load(words)
    set_rate(loom, CTL_T, RX_T, bit)
    loom.run([CTL_T, RX_T], exclusive=True)
    tx.idle_until(bench.cycle + 4 * bit)
    return bench, loom, tx, rx


def memory(loom, addr, count=1):
    loom.halt([0, 1, 2, 3])
    return loom.read_imem(addr, count)


def settle(bench, cond, bit=BIT, limit=600000):
    assert bench.run_until(cond, limit, every=200)
    bench.step(int(2 * bit))


def check_edges(rx, frames, bit=BIT, tol=4.0):
    """Every edge of each byte within ``tol`` clocks of its bit grid."""
    for f in frames:
        assert not f.framing_error
        for _, off in rx.edge_offsets(f):
            assert abs(off) <= tol, (f.value, off)


# ======================================================== RTL scenarios
def test_ubx_host_cfg_msg_acked(backend):
    """The host pushes pyubx2's CFG-MSG (NMEA GLL on UART1, USB and UART2):
    ubx_host sends it byte for byte as pyubx2's frame (checksum 0x03 0x36),
    every edge on the bit grid; pyubx2's ACK-ACK for CFG-MSG comes back and
    the outcome is ACK (0x4001), with ACKW/ACKK holding it."""
    bench, loom, tx, rx = boot_host(backend)
    payload = list(PYUBX2_CFG_MSG[6:14])
    assert ubx.frame(ubx.CLS_CFG, ubx.ID_CFG_MSG, payload) == list(PYUBX2_CFG_MSG)
    loom.push(CTL_T, command(ubx.CLS_CFG, ubx.ID_CFG_MSG, payload))
    settle(bench, lambda: len(rx.frames) >= len(PYUBX2_CFG_MSG))
    assert bytes(f.value for f in rx.frames) == PYUBX2_CFG_MSG
    check_edges(rx, rx.frames)
    assert list(PYUBX2_ACK) == ubx.ack(ubx.CLS_CFG, ubx.ID_CFG_MSG)
    tx.send_bytes(PYUBX2_ACK)
    settle(bench, lambda: not tx.busy)
    assert loom.pop(CTL_T, 1) == [result(1)]
    assert memory(loom, ACKW, 3) == [0x0601, 1, 0]


@model_only("the host and stand-in epoch on the RTL covers a NAV-PVT after NMEA text")
def test_ubx_host_mixed_stream_pvt(backend):
    """The receiver's stream: junk with a false 0xB5 (0xB5 0x00), pyubx2's
    $GPGSA sentence, then pyubx2's NAV-PVT from the mixed capture: the host
    reports fixType 3, gnssFixOK, numSV 7, lon -22402308 and lat
    534507167 (pyubx2's decoded values, in 1e-7 degrees) in five words."""
    bench, loom, tx, _ = boot_host(backend)
    stream = bytes([0x00, 0xB5, 0x00, 0x62]) + MIXED3_GSA + MIXED3_PVT
    p = ubx.Parser(max_len=255)
    p.feed(stream)
    assert [(f.cls, f.mid, f.ok) for f in p.frames] == [(1, 7, True)]
    assert p.sentences == [MIXED3_GSA[1:-2].decode()]
    pvt = ubx.parse_pvt(p.frames[0].payload)
    assert (pvt.fix_type, pvt.flags & 1, pvt.num_sv, pvt.lon, pvt.lat) == \
        (3, 1, 7, -22402308, 534507167)
    tx.send_bytes(stream)
    settle(bench, lambda: not tx.busy)
    assert loom.pop(CTL_T, 5) == report(pvt)
    assert memory(loom, BADCK)[0] == 0


def test_ubx_host_bad_checksum_and_nak(backend):
    """A CFG-PRT poll-size message (class 0x06 id 0x00, one byte) is sent;
    the answers: an ACK-ACK for it with a bad CK_B (dropped, BADCK 1), an
    ACK-ACK for another id (ignored), then ACK-NAK for it: outcome NAK
    (0x4002)."""
    bench, loom, tx, rx = boot_host(backend)
    loom.push(CTL_T, command(ubx.CLS_CFG, ubx.ID_CFG_PRT, [1]))
    want = ubx.frame(ubx.CLS_CFG, ubx.ID_CFG_PRT, [1])
    settle(bench, lambda: len(rx.frames) >= len(want))
    assert [f.value for f in rx.frames] == want
    bad = ubx.ack(ubx.CLS_CFG, ubx.ID_CFG_PRT)
    bad[-1] ^= 0x01
    tx.send_bytes(bad + ubx.ack(ubx.CLS_CFG, ubx.ID_CFG_RATE)
                  + ubx.ack(ubx.CLS_CFG, ubx.ID_CFG_PRT, ok=False))
    settle(bench, lambda: not tx.busy)
    assert loom.pop(CTL_T, 1) == [result(2)]
    assert memory(loom, ACKW, 3) == [0x0600, 0, 1]


def test_ubx_memory_maps_match_headers():
    """The addresses above are the headers' maps; the assembled symbols
    agree, and the two programs share no word (they run together)."""
    for name, addr in (("BUFA", BUFA), ("TMO", TMO), ("CUR", CUR),
                       ("ACKW", ACKW), ("ACKK", ACKK), ("BADCK", BADCK),
                       ("BUFB", BUFB)):
        assert HOST.symbols[name] == addr, name
    assert GNSS.symbols["PVTB"] == PVTB and GNSS.symbols["PER"] == PER
    assert not set(HOST.words) & set(GNSS.words)
    assert len(HOST.words) + len(GNSS.words) <= IMEM


def boot_both(backend, *, bit=BIT, per=None, tmo=None):
    """ubx_host on threads 0, 1 and ubx_gnss on threads 2, 3, wired as the
    headers say (OUT0 to IN1, OUT1 to IN0); UART decoders watch both
    lines. ``per`` sets ubx_gnss's wait after an epoch (units of 64 bits)."""
    bench = features(backend)
    bench.add(Wire("OUT0", "IN1"))
    bench.add(Wire("OUT1", "IN0"))
    host_rx = bench.add(UbxRx("OUT0", bit))      # what the host sends
    gnss_rx = bench.add(UbxRx("OUT1", bit))      # what the stand-in sends
    words = dict(HOST.words)
    words.update(GNSS.words)
    if per is not None:
        words[PER] = per
    if tmo is not None:
        words[TMO] = tmo
    loom = backend.loom(bench, isa=ISA)
    loom.load(words)
    set_rate(loom, CTL_T, RX_T, bit)
    set_rate(loom, GTX_T, GRX_T, bit)
    loom.run([0, 1, 2, 3], exclusive=True)
    return bench, loom, host_rx, gnss_rx


def epoch_bytes():
    """ubx_gnss's epoch (header): the NAV-PVT of pyubx2's capture and the
    $GNTXT sentence."""
    return list(MIXED3_PVT) + ubx.nmea("GNTXT,01,01,02,GPS;GLO;GAL;BDS")


def test_ubx_host_and_gnss_epoch(backend):
    """The stand-in's first epoch, on the wire to the host: pyubx2's
    NAV-PVT byte for byte (the stand-in computes the checksum 0x3F 0x6F
    itself) then the $GNTXT sentence, every edge on the bit grid; the host
    skips the sentence and reports the NAV-PVT's fields."""
    bench, loom, _, gnss_rx = boot_both(backend)
    want = epoch_bytes()
    assert len(want) == 136
    settle(bench, lambda: len(gnss_rx.frames) >= len(want))
    assert [f.value for f in gnss_rx.frames] == want
    check_edges(gnss_rx, gnss_rx.frames)
    p = gnss_rx.parser(max_len=255)
    assert p.sentences == ["GNTXT,01,01,02,GPS;GLO;GAL;BDS*77"]
    pvt = ubx.parse_pvt(p.frames[0].payload)
    assert loom.pop(CTL_T, 5) == report(pvt)


# ================================================ model-only scenarios
@model_only("three exchanges after a whole epoch: the RTL runs the epoch and both answers alone")
def test_ubx_host_and_gnss_answers(backend):
    """With the stand-in: a CFG-MSG rate set is acknowledged (ACK), a
    message of class MON is not configuration (NAK), and a NAV-PVT poll is
    sent with no answer awaited (0x4000) and answered with a NAV-PVT, which
    the host reports. The stand-in's answers are the model's frames."""
    bench, loom, host_rx, gnss_rx = boot_both(backend, per=2)
    pvt = report(ubx.parse_pvt(list(MIXED3_PVT[6:98])))
    reports = []

    def outcome():
        """The next outcome word; the epochs' NAV-PVT reports, which
        come in between (header: bits 15:14), are set aside."""
        while True:
            w = loom.pop(CTL_T, 1)[0]
            if w >> 14 == 1:
                return w
            assert w >> 14 == 2, hex(w)
            reports.append([w] + loom.pop(CTL_T, 4))

    cfg = [ubx.CLS_NAV, ubx.ID_NAV_PVT, 1]
    loom.push(CTL_T, command(ubx.CLS_CFG, ubx.ID_CFG_MSG, cfg))
    assert outcome() == result(1)
    loom.push(CTL_T, command(ubx.CLS_MON, 0x04, [0]))
    assert outcome() == result(2)
    seen = len(reports)
    loom.push(CTL_T, command(ubx.CLS_NAV, ubx.ID_NAV_PVT))
    assert outcome() == result(0)
    reports.append(loom.pop(CTL_T, 5))          # the poll's answer
    assert len(reports) > seen and all(r == pvt for r in reports)
    sent = host_rx.parser().frames
    assert [(f.cls, f.mid, f.payload, f.ok) for f in sent] == [
        (6, 1, cfg, True), (0x0A, 4, [0], True), (1, 7, [], True)]
    got = [(f.cls, f.mid, f.payload) for f in gnss_rx.parser().frames if f.cls == 5]
    assert got == [(5, 1, [6, 1]), (5, 0, [0x0A, 4])]


@model_only("a time-out of 64 bit times")
def test_ubx_host_ack_timeout(backend):
    """TMO = 1 (64 bit times) and nobody answers: outcome time-out
    (0x4003), reported no sooner than 64 bit times after the frame."""
    bench, loom, _, rx = boot_host(backend, tmo=1)
    loom.push(CTL_T, command(ubx.CLS_CFG, ubx.ID_CFG_RATE, [0xE8, 0x03, 1, 0, 1, 0]))
    settle(bench, lambda: len(rx.frames) >= 14)
    end = rx.frames[-1].start + 10 * BIT
    assert loom.pop(CTL_T, 1) == [result(3)]
    assert bench.cycle - end >= 63 * BIT


@model_only("an oversize length and a report with negative fields")
def test_ubx_host_oversize_and_negative_fix(backend):
    """A false header with length 256 is dropped at its length (program's
    choice, header), so pyubx2's ACK-ACK right after it is found; then a
    NAV-PVT with no fix, no satellites and negative lon and lat is reported
    with its sign bits, gnssFixOK clear."""
    bench, loom, tx, _ = boot_host(backend)
    pvt = ubx.nav_pvt(fix_type=ubx.FIX_NONE, num_sv=0, lon=-1234567890,
                      lat=-876543210, flags=0)
    stream = [0xB5, 0x62, 0x05, 0x01, 0x00, 0x01] + list(PYUBX2_ACK) + \
        ubx.frame(ubx.CLS_NAV, ubx.ID_NAV_PVT, pvt)
    p = ubx.Parser(max_len=255)
    p.feed(stream)
    assert p.oversize == 1 and [f.ok for f in p.frames] == [True, True]
    tx.send_bytes(stream)
    settle(bench, lambda: not tx.busy)
    assert loom.pop(CTL_T, 5) == report(ubx.parse_pvt(pvt))
    assert memory(loom, ACKW, 3) == [0x0601, 1, 0]


@model_only("9600 baud, the default rate: 4734.8 clocks a bit")
def test_ubx_host_9600_baud(backend):
    """At the real default rate: a CFG-PRT poll goes out byte for byte with
    every edge within 4 clocks of the 9600-baud grid (outcome 0x4000, no
    answer awaited for a poll), while pyubx2's ACK-ACK comes in and is
    stored."""
    bench, loom, tx, rx = boot_host(backend, bit=BIT_9600)
    loom.push(CTL_T, command(ubx.CLS_CFG, ubx.ID_CFG_PRT))
    tx.send_bytes(PYUBX2_ACK)
    want = ubx.poll(ubx.CLS_CFG, ubx.ID_CFG_PRT)
    settle(bench, lambda: len(rx.frames) >= len(want) and not tx.busy,
           bit=BIT_9600, limit=900000)
    assert [f.value for f in rx.frames] == want
    check_edges(rx, rx.frames, bit=BIT_9600)
    assert loom.pop(CTL_T, 1) == [result(0)]
    assert memory(loom, ACKW, 3) == [0x0601, 1, 0]
