"""L3 for the MIDI 1.0 programs, on the model and the RTL.

``firmware/midi_in.loom`` (thread 0) frames 31,250-baud bytes on IN0 and
pushes one two-word record per message to OUTQ[0]; ``firmware/midi_out.loom``
(thread 2) sends host messages on OUT0 with running status and a MIDI clock
between messages. The reference is ``tools.protomodels.midi``, written from
the MIDI 1.0 Detailed Specification: its :class:`Parser` gives the events a
receiver must report, :func:`encode` the bytes a running-status sender must
put on the wire, and :class:`MidiLineTx` / :class:`MidiLineRx` drive and
decode the 8N1 line. The record layout packed below is the program's own
(header of ``midi_in.loom``).

Clock. Every scenario runs the chip at the signed-off 45.45 MHz (22 ns): a
MIDI bit is 45.45e6 / 31250 = 1454.4 clocks. The receiver ticks 8 times a
bit (TICK 181 + 205/256), the sender once (TICK 1454 + 102/256); both come
from ``tools.loomhost.rates.tick``. A byte is 14,544 clocks, so the RTL
scenarios are a few bytes each; long streams, the clock schedule, overrun
and the System Exclusive limit run on the model only.
"""

import random

import pytest

from tools.loomasm import assemble_file, assemble_text
from tools.loomhost.rates import tick
from tools.loomisa import REPO, load
from tools.protomodels import midi as M
from tools.protomodels.bench import Model, pad_of
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
IMEM = 512
CLOCK_HZ = 45.45e6                          # the signed-off clock (22 ns)
BIT = M.bit_clocks(CLOCK_HZ)                # 1454.4 clocks
RX_TICK = tick(CLOCK_HZ, M.BAUD, 8)         # (181, 205)
TX_TICK = tick(CLOCK_HZ, M.BAUD)            # (1454, 102)
IN_T, OUT_T = 0, 2                          # the programs' threads
SLOT = 4
LIMIT = 255                                 # midi_in's System Exclusive limit

KIND = {"msg": 0, "rt": 1, "sxdata": 2, "sxend": 3, "framing": 4, "stray": 5}


def records(events):
    """The words midi_in must push for the reference parser's ``events``:
    W0 = b0 | b1 << 8, W1 = b2 | N << 8 | kind << 12 | 0x8000 (OVR = 0)."""
    words, framing, stray = [], 0, 0

    def rec(kind, b0, b1=0, b2=0, n=0):
        words.extend([b0 | b1 << 8, b2 | n << 8 | KIND[kind] << 12 | 0x8000])

    for e in events:
        if e.kind == "msg":
            d = list(e.data) + [0, 0]
            rec("msg", e.status, d[0], d[1], len(e.data))
        elif e.kind == "rt":
            rec("rt", e.status)
        elif e.kind == "sysex":
            body = list(e.data)
            for i in range(0, len(body), 3):
                chunk = body[i:i + 3]
                c = chunk + [0, 0]
                rec("sxdata", c[0], c[1], c[2], len(chunk))
            rec("sxend", e.status, int(e.truncated))
        elif e.kind == "framing":
            framing = (framing + 1) % 128
            rec("framing", e.status, framing)
        elif e.kind == "stray":
            stray = (stray + 1) % 128
            rec("stray", e.status, stray)
    return words


def midi_bench(backend):
    """The FIFOs, the deadline-latched SETP ... D and the 512-word memory
    on the model; the RTL has all of them."""
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD"), imem_words=IMEM)
    return backend.bench()


def assemble(name, edit=None):
    """A program, optionally with one source line changed (``(old, new)``)."""
    if edit is None:
        return assemble_file(FIRMWARE / (name + ".loom"), isa=ISA, strict=True)
    text = (FIRMWARE / (name + ".loom")).read_text(encoding="utf-8")
    assert text.count(edit[0]) == 1, edit[0]
    return assemble_text(text.replace(*edit), name + ".loom", isa=ISA, strict=True)


