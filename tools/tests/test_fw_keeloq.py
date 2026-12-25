"""L3 for the KeeLoq code-hopping programs, on the model and the RTL.

``firmware/keeloq_tx.loom`` (thread 0; TX = OUT0) is the HCS301-style key
fob: loaded once with a crypt key, serial number, discrimination value and
counter, it increments the counter at each press, encrypts it with the
KeeLoq block cipher on the chip and sends the 66-bit code word (preamble,
header, pulse-width bits, guard time), repeated while the button is held.
``firmware/keeloq_rx.loom`` (thread 2; RX = IN1) is the decoder: it reads
the pulse widths, decrypts the hopping code with the same key, checks the
serial number and the discrimination bits and the counter against the
data sheet's synchronization window, and reports to the host. The
reference is ``tools.protomodels.keeloq``, written from the Microchip
HCS301 data sheet (DS21143B) and the cipher's published description, and
checked there against two published test vectors.

Expected values come from the data sheet and the vectors (through the
model's cited constants) and from SEMANTICS, never from what the model or
the RTL did. The test key 0x0123456789ABCDEF and serial 0x1234567 are
chosen here; nothing is attacked or recovered.

Clock and time scale. Every scenario counts clocks of the signed-off
45.45 MHz clock. One tick of the transmitter is TE. At the data sheet's
TE of 400 us (TICK_INT 18180) a code word is 270 TE, 108 ms, 4.9 M
clocks, beyond the RTL budget; so the scenarios run with TE = 128 clocks
(2.82 us, TX TICK_INT 128) and the receiver's tick 4 clocks, a time base
142 times faster (the transmitter alone at 64 clocks, its proved floor),
stated here and in the README: the programs' logic is
the same at any TE. One model scenario (``test_keeloq_tx_real_te``) runs
at TE 400 us and checks every pulse in real microseconds against
Table 8-4.

The cipher runs on the chip between a press and the first preamble pulse
(and in the receiver after the last bit), about 73 k clocks each way:
those dominate the RTL time, so the RTL set is small and named in
``FW_README``; the rest are model only, each with its reason.

Every body here is named ``test_keeloq_*``: test/test_fw.py collects the
bodies of all modules into one namespace.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels import keeloq as K
from tools.tests.fw_backend import model_only

ISA = load()
FIRMWARE = REPO / "firmware"
TX_SRC = FIRMWARE / "keeloq_tx.loom"
RX_SRC = FIRMWARE / "keeloq_rx.loom"
CLOCK = 1e9 / 22                    # 45.45 MHz, the signed-off clock
CLK_US = 1e6 / CLOCK
TE = 128                            # scaled TE, clocks (TX TICK_INT)
TE_US = TE * CLK_US                 # 2.82 us on the scaled base
TX_TE = 64                          # the transmitter's floor, for its own RTL scenario
REAL_TE, REAL_FRAC = 18181, 209      # 18181.816 clocks: TE 400.0 us at 45.45 MHz
RX_TICK = 4                         # receiver's tick, clocks
TX_WORDS = 148                      # 20 spill into thread 1's quarter
RX_WORDS = 215                      # 87 spill into thread 3's quarter
KEY = 0x0123456789ABCDEF
SERIAL = 0x1234567
CONF = 0x167                        # DISC = 0x167 (the serial's 10 LSbs), OVR 0
DISC = CONF & 0x3FF
CIPHER_CLOCKS = 80000               # bound on press-to-P1, see the header


def bench_for(backend):
    if backend.name == "model":
        return backend.bench(features=("FIFO", "SETPD", "DMEM"), imem_words=512)
    return backend.bench()


def test_keeloq_programs_assemble_strict_with_no_diagnostic():
    """L2-DEADLINE: the transmitter clean under --strict, every pair proved
    at the .tick of 64 clocks with no late staged edge and nothing
    unbounded on a timed path; it takes 148 words from 0x000, 20 of them
    in thread 1's quarter. The receiver clean too (no deadline pair: it
    waits on levels with computed timeouts), 215 words from 0x100, 87 of
    them in thread 3's quarter. So the pair runs on threads 0 and 2, and
    threads 1 and 3 are not started."""
    tx = assemble_file(TX_SRC, isa=ISA, strict=True)
    rx = assemble_file(RX_SRC, isa=ISA, strict=True)
    assert tx.diagnostics == [] and list(tx.threads) == [0]
    assert rx.diagnostics == [] and list(rx.threads) == [2]
    rep = tx.deadlines[0]
    assert not rep.infeasible and not rep.unbounded
    assert rep.period == 64 and rep.pairs and rep.worst_slack >= 5
    assert len(tx.words) == TX_WORDS and max(tx.words) == TX_WORDS - 1
    rep = rx.deadlines[2]
    assert not rep.infeasible and not rep.unbounded and rep.pairs == []
    assert len(rx.words) == RX_WORDS and min(rx.words) == 256
    assert max(rx.words) == 256 + RX_WORDS - 1 and not set(tx.words) & set(rx.words)


def test_keeloq_model_matches_the_sources():
    """The cipher against [HAD]'s two published vectors, both ways; the
    code word 270 TE ([DS] Table 8-4) and its own waveform decoded back."""
    for key, plain, ciph in K.VECTORS:
        assert K.encrypt(plain, key) == ciph and K.decrypt(ciph, key) == plain
    w = K.press_words(KEY, SERIAL, 0b0010, CONF, 7, count=2)
    assert sum(n for _, n in K.word_te(w[0])) == K.WORD_TE == 270
    got = K.decode([(0, 1000.0)] + K.burst(w))
    assert [g["word"] for g in got] == w and [g["rpt"] for g in got] == [0, 1]
    assert K.decrypt(got[0]["hop"], KEY) == K.hop_plain(0b0010, CONF, 7)


# ------------------------------------------------------------ transmitter
def start_tx(backend, tick=TE, extra=(), counter=99, frac=0, rx_last=None):
    bench = bench_for(backend)
    log = bench.add(K.EdgeLog("OUT0"))
    for m in extra:
        bench.add(m)
    loom = backend.loom(bench, isa=ISA)
    loom.load(assemble_file(TX_SRC, isa=ISA, strict=True))
    loom.write_csr(0, "TICK_INT", tick)
    if frac:
        loom.write_csr(0, "TICK_FRAC", frac)
    if rx_last is None:
        loom.run(0)
    else:
        loom.load(assemble_file(RX_SRC, isa=ISA, strict=True))
        loom.write_csr(2, "TICK_INT", RX_TICK)
        loom.run([0, 2])
        loom.push(2, K.rx_config(KEY, SERIAL, DISC, rx_last))
    loom.push(0, K.tx_config(KEY, SERIAL, CONF, counter))
    return bench, log, loom


def run_words(bench, log, want, te_clocks):
    """Run until every pulse of ``want`` has started and the guard is
    over; the pin's pulses in us."""
    clocks = int(sum(us for _, us in want) / CLK_US)
    assert bench.run_until(lambda: len(log.edges) >= len(want),
                           clocks + CIPHER_CLOCKS + 20 * te_clocks, every=256)
    bench.step(int(want[-1][1] / CLK_US) + 64)
    return K.pulses_of_edges(log.edges, CLOCK, end=bench.cycle)


