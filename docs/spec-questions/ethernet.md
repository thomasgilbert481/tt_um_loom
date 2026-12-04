# Spec questions: the Ethernet serializer (D-036)

Copied unchanged on 2026-11-15 from the agents' working files: W-115 (the
spec) and W-117 (the golden model). The rulings are in SEMANTICS 6.12.

---

## W-115

## W-115 QUESTIONS for Thomas

Each with my recommendation first. Q1 to Q4 block the model and RTL work;
the rest can be answered during review.

### Blocking

**Q1. Hold the freeze today and move it to about 2026-11-22?**
Recommend: yes, since Ethernet is now the goal. Do not start the planned
freeze `gds` run on main today, and tag fdd16ef first (for example
`fallback-fdd16ef`) so the fallback has a name before main moves.

**Q2. Pads: TD+ on `uo_out[0]` (OUT0), TD- on `uo_out[1]` (OUT1), fixed?**
Recommend: yes. They are the pads W-113's NLP firmware already drives;
outputs have no OE or open-drain logic; a fixed pair is two bits of the pad
mux. Alternatives: OUT4/OUT5 (keeps OUT0 free for a UART TX beside
Ethernet, but W-113 changes its pins), or a selectable pair (a new source
in every pad mux, which is the slow-corner family: not recommended).

**Q3. Status as pin indices 13 (`ETX_RDY`) and 14 (`ETX_BUSY`)?**
Recommend: yes, so `WAITP 13, 1` paces the feed with a timeout and `JP`
tests it, with no new instruction. Cost: those indices read 0 today, so an
audit of the 169 programs is needed first (my grep of `INGRP` settings found
none reaching 13 or 14, but constants named 13 and 14 make a text grep
unreliable; the assembler can check it). Alternative: status only in
`ETX_STAT`, polled with `CSRR` + `TEST` + `BZ`, three slots a poll, which
also fits the 16-slot budget.

**Q4. Underrun: end the frame at once with TP_IDL and refuse every data
write until firmware clears `UNDER`?**
Recommend: yes. A truncated frame fails the receiver's FCS check, and
refusing writes stops the rest of the frame being sent as a second frame
with no gap. Alternative: send a deliberately wrong FCS (no gain: the
truncation already guarantees a bad one, up to 2^-32).

### During review

**Q5. Preamble, SFD and FCS in hardware, each with a disable bit?**
Recommend: yes, both on at reset. The disable bits cost two flops and let
the block serve as a generic Manchester framer (and let a test send raw
bits).

**Q6. N programmable 1..16, or fixed at 2?**
Recommend: programmable (4 bits). It costs a 4-bit counter, lets 60 MHz
(N = 3) work if that corner closes, and lets a 50 MHz loopback test run at
12.5 Mbit/s. Fixed at 2 saves perhaps 20 cells [E].

**Q7. TP_IDL length: programmable `IDL` half bits, reset 6 (300 ns at 40
MHz)?**
Recommend: yes, until the clause 14 figure is checked. My reading, from
memory, is "at least 250 ns positive after the last bit"; I could not read
IEEE 802.3 here (W-113 got HTTP 418). Someone should read clause 14.3.1.2
and Figure 14-10 in IEEE GET before D-036 is committed and fix the reset
value from it.

**Q8. Interframe gap and padding to 60 bytes: firmware, as specified?**
Recommend: firmware. The gap is a `WAITP 14, 0` and a `DLY`; padding is
zeros in the frame image. Hardware for either is a counter, but nothing on
the line needs it to be exact beyond the 9.6 us minimum.

**Q9. No host register for the block?**
Recommend: none. Firmware reports frames through `OUTQ` or a shared flag,
which already raises `HOST_IRQ`. A host status register would add a decode
to `loom_host_ctl`, whose address decode is a slow-corner path family
(`docs/AREA.md`, after D-031).

**Q10. Ownership by convention (one thread writes `ETX_*`), as for pins?**
Recommend: convention, with ISO-1's precondition and an assembler warning.
Enforced ownership (an `OWNER` field and a thread compare on every ETX
write) is a few cells but puts a thread compare on the W-stage write path,
the shape D-019 and D-031 removed.

**Q11. Memory: no change now; the 1024x16 swap only as a later, separate
step if the serializer hardens with margin by 2026-11-29?**
Recommend: yes (MEMORY.md). Never a second macro. Say no to the later step
too if the schedule is tight: full frames are a number, not a capability.

