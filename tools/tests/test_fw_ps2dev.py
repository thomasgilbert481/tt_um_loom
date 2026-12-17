"""L3-PS2-DEVICE on the model and the RTL: firmware/ps2_device.loom.

``tools.protomodels.ps2_device.Ps2HostModel`` is the far end: a PS/2 host
written from the sources its docstring cites (Chapweske's protocol notes;
the IBM reference where marked unchecked). It receives the device's
frames, inhibits, sends with the request-to-send sequence, and checks
every edge the device makes against the standard's windows: CLK 10 to
16.7 kHz with each half 30 to 50 us, DATA changed at least 5 us after the
rising edge and 5 to 25 us before the falling edge, CLK high 50 us before
a frame, clocking within 15 ms of a request, the packet within 2 ms, the
ack changing while CLK is high. A test asserts ``host.violations == []``
as well as the bytes.

Clock. Every scenario runs at the chip's signed-off clock, 45.45 MHz
(22 ns): the model converts its microsecond figures with that rate. The
program's tick is 909 clocks (its header), 20.0 us at 45.45 MHz, so a
device CLK period is 3636 clocks (12.5 kHz). A device-to-host frame is
eleven periods, 40 k clocks; a host-to-device transfer about 50 k.

Pins: CLK = BIDIR0, DATA = BIDIR1, open drain on both sides, with the
bench's pull-ups (``pullups=0b11``). The program runs on thread 1, so
``ps2_host.loom`` (thread 0, IN0 and IN1) can listen to it in one image:
:class:`Wire` is the board wire from BIDIR0/1 to IN0/1.

Command semantics are the host side's (the program's header): the reset
scenario reads 0xFF from OUTQ[1] and pushes 0xFA 0xAA to INQ[1], as a
keyboard's controller firmware would.
"""

import pytest

from tools.loomasm import assemble_file
from tools.loomisa import REPO, load
from tools.protomodels.bench import Model, pad_of
from tools.protomodels.ps2_device import (Ps2HostModel, frame_bits,
                                          odd_parity)
from tools.tests.fw_backend import model_only

ISA = load()
IMEM = 512
FW = REPO / "firmware"
DEVICE = assemble_file(FW / "ps2_device.loom", isa=ISA, imem_words=IMEM,
                       strict=True)

Q = 909                         # clocks per tick (the program's header)
PERIOD = 4 * Q                  # one CLK period: 3636 clocks, 80.0 us
FRAME = 11 * PERIOD             # one device-to-host frame
PARITY_ERR, FRAME_ERR = 0x100, 0x200        # OUTQ[1] bits (header)
T = 1                           # the device's thread


class Wire(Model):
    """The board wire from the device's lines (BIDIR0, BIDIR1) to the
    inputs ps2_host.loom listens on (IN0, IN1): what the line is, the
    input sees, one clock later (a registered model, as every model)."""

    def __init__(self):
        self.src = [pad_of("BIDIR0"), pad_of("BIDIR1")]
        self.dst = [pad_of("IN0"), pad_of("IN1")]
        self.level = [1, 1]

    def drive(self, drive, cycle):
        for pad, level in zip(self.dst, self.level):
            drive.set(pad, level)

    def observe(self, lines):
        self.level = [lines.get(p) for p in self.src]


def boot(backend, image=None, threads=(T,)):
    """The program (or ``image``) loaded and running, a host model on the
    lines."""
    if backend.name == "model":
        bench = backend.bench(pullups=0b11, imem_words=IMEM)
    else:
        bench = backend.bench(pullups=0b11)
    host = bench.add(Ps2HostModel("BIDIR0", "BIDIR1"))
    loom = backend.loom(bench, isa=ISA)
    loom.load(image if image is not None else DEVICE)
    loom.run(list(threads), exclusive=True)
    return bench, host, loom


def settle(bench, host, limit, slack=6 * Q):
    """Run until the host model has nothing left to do, then a little."""
    assert bench.run_until(lambda: not host.busy, limit, every=64)
    bench.step(slack)


def frames_of(host):
    return [f["byte"] for f in host.frames]


def check_bits(host, values):
    """Every frame's eleven bits are the standard's for its byte."""
    assert [f["bits"] for f in host.frames] == [frame_bits(v) for v in values]
    assert all(f["ok"] for f in host.frames)


def until(bench, predicate, limit):
    assert bench.run_until(predicate, limit, every=64)


