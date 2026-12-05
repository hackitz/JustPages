# Takeoff Totals — design

**Date:** 2026-12-04
**Product:** JustPages for Windows
**Status:** design, not yet approved

## Intent and why

Kev runs a renovation company and uses JustPages on his own drawings. Today the
Construction menu can calibrate a scale, measure a distance and measure an area, and
each measurement is drawn on the page with a label. What it cannot do is add anything
up. Every total is currently re-derived by hand from labels on the sheet.

This feature turns the measurements already on a drawing into a takeoff: a running list,
grouped by what the measurement is *of*, with subtotals, visible in a panel and
exportable.

This is being built because the developer is the user. It is not a feature aimed at
winning Store sales; it is aimed at the next job.

## Goals

- Totals for every measurement on a document, grouped by a user-supplied label.
- Visible in a dockable panel, updating as measurements are added or removed.
- Exportable to CSV, with the same numbers the panel shows.
- Survives closing and reopening the document.
- Works on drawings already marked up, without re-measuring (minus labels, which
  older measurements do not have).
- Counts as well as lengths and areas — "11 outlets" is takeoff too.

## Non-goals

- Pricing, rates, assemblies or anything resembling an estimating package.
- Takeoff across several documents at once. One document, one takeoff.
- Reading printed dimension text off the drawing (OCR of dimensions).
- Snapping to vector geometry in the PDF. Measurements stay click-and-drag.
- Changing how measuring itself works. The existing tools behave as they do today.

## Anti-goals

Things that would make this a failure even if it worked:

- **A sidecar file.** A takeoff that lives in a JSON file beside the PDF breaks the
  moment the drawing is emailed to someone. Everything lives in the document.
- **Two sources of truth.** If a stored number can disagree with the geometry it came
  from, the feature is worse than no feature — a wrong total is more expensive than
  an absent one.
- **Breaking existing documents.** Drawings marked up with earlier versions must still
  open, measure and total correctly.

## Constraints

- Single-file app: `main.py`, ~8,900 lines, edited by symbol name.
- Python 3.12, PySide6 6.11.1, PyMuPDF 1.28.0, all pinned in `requirements.txt`.
- AGPL-3.0: any new dependency must be AGPL-compatible. Prefer none.
- Solo developer, evenings. The work has to land in shippable increments.
- Every release runs `RELEASE-CHECKLIST.md`, including publishing matching source.

## Approaches considered

**A — Recompute from annotation geometry.** Measurements are real `Line` and `Polygon`
annotations; their endpoints and vertices are already stored losslessly in the PDF. With
the calibration scale saved into the document, every length and area can be recomputed
on demand at full precision. Nothing new to store. Works on drawings marked up months
ago.

**B — Store computed values as custom metadata on each annotation.** Explicit and simple
to read back, and it extends naturally to non-geometric items like counts. But it
duplicates truth: move a polygon and the stored number is stale unless it is recomputed
anyway, which is approach A with extra steps and a new failure mode.

**C — Sidecar JSON beside the PDF.** Easiest to write, and wrong for this app. It breaks
self-containment, which is the thing JustPages sells.

**Chosen: A, with one borrowing from B.** Geometry is the source of truth for lengths and
areas and is always recomputed. Items that have no geometry to derive from — counts, and
any future manual entry — are stored explicitly, because for those there is no geometry
to disagree with. C is rejected outright.

## Decisions

### Calibration must persist, per page — this is a prerequisite, not a nice-to-have

Today `PdfDocument.scale` and `.unit` are instance attributes set by `set_calibration()`
and lost when the document closes. A takeoff spanning two sittings is impossible without
fixing this, so it is part of this feature.

Calibration is stored **per page, not per document.** A renovation set routinely mixes a
1/4"=1' plan with a 1"=1' detail, and approach A recomputes from the stored scale — so a
single document-wide scale would silently produce wrong totals on every sheet drawn at a
different scale. That is the exact failure this design exists to prevent. Kev was unsure
whether his own sets mix scales; per page is the safe default, because the schema cost is
small now and a format migration is not: this key ships inside customer documents.

It is written into the PDF catalog under a private key (working name `/JustPages`),
holding per-page scale and unit, **and the Issue Pin counter** — which today is an
instance attribute reset to 0 on open, so reopening a drawing restarts numbering at #1 and
duplicates existing pins. Persisting it here means one format change, not two.

Not document metadata: "Remove Private Information" and "Private Copy" strip metadata, so
calibration stored there would be silently destroyed by sanitising a drawing. A catalog
key is outside what those tools touch.

### A measurement is a linked pair, and the pair stays consistent

