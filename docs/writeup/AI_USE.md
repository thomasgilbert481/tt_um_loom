# How AI was used

The competition asks every entry to describe how AI was used. This page
is that description, and the long form of
`docs/VERIFICATION_REPORT.md` section 8 (`docs/reviews/m3-review.md` Q6).
Every date and commit below is from `docs/PLAN.md`'s session log, `git log`
or `docs/BUGS.md`. Written 2026-11-02, completed 2026-11-07.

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
  move (D-034), D-035 ("whatever you think will win", 2026-10-11), and every
  email and Discord post, which he sent himself.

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

## Reprogramming for protocols it was not designed for

After the hardware was complete (D-032), D-035 asked AI agents to write
firmware for protocols in no design document, under the same rules. Each
agent got a brief and shared rules (`fw6_common`, `fw7_common`), worked in
its own worktree, and was not allowed to change the hardware, the
assembler or the model. `docs/FLEXIBILITY.md` gives the times: about an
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
- Once a week a fresh agent, given only the judging criteria and the
  repository, reads the entry as a judge would, scores it and lists the
  five changes that would raise the score most; the backlog is re-ranked
  from its report. The passes so far: 31 of 40 (2026-11-02) and 34 of 40
  (2026-11-07).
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

## Bug ledger (METH-2)

`docs/BUGS.md` has 14 rows as of 2026-11-05. Counted from its "Found by"
column that night: a firmware author's question about the deadline
checker, 4 (BUGS 7, T-1, and the three faults it exposed, 8 to 10); review,
3 (BUGS 3, the RTL implementation review; 6, the ISO-1 miter's author; 13,
the review of the organisers' common settings); gate-level simulation, 2
(BUGS 2 and 4); lint, 1 (BUGS 1); formal, 1 (BUGS 5, PIN-1); mutation, 1
(BUGS 11); a protocol test, 1 (BUGS 12); an audit, 1 (BUGS 14, W-037).
Recount at the freeze. Section 8 of `docs/VERIFICATION_REPORT.md` is the
short form of this page.
