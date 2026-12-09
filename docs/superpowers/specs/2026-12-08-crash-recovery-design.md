# Crash recovery — design

**Status:** awaiting Kev's approval (builder read-back done, findings folded in)
**Date:** 2026-12-08
**Decided with:** Kev, in the app chat, 2026-12-08

---

## Intent, and why

If JustPages dies — crash, power cut, Windows deciding to reboot — the user loses every
change since their last Ctrl+S. There is no autosave and no recovery of any kind today.

This did not matter much before. Highlighting a few things and saving is a short loop, and
the cost of losing it is a minute. **Measuring changed that.** A takeoff is the first job in
this app where someone spends an hour before it occurs to them to save, and they are standing
on a site while they do it, not thinking about file hygiene.

Kev raised it directly: "what about the save tempo while working and it crashes?"

Worth stating plainly, because it bounds the whole problem: **once a drawing has been saved
even once, the entire takeoff lives inside the PDF** — scale, markers, names, the lot. The
exposure is only ever unsaved work.

## Goals

1. After a crash, the user can get back every open document as it was, within about three
   minutes of its last state.
2. The user decides what comes back. Nothing is restored behind their back.
3. Documents that have **never been saved at all** — a scan or a Word file opened and
   converted, where `path is None` — are recoverable too. These are the only case where a
   crash destroys the work outright rather than merely rewinding it.
4. It costs nothing noticeable while working. No hitch mid-drag, on any size of drawing.

## Non-goals

- Restoring undo history. It lives in memory and is not worth serialising. Recovery returns
  the document as it was; the user cannot undo past that point. This must be said in the UI.
- Continuous or keystroke-level autosave. Three minutes of loss is acceptable; chasing zero
  is a different and much more invasive feature.
- Syncing or versioning. This is a crash net, not a history.
- Recovering window geometry, tab order or scroll position. Nice, not the point.

## Anti-goals — things that would make this a failure even if it worked

