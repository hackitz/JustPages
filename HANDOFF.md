<!-- BRAND-STATUS: maintained by the branding chat. Do not edit per-app; raise changes there. -->
# BRAND STATUS - JustPages for Windows

> Updated 2026-09-08 by the branding chat. **Read before changing anything a customer reads.**
> Procedure: `folder-for-branding\HackitzLabs-HQ\00-HQ\BRANDING-HANDOFF-BLOCK.md`
> Approved wording: `folder-for-branding\HackitzLabs-HQ\00-HQ\Pricing Statement (canonical copy).md`
> Running list: `folder-for-branding\HackitzLabs-HQ\00-HQ\BRAND-WORKLIST.md`

| | |
|---|---|
| Product name | JustPages for Windows |
| Pricing model | **2-year licence** - $4.99 |
| Privacy policy | `https://hackitzlabs.net/justpages-windows-privacy/` |
| Support URL | /support/ |
| Canonical store copy | GOOD - the model. 3 files incl. Microsoft Store Listing.md |

**Known brand issues**

- The reference implementation for canonical copy. Copy this structure for other products.
- Expiry behaviour: falls back to the FREE single-document reader. Correct for this product only.
- The 'software division of Northern Kreations' claim was removed from its privacy page 2026-09-08.
- Nobody has installed it yet, so there is no upgrade path to protect. Settled - do not re-raise.
- Code done and verified; blocked on Partner Center only. Delete `_to_delete\`.

**Before touching customer-facing copy:** read the canonical copy, then read the
live page (docs in this workspace have been wrong about live pages three times).
State the term wherever the price appears. Never write one-time / permanent /
lifetime / forever over a two-year licence. `support@` for help, `admin@` for
privacy and legal - never swapped. No legal-entity name anywhere.

---
# HANDOFF — JustPages for Windows

> **Read this first. Update it last.** This file is what makes running `/clear` safe:
> if it is current, nothing important lives only in a chat window. The contract for
> keeping it that way is in the workspace root `CLAUDE.md` §10.

**Last updated:** 2026-09-20. A new chat starts with `START-HERE-NEW-CHAT 2026-09-20.md` in this folder.

---

## Current state

**As of 2026-09-20:**
- **1.0.6.0 is live.**
- **1.0.8.0 is in certification** (submission 13).
- **1.0.9.0 is built but not uploaded.** It adds Export To Word/pictures/text and more "Open with" types.
- Source equals 1.0.9.0.
- For what's left, see `START-HERE-NEW-CHAT 2026-09-20.md` §5.

Everything below this paragraph is older, from 09-15 and earlier, and describes versions that
have since been replaced. It is kept for history.

Python 3 + PySide6 + PyMuPDF desktop PDF reader/editor, packaged with PyInstaller into
MSIX. **v1.0.2.0 is LIVE and fully published on the Microsoft Store** — confirmed by Kev
against Partner Center on 2026-09-13. That package was built 2026-09-10, *after* licensing (09-07), Print and
Select Text (09-09), so all three are in customers' hands. It does **not** have the
single-instance handoff, which was written on 09-13.
`main.py` is the entire app — ~152 KB, roughly 4,010 lines. Anchor edits to symbol names
(`PdfDocument`, `PageView`, `MainWindow`), never line numbers.

Store product ID `9NBQ39WBW1TQ`, identity `HackitzLabs.JustPages`.

**Licensing is implemented, verified on a real machine, and shipped** (in the live 1.0.2.0
package). Payhip `FfwEZ`, **$4.99**, 2-year term from
activation, licence keys **on**. Free forever to read one document at a time; 30 days fully
unlocked; a second simultaneous document then needs a key. One network call ever, at
Activate, to the Cloudflare Worker (`hackitzlabs-licence.hackitzlabs.workers.dev`, product
`justpages`). Every branch was exercised on a real machine incl. a real purchased key
(2026-09-07). `verify.php` is retired to `_to_delete\`.

**1.0.3.0 is built and ready to submit.** Kev ran `build-msix.ps1` on 2026-09-13 15:16;
`AppxManifest.xml`, `APP_VERSION` and `dist\JustPages_1.0.3.0.msix` all read 1.0.3.0. It is the
first package containing Print, Select Text, the toolbar/menu reorg **and** the single-instance
handoff. `Qt6Network.dll` (1.77 MB) and `QtNetwork.pyd` are both in `dist\JustPages\_internal\
PySide6\`, so the new Qt module bundled correctly, and the package grew only ~16 KB against
1.0.2.0 — most of Qt6Network was evidently already being collected. Not submitted — it is the next
upload, and the only thing in it that customers do not already have is the single-instance
handoff. **Do not rebuild to submit it:** 1.0.3.0 is already built from the current source, and
a plain `build-msix.ps1` run would pointlessly bump to 1.0.4.0.

**What is in the 1.0.3.0 package:**
- **Print** — File ▸ Print… (Ctrl+P) → `MainWindow.print_document` (QPrinter/QPrintDialog,
  page-range; pages rasterised **with annotations** at up to 300 dpi via
  `PdfDocument.render_page_qimage`). Closes a real gap: the live listing already advertised
  "Print or save an updated copy" while the app had none.
- **Select Text** — new `text` tool: drag to copy text to the clipboard (Ctrl+C re-copies);
  `PdfDocument.selected_text` + `PageView._select_text`.
- **UI reorg** — the toolbar is tidied into grouped dropdowns (Annotate ▾ / Edit ▾ / Pages ▾)
  and renamed from "Main" to "Toolbar"; every action is mirrored into new **Edit** and
  **Tools** menus (+ Tools ▸ Pages) so nothing lives only on the toolbar. Right-click still
  hides it.
- **Single instance (2026-09-13, revised same day after Kev tested it)** — a PDF opened from
  outside JustPages now becomes a **tab** in the running copy instead of a new program.
  `main()` hands its file paths over a per-user named pipe and exits. Which copy is the main
  one is decided by a **Win32 named mutex**, not by `QLocalServer.listen()`: Kev proved on
  Qt 6.11.1 that on Windows a second `listen()` on a name in use returns True, so the first
  version could still end up with three processes from three simultaneous opens. Also closes a
  cross-process licence-gate hole. **Verified by Kev on 2026-09-13 running from source — all
  nine checks, including the three-at-once case and the licence prompt on the second document.
  In the 1.0.3.0 package; not yet exercised inside MSIX.**

**Source has since moved past 1.0.3.0 (2026-09-15) and none of it is in any package.**
Three UI changes from Kev: the Pages and Form Fields panels can now be shown and hidden
(View menu, F4 / F5), Select Text is a real word-flow selection with a visible highlight
instead of a rectangle marquee, and pages are rasterised at the display's device pixel
ratio so they stop looking grainy. Source only - nothing built, nothing run.

**Open, unanswered: `dist\JustPages_1.0.4.0.msix` exists, built 2026-09-13 15:57**, and
`AppxManifest.xml` + `APP_VERSION` both read **1.0.4.0**, not 1.0.3.0. That looks like a
plain `build-msix.ps1` run bumping the version, 41 minutes after 1.0.3.0 was built; the two
packages differ by 2 bytes. Nobody has said which of the two is meant to be submitted, and
this file said 1.0.3.0 was the next upload before 1.0.4.0 appeared. **Ask Kev before
uploading either.**

## Next up

*2026-09-20: the export batch (Word, pictures, text, extra "Open with" types) is in source and waiting
for Kev's test. Logged for later: **opening Word, Excel and PowerPoint files by converting them
through Microsoft Office when it is installed** (about a day; only on PCs that have Office). The
items below this line are older and partly stale; the session log is the current record.*

*Item 6 is the first thing to do now - source has changed since any package was built.*

1. **Submit 1.0.3.0.** Nothing to rebuild — upload the existing
   `dist\JustPages_1.0.3.0.msix`, paste `STORE-CERT-NOTE.txt` into Additional Testing Info, and
   use this release note: "Improved: a PDF opened from Windows now opens as a tab in the
   running app instead of a second window." (Print, Select Text and the menu reorg already
   shipped in 1.0.2.0 — do not re-announce them.) **What this update actually fixes for
   customers:** in the live 1.0.2.0 build every PDF opened from outside the app starts its own
   process, so it gets its own window whatever the preference says, and because
   `_documents_open()` only counts one process the one-document licence limit can be stepped
   over that way. Both are closed in 1.0.3.0."
2. **Re-test the single-instance handoff from the `.pdf` association once 1.0.3.0 is
   installed.** The association was pointed at JustPages on 2026-09-13 (Kev: it shows in
   Settings ▸ Default apps and in Open with), so the path finally exists — but the installed
   build is **1.0.2.0, which has no single-instance code**, so double-clicking still opens a
   window per file. That is expected, not a regression. The real test is after 1.0.3.0 is
   published and installed: double-click three PDFs, expect one window with three tabs.
3. **Payhip delivery note — FOUND, and the HQ's plan for it does not work.** It is
   **Settings ▸ Advanced Settings ▸ Email Receipt** (`payhip.com/settings/account`, at the very
   bottom): Subject currently reads "Thank you for your purchase!", Message is **empty**. It is
   **account-wide, not per product** — there is no per-product delivery-note field anywhere on
   the product edit page. So the canonical JustPages delivery note in the HQ
   `Product Description.md` **cannot be pasted there**: every Payhip buyer (Just Cache, ReTab,
   qBittorrent, MDS, KORVEX Server, JustMail for Windows) would receive JustPages redemption
   steps. Two ways out, and both need Kev + the branding chat: (a) a product-neutral
   account-wide receipt message, or (b) put the per-product instructions in the **product file**,
   which is per-product — see item 4. Nothing was changed.
4. **The Payhip deliverable is `JustPages-Download-Instructions.pdf`, 687 kb, the product's
   only file** (seen on the product edit page 2026-09-13; **contents still not read — Kev is
   handling it himself**). Do not burn another session trying to fetch it: Payhip serves it from
   a signed `pe56d.s3.amazonaws.com` link, `device_bash` cannot reach S3 (the egress proxy
   returns 403 on CONNECT), navigating Chrome to the signed URL did not save a file, and a
   PowerShell `Invoke-WebRequest` to the workspace folder produced nothing either. If it is ever
   needed in a session again, the cheap route is Kev attaching the PDF to the chat.) Buyers now buy a key, not the app, so
   download instructions are the wrong document. Because the receipt email is account-wide
   (item 3), **this file is the only per-product place redemption instructions can live**, which
   makes replacing it the likely fix rather than a tidy-up. New customer-facing artifact →
   branding chat signs off the wording; the approved text already exists as the "Delivery note"
   block in the HQ `Product Description.md`.
5. **Brand-shaped — for the branding chat, do not fix here:** the live listing's screenshots
   are the older app UI, and the store logos may still be the old "JP" monogram rather than
   the new fanned-JP icon in the package. (The "Print" the listing already advertised now
   actually exists in source, and ships with the build above.)
6. **Run the app once** (`python main.py` — no build needed for a source run) to eyeball the
   licence strings, the new Print dialog, the reorganised toolbar + new Edit/Tools/Pages
   menus, the single-instance behaviour, **and the three 2026-09-15 changes: the F4/F5 panel
   toggles, word-flow Select Text, and page sharpness.** The manual script for the
   2026-09-15 work is in the top log entry; the one for single instance is in the **second**
   2026-09-13 entry ("single instance hardened"). Note `.pdf` on this machine opens with
   **PDFgear**, so a double-click tests PDFgear, not JustPages — use right-click ▸ Open with,
   or a second terminal.
7. Delete `_to_delete\`.

## Blocked / waiting on

- **Nothing waiting on a store review** — Submission 10 passed and is live. The Print update
  is the next thing to build and submit (Next up #1).
- **Nobody has installed JustPages yet** (Kev, 2026-09-07). So there is no upgrade path to
  worry about and no grandfathering question: the licensing build can be the first one real
  users ever see. Do not reintroduce that concern in a later session.

## Don't repeat

- **`build.bat` is the OLD path** — plain onefile `.exe`, no version, no MSIX. Quick local
  test only. The ship build is `build-msix.ps1`.
- **PyInstaller must run in one-folder mode for MSIX.** One-file misbehaves inside MSIX's
  read-only install.
- **Version must be four parts ending in `0`.**
- **Protect Original is default-on** — never silently overwrite the source. Do not change it.
- **Calibration is per-session and not saved in the file.** By design.
- **Sanitising uses `doc.scrub(...)` plus `_strip_catalog_actions`** because `scrub` leaves
  inline catalog JavaScript. Do not drop the second half.
- **The app always applies its own QSS** and deliberately does not fall through to the OS
  palette — that made "light" look dark on a dark-mode Windows.
- **There is no committed test suite.** Tests were one-off scripts, run and deleted. Do not
  claim tests pass.
- Each window holds its own in-memory settings copy, so two windows saving can clobber
  `settings.json` / `recent.json`. Known.

---

## Session log

Newest first. Append only — never delete or rewrite an entry.

### 2026-12-16 — Crash recovery, Task 6: the notices and the off switch

Both notices fire on the first CHANGE to a document, never on opening, so a reader who only reads
is never interrupted. The first says what recovery does and carries the choice of how often the
copy is made — 3 minutes or 90 seconds — because that is the one moment "how much could I lose?"
is a live question. The second, separate and separately dismissible, says why recovery is NOT
running for a password-protected document.

`File > Keep a recovery copy while editing` turns it off, and turning it off deletes what is
already on disk across every window.

Two things only came out of a real run, not from reading the code. Radio buttons were unreadable
in a dark theme — "a circle that just moves to the opposite of what I click" — and the ½ did not
render; the choice is a dropdown now, which is worth copying for any future choice dialog here.
And because `_on_doc_changed` fires on every edit, a notice left undismissed would have come back
after every change, so both notices carry a once-per-run guard on top of the saved setting.

**Still outstanding before recovery ships:** the two Task 3 checks that have never been run —
that a held drag defers the write, and that a read-only recovery folder leaves the app working
(Review Focus 5) — then Task 7, the release.

### 2026-12-15 — Crash recovery, Task 5: the chooser

The dialog that offers back what an earlier session left. Heading: "JustPages found unsaved work
from an earlier session." It never says the app crashed, because files can be sitting there
because the reader chose Not now last time. One ticked row per copy with its name, page count
and age, and beneath it either where it came from or "never saved — this copy is the only one".
Buttons: Open selected, Not now, Discard… Escape and the X both mean Not now, keeping every file.

A recovered document opens DIRTY with no path of its own, which is the truth, and its first
Ctrl+S asks rather than choosing: Save as a new file… (default, offering "<name> (recovered).pdf")
or Replace the original. The reader may well have crashed just after deciding they did not want
those changes, so writing over the original unasked could destroy the version they meant to keep.

Four holes found by reading it back before it was ever run, all fixed and all written up in
docs/superpowers/plans/ledger-2026-12-08-crash-recovery.md: a recovery copy must be opened from
BYTES (MuPDF holds the file open and Windows then refuses to delete it, so the copy would never
be cleared on save); Save-then-cancel must not close the document (pre-existing, but with
recovery it would destroy the only copy); a recovered document must carry its name and its origin
forward or a SECOND crash offers an unnamed file claiming to be the only copy of itself; and
paths display normalised, since Qt hands back forward slashes.

An orphan hunt ran again and came back empty again. The hypothesis - that a closed window keeps
ticking, because closeEvent never removes its tabs and nothing sets WA_DeleteOnClose - was tested
directly and DISPROVEN. Qt destroys the window and its timer. Recorded in the ledger because it
is a plausible theory that will occur to the next reader too.

**Still outstanding before recovery ships:** the two Task 3 checks that have never been done -
that a held drag defers the write, and that a read-only recovery folder leaves the app working
(Review Focus 5). Then Task 6 (the notices, the interval choice and the off switch) and Task 7.

### 2026-12-15 — 1.0.19.0 SUBMITTED. The checkbox that lied

A one-fix release, shipped on its own the same day it was found, because the confusion was
live for every unlicensed customer in 1.0.18.0.

**What shipped:** the File-menu item "Open each file in a new window" now tells the truth. When
tabs are locked it shows ticked, disabled and relabelled, because the app is forcing it on. And
the first time a document opens in its own window BECAUSE of the licence - never because the
reader asked - a dismissible notice says so, with an Unlock button.

Also masks the licence key in `dev-trial.py show`, and lands the inert pure helpers for crash
recovery (metadata codec, due-for-write, age wording) with 20 tests. Nothing calls them and
nothing writes a file; recovery itself still ships alone.

**Verified, meaning someone watched it happen:** 160 logic cases green, then by hand in BOTH
licence states - `python dev-trial.py expire` reaches "trial over" - including unlocking FROM
the notice and watching every open window's menu item return to normal with no restart. Then
the same checks again against the BUILT exe, not the source.

**Unverified:** that 1.0.19.0 passes certification.

**Listing:** What's new replaced (2 lines), product features untouched at 20 (a fix release adds
none), certification notes rewritten so a tester exercises the menu item in both licence states,
commerce declaration confirmed still ticked. All read back after a reload.

**Open:** confirm 1.0.19.0 goes live and read the listing off the PUBLIC page. The website is now
two releases behind - it has the Takeoff panel card from 1.0.17.0 but nothing about the CSV
export. Then crash recovery: spec and plan both approved, Task 1 done, Task 2 next.


### 2026-12-15 — "Open each file in a new window is unchecked and ignored" was the licence gate, invisible

Kev reported a bug: the File-menu preference was OFF, yet every PDF opened in its own window.
It took a process listing and a dozen messages to find out **the app was working exactly as
designed**. There is no bug in the setting.

`open_file` computes `wants_new_window = self._open_in_new_window or not self._tabs_unlocked()`,
and `_tabs_unlocked()` is `license_unlocked() or self.tabs.count() < FREE_TABS_LIMIT` with
`FREE_TABS_LIMIT = 1`. So an UNLICENSED window already holding a document sends the next file
to a new window whatever the preference says. That is the 2026-11-05 model working: reading is
free in unlimited windows, a licence buys tabs.

Ruled out along the way, worth not re-testing: Explorer's launch path (the single-instance
handoff works correctly - before and after process listings showed the SAME pid, so the second
process handed off and exited as intended), the `open_file` logic itself, and the association
script.

**Why the licence was missing:** the Store build keeps `license.json` and settings in its own
sandboxed AppData (`%LOCALAPPDATA%\Packages\HackitzLabs.JustPages_32ap6wdydkwra\...`),
separate from every source run. A licence activated while testing from source was never visible
to the packaged build, whose 30-day trial had quietly ended. Re-entering the key fixed it.
**If a licence ever goes missing again on a build it WAS activated on, that is a different and
much more serious problem - a licence that vanishes across an update.**

**The real defect is that none of this is said out loud.** The author of the app, with the
setting in front of him, concluded it was broken. A customer has no chance: they untick the
box, files keep opening in new windows, nothing mentions a licence, and the reasonable
conclusion is that JustPages is buggy - not that there is something to buy. Bad experience and
a lost sale at the exact moment the limitation is felt.

**Agreed fix (Kev, 2026-12-15), both parts:**
1. The checkbox stops lying. When tabs are locked it is forced on, so it shows ticked, disabled,
   and labelled as required without a licence.
2. The first time a file opens in a new window BECAUSE tabs are locked - not because the
   preference asked - say so once, dismissibly, with an Unlock button.

**BUILT AND VERIFIED 2026-12-15.** `_sync_new_window_act()` runs at menu build, after a toggle,
and after any unlock, across every open window. The stored preference is NOT overwritten - it is
still what the reader asked for and it comes back the moment a licence does.
`_maybe_tabs_locked_notice()` fires only when `not self._open_in_new_window`, i.e. only when the
licence forced the new window and the reader did not ask for it.

Verified by hand in BOTH licence states (`python dev-trial.py expire` to reach "trial over"):
licensed looks exactly as before; unlicensed shows the item ticked, greyed and relabelled; the
notice appears once, is dismissible for good, and unlocking FROM the notice puts every open
window's menu item back to normal with no restart.

**Also fixed while in there:** `dev-trial.py show` printed the licence key in full, in the one
command whose output gets pasted to ask for help. It is masked to the last four characters now.
Found the hard way - it printed Kev's real key into a chat.

**Trap for next time, cost us a dozen messages:** the Store build and a source run keep
COMPLETELY SEPARATE AppData. `C:\Users\<user>\AppData\Roaming\JustPages\JustPages\` for a
source run (note the doubled name - Qt's AppDataLocation already ends in the application name,
which is why `dev-trial.py` derives it rather than guessing), and a sandboxed
`%LOCALAPPDATA%\Packages\HackitzLabs.JustPages_32ap6wdydkwra\` for the packaged one. A licence
activated in one is invisible to the other. When licence behaviour looks wrong, establish WHICH
BUILD is running before anything else: `Get-CimInstance Win32_Process -Filter "Name='JustPages.exe'"`
shows the full path.


### 2026-12-08 — 1.0.18.0 LIVE. Increment 3 of the takeoff work

Certified in under an hour. Verified on the PUBLIC Store page, not the console: the CSV export
product feature is live, "Add and edit links and bookmarks" is gone (retired to make room, at
the 20-feature cap), and all four What's new lines are published verbatim.

**What shipped:** export the takeoff to a spreadsheet, from Construction or from a button in
the Takeoff panel; and a warning before a Final, Safe or Private copy destroys a takeoff.

The CSV goes out at FULL precision rather than rounded, overriding the plan - a column that
does not add up to its own subtotal is a file nobody trusts twice. Written UTF-8 with BOM,
because Excel mangles BOM-less UTF-8 and this file exists to be opened in Excel.

The warning covers THREE paths, not the two the plan named. Private Copy was the one nobody
would predict: it keeps every measurement editable but strips each page's scale with the other
private data, so the copy reads in paper inches - looking fine and being silently wrong.

**Unverified:** nothing outstanding for this release. The website is still a release behind -
the Takeoff panel card is there from 1.0.17.0, but nothing mentions the CSV export yet.

**Next:** crash recovery, designed and planned 2026-12-08, shipping ALONE. Spec at
`docs/superpowers/specs/2026-12-08-crash-recovery-design.md`, plan at
`docs/superpowers/plans/2026-12-08-crash-recovery.md`. Kev approved both.


### 2026-12-08 — IDEA, not scheduled: compare two drawings

Came out of the recovery design (Kev, while deciding that a recovered file must not overwrite
its original): if you keep both, you want to see what is different.

**A PDF has no lines**, so "numbered rows showing what differs" - the way you diff a text file -
has nothing to number on a drawing. Three different features hide under the word "compare":

- **Pixel compare.** Render both pages and highlight where they differ. Works on anything.
  Also flags noise: a re-saved PDF can light up regions through compression alone. Says WHERE,
  never WHAT.
- **Text compare.** Extract the words and diff them; numbered rows work. Right for a quote or
  a contract, useless for a drawing where the difference is a measurement line.
- **Annotation compare.** Compare what JustPages itself put there - measurements, names, pins,
  stamps. Precise and nameable: "this copy has 'kitchen floor' 24'-0" and 11 others the
  original does not."

**For the recovery case the answer is annotation compare, and it is cheap** - `takeoff_rows`
and `group_takeoff` already exist, so "what is in this one that is not in that one" is a small
addition. Folded into the recovery increment if Kev wants it.

**The full feature - pick any two PDFs, side by side, synced scrolling, visual highlights - is
its own project**, bigger than the whole recovery increment: a second viewer, a synchronised
scroll and zoom model, a diff renderer, a results panel. It wants its own brainstorm.

Worth doing eventually on its own merits, not just for recovery: "what changed between Rev A
and Rev B" is a question every builder on site asks, and nothing cheap answers it well. It fits
the construction story the Store listing now leads with.


### 2026-12-08 — DECIDED: crash recovery is the next increment, after Increment 3 ships

Kev asked what happens if the app dies mid-takeoff. Checked: **there is no autosave and no crash
recovery at all.** No timer, nothing written anywhere. A crash loses every change since the last
Ctrl+S - measurements, calibration, and the in-memory undo history with them.

This did not matter much before. Highlighting a few things and saving is a short loop. MEASURING
is the first feature in this app where someone spends an hour before it occurs to them to save,
and they are standing on a site while they do it.

What IS safe: once a drawing has been saved even once, the whole takeoff lives inside the PDF -
scale, markers, names. The exposure is only ever unsaved work.

**The shape to build (next increment, its own release):** a recovery copy, the way Word does it.
While the document is dirty, write the whole thing every few minutes to
`%LOCALAPPDATA%\JustPages\recovery\`. On next launch, offer to open any recovery file found.
Delete it on a clean save or a clean close.

- **It must NEVER write to the user's original file.** Autosaving over a client's drawing would
  be a worse bug than the one it fixes. `_protect_original` exists for a reason.
- The care needed: serialising a 120-page set is not instant, and doing it on the UI thread would
  stutter the app every few minutes. It wants to run on idle and skip while an edit is in flight.
- Ship it ALONE. It is file-writing code - the category where a bug costs someone real work - so
  it deserves a version where it is the only thing that changed. Same reasoning as parking the
  PyMuPDF 2.x move.


### 2026-12-08 — 1.0.17.0 IS LIVE, and the listing was read back off the public page

Certification passed overnight. The four listing sections were then read off the PUBLIC Store
page, not the console, because this listing has silently discarded a save twice:

- All five What's new lines are published verbatim.
- Features 18, 19 and 20 are live, and feature 16 carries the reworded per-page-scale text.
- The `(new, add it)` instruction text that shipped by accident in 1.0.14.0 is gone.
- Additional licence terms do NOT appear on the apps.microsoft.com page at all — that field
  surfaces only inside the Store app. Confirmed present in Partner Center instead. Do not
  re-investigate this as a missing-save.

### 2026-12-07 — 1.0.17.0 SUBMITTED. Increment 2 of the takeoff work, and a stale certification note

**What shipped into certification.** Takeoff Increment 2, all five tasks:
- The machine marker moved OFF annotation `Subject` onto a private key `JustPagesMeasure`, so
  other PDF readers show the human label instead of `JP1|m|3f2a1b9c|`. Files from 1.0.15/1.0.16
  keep working; `refresh_measurement_labels` migrates an old marker into the label it carried the
  first time it touches a measurement.
- A measurement now has a NAME. One prompt after you accept it, pre-filled with the last name
  used. Names print on the sheet above the figure, behind `Construction > Show Names on
  Measurements`. Cancel on that prompt means "no name", never "discard" - the line is already
  accepted by then.
- `takeoff_rows` + `group_takeoff`: totals by name, kind and unit. A length is never added to an
  area, feet are never added to millimetres, and "Unlabelled" sorts last.
- `View > Takeoff` (F9) shows it, and says what it cannot vouch for: pre-labelling measurements,
  and uncalibrated pages whose figures are PAPER inches.

**Verified, meaning someone watched it happen:** 127 logic cases green; five-point manual pass on
a real file (save, reopen, drag an end handle, read the comment list in Edge, open a 1.0.15/16
drawing); the panel driven on a generated 120-page / 600-measurement set without stalling; and the
same five features clicked again in the BUILT exe before upload, not just from source.

**Unverified:** that 1.0.17.0 passes certification. "Open with" (1.0.9.0) still never checked.

**The real find was in Partner Center, not the app.** The Certification notes - product-level,
under Supplemental info, carried silently from submission to submission - still told reviewers
JustPages is "free to read one document at a time" and that the unlock "enables opening several
documents at once". That model died on 2026-11-05. The live Additional licence terms had said the
opposite for a month. Nothing in the submission flow surfaces that field; you only see it if you
open it. Corrected in submission 22, together with test steps still calling exporting "new in this
version" (that was 1.0.9.0). **Add the certification notes to what step 5 of the checklist makes
you re-read.**

Two record corrections, both from reading Partner Center rather than trusting our own copy:
- The AGPL Additional licence terms have been LIVE since 1.0.16.0; the canonical listing file
  still carried a bold "NOT YET ENTERED". Cleared.
- The What's new for 1.0.14.0-1.0.16.0 was never recorded anywhere - typed straight into the
  console each time. 1.0.16.0's has now been read off the live submission and written down;
  1.0.14.0's is gone, overwritten in place.

**Product features are at 20, which is Partner Center's maximum.** Increment 3 cannot add one
without retiring one.

**Release mechanics that went right and are worth repeating:** built on the laptop (not
files-on-demand, so no placeholder race); committed the feature work BEFORE building, then
committed the version bump separately, then tagged - so `v1.0.17.0` points at the source that
actually built the package; read every edited listing field back after a full page reload.

**Open:** confirm 1.0.17.0 passes and goes live. Make `build-msix.ps1` throw instead of falling
back to PATH `python` - safe now, the desktop was confirmed to have the pinned interpreter on
2026-12-06. Then Increment 3: CSV export and the flatten warning.


### 2026-12-05 — the desktop now matches the pin, and the PyMuPDF 2.x question is parked

**Both outstanding desktop-only items from 2026-12-03 are closed.**
- `%LOCALAPPDATA%\Programs\Python\Python312\python.exe` DOES exist on the desktop
  (Python 3.12.10). So making `build-msix.ps1` throw instead of silently falling back to PATH
  `python` is now safe to do — it will not stop the desktop building. Still to do.
- `pip install -r requirements.txt` run on that interpreter by FULL PATH (not `python`, which is
  how this went wrong the first time). The desktop moved PyMuPDF 2.1 -> 1.28.0,
  PySide6 6.12.0 -> 6.11.1, numpy 2.5.5 -> 2.5.3. Both machines now match the pin, so a build
  from either produces the same binary. `test_logic.py` passes on the downgraded set.

**Four packages on the desktop are now broken, and none of them are JustPages'.** pip warned that
`pymupdf4llm 2.1`, `pymupdf-layout 2.1`, `pyside6-pdf 6.12.0.140` and `pyside6-webengine
6.12.0.140` all pin the versions we just downgraded. JustPages imports only `fitz`, `QtCore`,
`QtGui`, `QtWidgets`, `QtPrintSupport` and `QtNetwork`, so it is unaffected — but any OTHER
project on that machine using those four is broken until they are reinstalled. The clean long-term
answer is a dedicated virtualenv for JustPages builds; not done, not urgent.

**FOLLOW-UP, deliberately parked: move to PyMuPDF 2.x and PySide6 6.12, as its own release.**
Do it ALONE — not bundled with features. Why it is worth doing eventually:
- The package customers are running IS the 2.1 set (1.0.14.0 was built on the desktop with
  PyMuPDF 2.1 / numpy 2.5.5 and has been live without complaint), so 1.28.0 is now arguably the
  less field-tested of the two.
- PySide6 6.12 carries real bug fixes, and the direction of travel only goes one way.
Why it is not a version bump:
- **PyMuPDF 2.x deprecates `import fitz` in favour of `import pymupdf`,** with a FutureWarning on
  every launch. `main.py` uses `fitz` throughout, so this is a rename across the whole file. It
  wants its own commit, its own full manual pass and its own release.
- Both versions wrap the SAME MuPDF 1.28.6 engine, so nothing in CLAUDE.md's rendering, redaction
  or annotation notes changes either way. The upgrade buys no PDF behaviour — which is exactly
  why it must not be smuggled in alongside features that do.


### 2026-12-05 — 1.0.16.0 SUBMITTED. The stuck button was the uploaded package, not the data
- **The fix: remove the package from the submission, then upload it again.** The button went
  blue at once. Everything else tried first had failed - saving every page again, a full machine
  restart, a fresh sign-in, uploading a NEWER package (1.0.16.0) on top of the old one. Only
  removing and re-adding worked. This is now step 8's item 4 in `RELEASE-CHECKLIST.md`, ahead of
  deleting the submission, which would have thrown away all the listing work for nothing.
- Ruled out along the way, worth not re-testing: the account (no banner anywhere, and KORVEX
  Server offered "Start update" normally - its "Update in progress" is an unrelated state), the
  package itself (Validated), missing fields (every section Unchanged/Updated/Complete, two
  desktop screenshots present), and stale browser state (survived a restart).
- 1.0.16.0 is in certification with the full listing: What's new, the description carrying the
  measuring and site-markup bullets with the duplicate bullets removed, the corrected product
  feature 15, the AGPL licence terms, commerce declaration ticked.

**Website updated to match (hackitzlabs.net/apps/justpages-windows/):**
- Version meta 1.0.14.0 -> **1.0.16.0**, last updated 2026-12-05. It had been reading 1.0.8.0 /
  2026-09-20 until yesterday - three releases stale.
- Four feature cards now cover the construction side, which the site had never mentioned despite
  the tools existing for months: "Measure to scale" (now including per-page scale and surviving
  a reopen), "Measure the way you draw" (nudge an end before committing; arrowheads, dots or
  ticks; arrowhead size and line weight independent; colour), and "Site markup".
- Published while 1.0.16.0 is still in certification. If it fails, the page briefly describes two
  features nobody has yet - a two-minute revert, and the rest of the page is true regardless.

**Open:** confirm 1.0.16.0 passes and goes live; read the four listing sections off the public
Store page afterwards (this listing has silently dropped a save twice); then Increment 2 of the
takeoff work - labels and the panel - which has its own plan to write.

### 2026-12-05 — 1.0.15.0 built and prepared, but Partner Center would not let it be submitted
- **The work is done and verified.** Takeoff increment 1 (per-page calibration persisted on the
  page object, pin counter persisted, shape+label pairs that stay consistent) plus Kev's own
  follow-ups: the pending calibrate/measure line with draggable ends, measurement colour, label
  size, line ends (plain / open V / filled triangle / dots / ticks), line weight, and open-V
  arrowheads drawn as GEOMETRY so their size is independent of line weight. 105 logic tests.
  Reviewed by a fresh reviewer; one Critical and six Important findings fixed.
- **`JustPages_1.0.15.0.msix` built and human-verified**, uploaded, Validated by Partner Center,
  everything in submission 21 saved: What's new, the description (with measuring and site-markup
  bullets, and two duplicate bullets removed), product feature 15 corrected, the AGPL licence
  terms, the commerce declaration.
- **Submit for certification stayed greyed out.** Every section read Unchanged / Updated /
  Complete / Validated, no field error anywhere, the privacy-policy complaint cleared when the
  Properties page was saved, and the button still carried its disabled class through full
  reloads, re-saves and a fresh sign-in.
- **Most likely cause: two sessions editing the same submission at once.** The assistant was in
  Partner Center at the same time as Kev, both saving pages. **Do not do this again** - one
  person in a submission at a time. The diagnosis ladder is now step 8 of
  `RELEASE-CHECKLIST.md`.
- Kev's plan: build **1.0.16.0** and upload that, which also sidesteps any state tied to the
  1.0.15.0 package.

**What this means for the AGPL obligation:** `v1.0.15.0` may end up tagged in the repo for source
that never shipped. That is harmless - the obligation is that every SHIPPED build has matching
published source, not that every tag ships. **1.0.16.0 needs its own commit, tag and push before
or alongside its submission**, exactly like any other release.

**Also fixed on the way through, worth remembering:**
- Product feature 15 was live reading `(new, add it) -> Print preview - ...`: instruction text
  pasted in with the copy when 1.0.14.0 shipped. Public for days. Hand over the exact field value
  and nothing else, and read fields back after saving.
- The live Store description had duplicate bullets (two Print lines, "Open as many documents"
  twice) from earlier hand edits. Cleaned up in submission 21.
- The hackitzlabs.net app page said **version 1.0.8.0, last updated 2026-09-20** - three releases
  stale - and named none of the construction tools, which had existed for months. Fixed: version
  meta set to 1.0.14.0 and two feature cards added ("Measure to scale", "Site markup"). The
  per-page calibration and arrowhead wording is deliberately NOT on the site yet, because it is
  not live; add it when the Store update lands.

### 2026-12-03 — 1.0.14.0 went LIVE, and submission 20 carries the AGPL licence terms
- **1.0.14.0 is live in the Store.** Verified the live public listing renders the new
  licence-model copy: the unlimited-windows bullet, the print-preview bullet, the rewritten
  pricing block and "That is the only thing it unlocks" are all present, with no trace of the
  old "one document at a time" wording. "What's new" does NOT render on the apps.microsoft.com
  web page at all — Microsoft only shows it in the Store app — but Partner Center confirms the
  field holds the right 518 characters.
- **Submission 20 created and submitted — listing only, package unchanged.** The Additional
  license terms now carry the AGPL grant, the source URL and the trademark reservation; 1,570
  characters, re-read after a full page reload before submitting, since this listing has
  silently dropped a save twice. Status: In certification, pre-processing.
- **Where the field actually lives:** Store listings > English (United States) > Additional
  information — NOT under Properties. Earlier notes in this handoff said Properties; they were
  wrong. Properties holds the privacy/website/support URLs and the product declarations.
- Brand rule applied: the drafted terms said "Kevin Covey, trading as HackitzLabs"; the
  BRAND-STATUS block at the top of this file forbids a legal-entity name in customer-facing
  copy, so the live text says "trademarks of HackitzLabs". **The repo copies still carry the
  personal name** — `main.py`'s copyright line and the README trademark paragraph. That is
  normal and arguably correct for a copyright notice, but it is an inconsistency worth a
  decision rather than a drift.
- With this, the AGPL work is complete end to end: source public and tagged, licence notices in
  the app, About box showing the licence and source link, README explaining it, and the Store
  terms telling customers where the source is.

### 2026-12-03 — requirements.txt installed and pushed; MSIX archive moved out of Nextcloud
- `pip install -r requirements.txt` on the laptop's BUILD interpreter: every pin already
  satisfied, nothing changed. The laptop is now the reference environment and the pin
  describes it exactly. **The desktop has NOT been done** — it is still on PyMuPDF 2.1 and
  will actually move when the same command is run there.
- Pin + checklist committed (`9331b6e`) and pushed to the public repo.
- **16 old MSIX files moved out of the sync root** to `D:\builds\JustPages-msix-archive` on
  the LAPTOP, leaving only `JustPages_1.0.14.0.msix` (189 MB) in `dist\`. Nothing deleted.
  Note this propagated: moving files out of a Nextcloud folder is a delete to Nextcloud, so
  the old packages are gone from the server and from the desktop's copy too. The archive
  exists only on the laptop's `D:\builds\`.

**Still open:**
- `build-msix.ps1` silently falls back to PATH `python` when
  `%LOCALAPPDATA%\Programs\Python\Python312\python.exe` is missing. Making it throw is the
  right fix, but check the desktop HAS Python at that path first — otherwise the change
  stops the desktop building instead of merely warning.
- Store Additional license terms still lack the AGPL grant and source URL. Blocked until
  1.0.14.0 leaves certification. Text is ready in `Store Listing\Microsoft Store Listing.md`.
- Run `pip install -r requirements.txt` on the DESKTOP's build interpreter so both machines
  match.

### 2026-12-03 — requirements.txt pinned. And the real cause of the build divergence found
- **The two machines were never the whole story. There are two Pythons.** `build-msix.ps1`
  line 23 (and `build.bat`) prefer
  `%LOCALAPPDATA%\Programs\Python\Python312\python.exe` and fall back to PATH `python`
  only if that is missing. So `pip freeze` in a PowerShell window can describe an
  interpreter the build never touches, and `pip install -r requirements.txt` run the obvious
  way can install into the wrong one and change nothing about the package.
- Machine identification, for future reference: **laptop = `C:\Users\hacki`,
  desktop = `C:\Users\hackit`.** One letter apart. The laptop's build interpreter is
  Python 3.12.10.
- Measured on the laptop's build interpreter: PyMuPDF 1.28.0, PySide6 6.11.1 (+ Addons,
  Essentials, shiboken6), pdf2docx 0.5.13, python-docx 1.2.0, numpy 2.5.3,
  opencv-python-headless 5.0.0.93, fonttools 4.65.0, pillow 12.3.0.
- The shipped 1.0.14.0 payload carries `numpy-2.5.5.dist-info`, proving it was built on the
  desktop with the other set (PyMuPDF 2.1 / PySide6 6.12).
- **Kev chose to pin to the 1.28.0 set**, not the 2.1 set that is in certification. Reason:
  1.28.0 is what the app was developed and tested on and what CLAUDE.md's rendering,
  redaction and annotation notes describe. PyMuPDF 2.x wraps the same MuPDF 1.28.6 engine,
  so it buys nothing worth the uncertainty.
- **Consequence to remember: the live 1.0.14.0 package does NOT match the pin.** The first
  build made after `pip install -r requirements.txt` will differ from what is in the Store.
  That is intended. Expect 1.0.15.0 to be the first build the pin actually describes, and
  run the full checklist on it rather than treating it as a routine release.
- `requirements.txt` now carries exact `==` pins plus a header explaining all of the above,
  including the install command that targets the build interpreter.

**Worth doing, not done:** `build-msix.ps1`'s silent fallback to PATH `python` is the
mechanism that let this happen unnoticed. Making it fail loudly when the expected
interpreter is missing — rather than quietly building with a different one — would turn a
silent divergence into an obvious error. One `throw` instead of one fallback.

**Also noted, not done:** `dist\` is **2.4 GB with 17 MSIX files** going back to
`JustPages_0.9.4.0.msix` (August), all inside the Nextcloud sync root and all re-syncing on
every build. This is very likely the real engine behind the pack failures that
"pause Nextcloud sync" and "always keep on this device" have been patching around. Moving
the archive to `D:\builds\` and keeping only the current MSIX would reclaim the space on
both machines and remove most of the sync pressure.

### 2026-12-03 — SOURCE IS PUBLIC. https://github.com/hackitz/JustPages
- Public repo created, `main` pushed (3 commits, 10.59 MiB), tag **`v1.0.14.0`** pushed.
  Verified on github.com: visibility Public, GitHub detects the licence as **AGPL-3.0**,
  `LICENSE` present, README licence section present, 1 tag.
- The AGPL obligation is now live and ongoing: **every future Store build gets its source
  pushed and tagged to match the version** (`v1.0.15.0`, and so on) BEFORE or alongside the
  submission. Build scripts count as Corresponding Source — `JustPages.spec` and
  `build-msix.ps1` are both in the repo.
- Pre-push secret sweep, clean: the only key in the source is `_RECORD_KEY`, the HMAC that makes
  `license.json` tamper-evident. The code's own comment already says it is not a secret and ships
  inside the app. The Payhip product secret lives in the Cloudflare Worker and never touches the
  client. Publishing lowered the effort to forge a licence record from "unpack the MSIX" to
  "read the repo" — a difference of convenience, not of kind. No change needed.
- Branch renamed `master` -> `main` to match his other repos.

**The one thing left, and it is BLOCKED:** the Store's Additional license terms still carry the
11-05 text with no AGPL grant and no source URL. The new text is ready in
`Store Listing\Microsoft Store Listing.md`. It cannot be entered while 1.0.14.0 sits in
certification — a submission in certification is locked. Enter it the moment 1.0.14.0 goes live
(Update -> Properties -> Additional license terms -> Submit), or in the next release's
submission, whichever comes first. Until then the Store listing does not mention that JustPages
is free software, which is a gap in the AGPL paperwork, not in the licence itself.

### 2026-12-03 — DECISION: JustPages goes AGPL-3.0. The PyMuPDF question is closed
- Artifex never replied to the 2026-09-24 enquiry and publishes no price. Their licensing page
  says plainly: if you cannot meet the AGPL, a commercial licence is required. A paid
  closed-source app cannot meet the AGPL. So the choice was buy a licence nobody will quote,
  rewrite the PDF layer, or publish the source. **Kev chose to publish the source.**
- Re-engineering was costed from the code, not guessed: **218 `fitz.` references**, every
  annotation type, `apply_redactions` (the Edit Text implementation), all six form-widget types,
  encryption, TOC, links, pixmaps, fonts, `update_textbox`. And `pdf2docx` declares
  `Requires-Dist: PyMuPDF>=1.26.7` (read from the wheel metadata), so Word export dies with it.
  Months of work for a less capable app. Rejected.
- **Done this session, all on disk, nothing published yet:**
  - `LICENSE` — full AGPL-3.0 text, taken from PyMuPDF's own wheel so it is the exact text
    Artifex ships.
  - `main.py` — AGPL notice in the module docstring; new `SOURCE_URL` constant beside
    `APP_VERSION`; `show_about()` now shows the licence and the source link. Syntax checked
    with `ast.parse`; NOT run and NOT built.
  - `README.md` — a Licence section explaining why AGPL, what it means for users, that the
    $4.99 licence buys the maintained build rather than permission, the corresponding-source
    rule, a third-party licence table, and the trademark reservation.
  - `CLAUDE.md` — a new top section recording the decision so no future chat proposes closing
    the source again.
  - `Store Listing\Microsoft Store Listing.md` — new Additional license terms carrying the AGPL
    grant and source URL; the 11-05 text archived below it.
- **`SOURCE_URL` is a guess: `https://github.com/hackitz/JustPages`.** The repo does not
  exist yet. The local repo has a commit (`61fefea`, branch `master`) but **no remote** — nothing
  has been pushed. If Kev names it differently, one line in `main.py` changes.
