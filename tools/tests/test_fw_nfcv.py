"""L3 for the ISO/IEC 15693 (NFC-V) programs (``nfcv_card``, ``nfcv_reader``),
model and RTL.

The card (ENV = IN0, the reader's field, low = a pause; LM = OUT0, its load
switch) is driven by ``nfcv.Vcd``, a model reader that lays "1 out of 4"
pauses on ENV and decodes the load line (``decode_vicc``: every edge held
to the fc/32 grid, every modulated half 8 whole pulses, the SOF and EOF, the
first edge held to the t1 window of [LRI2K] Table 19).

The reader (TX = OUT0, its field; RX = IN0, the card's load line) runs
against ``nfcv.CardField``: model cards that decode each request
(``decode_vcd``: every pause on the 128/fc grid) and answer t1 nominal after
its EOF. Expected values come from the sources of
``tools/protomodels/nfcv.py``: the frames from [LRI2K] 20.1 and 20.3 and
[PM3], the CRC from [LRI2K] Annex B and [REVENG], the timings from [LRI2K]
3.2 to 3.4, 5.1.1, 6.1.1, 6.3.1 and Table 19.

The real rate is slow for the RTL: one INVENTORY and its answer is about
270 k clocks at 45.45 MHz. The RTL scenarios therefore run every time
halved (the programs take their timings from the host, and the tests give
them those of a carrier at 2 fc = 27.12 MHz); the same scenarios and the
error and option cases run on the model at the real rate.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import nfcv as V
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
IMEM = 512
CLOCK = 45.45e6                         # the signed-off clock
FAST = 2 * V.FC                         # the RTL's doubled rate
UID = [0x2B, 0x9C, 0x41, 0x6A, 0x01, 0x00, 0x04, 0xE0]   # UID0 (LSB) first
DSFID, AFI = 0x00, 0x00
BLOCKS = [[0x10, 0x11, 0x12, 0x13], [0xCA, 0xFE, 0xF0, 0x0D]]


def program(name):
    return assemble_file(FIRMWARE / ("%s.loom" % name), isa=ISA, strict=True)


def nfcv_bench(backend):
    """FIFOs, the deadline latch and the data memory; the RTL has them all."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD", "DMEM"), imem_words=IMEM)
    return backend.bench()


def card_params(clock, fc, uid=UID, dsfid=DSFID, afi=AFI, blocks=BLOCKS):
    """nfcv_card's host words (its header): TICK_INT and TICK_FRAC of h =
    16/fc, T = 128/fc, t1 = 4352/fc in clocks, DSFID | AFI << 8, NB, the
    UID and the blocks two bytes a word."""
    h256 = int(round(clock * V.SUB_FC / 2 / fc * 256))
    words = [h256 >> 8, h256 & 0xFF, int(round(clock * V.PAUSE_FC / fc)),
             int(round(clock * V.T1_FC[1] / fc)), dsfid | afi << 8, len(blocks)]
    for data in [uid[:4], uid[4:]] + [list(b) for b in blocks]:
        words += [data[0] | data[1] << 8, data[2] | data[3] << 8]
    return words


class CardSession:
    """nfcv_card on thread 0 and a model reader on its pins."""

    def __init__(self, backend, fc=V.FC, clock=CLOCK, **kw):
        self.clock, self.fc = clock, fc
        self.bench = nfcv_bench(backend)
        self.vcd = self.bench.add(V.Vcd("IN0", "OUT0", clock, fc))
        self.loom = backend.loom(self.bench, isa=ISA)
        self.loom.load(program("nfcv_card"), verify=backend.name == "model")
        self.loom.run(0)
        self.loom.push(0, card_params(clock, fc, **kw))
        self.at = self.bench.cycle + 3000

    def frame(self, req, answer_bytes):
        """Send ``req``, run past the longest answer of ``answer_bytes``;
        returns (answer bytes, violations, first edge after the EOF)."""
        eof = self.vcd.send(req, self.at)
        span = self.vcd.answer_clocks(answer_bytes) + 2000
        self.bench.step(eof + int(span) - self.bench.cycle)
        self.at = self.bench.cycle + 1000
        return self.vcd.answer()


