"""Backup methods when a sheet isn't clean vector.

Tier 1 VECTOR       text and linework straight from the PDF (default, most accurate)
Tier 2 OCR          render the page, read text with Tesseract (if installed), pull straight lines out of the
                    image, run the same scale check on that. Counts are "check me" numbers.
Tier 3 TILES        page cut into overlapping PNG tiles with a map back to sheet coordinates, for a person or
                    Claude to read by eye. Always written when tiers 1-2 can't be trusted.
"""
import json
import os
import shutil
import subprocess
import tempfile

import numpy as np
import pymupdf


def diagnose(sheet):
    """Decide which tier the page needs. Returns (method, reasons)."""
    W, H = sheet["width"], sheet["height"]
    chars = sum(len(t["text"]) for t in sheet["texts"])
    bad = sum(t["text"].count("�") + sum(1 for ch in t["text"] if 0xE000 <= ord(ch) <= 0xF8FF)
              for t in sheet["texts"])
    img = sum(max(0, min(b["bbox"][2], W) - max(b["bbox"][0], 0)) * max(0, min(b["bbox"][3], H) - max(b["bbox"][1], 0))
              for b in sheet["images"]) / (W * H)
    nd = len(sheet["paths"])
    reasons = []
    if img > 0.5 and nd < 200:
        reasons.append(f"Image covers {img:.0%} of the page with {nd} vector paths: scanned or flattened sheet.")
        return "ocr", reasons
    if chars < 40 and nd > 500:
        reasons.append(f"{nd} vector paths but only {chars} characters of text: text was exported as linework.")
        return "ocr", reasons
    if chars and bad / chars > 0.05:
        reasons.append(f"{bad} of {chars} text characters are unreadable (font has no text map).")
        return "ocr", reasons
    if img > 0.25:
        reasons.append(f"Mixed sheet: images cover {img:.0%} (pasted scan or detail). Vector numbers cover only "
                       f"the vector part; check the image areas by eye.")
    return "vector", reasons


def have_tesseract():
    return shutil.which("tesseract") is not None


def render_gray(page, dpi):
    pix = page.get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY, alpha=False)
    a = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width)
    return a, pix


def _tess(png, psm=11):
    r = subprocess.run(["tesseract", png, "stdout", "--psm", str(psm), "tsv"], capture_output=True, text=True,
                       timeout=600)
    rows = []
    lines = r.stdout.splitlines()
    if not lines:
        return rows
    hdr = lines[0].split("\t")
    for ln in lines[1:]:
        f = ln.split("\t")
        if len(f) != len(hdr):
            continue
        d = dict(zip(hdr, f))
        if d.get("text", "").strip() and float(d.get("conf", -1)) >= 30:
            rows.append(d)
    return rows


def _group_words(rows):
    """Tesseract words -> text lines (same block/par/line)."""
    lines = {}
    for d in rows:
        k = (d["block_num"], d["par_num"], d["line_num"])
        lines.setdefault(k, []).append(d)
    out = []
    for ws in lines.values():
        ws.sort(key=lambda d: int(d["left"]))
        x0 = min(int(d["left"]) for d in ws)
        y0 = min(int(d["top"]) for d in ws)
        x1 = max(int(d["left"]) + int(d["width"]) for d in ws)
        y1 = max(int(d["top"]) + int(d["height"]) for d in ws)
        conf = sum(float(d["conf"]) for d in ws) / len(ws)
        out.append({"text": " ".join(d["text"] for d in ws), "px": (x0, y0, x1, y1), "conf": round(conf, 1)})
    return out


