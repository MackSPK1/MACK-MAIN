# MACK-MAIN

Mack Fire Division code. Read this first; details are in `tools/headcount/README.md` and `tools/sheetscan/README.md`.

## What's here

- `tools/headcount/` - sprinkler head count markup tools (Commerce IV pilot): room tracing, coverage solver, fixture classifier, 6 ft check, gap check, markup and coverage-page builders.
- `fx/solved.json` = **Rev 3, the bid record** (Commerce IV bid Dec 7, 2026). Don't overwrite it.
- `fx/solved_rev4.json` = Rev 4 DRAFT, Dec 7 fixture rule, all 13 unit types (units 1,498; base 1,749).
- `fx/commons_solved.json` = commons (A-601 / A-603), S canopy fixed Dec 8.
- `tools/sheetscan/` - general takeoff extractor for any drawing PDF (Dec 13): text and tag locations, scale check per view, symbol counts, line feet, schedules and stated quantities, Phase B shop drawing pipe footage and fittings. Vector first; OCR and image tiles as backup. `python3 -I tools/sheetscan/scan.py SHEET.pdf`. Tests: `python3 -m pytest -q tools/sheetscan/tests`.

## Plan sheets are not in git

`src/` (sheet PDFs) and `png/` (144 dpi renders) are gitignored. Without them:
- runs: `build/gapcheck.py`, `build/coverage.py --restamp OLD.pdf --out NEW.pdf`
- stops hard with a list of what's missing: `build/solve_rev4.py`, `build/solve_units.py`, `build/build2.py`, `build/commons2.py`

To get them: `python3 build/extract_src.py <Rev 3 markup PDFs>` (markup Parts 2-4 in the bid folder's Claude outputs carry all 13 unit sheets; Part 1 / coverage Part 2 carry A-601 and A-603), or pull the GMP sheets from the bid folder (OneDrive: Estimating > SPK Bids > Commerce IV - Beachwood > 12-4-26 Commerce IV Geis > Bid Plans), or rebuild from a Rev 3 coverage/markup PDF by stripping the overlay (last `q 1 0 0 1 -1296 -864 cm` block of the page content), then render at 144 dpi. Names: `src/A-110_1A.pdf`, `png/U_A-110_1A-1.png`, `src/A-601.pdf`.

## Scale check: both phases

- **Bid (head count markup):** run `tools/sheetscan` on every sheet before solving. Its `px_per_ft_144dpi` must match the scale the headcount tools use (36 at 1/4", 18 at 1/8"). A wrong scale moves every head.
- **Phase B (after award, shop drawings):** no footage off a view unless its scale check is CONFIRMED. MISMATCH / INCONCLUSIVE / NO_SCALE = stop and look. The `--pipes` scan is Phase B only.

## House rules baked into the tools

- Coverage pages show the **listed square** (units 16 x 16, LH 14 x 14, OH ~11.4 x 11.4); gap check is on the square. Dashed circle = visual only (`COV_CIRCLE=0` to drop).
- Fixture obstructions (Dec 7): 4 x widest dimension, 36 in. max, to the nearest edge (`build/fxrule.py`).
- Heads 6 ft apart unless a full-height wall separates them; doors count as walls.
- Check every traced outline against the sheet before solving (Dec 8 lesson).
- Exterior soffits and canopies (Dec 14): covered only where they extend out more than 4 ft from the wall (projection, not height); if covered, dry heads. Measure the projection off the RCP or plan; the height matters for obstructions (check the section).
- Closet rule (Dec 13, CC-0026): a closet of 400 cu ft or less gets 1 head at the highest ceiling, without regard to obstructions (clear of the light when one head can be). Bigger closets with no clear spot are a Rod call.

## Plugin source

`plugins/mack-fire-division/` is the source of the org plugin (v1.0.5 and v1.0.6 committed as received; v1.0.7 Dec 13 built here). The `mack-two-phase-plan-review` skill carries a copy of Sheet Scan in `scripts/sheetscan/`: after any change to `tools/sheetscan`, run `tools/sheetscan/bundle.sh` (a test fails if the copy is stale), bump the version in `.claude-plugin/plugin.json`, and publish. Skill text points to the Library; the working rules stay there.

## Where the rest lives

The master rules are in OneDrive, Fire Division Library (Plan Review and Takeoff Checklist s.13, Playbook audit log, Lessons Learned). Job handoff: `Mack Bids - Commerce IV - Head Count Markup Handoff.md` in the bid folder's Claude outputs. The Library wins if this file and the Library disagree.
