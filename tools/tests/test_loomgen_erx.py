"""The receive-line source of the co-simulation (tools/loomgen/erxgen.py,
D-037 gate 3), checked against IEEE 802.3 rather than against the receiver:
the CRC (clause 3.2.9), bit order (3.3, 7.2.3), Manchester levels (7.3.1.1),
TP_IDL (14.3.1.2.1), link pulse timing (14.2.1.1, 28.2.1.1), the jitter
limits of SEMANTICS 6.13.7, the sampler's view (6.13.2) and the programs'
ownership rule (6.13.8)."""

import random

import pytest

from tools.loomgen import generate
from tools.loomgen import erxgen as g
from tools.loomisa import load as load_isa

ISA = load_isa()


def test_crc32_check_value_and_residue():
    # The CRC-32 of 802.3 on "123456789" is 0xCBF43926; its FCS is sent as
    # the complemented register x^31 first, which puts that value on the wire
    # least significant octet first.
    data = list(b"123456789")
    assert g.fcs_octets(data) == [0x26, 0x39, 0xF4, 0xCB]
    # A frame followed by its FCS leaves the register at the 802.3 residue.
    rng = random.Random(1)
    for n in (1, 14, 46, 60, 1500):
        octets = [rng.randrange(256) for _ in range(n)]
        bits = g.octet_bits(octets) + g.fcs_bits(octets)
        assert g.crc32_bits(bits) == 0xC704DD7B


def test_bit_order_preamble_and_sfd():
    bits = g.frame_bits([0x01, 0x80], fcs="none")
    assert bits[:56] == [1, 0] * 28                  # 7 x 0x55, LSB first
    assert bits[56:64] == [1, 0, 1, 0, 1, 0, 1, 1]   # 0xD5, LSB first
    assert bits[64:72] == [1, 0, 0, 0, 0, 0, 0, 0]   # 0x01, LSB first
    assert bits[72:80] == [0, 0, 0, 0, 0, 0, 0, 1]   # 0x80
    short = g.frame_bits([0x01], fcs="none", lost=g.MAX_LOST_BITS)
    assert len(short) == 40 + 8 + 8
    assert short[:40] == [1, 0] * 20
    assert len(g.frame_bits([1, 2, 3], fcs="good")) == 64 + 24 + 32
    bad = g.frame_bits([1, 2, 3], fcs="bad", rng=random.Random(3))
    assert bad != g.frame_bits([1, 2, 3], fcs="good")
    assert len(g.frame_bits([1, 2, 3], dribble=5, rng=random.Random(4))) == 64 + 24 + 32 + 5
    assert len(g.frame_bits([1, 2, 3], cut=11)) == 64 + 11


def _one_frame(sender, bits, seed=0):
    b = g.LineBuilder(random.Random(seed), t0=1000.0, idle_level=0)
    ev = b.frame(sender, bits, {}, 64)
    return b, ev


def test_manchester_levels_without_jitter():
    rng = random.Random(5)
    data = [rng.randrange(2) for _ in range(200)]
    bits = [1, 0] * 28 + [1, 0, 1, 0, 1, 0, 1, 1] + data
    b, ev = _one_frame(g.Sender(0.0, "uni", 0.0, notch=0.0), bits)
    for j, bit in enumerate(bits):
        t = ev["t0"] + j * g.BT_NS
        assert b.rxd.at(t + 25.0) == 1 - bit, j      # first half: complement
        assert b.rxd.at(t + 75.0) == bit, j          # second half: the bit
    # TP_IDL: positive for at least 250 ns after the last cell, no crossing.
    assert all(b.rxd.at(ev["t_last"] + dt) == 1 for dt in (60.0, 150.0, 249.0))


@pytest.mark.parametrize("shape", g.SHAPES)
def test_jitter_within_the_6_13_7_limits(shape):
    j = 13.5 if shape != "dtw" else 6.0
    d = 0.0 if shape != "dtw" else 3.0
    rng = random.Random(7)
    bits = [1, 0] * 28 + [1, 0, 1, 0, 1, 0, 1, 1] + [rng.randrange(2) for _ in range(300)]
    s = g.Sender(0.0, shape, j, d, notch=0.0)
    b, ev = _one_frame(s, bits, seed=8)
    half = g.BT_NS / 2
    shifts = []
    for t, level in b.rxd.edges()[:-1]:              # the last is TP_IDL's rise
        n = round((t - ev["t0"]) / half)
        dt = t - ev["t0"] - n * half
        assert abs(dt) <= j + abs(d) + 1e-9
        shifts.append((dt, level))
    if shape == "two":
        assert all(abs(abs(dt) - j) < 1e-9 for dt, _ in shifts)
    if shape == "dcd":
        assert all(abs(dt - (j if lv else -j)) < 1e-9 for dt, lv in shifts)
    if shape == "uni":
        assert max(abs(dt) for dt, _ in shifts) > j / 2


