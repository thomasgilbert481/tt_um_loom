# How AI was used

The competition asks every entry to describe how AI was used. This page
is that description, and the long form of
`docs/VERIFICATION_REPORT.md` section 8 (`docs/reviews/m3-review.md` Q6).
Every date and commit below is from `docs/PLAN.md`'s session log, `git log`
or `docs/BUGS.md`, unless a line names another source. Written 2026-11-02
and completed 2026-11-07. The sections on Thomas's share, scale, prompts
and the AI judge were added 2026-11-08. Later events were added as they
happened. The receiver's section was added on 2026-12-15, after it was
adopted (D-037). The update of 2026-12-19 added the section on the four
nights after the submission (2026-12-15/16 to 2026-12-18/19), the judge
passes to 2026-12-20, and the commit count. The last update is
2026-12-27 (state at `main` df71210): the section on the next six nights
(2026-12-19/20 to 2026-12-25/26) and the scale figures. A short section
on the night of 2026-12-27/28 was added on 2026-12-28. December's events are from
D-037 in `docs/DECISIONS.md`, the director's night log and the
receiver's records; where a line rests on a record outside the
repository, it says so.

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
  fix (T-1), BUGS 11, 8x4, the v3 demo-board host port, the M3 review,
  the D-035 batches written after the hardware was complete, the Ethernet
  serializer (D-036) and the receiver (D-037), as director and agents.