def test_keeloq_tx_sends_a_held_press(backend):
    """Configured with the counter at 99, a press of S1 (nibble 0b0100)
    held for two code words: on the pin the data sheet's waveform, every
    pulse to the clock ([DS] Figure 8-4: 12 preamble pulses of 1 TE, a
    10 TE header; Figure 4-1: a 0 2 TE high 1 TE low, a 1 1 TE high 2 TE
    low; Table 8-4: a 39 TE guard time, 270 TE a word) with every edge on
    the TE grid; the hopping code is the counter 100 encrypted under the
    key ([DS] p3: one step a press), the second word the same with RPT set
    ([DS] 5.3); the first pulse comes within the cipher's time of the
    press. TE is 64 clocks here, the transmitter's proved floor, to keep
    this gate-level candidate short."""
    bench, log, loom = start_tx(backend, tick=TX_TE)
    want = K.press_words(KEY, SERIAL, 0b0100, CONF, 100, count=2)
    pulses = K.burst(want, TX_TE * CLK_US)
    loom.push(0, K.tx_press(0b0100, count=2))
    t0 = bench.cycle
    got = run_words(bench, log, pulses, TX_TE)
    assert K.mismatches(got, pulses, CLK_US / 2) == []
    assert all((b - a) % TX_TE == 0 for (a, _), (b, _) in zip(log.edges, log.edges[1:]))
    assert 0 < log.edges[0][0] - t0 < CIPHER_CLOCKS
    dec = K.decode([(0, 100.0)] + got)
    assert [d["word"] for d in dec] == want
    assert K.decrypt(dec[0]["hop"], KEY) == K.hop_plain(0b0100, CONF, 100)


