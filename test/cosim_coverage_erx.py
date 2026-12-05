# SPDX-License-Identifier: Apache-2.0
"""L2-COV for the Ethernet receiver (``docs/SEMANTICS.md`` 6.13.10, D-037 gate 3).

One bin per coverage item of 6.13.10, in three kinds:

* **observed** bins are hit from what the co-simulation compares anyway: the
  retire records of the owner and the observers (``CSRR ERX_STAT`` values,
  ``CSRR ERX_DATA`` values, ``CSRW ERX_CTRL``/``ERX_STAT`` values, ``JP``,
  ``WAITP`` and ``IN`` on pins 15 and 22). An end word is recognised by the
  owner's guard: ``JP 22, 0, +1`` not taken means ``REND`` was 1 in its X
  cycle, and nothing but the owner's own pops can change the FIFO head
  before the ``CSRR`` that follows (6.13.6), so that ``CSRR`` read the end
  word. ``JP 15, 0, +1`` not taken likewise marks a data word.
* **line** bins say what the receive line sent (``tools.loomgen.erxgen``),
  hit when the event has ended inside the run.
* **state** bins need receiver state that no read exposes (``RFRQ``,
  ``RDO``, ``RWLK``, the phase at an edge, ...). By the director's ruling of
  2026-12-05 they are counted by sampling the golden model's ERX state
  (``Machine.erx``, the names of 6.13.3) before and after every edge
  (:class:`ErxStateBins`): coverage sampling of the reference, not a third
  transcription, and never the RTL's. Items that happen inside one clock
  and leave no trace at its edges stay pending (``INTRA_CYCLE``).

``LONG`` (draft 0.12): draft 0.11 has no bit 8, so ``LONG = 1`` stays pending
on erx until 0.12 lands; ``rx:end:LONG0`` counts every end word with bit 8
clear either way.
"""

from __future__ import annotations

GROUP = "erx"
SHAPES = ("uni", "two", "dcd", "pat+", "pat-", "dtw")
PAYLOADS = ("random", "bcast", "zeros46", "ones", "zeros", "fill55")
LONGS = ("1518", "1518+drib", "1519", "2000+")

#: 6.13.10 items that need state no read exposes (METH-1), with the reason.
_STATE = "receiver state no CSR or pin exposes; needs a third transcription of 6.13.5 or state injection"
STATE_ITEMS = (
    "RADJ_both_ways", "RADJ+1_at_SPB-1_in_Q_HUNT", "every_gear_of_K",
    "false_start_missing_transition", "false_start_carrier_lost_in_Q_SFD",
    "holdoff_broken_by_crossing", "decision_in_cycle_frame_ends_by_carrier",
    "RFRQ_at_+limit", "RFRQ_at_-limit", "detector_run_RFRQ<0", "detector_run_RFRQ>0",
    "RFRQ_odd_multiple_128_256", "lock_halving_signs_and_limits", "lock_OCT0_RFRQ_kept",
    "CTRL_write_at_lock_edge", "CTRL_OCT_change_RFRQ!=0", "CTRL_FOFF1_RFRQ!=0",
    "CTRL_write_at_Q_DATA_detector_run", "midrange_NREC_NWALK_NLOCK", "RWLK_signs_and_+-15",
    "t_odd_negative_rounding", "walk_unfinished_at_lock", "walk_step_waits_RADJ",
    "chain_broken_RWLK!=0", "two_positive_walk_steps", "Q_HUNT_two_crossings_chain_start",
    "cell_end_and_mid_crossing_one_cycle", "block_end_Q_SFD_|t|<=6_and_>6",
    "block_end_Q_DATA_FOFF0_FOFF1_saturating", "Q_DATA_block_RDO_cases", "RDO_+-224",
    "offset_load_cases", "record_pair_at_+-15", "first_frame_dcd_broadcast_RDO",
    "frame_lost_wrong_RDO_sign", "RUP=RDN=0_RBK=0", "hit_at_each_edge_each_RVOTE_sign",
    "Q_SFD_block_reached_+-7", "CTRL_OCT_change_RDO!=0", "frame_ends_inside_block",
    "SFD_with_RBK!=0", "CTRL_write_at_Q_DATA_block_end", "closed_form_corners",
    "FLUSH_at_edge_with_push", "FLUSH_at_edge_with_pop", "STAT_clear_at_set_edge",
    "CTRL_write_in_Q_HUNT", "CTRL_write_in_Q_SFD", "CTRL_write_in_Q_E1", "CTRL_write_in_Q_E2",
    "LONG_1519th_octet_at_carrier_loss", "LONG_1519th_octet_at_CTRL_write",
    "LONG_CTRL_write_in_Q_E1_Q_E2", "LONG_write_in_Q_HUNT_Q_SFD_after_long",
)
#: Draft 0.12 bits that draft 0.11 (on erx tonight) does not have.
PENDING_012 = {
    "rx:end:LONG1": "draft 0.12's LONG bit (end word bit 8); draft 0.11 on erx has none",
    "rx:long:short_after_long": "needs LONG (draft 0.12)",
    "rx:long:LONG1_CAUSE1": "needs LONG (draft 0.12)",
    "rx:long:LONG1_CAUSE2": "needs LONG (draft 0.12)",
}

