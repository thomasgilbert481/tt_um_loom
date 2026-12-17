"""L3-AMIGA-KBD on the model and the RTL: firmware/amiga_kbd.loom (the
keyboard) and firmware/amiga_host.loom (the computer).

``tools.protomodels.amiga_kbd`` is the reference: the encoding, a
computer model (the far end for the keyboard program) and a keyboard
model (the far end for the computer program), written from the Amiga
Hardware Reference Manual's appendix H as its docstring cites. Each model
checks every edge the program makes against the manual's figures and
records a breach in ``violations``; a test asserts that list is empty as
well as the bytes. Expected values come from the manual through the
model, from the programs' headers (pins, tick, host words) and from
SEMANTICS (slots of 4 clocks, ticks), never from what the model or the
RTL did.

Clock. Every scenario runs at the chip's signed-off clock, 45.45 MHz
(22 ns). Both programs tick at Q = 909 clocks, 20.0 us: a keyboard bit is
three ticks (60 us), a byte 21.8 k clocks; the computer's handshake is 6
ticks (100 to 120 us). The keyboard's 143 ms timeout is 6.5 M clocks:
the scenarios that wait it out run on the model only.

Pins. amiga_kbd (thread 1): KCLK = BIDIR0, KDAT = BIDIR1. amiga_host
(thread 0): KCLK = BIDIR2, KDAT = BIDIR3. Open drain on all four, the
bench's pull-ups on all four (``pullups=0b1111``). On two threads the
:class:`Board` wires BIDIR0 to BIDIR2 and BIDIR1 to BIDIR3.
"""

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels.amiga_kbd import (LOST_SYNC, POWER_END, POWER_UP,
                                         AmigaComputerModel,
                                         AmigaKeyboardModel, key, rotl,
                                         wire_bits)
from tools.protomodels.bench import Model, pad_of
from tools.tests.fw_backend import model_only

ISA = load()
IMEM = 512
FW = REPO / "firmware"
KBD = assemble_file(FW / "amiga_kbd.loom", isa=ISA, imem_words=IMEM,
                    strict=True)
HOST = assemble_file(FW / "amiga_host.loom", isa=ISA, imem_words=IMEM,
                     strict=True)

CLOCK_HZ = 45.45e6
Q = 909                         # clocks per tick, both programs (headers)
BIT = 3 * Q                     # one keyboard bit: 60 us
BYTE = 8 * BIT + 12 * Q         # a byte, the release, the handshake, a gap
TIMEOUT = 55 * 130 * Q          # the keyboard's 143 ms (its header)
KB, HT = 1, 0                   # the keyboard's and the computer's threads
B_DOWN, B_UP = key(0x35), key(0x35, up=True)    # "B": the manual's example


def us(clocks):
    return clocks * 1e6 / CLOCK_HZ


class Board(Model):
    """The board wires of a keyboard and a computer on one chip: KCLK
    (BIDIR0 to BIDIR2) and KDAT (BIDIR1 to BIDIR3), each with its pull-up.
    A pad the chip pulls low pulls its partner one clock later (the
    chip's own pulls only, from ``uio_oe`` and ``uio_out``, so the wire
    never latches itself low)."""

    PAIRS = ((0, 2), (1, 3))

    def __init__(self):
        self.low = 0

    def drive(self, drive, cycle):
        for a, b in self.PAIRS:
            if self.low >> a & 1:
                drive.pull_low(pad_of("BIDIR%d" % b))
            if self.low >> b & 1:
                drive.pull_low(pad_of("BIDIR%d" % a))

    def observe(self, lines):
        self.low = lines.uio_oe & ~lines.uio_out & 0xF


def until(bench, predicate, limit):
    assert bench.run_until(predicate, limit, every=64)


def new_bench(backend):
    if backend.name == "model":
        bench = backend.bench(pullups=0b1111, imem_words=IMEM)
    else:
        bench = backend.bench(pullups=0b1111)
    return bench


