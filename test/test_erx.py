# SPDX-License-Identifier: Apache-2.0
"""The Ethernet receiver (docs/SEMANTICS.md 6.13, D-037): L1 tests.

Unit tests drive the standalone `erx_unit` of tb.v (RTL only): the five
pads at quarter-cycle points (6.13.10) from a line model, and the access
port (ERX_CTRL / ERX_STAT writes, the ERX_DATA pop) at any edge. Expected
values come from IEEE 802.3 (zlib.crc32, octets LSB first, Manchester with
the bit in the cell's second half) and from the text of 6.13 (CSR layouts,
end word, FIFO rules), never from the golden model (METH-1). One test
checks the closed form of 6.13.5a against erx_ref.step(), a literal
transcription of 6.13.5's step(v), on random ERX-10 states (ERX-12).
The chip tests read CAPS, VERSION, the CSRs and pin_in(15/22) through
firmware, and pop a frame through CSRR ERX_DATA on the real core."""

import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from cocotb.utils import get_sim_time

import erx_ref as R

CLK_PS = 25000                       # 40 MHz: the line model's time base
D_TAPS = (3.125, 6.25, 9.375)        # d1, d2, d3 in ns (6.13.1)
CTRL, STAT, POP = 1, 2, 4            # erx_we bits


def gl(dut):
    return not hasattr(dut, "erx_unit")


def skip_gl(dut):
    if gl(dut):
        dut._log.info("standalone erx_unit is RTL only; skipped")
        return True
    return False


class Unit:
    """Cycle driver of tb.erx_unit. Cycle k is the cycle after edge k
    (edge 0 is the last with rst_n low). The line model's time t (ns) is
    k * 25 at rising edge k. Pads change at quarter points only: at
    t = 25k + 6.25 they take the values the falling edge at 25k + 12.5
    samples, at 25k + 18.75 those the rising edge 25(k + 1) samples."""

    def __init__(self, dut):
        self.dut = dut
        self.k = 0
        self.line = None             # R.Line or None (idle at 0)
        self.rxc = None              # function of t, or None (0)
        self.popping = True
        self.words = []              # (rend, data) of every pop
        self.stat_log = []

    async def reset(self):
        d = self.dut
        try:                       # impl="py": see spi_host.LoomHost.start
            clock = Clock(d.clk_erx, CLK_PS, unit="ps", impl="py")
        except TypeError:
            clock = Clock(d.clk_erx, CLK_PS, unit="ps")
        cocotb.start_soon(clock.start())
        d.rst_n_erx.value = 0
        d.erx_we.value = 0
        d.erx_val.value = 0
        d.erx_pad.value = 0
        for _ in range(3):
            await RisingEdge(d.clk_erx)
        await Timer(1, unit="ns")
        d.rst_n_erx.value = 1
        self.k = 0

    def pads(self, t):
        ln = self.line
        rx = (lambda tt: ln.rxd(tt)) if ln else (lambda tt: 0)
        c = self.rxc(t) if self.rxc else 0
        return (rx(t) | (c << 1) | (rx(t - D_TAPS[0]) << 2)
                | (rx(t - D_TAPS[1]) << 3) | (rx(t - D_TAPS[2]) << 4))

    def stat(self):
        return int(self.dut.erx_stat_rd.value)

    def ctrl(self):
        return int(self.dut.erx_ctrl_rd.value)

    def data(self):
        return int(self.dut.erx_data_rd.value)

    async def cycle(self, we=0, val=0):
        """From 1 ns after edge k to 1 ns after edge k + 1. `we`/`val` is
        the access committing at edge k + 1; a pop is added when popping
        and the FIFO is not empty in cycle k (as a reader thread would)."""
        d = self.dut
        if self.popping and int(d.erx_nempty.value):
            self.words.append((int(d.erx_rend.value), self.data()))
            we |= POP
        t = 25.0 * self.k
        await Timer(5250, unit="ps")
        d.erx_pad.value = self.pads(t + 12.5)
        d.erx_we.value = we
        d.erx_val.value = val & 0xFFFF
        await Timer(12500, unit="ps")
        d.erx_pad.value = self.pads(t + 25.0)
        await RisingEdge(d.clk_erx)
        await Timer(1, unit="ns")
        d.erx_we.value = 0
        self.k += 1
        s = self.stat()
        # Status pins are the live bits of ERX_STAT (6.13.4).
        assert int(d.erx_rrdy.value) == (s >> 3) & 1
        assert int(d.erx_rend.value) == (s >> 4) & 1
        self.stat_log.append(s)

    async def run(self, n):
        for _ in range(n):
            await self.cycle()

    async def write(self, which, val):
        await self.cycle(which, val)

    def frames(self):
        """Split the popped words into frames: (data words, end word)."""
        out, cur = [], []
        for e, w in self.words:
            if e:
                out.append((cur, w))
                cur = []
            else:
                cur.append(w)
        return out, cur


async def unit(dut):
    u = Unit(dut)
    await u.reset()
    return u


def octet_frame(n, seed=1):
    """n octets of frame (destination to payload), then the FCS."""
    rnd = random.Random(seed)
    return R.with_fcs([rnd.randrange(256) for _ in range(n)])


def wire_bits(octets, extra=()):
    return R.octet_bits(R.PREAMBLE) + R.octet_bits(octets) + list(extra)


async def send(u, octets, ctrl, extra=(), t0=1000.0, tb=100.0, tail=40,
               carrier=False, cut=None):
    """REN etc. by an ERX_CTRL write at edge 1, then one frame starting at
    line time t0 (ns), then `tail` cycles. With `carrier` RXC is the ideal
    squelch; `cut` (ns) drops it there."""
    bits = wire_bits(octets, extra)
    u.line = R.Line(bits, t0, tb)
    if carrier:
        stop = cut if cut is not None else 1e18
        u.rxc = lambda t: u.line.carrier(t) if t < stop else 0
    await u.write(CTRL, ctrl)
    n = int((u.line.t_end + 400) / 25) - u.k + tail
    await u.run(n)
    return bits