UNREACHABLE = {"rx:state:" + s: "pending: " + _STATE for s in STATE_ITEMS}
# Draft 0.12 (LONG) is merged on erx (27738d1): its bins count from now on.


def bins():
    out = ["rx:end:CAUSE%d" % c for c in range(3)]
    out += ["rx:end:ONE0", "rx:end:ONE1", "rx:end:FCSOK0", "rx:end:FCSOK1",
            "rx:end:WLOST1", "rx:end:LONG0", "rx:end:LONG1"]
    out += ["rx:end:DRIB%d" % d for d in range(8)]
    out += ["rx:end:FCSOK1_DRIB!=0", "rx:end:CAUSE2_after_CTRL_write"]
    out += ["rx:long:short_after_long", "rx:long:LONG1_CAUSE1", "rx:long:LONG1_CAUSE2"]
    out += ["rx:frame:good_OCT0", "rx:frame:good_OCT1", "rx:frame:good_NOCD0",
            "rx:frame:good_NOCD1", "rx:frame:good_FOFF1"]
    out += ["rx:pop:data_word", "rx:pop:end_word", "rx:pop:empty_after_RQN0"]
    out += ["rx:stat:RQN=%d" % n for n in range(5)]
    out += ["rx:stat:%s" % b for b in ("RRDY", "REND", "RLCK", "RFRM", "RCR",
                                       "OVFL", "ELOST", "FALSC", "Q_SFD")]
    out += ["rx:statw:clear_OVFL", "rx:statw:clear_ELOST", "rx:statw:clear_FALSC",
            "rx:statw:bits7_0_ignored"]
    out += ["rx:ctrl:REN0", "rx:ctrl:REN1", "rx:ctrl:OCT0", "rx:ctrl:OCT1",
            "rx:ctrl:NOCD1", "rx:ctrl:FOFF1", "rx:ctrl:FLUSH", "rx:ctrl:bits15_5",
            "rx:ctrl:OCT_change", "rx:ctrl:read", "rx:ctrl:write_in_Q_DATA"]
    out += ["rx:pin:JP15", "rx:pin:JP22", "rx:pin:WAITP15", "rx:pin:WAITP22",
            "rx:pin:IN_15_22", "rx:pin:15=1", "rx:pin:22=1"]
    out += ["rx:line:shape_%s" % s for s in SHAPES]
    out += ["rx:line:payload_%s" % p for p in PAYLOADS]
    out += ["rx:line:long_%s" % x for x in LONGS]
    out += ["rx:line:%s" % x for x in (
        "J_13.5", "J_14.0", "ppm_200", "ppm_500", "sender_change", "lost0", "lost16",
        "lost_mid", "fcs_bad", "fcs_none", "dribble", "cut_mid_octet", "cut_mid_word",
        "runt", "end_vanish", "glitch_short", "glitch_long", "nlp", "flp", "noise",
        "duty45", "duty55", "taps_off")]
    out += ["rx:state:" + s for s in STATE_ITEMS]
    return out


