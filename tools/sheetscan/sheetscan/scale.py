"""Views, scale notes and the scale check.

A sheet can carry several views at different scales (1/8" overall, 1/4" enlarged unit, NTS detail). We:
 1. split the sheet into view areas by white space (occupancy grid, dilated, connected parts),
 2. tie each scale note to the view area it sits in or under,
 3. check every view's declared scale against its own dimension strings: measure the dimension line on the
    sheet, divide the written dimension by it, compare.

The check is the point. A wrong scale throws off head spacing at bid (coverage squares) and pipe footage
after award, and nothing else on the sheet will tell you.
"""
import math
import re
import statistics
import numpy as np

from .units import parse_scale, parse_dim, factor_label, nearest_standard
from .vector import Grid

CELL = 9.0          # occupancy cell, points (1/8 in.)
DILATE = 3          # cells; views closer than ~3/8 in. merge
AGREE = 0.02        # 2 % = agrees
PAR_SIN = math.sin(math.radians(2.0))


# ---------------------------------------------------------------- title block and view areas

def find_title_block(sheet):
    """Return bbox of the title block strip (right side or bottom) or None."""
    W, H = sheet["width"], sheet["height"]
    best = None
    for x0, y0, x1, y1, _ in sheet["segs"]:
        if abs(x0 - x1) < 0.5 and abs(y1 - y0) > 0.6 * H and x0 > 0.70 * W:
            if best is None or x0 < best[0]:
                best = (x0, 0, W, H)
    if best:
        return list(best)
    for x0, y0, x1, y1, _ in sheet["segs"]:
        if abs(y0 - y1) < 0.5 and abs(x1 - x0) > 0.6 * W and y0 > 0.80 * H:
            if best is None or y0 < best[1]:
                best = (0, y0, W, H)
    return list(best) if best else None


def _in_box(x, y, b):
    return b is not None and b[0] <= x <= b[2] and b[1] <= y <= b[3]


