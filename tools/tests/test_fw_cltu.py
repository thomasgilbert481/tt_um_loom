"""L3 for the CCSDS telecommand CLTU programs, on the model and the RTL.

``firmware/cltu_tx.loom`` (DATA = OUT0, CLK = OUT1) sends the host's
frame as a CLTU on a synchronous NRZ-L line; ``firmware/cltu_rx.loom``
(DATA = IN0, CLK = IN1) searches for the start sequence, decodes the
codewords with single-error correction, derandomizes, and reports each
codeword until one is rejected (the tail). The references are
``tools.protomodels.cltu``: ``build`` (the CLTU of CCSDS 231.0-B-4) and
``receive`` (its 5.3 reception logic) judge the programs, and the Yamcs
test vectors (``YAMCS_BCH``, ``YAMCS_CLTU2``) check the model itself.

Expected values come from 231.0-B-4 and the Yamcs vectors, never from
what the model or the RTL did. 231.0 sets no bit rate and no line timing:
the line is Loom's choice (the programs' headers), so the timing checks
are the programs' own promise, a bit of exactly 2 * TICK_INT clocks with
the clock falling at its start, the data changing one slot (4 clocks)
later and the clock rising half a bit after the fall.

Time. The sender's tick is half a bit; the scenarios run at its proved
floor, TICK_INT 116 (a bit in 232 clocks, 195.9 kbit/s at the signed-off
45.45 MHz); one model scenario runs at TICK_INT 400. The RTL runs short
frames, stated per scenario.

Every body here is named ``test_cltu_*``: test/test_fw.py collects the
bodies of all modules into one namespace.
"""

import pytest

from tools.loomasm import assemble_file, assemble_text
from tools.loomisa import REPO, load
from tools.protomodels import cltu as C
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
IMEM = 512
HALF = 116                          # the sender's proved floor, clocks a half bit
R_FLAG = 0x8000


def program(name, thread=0):
    """A program from ``firmware/``, moved to ``thread`` if asked."""
    path = FIRMWARE / (name + ".loom")
    if thread == 0 or ".thread %d" % thread in path.read_text(encoding="utf-8"):
        return assemble_file(path, isa=ISA, strict=True)
    text = path.read_text(encoding="utf-8")
    assert text.count(".thread 0") == 1
    text = text.replace(".thread 0", ".thread %d" % thread)
    return assemble_text(text, name + ".loom", isa=ISA, imem_words=IMEM, strict=True)


