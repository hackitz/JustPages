# Takeoff Totals — Increment 1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make a calibrated drawing keep its scale, its pin numbering and its measurement labels across save, reopen, page reorder and recalibration.

**Architecture:** A versioned JSON payload, base64-encoded, stored under a private `/JustPages` key in the PDF catalog, holding per-page scale and unit keyed by **page xref** (stable across reordering) plus the Issue Pin counter. Each measurement's shape annotation and its FreeText label annotation carry a shared id in their `Subject` field, so the pair can be found, rewritten and deleted together. All parsing, encoding and geometry maths live in pure module-level functions that `test_logic.py` can exercise without Qt or a PDF.

**Tech Stack:** Python 3.12, PySide6 6.11.1, PyMuPDF 1.28.0 (all pinned in `requirements.txt`), stdlib `json` and `base64`. No new dependencies.

**Spec:** `docs/superpowers/specs/2026-12-04-takeoff-totals-design.md`

**Scope:** Increment 1 of five. Increments 2-5 (labels and the panel, CSV export
and the flatten warning, panel interaction, counts via labelled pins) get their own
plans when this one ships.

## Global Constraints

- Single-file app: all app code goes in `main.py`. **Edit by symbol name, never by line number.**
- Tests go in `test_logic.py`: plain Python, no pytest, no Qt window, no PDF file. Use the existing `check(name, got, want)` helper. Run with `python test_logic.py`.
- **Never run builds or tests, and never commit.** Hand Kev one command at a time and wait for the result.
- No new dependencies. AGPL-3.0 compatibility is required of anything added.
- The build interpreter is `%LOCALAPPDATA%\Programs\Python\Python312\python.exe`, not PATH `python`.
- Catalog key name: `/JustPages`. Payload version starts at `1`.
- Every release runs `RELEASE-CHECKLIST.md`, including publishing matching tagged source.

## Review Focus

Input classes the spec implies but does not call out. Each has a test in the task that owns the code.

1. **Pages reordered, deleted or inserted after calibrating** — calibration must follow the page, not its position. (Task 1, Task 4)
2. **A unit string containing `)`, `\` or non-ASCII** (`m²`, `"`) — must survive the round trip into a PDF string without corrupting the payload. (Task 1)
3. **A PDF with no `/JustPages` key** — every existing document in the world. Must load with defaults, never raise. (Task 1)
4. **A `/JustPages` payload from a future version, or corrupt** — must be ignored, not crash the open. (Task 1)
5. **A degenerate measurement** — two identical points, or a polygon with fewer than three distinct vertices. Must yield zero, not an exception or a NaN. (Task 3)

---

### Task 1: Takeoff metadata codec

**Files:**
- Modify: `main.py` (new module-level functions, near `_sign`)
- Test: `test_logic.py`

**Interfaces:**
- Produces: `encode_takeoff_meta(meta: dict) -> str` and `decode_takeoff_meta(raw: str | None) -> dict`. The canonical shape is `{"v": 1, "pins": int, "pages": {str(page_xref): {"scale": float, "unit": str}}}`. `decode_takeoff_meta` returns `{"v": 1, "pins": 0, "pages": {}}` for `None`, empty, corrupt, or a payload whose `v` it does not understand.

- [ ] **Step 1: Write the failing tests**

```python
check("takeoff meta round trip",
      main.decode_takeoff_meta(main.encode_takeoff_meta(
          {"v": 1, "pins": 3, "pages": {"12": {"scale": 0.25, "unit": "ft"}}})),
      {"v": 1, "pins": 3, "pages": {"12": {"scale": 0.25, "unit": "ft"}}})
check("takeoff meta awkward unit survives",
      main.decode_takeoff_meta(main.encode_takeoff_meta(
          {"v": 1, "pins": 0, "pages": {"4": {"scale": 1.0, "unit": 'm\u00b2 ) \\ "'}}}
      ))["pages"]["4"]["unit"], 'm\u00b2 ) \\ "')
check("takeoff meta missing key", main.decode_takeoff_meta(None),
      {"v": 1, "pins": 0, "pages": {}})
check("takeoff meta corrupt", main.decode_takeoff_meta("not base64 at all!!"),
      {"v": 1, "pins": 0, "pages": {}})
check("takeoff meta future version",
      main.decode_takeoff_meta(main.encode_takeoff_meta({"v": 99, "pins": 7, "pages": {}})),
      {"v": 1, "pins": 0, "pages": {}})
check("takeoff meta keyed by xref not index",
      sorted(main.decode_takeoff_meta(main.encode_takeoff_meta(
          {"v": 1, "pins": 0, "pages": {"31": {"scale": 2.0, "unit": "mm"}}}))["pages"]),
      ["31"])
```

