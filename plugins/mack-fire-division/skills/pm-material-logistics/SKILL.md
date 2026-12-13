---
name: "pm-material-logistics"
description: "Manage material ordering, fabrication timing, deliveries, and shipment/packing-ticket tracking for fire sprinkler jobs. Use whenever Rod discusses ordering material, fab, lead times, a delivery, a packing slip or shipping ticket, shortages, damaged goods, or staging material on site."
---

# Material Orders & Shipment Tracking

Material problems show up as manpower problems: a crew standing around waiting on pipe is the most expensive way to buy pipe. Order off the look-ahead, verify every delivery on the dock, and keep a paper trail that survives a dispute.

## Current process (layer onto it, don't replace it)
Ordering today: the foreman emails needs + delivery date to the relevant parties. Keep the habit — it works and the field owns it. Add two cheap upgrades: (1) a standard subject line (`JOB — need by DATE`) so orders are searchable, and (2) the PM cc'd on every order email, which IS the PO log feed — the log below gets built from those emails weekly, no new software required.

## Ordering rhythm

- Michelle handles purchasing and submittals. Every order and every lead-time change goes through her.
- Order from the **three-week look-ahead** (`pm-schedule-tracking`), not from panic. Each week: what areas open in 3 weeks → what fab/material must land in 2 → what must be ordered NOW given lead times.
- **Lead-time table** — keep it in `Ground Truth.md` (Shop facts) and update with every order (these are placeholders until real data accumulates [VERIFY WITH ERIC/GREG]): fab pipe [1–3 wks], standard heads/fittings [days–1 wk], valves/specialties [1–3 wks], dry valves/compressors [2–4 wks], fire pumps and specialty/ESFR heads [LONG — order at submittal approval, not at need].
- **Order against the estimate.** Every PO logs: `job | PO# | supplier | items | $ | est line it draws against | promised date`. Running PO total vs. estimated material $ per job = the early-warning material overrun signal (don't wait for stale accounting).
- Small work: Eric owns ≤20-head ordering — don't duplicate him; do adopt his supplier knowledge into the lead-time table.

## Delivery & ticket discipline (train every foreman on this)

1. **Count and inspect ON THE DOCK, before signing.** The signed ticket is the legal record.
2. Shortages/damage get written **on the ticket itself** before signature, photo taken, sent to the PM same day. A clean signature on a short delivery converts the supplier's problem into Mack's.
3. Every ticket reconciles against its PO within the week: `ticket # | PO # | match? | discrepancy | resolution | resolved date`. Open discrepancies >7 days get chased.
4. Fab deliveries: spot-check cut lengths/labels against the fab list before the truck leaves — wrong fab discovered at install is double freight plus crew downtime.

## Staging & site reality

- Confirm with the GC's super where material lives and how it's secured — theft and "another trade borrowed it" are real line items. Photo-document large deliveries in place.
- Heads stay boxed until install (dropped/painted heads fail inspection); gasketed/grooved components stay clean and capped.
- Weather exposure on site >2–3 weeks = ask whether the delivery should have waited (feeds back into ordering rhythm).

## Feedback loops

- Chronic supplier misses → GC-book-style supplier notes (who to call, who to drop) as a lesson file in `Lessons Learned/` plus its `_Index.md` line, tagged supplier; show Rod first.
- Material overrun vs. estimate at job end → `bid-postmortem` closeout loop.