def boot(backend, bench, names, edit=None):
    """Load the named programs as one image, set each one's tick, run them."""
    progs = {name: assemble(name, edit if name == "midi_in" else None)
             for name in names}
    words = {}
    for prog in progs.values():
        assert prog.diagnostics == []
        assert not set(words) & set(prog.words), "the programs overlap"
        words.update(prog.words)
    loom = backend.loom(bench, isa=ISA)
    loom.load(words)
    threads = []
    for name in names:
        thread, (ti, tf) = (IN_T, RX_TICK) if name == "midi_in" else (OUT_T, TX_TICK)
        loom.write_csr(thread, "TICK_INT", ti)
        loom.write_csr(thread, "TICK_FRAC", tf)
        threads.append(thread)
    loom.run(threads)
    return loom


class Wire(Model):
    """A board wire from a chip output to a chip input, one clock late."""

    def __init__(self, src, dst):
        self.src, self.dst, self.level = pad_of(src), pad_of(dst), 1

    def drive(self, drive, cycle):
        drive.set(self.dst, self.level)

    def observe(self, lines):
        self.level = lines.get(self.src)


# ---------------------------------------------------------------- receiver
def rx_setup(backend, baud=M.BAUD, gap_bits=0.0, edit=None):
    bench = midi_bench(backend)
    tx = bench.add(M.MidiLineTx("IN0", CLOCK_HZ, baud, gap_bits=gap_bits))
    loom = boot(backend, bench, ["midi_in"], edit)
    bench.step(400)                         # to the start-bit wait
    return bench, tx, loom


def rx_check(bench, tx, loom, data, expected=None):
    """Send ``data`` and pop the records the reference parser predicts,
    draining OUTQ while the bytes arrive (the host link polls)."""
    if expected is None:
        expected = records(M.parse(data, LIMIT))
    tx.send(bytes(data))
    got = loom.pop(IN_T, len(expected))
    assert bench.run_until(lambda: not tx.busy, 20 * BIT * len(data) + 20000, every=256)
    bench.step(int(2 * BIT))
    assert [hex(w) for w in got] == [hex(w) for w in expected]
    assert loom.pop_available(IN_T) == [] and loom.badop() == 0
    return got


def test_in_note_on_running_status_and_a_clock_inside_a_message(backend):
    """Note On with a Timing Clock between its two data bytes, a second Note
    On under running status (velocity 0, a note off by convention): the
    clock is delivered first, at once, and the message it interrupted
    completes untouched."""
    bench, tx, loom = rx_setup(backend)
    data = [0x90, 0x3C, 0xF8, 0x64, 0x3E, 0x00]
    got = rx_check(bench, tx, loom, data)
    assert got[:2] == [0xF8, 0x9000]                       # the clock first
    assert got[2:4] == [0x90 | 0x3C << 8, 0x64 | 0x8200]   # then the Note On


def test_in_sysex_a_stray_byte_and_a_program_change(backend):
    """A data byte with no status (stray, count 1), a System Exclusive of
    five body bytes (a record of three, a record of two, the end), then a
    Program Change (one data byte)."""
    bench, tx, loom = rx_setup(backend)
    data = [0x42, 0xF0, 0x7E, 0x7F, 0x06, 0x01, 0x00, 0xF7, 0xC5, 0x10]
    got = rx_check(bench, tx, loom, data)
    assert got[:2] == [0x42 | 1 << 8, 0xD000]
    assert got[-2:] == [0xC5 | 0x10 << 8, 0x8100]


@pytest.mark.parametrize("skew", [0.99, 1.01])
def test_in_sender_at_one_per_cent_off_and_every_sample_inside_its_bit(backend, skew):
    """A sender at 31,250 baud -1 % and +1 % (the specification's limits),
    back to back. Every sample the program takes (the JP on IN0) must sit
    inside its bit: the header's rule puts it -P+12 .. +12 clocks off the
    nominal middle (P = 182, the tick), plus the drift of the sender's rate
    error, 9.5 bits by the stop bit."""
    bench, tx, loom = rx_setup(backend, baud=M.BAUD * skew)
    rx_pin = ISA.pin_by_name["IN0"]
    samples = []

    def watch(record):
        if record is not None and record.thread == IN_T and record.mnemonic == "JP":
            if ISA.decode(record.ir)[1]["pin"] == rx_pin:
                samples.append(record.x_cycle - 2)         # the pad cycle it saw
    bench.add_observer(watch)
    rx_check(bench, tx, loom, [0xC0, 0x07])                # Program Change
    bit = tx.bit_clocks
    starts = [s for s, _, _ in tx.frames_sent]
    assert len(samples) == 20
    tick_clocks = RX_TICK[0] + RX_TICK[1] / 256
    for i, s in enumerate(samples):
        frame, k = divmod(i, 10)
        error = s - (starts[frame] + (k + 0.5) * bit)
        drift = (k + 0.5) * abs(bit - BIT)                 # the sender's rate error
        assert -tick_clocks - 3 * SLOT - drift <= error <= 3 * SLOT + drift, (i, error)
        assert abs(error) < bit / 2                        # inside the bit



