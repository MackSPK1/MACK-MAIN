"""Known-answer tests for Phase A extras on tiny synthetic sheets.
Run:  python3 -m pytest -q tools/sheetscan/tests/test_phasea.py"""
import json
import os
import sys

import pymupdf
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from sheetscan import phasea as pa  # noqa: E402

W, H = 1728, 1152  # 24 x 16 in.


def sheet(path, number, notes, size=9):
    """notes: list of (x, y, [lines]) placed top-left at x, y, lines 1.25 x size apart. Title block number at
    the lower right, a vertical title-block line at 0.85 W."""
    doc = pymupdf.open()
    pg = doc.new_page(width=W, height=H)
    pg.draw_line((0.85 * W, 0), (0.85 * W, H))
    pg.insert_text((0.87 * W, H - 40), number, fontsize=28)
    for x, y, lines in notes:
        for i, t in enumerate(lines):
            pg.insert_text((x, y + i * size * 1.25), t, fontsize=size)
    doc.save(path)
    return path


def big(x, y, title):
    return (x, y, [title])


@pytest.fixture(scope="module")
def setdir(tmp_path_factory):
    d = tmp_path_factory.mktemp("phasea")
    # fire protection sheet: fire backflow split over three lines, riser in the riser room
    sheet(str(d / "FP-101.pdf"), "FP-101", [
        (100, 100, ['6" DOUBLE CHECK', "DETECTOR ASSEMBLY ON", "FIRE SERVICE IN FIRE RISER ROOM 004"]),
        (100, 300, ['4" FIRE SPRINKLER RISER, SEE DETAIL 3/FP-501']),
        (100, 400, ["150MM FIRE MAIN TO STANDPIPE"]),
    ])
    # plumbing: domestic RPZ (must not be the fire backflow) and an abbreviation list
    sheet(str(d / "P-101.pdf"), "P-101", [
        (100, 100, ['2" RPZ BACKFLOW PREVENTER ON DOMESTIC', "WATER SERVICE, SEE DETAIL 4/P-501"]),
        (900, 80, ["PLUMBING ABBREVIATIONS"]),
        (900, 100, ["AFF", "BFP", "CW", "DCVA", "HW", "RPZ"]),
        (960, 100, ["ABOVE FINISHED FLOOR", "BACKFLOW PREVENTER", "COLD WATER", "DOUBLE CHECK VALVE ASSEMBLY",
                    "HOT WATER", "REDUCED PRESSURE ZONE"]),
    ])
    # code sheet: stories, height, existing standpipes, FDC
    sheet(str(d / "G-001.pdf"), "G-001", [
        (100, 100, ["BUILDING DATA", "NUMBER OF STORIES: 6", "BUILDING HEIGHT: 72'-0\"",
                    "CONSTRUCTION TYPE: IB, FULLY SPRINKLERED NFPA 13"]),
        (100, 300, ["EXISTING CLASS I STANDPIPE TO REMAIN IN EACH EXIT STAIR."]),
        (100, 400, ["FDC LOCATION TO BE COORDINATED WITH FIRE DEPARTMENT."]),
    ])
    # floor plans with stairs (same names on two levels, one on one level)
    sheet(str(d / "A-101.pdf"), "A-101", [
        (300, 300, ["STAIR A"]), (1000, 300, ["STAIR B"]), (600, 700, ["STAIR 3"]),
        (300, 1000, ["1ST FLOOR PLAN"]),
    ], size=10)
    sheet(str(d / "A-102.pdf"), "A-102", [
        (300, 300, ["STAIR A"]), (1000, 300, ["STAIR B"]), (300, 1000, ["2ND FLOOR PLAN"]),
    ], size=10)
    # civil: service, tap, by others
    sheet(str(d / "C-501.pdf"), "C-501", [
        (200, 200, ['8" DIP FIRE SERVICE', "TO BUILDING"]),
        (200, 300, ['TAP EXISTING 12" WATER MAIN W/', "TAPPING SLEEVE AND VALVE"]),
        (200, 400, ["FIRE SERVICE TO 1'-0\" ABOVE FINISHED FLOOR", "BY SITE CONTRACTOR"]),
        (700, 200, ["EXISTING FIRE HYDRANT"]),
    ])
    return d


