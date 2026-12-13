# Head Count Markup Tools (Commerce IV pilot)

Python scripts Claude uses to build the sprinkler head count markup: head symbols drawn on the RCPs, per-unit counts by head type, the cover page with "Rod review: where to look", and coverage (gap check) pages.

**Bid documents are not in this repo.** The plan sheets (`src/`) and renders (`png/`) stay in Mack's systems (the bid folder on OneDrive / M: drive). Pull them into `src/` and `png/` before running.

The placement rules live in the Fire Division Library, `Plan Review and Takeoff Checklist.md`, section 13. The Library is the master. If this README and the Library disagree, the Library wins.

## Setup

```
pip install pdfplumber pypdf reportlab pillow numpy
export C4=/path/to/working/folder   # defaults to this folder
```

The working folder needs:
- `src/`: one PDF per sheet: A-110_1A.pdf … A-120_3A.pdf (unit RCPs), A-601.pdf, A-603.pdf (overall RCPs, floor 1 and typical), A-101, A-102, G-110
- `png/`: 144 dpi renders: `U_<sheet>-1.png`, `A601_144-1.png`, `A603_144-1.png`, `A102_144-1.png` (`pdftoppm -r 144 -png`)
- `crops.json`: unit RCP crop boxes (in this repo)
- `fx/`: solver outputs (Rev 2 JSON is in this repo)

## Geometry

- Sheets: 36 x 24 in vector PDFs, mediabox (-1296,-864,1296,864). At 144 dpi that's 5184 x 3456 px.
- pdfplumber to pixels: `px=(x0+1296)*2`, `py=(top-864)*2`
- Overlay: reportlab canvas 2592 x 1728. `P(x,y)=(px/2, 1728-py/2)`, merged with `merge_transformed_page(ov, Transformation().translate(-1296,-864))`.
- Scales: unit sheets at 1/4" are 36 px/ft. Overall RCPs at 1/8" are 18 px/ft.
- **Scale check first (bid):** run `python3 -I tools/sheetscan/scan.py SHEET.pdf` on each sheet; every view used must come back CONFIRMED with `px_per_ft_144dpi` matching the number above. A half-size PDF or wrong note shows as MISMATCH and throws off every head.

## Scripts (run in this order)

| Script | What it does |
|---|---|
| `build/rooms.py` | Traced room rectangles per unit type. `full(u)` returns full-sheet pixels. 2C-ACC uses 2C. |
| `build/fxclass.py` | Rev 3: tags each RCP light symbol (PEND / DL / DL36 / BG); `obstructions()` returns pendants + diffusers for the solver. |
| `build/sep3.py` | Rev 3: 6 ft check per space (same room, or no wall between), plus the `DOORWAY` list. |
| `build/gapcheck.py` | Rev 3: gap check, numbers only, all units and commons. |
| `build/fixtures.py` | `fixtures(pdf, box)` finds circles ('C') and strips ('S'); `diffusers(pdf, box)` finds X-box diffusers ('D'). |
| `build/solver.py` | `solve(rects, fx, ppf, half_ft, clear_ft, minsep_ft, …, excl)` is the coverage solver: square coverage at half-spacing, 0.25 ft sampling, 1 head → 2-head pair search → randomized greedy (40 seeds), grid snap, pruning. `excl` = other heads to stay 6 ft from. |
| `build/solve_units.py` | Solves every unit room with and without fixtures. Extra heads are F; Laundry is I. Writes `fx/solved.json`. |
| `build/commons2.py` | Common areas on A-601 / A-603: LH 14x14 (half 7), OH (half 5.7), N/S canopy dry pendents (D), FCC maybe (Q). Writes `fx/commons_solved.json`. |
| `build/sep2.py` | `fix(pts, rooms, fx, kw_of, ppf)` is the 6 ft repair: re-solves a room with the other rooms' heads excluded. |
| `build/build2.py` | Draws the markup. `python3 -I build/build2.py out.pdf cover2.pdf` |
| `build/cover2.py` | Cover: totals, multiplier table, Rod review list, plan quality, VERIFY, field check, assumptions. |
| `build/coverage.py` | Coverage pages for sample units and commons: green listed square per head, clipped to the room (the default, Rod Dec 8); red cells = gaps against the listed square. Faint dashed circle per head at half-spacing x sqrt 2 (units 11.3 ft, LH 9.9 ft, OH 8.1 ft) = corner reach, visual only, not credited; `COV_CIRCLE=0` turns it off. `--restamp OLD.pdf --out NEW.pdf` redraws on an existing coverage PDF when the plan sheets aren't in `src/`. |
| `build/heads.py` | Rev 1 hand positions (balcony M positions still used), QTY per unit type, Rod's counts. |
| older: `build.py`, `commons.py`, `cover.py`, `sep.py`, `review.py` | Rev 1 versions, kept for reference. |