- **Order matters: the repo must be public and tagged BEFORE the Store terms go live.** Those
  terms promise source at a URL; the promise has to be true the moment anyone can read it.
- **Open question before announcing:** the Microsoft Store's Standard Application License Terms
  restrict redistribution in ways the GPL family forbids. The escape hatch is supplying your own
  terms in the Additional license terms field, which is what the new text does. Worth confirming.

### 2026-12-01 — Payhip download-instructions PDF uploaded
- Kev uploaded the corrected `JustPages-Download-Instructions-HackitzLabs.pdf` to Payhip. Buyers now
  get the version with the HackitzLabs footer and Author metadata, step 5, and the
  "PDF Reader and Editor" subtitle. The entries below listing this as outstanding are now closed.
- Remaining open on this product: PyMuPDF AGPL (Artifex, no reply since 2026-09-24); unpinned
  `requirements.txt`; the 93 `mupdf-devel` files in the package; 1.0.14.0 in certification, listing
  text not yet re-read on the live Store page.

### 2026-12-01 — CORRECTION: this project is NOT under git, and never has been
- The entry below says to "commit the 1.0.14.0 version bump from the laptop". **There is nothing to
  commit.** `git status` on the laptop: `fatal: not a git repository`. The project folder has no
  `.git` and no `.gitignore`. The claim was an assumption, not a check.
