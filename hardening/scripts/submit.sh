# Hazel login node (STAGED by W-207, NOT RUN):
#   all four:      hz 'bash -l -s' < submit_sweep.sh
#   a subset:      hz 'bash -l -s -- v0' < submit_sweep.sh      (any of v0 v1 v2 v3)
# Gate-6 variants of erx 1fba210 (RUN_POST_GRT_RESIZER_TIMING 1), the submit_erx3.sh
# pattern, one hpcrun experiment per variant because each workspace allows 24 node-hours
# and 2 concurrent jobs: v1/v2/v3 -> ihp27a-6/7/8, v0 -> ihp27a-9.
# APPROVAL: Thomas approved ONE 16 h job on 2026-12-07 (2371930). These are up to four more
# 16 h x 1 node x 20 core jobs (64 node-hours ceiling); the director decides before running.
# Projects must already be at $B/proj/erx3_v{0,1,2,3} (stage_local_sweep.sh, upload_sweep.sh).
#   v0 dev4    1fba210 config unchanged, tools 0922544e + librelane 3.1.0.dev4 + PDK 89d42ee6
#              (the flow of the submission rebuild 2314884); run.sh picks image and PDK from
#              the project's LIBRELANE_VERSION file
#   v1 rccal   LAYERS_RC cap x1.9 on Metal1-4 + GRT_RESIZER_SETUP_SLACK_MARGIN 1.0   (dev8)
#   v2 wirelen DESIGN_REPAIR_MAX_WIRE_LENGTH 600 + GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH 400   (dev8)
#   v3 margin  PL_RESIZER_SETUP_SLACK_MARGIN 2.0 + GRT_RESIZER_SETUP_SLACK_MARGIN 5.0   (dev8)
set -e
source ~/.bashrc
B=${HAZEL_BUILD_ROOT:?set HAZEL_BUILD_ROOT to the shared build directory on Hazel}
for v in ${*:-v0 v1 v2 v3}; do
  P=$B/proj/erx3_$v
  case $v in
    v0) i=9; WHAT="v0 dev4: config unchanged, librelane 3.1.0.dev4 + PDK 89d42ee6 as 2314884" ;;
    v1) i=6; WHAT="v1 rccal: LAYERS_RC cap x1.9, GRT setup margin 1.0 ns" ;;
    v2) i=7; WHAT="v2 wirelen: repair max wire length 600 um (GPL), 400 um (GRT)" ;;
    v3) i=8; WHAT="v3 margin: setup margin 2.0 ns post-CTS, 5.0 ns post-GRT" ;;
    *) echo "unknown variant $v"; exit 2 ;;
  esac
  echo "=== erx3_$v ($(cat $P/LOOM_COMMIT), librelane $(cat $P/LIBRELANE_VERSION)) -> experiment ihp27a-$i"
  test -s $P/src/config_merged.json
  test -s $B/sif/librelane_$(cat $P/LIBRELANE_VERSION).sif   # dev4 image pulled by stage_hazel.sh
  case $(cat $P/LIBRELANE_VERSION) in 3.1.0.dev4) test -d $B/pdk/ciel/ihp-sg13/versions/89d42ee6d2fd9b50b86a1aada6fee6673c3e6008/ihp-sg13cmos5l ;; esac
  rm -rf $P/.github $P/scripts/quickstart.sh
  cp $B/proj/erx/run.sh $P/run.sh
  sed -e "s/loom-harden-erx\"/loom-harden-erx3$v\"/" -e 's/"walltime_minutes":[0-9]*/"walltime_minutes":1800/' \
      $B/proj/erx/spec.json > $P/spec.json
  grep -o '"name":"[^"]*"\|"walltime_minutes":[0-9]*' $P/spec.json
  grep -q '"walltime_minutes":1800' $P/spec.json || { echo "walltime not 30 h"; exit 1; }
  ~/bin/hpcrun ws --project loom-harden --experiment ihp27a-$i --max-node-hours 32 --max-gpu-hours 0 | head -c 400; echo
  export HPCRUN_WS=$HPCRUN_ROOT/loom-harden/ihp27a-$i
  ~/bin/hpcrun rev new --from-dir $P --spec $P/spec.json \
     --reason "W-207 gate-6 variant of erx 1fba210: $WHAT; 2342030 missed setup -5.91 ns" | head -c 500; echo
  ~/bin/hpcrun validate | head -c 1200; echo
  ~/bin/hpcrun submit --approve | head -c 800; echo
done
squeue -u "$USER" -o '%i %j %T %M %l %C'
