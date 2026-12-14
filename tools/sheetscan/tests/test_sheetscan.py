"""Known-answer tests on synthetic sheets.   Run:  python3 -m pytest -q tools/sheetscan/tests"""
import json
import os
import shutil
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

import make_fixtures as mf  # noqa: E402
from sheetscan import units  # noqa: E402
from sheetscan import fallback  # noqa: E402
from sheetscan.cli import main  # noqa: E402


@pytest.fixture(scope="module")
def fx(tmp_path_factory):
    d = tmp_path_factory.mktemp("fx")
    a = mf.sheet_a(str(d / "sheet_a.pdf"))
    mf.sheet_b(str(d / "sheet_b.pdf"))
    mf.sheet_half(a, str(d / "sheet_half.pdf"))
    mf.sheet_a(str(d / "sheet_wrong.pdf"), rcp_note='SCALE: 1/8" = 1\'-0"')
    mf.sheet_scan(a, str(d / "sheet_scan.pdf"))
    import pymupdf
    doc = pymupdf.open(str(d / "sheet_b.pdf"))
    doc[0].set_rotation(90)
    doc.save(str(d / "sheet_rot.pdf"))
    return d


def run(fx, name, *extra):
    out = fx / "out"
    main([str(fx / f"{name}.pdf"), "--out", str(out), *extra])
    return json.load(open(out / f"{name}_p1.json"))


def views(r):
    return {v["title"].split()[-1] if v["title"] else v["id"]: v for v in r["scale"]["views"]}


# ------------------------------------------------------------------ parsing

@pytest.mark.parametrize("txt,factor", [
    ('SCALE: 1/4" = 1\'-0"', 48), ('1/8"=1\'-0"', 96), ('3/32" = 1\' - 0"', 128), ('1 1/2" = 1\'-0"', 8),
    ('1" = 20\'', 240), ("1/4” = 1’-0”", 48), ("SCALE: 1:100", 100)])
def test_parse_scale(txt, factor):
    assert units.parse_scale(txt)["factor"] == factor


def test_parse_scale_words():
    assert units.parse_scale("N.T.S.")["kind"] == "nts"
    assert units.parse_scale("SCALE: AS NOTED")["kind"] == "as_noted"
    assert units.parse_scale("ROOM 101") is None


@pytest.mark.parametrize("txt,inches", [
    ("12'-6\"", 150), ("12' - 6 1/2\"", 150.5), ("0'-8\"", 8), ("12'", 144), ("9'-0", 108),
    ("12'-6½\"", 150.5), ("(12'-6\")", 150), ("2\"", None), ("10'-0\" A.F.F.", None)])
def test_parse_dim(txt, inches):
    assert units.parse_dim(txt) == inches


@pytest.mark.parametrize("txt,size,cut", [
    ('1"', 1, None), ('1-1/4"', 1.25, None), ('2 1/2"Ø', 2.5, None), ('1" 10\'-6"', 1, 126),
    ('1-1/4" SCH 10', 1.25, None)])
def test_parse_pipe(txt, size, cut):
    r = units.parse_pipe_label(txt)
    assert r["size_in"] == size and r["cut_in"] == cut


@pytest.mark.parametrize("txt", ['7"', "ROOM 101", '2" ROOM', '1" = 20\''])
def test_not_pipe(txt):
    assert units.parse_pipe_label(txt) is None


# ------------------------------------------------------------------ scale check

def test_scale_confirmed(fx):
    v = views(run(fx, "sheet_a"))
    assert v["RCP"]["check"]["status"] == "CONFIRMED" and v["RCP"]["px_per_ft_144dpi"] == 36.0
    assert v["OVERALL"]["check"]["status"] == "CONFIRMED" and v["OVERALL"]["px_per_ft_144dpi"] == 18.0
    assert v["HANGER"]["check"]["status"] == "NTS" and v["HANGER"]["pts_per_ft"] is None


def test_scale_half_size_print(fx):
    r = run(fx, "sheet_half")
    v = views(r)
    for k in ("RCP", "OVERALL"):
        c = v[k]["check"]
        assert c["status"] == "MISMATCH" and c["trust"] == "stop" and "half-size" in c["note"]
    assert any("SCALE STOP" in f for f in r["flags"])


def test_scale_wrong_note(fx):
    v = views(run(fx, "sheet_wrong"))
    assert v["RCP"]["check"]["status"] == "MISMATCH"
    assert v["RCP"]["check"]["implied_label"] == "1/4\" = 1'-0\""
    assert v["OVERALL"]["check"]["status"] == "CONFIRMED"


# ------------------------------------------------------------------ symbols, quantities

