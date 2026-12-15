# Hazel login node, piped in with: hz 'bash -l -s' < stage_hazel.sh
# Staging only (no computing): pull the two LibreLane images GitHub's gds
# action uses, fetch the two IHP PDK versions they pin, and write run.sh and
# spec.json into each project dir (already rsynced to $B/proj/<name>).
set -e
source ~/.bashrc
B=${HAZEL_BUILD_ROOT:?set HAZEL_BUILD_ROOT to the shared build directory on Hazel}
mkdir -p $B/sif $B/pdk $B/apptainer_cache $B/apptainer_tmp
module load apptainer/1.4.2-1
export APPTAINER_CACHEDIR=$B/apptainer_cache APPTAINER_TMPDIR=$B/apptainer_tmp
T='taskset -c 0 nice -n 10'
for v in 3.1.0.dev4 3.1.0.dev8; do
  if [ ! -s $B/sif/librelane_$v.sif ]; then
    echo "== pull librelane:$v"
    $T apptainer pull $B/sif/librelane_$v.sif docker://ghcr.io/librelane/librelane:$v
  fi
done
ls -lh $B/sif
# PDK versions pinned in librelane/pdk_hashes.yaml (ihp-sg13 family)
for pair in "3.1.0.dev4 89d42ee6d2fd9b50b86a1aada6fee6673c3e6008" "3.1.0.dev8 e73adb4045731ddec21634146d536380057f6a26"; do
  set -- $pair
  if [ ! -d $B/pdk/ciel/ihp-sg13/versions/$2/ihp-sg13cmos5l ]; then
    echo "== ciel fetch ihp-sg13 $2"
    $T apptainer exec --bind /gpfs_common $B/sif/librelane_$1.sif \
      python3 -m ciel fetch --pdk-root $B/pdk --pdk-family ihp-sg13 $2 \
      || $T apptainer exec --bind /gpfs_common $B/sif/librelane_$1.sif ciel fetch --pdk-root $B/pdk --pdk-family ihp-sg13 $2
  fi
  ls $B/pdk/ciel/ihp-sg13/versions/$2/
done

for name in r19 erx; do
P=$B/proj/$name
cat > $P/run.sh <<'EOF'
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
EOF
cat > $P/spec.json <<EOF
{"schema":"hpcrun/jobspec/1","name":"loom-harden-$name","scheduler":"slurm",
 "account":"qrc_cpu","partition":"compute","qos":"normal",
 "nodes":1,"tasks_per_node":1,"cpus_per_task":20,"gpus_per_node":0,
 "mem_per_node_gb":96,"walltime_minutes":720,
 "environment":{"modules":[],"conda_env":null,"container":null,
                "vars":{"PYTHONUNBUFFERED":"1"}},
 "entrypoint":["bash","run.sh"],"inputs":[],"outputs":["results/*"],
 "retry_policy":{"maximum_attempts":1}}
EOF
done
quota_display 2>/dev/null | tail -5
echo STAGED