def start(backend, bench, image, threads):
    loom = backend.loom(bench, isa=ISA)
    loom.load(image)
    loom.run(list(threads), exclusive=True)
    return loom


def check_windows(model):
    """The manual's three 20 us phases (the model's 15 to 25 us band) and
    the 60 us bit, as the computer model measured them."""
    assert model.violations == []
    for what in ("KCLK low", "KDAT change to KCLK fall",
                 "KCLK rise to KDAT change"):
        lo, hi = model.measured[what]
        assert 19.5 <= lo <= hi <= 20.5, (what, lo, hi)
    lo, hi = model.measured["KCLK fall to fall"]
    assert 59.5 <= lo <= hi <= 60.5


def keyboard(backend, **computer):
    """amiga_kbd on thread 1, a computer model on BIDIR0/1. ``preload=7``
    (the default here) is a computer that ran before the keyboard: the
    power-up sync's first 1 completes its byte, as the manual allows."""
    bench = new_bench(backend)
    computer.setdefault("preload", 7)
    comp = bench.add(AmigaComputerModel("BIDIR0", "BIDIR1", **computer))
    loom = start(backend, bench, KBD, [KB])
    return bench, comp, loom


def power_up(bench, comp):
    """The sync's 1, then 0xFD and 0xFE: three bytes handshaken."""
    until(bench, lambda: len(comp.bytes) == 3 and not comp.busy, 4 * BYTE)
    assert comp.bytes == [0xFF, POWER_UP, POWER_END]


# ============================================================ keyboard
def test_amiga_kbd_power_up_then_key_down_and_up(backend):
    """Power-up: one 1 (the sync), 0xFD, 0xFE, no 0xF9. Then "B" down and
    up (0x35, 0xB5): on the wire 01101010 and 01101011, the manual's own
    example; every phase 20 us, every bit 60 us, each byte handshaken."""
    bench, comp, loom = keyboard(backend)
    power_up(bench, comp)
    loom.push(KB, [B_DOWN, B_UP])
    until(bench, lambda: len(comp.bytes) == 5 and not comp.busy, 3 * BYTE)
    assert comp.bytes[3:] == [B_DOWN, B_UP]
    assert comp.frames[3]["bits"] == [0, 1, 1, 0, 1, 0, 1, 0]
    assert comp.frames[4]["bits"] == [0, 1, 1, 0, 1, 0, 1, 1]
    check_windows(comp)
    assert comp.gaps == [] or min(comp.gaps) < comp.us(143_000)
    assert loom.badop() == 0


@model_only("eight bytes: 200 k clocks; the RTL sends 0x35 and 0xB5")
def test_amiga_kbd_every_bit_position(backend):
    codes = [0x00, 0xFF, 0x55, 0xAA, 0x01, 0x80, 0x7F, LOST_SYNC]
    bench, comp, loom = keyboard(backend)
    power_up(bench, comp)
    loom.push(KB, codes[:4])
    until(bench, lambda: len(comp.bytes) == 7, 5 * BYTE)
    loom.push(KB, codes[4:])
    until(bench, lambda: len(comp.bytes) == 11 and not comp.busy, 5 * BYTE)
    assert comp.bytes[3:] == codes
    assert [f["bits"] for f in comp.frames[3:]] == [wire_bits(c) for c in codes]
    check_windows(comp)


@model_only("the shortest handshake; the RTL scenario gives 100 us")
def test_amiga_kbd_sees_a_1us_handshake(backend):
    """The manual: the keyboard must detect a pull of 1 us. The computer
    model gives exactly 1 us, 25 us after the eighth rise (the keyboard
    holds KDAT for the 20 us after it, its header: a pull inside those
    20 us is not seen); no byte times out."""
    bench, comp, loom = keyboard(backend, handshake_us=1.0, reply_us=25.0)
    power_up(bench, comp)
    loom.push(KB, [B_DOWN])
    until(bench, lambda: len(comp.bytes) == 4 and not comp.busy, 2 * BYTE)
    assert comp.bytes[3] == B_DOWN and comp.gaps == []
    check_windows(comp)


