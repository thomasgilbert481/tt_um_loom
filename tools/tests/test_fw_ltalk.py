"""L3-LTALK on the model and the RTL: firmware/ltalk_node.loom and
firmware/ltalk_send.loom (D-035).

Thread 0 is a LocalTalk node: it receives LLAP frames (FM-0, 230.4 kbit/s)
on IN0, reports every frame addressed to it or to 255 on OUTQ[0] (one word
per octet, then a status word), and answers a good lapRTS with a lapCTS and
a good lapENQ with a lapACK on OUT0 with OUT1 as the driver enable.
``tools.protomodels.ltalk`` is the other node (:class:`Partner`) and the
line (:class:`Bus`); the answers are decoded from the line's edges by the
reference model, independently of the chip's receiver.

Expected values come from "Inside AppleTalk" (second edition, 1990: chapter
1, appendices A and B) through the reference model: the FCS (CRC-16/IBM-SDLC,
check value 0x906E), zero-bit insertion, flags, FM-0, the LLAP types, the
interframe gap of at most 200 us and the 4.34 us bit cell; and from the
program header (word formats, status bits), never from what the golden
model or the RTL did.

``ltalk_send.loom`` is the other half: it sends the host's packets under
LLAP's CSMA/CA (IDG, backoff, synchronization pulse, lapRTS, the lapCTS
within the IFG, the data frame); the partner answers its lapRTS here.

Clock 45.45 MHz (22 ns): a bit is 197.29 clocks; the program's tick is a
bit / 8, TICK_INT 24, TICK_FRAC 169. Every scenario runs at the real rate.
The RTL runs three (the node's directed dialog and bad FCS, about 110 k
clocks each, and the sender's directed dialog); the rest are ``model_only``.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import ltalk as L
from tools.tests.fw_backend import model_only

ISA = load()
PROGRAM = REPO / "firmware" / "ltalk_node.loom"
CLOCK = 1e9 / 22                            # the signed-off clock, 45.45 MHz
BIT = CLOCK / L.RATE                        # 197.29 clocks
TICK_INT, TICK_FRAC = 24, 169               # BIT / 8 = 24 + 169/256 clocks
CHIP_BIT = 8 * (TICK_INT + TICK_FRAC / 256)  # 197.28 clocks: 230,404 bit/s
US = CLOCK / 1e6                            # clocks a microsecond
ME, OTHER = 0x12, 0x34

# Status words (program header).
GOOD, BAD_FCS, BAD_SIZE, ABORT, OVERRUN, CTS, ACK = (
    0x8000, 0x0001, 0x0002, 0x0004, 0x0008, 0x0010, 0x0020)


def ltalk_bench(backend):
    if backend.name == "model":
        return backend.bench(features=("FIFO", "BE", "BEENC", "DMEM"),
                             imem_words=512)
    return backend.bench()


def setup(backend, offset=0.0, me=ME):
    """Load and run the node with ID ``me``; the partner's clock is off by
    ``offset`` (a fraction)."""
    bench = ltalk_bench(backend)
    partner = L.Partner(BIT, offset=offset)
    bus = bench.add(L.Bus(partner))
    loom = backend.loom(bench, isa=ISA, max_polls=3000)
    loom.load(assemble_file(PROGRAM, isa=ISA, strict=True).words, verify=False)
    loom.write_csr(0, "TICK_INT", TICK_INT)
    loom.write_csr(0, "TICK_FRAC", TICK_FRAC)
    loom.push(0, [me])
    loom.run([0])
    bench.step(int(4 * BIT))
    return bench, loom, partner, bus


def collect(bench, loom, until):
    """Pop OUTQ[0] as the host would, until cycle ``until``."""
    words = []
    while bench.cycle < until:
        words += loom.pop_available(0)
    return words


def reports(words):
    """Split the words into ``(octets, status)`` per frame."""
    out, cur = [], bytearray()
    for w in words:
        if w & 0x8000:
            out.append((bytes(cur), w))
            cur = bytearray()
        else:
            assert w < 0x100, hex(w)
            cur.append(w)
    assert not cur, "octets with no status word: %r" % cur
    return out


def send(bench, loom, partner, bits, sync=True, after=60):
    """The partner sends ``bits``; the host pops until ``after`` bits past
    the end. Returns the words and the cycle the partner's driver went off."""
    end = partner.send(bits, sync=sync)
    return collect(bench, loom, end + int(after * BIT)), end


