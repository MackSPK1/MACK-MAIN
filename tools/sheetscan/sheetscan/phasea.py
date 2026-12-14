"""Phase A extras for the Bid Checker (Rod, Dec 13-14, 2026).

Reads a bid set (architectural, civil, plumbing, code sheets) and pulls, with evidence:
  1. backflow preventer: size, type, where it is; fire service vs domestic
  2. stairs: named stairs, levels, the standpipes that implies (NFPA 14 / IBC 905); standpipe/FDC/hose valve notes
  3. riser size: every fire riser / fire service / sprinkler main size, with the words around it
  4. incoming main: fire service and water main sizes and source off the civil/utility sheets; who provides it
  5. freeze / dry check: where the roof insulation is (above deck = wet OK; at the ceiling / vented attic = dry
     likely) and the exposed areas that need dry heads (canopies, balconies, garages, docks ...)

Every finding carries its evidence: sheet number, page, the text found and where it is (PDF points, origin
top-left, page in its stored layout). Nothing here is a ruling: it's a flag list for Rod, ranked, with the weak
hits kept visible below the strong ones.

Text comes from the PDF (vector). Sheets with no text layer, and civil sheets whose labels are usually drawn as
linework (SHX fonts), are also read with Tesseract OCR when it is installed. Deps: pymupdf, numpy, stdlib.
"""
import argparse
import concurrent.futures
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from bisect import bisect_left

import pymupdf

from . import __version__

try:  # same sheet-number pattern Sheet Scan uses
    from .cli import SHEET_NO_RE
except Exception:  # pragma: no cover - keep working if cli.py is mid-edit
    SHEET_NO_RE = re.compile(r"^[A-Z]{1,3}[- .]?\d{1,3}(\.\d{1,2})?[A-Z]?$")


# ======================================================================== text in

QUOTE_MAP = str.maketrans({"“": '"', "”": '"', "″": '"', "‶": '"', "‘": "'",
                           "’": "'", "′": "'", "´": "'", "–": "-", "—": "-",
                           "‐": "-", "‑": "-", " ": " ", "ø": "Ø", "⌀": "Ø"})


def norm(s):
    """Upper case, straight quotes, single spaces. OCR reads inch marks as degree signs: 8° -> 8"."""
    s = s.translate(QUOTE_MAP).upper()
    s = re.sub(r"(?<=\d)\s?[°º]", '"', s)
    s = re.sub(r"(?<=\d)''", '"', s)
    return re.sub(r"\s+", " ", s).strip()


def _vector_lines(page):
    out = []
    d = page.get_text("dict", flags=pymupdf.TEXT_PRESERVE_WHITESPACE)
    for b in d["blocks"]:
        if b.get("type") != 0:
            continue
        for ln in b["lines"]:
            raw = "".join(s["text"] for s in ln["spans"])
            t = norm(raw)
            if not t:
                continue
            size = max(s["size"] for s in ln["spans"])
            out.append({"text": t, "bbox": [round(v, 1) for v in ln["bbox"]],
                        "dir": (round(ln["dir"][0], 3), round(ln["dir"][1], 3)), "size": round(size, 2),
                        "src": "vector"})
    return out


def have_tesseract():
    return shutil.which("tesseract") is not None


def _tess_tsv(png, psm):
    env = dict(os.environ, OMP_THREAD_LIMIT="1")
    r = subprocess.run(["tesseract", png, "stdout", "--psm", str(psm), "tsv"], capture_output=True, text=True,
                       timeout=900, env=env)
    rows = r.stdout.splitlines()
    if not rows:
        return []
    hdr = rows[0].split("\t")
    words = []
    for ln in rows[1:]:
        f = ln.split("\t")
        if len(f) != len(hdr):
            continue
        w = dict(zip(hdr, f))
        if w.get("text", "").strip() and float(w.get("conf", -1)) >= 30:
            words.append(w)
    return words


def ocr_lines(page, dpi=None, tile_px=2400, overlap_px=160, workers=None, psm=11, rotations=(0,),
              target_px=7200):
    """OCR the page in overlapping tiles, in parallel. Returns text lines in sheet points (same shape as the
    vector lines, src='ocr', conf). rotations: 0 = horizontal text; 90 = vertical text reading bottom-to-top
    (the usual CAD vertical text). Labels at other angles are not read."""
    if not have_tesseract():
        return None
    W, H = page.rect.width, page.rect.height
    if dpi is None:  # default ~7200 px on the long side: 200 dpi on a 36 x 24 sheet, 600 on 11 x 8.5
        dpi = int(max(150, min(600, target_px / (max(W, H) / 72.0))))
    s = 72.0 / dpi
    tw, ov = tile_px * s, overlap_px * s
    clips = []
    y = 0.0
    while y < H - 1:
        x = 0.0
        while x < W - 1:
            clips.append(pymupdf.Rect(x, y, min(W, x + tw), min(H, y + tw)))
            x += tw - ov
        y += tw - ov
    import numpy as np
    out = []
    with tempfile.TemporaryDirectory() as td:
        jobs = []
        for i, c in enumerate(clips):
            pix = page.get_pixmap(dpi=dpi, clip=c, colorspace=pymupdf.csGRAY, alpha=False)
            a = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.stride)[:, :pix.width]
            if (a[::7, ::7] < 128).sum() < 3:  # blank tile
                continue
            for rot in rotations:
                b = np.ascontiguousarray(np.rot90(a, k=-1)) if rot == 90 else np.ascontiguousarray(a)
                fn = os.path.join(td, f"t{i}_{rot}.png")
                pymupdf.Pixmap(pymupdf.csGRAY, b.shape[1], b.shape[0], b.tobytes(), False).save(fn)
                jobs.append((c, rot, a.shape[0], fn))
        n = workers or max(1, min(8, os.cpu_count() or 1))
        with concurrent.futures.ThreadPoolExecutor(n) as ex:
            results = list(ex.map(lambda j: (j[0], j[1], j[2], _tess_tsv(j[3], psm)), jobs))
    for c, rot, h_px, words in results:
        lines = {}
        for w in words:
            lines.setdefault((w["block_num"], w["par_num"], w["line_num"]), []).append(w)
        for ws in lines.values():
            ws.sort(key=lambda w: int(w["left"]))
            x0 = min(int(w["left"]) for w in ws)
            y0 = min(int(w["top"]) for w in ws)
            x1 = max(int(w["left"]) + int(w["width"]) for w in ws)
            y1 = max(int(w["top"]) + int(w["height"]) for w in ws)
            t = norm(" ".join(w["text"] for w in ws))
            conf = sum(float(w["conf"]) for w in ws) / len(ws)
            if len(re.sub(r"[^A-Z0-9]", "", t)) < 2:
                continue
            if rot == 90:
                if conf < 60 or not re.search(r"[A-Z]{3,}", t):
                    continue
                # rotated image (clockwise) -> tile: x = row, y = h - 1 - col
                bx0, bx1, by0, by1 = y0, y1, h_px - 1 - x1, h_px - 1 - x0
                size, d = (x1 - x0) and (y1 - y0) * s, (0.0, -1.0)
            else:
                bx0, bx1, by0, by1 = x0, x1, y0, y1
                size, d = (y1 - y0) * s, (1.0, 0.0)
            out.append({"text": t, "bbox": [round(c.x0 + bx0 * s, 1), round(c.y0 + by0 * s, 1),
                                            round(c.x0 + bx1 * s, 1), round(c.y0 + by1 * s, 1)],
                        "dir": d, "size": round(size, 2), "src": "ocr", "conf": round(conf, 1)})
    return _dedupe_ocr(out)