@pytest.fixture(scope="module")
def result(setdir):
    paths = pa.collect([str(setdir)])
    _, r = pa.run(paths, ocr="none", log=lambda *a: None)
    return r


# ------------------------------------------------------------------ helpers

def test_sizes():
    got = [z[1] for z in pa.sizes_in('6" FIRE, 1-1/2" CW, 1 1/4" HW, 150MM MAIN, 4 IN. RISER, 10\'-6" CLG, Ø8')]
    assert got == ['6"', '1-1/2"', '1-1/4"', '6"', '4"', '8"']


def test_norm_ocr_degree():
    assert pa.norm("8° fire service") == '8" FIRE SERVICE'
    assert pa.norm("6” ductile") == '6" DUCTILE'


def test_paragraph_join():
    lines = [{"text": t, "bbox": [100, 100 + i * 11, 300, 109 + i * 11], "dir": (1.0, 0.0), "size": 9,
              "src": "vector"} for i, t in enumerate(["TPO ROOF MEMBRANE OVER RIGID", "INSU-", "LATION ON DECK"])]
    p = pa.paragraphs(lines)
    assert len(p) == 1 and p[0]["text"] == "TPO ROOF MEMBRANE OVER RIGID INSULATION ON DECK"


def test_sheet_numbers(result):
    nums = sorted(s["sheet"] for s in result["sheets"])
    assert nums == ["A-101", "A-102", "C-501", "FP-101", "G-001", "P-101"]


# ------------------------------------------------------------------ 1. backflow

def test_fire_backflow(result):
    b = result["backflow"]
    assert b["fire"], b
    top = b["fire"][0]
    assert top["type"] == "DCDA"
    assert top["size"] == '6"'
    assert any("RISER ROOM" in w for w in top["location_words_inside"])
    assert top["evidence"][0]["sheet"] == "FP-101"
    assert "6\" DCDA" in b["summary"]


def test_domestic_rpz_not_fire(result):
    b = result["backflow"]
    assert all("P-101" != c["evidence"][0]["sheet"] for c in b["fire"])
    dom = [c for c in b["domestic"] if c["type"] == "RPZ"]
    assert dom and dom[0]["size"] == '2"'
    # the abbreviation list entries are legend only
    assert any(c["evidence"][0]["sheet"] == "P-101" for c in b["legend_only"])


def test_domestic_only_set(setdir):
    _, r = pa.run([str(setdir / "P-101.pdf")], ocr="none", log=lambda *a: None)
    assert r["backflow"]["fire"] == []
    assert r["backflow"]["summary"].startswith("No fire-service backflow")


# ------------------------------------------------------------------ 2. stairs / standpipes

def test_stairs(result):
    s = result["stairs_standpipes"]
    names = [x["name"] for x in s["stairs"]]
    assert names == ["STAIR 3", "STAIR A", "STAIR B"] or sorted(names) == ["STAIR 3", "STAIR A", "STAIR B"]
    a = next(x for x in s["stairs"] if x["name"] == "STAIR A")
    assert a["sheets"] == ["A-101", "A-102"]
    assert set(a["levels"]) >= {"1ST FLOOR", "2ND FLOOR"}
    assert s["standpipe_requirement"] == "required"
    assert any("Standpipe per stair: 3" in v for v in s["verify"])
    assert any("STAIR 3" in v and "one sheet" in v for v in s["verify"])


def test_standpipe_text(result):
    sp = result["stairs_standpipes"]["standpipe_fdc_text"]
    st = [e for e in sp if "STANDPIPE" in e["term"] and e["sheet"] == "G-001"]
    assert st and st[0]["existing"] and st[0].get("class") == "CLASS I"
    assert any("FDC" in e["term"] for e in sp)
    assert result["stairs_standpipes"]["stories"][0]["value"] == 6


def test_low_building_no_standpipe(tmp_path):
    p = sheet(str(tmp_path / "G-001.pdf"), "G-001", [(100, 100, ["NUMBER OF STORIES: 2",
                                                                  "BUILDING HEIGHT: 28'-0\""])])
    _, r = pa.run([p], ocr="none", log=lambda *a: None)
    assert r["stairs_standpipes"]["standpipe_requirement"] == "check"


# ------------------------------------------------------------------ 3. riser

