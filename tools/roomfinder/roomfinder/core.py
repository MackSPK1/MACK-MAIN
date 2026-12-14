"""Rooms off a reflected ceiling plan (RCP), any job.

Steps, one view at a time:
 1. Scale gate: Sheet Scan's check on the view must not be a STOP (no rooms off a view with a bad scale).
 2. Render the view with the text removed, at about 36 px per ft whatever the drawing scale.
 3. Walls = heavy dark linework that survives a small opening (thin dimension lines, tag boxes, hatch drop out).
    Small loose pieces (dimension ticks, fixture rings, tag boxes) are dropped.
 4. Doors count as walls (house rule, Dec 6): a door swing drawn on the RCP closes its opening; a gap between
    wall ends up to DOOR_MAX that has a door head or frame drawn across it is closed too. Wide gaps with nothing
    drawn across stay open (open plans). Every closed opening is listed for review.
 5. Rooms = enclosed free space. Room tags (number boxes) name them; one space with several tags is an open plan.
 6. Ceiling per room: the ceiling tag (GYP-1 | 9'-0"), the hatch (speckle = gyp, Rod Dec 14) and the tile grid
    (2x2 squares or 2x4 rectangles = ACT). A room with none of these is flagged: ceiling not shown.
 7. Each room becomes a few rectangles (full-sheet px at 144 dpi, same as tools/headcount) for the solver.

All coordinates out are full-sheet px at 144 dpi (PDF points x 2, origin top-left of the page).
"""
import math
import re

import numpy as np
import pymupdf
from scipy import ndimage as ndi

WORK_PPF = 36.0       # px per ft we work at
DARK = 110            # gray level for wall linework
DOOR_MAX_FT = 6.5     # widest opening closed as a door (bypass / bifold laundry doors run 5'-6")
WALL_MAX_FT = 1.25    # thickest wall band
TICK_MAX_FT = 0.75    # loose pieces smaller than this are ticks / symbols, not walls
TAGBOX_MAX_FT = 4.0   # loose closed shapes holding a text line (tag boxes, ceiling tag ovals)
PINCH_FT = (2.5, 3.0, 3.5, 4.0)  # disc sizes tried to cut a leaking tagged room off at its door
OPENING_MIN_FT = 1.75  # list wall gaps this wide or wider
SLOT_FT = 0.8         # free space narrower than this is a wall cavity or a slot, not room
MIN_ROOM_SF = 4.0
GROW_FT = 0.25  # rooms run 3 in. into their walls (about wall centerline): heavy, never light (Rod, Dec 14)
FRAMED = 215          # gray level that counts as a line drawn across an opening

ROOM_NO_RE = re.compile(r"^(?:[0-9A-Z]{1,4}-)?[0-9]{2,4}[A-Z]?$|^[A-Z]{1,2}[0-9]{1,2}$")
CEIL_TYPE_RE = re.compile(r"^(GYP|ACT|OPN|SOF|EXP|CLG|ACP|WD|MTL|PLAS|GWB|OTD)[- ]?\d{0,2}[A-Z]?$")
SHEET_REF_RE = re.compile(r"^[A-Z]{1,2}-?\d{3}[A-Z]?$")
HEIGHT_RE = re.compile(r"^(\d{1,2})'\s*-?\s*(\d{1,2})(?:\s*(\d)/(\d))?\"?$")
NAME_RE = re.compile(r"^[A-Z][A-Z0-9 .&/'-]*$")

FREEZE_WORDS = ("CANOPY", "BALCONY", "PATIO", "PORCH", "OVERHANG", "SOFFIT", "GARAGE", "PARKING", "LOADING",
                "DOCK", "VESTIBULE", "ATTIC", "PORTE", "BREEZEWAY", "TRASH", "CRAWL", "MECH PENTHOUSE")
SMALL_WORDS = ("CLOSET", "CLO", "WIC", "COAT", "PANTRY", "LINEN", "STOR", "JAN", "ELEC", "IDF", "MDF", "SHAFT", "CHASE")


# ----------------------------------------------------------------- helpers

