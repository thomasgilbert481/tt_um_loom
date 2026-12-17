"""L3-CCTALK on the model and the RTL: firmware/cctalk_host.loom and
firmware/cctalk_device.loom, the ccTalk coin and note acceptor bus (D-035).

The host program (thread 0, TX = OUT0, RX = IN0) runs against
``tools.protomodels.cctalk.CcTalkDevice``; the device program (thread 2,
TX = OUT1, RX = IN1) answers ``CcTalkHost``; together, the bench joins
OUT0 and OUT1 into one line that both RX pins see (``CcTalkBus``), as two
Loom threads never share a pin.

What is expected comes from the sources ``protomodels.cctalk`` cites (the
message format, the checksum, 8N1 at 9600 baud, the 50 ms inter-byte
limit) and from the program headers (host words, status codes), never
from what the model or the RTL did. Every byte the chip sends is decoded
from the line and each of its edges held to the nominal 9600-baud grid of
its start edge.

Clock and time scale. Every scenario counts clocks of the signed-off
clock, 45.45 MHz (22 ns), where a 9600-baud bit is 4734.375 clocks: the
programs' half bit, 2367 + 48/256, is exactly half of it. Two builds,
made by changing the programs' three rate lines (``.equ HBI``, ``HBF``,
``UNIT``; the deadline checker proves both):

* ``real``: 9600 baud, a time-out unit of 240 half bits (12.5 ms), so
  the inter-byte limit is 50 ms (2.27 M clocks);
* ``rtl``: a 300-clock bit (151.5 kbaud at 45.45 MHz) and a unit of 24
  half bits, so every time is 1/15.78 of a bit-relative real one, and the
  "50 ms" limit is 48 bits (14 400 clocks). The models are given the same
  ``bit`` and ``ms``.

On the RTL every scenario runs the ``rtl`` build; on the model the
timing scenarios run ``real`` and the time-out paths ``rtl``.

Every scenario's name starts with ``test_cctalk_``: test/test_fw.py loads
every module together and refuses a duplicate name.
"""

import functools

import pytest

from tools.loomasm import assemble_text
from tools.loomisa import REPO, load
from tools.protomodels.cctalk import (ACK, CATEGORY, COIN, CREDIT, HOST, POLL,
                                      CcTalkBus, CcTalkDevice, CcTalkHost,
                                      decode, default_table, message, worst_edge)
from tools.tests.fw_backend import model_only

ISA = load()
HOSTP = REPO / "firmware" / "cctalk_host.loom"
DEVP = REPO / "firmware" / "cctalk_device.loom"
BUILDS = {"real": (2367, 48, 240), "rtl": (150, 0, 24)}
LINES = (".equ    HBI = 2367 ", ".equ    HBF = 48 ", ".equ    UNIT = 240 ")
CLOCK = 45_450_000
# cctalk_host.loom's header: the status codes.
OK, COLL, NO_REPLY, CUT, CKSUM, FRAMING, ADDR, LONG = range(8)
GAP_UNITS = 4
EDGE_CLOCKS = 8          # the chip's edges: two slots of the 4-clock grid


@functools.lru_cache(maxsize=None)
def program(path, build="real"):
    """The program assembled with ``--strict`` for one of :data:`BUILDS`."""
    text = path.read_text(encoding="utf-8")
    for line, value in zip(LINES, BUILDS[build]):
        assert text.count(line) == 1, line
        text = text.replace(line, line.split("=")[0] + "= %d " % value)
    return assemble_text(text, path.name, isa=ISA, strict=True)


def scale(build):
    """``(bit, ms, unit)`` in clocks for a build."""
    hbi, hbf, unit = BUILDS[build]
    hb = hbi + hbf / 256
    return 2 * hb, unit * hb / 12.5, unit * hb


def status(code, n=0):
    return 0x8000 | code << 12 | n


