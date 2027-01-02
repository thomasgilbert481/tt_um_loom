"""L3-IEC101 on the model and the RTL: firmware/iec101_master.loom and
firmware/iec101_outstation.loom (the IEC 60870-5-101 link layer, frame
format FT 1.2, unbalanced mode).

The master (thread 0: RX = IN0, TX = OUT0) talks to
``tools.protomodels.iec101``'s ``Iec101Peer`` acting as an outstation with
the secondary rules of lib60870; the outstation (thread 2: RX = IN1, TX =
OUT1) is driven by an ``Iec101Peer`` that sends frames and decodes the
answers; the two programs then run together on threads 0 and 2, their pins
crossed by two board ``Wire`` models.

Expected values come from the sources the model cites (Beckhoff's
published telegrams, lib60870's secondary FCB rules, Wireshark's function
codes, the checksum rule) and from the program headers (settings, report
words, the time-out unit), never from what the model or the RTL did. The
link address is that of Beckhoff's telegrams, 12 (0x000C, two octets), so
frames are checked byte for byte against the published ones.

Clocks: every scenario runs at the signed-off 45.45 MHz (22 ns). The RTL
scenarios use a scaled bit time of 256 clocks (a tick of 32 clocks, the
shortest the programs are proved for: 177.5 kbaud), because 9600 baud is
4734 clocks a bit and one exchange would cost the RTL minutes; one model
scenario runs 9600 baud itself, with every bit edge checked.
"""

from tools.loomasm import assemble_text
from tools.loomisa import REPO, load
from tools.protomodels import iec101
from tools.protomodels.iec101 import (ACK, EXAMPLES, NACK_NO_DATA, STATUS_OF_LINK,
                                      USER_DATA, Iec101Peer, checksum, control,
                                      encode_fixed, encode_var, hexbytes, parse)
from tools.protomodels.df1 import Wire
from tools.tests.fw_backend import model_only

ISA = load()
MASTER = REPO / "firmware" / "iec101_master.loom"
OUTST = REPO / "firmware" / "iec101_outstation.loom"
IMEM = 512
OVS = 8                             # ticks a bit (headers)
CHUNK = 64                          # ticks in one time-out unit (headers)
CLOCK_HZ = 45.45e6                  # the signed-off clock
LINK = 12                           # Beckhoff's telegrams: 0C 00
REP_SC, REP_FIXED, REP_VAR, REP_NONE = 0xB000, 0xC000, 0x8000, 0xD000   # master
MAXUD = 8                           # both headers

# The ASDU of Beckhoff's counter interrogation telegram (8 bytes) and of
# its integrated totals telegram (12 bytes).
ASDU8 = hexbytes(EXAMPLES["user_data_counter"])[7:-2]
ASDU12 = hexbytes(EXAMPLES["user_data_totals"])[7:-2]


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
B9600 = Rate(CLOCK_HZ / 9600)               # 4734.375 clocks a bit


def bench_for(backend):
    """The FIFOs, the bit engine, LD/ST and the 512-word memory on the
    model; the RTL has all of them and ``RtlBench`` takes neither keyword."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "BE", "DMEM"), imem_words=IMEM)
    return backend.bench()


def program(path, thread, rx, tx, pins0, thread0):
    """A program moved to ``thread`` and other pins by changing only its
    ``.thread`` and ``.pins`` lines."""
    text = path.read_text(encoding="utf-8")
    first = ".thread %d" % thread0
    assert text.count(first) == 1 and text.count(pins0) == 1
    text = text.replace(first, ".thread %d" % thread)
    text = text.replace(pins0, ".pins   RX = %s, TX = %s" % (rx, tx))
    prog = assemble_text(text, path.name, isa=ISA, imem_words=IMEM, strict=True)
    assert prog.diagnostics == []
    return prog


def master(thread=0, rx="IN0", tx="OUT0"):
    return program(MASTER, thread, rx, tx, ".pins   RX = IN0, TX = OUT0", 0)


def outstation(thread=2, rx="IN1", tx="OUT1"):
    return program(OUTST, thread, rx, tx, ".pins   RX = IN1, TX = OUT1", 2)


def master_settings(prog, tout=8, retry=2):
    b = prog.symbols["data"]
    return {b + 0: LINK, b + 1: tout, b + 2: retry}


def outstation_settings(prog, tout=4):
    b = prog.symbols["data"]
    return {b + 0: LINK, b + 1: tout}


def boot(backend, bench, rate, progs):
    """Load ``{thread: (program, settings)}`` as one image, set each
    thread's tick to an eighth of a bit, run them."""
    words = {}
    for prog, data in progs.values():
        assert not set(words) & set(prog.words), "the programs overlap"
        words.update(prog.words)
        assert not set(words) & set(data), "data on code"
        words.update(data)
    loom = backend.loom(bench, isa=ISA)
    loom.load(words)
    for t in progs:
        loom.write_csr(t, "TICK_INT", rate.tick_int)
        loom.write_csr(t, "TICK_FRAC", rate.tick_frac)
    loom.run(sorted(progs))
    return loom


