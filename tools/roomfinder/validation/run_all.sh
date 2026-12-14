#!/usr/bin/env bash
# Room finder on the 13 Commerce IV unit sheets (needs tools/headcount/src/, gitignored; see CLAUDE.md).
# Usage: tools/roomfinder/validation/run_all.sh OUT_DIR   (then compare.py OUT_DIR, solve_cmp.py OUT_DIR)
set -e
cd "$(dirname "$0")/../../.."
O=${1:?OUT_DIR}; mkdir -p "$O"
for f in tools/headcount/src/A-11*.pdf tools/headcount/src/A-120*.pdf; do
  python3 tools/roomfinder/find_rooms.py "$f" --out "$O" 2>&1 | tail -2 &
done; wait