def check_frame(u, octets, nbits=None, fcsok=1, wlost=0, cause=0):
    frames, rest = u.frames()
    assert rest == [], f"words after the last end word: {rest}"
    assert len(frames) == 1, f"{len(frames)} frames"
    words, ew = frames[0]
    nb = 8 * len(octets) if nbits is None else nbits
    want = R.words_of(octets[: nb // 8])
    assert words == want, f"words {[hex(w) for w in words[:8]]}... " \
        f"want {[hex(w) for w in want[:8]]}..."
    assert ew == R.end_word(nb, fcsok, wlost, cause), \
        f"end word {ew:#06x}, want {R.end_word(nb, fcsok, wlost, cause):#06x}"


@cocotb.test()
async def test_erx_reset_and_csrs(dut):
    """6.13.4: ERX_CTRL and ERX_STAT read 0 after reset, ERX_DATA 0 and the
    status pins 0. ERX_CTRL stores bits 4 and 2:0, bit 3 (FLUSH) reads 0.
    An ERX_STAT write changes nothing but bits 10:8 (all 0 here). RCR
    reads 1 from the cycle after the first edge whose RXC(k) is 1:
    RXC(k) = R1(k - 1), so a pad first sampled high at rising edge e
    is RXC(e + 1), RLOW clears at edge e + 2 and bit 7 reads 1 in cycle
    e + 2."""
    if skip_gl(dut):
        return
    u = await unit(dut)
    for _ in range(4):
        assert (u.ctrl(), u.stat(), u.data()) == (0, 0, 0)
        await u.cycle()
    await u.write(CTRL, 0xFFFF)
    assert u.ctrl() == 0x17
    await u.write(STAT, 0xFFFF)
    assert u.stat() & 0x700 == 0
    await u.write(CTRL, 0x0000)
    assert u.ctrl() == 0
    e = u.k + 1                                # RXC high from before edge e
    u.rxc = lambda t: 1 if t >= 25.0 * e - 12.5 else 0
    seen = None
    for _ in range(8):
        await u.cycle()
        if seen is None and u.stat() & 0x80:
            seen = u.k
    assert seen == e + 2, f"RCR rose in cycle {seen}, want {e + 2}"
    # NOCD forces the carrier (CR = NOCD | RLOW < 8).
    u.rxc = None
    await u.run(12)
    assert u.stat() & 0x80 == 0
    await u.write(CTRL, 0x4)
    assert u.stat() & 0x80


@cocotb.test()
async def test_erx_frame64_oct0(dut):
    """A 64-octet frame (60 + FCS) on a clean line, OCT = 0, NOCD = 1:
    lock, SFD, every word through ERX_DATA, then the end word (FCSOK,
    CAUSE 0 at TP_IDL's missing transition). RLCK and RFRM are seen."""
    if skip_gl(dut):
        return
    u = await unit(dut)
    octets = octet_frame(60, seed=64)
    await send(u, octets, ctrl=0x5)            # REN, NOCD
    check_frame(u, octets)
    assert any(s & 0x20 for s in u.stat_log), "RLCK never 1"
    assert any(s & 0x40 for s in u.stat_log), "RFRM never 1"
    assert u.stat() & 0x7 == 0


@cocotb.test()
async def test_erx_frame64_oct1_carrier(dut):
    """The same at OCT = 1 (eight samples a clock, the board's taps at
    3.125, 6.25, 9.375 ns), NOCD = 0 with RXC from the squelch, a line
    100 ppm slow and a random phase: the midrange lock, the offset load
    and the block detectors on a clean line deliver the frame intact."""
    if skip_gl(dut):
        return
    u = await unit(dut)
    octets = octet_frame(60, seed=65)
    await send(u, octets, ctrl=0x3, carrier=True, t0=1013.7,
               tb=100.0 * (1 + 100e-6))
    check_frame(u, octets)
    assert any(s & 0x80 for s in u.stat_log), "RCR never 1"


@cocotb.test()
async def test_erx_bad_crc_and_odd_bits(dut):
    """A frame with one payload bit flipped reads FCSOK = 0; a frame of 21
    octets (ONE, its last word one byte) followed by 3 dribble bits reads
    DRIB = 3 with FCSOK = 1 (the CRC taken at the last octet boundary,
    6.13.6). OCT = 1, NOCD = 1."""
    if skip_gl(dut):
        return
    u = await unit(dut)
    octets = octet_frame(20, seed=7)
    bad = list(octets)
    bad[5] ^= 0x10
    await send(u, bad, ctrl=0x7)
    check_frame(u, bad, fcsok=0)
    u.words = []
    octets = octet_frame(17, seed=8)          # 21 octets with the FCS
    await send(u, octets, ctrl=0x7, extra=(1, 0, 1), t0=25.0 * u.k + 2000)
    check_frame(u, octets, nbits=8 * 21 + 3)
    ew = u.frames()[0][0][1]
    assert ew & 0xF == 0xB, f"ONE and DRIB 3: {ew:#x}"


# ----------------------------------------------- ERX-12 by random states
SIGNED = {"radj": 2, "rvote": 12, "rfrq": 14, "rmn": 5, "rmx": 5, "ru0": 5,
          "ru1": 5, "rd0": 5, "rd1": 5, "rdo": 9, "rwlk": 5}
FIELDS = ["ph", "rpv", "rpos", "rng", "rmc", "rva", "radj", "rvote", "rfrq",
          "rwlk", "rev", "rbit", "rsfr", "rbk", "rup", "rdn", "ru0", "ru1",
          "rd0", "rd1", "rdo"]


def rand_state(rnd, oct_):
    """A random state meeting ERX-10 (and ERX-9's hunt facts), biased
    toward the corners: cell ends, the record and walk thresholds, block
    ends."""
    spb, pm, pa, pb, nrec, nwalk = R.consts(oct_)
    ph = rnd.choice([R.HUNT, R.HUNT, R.SFD, R.DATA])
    s = {"ph": ph, "rhld": 0, "rev": 0, "rbit": rnd.randrange(2),
         "rsfr": rnd.randrange(256), "rpv": rnd.randrange(2),
         "rva": rnd.randrange(2), "rmc": rnd.randrange(2)}
    s["rpos"] = rnd.choice([rnd.randrange(spb), spb - 1 - rnd.randrange(3),
                            max(0, spb - 1 - rnd.randrange(9))])
    s["rfrq"] = rnd.choice([rnd.randint(-8191, 8191), rnd.randint(-600, 600),
                            rnd.choice([-8191, 8191, 128, -128, 256])])
    s["rdo"] = rnd.choice([rnd.randint(-224, 224), 16 * rnd.randint(-14, 14),
                           rnd.choice([7, 8, -8, -9, 224, -224])])
    for k in ("rmn", "rmx", "ru0", "ru1", "rd0", "rd1"):
        s[k] = rnd.randint(-15, 15)
    s["rup"], s["rdn"] = rnd.randrange(2), rnd.randrange(2)
    s["rbk"] = rnd.randrange(16)
    s["rwlk"] = 0
    if ph == R.HUNT:
        s["rng"] = rnd.choice([rnd.randrange(41), nrec, nrec + 1, nwalk - 1,
                               nwalk, 40, 39, 0, 1])
        s["rng"] = min(s["rng"], 40)
        lim = 64 if oct_ else 256
        s["rvote"] = rnd.randint(-lim + 1, lim - 1)
        if oct_ and s["rng"] >= nwalk:
            s["rwlk"] = rnd.choice([rnd.randint(-15, 15), 0, 15, -15])
        if s["rng"] == 40 and rnd.randrange(2):
            # Draft 0.12's halving at the lock: RFRQ odd and even, of each
            # sign, at +-1, 0 and +-8191.
            s["rfrq"] = rnd.choice([rnd.randint(-8191, 8191) | 1,
                                    rnd.randint(-8191, 8191) & ~1,
                                    rnd.randint(-40, 40),
                                    1, -1, 0, 2, -2, 3, -3, 8191, -8191])
        if oct_ and s["rng"] > nrec:
            for a, b in (("ru0", "ru1"), ("rd0", "rd1")):
                if s[a] > s[b]:
                    s[a], s[b] = s[b], s[a]
            if s["rng"] == nrec + 1:
                s["rup"], s["rdn"] = s["rpv"], 1 - s["rpv"]
            elif s["rng"] >= nrec + 2:
                s["rup"] = s["rdn"] = 1
            s["radj"] = 0
        else:
            s["radj"] = rnd.choice([-1, 0, 1]) if s["rmc"] else 0
    else:
        s["rng"] = rnd.randrange(64) % 42
        k = 1024 if ph == R.SFD else 2048
        s["rvote"] = rnd.randint(-k + 1, k - 1)
        s["radj"] = rnd.choice([-1, 0, 1]) if s["rmc"] else 0
        if oct_:
            s["rwlk"] = rnd.choice([0, 0, rnd.randint(-15, 15)])
            if ph == R.SFD:
                s["rbk"] = rnd.choice([rnd.randrange(8), 7])
            else:
                s["rbk"] = rnd.choice([rnd.randrange(16), 15])
            if s["rbk"]:
                a, b = sorted((rnd.randint(-7, 7), rnd.randint(-7, 7)))
                if ph == R.SFD and rnd.randrange(2):
                    # Draft 0.12's Q_SFD hit whatever |t|: a record at the
                    # edge it leans toward with |t| > 6, or |t| > 6 short
                    # of the edge (3, 4), or near the clip.
                    a, b = rnd.choice([(rnd.randint(0, 7), 7),
                                       (-7, rnd.randint(-7, 0)),
                                       (3, 4), (-4, -3), (3, 5), (-5, -3),
                                       (rnd.randint(-1, 1), 7),
                                       (-7, rnd.randint(-1, 1))])
                s["rmn"], s["rmx"] = a, b
                if ph == R.DATA:
                    if not (s["rup"] or s["rdn"]):
                        s["rup"] = 1
                    for f, a_, b_ in (("rup", "ru0", "ru1"),
                                      ("rdn", "rd0", "rd1")):
                        if s[f]:
                            lo, hi = sorted((rnd.randint(-7, 7),
                                             rnd.randint(-7, 7)))
                            s[a_], s[b_] = lo, hi
    return s


def rand_samples(rnd, oct_):
    n = 8 if oct_ else 2
    kind = rnd.randrange(4)
    if kind == 0:
        return [rnd.randrange(2) for _ in range(n)]
    v0 = rnd.randrange(2)
    out = [v0] * n
    for _ in range(1 if kind < 3 else 2):          # one or two steps
        i = rnd.randrange(n)
        out[i:] = [1 - out[i]] * (n - i)
    return out


def _put(h, val, width):
    h.value = val & ((1 << width) - 1)


def _get(h, name):
    v = int(h.value)
    w = SIGNED.get(name)
    if w and v >> (w - 1):
        v -= 1 << w
    return v


RTL_NAME = {"ph": "rph"}
WIDTH = {"ph": 3, "rpv": 1, "rpos": 5, "rng": 6, "rmc": 1, "rva": 1,
         "radj": 2, "rvote": 12, "rfrq": 14, "rwlk": 5, "rev": 2, "rbit": 1,
         "rsfr": 8, "rbk": 4, "rup": 1, "rdn": 1, "ru0": 5, "ru1": 5,
         "rd0": 5, "rd1": 5, "rdo": 9, "rmn": 5, "rmx": 5, "rhld": 1}


async def closed_form_vs_step(dut, oct_, n, seed):
    u = await unit(dut)
    eu = dut.erx_unit
    rnd = random.Random(seed)
    bad = []
    R.EVENTS.clear()
    for it in range(n):
        s = rand_state(rnd, oct_)
        smp = rand_samples(rnd, oct_)
        foff = rnd.randrange(2)
        cr = 1 if s["ph"] != R.HUNT else rnd.choice([1, 1, 0])
        for k, w in WIDTH.items():
            _put(getattr(eu, RTL_NAME.get(k, k)), s[k], w)
        eu.oct.value = oct_
        eu.foff.value = foff
        eu.nocd.value = cr
        eu.ren.value = 1
        eu.rlow.value = 8
        q = smp if oct_ else [0, 0, 0, smp[0], 0, 0, 0, smp[1]]
        eu.fc.value = q[3] | (q[2] << 1) | (q[1] << 2) | (q[0] << 3)
        dut.erx_sync_u.ff2.value = q[7] | (q[6] << 2) | (q[5] << 3) \
            | (q[4] << 4)
        ref = R.cycle_c(dict(s), smp, oct_, foff, cr)
        await Timer(5, unit="ns")
        await RisingEdge(dut.clk_erx)
        await Timer(1, unit="ns")
        got = {k: _get(getattr(eu, RTL_NAME.get(k, k)), k) for k in FIELDS}
        names = list(FIELDS)
        spb, pm, pa, pb, nrec, nwalk = R.consts(oct_)
        if (ref["ph"] == R.HUNT and ref["rng"] > nrec) or \
                (ref["ph"] in (R.SFD, R.DATA) and oct_ and ref["rbk"]):
            names += ["rmn", "rmx"]
            got["rmn"] = _get(eu.rmn, "rmn")
            got["rmx"] = _get(eu.rmx, "rmx")
        diff = [k for k in names if got[k] != ref[k]]
        if diff:
            bad.append((it, diff, s, smp, foff, cr,
                        {k: (got[k], ref[k]) for k in diff}))
            if len(bad) <= 5:
                dut._log.error(f"#{it} differs in {diff}: state {s} "
                               f"samples {smp} foff {foff} cr {cr} "
                               f"rtl/text {[(k, got[k], ref[k]) for k in diff]}")
    ev = {k: v for k, v in R.EVENTS.items() if k[0] == "sfd_end"
          or k[1] == oct_}
    dut._log.info(f"draft 0.12 cases met at OCT = {oct_}: {sorted(ev.items())}")
    assert not bad, f"{len(bad)} of {n} states differ"
    # The draft 0.12 rules were exercised: locks with RFRQ of each sign,
    # odd and even (the halving with OCT = 1, none with OCT = 0), and at
    # OCT = 1 Q_SFD block ends with |t| > 6 that are hits and that are not.
    for sg in (-1, 1):
        for odd in (0, 1):
            assert ev.get(("lock", oct_, sg, odd), 0) > 0, (sg, odd)
    if oct_:
        assert ev.get(("sfd_end", True, True), 0) > 0
        assert ev.get(("sfd_end", False, True), 0) > 0


@cocotb.test()
async def test_erx_closed_form_oct1(dut):
    """ERX-12 at OCT = 1: random ERX-10 states and sample vectors, the
    RTL's cycle (6.13.5a) against erx_ref.step() applied in order."""
    if skip_gl(dut):
        return
    await closed_form_vs_step(dut, 1, 10000, seed=1201)


@cocotb.test()
async def test_erx_closed_form_oct0(dut):
    """ERX-12 at OCT = 0, as above."""
    if skip_gl(dut):
        return
    await closed_form_vs_step(dut, 0, 2500, seed=1200)


@cocotb.test()
async def test_erx_overflow_elost_flush(dut):
    """6.13.6 with no reader: a 14-octet frame (7 words) keeps 3 data
    words, drops 4 (OVFL, WLOST) and still gets its end word (one entry
    is kept for it); a second frame finds the FIFO full, drops every word
    and its end word (ELOST). The reader then gets the first frame's 3
    words and its end word. ERX_STAT write 1s clears the sticky bits;
    FLUSH empties the FIFO."""
    if skip_gl(dut):
        return
    u = await unit(dut)
    u.popping = False
    f1 = octet_frame(10, seed=21)
    await send(u, f1, ctrl=0x5)
    assert u.stat() & 0x7 == 4, f"RQN {u.stat() & 7}"
    assert u.stat() & 0x100, "OVFL"
    f2 = octet_frame(10, seed=22)
    await send(u, f2, ctrl=0x5, t0=25.0 * u.k + 2000)
    s = u.stat()
    assert s & 0x7 == 4 and s & 0x300 == 0x300, f"stat {s:#x}"
    u.popping = True
    await u.run(6)
    frames, rest = u.frames()
    assert rest == [] and len(frames) == 1
    words, ew = frames[0]
    assert words == R.words_of(f1)[:3]
    assert ew == R.end_word(8 * len(f1), 1, wlost=1), f"{ew:#x}"
    await u.write(STAT, 0x0700)
    assert u.stat() & 0x700 == 0
    # FLUSH: refill with no reader, then flush.
    u.popping = False
    await send(u, f1, ctrl=0x5, t0=25.0 * u.k + 2000)
    assert u.stat() & 0x7 == 4
    await u.write(CTRL, 0x5 | 0x8)
    assert u.stat() & 0x7 == 0 and u.ctrl() == 0x5


@cocotb.test()
async def test_erx_carrier_lost_and_ctrl_write(dut):
    """End causes 1 and 2 (6.13.6): RXC drops mid-frame (NOCD = 0): the
    frame ends with CAUSE 1 within 8 cycles plus the end sequence; an
    ERX_CTRL write in Q_DATA ends the next with CAUSE 2. The words
    delivered before are the frame's first words."""
    if skip_gl(dut):
        return
    u = await unit(dut)
    f = octet_frame(30, seed=31)
    cut = 1000.0 + 100.0 * (64 + 8 * 12)            # inside octet 12
    await send(u, f, ctrl=0x1, carrier=True, cut=cut)
    frames, rest = u.frames()
    assert len(frames) == 1 and rest == []
    words, ew = frames[0]
    assert (ew >> 6) == 1 and not ew & 0x10, f"end word {ew:#x}"
    assert 4 <= len(words) <= 6 and words == R.words_of(f)[:len(words)]
    u.words = []
    u.rxc = None
    bits = wire_bits(f)
    u.line = R.Line(bits, 25.0 * u.k + 2000, 100.0)
    await u.write(CTRL, 0x5)
    while not u.stat() & 0x40:                       # RFRM
        await u.cycle()
    await u.run(200)
    await u.write(CTRL, 0x5)
    await u.run(10)
    frames, rest = u.frames()
    assert len(frames) == 1
    words, ew = frames[0]
    assert (ew >> 6) == 2, f"end word {ew:#x}"
    assert words == R.words_of(f)[:len(words)]


@cocotb.test()
async def test_erx_false_start_and_long_frame(dut):
    """A preamble cut after the lock (the line then holds TP_IDL's level,
    a missing transition in Q_SFD) is a false start: FALSC, nothing
    pushed, back to the hunt (6.13.5). Then a 200-octet frame at OCT = 0,
    delivered whole with LONG = 0 (6.13.6; the 1,518-octet limit is
    test_erx_long_frames')."""
    if skip_gl(dut):
        return
    u = await unit(dut)
    u.line = R.Line(R.octet_bits(R.PREAMBLE)[:52], 1000.0, 100.0)
    await u.write(CTRL, 0x5)
    await u.run(int(u.line.t_end / 25) + 60)
    assert any(s & 0x20 for s in u.stat_log), "no lock"
    assert u.stat() & 0x400, f"FALSC: stat {u.stat():#x}"
    assert u.words == [] and u.stat() & 0x67 == 0
    f = octet_frame(196, seed=41)
    await send(u, f, ctrl=0x5, t0=25.0 * u.k + 2000)
    check_frame(u, f)


# ------------------------------------------------- draft 0.12 (W-189)
PWIDTH = dict(WIDTH, rwb=4, rlen=11, rlow=4, ren=1, oct=1, nocd=1, foff=1,
              rcause=2, roct=1, rcrcb=1, rovf=1, rsw=16, rqt=5)


def poke(u, **regs):
    """Deposit register values in erx_unit (they hold until the RTL next
    assigns them at an edge); the state tests of ERX-12 do the same."""
    eu = u.dut.erx_unit
    for k, v in regs.items():
        _put(getattr(eu, RTL_NAME.get(k, k)), v, PWIDTH[k])


def peek(u, name):
    return _get(getattr(u.dut.erx_unit, RTL_NAME.get(name, name)), name)


async def poke_edge(u, samples, oct_, we=0, val=0, **regs):
    """One edge from a deposited state: the cycle's samples q0..q7 (OCT = 1)
    or the two of OCT = 0 are put on the sampler flops as ERX-12 does, and
    an optional access (`we`, `val`) commits at the edge."""
    d = u.dut
    poke(u, oct=oct_, **regs)
    q = samples if oct_ else [0, 0, 0, samples[0], 0, 0, 0, samples[1]]
    d.erx_unit.fc.value = q[3] | (q[2] << 1) | (q[1] << 2) | (q[0] << 3)
    d.erx_sync_u.ff2.value = q[7] | (q[6] << 2) | (q[5] << 3) | (q[4] << 4)
    d.erx_we.value = we
    d.erx_val.value = val
    await Timer(5, unit="ns")
    await RisingEdge(d.clk_erx)
    await Timer(1, unit="ns")
    d.erx_we.value = 0
    u.k += 1


# A lock (6.13.5 chain rule) from a deposited Q_HUNT state: RNG = 40, no
# record at RNG >= NWALK (OCT = 1), one crossing in the window; run A is
# the 41st mid crossing. OCT = 1: RPOS 10, the crossing at sample 2
# (position 12); OCT = 0: RPOS 2, the crossing at sample 1 (position 3).
LOCK1 = dict(ph=R.HUNT, rhld=0, rng=40, rmc=0, rpos=10, radj=0, rwlk=0,
             rvote=0, rpv=0, ru0=3, ru1=5, rd0=0, rd1=1, ren=1, nocd=1,
             foff=0, rlow=8)
LOCK0 = dict(LOCK1, rpos=2)
SMP1 = [0, 0, 1, 1, 1, 1, 1, 1]
SMP0 = [0, 1]


@cocotb.test()
async def test_erx_lock_halving(dut):
    """Draft 0.12's halving (6.13.5 chain rule, CF-4): with OCT = 1 a lock
    sets RFRQ <= RFRQ - (RFRQ >>> 1) = ceil(RFRQ / 2), the text's values
    (3 -> 2, -3 -> -1, -8191 -> -4095, +8191 -> +4096, 0, +1 -> +1, -1 ->
    0) and others; with OCT = 0 the lock leaves RFRQ. An ERX_CTRL write
    committing at the lock's edge (6.13.6): keeping OCT with w[4] = 0 the
    halved value stays (RDO loaded, RPH Q_HUNT or Q_OFF by w[0]); a write
    that changes OCT, or has w[4] = 1, leaves 0."""
    if skip_gl(dut):
        return
    u = await unit(dut)
    text = {3: 2, -3: -1, -8191: -4095, 8191: 4096, 0: 0, 1: 1, -1: 0,
            2: 1, -2: -1, 4: 2, -4: -2, 5: 3, -5: -2, 1000: 500,
            -1001: -500, 8190: 4095, -8190: -4095}
    for f, want in text.items():
        await poke_edge(u, SMP1, 1, rfrq=f, **LOCK1)
        assert peek(u, "ph") == R.SFD, "no lock"
        assert peek(u, "rfrq") == want, f"OCT 1 lock: {f} -> " \
            f"{peek(u, 'rfrq')}, want {want}"
        assert peek(u, "rdo") == 48                # dl 3, dh 4: dm 3
        await poke_edge(u, SMP0, 0, rfrq=f, **LOCK0)
        assert peek(u, "ph") == R.SFD, "no lock at OCT 0"
        assert peek(u, "rfrq") == f, "OCT 0 lock changed RFRQ"
    # ERX_CTRL writes at the lock's edge (old OCT = 1, RFRQ = 5).
    for val, ph, rfrq, rdo in ((0x03, R.HUNT, 3, 48), (0x02, R.OFF, 3, 48),
                               (0x01, R.HUNT, 0, 0), (0x13, R.HUNT, 0, 48),
                               (0x12, R.OFF, 0, 48)):
        await poke_edge(u, SMP1, 1, we=CTRL, val=val, rfrq=5, rdo=-32,
                        **LOCK1)
        got = (peek(u, "ph"), peek(u, "rfrq"), peek(u, "rdo"))
        assert got == (ph, rfrq, rdo), f"write {val:#x}: {got}"


@cocotb.test()
async def test_erx_halving_on_the_line(dut):
    """The halving on a real lock: two 64-octet frames at OCT = 1 on a line
    200 ppm slow. RFRQ is not changed in Q_HUNT, so the value F the first
    frame left is the lock's input; in the first cycle with RLCK = 1 of the
    second frame RFRQ reads F - (F >>> 1) (Q_SFD does not touch RFRQ,
    6.13.5). Both frames are delivered whole."""
    if skip_gl(dut):
        return
    u = await unit(dut)
    tb = 100.0 * (1 + 200e-6)
    f1 = octet_frame(60, seed=91)
    await send(u, f1, ctrl=0x7, t0=1007.1, tb=tb)
    check_frame(u, f1)
    F = peek(u, "rfrq")
    assert F not in (0, 1), f"the first frame left RFRQ {F}"
    u.words = []
    f2 = octet_frame(60, seed=92)
    u.line = R.Line(wire_bits(f2), 25.0 * u.k + 2011.3, tb)
    end = int((u.line.t_end + 400) / 25) + 40
    while not u.stat() & 0x20:
        assert peek(u, "rfrq") == F, "RFRQ moved before the lock"
        await u.cycle()
        assert u.k < end, "no lock"
    assert peek(u, "rfrq") == F - (F >> 1), \
        f"after the lock RFRQ {peek(u, 'rfrq')}, F {F}"
    await u.run(end - u.k)
    check_frame(u, f2)


@cocotb.test()
async def test_erx_sfd_hit_whatever_t(dut):
    """Draft 0.12's Q_SFD hit (6.13.5, CF-3; W-183 `sfdnc`): a Q_SFD block
    end (RBK 7 before the run) that reached the window edge it leans
    toward is a hit whatever |t|: RADJ <= sgn t, RVOTE <= 0 (draft 0.11:
    no vote, no hit). One with |t| > 6 short of the edge (RMN 3, RMX 4)
    has d = 0 and no hit: RVOTE takes V + f only. One run per case, its
    crossing at sample 7, no cell end in the cycle; RVOTE 100, RFRQ 0."""
    if skip_gl(dut):
        return
    u = await unit(dut)
    base = dict(ph=R.SFD, rhld=0, rmc=0, rbk=7, rvote=100, rfrq=0, radj=0,
                rwlk=0, rpv=0, rsfr=0, rev=0, ren=1, nocd=1, foff=0, rlow=8)
    smp = [0] * 7 + [1]
    # (RPOS, RMN, RMX) -> the run's err is RPOS + 7 - 16; (RADJ, RVOTE).
    cases = [((14, 3, 7), (1, 0)),        # err +5: t = 10, RMX = +7: hit
             ((4, -7, -3), (-1, 0)),      # err -5: t = -10, RMN = -7: hit
             ((13, 3, 4), (0, 100)),      # err +4: t = 7, no edge: d = 0
             ((5, -4, -3), (0, 100)),     # err -4: t = -7, no edge: d = 0
             ((9, -1, 7), (1, 0))]        # err 0: t = 6, inside the clip
    for (rpos, rmn, rmx), want in cases:
        await poke_edge(u, smp, 1, rpos=rpos, rmn=rmn, rmx=rmx, **base)
        got = (peek(u, "radj"), peek(u, "rvote"))
        assert got == want, f"RPOS {rpos} RMN {rmn} RMX {rmx}: {got}"
        assert peek(u, "rbk") == 0 and peek(u, "ph") == R.SFD


async def fast_line(u, ncyc, taps=False):
    """u.run(ncyc) for long frames: the same pad values at the same
    quarter points (the value a sampling instant sees is driven 6.25 ns
    before it), but a wake-up only where a pad changes, and a reader that
    pops each word at the edge after RQN > 0 is seen, as u.cycle() does.
    Without `taps` IN2..IN4 stay 0 (they are not sampled with OCT = 0)."""
    d = u.dut
    k0 = u.k
    e0 = get_sim_time("ps") - 1000                     # rising edge k0
    ln = u.line

    def pv(t):
        v = ln.rxd(t) | ((u.rxc(t) if u.rxc else 0) << 1)
        if taps:
            for b, dt in enumerate(D_TAPS):
                v |= ln.rxd(t - dt) << (b + 2)
        return v

    async def reader():
        while True:
            if not int(d.erx_nempty.value):
                await RisingEdge(d.erx_nempty)
                await Timer(1, unit="ns")
                continue
            u.words.append((int(d.erx_rend.value), u.data()))
            d.erx_we.value = POP
            await RisingEdge(d.clk_erx)
            await Timer(1, unit="ns")
            d.erx_we.value = 0

    task = cocotb.start_soon(reader()) if u.popping else None
    last = int(d.erx_pad.value)
    for j in range(1, 2 * ncyc + 1):
        v = pv(25.0 * k0 + 12.5 * j)
        if v != last:
            at = e0 + round((12.5 * j - 6.25) * 1000)
            await Timer(at - get_sim_time("ps"), unit="ps")
            d.erx_pad.value = v
            last = v
    end = e0 + ncyc * 25000 + 500                     # between edge and reader
    await Timer(end - get_sim_time("ps"), unit="ps")
    if task:
        task.cancel()
    d.erx_we.value = 0
    await Timer(500, unit="ps")
    u.k = k0 + ncyc


async def fast_send(u, octets, ctrl, extra=(), gap=2000.0, tail=40):
    """`send` with fast_line, OCT = 0: the ERX_CTRL write at the next edge,
    then the frame `gap` ns of line time later."""
    u.line = R.Line(wire_bits(octets, extra), 25.0 * u.k + gap, 100.0)
    u.rxc = None
    await u.write(CTRL, ctrl)
    await fast_line(u, int((u.line.t_end + 400) / 25) - u.k + tail)


def long_bit(u):
    return (u.frames()[0][0][1] >> 8) & 1


@cocotb.test()
async def test_erx_long_frames(dut):
    """Draft 0.12's LONG (6.13.6, end word bit 8): 1 when the frame had
    more than 1518 whole octets after the SFD (802.3's largest basic frame,
    destination address to FCS, is 1518 octets). Expected from those
    numbers: 1518 octets LONG 0; 1519 octets LONG 1; 2000 octets LONG 1
    with RLEN held at 1519, every word delivered (delivery does not
    change); an ERX_CTRL write in Q_HUNT after it keeps RLEN 1519; a
    64-octet frame after it LONG 0 (RLEN cleared at the SFD). OCT = 0,
    NOCD = 1, clean line, every frame read word by word; about 90 s of
    Icarus (the dribble-bit and end-edge cases are test_erx_rlen_edges')."""
    if skip_gl(dut):
        return
    u = await unit(dut)
    for n, extra, want in ((1518, (), 0), (1519, (), 1), (2000, (), 1)):
        u.words = []
        f = octet_frame(n - 4, seed=n + len(extra))
        await fast_send(u, f, ctrl=0x5, extra=extra)
        check_frame(u, f, nbits=8 * n + len(extra))
        assert long_bit(u) == want, f"{n} octets: LONG {long_bit(u)}"
        assert peek(u, "rlen") == min(n, 1519), f"RLEN {peek(u, 'rlen')}"
    await u.write(CTRL, 0x5)
    assert peek(u, "ph") == R.HUNT and peek(u, "rlen") == 1519
    u.words = []
    f = octet_frame(60, seed=64)
    await fast_send(u, f, ctrl=0x5)
    check_frame(u, f)
    assert long_bit(u) == 0 and peek(u, "rlen") == 64


async def end_words(u, n=6):
    """Run n cycles with the reader and return the end words popped."""
    u.words = []
    await u.run(n)
    frames, rest = u.frames()
    assert rest == [], rest
    return [ew for _, ew in frames]


def ew_of(drib, one, fcsok, cause, long_):
    """6.13.6's end word from its fields (bit 8 LONG, draft 0.12)."""
    return drib | (one << 3) | (fcsok << 4) | (cause << 6) | (long_ << 8)


# Q_DATA with a decided bit (REV 1) completing octet RLEN + 1 at this edge.
OCTET = dict(ph=R.DATA, rhld=0, rev=1, rbit=1, rwb=7, rpos=0, rpv=0,
             rmc=0, radj=0, rwlk=0, rvote=0, rfrq=0, rsw=0, roct=1,
             rcrcb=0, rovf=0, rcause=0, ren=1, foff=0)


@cocotb.test()
async def test_erx_rlen_edges(dut):
    """RLEN at the edges 6.13.9 lists (draft 0.12, from deposited states,
    OCT = 0, the line idle): part (b) completes the 1,519th octet (LONG 1)
    or the 1,518th (LONG 0) at the edge where the carrier is lost (CAUSE
    1) or where an ERX_CTRL write commits (CAUSE 2, with and without
    FLUSH): part (b) comes first, so the end word counts that octet. A
    frame of 1,518 octets and 3 dribble bits ended by a missing transition
    reads DRIB 3, LONG 0 (dribble bits do not count). A write in Q_E1 or
    Q_E2 of a long frame and in Q_SFD after one keeps RLEN (1519) and the
    end word reads LONG 1. FCSOK is masked where the CRC was not set up."""
    if skip_gl(dut):
        return
    u = await unit(dut)
    smp = [0, 0]
    for L, long_ in ((1518, 1), (1517, 0)):
        # The carrier lost at the edge (RLOW 8, NOCD 0: CR = 0).
        await poke_edge(u, smp, 0, rlen=L, nocd=0, rlow=8, **OCTET)
        assert peek(u, "rlen") == L + 1 and peek(u, "ph") == R.E1
        ew = await end_words(u)
        assert [w & ~0x10 for w in ew] == [ew_of(0, 1, 0, 1, long_)], ew
        for val in (0x5, 0xD):                       # without, with FLUSH
            await poke_edge(u, smp, 0, we=CTRL, val=val, rlen=L, nocd=1,
                            rlow=0, **OCTET)
            assert peek(u, "rlen") == L + 1 and peek(u, "ph") == R.E1
            ew = await end_words(u)
            assert [w & ~0x10 for w in ew] == [ew_of(0, 1, 0, 2, long_)], \
                f"{L} {val:#x}: {ew}"
    # 1518 octets and 3 dribble bits, then a missing transition.
    await poke_edge(u, smp, 0, rlen=1518, nocd=1, rlow=0,
                    **dict(OCTET, rwb=0, rcrcb=1))
    for b in (1, 1):
        await poke_edge(u, smp, 0, rev=1, rbit=b, rpos=0, rpv=0)
    await poke_edge(u, smp, 0, rev=2, rpos=0, rpv=0)
    assert peek(u, "rlen") == 1518 and peek(u, "ph") == R.E1
    assert await end_words(u) == [ew_of(3, 0, 1, 0, 0)]
    # Writes in Q_E1, Q_E2 of a long frame, and in Q_SFD after it.
    for ph in (R.E1, R.E2):
        await poke_edge(u, smp, 0, we=CTRL, val=0x5,
                        **dict(OCTET, ph=ph, rev=0, rwb=0, rlen=1519,
                               rcrcb=1, nocd=1, rlow=0))
        assert peek(u, "rlen") == 1519
        ew = await end_words(u)
        assert ew == [ew_of(0, 0, 1, 0, 1)], f"phase {ph}: {ew}"
    await poke_edge(u, smp, 0, we=CTRL, val=0x5, ph=R.SFD, rhld=0, rev=0,
                    rsfr=0, rlen=1519, nocd=1, rlow=0)
    assert peek(u, "ph") == R.HUNT and peek(u, "rlen") == 1519
    assert await end_words(u) == []


@cocotb.test()
async def test_erx_rlen_random(dut):
    """ERX-15 (proposed, draft 0.12) on 2,000 random part-(b) states:
    RLEN goes to 0 at an edge whose part (b) finds the SFD, to RLEN + 1 at
    one that completes an octet in Q_DATA with RLEN < 1519, and is
    otherwise unchanged; it stays within 0 .. 1519. Q_SFD or Q_DATA, REV
    0, 1 or 2, RWB 0 .. 15, RLEN biased to 1517 .. 1519 and 0, RSFR biased
    so that the bit completes 0xD5; OCT = 0, the line idle."""
    if skip_gl(dut):
        return
    u = await unit(dut)
    rnd = random.Random(1215)
    seen = {}
    for _ in range(2000):
        ph = rnd.choice([R.SFD, R.DATA])
        rev, rbit = rnd.choice([0, 1, 1, 2]), rnd.randrange(2)
        rwb = rnd.choice([rnd.randrange(16), 7, 15])
        rlen = rnd.choice([rnd.randrange(1520), 1517, 1518, 1519, 0])
        rsfr = rnd.choice([rnd.randrange(256), 0xAA, 0xAB])  # 0xD5 <- 1
        await poke_edge(u, [0, 0], 0, ph=ph, rhld=0, rev=rev, rbit=rbit,
                        rwb=rwb, rlen=rlen, rsfr=rsfr, rpos=0, rpv=0,
                        rmc=0, ren=1, nocd=1, rlow=0)
        want = rlen
        if rev == 1 and ph == R.SFD and ((rbit << 7) | (rsfr >> 1)) == 0xD5:
            want, case = 0, "sfd"
        elif rev == 1 and ph == R.DATA and rwb in (7, 15):
            want, case = min(rlen + 1, 1519), "octet"
        else:
            case = "none"
        case += "@1519" if rlen == 1519 else ""
        seen[case] = seen.get(case, 0) + 1
        got = peek(u, "rlen")
        assert got == want, f"ph {ph} rev {rev} rwb {rwb} RLEN {rlen}: {got}"
    dut._log.info(f"RLEN cases: {sorted(seen.items())}")
    assert seen.get("sfd", 0) and seen.get("octet", 0) \
        and seen.get("octet@1519", 0)


# ------------------------------------------- gate 4 survivors (W-194)
class ComposedLine:
    """RXD from a list of (from time, function of t) pieces, the last
    piece whose start is <= t wins; for lines a single R.Line cannot
    give (a pulse during the hold-off, a frame right after a cut)."""

    def __init__(self, pieces):
        self.pieces = sorted(pieces, key=lambda p: p[0])

    def rxd(self, t):
        f = None
        for t0, g in self.pieces:
            if t >= t0:
                f = g
        return f(t) if f else 0


async def reset_pads(u, pad, clock=True):
    """Unit.reset with IN0 held at `pad` through the reset edges and
    returned to 0 just after edge 0 (before the falling edge that edge 1's
    F0 sample comes from)."""
    d = u.dut
    if clock:
        try:
            clk = Clock(d.clk_erx, CLK_PS, unit="ps", impl="py")
        except TypeError:
            clk = Clock(d.clk_erx, CLK_PS, unit="ps")
        cocotb.start_soon(clk.start())
    d.rst_n_erx.value = 0
    d.erx_we.value = 0
    d.erx_val.value = 0
    d.erx_pad.value = pad
    for _ in range(3):
        await RisingEdge(d.clk_erx)
    await Timer(1, unit="ns")
    d.rst_n_erx.value = 1
    d.erx_pad.value = 0
    u.k = 0


def first_seen(c):
    """A line time for a 0 -> 1 step first seen by the samples of cycle c:
    cycle c samples line times 25 (c - 1) - 12.5 (q3, F0) and 25 (c - 1)
    (q7, R0) (6.13.2), so a step 6.25 ns before the first of them."""
    return 25.0 * (c - 1) - 18.75


async def holdoff_case(dut, c_first, pulse=None, pad_reset=0, clock=True):
    """REN | NOCD written at edge 1 (Q_HUNT, RHLD 1 from cycle 1), OCT 0;
    optionally one pulse on IN0 during the hold-off; a 10-octet frame whose
    first crossing is first seen in cycle c_first. Returns the unit."""
    u = Unit(dut)
    await reset_pads(u, pad_reset, clock)
    f = octet_frame(10, seed=c_first)
    frame = R.Line(wire_bits(f), first_seen(c_first) - 50.0, 100.0)
    pieces = [(0.0, frame.rxd)]
    if pulse:
        a, b = pulse
        pieces = [(0.0, lambda t: 0), (a, lambda t: 1), (b, lambda t: 0),
                  (frame.t0, frame.rxd)]
    u.line = ComposedLine(pieces)
    u.line.t_end = frame.t_end
    await u.write(CTRL, 0x5)
    await u.run(int((frame.t_end + 400) / 25) - u.k + 40)
    return u, f


@cocotb.test()
async def test_erx_holdoff_count(dut):
    """6.13.5 (d) rule 2, the hold-off, counted from the edge that enters
    Q_HUNT: REN written at edge 1 enters it with RHLD 1 and RQT 0, the
    samples of cycles 0 and 1 are 0 whatever IN0 did during reset
    (6.13.2), and the cell rules run from the cycle after 16 consecutive
    cycles with no crossing (cycles 1 .. 16). So a frame whose first
    crossing is first seen in cycle 17 is hunted from that crossing and
    delivered, and one first seen in cycle 16 restarts the count, and its
    crossings (every 2 cycles) keep the hold-off on to its end: nothing is
    locked or delivered. After a pulse whose last crossing is seen in cycle
    8, the same holds for cycles 25 and 24. IN0 high through reset changes
    nothing."""
    if skip_gl(dut):
        return
    first = True
    for c, pulse, pad, ok in ((17, None, 1, True), (16, None, 0, False),
                              (25, (105.0, 155.0), 0, True),
                              (24, (105.0, 155.0), 0, False)):
        u, f = await holdoff_case(dut, c, pulse, pad, first)
        first = False
        if ok:
            check_frame(u, f)
        else:
            assert u.words == [], f"cycle {c}: {len(u.words)} words"
            assert not any(s & 0x20 for s in u.stat_log), \
                f"cycle {c}: RLCK during the hold-off"
        await Timer(1, unit="us")


@cocotb.test()
async def test_erx_false_start_holds_off(dut):
    """A false start enters Q_HUNT with the hold-off (6.13.5 "Entering
    Q_HUNT", W-141 SF-2): a preamble cut after the lock (a missing
    transition in Q_SFD) followed within 16 cycles by a whole frame, whose
    crossings never leave 16 quiet cycles, sets FALSC and delivers
    nothing; it is not hunted inside its own crossings."""
    if skip_gl(dut):
        return
    u = await unit(dut)
    cut = R.Line(R.octet_bits(R.PREAMBLE)[:52], 1000.0, 100.0)
    f = octet_frame(10, seed=51)
    frame = R.Line(wire_bits(f), cut.t_end + 300.0 + 100.0, 100.0)
    u.line = ComposedLine([(0.0, cut.rxd), (frame.t0, frame.rxd)])
    await u.write(CTRL, 0x5)
    await u.run(int((frame.t_end + 400) / 25) + 40)
    assert any(s & 0x20 for s in u.stat_log), "no lock"
    assert u.stat() & 0x400, f"FALSC: stat {u.stat():#x}"
    assert u.words == [], f"{len(u.words)} words after a false start"


@cocotb.test()
async def test_erx_carrier_filter_fall(dut):
    """6.13.5 (d) rule 5 and 6.13.4: with NOCD 0, RCR = (RLOW < 8). RXC
    (pin 9) high for a while, then sampled 0 first at rising edge e:
    RXC(e) = 1, RXC(e + 1) = 0 (6.13.2), RLOW is 0 after edge e + 1 and
    reaches 8 at edge e + 9, so RCR reads 1 through cycle e + 8 and 0 from
    cycle e + 9, and stays 0."""
    if skip_gl(dut):
        return
    u = await unit(dut)
    await u.write(CTRL, 0x1)
    e = u.k + 20
    u.rxc = lambda t: 1 if t <= 25.0 * (e - 1) else 0
    fell = None
    for _ in range(40):
        await u.cycle()
        if u.k > 5 and fell is None and not u.stat() & 0x80:
            fell = u.k
    assert fell == e + 9, f"RCR fell in cycle {fell}, want {e + 9}"
    assert not u.stat() & 0x80


@cocotb.test()
async def test_erx_state_rules_w194(dut):
    """Single-edge rules from deposited states (OCT 0 unless said):
    - RFRQ is 0 after rst_n and, in Q_DATA with OCT 0, FOFF 0, a run adds
      its err: from reset a run at position 5 (err +1) leaves RFRQ 1;
    - the hold-off's end (RQT 15, no crossing) sets RHLD 0, RQT 16,
      RNG 0, RWLK 0 (6.13.5 (d) rule 2);
    - a bit that finds the SFD sets RBK 0 before the cycle's samples, so
      a run of the same cycle at OCT 1 leaves RBK 1 (6.13.5 "Applying a
      decision", block detectors);
    - only an ERX_CTRL write touches RFRQ: an edge with no write and any
      value on the write bus leaves it (6.13.4, 6.13.6);
    - RFRQ saturates at +-8191 (6.13.5): 8191 + 1 and -8191 - 1."""
    if skip_gl(dut):
        return
    u = await unit(dut)
    assert peek(u, "rfrq") == 0
    data = dict(ph=R.DATA, rhld=0, rev=0, rpos=4, rpv=0, rmc=0, radj=0,
                rwlk=0, rvote=0, ren=1, nocd=1, foff=0, rlow=0, rwb=0)
    await poke_edge(u, [0, 1], 0, **data)
    assert peek(u, "rfrq") == 1, f"RFRQ {peek(u, 'rfrq')} after err +1"
    for f0, smp, want in ((8191, [0, 1], 8191), (-8191, [1, 1], -8191),
                          (8190, [0, 1], 8191), (-8190, [1, 1], -8191)):
        await poke_edge(u, smp, 0, rfrq=f0, **dict(data, rpos=3 if
                                                     smp == [1, 1] else 4))
        assert peek(u, "rfrq") == want, f"{f0}: RFRQ {peek(u, 'rfrq')}"
    await poke_edge(u, [0, 0], 0, ph=R.HUNT, rhld=1, rqt=15, rng=0, rwlk=0,
                    rpv=0, ren=1, nocd=1, rlow=0)
    got = [peek(u, k) for k in ("rhld", "rqt", "rng", "rwlk")]
    assert got == [0, 16, 0, 0], f"hold-off end: {got}"
    await poke_edge(u, [0, 0, 1, 1, 1, 1, 1, 1], 1, ph=R.SFD, rhld=0, rev=1,
                    rbit=1, rsfr=0xAA, rbk=5, rpos=10, rpv=0, rmc=0, radj=0,
                    rwlk=0, rvote=0, rfrq=0, ren=1, nocd=1, foff=0, rlow=0)
    assert peek(u, "ph") == R.DATA and peek(u, "rbk") == 1, \
        f"SFD with a run: RBK {peek(u, 'rbk')}"
    for val in (0xFFFF, 0x0010, 0x001A):
        await poke_edge(u, [0] * 8, 1, we=0, val=val, ph=R.OFF, rfrq=1234,
                        ren=0, nocd=0, foff=0, rlow=8)
        assert peek(u, "rfrq") == 1234 and u.ctrl() == 0x2


@cocotb.test()
async def test_erx_pop_after_flush(dut):
    """6.13.6: a pop removes the head only if the FIFO is not empty. A
    CSRR ERX_DATA in X cycle x that saw RQN > 0 commits its pop at x + 2;
    a FLUSH committing at x + 1 empties the FIFO first, so the pop finds it
    empty: RQN stays 0, and the next frame is delivered whole."""
    if skip_gl(dut):
        return
    u = await unit(dut)
    u.popping = False
    f1 = octet_frame(10, seed=61)
    await send(u, f1, ctrl=0x5)
    assert u.stat() & 0x7 == 4
    await u.write(CTRL, 0x5 | 0x8)
    await u.cycle(POP, 0)
    assert u.stat() & 0x7 == 0 and not int(dut.erx_nempty.value), \
        f"stat {u.stat():#x}"
    u.popping = True
    u.words = []
    f2 = octet_frame(10, seed=62)
    await send(u, f2, ctrl=0x5, t0=25.0 * u.k + 2000)
    check_frame(u, f2)


VS_TARGETS = (16, 32, 64, 128, 256, 1024, 2048)


def aim_rvote(rnd, s, smp, oct_, foff, cr):
    """Aim RVOTE so that the first vote of the cycle meets a limit of the
    vote (6.13.5: vs = K, -K, K - 1, 2K - 1, 2K, ...), or a neighbouring
    gear's, keeping RVOTE inside ERX-10's bound for the state."""
    probe = dict(s, rvote=0)
    R.VOTES.clear()
    R.cycle_c(probe, smp, oct_, foff, cr)
    if not R.VOTES:
        return
    vs0, k = R.VOTES[0]
    if s["ph"] == R.HUNT:
        bound = R.gear(s["rng"]) - 1
    else:
        bound = (1024 if s["ph"] == R.SFD else 2048) - 1
    tg = [k, k - 1, 2 * k - 1, 2 * k, 2 * k + 1] + list(VS_TARGETS)
    tg = [x for t in tg for x in (t, -t)]
    ok = [t for t in tg if abs(t - vs0) <= bound]
    lim = [t for t in ok if abs(t) in (k, 2 * k - 1, 2 * k, 2 * k + 1)]
    if lim and rnd.randrange(2):
        ok = lim
    if ok:
        s["rvote"] = rnd.choice(ok) - vs0


def corner_samples(rnd, s, oct_):
    """One step at or just after the cell end's index (the repeated
    visits of a +1 step or a walk), else rand_samples."""
    spb = R.consts(oct_)[0]
    n = 8 if oct_ else 2
    ce = spb - 1 - s["rpos"]
    if 0 <= ce < n - 1 and rnd.randrange(2):
        i = rnd.randint(ce + 1, n - 1)
        v0 = rnd.randrange(2)
        s["rpv"] = v0
        return [v0] * i + [1 - v0] * (n - i)
    return rand_samples(rnd, oct_)


def corner_state(rnd, oct_, spb):
    s = rand_state(rnd, oct_)
    if rnd.randrange(2):                         # a cell end in this cycle
        s["rpos"] = spb - 1 - rnd.randrange(8 if oct_ else 2)
        if s["ph"] == R.HUNT and rnd.randrange(2):
            s["rmc"] = 1
            if s["rng"] < R.consts(oct_)[4] or not oct_:
                s["radj"] = rnd.choice([1, 1, 0, -1])
    smp = corner_samples(rnd, s, oct_)
    foff = rnd.randrange(2)
    cr = 1 if s["ph"] != R.HUNT else rnd.choice([1, 1, 0])
    if s["ph"] == R.DATA and rnd.randrange(3) == 0:
        s["rfrq"] = rnd.choice([8191, -8191, 8190, -8190, 8191 - 64,
                                -8191 + 64, 8128, -8128])
    aim_rvote(rnd, s, smp, oct_, foff, cr)
    return s, smp, foff, cr


def directed_votes(oct_):
    """The vote's limits met exactly, by hand: Q_HUNT, RNG 1 (K 16), one
    crossing in the window with no cell end in the cycle, err -2 .. +2,
    and RVOTE 0, +-1, so vs = 16 err + RVOTE is +-K, +-(2K - 1), +-2K,
    +-(2K + 1) and their neighbours. OCT 0: RPOS p, crossing at sample 1,
    position p + 1, err p - 3; OCT 1: RPOS p, crossing at sample 4,
    err p - 12."""
    base = dict(ph=R.HUNT, rhld=0, rev=0, rbit=0, rsfr=0, rpv=0, rva=0,
                rmc=0, rng=1, radj=0, rwlk=0, rfrq=0, rbk=0, rup=0, rdn=0,
                ru0=0, ru1=0, rd0=0, rd1=0, rdo=0, rmn=0, rmx=0)
    out = []
    for err in (-2, -1, 1, 2):
        for rv in (-1, 0, 1):
            if oct_:
                s = dict(base, rpos=12 + err, rvote=rv)
                smp = [0, 0, 0, 0, 1, 1, 1, 1]
            else:
                s = dict(base, rpos=3 + err, rvote=rv)
                smp = [0, 1]
            out.append((s, smp, 0, 1))
    if not oct_:
        # The gear steps (6.13.5: K 16 for r 0, 1; 32 to 7; 64 to 15; 128
        # to 23; 256 from 24): at each r next to a step, err +2 and RVOTE
        # chosen so that vs is this gear's K and the neighbouring gears'.
        for r in (1, 2, 7, 8, 15, 16, 23, 24):
            g = R.gear(r)
            for t in (g, g - 1, -g, 2 * g, g // 2, -(g // 2)):
                for err in (2, -2):
                    rv = t - 16 * err
                    if abs(rv) <= g - 1:
                        out.append((dict(base, rng=r, rpos=3 + err,
                                         rvote=rv), [0, 1], 0, 1))
    # CF-5: with CR 0, a crossing at the last repeated visit of a +1 step
    # (index ce + 1) or just after it.
    spb = R.consts(oct_)[0]
    n = 8 if oct_ else 2
    for ce in range(n - 1):
        for i in range(ce + 1, n):
            s = dict(base, rng=5, rmc=1, radj=1, rpos=spb - 1 - ce, rvote=0)
            out.append((s, [0] * i + [1] * (n - i), 0, 0))
    return out


async def closed_form_corners(dut, oct_, n, seed):
    u = await unit(dut)
    eu = dut.erx_unit
    rnd = random.Random(seed)
    bad = []
    spb = R.consts(oct_)[0]
    hits = {}
    fixed = directed_votes(oct_)
    for it in range(n + len(fixed)):
        if it < len(fixed):
            s, smp, foff, cr = fixed[it]
            s = dict(s)
        else:
            s, smp, foff, cr = corner_state(rnd, oct_, spb)
        for k, w in WIDTH.items():
            _put(getattr(eu, RTL_NAME.get(k, k)), s[k], w)
        eu.oct.value = oct_
        eu.foff.value = foff
        eu.nocd.value = cr
        eu.ren.value = 1
        eu.rlow.value = 8
        q = smp if oct_ else [0, 0, 0, smp[0], 0, 0, 0, smp[1]]
        eu.fc.value = q[3] | (q[2] << 1) | (q[1] << 2) | (q[0] << 3)
        dut.erx_sync_u.ff2.value = q[7] | (q[6] << 2) | (q[5] << 3) \
            | (q[4] << 4)
        R.VOTES.clear()
        ref = R.cycle_c(dict(s), smp, oct_, foff, cr)
        for vs, k in R.VOTES:
            for name, at in (("K", k), ("2K-1", 2 * k - 1), ("2K", 2 * k),
                             ("2K+1", 2 * k + 1)):
                if abs(vs) == at:
                    key = (name, "+" if vs > 0 else "-")
                    hits[key] = hits.get(key, 0) + 1
        await Timer(5, unit="ns")
        await RisingEdge(dut.clk_erx)
        await Timer(1, unit="ns")
        got = {k: _get(getattr(eu, RTL_NAME.get(k, k)), k) for k in FIELDS}
        diff = [k for k in FIELDS if got[k] != ref[k]]
        if diff:
            bad.append(it)
            if len(bad) <= 5:
                dut._log.error(f"#{it} differs in {diff}: state {s} "
                               f"samples {smp} foff {foff} cr {cr} "
                               f"rtl/text {[(k, got[k], ref[k]) for k in diff]}")
    dut._log.info(f"vote limits met at OCT = {oct_}: {sorted(hits.items())}")
    assert not bad, f"{len(bad)} of {n} corner states differ"
    for name in ("K", "2K-1", "2K", "2K+1"):
        for sg in "+-":
            assert hits.get((name, sg), 0) > 0, (name, sg)


@cocotb.test()
async def test_erx_closed_form_corners(dut):
    """ERX-12 on corner states: RVOTE aimed so that the cycle's first
    vote lands on the limits of 6.13.5's vote (vs = +-K, +-(K - 1),
    +-(2K - 1), +-2K, +-(2K + 1)) and on the hunt's gear steps, RFRQ at
    and next to +-8191 in Q_DATA, cell ends in the cycle with RADJ +1 and
    a crossing at or after the repeated visits (with CR 0 as well), both
    modes; the RTL's cycle against erx_ref.step()."""
    if skip_gl(dut):
        return
    await closed_form_corners(dut, 1, 5000, seed=1941)
    await closed_form_corners(dut, 0, 5000, seed=1940)


# ===================================================================== chip
from spi_host import (                                        # noqa: E402
    LoomHost, asm, run_snippet, SP_CTRL, CTRL_CAPS, CTRL_VERSION,
    CSR_INGRP, CLK_NS)

ERX_CTRL, ERX_STAT, ERX_DATA = 0x1B, 0x1C, 0x1D


async def chip_line(host, line, cycles):
    """Drive IN0 (ui_in[0]) from `line` for `cycles` chip clocks, the line
    model's time counted as 25 ns a clock (40 MHz) whatever the chip
    clock, the pad changing at quarter points."""
    dut = host.dut
    for k in range(cycles):
        await RisingEdge(dut.clk)
        await Timer(CLK_NS * 250, unit="ps")
        host.set_in(8, line.rxd(25.0 * k + 12.5))
        await Timer(CLK_NS * 500, unit="ps")
        host.set_in(8, line.rxd(25.0 * k + 25.0))


@cocotb.test()
async def test_erx_chip_ids_csrs_and_a_frame(dut):
    """On the chip: CAPS 0x9EBA and VERSION 6 (6.13.9); through firmware
    ERX_CTRL, ERX_STAT and ERX_DATA read 0 after reset and ERX_CTRL takes
    {FOFF, NOCD, OCT, REN}; a 6-octet frame (3 words) sent on IN0 after
    a thread writes REN | NOCD, then a thread reads IN over pin 15 (RRDY,
    1), pops the 3 words and the end word with CSRR ERX_DATA, then IN
    over 15 and 22 read 0 and ERX_STAT reads only RCR (NOCD = 1)."""
    host = LoomHost(dut)
    await host.start()
    assert await host.read1(SP_CTRL, CTRL_CAPS) == 0x9EBA
    assert await host.read1(SP_CTRL, CTRL_VERSION) == 6
    prog = [asm("CSRR", rd=1, csr=ERX_CTRL), asm("CSRR", rd=2, csr=ERX_STAT),
            asm("CSRR", rd=3, csr=ERX_DATA), asm("CSRW", csr=ERX_CTRL, ra=4),
            asm("CSRR", rd=5, csr=ERX_CTRL), asm("CSRW", csr=ERX_CTRL, ra=6),
            asm("CSRR", rd=7, csr=ERX_CTRL)]
    await run_snippet(host, prog, regs={4: 0xFFFF, 6: 0x0005})
    got = [await host.read_reg(0, n) for n in (1, 2, 3, 5, 7)]
    assert got == [0, 0, 0, 0x17, 0x05], [hex(g) for g in got]
    f = R.with_fcs([0xA5, 0x3C])
    line = R.Line(wire_bits(f), 25.0 * 40, 100.0)
    await chip_line(host, line, int(line.t_end / 25) + 60)
    prog = [asm("IN", rd=6)] + [asm("CSRR", rd=n, csr=ERX_DATA)
                                for n in (1, 2, 3, 4)] \
        + [asm("CSRR", rd=5, csr=ERX_STAT)]
    await run_snippet(host, prog, csrs={CSR_INGRP: (1 << 5) | 15})
    got = [await host.read_reg(0, n) for n in range(1, 7)]
    want = R.words_of(f) + [R.end_word(48, 1), 0x0080, 1]   # RCR: NOCD
    assert got == want, f"{[hex(g) for g in got]} want {[hex(w) for w in want]}"
    prog = [asm("IN", rd=1)]
    await run_snippet(host, prog, csrs={CSR_INGRP: (8 << 5) | 15})
    assert await host.read_reg(0, 1) == 0


async def chip_line_taps(host, line, cycles):
    """chip_line for OCT = 1: IN0 (ui_in[0]) carries RXD and IN2, IN3, IN4
    (ui_in[2], ui_in[3], ui_in[7]) RXD delayed by d1, d2, d3 (6.13.1),
    each set at the quarter point before the edge that samples it."""
    dut = host.dut

    def put(t):
        host.set_in(8, line.rxd(t))
        for pin, d in zip((10, 11, 12), D_TAPS):
            host.set_in(pin, line.rxd(t - d))

    for k in range(cycles):
        await RisingEdge(dut.clk)
        await Timer(CLK_NS * 250, unit="ps")
        put(25.0 * k + 12.5)
        await Timer(CLK_NS * 500, unit="ps")
        put(25.0 * k + 25.0)


@cocotb.test()
async def test_erx_chip_stat_write_and_pins_w197(dut):
    """The W-stage ERX_STAT write and pins 15, 22, 23 on the chip (6.13.4,
    6.13.6, 6.13.9). A 10-octet frame (7 words) with no reader overflows
    the FIFO: 3 data words and the end word stay, OVFL (bit 8) is set.
    CSRW 0xFFFF to ERX_DATA (read-only) and to INGRP leave ERX_STAT alone;
    IN over pins 15..23 reads RRDY only (22 REND 0, 23 reserved 0). After
    3 pops REND is at the head: pin 22 reads 1, pin 15 0. CSRW ERX_STAT
    0x0700 clears OVFL and keeps the rest; the last pop is the end word
    with WLOST, after which pins 15..23 read 0."""
    host = LoomHost(dut)
    await host.start()
    await run_snippet(host, [asm("CSRW", csr=ERX_CTRL, ra=1)],
                      regs={1: 0x0005})                    # REN | NOCD
    f = octet_frame(10, seed=197)
    line = R.Line(wire_bits(f), 25.0 * 40, 100.0)
    await chip_line(host, line, int(line.t_end / 25) + 60)
    grp = (9 << 5) | 15
    prog = [asm("CSRW", csr=ERX_DATA, ra=7), asm("CSRR", rd=1, csr=ERX_STAT),
            asm("CSRW", csr=CSR_INGRP, ra=7), asm("CSRW", csr=CSR_INGRP, ra=6),
            asm("IN", rd=2)] \
        + [asm("CSRR", rd=n, csr=ERX_DATA) for n in (3, 4, 5)] \
        + [asm("IN", rd=6), asm("CSRR", rd=7, csr=ERX_STAT)]
    await run_snippet(host, prog, regs={6: grp, 7: 0xFFFF})
    got = [await host.read_reg(0, n) for n in range(1, 8)]
    want = [0x0100 | 0x0080 | 0x0008 | 4, 0x001] + R.words_of(f)[:3] \
        + [0x080, 0x0100 | 0x0080 | 0x0010 | 1]
    assert got == want, f"{[hex(g) for g in got]} want {[hex(w) for w in want]}"
    prog = [asm("CSRW", csr=ERX_STAT, ra=1), asm("CSRR", rd=2, csr=ERX_STAT),
            asm("CSRR", rd=3, csr=ERX_DATA), asm("IN", rd=4),
            asm("CSRR", rd=5, csr=ERX_STAT)]
    await run_snippet(host, prog, regs={1: 0x0700}, csrs={CSR_INGRP: grp})
    got = [await host.read_reg(0, n) for n in range(2, 6)]
    want = [0x0080 | 0x0010 | 1, R.end_word(8 * len(f), 1, wlost=1), 0, 0x0080]
    assert got == want, f"{[hex(g) for g in got]} want {[hex(w) for w in want]}"


@cocotb.test()
async def test_erx_chip_oct1_pads_w197(dut):
    """OCT = 1 on the chip (6.13.1, 6.13.2): loom_top feeds the receiver
    ui_in[0], [2], [3], [7] (IN0, IN2..IN4) for its falling-edge samples
    and PIN_IN[12:8] for the rising ones. A 6-octet frame with RXD on IN0
    and its d1, d2, d3 delays on IN2, IN3, IN4, REN | NOCD | OCT: the
    reader pops the 3 words and the end word, then ERX_STAT is RCR only."""
    host = LoomHost(dut)
    await host.start()
    await run_snippet(host, [asm("CSRW", csr=ERX_CTRL, ra=1),
                             asm("CSRR", rd=2, csr=ERX_CTRL)],
                      regs={1: 0x0007})                    # REN|OCT|NOCD
    assert await host.read_reg(0, 2) == 0x07
    f = R.with_fcs([0x5A, 0xC3])
    line = R.Line(wire_bits(f), 25.0 * 40, 100.0)
    await chip_line_taps(host, line, int(line.t_end / 25) + 60)
    prog = [asm("CSRR", rd=n, csr=ERX_DATA) for n in (1, 2, 3, 4)] \
        + [asm("CSRR", rd=5, csr=ERX_STAT)]
    await run_snippet(host, prog)
    got = [await host.read_reg(0, n) for n in range(1, 6)]
    want = R.words_of(f) + [R.end_word(48, 1), 0x0080]
    assert got == want, f"{[hex(g) for g in got]} want {[hex(w) for w in want]}"


@cocotb.test()
async def test_erx_chip_falling_samples_w197(dut):
    """The receiver's falling-edge pads on the chip (6.13.2): in cycle k
    the samples q0..q3 are F7, F3, F2, F0 (k - 1), the falling-edge values
    of ui_in[7], [3], [2], [0] (IN4, IN3, IN2, IN0). Each of the four pads
    gets its own random bit every cycle, set a quarter cycle before the
    falling edge; the sampler's FC register (q3..q0 = FC[0..3]) must show
    each cycle's four bits in that order at one fixed latency. RTL only
    (the register is read by name)."""
    if gl(dut):
        dut._log.info("reads u_erx.fc by name; RTL only")
        return
    host = LoomHost(dut)
    await host.start()
    fc = dut.user_project.u_loom.u_erx.fc
    rnd = random.Random(1970)
    pins = (8, 10, 11, 12)                         # IN0, IN2, IN3, IN4
    sent, seen = [], []
    for _ in range(200):
        await RisingEdge(dut.clk)
        await Timer(CLK_NS * 250, unit="ps")
        bits = [rnd.randrange(2) for _ in pins]
        for p, b in zip(pins, bits):
            host.set_in(p, b)
        # FC[0] = F0 (IN0), FC[1] = F2, FC[2] = F3, FC[3] = F7 (IN4)
        sent.append(bits[0] | bits[1] << 1 | bits[2] << 2 | bits[3] << 3)
        seen.append(int(fc.value))
    # Let time advance past the last pad write: a test that ends in the
    # time step of its last write makes vvp segfault at $finish
    # (rtl_bench.run_body), which loses results.xml.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    lat = [d for d in range(1, 5)
           if seen[d + 8:] == sent[8:len(sent) - d]]
    assert lat, f"FC never follows the pads: sent {sent[8:24]} seen {seen[8:24]}"