Head types: P pendent, I intermediate (laundry), F fixture-driven extra (base bid), D dry pendent (canopy), M balcony dry sidewall (maybe), Q maybe pendent.

## Rev 3 (Dec 6, 2026, late) - what changed

1. **Fixture filter** (`build/fxclass.py`). Each RCP light symbol is tagged against the A-110 ceiling legend, the E-001 luminaire schedule and the E-30x unit tags. 15 px bold ring with an open center = A1 7 in. surface downlight (dropped). 36 px bold ring = B 12 in. surface downlight (dropped; 36 px = 12 in. at 1/4 in.). 15 px ring with a center dot = C kitchen island pendant (obstruction). The center dot is read off the 144 dpi render because both 15 px kinds share the same vector disc. Diffusers are still obstructions. Commons (`commons2.py`) keep diffusers only: A-601/A-603 show surface downlights and strips, no pendants or fans.
2. **6 ft check per space** (`build/sep3.py`). Same-room pairs always count. Cross-room pairs count unless a wall line crosses the segment on the render. `DOORWAY` lists pairs checked by eye that pass through a door in a full-height wall. Commons walls at 1/8 in. are thin gray lines the test misses; those pairs were checked by eye and are listed on the cover.
3. **Gap check** (`build/gapcheck.py`): every room on a half-spacing/32 grid (3 in. in units). Rev 3: 0 gaps, all 13 unit types and both commons sheets.
4. 2C / 2C-ACC Den is open to the entry: the Den head was re-solved with the entry heads excluded (moved 1.5 ft). That edit is in `fx/solved.json`; re-running `solve_units.py` alone would undo it, so redo it after any re-solve.
5. Output: `build2.py` and `coverage.py` compress content streams (66 MB down to 21 MB). Split into parts under 7 MB with pypdf.

Rev 3 totals: units 1,246 (P 1,127 + I 105 + F 14), floor 1 58 wet + 4 dry canopy + 2 FCC maybes, floors 2-8 27 x 7 = 189. Base 1,497 excluding stairs. Balcony maybes 147.

Open: surface-light code flag (residential obstruction text reads against the house rule); kitchen island pendant hang height; the commons room outlines are traced approximations.

## Rev 3.1 (Dec 8, 2026) - coverage circles

Coverage pages showed each head as a circle in place of the listed square. **Reverted the same day (Rod, Dec 8): squares are the default - stick with the listing.** The circle stays as a faint dashed outline, visual only. Radius = half the listed spacing x sqrt 2, so the circle just reaches the corners of the listed square. Listed coverage is still the square: the part of a circle past the square's sides is not credited, so the red gap cells are still checked against the square. The note box reports both checks. Rev 3 Part 1 and Part 2 redrawn with `--restamp`: 0 gaps both ways.

## Rev 4 DRAFT (Dec 8, 2026) - Dec 7 fixture rule, sample units

