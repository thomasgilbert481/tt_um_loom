"""L3-OSDP on the model and the RTL: firmware/osdp_cp.loom and osdp_pd.loom.

The CP (thread 2: RX = IN1, TX = OUT2, DE = OUT3) polls a ``ModelPD`` and
sends it the host's commands; a ``UartRx`` decodes and times its packets
and DE. The PD (thread 0: RX = IN0, TX = OUT0, DE = OUT1) answers packets a
``UartTx`` sends, and ``ReferencePD`` says what each reply must be.
Together, CP and PD share an ``Rs485Bus`` the bench wires between their pins.

Expected values come from the OSDP sources through the reference model
(``tools/protomodels/osdp.py``: packets, CRC, SQN rules, reply formats,
the two idle characters before a transmitter drives) and from the program
headers (settings, host words), never from what the model or the RTL did.

Rate: 230400 baud, OSDP's fastest, at the signed-off 45.45 MHz (197.3
clocks a bit) on both backends; one model scenario runs at 9600, the
default rate. The timeouts are test settings in ticks (an eighth of a bit),
shorter than the 200 ms reply limit and the 20 ms inter-character timeout,
which would only make the scenarios longer.

Every body takes a ``backend`` (``tools/tests/fw_backend.py``): pytest runs
them on the golden model, ``test/test_fw.py`` on the RTL.
"""

from tools.loomasm import assemble_text
from tools.loomisa import REPO, load
from tools.protomodels import osdp
from tools.protomodels.modbus import Rs485Bus
from tools.protomodels.osdp import ModelPD, ReferencePD, UartRx, UartTx
from tools.tests.fw_backend import model_only

ISA = load()
CP_SRC = REPO / "firmware" / "osdp_cp.loom"
PD_SRC = REPO / "firmware" / "osdp_pd.loom"
IMEM = 512
OVS = 8                                 # ticks a bit (both headers)
CLOCK = 45.45e6

# osdp_cp.loom's data (header): settings and the command buffer's constants.
CP_CB = 0x1D0
CP_TMO, CP_POLL, CP_ICT, CP_RAD, CP_TX = 22, 23, 24, 25, 26

ADDR = 0x65                             # libosdp's test address
PDID = osdp.pdid_data(0x0A0B0C, 0x17, 0x02, 0x01020304, 0x030201)
LED_REC = [0, 0, 1, 5, 5, 1, 0, 0x2C, 0x01, 1, 0, 0, 1, 1]   # one 14-byte record


class Rate:
    """A bit rate: TICK_INT/TICK_FRAC for eight ticks a bit."""

    def __init__(self, baud):
        self.baud = baud
        self.bit = CLOCK / baud
        tick = self.bit / OVS
        self.tick_int = int(tick)
        self.tick_frac = int(round((tick - self.tick_int) * 256))
        self.tick = self.tick_int + self.tick_frac / 256
        self.char = osdp.CHAR_BITS * self.bit
        # Edges land on the 4-clock slot grid, 0 to 3 clocks late (SEMANTICS
        # 2), and fractional ticks round: 3 clocks and 1 % of a bit.
        self.edge_tol = 3 + 0.01 * self.bit

    def de_lead_ok(self, lead):
        """DE before the first start bit by one bit, as the headers say:
        the SETD after DE anchors on the tick before it (up to a tick
        earlier) and both edges land on the slot grid (3 clocks each)."""
        return self.bit - self.tick <= lead <= self.bit + 12

    def ticks(self, clocks):
        return int(round(clocks / self.tick))


FAST = Rate(230400)
SLOW = Rate(9600)


def bench_for(backend):
    if backend.name == "model":
        return backend.bench(features=("FIFO", "BE", "BEENC", "DMEM"), imem_words=IMEM)
    return backend.bench()


def program(path):
    prog = assemble_text(path.read_text(encoding="utf-8"), path.name, isa=ISA,
                         imem_words=IMEM, strict=True)
    assert prog.diagnostics == []
    return prog


