#!/bin/bash
# W-207, WSL, Hazel link warm: upload the four staged variant projects (stage_local_sweep.sh)
# to $B/proj/erx3_v{0,1,2,3}/ with hz-rsync, as stage_iso.sh uploads its project. Not run by W-207.
set -euo pipefail
B=${HAZEL_BUILD_ROOT:?set HAZEL_BUILD_ROOT to the shared build directory on Hazel}
for n in erx3_v0 erx3_v1 erx3_v2 erx3_v3; do
  D=~/hazel_build/stage/$n
  [ -s $D/src/config_merged.json ] || { echo "$n not staged"; exit 1; }
  grep -rl sudo $D/src $D/*.sh 2>/dev/null && { echo "SUDO FOUND in $n"; exit 1; } || true
  hz-rsync -a $D/ hazel:$B/proj/$n/ && echo "RSYNC_OK $n"
done
