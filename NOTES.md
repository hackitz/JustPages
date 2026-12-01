# JustPages — Developer Handoff Notes

**App:** JustPages — A Simple PDF Reader. A privacy-first Windows desktop PDF
reader/editor.
**Stack:** Python 3.10+ · PySide6 (Qt 6) · PyMuPDF (`fitz`). Single-file app
(`main.py`, ~3,200 lines). Optional at runtime: Tesseract (OCR) and a system
TTS voice (Read Aloud).
**Location:** `D:\Nextcloud\0-Apps i'm working on\Windows apps\pdf`
(on device "hackitz-alien"). All files were built in a cloud sandbox and
committed to that folder.

---

## How to run / build / test

> **BUILD COMMAND (the Store package): `.\build-msix.ps1` in PowerShell.**
> ```powershell
> cd "D:\Nextcloud\0-Apps i'm working on\Windows apps\pdf"
> powershell -ExecutionPolicy Bypass -File .\build-msix.ps1
> ```
> This is THE build for shipping. It auto-bumps the version every run (3rd field,
> 4th stays `0`), syncs `AppxManifest.xml` + `APP_VERSION` in `main.py`, builds
> PyInstaller **onedir**, and packs `dist\JustPages_<version>.msix` (upload to
> Partner Center — the Store signs it). Flags: `-NoBump`, `-Version 1.2.0.0`.
> `build.bat` is the OLD path (plain onefile `.exe`, no version, no MSIX) — quick
> local test only.

To just run from source:

```bat
cd "D:\Nextcloud\0-Apps i'm working on\Windows apps\pdf"
python -m pip install -r requirements.txt   REM PySide6 + PyMuPDF
python main.py            REM or: python main.py somefile.pdf
```
- `run.bat` — double-click launcher (hard-codes the Python path, falls back to `python`).
- `build-msix.ps1` — **the build** (see the callout above): Store MSIX with per-run version bump.
- `build.bat` — PyInstaller one-file build → `dist\JustPages.exe` (bundles `icon.ico`/`icon.png`, sets the exe icon). **Must run on Windows.** Old/local path only — not the Store build.
- `associate.bat` / `associate.ps1` — per-user registry entries so double-clicking a `.pdf` opens JustPages. Run **after** building the exe. Windows blocks silent default-handler changes, so the last step (Open with → Choose another app → Always) is manual.

**Testing convention used all session:** headless smoke tests with
`QT_QPA_PLATFORM=offscreen`, driving `PdfDocument`/`MainWindow` directly and
asserting. There is **no committed test suite** — tests were one-off scripts,
run and deleted. Recommended next step: fold them into a `tests/` dir.
Reliable pattern: build a synthetic PDF with `fitz`, exercise a `PdfDocument`
method, assert on `get_text()` / `annots()` / `security_report()`. For GUI
state that depends on visibility (docks), call `win.show()` +
`app.processEvents()` first (offscreen reports hidden docks as not-visible).

---

## Architecture (all in `main.py`)

Top-level: `parse_page_range`, `PasswordRequired`, **`PdfDocument`**,
**`PageView`**, **`MainWindow`**, `resource_path`, `app_icon`, `main`.

- **`PdfDocument`** — wraps `fitz.Document`. Owns the doc, path, dirty flag,
  undo/redo snapshot stacks, and all *model* operations (render, search, page
  ops, annotations, forms, content edits, privacy, honest-save, construction).
  No Qt widgets except it returns `QPixmap` from `render_page`. This is the
  layer to unit-test.
- **`PageView(QGraphicsView)`** — the scrollable multi-page canvas. Renders each
  page to a `QGraphicsPixmapItem` stacked vertically. Holds the active *tool*,
  mouse interaction (rubber-band, ink, polygon, single-click tools),
  accessibility overlays (`drawForeground`), and coordinate helpers
  (`_page_at`, `_scene_to_pdf`, `_scene_rect_to_pdf`). One `PageView` per tab;
  each has its own `PdfDocument`, zoom, search state, and `_src_path`.
- **`MainWindow(QMainWindow)`** — tabs (`QTabWidget`), thumbnail dock, forms
  dock, reading dock, toolbar, menubar, status bar. All menu/command handlers,
  settings, theming. `current_view()` / `current_doc()` are the accessors used
  everywhere.

