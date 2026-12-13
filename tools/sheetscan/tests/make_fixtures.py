"""Build synthetic test sheets with known answers. No real plans needed.

sheet_a.pdf  36x24: unit RCP at 1/4" (dims, rooms, 9 heads + 1 legend sample, 6 lights), overall plan at 1/8",
             NTS detail, title block 'SCALE: AS NOTED', head schedule table, '(24) PENDENT HEADS' note.
sheet_b.pdf  shop drawing at 1/8": pipe on layer FP-PIPE with known fittings and size labels, heads on FP-HEADS.
sheet_half.pdf  sheet_a printed at half size (18x12 page) -> scale MISMATCH x2.
sheet_wrong.pdf sheet_a with the RCP note saying 1/8" (drawn at 1/4") -> MISMATCH x0.5.
sheet_scan.pdf  sheet_a rendered to a 150 dpi image and wrapped in a PDF (no vectors) -> OCR / tiles.
"""
import os
import sys

import pymupdf

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "fixtures")
W, H = 36 * 72, 24 * 72
TB_X = W - 3.5 * 72

EXPECT = {}


def ftin(inches):
    f, i = divmod(round(inches), 12)
    return f"{f}'-{i}\""


def dim_h(pg, x0, x1, y, ppf, label=None, off=18):
    """Horizontal dimension under/over a feature: ext lines, dim line, ticks, text above line."""
    yl = y - off
    pg.draw_line((x0, y - 3), (x0, yl - 4), width=0.25)
    pg.draw_line((x1, y - 3), (x1, yl - 4), width=0.25)
    pg.draw_line((x0, yl), (x1, yl), width=0.25)
    for x in (x0, x1):
        pg.draw_line((x - 2.5, yl + 2.5), (x + 2.5, yl - 2.5), width=0.6)
    txt = label or ftin((x1 - x0) / ppf * 12)
    tl = pymupdf.get_text_length(txt, fontsize=6)
    pg.insert_text(((x0 + x1) / 2 - tl / 2, yl - 2), txt, fontsize=6)


def dim_v(pg, x, y0, y1, ppf, label=None, off=18):
    xl = x - off
    pg.draw_line((x - 3, y0), (xl - 4, y0), width=0.25)
    pg.draw_line((x - 3, y1), (xl - 4, y1), width=0.25)
    pg.draw_line((xl, y0), (xl, y1), width=0.25)
    for y in (y0, y1):
        pg.draw_line((xl - 2.5, y + 2.5), (xl + 2.5, y - 2.5), width=0.6)
    txt = label or ftin((y1 - y0) / ppf * 12)
    tl = pymupdf.get_text_length(txt, fontsize=6)
    # rotated text reads bottom-to-top, sits left of the line
    pg.insert_text((xl - 2, (y0 + y1) / 2 + tl / 2), txt, fontsize=6, rotate=90)


def head(pg, x, y, r=4.0, oc=0):
    pg.draw_circle((x, y), r, width=0.5, oc=oc)
    pg.draw_line((x - r, y), (x + r, y), width=0.3, oc=oc)


def light(pg, x, y):
    pg.draw_rect(pymupdf.Rect(x - 9, y - 4.5, x + 9, y + 4.5), width=0.4)


def title_block(pg, sheet_no, scale_txt="SCALE: AS NOTED"):
    pg.draw_rect(pymupdf.Rect(18, 18, W - 18, H - 18), width=1.5)
    pg.draw_line((TB_X, 18), (TB_X, H - 18), width=1.2)
    pg.insert_text((TB_X + 12, H - 200), "MACK TEST PROJECT", fontsize=10)
    pg.insert_text((TB_X + 12, H - 160), scale_txt, fontsize=8)
    pg.insert_text((TB_X + 12, H - 80), sheet_no, fontsize=28)


