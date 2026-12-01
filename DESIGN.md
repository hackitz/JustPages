# JustPages — Design & Architecture

**JustPages — A Simple PDF Reader.** A Windows desktop application to open, view, annotate, and edit PDF files.

## 1. Scope

Four capability areas, delivered in phases:

1. **View & navigate** — open, render, zoom, scroll, page thumbnails, text search. *(Prototype: done)*
2. **Page & form ops** — rotate, delete, reorder, merge, split, extract pages; fill and save AcroForm fields. *(Prototype: rotate/delete/reorder done; merge/split/forms next)*
3. **Annotate & markup** — highlight, sticky notes, freehand ink, shapes, stamps, signatures. *(Prototype: rectangle-to-highlight done)*
4. **Edit text & images** — change the actual text and images inside the content stream. *(Later phase — hardest; see §5.)*

## 2. Stack

| Layer | Choice | Why |
|---|---|---|
| Language | Python 3.11+ | Fast iteration for a solo build. |
| GUI | PySide6 (Qt 6) | Mature, native-feeling Windows widgets, LGPL. |
| PDF engine | PyMuPDF (`fitz`) | Best single library for the full feature set: rendering, text extraction, annotations, page ops, form fields, and content editing via redaction + reinsertion. |
| Packaging | PyInstaller | One-file `.exe` for distribution, no Python needed by end users. |

**Alternatives considered.** C#/.NET (WPF) gives the most polished native result but is far slower to reach a working app solo; Electron/PDF.js is cross-platform but ships a browser and makes true content editing awkward. Python+Qt+PyMuPDF is the fastest path to a capable app on Windows.

## 3. Architecture

```
main.py                  entry point
core/
  document.py            PdfDocument — wraps fitz.Document, tracks dirty state, undo stack
  render.py              page -> QPixmap at a given zoom/DPI
ui/
  main_window.py         menus, toolbar, wiring
  page_view.py           scrollable multi-page canvas (QGraphicsView), rubber-band tools
  thumbnails.py          thumbnail sidebar, click-to-navigate, drag-to-reorder
  search.py              find bar, result navigation
tools/
  annotate.py            highlight / ink / note / shapes
  pages.py               rotate / delete / reorder / merge / split / extract
  forms.py               enumerate + fill AcroForm widgets
  edit_content.py        text/image editing (redaction + reinsert)
```

The prototype collapses this into a single well-sectioned `main.py` so it runs with one command; the modules above are the target structure to split into as it grows.

**Key patterns.** The document is the single source of truth; the view renders from it on demand. Every mutating action pushes onto an undo stack (save a lightweight snapshot or the inverse op) so Ctrl+Z works everywhere. Rendering is done lazily per visible page and cached by (page, zoom).

## 4. Roadmap / milestones

- **M1 — Viewer (done):** open, continuous scroll, zoom/fit, thumbnails, search, save, tabs.
- **M2 — Page ops (done):** insert/merge another file, split to single pages, extract range, rotate/delete/move, undo (snapshot-based). *Remaining: drag-reorder thumbnails, redo.*
- **M3 — Annotations (done):** freehand pen (ink), sticky notes, rectangle/oval shapes, color picker, click-to-delete, all undo-aware and persisted on save. *Remaining: text callouts (free-text), opacity, signatures.*
- **M4 — Forms (done):** detect AcroForm fields, side panel with per-type editors (text/checkbox/choice/radio), radio groups merged by name, signature fields read-only, fill back into the PDF, flatten via `Document.bake`, undo-aware.
- **M5 — Content editing (done):** click-to-edit text and click-to-replace image via redact + reinsert, undo-aware. Reinserts with Helvetica at original size/colour; single-line, no reflow; scanned pages need OCR first (see §5).
- **M6 — Polish & packaging (done):** redo stack (Ctrl+Y), drag-to-reorder thumbnails, persisted light/dark mode, recent-files menu, OCR to searchable PDF via Tesseract, `build.bat` (PyInstaller → `JustPages.exe`), open-and-convert for images/ebooks/XPS/text (Save As to keep as PDF), and per-user PDF file association via `associate.bat`. *Remaining: per-page find-and-replace, signature signing, custom app icon.*

## 8. Privacy & Security

All processing is local. Implemented in `PdfDocument`: `save_encrypted` /
`remove_password` (AES-256 via `Document.save(encryption=...)`), `scrub_metadata`
(`set_metadata({})` + `del_xml_metadata`), true `redact_rect`
(`add_redact_annot` + `apply_redactions`), detection helpers (`_has_javascript`,
`_has_key` for OpenAction/AA/Launch/SubmitForm, `external_links`,
`embedded_files`, `boxes_hiding_text`) surfaced through `security_report`,
`sanitize_active_content` (Safe Open) and `create_safe_copy` (both use
`Document.scrub(...)` plus explicit catalog OpenAction/AA stripping, since scrub
leaves inline catalog JS). Encrypted files raise `PasswordRequired` on open so the
UI can prompt and retry. The Rectangle tool warns when a near-black box merely
covers live text and offers a real redaction instead.

## 12. Construction tools

