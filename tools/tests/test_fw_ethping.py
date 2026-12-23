"""L3-PING: ``firmware/eth_ping.loom``, an ARP and ICMP echo responder, on the model and the RTL.

The station gets its MAC and IPv4 address through INQ[0] and answers ARP
requests (RFC 826) and ICMP echo requests (RFC 792) with no host in the loop.
Frames in are built by ``tools/protomodels/ethping.py`` from the RFC layouts
and put on the line by the 802.3 reference transmitter
(``tools/protomodels/ethernet_tx_ref.py``) through ``test_fw_eth_rx``'s board;
frames out are decoded by the reference receiver (``test_fw_eth_tx.Trace``).
Every expected reply comes from ``ethping.respond`` (written from the RFCs)
and every FCS from ``zlib.crc32`` (``test_fw_eth_tx.check_frame``), never
from the program. Clock 40 MHz, as the other Ethernet programs.
"""

from __future__ import annotations

from tools.loomasm import assemble
from tools.loomisa import REPO, load
from tools.protomodels import ethping as P
from tools.tests import test_fw_eth_rx as erx
from tools.tests import test_fw_eth_tx as etx
from tools.tests.fw_backend import model_only

ISA = load()
IMEM = 512
SRC = (REPO / "firmware" / "eth_ping.loom").read_text()
PING = assemble(SRC, isa=ISA, strict=True)
assert PING.diagnostics == [], PING.diagnostics
BUF, MAXB = PING.symbols["BUF"], PING.symbols["MAXB"]
P_LINK = 10                          # link pulses every 40 us, as test_fw_eth_echo
ARP_BIT, ECHO_BIT = 0x2000, 0x4000   # STATUS bits 14:13, the program's header

MAC = bytes.fromhex("02404c4f4f4d")  # the station (locally administered)
IP = bytes([192, 168, 7, 2])
PC = bytes.fromhex("021122334455")   # the pinging host
PC_IP = bytes([192, 168, 7, 1])


def test_ethping_layout():
    """Code and data stay below the buffer, the data words are no code, and
    MAXB is the buffer (data memory is the instruction memory, 6.11)."""
    used = sorted(PING.words)
    assert used[-1] < BUF and BUF + MAXB // 2 == IMEM
    data = range(PING.symbols["MAC"], PING.symbols["MBX"] + 1)
    assert not set(used) & set(data)
    assert MAXB == 288


def boot(backend, mac=MAC, ip=IP):
    """Both threads running, the addresses in INQ[0], link pulses at P = 10."""
    if backend.name == "model":
        bench = backend.bench(features=("FIFO", "SETPD", "DMEM", "ETX", "ERX"),
                              imem_words=IMEM)
    else:
        bench = backend.bench()
    board = bench.add(erx.Board())
    trace = bench.add(etx.Trace())
    loom = backend.loom(bench, isa=ISA)
    loom.load(dict(PING.words))
    loom.run([0, 1])
    loom.push(0, etx.words_of(mac + ip))
    loom.push(1, [0x4000 | P_LINK])
    bench.step(100)
    return bench, board, trace, loom


def play(backend, frames, gap_ps=150_000_000, seed=71):
    """Boot, then each frame on the line followed by ``gap_ps`` of idle."""
    bench, board, trace, loom = boot(backend)
    line = erx.noisy(seed)
    for f in frames:
        line.frame(f, jitter_ps=erx.J135).idle(gap_ps)
    erx.play(bench, board, line, loom)
    return trace, loom

def respond(f):
    """The model's answer for this station (its MAC, IP and MAXB)."""
    return P.respond(f, MAC, IP, maxb=MAXB)



def expect(frames):
    """The model's verdicts: the reports and the replies."""
    out = [respond(f) for f in frames]
    bits = {P.ANSWER_NONE: 0, P.ANSWER_ARP: ARP_BIT, P.ANSWER_ECHO: ECHO_BIT}
    reports = [(len(f), erx.good(len(f)) | bits[a]) for f, (a, _) in zip(frames, out)]
    return reports, [r for _, r in out if r is not None]


def check(trace, loom, frames):
    reports, replies = expect(frames)
    assert erx.results(loom, len(frames)) == reports
    got = trace.frames()
    assert len(got) == len(replies)
    for e, r in zip(got, replies):
        etx.check_frame(e, r)
    assert loom.pop(1, len(replies)) == [etx.GOOD] * len(replies)


def arp_for(tpa=IP, dst=P.BROADCAST):
    return P.with_fcs(P.arp_request(PC, PC_IP, tpa, dst=dst))


