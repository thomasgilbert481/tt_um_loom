"""L3 for the Arm ITM trace programs on SWO, on the model and the RTL.

``firmware/itm_swo_tx.loom`` (SWO = OUT0) is the trace source: the host
writes the TPIU's TXMODE, then stimulus-port commands, and the program
sends ITM packets in Manchester or NRZ with its own local timestamps.

The references are ``tools.protomodels.itm``: ``source``, ``lts`` and
``SYNC``/``OVERFLOW`` build the packets from ARM DDI 0403D Appendix D, and
``decode_manchester``/``decode_nrz`` read the recorded pin with the line
codes of ARM DDI 0314H Tables 11-11 and 11-12. Expected values come from
those documents, never from what the model or the RTL did. Neither
document sets a bit rate (the TPIU's prescaler does), so the timing
checks are the program's own promise: every edge of a Manchester frame on
a grid of exactly TICK_INT clocks from the start bit's rising edge, every
NRZ edge on a grid of TICK_INT clocks from the start bit's falling edge,
and at least one bit time of stop between Manchester frames.

Time. The sender's tick is half a Manchester bit (one NRZ bit); the
scenarios run at its proved floor, TICK_INT 40 (568.2 kbit/s Manchester,
1.136 Mbaud NRZ at the signed-off 45.45 MHz). The longest timestamp
(three payload bytes, an interval over 16,383 ticks) runs on the model
only.

Every body here is named ``test_itm_*``: test/test_fw.py collects the
bodies of all modules into one namespace.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import itm as I
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
IMEM = 512
HALF = 40                       # the sender's proved floor, clocks a tick
TS, SYNC_CMD, OVF_CMD = 0x80, 0x100, 0x200


def program(name):
    return assemble_file(FIRMWARE / (name + ".loom"), isa=ISA, strict=True)


def new_bench(backend):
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


def cmd_source(port, payload, size, ts=False):
    """A stimulus write: the command word and its payload words."""
    ss = I.SS_OF_SIZE[size]
    words = [port | ss << 5 | (TS if ts else 0), payload & 0xFFFF]
    if size == 4:
        words.append(payload >> 16)
    return words


def tx_setup(backend, txmode, half=HALF):
    bench = new_bench(backend)
    rec = bench.add(I.SwoRecorder("OUT0"))
    loom = start(backend, bench, [(program("itm_swo_tx"), 0)], {0: half})
    loom.push(0, [txmode])
    return bench, loom, rec


def wait_idle(bench, rec, half, quiet=24, cap=400000):
    """Step until the line has not changed for ``quiet`` ticks."""
    end = bench.cycle + cap
    while bench.cycle < end:
        bench.step(8 * half)
        last = rec.changes[-1][0] if rec.changes else 0
        if bench.cycle - last > quiet * half:
            return
    raise AssertionError("SWO never went quiet")


def frames_of(rec, txmode, half=HALF):
    """The recorded frames, each checked against the edge grid."""
    if txmode == I.TXMODE_MANCHESTER:
        frames = I.decode_manchester(rec.changes, half)
        for (t0, frame, off), nxt in zip(frames, frames[1:] + [None]):
            assert off == [], "edges off the half-bit grid: %r" % off
            end = t0 + 2 * half * (1 + 8 * len(frame))
            if nxt is not None:
                assert nxt[0] - end >= 2 * half, "stop shorter than a bit"
        return [f for _, f, _ in frames]
    chars = I.decode_nrz(rec.changes, half)
    for t0, _, off in chars:
        assert off == [], "edges off the bit grid: %r" % off
    return [bytes([c for _, c, _ in chars])]


# ------------------------------------------------------------ the source
MIXED = [([SYNC_CMD], I.SYNC),
         (cmd_source(3, 0x41, 1), I.source(3, 0x41, 1)),
         (cmd_source(7, 0x03A1, 2), I.source(7, 0x03A1, 2)),
         (cmd_source(31, 0xDEADBEEF, 4), I.source(31, 0xDEADBEEF, 4)),
         ([OVF_CMD], bytes([I.OVERFLOW]))]


@pytest.mark.parametrize("txmode", [I.TXMODE_MANCHESTER, I.TXMODE_NRZ])
def test_itm_tx_packets(backend, txmode):
    """A sync packet, stimulus writes of each size (1, 2 and 4 bytes on
    ports 3, 7 and 31) and an overflow, in Manchester and in NRZ: each
    packet is the bytes D.2.1, D.2.8 and Table D-2 give, on the grid."""
    bench, loom, rec = tx_setup(backend, txmode)
    for words, _ in MIXED:
        loom.push(0, words)
    wait_idle(bench, rec, HALF)
    got = frames_of(rec, txmode)
    if txmode == I.TXMODE_MANCHESTER:
        assert got == [p for _, p in MIXED]
    else:
        assert got == [b"".join(p for _, p in MIXED)]
    stream = b"".join(got)
    assert I.parse(stream) == [("sync",), ("source", 3, 0x41, 1, False),
                               ("source", 7, 0x03A1, 2, False),
                               ("source", 31, 0xDEADBEEF, 4, False),
                               ("overflow",)]


def ts_run(backend, gaps, half=HALF, txmode=I.TXMODE_MANCHESTER):
    """A stimulus write with a timestamp, then one timestamp command after
    each gap (in ticks, from the previous push). Returns the packets and
    the measured intervals between the pushes' starts, in ticks."""
    bench, loom, rec = tx_setup(backend, txmode, half)
    marks = [bench.cycle]                     # the first word of each push
    loom.push(0, cmd_source(5, 0x1234, 2, ts=True))
    for gap in gaps:
        bench.step(gap * half - (bench.cycle - marks[-1]))
        marks.append(bench.cycle)
        loom.push(0, [TS])
    wait_idle(bench, rec, half)
    packets = I.parse(b"".join(frames_of(rec, txmode, half)))
    return packets, [(b - a) / half for a, b in zip(marks, marks[1:])]


