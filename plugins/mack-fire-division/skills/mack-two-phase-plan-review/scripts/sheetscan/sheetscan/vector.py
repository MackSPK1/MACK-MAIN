"""Read one PDF page into plain Python data: text lines, line segments, paths. Coordinates are PDF points,
origin top-left of the page in its stored layout (PyMuPDF handles the mediabox offset; the caller sets
rotation to 0 first so text and drawings share one system)."""
import math
import pymupdf

BEZ_STEPS = 8


def _bez_len(p0, p1, p2, p3):
    pts = []
    for i in range(BEZ_STEPS + 1):
        t = i / BEZ_STEPS
        a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t ** 2, t ** 3
        pts.append((a * p0.x + b * p1.x + c * p2.x + d * p3.x, a * p0.y + b * p1.y + c * p2.y + d * p3.y))
    return sum(math.dist(pts[i], pts[i + 1]) for i in range(BEZ_STEPS))


def _color(c):
    if not c:
        return None
    return "#" + "".join(f"{int(round(v * 255)):02x}" for v in c[:3])


def read_page(page):
    """Return dict(width, height, rotation, texts, segs, paths, images)."""
    W, H = page.rect.width, page.rect.height

    texts = []
    d = page.get_text("dict", flags=pymupdf.TEXT_PRESERVE_WHITESPACE)
    for b in d["blocks"]:
        if b.get("type") != 0:
            continue
        for ln in b["lines"]:
            txt = "".join(s["text"] for s in ln["spans"]).strip()
            if not txt:
                continue
            size = max(s["size"] for s in ln["spans"])
            x0, y0, x1, y1 = ln["bbox"]
            texts.append({"text": txt, "bbox": [round(x0, 2), round(y0, 2), round(x1, 2), round(y1, 2)],
                          "dir": [round(ln["dir"][0], 4), round(ln["dir"][1], 4)], "size": round(size, 2)})

    segs, paths = [], []
    for pid, p in enumerate(page.get_drawings()):
        layer = p.get("layer") or None
        width = p.get("width") or 0.0
        color = _color(p.get("color"))
        fill = _color(p.get("fill"))
        kinds = []
        plen = 0.0
        for it in p["items"]:
            op = it[0]
            kinds.append(op)
            if op == "l":
                a, b = it[1], it[2]
                segs.append((a.x, a.y, b.x, b.y, pid))
                plen += math.dist((a.x, a.y), (b.x, b.y))
            elif op in ("re", "qu"):
                q = it[1].quad if op == "re" else it[1]
                corners = [q.ul, q.ur, q.lr, q.ll]
                for i in range(4):
                    a, b = corners[i], corners[(i + 1) % 4]
                    segs.append((a.x, a.y, b.x, b.y, pid))
                    plen += math.dist((a.x, a.y), (b.x, b.y))
            elif op == "c":
                plen += _bez_len(*it[1:5])
        r = p["rect"]
        paths.append({"id": pid, "rect": [r.x0, r.y0, r.x1, r.y1], "kinds": "".join(k[0] for k in kinds),
                      "n": len(kinds), "layer": layer, "width": round(width, 3), "color": color, "fill": fill,
                      "closed": bool(p.get("closePath")), "length": plen})

    images = []
    for info in page.get_image_info():
        x0, y0, x1, y1 = info["bbox"]
        images.append({"bbox": [x0, y0, x1, y1], "w": info.get("width"), "h": info.get("height")})

    return {"width": W, "height": H, "rotation": page.rotation, "texts": texts, "segs": segs,
            "paths": paths, "images": images}


def seg_style(sheet, pid):
    p = sheet["paths"][pid]
    return p["layer"], p["width"], p["color"]


class Grid:
    """Spatial hash for segments / points. cell in points."""

    def __init__(self, cell=24.0):
        self.cell = cell
        self.cells = {}

    def _keys(self, x0, y0, x1, y1):
        c = self.cell
        for i in range(int(math.floor(min(x0, x1) / c)), int(math.floor(max(x0, x1) / c)) + 1):
            for j in range(int(math.floor(min(y0, y1) / c)), int(math.floor(max(y0, y1) / c)) + 1):
                yield (i, j)

    def add_box(self, idx, x0, y0, x1, y1):
        for k in self._keys(x0, y0, x1, y1):
            self.cells.setdefault(k, []).append(idx)

    def query(self, x0, y0, x1, y1):
        seen = set()
        for k in self._keys(x0, y0, x1, y1):
            for idx in self.cells.get(k, ()):
                if idx not in seen:
                    seen.add(idx)
                    yield idx