def _dedupe_ocr(out):
    """Tiles and passes overlap: keep the better read where two lines sit on the same spot."""
    out = sorted(out, key=lambda t: (-(t["conf"] // 10), -len(t["text"])))
    kept = []
    for t in out:
        if any(_inside(t["bbox"], k["bbox"]) > 0.6 or _inside(k["bbox"], t["bbox"]) > 0.6 for k in kept):
            continue
        kept.append(t)
    return kept


def ocr_page(page, civil=False):
    """One pass for ordinary sheets; civil sheets (thin SHX labels, vertical street labels) get a 300 dpi pass
    with vertical text plus a 200 dpi pass, merged: OCR reads thin italic text differently at each scale."""
    if not civil:
        return ocr_lines(page)
    a = ocr_lines(page, rotations=(0, 90), target_px=10800)
    b = ocr_lines(page, target_px=7200, tile_px=2000)
    return _dedupe_ocr(a + b)


def _inside(a, b):
    """Share of box a's area that lies inside box b."""
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    area = max(1e-6, (a[2] - a[0]) * (a[3] - a[1]))
    return ix * iy / area


def merge_ocr(vec, ocr):
    """Add OCR lines that don't sit on vector text (vector wins where both read the same spot)."""
    out = list(vec)
    for t in ocr:
        if any(_inside(t["bbox"], v["bbox"]) > 0.4 for v in vec):
            continue
        out.append(t)
    return out


# ======================================================================== sheet identity

DISCIPLINE = [("FP", "fire protection"), ("FA", "fire alarm"), ("C", "civil"), ("L", "landscape"),
              ("G", "general / code"), ("A", "architectural"), ("S", "structural"), ("P", "plumbing"),
              ("M", "mechanical"), ("E", "electrical"), ("T", "technology"), ("Q", "equipment")]


def sheet_id(lines, W, H, filename):
    """Sheet number from the title block (biggest sheet-number-looking text, right or bottom strip, bonus when
    it matches the file name); falls back to the file name."""
    stem = os.path.splitext(os.path.basename(filename))[0].upper()
    stem_key = re.sub(r"[^A-Z0-9]", "", stem)
    best = None
    for t in lines:
        s = t["text"].strip()
        if not SHEET_NO_RE.match(s) or t["dir"] != (1.0, 0.0):
            continue
        x0, y0, x1, y1 = t["bbox"]
        in_tb = x0 > 0.80 * W or y0 > 0.86 * H
        key = re.sub(r"[^A-Z0-9]", "", s)
        score = t["size"] * (3 if in_tb else 1) * (2 if key and key in stem_key else 1)
        if best is None or score > best[0]:
            best = (score, s, in_tb)
    if best and best[2]:
        return best[1], "title block"
    m = re.search(r"([A-Z]{1,3}[- .]?\d{1,3}(?:\.\d{1,2})?[A-Z]?)", stem)
    if m:
        return m.group(1), "file name"
    return (best[1], "text") if best else (stem, "file name")


def discipline(sheet_no):
    s = (sheet_no or "").upper()
    for p, name in DISCIPLINE:
        if s.startswith(p) and (len(s) == len(p) or not s[len(p)].isalpha() or p == "C"):
            return p, name
    return "?", "unknown"


# ======================================================================== paragraphs

NOTE_START = re.compile(r"^(?:\d{1,2}|[A-Z])[.)]\s")


def _frame(t):
    dx, dy = t["dir"]
    x0, y0, x1, y1 = t["bbox"]
    us = [x * dx + y * dy for x in (x0, x1) for y in (y0, y1)]
    vs = [-x * dy + y * dx for x in (x0, x1) for y in (y0, y1)]
    return min(us), max(us), min(vs), max(vs)


def paragraphs(lines):
    """Join lines into paragraphs: same direction, similar size, next line just below and overlapping.
    A new numbered note ('3. ', 'B) ') starts a new paragraph. Returns list of dicts with text and line spans."""
    by_dir = {}
    for i, t in enumerate(lines):
        by_dir.setdefault(t["dir"], []).append(i)
    succ, pred = {}, {}
    for d, idx in by_dir.items():
        fr = {i: _frame(lines[i]) for i in idx}
        order = sorted(idx, key=lambda i: fr[i][2])
        v0s = [fr[i][2] for i in order]
        for a in order:
            ua0, ua1, va0, va1 = fr[a]
            ha = max(1.0, min(va1 - va0, lines[a]["size"] * 1.3))
            lo = bisect_left(v0s, va1 - 0.35 * ha)
            best = None
            for k in range(lo, len(order)):
                b = order[k]
                if v0s[k] > va1 + 0.9 * ha:
                    break
                if b == a:
                    continue
                ub0, ub1, vb0, vb1 = fr[b]
                if vb0 < va0 + 0.5 * ha:  # same row, not the next line
                    continue
                sa, sb = lines[a]["size"], lines[b]["size"]
                if not (0.75 <= sa / max(sb, 0.1) <= 1.33):
                    continue
                overl = min(ua1, ub1) - max(ua0, ub0)
                if overl <= 0 and abs(ua0 - ub0) > 2 * ha:
                    continue
                if NOTE_START.match(lines[b]["text"]):
                    continue
                gap = vb0 - va1
                if best is None or gap < best[0] or (gap == best[0] and abs(ua0 - ub0) < best[2]):
                    best = (gap, b, abs(ua0 - ub0))
            if best is not None:
                b = best[1]
                if b in pred:  # keep the closer predecessor
                    pa = pred[b]
                    if (fr[b][2] - fr[pa][3]) <= best[0]:
                        continue
                    del succ[pa]
                succ[a], pred[b] = b, a
    paras = []
    for i in range(len(lines)):
        if i in pred:
            continue
        chain = [i]
        while chain[-1] in succ and len(chain) < 40:
            chain.append(succ[chain[-1]])
        text, spans = "", []
        for j in chain:
            t = lines[j]["text"]
            if text and re.search(r"[A-Z]-$", text) and not re.search(r"\d-$", text):
                text = text[:-1]  # INSU- / LATION
            elif text:
                text += " "
            spans.append((len(text), len(text) + len(t), j))
            text += t
        bb = [min(lines[j]["bbox"][0] for j in chain), min(lines[j]["bbox"][1] for j in chain),
              max(lines[j]["bbox"][2] for j in chain), max(lines[j]["bbox"][3] for j in chain)]
        nw = sorted(len(lines[j]["text"].split()) for j in chain)
        is_list = len(chain) >= 5 and nw[len(nw) // 2] <= 4  # abbreviation / legend column, not sentences
        paras.append({"text": text, "spans": spans, "lines": chain, "bbox": bb, "is_list": is_list,
                      "size": max(lines[j]["size"] for j in chain),
                      "src": "ocr" if any(lines[j]["src"] == "ocr" for j in chain) else "vector",
                      "dir": lines[chain[0]]["dir"],
                      "conf": min((lines[j].get("conf", 100) for j in chain), default=100)})
    return paras


# ======================================================================== sheet object

PLAN_TITLE = re.compile(r"^(?:OVERALL |ENLARGED |PARTIAL |TYPICAL |EXISTING |NEW |DEMO(?:LITION)? )*"
                        r"(?:BASEMENT|LOWER LEVEL|GARAGE(?: LEVEL)?|GROUND|\d{1,2}(?:ST|ND|RD|TH)|LEVEL \d{1,2}|"
                        r"FLOOR \d{1,2}|PENTHOUSE|MEZZANINE|ROOF)\b[A-Z0-9 ,&-]{0,30}\bPLAN\b[A-Z0-9 ,&-]{0,40}$")


class Sheet:
    def __init__(self, path, pno, page, lines, method, notes):
        self.file = os.path.basename(path)
        self.path = path
        self.page = pno + 1
        self.W, self.H = page.rect.width, page.rect.height
        self.lines = lines
        self.method = method
        self.notes = notes
        self.number, self.number_from = sheet_id(lines, self.W, self.H, path)
        self.disc, self.disc_name = discipline(self.number)
        if self.disc == "?":
            self.disc, self.disc_name = discipline(os.path.splitext(self.file)[0].upper())
        self.paras = paragraphs(lines)
        sizes = sorted(p["size"] for p in self.paras) or [1.0]
        self.med_size = sizes[len(sizes) // 2]
        self.titles = [p for p in self.paras if (p["size"] >= 1.25 * self.med_size or PLAN_TITLE.match(p["text"]))
                       and 6 <= len(p["text"]) <= 90
                       and len(p["lines"]) <= 2 and p["dir"] == (1.0, 0.0) and not re.search(r"\bSEE\b|\(", p["text"])
                       and re.search(r"PLAN|SECTION|DETAIL|ELEVATION|DIAGRAM|SCHEDULE|LEGEND|NOTES|"
                                     r"ABBREVIATIONS|SYMBOLS", p["text"])]
        self.sheet_title = self._sheet_title()

    def _sheet_title(self):
        """Largest text in the title block that isn't the sheet number or the project/firm name."""
        cands = [p for p in self.paras if (p["bbox"][0] > 0.80 * self.W or p["bbox"][1] > 0.86 * self.H)
                 and re.search(r"PLAN|SECTION|DETAIL|ELEVATION|SCHEDULE|NOTES|CODE|TITLE|COVER|ISOMETRIC|"
                               r"RISER|LEGEND|WALL TYPES|UTILITY|DEMOLITION|GENERAL", p["text"])
                 and len(p["text"]) < 70]
        cands.sort(key=lambda p: -p["size"])
        return cands[0]["text"] if cands else ""

    def near(self, bbox, radius, exclude=None):
        """Paragraphs whose box is within radius (points) of bbox, nearest first."""
        out = []
        for p in self.paras:
            if p is exclude:
                continue
            d = _box_dist(bbox, p["bbox"])
            if d <= radius:
                out.append((d, p))
        out.sort(key=lambda x: x[0])
        return out

    def view_of(self, bbox):
        """Nearest view title (big PLAN / SECTION / DETAIL text) below or beside the hit, else nearest."""
        best = None
        cx = (bbox[0] + bbox[2]) / 2
        win = 0.45 * self.W
        for p in self.titles:
            b = p["bbox"]
            if b[1] >= bbox[1] - 2 and b[0] - win <= cx <= b[2] + win:  # titles sit below their view
                d = (b[1] - bbox[3]) + 0.5 * max(0.0, b[0] - cx, cx - b[2])
            else:
                d = 4 * _box_dist(bbox, b) + 0.5 * self.H
            if best is None or d < best[0]:
                best = (d, p)
        return best[1]["text"][:90] if best and best[0] < 0.9 * self.H else ""


def _box_dist(a, b):
    dx = max(0.0, max(a[0], b[0]) - min(a[2], b[2]))
    dy = max(0.0, max(a[1], b[1]) - min(a[3], b[3]))
    return (dx * dx + dy * dy) ** 0.5


def load_sheets(paths, ocr="auto", log=print):
    sheets = []
    for path in paths:
        try:
            doc = pymupdf.open(path)
        except Exception as e:  # noqa: BLE001
            log(f"  skip {path}: {e}")
            continue
        for pno in range(doc.page_count):
            page = doc[pno]
            if page.rotation:
                page.set_rotation(0)
            t0 = time.time()
            vec = _vector_lines(page)
            W, H = page.rect.width, page.rect.height
            chars = sum(len(t["text"]) for t in vec)
            img = 0.0
            for info in page.get_image_info():
                x0, y0, x1, y1 = info["bbox"]
                img += max(0, min(x1, W) - max(x0, 0)) * max(0, min(y1, H) - max(y0, 0))
            img /= (W * H)
            num, _ = sheet_id(vec, W, H, path)
            disc, _ = discipline(num)
            if disc == "?":
                disc, _ = discipline(os.path.splitext(os.path.basename(path))[0].upper())
            notes, why = [], None
            if chars < 200:
                why = f"only {chars} characters of text on the page (text drawn as linework or a scan)"
            elif img > 0.5:
                why = f"images cover {img:.0%} of the page (scan or pasted detail)"
            elif disc == "C" and len(vec) < 800:
                why = "civil sheet: labels are usually drawn as linework (SHX) and don't come out as text"
            method = "vector"
            want = ocr == "all" or (ocr == "auto" and why)
            if want:
                if have_tesseract():
                    o = ocr_page(page, civil=disc == "C" or chars < 200)
                    vec = merge_ocr(vec, o) if chars >= 200 else o + vec
                    method = "vector+ocr" if chars >= 200 else "ocr"
                    notes.append(f"OCR read {len(o)} text lines ({why or 'all sheets requested'}). OCR text can "
                                 f"be misread; check the quotes against the sheet. Labels at an angle are not read.")
                else:
                    notes.append(f"NOT FULLY READ: {why}. Tesseract isn't installed, so this sheet needs a look "
                                 f"by eye (or install tesseract-ocr and rerun).")
                    method = "vector (partial)"
            elif why:
                notes.append(f"Possibly not fully read: {why}. Rerun with --ocr auto/all.")
                method = "vector (partial)"
            s = Sheet(path, pno, page, vec, method, notes)
            log(f"  {s.file} p{s.page}: {s.number} ({s.disc_name}) {method}, {len(vec)} lines, "
                f"{time.time() - t0:.1f} s")
            sheets.append(s)
    return sheets


# ======================================================================== shared matching helpers

SIZE_RE = re.compile(
    r"(?<![\d/.'])(\d{1,2}(?:\s?-\s?\d/\d|\s\d/\d)?|\d/\d)\s?(?:\"|IN\.?(?![A-Z])|INCH(?:ES)?\b|-INCH\b)"
    r"|(?<![\d.])(\d{2,3})\s?MM\b"
    r"|Ø\s?(\d{1,2}(?:-\d/\d)?)\b|\b(\d{1,2})\s?Ø")
MM = {50: 2, 65: 2.5, 80: 3, 100: 4, 125: 5, 150: 6, 200: 8, 250: 10, 300: 12, 350: 14, 400: 16}


def _frac(s):
    s = s.replace(" - ", "-").replace(" -", "-").replace("- ", "-")
    m = re.match(r"^(\d+)(?:[- ](\d)/(\d))?$", s)
    if m:
        v = float(m.group(1))
        if m.group(2):
            v += int(m.group(2)) / int(m.group(3))
        return v
    m = re.match(r"^(\d)/(\d)$", s)
    return int(m.group(1)) / int(m.group(2)) if m else None


def fmt_in(v):
    whole = int(v)
    rem = v - whole
    for f, s in ((0.25, "1/4"), (0.5, "1/2"), (0.75, "3/4")):
        if abs(rem - f) < 0.01:
            return f'{whole}-{s}"' if whole else f'{s}"'
    return f'{whole}"' if abs(rem) < 0.01 else f'{v:g}"'


def sizes_in(text, lo=0.5, hi=48):
    """Pipe-size candidates in text -> [(inches, label, start, end)]. Skips feet-inch dimensions (10'-6")."""
    out = []
    for m in SIZE_RE.finditer(text):
        before = text[max(0, m.start() - 4):m.start()]
        if re.search(r"'\s?-?\s?$", before):
            continue
        if m.group(1):
            v = _frac(m.group(1))
        elif m.group(2):
            mm = int(m.group(2))
            v = MM.get(mm, round(mm / 25.4 * 4) / 4)
        else:
            v = _frac(m.group(3) or m.group(4))
        if v is None or not (lo <= v <= hi):
            continue
        out.append((v, fmt_in(v), m.start(), m.end()))
    return out


STD_SIZES = {0.75, 1, 1.25, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10, 12, 14, 16, 18, 20, 24, 30, 36, 42, 48}


def odd_size(label):
    """True when a size isn't a standard pipe size (often an OCR misread, e.g. 38" for 3")."""
    v = _frac(label.strip('"').replace("-", " ")) if label else None
    return v is not None and v not in STD_SIZES


def snippet(para, start, end, pad=90):
    """Words around a match, snapped to word edges, plus the box of the lines it touches."""
    t = para["text"]
    if para.get("is_list"):  # abbreviation column: just the line(s) the match is on
        sp = [(s0, e0) for (s0, e0, _) in para["spans"] if e0 > start and s0 < end]
        a, b = sp[0][0], sp[-1][1]
        return t[a:b], para_bbox(para, a, b)
    a, b = max(0, start - pad), min(len(t), end + pad)
    while a > 0 and t[a - 1] != " ":
        a -= 1
    while b < len(t) and t[b] != " ":
        b += 1
    s = ("..." if a > 0 else "") + t[a:b].strip() + ("..." if b < len(t) else "")
    return s, para_bbox(para, a, b)


def para_bbox(para, a, b, lines=None):
    idx = [j for (s, e, j) in para["spans"] if e > a and s < b] or [para["spans"][0][2]]
    return idx


def evidence(sheet, para, start, end, pad=90, extra=None):
    s, idx = snippet(para, start, end, pad)
    bb = [min(sheet.lines[j]["bbox"][0] for j in idx), min(sheet.lines[j]["bbox"][1] for j in idx),
          max(sheet.lines[j]["bbox"][2] for j in idx), max(sheet.lines[j]["bbox"][3] for j in idx)]
    ev = {"sheet": sheet.number, "file": sheet.file, "page": sheet.page, "text": s,
          "match": para["text"][start:end], "bbox_pts": [round(v, 1) for v in bb],
          "source": para["src"]}
    if para["src"] == "ocr":
        ev["ocr_conf"] = para["conf"]
    v = sheet.view_of(bb)
    if v:
        ev["view"] = v
    if extra:
        ev.update(extra)
    return ev


def cite(ev):
    s = f"{ev['sheet']} p{ev['page']}"
    if ev.get("view"):
        s += f", {ev['view'][:60]}"
    s += f" @({ev['bbox_pts'][0]:.0f},{ev['bbox_pts'][1]:.0f})"
    if ev["source"] == "ocr":
        s += f" [OCR {ev.get('ocr_conf', 0):.0f}%]"
    return s


def is_legend(sheet, para, start, end):
    """Abbreviation list / legend line: short, no size, the term plus its spelled-out meaning (or under an
    ABBREVIATIONS / LEGEND / SYMBOLS heading)."""
    t = para["text"]
    if para.get("is_list"):
        return True
    if re.search(r"LEGEND|ABBREVIATION|SYMBOL", sheet.view_of(para["bbox"]) or "") and len(t.split()) <= 12:
        return True
    if sizes_in(t) or len(t.split()) > 9:
        return False
    for d, p in sheet.near(para["bbox"], 260, exclude=para)[:40]:
        if re.search(r"\b(ABBREVIATIONS?|LEGEND|SYMBOLS?(?: LIST)?)\s*$", p["text"]) and \
                p["bbox"][1] <= para["bbox"][1] and p["size"] >= para["size"]:
            return True
    # an abbreviation sitting right next to its expansion ("BFP" | "BACKFLOW PREVENTER")
    if re.fullmatch(r"[A-Z.&/]{2,7}", t.strip()):
        for d, p in sheet.near(para["bbox"], 3 * para["size"] + 30, exclude=para)[:3]:
            if len(p["text"].split()) <= 6 and not sizes_in(p["text"]):
                return True
    if len(t.split()) <= 6 and not re.search(r"\d", t):
        for d, p in sheet.near(para["bbox"], 3 * para["size"] + 30, exclude=para)[:3]:
            if re.fullmatch(r"[A-Z.&/]{2,7}", p["text"].strip()):
                return True
    return False


NOT_FIRE = re.compile(r"FIRE[- ]?(?:RATED|RATING|RESIST\w*|BARRIER|PARTITION|WALL|DAMPER|ALARM|STOP\w*|"
                      r"EXTINGUISHER|SEPARATION|APPARATUS|LANE|CAULK|SEAL\w*|TREATED|RETARDANT|DOOR|"
                      r"SHUTTER|CODE|MARSHAL|DEPARTMENT ACCESS|BLOCKING|PROOF\w*|PLACE|PIT|BOWL|TABLE)"
                      r"|FIRESTOP\w*|FRT")
FIRE_WORDS = re.compile(r"\b(FIRE|SPRINKLER\w*|F\.?P\.?|F\.?S\.?|DETECTOR|FDC|STANDPIPE|NFPA|RISER ROOM|"
                        r"FIRE PUMP|ALARM (?:CHECK )?VALVE|PIV|POST INDICATOR|DCDA|RPDA)\b")
DOM_WORDS = re.compile(r"\b(DOMESTIC|POTABLE|D\.?W\.?|D?CW|D?HW|HWR|IRRIGATION|LAWN|BOILER|MAKE-?UP|HYDRONIC|"
                       r"WATER HEATER|EWH|GWH|ICE MAKER|WASHER|WASHING MACHINE|COFFEE|FIXTURES?|HOSE BIBB?|"
                       r"WALL HYDRANT|TRAP PRIMER|CHILLER|COOLING TOWER|HVAC|GLYCOL|SOFTENER|KITCHEN|"
                       r"DUAL CHECK|VACUUM BREAKER|LAB(?:ORATORY)?|SINK|DISHWASHER|BEVERAGE|SODA|"
                       r"CLOSED LOOP|FILL VALVE|CARBONATOR|PLUMBING FIXTURE)\b")


def fire_dom_score(text):
    t = NOT_FIRE.sub(" ", text)
    return len(FIRE_WORDS.findall(t)), len(DOM_WORDS.findall(t))


def _dedupe(cands, key):
    seen = {}
    for c in cands:
        k = key(c)
        if k in seen:
            seen[k]["also_at"].append(c["evidence"][0])
            continue
        c.setdefault("also_at", [])
        seen[k] = c
    return list(seen.values())


# ======================================================================== 1. backflow

BF_TYPES = [
    ("DCDA", r"\bD\.?C\.?D\.?V?\.?A\.?\b|\bDCDCV\b|DOUBLE[- ]CHECK(?: VALVE)?(?: TYPE)? DETECTOR\w*|ASSE ?1048"),
    ("RPDA", r"\bR\.?P\.?D\.?A\.?\b|REDUCED[- ]PRESSURE(?: ZONE| PRINCIPLE)?(?: TYPE)? DETECTOR\w*|ASSE ?1047"),
    ("DCVA", r"\bD\.?C\.?V\.?A\.?\b|\bDCBFP\b|\bDCV\b|DOUBLE[- ]CHECK(?: VALVE)?(?: BACKFLOW)?(?: ASSEMBLY)?"
             r"|ASSE ?1015"),
    ("RPZ", r"\bRPZA?\b|\bRPBFP\b|\bRPBP\b|\bRPBA\b|\bRPBD\b|\bRP\b(?= ?(?:BFP|BACKFLOW|ASSEMBLY|DEVICE))"
            r"|REDUCED[- ]PRESSURE(?: ZONE| PRINCIPLE)?(?: BACKFLOW| ASSEMBLY| DEVICE| VALVE| TYPE)*|ASSE ?1013"),
    ("dual check (domestic)", r"ASSE ?1024|ASSE ?1012|DUAL[- ]CHECK"),
    ("backflow (type not stated)", r"\bBACK ?FLOW(?: PREVENT\w*)?(?: ASSEMBLY| DEVICE| VALVE)?|\bB\.?F\.?P\.?\b|"
                                   r"\bBFA\b"),
]
BF_RE = [(n, re.compile(p)) for n, p in BF_TYPES]
OUTSIDE_RE = re.compile(r"\b(VAULT|METER PIT|PIT|HOT ?BOX|ENCLOSURE|EXTERIOR|OUTSIDE|ABOVE GRADE|BELOW GRADE|"
                        r"IN YARD|AT PROPERTY LINE|CURB|R\.?O\.?W\.?|RIGHT[- ]OF[- ]WAY)\b")
INSIDE_RE = re.compile(r"\b(FIRE (?:SPRINKLER |PROTECTION )?RISER ROOM|RISER ROOM|SPRINKLER ROOM|FIRE PUMP ROOM|"
                       r"FIRE ROOM|WATER (?:ENTRY|ENTRANCE|SERVICE) ROOM|WATER ROOM|WATER ENTRY|MECH(?:ANICAL)?\.? "
                       r"ROOM|BOILER ROOM|UTILITY ROOM|PUMP ROOM|BASEMENT|INSIDE|INTERIOR|INSIDE BUILDING)\b")


def find_backflow(sheets):
    cands = []
    for sh in sheets:
        for p in sh.paras:
            t = p["text"]
            taken = []
            hits = []
            for name, rx in BF_RE:
                for m in rx.finditer(t):
                    if any(m.start() < e and m.end() > s for s, e in taken):
                        continue
                    taken.append((m.start(), m.end()))
                    hits.append((m.start(), m.end(), name))
            if not hits:
                continue
            hits.sort()
            types = []
            for _, _, n in hits:
                if n not in types:
                    types.append(n)
            specific = [n for n in types if "not stated" not in n]
            s0, e0 = hits[0][0], hits[-1][1]
            win = t[max(0, s0 - 60):e0 + 60]
            sz = sizes_in(win, 0.5, 16)
            size_from = "same note" if sz else None
            ctx = " ".join(q["text"] for _, q in sh.near(p["bbox"], 220, exclude=p)[:8])
            if not sz:
                for d, q in sh.near(p["bbox"], 50, exclude=p)[:4]:
                    zz = sizes_in(q["text"], 0.5, 16)
                    if zz and len(q["text"]) < 40:
                        sz, size_from = zz, f"nearby text '{q['text'][:40]}'"
                        break
            f, d = fire_dom_score(t)
            fn, dn = fire_dom_score(ctx)
            fire = 2 * f + 0.5 * fn + (4 if any(n in ("DCDA", "RPDA") for n in specific) else 0) + \
                (3 if sh.disc in ("FP",) else 0)
            dom = 2 * d + 0.5 * dn + (4 if "dual check (domestic)" in types else 0) + \
                (1 if sh.disc in ("P", "M") and not f else 0)
            legend = is_legend(sh, p, s0, e0)
            if legend:
                cls = "legend only"
            elif fire > dom and fire >= 1:
                cls = "fire"
            elif dom > fire:
                cls = "domestic"
            else:
                cls = "unclear"
            outs = sorted(set(m.group(1) for m in OUTSIDE_RE.finditer(t + " " + ctx)))
            ins = sorted(set(m.group(1) for m in INSIDE_RE.finditer(t + " " + ctx)))
            ev = evidence(sh, p, s0, e0)
            cands.append({
                "class": cls, "type": " / ".join(specific) if specific else "type not stated",
                "size": sz[0][1] if sz else None, "size_from": size_from,
                "location_words_outside": outs, "location_words_inside": ins,
                "fire_score": round(fire, 1), "domestic_score": round(dom, 1), "evidence": [ev]})
    cands = _dedupe(cands, lambda c: (c["class"], c["type"], c["size"], c["evidence"][0]["text"][:60]))
    rank = {"fire": 0, "unclear": 1, "domestic": 2, "legend only": 3}
    cands.sort(key=lambda c: (rank[c["class"]], -(c["size"] is not None), -c["fire_score"]))
    fire = [c for c in cands if c["class"] == "fire"]
    verify = []
    if fire:
        top = fire[0]
        where = ("outside (" + ", ".join(top["location_words_outside"]) + ")") if top["location_words_outside"] \
            else ("inside (" + ", ".join(top["location_words_inside"]) + ")") if top["location_words_inside"] \
            else "location not stated near the callout"
        summary = (f"Fire-service backflow: {top['size'] or 'size not stated'} {top['type']}, {where}. "
                   f"{cite(top['evidence'][0])}.")
        if not top["size"]:
            verify.append("Size not stated next to the fire backflow callout: check the riser detail / civil.")
        if top["location_words_outside"] and top["location_words_inside"]:
            verify.append("Both inside and outside words near the callout: look at the sheet.")
    else:
        summary = "No fire-service backflow preventer found in the text of these sheets."
        dom = [c for c in cands if c["class"] == "domestic"]
        leg = [c for c in cands if c["class"] == "legend only"]
        if dom:
            summary += f" {len(dom)} domestic backflow mention(s) found (not ours)."
        if leg:
            summary += f" Abbreviation/legend entries only: {', '.join(sorted(set(c['type'] for c in leg)))}."
        verify.append("Fire backflow not shown: it's often in the fire protection design (deferred submittal) or "
                      "the water purveyor's requirement. Ask the GC / check spec 21 xx xx and the civil; price per "
                      "house rule (inside riser room vs. vault by others).")
    return {"summary": summary, "verify": verify,
            "fire": fire, "unclear": [c for c in cands if c["class"] == "unclear"],
            "domestic": [c for c in cands if c["class"] == "domestic"],
            "legend_only": [c for c in cands if c["class"] == "legend only"]}


# ======================================================================== 2. stairs and standpipes

STAIR_RE = re.compile(r"\b(?:(EXIST(?:ING|\.)?|EX\.?|NEW|EXIT|EGRESS)\s+)?STAIR(?:WAY|WELL| TOWER)?"
                      r"(?:\s+|\s*['\"#]|\s*NO\.\s*)(?:NO\.?\s*|#\s*)?['\"]?([A-Z]|\d{1,2})['\"]?(?![A-Z0-9/'\"-])"
                      r"(?!\s*(?:HR|HOUR)\b)")
STAIR_ANY = re.compile(r"\bSTAIR(?:WAY|WELL|S)?\b")
LEVEL_RE = re.compile(r"\b(BASEMENT|LOWER LEVEL|GARAGE LEVEL|PARKING LEVEL|GROUND (?:FLOOR|LEVEL)|"
                      r"(\d{1,2})(?:ST|ND|RD|TH) (?:FLOOR|LEVEL)|(?:LEVEL|FLOOR) (\d{1,2})|LEVELS? \d{1,2}\s?-\s?\d{1,2}|"
                      r"PENTHOUSE|MEZZANINE|ROOF)\b")
STORIES_RES = [re.compile(r"(?:NUMBER OF |NO\.? OF )?STOR(?:Y|IES)(?: ABOVE GRADE(?: PLANE)?)?\s*[:=]\s*(\d{1,3})"),
               re.compile(r"\b(\d{1,3})[- ]STOR(?:Y|IES)\b"),
               re.compile(r"\b(\d{1,3}) STOR(?:Y|IES) ABOVE GRADE")]
HEIGHT_RE = re.compile(r"BUILDING HEIGHT(?: ABOVE GRADE(?: PLANE)?)?\s*[:=]?\s*(\d{2,4})\s?'(?:\s?-\s?(\d{1,2})\")?")
HIGHRISE_RE = re.compile(r"\bHIGH[- ]?RISE\b")
NOT_HIGHRISE_RE = re.compile(r"\b(?:NOT (?:A |CONSIDERED A )?|NON[- ]?)HIGH[- ]?RISE\b")
SP_TERMS = re.compile(r"\b(STANDPIPES?|STAND PIPES?|HOSE VALVES?|HOSE CONNECTIONS?|FIRE HOSE(?: CABINETS?| VALVES?)?|"
                      r"F\.?H\.?C\.?|F\.?H\.?V\.?|FDC|F\.D\.C\.|FIRE DEPARTMENT CONNECTION|FIRE DEPT\.? CONNECTION|"
                      r"SIAMESE|ROOF MANIFOLD|NFPA 14|(?:IBC|OBC|SECTION) 905(?:\.\d+)*|"
                      r"CLASS (?:I{1,3}|1|2|3)\b(?= STANDPIPE| SYSTEM| WET| DRY| MANUAL| AUTOMATIC))")
CLASS_RE = re.compile(r"\bCLASS (III|II|I|1|2|3)\b(?!\s*,?\s*DIV)")
EXISTING_RE = re.compile(r"\b(EXIST(?:ING|\.)?|EX\.|E\.T\.R\.?|ETR|TO REMAIN|REMAIN)\b")


def find_stairs(sheets):
    named = {}
    unnamed = []
    stories, heights, highrise, not_highrise = [], [], [], []
    sp = []
    for sh in sheets:
        for p in sh.paras:
            t = p["text"]
            found = False
            for m in STAIR_RE.finditer(t):
                ident = m.group(2)
                name = f"STAIR {ident}"
                ev = evidence(sh, p, m.start(), m.end(), pad=40)
                lv = LEVEL_RE.search(ev.get("view", "")) or LEVEL_RE.search(sh.sheet_title)
                rec = named.setdefault(name, {"name": name, "sheets": [], "levels": [], "existing": False,
                                              "evidence": []})
                if sh.number not in rec["sheets"]:
                    rec["sheets"].append(sh.number)
                if lv and lv.group(0) not in rec["levels"]:
                    rec["levels"].append(lv.group(0))
                if m.group(1) and m.group(1).startswith("EX") or re.search(r"\bEXIST", t):
                    rec["existing"] = True
                if len(rec["evidence"]) < 6:
                    rec["evidence"].append(ev)
                found = True
            if not found and STAIR_ANY.search(t) and len(unnamed) < 200:
                m = STAIR_ANY.search(t)
                unnamed.append(evidence(sh, p, m.start(), m.end(), pad=40))
            if re.search(r"ALLOWABLE|MAX(?:IMUM)?\.? (?:ALLOWED|PERMITTED)|TABLE 504", t):
                continue
            for rx in STORIES_RES:
                for m in rx.finditer(t):
                    n = int(m.group(1))
                    if 1 <= n <= 150:
                        stories.append((n, evidence(sh, p, m.start(), m.end(), pad=60)))
            for m in HEIGHT_RE.finditer(t):
                ft = int(m.group(1)) + (int(m.group(2)) / 12 if m.group(2) else 0)
                if 8 <= ft <= 2000:
                    heights.append((ft, evidence(sh, p, m.start(), m.end(), pad=60)))
            for m in NOT_HIGHRISE_RE.finditer(t):
                not_highrise.append(evidence(sh, p, m.start(), m.end(), pad=60))
            for m in HIGHRISE_RE.finditer(t):
                if not NOT_HIGHRISE_RE.search(t[max(0, m.start() - 25):m.end()]):
                    highrise.append(evidence(sh, p, m.start(), m.end(), pad=60))
            for m in SP_TERMS.finditer(t):
                ev = evidence(sh, p, m.start(), m.end(), pad=80)
                ev["term"] = m.group(1)
                ev["existing"] = bool(EXISTING_RE.search(t[max(0, m.start() - 60):m.end() + 60]))
                cl = CLASS_RE.search(t)
                if cl and re.search(r"STANDPIPE|HOSE", t):
                    ev["class"] = "CLASS " + {"1": "I", "2": "II", "3": "III"}.get(cl.group(1), cl.group(1))
                sp.append(ev)
    merged = {}
    for e in sp:  # one entry per note; all the terms it carries
        k = (e["sheet"], e["text"])
        if k in merged:
            if e["term"] not in merged[k]["term"]:
                merged[k]["term"] += ", " + e["term"]
            merged[k]["existing"] |= e["existing"]
            continue
        merged[k] = e
    sp = list(merged.values())
    stories = list({(n, e["sheet"], tuple(e["bbox_pts"])): (n, e) for n, e in stories}.values())
    heights = list({(h, e["sheet"], tuple(e["bbox_pts"])): (h, e) for h, e in heights}.values())
    stairs = sorted(named.values(), key=lambda r: (len(r["name"]), r["name"]))
    n_st = max((n for n, _ in stories), default=None)
    ht = max((h for h, _ in heights), default=None)
    reasons = []
    if highrise:
        reasons.append(f"'HIGH-RISE' in the code data ({cite(highrise[0])})")
    if n_st and n_st > 3:
        reasons.append(f"{n_st} stories ({cite([e for n, e in stories if n == n_st][0])})")
    if ht and ht > 75:
        reasons.append(f"building height {ht:g} ft, over 75 ft (high-rise)")
    elif ht and ht > 40:
        reasons.append(f"building height {ht:g} ft; top floor likely over 30 ft above fire dept access")
    if reasons:
        req = "required"
        why = ("Class I standpipes required (IBC 905.3.1 / NFPA 14): " + "; ".join(reasons) +
               ". One standpipe per required exit stair, hose connection at each floor landing.")
    elif n_st is not None or ht is not None:
        req = "check"
        why = (f"Building {n_st or '?'} stories / {ht or '?'} ft from the code data: standpipes are required "
               f"only if a floor is more than 30 ft above the lowest fire dept access (IBC 905.3.1). Check.")
    else:
        req = "unknown"
        why = "No story count or building height found in the text: check the code sheet."
    verify = []
    if stairs:
        verify.append(f"Standpipe per stair: {len(stairs)} ({', '.join(s['name'] for s in stairs)}), VERIFY "
                      f"which are required exit stairs and that every stair runs the full height.")
    else:
        verify.append("No named stairs found (STAIR A / STAIR 1 ...): count stairs on the plans by eye.")
    one = [st["name"] for st in stairs if len(st["sheets"]) == 1]
    if one and len(stairs) > 1:
        verify.append(f"{', '.join(one)} found on one sheet only ({', '.join(st['sheets'][0] for st in stairs if st['name'] in one)}): "
                      f"may serve only that level (e.g. garage to grade). Check before counting a standpipe for it.")
    if any(e["existing"] for e in sp) or any(s["existing"] for s in stairs):
        verify.append("Existing stairs / standpipe text found: confirm standpipes are existing to remain "
                      "(scope = tie-in and hose valves only?) per the bid register.")
    if not sp:
        verify.append("No STANDPIPE / FDC / HOSE VALVE text found on these sheets: standpipe scope is not "
                      "shown; check the spec and fire protection notes.")
    if not_highrise:
        verify.append(f"A note says NOT a high-rise ({cite(not_highrise[0])}): check against the story count.")
    summary = (f"{len(stairs)} named stair(s): " + ", ".join(
        f"{s['name']} ({'existing; ' if s['existing'] else ''}on {', '.join(s['sheets'])})" for s in stairs)
               if stairs else "No named stairs found.") + f" Standpipes: {req}."
    return {"summary": summary, "standpipe_requirement": req, "why": why, "verify": verify,
            "stairs": stairs, "stories": [dict(e, value=n) for n, e in stories][:10],
            "building_height_ft": [dict(e, value=round(h, 1)) for h, e in heights][:10],
            "high_rise_text": highrise[:5], "not_high_rise_text": not_highrise[:5],
            "standpipe_fdc_text": sp, "unnamed_stair_mentions": len(unnamed),
            "unnamed_stair_examples": unnamed[:5]}


# ======================================================================== 3. riser size

RISER_TERMS = re.compile(
    r"\b(FIRE (?:SPRINKLER |PROTECTION )?RISER|SPRINKLER RISER|SPRINKLER SYSTEM RISER|COMBINATION RISER|"
    r"COMBO RISER|STANDPIPE RISER|SYSTEM RISER|FIRE (?:SERVICE|LINE|MAIN|WATER (?:SERVICE|LINE))|"
    r"SPRINKLER (?:MAIN|SERVICE|SUPPLY|FEED)|FIRE PROTECTION (?:MAIN|SERVICE|LINE|WATER ?LINE|ENTRY)|"
    r"F\.?P\.? (?:MAIN|LINE|SERVICE|RISER)|ALARM (?:CHECK )?VALVE|DRY PIPE VALVE|PREACTION VALVE|"
    r"FLOW SWITCH|RISER)\b")
STRONG_RISER = re.compile(r"FIRE|SPRINKLER|STANDPIPE|COMBINATION|COMBO|F\.?P\.?|ALARM|DRY PIPE|PREACTION")


def find_risers(sheets):
    out = []
    for sh in sheets:
        for p in sh.paras:
            t = p["text"]
            for m in RISER_TERMS.finditer(t):
                term = m.group(1)
                strong = bool(STRONG_RISER.search(term))
                f, d = fire_dom_score(t)
                if not strong and f == 0:
                    tier = "plumbing / unclear"
                else:
                    tier = "fire"
                site = sh.disc in ("C", "L") and re.match(r"FIRE (?:SERVICE|LINE|MAIN|WATER)", term)
                # size next to the term: same note within ~40 characters
                zs = sizes_in(t, 1.5, 16)
                near = [z for z in zs if m.start() - 14 <= z[3] <= m.start()][-1:] or \
                    [z for z in zs if m.end() <= z[2] <= m.end() + 16][:1] or \
                    [z for z in zs if z[3] >= m.start() - 40 and z[2] <= m.end() + 40]
                size_from = "same note" if near else None
                if not near:
                    for dd, q in sh.near(p["bbox"], 40, exclude=p)[:3]:
                        zz = sizes_in(q["text"], 1.5, 16)
                        if zz and len(q["text"]) < 30:
                            near, size_from = zz, f"nearby text '{q['text']}'"
                            break
                ev = evidence(sh, p, m.start(), m.end(), pad=70)
                out.append({"tier": tier, "term": term + (" (site line, civil)" if site else ""),
                            "sizes": sorted(set(z[1] for z in near)),
                            "size_from": size_from, "existing": bool(EXISTING_RE.search(t)),
                            "evidence": [ev]})
    out = _dedupe(out, lambda c: (c["evidence"][0]["sheet"], c["evidence"][0]["text"]))
    out.sort(key=lambda c: (c["tier"] != "fire", not c["sizes"], c["evidence"][0]["sheet"]))
    fire = [c for c in out if c["tier"] == "fire"]
    sized = [c for c in fire if c["sizes"]]
    if sized:
        allsz = sorted(set(z for c in sized for z in c["sizes"]), key=lambda s: _frac(s.strip('"').replace("-", " "))
                       if _frac(s.strip('"').replace("-", " ")) else 0)
        summary = (f"Fire riser / service sizes found: {', '.join(allsz)}. Top: {sized[0]['term']} "
                   f"{', '.join(sized[0]['sizes'])} ({cite(sized[0]['evidence'][0])}).")
        verify = ["Sizes off text near the term; confirm on the riser detail / civil (a size near a callout can "
                  "belong to the next line)."]
        if all("site line" in c["term"] for c in sized):
            verify.append("Only the site fire service line has a size: the riser usually matches it (or one size "
                          "down after the backflow). No riser detail in the set: VERIFY.")
    elif fire:
        summary = f"Fire riser / service mentioned ({len(fire)} place(s)) but no size stated next to it."
        verify = ["No riser size in the set: carry the house size for this hazard and building (VERIFY with the "
                  "flow test / hydraulic basis)."]
    else:
        summary = "No fire riser or fire service size found in the text of these sheets."
        verify = ["Riser not shown at bid (deferred design): carry the house riser size; VERIFY with the GC."]
    return {"summary": summary, "verify": verify, "fire": fire,
            "plumbing_or_unclear": [c for c in out if c["tier"] != "fire"]}


# ======================================================================== 4. incoming main

MAIN_RULES = [
    ("fire service", re.compile(r"\b(FIRE (?:SERVICE|LINE|WATER (?:SERVICE|LINE)|PROTECTION (?:SERVICE|LINE|"
                                r"WATER ?LINE|WATER SERVICE))|SPRINKLER (?:SERVICE|SUPPLY)|"
                                r"(?<=\")\s?F\.?S\.?(?![A-Z]))")),
    ("water main / service", re.compile(r"\b(WATER ?MAIN|WATER (?:SERVICE|LINE|LATERAL)|WATERLINE|"
                                        r"(?<=\")\s?W\.?M?\.?(?![A-Z])|COMBINED SERVICE|DOMESTIC (?:SERVICE|WATER "
                                        r"SERVICE))")),
    ("water line (size on civil)", re.compile(r"(?<=\")\s?(WATER)\b")),
    ("pipe material", re.compile(r"\b(D\.?I\.?P\.?|DUCTILE IRON(?: PIPE)?|C-?900|C-?909|HDPE|CL(?:ASS)? ?(?:52|"
                                 r"350)|PVC C-?900)\b")),
    ("tap / connection", re.compile(r"\b(TAPPING SLEEVE(?: (?:AND|&) VALVE)?|TS ?& ?V|T\.S\.&V\.|WET TAP|TAP "
                                    r"(?:INTO |EXIST\w* )?\d*|TIE[- ]IN|CONNECT (?:TO|INTO) EXIST\w*)")),
    ("hydrant", re.compile(r"\b(FIRE HYDRANT|HYDRANT|HYD\.|F\.H\.)")),
    ("meter / vault / valve", re.compile(r"\b(METER PIT|METER VAULT|WATER VAULT|VALVE VAULT|VAULT|METER|CURB BOX|"
                                         r"CURB STOP|POST INDICATOR VALVE|P\.?I\.?V\.?|GATE VALVE|"
                                         r"VALVE (?:AND|&) BOX)\b")),
    ("who provides", re.compile(r"\b((?:BY|PROVIDED BY|INSTALLED BY|FURNISHED BY) (?:OTHERS|SITE (?:UTILITY )?"
                                r"CONTRACTOR|(?:THE )?(?:CITY|UTILITY|WATER (?:DEPT\.?|DEPARTMENT|COMPANY|"
                                r"PURVEYOR)|CIVIL|G\.?C\.?|GENERAL CONTRACTOR|PLUMBING CONTRACTOR|OWNER|"
                                r"EXCAVATOR|UNDERGROUND CONTRACTOR|SITE CONTRACTOR|DIV(?:ISION)? 33))|"
                                r"(?:ALL )?EXISTING (?:SITE )?UTILITIES (?:TO|SHALL) REMAIN|"
                                r"(?:CLEVELAND|CITY OF \w+) WATER(?: DEPARTMENT)?)"),),
]
WATERISH = re.compile(r"WATER|FIRE|HYDRANT|SERVICE|MAIN|TAP|METER|VAULT|D\.?I\.?P|C-?900|SPRINKLER|\"\s?W\b")


def find_main(sheets):
    out = []
    for sh in sheets:
        civil = sh.disc in ("C", "L") or re.search(r"UTILITY|SITE", sh.sheet_title or "")
        for p in sh.paras:
            t = p["text"]
            for kind, rx in MAIN_RULES:
                for m in rx.finditer(t):
                    if kind in ("pipe material", "meter / vault / valve", "tap / connection", "hydrant",
                                "water line (size on civil)") and not civil:
                        # off the civil these are mostly plumbing notes: keep only with a fire word
                        if not re.search(r"FIRE|SPRINKLER", NOT_FIRE.sub(" ", t)):
                            continue
                    if kind == "meter / vault / valve" and m.group(1) in ("METER", "GATE VALVE") and \
                            not re.search(r"WATER|FIRE|SERVICE", t):
                        continue
                    if kind == "who provides" and not (civil or WATERISH.search(t)):
                        continue
                    if kind == "pipe material" and not WATERISH.search(t) and not civil:
                        continue
                    zs = sizes_in(t, 0.75, 48)
                    zz = [z for z in zs if m.start() - 14 <= z[3] <= m.start() + 1][-1:] or \
                        [z for z in zs if m.end() <= z[2] <= m.end() + 16][:1]
                    ev = evidence(sh, p, m.start(), m.end(), pad=70)
                    out.append({"kind": kind, "term": m.group(1).strip(),
                                "size": zz[0][1] if zz else None,
                                "existing": bool(re.search(r"\bEX(?:IST\w*|\.)?\b", t)),
                                "civil_sheet": bool(civil), "evidence": [ev]})
    out = _dedupe(out, lambda c: (c["kind"], c["size"], c["evidence"][0]["sheet"],
                                  re.sub(r"\W", "", c["evidence"][0]["text"])[:40]))
    order = {k: i for i, (k, _) in enumerate(MAIN_RULES)}
    out.sort(key=lambda c: (order[c["kind"]], not c["civil_sheet"], c["size"] is None))
    for c in out:
        if c["size"] and odd_size(c["size"]):
            c["odd_size"] = True
            c["note"] = f"{c['size']} isn't a standard pipe size: probably misread (OCR). Check the sheet."
    fs = [c for c in out if c["kind"] == "fire service" and c["size"] and not c.get("odd_size")]
    wm = [c for c in out if c["kind"] in ("water main / service", "water line (size on civil)") and c["size"]
          and not c.get("odd_size")]
    who = [c for c in out if c["kind"] == "who provides"]
    parts = []
    if fs:
        szs = sorted(set(c["size"] for c in fs), key=lambda s: -(_frac(s.strip('"').replace("-", " ")) or 0))
        ex = " (existing)" if all(c["existing"] for c in fs) else ""
        parts.append(f"Fire service line: {', '.join(szs)}{ex} ({cite(fs[0]['evidence'][0])}).")
    else:
        parts.append("No sized fire service line found.")
    if wm:
        szs = sorted(set(c["size"] for c in wm), key=lambda s: -(_frac(s.strip('"').replace("-", " ")) or 0))
        parts.append(f"Water main / service sizes on the sheets: {', '.join(szs[:8])}.")
    if who:
        parts.append("Who provides: " + "; ".join(sorted(set(c["term"] for c in who))) + ".")
    verify = ["Mack does not install underground: the line to 1 ft above the floor (or to the flange) is by the "
              "site/underground contractor unless the bid documents say otherwise. Confirm and exclude."]
    if fs and all(c["existing"] for c in fs):
        verify.append("The fire service shown is existing: confirm it is the one serving this building, its size, "
                      "and whether a flow test is available.")
    for sh in sheets:
        for p in sh.paras:
            m = re.search(r"ITALIC\w* TEXT (?:REPRESENTS|INDICATES|IS|=) EXIST\w*", p["text"])
            if m:
                verify.append(f"{sh.number} says '{m.group(0)}': OCR can't see italics, so check on the sheet "
                              f"whether each line above is existing ({cite(evidence(sh, p, m.start(), m.end()))}).")
                break
    if not any(sh.disc == "C" for sh in sheets):
        verify.append("No civil / utility sheet in the set: incoming main size and source not shown.")
    unread = [sh for sh in sheets if sh.disc == "C" and "partial" in sh.method]
    if unread:
        verify.append("Civil sheet(s) not fully read (labels drawn as linework): " +
                      ", ".join(s.number for s in unread) + ". Look at them by eye.")
    return {"summary": " ".join(parts), "verify": verify, "candidates": out}


# ======================================================================== 5. freeze / dry check

ABOVE_DECK = [
    ("rigid insulation over the roof deck", re.compile(
        r"(?:RIGID|POLY-?ISO\w*|ISO(?:CYANURATE)? BOARD|TAPERED|XPS|EPS|EXTRUDED POLYSTYRENE|MINERAL WOOL BOARD|"
        r"COVER ?BOARD)[^.;]{0,140}?(?:INSULATION|BOARD)[^.;]{0,120}?(?:OVER|ON|ABOVE|TO)\s+(?:THE\s+)?(?:EXIST\w*"
        r"\s+|NEW\s+)?(?:CONCRETE |METAL |STEEL |WOOD |PLYWOOD |ROOF )?(?:DECK|SLAB)")),
    ("roof membrane over insulation", re.compile(
        r"(?:TPO|EPDM|PVC|MODIFIED BITUMEN|MOD BIT|BUR|ROOF(?:ING)?) (?:ROOF )?MEMBRANE[^.;]{0,60}?(?:OVER|ON)\s"
        r"[^.;]{0,40}?(?:INSULATION|POLY-?ISO|RIGID|COVER ?BOARD)")),
    ("tapered insulation (roof)", re.compile(r"TAPERED (?:POLY-?ISO\w* )?(?:RIGID )?INSULATION")),
    ("spray foam at underside of roof deck", re.compile(
        r"(?:SPRAY(?:ED)?[- ]?(?:APPLIED )?(?:POLYURETHANE )?FOAM|\bSPF\b|CLOSED[- ]CELL)[^.;]{0,80}?(?:UNDERSIDE|"
        r"BOTTOM) OF (?:THE )?(?:ROOF )?(?:DECK|SHEATHING)")),
    ("unvented / conditioned attic", re.compile(r"\b(?:UNVENTED|CONDITIONED) (?:ATTIC|ROOF ASSEMBLY|ROOF)")),
    ("insulation above deck (stated)", re.compile(r"(?:INSULATION|C\.?I\.?) ABOVE (?:THE )?(?:ROOF )?DECK|"
                                                   r"ABOVE[- ]DECK INSULATION")),
]
AT_CEILING = [
    ("vented attic", re.compile(r"\bVENTED ATTIC|ATTIC VENT\w*|\bATTIC SPACE|\bATTIC\b")),
    ("roof / soffit vents", re.compile(r"\b(?:RIDGE VENT|SOFFIT VENT|VENTED SOFFIT|GABLE VENT|ROOF VENT|"
                                       r"CONTINUOUS (?:SOFFIT |RIDGE )?VENT|BAFFLES?|PROPER VENT)")),
    ("blown / loose-fill insulation", re.compile(r"\b(?:BLOWN[- ]?(?:IN)?|LOOSE[- ]FILL)\b[^.;]{0,40}INSULATION")),
    ("insulation at bottom chord / on ceiling", re.compile(
        r"INSULATION[^.;]{0,60}(?:BOTTOM CHORD|ON TOP OF (?:THE )?CEILING|ABOVE (?:ALL |THE )?(?:GYP\w* )?CEILINGS?|"
        r"AT (?:THE )?CEILING)|(?:CEILING|ATTIC) INSULATION|R-?(?:38|49|60)\b[^.;]{0,40}(?:BATT|BLOWN|CEILING)|"
        r"BATT[^.;]{0,40}(?:ABOVE|ON) (?:ALL |THE )?CEILINGS?")),
    ("wood trusses", re.compile(r"\b(?:WOOD |PRE-?ENGINEERED |PREFAB\w* )?(?:ROOF )?TRUSS(?:ES)?\b")),
]
EXPOSED = [
    ("canopy / porte-cochere", re.compile(r"\b(CANOP(?:Y|IES)|PORTE[- ]COCHERE|PORTICO|COVERED (?:ENTRY|"
                                          r"WALK\w*|DRIVE)|BREEZEWAY|MARQUEE)\b")),
    ("exterior soffit / overhang", re.compile(r"\b((?:EXTERIOR|EXT\.|ENTRY|CANOPY|METAL|ALUMINUM|ALUM\.|FLUSH|"
                                              r"VENTED|PERFORATED) SOFFIT\w*|SOFFIT (?:PANEL\w*|DETAIL)|OVERHANGS?)\b")),
    ("balconies / decks", re.compile(r"\b(BALCON(?:Y|IES)|TERRACES?|ROOF DECK|ROOFTOP DECK|PATIOS?|PORCH(?:ES)?|"
                                     r"LANAI)\b")),
    ("parking garage", re.compile(r"\b(PARKING GARAGE|UNDERGROUND GARAGE|GARAGE LEVEL|LOWER LEVEL GARAGE|"
                                  r"(?:BELOW GRADE |OPEN )?PARKING (?:GARAGE|DECK|STRUCTURE|LEVEL)|OPEN PARKING|"
                                  r"CARPORT|GARAGE PARKING|\bGARAGE\b)")),
    ("loading dock", re.compile(r"\b(LOADING DOCK|LOADING AREA|DOCK AREA|TRUCK DOCK|LOADING BERTH)\b")),
    ("vestibule", re.compile(r"\b(VESTIBULES?|AIR ?LOCK|ENTRY (?:FOYER|AIRLOCK))\b")),
    ("cold storage / freezer", re.compile(r"\b(COLD STORAGE|FREEZERS?|WALK-?IN (?:COOLER|FREEZER)|COOLER|"
                                          r"REFRIGERATED)\b")),
    ("unheated space (stated)", re.compile(r"\b(UNHEATED|UNCONDITIONED|NOT HEATED|SUBJECT TO FREEZING|"
                                           r"FREEZ(?:E|ING) PROTECTION|DRY (?:PENDENT|SIDEWALL|SPRINKLER|SYSTEM)\w*|"
                                           r"HEAT TRACE)\b")),
]
ROOF_CTX = re.compile(r"ROOF|DECK|MEMBRANE|TPO|EPDM|PARAPET|SLOPE")
ACOUSTIC = re.compile(r"SOUND|ACOUSTIC|NOISE|STC\b|\b[1-3](?:-1/2)?\" BATT|\bR-?(?:8|11|13|15)\b")
HEAT_WORDS = re.compile(r"\b(UNIT HEATER|CABINET UNIT HEATER|CUH|ELECTRIC HEATER|HEATED|RADIANT|AIR CURTAIN|"
                        r"CONDITIONED)\b")
INTERIOR_SOFFIT = re.compile(r"GYP|GWB|DRYWALL|G\.B\.|BULKHEAD")
SURFACE_PARKING = re.compile(r"PARKING (?:STALLS?|SIGNS?|SPACES?|COUNT|REQUIRED|PROVIDED|LOT)|REQUIRED PARKING|"
                             r"SURFACE PARKING|ADA PARKING")


TAG_RE = re.compile(r"^[A-Z]{2,4}-?\d{1,2}[A-Z]?$")


def _tag_use(sheets, sh, p, ev):
    """A legend line (e.g. ceiling type SOF-1 = metal soffit panels): find its tag and where else the tag is
    used, with the nearest room name. Used = it's a real place, not just a legend entry."""
    for d, q in sh.near(p["bbox"], 60, exclude=p)[:4]:
        if TAG_RE.match(q["text"]):
            tag, home = q["text"], q
            break
    else:
        return
    ev["tag"] = tag
    used = []
    for s2 in sheets:
        for q in s2.paras:
            if q is home or not re.search(r"(?<![A-Z0-9-])" + re.escape(tag) + r"(?![A-Z0-9])", q["text"]):
                continue
            if s2 is sh and _box_dist(q["bbox"], home["bbox"]) < 80:
                continue
            room = next((r["text"] for _, r in s2.near(q["bbox"], 150, exclude=q)
                         if re.search(r"[A-Z]{3,}", r["text"]) and len(r["text"]) < 40), "")
            used.append({"sheet": s2.number, "page": s2.page, "bbox_pts": [round(v, 1) for v in q["bbox"]],
                         "near": room})
    ev["tag_used_at"] = used[:20]
    if used:
        ev.pop("legend_only", None)


def find_freeze(sheets):
    above, ceiling, acoustic, wall_ci = [], [], [], []
    exposed = {k: [] for k, _ in EXPOSED}
    for sh in sheets:
        for p in sh.paras:
            t = p["text"]
            for label, rx in ABOVE_DECK:
                for m in rx.finditer(t):
                    if label == "tapered insulation (roof)" and not ROOF_CTX.search(t) and sh.disc != "A":
                        continue
                    above.append(evidence(sh, p, m.start(), m.end(), pad=60, extra={"rule": label}))
            if re.search(r"POLY-?ISO|RIGID INSULATION|CONTINUOUS INSULATION", t) and not ROOF_CTX.search(t):
                m = re.search(r"POLY-?ISO\w*|RIGID INSULATION|CONTINUOUS INSULATION", t)
                wall_ci.append(evidence(sh, p, m.start(), m.end(), pad=50, extra={"rule": "wall insulation"}))
            for label, rx in AT_CEILING:
                for m in rx.finditer(t):
                    s = t[max(0, m.start() - 60):m.end() + 60]
                    if label == "vented attic" and re.search(r"(?:UNVENTED|CONDITIONED) ATTIC", s):
                        continue
                    if label == "wood trusses" and not re.search(r"INSULAT|ATTIC|BOTTOM CHORD|ROOF", t):
                        continue
                    if label == "roof / soffit vents" and re.search(r"PLUMBING|SANITARY|VTR|VENT THRU|STACK|"
                                                                    r"EXHAUST", t):
                        continue
                    ev = evidence(sh, p, m.start(), m.end(), pad=60, extra={"rule": label})
                    if label.startswith("insulation at bottom chord") and ACOUSTIC.search(s):
                        ev["rule"] = "batt above ceiling (looks acoustic, thin / sound batt)"
                        acoustic.append(ev)
                    else:
                        ceiling.append(ev)
            for label, rx in EXPOSED:
                for m in rx.finditer(t):
                    around = t[max(0, m.start() - 40):m.end() + 40]
                    if label == "exterior soffit / overhang" and INTERIOR_SOFFIT.search(around) and \
                            not re.search(r"EXTERIOR|ENTRY|CANOPY", around):
                        continue
                    if label == "cold storage / freezer" and re.search(r"WATER COOLER|COOLER BOX|EWC", around):
                        continue
                    if label == "balconies / decks" and re.search(r"PATIO DRAIN|DECK DRAIN", around):
                        continue
                    if label == "parking garage" and m.group(1) == "GARAGE" and SURFACE_PARKING.search(t):
                        continue
                    if label == "balconies / decks" and m.group(1) == "ROOF DECK" and re.search(r"CONCRETE|"
                                                                                                r"METAL", t):
                        continue
                    ctx = " ".join(q["text"] for _, q in sh.near(p["bbox"], 150, exclude=p)[:6])
                    ev = evidence(sh, p, m.start(), m.end(), pad=50, extra={"term": m.group(1)})
                    if is_legend(sh, p, m.start(), m.end()):
                        ev["legend_only"] = True
                        if label == "exterior soffit / overhang":
                            _tag_use(sheets, sh, p, ev)
                    h = HEAT_WORDS.search(t) or HEAT_WORDS.search(ctx)
                    if h:
                        ev["heat_words_nearby"] = h.group(1)
                    if re.search(r"\bUNHEATED|UNCONDITIONED", t + " " + ctx):
                        ev["unheated_words_nearby"] = True
                    exposed[label].append(ev)

    def dd(evs):
        seen, out = {}, []
        for e in evs:
            k = (e["sheet"], re.sub(r"\W", "", e["text"])[:50])
            if k in seen:
                seen[k]["repeats"] = seen[k].get("repeats", 1) + 1
                continue
            seen[k] = e
            out.append(e)
        return out

    above, ceiling, acoustic, wall_ci = dd(above), dd(ceiling), dd(acoustic), dd(wall_ci)
    areas = []
    a_sheets = sorted(set(e["sheet"] for e in above))
    c_sheets = sorted(set(e["sheet"] for e in ceiling))
    strong_ceiling = [e for e in ceiling if e["rule"] != "wood trusses"]
    if above and not strong_ceiling:
        verdict = "WET OK - insulation is at/above the roof deck, so the space under the roof is inside the envelope"
        conf = "likely" if len(a_sheets) >= 2 else "check"
    elif strong_ceiling and not above:
        verdict = "DRY SYSTEM LIKELY - insulation at the ceiling line / vented attic: the attic is unconditioned"
        conf = "likely" if len(c_sheets) >= 2 or any(e["rule"] == "vented attic" for e in ceiling) else "check"
    elif above and strong_ceiling:
        verdict = ("MIXED - both above-deck insulation and attic / ceiling-line insulation found. Could be two "
                   "roof types (e.g. flat main roof + pitched attic roof). Look at which areas each applies to")
        conf = "check"
    else:
        verdict = "UNKNOWN - no roof insulation text found (sections missing, or text drawn as linework)"
        conf = "check"
    areas.append({"area": "Space under the roof (top floor ceiling / attic)", "verdict": verdict,
                  "confidence": conf, "evidence_wet_ok": above[:12], "evidence_dry": ceiling[:12],
                  "notes": ([f"{len(acoustic)} 'batt above ceiling' note(s) look acoustic (sound batt / thin), "
                             f"not the thermal line; ignored for the verdict."] if acoustic else []) +
                           ([f"{len(wall_ci)} rigid / polyiso mention(s) with no roof words: wall insulation, "
                             f"ignored."] if wall_ci else [])})
    advice = {
        "canopy / porte-cochere": "outside the envelope: covered only where it EXTENDS OUT MORE THAN 4 FT from the "
                                  "wall (projection, not height; house rule, Rod Dec 14) - measure it off the RCP / "
                                  "plan; if covered, dry pendents / dry sidewalls (or a dry system). Its height "
                                  "matters for obstructions: check the section",
        "exterior soffit / overhang": "exterior soffit outside the insulation: covered only where it EXTENDS OUT "
                                      "MORE THAN 4 FT from the wall (projection, not height; house rule, Rod Dec 14) "
                                      "- measure it off the RCP / plan; if covered, dry heads. Its height matters "
                                      "for obstructions: check the section",
        "balconies / decks": "exposed: dry sidewalls if sprinklered (NFPA 13 / 13R balconies); check the bid "
                             "alternates",
        "parking garage": "check if heated; an unheated / open garage needs a dry system (or antifreeze limits)",
        "loading dock": "exposed to outside air: dry pendents / dry system likely",
        "vestibule": "check if heated (unit heater?); unheated vestibules need dry pendents",
        "cold storage / freezer": "below freezing: dry pendents or a preaction / dry system",
        "unheated space (stated)": "the drawings say unheated / freeze protection: dry heads or dry system there",
    }
    for label, _ in EXPOSED:
        allev = dd(exposed[label])
        evs = [e for e in allev if not e.get("legend_only")]
        if not evs:
            if allev:
                tags = sorted(set(e["tag"] for e in allev if e.get("tag")))
                notes = [f"Defined as {', '.join(tags)} in a legend, but the tag isn't used as text anywhere: "
                         f"the area is likely drawn as a hatch only. Look at the plans / RCPs for it."] if tags else []
                areas.append({"area": label, "verdict": "legend / abbreviation list only - no labeled place found "
                              "on these sheets", "confidence": "check", "mentions": 0,
                              "sheets": sorted(set(e["sheet"] for e in allev)), "evidence": allev[:3],
                              "notes": notes})
            continue
        heated = [e for e in evs if e.get("heat_words_nearby") and not e.get("unheated_words_nearby")]
        conf = "likely" if label in ("canopy / porte-cochere", "loading dock", "cold storage / freezer",
                                     "unheated space (stated)") and len(evs) >= 1 else "check"
        notes = []
        entry = [e for e in evs if re.search(r"ENTRY|CANOPY|PORTE", e["text"])]
        if label == "exterior soffit / overhang" and entry:
            conf = "likely"
            notes.append(f"{len(entry)} mention(s) tie the soffit to an entry / canopy (e.g. '{entry[0]['match']}' on "
                         f"{entry[0]['sheet']}): entry canopy soffit outside the envelope; dry pendents if it extends "
                         f"out more than 4 ft.")
        verdict = "DRY HEADS / DRY SYSTEM LIKELY" if conf == "likely" else "CHECK - possible dry heads"
        if label in ("canopy / porte-cochere", "exterior soffit / overhang"):
            verdict = "DRY HEADS IF IT EXTENDS OUT OVER 4 FT" if conf == "likely" else "CHECK - dry heads if it extends out over 4 ft"
        if heated:
            notes.append(f"Heat words near {len(heated)} mention(s) (e.g. '{heated[0]['heat_words_nearby']}'): "
                         f"may be heated.")
        areas.append({"area": label, "verdict": verdict + ": " + advice[label], "confidence": conf,
                      "mentions": len(evs), "sheets": sorted(set(e["sheet"] for e in evs)),
                      "evidence": evs[:8], "notes": notes})
    unread = [f"{s.number} p{s.page}" for s in sheets if "partial" in s.method]
    sect = [s for s in sheets if re.search(r"SECTION|ROOF", s.sheet_title or "")]
    verify = ["Flag for Rod, not a ruling: look at the roof / wall sections named in the evidence before pricing "
              "wet vs dry."]
    if unread:
        verify.append("Not fully read (text drawn as linework, no OCR): " + ", ".join(unread) +
                      ". Section details often live on these; look by eye.")
    if not sect:
        verify.append("No sheet titled SECTION / ROOF found: roof insulation may not be in this set.")
    top = areas[0]
    summary = f"Roof: {top['verdict'].split(' - ')[0]} ({top['confidence']})."
    exp = [a for a in areas[1:] if a["mentions"]]
    if exp:
        summary += " Exposed areas: " + "; ".join(f"{a['area']} ({a['confidence']}, {a['mentions']}x)"
                                                  for a in exp) + "."
    return {"summary": summary, "verify": verify, "areas": areas, "acoustic_batt_notes": acoustic[:10],
            "wall_insulation_notes": wall_ci[:10]}


# ======================================================================== run + report

def run(paths, ocr="auto", log=print):
    sheets = load_sheets(paths, ocr=ocr, log=log)
    return sheets, {
        "tool": "sheetscan.phasea", "version": __version__,
        "run_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "coords": "PDF points (1/72 in.), origin top-left of the page in its stored layout.",
        "sheets": [{"file": s.file, "page": s.page, "sheet": s.number, "sheet_from": s.number_from,
                    "title": s.sheet_title, "discipline": s.disc_name, "method": s.method,
                    "text_lines": len(s.lines), "notes": s.notes} for s in sheets],
        "backflow": find_backflow(sheets),
        "stairs_standpipes": find_stairs(sheets),
        "riser": find_risers(sheets),
        "incoming_main": find_main(sheets),
        "freeze": find_freeze(sheets),
    }


def _q(ev, n=160):
    t = ev["text"]
    return "`" + (t if len(t) <= n else t[:n] + "...") + "`"


def to_md(r, top=6):
    L = ["# Phase A extras (Bid Checker)", "",
         f"Run {r['run_at']}. {len(r['sheets'])} page(s). Evidence: sheet, page, view, location in PDF points "
         f"@(x,y) from the top-left. Flags for Rod, not rulings: every line marked VERIFY needs a look.", ""]
    partial = [s for s in r["sheets"] if s["notes"]]
    if partial:
        L += ["**Read notes**", ""]
        for s in partial:
            for n in s["notes"]:
                L.append(f"- {s['sheet']} ({s['file']} p{s['page']}): {n}")
        L.append("")

    b = r["backflow"]
    L += ["## 1. Backflow preventer", "", f"**{b['summary']}**", ""]
    for c in b["fire"][:top]:
        e = c["evidence"][0]
        L.append(f"- FIRE: {c['size'] or 'no size'} {c['type']} - {_q(e)} ({cite(e)})"
                 + (f"; outside words: {', '.join(c['location_words_outside'])}" if c['location_words_outside'] else "")
                 + (f"; inside words: {', '.join(c['location_words_inside'])}" if c['location_words_inside'] else ""))
    for lbl, key in (("UNCLEAR (fire or domestic?)", "unclear"), ("DOMESTIC (not ours)", "domestic"),
                     ("Legend / abbreviation only", "legend_only")):
        for c in b[key][:top]:
            e = c["evidence"][0]
            L.append(f"- {lbl}: {c['size'] or ''} {c['type']} - {_q(e)} ({cite(e)})")
    L += [f"- VERIFY: {v}" for v in b["verify"]] + [""]

    s = r["stairs_standpipes"]
    L += ["## 2. Stairs and standpipes", "", f"**{s['summary']}**", "", s["why"], ""]
    for st in s["stairs"]:
        e = st["evidence"][0]
        L.append(f"- {st['name']}{' (existing)' if st['existing'] else ''}: on {', '.join(st['sheets'])}"
                 + (f"; levels seen: {', '.join(st['levels'])}" if st["levels"] else "") + f" - e.g. {_q(e, 80)} "
                 f"({cite(e)})")
    for k, lbl in (("stories", "Stories"), ("building_height_ft", "Height (ft)")):
        for e in s[k][:2]:
            L.append(f"- {lbl}: {e['value']} - {_q(e)} ({cite(e)})")
    for e in s["high_rise_text"][:2]:
        L.append(f"- High-rise text: {_q(e)} ({cite(e)})")
    if s["standpipe_fdc_text"]:
        L.append(f"- Standpipe / FDC / hose valve text ({len(s['standpipe_fdc_text'])}):")
        for e in s["standpipe_fdc_text"][:top]:
            L.append(f"  - {e['term']}{' (existing)' if e['existing'] else ''}{' ' + e['class'] if e.get('class') else ''}"
                     f": {_q(e)} ({cite(e)})")
    if s["unnamed_stair_mentions"]:
        L.append(f"- {s['unnamed_stair_mentions']} other 'STAIR' mention(s) without a name (code plans, notes).")
    L += [f"- VERIFY: {v}" for v in s["verify"]] + [""]

    rr = r["riser"]
    L += ["## 3. Riser size", "", f"**{rr['summary']}**", ""]
    for c in rr["fire"][:top + 4]:
        e = c["evidence"][0]
        L.append(f"- {c['term']}: {', '.join(c['sizes']) or 'no size'}{' (existing)' if c['existing'] else ''} - "
                 f"{_q(e)} ({cite(e)})")
    if rr["plumbing_or_unclear"]:
        L.append(f"- {len(rr['plumbing_or_unclear'])} plain 'RISER' mention(s) with no fire words (plumbing / "
                 f"index): e.g. " + "; ".join(_q(c["evidence"][0], 60) + f" ({c['evidence'][0]['sheet']})"
                                             for c in rr["plumbing_or_unclear"][:3]))
    L += [f"- VERIFY: {v}" for v in rr["verify"]] + [""]

    m = r["incoming_main"]
    L += ["## 4. Incoming main", "", f"**{m['summary']}**", ""]
    shown = 0
    for c in m["candidates"]:
        if shown >= top * 3:
            break
        e = c["evidence"][0]
        L.append(f"- {c['kind']}: {c['size'] or ''} {c['term']}{' (existing)' if c['existing'] else ''}"
                 f"{' x' + str(1 + len(c['also_at'])) if c['also_at'] else ''} - {_q(e, 110)} ({cite(e)})"
                 + (f" **{c['note']}**" if c.get("note") else ""))
        shown += 1
    if len(m["candidates"]) > shown:
        L.append(f"- ... {len(m['candidates']) - shown} more in the JSON.")
    L += [f"- VERIFY: {v}" for v in m["verify"]] + [""]

    f = r["freeze"]
    L += ["## 5. Freeze / dry-system check", "", f"**{f['summary']}**", ""]
    for a in f["areas"]:
        L.append(f"### {a['area']}: {a['confidence']}")
        L.append("")
        L.append(a["verdict"] + ".")
        L.append("")
        for e in a.get("evidence_wet_ok", [])[:top]:
            L.append(f"- wet OK ({e['rule']}): {_q(e)} ({cite(e)})")
        for e in a.get("evidence_dry", [])[:top]:
            L.append(f"- dry ({e['rule']}): {_q(e)} ({cite(e)})")
        for e in a.get("evidence", [])[:top]:
            L.append(f"- {_q(e, 120)} ({cite(e)})" + (f" heat word nearby: {e['heat_words_nearby']}"
                                                      if e.get("heat_words_nearby") else ""))
        L += [f"- note: {n}" for n in a.get("notes", [])]
        L.append("")
    L += [f"- VERIFY: {v}" for v in f["verify"]] + [""]
    return "\n".join(L)


def collect(paths):
    out = []
    for p in paths:
        if os.path.isdir(p):
            for root, _, files in os.walk(p):
                out += [os.path.join(root, f) for f in sorted(files) if f.lower().endswith(".pdf")]
        elif p.lower().endswith(".pdf"):
            out.append(p)
    return sorted(dict.fromkeys(out))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="phasea", description="Phase A extras for the Bid Checker: backflow, stairs "
                                 "and standpipes, riser size, incoming main, freeze / dry check.")
    ap.add_argument("sheets", nargs="+", help="PDF files and/or folders of PDFs")
    ap.add_argument("--out", default=None, help="output folder (default: ./phasea_out)")
    ap.add_argument("--ocr", choices=("auto", "all", "none"), default="auto",
                    help="auto: OCR sheets with no text layer and civil sheets (needs tesseract)")
    args = ap.parse_args(argv)
    paths = collect(args.sheets)
    if not paths:
        print("No PDFs found.", file=sys.stderr)
        return 2
    out = args.out or os.path.join(os.getcwd(), "phasea_out")
    os.makedirs(out, exist_ok=True)
    print(f"Reading {len(paths)} PDF(s)...")
    sheets, r = run(paths, ocr=args.ocr, log=print)
    with open(os.path.join(out, "phase_a_extras.json"), "w") as f:
        json.dump(r, f, indent=1)
    md = to_md(r)
    with open(os.path.join(out, "phase_a_extras.md"), "w") as f:
        f.write(md)
    for k in ("backflow", "stairs_standpipes", "riser", "incoming_main", "freeze"):
        print(f"{k}: {r[k]['summary']}")
    print(f"-> {os.path.join(out, 'phase_a_extras.md')}")
    return 0
