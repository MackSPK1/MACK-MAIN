---
name: "mack-two-phase-plan-review"
description: "Runs Mack's sprinkler bid takeoff and two-phase plan review. At bid: the bid scan and addendum, portal and RFI-answer checks, then Phase A (after bid-go-no-go, before bid-pricing-margin): plan scan with scale check, head count markup, material takeoff (MTO), code questions through Code Calls, and the numbered register. After award: Phase B checks the design and shop drawings against the bid. Use for run the bid scan, a plan set to take off or check, head count or markup, heads, footage, MTO, scale or code on a bid, an addendum, shop drawings in, or ok to fab. Not for live-job field work or inspections (pm-field-coordination) or ordering material (pm-material-logistics)."
---

# Takeoff and Two-Phase Plan Review

Mack bids off A&E plans before any sprinkler design exists, then a 3rd-party designer draws it after award. Phase A is the takeoff, the material takeoff and the assumptions register: every quantity and every assumption the price stands on. Phase B checks the design against that register, line by line, before fab.

The takeoff is where bids are won or lost before pricing starts. A pricing error costs points of margin; a takeoff error (missed floor, missed system, wrong hazard class) costs the whole job's profit. Work methodically, and when information is missing, write an assumption down. Never guess silently.

**Where it sits:** this skill runs step 0 and step 2 of the bid chain. Bid intake (step 0, the bid scan) → go/no-go (step 1, `bid-go-no-go`) → takeoff, head count markup and Phase A register (step 2, here) → price (step 3, `bid-pricing-margin`) → check (step 4, `bid-review-qa`) → result or closeout (step 5, `bid-postmortem`). Phase B runs after award.

## Not for

- Whether to bid at all → `bid-go-no-go` (step 1: after intake, before the takeoff).
- Building the bid price → `bid-pricing-margin`.
- Checking the finished bid number before it goes out → `bid-review-qa`. Checking the quantities in someone else's takeoff stays here.
- Field conflicts, trade deviations, AHJ contingencies or failed inspections on a job under construction → `pm-field-coordination`.
- Code rulings themselves live in the Code Calls library, not in any skill (step 5).
- Ordering, fab or deliveries on a sold job → `pm-material-logistics`. Material takeoff for a bid stays here.

## The working body lives in the Library, not in this skill

