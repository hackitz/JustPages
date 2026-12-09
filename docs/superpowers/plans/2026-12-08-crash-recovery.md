# Crash Recovery Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** After a crash, the user can choose to get back every open document as it was, within about three minutes of its last state.

**Architecture:** While a document is dirty, a full copy of it is written every three minutes to `%APPDATA%\JustPages\recovery\`, serialised on the UI thread (PyMuPDF is not thread-safe) and written to disk on a worker. Each document owns and deletes its own files; nothing sweeps the folder. At startup, whatever is left is offered in a chooser.

**Tech Stack:** Python 3.12, PySide6 6.11.1, PyMuPDF 1.28.0. stdlib `json`, `os`, `time`, `uuid`. No new dependencies.

**Spec:** `docs/superpowers/specs/2026-12-08-crash-recovery-design.md`

## Global Constraints

- All app code in `main.py`. **Edit by symbol name, never line number.**
- Tests in `test_logic.py` using its `check(name, got, want)` helper: plain Python, no pytest, no Qt, no PDF.
- **Never run builds or tests, and never commit.** Hand Kev one command at a time.
- No new dependencies. AGPL-compatible only.
- `RECOVERY_INTERVAL_S = 180` is the DEFAULT; the user may choose 90 instead, stored as `recovery_interval_s`. Timer tick every 30 s either way.
- Recovery files live ONLY under `_appdata_dir()/recovery`. **Nothing in this feature may ever write to, or near, the user's own file.**
- A password-protected document is never written for recovery. Not once, not partially.
- Ships ALONE, in its own version. Nothing else in that release.
- Every release runs `RELEASE-CHECKLIST.md` — all nine steps.

## Review Focus

Input classes the spec implies that would otherwise reach a user untested. Each is pinned to the task that owns the code.

1. **A password-protected document.** Its contents must never reach disk unprotected, at any point in the cycle. (Task 2)
2. **A crash during the recovery write itself.** A half-written file must never be offered as recoverable. (Task 2)
3. **Two windows open, one closed while the other still has unsaved work.** The surviving window's recovery must not be deleted. (Task 4)
4. **Leftovers the user declined with "Not now".** On the next launch the dialog must not claim the app crashed, because it did not. (Task 5)
5. **The disk is full, or the recovery folder is not writable.** The app must keep working and must not claim a recovery exists when none does. (Task 3)

---

### Task 1: The pure decisions

**Files:** Modify `main.py` (new module-level functions, near the takeoff codecs); Test `test_logic.py`

**Interfaces:**
- Produces: `RECOVERY_META_VERSION = 1`; `RECOVERY_INTERVAL_S = 180`; `encode_recovery_meta(meta: dict) -> str` (plain JSON text, not base64 — this file is ours alone and being readable is a feature); `decode_recovery_meta(raw: str | None) -> dict | None` (None for absent, corrupt, or an unknown version); `recovery_is_due(dirty: bool, last_write: float, now: float, interval: float = RECOVERY_INTERVAL_S) -> bool`; `describe_recovery_age(when: float, now: float) -> str`.
- Consumes: nothing.

- [ ] **Step 1: Write the failing tests**

```python
_rmeta = {"v": 1, "id": "a1b2c3d4", "path": r"D:\Jobs\plan.pdf",
          "title": "plan.pdf", "when": 1765200000.0, "pages": 12, "measures": 7}
check("recovery meta round trip",
      main.decode_recovery_meta(main.encode_recovery_meta(_rmeta)), _rmeta)
check("recovery meta corrupt", main.decode_recovery_meta("{not json"), None)
check("recovery meta absent", main.decode_recovery_meta(None), None)
check("recovery meta from a future version is declined, not guessed",
      main.decode_recovery_meta('{"v": 99, "id": "x"}'), None)
check("a never-saved document has no path",
      main.decode_recovery_meta(main.encode_recovery_meta(
          dict(_rmeta, path=None)))["path"], None)

check("a clean document is never due", main.recovery_is_due(False, 0.0, 1e9), False)
check("a dirty document never written is due", main.recovery_is_due(True, 0.0, 1e9), True)
check("a dirty document written 179s ago is not due yet",
      main.recovery_is_due(True, 1000.0, 1179.0), False)
check("a dirty document written 181s ago is due",
      main.recovery_is_due(True, 1000.0, 1181.0), True)

