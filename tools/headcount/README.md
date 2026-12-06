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

## Scripts (run in this order)

| Script | What it does |
|---|---|
| `build/rooms.py` | Traced room rectangles per unit type. `full(u)` returns full-sheet pixels. 2C-ACC uses 2C. |
| `build/fixtures.py` | `fixtures(pdf, box)` finds circles ('C') and strips ('S'); `diffusers(pdf, box)` finds X-box diffusers ('D'). |
| `build/solver.py` | `solve(rects, fx, ppf, half_ft, clear_ft, minsep_ft, …, excl)` is the coverage solver: square coverage at half-spacing, 0.25 ft sampling, 1 head → 2-head pair search → randomized greedy (40 seeds), grid snap, pruning. `excl` = other heads to stay 6 ft from. |
| `build/solve_units.py` | Solves every unit room with and without fixtures. Extra heads are F; Laundry is I. Writes `fx/solved.json`. |
| `build/commons2.py` | Common areas on A-601 / A-603: LH 14x14 (half 7), OH (half 5.7), N/S canopy dry pendents (D), FCC maybe (Q). Writes `fx/commons_solved.json`. |
| `build/sep2.py` | `fix(pts, rooms, fx, kw_of, ppf)` is the 6 ft repair: re-solves a room with the other rooms' heads excluded. |
| `build/build2.py` | Draws the markup. `python3 -I build/build2.py out.pdf cover2.pdf` |
| `build/cover2.py` | Cover: totals, multiplier table, Rod review list, plan quality, VERIFY, field check, assumptions. |
| `build/coverage.py` | Coverage pages (green squares, red gaps) for sample units and commons. |
| `build/heads.py` | Rev 1 hand positions (balcony M positions still used), QTY per unit type, Rod's counts. |
| older: `build.py`, `commons.py`, `cover.py`, `sep.py`, `review.py` | Rev 1 versions, kept for reference. |

Head types: P pendent, I intermediate (laundry), F fixture-driven extra (base bid), D dry pendent (canopy), M balcony dry sidewall (maybe), Q maybe pendent.

## Known to-do before Rev 3 (as of Dec 6, 2026)

1. **Fixture filter.** Per the A-110 legend, a surface-mounted LED downlight is a bold open ring (about 27/22 px rings, no center dot). A decorative pendant is a thin 36 px ring with a 4 px center dot. Only pendants, ceiling fans and diffusers are obstructions. Living room fixtures (36 px with a dot) are pendants. Bath and kitchen fixtures (15 px disc, 12 px ring, 6 px dot) are not identified yet: compare them against the legend or flag them for Rod. Strips and troffers are not obstructions.
2. **6 ft rule is per space.** Heads must be 6 ft or more apart unless a full-height wall separates them. `sep2.pairs()` currently checks every pair globally. Change it to check same-room pairs plus pairs in open-plan rooms with no wall between them (rooms.py splits some kitchen/living areas into separate rectangles).
3. Then re-run `solve_units.py` and `commons2.py`, then the 6 ft check, the gap check (must be 0 gaps), `build2.py`/`cover2.py`/`coverage.py`. Split the PDF into parts under about 7 MB and upload them one at a time.
