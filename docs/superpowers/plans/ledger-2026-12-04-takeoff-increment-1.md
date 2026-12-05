# SDD ledger — plan: docs/superpowers/plans/2026-12-04-takeoff-increment-1.md

Ruling: no git worktree; work happens on `main` — a worktree inside a Nextcloud sync
root recreates the sync races removed on 2026-12-03, and `main` is this project's only
branch. Cost if wrong: a half-finished increment sits on main; recoverable, since each
task commits separately and can be reset.

Ruling: ledger lives in the repo at docs/superpowers/plans/, not the skill's git-ignored
workspace — those scripts run in the cloud container and cannot reach the device repo.
Cost if wrong: one extra tracked file in a public repo.

Ruling: Kev runs every test and makes every commit; the assistant writes code and hands
over one command at a time. His standing rules override the skill's default of running
them inline. Cost if wrong: slower loop, no loss of rigour — the RED and GREEN runs still
happen and their output is read before moving on.

Pre-flight (shared interfaces):
- Task 1 -> Task 4: encode_takeoff_meta / decode_takeoff_meta. Consistent: Task 4 consumes
  exactly the dict shape Task 1 produces, {"v","pins","pages"}.
- Task 2 -> Task 5: encode_measure_subject / parse_measure_subject. Consistent.
- Task 3 -> Task 5: point_distance / polygon_area / format_length / format_area, and Task 4's
  page_scale feeds the formatters. Consistent: format_* take (value, scale, unit) and
  page_scale returns (scale, unit) in that order.

Task 1: complete (encode_takeoff_meta / decode_takeoff_meta + empty_takeoff_meta in
main.py above _sign; base64 import added; 6 cases in test_logic.py).
RED watched: AttributeError 'module main has no attribute decode_takeoff_meta', 34
pre-existing cases passing. GREEN watched: `python test_logic.py` -> 40 cases, all passed.
Ruling: the codec functions are public (no leading underscore) because test_logic.py
reaches them as main.<name>, matching how maps_provider and license_state are already
tested. Cost if wrong: two more names in the module namespace.

Task 2: complete (encode_measure_subject / parse_measure_subject / legacy_measure_kind in
main.py above _sign; 9 cases in test_logic.py).
RED watched: AttributeError on parse_measure_subject, 40 earlier cases passing.
GREEN watched: `python test_logic.py` -> 49 cases, all passed.

Task 3: complete (point_distance / polygon_area / format_length / format_area at module
level; PdfDocument._fmt_len, _fmt_area, measure_distance and measure_area rewired to call
them; 10 cases in test_logic.py).
RED watched: AttributeError on point_distance, 49 earlier cases passing.
GREEN watched: `python test_logic.py` -> 59 cases, all passed, including every
pre-existing case - which is the real check here, since this task moved working code.
Note: the formatters reproduce the previous f-string output exactly, including the
uncalibrated fallback to true PDF inches. Not yet exercised in the running app; the first
manual measure in Task 5's verification covers it.

Task 4: complete (encode_page_scale / decode_page_scale; PdfDocument._load_takeoff_meta,
_flush_takeoff_meta, page_scale, set_calibration(page_index, ...), clear_calibration(page);
open() reads on both branches, save() flushes; the two callers updated; 6 cases).
RED watched: AttributeError on decode_page_scale, 59 earlier cases passing.
GREEN watched: `python test_logic.py` -> 65 cases, all passed.
Manual, watched by Kev in the running app: calibration survives reopen; two pages hold
different scales; pin numbering resumed at #3 after a reopen; calibration followed a page
moved to the end of the document; an untouched PDF opens normally.

Ruling: per-page calibration is stored ON THE PAGE OBJECT (key JustPagesScale), not in a
catalog map keyed by page xref as the plan said. PyMuPDF's non-incremental save path uses
garbage collection, which can renumber xrefs, so a central map could silently point at the
wrong pages - exactly the wrong-totals failure the spec exists to prevent. Keeping it on
the page makes reorder, insert, delete and renumbering all free. The catalog key now holds
only the document-level pin counter and the format version.
Cost if wrong: a page's calibration is lost if a tool strips unknown page keys; no
mis-assignment is possible, which is the failure that mattered.