def answers(bus, since):
    """The chip's transmissions since ``since``: ``(bits, offsets, first
    edge, TXEN rise, TXEN fall)`` each, decoded by the reference model."""
    out = []
    rises = [c for c, v in bus.en.edges_in(since, 1 << 40) if v]
    falls = [c for c, v in bus.en.edges_in(since, 1 << 40) if not v]
    for i, r in enumerate(rises):
        f = falls[i] if i < len(falls) else 1 << 40
        edges = [c for c, _ in bus.chip.edges_in(r + 1, f + 1)]   # not the level at the rise
        bits, offs = L.decode_fm0(edges, CHIP_BIT)     # offsets on the chip's tick grid
        out.append((bits, offs, edges[0] if edges else None, r, f))
    return out


def stuffed_len(octets):
    """Line bits the first octets take after a flag, stuff bits inside
    them included (a stuff 0 that follows the last of them is not)."""
    bits = L.octet_bits(octets)
    n, run = 0, 0
    for i, b in enumerate(bits):
        n += 1
        run = run + 1 if b else 0
        if run == 5 and i + 1 < len(bits):
            n += 1
            run = 0
    return n


def check_answer(bus, since, partner_end, dst, lap_type):
    """One answer on the line after ``since``: a good frame [dst, ME,
    lap_type] with 2 opening flags and 12 to 18 closing 1s (chapter 1), FM-0
    boundaries on the bit grid, no collision, and the end of its destination
    octet within the IFG (200 us) of the partner's driver going off.
    Returns the IFG in microseconds."""
    sent = answers(bus, since)
    assert len(sent) == 1, sent
    bits, offs, first, rise, fall = sent[0]
    frames = L.deframe(bits)
    assert len(frames) == 1 and frames[0].good, frames
    assert frames[0].packet == bytes([dst, ME, lap_type]), frames[0]
    assert bits[:16] == L.octet_bits([L.FLAG, L.FLAG])
    ones = 0
    while ones < len(bits) and bits[len(bits) - 1 - ones] == 1:
        ones += 1
    assert 12 <= ones <= 18, ones
    # 22 ns clocks: the chip's half-bit is 4 ticks of 24 + 169/256, and its
    # edges land on the 4-clock slot grid (SEMANTICS 2), so within 4 clocks
    # (2 % of a bit) of the ideal grid; the book gives no tolerance.
    assert max(abs(o) for o in offs) <= 4.5, offs
    assert bus.collisions == 0
    assert first > partner_end
    end_dst = first + (16 + stuffed_len([dst])) * BIT
    ifg = (end_dst - partner_end) / US
    assert ifg <= L.IFG_US, ifg
    return ifg


def quiet(bus, since):
    assert answers(bus, since) == [], "the node answered"


# ------------------------------------------------------------- the program
def test_ltalk_assembles_strict_with_no_diagnostic():
    """L2-DEADLINE: every pair proved at 24 clocks a tick (the floor of
    24 + 169/256), nothing unbounded; the one PUSH in a timed path is
    declared bounded (it runs only if the WAITB OUTQ_NF, T before it
    completed by condition). Thread 0 only: 273 words, 0x000-0x110."""
    program = assemble_file(PROGRAM, isa=ISA, strict=True)
    assert program.diagnostics == []
    rep = program.deadlines[0]
    assert rep.period == 24
    assert rep.pairs and not rep.infeasible and not rep.unbounded
    assert rep.worst_slack >= 0
    assert len(rep.declarations) == 1
    assert list(program.threads) == [0]
    assert program.threads[0].size == len(program.words) == 273
    assert max(program.words) == 0x110


