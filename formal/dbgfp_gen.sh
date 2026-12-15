#!/bin/bash
# Generate the models of the dbgfp group (formal/README.md, DBG-FP; W-228)
# from the RTL in ../src, into formal/dbgfp_gen/ (not committed):
#
#   dbgfp_gen/rtl/    the chip as it is
#   dbgfp_gen/novd/   negative control: loom_core.v with dbg_rd_done's `~vd`
#                     term made 1, so a debug read of r0..r7 completes while D
#                     holds an instruction and rf_ra_addr comes from A_DOUT
#   dbgfp_gen/noreg/  negative control: rf_ra_addr = d_f_ra always, so the
#                     register the host reads is chosen by A_DOUT
#
# Each holds dbgfp_step.il (the everted next-state function, dbgfp_prep.ys)
# and dbgfp_top.v (the two-evaluation miter, dbgfp_gen_top.py). The RTL
# model is also put through dbgfp_check.ys (no undriven net reaches logic).
# A mutant is applied only if its source line is found exactly once, so a
# change to that line of loom_core.v stops this script instead of silently
# proving a control that no longer tests anything.
#
# scripts/formal.sh runs this before the group's tasks. By hand, from the
# repo root in the dev shell (source scripts/dev_env.sh):
#   bash formal/dbgfp_gen.sh
# About 15 s.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
PY="${LOOM_PY:-python3}"
OUT=dbgfp_gen
rm -rf "$OUT"
mkdir -p "$OUT"

run_yosys() { # <log> <script>: quiet, the log kept; on failure its tail
  if ! yosys -q -l "$1" "$2" > /dev/null 2>&1; then
    echo "dbgfp_gen: yosys failed on $2; end of $1:" >&2
    tail -20 "$1" >&2
    exit 1
  fi
}

mutate() { # <dir> <original line> <replacement line>
  local n
  n=$(grep -cxF -- "$2" ../src/loom_core.v || true)
  if [ "$n" != 1 ]; then
    echo "dbgfp_gen: mutant source line found $n times in src/loom_core.v (want 1): $2" >&2
    exit 1
  fi
  awk -v o="$2" -v r="$3" '$0 == o { print r; next } { print }' ../src/loom_core.v > "$1/loom_core.v"
}

for v in rtl novd noreg; do
  d="$OUT/$v"
  mkdir -p "$d"
  core=../src/loom_core.v
  case $v in
    novd)  mutate "$d" \
             '                     & (~dbg_is_reg | dbg_running | ~vd);' \
             '                     & (~dbg_is_reg | dbg_running | 1'"'"'b1);  // dbgfp mutant novd'
           core="$d/loom_core.v" ;;
    noreg) mutate "$d" \
             '  wire [2:0] rf_ra_addr   = vd ? d_f_ra : h_dbg_reg[2:0];' \
             '  wire [2:0] rf_ra_addr   = d_f_ra;  // dbgfp mutant noreg'
           core="$d/loom_core.v" ;;
  esac
  sed -e "s#@CORE@#$core#" -e "s#@OUT@#$d#g" dbgfp_prep.ys > "$d/prep.ys"
  run_yosys "$d/prep.log" "$d/prep.ys"
  "$PY" dbgfp_gen_top.py "$d/dbgfp_step.json" "$d/dbgfp_top.v" | sed "s/^/dbgfp_gen $v: /"
  if [ $v = rtl ]; then
    sed -e "s#@OUT@#$d#g" dbgfp_check.ys > "$d/check.ys"
    run_yosys "$d/check.log" "$d/check.ys"
  fi
done
echo "dbgfp_gen: models written to formal/$OUT/{rtl,novd,noreg}"