def cp_data(rate, addr=ADDR, tmo_clocks=None, poll_clocks=None):
    tmo = rate.ticks(tmo_clocks or 5 * rate.char)
    poll = rate.ticks(poll_clocks or 3 * rate.char)
    return {CP_CB + CP_TMO: tmo, CP_CB + CP_POLL: poll, CP_CB + CP_ICT: rate.ticks(3 * rate.char),
            CP_CB + CP_RAD: addr | osdp.REPLY_BIT,
            CP_CB + CP_TX: osdp.SOM, CP_CB + CP_TX + 1: addr, CP_CB + CP_TX + 3: 0}


def boot(backend, bench, rate, threads, data):
    words = {}
    for prog in threads.values():
        assert not set(words) & set(prog.words), "the programs overlap"
        words.update(prog.words)
    assert not set(words) & set(data), "data on code"
    words.update(data)
    loom = backend.loom(bench, isa=ISA)
    loom.load(words)
    for t in threads:
        loom.write_csr(t, "TICK_INT", rate.tick_int)
        loom.write_csr(t, "TICK_FRAC", rate.tick_frac)
    loom.run(sorted(threads))
    return loom


# ---------------------------------------------------------------------- CP
class CpRig:
    """The CP on thread 2, a ``ModelPD`` on its pins, a decoder on its TX
    with DE."""

    def __init__(self, backend, rate=FAST, **data):
        self.rate = rate
        self.bench = bench_for(backend)
        self.mon = self.bench.add(UartRx("OUT2", rate.bit, de="OUT3"))
        self.ref = ReferencePD(ADDR, PDID)
        self.pd = self.bench.add(ModelPD("OUT2", "IN1", rate.bit, self.ref))
        self.loom = boot(backend, self.bench, rate, {2: program(CP_SRC)}, cp_data(rate, **data))
        self.got = []

    def run_commands(self, count, limit_chars=400):
        """Run until the ModelPD has seen ``count`` packets in all and any
        reply to the last is over, draining OUTQ as it goes."""
        r = self.rate
        def drained(cond):
            def test():
                self.got += self.loom.pop_available(2)      # OUTQ holds four
                return cond()
            return test
        ok = self.bench.run_until(drained(lambda: len(self.pd.commands) >= count),
                                  int(limit_chars * r.char), every=int(r.char))
        assert ok, "only %d packets" % len(self.pd.commands)
        self.bench.run_until(drained(lambda: not self.pd.tx.busy), int(40 * r.char),
                             every=int(r.char))
        self.bench.step(int(r.char))
        self.got += self.loom.pop_available(2)

    def reports(self, count):
        while len(self.got) < count:
            self.got += self.loom.pop(2, 1, max_polls=5000)
        out, self.got = self.got[:count], self.got[count:]
        return out

    def check_packets(self):
        """Every CP packet: a mark byte, then the packet, back to back, bit
        edges on time, DE one bit before the mark byte and off at the last
        stop bit's end, two idle characters after the last reply first."""
        r = self.rate
        chars = self.mon.chars
        packets = self.mon.packets()
        replies = [start for start, _ in self.pd.replies]
        for pkt in packets:
            i = chars.index(pkt[0])
            mark = chars[i - 1]
            assert mark.value == osdp.MARK
            run = [mark] + pkt
            assert self.mon.edge_errors(run, r.edge_tol) == []
            rise, fall = self.mon.de_window(run)
            assert r.de_lead_ok(mark.start - rise), (rise, mark.start)
            assert abs(fall - pkt[-1].end) <= r.edge_tol, (fall, pkt[-1].end)
            ends = [s + len(p) * r.char for s, p in self.pd.replies if s < rise]
            if ends:
                assert rise - max(ends) >= osdp.TURNAROUND_CHARS * r.char - r.edge_tol
        return [[c.value for c in p] for p in packets]


def expected_reports(commands, replies):
    """The CP's reports for the replies the ModelPD sent (header format)."""
    out = []
    for cmd, rep in zip(commands, replies):
        if cmd[5] == osdp.POLL and rep[5] == osdp.ACK:
            continue
        out += [len(rep) - 7] + rep[5:-2]
    return out


