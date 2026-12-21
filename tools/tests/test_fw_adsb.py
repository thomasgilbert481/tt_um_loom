"""L3 for the Mode S / ADS-B receiver, on the model and the RTL.

``firmware/adsb_rx.loom`` (thread 0; RX = IN0) decodes replies from a
1090 MHz detector's logic output. The reference is
``tools.protomodels.adsb``, written from "The 1090 Megahertz Riddle" and
dump1090, and checked there against the book's DF17 frame and its parity
examples; the receiver decodes the book's frame here word for word.

Expected values come from the sources (through the model's cited
constants and its long-division remainder) and from the program header's
report layout, never from what the model or the RTL did.

Clock and rate. Every scenario runs at the signed-off 45.45 MHz clock and
at the real 1 Mbit/s: one tick is half a bit, TICK_INT 22 and TICK_FRAC
186 (22.727 clocks). A long reply is 120 us, 5.5 k clocks, and its
decoding about 6 k more, so no scaled time base is needed.

RTL budget, stated: two scenarios run there (the book's DF17 frame, and
the same frame with one bit flipped), 1.34 ms simulated each (about 61 k
clocks with the image load and the host's reads; 34 s of Icarus each);
the rest are model only, each with its reason. The PHY-GL-SDF candidate is
``test_adsb_rx_decodes_the_riddle_df17`` (1.34 ms simulated).

Every body here is named ``test_adsb_*``: test/test_fw.py collects the
bodies of all modules into one namespace.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import adsb as A
from tools.tests.fw_backend import MODEL as A_MODEL, model_only

ISA = load()
SRC = REPO / "firmware" / "adsb_rx.loom"
CLOCK = 1e9 / 22                    # 45.45 MHz, the signed-off clock
TICK_INT, TICK_FRAC = 22, 186       # 22.727 clocks: half a bit
CHIP = CLOCK * A.CHIP_US * 1e-6     # clocks a chip (0.5 us)
WORDS = 174                         # code and the 16-word buffer


def bench_for(backend):
    if backend.name == "model":
        return backend.bench(features=("FIFO", "BE", "DMEM"), imem_words=512)
    return backend.bench()


def report(frame, pairs_ok=True):
    """The program's report (its header) for a frame the sources define:
    word 1 the flags, DF and remainder bits 23:16, word 2 remainder bits
    15:0, then the bytes two a word, first byte high."""
    rem = A.frame_remainder(frame)
    df = frame[0] >> 3
    long_ = A.length_of_df(df) == A.LONG_BITS
    w1 = ((rem == 0) << 15 | long_ << 14 | (not pairs_ok) << 13
          | df << 8 | rem >> 16)
    data = bytes(frame) + (b"\0" if len(frame) % 2 else b"")
    return [w1, rem & 0xFFFF] + [data[i] << 8 | data[i + 1]
                                 for i in range(0, len(data), 2)]


def test_adsb_program_assembles_strict_with_no_diagnostic():
    """L2-DEADLINE: clean under --strict, every pair proved at the .tick
    of 22 clocks, nothing unbounded, no ``.bounded``; 174 words in
    0x000..0x0BF (thread 0's quarter and the start of thread 1's)."""
    prog = assemble_file(SRC, isa=ISA, strict=True)
    assert prog.diagnostics == [] and list(prog.threads) == [0]
    rep = prog.deadlines[0]
    assert rep.period == 22 and rep.pairs and not rep.infeasible
    assert not rep.unbounded and rep.worst_slack >= 2
    assert len(prog.words) == WORDS
    assert all(0 <= a < 0xC0 for a in prog.words)


def test_adsb_model_matches_the_riddle():
    """The model against the book: the DF17 frame's remainder is 0 and it
    reads DF 17, ICAO 4840D6; the worked parity example gives AA4BDA; the
    two pyModeS examples give 0 and 16; encoding the DF17 body gives the
    book's frame back; dump1090's length rule."""
    f = bytes.fromhex(A.RIDDLE_DF17)
    assert A.frame_remainder(f) == 0
    d = A.decode_chips(A.chips_of(f))
    assert d.df == 17 and d.frame == f and d.pairs_ok and d.frame[1:4].hex() == "4840d6"
    body, want = A.RIDDLE_PARITY
    assert A.remainder(A.bits_of(bytes.fromhex(body) + b"\0\0\0")) == want
    for text, rem in A.PYMODES_REMAINDERS:
        assert A.frame_remainder(bytes.fromhex(text)) == rem
    assert A.encode(f[:11]) == f
    assert [A.length_of_df(df) for df in (0, 4, 5, 11, 16, 17, 20, 24)] == \
        [56] * 4 + [112] * 4


# --------------------------------------------------------------- receiver
def start(backend):
    bench = bench_for(backend)
    player = bench.add(A.Player("IN0"))
    loom = backend.loom(bench, isa=ISA)
    loom.load(assemble_file(SRC, isa=ISA, strict=True))
    loom.write_csr(0, "TICK_INT", TICK_INT)
    loom.write_csr(0, "TICK_FRAC", TICK_FRAC)
    loom.run(0)
    return bench, player, loom


def rx(backend, pulses, n):
    """Play ``pulses`` (real us) into IN0 and return the first ``n``
    report words and whatever else the program pushed."""
    bench, player, loom = start(backend)
    player.t = bench.cycle + 200            # after the host's loading
    player.play(pulses, CLOCK)
    bench.step(player.t + 100 - bench.cycle)
    got = loom.pop(0, n)
    bench.step(2000)
    return got, loom.pop_available(0)


RIDDLE = bytes.fromhex(A.RIDDLE_DF17)


def test_adsb_rx_decodes_the_riddle_df17(backend):
    """The book's DF17 frame 8D4840D6202CC371C32CE0576098 as ideal 0.5 us
    pulses at 1 Mbit/s: one report, CRC good, 112 bits, no pair error,
    DF 17, remainder 0, the 14 bytes."""
    got, rest = rx(backend, A.frame_pulses(RIDDLE, lead_us=2.0), 9)
    assert got == report(RIDDLE) == [0xD100, 0, 0x8D48, 0x40D6, 0x202C,
                                     0xC371, 0xC32C, 0xE057, 0x6098]
    assert rest == []


def test_adsb_rx_flags_a_flipped_bit(backend):
    """The same frame with bit 60 (in the ME field) inverted, sent as a
    valid pulse-position bit: CRC bad (bit 15 clear), no pair error, the
    remainder the book's long division gives (not zero), the bytes as
    received."""
    bad = bytearray(RIDDLE)
    bad[60 // 8] ^= 0x80 >> (60 % 8)
    bad = bytes(bad)
    want = report(bad)
    assert want[0] >> 15 == 0 and (want[0] & 0xFF, want[1]) != (0, 0)
    got, rest = rx(backend, A.frame_pulses(bad, lead_us=2.0), 9)
    assert got == want and rest == []


@model_only("a 56-bit reply: the 112-bit path runs on the RTL")
def test_adsb_rx_decodes_a_short_df11(backend):
    """A DF11 all-call reply (CA 5, address 4840D6, interrogator code 0,
    so the remainder is 0): 56 bits, four message words, the last low byte
    0."""
    f = A.encode(bytes([11 << 3 | 5, 0x48, 0x40, 0xD6]))
    got, rest = rx(backend, A.frame_pulses(f, lead_us=2.0), 6)
    assert got == report(f) and got[0] == 0x8B00 and rest == []


@model_only("address parity: the remainder path runs on the RTL")
def test_adsb_rx_recovers_a_df4_address(backend):
    """A DF4 surveillance reply whose parity is overlaid with the address
    4840D6 ([RIDDLE]'s address-parity scheme): the remainder reported is
    the address."""
    f = A.encode(bytes([4 << 3, 0x00, 0x1A, 0x38]), overlay=0x4840D6)
    got, rest = rx(backend, A.frame_pulses(f, lead_us=2.0), 6)
    assert got == report(f) and (got[0] & 0xFF) << 16 | got[1] == 0x4840D6
    assert rest == []


@model_only("an error path")
def test_adsb_rx_flags_a_bit_with_equal_halves(backend):
    """Bit 70 sent with a pulse in both halves (not pulse-position): bit
    13 set, the bit taken as its first half (a 1), so the remainder is
    the remainder of the frame with that bit 1."""
    chips = list(A.chips_of(RIDDLE))
    i = 16 + 2 * 70
    chips[i] = chips[i + 1] = "1"
    taken = A.decode_chips("".join(chips))
    assert not taken.pairs_ok
    got, rest = rx(backend, [(0, 2.0)] + A.pulses_of_chips("".join(chips)), 9)
    assert got == report(taken.frame, pairs_ok=False) and rest == []


@model_only("hunting: the RTL scenarios start on a clean preamble")
def test_adsb_rx_ignores_a_lone_pulse_before_a_frame(backend):
    """A lone 0.5 us pulse 20 us before the frame: its chips do not match
    the preamble, the program hunts again and reports the frame once."""
    pulses = [(0, 2.0), (1, 0.5), (0, 20.0)] + A.frame_pulses(RIDDLE)
    got, rest = rx(backend, pulses, 9)
    assert got == report(RIDDLE) and rest == []


# ----------------------------------------------------------------- timing
def sample_offsets(phase):
    """Every ``SHI`` of one frame, as the clock it samples counted from the
    start of its 0.5 us chip: a sample in X cycle ``x`` reads the pad as
    sampled at edge ``x - 1`` (SEMANTICS 3), the level of cycle ``x - 2``."""
    bench, player, loom = start(A_MODEL)
    shi = ISA.encode("SHI")
    xs = []
    bench.add_observer(lambda r: xs.append(r.x_cycle) if r is not None
                       and r.thread == 0 and r.done and r.ir == shi else None)
    player.t = bench.cycle + 200 + phase
    player.play(A.frame_pulses(RIDDLE), CLOCK)
    rise = player.edges[0][0]
    bench.step(player.t + 100 - bench.cycle)
    assert len(xs) == 16 + 2 * A.LONG_BITS
    return [(x - 2) - (rise + i * CHIP) for i, x in enumerate(xs)]


@model_only("measured with the model's retire records (X cycles)")
def test_adsb_rx_samples_inside_every_half_bit(backend):
    """The spec's window for a sample is its 0.5 us chip, 22.73 clocks at
    45.45 MHz ([RIDDLE]: pulses of 0.5 us on a 0.5 us grid). For the
    first rise at each of the 4 slot phases (and two more), all 240
    samples of a long frame land 8 to 17 clocks into their chip, at least
    5.9 clocks from either end (the header's figure)."""
    lo, hi = [], []
    for phase in range(6):
        offs = sample_offsets(phase)
        lo.append(min(offs))
        hi.append(max(offs))
    assert min(lo) >= 8 and max(hi) <= 17 < CHIP - 5.7


@model_only("timing tolerance on the model; the RTL runs ideal pulses")
@pytest.mark.parametrize("width_us", [0.40, 0.45])
@pytest.mark.parametrize("phase", [0, 1, 2, 3])
def test_adsb_rx_takes_narrow_pulses(backend, width_us, phase):
    """Pulses of 0.40 and 0.45 us (narrower than the nominal 0.5; the
    tolerance itself is in ICAO Annex 10, not read) at each slot phase:
    the book's frame decodes, CRC good."""
    lead = 2.0 + phase * 1e6 / CLOCK
    got, rest = rx(backend, A.frame_pulses(RIDDLE, width_us=width_us,
                                           lead_us=lead), 9)
    assert got == report(RIDDLE) and rest == []


@model_only("two frames: one frame each runs on the RTL")
def test_adsb_rx_decodes_two_replies_in_a_row(backend):
    """The DF17 frame, 400 us of silence (the decode, about 150 us, and
    the host's reads of the first report fit in it), then the DF4 reply:
    two reports, in order."""
    df4 = A.encode(bytes([4 << 3, 0x00, 0x1A, 0x38]), overlay=0x4840D6)
    bench, player, loom = start(backend)
    player.t = bench.cycle + 200
    player.play(A.frame_pulses(RIDDLE, lead_us=2.0), CLOCK)
    first_end = player.t
    player.play([(0, 400.0)] + A.frame_pulses(df4), CLOCK)
    bench.step(first_end - bench.cycle)
    got = loom.pop(0, 9)
    assert bench.cycle < first_end + 400e-6 * CLOCK     # read before the next
    bench.step(max(0, player.t + 100 - bench.cycle))
    got += loom.pop(0, 6)
    bench.step(2000)
    assert got == report(RIDDLE) + report(df4) and loom.pop_available(0) == []
