---
name: "pm-schedule-tracking"
description: "Tracks one fire sprinkler job's schedule: milestones, three-week look-aheads, GC schedule revision diffs, written delay notices and slippage warnings. Use whenever Rod uploads or discusses a GC schedule or revision, a job's timeline, rough-in dates, inspections, \"when does X start,\" or weekly job status. Not for crew capacity across jobs or \"can we man it\" (manpower-forecasting)."
---

# Schedule Tracking

A sprinkler sub doesn't control the schedule — the GC does. So the game is: know Mack's critical path inside the GC's schedule, see changes early, and never be the trade holding up the job (or be blamed for it when it's not true — documentation wins that argument).

## Current process (work within it)
Scheduling today is manual: software that sends an email, run by Josh Klein. Don't rip this out day one — Josh is an ally Rod trained, and the process works. Layer the milestone spine and weekly questions ON TOP of his emails. Also: each GC lives on their own platform (Procore, Autodesk, Tripoint, etc. — per the GC book); the GC's platform schedule is the schedule of record, and revisions land there — make sure someone at Mack has login access and checks it weekly per job.

## Per-job milestone spine (create at job start, in the job's project)

```
JOB | GC | GC's PM & super | contract start–finish
1. Submittals sent → approved        [date → date]
2. Permit issued                     [date]
3. Fabrication ordered → delivered   [date → date]
4. GC underground in + flush cert in hand, riser in   [date]
5. Rough-in by floor/area            [per-floor dates]
6. Trim by floor/area                [per-floor dates]
7. Hydro/test → final inspection     [date → date]
CURRENT GC SCHEDULE REV: [#, date received]
```

Check the shared Plumbing Schedule calendar (sprinkler entries are red; never touch the green plumbing ones) and the daily Management Schedule email for date and crew moves on active jobs.

## Weekly rhythm (pairs with the manpower board)

Every week per active job, answer four questions:
1. **Where are we vs. plan?** (areas complete vs. scheduled)
2. **What changed in the GC's schedule?** Run the revision diff below on every schedule revision the GC issues — compressed durations and resequencing are how subs get silently accelerated.
3. **Three-week look-ahead:** what areas open up, what must be fab'd/delivered/manned to hit them (feeds `pm-material-logistics` and `manpower-forecasting`).
4. **Who's blocking us?** If ceilings aren't framed or MEP overhead isn't done, notify the GC in writing THAT WEEK. Contemporaneous notice is the whole ballgame in delay disputes.

## GC schedule revision diff (this skill owns it)

When a GC schedule or revision lands, the diff happens here and only here; `manpower-forecasting` does not repeat it.
1. Pull Mack's dates: rough-in and trim per area, test/inspection, and the milestones Mack depends on (deck pours, ceiling close-ins).
2. Compare to the revision logged on the milestone spine: compressed durations, resequenced floors or areas, slid milestones, a stretched rough-to-trim gap, extra trim return trips.
3. Cost goes up → `change-order-management` with the revision attached. Blocked by others → written notice to the GC that week.
4. Update the spine's CURRENT GC SCHEDULE REV line.
5. Hand the updated rough and trim dates to `manpower-forecasting` in the same session. First schedule on a new job: build the spine, then hand off.

## Sprinkler-specific schedule watch
- Track the ROUGH window and TRIM window as separate commitments with a gap between — that's the trade's shape. Protect the trim date hardest: it's chained to the GC's certificate-of-occupancy push and will not move for Mack's convenience.
- **Gap growth is money.** If a schedule revision stretches the rough-to-trim gap or splinters trim into extra return trips beyond the mobilization count stated in the bid, that's added cost — the revision diff above routes it to `change-order-management`.
- During the gap, the job is NOT asleep: pit stops (riser, inspections, drops) need small-crew slots on the manpower board, and material for trim needs a re-staging plan before the trim crew lands.

## Slippage triggers (raise these to Rod unprompted)

- Actual hours burned ≥ estimated hours for an area that isn't finished (hours from the worked-hours source line in `Ground Truth.md`; Management Schedule counts run high, so say which source)
- Inspection scheduled with open design ❌ items (Phase B in `mack-two-phase-plan-review`, or `pm-field-coordination` once on site)
- Fab delivery date later than the area's rough-in start
- Two consecutive weeks of "waiting on GC" — escalate from super to GC's PM, in writing, friendly tone

## Inspection discipline

Never call an inspection to "see what happens." Failed inspections burn AHJ goodwill, which is a division asset. Pre-walk with the foreman against the design review checklist first.