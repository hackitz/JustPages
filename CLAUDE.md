# CLAUDE.md — JustPages for Windows

> **Git runs on the LAPTOP only.** Only the laptop has `.git` folders (Nextcloud excludes `.git`,
> so the desktop copy has none). On the desktop (hackitz-desktop, user `hackit`) never run any git
> command, never `git init`, and never create a `.git` folder: a missing `.git` means you are on the
> desktop, not that the repo needs creating. Kev commits on the laptop himself (weekly `commit-all.ps1`).

> **Read `HANDOFF.md` first. Update it last.** It sits beside this file and holds where the
> project actually is — current state, what's next, what's blocked, what was already ruled
> out, and the session log. Updating it is what makes running `/clear` safe. Contract in the
> workspace root `CLAUDE.md` §11.
>
> **Build:** the exact command for this and every other project is in `BUILD-COMMANDS.md` at
> the workspace root. **Never run a build** — hand Kev the command in a fenced block.


## HackitzLabs standards

Read `../../CLAUDE.md` (brand, identity, workflow, business model) and `../CLAUDE.md`
(Windows standards, including every MSIX/Store rule) first. They are not repeated here.
**Do not build. Do not commit. Read files back from disk — this tree is on Nextcloud.**

Product name is **JustPages for Windows**. The folder is called `pdf`; that is a path, not
a name. Never use "pdf" in anything user-facing.

---

## What this is

A desktop PDF reader/editor. **Python 3.10+ · PySide6 (Qt 6) · PyMuPDF (`fitz`)**, packaged
with PyInstaller → `makeappx.exe` into MSIX for the Microsoft Store.

`main.py` is the entire application — about 361 KB and 8,860 lines (2026-09-20). **Anchor edits to
symbol names** (`PdfDocument`, `PageView`, `MainWindow`), never line numbers.

Versions (2026-12-28): **1.0.19.0 live** in the Microsoft Store; **1.0.21.0 submitted and in
review** (submission 25), not live yet (`AppxManifest.xml` `Identity` says 1.0.21.0).
`HANDOFF.md` has the current detail. The version of record is `AppxManifest.xml`
`Identity`, mirrored as the `APP_VERSION` constant near the top of `main.py`. `build-msix.ps1` keeps the two in
sync — do not hand-edit one of them.

---

**Shipping a release: follow `RELEASE-CHECKLIST.md` in this folder**, in order. Every step
in it exists because skipping it cost a release.

## Build — Kev runs this, not you

The Store package:

```powershell
cd "D:\Nextcloud\0-Apps i'm working on\Windows apps\pdf"
powershell -ExecutionPolicy Bypass -File .\build-msix.ps1
```

Flags: `-NoBump`, `-Version 1.2.0.0`. Each run auto-bumps the third version field and
rewrites both `AppxManifest.xml` and `APP_VERSION` in `main.py`.

Run from source:

```powershell
python -m pip install -r requirements.txt
python main.py
```

---

## Packaging identity

- Identity Name: `HackitzLabs.JustPages`
- PublisherDisplayName: `HackitzLabs`
- Package Family Name: `HackitzLabs.JustPages_32ap6wdydkwra`
- Store product ID: `9NBQ39WBW1TQ`
- `x64`; `Windows.Desktop` MinVersion `10.0.17763.0`, MaxVersionTested `10.0.22621.0`
- `rescap:runFullTrust`, `Windows.FullTrustApplication`, `.pdf` file type association

No certificate password exists in this tree. The Store signs the package — see
`../CLAUDE.md`, "MSIX and Microsoft Store rules".

---

## Copyright licence — JustPages is AGPL-3.0 (decided 2026-12-03)

**Do not propose making this closed-source again, and do not remove the licence notices.**

JustPages links PyMuPDF, which Artifex dual-licenses: AGPL-3.0, or a paid commercial
licence. There is no third option. Artifex was contacted on 2026-09-24 about commercial
terms and never replied, and no price is published anywhere - their distribution tiers say
"per-copy cost with a quarterly minimum fee, contact sales", which is aimed at volume
customers. Rather than ship in violation, JustPages takes the AGPL route.

