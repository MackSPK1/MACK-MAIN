---
name: "manpower-forecasting"
description: "Forecast Mack's field manpower months out by loading every job's GC schedule against the fire crew's capacity, and answer \"can we man it\" for bid decisions. Use whenever Rod uploads a GC schedule (PDF/Excel/Procore export), asks about capacity, backlog fit, \"can we take this job,\" months-ahead planning, or updating the manpower forecast."
---

# Manpower Forecasting (months out)

Two questions this skill answers, continuously: **(1)** Where does committed work collide with the fire crew's capacity (size per `Ground Truth.md`; roster in `Crew/ratings.md`) in the coming months? **(2)** When a bid invitation lands, can Mack actually man the job in the GC's timeframe — and should that change the bid/no-bid or the price?

The working tool is `manpower-forecast-planner.xlsx` (in the Fire Division Library). This skill is the procedure for feeding and reading it.

## Feeding the forecast — when a GC schedule is uploaded

0. **Date rule (Rod, 11/23/26).** Rough and finish dates come from the most recent GC schedule; the contract schedule counts only if it is still the latest. If the GC has not given a date, leave the cell OPEN (blank, orange) for Rod to confirm — never estimate or derive one. Those hours show in Inputs col Q until confirmed; list every open cell on the Changes tab. When a crew is already on site per the Management Schedule, that start date beats paper.
1. **Extract Mack's dates, not the whole schedule.** From the uploaded schedule find: sprinkler rough-in start/end per area, trim start/end, test/inspection dates, and any milestones Mack depends on (deck pours, ceiling close-ins). Ignore the rest.
2. **Convert to TWO windows, not one** (sprinkler loading is a camel curve): the ROUGH window (with the other trades) and the TRIM window (end of job, chained to the GC's CO date). The planner spreads ~65% of hours over rough, ~25% over trim, and ~10% pit stops across the gap [splits VERIFY WITH GREG; override per job]. One row per job on the Inputs sheet.
3. **Diff against the previous revision** if one exists: compressed durations, resequenced floors, slid milestones. Compression that raises Mack's cost routes to `change-order-management`; either way the forecast dates get updated same session.
4. **Sanity-check the implied crew**: remaining hours ÷ window weeks ÷ 40 = average men required. If that number exceeds what the GC's schedule realistically allows on site (or what the job can absorb), the schedule and the estimate disagree — flag it now, not in month three.

## Reading the forecast

- **Red weeks (committed > capacity):** present options, never just the problem — overtime (premium priced into which job?), shift crews (which GC gets the call?), or slide a start (tell that GC immediately). A red week 3 months out is a phone call; a red week next Monday is a crisis.
- **Green weeks (4+ man-weeks slack):** backlog appetite is up — feed `bid-go-no-go` and tell Rod which GCs to shake for work landing in that window (`gc-relationship-management`).
- **The 15% service reserve is not slack.** It protects Eric's small work and change-order response. Don't plan into it.

## Answering "can we bid this job" (capacity leg of go/no-go)

When a bid opportunity has a construction timeframe:
1. Estimate hours (from Greg's sq-ft tables once captured, or the takeoff).
2. Overlay the job's likely ROUGH window against existing rough humps — rough is what collides. Then check the trim window: trim crews are small but immovable (CO-date chained), so stacked trim weeks are a quieter but harder conflict.
3. Verdict: **fits clean** / **fits with moves** (name them) / **collides** (bid only with schedule relief, priced overtime, or a hiring decision — surface it to Rod and, if hiring, to the hiring conversation with Scott in `division-transition`).
4. Remember award lag: bid date ≠ start date. A job bid today likely mans up 1–3+ months out — check THAT window, not this one.

## Discipline

- Hours-worked-to-date: use Rod's BusyBusy weekly hours report when he uploads one (that is the real number). Until then, and to fill gaps, count the daily Management Schedule emails at 10 hrs per man per day (latest email per day; Greg's count, Adam's and Steve's don't; HOME and Service tracked as their own lines). Scheduled is not worked, so flag it as a running estimate that runs high. Map schedule job names to planner rows with the job-name crosswalk Rod approved; never guess a match. If hours stall, the forecast is fiction — say so rather than pretending precision.
- Before each refresh, compare the Management Schedule's manned jobs with the curve: manned jobs with no hours on the curve, and loaded jobs nobody is on, both get flagged.
- Every schedule revision received = forecast updated in the same session. Stale forecasts are worse than none; they create false confidence.
- Monthly: reconcile forecast vs. what actually happened last month; if jobs chronically run longer/heavier than spread, adjust how windows are loaded (front-loaded rough-in hump is common — hand-load those weeks).