---
name: "bid-go-no-go"
description: "Decides whether Mack should bid a fire sprinkler job at all: full bid, coverage bid or no-bid, plus the GC call that goes with a no. Use when a bid invitation, ITB or opportunity arrives, the bid scan turns up a sprinkler job, or Rod asks \"should we bid this,\" \"is this worth pursuing,\" or is triaging a pile of invitations. Step 1 of 5: runs after bid intake (step 0, the bid scan) and before any takeoff; next is mack-two-phase-plan-review (takeoff and Phase A register)."
---

# Bid / No-Bid Decision

Estimating hours are the division's scarcest resource. A disciplined no-bid is a profit decision. But relationship math matters too: turning down a good GC repeatedly gets Mack dropped from their bid list. This skill weighs both.

**Where it sits:** step 1 of 5 in the bid chain. Bid intake (step 0: the bid scan, `Two-Phase Plan Review.md` section 2, run by `mack-two-phase-plan-review`) → go/no-go → takeoff and Phase A register (`mack-two-phase-plan-review`) → price (`bid-pricing-margin`) → check (`bid-review-qa`) → result or closeout (`bid-postmortem`). In the bid scan, `Two-Phase Plan Review.md` section 2 runs this skill first for every sprinkler job it finds.

## Score the opportunity (5 minutes, before opening the plans in earnest)

Answer each; any single ❌ on a hard gate kills the bid.

**Hard gates:**
- Can Mack bond it, if bonding is required? (Check with Bob/office — know the single-job and aggregate limits.)
- Is the bid date achievable given current estimating load? A rushed takeoff is worse than no bid.
- Can we man it in the GC's window? Run the `manpower-forecasting` bid check. If the crew is booked through the rough window, it's a no or a price-and-schedule conversation, not a quiet yes.
- Is the GC someone Mack would take a contract from? Check the GC's file in the Division Library: Rod's Mack OneDrive → `Fire Division Library/GC Book/<GC name>.md` (reach it with the Microsoft 365 connector). Look at payment history and CO fairness. Slow-pay/litigious GCs are a no unless Bob overrides.
  - **No file for this GC, or only the template?** Treat it as UNKNOWN, not clean. Say so in the decision output, ask Rod what he knows (and, until Dec 31, whether Greg knows this GC), and offer to start the GC's file from `GC Book/_template.md` via `gc-relationship-management`. Never pass this gate on missing data.
- Is the scope within licensing/capability, or safely subbed?

**Weighted factors (rate each 1–5):**
- Relationship value: does this GC feed Mack steady work, or want a real relationship? A "coverage bid" for a GC who already has a favorite is worth little — but occasionally worth doing cheap (minimal takeoff, safe high number) to stay on the list. Say so explicitly if that's the play.
- Fit: building type Mack knows → higher hit probability and margin confidence.
- Competition: fewer bidders, better odds. Ask the GC who's bidding — good GCs will tell you.
- Size/backlog fit: does it fill a hole in the schedule or collide with committed work?
- Margin potential: negotiated / design-build / niche scope beats open-bid commodity work.

## Decision output

```
JOB | GC | bid date
DECISION: BID (full) | BID (coverage — minimal effort, protective number) | NO-BID
GC BOOK: on file | UNKNOWN — no entry (what Rod/Greg said instead)
REASONING: [3 sentences max]
NEXT: [BID → mack-two-phase-plan-review, full or coverage takeoff | NO-BID → who calls the GC and what they say]
```

In the bid scan, this block goes at the top of `<Job> - Go-No-Go and Phase A Register <date>.md`.

**The no-bid call matters as much as the decision.** Never silently ghost an invitation. A prompt, honest "we're loaded up this quarter, please keep us on the list — we want the next one" preserves the relationship. Log it in the GC's file in `GC Book/` via `gc-relationship-management`.

## Greg's read (until Dec 31, 2026)

While Greg is still at Mack, review borderline calls with him and log his reasoning in `greg-knowledge-capture`. His no-bid instincts (which GCs shop numbers, which job types always go bad) are exactly the kind of knowledge that evaporates when he leaves. Any GC intel he gives goes into that GC's `GC Book/` file too.

After Dec 31, use what's captured instead: `Greg Capture/Greg Notes.md` and the GC's `GC Book/` file.