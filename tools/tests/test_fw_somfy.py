"""L3 for the Somfy RTS programs, on the model and the RTL.

``firmware/somfy_tx.loom`` (thread 0; TX = OUT0) builds a frame from the
host's key, command, rolling code and address and sends it with its
wake-up, syncs and repeats; ``firmware/somfy_rx.loom`` (thread 1; RX =
IN1) decodes frames from a receiver module's data output. The reference is
``tools.protomodels.somfy``, written from the pushstack.wordpress.com
write-up and the rtl_433 decoder, and checked there against four frames
captured from a real remote (rtl_433_tests ``tests/Somfy-RTS``), which the
receiver decodes here byte for byte.

Expected values come from the sources (through the model's cited
constants) and from SEMANTICS, never from what the model or the RTL did.
The transmitter's edges are latched (SEMANTICS 6.10), so every pulse is a
whole number of ticks to the clock; each is checked against the sources'
figure within half a tick (37.75 us), the rounding the header states.

Clock and time scale. Every scenario counts clocks of the signed-off
45.45 MHz clock. The programs take their rate from the host (8 ticks a
604 us half-symbol). At the real rate, TICK_INT 3431 and TICK_FRAC 209, a
first frame is 212 ms, 9.6 M clocks, beyond the RTL budget; so the
scenarios run on a scaled time base, TICK_INT 16 (a half-symbol of 128
clocks, 214.5 times faster), stated here and in the README: the
program's logic is the same at any tick. Pulse lengths on the scaled
base are converted back to real microseconds by the factor 75.5 us a tick
(``EQ_HZ``, the clock that would make 16 clocks 75.5 us). One model
scenario runs at the real rate (``test_somfy_tx_real_rate``) and checks
every pulse of a first frame in real microseconds.

RTL budget, stated: three scenarios run there (tx first frame and repeat,
rx of the rtl_433 capture, tx and rx together), 296 k clocks with the
image loads (106 k, 58 k and 133 k; 165 s of Icarus); the rest are model
only, each with its reason. The PHY-GL-SDF candidate is
``test_somfy_rx_decodes_the_rtl433_capture`` (58 k clocks with the load).

Every body here is named ``test_somfy_*``: test/test_fw.py collects the
bodies of all modules into one namespace.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import somfy as S
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
TX_SRC = FIRMWARE / "somfy_tx.loom"
RX_SRC = FIRMWARE / "somfy_rx.loom"
CLOCK = 1e9 / 22                    # 45.45 MHz, the signed-off clock
TICK_US = S.HALF_US / 8             # 75.5 us
REAL_INT, REAL_FRAC = 3431, 209     # 3431.816 clocks at 45.45 MHz
TICK = 16                           # the scaled tick, clocks
EQ_HZ = TICK / (TICK_US * 1e-6)     # scaled clocks per real second
TOL_US = TICK_US / 2 + 1e6 / EQ_HZ  # half a tick, plus one clock

KEY, UP, DOWN, PROG = 0xA7, S.COMMANDS["UP"], S.COMMANDS["DOWN"], S.COMMANDS["PROG"]
ADDR, ROLL = 0x121300, 101          # Somfy_Remote.ino's example remote


def bench_for(backend):
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD"), imem_words=512)
    return backend.bench()


def command(key, cmd, repeats, rolling, address):
    """The four host words of somfy_tx (its header)."""
    return [key << 8 | cmd << 4 | repeats, rolling, address & 0xFFFF,
            address >> 16]


def report(plain, repeat):
    """The four report words of somfy_rx (its header) for the seven
    de-obfuscated bytes ``plain``; bit 8 from the sources' checksum rule."""
    bad = S.checksum(plain) != 0
    return [repeat << 9 | bad << 8 | plain[6], plain[5] << 8 | plain[4],
            plain[2] << 8 | plain[3], plain[0] << 8 | plain[1]]


def frames_of(pulses, quiet_us=20000):
    """Split a pulse train at silences of ``quiet_us`` or more."""
    out, cur = [], []
    for lv, us in pulses:
        cur.append((lv, us))
        if lv == 0 and us >= quiet_us:
            out.append(cur)
            cur = []
    return out + ([cur] if cur else [])


def test_somfy_programs_assemble_strict_with_no_diagnostic():
    """L2-DEADLINE: both programs clean under --strict, every pair proved
    at the .tick of 16 clocks, nothing unbounded, no ``.bounded`` and no
    late staged edge; 103 and 84 words, in threads 0 and 1, so they fit
    together."""
    tx = assemble_file(TX_SRC, isa=ISA, strict=True)
    rx = assemble_file(RX_SRC, isa=ISA, strict=True)
    for prog, thread, words in ((tx, 0, 103), (rx, 1, 84)):
        assert prog.diagnostics == [] and list(prog.threads) == [thread]
        rep = prog.deadlines[thread]
        assert rep.period == TICK and rep.pairs and not rep.infeasible
        assert not rep.unbounded and rep.worst_slack >= 5
        assert len(prog.words) == words
        assert all(thread * 128 <= a < thread * 128 + 128 for a in prog.words)


