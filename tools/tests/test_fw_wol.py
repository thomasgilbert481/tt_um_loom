"""L3-WOL: ``firmware/eth_wol.loom``, a Wake-on-LAN listener, on the model and the RTL.

The program gets the station's MAC once through INQ[0] and then needs no
host: it receives every 10BASE-T frame with the Ethernet receiver (SEMANTICS
6.13), scans it for AMD's Magic Packet and sets WAKE (OUT2) when a good frame
addressed to it carries one. Frames come from ``tools/protomodels/wol.py``
(written from AMD's white paper 20213 and Wireshark's packet-wol.c) and go
on the line through ``test_fw_eth_rx``'s board and the 802.3 reference
transmitter, with link pulses and noise between them and +-13.5 ns of
jitter. Whether a frame wakes, and the offset reported, come from
``wol.find``, never from the program; LEN is the frame's length. Clock
40 MHz, as the other Ethernet programs (inside the 45.45 MHz sign-off).
"""

from __future__ import annotations

import zlib

from tools.loomasm import assemble
from tools.loomisa import REPO, load
from tools.protomodels import wol as W
from tools.protomodels.bench import Model, pad_of
from tools.tests import test_fw_eth_rx as erx
from tools.tests import test_fw_eth_tx as etx
from tools.tests.fw_backend import model_only

ISA = load()
IMEM = 512
SRC = (REPO / "firmware" / "eth_wol.loom").read_text()
WOL = assemble(SRC, isa=ISA, strict=True)
assert WOL.diagnostics == [], WOL.diagnostics
T, NCNT, SPILL = WOL.symbols["T"], WOL.symbols["NCNT"], WOL.symbols["SPILL"]

MAC = bytes.fromhex("02404c4f4f4d")  # the station (locally administered)
OTHER = bytes.fromhex("02404c4f4f4e")
PC = bytes.fromhex("021122334455")   # the sender
BCAST = b"\xff" * 6
PW = bytes.fromhex("c0ffee123456")   # a SecureOn password
CLEAR = 0x8000                       # INQ[1]: clear WAKE (the program's header)


def test_wol_layout():
    """Code, N and the table do not overlap: thread 0's quarter, thread 1's,
    the spill below N, the table (108 + 1 words with a password) from T."""
    used = set(WOL.words)
    assert max(a for a in used if a < 0x080) <= 0x07F
    assert max(used) < NCNT < T and T + 109 <= IMEM
    assert len(used) == 269


class Wake(Model):
    """WAKE (OUT2, ``uo_out[2]``): the cycles at which it changes."""

    def __init__(self):
        self.pad = pad_of("OUT2", ISA)
        self.level, self.edges = 0, []

    def observe(self, lines):
        v = lines.get(self.pad)
        if v != self.level:
            self.level = v
            self.edges.append((lines.cycle, v))


def boot(backend, mac=MAC, password=b"", period=10):
    """Both threads running, the MAC (and password) in INQ[0], link pulses
    every ``period`` units of 4 us."""
    if backend.name == "model":
        bench = backend.bench(features=("FIFO", "SETPD", "DMEM", "ETX", "ERX"),
                              imem_words=IMEM)
    else:
        bench = backend.bench()
    board = bench.add(erx.Board())
    trace = bench.add(etx.Trace())
    wake = bench.add(Wake())
    loom = backend.loom(bench, isa=ISA)
    loom.load(dict(WOL.words))
    loom.run([0, 1])
    pw = [1] + etx.words_of(password) if password else [0]
    loom.push(0, etx.words_of(mac) + pw)
    loom.push(1, [0x4000 | period])
    bench.step(4500)                 # the table: about 820 slots, 3,300 clocks
    return bench, board, trace, wake, loom


