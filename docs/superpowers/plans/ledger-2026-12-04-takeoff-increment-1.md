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
