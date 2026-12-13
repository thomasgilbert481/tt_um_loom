#!/bin/bash
# WSL, warm link: status of the 2026-12-09 sweep; pulls results of any job that wrote summary.txt.
HZ=hz
OUT=${OUT:-./back}
A=${HPCRUN_PROJECT_DIR:?set HPCRUN_PROJECT_DIR to the hpcrun loom-harden project directory}
$HZ "squeue -u "$USER" -o '%i %j %T %M %l %R'; sacct -j 2501338,2501342,2501345,2501352 -X -n -o JobID,JobName%22,State,Elapsed,NodeList"
for jw in "2501338 ihp27a-9 v0" "2501342 ihp27a-6 v1" "2501345 ihp27a-7 v2" "2501352 ihp27a-11 v5"; do
  set -- $jw; J=$1; WS=$A/$2; V=$3
  echo "=== $V $J"
  $HZ "R=$WS/runs/$J/work; cat \$R/results/summary.txt 2>/dev/null; ls -d \$R/runs/wokwi/[0-9]* 2>/dev/null | tail -1"
  if $HZ "grep -qE '^rc=' $WS/runs/$J/work/results/summary.txt 2>/dev/null"; then
    mkdir -p $OUT/$J
    [ -d $OUT/$J/results ] || $HZ "tar -C $WS/runs/$J/work -czf - results" | tar -xzf - -C $OUT/$J
    grep -E '^timing__(setup|hold)__ws|vio__count,|magic__' $OUT/$J/results/final/metrics.csv 2>/dev/null
  fi
done