def drain(bench, tx):
    """Run until the line model has sent everything, without host reads."""
    assert bench.run_until(lambda: not tx.busy, 30 * int(BIT) * 20, every=256)
    bench.step(int(2 * BIT))


@model_only("eight bytes and two framing errors; the RTL runs the good-frame path")
def test_in_framing_error_clears_running_status_and_a_break_is_one_error(backend):
    """A Note On; a frame whose stop bit is low (framing error 1): the data
    bytes after it are stray, because running status is cleared; a 10-bit
    break (framing error 2, one record); a Note On with its status."""
    bench, tx, loom = rx_setup(backend)
    tx.send([0x90, 0x3C, 0x64])
    tx.send_frame(0x3E, stop=0)
    tx.send([0x3F])
    tx.send_frame(0x00, stop=0)
    tx.send([0x90, 0x3C, 0x00])
    p = M.Parser(LIMIT)
    p.feed_all([0x90, 0x3C, 0x64])
    p.framing_error(0x3E)
    p.feed(0x3F)
    p.framing_error(0x00)
    p.feed_all([0x90, 0x3C, 0x00])
    expected = records(p.events)
    assert [e.kind for e in p.events] == ["msg", "framing", "stray", "framing", "msg"]
    got = loom.pop(IN_T, len(expected))
    drain(bench, tx)
    assert [hex(w) for w in got] == [hex(w) for w in expected]
    assert got[3] == 0xC000 and got[6:8] == [0x00 | 2 << 8, 0xC000]
    assert loom.pop_available(IN_T) == []


@model_only("eleven bytes with the host not reading")
def test_in_overrun_drops_whole_records_and_flags_the_next(backend):
    """The host reads nothing while three Note Ons arrive (running status):
    OUTQ's four words hold two records, the third is dropped whole. After
    the host empties OUTQ, the next record carries OVR (W1 bit 7)."""
    bench, tx, loom = rx_setup(backend)
    tx.send([0x90, 0x3C, 0x64, 0x3E, 0x64, 0x40, 0x64])
    drain(bench, tx)
    assert loom.pop_available(IN_T) == [0x3C90, 0x8264, 0x3E90, 0x8264]
    tx.send([0xC0, 0x05])
    drain(bench, tx)
    assert loom.pop_available(IN_T) == [0x05C0, 0x8100 | 0x80]   # N = 1, OVR


@model_only("thirteen bytes; the limit is lowered to 6 by editing one .equ")
def test_in_sysex_longer_than_the_limit_is_truncated_and_marked(backend):
    """The program with LIMIT = 6 (a multiple of three, as the header
    requires): a body of eight bytes gives two full records, then the end
    record with b1 = 1; a Note On after it parses normally."""
    edit = (".equ    LIMIT = 255", ".equ    LIMIT = 6")
    bench, tx, loom = rx_setup(backend, edit=edit)
    data = [0xF0] + list(range(1, 9)) + [0xF7, 0x90, 0x3C, 0x64]
    expected = records(M.parse(data, 6))
    assert expected[4:6] == [0xF7 | 1 << 8, 0xB000]
    rx_check(bench, tx, loom, data, expected)


