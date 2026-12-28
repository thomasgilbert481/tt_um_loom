"""L3-DNP3 on the model and the RTL: firmware/dnp3_master.loom and
firmware/dnp3_outstation.loom (the DNP3 serial data link layer).

The master (thread 0: RX = IN0, TX = OUT0) talks to
``tools.protomodels.dnp3``'s ``Dnp3Peer`` acting as an outstation with the
secondary rules of opendnp3; the outstation (thread 2: RX = IN1, TX = OUT1)
is driven by a ``Dnp3Peer`` that sends frames and decodes the answers; the
two programs then run together on threads 0 and 2, their pins crossed by
two board ``Wire`` models.

Expected values come from the sources the model cites (the opendnp3 unit
test frames, the RevEng CRC-16/DNP check value and residue, the header and
block layout, the secondary FCB rules) and from the program headers
(settings, report words, the time-out unit), never from what the model or
the RTL did. Addresses are those of opendnp3's test frames: master 1024,
outstation 1, so the frames the master sends are checked byte for byte
against the published ones.

Clocks: every scenario runs at the signed-off 45.45 MHz (22 ns). The RTL
scenarios use a scaled bit time of 256 clocks (a tick of 32 clocks, the
shortest the programs are proved for: 177.5 kbaud), because 19200 baud is
2367 clocks a bit and a frame would cost the RTL minutes; one model scenario
runs 19200 baud itself, with every bit edge checked.
"""

from tools.loomasm import assemble_text
from tools.loomisa import REPO, load
from tools.protomodels import dnp3
from tools.protomodels.dnp3 import (ACK, LINK_STATUS, NACK, EXAMPLES, Dnp3Peer,
                                    control, encode_frame, hexbytes, parse)
from tools.protomodels.df1 import Wire
from tools.protomodels.uart import UartRx
from tools.tests.fw_backend import model_only

ISA = load()
MASTER = REPO / "firmware" / "dnp3_master.loom"
OUTST = REPO / "firmware" / "dnp3_outstation.loom"
IMEM = 512
OVS = 8                             # ticks a bit (headers)
CHUNK = 64                          # ticks in one time-out unit (headers)
CLOCK_HZ = 45.45e6                  # the signed-off clock
MADDR, OADDR = 1024, 1              # opendnp3's test frames
REP_ANS, REP_NONE = 0xC000, 0xD000  # the master's reports (header)
DATA_WORDS = 56                     # each header's B region

# The 15 user data bytes of opendnp3's confirmed user data example.
UDATA15 = hexbytes(EXAMPLES["confirmed_fcb1"])[10:25]


class Rate:
    """A bit rate: TICK_INT/TICK_FRAC for eight ticks a bit."""

    def __init__(self, bit_clocks):
        tick = bit_clocks / OVS
        self.tick_int = int(tick)
        self.tick_frac = int(round((tick - self.tick_int) * 256))
        self.tick = self.tick_int + self.tick_frac / 256
        self.bit = self.tick * OVS
        # Edges land on the 4-clock slot grid, 0 to 7 clocks after their
        # tick (SEMANTICS 2: a SETP one slot after its WAITD), and a
        # fractional tick rounds: 7 clocks and 1 % of a bit.
        self.edge_tol = 7 + 0.01 * self.bit


FAST = Rate(256)                            # the RTL test rate
B19200 = Rate(CLOCK_HZ / 19200)             # 2367.19 clocks a bit


