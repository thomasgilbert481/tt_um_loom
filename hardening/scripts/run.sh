#!/bin/bash
# LibreLane hardening of one Loom commit, same image, PDK and config as the
# gds action's `tt_tool.py --harden`, run offline with the pre-fetched PDK.
set -uo pipefail
B=${HAZEL_BUILD_ROOT:?set HAZEL_BUILD_ROOT to the shared build directory on Hazel}
LL=$(cat LIBRELANE_VERSION)
case $LL in
  3.1.0.dev4) PV=89d42ee6d2fd9b50b86a1aada6fee6673c3e6008 ;;
  3.1.0.dev8) PV=e73adb4045731ddec21634146d536380057f6a26 ;;
  *) echo "unknown librelane $LL"; exit 2 ;;
esac
PDKR=$B/pdk/ciel/ihp-sg13/versions/$PV
module load apptainer/1.4.2-1
cd "$(pwd -P)"   # /share is a symlink the container cannot see
mkdir -p results runs/wokwi
export TMPDIR=/tmp/ll_${SLURM_JOB_ID:-x}; mkdir -p $TMPDIR
start=$(date +%s)
{ echo "host=$(hostname) cpus=${SLURM_CPUS_PER_TASK:-?} job=${SLURM_JOB_ID:-?}"
  echo "loom=$(cat LOOM_COMMIT) tools=$(cat TT_TOOLS_COMMIT) librelane=$LL pdk=$PV"
  echo "start=$(date -Is)"; } > results/summary.txt
apptainer exec --cleanenv --bind /gpfs_common --bind /tmp \
  --env TMPDIR=$TMPDIR,HOME=$PWD,CI=1 $B/sif/librelane_$LL.sif \
  python3 -m librelane --manual-pdk --pdk-root $PDKR --pdk ihp-sg13cmos5l \
    --run-tag wokwi --force-run-dir runs/wokwi --hide-progress-bar \
    src/config_merged.json > results/librelane.log 2>&1
rc=$?
{ echo "rc=$rc end=$(date -Is) elapsed_s=$(( $(date +%s) - start ))"
  sha256sum runs/wokwi/final/*/tt_um_loom.*.v 2>/dev/null; } >> results/summary.txt
cp -r runs/wokwi/final results/final 2>/dev/null
cp runs/wokwi/resolved.json results/ 2>/dev/null
# step reports and logs, not the big intermediate databases
find runs/wokwi -maxdepth 3 \( -path '*/reports/*' -o -name '*.log' -o -name '*.rpt' -o -name 'metrics.*' \) -size -20M -print0 \
  | tar --null -czf results/steps.tgz -T - 2>/dev/null
exit $rc