- **Fable 5.1 and 5.2 as reviewers:** a different model reviewed each
  Ethernet spec before any code (5.1 the serializer's, 5.2 the
  receiver's seven times) and the receiver's split ISO-1 proof.
- **Thomas's calls:** solo (D-013), no FPGA (D-024), D-028 delegated
  ("proceed based off your best judgement"), no slice C (D-032), the 8x4
  move (D-034), D-035 ("whatever you think will win", 2026-10-11), the
  Ethernet hardware and the held freeze (D-036, 2026-11-08), the
  receiver and its bar (D-037, 2026-11-29 and 11-30), building on the
  Hazel cluster, and every email and Discord post, which he sent himself,
  including the question to the organisers about a locally built GDS.

## What Thomas did himself, and what he did not

Said plainly: the delegation was close to total. Thomas wrote no RTL, no
model, no assembler code, no test and no firmware program; in particular,
none of the programs written after the hardware was complete. No line
in the repository is recorded as written or edited by him, and the
sources do not record a file he reviewed line by line or an agent output
he rejected. `git log` cannot show the split either way: all 679 commits
reachable from `main` at 77be7cf (2026-09-17 to 2026-12-19) are under his account, because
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
  on an unpushed branch until he publishes it (handoff notes); he chose
  to publish it on 2026-12-16 ("Yes, publish win"). He resumed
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
  2026-11-21, with the same RTL (night log, 2026-11-17/18 and 2026-11-21),
  and to main 033939f, with the receiver, on 2026-12-15 (section "The
  receiver"); 19a5513 is kept as the tag `fallback-19a5513`.
- **The standard.** Thomas obtained IEEE 802.3-2022 when the agents could
  not read it, and the Ethernet figures were checked against his copy
  (069eea9).
- **The receiver and the cluster (December).** He set the receiver as a
  goal on 2026-11-29, chose to build it to the standard's 13.5 ns rather
  than ship a narrower claim, and asked for the stricter pass rule (zero
  frames lost). He approved building on NC State's Hazel cluster and
  opened its login link himself for each working session; no job was
  submitted or collected while it was closed. He sent the organisers the question
  about a locally built GDS on 2026-12-12. Section "The receiver" has the
  rest.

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
  simulate the frame and judge it at the pads. On 19a5513's netlist
  all five, and `eth_tx`, passed with typical-corner cell
  delays (`docs/VERIFICATION.md`, L5).
- **An agent's log had invented times.** W-121 first wrote its log times
  as estimates and later corrected them; the rule to read the clock
  before writing a time was already in the brief.
- **The CI test job is near GitHub's limit.** With the serializer's tests
  the job took 4 h 45 min of six hours on branch `eth`.

## The receiver (D-037, 2026-11-29 to 2026-12-15)

The second hardware change after the hardware was declared complete, and
the largest piece of work in the project. It was adopted on 2026-12-15:
the submission, main 033939f, has it. What the receiver does is in
`docs/ETHERNET.md`; how the build was reached is in
`docs/ETHERNET_BUILD.md` and `hardening/README.md`.

**Who decided what.**

- Thomas set the goal on 2026-11-29 ("lets aim for that hardware change
  to get tx and rx") and switched the nightly routine from new protocols
  to the receiver's eight gates the same day. He made the two calls that
  shaped it on 2026-11-30: build it, improved until it meets the
  standard's 13.5 ns of jitter, rather than ship a narrower claim; and a
  stricter pass rule, zero frames lost in the jitter grid ("Make it
  stricter").
- He approved building on NC State's Hazel cluster (2026-12-04), chose
  to run four build settings at once with a 30 h limit (2026-12-09), said
  go ahead on diagnosing the routing failure and launching the next
  builds (2026-12-12), and opened the cluster link for each session,
  including after his finals (2026-12-14, 12-15).
- He emailed the organisers on 2026-12-12, from a draft an agent wrote,
  to ask whether a GDS hardened off GitHub would be accepted. They
  answered yes on 2026-12-13, with conditions (D-037, amendment of
  2026-12-14). He agreed to rewrite gates 6 and 8 for that route and to
  start the packaging dry run.
- The nightly director session (a scheduled Claude session) ran every
  gate, wrote each agent's brief, collected the cluster jobs, and made
  the rulings the records mark as its own: that gate 5 passes at 13.5 ns
  with the 14.0 ns loss disclosed (2026-12-07), and, on 2026-12-14, to
  keep the routing of the one build that routed clean and close timing
  with a sign-off-only false path, once that path was proved false. It
  made that call under Thomas's standing delegation of the open Loom
  calls (2026-11-17). It merged the receiver into `main` and pushed on
  2026-12-15, because every gate had passed, which is the rule Thomas
  set in D-037.
- Agents, each with its own brief, wrote the study's sweeps, the spec
  drafts, the golden model, the RTL, the co-simulation line source, the
  formal properties and the split ISO-1 proof, the mutation runs, the
  firmware and its reference transmitter, the build variants and their
  diagnosis, the estimate of GitHub's build time, the false-path proof,
  the packaging, and this write-up's drafts. The director reviewed each
  result before it reached the branch.
- A different model, Fable 5.2, reviewed the spec seven times (19
  must-fix problems, all applied) and reviewed the split ISO-1 proof
  (sound, no must-fix). These are the independent reviews; the director
  and the agents are the same family of model.

**The method** was the serializer's: spec first, model and RTL by
separate agents that could not read each other (METH-1), then checks
that trust neither. The evidence by gate is in D-037's Outcome and in
`docs/VERIFICATION.md`, layer by layer.

**Where the AI was wrong, and what caught it.** From D-037, the
receiver's records and the night log:

- **The first study's numbers were wrong.** Its first jitter margin was
  wrong, and when redone the same night the design did not close at all
  with two samples a clock. The fix, eight samples a clock from a board
  delay line, came from that failure.
- **Sweeps that missed what reviews found.** Every sweep before one
  review used random payloads; the reviewer tried a broadcast address
  and zero padding, and the draft lost frames on both. A later sweep
  reported that a sender with mirrored distortion lost nothing; the next
  review found the sweep's switch had flipped the sampler's duty, not
  the line's, so the test did not test what it said. Really mirrored,
  that draft lost most broadcast frames. A third review showed that the
  rule for learning the duty-cycle offset went wrong on 1 preamble in
  1,024. Each led to a design change.
- **A draft that failed its own gate.** One draft failed the 14.0 ns
  line and its timing estimate; the full grid on a later draft lost 3
  frames at 14.0 ns, of which two were fixed and one is the disclosed
  limit.
- **The RTL.** The RTL agent's own unit tests found 2 RTL bugs before
  the merge. Formal found a state where the RTL and the spec differed
  (finding F-8); the state is unreachable, and the invariant that says so
  (ERX-10A) is now in the spec and proved.
- **The test bench.** The first co-simulation run stopped on a bug in
  the agent-written line source, not in the design.
- **The build plan.** D-037's gate 6 was first written for a build on
  GitHub, with a local build tried beside it; the first runs on GitHub were cancelled at six hours, and the
  estimate is about 16.4 h. Several build settings chosen by the
  director missed timing or did not finish routing; the replay of the
  failing steps found that the flow's own wire-load estimate was 1.6 to
  2.4 times too low and that a routing failure came from stale routing
  guides, both tool behaviour rather than design faults
  (`docs/ETHERNET_BUILD.md`).
- **The write-up lagged the chip.** After the merge, the README, the
  datasheet, this page and others still said that 19a5513 was the
  submission and that Loom could not receive. The weekly AI judge pass of
  2026-12-15 found it, and the pages were rewritten from the run records.

These findings were made and fixed on the receiver's branch before the
merge, so they are not rows in `docs/BUGS.md`, which records bugs found
on `main` (see "Bug ledger" below).

## After the submission: four nights of firmware (2026-12-15/16 to 2026-12-18/19)

The chip did not change. Every night the director session checked that
the netlist, GDS and LEF on `main` still had the submitted SHA-256
values, and they did. The work was firmware, gate-level runs and the
write-up. From `docs/PLAN.md`'s session log, `git log` and the night
log:

**What AI agents did.**

- **New firmware.** 48 programs were added on the submitted RTL
  (README.md, Counts table), for 28 protocols Loom was not designed for
  (102 protocols after the first of the four nights, 126 after the
  last; `docs/PLAN.md`). By night: 7 programs for CRSF, an S/PDIF
  receiver, MIDI and ISO/IEC 7816-3 (2026-12-15/16); 11 for the PS/2
  device side, FrSky S.Port, ccTalk, Atari SIO, M-Bus and the Amiga
  keyboard link (2026-12-16/17); 9 for PROFIBUS DP, LocoNet, the IBM
  PC/XT keyboard link, Maerklin-Motorola, PJON and a HART master
  (2026-12-17/18); 21 for 13 protocols, from SAE J1850 PWM to a WWVB
  time code generator (2026-12-18/19). Each protocol was one background
  agent in its own git worktree, two or three at once, each with a
  brief and a shared rules file written by the director. The night log
  records 31 such agents: 29 whose programs were merged, one sent to
  check an older program (below), and one held.
- **Gate-level runs.** The 30 new groups in `scripts/gl/sdf_groups.txt`,
  q1 to q30 in `docs/VERIFICATION.md`, were run on the submitted netlist
  with the submitted build's typical-corner cell delays, on this laptop
  and not on the Hazel cluster: q1 to q16 on 2026-12-18, q17 to q30 on
  2026-12-19. Each group is one scenario: for a new program, the one its
  agent named for this run; the MBP group re-ran gate 7's scenario.
  The director session started the runs, up to five at a time; each took
  18 to 151 minutes of wall time. All 30 passed. With gate 7 that is 104
  groups and 167 scenario runs (`docs/VERIFICATION.md`). Agents then
  wrote the results into the docs.
- **Write-up fixes.** 23 more agents, each on named files, did the
  write-up: the hash table that maps every commit and build to the
  submission (`hardening/README.md`, `docs/VERIFICATION.md`), the
  receiver's pin labels in `info.yaml` (the `gds` run on that change,
  49717847542, re-packaged the chip with the three hashes unchanged),
  the README front page, the Ethernet pages, the gate 7 review trail in
  `docs/reviews/`, the removal of working-directory paths from the
  prose, and,
  after each batch of firmware, the rows, sections and counts on every
  page, counted with `tools/counts.py`.
- **The receiver try-it script.** One agent wrote `scripts/try_eth_rx.sh`
  (main e77f058), which runs the receiver firmware on the golden model,
  or on the RTL, with one frame and prints the decoded frame. The
  director re-ran it before committing (length 64, status 0x0010, CRC
  match) and the 2026-12-16 judge pass ran it as documented.

**How each piece was reviewed before it reached `main`.** No agent
committed to `main` or pushed. For each program the director read the
agent's diff and report, fixed header wording where it was wrong (the
S.Port dates, and that `ps2_device` adds a program, not a protocol,
since the host side is a design target), and re-ran the checks itself
on the merge: `loomasm --strict` on every program touched, the model
tests, and the RTL scenarios of the new module and the module merged
with it. From 2026-12-19 it also loaded `test/test_fw.py` with every
module before pushing (see the duplicate name below). Before each push
it checked that no chip file (`src/`, `macro/`, `gds/`, `lef/`,
`verilog/`, the hardening scripts) had changed and scanned
the diff for personal details. After each push CI ran its test, lint
and docs jobs. The night log records every one of these runs on the
pushes of the four nights as passing, except the one below and one test
run cancelled because the next push replaced it; the last, on 77be7cf,
are test 50479032433, lint 50479032493 and docs 50479032582.

**What a person did.** No program, test or document line from these
four nights is recorded as Thomas's. On 2026-12-15 he agreed to the nightly
instructions being rewritten for the write-up phase ("Yes, update
nightly"), and on 2026-12-16 he chose to publish the write-up branch on
`main` ("Yes, publish win"). A day session with him worked on the
video, and found two stale lines (the README's gate-level count and the
block diagram's clock note, fixed in 32d0264). The video and one
protocol written by a person without AI are still listed as his to do.

**What went wrong, and what caught it.**

- **A duplicate test name turned CI red.** OpenTherm and AS-i each
  defined an RTL scenario called `test_master_and_slave_together`.
  The director's merge checks ran one module at a time and could not
  see it; CI's test job loads every module and failed at collection on
  4cde6b9 (run 50454348036). The AS-i scenario was renamed (1b5a3d5),
  the director added the check that loads every module, and the shared
  rules now tell agents to start test names with the protocol's name.
  The same lesson had been learned on 2026-11-07 (section "What went
  wrong in the method"); the merge check had not kept it.
- **A shipped program had the wrong frame check.** The director briefed
  an agent to write FOUNDATION Fieldbus H1 framing, which already
  shipped as `mbp_tx` and `mbp_rx` (2026-11-07). The agent noticed and
  stopped; the brief was the director's error. It was sent to check the
  shipped pair's figures against open sources instead, and found that
  the frame check used CRC-CCITT (0x1021), written from memory, where
  IEC 61158-2 uses 0x1DCF. The model had the same polynomial, so every
  test passed. The director checked the catalogue values itself, the
  fix went in as 7e69c73 with a test against the catalogue's check
  value, the pair's gate-level scenario was re-run on the fix, and it
  is `docs/BUGS.md` row 15. The same source check found that a draft of
  the standard and a patent disagree with the shipped Manchester
  polarity; that was left as it is and the disagreement recorded.
- **A program held back.** An HP-IL loop device passed its model and RTL
  tests, but its pulse width, polarity order, sync shape and spacing
  came from the director's brief, not from an HP document. It was not merged (branch
  `fw22-hpil`, 4845cd9). A later source check found HP's interface
  specification and four points where the program or its model test
  disagrees with it, such as a rest between bits that is too short. It
  was held until those were fixed, and reached `main` on 2026-12-20
  (next section).
- **A claim ahead of the evidence.** From 2026-12-16 the README's
  cell-delay row still said every protocol had a gate-level scenario,
  though the protocols added since had none. The director found it on
  the 2026-12-16/17 night and corrected it (8fc2be6). After q1 to q30
  the docs said it again, and the 2026-12-20 judge pass found it still too
  strong: the PDM microphone and the Sega 6-button pad sit in test
  modules whose other protocols ran at gate level, but their own
  scenarios did not.
- **Agents' own bugs, caught by their own tests.** The AS-i agent found
  a parity bit being overwritten, and the UPDI agent a BREAK staging
  fault that showed in 1 case of 50 (it added a test of 20 phases).
  Each fixed it before handing over.
- **Smaller slips.** Two agents' files had Windows line endings, which
  the director normalized before committing. One agent stalled after
  its runs had finished and had to be nudged. The Atari SIO agent found
  a limit in the deadline checker (a loop made of alternating calls has
  no anchor); it worked around it, and the checker was not changed.

## Six more nights of firmware (2026-12-19/20 to 2026-12-25/26)

The chip did not change. At the start of each night and after every
push, the director session checked that the netlist, GDS and LEF on
`main` still had the submitted SHA-256 values, and they did. Six nights
are in the night log (none on 2026-12-21/22), plus one day session on
2026-12-23. From `docs/PLAN.md`'s session log, `git log` and the night
log:

**What AI agents did.**

- **New firmware.** 90 programs were added (234 to 324) and 49
  protocols (126 to 175, which is 10 design targets and 165 others;
  README.md and `docs/FAMILIES.md`). The director ran 21 firmware
  batches on five of the nights, two or three agents at a time. The
  night log names 50 agents in them, each on one protocol in its own
  git worktree, with a brief and the shared rules file. 49 were merged.
  One, a CAN FD receiver at the full 2 Mbit/s data rate, did not fit:
  by its own count it needed about 910 instruction words of the 512.
  Nothing from it entered the repository. The next agent wrote a
  one-thread receiver that works up to 541 kbit/s (de56742). The 49th
  new protocol is the HP-IL device held on the night before: an agent
  brought it to HP's interface specification and it reached `main` on
  2026-12-20 (7362eb3). By night: 9 protocols on 2026-12-20/21, from
  Apple LocalTalk to the Commodore 64 tape; 11 on 2026-12-22/23, from an
  Ethernet ARP and ping responder to the MSF time code; 9 on
  2026-12-23/24, from TPI to NOAA SAME; 9 and the CAN FD receiver on
  2026-12-24/25, from KeeLoq to Arm ITM trace; 10 on 2026-12-25/26, from
  AIS to a Daikin air conditioner remote.
- **Other agents.** 26 write-up agents, one after each batch or pair of
  programs: table rows, sections and counts on every page, recounted
  with `tools/counts.py`. One agent searched for HP's documents for the
  held HP-IL program and one fixed it. One renamed duplicate test names
  (below). One ran the weekly AI judge pass of 2026-12-20.
- **Gate-level runs.** 58 new groups, q31 to q88 in
  `scripts/gl/sdf_groups.txt` and `docs/reviews/d037-q-results.txt`,
  ran on the author's laptop (WSL, Icarus Verilog) from 2026-12-20 to
  2026-12-26. Each used the submitted netlist and the submitted build's
  typical-corner cell delays. Each took about 10 to 70 minutes. q31,
  q32 and q34 to q37 answered the judge pass: the PDM microphone and
  the Sega pad had no scenario of their own, nor did four bridges. The
  others cover the new programs. q1 to q30
  were also run again on 2026-12-20 on the build PDK's cell models
  (below). All passed. With gate 7 that is 162 groups and 226 runs, and
  every one of the 175 protocol rows has a passing gate-level scenario
  (`docs/VERIFICATION.md`).
- **CI split into parallel jobs.** On 2026-12-23/24 the director found
  that the test runs on ae376f8 and 2729070 had been cancelled at
  exactly six hours. That is GitHub's job limit, and the single test job
  had outgrown it (the run on a103fdc had passed in 4 h 48 min). 1fb9a5e
  made it seven parallel jobs: one for the hardware tests, and six that
  each run a sixth of the firmware scenarios (`LOOM_FW_SHARD`). The
  director checked that the six shares do not overlap and together hold
  every scenario. The first run passed 7 of 7 jobs; the longest took
  1 h 21 min. The tools job was taking 2 to 3 hours, so 8d89e15 split it
  into four. The run on df71210 (51927851039) passed 1,081 of 1,081
  tests.

**How each program was reviewed before it reached `main`.** No agent
committed to `main` or pushed. For each program the director read the
agent's report and ran its own check: `loomasm --strict` on the
program, pytest on the model tests and the count and build tests, the
three import checks of `test/test_fw.py` (default, `model_only`, `all`),
and the RTL scenarios of the new module. It then merged the program
into an integration branch and ran the batch again there (pytest, the
three imports, the RTL scenarios of every new module). The program's
gate-level group ran on the submitted netlist. A write-up agent
recounted, and the director filled in the gate-level results. Before
each push it checked that no chip file had changed and scanned the diff
for personal details. The night log records CI success on every push
of these nights, except the two runs cut off at six hours, one run
where GitHub's runner lost contact, and runs cancelled because a newer
push replaced them.

**What a person did.** The agents wrote the programs, tests and
documents, and the director session checked them. Thomas did not review
each program, and no line from these nights is recorded as his. He set
the rules the nightly runs follow (the work list of 2026-12-15 and the
hardware freeze), and on 2026-12-23 he agreed to downloading the USB Power Delivery
specification ("Yes download usb pd"). The video and one protocol
written by a person without AI are still listed as his to do.

**What went wrong, and what caught it.**

- **Brief constants written from memory.** After HP-IL, the director
  marked every constant it put in a brief as from memory and unchecked.
  The agent had to check each against a document, and where they
  disagreed the document won. The night log records several: the brief
  had the SGPIO clock edges reversed, said the NFC-V CRC was not the
  ISO 14443-3 type B one (it is the same CRC under another name), and
  had the VHF DSC dot pattern wrong. The ARINC 717 sync words came only
  from the brief; the director found a Holt data sheet with them before
  the merge.
- **A merged program broke the standard's timing.** The USB PD sink
  went to `main` on 2026-12-23 with one timing it could not check. That
  day Thomas agreed to the specification download. Reading it, the
  director found two faults: the sink answered 18 to 19 us after the
  source's frame, shorter than the 25 us gap the standard requires, and
  it raised its transmit enable 2.4 to 3.9 us before the first edge,
  where 1 us is allowed. The fix (1ac02ba) added tests that the old
  program fails (6 of 9 model tests). Its gate-level group was run again
  and a new one added (q58); both passed. It is not a row in
  `docs/BUGS.md`, which still has 15.
- **The director's own merge script.** It listed the ADS-B test module
  twice in `test/test_fw.py`. The three import checks caught it before
  the push (767c0f4).
- **Cell models of unknown origin.** Hashing files for the record showed
  that q1 to q30 had used cell models that were not the build PDK's.
  All 30 were run again on gate 7's files and passed.
- **Duplicate test names.** Loading `test/test_fw.py` with every module
  (`LOOM_FW_SET=all`) failed on nine duplicate scenario names, older
  than these nights; `docs/TRY_IT.md` told readers to use that setting.
  CI's default set was not affected. An agent renamed them (444ef07).

## The night of 2026-12-27/28

The same director session ran the weekly judge pass first. A fresh
agent read a clean checkout of `main` df71210 and scored it 35/40, and
this page 6/10, because the page stopped at 2026-12-19. Four agents
then worked on the judge's items in parallel, each on its own files:
the README, this page, the family and flexibility tables, and a new
tool that maps every protocol row to its gate-level scenario. The
director read every diff, fixed three things (a test that counted rows
exactly, a scratch reference, and this page's account of what Thomas
did) and pushed 76510f5.

Then twelve protocol agents ran in four batches. One stopped at its
first step: SSI already ships inside the BiSS programs, and the
director's search for duplicates had missed it. The other eleven each
wrote two programs (one for Wake-on-LAN), a model and a test module.
The director checked each the same way as on the nights above, ran a
gate-level group for each on the laptop (q89 to q99, all passed), ran
an integration check after each merge, and had a write-up agent per
batch fill the documents. In three cases the sources overruled a
constant or a behaviour the director had written into a brief from
memory (DP AUX, PIC ICSP and Wake-on-LAN), and the agents followed the
sources. Five pushes went to `main`, ending
at 17ad38c: 345 programs for 186 protocols. Thomas was not involved
that night.

## The night of 2027-01-01/02

No director run happened on the four nights before. This night one
director session ran one batch of three protocol agents, each in its
own worktree: the IEC 60870-5-101 link layer, OSDP between a door
controller and a card reader, and the u-blox UBX GNSS protocol. Before
writing the briefs the director searched the shipped programs and the
family tree for each name. All three agents finished both programs,
green on the model and the RTL, in 80 to 100 minutes per agent; every pair
had to be cut down to fit beside its partner in 512 words, and the
cuts are stated in the headers. One constant in the director's OSDP
brief, written from memory, was wrong (the reply limit is 200 ms, not
a few ms), and the agent followed LibOSDP. The director checked each
program the same way as on the nights above, ran gate-level groups
q100 to q102 on the laptop, ran an integration check after the
merges, and had one write-up agent fill the documents. WSL failed to
start once at the beginning of the night and was restarted. Thomas was
not involved that night.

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
  git worktree, from a brief (those to 2026-11-08 archived unchanged in
  [agent-briefs/](agent-briefs/); see "Prompts" for the later ones). They may not change `src/`,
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
- **2026-11-24: 34 of 40.** AI-use write-up 8; a stranger's path 8 of 10
  on `win` and about 4 on the public `main`. Pass independence was fixed
  after it: from 2026-11-30 the brief no longer points at earlier
  reports.
- **2026-11-30: 34 of 40** (9, 9, 7, 9). AI-use write-up 8. Asks included
  one program written and timed by Thomas, USB low speed at 45 MHz, the
  staged-edge check in `--strict` (done since) and the `gds` run-time
  risk in the limitations.
- **2026-12-07: 34 of 40** (9, 9, 7, 9). AI-use write-up 8; a stranger's
  path 8 of 10. Its brief also asked for a score of the receiver's
  draft write-up as if the receiver were adopted: 36.
- **2026-12-14: 35 of 40** (9, 9, 8, 9). AI-use write-up 8. It found this
  page without December.
- **2026-12-15: 34 of 40** (9, 9, 8, 8). AI-use write-up 8; the 10BASE-T
  story as written 4 of 10. Run after the receiver was merged, it found
  the write-up still describing 19a5513 and a chip that only transmits
  (section "The receiver" above). Two more passes the same day, after
  the rewrite, gave 35 and 36 of 40, with the AI-use write-up at 9.
- **2026-12-16: 35 of 40** (9, 9, 8, 9). AI-use write-up 9; a stranger's
  path 8 of 10. Its brief added asks of its own (the receiver try-it
  script and the hash map), so it is not a blind pass.
- **2026-12-20** (run late on 2026-12-19, on `main` 77be7cf): **35 of
  40** (9, 9, 8, 9). AI-use write-up 8: this page stopped at 2026-12-15,
  which the section "After the submission" above answers. It found the
  claim that every protocol has a gate-level scenario too strong for
  two protocols. The gap was closed the same night: groups q31 to q37
  ran the PDM microphone, the Sega 6-button pad, HP-IL and four bridges
  that also had no scenario of their own, all passing. Hashing the files
  for the q runs' record had found that q1 to q30 used cell-model files
  that were not the build PDK's, so all of them ran again that night on
  gate 7's files and passed (`docs/reviews/d037-q-results.txt`).

Two cautions. An AI judge is not a human judge: it shares the authors'
training and habits, so it may reward what an AI finds convincing and
miss what a person would object to. And because each pass also drove the
backlog, later scores partly measure how well the entry answered the
earlier passes, not only how good it is.

## Scale

The first four items were measured on 2026-11-08 by a script over the agents' `PROGRESS.md` files,
which log Eastern times (an item in the working scratch directory: script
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
  for the director, is counted for the whole time. These hours were
  measured on 2026-11-08 and have not been measured again since.
- **Agents at once.** Up to six by rule. The logged intervals overlap
  seven deep at most, because an item counts until its last line.
- **Sessions.** The nightly routine ran five nights (2026-11-02 to
  2026-11-07) and one day session (2026-11-07, 10:36 to about 21:00)
  when these figures were taken, and has run nightly since (`docs/PLAN.md`). Before it, D-035 ran
  three nightly sessions (2026-10-24 to 2026-10-29) and one day session
  (2026-10-11). `docs/PLAN.md`'s session log has 34 director entries from
  2026-09-14 to 2026-11-07, some covering two days.
- **Programs and protocols.** At `main` df71210 (2026-12-26),
  `firmware/` has 324 programs and the entry covers 175 protocols: 10
  design targets and 165 it was not designed for (README.md,
  `docs/FAMILIES.md`).
- **Commits.** 855 reachable from `main` at df71210 (2026-12-26), on 70
  dates; 176 of them came after 77be7cf. Earlier counts: 679 reachable
  from `main` at 77be7cf (2026-12-19), on 63 dates, 102 of them after
  ab4c70f; 577 reachable
  from `win` at ab4c70f (2026-12-15, after main 033939f with the
  receiver's branch was merged in), on 59 dates; 466 to 2026-12-07, ca3fa39, on 52 dates; 417 to 2026-11-24, 965f1ca,
  on 40 dates; 372 to 2026-11-14, 2151ec0, on 31 dates. Counted with `git rev-list --count` and the distinct
  author dates in `git log`. All are under Thomas's
  account (see above), so they measure the director's integrations, not
  a human share.
- **After the submission (2026-12-15/16 to 2026-12-18/19), counted from
  the night log, not by the script above.** 31 firmware agents, two or
  three at once, and 24 other agents (23 on the write-up, one on the
  receiver try-it script), over four nights. They added 48 programs for
  28 protocols, bringing `firmware/` to 234 programs and the entry to
  126 protocols (README.md), and the director ran 30 gate-level groups.
  Their hours were not measured.
- **The next six nights (2026-12-19/20 to 2026-12-25/26), counted from
  the night log, not by the script above.** 50 firmware agents in 21
  batches, two or three at once, and 30 other agents (26 on the
  write-up, two on the held HP-IL program, one renaming duplicate test
  names, one judge pass). They added 90 programs and 49 protocols,
  bringing `firmware/` to 324 programs and the entry to 175 protocols,
  and the director ran 58 new gate-level groups (q31 to q88). Their
  hours were not measured.

Not measured: the director sessions' own hours (the session log gives
dates, not times), the agent hours before the hardware was complete
(those scratch logs have no common time format), and tokens.

## Prompts

- **Post-hardware work.** The briefs are archived unchanged in
  [agent-briefs/](agent-briefs/): the shared rules, both D-035 batches and
  every backlog item with a brief (to W-058 on 2026-11-07, the rest on
  2026-11-08), the day and night addenda, and how the judge pass is
  briefed (`JUDGE.md`). Briefs written after 2026-11-08 are not
  archived, because they name paths on the development laptop.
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
method", not in the ledger. Recounted on 2026-12-15 after the receiver's
merge: still 14 rows. Recounted on 2026-12-19: 15 rows. Row 15
(2026-12-19) is the MBP frame check written from memory with the wrong
polynomial, found by a source check and fixed in 7e69c73 (section
"After the submission"). The ledger records bugs found on `main` and its
release branches. The receiver's own findings (two RTL bugs found by its
unit tests, and the formal finding F-8) were found and fixed on its
branch before the merge, so they are listed in "The receiver" above and
in `formal/README.md` (F-8), not as rows.
Section 8 of `docs/VERIFICATION_REPORT.md` is the
short form of this page.
