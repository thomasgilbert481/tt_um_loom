# SPDX-License-Identifier: Apache-2.0
"""Reference helpers for test_erx.py (docs/SEMANTICS.md 6.13, D-037).

Written from IEEE 802.3 and from the text of SEMANTICS 6.13.5, not from the
golden model or any other agent's code (METH-1):

- the frame on the wire (802.3 3.2, 7.3.1.1): preamble of 0x55 octets and
  the SFD 0xD5, every octet least significant bit first, the FCS the CRC-32
  of the frame (zlib.crc32) sent low octet first; Manchester coding with
  the bit's value in the cell's second half (a 1 is low then high);
- a line model: one function of time for RXD, with a cell length and a
  phase, and the drive values of the five pads at quarter-cycle points
  (6.13.10), with the board's delays d1, d2, d3 for OCT = 1;
- `StepRef`: a literal transcription of 6.13.5 part (c), `step(v)` applied
  sample by sample, for the random-state test of the closed form (ERX-12).
"""

import zlib

PREAMBLE = [0x55] * 7 + [0xD5]
CRC_RES = 0xC704DD7B


def fcs(octets):
    c = zlib.crc32(bytes(octets)) & 0xFFFFFFFF
    return [(c >> (8 * k)) & 0xFF for k in range(4)]


def with_fcs(octets):
    return list(octets) + fcs(octets)


def octet_bits(octets):
    """Line order: each octet least significant bit first (802.3 3.3)."""
    return [(o >> k) & 1 for o in octets for k in range(8)]


def words_of(octets):
    """What the FIFO delivers: two octets a word, the first in bits 7:0;
    an odd last octet alone in bits 7:0 (6.13.6)."""
    w = []
    for k in range(0, len(octets), 2):
        lo = octets[k]
        hi = octets[k + 1] if k + 1 < len(octets) else 0
        w.append(lo | (hi << 8))
    return w


def end_word(nbits, fcsok, wlost=0, cause=0):
    """EW of 6.13.6 for a frame of nbits data bits (after the SFD). Bit 8
    LONG (draft 0.12): more than 1518 whole octets after the SFD (802.3's
    largest basic frame is 1518 octets); dribble bits do not count."""
    rwb = nbits % 16
    long_ = 1 if nbits // 8 > 1518 else 0
    return (rwb % 8) | ((1 if rwb >= 8 else 0) << 3) | (fcsok << 4) \
        | (wlost << 5) | (cause << 6) | (long_ << 8)