Ruling: measure_distance and measure_area now read the scale from THEIR OWN page via
page_scale() rather than the document-wide self.scale. Required by per-page calibration;
self.scale survives only as the UI's "most recently calibrated" value.
Cost if wrong: none found - the two _fmt_* helpers are unused elsewhere.

Deviation: set_calibration was edited to call encode_page_scale before that function's
tests were written. The functions themselves did not exist at that point, so the covering
run was still a genuine RED, but the call site went in first and is recorded here rather
than glossed.

Task 5: complete (measure_distance/measure_area stamp a shared id into both halves via
_label(..., mkey); refresh_measurement_labels(page_index); hooks in the calibrate path and
move_resize_object; label_font_size + _label_metrics/_label_rect; measurement colour).
GREEN watched: `python test_logic.py` -> 70 cases, all passed.
Manual, watched by Kev: recalibration rewrites printed numbers and reports the count; a
moved measurement takes its number with it and updates it; undo restores both; older
unmarked measurements are left alone and nothing crashes; label size follows the sheet and
the Large setting resizes existing labels in place; measurement colour applies to line,
label and - after a follow-up - the drag previews too.

Ruling (scope): three defects found by using the feature were fixed inside this increment
rather than deferred, because each one blocks the feature being usable on a real drawing.
(a) The label was a fixed 9pt, legible on a letter page and microscopic on an ARCH D sheet.
    Now sized from the page height (792/88 = 9, so letter pages are unchanged) with a
    Small/Normal/Large/Extra Large multiplier persisted in settings.
(b) Measurement colour was hardcoded red for distance, blue for area - invisible on a
    drawing with a red wall. Now a persisted setting, defaulting to the old colours.
(c) The drag previews for calibrate, measure and area were separately hardcoded, so a
    chosen colour still left you dragging an invisible line. They follow the setting now.
Cost if wrong: increment 1 is larger than planned and carries UI the design did not
describe. Each is small, settings-backed and reversible.

