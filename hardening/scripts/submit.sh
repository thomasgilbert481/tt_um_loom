# Hazel login node. W-227. One 30 h x 1 node x 20 core job (director decides).
#   from WSL:  bash upload_v14.sh && hz 'bash -l -s' < submit_v14.sh
# v14 = v12 (2754994, ihp27a-18) + src/loom.sdc via PNR_SDC_FILE / SIGNOFF_SDC_FILE -> experiment ihp27a-20
# (ihp27a-19 is held for W-219's staged v13).
set -e
source ~/.bashrc
B=${HAZEL_BUILD_ROOT:?set HAZEL_BUILD_ROOT to the shared build directory on Hazel}
P=$B/proj/erx3_v16; i=22
WHAT="v16: v2 config (wire length 600/400, routed clean in 2501345) + sign-off SDC only (false path imem A_DOUT -> h_dbg_rdata, W-218, W-221); PnR as v2"
test -s $P/src/config_merged.json; test -s $P/src/loom.sdc
grep -q '"location": \[12, 40\]' $P/src/config.json
grep -q 'substituting_steps' $P/src/config_merged.json && { echo 'meta present'; exit 1; } || true
grep -q '"SIGNOFF_SDC_FILE": "dir::loom.sdc"' $P/src/config_merged.json || { echo 'SIGNOFF_SDC_FILE lost'; exit 1; }
test "$(cat $P/LIBRELANE_VERSION)" = 3.1.0.dev8
test -s $B/sif/librelane_$(cat $P/LIBRELANE_VERSION).sif
rm -rf $P/.github $P/scripts/quickstart.sh
cp $B/proj/erx/run.sh $P/run.sh
sed -e "s/loom-harden-erx\"/loom-harden-erx3v16\"/" -e 's/"walltime_minutes":[0-9]*/"walltime_minutes":1800/' \
    $B/proj/erx/spec.json > $P/spec.json
grep -q '"walltime_minutes":1800' $P/spec.json || { echo "walltime not 30 h"; exit 1; }
~/bin/hpcrun ws --project loom-harden --experiment ihp27a-$i --max-node-hours 32 --max-gpu-hours 0 | head -c 400; echo
export HPCRUN_WS=$HPCRUN_ROOT/loom-harden/ihp27a-$i
~/bin/hpcrun rev new --from-dir $P --spec $P/spec.json --reason "W-227 gate-6 variant of erx 1fba210: $WHAT" | head -c 500; echo
~/bin/hpcrun validate | head -c 1200; echo
~/bin/hpcrun submit --approve | head -c 800; echo
squeue -u "$USER" -o '%i %j %T %M %l %C'
