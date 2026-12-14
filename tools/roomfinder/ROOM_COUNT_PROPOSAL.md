# Mack Tools: Room Count - How Room Finder Fills It (Proposal for Rod)

Dec 14, 2026. Read-only look at `Mack_Fire_Pricing_by_Occupancy.xlsx` > Room Count. **No Excel changes made or proposed for Claude to make.** Anything in the workbook is Rod's edit.

## What the sheet does today

| Col | Header | What's in it |
|---|---|---|
| A | Room or area | typed by hand |
| B | Sq ft | typed by hand |
| C | sf per head | formula: `='Greg Rates'!$D$6` (light hazard floors) on every row |
| D | Heads | `=IF(N(B)>0,ROUNDUP(B/C,0),"")`: each room rounds up on its own |
| G4 / G5 | Total sq ft / Total heads | sums of rows 5-204 (200 rooms) |

The point (A2): compare room-by-room heads to the Bid Checker's whole-area / 90. Rounding each small room up is where the extra heads in closets, baths and laundries show.

## Proposal

**1. Room Finder writes a paste-ready block; Rod pastes it.** For each RCP, `find_rooms.py` writes `<sheet>_roomcount.csv` with two columns, `Room or area` and `Sq ft`, in sheet order. Rod pastes A:B. C and D stay as they are. Claude never writes the workbook.

- Name: `<unit type> <room no.> <room name>`, e.g. `1A-07 BATHROOM` (unit type in front when the tag doesn't carry it). Untagged spaces come through as `1A UNTAGGED 3 (check)`.
- Sq ft: the **heavy** area (`area_sf`: 3 in. into the walls, Rod Dec 14). Never the clear size.
- Untagged spaces under 10 sf (chases, shafts, wall cavities) are left out of the CSV and listed in the `.md` to check. Every tagged room goes in, however small, so nothing is missed.

**2. Unit counts: needs one column from Rod.** The sheet has no quantity column. Commerce IV has 13 unit types repeated across 7 floors. A row per actual unit runs past 200 rows; a row per unit type undercounts. Two ways:

- (a) **Rod adds `E: Qty`** and a `Heads x Qty` column in a free column such as I (`=IF(N(B5)>0,D5*E5,"")`), and G5 sums that column. F4/F5 and G4/G5 already hold the totals and stay put. One row per room per unit type, ~120 rows for Commerce IV. *Recommended.*
- (b) No change: the CSV repeats each unit type's rooms once per unit. Commerce IV runs well past 200 rows, so it won't fit.

**3. Hazard per row (column C).** Today every row is light hazard. Room Finder tags each room with a suggested Greg Rates row, by room name and ceiling:

| Room Finder sees | Suggested rate row |
|---|---|
| Dwelling rooms, corridors, offices, amenity | Light hazard floors (D6) |
| Garage, open or heated | the matching Ordinary hazard row (D10 / D11) |
| Retail / commercial podium | D12 |
| Attic or interstitial (from roof and wall sections: Phase A freeze check) | D7 / D8 / D9, Rod's call |
| Mechanical, electrical, trash, storage | flagged: Rod picks |

The CSV carries this as a third column, `Suggested rate (Greg Rates row)`. Rod keeps or overrides it by pointing C at that row. C stays a formula. No dollar figures in the CSV.

**4. Room size check alongside the count (in the .md, not the sheet).** ROUNDUP(sf/90) is a pricing average, not coverage. Room Finder's report also lists, per room: the longest side vs the listed square (16 ft for units), and rooms where the solver needs more heads than sf/90 says (long corridors, L-shaped living rooms). Those are the rooms to look at before trusting the average.

## Rod's calls

1. OK to paste A:B from the CSV (Claude never writes the workbook)?
2. Add Qty and Heads x Qty columns (option a)?
3. Suggested rate row per room: useful, or keep everything light hazard and handle the rest on the Bid Checker?
4. Closets: the closet rule (CC-0026) gives 1 head at 400 cu ft or less, and ROUNDUP already gives 1. Bigger closets with no clear spot stay a Rod call.

Comparison with the Rev 3 count (Commerce IV): see `VALIDATION.md`.
