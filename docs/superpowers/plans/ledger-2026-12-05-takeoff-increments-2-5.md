# SDD ledger — plan: docs/superpowers/plans/2026-12-05-takeoff-increments-2-5.md

Ruling: native execution, no worktree, work on `main` — same as increment 1, and for the same
reasons (a worktree inside a Nextcloud sync root recreates the sync races removed 2026-12-03).
Cost if wrong: a half-finished increment sits on main; each task commits separately.

Ruling: Kev runs every test and makes every commit; the assistant writes code and hands over one
command at a time. Cost if wrong: slower loop, no loss of rigour.

Pre-flight (shared interfaces):
- Task 1 -> Tasks 2, 3: measure_identity / encode_measure_key. Consistent: Task 3 reads identity
  through the same function Task 1 defines, and Task 2's writers use the same key.
- Task 3 -> Tasks 4, 6, 9, 10, 11, 13: takeoff_rows / group_takeoff row and group shapes.
  Consistent: the dict keys named in Task 3's Interfaces are the ones the panel, the CSV and the
  count rows all use.
- Increment 1 -> Task 3: point_distance, polygon_area, format_length, format_area, page_scale.
  Consistent, all present and tested.

---

## Task 1 — machine marker off Subject (code done 2026-12-05, verified, awaiting commit)

Ruling: a test of mine was wrong, not the code. `identity prefers the key when both are present`
asserted an empty label where the implementation returns the legacy one. 1.0.15/1.0.16 always
wrote an EMPTY legacy label (`JP1|m|<mid>|`), so the case cannot occur in the wild; and if it
somehow did, keeping a label beats discarding one. Test corrected, code left alone.
Cost if wrong: nil - the asserted-away path cannot be reached by any file we shipped.

