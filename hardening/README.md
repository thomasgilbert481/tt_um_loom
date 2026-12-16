# Hardening record: Hazel job 2790134 (submission build)

This is the gate 6 build of the D-037 design: its GDS `gds/tt_um_loom.gds`, LEF
`lef/tt_um_loom.lef` and gate-level netlist `verilog/tt_um_loom.nl.v` are the submission (the
packaging step names the netlist `tt_um_loom.v` inside `tt_submission`). Every corner meets setup
and hold with no violation.

## Which hash names what

| Name | What it is |
|---|---|
| 1fba210 | The RTL source of the submitted build. Its `src/*.v` files are identical to 033939f's. |
| b406b54 | erx commit with the build's configuration: `src/config.json` and the sign-off timing file `src/loom.sdc` (one setup false path). |
| Hazel 2790134 | The build itself ("v16") on NC State's Hazel cluster: 1fba210 with b406b54's configuration, LibreLane 3.1.0.dev8, 19.7 h on 20 CPUs. It produced the submitted GDS, LEF and netlist. |
| Hazel 2501345 | An earlier build ("v2") with the same placement and routing settings. Its netlist and LEF are byte-identical to 2790134's; its GDS differs. Its GDS passed the hosted precheck in the packaging dry run, erx `gds` run 49160951205. |
| 61d2da8 | erx commit just before this record was replaced; its CI was green (test run 49362924625, formal run 49362924785). It is the parent of 634bd41. |
| 634bd41 | erx commit that put Hazel 2790134's GDS and this `hardening/` record in the repo, replacing the dry run's (erx `gds` run 49607293025: packaging, precheck and viewer passed). |
| 033939f | `main` after merging erx 634bd41: the packaged submission. `gds` run 49629084110 (custom GDS packaging, hosted ttihp27a precheck, viewer) passed; test run 49629084090 passed 808 of 808. |
| 0e25ab5 | Later `main` commit. It changes only `firmware/eth_tx.loom` comments and `tools/counts.py`; the packaged files are unchanged, so run 49629084110 still describes them. |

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

Sign-off also reports two kinds of design-rule warnings, which were not fixed. At the slow corner,
4 pins have a slew (signal rise or fall time) above the 2.507 ns limit, the worst at 2.714 ns. At
every corner, one buffer (`wire11863`) drives 9 inputs against a fanout limit of 8. Both are in
`reports/sta/<corner>/checks.rpt`. No analysis in this repository shows why they are safe.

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
