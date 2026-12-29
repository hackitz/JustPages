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

## Task 5 — the chooser (done 2026-12-15, verified by hand)

`sort_recoveries` / `scan_recoveries` / `RecoveryDialog` / `_open_recovered` /
`_discard_recoveries` / `_save_recovered`, plus the startup call from `main()` through
`QTimer.singleShot(0, ...)` so the chooser is a message about work that survived, not a gate in
front of the app. It runs in the primary instance only; a second launch hands its files over and
exits, so it must never also offer what the first one is already showing.

### Three deliberate departures from the plan

**The never-saved row is not locked checked.** The plan said it "cannot be unchecked by
accident". Unticking a row deletes nothing - the files stay and are offered again next launch -
so the accident has no cost. The irreversible action is Discard, so the protection went there:
Cancel is the default button, and a copy that exists nowhere else is called out in the text.

**The row shows pages, not measurements.** `_recovery_tick` calls `recovery_snapshot()` with no
count, deliberately: walking every annotation on every page during a recovery write is exactly
what that method's docstring forbids. So "12 measurements" would never once have appeared. The
page count is recorded with every copy and is always right. `measures` still renders when a
caller supplies it.

**Discard acts on what is ticked**, and both it and Open selected disable when nothing is - a
button that visibly does nothing reads as a broken dialog.

### Four holes found by reading it back, before it was ever run

1. **A recovery copy must not be opened by its path.** MuPDF keeps a handle on a file it opened
   and Windows refuses to replace or delete an open file - `save()` already carries that exact
   comment for its own replace path. Opening by path would have silently stopped the copy being
   refreshed while the recovered document was edited, and stopped `drop_recovery` clearing it on
   save, so the next launch would offer back work already sitting in the reader's file.
   `open_recovered` reads the bytes and opens from the stream.

2. **Save-then-cancel must not close the document.** In `close_tab` and `closeEvent`, choosing
   Save and then cancelling the file dialog closed anyway and dropped the recovery copy. Already
   true for converted images before recovery existed; with recovery it would destroy the only
   copy of the work. Both now refuse to close while the document is still dirty.

3. **A recovered document must keep its name and its origin.** Caught from evidence: after
   recovery the refreshed copy's JSON shrank 164 -> 139 bytes, because `open_recovered` clears
   `path` and `source_path`, so the title fell back to "Untitled" and the path to null. A second
   crash would then have offered an unnamed document claiming to be the only copy of itself while
   the original sat on disk. `recovered_title` carries the name, and `recovery_snapshot` reports
   `self.path or self.recovered_from` as the path, so the chain survives any number of
   generations. Verified by hand across two crashes.

4. **Paths display normalised.** Qt returns forward slashes; harmless everywhere else, but this
   is the one dialog that has to look like it knows the reader's own machine.

### An orphan hunt that came back empty - again

Three pairs appeared where two were expected. Hypothesis: `closeEvent` never removes the tabs and
nothing sets `WA_DeleteOnClose`, so a closed window would still hold dirty documents and still be
ticking, minting a fresh id each time because `drop_recovery` cleared the old one.

**Tested and disproven.** One document, dirty, copy written, its window closed with Discard: the
pair vanished and nothing new appeared over the following minute. Qt destroys the window and the
timer with it. The three pairs were simply three open documents - one opened by mistake and
closed after the listing was taken. Recorded because the hypothesis is a plausible one that will
occur to the next reader too, and it is wrong.

### Verified by hand, 2026-12-15

Killed with `Stop-Process -Name python -Force` while two documents were dirty, one of them a
converted screenshot that was never saved. Both listed with sensible ages, page counts and the
right origin lines; the heading did not claim a crash. Not now kept both files and the second
launch said the same thing. Recovering brought back exactly what had been added. Cancel on the
first-save prompt left the document open and unsaved. Save as a new file offered
`<name> (recovered).pdf` and retired that document's copy while the other's survived. Discard
removed only the ticked entry. Replace the original wrote back and cleared the pair.

Testing note: `recovery_interval_s` in settings.json is read by `_recovery_interval()` already
(Task 6 only adds the UI), so setting it to 5 makes every 30 s tick write and turns a 3.5 minute
wait into a 40 second one. A backup is at settings.json.bak.

## Task 6 — the notices and the off switch (done 2026-12-16, verified by hand)

Both notices hang off `_on_doc_changed`, so they fire on the first CHANGE, never on opening: a
reader who only reads is never interrupted, because nothing is being copied for them. `dirty` is
set by the mutation before `documentChanged` is emitted, which is what makes that hook work.

