# Hardening record: Hazel job 2790134 (submission build)

**The submission is the packaged files of `main` 033939f**: GDS SHA-256
`18d9a515d1bb8b2a0720358b18c64ccec46ce529ff641b11b27afd0f6905718c`, LEF
`2589f5077ecd66032474da5aaed82e56c2556b6ae0944f620976740201e56f79`, netlist
`9dcb8c94884aa6ece782e19956611ace421701b74577315a5b0ab71a7062d143` (all three in `SHA256SUMS`),
first packaged and prechecked by `gds` run 49629084110. Later `main` commits leave these three files
unchanged; check with `sha256sum gds/tt_um_loom.gds lef/tt_um_loom.lef verilog/tt_um_loom.nl.v`
against `hardening/SHA256SUMS`. Commit 83e361d changed only the pin labels in `info.yaml`, which
starts a new `gds` run: `gds` run 49717847542 on `main` e77f058 repackaged the same files, with
the same three SHA-256 values (second row of the table below). Both runs package identical files.

This is the gate 6 build of the D-037 design: its GDS `gds/tt_um_loom.gds`, LEF
`lef/tt_um_loom.lef` and gate-level netlist `verilog/tt_um_loom.nl.v` are the submission (the
packaging step names the netlist `tt_um_loom.v` inside `tt_submission`). Every corner meets setup
and hold with no violation.

## Which hash names what

This is the one copy of this table; other pages link here. The first row is the submission and
the second its later repackaging; the rows after them are the chain that built it, in order.

| Name | What it is |
|---|---|
| 033939f | **The submission.** `main` after merging erx 634bd41. `gds` run 49629084110 (custom GDS packaging, hosted ttihp27a precheck, viewer) passed, the first packaging run of the submitted files; test run 49629084090 passed 808 of 808. |
| e77f058 | `main` after 83e361d, which changed only the pin labels in `info.yaml` (text, no design file). `gds/`, `lef/` and `verilog/` are the same as at 033939f. `gds` run 49717847542 repackaged the same files: gds, precheck and viewer passed, and its packaged `tt_um_loom.v` (`9dcb8c94...d143`), `.gds` (`18d9a515...718c`) and `.lef` (`2589f507...6f79`) have the same SHA-256 as 033939f's run (checked by downloading the run's `tt_submission` artifact on 2026-12-16). The two runs package identical files. |
| 1fba210 | The RTL source of the submitted build. Its `src/*.v` files are identical to 033939f's. |
| b406b54 | erx commit with the build's configuration: `src/config.json` and the sign-off timing file `src/loom.sdc` (one setup false path). |
| Hazel 2790134 | The build itself ("v16") on NC State's Hazel cluster: 1fba210 with b406b54's configuration, LibreLane 3.1.0.dev8, 19.7 h on 20 CPUs. It produced the submitted GDS, LEF and netlist. |
| Hazel 2501345 | An earlier build ("v2") with the same placement and routing settings. Its netlist and LEF are byte-identical to 2790134's; its GDS differs. Its GDS passed the hosted precheck in the packaging dry run, erx `gds` run 49160951205. |
| 61d2da8 | erx commit just before this record was replaced; its CI was green (test run 49362924625, formal run 49362924785). It is the parent of 634bd41. |
| 634bd41 | erx commit that put Hazel 2790134's GDS and this `hardening/` record in the repo, replacing the dry run's (erx `gds` run 49607293025: packaging, precheck and viewer passed). Merged into `main` as 033939f (first row). |

## Why LibreLane 3.1.0.dev8 and not dev4

