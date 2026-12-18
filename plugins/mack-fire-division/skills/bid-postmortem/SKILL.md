---
name: "bid-postmortem"
description: "Learn from every bid outcome and every job closeout to calibrate future pricing. Use this skill whenever a bid result comes in (won or lost), a job finishes and actual costs are known, Rod mentions hit rate or win rate, or someone asks how Mack's pricing compares to the market. Step 5 of 5: after bid-review-qa and the bid result."
---

# Bid Postmortem & Calibration

Greg's instincts are 30 years of postmortems he never wrote down. Rod doesn't have 30 years, so the writing-down has to do the compounding. Two loops: **bid day** (did we win, and by how much?) and **closeout** (did the winning number actually make money?).

**Where it goes:** `Lessons Learned/Bid Results and Closeouts.md` in the Fire Division Library (Rod's Mack OneDrive, folder `Fire Division Library`), reached with the Microsoft 365 connector. Read the file right before changing it and write the whole file back (OneDrive keeps version history). Newest entry at the top, dated. Show Rod first; one OK covers the session. If the connector isn't available, put the entry in the reply under `TO FILE → Lessons Learned/Bid Results and Closeouts.md`.

## Bid-day loop (within a week of results)

1. **Get the intel:** the winning contractor and number if you can. The follow-up call in `gc-relationship-management` is where this comes from. Even "you were 8% high" is gold.
2. **Log it** under Bid results and closeouts:
   `date | job | type | our price | winner and their price | gap % | margin we carried | why we won or lost | lesson`
3. **Diagnose losses honestly.** It's one of: (a) cost too high (takeoff or labor hours wrong), (b) margin too fat for the situation, (c) the competitor bought the job (log it and move on), (d) relationship — we were never really in it. (d) routes to `gc-relationship-management`, (a) to a takeoff and labor-hours review, (b) to Greg's margin calls.
4. **Diagnose wins too.** A big gap means money left on the table or a takeoff miss. Re-check before celebrating.

## Weekly hours loop (accounting runs about 3 months stale)

Don't wait for accounting. **Worked hours come from the worked-hours source line in `Ground Truth.md`; don't name a source here.** BusyBusy hours are the true hours; hours logged from the Management Schedule are a running estimate that runs high, so mark any variance built on them as provisional and don't move pricing on them alone. Compare hours to date against estimate to date on every active job. Labor is the volatile cost, so this gives most of the calibration signal in real time. When accounting's stale reports land, use them only to true up material and subs.

The planner is Excel: read it anytime. Edit it only from the real file (Rod's laptop linked, or in a cloud session the file downloaded byte for byte through the connector): change a copy, test it, upload the copy beside the original for Rod to swap in. Otherwise give Rod the numbers to enter. Never rebuild it blind through the connector.

The Monday weekly progress reports ("Mack Fire's weekly progress @ <job>" in Outlook) explain *why* hours moved — rework, delays, inspections. Use them to label the variance.

This loop is also Bob-curveball insurance: when cash slows and Bob asks money questions, Rod answers from current numbers on the spot.

## Closeout loop (when actuals land)

Before comparing, pull Greg's side from the done-job folder: the billing schedule of values (AIA G703, hours and $ by area) and the turnover Post Design sheet, then price the bid in today's labor dollars (Job History AW:AZ). Method: `Lessons Learned/Bid Results and Closeouts.md`, Closeouts.

Compare estimate vs. actual: material, labor hours, subs. Log under Bid results and closeouts:
`date | job | estimated hours | actual hours | estimated margin | actual margin | top 2 reasons it was off`

Any estimating miss worth remembering also gets a new lesson file in `Lessons Learned/` in the Fire Division Library (Rod's Mack OneDrive, folder `Fire Division Library`), named `YYYY-MM-DD Job short topic.md`, plus one line at the top of `Lessons Learned/_Index.md`. Keep it about 1,000 characters with these lines: What happened · Why · Cost · Next time · Checklist (which checklist or skill should change, or "Pending"). Never rewrite an old lesson file; show Rod first, with the checklist line that should change. Chronic labor overruns on a building type mean the labor hours need revising: put the corrected numbers in the "Labor hours" section of `Greg Capture/Greg Notes.md` and flag them for the Greg Rates tab — don't just note it.

## Blind-bid score (when Claude priced the job blind)

Score three numbers and add the row to `Takeoff Compare/Claude Scorecard.md`: heads vs. installed (Job History col K), hours vs. actual (col M), and price vs. Greg's bid in today's labor dollars, with and without placeholder extras. Heads should run 0 to +10% over installed (Rod, Dec 18, 2026): under is a miss, more than +10% is a layout error; either one gets a claude-miss lesson. A price miss gets traced line by line to a rate, a placeholder extra, a deal term or labor-rate escalation before any rate moves.

## Health metrics (monthly, and before any meeting with Scott or Bob)

- **Hit rate** overall and by GC and building type. The signal is the trend and the segment. Winning everything = too cheap; winning nothing at a top GC = a relationship problem, not a pricing one.
- **Margin slip:** average (bid margin − closeout margin). The truest measure of the whole estimating system.
- **Estimating capacity:** bids out per month vs. hours available — feeds `bid-go-no-go`.

Show these to Scott as trends, and have them ready for Bob. "Here's how the division's pricing is holding up after Greg" is exactly the confidence signal a new division head needs to send.