- **Writing to the user's original file.** Autosaving over a client's drawing would be a
  worse bug than the one this fixes. `_protect_original` exists precisely because Kev cares
  about this. Recovery writes only to `%APPDATA%\JustPages\recovery\`.
- **Silently restoring.** Kev chose a chooser over automatic restore specifically so the app
  cannot reopen a drawing he had deliberately walked away from.
- **Making the user believe they have saved when they have not.** The title bar's unsaved
  marker, the close prompt and the dirty flag all behave exactly as they do now. A recovery
  write is not a save and must never read as one.
- **Destroying a recovery on a misclick.** Declining the chooser keeps the files for next
  launch. Only an explicit, confirmed Discard deletes anything.
- **A corrupt recovery file.** A crash during a recovery write must never leave a half-written
  file that then fails to open. Writes go to `<id>.pdf.tmp` and are moved into place with
  `os.replace`, which is atomic on Windows.

## Constraints

- Python 3.12, PySide6 6.11.1, PyMuPDF 1.28.0, all pinned. No new dependencies.
- **PyMuPDF is not thread-safe.** A `fitz.Document` may only be touched on the thread that
  owns it, so `tobytes()` must happen on the UI thread. Only the resulting bytes may cross to
  a worker.
- All app code lives in `main.py`. Edit by symbol name, never line number.
- Tests in `test_logic.py` via its `check(name, got, want)` helper: plain Python, no pytest,
  no Qt, no PDF. Anything needing Qt, threads or a real document is verified by hand.
- JustPages is single-instance (a `QLocalServer` IPC handshake forwards a second launch into
  the running process), so exactly one process owns the recovery folder. But that process can
  hold **several windows, each with several tabs** — `_open_windows` is a module-level list.
  A crash loses all of them at once.

## Approaches considered

**1. Full document copy, serialised in an idle gap, written to disk on a worker thread.**
*Chosen.* Recovers everything, not just measurements. `tobytes()` runs on the UI thread
because it must, but it is memory work and quick; the slow part — pushing tens of megabytes
to disk — goes to a worker where the user never feels it. Costs a brief memory spike the size
of the document, and is the most code.

**2. Full copy, everything on the UI thread.** Half the code and no threading to get wrong.
Fine on a normal drawing; on a 50 MB scanned set it pauses the app every three minutes — and
the people most likely to have those files are exactly the site users this is for. Rejected
for that reason.

**3. Takeoff-only sidecar.** Write just the page scales and measurements as a small file.
Nearly free at any document size. But it only brings back the takeoff: if the lost hour also
included cropping pages or fixing text, that is gone, and the recovered measurements would
have to be re-attached to the original file somehow. Rejected — it delivers "you don't lose
the measurements" when the ask was "you don't lose the hour".

Kev chose 1, knowing it is the most code in a feature where bugs cost people work.

## What Kev decided

- **A chooser, not silent restore.** At startup, if recovery files are found, show what was
  found and let him pick.
- **Time-based, gated on a pause.** A timer that waits for a gap in activity before writing,
  so it never interrupts a drag.
- **Approach 1** above.

## Password-protected documents are never written — Kev's decision, 2026-12-08

**A recovery copy of an encrypted PDF would not be encrypted.** Demonstrated rather than
assumed: an AES-256 PDF was opened with its password the way JustPages opens one, copied the
way a recovery write would copy it, and the copy opened with no password at all and gave up
its text. The protection the sender applied simply does not survive the round trip.

So a protected drawing, measured and then crashed on, would leave a readable copy in AppData
until someone next dealt with the dialog. That is the opposite of "your data is yours".

**Password-protected documents therefore get no recovery copy, ever.** They lose crash
protection; nothing protected is written in the clear.

Encrypting the recovery copy was considered and rejected: the key would have to live somewhere
JustPages can read unattended, which is somewhere an attacker holding the same disk can read
too. Doing it honestly means Windows DPAPI, which is real complexity in a feature already
carrying threads and file writes.

**The user is told, once.** The first time a password-protected document becomes dirty - not
when it is merely opened, so a reader is never interrupted - a message explains that crash
recovery is off for this document because the recovery copy could not be protected, and that
saving often is the only cover. It carries a **"Don't show this again"** tick, stored in
settings like the other dismissible notices.

## What I decided, and why — check these

- **A recovered document opens unsaved and will not overwrite the original** (detail below).
  Put to Kev on 2026-12-08 and not overruled, so it stands as my call rather than his: if the
  extra Save As turns out to annoy in use, flipping it is a small change.
- **Three minutes** between recovery writes. Short enough to shrug at losing, long enough not
  to be constantly writing. Kev was offered longer and did not take it.
- **A recovered document opens with `path = None`**, remembering where it came from, so the
  first Ctrl+S is a Save As defaulting to `<original name> (recovered).pdf`. It will not
  silently overwrite the original. This is deliberately the cautious choice and it costs one
  extra dialog in the common case; flagging it because the opposite is defensible.
- **Recovery is on by default**, with a settings toggle to turn it off. Someone on a slow or
  nearly-full drive should be able to stop it.
- **A document is written only while it is dirty.** A clean document has nothing to recover.
- **A recovery file is deleted the moment its document becomes clean** (saved) or its tab is
  closed deliberately. **Nothing ever empties the folder wholesale** - see the builder-review
  finding below; a clean shutdown leaves it empty because every document deleted its own file
  on the way out, not because anything swept it.
- **A failed save leaves the recovery file alone.** Deletion is triggered by the document
  becoming clean, and a save that errored does not clear the dirty flag. Worth stating because
  the opposite - deleting on "save was attempted" - is the easy mistake.

## How it works

### Identity

Each open document gets a random hex id when it is first written for recovery, held in memory
on the `PdfDocument`. Its files are:

```
%APPDATA%\JustPages\recovery\<id>.pdf     the document
%APPDATA%\JustPages\recovery\<id>.json    what it is
```

The JSON carries: format version, the id, the original path (or null for a converted
document), the tab title, an ISO timestamp of the write, the page count, and the number of
measurements. Everything the chooser needs to describe a file without opening it — which
matters, because opening a 50 MB PDF per row to build a dialog is not acceptable.

A **format version** is included for the same reason the takeoff payload has one: a future
build must be able to recognise, and decline, a recovery file it does not understand rather
than mangling it.

### The write

1. A single `QTimer` on each `MainWindow` ticks every 30 seconds — the tick is cheap and does
   nothing most times.
2. On tick, for each open document: skip unless it is dirty, recovery is enabled, and at least
   three minutes have passed since its last recovery write.
3. Skip if the user is mid-gesture (a drag in progress, a dialog open, a pending measurement
   on screen). This is the "pause" gate. If it skips, it tries again on the next tick, so a
   continuously busy user is written slightly later rather than never.
4. `doc.tobytes()` on the UI thread, then hand the bytes and the metadata to a worker.
5. The worker writes `<id>.pdf.tmp` and `<id>.json.tmp`, then `os.replace`s both into place —
   the PDF first, so a crash between the two leaves a document without its description rather
   than a description pointing at nothing. The chooser must therefore tolerate a missing or
   unreadable JSON and still offer the PDF.

Only one write may be in flight per document; a tick that finds one running does nothing.

### The chooser

At startup, before the first window shows a document, scan the recovery folder. If it holds
anything, show a dialog:

```
  JustPages didn't shut down properly last time.
  These documents had unsaved changes:

   [x]  Lakeview floor plan.pdf        12 measurements   3 minutes before the crash
        unsaved changes to D:\Jobs\Lakeview\floor plan.pdf

   [x]  Scan_0041 (never saved)         4 measurements   1 minute before the crash
        converted from D:\Jobs\Scan_0041.jpg - this copy is the only one

   [ ]  quote draft.pdf                 no measurements  26 minutes before the crash
        unsaved changes to D:\Jobs\quote draft.pdf

   Undo history is not recovered.

        [ Open selected ]   [ Not now ]   [ Discard… ]