### Key cross-cutting mechanisms
- **Undo/redo** = full PDF-byte snapshots (`doc.tobytes()`), max 15. `_snapshot()`
  is called at the start of every mutating `PdfDocument` method and clears the
  redo stack. `undo`/`redo` reopen from bytes. Simple and always-correct;
  **memory-heavy on huge PDFs** — a known tradeoff (see below).
- **Tools** are an exclusive `QActionGroup` (`self.tool_group`). Tool names are
  strings: `pan`(=None), `highlight`, `pen`, `note`, `rect`, `oval`, `delete`,
  `edittext`, `replaceimg`, `redact`, `calibrate`, `measure`, `area`, `pin`,
  `stamp`, `photo`. `set_tool` → `_apply_tool_to_current` sets `view.tool` +
  drag mode. `TOOL_HINTS` maps each to a status-bar string.
- **Settings** persist to `%AppData%\JustPages\settings.json` (theme, safe_open,
  protect_original, invert, tts_rate, reading_font, doc_state). Recent files in
  `recent.json`. Helpers: `_load_settings`/`_save_settings`,
  `_load_recent`/`_save_recent`.
- **Signals:** `PageView.pageChanged(int)` and `documentChanged()`. The latter
  drives undo-button state, the "original is safe" notice, and reading-pane
  refresh.

---

## What's built (all done & smoke-tested)

**Core M1–M6**
- M1 Viewer: open, continuous scroll, zoom (Ctrl+wheel / menu), Fit Width,
  thumbnails, text search, tabs.
- M2 Page ops: Insert PDF, Extract, Split to single pages, rotate/delete/move,
  drag-to-reorder thumbnails (`doc.select`), undo/redo.
- M3 Annotations: highlight, pen (ink), note, rectangle, oval, delete-annot,
  colour picker.
- M4 Forms: side panel with per-field editors (text/checkbox/choice/radio;
  signature read-only), live fill, flatten (`doc.bake`).
- M5 Content editing: Edit Text and Replace Image via redact+reinsert
  (Helvetica, single-line — **not** paragraph reflow).
- M6 Polish: redo, dark/light/system theme, recent files, OCR
  (`pdfocr_tobytes`), file conversion on open (images/ebooks/XPS/text →
  Save As PDF), `build.bat`, `associate.bat`, app icon.

**Feature clusters (in order built)**
1. **Privacy & Security** (Protect menu): add/remove password (AES-256),
   remove metadata, true Redact tool + black-box warning, Document Safety
   Report, Share-Safe Check → Create Safe Copy, Safe Open (strips JS/links/
   embedded on open), Clear Recent History. Uses `doc.scrub(...)` **plus**
   explicit catalog OpenAction/AA stripping (`_strip_catalog_actions`) because
   scrub leaves inline catalog JavaScript.
2. **Honest Save + safety UX**: Save Changes; Save a Copy → Final (flatten) /
   Smaller (recompress) / Private (no metadata) / Selected Pages. Protect
   Original (default on) → first save of an edited source writes `_edited.pdf`,
   one-time notice. Per-document memory (last page + zoom) keyed by path in
   `doc_state`. Plain-language menu wording.
3. **Accessibility**: Read Aloud (`QtTextToSpeech`/SAPI, speed submenu),
   Reading Mode (reflow-to-text dock), Invert Colours (Ctrl+I, display-only),
   High Contrast theme, Focus Ruler, Magnifier, keyboard nav (Go to Page /
   First / Last), Check Accessibility report, accessible names.
4. **Construction**: Calibrate Scale, Measure Distance, Measure Area (polygon),
   Add Issue Pin (auto-numbered), Stamps (Approved/Completed/Deficiency/Custom),
   Add Photo, Export Annotation Summary (CSV/TXT).

**Windows & tabs** (see `DESIGN.md §14`)
- Default: files open as tabs. **File ▸ "Open each file in a new window"** (persisted
  setting `open_in_new_window`) makes each opened file spawn its own `MainWindow`.
- **Right-click a tab ▸ "Open in New Window"** pops it out, *moving the same
  `PageView`* so document/undo/edits/scroll survive (no reload). Menu also has
  Close Tab / Close Other Tabs.
- Live windows tracked in module-level `_open_windows`; registered in `__init__`,
  removed in `closeEvent`. `_spawn_window` / `_move_tab_to_new_window` /
  `_attach_view` do the plumbing (signal disconnect+rewire on move).
