"""L3-DF1 on the model and the RTL: firmware/df1_node.loom.

The node (thread 0: RX = IN0, TX = OUT0) talks to ``tools.protomodels.df1``'s
``Df1Peer``, a model DF1 node that drives IN0 and decodes OUT0 and answers
as the open driver's ``rcv_DF1`` does. Two nodes run together on threads 0
and 2 (the second copy is the same source with ``.thread 2`` and IN1/OUT1),
their pins crossed by two board ``Wire`` models.

Expected values come from the DF1 sources the model cites (control symbols,
DLE doubling, CRC-16/ARC over the data and ETX, low byte first, ACK/NAK/ENQ
rules) and from the program header (settings, report words, the time-out
unit), never from what the model or the RTL did.

Clocks: every scenario runs at the signed-off 45.45 MHz (22 ns). The RTL
scenarios use a scaled bit time of 256 clocks (a tick of 32 clocks, the
shortest the program is proved for: 177.5 kbaud at 45.45 MHz), because
19200 baud is 2367 clocks a bit and a message would cost the RTL minutes;
one model scenario runs 19200 baud itself, with every bit edge checked.
"""

import pytest

from tools.loomasm import assemble_text
from tools.loomisa import REPO, load
from tools.protomodels import df1
from tools.protomodels.df1 import ACK, DLE, ENQ, NAK, Df1Peer, Wire, encode_frame
from tools.protomodels.uart import UartRx
from tools.tests.fw_backend import model_only

ISA = load()
NODE = REPO / "firmware" / "df1_node.loom"
IMEM = 512
OVS = 8                             # ticks a bit (header)
CHUNK = 64                          # ticks in one time-out unit (header)
CLOCK_HZ = 45.45e6                  # the signed-off clock
PINS0 = ".pins   RX = IN0, TX = OUT0"

# The header's data memory, from B.
ACKT, NAKR, ENQR = 0, 1, 2
RXMAX, TXMAX = 24, 20
REP_MSG, REP_NAK, REP_DONE = 0x8000, 0x9000, 0xC000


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


def node_bench(backend):
    """The FIFOs, the bit engine, LD/ST and the 512-word memory on the
    model; the RTL has all of them and ``RtlBench`` takes neither keyword."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "BE", "BEENC", "DMEM"),
                             imem_words=IMEM)
    return backend.bench()


def program(thread=0, rx="IN0", tx="OUT0"):
    """The node, moved to ``thread`` and to other pins by changing only its
    ``.thread`` and ``.pins`` lines."""
    text = NODE.read_text(encoding="utf-8")
    assert text.count(".thread 0") == 1 and text.count(PINS0) == 1
    text = text.replace(".thread 0", ".thread %d" % thread)
    text = text.replace(PINS0, ".pins   RX = %s, TX = %s" % (rx, tx))
    prog = assemble_text(text, NODE.name, isa=ISA, imem_words=IMEM, strict=True)
    assert prog.diagnostics == []
    return prog


def settings(prog, ackt=4, nakr=3, enqr=3):
    base = prog.symbols["data"]
    return {base + ACKT: ackt, base + NAKR: nakr, base + ENQR: enqr}


def boot(backend, bench, rate, progs):
    """Load ``{thread: (program, settings)}`` as one image, set each
    thread's tick to an eighth of a bit, run them."""
    words = {}
    for prog, data in progs.values():
        assert not set(words) & set(prog.words), "the programs overlap"
        words.update(prog.words)
        assert not set(words) & set(data), "data on code"
        words.update(data)
        assert max(data) < prog.symbols["data"] + 52     # the header's 52 words
    loom = backend.loom(bench, isa=ISA)
    loom.load(words)
    for t in progs:
        loom.write_csr(t, "TICK_INT", rate.tick_int)
        loom.write_csr(t, "TICK_FRAC", rate.tick_frac)
    loom.run(sorted(progs))
    return loom


def check_edges(rx, rate):
    """Every character the chip sent: 8N1, every edge on the bit grid of
    its start edge (the header's rate), no framing error."""
    assert rx.errors == []
    for frame in rx.frames:
        for k, off in rx.edge_offsets(frame):
            assert abs(off) <= rate.edge_tol, (frame.start, k, off)