def sheet_a(path, rcp_note='SCALE: 1/4" = 1\'-0"'):
    doc = pymupdf.open()
    pg = doc.new_page(width=W, height=H)
    title_block(pg, "FP-101")

    # --- view 1: unit RCP at 1/4" (18 pt/ft). Unit 30 x 24 ft at origin (150, 200)
    ppf = 18.0
    ox, oy = 150.0, 200.0
    uw, uh = 30 * ppf, 24 * ppf
    pg.draw_rect(pymupdf.Rect(ox, oy, ox + uw, oy + uh), width=1.0)
    pg.draw_line((ox + 14 * ppf, oy), (ox + 14 * ppf, oy + uh), width=0.8)       # wall at 14 ft
    pg.draw_line((ox, oy + 12 * ppf), (ox + 14 * ppf, oy + 12 * ppf), width=0.8)  # wall at 12 ft
    for name, x, y in (("LIVING", 20, 12), ("BED 1", 6, 6), ("BED 2", 6, 18)):
        pg.insert_text((ox + x * ppf - 15, oy + y * ppf + 12), name, fontsize=6)
    heads = [(7, 6), (7, 18), (19, 6), (26, 6), (19, 18), (26, 18), (22, 12), (3, 3), (11, 21)]
    for x, y in heads:
        head(pg, ox + x * ppf, oy + y * ppf)
    for x, y in ((5, 9), (9, 9), (5, 15), (9, 15), (20, 3), (24, 21)):
        light(pg, ox + x * ppf, oy + y * ppf)
    # dims: overall 30', 14'-0", 16'-0" along top; 24' and 12' on left
    dim_h(pg, ox, ox + uw, oy, ppf, off=40)
    dim_h(pg, ox, ox + 14 * ppf, oy, ppf)
    dim_h(pg, ox + 14 * ppf, ox + uw, oy, ppf)
    dim_v(pg, ox, oy, oy + uh, ppf, off=40)
    dim_v(pg, ox, oy, oy + 12 * ppf, ppf)
    dim_v(pg, ox, oy + 12 * ppf, oy + uh, ppf)
    pg.insert_text((ox, oy + uh + 30), "1  UNIT A RCP", fontsize=12)
    pg.insert_text((ox, oy + uh + 44), rcp_note, fontsize=7)

    # --- view 2: overall plan at 1/8" (9 pt/ft), 120 x 60 ft at (900, 150)
    p2 = 9.0
    bx, by = 900.0, 150.0
    pg.draw_rect(pymupdf.Rect(bx, by, bx + 120 * p2, by + 60 * p2), width=1.0)
    for k in range(1, 4):
        pg.draw_line((bx + k * 30 * p2, by), (bx + k * 30 * p2, by + 60 * p2), width=0.6)
    for k in range(4):
        dim_h(pg, bx + k * 30 * p2, bx + (k + 1) * 30 * p2, by, p2)
    dim_h(pg, bx, bx + 120 * p2, by, p2, off=40)
    dim_v(pg, bx, by, by + 60 * p2, p2)
    pg.insert_text((bx, by + 60 * p2 + 30), "2  FIRST FLOOR OVERALL", fontsize=12)
    pg.insert_text((bx, by + 60 * p2 + 44), 'SCALE: 1/8" = 1\'-0"', fontsize=7)

    # --- view 3: NTS detail at (900, 1050)
    dx, dy = 900.0, 1050.0
    pg.draw_rect(pymupdf.Rect(dx, dy, dx + 200, dy + 150), width=0.8)
    pg.draw_line((dx, dy + 75), (dx + 200, dy + 75), width=0.5)
    pg.insert_text((dx + 20, dy + 60), "HANGER DETAIL", fontsize=6)
    pg.insert_text((dx, dy + 180), "3  TYPICAL HANGER", fontsize=12)
    pg.insert_text((dx, dy + 194), "SCALE: NTS", fontsize=7)

    # --- legend with one head sample, at (150, 900)
    lx, ly = 150.0, 900.0
    pg.insert_text((lx, ly), "SPRINKLER LEGEND", fontsize=9)
    head(pg, lx + 10, ly + 20)
    pg.insert_text((lx + 25, ly + 23), "PENDENT HEAD", fontsize=6)

    # --- schedule table at (1400, 1000)
    sx, sy = 1400.0, 1000.0
    pg.insert_text((sx, sy - 8), "SPRINKLER HEAD SCHEDULE", fontsize=9)
    rows = [("TYPE", "DESCRIPTION", "QTY"), ("A", "PENDENT QR", "24"), ("B", "SIDEWALL", "6"), ("C", "DRY PENDENT", "4")]
    cw, rh = (40, 140, 40), 16
    for i, row in enumerate(rows):
        x = sx
        for j, cell in enumerate(row):
            pg.draw_rect(pymupdf.Rect(x, sy + i * rh, x + cw[j], sy + (i + 1) * rh), width=0.5)
            pg.insert_text((x + 3, sy + i * rh + 11), cell, fontsize=7)
            x += cw[j]
    pg.insert_text((150, 1150), "(24) PENDENT HEADS PER UNIT TYPE A", fontsize=7)
    doc.save(path)
    EXPECT["sheet_a"] = {"heads": len(heads), "legend": 1, "lights": 6}
    return path


