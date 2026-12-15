#!/bin/bash
# W-224 (NOT RUN by W-224: the link was cold). WSL, warm link only:
#   MSYS_NO_PATHCONV=1 wsl -d Ubuntu -- bash <director/hazel_build in WSL>/collect_v15.sh [JOB WS]
# default JOB 2771073 WS ihp27a-21 (v15). Status of the job; once its run.sh wrote rc= to summary.txt:
#  1. results/ (as collect_v911.sh: summary.txt, final/, resolved.json, librelane.log, steps.tgz), and
#  2. what collect_v911.sh does not pull and commit_build.sh wants: the project files the job ran,
#     from the Hazel run directory itself (src/ with config.json, config_merged.json, user_config.json,
#     loom.sdc and the RTL; LOOM_COMMIT, TT_TOOLS_COMMIT, LIBRELANE_VERSION, run.sh, spec.json), so the
#     record's config is the built one, not the laptop's stage copy; and the sacct line.
# Into director/hazel_build/back/<JOB>/; then prints the gate 6 verdict from final/metrics.csv.
set -uo pipefail
J=${1:-2771073}; W=${2:-ihp27a-21}
HZ=hz
OUT=${OUT:-./back}
OUT=$OUT/$J
A=${HPCRUN_PROJECT_DIR:?set HPCRUN_PROJECT_DIR to the hpcrun loom-harden project directory}
R=$A/$W/runs/$J/work
$HZ "squeue -u "$USER" -o '%i %j %T %M %l %R'; sacct -j $J -X -n -o JobID,JobName%22,State,Elapsed,NodeList"
$HZ "cat $R/results/summary.txt 2>/dev/null; ls $R/runs/wokwi 2>/dev/null | grep -E '^[0-9]' | tail -1; cat $R/runs/wokwi/error.log 2>/dev/null | head -2"
$HZ "grep -qE '^rc=' $R/results/summary.txt 2>/dev/null" || { echo "job $J has not finished (no rc= in summary.txt)"; exit 0; }
mkdir -p "$OUT"
[ -d "$OUT/results" ] || $HZ "tar -C $R -czf - results" | tar -xzf - -C "$OUT"
[ -d "$OUT/src" ] || $HZ "tar -C $R -czf - src LOOM_COMMIT TT_TOOLS_COMMIT LIBRELANE_VERSION run.sh spec.json" | tar -xzf - -C "$OUT"
$HZ "sacct -j $J -n -P -o JobID,JobName,State,ExitCode,Elapsed,NodeList,AllocCPUS,MaxRSS" > "$OUT/sacct.txt"
echo "== $OUT"; ls "$OUT" "$OUT/src" | tr '\n' ' '; echo
for f in results/summary.txt results/final/gds/tt_um_loom.gds results/final/lef/tt_um_loom.lef \
         results/final/nl/tt_um_loom.nl.v results/steps.tgz results/resolved.json src/config.json src/loom.sdc; do
  [ -s "$OUT/$f" ] && echo "ok $f" || echo "MISSING $f"
done
cat "$OUT/results/summary.txt"
( cd "$OUT/results" && sha256sum final/nl/tt_um_loom.nl.v final/gds/tt_um_loom.gds final/lef/tt_um_loom.lef )
M=$OUT/results/final/metrics.csv
tr -d '\r' < "$M" | grep -E '^timing__(setup|hold)(_vio)?__(ws|count)__corner|^design__lvs_error__count,|^route__drc_errors,|^antenna__violating__nets,|^magic__'
tr -d '\r' < "$M" | awk -F, -v rc="$(sed -n 's/^rc=\([0-9]*\).*/\1/p' "$OUT/results/summary.txt")" '
  /^timing__(setup|hold)__ws__corner:/ { n++; if ($2 + 0 < 0) bad = bad " " $1 }
  /^timing__(setup|hold)_vio__count__corner:/ { if ($2 + 0 != 0) bad = bad " " $1 }
  /^design__lvs_error__count,/ { if ($2 + 0 != 0) bad = bad " lvs" }
  END { if (rc == "0" && n == 6 && bad == "") print "GATE6 PASS (rc=0, 3 corners setup+hold >= 0, 0 violations, LVS 0)";
        else print "GATE6 FAIL: rc=" rc ", ws metrics " n " of 6," bad }'