- Earlier handoffs referring to Kev committing from the laptop were about his OTHER projects. For
  JustPages for Windows there has never been a repo.
- **What is actually protecting this code:** Nextcloud sync between the two machines, plus manual
  `.bak-YYYY-MM-DD` copies (`CLAUDE.md.bak-2026-11-01`, `CLAUDE.md.bak-2026-11-21`,
  `build-msix.ps1.bak-2026-11-01`, `associate.ps1.bak-2026-11-01`). Sync is replication, not
  history: a bad edit propagates to both machines, and there is no diff between 1.0.12 and 1.0.14.
- The version bump needs no action. `main.py` reads `APP_VERSION = "1.0.14"` and `AppxManifest.xml`
  reads `Version="1.0.14.0"` on the laptop — verified 2026-12-01. Both machines are in step.

### 2026-12-01 — 1.0.14.0 SUBMITTED, in certification
- Package uploaded clean, the five listing fields entered, Product declarations checked, submitted.
  Kev: "from what i saw everything was in place, it's now in certification."
- **Not yet verified.** The fields were read at entry, not re-read after the save. This listing has
  silently discarded a save twice (keywords chips 09-20; What's new 10-07, four attempts). The
  check happens when it goes live: open the live Store page and confirm the What's new, the pricing
  paragraph, features 12/14/15 and the licence terms actually say what we entered.
- This is the first submission whose copy matches the licence model the code has had since
  2026-11-05. 1.0.12.0 sat live for a month telling customers they could open one document at a
  time, which the binary stopped doing weeks ago.
- `RELEASE-CHECKLIST.md` was followed end to end for the first time, and every step that caught
  something was a step added after an earlier failure.

**Open on this product, unchanged by this release:**
- PyMuPDF AGPL — Artifex enquiry sent 2026-09-24, still no reply.
- `requirements.txt` unpinned, so laptop and desktop build different binaries from the same source.
- 93 `_internal\pymupdf\mupdf-devel\` files, pure download weight; excludable in `JustPages.spec`.
- The corrected `JustPages-Download-Instructions-HackitzLabs.pdf` is committed here but **has still
  not been uploaded to Payhip**. Customers are still being handed the old one.
- The 1.0.14.0 version bump was made on the desktop, which has no git. Commit it from the laptop.

### 2026-12-01 — 1.0.13.0 rejected on version collision; 1.0.14.0 built. Nextcloud layout finally pinned down
- **Partner Center refused the 1.0.13.0 upload**: "two packages with the full name
  HackitzLabs.JustPages_1.0.13.0_X64_ which have different contents". A 1.0.13.0 package already
  existed in the app's history, and the desktop build differs from it (PyMuPDF 2.1 vs the laptop's
  1.28 binding). **This is what `-NoBump` costs.** Partner Center never forgets a version number,
  even from a submission that was never published. Treat `-NoBump` as a local-testing flag only —
  anything that may reach the Store gets a real bump.
- **Rebuilt on the desktop with a plain `.\build-msix.ps1`** (no `-NoBump`), which bumped to
  **1.0.14.0**, wrote it into `AppxManifest.xml` and synced `APP_VERSION = "1.0.14"` in `main.py`.
  Pack succeeded: `dist\JustPages_1.0.14.0.msix`, 188.8 MB.
- The 1.0.13.0 copy in `Store Listing\Microsoft Store Listing.md` needed no change — the What's new
  text deliberately carries no version number. That convention just paid for itself.
- **The version bump edits `main.py` on the desktop, where Kev has no git.** It reaches the laptop
  by Nextcloud and must be committed from there. A lost version bump is a confusing bug later.

**Nextcloud on the desktop (`hackitz-alien`) — settled, do not re-investigate:**
- The client syncs **`D:\Kevin\Nextcloud`**. **`D:\Nextcloud` is a Junction pointing at it**
  (confirmed by `Get-Item`). Both paths reach the same files. That junction is exactly what lets
  `D:\Nextcloud\0-Apps i'm working on\...` work identically on the laptop and the desktop.
- The client's settings screen shows the real target, `D:\Kevin\Nextcloud`, which reads as wrong
  and nearly triggered a remove-and-re-add of the sync connection. **Nothing is misconfigured.**
  Removing a sync connection on this volume of data means a full re-scan and invites conflict
  copies. Do not do it.
- The client has no way to edit a sync connection's local folder; remove-and-re-add is the only
  route. Correct, and another reason not to go near it without cause.
- **The desktop runs Nextcloud in Virtual Files (files-on-demand) mode.** Files can sit as
  placeholders and hydrate only when something opens them. For a build tree that is a real hazard:
  PyInstaller and makeappx walk thousands of files fast, and an unhydrated placeholder looks like a
  missing or truncated file.
- **This is a better explanation of the 11-30 pack failure than the one in that entry.** We blamed
  a sync race writing files; files-on-demand gives the identical symptom — makeappx saw 332 files
  and no `Assets` folder, which is what unhydrated Assets placeholders would look like.
- **Fix: right-click the project folder in Explorer > "Always keep on this device"** before
  building, on `0-Apps i'm working on` (47 GB) or just `Windows apps\pdf`. With that pinned,
  "pause Nextcloud sync" in the release checklist becomes belt-and-braces rather than load-bearing.

**Still to do:** upload `dist\JustPages_1.0.14.0.msix`, make the five listing fields match the new
licence model (What's new, Description, Product features 12/14/15, Additional license terms), check
the Product declarations commerce box, submit.

### 2026-12-01 — 1.0.13.0 built AND verified as a package, on the desktop
- First release in this project's recent history where a human clicked the **built** app before it
  went anywhere near Partner Center. The checklist worked.
- **Built on the DESKTOP** (`C:\Users\hackit`), `-NoBump`, so it stayed **1.0.13.0** — the version
  the 11-30 failed pack had already claimed and never shipped. Log clean end to end,
  "Package creation succeeded", `dist\JustPages_1.0.13.0.msix`.
- **The desktop's libraries are NOT the laptop's**, and `requirements.txt` is unpinned
  (`PyMuPDF>=1.26`, `PySide6>=6.6`), so the two machines build different packages from identical
  source. Desktop: **PyMuPDF 2.1 / PySide6 6.12 / numpy 2.5.5**.
  **The 2.x is a renumbering of the Python binding only — it wraps MuPDF 1.28.6**, the same engine
  the laptop's PyMuPDF 1.28 uses, so the rendering/redaction/annotation traps in `CLAUDE.md` still
  describe reality. The real risk was Python-level API drift, above all `import fitz`, which PyMuPDF
  has been deprecating.
- **Kev ran the built exe on the desktop and all five checks passed:** print preview + the tab-bar
  Print button; a second PDF opening in its own window with no prompt; highlight and a
  signature/text box (image stamps + FreeText); Edit Text (the redaction path); save, close, reopen.
  So `fitz` still resolves under PyMuPDF 2.1 and nothing visible regressed.
- **Worth doing: pin `requirements.txt`** to the versions that actually shipped. Unpinned ranges are
  why two machines produce different binaries, and a customer-visible difference would depend on
  which machine happened to build.
- The package also carries **93 files under `_internal\pymupdf\mupdf-devel\`** (C headers and
  .lib files) that newer PyMuPDF ships. Harmless but pure download weight for customers; excludable
  in `JustPages.spec`.
- **Still to do before this ships:** the Store listing in Partner Center still describes the OLD
  licence rule (one document at a time). The rewritten copy — reading free and unlimited, tabs as
  the licensed feature, plus print preview — is ready in
  `Store Listing\Microsoft Store Listing.md`.

### 2026-11-30 — RELEASE-CHECKLIST.md added; CLAUDE.md points at it
- Eight steps, cheapest check first: run from source → `python test_logic.py` → **pause Nextcloud
  sync** → build → **run the BUILT exe** → make the listing match the package → commerce declaration
  → upload and submit → log it.
- Each step names the release it exists because of, so nobody trims it as bureaucracy: the 09-19
  commerce-box certification failure, 1.0.9.0's untested PyInstaller bundle, 1.0.11.0 reaching
  certification unclicked, the 11-30 makeappx/Nextcloud race, and the two silent Partner Center save
  failures (keywords 09-20, What's new 10-07).
- The rule it ends on: **verified means someone watched it happen**; anything else is logged UNVERIFIED.
- `CLAUDE.md` now points at it above the Build section.

### 2026-11-30 — two long-open items closed, and a logic test file added
- **"Open with" WORKS** — Kev checked it in Explorer. Open since 1.0.9.0 (2026-09-20) and deliberately
  kept out of every listing because it had never been verified. **It can now be mentioned in copy.**
- **The Payhip deliverable is the corrected one.** Kev downloaded his own product from Payhip and sent
  it here; read in the sandbox: author `HackitzLabs`, footer "JustPages by HackitzLabs", and **step 5
  ("Open Help > Unlock JustPages and enter the licence key from your receipt") is present.** That
  closes the 09-24 item — buyers do get the right instructions.
- **Fixed in that PDF:** the header still said "A Simple PDF Reader", which contradicted the Store name
  since the 10-26 rename. Now reads **"PDF Reader and Editor"** — same DejaVu Sans 15pt, white, same
  baseline, banner untouched; both Store links and step 5 verified afterwards. Written back to this
  folder (1,485,540 bytes). **Kev still has to upload this version to Payhip.**
- **`test_logic.py` added at the project root — the first committed tests this project has had.**
  Plain Python, no pytest, no Qt window, and it never touches `license.json`, `settings.json` or the
  registry: the licence cases swap `load_license` in memory and restore it in a `finally`. **Kev ran
  it: all passed.**
  - Covers: `_phone_number` / `_email_address` (including the invoice strings that must NOT offer to
    dial — `INVOICE # 1561`, `2,013.00`, `30/09/2026`, the HST number), `parse_page_range` (reversed,
    clamped, duplicates, junk, zero/negative), `_numbered_paths` (including zero-padding at 10+ pages),
    `maps_provider` fallback, `_sign` (deterministic, ignores an existing sig, tamper changes it), and
    `license_state` at the term boundaries.
  - **Run it before a build:** `python test_logic.py` — exits 1 on failure. Add a case whenever a bug
    turns out to live in a plain function; that is what this file is for.
- `CLAUDE.md` still says "There is no committed test suite. Tests were one-off scripts, run and
  deleted." **That line is now wrong — fix it next time this file is open.**

### 2026-11-30 — print preview, and an optional Print button in the tab bar (source only)
- **Kev: "this app does not support print preview".** That message is Windows' own — preview is
  something the app has to implement, and JustPages never did. It does now.
- **`File ▸ Print Preview…` (Ctrl+Shift+P)** opens `QPrintPreviewDialog`. The import line gained
  `QPrintPreviewDialog`.
- **Preview and Print share one painting routine, `_paint_to_printer(printer, doc, pages,
  announce=True)`**, split out of `print_document`. **Keep it that way** — two code paths would drift
  and preview would stop matching the printed page. It takes `announce` because preview must not pop
  the "couldn't start the print job" / "print failed" boxes: `paintRequested` fires on open and again
  on every zoom, page-layout and orientation change, so anything in there happens repeatedly.
- **`View ▸ Show Print in the tab bar`**, checkable, **default off**, stored as `print_in_tabbar` in
  settings.json and mirrored across windows by `_toggle_print_in_tabbar`, like the other preferences.
  The button is a `QToolButton` set as the tab widget's `Qt.TopRightCorner` corner widget, and
  `on_tab_changed` disables it when no document is open.
- Kev confirmed both from source ("prin preview is there", and he found the View item after looking
  again — it sits directly under Fit Width, between separators). **Not built — UNVERIFIED as a package.**
- **1.0.13.0 now carries three things**, which the drafted What's new does not yet reflect: the licence
  model change (reading free, tabs licensed), print preview, and the tab-bar Print button. The
  What's new in `Store Listing\Microsoft Store Listing.md` needs the two print lines adding before it
  goes into Partner Center.

### 2026-11-05 — the licence gate changed: reading is free, TABS are what you buy (source only)
- **Kev's call.** The old gate refused to open a second document at all while one was open,
  counting tabs across every window. He wants: open as many documents as you like, each in its own
  window, free; a licence buys tabs. It matches his "no paywall on the job the app exists to do"
  rule — reading PDFs is the job.
- **I flagged two things before changing it, and he went ahead:** the paid tier gets materially
  weaker (what was "$4.99 to open a second document" is now a second window), and every
  customer-facing surface still describes the old rule.
- **In `main.py`:**
  - `FREE_DOC_LIMIT` → **`FREE_TABS_LIMIT = 1`** (documents per WINDOW; windows are unlimited).
  - `_documents_open()` and `_gate_new_document()` **deleted**, replaced by `_tabs_unlocked()` and
    `_offer_tabs_licence()`.
  - `open_file` no longer refuses anything:
    `wants_new_window = self._open_in_new_window or not self._tabs_unlocked()`. **No dialog ever
    appears on the reading path.**
  - The licence is offered in exactly one place: turning View ▸ "Open each file in a new window"
    **off** is a request for tabs, so an unlicensed reader gets the offer and the tick is restored
    if they decline. Turning it on is always allowed.
- **Docs corrected in the same pass, deliberately:** `CLAUDE.md`'s licensing section said the gate
  counts documents across windows and that the single-instance handshake is "part of the gate".
  Both were true and are now wrong; left alone, a future session would have "restored" the old
  behaviour. The history is recorded there so nobody re-adds it. The handshake itself is KEPT — it
  is what makes an Explorer open land in a tab for a licensed reader.
- **Kev confirmed it works from source** (2026-11-05, "works"). Still **not built as a package**
  — the next build picks this up and bumps to 1.0.13.0.
- **The copy sweep this creates, none of it done yet.** Everything below still states the old rule:
  - Store listing: description ("Free to read one document at a time"), **Additional licence terms**,
    the short description I wrote on 10-26, and the certification notes.
  - `folder-for-branding\HackitzLabs-HQ\00-HQ\Pricing Statement (canonical copy).md` and
    `Store Listing\Microsoft Store Listing.md` / `Product Description.md`.
  - The live privacy page (section on licence verification) and the website app page.
  - The Payhip product description and the corrected download-instructions PDF (step 5 wording).
  - **The term and price do not change** — only what the licence unlocks. The "never write one-time /
    lifetime / forever over the 2-year licence" rule is untouched.
- Existing buyers: Kev's call is that nothing changes for them — they keep everything and gain tabs.

### 2026-10-26 — renamed in the Store; 1.0.12.0 is LIVE (submission 17)
- Kev wanted the Store title to say the app edits, not just reads. He first reserved
  `JustPages - a simple pdf reader`, which said the opposite; I flagged it and he reserved
  **`JustPages - PDF Reader and Editor`**, which is the one now in use.
- **A rename needs a new package.** Checked Microsoft's docs rather than assuming: the listing's
  Product name can only be set to a reserved name *after* uploading packages that use it, and the
  installed name comes from the manifest. So: manifest edit → rebuild → upload → pick the name.
- **Changed in source:** `AppxManifest.xml` ▸ Properties ▸ `DisplayName` is now
  `JustPages - PDF Reader and Editor` (exact match to the reservation — it must be), and
  `APP_TITLE` in `main.py` is `JustPages — PDF Reader and Editor`.
  **Left deliberately as `JustPages`: `uap:VisualElements DisplayName`** — the Start menu / taskbar
  tile, where 33 characters truncate. The two fields are independent; the Store uses the Properties one.
- **1.0.12.0 built by Kev and published.** Verified in Partner Center: submission 17 is live, Packages
  holds `JustPages_1.0.12.0.msix` (155,576,279 bytes on disk, built 10-26). **No functional change in
  this release — name and listing only.**
- **Listing now live:** short title `Read, edit and sign PDFs` (was a 43-character sentence), and a
  rewritten short description leading with "Read, edit and sign PDFs on Windows…" covering paragraph
  editing, forms, signatures, pages, Bates numbering and export. Long description, price and the
  two-year licence wording untouched.
- **Left wrong, knowingly:** What's new still holds the five 1.0.11.0 lines, so the listing shows those
  release notes again for a rename-only update. Not worth its own submission — put a correct note in
  the next release.
- The three reserved names are now `JustPages` (still shown as "currently in use" on the names page),
  `JustPages— A Simple PDF Reader` (note: no space before the dash) and the one in use.
- I could not read the public Store page: **apps.microsoft.com is blocked for the browser tool**, so
  anything about what a customer sees is Kev's observation, not verified here.

### 2026-10-07 — 1.0.11.0 submitted: submission 16 is in certification
- Kev pasted the What's new himself and submitted. **Read back from Partner Center, not assumed:**
  **submission 16, "Update in certification"**, Packages holds **`JustPages_1.0.11.0.msix`**, and the
  What's new field holds the **five lines** exactly as drafted.
- **The Store will go 1.0.9.0 → 1.0.11.0.** 1.0.10.0 was built on 09-30 and superseded before it
  shipped; `dist\JustPages_1.0.10.0.msix` should never be uploaded.
- Canonical files synced now that the field really holds the text: `Store Listing\Microsoft Store
  Listing.md` carries the 1.0.11.0 note (1.0.10.0 kept below as history, and the save-failure recorded),
  and the status board row plus a dated log line are rewritten.
- **Still unverified, and now in certification:** nothing in 1.0.11.0 has been run by a human. The
  right-click actions and the maps-site setting have only been parsed and unit-checked. If a handler
  throws, it throws in front of customers. Worth running `dist\JustPages\JustPages.exe` and trying
  them before it publishes — a failed certification is recoverable, a bad release is a resubmit.
- **"Open with"** (shipped in 1.0.9.0) is still never verified, and is still in no listing copy.
- **Artifex: the 10-08 decision point is tomorrow.** No reply since the 09-24 enquiry. If nothing
  arrives, the choice is AGPL-publish or chase.

### 2026-10-07 — What's new for 1.0.11.0 would NOT save from the browser; Kev must paste it
- Kev uploaded `JustPages_1.0.11.0.msix` to submission 15 himself. **The What's new field still holds the
  1.0.10.0 two-line note and must be replaced before he submits.**
- **Four attempts failed, all silently.** Set the value with the native setter + input/change events;
  again with focus/blur; again with real keystrokes (click into the field, Ctrl+A, type); and once more
  after his upload finished. Each time the Save button was enabled, the click registered, and after a
  reload the field still read the old text. No validation error on the page — the only "required" strings
  are static help text about screenshots.
- **This is the second time a Partner Center listing field has silently refused a scripted save** (the
  keywords chip control did the same on 2026-09-20). **Treat scripted edits to this listing as unreliable:
  always re-read after saving, and expect to hand the text to Kev.** Plain textareas saved fine on 09-24
  and 09-30, so it is not simply "textareas don't work".
- **Nothing was damaged — verified after the keystroke attempt**, because a stray line once landed in
  Copyright and trademark info (09-20): no stray text in any field, description still 1,941 chars, all 13
  product features intact, keywords untouched.
- **The text Kev needs to paste into Store listings ▸ What's new in this version:**

      Added: right-click selected text to call a phone number, write an email, or look up an address in Maps. JustPages asks before anything opens.
      Added: choose which maps site addresses open in - Google Maps, Bing Maps or OpenStreetMap - under File > Maps site for addresses.
      Added: JustPages reopens in the same place and size you left it.
      Added: JustPages asks before closing a window that still has documents open. You can turn this off under File > Ask before closing with documents open.
      Fixed: a PDF opened in its own window could appear partly off the edge of the screen.

- `Store Listing\Microsoft Store Listing.md` has NOT been updated for 1.0.11.0 yet — do that once the
  field actually holds the new text, so the canonical file never describes something the Store does not.

### 2026-10-07 — 1.0.11.0 built by Kev
- Kev pasted `Done:  dist\JustPages_1.0.11.0.msix`. I did not build and did not watch it.
- Read back from disk: **155,576,239 bytes** (1.0.10.0 was 155,571,964; +4,275 is the new code),
  `AppxManifest.xml` **1.0.11.0**, `APP_VERSION = "1.0.11"`, the docx templates folder is intact with
  no `default-docx-template`, and all of `_fit_on_screen`, `_confirm_close`, `window_rect`,
  `MAPS_PROVIDERS`, `_maps_selection` and `_call_selection` are in the packed source.
- **1.0.11.0 contains everything since 1.0.9.0**: the off-screen window fix, the confirm-before-close
  toggle, the remembered window position, the right-click Call / email / Open in Maps actions, and the
  maps-site choice.
- **Nothing in it has ever been RUN.** Kev tested the 09-30 window fixes from source; the right-click
  actions and the maps setting have only been parsed and unit-checked (recognisers, URL templates).
  Built package not installed. **UNVERIFIED.**
- **Submission 15 still holds `JustPages_1.0.10.0.msix` and the 1.0.10.0 What's new.** Both need
  replacing before it is submitted: the package (Kev uploads) and three more What's new lines.
- `dist\JustPages_1.0.10.0.msix` is now superseded and should not be uploaded.

### 2026-10-06 — the maps site is now the reader's choice (source only)
- Kev asked to choose the map app. **There is no local map app to choose on Windows any more:**
  Microsoft retired the Windows Maps app in July 2025 (checked, not assumed), so `bingmaps:` would
  open nothing on a current PC. Every option therefore opens the reader's default browser.
- **File ▸ "Maps site for addresses"**, an exclusive checkable group: **Google Maps** (default),
  **Bing Maps**, **OpenStreetMap**. Stored as `maps_provider` in settings.json and mirrored across
  open windows by `_set_maps_provider`, like the other File-menu preferences.
- `MAPS_PROVIDERS` / `maps_provider()` live at module level beside the selection recognisers; an
  unknown or missing key falls back to Google rather than failing.
- The context-menu entry now reads **"Open in Bing Maps"** (or whichever is chosen), and the
  confirmation names the site and says the choice lives under File.
- Checked the three URL templates build sane links for a real address, and that a junk stored key
  falls back. `main.py` 371,954 characters, parses. **Not built, not run — UNVERIFIED.**

### 2026-10-06 — window position remembered; right-click actions on selected text (source only)
- **Kev confirmed the 09-30 window fixes work** ("it works"), then asked for the window to remember its
  last position, and for right-click actions on selected text.
- **Remembering the window** (`_save_window_geometry` / `restore_saved_geometry`, beside the other
  settings methods): `window_rect` and `window_maximized` in settings.json.
  - Saves the **frame position with the client size** — mixing frame and client coordinates is what
    makes a remembered window creep down by a title bar on every launch. Do not "simplify" it.
  - A maximized window writes only the flag and leaves the stored rect alone, so un-maximizing after a
    restore gives back the size the user last chose.
  - **Written by merging into the file on disk**, not by `_save_settings`, because every window keeps its
    own settings copy and a plain dump could undo another window's change.
  - **Only the last window to close writes it** (`if not _open_windows:` in `closeEvent`) — a sibling
    would otherwise record its +40 cascade offset as "where the app lives".
  - Restored before `show()` in `main()`, with `_fit_on_screen` after, so a position belonging to a
    monitor that is no longer attached is pulled back onto a real screen. Siblings still cascade.
- **Right-click on a Select Text selection** now also offers, after Copy/Highlight/Underline/Strikethrough:
  - **Call <number>** when the selection is *only* a phone number (`tel:` via QDesktopServices)
  - **Write an email to <address>** when it is *only* an email address (`mailto:`)
  - **Open in Maps** for any other selection up to 200 characters (Google Maps search URL in the browser)
  - All three go through `_ask_before_leaving`, the same contract as `follow_link`: **nothing leaves
    JustPages unasked**. The Maps dialog says plainly that the selected text is sent to Google Maps.
  - Recognisers `_phone_number` / `_email_address` demand the selection be *entirely* that thing — a
    paragraph containing a number is ambiguous. Checked against real strings from Kev's invoice PDF:
    905-555-1234, (905) 555-1234, +1 905 555 1234 and 9055551234 are detected; "INVOICE # 1561",
    "2,013.00", "30/09/2026", the HST number and a street address are not.
  - **Google Maps was my choice, not Kev's** — one string in `_maps_selection` if he prefers Bing.
- `main.py` is 369,506 characters, parses. **Not built, not run — UNVERIFIED.**
- **These are NOT in `dist\JustPages_1.0.10.0.msix`**, which was built on 09-30 before any of this.
  Submission 15 still sits unsubmitted with that package and the 1.0.10.0 What's new.

### 2026-09-30 — submission 15 prepared: What's new entered, declaration verified
- **Kev had already created submission 15 and uploaded `JustPages_1.0.10.0.msix`** (shown as Validated /
  Updated). Found it that way rather than creating it. Draft id `1152921505702015698`.
- **What's new replaced** with the two 1.0.10.0 lines (window could appear off the edge of the screen;
  asks before closing a window with documents open, with the File menu toggle named). Saved, page
  reloaded, re-read: the export notes from 1.0.9.0 are gone and the two new lines are there.