check("age, under a minute", main.describe_recovery_age(1000.0, 1030.0), "less than a minute earlier")
check("age, one minute", main.describe_recovery_age(1000.0, 1090.0), "1 minute earlier")
check("age, minutes", main.describe_recovery_age(1000.0, 1000.0 + 26 * 60), "26 minutes earlier")
check("age, hours", main.describe_recovery_age(1000.0, 1000.0 + 150 * 60), "2 hours earlier")
check("a clock that went backwards does not produce a negative age",
      main.describe_recovery_age(2000.0, 1000.0), "less than a minute earlier")
```

- [ ] **Step 2: Run the tests and watch them fail**

Hand Kev `python test_logic.py`. Expected: `AttributeError: module 'main' has no attribute 'encode_recovery_meta'`.

- [ ] **Step 3: Implement the five**

`decode_recovery_meta` never raises — same contract as `decode_takeoff_meta`, and for the same reason: an unreadable recovery must cost the reader that one recovery, never the launch. `describe_recovery_age` clamps a negative difference to zero, because a user whose clock moved must not be told their work is from the future.

- [ ] **Step 4: Run the tests and watch them pass.**

- [ ] **Step 5: Commit** — `git commit -m "feat(recovery): the pure decisions - metadata, due-for-write, age"`

---

### Task 2: Write one document's recovery copy

**Files:** Modify `main.py` (`PdfDocument.__init__`, `PdfDocument.open`, new `PdfDocument` methods, new module-level `_recovery_dir`); Test: manual

**Interfaces:**
- Consumes: Task 1's codec and constants.
- Produces: `_recovery_dir() -> str` (creates it); `recovery_paths(rid: str) -> tuple[str, str]` returning (pdf path, json path); `PdfDocument.encrypted: bool`; `PdfDocument.recovery_id: str | None`; `PdfDocument.recovery_written: float`; `PdfDocument.recoverable() -> bool`; `PdfDocument.recovery_snapshot() -> tuple[bytes, dict] | None`; `PdfDocument.drop_recovery() -> None`.

- [ ] **Step 1: Record whether the document was ever encrypted**

In `PdfDocument.__init__`, `self.encrypted = False`. In `PdfDocument.open`, set `self.encrypted = True` **inside the existing `if self.doc.needs_pass:` branch, before `authenticate`** — after authentication `needs_pass` reads False, so this is the only moment the fact is available.

- [ ] **Step 2: Implement `recoverable()`**

False when `self.doc` is None, when `self.encrypted`, or when recovery is switched off for this document. This is the single gate every caller uses; **Review Focus 1** depends on there being exactly one.

- [ ] **Step 3: Implement `recovery_snapshot()`**

Returns None when `not self.recoverable()`. Otherwise assigns `self.recovery_id` if unset (`uuid.uuid4().hex[:12]`) and returns `(self.doc.tobytes(), meta)` where meta carries the Task 1 shape: version, id, `self.path` (None for a converted document), the file's display name, `time.time()`, page count, and `measures` — taken ONLY from a count already to hand, else None. It must not call `takeoff_rows()`: that walks every annotation on every page, and a recovery write must never do work on behalf of a dialog that may never be shown.

- [ ] **Step 4: Implement `drop_recovery()`**

Deletes this document's two files if present and clears `recovery_id`. Never raises. Deletes only files whose names come from its own `recovery_id` — **it must not enumerate the folder** (Review Focus 3).

- [ ] **Step 5: Verify by hand**

Hand Kev a one-liner that opens a normal PDF, calls `recovery_snapshot()`, writes the bytes, and reopens them; then the same against a password-protected PDF, where `recoverable()` must be False and `recovery_snapshot()` must return None. Expected: the normal copy reopens with its measurements intact; the protected one produces no bytes at all.

- [ ] **Step 6: Commit** — `git commit -m "feat(recovery): a document can describe and copy itself, unless it is protected"`

---

### Task 3: The timer, the idle gate and the worker

**Files:** Modify `main.py` (new `RecoveryWriter(QRunnable)`, `MainWindow._build_recovery`, `MainWindow._recovery_tick`, `MainWindow._recovery_busy`)

**Interfaces:**
- Consumes: Task 2's `recovery_snapshot`, `recovery_paths`.
- Produces: `MainWindow._recovery_tick()`; `RecoveryWriter(rid, pdf_bytes, meta_text)` run on `QThreadPool.globalInstance()`.

- [ ] **Step 1: The writer**

`RecoveryWriter.run()` writes `<pdf>.tmp` and `<json>.tmp`, flushes, then `os.replace`s the **PDF first, then the JSON**. A crash between the two leaves a document without its description rather than a description pointing at nothing — Review Focus 2. It swallows every exception and reports failure through a signal; a full disk must not take the app down (Review Focus 5).

- [ ] **Step 2: The tick**

A `QTimer` on each `MainWindow`, 30 s, started in `__init__`. On each tick, for every tab's document: skip unless `recovery_is_due(doc.dirty, doc.recovery_written, time.time())`, skip unless `doc.recoverable()`, skip if that document already has a write in flight, and skip if the user is mid-gesture. Set `doc.recovery_written = time.time()` when the snapshot is taken, not when the write lands — a slow disk must not cause a tight retry loop.

- [ ] **Step 3: The idle gate**

Busy means: a mouse button is down on the `PageView`, a pending measurement is on screen (`_pending`), an area polygon is in progress (`_area_pts`), or a modal dialog is open (`QApplication.activeModalWidget()`). A skipped document is simply retried on the next tick.

- [ ] **Step 4: Verify by hand**

`python main.py`: measure something, wait, and confirm two files appear in `%APPDATA%\JustPages\recovery\`. Then hold the mouse down through a tick and confirm nothing is written until released. Then make the folder read-only and confirm the app keeps working with no crash and no error spam.

- [ ] **Step 5: Commit** — `git commit -m "feat(recovery): write a copy every three minutes, in a gap, off the UI thread"`

---

### Task 4: Cleanup — each document deletes its own

**Files:** Modify `main.py` (`MainWindow._save`/`save_file` success path, `MainWindow.close_tab`, `MainWindow.closeEvent`)

- [ ] **Step 1: Delete on clean**

Call `doc.drop_recovery()` wherever a save has **succeeded and cleared `dirty`**. Not where a save was attempted: a failed save leaves the document dirty and its recovery is the only copy of that work.

- [ ] **Step 2: Delete on deliberate close**

`close_tab` and the per-document branch of `closeEvent` call `doc.drop_recovery()` for the document being closed, and only that one. **Nothing anywhere empties the folder.** With two windows open, closing one must leave the other's recovery untouched (Review Focus 3).

- [ ] **Step 3: Verify by hand**

Open two windows, each with a dirty document. Wait for both to be written. Close one window; confirm the other's two files are still there. Then save the surviving document and confirm its files disappear.

- [ ] **Step 4: Commit** — `git commit -m "feat(recovery): a document deletes its own copy; nothing sweeps the folder"`

---

### Task 5: The chooser

**Files:** Modify `main.py` (new `scan_recoveries`, new `RecoveryDialog`, call site in the startup path)

**Interfaces:**
- Consumes: Task 1's `decode_recovery_meta`, `describe_recovery_age`; Task 2's `recovery_paths`.
- Produces: `scan_recoveries() -> list[dict]` — one entry per recoverable PDF found, newest first, each `{"id", "pdf", "meta"}` where `meta` may be None; `RecoveryDialog(entries, parent)` with `.chosen() -> list[dict]`.

- [ ] **Step 1: Write the failing test for the scan's ordering and tolerance**

```python
# A PDF whose JSON is missing or unreadable is still offered - the crash may
# have landed between the two writes, and the document is the valuable half.
check("an entry with no metadata still sorts, last",
      [e["id"] for e in main.sort_recoveries([
          {"id": "a", "meta": {"when": 100.0}},
          {"id": "b", "meta": None},
          {"id": "c", "meta": {"when": 200.0}}])],
      ["c", "a", "b"])
