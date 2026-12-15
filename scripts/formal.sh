#!/bin/bash
# Run the L4 formal proofs (docs/VERIFICATION.md L4). Exit status is non-zero
# if any property group does not end in the state formal/README.md records.
#
#     bash scripts/formal.sh              # every group, every task
#     bash scripts/formal.sh quick        # skip the bounded runs that an
#                                         # unbounded proof in the same group
#                                         # already subsumes
#     bash scripts/formal.sh fifo sched   # named groups only
#
# From Windows (Git Bash or the Claude Code Bash tool) run it through WSL:
#
#     MSYS_NO_PATHCONV=1 wsl -d Ubuntu -- bash /mnt/c/Users/Thoma/asic/tt_um_loom/scripts/formal.sh
#
# Use a script file like this one rather than a one-liner: shell variables in
# commands passed through wsl.exe are expanded (to nothing) before bash sees
# them.
#
# Two properties of VERIFICATION.md L4 do not hold as worded and are recorded
# as findings in formal/README.md (F-1, TIMER-1; F-4, ISO-1 with the host's
# debug port in play). Their tasks (timer:xfail, iso:dbg, iso:xfail) carry
# `expect fail` in the .sby file, so this script is green while the findings
# stand and goes red the day the behaviour changes without the record being
# updated. There is no separate list of expected failures to keep in sync.
# F-2 (PIN-1) was a finding too until D-023 fixed the design; its assertions
# are ordinary proofs now.
#
# Engine, mode, depth and result per property are recorded in
# formal/README.md; this script only decides pass or fail.

set -u
cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 1
# shellcheck disable=SC1091
source scripts/dev_env.sh

# Every group, cheapest first so a broken harness shows up in seconds. `iso`
# is last and is by far the most expensive: it is the only two-copy harness.
# `erx012` and `erx12_d012` are the Ethernet receiver (D-037) at draft 0.12;
# `erx.sby` and `erx12.sby` are the 0.11 record (W-191) and no longer match
# the RTL, so they are not listed (run them by name only on a 0.11 tree).
# `erx012:deep` holds the four assertions that need a lock or Q_DATA and
# runs long (abc pdr), so `quick` skips it, with `erx012:bmc`; and the two
# long ERX-12 cases (`erx12_d012:c1`, `c3`, about 8 minutes each).
# `iso_erx` (W-206) is ISO-1 with the receiver (D-037) as a split proof:
# `prove_t0..3` (the cores, receivers cut at their ports, about 1 h each,
# formal/README.md) and `lemma` (the receivers, seconds), plus two
# `expect fail` negative controls. It replaces `iso:prove`, which does
# not close with the receiver in (Hazel 2342041, 41,400 s) and is kept
# in iso.sby only as the record: ALWAYS_SKIP leaves it out.
# `dbgfp` (W-228) proves the setup false path of src/loom.sdc false on the
# whole chip; its models are generated from src/ by formal/dbgfp_gen.sh,
# which this script runs first (a group with a formal/<group>_gen.sh gets
# that step, and the group fails if it does). Its two `_pdr` negative
# controls take minutes, so `quick` skips them.
GROUPS_ALL="isa fifo timer pins etx erx012 erx12_d012 spi isacore sched wait dbgfp iso iso_erx"

# What `quick` leaves out: bounded runs that an unbounded proof in the same
# group already subsumes, the two long ERX-12 cases, plus the long ISO-1 and
# WAIT-1 runs, which belong to the `formal-full` nightly of
# docs/VERIFICATION.md and not to `formal-quick` (iso_erx:prove_t<n> is about
# 39 to 59 minutes four at once, iso:bmc 14 to 37, wait:bmc 3).
QUICK_SKIP="sched:bmc isacore:bmc spi:bmc erx012:bmc erx012:deep erx12_d012:c1 erx12_d012:c3 iso:bmc iso:prove iso_erx:prove_t0 iso_erx:prove_t1 iso_erx:prove_t2 iso_erx:prove_t3 wait:bmc wait:cover dbgfp:novd_pdr dbgfp:noreg_pdr"
ALWAYS_SKIP="iso:prove"

