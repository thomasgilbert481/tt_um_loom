# D-037 spec review trail: the Ethernet receiver (SEMANTICS 6.13)

The receiver's spec, `docs/SEMANTICS.md` section 6.13, was written as a
series of drafts before any model or RTL existed. Each round went the same
way: an agent wrote a draft; a different model, Fable 5.2, reviewed it on
its own (reading the draft and its evidence, and in most rounds running
its own simulations); then an agent answered every finding and wrote the
next draft. The review sorted its findings into **must-fix** (the text is
wrong, ambiguous enough that a model and an RTL written from it could
differ, or claims more than the evidence), **should-fix** and **notes**.

The reviews and the answers were working files of the agents and are not
in the repository. This page summarises them. Every count below is the
count the review itself states. Only two drafts are in the repository:
draft 0.11 (commit 4581c35, 2026-12-04, the gate 1 docs commit) and
draft 0.12 (commit be7f449, 2026-12-04), which is the text the model and
the RTL were built from. Earlier drafts exist only in the agents' files.

The serializer's review, by contrast, is copied whole in
[`d036-spec-review.md`](d036-spec-review.md).

## Summary

| Round | Date | Draft reviewed | Must-fix | Should-fix | Notes | Answered in |
|---|---|---|---|---|---|---|
| 1 | 2026-11-29 | 0.1 | 4 | 12 | 10 | 0.2 (most items accepted, not yet written in) |
| 2 | 2026-11-30 | 0.4 | 5 | 11 | 9 | 0.5 |
| 3 | 2026-11-30 | 0.6 | 5 | 12 | 9 | 0.7 |
| 4 | 2026-12-01 | 0.8 | 2 | 8 | 8 | 0.9 |
| 5 | 2026-12-01 to 12-02 | 0.9 | 1 | 7 | 8 | 0.10 |
| 6 | 2026-12-02 | 0.10 | 1 | 7 | 7 | 0.11 |
| 7 | 2026-12-02 | 0.11 | 1 (text only) | 5 | 5 | 0.11, text pass |
| 8 | 2026-12-04 | 0.12 | 4 (text only) | 8 | 8 | 0.12, before commit be7f449 |
| | | **all** | **23** | **70** | **64** | |

**Seven or eight.** The sources show eight Fable 5.2 reviews of 6.13.
`docs/DECISIONS.md` (D-037, Outcome) and `docs/ETHERNET.md` say "seven
reviews" and "19 must-fix": that count is rounds 2 to 8 (5 + 5 + 2 + 1 +
1 + 1 + 4 = 19). It leaves out round 1, the review of draft 0.1, whose
first finding stopped that design (below). With round 1 there are eight
reviews and 23 must-fix findings.

Every must-fix finding was answered. In rounds 2 to 8 every one was
applied in the next draft. In round 1 all four were accepted, but the
first one ended that design, so most of the text changes waited for the
next design.

Terms used below: **jitter** is how far each line crossing is from where
it should be; the shapes are **uniform** (anywhere in +-J), **two-level**
(at +J or -J) and **duty-cycle distortion** (rising crossings late,
falling early). **13.5 ns** is the jitter 802.3 clause 14.3.1.3.1 lets the
front end pass to the decoder; it is the receiver's target, not a
conformance claim (`docs/ETHERNET.md`, Limits). A **corner** is one
setting of the board's clock duty, delay-tap error and clock rate. A
**change of sender** (or change of rate) is a run of frames from one
sender followed by frames from another whose clock is up to 400 ppm away.

## Round 1: draft 0.1 (2026-11-29)

Draft 0.1 sampled the line on both clock edges, with four samples a clock
when a delayed copy of the line was used (`QUAD = 1`).

Found: 4 must-fix, 12 should-fix, 10 notes.

- MF-1: the design does not hold 13.5 ns. The tolerance table was a
  static bound for a sampling phase that never moves, but the loop moves
  it; the author's check had used clock phases 0 to 3.3 ns of 25 ns. Over
  all phases the reviewer's transcription lost frames at the claimed
  limits in both modes.
- MF-2: the order of the rules inside one sample step was not stated.
- MF-3: "the rest of this sample is skipped" left a register and the
  false-start case open.
- MF-4: in the hunt phase the carrier was tested at the very sample where
  the line crosses zero.

What changed: every item was accepted. The author did MF-1 first and
confirmed it: about 25 loop variants were tried over every clock phase,
three jitter shapes and several delay and duty settings, and none held
13.5 ns for every shape at four samples a clock. As instructed, the
author stopped there; the other items were accepted with their changes
named, and some were already in the author's simulation, but most were
not yet written into the text (draft 0.2). The decision went to Thomas.
On 2026-11-30 he chose to build the receiver and improve it to meet
13.5 ns rather than claim less (`docs/DECISIONS.md`, D-037). The design later moved to
eight samples a clock from the board's delay-line taps (`OCT = 1`, from
draft 0.6), keeping four as `OCT = 0`.