**Q12. Clocks in the datasheet: 50 MHz stays the main clock, 40 MHz for
Ethernet?**
Recommend: yes. At 40 MHz every other program runs 20 per cent slower
unless the host loads new ticks (W-114 section 1). Note that 40 MHz is
also the clock that closes the slow corner, which the write-up can say.

**Q13. Board clock source for the Ethernet demo: RP2040/RP2350 at a system
clock that divides to exactly 40 MHz (120 MHz / 3 or 160 MHz / 4)?**
Recommend: yes, with a check that clause 14's 10 MHz tolerance (my memory:
+-0.01 %, unchecked) is met by the board crystal, which it should be [E].

**Q14. Fallback cut-off: switch to fdd16ef if the Ethernet RTL has not
passed every gate of D-036 by 2026-12-20?**
Recommend: yes. And keep fdd16ef's artefacts past 2027-01-05, when run
37547764383's 90 days end.

**Q15. Does this need Fable's architecture review (CLAUDE.md, "ask Fable
about architecture")?**
Recommend: yes, a short one on SPEC 6.12 before step 2 of D-036, since
this reverses D-029, D-032 and part of D-035. An independent reader of the
spec, not of my conclusion.


## W-117

## W-117 questions on SEMANTICS 6.12 (golden model side)

For the director, to rule on and append to `docs/spec-questions/loomsim-etx.md`.
None blocked the work: each has the reading the model takes, marked in the
code with "W-117 Q<n>".

### Q1. "A sticky bit set at the same edge stays set": a set event or a 0-to-1 change?

6.12.4: an `ETX_STAT` write clears the sticky bits written as 1; "a sticky
bit set at the same edge stays set (set wins over clear)". The case the text
does not spell out: `FDONE` is already 1 from an earlier frame nobody cleared,
and the next frame's release edge (which sets `FDONE`) carries an `ETX_STAT`
write of 0x0004. Under an event reading `FDONE` stays 1 (the release set it
at that edge); under a change reading nothing new was set, so it clears.

Reading taken: **event** (the rule fired at the edge, whatever the old value),
which is `x <= set | (x & ~clr)` and what 6.12.9 calls "sticky set against
clear". Code: `tools/loomsim/etx.py`, `Etx.edge`, the `_sets` set. `UNDER`
cannot meet this case (a frame cannot start while `UNDER == 1`), so only
`FDONE` is affected. Not covered by a test vector; C7 starts with `FDONE = 0`.

### Q2. `VERSION` when the serializer is built together with other features

6.12 says `VERSION` "reads 5 when it is built". The model reads 5 in every
build with `ETX`, with or without `DMEM`/`BEENC` (the slice-B rule
"`VERSION` advances" had already made the value a property of the newest
block, `loomsim-m3b.md` item 2). Code: `hostmap.ETX_VERSION`, `Machine.__init__`.

### Q3. "The cycle after the release edge"

6.12.7: "`PIN_OUT[9:8]` is back on the pad in the cycle after the release
edge"; C11: "seen from the cycle after the release". With section 1's
numbering, the cycle that follows edge `r` is cycle `r`, and the same bullet
says the pad in cycle `k` is the function of the state in cycle `k`, so the
model shows `PIN_OUT` in cycle `r` (the first cycle with `EPH == P_IDLE`). A
reader could take "the cycle after" as `r + 1`. Suggest "from cycle `r`, the
cycle that begins at the release edge". Tests: C8, C9, C11, the window tests.

### Q4. Where the C1..C12 vectors live

The brief asks for "every test vector of SPEC section C as SEMANTICS carries
it", but SEMANTICS 6.12 carries only the `123456789` check value (6.12.3) and
the window figures of 6.12.6; the C1..C12 list is in W-115 `SPEC.md` section
C only. I read that section (it is not RTL) and wrote the tests from it,
checking each against 6.12.4/6.12.5. They agree; no vector needed a reading.
If the list is meant to be normative, it could move into 6.12 (or
VERIFICATION.md) so both agents work from one document.

### Q5. `tools/protomodels/bench.py` does not see the pad mux (not a 6.12 question)

`Bench.step` computes `uo = (pin_out >> 8) & 0x3F` itself instead of reading
`Machine.uo_out`, so an L3 test of `eth_tx` (D-036 step 6) through the bench
would see `PIN_OUT`, not TD+/TD-. `bench.py` is not mine to edit (COMMON.md);
the one-line fix is `uo = m.uo_out`, identical for every build without `ETX`.
The model's own `uo_out`, `pads` and `CycleTrace.uo_out` do follow 6.12.7.

