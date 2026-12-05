"""Build a takeoff test drawing for JustPages.

Every dimension on the sheet is an exact whole number at the stated scale, so
a measured value that is off by any amount is a bug, not a rounding artefact.
Three pages, each at a DIFFERENT scale, because per-page calibration is the
part most likely to leak from one page to the next.
"""
import pymupdf as fitz

PT = 72.0
W, H = 17 * PT, 11 * PT          # tabloid landscape, a real sheet size

BLACK = (0, 0, 0)
RED = (0.80, 0.12, 0.12)
GREY = (0.45, 0.45, 0.45)
BLUE = (0.10, 0.30, 0.65)

doc = fitz.open()


def text(page, x, y, s, size=9, color=BLACK, font="helv"):
    page.insert_text((x, y), s, fontsize=size, color=color, fontname=font)


def rect(page, x0, y0, x1, y1, color=BLACK, width=1.0, fill=None):
    page.draw_rect(fitz.Rect(x0, y0, x1, y1), color=color, width=width,
                   fill=fill)


def line(page, x0, y0, x1, y1, color=BLACK, width=1.0):
    page.draw_line(fitz.Point(x0, y0), fitz.Point(x1, y1), color=color,
                   width=width)


def ref_bar(page, x, y, length_pt, label):
    """The line to calibrate on: plain, ticked at both ends, labelled."""
    line(page, x, y, x + length_pt, y, BLUE, 1.2)
    for tx in (x, x + length_pt):
        line(page, tx, y - 7, tx, y + 7, BLUE, 1.2)
    text(page, x, y - 13, "CALIBRATE ON THIS LINE  -  tick to tick =",
         8, BLUE)
    text(page, x, y + 24, label, 13, BLUE, "hebo")
    text(page, x, y + 38, "(%.2f pt on paper)" % length_pt, 7, GREY)


def sheet(no, title, scale_note, ppu, unit_name):
    page = doc.new_page(width=W, height=H)
    rect(page, 36, 36, W - 36, H - 36, BLACK, 1.4)
    # title block
    tb_x, tb_y = W - 336, H - 144
    rect(page, tb_x, tb_y, W - 36, H - 36, BLACK, 1.0)
    line(page, tb_x, tb_y + 34, W - 36, tb_y + 34, BLACK, 0.8)
    line(page, tb_x, tb_y + 70, W - 36, tb_y + 70, BLACK, 0.8)
    text(page, tb_x + 10, tb_y + 23, "JUSTPAGES TAKEOFF TEST", 14, BLACK,
         "hebo")
    text(page, tb_x + 10, tb_y + 55, "HackitzLabs  -  not a real building", 9,
         GREY)
    text(page, tb_x + 10, tb_y + 88, "SCALE:  " + scale_note, 10, BLACK, "hebo")
    text(page, tb_x + 10, tb_y + 102, "SHEET:  A-%d of 3" % no, 9, BLACK)
    text(page, 48, 56, title, 15, BLACK, "hebo")
    text(page, 48, 72,
         "Every dimension below is exact at the sheet scale. Calibrate on the "
         "blue line first - this page has its own scale.", 8.5, GREY)
    return page


def expectations(page, x, y, rows):
    rect(page, x, y, x + 300, y + 22 + 15 * len(rows), BLACK, 0.8,
         fill=(0.97, 0.97, 0.97))
    text(page, x + 10, y + 16, "WHAT JUSTPAGES SHOULD READ", 9.5, BLACK, "hebo")
    for i, (what, want) in enumerate(rows):
        text(page, x + 10, y + 33 + 15 * i, what, 8.5)
        text(page, x + 196, y + 33 + 15 * i, want, 8.5, BLUE, "hebo")


# ---------------------------------------------------------------------------
# Sheet 1 - imperial, 1/4" = 1'-0"  ->  18 pt per foot
# ---------------------------------------------------------------------------
f = 18.0
p = sheet(1, "SHEET 1  -  IMPERIAL, 1/4 INCH SCALE", '1/4" = 1\'-0"', f, "ft")