def test_ltalk_fcs_check_value():
    """CRC-16/IBM-SDLC: "123456789" gives 0x906E (RevEng), a good frame
    leaves 0xF0B8, which is appendix B's 0001110100001111 bit-reversed; and
    the firmware's GOODF 0xD0F9 is appendix B's register (MSB-first, x^15
    in bit 15) advanced by the flag's leading 0 and five 1s."""
    assert L.crc_ccitt(L.CHECK_INPUT) ^ 0xFFFF == L.CHECK_FCS
    assert L.frame_ok(L.CHECK_INPUT + L.fcs_octets(L.CHECK_INPUT))
    apple = int("0001110100001111", 2)
    assert int("{:016b}".format(apple)[::-1], 2) == L.RESIDUE
    reg = apple
    for b in (0, 1, 1, 1, 1, 1):
        fb = (reg >> 15) ^ b
        reg = ((reg << 1) & 0xFFFF) ^ (0x1021 if fb else 0)
    assert reg == 0xD0F9


def test_ltalk_fm0_model():
    """FM-0 (appendix A): a transition at every cell boundary, another at
    midcell for a 0; the model's decoder inverts the encoder."""
    bits = L.frame_bits(L.packet(ME, OTHER, L.LAP_RTS))
    halves = L.fm0(bits, 1)
    for i, b in enumerate(bits):
        before = 1 if i == 0 else halves[2 * i - 1]
        assert halves[2 * i] != before
        assert (halves[2 * i + 1] != halves[2 * i]) == (b == 0)
    edges, lvl = [], 1
    for i, h in enumerate(halves):
        if h != lvl:
            edges.append(i * 100)
            lvl = h
    got, _ = L.decode_fm0(edges, 200)
    assert got == bits[:len(got)] and len(got) >= len(bits) - 1


# ------------------------------------------------------- dialogs on the line
PAYLOAD = bytes([0x00, 0x08, 0x02, 0xFF, 0x7E, 0x3F, 0xF8, 0x81])


def test_ltalk_rts_cts_data(backend):
    """A directed dialog (chapter 1, figure 1-3 (a)): the partner sends a
    lapRTS to the node after a synchronization pulse; the node answers a
    lapCTS to it within the IFG; the partner's data frame (type 1, a DDP
    short header's worth, with octets that need stuff bits and contain the
    flag) is reported octet by octet with a good status. About 110 k clocks
    on the RTL: the PHY-GL-SDF candidate."""
    bench, loom, partner, bus = setup(backend)
    rts = L.packet(ME, OTHER, L.LAP_RTS)
    since = bench.cycle
    words, end = send(bench, loom, partner, L.frame_bits(rts), after=110)
    ifg = check_answer(bus, since, end, OTHER, L.LAP_CTS)
    assert reports(words) == [(rts + L.fcs_octets(rts), GOOD | CTS)], (words, ifg)
    data = L.data_packet(ME, OTHER, 0x01, PAYLOAD[2:])
    assert data[3:] == PAYLOAD
    since = bench.cycle
    words, _ = send(bench, loom, partner, L.frame_bits(data), sync=False)
    assert reports(words) == [(data + L.fcs_octets(data), GOOD)], words
    quiet(bus, since)


