"""Command line: python3 -I tools/sheetscan/scan.py SHEET.pdf [options]

Writes, per page: <stem>_p<N>.json (everything) and <stem>_p<N>.md (the summary a person reads),
plus <stem>_summary.md across pages.
"""
import argparse
import datetime
import json
import os
import re
import time

import pymupdf

from . import __version__
from .vector import read_page
from .scale import analyze, build_seg_grid
from .symbols import families, tag_counts
from .quantities import stated_quantities, tables
from .lines import inventory
from .pipes import takeoff
from .fallback import diagnose, ocr_texts, raster_lines, write_tiles, have_tesseract

SHEET_NO_RE = re.compile(r"^[A-Z]{1,3}[- .]?\d{1,3}(\.\d{1,2})?[A-Z]?$")


def _pages(spec, n):
    if not spec:
        return list(range(n))
    out = []
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-")
            out += list(range(int(a) - 1, int(b)))
        else:
            out.append(int(part) - 1)
    return [p for p in out if 0 <= p < n]


def sheet_number(sheet, tb):
    best = None
    for t in sheet["texts"]:
        s = t["text"].strip()
        if not SHEET_NO_RE.match(s):
            continue
        x0, y0, x1, y1 = t["bbox"]
        in_tb = tb and tb[0] <= x0 <= tb[2] and tb[1] <= y0 <= tb[3]
        score = t["size"] * (3 if in_tb else 1)
        if best is None or score > best[0]:
            best = (score, s)
    return best[1] if best else None


def scan_page(page, args, stem, outdir):
    t0 = time.time()
    # Work in the page's stored (unrotated) layout so text, lines, renders and OCR share one coordinate system.
    shown_rotation = page.rotation
    if shown_rotation:
        page.set_rotation(0)
    sheet = read_page(page)
    sheet["rotation"] = shown_rotation
    method, reasons = diagnose(sheet)
    if args.force_ocr:
        method, reasons = "ocr", reasons + ["--force-ocr given."]
    flags = []
    tiers = ["vector"]
    if method == "ocr":
        tiers.append("ocr")
        o = ocr_texts(page, dpi=args.ocr_dpi)
        if o is None:
            flags.append("Tesseract is not installed: no OCR. Tiles written for reading by eye (tier 3).")
            method = "tiles"
        else:
            sheet["texts"] = o
            sheet["segs"] = raster_lines(page, dpi=args.line_dpi)
            sheet["paths"] = []
            reasons.append(f"OCR read {len(o)} text lines; {len(sheet['segs'])} straight lines pulled from the image.")
            flags.append("OCR sheet: symbol counts are not available from the image. Count from tiles by eye.")

    seg_grid = build_seg_grid(sheet["segs"])
    sc = analyze(sheet, seg_grid, page if method == "vector" else None)
    syms = families(sheet, sc) if sheet["paths"] else []
    tags = tag_counts(sheet, sc)
    stated = stated_quantities(sheet, sc)
    tabs = [] if (args.no_tables or method != "vector") else tables(page, sheet, sc)
    lines = inventory(sheet, sc)
    pipes = None
    if args.pipes and method == "vector":
        w = tuple(float(v) for v in args.pipe_width.split("-")) if args.pipe_width else None
        pipes = takeoff(sheet, sc, layer_re=args.pipe_layer, color=args.pipe_color, width=w, symbol_fams=syms,
                        head_family=args.head_family)
    elif args.pipes:
        pipes = {"ran": False, "why": "Fitting takeoff needs vector linework; this sheet fell back to " + method}

    # scale flags, both phases
    for v in sc["views"]:
        c = v["check"]
        name = v["title"] or f"view {v['id']}"
        if c["trust"] == "stop":
            flags.append(f"SCALE STOP - {name}: {c['status']}. {c['note']}")
        elif c["trust"] == "check":
            flags.append(f"SCALE CHECK - {name}: {c['status']}. {c['note']}")
    if not sc["views"]:
        flags.append("No views found on this sheet (blank, title-only or all title block).")
    if method == "ocr":
        flags.append("OCR tier: scale check ran on OCR text and lines read from the image. Treat CONFIRMED as "
                     "CONFIRMED_WEAK.")
        for v in sc["views"]:
            if v["check"]["trust"] == "ok":
                v["check"]["trust"] = "check"
    if method != "vector" or args.tiles:
        write_tiles(page, outdir, f"{stem}_p{page.number + 1}", dpi=args.tile_dpi)
        tiers.append("tiles")

    tb = sc["title_block"]
    views_out = []
    for v in sc["views"]:
        views_out.append({k: v[k] for k in ("id", "title", "bbox", "declared", "declared_from", "check",
                                             "pts_per_ft", "px_per_ft_144dpi", "dims")})
    texts_out = []
    for t in sheet["texts"]:
        x0, y0, x1, y1 = t["bbox"]
        d = dict(t)
        d["view"] = sc["view_at"]((x0 + x1) / 2, (y0 + y1) / 2)
        texts_out.append(d)
    for f in syms:
        f.pop("_pids", None)

    return {
        "tool": "sheetscan", "version": __version__,
        "run_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "file": os.path.basename(args.pdf), "page": page.number + 1,
        "sheet": {"number": sheet_number(sheet, tb), "width_in": round(sheet["width"] / 72, 2),
                  "height_in": round(sheet["height"] / 72, 2), "rotation": sheet["rotation"],
                  "title_block_bbox": tb},
        "coords": "PDF points (1/72 in.), origin top-left of the page in its stored layout (before the PDF's own "
                  "rotation; see sheet.rotation). px at 144 dpi = pts x 2.",
        "method": {"used": method, "tiers_run": tiers, "reasons": reasons, "tesseract": have_tesseract()},
        "flags": flags,
        "scale": {"sheet_note": sc["sheet_scale"], "views": views_out,
                  "areas_without_scale": sc["other_areas"]},
        "symbols": syms,
        "tags": tags,
        "stated_quantities": stated,
        "tables": tabs,
        "lines": lines,
        "pipes": pipes,
        "texts": texts_out,
        "seconds": round(time.time() - t0, 2),
    }