The organisers' answer of 2026-12-13, paraphrased in `docs/DECISIONS.md` (D-037), recommends
LibreLane 3.1.0.dev4 for designs with the IHP SRAM macro, because LibreLane 3.1.0.dev6 and later
add a power-grid short check that gives false alarms on that macro. They lock no flow version and
ask only that the hosted precheck pass. This build used dev8 for two reasons. First,
`src/pdn_cfg.tcl` (commit 6012bcb) already answers the short check: it marks the macro's empty
gaps under the power stripes as power-pin shapes, so the check finds no short. Second, a dev4
build of the same design (Hazel 2501338, "v0") missed setup timing by 6.37 ns. The IR drop (the
supply voltage lost across the power grid) of this build is 0.03 % on both VPWR and VGND at the
typical corner (`reports/misc/irdrop.rpt`).

## Slew and fanout warnings (not fixed)

Sign-off reports two kinds of design-rule warnings, both in `reports/sta/<corner>/checks.rpt`.
They were not fixed. Slew is a signal's rise or fall time; fanout is the number of inputs one
output drives. Below is what they touch. The cell and net names come from that report; which
logic each one belongs to was found by following connections in the committed netlist
`verilog/tt_um_loom.nl.v` (flop names are the names of the nets their outputs drive). The
script that did this is not in the repository.

**Max slew, slow corner only (nom_slow_1p08V_125C).** Four pins are above the 2.507 ns limit.
The configuration sets no slew limit of its own (`MAX_TRANSITION_CONSTRAINT` is null in
`config/resolved.json`), so the limit appears to come from the cell library (no report says so directly). The typical and fast corners report
none. The four pins are two ends of two nets:

| Pin | Slew | Net | Where the net sits |
|---|---|---|---|
| `_58867_/Y` (driver) | 2.702 ns | `_28446_` | Host debug read path. It starts at the host's debug selector flops (`u_loom.h_dbg_reg[0..7]`, `u_loom.h_dbg_sel[1]`, `[3]`) and four core state flops (`u_core.be_enc_all[17]`, `[25]`, `u_core.rs0_all[21]`, `[31]`), and ends at one flop, `u_loom.h_dbg_rdata[1]` (the data the host reads back over the debug port). |
| `_58874_/B` (its one load) | 2.714 ns | `_28446_` | Same net. |
| `_50039_/Y` (driver) | 2.587 ns | `_21654_` | Instruction fetch path. It starts at the instruction memory macro's read data (`u_loom.imem_rdata[0..15]`) and nothing else, and ends at the 16 flops `u_loom.u_core.op_b[0..15]` (operand B, read from the register file at an address taken from the instruction). |
| `wire667/A` (its one load) | 2.592 ns | `_21654_` | Same net. |

**Max fanout, every corner.** The buffer `wire11863` (output net `net11862`) drives 9 inputs
against a limit of 8. Three of the nine are antenna diodes (`ANTENNA_37`, `ANTENNA_38`,
`ANTENNA_39`); the other six are `_39077_/C1`, `_56363_/C1`, `_56430_/A`, `_58333_/A`,
`_58466_/B` and the buffer `max_length11862/A`. The net carries a decode of the debug thread
selector (`u_loom.h_dbg_sel[1]` and `[3]`) to five debug read data flops,
`u_loom.h_dbg_rdata[0]`, `[10]`, `[12]`, `[13]` and `[15]`.