Ruling (not fixed, Kev's call pending): the label can still be dragged on its own, and the
next refresh recentres it on its shape. The two coherent rules - label pinned to the shape,
or label nudgeable and left where it is put - were put to Kev; he has not chosen. Until he
does, pinned is the behaviour. Cost if wrong: on a dense drawing a number can sit over
linework with no way to move it aside permanently.

Note for Increment 2: measurements made before this version carry no marker, so they are
neither resized nor rewritten nor counted. Adopting them by proximity is possible and is
guesswork by nature; the panel's "Unlabelled" group is the honest place to surface them.

Final review: fresh reviewer (Opus) over the whole branch 9331b6e..238cd13, given the spec,
the plan, this ledger and the Review Focus list. 16 findings. Re-graded by effect:
finding 8 (label size keyed off page height, so landscape letter dropped from 9pt to
6.95pt) raised from Minor to Important - drawings are usually landscape, so it was a
regression on the exact use case.

Final: fixed #1 CRITICAL, calibrating took no undo snapshot - set_calibration and
clear_calibration now _snapshot() first, and the label-size sweep snapshots once.
Without it, Ctrl+Z after a recalibration popped an older snapshot and silently restored
the previous scale with its old labels, leaving every later measurement on that sheet
wrong with an authoritative unit printed beside it.
Final: fixed #2, Clear Calibration left printed numbers reading the old calibrated value
while the status bar claimed inches - it now refreshes and reports the count.
Final: fixed #3, a measurement whose label was deleted kept exporting a stale number
through Export Annotation Summary - the shape's own content is now corrected whether or
not its label survives; unmarked older measurements are counted and reported instead of
silently skipped. Test: `python test_logic.py` 84/84.
Final: fixed #4, Private/Safe/Final copies carried the calibration forward against the
spec - _strip_takeoff() removes the catalog key and every page key from those copies.
Final: fixed #5, meta_writable never reflected file writability, so the "session only"
warning was unreachable - now set from os.access at open.
Final: fixed #6, an unreadable payload (future version) was flattened to our defaults on
the next save - takeoff_payload_readable() guards the flush, and a document with no pins
is no longer written to at all. RED watched then GREEN, 4 cases.
Final: fixed #7, json.loads accepts NaN/Infinity and neither is <= 0, so a corrupt scale
printed "nan ft" on a drawing - math.isfinite guard. RED watched then GREEN, 4 cases.
Final: fixed #8, label size now keyed off the sheet's LONG edge, so orientation and page
rotation stop changing it. RED watched then GREEN, 7 cases.
Suite after the fix pass: 84/84 passed.

Manual after the fix pass, watched by Kev: undo restores scale and labels together; Clear
Calibration rewrites the printed numbers; Private Copy opens uncalibrated; read-only is
reported. The legacy-measurement path (#3's reporting half) could NOT be exercised - every
annotation in his test drawing carries a JP1 marker, confirmed by dumping subjects, so he
has no pre-marker document to hand. Fix is in, verification outstanding.

Final: minor (deferred): #9 the catalog codec still carries a "pages" map nothing reads,
with three tests and a stale comment describing it - misleading for increment 2.
Final: minor (deferred): #10 every save writes a /JustPages key even into documents with
no takeoff data (now partly addressed: the flush skips when pin_counter is 0).
Final: minor (deferred): #11 the pin counter never decreases, and undo does not roll it
back, so a pin dropped and undone still consumes its number - now persisted.
Final: minor (deferred): #12 Save Selected Pages drops calibration, because insert_pdf
does not copy unknown page keys. Fails safe (reads inches), release-note material.
Final: minor (deferred): #13 a dragged label is neither pinned nor nudgeable - it stays
put until some unrelated refresh snaps it back. Awaiting Kev's choice between the two.
Final: minor (deferred): #14 _fmt_len / _fmt_area are dead code and the last place a
document-wide scale could reach a formatted number; delete before increment 2 reaches for
them.
Final: minor (deferred): #15 measure_color from settings is validated for length but not
type, so a hand-edited settings.json can raise when the colour dialog opens.
Final: minor (deferred): #16 the marker is visible as the annotation Subject in other PDF
readers ("JP1|m|3f2a1b9c|"), and in increment 2 the user's own label will appear there
prefixed with it. Consider a private key for the marker and Subject for the label alone.

Declined to judge, carried forward: whether xref_set_key string values are encrypted on
save in an encrypted PDF. Bounded by the base64 design - both decoders fail closed to
"uncalibrated", never to a wrong number. One manual check settles it and belongs in the
release pass.

Follow-up batch (Kev's requests after using the feature, 2026-12-04, built before release):
1. The calibrate/measure line now PERSISTS after the drag with draggable endpoint handles,
   a live length readout in the status bar, Enter or double-click to accept and Esc to
   cancel. The length-and-unit dialog appears only after the line is accepted. Reason: the
   line used to vanish behind the dialog, so you typed a real-world dimension for a span
   you could no longer see or correct - the single easiest way to get a quietly wrong
   calibration. Applies to Measure Distance too, where a slipped endpoint is a wrong number
   nobody would catch. Switching tool, or pressing away from the handles, discards it.
2. Measurement line ends are a setting: Plain line (default), Arrows, Dots, Ticks.
   measure_line_ends() is a pure mapping, 6 cases, RED watched then GREEN.
3. "Select / Move Objects" added to the Construction menu, same action as the toolbar
   button, because moving a measurement is part of that workflow.
Suite: 90/90 passed.

Manual, watched by Kev: pending line, handles, live readout, Enter/Esc/double-click, the
Construction menu entry, and nothing stranded when switching tools mid-calibration.

Diagnostic worth remembering: end styles looked broken because the file being inspected
held measurements made BEFORE the feature existed - the same five subject ids kept
reappearing across copies. Dumping a fresh Save As confirmed new measurements carry the
chosen ends. When a measurement feature looks dead, check the annotation ids before the
code: on this product an old annotation looks exactly like a new one that did not work.

Known cosmetic point, not changed: the pending handles (white fill, coloured outline) read
as part of the measurement at first glance. Kev noticed them before realising they were
handles. Left as-is since they disappear on accept; shrink or restyle if it recurs.
