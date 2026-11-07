# Common brief for the second D-035 firmware batch (fw7_dshot, fw7_dmx, fw7_wieg)

This batch started 2026-10-28. Loom's hardware is complete (D-032) and its RTL
freezes on 2026-11-08. `docs/DECISIONS.md` D-035 (read it) asks for firmware
for protocols that were never design targets, to show that the chip handles
protocols it was not designed for. That is the judges' first criterion, so
the quality bar is the bar of the twenty shipped programs, and the
programs must read as clean, well-documented engineering:

- every program assembles with `--strict` and no diagnostic (every deadline
  pair proved; `.bounded "<reason>"` exists for a PUSH/POP you have
  discharged by hand, see `tools/loomasm/README.md`);
- a reference model in `tools/protomodels/` written from the protocol's
  specification, never from your firmware;
- an L3 test module whose bodies run on the golden model under pytest and on
  the RTL under cocotb (the `backend` pattern of `tools/tests/fw_backend.py`);
- text for the firmware README (table row and a section per program).

## Where

- Your worktree is named in your BRIEF.md (branch `fw7-<x>` from main
  acf8487). WSL path `/mnt/c/Users/Thoma/asic/tt_um_loom_fw7_<x>`.
- Scratch and progress: `C:\Users\Thoma\asic\.loom_agent_scratch\fw7_<x>\`.
- **First action, before reading anything else:** write `PROGRESS.md` there
  with the step list from your BRIEF.md (all unchecked) and a log line with
  the time. Update it after every step and at least every 20 minutes (what
  is done, which files, what is next). If you are cut off, the next session
  starts from that file. Record the wall-clock start and end of each program
  (first line written, assembled clean, green on both backends): the README
  will quote them.

## Rules

- No git state changes (no commit, branch, stash, reset, checkout). The
  director reviews, integrates and commits.
- Do not edit `src/`, `tools/loomsim/`, `tools/loomasm/`, `isa/`, anything
  under `docs/`, `firmware/README.md`, `tools/protomodels/bench.py` or other
  agents' files. You own: your new files under `firmware/`, your new
  modules in `tools/protomodels/`, your new `tools/tests/test_fw_<x>.py`, and
  two small shared edits: your module in `test/test_fw.py`'s `MODULES`, and
  your programs' entries in `tools/tests/test_fw_build.py` if that file pins
  every program. Text meant for `firmware/README.md` goes in `FW_README.md`
  in your scratch directory; the director merges it. Spec questions go in
  `QUESTIONS.md` there: if one blocks you, take the reading that is safest
  on the wire, say so, and go on.
- If a test shows the RTL and the model disagreeing, do not work around it:
  record it in PROGRESS.md under "Divergences" (program, scenario, cycle,
  what each did, the SEMANTICS text that decides it) and go on. The same for
  an assembler or checker problem: record it, do not patch the tool.
- No hardware change and no new instruction. If the protocol cannot be done
  well with what exists, say exactly why in PROGRESS.md and FW_README.md:
  that is a finding too.
- Expected timings in tests come from the protocol specification and
  `docs/SEMANTICS.md`, never from what the model or the RTL happens to do.
  Measure edges on the pins and check them against the specification's
  windows.
- RTL time is expensive (Icarus runs about 6,400 clocks per second, 128 us
  of simulated time per second at 50 MHz; corrected 2026-10-11, the first
  version of this brief said a few hundred thousand): keep your RTL
  scenarios to about two minutes in all, about 770 k clocks.
- Keep every single response short, well under 8,000 tokens of output:
  write long files in parts (create the file with its first part, then add
  the rest with edits in later turns). Two agents were cut off by the
  32,000-token output limit when one response tried to hold a whole file. Run the rest
  on the model only and mark them `model_only` with the reason, as the
  shipped modules do. Name one short scenario per program as the candidate
  for the timing-annotated gate-level run (PHY-GL-SDF) in FW_README.md.
- Two Loom threads never share one pin as a wired-AND: a pin's output
  register holds whichever thread wrote last. For a bus between two Loom
  threads, give each thread its own pin and let the bench wire the pins
  together (the bench models the board wire and the pull-up).
- The instruction memory has 512 words for all four threads. Put
  `.imem 512` in every source, as `can_loopback.loom` and
  `manchester_loopback.loom` do (the assembler's default is 1024), so
  thread t starts at t * 128. Say how many words each program takes, and
  check that programs meant to run together fit together.

## Environment

Read `CLAUDE.md` in the repo first. The Bash tool is Git Bash on Windows and
its `HOME` is wrong: absolute paths with forward slashes only, never `~`. It
collapses doubled backslashes, and commands over about 8K characters fail,
so write long files with the file-writing tool. Every simulation or Python
command goes through a script file run as

    MSYS_NO_PATHCONV=1 wsl -d Ubuntu -- bash /mnt/c/<path to your script>.sh 2>/dev/null

with `cd /mnt/c/Users/Thoma/asic/tt_um_loom_fw7_<x>; source scripts/dev_env.sh`
at the top of the script, then `"$LOOM_PY"` for Python. Variables in a
`wsl ... bash -c` one-liner expand to nothing, so always use a file. Your
own build directory: `SIM_BUILD=/home/homa/loom_fw7_<x>_build` for make.
Start any run longer than a few minutes as a Bash-tool background job
(`run_in_background`) of the `wsl ... bash <script>` command, writing a log
you can read. Do not use `setsid nohup ... &` inside WSL: in the first batch
such children died when `wsl` returned, twice. Other agents run at
the same time in other worktrees: never touch their directories or any
`/home/homa/loom_*` directory that is not yours.

Useful commands (inside your WSL script, from the worktree root):

- assemble: `"$LOOM_PY" -m tools.loomasm --strict firmware/<p>.loom -o /tmp/<p>.json --listing /tmp/<p>.lst`
  (check `tools/loomasm/README.md` for the exact options)
- model tests: `"$LOOM_PY" -m pytest -q tools/tests/test_fw_<x>.py`
- whole tools suite: `"$LOOM_PY" -m pytest -q tools`
- RTL, your module only, from `test/`:
  `LOOM_FW_ONLY=test_fw_<x> make COCOTB_TEST_MODULES=test_fw SIM_BUILD=/home/homa/loom_fw7_<x>_build`
- the quick local checks: `LOOM_SIM_BUILD=/home/homa/loom_fw7_<x>_build bash scripts/check_all.sh quick`

## The framing every program carries

The header comment says, near the top: written on <date> after the hardware
was complete (D-032), as a protocol Loom was not designed for (D-035);
which hardware it uses and what that hardware was built for (for example
"the NRZI encoder, built for USB"); and what the firmware does that no
hardware does. FW_README.md says the same. Be exact and honest: if a part
of the protocol is weaker than a dedicated peripheral would be, say so.

## Lessons from the first batch (2026-10-11)

- No single tool call may write more than about 120 lines. Keep the
  reasoning before each call short.
- Before each step, check the Eastern time with PowerShell: `[System.TimeZoneInfo]::ConvertTimeBySystemTimeZoneId([DateTime]::UtcNow,'Eastern Standard Time')` (Bash `date` prints UTC, not Eastern). Between 06:30 and 23:00
  America/New_York, update PROGRESS.md and stop: the work runs at night.
- Never use pkill, killall or kill on a pattern (pytest, vvp, make, python):
  the director and other agents run the same commands. Stop only a PID you
  started yourself.
- A protocol with no formal standard (DShot) still needs a cited source
  for every timing: name the document and section in the model's
  docstring, and mark any figure you could not check as unchecked.
- In your worktree `tools/tests/test_mutate_rekey.py::test_rekey_from_a_git_revision_runs`
  fails because the worktree's `.git` file holds a Windows path. That is
  expected; note it and go on.
- Plan the word budget first: a thread's quarter is 128 words. If a
  program needs more, say where it spills, as `lin_slave` and
  `onewire_master` do.
- Name your PHY-GL-SDF candidate among the scenarios that run on the RTL,
  not a `model_only` one.

## Read first (only these, then the examples your BRIEF.md names)

`CLAUDE.md`; `docs/DECISIONS.md` D-032 and D-035; `firmware/README.md`;
`tools/loomasm/README.md`; `docs/SEMANTICS.md` sections 2, 4, 6.3, 6.4,
6.7, 6.9, 6.9.1, 6.10 (6.11 if you use `LD`/`ST`); `tools/protomodels/bench.py`;
`tools/tests/fw_backend.py` and `conftest.py`; `test/test_fw.py` (only to
see how modules are listed); `tools/tests/test_fw_build.py`.

## Finish

- Green: pytest on your module, then the whole `tools` suite, then your
  module on the RTL, then `check_all.sh quick`.
- PROGRESS.md summary: files; tests and results per backend; the `--strict`
  output of each program; pin timings measured against the specification's
  windows; divergences; the timestamps; anything you would do differently.
- Then stop. Do not start other protocols.