- **Deliberately NOT changed:** the description (1,941 chars) and the 13 product features. Exporting is
  a shipped feature now and the listing already describes it; these two items are fixes, not things to
  sell. Price, term and licence terms untouched as always.
- **Properties ▸ Product declarations: the commerce box is ticked in 15.** Verified on screen.
- **Certification notes left alone**: the existing GENERAL TEST STEPS already cover launching and opening
  a PDF, which exercises both fixes. Nothing a tester needs to be told.
- **Canonical file synced:** `Store Listing\Microsoft Store Listing.md` now carries the 1.0.10.0 note,
  with the 1.0.9.0 note kept below it as history.
- **Left for Kev: press Submit.** Nothing was submitted from this chat.

### 2026-09-30 — 1.0.10.0 built by Kev
- Kev pasted: `Done:  dist\JustPages_1.0.10.0.msix`. I did not build and did not watch the build.
- Read back from disk afterwards: the package is **155,571,964 bytes** (1.0.9.0 was 155,570,239 — the
  +1,725 is the two fixes), `AppxManifest.xml` `Identity` is **1.0.10.0**, `main.py` has
  `APP_VERSION = "1.0.10"`, so the script's two-file sync worked. `_fit_on_screen` and `_confirm_close`
  are both still in the packed source.
- The python-docx template delete held: `_internal\docx\templates` has `default.docx` and no
  `default-docx-template` folder, which is why makeappx accepted the package.
- **The package itself is UNVERIFIED** — not installed, not run. Kev tested both fixes from source only.
- **Next: submission 15.** Create it from live 14, upload `dist\JustPages_1.0.10.0.msix` in Packages,
  add a What's new line, and confirm **Properties ▸ Product declarations ▸ "allows purchases outside the
  Store commerce system"** is still ticked. Nothing else in the listing changes — these are two fixes,
  not features.

### 2026-09-30 — new windows opened off-screen; confirm-before-close added (source only)
- **Kev: a PDF opened in a new window landed half off the left of the laptop screen with no title bar**,
  and only dragging it a millimetre snapped it back. Screenshot confirmed negative x AND negative y.
  He runs two monitors; the window appears on the laptop screen.
- **Cause, two things stacking.** The app never saved or restored window geometry, so this is placement
  at creation: `MainWindow.__init__` fixes the size at 1100x800 before Qt knows which monitor the window
  will land on (with Windows scaling that can be taller than the laptop screen), and `_spawn_window`
  positioned the new window at parent + 40,40 — an offset taken from whichever monitor the PARENT is on.
  Nothing ever checked the result against a real screen.
- **Fix — new module-level helper `_fit_on_screen(win, near=None)`**, placed just above `class MainWindow`:
  picks the screen the parent window is on (falling back to the window's own, then the primary), shrinks
  the window if it exceeds that screen's `availableGeometry` allowing for frame chrome, then clamps the
  frame back inside. **It must be called AFTER `show()`** — frame margins are unknown before that.
  Called in `_spawn_window` (`near=self`) and in `main()` for the first window.
  Note for later: `win.x()/y()` is the FRAME's top-left for a window, which is what `move()` sets.
- **Also added, at Kev's request: a confirm prompt when closing a window that still holds documents.**
  `closeEvent` counts `self.tabs.count()` and asks "<n> document(s) still open. Close this window?" with
  Close/Cancel, **Cancel as the default button**, before the existing unsaved-changes prompts. Per window,
  so closing one of two windows asks only about that one.
  - Made a toggle rather than forced: **File ▸ "Ask before closing with documents open"**, checkable,
    **default on**, stored as `confirm_close` in settings.json and mirrored across open windows by
    `_toggle_confirm_close`, exactly like `open_in_new_window`.
- **Kev tested both from source: "it's good".** `main.py` is 364,286 bytes (was 361,209), parses, still
  LF/UTF-8. **Not built and not packaged — UNVERIFIED as a package.** A backup of the previous `main.py`
  sits in the desktop session's scratch area, which does NOT survive the session; the copy of record is
  whatever is on disk.
- **Answered same day: 1.0.9.0 SHIPPED** (Kev, 09-30). Submission 14 published, so the Store now has the
  export batch and the listing copy entered on 09-24. **These two fixes therefore belong to 1.0.10.0.**
  No version needs editing by hand: `build-msix.ps1` bumps the third field, and `[int]9 + 1` gives
  **1.0.10.0**, writing it to `AppxManifest.xml` and `APP_VERSION` in `main.py` (checked in the script,
  not assumed).
- **Now testable, and never has been: "Open with".** 1.0.9.0 is live, so Kev's own Store copy carries the
  manifest entries. Right-click a .png or .epub ▸ Open with — JustPages should be offered. That is the
  09-20 item that could not be checked without installing a package.
- Artifex: still no reply as of 09-30. The two-week mark from the 09-24 enquiry is **2026-10-08**.

### 2026-09-24 — submission 14 listing entered and verified; Kev uploads the package himself
- Kev asked this chat directly to fix/check the Store side before he uploads. **Submission 14 already
  existed as a draft** (created 09-24), with Packages still holding `JustPages_1.0.8.0.msix`.
- **Properties ▸ Product declarations: the third-party commerce box IS ticked in 14.** Read on screen,
  not inferred. That is the 10.8.1 fix.
- **Store listings ▸ en-us, entered and re-read after save (the 09-20 lesson about the chip field):**
  - **What's new** replaced with four export lines (Export To Word/pictures/text; the same formats in
    Save As; page and dpi choices; exports include added marks and unsaved edits). The 1.0.8.0 note is
    gone from the field and preserved in the canonical file.
  - **Description**: one bullet added — `• Export a copy to Word, pictures or plain text` — above
    "Print or save an updated copy". Nothing else touched.
  - **Product features**: 12 → 13, the new line being
    `Export a copy to Word, pictures (PNG or JPG) or plain text`.
  - Verified after a page reload: 13 features, export bullet present, notes start with the Export To
    line and no longer mention Bates numbering.
- **Certification notes** live under **Supplemental info ▸ Additional Testing Information** now, not
  Submission Options. Added an "Exporting (new in this version)" paragraph to GENERAL TEST STEPS
  (Pictures → This page → an image is written; Plain Text writes .txt; Word writes .docx; same formats
  in Save As; main thread with progress + Stop; no network call). Saved, reloaded, 3,921 chars.
  `STORE-CERT-NOTE.txt` in this folder was given the same paragraph (4,412 bytes).
- **"Open with" is deliberately in none of the copy** — listing or certification notes — because it is
  untested as a package. If it works, it can be mentioned next release; if it does not, nothing has to
  be retracted.
- **Canonical file synced:** `Store Listing\Microsoft Store Listing.md` has the new bullet, feature 13
  and the 1.0.9.0 What's new, with the 1.0.8.0 note kept below it as history.
- **The branding handoff was updated**, not left stale: an "UPDATE, same day: sections 2 and 3 are DONE
  — please review, do not redo" block was added at the top, leaving them the Word-export wording review,
  the website page and the 09-20 loose ends (including the banned "one-time" wording live on the privacy
  page).
- **Left for Kev:** upload `dist\JustPages_1.0.9.0.msix` in Packages (14 still holds 1.0.8.0) and press
  Submit. Nothing was submitted from this chat.
- `Store Listing\Product Description.md` is still stale (09-08, old four-verb list). Branding chat owns it.

### 2026-09-24 — the Word export is fine; it was Word's view. Payhip deliverable fixed
- **Kev's "colours off, text not inline with the bullets" is a Word display artefact, not our export.**
  His screenshot shows **Web Layout** view with **Dark Mode** on: Web Layout ignores page-anchored
  positioning (so the numbered circles stack and the panel lands over the text) and Dark Mode recolours
  the page (the navy button looked cyan).
- **Verified, not assumed.** I ran his own `JustPages-Download-Instructions (1).pdf` through the exact
  `export_word` path — baked `_export_copy`, `Converter(stream=...)`, per-page `parse`, same settings,
  PyMuPDF 1.28.2 — and read the resulting `document.xml`:
  - source button fill `#0c47cf` → docx `w:shd` fill `#0c46cf` (one rounding step, invisible)
  - all three graphics anchored `behindDoc="1"`, i.e. behind the text
  - each of 1–4 sits in the **same paragraph** as its line, not in a floating stack
  Rendered outside Word it matches the original. **Nothing to fix; no settings change made.**
- Real but minor pdf2docx limits seen in the render: the number circles sit tight against the first
  letter (no indent gap) and the button label doesn't centre inside its shaded box. Not worth a release.
- `export_word` passes pdf2docx's `default_settings` with only `multi_processing=False`. The ~30 other
  knobs (`min_svg_gap_dx/dy`, `min_svg_w/h`, `clip_image_res_ratio`, `list_not_table`, …) were left
  alone: none addresses colour or z-order, and there is nothing here to tune for.
- **Payhip deliverable fixed** (Kev asked directly; the HQ notes had it as unread since 09-07):
  `JustPages-Download-Instructions-HackitzLabs.pdf` in this folder, 1,487,949 bytes, read back on disk.
  - footer "JustPages by Northern Kreations" → **"JustPages by HackitzLabs"**, same DejaVu Sans 8.5pt,
    same `#64748b`, re-centred on the same baseline
  - the PDF **Author** metadata was also "Northern Kreations" — now HackitzLabs
  - **added step 5: "Open Help > Unlock JustPages and enter the licence key from your receipt."** The
    deliverable walked buyers through installing the FREE app and never mentioned the key they had just
    bought. Row spacing went 31pt → 26pt so five rows fit the existing panel; panel, button, links and
    everything below are untouched, both Store links still resolve.
  - Step 5 says nothing about price or term on purpose — that is canonical copy the branding chat owns.
  - **Kev still has to upload it to Payhip**; the original file is untouched beside it.

### 2026-09-24 — 1.0.8.0 is LIVE; 1.0.9.0's Word export verified in the built package
- **Kev in Partner Center: "version 1.0.8 is live".** Submission 13 passed. 1.0.9.0 now needs its own
  submission (14).
- **Word export works in the built package.** Kev ran `dist\JustPages\JustPages.exe` and exported a
  .docx. That closes the open risk from 09-20: **PyInstaller does bundle pdf2docx, OpenCV and NumPy.**
  His note on quality: "colors are a bit off and alignment is kinda off". That is pdf2docx's own
  parsing, not our code — we have little leverage over it beyond what JustPages adds itself.
- **"Open with" is still UNTESTED, by Kev's choice.** Testing it needs the package installed, and the
  Store copy of 1.0.8.0 (`HackitzLabs.JustPages 1.0.8.0`, verified with `Get-AppxPackage`) holds the
  same package identity, so the loose `dist\JustPages` folder cannot be registered alongside it.
  Uninstalling would also wipe `license.json` and the first-run date, because MSIX app data goes with
  the package — which would reset the trial and drop any real activation. Kev decided to submit and
  check after it publishes: zero downloads, and the app already opens those formats from File ▸ Open.
- **Written for the branding chat:**
  `folder-for-branding\HackitzLabs-HQ\01-Products\JustPages for Windows\BRANDING-HANDOFF 2026-09-24 - JustPages 1.0.9.0 copy.md`
  — what 1.0.9.0 adds, the Store listing / certification note / website page updates it needs, the
  09-20 loose ends to confirm, and a request for honest Word-export wording (it converts simple
  business documents well and complex layouts badly; do not promise fidelity).
- **Status board:** the JustPages row is rewritten to "1.0.8.0 is LIVE" and a dated log line was added
  at the bottom of `00-HQ\PRODUCT-STATUS-BOARD.md`.
- **Before Kev submits 14:** upload `dist\JustPages_1.0.9.0.msix` in Packages, and check that
  **Properties ▸ Product declarations ▸ "allows purchases outside the Store commerce system" is still
  ticked** — that box is the 10.8.1 fix and it failed certification once before.

### 2026-09-24 — PyMuPDF licensing: ask Artifex for a quote first, AGPL held in reserve
- **Word export stays in.** Kev reversed the 09-23 decision once the audit showed pdf2docx is MIT
  and costs size, not a licence. `main.py` is untouched; 1.0.9.0 as built is what ships.
- **Route chosen for PyMuPDF: get a commercial quote from Artifex first.** I drafted an enquiry for
  Kev to send through the form at artifex.com/licensing, from `admin@hackitzlabs.net`. It states the
  scale (one person, USD 4.99 two-year licence, Microsoft Store, desktop only, PyMuPDF bundled in the
  MSIX, no hosted service) and asks five things: cost at this scale; one-off or annual; whether it can
  cover versions already published (first release August 2026) or only future ones; whether there is an
  individual-developer tier; and whether other small apps of his would be covered or priced separately.
- **The AGPL route is prepared but NOT started.** Kev asked to hold it. Nothing was written: there is
  no LICENSE file, no repo, and this folder still has no `.git`. **Do not create any of that without
  Kev saying so** — publishing a release under AGPL cannot be undone for that release.
- What the AGPL route would require, when and if it is chosen: an AGPL-3.0 LICENSE file; complete
  corresponding source for each shipped version (`main.py`, `AppxManifest.xml`, `JustPages.spec`,
  `build-msix.ps1`, `requirements.txt`); a tag per shipped version; the source location told to
  customers in Help ▸ About, the Store listing and Partner Center "Additional licence terms"; and no
  further restrictions, which means a fork with the licence gate removed would be lawful.
  `_RECORD_KEY` (main.py line 261) would become public — it already ships inside the binary, and the
  Worker secret is correctly absent from this folder.
- **Microsoft Store is not an obstacle either way.** The App Developer Agreement (v8.10) §4(i) lets a
  developer supply their own licence terms to customers, §4(b) carves out FOSS-licensed material, and
  §4(c) puts FOSS compliance on the developer. Verified against the live PDF.
- **Decision point set with Kev:** if the quote is affordable, buy it; if it is out of reach or there
  is no reply in about two weeks, publish under AGPL then.
- **Enquiry submitted 2026-09-24** through the form at artifex.com/contact (product: PyMuPDF), not by
  email. So the two-week decision point falls around **2026-10-08**.
- **Kev's call on 1.0.9.0: carry on as planned** — finish testing and submit as submission 14 once 13
  publishes. The licensing position is no worse than the versions already live.
- **Still not done, either way: the app ships no third-party notices at all.** `show_about` names only
  JustPages and HackitzLabs. Qt is LGPL-3.0 and needs attribution, an offer of Qt's source, and a note
  that the user may replace the Qt libraries. PyMuPDF needs a line too, and its wording depends on the
  route, which is why no `main.py` change was made yet.

### 2026-09-23 — decision: Word (.docx) export comes out for now; full dependency licence audit
- Kev decided to drop the Word export option **for now**, to be reconsidered if JustPages earns
  enough to pay for itself. **Logged only — no code was changed in this session, and 1.0.9.0 as
  built still contains Word export.**
- I audited every third-party dependency first, because Kev's rule was "if it breaks a licence or
  requires money, remove it":
  - **PyMuPDF (`fitz`) — AGPL-3.0, or a paid licence from Artifex. This is the only dependency that
    breaks a licence or costs money, and removing Word export does not touch it.** It is the engine
    the entire app runs on. Artifex publishes no prices; third-party estimates for a small
    deployment are roughly $1,500-$5,000, possibly annual. Those are estimates, not official.
  - **pdf2docx — MIT. Free, no obligations.** It pulls python-docx (MIT), OpenCV (Apache-2.0),
    NumPy (BSD) and fonttools (MIT), all permissive. So Word export costs **size, not licence**:
    about 66 MB (1.0.8.0 is 88.8 MB, 1.0.9.0 is 155.6 MB).
  - **PySide6 / Qt 6 — LGPL-3.0.** Free, and fine for a closed-source app, but it carries conditions
    the app does not currently meet: no attribution, no offer of Qt's source, and nothing telling
    users they may replace the Qt libraries. PyInstaller one-folder already covers the
    dynamic-linking condition.
  - **Tesseract — Apache-2.0, not bundled.** `ocr_available()` is `shutil.which("tesseract")` and OCR
    runs through PyMuPDF's `pdfocr_tobytes`. The user installs it. No obligation.
  - **The app ships no third-party notices at all.** `show_about` names only JustPages and
    HackitzLabs. That gap applies to Qt today and would apply to PyMuPDF under either route.
