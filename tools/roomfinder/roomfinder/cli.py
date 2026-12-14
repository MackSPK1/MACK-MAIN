"""python3 -I tools/roomfinder/find_rooms.py SHEET.pdf [--view CEILING] [--out DIR]

Finds the ceiling plan view(s) on the sheet, checks their scale with Sheet Scan (STOP = no rooms), finds the
rooms and writes <stem>_rooms.json (rooms, rectangles for the head count solver, openings, ceilings, flags),
<stem>_rooms.png (overlay to check by eye) and <stem>_rooms.md (summary).
"""
import argparse
import datetime
import json
import os
import re
import sys

import numpy as np
import pymupdf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "sheetscan"))

from sheetscan.vector import read_page  # noqa: E402
from sheetscan.scale import analyze  # noqa: E402

from . import __version__  # noqa: E402
from .core import View, find_rooms  # noqa: E402
from .walls import wall_heights  # noqa: E402

STOP = ("MISMATCH", "INCONCLUSIVE", "NO_SCALE", "NTS")


def pick_views(sc, want):
    rx = re.compile(want, re.I)
    return [v for v in sc["views"] if v["title"] and rx.search(v["title"])]


def overlay(res, path):
    from PIL import Image
    dbg = res["_debug"]
    img = dbg["img"]
    lab = dbg["labels"]
    rgb = np.stack([img] * 3, 2).astype(np.uint8)
    rng = np.random.RandomState(7)
    for r in res["rooms"]:
        m = lab == r["_label"]
        col = rng.randint(80, 230, 3)
        rgb[m] = (0.55 * col + 0.45 * rgb[m]).astype(np.uint8)
    Image.fromarray(rgb).save(path)


def md(out, sheet_label):
    L = [f"# Room Finder: {sheet_label}", ""]
    for v in out["views"]:
        s = v["summary"]
        L += [f"## {v['title']}", "",
              f"Scale {v['scale']['status']} ({v['px_per_ft_144dpi']} px/ft at 144 dpi). "
              f"{s['rooms']} rooms, {s['closed_openings']} openings closed as doors, {s['open_gaps']} wide gaps left open.",
              ""]
        L.append("| # | Room | Tags | sf | Ceiling | Flags |")
        L.append("|---|---|---|---|---|---|")
        for r in v["rooms"]:
            c = r["ceiling"]
            ceil = ", ".join(c["types"] + c["finish"] + [f"{h:g} ft" for h in c["heights_ft"]]) or "-"
            L.append(f"| {r['id']} | {r['name']} | {' '.join(r['numbers']) or '-'} | {r['area_sf']} | {ceil} | "
                     f"{'; '.join(r['flags']) or ''} |")
        if v["flags"]:
            L += ["", "Flags:"] + [f"- {f}" for f in v["flags"]]
        wh = v.get("wall_heights")
        if wh and (wh["legend"] or wh["tags"]):
            L += ["", "Wall heights legend: " + ", ".join(f"{k} = {x}" for k, x in wh["legend"].items())]
            part = [t for t in wh["tags"] if t["full_height"] is False]
            unk = [t for t in wh["tags"] if t["full_height"] is None]
            L.append(f"Wall tags read: {len(wh['tags'])}; below the ceiling: {len(part)}; can't tell: {len(unk)}")
            for t in part[:20]:
                L.append(f"- {t['text']} at {t['at']}: {t['height']} - half wall, not a separation for the 6 ft rule")
            for t in unk[:20]:
                L.append(f"- {t['text']} at {t['at']}: {t['height']} - check against the ceiling over it")
        L.append("")
    L += ["Counting aid, not the count of record. Check every outline against the sheet before solving "
          "(Dec 8 lesson). Doors count as walls; cased openings closed as doors are listed in the JSON (openings)."]
    return "\n".join(L)


RATE_ROWS = (  # suggested Greg Rates row by room name: a suggestion for Rod, never a price
    (("GARAGE", "PARKING"), "D10/D11 ordinary hazard garage (open = dry D10, heated = wet D11)"),
    (("RETAIL", "COMMERCIAL", "TENANT"), "D12 ordinary hazard retail / commercial"),
    (("ATTIC", "INTERSTITIAL"), "D7-D9 attic / interstitial: Rod's call"),
    (("MECH", "ELEC", "TRASH", "STORAGE", "STOR.", "BOILER", "PUMP", "RISER", "IT ", "IDF", "MDF"), "Rod picks (OH?)"),
)


def rate_hint(name):
    up = name.upper() + " "
    for words, row in RATE_ROWS:
        if any(w in up for w in words):
            return row
    return "D6 light hazard floors"