```

- [ ] **Step 2: Run it and watch it fail.**

- [ ] **Step 3: Implement `sort_recoveries(entries)` and `scan_recoveries()`**

`scan_recoveries` lists `*.pdf` in the recovery folder, reads each sibling `.json` through `decode_recovery_meta`, tolerates a missing or unreadable one, and returns them through `sort_recoveries`. A `.tmp` file is ignored entirely.

- [ ] **Step 4: Run it and watch it pass.**

- [ ] **Step 5: The dialog**

Heading: **"JustPages found unsaved work from an earlier session."** It must NOT say the app crashed — files can be present because the user chose "Not now" (Review Focus 4). One checked row per entry: display name, the measurement count when known, `describe_recovery_age(...)`, and beneath it either `unsaved changes to <path>` or, when `path` is None, `never saved — this copy is the only one` and the row is checked and cannot be unchecked by accident. A line reads `Undo history is not recovered.` Buttons: **Open selected**, **Not now**, **Discard…**. Escape and the window's close button both mean Not now, keeping every file.

- [ ] **Step 6: Opening, and what the first save does**

Each chosen entry opens as a document with `path = None` and the original remembered. The first Ctrl+S does NOT silently pick for the user: it asks, naming the file.

```
  This drawing was recovered. Where should it go?

  The original D:\Jobs\floor plan.pdf is still as you last saved it.

     [ Save as a new file… ]   [ Replace the original ]   [ Cancel ]