- What a removal would change, when Kev asks for it:
  - `main.py`: File > Export To > Word Document, the .docx branch in Save As, `word_export_available()`,
    the lazy `import pdf2docx` (around line 800) and its progress/Stop dialog.
  - `requirements.txt`: drop `pdf2docx>=0.5.13`.
  - `build-msix.ps1`: the `default-docx-template` delete stops being necessary. Harmless to keep.
  - **Untouched:** Pictures and Plain Text export (pure PyMuPDF, no size cost) and the
    `AppxManifest.xml` "Open with" entries.
  - The package would go back to roughly 89 MB, and it needs a rebuild.
- Nothing customer-facing mentions exporting yet, so no branding handoff is needed for the removal.
- **Still open, for Kev:** PyMuPDF AGPL vs a commercial licence. The options laid out on 09-20:
  buy the Artifex licence; publish the source under AGPL and keep selling; or rewrite onto
  pypdfium2 + pikepdf (weeks, and PDFium has no redaction engine). Not legal advice.

### 2026-09-20 — handoff for a new chat written
- Kev asked for a handoff that assumes the new chat knows nothing. I wrote
  `START-HERE-NEW-CHAT 2026-09-20.md` in this folder. It covers what the app is, Kev's rules,
  version status, what was built, what's left in order, traps and commands.
- Refreshed stale lines, without deleting any history:
  - `CLAUDE.md` "What this is": the size and version paragraph said 1.0.4.0 and 152 KB.
  - The top of `HANDOFF.md` "Current state": added a 09-20 summary and marked the rest as older.

### 2026-09-20 — 1.0.9.0 built; 13 (1.0.8.0) already in certification; cert note file refreshed
- Kev: `Done: dist\JustPages_1.0.9.0.msix`. It is 155,570,239 bytes, up from 88.8 MB for 1.0.8.0.
  pdf2docx's OpenCV/NumPy added about 66 MB, more than my 40 MB guess. Not installed or tested as a package yet.
- Partner Center overview (read today): **submission 13 is "Update in certification"** with 1.0.8.0,
  and it publishes on pass. The website chat uploaded and submitted it and updated the website and
  privacy pages. So 1.0.9.0 **cannot** go into 13. It becomes **submission 14** after 13 publishes.
  Don't cancel 13.
- `STORE-CERT-NOTE.txt` replaced with the live certification notes from HQ
  (`Release\Certification Notes (live 2026-09-20).md`, 3,511 characters), because the old file was 1.0.4.0 text.
- Status board JustPages row rewritten, and a log line added.