**"What this does", once.** Says a copy is kept while there are unsaved changes, that the
reader's own file is never touched, and that the copy goes as soon as they save or close. It
carries the interval choice, because this is the one moment the reader learns the feature exists,
which makes it the one moment "how much could I lose?" is a live question for them. Buried in a
menu it would never be asked.

**"Why this is NOT running", once, separately.** For a password-protected document, on its first
change. Silence there would read as cover.

**The off switch** is `File > Keep a recovery copy while editing`, default on, and turning it off
deletes what is already on disk across every window - leaving copies behind after the reader has
said they do not want them is the opposite of what they asked for, and the next launch would
offer them back.

`_recovery_enabled` is a module global rather than a per-window flag, because `recoverable()`
lives on the document, which has no window to ask, and because every window must agree the moment
it changes.

### Two things found in the reader's hands, not in the code

**Radio buttons were unreadable.** "It's a circle that just moves to the opposite of what I
click" - the selected dot does not read in a dark theme, and `1½` did not render. Replaced with a
dropdown that spells the choice out in words. Worth remembering for any future choice dialog in
this app.

**A once-per-run guard was needed on top of the setting.** `_on_doc_changed` fires on EVERY edit,
so a notice left unticked would have returned after every single change. `_recovery_notice_shown`
and `_protected_notice_shown` are module-level, so the notice appears at most once per run even
when the reader does not dismiss it for good.

### Verified by hand, 2026-12-16

First change to a document brought the notice up with the dropdown; a second change did not bring
it back. Unticking `Keep a recovery copy while editing` emptied the folder. Opening a
password-protected PDF and changing it gave the second notice once, and with three documents open
the folder held copies for the two unprotected ones and nothing for the protected one.

## The two Task 3 checks, finally run (2026-12-16) — Review Focus 5 CLEARED

Both had been carried forward unverified since 2026-12-15 and were the last thing standing
between recovery and a release.

**A held gesture defers the write.** Tested through `_area_pts` rather than a held mouse button:
a part-placed area polygon keeps `_mid_gesture()` true with the button UP, which leaves the
tester's hands free to run commands while the app sits in exactly the state that must defer. One
dirty document, copy at 5:21:18, two corners of an area measurement placed and left hanging for
two and a half minutes with the interval at 90 s: timestamp unchanged. Finishing the measurement
and waiting 40 s produced 5:30:48. So it defers, it does not block - which is the part worth
proving, since a gate that never reopened would be worse than no gate.

**A recovery folder that cannot be written leaves the app working.** `icacls /deny (W)` on the
folder alone. It turned out to deny LISTING as well as writing, which makes the test harder than
planned: `scan_recoveries` could not even enumerate the folder at startup. It returned empty
rather than raising, every write failed silently, and the reader marked up, measured, saved and
undid with no dialog, no stall and no trace in the console. Permission restored afterwards with
`icacls /remove:d`.

Noted in passing, NOT recovery's doing: launching after a killed process prints
`QLocalSocket::waitForDisconnected() is not allowed in UnconnectedState` from the single-instance
check. Harmless, pre-existing, worth tidying on its own.

## Task 7 Step 1 — what a snapshot costs, measured (2026-12-16)

The write is on a worker, but the document must be turned into bytes on the thread that owns it,
because PyMuPDF is not thread-safe. That is the only part a reader can feel.

| file | pages | size | tobytes median | worst |
|---|---|---|---|---|
| takeoff-stress.pdf | 120 | 0.4 MB | 24.2 ms | 35.2 ms |
| takeoff-test-drawing.pdf | 3 | 0.0 MB | 2.7 ms | 2.9 ms |
| _snapshot_big.pdf (built for this) | 6 | 64.2 MB | 147.3 ms | 148.2 ms |

The stress file is page-heavy but byte-light, so it measures per-page work. The 64 MB file was
built out of random pixels - random data does not compress, so the megabytes are real - to stand
in for a scanned drawing set, which is the shape that actually costs. Roughly 2.3 ms per MB, so a
128 MB set would be about 300 ms.

**Decision: no size threshold.** The plan allowed for skipping documents over some size and
saying so in the UI. The idle gate already does what that threshold was for: a snapshot only runs
with the mouse up and no gesture pending, so the cost lands in a pause between actions, once per
interval - not mid-stroke. 147 ms in a pause every 90 seconds is not felt, and telling someone
with a big scanned set that they are not protected is a worse trade than a pause they will not
notice.

**Known gap, recorded rather than built for:** a document too big to serialise at all raises
inside `recovery_snapshot()`, the tick swallows it and carries on - correct for keeping the app
up, but the reader is not told their document is uncovered. Nobody has hit this; building UI for
it now would be speculative. Written down so a future report lands on a baseline instead of a
guess.
