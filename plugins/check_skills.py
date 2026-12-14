#!/usr/bin/env python3
"""Mack skill size check. Run before every plugin zip build.

    python3 -I plugins/check_skills.py            # checks plugins/*/skills/*/SKILL.md
    python3 -I plugins/check_skills.py PATH ...   # or specific SKILL.md files / skill folders

Fails (exit 1) when any skill breaks a cap. House rule (Rod, Dec 14, 2026; Division Hub,
Maintenance): descriptions are triggers only, 700 characters max. Anthropic's hard caps are
1,024 characters for the description and 64 for the name; SKILL.md body under 500 lines is
Anthropic's guidance, held here as a hard stop.

Also checks each plugin's .claude-plugin/plugin.json (Rod, Dec 14, 2026): description 500
characters max (the install fails over 500; v1.0.11 hit it), and CHANGELOG.md next to it has a
line for the current version. Version notes go in CHANGELOG.md, never in the description.
"""
import json
import re
import sys
from pathlib import Path

DESC_HOUSE = 700
DESC_HARD = 1024
NAME_HARD = 64
BODY_LINES = 500
WARN_AT = 600  # heads-up: description is getting long
PLUGIN_DESC_HARD = 500  # plugin.json description; install fails over this

ROOT = Path(__file__).resolve().parent


def frontmatter(text):
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", text, re.S)
    if not m:
        return None, text
    fields = {}
    for line in m.group(1).splitlines():
        km = re.match(r"^([A-Za-z_-]+):\s*(.*)$", line)
        if km:
            val = km.group(2).strip()
            if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
                val = val[1:-1]
            fields[km.group(1)] = val
    return fields, m.group(2)


def check(path):
    text = path.read_text(encoding="utf-8")
    fields, body = frontmatter(text)
    skill = path.parent.name
    if fields is None:
        return skill, None, None, None, ["no YAML frontmatter"], []
    name = fields.get("name", "")
    desc = fields.get("description", "")
    body_lines = len(body.splitlines())
    errors, warns = [], []
    if not desc:
        errors.append("description is empty")
    if len(desc) > DESC_HARD:
        errors.append(f"description {len(desc)} chars > Anthropic hard cap {DESC_HARD}")
    elif len(desc) > DESC_HOUSE:
        errors.append(f"description {len(desc)} chars > house cap {DESC_HOUSE} (triggers only; move detail to the body)")
    elif len(desc) > WARN_AT:
        warns.append(f"description {len(desc)} chars, {DESC_HOUSE - len(desc)} left before the house cap")
    if len(name) > NAME_HARD:
        errors.append(f"name {len(name)} chars > {NAME_HARD}")
    if name and name != skill:
        warns.append(f"name '{name}' doesn't match folder '{skill}'")
    if body_lines > BODY_LINES:
        errors.append(f"body {body_lines} lines > {BODY_LINES} (split into reference files)")
    try:
        import yaml  # optional: catches an unquoted description with a colon that breaks the header
        raw = re.match(r"^---\s*\n(.*?)\n---", text, re.S).group(1)
        if not isinstance(yaml.safe_load(raw), dict):
            errors.append("frontmatter doesn't parse as a YAML mapping")
    except ImportError:
        pass
    except Exception as e:
        errors.append(f"frontmatter YAML error: {str(e).splitlines()[0]}")
    if re.search(r"<[A-Za-z/][^>]*>", desc):
        errors.append("description contains an XML/HTML tag")
    return skill, len(desc), body_lines, len(name), errors, warns


def check_plugins():
    """plugin.json description cap and a CHANGELOG.md line for the current version."""
    failed = 0
    for pj in sorted(ROOT.glob("*/.claude-plugin/plugin.json")):
        plugin = pj.parent.parent
        errors = []
        try:
            j = json.loads(pj.read_text(encoding="utf-8"))
        except Exception as e:
            errors.append(f"plugin.json doesn't parse: {e}")
            j = {}
        desc, ver = j.get("description", ""), j.get("version", "")
        if len(desc) > PLUGIN_DESC_HARD:
            errors.append(f"plugin description {len(desc)} chars > {PLUGIN_DESC_HARD} (install fails; version notes go in CHANGELOG.md)")
        cl = plugin / "CHANGELOG.md"
        if not cl.exists():
            errors.append("CHANGELOG.md missing")
        elif ver and not re.search(rf"^- v{re.escape(ver)}\b", cl.read_text(encoding="utf-8"), re.M):
            errors.append(f"CHANGELOG.md has no '- v{ver}' line")
        print(f"plugin {plugin.name} v{ver}: description {len(desc)} chars  {'FAIL' if errors else 'ok'}")
        for e in errors:
            print(f"    x {e}")
        failed += bool(errors)
    return failed


def targets(args):
    if not args:
        return sorted(ROOT.glob("*/skills/*/SKILL.md"))
    out = []
    for a in args:
        p = Path(a)
        out.append(p / "SKILL.md" if p.is_dir() else p)
    return out


def main(argv):
    pfailed = check_plugins() if len(argv) < 2 else 0
    files = targets(argv[1:])
    if not files:
        print("no SKILL.md files found")
        return 1
    failed = 0
    print(f"{'skill':34} {'desc':>5} {'body':>5}  result")
    for f in files:
        skill, dlen, blines, _, errors, warns = check(f)
        status = "FAIL" if errors else ("warn" if warns else "ok")
        print(f"{skill:34} {dlen if dlen is not None else '-':>5} {blines if blines is not None else '-':>5}  {status}")
        for e in errors:
            print(f"    x {e}")
        for w in warns:
            print(f"    ! {w}")
        failed += bool(errors)
    print(f"\n{len(files)} skills, {failed} failed (caps: description {DESC_HOUSE} house / {DESC_HARD} hard, body {BODY_LINES} lines)")
    return 1 if failed or pfailed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