### 2026-09-20 — 1.0.9.0 build: makeappx refused a file python-docx brings along
- Kev ran `build-msix.ps1`. PyInstaller worked and the manifest was bumped to 1.0.9.0, then "makeappx pack failed".
- Cause: I found it by listing `dist\JustPages`, not from the makeappx message, which Kev didn't paste.
  python-docx (a pdf2docx dependency) ships an unpacked copy of its template at
  `_internal\docx\templates\default-docx-template\`, and it contains `[Content_Types].xml`.
  That is a reserved name inside an MSIX/OPC package. No other reserved names or overlong paths were in the 1,307 files.
- Fix: `build-msix.ps1` now deletes that folder right after PyInstaller. python-docx only reads
  `templates\default.docx` at runtime (`docx/api.py` `_default_docx_path`), so Word export is unaffected.
- Rebuild with `-NoBump` so it stays 1.0.9.0. **UNVERIFIED until Kev's makeappx run succeeds.**

### 2026-09-20 — Kev confirmed the export batch works from source
- Kev: "everything worked as expected".
  - PNG export: "perfect".
  - Plain text: "ok". Spacing is a little off but follows the PDF's layout.
  - Word: "harsh" on his complex reference PDF, but "perfect" on a work order from his construction business.
    That matches pdf2docx's known limits. Kev: "we are good".
  - Save As to Word gives the same result as Export To.
- Still not in any package. "Open with" (the manifest change) and PyInstaller bundling of pdf2docx/cv2
  can only be checked after the next build is installed. Both are still **UNVERIFIED**.

### 2026-09-20 — export batch: save as Word, pictures and text; more "Open with" types (source only, UNTESTED by Kev)
- Kev asked for "save as like other pdf apps" and for opening other formats. He chose **pdf2docx**
  for Word, accepting roughly +40 MB of package size for OpenCV and NumPy.
- `main.py` (now 361,209 bytes):
  - **File ▸ Export To**, with three items:
    - **Word Document (.docx)**: pdf2docx, with a progress dialog and a Stop button.
    - **Pictures (PNG or JPG)**: choose all pages, this page or a range, at 96, 150 or 300 dpi.
      A multi-page export is saved as name_page1.png and so on, with one warning if any of those
      files already exist.
    - **Plain Text (.txt)**: UTF-8, with a pointer to OCR if the pages have no text.
  - **Save As** now lists the same formats in "Save as type". Picking one of them, or typing
    .docx/.png/.jpg/.txt, exports a copy. The open tab stays a PDF.
  - All exports use a baked copy, so marks and unsaved edits are included.
- `AppxManifest.xml`: "Open with" entries for pictures (png, jpg, jpeg, bmp, gif, tif, tiff, webp)
  and ebooks/XPS (xps, oxps, epub, mobi, fb2, cbz). The app already opened these from File ▸ Open.
  Text and code files and svg were left out on purpose. The .pdf association is unchanged.
- `requirements.txt`: added `pdf2docx>=0.5.13`. Kev must `pip install` it before building, because
  `build-msix.ps1` does not install requirements.
- Tested in the sandbox with PyMuPDF 1.28.2 and PySide6 offscreen:
  - export functions on a 3-page sample with a table, a picture and an annotation
  - every Save As route and both menu commands, through the real MainWindow
  - Stop mid-way leaves no file
  - the source document is left unbaked
  **Not tested on Windows, not built, and not checked that PyInstaller bundles cv2. UNVERIFIED.**
- Not done: Office conversion is logged under Next up. This batch is not in 1.0.8.0, the package
  waiting for submission 13; it needs another build.

### 2026-09-20 — 1.0.8.0 built by Kev; handoff written for the branding chat
- Kev pasted the build result: `Done: dist\JustPages_1.0.8.0.msix`. He has not uploaded it yet, and the build is not run-tested as a package.
- Kev wants the website and the listing updated before he uploads and submits. I wrote
  `folder-for-branding\HackitzLabs-HQ\01-Products\JustPages for Windows\BRANDING-HANDOFF 2026-09-20 - JustPages 1.0.8.0 copy.md`
  for the branding chat. It covers:
  - what 1.0.8.0 does
  - a review of the submission 13 listing (search terms differ between the canonical file and Partner Center; Product Description.md is stale)
  - the website app page's feature cards
  - privacy page fixes
- Found while reading the live privacy page: section 3b says "requires a **one-time** paid license". That is banned wording, and it is live now.
  The page also doesn't mention `signature.png`, `initials.txt` or `font-index.json`, or links opening in the browser after the app asks.
  Both points are flagged in the handoff. I changed no customer-facing copy myself.

### 2026-09-20 — Store listing rewritten in submission 13; Kev building 1.0.8.0
- Kev: "it works great" for everything in batches 1–4, then asked for the build plus a fix to the listing.
  He builds (`build-msix.ps1` bumps to **1.0.8.0**). He uploads the package and submits. I did not build
  and have not seen the build output. **UNVERIFIED.**
- Partner Center **submission 13** (draft `1152921505701934037`) was created from live 12 (1.0.6.0).
  The en-us listing was changed, then saved and re-read after reload:
  - Description: the "What you can do" list now matches 1.0.8.0. Price and 2-year term sentences are unchanged.
  - Product features: now 12 lines, the same as `Microsoft Store Listing.md` in the branding folder.
  - What's new: a 12-line Added/Improved/Fixed list.
  - Additional licence terms: untouched.
- Slip, fixed: my script typed one feature line into **Copyright and trademark info**. I cleared it and it
  re-reads empty.
- Keywords: my swap did not save through the chip control. They are still the original 7 (annotate PDF,
  PDF viewer, sign pdf, merge pdf, pdf forms, PDF reader, PDF editor). All are accurate, so I left them.
- Properties: the "allows purchases outside the Store commerce system" box is still ticked in 13, which
  is the 10.8.1 fix.
- Packages in 13 still holds `JustPages_1.0.6.0.msix`. Kev needs to replace it with 1.0.8.0 before submitting.
- Status board: the JustPages row is rewritten (console, 09-20) and a log entry is added.

### 2026-09-20 — write-back caught: the first copy to disk was the OLD file
- The first write-back of the picture-lifting change put the **previous** `main.py` back on disk
  (right time stamp, old 337,753-byte content): the cloud-to-device copy reused an earlier upload
  staged under the same name. The read-back check caught it; re-sent under a new staged name and
  confirmed: **347,445 bytes, parses, all new symbols present.** No work lost.
- **Rule for later sessions:** when copying a file back from the cloud sandbox, stage it under a
  name not used before in the session, and always read it back on disk (size + a grep for a new
  symbol) before believing it.

### 2026-09-20 — move / resize / rotate / crop / delete pictures that were already in the PDF (source only)
- **Changed (`main.py`, patched and tested in the cloud sandbox, written back with the mtime
  guard - the device file was byte-identical to the batch-3 version first):** with **Select
  Objects**, clicking a picture that is part of the page now selects it (frame + handles). Nothing
  changes until you act on it. The first move, resize, nudge, Delete, or any Properties change
  (rotate, crop, opacity) **lifts it out**: the same image goes on top as a movable picture in
  exactly the same box, and that placement is removed from this page. Drag-to-move is **one**
  Undo step together with the lift. Final Copy bakes it back into the page.
  - Keeps the original JPEG bytes when there's no separate transparency (no bloat); a picture
    turned or mirrored in the page keeps its look (the page's transform is baked into the image).
  - **A logo shared by several pages is only removed from this page** - the page is pointed at a
    private emptied copy (its Resources / XObject dicts are made private first if shared).
  - Not offered for a picture covering ≥85% of the page (a scan - otherwise clicking any scanned
    page would grab the whole scan).
  - Refused with a plain reason: inline images, pictures inside a Form XObject group, one image
    drawn twice on the same page, tilted pictures, inherited Resources.
  - Side fix: `image_at` / `page_image_at` now skip the 1×1 placeholder MuPDF leaves after
    `delete_image` - Replace Image could otherwise have picked an invisible, already-removed
    picture on a second go at the same spot.
- **Tested in the sandbox:** 19 new checks (shared logo stays on page 2, background scan
  untouched, text over the picture kept, turned placement keeps orientation, rotated page frame +
  drag + one-step undo, Delete, Final Copy bakes it, Properties Rotate), plus all earlier suites -
  **156 checks, all passing on PyMuPDF 1.26.0 and 1.28.2.**
- **Files:** `main.py` - `PdfDocument.page_image_at`, `_page_image_bytes`, `_remove_placement`,
  `detach_page_image`; `move_resize_object` / `delete_object` gained `snapshot=`;
  `image_at` placeholder skip. `PageView._obj_press`, `ensure_movable`, `_obj_release`,
  `nudge_object`, `delete_selected_object`, `relayout` keep-selection. `MainWindow._props_apply`,
  `_crop_picture`, `_fill_properties` note. 337,753 → 347,445 bytes; read back, parses.
- **Unverified:** by hand on Kev's machine; real-world PDFs with unusual image structures
  (the refusal paths are tested only by construction, not against a live example).
- **The original 20-item editing list is now complete** apart from nothing - this was the last
  item. Next: store listing wording, then build and submit.

### 2026-09-20 — Kev: batch 3 "all working great so far" (source run)
- **Verification only.** Kev ran batch 3 from source on his machine and reported it working. Not
  itemised, so the Windows-only risks in the entry below (font matching against
  `C:\Windows\Fonts`, first-run index time, the save swap on a Nextcloud-synced file) are
  "no problem seen" rather than individually confirmed.
- **State:** batches 1-3 confirmed from source; last package 1.0.7.0 has batch 1 only. The next
  build carries all three plus the three live-bug fixes (save, rotated pages, Go to Page).
  Store listing wording to be reviewed before submitting.

### 2026-09-20 — editing batch 3: Edit Text rebuilt, Find and Replace, page tools, bookmarks, links, picture crop — and three bugs in the SHIPPED app fixed (source only)
- **How this batch was done differently:** `main.py` was pulled into the cloud sandbox, patched
  there, tested there, then written back once with the Nextcloud mtime guard (unchanged since
  09-20 00:19, so nothing of Kev's was overwritten). Read back on disk afterwards: 337,753 bytes,
  LF-only, parses, every new symbol present. Pre-batch copy kept outside the repo.
- **Three bugs found in code that customers already have (1.0.2.0 live), all fixed:**
  1. **Save Changes fails after the first save.** `PdfDocument.save` always saved
     *incrementally* in place, which MuPDF only allows on the exact file the document was opened
     from. With **Protect Original on (the default)** the first Save writes `_edited.pdf`; the
     next Save Changes then raised **"incremental needs original file"**. Same after any Undo
     (Undo reloads from memory). Reproduced in the sandbox against real PyMuPDF. Fix: try
     incremental, else write a full copy to `<file>.justpages-saving`, close, `os.replace`,
     re-open; after Save As the document is re-opened from the new file so later saves are
     incremental again. If the swap fails (file locked by another program) the error says where
     the saved copy is.
  2. **Everything placed on a rotated page landed in the wrong place.** Annotations, text and
     pictures live in *unrotated* page coordinates, but the view handed over on-screen ones.
     Verified on the 1.0.7-era code: a rectangle drawn at (100,100) on a page turned with Pages ▸
     Rotate landed at (479..520, 79..120). Fixed centrally in `_scene_to_pdf` /
     `_scene_rect_to_pdf` (derotate) plus `_pdf_rect_to_scene` for drawing frames and bands;
     pictures are pre-rotated so they stay upright; text boxes/stamps/labels get
     `rotate=page.rotation`; ticks, date/initials and nudges are laid out as seen. Word
     selection and highlights were also misplaced on rotated pages - same fix.
  3. **Go to Page left the page half-way down the window** (and the page counter one page
     behind): `goto_page` used `centerOn(page top)`. Verified on the old code: page top 345 px
     below the window top in a 698 px window. Now the page starts at the top. Affects Go to
     Page, thumbnails, bookmarks, search hits.
- **New (Kev chose all four groups):**
  - **Edit Text** (Edit ▾ / Edit menu) now edits a **whole paragraph in place**: click it, an
    editor opens over it wrapping at the paragraph's width; click away / Ctrl+Enter to finish,
    Esc to cancel. Only the paragraph's *letters* are removed (hairline redactions through each
    run's character centres, `PDF_REDACT_LINE_ART_NONE` + `IMAGE_NONE`) - pictures, lines,
    other paragraphs and **links** stay (MuPDF drops touching links on redaction, so they are put
    back). Rewritten at the same place, size, colour, line spacing and alignment
    (left/right/centre detected; justified becomes left). **Font**: the document's own font if
    embedded whole and it has every letter; else **the same font installed on this computer**
    (index of `%WINDIR%\Fonts` + per-user fonts, built once, cached as `font-index.json` in the
    settings folder); else a standard font of the same kind (serif/sans/mono, bold/italic). The
    status bar says which. Most PDFs embed only a subset of each font, so the middle case is the
    common one. The old one-line editor (`replace_text`) is gone - it redacted everything in the
    span's box, pictures and lines included, and always wrote Helvetica.
  - **Find and Replace** (Ctrl+H): Find Next / Replace / Replace All, match case, whole words;
    orange outline on the current match. Works a line at a time and keeps each run's own style
    (a bold amount after a regular label stays bold and shifts along). One Undo takes back a
    whole Replace All. Words split across two lines aren't found - said in the dialog.
  - **Pages ▾ / Tools ▸ Pages:** Crop Pages (drag a box → this page / all / range; other pages
    get the same margins; says plainly that cropping hides, it doesn't remove), Remove Crop…,
    **Headers, Footers & Page Numbers…** (six slots; tokens page / total / date / file / Bates;
    Bates prefix + start + digits; skip cover page; first page number; font, size, colour,
    distance from edge in inches; live preview), **Watermark…** (text, font, fit-to-page or
    size, colour, opacity, diagonal or across, on top or behind, page range). Both write into the
    page itself; Undo takes them back.
  - **Bookmarks panel** (View ▸ Bookmarks, **F8**, tabbed with Pages): click to go, Add (current
    page, type a name), Rename in place, Delete (children move up), up/down, indent/outdent.
  - **Links:** clicking a link in Pan mode follows it - page links jump; **web and email links
    ask first**; links that open files or programs are refused. Hand cursor over links. **Insert ▾
    ▸ Link**: drag a box → web / page / email; click an outlined link to change or delete it.
  - **Picture crop:** Properties ▸ Crop… on any movable picture; the kept part stays where it was.
- **Tested in the cloud sandbox - 137 checks, all passing on PyMuPDF 1.26.0 AND 1.28.2**
  (Kev has 1.28.0): rotation at 0/90/180/270 for pictures, frames, nudges, ticks, text boxes;
  both save paths; crop incl. rotated and re-crop; headers/Bates incl. rotated page; watermark
  direction on upright and rotated pages; links add/change/delete/rotated/saved/follow/refuse;
  bookmarks read/write/panel operations/undo; paragraph edit on subset and whole-embedded fonts,
  neighbours + line art + picture + link kept, spacing/colour/size, rotated page, centred
  paragraph; find/replace counts, case, whole words, mixed-style line, undo; and a full
  MainWindow run (menus, shortcuts, editor open/commit/cancel, dialog flows via their commands).
  Plus the batch 1-2 regressions. Font matching was tested against **Linux** fonts
  (Liberation, DejaVu); the Windows font folder has not been exercised.
- **Files:** `main.py` only. New: module font helpers (`_font_key`, `_family_key`,
  `_system_font_dirs`, `_font_index`, `FontChoice`, `_standard_font`, `_qt_family_for`),
  `_colour_button`, classes `PageScope`, `CropDialog`, `HeaderFooterDialog`, `WatermarkDialog`,
  `FindReplaceDialog`, `LinkDialog`, `CropCanvas`, `CropImageDialog`; `PdfDocument`:
  `unrot_bounds`, `_to_page`, `_to_vis`, `fit_text_rect_on`, `_reopen`, `save` (rewritten),
  `page_links`, `link_at`, `_reload_from_memory`, `add_link`, `update_link`, `delete_link`,
  `bookmarks`, `set_bookmarks`, `crop_image_object`, `crop_pages`, `remove_crop`,
  `fill_tokens`, `add_headers_footers`, `add_watermark`, `text_blocks`, `text_block_at`,
  `choose_font`, `replace_text_block`, `find_text`, `replace_matches`, `replace_all`,
  `_apply_text_erase`; rotation-aware `add_mark`, `add_image_object`, `add_textbox`,
  `update_textbox`, `_label`, `add_issue_pin`, `add_stamp`; `replace_text` removed. `PageView`:
  coordinate helpers, `goto_page`, link engine, `_apply_crop`, find overlay, paragraph editor.
  `MainWindow`: bookmarks panel, page-tool commands, `find_replace`, `_crop_picture`, menus.
  `import zlib` (stdlib). No new packages.
- **Unverified - needs Kev's machine:** everything on screen by hand; **matching fonts from
  `C:\Windows\Fonts`** (and how long the first index takes - 93 fonts took 0.6 s here, a Windows
  box has 300-600); the paragraph editor's look and placement at different zooms; hand cursor
  and link clicks in Pan mode; the three dialogs' layouts; the save swap on NTFS/Nextcloud
  (os.replace onto a synced file).
- **For the branding chat (not changed here):** the app now keeps `font-index.json` (names of
  fonts installed on the PC) beside `settings.json`, on the computer only; clicking a web link
  opens the reader's browser after asking - the app itself still makes no connection. The privacy
  page may want a line for both. Listing copy: "edit" is now substantially true; Bates numbering,
  watermarks, bookmarks, links and find/replace are new selling points if wanted.

### 2026-09-20 — Kev confirmed batch 2 works from source, Combine included
- **Verification only.** Kev re-tested Combine Files after the rework: "worked great". His
  first report was a different test than intended, so the original Add Files path was likely fine
  too — the rework still stands, because combining what is open (unsaved changes included) is
  what a person expects. All of batch 2 is now confirmed from source on his machine.
- **State:** batches 1 and 2 confirmed from source; last built package is **1.0.7.0 (batch 1
  only)**. Next build carries both. Store listing wording to be reviewed before submitting.

### 2026-09-20 — batch 2 tested by Kev; Combine Files reworked to use what is open
- **Kev ran it from source: everything in batch 2 worked except Combine Files.** Blank page and
  Insert PDF worked. In Combine he saw only "the first opened PDF"; the PDF he had just inserted
  was missing.
- **Cause — a design gap, not a crash.** The dialog pre-filled only the *current* tab, and
  `combine_pdfs` read every file **from disk**, so other open PDFs weren't listed and pages
  inserted but not yet saved could not appear. The Add Files button itself was re-tested in the
  sandbox and does add files.
- **Changed:** Combine now lists **every document open in the window, in tab order**, and combines
  each **as it is in memory** — unsaved changes included (`out.insert_pdf(doc.doc)`), labelled
  "(open)" or "(open - includes unsaved changes)". Added files are still read from disk. The
  "unsaved edits are not included" warning is gone because it's no longer true. Output name
  defaults to "<first file> combined.pdf" beside it; still refuses to overwrite any listed file.
- **Verified in the sandbox, offscreen, with the whole MainWindow:** opened A (2 pages) and
  B (1 page), inserted C (3 pages) into A without saving, ran Combine → dialog listed both open
  documents with the unsaved note → output had **6 pages in the right order: A1, C1-C3, A2, B1**;
  A on disk still 2 pages; the result was opened afterwards; no exceptions.
- **Files:** `main.py` — `combine_pdfs(items, …)` (paths or open `PdfDocument`s),
  `CombineDialog.__init__` / `_append` / `_add` / `_remove` / `items` (was `paths`),
  `MainWindow.combine_files`.
- **Unverified:** on Kev's machine; the real Windows multi-select file dialog.

### 2026-09-20 — editing batch 2 ("quick wins"): marks, text markup, lines/arrows, Replace Image fix, blank page, Combine Files (source only)
- **Context:** Kev built **`dist\JustPages_1.0.7.0.msix`** (batch 1) on 09-19 and is holding it —
  more features first, then the listing wording, then one Store update. Nothing submitted.
- **Changed (all `main.py`):**
  - **#6 Date / Initials / Checkmark ✓ / Cross ✗** (Insert ▾). Click to place; the tool stays on
    so a column of boxes can be ticked in a row. Date follows the **Windows region short-date
    format** (`QLocale.system()`); Date and Initials are movable text boxes. Initials are asked
    once and kept in `initials.txt` beside `settings.json`; Insert ▾ ▸ Change Initials… edits them.
    Ticks and crosses are pen strokes, so they move, resize and recolour like any object.
  - **#7 Highlight / Underline / Strikethrough follow the words** (Annotate ▾). Drag across text
    like Select Text; Alt+drag keeps the old rectangle. A plain click marks the word only if it is
    actually *on* a word (flow selection snaps to the nearest word, which would otherwise mark
    something on a stray margin click). Right-click a Select Text selection for Copy / Highlight /
    Underline / Strikethrough. One undo step per markup, one annotation per page.
  - **#10 Line and Arrow** (Annotate ▾). Drag to draw, Shift snaps to 45°. Uses the current
    annotation colour. Properties has **Ends: None / Arrow at the end / Arrows at both ends**; the
    arrowhead follows the line colour. Thin lines get 4 pt of click slack in `object_at`.
  - **#13 Replace Image no longer deletes text or drawings.** Two old bugs: it redacted the whole
    box (text and line art inside went too), and it picked the **bottom-most** image under the
    click — on a scanned page, the full-page scan, not the logo on top. Now: top-most picture
    (`image_at`, drawing order); if that picture is used once it is removed with `delete_image`;
    if it is shared (a logo on every page) or inline, only its pixels in that box are blanked
    (`PDF_REDACT_IMAGE_PIXELS`, text and line art explicitly kept). The replacement goes in as a
    **movable picture** fitted to the old box, auto-selected. Clicking a movable picture with
    Replace Image swaps its image and keeps its box.
  - **#14 Insert Blank Page** (Pages ▾ and Tools ▸ Pages) — after the current page, same size.
  - **#18 File ▸ Combine Files…** — list with Add / Move Up / Move Down / Remove / drag to reorder;
    PDFs plus pictures, XPS, EPUB (converted). Password-protected or unreadable files are left out
    and named afterwards. Writes a **new** file (refuses to overwrite one of the inputs), then opens
    it — so the licence gate applies as for any open. Pre-fills the open document; warns that
    unsaved edits are not included (it reads the saved file).
- **Verified in a cloud sandbox, not on Kev's machine — document layer only:** a one-off script
  imported `main.py` offscreen and ran **22 checks, all passing on PyMuPDF 1.26.0 and 1.28.2**:
  Replace Image keeps text over the picture and the background scan outside it and picks the top
  logo; the three markups; arrow ends, label, click slack, move keeps the arrowhead, both-ends and
  colour-follow; tick/cross placed and moved keep their names; blank page mid-document and at the
  end, undo; Combine with a JPEG and a locked PDF (skipped with reason) and the all-unreadable
  error; swapping a movable picture's image keeps its box. A second script **built the whole
  MainWindow offscreen**, switched through every new tool, placed a tick and a date, opened the
  Properties panel on an arrow (Ends combo present), inserted a blank page. Scripts deleted.
- **A bug the sandbox caught before Kev saw it:** `markup_runs` created the annotation from a
  temporary Page (`getattr(self.doc[p], adder)(...)`); PyMuPDF then raised *"weakly-referenced
  object no longer exists"* on the next `set_colors`. Fixed by binding the Page to a local, and the
  same done in `add_line` and `add_mark`. The existing Pen and Note code uses
  `self.doc[i].add_*_annot(...)` directly and was checked — it works; left alone.
- **Files:** `main.py` — module: `import math`, `QDate`/`QLocale`, `_initials_path`,
  `_load_initials`, `_save_initials`, `combine_pdfs`, `TOOL_HINTS`; new class `CombineDialog`;
  `PdfDocument`: `highlight_rect(kind)`, `MARKUP_COLORS`, `markup_runs`, `add_line`, `add_mark`,
  `insert_blank_page`, `image_at`, `_image_uses`, `replace_page_image`, `replace_object_image`,
  `add_image_object(rect=, snapshot=)`, `object_at` slack, `object_info` labels + `line_ends`,
  `set_object_style(line_ends=)`; the old `replace_image(page, rect, path)` is gone (its only
  caller was `_replace_image`); `PageView`: flow-selection press/release for the markup tools,
  `_on_word`, `_selection_runs`, `_apply_markup_selection`, `contextMenuEvent`,
  `_place_quick_mark`, `_constrain45`, line/arrow in press/move/release/`_finish_line`,
  `_apply_highlight(kind)`, `_replace_image`; `MainWindow`: new actions, Annotate ▾ / Insert ▾ /
  Tools / File entries, `_page_ops`, cursors, Properties "Ends" row, `change_initials`,
  `insert_blank_page`, `combine_files`. `main.py` 229,749 → 252,391 bytes.
- **Unverified — needs Kev's mouse:** how the markup drag feels; Shift-45° on the arrow; the
  context menu on a selection; the Combine dialog's drag-to-reorder; the date format on his region
  setting; tick size against real form boxes (it scales with the Add Text size, 14 pt at 12 pt).
- **Not changed:** version (still 1.0.7.0 in the manifest; the next build bumps it).

### 2026-09-19 — Kev confirmed editing batch 1 works from source
- **Verification only, nothing changed.** Kev ran `python main.py` on PyMuPDF **1.28.0** and
  reported "everything worked": Add Picture lands movable and resizable, Create/Place Signature,
  Add Text, the Properties panel, and Delete. **The selection frame lines up with the object** —
  the one alignment risk flagged in the entry below.
- **Still unverified:** inside an MSIX package (not built since); the edge cases listed in the
  entry below (measurement-line labels, per-nudge undo steps, drag-and-drop from Explorer and
  Ctrl+V were not individually reported).
- **Next:** build, and fold into submission 12 if it has not gone in yet — this closes the
  listing's "sign / add text" gap once live.

### 2026-09-19 — editing batch 1: Select Objects, movable pictures, Properties panel, Add Text, Signatures (source only)
- **Changed (all `main.py`, nothing built, nothing run):**
  - **Everything placed is now an annotation**, so it can be selected, moved, resized,
    restyled and deleted later. Pictures and signatures are **image stamp annotations**
    (`add_stamp_annot(rect, stamp=<bytes>)`); text boxes are **FreeText**. Final Copy already
    bakes annotations (`save_flattened` → `bake(annots=True)`), so "lock it in" needs no new code.
  - **Select Objects** tool (toolbar, Edit and Tools menus): click to select → dashed frame +
    8 handles. Drag to move (a see-through copy follows the mouse), drag a handle to resize;
    corner handles keep a picture's shape, **Shift** flips that. Delete/Backspace removes,
    arrow keys nudge 1 pt (Shift: 10 pt), Esc deselects. Kept on its page. Highlights and other
    text markup can be selected, recoloured and deleted but not moved (they follow their text).
    Selection survives zoom and is re-validated after undo.
  - **Pictures:** Add Picture (the old Add Photo, now also under Insert ▾), **drag an image file
    onto a page**, or **Ctrl+V** a copied picture/image file. Placed at natural size (capped to half
    the page), centred on the click, then auto-selected with the Select tool active.
    **Rotate Left/Right** in Properties (rebuilds the stamp from its own image, turned 90°).
  - **Properties panel** (View ▸ Properties, **F7**; opens itself the first time something is
    selected unless you've hidden it): text box = Edit Text, font (Helvetica/Times/Courier),
    size, text colour, background/None, opacity; picture/signature = rotate, opacity; shapes =
    colour, fill/None, line width, opacity; notes/highlights = colour, opacity. Delete button.
  - **Add Text** tool: click, type in place, click away or Ctrl+Enter to finish, Esc to cancel.
    Double-click any text box (Select or Add Text tool) to edit it. The box resizes to fit.
  - **Signatures:** Insert ▾ ▸ Create Signature… — **Draw / Type / Import** (Import can make a
    white background see-through). Saved as `signature.png` in the app-data folder
    (`_signature_path()`, beside `settings.json`). Place Signature clicks it onto the page at
    150 pt wide as a movable picture. Delete Saved Signature removes the file.
- **Why it is built this way — checked against real PyMuPDF (1.26.0 and 1.28.2 in a scratch
  sandbox, library calls only; JustPages itself was not run):**
  - Image stamps exist **only from PyMuPDF 1.26.0** (1.24.x and 1.25.x are text-only). Guarded by
    `IMAGE_STAMPS`; on older PyMuPDF a picture is burned into the page as before, with a status
    message. The built `dist\` carries MuPDF 1.29.0 by string match, so the ship build is fine.
  - `set_rect` is **refused for Ink and Line** ("no Rect property"): pen drawings, lines, areas and
    polylines are moved/resized by rebuilding them from transformed vertices
    (`_rebuild_vertex_annot`), copying colour, width, opacity, info and line ends. Their xref changes.
  - FreeText **bold/italic do not survive an update** (TiBo → TiRo), so only the three faces are
    offered. Clearing a FreeText background needs `/C null` (`set_colors` refuses FreeText).
  - A stamp with `/Rotate` gets re-fitted on update, which is why rotation rebuilds the image
    instead of setting a rotation.
- **Files:** `main.py` — module: `import re`, Qt imports, `IMAGE_STAMPS`, `TEXT_FONTS`, `_KEEP`,
  `_rgb3`, `_qimage_png_bytes`, `_image_bytes_from_path`, `_whiten_png`, `_signature_path`, new
  `TOOL_HINTS`; `PdfDocument`: `object_at`, `object_info`, `_parse_da`, `fit_text_rect`,
  `_copy_style`, `_rebuild_vertex_annot`, `move_resize_object`, `delete_object`,
  `add_image_object`, `_stamp_image_png`, `rotate_image_object`, `add_textbox`,
  `update_textbox`, `set_object_style`; `add_photo` now delegates. New classes `SignaturePad`,
  `SignatureDialog`. `PageView`: signals `objectSelected`, `requestTool`; selection engine,
  ghost drag, keys, drag-and-drop, paste, inline text editor (`eventFilter`,
  `scrollContentsBy`), `relayout` keeps/re-validates the selection. `MainWindow`: Insert ▾
  dropdown, Select Objects action, Edit/Tools/View entries, `_build_properties_panel`,
  `_fill_properties`, `_props_apply`, `_on_object_selected`, `_on_request_tool`,
  `create_signature`, `delete_signature`, `paste_picture`; `_apply_tool_to_current` cursors.
  `requirements.txt`: **PyMuPDF>=1.24 → >=1.26.**
  `main.py` went 168,937 → ~229,700 bytes; read back, parse-checked with `compile()`, and
  `pyflakes` reports no undefined names (its one warning, an unused `v` in
  `share_safe_check`, predates this work).
- **Unverified — all of the UI, which is everything a person sees:**
  - Nothing built, nothing run. Every mouse/keyboard behaviour above is written, not watched.
  - The Qt pieces most likely to need a second pass: the inline text editor's position and
    font size against the rendered text at different zooms; focus-out committing when you click
    another panel; the ghost image during a drag on a scaled display; drag-and-drop acceptance
    (QGraphicsView forwards drops to the scene by default).
  - Moving a **measurement line** moves the line but not its separate label.
  - Each arrow-key nudge is its own undo step.
  - Other PDF readers will show the pictures, text boxes and signatures — and, being
    annotations, may let people move or delete them. Final Copy is the locked version.
- **NEW DEPENDENCY VERSION:** `PyMuPDF>=1.26` (was `>=1.24`). No new packages.
- **Not changed, flagged for the branding chat:** the Signature dialog says "Saved on this
  computer only." — true of the code, but it is in-app copy. The privacy policy may want a line
  that JustPages can store a signature image locally. Listing gap (sign / add text) closes only
  when this ships.

### 2026-09-19 — editing-feature survey; two findings (listing claims + a destructive Replace Image)
- **Nothing changed in code.** Surveyed `main.py` to plan the editing roadmap Kev asked for.
- **Finding 1 — the live Store listing claims features the app does not have.** Read today in
  Partner Center (submission 12, en-us, Product features): *"Read, edit, **sign** and organize
  PDFs"* and *"Add text and **signatures** exactly where you need them"*. `main.py` has **no
  signature tool** (the only "signature" is form-field type detection in the field lister) and
  **no general Add Text tool** — free text exists only inside stamps, issue pins and measurement
  labels; Edit Text replaces an existing line; Note is a pop-up comment. Listing copy is the
  branding chat's; Kev's call whether to build the two features or change the copy. Row on the
  status board updated.
- **Finding 2 — Replace Image deletes text under the image.** `PdfDocument.replace_image` runs
  `add_redact_annot(rect)` + `apply_redactions()` over the image's rectangle, and redaction
  removes **every** kind of content in that rectangle, text included, not only the image.
  Behaviour inferred from how MuPDF redaction works, not reproduced. Not fixed.
- **Also noted:** `add_photo` burns the image straight into the page content at a fixed 140 pt
  width at the click point, so a placed picture cannot be moved or resized afterwards — the
  gap Kev reported. PyMuPDF version in the build is not readable from `dist\`;
  `requirements.txt` says `>=1.24`.
- **Files:** `HANDOFF.md`; status board row + log.
- **Unverified:** finding 2 by reproduction.

### 2026-09-19 — Submission 12 prepared in Partner Center for the 10.8.1 resubmit (not submitted)
- **Changed (live, Partner Center, submission 12, via Kev's logged-in Chrome):**
  - **Properties ▸ Product declarations:** ticked *"This product allows users to make purchases,
    but does not use the Microsoft Store commerce system."* **Confirmed unchecked before the
    change, by screenshot** — the 09-13 note was right. Saved, reloaded, still ticked.
  - **Additional Testing Information** (the certification notes): prepended a
    "RESPONSE TO 10.8.1 FINDING (Help > Unlock JustPages)" paragraph; the existing 2,590
    characters kept unchanged below it (3,120 of 6,000 now). Saved, reloaded, confirmed.
  - Category read as **Productivity** — not a game.
- **Not changed, deliberately:**
  - **Package:** submission 12 already holds `JustPages_1.0.5.0.msix` (validated). The upload tool
    caps at 10 MB and the package is ~88 MB, so swapping to 1.0.6.0 is Kev's to do. `main.py` has
    been 168,937 bytes since the 09-15 20:55 fix and 1.0.5.0 was built at 21:29 that evening, so
    1.0.5.0 very probably holds the same code as 1.0.6.0 — inference from sizes and times only.
  - **Store listing ▸ "What's new in this version"** still carries the 1.0.2.0 licensing note.
    Listing copy is the branding chat's; a draft was handed to Kev instead.
  - Age ratings (Complete) and Pricing (read-only) untouched.
- **Files:** `HANDOFF.md` only.
- **Unverified:** that the declaration clears 10.8.1; whether submission 11 (live) was 1.0.2.0 or
  1.0.4.0, which decides whether the single-instance fix is new to customers.

### 2026-09-19 — 1.0.6.0 built by Kev; the package does not change the 10.8.1 finding, and is not meant to
- **Read from disk:** `dist\JustPages_1.0.6.0.msix` (2026-09-19 20:18), `AppxManifest.xml` and
  `APP_VERSION` both 1.0.6. `main.py` is 168,937 bytes — the same size as after the 09-15
  toggleViewAction fix, so apart from the script's version rewrite the source is unchanged:
  1.0.6.0 carries the panel toggles, word-flow Select Text and the sharpness fix. (A 1.0.5.0
  from 09-15 21:29 also sits in `dist\`.)
- **The Unlock dialog is unchanged and still opens Payhip** (`PAYHIP_BUY_URL`, `buy_btn`) — the
  same flow KORVEX Server passes with. The 10.8.1 fix lives in Partner Center (the product
  declaration checkbox + the certification note), not in the package.
- **`STORE-CERT-NOTE.txt` header still says v1.0.4.0** and does not yet contain the 10.8.1
  response paragraph; the paragraph was handed to Kev for pasting into Partner Center directly.
- **Files:** `HANDOFF.md` only.
- **Unverified:** that 1.0.6.0 installs and runs as a package; that the declaration clears the
  finding (inference from KORVEX, not a Microsoft statement).

### 2026-09-19 — certification failed on 10.8.1; the cause is a Partner Center checkbox, not code
- **Report (review completed 2026-09-17, pasted by Kev):** "10.8.1 First-Party In-Product
  Purchases — enables in-app purchase of digital goods but does not use the Microsoft Store
  in-product purchase API. Found In: Help - Unlock JustPages."
- **Compared against KORVEX Server, which passes, by reading its source:** it does exactly
  what JustPages does — a "Buy a license" button that opens Payhip in the browser
  (`ActivationWindow.xaml.cs` and `ServerPage.xaml.cs`, `LicenseOptions.PayhipCheckoutUrl`).
  **The in-app flow is not the difference.** The difference is Partner Center ▸ Properties ▸
  Product declarations, *"This product allows users to make purchases, but does not use the
  Microsoft Store commerce system"*: **checked on KORVEX Server, unchecked on JustPages** —
  recorded in this folder's `CLAUDE.md` Open items (verified in Partner Center 2026-09-13 by
  another session) and in KORVEX's `docs\HANDOFF.md`. The certification note already makes
  the 10.8.2 argument in words; the declaration is what the reviewer checks it against.
- **No code change.** Nothing here needs to change in `main.py` to pass.
- **Files:** `HANDOFF.md` only.
- **Unverified:** the checkbox state was read by a session on 09-13, not by me; Kev to confirm
  in Partner Center. That the declaration alone clears it is inference from KORVEX passing
  with the same in-app flow — not a Microsoft statement. **Also noted, not resolved:** this
  folder's `CLAUDE.md` says 1.0.4.0 (submission 11) went live on 09-13, while this file and the
  status board say 1.0.2.0. Which package was in the failed submission is unknown to me.

### 2026-09-15 — Kev confirmed all three 2026-09-15 changes work from source
- **Verification only, nothing changed.** Kev ran `python main.py` after the toggleViewAction
  fix and reported it good. That closes the "Unverified" lines on the two entries below:
  the **F4 / F6 panel toggles work**, **word-flow Select Text works** ("copy text is great"),
  and **page rendering is accepted** — no report of pages coming out oversized, which was the
  one way the `boundingRect()` device-pixel-ratio assumption could have failed.
- **Still true and still the gap:** all of this is **source only**. The newest package is
  `dist\JustPages_1.0.4.0.msix` (and `1.0.3.0` beside it), neither of which contains any of
  it, and neither has been submitted. **Which of the two packages ships is still unanswered —
  see Current state.**

### 2026-09-15 — the panel toggles I shipped in the entry below never worked; fixed, and F5 was taken
- **Kev ran it. Neither toggle did anything** and the terminal printed
  `TypeError: QDockWidget.setVisible() takes exactly one argument (0 given)`, four times —
  once per menu click and key press.
- **Cause, and it is worth knowing because it will bite again:** `QAction.triggered` has
  **two overloads**, `triggered()` and `triggered(bool)`. When the slot is a Python callable
  PySide6 passes the bool, but when it is a **C++ method** like `QDockWidget.setVisible` it
  binds the **zero-argument** overload, so `setVisible` was called with no argument at all.
  The connection itself succeeded, which is why nothing failed until a click.
- **Fix:** use each dock's own **`toggleViewAction()`**, which Qt already keeps checkable and
  in step with the dock in both directions, and only override its text and shortcut. The
  hand-rolled `QAction` + `triggered` + `visibilityChanged.setChecked` wiring is gone.
  `_on_forms_visibility` no longer sets the tick either — it now only remembers that the user
  hid the panel.
- **Second bug in the same block, found while fixing the first: `F5` was already
  `Accessibility ▸ Read Current Page Aloud`** (and `Shift+F5` is Stop Reading). I had given it
  to Form Fields as well. **Form Fields is now `F6`.** Pages keeps `F4`, which was free.
  The full shortcut list in this file is now F3, Shift+F3, **F4**, F5, Shift+F5, **F6** and
  the Ctrl pairs — check it before claiming another one.
- **Also confirmed working by Kev in the same run:** word-flow Select Text ("copy text is
  great"). Page sharpness not yet reported on either way.
- **Files:** `main.py` — `MainWindow._build_menubar`, `_on_forms_visibility`.
- **Unverified:** nothing built and nothing run; parse-checked only. Whether `F4`/`F6` actually
  fire, whether the Form Fields panel opens on `F6` over a PDF with no fields (it should, and
  should read "No fillable form fields in this document."), and whether the
  "panel follows the document" rule feels right in use — opening another fieldless PDF hides
  it again, which is by design and may not be wanted. **Three `DeprecationWarning`s for
  `QMouseEvent.pos()` also print at startup; two predate this work and one is mine
  (`mouseMoveEvent`). Left alone deliberately — they are warnings, not errors, and the file
  uses `ev.pos()` throughout. Say the word and they become `ev.position().toPoint()`.**

### 2026-09-15 — panel toggles, word-flow text selection, and the grainy-pages fix
- **Changed (all in `main.py`, source only — nothing built, nothing run):**
  - **Panels can be shown and hidden.** `View ▸ Pages` (**F4**) and `View ▸ Form Fields`
    (**F5**), both checkable and kept in step with the docks by `visibilityChanged`. The
    Pages dock gained `DockWidgetClosable` — it had **no close button at all** before. Form
    Fields now **starts hidden** and appears only when a document actually has fields, so an
    ordinary PDF no longer gives up right-hand space to "No fillable form fields in this
    document." If the user hides it themselves that sticks (`_forms_user_hidden`), and
    `_loading_forms` stops the automatic show/hide from being read as a user action.
  - **Select Text is a real selection now.** It was never one: it reused the same `_rubber`
    marquee as Highlight/Redact/Rect, copied every word whose box *intersected the
    rectangle*, and deleted the band on release — which is why nothing stayed visible. It
    now anchors on the word under the press, extends in reading order as the mouse moves,
    and paints a translucent blue band per (block, line) run so a selection looks like one
    in a word processor. Double-click selects a word. **Alt+drag keeps the old rectangle
    marquee** (Kev's choice) for grabbing a column or a table cell — `_select_text` is
    untouched and still serves that path. Auto-copy on release and Ctrl+C both kept, because
    they already worked and Kev relies on them.
  - **Pages stopped being grainy.** Three causes, all real: `QGraphicsPixmapItem` defaults to
    `Qt.FastTransformation`, so page bitmaps were scaled **nearest-neighbour** (the view's
    `SmoothPixmapTransform` hint does not override the item's own mode); the device pixel
    ratio was never applied anywhere in the file, so on a 125%/150% display a logical-size
    bitmap was stretched to physical pixels; and `fitz.Matrix(zoom, zoom)` means zoom 1.0 is
    **72 dpi**. Now `_page_pixmap` renders at `zoom × devicePixelRatioF()` and stamps the
    ratio on the pixmap, `relayout` sets `SmoothTransformation` on every page item and lays
    out from `item.boundingRect()` (logical units whatever the ratio), so every existing
    scene↔PDF mapping still works off `self.zoom` alone and needed no change.
- **Files:** `main.py` only — `PdfDocument.page_words` (new); `PageView.__init__`, `_dpr`
  (new), `_page_pixmap`, `relayout`, `_rerender_page`, `_page_words`, `_word_at`,
  `_sel_words`, `_clear_selection_bands`, `clear_selection`, `_draw_selection`,
  `_selection_text`, `_finish_selection` (all new), `mousePressEvent`, `mouseMoveEvent`,
  `mouseReleaseEvent`, `mouseDoubleClickEvent`; `MainWindow._build_thumbnails`,
  `_build_forms_panel`, `_load_forms`, `_on_forms_visibility` (new), `_build_menubar`.
  File read back from disk afterwards: 168,889 bytes, exactly the sum of the three patches'
  deltas, still LF-only and valid UTF-8, so Nextcloud did not eat any of it.
- **Unverified — everything that needs the app on screen, which is most of it:**
  - **Nothing was built and nothing was run.** Parsed only (`compile()`, no bytecode
    written). No build, no test suite — there isn't one.
  - **The device-pixel-ratio work rests on Qt 6 returning logical units from
    `QGraphicsPixmapItem.boundingRect()`** for a pixmap with a ratio set. Laying out from
    `boundingRect()` rather than `pixmap().width()` is deliberate so the layout is right
    either way, but if that assumption is wrong the pages will appear about 1.5× too large
    on a scaled display. **That is the first thing to look for**, and it is obvious on sight.
  - Whether Kev's display is even scaled above 100% is unknown; at 100% the
    `FastTransformation` and 72-dpi causes still apply, so it should sharpen regardless.
  - Memory: at 150% scaling a page bitmap is ~2.25× the pixels it was. Not measured. Large
    documents at high zoom are the case to watch.
  - Word-flow selection across a page boundary, on rotated pages, and on right-to-left or
    multi-column text — none exercised. `_word_at` falls back to the nearest word when the
    click misses one, weighting vertical distance 4× so it prefers the same line; that
    weighting is a guess that has never been felt with a mouse.
  - Selection is cleared by `relayout()`, so **zooming drops the current selection.**
    Deliberate (page indices can move), but it is a behaviour Kev may not want.
  - The Form Fields rule "follows the document unless you hid it yourself" means opening it
    by hand on a fieldless PDF, then opening another fieldless PDF, hides it again. Defensible
    but arguable — say so and it changes.
  - `visibilityChanged` also fires when the whole window hides; guarded with `self.isVisible()`,
    not observed.

### 2026-09-13 — Payhip account-wide email receipt message set (Kev approved the wording)
- **Changed (live, Payhip):** Settings ▸ Advanced Settings ▸ **Email Receipt → Message**. It now
  reads:

  > Thanks for buying from HackitzLabs.
  >
  > If you bought software, your licence key is in this email. It is activated inside the
  > product itself — https://hackitzlabs.net/support/ has the steps for each one, plus help
  > with lost keys and refunds.
  >
  > Anything missing or not working, email support@hackitzlabs.net.

  **Subject left as "Thank you for your purchase!"** — accurate, and changing it is more copy
  for no gain.
- **Correction to the entry below:** I recorded the Message field as *empty*. It was not — it
  held "Your support is much appreciated!", which `form_input` reported as the previous value.
  The field renders its content in grey, which is what misled me.
- **Why the wording is shaped the way it is, so nobody "improves" it back into being wrong:**
  the receipt is **account-wide across nine products, two of them physical** (a display stand
  and a change holder). It therefore states **no licence term** — JustPages, KORVEX Server and
  JustMail for Windows expire while MDS and the three extensions do not, so any term stated here
  would be false for four products — and **no activation steps**, because extensions activate in
  an options page and desktop apps in a menu. `/support/` is the one page that covers them all.
  "If you bought software" is what keeps it honest for the physical items. `support@` for help,
  never `admin@`. No legal-entity name, no "buy once".
- **Verified:** saved, then the settings page was **reloaded from the server** and all three
  paragraphs were read back off the reloaded page. This account has silently failed to save
  before (the Quill note in the 2026-09-07 entry), so the reload was the point.
- **Kev approved the wording in chat before it was published.** Copy is the branding chat's;
  this was drafted here, shown, and only pasted on his go-ahead. The branding chat may still
  want to revise it — it is now a live customer-facing surface and should be added to the copy
  surfaces list in the HQ `Product Description.md`, which currently does not mention it.
- **Files:** `HANDOFF.md`. The change itself is on Payhip, not in this tree.
- **Unverified:** no test purchase was made, so **nobody has seen the actual email**. Whether
  Payhip renders the bare URL as a link, and where the message sits relative to the licence key
  and download link in the email body, is unknown.

### 2026-09-13 — Payhip store name fixed by Kev; `.pdf` association now points at JustPages
- **Kev fixed the Payhip store display name.** Verified live by re-reading the public storefront
  `payhip.com/HackitzLabs`: it now reads **HackitzLabs**, one word. The finding from the entry
  below is closed.
- **Kev set the `.pdf` association to JustPages** — it appears in Settings ▸ Default apps and in
  right-click ▸ Open with. **The installed build is 1.0.2.0, which has no single-instance code**,
  so PDFs opened this way still get a window each. Expected until 1.0.3.0 ships; Next up 2
  rewritten to say so, because it would otherwise read as a failed fix.
- **New findings on the live Payhip storefront, NOT fixed — product names are the branding
  chat's:** four products are listed under names that are not their canonical ones — "Just cache"
  (lowercase c), "MDS Metadata Scraper" (a **third** spelling, alongside the Store's "MDS Meta
  Data Scraper" and the canonical "MDS MetaData Scraper"), "JustMail Windows" (canonical
  "JustMail for Windows") and "qBittorrent right click download" (canonical "qBittorrent Web
  Downloader"). Live customer-facing surface. Recorded on the status board log too.
- **Files:** `HANDOFF.md`. No Payhip change made by this session.
- **Unverified:** whether the association is actually *set* as the default or merely offered —
  taken from Kev's report, not seen. The Payhip deliverable PDF and the account-wide receipt
  message are both still open and undecided.

### 2026-09-13 — Payhip surveyed for the delivery note; nothing changed, two decisions needed
- **Nothing was changed on Payhip.** Read-only pass through the logged-in dashboard.
- **The delivery-note field exists and is account-wide.** `payhip.com/settings/account`
  ▸ Advanced Settings ▸ **Email Receipt**, at the bottom: Subject = "Thank you for your
  purchase!", Message = **empty**. There is **no per-product delivery note** on the product edit
  page. That kills the HQ's plan as written — pasting the JustPages delivery note there sends
  JustPages redemption steps to buyers of all seven Payhip products.
- **The deliverable is `JustPages-Download-Instructions.pdf`, 687 kb**, the product's only file.
  Contents still unread; reading it means downloading it. Since the receipt is account-wide,
  this file is the only per-product channel to a buyer, so replacing it is probably the real fix.
- **Brand finding, not fixed — branding chat's call:** the Payhip **store display name is
  "Hackitz Labs"** (two words), which the workspace root `CLAUDE.md` §2 names as wrong. The store
  *slug* is correct (`payhip.com/HackitzLabs/`). It is a live customer-facing surface. One field
  in Settings ▸ Store; not touched, because names are not this chat's to change.
- **Also seen, and deliberately not copied anywhere:** the product secret `prod_sk_FfwEZ_...` is
  displayed on the product edit page, which is where it belongs. It was **not** written into any
  file, this handoff included, per the root `CLAUDE.md` rule.
- **Files:** `HANDOFF.md` only (Next up 3 and 4 rewritten with what was found).
- **Unverified:** the contents of the deliverable PDF; whether Payhip offers a per-product
  message anywhere behind the "Beta content editor" toggle, which was not turned on.

### 2026-09-13 — 1.0.2.0 confirmed fully published
- **Verified by Kev in Partner Center:** 1.0.2.0 is fully published, not mid-certification or
  mid-rollout. Closes the open item left at the end of the entry below.
- **Files:** `HANDOFF.md` (Current state). Verification only.

### 2026-09-13 — the live Store package is 1.0.2.0, not 1.0.1.0 — my inference was wrong
- **Kev checked Partner Center: what is in the Store is `JustPages_1.0.2.0.msix`.**
- **I was wrong, and the way I was wrong is the thing this workspace keeps getting caught by.**
  Earlier today I reasoned from file dates — the live build was recorded as 1.0.1.0, that
  package was built 2026-09-02, licensing landed 09-07, therefore the shipped app had no
  licence gate while the listing sold a key — and put that on the status board twice. It was
  labelled "not confirmed against Partner Center", which is the only reason it did no damage.
  **No arrangement of file dates can tell you which package was uploaded. Only the console
  can.** A dated artefact on disk is not evidence of what a customer has.
- **What is actually true:** 1.0.2.0 was built 2026-09-10 15:53, after licensing (09-07) and
  after Print + Select Text (09-09), so **the live app has the gate, Print, Select Text and the
  menu reorg.** There is no undisclosed-expiry problem and no customer who can buy a key the
  app cannot accept. The listing and the shipped app agree.
- **What the live build does NOT have, and this is now a live defect rather than a hypothetical:**
  the single-instance handoff. In 1.0.2.0 every PDF opened from outside the app starts its own
  process, so it opens in its own window regardless of the File-menu preference — the behaviour
  Kev reported this morning — and since `_documents_open()` walks a per-process list, the
  one-document limit can be stepped over by opening documents from Explorer rather than from
  the app. Proportionate view: a leak in a gate, not something that harms a customer. Fixed in
  1.0.3.0, which is built and waiting to be submitted.
- **Files:** `HANDOFF.md`, `PRODUCT-STATUS-BOARD.md` (row + log).
- **Unverified:** whether 1.0.2.0 is *published* or still in a certification/rollout state —
  "in the store" was taken at face value. Also still unverified: that the installed 1.0.2.0
  behaves as its source does, which Help > Licence Status in the installed app would settle in
  ten seconds.

### 2026-09-13 — 1.0.3.0 built by Kev; certification note brought up to date
- **Kev ran `build-msix.ps1`** (plain, so it bumped). `AppxManifest.xml` and `APP_VERSION` are
  both 1.0.3.0 and `dist\JustPages_1.0.3.0.msix` exists (15:16). **First package to contain the
  licence gate, Print, Select Text, the menu reorg and the single-instance handoff.**
- **Checked in the build output, not claimed:** `Qt6Network.dll` (1,771,320 bytes) and
  `QtNetwork.pyd` are both in `dist\JustPages\_internal\PySide6\`, so the new Qt module that
  the single-instance code needs really did get bundled — that was the open risk from this
  morning. Package size went 88,631,569 → 88,648,204 bytes, only ~16 KB, so Qt6Network was
  largely being collected already.
- **Changed (`STORE-CERT-NOTE.txt`):** header v1.0.1.0 → **v1.0.3.0**; GENERAL TEST STEPS now
  names **Print** (File > Print..., Ctrl+P, prints with annotations) and **Select Text**, and
  says every tool is reachable from the Edit and Tools menus; a new **ONE INSTANCE PER USER —
  EXPECTED BEHAVIOUR, NOT A FAILED LAUNCH** section, because a certification tester who
  launches the app twice and sees no second window would otherwise reasonably log it as a
  defect; and one sentence in NETWORK USE saying the named pipe is inter-process communication
  inside the PC, not a network connection. **The commerce (10.8.1/10.8.2), trial and privacy
  paragraphs were not touched** — that is settled copy.
- **Changed (`CLAUDE.md`):** current version 1.0.2.0 → 1.0.3.0.
- **Privacy policy: no change needed, and that is a judgement, not a check.** The pipe carries
  file paths between two JustPages processes on the same machine; nothing new is sent over the
  network and nothing new is stored, so the published policy's claims still hold. Flagging it
  rather than deciding it quietly — if the branding chat disagrees, the page is page id 279.
- **Files:** `STORE-CERT-NOTE.txt`, `CLAUDE.md`, `HANDOFF.md`.
- **Unverified:** that the **built** 1.0.3.0 behaves like the source run — the package has not
  been installed, and no session can install it. Everything about the `.pdf` association is
  still untested end to end. The certification note's wording has not been read by anyone at
  Microsoft; it is a draft until a submission passes with it.

### 2026-09-13 — single instance verified by Kev from source
- **Verified by Kev**, running the nine-step script from the entry below on Windows with
  `python main.py`: "worked as expected". That covers the handoff (file arrives as a **tab**
  with the preference unchecked, as a **window** with it ticked), **three simultaneous opens
  from a cold start landing in one process**, the no-argument launch bringing the existing
  window forward, a killed process leaving nothing stuck, the **licence prompt appearing on the
  second document and coming to the front**, and a file arriving during that prompt opening on
  dismissal rather than being dropped. So the mutex arbitration, the 10 s retry, the foreground
  handoff, `UserAccessOption` and the pending-path queue are all now exercised on a real machine.
- **Files:** none changed. Verification only.
- **Still unverified:** everything **inside MSIX**. The source run uses `python.exe`; the
  packaged app is `JustPages.exe`, and the `.pdf` association — the only path that matters to a
  customer — currently points at PDFgear on this machine, so it has never driven JustPages.
  Re-check the handoff once a package built from this source is installed.
- **My error, recorded so it is not repeated:** the VERIFY block in the previous report had
  prose inside the fence, so pasting it into PowerShell ran a broken `python main.pyRun...` and
  then `dev-trial.py reset`. Root `CLAUDE.md` §3 already requires a pasteable block to hold the
  command **and nothing else**. Expectations belong outside the fence.

### 2026-09-13 — single instance hardened: mutex instead of listen(), and focus handoff
- **Kev tested the first version and found the guard did not hold.** On Qt 6.11.1, Windows,
  **a second `QLocalServer.listen()` on a name already in use returns True.** `QLocalServer`
  does not pass `FILE_FLAG_FIRST_PIPE_INSTANCE`, so `CreateNamedPipe` just makes another
  instance of the same pipe and two servers share one name, connections landing on whichever
  is free. Consequences he identified: the "lost a start-up race" branch was **dead code**;
  opening three PDFs at once with JustPages closed still gave three processes, three windows
  and **three separate licence counts** — the exact hole the change was meant to close; and a
  main copy busy for more than the 1.5 s connect window (opening a large file, say) left the
  late launch becoming a second main copy on the same pipe.
- **Changed — who is the main copy is now decided by a Win32 named mutex.** `_claim_primary`
  calls `CreateMutexW(NULL, FALSE, "Local\\JustPages-<digest>")` through `ctypes` and reads
  `ERROR_ALREADY_EXISTS`; only the holder listens. The kernel object exists exactly while a
  handle is open, so it cannot go stale if a process is killed, and the handle is parked in the
  module-level `_primary_mutex` for the life of the process. Off Windows it returns `None` and
  the code falls back to `listen()` arbitration, which is correct on a Unix domain socket.
- **Changed — a late launch now waits instead of giving up.** `_be_primary_or_hand_off` retries
  the handoff for **10 s** (`IPC_HANDOFF_SECONDS`, 200 ms apart), because the main copy may still
  be importing PySide6 and not listening yet; it also re-claims the mutex each pass, so if the
  main copy dies while we wait, the waiter takes over. Only if nothing answers for the full 10 s
  does it open its own window — better than a double-click doing nothing.
- **Changed — focus.** The new launch calls `AllowSetForegroundWindow(ASFW_ANY)` before handing
  over (`_allow_foreground_handoff`). Windows refuses a background process the foreground, so
  `raise_()`/`activateWindow()` in the main copy would otherwise only flash the taskbar button
  — and in the expired-trial case the licence prompt could open **behind** Explorer, which
  reads as nothing happening. The launching process was started by the user's click, so it
  still holds the right to pass focus on.
- **Changed — three smaller ones Kev listed:** `setSocketOptions(QLocalServer.UserAccessOption)`
  before `listen()`, so the pipe is limited to his Windows account rather than relying on the
  hashed name; `_on_connection` now calls `_on_ready(sock)` once immediately, to catch data
  already waiting at accept time; and **queued paths are no longer dropped** — `_deliver_paths`
  appends to `_pending_paths` and `_flush_pending_paths` polls every 500 ms with **no deadline**
  while a modal dialog is up, instead of giving up after ~10 s and silently losing the file.
- **Corrected a misleading comment.** The `removeServer` branch was commented as reclaiming a
  stale pipe. On Windows the pipe goes away with the process and `removeServer` does nothing, so
  that branch is only ever reached off Windows. The comment now says so.
- **Files:** `main.py` — `import ctypes`; the whole **Single instance** section rewritten
  (`_claim_primary`, `_allow_foreground_handoff`, `_be_primary_or_hand_off`, `_deliver_paths`,
  `_flush_pending_paths`, `_poll_pending_paths`, `_SingleInstance.__init__`, `_on_connection`)
  and `main()`. 4,134 lines / 160,051 bytes. Re-read from disk after writing.
- **Verified:** compiles (`compile()` on the source, no `.pyc`, no build). Nothing else.
- **Unverified — everything behavioural, and now including Win32 calls that cannot be exercised
  from a session:** the `ctypes` signatures for `CreateMutexW` / `AllowSetForegroundWindow`;
  that `ERROR_ALREADY_EXISTS` comes back on the second claim; that `UserAccessOption` does not
  refuse our own connection; that the foreground handoff actually brings the window forward;
  that the 10 s wait covers a cold MSIX start; and all of it **inside MSIX**, which is the only
  place the `.pdf` association is real.
- **Test-procedure correction from Kev, worth keeping:** `.pdf` on this machine is associated
  with **PDFgear** (`PDFLauncher.exe "%1"`), so double-clicking tests PDFgear, not JustPages.
  Use right-click ▸ Open with, or a second terminal — same argv and pipe path. If the
  association is later pointed at a built `JustPages.exe`, Task Manager shows `JustPages.exe`,
  not `python.exe`, and **any exe built before today has no pipe code and will always open its
  own window.** Also: with several windows open, arriving files go to the newest window, not
  the last-used one, so in the tests below step 4's tabs land in the step-3 window.
- **Manual test script (source run, no build) — run each "open" as `python main.py "<path>"`
  from a second terminal, or right-click ▸ Open with ▸ JustPages:**
  1. `python main.py` — leave it open with a document.
  2. Open a PDF from a second terminal → a **new tab**, no second window, one `python.exe`.
  3. File ▸ tick "Open each file in a new window", open another → a new **window**, still one
     process.
  4. Untick. Open three PDFs at once → three tabs, one process, any order.
  5. **The case that was broken:** close JustPages entirely, then start three at once → exactly
     **one** process and one window with three tabs. Before the mutex this gave three of each.
  6. With it open, run `python main.py` with no argument → the existing window comes forward,
     no second copy.
  7. Kill `python.exe` in Task Manager, then open a PDF → normal start.
  8. `python dev-trial.py expire`, then open one PDF and a second → the **licence prompt on the
     second**, and it should come to the **front**, not sit behind. Then `python dev-trial.py reset`.
  9. While the licence prompt is up, open another PDF → it must open **when you dismiss the
     dialog**, not be dropped.

### 2026-09-13 — PDFs opened from Explorer now become tabs (single instance)
- **Kev's report:** "Open each file in a new window" is unchecked, yet PDFs opened from
  Windows still open in a new window. **His read was right, and the setting was never the
  cause.** `main()` unconditionally built a `QApplication` + `MainWindow` for every launch and
  there was no single-instance mechanism anywhere in `main.py` — no `QLocalServer`,
  `QLocalSocket` or `QSharedMemory`. Windows starts a new process per double-click, so the
  branch in `open_file` (`self._open_in_new_window and not force_here and self.tabs.count() > 0`)
  was never reached: a fresh process has zero tabs and its own window. The separate window came
  from it being a separate *program*.
- **Also found by the same read, and it is a licensing hole:** `_documents_open()` walks the
  module-level `_open_windows`, which exists per process. Two PDFs double-clicked from Explorer
  after the trial ends were two processes each counting zero open documents, so **the one-
  document gate could be walked past from outside the app.** The View ▸ New Window bypass was
  closed in 09-07; this one was never tested because nobody looked cross-process. Single
  instance closes it as a side effect — that handshake is now load-bearing for the gate.
- **Changed (`main.py`):** new **Single instance** section above `main()` — `_ipc_server_name`
  (pipe name is `JustPages-` + sha256 of the user's AppData path, so two Windows accounts never
  share one), `_paths_from_argv`, `_hand_off_to_running_instance`, `_receiving_window`,
  `_deliver_paths`, and `class _SingleInstance(QObject)`. `main()` now: create `QApplication`
  → try to hand our paths to a running instance and return if it takes them → otherwise listen
  and be the primary → open the files. Kev chose **always one instance** (a Start-menu launch
  hands over too, not just a file open). Imports: `QTimer` added to the QtCore list and a new
  `from PySide6.QtNetwork import QLocalServer, QLocalSocket`.
- **Behaviour, deliberately:** the received file goes through `open_file` like any other, so
  the **existing preference still decides** — unchecked gives a tab, checked gives a window.
  View ▸ New Window and tab tear-off are untouched; those are windows inside one process.
  Delivery is deferred while a modal dialog is up (password prompt, licence dialog,
  unsaved-changes question) rather than re-entering `open_file` underneath it — it re-checks
  every 500 ms for ~10 s, then drops the paths.
- **Two smaller fixes in the same edit:** `main()` only ever read `sys.argv[1]`, so selecting
  several PDFs and pressing Enter dropped all but the first — it now opens every file argument.
  And with multiple windows open, an external file goes to the newest window (`_open_windows[-1]`),
  not the last-used one; Qt reports no active window while Explorer has focus. Say if that
  should be last-used instead — it needs a few lines tracking activation.
- **NEW DEPENDENCIES:** none via pip, but `PySide6.QtNetwork` is imported for the first time,
  so PyInstaller will now pull `Qt6Network.dll` into the package. The `.spec` needs no change
  (it is a plain import, not a hidden one) but **the package will be slightly larger and this
  is the thing most likely to surprise the next build.**
- **Files:** `main.py` (QtCore import, QtNetwork import, the Single instance section,
  `main()`, `__main__`). 4,009 lines / 155,232 bytes. Re-read from disk after writing.
- **Verified:** the file compiles — `compile()` on the source, no `.pyc` written, no build.
  Every anchor matched exactly once or the patch would have written nothing.
- **Unverified — all of it needs `python main.py` on Windows:** the pipe has never been
  opened. Specifically: (a) that a second launch hands over instead of opening its own window;
  (b) that the handed-over file lands as a **tab** with the preference unchecked, and as a
  **window** with it checked; (c) that the running window comes to the front — Windows may
  refuse the foreground and just flash the taskbar; (d) that a stale pipe after a crash or Task
  Manager kill is reclaimed rather than leaving the app unable to start; (e) `sock.readAll().data()`
  and `QLocalServer.removeServer` behave as expected under PySide6; (f) that it still works
  **inside MSIX**, which is the only place the `.pdf` association is real — named pipes are fine
  for a `runFullTrust` package, but that is reasoning, not a test.
- **Manual test script (source run, no build):**
  1. `python main.py` — leave it open with a document.
  2. Double-click a PDF in Explorer → expect a **new tab** in that window, no second window,
     one `python.exe` in Task Manager.
  3. File ▸ tick "Open each file in a new window", double-click another PDF → expect a new
     **window**, still one process.
  4. Untick it. Select three PDFs in Explorer, press Enter → expect three tabs.
  5. Close JustPages, double-click a PDF → expect it to start and open normally.
  6. With JustPages open, launch it from the Start menu → expect the existing window to come
     forward, not a second copy.
  7. Kill it in Task Manager, then double-click a PDF → expect a normal start (stale pipe).
  8. After the trial has ended (`python dev-trial.py expire`), open one PDF from Explorer, then
     a second → expect the **licence prompt on the second**, where before it opened.

### 2026-09-10 — Select Text tool added; toolbar tidied; Edit/Tools/Pages menus (source only)
- **Kev asked for a way to select and copy text** from work PDFs (names, addresses) and said
  the toolbar row (undo/redo/pages/highlight/pen/…) looked unprofessional and "should be in
  tools"; he chose "tidy it up, and keep the right-click hide." Grep first confirmed there was
  no select-text or copy path in the app at all before this.
- **Changed (`main.py`):**
  - **Select Text** — new checkable `text` tool. `PageView` drags a blue rubber-band;
    `PdfDocument.selected_text(page_index, rect_pdf)` returns the words intersecting the rect in
    reading order (grouped by block/line, sorted by word no); `PageView._select_text` joins
    them and copies to the clipboard with a status-bar confirmation. `keyPressEvent` re-copies
    the last selection on Ctrl+C. I-beam cursor while the tool is active.
  - **Toolbar reorg** — flat row of buttons collapsed into grouped dropdowns: **Undo · Redo |
    Select Text · Pan | Annotate ▾** (highlight/pen/note/rect/oval/delete + colour) **| Edit ▾**
    (edit text / replace image + redact) **| Pages ▾ |** find box + prev/next. `QToolBar`
    renamed from "Main" to "Toolbar" with `objectName "MainToolbar"`; right-click still hides
    it (that was the "wrong name" Kev meant).
  - **Menus** — new **&Edit** menu (Undo, Redo, Select Text, Find/Find Next/Find Previous) and
    an expanded **&Tools** menu mirroring every tool + a Pages submenu, so no action lives only
    on the toolbar.
- **Closes a listing gap too:** "select text / copy" is the kind of thing a PDF reader is
  expected to do; the app had none.
- **Files:** `main.py` (import unchanged; `render_page_qimage` already present from Print;
  `selected_text`, `_select_text`, `_status`, `keyPressEvent`; toolbar rebuild; Edit/Tools/Pages
  menus; I-beam cursor in `_apply_tool_to_current`). ~3,855 lines now.
- **Unverified:** no build or run (Kev's rule) — reviewed by hand only. Ships together with
  Print on the next `build-msix.ps1`. Uses PySide6 unscoped enum aliases (`Qt.IBeamCursor`,
  `QKeySequence.Copy`) — confirm on the first `python main.py` run, and test that a drag over
  real text copies the expected words and that the right-click hide/show still works.

### 2026-09-09 — Print feature added (source only); Submission 10 now live
- **Changed:** added Print to `main.py` — `MainWindow.print_document` (File ▸ Print…,
  Ctrl+P; QPrinter(HighResolution)/QPrintDialog, page-range via `setFromTo`, each page
  rasterised with annotations at up to 300 dpi through the new
  `PdfDocument.render_page_qimage`), the File-menu action, and the
  `from PySide6.QtPrintSupport import QPrinter, QPrintDialog` import. Version NOT hand-edited
  — `build-msix.ps1` owns the bump.
- **Closes a gap:** the live listing already advertised "Print or save an updated copy" but
  the app had no print code at all (confirmed by grep before adding).
- **Also:** Submission 10 (listing + v1.0.1.0 cert note) passed certification and is live
  (Kev, 2026-09-09).
- **Files:** `main.py` (import; `render_page_qimage`; File-menu Print action;
  `print_document`).
- **Unverified:** no build or run this session (Kev's rule). Print code reviewed by hand
  only. It uses PySide6's unscoped QPrinter enum aliases (`HighResolution`, `PageRange`) and
  `painter.viewport()` for the printable rect — confirm on first `python main.py` run and a
  test print (incl. a page range and a Print-to-PDF).

### 2026-09-09 — Submission 10 submitted for certification
- **Changed:** clicked Submit for certification on Submission 10 (Kev approved). It is the
  metadata-only update prepared earlier today (listing + cert note; same 1.0.1.0 binary).
  Partner Center now shows Certification status (Submission -> Pre-processing ->
  Certification -> Publishing); set to publish automatically on pass.
- **Files:** none (Partner Center action only).
- **Unverified:** the certification outcome — pending Microsoft review (a few hours to 3
  business days).

### 2026-09-09 — doc fixes; Store listing + cert note synced to canonical (Submission 10 draft)
- **Changed (docs):** platform `Windows apps\CLAUDE.md` licensing table — the JustPages row
  was "❌ none, no licensing code"; corrected to "✅ Worker (`verify_license_key` → the
  Cloudflare Worker, product `justpages`), built + verified 2026-09-07", and the
  "**two** … nothing checking them" line → "**one** — JustMail for Windows". App `CLAUDE.md`
  — `main.py` size `~127 KB / 3,200` → `~138 KB / 3,660` (actual 3,663 lines / 141,184
  bytes), and the `main.py:33` line reference replaced with the `APP_VERSION` symbol. Both
  re-read from disk to confirm the writes stuck (Nextcloud).
- **Changed (Partner Center, Submission 10 draft — metadata only, reuses 1.0.1.0 package):**
  Store listing (en-US) synced to canonical HQ `Microsoft Store Listing.md` — description
  funding framing corrected (pre-correction "simply lapses after two years" wording
  replaced), additional-licence-terms and what's-new gained the funding sentence, product
  features set to the canonical 8 (was 1 old "Private and local" item), keywords set to the
  canonical 7 (removed "redact PDF" and "privacy-first PDF app"; added sign pdf / merge pdf /
  pdf forms). Certification note (Additional Testing Info) replaced from the stale v0.9.1.0
  text with the v1.0.1.0 `STORE-CERT-NOTE.txt` content (correct Worker URL, once-only network
  use, documents-not-tabs, current privacy URL). Both Saves completed and re-read from the
  server.
- **Files/surfaces:** `Windows apps\CLAUDE.md`, `pdf\CLAUDE.md`; Partner Center Submission 10
  Store listing + Additional Testing Info; this `HANDOFF.md`.
- **Held for Kev:** "Submit for certification" (irreversible/public) — not clicked.
- **Brand-shaped, flagged not fixed:** listing screenshots are the older UI; store logos may
  be the old monogram.
- **Unverified:** no build run; the in-app licence strings were not seen on screen this
  session. The listing and cert-note edits WERE re-read from the server after saving.

### 2026-09-07 — licence term reframed: what it buys, not what it takes away
- **Kev's correction, and it is the framing to keep:** *"it's for continued development. Not
  a subscription, it's to keep it alive and updated so it stays working and relevant."* The
  copy published an hour earlier was accurate but sold nothing — "it simply stops after two
  years" describes a limitation. The two years are what fund updates, fixes and Windows
  compatibility. Recorded as a rule in the HQ canonical copy so it survives a `/clear`.
- **Also from Kev: nobody has installed the app yet.** The grandfathering risk raised in the
  previous entry is moot; noted under Blocked / waiting on so it is not re-litigated.
- **Changed (live):** website `apps` **277** — the pricing block is now two paragraphs, the
  second carrying the funding rationale; the licence card note reads "Valid 2 years — not a
  subscription. Funds ongoing updates." Cache purged, public page verified.
  **Payhip `FfwEZ`** — the term paragraph replaced; "valid for 2 years from activation"
  shortened to "valid for 2 years". Public page verified.
- **Note on Payhip's editor:** Quill did **not** sync the hidden `p_desc` field on the second
  edit, though it had on the first. Setting `.ql-editor` innerHTML alone would have saved the
  OLD description. Always call `Quill.find(container).update()` and then assert that
  `input[name="p_desc"]` contains the new text **before** clicking Save Changes.
- **Changed (local):** HQ `Product Description.md` (canonical rule rewritten with Kev's
  wording), HQ `Microsoft Store Listing.md` (description, additional licence terms, what's
  new), `STORE-CERT-NOTE.txt`, `main.py` expired-licence string.
- **Created earlier this session:** HQ `Store Listing\Microsoft Store Listing.md` — paste-ready
  Partner Center fields, all within their character caps.
- **Verified:** `py_compile` on `main.py`; both live pages re-read after publishing.
- **Unverified:** the in-app licence strings have still never been seen on screen.

### 2026-09-07 — copy sync across surfaces; the "one-time" problem
- **Found, and it mattered more than the tabs wording:** every customer-facing surface called
  the licence **"one-time"** while the code expires it after 730 days, and **no surface
  disclosed the term at all**. Undisclosed expiry contradicts the buy-once promise
  HackitzLabs is built on, and buyers would have discovered it in Sep 2028. **Kev's decision:
  keep 730 days and disclose it plainly everywhere.**
- **Also found:** Payhip's description never said it was selling a *licence key* — it read as
  though the buyer was purchasing the application, with "Open PDF documents in tabs" listed
  as one plain feature. Someone could pay $4.99 expecting a download. **Kev confirmed: Payhip
  sells an unlock key only; the app is free from the Microsoft Store.**
- **Created:** the canonical copy that did not exist —
  HQ `01-Products\JustPages for Windows\Store Listing\Product Description.md`. It is now the
  source of truth, and lists every surface that carries the copy and its state.
- **Changed (live):** website `apps` CPT **277** — pricing paragraph and licence card
  rewritten, `_hz_price_model` updated, and the empty `_hz_version` / `_hz_last_updated`
  filled in (1.0.1 / 2026-09-07). SpeedyCache purged; public page verified.
  **Payhip `FfwEZ` description** replaced — now opens with "This is a licence key for
  JustPages — not the app itself", states $4.99 for 2 years, and explains redemption. Public
  product page verified.
- **Changed (local):** `main.py` — four licence strings now state the term (the gate prompt no
  longer says "one-time", the buy button reads "$4.99 for 2 years", and both status lines name
  the term). `STORE-CERT-NOTE.txt`, `LICENSING-SETUP.md`, `CLAUDE.md`, HQ `STATUS.md`.
- **Verified:** `py_compile` passes on `main.py`; both live pages re-read after publishing and
  confirmed serving the new copy.
- **Unverified:** the four changed in-app strings have not been seen on screen — no build, and
  the app was not relaunched.
- **Still out of date:** the **Microsoft Store listing** and the **Payhip delivery note**, plus
  the Payhip deliverable PDF. All three are recorded in Next up.

### 2026-09-07 — privacy policy corrected live; three docs were wrong about it
- **Changed (live site):** `https://hackitzlabs.net/justpages-windows-privacy/` (page id 279)
  — rewrote §3b "License verification" and added one sentence to §2 "Data stored on your
  device". Published via `wp.apiFetch` from a logged-in wp-admin tab, SpeedyCache purged, and
  the public page re-fetched to confirm it serves the new text. All 11 `<h2>` sections intact.
