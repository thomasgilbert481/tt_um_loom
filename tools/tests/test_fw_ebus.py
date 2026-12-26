"""L3-EBUS on the model and the RTL: firmware/ebus_master.loom and
firmware/ebus_slave.loom.

Each Loom node runs on its own thread with its own pins (TX = OUTt, RX =
INt); ``tools.protomodels.ebus.EbusBus`` makes the bus the wired AND of
the chip's TX pins and the model devices (a SYN generator, slaves, a
master), seen by the chip's RX pins. The master spills into the next
thread's quarter, so two Loom masters run on threads 0 and 2.

Expected values come from the eBUS specification through the reference
model (escaping, the CRC over the expanded symbols, ACK/NACK, the one
repetition, the SYN that ends a telegram, the 4300 us address window after
SYN), from two telegrams captured on a real bus and published in the
ebusd wiki (replayed from their decoded content), and from the program
headers (host formats), never from what the model or the RTL did. Pin
timing is measured on the bus: every edge of every symbol against the bit
grid its start edge sets, and every address byte's start against the
SYN's start edge.

Rates: 2400 bit/s at 45.45 MHz on the model (one scenario), and a test
rate of 384 clocks a bit (a tick of 64 clocks, the program's proved
floor) for the rest, on the model and on the RTL.

Every body takes a ``backend`` (``tools/tests/fw_backend.py``): pytest runs
them on the golden model, ``test/test_fw.py`` on the RTL.
"""

import pytest

from tools.loomasm import assemble_text
from tools.loomisa import REPO, load
from tools.protomodels.ebus import (ACK, BROADCAST, ESC, CLOCK, NACK, SYN,
                                    TV_MAX_SLOW_US, TV_MAX_US, TZ_MIN_US, EbusBus,
                                    EbusListener, EbusMaster, EbusSlave,
                                    EbusSynGen, address_delays,
                                    check_symbols, master_part, segments,
                                    slave_part)
from tools.tests.fw_backend import model_only

ISA = load()
MASTER = REPO / "firmware" / "ebus_master.loom"
SLAVE = REPO / "firmware" / "ebus_slave.loom"
IMEM = 512

# A tick is a sixth of a bit (program headers).
FAST_T = 384                        # the test rate: 384 clocks a bit
REAL_T = CLOCK / 2400               # 18937.5 clocks a bit
MID_T = 1536                       # 256 clocks a tick, for the rate tolerance
TICKS = {FAST_T: (64, 0), MID_T: (256, 0), REAL_T: (3156, 64)}

# The master's report (program header).
OK, NACKED, NOANS, CRCERR, REP, SREP = 1, 2, 4, 8, 16, 32
END = 0x8000
MS, MM, BC = 1, 2, 3                # the header's kind field
# The slave's report (program header).
ANSWERED, BCAST, S_REP, FAILED, S_NACKED = 1, 2, 4, 8, 16

# Two telegrams captured on a real bus (ebusd wiki, "3.1. TCP client
# commands", lines 569 and 572): master part, slave part.
CAP1 = ((0x10, 0x25, 0xB5, 0x09, [0x29, 0x00, 0x00]), [0x00, 0x00, 0x92, 0x03, 0x00])
CAP1_WIRE = bytes.fromhex("1025b50903290000e4" "00" "050000920300" "89" "00")
CAP2 = ((0x31, 0x15, 0xB5, 0x09, [0x0D, 0x87, 0x00]), [0x15, 0x45, 0x00, 0x00])
CAP2_WIRE = bytes.fromhex("3115b509030d8700ff" "00" "0415450000" "02" "00")


