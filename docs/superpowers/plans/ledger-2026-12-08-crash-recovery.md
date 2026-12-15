# SDD ledger — plan: docs/superpowers/plans/2026-12-08-crash-recovery.md

Ruling: native execution, work on `main`, no worktree — same as the takeoff increments, and for
the same reason (a worktree inside a Nextcloud sync root recreates the sync races removed
2026-12-03). Kev runs every test and makes every commit.

Ruling (carried from the takeoff work, 2026-12-08): per-task commits are NOT handed over any
more. Three increments running, they queued up and were squashed at the end anyway. One commit
per increment, or per natural stopping point. The ledger carries the per-task detail.

---

## Task 1 — the pure decisions (done 2026-12-15, shipped inert in 1.0.19.0)

Landed early and out of order: the 1.0.19.0 licence-checkbox fix needed a green test suite, and
these tests were already sitting in `test_logic.py` from 2026-12-08. The functions write
nothing and nothing calls them, so shipping them inert costs nothing and leaves the suite
honest. Recovery's BEHAVIOUR still ships alone, which is what that rule is about.

Three cases beyond what the plan listed, each from asking what a bad day looks like:
- **A future format version is declined, not guessed.** A recovery is read at the exact moment
  someone is counting on it; handing them a half-understood one is worse than admitting we
  cannot read it.
- **A clock that went backwards** clamps to zero rather than reporting a negative age. Machines
  do this - a dead BIOS battery, a timezone change - and "your work is from the future" would
  make the whole dialog look untrustworthy.
- **An unknown time** reads "time unknown", because the JSON may be missing entirely if the
  crash landed between the two writes.

Decision: the metadata is plain readable JSON, not base64. The takeoff payload is base64 because
it lives inside a customer's PDF and must survive every PDF string-escaping rule. This one is our
own file in our own folder, and someone poking at %APPDATA% wondering what JustPages left there
deserves to be able to read the answer.

## Task 2 — a document copies itself (done 2026-12-15, verified)

`self.encrypted` is recorded INSIDE the existing `if self.doc.needs_pass:` branch, before
`authenticate()`. After authentication succeeds `needs_pass` reads False and the fact is gone -
there is no other moment to catch it.

`recoverable()` is the single gate, and `recovery_snapshot()` is the only producer of bytes, so
there is exactly one place a protected document can leak from. `drop_recovery()` deletes only the
two names derived from its own id and never enumerates the folder: another document, in another
window, may still be dirty and relying on its own copy.

`recovery_snapshot(measures=None)` takes the measurement count as an ARGUMENT rather than
calling `takeoff_rows()`. That walk costs ~0.16 s on a 120-page set, and a recovery write must
not do work on behalf of a dialog that may never be shown.

Verified by hand (`check_recovery.py`, untracked - it builds its own AES-256 PDF and cleans up):
a normal document's copy holds the SAME 5 measurements as the original; metadata round-trips;
`drop_recovery` removed its own two files and left a decoy file untouched; and a protected
document reported `encrypted`, `recoverable False`, `snapshot None`, with nothing written. The
folder ended empty.

NOT yet exercised: the atomic `.tmp` + `os.replace` write, the timer, the idle gate and the
worker thread. All Task 3.

## Task 3 — the timer, the idle gate, the worker (done 2026-12-15)

Deviation: no Qt signal for write failures. The worker calls a plain `set.discard`, which
touches no Qt object and is atomic under the GIL - fewer moving parts in code whose entire job
is writing files safely. Failures need no signal anyway: a failed write leaves no file, and
nothing claims a recovery exists until the chooser scans the folder.

`QApplication.mouseButtons()` is the broad idle test and catches every drag there is, including
ones added later that nobody would remember to list. The explicit flags (`_pending`,
`_pending_drag`, `_area_pts`, `_rubber`) cover gestures that persist with the button UP.

`recovery_written` is stamped when the SNAPSHOT is taken, not when the write lands, so a slow
disk cannot turn into a tick-by-tick retry loop.

Note for testing, not obvious: the FIRST copy appears within 30 s of a document becoming dirty,
not three minutes, because `recovery_written` starts at zero and the first tick finds it already
overdue. Only later copies wait out the interval.

Verified: copies appear with matching .pdf/.json names and no .tmp leftovers.
**NOT verified, carried forward:** that a held drag defers the write, and that a read-only
recovery folder leaves the app working normally (Review Focus 5). Both must be done before this
ships.

## Task 4 — each document clears up after itself (done 2026-12-15, verified)

`drop_recovery()` is called from exactly three places: `PdfDocument.save()` after `dirty = False`
(so only on SUCCESS - every failure path above it raises, the document stays dirty, and its copy
stays, because at that moment it may be the only place those changes exist); `close_tab`; and
`closeEvent`, per document. **Nothing sweeps the folder.**

Verified by hand: two windows each holding a dirty document produced four files; closing one
window removed exactly that window's two and left the other's alone (Review Focus 3); saving
retired the saved document's copy.

### A hole found by reading, closed the same day

During testing an orphan pair survived a session with no windows open. The clean reproduction -
one document, dirty, copy written, window closed with the X - came back EMPTY, so the cause of
that particular orphan was never established and is NOT claimed to be fixed.

But reading the two pieces of code together shows a real hole regardless: `drop_recovery()`
deletes two files BY NAME, and if the worker has not written them yet it deletes nothing and
returns happily - after which the worker lands them. The result is a recovery copy for a
document that is already closed and clean, which the next launch would offer back, and which
breaks the rule the whole crash detector rests on (a clean exit leaves the folder empty).

Closed with `_recovery_abandoned`: `drop_recovery` records the id BEFORE deleting, and the
writer checks it both before landing its files and again after, removing them if it was dropped
mid-landing. Ids are random and never reused, so a stale entry is harmless; the set is trimmed
only to stop a very long session growing it without bound.

This is a defensive fix for a hole proven by inspection, not a root-cause fix for the observed
orphan. Said plainly here so nobody later reads it as the latter.
