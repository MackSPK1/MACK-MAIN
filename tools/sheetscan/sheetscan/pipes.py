"""Pipe network scan from plan-view linework: footage by size and fittings from bends and joints.

Phase B only (shop drawings, after award), checked against the designer's fitting list. Bid sets don't show our pipe.

What plan view can show: elbows (direction changes), tees (a line ending on another line), crosses,
reducers (size label changes along a run), head outlets.
What it can't: drops, rises, arm-overs and offsets around structure (vertical fittings), fitting type
(grooved / threaded / welded outlet). Lines that cross without a joint are counted as crossings, not fittings.
"""
import math
import re
from collections import Counter, defaultdict

from .units import parse_pipe_label, size_label
from .vector import Grid

DEFAULT_PIPE_LAYER = r"(SPR|SPK|SPRINK|FIRE|FP[-_ ]|^FP$|PIPE|BRANCH|MAIN)"
STRAIGHT_DEG = 5.0

CAVEATS = [
    "Plan view only: drops, rises, arm-overs and offsets around beams or duct are not on the sheet. "
    "Expect real fitting counts 20-30% higher; use the designer's fitting list as the check.",
    "Crossing lines with no joint are counted as crossings (one pipe over another), not fittings.",
    "Fitting type (grooved, threaded, welded outlet) is not read; it follows size and house rules.",
    "Footage is center-line length in plan at the view's scale; vertical pipe is not included.",
]


def select_segments(sheet, layer_re=None, color=None, width=None, exclude_pids=()):
    excl = set(exclude_pids)
    rx = re.compile(layer_re, re.I) if layer_re else None
    lo, hi = width if width else (None, None)
    out = []
    for s in sheet["segs"]:
        pid = s[4]
        if pid in excl:
            continue
        p = sheet["paths"][pid]
        if rx is not None and not (p["layer"] and rx.search(p["layer"])):
            continue
        if color and (p["color"] or "").lower() != color.lower():
            continue
        if lo is not None and not (lo <= p["width"] <= hi):
            continue
        out.append(s)
    return out


def auto_layer(sheet):
    layers = Counter(p["layer"] for p in sheet["paths"] if p["layer"])
    rx = re.compile(DEFAULT_PIPE_LAYER, re.I)
    hits = [l for l in layers if rx.search(l) and not re.search(r"(HEAD|SPRK?[-_ ]?SYM|TEXT|ANNO|DIM|TAG)", l, re.I)]
    if not hits:
        return None
    return "^(" + "|".join(re.escape(h) for h in hits) + ")$"


def _proj(px, py, x0, y0, x1, y1):
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy
    if L2 == 0:
        return 0.0, math.hypot(px - x0, py - y0)
    t = ((px - x0) * dx + (py - y0) * dy) / L2
    tc = min(1.0, max(0.0, t))
    return t, math.hypot(px - (x0 + tc * dx), py - (y0 + tc * dy))


