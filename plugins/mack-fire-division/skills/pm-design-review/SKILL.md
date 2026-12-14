---
name: "pm-design-review"
description: "Catch fire sprinkler design flaws before they become field rework — NFPA 13/13R applicability, head coverage and obstructions, pipe routing through structure, and coordination with other mechanical trades (duct, plumbing, electrical). Use when a design goes to fab, Rod mentions a routing conflict, a failed inspection, an RFI about design, or anything about NFPA 13, 13R, or Ohio code on a live job. New design or shop drawings go to Phase B in mack-two-phase-plan-review first. Code rulings live in the Code Calls library."
---

# Design Review & Trade Coordination

**The economics:** a flaw caught at shop-drawing review costs a markup. Caught at fab, it costs re-cut pipe. Caught at rough-in, it costs crew rework and schedule. Caught by the inspector, it costs all of that plus credibility with the GC and AHJ. Every hour of drawing review buys back ten in the field.

**Designer relationship — handle with care:** Mack's designs come from 3rd-party NICET III designers, and the division is dead without them. So the posture is rigorous review, diplomatic delivery. Flaws get raised as questions and RFIs ("help me understand the coverage at grid C-4"), never accusations. Corrections go to the designer privately, never aired to the GC or AHJ. When their work is good, say so. Track patterns quietly: a recurring issue type is one constructive conversation about standards, not a running scorecard. Mack still owns this review completely — the designer's stamp doesn't install pipe or eat rework hours; the field does.

**Code caution:** this skill flags issues; it doesn't rule on code. NFPA 13/13R interpretations and Ohio Building Code amendments get confirmed with the designer of record and the AHJ. Check `Code Calls/_Index.md` first; a new question is logged there as a Draft call, and every AHJ ruling goes in `Code Calls/AHJ Calls.md` by jurisdiction, person and date — jurisdictional quirks are money.

## Review 1 — Applicability & basis (before anything else)

- Right standard? 13R is limited to qualifying residential occupancies within height limits — verify the building qualifies under the OBC edition the AHJ enforces; podium buildings often mean 13 below the deck and 13R above `[VERIFY WITH DESIGNER/AHJ per job]`.
- **Code editions** the design is drawn to match the bid basis (OBC year, NFPA 13 edition). If the AHJ is enforcing a newer edition than the contract, that's a change — flag it to `change-order-management` now.
- Design basis matches the bid: hazard classifications, density/remote area, water supply data (stale flow tests get retested), pump assumptions.
- **Compare design to estimate:** head count and pipe footage vs. what was bid. A design more than 10% over the bid basis on any system stops fab (Playbook audit log, Nov 9, 2026) and is either a bid problem (postmortem it) or a design problem (challenge it now, not at closeout).

## Review 2 — The flaw checklist (mark ✅/⚠️/❌ per sheet)

- **Coverage:** spacing within limits for head type and hazard; no dead corners; closets, soffits and bathrooms handled per the applicable standard's exemptions (13R exemptions differ from 13).
- **Obstructions:** beams, ducts, lights, cabinets vs. the obstruction rules — the #1 inspection failure. Check the reflected ceiling plan AND mechanical drawings, not just the FP sheet.
- **Concealed/combustible spaces & attics:** treatment differs sharply between 13 and 13R — a missed attic requirement is a five-figure surprise. Confirm explicitly.
- **Dry/freeze exposure:** garages, attics, canopies, breezeways — anything that can freeze has a dry head, dry system, or heat-trace answer on paper.
- **Hydraulics sanity:** calc'd remote area in the most demanding location; safety margin below the supply curve noted `[VERIFY WITH GREG what margin Mack considers safe]`.
- **Seismic:** much of Ohio is low seismic, but verify per project structural notes.

## Review 3 — Routing & other mechanicals

- Overlay FP mains against structural (joist direction, beam depths, bearing walls) — can the main actually run where drawn at the elevation drawn?
- Overlay against HVAC ducts (they win on size), plumbing gravity lines (they win on slope), and electrical. Sprinkler pipe is usually the most flexible trade, but flexibility gets paid in field hours — fight for corridor space in coordination meetings instead of eating reroutes silently.
- Drops through rated assemblies have listed penetration details; riser and valve locations are accessible and reachable by the crew.
- Attend (or send the foreman to) the GC's coordination/BIM meetings for congested areas. A conflict found in the field routes to `change-order-management` (field condition, notice clock starts).

## Review 4 — Trade deviation enforcement (the HVAC fight)

Approved coordination drawings are a contract between the trades. When another trade installs somewhere other than the approved plans and Mack has to reroute, that cost is theirs. Winning it is 100% documentation:

1. **Before rough-in in any congested area, photo the overhead** and have the foreman spot-check installed duct and plumbing against the approved coordination set. Flag deviations BEFORE Mack installs.
2. When a deviation forces a reroute: **stop, document, notify.** Photos with a tape in frame, the approved drawing marked actual vs. planned, written notice to the GC's PM the same day naming the trade. Then `change-order-management` — the notice clock is running.
3. **Never silently reroute.** A quiet fix costs the hours AND teaches everyone Mack absorbs coordination failures.
4. Log every deviation per job (`trade | area | approved vs actual | hours impact | CO # | recovered $`). A pattern by one sub is leverage at the next coordination meeting.

## Review 5 — Plan-review comments and contingencies (the AHJ)

A conditional approval lets rough-in go ahead while contingencies are worked out — that's the point of it. The risk is letting a contingency sit. (Lesson: Belle Oaks, Nov 2026.)

1. **Log every comment and contingency** on the job the day the review letter arrives: item, code section cited, owner (Mack, designer, architect, GC), date.
2. **Answer fast, in writing** — code references plus the approved drawings, through the AHJ's portal or by email with the GC copied. If we don't understand the comment, ask the AHJ in writing that week.
3. **No answer from the AHJ? Follow up in writing** and copy the GC. Keep every date. If the GC tells Mack to stop talking to the AHJ, get it in writing and note it on the job.
4. **Building-code items** (draftstopping, fire partitions, rated assemblies) belong to the architect and GC — push them there in writing the same week.
5. **Anything the AHJ requires beyond NFPA 13 or the approved design is added scope.** Document it and route to `change-order-management`; decide with Rod whether it's worth fighting or just pricing.
6. A contingency isn't closed until the AHJ says so in writing. Track it until then.

## Feed the lessons log

Every failed inspection, design flaw that reached fab or the field, or AHJ quirk gets a new lesson file in `Lessons Learned/` in the Fire Division Library (Rod's Mack OneDrive, folder `Fire Division Library`), named `YYYY-MM-DD Job short topic.md`, plus one line at the top of `Lessons Learned/_Index.md`. Keep it about 1,000 characters with these lines: What happened · Why · Cost · Next time · Checklist (which checklist or skill should change, or "Pending"). Never rewrite an old lesson file; show Rod first. AHJ rulings also go in `Code Calls/AHJ Calls.md`. Before a review, read `_Index.md` for lessons on the same building type, design issue or AHJ. Never put a designer's name in an entry — say "designer" and keep the name in the job's own notes.

## Output per review

```
JOB | sheet set/rev | date | reviewer
BASIS CHECK: [13/13R, code editions, supply data, est-vs-design delta]
FLAWS FOUND: [numbered: sheet, issue, proposed fix, RFI needed?]
COORDINATION RISKS: [areas needing trade overlay or BIM time]
AHJ CONTINGENCIES: [open items, owner, last action date]
CLEARED FOR FAB: yes / no — [what's blocking]
```

Nothing goes to fab with an open ❌.