def check_edges(peer, rate):
    """Every character the chip sent: 8E1 (parity and stop bit right),
    every edge on the bit grid of its start edge."""
    assert peer.bad_chars == 0
    assert peer.rx.errors == []
    for frame in peer.rx.frames:
        for k, off in peer.rx.edge_offsets(frame):
            assert abs(off) <= rate.edge_tol, (frame.start, k, off)


def check_idle(peer, rate):
    """Each frame the chip sent starts at least 33 bit times after the
    stop bit of the peer's last character before it."""
    sends = [s for s, _, _ in peer.tx.frames_sent]
    prev = None
    for f in peer.rx.frames:
        if prev is None or f.start - prev > 2 * 11 * rate.bit:
            before = [s for s in sends if s < f.start]
            if before:
                assert f.start - (max(before) + 11 * rate.bit) >= 33 * rate.bit, f.start
        prev = f.start


def sent(peer):
    """The good frames the chip sent, as the model parser decoded them."""
    return [ev for ev in peer.frames() if ev[0] != "ERR"]


class MasterRig:
    """The master on thread 0 and a model outstation on IN0/OUT0."""

    def __init__(self, backend, rate=FAST, answers=None, queue=(), **cfg):
        self.rate = rate
        self.bench = bench_for(backend)
        self.peer = self.bench.add(Iec101Peer("IN0", "OUT0", rate.bit,
                                              outstation=LINK, answers=answers))
        self.peer.sec.queue = [list(q) for q in queue]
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


def test_iec101_checksum_and_frames_from_the_sources():
    """The model builds and parses Beckhoff's four telegrams byte for byte
    (link address 12, two octets), their checksums are the sum of C, A and
    the user data, and a damaged frame is refused at the right byte."""
    rs = hexbytes(EXAMPLES["request_status"])
    assert encode_fixed(control(9, prm=1), LINK) == rs
    assert rs[4] == checksum(rs[1:4]) == 0x55
    assert encode_fixed(control(STATUS_OF_LINK), LINK) == hexbytes(EXAMPLES["status_of_link"])
    for key, asdu in (("user_data_counter", ASDU8), ("user_data_totals", ASDU12)):
        frame = hexbytes(EXAMPLES[key])
        assert encode_var(control(USER_DATA), LINK, asdu) == frame
        assert frame[1] == frame[2] == 3 + len(asdu)     # L counts C, A, data
        assert parse(frame) == [("VAR", 0x08, LINK, asdu)]
    frame = hexbytes(EXAMPLES["user_data_counter"])
    assert parse(frame[:-2] + [frame[-2] ^ 1, 0x16]) == [("ERR", "CHECKSUM")]
    assert parse(frame[:2] + [frame[2] + 1] + frame[3:]) == [("ERR", "LENGTH")]
    assert parse(frame[:-1] + [0x17]) == [("ERR", "STOP")]
    assert parse([0xE5, 0xA2]) == [("SC", 0xE5), ("SC", 0xA2)]
    assert iec101.char9(0x01) == 0x101 and iec101.char9(0x03) == 0x003


@model_only("passed on the RTL on 2027-01-02 (6.81 ms simulated); kept off the "
            "CI RTL set for time: the together scenario runs the master's "
            "requests, FCB and reports on the RTL")