- [ ] **Step 2: Run the tests and watch them fail**

Hand Kev: `python test_logic.py`. Expected: the six new cases FAIL with `AttributeError: module 'main' has no attribute 'encode_takeoff_meta'`.

- [ ] **Step 3: Implement `encode_takeoff_meta(meta: dict) -> str` and `decode_takeoff_meta(raw: str | None) -> dict` in `main.py`**

JSON with `sort_keys=True` and `separators=(",", ":")`, UTF-8, then base64 — base64 so the payload can never contain a character that needs escaping inside a PDF literal string. Decode catches every exception and returns the empty default; it also returns the default when `v` is not `1`.

- [ ] **Step 4: Run the tests and watch them pass**

Hand Kev: `python test_logic.py`. Expected: all cases `ok`.

- [ ] **Step 5: Commit**

```bash
git add main.py test_logic.py
git commit -m "feat(takeoff): versioned catalog metadata codec"
```

---

### Task 2: Measurement subject markers

**Files:**
- Modify: `main.py` (module-level, beside Task 1's functions)
- Test: `test_logic.py`

**Interfaces:**
- Produces: `encode_measure_subject(role: str, mid: str, label: str = "") -> str` where `role` is `"m"` (the shape) or `"l"` (its printed label); `parse_measure_subject(subject: str | None) -> tuple[str, str, str] | None` returning `(role, mid, label)` or `None` when the subject is not ours; `legacy_measure_kind(content: str | None) -> str | None` returning `"length"`, `"area"` or `None` from an old annotation's content prefix.

- [ ] **Step 1: Write the failing tests**

```python
check("subject round trip shape",
      main.parse_measure_subject(main.encode_measure_subject("m", "a1b2c3d4", "kitchen floor")),
      ("m", "a1b2c3d4", "kitchen floor"))
check("subject round trip label",
      main.parse_measure_subject(main.encode_measure_subject("l", "a1b2c3d4")),
      ("l", "a1b2c3d4", ""))
check("subject label may contain the separator",
      main.parse_measure_subject(main.encode_measure_subject("m", "a1b2c3d4", "wall | north"))[2],
      "wall | north")
check("subject foreign", main.parse_measure_subject("Highlight"), None)
check("subject none", main.parse_measure_subject(None), None)
check("legacy distance", main.legacy_measure_kind("Distance: 12.50 ft"), "length")
check("legacy area", main.legacy_measure_kind("Area: 45.20 ft\u00b2"), "area")
check("legacy arrow is not a measurement", main.legacy_measure_kind("Arrow"), None)
check("legacy none", main.legacy_measure_kind(None), None)
```

- [ ] **Step 2: Run the tests and watch them fail**

Hand Kev: `python test_logic.py`. Expected: the nine new cases FAIL.

- [ ] **Step 3: Implement the three functions in `main.py`**

Format: `JP1|<role>|<mid>|<label>`, split with `maxsplit=3` so a label containing `|` survives. `mid` is 8 lowercase hex characters. `legacy_measure_kind` matches the literal prefixes `"Distance: "` and `"Area: "` only.

- [ ] **Step 4: Run the tests and watch them pass**

Hand Kev: `python test_logic.py`. Expected: all cases `ok`.

- [ ] **Step 5: Commit**

```bash
git add main.py test_logic.py
git commit -m "feat(takeoff): subject markers linking a measurement to its label"
```

---

### Task 3: Geometry and formatting as pure functions

**Files:**
- Modify: `main.py` — extract from `PdfDocument.measure_distance`, `PdfDocument.measure_area`, `PdfDocument._fmt_len`, `PdfDocument._fmt_area`
- Test: `test_logic.py`

**Interfaces:**
- Produces: `point_distance(p1: tuple, p2: tuple) -> float`; `polygon_area(points: list[tuple]) -> float` (shoelace, absolute); `format_length(pts: float, scale: float | None, unit: str) -> str`; `format_area(pts2: float, scale: float | None, unit: str) -> str`. The two formatters keep today's output exactly: two decimal places, and the uncalibrated fallback to true PDF inches (`pts / 72`, `pts2 / 72**2`) with unit `in` / `in²`.
- Consumes: nothing.

- [ ] **Step 1: Write the failing tests**

```python
check("distance 3-4-5", main.point_distance((0, 0), (3, 4)), 5.0)
check("distance zero", main.point_distance((7, 7), (7, 7)), 0.0)
check("area unit square", main.polygon_area([(0, 0), (0, 1), (1, 1), (1, 0)]), 1.0)
check("area winding does not matter",
      main.polygon_area([(0, 0), (1, 0), (1, 1), (0, 1)]), 1.0)
check("area degenerate two points", main.polygon_area([(0, 0), (1, 1)]), 0.0)
check("area repeated vertex", main.polygon_area([(2, 2), (2, 2), (2, 2)]), 0.0)
check("format length calibrated", main.format_length(100.0, 0.25, "ft"), "25.00 ft")
check("format length uncalibrated", main.format_length(72.0, None, "ft"), "1.00 in")
check("format area calibrated", main.format_area(100.0, 0.5, "m"), "25.00 m\u00b2")
check("format area uncalibrated", main.format_area(72.0 ** 2, None, "m"), "1.00 in\u00b2")
```

- [ ] **Step 2: Run the tests and watch them fail**

Hand Kev: `python test_logic.py`. Expected: the ten new cases FAIL.

- [ ] **Step 3: Implement the four functions at module level, then make the methods call them**

`PdfDocument._fmt_len` becomes `return format_length(pts, self.scale, self.unit)` and `_fmt_area` likewise; `measure_distance` and `measure_area` compute through `point_distance` and `polygon_area` instead of inline maths. Behaviour must not change — these are the same numbers, relocated.

- [ ] **Step 4: Run the tests and watch them pass**

Hand Kev: `python test_logic.py`. Expected: all cases `ok`, including every pre-existing one.

- [ ] **Step 5: Commit**

```bash
git add main.py test_logic.py
git commit -m "refactor(takeoff): extract geometry and formatting as testable functions"
```

---

### Task 4: Persist calibration and the pin counter in the document

**Files:**
- Modify: `main.py` — `PdfDocument.open`, `PdfDocument.set_calibration`, `PdfDocument.clear_calibration`, `PdfDocument.add_issue_pin`, and every save path (`save`, `save_as`, and the copy variants that write the live document)
- Test: manual, plus the Task 1 tests that already cover the codec

**Interfaces:**
- Consumes: `encode_takeoff_meta`, `decode_takeoff_meta` (Task 1)
- Produces: `PdfDocument.page_scale(page_index) -> tuple[float | None, str]` returning scale and unit for that page; `PdfDocument.set_calibration(page_index, pdf_distance_pts, real_length, unit) -> bool` — **note the new first parameter**; `PdfDocument.clear_calibration(page_index)`; `PdfDocument._takeoff_meta` holding the decoded dict in memory; `PdfDocument.meta_writable: bool`, False when the catalog cannot be written.

- [ ] **Step 1: Read the payload on open**

In `PdfDocument.open`, after the document is opened and authenticated, read `/JustPages` from `self.doc.pdf_catalog()` with `xref_get_key` and store `decode_takeoff_meta(...)` in `self._takeoff_meta`. Restore `self.pin_counter` from its `pins` value. Set `self.meta_writable` False if the read raises or the document reports itself read-only.

- [ ] **Step 2: Key calibration by page xref, not page index**

`set_calibration` and `page_scale` translate a page index to `self.doc[page_index].xref` and use `str(xref)` as the `pages` key. This is what makes calibration survive reorder, delete and insert — the review focus item. `self.scale` / `self.unit` remain as the *current page's* values so existing call sites keep working. The one caller that must change is the Calibrate Scale handler in `MainWindow`, which now passes the page index as the first argument.

- [ ] **Step 3: Write the payload on save**

Wherever the live document is written, serialise `self._takeoff_meta` (with `pins` refreshed from `self.pin_counter`) and set `/JustPages` on the catalog before the write. Skip silently when `meta_writable` is False. Do **not** write it in `create_safe_copy` or `save_flattened`, per the spec.

- [ ] **Step 4: Mark the document dirty on calibrate**

`set_calibration` sets `self.dirty = True`, since the calibration is now a real edit. When `meta_writable` is False it does not, and the status message says the scale applies to this session only.

- [ ] **Step 5: Verify by hand — hand Kev these, one at a time**

```powershell
cd "D:\Nextcloud\0-Apps i'm working on\Windows apps\pdf"
python main.py
```

Then: calibrate a page, measure something, save, close, reopen — the scale is still there and a new measurement reads the same. Drop two issue pins, save, close, reopen, drop a third — it is #3, not #1. Move that page to the end of the document, save, reopen — the calibration is still on that page. Open any PDF never touched by JustPages — it opens normally.

- [ ] **Step 6: Commit**

```bash
git add main.py
git commit -m "feat(takeoff): persist per-page calibration and pin counter in the PDF"
```

---

### Task 5: Keep the printed label consistent with its shape

**Files:**
- Modify: `main.py` — `PdfDocument.measure_distance`, `PdfDocument.measure_area`, `PdfDocument._label`, `PdfDocument.move_resize_object`, and the recalibrate path in `MainWindow`
- Test: manual

**Interfaces:**
- Consumes: `encode_measure_subject`, `parse_measure_subject` (Task 2); `point_distance`, `polygon_area`, `format_length`, `format_area` (Task 3); `page_scale` (Task 4)
- Produces: `PdfDocument.refresh_measurement_labels(page_index) -> int`, returning how many labels it rewrote.

- [ ] **Step 1: Stamp the pair on creation**

`measure_distance` and `measure_area` generate an 8-hex-character `mid`, set the shape's Subject to `encode_measure_subject("m", mid)` and pass `mid` to `_label`, which sets the FreeText's Subject to `encode_measure_subject("l", mid)`. Content strings stay exactly as they are today, so nothing that reads them breaks.

- [ ] **Step 2: Implement `refresh_measurement_labels(page_index)`**

Walk the page's annotations, build `{mid: shape}` and `{mid: label}` from their Subjects, recompute each shape's value from its own geometry and the page's current scale, and rewrite the matching label's text. Annotations with no marker — everything made before this version — are left alone. Return the count.

- [ ] **Step 3: Call it after recalibration**

The Calibrate Scale path calls `refresh_measurement_labels` for that page and reports in the status bar how many labels were updated, so a recalibration visibly corrects the sheet instead of silently disagreeing with it.

- [ ] **Step 4: Call it after a measurement shape is moved or resized**

In `move_resize_object`, when the moved annotation's Subject parses as role `"m"`, refresh that page's labels after the move completes.

- [ ] **Step 5: Verify by hand — hand Kev this**

```powershell
cd "D:\Nextcloud\0-Apps i'm working on\Windows apps\pdf"
python main.py
```

Then: measure a wall, recalibrate the page to a different scale — the printed number changes. Drag a measured line longer — the number follows. Undo — the number goes back. Open a drawing measured with an older version — labels stay as they were, nothing crashes.

- [ ] **Step 6: Commit**

```bash
git add main.py
git commit -m "feat(takeoff): rewrite measurement labels when their value changes"
```

---

### Task 6: Release

- [ ] **Step 1: Run the full logic suite**

Hand Kev: `python test_logic.py`. Expected: every case `ok`.

- [ ] **Step 2: Work `RELEASE-CHECKLIST.md` end to end**

Nine steps: run from source, logic tests, pin the folder and pause sync, build, run the BUILT app, make the listing match, product declarations, publish and tag the source, upload and submit, log it.

- [ ] **Step 3: What's new copy**

"Fixed: a calibrated drawing now keeps its scale when you close and reopen it, and keeps it per page. Fixed: issue pin numbering no longer restarts at #1. Changed: measurement labels update when you recalibrate a page or move a measurement."