@model_only("260 bytes, 3.8 M clocks of line time")
def test_in_sysex_of_258_bytes_keeps_the_first_255(backend):
    """The real limit: 85 full records, then the end record marked
    truncated; nothing is pending when the limit is reached."""
    bench, tx, loom = rx_setup(backend)
    body = [i % 128 for i in range(258)]
    data = [0xF0] + body + [0xF7]
    expected = records(M.parse(data, LIMIT))
    assert len(expected) == 2 * 86 and expected[-2:] == [0xF7 | 1 << 8, 0xB000]
    rx_check(bench, tx, loom, data, expected)


@model_only("System Common lengths, eight bytes")
def test_in_system_common_messages_clear_running_status(backend):
    bench, tx, loom = rx_setup(backend)
    data = [0xF2, 0x10, 0x20, 0x30, 0xF1, 0x05, 0xF6, 0xF4]
    got = rx_check(bench, tx, loom, data)
    assert got[2:4] == [0x30 | 1 << 8, 0xD000]             # F2 is not running status


@model_only("the margin beyond the specification: five bytes at +-2 %")
@pytest.mark.parametrize("skew", [0.98, 1.02])
def test_in_sender_at_two_per_cent_off(backend, skew):
    bench, tx, loom = rx_setup(backend, baud=M.BAUD * skew)
    rx_check(bench, tx, loom, [0x90, 0x3C, 0x64, 0x3E, 0x64])


@model_only("a random 18-byte stream with Real-Time bytes anywhere")
@pytest.mark.parametrize("seed", [1])
def test_in_random_stream_matches_the_reference_parser(backend, seed):
    rng = random.Random(seed)
    msgs = []
    for _ in range(8):
        status = rng.choice([0x80, 0x90, 0xB0, 0xC0, 0xE0, 0xD0]) | rng.randrange(2)
        msgs.append((status,) + tuple(rng.randrange(128)
                                      for _ in range(M.data_length(status))))
    wire = list(M.encode(msgs))[:15]
    for _ in range(3):
        wire.insert(rng.randrange(1, len(wire)), rng.choice([0xF8, 0xFA, 0xFE]))
    bench, tx, loom = rx_setup(backend)
    rx_check(bench, tx, loom, wire)


# ------------------------------------------------------------------ sender
def host_words(messages):
    """midi_out's host words for ``messages`` (header of midi_out.loom)."""
    words = []
    for msg in messages:
        d = list(msg[1:]) + [0]
        words.append(msg[0] | d[0] << 8)
        if M.data_length(msg[0]) == 2:
            words.append(msg[2])
    return words


def tx_setup(backend):
    bench = midi_bench(backend)
    rx = bench.add(M.MidiLineRx("OUT0", CLOCK_HZ))
    loom = boot(backend, bench, ["midi_out"])
    bench.step(64)
    return bench, rx, loom


def check_edges(rx, frames):
    """Every edge against the specification's window. The nominal grid is
    31,250 baud exactly (1454.4 clocks); +-1 % allows k * 14.5 clocks at
    the k-th bit of a frame. Deadline-latched edges (SEMANTICS 6.10) land
    on the exact clock of their tick, so each is within 2 clocks of the
    grid: the tick's fractional rounding plus the 0.002-clock difference
    of 1454.398 from 1454.4. Each bit time is within 1 % too."""
    for frame in frames:
        offs = rx.edge_offsets(frame)
        for k, off in offs:
            assert abs(off) <= 0.01 * BIT * max(k, 1)      # the spec's window
            assert abs(off) <= 2, (k, off)                 # deadline-latched
        for (c0, _), (c1, _), (k0, _), (k1, _) in zip(
                frame.edges, frame.edges[1:], offs, offs[1:]):
            assert abs((c1 - c0) / (k1 - k0) - BIT) <= 0.01 * BIT