ERX_CSR_NAMES = ("ERX_CTRL", "ERX_STAT", "ERX_DATA")


class ErxCoverage:
    """Hits the ``erx`` bins, one call per cycle (``hit(group, name)`` is the
    coverage object's). Also keeps a per-seed tally of frames sent against
    end words read, for the run's log."""

    def __init__(self, isa, hit):
        from tools.loomgen.generator import static_target
        self.isa, self.hit, self.static_target = isa, hit, static_target
        self.csr_names = {isa.csr_by_name[n]: n for n in ERX_CSR_NAMES}
        self.seed_log = []
        self.state = ErxStateBins(hit)
        self.begin(None, (), None)

    def begin(self, seed, features, line) -> None:
        self._close()
        self.enabled = "ERX" in tuple(features) and line is not None
        self.seed, self.line = seed, line
        self.events = sorted(line.events, key=lambda e: e["c1"]) if self.enabled else []
        self.next_event = 0
        self.state.begin()
        self.guard = {}            # thread -> "end"/"data": its last JP 22/15 guard
        self.ctrl = 0              # the last ERX_CTRL value written
        self.last_stat = None      # the owner's last ERX_STAT read
        self.ctrl_writes = 0
        self.prev_long = False
        self.tally = {"frames": 0, "ends": 0, "good": 0, "data": 0}

    def _close(self) -> None:
        if getattr(self, "enabled", False):
            self.seed_log.append((self.seed, dict(self.tally)))

    def cycle(self, k, record, regs, ingrp, erx=None) -> None:
        if not self.enabled:
            return
        if erx is not None:
            self.state.edge(erx, self._write_of(record, regs))
        while self.next_event < len(self.events) and self.events[self.next_event]["c1"] <= k:
            self._line(self.events[self.next_event])
            self.next_event += 1
        if record is not None and getattr(record, "mnemonic", None) not in ("LD", "ST"):
            self._record(record, regs, ingrp)

    # ------------------------------------------------------------ the line
    def _line(self, ev) -> None:
        hit = lambda n: self.hit(GROUP, "rx:line:" + n)
        kind = ev["kind"]
        if kind in ("nlp", "flp", "noise"):
            hit(kind)
            return
        if kind == "sender":
            hit("sender_change")
            return
        self.tally["frames"] += 1
        shape, j, ppm = ev["sender"].split()[0], ev["sender"].split()[1], ev["sender"].split()[3]
        hit("shape_" + shape)
        if j in ("J=13.50", "J=14.00"):
            hit("J_13.5" if j == "J=13.50" else "J_14.0")
        p = abs(float(ppm.replace("ppm", "")))
        if p >= 450:
            hit("ppm_500")
        elif p >= 199.5:
            hit("ppm_200")
        hit("payload_" + ev["payload"])
        if ev["long"]:
            hit("long_" + ev["long"])
        hit("lost0" if ev["lost"] == 0 else "lost16" if ev["lost"] == 16 else "lost_mid")
        if ev["fcs"] != "good":
            hit("fcs_" + ev["fcs"])
        if ev["dribble"]:
            hit("dribble")
        if ev["cut"] is not None:
            if ev["cut"] % 8:
                hit("cut_mid_octet")
            if ev["cut"] % 16:
                hit("cut_mid_word")
        if ev["octets"] < 46:
            hit("runt")
        if ev["end"] == "vanish":
            hit("end_vanish")
        for _, dur in ev["glitches"]:
            hit("glitch_short" if dur < 200 else "glitch_long")
        c = self.line.corner
        if c.duty <= 0.45:
            hit("duty45")
        if c.duty >= 0.55:
            hit("duty55")
        if any(abs(t - n) >= 0.5 for t, n in zip(c.taps, (3.125, 6.25, 9.375))):
            hit("taps_off")

    # ------------------------------------------------------------ the slot
    def _record(self, rec, regs, ingrp) -> None:
        decoded = self.isa.decode(rec.ir)
        if decoded is None or (not rec.done and decoded[0].name != "WAITP"):
            return
        name, f = decoded[0].name, decoded[1]
        hit = lambda n: self.hit(GROUP, n)
        t = rec.thread
        guard, self.guard[t] = self.guard.get(t), None
        if name == "JP" and f["pin"] in (15, 22):
            hit("rx:pin:JP%d" % f["pin"])
            target = self.static_target(self.isa, rec.pc, rec.ir)
            taken = target is not None and rec.next_pc == target \
                and target != (rec.pc + 1) & 0x3FF
            level = f["val"] if taken else 1 - f["val"]
            if level:
                hit("rx:pin:%d=1" % f["pin"])
            if f["val"] == 0 and target == (rec.pc + 2) & 0x3FF and not taken:
                self.guard[t] = "end" if f["pin"] == 22 else "data"
        elif name == "WAITP" and f["pin"] in (15, 22):
            hit("rx:pin:WAITP%d" % f["pin"])
        elif name == "IN":
            base, cnt = ingrp & 0x1F, (ingrp >> 5) & 0x1F
            if any((base + j) % 32 in (15, 22) for j in range(min(cnt, 16))):
                hit("rx:pin:IN_15_22")
        elif name in ("CSRR", "CSRW") and f["csr"] in self.csr_names:
            cname = self.csr_names[f["csr"]]
            if name == "CSRW":
                self._write(cname, regs[f["ra"]] & 0xFFFF)
            else:
                self._read(cname, rec.val, guard)

    def _write(self, cname, v) -> None:
        hit = lambda n: self.hit(GROUP, n)
        if cname == "ERX_CTRL":
            hit("rx:ctrl:REN%d" % (v & 1))
            hit("rx:ctrl:OCT%d" % ((v >> 1) & 1))
            if v & 4:
                hit("rx:ctrl:NOCD1")
            if v & 8:
                hit("rx:ctrl:FLUSH")
            if v & 16:
                hit("rx:ctrl:FOFF1")
            if v >> 5:
                hit("rx:ctrl:bits15_5")
            if self.ctrl_writes and (v ^ self.ctrl) & 2:
                hit("rx:ctrl:OCT_change")
            self.ctrl, self.ctrl_writes = v & 0x17, self.ctrl_writes + 1
            self.wrote_ctrl = True
        elif cname == "ERX_STAT":
            s = self.last_stat or 0
            for bit, label in ((8, "OVFL"), (9, "ELOST"), (10, "FALSC")):
                if v >> bit & 1 and s >> bit & 1:
                    hit("rx:statw:clear_" + label)
            if v & 0xFF:
                hit("rx:statw:bits7_0_ignored")

    def _read(self, cname, val, guard) -> None:
        hit = lambda n: self.hit(GROUP, n)
        if cname == "ERX_CTRL":
            hit("rx:ctrl:read")
        elif cname == "ERX_STAT":
            self.last_stat = val
            rqn = val & 7
            if rqn <= 4:
                hit("rx:stat:RQN=%d" % rqn)
            for bit, label in ((3, "RRDY"), (4, "REND"), (5, "RLCK"), (6, "RFRM"),
                               (7, "RCR"), (8, "OVFL"), (9, "ELOST"), (10, "FALSC")):
                if val >> bit & 1:
                    hit("rx:stat:" + label)
            if val >> 5 & 1 and not val >> 6 & 1:
                hit("rx:stat:Q_SFD")
        elif guard == "end":
            self._end_word(val)
        elif guard == "data":
            hit("rx:pop:data_word")
            self.tally["data"] += 1
        elif val == 0 and self.last_stat is not None and self.last_stat & 7 == 0:
            hit("rx:pop:empty_after_RQN0")

    def _end_word(self, ew) -> None:
        """6.13.6's end word."""
        hit = lambda n: self.hit(GROUP, n)
        hit("rx:pop:end_word")
        self.tally["ends"] += 1
        drib, one, ok = ew & 7, ew >> 3 & 1, ew >> 4 & 1
        wlost, cause, long_ = ew >> 5 & 1, ew >> 6 & 3, ew >> 8 & 1
        hit("rx:end:DRIB%d" % drib)
        hit("rx:end:ONE%d" % one)
        hit("rx:end:FCSOK%d" % ok)
        if wlost:
            hit("rx:end:WLOST1")
        if cause < 3:
            hit("rx:end:CAUSE%d" % cause)
        hit("rx:end:LONG%d" % long_)
        if ok and drib:
            hit("rx:end:FCSOK1_DRIB!=0")
        if cause == 2 and getattr(self, "wrote_ctrl", False):
            hit("rx:end:CAUSE2_after_CTRL_write")
            hit("rx:ctrl:write_in_Q_DATA")
        if long_ and cause in (1, 2):
            hit("rx:long:LONG1_CAUSE%d" % cause)
        if self.prev_long and not long_:
            hit("rx:long:short_after_long")
        self.prev_long = bool(long_)
        self.wrote_ctrl = False
        if ok and not cause:
            self.tally["good"] += 1
            hit("rx:frame:good_OCT%d" % (self.ctrl >> 1 & 1))
            hit("rx:frame:good_NOCD%d" % (self.ctrl >> 2 & 1))
            if self.ctrl & 16:
                hit("rx:frame:good_FOFF1")

    def _write_of(self, rec, regs):
        """``(name, value)`` of the ERX CSR write ``rec`` commits, or None."""
        if rec is None or getattr(rec, "mnemonic", None) in ("LD", "ST"):
            return None
        d = self.isa.decode(rec.ir)
        if d is None or d[0].name != "CSRW" or d[1]["csr"] not in self.csr_names:
            return None
        return self.csr_names[d[1]["csr"]], regs[d[1]["ra"]] & 0xFFFF

    def report(self) -> str:
        self._close()
        self.enabled = False
        lines = ["  receive line per seed (frames ended inside the run / end words "
                 "read by guarded pops / good: CAUSE 0 and FCSOK / data words):"]
        for seed, t in self.seed_log:
            lines.append("      seed %s: %d / %d / %d / %d" % (
                seed, t["frames"], t["ends"], t["good"], t["data"]))
        lines.append(self.state.report())
        return "\n".join(lines)