def test_iec101_master_requests(backend):
    """REQUEST STATUS OF LINK goes out as Beckhoff's telegram (10 49 0C 00
    55 16); RESET OF REMOTE LINK, USER DATA with the 8-byte ASDU of
    Beckhoff's counter telegram and FCB 1 (C 0x73), and REQUEST CLASS 2 DATA
    with FCB 0 (C 0x5B) follow; the reports are STATUS OF LINK (0xC00B),
    ACK (0xC000), ACK, and the model outstation's user data (0x8000 | 8 << 8
    | 0x08, then the 8 bytes). Every character is 8E1 on the bit grid, and
    each request's first start bit follows the last answer's stop bit by at
    least 33 bit times."""
    rig = MasterRig(backend, queue=[ASDU8[::-1]])
    rig.request(9)
    assert rig.pop() == [REP_FIXED | STATUS_OF_LINK]
    rig.request(0)
    assert rig.pop() == [REP_FIXED | ACK]
    rig.data(ASDU8)
    assert rig.pop() == [REP_FIXED | ACK]
    rig.request(11)
    assert rig.pop(9) == [REP_VAR | 8 << 8 | USER_DATA] + ASDU8[::-1]
    want = [encode_fixed(0x49, LINK), encode_fixed(0x40, LINK),
            encode_var(0x73, LINK, ASDU8), encode_fixed(0x5B, LINK)]
    assert want[0] == hexbytes(EXAMPLES["request_status"])
    assert [f.value & 0xFF for f in rig.peer.rx.frames] == sum(want, [])
    assert rig.peer.delivered == [ASDU8] and rig.peer.repeats == 0
    check_edges(rig.peer, rig.rate)
    starts = [f.start for f in rig.peer.rx.frames]
    firsts = [starts[6], starts[12], starts[12 + 17]]
    ends = [s + 11 * rig.rate.bit for s, _, _ in rig.peer.tx.frames_sent]
    for t in firsts:
        last_end = max(e for e in ends if e < t)
        assert t - last_end >= 33 * rig.rate.bit, (t, last_end)


@model_only("two time-outs of line time (about 2 ms simulated); the frames "
            "and the FCB are RTL-checked in test_iec101_master_requests")
def test_iec101_master_time_out_and_repeat(backend):
    """A REQUEST CLASS 1 DATA with no answer reports 0xD000 after the
    time-out (8 units of 64 ticks); sent again by the host, it goes out
    with the same FCB (C 0x7A, the FCB unchanged), so the model outstation,
    which took the first, answers it with its last reply (lib60870's repeat
    rule: NACK no data, 0xC009). The next request has the FCB toggled
    (0x5A)."""
    rig = MasterRig(backend, answers=[None, "rule"])
    rig.request(10)
    assert rig.pop() == [REP_NONE]
    rig.request(10)
    assert rig.pop() == [REP_FIXED | NACK_NO_DATA]
    assert sent(rig.peer) == [("FIXED", 0x7A, LINK), ("FIXED", 0x7A, LINK)]
    assert rig.peer.repeats == 1
    assert rig.peer.sent_replies == [encode_fixed(NACK_NO_DATA, LINK)]
    rig.request(10)
    assert rig.pop() == [REP_FIXED | NACK_NO_DATA]
    assert sent(rig.peer)[2] == ("FIXED", 0x5A, LINK)
    check_edges(rig.peer, rig.rate)


@model_only("spoilt answers: about 3 ms simulated; the parser is the same "
            "code the RTL scenarios run")
def test_iec101_master_refuses_spoilt_answers(backend):
    """Answers with a bad checksum, a bad end byte, differing lengths,
    user data over the 8-byte buffer, another link address, PRM 1, a
    character with the wrong parity bit, or the single character 0xA2 are
    not reported: each gives 0xD000, and the FCB stays, so the good answer
    to the request sent again is reported; 0xE5 is reported as 0xB0E5."""
    good = encode_var(control(USER_DATA, acd=1), LINK, ASDU8)
    bad_cs = good[:-2] + [good[-2] ^ 0x40, 0x16]
    bad_end = good[:-1] + [0x17]
    bad_len = good[:2] + [good[2] + 1] + good[3:]
    too_long = encode_var(control(USER_DATA), LINK, ASDU12)
    other = encode_fixed(control(ACK), LINK + 1)
    prm = encode_fixed(control(ACK, prm=1), LINK)
    spoilt = [bad_cs, bad_end, bad_len, too_long, other, prm, [0xA2]]
    rig = MasterRig(backend, answers=spoilt + [good])
    for _ in spoilt:
        rig.request(11)
        assert rig.pop() == [REP_NONE]
    rig.request(11)
    assert rig.pop(9) == [REP_VAR | 8 << 8 | 0x28] + ASDU8
    assert sent(rig.peer) == [("FIXED", 0x7B, LINK)] * (len(spoilt) + 1)
    rig.peer.answers = [[0xE5]]
    rig.request(9)
    assert rig.pop() == [REP_SC | 0xE5]
    # a character with the wrong parity bit in an answer
    rig.peer.answers = [None]
    rig.request(9)
    rig.bench.step(int((33 + 66 + 20) * rig.rate.bit))
    rig.peer.send(encode_fixed(control(STATUS_OF_LINK), LINK), bad=[2])
    assert rig.pop() == [REP_NONE]
    check_edges(rig.peer, rig.rate)