Finding (not in the plan's file list, would have shipped as a bug): `_rebuild_vertex_annot`
DELETES the annotation and makes a new one. `_copy_style` carries `info` across, so the old
Subject marker survived a drag - but a private key belongs to the destroyed object and does not.
Without a fix, dragging a measurement line would orphan its own label. It now reads the marker
before the delete and re-stamps it after. `move_resize_object` reads through `_measure_of` for
the same reason. Both are covered by the manual smoke test (step 3), not by test_logic.py, which
cannot touch PyMuPDF.

Ruling: `_mark_measure` is called AFTER every annotation-level write (`set_info`, `set_rect`,
`update`), never before. Those go through PyMuPDF's own annotation writer and a private key set
first can be lost when the object is rewritten. Any future writer must keep this order.

Decision (beyond the plan): `refresh_measurement_labels` MIGRATES as well as reads. When it finds
a `JP1|...` marker still in Subject it replaces it with the human label that marker carried, even
when the number itself has not changed. It is the only pass that walks every measurement, so it
is the one place an old drawing gets cleaned up. Cost if wrong: an old file is rewritten on a
pass that would previously have been a no-op - acceptable, since that rewrite is exactly what
removes the marker other readers display.

Carried minor #9 closed here: the always-empty `"pages"` map is gone from the catalog payload.
The version stays at 1 deliberately - the change is compatible both ways (1.0.16 reading a
payload with no `"pages"` falls back to `{}`), and bumping it would make 1.0.16 discard a pin
counter it can read perfectly well. Renumbering every pin in a customer's drawing is a far worse
outcome than carrying a dead key.

`encode_measure_subject` is now called by nothing in `main.py`. Kept, with a docstring saying so,
because the tests need the real legacy format rather than a hand-typed imitation of it.

Verification: 116 logic cases green, plus a five-point manual smoke test on a real file (save,
reopen, drag an end handle, read the comment list in another viewer, open a 1.0.15/1.0.16
drawing). All five passed. New fixture `takeoff-test-drawing.pdf` and its generator
`make_takeoff_test_drawing.py` are tracked, not ignored: three sheets at three different scales,
every dimension exact, so a wrong number is a bug and not a rounding artefact.

---

## Task 2 - label a measurement as you place it (code done 2026-12-05, verified)

Ruling: Cancel on the label dialog means "no name", NOT "discard the measurement". By the time
the dialog appears the user has already accepted the line, and a dialog must never be able to
destroy finished work. Escape BEFORE accepting remains the way to abandon a measurement.
Cost if wrong: someone who meant to cancel the whole thing deletes a measurement instead - one
Ctrl+Z, against the alternative of silently binning work that looked committed.

Ruling: the SHAPE is authoritative for the name as well as the geometry. `_label` copies the name
onto the value box at creation, and `refresh_measurement_labels` pushes the shape's name onto the
box on every sweep - never the reverse. Without this, a rename in Task 3 could half-apply and
leave the two halves of one measurement disagreeing about what it is. Both halves carry the name
so BOTH read "kitchen floor" in another reader's comment list, which was the point of Task 1.

Scope added mid-task, at Kev's decision (2026-12-05): names are printed ON the sheet, above the
number, behind `Construction > Show Names on Measurements` (default on, persisted as
`measure_show_names`). Asked because the plan leaves names invisible in-app until the panel in
Task 5, and a name you type but cannot see is a name nobody types. `_label_text` is the single
place that composes what a box prints, so a box drawn today and a box rewritten by the sweep can
never disagree; `_label_metrics` now sizes width from the LONGEST line, so a long name cannot
clip the number under it.

Refactor: the resweep-every-label loop moved out of `_set_measure_label_scale` into
`_resweep_labels(what)`, now shared with the names toggle. A setting that changes how labels LOOK
has to take effect at once - waiting until the next edit reads as broken - and sharing the loop
means every such setting behaves the same and lands in ONE undo step.

Note for Task 3: a measurement's name lives in the annotation `Subject` and is read through
`measure_identity`. Totals group on the shape's name. `measure_distance` and `measure_area` now
take a trailing `label=""`; inside them `label` is the human name and `value` is the number, which
is the opposite of what the old local variable called `label` meant.

Verification: 116 logic cases green (the codecs are untouched; this proves main.py still imports),
then by hand - first prompt empty, second pre-filled, Cancel leaves it unnamed, names visible on
the sheet, the toggle clears and restores names on EXISTING labels immediately, Ctrl+Z undoes the
whole sweep in one step, and the setting survives a restart. All confirmed by Kev.

---

## Task 3 - collect and group (code done 2026-12-06, verified)

Decision beyond the plan: `group_takeoff` matches names WITHOUT regard to case or surrounding
space, and reports the FIRST spelling seen. Typing "Wall" once and "wall" nine times is a typo,
not two things, and a panel showing two "wall" lines reads as a bug in the app rather than a slip
by the user. Cost if wrong: two things a user deliberately distinguished only by capitals get
merged - judged far less likely than the typo, and the pre-filled label dialog makes deliberate
case variation rarer still.

Decision beyond the plan: "Unlabelled" sorts LAST, not alphabetically. It is the absence of a
name, so it belongs under the things the estimator actually named. Implemented by sorting on
`not key[0]` first, so a measurement someone literally names "Unlabelled" still sorts under U.

Refactor: the shape-to-number arithmetic moved out of `refresh_measurement_labels` into
`PdfDocument._measure_geometry`, now used by BOTH the label printed on the sheet and the totals
in the panel. It was duplicated. Two copies of the arithmetic that produces a takeoff number is
precisely how a panel ends up quietly disagreeing with the drawing it describes.

Ruling: `takeoff_rows` recomputes every measurement from its own geometry and its own page's
scale, and never reads the printed text back. The number on the sheet is a rendering; a total has
to come from the thing being measured. An uncalibrated page falls back to true PDF inches exactly
as `format_length`/`format_area` do, and `page_scale` already reports the unit as "in", so those
rows can never merge with a calibrated page's feet.

Ruling: a pre-marker measurement (drawn before 1.0.15) is included with `legacy: True` and
recomputed at the page's CURRENT scale, which may not be the scale it was drawn at. Including it
flagged beats both alternatives: dropping it hides work, and totalling it silently produces a
number nobody can justify.

REQUIREMENT CARRIED TO TASK 4: a row's `unit` is the LINEAR unit ("ft") for areas as well as
lengths - `kind` is what says it is an area. The panel and the CSV must render the squared unit
themselves. Verified output reads "384.130 ft" at row level; it must reach the user as "ft\u00b2".

Verification: 127 logic cases green, then `takeoff_rows` driven headless over a real measured
file (`check_takeoff.py`, untracked - test_logic.py cannot reach this code because it needs an
actual PDF). On a sheet whose true geometry is known exactly: 24'-0" wall read 24.012, the
25'-0" diagonal read 25.025, the 384 sq ft building read 384.130. All inherit a calibration drawn
0.28% long by hand; the area being right to 0.03% confirms the scale is squared correctly, which
is the easiest part to get wrong. Unlabelled sorted last. NOT yet exercised on a real file:
several rows summing into one group - every measurement in the test file was given a different
name. The arithmetic is covered by the unit tests.

---

## Task 4 - the totals panel (code done 2026-12-06, verified)

Carried requirement from Task 3 discharged: `_takeoff_unit(kind, unit)` adds the squared sign in
the ONE place a number is shown to a person. A row carries the linear unit even for an area, so
without this the panel reads "384.13 ft" against a floor area - not a cosmetic slip on a quote.

Decision beyond the plan: the panel warns when a page holding measurements is NOT calibrated.
Those rows are true PAPER inches, and "12.50 in" sitting in a list of totals looks exactly like a
real measurement. The plan only asked for the legacy note; this is the same class of problem and
the same answer - say what the number is rather than let it be misread.

Ruling: the panel rebuilds ONLY while it is visible, plus on `documentChanged` and on tab change.
Walking every annotation on every page is not free, and the panel must not cost anything to users
who never open it. It catches up when shown, which was verified by hiding it, measuring, and
reopening.

Ruling: the totals block is `Qt.PlainText` and the tree holds plain strings. The unit comes from
whatever the user typed at calibration, and a QLabel defaults to rich text - a unit containing
markup must not be able to render. Low stakes here (the typist is the reader), but a habit worth
keeping where any stored string reaches a label.

Grand totals are summed per (kind, unit) and never across units - review focus 4. A drawing
calibrated in feet on the plan and millimetres on the detail must never produce one figure
spanning both.

Shortcut F9, beside the other dock toggles (F4 Pages, F6 Form Fields, F7 Properties,
F8 Bookmarks). Uses the dock's own `toggleViewAction`, as the existing comment in `_build_menubar`
insists - hand-rolling it with `triggered -> setVisible` binds the no-argument overload.

Verification by hand, all confirmed by Kev: totals grouped and the units kept apart; adding a
measurement with the panel open updated it immediately and Ctrl+Z took it back down; hiding the
panel, measuring, and reopening showed current figures rather than stale ones; an uncalibrated
page produced the paper-inches warning; a pre-1.0.15 drawing produced the "predate labelling"
note.

---

## Task 5 - release Increment 2 (1.0.17.0 submitted 2026-12-07)

Step 1, the large-document check, needed a document that did not exist, so one was generated:
`make_takeoff_stress.py` builds a 120-page, 600-measurement set using main.py's OWN encoder
functions lifted out by AST, so the fixture cannot drift from the format the app writes. Every
tenth page is uncalibrated and the rest alternate feet and millimetres, so the panel has to keep
three kinds of thing apart at once. The panel handled it without stalling; no caching or
debouncing was needed, so none was added. The generator is tracked, the 0.4 MB PDF is not.

Found during the release, NOT in the app: the Partner Center Certification notes still described
the licence model that died on 2026-11-05 ("free to read one document at a time"), contradicting
the live Additional licence terms for a month. The field is product-level and carries over
silently; nothing in the submission flow shows it. Fixed, and RELEASE-CHECKLIST.md step 5 now
says to read the whole field rather than assume it is current. This is the second time a listing
field has quietly gone stale, after the feature-15 mishap - the checklist's read-everything-back
rule earns its place again.

Deviation from the plan worth recording: Tasks 2, 3 and 4 were committed as ONE commit, not
three. The three commit commands were handed over but never run, and by the time that was noticed
the changes were interleaved in main.py. Splitting them back apart would have been patch surgery
with a real chance of producing a commit that does not run. The ledger records them separately,
which is what the separate commits were for.

Increment 2 is complete. Increment 3 (CSV export and the flatten warning) starts from a hard
constraint discovered here: product features are at 20, Partner Center's maximum, so anything
new must retire an existing one.

---

## Task 6 - CSV export (code done 2026-12-08, verified)

Ruling, OVERRIDING the plan, decided by Kev: numbers go out at FULL precision, not rounded to
2 dp with full-precision subtotals as the plan specified. That combination produces a file whose
column visibly does not add up to its own subtotal, and a builder who adds a column and gets a
different answer stops trusting the file - on a takeoff, that trust is the product. A CSV is data,
not a printed report: the spreadsheet does the rounding, and rounding at export throws away
precision the reader cannot get back. Each subtotal is accumulated from the very values printed
above it, in that order, so SUM() equals it to the last digit.

Deviation: a sixth column, `Row` (measurement / measurement-legacy / subtotal / total). The plan's
five columns gave no way to tell a subtotal from a measurement - Label, Kind, Value and Unit are
all filled in on both. A separate column keeps every other column cleanly typed and makes the file
filterable and SUMIF-able.

Deviation: a pre-labelling measurement is marked `measurement-legacy`. It was recomputed at the
page's current scale, which may not be the scale it was drawn at. The panel says so on screen;
dropping it on export would put an unmarked, possibly-wrong number into the file a quote is built
from.

Correction to my own work: the ft-vs-ft2 rule was duplicated. `MainWindow._takeoff_unit` held it
for the panel, and the CSV first shipped writing "384.13 ft" against a floor area - the exact
misreading that helper exists to prevent. Both now call one module-level `display_unit(kind, unit)`.
Getting it right in one place and wrong in the other is worse than getting it wrong in both,
because nobody notices.

The file is written UTF-8 **with BOM**, unlike Export Annotation Summary. Excel misreads a
BOM-less UTF-8 CSV and mangles a unit like m2. This file exists to be opened in Excel.

The export is on `Construction > Export Takeoff (CSV)...` AND as a button in the Takeoff panel.
The panel is where someone is looking at the numbers; a menu-only export is the kind of thing
people never find.

Error of mine, caught before it could mislead: the test I wrote asserted All lengths (ft) =
26.19047619047619 when the three rows sum to 50.19047619047619. The test was wrong, not the code.
Corrected before implementing, so the implementation was never bent to fit a bad expectation.

Verification: 140 logic cases green, then the real path - exported from the app and the FILE BYTES
read back rather than a screenshot trusted. First read showed area rows still saying "ft": the app
had been launched before the change and still held the old code in memory. After a restart,
"ft\u00b2" round-trips through the BOM'd file with no mojibake and lengths are untouched. That
read is the only reason the stale-process export did not pass as correct.

NOT exercised on a real file: several measurements sharing one name, so the subtotal-equals-its-rows
property has only been proven by unit test and by inspection, not from the app. Every measurement
in the test drawing was given a different name.

---

## Task 7 - warn before a copy destroys the takeoff (code done 2026-12-08, verified)

The plan named two save paths. There are THREE, and the one it missed is the worst:

- **Final Copy** (`save_flattened`) and **Safe Copy** (`create_safe_copy`) bake annotations into
  the page. The numbers stay printed; the measurements stop existing.
- **Private Copy** (`save_private`) keeps every measurement fully editable but strips each page's
  scale along with the other private data - deliberately, so a recipient is not told what scale
  the drawing was made at. The consequence nobody would predict: opened in JustPages, that copy
  reads its measurements in PAPER INCHES. They look fine. They are silently wrong.

One helper, `_confirm_takeoff_loss(doc, what)`, with `what` of "flatten" or "scale", because the
two losses need different words. It asks NOTHING when the document holds no measurements - a
warning that fires when there is nothing to lose is how people learn to click through warnings.

Ruling: choosing "Export the takeoff first" and then cancelling the CSV dialog ABANDONS the save
too. `export_takeoff` now returns a bool for this. Losing the takeoff while believing you had
just saved it is the worst outcome available here, and it is the one a careless implementation
produces by default.

Why this task exists at all: nothing on the page changes. The copy looks identical. That is
precisely why the loss would go unnoticed until someone needed to rebuild a quote from it.

Verification by hand, all four confirmed by Kev: the warning names the count and Cancel writes
nothing; "Export the takeoff first" then cancelling the CSV dialog abandons the save, and
actually saving the CSV goes on to ask where to put the PDF; Private Copy shows the
paper-inches wording instead; and a drawing with no measurements gets no warning at all.
