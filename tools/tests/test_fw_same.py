"""L3 for the NOAA SAME / EAS programs, on the model and the RTL.

``firmware/same_enc.loom`` (TX = OUT0) sends the preamble and a header from
the host three times with the pauses, or NNNN three times, as a square
wave; ``firmware/same_dec.loom`` (RX = IN0) reads the bursts back, votes
the three header copies and reports. The references are
``tools.protomodels.same``: its ideal edge list (``message_edges``) and its
receiver (``demodulate``) judge the encoder, its ``EdgeSource`` feeds the
decoder, and its ``vote`` is NWSI 10-1712 B.3.

Expected values come from the specifications (the model's docstring: 47
CFR 11.31 and NWS Instruction 10-1712), never from what the model or the
RTL did: a bit 1.92 ms (+-1 us), four half-cycle pairs of 240 us (2083 1/3
Hz) for a 1 and three of 320 us (1562.5 Hz) for a 0, LSB first, sixteen
bytes of 0xAB first, the one-second pause +-5 %.

Time. The programs count ticks of 1/24 bit (the encoder) and 1/192 bit (the
decoder); the tick is the only thing that sets the rate. At the signed-off
45.45 MHz a real encoder tick is TICK_INT 3636 (80.000 us exactly) and a bit
87 264 clocks, so one burst is about 40 M clocks: no simulator here runs
that. So the scenarios run on scaled time: the encoder at TICK_INT 27 (its
proved floor), a bit in 648 clocks, the waveform in ticks the same as the
real one; that is also exactly the real rate on a 337.5 kHz board, which is
how the real-rate model scenario reads it (real 1.92 ms bits and one-second
pauses, every edge on its exact clock). One more model scenario runs the
first bits at 45.45 MHz with the real TICK_INT 3636. The RTL runs a
shortened header (five bytes) with one-unit pauses, stated per scenario.

Every body here is named ``test_same_*``: test/test_fw.py collects the
bodies of all modules into one namespace.
"""

import pytest

from tools.loomasm import assemble_file, assemble_text
from tools.loomisa import REPO, load
from tools.protomodels import same as S
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
IMEM = 512
ENC_UNIT = 250                      # ticks a pause unit (the encoder's header)
EOM_FLAG = 0x8000                   # command bit 15: NNNN (the header)
WXR_RWT = S.Header("WXR", "RWT", ("037183",), "0030", "3581200", "KRAH/NWS")


class Board:
    """A clock and the encoder's TICK_INT on it (TICK_FRAC 0)."""

    def __init__(self, name, clock_hz, tick):
        self.name, self.clock_hz, self.tick = name, float(clock_hz), tick

    @property
    def unit_s(self):                       # one encoder tick, 1/24 bit
        return self.tick / self.clock_hz

    def __repr__(self):
        return self.name


SCALED = Board("scaled", 45_450_000, 27)    # 45.45 MHz, a bit in 648 clocks
REAL_SLOW = Board("337kHz", 337_500, 27)    # the same clocks, read as real time
REAL_4545 = Board("45MHz", 45_450_000, 3636)  # the real tick at 45.45 MHz


def program(name, thread=0):
    """A program from ``firmware/``, moved to ``thread`` if asked."""
    path = FIRMWARE / (name + ".loom")
    if thread == 0:
        return assemble_file(path, isa=ISA, strict=True)
    text = path.read_text(encoding="utf-8")
    assert text.count(".thread 0") == 1
    text = text.replace(".thread 0", ".thread %d" % thread)
    return assemble_text(text, name + ".loom", isa=ISA, imem_words=IMEM, strict=True)