```

- **Open selected** opens each ticked document in tabs, as unsaved documents.
- **Not now**, or closing the dialog, keeps every file for next launch. This is the safe
  default and must be what the Escape key does.
- **Discard…** asks once, naming the count, says it cannot be undone, then deletes.
- A row whose document was never saved is marked plainly, because for that one the recovery
  file is the only copy in existence.

### Cleanup

| When | What happens |
|------|--------------|
| Document saved (becomes clean) | its own two recovery files are deleted |
| Save failed | nothing deleted — the document is still dirty |
| Tab closed deliberately | its own two recovery files are deleted |
| Window closed, other windows still open | only that window's documents clean up after themselves |
| Clean application exit | nothing extra: the folder is already empty, because each document deleted its own files |
| Crash | nothing is deleted — which is what the next launch finds |

## Testable in `test_logic.py`

The pure parts, and they are worth having:

- The metadata codec: round trip, a missing file, a corrupt file, and an unknown format
  version declined rather than guessed.
- "Describe this recovery for the chooser": given metadata and a current time, the human
  phrase ("3 minutes before the crash", "never saved").
- Deciding which documents are due a write, given dirty flags, last-write times and now.

Threading, the timer, the dialog and real PDFs are verified by hand.

## Findings from the builder read-back (2026-12-08)

Three problems found reading this as the person who would build it. All three are settled
above; recorded here so the reasoning is not lost.

**1. "Empty the folder on exit" would have destroyed live recovery data.** JustPages holds
several windows in one process (`_open_windows`). Closing one window is not application exit,
and a sweep triggered from the wrong place would delete the recovery files of documents still
open and still dirty in another window. The rule is now: a document deletes its own files and
nothing ever sweeps. A clean shutdown leaves the folder empty as a consequence, not as an act.

**2. "Files present means the last run crashed" was not true.** The chooser offers "Not now",
which deliberately keeps files for next time. After that, files are present at every
subsequent startup and the dialog would announce a crash that never happened. The dialog
therefore does NOT claim to know how the previous run ended. It says what it found and when,
and lets the timestamps speak:

```
  JustPages found unsaved work from an earlier session.
```

**3. Counting measurements per row is not free.** `takeoff_rows()` walks every annotation on
every page - about 0.16 s on a 120-page, 600-measurement set, measured 2026-12-07. Paying that
on every recovery write, every three minutes, to populate a line of dialog text is a bad
trade. The count is taken only if the Takeoff panel already has it to hand; otherwise the
metadata records `null` and the row simply omits the measurement count. A recovery write must
never do work on behalf of a dialog that may never be shown.

Two smaller things settled the same way: the startup scan runs only in the genuine first
instance, never on a launch that the single-instance IPC forwards into the running process;
and a recovery whose original path no longer exists (a drawing opened from a USB stick that
has since gone) still opens fine, because the copy is complete - the chooser just shows the
path it came from without implying the file is still there.

## Risks

- **A big document on the UI thread.** `tobytes()` on a 200 MB scan is not instant even as
  memory work. Needs measuring on a real file early; if it is bad, the fallback is to skip
  documents over a size threshold and say so in the UI rather than pretend they are protected.
- **Memory.** A full copy in memory, briefly, on top of the open document.
- **This feature writes files.** That is the category where a bug costs someone real work, so
  it ships alone, in its own version, with nothing else in the release.

## What is left to the builder

- Exactly how the "mid-gesture" gate reads current state — which flags on `PageView` and
  `MainWindow` count as busy.
- Worker mechanics: `QThreadPool` + `QRunnable` versus a `QThread`. Either is fine; one
  worker, one job, no shared state beyond the bytes handed over.
- Dialog layout and wording details, within the shape above.
- Where the settings toggle lives in the menus.
