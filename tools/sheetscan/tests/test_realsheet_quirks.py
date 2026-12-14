"""Real-sheet quirks found on the Commerce IV GMP set (Dec 14, 2026), rebuilt synthetically.

1. Gyp ceiling hatch (Revit speckle: 1-pt gray dashes) crossing every dimension line.
2. White text masks (unstroked white fills) behind dimension text: their edges sat at the text ends.
3. Revit dimension ticks drawn as two halves that start on the dimension line.
4. Ceiling tags "GYP-1 | 9'-0"": the height is not a dimension string.
5. A view with no dimensions but a 2x2 ACT grid: the grid is a second ruler (Rod, Dec 14).
Before the fixes, 1-3 turned a good 1/4" sheet into INCONCLUSIVE / STOP.
"""
import json
import os
import random
import sys

import pymupdf
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from sheetscan.cli import main  # noqa: E402

W, H = 36 * 72, 24 * 72
PPF = 18.0  # 1/4" = 1'-0": 18 pt per ft


def revit_dim(pg, x0, x1, y, label):
    """Dimension line with Revit half ticks, split extension lines and a white text mask."""
    pg.draw_line((x0, y), (x1, y), width=0.24)
    for x in (x0, x1):
        pg.draw_line((x, y), (x - 3.4, y + 3.4), width=1.3)   # tick half
        pg.draw_line((x, y), (x + 3.4, y - 3.4), width=1.3)   # tick half
        pg.draw_line((x, y), (x, y + 5.6), width=0.24)        # extension, below
        pg.draw_line((x, y), (x, y - 6.9), width=0.24)        # extension, above
    tl = pymupdf.get_text_length(label, fontsize=8)
    tx = (x0 + x1) / 2 - tl / 2
    sh = pg.new_shape()
    sh.draw_rect(pymupdf.Rect(tx, y - 11, tx + tl, y - 2))
    sh.finish(color=None, fill=(1, 1, 1))
    sh.commit()
    pg.insert_text((tx, y - 3), label, fontsize=8)


def speckle(pg, rect, n=6000, seed=1):
    rnd = random.Random(seed)
    sh = pg.new_shape()
    for _ in range(n):
        x = rnd.uniform(rect.x0, rect.x1)
        y = rnd.uniform(rect.y0, rect.y1)
        a = rnd.choice([(0.5, 0.8), (-0.5, 0.8), (0.9, 0.2), (0.1, -0.9)])
        sh.draw_line((x, y), (x + a[0], y + a[1]))
    sh.finish(color=(0.59, 0.59, 0.59), width=0.5)
    sh.commit()


def build(path):
    d = pymupdf.open()
    pg = d.new_page(width=W, height=H)
    pg.draw_rect(pymupdf.Rect(18, 18, W - 18, H - 18), width=1.5)
    pg.draw_line((W - 250, 18), (W - 250, H - 18), width=1.2)
    pg.insert_text((W - 230, H - 80), "A-999", fontsize=28)
    # view 1: unit RCP at 1/4" with gyp hatch everywhere and ceiling tags
    room = pymupdf.Rect(150, 200, 150 + 30 * PPF, 200 + 20 * PPF)
    pg.draw_rect(room, width=1.6)
    speckle(pg, pymupdf.Rect(room.x0 - 40, room.y0 - 60, room.x1 + 20, room.y1))
    feet = [6, 8, 5, 10]
    x = room.x0
    for f in feet:
        revit_dim(pg, x, x + f * PPF, room.y0 - 30, f"{f}' - 0\"")
        x += f * PPF
    revit_dim(pg, room.x0, room.x0 + 12 * PPF, room.y1 - 40, "12' - 0\"")
    for i in range(4):
        cx, cy = room.x0 + 60 + i * 110, room.y0 + 120
        pg.insert_text((cx, cy), "GYP-1", fontsize=8)
        pg.insert_text((cx + 30, cy), "9' - 0\"", fontsize=8)
    pg.insert_text((room.x0, room.y1 + 40), "UNIT X - CEILING PLAN", fontsize=12)
    pg.insert_text((room.x0, room.y1 + 56), "1/4\" = 1'-0\"", fontsize=9)
    # view 2: corridor RCP at 1/8" with a 2x2 ACT grid and no dimensions
    g = 9.0 * 2  # 2 ft at 1/8"
    cor = pymupdf.Rect(1000, 250, 1000 + 40 * g, 250 + 8 * g)
    pg.draw_rect(cor, width=1.6)
    sh = pg.new_shape()
    for i in range(1, 40):
        sh.draw_line((cor.x0 + i * g, cor.y0), (cor.x0 + i * g, cor.y1))
    for j in range(1, 8):
        sh.draw_line((cor.x0, cor.y0 + j * g), (cor.x1, cor.y0 + j * g))
    sh.finish(color=(0.5, 0.5, 0.5), width=0.24)
    sh.commit()
    pg.insert_text((cor.x0, cor.y1 + 40), "CORRIDOR - CEILING PLAN", fontsize=12)
    pg.insert_text((cor.x0, cor.y1 + 56), "1/8\" = 1'-0\"", fontsize=9)
    d.save(path)
    return path


@pytest.fixture(scope="module")
def result(tmp_path_factory):
    dd = tmp_path_factory.mktemp("quirks")
    build(str(dd / "quirks.pdf"))
    main([str(dd / "quirks.pdf"), "--out", str(dd / "out")])
    return json.load(open(dd / "out" / "quirks_p1.json"))


def _view(r, word):
    return [v for v in r["scale"]["views"] if word in (v["title"] or "")][0]


def test_hatch_masks_and_half_ticks_confirm(result):
    v = _view(result, "UNIT X")
    assert v["check"]["status"] == "CONFIRMED", v["check"]
    assert v["px_per_ft_144dpi"] == 36.0
    assert all(abs(d["implied_factor"] - 48) < 1 for d in v["dims"]), v["dims"]


def test_ceiling_tag_height_is_not_a_dimension(result):
    v = _view(result, "UNIT X")
    assert not any(d["text"].startswith("9'") for d in v["dims"])


def test_act_grid_backs_up_a_view_with_no_dims(result):
    v = _view(result, "CORRIDOR")
    c = v["check"]
    assert c["dims_found"] == 0
    assert c["status"] == "CONFIRMED_WEAK", c
    assert c["tile_grid"]["agrees"] is True
    assert abs(c["tile_grid"]["module_ft_at_note"] - 2.0) < 0.05


def test_split_area_two_views_touching():
    """Floor plan and RCP drawn touching (Commerce IV 2B): one area, two titles -> cut in the gutter."""
    from sheetscan.scale import split_area
    segs = []
    for x0 in (0, 420):  # two 400-pt drawings, 20-pt gutter crossed by one line
        for k in range(0, 401, 20):
            segs.append((x0, k, x0 + 400, k))
            segs.append((x0 + k, 0, x0 + k, 400))
    segs.append((390, 200, 430, 200))
    n1 = {"cx": 50, "cy": 420, "bbox": [20, 415, 80, 425]}
    n2 = {"cx": 470, "cy": 420, "bbox": [440, 415, 500, 425]}
    b2, b1 = split_area([0, 0, 820, 430], [n2, n1], segs)
    assert 400 <= b1[2] <= 420 and b2[0] == b1[2] and b1[0] == 0 and b2[2] == 820