def run_lengths(m, axis=0):
    """Length of the run each True pixel sits in, along axis (0 = vertical). numpy only."""
    a = m if axis == 0 else m.T
    h, w = a.shape
    col = np.vstack([a, np.zeros((1, w), bool)]).T.ravel()
    start = col & ~np.r_[False, col[:-1]]
    rid = np.cumsum(start) * col
    lens = np.bincount(rid)
    out = np.where(col, lens[rid], 0).reshape(w, h + 1)[:, :h].T
    return out if axis == 0 else out.T


def text_lines(page):
    out = []
    for b in page.get_text("dict")["blocks"]:
        if b.get("type") != 0:
            continue
        for ln in b["lines"]:
            t = "".join(s["text"] for s in ln["spans"]).strip()
            if t:
                out.append({"text": t, "bbox": tuple(ln["bbox"]), "spans": [tuple(s["bbox"]) for s in ln["spans"]]})
    return out


def parse_height(t):
    m = HEIGHT_RE.match(t.strip())
    if not m:
        return None
    ft, inch = int(m.group(1)), int(m.group(2))
    frac = int(m.group(3)) / int(m.group(4)) if m.group(3) else 0
    return round(ft + (inch + frac) / 12, 3)


# ----------------------------------------------------------------- door swings (vector)

def _chain(d):
    pts = []
    for it in d["items"]:
        if it[0] != "l":
            return None
        a, b = it[1], it[2]
        if pts and math.dist(pts[-1], (a.x, a.y)) > 0.05:
            return None
        if not pts:
            pts.append((a.x, a.y))
        pts.append((b.x, b.y))
    return pts


def _bez_pts(d):
    pts = []
    for it in d["items"]:
        if it[0] == "c":
            p0, p1, p2, p3 = it[1:5]
            for i in range(9):
                t = i / 8
                a, b, c, e = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t ** 2, t ** 3
                pts.append((a * p0.x + b * p1.x + c * p2.x + e * p3.x, a * p0.y + b * p1.y + c * p2.y + e * p3.y))
        elif it[0] == "l":
            pts += [(it[1].x, it[1].y), (it[2].x, it[2].y)]
        else:
            return None
    return pts


def door_swings(page, clip, pts_per_ft, rmin=1.4, rmax=4.5):
    """Quarter-circle door swings (polyline or bezier). Returns [dict(hinge, r, ends)] in PDF points."""
    out = []
    for d in page.get_drawings():
        if not clip.intersects(d["rect"]) or d["type"] == "f":
            continue
        pts = _chain(d) if all(i[0] == "l" for i in d["items"]) else _bez_pts(d)
        if not pts or len(pts) < 5:
            continue
        P = np.array(pts)
        x, y = P[:, 0], P[:, 1]
        A = np.c_[2 * x, 2 * y, np.ones(len(x))]
        c, *_ = np.linalg.lstsq(A, x * x + y * y, rcond=None)
        cx, cy = c[0], c[1]
        r2 = c[2] + cx * cx + cy * cy
        if r2 <= 0:
            continue
        r = math.sqrt(r2)
        if not (rmin * pts_per_ft <= r <= rmax * pts_per_ft):
            continue
        if np.abs(np.hypot(x - cx, y - cy) - r).max() > 0.03 * r:
            continue
        a0 = math.atan2(y[0] - cy, x[0] - cx)
        a1 = math.atan2(y[-1] - cy, x[-1] - cx)
        sweep = abs((a1 - a0 + math.pi) % (2 * math.pi) - math.pi)
        if 70 <= math.degrees(sweep) <= 110:
            out.append({"hinge": (cx, cy), "r": r, "ends": (tuple(P[0]), tuple(P[-1]))})
    return out


# ----------------------------------------------------------------- the finder

class View:
    def __init__(self, page, bbox_pts, px_per_ft_144, title="", scale_status=None):
        self.page = page
        self.bbox = pymupdf.Rect(*bbox_pts)
        self.ppf144 = float(px_per_ft_144)
        self.title = title
        self.scale_status = scale_status
        self.zoom = WORK_PPF / self.ppf144      # work px per 144-dpi px
        self.dpi = 144 * self.zoom
        self.k = self.dpi / 72.0                 # work px per point
        self.ppf = WORK_PPF

    # coordinate helpers
    def w2s(self, x, y):
        """work px -> full-sheet px @144"""
        return ((self.bbox.x0 + x / self.k) * 2, (self.bbox.y0 + y / self.k) * 2)

    def p2w(self, x, y):
        """PDF points -> work px"""
        return ((x - self.bbox.x0) * self.k, (y - self.bbox.y0) * self.k)


