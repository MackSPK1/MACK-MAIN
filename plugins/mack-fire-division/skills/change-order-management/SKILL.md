---
name: "change-order-management"
description: "Protects and grows margin on sold jobs through disciplined change order handling. Use whenever a live job's scope shifts: drawing revisions, GC-directed changes, added heads or relocations, an inspector or AHJ asking for more than code or the approved design (extra heads, a hose cabinet), schedule acceleration; or when Rod asks about pricing or writing a CO, whether something is a change, or a dispute over extra work. Comes last: not for checking a new design against the bid (Phase B in mack-two-phase-plan-review) or the field paperwork on a conflict (pm-field-coordination)."
---

# Change Order Management

Bid-day margin is theoretical; closeout margin is real. The gap between them is mostly change-order discipline. This is also a relationship instrument: fair, fast, well-documented COs build GC trust; petty or ambush COs destroy it. The goal is *paid for everything Mack does, surprising to no one.*

## The iron rules

1. **No work without paper.** No added/changed scope proceeds without a signed CO or, minimum, a written directive (email counts) acknowledging cost/schedule impact TBD. "The super told our foreman to" is a donation.
2. **Notice on time.** Contracts carry notice deadlines (often 7–21 days from discovering the change). Blowing the deadline can void a legitimate claim. On every job start, extract the CO notice terms into the job file.
3. **Price changes at CO rates, not bid rates.** Changes are disruptive: out-of-sequence work, remobilization, small quantities. Use the contract's allowed OH&P on changes; include supervision, retesting/drain-down, as-built revisions — the soft costs estimators forget.
4. **Deductive changes get scrutiny too.** When scope is removed, credit the direct cost, not the loaded price — Mack keeps its OH&P where the contract allows. Know the contract language before conceding.

## What counts as a change (train the field to flag these)

- Drawing/spec revisions after bid (diff every revision against the bid set — never trust the cloud marks alone)
- Field conflicts with other trades forcing reroutes
- Added or relocated heads for ceiling/lighting changes
- Schedule acceleration, compression, or trade stacking (evidence comes from the GC schedule revision diff in `pm-schedule-tracking`)
- Differing site conditions vs. bid documents
- AHJ/inspector requirements beyond the approved design
- GC-caused delays with crews mobilized

## CO package format

```
CO #[n] — [job] — [date]
CAUSE: [what changed, who directed it, reference RFI/ASI/revision #]
SCOPE: [work added/deleted, specific]
PRICE: material / labor (hrs × rate) / equip / subs / OH&P per contract = $
SCHEDULE: [+X days or "no impact" — never silent]
NOTICE: [contract clause, date noticed]
STATUS: [proposed → approved → billed]
```

## Follow-up discipline (COs die of silence, not rejection)

Maintain a CO aging log per job: `CO # | $ | submitted | days out | last follow-up | next step`. Rules (Rod's cadence — he reports monthly):
- **14 days** no response → PM follows up with the GC's PM (verbal + email recap).
- **30 days** → Rod calls; ask what's blocking approval and whether pricing questions can be settled on the phone.
- **Monthly** → full aging log review, aligned to Rod's monthly reporting: total $ proposed / approved / billed per job, plus anything past 30 days flagged by name. This roll-up is also part of the Bob cash story.
- **Before every pay application** → review the log; unapproved COs for work already performed are unbilled money aging toward a dispute. Decide per contract terms whether to carry them on the pay app as pending.
- **Never start the NEXT change for a GC who's sitting on approvals** without Rod's explicit call — leverage exists before the work is done, not after.
Review the full aging log whenever this skill runs on a job with open COs.
- **Who calls it:** the job's PM owns the CO. Anything over $10k gets Rod's call before work starts (`Ground Truth.md`).

## Feedback loops

- Recurring CO causes are estimating lessons: if the same gap keeps generating COs (e.g., chronic ceiling coordination), it belongs in `mack-two-phase-plan-review` takeoff assumptions or `bid-pricing-margin` risk pricing. Route it to `bid-postmortem`.
- A GC's CO behavior (fair? slow? combative?) goes in the GC book — it's a pricing input on their next bid.

## Feed the lessons log

When a CO fight is lost, or a scope gap cost money that the bid should have caught, log it as a new lesson file in `Lessons Learned/` in the Fire Division Library (Rod's Mack OneDrive, folder `Fire Division Library`), named `YYYY-MM-DD Job short topic.md`, plus one line at the top of `Lessons Learned/_Index.md`. Keep it about 1,000 characters with these lines: What happened · Why · Cost · Next time · Checklist (which checklist or skill should change, or "Pending"). Never rewrite an old lesson file; show Rod first.