def image(path, threads):
    """``path`` on each of ``threads``: the file with only its ``.thread``
    and ``.pins`` lines changed, assembled for the 512-word memory."""
    words = {}
    text0 = path.read_text(encoding="utf-8")
    for t in threads:
        text = text0
        for old, new in ((".thread 0", ".thread %d" % t),
                         (".pins   TX = OUT0, RX = IN0",
                          ".pins   TX = OUT%d, RX = IN%d" % (t, t))):
            assert text.count(old) == 1, old
            text = text.replace(old, new)
        prog = assemble_text(text, path.name, isa=ISA, imem_words=IMEM, strict=True)
        assert prog.diagnostics == []
        overlap = set(words) & set(prog.words)
        assert not overlap, "programs overlap at %s" % sorted(overlap)[:4]
        words.update(prog.words)
    return words


def setup(backend, T, masters=(), slaves=(), devices=(), first_syn=12, gen=True):
    """Loom masters on ``masters`` and Loom slaves on ``slaves`` at ``T``
    clocks a bit, model ``devices``, a SYN generator and an ear on the
    bus; returns ``(bench, loom, ear)``."""
    threads = list(masters) + list(slaves)
    if backend.name == "model":
        bench = backend.bench(features=("FIFO", "DMEM", "BE", "SETPD"),
                              imem_words=IMEM)
    else:
        bench = backend.bench()
    loom = backend.loom(bench, isa=ISA)
    # PIN_OUT resets to 0, a dominant TX: the host releases the TX pins
    # before the bus is joined (program headers).
    loom.set_pin_out(sum(1 << (8 + t) for t in threads))
    ear = EbusListener(T)
    syn = [EbusSynGen(T, first=1e9)] if gen else []     # none while loading
    bench.add(EbusBus(syn + [ear] + list(devices),
                      tx=["OUT%d" % t for t in threads],
                      rx=["IN%d" % t for t in threads]))
    words = image(MASTER, masters)
    if slaves:
        words.update(image(SLAVE, slaves))
    loom.load(words)
    ti, tf = TICKS[T]
    for t in threads:
        loom.write_csr(t, "TICK_INT", ti)
        loom.write_csr(t, "TICK_FRAC", tf)
    loom.run(threads)
    for g in syn:                   # the first SYN ``first_syn`` bits after RUN
        g.first = bench.cycle + first_syn * T
    return bench, loom, ear


def header(zz, nn, kind=MS):
    return zz | (nn << 8) | (kind << 13)


def send(loom, t, qq_gen, telegram, kind=MS):
    """Configure master ``t`` (``(QQ, GEN)``, or None if done before) and
    give it ``telegram`` = ``(QQ, ZZ, PB, SB, data)``."""
    words = list(qq_gen) if qq_gen else []
    _, zz, pb, sb, data = telegram
    loom.push(t, words + [header(zz, len(data), kind), pb, sb] + list(data))