def build_network(segs, tol=1.5):
    # clean: drop tiny and duplicate segments
    S, seen = [], set()
    for x0, y0, x1, y1, _ in segs:
        if math.hypot(x1 - x0, y1 - y0) < 0.5:
            continue
        key = tuple(sorted([(round(x0, 1), round(y0, 1)), (round(x1, 1), round(y1, 1))]))
        if key in seen:
            continue
        seen.add(key)
        S.append((x0, y0, x1, y1))
    g = Grid(24.0)
    for i, (x0, y0, x1, y1) in enumerate(S):
        g.add_box(i, x0, y0, x1, y1)
    # split where an end lands on another segment's interior (tee)
    cuts = defaultdict(set)
    for i, (x0, y0, x1, y1) in enumerate(S):
        for ex, ey in ((x0, y0), (x1, y1)):
            for j in g.query(ex - tol, ey - tol, ex + tol, ey + tol):
                if j == i:
                    continue
                a = S[j]
                L = math.hypot(a[2] - a[0], a[3] - a[1])
                t, d = _proj(ex, ey, *a)
                if d <= tol and tol < t * L < L - tol:
                    cuts[j].add(round(t, 6))
    E = []
    for i, (x0, y0, x1, y1) in enumerate(S):
        ts = sorted({0.0, 1.0} | cuts.get(i, set()))
        L = math.hypot(x1 - x0, y1 - y0)
        for a, b in zip(ts, ts[1:]):
            if (b - a) * L > 0.3:
                E.append((x0 + (x1 - x0) * a, y0 + (y1 - y0) * a, x0 + (x1 - x0) * b, y0 + (y1 - y0) * b))
    # nodes: snap ends within tol
    ng = {}
    nodes = []

    def node_for(x, y):
        ci, cj = int(x // tol), int(y // tol)
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                for n in ng.get((ci + di, cj + dj), ()):
                    if math.hypot(nodes[n][0] - x, nodes[n][1] - y) <= tol:
                        return n
        nodes.append((x, y))
        ng.setdefault((ci, cj), []).append(len(nodes) - 1)
        return len(nodes) - 1

    edges = []
    adj = defaultdict(list)
    for k, (x0, y0, x1, y1) in enumerate(E):
        a, b = node_for(x0, y0), node_for(x1, y1)
        if a == b:
            continue
        L = math.hypot(x1 - x0, y1 - y0)
        edges.append({"a": a, "b": b, "len": L, "size": None, "cut_in": None, "label": None})
        ei = len(edges) - 1
        adj[a].append((ei, ((x1 - x0) / L, (y1 - y0) / L)))
        adj[b].append((ei, ((x0 - x1) / L, (y0 - y1) / L)))
    # crossings: interiors touching, no node
    eg = Grid(24.0)
    for ei, e in enumerate(edges):
        (x0, y0), (x1, y1) = nodes[e["a"]], nodes[e["b"]]
        eg.add_box(ei, x0, y0, x1, y1)
    crossings = []
    for ei, e in enumerate(edges):
        (ax0, ay0), (ax1, ay1) = nodes[e["a"]], nodes[e["b"]]
        for ej in eg.query(min(ax0, ax1), min(ay0, ay1), max(ax0, ax1), max(ay0, ay1)):
            if ej <= ei:
                continue
            f = edges[ej]
            if {e["a"], e["b"]} & {f["a"], f["b"]}:
                continue
            (bx0, by0), (bx1, by1) = nodes[f["a"]], nodes[f["b"]]
            d = (ax1 - ax0) * (by1 - by0) - (ay1 - ay0) * (bx1 - bx0)
            if abs(d) < 1e-9:
                continue
            t = ((bx0 - ax0) * (by1 - by0) - (by0 - ay0) * (bx1 - bx0)) / d
            u = ((bx0 - ax0) * (ay1 - ay0) - (by0 - ay0) * (ax1 - ax0)) / d
            if 0 < t < 1 and 0 < u < 1:
                crossings.append((ax0 + t * (ax1 - ax0), ay0 + t * (ay1 - ay0)))
    return nodes, edges, adj, crossings, eg


def _angle(d1, d2):
    c = max(-1.0, min(1.0, d1[0] * d2[0] + d1[1] * d2[1]))
    return math.degrees(math.acos(c))


def assign_sizes(sheet, nodes, edges, adj, eg):
    labels = 0
    for t in sheet["texts"]:
        lab = parse_pipe_label(t["text"])
        if not lab:
            continue
        x0, y0, x1, y1 = t["bbox"]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        r = 4 * max(t["size"], 2)
        best, bs = None, 1e18
        for ei in eg.query(cx - r, cy - r, cx + r, cy + r):
            e = edges[ei]
            (ax, ay), (bx, by) = nodes[e["a"]], nodes[e["b"]]
            _, d = _proj(cx, cy, ax, ay, bx, by)
            if d > r:
                continue
            ex, ey = (bx - ax) / e["len"], (by - ay) / e["len"]
            par = abs(ex * t["dir"][0] + ey * t["dir"][1]) > 0.97
            s = d * (1.0 if par else 2.0)
            if s < bs:
                best, bs = ei, s
        if best is not None:
            edges[best]["size"] = lab["size_in"]
            edges[best]["cut_in"] = lab["cut_in"]
            edges[best]["label"] = t["text"]
            labels += 1
    # spread sizes along runs (through 2-way joints, not through tees)
    from collections import deque
    q = deque(ei for ei, e in enumerate(edges) if e["size"] is not None)
    hop = {ei: 0 for ei in q}
    while q:
        ei = q.popleft()
        for n in (edges[ei]["a"], edges[ei]["b"]):
            inc = adj[n]
            if len(inc) == 2:
                nxt = [ej for ej, _ in inc if ej != ei]
            else:  # tee / cross: keep going on the straight run only, never into the branch
                d0 = next(d for ej, d in inc if ej == ei)
                nxt = [ej for ej, d in inc if ej != ei and 180.0 - _angle(d0, d) < STRAIGHT_DEG]
            for ej in nxt:
                if edges[ej]["size"] is None:
                    edges[ej]["size"] = edges[ei]["size"]
                    edges[ej]["size_from"] = "spread along run"
                    hop[ej] = hop[ei] + 1
                    q.append(ej)
    return labels


def classify(nodes, edges, adj, heads, head_r, view_at):
    fittings = []
    head_at_node = {}
    head_status = Counter()
    node_grid = {}
    for n, (x, y) in enumerate(nodes):
        node_grid.setdefault((int(x // 12), int(y // 12)), []).append(n)
    eg = Grid(24.0)
    for ei, e in enumerate(edges):
        (x0, y0), (x1, y1) = nodes[e["a"]], nodes[e["b"]]
        eg.add_box(ei, x0, y0, x1, y1)

    def sz(ei):
        return edges[ei]["size"]

    def fmt(*s):
        return " x ".join(size_label(v) if v else "?" for v in s)

    for hx, hy in heads:
        best, bd = None, head_r
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                for n in node_grid.get((int(hx // 12) + di, int(hy // 12) + dj), ()):
                    d = math.hypot(nodes[n][0] - hx, nodes[n][1] - hy)
                    if d <= bd:
                        best, bd = n, d
        if best is not None:
            head_at_node[best] = head_at_node.get(best, 0) + 1
            continue
        on = None
        for ei in eg.query(hx - head_r, hy - head_r, hx + head_r, hy + head_r):
            (ax, ay), (bx, by) = nodes[edges[ei]["a"]], nodes[edges[ei]["b"]]
            _, d = _proj(hx, hy, ax, ay, bx, by)
            if d <= head_r:
                on = ei
                break
        if on is not None:
            fittings.append({"type": "head outlet (on line)", "size": fmt(sz(on)), "x": round(hx, 1),
                             "y": round(hy, 1), "view": view_at(hx, hy), "confidence": "ok"})
            head_status["on line"] += 1
        else:
            head_status["off pipe"] += 1
            fittings.append({"type": "head not on drawn pipe (sprig/arm-over not drawn?)", "size": "?",
                             "x": round(hx, 1), "y": round(hy, 1), "view": view_at(hx, hy), "confidence": "check"})

    for n, inc in adj.items():
        x, y = nodes[n]
        deg = len(inc)
        h = head_at_node.get(n, 0)
        rec = {"x": round(x, 1), "y": round(y, 1), "view": view_at(x, y)}
        if deg == 1:
            if h:
                fittings.append(dict(rec, type="head outlet (end of line)", size=fmt(sz(inc[0][0])), confidence="ok"))
                head_status["end of line"] += 1
            else:
                fittings.append(dict(rec, type="open end (cap, riser or drop: check)", size=fmt(sz(inc[0][0])),
                                     confidence="check"))
            continue
        if deg == 2:
            (e1, d1), (e2, d2) = inc
            dev = 180.0 - _angle(d1, d2)
            s1, s2 = sz(e1), sz(e2)
            if dev < STRAIGHT_DEG:
                if s1 and s2 and s1 != s2:
                    fittings.append(dict(rec, type="reducer", size=fmt(max(s1, s2), min(s1, s2)), confidence="ok"))
            elif abs(dev - 90) <= STRAIGHT_DEG:
                t = "90 elbow" if not (s1 and s2 and s1 != s2) else "90 reducing elbow"
                fittings.append(dict(rec, type=t, size=fmt(*sorted({s1, s2} - {None}, reverse=True)) if (s1 or s2) else "?",
                                     confidence="ok"))
            elif abs(dev - 45) <= STRAIGHT_DEG:
                fittings.append(dict(rec, type="45 elbow", size=fmt(s1 or s2), confidence="ok"))
            else:
                fittings.append(dict(rec, type=f"elbow, odd angle {dev:.0f} deg (check)", size=fmt(s1 or s2),
                                     confidence="check"))
            if h:
                kind = "head outlet (on line)" if dev < STRAIGHT_DEG else "head outlet at a bend (check)"
                fittings.append(dict(rec, type=kind, size=fmt(s1 or s2), confidence="ok" if dev < STRAIGHT_DEG else "check"))
                head_status["on line" if dev < STRAIGHT_DEG else "at bend"] += 1
            continue
        if deg in (3, 4):
            pairs = []
            for i in range(deg):
                for j in range(i + 1, deg):
                    dv = 180.0 - _angle(inc[i][1], inc[j][1])
                    if dv < STRAIGHT_DEG:
                        pairs.append((i, j))
            if deg == 3 and pairs:
                i, j = pairs[0]
                k = ({0, 1, 2} - {i, j}).pop()
                r1, r2, br = sz(inc[i][0]), sz(inc[j][0]), sz(inc[k][0])
                run = max([v for v in (r1, r2) if v] or [None]) if (r1 or r2) else None
                reducing = (br and run and br != run) or (r1 and r2 and r1 != r2)
                bdev = abs(90 - _angle(inc[i][1], inc[k][1]))
                t = ("reducing tee" if reducing else "tee") + ("" if bdev <= STRAIGHT_DEG else f" (branch at {90 - bdev:.0f}/{90 + bdev:.0f} deg: check)")
                fittings.append(dict(rec, type=t, size=fmt(r1, r2, br), confidence="ok" if bdev <= STRAIGHT_DEG else "check"))
            elif deg == 4 and len(pairs) >= 2:
                szs = [sz(e) for e, _ in inc]
                fittings.append(dict(rec, type="cross", size=fmt(*szs), confidence="ok"))
            else:
                fittings.append(dict(rec, type=f"{deg}-way joint, no straight run (check)",
                                     size=fmt(*[sz(e) for e, _ in inc]), confidence="check"))
            if h:
                fittings.append(dict(rec, type="head outlet at a tee (check)", size="?", confidence="check"))
                head_status["at tee"] += 1
            continue
        fittings.append(dict(rec, type=f"{deg}-way joint (check)", size="?", confidence="check"))
    return fittings, dict(head_status)


def takeoff(sheet, sc, layer_re=None, color=None, width=None, symbol_fams=(), head_family=None, tol=1.5):
    excl = [pid for f in symbol_fams for pid in f.get("_pids", [])]
    auto = False
    if not layer_re and not color and not width:
        layer_re = auto_layer(sheet)
        auto = True
        if not layer_re:
            return {"ran": False, "why": "No pipe layer found and none given. Look at the line inventory, then rerun "
                                         "with --pipe-layer, --pipe-color or --pipe-width."}
    segs = select_segments(sheet, layer_re, color, width, excl)
    if not segs:
        return {"ran": False, "why": f"Pipe selection matched no lines (layer {layer_re!r}, color {color}, width {width})."}
    nodes, edges, adj, crossings, eg = build_network(segs, tol=tol)

    # heads: a chosen family, or circle families that mostly sit on the pipe
    heads, head_src, head_r = [], None, 6.0
    cands = [f for f in symbol_fams if (head_family and f["id"] == head_family) or
             (not head_family and f["shape"].startswith("circle"))]
    for f in cands:
        on = 0
        r = max(f["size_pts"][1] * 0.75, 3.0)
        for x, y, _ in f["locations"]:
            if any(_proj(x, y, *nodes[edges[ei]["a"]], *nodes[edges[ei]["b"]])[1] <= r
                   for ei in eg.query(x - r, y - r, x + r, y + r)):
                on += 1
        if head_family or on >= 0.5 * f["count"]:
            heads += [(x, y) for x, y, _ in f["locations"]]
            head_src = (head_src + "," if head_src else "") + f["id"]
            head_r = max(head_r, r)
    labels = assign_sizes(sheet, nodes, edges, adj, eg)
    fittings, head_status = classify(nodes, edges, adj, heads, head_r, sc["view_at"])

    views = {v["id"]: v for v in sc["views"]}
    foot = defaultdict(lambda: {"feet": 0.0, "edges": 0, "unscaled_pts": 0.0, "trust": set()})
    cut = defaultdict(float)
    for e in edges:
        (x0, y0), (x1, y1) = nodes[e["a"]], nodes[e["b"]]
        k = size_label(e["size"]) if e["size"] else "unknown size"
        v = views.get(sc["view_at"]((x0 + x1) / 2, (y0 + y1) / 2))
        foot[k]["edges"] += 1
        if v and v["pts_per_ft"]:
            foot[k]["feet"] += e["len"] / v["pts_per_ft"]
            foot[k]["trust"].add(v["check"]["trust"])
        else:
            foot[k]["unscaled_pts"] += e["len"]
        if e["cut_in"]:
            cut[k] += e["cut_in"] / 12.0
    footage = []
    for k, f in sorted(foot.items(), key=lambda kv: kv[0]):
        trust = "stop" if "stop" in f["trust"] else "check" if "check" in f["trust"] else "ok" if f["trust"] else "none"
        footage.append({"size": k, "feet": round(f["feet"], 1), "edges": f["edges"],
                        "unscaled_pts": round(f["unscaled_pts"], 1), "scale_trust": trust,
                        "stated_cut_length_ft": round(cut[k], 1) if k in cut else None})
    for x, y in crossings:
        fittings.append({"type": "lines cross, no joint (pipe passing over, or an undrawn cross: check)", "size": "?",
                         "x": round(x, 1), "y": round(y, 1), "view": sc["view_at"](x, y), "confidence": "check"})
    summ = Counter((f["type"], f["size"]) for f in fittings)
    return {
        "ran": True,
        "selection": {"layer_re": layer_re, "auto_layer": auto, "color": color, "width": width,
                      "segments": len(segs), "symbol_paths_excluded": len(excl)},
        "network": {"nodes": len(nodes), "edges": len(edges), "size_labels_read": labels},
        "heads": {"family": head_src, "count": len(heads), "where": head_status},
        "footage_by_size": footage,
        "fittings_summary": [{"type": t, "size": s, "count": n} for (t, s), n in sorted(summ.items())],
        "fittings": fittings,
        "crossings_no_fitting": [[round(x, 1), round(y, 1)] for x, y in crossings],
        "caveats": CAVEATS,
    }