def test_ltalk_bad_fcs(backend):
    """A lapRTS to the node with one FCS bit flipped: CRC-CCITT detects it
    (chapter 1, "Packet reception"), the node reports it bad and does not
    answer: the partner's next 400 us (an IDG) stay quiet. Then a good
    lapRTS is answered, so the bad frame left the receiver in step."""
    bench, loom, partner, bus = setup(backend)
    rts = L.packet(ME, OTHER, L.LAP_RTS)
    since = bench.cycle
    words, end = send(bench, loom, partner, L.frame_bits(rts, bad_fcs=True),
                      after=L.IDG_US * US / BIT)
    quiet(bus, since)
    bad = bytearray(rts + L.fcs_octets(rts))
    bad[3] ^= 1
    assert reports(words) == [(bytes(bad), GOOD | BAD_FCS)], words
    since = bench.cycle
    words, end = send(bench, loom, partner, L.frame_bits(rts), after=110)
    check_answer(bus, since, end, OTHER, L.LAP_CTS)
    assert reports(words) == [(rts + L.fcs_octets(rts), GOOD | CTS)], words


@model_only("the address-acquisition answer; its transmit path is the lapCTS one, run on the RTL")
def test_ltalk_enq_ack(backend):
    """Dynamic node ID assignment (chapter 1, figure 1-3 (d); appendix B
    ReceiveLinkMgmt): a lapENQ for the node's ID, sent by a node that tries
    the same ID, gets a lapACK addressed to the lapENQ's source."""
    bench, loom, partner, bus = setup(backend)
    enq = L.packet(ME, ME, L.LAP_ENQ)
    since = bench.cycle
    words, end = send(bench, loom, partner, L.frame_bits(enq), after=110)
    check_answer(bus, since, end, ME, L.LAP_ACK)
    assert reports(words) == [(enq + L.fcs_octets(enq), GOOD | ACK)], words


@model_only("address filtering; the RTL runs the directed dialog")
def test_ltalk_foreign_and_broadcast(backend):
    """Chapter 1, "Packet reception": a frame for another node is neither
    reported nor answered; a lapRTS to 255 (a broadcast dialog) and the
    broadcast data frame after it are reported, and never answered."""
    bench, loom, partner, bus = setup(backend)
    since = bench.cycle
    other = L.packet(0x56, OTHER, L.LAP_RTS)
    words, _ = send(bench, loom, partner, L.frame_bits(other), after=110)
    assert words == []
    brts = L.packet(L.BROADCAST, OTHER, L.LAP_RTS)
    words, _ = send(bench, loom, partner, L.frame_bits(brts), after=50)
    assert reports(words) == [(brts + L.fcs_octets(brts), GOOD)], words
    data = L.data_packet(L.BROADCAST, OTHER, 0x02, b"\xFF" * 7 + b"\x00")
    words, _ = send(bench, loom, partner, L.frame_bits(data), sync=False)
    assert reports(words) == [(data + L.fcs_octets(data), GOOD)], words
    quiet(bus, since)


@model_only("a rate sweep at the real rate; the RTL runs the nominal rate")
@pytest.mark.parametrize("offset", [-0.01, 0.01])
def test_ltalk_rate_offset(backend, offset):
    """The partner's clock 1 % slow and 1 % fast (the book gives no
    tolerance; unchecked): the dialog still completes, with a data frame of
    long runs of 1s and the flag pattern inside."""
    bench, loom, partner, bus = setup(backend, offset=offset)
    rts = L.packet(ME, OTHER, L.LAP_RTS)
    since = bench.cycle
    words, end = send(bench, loom, partner, L.frame_bits(rts), after=110)
    check_answer(bus, since, end, OTHER, L.LAP_CTS)
    assert reports(words) == [(rts + L.fcs_octets(rts), GOOD | CTS)], words
    data = L.data_packet(ME, OTHER, 0x01, b"\xFF" * 6 + b"\x7E\x7E\xFC\x3F")
    words, _ = send(bench, loom, partner, L.frame_bits(data, flags=3, ones=18),
                    sync=False)
    assert reports(words) == [(data + L.fcs_octets(data), GOOD)], words


