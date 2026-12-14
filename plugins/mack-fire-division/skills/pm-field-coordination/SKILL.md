---
name: "pm-field-coordination"
description: "Runs Mack's fire sprinkler field coordination on a live job, from permit to final inspection: trade coordination and BIM meetings, routing conflicts found in the field, other trades installing off the approved drawings (the HVAC fight), AHJ plan-review comments and contingencies, and inspections, including a failed one. Use for a reroute or clash on site, a coordination meeting, another trade in our way, a plan-review letter or contingency, an inspection coming up or failed, or NFPA 13/13R or Ohio code on a live job. Not for checking new design or shop drawings (Phase B in mack-two-phase-plan-review) or pricing the extra work (change-order-management)."
---

# Field Coordination: Trades, AHJ and Inspections

**Where it sits:** after award, the design and shop drawings go through Phase B in `mack-two-phase-plan-review` (design vs bid, plus the flaw check: coverage, obstructions, attics, freeze, hydraulics, routing on paper) until they're cleared for fab. This skill takes over from there and runs until the final inspection: the trades, the AHJ and the inspections.

**The economics:** a conflict caught in a coordination meeting costs a markup. Caught at rough-in, it costs crew hours and schedule. Caught by the inspector, it costs all of that plus credibility with the GC and AHJ.

**Designer relationship:** a design fix found in the field goes to the designer as a question, privately ("help me understand the coverage at grid C-4"), never aired to the GC or AHJ. The posture rules are in `Two-Phase Plan Review.md` section 5 (Fire Division Library).

**Code caution:** this skill flags issues; it doesn't rule on code. NFPA 13/13R and Ohio Building Code calls get confirmed with the designer of record and the AHJ. Check `Code Calls/_Index.md` first; a new question is logged there as a Draft call, and every AHJ ruling goes in `Code Calls/AHJ Calls.md` by jurisdiction, person and date. Rod is not the engineer of record.

## Not for

- New design or shop drawings in, or a design going to fab → Phase B in `mack-two-phase-plan-review`.
- Pricing or writing the change order → `change-order-management` (this skill documents and gives notice; that one prices it).
- Job dates, look-aheads, GC schedule revisions → `pm-schedule-tracking`.
- Material, fab, deliveries → `pm-material-logistics`.

## 1. Routing and coordination meetings

- Attend (or send the foreman to) the GC's coordination/BIM meetings for congested areas. Ducts win on size, plumbing gravity lines win on slope; sprinkler pipe is the most flexible trade, but that flexibility gets paid in field hours. Fight for corridor space in the meeting instead of eating reroutes silently.
- Before rough-in in any congested area, photo the overhead and have the foreman spot-check installed duct and plumbing against the approved coordination set. Flag deviations before Mack installs.
- A conflict found in the field routes to `change-order-management` as a field condition; the notice clock starts that day.

## 2. Trade deviations (the HVAC fight)

Approved coordination drawings are a contract between the trades. When another trade installs somewhere other than the approved plans and Mack has to reroute, that cost is theirs. Winning it is all documentation:

1. When a deviation forces a reroute: **stop, document, notify.** Photos with a tape in frame, the approved drawing marked actual vs planned, written notice to the GC's PM the same day naming the trade. Then `change-order-management`; the notice clock is running.
2. **Never silently reroute.** A quiet fix costs the hours and teaches everyone Mack absorbs coordination failures.
3. Log every deviation per job (`trade | area | approved vs actual | hours impact | CO # | recovered $`). A pattern by one sub is leverage at the next coordination meeting.

## 3. Plan-review comments and contingencies (the AHJ)

A conditional approval lets rough-in go ahead while contingencies are worked out. The risk is letting a contingency sit. (Lesson: Belle Oaks, Nov 2026.)

1. **Log every comment and contingency** the day the review letter arrives: item, code section cited, owner (Mack, designer, architect, GC), date.
2. **Answer fast, in writing**: code references plus the approved drawings, through the AHJ's portal or by email with the GC copied. If we don't understand the comment, ask the AHJ in writing that week.
3. **No answer from the AHJ? Follow up in writing** and copy the GC. Keep every date. If the GC tells Mack to stop talking to the AHJ, get it in writing and note it on the job.
4. **Building-code items** (draftstopping, fire partitions, rated assemblies) belong to the architect and GC. Push them there in writing the same week.
5. **Anything the AHJ requires beyond NFPA 13 or the approved design is added scope.** Document it and route to `change-order-management`; decide with Rod whether it's worth fighting or just pricing.
6. A contingency isn't closed until the AHJ says so in writing. Track it until then.

## 4. Inspections

- **Before calling one:** foreman pre-walk against the Phase B flaw check (`Two-Phase Plan Review.md` section 4). No "let's see what the inspector says." Every plan-review contingency closed before the final is called. An inspection scheduled with an open ❌ item gets flagged to Rod and `pm-schedule-tracking`.
- **Failed inspection:** get the inspector's write-up in writing. Sort the cause: design (a question to the designer, privately), install (foreman and crew, fixed and re-called), or the AHJ asking for more than code or the approved design (added scope → `change-order-management`). Log the lesson (below).

## Feed the lessons log

Every failed inspection, design flaw that reached the field, trade deviation that cost hours, or AHJ quirk gets a new lesson file in `Lessons Learned/` in the Fire Division Library (Rod's Mack OneDrive, folder `Fire Division Library`), named `YYYY-MM-DD Job short topic.md`, plus one line at the top of `Lessons Learned/_Index.md`. About 1,000 characters with these lines: What happened · Why · Cost · Next time · Checklist (which checklist or skill should change, or "Pending"). Never rewrite an old lesson file; show Rod first. AHJ rulings also go in `Code Calls/AHJ Calls.md`. Never put a designer's name in an entry: say "designer" and keep the name in the job's own notes.

## Output per job check

File: `<Job> - Field Coordination Log.md` in the job working folder (one living file per job, newest entry at the top, dated).

```
JOB | date | who
COORDINATION: [areas, meeting dates, open clashes, owner]
TRADE DEVIATIONS: [trade | area | approved vs actual | hours | notice date | CO #]
AHJ CONTINGENCIES: [item | code section | owner | last action date | closed Y/N]
INSPECTIONS: [type | date | result | cause bucket if failed | re-call date]
LESSONS TO LOG: [drafts for Rod's OK]
```
