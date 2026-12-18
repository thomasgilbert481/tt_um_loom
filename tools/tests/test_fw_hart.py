"""L3 for ``firmware/hart_master.loom``, on the model and the RTL.

Thread 0 (TX = OUT0) sends a HART command frame from the host as a
phase-continuous Bell 202 square wave: the preamble, the host's bytes and
a check byte it computes. Thread 1 (RXD = IN1) receives the field device's
answer from a demodulated 8O1 input and pushes the frame's bytes and a
status word with the check-byte flag.

References: ``tools.protomodels.hart`` (frames, the check byte, the
demodulated answer source) and ``tools.protomodels.bell202`` (the
reference FSK demodulator, the half-period and phase-continuity checks).
Expected values come from their sources and the program header, never
from what the model or the RTL did:

* every character of the command 0 frame decoded from the tone, the check
  byte among them, in 8O1 with no parity or stop error, back to back
  (11 bits apart on the fitted bit grid);
* every steady half-period within +-1 % of 1/2400 s or 1/4400 s
  (HCF_SPEC-54, unchecked section) and within one clock of nominal; every
  edge within two clocks of the ideal continuous-phase wave (the header:
  all ideal crossings fall on ticks);
* the answer's bytes from delimiter to check byte, then the status word:
  bit 8 set exactly when the check byte is wrong, bit 9 when a character
  had a parity error.

Clocks. Every body says which board it uses. ``B45`` is the signed-off
45.45 MHz clock (tick 573 + 221/256 clocks, 1/66 of a bit). One frame
there is 0.4 M clocks a character, too slow for the RTL, so the RTL runs:
the transmitter on ``BTX``, a 15.05 MHz board whose tick is 190 clocks
(the thread's proved .tick), with a scaled build of one preamble
character instead of five (``PRE`` replaced in the source text); the
receiver alone on ``BRX``, a 1.90 MHz board whose tick is 24 clocks (the
receive thread's .tick). Both are the same waveform in microseconds as at
45.45 MHz, fewer clocks a bit. Every body is named ``test_hart_*``.
"""

from tools.loomasm import assemble_text
from tools.loomisa import REPO, load
from tools.protomodels import bell202 as F
from tools.protomodels import hart as H
from tools.tests.fw_backend import model_only

ISA = load()
SOURCE = REPO / "firmware" / "hart_master.loom"
IMEM = 512
TICK_HZ = 66 * 1200                     # the header: 1/66 of a bit
STATUS, BAD_CHECK, CHAR_ERR = 0x8000, 0x100, 0x200   # the header's status word


class Board:
    def __init__(self, name, clock_hz, tick):
        self.name, self.clock_hz, self.tick = name, float(clock_hz), tick

    def cycles(self, seconds):
        return int(round(seconds * self.clock_hz))

    def __repr__(self):
        return self.name


B45 = Board("45.45MHz", 45_450_000, (573, 221))
BTX = Board("15.05MHz", TICK_HZ * 190, (190, 0))
BRX = Board("1.90MHz", TICK_HZ * 24, (24, 0))


def program(pre=5):
    """The program, with ``pre`` preamble characters (the scaled build)."""
    text = SOURCE.read_text(encoding="utf-8")
    line = "        .equ    PRE    = 5 "
    assert text.count(line) == 1
    text = text.replace(line, "        .equ    PRE    = %d " % pre)
    return assemble_text(text, "hart_master.loom", isa=ISA, imem_words=IMEM, strict=True)


def start(backend, board, threads, models=(), pre=5):
    if backend.name == "model":
        bench = backend.bench(features=("FIFO", "SETPD"), imem_words=IMEM)
    else:
        bench = backend.bench()
    for m in models:
        bench.add(m)
    loom = backend.loom(bench, isa=ISA)
    loom.load(program(pre).words)
    for t in threads:
        loom.write_csr(t, "TICK_INT", board.tick[0])
        loom.write_csr(t, "TICK_FRAC", board.tick[1])
    loom.run(list(threads))
    return bench, loom


def host_words(fr):
    """The INQ words for a frame (the header: from the delimiter, bit 8 on
    the last byte; the preamble and the check byte are the firmware's)."""
    body = H.split(fr)[:-1]
    return [b | (0x100 if i == len(body) - 1 else 0) for i, b in enumerate(body)]


