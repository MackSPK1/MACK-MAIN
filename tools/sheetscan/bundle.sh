#!/bin/bash
# Copy Sheet Scan into the mack-two-phase-plan-review skill so it runs wherever the skill runs
# (the weekday bid intake included). Run after any change to tools/sheetscan, then bump the plugin version.
set -euo pipefail
cd "$(dirname "$0")/../.."
DEST=plugins/mack-fire-division/skills/mack-two-phase-plan-review/scripts/sheetscan
rm -rf "$DEST"
mkdir -p "$DEST/sheetscan"
cp tools/sheetscan/scan.py tools/sheetscan/phasea.py "$DEST/"
cp tools/sheetscan/sheetscan/*.py "$DEST/sheetscan/"
cp tools/sheetscan/README.md "$DEST/README.md"
echo "Bundled from tools/sheetscan at $(git rev-parse --short HEAD) on $(date +%Y-%m-%d)." > "$DEST/BUNDLED_FROM.txt"
echo "bundled -> $DEST"