@model_only("the counter over three presses; the held press runs on the RTL")
def test_keeloq_tx_counter_steps_once_a_press(backend):
    """Three presses with other buttons and VLOW: each one code word whose
    hopping code decrypts to the stored counter plus one, plus two, plus
    three, with that press's buttons and DISC; VLOW in bit 64; the line low
    between presses."""
    bench, log, loom = start_tx(backend, counter=0xFFFE)
    words = []
    for k, (btn, vlow) in enumerate([(0b0001, 0), (0b1000, 1), (0b1111, 0)]):
        n0 = len(log.edges)
        loom.push(0, K.tx_press(btn, count=0, vlow=vlow))
        cnt = (0xFFFE + 1 + k) & 0xFFFF
        want = K.press_words(KEY, SERIAL, btn, CONF, cnt, count=1, vlow=vlow)
        pulses = K.burst(want, TE_US)
        assert bench.run_until(lambda: len(log.edges) >= n0 + len(pulses),
                               CIPHER_CLOCKS + 300 * TE, every=256)
        bench.step(int(pulses[-1][1] / CLK_US) + 64)
        got = K.pulses_of_edges(log.edges[n0:], CLOCK, end=bench.cycle)
        assert K.mismatches(got, pulses, CLK_US / 2) == []
        words += want
    plains = [K.decrypt(w & K.MASK32, KEY) for w in words]
    assert [p & 0xFFFF for p in plains] == [0xFFFF, 0x0000, 0x0001]
    assert [K.fields(w)["vlow"] for w in words] == [0, 1, 0]


@model_only("real TE: a code word is 4.9 M clocks at 45.45 MHz")
def test_keeloq_tx_real_te(backend):
    """At 45.45 MHz with TICK_INT 18181 and TICK_FRAC 209 (18181.816
    clocks, TE 400.0 us, [DS] Table 3-3 BSL 00): a press held for two
    code words, every pulse in real us within one clock of the model (the
    fractional tick rounds each edge to a clock) and on Table 8-4's
    typical figures (TE 400 us, a bit 1200 us, preamble 9.2 ms, header
    4.0 ms, guard 15.6 ms after the first word's bit 65, a word 108.0 ms
    from P1 to the next P1), TE inside its min/max column (260..660 us)."""
    te_us = (REAL_TE + REAL_FRAC / 256) * CLK_US
    bench, log, loom = start_tx(backend, tick=REAL_TE, frac=REAL_FRAC)
    want = K.press_words(KEY, SERIAL, 0b0010, CONF, 100, count=2)
    pulses = K.burst(want, te_us)
    loom.push(0, K.tx_press(0b0010, count=2))
    got = run_words(bench, log, pulses, REAL_TE)
    assert K.mismatches(got, pulses, CLK_US) == []
    assert abs(te_us - 400.0) < 0.01 and K.TE_MIN_US <= te_us <= K.TE_MAX_US
    assert abs(sum(us for _, us in got[:23]) - 9200) < 1          # TP
    assert abs(got[23][1] - 4000) < 1                              # TH
    assert all(abs(got[24 + 2 * i][1] + got[25 + 2 * i][1] - 1200) < 1
               for i in range(K.BITS - 1))                         # TBP
    assert got[154][0] == 1 and abs(got[154][1] - 800) < 1        # bit 65, RPT 0
    assert abs(got[155][1] - 400 - 15600) < 1                      # its low + TG
    assert abs(sum(us for _, us in got[:156]) - 108000) < 1        # P1 to P1


# --------------------------------------------------------------- receiver
RX_GAP_US = 2500.0                  # silence after a word: the decryption, 1.6 ms


def start_rx(backend, tick=RX_TICK, last=100):
    bench = bench_for(backend)
    player = bench.add(K.Player("IN1"))
    loom = backend.loom(bench, isa=ISA)
    loom.load(assemble_file(RX_SRC, isa=ISA, strict=True))
    loom.write_csr(2, "TICK_INT", tick)
    loom.run(2)
    loom.push(2, K.rx_config(KEY, SERIAL, DISC, last))
    return bench, player, loom


def rx_reports(backend, words, te_us=TE_US, tick=RX_TICK, last=100, gap_us=RX_GAP_US):
    """Play ``words`` (one code word each, a silence after each) into
    keeloq_rx and pop one two-word report per word as it comes; also
    whatever else it pushed by the end."""
    bench, player, loom = start_rx(backend, tick, last)
    player.t = bench.cycle + 200
    for w in words:
        player.play([(0, 100.0)] + K.burst([w], te_us) + [(0, gap_us)], CLOCK)
    got = [loom.pop(2, 2, max_polls=10 ** 6) for _ in words]
    bench.step(max(0, player.t - bench.cycle) + 2000)
    return got, loom.pop_available(2)