class Rig:
    """One node on thread 0 and a model peer on IN0/OUT0."""

    def __init__(self, backend, rate=FAST, answers=None, default="ACK", **cfg):
        self.rate = rate
        self.bench = node_bench(backend)
        self.peer = self.bench.add(Df1Peer("IN0", "OUT0", rate.bit,
                                           answers=answers, default=default))
        self.prog = program()
        self.loom = boot(backend, self.bench, rate, {0: (self.prog, settings(self.prog, **cfg))})
        self.bench.step(int(4 * rate.bit))

    def send(self, msg):
        """The host gives the node a message."""
        self.loom.push(0, [len(msg)] + list(msg))

    def pop(self, count):
        return self.loom.pop(0, count, max_polls=20000)


# DST 7, SRC 1, CMD 0x0F, STS 0, TNS 0x0410 (low byte first: a DLE), then
# a protected typed logical read's function and fields, one of them 0x10.
MSG = [0x07, 0x01, 0x0F, 0x00, 0x10, 0x04, 0xA2, 0x02, 0x07, 0x89, 0x10, 0x00]


def test_df1_crc_and_framing_from_the_sources():
    """CRC-16/ARC against the RevEng check value; the frame of a message
    with DLEs in it; the parser takes it back."""
    assert df1.crc16_arc(b"123456789") == df1.ARC_CHECK == 0xBB3D
    frame = encode_frame(MSG)
    assert frame[:2] == [DLE, df1.STX] and frame[-4:-2] == [DLE, df1.ETX]
    assert frame[2:-4] == MSG[:4] + [DLE, DLE] + MSG[5:10] + [DLE, DLE] + MSG[11:]
    crc = df1.crc16_arc(MSG + [df1.ETX])
    assert frame[-2:] == [crc & 0xFF, crc >> 8]
    assert df1.parse(frame) == [("MSG", MSG, True)]
    bad = frame[:-1] + [frame[-1] ^ 1]
    assert df1.parse(bad) == [("MSG", MSG, False)]


def test_df1_sends_a_message_with_dles(backend):
    """The host's message goes out framed, DLEs doubled, the CRC low byte
    first, 8N1 on the bit grid; the peer's DLE ACK ends it with 0xC000."""
    rig = Rig(backend)
    rig.send(MSG)
    assert rig.pop(1) == [REP_DONE]
    assert list(rig.peer.rx.data) == encode_frame(MSG)
    assert rig.peer.kinds() == ["MSG+"]
    check_edges(rig.peer.rx, rig.rate)
    assert rig.loom.badop() == 0


def test_df1_acks_a_good_message_and_naks_a_bad_one(backend):
    """A message with DLEs is answered DLE ACK and reported with its bytes;
    one with a bad CRC is answered DLE NAK; DLE ENQ then gets the last
    response again (NAK)."""
    rig = Rig(backend)
    peer, bit = rig.peer, rig.rate.bit
    peer.send_message(MSG)
    assert rig.pop(1 + len(MSG)) == [REP_MSG | len(MSG)] + MSG
    peer.send_message(MSG[:6], corrupt=True, start=rig.bench.cycle + 1)
    assert rig.pop(1) == [REP_NAK | 6]
    end = int(peer.free_at)
    peer.send([DLE, ENQ], start=end + int(4 * bit))
    rig.bench.run_until(lambda: len(peer.rx.frames) >= 6, int(60 * bit))
    assert list(peer.rx.data) == [DLE, ACK, DLE, NAK, DLE, NAK]
    check_edges(peer.rx, rig.rate)
    assert rig.loom.badop() == 0


def test_df1_sends_again_after_a_nak(backend):
    """The peer NAKs the first copy: the node sends the same frame again
    and the ACK of the second ends it."""
    rig = Rig(backend, answers=["NAK"])
    rig.send(MSG[:6])
    assert rig.pop(1) == [REP_DONE]
    assert rig.peer.kinds() == ["MSG+", "MSG+"]
    assert list(rig.peer.rx.data) == 2 * encode_frame(MSG[:6])