# ====================================================== device to host
def test_ps2dev_sends_bytes_every_bit_in_its_windows(backend):
    """Two INQ bytes (0x1C "A" make, 0xF0 break prefix) become two frames:
    each bit is the standard's, every edge inside its window, the CLK
    period exactly four ticks (3636 clocks: 80.0 us, 12.5 kHz)."""
    bench, host, loom = boot(backend)
    loom.push(T, [0x1C, 0xF0])
    until(bench, lambda: len(host.frames) == 2, 2 * FRAME + 40 * Q)
    bench.step(3 * Q)                       # the stop bit's high half
    check_bits(host, [0x1C, 0xF0])
    assert host.received == [0x1C, 0xF0]
    assert host.violations == [] and host.aborted == []
    for f in host.frames:
        gaps = {b - a for a, b in zip(f["falls"], f["falls"][1:])}
        assert gaps == {PERIOD}
    lo, hi = host.measured["CLK low"]
    assert 30 <= lo <= hi <= 50
    lo, hi = host.measured["DATA change to CLK fall"]
    assert 5 <= lo <= hi <= 25
    assert host.measured["CLK rise to DATA change"][0] >= 5
    assert host.measured["CLK high before the frame"][0] >= 50
    assert loom.pop_available(T) == [] and loom.badop() == 0


@model_only("eight frames: 330 k clocks; the RTL sends 0x1C and 0xF0")
def test_ps2dev_sends_every_bit_pattern(backend):
    codes = [0x00, 0xFF, 0x55, 0xAA, 0x01, 0x80, 0x7E, 0xE0]
    bench, host, loom = boot(backend)
    loom.push(T, codes)
    until(bench, lambda: len(host.frames) == len(codes),
          len(codes) * (FRAME + 8 * Q) + 40 * Q)
    check_bits(host, codes)
    assert [f["bits"][9] for f in host.frames] == [odd_parity(c) for c in codes]
    assert host.violations == []


def test_ps2dev_inhibit_mid_frame_aborts_and_resends(backend):
    """The host holds CLK low for 150 us after the device's fourth falling
    edge: the frame is abandoned (DATA released) and the same byte goes
    again, whole, once CLK has been high for the 50 us the standard asks."""
    bench, host, loom = boot(backend)
    loom.push(T, [0x5A])
    until(bench, lambda: len(host.bits) == 4, FRAME + 40 * Q)
    host.inhibit(bench.cycle + 1, 150)
    released = bench.cycle + 1 + host.us(150)
    until(bench, lambda: len(host.frames) == 1, 2 * FRAME + 40 * Q)
    bench.step(3 * Q)
    assert [a["bits"] for a in host.aborted] == [frame_bits(0x5A)[:4]]
    assert host.aborted[0]["why"] == "inhibited"
    check_bits(host, [0x5A])
    start = host.frames[0]["falls"][0]
    assert host.to_us(start - released) >= 50       # [C] 50 us of CLK high
    assert host.violations == []


@model_only("an inhibit at the stop bit; the RTL runs one mid-frame")
def test_ps2dev_inhibit_at_the_stop_bit_completes_the_frame(backend):
    """Inhibited after the tenth falling edge (the parity bit has been
    clocked), the device finishes the frame instead of aborting it (the
    header: the stop bit is always finished), so the byte is not sent
    again; the host, which held CLK, saw ten bits and drops them."""
    bench, host, loom = boot(backend)
    loom.push(T, [0x33, 0x44])
    until(bench, lambda: len(host.bits) == 10, FRAME + 40 * Q)
    host.inhibit(bench.cycle + Q, 150)      # in the parity bit's low half
    until(bench, lambda: len(host.frames) == 1, 3 * FRAME + 40 * Q)
    bench.step(2 * FRAME)                   # time for a re-send, if any
    assert [a["bits"] for a in host.aborted] == [frame_bits(0x33)[:10]]
    assert frames_of(host) == [0x44] and host.received == [0x44]
    assert host.violations == []


# ====================================================== host to device
def test_ps2dev_receives_a_command_and_acks(backend):
    """0xED (set LEDs) from the host: the device clocks it in within the
    standard's 15 ms, acknowledges it (DATA low, changing while CLK is
    high, at an 11th pulse), finishes inside 2 ms, and delivers 0x00ED."""
    bench, host, loom = boot(backend)
    bench.step(8 * Q)
    host.send(0xED)
    settle(bench, host, 4 * FRAME)
    assert loom.pop(T, 1) == [0xED]
    (rec,) = host.sends
    assert rec["ack"] and rec["falls"] == 11 and not rec["cut"]
    assert rec["start_us"] <= 15_000 and rec["packet_us"] <= 2_000
    assert host.violations == [] and host.frames == []
    lo, hi = host.measured["CLK high"]
    assert 30 <= lo <= hi <= 50
    assert loom.badop() == 0


