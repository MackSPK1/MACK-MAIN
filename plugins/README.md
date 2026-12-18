# Plugins: source

`mack-fire-division/` holds the org plugin's files. **Base check before any publish:** the newest zip in the Fire Division Library's `Skills/` folder (`mack-fire-division v<x.y.z>.zip`) is the current version. Since Dec 14, 2026 that folder also holds a readable `<skill-name>.md` copy of each SKILL.md plus `_README.md`; refresh the zip and every copy with each release, and move the old zip to `_Old (safe to delete)/`. Rebase onto it first; never publish over a newer version built in another chat.

- v1.0.5: committed as published (Dec 12).
- v1.0.6 (Dec 12 evening, another chat: GC schedule revision diff moved to `pm-schedule-tracking`; worked hours point to Ground Truth): committed as received from Rod, Dec 13.
- v1.0.7 (Dec 13): `mack-two-phase-plan-review` gets the plan scan step (scale check gates the markup, narrative on the cover, Phase B pipe scan) and bundled Sheet Scan in `scripts/sheetscan/`. Zip built from this folder; Rod installs it.
- v1.0.8 (Dec 14, this chat): `mack-two-phase-plan-review` description cut to triggers only (960 to 679 characters; MTO added; Phase B is the first stop for design and shop drawings). `pm-design-review` split (Rod, Dec 14): its drawing checks (basis, flaw checklist, routing on paper) moved into Phase B (`Two-Phase Plan Review.md` section 4); the field half is renamed `pm-field-coordination` (coordination meetings, trade deviations, AHJ contingencies, inspections). Blind trigger tests: 18/18 routed right, 4 leans from neighbor descriptions.
- v1.0.8 (Dec 14, another chat in parallel; same number): Sheet Scan reads real Revit sheets (speckle hatch, text masks, half ticks, ceiling tags), ACT grid as a scale witness, touching views split. Bundle refreshed.
- v1.0.9 (Dec 14): `change-order-management` description gets a not-for line (comes last: Phase B checks a new design, `pm-field-coordination` does the field paperwork) and keeps inspector/AHJ demands beyond code or the approved design as COs (Rod). Blind trigger test: 12/12 routed as intended, 3 leans.
- v1.0.10 (Dec 14): one release that carries both v1.0.8 lines and v1.0.9 (Rod used the number 9 for an upload from another chat, so this one is 10). Team zip built with `build_zips.sh`; the team gets the `- Team.zip`, never the full pack.

- v1.0.11 (Dec 14): Phase A extras scanner (`phasea.py`) bundled in `mack-two-phase-plan-review` with one line in the skill telling it to run it; `bundle.sh` now copies the `phasea.py` entry too. Exterior soffit and canopy rule in it: covered only where they extend out more than 4 ft (Rod, Dec 14).

- v1.0.11 republished (Dec 14): the plugin description had grown to 920 characters with the version history and the install refused it (500 max). Description cut to 309; history moved to `mack-fire-division/CHANGELOG.md`; `check_skills.py` now fails a plugin description over 500 or a version with no CHANGELOG line; `build_zips.sh` runs the check first and ships CHANGELOG.md in both zips. Skills unchanged.
- v1.0.12 (Dec 14, published to the Library the same morning): `mack-two-phase-plan-review` 678 to 565 characters and `pm-field-coordination` 660 to 555, headroom under the 700 cap.
- v1.0.13 (Dec 18, first release from a cloud session): blind-bid calibration rules in `bid-pricing-margin`, `bid-review-qa` and `bid-postmortem`: every extra Quoted = Y or the bid stays NOT READY; deal terms (FBE/CSB participation, BABA, flange-based scope) are adjusters; heads run 0 to +10% heavy and the price carries no negotiation pad; big box splits ESFR/storage (laid out) from plain uprights ($/sf); closeouts read Greg's SOV and price in today's labor dollars; blind-bid score goes to `Claude Scorecard.md`. Workbook copies from the cloud are made by editing the real file and uploaded beside the master (Rod, Dec 18).

## Release notes (Rod, Dec 14, 2026)

Version notes go in `mack-fire-division/CHANGELOG.md`, one line per release at the bottom of its list, never in the plugin.json description (500 characters max or the install fails). The full rule is at the top of the CHANGELOG.

## Size check: run before every zip build

`python3 -I plugins/check_skills.py` fails the build if any description is over 700 characters (house cap; Anthropic's hard cap is 1,024), any SKILL.md body is over 500 lines, the plugin description is over 500 characters, or CHANGELOG.md has no line for the current version. `build_zips.sh` runs it first. Descriptions are triggers only: what it does, when to use it, what it's not for. Rule: Division Hub, Maintenance (Rod, Dec 14, 2026).

## Building the zips

`plugins/build_zips.sh [OUT_DIR]` builds both from this folder into `plugins/dist/` (gitignored):

- `mack-fire-division v<ver>.zip`: Rod's full pack.
- `mack-fire-division v<ver> - Team.zip`: same, minus Rod's personal skills: `division-transition`, `mack-drafting-rods-emails`, `greg-knowledge-capture`. The few lines in other skills that point at them are re-pointed to Rod. The build fails if any mention is left.

The list lives in `TEAM_DROP` at the top of the script.