@model_only("a 500 us handshake; the RTL scenario gives 100 us")
def test_amiga_kbd_waits_for_kdat_to_go_high(backend):
    """A long handshake (500 us): the next byte's first fall comes after
    the computer lets KDAT go, not during the pull."""
    bench, comp, loom = keyboard(backend, handshake_us=500.0)
    power_up(bench, comp)
    loom.push(KB, [B_DOWN, B_UP])
    until(bench, lambda: len(comp.bytes) == 5 and not comp.busy, 4 * BYTE)
    f = comp.frames[3]
    first_fall_next = comp.frames[4]["rise"] - 7 * BIT - Q
    assert first_fall_next > f["hs"] + comp.hs_len
    check_windows(comp)


@model_only("waits out the 143 ms timeout: 6.5 M clocks")
def test_amiga_kbd_lost_handshake_resyncs(backend):
    """The computer misses the second rise of "B" down: it holds seven bits
    and gives no handshake. The keyboard waits 143 ms from the last clock,
    clocks one 1, gets the handshake, then sends 0xF9 and 0x35 again. The
    computer's garbage byte ends in the 1, so it reads as a key release
    (the manual's reason for sending the flag last)."""
    bench, comp, loom = keyboard(backend, miss_bits={1 + 16 + 1})
    power_up(bench, comp)
    loom.push(KB, [B_DOWN])
    until(bench, lambda: len(comp.bytes) == 6 and not comp.busy,
          TIMEOUT + 6 * BYTE)
    bits = wire_bits(B_DOWN)
    garbage = bits[:1] + bits[2:] + [1]
    assert comp.frames[3]["bits"] == garbage
    assert comp.bytes[3] & 0x80                     # reads as a release
    assert comp.bytes[4:] == [LOST_SYNC, B_DOWN]
    wait = [g for g in comp.gaps if g > comp.us(100_000)]
    assert len(wait) == 1
    # the timeout, from the last clock (the eighth rise) to the resync
    # bit: the gap to its fall less that bit's 20 us of KDAT set-up

    assert 143.0 <= (us(wait[0]) - 20.0) / 1000 <= 143.0 * 1.1
    assert comp.violations == []


# ============================================================ computer
def computer(backend, **kbd):
    """amiga_host on thread 0, a keyboard model on BIDIR2/3."""
    bench = new_bench(backend)
    kb = bench.add(AmigaKeyboardModel("BIDIR2", "BIDIR3", **kbd))
    loom = start(backend, bench, HOST, [HT])
    bench.step(4 * Q)
    return bench, kb, loom


def check_handshakes(kb):
    """Each pull 6 ticks (100 to 120 us, the header), so at least the
    85 us the manual asks; it starts right after the eighth rise (the
    synchroniser and a few slots: under 1 us)."""
    assert kb.violations == []
    assert all(100.0 <= us(w) <= 120.5 for w in kb.hs_widths), kb.hs_widths
    assert all(us(d) < 1.0 for d in kb.hs_delays), kb.hs_delays


def test_amiga_host_key_down_and_up(backend):
    """The keyboard model sends "B" down, "B" up and 0xFD: three OUTQ[0]
    words, each byte handshaken once."""
    bench, kb, loom = computer(backend)
    kb.send(B_DOWN, B_UP, POWER_UP)
    until(bench, lambda: not kb.busy, 4 * BYTE)
    assert loom.pop_available(HT) == [B_DOWN, B_UP, POWER_UP]
    assert kb.delivered == [B_DOWN, B_UP, POWER_UP] and kb.timeouts == 0
    check_handshakes(kb)
    assert loom.badop() == 0


@model_only("sixteen bytes: 400 k clocks; the RTL sends three")
def test_amiga_host_every_bit_position(backend):
    codes = [1 << i for i in range(8)] + [0xFF ^ (1 << i) for i in range(8)]
    bench, kb, loom = computer(backend)
    got = []
    for i in range(0, 16, 4):
        kb.send(*codes[i:i + 4])
        until(bench, lambda: not kb.busy, 5 * BYTE)
        got += loom.pop_available(HT)
    assert got == codes
    check_handshakes(kb)


