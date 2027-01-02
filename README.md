# JustPages — A Simple PDF Reader

A Windows desktop app to open, view, navigate, search, annotate, and do basic
page operations on PDFs. Built with PySide6 (Qt) + PyMuPDF.

## Run it

```bat
cd "path\to\pdf"
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py                 REM or:  python main.py somefile.pdf
```

Requires Python 3.10+.

## What works in this prototype

- **Tabs** — each Open lands in its own tab with independent zoom, search, and undo
- Open a PDF; continuous vertical scroll of all pages
- Zoom in/out (buttons or Ctrl + mouse wheel), Fit Width (Ctrl+0), Fit Page (Ctrl+9)
- **Full Screen** (F11; Esc or F11 to leave) — hides the menus, bars and panels and shows the page at Fit Page; Page Up / Page Down move one whole page
- Page thumbnails sidebar — click to jump to a page
- Text search with Next / Prev
- **Annotation tools** (mutually exclusive; pick one, or **Pan** to scroll):
  - **Highlight** — drag a box over text
  - **Pen** — drag to draw freehand ink
  - **Note** — click to drop a sticky note (prompts for text)
  - **Rectangle** / **Oval** — drag to draw a shape
  - **Delete Annot** — click an annotation to remove it
  - **Color** — set the color for new pen/shape/note annotations
  - **Edit Text** — click a line of text to replace it (fixes a word/line; not paragraph reflow)
  - **Replace Image** — click an image to swap it for a file you pick
- Page ops on the current page: Rotate, Delete, Move Up, Move Down
- **Insert PDF** — insert another file's pages after the current page
- **Extract…** — save a page range (e.g. `1-3,5`) to a new PDF, opened in a new tab
- **Split Pages** — write one single-page PDF per page to a chosen folder
- **Form filling** — a "Form Fields" panel (right dock) lists every AcroForm field with the right editor (text box, checkbox, dropdown, radio group); edits write into the PDF live. Signature fields are shown read-only. **Flatten form** bakes the values in so they're no longer editable.
- **Content editing** — Edit Text and Replace Image tools (redact + reinsert). Good for fixing a word/line or swapping a picture; not full paragraph reflow. Scanned pages would need OCR first.
- **Undo / Redo** (Ctrl+Z / Ctrl+Y) — covers annotations, form edits, text/image edits, rotate, delete, move, reorder, and insert (last 15 steps)
- **Drag-to-reorder** pages in the thumbnail sidebar
- **Open non-PDF files** — images (PNG/JPG/…), ebooks/XPS/CBZ/FB2/SVG, and text (.txt/.md/.csv/…) open converted to PDF; use **Save As** to keep them as a `.pdf`
- **Recent files** — File → Open Recent (persisted between runs)
- **Synced folder shortcuts** — File → Open From / Save To start the usual Open and Save As windows in your Nextcloud, Google Drive or OneDrive folder. Use Add a Folder… for any other folder. JustPages only looks for folders already on this PC; it does not sign in or go online
- **Theme** — View → Theme → Light / Dark / Follow System; remembered between runs, and "Follow System" tracks your OS light/dark setting live
- **Make Searchable (OCR)** — Tools menu; adds a searchable text layer to scanned PDFs (needs Tesseract installed)
- Save / Save As, with an unsaved-changes prompt on close

The toolbar groups related actions: page operations live under **Pages ▾** and the
text/image content tools under **Edit ▾**, keeping the bar uncluttered. The app ships
with `icon.ico` / `icon.png`, used for the window, the packaged `.exe`, and the file
association.

## Construction tools (Construction menu)

- **Calibrate Scale** — drag a line over a known dimension, enter its real length and unit; measurements then read in real-world units
- **Measure Distance** — drag a line; a labelled measurement is drawn on the page
- **Measure Area** — click each corner, double-click to finish; area is computed and labelled
- **Add Issue Pin** — click to drop an auto-numbered pin with a description
- **Stamp** — Approved / Completed / Deficiency, or a Custom text stamp
- **Add Photo** — place a site photo on the page
- **Export Annotation Summary** — write every annotation (type, page, detail, location) to CSV or text
- **Clear Calibration** — revert to inches

Without calibration, measurements fall back to true PDF inches (72 pt = 1 inch). Calibration is per-document for the session.

## Accessibility

- **Read Aloud** (F5 / Shift+F5 to stop) — uses your system's voices; adjustable Slow/Normal/Fast speed
- **Reading Mode** — a side panel that reflows the current page's text at a size you set (A− / A+)
- **Invert Page Colours** (Ctrl+I) — light-on-dark reading without changing the file
- **High Contrast** theme — View → Theme → High Contrast (black/yellow, strong focus outlines)
- **Focus Ruler** — dims everything except the line under your cursor
- **Magnifier** — a loupe that follows the cursor
- **Keyboard navigation** — Go to Page (Ctrl+G), First/Last Page (Ctrl+Home / Ctrl+End), zoom shortcuts; standard arrow/PageUp/PageDown scrolling
- **Check Accessibility** — reports whether a document has a title, language, tags, and a text layer, with suggestions (useful for document creators)
- Accessible names on the main controls for screen readers

Read Aloud needs a system voice (Windows ships with SAPI voices); if none is available the menu says so instead of failing.

## Saving (honest, plain-language)