Replacing the engine was considered and rejected: `main.py` carries **218 `fitz.`
references**, including every annotation type, `apply_redactions` (which IS the Edit Text
implementation), all six form-widget types, encryption, TOC, links, pixmaps and fonts.
`pdf2docx` also hard-requires `PyMuPDF>=1.26.7`, so Word export dies with it. A free stack
(pypdfium2 + pikepdf + pdfminer.six) would be months of work and a less capable app.

**What this obliges, every release:**

- `LICENSE` (full AGPL-3.0 text) stays in the repo root.
- The notice at the top of `main.py` and the licence + source lines in `show_about()` stay.
- `SOURCE_URL` in `main.py` points at the public repo; Help > About shows it.
- The source for each shipped build is published and **tagged to match the version**
  (`v1.0.14.0`), including `JustPages.spec` and `build-msix.ps1` - build scripts are part
  of the Corresponding Source.
- The Store's Additional license terms carry the AGPL grant and the source URL.
- Any new dependency must be AGPL-compatible. PySide6 (LGPL-3.0), pdf2docx and python-docx
  (MIT) all are.

**What it does NOT change:** the $4.99 Payhip licence still gates tabs, and that is allowed.
The AGPL governs the source, not what features a build enables. Someone may legally build a
gate-free JustPages from this source; they may not call it JustPages or HackitzLabs, because
trademarks are not licensed under the AGPL.

AGPL section 13 (network use) does not apply to a desktop app. It would if JustPages ever
gained a server component.

---

## Licensing — implemented 2026-09-07, **SHIPPED in 1.0.4.0** (live 2026-09-13)

Sold through **Payhip** - one payment at checkout, never a subscription - product code
`FfwEZ`, **$4.99**. "Generate unique license keys for each sale" is **on**.
**The rail is not the term: this licence lasts 2 years.** Do not shorten this to "buy-once"
(corrected 2026-09-13 by the branding chat; the phrase was here twice).

**The gate, as built (CHANGED 2026-11-05):** reading is never gated - a reader without a
licence can open **as many documents as they like, each in its own window**. What the licence
buys is **tabs**: more than one document inside a single window. 30 days fully
unlocked; after that tabs need the licence, **valid 2 years from
activation**. Constants live together at the top of the licensing block in `main.py`
(`TRIAL_DAYS`, `LICENSE_TERM_DAYS`, `FREE_TABS_LIMIT`).

Verification goes to the **Cloudflare Worker**, never straight to Payhip:
`https://hackitzlabs-licence.hackitzlabs.workers.dev/v1/license/verify`, product key
`justpages`. The Worker holds the secret and exposes verify only.
**Never put a `prod_sk_...` value in this folder.**

**The licence lasts 2 years (`LICENSE_TERM_DAYS = 730`) and every customer-facing surface
must say so.** Never write **one-time · one-time purchase · permanent · permanently ·
lifetime · forever · for good · yours to keep · never expires · buy it once · buy-once**
over it **at all** - that is the hard-block list in
`folder-for-branding\HackitzLabs-HQ\00-HQ\Pricing Statement (canonical copy).md`, not a
set of words that become acceptable with a term beside them. This paragraph used to say
"never write one-time *without the term beside it*", which contradicted the block list, and
to appeal to "the buy-once promise" - there is no such promise on this product. Corrected
2026-09-13. The canonical copy lives in
`folder-for-branding\HackitzLabs-HQ\01-Products\JustPages for Windows\Store Listing\Product Description.md`;
change it there first, then push to every surface listed in that file.

**The app touches the network exactly once — when the user clicks Activate.** No
launch-time check, no periodic re-verification, no telemetry. That is a deliberate decision;
do not add a re-check without redoing the privacy policy.

**The gate is per window, and never refuses to open a document.** `open_file` is the single
choke point (menu, Recent, command line and produced results all route through it). Without a
licence, a window that already holds a document spawns a new one instead of adding a tab -
`wants_new_window = self._open_in_new_window or not self._tabs_unlocked()`. Nothing is blocked
and no dialog appears on the reading path.

**The only place the licence is offered is View ▸ "Open each file in a new window".** Turning
that preference OFF is a request for tabs, so an unlicensed reader gets `_offer_tabs_licence()`
and the tick is put back if they decline. Turning it ON is always allowed.