def test_rate_offset_scales_the_bit_time():
    s = g.Sender(200.0, "uni", 0.0, notch=0.0)
    assert abs(s.bt - g.BT_NS / 1.0002) < 1e-9
    bits = [1, 0] * 100
    b, ev = _one_frame(s, bits)
    assert abs(ev["t_last"] - ev["t0"] - 200 * s.bt) < 1e-6


def test_link_pulse_and_flp_timing():
    # 14.2.1.1 and 28.2.1.1, standard values (the co-simulation compresses
    # only the gaps between them).
    assert g.NLP_INTERVAL_NS == (8.0e6, 24.0e6)
    assert g.FLP_CLOCK_NS[0] <= 125.0e3 <= g.FLP_CLOCK_NS[1]
    assert g.FLP_DATA_NS[0] <= 62.5e3 <= g.FLP_DATA_NS[1]
    b = g.LineBuilder(random.Random(2), t0=0.0, idle_level=0)
    b.flp_burst(125.0e3, 62.5e3, 17, bits=[1] * 16)
    starts = [a for a, _ in b.carrier]               # RXC opens 2..8 ns in
    assert len(starts) == 17 + 17
    assert all(abs(starts[2 * i] - 125.0e3 * i - 5.0) <= 3.0 for i in range(17))
    assert all(abs(starts[2 * i + 1] - 125.0e3 * i - 62.5e3 - 5.0) <= 3.0
               for i in range(17))
    rxc = b.rxc()
    for t in starts:                                 # RXC sees each pulse
        assert rxc.at(t + 1.0) == 1 and b.rxd.at(t + 1.0) == 1
    for (a, z) in b.carrier:                         # 60 .. 200 ns pulses
        assert 30.0 <= z - a <= 200.0


def test_line_plan_samples_as_6_13_2_says():
    lp = g.LinePlan(11, 20000)
    c = lp.corner
    assert 0.45 <= c.duty <= 0.55
    for tap, nominal in zip(c.taps, (3.125, 6.25, 9.375)):
        assert abs(tap - nominal) <= 1.0
    assert c.taps[2] < min(c.duty, 1 - c.duty) * g.CLK_NS     # 6.13.1's order
    for k in range(0, 20000, 13):
        tr = (k + 1) * g.CLK_NS + c.phase
        tf = tr - c.t_lo
        r, f = lp.rise(k), lp.fall(k)
        for bit, d in ((g.UI_RXD, 0.0), (g.UI_RXD1, c.taps[0]),
                       (g.UI_RXD2, c.taps[1]), (g.UI_RXD3, c.taps[2])):
            assert (r >> bit) & 1 == lp.rxd.at(tr - d)
            assert (f >> bit) & 1 == lp.rxd.at(tf - d)
        assert (r >> g.UI_RXC) & 1 == lp.rxc_wave.at(tr)
        if k:
            assert (f >> g.UI_RXC) & 1 == (lp.rise(k - 1) >> g.UI_RXC) & 1
        assert not (r | f) & ~g.LINE_BITS & 0xFF
    frames = [e for e in lp.events if e["kind"] == "frame"]
    assert len(frames) >= 3


def test_line_plan_is_deterministic_and_round_trips():
    a, b = g.LinePlan(5, 15000), g.LinePlan(5, 15000)
    assert [a.rise(k) for k in range(15000)] == [b.rise(k) for k in range(15000)]
    c = g.LinePlan.from_obj(a.to_obj())
    assert [a.fall(k) for k in range(0, 15000, 3)] == [c.fall(k) for k in range(0, 15000, 3)]
    assert g.LinePlan(6, 15000).summary() != a.summary()


FEATS = ("BE", "ERX", "ETX", "FIFO", "SETPD")


def _erx_users(prog):
    names = {ISA.csr_by_name[n]: n for n in ("ERX_CTRL", "ERX_STAT", "ERX_DATA")}
    users = {}
    for t in prog.running():
        lo, hi = prog.region(t)
        for addr in range(lo, hi):
            d = ISA.decode(prog.image.get(addr, 0))
            if d and d[0].name in ("CSRR", "CSRW") and d[1]["csr"] in names:
                kind = "w" if d[0].name == "CSRW" or names[d[1]["csr"]] == "ERX_DATA" else "r"
                users.setdefault(t, set()).add(kind)
    return users


@pytest.mark.parametrize("seed", range(1, 9))
def test_one_owner_and_the_line_on_in0_to_in4(seed):
    prog = generate(seed=seed, threads=4 if seed % 3 else 2, imem_words=512,
                    profile=("m2", "mixed", "pins", "timing")[seed % 4],
                    cycles=8000, features=FEATS)
    assert prog.stimulus.line is not None
    assert {8, 9, 10, 11, 12} <= prog.stimulus.toggling
    assert not [w for w in prog.stimulus.waves if 8 <= w.index <= 12]
    writers = [t for t, kinds in _erx_users(prog).items() if "w" in kinds]
    assert len(writers) == 1                         # 6.13.8: one owner
    again = type(prog).from_obj(prog.to_obj())
    for k in range(0, 8000, 17):
        assert again.stimulus.at(k) == prog.stimulus.at(k)
        assert again.stimulus.fall_at(k) == prog.stimulus.fall_at(k)
    assert prog.stimulus.fall_at(0) == 0