def _md_table(rows, hdr):
    out = ["| " + " | ".join(hdr) + " |", "|" + "---|" * len(hdr)]
    for r in rows:
        out.append("| " + " | ".join(str(c).replace("|", "/") for c in r) + " |")
    return "\n".join(out)


def page_md(r):
    s = r["sheet"]
    L = [f"# Sheet Scan: {r['file']} p{r['page']}" + (f" ({s['number']})" if s["number"] else ""), "",
         f"Method: **{r['method']['used'].upper()}** (tiers run: {', '.join(r['method']['tiers_run'])}). "
         f"Sheet {s['width_in']} x {s['height_in']} in. Run {r['run_at']}, {r['seconds']} s.", ""]
    for x in r["method"]["reasons"]:
        L.append(f"- {x}")
    L += ["", "## Flags", ""]
    L += [f"- {f}" for f in r["flags"]] or ["- None."]
    L += ["", "## Scale check (bid: head spacing and coverage; after award: footage)", ""]
    if r["scale"]["sheet_note"]:
        L.append(f"Title block scale note: `{r['scale']['sheet_note']['text']}`")
        L.append("")
    rows = []
    for v in r["scale"]["views"]:
        c = v["check"]
        rows.append([v["id"], v["title"] or "-", (v["declared"] or {}).get("label", "-"), v["declared_from"] or "-",
                     c["status"], f"{c['dims_agree'] if c['dims_agree'] is not None else '-'}/{c['dims_found']}",
                     c["implied_label"] or (c["implied_factor"] or "-"), v["px_per_ft_144dpi"] or "-", c["trust"]])
    L.append(_md_table(rows, ["View", "Title", "Declared", "From", "Status", "Dims agree", "Dims say",
                              "px/ft @144", "Trust"]) if rows else "No views.")
    L += ["", "## Symbols (repeated shapes; legend samples set aside)", ""]
    rows = [[f["id"], f["shape"], f"{f['size_pts'][0]:g}x{f['size_pts'][1]:g} pt",
             f"{f['size_real_in'][0]:g}x{f['size_real_in'][1]:g} in" if f["size_real_in"] else "-",
             f["layer"] or "-", f["count"], f["legend_samples_excluded"]] for f in r["symbols"][:20]]
    L.append(_md_table(rows, ["ID", "Shape", "Size on sheet", "Real size", "Layer", "Count", "Legend excl."])
             if rows else "None found.")
    L += ["", "## Quantities stated on the drawing (theirs, not ours)", ""]
    L += [f"- `{q['text']}` -> {q['qty']}" for q in r["stated_quantities"][:30]] or ["- None found."]
    if r["tables"]:
        L.append("")
        for t in r["tables"]:
            L.append(f"- Table under `{t['title']}`: {len(t.get('rows', []))} rows" + (f" (error: {t['error']})" if "error" in t else ""))
    L += ["", "## Line inventory (top 10 by length)", ""]
    rows = [[g["layer"] or "-", g["width"], g["color"] or "-", g["segments"], g["feet_total"] if g["feet_by_view"] else "-", g["scale_trust"]]
            for g in r["lines"][:10]]
    L.append(_md_table(rows, ["Layer", "Weight", "Color", "Segments", "Feet", "Scale trust"]) if rows else "None.")
    p = r["pipes"]
    if p:
        L += ["", "## Pipe takeoff (plan view)", ""]
        if not p["ran"]:
            L.append(f"Not run: {p['why']}")
        else:
            L.append(f"Selection: {p['selection']}. Network: {p['network']}. Heads: {p['heads']}.")
            L.append("")
            L.append(_md_table([[f["size"], f["feet"], f["stated_cut_length_ft"] or "-", f["scale_trust"]]
                                for f in p["footage_by_size"]], ["Size", "Feet (measured)", "Feet (cut labels)", "Scale trust"]))
            L.append("")
            L.append(_md_table([[f["type"], f["size"], f["count"]] for f in p["fittings_summary"]],
                               ["Fitting", "Size", "Count"]))
            L.append("")
            L.append(f"Crossings with no fitting: {len(p['crossings_no_fitting'])}")
            L += [""] + [f"- {c}" for c in p["caveats"]]
    L.append("")
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="sheetscan", description="Pull takeoff data out of drawing PDFs.")
    ap.add_argument("pdf")
    ap.add_argument("--pages", help="1-based, e.g. 1,3-5 (default all)")
    ap.add_argument("--out", default=None, help="output folder (default: next to the PDF, sheetscan_out/)")
    ap.add_argument("--pipes", action="store_true", help="run the pipe/fitting takeoff (shop drawings)")
    ap.add_argument("--pipe-layer", help="regex for pipe layer names (default: guess from FP/SPRK/PIPE names)")
    ap.add_argument("--pipe-color", help="pipe stroke color, e.g. #ff0000")
    ap.add_argument("--pipe-width", help="pipe line weight range in pt, e.g. 0.5-1.2")
    ap.add_argument("--head-family", help="symbol family id to treat as heads, e.g. S3 (default: circles on pipe)")
    ap.add_argument("--force-ocr", action="store_true")
    ap.add_argument("--tiles", action="store_true", help="always write image tiles")
    ap.add_argument("--no-tables", action="store_true")
    ap.add_argument("--ocr-dpi", type=int, default=300)
    ap.add_argument("--line-dpi", type=int, default=200)
    ap.add_argument("--tile-dpi", type=int, default=150)
    args = ap.parse_args(argv)

    out = args.out or os.path.join(os.path.dirname(os.path.abspath(args.pdf)), "sheetscan_out")
    os.makedirs(out, exist_ok=True)
    stem = os.path.splitext(os.path.basename(args.pdf))[0]
    doc = pymupdf.open(args.pdf)
    rows = []
    for pno in _pages(args.pages, doc.page_count):
        r = scan_page(doc[pno], args, stem, out)
        base = os.path.join(out, f"{stem}_p{pno + 1}")
        with open(base + ".json", "w") as f:
            json.dump(r, f, indent=1)
        with open(base + ".md", "w") as f:
            f.write(page_md(r))
        stops = sum(1 for v in r["scale"]["views"] if v["check"]["trust"] == "stop")
        checks = sum(1 for v in r["scale"]["views"] if v["check"]["trust"] == "check")
        top = r["symbols"][0] if r["symbols"] else None
        rows.append([pno + 1, r["sheet"]["number"] or "-", r["method"]["used"], len(r["scale"]["views"]), stops, checks,
                     f"{top['id']} {top['shape']} x{top['count']}" if top else "-"])
        print(f"p{pno + 1}: {r['sheet']['number'] or '-'} {r['method']['used']} views={len(r['scale']['views'])} "
              f"stop={stops} check={checks} -> {base}.json")
    summary = [f"# Sheet Scan: {os.path.basename(args.pdf)} - summary", "",
               _md_table(rows, ["Page", "Sheet", "Method", "Views", "Scale stops", "Scale checks", "Top symbol"]), ""]
    with open(os.path.join(out, f"{stem}_summary.md"), "w") as f:
        f.write("\n".join(summary))
    return 0
