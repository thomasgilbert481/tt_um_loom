"""L3 for the Bell 103 modem programs, on the model and the RTL.

``firmware/bell103_orig.loom`` (TX = OUT0) synthesises the originate band
(mark 1270 Hz, space 1070 Hz) as a phase-continuous square wave and frames
host bytes as 8N1 at 300 baud; ``firmware/bell103_answer_rx.loom``
(RX = IN0) times the zero crossings of that band and recovers the
characters. The references are ``tools.protomodels.bell103``: its
averaging demodulator, tone counter and phase-continuity checker judge the
transmitter, and ``FskSource`` (frequency offset, edge jitter) feeds the
receiver. Together, the transmitter runs on thread 0 and the receiver on
thread 1, wired OUT0 to IN0 by the bench.

Expected values come from the sources (the model's docstring) and the
program headers, never from what the model or the RTL did:

* transmitter: every character decoded by the reference receiver; the
  mean frequency of every steady run of a tone within +-6 Hz of 1270 or
  1070 Hz (V.21 section 3, the transmitter tolerance; no Bell figure was
  found); continuous phase: every edge within half a tick plus two clocks
  of an ideal continuous-phase modulator (the header: each edge is 1 to 2
  ticks after the ideal crossing, the tick being SEMANTICS 4's and the
  staged write 6.10's); back-to-back characters 10 bits apart;
* receiver: the bytes and the framing-error bit of its header, for a
  source at +12 Hz and -12 Hz (V.21 section 3, the receiver tolerance),
  with edge jitter, and from the transmitter itself.

Clocks. Every test runs at the signed-off 45.45 MHz clock. At the real
rate a tick is 591 + 204/256 clocks (transmitter) or 295 + 230/256
(receiver) and a bit 151 500 clocks, so one character is 1.5 M clocks,
four minutes of RTL. The RTL therefore runs on a scaled time base, stated
plainly: the same 45.45 MHz clock with ticks of 88 and 44 clocks, 6.72
times the real rate (a bit of 22 528 clocks, 2017 baud, tones of 8.5 and
7.2 kHz). The waveform is the same in ticks; the tests divide every time
by the scale and judge it at the real rate. The real-rate bodies are
``model_only``. Every body is named ``test_bell103_*``.
"""

import pytest

from tools.loomasm import assemble_file, assemble_text
from tools.loomisa import REPO, load
from tools.protomodels import bell103 as F
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
IMEM = 512
CLOCK_HZ = 45_450_000
TX_TICKS_A_BIT = 256                    # bell103_orig.loom's header
RX_TICKS_A_BIT = 512                    # bell103_answer_rx.loom's header
FE = 0x100                              # the receiver's framing-error bit


class Board:
    """The 45.45 MHz clock and a time base: the ticks the two programs get,
    and ``scale``, how much faster than the real 300 baud it runs."""

    def __init__(self, name, tx_tick, rx_tick):
        self.name, self.tx_tick, self.rx_tick = name, tx_tick, rx_tick
        self.clock_hz = float(CLOCK_HZ)
        tick_clocks = tx_tick[0] + tx_tick[1] / 256.0
        self.tick_s = tick_clocks / self.clock_hz            # board seconds
        self.scale = (1.0 / (TX_TICKS_A_BIT * F.BAUD)) / self.tick_s
        rx_clocks = rx_tick[0] + rx_tick[1] / 256.0
        assert abs(rx_clocks * RX_TICKS_A_BIT - tick_clocks * TX_TICKS_A_BIT) < 1e-6

    def cycles(self, real_seconds):
        """Clocks for a span of real-rate time."""
        return int(round(real_seconds / self.scale * self.clock_hz))

    def real(self, cycle):
        """A clock count as real-rate seconds."""
        return cycle / self.clock_hz * self.scale

    @property
    def tick_real_s(self):
        return 1.0 / (TX_TICKS_A_BIT * F.BAUD)

    def __repr__(self):
        return self.name