def sqns(packets):
    return [p[4] & osdp.CTRL_SQN for p in packets]


@model_only("about 11 ms at 230400 baud; test_osdp_cp_and_pd_on_one_bus runs the ID and a card read on the RTL")
def test_osdp_cp_polls_id_led_and_card(backend):
    """Auto polls (their ACKs not reported), a host osdp_ID (PDID back), a
    card read on a poll (osdp_RAW), a host osdp_LED (ACK): every packet
    byte for byte, SQN 0, 1, 2, 3, 1, ..., and the replies reported."""
    rig = CpRig(backend)
    rig.run_commands(1)                             # the first poll, SQN 0
    rig.loom.push(2, [(osdp.ID << 8) | 1, 0x00])
    rig.run_commands(2)
    rig.ref.cards.append(osdp.raw_data(26, [0x12, 0x34, 0x56, 0x40]))
    rig.run_commands(4)                             # a poll or two: the card
    rig.loom.push(2, [(osdp.LED << 8) | len(LED_REC)] + LED_REC)
    n = len(rig.pd.commands)
    rig.run_commands(n + 2)
    packets = rig.check_packets()
    assert all(osdp.check_ok(p) and p[1] == ADDR for p in packets)
    seq = sqns(packets)
    assert seq[0] == 0 and all(b == osdp.next_sqn(a) for a, b in zip(seq, seq[1:]))
    codes = [p[5] for p in packets]
    assert osdp.ID in codes and osdp.LED in codes
    assert packets[codes.index(osdp.ID)] == osdp.build(ADDR, seq[codes.index(osdp.ID)], osdp.ID, [0])
    assert packets[codes.index(osdp.LED)] == osdp.build(ADDR, seq[codes.index(osdp.LED)],
                                                        osdp.LED, LED_REC)
    assert rig.ref.leds == [LED_REC]
    replies = [p for _, p in rig.pd.replies]
    want = expected_reports(packets, replies)
    assert osdp.RAW in [r[5] for r in replies] and osdp.PDID in [r[5] for r in replies]
    assert rig.reports(len(want)) == want
    rig.loom.halt([2])


@model_only("nine packets and three timeouts, about 10 ms at 230400 baud; test_osdp_cp_retry_keeps_the_sqn runs one retry on the RTL")
def test_osdp_cp_retries_once_then_reports_failure(backend):
    """A missing reply: the same packet again, SQN included. A reply with a
    bad CRC: the same. Two missing: 0xC000 | code, and the next packet
    restarts the SQN at 0."""
    rig = CpRig(backend)
    rig.run_commands(2)                             # polls SQN 0, 1
    rig.pd.silent = 1
    rig.run_commands(4)
    rig.pd.corrupt = 1
    rig.run_commands(6)
    rig.pd.silent = 2
    rig.run_commands(9)
    packets = rig.check_packets()
    assert packets[2] == packets[3] and packets[4] == packets[5]
    assert packets[6] == packets[7]
    assert sqns(packets)[:9] == [0, 1, 2, 2, 3, 3, 1, 1, 0]
    assert rig.reports(1) == [0xC000 | osdp.POLL]
    rig.loom.halt([2])


@model_only("9600 baud is 4734 clocks a bit; the 230400 scenarios prove the same code")
def test_osdp_cp_at_9600_baud(backend):
    """The default rate: an osdp_ID and its PDID, bit times checked."""
    rig = CpRig(backend, rate=SLOW)
    rig.loom.push(2, [(osdp.ID << 8) | 1, 0x00])
    rig.run_commands(1)
    packets = rig.check_packets()
    assert packets == [osdp.build(ADDR, 0, osdp.ID, [0])]
    assert rig.reports(14) == [13, osdp.PDID] + PDID
    rig.loom.halt([2])