Read these fresh every time from the Fire Division Library (Rod's Mack OneDrive, folder `Fire Division Library`) with the Microsoft 365 connector. They change the day a lesson or a Greg number lands; this skill keeps no copy that could go stale.

- **`Two-Phase Plan Review.md`**: section 2 starts with the **bid intake** (finding invites, checking every portal for addenda, RFI answers and changes, downloading and filing; nothing gets missed). Then Phase A, the field notes, the head count markup, the register lines (section 3), Phase B checks, the who-pays buckets, filing and the phase checklists. Work it top to bottom.
- **`Plan Review and Takeoff Checklist.md`**: the Phase A worksheet (sections 1–15): Greg's sheet order, the Cleveland-market checks, the material takeoff sheet lines, the house counting rules (sf-per-head, pipe, fittings, hangers), and the standing inclusions and exclusions.
- **`Lessons Learned/_Index.md`**: read before Phase A and again before Phase B for entries matching the building type, GC, town (AHJ) or system. Each match becomes a line in the takeoff notes, the scope list or the register.
- **`Ground Truth.md`**: house rules and counting factors. Glance at the house estimating rules before counting so the count uses the current factors. Dollar figures and pricing thresholds are moving to the pricing workbook (`Mack_Fire_Pricing_by_Occupancy.xlsx`, Dec 2026); look there first, then Ground Truth until the move is done.

## How to run it

1. **Say which phase.** "Run the bid scan," or an addendum, RFI answer or portal change on an open bid = bid intake (step 0, section 2), which runs `bid-go-no-go` on each sprinkler job and then Phase A. A bid with no FP design, or a takeoff to do or check = Phase A. Design or shop drawings in hand after award, to check against the bid = Phase B.
2. **Read the Library files above** and follow `Two-Phase Plan Review.md`.
3. **Phase A: work the checklist in order,** sections 1–15. Mack's normal case is no spec and an 80% plan set, so the code page is the closest thing to a spec.
4. **Material takeoff:** one material sheet per building per `Plan Review and Takeoff Checklist.md` section 13, every line a number or a zero (heads by type and temp, pipe LF by size and material, fittings, hangers, valves, riser/standpipe/FDC, specialties). Fill the Material Takeoff tab in the job's copy of the pricing workbook if it has one (tab planned, Dec 2026); until then the sheet goes in the register. Unit costs come from that tab, never from this skill.
5. **Code questions go through Code Calls** (`Fire Division Library/Code Calls/_Index.md`, plus `AHJ Calls.md` for the job's town). Match found: cite the CC or AHJ number in the register. No match: log it as a **Draft** call with the question, sheet and what's at stake, carry it in the register as a numbered assumption or RFI marked "Draft CC-xxxx," and keep going; the bid doesn't wait. Rod closes Drafts with a citation in the Code Calls review. A Draft that moves the price goes on RED FLAGS. Rod is not the engineer of record.
6. **Unfamiliar scope** (storage/ESFR, pumps, preaction, occupied retrofit, historic) goes on RED FLAGS and to the risk-pricing section of `bid-pricing-margin` before anything is priced.
7. **Phase A ends** with the head count markup, the material takeoff and the register, closed out by its OPEN RFIs and VERIFY ON PLANS lists (`Two-Phase Plan Review.md` section 3). **Order (Rod, Dec 12, 2026): all of that before any price.** The register's assumptions become the qualifications, and an RFI answer can move the number. Then hand off to `bid-pricing-margin`, then `bid-review-qa`. A Claude misread found along the way goes on VERIFY ON PLANS marked "corrected," never fixed quietly.
8. **Phase B ends** with the flaw check done (`Two-Phase Plan Review.md` section 4: coverage, obstructions, attics, freeze, hydraulics, routing on paper), every difference bucketed, and the design cleared for fab or held. Then the job goes to `pm-field-coordination` for the trades, the AHJ and inspections. Differences route to `change-order-management` (owner/AHJ changes), a diplomatic designer question, or `bid-postmortem` (our miss).
9. **Feed it back.** Show Rod any new `Lessons Learned/` entry (lesson file plus its `_Index.md` line) before saving it; never put a designer's name in it. If a takeoff or Phase B turns up something the checklist should catch next time, propose the new line for `Plan Review and Takeoff Checklist.md`.

## Plan scan: first thing in every Phase A (Rod, Dec 13, 2026)

Runs on its own whenever Phase A runs, the weekday intake included. Nobody asks for it. Code is bundled with this skill in `scripts/sheetscan/` (source and tests: GitHub `MackSPK1/MACK-MAIN`, `tools/sheetscan`; rules in `Two-Phase Plan Review.md` section 2).

```
pip install -q pymupdf numpy pillow     # if missing
python3 -I <this skill>/scripts/sheetscan/scan.py "<plan set>.pdf" --out <workspace>/sheetscan
```

- Read `<file>_summary.md`, then each page's `.md`. Flags first.
- **Scale check gates the head count markup.** CONFIRMED: go. CHECK: go, plus a VERIFY ON PLANS line. STOP (MISMATCH, e.g. a half-size print; INCONCLUSIVE; NO_SCALE): no heads on that view until it's settled; it goes first in the cover's Rod review table. Coverage squares and the 6 ft rule are laid out in feet, so a wrong scale moves every head.
- Use it for the sheet list (register line 1), which sheets are RCPs, room tags and where they sit, light/diffuser/fan symbols by view (legend samples set aside; check against the RCP legend and E-sheet schedule), the drawing's own schedules and quantity notes (beside our count, never in place of it), and the plan-quality warning (sheets that fell back to OCR or tiles).
- **It's a reading aid, not the count.** Accuracy matters: check what it says against the sheet before it goes on the markup. If it can't run, say so on the cover and in the register and work the sheets by eye.
- The markup cover opens with a **narrative**: 5-8 plain sentences on what the set is, how it was counted (blind or a check), the scale result, totals by head type against the drawing's own numbers, how sure Claude is and why, and the top 3 things to look at.
- **Phase A extras** (fire backflow, stairs and standpipes, riser size, incoming main, freeze / dry areas from the roof and wall sections): `python3 -I <this skill>/scripts/sheetscan/phasea.py <sheets or folder> --out <workspace>/phasea`. Each item quotes the sheet and the words; it's a flag for the register, not a ruling. Rules (soffit projection, dry areas) are in the checklist.
- **Phase B only:** `--pipes` on the designer's shop drawings gives pipe footage by size and fittings by type and size, checked against the designer's fitting list (plan view misses drops, rises and arm-overs). Not at bid: bid sets don't show our pipe.
- Plan sheets and scan output stay with the job's bid folder, never in git or the Library.

## If the Library can't be reached

Say so, flag that the full files still have to be run, and mark this list as possibly out of date (last synced Dec 13, 2026). Leave every dollar amount blank and mark it open.

- **Plan scan and scale check first** (section above): no heads on a view whose scale check says STOP.
- **Code page:** occupancy group and Condition, construction type, height, stories (check against the building section), 13 vs 13R, and the OBC year and NFPA 13 edition the AHJ enforces (bid basis).
- **Square feet** NEW / EXISTING / ATTIC / INTERSTITIAL, per floor.
- **Freeze-exposed areas** → dry; balconies over 15 ft wide = two dry sidewalls.
- **Flow data** in hand, or the bid is qualified.
- **Fire pump alternate on every bid,** outside the base bid: the house default for a generic electric pump, or a vendor quote with markup. No alternate only with a written reason. Well-and-tank sites (no city water): vendor quote for the tank-and-pump package, never the default; RFI who owns tank, pump, power and fill.
- **Wood-truss interstitial:** at bid, always carry the truss-fill qualification (the top chord depth is never in the bid set). After award, request the truss manufacturer's profiles in CAD so the designer designs around them in AutoSPRINK. At Phase B, a top chord over 4 in. means CPVC isn't listed (Tyco CC3, TFP633 April 2025): GC fill under the qualification, or steel. The 6 in. limit is the CPVC run above the drywall, not the head.
- **Renovation:** price only what's visible; carry the concealed-areas exclusion.
- **Amusement/attraction buildouts:** heads below every platform or slide over 4 ft wide, counted per head off the attraction drawings; state the mobilizations carried; cages over sport courts per each.
- **Trips** counted and priced only on jobs over 70 miles.
- **Standpipes,** roof hose connection, 200 ft hose travel.
- **One material sheet per building;** every line a number or a zero.
- **Design and permit carried;** standing exclusions stated; underground excluded.
- **Phase B stop:** design more than 10% over the bid basis on any system stops fab until diagnosed.
- **Bid intake (step 0):**
  - Read every message in the window: page through all of `Quote Requests` and Bob's forwards, never just the first page. Every message gets a disposition (count in = count out). Search 30 days back on each project name for an older invite that asked for fire.
  - Check every invite's links and every GC's portal for addenda, RFI answers and bid-date changes. A gap in addendum numbers = MISSING ADDENDUM. Anything that hits FP scope = RE-CHECK PRICE.
  - One folder per job, matched on project and city, not date. Add new files, never overwrite, never move, merge or delete a folder. Folders: `ITB` (each GC's invite plus `ITB Log.md`), `Bid Plans\Plans`, `\Specs`, `\Addenda`, `\RFIs`.
  - File to `M:\Mack Plumbing Folder\Estimating\Needs bid\M-D-YY Project City`. If M: can't be reached: Rod's Mack OneDrive `Estimating\SPK Bids\`, and tell Rod where it went. Never C:.
  - Never type a password, create an account, click Accept/Decline/Submit, or answer a GC. A login or captcha wall goes in Rod's email.

## Output

**Phase A** file: `<Job> - Go-No-Go and Phase A Register <YYYY-MM-DD>.md` plus a printable PDF, in the bid's Needs bid folder, or OneDrive `Estimating\SPK Bids\` if M: can't be reached (filing rules in `Two-Phase Plan Review.md` section 6). Register lines follow section 3 of that file; write "n/a" rather than drop a line.

```
PHASE A: [job] | [date] | file rev [from Two-Phase Plan Review.md]
JOB: [name] | GCs: [names, due dates] | BID DATE: [date]
ADDENDA AND RFIs RECEIVED: [table: number | date | FP impact or "No FP impact found"]
REGISTER (bid qualifications; Phase B marks each HELD / CHANGED):
 1 Drawing list, dates, revision
 2 Code basis: 13/13R | OBC year | NFPA 13 edition
 3 Stories: code page [x] | building section [y] | [match / RFI #]
 4 Area by path, per floor: new | existing | attic | interstitial
 5 Hazard by area + sf-per-head factor
 6 Heads: whole area ÷ factor [x] | room by room [y] (markup backs room count)
 7 Systems: wet/dry/preaction/standpipe/FDC, dry areas and why
 8 Water supply source/date or qualified | pump alternate basis
 9 Interstitial Y/N | truss-fill qualification | armover areas
10 Attic: required or excluded | flat/gable | width
11 Extras: backflow | riser manifold | FDC (sizes assumed)
12 Design basis
13 Renovation: visible areas, concealed exclusion, adjuster basis
14 Trips: local none / over 70 miles count
15 Exclusions: standing + job-specific
16+ Job-specific assumptions
MATERIAL TAKEOFF: [per building: heads by type/temp | pipe LF by size and material | fittings | hangers | valves | specialties]
CODE CALLS: [CC/AHJ # cited | new Drafts logged, each with its register line]
LESSONS APPLIED: [entry → where it shows up]
PLAN SCAN: [sheets scanned | method (vector/OCR/tiles) | scale per view: CONFIRMED / CHECK / STOP | drawing's own counts]
HEAD COUNT MARKUP: [file name, beside the register | narrative on cover | count by type matches the legend Y/N]
OPEN RFIs: [numbered: sheet | question | $ or scope at stake | register line that carries it]
VERIFY ON PLANS: [numbered: sheet | look at | what Claude read | what changes if wrong; misreads marked "corrected"]
RED FLAGS: [anything triggering risk pricing]
LESSONS TO LOG: [drafts for Rod's OK]
```

**Phase B** file: `<Job> Phase B Post-Design Review <YYYY-MM-DD>.md` in the job's `(1) SPRINKLER\Drawings - Submittals\` folder.

```
PHASE B: [job] | [date] | file rev [from Two-Phase Plan Review.md]
REGISTER: [each Phase A line marked HELD / CHANGED]
DIFFERENCES: [line # | bid basis | design | % | bucket | next step]
TRUSS / ARMOVERS: [truss profile in CAD received, areas over 4 in., fill or steel; armover count and areas]
CLOSET TEMPS / PUMP ROOM BACKFLOW: [checks per Phase B steps 5-6]
SHOP DRAWING SCAN: [scale check per view | pipe LF by size and fittings vs the designer's list]
FLAWS FOUND: [numbered: sheet | issue | proposed fix | RFI to designer?]
STOP-FAB ITEMS: [anything over 10% or open]
CLEARED FOR FAB: yes / no: [what's blocking]
LESSONS TO LOG: [drafts for Rod's OK]
```