# ------------------------------------------------------------- transmitter
def send(backend, board, fr, pre):
    """Queue ``fr``'s host words and run until its last character has gone
    out: one bit of mark at most before it (an empty queue is looked at
    again at the next bit boundary), then two and a half bits."""
    rec = F.EdgeRecorder("OUT0")
    bench, loom = start(backend, board, [0], [rec], pre=pre)
    loom.push(0, host_words(fr))
    bench.step(board.cycles((len(fr) * H.CHAR_BITS + 1 + 2.5) * F.BIT_S))
    assert rec.edges and rec.edges[0][1] == 1     # the first SETP TX, 1
    return rec.times(board.clock_hz)[1:], loom


def check_tx(times, board, fr):
    """The tone against the frame, HCF_SPEC-54 and the header."""
    chars = F.demodulate(times, F.ODD)
    assert [c.byte for c in chars] == fr, [hex(c.byte) for c in chars]
    assert not any(c.framing_error or c.parity_error for c in chars)
    assert H.check_ok(H.split([c.byte for c in chars]))
    k = [int(round((c.start_s - chars[0].start_s) / F.BIT_S)) for c in chars]
    assert k == [i * H.CHAR_BITS for i in range(len(chars))], k
    clock = 1.0 / board.clock_hz
    mark, space = F.steady_half_periods(times)
    assert mark and space
    for hps, hz in ((mark, F.MARK_HZ), (space, F.SPACE_HZ)):
        nominal = 0.5 / hz
        assert all(abs(h / nominal - 1) <= F.TOLERANCE for h in hps)
        assert max(abs(h - nominal) for h in hps) <= 1.01 * clock
    bits = F.bits_from_chars(chars, F.ODD)
    _, err = F.check_phase_continuity(times, bits, chars[0].start_s)
    # the header: the tick's one-clock dither, plus the drift of a tick that
    # is not exactly 1/79 200 s (0.5 ppm at 45.45 MHz) over the frame
    tick = board.tick[0] + board.tick[1] / 256.0
    drift = abs(tick / (board.clock_hz / TICK_HZ) - 1) * (times[-1] - times[0])
    assert err <= 2 * clock + drift, "phase error %.2f us" % (err * 1e6)
    return chars


def test_hart_command0_tone(backend):
    """BTX (15.05 MHz, tick 190 clocks), scaled build with one preamble
    character: command 0 to polling address 0 (02 80 00 00, check 82
    computed by the firmware), every character decoded from the tone."""
    fr = H.command0(0, preamble=1)
    assert fr[-1] == 0x82
    times, loom = send(backend, BTX, fr, pre=1)
    check_tx(times, BTX, fr)
    assert loom.badop() == 0


@model_only("ten characters at 45.45 MHz, 4.2 M clocks, 11 min of RTL; the "
            "RTL sends command 0 on the 15 MHz board with one preamble")
def test_hart_command0_45mhz(backend):
    """B45 (45.45 MHz, the signed-off clock, tick 573 + 221/256): command 0
    with the full five-character preamble, every bit time and edge checked."""
    fr = H.command0(0)
    times, loom = send(backend, B45, fr, pre=5)
    check_tx(times, B45, fr)
    assert loom.badop() == 0


@model_only("thirteen characters, 1.8 M clocks; the parity of every character "
            "is also checked in test_hart_command0_tone on the RTL")
def test_hart_parity_and_data(backend):
    """BTX, scaled build (one preamble): a long-frame command with data
    bytes of odd and even weight (0x01, 0x03, 0x00, 0xFF); every character
    carries odd parity (8-O-1) and the check byte covers the long address."""
    fr = H.frame(H.STX | H.LONG, [0x80 | 0x26, 0x0A, 0x12, 0x34, 0x56], 1,
                 [0x01, 0x03, 0x00, 0xFF], preamble=1)
    times, loom = send(backend, BTX, fr, pre=1)
    chars = check_tx(times, BTX, fr)
    bits = F.bits_from_chars(chars, F.ODD)
    assert len(bits) == 11 * len(fr)
    for i in range(len(fr)):                # start, 8 data, parity, stop
        ch = bits[11 * i:11 * i + 11]
        assert ch[0] == 0 and ch[10] == 1
        assert sum(ch[1:10]) % 2 == 1, "character %d: parity not odd" % i
    assert loom.badop() == 0