# ---------------------------------------------------------------------- PD
# osdp_pd.loom's data (header).
PD_PB = 0x0C3
PD_ADDR, PD_ICT, PD_TX, PD_RX, PD_IDB = 0, 1, 2, 19, 41


def pd_data(rate, addr=ADDR):
    d = {PD_PB + PD_ADDR: addr, PD_PB + PD_ICT: rate.ticks(3 * rate.char)}
    tx = PD_PB + PD_TX
    d.update({tx: osdp.SOM, tx + 1: addr | osdp.REPLY_BIT, tx + 3: 0})
    idb = [osdp.SOM, addr | osdp.REPLY_BIT, 20, 0, 0, osdp.PDID] + PDID + [0, 0]
    d.update({PD_PB + PD_IDB + i: v for i, v in enumerate(idb)})
    return d


def pd_reference():
    """ReferencePD with the subset osdp_pd.loom's header states."""
    return ReferencePD(ADDR, PDID, length_naks=False, broadcast=False, checksum=False,
                       scb_nak=False)


class PdRig:
    """The PD on thread 0, a model CP (``UartTx``) on IN0, a decoder on OUT0
    with DE on OUT1, and the reference PD beside it."""

    def __init__(self, backend, rate=FAST):
        self.rate = rate
        self.bench = bench_for(backend)
        self.cp = self.bench.add(UartTx("IN0", rate.bit))
        self.mon = self.bench.add(UartRx("OUT0", rate.bit, de="OUT1"))
        self.ref = pd_reference()
        self.loom = boot(backend, self.bench, rate, {0: program(PD_SRC)}, pd_data(rate))
        self.pending = []
        self.bench.step(int(2 * rate.char))

    def queue_card(self, bits, card):
        """The host side of the card queue (header), pushed with the next
        command, and the reference's."""
        self.pending = [bits] + list(card)
        self.ref.cards.append(osdp.raw_data(bits, card))

    def command(self, packet, expect="reference", mark=True):
        """Send ``packet`` (after a mark byte) and check the reply, byte for
        byte and in time. Returns the reply (None for silence)."""
        r = self.rate
        if expect == "reference":
            expect = self.ref.handle(packet)
        since = self.bench.cycle
        self.cp.send(([osdp.MARK] if mark else []) + list(packet))
        if self.pending:            # a card: more words than INQ holds, so the
            self.loom.push(0, self.pending)     # host pushes as the PD pops
            self.pending = []
        end = self.cp.free_at
        tail = (len(expect) if expect else 0) * r.char + 6 * r.char
        self.bench.step(max(0, int(end + tail - self.bench.cycle)))
        got = [p for p in self.mon.packets(since)]
        if expect is None:
            assert got == [], [[c.value for c in p] for p in got]
            return None
        (reply,) = got
        assert [c.value for c in reply] == expect, ([c.value for c in reply], expect)
        self.check_timing(reply, end)
        return expect

    def check_timing(self, reply, command_end):
        """Back to back, edges on time; DE two idle characters after the
        command, one bit before the start bit, off at the last stop bit's
        end; the reply inside the typical 3 ms REPLY_DELAY."""
        r = self.rate
        assert self.mon.edge_errors(reply, r.edge_tol) == []
        rise, fall = self.mon.de_window(reply)
        assert rise - command_end >= osdp.TURNAROUND_CHARS * r.char - r.edge_tol, rise - command_end
        assert r.de_lead_ok(reply[0].start - rise), (rise, reply[0].start)
        assert abs(fall - reply[-1].end) <= r.edge_tol, (fall, reply[-1].end)
        assert reply[0].start - command_end <= osdp.REPLY_TYPICAL_MS * 1e-3 * CLOCK


VECTOR_ID = [0x53, 0x65, 0x09, 0x00, 0x04, 0x61, 0x00, 0xD9, 0x7A]   # test-cp-phy.c:159
VECTOR_POLL_CRC = [0x53, 0x65, 0x08, 0x00, 0x04, 0x60, 0x60, 0x90]   # :930
VECTOR_POLL_SUM = [0x53, 0x65, 0x07, 0x00, 0x00, 0x60, 0xE1]         # checksum mode


