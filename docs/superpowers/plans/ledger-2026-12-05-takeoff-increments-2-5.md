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