- **Found — the docs were wrong about the live page.** `CLAUDE.md`, `HANDOFF.md` and
  `LICENSING-SETUP.md` all said the policy claimed the app "works fully offline, collects
  nothing". **The word "offline" was not on the page**, and a licensing-aware policy had
  existed since 2026-08-14. That stale claim was repeated into this session's own notes
  before the live page was actually read. **Check a live page before trusting a doc about it.**
- **What was really wrong, and is now fixed:** (a) the gate described as a limit on *tabs* —
  the exact flaw removed from the code, and a customer could have read it as sanctioning the
  separate-window bypass; (b) "sends that key to our payment provider, Payhip" — it goes to
  the Worker, which never lets the app touch Payhip; (c) no mention that the response returns
  the buyer's email, which the app stores on disk; (d) no statement that verification happens
  **once**, which is the strongest privacy claim the app can make.
- **`STORE-CERT-NOTE.txt`:** also not what the docs claimed — its NETWORK USE section already
  covered activation. Genuinely fixed: header version v0.9.1.0 → v1.0.1.0, tabs-vs-documents
  wording, a sharper NETWORK USE naming the Worker and the once-only check, and a **privacy
  URL still on the retired `hackitz.ca` domain** that would otherwise have gone to Partner
  Center.
- **Files:** live page 279, `STORE-CERT-NOTE.txt`, `CLAUDE.md`, `LICENSING-SETUP.md`,
  `HANDOFF.md`, `..\..\SUPPORT-AND-PRIVACY-URLS.md`