def test_osdp_crc_catalogue_and_libosdp_vectors():
    """CRC-16/SPI-FUJITSU's check value, and the model building LibOSDP's
    test packets byte for byte (no backend: the model only)."""
    assert osdp.crc16(b"123456789") == osdp.CRC_CHECK == 0xE5CC
    assert osdp.build(0x65, 0, osdp.ID, [0]) == VECTOR_ID
    assert osdp.build(0x65, 0, osdp.POLL) == VECTOR_POLL_CRC
    assert osdp.build(0x65, 0, osdp.POLL, use_crc=False) == VECTOR_POLL_SUM
    assert osdp.build(0x65, 1, osdp.ACK, use_crc=False, reply=True) == [0x53, 0xE5, 0x07, 0x00,
                                                                          0x01, 0x40, 0x80]


@model_only("four exchanges with a 20-byte reply; test_osdp_pd_vector_crc_and_repeat runs the vector and the card on the RTL")
def test_osdp_pd_answers_id_poll_card_led(backend):
    """LibOSDP's osdp_ID vector (SQN 0) gets the PDID; a POLL gets ACK, a
    POLL with a card queued gets osdp_RAW; an LED record gets ACK."""
    rig = PdRig(backend)
    assert rig.command(VECTOR_ID)[5] == osdp.PDID
    assert rig.command(osdp.build(ADDR, 1, osdp.POLL))[5] == osdp.ACK
    rig.queue_card(26, [0x12, 0x34, 0x56, 0x40])
    assert rig.command(osdp.build(ADDR, 2, osdp.POLL))[5] == osdp.RAW
    assert rig.command(osdp.build(ADDR, 3, osdp.LED, LED_REC))[5] == osdp.ACK
    rig.loom.halt([0])
    assert rig.loom.read_imem(PD_PB + PD_RX + 6, 14) == LED_REC      # header: left there


@model_only("ten packets, about 9 ms at 230400 baud; test_osdp_pd_vector_crc_and_repeat runs the bad CRC and the repeat on the RTL")
def test_osdp_pd_checks_crc_repeats_and_naks(backend):
    """A bad CRC, another address, checksum mode: silence. A repeated SQN:
    the last reply again (the card is not read twice). An unknown command:
    NAK 3. An SQN out of turn: NAK 4, then only SQN 0."""
    rig = PdRig(backend)
    assert rig.command(osdp.build(ADDR, 0, osdp.POLL))[5] == osdp.ACK
    rig.command(osdp.bad_crc(osdp.build(ADDR, 1, osdp.POLL)), expect=None)
    rig.command(osdp.build(ADDR + 1, 1, osdp.POLL), expect=None)
    rig.command(osdp.build(ADDR, 1, osdp.POLL, use_crc=False), expect=None)
    rig.queue_card(26, [0xA5, 0x5A, 0xC3, 0x00])
    first = rig.command(osdp.build(ADDR, 1, osdp.POLL))
    assert first[5] == osdp.RAW
    assert rig.command(osdp.build(ADDR, 1, osdp.POLL)) == first
    assert rig.command(osdp.build(ADDR, 2, osdp.CAP, [0]))[5:7] == [osdp.NAK, osdp.NAK_CMD_UNKNOWN]
    assert rig.command(osdp.build(ADDR, 1, osdp.POLL))[5:7] == [osdp.NAK, osdp.NAK_SEQ_NUM]
    assert rig.command(osdp.build(ADDR, 1, osdp.POLL))[5:7] == [osdp.NAK, osdp.NAK_SEQ_NUM]
    assert rig.command(osdp.build(ADDR, 0, osdp.POLL))[5] == osdp.ACK
    rig.loom.halt([0])


@model_only("9600 baud is 4734 clocks a bit; the 230400 scenarios prove the same code")
def test_osdp_pd_at_9600_baud(backend):
    """The default rate: LibOSDP's osdp_ID vector and the PDID."""
    rig = PdRig(backend, rate=SLOW)
    assert rig.command(VECTOR_ID)[5] == osdp.PDID
    rig.loom.halt([0])