## Round 2: draft 0.4 (2026-11-30)

The reviewer ran its own harness: a run of frames from one sender through
one receiver from reset, counting every frame, so the loop's frequency
term starts wherever the frames before left it.

Found: 5 must-fix, 11 should-fix, 9 notes. The rules of 6.13.3 to 6.13.6
were "in good shape"; the problems were in the claims.

- MF-1: the frequency vote read bits 12 to 14 of a 12-bit register for
  some settings; sign extension and zero fill disagree.
- MF-2: the margin formula was called a bound for any receiver; it bounds
  only this kind. Two other decoders on the same samples did better on
  some shapes and worse on others.
- MF-3: the frequency term does not settle at the sender's rate (it ended
  between -12 % and +37 % of it), and the "learnt" rows were measured from
  a preset state the receiver never reaches.
- MF-4: "with matched clocks it does" was a statement of conformance.
- MF-5: the claim's limits were "0 of 400 frames" limits, while gate 5
  would test on 25,000.

What changed (draft 0.5): no item was rejected; all were applied. The
vote was rewritten from the 12 stored bits with a table. The bound became
"for this kind of receiver". The learnt rows were measured again from the
state 40 real frames leave. The conformance sentence went. The claim gave
its frame count and a loss rate. The rate-hold bit was renamed `FOFF`
because `HOLD` already named a serializer register. The synthesis the
reviewer asked for (size and longest path) was deferred to gate 2.

## Round 3: draft 0.6 (2026-11-30)

Draft 0.6 brought eight samples a clock, a lock on the midrange of the
crossings, and a closed form (6.13.5a) that does a whole clock of samples
in one step, for the RTL.

Found: 5 must-fix, 12 should-fix, 9 notes. The sample-by-sample rules
were sound.

- MF-1: the closed form did not equal the sample rules as written: one
  wrong sentence and three gaps. Code written from the literal text gave
  109 and 32 mismatches in 200,000 states at `OCT = 1`. The author's own
  checking script handled those cases, so its log checked the script, not
  the text.
- MF-2: the timing and cell-count figures quoted were for an earlier loop
  without the midrange lock or the walk; 6.13.5a had not been synthesised.
- MF-3: "meets the +-13.5 ns 802.3 clause 14 asks" was back, the
  conformance sentence round 2 removed.
- MF-4: after a change of sender, with the frequency term on (the reset
  default), the receiver lost first frames at 13.5 ns: two-level jitter 31
  of 8,000, duty-cycle 23, uniform 0. The claim had no "one sender"
  condition.
- MF-5: two formal properties were not stated so that a proof would mean
  what the text wanted.

What changed (draft 0.7): all applied. 6.13.5a was rewritten whole, and
three further gaps were found while doing it. The closed form and the
sample rules were then each transcribed into code from the text alone,
by separate scripts, and compared on random states; each of MF-1's wrong
readings, put back, was caught. "Meets" was replaced by "lost no frame
at". For MF-4 seven rules were tried; the one chosen drops a quarter of
the frequency term at every lock. A new invariant property (ERX-10) was
added for the formal proof.

## Round 4: draft 0.8 (2026-12-01)

Found: 2 must-fix, 8 should-fix, 8 notes.

- MF-1: every sweep had used random payloads. The block detector of the
  data phase fails on long runs of equal bits under duty-cycle
  distortion. Frames to the broadcast address (48 equal bits) lost 214 of
  4,000 at 13.5 ns over ten corners; frames padded with 46 zero octets
  were all lost at 12 ns and above. Uniform and two-level jitter were not
  affected.
- MF-2: the text still said 802.3 clause 14.3.1.3.1 was unread, though an
  earlier agent had read it: the decoder's own test is in 7.5.2.2, at
  18 ns. Draft 0.8 lost 12 of 4,000 there.

Also checked clean: an independent transcription of the sample rules
equalled the author's on 400,000 states a mode; the tables matched their
logs; 1,518-octet frames lost 0 of 480 a point.

What changed (draft 0.9): both applied. A learned duty-cycle offset
register (`RDO`) corrects blocks of one crossing direction, and the
frequency vote saturates. Every table now says which payloads it covers
(random, or mixed: broadcast, zero-padded, all ones, all zeros). A new
paragraph, "What 802.3 asks", states the 7.5.2.2 figures and forbids the
words "conforms", "compliant" and "meets 14.3.1.3.1".

## Round 5: draft 0.9 (2026-12-01, finished 00:04 on 12-02)

Found: 1 must-fix, 7 should-fix, 8 notes.