def view_areas(sheet, tb):
    W, H = sheet["width"], sheet["height"]
    nx, ny = int(W // CELL) + 1, int(H // CELL) + 1
    occ = np.zeros((ny, nx), dtype=bool)
    segs = sheet["segs"]
    if segs:
        a = np.array([s[:4] for s in segs], dtype=float)
        L = np.hypot(a[:, 2] - a[:, 0], a[:, 3] - a[:, 1])
        # sheet border and full-height title block lines would tie every view together
        keep = (np.abs(a[:, 2] - a[:, 0]) < 0.8 * W) & (np.abs(a[:, 3] - a[:, 1]) < 0.8 * H)
        mid_x, mid_y = (a[:, 0] + a[:, 2]) / 2, (a[:, 1] + a[:, 3]) / 2
        if tb is not None:
            keep &= ~((mid_x >= tb[0]) & (mid_x <= tb[2]) & (mid_y >= tb[1]) & (mid_y <= tb[3]))
        a, L = a[keep], L[keep]
        n = np.maximum(1, np.ceil(L / (CELL / 2))).astype(int)
        idx = np.repeat(np.arange(len(a)), n + 1)
        t = np.concatenate([np.linspace(0, 1, k + 1) for k in n]) if len(n) else np.array([])
        if len(idx):
            xs = a[idx, 0] + (a[idx, 2] - a[idx, 0]) * t
            ys = a[idx, 1] + (a[idx, 3] - a[idx, 1]) * t
            cx = np.clip((xs // CELL).astype(int), 0, nx - 1)
            cy = np.clip((ys // CELL).astype(int), 0, ny - 1)
            occ[cy, cx] = True
    occ_seg = occ.copy()
    for tx in sheet["texts"]:
        x0, y0, x1, y1 = tx["bbox"]
        if tb is not None and _in_box((x0 + x1) / 2, (y0 + y1) / 2, tb):
            continue
        occ[int(y0 // CELL):int(y1 // CELL) + 1, int(x0 // CELL):int(x1 // CELL) + 1] = True

    dil = occ.copy()
    for _ in range(DILATE):
        d2 = dil.copy()
        d2[1:, :] |= dil[:-1, :]
        d2[:-1, :] |= dil[1:, :]
        d2[:, 1:] |= dil[:, :-1]
        d2[:, :-1] |= dil[:, 1:]
        dil = d2

    labels = np.full(dil.shape, -1, dtype=int)
    areas = []
    for j, i in zip(*np.nonzero(dil)):
        if labels[j, i] != -1:
            continue
        lab = len(areas)
        stack = [(j, i)]
        labels[j, i] = lab
        cells = []
        while stack:
            cj, ci = stack.pop()
            cells.append((cj, ci))
            for dj, di in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nj, ni = cj + dj, ci + di
                if 0 <= nj < ny and 0 <= ni < nx and dil[nj, ni] and labels[nj, ni] == -1:
                    labels[nj, ni] = lab
                    stack.append((nj, ni))
        oc = [(cj, ci) for cj, ci in cells if occ[cj, ci]]
        if not oc:
            oc = cells
        js = [c[0] for c in oc]
        is_ = [c[1] for c in oc]
        areas.append({"id": lab, "bbox": [min(is_) * CELL, min(js) * CELL, (max(is_) + 1) * CELL, (max(js) + 1) * CELL],
                      "cells": len(oc), "seg_cells": int(sum(1 for cj, ci in oc if occ_seg[cj, ci]))})
    return areas, labels


# ---------------------------------------------------------------- scale notes

def scale_notes(sheet):
    texts = sheet["texts"]
    out = []
    for i, t in enumerate(texts):
        s = parse_scale(t["text"])
        if s is None and t["text"].strip().upper().rstrip(":") == "SCALE":
            # value may be the next text to the right or just below
            x0, y0, x1, y1 = t["bbox"]
            near = sorted((u for u in texts if u is not t and u["bbox"][0] >= x0 - 2 and
                           abs(u["bbox"][1] - y0) < 3 * t["size"] and u["bbox"][0] - x1 < 20 * t["size"]),
                          key=lambda u: abs(u["bbox"][1] - y0) + abs(u["bbox"][0] - x1))
            for u in near[:3]:
                s = parse_scale("SCALE " + u["text"])
                if s:
                    break
        if s:
            x0, y0, x1, y1 = t["bbox"]
            out.append(dict(s, text=t["text"], bbox=t["bbox"], cx=(x0 + x1) / 2, cy=(y0 + y1) / 2, ti=i))
    return out


def view_title(sheet, note):
    """Biggest text just above or left of the note on the same block, e.g. 'UNIT 1A RCP'."""
    best = None
    nx0, ny0, nx1, ny1 = note["bbox"]
    for t in sheet["texts"]:
        if t["bbox"] == note["bbox"] or parse_scale(t["text"]):
            continue
        x0, y0, x1, y1 = t["bbox"]
        above = 0 <= ny0 - y1 < 4 * t["size"] and x1 > nx0 - 200 and x0 < nx1 + 50
        left = abs((y0 + y1) / 2 - (ny0 + ny1) / 2) < t["size"] and 0 <= nx0 - x1 < 30
        if (above or left) and (best is None or t["size"] > best["size"]):
            best = t
    return best["text"] if best else None


# ---------------------------------------------------------------- dimension measuring

def build_seg_grid(segs, cell=24.0):
    g = Grid(cell)
    for k, (x0, y0, x1, y1, _) in enumerate(segs):
        g.add_box(k, x0, y0, x1, y1)
    return g


def measure_dim(t, segs, grid, skip=frozenset()):
    """Measure the dimension line that goes with dimension text t. Returns (points, method) or None.
    skip: path ids to ignore (white text masks: unstroked white fills behind text, see text_masks)."""
    ux, uy = t["dir"]
    x0, y0, x1, y1 = t["bbox"]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    tw = abs(ux) * (x1 - x0) + abs(uy) * (y1 - y0)
    sz = max(t["size"], 1.0)
    vx, vy = -uy, ux  # perpendicular

    def axis(x, y):
        dx, dy = x - cx, y - cy
        return dx * ux + dy * uy, dx * vx + dy * vy

    reach = tw / 2 + 2 * sz
    cand = []
    for k in grid.query(cx - reach - 3 * sz, cy - reach - 3 * sz, cx + reach + 3 * sz, cy + reach + 3 * sz):
        sx0, sy0, sx1, sy1, pid = segs[k]
        L = math.hypot(sx1 - sx0, sy1 - sy0)
        if L < 2 or pid in skip:
            continue
        if abs(((sx1 - sx0) * uy - (sy1 - sy0) * ux) / L) > PAR_SIN:
            continue
        a0, o0 = axis(sx0, sy0)
        a1, o1 = axis(sx1, sy1)
        off = (o0 + o1) / 2
        if abs(off) > 2.5 * sz:
            continue
        lo, hi = min(a0, a1), max(a0, a1)
        if hi < -reach or lo > reach:
            continue
        cand.append((abs(off), off, k))
    if not cand:
        return None
    cand.sort()
    off = cand[0][1]
    # walk the collinear line out in both directions, bridging small gaps (text gap, ticks)
    gap = tw + 2 * sz
    ivals = []
    seen = set()
    frontier = [k for _, o, k in cand if abs(o - off) < 0.6]
    while frontier:
        k = frontier.pop()
        if k in seen:
            continue
        seen.add(k)
        sx0, sy0, sx1, sy1, _ = segs[k]
        a0, _ = axis(sx0, sy0)
        a1, _ = axis(sx1, sy1)
        ivals.append((min(a0, a1), max(a0, a1)))
        for ex, ey in ((sx0, sy0), (sx1, sy1)):
            for j in grid.query(ex - gap, ey - gap, ex + gap, ey + gap):
                if j in seen:
                    continue
                qx0, qy0, qx1, qy1, qid = segs[j]
                L = math.hypot(qx1 - qx0, qy1 - qy0)
                if L < 2 or qid in skip or abs(((qx1 - qx0) * uy - (qy1 - qy0) * ux) / L) > PAR_SIN:
                    continue
                _, p0 = axis(qx0, qy0)
                _, p1 = axis(qx1, qy1)
                if abs((p0 + p1) / 2 - off) < 0.6:
                    frontier.append(j)
    ivals.sort()
    merged = [list(ivals[0])]
    for lo, hi in ivals[1:]:
        if lo <= merged[-1][1] + gap:
            merged[-1][1] = max(merged[-1][1], hi)
        else:
            merged.append([lo, hi])
    line = None
    for lo, hi in merged:
        if lo - tw / 2 <= 0 <= hi + tw / 2:
            line = (lo, hi)
    if line is None:
        return None
    lo, hi = line
    # extension lines / ticks / arrow tips crossing the dimension line
    ax0, ay0 = cx + ux * lo + vx * off, cy + uy * lo + vy * off
    ax1, ay1 = cx + ux * hi + vx * off, cy + uy * hi + vy * off
    cuts = []
    # Ignore marks too short to be a tick or extension line. Ceiling and floor hatch patterns (Revit
    # GYP speckle: 1-pt gray dashes) cross dimension lines everywhere and were read as extension lines
    # (Commerce IV A-110, Dec 14: every dim measured as the text width, check said STOP on a good sheet).
    min_cut = max(2.0, 0.3 * sz)
    for k in grid.query(min(ax0, ax1) - 3, min(ay0, ay1) - 3, max(ax0, ax1) + 3, max(ay0, ay1) + 3):
        sx0, sy0, sx1, sy1, pid = segs[k]
        L = math.hypot(sx1 - sx0, sy1 - sy0)
        if L < min_cut or pid in skip:
            continue
        if abs(((sx1 - sx0) * uy - (sy1 - sy0) * ux) / L) < math.sin(math.radians(30)):
            continue
        a0, o0 = axis(sx0, sy0)
        a1, o1 = axis(sx1, sy1)
        if (o0 - off) * (o1 - off) > 0 and min(abs(o0 - off), abs(o1 - off)) > 1.5:
            continue
        if o1 == o0:
            continue
        s = a0 + (a1 - a0) * (off - o0) / (o1 - o0)
        if lo - 2 <= s <= hi + 2:
            sin_a = abs(((sx1 - sx0) * uy - (sy1 - sy0) * ux) / L)
            mid_off = abs((o0 + o1) / 2 - off)
            end_on = min(abs(o0 - off), abs(o1 - off)) <= 0.5
            # architectural tick: ~45 deg slash centred on the dimension line, drawn whole or as two
            # halves that start on the line (Revit)
            tick = 0.5 <= sin_a <= 0.87 and (mid_off <= 1.0 or end_on) and L <= 3 * sz
            cuts.append((s, tick))
    # Prefer ticks when the line has them: on real sheets other linework (cabinets, fixtures, walls)
    # crosses the dimension line between the ticks and was taken as the nearest "extension line".
    for want, how in ((True, "ticks"), (None, "extension lines")):
        pick = [s for s, t in cuts if want is None or t == want]
        left = [s for s in pick if s < -tw / 2 + 1]
        right = [s for s in pick if s > tw / 2 - 1]
        if left and right:
            return min(right) - max(left), how
    if hi - lo > 2:
        return hi - lo, "line ends"
    return None


# ---------------------------------------------------------------- the check

def _cluster(vals, tol=AGREE):
    """Largest group of values within tol of the group's median."""
    if not vals:
        return []
    v = sorted(vals)
    best = []
    j = 0
    for i in range(len(v)):
        while v[i] > v[j] * (1 + 2 * tol):
            j += 1
        if i - j + 1 > len(best):
            best = v[j:i + 1]
    return best


def check_view(declared, dims):
    """declared: parse_scale dict or None. dims: list of dicts with implied factor. Returns verdict dict."""
    implied = [d["implied_factor"] for d in dims]
    n = len(implied)
    cl = _cluster(implied)
    cl_med = statistics.median(cl) if cl else None
    v = {"dims_found": n, "dims_agree": None, "implied_factor": round(cl_med, 2) if cl_med else None,
         "implied_label": factor_label(nearest_standard(cl_med)) if cl_med and nearest_standard(cl_med) else None}
    dec = declared["factor"] if declared and declared.get("factor") else None

    if declared and declared["kind"] == "nts":
        v.update(status="NTS", use_factor=None, trust="none",
                 note="Not to scale: no footage or spacing off this view.")
        return v
    if dec:
        agree = sum(1 for f in implied if abs(f / dec - 1) <= AGREE)
        v["dims_agree"] = agree
        if n == 0:
            v.update(status="UNCONFIRMED", use_factor=dec, trust="check",
                     note="No dimension strings found to check against. Check one known dimension by hand.")
        elif agree >= 3 and agree / n >= 0.6:
            v.update(status="CONFIRMED", use_factor=dec, trust="ok",
                     note=f"{agree} of {n} dimensions agree within 2%.")
        elif agree >= 1 and agree / n >= 0.6:
            v.update(status="CONFIRMED_WEAK", use_factor=dec, trust="check",
                     note=f"Only {agree} dimension(s) to check against. Check one more by hand.")
        elif len(cl) >= 2 and len(cl) / n >= 0.6:
            r = cl_med / dec
            hint = ""
            if abs(r - 2) < 0.05:
                hint = " Ratio 2.0: half-size print (11x17 of a 22x34), or the note is wrong."
            elif abs(r - 0.5) < 0.03:
                hint = " Ratio 0.5: the note is wrong, or the page is printed double size."
            elif abs(r - 1.5) < 0.04 or abs(r - 36 / 24) < 0.04:
                hint = " Ratio 1.5: check the print size (24x36 sheet printed at 24x16?)."
            v.update(status="MISMATCH", use_factor=round(cl_med, 3), trust="stop",
                     note=f"Note says {factor_label(dec)} but {len(cl)} of {n} dimensions measure "
                          f"{factor_label(nearest_standard(cl_med)) if nearest_standard(cl_med) else f'factor {cl_med:.1f}'} "
                          f"(x{r:.2f}).{hint} Don't use the note.")
        else:
            v.update(status="INCONCLUSIVE", use_factor=dec, trust="stop",
                     note=f"Dimensions disagree ({agree} of {n} match the note). Check by hand before using.")
        return v
    if len(cl) >= 3 and len(cl) / max(n, 1) >= 0.6:
        std = nearest_standard(cl_med)
        v.update(status="DETECTED_FROM_DIMS", use_factor=std or round(cl_med, 3), trust="check",
                 note=f"No scale note. {len(cl)} of {n} dimensions agree on "
                      f"{factor_label(std) if std else f'factor {cl_med:.1f}'}.")
        return v
    v.update(status="NO_SCALE", use_factor=None, trust="stop",
             note="No usable scale note and not enough dimensions to work one out.")
    return v


# ---------------------------------------------------------------- ACT grid: a second ruler
# Grid finding is in tilegrid.py (read off the render: Revit exports ceiling patterns as fills with no lines).

def grid_witness(grid, declared_factor):
    """grid: tilegrid.summarize() result."""
    """What the tile grid says about the declared scale. Supports or questions; never decides alone, because
    a 1x1 or decorative grid looks the same as ACT in vector."""
    if not grid or not declared_factor:
        return None
    ft = grid["module_pts"] / 72.0 * declared_factor / 12.0
    w = dict(grid, module_ft_at_note=round(ft, 2))
    if not (abs(ft - 2.0) <= 0.04 or abs(ft - 4.0) <= 0.08) and grid["windows"] < 3:
        return None  # a small patch that isn't a 2 ft tile: noise (stair nosings, cabinets), say nothing
    if abs(ft - 2.0) <= 0.04 or abs(ft - 4.0) <= 0.08:
        w.update(agrees=True, note=f"Ceiling tile grid module reads {ft:.2f} ft at the note's scale: a 2 ft tile. "
                                     "Agrees with the note.")
    else:
        std = None
        for f in (16, 24, 32, 48, 64, 96, 128, 192):  # 3"..1/16" scales
            if abs(grid["module_pts"] / 72.0 * f / 12.0 - 2.0) <= 0.04:
                std = f
        w.update(agrees=False, would_be_factor=std,
                 note=(f"Ceiling grid module reads {ft:.2f} ft at the note's scale, not a 2 ft tile. "
                       + (f"It would be a 2 ft tile at {factor_label(std)}. " if std else "")
                       + "Could be a 1x1 or decorative grid, not ACT: look before using it either way."))
    return w


CEIL_TYPE_RE = re.compile(r"^[A-Z]{2,4}-\d{1,2}[A-Z]?$")


def _in_ceiling_tag(t, texts):
    """A ceiling height in a ceiling tag ("GYP-1 | 9'-0\"") is not a dimension string."""
    first = t["text"].strip().split(" ")[0]
    if CEIL_TYPE_RE.match(first):
        return True  # tag read as one line: "GYP-1 9' - 0\""
    x0, y0, x1, y1 = t["bbox"]
    for o in texts:
        if o is t or not CEIL_TYPE_RE.match(o["text"].strip()):
            continue
        a0, b0, a1, b1 = o["bbox"]
        if abs((b0 + b1) / 2 - (y0 + y1) / 2) < 3 and 0 <= x0 - a1 <= 4 * t["size"]:
            return True
    return False


def text_masks(sheet):
    """Path ids of unstroked white fills: Revit/AutoCAD text backgrounds (masks). Their edges sit right at
    the ends of the dimension text and were read as extension lines (Commerce IV, Dec 14)."""
    return frozenset(p["id"] for p in sheet.get("paths", ())
                     if not p.get("color") and (p.get("fill") or "").lower() == "#ffffff")


def split_area(bbox, notes, segs):
    """Two or more views drawn touching each other (floor plan and RCP side by side) come out as one area.
    Cut it at the emptiest column (or row) between each pair of view titles. Returns one bbox per note, in
    the order given (Commerce IV 2B/2C/2D, Dec 14)."""
    x0, y0, x1, y1 = bbox
    xs = sorted(n["cx"] for n in notes)
    ys = sorted(n["cy"] for n in notes)
    horiz = (xs[-1] - xs[0]) >= (ys[-1] - ys[0])
    lo, hi = (x0, x1) if horiz else (y0, y1)
    nb = max(1, int((hi - lo) // 6))
    prof = np.zeros(nb)
    a = np.array([q[:4] for q in segs], float).reshape(-1, 4)
    if len(a):
        inside = (np.minimum(a[:, 0], a[:, 2]) >= x0) & (np.maximum(a[:, 0], a[:, 2]) <= x1) & \
                 (np.minimum(a[:, 1], a[:, 3]) >= y0) & (np.maximum(a[:, 1], a[:, 3]) <= y1)
        a = a[inside]
        u0, u1 = (a[:, 0], a[:, 2]) if horiz else (a[:, 1], a[:, 3])
        b0 = np.clip(((np.minimum(u0, u1) - lo) // 6).astype(int), 0, nb - 1)
        b1 = np.clip(((np.maximum(u0, u1) - lo) // 6).astype(int), 0, nb - 1)
        np.add.at(prof, b0, 1)
        np.add.at(prof, np.minimum(b1 + 1, nb - 1), -1)
        prof = np.cumsum(prof)  # segments crossing each strip
    order = sorted(notes, key=lambda n: n["cx"] if horiz else n["cy"])
    cuts = []
    for n1, n2 in zip(order, order[1:]):
        p1 = (n1["bbox"][2] if horiz else n1["bbox"][3]) - lo
        p2 = (n2["bbox"][0] if horiz else n2["bbox"][1]) - lo
        i1, i2 = int(p1 // 6), int(p2 // 6)
        if i2 <= i1:
            cuts.append((p1 + p2) / 2 + lo)
            continue
        seg = prof[i1:i2]
        k = int(np.flatnonzero(seg == seg.min())[-1])  # emptiest strip; ties go to the later view's side
        cuts.append(lo + (i1 + k) * 6 + 3)
    edges = [lo] + cuts + [hi]
    out = {}
    for n, a0, a1 in zip(order, edges, edges[1:]):
        out[id(n)] = [a0, y0, a1, y1] if horiz else [x0, a0, x1, a1]
    return [out[id(n)] for n in notes]


def analyze(sheet, seg_grid=None, page=None):
    """page: the PyMuPDF page, for the tile grid ruler (optional). Return dict(title_block, sheet_scale, views[], view_at(x,y) helper data)."""
    tb = find_title_block(sheet)
    areas, labels = view_areas(sheet, tb)
    notes = scale_notes(sheet)
    segs = sheet["segs"]
    grid = seg_grid or build_seg_grid(segs)
    masks = text_masks(sheet)

    def area_at(x, y):
        j, i = int(y // CELL), int(x // CELL)
        if 0 <= j < labels.shape[0] and 0 <= i < labels.shape[1]:
            return int(labels[j, i]) if labels[j, i] >= 0 else None
        return None

    sheet_notes = [n for n in notes if _in_box(n["cx"], n["cy"], tb)] if tb else \
        [n for n in notes if n["cx"] > 0.85 * sheet["width"] or n["cy"] > 0.92 * sheet["height"]]
    view_notes = [n for n in notes if n not in sheet_notes]
    sheet_scale = sheet_notes[0] if sheet_notes else None

    for n in view_notes:
        a = area_at(n["cx"], n["cy"])
        if a is not None and areas[a]["seg_cells"] < 30:
            a = None  # the note sits in a title-only block set apart from its drawing
        if a is None:
            # title sits under its view: nearest area above with horizontal overlap
            best, bd = None, 1e18
            for ar in areas:
                x0, y0, x1, y1 = ar["bbox"]
                if ar["seg_cells"] >= 30 and y1 <= n["cy"] + 5 and n["cy"] - y1 < 216 and \
                        x1 >= n["bbox"][0] - 50 and x0 <= n["bbox"][2] + 50:
                    d = n["cy"] - y1
                    if d < bd:
                        best, bd = ar["id"], d
            if best is None:
                best = area_at(n["cx"], n["cy"])
            a = best
        n["area"] = a

    views = []
    for ar in areas:
        mine = [n for n in view_notes if n.get("area") == ar["id"]]
        if not mine:
            continue
        boxes = split_area(ar["bbox"], mine, segs) if len(mine) > 1 else [ar["bbox"]]
        for n, bb in zip(mine, boxes):
            views.append({"id": len(views), "area": ar["id"], "bbox": bb, "note": n,
                          "title": view_title(sheet, n), "declared": {k: n[k] for k in ("kind", "factor", "label")},
                          "declared_from": "view note"})
    # areas with no note of their own take the title block scale if it has a number. Without one, an area
    # only counts as a view if it carries dimension strings (otherwise it's a legend, schedule or notes).
    dims_in = {}
    for t in sheet["texts"]:
        if parse_dim(t["text"]):
            x0, y0, x1, y1 = t["bbox"]
            a = area_at((x0 + x1) / 2, (y0 + y1) / 2)
            dims_in[a] = dims_in.get(a, 0) + 1
    other_areas = []
    for ar in areas:
        if any(v["area"] == ar["id"] for v in views):
            continue
        if ar["cells"] < 40:  # stray text / symbols, not a view
            continue
        if any(areas[a]["bbox"][0] <= n["cx"] <= areas[a]["bbox"][2] for n in view_notes
               for a in [area_at(n["cx"], n["cy"])] if a == ar["id"]):
            continue  # title block of a view, already tied to its drawing
        dec = None
        src = None
        if sheet_scale and sheet_scale.get("factor"):
            dec = {k: sheet_scale[k] for k in ("kind", "factor", "label")}
            src = "title block"
        elif not dims_in.get(ar["id"]):
            other_areas.append({"area": ar["id"], "bbox": ar["bbox"]})
            continue
        else:
            # dimension strings set off from their drawing: join the nearest noted view within 1 in.
            near, gap = None, 72.0
            for v in views:
                if v["note"] is None:
                    continue
                bx0, by0, bx1, by1 = v["bbox"]
                ax0, ay0, ax1, ay1 = ar["bbox"]
                g = max(bx0 - ax1, ax0 - bx1, by0 - ay1, ay0 - by1, 0)
                if g <= gap:
                    near, gap = v, g
            if near is not None:
                near.setdefault("extra_areas", []).append(ar["id"])
                continue
        views.append({"id": len(views), "area": ar["id"], "bbox": ar["bbox"], "note": None, "title": None,
                      "declared": dec, "declared_from": src})

    def view_at(x, y):
        a = area_at(x, y)
        if a is None:
            return None
        cands = [v for v in views if v["area"] == a or a in v.get("extra_areas", ())]
        if not cands:
            return None
        if len(cands) == 1 or cands[0]["note"] is None:
            return cands[0]["id"]
        # two notes in one area: nearest note that sits below the point wins
        def score(v):
            n = v["note"]
            d = math.hypot(n["cx"] - x, n["cy"] - y)
            return d + (0 if n["cy"] >= y else 3 * d)
        return min(cands, key=score)["id"]

    # dimension check per view
    for v in views:
        v["dims"] = []
    for t in sheet["texts"]:
        inches = parse_dim(t["text"])
        if not inches or inches < 24:
            continue
        x0, y0, x1, y1 = t["bbox"]
        vid = view_at((x0 + x1) / 2, (y0 + y1) / 2)
        if vid is None:
            continue
        if _in_ceiling_tag(t, sheet["texts"]):
            continue
        m = measure_dim(t, segs, grid, masks)
        if not m:
            continue
        pts, how = m
        if pts < 3:
            continue
        implied = inches / (pts / 72.0)
        views[vid]["dims"].append({"text": t["text"], "inches": inches, "paper_pts": round(pts, 2),
                                   "implied_factor": round(implied, 3), "how": how, "bbox": t["bbox"]})
    for v in views:
        v["check"] = check_view(v["declared"], v["dims"])
        dec = v["declared"]["factor"] if v["declared"] and v["declared"].get("factor") else None
        gw = None
        if page is not None and dec:
            from .tilegrid import find_grids, summarize
            import pymupdf
            gs = find_grids(page, pymupdf.Rect(*v["bbox"]))
            gw = grid_witness(summarize(gs) if len(gs) >= 2 else None, dec)
        if gw:
            v["check"]["tile_grid"] = gw
            c = v["check"]
            if gw["agrees"] and c["status"] == "UNCONFIRMED":
                c.update(status="CONFIRMED_WEAK", note="No dimension strings; the ceiling tile grid (2 ft module) agrees "
                                                      "with the note. Check one known dimension by hand.")
            elif not gw["agrees"] and gw.get("would_be_factor") and c["status"] in ("UNCONFIRMED", "CONFIRMED_WEAK"):
                c["note"] += " " + gw["note"]
        f = v["check"]["use_factor"]
        v["pts_per_ft"] = round(864.0 / f, 4) if f else None
        v["px_per_ft_144dpi"] = round(1728.0 / f, 3) if f else None

    return {"title_block": tb, "sheet_scale": sheet_scale and {k: sheet_scale[k] for k in ("kind", "factor", "label", "text")},
            "views": views, "other_areas": other_areas, "areas": areas, "view_at": view_at, "area_at": area_at}