@model_only("receive error paths, each one frame")
def test_ltalk_abort_short_and_overrun(backend):
    """A frame cut by seven 1s reports its whole octets and ABORT; a frame
    of 4 octets between its flags reports BAD_SIZE (chapter 1: fewer than
    5 is an error); a data frame the host does not pop during reports the
    4 octets OUTQ held and OVERRUN."""
    bench, loom, partner, bus = setup(backend)
    pkt = L.data_packet(ME, OTHER, 0x01, b"\x10\x20\x30")
    cut = L.octet_bits([L.FLAG] * 2) + L.stuff(L.octet_bits(pkt[:5])) + [1] * 9
    words, _ = send(bench, loom, partner, cut)
    assert reports(words) == [(pkt[:5], GOOD | ABORT)], words
    short = bytes([ME, OTHER])
    bits = (L.octet_bits([L.FLAG] * 2) + L.stuff(L.octet_bits(short + L.fcs_octets(short)))
            + L.octet_bits([L.FLAG]) + [1] * 12)
    words, _ = send(bench, loom, partner, bits)
    assert reports(words) == [(short + L.fcs_octets(short), GOOD | BAD_SIZE)], words
    data = L.data_packet(ME, OTHER, 0x01, bytes(range(1, 11)))
    end = partner.send(L.frame_bits(data))
    bench.step(end - bench.cycle + int(60 * BIT))
    words = loom.pop(0, 5)
    assert words == list(data[:4]) + [GOOD | OVERRUN], [hex(w) for w in words]
    quiet(bus, 0)


@model_only("a 200-octet data frame: about 400 k clocks")
def test_ltalk_long_data_frame(backend):
    """A directed dialog with 200 data octets (the book allows 600): every
    octet reaches the host while the frame is on the line."""
    bench, loom, partner, bus = setup(backend)
    rts = L.packet(ME, OTHER, L.LAP_RTS)
    words, end = send(bench, loom, partner, L.frame_bits(rts), after=110)
    assert reports(words) == [(rts + L.fcs_octets(rts), GOOD | CTS)]
    data = L.data_packet(ME, OTHER, 0x01, bytes((7 * i) & 0xFF for i in range(198)))
    words, _ = send(bench, loom, partner, L.frame_bits(data), sync=False)
    assert reports(words) == [(data + L.fcs_octets(data), GOOD)]


# ------------------------------------------------- the sender: ltalk_send
SENDER = REPO / "firmware" / "ltalk_send.loom"
N_MAX = 44                                  # data-field octets (program header)
FAILED = 0x4000


def setup_sender(backend, me=OTHER):
    bench = ltalk_bench(backend)
    partner = L.Partner(BIT)
    bus = bench.add(L.Bus(partner))
    loom = backend.loom(bench, isa=ISA, max_polls=3000)
    loom.load(assemble_file(SENDER, isa=ISA, strict=True).words, verify=False)
    loom.write_csr(0, "TICK_INT", TICK_INT)
    loom.write_csr(0, "TICK_FRAC", TICK_FRAC)
    loom.push(0, [me])
    loom.run([0])
    bench.step(int(4 * BIT))
    return bench, loom, partner, bus


def packet_words(dst, lap_type, field):
    """The INQ[0] words for one packet (program header)."""
    field = bytes(field)
    words = [(lap_type << 8) | dst, len(field)]
    for i in range(0, len(field), 2):
        words.append(field[i] | ((field[i + 1] << 8) if i + 1 < len(field) else 0))
    return words


def next_tx(bench, bus, since, limit_us):
    """Run until the chip's TXEN falls after ``since``; returns the
    transmission ``(bits, offsets, first edge, rise, fall)``."""
    def frames():                     # TXEN high for 10 bits or more: a frame
        return [a for a in answers(bus, since) if a[4] - a[3] > 10 * BIT
                and a[4] < (1 << 40)]
    assert bench.run_until(lambda: frames(), int(limit_us * US), every=64), \
        "no transmission"
    return frames()[0]