def new_bench(backend):
    """FIFOs, the bit engine and the data memory; the RTL has them all."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "BE", "BEENC", "DMEM"),
                             imem_words=IMEM)
    return backend.bench()


def start(backend, bench, loads, ticks):
    """Load ``[(program, thread)]``, give thread t TICK_INT ``ticks[t]``, run."""
    loom = backend.loom(bench, isa=ISA)
    words = {}
    for prog, _ in loads:
        assert not set(words) & set(prog.words)
        words.update(prog.words)
    loom.load(words)
    for _, thread in loads:
        loom.write_csr(thread, "TICK_INT", ticks[thread])
        loom.write_csr(thread, "TICK_FRAC", 0)
    loom.run([thread for _, thread in loads])
    return loom


def tx_command(frame, acq, randomized):
    """The sender's INQ words: the command, then the frame two octets a
    word, the first in bits 7:0."""
    assert 1 <= len(frame) <= 256 and 0 <= acq < 64
    cmd = (R_FLAG if randomized else 0) | acq << 9 | (len(frame) & 0x1FF)
    data = bytes(frame) + bytes(len(frame) % 2)
    return [cmd] + [data[i] | data[i + 1] << 8 for i in range(0, len(data), 2)]


def tx_clocks(frame, acq, half=HALF):
    """An upper bound on the clocks from the command to the end of the
    tail: an idle octet a word and one more, acquisition, start, the
    codewords, the tail."""
    octets = (len(frame) + 1) // 2 + 2 + acq + 2 + 8 * -(-len(frame) // 7) + 8
    return octets * 16 * half + 2000


# ------------------------------------------------------------------ sender
def tx_setup(backend, half=HALF):
    bench = new_bench(backend)
    rec = bench.add(C.SyncRecorder("OUT0", "OUT1"))
    loom = start(backend, bench, [(program("cltu_tx"), 0)], {0: half})
    return bench, loom, rec


def check_line(rec, half):
    """The program's line promise: the clock falls every 2 * half clocks
    exactly and rises half a bit after each fall, and DATA changes only 4
    clocks after a fall (one slot)."""
    assert len(rec.rises) > 16
    assert {b - a for a, b in zip(rec.rises, rec.rises[1:])} == {2 * half}
    assert {b - a for a, b in zip(rec.falls, rec.falls[1:])} == {2 * half}
    assert {r - f for f, r in zip(rec.falls, rec.rises[1:])} == {half}
    falls = set(rec.falls)
    assert all(c - 4 in falls for c in rec.changes), rec.changes[:5]


def check_cltus(rec, sent, acqs):
    """Every CLTU on the line is ``C.build`` of its frame; before each,
    nothing but the alternating sequence (idle, then at least ``acq``
    octets of acquisition), and at least one idle octet after it."""
    bits = rec.bits
    start = C.bits_of(C.START.to_bytes(2, "big"))
    found = C.find_cltus(bits)
    assert found == [C.build(f, r) for f, r in sent]
    i = 0
    for cltu, acq in zip(found, acqs):
        j = next(k for k in range(i, len(bits)) if bits[k:k + 16] == start)
        pre = bits[i:j]
        assert len(pre) >= 8 * acq
        assert all(a != b for a, b in zip(pre, pre[1:]))      # alternating
        i = j + 8 * len(cltu)
        post = bits[i:i + 8]
        assert len(post) == 8 and post == [0, 1] * 4           # 7.5.2


def send(bench, loom, frames, half=HALF):
    """Push each ``(frame, acq, randomized)`` and run until its CLTU is out."""
    for frame, acq, rnd in frames:
        loom.push(0, tx_command(frame, acq, rnd))
        bench.step(tx_clocks(frame, acq, half))


def test_cltu_tx_yamcs_frame(backend):
    """The independent vector: Yamcs testCltu2's 36-octet frame, not
    randomized, two acquisition octets. The line carries exactly Yamcs's
    CLTU (start, six codewords with their parity octets, the fill 0x55 in
    the last, the tail), then idle."""
    bench, loom, rec = tx_setup(backend)
    send(bench, loom, [(C.YAMCS_FRAME2, 2, False)])
    assert C.find_cltus(rec.bits) == [C.YAMCS_CLTU2]
    check_cltus(rec, [(C.YAMCS_FRAME2, False)], [2])
    check_line(rec, HALF)
    assert loom.badop() == 0


def test_cltu_tx_randomized(backend):
    """Nine octets (two codewords, five fill octets), randomized, one
    acquisition octet: C.build's CLTU, and the 5.3 receiver reads the
    frame back."""
    frame = bytes.fromhex("1C0F00090001C0FFEE")
    bench, loom, rec = tx_setup(backend)
    send(bench, loom, [(frame, 1, True)])
    check_cltus(rec, [(frame, True)], [1])
    check_line(rec, HALF)
    got = C.receive(rec.bits)
    assert len(got) == 1 and got[0].data[:9] == frame
    assert [s for s, _ in got[0].blocks] == ["ok", "ok"]
    assert loom.badop() == 0


@model_only("a 256-octet frame and a second CLTU, 0.6 M clocks")
def test_cltu_tx_longest_frame(backend):
    """The longest frame the buffer holds (256 octets, 37 codewords),
    randomized, with 16 acquisition octets (231.0 7.2.2's preferred
    minimum), then at once a 7-octet frame (one codeword, no fill) not
    randomized: both CLTUs exact, idle between them."""
    big = bytes((i * 37 + 11) & 0xFF for i in range(256))
    small = b"LOOM-TC"
    bench, loom, rec = tx_setup(backend)
    send(bench, loom, [(big, 16, True)])   # push() polls INQ for room
    send(bench, loom, [(small, 0, False)])
    check_cltus(rec, [(big, True), (small, False)], [16, 0])
    check_line(rec, HALF)
    assert C.receive(rec.bits)[0].data[:256] == big
    assert C.receive(rec.bits, randomized=False)[1].data == small
    assert loom.badop() == 0


@model_only("a slower line, 0.1 M clocks")
def test_cltu_tx_slow_tick(backend):
    """TICK_INT 400 (a bit in 800 clocks, 56.8 kbit/s at 45.45 MHz): the
    same CLTU as at the floor, every bit exactly 800 clocks."""
    frame = bytes.fromhex("1C0F00090001C0")
    bench, loom, rec = tx_setup(backend, half=400)
    send(bench, loom, [(frame, 1, True)], half=400)
    check_cltus(rec, [(frame, True)], [1])
    check_line(rec, 400)
    assert loom.badop() == 0


# ---------------------------------------------------------------- receiver
RX_OK, RX_FIXED, RX_REJECT = 0x01, 0x03, 0x80
TAIL_SYNDROME = 0x43                # C.syndrome(C.TAIL), checked below


def parse_reports(words):
    """OUTQ words -> [("ok" | "corrected", 7 octets) or ("rejected", s)]."""
    out, i = [], 0
    while i < len(words):
        w = words[i]
        if w & RX_REJECT:
            assert w >> 8 == 0
            out.append(("rejected", w & 0x7F))
            i += 1
            continue
        assert (w & 0xFF) in (RX_OK, RX_FIXED) and i + 4 <= len(words)
        info = b"".join(x.to_bytes(2, "big") for x in words[i + 1:i + 4])
        out.append(("ok" if w & 0xFF == RX_OK else "corrected",
                    info + bytes([w >> 8])))
        i += 4
    return out


def expected_reports(bits, randomized):
    """What 231.0 5.3 says a SEC receiver reports for ``bits``."""
    out = []
    for cltu in C.receive(bits, "SEC", randomized):
        out += list(cltu.blocks)
        if cltu.end_syndrome is not None:
            out.append(("rejected", cltu.end_syndrome))
    return out


def rx_run(backend, bits, randomized, half=HALF):
    """cltu_rx on thread 1, fed ``bits`` by a SyncSource (IN0 data, IN1
    clock, a bit every 2 * half clocks); OUTQ drained every 16 bits."""
    bench = new_bench(backend)
    loom = start(backend, bench, [(program("cltu_rx"), 1)], {1: 1})
    loom.push(1, [1 if randomized else 0])
    src = bench.add(C.SyncSource("IN0", "IN1", bits, half, bench.cycle + 500))
    words = []
    while bench.cycle < src.end_cycle + 8 * half:
        bench.step(32 * half)
        words += loom.pop_available(1)
    return parse_reports(words), loom


def flip(bits, *where):
    out = list(bits)
    for i in where:
        out[i] ^= 1
    return out


def test_cltu_rx_single_errors(backend):
    """The gate-level candidate (2.03 ms simulated on the RTL). Nine
    octets, randomized, one acquisition octet, three single errors:
    in the start sequence (bit 3; SEC allows one, 5.3 note 1), in codeword
    0's information (bit 21) and in codeword 1's parity (P'2). Both
    codewords are reported corrected, the frame comes back, then the
    tail's rejection with its syndrome."""
    frame = bytes.fromhex("1C0F00090001C0FFEE")
    bits = C.line_bits(frame, True, acq=1)
    s = 8                                       # the start sequence's first bit
    bits = flip(bits, s + 3, s + 16 + 21, s + 16 + 64 + 56 + 2)
    want = expected_reports(bits, True)
    assert [k for k, _ in want] == ["corrected", "corrected", "rejected"]
    assert want[-1] == ("rejected", TAIL_SYNDROME)
    got, loom = rx_run(backend, bits, True)
    assert got == want
    assert (want[0][1] + want[1][1])[:9] == frame
    assert loom.badop() == 0


@model_only("a 21-octet frame at the floor, 0.2 M clocks")
def test_cltu_rx_rate_floor(backend):
    """The receiver's floor: a sender's half bit of 100 clocks (a bit in
    200, 227 kbit/s at 45.45 MHz) with the longest path every codeword
    (one error in the seventh octet: the table, then the last branch of
    the correction): three corrected codewords and the tail. (A half bit
    of 96 loses bits; the header gives both.)"""
    frame = bytes(range(1, 22))
    bits = C.line_bits(frame, True, acq=1)
    bits = flip(bits, *[8 + 16 + 64 * k + 50 for k in range(3)])
    want = expected_reports(bits, True)
    assert [k for k, _ in want] == ["corrected"] * 3 + ["rejected"]
    got, loom = rx_run(backend, bits, True, half=100)
    assert got == want and b"".join(i for _, i in want[:3]) == frame
    assert loom.badop() == 0


@model_only("the Yamcs CLTU through the receiver, 0.15 M clocks")
def test_cltu_rx_yamcs_cltu(backend):
    """Yamcs testCltu2's CLTU, not randomized (configuration 0), after 16
    acquisition octets: six clean codewords, the frame and its fill, then
    the tail."""
    bits = C.bits_of(bytes([C.ALT]) * 16 + C.YAMCS_CLTU2 + bytes([C.ALT]))
    got, loom = rx_run(backend, bits, False)
    assert got == expected_reports(bits, False)
    assert [k for k, _ in got] == ["ok"] * 6 + ["rejected"]
    data = b"".join(i for _, i in got[:6])
    assert data == C.YAMCS_FRAME2 + bytes([C.FILL]) * 6
    assert loom.badop() == 0


@model_only("two CLTUs and a rejection, 0.15 M clocks")
def test_cltu_rx_double_error_and_next_cltu(backend):
    """Two CLTUs, randomized, back to back with one idle octet (PLOP-2):
    the first has two errors in its second codeword, which is rejected
    (an even syndrome: two errors detected, 3.5), so its first codeword
    is reported, then the rejection, and the search resumes at the end of
    that codeword (E4); its tail goes by in SEARCH. The second CLTU, with
    two errors in its start sequence, is not found (one allowed); the
    third is clean and reported in full."""
    f1, f2, f3 = bytes(range(14)), b"SECOND-", b"THIRD!!"
    b1 = C.line_bits(f1, True, acq=1)
    b1 = flip(b1, 8 + 16 + 64 + 3, 8 + 16 + 64 + 40)
    b2 = flip(C.line_bits(f2, True, acq=1), 8, 9)
    b3 = C.line_bits(f3, True, acq=1)
    bits = b1 + b2 + b3
    want = expected_reports(bits, True)
    got, loom = rx_run(backend, bits, True)
    assert got == want
    rej = want[1]
    assert rej[0] == "rejected" and bin(rej[1]).count("1") % 2 == 0
    assert [k for k, _ in want] == ["ok", "rejected", "ok", "rejected"]
    assert want[0][1] == f1[:7] and want[2][1] == f3
    assert loom.badop() == 0


# --------------------------------------------------------------- together
def test_cltu_together(backend):
    """cltu_tx on thread 0 (TICK_INT 116, a bit
    in 232 clocks) and cltu_rx on thread 1, the bench's wires from OUT0
    and OUT1 to IN0 and IN1: an 8-octet frame, randomized, one
    acquisition octet. The receiver reports two clean codewords (the
    frame and six fill octets, derandomized as 3.4.3's note says) and the
    tail's rejection; the sender's line passes check_line."""
    frame = b"\x18\x01\xC0\x00\x00\x07\x2A\x55"
    bench = new_bench(backend)
    rec = bench.add(C.SyncRecorder("OUT0", "OUT1"))
    bench.add(C.Wire("OUT0", "IN0"))
    bench.add(C.Wire("OUT1", "IN1"))
    loom = start(backend, bench, [(program("cltu_tx"), 0),
                                  (program("cltu_rx"), 1)], {0: HALF, 1: 1})
    loom.push(1, [1])
    loom.push(0, tx_command(frame, 1, True))
    words, left = [], tx_clocks(frame, 1)
    while left > 0:
        bench.step(32 * HALF)
        left -= 32 * HALF
        words += loom.pop_available(1)
    got = parse_reports(words)
    assert got == expected_reports(rec.bits, True)
    assert [k for k, _ in got] == ["ok", "ok", "rejected"]
    assert got[2] == ("rejected", TAIL_SYNDROME)
    assert (got[0][1] + got[1][1])[:8] == frame
    check_cltus(rec, [(frame, True)], [1])
    check_line(rec, HALF)
    assert loom.badop() == 0


# ------------------------------------------------------ the reference itself
def test_cltu_reference_vectors():
    """The model against 231.0 and Yamcs: 6.2's first 40 sequence bits;
    Yamcs testBch's four parity octets and testCltu2's whole CLTU; the
    tail is 64 bits and rejected (its syndrome odd but no single error's,
    5.2.4.1 "a non-correctable pattern"); every single error is corrected
    and every double one detected in SEC (3.5)."""
    assert "".join(map(str, C.btg(40))) == C.BTG_FIRST40
    assert C.btg(255 + 40)[255:] == C.btg(40)                # period 255
    assert all(C.encode_block(b[:7]) == b for b in C.YAMCS_BCH)
    assert C.build(C.YAMCS_FRAME2, randomized=False) == C.YAMCS_CLTU2
    assert C.receive(C.bits_of(C.YAMCS_CLTU2), randomized=False)[0].data \
        == C.YAMCS_FRAME2 + bytes([C.FILL]) * 6
    assert len(C.TAIL) * 8 == 64 and C.syndrome(C.TAIL) == TAIL_SYNDROME
    assert C.decode_block(C.TAIL)[0] == "rejected"
    block = C.encode_block(b"CCSDS-1")
    bits = C.bits_of(block)
    for i in range(63):
        assert C.decode_block(C.bytes_of(flip(bits, i))) == ("corrected", b"CCSDS-1")
        assert C.decode_block(C.bytes_of(flip(bits, i)), "TED")[0] == "rejected"
        for j in range(i + 1, 63, 7):
            assert C.decode_block(C.bytes_of(flip(bits, i, j)))[0] == "rejected"
    assert C.decode_block(C.bytes_of(flip(bits, 63))) == ("ok", b"CCSDS-1")  # F0


def test_cltu_rx_table_matches_the_model():
    """cltu_rx.loom's table words are C.sec_table(), at the label TBL."""
    prog = program("cltu_rx")
    base = prog.symbols["TBL"]
    assert [prog.words[base + i] for i in range(32)] == C.sec_table()


def test_cltu_programs_fit_together():
    """126 + 158 words, no overlap, threads 0 and 1; the sender's buffer
    (0x180 to 0x1FF) is clear of both."""
    tx, rx = program("cltu_tx"), program("cltu_rx")
    assert len(tx.words) == 126 and len(rx.words) == 158
    assert not set(tx.words) & set(rx.words)
    assert max(tx.words) < 0x080 and min(rx.words) == 0x080
    assert max(rx.words) < 0x180
