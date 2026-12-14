"""Wall heights: the WALL HEIGHTS legend and the wall tags on the floor plan.

A wall tag like 12D = wall type 12, height D. With the legend (A = 8'-0" A.F.F., D = DECK ABOVE) that says
whether a wall runs to the ceiling or deck (full height: separates heads for the 6 ft rule) or stops short
(half wall, pony wall, counter-height: the two sides are one space for the 6 ft rule).

Also pulls the plain-language wall notes that settle it for a whole job, e.g. "gypsum board on apartment
interior walls shall extend to ceiling height".
"""
import re

LETTER_RE = re.compile(r"^[A-H]$")
TAG_RE = re.compile(r"^(\d{1,2})([A-H])$")
HEIGHT_RE = re.compile(r"(\d{1,2})'\s*-?\s*(\d{1,2})\"?")
NOTE_RE = re.compile(r"(EXTEND (UP )?TO (THE )?(CEILING|DECK|STRUCTURE|UNDERSIDE)|FULL[- ]HEIGHT|HALF[- ]WALL|"
                     r"PONY WALL|PARTIAL[- ]HEIGHT|TO DECK|ABOVE CEILING)", re.I)


def _lines(page):
    out = []
    for b in page.get_text("dict")["blocks"]:
        if b.get("type") != 0:
            continue
        for ln in b["lines"]:
            t = "".join(s["text"] for s in ln["spans"]).strip()
            if t:
                out.append((t, ln["bbox"]))
    return out


def _ft(txt):
    m = HEIGHT_RE.search(txt)
    return int(m.group(1)) + int(m.group(2)) / 12 if m else None


def wall_heights(page, ceilings_ft=None):
    """ceilings_ft: the ceiling heights read off the RCP. A wall at or above the highest one reaches the ceiling
    (full height); below the lowest one it's a half wall; in between depends on the room (None = check)."""
    lines = _lines(page)
    legend = {}
    heads = [b for t, b in lines if t.upper().startswith("WALL HEIGHTS")]
    for hb in heads:
        x0, y0, x1, y1 = hb
        rows = [(t, b) for t, b in lines if b[1] > y1 - 1 and b[1] < y1 + 120 and b[0] > x0 - 160 and b[2] < x1 + 200]
        for t, b in rows:
            if not LETTER_RE.match(t):
                continue
            cy = (b[1] + b[3]) / 2
            right = sorted([(bb[0], tt) for tt, bb in rows if abs((bb[1] + bb[3]) / 2 - cy) < 3 and bb[0] > b[2]
                            and tt not in ("=",) and not LETTER_RE.match(tt)])
            # the value is the first text right of the letter, before the next letter column
            nxt = [bb[0] for tt, bb in rows if LETTER_RE.match(tt) and abs((bb[1] + bb[3]) / 2 - cy) < 3 and bb[0] > b[2]]
            lim = min(nxt) if nxt else 1e9
            vals = [tt for xx, tt in right if xx < lim]
            legend[t] = " ".join(vals).strip()
    hs = sorted(h for h in (ceilings_ft or []) if h)
    tags = []
    for t, b in lines:
        m = TAG_RE.match(t)
        if not m or m.group(2) not in legend:
            continue
        val = legend[m.group(2)]
        up = val.upper()
        if not val:
            full = None
        elif "DECK" in up or "STRUCT" in up or "ABOVE CEIL" in up or "CEILING" in up:
            full = True
        else:
            f = _ft(val)
            if f is None or not hs:
                full = None
            elif f >= hs[-1] - 0.01:
                full = True
            elif f < hs[0] - 0.01:
                full = False
            else:
                full = None
        tags.append({"text": t, "type": int(m.group(1)), "height": val or "(blank in legend)", "full_height": full,
                     "at": [round((b[0] + b[2])), round((b[1] + b[3]))]})
    notes = [t for t, b in lines if NOTE_RE.search(t)]
    return {"legend": legend, "tags": tags, "notes": notes[:12]}