### Q6. The TP_IDL window the receiver checks (secondary, unchecked)

The reference receiver checks the start-of-idle high against 250..450 ns at a
given clock. Both figures are from secondary sources (the 250 ns minimum is
the one 6.12.2 marks unchecked; 450 ns is the upper end those sources give,
and agrees with 6.12.2's "IDL 5 to 8": 8 after a last 1 is 450 ns at N = 2,
40 MHz). They are constants in `tools/protomodels/ethernet.py`
(`TP_IDL_MIN_NS`, `TP_IDL_MAX_NS`) to change once clause 14 is read.

---

# Spec questions: the Ethernet receiver (D-037)

From gate 2 (night 2026-12-03/04): W-181 (golden model) and W-182 (RTL), each
from SEMANTICS 6.13 draft 0.11 without reading the other. The agents' files
are copied below unchanged; the director's rulings follow. Draft 0.12
(W-185, reviewed by Fable 5.2 in W-186) writes the clarifications into 6.13.

## Rulings (director, 2026-12-04)

- W-181 Q1, Q5, Q6 and W-182 Q3, Q4, Q5: the readings taken stand; draft 0.12 states them in the text, no behaviour change. W-182 Q4: 0.12 says what both agents built (a write to Q_OFF also sets RHLD = 1, RQT = 0).
- W-181 Q2: VERSION reads 6 whenever ERX is built, whatever else is (as 6.12 read 5).
- W-181 Q3: a model API choice, accepted. The co-simulation harness must pass the falling-edge value explicitly once it drives the receive line (gate 3).
- W-181 Q4, W-182 Q2 (no frame-length limit): a gap against the D-037 goal, which lists "frame too long" among the error bits. Draft 0.12 adds end word bit 8 LONG (more than 1518 octets after the SFD; RLEN, 11 bits, saturating). Every word is still delivered.
- W-182 Q1: the twelve sampler flops stay in loom_erx; a separate module is only needed if the hardening constraints ask for one (gate 6).

## W-181

# W-181 questions (golden model of SEMANTICS 6.13)

Each: the sentence, the reading taken, where it is marked in the code.

## Q1. Does a mid crossing in Q_HUNT with r >= NWALK count as "a detector run" for rule 2's once-a-cycle condition?

6.13.5 rule 2: "in `Q_HUNT`, `CR == 1` and no detector run has happened
earlier in this cycle (rule 2 of an earlier sample of the cycle ran the
detector, as a vote or as a midrange record)". For `r >= NWALK` the midrange
lock does "nothing (the phase is held while the walk runs)", which is neither
a vote nor a record write.

Reading: yes, every rule-2 firing counts. 6.13.5a's notation defines "A run is
a detector run of 6.13.5 rule 2 (a vote, or in `Q_HUNT` with `r >= NREC` a
midrange record)", so `r >= NWALK` is a "midrange record" by that definition,
and CF-4 says every crossing after a run A that did not lock is a chain start.
Unobservable in practice: a second rule-2 candidate in the same cycle needs
`RMC == 0`, i.e. a cell end between two crossings within 8 samples.
Code: `erx.py` `_step`, comment "W-181 Q1".

## Q2. CTRL.VERSION with both ETX and ERX built