def sheet_b(path):
    """Shop drawing at 1/8". Known network (ft):
    main 4" from (0,0) to (60,0); branches 1-1/4" at x=10,30,50 going down to y=-? (down = +y on sheet).
    Branch at x=10: tee on main, runs 0->20 ft, heads at 5,15 (on line) and 20 (end).
    Branch at x=30: cross on main (goes up and down 15 ft each), heads at both ends.
    Branch at x=50: tee, down 10 ft, 90 elbow, east 10 ft to head at end.
    Main west end: 90 elbow going up 10 ft (riser nipple run) then open end.
    Main has a reducer at x=40: 4" -> 2-1/2".
    One unrelated line crosses branch 10 at y=10 without a joint (crossing).
    """
    doc = pymupdf.open()
    pg = doc.new_page(width=W, height=H)
    title_block(pg, "FP-201")
    pipe = doc.add_ocg("FP-PIPE")
    hl = doc.add_ocg("FP-HEADS")
    ppf = 9.0
    ox, oy = 300.0, 400.0

    def P(x, y):
        return (ox + x * ppf, oy + y * ppf)

    def ln(a, b, w=1.0):
        pg.draw_line(P(*a), P(*b), width=w, oc=pipe)

    def lab(txt, x, y):
        pg.insert_text(P(x, y), txt, fontsize=5)

    ln((0, 0), (40, 0), 1.6)
    ln((40, 0), (60, 0), 1.4)
    lab('4" 40\'-0"', 18, -0.6)
    lab('2-1/2" 20\'-0"', 46, -0.6)
    ln((0, 0), (0, -10), 1.6)
    lab('4"', 0.5, -5)
    ln((10, 0), (10, 20))
    lab('1-1/4"', 10.5, 8)
    ln((30, -15), (30, 0))
    ln((30, 0), (30, 15))
    lab('1-1/4"', 30.5, 8)
    lab('1-1/4"', 30.5, -8)
    ln((50, 0), (50, 10))
    ln((50, 10), (60, 10))
    lab('1-1/4"', 50.5, 5)
    heads = [(10, 5), (10, 15), (10, 20), (30, -15), (30, 15), (60, 10)]
    for x, y in heads:
        head(pg, *P(x, y), r=3.0, oc=hl)
    # unrelated duct line crossing branch 10 (different layer)
    pg.draw_line(P(5, 10), P(15, 10), width=0.3)
    # crossing on the pipe layer with no joint: a separate pipe passing over branch 30 at y=5
    ln((26, 5), (34, 5), 0.8)
    for x0, x1 in ((0, 30), (30, 60)):
        dim_h(pg, ox + x0 * ppf, ox + x1 * ppf, oy - 10 * ppf, ppf)
    dim_v(pg, ox - 20, oy - 15 * ppf, oy + 15 * ppf, ppf)
    pg.insert_text((ox, oy + 30 * ppf), "1  SPRINKLER PLAN - AREA A", fontsize=12)
    pg.insert_text((ox, oy + 30 * ppf + 14), 'SCALE: 1/8" = 1\'-0"', fontsize=7)
    doc.save(path)
    EXPECT["sheet_b"] = {
        "elbow90": 2, "tee": 2, "cross": 1, "reducer": 1, "head_end": 4, "head_line": 2, "open_end": 4,
        "feet_4": 50.0, "feet_2.5": 20.0, "feet_1.25": 20 + 30 + 20, "feet_unknown": 8.0, "crossings": 1,
    }
    return path


def sheet_half(src, path):
    s = pymupdf.open(src)
    d = pymupdf.open()
    pg = d.new_page(width=W / 2, height=H / 2)
    pg.show_pdf_page(pg.rect, s, 0)
    d.save(path)
    return path


def sheet_scan(src, path, dpi=150):
    s = pymupdf.open(src)
    pix = s[0].get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY)
    d = pymupdf.open()
    pg = d.new_page(width=W, height=H)
    pg.insert_image(pg.rect, pixmap=pix)
    d.save(path)
    return path


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    a = sheet_a(os.path.join(OUT, "sheet_a.pdf"))
    sheet_b(os.path.join(OUT, "sheet_b.pdf"))
    sheet_half(a, os.path.join(OUT, "sheet_half.pdf"))
    sheet_a(os.path.join(OUT, "sheet_wrong.pdf"), rcp_note='SCALE: 1/8" = 1\'-0"')
    sheet_scan(a, os.path.join(OUT, "sheet_scan.pdf"))
    print(EXPECT)