def bench_for(backend):
    """The FIFOs, the bit engine, LD/ST and the 512-word memory on the
    model; the RTL has all of them and ``RtlBench`` takes neither keyword."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "BE", "BEENC", "DMEM"),
                             imem_words=IMEM)
    return backend.bench()


def program(path, thread, rx, tx, pins0):
    """A program moved to ``thread`` and other pins by changing only its
    ``.thread`` and ``.pins`` lines."""
    text = path.read_text(encoding="utf-8")
    first = ".thread %d" % (0 if path == MASTER else 2)
    assert text.count(first) == 1 and text.count(pins0) == 1
    text = text.replace(first, ".thread %d" % thread)
    text = text.replace(pins0, ".pins   RX = %s, TX = %s" % (rx, tx))
    prog = assemble_text(text, path.name, isa=ISA, imem_words=IMEM, strict=True)
    assert prog.diagnostics == []
    return prog


def master(thread=0, rx="IN0", tx="OUT0"):
    return program(MASTER, thread, rx, tx, ".pins   RX = IN0, TX = OUT0")


def outstation(thread=2, rx="IN1", tx="OUT1"):
    return program(OUTST, thread, rx, tx, ".pins   RX = IN1, TX = OUT1")


def master_settings(prog, tout=4, retry=2):
    b = prog.symbols["data"]
    return {b + 0: MADDR, b + 1: OADDR, b + 2: tout, b + 3: retry}


def outstation_settings(prog, tout=4):
    b = prog.symbols["data"]
    return {b + 0: OADDR, b + 1: tout}


def boot(backend, bench, rate, progs):
    """Load ``{thread: (program, settings)}`` as one image, set each
    thread's tick to an eighth of a bit, run them."""
    words = {}
    for prog, data in progs.values():
        assert not set(words) & set(prog.words), "the programs overlap"
        words.update(prog.words)
        assert not set(words) & set(data), "data on code"
        words.update(data)
        assert max(data) < prog.symbols["data"] + DATA_WORDS
    loom = backend.loom(bench, isa=ISA)
    loom.load(words)
    for t in progs:
        loom.write_csr(t, "TICK_INT", rate.tick_int)
        loom.write_csr(t, "TICK_FRAC", rate.tick_frac)
    loom.run(sorted(progs))
    return loom


def check_edges(rx, rate):
    """Every character the chip sent: 8N1, every edge on the bit grid of
    its start edge, no framing error."""
    assert rx.errors == []
    for frame in rx.frames:
        for k, off in rx.edge_offsets(frame):
            assert abs(off) <= rate.edge_tol, (frame.start, k, off)


class MasterRig:
    """The master on thread 0 and a model outstation on IN0/OUT0."""

    def __init__(self, backend, rate=FAST, answers=None, **cfg):
        self.rate = rate
        self.bench = bench_for(backend)
        self.peer = self.bench.add(Dnp3Peer("IN0", "OUT0", rate.bit,
                                            outstation=OADDR, answers=answers))
        self.prog = master()
        self.loom = boot(backend, self.bench, rate,
                         {0: (self.prog, master_settings(self.prog, **cfg))})
        self.bench.step(int(4 * rate.bit))

    def request(self, function):
        self.loom.push(0, [function])

    def data(self, msg):
        self.loom.push(0, [0x8000 | len(msg)] + list(msg))

    def pop(self, count=1):
        return self.loom.pop(0, count, max_polls=20000)


def test_dnp3_crc_and_frames_from_the_sources():
    """CRC-16/DNP against the RevEng check value and residue; the model
    builds opendnp3's published test frames byte for byte."""
    assert dnp3.crc16_dnp(b"123456789") == dnp3.CHECK == 0xEA82
    blk = UDATA15
    reg = dnp3.serial_register(blk + dnp3.crc_bytes(blk))
    assert dnp3._reflect16(reg) == dnp3.RESIDUE == 0x66C5
    assert encode_frame(control(0, dir=1, prm=1), OADDR, MADDR) == hexbytes(EXAMPLES["reset"])
    # opendnp3's REQUEST LINK STATUS example has DIR 0 (CONTROL 0x49).
    assert (encode_frame(control(9, dir=0, prm=1), OADDR, MADDR)
            == hexbytes(EXAMPLES["request_status"]))
    assert encode_frame(control(ACK), MADDR, OADDR) == hexbytes(EXAMPLES["ack_outstation"])
    assert (encode_frame(control(ACK, fcv=1), MADDR, OADDR)
            == hexbytes(EXAMPLES["ack_outstation_dfc"]))
    conf = hexbytes(EXAMPLES["confirmed_fcb1"])
    assert encode_frame(control(3, dir=1, prm=1, fcb=1, fcv=1), OADDR, MADDR, UDATA15) == conf
    assert conf[2] == 5 + 15                    # LENGTH counts no CRC
    bad = conf[:-1] + [conf[-1] ^ 1]
    assert parse(bad) == [("BADBLOCK", 0xF3, OADDR, MADDR)]
    two = encode_frame(0xF3, OADDR, MADDR, list(range(20)))
    assert len(two) == dnp3.frame_size(20) == 10 + 18 + 6


def sent_frames(peer):
    return [ev for ev in peer.frames() if ev[0] == "FRAME"]