@model_only("the keyboard model's timeout, shortened: the program has none")
def test_amiga_host_resync_after_a_lost_bit(backend):
    """The keyboard model clocks only seven bits of "B" down (a bit the
    computer never saw). The computer waits (it has no timer, as in the
    Amiga); the keyboard times out, clocks a 1, gets the handshake and
    sends 0xF9 and "B" down again. OUTQ[0]: the garbage byte (its flag
    the resync 1, so a release), 0xF9, 0x35. The model's timeout is
    2 ms here instead of 143: amiga_host.loom does not time anything, so
    the length changes nothing it does."""
    bench, kb, loom = computer(backend, timeout_ms=2.0)
    kb.short_next = 7
    kb.send(B_DOWN)
    until(bench, lambda: not kb.busy, 3 * BYTE + kb.timeout)
    bits = wire_bits(B_DOWN)[:7] + [1]
    raw = int("".join(map(str, bits)), 2)
    garbage = ((raw >> 1) | (raw & 1) << 7) & 0xFF
    assert loom.pop_available(HT) == [garbage, LOST_SYNC, B_DOWN]
    assert garbage & 0x80 and kb.timeouts == 1
    assert kb.delivered == [LOST_SYNC, B_DOWN]
    check_handshakes(kb)


# =========================================================== two threads
def test_amiga_kbd_to_host_on_two_threads(backend):
    """amiga_host (thread 0) and amiga_kbd (thread 1) in one image, the
    board's wires between them. The computer runs first and a keyboard
    model clocks seven bits into it (a keyboard unplugged mid-byte), then
    goes; the keyboard program starts: its power-up 1 completes that byte
    (key 0x00 up), and 0xFD 0xFE and "B" down and up follow, handshaken
    by the computer program. A passive probe on the keyboard's pins
    checks every phase."""
    image = dict(HOST.words)
    assert not set(image) & set(KBD.words)
    image.update(KBD.words)
    bench = new_bench(backend)
    old = bench.add(AmigaKeyboardModel("BIDIR2", "BIDIR3"))
    loom = start(backend, bench, image, [HT])
    bench.step(4 * Q)
    old.short_next = 7
    old.send(0x00)
    until(bench, lambda: old.state == "wait", BYTE)
    bench.remove(old)
    bench.add(Board())
    probe = bench.add(AmigaComputerModel("BIDIR0", "BIDIR1", preload=7,
                                         passive=True))
    bench.step(4 * Q)
    loom.run([KB])
    until(bench, lambda: len(probe.bytes) == 3, 5 * BYTE)
    bench.step(12 * Q)
    got = loom.pop_available(HT)            # OUTQ holds four words
    loom.push(KB, [B_DOWN, B_UP])
    until(bench, lambda: len(probe.bytes) == 5, 3 * BYTE)
    bench.step(12 * Q)
    got += loom.pop_available(HT)
    assert got == [0x80, POWER_UP, POWER_END, B_DOWN, B_UP]
    assert probe.bytes == [0xFF, POWER_UP, POWER_END, B_DOWN, B_UP]
    check_windows(probe)
    assert len(probe.handshakes) == 5
    # timed from the eighth rise when that bit is a 1 (the pull is hidden
    # under it): at most a microsecond more
    assert all(100.0 <= us(h) <= 121.5 for h in probe.handshakes)
    assert probe.gaps == [] and loom.badop() == 0


def test_amiga_programs_assemble_strict_and_fit_together():
    """Both clean under --strict (every deadline pair proved), each in
    its thread's quarter of the 512-word build."""
    assert all(0x000 <= a < 0x080 for a in HOST.words)
    assert all(0x080 <= a < 0x100 for a in KBD.words)
    assert rotl(0x35) == 0b01101010                  # the manual's example
