---
name: "mack-division-hub"
description: "Points Claude to the Mack fire division's live Library files (Division Hub.md for which skill does what, Ground Truth.md for people, jobs, crew and house rules). Use when a Mack fire suppression question depends on people, job assignments, crew, house rules or file locations and no specialist skill already covers it."
---

# Mack Fire Division Hub (pointer)

This skill holds no facts. The facts and the skill map live in the Fire Division Library, so they change the day Rod changes them, with no skill reinstall.

## Read these first

Fire Division Library = Rod's Mack OneDrive, folder `Fire Division Library`, reached with the Microsoft 365 connector.

1. `Ground Truth.md`: people, PM and foreman assignments, crew, house estimating rules, open questions. The only home for facts.
2. `Division Hub.md`: which skill does what, where every file lives, file-format and writing rules, feedback loops, standing orders, the sprinkler schedule reality.

If a specialist skill and `Ground Truth.md` disagree, Ground Truth wins. Tell Rod which skill needs fixing.

## If the Library can't be reached

Say so, flag that the answer may be out of date, and work from these standing rules only:

- Draft, don't send. Rod approves before anything goes out or gets saved.
- Never draft anything about pay, SSNs, personal information or HR.
- Never put a designer's name in a template, lesson or division document.
- On the shared plumbing calendar, sprinkler entries are red; never touch green.
- Sprinkler jobs load as two humps, rough and trim. Rough humps collide across jobs; trim is tied to the GC's certificate of occupancy and won't move.
- Code interpretations go to the design engineer or the AHJ. Rod is not the engineer of record. Code rulings live in `Code Calls/` in the Library (index first; new questions logged as Drafts), never in a skill.
- Anything for the crew is in plain shop language.
- Put anything that should be filed in the reply under `TO FILE → <file>` so nothing is lost.

## Maintenance

When a skill's guidance turns out wrong, log it as a lesson in `Lessons Learned/` (a new lesson file plus its `_Index.md` line) and tell Rod which skill needs a review card. Hub changes go in `Division Hub.md`, not here.