def cctalk_bench(backend, *, host=False, device=False, nodes=(), build="rtl",
                 address=COIN):
    """The chip with the chosen programs on one line and model ``nodes``;
    returns ``(bench, loom, bus)``. The device program gets ``address``."""
    tx = (["OUT0"] if host else []) + (["OUT1"] if device else [])
    rx = (["IN0"] if host else []) + (["IN1"] if device else [])
    bus = CcTalkBus(list(nodes), tx=tx, rx=rx)
    if backend.name == "model":
        bench = backend.bench(features=("FIFO", "DMEM"), imem_words=512)
    else:
        bench = backend.bench()
    bench.add(bus)
    loom = backend.loom(bench, isa=ISA)
    words = {}
    for on, path in ((host, HOSTP), (device, DEVP)):
        if on:
            words.update(program(path, build).words)
    loom.load(words, verify=backend.name == "model")
    loom.run(([0] if host else []) + ([2] if device else []))
    if device:
        loom.push(2, [address])
    bench.step(200)
    return bench, loom, bus


def drain(bench, loom, thread, done, max_clocks, chunk=2000):
    """Step the bench, popping ``OUTQ[thread]`` every ``chunk`` clocks,
    until ``done(words)``; returns the words."""
    words = []
    spent = 0
    while not done(words):
        assert spent < max_clocks, ("timed out", [hex(w) for w in words])
        bench.step(chunk)
        spent += chunk
        words += loom.pop_available(thread)
    return words


def has_status(words):
    return any(w & 0x8000 for w in words)


def command(dest, header, data=(), tmo=8):
    """The host program's INQ words for one command."""
    return [dest << 8 | header, tmo << 8 | len(data)] + list(data)


def chip_bytes(bus, bit, since=0, until=None):
    """The bytes on the line, each edge checked against the grid."""
    out = decode(bus.edges, bit, since, until)
    for b in out:
        assert b.ok, b
        assert worst_edge(b) * bit <= EDGE_CLOCKS, (b, worst_edge(b) * bit)
    return out


# ------------------------------------------------------------- the programs
@pytest.mark.parametrize("path,thread,size", [(HOSTP, 0, 160), (DEVP, 2, 157)])
def test_cctalk_programs_assemble_strict_with_no_diagnostic(path, thread, size):
    """L2-DEADLINE: every pair proved at the 100-clock tick in both builds;
    nothing unbounded. Each program spills into the next thread's quarter
    (threads 1 and 3 stay stopped) and keeps its frame buffer at the top of
    that quarter, so the two load together."""
    for build in BUILDS:
        prog = program(path, build)
        assert prog.diagnostics == []
        assert list(prog.threads) == [thread]
        report = prog.deadlines[thread]
        assert report.period == 100
        assert report.pairs and not report.infeasible and not report.unbounded
        assert report.worst_slack >= 0
        assert thread * 128 <= min(prog.words) and max(prog.words) < thread * 128 + 0xE3
        assert len(prog.words) <= size


# ------------------------------------------------------- the host program
def host_exchange(backend, build, dev, cmd, max_bits=400):
    """The host program sends ``cmd`` to the model device ``dev``; returns
    ``(bench, bus, words)`` with the result words up to the status."""
    bench, loom, bus = cctalk_bench(backend, host=True, build=build)
    bus.add(dev)
    loom.push(0, cmd)
    bit, ms, unit = scale(build)
    tmo = cmd[1] >> 8 or 65536
    words = drain(bench, loom, 0, has_status,
                  int(max_bits * bit + (tmo + GAP_UNITS) * unit), chunk=int(20 * bit))
    return bench, bus, words