- MF-1: the "mirrored sender" result (a sender whose pulse-width
  distortion has the opposite sign) had never been measured: the run had
  flipped the sampling clock's duty, not the line. On a line that was
  really mirrored, draft 0.9 at 13.5 ns lost 120 of 800 mixed frames and
  440 to 760 of 800 broadcast-only frames, which never recovered. Gate
  5's grid could not see it, because its change of sender changed only
  the rate.

What changed (draft 0.10): the false sentence was removed and the
mis-labelled runs were named for what they were. The design changed:
`RDO` is now loaded at every lock from the frame's own preamble, so it is
not carried from one sender to the next. `RDO` became 9 bits with no
clamp (should-fix 1), its update is rounded (should-fix 2), and a new
property says when it may change (ERX-13, should-fix 3).

## Round 6: draft 0.10 (2026-12-02)

Found: 1 must-fix, 7 should-fix, 7 notes.

- MF-1: the offset load trusted 12 crossings a direction. On a two-level
  line about 1 preamble in 1,024 has every crossing of one direction at
  the same limit; `RDO` then loads about 70 counts wrong, and a frame of
  equal bits never corrects it. Such an all-ones frame was lost about one
  time in five at 13.5 ns and two in five at 14.0 ns. Draft 0.9 had not
  had this failure.
- Should-fix 7: every corner had used the same random seeds, so a "4,000
  frame" point held 400 different sequences and a 250,000-frame line
  25,000.

What changed (draft 0.11): a new load rule. At each lock `RDO` takes the
smaller (nearer zero) of the two direction differences, or zero when
they disagree in sign (`minmod`). The one-direction branch, which could
not fire, was removed. From then on each corner had its own seeds.

## Round 7: draft 0.11 (2026-12-02)

Found: 1 must-fix (wording only), 5 should-fix, 5 notes. No rule change
was asked for, and the reviewer found no cycle on which a model and an
RTL written from the text would differ.

- MF-1: the sentence "the minmod takes the true one" is false when a real
  pulse-width offset and two-level jitter come together and the one-sided
  preamble opposes the offset (about 1 frame in 2,048). Forced onto such
  frames, draft 0.11 lost more than draft 0.10 on some lines. The
  reviewer's estimate: about 2 in 100,000 frames of equal octets on a line
  with 6.75 ns of each.

What changed (draft 0.11, text pass, same day): the sentence was
corrected, the forced-event figures given for both drafts, and the case
disclosed as a limit (the "second disclosed limit" in `docs/ETHERNET.md`).
Should-fix 1 restored a missing condition in ERX-10. No normative rule
changed. This text, with the gate 5 rows, became SEMANTICS 6.13 at
commit 4581c35.

## Round 8: draft 0.12 (2026-12-04)

Draft 0.12 amends 0.11 after its full jitter grid lost 3 frames at
14.0 ns: the frequency term is halved at every lock, a block at the edge
of the SFD window votes, and the end word gains a `LONG` bit. The
reviewer read the change against the committed 6.13 and the logs; it ran
no simulation.

Found: 4 must-fix (all wording), 8 should-fix, 8 notes. The three rule
changes were stated the same way everywhere and agreed with the model the
figures came from.

- MF-1: a lock and an `ERX_CTRL` write at the same clock edge: two
  sentences could be read as "the frequency term is halved" or "is not".
- MF-2: a new walk-step sentence in 6.13.5a dropped a condition and
  contradicted the rule two sentences above it.
- MF-3: the frequency-term figures given for the halving were not the
  cited logs' figures.
- MF-4: the quoted claim named the remaining two-level loss at 14.0 ns
  but not the two uniform-jitter frames the previous draft lost there.

What changed: all four must-fix items, every should-fix item and three
notes were applied as wording; no rule or count changed. The result was
committed as draft 0.12 at be7f449, the spec the model
(`tools/loomsim/erx.py`) and the RTL (`src/loom_erx.v`) implement.

## What the rounds caught

Several must-fix findings were failures of the design or of its
evidence, not of wording. These five changed the receiver:

| Round | Finding | Led to |
|---|---|---|
| 1 | the dual-edge loop does not hold 13.5 ns | eight samples a clock from the board's delay line |
| 3 | first frames lost after a change of sender | draft 0.7 dropped a quarter of the frequency term at every lock; draft 0.8 changed the loop and removed it; draft 0.12 halves the term at every lock |
| 4 | broadcast and zero-padded frames lost under duty-cycle distortion | the learned offset `RDO`; mixed payloads on every later grid line |
| 5 | the mirrored-sender test had not tested the line | `RDO` loaded from each frame's own preamble |
| 6 | one preamble in 1,024 loads `RDO` wrong | the nearer-zero (`minmod`) load |

The jitter-grid results of each draft are in
[`d037-grid.md`](d037-grid.md).
