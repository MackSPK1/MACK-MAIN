# Mack Tools: Room Finder - Rooms Off the RCP

Pulls the rooms off a reflected ceiling plan for the head count: outline, room tag and name, area, ceiling type and height, and the rectangles the head count solver takes. It's a counting aid, not the count of record. **Check every outline against the sheet before solving** (Dec 8 lesson).

```
python3 -I tools/roomfinder/find_rooms.py SHEET.pdf [--view CEILING] [--out DIR]
```

Writes `<stem>_rooms.json`, `<stem>_rooms_N.png` (each room shaded, to check by eye) and `<stem>_rooms.md`. Needs PyMuPDF, numpy, scipy and Pillow. Tests: `python3 -m pytest -q tools/roomfinder/tests`.

## Scale gate

Every view goes through the Sheet Scan scale check first. MISMATCH, INCONCLUSIVE, NO_SCALE or NTS = no rooms off that view. `--box x0,y0,x1,y1 --ppf 36 --why "..."` sets a view by hand. That's a person's call, and the reason is written into the JSON.

## How it reads the sheet

| What | How |
|---|---|
| Walls | Dark fill and heavy lines. Short ticks and tag boxes dropped. |
| Doors | Doors count as walls. A door swing closes its opening. A gap up to 6.5 ft between wall ends closes when a line is drawn across it (door or header). A gap with nothing drawn across it stays open: a cased opening is not a wall. |
| Leaks | A tagged room that runs out to the edge of the view (a unit entry door drawn light on the RCP) is cut at its narrowest neck (2.5-4 ft) and **flagged** to check. |
| Area | **Heavy, not light** (Rod, Dec 14): each room runs 3 in. into its walls, about the wall centerline. `area_sf` is the heavy number the solver gets. `clear_sf` is to the gyp face. |
| Tags | Room number plus the name lines above it. Sheet numbers and section references (A-110, A-401) need a name to count. |
| Ceiling | Speckle hatch = gyp. A square or 2:1 grid = ACT (2x2 / 2x4). Type tag (GYP-1, ACT-1, SOF-1, OPN-1) with its height on the same row. A height with no type beside it is a dimension string and is ignored. |
| Wall heights | WALL HEIGHTS legend plus wall tags (12D = type 12, height D). DECK, or at or above the highest ceiling on the RCP, = full height. Below the lowest ceiling = half wall (not a separation for the 6 ft rule). In between = check. |

## Never drop a space

- Every closed space over 4 sf is listed, tagged or not ("UNTAGGED n").
- A room tag that doesn't land in a closed room is flagged at the view level.
- A view with no room tags at all (the Commerce IV ACC sheets) is flagged.

## Flags

Ceiling not shown; vestibule merged with another space (vestibules are normally behind a door: find it on the floor plan); den open to the next space (one space, head spacing governs); more than one ceiling height (soffit, cloud or bulkhead: check sections); tag vs hatch conflict; open to structure; soffit type; untagged; cut at a neck; possible freeze area (by name: dry heads or other protection? check the envelope).

## Validation: Commerce IV Rev 3 (bid Dec 7, 2026)

See `VALIDATION.md`.

## Notes

- PyMuPDF is AGPL-licensed. Fine for internal use; don't hand this tool to anyone outside Mack without checking the license.
- The Fire Division Library is the master for takeoff rules. If this README and the Library disagree, the Library wins.
