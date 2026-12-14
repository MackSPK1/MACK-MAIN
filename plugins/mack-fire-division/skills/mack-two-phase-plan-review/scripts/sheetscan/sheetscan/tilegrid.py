"""Ceiling tile grid as a second ruler (Rod, Dec 14, 2026).

Dropped acoustic ceiling tile (ACT) reads on an RCP as a grid of squares (2x2) or rectangles (2x4). The short
side of a tile is 2 ft, so the grid spacing is a known length on the sheet: it can back up the scale note where
a view has no dimension strings (corridors, restrooms), and it can catch a wrong note.

Read off the rendered image, not the vectors: Revit exports ceiling patterns as pattern fills that carry no
line segments (Commerce IV A-601 restrooms). Works on scans too.

It supports or questions a scale; it never sets one by itself. A 1x1 decorative grid, a 600 mm metric tile or
a floor pattern looks the same, so a grid that disagrees with the note is a "look", not a stop.
"""
import numpy as np

DPI = 144
WIN = 288          # analysis window, px (2 in. of paper)
MIN_RUN = 18       # px; a grid line segment inside one tile edge
LINE_MAX = 230     # gray level that counts as drawn (a 0.24 pt gray line renders ~215)


def _run_mask(m, minlen):
    """Pixels of m that sit in a vertical run of at least minlen (numpy only)."""
    h, w = m.shape
    mt = np.vstack([m, np.zeros((1, w), bool)]).T.ravel()  # column-major, separator row breaks runs
    start = mt & ~np.r_[False, mt[:-1]]
    rid = np.cumsum(start) * mt
    lens = np.bincount(rid)
    keep = (lens[rid] >= minlen) & mt
    return keep.reshape(w, h + 1)[:, :h].T


def _peaks(hist, thr):
    idx = np.where(hist >= thr)[0]
    groups = []
    for i in idx:
        if groups and i - groups[-1][-1] <= 1:
            groups[-1].append(i)
        else:
            groups.append([i])
    return [float(np.mean(g)) for g in groups]


def _lattice(pos, tol=1.5, minn=4):
    """Best evenly spaced chain in pos (one missing line allowed). Returns (spacing, count) or None."""
    if len(pos) < minn or len(pos) > 40:
        return None  # too few to be a grid, or so many it's hatch / text, not tile
    P = np.asarray(pos)
    best = None

    def hit(t):
        k = np.searchsorted(P, t)
        for j in (k - 1, k):
            if 0 <= j < len(P) and abs(P[j] - t) <= tol:
                return P[j]
        return None

    for i in range(len(P) - 1):
        for j in range(i + 1, min(i + 4, len(P))):
            d = P[j] - P[i]
            if d < 8:
                continue
            n, miss, x = 1, 0, P[i]
            while True:
                h = hit(x + d)
                if h is not None:
                    n, x, miss = n + 1, h, 0
                elif miss == 0 and hit(x + 2 * d) is not None:
                    miss, x = 1, x + d
                else:
                    break
            if n >= minn and (best is None or n > best[1] or (n == best[1] and d < best[0])):
                best = (float(d), n)
    return best


def find_grids(page, clip):
    """Tile grids inside clip (PDF points). Returns list of dict(module_pts, x, y, lines) per window."""
    import pymupdf
    pix = page.get_pixmap(dpi=DPI, clip=clip, colorspace=pymupdf.csGRAY)
    a = np.frombuffer(pix.samples, np.uint8).reshape(pix.h, pix.w)
    thin = a < LINE_MAX
    V = _run_mask(thin, MIN_RUN)
    H = _run_mask(thin.T, MIN_RUN).T
    k = 72.0 / DPI
    out = []
    for y0 in range(0, a.shape[0] - WIN // 2, WIN // 2):
        for x0 in range(0, a.shape[1] - WIN // 2, WIN // 2):
            v = V[y0:y0 + WIN, x0:x0 + WIN]
            h = H[y0:y0 + WIN, x0:x0 + WIN]
            if v.sum() < 4 * MIN_RUN or h.sum() < 4 * MIN_RUN:
                continue
            lx = _lattice(_peaks(v.sum(0), MIN_RUN * 2))
            ly = _lattice(_peaks(h.sum(1), MIN_RUN * 2))
            if not lx or not ly:
                continue
            short, long_ = sorted((lx[0], ly[0]))
            # squares (2x2) or 1:2 rectangles (2x4)
            if abs(long_ / short - 1) <= 0.06 or abs(long_ / short - 2) <= 0.08:
                out.append({"module_pts": round(short * k, 2), "x": round(clip.x0 + (x0 + WIN / 2) * k, 1),
                            "y": round(clip.y0 + (y0 + WIN / 2) * k, 1), "lines": lx[1] + ly[1],
                            "shape": "square" if abs(long_ / short - 1) <= 0.06 else "2:1"})
    return out


def summarize(grids):
    """Dominant module across windows."""
    if not grids:
        return None
    mods = {}
    for g in grids:
        key = round(g["module_pts"] * 2) / 2
        mods.setdefault(key, []).append(g)
    key = max(mods, key=lambda m: sum(g["lines"] for g in mods[m]))
    gs = mods[key]
    return {"module_pts": round(float(np.median([g["module_pts"] for g in gs])), 2), "windows": len(gs),
            "lines": sum(g["lines"] for g in gs), "shapes": sorted({g["shape"] for g in gs}),
            "where": [(g["x"], g["y"]) for g in gs[:6]],
            "other_modules": sorted(m for m in mods if m != key)}
