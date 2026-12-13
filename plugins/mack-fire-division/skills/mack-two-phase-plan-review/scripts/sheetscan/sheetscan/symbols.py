"""Symbol families: small drawn shapes that repeat (heads, lights, diffusers, tags). Counted per view,
with instances inside a legend or schedule area set aside so the legend sample isn't counted as a real one."""
import math
import re
from collections import Counter

LEGEND_RE = re.compile(r"\b(LEGEND|SCHEDULE|SYMBOLS?|ABBREVIATIONS)\b", re.I)


def _shape(kinds, w, h):
    if kinds and set(kinds) == {"c"} and abs(w - h) <= max(0.5, 0.05 * max(w, h)):
        return "circle"
    if kinds == "r":
        return "rect"
    if kinds == "ll":
        return "x" if w > 0 and h > 0 else "lines"
    return "path"


def families(sheet, sc, min_count=3, max_size=72.0, min_size=1.5):
    """sc = scale.analyze() result. Returns list of families, most common first."""
    groups = {}
    for p in sheet["paths"]:
        x0, y0, x1, y1 = p["rect"]
        w, h = x1 - x0, y1 - y0
        big, small = max(w, h), min(w, h)
        if big > max_size or big < min_size:
            continue
        sig = (p["kinds"][:40], round(small * 2) / 2, round(big * 2) / 2, p["fill"] is not None, p["layer"])
        groups.setdefault(sig, []).append(((x0 + x1) / 2, (y0 + y1) / 2, p["id"], w >= h))

    fams = []
    for sig, inst in groups.items():
        # drop exact duplicates (CAD double draws)
        ded = []
        for x, y, pid, horiz in inst:
            if not any(abs(x - a) < 0.75 and abs(y - b) < 0.75 for a, b, _, _ in ded[-50:]):
                ded.append((x, y, pid, horiz))
        if len(ded) >= min_count:
            fams.append({"sig": sig, "inst": ded})

    # merge families that are parts of one symbol (circle + crosshair, box + X)
    parent = list(range(len(fams)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    cells = {}
    for fi, f in enumerate(fams):
        for x, y, _, _ in f["inst"]:
            cells.setdefault((round(x / 2), round(y / 2)), set()).add(fi)
    for i, f in enumerate(fams):
        hits = Counter()
        for x, y, _, _ in f["inst"]:
            near = set()
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    near |= cells.get((round(x / 2) + dx, round(y / 2) + dy), set())
            for j in near:
                if j != i:
                    hits[j] += 1
        for j, c in hits.items():
            n_i, n_j = len(f["inst"]), len(fams[j]["inst"])
            if c >= 0.9 * min(n_i, n_j) and min(n_i, n_j) >= 0.8 * max(n_i, n_j):
                parent[find(i)] = find(j)
    merged = {}
    for i in range(len(fams)):
        merged.setdefault(find(i), []).append(fams[i])

    # legend / schedule areas
    legend_areas = set()
    for t in sheet["texts"]:
        if LEGEND_RE.search(t["text"]):
            x0, y0, x1, y1 = t["bbox"]
            a = sc["area_at"]((x0 + x1) / 2, (y0 + y1) / 2)
            if a is not None:
                legend_areas.add(a)

    views = {v["id"]: v for v in sc["views"]}
    out = []
    for parts in merged.values():
        if len(parts) == 1 and parts[0]["sig"][0] == "l":
            continue  # lone short lines repeat everywhere (dimension ticks, extension lines): not symbols
        main = max(parts, key=lambda f: (len(f["inst"]), f["sig"][2]))
        pids = [pid for f in parts for _, _, pid, _ in f["inst"]]
        sig = main["sig"]
        kinds, small, big, filled, layer = sig
        locs, legend_n = [], 0
        by_view = Counter()
        for x, y, pid, horiz in main["inst"]:
            a = sc["area_at"](x, y)
            if a in legend_areas:
                legend_n += 1
                continue
            vid = sc["view_at"](x, y)
            by_view[vid] += 1
            locs.append([round(x, 1), round(y, 1), vid])
        if not locs:
            continue
        p0 = sheet["paths"][main["inst"][0][2]]
        w0, h0 = p0["rect"][2] - p0["rect"][0], p0["rect"][3] - p0["rect"][1]
        vmain = by_view.most_common(1)[0][0]
        fac = views[vmain]["check"]["use_factor"] if vmain is not None and vmain in views else None
        out.append({
            "shape": _shape(kinds, w0, h0) if len(parts) == 1 else _shape(kinds, w0, h0) + "+" + str(len(parts) - 1),
            "size_pts": [small, big],
            "size_real_in": [round(small / 72 * fac, 1), round(big / 72 * fac, 1)] if fac else None,
            "filled": filled, "layer": layer, "color": p0["color"], "stroke": p0["width"],
            "parts": len(parts),
            "count": len(locs),
            "count_by_view": {str(k): v for k, v in by_view.items()},
            "legend_samples_excluded": legend_n,
            "locations": locs,
            "_pids": pids,
        })
    out.sort(key=lambda f: -f["count"])
    for i, f in enumerate(out):
        f["id"] = f"S{i + 1}"
    return out


TAG_RE = re.compile(r"^[A-Z0-9][A-Z0-9\-./]{0,7}$")


def tag_counts(sheet, sc, top=60):
    """Short text tokens (room numbers, head-type tags, keynotes) with counts and where they are."""
    c = Counter()
    where = {}
    for t in sheet["texts"]:
        s = t["text"].strip()
        if not TAG_RE.match(s) or s.isdigit() and len(s) > 4:
            continue
        if sc["title_block"] and sc["title_block"][0] <= t["bbox"][0] <= sc["title_block"][2] and \
                sc["title_block"][1] <= t["bbox"][1] <= sc["title_block"][3]:
            continue
        c[s] += 1
        x0, y0, x1, y1 = t["bbox"]
        where.setdefault(s, []).append([round((x0 + x1) / 2, 1), round((y0 + y1) / 2, 1),
                                        sc["view_at"]((x0 + x1) / 2, (y0 + y1) / 2)])
    return [{"tag": k, "count": n, "locations": where[k]} for k, n in c.most_common(top)]