```

"Save as a new file" is the default and offers `<name> (recovered).pdf`. "Replace the original" writes back to the remembered path. Both are one click, and neither happens by accident — which is the whole point, since the user may have crashed AFTER deciding they did not want those changes. Keeping both files is what makes comparing them possible at all. It opens **dirty**, because it is: that is what makes the close prompt and the title marker tell the truth. Its recovery files are left in place until it is saved or closed — the copy on disk is the only one until then. An entry whose path no longer exists opens exactly the same way; the dialog shows where it came from without implying the file is still there.

- [ ] **Step 7: Discard**

Asks once, naming the count, saying it cannot be undone, then deletes those entries' files.

- [ ] **Step 8: Verify by hand**

Kill JustPages with Task Manager while two documents are dirty (one of them a converted image that was never saved). Relaunch: both are listed with sensible ages. Choose Not now; relaunch again and confirm they are still listed and the wording still does not claim a crash. Then recover both and confirm the never-saved one comes back whole.

- [ ] **Step 9: Commit** — `git commit -m "feat(recovery): offer what was found, and let the user choose"`

---

### Task 6: The password notice, and the off switch

**Files:** Modify `main.py` (`MainWindow` settings load, Tools or File menu, `_maybe_password_notice`)

- [ ] **Step 1: The notice that recovery is running**

The first time ANY document becomes dirty on a fresh install, show a dismissible message saying what crash recovery does: while there are unsaved changes, JustPages keeps a copy of this drawing so it can be offered back if the app ever closes unexpectedly; the original file is never touched. It carries **"Don't show this again"** (`recovery_notice_seen` in settings, following `_maybe_legacy_notice`'s pattern) and a choice of how often the copy is made: **every 3 minutes** (default) or **every 1.5 minutes**, stored as `recovery_interval_s` (180 or 90) and read by the tick in place of the constant.

Why the choice lives here rather than buried in a menu: this is the one moment the user is being told the feature exists, so it is the one moment "how much could I lose?" is a live question for them.

- [ ] **Step 1b: The notice that it is NOT running**

Separately, the first time a document with `encrypted = True` becomes dirty: crash recovery is off for this document because the recovery copy could not be protected, so save often. Its own "Don't show this again" (`recovery_protected_notice_seen`). On the first change, never on open, so a reader is not interrupted.

- [ ] **Step 2: The off switch**

A checkable menu item, default on, persisted as `recovery_enabled`. When off, `recoverable()` is False for every document and `drop_recovery()` is called for all open documents, so turning it off does not leave copies lying about.

- [ ] **Step 3: Verify by hand** — on a fresh profile, change any document and confirm the "what this does" notice appears once with both interval choices; pick 1.5 minutes and confirm copies then appear at that rate. Then open a password-protected PDF, change something, see the notice once; tick the box, change again, no notice. Toggle recovery off with a dirty document and confirm its files vanish.

- [ ] **Step 4: Commit** — `git commit -m "feat(recovery): say why protected documents are not covered, and allow turning it off"`

---

### Task 7: Release

- [ ] **Step 1: Measure the cost on a real file.** Time `recovery_snapshot()` on the biggest drawing set Kev has. If the UI-thread half is bad enough to feel, skip documents over a size threshold and say so in the UI rather than pretending they are protected.
- [ ] **Step 2:** `python test_logic.py` — all green.
- [ ] **Step 3:** Work `RELEASE-CHECKLIST.md` end to end, all nine steps. **Nothing else ships in this version.**
- [ ] **Step 4: What's new copy**

```
Added: if JustPages ever closes unexpectedly, it can bring your unsaved drawings back. While you have unsaved changes it quietly keeps a copy, and offers it to you next time you start.
Added: your own file is never touched by this - the copy is kept separately, and a recovered drawing is saved under a new name so it cannot overwrite the original.
```
