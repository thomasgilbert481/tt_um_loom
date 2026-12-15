#!/bin/bash
# W-221, WSL, Hazel link warm: upload staged erx3_v16 to $B/proj/erx3_v16 (W-219 upload_sweep.sh pattern).
# STAGED, NOT RUN by W-221. usage: bash upload_v14.sh
set -euo pipefail
B=${HAZEL_BUILD_ROOT:?set HAZEL_BUILD_ROOT to the shared build directory on Hazel}
n=erx3_v16; D=~/hazel_build/stage/$n
[ -s $D/src/config_merged.json ] && [ -s $D/src/loom.sdc ] || { echo "$n not staged"; exit 1; }
grep -rl sudo $D/src $D/*.sh 2>/dev/null && { echo "SUDO FOUND in $n"; exit 1; } || true
hz-rsync -a $D/ hazel:$B/proj/$n/ && echo "RSYNC_OK $n"