`measure_distance` and `measure_area` each create **two** annotations: the Line or Polygon
carrying the geometry, and a FreeText label carrying the formatted number. Nothing updates
either today, so moving a shape or recalibrating a sheet leaves the drawing showing one
number while the panel totals another.

**The printed label is rewritten whenever its value changes.** The two annotations are
linked, and they move, update and delete together. This requires hooks in the object-move
path, the recalibrate path, and panel deletion. It is more work than leaving labels stale,
and it is the right call: a drawing that disagrees with the panel reads as a bug to anyone
looking at the sheet, including the person who drew it.

### Flattening destroys a takeoff, and says so

`create_safe_copy` and `save_flattened` both bake annotations into page content, which
removes the measurement geometry outright — the takeoff is unrecoverable from that copy,
not merely uncalibrated.

When a document has measurements, both paths warn plainly that the copy keeps the printed
numbers but loses the takeoff, and offer to export the CSV first. The sanitised copy does
**not** carry the calibration forward: a "remove private information" copy should not
quietly retain information about the drawing.

### Labels

A measurement is prompted for a label when created, defaulting to the last label used, so
measuring eight walls takes one decision rather than eight. The label is stored in the
annotation's `Subject` field (`info["subject"]`), standard PDF that survives other readers.

Measurements made before this feature have no label. They group under "Unlabelled" and can
be relabelled from the panel.

### Telling a measurement from an ordinary line (builder's call, recorded)

The Line/Arrow tool and the ink-to-shape conversion also produce Line and Polygon
annotations, so geometry alone cannot identify a measurement. New measurements are marked
in `Subject` with a namespaced prefix. Legacy annotations are identified by their content
prefix (`"Distance: "` / `"Area: "`), which is best-effort: an annotation whose content was
edited in another reader may be missed or miscounted. The panel does not silently guess —
anything it counts can be seen and relabelled.

### Grouping and units

Totals group by `(label, kind)` where kind is length, area or count. Feet and square feet
are never summed. An uncalibrated page falls back to true PDF inches and the panel says so
rather than showing a number that looks authoritative. Values display rounded; subtotals
are computed at full precision.

### Counts

Issue Pins become the count mechanism, but **only pins given a takeoff label count.** Pins
exist today to flag deficiencies; counting all of them would fill the panel with junk on
every existing drawing.

### Free, not licensed

The takeoff panel and its export are free. The licence continues to buy tabs and nothing
else, which keeps the Store terms accurate as written — they currently say tabs are "the
only thing it unlocks" — and keeps licence plumbing out of this work entirely.

### Read-only and encrypted documents (builder's call, recorded)

Writing calibration into the catalog makes calibrating an unsaved edit, where today it
costs nothing. Where the document cannot be written, calibration stays session-only and
the panel says so, rather than failing the measurement.

### The panel

A dockable panel on the right, consistent with the existing Form Fields dock:

- Rows grouped by label, each showing kind, value and unit, with a subtotal per group.
- A grand total per kind at the bottom.
- Clicking a row scrolls to and outlines that annotation.
- Deleting a row deletes both annotations of the pair, through the existing undo stack.
- Relabelling a row edits the annotation's Subject.

### Export

CSV, with the same numbers the panel shows: label, kind, value, unit, page, plus subtotal
rows. `Export Annotation Summary` stays as it is; it serves a different purpose.

### Testing

Grouping, subtotalling and unit handling go in `test_logic.py` as pure functions over
plain dicts — no Qt, no PDF — matching how `parse_page_range` and `license_state` are
already tested. The geometry maths (shoelace area, point distance) is factored out of
`measure_area` / `measure_distance` so it can be tested directly.

## Increments

**1. Per-page calibration, the linked pair, and label rewriting.** Save and restore scale,
unit and the pin counter in the PDF; link each measurement to its label; rewrite labels on
recalibrate and on move. Shippable alone: it fixes two real bugs today — a calibrated
drawing silently loses its scale on reopen, and pin numbering restarts at #1.

**2. Labels and the panel, read-only.** Prompt for a label on measure; panel lists and
totals by label. The smallest version that is useful on a job.

**3. CSV export, and the flatten warning.** The warning offers the export, so they ship
together.

**4. Panel interaction.** Click to locate, delete the pair, relabel.

**5. Counts via labelled Issue Pins.**

Each increment is a release on its own, through the normal checklist.

## Left to the builder

- Exact panel layout and column widths.
- Whether the label prompt is a dialog or an inline field in the panel.
- Naming of the catalog key and the CSV column headers.
- Whether the grand total row is per kind or per kind and unit (they are the same unless
  a document somehow mixes units, which it cannot today).
