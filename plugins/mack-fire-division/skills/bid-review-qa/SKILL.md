---
name: "bid-review-qa"
description: "Final quality check before a Mack fire sprinkler bid is submitted. Use whenever a bid is about to go out the door, Rod asks to \"check my bid\" or \"review this estimate,\" or wants a sanity check on whether a finished bid number looks right (e.g. \"does $4.10/sf smell right?\"). This skill checks a number; bid-pricing-margin builds one. Non-negotiable: every bid passes it. Step 4 of 5: after bid-pricing-margin, before submission; the result then goes to bid-postmortem."
---

# Pre-Submission Bid Review

Every bid passes this review before it goes out. No exceptions.

## The checklist lives in the Library — not in this skill

**The master is `Estimating QA Checklist.md`** in the Fire Division Library (Rod's Mack OneDrive, folder `Fire Division Library`), reached with the Microsoft 365 connector. Read it fresh every time and run every line on it. It's markdown so it can be updated the day a lesson or a Greg answer lands — which is why this skill doesn't keep its own copy that could go stale.

For each checklist line, report **✅ OK / ⚠️ caution / ❌ blocker** with a one-line note. **Any ❌ blocks submission** until it's fixed.

## On top of the checklist, every time

1. **Mack's own lessons.** Read `Lessons Learned/_Index.md` and open the lesson files matching this building type, GC, AHJ (town) or system. For each, say where this bid handles it — or flag it ⚠️.
2. **History check.** Compare $/sf and $/head against similar jobs in `Lessons Learned/Bid Results and Closeouts.md` and the Job History tab of the pricing workbook. More than 20% off: explain why or find the error. Old jobs sold labor at $80-95/hr; compare them in today's labor dollars (Job History AW:BB) before calling a gap.
3. **House rules.** Check the number against the confirmed house estimating rules in `Ground Truth.md` (rates, spacing, inclusions, minimum job). A bid that breaks a house rule needs a written reason.
4. **GC terms.** Look up the GC in the GC Playbook tab of `GC Book/Mack_Contract_Conflict_Database.xlsx` and in the GC's own file in `GC Book/`. Clauses Mack usually loses get priced or qualified, not hoped away.
5. **Math independently.** Recompute extensions and totals fresh. Never trust the original file's totals.

## If the Library can't be reached

Say so, then run this short list of the ones that cost real money, and note that the full checklist still has to be run before submission:
- Every floor, mezzanine, canopy and balcony in the takeoff; every line a number or a zero.
- Square feet split NEW / EXISTING / ATTIC / INTERSTITIAL.
- 13 vs 13R matches the architect's code page; code editions (OBC year, NFPA 13 edition) stated as the bid basis.
- Every freeze-exposed area dry; fire pump call made; flow data in hand or the bid qualified.
- Design and permit carried, and not knocked out by a stale boilerplate exclusion.
- Standing exclusions stated (wiring, fire alarm, extinguishers, cabinets, underground).
- Every takeoff assumption is a written qualification; drawing list and dates stated; validity and escalation stated.
- The Bid Checker's status line reads READY, and no extra rides on a placeholder: every extra with a quantity is Quoted = Y (Rod, Dec 18, 2026).
- Deal terms read off the invitation and front end (participation, BABA, flange-based scope) and priced as adjusters or written as qualifications.
- Head count runs heavy (0 to +10% over the layout or plan count) and the price carries no separate negotiation pad (Rod, Dec 18, 2026).
- Margin and reasoning logged; Scott has seen anything non-vanilla.

## Output

```
BID QA: [job] | [date] | checklist rev [from the file]
BLOCKERS (❌): [each, with the fix]
CAUTIONS (⚠️): [each, one line]
LESSONS MATCHED: [entry → where handled]
HISTORY: $/sf [x] vs similar [y] → [ok / explained / error found]
VERDICT: GO / HOLD
```

## After submission

- Set the follow-up per `gc-relationship-management`: call the GC within 2–3 days of bid day.
- Win or lose, the result goes to `bid-postmortem` (step 5 of 5).
- If this review caught something the checklist doesn't cover, propose the new line for `Estimating QA Checklist.md` and draft the miss as a new lesson file in `Lessons Learned/` plus its `_Index.md` line. Show Rod both before saving.