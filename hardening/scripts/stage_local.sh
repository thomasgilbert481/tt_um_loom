#!/usr/bin/env bash
# W-207: prepare the four gate-6 variant projects in WSL (~/hazel_build/stage),
# the stage_local_erx3.sh pattern, one project per variant, all from erx 1fba210
# (RUN_POST_GRT_RESIZER_TIMING 1). Each variant's src/config.json is 1fba210's with
# the lines of variants/<v>.json.part inserted after "RUN_POST_GRT_RESIZER_TIMING": 1,
# (top, user-editable part of the file). The project commit then carries the change,
# and the same lines can be committed on erx one variant per commit.
# Run from WSL: bash stage_local_sweep.sh     (no Hazel access; upload is upload_sweep.sh)
set -euo pipefail
ROOT=~/hazel_build
STAGE=$ROOT/stage
REPO=${LOOM_REPO:?set LOOM_REPO to a clone of tt_um_loom}
HERE=$(cd "$(dirname "$0")" && pwd)
BASE=1fba210
# variant, tt-support-tools commit, librelane. v0_dev4: 1fba210's config unchanged (empty
# part), built with the flow of the submission rebuild 2314884 (stage_local.sh r19: tools
# 0922544e, librelane 3.1.0.dev4; run.sh maps dev4 to PDK 89d42ee6). v1-v3: the flow of
# 2342030 and 2371930 (tools 53ac72e, librelane 3.1.0.dev8, PDK e73adb40).
VARIANTS=(
  "v0_dev4 0922544e6c7f6126047c3fba720b0437fa32a1b8 3.1.0.dev4"
  "v1_rccal 53ac72e 3.1.0.dev8"
  "v2_wirelen 53ac72e 3.1.0.dev8"
  "v3_margin 53ac72e 3.1.0.dev8"
)
mkdir -p "$STAGE" "$ROOT/tt_cache"

if [ ! -d "$ROOT/tt_cache/repo/.git" ]; then
  git clone -q https://github.com/TinyTapeout/tt-support-tools "$ROOT/tt_cache/repo"
fi
git -C "$ROOT/tt_cache/repo" fetch -q origin

for spec in "${VARIANTS[@]}"; do
  set -- $spec; v=$1 TOOLS=$2 LL=$3
  name=erx3_${v%%_*}            # erx3_v0 .. erx3_v3
  d=$STAGE/$name
  echo "== $name: loom $BASE + $v, tools $TOOLS, librelane $LL"
  rm -rf "$d"; mkdir -p "$d"
  git -C "$REPO" archive "$BASE" | tar -x -C "$d"
  anchor='  "RUN_POST_GRT_RESIZER_TIMING": 1,'
  [ "$(grep -cxF "$anchor" "$d/src/config.json")" = 1 ] || { echo "anchor not found once"; exit 1; }
  awk -v part="$HERE/variants/$v.json.part" -v a="$anchor" \
    '{print} $0==a {while ((getline l < part) > 0) print l}' "$d/src/config.json" > "$d/src/config.json.new"
  mv "$d/src/config.json.new" "$d/src/config.json"
  if [ ! -s "$HERE/variants/$v.json.part" ]; then   # v0: config must stay 1fba210's, content-wise
    diff -q <(git -C "$REPO" show "$BASE:src/config.json") "$d/src/config.json" >/dev/null \
      || diff <(git -C "$REPO" show "$BASE:src/config.json" | sed -e '$a\') "$d/src/config.json" \
      || { echo "$v: config changed"; exit 1; }
  fi
  python3 -c 'import json,sys; json.load(open(sys.argv[1]))' "$d/src/config.json"   # still valid JSON
  git -C "$ROOT/tt_cache/repo" worktree add -f -q --detach "$d/tt" "$TOOLS" 2>/dev/null || {
    rm -rf "$d/tt"; git clone -q "$ROOT/tt_cache/repo" "$d/tt"; git -C "$d/tt" checkout -q "$TOOLS"; }
  (cd "$d" && git init -q && git remote add origin https://github.com/thomasgilbert481/tt_um_loom \
     && printf 'tt/\nruns/\n' > .git/info/exclude && git add -A && \
     git -c user.name=thomasgilbert481 -c user.email=build@localhost commit -q -m "hazel build of $BASE + W-207 $v" )
  echo "$BASE+$v" > "$d/LOOM_COMMIT"; echo "$TOOLS" > "$d/TT_TOOLS_COMMIT"; echo "$LL" > "$d/LIBRELANE_VERSION"
  venv=$ROOT/venv_$TOOLS
  if [ ! -x "$venv/bin/python" ]; then
    python3 -m venv "$venv"; "$venv/bin/pip" install -q -r "$d/tt/requirements.txt"
  fi
  (cd "$d" && PATH="$venv/bin:$PATH" "$venv/bin/python" ./tt/tt_tool.py --create-user-config --pdk ihp-sg13cmos5l)
  # the variant's keys must survive the merge with their values
  python3 - "$d/src/config_merged.json" "$HERE/variants/$v.json.part" <<'EOF'
import json, re, sys
m = json.load(open(sys.argv[1]))
part = json.loads("{" + open(sys.argv[2]).read().strip().rstrip(",") + "}")
part.pop("//", None)
bad = [k for k, val in part.items() if m.get(k) != val]
print("merged keys:", sorted(part), "MISMATCH: " + str(bad) if bad else "all match")
assert m.get("RUN_POST_GRT_RESIZER_TIMING") in (1, True), "base setting lost"
sys.exit(1 if bad else 0)
EOF
  ls -l "$d/src/config_merged.json"
done
du -sh "$STAGE"/erx3_v*