def test_out_running_status_rules_and_every_edge_in_its_window(backend):
    """Note On, a Timing Clock as a message, Note On again (status omitted:
    Real-Time leaves running status alone), Program Change (a new status),
    Tune Request (System Common: clears it), Program Change on the same
    channel (status sent again). The bytes on the wire are the reference
    encoder's."""
    bench, rx, loom = tx_setup(backend)
    msgs = [(0x90, 0x3C, 0x64), (0xF8,), (0x90, 0x3E, 0x64), (0xC0, 0x05),
            (0xF6,), (0xC0, 0x06)]
    wire = M.encode(msgs)
    assert wire == bytes([0x90, 0x3C, 0x64, 0xF8, 0x3E, 0x64, 0xC0, 0x05,
                          0xF6, 0xC0, 0x06])
    loom.push(OUT_T, host_words(msgs))
    assert bench.run_until(lambda: len(rx.frames) == len(wire),
                           int(14 * BIT * len(wire)) + 20000, every=512)
    assert rx.data == wire and not any(f.framing_error for f in rx.frames)
    check_edges(rx, rx.frames)
    # the host keeps INQ fed, so every frame follows the last stop bit at
    # once, within a message and between messages: 10 bits apart
    s = [f.start for f in rx.frames]
    assert all(abs(b - a - 10 * BIT) <= 2 for a, b in zip(s, s[1:]))
    assert loom.badop() == 0


@model_only("a System Exclusive is ten bytes of line time; the RTL runs the rules above")
def test_out_sysex_as_raw_bytes_clears_running_status(backend):
    bench, rx, loom = tx_setup(backend)
    words = (host_words([(0x90, 0x3C, 0x64), (0xF0,)])
             + [0x8000 | b for b in (0x7E, 0x7F, 0x06, 0x01)]
             + host_words([(0xF7,), (0x90, 0x3C, 0x00)]))
    wire = bytes([0x90, 0x3C, 0x64, 0xF0, 0x7E, 0x7F, 0x06, 0x01, 0xF7,
                  0x90, 0x3C, 0x00])
    assert M.encode([(0x90, 0x3C, 0x64), (0xF0, 0x7E, 0x7F, 0x06, 0x01),
                     (0xF7,), (0x90, 0x3C, 0x00)]) == wire
    loom.push(OUT_T, words)
    assert bench.run_until(lambda: len(rx.frames) == len(wire),
                           int(14 * BIT * len(wire)) + 20000, every=512)
    assert rx.data == wire
    check_edges(rx, rx.frames)


@model_only("about 150 bits of line time with a clock every 30")
def test_out_clock_at_the_host_interval_only_between_messages(backend):
    """Interval 30 bits. Idle, the F8s are exactly 30 bits apart (the
    schedule is absolute). A message pushed meanwhile is never split by an
    F8; the one that falls due during it follows it at once."""
    bench, rx, loom = tx_setup(backend)
    loom.push(OUT_T, [0xC000 | 30])
    assert bench.run_until(lambda: len(rx.frames) == 3, int(120 * BIT), every=512)
    s = [f.start for f in rx.frames]
    assert rx.data == b"\xf8" * 3
    assert all(abs(b - a - 30 * BIT) <= 2 for a, b in zip(s, s[1:]))
    loom.push(OUT_T, host_words([(0x90, 0x3C, 0x64)] * 2))
    assert bench.run_until(lambda: len(rx.frames) >= 9, int(100 * BIT), every=512)
    data = rx.data
    events = M.parse(data)
    assert [e.kind for e in events].count("msg") == 2
    # F8 only between messages: every Note On's three bytes are contiguous
    notes = [i for i, b in enumerate(data) if b == 0x90]
    assert all(data[i + 1:i + 3] == b"\x3c\x64" for i in notes)
    check_edges(rx, rx.frames)


# ---------------------------------------------------------------- loopback
def test_loopback_out_to_in_on_two_threads(backend):
    """midi_out on thread 2 drives OUT0, a board wire takes it to IN0,
    midi_in on thread 0 parses it: two Note Ons, the second sent under
    running status, arrive as two whole messages."""
    bench = midi_bench(backend)
    bench.add(Wire("OUT0", "IN0"))
    loom = boot(backend, bench, ["midi_in", "midi_out"])
    bench.step(400)
    msgs = [(0x90, 0x3C, 0x64), (0x90, 0x40, 0x50)]
    loom.push(OUT_T, host_words(msgs))
    got = loom.pop(IN_T, 4)
    assert got == records(M.parse(M.encode(msgs)))
    assert got == [0x90 | 0x3C << 8, 0x64 | 0x8200, 0x90 | 0x40 << 8, 0x50 | 0x8200]
    assert loom.badop() == 0
