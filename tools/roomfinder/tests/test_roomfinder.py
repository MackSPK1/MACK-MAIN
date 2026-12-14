"""Room finder on a small synthetic RCP at 1/4" = 1'-0" (18 pt per ft)."""
import os
import sys

import pymupdf
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "..", "sheetscan")]

from roomfinder.core import View, find_rooms  # noqa: E402

FT = 18.0  # pt per ft at 1/4"
X0, Y0 = 100.0, 100.0
T = 0.4  # wall thickness, ft


def wall(pg, x0, y0, x1, y1):
    pg.draw_rect(pymupdf.Rect(X0 + x0 * FT, Y0 + y0 * FT, X0 + x1 * FT, Y0 + y1 * FT), color=None, fill=(0, 0, 0))


def build(entry_gap=False):
    doc = pymupdf.open()
    pg = doc.new_page(width=900, height=700)
    # outer box 20 x 12 ft (inside faces), split at x = 12: bedroom 12 x 12, bath 7.6 x 7 + closet below
    wall(pg, -T, -T, 20 + T, 0)
    wall(pg, -T, 12, 20 + T, 12 + T)
    wall(pg, -T, 0, 0, 12)
    if entry_gap:  # a 3 ft opening in the right wall out to the edge of the view, framed by a thin header line
        wall(pg, 20, 0, 20 + T, 2)
        wall(pg, 20, 5, 20 + T, 12)
        pg.draw_line((X0 + 20 * FT, Y0 + 2 * FT), (X0 + 20 * FT, Y0 + 5 * FT), color=(0.6, 0.6, 0.6), width=0.3)
    else:
        wall(pg, 20, 0, 20 + T, 12)
    wall(pg, 12, 0, 12 + T, 12)  # bedroom | bath
    wall(pg, 12 + T, 7, 20, 7 + T)  # bath above, closet below
    # door into the closet from the bath side is not needed: the closet is its own room
    for txt, x, y in (("BEDROOM", 4, 5.5), ("101", 4.5, 6.4), ("BATH", 14.5, 3), ("102", 15, 3.9),
                      ("CLOSET", 14.5, 9), ("103", 15, 9.9)):
        pg.insert_text((X0 + x * FT, Y0 + y * FT), txt, fontsize=7)
    clip = (X0 - 3 * FT, Y0 - 3 * FT, X0 + (20 + T) * FT + (3 if not entry_gap else 6) * FT, Y0 + 15 * FT)
    return doc, pg, clip


def run(**kw):
    doc, pg, clip = build(**kw)
    vw = View(pg, clip, 36.0, "TEST - CEILING PLAN", {"status": "CONFIRMED"})
    return find_rooms(pg, vw)


def by_num(res):
    return {n: r for r in res["rooms"] for n in r["numbers"]}


def test_rooms_and_tags():
    res = run()
    rooms = by_num(res)
    assert set(rooms) == {"101", "102", "103"}
    assert rooms["101"]["name"] == "BEDROOM"
    assert rooms["101"]["clear_sf"] == pytest.approx(144, rel=0.03)
    assert rooms["102"]["clear_sf"] == pytest.approx(7.6 * 7, rel=0.05)


def test_area_is_heavy_not_light():
    """Rod, Dec 14: a little heavy beats a little light. Area runs into the walls, never under the clear size."""
    for r in run()["rooms"]:
        assert r["area_sf"] > r["clear_sf"]
        assert r["area_sf"] <= r["clear_sf"] * 1.2


def test_leaking_room_is_cut_at_the_opening_and_flagged():
    res = run(entry_gap=True)
    rooms = by_num(res)
    assert "102" in rooms, res["flags"]
    bath = rooms["102"]
    assert bath["clear_sf"] == pytest.approx(7.6 * 7, rel=0.15)
    assert any("cut off" in f for f in bath["flags"])
