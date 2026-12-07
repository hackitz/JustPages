"""Build a large measured drawing set, to prove the Takeoff panel scales.

The markers are written with main.py's OWN encoder functions, lifted out by
AST, so this fixture can never drift from the format the app writes.
"""
import ast, base64, io, json, os, sys
import pymupdf as fitz

SRC = "main.py"
WANT = ("encode_measure_key", "encode_page_scale")
tree = ast.parse(io.open(SRC, encoding="utf-8").read())
ns = {"json": json, "base64": base64, "math": __import__("math")}
for node in tree.body:
    if isinstance(node, ast.FunctionDef) and node.name in WANT:
        exec(compile(ast.Module(body=[node], type_ignores=[]), "<m>", "exec"), ns)
missing = [w for w in WANT if w not in ns]
if missing:
    sys.exit("could not lift: %s" % missing)
encode_measure_key = ns["encode_measure_key"]
encode_page_scale = ns["encode_page_scale"]

MEASURE_KEY = "JustPagesMeasure"
PAGE_SCALE_KEY = "JustPagesScale"

PAGES = 120
PER_PAGE = 5                      # 4 lines + 1 area
NAMES = ["wall", "floor joist", "trim", "", "Wall"]
FT = 1.0 / 18.0                   # 1/4" = 1'-0"
MM = 25.4 / 72.0 * 50.0           # 1:50

doc = fitz.open()
shapes = labels = 0
for p in range(PAGES):
    page = doc.new_page(width=612, height=792)
    page.insert_text((56, 48), "STRESS SHEET %d of %d" % (p + 1, PAGES),
                     fontsize=13, fontname="hebo")
    # every tenth page is deliberately left UNCALIBRATED, and the rest
    # alternate feet and millimetres, so the panel has to keep them apart
    if p % 10 == 9:
        page.insert_text((56, 66), "(not calibrated)", fontsize=8,
                         color=(0.8, 0.1, 0.1))
    else:
        scale, unit = (FT, "ft") if p % 3 else (MM, "mm")
        doc.xref_set_key(page.xref, PAGE_SCALE_KEY,
                         encode_page_scale(scale, unit))

    for k in range(PER_PAGE):
        name = NAMES[(p + k) % len(NAMES)]
        mid = os.urandom(4).hex()
        y = 110 + k * 46
        if k < PER_PAGE - 1:
            a, b = fitz.Point(70, y), fitz.Point(70 + 180 + k * 23, y)
            an = page.add_line_annot(a, b)
            an.set_colors(stroke=(0.85, 0.1, 0.1))
            an.set_border(width=1.5)
            centre = fitz.Point((a.x + b.x) / 2, y - 12)
            text = "Distance: x"
        else:
            r = [fitz.Point(330, 120), fitz.Point(520, 120),
                 fitz.Point(520, 250), fitz.Point(330, 250)]
            an = page.add_polygon_annot(r)
            an.set_colors(stroke=(0.1, 0.4, 0.8), fill=(0.1, 0.4, 0.8))
            an.set_opacity(0.25)
            an.set_border(width=1.5)
            centre = fitz.Point(425, 185)
            text = "Area: x"
        info = dict(an.info or {})
        info["content"] = text
        info["subject"] = name
        an.set_info(info)
        an.update()
        doc.xref_set_key(an.xref, MEASURE_KEY, encode_measure_key("m", mid))
        shapes += 1

        box = fitz.Rect(centre.x - 26, centre.y - 9, centre.x + 26, centre.y + 9)
        ft = page.add_freetext_annot(box, "x", fontsize=9,
                                     text_color=(1, 1, 1),
                                     fill_color=(0.85, 0.1, 0.1), align=1)
        if name:
            li = dict(ft.info or {})
            li["subject"] = name
            ft.set_info(li)
        ft.update()
        doc.xref_set_key(ft.xref, MEASURE_KEY, encode_measure_key("l", mid))
        labels += 1

out = "takeoff-stress.pdf"
doc.save(out, garbage=4, deflate=True)
doc.close()

d = fitz.open(out)
n = sum(len(list(d[i].annots())) for i in range(d.page_count))
print("pages %d | shapes %d | labels %d | annotations in file %d | %.1f MB"
      % (d.page_count, shapes, labels, n, os.path.getsize(out) / 1e6))
d.close()
