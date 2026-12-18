---
name: "bid-pricing-margin"
description: "Builds the price on a Mack fire sprinkler bid from a finished takeoff, using the Bid Checker in Mack's pricing workbook and the house rules in Ground Truth: rates by hazard, extras, adjusters, fire pump alternate, margin and risk adders. Use when Rod asks to price a job, what to bid it at, labor hours, markup or margin, or how to price unfamiliar or risky scope. Step 3 of 5: after the takeoff and Phase A register, before bid-review-qa."
---

# Bid Pricing & Margin

This skill builds the number. `bid-review-qa` checks it. `bid-postmortem` reports how past numbers held up, and this skill reads that before every price.

The bid order: (1) `bid-go-no-go` → (2) takeoff and Phase A register (`mack-two-phase-plan-review`) → (3) this skill → (4) `bid-review-qa` → (5) `bid-postmortem`.

## Read first

All in the Fire Division Library (Rod's Mack OneDrive, folder `Fire Division Library`), reached with the Microsoft 365 connector. This skill keeps no numbers of its own; use the Library's.

1. `Ground Truth.md`, section "House estimating rules": rates and sf per head by hazard, extras, design markup, fire pump alternate, adjusters, trips, labor share and cost rate, margin targets, material quote age, prevailing wage.
2. `Mack_Fire_Pricing_by_Occupancy.xlsx`: the Bid Checker builds the price; the Greg Rates, Adjusters and Job History tabs feed it.
3. `Lessons Learned/_Index.md`: open the lessons matching this building type, GC, town (AHJ) or system.
4. `Lessons Learned/Bid Results and Closeouts.md`: how similar bids and jobs held up.
5. `Greg Capture/Greg Notes.md`: Greg's answers and the open pricing questions.
6. The GC's file in `GC Book/`: payment speed, change-order fairness, contract pattern.

## How to price

1. Start from the Phase A register. Every assumption on it becomes a written qualification.
2. Run the job through the Bid Checker. Edit the workbook only from the real file: Rod's laptop linked, the file attached to the chat, or in a cloud session the file downloaded byte for byte through the Microsoft 365 connector. Change a copy, test it, and upload the copy beside the master for Rod to swap in; never write over the master and never rebuild it from the connector's text. Without the real file, give Rod the inputs to type.
3. **Extras are quoted, not guessed** (Rod, Dec 18, 2026). First check the quote scope: an apartment lump sum may already carry the standpipe inside the floor price, and "from the flange brought in by others" means backflow by others (quantity 0, and say so). Every extra left with a quantity is priced from a current quote or a recent job and marked Y in the Bid Checker's Quoted column (H). A placeholder holds the bid at NOT READY.
4. **Deal terms are adjusters** (Rod, Dec 18, 2026). Read the bid invitation and the front-end specs for FBE / CSB / MBE / WBE participation, BABA, flange-based scope, bonds and tax exemption. Participation goes on its row on the Adjusters tab (the % lives there, not here). BABA gets compliant quotes. Anything unusual goes in the register and the GC's file in `GC Book/`.
5. Answer every adjuster Y or N, with a percent on each Y (height, occupied or messy renovation, shift work and the like). Carry the fire pump alternate on every bid unless there's a written reason. Count trips only where Ground Truth's trip rule says to.
6. Prevailing wage jobs: follow Ground Truth's prevailing wage rule, state the wage determination and its date in the qualifications, and carry the certified-payroll admin cost.
7. Set margin. Start from Ground Truth's targets, then adjust for competition, the GC's behavior (GC Book), job size, and how badly the backlog needs work (ask Rod; Scott if it's a company call). Write the margin and a two-sentence reason; `bid-postmortem` calibrates against it.
8. Show Scott's math on anything non-vanilla: the $/sf price, the head count with its safety factor shown, and heads × $/head as the cross-check.
9. **Heads run heavy; the price carries no pad** (Rod, Dec 18, 2026). The head count should land 0 to +10% over what gets installed: under is a miss, more than +10% means a layout error. That heavy count is the negotiating room. Don't add a separate negotiation pad to the price.
10. The Bid Checker status must read READY. Then hand off to `bid-review-qa`.

## Unfamiliar or risky scope

Don't price it like familiar work with a vague fudge factor.

Big box retail splits (Rod, Dec 18, 2026): ESFR, rack or other storage areas are laid out per head and costed out like any unfamiliar scope; plain upright sales floor and stockroom price by the $/sf on the big-box row of Greg Rates.

1. **Name the unfamiliar part** (ESFR or storage, fire pump install, preaction, freezer dry system, occupied retrofit, historic building).
2. **Split it:** which parts are familiar (pipe is pipe) and which are new (pump commissioning, nitrogen generators, infection-control rules).
3. **Get a real number for the new part:** vendor quote, sub quote, or a call to a peer contractor. Not a guess.
4. **Add a labeled contingency line,** sized to how much of the job the new scope touches. A visible contingency can be questioned later; a hidden pad can't.
5. **Consider walking:** route back through `bid-go-no-go`. Sometimes the most profitable risk call is not bidding, or bidding high enough that winning is fine.
6. **Log the open question** in `Greg Notes.md` so it gets asked while Greg is available, and answered there for whoever prices it next.

## Output

```
JOB: [name] | [date] | estimator: [name]
BASIS: hazard rows | floor sf / attic sf / interstitial sf | rates from Ground Truth ([its Last updated date])
EXTRAS: backflow | riser | FDC | standpipe | other — each Quoted Y, or in the $/sf already
DEAL TERMS: participation | BABA | flange scope | bonds | tax — each read, adjuster or none
ADJUSTERS: [each Y with %, or none]
PUMP ALTERNATE: [default / vendor quote + markup / none — written reason]
TRIPS: [local — not counted | over the trip-rule distance — count × price]
RISK ADDERS: [named lines with reasoning]
SCOTT'S MATH: $/sf | heads with safety factor | heads × $/head
BID PRICE: $ | floor $/sf | attic $/sf | margin % — [two-sentence reason]
BID CHECKER: READY / not ready — [what's open]
QUALIFICATIONS: [from the register]
NEXT: bid-review-qa
```

## If the Library can't be reached

Say so. Don't price from memory or old numbers. List the inputs Rod needs to enter in the Bid Checker and mark any number given as unconfirmed. If something should be filed, put it in the reply under `TO FILE → <file>`.