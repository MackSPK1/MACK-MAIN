# Plugins: source

`mack-fire-division/` holds the org plugin's files. **Base check before any publish:** the newest zip in the Fire Division Library (`mack-fire-division v<x.y.z>.zip` / `- Team.zip`) is the current version. Rebase onto it first; never publish over a newer version built in another chat.

- v1.0.5: committed as published (Dec 12).
- v1.0.6 (Dec 12 evening, another chat: GC schedule revision diff moved to `pm-schedule-tracking`; worked hours point to Ground Truth): committed as received from Rod, Dec 13.
- v1.0.7 (Dec 13): `mack-two-phase-plan-review` gets the plan scan step (scale check gates the markup, narrative on the cover, Phase B pipe scan) and bundled Sheet Scan in `scripts/sheetscan/`. Zip built from this folder; Rod installs it.
- v1.0.8 (Dec 14): Sheet Scan reads real Revit sheets (speckle hatch, text masks, half ticks, ceiling tags), ACT grid as a scale witness, touching views split. Bundle refreshed.

## Building the zips

`plugins/build_zips.sh [OUT_DIR]` builds both from this folder into `plugins/dist/` (gitignored):

- `mack-fire-division v<ver>.zip`: Rod's full pack.
- `mack-fire-division v<ver> - Team.zip`: same, minus Rod's personal skills: `division-transition`, `mack-drafting-rods-emails`, `greg-knowledge-capture`. The few lines in other skills that point at them are re-pointed to Rod. The build fails if any mention is left.

The list lives in `TEAM_DROP` at the top of the script.