def roomcount_csv(out, path):
    """Paste-ready block for the Room Count sheet: A (room) and B (sq ft, heavy), plus a suggested rate row."""
    import csv
    small = []
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Room or area", "Sq ft", "Suggested rate (Greg Rates row)"])
        for v in out["views"]:
            m = re.search(r"UNIT\s+([0-9A-Z-]+)", v["title"] or "", re.I)
            pre = (m.group(1) + " ") if m else ""
            for r in v["rooms"]:
                p0 = "" if r["numbers"] and r["numbers"][0].startswith(pre.strip() + "-") else pre
                label = f"{p0}{' '.join(r['numbers'])} {r['name']}".replace("  ", " ").strip()
                if not r["numbers"]:
                    label += " (check)"
                if r["area_sf"] < 10 and not r["numbers"]:
                    small.append(f"{label} {r['area_sf']} sf")
                    continue
                w.writerow([label, round(r["area_sf"]), rate_hint(r["name"])])
    return small


def main(argv=None):
    ap = argparse.ArgumentParser(description="Rooms off a reflected ceiling plan.")
    ap.add_argument("pdf")
    ap.add_argument("--page", type=int, default=1)
    ap.add_argument("--view", default=r"CEILING|RCP|REFLECTED", help="regex on the view title")
    ap.add_argument("--box", help="x0,y0,x1,y1 view box in 144-dpi px (overrides the view search)")
    ap.add_argument("--ppf", type=float, help="px per ft at 144 dpi, with --box. A person's call: say why in --why")
    ap.add_argument("--why", default="")
    ap.add_argument("--door-max", type=float, default=6.5)
    ap.add_argument("--out", default="roomfinder_out")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    doc = pymupdf.open(a.pdf)
    page = doc[a.page - 1]
    if page.rotation:
        page.set_rotation(0)
    sheet = read_page(page)
    sc = analyze(sheet, None, page)
    stem = os.path.splitext(os.path.basename(a.pdf))[0]
    views = []
    if a.box:
        if not a.ppf:
            ap.error("--box needs --ppf")
        b = [float(x) / 2 for x in a.box.split(",")]
        views.append((View(page, b, a.ppf, "box " + a.box, {"status": "SET BY HAND", "note": a.why}), None))
    else:
        for v in pick_views(sc, a.view):
            c = v["check"]
            if c["status"] in STOP:
                print(f"STOP: {v['title']}: scale {c['status']}. {c['note']} No rooms off this view.", file=sys.stderr)
                continue
            views.append((View(page, v["bbox"], v["px_per_ft_144dpi"], v["title"], c), v))
    if not views:
        print("No ceiling plan view with a usable scale on this sheet.", file=sys.stderr)
        return 2
    out = {"tool": "roomfinder", "version": __version__, "run_at": datetime.datetime.now().isoformat(timespec="seconds"),
           "file": os.path.basename(a.pdf), "page": a.page,
           "coords": "full-sheet px at 144 dpi (PDF points x 2, origin top-left)", "views": []}
    results = [find_rooms(page, vw, door_max_ft=a.door_max) for vw, _ in views]
    wh = wall_heights(page, [h for res in results for r in res["rooms"] for h in r["ceiling"]["heights_ft"]])
    for i, ((vw, v), res) in enumerate(zip(views, results)):
        overlay(res, os.path.join(a.out, f"{stem}_rooms_{i + 1}.png"))
        res.pop("_debug")
        for r in res["rooms"]:
            r.pop("_label", None)
        out["views"].append({"title": vw.title, "bbox_px": [round(x * 2) for x in vw.bbox],
                             "px_per_ft_144dpi": vw.ppf144,
                             "scale": {k: vw.scale_status.get(k) for k in ("status", "note")} if vw.scale_status else None,
                             "wall_heights": wh, **res})
    jp = os.path.join(a.out, f"{stem}_rooms.json")
    json.dump(out, open(jp, "w"), indent=1)
    small = roomcount_csv(out, os.path.join(a.out, f"{stem}_roomcount.csv"))
    text = md(out, stem)
    if small:
        text += "\n\nLeft out of the Room Count CSV (untagged, under 10 sf: chases, shafts, wall cavities - check):\n" + \
            "\n".join(f"- {x}" for x in small) + "\n"
    open(os.path.join(a.out, f"{stem}_rooms.md"), "w").write(text)
    for v in out["views"]:
        print(f"{stem}: {v['title']}: {v['summary']}")
    return 0
