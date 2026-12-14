# How AI was used

The competition asks every entry to describe how AI was used. This page
is that description, and the long form of
`docs/VERIFICATION_REPORT.md` section 8 (`docs/reviews/m3-review.md` Q6).
Every date and commit below is from `docs/PLAN.md`'s session log, `git log`
or `docs/BUGS.md`, unless a line names another source. Written 2026-11-02
and completed 2026-11-07. The sections on Thomas's share, scale, prompts
and the AI judge were added 2026-11-08. Later events were added as they
happened; the last update is 2026-12-13 (the receiver pointer below and
the `--strict` staged-edge change; the commit count was last brought up
to date on 2026-12-07).

In one paragraph: Claude models wrote almost all of Loom (architecture,
RTL, golden model, assembler, tests, formal properties, firmware and
documents), as one director session per working session plus background
agents with written briefs. Thomas Gilbert owns the project and made the
calls listed below. The risk that one AI's misreading lands in both a
design and its check was handled by separating authors (METH-1), by
writing every disagreement down, and by checks that do not depend on
either author (formal proofs, mutation testing, gate-level runs).

## Who did what

Loom is a solo entry (D-013). Thomas Gilbert owns it: he made the owner's
calls, and every commit and push went through his GitHub account. Almost
all of the design, code, tests and documents were written by Claude models
working as a director session plus background agents:

- **Fable 5.1, 2026-09-14 to 2026-09-17:** architecture v0.1, plan,
  verification plan, host protocol, decision log, ISA seed and `CLAUDE.md`;
  the cmos5l facts sheet from primary sources (a research agent on Opus);
  then `docs/SEMANTICS.md`, the cycle-exact contract, and `tools/loomisa`
  (97a508a). Fable also wrote the M2 review (2026-09-22) and directed slice
  A (2026-09-22).
- **Opus 5, from 2026-09-18:** implementation as director and agents: the
  co-simulation, the SRAM macro in the core (D-020, D-021), the first macro
  hardenings, formal (`formal/`, 2026-09-20), the L3 firmware tests on the
  RTL.
- **Opus 5.5, from 2026-09-23:** director: slice B, the deadline checker
  fix (T-1), BUGS 11, 8x4, the v3 demo-board host port, the M3 review, and
  the D-035 batches written after the hardware was complete.
- **Thomas's calls:** solo (D-013), no FPGA (D-024), D-028 delegated
  ("proceed based off your best judgement"), no slice C (D-032), the 8x4
  move (D-034), D-035 ("whatever you think will win", 2026-10-11), the
  Ethernet hardware and the held freeze (D-036, 2026-11-08), and every
  email and Discord post, which he sent himself.

## What Thomas did himself, and what he did not

Said plainly: the delegation was close to total. Thomas wrote no RTL, no
model, no assembler code, no test and no firmware program; in particular,
none of the programs written after the hardware was complete. No line
in the repository is recorded as written or edited by him, and the
sources do not record a file he reviewed line by line or an agent output
he rejected. `git log` cannot show the split either way: all 466 commits
on this branch (2026-09-17 to 2026-12-07, ca3fa39) are under his account, because
the director session commits as him and his standing rule forbids AI
attribution trailers. So git authorship is not evidence of hand work.

What he did, each with its date and source:

- **Scope and owner's calls.** Solo entry (D-013, 2026-09-15). No FPGA
  (D-024, 2026-09-21). D-028 delegated the same day it was proposed
  (2026-09-22, "proceed based off your best judgement"), with the other
  two open calls of the M2 review (PLAN, 2026-09-22). No slice C, so the
  hardware is complete (D-032, 2026-09-27). The M3 review was done at his
  request (PLAN, 2026-09-28).
- **The 8x4 call.** He said yes to the trial hardening at 8x4 on a branch
  (PLAN, 2026-09-28, run 36427897067), then on 2026-10-06 said to treat
  8x4 as confirmed (D-034, adopted that day).