6.13: "`CAPS[11]` reads 1 and `VERSION` reads 6 when it is built". Reading:
6 whenever ERX is built, whatever else is (as W-117 Q2 read 6.12's 5).
Code: `hostmap.ERX_VERSION`, `Machine.__init__`.

## Q3. The falling-edge sample when a caller does not give one

Section 10 gives the model `ui[0,2,3,7]` at every falling edge; the
existing callers of `Machine.set_pad_inputs` give only the rising values.
Reading (model API, not a spec question): a new `ui_in` without `ui_fall`
also sets the falling value, i.e. the pad holds the value from before the
falling edge inside the cycle through the coming rising edge. Note for the
co-simulation harness: `test/test_cosim.py` drives `ui_in` at the falling
edge of cycle k, which is exactly the falling sampling instant; 6.13.10 asks
for quarter-cycle drive points, and the harness must pass `ui_fall` (the
value it drove at the previous quarter point) explicitly.
Code: `Machine.set_pad_inputs`.

## Q4. Frame length: no maximum (brief X3 "too long")

6.13 has no length rule ("too long" appears nowhere in 6.13; the
receiver pushes a word every 16 bits until a missing transition, the
carrier or an `ERX_CTRL` write ends the frame). Reading: a frame longer than
802.3's 1518 octets is delivered whole with `FCSOK`, and the length check is
firmware's, like the dribble-bit rule 6.13.6 leaves to it. Tested with 1518
and 2000 octets (`test_frames_read_word_by_word`). Not marked in the model:
nothing to implement.

## Q5. Cycle rule 4's `RPH <= Q_OFF` without the clears

6.13.5 (d) rule 4: "Then, if `REN`, enter `Q_HUNT`; else `RPH <= Q_OFF`."
6.13.6's `ERX_CTRL` restart says "else `RPH <= Q_OFF` with the same clears".
Reading: literal, rule 4 sets only `RPH` (the model leaves `RNG`, `RPOS`,
`RMC`, `RADJ`, `RVOTE`, `RWLK`, `REV` as they were). Unobservable: nothing
reads them in `Q_OFF`, and the only way out of `Q_OFF` is an `ERX_CTRL`
write, which applies the clears. The RTL may clear them or not.

## Q6. Block end: `(RBK + 1) mod B == 0` (6.13.5) vs `RBK == B - 1` (CF-3)

6.13.5: "`RBK <= (RBK + 1) mod B`; if that makes `RBK == 0` (the block's
last run, a block end)". CF-3: "at a block end (`RBK == B - 1` before the
run; the two forms agree under ERX-10's `RBK <= 7` in `Q_SFD`, and differ
outside it". Reading: the model uses 6.13.5's form (the reference); the two
agree in every reachable state (`RBK` is 0 at the lock, so `Q_SFD` never
sees `RBK > 7`). No mark needed.

## W-182

# W-182 questions (readings taken; the director rules)

Q1. Where the sampler flops live. 6.13.2: "The RTL puts the twelve flops
`FAi`, `FBi`, `FCi` (`i` = 0, 2, 3, 7) and the four synchroniser first flops
of the data inputs in one small module, so that they are placed together and
easy to find in the timing reports."
Reading taken: the twelve flops are `fa`, `fb`, `fc` (4 bits each) in
`loom_erx` (instance `u_erx`), in their own always blocks at the top of the
file; the rising samples reuse loom_pins' existing `loom_sync` unchanged
(6.13.2: "the RTL reuses those flops"). Moving the four first flops into a
new module would split `loom_sync`'s 13-bit instance and change loom_pins
and its formal harnesses beyond "the fewest changes", and add a source file.
Marked in the loom_erx header. If the director wants the module, it is a
mechanical move (a `loom_erx_smp` holding fa/fb/fc plus a 4-bit ff1, and
loom_pins taking those ff1 outputs into its second stage).

Q2. "Too long" (brief X3). 6.13 has no frame-length rule: nothing in 6.13.5
or 6.13.6 ends a frame on its length ("There is no limit on the bits
searched" is said of Q_SFD only). Reading taken: the receiver delivers a
frame of any length; firmware applies 802.3's maximum. The test sends a
200-octet frame and checks it is delivered whole.

Q3. Block end. 6.13.5: "`RBK <= (RBK + 1) mod B`; if that makes `RBK == 0`
(the block's last run, a block end)"; CF-3: "at a block end (`RBK == B - 1`
before the run; the two forms agree under ERX-10's `RBK <= 7` in `Q_SFD`,
and differ outside it". Reading taken: CF-3's (normative for the RTL),
`RBK == B - 1` before the run, and `RBK <= (RBK + 1) mod B`.

Q4. An `ERX_CTRL` write that goes to `Q_OFF`. 6.13.6: "else `RPH <= Q_OFF`
with the same clears" (the clears listed are `RNG`, `RPOS`, `RMC`, `RADJ`,
`RVOTE`, `RWLK`, `REV`). Reading taken: those clears, and also `RHLD <= 1`,
`RQT <= 0` as entering `Q_HUNT` does (not observable: `Q_OFF` runs no cell
rule and every way out of it is a write that enters `Q_HUNT` with them).
6.13.5 cycle rule 4's `Q_E2` -> `Q_OFF` (REN = 0) clears nothing, as written.

Q5. The brief's closed form of the walk ("for `we > 0`: `max(0, we - d)`")
with `d = N - ce - [Ae == +1]` can be negative when the cell end is not in
the cycle; `max(0, we - d)` would then exceed `we`. Reading taken (CF-1's
"walk steps ... Only the visits with index at most N - 1 belong to this
cycle"): steps = `min(We, max(d, 0))`, so `RWLK = We - max(d, 0)` floored at
0. Not a SEMANTICS question; checked by the ERX-12 random-state test.
