"""Quantities the drawing already states: schedule tables and quantity notes. Reported next to our counts,
never in place of them."""
import re

HEADING_RE = re.compile(r"\b(SCHEDULE|LEGEND|LIST|BILL OF MATERIALS?|QUANTIT(Y|IES)|FITTINGS?|CUT LIST|SUMMARY)\b", re.I)
QTY_PATTERNS = [
    (re.compile(r"^\((\d{1,4})\)\s*(.+)$"), "paren"),                       # (24) PENDENT HEADS
    (re.compile(r"\bQTY\.?\s*[:=]?\s*(\d{1,5})\b", re.I), "qty"),           # QTY: 12
    (re.compile(r"\bTOTAL\b[^:=\d]{0,40}[:=]?\s*(\d{1,5})\b", re.I), "total"),  # TOTAL HEADS: 245
    (re.compile(r"\b(\d{1,5})\s*(EA|EACH|HEADS?|SPRINKLERS?|PCS)\b"
                r"(?!\s+(PLAN|LAYOUT|SYSTEM|DETAIL|RISER|NOTES?|SCHEDULE|LEGEND|AREA|ZONE))", re.I), "each"),  # 12 EA
]


def stated_quantities(sheet, sc):
    out = []
    titles = {v["title"] for v in sc["views"] if v["title"]}
    for t in sheet["texts"]:
        s = t["text"].strip()
        if s in titles:
            continue
        for rx, kind in QTY_PATTERNS:
            m = rx.search(s)
            if m:
                x0, y0, x1, y1 = t["bbox"]
                out.append({"text": s, "qty": int(m.group(1)), "pattern": kind, "bbox": t["bbox"],
                            "view": sc["view_at"]((x0 + x1) / 2, (y0 + y1) / 2),
                            "source": "drawing note (not our count)"})
                break
    return out


def _cluster(vals, tol=1.5):
    out = []
    for v in sorted(vals):
        if out and v - out[-1][-1] <= tol:
            out[-1].append(v)
        else:
            out.append([v])
    return [sum(c) / len(c) for c in out]


def grid_table(sheet, box):
    """Read a ruled schedule: horizontal and vertical lines make the cells, text drops into them."""
    x0, y0, x1, y1 = box
    hs, vs = [], []
    for a, b, c, d, _ in sheet["segs"]:
        if not (x0 <= min(a, c) and max(a, c) <= x1 and y0 <= min(b, d) and max(b, d) <= y1):
            continue
        if abs(b - d) < 0.5 and abs(c - a) >= 12:
            hs.append((min(a, c), max(a, c), (b + d) / 2))
        elif abs(a - c) < 0.5 and abs(d - b) >= 6:
            vs.append((min(b, d), max(b, d), (a + c) / 2))
    if len(hs) < 3 or len(vs) < 2:
        return None
    ys = _cluster([h[2] for h in hs])
    xs = _cluster([v[2] for v in vs])
    if len(ys) < 3 or len(xs) < 2:
        return None
    rows = []
    for r0, r1 in zip(ys, ys[1:]):
        row = []
        for c0, c1 in zip(xs, xs[1:]):
            words = [t for t in sheet["texts"]
                     if c0 <= (t["bbox"][0] + t["bbox"][2]) / 2 <= c1 and r0 <= (t["bbox"][1] + t["bbox"][3]) / 2 <= r1]
            words.sort(key=lambda t: (round(t["bbox"][1]), t["bbox"][0]))
            row.append(" ".join(t["text"] for t in words).strip())
        rows.append(row)
    rows = [r for r in rows if any(r)]
    keep = [j for j in range(len(xs) - 1) if any(r[j] for r in rows)]
    rows = [[r[j] for j in keep] for r in rows]
    if len(rows) < 2 or not keep:
        return None
    return {"bbox": [round(xs[0], 1), round(ys[0], 1), round(xs[-1], 1), round(ys[-1], 1)], "rows": rows}


def tables(page, sheet, sc, max_tables=20):
    """Ruled tables in the area under each heading like 'HEAD SCHEDULE' or 'FITTING LIST'."""
    found = []
    done_areas = set()
    for t in sheet["texts"]:
        if not HEADING_RE.search(t["text"]):
            continue
        x0, y0, x1, y1 = t["bbox"]
        a = sc["area_at"]((x0 + x1) / 2, (y0 + y1) / 2)
        if a is None or a in done_areas:
            continue
        done_areas.add(a)
        ab = sc["areas"][a]["bbox"]
        g = grid_table(sheet, (ab[0] - 5, ab[1] - 5, ab[2] + 5, ab[3] + 5))
        if g:
            found.append(dict(g, title=t["text"], source="drawing schedule (not our count)"))
            if len(found) >= max_tables:
                break
    return found