def test_dnp3_master_status_reset_and_data(backend):
    """REQUEST LINK STATUS, RESET LINK STATES and CONFIRMED USER DATA go
    out byte for byte as opendnp3's test frames (master 1024, outstation
    1; its REQUEST LINK STATUS example has DIR 0, so that one is checked
    against the model's frame with DIR 1); the reports are LINK STATUS (0xC00B) and two ACKs (0xC000); the
    model outstation delivers the 15 bytes once."""
    rig = MasterRig(backend)
    rig.request(9)
    assert rig.pop() == [REP_ANS | LINK_STATUS]
    rig.request(0)
    assert rig.pop() == [REP_ANS | ACK]
    rig.data(UDATA15)
    assert rig.pop() == [REP_ANS | ACK]
    want = (encode_frame(0xC9, OADDR, MADDR) + hexbytes(EXAMPLES["reset"])
            + hexbytes(EXAMPLES["confirmed_fcb1"]))
    assert list(rig.peer.rx.data) == want
    assert rig.peer.delivered == [UDATA15]
    check_edges(rig.peer.rx, rig.rate)
    assert rig.loom.badop() == 0


def test_dnp3_master_link_status(backend):
    """The shortest exchange, the gate-level candidate: REQUEST LINK STATUS
    goes out (DIR 1, PRM 1, function 9, the header CRC) on the bit grid, and
    the model outstation's LINK STATUS is reported 0xC00B."""
    rig = MasterRig(backend)
    rig.request(9)
    assert rig.pop() == [REP_ANS | LINK_STATUS]
    assert list(rig.peer.rx.data) == encode_frame(0xC9, OADDR, MADDR)
    check_edges(rig.peer.rx, rig.rate)
    assert rig.loom.badop() == 0


def test_dnp3_master_repeats_a_frame_after_silence(backend):
    """The model outstation takes the frame but its ACK is lost (silence):
    after the time-out the master sends the same frame, same FCB; the
    outstation ACKs the repeat without delivering it again (opendnp3's
    rule), and the master reports the ACK."""
    rig = MasterRig(backend, answers=["rule", None])
    rig.request(0)
    assert rig.pop() == [REP_ANS | ACK]
    rig.data([0x11, 0x22, 0x33])
    assert rig.pop() == [REP_ANS | ACK]
    frames = sent_frames(rig.peer)
    assert len(frames) == 3 and frames[1] == frames[2]
    assert frames[1][1] == 0xF3                     # DIR PRM FCB FCV, function 3
    assert rig.peer.delivered == [[0x11, 0x22, 0x33]] and rig.peer.repeats == 1
    check_edges(rig.peer.rx, rig.rate)


@model_only("the same send path as the RTL scenarios; two blocks and a NACK are 60 k clocks more")
def test_dnp3_master_two_blocks_nack_and_fcb(backend):
    """20 user data bytes go out as a 16-byte block and a 4-byte block,
    each with its CRC; the FCB alternates 1, 0 over ACKed frames; a NACK
    is reported (0xC001) and leaves the FCB alone; with no answer at all
    the master gives up after its retries (0xD000)."""
    rig = MasterRig(backend, answers=["rule", "rule", "rule", NACK], retry=1)
    rig.request(0)
    assert rig.pop() == [REP_ANS | ACK]
    msg = list(range(0x40, 0x54))
    rig.data(msg)
    assert rig.pop() == [REP_ANS | ACK]
    rig.data([1, 2])
    assert rig.pop() == [REP_ANS | ACK]
    rig.data([3])
    assert rig.pop() == [REP_ANS | NACK]
    rig.data([4])
    assert rig.pop() == [REP_ANS | ACK]
    frames = sent_frames(rig.peer)
    assert [f[1] for f in frames] == [0xC0, 0xF3, 0xD3, 0xF3, 0xF3]
    assert frames[1][4] == msg
    raw = list(rig.peer.rx.data)
    assert raw[10:44] == encode_frame(0xF3, OADDR, MADDR, msg)
    rig.peer.sec = None                              # the outstation goes away
    rig.request(9)
    assert rig.pop() == [REP_NONE]
    assert [f[1] for f in sent_frames(rig.peer)][5:] == [0xC9, 0xC9]


@model_only("19200 baud is 2367 clocks a bit: about 400 k clocks")
def test_dnp3_master_at_19200_baud(backend):
    """The real rate at 45.45 MHz (TICK_INT 295, TICK_FRAC 230): a reset
    and the published confirmed user data frame, every edge the master
    sends on its 19200-baud grid."""
    rate = B19200
    assert (rate.tick_int, rate.tick_frac) == (295, 230)
    rig = MasterRig(backend, rate=rate)
    rig.request(0)
    assert rig.pop() == [REP_ANS | ACK]
    rig.data(UDATA15)
    assert rig.pop() == [REP_ANS | ACK]
    assert list(rig.peer.rx.data) == hexbytes(EXAMPLES["reset"]) + hexbytes(EXAMPLES["confirmed_fcb1"])
    check_edges(rig.peer.rx, rate)


