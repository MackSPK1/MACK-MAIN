# Mack Fire Division plugin: Changelog

## Release notes rule (Rod, Dec 14, 2026)

- Version notes go here, never in the plugin.json description. The description stays a short what-it-covers line under 500 characters (the install fails over 500) and ends with "Version history in CHANGELOG.md."
- Every release bumps the version in plugin.json and adds one line at the bottom of the list: `- vX.Y.Z Mon D, YYYY: what changed.`
- Name the skills touched. Plain words, one line, about 200 characters max; past that, split it or say less.
- Say when a skill is added, removed or renamed, and where its work went.
- Before packaging: description under 500, each skill description under 1,024, and every SKILL.md name matches its folder.

## Releases

- Exported Dec 4, 2026.
- v1.0.5 Dec 12, 2026.
- v1.0.6 Dec 12, 2026 (schedule diff owned by pm-schedule-tracking).
- v1.0.7 Dec 13, 2026 (plan scan and scale check first in Phase A, Sheet Scan bundled in mack-two-phase-plan-review).
- v1.0.8 Dec 14, 2026, two parallel chats (takeoff description triggers only; pm-design-review split into Phase B and pm-field-coordination / Sheet Scan reads real Revit sheets, ACT grid scale witness, touching views split).
- v1.0.9 Dec 14, 2026 (change-order-management comes last).
- v1.0.10 Dec 14, 2026 (both v1.0.8 lines and v1.0.9 in one release).
- v1.0.11 Dec 14, 2026 (Phase A extras scanner bundled: fire backflow, stairs and standpipes, riser, incoming main, freeze / dry areas).
- v1.0.12 Dec 14, 2026: descriptions trimmed for headroom under the 700 cap: mack-two-phase-plan-review 678 to 565, pm-field-coordination 660 to 555. Same triggers; detail stays in the bodies. Published to the Library Dec 14.
- v1.0.13 Dec 18, 2026: bid-pricing-margin, bid-review-qa, bid-postmortem: extras quoted (Quoted Y/N), deal terms as adjusters, heads heavy with no price pad, big-box split, blind-bid score. Built in a cloud session.
