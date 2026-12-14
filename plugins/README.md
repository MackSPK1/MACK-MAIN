# Plugins: source

`mack-fire-division/` holds the org plugin's files. **Base check before any publish:** the newest zip in the Fire Division Library (`mack-fire-division v<x.y.z>.zip` / `- Team.zip`) is the current version. Rebase onto it first; never publish over a newer version built in another chat.

- v1.0.5: committed as published (Dec 12).
- v1.0.6 (Dec 12 evening, another chat: GC schedule revision diff moved to `pm-schedule-tracking`; worked hours point to Ground Truth): committed as received from Rod, Dec 13.
- v1.0.7 (Dec 13): `mack-two-phase-plan-review` gets the plan scan step (scale check gates the markup, narrative on the cover, Phase B pipe scan) and bundled Sheet Scan in `scripts/sheetscan/`. Zip built from this folder; Rod installs it.
- v1.0.8 (Dec 14): `mack-two-phase-plan-review` description cut to triggers only (960 to 679 characters; MTO added; Phase B is the first stop for design and shop drawings). `pm-design-review` description no longer triggers on shop drawings arriving, and its design-vs-bid threshold now matches the 10% stop-fab rule (Playbook audit log, Nov 9, 2026).

## Size check: run before every zip build

`python3 -I plugins/check_skills.py` fails the build if any description is over 700 characters (house cap; Anthropic's hard cap is 1,024) or any SKILL.md body is over 500 lines. Descriptions are triggers only: what it does, when to use it, what it's not for. Rule: Division Hub, Maintenance (Rod, Dec 14, 2026).
