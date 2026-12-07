# Takeoff Totals — Increments 2–5 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn the measurements already on a drawing into a takeoff — labelled, grouped, totalled, visible in a panel and exportable — and let counts come from issue pins.

**Architecture:** Geometry stays the source of truth (Increment 1). Each measurement gains a human label stored in its annotation `Subject`; the machine marker moves OFF `Subject` into a private annotation key so other PDF readers show the label alone. Collection and grouping are pure functions over plain dicts, so `test_logic.py` proves the arithmetic without Qt or a PDF; the panel renders what they return.

**Tech Stack:** Python 3.12, PySide6 6.11.1, PyMuPDF 1.28.0 (pinned). stdlib `json`, `base64`, `csv`. No new dependencies.

**Spec:** `docs/superpowers/specs/2026-12-04-takeoff-totals-design.md`

**Scope:** Increments 2, 3, 4 and 5. Increment 1 shipped in 1.0.16.0. Each increment ends in a release task and is shippable alone.

## Global Constraints

- All app code in `main.py`. **Edit by symbol name, never line number.**
- Tests in `test_logic.py` using its `check(name, got, want)` helper: plain Python, no pytest, no Qt, no PDF.
- **Never run builds or tests, and never commit.** Hand Kev one command at a time.
- No new dependencies. AGPL-compatible only.
- Build interpreter is `%LOCALAPPDATA%\Programs\Python\Python312\python.exe`, not PATH `python`.
- **Labels are PINNED to their measurement** (Kev's decision, 2026-12-05): a label is always recentred on its shape. Dragging a label alone has no lasting effect. Do not add an offset.
- Every release runs `RELEASE-CHECKLIST.md` — all nine steps, including publishing matching tagged source.

## Review Focus

Input classes the tasks' own tests must cover. Each is assigned to the task that owns the code.

1. **A measurement whose label annotation was deleted.** Still has geometry, still counts; must appear in the panel, not crash it. (Task 3)
2. **Measurements written by 1.0.15/1.0.16**, whose marker lives in `Subject` as `JP1|m|…`. The format moves in Task 1 — those files must keep working, unchanged, forever. (Task 1)
3. **Pre-marker measurements** (before 1.0.15). No marker at all: grouped under "Unlabelled", never silently folded into a total. (Task 3)
4. **A document whose pages use different units** — feet on the plan, millimetres on the detail. Must never be summed into one figure. (Task 4)
5. **A large set** — 200 pages, several hundred measurements. Opening the panel must not freeze the window. (Task 5)

---

## Increment 2 — labels and the panel

### Task 1: Move the machine marker off Subject

**Files:** Modify `main.py` (`encode_measure_subject`, `parse_measure_subject`, `_label`, `measure_distance`, `measure_area`, `refresh_measurement_labels`); Test `test_logic.py`

**Interfaces:**
- Produces: `encode_measure_key(role: str, mid: str) -> str` and `parse_measure_key(raw: str | None) -> tuple[str, str] | None`, storing `{"r": role, "m": mid}` base64-JSON inside a PDF string, same shape as `encode_page_scale`. `MEASURE_KEY = "JustPagesMeasure"` is the annotation key. `measure_identity(annot_subject, annot_key_raw) -> tuple[str, str, str] | None` returning `(role, mid, label)` from EITHER the new key (label comes from Subject) or a legacy `JP1|` Subject.
- Consumes: nothing.

- [x] **Step 1: Write the failing tests**

```python
check("measure key round trip",
      main.parse_measure_key(main.encode_measure_key("m", "a1b2c3d4")),
      ("m", "a1b2c3d4"))
check("measure key junk", main.parse_measure_key("(not base64!!)"), None)
check("measure key none", main.parse_measure_key(None), None)
check("identity from the new key keeps Subject as the label",
      main.measure_identity("kitchen floor", main.encode_measure_key("m", "a1b2c3d4")),
      ("m", "a1b2c3d4", "kitchen floor"))
check("identity falls back to a legacy JP1 subject",
      main.measure_identity(main.encode_measure_subject("m", "a1b2c3d4", "wall"), None),
      ("m", "a1b2c3d4", "wall"))
check("identity of something else", main.measure_identity("Highlight", None), None)
```

- [x] **Step 2: Run the tests and watch them fail**

Hand Kev `python test_logic.py`. Expected: `AttributeError: module 'main' has no attribute 'encode_measure_key'`.

- [x] **Step 3: Implement the three functions, then switch the writers**

New measurements write the marker with `xref_set_key(annot.xref, MEASURE_KEY, encode_measure_key(...))` and put **only the human label** in `Subject`. `refresh_measurement_labels` reads through `measure_identity`, so a file from 1.0.15/1.0.16 and a file from this build both work. `encode_measure_subject` / `parse_measure_subject` stay for reading old files and are not called by any writer.

Why: the Subject is what Acrobat and Preview show in their comment list. With the marker there, every measurement reads `JP1|m|3f2a1b9c|` to anyone opening the file elsewhere — and once labels ship it would read `JP1|m|3f2a1b9c|kitchen floor`.

- [x] **Step 4: Run the tests and watch them pass** — `python test_logic.py`.

- [ ] **Step 5: Commit** — `git commit -m "refactor(takeoff): machine marker moves off Subject, which other readers show"`

---

### Task 2: Ask for a label when measuring

**Files:** Modify `main.py` (`PageView._finish_line` measure branch, `PageView._finish_area`, `MainWindow` settings, plus `_label`, `_label_metrics`, `refresh_measurement_labels` and a new `Show Names on Measurements` setting - see the ledger); Test: manual

**Interfaces:**
- Consumes: `encode_measure_key` (Task 1)
- Produces: `PdfDocument.measure_distance(page_index, p1, p2, label="")` and `PdfDocument.measure_area(page_index, points, label="")` — **note the new parameter**; `MainWindow._last_measure_label` persisted as `last_measure_label` in settings.

- [x] **Step 1: Prompt once, default to last used**

After a measurement is accepted, a single `QInputDialog.getText` asks for a label, pre-filled with the last one used. Measuring eight walls in a row is then eight Enters, not eight decisions. An empty label is allowed and groups under "Unlabelled".

- [x] **Step 2: Remember it** — store on `MainWindow`, persist in `settings.json`, apply to new documents the way the other measurement preferences already are.

- [x] **Step 3: Verify by hand** — hand Kev `python main.py`: measure three walls labelled "kitchen floor"; the dialog should pre-fill after the first. Open the file in another PDF reader and confirm the comment list shows `kitchen floor`, not `JP1|…`.

- [ ] **Step 4: Commit** — `git commit -m "feat(takeoff): label a measurement as you place it"`

---

### Task 3: Collect and group — the arithmetic

**Files:** Modify `main.py` (new `PdfDocument.takeoff_rows`, new module-level `group_takeoff`); Test `test_logic.py`

**Interfaces:**
- Consumes: `measure_identity` (Task 1); `point_distance`, `polygon_area`, `format_length`, `format_area`, `page_scale` (Increment 1)
- Produces: `PdfDocument.takeoff_rows() -> list[dict]`, each `{"page": int, "label": str, "kind": "length"|"area"|"count", "value": float, "unit": str, "xref": int, "legacy": bool}`; `group_takeoff(rows) -> list[dict]`, each `{"label": str, "kind": str, "unit": str, "total": float, "count": int, "rows": [...]}`, sorted by label then kind.

- [x] **Step 1: Write the failing tests**

```python
_rows = [
    {"page": 0, "label": "kitchen floor", "kind": "area", "value": 12.5, "unit": "ft", "xref": 1, "legacy": False},
    {"page": 0, "label": "kitchen floor", "kind": "area", "value": 7.5, "unit": "ft", "xref": 2, "legacy": False},
    {"page": 0, "label": "kitchen floor", "kind": "length", "value": 3.0, "unit": "ft", "xref": 3, "legacy": False},
    {"page": 1, "label": "", "kind": "length", "value": 2.0, "unit": "ft", "xref": 4, "legacy": True},
    {"page": 2, "label": "trim", "kind": "length", "value": 1000.0, "unit": "mm", "xref": 5, "legacy": False},
]
_g = main.group_takeoff(_rows)
check("groups by label and kind", len(_g), 4)
check("areas total", [g["total"] for g in _g if g["label"] == "kitchen floor" and g["kind"] == "area"], [20.0])
check("lengths are not added to areas",
      [g["total"] for g in _g if g["label"] == "kitchen floor" and g["kind"] == "length"], [3.0])
check("an unlabelled row groups as Unlabelled",
      [g["label"] for g in _g if g["rows"][0]["legacy"]], ["Unlabelled"])
check("a different unit never joins another group",
      sorted(set(g["unit"] for g in _g)), ["ft", "mm"])
check("group counts its rows",
      [g["count"] for g in _g if g["label"] == "kitchen floor" and g["kind"] == "area"], [2])
check("empty input", main.group_takeoff([]), [])
```

- [x] **Step 2: Run the tests and watch them fail** — `python test_logic.py`.

- [x] **Step 3: Implement `group_takeoff`, then `takeoff_rows`**

`group_takeoff` keys on `(label or "Unlabelled", kind, unit)` — unit is part of the key, so feet and millimetres can never merge however they are labelled. `takeoff_rows` walks every page, recomputes each measurement from its own geometry and that page's scale, and marks a measurement with no marker `legacy: True` so the panel can say so rather than quietly totalling it.

A measurement whose label annotation was deleted still has its shape, so it still produces a row.

- [x] **Step 4: Run the tests and watch them pass** — `python test_logic.py`.

- [ ] **Step 5: Commit** — `git commit -m "feat(takeoff): collect and group measurements into totals"`

---

### Task 4: The panel

**Files:** Modify `main.py` (new `TakeoffPanel`, `MainWindow._build_takeoff_dock`, View menu entry)

**Interfaces:**
- Consumes: `PdfDocument.takeoff_rows`, `group_takeoff` (Task 3)
- Produces: `MainWindow.takeoff_dock`, `TakeoffPanel.refresh(doc)`

- [x] **Step 1: Build the dock**

A `QDockWidget` on the right, matching the Form Fields dock. A tree: one top-level row per group showing label, kind, total and unit, with its measurements beneath; a grand total per `(kind, unit)` at the bottom. **Units are never summed across groups** — review focus 4.

- [x] **Step 2: Say what it cannot total**

When any row is `legacy`, the panel shows a line saying how many measurements predate labelling and are listed under "Unlabelled". No silent omissions.

- [x] **Step 3: Refresh on change** — rebuild on `documentChanged`, on tab switch, and when the dock is shown. Not on every scroll.

- [x] **Step 4: Verify by hand** — `python main.py`: measure several things under two labels across two pages at different scales; confirm totals group correctly and the units stay apart. Open a pre-1.0.15 drawing and confirm the Unlabelled note appears.

- [ ] **Step 5: Commit** — `git commit -m "feat(takeoff): a totals panel grouped by label"`

---

### Task 5: Release Increment 2

- [ ] **Step 1: Large-document check** (review focus 5). Open a 100+ page set with many measurements, show the panel, and confirm the window stays responsive. If it stalls, cache `takeoff_rows` per document and invalidate on `documentChanged` — do not make the panel lazy per page, which would make totals wrong.
- [ ] **Step 2:** `python test_logic.py` — all green.
- [ ] **Step 3:** Work `RELEASE-CHECKLIST.md` end to end, all nine steps.
- [ ] **Step 4: What's new copy**

```
Added: a Takeoff panel - every measurement on the drawing, grouped by what you labelled it, with totals per label. Feet and square feet are never added together.
Added: name a measurement as you place it, and the name is what other PDF readers show.
```

---

## Increment 3 — export, and the flatten warning

### Task 6: CSV export

**Files:** Modify `main.py` (new `takeoff_csv_rows`, `MainWindow.export_takeoff`); Test `test_logic.py`

**Interfaces:**
- Produces: `takeoff_csv_rows(groups) -> list[list]` — header, then a row per measurement, then a subtotal row per group, then grand totals. Pure: lists in, lists out.

- [ ] **Step 1: Write the failing tests** — header is `["Label","Kind","Value","Unit","Page"]`; a two-measurement group yields 2 detail rows plus 1 subtotal; subtotal rows carry the group's total at full precision while detail rows round to 2 dp.
- [ ] **Step 2: Run and watch them fail.**
- [ ] **Step 3: Implement**, reusing the existing `csv` writer pattern from `export_summary`. `Export Annotation Summary` is left alone: it serves a different purpose.
- [ ] **Step 4: Run and watch them pass.**
- [ ] **Step 5: Commit** — `git commit -m "feat(takeoff): export the takeoff to CSV"`

### Task 7: Warn before flattening destroys a takeoff

**Files:** Modify `main.py` (`MainWindow.save_final_copy`, `MainWindow.save_safe_copy`)

- [ ] **Step 1:** When the document has measurements, both paths warn plainly that the copy keeps the printed numbers but loses the takeoff, and offer **Export the takeoff first / Continue / Cancel**.
- [ ] **Step 2: Verify by hand** — Final Copy on a drawing with measurements offers the export; on one without, no warning appears.
- [ ] **Step 3: Commit** — `git commit -m "feat(takeoff): warn that flattening destroys the takeoff, and offer the export"`

### Task 8: Release Increment 3

- [ ] `python test_logic.py`, then `RELEASE-CHECKLIST.md` end to end.
- [ ] What's new: `Added: export the takeoff to a spreadsheet, with a subtotal for every label.` / `Added: JustPages now warns before a Final or Safe copy flattens your measurements away, and offers to export them first.`

---

## Increment 4 — panel interaction

### Task 9: Click a row to find it

**Files:** Modify `main.py` (`TakeoffPanel`, `PageView.outline_annot`)

- [ ] **Step 1:** Clicking a measurement row scrolls to its page and outlines that annotation, reusing the Find-and-Replace match outline.
- [ ] **Step 2: Verify by hand.** - [ ] **Step 3: Commit.**

### Task 10: Delete from the panel

- [ ] **Step 1:** Deleting a row deletes **both halves of the pair** through the existing undo stack, then refreshes the panel.
- [ ] **Step 2: Verify by hand**, including Ctrl+Z restoring shape, label and the panel row.
- [ ] **Step 3: Commit.**

### Task 11: Relabel from the panel

- [ ] **Step 1:** Editing a row's label rewrites the shape's `Subject`; editing a GROUP's label rewrites every measurement in it — the one that makes a mislabelled afternoon recoverable.
- [ ] **Step 2: Verify by hand**, including relabelling the "Unlabelled" group, which is how a pre-1.0.15 drawing joins a takeoff.
- [ ] **Step 3: Commit.**

### Task 12: Release Increment 4

- [ ] `python test_logic.py`, then `RELEASE-CHECKLIST.md`.
- [ ] What's new: `Added: click a row in the Takeoff panel to find that measurement, delete it, or rename it - rename a whole group at once to fix a mislabelled drawing.`

---

## Increment 5 — counts

### Task 13: Labelled issue pins become counts

**Files:** Modify `main.py` (`PdfDocument.add_issue_pin`, `takeoff_rows`, the pin dialog); Test `test_logic.py`

**Interfaces:** `add_issue_pin(page_index, point, text, label="")` — **note the new parameter**. Only pins carrying a takeoff label produce `kind: "count"` rows.

- [ ] **Step 1: Write the failing test** — `group_takeoff` over three count rows sharing a label totals 3 with unit `""`, and counts never merge with a length group of the same label.
- [ ] **Step 2: Run and watch it fail.**
- [ ] **Step 3: Implement.** The pin dialog gains a second, optional field: a takeoff label. Pins without one stay pure deficiency markers and never appear in the panel — existing drawings must not fill with junk rows.
- [ ] **Step 4: Run and watch it pass.**
- [ ] **Step 5: Verify by hand** — eleven labelled "outlet" pins total 11; an unlabelled pin does not appear.
- [ ] **Step 6: Commit** — `git commit -m "feat(takeoff): count labelled issue pins"`

### Task 14: Release Increment 5

- [ ] `python test_logic.py`, then `RELEASE-CHECKLIST.md`.
- [ ] What's new: `Added: give an issue pin a takeoff label and the panel counts them - eleven outlets, six doors - alongside your lengths and areas.`

---

## Left to the builder

- Panel column widths, tree vs table, and whether groups start expanded.
- Whether the label prompt is a dialog or an inline field in the panel.
- CSV column order beyond the header named in Task 6.
- Whether the grand total row is per kind or per kind and unit (identical unless a document mixes units, which Task 3 keeps apart anyway).

## Carried from Increment 1's review

- **#14 — delete `_fmt_len` / `_fmt_area`.** Dead code, and the last place a document-wide scale could reach a formatted number. Do it in Task 3, which is the code that would otherwise reach for them.
- **#9 — drop the unused `pages` map** from the catalog codec and its three tests, and fix the stale comment above `empty_takeoff_meta`. Do it in Task 1 while the codecs are open.