# ---------------------------------------------------------------- receiver
def receive(backend, board, stream, *, parity_errors=()):
    """Thread 1 alone, the answer ``stream`` driven on IN1 as 8O1 bits from
    50 us after the program runs; OUTQ[1] drained every few characters
    (FIFO depth 4)."""
    bits = H.answer_bits(stream, parity_errors=parity_errors)
    bench, loom = start(backend, board, [1])
    begin_us = bench.cycle / board.clock_hz * 1e6 + 50.0
    src = bench.add(H.RxdSource("IN1", board.clock_hz, bits, start_us=begin_us))
    got, left = [], src.end_cycle + board.cycles(F.BIT_S)
    chunk = board.cycles(2 * H.CHAR_BITS * F.BIT_S)
    while left > 0:
        n = min(chunk, left)
        bench.step(n)
        left -= n
        got += loom.pop_available(1)
    return got, loom


def answer0(*, check=None, preamble=1):
    """A command 0 answer from device 0: ACK, address 0x80, command 0, two
    status bytes and two data bytes (only the framing matters here)."""
    return H.frame(H.ACK, [0x80], 0, [0x00, 0x40, 0xFE, 0x26],
                   preamble=preamble, check=check)


def test_hart_answer_bad_check_flagged(backend):
    """BRX (1.90 MHz, tick 24 clocks): an answer whose check byte is wrong
    (the good one XOR 0x5A): every byte from the delimiter to the check
    byte, then the status word with bit 8 (bad check) and no other flag."""
    good = answer0()
    fr = answer0(check=good[-1] ^ 0x5A)
    got, loom = receive(backend, BRX, fr)
    assert got == H.split(fr) + [STATUS | BAD_CHECK], [hex(w) for w in got]
    assert loom.badop() == 0


@model_only("eight characters, 0.14 M clocks; the RTL runs the bad check "
            "byte, which goes through the same parser")
def test_hart_answer_good(backend):
    """BRX: a good answer after three preamble characters: the frame and a
    status word with no flag."""
    fr = answer0(preamble=3)
    got, loom = receive(backend, BRX, fr)
    assert got == H.split(fr) + [STATUS], [hex(w) for w in got]
    assert loom.badop() == 0


@model_only("a variant of the RTL scenario")
def test_hart_answer_parity_error(backend):
    """BRX: the command byte of a good answer sent with even parity: the
    status word has bit 9 (a character error) and not bit 8."""
    fr = answer0()
    got, loom = receive(backend, BRX, fr, parity_errors=[3])
    assert got == H.split(fr) + [STATUS | CHAR_ERR], [hex(w) for w in got]
    assert loom.badop() == 0


@model_only("a frame each way at 45.45 MHz, 9 M clocks")
def test_hart_exchange_45mhz(backend):
    """B45, both threads: the master sends command 0 (five preambles) while
    the device's answer (five preambles) comes in on IN1 after it; the tone
    decodes to the command and OUTQ holds the answer and a clean status."""
    cmd = H.command0(0)
    ans = answer0(preamble=5)
    rec = F.EdgeRecorder("OUT0")
    bench, loom = start(backend, B45, [0, 1], [rec])
    start_us = (bench.cycle / B45.clock_hz
                + (len(cmd) * H.CHAR_BITS + 3) * F.BIT_S) * 1e6
    src = bench.add(H.RxdSource("IN1", B45.clock_hz, H.answer_bits(ans),
                                start_us=start_us))
    loom.push(0, host_words(cmd))
    got = []
    while bench.cycle < src.end_cycle + B45.cycles(F.BIT_S):
        bench.step(B45.cycles(2 * H.CHAR_BITS * F.BIT_S))
        got += loom.pop_available(1)
    check_tx(rec.times(B45.clock_hz)[1:], B45, cmd)
    assert got == H.split(ans) + [STATUS], [hex(w) for w in got]
    assert loom.badop() == 0
