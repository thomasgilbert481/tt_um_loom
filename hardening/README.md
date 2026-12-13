# Hardening record: Hazel job 2501345 (packaging dry run)

**This build is a packaging dry run, not the submission.** It misses setup at
`nom_slow_1p08V_125C` by 1.629 ns. Its GDS, LEF and netlist are committed only
to test the custom GDS route end to end (gate 8 step (a) of D-037). The gate 6
build replaces every file in `gds/`, `lef/`, `verilog/` and this folder.

## Why the GDS is hardened off GitHub

GitHub's `gds` job stops at six hours and cannot harden the design with the
Ethernet receiver in that time. The Tiny Tapeout organisers accept a locally
hardened GDS with its matching LEF and Verilog netlist committed to the repo
and packaged by Tiny Tapeout's custom GDS action
(`TinyTapeout/tt-gds-action/custom_gds@ttihp27a`, as in
`TinyTapeout/ttihp-analog-template`), with the build scripts, configuration,
tool and PDK versions and the timing and LVS reports alongside. Only the
hosted ttihp27a precheck on the packaged artifact has to pass on GitHub.

`.github/workflows/gds.yaml` packages `gds/tt_um_loom.gds`,
`lef/tt_um_loom.lef` and `verilog/tt_um_loom.nl.v` and runs the hosted
precheck on the result. It never runs LibreLane.

## The build

| Item | Value | Source |
|---|---|---|
| Job | Hazel (NC State HPC) Slurm job 2501345, node c023n03, 20 CPUs | `reports/summary.txt` |
| Design | erx 1fba210 + config variant v2 (`scripts/variants/v2_wirelen.json.part`) | `reports/summary.txt` |
| RTL | `src/`, `macro/` and `info.yaml` byte-identical to erx 4e5da76; only `src/config.json` differs (the v2 lines) | compared file by file |
| Started / ended | 2026-12-09T12:23:01-05:00 / 2026-12-10T10:01:28-05:00 (77,907 s) | `reports/summary.txt` |
| LibreLane | 3.1.0.dev8 (image `ghcr.io/librelane/librelane:3.1.0.dev8`) | `config/resolved.json` meta, `scripts/run.sh` |
| PDK | ihp-sg13cmos5l, IHP-Open-PDK e73adb4045731ddec21634146d536380057f6a26 (ciel) | `reports/summary.txt` |
| tt-support-tools | 53ac72e47ea11d042505263ca35e0a7683d12a86 (2026-12-03) | `reports/summary.txt` |
| Flow exit | rc=2: LibreLane's deferred setup-violation error at nom_slow | `reports/librelane_tail.log` |

The hosted precheck pins the same PDK commit for ihp-sg13cmos5l
(`precheck/action.yml` at ttihp27a). The ttihp27a gds action moved from
LibreLane 3.1.0.dev8 to 3.1.0rc1 on 2026-12-08; both pin ihp-sg13 to
e73adb40 (`librelane/pdk_hashes.yaml`).

## Results

| Check | Result | Report |
|---|---|---|
| Setup, nom_fast_1p32V_m40C | WS +6.574 ns, 0 violations | `reports/sta/summary.rpt` |
| Setup, nom_typ_1p20V_25C | WS +6.679 ns, 0 violations | same |
| Setup, nom_slow_1p08V_125C | WS -1.629 ns, TNS -2.768 ns, 4 violations, all from the SRAM macro's `A_DOUT[12]` | `reports/sta/nom_slow_1p08V_125C/violator_list.rpt` |
| Hold, all corners | WS +0.067 ns (fast), 0 violations | `reports/sta/summary.rpt` |
| Max slew | 4 violations at nom_slow; max cap 0 | same |
| LVS (Netgen) | Circuits match uniquely; 0 errors | `reports/lvs/lvs.netgen.rpt` |
| Antenna (after repair) | 0 violating nets, 0 violating pins | `reports/antenna/antenna_summary.rpt` |
| Detailed routing DRC | 0 at the last iteration | `reports/misc/metrics.csv` |
| Magic DRC | 57,924 errors, 12 illegal overlaps, inside the SRAM macro (known, `docs/tt_cmos5l_facts.md`; `ERROR_ON_MAGIC_DRC` false) | `reports/drc/drc.magic.rpt` |
| KLayout DRC | not run by this flow; the hosted precheck runs the SG13CMOS5L KLayout deck | `reports/manufacturability.rpt` |

Clock period 22 ns, die 1724.16 x 710.64 um (8x4 tiles), 114,989 instances.

## Files

- `config/config.json`: `src/config.json` as built (1fba210's plus the v2 lines).
- `config/user_config.json`, `config/config_merged.json`: written by
  `tt_tool.py --create-user-config --pdk ihp-sg13cmos5l`; LibreLane ran
  `config_merged.json`.
- `config/resolved.json`: LibreLane's resolved configuration.
- `scripts/`: the scripts that staged, uploaded, ran and collected the job
  (see below).
- `reports/`: `summary.txt` (written by `run.sh`), post-PnR STA
  (`57-openroad-stapostpnr`: summary and the small per-corner reports; the
  full `max.rpt`/`min.rpt` path reports are 6 to 13 MB each and are kept off
  the repo), Netgen LVS, Magic DRC, final antenna check, manufacturability
  summary, IR drop, synthesis statistics, `metrics.csv`, and the end of the
  LibreLane log (from line 53,850 of 53,987: LVS, the checkers, the warnings
  and the final error).
- `SHA256SUMS`: hashes of the committed GDS, LEF and netlist, and of the
  original files that were edited to remove paths (below).

Paths: in `config/resolved.json`, `reports/misc/irdrop.rpt`,
`reports/misc/klayout-streamout.log` and `reports/librelane_tail.log` the
job's working directory is replaced by `<RUN_DIR>` and the shared build
directory by `<BUILD_ROOT>`; nothing else is changed, apart from
`reports/misc/metrics.csv`, whose CRLF line ends the repo's
`.gitattributes` (`eol=lf`) turns into LF. In the scripts, the
same directories and the local clone are environment variables
(`HAZEL_BUILD_ROOT`, `HPCRUN_PROJECT_DIR`, `LOOM_REPO`), `hz` and `hz-rsync`
(the SSH wrappers for Hazel) are taken from `PATH`, and `squeue -u` uses
`$USER`.

## How it was run

1. `scripts/stage_local.sh` (WSL): exports erx 1fba210, inserts each
   variant's lines from `scripts/variants/` after
   `"RUN_POST_GRT_RESIZER_TIMING": 1,` in `src/config.json`, checks out
   tt-support-tools 53ac72e into `tt/`, and runs
   `tt_tool.py --create-user-config`. It staged four variants; job 2501345
   is `erx3_v2`.
2. `scripts/upload.sh`: copies the staged project to Hazel.
3. `scripts/stage_hazel.sh` (once, before): pulls the LibreLane images,
   fetches the PDK with ciel, and writes `run.sh` and `spec.json`.
4. `scripts/submit.sh`: copies `run.sh` into the project, writes
   `spec.json` (name `loom-harden-erx3v2`, 1,800 min), and submits it with
   hpcrun. `scripts/spec.json` is that file, rebuilt from the two scripts.
5. `scripts/run.sh` (the job): runs
   `python3 -m librelane --manual-pdk --pdk-root <PDK> --pdk ihp-sg13cmos5l --run-tag wokwi src/config_merged.json`
   in the LibreLane container and saves `final/`, `resolved.json` and the
   step reports to `results/`.
6. `scripts/collect.sh`: copies `results/` back.