# ------------------------------------------------------------- the model
def test_nfcv_model_crc_and_codings():
    """The CRC's check value 906Eh ([REVENG]); [LRI2K] Annex B's example
    01 02 03 04 sent with 91h 39h; INVENTORY is 26 01 00 F6 0A ([PM3]'s
    26 01 00 and its CRC); both codings decode back, and a pause off its
    grid and a short pulse train are caught."""
    assert V.crc16(b"123456789") == 0x906E
    assert V.with_crc([1, 2, 3, 4])[4:] == [0x91, 0x39]
    assert V.inventory() == [0x26, 0x01, 0x00, 0xF6, 0x0A]
    assert V.crc_ok(V.inventory()) and not V.crc_ok([0x26, 0x01, 0x00, 0xF6, 0x0B])
    assert V.vcd_ticks([0xE1])[:6] == [0, 5, 11, 17, 29, 39]   # [LRI2K] Figure 7
    for fc in (V.FC, FAST):
        req = V.read_single(1, UID, option=True)
        pauses = V.vcd_pauses(req, 1000, CLOCK, fc)
        assert V.decode_vcd(pauses, CLOCK, fc) == (req, [])
        ans = V.with_crc([0, 0x5A] + UID)
        got, errs, t0 = V.decode_vicc(V.vicc_changes(ans, 1000, CLOCK, fc), CLOCK, fc)
        assert errs == [] and got == ans and t0 == round(V.vicc_first_edge(1000, CLOCK, fc))
    late = [(f + 9, r + 9) if i == 4 else (f, r) for i, (f, r) in enumerate(pauses)]
    assert V.decode_vcd(late, CLOCK, fc)[1]
    short = V.vicc_changes(ans, 1000, CLOCK, fc)
    assert V.decode_vicc(short[:-2] + short[-1:], CLOCK, fc)[1]


# -------------------------------------------------------------- the card
def card_inventory(s):
    """INVENTORY with no mask: flags 00h, DSFID, the UID and its CRC, the
    first edge inside the t1 window and every edge on the fc/32 grid."""
    data, errs, t = s.frame(V.inventory(), 12)
    assert errs == [] and data == V.with_crc([0x00, DSFID] + UID), (data, errs)
    return t


def test_nfcv_card_inventory(backend):
    """At the doubled rate (the RTL's): a request with a CRC error gets
    silence, then INVENTORY gets the card's answer."""
    s = CardSession(backend, FAST)
    bad = V.inventory()
    bad[-1] ^= 0x40
    assert s.frame(bad, 12)[1] == ["no answer"]
    card_inventory(s)


@model_only("the real rate: about 270 k clocks an exchange; the RTL runs the doubled rate")
def test_nfcv_card_inventory_real_rate(backend):
    """INVENTORY at 13.56 MHz timings: the first edge t1 + 56.64 us after
    the EOF's rise, within [LRI2K] Table 19's 318.6 .. 323.3 us."""
    s = CardSession(backend, V.FC)
    t = card_inventory(s)
    us = t / CLOCK * 1e6 - 56.64
    assert 318.6 <= us <= 323.3, us


@model_only("the mask, AFI and READ SINGLE BLOCK cases: INVENTORY runs on the RTL")
def test_nfcv_card_mask_afi_and_read(backend):
    """A mask that matches the UID's low bits gets the answer, one bit off
    gets silence; AFI 0 is answered and another AFI not; READ SINGLE BLOCK
    unaddressed, addressed with the option flag, addressed to another UID
    (silence) and past the last block (error 10h)."""
    s = CardSession(backend, FAST)
    uid = int.from_bytes(bytes(UID), "little")
    data, errs, _ = s.frame(V.inventory(12, uid & 0xFFF), 12)
    assert errs == [] and data == V.with_crc([0, DSFID] + UID), (data, errs)
    assert s.frame(V.inventory(12, (uid ^ 0x800) & 0xFFF), 12)[1] == ["no answer"]
    data, errs, _ = s.frame(V.inventory(64, uid), 12)
    assert errs == [] and data == V.with_crc([0, DSFID] + UID), (data, errs)
    data, errs, _ = s.frame(V.inventory(afi=0), 12)
    assert errs == [] and data[2:10] == UID
    assert s.frame(V.inventory(afi=0x12), 12)[1] == ["no answer"]
    data, errs, _ = s.frame(V.read_single(1), 7)
    assert errs == [] and data == V.with_crc([0] + BLOCKS[1]), (data, errs)
    data, errs, _ = s.frame(V.read_single(0, UID, option=True), 8)
    assert errs == [] and data == V.with_crc([0, 0] + BLOCKS[0]), (data, errs)
    other = list(UID)
    other[3] ^= 1
    assert s.frame(V.read_single(0, other), 8)[1] == ["no answer"]
    data, errs, _ = s.frame(V.read_single(5), 4)
    assert errs == [] and data == V.with_crc([V.RES_ERROR, V.ERR_NO_BLOCK]), (data, errs)
    assert s.frame(V.inventory(flags=V.F_INV | V.F_SLOT1), 12)[1] == ["no answer"]


