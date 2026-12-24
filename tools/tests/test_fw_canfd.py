"""L3 for the CAN FD transmitter, on the model and the RTL.

``firmware/canfd_tx.loom`` (thread 0; TX = OUT0, RX = IN0) sends one CAN FD
base-format data frame with bit-rate switching per host command and reads
the ACK slot back. The reference is ``tools.protomodels.canfd``, written
from Bosch "CAN with Flexible Data-Rate Specification" 1.0 (2012) and
checked there against the RevEng catalogue's CRC-17/CAN-FD and
CRC-21/CAN-FD check values. The frame is Bosch 1.0 (non-ISO CAN FD); ISO
11898-1:2015 was not read and is not tested.

Expected values come from the specification (through the model's cited
rules: DLC table, stuffing, fixed stuff bits, CRC, the intermediate BRS and
CRC delimiter lengths of Bosch section 8) and from SEMANTICS, never from
what the model or the RTL did. Every TX edge is checked against where the
spec puts it, timed from the SOF edge: within 3 clocks, the slot grid of
SEMANTICS 2 (every edge leaves by SHO one slot after its tick's WAITD, so
all edges share one lag and only the 0..3-clock grid dither remains).

Clock and rates. Every scenario counts clocks of the signed-off 45.45 MHz
clock. The tick is a quarter of the data bit. The RTL scenarios run at a
6-clock tick with R = 4: data bit 24 clocks (1.894 Mbit/s), nominal bit 96
clocks (473 kbit/s), sample points NSP 13 of 16 ticks, DSP 3 of 4; that is
the real pair within 6 %, chosen so the data bit is a whole number of
slots. One scenario, on both backends, runs the real pair, 500 kbit/s and
2 Mbit/s (TICK_INT 5, TICK_FRAC 174: 5.68 clocks), and checks every bit
time in nanoseconds. The 64-byte frame (CRC-21) runs on the model only.

RTL budget, stated: four scenarios (4 bytes acked, 12 bytes not acked, the
real pair, the CRC error), each about 95 k to 110 k clocks, most of it the
host loading the 316-word image.

The PHY-GL-SDF candidate is ``test_canfd_tx_four_bytes_acked``.

Every body here is named ``test_canfd_*``: test/test_fw.py collects the
bodies of all modules into one namespace.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import canfd as C
from tools.tests.fw_backend import model_only

ISA = load()
TX_SRC = REPO / "firmware" / "canfd_tx.loom"
CLOCK = 1e9 / 22                    # 45.45 MHz, the signed-off clock
NS = 22.0                           # one clock in ns
TX_WORDS = 316

#: (nominal bit, nominal sample point, data bit, data sample point) in ticks
TIMING = (16, 13, 4, 3)
R = 4
TICK = 6                            # RTL and most model scenarios, clocks
REAL_TICK = (5, 174)                # 5.68 clocks: 2 Mbit/s data, 500 kbit/s nominal


def config_word(timing=TIMING):
    nbt, nsp, dbt, dsp = timing
    assert dbt == 4 and nbt % 4 == 0
    return (nsp << 8) | ((nbt // 4) << 2) | dsp


def frame_words(frame):
    words = [(frame.ident << 5) | (frame.esi << 4) | frame.dlc]
    data = frame.data + (b"\0" if len(frame.data) % 2 else b"")
    words += [(data[i] << 8) | data[i + 1] for i in range(0, len(data), 2)]
    return words


def bench_for(backend):
    if backend.name == "model":
        return backend.bench(features=("FIFO", "BE", "BEENC", "SETPD", "DMEM"),
                             imem_words=512)
    return backend.bench()


def send(backend, frame, tick=(TICK, 0), timing=TIMING, ack=True):
    """Load, start, configure and send ``frame``; returns (status, bus,
    tick in clocks)."""
    ticks = tick[0] + tick[1] / 256.0
    bench = bench_for(backend)
    bus = bench.add(C.Bus(bench.pad("OUT0"), bench.pad("IN0"), frame,
                          timing, ticks, ack))
    loom = backend.loom(bench, isa=ISA)
    loom.load(assemble_file(TX_SRC, isa=ISA, strict=True))
    loom.write_csr(0, "TICK_INT", tick[0])
    loom.write_csr(0, "TICK_FRAC", tick[1])
    loom.run(0)
    loom.push(0, [config_word(timing)] + frame_words(frame))
    status = loom.pop(0, max_polls=4000)[0]
    bench.step(64)
    return status, bus, ticks


def check_wire(frame, bus, ticks, timing=TIMING, slack=3.0):
    """TX against the spec: every edge where Bosch puts it (from SOF) within
    ``slack`` clocks, no other edge, and the bits read at their sample
    points decode to the frame."""
    want = C.ideal_edges(frame, timing, ticks)
    got = bus.edges
    assert got and got[0][1] == 0, "no SOF"
    t0 = got[0][0]
    assert [lv for _, lv in got] == [lv for _, lv in want]
    errs = [(c - t0) - w for (c, _), (w, _) in zip(got, want)]
    assert max(abs(e) for e in errs) <= slack, errs
    dur = [d * ticks for d in frame.durations(*timing)]
    sp = []
    for i, d in enumerate(frame.durations(*timing)):
        inside = i > frame.brs and i < frame.delim and frame.brs_bit
        sp.append((timing[3] if inside else min(timing[1], d - 1)) * ticks)
    bits = C.sample(got, dur, sp)
    d = C.decode(bits)
    assert d.ok and d.ident == frame.ident and d.data == frame.data
    assert d.edl == 1 and d.brs == 1 and d.esi == frame.esi
    return errs


def test_canfd_tx_assembles_strict_with_no_diagnostic():
    """L2-DEADLINE: clean under --strict, every pair proved at the 5-clock
    tick (data bit 20 clocks), nothing unbounded on a timed path, thread 0
    only; code below the buffer (0x1C0) and the variables (0x1F0)."""
    prog = assemble_file(TX_SRC, isa=ISA, strict=True)
    assert prog.diagnostics == [] and list(prog.threads) == [0]
    rep = prog.deadlines[0]
    assert not rep.infeasible and not rep.unbounded
    assert rep.period == 5 and rep.pairs and rep.worst_slack >= 0
    assert len(prog.words) == TX_WORDS and max(prog.words) < 0x1C0


def test_canfd_model_matches_the_sources():
    """The model against its sources: the RevEng check values of
    CRC-17/CAN-FD (0x04F03) and CRC-21/CAN-FD (0x0ED841); the DLC table
    (Bosch p12); CRC_17 up to 16 bytes, CRC_21 above (p13); a fixed stuff
    bit before every fourth CRC bit from the first, inverse of the bit
    before (p22): 5 in a CRC_17 sequence, 6 in a CRC_21; transmitter and
    receiver halves agree, and one flipped CRC bit is a CRC error."""
    assert C.crc_bytes(b"123456789", 17, C.CRC17_POLY) == 0x04F03
    assert C.crc_bytes(b"123456789", 21, C.CRC21_POLY) == 0x0ED841
    assert C.DLC_LEN[9:] == (12, 16, 20, 24, 32, 48, 64)
    for n, width, fixed in ((0, 17, 5), (16, 17, 5), (20, 21, 6), (64, 21, 6)):
        f = C.Frame(0x5A5, bytes(range(n)))
        assert f.width == width and len(f.fixed) == fixed
        assert all(f.bits[i] != f.bits[i - 1] for i in f.fixed)
        d = C.decode(f.wire())
        assert d.ok and d.data == f.data
    bad = C.decode(C.Frame(0x123, b"\x01\x02", crc_flip=1 << 3).wire())
    assert not bad.crc_ok and not bad.stuff_error


def test_canfd_tx_four_bytes_acked(backend):
    """ID 0x123, 4 bytes (DLC 4, CRC_17), acknowledged: every TX edge where
    the spec puts it within 3 clocks (nominal 16 ticks, BRS 13 + 4 - 3 =
    14, data 4, CRC delimiter 3 + 16 - 13 = 6, Bosch section 8), the bits
    decode to the frame with the right CRC and fixed stuff bits; the status
    says ACK seen and counts ESI to the delimiter."""
    frame = C.Frame(0x123, bytes([0xDE, 0xAD, 0xBE, 0xEF]))
    status, bus, ticks = send(backend, frame)
    check_wire(frame, bus, ticks)
    assert status & 1 == 0
    assert status >> 4 == frame.delim - frame.brs


def test_canfd_tx_twelve_bytes_no_ack(backend):
    """DLC 9 (12 bytes, a code CAN does not have), nobody ACKs: the frame
    is right on the wire and the status reports no ACK (Bosch 6.1, the
    ACKNOWLEDGMENT-ERROR a transmitter detects)."""
    frame = C.Frame(0x7FF, bytes(range(0xA0, 0xAC)))
    assert frame.dlc == 9
    status, bus, ticks = send(backend, frame, ack=False)
    check_wire(frame, bus, ticks)
    assert status & 1 == 1
    assert status >> 4 == frame.delim - frame.brs


@model_only("64 data bytes: about 195 k clocks with the build and the host's 32 data words; the 4- and 12-byte frames run on the RTL")
def test_canfd_tx_sixty_four_bytes_crc21(backend):
    """DLC 15, 64 bytes of zeros and ones mixed (many stuff bits), CRC_21
    with its six fixed stuff bits, ESI recessive: decoded and timed."""
    data = bytes([0x00] * 20 + [0xFF] * 20 + list(range(24)))
    frame = C.Frame(0x000, data, esi=1)
    assert frame.dlc == 15 and frame.width == 21 and len(frame.stuff) > 10
    status, bus, ticks = send(backend, frame)
    check_wire(frame, bus, ticks)
    assert status & 1 == 0 and status >> 4 == frame.delim - frame.brs


def test_canfd_tx_real_500k_2m(backend):
    """500 kbit/s nominal, 2 Mbit/s data at 45.45 MHz (tick 5 + 174/256
    clocks): every edge within 4 clocks (88 ns) of the spec's place (the
    3-clock slot grid plus under 1 clock where a fractional tick lands on
    a clock edge, SEMANTICS 4); the
    nominal bit 2000 ns, the data bit 500 ns, BRS (13 + 1) / 16 of 2000 ns
    ... 1750 ns, CRC delimiter 750 ns, each within 0.1 % from the tick's
    rounding, plus the grid; 2 bytes, CRC_17."""
    frame = C.Frame(0x2A5, b"\x55\x0F")
    status, bus, ticks = send(backend, frame, tick=REAL_TICK)
    assert abs(ticks * 4 * NS - 500.0) < 0.5            # data bit, ns
    assert abs(ticks * 16 * NS - 2000.0) < 2.0          # nominal bit, ns
    dur = frame.durations(*TIMING)
    assert abs(dur[frame.brs] * ticks * NS - 1750.0) < 2.0
    assert abs(dur[frame.delim] * ticks * NS - 750.0) < 1.0
    errs = check_wire(frame, bus, ticks, slack=4.0)
    assert max(abs(e) for e in errs) * NS <= 88.0
    assert status & 1 == 0


def test_canfd_crc_error_is_seen_on_a_corrupted_wire(backend):
    """One CRC error: the transmitter's frame with one data bit flipped on
    the wire (no stuff boundary nearby) decodes with a CRC error and no
    stuff error, so the decode in the other scenarios is not vacuous; the
    same wire unflipped decodes clean."""
    frame = C.Frame(0x123, bytes([0x5A, 0x5A]))
    status, bus, ticks = send(backend, frame)
    dur = [d * ticks for d in frame.durations(*TIMING)]
    sp = [3 * ticks if frame.brs < i < frame.delim else 13 * ticks
          for i in range(len(dur))]
    bits = C.sample(bus.edges, dur, sp)[:frame.delim + 1]
    assert C.decode(bits).ok
    k = frame.brs + 8                      # a data bit of 0x5A (0101 1010)
    bits[k] ^= 1
    d = C.decode(bits)
    assert not d.crc_ok and not d.stuff_error


@model_only("more bit timings; the RTL runs R = 4 at two ticks")
@pytest.mark.parametrize("timing, ident, data", [
    ((8, 6, 4, 3), 0x000, b""),                 # R = 2, DLC 0
    ((8, 4, 4, 3), 0x7F0, bytes([0xFF] * 8)),   # R = 2, NSP 50 %, stuff-heavy
    ((40, 32, 4, 2), 0x555, bytes(range(16))),  # R = 10, DSP 50 %, DLC 10
])
def test_canfd_tx_other_bit_timings(backend, timing, ident, data):
    """Other host timings (R = 2 and 10, other sample points, DLC 0, 8 and
    10): every edge where Bosch section 8 puts it within 3 clocks, the
    frame decoded, the status count right."""
    frame = C.Frame(ident, data)
    status, bus, ticks = send(backend, frame, timing=timing)
    check_wire(frame, bus, ticks, timing=timing)
    assert status & 1 == 0 and status >> 4 == frame.delim - frame.brs