def test_cctalk_host_simple_poll(backend):
    """The host polls a model coin acceptor at address 2 (02 00 01 FE FF),
    reads its own echo, and reports the ACK (01 00 02 00 FD) and status
    good. On the model at 9600 baud (the rtl build on the RTL): every edge
    of the five bytes the chip
    sends lies within two slots of its byte's nominal grid (4734.375
    clocks a bit at 45.45 MHz), the bytes follow back to back, and the
    reply's bytes decode."""
    build = "real" if backend.name == "model" else "rtl"
    bit, ms, unit = scale(build)
    dev = CcTalkDevice(COIN, bit=bit, ms=ms)
    bench, bus, words = host_exchange(backend, build, dev, command(COIN, POLL))
    ack = message(HOST, COIN, ACK)
    assert words == ack + [status(OK, 5)], [hex(w) for w in words]
    assert dev.requests == [(POLL, [])]
    sent = chip_bytes(bus, bit)[:5]
    assert [b.value for b in sent] == [2, 0, 1, 254, 255]
    for a, b in zip(sent, sent[1:]):
        assert 10 * bit <= b.start - a.start <= 10 * bit + 0.25 * bit



@model_only("an 18-byte reply; the RTL reads data replies in the together scenario")
def test_cctalk_host_reads_the_equipment_category(backend):
    """Header 245 to a model coin acceptor: the reply carries 13 data
    bytes ("Coin Acceptor"); all 18 bytes reach OUTQ, then status good."""
    bit, ms, unit = scale("rtl")
    dev = CcTalkDevice(COIN, bit=bit, ms=ms)
    bench, bus, words = host_exchange(backend, "rtl", dev, command(COIN, CATEGORY))
    reply = message(HOST, COIN, ACK, list(b"Coin Acceptor"))
    assert words == reply + [status(OK, 18)], [hex(w) for w in words]


@model_only("a data reply at 9600 baud; the RTL reads data replies in the together scenario")
def test_cctalk_host_reads_buffered_credit_at_9600_baud(backend):
    """Header 229 at 9600 baud: 11 data bytes (the event counter and five
    result pairs), 16 bytes in all, status good."""
    bit, ms, unit = scale("real")
    dev = CcTalkDevice(COIN, bit=bit, ms=ms)
    bench, bus, words = host_exchange(backend, "real", dev, command(COIN, CREDIT))
    reply = message(HOST, COIN, ACK, default_table()[CREDIT])
    assert words == reply + [status(OK, 16)], [hex(w) for w in words]


def test_cctalk_host_sends_data_and_times_out_on_no_reply(backend):
    """A command with three data bytes to address 3, where nothing
    answers: the eight bytes go out as one message with its checksum,
    and after the time-out (2 units) the status is no reply. The status
    comes no sooner than 2 units after the checksum's stop bit."""
    bit, ms, unit = scale("rtl")
    bench, loom, bus = cctalk_bench(backend, host=True, build="rtl")
    loom.push(0, command(3, 231, [0x10, 0x20, 0x30], tmo=2))
    words = drain(bench, loom, 0, has_status, int(200 * bit + 4 * unit),
                  chunk=int(bit))
    assert words == [status(NO_REPLY)]
    sent = chip_bytes(bus, bit)
    assert [b.value for b in sent] == message(3, HOST, 231, [0x10, 0x20, 0x30])
    end = sent[-1].start + 10 * bit
    assert bench.cycle >= end + 2 * unit - 0.5 * bit


@model_only("an error path; the time-out and the collision run on the RTL")
@pytest.mark.parametrize("fault,code,n", [("corrupt", CKSUM, 5), ("truncate", CUT, 3),
                                          ("address", ADDR, 5)])
def test_cctalk_host_reports_a_bad_reply(backend, fault, code, n):
    """A reply with a wrong checksum, one cut after three bytes (the
    inter-byte limit passes) and one whose source is not the address
    polled are reported with their bytes and the status that names the
    fault."""
    bit, ms, unit = scale("rtl")
    kwargs = {"corrupt": {"corrupt": True}, "truncate": {"truncate": 3},
              "address": {"source": 4}}[fault]
    dev = CcTalkDevice(COIN, bit=bit, ms=ms, **kwargs)
    bench, bus, words = host_exchange(backend, "rtl", dev, command(COIN, POLL, tmo=2))
    assert words[-1] == status(code, n), [hex(w) for w in words]
    assert len(words) == n + 1