- **Bug and batch go-aheads.** BUGS 11 was fixed at his go-ahead (PLAN,
  2026-10-05 to 2026-10-06). He approved D-035, the post-hardware
  firmware, on 2026-10-11 ("whatever you think will win", "close all
  gaps"; quoted in the director's handoff notes). He chose DShot600, DMX512 and Wiegand for the second batch
  (PLAN, 2026-10-28).
- **The nightly routine.** On 2026-11-02 he asked to "win the
  competition" and to "keep it hidden for now", which set the rule "push
  firmware only": firmware, models and tests go to `main`, the prose stays
  on an unpushed branch until he publishes it (handoff notes). He resumed
  the cut-off fourth night by hand at 16:50 on 2026-11-06, and on
  2026-11-07 asked for a daytime session ("start working now given
  timeline"; both in the night log).
- **Outward-facing acts.** He submitted the sign-up form and sent the
  first Jane Street email (2026-09-17) and the follow-up (2026-09-28),
  and the repository was published through his account at his request
  (PLAN, 2026-09-17). He sends every email and Discord post himself; the
  sessions only draft them.
- **Runs only he can start.** The director's own `gh workflow run` is
  refused, so a hardening started by hand is his. The final `gds` run on
  the freeze commit was planned as his for 2026-11-08 (PLAN, M4). D-036
  moved the freeze: the `gds` run on the merged `main` (060094f, run
  43388136956) was started by the director's push of the merge, which
  Thomas had approved. The freeze was not declared by Thomas himself: on
  2026-11-17 he delegated the open Loom calls, and the director declared
  the freeze on 060094f's design that day (night log, 2026-11-17).
  The ttihp27a hardening that replaced it (19a5513, a `src/config.json`
  change Thomas approved on 2026-11-18) was tried on two branches, and the
  passing one was fast-forwarded onto `main` by the director. Its `gds`
  run 44475555796 reached the 6 h job limit once; Thomas chose to rerun it
  unchanged, the director ran `gh run rerun` at his word, and attempt 2
  passed. The submission hash moved from 060094f to 19a5513 on
  2026-11-21, with the same RTL (night log, 2026-11-17/18 and 2026-11-21).
- **The standard.** Thomas obtained IEEE 802.3-2022 when the agents could
  not read it, and the Ethernet figures were checked against his copy
  (069eea9).

The restricted-reading trial of 2026-11-07 (W-067, `docs/FLEXIBILITY.md`,
last section) does not change this. It shows that an agent allowed to
read only the porting guide, the capability page, the ISA, SEMANTICS and
the assembler README wrote X10 transmit and receive in 19 and 18 minutes
and logged 13 points of friction. It does not show that a person can: the
author was still an AI agent, the reading rule was an instruction that
nothing enforced, and the log of what it opened is its own. A program
written by a person outside the agent loop is listed for Thomas and has
not been done.

## How the work was split, and why

The first integration (2026-09-17) set the pattern: four Opus agents in
parallel, each confined to its own paths: the golden model
(`tools/loomsim`), the assembler (`tools/loomasm`), the M1 RTL (`src/`,
`test/`) and the SRAM smoke test. The director integrated, reviewed and
committed (assembler d39a5c8, model d37b6a6, RTL 03a1bca); the agents'
21 spec questions were resolved into SEMANTICS and two decisions (D-016,
D-017).

## METH-1: keeping the model and the RTL independent

The risk with one AI writing both a design and its reference model is that
the same misreading lands in both, and every comparison passes. Loom's
rule (VERIFICATION.md L8, METH-1) is that the golden model and the RTL are
written from `docs/SEMANTICS.md`, in separate agents, never from each
other. In practice:

- separate agents with briefs that forbade reading the other side's code
  (2026-09-17; slice A on 2026-09-22, where both agents wrote from
  SEMANTICS 6.9.1 and their spec-question readings agreed everywhere they
  overlapped);
- spec questions written to files (`docs/spec-questions/`) and closed by a
  ruling that quotes or amends SEMANTICS, never by looking at the other
  implementation;
- lockstep co-simulation of RTL against model on constrained-random
  programs, with the rule that every divergence is decided by quoting
  SEMANTICS and logged in `docs/BUGS.md`;
- formal properties and the mutation tool written from the spec, not from
  the RTL;
- for firmware, protocol models in `tools/protomodels/` written from the
  protocol's standard, never from the firmware, and test expectations taken
  from the standard and SEMANTICS, never from what a backend does.

## What went wrong in the method

The method had real failures, and they are part of the result:

- **A checker trusted too far (T-1).** The assembler's deadline checker,
  written by an AI from the same contract as everything else, had an
  unsound rule after `SETD` (BUGS 7), and it hid real timing faults in
  three shipped programs (BUGS 8 to 10). No test found it: a firmware
  author's question about a timing it could not explain did. The rule,
  the three programs and an edge-by-edge test for each were fixed
  together.
- **Harnesses that went stale.** Formal harnesses F-6 and F-7 stopped
  matching the design when slice B added state, and had to be redone.
- **A gap in the mutation ladder.** The last surviving mutant had never
  been run against `test_mem`.
- **A test bug only the gate level showed** (BUGS 4).
- **Red CI left standing.** The lint workflow was red from 950cafd to
  c5e7ca1.
- **A review that was not independent.** The M3 review was done in the
  directing session, so it shares that session's blind spots.
- **Agents fail in practical ways.** They stall after one to two hours,
  hit output limits when one response tries to hold a whole file, and
  die when the laptop sleeps (2026-09-29, and 2026-11-04, when WSL then
  refused new sessions for most of a day). The briefs were rewritten
  around this: `PROGRESS.md` first, one step at a time, no tool call over
  about 120 lines, so any later session can resume from the first
  unchecked step.
- **Agents sharing one machine.** One agent's `pkill -f pytest` killed the
  director's check (2026-11-05); the rule is now never to kill by
  pattern. Agents read the clock from a shell that prints UTC and stopped
  early until the rule said to read Eastern time from PowerShell.
- **Per-item checks missed a whole-suite clash.** On 2026-11-07 two
  scenarios in different modules had the same name; each item passed its
  own module on both backends, and only CI's full RTL run, which loads
  every module, refused it. Fixed in e370a14; the director now checks
  scenario names across all modules before pushing.
- **Two directors at once.** On 2026-11-07 a director session from the
  night before resumed while the scheduled night's session was running,
  and both began integrating the same six items. The second noticed the
  first's commits in `main`, and they split the work by message.
- **A soundness gap found by a judge-style agent.** On 2026-11-19 a fresh
  agent playing a judge wrote a 74HC595 display driver from
  `firmware/PORTING.md` and `docs/TRY_IT.md` alone, 303 s from opening
  the guide to RTL green. That time comes from the director's night log
  entry of 2026-11-19, not from a log of the trial: none is in the
  working scratch directory. Its program passed `--strict`, yet a staged
  `SETP ... D` edge landed 1 to 3 clocks late. The checker counts the
  slot grid's 3-clock grace as "met", but a staged write is exact only if
  the `WAITD` that sets its deadline has committed by the tick. No test
  had found this. The answer is a new check, `loomasm --staged-edges`
  (W-124, main b4167f8): an edge can land up to `5 - slack` clocks late.
  It flagged 19 shipped programs, so at first it was a warning and off
  by default. Since W-208 `--strict` runs it and makes it an error
  unless the thread declares `.staged_late N, "<reason>"`; the 19
  programs each carry one.
  Measured on the golden model (W-125), of the nine flagged up to
  5 clocks, five put every edge on its tick; `i2s_tx` and `pdm_rx` are a
  constant 3 or 4 clocks late, as their headers said and within their
  tolerances; `xy2_ctrl` at 2 MHz is 1 to 5 clocks late, inside its
  test's band, and its header now says so (main 5034737). The judge's
  port is in the tree as `hc595_seg7` (W-126).

## The Ethernet serializer (D-036, 2026-11-08 to 2026-11-13)

The one hardware change after the hardware was declared complete. Thomas
made the call on 2026-11-08: he held the freeze that was due that day,
asked for a cost study (W-114), then overruled its recommendation of no
change ("we have till january") and set 10 Mbit Ethernet as a goal, with
fdd16ef kept as the fallback. He approved every recommendation in the
spec's question list the same day. The method, in order:

1. **Spec first, and reviewed by a different model.** An Opus 5.5 agent
   (W-115) wrote the serializer's contract before any code. A Fable 5.1
   session reviewed it cold and found 4 must-fix and 12 should-fix
   problems; all were applied in v2 before the spec entered
   `docs/SEMANTICS.md` 6.12 (W-116).
2. **Model and RTL by separate agents.** W-117 wrote the golden model and
   W-118 the RTL, at the same time, in separate worktrees, each forbidden
   to open the other's code. Questions went to files and were ruled from
   the text of 6.12 (rulings f24edbd), not by comparing implementations.
3. **Co-simulation** (W-119): the random generator learned to drive the
   serializer; 200 seeds compared RTL and model every clock with no
   divergence.
4. **Formal** (W-120): ETX-1 to ETX-5 proved, ISO-1 and the scheduler
   properties re-proved with the block in.
5. **Mutation** (W-122): 368 mutants, all killed or justified.
6. **Firmware against an independent receiver** (W-121): `eth_tx`, checked
   by a reference receiver written from IEEE 802.3, not from 6.12.
7. **Gate level** on the first hardening's netlist (2026-11-12/13).

What went wrong, said plainly:

- **The standard was not readable at first.** IEEE's site refused the
  spec agent (HTTP 418) and a secondary source was blocked, so the TP_IDL
  timing and the clock tolerance went into 6.12 marked "from memory,
  check". They were checked against IEEE 802.3-2022 afterwards (069eea9);
  until then the spec carried figures nobody had read.
- **One proof does not close as written.** ETX-3 with the clock divider
  left free stalled every engine tried. It is proved as 16 cases, one per
  divider value, which covers every frame but is not one proof.
- **Stale generated files turned CI red.** The formal job failed on eth
  because generated properties were not regenerated after the ISA version
  changed; every proof itself passed (fixed in 4cd3ce2).
- **CI's gate-level job never tested the new netlist.** It could not
  download its simulator. The netlist was run locally instead, and three
  of the five Ethernet chip tests turned out not to simulate on any
  netlist, because they compared against an RTL-only reference instance.
  This is fixed. In CI's gate-level run 44235579436 (2026-11-18) all five
  simulate the frame and judge it at the pads. On the submitted netlist
  (19a5513) all five, and `eth_tx`, passed with typical-corner cell
  delays (`docs/VERIFICATION.md`, L5).
- **An agent's log had invented times.** W-121 first wrote its log times
  as estimates and later corrected them; the rule to read the clock
  before writing a time was already in the brief.
- **The CI test job is near GitHub's limit.** With the serializer's tests
  the job took 4 h 45 min of six hours on branch `eth`.

## The receiver (D-037, from 2026-11-29): not in the submitted design

A 10BASE-T receiver was designed and checked from 2026-11-29 on branch
`erx`. It is not in the submitted design (19a5513) and becomes part of
the entry only if its build, gate-level and packaging gates pass by
2026-12-20 (D-037). The same method was used as for the serializer:
Thomas set the goal and made the calls that shaped it (build the
receiver to meet the standard's 13.5 ns jitter, Q13; a stricter pass
rule with zero frames lost, Q15; building on the Hazel cluster, and the
question to the organisers about a locally built GDS); a director
session ran the gates; separate agents wrote the model and the RTL
(METH-1); and a different model reviewed the spec seven times. Who did
what, phase by phase, is in `docs/writeup/ETHERNET_RX_DRAFT.md`, "How AI
was used for the receiver", which moves here if the receiver is adopted.

## Reprogramming for protocols it was not designed for

After the hardware was complete (D-032), D-035 asked AI agents to write
firmware for protocols in no design document, under the same rules. Each
agent got a brief and shared rules (`fw6_common`, `fw7_common`), worked in
its own worktree, and was not allowed to change the hardware, the
assembler or the model. Until D-036 the director changed the assembler
once after the hardware was complete: 366d8c5 (2026-10-11) added pin
overrides so the programs build for the Pmod pinouts, and `src/`,
`info.yaml`, `macro/` and the golden model did not change after
2026-10-06 (e52759a, the BUGS 11 fix; fdd16ef, the 8x4 move). D-036
changed all four on purpose for the Ethernet serializer: the spec
(14026d6), the golden model (f73a76d) and the RTL (2ef9be2), merged into
`main` as 060094f on 2026-11-13. The post-hardware programs were written
before it, on fdd16ef, and re-run unchanged after it. `docs/FLEXIBILITY.md` gives the times: about an
hour per program in the first batch (2026-10-11), about twenty minutes in
the second (2026-10-28). The director reviewed each program, decided the
agents' open questions in the program header, re-verified it in `main` on
both backends, and committed it. From 2026-11-02 a nightly routine works a
ranked backlog the same way.

The nightly routine, as it ran from 2026-11-02:

- A scheduled director session starts at about 23:00 Eastern and launches
  no new work after 06:15. It keeps a ranked backlog: each item has a
  judging criterion it serves, an estimate and a one-line reason, and
  protocols are chosen by a grep showing they appear in no design
  document.
- Once a week a fresh agent reads the entry as a judge would. The
  section "The weekly AI judge" below says how it is briefed and what it
  changed.
- Up to six background agents work at once, one item each, in their own
  git worktree, from a brief (archived unchanged in
  [agent-briefs/](agent-briefs/)). They may not change `src/`,
  `info.yaml`, `macro/`, the assembler or the golden model, make no git
  state changes and never push.
- The director reviews each finished item (every timing must cite a
  source; it decides the agent's open questions and writes the decisions
  into the program header), copies the code into `main`, re-runs strict
  assembly, the module on both backends, the ISA check, both lints and
  the whole tools suite, and commits one item per commit. Each protocol
  then gets a gate-level scenario with cell delays.
- Nothing the agents write is taken on trust: the protocol models are
  written from the standard (or marked secondary, `docs/SOURCES.md`), and
  the agents' `QUESTIONS.md` files record every reading they had to make.

## The weekly AI judge

The entry was tuned against an AI reading of the judging criteria, and a
judge should know that. Once a week the nightly director launches one
fresh Opus agent. Its prompt is in the nightly task's instructions,
which live outside the repository;
[agent-briefs/JUDGE.md](agent-briefs/JUDGE.md) quotes that instruction
and the prompt of the 2026-11-08 pass as sent. The prompt gives it only the organisers' four judging
criteria, the write-up requirement and the path of the worktree. It tells
it to read the entry as a competition judge would, README first, to score
each criterion from 1 to 10 with reasons, and to list the five changes
that would raise the score most. It is not told what we think is strong
or weak. The director then re-ranks the backlog from its report and
writes down what changed (`BACKLOG.md` in the working scratch directory,
its change notes for each date).

That is not the whole brief from 2026-11-22 on. The briefs of the
2026-11-22 and 2026-11-24 passes also pointed the judge at the previous
pass's report and asked which of its findings were fixed. So those
passes are not independent: each reads the entry partly through the
last one's findings.

The passes so far, with the scores for flexibility, protocols
shown, architecture, and design and verification:

- **2026-11-02: 31 of 40** (8, 8, 7, 8). AI-use write-up "not met in
  full": the README had only a placeholder. Changes: new items for live
  reprogramming, MDIO, a capability table, a porting guide and the
  secondary-source caveats; the post-hardware four-at-once demo moved up;
  the AI-use write-up became the top documentation item; real hardware
  was listed as Thomas's call.
- **2026-11-07: 34 of 40** (9, 9, 7, 9). AI-use write-up 5 "as
  published". Changes: the README front-page rewrite moved above the
  protocol queue; a comparison with RP2040 PIO, TI PRU and XMOS xCORE was
  added; this page had to be finished and linked; a protocol written by a
  person outside the agent loop and the video were listed for Thomas. The
  restricted-reading trial (W-067) answered that point in part.
- **2026-11-08** (run late on 2026-11-07): **33 of 40** (9, 8, 7, 9).
  AI-use write-up 8. It found the counts in the README stale and said the
  public `main` alone, without this page, would score about 26 of 40.
  Changes: new items for protocol families, a counts script, a final pass
  on ARCHITECTURE.md, gate-level runs for the newest items and the wave
  scripts in the repository; fewer new protocols, only ones that need a
  new idiom. This section and the two after it answer its AI-use points.
- **2026-11-15: 34 of 40** (9, 9, 7, 9). AI-use write-up 8. It found
  stale counts and clock figures after the Ethernet merge and asked for
  the Ethernet evidence, a block diagram and the three Ethernet chip
  tests at gate level. All were done that week.
- **2026-11-22: 34 of 40** (9, 9, 7, 9). AI-use write-up 8. Since an
  organiser said judges may try a protocol of their own in simulation, it
  also scored how fast a stranger could write one from the docs alone:
  7 of 10. It found the README status still naming the 060094f build,
  stale gate-level counts, and a gap in the deadline checker (W-124: a
  staged pin edge can land up to 5 clocks late while `--strict` passes;
  now `loomasm --staged-edges`, on main b4167f8).

Two cautions. An AI judge is not a human judge: it shares the authors'
training and habits, so it may reward what an AI finds convincing and
miss what a person would object to. And because each pass also drove the
backlog, later scores partly measure how well the entry answered the
earlier passes, not only how good it is.

## Scale

Measured on 2026-11-08 by a script over the agents' `PROGRESS.md` files,
which log Eastern times (W-111 in the working scratch directory: script
`scale.py`, per-item table `scale_out.md`). It covers the post-hardware
items: the two D-035 batches and backlog items W-001 to W-101.

- **Items.** 88 have a scratch directory. 72 have a usable start and end
  time. 16 do not: two have no `PROGRESS.md`, 13 log clock times without
  a date, and one has a single time.
- **Agent wall-clock.** 120.8 hours over the 72, from the first logged
  time to the last in the same session. Median 78 minutes per item, from
  6 minutes (a documentation item) to 309 minutes. The first batch
  (2026-10-11) took 104 to 241 minutes per item, the second (2026-10-28)
  48 to 59. Waiting counts: an agent that waited for a long simulation, or
  for the director, is counted for the whole time.
- **Agents at once.** Up to six by rule. The logged intervals overlap
  seven deep at most, because an item counts until its last line.
- **Sessions.** The nightly routine ran five nights (2026-11-02 to
  2026-11-07) and one day session (2026-11-07, 10:36 to about 21:00)
  when these figures were taken, and has run nightly since (`docs/PLAN.md`). Before it, D-035 ran
  three nightly sessions (2026-10-24 to 2026-10-29) and one day session
  (2026-10-11). `docs/PLAN.md`'s session log has 34 director entries from
  2026-09-14 to 2026-11-07, some covering two days.
- **Commits.** 466 on this branch to 2026-12-07 (ca3fa39), on 52 dates
  (417 to 2026-11-24, 965f1ca, on 40 dates; 372 to 2026-11-14, 2151ec0,
  on 31 dates). Counted with `git rev-list --count` and the distinct
  author dates in `git log`. All are under Thomas's
  account (see above), so they measure the director's integrations, not
  a human share.

Not measured: the director sessions' own hours (the session log gives
dates, not times), the agent hours before the hardware was complete
(those scratch logs have no common time format), and tokens.

## Prompts

- **Post-hardware work.** The briefs are archived unchanged in
  [agent-briefs/](agent-briefs/): the shared rules, both D-035 batches and
  every backlog item with a brief (to W-058 on 2026-11-07, the rest on
  2026-11-08), the day and night addenda, and how the judge pass is
  briefed (`JUDGE.md`).
- **Core RTL and model work.** `docs/PLAN.md`'s session log records how
  it was prompted but not the prompts. On 2026-09-17 the director (Fable
  5.1) wrote `docs/SEMANTICS.md` itself, then launched four Opus agents,
  each confined to its own paths: the golden model, the assembler, the M1
  RTL and the SRAM smoke test. The model and RTL agents were told not to
  read each other's code, and to file spec questions in
  `docs/spec-questions/`. Slice A (2026-09-22) used the same split. The
  briefs of the 2026-09-17 agents were not kept. Those of later
  pre-hardware agents (slices A and B, co-simulation, formal, mutation,
  the ISO miter, firmware) survive in the working scratch directory but
  are not in the repository. The architecture and SEMANTICS were written
  in the director sessions themselves, and those conversations are not
  archived. We have not reconstructed any prompt.

## Bug ledger (METH-2)

`docs/BUGS.md` has 14 rows as of 2026-11-05. Counted from its "Found by"
column that night: a firmware author's question about the deadline
checker, 4 (BUGS 7, T-1, and the three faults it exposed, 8 to 10); review,
3 (BUGS 3, the RTL implementation review; 6, the ISO-1 miter's author; 13,
the review of the organisers' common settings); gate-level simulation, 2
(BUGS 2 and 4); lint, 1 (BUGS 1); formal, 1 (BUGS 5, PIN-1); mutation, 1
(BUGS 11); a protocol test, 1 (BUGS 12); an audit, 1 (BUGS 14, W-037).
Recounted on 2026-12-13 (branch `win`): still 14 rows, the last added
2026-11-03 (BUGS 14), so the counts above stand after the freeze
(19a5513, 2026-11-19). The late staged edge (W-124) was a gap in the
deadline checker, not a design bug; it is under "What went wrong in the
method", not in the ledger. The receiver's own findings on `erx` (two
RTL bugs found by its unit tests before the merge, and the formal
finding F-8) are in `docs/writeup/ETHERNET_RX_DRAFT.md`, "What the
checks found", not in this ledger.
Section 8 of `docs/VERIFICATION_REPORT.md` is the
short form of this page.