REAL = Board("45MHz", (591, 204), (295, 230))      # 76 800 and 153 600 Hz exactly
SCALED = Board("45MHz_x6.72", (88, 0), (44, 0))


def program(name, thread=0):
    """A program from ``firmware/``, moved to ``thread`` if asked."""
    path = FIRMWARE / (name + ".loom")
    if thread == 0:
        return assemble_file(path, isa=ISA, strict=True)
    text = path.read_text(encoding="utf-8")
    assert text.count(".thread 0") == 1
    text = text.replace(".thread 0", ".thread %d" % thread)
    return assemble_text(text, name + ".loom", isa=ISA, imem_words=IMEM, strict=True)


def fsk_bench(backend):
    """The FIFOs, the deadline latch and the 512-word memory (the RTL has
    them all and ``RtlBench`` takes neither keyword)."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD"), imem_words=IMEM)
    return backend.bench()


def start(backend, bench, board, loads):
    """Load ``[(program, thread, tick)]``, set each thread's tick, run."""
    loom = backend.loom(bench, isa=ISA)
    words = {}
    for prog, _, _ in loads:
        words.update(prog.words)
    loom.load(words)
    for _, thread, tick in loads:
        loom.write_csr(thread, "TICK_INT", tick[0])
        loom.write_csr(thread, "TICK_FRAC", tick[1])
    loom.run([thread for _, thread, _ in loads])
    return loom


def collect(bench, loom, board, thread, real_seconds):
    """Run for ``real_seconds`` of real-rate time, draining OUTQ every
    eight bits (the receiver's header asks for four characters)."""
    got = []
    left = board.cycles(real_seconds)
    chunk = board.cycles(8 * F.BIT_S)
    while left > 0:
        n = min(chunk, left)
        bench.step(n)
        left -= n
        got += loom.pop_available(thread)
    return got


# ------------------------------------------------------------ transmitter
def tx_times(rec, board):
    """The edge times in real-rate seconds after the program's first
    ``SETP TX, 1`` (the level the oscillator starts from, not a crossing)."""
    assert rec.edges and rec.edges[0][1] == 1
    return [board.real(c) for c, _ in rec.edges[1:]]


def check_tx(times, board, data):
    """The transmitter's waveform against V.21 section 3 and the header."""
    chars = F.demodulate(times)
    assert [c.byte for c in chars] == list(data), [hex(c.byte) for c in chars]
    assert not any(c.framing_error for c in chars)
    # every steady run of 20 half-periods or more: the mean tone within
    # +-6 Hz (one tick of edge rounding over 20 half-periods is 2 Hz)
    runs = F.steady_runs(times, min_half=20)
    assert {t for t, _ in runs} == {0, 1}, runs
    for t, hz in runs:
        assert abs(hz - F.tone(t)) <= F.TX_TOL_HZ, (t, hz)
    # continuous phase: half a tick of rounding, two clocks of dither and
    # the fit's step
    bits = F.bits_from_chars(chars)
    _, err = F.check_phase_continuity(times, bits, chars[0].start_s)
    bound = 0.5 * board.tick_real_s + board.real(2) + 0.5e-6
    assert err <= bound, "phase error %.2f us > %.2f" % (err * 1e6, bound * 1e6)
    k = [int(round((c.start_s - chars[0].start_s) * F.BAUD)) for c in chars]
    assert k == [10 * i for i in range(len(chars))], k
    return chars, err


def tx_run(backend, board, data):
    bench = fsk_bench(backend)
    rec = bench.add(F.EdgeRecorder("OUT0"))
    loom = start(backend, bench, board,
                 [(program("bell103_orig"), 0, board.tx_tick)])
    loom.push(0, list(data))
    bench.step(board.cycles((len(data) * 10 + 1 + 2.5) * F.BIT_S))
    return bench, loom, rec