- **Save Changes** (Ctrl+S) — keeps annotations editable
- **Save As…** (Ctrl+Shift+S)
- **Save a Copy →**
  - **Final Copy (make changes permanent)** — flattens annotations/form values for sharing
  - **Smaller Copy (reduce file size)** — recompresses and cleans up
  - **Private Copy (remove metadata)** — strips metadata, keeps annotations editable
  - **Selected Pages** — save a page range as a new PDF
- **Protect original** (File menu, on by default) — the first time you save edits to a file you opened, JustPages writes an *edited copy* so your original is never overwritten. A one-time notice explains this; turn it off to save in place.
- **Per-document memory** — reopening a file returns you to the last page and zoom you were at.

## Privacy & Security (Protect menu)

Everything is processed locally — no account, no uploads, no tracking.

- **Add Password / Remove Password** — AES-256; removing works once you can open it
- **Remove Private Information** — strips document metadata (author, title, etc.)
- **Redact (permanent)** — Edit ▾ → Redact; drag over anything to truly remove the text/image beneath (not just cover it)
- **Black-box warning** — if you draw a black rectangle over live text, JustPages warns it isn't real redaction and offers to redact for real
- **Document Safety Report** — shows whether the PDF contains JavaScript, auto-run/launch actions, online form submits, external links, attachments, comments, hidden black boxes, metadata, and encryption
- **Share-Safe Check** — flags metadata, comments, attachments, links, scripts and fake redactions before you share, and offers **Create a Safe Copy** (sanitized + flattened)
- **Safe Open** — when on, new documents open with JavaScript, embedded files and links stripped; JustPages tells you plainly that the document has not connected to the internet
- **Clear Recent History** — wipes the recent-files list

JustPages never executes PDF JavaScript or fetches links while viewing, so opening a document never reaches the network.

## OCR requirement

The "Make Searchable (OCR)" tool needs **Tesseract** on your PATH. On Windows the
UB-Mannheim Tesseract installer is the common choice; after installing, confirm
`tesseract --version` works in a new terminal. Without it, the menu item just shows
a reminder and does nothing. OCR rasterizes each page, so it's meant for scans, not
text PDFs.

## Known limits / nice-to-haves

- Text editing reinserts with Helvetica at the original size/color — it won't perfectly match embedded fonts, and it edits one line at a time (no reflow).
- Find and Replace works across the document (Edit ▾ → Find and Replace): Replace One,
  Replace All, with case-sensitive and whole-word options.
- Not yet: signing a signature field with a certificate (PAdES). You can place a drawn or
  image signature on the page; existing signature fields are shown read-only.

## Package as a standalone .exe

Just run **`build.bat`** on Windows (double-click it). It installs PyInstaller if
needed and produces `dist\JustPages.exe` — a single file that runs without Python.

Or do it manually:

```bat
python -m pip install pyinstaller
python -m PyInstaller --noconfirm --windowed --onefile --name JustPages main.py
```

The `.exe` lands in `dist\JustPages.exe`. (The build must run on Windows — a
PyInstaller build produces an executable for the OS it runs on.)

## Double-click a PDF to open it in JustPages

Run **`associate.bat`** (double-click). It registers JustPages as a PDF handler
for your user account — no admin needed. If you've built the `.exe`, run it *after*
building so the association points at `dist\JustPages.exe`; otherwise it points at
`pythonw main.py`.

Windows won't let an app silently make itself the default, so the last step is
manual and one-time: right-click any `.pdf` → **Open with → Choose another app →
JustPages → Always**. After that, double-clicking any PDF opens it here.

## Licence

JustPages is free software, licensed under the
**[GNU Affero General Public License, version 3](https://www.gnu.org/licenses/agpl-3.0.html)**
or (at your option) any later version. The full text is in [`LICENSE`](LICENSE).

**Why AGPL.** JustPages renders and edits PDFs with
[PyMuPDF](https://pymupdf.readthedocs.io/), which Artifex dual-licenses as either
AGPL-3.0 or a paid commercial licence. There is no third option: a program that
links PyMuPDF is either AGPL itself or covered by a commercial agreement with
Artifex. JustPages takes the AGPL route, so the source is published and anyone may
read it, build it, modify it and pass it on under the same licence.

**What that means for you.** You may use JustPages for anything, including at work
and for money. You may modify it. You may redistribute it, modified or not, as long
as you pass on the same freedoms and make your source available.

**What it means for the paid licence.** The $4.99 two-year licence sold through
Payhip unlocks tabs in the official HackitzLabs build and funds continued
development. It is not a restriction on your rights under the AGPL: the source
below builds a complete program, and nothing here prevents you from changing it.
Buying a licence buys the maintained build, the updates and the support — not
permission.

### Corresponding source

Every version published to the Microsoft Store has a matching tag in this
repository (for example `v1.0.14.0`). The repository contains everything needed to
build that version, including `JustPages.spec` and `build-msix.ps1`.

### Third-party components

| Component | Licence | Used for |
|---|---|---|
| [PyMuPDF](https://pymupdf.readthedocs.io/) | AGPL-3.0 (or Artifex commercial) | PDF rendering, editing, annotations, redaction |
| [PySide6](https://doc.qt.io/qtforpython/) (Qt 6) | LGPL-3.0 | The user interface |
| [pdf2docx](https://pypi.org/project/pdf2docx/) | MIT | Word (.docx) export |
| [python-docx](https://python-docx.readthedocs.io/) | MIT | Writing the .docx file |

Trademarks are not licensed. "JustPages", "HackitzLabs" and the HackitzLabs logo
remain the property of HackitzLabs. A fork is welcome to
use this code; it may not present itself as JustPages or as a HackitzLabs product.