bx, by = 120, 150                     # building, 24'-0" x 16'-0"
bw, bh = 24 * f, 16 * f
rect(p, bx, by, bx + bw, by + bh, BLACK, 2.0)
# the top wall in red, so the measurement colour can be tested against it
line(p, bx, by, bx + bw, by, RED, 6.0)
text(p, bx + bw / 2 - 52, by - 12, "RED WALL (test line colour)", 8, RED)
# partition at 14'-0" from the left
line(p, bx + 14 * f, by, bx + 14 * f, by + bh, BLACK, 2.0)
text(p, bx + 50, by + 130, "ROOM 101", 11, BLACK, "hebo")
text(p, bx + 46, by + 146, "14'-0\" x 16'-0\"", 9)
text(p, bx + 270, by + 130, "ROOM 102", 11, BLACK, "hebo")
text(p, bx + 266, by + 146, "10'-0\" x 16'-0\"", 9)
# overall dimension strings
line(p, bx, by + bh + 26, bx + bw, by + bh + 26, GREY, 0.8)
text(p, bx + bw / 2 - 20, by + bh + 22, "24'-0\"", 9, GREY)
line(p, bx - 22, by, bx - 22, by + bh, GREY, 0.8)
text(p, bx - 18, by + bh / 2, "16'-0\"", 9, GREY)

tx, ty = 700, 430                     # 15-20-25 triangle, exact hypotenuse
line(p, tx, ty, tx + 20 * f, ty, BLACK, 2.0)
line(p, tx, ty, tx, ty - 15 * f, BLACK, 2.0)
line(p, tx + 20 * f, ty, tx, ty - 15 * f, BLACK, 2.0)
text(p, tx + 150, ty + 16, "20'-0\"", 9)
text(p, tx - 48, ty - 130, "15'-0\"", 9)
text(p, tx + 190, ty - 150, "25'-0\" DIAGONAL", 9.5, BLUE, "hebo")
text(p, tx + 190, ty - 138, "(measure this corner to corner)", 7.5, GREY)

ref_bar(p, 96, 580, 20 * f, "20'-0\"")

expectations(p, 560, 530, [
    ("Room 101 area", "224 sq ft"),
    ("Room 102 area", "160 sq ft"),
    ("Whole building area", "384 sq ft"),
    ("Building long wall", "24'-0\""),
    ("Triangle diagonal", "25'-0\""),
])

# ---------------------------------------------------------------------------
# Sheet 2 - imperial, 1/8" = 1'-0"  ->  9 pt per foot
# A DIFFERENT scale on purpose: if sheet 1's calibration leaks across, every
# number here comes out exactly double.
# ---------------------------------------------------------------------------
f = 9.0
p = sheet(2, "SHEET 2  -  IMPERIAL, 1/8 INCH SCALE  (half of sheet 1)",
          '1/8" = 1\'-0"', f, "ft")
text(p, 48, 90,
     "Calibrate this page separately. If it still reads sheet 1's scale, "
     "every number here comes out exactly DOUBLE.", 8.5, RED)

bx, by = 96, 170                      # 40'-0" x 28'-0"
bw, bh = 40 * f, 28 * f
rect(p, bx, by, bx + bw, by + bh, BLACK, 2.0)
line(p, bx + 24 * f, by, bx + 24 * f, by + bh, BLACK, 2.0)
line(p, bx + 24 * f, by + 16 * f, bx + bw, by + 16 * f, BLACK, 2.0)
text(p, bx + 60, by + 130, "SHOP", 11, BLACK, "hebo")
text(p, bx + 50, by + 146, "24'-0\" x 28'-0\"", 9)
text(p, bx + 240, by + 70, "OFFICE", 10, BLACK, "hebo")
text(p, bx + 232, by + 84, "16'-0\" x 16'-0\"", 8)
text(p, bx + 240, by + 190, "STORE", 10, BLACK, "hebo")
text(p, bx + 232, by + 204, "16'-0\" x 12'-0\"", 8)
line(p, bx, by + bh + 26, bx + bw, by + bh + 26, GREY, 0.8)
text(p, bx + bw / 2 - 20, by + bh + 22, "40'-0\"", 9, GREY)