**History, so nobody "restores" it:** until 2026-11-05 the gate counted documents across every
window (`_documents_open()` walking `_open_windows`) and refused to open a second document at
all; the windows-vs-tabs preference was deliberately not a way around it. Kev changed the model
deliberately - it put a paywall on the job the app exists to do. `_documents_open()` and
`_gate_new_document()` are gone.

**The single-instance handshake in `main()` is no longer load-bearing for the licence**, but
keep it: it is what makes a PDF opened from Explorer land in a tab of the running copy for a
licensed reader, instead of starting a second process.

Licence state is `%AppData%\JustPages\license.json`, HMAC-signed, **separate from
`settings.json`** because each window caches its own settings copy and two windows saving
can clobber it. First-run date is mirrored in the registry via `QSettings`; the earlier of
the two wins. The signing key is obfuscation, not security — it ships in the app.

`verify.php` has been moved to `_to_delete\` and should be deleted. It was an unconfigured
proxy on a retired `hackitz.ca` URL. `LICENSING-SETUP.md` now describes what was actually
built, including the three things still blocking a ship: the Worker secret, the privacy
policy, and the Partner Center commerce declaration.

---

## Key files

- `main.py` — the whole app
- `dev-trial.py` — dev-only tool to inspect/expire/reset/tamper the licence record.
  Not shipped: `JustPages.spec` analyses `main.py` only and nothing imports it.
- `AppxManifest.xml` — Store identity and version of record
- `build-msix.ps1` — the ship build; owns version bumping
- `NOTES.md` — developer handoff: architecture, decisions, gotchas, TODOs
- `DESIGN.md` — architecture + roadmap; numbered sections referenced by NOTES
  (§3 module split, §8 Privacy, §10 Accessibility, §12 Construction, §14 Windows & tabs)
- `MSIX-SETUP.md` — Partner Center identity + packaging walkthrough
- `STORE-CERT-NOTE.txt` — text for Partner Center "Notes for certification"
- `index.html` — a self-contained marketing/landing page

---

## Traps — do not "fix" these

- **Pictures that are part of the page are lifted out lazily** (`page_image_at` selects,
  `ensure_movable` / `detach_page_image` lift on first change). A shared image is removed from
  one page by pointing that page at a private emptied copy - never `delete_image` on a shared
  xref, which empties it on every page. MuPDF leaves a 1x1 placeholder after `delete_image`;
  `image_at` / `page_image_at` skip it.
- **Two coordinate systems.** What is on screen is the page *as shown*; annotations, text
  extraction, text/picture insertion and redaction all use *unrotated page* coordinates. They
  differ on any page turned with Rotate. `PageView._scene_to_pdf` / `_scene_rect_to_pdf` return
  page coordinates and `_pdf_rect_to_scene` goes back; `PdfDocument._to_vis` / `_to_page` lay
  things out "as the reader sees them". Anything shaped by what the user sees (a picture's width,
  a text box growing right, a tick) is built in visible space and converted. **Exception:**
  `get_links()` reports link boxes as shown while `insert_link()` takes page coordinates -
  `page_links()` converts. Never pass `page.rect` bounds to an annotation on a rotated page; use
  `unrot_bounds()`.
- **In-place Save cannot always be incremental** (only on the very file the document was opened
  from - not after Save As, the Protect-Original copy, or Undo). `PdfDocument.save` falls back to
  a full copy + `os.replace` + re-open. Don't "simplify" it back to one `save(incremental=True)`.
- **Editing page text removes letters only, with hairline redactions through character
  centres.** A redaction removes any character its box *touches* (tested: 40% overlap is enough),
  so redacting a whole line box also eats the neighbouring line. Keep `images=NONE`,
  `graphics=LINE_ART_NONE`, and the link put-back in `_apply_text_erase` (MuPDF drops links that
  touch a redaction).
- **New links only show up after the document is re-read** (`_reload_from_memory`) - a MuPDF
  quirk; `get_links()` doesn't list a link inserted in memory until then.
- **Keep the Page in a local before changing an annotation made from it.**
  `getattr(self.doc[i], "add_..._annot")(...)` followed by `set_colors` raised "weakly-referenced
  object no longer exists" on PyMuPDF 1.26/1.28. `page = self.doc[i]; a = page.add_..._annot(...)`.
- **Replace Image must never redact text or line art.** It removes a once-used picture with
  `delete_image`, and a shared/inline one with `PDF_REDACT_IMAGE_PIXELS` +
  `PDF_REDACT_LINE_ART_NONE` + `PDF_REDACT_TEXT_NONE`. And it targets the **top-most** picture
  (`image_at`, drawing order) - the old code hit the full-page scan under a logo.
- **Pictures, signatures and text boxes are annotations, on purpose** (image stamps and
  FreeText), so they stay movable. Final Copy bakes them. Image stamps need **PyMuPDF 1.26+**
  (`IMAGE_STAMPS`); below that a picture is burned into the page and can't move.
- **Ink and Line annotations refuse `set_rect`.** `_rebuild_vertex_annot` moves them by
  rebuilding from transformed vertices, which gives them a new xref - always use the xref
  `move_resize_object` returns.
- **FreeText bold/italic don't survive an update** in MuPDF (a bold face name is rewritten to the
  regular one), so only Helvetica/Times/Courier are offered. Don't add bold without re-testing.
- **Ctrl+V is handled in `PageView.keyPressEvent`, not by a menu shortcut**, so it never steals
  paste from the Find box or a form field. The "\tCtrl+V" in the menu text only displays it.
- **One JustPages per Windows user — by design.** `main()` opens a named pipe
  (`JustPages-<sha256 of the user's AppData path>`); a second launch hands its file paths over
  and exits. That is what makes a PDF opened from Explorer land in a **tab**, and it is
  load-bearing for the licence gate (see Licensing). Multiple windows still work — they are
  windows inside the one process.