- **Unverified:** nothing outstanding for this change — the live page was read back after
  publishing. The Partner Center declaration itself has not been submitted.

### 2026-09-07 — real key activated; licensing fully verified
- **Verified by Kev:** a real licence key purchased through Payhip activated correctly
  against the live Worker. That was the last unwalked branch — the success path. Combined
  with the earlier run (trial expiry, the one-document gate, View ▸ New Window, a rejected
  key, a tampered record), **every branch of the licensing code has now been exercised on a
  real machine.**
- **Consequence:** the code is no longer the risk. `PAYHIP_SECRET_JUSTPAGES` is proven good
  end to end, not just present. What blocks a ship is documentation: the privacy policy, the
  Partner Center commerce declaration, and `STORE-CERT-NOTE.txt`.
- **Files:** none changed. Verification only.

### 2026-09-07 — licensing verified end to end by Kev
- **Verified by Kev**, running `dev-trial.py` and the app by hand: the record folder resolved
  correctly (`settings.json` found alongside it), `expire` backdated the trial, Licence Status
  read "Trial ended", one document opened free, a **second document was blocked**, it stayed
  blocked with **View ▸ New Window on** — the bypass the original plan would have had — a junk
  key was rejected against the live Worker with the UI staying responsive, and a **tampered
  record was ignored** rather than honoured.
- **Still unverified:** a successful activation with a real purchased key. Every failure path
  was walked; the success path was not. Also no build has been run.
- **Files:** none changed. Verification only.

### 2026-09-07 — Worker live; trial test corrected; dev-trial.py added
- **Verified by Kev:** `PAYHIP_SECRET_JUSTPAGES` set and `wrangler deploy` run. `/health`
  returns `{"ok":true,"products":["just-cache","retab","qbittorrent","justpages"]}`.
  `python main.py` launches with the licensing code in it and exits clean — the only console
  output is a pre-existing `QMouseEvent.pos()` DeprecationWarning at `PageView` (not new).
- **Found — the trial test was writing to the wrong folder.** Backdating
  `%AppData%\JustPages\license.json` by hand appeared to work but changed nothing: the app
  still reported "30 of 30 days left". Qt's `AppDataLocation` on Windows already ends in the
  application name, and all three path helpers then join `"JustPages"` onto it, so the app's
  real folder is **`%AppData%\JustPages\JustPages\`**. `_appdata_dir()` is byte-identical to
  the pre-existing `_settings_path()`, so **the app is self-consistent and no app code was
  changed** — the fault was entirely in the hand-written test command.
- **Changed:** Added `dev-trial.py` (dev-only; `show` / `expire` / `reset` / `tamper`) which
  derives the folder by constructing a QApplication with the same name `main()` sets, so the
  path can never drift from the app's again. Recorded the trap in `CLAUDE.md` traps.
- **Files:** `dev-trial.py` (new), `CLAUDE.md`, `HANDOFF.md`
- **Unverified:** The gate itself, the unlock prompt, the dialog, the trial countdown and the
  tamper rejection are all still untested — the test that was supposed to exercise them was
  the one that silently did nothing.
- **Housekeeping:** `_to_delete\` now holds `verify.php` and a stray `__pycache__` of Linux
  `.pyc` files. Delete the folder.

### 2026-09-07 — licensing implemented (Worker + trial + gate)
- **Changed:** Added `justpages` to the Worker's `PRODUCTS` map (`link: 'FfwEZ'`,
  `secretVar: 'PAYHIP_SECRET_JUSTPAGES'`) and listed the new secret in `wrangler.toml`.
  In `main.py`: a licensing block before `parse_page_range` (config constants, HMAC-signed
  `license.json` store, registry-mirrored first-run date, `verify_license_key` over
  `urllib`, a `QThread` worker so activation never freezes the UI, and `LicenseDialog`);
  `Help ▸ Unlock JustPages…` and `Help ▸ Licence Status…`; and `_documents_open()`,
  `_gate_new_document()` and the gate call in `open_file`. `verify.php` moved to
  `_to_delete\`. `LICENSING-SETUP.md` rewritten from scratch.
- **Decisions (Kev, this session):** keep the gate as designed (free = one document at a
  time, 30-day full trial); term **2 years from activation**; **verify once at activation
  only** — no launch check, no periodic re-check.
- **Found — the plan had a hole.** `LICENSING-SETUP.md` described the gate as a limit on
  tabs, but `open_file` defaults to opening each file in *its own window*
  (`_open_in_new_window`), so counting `self.tabs.count()` would have been bypassable by
  flipping View ▸ New Window. The gate counts documents across `_open_windows` instead.
  Every open path (menu, Recent, `sys.argv`, produced results) routes through `open_file`,
  so one check covers all of them; it sits *before* the new-window branch so a blocked open
  cannot leave an empty window behind.
- **Files:** `main.py`, `LICENSING-SETUP.md`, `CLAUDE.md`, `HANDOFF.md`,
  `..\..\chrome extension\licence-proxy\src\worker.js`, `wrangler.toml`
- **Verified:** `python -m py_compile main.py` passes, and `pyflakes` reports no new
  findings (the two it reports, an unused `QPointF` import and an unused local at ~2677,
  both predate this change — checked against a pre-edit copy). Every edit was read back
  from disk after writing.
- **Unverified:** Everything else. The app was never launched, no build was run, no key was
  ever activated, and `PAYHIP_SECRET_JUSTPAGES` is not set — so activation currently returns
  503 by design. The trial countdown, the HMAC record, the registry mirror, the gate prompt
  and the dialog are all untested.
- **Blocking a ship:** the Worker secret, the privacy-policy rewrite, and the Partner Center
  commerce declaration. See `LICENSING-SETUP.md` "Before this can ship".

### 2026-09-07 — licensing audit
- **Changed:** Payhip status verified against the dashboard and the app source; findings
  recorded in `CLAUDE.md` and `..\..\SECRETS-INVENTORY.md`.
- **Files:** `CLAUDE.md`
- **Unverified:** No build, no activation test. The Payhip settings were read, not changed.

### 2026-09-07 — workspace-wide documentation pass
- **Changed:** This project got a `CLAUDE.md` (or had its existing one restructured) as part
  of the three-tier standards system, and this `HANDOFF.md` was created. No product code was
  touched.
- **Files:** `CLAUDE.md`, `HANDOFF.md`
- **Unverified:** Nothing was built or run. Everything in Current state is drawn from reading
  the repo and its docs, not from a build.