def test_riser_sizes(result):
    r = result["riser"]
    by = {c["term"]: c for c in r["fire"]}
    assert by["FIRE SPRINKLER RISER"]["sizes"] == ['4"']
    assert by["FIRE MAIN"]["sizes"] == ['6"']  # 150 mm
    assert '4"' in r["summary"]


# ------------------------------------------------------------------ 4. incoming main

def test_incoming_main(result):
    m = result["incoming_main"]
    fs = [c for c in m["candidates"] if c["kind"] == "fire service" and c["size"]]
    assert fs and fs[0]["size"] == '8"' and fs[0]["evidence"][0]["sheet"] == "C-501"
    wm = [c for c in m["candidates"] if c["kind"] == "water main / service" and c["size"] == '12"']
    assert wm, "12 in. water main not found"
    kinds = {c["kind"] for c in m["candidates"]}
    assert {"pipe material", "tap / connection", "hydrant", "who provides"} <= kinds
    assert "BY SITE CONTRACTOR" in m["summary"]
    assert 'Fire service line: 8"' in m["summary"]


# ------------------------------------------------------------------ 5. freeze / dry

def _freeze(tmp_path, name, notes):
    p = sheet(str(tmp_path / f"{name}.pdf"), name, notes)
    _, r = pa.run([p], ocr="none", log=lambda *a: None)
    return r["freeze"]


def test_vented_attic_dry(tmp_path):
    f = _freeze(tmp_path, "A-301", [
        (100, 100, ["R-38 BLOWN INSULATION ON TOP OF", "GYPSUM BOARD CEILING"]),
        (100, 200, ["VENTED ATTIC - CONTINUOUS RIDGE VENT", "AND VENTED SOFFIT"]),
        (100, 300, ["PRE-ENGINEERED WOOD ROOF TRUSSES @ 24\" O.C."]),
        (100, 600, ["BUILDING SECTION"]),
    ])
    a = f["areas"][0]
    assert a["verdict"].startswith("DRY SYSTEM LIKELY")
    assert a["evidence_dry"] and not a["evidence_wet_ok"]


def test_rigid_above_deck_wet(tmp_path):
    f = _freeze(tmp_path, "A-302", [
        (100, 100, ["TPO ROOF MEMBRANE OVER 4\" POLYISO RIGID", "INSULATION OVER METAL DECK"]),
        (100, 200, ["3\" SOUND BATT INSULATION ABOVE ALL CEILINGS"]),
        (100, 300, ["ENTRY CANOPY - SEE 5/A-501"]),
        (100, 600, ["WALL SECTION"]),
    ])
    a = f["areas"][0]
    assert a["verdict"].startswith("WET OK")
    assert a["evidence_wet_ok"] and not a["evidence_dry"]  # the sound batt is not the thermal line
    assert f["acoustic_batt_notes"]
    canopy = next(x for x in f["areas"] if x["area"].startswith("canopy"))
    assert canopy["confidence"] == "likely" and canopy["mentions"] == 1
    assert "EXTENDS OUT OVER 4 FT" in canopy["verdict"]  # house rule, Rod Dec 14: projection over 4 ft, not height


def test_mixed_roofs(tmp_path):
    f = _freeze(tmp_path, "A-303", [
        (100, 100, ["EPDM ROOF MEMBRANE OVER TAPERED RIGID INSULATION", "OVER CONCRETE DECK"]),
        (100, 300, ["R-49 BLOWN INSULATION IN VENTED ATTIC"]),
    ])
    assert f["areas"][0]["verdict"].startswith("MIXED")


# ------------------------------------------------------------------ CLI

def test_cli_writes_files(setdir, tmp_path):
    out = tmp_path / "out"
    assert pa.main([str(setdir / "FP-101.pdf"), str(setdir / "C-501.pdf"), "--out", str(out), "--ocr", "none"]) == 0
    r = json.load(open(out / "phase_a_extras.json"))
    assert r["backflow"]["fire"][0]["type"] == "DCDA"
    md = open(out / "phase_a_extras.md").read()
    for h in ("## 1. Backflow", "## 2. Stairs", "## 3. Riser", "## 4. Incoming main", "## 5. Freeze"):
        assert h in md
    assert "FP-101 p1" in md