def test_df1_ack_time_out_sends_enq(backend):
    """The peer stays silent: after the ACK time-out (4 units of 64 ticks,
    header) the node sends DLE ENQ; the peer's last response is NAK, so
    the node sends the message again, and that one is ACKed."""
    rig = Rig(backend, answers=[None], ackt=4)
    rig.send(MSG[:6])
    assert rig.pop(1) == [REP_DONE]
    assert rig.peer.kinds() == ["MSG+", "ENQ", "MSG+"]
    frames = rig.peer.rx.frames
    n = len(encode_frame(MSG[:6]))
    last_stop = frames[n - 1].start + 9 * rig.rate.bit      # its stop bit begins
    enq = frames[n].start                                     # DLE of DLE ENQ
    timeout = 4 * CHUNK * rig.rate.tick
    # The header: the time-out counts from the last byte, then DLE's start
    # bit follows SETD 1 and one bit (9 ticks), a few slots late.
    assert timeout <= enq - last_stop <= timeout + 9 * rig.rate.tick + 64, enq - last_stop
    check_edges(rig.peer.rx, rig.rate)


@model_only("retry limits only count; 4 sends and 3 time-outs, 120 k clocks the RTL scenarios already cover in kind")
def test_df1_gives_up_after_the_retries(backend):
    """Two NAK retries: three copies, all NAKed, then 0xC001. Two ENQ
    retries with a peer that answers nothing: one copy, two ENQs, then 0xC002."""
    rig = Rig(backend, answers=[], default="NAK", nakr=2, enqr=2)
    rig.send(MSG[:6])
    assert rig.pop(1) == [REP_DONE | 1]
    assert rig.peer.kinds() == ["MSG+"] * 3
    rig = Rig(backend, answers=[], default=None, nakr=2, enqr=2)
    rig.peer.answer_enq = False                 # gone away: no answer at all
    rig.send(MSG[:6])
    assert rig.pop(1) == [REP_DONE | 2]
    assert rig.peer.kinds() == ["MSG+", "ENQ", "ENQ"]


def test_df1_two_nodes_on_two_threads(backend):
    """Node A on thread 0 (IN0/OUT0) and node B on thread 2 (IN1/OUT1),
    OUT0 wired to IN1 and OUT1 to IN0: a message from A reaches B's host
    and A reports it ACKed; then one from B reaches A."""
    bench = node_bench(backend)
    bench.add(Wire("OUT0", "IN1"))
    bench.add(Wire("OUT1", "IN0"))
    tap = bench.add(UartRx("OUT0", FAST.bit))
    a, b = program(0), program(2, rx="IN1", tx="OUT1")
    assert max(a.words) < 0x100 and min(b.words) >= 0x100
    assert a.symbols["data"] + 52 <= 0x100 and b.symbols["data"] + 52 <= 0x200
    loom = boot(backend, bench, FAST, {0: (a, settings(a)), 2: (b, settings(b))})
    bench.step(int(4 * FAST.bit))
    loom.push(0, [len(MSG)] + MSG)
    assert loom.pop(2, 1 + len(MSG), max_polls=20000) == [REP_MSG | len(MSG)] + MSG
    assert loom.pop(0, 1, max_polls=20000) == [REP_DONE]
    assert list(tap.data) == encode_frame(MSG)
    back = [0x01, 0x07, 0x4F, 0x00, 0x10, 0x04, 0x10, 0x20]
    loom.push(2, [len(back)] + back)
    assert loom.pop(0, 1 + len(back), max_polls=20000) == [REP_MSG | len(back)] + back
    assert loom.pop(2, 1, max_polls=20000) == [REP_DONE]
    check_edges(tap, FAST)
    assert loom.badop() == 0


@model_only("19200 baud is 2367 clocks a bit: about 90 k clocks a message")
def test_df1_at_19200_baud(backend):
    """The real rate at 45.45 MHz (TICK_INT 295, TICK_FRAC 230): a message
    each way, every edge the node sends on its 19200-baud grid."""
    rate = B19200
    assert (rate.tick_int, rate.tick_frac) == (295, 230)
    assert abs(rate.bit * 19200 / CLOCK_HZ - 1) < 1e-4
    rig = Rig(backend, rate=rate, ackt=40)       # 40 x 8 bits: 16.7 ms
    rig.send(MSG)
    assert rig.pop(1) == [REP_DONE]
    rig.peer.send_message(MSG[:7], start=rig.bench.cycle + 1)
    assert rig.pop(8) == [REP_MSG | 7] + MSG[:7]
    rig.bench.run_until(lambda: len(rig.peer.rx.frames) >= len(encode_frame(MSG)) + 2,
                        int(40 * rate.bit))
    assert list(rig.peer.rx.data) == encode_frame(MSG) + [DLE, ACK]
    check_edges(rig.peer.rx, rate)