tx, ty = 700, 430                     # 30-40-50
line(p, tx, ty, tx + 40 * f, ty, BLACK, 2.0)
line(p, tx, ty, tx, ty - 30 * f, BLACK, 2.0)
line(p, tx + 40 * f, ty, tx, ty - 30 * f, BLACK, 2.0)
text(p, tx + 150, ty + 16, "40'-0\"", 9)
text(p, tx - 48, ty - 140, "30'-0\"", 9)
text(p, tx + 190, ty - 160, "50'-0\" DIAGONAL", 9.5, BLUE, "hebo")

ref_bar(p, 96, 600, 20 * f, "20'-0\"")

expectations(p, 560, 530, [
    ("Shop area", "672 sq ft"),
    ("Office area", "256 sq ft"),
    ("Store area", "192 sq ft"),
    ("Whole building area", "1,120 sq ft"),
    ("Triangle diagonal", "50'-0\""),
])

# ---------------------------------------------------------------------------
# Sheet 3 - metric, 1:50  ->  1 m = 20 mm on paper = 56.6929 pt
# ---------------------------------------------------------------------------
f = 20.0 / 25.4 * 72.0
p = sheet(3, "SHEET 3  -  METRIC, 1:50", "1:50 (metric)", f, "m")
text(p, 48, 90,
     "Calibrate in metres. Areas should come back in square metres, not "
     "square feet.", 8.5, RED)

bx, by = 96, 170                      # 8.000 x 5.000 m
bw, bh = 8 * f, 5 * f
rect(p, bx, by, bx + bw, by + bh, BLACK, 2.0)
line(p, bx + 5 * f, by, bx + 5 * f, by + bh, BLACK, 2.0)
text(p, bx + 70, by + 130, "SALLE 1", 11, BLACK, "hebo")
text(p, bx + 62, by + 146, "5.000 x 5.000 m", 9)
text(p, bx + 310, by + 130, "SALLE 2", 11, BLACK, "hebo")
text(p, bx + 302, by + 146, "3.000 x 5.000 m", 9)
line(p, bx, by + bh + 26, bx + bw, by + bh + 26, GREY, 0.8)
text(p, bx + bw / 2 - 24, by + bh + 22, "8.000 m", 9, GREY)

tx, ty = 760, 430                     # 3-4-5
line(p, tx, ty, tx + 4 * f, ty, BLACK, 2.0)
line(p, tx, ty, tx, ty - 3 * f, BLACK, 2.0)
line(p, tx + 4 * f, ty, tx, ty - 3 * f, BLACK, 2.0)
text(p, tx + 90, ty + 16, "4.000 m", 9)
text(p, tx - 58, ty - 80, "3.000 m", 9)
text(p, tx + 130, ty - 110, "5.000 m DIAGONAL", 9.5, BLUE, "hebo")

ref_bar(p, 96, 600, 10 * f, "10.000 m")

expectations(p, 560, 530, [
    ("Salle 1 area", "25.000 sq m"),
    ("Salle 2 area", "15.000 sq m"),
    ("Whole building area", "40.000 sq m"),
    ("Building long wall", "8.000 m"),
    ("Triangle diagonal", "5.000 m"),
])

doc.set_metadata({"title": "JustPages takeoff test drawing",
                  "author": "HackitzLabs",
                  "subject": "Exact-geometry test sheet for measurement tools",
                  "creator": "JustPages test fixture generator"})
out = "takeoff-test-drawing.pdf"
doc.save(out, garbage=4, deflate=True)
doc.close()

# prove the file is clean: no JustPages keys of any kind in it
d = fitz.open(out)
cat = d.pdf_catalog()
assert d.xref_get_key(cat, "JustPages")[0] == "null", "catalog is not clean"
for i in range(d.page_count):
    assert d.xref_get_key(d[i].xref, "JustPagesScale")[0] == "null"
    assert len(list(d[i].annots())) == 0, "page %d has annotations" % i
print("pages:", d.page_count, "| no JustPages metadata, no annotations")
print("pt per unit -> sheet1 18.0/ft  sheet2 9.0/ft  sheet3 %.4f/m" % f)
d.close()