class Jam:
    """Another talker: pulls the line low from ``a`` to ``b`` bits after
    the first start edge it hears."""

    def __init__(self, bit, a, b):
        self.bit, self.a, self.b = bit, a, b
        self.level, self.t0, self._prev = 1, None, 1

    def clock(self, level, cycle):
        if self.t0 is None and self._prev == 1 and level == 0:
            self.t0 = cycle
        self._prev = level
        if self.t0 is not None:
            t = (cycle + 1 - self.t0) / self.bit
            self.level = 0 if self.a <= t < self.b else 1


def test_cctalk_host_stops_on_a_collision(backend):
    """Another talker pulls the line low across bit 1 of the first byte
    (0x02, where the host sends a 1): the host's echo differs, it sends
    nothing after that byte, awaits no reply and reports a collision."""
    bit, ms, unit = scale("rtl")
    bench, loom, bus = cctalk_bench(backend, host=True, build="rtl",
                                    nodes=[Jam(bit, 1.2, 2.8)])
    loom.push(0, command(COIN, POLL, tmo=2))
    words = drain(bench, loom, 0, has_status, int(100 * bit), chunk=int(bit))
    assert words == [status(COLL)]
    assert len(decode(bus.edges, bit)) == 1          # one byte, nothing after


@pytest.mark.parametrize("rate", [0.98, 1.02])
def test_cctalk_host_with_a_device_2_percent_off(backend, rate):
    """The model device's bit is 2 % short (fast) or long (slow): the host
    resynchronises on every start edge and reads the reply (the RTL: the
    ACK to a poll; the model: the 16-byte buffered credit too)."""
    bit, ms, unit = scale("rtl")
    dev = CcTalkDevice(COIN, bit=bit * rate, ms=ms)
    bench, bus, words = host_exchange(backend, "rtl", dev, command(COIN, POLL))
    assert words == message(HOST, COIN, ACK) + [status(OK, 5)], [hex(w) for w in words]
    if backend.name == "model":
        dev = CcTalkDevice(COIN, bit=bit * rate, ms=ms)
        bench, bus, words = host_exchange(backend, "rtl", dev, command(COIN, CREDIT))
        reply = message(HOST, COIN, ACK, default_table()[CREDIT])
        assert words == reply + [status(OK, 16)], [hex(w) for w in words]


# ----------------------------------------------------- the device program
def device_exchange(backend, build, msgs, n_reply, *, rate=1.0, address=COIN,
                    max_bits=600, answer=None, spacing=None):
    """A model host sends ``msgs`` (lists of bytes, back to back, or each
    ``spacing`` bits after the last one's start) to the device program;
    ``answer(loom)`` stands in for the host interface.
    Steps until the host has heard ``n_reply`` reply bytes, then 30 bits
    more; returns ``(bench, loom, bus, host)``."""
    bit, ms, unit = scale(build)
    bench, loom, bus = cctalk_bench(backend, device=True, build=build,
                                    address=address)
    host = CcTalkHost(bit=bit * rate, ms=ms)
    bus.add(host)
    if spacing is None:
        host.send([b for m in msgs for b in m], at=bench.cycle + int(bit))
    else:
        for i, m in enumerate(msgs):
            host.queue(m, at=bench.cycle + int(bit + i * spacing * bit * rate))
    spent = 0
    while len(host.reply()) < n_reply:
        assert spent < max_bits * bit, host.reply()
        bench.step(int(10 * bit))
        spent += int(10 * bit)
        if answer is not None:
            answer(loom)
    bench.step(int(30 * bit))
    return bench, loom, bus, host