# ------------------------------------------------- the state bins (ruling)
#: Director's ruling (2026-12-05): the 6.13.10 items that need receiver state
#: are counted by sampling the golden model's ERX state (``Machine.erx``,
#: names of 6.13.3) once a clock, before and after each edge: coverage
#: sampling of the reference, not a third transcription. Items that happen
#: inside one clock and leave no trace at its edges stay pending.
STATE_FIELDS = ("rph", "rhld", "rqt", "rpos", "rng", "radj", "rvote", "rfrq",
                "rmn", "rmx", "rbk", "ru0", "ru1", "rd0", "rd1", "rup", "rdn",
                "rdo", "rwlk", "rlen", "rev", "rcause", "oct", "foff", "ren",
                "ovfl", "elost", "falsc")
Q_OFF, Q_HUNT, Q_SFD, Q_DATA, Q_E1, Q_E2 = range(6)
RFRQ_MAX = 8191
INTRA_CYCLE = {
    "closed_form_corners": "the order of visits inside one clock (6.13.5a); no edge shows it",
    "Q_HUNT_two_crossings_chain_start": "two crossings inside one clock; no edge shows it",
    "cell_end_and_mid_crossing_one_cycle": "inside one clock; no edge shows it",
    "two_positive_walk_steps": "inside one cell; the edges show only the net change",
    "FLUSH_at_edge_with_pop": "one owner commits one slot an edge, so its FLUSH write and its "
                              "pop never share an edge (6.13.8: no two readers)",
    "frame_lost_wrong_RDO_sign": "needs the line's true distortion against RDO per frame; "
                                 "not sampled",
}
for _name, _why in INTRA_CYCLE.items():
    UNREACHABLE["rx:state:" + _name] = "pending: " + _why