- `build/fxrule.py`: Dec 7 house rule as per-fixture clearance to the nearest edge: A1 7 in. = 28 in., B 12 in. = 36 in., pendants and strips = 36 in. (pendant size not read off E-001 - max assumed, [VERIFY]). Diffusers unchanged (2.75 ft to edge).
- `build/solver.py`: new fixture kind `['E',cx,cy,w,h,clear_px]`; call `solve(..., clear_ft=0)`.
- `build/solve_rev4.py [units]`: re-solve plus the sep3 6 ft repair (re-solve one room of a pair with the other room's heads held 6 ft away). Writes `fx/solved_rev4.json`; Rev 3 `fx/solved.json` untouched. `HALF=9` / `HALF=10` = 18x18 / 20x20 listing what-if.
- `build/coverage.py`: `SOLV=fx/solved_rev4.json REV='Rev 4 DRAFT 12/8/26'` draws a re-solve with dashed orange keep-out zones.
- Source sheets rebuilt for 1A, 2D, 3A, A-601, A-603 by stripping the overlay off the Rev 3 coverage pages (src/ and png/ stay out of git).
- **S canopy fixed** (`commons2.py`, `fx/commons_solved.json`): was traced ~5.5 ft west and ~2.5 ft short of the slatted soffit; now mirrors the N canopy. Still 2 dry pendents, 0 gaps.

Sample units (Rev 3 -> Rev 4, 16x16): 1A 7 -> 8, 2D 17 -> 17, 3A 20 -> 24 (44 -> 49). Adds are bedrooms with a centered B 12 in. downlight: the 36 in. keep-out pushes the head 3.5 ft off center and one 16x16 head no longer reaches the far wall. What-if, same rule: 18x18 listing 44, 20x20 listing 40. 0 gaps, 0 open 6 ft pairs. Flag: 3A Vest/closet has no spot clear of its fixture.
Commons not re-solved: standard spray heads, residential fixture rule doesn't apply.

## Rev 4 DRAFT, all 13 units (Dec 9, 2026)

- `build/extract_src.py OUT.pdf [...]`: rebuilds `src/` and `png/` from Rev 3 markup or coverage PDFs (sheet named from the page's Revit sheet number).
- `build/need.py`: solvers and builders now **stop hard** (exit 2, list of missing files, how to get them) when plan sheets are missing. Nothing skips or half-finishes.
- `COV_UNITS=all` (or `1B,2A`) picks unit pages in `coverage.py`.

Units Rev 3 -> Rev 4 (heads per unit): 1A 7->8, 1B 8->11, 1C 9->11, 1D 11->13, 1E 11->13, 1E-ACC 11->13, 1F 10->13, 2A 11->15, 2B 15->17, 2C 16->18, 2C-ACC 16->18, 2D 17->17, 3A 20->24.
Units total 1,246 -> 1,498 (+252, +20%), 266 F heads. Base 1,497 -> 1,749 (1,767 with Rod's 18 stair heads); Bid Checker Draft 4 carried 1,753. 0 gaps, 0 open 6 ft pairs on all 13.
Rod calls: closets with no spot clear of their light (1C Coat, 2A WIC 12, 2B WIC 07, 3A Vest/closet) carry 1 head each; pendant size assumed at the 36 in. max.

### Closet rule (Rod, Dec 13, 2026)

A closet of **400 cu ft or less** gets **one head at the highest ceiling level, without regard to obstructions** (Rod: NFPA language; section not yet confirmed in LiNK, Code Calls CC-0026 / L12). Volume = traced floor area x `CEIL_FT` (default 9, the GYP-1 9'-0" ceiling per RFI 19), so about 44 sq ft. `solve_rev4.py` still puts the head clear of the light when one head can be; only where it can't does it ignore the light and note "closet rule" (coverage pages print the note). Bigger closets follow the fixture rule; one with no clear spot is a Rod call. An earlier 12 sq ft version of the rule (same day) is replaced.

Result: no count change (units 1,498, base 1,749); no closet was carrying an F head. It clears three of the four Rod-call closets (1C Coat 188, 3A Vest/closet 244, 2B WIC 07 307 cu ft). 2A WIC 12 (630 cu ft) stays a Rod call with 1 head carried. Open: whether the closet provision covers residential heads.