def new_bench(backend):
    """FIFOs, the deadline latch and the data memory; the RTL has them all."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD", "DMEM"), imem_words=IMEM)
    return backend.bench()


def start(backend, bench, loads, ticks):
    """Load ``[(program, thread)]``, give thread t TICK_INT ``ticks[t]``, run."""
    loom = backend.loom(bench, isa=ISA)
    words = {}
    for prog, _ in loads:
        words.update(prog.words)
    loom.load(words)
    for _, thread in loads:
        loom.write_csr(thread, "TICK_INT", ticks[thread])
        loom.write_csr(thread, "TICK_FRAC", 0)
    loom.run([thread for _, thread in loads])
    return loom


def enc_command(payload, pause_units, eom=False):
    """The encoder's INQ words (its header): the command, then the header
    two bytes a word, the first in bits 7:0."""
    assert 1 <= pause_units < 64 and len(payload) < 256
    cmd = (EOM_FLAG if eom else 0) | pause_units << 8 | (0 if eom else len(payload))
    if eom:
        return [cmd]
    data = bytes(payload) + bytes(len(payload) % 2)
    return [cmd] + [data[i] | data[i + 1] << 8 for i in range(0, len(data), 2)]


# ----------------------------------------------------------------- encoder
def enc_setup(backend, board):
    bench = new_bench(backend)
    rec = bench.add(S.EdgeRecorder("OUT0"))
    loom = start(backend, bench, [(program("same_enc"), 0)], {0: board.tick})
    return bench, loom, rec


def message_clocks(board, payloads, pause_units):
    """Clocks from the command to the done word: one unit, the bursts, and
    a pause after each (the header)."""
    bits = sum(8 * len(S.burst(p)) for p in payloads)
    ticks = ENC_UNIT * (1 + 3 * pause_units) + S.UNITS * bits
    return ticks * board.tick


def check_enc(rec, board, payloads, pause_units):
    """The encoder's pin against the specification. Every edge on the exact
    clock of the ideal wave (``message_edges``: the tones as whole half-cycles
    of 1/24 bit, LSB first, the preamble first, continuous phase) for this
    board's tick; the reference receiver reads every burst back; the bit
    time, the tones and the pauses in seconds on this board. Returns the
    measured ``(bit_s, mark_half_s, space_half_s, pauses_s)``."""
    edges = rec.edges
    assert edges and edges[0][1] == 1
    c0 = edges[0][0]
    ideal = S.message_edges(payloads, pause_units * ENC_UNIT)
    want = [(c0 + u * board.tick, v) for u, v in ideal]
    assert edges == want, next((i, e, w) for i, (e, w) in
                               enumerate(zip(edges + [None] * len(want), want))
                               if e != w)
    times = [c / board.clock_hz for c, _ in edges]
    bit_s = S.UNITS * board.unit_s
    got = S.demodulate(times, bit_s)
    assert [b.data for b in got] == [bytes(p) for p in payloads]
    # measured on the pin: every half-period is a mark or a space half
    halves = sorted({round(b - a, 12) for a, b in zip(times, times[1:])
                     if b - a < 2 * bit_s})
    mark_s, space_s = halves[0], halves[1]
    assert len(halves) == 2
    scale = bit_s / S.BIT_S                 # 1.0 on a real-rate board
    assert abs(mark_s - 0.5 / S.MARK_HZ * scale) < 1e-12
    assert abs(space_s - 0.5 / S.SPACE_HZ * scale) < 1e-12
    pauses = [b.start_s - a.end_s for a, b in zip(got, got[1:])]
    for p in pauses:
        assert abs(p - pause_units * ENC_UNIT * board.unit_s) < 1e-12
    return bit_s, mark_s, space_s, pauses


def test_same_enc_header(backend):
    """Shortened header (RTL budget): the five bytes "ZCZC-" (odd, so the
    last word is half used), one-unit pauses (250 ticks; 20 ms real), three
    bursts, every edge exact, then the command word back on OUTQ."""
    bench, loom, rec = enc_setup(backend, SCALED)
    payload = b"ZCZC-"
    loom.push(0, enc_command(payload, 1))
    bench.step(message_clocks(SCALED, [payload] * 3, 1) + 200)
    assert loom.pop_available(0) == [enc_command(payload, 1)[0]]
    check_enc(rec, SCALED, [payload] * 3, 1)
    assert loom.badop() == 0


def test_same_enc_preamble_start(backend):
    """The gate-level candidate (short: 17 k clocks): an NNNN command with
    a one-unit pause; the first edge one unit (250 ticks) after the
    command's pop (the header), then the first two preamble bytes, 0xAB
    0xAB LSB first, every edge on its exact clock of the ideal wave
    (TICK_INT 27)."""
    bench, loom, rec = enc_setup(backend, SCALED)
    loom.push(0, enc_command(b"", 1, eom=True))
    pushed = bench.cycle
    bench.step((ENC_UNIT + 2 * 8 * S.UNITS) * SCALED.tick + 400)
    ideal = S.burst_edges(S.bits_of(S.PREAMBLE[:2]))
    c0 = rec.edges[0][0]
    assert c0 - pushed <= ENC_UNIT * SCALED.tick + 200       # one unit after the pop
    assert rec.edges[:len(ideal)] == [(c0 + u * SCALED.tick, v) for u, v in ideal]
    assert loom.badop() == 0


@model_only("three 20-byte bursts, 0.34 M clocks; the RTL runs the header "
            "path in test_same_enc_header and NNNN shares every line after it")
def test_same_enc_eom(backend):
    """NNNN (command bit 15, no header words): three bursts of the preamble
    and "NNNN", every edge exact, then the command word back."""
    bench, loom, rec = enc_setup(backend, SCALED)
    cmd = enc_command(b"", 2, eom=True)
    loom.push(0, cmd)
    bench.step(message_clocks(SCALED, [S.EOM] * 3, 2) + 200)
    assert loom.pop_available(0) == cmd
    check_enc(rec, SCALED, [S.EOM] * 3, 2)
    assert loom.badop() == 0


@model_only("a whole message at the real rate, 3.2 M clocks, 55 s on the model")
def test_same_enc_real_rate(backend):
    """A whole real message at the real rate (the 337.5 kHz board, TICK_INT
    27: a tick 80 us): the NWS weekly test header of the example below (42
    bytes) three times with one-second pauses (50 units), then NNNN three
    times. Every edge on its exact clock; bit 1.92 ms within +-1 us, the
    tones 2083 1/3 and 1562.5 Hz, every pause one second within +-5 %."""
    bench, loom, rec = enc_setup(backend, REAL_SLOW)
    header = S.build(WXR_RWT)
    loom.push(0, enc_command(header, 50))
    bench.step(message_clocks(REAL_SLOW, [header] * 3, 50) + 200)
    assert loom.pop_available(0) == [enc_command(header, 50)[0]]
    loom.push(0, enc_command(b"", 50, eom=True))
    bench.step(message_clocks(REAL_SLOW, [S.EOM] * 3, 50) + 200)
    assert len(loom.pop_available(0)) == 1
    hdr_edges = [e for e in rec.edges]
    split = next(i for i, (c, _) in enumerate(hdr_edges)
                 if i and c - hdr_edges[i - 1][0] > 3 * S.BIT_S * REAL_SLOW.clock_hz
                 and i > len(hdr_edges) // 2)
    for part, payload in ((hdr_edges[:split], header), (hdr_edges[split:], S.EOM)):
        rec.edges = part
        bit_s, mark_s, space_s, pauses = check_enc(rec, REAL_SLOW, [payload] * 3, 50)
        assert abs(bit_s - S.BIT_S) <= S.BIT_TOL_S
        assert all(abs(p / S.PAUSE_S - 1) <= S.PAUSE_TOL for p in pauses)
    assert S.parse(header) == WXR_RWT
    assert loom.badop() == 0


@model_only("the first preamble byte at 45.45 MHz, 0.75 M clocks")
def test_same_enc_45mhz(backend):
    """At the signed-off 45.45 MHz with the real tick (TICK_INT 3636, 80.000
    us): the first preamble byte, 0xAB LSB first (1,1,0,1,0,1,0,1), every
    edge on its exact clock of the ideal wave, a bit 87 264 clocks = 1.92 ms."""
    bench, loom, rec = enc_setup(backend, REAL_4545)
    loom.push(0, enc_command(b"", 50, eom=True))
    bench.step((ENC_UNIT + S.UNITS * 8) * REAL_4545.tick + 100)
    c0 = rec.edges[0][0]
    ideal = S.burst_edges(S.bits_of(S.PREAMBLE[:1]))
    assert rec.edges[:len(ideal)] == [(c0 + u * 3636, v) for u, v in ideal]
    assert c0 + S.UNITS * 3636 == rec.edges[8][0]          # bit 1 starts
    assert abs(S.UNITS * REAL_4545.unit_s - S.BIT_S) <= S.BIT_TOL_S
    assert loom.badop() == 0


# ----------------------------------------------------------------- decoder
DEC_DIV = 4                         # decoder ticks per encoder tick (1/96 bit)
DEC_BIT = 2304                      # clocks a bit in the decoder scenarios
COPY2 = 0x140                       # the decoder's configuration (its header)
HDR_END, EOM_WORD = 0x100, 0x200    # its OUTQ words (header)


def edges_of(bursts, unit, gap_units, preamble=S.PREAMBLE, t0=2000):
    """``(cycle, level)`` for ``bursts`` sent with ``preamble``, each followed
    by ``gap_units`` of silence, ``unit`` clocks (1/24 bit) a unit."""
    edges, t = [], 0
    for b in bursts:
        bits = S.bits_of(preamble + b)
        edges += [(t0 + int(round((t + u) * unit)), v)
                  for u, v in S.burst_edges(bits)]
        t += len(bits) * S.UNITS + gap_units
    return edges, t0 + int(round(t * unit))


def dec_run(backend, bursts, preamble=S.PREAMBLE, gap_units=48, scale=1.0):
    """The decoder on thread 0 at a bit of DEC_BIT clocks, fed ``bursts``
    by an EdgeSource on IN0; returns ``(words, loom)``, OUTQ drained every
    byte's time (the header asks the host to keep up). ``scale`` stretches
    the source's time (1.05: every tone and the bit rate 5 % slow)."""
    bench = new_bench(backend)
    unit = DEC_BIT // S.UNITS
    loom = start(backend, bench, [(program("same_dec"), 0)], {0: unit // DEC_DIV})
    loom.push(0, [COPY2])
    edges, end = edges_of(bursts, unit * scale, gap_units, preamble,
                          t0=bench.cycle + 2000)
    src = bench.add(S.EdgeSource("IN0", edges))
    got = []
    while bench.cycle < end + 2 * DEC_BIT:
        bench.step(8 * DEC_BIT)
        got += loom.pop_available(0)
    assert src.done
    return got, loom


def flip(data, index, mask):
    out = bytearray(data)
    out[index] ^= mask
    return bytes(out)


def test_same_dec_votes_bit_by_bit(backend):
    """Shortened bursts (RTL budget): two preamble bytes and the four bytes
    "ZCZC" (the decoder hunts for 0xAB, so two are enough to align), three
    copies, no two identical: copy 1 has bit 1 of byte 0 flipped, copy 3 bit
    6 of byte 3, copy 2 bit 0 of byte 3 as well. NWSI B.3's bit-by-bit two
    of three gives "ZCZC" back, then 0x104."""
    good = b"ZCZC"
    copies = [flip(good, 0, 0x02), flip(good, 3, 0x01), flip(good, 3, 0x40)]
    assert len(set(copies)) == 3 and good not in copies
    assert S.vote(copies) == good
    words, loom = dec_run(backend, copies, preamble=S.PREAMBLE[:2])
    assert words == list(good) + [HDR_END | len(good)]
    assert loom.badop() == 0


@model_only("two short bursts a case, 0.2 M clocks each")
@pytest.mark.parametrize("scale", [0.95, 1.05])
def test_same_dec_rate_window(backend, scale):
    """The window the decoder meets: a source 5 % fast and 5 % slow in both
    tones and the bit rate (the specification asks only +-1 us in 1920 us,
    0.05 %, NWSI A.1.1.2): a mark half is 12 ticks and a space half 16
    against the threshold of 14, so +-5 % leaves a tick of margin each way.
    Shortened bursts as above, the same copies: "ZCZC" and 0x104."""
    good = b"ZCZC"
    copies = [flip(good, 0, 0x02), good, good]
    words, loom = dec_run(backend, copies, preamble=S.PREAMBLE[:2], scale=scale)
    assert words == list(good) + [HDR_END | len(good)]
    assert loom.badop() == 0


@model_only("three full bursts and three NNNN, 4.3 M clocks, 90 s on the model")
def test_same_dec_header_and_eom(backend):
    """A real header (the NWS weekly test, 42 bytes) three times, copy 2 with
    a byte wrong (two identical copies win, NWSI B.3), then NNNN three times
    with full preambles: the header's bytes, 0x100 | 42, then one 0x200
    (NWSI B.4: the first NNNN; the other two are not reported again)."""
    header = S.build(WXR_RWT)
    copies = [header, flip(header, 20, 0x7F), header]
    words, loom = dec_run(backend, copies + [S.EOM] * 3)
    assert words == list(header) + [HDR_END | 42, EOM_WORD]
    assert S.parse(bytes(words[:42])) == WXR_RWT
    assert loom.badop() == 0


# --------------------------------------------------------------- together
@model_only("a whole header and NNNN through both programs, 4.4 M clocks")
def test_same_together(backend):
    """The encoder on thread 0 (TICK_INT 96, a bit in 2304 clocks) and the
    decoder on thread 1 (0x080, TICK_INT 24), the bench's wire from OUT0 to
    IN0: the NWS weekly test header three times, then NNNN. The decoder
    reports the header (it parses back to the same fields), its end word and
    one end of message; the encoder's pin passes check_enc."""
    bench = new_bench(backend)
    rec = bench.add(S.EdgeRecorder("OUT0"))
    bench.add(S.Wire("OUT0", "IN0"))
    enc, dec = program("same_enc"), program("same_dec", thread=1)
    assert not set(enc.words) & set(dec.words)
    loom = start(backend, bench, [(enc, 0), (dec, 1)], {0: 96, 1: 24})
    loom.push(1, [COPY2])
    header = S.build(WXR_RWT)
    board = Board("scaled96", 45_450_000, 96)
    got, done = [], []
    for words, payload in ((enc_command(header, 1), header),
                           (enc_command(b"", 1, eom=True), S.EOM)):
        loom.push(0, words)
        left = message_clocks(board, [payload] * 3, 1) + 200
        while left > 0:
            n = min(left, 8 * DEC_BIT)
            bench.step(n)
            left -= n
            got += loom.pop_available(1)
        done += loom.pop_available(0)
    assert done == [enc_command(header, 1)[0], enc_command(b"", 1, eom=True)[0]]
    assert got == list(header) + [HDR_END | len(header), EOM_WORD]
    assert S.parse(bytes(got[:len(header)])) == WXR_RWT
    split = len(S.message_edges([header] * 3, ENC_UNIT))
    edges = rec.edges
    rec.edges = edges[:split]
    check_enc(rec, board, [header] * 3, 1)
    rec.edges = edges[split:]
    check_enc(rec, board, [S.EOM] * 3, 1)
    assert loom.badop() == 0


# ------------------------------------------------------ the reference itself
def test_same_reference_fields():
    """The header builder and parser hold every field to CFR 11.31 and NWSI
    A.2: the NWSI A.3 example's shape parses; bad fields are refused."""
    h = S.parse(b"ZCZC-WXR-TOR-039173-039051-139069+0030-1591829-KCLE/NWS-")
    assert h.locations == ("039173", "039051", "139069") and h.purge == "0030"
    assert S.build(h) == b"ZCZC-WXR-TOR-039173-039051-139069+0030-1591829-KCLE/NWS-"
    bad = [dict(org="NWS"), dict(event="XYZ"), dict(locations=()),
           dict(locations=("03718",)), dict(purge="0020"), dict(purge="0115"),
           dict(issued="3672400"), dict(sender="KRAH-NWS"),
           dict(locations=("037183",) * 32)]
    for change in bad:
        with pytest.raises(ValueError):
            S.build(S.Header(**{**WXR_RWT.__dict__, **change}))
    longest = S.build(S.Header(**{**WXR_RWT.__dict__,
                                  "locations": ("037183",) * 31}))
    assert len(S.burst(longest)) == S.MAX_BURST == 268     # NWSI A.1.2
    with pytest.raises(ValueError):
        S.parse(flip(S.build(WXR_RWT), 4, 0x80))           # eighth bit set


def test_same_reference_round_trip():
    """The ideal wave: a bit is exactly 4 mark or 3 space cycles (so 1.92 ms
    holds both tones whole), and the reference receiver reads it back."""
    assert abs(4 / S.MARK_HZ - S.BIT_S) < 1e-15
    assert abs(3 / S.SPACE_HZ - S.BIT_S) < 1e-15
    assert abs(S.BAUD - 520.83) < 0.01 and abs(S.MARK_HZ - 2083.3) < 0.05
    header = S.build(WXR_RWT)
    edges = S.message_edges([header, header, S.EOM], 12500)
    got = S.demodulate([u * S.BIT_S / S.UNITS for u, _ in edges])
    assert [b.data for b in got] == [header, header, S.EOM]
    assert S.vote([flip(header, 1, 1), header, flip(header, 9, 4)]) == header