def ping_to(data, dst_mac=MAC, dst_ip=IP, seq=1, **ip):
    return P.with_fcs(P.ping(dst_mac, PC, PC_IP, dst_ip, 0x0001, seq, data, **ip))


#: 32 data bytes, as Windows ping sends ("abcdefghijklmnopqrstuvwabcdefghi").
WIN_DATA = bytes(b"abcdefghijklmnopqrstuvw"[i % 23] for i in range(32))


def test_ethping_arp_request_answered(backend):
    """A broadcast ARP request for the station's address (60 bytes padded,
    64 with the FCS): reported with answer 1, and the reply on TD+/TD-, byte
    for byte the model's (op 2, sender and target swapped, our MAC as
    sender, to the requester), FCS included."""
    f = arp_for()
    trace, loom = play(backend, [f])
    check(trace, loom, [f])
    (e,) = trace.frames()
    assert e.payload[0:6] == PC and e.payload[6:12] == MAC
    assert e.payload[20:22] == b"\x00\x02"


def test_ethping_ping_answered(backend):
    """An ICMP echo request with 32 data bytes (78 bytes with the FCS):
    reported with answer 2, and the echo reply byte for byte the model's:
    MACs and IPs swapped, type 0, IPv4 checksum unchanged and right, ICMP
    checksum right by a full RFC 1071 sum, FCS included."""
    f = ping_to(WIN_DATA)
    trace, loom = play(backend, [f])
    check(trace, loom, [f])
    (e,) = trace.frames()
    r = e.payload
    assert r[34] == P.ICMP_ECHO_REPLY and r[24:26] == f[24:26]
    assert P.ones_sum(r[14:34]) == 0xFFFF and P.ones_sum(r[34:]) == 0xFFFF


@model_only("one more frame of control flow; the RTL scenarios cover the receive, filter and send paths")
def test_ethping_other_mac_ignored(backend):
    """A ping to our IP but another unicast MAC, then an ARP request sent to
    another MAC: both reported with answer 0, nothing sent; a ping to us
    after them is answered."""
    other = bytes.fromhex("02404c4f4f4e")
    fs = [ping_to(WIN_DATA, dst_mac=other), arp_for(dst=other), ping_to(WIN_DATA, seq=2)]
    trace, loom = play(backend, fs)
    check(trace, loom, fs)


@model_only("control flow on the model; the RTL ping scenario covers the IP path")
def test_ethping_other_ip_ignored(backend):
    """A ping and an ARP request to another IP on the same subnet: reported,
    not answered."""
    other = bytes([192, 168, 7, 3])
    fs = [ping_to(WIN_DATA, dst_ip=other), arp_for(tpa=other)]
    trace, loom = play(backend, fs)
    check(trace, loom, fs)
    assert trace.frames() == []


@model_only("control flow on the model")
def test_ethping_bad_fcs_dropped(backend):
    """A ping with one bit flipped in its data and the FCS left as it was:
    reported with ERR and FCSOK clear, not answered; a good one after it is."""
    bad = bytearray(ping_to(WIN_DATA))
    bad[50] ^= 4
    ok = ping_to(WIN_DATA, seq=2)
    trace, loom = play(backend, [bytes(bad), ok])
    (l1, s1), (l2, s2) = erx.results(loom, 2)
    assert l1 == len(bad) and s1 & erx.ERR and not s1 & erx.FCSOK and not s1 & 0x6000
    assert (l2, s2) == (len(ok), erx.good(len(ok)) | ECHO_BIT)
    (e,) = trace.frames()
    etx.check_frame(e, respond(ok)[1])


def data_for(hc):
    """32 data bytes whose echo request carries ICMP checksum ``hc``: the
    first four bytes are searched, the rest zero (built by the model)."""
    for k in range(1 << 17):
        d = k.to_bytes(4, "big") + bytes(28)
        if int.from_bytes(P.icmp_echo(0x0001, 1, d)[2:4], "big") == hc:
            return d
    raise AssertionError(hex(hc))