**What they do not touch.** None of the five nets is a clock net, and none of their loads is a
clock pin. None ends at the instruction memory macro: one starts at its read data, and none
writes to it. None is on the receiver's samplers. The receiver's inputs (pads `ui[0]`, `ui[1]`,
`ui[2]`, `ui[3]`, `ui[7]`) reach their first flops through the pad's input buffer and at most one
more cell: the rising-edge synchroniser `u_loom.u_pins.u_sync.ff1[8..12]` and, for IN0 and IN2
to IN4, the falling-edge samplers `u_loom.u_erx.fa[0..3]` (`src/loom_erx.v` describes the sampler
chain `fa`, `fb`, `fc` and the synchroniser's second flops). None of the five nets is in those
input paths, and no flop of `u_erx` or of the synchroniser is a start or end point of the paths
through them.

**Slack of the paths through them.** The committed reports do not show it. They keep only the
worst path of each corner; the full path reports (`max.rpt`, `min.rpt`) were not committed. What
they do show: all three groups of paths are timed (the one setup false path in `config/loom.sdc`
runs from the macro's read data to `h_dbg_rdata`; the slew path into `h_dbg_rdata[1]` and the
fanout net start at flops, and the `op_b` path does not end at `h_dbg_rdata`). At the slow corner
no timed path has setup slack below +0.363 ns or hold slack below +0.514 ns
(`reports/sta/summary.rpt`), and `report_checks --slack_max -0.01` finds no path. So each of
these paths meets setup and hold in STA by at least those margins. That figure carries a caveat:
where a slew is above the library's limit, STA computes the cell delays outside the range the
library describes, so those delays are less certain than elsewhere. Gate-level simulation used
typical-corner delays only, where no slew warning is reported. No analysis here shows the slow
corner is safe beyond what STA reports.

## Why the GDS is hardened off GitHub

GitHub's `gds` job stops at six hours and cannot harden the design with the Ethernet receiver in
that time. The Tiny Tapeout organisers accept a locally hardened GDS with its matching LEF and
Verilog netlist committed to the repo and packaged by Tiny Tapeout's custom GDS action
(`TinyTapeout/tt-gds-action/custom_gds@ttihp27a`, as in `TinyTapeout/ttihp-analog-template`), with
the build scripts, configuration, tool and PDK versions and the timing and LVS reports alongside.
Only the hosted ttihp27a precheck on the packaged artifact has to pass on GitHub.
`.github/workflows/gds.yaml` packages the three files and runs the hosted precheck; it never runs LibreLane.

## The build

| Item | Value | Source |
|---|---|---|
| Job | Hazel (NC State HPC) Slurm job 2790134, node c021n02, 20 CPUs, hpcrun workspace loom-harden/ihp27a-22 | `reports/summary.txt` |
| Design | 1fba210+v16 (erx base + config variant v16) | `reports/summary.txt` |
| Committed with | erx 634bd41 (GDS and this record; parent 61d2da8 has the same `src/`). The LEF and netlist were already in the repo, byte-identical, from Hazel 2501345 (erx 1f69484) | git |
| Started / ended | 2026-12-14T12:48:46-05:00 / 2026-12-15T08:33:33-05:00 (71,087 s) | `reports/summary.txt` |
| LibreLane | 3.1.0.dev8 (image `ghcr.io/librelane/librelane:3.1.0.dev8`) | `config/resolved.json` meta, `scripts/run.sh` |
| SDC | SIGNOFF_SDC_FILE = `src/loom.sdc` (`config/loom.sdc`); PnR on the default base SDC | `config/config.json` |
| PDK | ihp-sg13cmos5l, IHP-Open-PDK e73adb4045731ddec21634146d536380057f6a26 (ciel) | `reports/summary.txt` |
| tt-support-tools | 53ac72e | `reports/summary.txt` |
| Flow exit | rc=0 | `reports/librelane_tail.log` |

## Results

| Check | Result | Report |
|---|---|---|
| Setup, nom_fast_1p32V_m40C | WS +6.574 ns, 0 violations | `reports/sta/summary.rpt` |
| Setup, nom_typ_1p20V_25C | WS +6.679 ns, 0 violations | `reports/sta/summary.rpt` |
| Setup, nom_slow_1p08V_125C | WS +0.363 ns, 0 violations | `reports/sta/summary.rpt` |
| Hold, nom_fast_1p32V_m40C | WS +0.067 ns, 0 violations | same |
| Hold, nom_typ_1p20V_25C | WS +0.229 ns, 0 violations | same |
| Hold, nom_slow_1p08V_125C | WS +0.514 ns, 0 violations | same |
| Max slew / cap / fanout | 4 / 0 / 1 violations (LibreLane design-level counts; slew at the slow corner only, fanout at each corner; not fixed, see above) | `reports/sta/<corner>/checks.rpt` |
| LVS (Netgen) | Circuits match uniquely; 0 errors | `reports/lvs/lvs.netgen.rpt` |
| Antenna (final check, step 48-openroad-checkantennas-1) | 0 violating nets, 0 violating pins | `reports/antenna/antenna_summary.rpt` |
| Detailed routing DRC | 0 at the last iteration | `reports/misc/metrics.csv` |
| Magic DRC | 57,924 errors, 12 illegal overlaps (the SRAM macro's, `docs/tt_cmos5l_facts.md`; `ERROR_ON_MAGIC_DRC` false) | `reports/drc/drc.magic.rpt` |
| KLayout DRC | not run by this flow; the hosted precheck runs the SG13CMOS5L KLayout deck | `reports/manufacturability.rpt` |

Clock period 22 ns, die 1724.16 x 710.64 um, 114,989 instances.

## Files

- `config/config.json`: `src/config.json` as the build ran it, `config/loom.sdc`: `src/loom.sdc` as built.
- `config/user_config.json`, `config/config_merged.json`: written by
  `tt_tool.py --create-user-config --pdk ihp-sg13cmos5l`; LibreLane ran `config_merged.json`.
- `config/resolved.json`: LibreLane's resolved configuration.
- `scripts/`: the scripts that staged, uploaded, ran and collected the job (below).
- `reports/`: `summary.txt` (written by `run.sh`), post-PnR STA (`57-openroad-stapostpnr`: summary and the
  small per-corner reports; the full `max.rpt`/`min.rpt` path reports are megabytes each and stay
  off the repo), Netgen LVS, Magic DRC, final antenna check, manufacturability summary, IR drop,
  synthesis statistics, `metrics.csv`, and the end of the LibreLane log (from line
  53,864 of 53,992: LVS, the checkers, the warnings and the exit).
- `SHA256SUMS`: hashes of the committed GDS, LEF and netlist, and of the original files that
  were edited to remove paths.

Paths: the job's working directory is replaced by `<RUN_DIR>` and the shared build directory by
`<BUILD_ROOT>` in every file `SHA256SUMS` lists as edited; nothing else is changed (the repo's
`.gitattributes`, `eol=lf`, turns CRLF line ends into LF). In the scripts, the same directories
and the local clone are environment variables (`HAZEL_BUILD_ROOT`, `HPCRUN_PROJECT_DIR`,
`LOOM_REPO`), `hz` and `hz-rsync` (the SSH wrappers for Hazel) are taken from `PATH`, and
`squeue -u` uses `$USER`.

## How it was run

1. `scripts/stage_local.sh` (WSL): exports the erx base commit, inserts the variant's lines
   (`scripts/variants/`) after `"RUN_POST_GRT_RESIZER_TIMING": 1,` in `src/config.json`, copies `src/loom.sdc`,
   checks out tt-support-tools into `tt/`, and runs `tt_tool.py --create-user-config`.
   Job 2790134 is `erx3_v16`.
2. `scripts/upload.sh`: copies the staged project to Hazel.
3. `scripts/stage_hazel.sh` (once, before): pulls the LibreLane images, fetches the PDK with
   ciel, and writes `run.sh` and `spec.json`.
4. `scripts/submit.sh`: copies `run.sh` into the project, writes `spec.json` (name
   `loom-harden-erx3v16`, 1,800 min), and submits it with hpcrun. `scripts/spec.json` is
   that file, rebuilt from the two scripts.
5. `scripts/run.sh` (the job): runs
   `python3 -m librelane --manual-pdk --pdk-root <PDK> --pdk ihp-sg13cmos5l --run-tag wokwi src/config_merged.json`
   in the LibreLane container and saves `final/`, `resolved.json` and the step reports to `results/`.
6. `scripts/collect.sh`: copies `results/` back.