# ------------------------------------------------------------ transmitter
def start_tx(backend, tick=TICK, frac=0, extra=(), with_rx=False):
    bench = bench_for(backend)
    log = bench.add(S.EdgeLog("OUT0"))
    for m in extra:
        bench.add(m)
    loom = backend.loom(bench, isa=ISA)
    loom.load(assemble_file(TX_SRC, isa=ISA, strict=True))
    loom.write_csr(0, "TICK_INT", tick)
    if frac:
        loom.write_csr(0, "TICK_FRAC", frac)
    if with_rx:
        loom.load(assemble_file(RX_SRC, isa=ISA, strict=True))
        loom.write_csr(1, "TICK_INT", tick)
        loom.run([0, 1])
    else:
        loom.run(0)
    return bench, log, loom


def send(bench, log, loom, words, want, hz, tick):
    """Push one command, run until its last pulse (the silence) is over."""
    loom.push(0, words)
    assert bench.run_until(lambda: len(log.edges) >= len(want),
                           int(sum(us for _, us in want) * 1e-6 * hz * 1.05),
                           every=256)
    bench.step(int(want[-1][1] * 1e-6 * hz) + 4 * tick)
    return S.pulses_of_edges(log.edges, hz, end=bench.cycle)


def test_somfy_tx_first_frame_and_repeat(backend):
    """Up from Somfy_Remote.ino's remote (key 0xA7, rolling code 101,
    address 0x121300) with one repeat: on the pin, the wake-up, two
    hardware syncs, the software sync, the 56 bits and the silence, then
    seven syncs and the same bits again; every pulse within half a tick of
    the sources' figure and a whole number of ticks long; each frame
    decodes (rtl_433's PCM method) to the obfuscated bytes of the model."""
    bench, log, loom = start_tx(backend)
    frame = S.encode(KEY, UP, ROLL, ADDR)
    want = S.command_pulses(frame, 1)
    got = send(bench, log, loom, command(KEY, UP, 1, ROLL, ADDR), want, EQ_HZ, TICK)
    assert S.mismatches(got, want, TOL_US) == []
    assert all((b - a) % TICK == 0 for (a, _), (b, _) in zip(log.edges, log.edges[1:]))
    frames = frames_of(got)
    assert len(frames) == 3 and frames[0] == got[:2]        # wake-up, frame, repeat
    for f in frames[1:]:
        assert S.decode_pcm(S.pcm_of_pulses(f)) == frame
    syncs = [sum(1 for lv, us in f if lv and abs(us - S.HW_SYNC_US) <= TOL_US)
             for f in frames[1:]]
    assert syncs == [S.HW_SYNCS_FIRST, S.HW_SYNCS_REPEAT]


@model_only("real rate: a first frame is 9.6 M clocks at 45.45 MHz")
def test_somfy_tx_real_rate(backend):
    """At 45.45 MHz with TICK_INT 3431, TICK_FRAC 209 (3431.816 clocks, a
    tick of 75.5 us): Down, no repeat; every pulse of the frame in real
    microseconds within half a tick of the sources; the frame decodes."""
    bench, log, loom = start_tx(backend, tick=REAL_INT, frac=REAL_FRAC)
    frame = S.encode(KEY, DOWN, 0x1234, 0xABCDEF)
    want = S.command_pulses(frame, 0)
    got = send(bench, log, loom, command(KEY, DOWN, 0, 0x1234, 0xABCDEF),
               want, CLOCK, REAL_INT)
    assert S.mismatches(got, want, TICK_US / 2 + 0.1) == []
    assert S.decode_pcm(S.pcm_of_pulses(frames_of(got)[1])) == frame


# --------------------------------------------------------------- receiver
def start_rx(backend):
    bench = bench_for(backend)
    player = bench.add(S.Player("IN1"))
    loom = backend.loom(bench, isa=ISA)
    loom.load(assemble_file(RX_SRC, isa=ISA, strict=True))
    loom.write_csr(1, "TICK_INT", TICK)
    loom.run(1)
    return bench, player, loom


def rx_reports(backend, pulses, n):
    """Play ``pulses`` (real us, on the scaled base) into somfy_rx and
    return its first ``n`` words and whatever else it pushed."""
    bench, player, loom = start_rx(backend)
    player.t = bench.cycle + 200            # after the host's loading
    player.play(pulses, EQ_HZ)
    bench.step(player.t + 40 * TICK - bench.cycle)
    return loom.pop(1, n), loom.pop_available(1)