def test_symbols_and_legend(fx):
    r = run(fx, "sheet_a")
    heads = [f for f in r["symbols"] if f["shape"].startswith("circle")]
    assert len(heads) == 1 and heads[0]["count"] == mf.EXPECT["sheet_a"]["heads"]
    assert heads[0]["legend_samples_excluded"] == 1
    lights = [f for f in r["symbols"] if f["shape"] == "rect"]
    assert lights[0]["count"] == 6 and lights[0]["size_real_in"] == [6.0, 12.0]
    assert not any(f["shape"] == "path" and f["parts"] == 1 and f["count"] > 10 for f in r["symbols"])  # no ticks


def test_stated_quantities_and_schedule(fx):
    r = run(fx, "sheet_a")
    assert [q["qty"] for q in r["stated_quantities"]] == [24]
    t = r["tables"][0]
    assert t["title"] == "SPRINKLER HEAD SCHEDULE"
    assert t["rows"][1:] == [["A", "PENDENT QR", "24"], ["B", "SIDEWALL", "6"], ["C", "DRY PENDENT", "4"]]


# ------------------------------------------------------------------ pipe / fittings

def _fit(r):
    s = {}
    for f in r["pipes"]["fittings_summary"]:
        s[f["type"]] = s.get(f["type"], 0) + f["count"]
    return s


@pytest.mark.parametrize("name", ["sheet_b", "sheet_rot"])
def test_pipe_takeoff(fx, name):
    r = run(fx, name, "--pipes")
    p = r["pipes"]
    assert p["ran"] and p["selection"]["auto_layer"]
    s = _fit(r)
    assert s["90 elbow"] == 2
    assert s["reducing tee"] == 2
    assert s["cross"] == 1
    assert s["reducer"] == 1
    assert s["head outlet (end of line)"] == 4
    assert s["head outlet (on line)"] == 2
    assert s["open end (cap, riser or drop: check)"] == 4
    assert len(p["crossings_no_fitting"]) == 1
    ft = {f["size"]: f["feet"] for f in p["footage_by_size"]}
    assert ft == {'4"': 50.0, '2-1/2"': 20.0, '1-1/4"': 70.0, "unknown size": 8.0}
    cut = {f["size"]: f["stated_cut_length_ft"] for f in p["footage_by_size"]}
    assert cut['4"'] == 40.0 and cut['2-1/2"'] == 20.0


def test_rotated_page_coords(fx):
    r = run(fx, "sheet_rot")
    assert r["sheet"]["rotation"] == 90 and r["sheet"]["width_in"] == 36.0


def test_pipes_need_selection(fx):
    r = run(fx, "sheet_a", "--pipes")
    assert r["pipes"]["ran"] is False and "pipe layer" in r["pipes"]["why"]


# ------------------------------------------------------------------ fallbacks

@pytest.mark.skipif(not fallback.have_tesseract(), reason="tesseract not installed")
def test_ocr_tier(fx):
    r = run(fx, "sheet_scan")
    assert r["method"]["used"] == "ocr"
    v = views(r)
    assert v["RCP"]["check"]["status"] == "CONFIRMED" and v["RCP"]["check"]["trust"] == "check"
    assert v["RCP"]["px_per_ft_144dpi"] == 36.0
    assert any(q["qty"] == 24 for q in r["stated_quantities"])
    assert os.path.exists(fx / "out" / "sheet_scan_p1_tiles.json")


def test_tiles_tier_without_tesseract(fx, monkeypatch):
    monkeypatch.setattr(fallback.shutil, "which", lambda name: None)
    r = run(fx, "sheet_scan")
    assert r["method"]["used"] == "tiles"
    assert any("Tesseract is not installed" in f for f in r["flags"])
    idx = json.load(open(fx / "out" / "sheet_scan_p1_tiles.json"))
    assert len(idx["tiles"]) == 6


# ------------------------------------------------------------------ bundled copy in the skill

def test_skill_bundle_matches_source():
    """The copy inside the mack-two-phase-plan-review skill must match tools/sheetscan. Fix: run bundle.sh."""
    import filecmp
    root = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
    src = os.path.join(root, "tools", "sheetscan")
    dst = os.path.join(root, "plugins", "mack-fire-division", "skills", "mack-two-phase-plan-review", "scripts",
                       "sheetscan")
    if not os.path.isdir(dst):
        pytest.skip("plugin not in this checkout")
    pairs = [("scan.py", "scan.py"), ("phasea.py", "phasea.py"), ("README.md", "README.md")]
    pairs += [(f"sheetscan/{f}", f"sheetscan/{f}") for f in os.listdir(os.path.join(src, "sheetscan")) if f.endswith(".py")]
    stale = [a for a, b in pairs if not filecmp.cmp(os.path.join(src, a), os.path.join(dst, b), shallow=False)]
    assert not stale, f"skill copy is stale: {stale}. Run tools/sheetscan/bundle.sh"
