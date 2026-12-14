#!/bin/bash
# Build the org plugin zips from plugins/mack-fire-division:
#   "mack-fire-division v<ver>.zip"         - Rod's full pack
#   "mack-fire-division v<ver> - Team.zip"  - same, minus Rod's personal skills (TEAM_DROP)
# Usage: plugins/build_zips.sh [OUT_DIR]   (default: plugins/dist, gitignored)
# Base check first (plugins/README.md): the newest zip in the Fire Division Library is the current version.
set -euo pipefail
cd "$(dirname "$0")"
python3 -I check_skills.py
TEAM_DROP=(division-transition mack-drafting-rods-emails greg-knowledge-capture)
SRC=mack-fire-division
OUT=$(realpath -m "${1:-dist}")
VER=$(python3 -c "import json;print(json.load(open('$SRC/.claude-plugin/plugin.json'))['version'])")
mkdir -p "$OUT"
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

# full
(cd "$SRC" && rm -f "$OUT/mack-fire-division v$VER.zip" && zip -qrX "$OUT/mack-fire-division v$VER.zip" .claude-plugin CHANGELOG.md skills -x '*/__pycache__/*' '*.pyc')

# team
cp -r "$SRC" "$TMP/team"
for s in "${TEAM_DROP[@]}"; do rm -rf "$TMP/team/skills/$s"; done
python3 - "$TMP/team" "${TEAM_DROP[@]}" <<'PY'
import json, os, re, sys
root, drop = sys.argv[1], sys.argv[2:]
pj = os.path.join(root, ".claude-plugin", "plugin.json")
j = json.load(open(pj))
j["description"] = ("Team build. " + j["description"]).replace(", Greg capture, division hub and Rod's email voice", " and division hub")
if len(j["description"]) > 500:
    sys.exit(f"Team plugin description {len(j['description'])} chars > 500 (install fails)")
json.dump(j, open(pj, "w"), indent=2)
# point leftover mentions of the dropped skills somewhere a team member can follow
fix = {
    "to the hiring conversation with Scott in `division-transition`": "to Rod for the hiring conversation with Scott",
    "log his reasoning in `greg-knowledge-capture`": "send his reasoning to Rod for `Greg Capture/Greg Notes.md` in the Library",
    "## During the transition (overlaps `greg-knowledge-capture`)": "## During the transition",
}
left = []
for dp, _, fs in os.walk(os.path.join(root, "skills")):
    for f in fs:
        if not f.endswith(".md"):
            continue
        p = os.path.join(dp, f)
        s = open(p).read()
        for a, b in fix.items():
            s = s.replace(a, b)
        open(p, "w").write(s)
        for d in drop:
            if d in s:
                left.append(f"{os.path.relpath(p, root)}: {d}")
if left:
    sys.exit("Team build still mentions dropped skills:\n" + "\n".join(left))
PY
(cd "$TMP/team" && rm -f "$OUT/mack-fire-division v$VER - Team.zip" && zip -qrX "$OUT/mack-fire-division v$VER - Team.zip" .claude-plugin CHANGELOG.md skills -x '*/__pycache__/*' '*.pyc')
ls -la "$OUT"/*"v$VER"*