for _name in STATE_ITEMS:
    if _name not in INTRA_CYCLE:
        UNREACHABLE.pop("rx:state:" + _name, None)
#: Items hit only when every listed variant has been seen (over the run).
VARIANTS = {
    "RADJ_both_ways": {"+1", "-1"},
    "every_gear_of_K": {"16", "32", "64", "128", "256"},
    "lock_halving_signs_and_limits": {"pos", "neg", "odd", "even", "+1", "-1", "0"},
    "RWLK_signs_and_+-15": {"+", "-", "0"},
    "block_end_Q_SFD_|t|<=6_and_>6": {"le6", "gt6"},
    "block_end_Q_DATA_FOFF0_FOFF1_saturating": {"foff0", "foff1"},
    "Q_DATA_block_RDO_cases": {"moved", "rdo+", "rdo-"},
    "offset_load_cases": {"+", "-", "0"},
    "hit_at_each_edge_each_RVOTE_sign": {"up_v+", "up_v-", "dn_v+", "dn_v-"},
    "Q_SFD_block_reached_+-7": {"+7", "-7"},
    "RFRQ_odd_multiple_128_256": {"128", "256"},
    "detector_run_RFRQ<0": {"sfd", "data"},
    "detector_run_RFRQ>0": {"sfd", "data"},
}