@model_only("9600 baud is 4734 clocks a bit: seconds of RTL time")
def test_iec101_master_at_9600_baud(backend):
    """At 9600 baud (TICK_INT 591, TICK_FRAC 204): REQUEST STATUS OF LINK
    as Beckhoff's telegram and its answer, every edge on the bit grid."""
    assert (B9600.tick_int, B9600.tick_frac) == (591, 204)
    rig = MasterRig(backend, rate=B9600)
    rig.request(9)
    assert rig.pop() == [REP_FIXED | STATUS_OF_LINK]
    assert [f.value & 0xFF for f in rig.peer.rx.frames] == hexbytes(EXAMPLES["request_status"])
    check_edges(rig.peer, rig.rate)


# ------------------------------------------------------------ the outstation
REP_UD, REP_UD4, REP_REPEAT = 0x8000, 0x9000, 0xA000   # the outstation's reports


class OutstationRig:
    """The outstation on thread 2 and a model primary on IN1/OUT1: the test
    gives it frames, :meth:`exchange` sends one after the line has been
    idle 33 bit times since the last character and waits for the reply."""

    def __init__(self, backend, rate=FAST, **cfg):
        self.rate = rate
        self.bench = bench_for(backend)
        self.peer = self.bench.add(Iec101Peer("IN1", "OUT1", rate.bit))
        self.prog = outstation()
        self.loom = boot(backend, self.bench, rate,
                         {2: (self.prog, outstation_settings(self.prog, **cfg))})
        self.bench.step(int(4 * rate.bit))

    def line_quiet_at(self):
        ends = [s + 11 * self.rate.bit for s, _, _ in self.peer.tx.frames_sent]
        ends += [f.start + 11 * self.rate.bit for f in self.peer.rx.frames]
        return int(max(ends, default=0) + 33 * self.rate.bit) + 1

    def exchange(self, frame, bad=(), reply=True, queue=None):
        """Send ``frame`` (and push ``queue``, an ASDU for the host queue,
        once the frame is on its way: the program takes it only for a
        class request); return the good frame the chip answered with, or
        None after 80 bit times of silence when ``reply`` is False."""
        start = max(self.line_quiet_at(), self.bench.cycle + 1)
        seen = len(sent(self.peer))
        self.peer.send(frame, start=start, bad=bad)
        if queue is not None:
            self.loom.push(2, [0x8000 | len(queue)] + list(queue))
        end = start + len(frame) * 11 * self.rate.bit
        limit = end + (80 if not reply else 33 + 20 * 11 + 40) * self.rate.bit
        while self.bench.cycle < limit:
            self.bench.step(int(self.rate.bit))
            if len(sent(self.peer)) > seen:
                return sent(self.peer)[seen]
        assert not reply, "no reply"
        return None

    def pop(self, count=1):
        return self.loom.pop(2, count, max_polls=20000)

    def reports(self):
        """Whatever is in OUTQ now."""
        ready = self.loom.fifo_status(2)["outq"]
        return self.loom.pop(2, ready) if ready else []


def chip_bytes(peer, first):
    """The bytes of the chip's characters from character ``first`` on."""
    return [f.value & 0xFF for f in peer.rx.frames[first:]]