# ------------------------------------------------------------ the reader
def reader_params(clock, fc):
    """nfcv_reader's host words (its header): TICK_INT and TICK_FRAC of T =
    128/fc, H = 256/fc and TMO = (4384 + 768 + 128)/fc in clocks: t1 max,
    the SOF's unmodulated 56.64 us and a tick of margin."""
    t256 = int(round(clock * V.PAUSE_FC / fc * 256))
    return [t256 >> 8, t256 & 0xFF, int(round(clock * V.HALF_FC / fc)),
            int(round(clock * (V.T1_FC[2] + 3 * V.HALF_FC + V.PAUSE_FC) / fc))]


class ReaderSession:
    """nfcv_reader on thread 0 and model cards in its field."""

    def __init__(self, backend, cards, fc=V.FC, clock=CLOCK):
        self.clock, self.fc = clock, fc
        self.bench = nfcv_bench(backend)
        self.field = self.bench.add(V.CardField("OUT0", "IN0", clock, cards, fc))
        self.vcd = V.Vcd("IN0", "OUT0", clock, fc)        # for its durations
        self.loom = backend.loom(self.bench, isa=ISA)
        self.loom.load(program("nfcv_reader"), verify=backend.name == "model")
        self.loom.run(0)
        self.loom.push(0, reader_params(clock, fc))

    def request(self, word, req_bytes=5, answer_bytes=12):
        """One request; runs past its longest answer, then reads the
        report: (STATUS, the bytes)."""
        self.loom.push(0, [word])
        span = self.vcd.frame_clocks(req_bytes) + self.vcd.answer_clocks(answer_bytes)
        self.bench.step(int(span) + 3000)
        head = self.loom.pop(0, 1, max_polls=200)[0]
        n = head >> 8
        words = self.loom.pop(0, (n + 1) // 2, max_polls=50) if n else []
        data = [w >> (8 * k) & 0xFF for w in words for k in (0, 1)][:n]
        return head & 0xFF, data

    def frames_clean(self):
        """Every request the reader sent, each pause on the 128/fc grid."""
        for _, data, errs in self.field.frames:
            assert errs == [], (data, errs)
        return [data for _, data, _ in self.field.frames]


def card(**kw):
    return V.Vicc(UID, dsfid=0x5A, blocks=BLOCKS, **kw)


def test_nfcv_reader_inventory(backend):
    """At the doubled rate (the RTL's): INVENTORY sent on the 128/fc grid
    (26 01 00 F6 0A), the card's answer decoded, its CRC checked, flags,
    DSFID and UID reported."""
    s = ReaderSession(backend, [card()], FAST)
    assert s.request(0) == (0, [0x00, 0x5A] + UID)
    assert s.frames_clean() == [V.inventory()]


@model_only("the real rate: about 270 k clocks an exchange; the RTL runs the doubled rate")
def test_nfcv_reader_inventory_real_rate(backend):
    """INVENTORY at 13.56 MHz timings: every pause 128/fc (9.44 us) long on
    the 256/fc grid ([LRI2K] Figures 6, 9, 10), a symbol 75.52 us, and the
    answer read."""
    s = ReaderSession(backend, [card()], V.FC)
    assert s.request(0) == (0, [0x00, 0x5A] + UID)
    (pauses, data, errs), = s.field.frames
    assert errs == [] and data == V.inventory()
    us = [(r - f) / CLOCK * 1e6 for f, r in pauses]
    assert all(abs(u - 9.44) < 0.05 for u in us), us
    sym = (pauses[11][0] - pauses[10][0]) / CLOCK * 1e6     # byte 00h: 00 then 00
    assert abs(sym - 75.52) < 0.05, sym


@model_only("READ SINGLE BLOCK and the error reports: INVENTORY runs on the RTL")
def test_nfcv_reader_read_and_errors(backend):
    """READ SINGLE BLOCK 1 reads its 4 bytes; block 7 reads the card's error
    (flags 01h, 10h) with STATUS 0; a card whose CRC is wrong gives STATUS 3
    with the bytes; no card gives STATUS 1; two cards answering at once
    (their load lines ORed, 3 clocks apart) give a coding or CRC error."""
    s = ReaderSession(backend, [card()], FAST)
    assert s.request(0x101, 5, 7) == (0, [0x00] + BLOCKS[1])
    assert s.request(0x107, 5, 4) == (0, [V.RES_ERROR, V.ERR_NO_BLOCK])
    assert s.frames_clean() == [V.read_single(1), V.read_single(7)]
    s = ReaderSession(backend, [card(bad_crc=True)], FAST)
    assert s.request(0) == (3, [0x00, 0x5A] + UID)
    s = ReaderSession(backend, [], FAST)
    assert s.request(0) == (1, [])
    other = list(UID)
    other[0] ^= 0x01
    s = ReaderSession(backend, [card(), V.Vicc(other, dsfid=0x5A, offset=3)], FAST)
    assert s.request(0)[0] in (2, 3)
