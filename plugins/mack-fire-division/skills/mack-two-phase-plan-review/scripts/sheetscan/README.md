# Mack Tools: Sheet Scan - Takeoff Extractor

Pulls takeoff data out of construction drawing PDFs: text and tag locations, the scale of every view (checked against the sheet's own dimensions), repeated symbols with counts, line lengths in feet, quantities the drawing already states (schedules, notes), and, on shop drawings, pipe footage by size and fittings from bends and joints.

Vector first. If the sheet is a scan or the text was exported as linework, it falls back to OCR, then to image tiles for reading by eye. Every number says which method it came from and how far to trust it.

**This is a counting aid, not the count of record.** Drawing quantities (schedules, notes, designer fitting lists) are reported next to our count, never in place of it.

## The scale check: both phases

Every view on every sheet gets checked. The tool measures each dimension line on the sheet, divides the written dimension by it, and compares the result to the view's scale note.

| Phase | What a wrong scale breaks |
|---|---|
| **Bid: head count markup** | Head spacing and the coverage squares (16 x 16, 14 x 14 ...) are converted from feet to sheet units with the scale. A wrong scale moves every head and changes the count. Check before running `tools/headcount`: its `px_per_ft` (36 at 1/4", 18 at 1/8") must match the `px_per_ft_144dpi` this tool reports. |
| **Phase B (after award): shop drawing check** | Pipe footage and anything else measured off the designer's sheets is multiplied by the scale. |

Status per view:

| Status | Meaning | Trust |
|---|---|---|
| CONFIRMED | 3+ dimensions agree with the note within 2% | ok |
| CONFIRMED_WEAK | only 1-2 dimensions to check | check |
| UNCONFIRMED | scale note, but no dimensions found | check: measure one known dimension by hand |
| DETECTED_FROM_DIMS | no note; 3+ dimensions agree on a standard scale | check |
| MISMATCH | dimensions agree with each other but not with the note (half-size print, wrong note) | **stop** |
| INCONCLUSIVE | dimensions disagree with each other | **stop** |
| NO_SCALE | no note, not enough dimensions | **stop** |
| NTS | not to scale | no measuring off this view |

A MISMATCH reports the scale the dimensions say (`use_factor`), but don't use any number off that view until someone has looked at it. OCR sheets never rate above "check".

### Real-sheet fixes (Dec 14, Commerce IV GMP set)

Before these, every Commerce IV view came back INCONCLUSIVE. Revit exports trip three things:

- **Gyp speckle hatch** (1-pt gray strokes) read as extension lines. Cuts shorter than 2 pts (or 0.3 x text size) are ignored.
- **White text masks** (unstroked white fills behind text) are skipped when hunting for the dimension line.
- **Half ticks.** Revit draws each tick as two halves that start on the dimension line. Ticks (30-60 deg, centered on or ending at the line) are tried before other cuts, so cabinet and wall lines don't get read as ends.
- **Ceiling tags** (`GYP-1 9'-0"`, `ACT-1 8'-6"`) are heights, not dimensions. Skipped.

### Ceiling tile grid as a ruler

Speckle hatch = gyp ceiling. Squares or rectangles = ACT. On an RCP the ACT grid is a ruler: a 2 x 2 (or 2 x 4) grid has to measure 2 ft (or 4 ft) at the noted scale. `tilegrid.py` finds the grid on the raster (Revit exports ACT as a pattern fill, so there are no vector lines to count) and reports it per view as `check.tile_grid`.

- Grid agrees and the view had no dimensions (UNCONFIRMED) -> CONFIRMED_WEAK.
- Grid disagrees -> the note gives the scale the grid would need (`would_be_factor`). Look before using the view.

| Sheet | Before | After |
|---|---|---|
| A-110 floor plan, 1/4" | INCONCLUSIVE | CONFIRMED (14/10 dims), 36 px/ft |
| A-110 ceiling plan | INCONCLUSIVE | CONFIRMED (9/9) |
| A-603 RCP, 1/8" | INCONCLUSIVE | CONFIRMED (27/23), 18 px/ft |
| A-601 RCP | INCONCLUSIVE | CONFIRMED_WEAK: no dims, restroom ACT grid = 2.00 ft |
| A-120 (3A) | INCONCLUSIVE | CONFIRMED (57/52 plan, 30/28 RCP) |

## Methods (tiers)

1. **Vector** (default): text, lines, shapes and layers straight from the PDF.
2. **OCR**: used when the page is mostly an image, text was exported as linework, or the fonts can't be read. The page is rendered, Tesseract reads the text (twice, the second pass turned 90 degrees for vertical dimensions), and straight lines are pulled from the image so the scale check still runs. No symbol counts on this tier.
3. **Tiles**: overlapping PNGs plus a `_tiles.json` map back to sheet points, for reading by eye. Written whenever tier 1 isn't used, or with `--tiles`.

Without Tesseract installed, tier 2 is skipped and the sheet goes straight to tiles.

## Use

```
pip install pymupdf numpy pillow          # Tesseract optional: apt-get install tesseract-ocr
python3 -I tools/sheetscan/scan.py SHEETS.pdf --out OUT_FOLDER
python3 -I tools/sheetscan/scan.py SHOP.pdf --pipes                     # pipe layer guessed from FP/SPRK/PIPE names
python3 -I tools/sheetscan/scan.py SHOP.pdf --pipes --pipe-layer "FP-BRANCH|FP-MAIN" --head-family S2
```

Options: `--pages 1,3-5`, `--pipe-color "#ff0000"`, `--pipe-width 0.5-1.2`, `--force-ocr`, `--tiles`, `--no-tables`.

Output per page: `<file>_p<N>.json` (everything) and `<file>_p<N>.md` (summary to read), plus `<file>_summary.md`. Keep output out of the repo (`sheetscan_out/` is gitignored); it belongs in the job's bid folder.

## What's in the JSON

- `method`: tier used and why.
- `flags`: SCALE STOP / SCALE CHECK lines and fallback warnings. Read these first.
- `scale.views[]`: title, area on the sheet, declared scale and where it came from (view note or title block), `check` (status, dimensions found and agreeing, what the dimensions say), `pts_per_ft`, `px_per_ft_144dpi`, and every dimension measured.
- `symbols[]`: repeated shapes with count, count by view, size on the sheet and real size at the view's scale, layer, every location. Samples inside a LEGEND or SCHEDULE area are set aside and counted separately.
- `tags[]`: short text (room numbers, head-type tags, keynotes) with counts and locations. `texts[]` has every text line.
- `stated_quantities[]` and `tables[]`: what the drawing itself says ("(24) PENDENT HEADS", head schedules, fitting lists). Theirs, not ours.
- `lines[]`: linework grouped by layer, weight and color, in feet per view. Use it to find which group is pipe.
- `pipes`: with `--pipes`. Footage by size (measured, plus any cut lengths read from the labels), fittings by type and size with locations, head outlets, crossings.

Coordinates are PDF points (1/72 in.) from the top-left of the page in its stored layout (`sheet.rotation` says how the PDF shows it). Pixels at 144 dpi = points x 2.

## Pipe and fitting scan (Phase B: shop drawings, after award)

Phase B only. Bid sets don't show our pipe (design is a deferred submittal), so this isn't used at bid. It checks the designer's sheets against the designer's fitting list and the bid basis.

From plan-view lines it finds: 90 and 45 elbows (and odd angles, flagged), tees and reducing tees (a line ending on another), crosses, reducers (size label changes along a run), head outlets (on the line or at the end), open ends (cap, riser or drop: check). Size labels like `1-1/4"` or `1" 10'-6"` are read and carried along each run (straight through tees, never into the branch).

What it can't see:
- **Vertical fittings**: drops, rises, arm-overs, offsets around beams and duct. Expect the real count 20-30% higher. The designer's fitting list is the check.
- **Crossings**: two pipe lines crossing with no joint are listed as "check", not counted. Usually one pipe passing over another, sometimes a cross drawn lazily.
- **Fitting type** (grooved, threaded, welded outlet) follows size and house rules, not the drawing.
- **Double-line pipe** (mains drawn as two lines) isn't handled yet.

## Phase A extras (bid)

```
python3 -I tools/sheetscan/phasea.py SHEETS_OR_FOLDERS... [--out DIR] [--ocr auto|all|none]
```

Reads the whole set for the five things the Bid Checker asks about and writes `phase_a_extras.json` and `phase_a_extras.md`: fire backflow (domestic backflow kept out), stairs and standpipes (building height from the code page), riser size, incoming main (civil sheets; OCR with `--ocr auto` when the text is drawn as lines and Tesseract is installed), and freeze / dry areas (roof insulation above or below the deck, canopies and exterior soffits, balconies, garages, vestibules). Every item quotes the sheet, the words and where they sit. It's a flag for the register, not a ruling.

- Exterior soffits and canopies: covered only where they extend out more than 4 ft from the wall (projection, not height; Rod, Dec 14). The height matters for obstructions.
- Sheets with no text layer and no Tesseract are listed as NOT FULLY READ: look at them by eye.

Commerce IV first run (Dec 14): no fire backflow in the set; Stairs A and B run basement to roof, building 104 ft / 8 stories (Class I standpipes); no riser size stated; 8" fire service on C103 (existing); roof wet OK (polyiso above the deck), entry soffits dry if over 4 ft.

## Tests

```
python3 -m pytest -q tools/sheetscan/tests
```

`tests/make_fixtures.py` builds synthetic sheets with known answers: a clean 1/4" + 1/8" + NTS sheet, a half-size print, a wrong scale note, a scanned copy, a shop drawing with a known pipe network, and the same rotated 90 degrees. All pass (Dec 13, 2026). A 60,000-path sheet scans in about 3 seconds.

**Real plans:** scale check run on the Commerce IV GMP sheets (Dec 14, below). Still needed: one finished shop drawing set with the designer's fitting list.

## Accuracy log

Gut odds before real testing (Dec 13, 2026), not measured: text and tags ~98%; scale confirmed on 90-95% of views, silently wrong under ~3%; symbol counts 90-97%; shop drawing footage within ~5% when pipe is on its own layer; plan-view fittings 85-90%, total vs fab list 75-85%; scans 75-90%. Replace these with measured numbers as jobs come through:

| Date | Job | Sheet | Item | Sheet Scan | Check source | Check value | Diff | Notes |
|---|---|---|---|---|---|---|---|---|
| 12-14-26 | Commerce IV | A-110 1A | scale, plan + RCP | CONFIRMED 36 px/ft | headcount tools (hand-checked Rev 3) | 36 px/ft | 0 | was INCONCLUSIVE before real-sheet fixes |
| 12-14-26 | Commerce IV | A-603 | scale | CONFIRMED 18 px/ft | commons markup (Rev 3) | 18 px/ft | 0 | |
| 12-14-26 | Commerce IV | A-601 | scale | CONFIRMED_WEAK (ACT grid 2.00 ft) | commons markup (Rev 3) | 18 px/ft | 0 | no dims on view; grid is the only witness |

## Notes

- PyMuPDF is AGPL-licensed. Fine for internal use; don't hand this tool to anyone outside Mack without checking the license.
- The Fire Division Library is the master for takeoff rules. If this README and the Library disagree, the Library wins.