# ---------------------------------------------------------------- together
def test_osdp_cp_and_pd_on_one_bus(backend):
    """The CP (thread 2) and the PD (thread 0) on one RS-485 bus: the host
    asks the CP for the PD's ID and queues a card at the PD; the CP reports
    the PDID and the card read, the polls' ACKs stay unreported, and no
    two drivers are ever on the bus together."""
    rate = FAST
    bench = bench_for(backend)
    bus = bench.add(Rs485Bus([("OUT0", "OUT1"), ("OUT2", "OUT3")], ["IN0", "IN1"]))
    mon = bench.add(UartRx(bit=rate.bit, bus=bus))
    data = cp_data(rate)
    data.update(pd_data(rate))
    loom = boot(backend, bench, rate, {0: program(PD_SRC), 2: program(CP_SRC)}, data)
    card = [0x0F, 0xF0, 0x3C]                    # 24 bits: four words, INQ holds them
    loom.push(2, [(osdp.ID << 8) | 1, 0x00])
    loom.push(0, [24] + card)
    want = [13, osdp.PDID] + PDID + [8, osdp.RAW] + osdp.raw_data(24, card)
    got = []
    ok = bench.run_until(lambda: len(got) >= len(want) or bool(got.extend(loom.pop_available(2))),
                         int(200 * rate.char), every=int(rate.char))
    assert ok, got
    assert sorted(split_reports(got[:len(want)])) == sorted(split_reports(want))
    packets = [[c.value for c in p] for p in mon.packets()]
    assert all(osdp.check_ok(p) for p in packets)
    cmds = [p for p in packets if not p[1] & osdp.REPLY_BIT]
    reps = [p for p in packets if p[1] & osdp.REPLY_BIT]
    assert [p[4] & 3 for p in cmds] == [p[4] & 3 for p in reps][:len(cmds)]
    assert bus.contentions == []
    loom.halt([0, 2])


def split_reports(words):
    """CP report words into reports (header: k, then k words; or one word
    with bit 15 set)."""
    out, i = [], 0
    while i < len(words):
        if words[i] & 0x8000:
            out.append([words[i]])
            i += 1
        else:
            out.append(words[i:i + 1 + words[i]])
            i += 1 + words[i]
    return out


# ------------------------------------------------------- the RTL scenarios
def test_osdp_cp_retry_keeps_the_sqn(backend):
    """A poll answered, then a missing reply: the same packet again, SQN
    included, answered; timing and turnaround checked on every packet."""
    rig = CpRig(backend)
    rig.run_commands(1)
    rig.pd.silent = 1
    rig.run_commands(3)
    packets = rig.check_packets()
    assert sqns(packets)[:3] == [0, 1, 1] and packets[1] == packets[2]
    assert packets[0] == osdp.build(ADDR, 0, osdp.POLL)
    assert rig.loom.pop_available(2) == [] and rig.got == []    # ACKs to polls
    rig.loom.halt([2])


def test_osdp_pd_vector_crc_and_repeat(backend):
    """LibOSDP's osdp_ID vector gets the PDID; a bad CRC gets silence; a
    POLL with a card queued gets osdp_RAW, and the same SQN again gets the
    same reply; each reply in time, DE turnaround measured."""
    rig = PdRig(backend)
    assert rig.command(VECTOR_ID)[5] == osdp.PDID
    rig.command(osdp.bad_crc(osdp.build(ADDR, 1, osdp.POLL)), expect=None)
    rig.queue_card(26, [0x12, 0x34, 0x56, 0x40])
    first = rig.command(osdp.build(ADDR, 1, osdp.POLL))
    assert first == osdp.build(ADDR, 1, osdp.RAW, osdp.raw_data(26, [0x12, 0x34, 0x56, 0x40]),
                               reply=True)
    assert rig.command(osdp.build(ADDR, 1, osdp.POLL)) == first
    rig.loom.halt([0])
