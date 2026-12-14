# Room Finder: Validation Against Commerce IV Rev 3 (bid record)

Dec 14, 2026. GMP sheets A-110 to A-120 (13 unit RCPs). The bid record (`tools/headcount/fx/solved.json`) was not touched; all runs were in a scratch copy.

## Scale gate

All 13 unit RCPs: CONFIRMED by Sheet Scan, 36 px/ft. 2B, 2C and 2D needed the touching-view split (floor plan and RCP drawn touching).

## Room outlines vs the hand-traced rooms (`tools/headcount/build/rooms.py`)

112 hand rooms. Each is matched to the auto room that overlaps it best (IoU = overlap / union).

| IoU | Rooms |
|---|---|
| 0.90 or better | 51 |
| 0.75 - 0.90 | 37 |
| under 0.75 | 24 |
| median | 0.89 |

Area: the auto rooms run 3 in. into the walls (heavy, Rod Dec 14). The hand traces ran about 0.3 ft into the wall, so the areas land close to them (1A bedroom 149 vs 146 sf, coat 8.8 vs 9).

## Head count: Rev 3 solver and settings on each set of rooms

| | Heads (13 unit types, one of each) |
|---|---|
| Bid record (Rev 3) | 162 |
| Hand-traced rooms, rerun | 162 (matches) |
| Auto, tagged rooms only | 121 |
| Auto, untagged spaces 10 sf and up | +61 (balconies, junk fragments, the ACC sheets) |

**Not a count of record.** Why the tagged-only number is light:

- **ACC sheets (1E-ACC, 2C-ACC):** no room tags on the plan at all, so every room is UNTAGGED. Now flagged at the view level.
- **1E coat closet (8 sf):** not found. Open.
- **Master bedrooms on 2C and 2D:** split in two by a hatched soffit or beam band drawn as two lines. A split counts heavy (more heads), so it's the safer miss.
  - A per-pixel "hatch inside means ceiling" test was tried. It opened real walls (the 1A bedroom merged into the living room) and was backed out. Merging loses heads.
- **Dens and vestibules (Rod, Dec 14):** dens can be open, so a den merged with the living room through a cased opening is one space and head spacing governs (2A Den, 2C-ACC Den). That's correct, not a miss, even though Rev 3 traced them separately. Vestibules are normally behind a door, so a vestibule merged with another space is flagged to find the door on the floor plan (3A Vest/closet). Whether a cased opening counts as a wall is on the Code Calls question list.
- **Untagged junk:** wall cavities and chases of 10-35 sf come out as spaces. They still need to be told apart from real closets before the untagged list can be counted.

## Next

1. Find the 1E coat closet. Small rooms must never be missed.
2. Sort untagged spaces: balcony (exterior, open on one side), chase or cavity (no door, narrow), real room.
3. Soffit bands: decide by the band's own two lines (both thin, parallel, room-long) rather than by hatch.
4. Rerun the solver comparison after each change. Target: tagged plus real untagged equals the hand count per unit.

## How to rerun (scripts in `validation/`)

Needs the unit sheets in `tools/headcount/src/` and `png/` (gitignored; see the repo `CLAUDE.md`).

```
tools/roomfinder/validation/run_all.sh OUT                  # room finder on the 13 unit sheets
python3 tools/roomfinder/validation/compare.py OUT          # IoU per room vs the hand traces
python3 tools/roomfinder/validation/solve_cmp.py OUT [1A ..] # Rev 3 solver: record vs hand vs auto heads
```

`solve_cmp.py` runs on a temp copy of `tools/headcount`, so the bid record (`fx/solved.json`) is read, never written.