def test_iec101_outstation_status(backend):
    """REQUEST STATUS OF LINK (Beckhoff's telegram 10 49 0C 00 55 16) is
    answered with Beckhoff's STATUS OF LINK telegram byte for byte (10 0B
    0C 00 17 16), every character 8E1 on the bit grid, at least 33 bit
    times after the request's last stop bit. The short scenario (about 1
    ms simulated) named for the gate-level run."""
    rig = OutstationRig(backend)
    assert rig.exchange(hexbytes(EXAMPLES["request_status"])) == ("FIXED", 0x0B, LINK)
    assert chip_bytes(rig.peer, 0) == hexbytes(EXAMPLES["status_of_link"])
    check_edges(rig.peer, rig.rate)
    check_idle(rig.peer, rig.rate)


def test_iec101_outstation_link_rules(backend):
    """USER DATA, CONFIRM EXPECTED with FCB 1 (the one expected at start) is
    ACKed and its 8 bytes reported (0x8008); the same frame again (a repeat)
    gets the same ACK and only 0xA000; REQUEST CLASS 2 DATA with FCB 0 and
    the counter interrogation ASDU queued is answered with Beckhoff's user
    data telegram byte for byte (68 0B 0B 68 08 0C 00 65 01 0A 0C 00 00 00
    05 95 16). Every character is 8E1 on the bit grid; every reply starts
    at least 33 bit times after the request's last stop bit."""
    rig = OutstationRig(backend)
    ud = encode_var(control(3, prm=1, fcb=1, fcv=1), LINK, ASDU8)
    assert rig.exchange(ud) == ("FIXED", ACK, LINK)
    assert rig.pop(9) == [REP_UD | 8] + ASDU8
    assert rig.exchange(ud) == ("FIXED", ACK, LINK)
    assert rig.pop() == [REP_REPEAT]
    n = len(rig.peer.rx.frames)
    assert rig.exchange(encode_fixed(control(11, prm=1, fcv=1), LINK), queue=ASDU8) == \
        ("VAR", USER_DATA, LINK, ASDU8)
    assert chip_bytes(rig.peer, n) == hexbytes(EXAMPLES["user_data_counter"])
    check_edges(rig.peer, rig.rate)
    check_idle(rig.peer, rig.rate)


@model_only("passed on the RTL on 2027-01-02; kept off the CI RTL set for "
            "time: the checks are the same code every RTL frame runs")
def test_iec101_outstation_refuses_bad_frames(backend):
    """A REQUEST STATUS OF LINK with a bad checksum, one with a character
    whose parity bit is wrong, and a variable frame whose two lengths
    differ get no reply and no report; the good request after them is
    answered (STATUS OF LINK)."""
    rig = OutstationRig(backend)
    rs = hexbytes(EXAMPLES["request_status"])
    assert rig.exchange(rs[:4] + [rs[4] ^ 0x01] + rs[5:], reply=False) is None
    assert rig.exchange(rs, bad=[2], reply=False) is None
    ud = encode_var(control(3, prm=1, fcb=1, fcv=1), LINK, ASDU8)
    assert rig.exchange(ud[:2] + [ud[2] + 1] + ud[3:], reply=False) is None
    assert rig.exchange(rs) == ("FIXED", STATUS_OF_LINK, LINK)
    assert rig.reports() == []
    check_edges(rig.peer, rig.rate)


@model_only("more of the rules, about 6 ms simulated; each path is a branch "
            "of the code the RTL scenarios run")