def test_cctalk_device_acks_a_simple_poll(backend):
    """A simple poll to address 2 (02 00 01 FE FF) is answered with the ACK
    01 00 02 00 FD and not reported to the host. On the model at 9600 baud
    (the rtl build on the RTL) every edge the chip sends lies within two slots of its byte's nominal
    grid, and the ACK's start bit follows the poll's stop bit after a
    pause of less than one bit."""
    build = "real" if backend.name == "model" else "rtl"
    bit, ms, unit = scale(build)
    poll = message(COIN, HOST, POLL)
    bench, loom, bus, host = device_exchange(backend, build, [poll], 5)
    assert host.reply() == message(HOST, COIN, ACK)
    assert loom.pop_available(2) == []
    line = decode(bus.edges, bit)
    assert [b.value for b in line] == poll + message(HOST, COIN, ACK)
    sent = chip_bytes(bus, bit, since=line[5].start)
    assert len(sent) == 5
    for a, b in zip(sent, sent[1:]):
        assert 10 * bit <= b.start - a.start <= 10 * bit + 0.25 * bit
    pause = line[5].start - (line[4].start + 10 * bit)
    assert 0 < pause < bit, pause


def test_cctalk_device_command_with_data_both_ways(backend):
    """A command with two data bytes (header 231) goes to the host as
    {231, 2}, 0xFF, 0x7F; the host's reply (three data bytes) goes out
    as an ACK message from address 2 with its checksum."""
    bit, ms, unit = scale("rtl")
    got = []

    def answer(loom):
        got.extend(loom.pop_available(2))
        if len(got) == 3 and not answer.done:
            loom.push(2, [ACK << 8 | 3, 0x11, 0x22, 0x33])
            answer.done = True
    answer.done = False
    bench, loom, bus, host = device_exchange(
        backend, "rtl", [message(COIN, HOST, 231, [0xFF, 0x7F])], 8, answer=answer)
    assert got == [231 << 8 | 2, 0xFF, 0x7F]
    assert host.reply() == message(HOST, COIN, ACK, [0x11, 0x22, 0x33])
    chip_bytes(bus, bit, since=decode(bus.edges, bit)[7].start)


def test_cctalk_device_ignores_a_bad_checksum(backend):
    """A poll whose checksum is one off is ignored; the good poll that
    follows it back to back is answered, once."""
    bad = message(COIN, HOST, POLL)
    bad[-1] ^= 1
    bench, loom, bus, host = device_exchange(
        backend, "rtl", [bad, message(COIN, HOST, POLL)], 5)
    assert host.reply() == message(HOST, COIN, ACK)
    assert loom.pop_available(2) == []


def test_cctalk_device_ignores_another_address(backend):
    """A poll to address 3, then device 3's reply with two data bytes
    (both followed by their length bytes), then a poll to address 2: only
    the last is answered."""
    msgs = [message(3, HOST, POLL), message(HOST, 3, ACK, [0x55, 0xAA]),
            message(COIN, HOST, POLL)]
    bench, loom, bus, host = device_exchange(backend, "rtl", msgs, 5)
    assert host.reply() == message(HOST, COIN, ACK)      # (the model sent all three)
    assert loom.pop_available(2) == []


@model_only("a 50 ms path: three inter-byte limits; the RTL runs the other ignores")
def test_cctalk_device_drops_a_message_cut_by_a_gap(backend):
    """Three bytes of a poll, then silence for 1.2 x the 50 ms limit, then
    a whole poll: the three are dropped and the poll answered. A gap of
    0.8 x the limit inside a poll does not drop it."""
    bit, ms, unit = scale("rtl")
    bench, loom, bus = cctalk_bench(backend, device=True, build="rtl")
    host = CcTalkHost(bit=bit, ms=ms)
    bus.add(host)
    poll = message(COIN, HOST, POLL)
    t = bench.cycle + int(bit)
    host.send(poll[:3], at=t)
    t += int(30 * bit + 1.2 * 50 * ms)
    host.queue(poll, at=t)
    t += int(120 * bit + 50 * ms)             # after the ACK
    host.queue(poll[:2], at=t)
    host.queue(poll[2:], at=t + int(20 * bit + 0.8 * 50 * ms))
    bench.step(t + int(20 * bit + 0.8 * 50 * ms) + int(120 * bit) - bench.cycle)
    assert host.reply() == message(HOST, COIN, ACK) * 2