def test_ps2dev_reports_a_parity_error_and_still_acks(backend):
    """A flipped parity bit: the frame is acknowledged (the reply to a
    parity error is a 0xFE, the host side's) and OUTQ[1] carries bit 8.
    Then the host side answers 0xFE through INQ, which the device sends."""
    bench, host, loom = boot(backend)
    bench.step(8 * Q)
    host.send(0xF4, bad_parity=True)
    settle(bench, host, 4 * FRAME)
    assert loom.pop(T, 1) == [PARITY_ERR | 0xF4]
    assert host.sends[0]["ack"]
    loom.push(T, [0xFE])                    # "resend", from the host side
    until(bench, lambda: len(host.frames) == 1, FRAME + 40 * Q)
    check_bits(host, [0xFE])
    assert host.violations == []


@model_only("reset and its two replies: 140 k clocks; the RTL runs the ack and the parity error")
def test_ps2dev_reset_command_answered_by_the_host_side(backend):
    """0xFF (reset) in, 0xFA (ack) and 0xAA (self-test passed) out: the
    replies come from the host side of the test, as the header says."""
    bench, host, loom = boot(backend)
    bench.step(8 * Q)
    host.send(0xFF)
    settle(bench, host, 4 * FRAME)
    assert loom.pop(T, 1) == [0xFF]
    loom.push(T, [0xFA, 0xAA])
    until(bench, lambda: len(host.frames) == 2, 3 * FRAME)
    check_bits(host, [0xFA, 0xAA])
    assert host.violations == []


@model_only("a host that holds DATA past the stop bit: 60 k clocks of corner case")
def test_ps2dev_clocks_on_while_the_host_holds_data(backend):
    """The host keeps DATA low for the stop bit and two pulses more: the
    device clocks on until DATA is released, then reports a framing error
    with the byte, and gives no ack."""
    bench, host, loom = boot(backend)
    bench.step(8 * Q)
    host.send(0x12, hold_stop=2)
    settle(bench, host, 4 * FRAME)
    assert loom.pop(T, 1) == [FRAME_ERR | 0x12]
    rec = host.sends[0]
    assert not rec["ack"] and rec["falls"] == 12
    assert host.violations == []


@model_only("a transfer the host cuts: a corner case, 30 k clocks")
def test_ps2dev_host_cuts_its_own_transfer(backend):
    """The host pulls CLK low after the fifth pulse: one framing-error word
    with no byte, and the device is ready for the next transfer."""
    bench, host, loom = boot(backend)
    bench.step(8 * Q)
    host.send(0x77, cut_after=5)
    settle(bench, host, 4 * FRAME)
    assert loom.pop(T, 1) == [FRAME_ERR]
    host.send(0x66)
    settle(bench, host, 4 * FRAME)
    assert loom.pop(T, 1) == [0x66]
    assert host.violations == []


@model_only("a request while a byte waits: 100 k clocks")
def test_ps2dev_a_request_to_send_comes_before_a_pending_byte(backend):
    """The host requests to send while the device's byte is waiting for
    CLK to be idle 60 us: the device takes the command first, then sends."""
    bench, host, loom = boot(backend)
    host.inhibit(bench.cycle + 1, 200)      # keeps the device from sending
    loom.push(T, [0x29])
    host.send(0xEE)                         # echo, queued behind the inhibit
    settle(bench, host, 4 * FRAME)
    assert loom.pop(T, 1) == [0xEE]
    until(bench, lambda: len(host.frames) == 1, 2 * FRAME)
    check_bits(host, [0x29])
    assert host.violations == []


# ============================================ device to ps2_host.loom
def test_ps2dev_talks_to_ps2_host_on_two_threads(backend):
    """ps2_device on thread 1 (BIDIR0/1) and ps2_host on thread 0 (IN0/1)
    in one image, the bench's wire between them: the bytes pushed to
    INQ[1] come out of OUTQ[0], and the host model, listening on the same
    lines, finds every edge in its window."""
    listener = assemble_file(FW / "ps2_host.loom", isa=ISA, imem_words=IMEM,
                             strict=True)
    image = dict(listener.words)
    assert not set(image) & set(DEVICE.words)
    image.update(DEVICE.words)
    bench, host, loom = boot(backend, image, threads=(0, T))
    bench.add(Wire())
    loom.push(T, [0x1C, 0xF0])
    until(bench, lambda: len(host.frames) == 2, 2 * FRAME + 40 * Q)
    bench.step(6 * Q)
    assert loom.pop(0, 2) == [0x1C, 0xF0]
    assert host.received == [0x1C, 0xF0] and host.violations == []
    assert loom.badop() == 0


# ============================================================ the program
def test_ps2_device_assembles_strict_with_no_diagnostic():
    """L2-DEADLINE: every pair proved at the 909-clock tick, one bounded
    POP, thread 1 only, inside its 128-word quarter."""
    assert DEVICE.diagnostics == []
    report = DEVICE.deadlines[1]
    assert report.period == Q
    assert report.pairs and not report.infeasible and not report.unbounded
    assert report.worst_slack >= 0
    assert list(DEVICE.threads) == [1]
    assert min(DEVICE.words) >= 128 and max(DEVICE.words) < 256