@model_only("checksum arithmetic on the model; the RTL ping scenario runs the same code")
def test_ethping_checksum_end_around_carry(backend):
    """RFC 1624: request checksums 0xF800 (~HC + ~m crosses 0xFFFF: the
    end-around carry gives 0x0001), 0xF7FF (no carry; Eqn. 3 gives +0,
    0x0000, where adding 0x0800 to HC would give -0, 0xFFFF, which a full
    RFC 1071 sum never gives) and 0x0000. Each reply's checksum is checked
    against a full sum by the model and the reply byte for byte."""
    cases = {0xF800: 0x0001, 0xF7FF: 0x0000, 0x0000: 0x0800}
    fs = [ping_to(data_for(hc)) for hc in cases]
    for f, (hc, want) in zip(fs, cases.items()):
        assert f[36:38] == hc.to_bytes(2, "big")
        _, r = respond(f)
        assert r[36:38] == want.to_bytes(2, "big")
        assert P.eqn3(hc, 0x0800, 0) == want and P.ones_sum(r[34:]) == 0xFFFF
    trace, loom = play(backend, fs)
    check(trace, loom, fs)
    assert [e.payload[36:38] for e in trace.frames()] == \
        [w.to_bytes(2, "big") for w in cases.values()]


@model_only("control flow on the model")
def test_ethping_other_frames_dropped(backend):
    """Reported, not answered: an IPv4 header with a bad checksum, a
    fragment (MF set), IPv4 with options (IHL 6), a UDP datagram, an ICMP
    echo reply, an ARP reply, another EtherType, and a ping longer than MAXB
    (TRUNC). A broadcast ping to our IP after them is answered."""
    hdr_bad = bytearray(ping_to(WIN_DATA))
    hdr_bad[24] ^= 1
    hdr_bad = P.with_fcs(bytes(hdr_bad[:-4]))
    frag = ping_to(WIN_DATA, flags_frag=0x2000)
    opts = bytearray(ping_to(WIN_DATA)[:-4])
    opts[14] = 0x46
    opts = P.with_fcs(bytes(opts))
    udp = ping_to(WIN_DATA, proto=17)
    reply = P.with_fcs(MAC + PC + b"\x08\x00" + P.ipv4(PC_IP, IP, P.icmp_echo(1, 1, WIN_DATA, typ=0)))
    arp_reply = P.with_fcs(P.arp_request(PC, PC_IP, IP, dst=MAC, op=2))
    other = P.with_fcs(MAC + PC + b"\x86\xdd" + bytes(46))
    big = ping_to(bytes(MAXB - 42 - 4 + 2))
    last = ping_to(WIN_DATA, dst_mac=P.BROADCAST, seq=9)
    fs = [hdr_bad, frag, opts, udp, reply, arp_reply, other, big, last]
    for f in fs[:-1]:
        assert respond(f)[0] == P.ANSWER_NONE
    trace, loom = play(backend, fs, gap_ps=60_000_000)
    got = erx.results(loom, len(fs))
    assert got[:-2] == [(len(f), erx.good(len(f))) for f in fs[:-2]]
    assert got[-2][1] & erx.ERR and got[-2][1] & 0x1000 and not got[-2][1] & 0x6000
    assert got[-1] == (len(last), erx.good(len(last)) | ECHO_BIT)
    (e,) = trace.frames()
    etx.check_frame(e, respond(last)[1])


@model_only("timing of the drop path on the model; about 130 k clocks of line")
def test_ethping_dropped_frame_then_ping_at_the_minimum_gap(backend):
    """The longest path that drops (an IPv4 frame failing only its header
    checksum, after the ten-word sum) followed by a ping at 802.3's
    minimum gap, 96 bit times: thread 0 is back at the receiver's FIFO before
    it fills, so the ping is kept whole (no OVFL) and answered."""
    bad = bytearray(ping_to(WIN_DATA)[:-4])
    bad[24] ^= 1
    bad = P.with_fcs(bytes(bad))
    ok = ping_to(WIN_DATA, seq=2)
    bench, board, trace, loom = boot(backend)
    line = erx.noisy(72)
    line.frame(bad, jitter_ps=erx.J135).gap()
    line.frame(ok, jitter_ps=erx.J135).idle(150_000_000)
    erx.play(bench, board, line, loom)
    check(trace, loom, [bad, ok])


@model_only("three frames and two replies: about 400 k clocks")
def test_ethping_ping_during_a_reply_dropped(backend):
    """Ping A; ping B at the minimum gap after it, while thread 0 builds A's
    reply and the buffer is thread 1's: B is drained and dropped whole, with
    no report; ping C after A's reply is reported good (what B left in the
    FIFO's sticky errors was cleared) and answered."""
    a, b, c = (ping_to(WIN_DATA, seq=s) for s in (1, 2, 3))
    bench, board, trace, loom = boot(backend)
    line = erx.noisy(73)
    line.frame(a, jitter_ps=erx.J135).gap()
    line.frame(b, jitter_ps=erx.J135).idle(150_000_000)
    line.frame(c, jitter_ps=erx.J135).idle(150_000_000)
    erx.play(bench, board, line, loom)
    check(trace, loom, [a, c])