def find_rooms(page, view, door_max_ft=DOOR_MAX_FT):
    """Return dict(rooms, openings, tags, flags, debug). page is not modified (a copy is redacted)."""
    texts = [t for t in text_lines(page) if view.bbox.intersects(pymupdf.Rect(t["bbox"]))]
    swings = door_swings(page, view.bbox, view.ppf144 / 2)

    # render without text
    doc = pymupdf.open()
    doc.insert_pdf(page.parent, from_page=page.number, to_page=page.number)
    pg = doc[0]
    if pg.rotation:
        pg.set_rotation(0)
    for t in texts:
        for sb in t["spans"]:
            pg.add_redact_annot(pymupdf.Rect(sb))
    pg.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_NONE,
                        text=pymupdf.PDF_REDACT_TEXT_REMOVE)
    pix = pg.get_pixmap(matrix=pymupdf.Matrix(view.k, view.k), clip=view.bbox, colorspace=pymupdf.csGRAY)
    img = np.frombuffer(pix.samples, np.uint8).reshape(pix.h, pix.w).copy()
    ppf = view.ppf

    # walls
    walls = ndi.binary_opening(img < DARK, structure=np.ones((2, 2)))
    lab, n = ndi.label(walls, structure=np.ones((3, 3)))
    centers = [view.p2w((t["bbox"][0] + t["bbox"][2]) / 2, (t["bbox"][1] + t["bbox"][3]) / 2) for t in texts]
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        hh, ww = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        ext = max(hh, ww)
        if ext < TICK_MAX_FT * ppf:
            walls[sl][lab[sl] == i] = False
        elif ext < TAGBOX_MAX_FT * ppf and any(sl[1].start <= cx <= sl[1].stop and sl[0].start <= cy <= sl[0].stop
                                                  for cx, cy in centers):
            walls[sl][lab[sl] == i] = False

    openings = []
    # door swings close their openings: hinge to the arc end that lands on a wall
    from PIL import Image, ImageDraw
    im = Image.fromarray(walls.astype(np.uint8) * 255)
    dr = ImageDraw.Draw(im)
    for d in swings:
        hx, hy = view.p2w(*d["hinge"])
        best = None
        for ex, ey in d["ends"]:
            ex, ey = view.p2w(ex, ey)
            x0, x1 = int(max(ex - 6, 0)), int(min(ex + 7, walls.shape[1]))
            y0, y1 = int(max(ey - 6, 0)), int(min(ey + 7, walls.shape[0]))
            s = int(walls[y0:y1, x0:x1].sum()) if x1 > x0 and y1 > y0 else 0
            if best is None or s > best[0]:
                best = (s, ex, ey)
        dr.line([(hx, hy), (best[1], best[2])], fill=255, width=max(3, int(0.15 * ppf)))
        a, b = view.w2s(hx, hy), view.w2s(best[1], best[2])
        openings.append({"kind": "door swing", "closed": True, "line": [round(v) for v in (*a, *b)],
                         "width_ft": round(d["r"] / (view.ppf144 / 2), 2)})
    walls = np.asarray(im) > 0

    L, T = int(door_max_ft * ppf), int(WALL_MAX_FT * ppf)

    def bridges(w, g, orient):
        VR = run_lengths(w, 0)
        br = np.zeros_like(w)
        for r in range(w.shape[0]):
            row = w[r]
            if row.sum() < 2:
                continue
            d = np.diff(row.astype(np.int8))
            starts = np.where(d == -1)[0] + 1
            ends = np.where(d == 1)[0] + 1
            j = 0
            for s in starts:
                while j < len(ends) and ends[j] <= s:
                    j += 1
                if j >= len(ends):
                    break
                e = ends[j]
                if e - s > L:
                    continue
                # one end must be the end of a wall band (a jamb), not the side of a crossing wall
                if VR[r, s - 1] <= T or VR[r, e] <= T:
                    br[r, s:e] = True
        blab, _ = ndi.label(br)
        keep = np.zeros_like(br)
        for i, sl in enumerate(ndi.find_objects(blab), 1):
            comp = blab[sl] == i
            wd = sl[1].stop - sl[1].start
            if wd < 0.75 * ppf:
                keep[sl] |= comp
                continue
            y0, y1 = max(sl[0].start - 3, 0), min(sl[0].stop + 3, g.shape[0])
            framed = (g[y0:y1, sl[1]] < FRAMED).mean(1).max() >= 0.7
            if framed:
                keep[sl] |= comp
            if wd < OPENING_MIN_FT * ppf:
                continue  # slivers and corner nicks: closed or not, not worth listing
            ys, xs = sl[0], sl[1]
            box = (xs.start, ys.start, xs.stop, ys.stop) if orient == "h" else (ys.start, xs.start, ys.stop, xs.stop)
            a, b = view.w2s(box[0], box[1]), view.w2s(box[2], box[3])
            openings.append({"kind": "framed gap" if framed else "open gap", "closed": bool(framed),
                             "box": [round(v) for v in (*a, *b)], "width_ft": round(wd / ppf, 2)})
        return keep

    bh = bridges(walls, img, "h")
    bv = bridges(walls.T, img.T, "v").T
    W = walls | bh | bv

    # hatch density (vector short strokes) for the gyp speckle
    speck = []
    for d in page.get_drawings():
        if d["type"] != "s" or not view.bbox.intersects(d["rect"]) or (d.get("width") or 0) > 0.6:
            continue
        for it in d["items"]:
            if it[0] == "l" and math.dist(it[1], it[2]) < 1.6:
                speck.append(view.p2w((it[1].x + it[2].x) / 2, (it[1].y + it[2].y) / 2))
    speck = np.array(speck).reshape(-1, 2)

    # A filled band with ceiling hatch inside is ceiling, not wall: a soffit, bulkhead or beam drawn as two
    # lines across a room (Commerce IV 2C/2D master bedrooms). Open it back up, with its own two thin lines,
    # so the room stays whole, and flag it (heads may be needed both sides).
    soffits = []
    fill = W & ~walls
    if len(speck):
        sp_in = speck[(speck[:, 0] >= 0) & (speck[:, 0] < W.shape[1]) & (speck[:, 1] >= 0) & (speck[:, 1] < W.shape[0])]
        spm = np.zeros(W.shape, np.int32)
        np.add.at(spm, (sp_in[:, 1].astype(int), sp_in[:, 0].astype(int)), 1)
        flab, nf = ndi.label(fill)
        thick = ndi.binary_opening(walls, structure=np.ones((4, 4)))
        for i, sl in enumerate(ndi.find_objects(flab), 1):
            comp = flab[sl] == i
            a_sf = comp.sum() / ppf ** 2
            if a_sf < 2:
                continue
            hh, ww = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
            if max(hh, ww) <= L or min(hh, ww) > 1.5 * ppf:
                continue  # door-width bands stay closed (doors count as walls), wide bands aren't a soffit line pair
            dens = spm[sl][comp].sum() / a_sf * (view.ppf144 / 36.0) ** 2
            if dens < 3:
                continue
            y0, y1 = max(sl[0].start - 4, 0), min(sl[0].stop + 4, W.shape[0])
            x0, x1 = max(sl[1].start - 4, 0), min(sl[1].stop + 4, W.shape[1])
            near = np.zeros(W.shape, bool)
            near[sl][comp] = True
            near[y0:y1, x0:x1] = ndi.binary_dilation(near[y0:y1, x0:x1], iterations=4)
            W[near & (fill | (walls & ~thick))] = False
            soffits.append({"mask_slice": (slice(y0, y1), slice(x0, x1)), "width_ft": round(min(hh, ww) / ppf, 1),
                            "length_ft": round(max(hh, ww) / ppf, 1)})
    free = ndi.binary_opening(~W, structure=np.ones((int(SLOT_FT * ppf),) * 2))
    rlab, nr = ndi.label(free)
    H, Wd = free.shape
    border = set(np.unique(np.r_[rlab[0], rlab[-1], rlab[:, 0], rlab[:, -1]]).tolist())

    # tags
    tags = []
    for t in texts:
        s = t["text"].strip()
        if not ROOM_NO_RE.match(s) or CEIL_TYPE_RE.match(s):
            continue
        bx = t["bbox"]
        cx, cy = (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2
        above = sorted([(o["bbox"][1], o["text"].strip()) for o in texts
                        if abs((o["bbox"][0] + o["bbox"][2]) / 2 - cx) < 35 and 0 < cy - (o["bbox"][1] + o["bbox"][3]) / 2 < 28
                        and NAME_RE.match(o["text"].strip()) and not ROOM_NO_RE.match(o["text"].strip())
                        and not CEIL_TYPE_RE.match(o["text"].strip())])
        name = " ".join(x for _, x in above[-2:])
        if SHEET_REF_RE.match(s) and not name:
            continue  # sheet number or section/detail reference, not a room
        wx, wy = view.p2w(cx, cy)
        tags.append({"number": s, "name": name, "at": [round(v) for v in view.w2s(wx, wy)], "_w": (wx, wy)})

    def region_at(wx, wy, r=int(0.6 * WORK_PPF)):
        x, y = int(wx), int(wy)
        v = rlab[max(y - r, 0):y + r + 1, max(x - r, 0):x + r + 1]
        v = v[v > 0]
        return int(np.bincount(v).argmax()) if len(v) else 0

    for t in tags:
        t["region"] = region_at(*t["_w"])

    # A tagged room that runs out to the edge of the view leaked through an opening the wall pass missed
    # (a unit entry door drawn light on the RCP, a wide cased opening). Pinch it at its narrowest neck:
    # open the leaked space with a disc (distance transform), keep the piece under the tag, give the
    # corners it lost back by nearest piece, and stop as soon as it no longer touches the edge. Flagged for a look.
    pinched = {}
    nxt = nr
    for t in tags:
        L0 = t["region"]
        if L0 not in border or not L0:
            continue
        leak = rlab == L0
        dist = ndi.distance_transform_edt(leak)
        x, y = int(t["_w"][0]), int(t["_w"][1])
        for dia_ft in PINCH_FT:
            rad = dia_ft * ppf / 2
            core = dist > rad
            cl, _ = ndi.label(core)
            v = cl[max(y - 20, 0):y + 21, max(x - 20, 0):x + 21]
            v = v[v > 0]
            if not len(v):
                break  # the tag sits in a spot narrower than the disc
            mine = np.bincount(v).argmax()
            # opened pieces (disc-rounded), then every leftover corner pixel goes to the nearest piece, so the
            # room keeps its square corners and the cut lands in the neck
            opened = (ndi.distance_transform_edt(cl == 0) <= rad + 1) & leak
            ol = np.where(opened, cl, 0)
            _, (iy, ix) = ndi.distance_transform_edt(ol == 0, return_indices=True)
            near = ol[iy, ix]
            pl, _ = ndi.label((near == mine) & leak)
            cy0, cx0 = np.argwhere(cl == mine)[0]
            piece = pl == pl[cy0, cx0]
            if piece[0].any() or piece[-1].any() or piece[:, 0].any() or piece[:, -1].any():
                continue
            nxt += 1
            rlab[piece] = nxt
            pinched[nxt] = dia_ft
            for t2 in tags:
                if t2["region"] == L0 and piece[int(t2["_w"][1]), int(t2["_w"][0])]:
                    t2["region"] = nxt
            break
    nr = nxt

    # ceiling tags: "GYP-1  9' - 0"" - a type, with its height beside it (right of it on the same row).
    # A height with no type beside it is a dimension string, not a ceiling height.
    def _c(bx):
        return (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2

    ceil_texts = []
    for t in texts:
        s = t["text"].strip()
        parts = s.split()
        typ = next((p for p in parts if CEIL_TYPE_RE.match(p)), None)
        if not typ:
            continue
        hgt = parse_height(" ".join(parts[1:])) if len(parts) > 1 else None
        bx = t["bbox"]
        th = bx[3] - bx[1]
        if hgt is None:
            for o in texts:
                ob = o["bbox"]
                same_row = abs(_c(ob)[1] - _c(bx)[1]) < 0.5 * th and 0 <= ob[0] - bx[2] < 4 * th
                if same_row and parse_height(o["text"].strip()):
                    hgt = parse_height(o["text"].strip())
                    break
        ceil_texts.append({"type": typ, "height_ft": hgt, "_w": view.p2w(*_c(bx))})


    from sheetscan.tilegrid import find_grids  # noqa: E402 (path set by the CLI)

    rooms = []
    for i in range(1, nr + 1):
        if i in border:
            continue
        m = rlab == i
        area = m.sum() / ppf ** 2
        if area < MIN_ROOM_SF:
            continue
        m = ndi.binary_fill_holes(m)
        clear_sf = m.sum() / ppf ** 2
        # heavy, not light: grow into the walls around it, about to the wall centerline. Only into wall pixels,
        # so it never reaches across a wall into the next room.
        m = m | ((ndi.distance_transform_edt(~m) <= GROW_FT * ppf) & W)
        area = m.sum() / ppf ** 2
        sl = ndi.find_objects(m.astype(int))[0]
        my = [t for t in tags if t["region"] == i]
        names = [t["name"] for t in my if t["name"]]
        nums = [t["number"] for t in my]
        # ceiling evidence
        cts = [c for c in ceil_texts if 0 <= int(c["_w"][1]) < H and 0 <= int(c["_w"][0]) < Wd
               and m[int(c["_w"][1]), int(c["_w"][0])]]
        types = sorted({c["type"] for c in cts if c["type"]})
        heights = sorted({c["height_ft"] for c in cts if c["height_ft"]})
        sp = 0
        if len(speck):
            inside = (speck[:, 0] >= 0) & (speck[:, 0] < Wd) & (speck[:, 1] >= 0) & (speck[:, 1] < H)
            s2 = speck[inside].astype(int)
            sp = int(m[s2[:, 1], s2[:, 0]].sum())
        sp_density = sp / max(area, 1e-6) * (view.ppf144 / 36.0) ** 2  # per sf, normalised to 1/4" paper
        x0p, y0p = view.bbox.x0 + sl[1].start / view.k, view.bbox.y0 + sl[0].start / view.k
        x1p, y1p = view.bbox.x0 + sl[1].stop / view.k, view.bbox.y0 + sl[0].stop / view.k
        grids = find_grids(page, pymupdf.Rect(x0p, y0p, x1p, y1p)) if area >= 16 else []
        act = None
        if grids:
            mod_ft = np.median([g["module_pts"] for g in grids]) / (view.ppf144 / 2)
            act = {"module_ft": round(float(mod_ft), 2), "shapes": sorted({g["shape"] for g in grids})}
        finish = []
        if sp_density >= 3:
            finish.append("GYP (speckle hatch)")
        if act and abs(act["module_ft"] - 2) < 0.1:
            finish.append("ACT 2x4" if "2:1" in act["shapes"] else "ACT 2x2")
        flags = []
        if not finish and not types:
            flags.append("ceiling not shown (no tag, hatch or grid): confirm ceiling type")
        if len(heights) > 1:
            flags.append(f"more than one ceiling height {heights}: soffit, cloud or bulkhead - check sections")
        if types and finish and not any(ty.startswith(("GYP", "GWB")) for ty in types) and finish[0].startswith("GYP"):
            flags.append(f"tag says {types} but hatch reads gyp: check")
        if any(ty.startswith(("OPN", "EXP", "OTD")) for ty in types):
            flags.append("open to structure: heads at the deck, check obstructions")
        if any(ty.startswith("SOF") for ty in types):
            flags.append("soffit ceiling type in this room")
        label = " / ".join(dict.fromkeys(names)) if names else ""
        if not nums:
            flags.append("untagged space")
        for so in soffits:
            if m[so["mask_slice"]].any():
                flags.append(f"soffit or beam band across the room ({so['width_ft']:g} ft wide, {so['length_ft']:g} ft "
                             "long, hatched, not a wall): check depth on the sections - heads both sides if it obstructs")
        if i in pinched:
            flags.append(f"ran out of the view through an opening the wall pass missed; cut off at a "
                         f"{pinched[i]:g} ft neck: check this outline against the sheet")
        up = label.upper()
        if len(names) > 1:
            if any(re.search(r"\bVEST(IBULE)?\b|\bVEST\.", n.upper()) for n in names):
                flags.append("vestibule merged with another space: vestibules are normally behind a door - find "
                             "the door on the floor plan and split here if there is one (Rod, Dec 14)")
            if any(re.search(r"\bDEN\b", n.upper()) for n in names):
                flags.append("den open to the next space: one space, head spacing governs unless the floor plan "
                             "shows a door (Rod, Dec 14)")
        if any(wd in up for wd in FREEZE_WORDS):
            flags.append("possible freeze area (name): dry heads or other protection? check envelope")
        rects = to_rects(m, ppf)
        rooms.append({
            "id": len(rooms) + 1,
            "name": label or f"UNTAGGED {len(rooms) + 1}",
            "numbers": nums,
            "area_sf": round(float(area), 1),
            "clear_sf": round(float(clear_sf), 1),
            "ceiling": {"types": types, "heights_ft": heights, "finish": finish,
                        "hatch_strokes_per_sf": round(sp_density, 1), "tile_grid": act},
            "small_room": any(wd in up.split() or wd in up for wd in SMALL_WORDS),
            "rects": [[round(v) for v in (*view.w2s(a, b), *view.w2s(c, d))] for a, b, c, d in rects],
            "flags": flags,
            "_label": i,
        })

    # tags that missed every room
    orphan = [t for t in tags if not any(r["_label"] == t["region"] for r in rooms)]
    flags = []
    if not tags:
        flags.append("no room tags on this view (look for them on the floor plan or a typical-unit sheet): "
                     "every space below is UNTAGGED - name and check each one")
    for t in orphan:
        flags.append(f"room tag {t['number']} {t['name']} did not land in a closed room: open to outside or "
                     "a wall gap - check the outline")
    nopen = sum(1 for o in openings if o["kind"] == "open gap")
    nclosed = sum(1 for o in openings if o["closed"])
    for t in tags:
        t.pop("_w", None)
    return {"rooms": rooms, "openings": openings, "tags": tags, "flags": flags,
            "summary": {"rooms": len(rooms), "closed_openings": nclosed, "open_gaps": nopen},
            "_debug": {"img": img, "walls": W, "labels": rlab}}


def to_rects(mask, ppf, cell_ft=0.25, keep_frac=0.985):
    """Mask -> a few axis-aligned rectangles (work px). Greedy largest rectangle on a 3 in. grid."""
    c = max(1, int(round(cell_ft * ppf)))
    h, w = mask.shape
    H2, W2 = (h + c - 1) // c, (w + c - 1) // c
    pad = np.zeros((H2 * c, W2 * c), bool)
    pad[:h, :w] = mask
    g = pad.reshape(H2, c, W2, c).mean((1, 3)) >= 0.5
    total = g.sum()
    rects = []
    while g.sum() > (1 - keep_frac) * total:
        best = _max_rect(g)
        if best is None:
            break
        area, (r0, c0, r1, c1) = best
        if area * (cell_ft ** 2) < 1.0 and rects:
            break
        rects.append((c0 * c, r0 * c, (c1 + 1) * c, (r1 + 1) * c))
        g[r0:r1 + 1, c0:c1 + 1] = False
    return rects


def _max_rect(g):
    """Largest all-True rectangle. Returns (area, (r0, c0, r1, c1)) or None."""
    H, W = g.shape
    hist = np.zeros(W, int)
    best = None
    for r in range(H):
        hist = np.where(g[r], hist + 1, 0)
        stack = []
        for cidx in range(W + 1):
            hgt = hist[cidx] if cidx < W else 0
            start = cidx
            while stack and stack[-1][1] >= hgt:
                s, sh = stack.pop()
                area = sh * (cidx - s)
                if sh and (best is None or area > best[0]):
                    best = (area, (r - sh + 1, s, r, cidx - 1))
                start = s
            stack.append((start, hgt))
    return best