def line_of(frames, seed, gap_ps=150_000_000):
    """Link pulses and noise, then each frame, each followed by ``gap_ps`` of
    idle with a link pulse and noise in it. Returns the line and the line
    time at which each frame's last bit ended."""
    line = erx.noisy(seed)
    ends = []
    for f in frames:
        line.frame(f, jitter_ps=erx.J135)
        ends.append(line.t)
        line.idle(gap_ps // 2).nlp().noise(3).idle(gap_ps // 2)
    return line, ends


def reports(loom, n):
    """``n`` three-word reports (N, LEN, OFF) from OUTQ[0], no more."""
    got = loom.__dict__.setdefault("erx_words", [])
    got += loom.pop_available(0)
    assert len(got) == 3 * n, [hex(w) for w in got]
    loom.erx_words = []
    return [tuple(got[i:i + 3]) for i in range(0, len(got), 3)]


def expect(frames, mac=MAC, password=b""):
    """The model's verdicts: (N, LEN, OFF) of the first frame that wakes."""
    for i, f in enumerate(frames):
        off = W.find(f, mac, password)
        if off is not None:
            return [(i + 1, len(f), off)]
    return []


def run(backend, frames, seed, mac=MAC, password=b"", gap_ps=150_000_000):
    """Boot, play the frames, and check the reports and WAKE against the
    model: WAKE rises once, after the first waking frame's last bit (the FCS
    must be in before anything may wake), and stays up."""
    bench, board, trace, wake, loom = boot(backend, mac, password)
    line, ends = line_of(frames, seed, gap_ps)
    erx.play(bench, board, line, loom)
    want = expect(frames, mac, password)
    assert reports(loom, len(want)) == want
    if want:
        (n, _, _), = want
        assert len(wake.edges) == 1 and wake.edges[0][1] == 1
        assert (wake.edges[0][0] - board.at) * erx.T_PS > ends[n - 1]
    else:
        assert wake.edges == []
    assert loom.badop() == 0
    return bench, board, trace, wake, loom


def udp_magic(dst=BCAST, mac=MAC, pre=b"", post=b"", password=b"", port=9):
    return W.udp_frame(dst, PC, pre + W.pattern(mac, password) + post, port=port)


def ether_magic(dst=BCAST, mac=MAC, pre=b"", password=b""):
    return W.ether_frame(dst, PC, pre + W.pattern(mac, password))


def plain(n=46, dst=BCAST, seed=5):
    return W.ether_frame(dst, PC, bytes((seed + 7 * i) & 0xFF for i in range(n)), 0x88B5)


def test_wol_udp_broadcast_wakes(backend):
    """A frame with no pattern, then the Magic Packet in a UDP datagram to
    port 9, broadcast (AMD p. 4's last hop): WAKE rises after the second
    frame's FCS; the report is N = 2, its length, and the pattern at octet
    42 (14 + 20 IPv4 + 8 UDP)."""
    fs = [plain(), udp_magic()]
    assert W.find(fs[1], MAC) == 42
    run(backend, fs, seed=81)


def test_wol_ethertype_0842_unicast_wakes(backend):
    """ether-wake's form: EtherType 0x0842, sent to the station's own MAC,
    the pattern at octet 14 (the first octet scanned)."""
    f = ether_magic(dst=MAC)
    assert W.find(f, MAC) == 14
    run(backend, [f], seed=82)


def test_wol_other_mac_and_bad_fcs_do_not_wake(backend):
    """No WAKE and no report for: a broadcast Magic Packet for another MAC;
    our pattern in a frame unicast to another station; our pattern in a
    broadcast frame with one data bit flipped (bad FCS)."""
    bad = bytearray(udp_magic())
    bad[60] ^= 0x10
    fs = [udp_magic(mac=OTHER), udp_magic(dst=OTHER), bytes(bad)]
    assert [W.find(f, MAC) for f in fs] == [None] * 3
    run(backend, fs, seed=83)


@model_only("five frames of scan paths on the model; the RTL runs the odd alignment in the scenario after it")
def test_wol_alignment_and_restarts(backend):
    """The pattern split across the receiver's 16-bit words both ways (it
    starts at an odd octet, so every MAC copy straddles a word boundary),
    and the restarts of AMD p. 2's counter: a seventh FFh before the sync;
    a failed try (sync and 15 copies, then one wrong octet) right before
    the real one; a failed try that breaks inside a copy and runs straight
    into a new sync. Only the last frame wakes, N = 5."""
    near = W.SYNC + MAC * 15 + MAC[:3] + b"\x00"
    fs = [W.ether_frame(BCAST, PC, b"\x11" + W.pattern(OTHER)),
          W.ether_frame(BCAST, PC, near + b"\x22" * 9),
          W.ether_frame(BCAST, PC, W.SYNC + MAC * 15 + MAC[:5] + b"\x22" * 9),
          W.ether_frame(BCAST, PC, b"\x33" * 7 + W.SYNC + MAC * 15),
          W.ether_frame(BCAST, PC, b"\x44" + near[:-1] + b"\xff" + W.pattern(MAC))]
    assert [W.find(f, MAC) for f in fs] == [None] * 4 + [14 + 1 + len(near)]
    run(backend, fs, seed=84, gap_ps=100_000_000)


def test_wol_odd_alignment_after_extra_ffs_wakes(backend):
    """Seven FFh octets then the 16 copies, starting at octet 15 (odd): the
    pattern's last six FFh count, at octet 16; every copy straddles a word."""
    f = W.ether_frame(MAC, PC, b"\x55\xff" + W.pattern(MAC))
    assert W.find(f, MAC) == 16
    run(backend, [f], seed=85)


@model_only("address filter cases on the model")
def test_wol_multicast_wakes_and_header_not_scanned(backend):
    """A multicast destination (01:00:5E:00:00:FB, I/G set) is accepted;
    before it, a broadcast frame whose only pattern begins in the header
    (the source is FFh... and the type the first copy is not) does not
    count: octets 0..13 are not scanned (AMD p. 3: the data portion)."""
    hdr = W.ether_frame(BCAST, b"\xff" * 6, MAC * 16)        # sync in the source field
    mc = udp_magic(dst=bytes.fromhex("01005e0000fb"))
    assert W.find(hdr, MAC) is None and W.find(mc, MAC) == 42
    run(backend, [hdr, mc], seed=86)


@model_only("password cases on the model")
def test_wol_secureon_password(backend):
    """With a password set, the pattern without it, and with a wrong one,
    do not wake; with the right six octets after the 16th copy it does."""
    wrong = bytes.fromhex("c0ffee123457")
    fs = [udp_magic(), udp_magic(password=wrong), udp_magic(password=PW)]
    assert [W.find(f, MAC, PW) for f in fs] == [None, None, 42]
    run(backend, fs, seed=87, password=PW)


def test_wol_wake_latched_until_host_clears(backend):
    """A second Magic Packet while WAKE is up: counted, not reported, WAKE
    stays up. The host's 0x8000 in INQ[1] clears WAKE; the next Magic
    Packet sets it again and is reported with N = 3."""
    bench, board, trace, wake, loom = boot(backend)
    line, ends = line_of([ether_magic(), ether_magic()], seed=88, gap_ps=60_000_000)
    erx.play(bench, board, line, loom)
    f = ether_magic()
    assert reports(loom, 1) == [(1, len(f), 14)]
    assert [v for _, v in wake.edges] == [1]
    loom.push(1, [CLEAR])
    bench.step(1000)                 # thread 1 looks at INQ once per 4 us unit
    assert [v for _, v in wake.edges] == [1, 0]
    line2, _ = line_of([f], seed=89, gap_ps=60_000_000)
    erx.play(bench, board, line2, loom)
    assert reports(loom, 1) == [(3, len(f), 14)]
    assert [v for _, v in wake.edges] == [1, 0, 1]
    assert loom.badop() == 0


@model_only("a 1,518-octet frame and one at the minimum gap: about 140 k clocks")
def test_wol_long_busy_frame_then_one_at_the_minimum_gap(backend):
    """The scan keeps up with the line: a full-size frame (1,518 octets with
    the FCS) filled with the octets that cost the scan most (00 FFh pairs,
    runs of five FFh then the MAC's first octet, near misses: a sync and 15
    copies then a break), ending with the pattern on the last octet before
    the FCS. It wakes (N = 1, OFF = 1,518 - 4 - 102), which it could not had
    one word been lost: an overflow makes the frame an error. A second
    frame follows at 802.3's minimum gap of 96 bit times: it is counted
    (N reads 2 in memory) and, WAKE being latched, not reported."""
    unit = (b"\x00\xff" * 4 + b"\xff" * 5 + MAC[:1] + b"\x00\xff" + W.SYNC
            + MAC * 15 + MAC[:5] + b"\x01")
    body = (unit * 20)[:1500 - 102] + W.pattern(MAC)
    big = W.ether_frame(BCAST, PC, body, 0x88B5)
    assert len(big) == 1518 and W.find(big, MAC) == 1518 - 4 - 102
    nxt = ether_magic()
    bench, board, trace, wake, loom = boot(backend)
    line = erx.noisy(90)
    line.frame(big, jitter_ps=erx.J135).gap()
    line.frame(nxt, jitter_ps=erx.J135).idle(100_000_000)
    erx.play(bench, board, line, loom)
    assert reports(loom, 1) == [(1, 1518, 1518 - 106)]
    assert [v for _, v in wake.edges] == [1]
    loom.halt([0, 1])
    assert loom.read_imem(NCNT, 1) == [2]
    assert loom.badop() == 0


def forge(head, tail, fcs_value):
    """``head + X + tail`` with four octets X chosen so that the CRC-32 of
    the whole is ``fcs_value``. The CRC is affine in X over GF(2): solve
    the 32 x 32 system from the unit vectors by Gaussian elimination."""
    crc = lambda x: zlib.crc32(head + x.to_bytes(4, "little") + tail)
    base = crc(0)
    rows = [[crc(1 << i) ^ base, 1 << i] for i in range(32)]   # [image, preimage]
    pivots = []
    for bit in range(32):
        piv = next(r for r in rows if r[0] >> bit & 1)
        rows.remove(piv)
        for r in rows + pivots:
            if r[0] >> bit & 1:
                r[0] ^= piv[0]
                r[1] ^= piv[1]
        pivots.append(piv)
    x = 0
    for img, pre in pivots:                 # each pivot image is now one bit
        if (fcs_value ^ base) & img:
            x ^= pre
    assert crc(x) == fcs_value
    return head + x.to_bytes(4, "little") + tail


@model_only("a forged FCS on the model")
def test_wol_pattern_ending_in_the_fcs_does_not_wake(backend):
    """A good frame whose data ends with the sync, 15 copies and the MAC's
    first two octets, and whose FCS (forged by choosing four data octets)
    is the MAC's last four: the 102 octets are on the wire in a row, but
    the last four are the FCS, outside the data portion, so it must not
    wake. The same frame one octet longer, with the whole pattern in the
    data, wakes (N = 2)."""
    head = BCAST + PC + (0x88B5).to_bytes(2, "big") + bytes(range(8))
    tail = W.SYNC + MAC * 15 + MAC[:2]
    f = forge(head, tail, int.from_bytes(MAC[2:], "little"))
    f += zlib.crc32(f).to_bytes(4, "little")
    assert f[-102:] == W.pattern(MAC) and W.fcs_ok(f) and W.find(f, MAC) is None
    g = W.ether_frame(BCAST, PC, bytes(range(8)) + W.pattern(MAC), 0x88B5)
    assert W.find(g, MAC) == len(g) - 106
    run(backend, [f, g], seed=91)