class Line:
    """RXD as a function of time (ns). Bits are Manchester cells of length
    tb starting at t0: first half ~b, second half b (802.3 7.3.1.1). Before
    t0 the line idles at `idle`; after the last cell it holds 1 for `tidl`
    ns (TP_IDL's start) and then idles at 0. `flips` is a list of extra
    (time, level) steps applied afterwards, for tests that cut a frame."""

    def __init__(self, bits, t0, tb=100.0, idle=0, tidl=300.0):
        self.bits = bits
        self.t0 = t0
        self.tb = tb
        self.idle = idle
        self.tidl = tidl
        self.t_end = t0 + len(bits) * tb

    def rxd(self, t):
        if t < self.t0:
            return self.idle
        if t >= self.t_end:
            return 1 if t < self.t_end + self.tidl else 0
        k = int((t - self.t0) // self.tb)
        frac = (t - self.t0) - k * self.tb
        b = self.bits[k]
        return b if frac >= self.tb / 2 else 1 - b

    def carrier(self, t):
        """An ideal squelch: signal on the pair from t0 to the end of
        TP_IDL's high part."""
        return 1 if self.t0 <= t < self.t_end + self.tidl else 0


# ---------------------------------------------------------------- step(v)
OFF, HUNT, SFD, DATA, E1, E2 = 0, 1, 2, 3, 4, 5

# Counts of the draft 0.12 cases step() met (coverage for ERX-12's log):
# ("lock", OCT, sign of RFRQ, RFRQ odd) and ("sfd_end", hit, |t| > 6).
EVENTS = {}


def consts(oct_):
    """6.13.3's table: SPB, PM, PA, PB, NREC, NWALK."""
    return (32, 16, 8, 23, 9, 33) if oct_ else (8, 4, 2, 5, 41, 41)


def sat(x, lim=8191):
    return max(-lim, min(lim, x))


def sgn(x):
    return (x > 0) - (x < 0)


# Every vote step() takes, as (vs, K), for the corner test of ERX-12 that
# aims RVOTE at the vote's limits (test_erx.closed_form_corners).
VOTES = []


def vote(s, vs, k):
    """The three cases of 6.13.5's vote."""
    VOTES.append((vs, k))
    if vs >= k:
        s["radj"] = 1
        s["rvote"] = min(vs - k, k - 1)
    elif vs <= -k:
        s["radj"] = -1
        s["rvote"] = max(vs + k, 1 - k)
    else:
        s["rvote"] = vs


def fvote(rfrq, ph):
    """f: RFRQ / 2^S rounded to nearest, halves up; S 9 in Q_SFD, 8 in
    Q_DATA; 0 in Q_HUNT."""
    if ph == HUNT:
        return 0
    sh = 9 if ph == SFD else 8
    return (rfrq + (1 << (sh - 1))) >> sh


def gear(r):
    return 16 if r <= 1 else 32 if r <= 7 else 64 if r <= 15 else \
        128 if r <= 23 else 256


def detector(s, err, r, v, oct_, foff):
    """The phase detector of 6.13.5 rule 2: midrange lock, block detector
    or proportional vote."""
    spb, pm, pa, pb, nrec, nwalk = consts(oct_)
    ph = s["ph"]
    if ph == HUNT and r >= nrec:                        # midrange lock
        if r == nrec:
            s["rmn"] = s["rmx"] = err
        elif r < nwalk:
            s["rmn"] = min(s["rmn"], err)
            s["rmx"] = max(s["rmx"], err)
        if nrec <= r < nwalk:
            up = v
            key = ("ru0", "ru1") if up else ("rd0", "rd1")
            flag = s["rup"] if up else s["rdn"]
            if r == nrec:
                s["rup"], s["rdn"] = up, 1 - up
                s[key[0]] = s[key[1]] = err
            else:
                s["rup"] |= up
                s["rdn"] |= 1 - up
                if not flag:
                    s[key[0]] = s[key[1]] = err
                else:
                    s[key[0]] = min(s[key[0]], err)
                    s[key[1]] = max(s[key[1]], err)
        if r == nwalk - 1:
            t = s["rmn"] + s["rmx"]
            s["rwlk"] = (t + 1) >> 1 if t >= 0 else -((1 - t) >> 1)
        return
    if oct_ and ph in (SFD, DATA):                      # block detectors
        B = 8 if ph == SFD else 16
        F = s["rfrq"]
        up = v
        if ph == DATA:
            key = ("ru0", "ru1") if up else ("rd0", "rd1")
            flag = s["rup"] if up else s["rdn"]
            if s["rbk"] == 0 or not flag:
                s[key[0]] = s[key[1]] = err
            else:
                s[key[0]] = min(s[key[0]], err)
                s[key[1]] = max(s[key[1]], err)
        if s["rbk"] == 0:
            s["rmn"] = s["rmx"] = err
            if ph == DATA:
                s["rup"], s["rdn"] = up, 1 - up
        else:
            s["rmn"] = min(s["rmn"], err)
            s["rmx"] = max(s["rmx"], err)
            if ph == DATA:
                s["rup"] |= up
                s["rdn"] |= 1 - up
        s["rbk"] = (s["rbk"] + 1) % B
        d, hit = 0, False
        if s["rbk"] == 0:
            t = s["rmn"] + s["rmx"]
            ok = True
            if ph == DATA:
                tU = s["ru0"] + s["ru1"]
                tD = s["rd0"] + s["rd1"]
                if s["rup"] and s["rdn"]:
                    s["rdo"] += (8 * (tU - tD) - s["rdo"] + 8) >> 4
                else:
                    dc = (s["rdo"] + 8) >> 4
                    t = t - dc if s["rup"] else t + dc
                d = 256 * t
                if not foff:
                    s["rfrq"] = sat(F + 64 * t)
            else:
                ok = abs(t) <= 6
                d = 256 * t if ok else 0
            # Draft 0.12: the hit in both phases and whatever |t| (the
            # clip zeroes a Q_SFD block's d only; W-183 `sfdnc`).
            hit = ((t > 0 and s["rmx"] == pb - pm)
                   or (t < 0 and s["rmn"] == pa + 1 - pm))
            if ph == SFD:
                EVENTS[("sfd_end", hit, abs(t) > 6)] = \
                    EVENTS.get(("sfd_end", hit, abs(t) > 6), 0) + 1
            if hit:
                s["radj"] = sgn(t)
                s["rvote"] = 0
        if not hit:
            k = 1024 if ph == SFD else 2048
            vote(s, s["rvote"] + d + fvote(F, ph), k)
        return
    if ph == HUNT:                                      # proportional
        k = gear(r)
    else:
        k = 1024 if ph == SFD else 2048
    vote(s, s["rvote"] + 16 * err + fvote(s["rfrq"], ph), k)
    if ph == DATA and not oct_ and not foff:
        s["rfrq"] = sat(s["rfrq"] + err)


def step(s, v, oct_, foff, cr, ran):
    """6.13.5 part (c) for one sample v. `ran` is the cycle-local fact
    "a detector run happened earlier in this cycle"; returns it updated."""
    spb, pm, pa, pb, nrec, nwalk = consts(oct_)
    cross = v != s["rpv"]
    ph = s["ph"]
    if ph in (OFF, E1, E2) or (ph == HUNT and s["rhld"]):
        s["rpv"] = v
        return ran
    p = s["rpos"]
    if p == pa:                                                   # rule 1
        s["rva"] = v
    win = (1 <= p <= spb - 1) if ph == HUNT else (pa + 1 <= p <= pb)
    mid = False
    if cross and win and s["rmc"] == 0 and \
            (ph != HUNT or (cr and not ran)):                     # rule 2
        mid = True
        s["rmc"] = 1
        detector(s, p - pm, s["rng"], v, oct_, foff)
        ran = True
    if ph == HUNT and cross:                                      # rule 3
        if not cr:
            s["rng"] = 0
            s["rwlk"] = 0
        elif s["rng"] == 0 or not mid:
            s.update(rng=1, rmc=1, radj=0, rvote=0, rwlk=0, rva=1 - v)
            p = pm
        else:
            s["rng"] += 1
            if s["rng"] == 41:
                s.update(ph=SFD, rsfr=0, rbk=0)
                f = s["rfrq"]
                key = ("lock", oct_, (f > 0) - (f < 0), f & 1)
                EVENTS[key] = EVENTS.get(key, 0) + 1
                if oct_:
                    # Draft 0.12: the halving, RFRQ - (RFRQ >>> 1).
                    s["rfrq"] = f - (f >> 1)
                    dl = s["ru0"] - s["rd0"]
                    dh = s["ru1"] - s["rd1"]
                    if dl == 0 or dh == 0 or (dl > 0) != (dh > 0):
                        dm = 0
                    elif dl > 0:
                        dm = min(dl, dh)
                    else:
                        dm = max(dl, dh)
                    s["rdo"] = 16 * max(-14, min(14, dm))
    if s["ph"] in (SFD, DATA) and p == pb:                        # rule 4
        if s["rva"] == v:
            s["rev"] = 2
        else:
            s["rev"] = 1
            s["rbit"] = v
    if p < spb - 1:                                               # rule 5
        s["rpos"] = p + 1
    else:
        if s["ph"] == HUNT and s["rmc"] == 0:
            s["rng"] = 0
            s["rwlk"] = 0
        if s["radj"] == 0 and s["rwlk"] != 0:
            g = sgn(s["rwlk"])
            s["radj"] = g
            s["rwlk"] -= g
        if s["radj"] == 1:
            s["rpos"] = spb - 1
            s["radj"] = 0
        elif s["radj"] == -1:
            s.update(rpos=1, radj=0, rmc=0)
        else:
            s.update(rpos=0, rmc=0)
    s["rpv"] = v
    return ran


def cycle_c(s, samples, oct_, foff, cr):
    """Part (c) of one cycle: step(v) over the samples in order. REV is
    taken as already cleared by part (b)."""
    s["rev"] = 0
    ran = False
    for v in samples:
        ran = step(s, v, oct_, foff, cr, ran)
    return s
