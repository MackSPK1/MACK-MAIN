# Plugins: source

`mack-fire-division/` holds the org plugin's files. **Base check before any publish:** the newest zip in the Fire Division Library's `Skills/` folder (`mack-fire-division v<x.y.z>.zip`) is the current version. Since Dec 14, 2026 that folder also holds a readable `<skill-name>.md` copy of each SKILL.md plus `_README.md`; refresh the zip and every copy with each release, and move the old zip to `_Old (safe to delete)/`. Rebase onto it first; never publish over a newer version built in another chat.

- v1.0.5: committed as published (Dec 12).
- v1.0.6 (Dec 12 evening, another chat: GC schedule revision diff moved to `pm-schedule-tracking`; worked hours point to Ground Truth): committed as received from Rod, Dec 13.
- v1.0.7 (Dec 13): `mack-two-phase-plan-review` gets the plan scan step (scale check gates the markup, narrative on the cover, Phase B pipe scan) and bundled Sheet Scan in `scripts/sheetscan/`. Zip built from this folder; Rod installs it.
- v1.0.8 (Dec 14): `mack-two-phase-plan-review` description cut to triggers only (960 to 679 characters; MTO added; Phase B is the first stop for design and shop drawings). `pm-design-review` split (Rod, Dec 14): its drawing checks (basis, flaw checklist, routing on paper) moved into Phase B (`Two-Phase Plan Review.md` section 4); the field half is renamed `pm-field-coordination` (coordination meetings, trade deviations, AHJ contingencies, inspections). Blind trigger tests: 18/18 routed right, 4 leans from neighbor descriptions.

- v1.0.9 (Dec 14): `change-order-management` description gets a not-for line (comes last: Phase B checks a new design, `pm-field-coordination` does the field paperwork) and keeps inspector/AHJ demands beyond code or the approved design as COs (Rod). Blind trigger test: 12/12 routed as intended, 3 leans.

## Size check: run before every zip build

`python3 -I plugins/check_skills.py` fails the build if any description is over 700 characters (house cap; Anthropic's hard cap is 1,024) or any SKILL.md body is over 500 lines. Descriptions are triggers only: what it does, when to use it, what it's not for. Rule: Division Hub, Maintenance (Rod, Dec 14, 2026).