def test_itm_tx_timestamp_continuation(backend):
    """Local timestamps (D.2.4 format 1, TC = 00): a 2-byte packet's own
    stamp, then intervals of 300 ticks (two payload bytes, one C bit)
    and 100 ticks (one payload byte). Each value is the interval between
    the starts of the host's pushes within 2 ticks: the stamp is taken when
    the program pops the command word, the first word of each push."""
    packets, gaps = ts_run(backend, [300, 100])
    assert packets[0] == ("source", 5, 0x1234, 2, False)
    assert [p[0] for p in packets[1:]] == ["lts"] * 3
    assert all(p[2] == 0 for p in packets[1:])
    for p, gap in zip(packets[2:], gaps):
        assert abs(p[1] - gap) <= 2, (p, gap)
    assert I.lts(300) == bytes([0xC0, 0x80 | (300 & 0x7F), 300 >> 7])


@model_only("an interval over 16,383 ticks is 655,360 clocks at the floor")
def test_itm_tx_timestamp_three_bytes(backend):
    """An interval of 20,000 ticks needs three payload bytes (TS[6:0],
    TS[13:7] and TS[15:14], two C bits); NRZ."""
    packets, gaps = ts_run(backend, [20000], txmode=I.TXMODE_NRZ)
    assert packets[2][0] == "lts" and abs(packets[2][1] - gaps[0]) <= 2
    assert len(I.lts(packets[2][1])) == 4


# ------------------------------------------------------------ the model
def test_itm_reference_examples():
    """The model against the documents' own examples: Figure D-12 (a
    halfword write of 0x03A1), Figure D-5 (local timestamp 0b11001001,
    two payload bytes), Figure D-2 (47 zeros then a 1) and Table 11-11
    (Manchester 1 = HIGH-LOW, 0 = LOW-HIGH, start a 1, stop LOW)."""
    assert I.source(0, 0x03A1, 2) == bytes([0x02, 0xA1, 0x03])
    assert I.lts(0b11001001) == bytes([0xC0, 0xC9, 0x01])
    assert I.lts(5) == bytes([0x50])                 # format 2, Figure D-6
    bits = [(b >> k) & 1 for b in I.SYNC for k in range(8)]
    assert bits.index(1) == 47 and sum(bits) == 1
    assert I.manchester_halves([0x01])[:6] == [1, 0, 1, 0, 0, 1]
    assert I.manchester_halves([0x01])[-2:] == [0, 0]
    assert I.nrz_bits([0x01]) == [0, 1, 0, 0, 0, 0, 0, 0, 0, 1]
    assert I.parse(I.lts(300) + bytes([I.OVERFLOW]) + I.SYNC) == [
        ("lts", 300, 0), ("overflow",), ("sync",)]


def test_itm_tx_fits_its_quarters():
    """The source spills into thread 1's quarter (0x080..), so the probe
    runs in thread 2 and thread 1 must not be started."""
    tx = program("itm_swo_tx")
    assert max(tx.words) < 256
    assert tx.deadlines[0].worst_slack >= 0


# ------------------------------------------------------------ the probe
def expected_reports(packets):
    """The probe's OUTQ[3] words (its header's report format) for the
    packets ``itm.parse`` finds."""
    out = []
    for p in packets:
        if p[0] == "source":
            _, port, payload, size, hw = p
            out.append(0x1000 | port | I.SS_OF_SIZE[size] << 5 | hw << 7)
            out.append(payload & 0xFFFF)
            if size == 4:
                out.append(payload >> 16)
        elif p[0] == "lts":
            out += [0x2000 | p[2] << 4, p[1] & 0xFFFF, p[1] >> 16]
        elif p[0] == "sync":
            out.append(0x3000)
        elif p[0] == "overflow":
            out.append(0x4000)
        else:
            raise AssertionError(p)
    return out