def collect(loom, wanted, bench, T, max_bits=2000):
    """Pops master reports until each thread ``t`` has ``wanted[t]``;
    returns ``{t: [(words before the status, status bits)]}``."""
    got = {t: [] for t in wanted}
    cur = {t: [] for t in wanted}
    for _ in range(max_bits // 4):
        if all(len(got[t]) >= n for t, n in wanted.items()):
            return got
        for t in wanted:
            for w in loom.pop_available(t):
                if w & END:
                    got[t].append((cur[t], w & 0x7FFF))
                    cur[t] = []
                else:
                    cur[t].append(w)
        bench.step(int(4 * T))
    raise AssertionError("reports incomplete: %r" % got)


def assert_timing(ear, T):
    """Every symbol on its grid; every address byte after a SYN inside
    spec 6.3's window: tZmin .. tZmin + tVmax, with tVmax at -1.2 % (the
    tightest, 14.38 us) at 2400 bit/s and at the nominal rate (59.93 us)
    at the test rate, where the receiver's few clocks of start-edge latency
    are a larger part of a bit. Returns the delays in microseconds."""
    bad = check_symbols(ear.decoder.symbols, T)
    assert not bad, bad[:4]
    tv = TV_MAX_SLOW_US if T == REAL_T else TV_MAX_US
    delays = address_delays(ear.decoder.symbols, T)
    for d in delays:
        assert TZ_MIN_US <= d <= TZ_MIN_US + tv, d
    return delays


def followed_by_syn(ear, symbols):
    """``SYN symbols SYN`` appears on the bus with nothing between."""
    v, n = ear.decoder.values(), len(symbols)
    return any(v[i] == SYN and v[i + 1:i + 1 + n] == list(symbols) and
               v[i + 1 + n] == SYN for i in range(len(v) - n - 1))


def wire(ear):
    """The symbols on the bus, split at SYN (one list per bus access)."""
    return segments(ear.decoder.values())


# ----------------------------------------------------------- the master
def master_captured(backend, T):
    """CAP1 from the Loom master to a model slave answering as captured."""
    (qq, zz, pb, sb, data), answer = CAP1
    slave = EbusSlave(T, zz, answer)
    bench, loom, ear = setup(backend, T, masters=[0], devices=[slave])
    send(loom, 0, (qq, 0), CAP1[0])
    rep = collect(loom, {0: 1}, bench, T)[0]
    assert rep == [([len(answer)] + answer, OK)], rep
    assert wire(ear) == [list(CAP1_WIRE)]
    assert followed_by_syn(ear, CAP1_WIRE)          # the master's own SYN
    delays = assert_timing(ear, T)
    assert len(delays) >= 1
    assert loom.badop() == 0
    return delays


def test_ebus_master_captured_telegram(backend):
    """A telegram captured on a real bus (ebusd wiki), sent by the Loom
    master to a model slave answering with the captured slave part: every
    symbol on the bus equals the capture, CRCs included, then the
    master's SYN; the host gets the slave's NN and data and OK."""
    master_captured(backend, FAST_T)


@model_only("2400 bit/s: about 1.5 million clocks")
def test_ebus_master_captured_telegram_2400(backend):
    """The same at eBUS's own 2400 bit/s, with the address byte inside the
    tightest window of spec 6.3 (4300 us to 4314.38 us after the SYN's
    start edge)."""
    delays = master_captured(backend, REAL_T)
    assert all(abs(d - 4305.6) < 1.0 for d in delays), delays


def test_ebus_master_escapes_and_bad_answer(backend):
    """A9h and AAh in the master's data and in the answer go out as A9 00
    and A9 01 (spec 5.1), the CRCs over the expanded symbols; the model
    slave spoils its first answer's CRC, the master NACKs it, the slave
    sends it again (spec 7.4) and the master ACKs it. The host gets the
    answer unescaped, with OK and SREP."""
    T = FAST_T
    tel = (0x03, 0x08, 0xB5, 0x09, [ESC, 0x29, SYN])
    answer = [0x01, SYN, ESC, 0x7F]
    slave = EbusSlave(T, 0x08, answer, spoil=1)
    bench, loom, ear = setup(backend, T, masters=[0], devices=[slave])
    send(loom, 0, (0x03, 0), tel)
    rep = collect(loom, {0: 1}, bench, T)[0]
    assert rep == [([len(answer)] + answer, OK | SREP)], rep
    mp = master_part(*tel)
    assert mp[5:9] == [ESC, 0x00, 0x29, ESC]         # expanded on the wire
    raw = slave_part(answer)
    bad = raw[:-1] + [raw[-1] ^ 0x01]                 # the spoiled CRC (no escape)
    assert wire(ear) == [mp + [ACK] + bad + [NACK] + raw + [ACK]]
    assert [(u[:-1], good) for u, good in slave.seen] == \
        [(list(tel[:4]) + [len(tel[4])] + tel[4], True)]
    assert_timing(ear, T)
    assert loom.badop() == 0


@model_only("covered by the NACKed answer on the RTL; about 110,000 clocks")
def test_ebus_master_part_nacked_repeats(backend):
    """The model slave NACKs a good master part once: the master repeats
    it from QQ (spec 7.4) and the second is answered; REP in the status.
    NACKed twice, the master gives up without SYN: NACKED."""
    T = FAST_T
    tel = (0x03, 0x08, 0x07, 0x04, [])
    slave = EbusSlave(T, 0x08, [0x0A], nack=3)
    bench, loom, ear = setup(backend, T, masters=[0], devices=[slave])
    send(loom, 0, (0x03, 0), tel)
    send(loom, 0, None, tel)
    rep = collect(loom, {0: 2}, bench, T)[0]
    assert rep == [([], NACKED | REP), ([1, 0x0A], OK | REP)], rep
    mp = master_part(*tel)
    assert wire(ear) == [mp + [NACK] + mp + [NACK],
                         mp + [NACK] + mp + [ACK] + slave_part([0x0A]) + [ACK]]
    assert_timing(ear, T)
    assert loom.badop() == 0


def test_ebus_master_broadcast_short(backend):
    """The shortest exchange, the gate-level candidate: a broadcast of one
    data byte (ZZ = FEh, no ACK: spec 4.3) right after the first SYN, the
    address in the window after the SYN, then the master's SYN."""
    T = FAST_T
    tel = (0x07, BROADCAST, 0x05, 0x03, [0x2C])
    bench, loom, ear = setup(backend, T, masters=[0], first_syn=24)
    send(loom, 0, (0x07, 0), tel, kind=BC)
    rep = collect(loom, {0: 1}, bench, T)[0]
    assert rep == [([], OK)], rep
    assert wire(ear) == [master_part(*tel)]
    assert followed_by_syn(ear, master_part(*tel))
    assert len(assert_timing(ear, T)) == 1
    assert loom.badop() == 0


# ------------------------------------------------------ two masters
TWO = (0, 2)                        # the master takes two quarters


def test_ebus_two_masters_arbitrate(backend):
    """Loom masters on threads 0 and 2 (QQ 10h and 31h) both hold a
    telegram at the same SYN and send their addresses together: 10h wins
    at bit 0 (a LOW 0 over a released 1), 31h lets go, and its telegram
    goes out after the winner's SYN. Both are the captured telegrams,
    symbol for symbol, answered by two model slaves."""
    T = FAST_T
    s1 = EbusSlave(T, CAP1[0][1], CAP1[1])
    s2 = EbusSlave(T, CAP2[0][1], CAP2[1])
    bench, loom, ear = setup(backend, T, masters=TWO, devices=[s1, s2],
                             first_syn=40)
    send(loom, 0, (CAP1[0][0], 0), CAP1[0])
    send(loom, 2, (CAP2[0][0], 0), CAP2[0])
    rep = collect(loom, {0: 1, 2: 1}, bench, T)
    assert rep[0] == [([len(CAP1[1])] + CAP1[1], OK)], rep
    assert rep[2] == [([len(CAP2[1])] + CAP2[1], OK)], rep
    assert wire(ear) == [list(CAP1_WIRE), list(CAP2_WIRE)]
    assert followed_by_syn(ear, CAP1_WIRE) and followed_by_syn(ear, CAP2_WIRE)
    assert len(assert_timing(ear, T)) >= 2
    assert loom.badop() == 0


# ------------------------------------------------------------ the slave
def test_ebus_master_and_slave(backend):
    """The Loom master (thread 0) asks the Loom slave (thread 2), with
    A9h and AAh on both sides: on the bus the master part, the slave's
    ACK, the answer the slave's host set, the master's ACK and SYN, each
    expanded with its CRC as the model builds it; each host gets the
    other side's bytes unescaped."""
    T = FAST_T
    tel = (0x01, 0x06, 0x50, 0x22, [SYN, 0x00, ESC])
    answer = [ESC, 0x12, SYN]
    # the first SYN after the slave has loaded its answer (it is not
    # watching the bus while it loads) and the master its telegram
    bench, loom, ear = setup(backend, T, masters=[0], slaves=[2], first_syn=60)
    loom.push(2, [0x06, len(answer)] + answer)
    send(loom, 0, (0x01, 0), tel)
    rep = collect(loom, {0: 1, 2: 1}, bench, T)
    assert rep[0] == [([len(answer)] + answer, OK)], rep
    mp = list(tel[:4]) + [len(tel[4])] + tel[4]
    assert rep[2] == [(mp, ANSWERED)], rep
    sp = slave_part(answer)
    assert wire(ear) == [master_part(*tel) + [ACK] + sp + [ACK]]
    assert followed_by_syn(ear, master_part(*tel) + [ACK] + sp + [ACK])
    assert_timing(ear, T)
    assert loom.badop() == 0


def test_ebus_slave_nacks_bad_crc(backend):
    """A model master's first master part carries a spoiled CRC: the Loom
    slave NACKs it, the master repeats it (spec 7.4), the slave ACKs and
    answers; its host gets the telegram once, with NACKED and ANSWERED. A
    telegram to another address on the way is left alone."""
    T = FAST_T
    m = EbusMaster(T)
    other = m.send(0x10, 0x25, 0xB5, 0x09, [0x29])
    job = m.send(0x10, 0x15, 0xB5, 0x04, [0x0D], spoil=1)
    answer = [0x33, 0x44]
    # the first SYN after the slave has loaded its answer and resynced
    bench, loom, ear = setup(backend, T, slaves=[0], devices=[m], first_syn=40)
    loom.push(0, [0x15, len(answer)] + answer)
    rep = collect(loom, {0: 1}, bench, T)[0]
    assert rep == [([0x10, 0x15, 0xB5, 0x04, 1, 0x0D], ANSWERED | S_NACKED)], rep
    assert job.acks == [NACK, ACK] and job.answer == [2] + answer
    good = master_part(0x10, 0x15, 0xB5, 0x04, [0x0D])
    bad = good[:-1] + [good[-1] ^ 0x01]
    assert wire(ear)[-1] == bad + [NACK] + good + [ACK] + slave_part(answer) + [ACK]
    assert other.done and other.acks == []           # no one answered 25h
    assert_timing(ear, T)
    assert loom.badop() == 0


@model_only("the spec's rate tolerance at 1536 clocks a bit: about 500,000 clocks each")
@pytest.mark.parametrize("error", [-0.012, 0.012])
def test_ebus_slave_sender_rate_off(backend, error):
    """A model master whose bit rate is 1.2 % off (spec 2's tolerance)
    asks the Loom slave: every character is sampled from its own start
    edge, so the telegram is taken and answered; the master, at its own
    rate, reads the answer back good. Run at 1536 clocks a bit: at the
    384-clock test rate a 1.2 % fast sender leaves 0.38 bit (146 clocks)
    between the stop bit's middle and the next start edge, less than the
    receiver's work on some characters (about 45 slots), so the start-edge
    latency grows from character to character (program header)."""
    T = MID_T
    m = EbusMaster(T * (1 + error))
    job = m.send(0x30, 0x35, 0x07, 0x04, [0x5A, ESC])
    answer = [0x0A, 0x0B, SYN]
    # the first SYN after the slave has loaded its answer and resynced
    bench, loom, ear = setup(backend, T, slaves=[0], devices=[m], first_syn=80)
    loom.push(0, [0x35, len(answer)] + answer)
    rep = collect(loom, {0: 1}, bench, T)[0]
    assert rep == [([0x30, 0x35, 0x07, 0x04, 2, 0x5A, ESC], ANSWERED)], rep
    assert job.acks == [ACK] and job.answer == [3] + answer
    assert loom.badop() == 0


@model_only("covered by the other slave and master scenarios; about 60,000 clocks")
def test_ebus_broadcast(backend):
    """A broadcast (ZZ = FEh) from the Loom master: no ACK (spec 4.3), the
    master's SYN right after its CRC; the Loom slave takes it and reports
    it as BCAST without answering."""
    T = FAST_T
    tel = (0x03, BROADCAST, 0xFE, 0x01, [0x0A, 0x0B])
    # the first SYN after the slave has loaded its answer (it is not
    # watching the bus while it loads) and the master its telegram
    bench, loom, ear = setup(backend, T, masters=[0], slaves=[2], first_syn=60)
    loom.push(2, [0x08, 0])
    send(loom, 0, (0x03, 0), tel, kind=BC)
    rep = collect(loom, {0: 1, 2: 1}, bench, T)
    assert rep[0] == [([], OK)], rep
    assert rep[2] == [([0x03, BROADCAST, 0xFE, 0x01, 2, 0x0A, 0x0B], BCAST)], rep
    assert wire(ear) == [master_part(*tel)]
    assert followed_by_syn(ear, master_part(*tel))
    assert_timing(ear, T)
    assert loom.badop() == 0


@model_only("35 ms of idle before the first SYN: about 100,000 clocks")
def test_ebus_master_is_syn_generator(backend):
    """No other SYN source: the master with GEN set sends AUTO-SYN after
    35 ms of HIGH (spec 9.1, 84 bit times), arbitrates after its own SYN
    and sends the captured telegram; SYNs keep coming after 84 bit times
    of HIGH while the bus is idle."""
    T = FAST_T
    (qq, zz, pb, sb, data), answer = CAP1
    slave = EbusSlave(T, zz, answer)
    bench, loom, ear = setup(backend, T, masters=[0], devices=[slave], gen=False)
    send(loom, 0, (qq, 1), CAP1[0])
    rep = collect(loom, {0: 1}, bench, T, max_bits=4000)[0]
    assert rep == [([len(answer)] + answer, OK)], rep
    bench.step(int(200 * T))
    syms = ear.decoder.symbols
    assert wire(ear) == [list(CAP1_WIRE)]
    assert syms[0].value == SYN and syms[0].start >= 84 * T
    # the HIGH time before every SYN that follows idle: at least 84 bit
    # times (35 ms); at most 100 (41.7 ms) after the master's own telegram,
    # where its report and a 10-bit resync come first
    idle = [(b.start - a.end) / T for a, b in zip(syms, syms[1:])
            if b.value == SYN and b.start - a.end > 20 * T]
    assert len(idle) >= 2 and all(84 <= g <= 100 for g in idle), idle
    assert_timing(ear, T)
    assert loom.badop() == 0


# ----------------------------------------------------- the model itself
def test_ebus_model_crc_vectors():
    """The reference model alone: ebusd's test vector (10 fe b5 05 04 27
    a9 15 aa, unescaped: CRC 77h over the expanded symbols) and the two
    captured telegrams' four CRCs."""
    from tools.protomodels.ebus import crc8, escape, unescape
    data = [0x10, 0xFE, 0xB5, 0x05, 0x04, 0x27, 0xA9, 0x15, 0xAA]
    assert crc8(escape(data)) == 0x77
    assert unescape(escape(data)) == data
    for wire_ in (CAP1_WIRE, CAP2_WIRE):
        w = list(wire_)
        m_end = 5 + w[4] + 1                 # QQ ZZ PB SB NN data CRC
        assert crc8(w[:m_end - 1]) == w[m_end - 1]
        s0 = m_end + 1                       # after the slave's ACK
        s_end = s0 + 1 + w[s0] + 1
        assert crc8(w[s0:s_end - 1]) == w[s_end - 1]
    (qq, zz, pb, sb, data), answer = CAP1
    assert master_part(qq, zz, pb, sb, data) + [ACK] + slave_part(answer) + [ACK] \
        == list(CAP1_WIRE)
