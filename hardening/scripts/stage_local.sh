#!/usr/bin/env bash
# W-227 copy for v16 (v2 config + SIGNOFF_SDC_FILE dir::loom.sdc only); the W-221/v14 lines below are the original header.
# W-221: stage gate-6 variant v14 in WSL (~/hazel_build/stage/erx3_v14), a copy of W-219's
# stage_local_sweep.sh for v12 plus option D: src/loom.sdc and the PNR_SDC_FILE /
# SIGNOFF_SDC_FILE keys. Base erx 1fba210, tt-support-tools 53ac72e, librelane 3.1.0.dev8.
# Run from WSL: bash stage_v14.sh. No Hazel access. Prints the merged-config key diff v12 -> v14.
set -euo pipefail
ROOT=~/hazel_build
STAGE=$ROOT/stage
REPO=${LOOM_REPO:?set LOOM_REPO to a clone of tt_um_loom}
HERE=$(cd "$(dirname "$0")" && pwd)
BASE=1fba210 TOOLS=53ac72e LL=3.1.0.dev8
git -C "$ROOT/tt_cache/repo" cat-file -e "$TOOLS^{commit}" || { echo "tools $TOOLS missing"; exit 1; }
[ -x "$ROOT/venv_$TOOLS/bin/python" ] || { echo "venv_$TOOLS missing"; exit 1; }
part=$HERE/variants/v16_v2_signoff_sdc.json.part
name=erx3_v16; d=$STAGE/$name
echo "== $name: loom $BASE + v2 + W-221 sign-off SDC, tools $TOOLS, librelane $LL"
rm -rf "$d"; mkdir -p "$d"
git -C "$REPO" archive "$BASE" | tar -x -C "$d"
anchor='  "RUN_POST_GRT_RESIZER_TIMING": 1,'
[ "$(grep -cxF "$anchor" "$d/src/config.json")" = 1 ] || { echo "anchor not found once"; exit 1; }
awk -v part="$part" -v a="$anchor" \
  '{print} $0==a {while ((getline l < part) > 0) print l}' "$d/src/config.json" > "$d/src/config.json.new"
mv "$d/src/config.json.new" "$d/src/config.json"
python3 -c 'import json,sys; json.load(open(sys.argv[1]))' "$d/src/config.json"
cp "$HERE/../config/loom.sdc" "$d/src/loom.sdc"
echo "-- config.json lines changed against $BASE: $(diff <(git -C "$REPO" show "$BASE:src/config.json") "$d/src/config.json" | grep -c '^[<>]' || true)"
git clone -q "$ROOT/tt_cache/repo" "$d/tt"; git -C "$d/tt" checkout -q "$TOOLS"
(cd "$d" && git init -q && git remote add origin https://github.com/thomasgilbert481/tt_um_loom \
   && printf 'tt/\nruns/\n' > .git/info/exclude && git add -A && \
   git -c user.name=thomasgilbert481 -c user.email=build@localhost commit -q -m "hazel build of $BASE + v2 + W-221 sign-off SDC" )
echo "$BASE+v16" > "$d/LOOM_COMMIT"; echo "$TOOLS" > "$d/TT_TOOLS_COMMIT"; echo "$LL" > "$d/LIBRELANE_VERSION"
venv=$ROOT/venv_$TOOLS
(cd "$d" && PATH="$venv/bin:$PATH" "$venv/bin/python" ./tt/tt_tool.py --create-user-config --pdk ihp-sg13cmos5l)
python3 - "$STAGE/erx3_v12/src/config_merged.json" "$d/src/config_merged.json" "$d/src/loom.sdc" <<'EOF'
import json, sys, os
a = json.load(open(sys.argv[1])); b = json.load(open(sys.argv[2]))
print("merged-config key diff erx3_v12 -> erx3_v16:")
for k in sorted(set(a) | set(b)):
    if a.get(k) != b.get(k):
        print(f"  {k}: {json.dumps(a.get(k))} -> {json.dumps(b.get(k))}")
inst = b["MACROS"]["RM_IHPSG13_1P_512x16_c2_bm_bist"]["instances"]["u_loom.u_imem.g_macro.u_macro.sram"]
assert [float(c) for c in inst["location"]] == [12.0, 40.0] and inst["orientation"] == "FS"
assert "meta" not in b, "meta present"
assert b["SIGNOFF_SDC_FILE"] == "dir::loom.sdc" and b.get("PNR_SDC_FILE") == a.get("PNR_SDC_FILE")
assert os.path.getsize(sys.argv[3]) > 0
print("checks ok: macro [12,40] FS, no meta, PNR SDC default, SIGNOFF_SDC_FILE dir::loom.sdc, src/loom.sdc present")
EOF
sha256sum "$d/src/loom.sdc" "$d/src/config.json" "$d/src/config_merged.json"
du -sh "$d"