class OutstationRig:
    """The outstation on thread 2 and a model master on IN1/OUT1 that sends
    the frames a test gives and decodes the answers."""

    def __init__(self, backend, rate=FAST):
        self.rate = rate
        self.bench = bench_for(backend)
        self.peer = self.bench.add(Dnp3Peer("IN1", "OUT1", rate.bit))
        self.prog = outstation()
        self.loom = boot(backend, self.bench, rate,
                         {2: (self.prog, outstation_settings(self.prog))})
        self.bench.step(int(4 * rate.bit))

    def send(self, frame, answers=1):
        """Send ``frame`` and run until ``answers`` more frames came back
        (or 30 bit times after it, when none is expected; an answer is
        100 bit times long)."""
        want = len(self.peer.frames()) + answers
        self.peer.send(frame, start=self.bench.cycle + 1)
        end = self.peer.free_at
        if answers:
            self.bench.run_until(lambda: len(self.peer.frames()) >= want,
                                 int(end - self.bench.cycle + 140 * self.rate.bit))
        else:
            self.bench.step(int(end - self.bench.cycle + 30 * self.rate.bit))
        assert len(self.peer.frames()) == want

    def pop(self, count=1):
        return self.loom.pop(2, count, max_polls=20000)


def req(func, data=(), fcb=0, fcv=0, dest=OADDR):
    return encode_frame(control(func, dir=1, prm=1, fcb=fcb, fcv=fcv), dest, MADDR, data)


def answer(func):
    return ("FRAME", control(func), MADDR, OADDR, [])


@model_only("7.19 ms on the RTL; the outstation's CRC check and its answers run on the RTL in the bad-block and two-thread scenarios")
def test_dnp3_outstation_status_reset_data_and_repeat(backend):
    """LINK STATUS for REQUEST LINK STATUS; ACK for RESET LINK STATES,
    byte for byte opendnp3's ACK example; the published CONFIRMED USER DATA
    frame (FCB 1) is ACKed and its 15 bytes reported (0x8000 | 15); the same
    frame again is a repeat: ACKed, reported 0xA000 only."""
    rig = OutstationRig(backend)
    rig.send(req(9))
    rig.send(hexbytes(EXAMPLES["reset"]))
    conf = hexbytes(EXAMPLES["confirmed_fcb1"])
    rig.send(conf)
    assert rig.pop(16) == [0x8000 | 15] + UDATA15
    rig.send(conf)
    assert rig.pop() == [0xA000]
    assert rig.peer.frames() == [answer(LINK_STATUS)] + [answer(ACK)] * 3
    ack = hexbytes(EXAMPLES["ack_outstation"])
    assert list(rig.peer.rx.data) == encode_frame(0x0B, MADDR, OADDR) + ack * 3
    check_edges(rig.peer.rx, rig.rate)
    assert rig.loom.badop() == 0


def test_dnp3_outstation_drops_a_bad_block_crc(backend):
    """After a reset, a 20-byte CONFIRMED USER DATA frame whose second
    block CRC is wrong gets no answer and is reported 0xE000; the same
    frame with good CRCs is then ACKed and delivered (the FCB expected is
    still 1)."""
    rig = OutstationRig(backend)
    rig.send(req(0))
    msg = list(range(0xA0, 0xB4))
    good = req(3, msg, fcb=1, fcv=1)
    bad = list(good)
    bad[-1] ^= 0x80
    rig.send(bad, answers=0)
    assert rig.pop() == [0xE000]
    rig.send(good)
    assert rig.pop(21) == [0x8000 | 20] + msg
    assert rig.peer.frames() == [answer(ACK)] * 2