@model_only("the host program's 2 % scenarios run on the RTL, with the same receive routine")
@pytest.mark.parametrize("rate", [0.98, 1.02])
def test_cctalk_device_with_a_host_2_percent_off(backend, rate):
    """The model host's bit is 2 % short or long: the device reads its
    poll and the command with data and answers both."""
    bit, ms, unit = scale("rtl")

    def answer(loom):
        if loom.pop_available(2):
            loom.push(2, [ACK << 8 | 0])
    msgs = [message(COIN, HOST, POLL), message(COIN, HOST, 231, [0x01, 0x80])]
    bench, loom, bus, host = device_exchange(backend, "rtl", msgs, 10, rate=rate,
                                             answer=answer, spacing=150)
    assert host.reply() == message(HOST, COIN, ACK) * 2


@model_only("an error path; the device's ignore paths run on the RTL")
def test_cctalk_device_resyncs_after_a_glitch(backend):
    """A 0.3-bit low pulse (a start bit high again in its middle) makes
    the device wait for 50 ms of silence; a poll after that is answered."""
    bit, ms, unit = scale("rtl")
    bench, loom, bus = cctalk_bench(backend, device=True, build="rtl",
                                    nodes=[Jam(bit, 0.0, 0.3)])
    jam = bus.nodes[0]
    jam.t0 = bench.cycle + 100                       # the pulse, at once
    host = CcTalkHost(bit=bit, ms=ms)
    bus.add(host)
    host.send(message(COIN, HOST, POLL), at=bench.cycle + int(20 * bit + 60 * ms))
    bench.step(int(20 * bit + 60 * ms + 120 * bit))
    # The model host has no glitch filter: it reads the pulse as 0xFF.
    assert host.reply() == [0xFF] + message(HOST, COIN, ACK)


# ---------------------------------------------------------- both programs
def together(backend, build="rtl"):
    """The host program (thread 0) and the device program (thread 2, at
    address 2) on one line."""
    return cctalk_bench(backend, host=True, device=True, build=build)


def test_cctalk_host_and_device_together_poll(backend):
    """The PHY-GL-SDF candidate: the host program polls the device
    program; the device ACKs on its own and the host reports the ACK and
    status good. Both programs' edges lie on their grids."""
    bit, ms, unit = scale("rtl")
    bench, loom, bus = together(backend)
    loom.push(0, command(COIN, POLL, tmo=2))
    words = drain(bench, loom, 0, has_status, int(200 * bit), chunk=int(10 * bit))
    assert words == message(HOST, COIN, ACK) + [status(OK, 5)]
    line = chip_bytes(bus, bit)
    assert [b.value for b in line] == message(COIN, HOST, POLL) + message(HOST, COIN, ACK)
    assert loom.pop_available(2) == []


def test_cctalk_host_and_device_together_with_data(backend):
    """A command with data from the host program reaches the device
    program's host interface; its answer, with data, reaches the host
    program's."""
    bit, ms, unit = scale("rtl")
    bench, loom, bus = together(backend)
    loom.push(0, command(COIN, 231, [0x0F, 0xF0], tmo=8))
    got = drain(bench, loom, 2, lambda w: len(w) >= 3, int(200 * bit),
                chunk=int(10 * bit))
    assert got == [231 << 8 | 2, 0x0F, 0xF0]
    loom.push(2, [ACK << 8 | 2, 0xAB, 0xCD])
    words = drain(bench, loom, 0, has_status, int(200 * bit), chunk=int(10 * bit))
    assert words == message(HOST, COIN, ACK, [0xAB, 0xCD]) + [status(OK, 7)]