def test_without_the_line_nothing_changes():
    old = generate(seed=3, threads=4, imem_words=512, cycles=4000, features=FEATS,
                   erx_line=False)
    assert old.stimulus.line is None and "line" not in old.stimulus.to_obj()
    assert _erx_users(old) == {}
    plain = generate(seed=3, threads=4, imem_words=512, cycles=4000,
                     features=("BE", "ETX", "FIFO", "SETPD"))
    assert plain.stimulus.line is None
    # Without a line the falling-edge value is the value the pads already held.
    for k in range(1, 4000, 7):
        assert plain.stimulus.fall_at(k) == plain.stimulus.at(k - 1)[0]


@pytest.mark.parametrize("oct_mode", (0, 1))
def test_senders_stay_within_the_6_13_7_limits_of_their_mode(oct_mode):
    rng = random.Random(21)
    sender = None
    for _ in range(3000):
        sender = g.random_sender(rng, sender, oct_mode)
        lim = g.J_LIMITS[oct_mode][sender.shape]
        if oct_mode and sender.shape in ("uni", "two", "dcd"):
            lim = max(lim, g.J_MAX_NS)
        assert sender.j + abs(sender.d) <= lim + 1e-9, sender.describe()
        assert abs(sender.ppm) <= 500.0
    assert g.J_LIMITS[0]["uni"] == 6.5 and g.J_LIMITS[1]["pat+"] <= 9.8


def test_long_frames_are_scheduled_in_long_runs():
    kinds = set()
    for seed in range(4):
        lp = g.LinePlan(seed, 130000)
        longs = [e for e in lp.events if e["kind"] == "frame" and e["long"]]
        assert longs, seed
        for e in longs:
            kinds.add(e["long"])
            n = e["octets"] + 4
            assert n == g.LONG_OCTETS[e["long"]] or (e["long"] == "2000+" and 2000 <= n <= 2104)
            assert e["c1"] < 130000
    assert kinds == set(g.LONG_KINDS)
    assert not [e for e in g.LinePlan(1, 40000).events if e.get("long")]


def test_the_owner_enables_the_lines_mode():
    for seed in range(1, 7):
        prog = generate(seed=seed, threads=4, imem_words=512, cycles=8000, features=FEATS)
        oct_mode = prog.stimulus.line.oct
        owner = [t for t, k in _erx_users(prog).items() if "w" in k][0]
        lo, _ = prog.region(owner)
        words = [prog.image[a] for a in range(lo, lo + 40)]
        dec = [ISA.decode(w) for w in words]
        first = next(i for i, d in enumerate(dec) if d and d[0].name == "CSRW"
                     and d[1]["csr"] == ISA.csr_by_name["ERX_CTRL"])
        ldi = dec[first - 1] if dec[first - 1][0].name == "LDI" else dec[first - 2]
        assert (ldi[1]["imm"] >> 1) & 1 == oct_mode
        assert ldi[1]["imm"] & 1 == 1


class _Stub:
    """Just enough of the generator's thread builder for erxgen's blocks."""

    def __init__(self, seed, disrupt):
        self.rng, self.csr = random.Random(seed), ISA.csr_by_name
        self.erx_oct, self.erx_disrupt = 1, disrupt

    def enc(self, name, **ops):
        return (name, ops)

    def load_scratch(self, value):
        return [("LDI", {"imm": value & 0xFF})] + ([("LDIH", {})] if value > 0xFF else [])

    def reg(self):
        return self.rng.randrange(1, 7)


def _unguarded_ctrl_blocks(disrupt, n=4000):
    b, ctrl, count = _Stub(9, disrupt), ISA.csr_by_name["ERX_CTRL"], 0
    for _ in range(n):
        words = g.owner_block(b)
        guarded = any(w[0] in ("JP", "WAITP") and w[1].get("pin") == 22 for w in words)
        count += any(w[0] == "CSRW" and w[1]["csr"] == ctrl for w in words) and not guarded
    return count / n


def test_disrupt_seeds_write_erx_ctrl_unguarded():
    # seed % 4 == 3 is a disrupt seed; its owner writes ERX_CTRL unguarded
    # about one block in 8; other seeds one block in 300 or so.
    assert 0.10 <= _unguarded_ctrl_blocks(True) <= 0.16
    assert _unguarded_ctrl_blocks(False) <= 0.01
    for seed in (3, 7):
        prog = generate(seed=seed, threads=4, imem_words=512, cycles=4000, features=FEATS)
        assert prog.stimulus.line is not None