- **`build.bat` is the OLD path** — plain onefile `.exe`, no version, no MSIX. Quick local
  test only. The ship build is `build-msix.ps1`.
- **PyInstaller must run in one-folder mode for MSIX.** One-file misbehaves inside MSIX's
  read-only install.
- **Version must be four parts ending in `0`.** The Store reserves the fourth field.
- **Settings write to `%AppData%` via Qt standard paths** — MSIX-safe. A packaged app cannot
  write to its install folder.
- **The data folder is one level deeper than `%AppData%\JustPages`.** All three path helpers
  (`_appdata_dir`, `_recent_path`, `_settings_path`) ask Qt for `AppDataLocation` and then
  join `"JustPages"` onto it — but on Windows `AppDataLocation` **already ends in the
  application name**, so the real folder is `%AppData%\JustPages\JustPages\`. This is
  long-standing shipped behaviour with users' settings in it; **do not "fix" it.** Just never
  hardcode the path: a hand-written test that writes to `%AppData%\JustPages\license.json`
  silently does nothing and the app still reports a full 30-day trial. Use `dev-trial.py show`,
  which derives the folder the way the app does.
- **Protect Original is default-on** — never silently overwrite the source; the first
  edit-save goes to a copy. Do not change that default.
- **Each page's calibration is saved in the PDF**, on the page object (page key
  `JustPagesScale`), so it follows the page through reordering and survives reopening once the
  document is saved. Don't move it to a map keyed by page number or xref.
- **Undo/redo stores full PDF-byte snapshots** — memory-heavy on huge PDFs, a known
  accepted tradeoff.
- **Each window holds its own in-memory settings/recent copy**, so two windows saving can
  clobber `settings.json` / `recent.json`.
- **The app always applies its own QSS** and deliberately does not fall through to the OS
  palette — that made "light" look dark on a dark-mode Windows.
- **Sanitising uses `doc.scrub(...)` plus explicit catalog OpenAction/AA stripping**
  (`_strip_catalog_actions`) because `scrub` leaves inline catalog JavaScript. Do not drop
  the second half.
- **`associate.bat` / `associate.ps1` run after building the exe.** Windows blocks silent
  default-handler changes, so the final "Open with → Choose another app → Always" step is
  manual.
- **`test_logic.py` at the project root is the test suite** (added 2026-11-30): plain Python,
  `python test_logic.py`, exits 1 on failure. It opens no window and never touches
  `license.json`, `settings.json` or the registry. **Run it before a build**, and add a case
  whenever a bug turns out to live in a plain function. It covers logic only — anything
  involving rendering, Qt or a real PDF is still verified by hand, so do not claim those pass.
- For GUI state that depends on visibility (docks), call `win.show()` + `app.processEvents()`
  first — offscreen reports hidden docks as not-visible.
- On Kev's machine `python` is at `%LOCALAPPDATA%\Programs\Python\Python312\`
  and the Store alias can shadow it; `run.bat` / `build.bat` hard-code that path with a
  `python` fallback. If Python moves, update those two `.bat` files.
- OCR needs `tesseract` on PATH (UB-Mannheim build on Windows).

---

- **Exports (File ▸ Export To, and the extra types in Save As) run on the main thread, on
  purpose.** MuPDF is not thread-safe, and the page view keeps rendering while an export runs,
  so a worker thread could crash the app. Word export drives pdf2docx one page at a time
  (`load_pages` → `parse_document` → `page.parse` per page → `make_docx`), with
  `processEvents` and a Stop button in between. Do not "improve" this with QThread or
  pdf2docx `multi_processing`: a frozen app would start new copies of JustPages.exe.
- **Every export works from `_export_copy()`.** That is an unencrypted, baked copy of the
  in-memory document, so added text, signatures and highlights appear in the Word, picture and
  text output, and unsaved edits are included. The open document itself is never baked.
- **`build-msix.ps1` deletes `_internal\docx\templates\default-docx-template`** after PyInstaller.
  That folder holds a `[Content_Types].xml`, which makeappx refuses. Keep the delete, and keep
  `default.docx`, which Word export needs.
- **pdf2docx brings OpenCV and NumPy with it.** That is roughly +40 MB in the package, and Kev
  chose to accept it on 2026-09-20. The import is lazy. `word_export_available()` makes the
  menu item fail gently if the library is missing.

## Open items

- ~~The version in certification is the free build with no gate. An in-flight submission
  cannot be changed.~~ **DEAD 2026-09-13** - submission 11 (`JustPages_1.0.4.0.msix`) is
  live in the Store and it is the gated build. Verified in Partner Center.
- **!! The third-party commerce declaration is NOT filed.** Partner Center -> Properties ->
  Product declarations, *"This product allows users to make purchases, but does not use the
  Microsoft Store commerce system"* is **unchecked** on the live submission (verified
  2026-09-13). JustPages sells a licence through Payhip, so it should be checked. **KORVEX
  Server has it checked; JustPages, JustMail for Windows and MDS do not.** It can only be
  set on a new submission - do not start one just for this; fold it into the next update.
- ~~The published privacy policy is now wrong.~~ **Corrected live 2026-09-07** at
  `https://hackitzlabs.net/justpages-windows-privacy/` (page id 279).
  **Caution for anyone reading older notes:** several docs here claimed the policy said the
  app "works fully offline, collects nothing". **That was never true** — the word "offline"
  did not appear on the page at all, and a licensing-aware policy had existed since
  2026-08-14. What was actually wrong: it described the gate as a limit on *tabs*; it said
  the key goes to Payhip (it goes to the Worker); it never mentioned the buyer email the
  response returns and the app stores; and it never said verification happens only once.
  All four fixed. **Check the live page before trusting a doc about it.**
- ~~`PAYHIP_SECRET_JUSTPAGES` is not set on the Worker.~~ **Set and deployed 2026-09-07**;
  `/health` lists `justpages`.
- ~~A successful activation with a real purchased key has never been run.~~ **Done
  2026-09-07** — a real key bought through Payhip activated correctly. Every branch of the
  licensing code has now been exercised on a real machine.
- ~~`STORE-CERT-NOTE.txt` still claims the app makes no network calls.~~ **Also untrue** —
  its NETWORK USE section already described licence activation. What was genuinely wrong and
  is now fixed: the header said v0.9.1.0, the tabs-vs-documents wording, and a **privacy URL
  on the retired `hackitz.ca` domain** that would have gone to Partner Center.
- **Third-party commerce must be declared** in Partner Center (Store policy 10.8.1/10.8.2)
  if Payhip takes the payment.

---

## Report

Follow the report structure in `../../CLAUDE.md` §7 and end with a fenced `VERIFY` block.
Anything depending on a build is UNVERIFIED.