def test_iec101_outstation_more_rules(backend):
    """RESET OF REMOTE LINK is ACKed (10 00 0C 00 0C 16) and makes FCB 1
    the one expected again; a class request with nothing queued gets NACK 9;
    USER DATA, NO REPLY is reported (0x9000 | n) with no reply; a class
    request with FCV 0, a frame from a secondary (PRM 0), a frame for
    another address, a bad end byte and a frame longer than the 8-byte
    buffer get no reply; a repeat before any reply is ignored."""
    rig = OutstationRig(backend)
    c1 = lambda fcb: encode_fixed(control(10, prm=1, fcb=fcb, fcv=1), LINK)
    assert rig.exchange(c1(0), reply=False) is None            # no reply yet
    assert rig.exchange(c1(1)) == ("FIXED", NACK_NO_DATA, LINK)
    n = len(rig.peer.rx.frames)
    assert rig.exchange(encode_fixed(control(0, prm=1), LINK)) == ("FIXED", ACK, LINK)
    assert chip_bytes(rig.peer, n) == [0x10, 0x00, 0x0C, 0x00, 0x0C, 0x16]
    assert rig.exchange(c1(1)) == ("FIXED", NACK_NO_DATA, LINK)    # FCB 1 again
    assert rig.exchange(encode_var(control(4, prm=1), LINK, ASDU8[:5]), reply=False) is None
    assert rig.pop(6) == [REP_UD4 | 5] + ASDU8[:5]
    quiet = [encode_fixed(control(10, prm=1), LINK),                # FCV 0
             encode_fixed(control(9), LINK),                        # PRM 0
             encode_fixed(control(9, prm=1), LINK + 256),           # A high byte
             encode_fixed(control(9, prm=1), LINK)[:-1] + [0x17],   # end byte
             encode_var(control(3, prm=1, fcv=1), LINK, ASDU12)]    # 12 > 8
    for frame in quiet:
        assert rig.exchange(frame, reply=False) is None
    assert rig.reports() == []
    assert rig.exchange(c1(0), queue=ASDU8[:3]) == ("VAR", USER_DATA, LINK, ASDU8[:3])
    check_edges(rig.peer, rig.rate)
    check_idle(rig.peer, rig.rate)


@model_only("9600 baud is 4734 clocks a bit: seconds of RTL time")
def test_iec101_outstation_at_9600_baud(backend):
    """At 9600 baud: Beckhoff's REQUEST STATUS OF LINK is answered with
    Beckhoff's STATUS OF LINK telegram, every edge on the bit grid, 33 bit
    times of idle line before it."""
    rig = OutstationRig(backend, rate=B9600)
    assert rig.exchange(hexbytes(EXAMPLES["request_status"])) == ("FIXED", 0x0B, LINK)
    assert chip_bytes(rig.peer, 0) == hexbytes(EXAMPLES["status_of_link"])
    check_edges(rig.peer, rig.rate)
    check_idle(rig.peer, rig.rate)


def test_iec101_master_and_outstation_together(backend):
    """The master (thread 0, IN0/OUT0) and the outstation (thread 2,
    IN1/OUT1) on one chip, OUT0 wired to IN1 and OUT1 to IN0: REQUEST
    STATUS OF LINK (0xC00B at the master); USER DATA with a 5-byte ASDU
    (ACK 0xC000; the outstation reports 0x8005 and the bytes); REQUEST
    CLASS 2 DATA with an 8-byte ASDU in the outstation's queue (the master
    reports 0x8808, 0x08 and the bytes). Every character on both wires is
    8E1 on the bit grid."""
    bench = bench_for(backend)
    bench.add(Wire("OUT0", "IN1"))
    bench.add(Wire("OUT1", "IN0"))
    rx_m = bench.add(Iec101Peer("IN2", "OUT0", FAST.bit))     # watches OUT0
    rx_o = bench.add(Iec101Peer("IN3", "OUT1", FAST.bit))     # watches OUT1
    m, o = master(), outstation()
    loom = boot(backend, bench, FAST,
                {0: (m, master_settings(m)), 2: (o, outstation_settings(o))})
    bench.step(int(4 * FAST.bit))
    loom.push(0, [9])
    assert loom.pop(0, 1, max_polls=20000) == [REP_FIXED | STATUS_OF_LINK]
    loom.push(0, [0x8005] + ASDU8[:5])
    assert loom.pop(0, 1, max_polls=20000) == [REP_FIXED | ACK]
    assert loom.pop(2, 6, max_polls=20000) == [REP_UD | 5] + ASDU8[:5]
    loom.push(2, [0x8000 | 8] + ASDU8[:3])       # INQ holds four words
    loom.push(0, [11])
    loom.push(2, ASDU8[3:])
    assert loom.pop(0, 9, max_polls=20000) == [REP_VAR | 8 << 8 | USER_DATA] + ASDU8
    assert [ev[:3] for ev in sent(rx_m)] == [("FIXED", 0x49, LINK), ("VAR", 0x73, LINK),
                                             ("FIXED", 0x5B, LINK)]
    assert [ev[:3] for ev in sent(rx_o)] == [("FIXED", 0x0B, LINK), ("FIXED", ACK, LINK),
                                             ("VAR", USER_DATA, LINK)]
    check_edges(rx_m, FAST)
    check_edges(rx_o, FAST)