def sync_pulse(bus, rise):
    """The chip's synchronization pulse before ``rise`` (the frame's TXEN
    rise): TXEN high with TX low, then low; returns (on, off) in bits."""
    ens = [(c, v) for c, v in bus.en.edges_in(rise - int(8 * BIT), rise + 1)]
    assert [v for _, v in ens] == [1, 0, 1], ens
    return (ens[1][0] - ens[0][0]) / BIT, (ens[2][0] - ens[1][0]) / BIT


def check_frame(sent, pkt):
    bits, offs, first, rise, fall = sent
    frames = L.deframe(bits)
    assert len(frames) == 1 and frames[0].good, frames
    assert frames[0].packet == bytes(pkt), (frames[0], bytes(pkt).hex())
    assert max(abs(o) for o in offs) <= 4.5, offs


def test_ltalk_send_assembles_strict_with_no_diagnostic():
    """L2-DEADLINE for ltalk_send.loom: every pair proved at 24 clocks a
    tick, nothing unbounded, no declaration. 458 words with its data (thread
    0 only; the data frame is built in the 54 words after the code)."""
    program = assemble_file(SENDER, isa=ISA, strict=True)
    assert program.diagnostics == []
    rep = program.deadlines[0]
    assert rep.period == 24
    assert rep.pairs and not rep.infeasible and not rep.unbounded
    assert not rep.declarations
    assert list(program.threads) == [0]
    assert max(program.words) == 0x1C9 and program.symbols["dfbuf"] == 0x1CA
    assert 0x1CA + N_MAX + 10 == 512


def test_ltalk_send_directed(backend):
    """Chapter 1, "Directed data packet transmission": the line quiet, the
    sender waits the IDG, sends a synchronization pulse and a lapRTS; the
    partner answers a lapCTS 20 us after the lapRTS ends; the data frame
    follows within the IFG and is the host's packet with a good FCS; the
    status reports no deferral and no collision. About 160 k clocks on the
    RTL."""
    bench, loom, partner, bus = setup_sender(backend)
    field = bytes([0x00, 0x0A, 0x01, 0x02, 0xFE, 0x7E, 0xFF, 0xFF, 0x3F, 0x00])
    since = bench.cycle
    loom.push(0, packet_words(ME, 0x01, field))
    pushed = bench.cycle
    rts = next_tx(bench, bus, since, 2000)
    check_frame(rts, L.packet(ME, OTHER, L.LAP_RTS))
    on, off = sync_pulse(bus, rts[3])
    assert on >= 1.0 and off > 2.0, (on, off)       # chapter 1
    assert (rts[3] - pushed) / US > L.IDG_US
    bench.step(int(20 * US))
    end = partner.send(L.frame_bits(L.packet(OTHER, ME, L.LAP_CTS)), sync=False)
    data = next_tx(bench, bus, end, 2000)
    pkt = L.packet(ME, OTHER, 0x01, field)
    check_frame(data, pkt)
    end_dst = data[2] + (16 + stuffed_len([ME])) * BIT
    assert (end_dst - end) / US <= L.IFG_US
    assert bus.collisions == 0
    assert loom.pop(0, 1) == [0x8000]


def sync_start(bus, rise):
    ens = [c for c, v in bus.en.edges_in(rise - int(8 * BIT), rise + 1) if v]
    return ens[0]