class ErxStateBins:
    """Edge-by-edge view of ``Machine.erx`` for the ``rx:state:`` bins."""

    def __init__(self, hit):
        self.hit = hit
        self.seen = {}                     # item -> set of variants seen
        self.prev = None

    def begin(self) -> None:
        self.prev = None
        self._first = True

    @staticmethod
    def snap(erx):
        s = {f: getattr(erx, f, 0) for f in STATE_FIELDS}
        s["rqn"] = erx.rqn() if callable(getattr(erx, "rqn", None)) else getattr(erx, "rqn", 0)
        cr = getattr(erx, "cr", 0)
        s["cr"] = cr() if callable(cr) else cr
        return s

    def _v(self, item, variant) -> None:
        got = self.seen.setdefault(item, set())
        got.add(variant)
        need = VARIANTS.get(item)
        if need is None or need <= got:
            self.hit(GROUP, "rx:state:" + item)

    def edge(self, erx, write) -> None:
        """After the model's edge: ``write`` is ``(csr name, value)`` of the
        ERX write that committed at it, or None."""
        a = self.snap(erx)
        b, self.prev = self.prev, a
        if b is None:
            return
        v = self._v
        spb, nrec, nwalk = (32, 9, 33) if b["oct"] else (8, 41, 41)
        ctrl = write[1] if write and write[0] == "ERX_CTRL" else None
        stat = write[1] if write and write[0] == "ERX_STAT" else None
        lock = b["rph"] == Q_HUNT and a["rph"] == Q_SFD
        block_end = b["rbk"] != 0 and a["rbk"] == 0 and b["rph"] == a["rph"] \
            and b["rph"] in (Q_SFD, Q_DATA)
        det_run = (a["rbk"] != b["rbk"] or block_end) and b["rph"] in (Q_SFD, Q_DATA)
        # cell timing and the loop
        if a["radj"] in (1, -1):
            v("RADJ_both_ways", "+1" if a["radj"] == 1 else "-1")
        if a["rph"] == Q_HUNT and a["radj"] == 1 and a["rpos"] == spb - 1:
            v("RADJ+1_at_SPB-1_in_Q_HUNT", "")
        if a["rph"] == Q_HUNT and not a["rhld"] and a["rng"]:
            r = a["rng"]
            v("every_gear_of_K", "16" if r <= 1 else "32" if r <= 7 else "64" if r <= 15
              else "128" if r <= 23 else "256")
        if b["rph"] == Q_SFD and a["rph"] == Q_HUNT and a["falsc"]:
            v("false_start_carrier_lost_in_Q_SFD" if not b["cr"]
              else "false_start_missing_transition", "")
        if b["rhld"] and a["rhld"] and b["rqt"] > 0 and a["rqt"] == 0:
            v("holdoff_broken_by_crossing", "")
        if b["rph"] == Q_DATA and a["rph"] == Q_E1 and a["rcause"] == 1 and b["rev"]:
            v("decision_in_cycle_frame_ends_by_carrier", "")
        # the frequency term
        if b["oct"] and a["rfrq"] == RFRQ_MAX:
            v("RFRQ_at_+limit", "")
        if b["oct"] and a["rfrq"] == -RFRQ_MAX:
            v("RFRQ_at_-limit", "")
        if det_run and b["rfrq"]:
            v("detector_run_RFRQ<0" if b["rfrq"] < 0 else "detector_run_RFRQ>0",
              "sfd" if b["rph"] == Q_SFD else "data")
            if b["rfrq"] % 256 == 128:
                v("RFRQ_odd_multiple_128_256", "128")
            if b["rfrq"] % 512 == 256:
                v("RFRQ_odd_multiple_128_256", "256")
        if lock:
            f = b["rfrq"]
            if not b["oct"]:
                v("lock_OCT0_RFRQ_kept", "")
            elif ctrl is None:
                for name, ok in (("pos", f > 0), ("neg", f < 0), ("odd", f % 2 == 1),
                                 ("even", f % 2 == 0 and f != 0), ("+1", f == 1),
                                 ("-1", f == -1), ("0", f == 0)):
                    if ok:
                        v("lock_halving_signs_and_limits", name)
            if ctrl is not None:
                v("CTRL_write_at_lock_edge", "")
            if a["rwlk"]:
                v("walk_unfinished_at_lock", "")
            if a["rdo"] != b["rdo"] or b["oct"]:
                v("offset_load_cases", "+" if a["rdo"] > 0 else "-" if a["rdo"] < 0 else "0")
            if a["rdo"] * b["rdo"] < 0:
                v("offset_load_cases", "sign_change")
        # the midrange lock
        if b["oct"] and b["rph"] == Q_HUNT:
            for n, item in ((nrec, "NREC"), (nwalk, "NWALK"), (41, "NLOCK")):
                if b["rng"] < n <= a["rng"] or (n == 41 and lock):
                    v("midrange_NREC_NWALK_NLOCK", item)
            if self.seen.get("midrange_NREC_NWALK_NLOCK", set()) >= {"NREC", "NWALK", "NLOCK"}:
                v("midrange_NREC_NWALK_NLOCK", "")
            if b["rwlk"] == 0 and a["rwlk"] != 0 and a["rmn"] + a["rmx"] < 0 \
                    and (a["rmn"] + a["rmx"]) % 2:
                v("t_odd_negative_rounding", "")
        if a["rwlk"]:
            v("RWLK_signs_and_+-15", "+" if a["rwlk"] > 0 else "-")
            if abs(a["rwlk"]) == 15:
                v("RWLK_signs_and_+-15", "15")
        elif b["rwlk"]:
            v("RWLK_signs_and_+-15", "0")
        if a["rwlk"] and a["radj"]:
            v("walk_step_waits_RADJ", "")
        if b["rwlk"] and b["rng"] > 1 and a["rng"] <= 1 and b["rph"] == Q_HUNT:
            v("chain_broken_RWLK!=0", "")
        if b["rph"] == Q_HUNT and max(abs(a["ru0"]), abs(a["ru1"]), abs(a["rd0"]), abs(a["rd1"])) == 15:
            v("record_pair_at_+-15", "")
        # the block detectors
        if block_end and b["rph"] == Q_SFD:
            t = b["rmn"] + b["rmx"]
            v("block_end_Q_SFD_|t|<=6_and_>6", "le6" if abs(t) <= 6 else "gt6")
            if b["rmx"] == 7 or a["rmx"] == 7:
                v("Q_SFD_block_reached_+-7", "+7")
            if b["rmn"] == -7 or a["rmn"] == -7:
                v("Q_SFD_block_reached_+-7", "-7")
        if block_end and b["rph"] == Q_DATA:
            v("block_end_Q_DATA_FOFF0_FOFF1_saturating", "foff%d" % b["foff"])
            if abs(a["rfrq"]) == RFRQ_MAX:
                v("block_end_Q_DATA_FOFF0_FOFF1_saturating", "sat")
            if a["rdo"] != b["rdo"]:
                v("Q_DATA_block_RDO_cases", "moved")
            if b["rdo"]:
                v("Q_DATA_block_RDO_cases", "rdo+" if b["rdo"] > 0 else "rdo-")
            if ctrl is not None:
                v("CTRL_write_at_Q_DATA_block_end", "")
        if block_end and a["radj"]:
            v("hit_at_each_edge_each_RVOTE_sign", "%s_v%s" % (
                "up" if a["radj"] > 0 else "dn", "+" if b["rvote"] >= 0 else "-"))
        if abs(a["rdo"]) == 224:
            v("RDO_+-224", "")
        if a["rup"] == 0 and a["rdn"] == 0 and a["rbk"] == 0:
            v("RUP=RDN=0_RBK=0", "")
        if b["rph"] == Q_DATA and a["rph"] == Q_E1 and b["rbk"]:
            v("frame_ends_inside_block", "")
        if b["rph"] == Q_SFD and a["rph"] == Q_DATA and b["rbk"]:
            v("SFD_with_RBK!=0", "")
        if b["rph"] == Q_SFD and a["rph"] == Q_DATA and b["rdo"] and self._first:
            v("first_frame_dcd_broadcast_RDO", "")
        if b["rph"] == Q_SFD and a["rph"] == Q_DATA:
            self._first = False
        # CSR writes at this edge
        if ctrl is not None:
            ph = b["rph"]
            name = {Q_HUNT: "Q_HUNT", Q_SFD: "Q_SFD", Q_E1: "Q_E1", Q_E2: "Q_E2"}.get(ph)
            if name:
                v("CTRL_write_in_" + name, "")
            oct_change = ((ctrl >> 1) & 1) != b["oct"]
            if oct_change and b["rfrq"]:
                v("CTRL_OCT_change_RFRQ!=0", "")
            if ctrl & 16 and b["rfrq"]:
                v("CTRL_FOFF1_RFRQ!=0", "")
            if oct_change and b["rdo"]:
                v("CTRL_OCT_change_RDO!=0", "")
            if det_run and ph == Q_DATA:
                v("CTRL_write_at_Q_DATA_detector_run", "")
            if ctrl & 8 and a["rqn"] > 0:
                v("FLUSH_at_edge_with_push", "")
            if b["rlen"] == 1518 and a["rlen"] == 1519 and ph == Q_DATA:
                v("LONG_1519th_octet_at_CTRL_write", "")
            if b["rlen"] == 1519 and ph in (Q_E1, Q_E2):
                v("LONG_CTRL_write_in_Q_E1_Q_E2", "")
            if b["rlen"] == 1519 and ph in (Q_HUNT, Q_SFD):
                v("LONG_write_in_Q_HUNT_Q_SFD_after_long", "")
        if stat is not None:
            for bit, f in ((8, "ovfl"), (9, "elost"), (10, "falsc")):
                if stat >> bit & 1 and a[f]:       # set wins over the clear
                    v("STAT_clear_at_set_edge", "")
        if b["rph"] == Q_DATA and a["rph"] == Q_E1 and a["rcause"] == 1 \
                and b["rlen"] == 1518 and a["rlen"] == 1519:
            v("LONG_1519th_octet_at_carrier_loss", "")

    def report(self) -> str:
        lines = ["  state bins, variants seen (6.13.10 items with several cases):"]
        for item, need in sorted(VARIANTS.items()):
            got = self.seen.get(item, set())
            lines.append("      %-44s %s%s" % (item, ",".join(sorted(got)) or "-",
                                               "" if need <= got else
                                               "  (missing %s)" % ",".join(sorted(need - got))))
        return "\n".join(lines)