def rx_run(backend, frames, half=HALF, phase=0, idle=6):
    """Drive IN0 with ``frames`` (lists of bytes) as Table 11-11 Manchester,
    ``idle`` half bits LOW between frames, a half bit of ``half`` clocks,
    starting ``phase`` clocks off the 4-clock grid; return OUTQ[3]."""
    bench = new_bench(backend)
    loom = start(backend, bench, [(program("itm_swo_rx"), 2)], {2: half})
    loom.run([3])
    levels = []
    for f in frames:
        levels += [0] * idle + I.manchester_halves(f)
    src = bench.add(I.SwoSource("IN0", levels, half, bench.cycle + 400 + phase, 0))
    words = []
    while bench.cycle < src.end_cycle + 40 * half:
        bench.step(16 * half)
        words += loom.pop_available(3)
    return words


RX_FRAMES = [I.SYNC,
             I.source(3, 0x41, 1) + I.lts(200),           # two packets, one frame
             I.source(31, 0xDEADBEEF, 4)[:3],             # one packet over two frames
             I.source(31, 0xDEADBEEF, 4)[3:] + I.lts(5) + bytes([I.OVERFLOW]),
             I.source(7, 0x03A1, 2) + I.lts(0x0ABCDEF, tc=1)[:3],
             I.lts(0x0ABCDEF, tc=1)[3:] + I.source(2, 0x99, 1, hardware=True)]


def test_itm_rx_reference_line(backend):
    """The probe on a line built from the documents alone: a sync, source
    packets of each size (one of them split over two frames, a hardware
    source), local timestamps in format 2, in format 1 with three and four
    payload bytes and TC = 01, and an overflow, packed several to a frame
    as a TPIU may (Table 11-11: 1 to 8 bytes a frame)."""
    words = rx_run(backend, RX_FRAMES)
    assert words == expected_reports(I.parse(b"".join(RX_FRAMES)))


@model_only("a second rate and phase; the RTL runs the floor")
@pytest.mark.parametrize("half,phase", [(64, 1), (100, 3), (41, 2)])
def test_itm_rx_other_rates(backend, half, phase):
    """The same line at 64, 100 and 41 clocks a half bit, off the grid."""
    words = rx_run(backend, RX_FRAMES, half=half, phase=phase)
    assert words == expected_reports(I.parse(b"".join(RX_FRAMES)))


@model_only("an error path; the RTL runs the good frames")
def test_itm_rx_code_violation(backend):
    """A bit with no mid-bit transition inside a byte (Table 11-11: not a
    valid symbol) is reported as a line error, and the next frame is read."""
    bench = new_bench(backend)
    loom = start(backend, bench, [(program("itm_swo_rx"), 2)], {2: HALF})
    loom.run([3])
    bad = I.manchester_halves(I.source(1, 0x55, 1))
    bad[2 * 5 + 1] = bad[2 * 5]                  # bit 4 of the header: no transition
    levels = [0] * 6 + bad + [0] * 6 + I.manchester_halves(bytes([I.OVERFLOW]))
    src = bench.add(I.SwoSource("IN0", levels, HALF, bench.cycle + 400, 0))
    words = []
    while bench.cycle < src.end_cycle + 40 * HALF:
        bench.step(16 * HALF)
        words += loom.pop_available(3)
    assert words == [0x6000, 0x4000]


def test_itm_loopback(backend):
    """Source and probe together (threads 0, 2 and 3), OUT0 wired to IN0:
    a sync, writes of each size, an overflow and a timestamped write in
    Manchester at the floor; the probe reports exactly the packets the
    reference finds on the recorded line."""
    bench = new_bench(backend)
    rec = bench.add(I.SwoRecorder("OUT0"))
    bench.add(I.Wire("OUT0", "IN0"))
    rx = program("itm_swo_rx")
    tx = program("itm_swo_tx")
    loom = start(backend, bench, [(tx, 0), (rx, 2)], {0: HALF, 2: HALF})
    loom.run([3])
    loom.push(0, [I.TXMODE_MANCHESTER])
    words = []
    for cmd, _ in MIXED + [(cmd_source(9, 0xBEEF, 2, ts=True), None)]:
        loom.push(0, cmd)
        words += loom.pop_available(3)
    wait_idle(bench, rec, HALF)
    for _ in range(4):                       # OUTQ holds 4 words: drain it
        bench.step(16 * HALF)
        words += loom.pop_available(3)
    packets = I.parse(b"".join(frames_of(rec, I.TXMODE_MANCHESTER)))
    assert packets[-1][0] == "lts" and len(packets) == 7
    assert words == expected_reports(packets)