# An `expect fail` task passes when sby finds a counterexample, any
# counterexample. EXPECT_AT says which one each must find (review W-209): a
# task listed here passes only if its log also matches the pattern (grep -E
# on <group>_<task>/logfile.txt). smtbmc names the failed assertion (by
# label where it has one, else file:line) and the step; btormc names only
# the bad-state index and the bound, which is what is matched for its tasks
# (the index moves if assertions are added to that harness: update it then).
EXPECT_AT='
timer:xfail    failed assertion .* at loom_timer_props\.v:71\..* step 4
spi:xfail      failed assertion .* at loom_spi_props\.v:118\..* step 63
wait:xfail     bad state property 4 reachable at bound k = 17
iso:dbg        bad state property 26 reachable at bound k = 5
iso:xfail      bad state property 26 reachable at bound k = 5
iso_erx:nopre  failed assertion loom_iso_miter\.rxin_we at .* step 5
iso_erx:never  failed assertion loom_iso_miter\.rxin_we at .* step 8
iso_erx:lbreak failed assertion loom_iso_erx_lemma\.erx_s_ph at .* step 2
iso_erx:lsync  failed assertion loom_iso_erx_lemma\.erx_s_ph at .* step 2
iso_erx:lwval  failed assertion loom_iso_erx_lemma\.erx_v_cs at .* step 2
dbgfp:novd     failed assertion dbgfp_top\.dbgfp_same at
dbgfp:noreg    failed assertion dbgfp_top\.dbgfp_same at
dbgfp:novd_pdr failed assertion dbgfp_top\.dbgfp_same at .* step [0-9]+
dbgfp:noreg_pdr failed assertion dbgfp_top\.dbgfp_same at .* step [0-9]+
'

mode="full"
case "${1:-}" in
  quick) mode="quick"; shift ;;
  full)  shift ;;
esac

groups="$*"
[ -n "$groups" ] || groups="$GROUPS_ALL"

if ! command -v sby >/dev/null 2>&1; then
  echo "formal: sby not found. scripts/dev_env.sh needs the OSS CAD Suite." >&2
  exit 1
fi

fail=0
results=""

# The ISA properties are generated from isa/isa.yaml, like every other
# generated file in this repo: check they are fresh before proving anything.
echo "=== generated ISA properties ==="
if "$LOOM_PY" formal/gen_isa_props.py --check; then
  results="$results
  isa:generated PASS"
else
  results="$results
  isa:generated FAIL (run \"\$LOOM_PY\" formal/gen_isa_props.py)"
  fail=1
fi

cd formal || exit 1

for g in $groups; do
  if [ ! -f "$g.sby" ]; then
    echo "formal: no such property group '$g' (formal/$g.sby)" >&2
    fail=1
    continue
  fi
  echo
  echo "=== $g ==="
  # A group whose models are generated from src/ (dbgfp) generates them
  # first; if that fails, its tasks are not run and the group fails.
  if [ -f "${g}_gen.sh" ]; then
    if bash "${g}_gen.sh"; then
      results="$results
  $g:generated PASS"
    else
      echo "  $g:generated FAIL"
      results="$results
  $g:generated FAIL (formal/${g}_gen.sh)"
      fail=1
      continue
    fi
  fi
  # The task names are the first words of the lines of the file's [tasks]
  # section (a second word is an sby task group, as in etx.sby's `t0 term`).
  tasks=$(sed -n '/^\[tasks\]/,/^\[options\]/p' "$g.sby" \
          | sed -n 's/^\([A-Za-z0-9_]\{1,\}\)\([[:space:]].*\)\{0,1\}$/\1/p')
  for t in $tasks; do
    case " $ALWAYS_SKIP " in
      *" $g:$t "*) echo "  $g:$t SKIP (superseded, see formal/README.md)"
                   continue ;;
    esac
    case " $QUICK_SKIP " in
      *" $g:$t "*) if [ "$mode" = "quick" ]; then
                     echo "  $g:$t SKIP (quick)"
                     continue
                   fi ;;
    esac
    start=$(date +%s)
    if sby -f "$g.sby" "$t" >/dev/null 2>&1; then
      st="PASS"
    else
      st="FAIL"
      fail=1
    fi
    end=$(date +%s)
    pat=$(printf '%s\n' "$EXPECT_AT" \
          | awk -v k="$g:$t" '$1 == k { sub(/^[^ ]+ +/, ""); print; exit }')
    if [ "$st" = "PASS" ] && [ -n "$pat" ] \
       && ! grep -Eq "$pat" "${g}_$t/logfile.txt"; then
      st="FAIL (counterexample is not the expected one: $pat)"
      fail=1
    fi
    echo "  $g:$t $st ($((end - start)) s)"
    results="$results
  $g:$t $st"
  done
done

echo
echo "=== formal summary ==="
echo "$results"
echo
if [ "$fail" -eq 0 ]; then
  echo "ALL FORMAL PROPERTY GROUPS AS RECORDED IN formal/README.md"
else
  echo "SOME FORMAL PROPERTY GROUPS DIFFER FROM formal/README.md"
fi
exit "$fail"