def ocr_texts(page, dpi=300):
    """OCR the page twice (as is, and turned 90 deg for vertical dimension strings). Returns texts in sheet
    points, same shape as vector texts plus 'conf'."""
    if not have_tesseract():
        return None
    from PIL import Image
    gray, pix = render_gray(page, dpi)
    s = 72.0 / dpi
    H_px, W_px = gray.shape
    out = []
    with tempfile.TemporaryDirectory() as td:
        p0 = os.path.join(td, "p0.png")
        Image.fromarray(gray).save(p0)
        for t in _group_words(_tess(p0)):
            x0, y0, x1, y1 = t["px"]
            h = (y1 - y0) * s
            out.append({"text": t["text"], "bbox": [x0 * s, y0 * s, x1 * s, y1 * s], "dir": [1.0, 0.0],
                        "size": round(h, 2), "conf": t["conf"], "ocr": True})
        # vertical text reads bottom-to-top on drawings: rotate image 90 deg clockwise to make it horizontal
        rot = np.rot90(gray, k=-1)
        p1 = os.path.join(td, "p1.png")
        Image.fromarray(np.ascontiguousarray(rot)).save(p1)
        for t in _group_words(_tess(p1)):
            rx0, ry0, rx1, ry1 = t["px"]
            # rotated (clockwise) coords -> original: x = ry, y = H_px - 1 - rx
            ox0, ox1 = ry0, ry1
            oy0, oy1 = H_px - 1 - rx1, H_px - 1 - rx0
            out.append({"text": t["text"], "bbox": [ox0 * s, oy0 * s, ox1 * s, oy1 * s], "dir": [0.0, -1.0],
                        "size": round((ry1 - ry0) * s, 2), "conf": t["conf"], "ocr": True})
    return out


def raster_lines(page, dpi=200, min_len_in=0.12, dark=200):
    """Horizontal and vertical straight lines pulled out of a rendered page (no OpenCV needed).
    Returns segments in sheet points (x0, y0, x1, y1, -1)."""
    gray, _ = render_gray(page, dpi)
    blk = gray < dark
    minpx = int(min_len_in * dpi)
    s = 72.0 / dpi
    segs = []
    for arr, horiz in ((blk, True), (blk.T, False)):
        active = {}
        for r in range(arr.shape[0]):
            row = arr[r]
            d = np.diff(np.concatenate(([0], row.view(np.uint8), [0])).astype(np.int8))
            st, en = np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]
            keep = (en - st) >= minpx
            new_active = {}
            for a, b in zip(st[keep], en[keep]):
                key = None
                for (ka, kb), v in active.items():
                    if abs(ka - a) <= 2 and abs(kb - b) <= 2:
                        key = (ka, kb)
                        break
                if key:
                    v = active.pop(key)
                    v[1] = r
                    new_active[(a, b)] = v
                else:
                    new_active[(a, b)] = [r, r, a, b]
            for v in active.values():
                segs.append((v, horiz))
            active = new_active
        for v in active.values():
            segs.append((v, horiz))
    out = []
    for (r0, r1, a, b), horiz in segs:
        if r1 - r0 > 0.06 * dpi:  # thicker than ~1/16 in.: a filled area, not a line
            continue
        c = (r0 + r1 + 1) / 2.0
        if horiz:
            out.append((a * s, c * s, b * s, c * s, -1))
        else:
            out.append((c * s, a * s, c * s, b * s, -1))
    return out


def write_tiles(page, outdir, stem, dpi=150, cols=3, rows=2, overlap=0.06):
    """Overlapping PNG tiles + an index that maps tile pixels back to sheet points."""
    os.makedirs(outdir, exist_ok=True)
    W, H = page.rect.width, page.rect.height
    tw, th = W / cols, H / rows
    ox, oy = tw * overlap, th * overlap
    idx = []
    for j in range(rows):
        for i in range(cols):
            clip = pymupdf.Rect(max(0, i * tw - ox), max(0, j * th - oy), min(W, (i + 1) * tw + ox),
                                min(H, (j + 1) * th + oy))
            pix = page.get_pixmap(dpi=dpi, clip=clip)
            fn = f"{stem}_tile_r{j + 1}c{i + 1}.png"
            pix.save(os.path.join(outdir, fn))
            idx.append({"file": fn, "clip_pts": [round(v, 2) for v in clip], "px_per_pt": dpi / 72.0,
                        "to_sheet": "x_pts = clip_pts[0] + px / px_per_pt ; y_pts = clip_pts[1] + py / px_per_pt"})
    with open(os.path.join(outdir, f"{stem}_tiles.json"), "w") as f:
        json.dump({"dpi": dpi, "tiles": idx}, f, indent=1)
    return idx