def expected(words, last=100, key=KEY):
    rx = K.Receiver(key, SERIAL, DISC, last)
    out = []
    for w in words:
        status, cnt = rx.take(w)
        out.append(K.rx_report(status, cnt, w))
    return out


def press(counter, buttons=0b0100, count=1, key=KEY, serial=SERIAL, conf=CONF):
    return K.press_words(key, serial, buttons, conf, counter, count)


def test_keeloq_rx_takes_a_counter_jump_and_blocks_its_replay(backend):
    """Stored counter 100; a code word with counter 105 (5 ahead, inside the
    16-code Single Operation window of [DS] 7.3) is accepted, with its
    buttons; the same code word again (a recorded replay) is blocked, as
    it is now the stored counter ([DS] Figure 7-3, the blocked window)."""
    w = press(105, buttons=0b1001)
    got, rest = rx_reports(backend, [w[0], w[0]])
    assert got == expected([w[0], w[0]]) and rest == []
    assert [g[0] >> 12 for g in got] == [K.ACCEPT, K.BLOCKED]
    assert got[0] == [(K.ACCEPT << 12) | 0b1001, 105]


@model_only("the window's other branches; the jump and the replay run on the RTL")
def test_keeloq_rx_resynchronizes_and_blocks_old_codes(backend):
    """From a stored 100: 101 accepted; 99 (behind) blocked; 600 (500 ahead,
    in the 32K Double Operation window) pending and not acted on; 601,
    the next sequential code, accepted on resynchronization ([DS] 7.3);
    602 then accepted in the single window; 40000 (beyond 32K ahead)
    blocked."""
    words = [press(c)[0] for c in (101, 99, 600, 601, 602, 40000)]
    got, rest = rx_reports(backend, words)
    assert got == expected(words) and rest == []
    assert [g[0] >> 12 for g in got] == [K.ACCEPT, K.BLOCKED, K.PENDING, K.RESYNC,
                                         K.ACCEPT, K.BLOCKED]
    assert [g[1] for g in got] == [101, 99, 600, 601, 602, 40000]


@model_only("checks of the serial number and the key; the accepting path runs on the RTL")
def test_keeloq_rx_rejects_other_remotes_and_keys(backend):
    """A code word with another serial number is not decrypted (status 5,
    counter 0); one with the right serial but made with another key fails
    the discrimination check ([DS] 7.2, status 6); then a good one from
    the learned remote, held for two code words with VLOW set, is
    accepted once, its repeat (RPT set, same counter) blocked."""
    other = press(101, serial=0x7654321)[0]
    wrong = press(101, key=KEY ^ 0x10)[0]
    good = K.press_words(KEY, SERIAL, 0b0001, CONF, 101, count=2, vlow=1)
    words = [other, wrong] + good
    got, rest = rx_reports(backend, words)
    assert got == expected(words) and rest == []
    assert [g[0] >> 12 for g in got] == [K.BAD_SERIAL, K.BAD_DISC, K.ACCEPT, K.BLOCKED]
    assert got[0][1] == 0 and (got[3][0] >> 4) & 3 == 0b11


@model_only("real TE: a code word is 4.9 M clocks at 45.45 MHz")
@pytest.mark.parametrize("te_us", [260.0, 400.0, 660.0])
def test_keeloq_rx_real_te(backend, te_us):
    """At 45.45 MHz with the receiver's tick 10.01 us (TICK_INT 455): one
    press at [DS] Table 8-4's TE minimum, typical and maximum (260, 400,
    660 us), each decoded and accepted; the receiver is not told the TE."""
    w = press(110)
    got, rest = rx_reports(backend, w, te_us=te_us, tick=455, gap_us=5000.0)
    assert got == expected(w) and rest == []
    assert got[0][0] >> 12 == K.ACCEPT


# -------------------------------------------------------------- together
def test_keeloq_tx_and_rx_together(backend):
    """keeloq_tx on thread 0 and keeloq_rx on thread 2, OUT0 wired to IN1,
    the same key, serial and DISC loaded into both (the learned pair);
    the transmitter's stored counter 99, the receiver's 99: a press of S0
    is encrypted on the chip, sent, decrypted on the chip and accepted
    with counter 100 and its buttons."""
    wire = K.Wire("OUT0", "IN1")
    bench, log, loom = start_tx(backend, extra=[wire], counter=99, rx_last=99)
    loom.push(0, K.tx_press(0b0010))
    got = loom.pop(2, 2, max_polls=10 ** 6)
    want = press(100, buttons=0b0010)
    assert [got] == expected(want, last=99) == [[(K.ACCEPT << 12) | 0b0010, 100]]
    bench.step(50 * TE)
    assert loom.pop_available(2) == []