@model_only("one character at the real rate is 2.0 M clocks, five minutes "
            "of RTL; the RTL sends on the scaled time base")
def test_bell103_orig_real_rate(backend):
    """At the real 45.45 MHz tick (591 + 204/256 clocks, 76 800 Hz): 0xF0,
    a start bit and four 0s of space then five 1s of mark, decoded by the
    reference receiver, each tone within +-6 Hz, every edge within half a
    tick of the ideal continuous-phase wave."""
    bench, loom, rec = tx_run(backend, REAL, [0xF0])
    check_tx(tx_times(rec, REAL), REAL, [0xF0])
    assert loom.badop() == 0


@model_only("three characters, 0.76 M clocks; the RTL runs the transmitter "
            "in test_bell103_together")
def test_bell103_orig_back_to_back(backend):
    """0x55 (a tone change at every boundary), 0xF0 and 0x00 (nine space
    bits) queued at once go out back to back with one stop bit, each
    checked as above."""
    data = [0x55, 0xF0, 0x00]
    bench, loom, rec = tx_run(backend, SCALED, data)
    check_tx(tx_times(rec, SCALED), SCALED, data)
    assert loom.badop() == 0


@model_only("idle mark only, 0.14 M clocks")
def test_bell103_orig_idles_on_mark(backend):
    """With nothing queued the line carries a steady 1270 Hz tone within
    +-6 Hz, and the reference receiver finds no character."""
    bench = fsk_bench(backend)
    rec = bench.add(F.EdgeRecorder("OUT0"))
    start(backend, bench, SCALED, [(program("bell103_orig"), 0, SCALED.tx_tick)])
    bench.step(SCALED.cycles(6 * F.BIT_S))
    times = tx_times(rec, SCALED)
    runs = F.steady_runs(times, min_half=20)
    assert len(runs) == 1 and runs[0][0] == 1
    assert abs(runs[0][1] - 1270.0) <= F.TX_TOL_HZ
    assert F.demodulate(times) == []


# --------------------------------------------------------------- receiver
def rx_run(backend, board, bits, *, offset_hz=0.0, jitter_us=0.0, seed=103):
    """The receiver alone on thread 0, fed by ``FskSource`` on IN0 from
    once the program runs; returns ``(words, loom)``."""
    bench = fsk_bench(backend)
    loom = start(backend, bench, board,
                 [(program("bell103_answer_rx"), 0, board.rx_tick)])
    begin_us = board.real(bench.cycle) * 1e6 + 500.0
    src = bench.add(F.FskSource("IN0", board.clock_hz / board.scale, bits,
                                offset_hz=offset_hz, jitter_us=jitter_us,
                                seed=seed, start_us=begin_us))
    words = collect(bench, loom, board, 0, len(bits) * F.BIT_S + 600e-6)
    assert not src._next
    return words, loom


def test_bell103_rx_fast_source(backend):
    """A source 12 Hz fast (1282/1082 Hz, V.21's receiver tolerance), 0x3C
    after two bits of mark: one word, the byte, no framing error."""
    bits = F.stream_bits([0x3C], lead=2, tail=1)
    words, loom = rx_run(backend, SCALED, bits, offset_hz=+12.0)
    assert words == [0x3C]
    assert loom.badop() == 0


@model_only("two characters a case, 0.43 M clocks each; the RTL runs the "
            "+12 Hz source in test_bell103_rx_fast_source")
@pytest.mark.parametrize("offset_hz, jitter_us", [
    (-12.0, 0.0), (+12.0, 10.0), (-12.0, 10.0), (0.0, 20.0)])
def test_bell103_rx_tolerance(backend, offset_hz, jitter_us):
    """+-12 Hz (V.21 section 3), with up to 20 us of edge jitter (5 % of a
    mark half-period): 0x00 then 0xA5, decoded with no error bit."""
    data = [0x00, 0xA5]
    bits = F.stream_bits(data, lead=2, tail=1)
    words, loom = rx_run(backend, SCALED, bits, offset_hz=offset_hz,
                         jitter_us=jitter_us)
    assert words == data
    assert loom.badop() == 0


