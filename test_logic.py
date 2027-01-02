"""JustPages - logic tests.

Plain Python, no pytest, no Qt windows. It imports main.py, which pulls in
PySide6 and PyMuPDF (a second or two) but creates no QApplication and opens no
window, and it never touches license.json, settings.json or the registry: the
one licence test replaces load_license() in memory.

    python test_logic.py

Prints a line per case and exits 1 if anything failed, so it can gate a build.
Add a case here whenever a bug turns out to live in a plain function - that is
the kind this file is for.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import main  # noqa: E402

_fails = []


def check(name, got, want):
    ok = got == want
    print("%-4s %-46s %r" % ("ok" if ok else "FAIL", name, got)
          + ("" if ok else "   expected %r" % (want,)))
    if not ok:
        _fails.append(name)


# --- selected-text recognisers (right-click Call / email / Maps) -------------
# A selection only counts when it is ONLY that thing; a line of an invoice that
# happens to contain digits must not offer to dial.
for raw, want in [
    ("905-555-1234", "9055551234"),
    ("(905) 555-1234", "9055551234"),
    ("+1 905 555 1234", "+19055551234"),
    ("9055551234", "9055551234"),
    ("INVOICE # 1561", None),
    ("2,013.00", None),
    ("30/09/2026", None),
    ("736330317rt0001", None),
    ("2 CHERRYWOOD AVE GRIMSBY, ON CA L3M2N1", None),
]:
    check("phone %r" % raw, main._phone_number(raw), want)

for raw, want in [
    ("kev@jnjrenovations.ca", "kev@jnjrenovations.ca"),
    ("  kev@jnjrenovations.ca  ", "kev@jnjrenovations.ca"),
    ("email kev@jnjrenovations.ca today", None),
    ("not-an-email", None),
]:
    check("email %r" % raw, main._email_address(raw), want)

# --- page ranges (export dialogs) -------------------------------------------
check("range '1-3,5'", main.parse_page_range("1-3,5", 10), [0, 1, 2, 4])
check("range '3-1' reversed", main.parse_page_range("3-1", 10), [0, 1, 2])
check("range clamps past the end", main.parse_page_range("8-99", 10), [7, 8, 9])
check("range drops duplicates", main.parse_page_range("2,2,2", 10), [1])
check("range junk", main.parse_page_range("abc", 10), [])
check("range empty", main.parse_page_range("", 10), [])
check("range zero/negative", main.parse_page_range("0,-4", 10), [])

# --- export file names ------------------------------------------------------
check("one page keeps its name", main._numbered_paths("report.png", 1),
      ["report.png"])
check("many pages are numbered", main._numbered_paths("report.png", 3),
      ["report_page1.png", "report_page2.png", "report_page3.png"])
check("numbering pads to width", main._numbered_paths("r.png", 10)[0],
      "r_page01.png")

# --- maps provider ----------------------------------------------------------
check("maps default", main.maps_provider("google")[1], "Google Maps")
check("maps bing", main.maps_provider("bing")[1], "Bing Maps")
check("maps unknown key falls back", main.maps_provider("nonsense")[1],
      "Google Maps")

# --- licence record signing -------------------------------------------------
# The signature is obfuscation, not security, but it must still refuse a record
# somebody hand-edited to fake an activation date.
rec = {"valid": True, "activated": 1760000000, "email": "a@b.c"}
sig = main._sign(rec)
check("signing is deterministic", main._sign(dict(rec)), sig)
check("signing ignores any existing sig",
      main._sign(dict(rec, sig="whatever")), sig)
tampered = dict(rec, activated=rec["activated"] + 86400 * 365)
check("a changed date changes the signature", main._sign(tampered) != sig, True)

# --- licence status maths ---------------------------------------------------
# load_license is replaced in memory, so the real licence file is untouched.
_real_load = main.load_license
try:
    day = 86400
    now = int(time.time())

    main.load_license = lambda: {"valid": True, "activated": now - 10 * day}
    st = main.license_state()
    check("fresh licence is 'licensed'", st["status"], "licensed")
    check("fresh licence days_left", st["days_left"],
          main.LICENSE_TERM_DAYS - 10)

    main.load_license = lambda: {
        "valid": True, "activated": now - (main.LICENSE_TERM_DAYS + 1) * day}
    check("past the term it is 'expired'",
          main.license_state()["status"], "expired")

    main.load_license = lambda: {
        "valid": True, "activated": now - (main.LICENSE_TERM_DAYS - 1) * day}
    st = main.license_state()
    check("the last day is still licensed", st["status"], "licensed")
    check("the last day has 1 day left", st["days_left"], 1)
finally:
    main.load_license = _real_load

# ---- takeoff: catalog metadata codec ----
# The catalog payload is the pin counter and nothing else. Per-page
# calibration lives on the page object (JustPagesScale, tested below), so the
# always-empty "pages" map 1.0.15/1.0.16 carried here was a second home for
# the same thing and is now read and discarded.
_meta = {"v": 1, "pins": 3}
_empty_meta = {"v": 1, "pins": 0}
_awkward_unit = 'm² ) \\ "'

check("takeoff meta round trip",
      main.decode_takeoff_meta(main.encode_takeoff_meta(_meta)), _meta)
check("takeoff meta missing key", main.decode_takeoff_meta(None), _empty_meta)
check("takeoff meta corrupt", main.decode_takeoff_meta("not base64 at all!!"), _empty_meta)
check("takeoff meta future version",
      main.decode_takeoff_meta(main.encode_takeoff_meta(
          {"v": 99, "pins": 7})), _empty_meta)
# A drawing saved by 1.0.16 still has to open, and its pin counter is the one
# thing in that payload we cannot regenerate - losing it renumbers every pin.
check("a 1.0.16 payload keeps its pin counter and drops its pages map",
      main.decode_takeoff_meta(main.encode_takeoff_meta(
          {"v": 1, "pins": 5, "pages": {"12": {"scale": 0.25, "unit": "ft"}}})),
      {"v": 1, "pins": 5})

# ---- takeoff: subject markers linking a measurement to its label ----
check("subject round trip shape",
      main.parse_measure_subject(
          main.encode_measure_subject("m", "a1b2c3d4", "kitchen floor")),
      ("m", "a1b2c3d4", "kitchen floor"))
check("subject round trip label",
      main.parse_measure_subject(main.encode_measure_subject("l", "a1b2c3d4")),
      ("l", "a1b2c3d4", ""))
check("subject label may contain the separator",
      main.parse_measure_subject(
          main.encode_measure_subject("m", "a1b2c3d4", "wall | north"))[2],
      "wall | north")
check("subject foreign", main.parse_measure_subject("Highlight"), None)
check("subject none", main.parse_measure_subject(None), None)
check("legacy distance", main.legacy_measure_kind("Distance: 12.50 ft"), "length")
check("legacy area", main.legacy_measure_kind("Area: 45.20 ft²"), "area")
check("legacy arrow is not a measurement", main.legacy_measure_kind("Arrow"), None)
check("legacy none", main.legacy_measure_kind(None), None)

# ---- takeoff: geometry and formatting, extracted so they can be tested ----
check("distance 3-4-5", main.point_distance((0, 0), (3, 4)), 5.0)
check("distance zero", main.point_distance((7, 7), (7, 7)), 0.0)
check("area unit square",
      main.polygon_area([(0, 0), (0, 1), (1, 1), (1, 0)]), 1.0)
check("area winding does not matter",
      main.polygon_area([(0, 0), (1, 0), (1, 1), (0, 1)]), 1.0)
check("area degenerate two points", main.polygon_area([(0, 0), (1, 1)]), 0.0)
check("area repeated vertex", main.polygon_area([(2, 2), (2, 2), (2, 2)]), 0.0)
check("format length calibrated", main.format_length(100.0, 0.25, "ft"), "25.00 ft")
check("format length uncalibrated", main.format_length(72.0, None, "ft"), "1.00 in")
check("format area calibrated", main.format_area(100.0, 0.5, "m"), "25.00 m²")
check("format area uncalibrated",
      main.format_area(72.0 ** 2, None, "m"), "1.00 in²")

# ---- takeoff: per-page calibration stored on the page object ----
check("page scale round trip",
      main.decode_page_scale(main.encode_page_scale(0.25, "ft")),
      {"scale": 0.25, "unit": "ft"})
check("page scale awkward unit",
      main.decode_page_scale(main.encode_page_scale(1.5, _awkward_unit))["unit"],
      _awkward_unit)
check("page scale is a pdf string literal",
      main.encode_page_scale(1.0, "ft")[0] + main.encode_page_scale(1.0, "ft")[-1],
      "()")
check("page scale junk", main.decode_page_scale("(not base64!!)"), None)
check("page scale null", main.decode_page_scale("null"), None)
check("page scale none", main.decode_page_scale(None), None)

# ---- takeoff: measurement label size scales with the sheet ----
check("label size on a letter page is todays 9pt",
      main.label_font_size(612.0, 792.0, 1.0), 9.0)
check("label size is the same in landscape",
      main.label_font_size(792.0, 612.0, 1.0), 9.0)
check("label size on an ARCH D sheet is much bigger",
      round(main.label_font_size(1728.0, 2592.0, 1.0), 1), 29.5)
check("label size on ARCH D landscape matches portrait",
      round(main.label_font_size(2592.0, 1728.0, 1.0), 1), 29.5)
check("label size doubles with the multiplier",
      main.label_font_size(612.0, 792.0, 2.0), 18.0)
check("label size has a floor", main.label_font_size(40.0, 50.0, 0.1), 6.0)
check("label size has a ceiling", main.label_font_size(99999.0, 9.0, 4.0), 72.0)

# finding 7: a corrupt-but-parseable scale must not reach the page as "nan ft"
import base64 as _b64, json as _json


def _raw_scale(value):
    return "(" + _b64.b64encode(
        ('{"s":%s,"u":"ft"}' % value).encode("utf-8")).decode("ascii") + ")"


check("page scale rejects NaN", main.decode_page_scale(_raw_scale("NaN")), None)
check("page scale rejects Infinity",
      main.decode_page_scale(_raw_scale("Infinity")), None)
check("page scale rejects a negative", main.decode_page_scale(_raw_scale("-2")), None)
check("page scale accepts a normal one",
      main.decode_page_scale(_raw_scale("0.25")), {"scale": 0.25, "unit": "ft"})

# finding 6: a payload this build cannot read must not be silently overwritten
check("readable payload is readable",
      main.takeoff_payload_readable(main.encode_takeoff_meta(
          {"v": 1, "pins": 2})), True)
check("future payload is not readable",
      main.takeoff_payload_readable(main.encode_takeoff_meta(
          {"v": 99, "pins": 0})), False)
check("corrupt payload is not readable",
      main.takeoff_payload_readable("not base64 at all!!"), False)
check("absent payload is readable (nothing to lose)",
      main.takeoff_payload_readable(None), True)

# ---- measurement line end styles ----
import fitz as _fitz

check("ends default to none",
      main.measure_line_ends("none"), (_fitz.PDF_ANNOT_LE_NONE, _fitz.PDF_ANNOT_LE_NONE))
check("ends open arrow is a V",
      main.measure_line_ends("open"),
      (_fitz.PDF_ANNOT_LE_OPEN_ARROW, _fitz.PDF_ANNOT_LE_OPEN_ARROW))
check("ends closed arrow is a filled triangle",
      main.measure_line_ends("closed"),
      (_fitz.PDF_ANNOT_LE_CLOSED_ARROW, _fitz.PDF_ANNOT_LE_CLOSED_ARROW))
check("ends legacy 'arrows' still means the open V",
      main.measure_line_ends("arrows"),
      (_fitz.PDF_ANNOT_LE_OPEN_ARROW, _fitz.PDF_ANNOT_LE_OPEN_ARROW))

# line weight, which is what actually scales a PDF line-end symbol
check("weight thin", main.measure_border_width("thin"), 1.0)
check("weight normal", main.measure_border_width("normal"), 1.5)
check("weight thick", main.measure_border_width("thick"), 2.5)
check("weight extra", main.measure_border_width("extra"), 4.0)
check("weight unknown falls back to normal",
      main.measure_border_width("enormous"), 1.5)
check("weight None falls back to normal", main.measure_border_width(None), 1.5)
check("ends dots",
      main.measure_line_ends("dots"),
      (_fitz.PDF_ANNOT_LE_CIRCLE, _fitz.PDF_ANNOT_LE_CIRCLE))
check("ends ticks",
      main.measure_line_ends("ticks"),
      (_fitz.PDF_ANNOT_LE_SLASH, _fitz.PDF_ANNOT_LE_SLASH))
check("ends unknown falls back to none",
      main.measure_line_ends("wiggly"),
      (_fitz.PDF_ANNOT_LE_NONE, _fitz.PDF_ANNOT_LE_NONE))
check("ends None falls back to none",
      main.measure_line_ends(None),
      (_fitz.PDF_ANNOT_LE_NONE, _fitz.PDF_ANNOT_LE_NONE))

# ---- custom arrowheads drawn as geometry, independent of line weight ----
check("end size small", main.measure_end_size_pts("small"), 4.0)
check("end size normal", main.measure_end_size_pts("normal"), 7.0)
check("end size large", main.measure_end_size_pts("large"), 11.0)
check("end size huge", main.measure_end_size_pts("huge"), 16.0)
check("end size unknown falls back", main.measure_end_size_pts("gigantic"), 7.0)

_pts = main.arrow_polyline_points((0.0, 0.0), (100.0, 0.0), 10.0)
check("arrow polyline has 8 vertices", len(_pts), 8)
check("arrow polyline traces head, shaft, head",
      [(round(x, 2), round(y, 2)) for x, y in _pts],
      [(10.0, 4.2), (0.0, 0.0), (10.0, -4.2), (0.0, 0.0),
       (100.0, 0.0), (90.0, 4.2), (100.0, 0.0), (90.0, -4.2)])
check("arrow polyline tips are the measured points",
      (_pts[1], _pts[4]), ((0.0, 0.0), (100.0, 0.0)))
_v = main.arrow_polyline_points((10.0, 10.0), (10.0, 10.0), 8.0)
check("arrow polyline survives a zero-length line", len(_v), 8)

# ---- takeoff: the machine marker moves off Subject, which other readers show ----
check("measure key round trip",
      main.parse_measure_key(main.encode_measure_key("m", "a1b2c3d4")),
      ("m", "a1b2c3d4"))
check("measure key junk", main.parse_measure_key("(not base64!!)"), None)
check("measure key none", main.parse_measure_key(None), None)
check("measure key null", main.parse_measure_key("null"), None)
check("identity from the new key keeps Subject as the label",
      main.measure_identity("kitchen floor", main.encode_measure_key("m", "a1b2c3d4")),
      ("m", "a1b2c3d4", "kitchen floor"))
check("identity from the new key with no label",
      main.measure_identity("", main.encode_measure_key("l", "a1b2c3d4")),
      ("l", "a1b2c3d4", ""))
check("identity falls back to a legacy JP1 subject",
      main.measure_identity(main.encode_measure_subject("m", "a1b2c3d4", "wall"), None),
      ("m", "a1b2c3d4", "wall"))
# A measurement re-saved by this build carries the new key AND its old marker
# still in Subject. The key's id must win, and the label must never come back
# as the raw marker text. 1.0.15/1.0.16 always wrote an empty legacy label, so
# the realistic case is the second one; the first proves a stray label is kept
# rather than discarded, since losing a label is worse than keeping one.
check("identity prefers the key's id, keeping any legacy label",
      main.measure_identity(main.encode_measure_subject("m", "999999ff", "old"),
                            main.encode_measure_key("m", "a1b2c3d4")),
      ("m", "a1b2c3d4", "old"))
check("identity of a real 1.0.16 measurement re-saved by this build",
      main.measure_identity(main.encode_measure_subject("m", "999999ff"),
                            main.encode_measure_key("m", "a1b2c3d4")),
      ("m", "a1b2c3d4", ""))
check("identity of something else", main.measure_identity("Highlight", None), None)
check("identity of nothing", main.measure_identity(None, None), None)

# ---- takeoff: collecting measurements into totals ----
# A wrong total is more expensive than an absent one, so the rules here are
# strict: nothing is added to anything it is not the same KIND and the same
# UNIT as, and a measurement with no name is reported as unnamed rather than
# quietly folded into something else.
_rows = [
    {"page": 0, "label": "kitchen floor", "kind": "area", "value": 12.5, "unit": "ft", "xref": 1, "legacy": False},
    {"page": 0, "label": "kitchen floor", "kind": "area", "value": 7.5, "unit": "ft", "xref": 2, "legacy": False},
    {"page": 0, "label": "kitchen floor", "kind": "length", "value": 3.0, "unit": "ft", "xref": 3, "legacy": False},
    {"page": 1, "label": "", "kind": "length", "value": 2.0, "unit": "ft", "xref": 4, "legacy": True},
    {"page": 2, "label": "trim", "kind": "length", "value": 1000.0, "unit": "mm", "xref": 5, "legacy": False},
]
_g = main.group_takeoff(_rows)
check("groups by label and kind", len(_g), 4)
check("areas total",
      [g["total"] for g in _g if g["label"] == "kitchen floor" and g["kind"] == "area"],
      [20.0])
check("lengths are not added to areas",
      [g["total"] for g in _g if g["label"] == "kitchen floor" and g["kind"] == "length"],
      [3.0])
check("an unlabelled row groups as Unlabelled",
      [g["label"] for g in _g if g["rows"][0]["legacy"]], ["Unlabelled"])
check("a different unit never joins another group",
      sorted(set(g["unit"] for g in _g)), ["ft", "mm"])
check("group counts its rows",
      [g["count"] for g in _g if g["label"] == "kitchen floor" and g["kind"] == "area"],
      [2])
check("group keeps the rows it totalled",
      [len(g["rows"]) for g in _g if g["label"] == "kitchen floor" and g["kind"] == "area"],
      [2])
check("empty input", main.group_takeoff([]), [])

# Unlabelled is the absence of a name, not a name. It sorts LAST, under the
# things the estimator actually named, however the alphabet would order it.
check("sorted by label then kind, with Unlabelled last",
      [(g["label"], g["kind"]) for g in _g],
      [("kitchen floor", "area"), ("kitchen floor", "length"),
       ("trim", "length"), ("Unlabelled", "length")])

# Typing the same thing with different capitals is a typo, not two things.
# The first spelling seen is the one shown, so the panel reads the way the
# user wrote it rather than in some normalised form they never typed.
_case = [
    {"page": 0, "label": "Wall", "kind": "length", "value": 2.0, "unit": "ft", "xref": 1, "legacy": False},
    {"page": 0, "label": "wall", "kind": "length", "value": 3.0, "unit": "ft", "xref": 2, "legacy": False},
    {"page": 0, "label": " wall ", "kind": "length", "value": 5.0, "unit": "ft", "xref": 3, "legacy": False},
]
check("Wall and wall and ' wall ' are one group, shown as first typed",
      [(g["label"], g["total"], g["count"]) for g in main.group_takeoff(_case)],
      [("Wall", 10.0, 3)])

# Same name, same kind, different units: two groups. Summing feet and
# millimetres would be the single worst thing this function could do.
_units = [
    {"page": 0, "label": "trim", "kind": "length", "value": 10.0, "unit": "ft", "xref": 1, "legacy": False},
    {"page": 1, "label": "trim", "kind": "length", "value": 3000.0, "unit": "mm", "xref": 2, "legacy": False},
]
check("feet and millimetres under one name stay apart",
      [(g["unit"], g["total"]) for g in main.group_takeoff(_units)],
      [("ft", 10.0), ("mm", 3000.0)])

# ---- takeoff: the CSV a quote gets built from ----
# Numbers are written at FULL precision and the spreadsheet does the rounding.
# A CSV is data, not a printed report: rounding here would throw away precision
# the user cannot get back, and - worse - a column whose rows do not add up to
# their own subtotal is a file nobody trusts twice.
_csv_src = [
    {"page": 0, "label": "wall", "kind": "length", "value": 24.011904761904763, "unit": "ft", "xref": 1, "legacy": False},
    {"page": 0, "label": "wall", "kind": "length", "value": 24.178571428571427, "unit": "ft", "xref": 2, "legacy": False},
    {"page": 1, "label": "floor", "kind": "area", "value": 384.13, "unit": "ft", "xref": 3, "legacy": False},
    {"page": 2, "label": "", "kind": "length", "value": 2.0, "unit": "ft", "xref": 4, "legacy": True},
    {"page": 3, "label": "trim", "kind": "length", "value": 1000.0, "unit": "mm", "xref": 5, "legacy": False},
]
_csv = main.takeoff_csv_rows(main.group_takeoff(_csv_src))

check("csv header",
      _csv[0], ["Row", "Label", "Kind", "Value", "Unit", "Page"])
check("csv has a header, 5 measurements, 4 subtotals and 3 grand totals",
      len(_csv), 1 + 5 + 4 + 3)
check("csv empty input is the header alone",
      main.takeoff_csv_rows([]), [["Row", "Label", "Kind", "Value", "Unit", "Page"]])

# The property that makes the file trustworthy: SUM of the detail rows IS the
# subtotal, to the last digit. Not approximately.
_wall = [r for r in _csv if r[1] == "wall"]
check("a subtotal is exactly the sum of its own detail rows",
      [r for r in _wall if r[0] == "subtotal"][0][3],
      sum(r[3] for r in _wall if r[0] == "measurement"))
check("detail rows keep full precision, not 2 dp",
      [r[3] for r in _wall if r[0] == "measurement"],
      [24.011904761904763, 24.178571428571427])

check("pages are numbered from 1, as the app shows them",
      [r[5] for r in _csv if r[0] == "measurement" and r[1] == "floor"], [2])
check("subtotal rows carry no page",
      sorted(set(r[5] for r in _csv if r[0] == "subtotal")), [""])

# A measurement drawn before labelling was recomputed at a scale that may not
# be the one it was drawn at. The panel says so; the export must not drop it.
check("a pre-labelling measurement is marked in the export",
      [(r[0], r[1]) for r in _csv if r[0].startswith("measurement") and r[1] == "Unlabelled"],
      [("measurement-legacy", "Unlabelled")])

# Grand totals are per kind AND unit, and feet never join millimetres.
check("grand totals, one per kind and unit, never merged",
      [(r[1], r[2], r[3], r[4]) for r in _csv if r[0] == "total"],
      [("All areas", "area", 384.13, "ft\u00b2"),
       ("All lengths", "length", 50.19047619047619, "ft"),
       ("All lengths", "length", 1000.0, "mm")])

# The unit column is what a person reads, so an area says ft2, not ft. One
# definition serves the panel and the export - getting it right in one place
# and wrong in the other would be worse than getting it wrong in both.
check("an area row reads in squared units",
      sorted(set(r[4] for r in _csv if r[2] == "area")), ["ft\u00b2"])
check("a length row is untouched",
      sorted(set(r[4] for r in _csv if r[2] == "length")), ["ft", "mm"])
check("display unit squares an area", main.display_unit("area", "m"), "m\u00b2")
check("display unit leaves a length alone", main.display_unit("length", "m"), "m")

# ---- crash recovery: the pure decisions ----
# Everything here is arithmetic and JSON. The timer, the worker thread, the
# dialog and real PDFs are verified by hand - these are the parts that can be
# got wrong silently.
_rmeta = {"v": 1, "id": "a1b2c3d4", "path": r"D:\Jobs\plan.pdf",
          "title": "plan.pdf", "when": 1765200000.0, "pages": 12, "measures": 7}

check("recovery meta round trip",
      main.decode_recovery_meta(main.encode_recovery_meta(_rmeta)), _rmeta)
check("recovery meta corrupt", main.decode_recovery_meta("{not json"), None)
check("recovery meta absent", main.decode_recovery_meta(None), None)
check("recovery meta empty", main.decode_recovery_meta(""), None)
# Declined, never guessed. A newer JustPages may write a shape this build
# cannot read, and offering it anyway would hand the user a broken recovery
# at the exact moment they are counting on it.
check("recovery meta from a future version is declined",
      main.decode_recovery_meta('{"v": 99, "id": "x"}'), None)
check("a never-saved document has no path",
      main.decode_recovery_meta(main.encode_recovery_meta(
          dict(_rmeta, path=None)))["path"], None)
# The file is ours alone, so it is plain readable JSON rather than base64.
# Someone poking at %APPDATA% should be able to see what it is.
check("recovery meta is readable text, not base64",
      '"title"' in main.encode_recovery_meta(_rmeta), True)

check("a clean document is never due", main.recovery_is_due(False, 0.0, 1e9), False)
check("a dirty document never written is due", main.recovery_is_due(True, 0.0, 1e9), True)
check("a dirty document written 179s ago is not due yet",
      main.recovery_is_due(True, 1000.0, 1179.0), False)
check("a dirty document written 181s ago is due",
      main.recovery_is_due(True, 1000.0, 1181.0), True)
check("the interval can be shortened to 90s",
      main.recovery_is_due(True, 1000.0, 1091.0, 90.0), True)
check("90s interval does not fire at 89s",
      main.recovery_is_due(True, 1000.0, 1089.0, 90.0), False)

check("age, under a minute",
      main.describe_recovery_age(1000.0, 1030.0), "less than a minute earlier")
check("age, one minute", main.describe_recovery_age(1000.0, 1090.0), "1 minute earlier")
check("age, minutes",
      main.describe_recovery_age(1000.0, 1000.0 + 26 * 60), "26 minutes earlier")
check("age, one hour", main.describe_recovery_age(1000.0, 1000.0 + 65 * 60), "1 hour earlier")
check("age, hours", main.describe_recovery_age(1000.0, 1000.0 + 150 * 60), "2 hours earlier")
# A machine whose clock moved must not be told its work is from the future.
check("a clock that went backwards does not produce a negative age",
      main.describe_recovery_age(2000.0, 1000.0), "less than a minute earlier")
check("age of an unknown time", main.describe_recovery_age(None, 1000.0), "time unknown")
check("age, just under a day", main.describe_recovery_age(0.0, 86399.0),
      "23 hours earlier")
# A copy found 12 days later must not be described as "288 hours earlier".
check("age, one day", main.describe_recovery_age(0.0, 86400.0), "1 day earlier")
check("age, not quite two days is still one", main.describe_recovery_age(0.0, 172799.0),
      "1 day earlier")
check("age, days", main.describe_recovery_age(0.0, 288 * 3600.0), "12 days earlier")

# ---- crash recovery: ordering what was found ----
# A PDF whose JSON is missing or unreadable is still OFFERED. The crash may
# have landed between the two writes, and the document is the valuable half -
# refusing to show it because we cannot say when it was taken would throw away
# the very thing the reader is here for.
check("newest first, and an entry with no metadata sorts last",
      [e["id"] for e in main.sort_recoveries([
          {"id": "a", "meta": {"when": 100.0}},
          {"id": "b", "meta": None},
          {"id": "c", "meta": {"when": 200.0}}])],
      ["c", "a", "b"])
check("nothing found", main.sort_recoveries([]), [])
check("all unknown keeps the order it was given",
      [e["id"] for e in main.sort_recoveries([
          {"id": "x", "meta": None}, {"id": "y", "meta": None}])],
      ["x", "y"])
check("a metadata block with no timestamp counts as unknown",
      [e["id"] for e in main.sort_recoveries([
          {"id": "p", "meta": {}}, {"id": "q", "meta": {"when": 5.0}}])],
      ["q", "p"])

# ---- view: Fit Page zoom ----
# Page sizes are as shown, so a rotated or cropped page arrives already turned.
# The 24 is the margin left around the page.
check("fit page, portrait page", main.fit_page_zoom(612, 792, 1000, 1000), 976 / 792)
check("fit page, landscape page", main.fit_page_zoom(792, 612, 1000, 1000), 976 / 792)
check("fit page, wide window is limited by height",
      main.fit_page_zoom(612, 792, 2000, 600), 576 / 792)
check("fit page, tall window is limited by width",
      main.fit_page_zoom(612, 792, 500, 2000), 476 / 612)
check("fit page, zero window", main.fit_page_zoom(612, 792, 0, 0), None)
check("fit page, window smaller than the margin",
      main.fit_page_zoom(612, 792, 20, 20), None)
check("fit page, empty page", main.fit_page_zoom(0, 0, 1000, 1000), None)

# ---- shortcuts to synced folders ----
# Every path and name here is made up.
_nc = (b"[Accounts]\n"
       b"0\\url=https://cloud.example.com\n"
       b"0\\dav_user=sam\n"
       b"0\\Folders\\1\\localPath=C:/Users/Sam/Nextcloud/\n"
       b"0\\Folders\\1\\journalPath=.sync_abc.db\n"
       b"1\\Folders\\2\\localPath=D:\\\\Work\\\\Cloud\r\n")
check("nextcloud, two folders and nothing else from the file",
      main.parse_nextcloud_folders(_nc.splitlines(True)),
      ["C:/Users/Sam/Nextcloud/", "D:\\Work\\Cloud"])
check("nextcloud, forward slashes",
      main.parse_nextcloud_folders([b"0\\Folders\\1\\localPath=C:/Cloud/Plans/"]),
      ["C:/Cloud/Plans/"])
check("nextcloud, accented letters as UTF-8",
      main.parse_nextcloud_folders(
          ["0\\Folders\\1\\localPath=C:/Users/Ren\u00e9/Nextcloud/".encode("utf-8")]),
      ["C:/Users/Ren\u00e9/Nextcloud/"])
check("nextcloud, accented letters as older Qt escapes",
      main.parse_nextcloud_folders(
          [b"0\\Folders\\1\\localPath=C:/Users/Ren\\xe9/Nextcloud/"]),
      ["C:/Users/Ren\u00e9/Nextcloud/"])
check("nextcloud, quoted value",
      main.parse_nextcloud_folders([b'0\\Folders\\1\\localPath="C:/Plans, 2026/"']),
      ["C:/Plans, 2026/"])
check("nextcloud, an escaped backslash before an x is not a letter code",
      main.parse_nextcloud_folders([b"0\\Folders\\1\\localPath=C:\\\\xeno"]),
      ["C:\\xeno"])
check("nextcloud, empty file", main.parse_nextcloud_folders([]), [])
check("nextcloud, broken file",
      main.parse_nextcloud_folders(
          [b"\x00\xff\xfe\n", b"[Acc", b"localPath", b"localPath=\n",
           b"0\\localPath=C:/a\x00b\n", b"===\n"]), [])

check("folders, duplicates by case or trailing slash",
      main.label_folders([("OneDrive", "C:\\Users\\Sam\\OneDrive"),
                          ("OneDrive", "c:\\users\\sam\\onedrive"),
                          ("OneDrive", "C:/Users/Sam/OneDrive/")]),
      [("OneDrive", "C:\\Users\\Sam\\OneDrive")])
check("folders, same label gets the folder's own name",
      main.label_folders([("Nextcloud", "C:\\Cloud\\Home"),
                          ("Nextcloud", "D:\\Cloud\\Work"),
                          ("OneDrive", "C:\\OneDrive")]),
      [("Nextcloud (Home)", "C:\\Cloud\\Home"),
       ("Nextcloud (Work)", "D:\\Cloud\\Work"),
       ("OneDrive", "C:\\OneDrive")])
check("folders, same label and same name get the full path",
      main.label_folders([("Plans", "C:\\A\\Plans"), ("Plans", "C:\\B\\Plans")]),
      [("Plans (C:\\A\\Plans)", "C:\\A\\Plans"),
       ("Plans (C:\\B\\Plans)", "C:\\B\\Plans")])
check("folders, the top of a drive is named by its path",
      main.folder_name("G:\\"), "G:\\")
check("folders, none", main.label_folders([]), [])
_here = os.path.dirname(os.path.abspath(__file__))
check("a folder that is gone is left out",
      main.folders_present([_here, os.path.join(_here, "no-such-folder-here")]) == [_here],
      True)

print()
if _fails:
    print("%d FAILED: %s" % (len(_fails), ", ".join(_fails)))
    sys.exit(1)
print("all passed")