def capture_pulses(nbits, text):
    """A [TESTS] capture as pulses: 604 us characters, idle low around."""
    pcm = S.pcm_of_hex(nbits, text)
    return S.merge([(0, 2000.0)] + [(int(c), S.HALF_US) for c in pcm]
                   + [(0, S.GAP_US)])


def test_somfy_rx_decodes_the_rtl433_capture(backend):
    """The first frame captured from a real remote (rtl_433_tests
    codes_test.txt line 14, a retransmission) as 604 us characters: one
    report, id 12916042 (0xC5154A) and counter 1086 as rtl_433 decoded
    them (codes_test.json line 1), the key 0x98 and command 0xF of that
    remote's quirk, the checksum good, the repeat flag set (seven
    hardware syncs)."""
    nbits, text, ident, counter, nib = S.RTL433_CODES[0]
    got, rest = rx_reports(backend, capture_pulses(nbits, text), 4)
    assert got == [1 << 9 | ident >> 16, ident & 0xFFFF, counter, 0x98F4]
    assert rest == []


@model_only("the other three captures: the first runs on the RTL")
@pytest.mark.parametrize("index", [1, 2, 3])
def test_somfy_rx_decodes_the_other_captures(backend, index):
    """codes_test.txt lines 16, 18, 20: id and counter as rtl_433 decoded
    them (codes_test.json lines 2-4), the key's low nibble the button."""
    nbits, text, ident, counter, nib = S.RTL433_CODES[index]
    got, rest = rx_reports(backend, capture_pulses(nbits, text), 4)
    assert got[:3] == [1 << 9 | ident >> 16, ident & 0xFFFF, counter]
    assert got[3] >> 12 == 0x9 and (got[3] >> 8) & 0xF == nib
    assert (got[3] >> 4) & 0xF == 0xF and rest == []


@model_only("an error path; the good-frame paths run on the RTL")
def test_somfy_rx_flags_a_bad_checksum(backend):
    """A first frame whose checksum nibble is off by one (re-obfuscated,
    so only the check fails): reported with bit 8 set, bit 9 clear (two
    hardware syncs), the fields as sent."""
    plain = S.plain_frame(KEY, PROG, 0x0102, 0x030405)
    plain[1] ^= 1
    got, rest = rx_reports(backend, S.frame_pulses(S.obfuscate(plain), True), 4)
    assert got == report(plain, 0) and got[0] >> 8 & 1 and rest == []


@model_only("timing tolerance on the model; the RTL runs the nominal rate")
@pytest.mark.parametrize("scale", [0.85, 640 / 604, 1.15])
def test_somfy_rx_decodes_off_rate_frames(backend, scale):
    """Halves of 604 us times 0.85, 1.06 (640 us, the Arduino libraries'
    SYMBOL) and 1.15, inside the stated tolerance of 0.75 to 1.19: a first
    frame and a repeat both decoded."""
    frame = S.encode(KEY, DOWN, 0xBEEF, 0x5A5A5A)
    pulses = S.command_pulses(frame, 1, half_us=S.HALF_US * scale)
    got, rest = rx_reports(backend, pulses, 8)
    plain = S.deobfuscate(frame)
    assert got == report(plain, 0) + report(plain, 1) and rest == []


@model_only("outside the tolerance: an error path")
def test_somfy_rx_reports_a_frame_too_slow(backend):
    """Halves 1.3 times too long, outside the stated tolerance: the
    software sync's low half and the first bit's first half put the first
    mid-bit edge 2.6 halves after the sync's fall, past the window that
    closes at 2.5: one broken-frame word, bit 15 set, 0 bits taken, and
    nothing else."""
    frame = S.encode(KEY, UP, 7, 0x000001)
    pulses = S.frame_pulses(frame, True, half_us=S.HALF_US * 1.3)
    got, rest = rx_reports(backend, pulses, 1)
    assert got == [0x8000] and rest == []


# -------------------------------------------------------------- together
def test_somfy_tx_and_rx_together(backend):
    """somfy_tx on thread 0 sends Prog with one repeat; OUT0 is wired to
    IN1, somfy_rx on thread 1: two reports, the first a first frame, the
    second a repeat, each the plain frame the model builds."""
    wire = S.Wire("OUT0", "IN1")
    bench, log, loom = start_tx(backend, extra=[wire], with_rx=True)
    frame = S.encode(KEY, PROG, 0x0042, 0xC5154A)
    want = S.command_pulses(frame, 1)
    send(bench, log, loom, command(KEY, PROG, 1, 0x0042, 0xC5154A), want, EQ_HZ, TICK)
    plain = S.deobfuscate(frame)
    assert loom.pop(1, 8) == report(plain, 0) + report(plain, 1)
    assert loom.pop_available(1) == []