- **Gotcha:** each window holds its own in-memory settings/recent copy, so two
  windows saving can clobber `settings.json`/`recent.json`. Fine for now;
  proper fix = shared settings state.

`README.md` = user-facing feature list. `DESIGN.md` = architecture + roadmap
with per-milestone status and numbered sections (§8 Privacy, §10 Accessibility,
§12 Construction, §14 Windows & tabs, etc.).

---

## Key decisions & why
- **Python + PySide6 + PyMuPDF** — PyMuPDF is the single library that covers the
  entire feature set (render, search, annots, page ops, forms, content edit,
  OCR, encryption, scrub); Qt gives a native Windows feel with fast iteration.
  C#/WPF would be more polished but far slower solo; Electron balloons size.
- **Snapshot-based undo** over inverse-ops — universally correct across every
  mutation type (esp. destructive page/redaction ops) with trivial code. Cost:
  memory on very large files. Revisit only if it becomes a problem.
- **Single `main.py`** — kept deliberately for a runnable prototype. It's now
  ~3,200 lines; the natural refactor is the package layout in `DESIGN.md §3`
  (`core/`, `ui/`, `tools/`). Not yet done.
- **Explicit light theme** — the app applies its own QSS always; it does **not**
  fall through to the OS palette (that made "light" look dark on a dark-mode
  Windows). Themes: light / dark / **contrast** / system. `_apply_theme` +
  `_canvas_color` branch on `self._theme`; `_effective_dark` resolves "system"
  via `QApplication.styleHints().colorScheme()` and updates live via
  `colorSchemeChanged`.
- **Protect Original default-on** — never silently overwrite the source; first
  edit-save goes to a copy. Deliberately safety-first per the product vision.
- **Redaction is real** — the Redact tool uses `add_redact_annot` +
  `apply_redactions` (removes content). The Rectangle tool detects a near-black
  box over live text and warns it's fake redaction, offering the real thing.

---

## Known limitations / TODO (good pick-up points)
- **Calibration is per-session, not saved in the file.** Reopening a drawing
  needs re-calibration. Easiest fix: persist scale+unit per path in `doc_state`
  (mirror the page/zoom memory) or stash in document metadata/XML.
- **Smaller Copy** does stream/font recompression + cleanup, **not** image
  downsampling. Real photo shrinking = rebuild pages re-encoding images at lower
  DPI.
- **Text editing (M5)** is single-line redact+reinsert with Helvetica — no font
  matching, no paragraph reflow. Inherent to PDF's positioned-glyph model.
- **Reading Mode** is a text pane, not true in-place reflow. **Accessibility
  checker** flags untagged PDFs but does not auto-tag (tagging is a big job).
- **No committed tests.** Add a `tests/` dir; the `PdfDocument` layer is the
  high-value target.
- **Magnifier/Focus Ruler** render in `PageView.drawForeground`; verified they
  paint without error headlessly but not visually reviewed at scale.
- Per-document memory stores page + zoom only (spec also wanted reading-mode /
  sidebar / unsaved-notes state).
- `main.py` is getting large — consider the module split before adding much more.

## Environment gotchas
- Two settings/JSON files live in `%AppData%\JustPages\`. Deleting them resets
  theme/recents/doc-memory.
- On the user's Windows machine, `python` is at
  `C:\Users\hacki\AppData\Local\Programs\Python\Python312\` and the Store alias
  can shadow it; `run.bat`/`build.bat` hard-code that path with a `python`
  fallback. If Python moves, update those two `.bat` files.
- OCR needs `tesseract` on PATH (UB-Mannheim build on Windows); absent → the
  menu item shows a reminder, no crash. Read Aloud needs a SAPI voice; absent →
  info dialog, no crash. Both were verified present in the Linux sandbox but
  can't be exercised end-to-end for Windows here.

## Repo files
- `main.py` — the whole app.
- `requirements.txt` — `PySide6>=6.6`, `PyMuPDF>=1.24` (dev used PySide6 6.11,
  PyMuPDF 1.28 / MuPDF 1.29).
- `README.md` (user features), `DESIGN.md` (architecture/roadmap), this file.
- `run.bat`, `build.bat`, `associate.bat`, `associate.ps1`.
- `icon.ico` / `icon.png` — blue "JP" monogram with a folded-page mark
  (generated with Pillow; generator script was not kept).
- `sample.pdf` — 2-page test file.