@model_only("retries take milliseconds of line time")
def test_ltalk_send_retries_without_cts(backend):
    """Appendix B: no lapCTS within the IFG is a presumed collision; the
    sender tries again, each try after at least the IDG of quiet line and a
    new synchronization pulse. The partner answers the third lapRTS; the
    status counts 2 collisions."""
    bench, loom, partner, bus = setup_sender(backend)
    field = bytes([0x00, 0x04, 0x55, 0xAA])
    loom.push(0, packet_words(ME, 0x02, field))
    since, quiet_from = bench.cycle, None
    for attempt in range(3):
        rts = next_tx(bench, bus, since, 5000)
        check_frame(rts, L.packet(ME, OTHER, L.LAP_RTS))
        if quiet_from is not None:
            assert (sync_start(bus, rts[3]) - quiet_from) / US >= L.IDG_US
        quiet_from, since = rts[4], rts[4] + 1
    bench.step(int(20 * US))
    end = partner.send(L.frame_bits(L.packet(OTHER, ME, L.LAP_CTS)), sync=False)
    data = next_tx(bench, bus, end, 2000)
    check_frame(data, L.packet(ME, OTHER, 0x02, field))
    assert loom.pop(0, 1) == [0x8000 | (2 << 6)]


@model_only("carrier sense; the RTL runs the quiet-line dialog")
def test_ltalk_send_defers_to_traffic(backend):
    """Chapter 1: a sender that senses the line in use waits until it is
    idle, then the IDG, before its lapRTS. The partner starts a frame for a
    third node as the packet arrives; the sender's synchronization pulse
    comes at least 400 us after that frame ends."""
    bench, loom, partner, bus = setup_sender(backend)
    loom.push(0, packet_words(ME, 0x01, bytes([0x00, 0x02])))
    end = partner.send(L.frame_bits(L.data_packet(0x56, ME, 0x01, b"\x11" * 20)))
    rts = next_tx(bench, bus, bench.cycle, 5000)
    assert (sync_start(bus, rts[3]) - end) / US >= L.IDG_US
    check_frame(rts, L.packet(ME, OTHER, L.LAP_RTS))
    bench.step(int(20 * US))
    end = partner.send(L.frame_bits(L.packet(OTHER, ME, L.LAP_CTS)), sync=False)
    data = next_tx(bench, bus, end, 2000)
    check_frame(data, L.packet(ME, OTHER, 0x01, bytes([0x00, 0x02])))
    status = loom.pop(0, 1)[0]
    assert status & 0xC000 == 0x8000 and (status >> 6) & 0x3F == 0, hex(status)
    assert bus.collisions == 0


@model_only("the broadcast dialog; the RTL runs the directed one")
def test_ltalk_send_broadcast(backend):
    """Chapter 1, "Broadcast data packet transmission": a lapRTS to 255,
    then 200 us of quiet line, then the data frame; no lapCTS is waited
    for."""
    bench, loom, partner, bus = setup_sender(backend)
    field = bytes([0x00, 0x05, 0x01, 0x02, 0x03])
    loom.push(0, packet_words(L.BROADCAST, 0x02, field))
    rts = next_tx(bench, bus, bench.cycle, 2000)
    check_frame(rts, L.packet(L.BROADCAST, OTHER, L.LAP_RTS))
    data = next_tx(bench, bus, rts[4] + 1, 2000)
    check_frame(data, L.packet(L.BROADCAST, OTHER, 0x02, field))
    assert (data[3] - rts[4]) / US >= L.IFG_US
    assert loom.pop(0, 1) == [0x8000]


@model_only("the largest packet the buffer holds: about 200 k clocks")
def test_ltalk_send_largest_packet(backend):
    """N_MAX data-field octets of 1s and flag patterns (many stuff bits):
    the frame on the line is the host's packet with a good FCS."""
    bench, loom, partner, bus = setup_sender(backend)
    field = bytes([0x00, N_MAX]) + (b"\xFF\x7E\x3F" * 15)[:N_MAX - 2]
    loom.push(0, packet_words(ME, 0x01, field))
    rts = next_tx(bench, bus, bench.cycle, 2000)
    bench.step(int(20 * US))
    end = partner.send(L.frame_bits(L.packet(OTHER, ME, L.LAP_CTS)), sync=False)
    data = next_tx(bench, bus, end, 5000)
    check_frame(data, L.packet(ME, OTHER, 0x01, field))
    assert loom.pop(0, 1) == [0x8000]