@model_only("each rule is a short frame; together about 150 k clocks the RTL scenarios cover in kind")
def test_dnp3_outstation_rules(backend):
    """Before a reset CONFIRMED USER DATA and TEST LINK STATES are ignored;
    a frame for another address and a bad header CRC get nothing; TEST
    LINK STATES with the FCB expected is ACKed and toggles it; UNCONFIRMED
    USER DATA is reported 0x9000 | n without an answer; a frame longer
    than the 20-byte buffer is ignored."""
    rig = OutstationRig(backend)
    rig.send(req(3, [1, 2], fcb=1, fcv=1), answers=0)
    rig.send(req(2, fcb=1, fcv=1), answers=0)
    rig.send(req(0, dest=OADDR + 1), answers=0)
    head = req(0)
    head[8] ^= 1
    rig.send(head, answers=0)
    rig.send(req(0))
    rig.send(req(2, fcb=0, fcv=1), answers=0)       # not the FCB expected
    rig.send(req(2, fcb=1, fcv=1))                  # expected: ACK, toggle
    rig.send(req(3, [7], fcb=0, fcv=1))             # now 0 is expected
    assert rig.pop(2) == [0x8001, 7]
    rig.send(req(4, [5, 6]), answers=0)
    assert rig.pop(3) == [0x9002, 5, 6]
    rig.send(req(3, list(range(21)), fcb=1, fcv=1), answers=0)
    rig.send(req(3, [8], fcb=1, fcv=1))
    assert rig.pop(2) == [0x8001, 8]
    assert rig.peer.frames() == [answer(ACK)] * 4
    assert rig.loom.badop() == 0


def test_dnp3_master_and_outstation_on_two_threads(backend):
    """The master on thread 0 (IN0/OUT0) and the outstation on thread 2
    (IN1/OUT1), OUT0 wired to IN1 and OUT1 to IN0: LINK STATUS, a reset,
    then 20 user data bytes (two blocks) reach the outstation's host, and
    the master reports each answer; a tap checks every frame the master
    sent and its bit edges."""
    bench = bench_for(backend)
    bench.add(Wire("OUT0", "IN1"))
    bench.add(Wire("OUT1", "IN0"))
    tap = bench.add(UartRx("OUT0", FAST.bit))
    back = bench.add(UartRx("OUT1", FAST.bit))
    m, o = master(), outstation()
    assert max(m.words) < m.symbols["data"] and m.symbols["data"] + DATA_WORDS <= 0x100
    assert min(o.words) >= 0x100 and o.symbols["data"] + 44 <= 0x200
    loom = boot(backend, bench, FAST, {0: (m, master_settings(m)),
                                       2: (o, outstation_settings(o))})
    bench.step(int(4 * FAST.bit))
    loom.push(0, [9])
    assert loom.pop(0, 1, max_polls=20000) == [REP_ANS | LINK_STATUS]
    loom.push(0, [0])
    assert loom.pop(0, 1, max_polls=20000) == [REP_ANS | ACK]
    msg = list(range(0x30, 0x44))
    loom.push(0, [0x8000 | len(msg)] + msg)
    assert loom.pop(2, 21, max_polls=20000) == [0x8000 | 20] + msg
    assert loom.pop(0, 1, max_polls=20000) == [REP_ANS | ACK]
    assert list(tap.data) == (req(9) + req(0) + req(3, msg, fcb=1, fcv=1))
    assert list(back.data) == encode_frame(0x0B, MADDR, OADDR) + hexbytes(EXAMPLES["ack_outstation"]) * 2
    check_edges(tap, FAST)
    check_edges(back, FAST)
    assert loom.badop() == 0


@model_only("19200 baud is 2367 clocks a bit: about 300 k clocks")
def test_dnp3_outstation_at_19200_baud(backend):
    """The real rate: opendnp3's reset and confirmed user data frames at
    19200 baud are ACKed (its ACK example byte for byte) and the data
    reported; every edge the outstation sends on its 19200-baud grid."""
    rig = OutstationRig(backend, rate=B19200)
    rig.send(hexbytes(EXAMPLES["reset"]))
    rig.send(hexbytes(EXAMPLES["confirmed_fcb1"]))
    assert rig.pop(16) == [0x8000 | 15] + UDATA15
    assert list(rig.peer.rx.data) == hexbytes(EXAMPLES["ack_outstation"]) * 2
    check_edges(rig.peer.rx, B19200)


@model_only("the RTL runs the same retry in test_dnp3_master_repeats_a_frame_after_silence")
def test_dnp3_master_time_out_from_the_header(backend):
    """No answer: the repeat's first start bit comes the set time-out (4
    units of 64 ticks, header) after the frame's last stop bit ends, plus
    at most the 9 ticks of SETD 1 and one bit and a few slots."""
    rig = MasterRig(backend, answers=["rule", None], tout=4)
    rig.request(0)
    assert rig.pop() == [REP_ANS | ACK]
    rig.data([1, 2, 3])
    assert rig.pop() == [REP_ANS | ACK]
    frames = rig.peer.rx.frames
    n = dnp3.frame_size(3)
    end = frames[10 + n - 1].start + 10 * FAST.bit
    gap = frames[10 + n].start - end
    timeout = 4 * CHUNK * FAST.tick
    assert timeout <= gap <= timeout + 9 * FAST.tick + 64, gap