@model_only("three characters, 0.66 M clocks")
def test_bell103_rx_framing_error(backend):
    """A stop bit sent as space sets bit 8 of that character's word; the
    next character, after one bit of mark, is clean."""
    bits = [1] * 2 + F.char_bits(0x81, stop=0) + [1] * 2
    bits += F.char_bits(0x7E) + [1]
    words, loom = rx_run(backend, SCALED, bits)
    assert words == [0x81 | FE, 0x7E]
    assert loom.badop() == 0


@model_only("one character at the real rate, 2.0 M clocks")
def test_bell103_rx_real_rate(backend):
    """At the real 45.45 MHz tick (295 + 230/256 clocks, 153 600 Hz), a
    source 12 Hz slow: 0x5A."""
    bits = F.stream_bits([0x5A], lead=1, tail=1)
    words, loom = rx_run(backend, REAL, bits, offset_hz=-12.0)
    assert words == [0x5A]
    assert loom.badop() == 0


# --------------------------------------------------------------- together
def test_bell103_together(backend):
    """The transmitter on thread 0 and the receiver on thread 1 (0x080),
    wired OUT0 to IN0 by the bench: 0xF0 arrives as one clean word, and
    the transmitter's waveform passes every check of check_tx."""
    bench = fsk_bench(backend)
    rec = bench.add(F.EdgeRecorder("OUT0"))
    bench.add(F.Wire("OUT0", "IN0"))
    tx, rx = program("bell103_orig"), program("bell103_answer_rx", thread=1)
    assert not set(tx.words) & set(rx.words)
    loom = start(backend, bench, SCALED,
                 [(tx, 0, SCALED.tx_tick), (rx, 1, SCALED.rx_tick)])
    loom.push(0, [0xF0])
    got = collect(bench, loom, SCALED, 1, 13 * F.BIT_S)
    assert got == [0xF0]
    check_tx(tx_times(rec, SCALED), SCALED, [0xF0])
    assert loom.badop() == 0


# ---------------------------------------------------- the reference itself
def test_bell103_reference_round_trip():
    """The reference receiver decodes ideal streams at 0 and +-12 Hz, both
    bands, and the checker finds an ideal stream continuous to rounding."""
    data = [0x00, 0xFF, 0x55, 0xA7]
    bits = F.stream_bits(data, lead=3, tail=3)
    for band in (F.ORIGINATE, F.ANSWER):
        for off in (0.0, 12.0, -12.0):
            times, _ = F.fsk_crossings(bits, band=band, offset_hz=off)
            chars = F.demodulate(times, band=band)
            assert [c.byte for c in chars] == data
            assert not any(c.framing_error for c in chars)
        times, _ = F.fsk_crossings(bits, band=band)
        _, err = F.check_phase_continuity(times, bits[3:], 3 * F.BIT_S, band=band)
        assert err < 1e-7


def test_bell103_checker_catches_a_phase_jump():
    """A modulator that restarts its square wave at every bit boundary still
    decodes, but the checker rejects it by far more than half a tick."""
    bits = F.stream_bits([0x55, 0x3C], lead=3, tail=3)
    times, t = [], 0.0
    for bit in bits:
        half = 0.5 / F.tone(bit)
        times.append(t)
        x = half
        while x < F.BIT_S - 1e-9:
            times.append(t + x)
            x += half
        t += F.BIT_S
    chars = F.demodulate(times)
    assert [c.byte for c in chars] == [0x55, 0x3C]
    _, err = F.check_phase_continuity(times, F.bits_from_chars(chars),
                                      chars[0].start_s)
    assert err > 4 * SCALED.tick_real_s