`PdfDocument` holds a per-session `scale` (real units per PDF point) and `unit`.
`set_calibration(pdf_dist, real_len, unit)` computes the factor from a drawn line
of known length; `measure_distance`/`measure_area` convert point distance/shoelace
area and draw a line/polygon annot plus a `_label` free-text tag (falling back to
true PDF inches when uncalibrated). `add_issue_pin` draws a numbered circle+label
and stores `Issue #n: …` in the annot content; `add_stamp` is a coloured free-text
box; `add_photo` inserts an image. `annotation_summary` walks every page's annots
into rows (page, type, detail, location) exported as CSV/TXT. In `PageView`,
calibrate/measure use a live `QGraphicsLineItem`; area collects clicked vertices
(markers + segments + a dashed preview) and closes on double-click; pin/stamp/photo
are single-click. All construction actions live in the exclusive tool group.

## 13. Accessibility

Read Aloud uses `PySide6.QtTextToSpeech` (SAPI on Windows), lazily created and
guarded when no engine exists; rate is persisted. Reading Mode is a dock with a
`QTextEdit` fed by `page_text`, refreshed on page/tab change. Invert renders each
page pixmap through `QImage.invertPixels` at display only (file untouched); it's a
`PageView` flag applied across tabs. High Contrast is a fourth theme
(`HIGH_CONTRAST_QSS`, black canvas). Focus Ruler and Magnifier are drawn in
`PageView.drawForeground` in viewport coordinates (the loupe re-renders the scene
region, avoiding a mid-paint widget grab). Keyboard nav adds Go-to-Page / First /
Last with shortcuts. `accessibility_report` checks title, language (`/Lang`),
tagging (`/StructTreeRoot`, `/MarkInfo`) and scanned pages. Key widgets carry
`setAccessibleName` for screen readers.

## 11. Honest Save & safety UX

Five save paths, all writing copies so the in-memory doc is untouched:
`save` (Save Changes), `save_flattened` (Final), `save_compressed` (Smaller),
`save_private` (metadata-stripped), `save_pages` (selected). Protect-original
(`_protect_original`, default on) routes the first Save of an edited source file
to a `_edited.pdf` copy and shows a one-time notice; after that `doc.path` points
at the copy so further saves overwrite the copy, never the original. Per-document
memory persists `{page, zoom}` keyed by absolute path in settings (`doc_state`),
saved on tab close / app close and restored on open. Menu wording is plain
("Make Scanned Text Searchable", "Remove Private Information", "Reduce file size").

## 10. Opening non-PDF files

`PdfDocument.open` branches on extension. `.pdf` opens directly. Images and the
formats MuPDF understands natively (XPS/EPUB/CBZ/FB2/SVG) are opened with `fitz`
and turned into PDF bytes via `convert_to_pdf()`. Plain-text types are laid out by
`_text_to_pdf` (word-wrap using `fitz.Font.text_length`, fixed lines per page).
Converted docs open with `path = None` so the first Save routes to Save As — the
app never silently overwrites the source file.

## 14. Windows & tabs

By default JustPages opens every file as a tab in the current window. Two
controls change that. **File ▸ "Open each file in a new window"** is a persisted
preference (`open_in_new_window` in settings): when on, each newly opened file
gets its own top-level `MainWindow` instead of a tab (the first file in an empty
window still opens there — no empty shells). **Right-clicking a tab ▸ "Open in
New Window"** pops that tab out into a fresh window, moving the exact same
`PageView` widget — so its document, undo/redo stack, unsaved edits and scroll
position are all preserved rather than reloaded from disk. The context menu also
offers Close Tab / Close Other Tabs.

Multiple windows are tracked in a module-level `_open_windows` registry (so
siblings aren't garbage-collected); each `MainWindow` registers itself in
`__init__` and deregisters in `closeEvent`. `_spawn_window` creates + shows an
offset sibling; `_move_tab_to_new_window` detaches a view (disconnecting its
`pageChanged`/`documentChanged` signals from the old window) and hands it to the
new window's `_attach_view`, which re-wires those signals and applies the new
window's theme/accessibility state. Qt's default `quitOnLastWindowClosed` exits
the app when the last window closes. *Known limitation:* each window keeps its
own in-memory copy of settings/recent-files; concurrent windows can clobber each
other's `recent.json`/`settings.json` on save. The open-in-new-window flag is
propagated live across windows to stay consistent, but a fuller fix is shared
settings state (or the module split in §3).

## 5. The hard part: true text editing

PDF is a layout format, not a document model — text is positioned glyphs, not editable paragraphs. There is no reliable "click and retype" like Word. The realistic approach with PyMuPDF:

1. Find the text span's rectangle and font/size/color via `page.get_text("dict")`.
2. Cover the old text with a **redaction annotation** and apply it (removes the underlying glyphs).
3. Reinsert new text with `page.insert_text` / `insert_textbox` using the captured font and position.

This works well for short edits (fix a typo, change a date, swap a line). It struggles with reflowing paragraphs, embedded/subset fonts without a system match, and justified text. That's why it's the last milestone — it's worth setting expectations that this feature will be "edit a line," not "reflow the document." Scanned PDFs need OCR first (PyMuPDF supports Tesseract-backed OCR).

## 6. Risks

- **Font fidelity** on reinsertion — mitigate by embedding a fallback font and matching size/color.
- **Large files** — lazy render + pixmap cache; cap cache size.
- **Corrupt/encrypted PDFs** — handle password prompt and repair (`fitz.open(..., filetype=...)`).
- **Undo across destructive page ops** — snapshot the doc bytes before merge/split for safe rollback.
