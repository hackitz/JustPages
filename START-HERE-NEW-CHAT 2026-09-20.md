> **SUPERSEDED. Read `START-HERE-NEW-CHAT 2026-12-28.md` instead.** Kept for history.

# JustPages for Windows: start here (new chat, written 2026-09-20)

You are picking up a project you know nothing about. Read this file first, then `CLAUDE.md`
and the newest entries of the `HANDOFF.md` session log, both in this folder. Everything
important is written down, and nothing lives only in an old chat.

---

## 1. What this is

- **Product:** JustPages for Windows, a PDF reader and editor sold through the Microsoft Store.
  It is made by Kev, a sole developer who trades as **HackitzLabs** (hackitzlabs.net).
- **Folder:** `D:\Nextcloud\0-Apps i'm working on\Windows apps\pdf`. The folder is
  called `pdf`, but never use "pdf" as the product name anywhere a customer reads.
- **Stack:** Python 3.12 on Kev's PC, PySide6 (Qt 6), PyMuPDF 1.28 (`fitz`), and pdf2docx (Word
  export). It is packaged with PyInstaller (one-folder mode) and then `makeappx` into an MSIX.
  The Store signs it, so there is no certificate.
- **`main.py` is the whole app.** It is about 8,860 lines. Edit by symbol name (`PdfDocument`,
  `PageView`, `MainWindow`), never by line number.
- **Business model:**
  - Free to read one document at a time.
  - The first 30 days have every feature unlocked.
  - Opening a second document at the same time then needs a licence: **$4.99, valid 2 years**,
    sold on Payhip (product `FfwEZ`) and entered under Help ▸ Unlock JustPages.
  - When the licence expires, the app goes back to the free single-document reader.
  - The only network call is one licence check at activation, to
    `hackitzlabs-licence.hackitzlabs.workers.dev`.
- **Store:**
  - Product ID `9NBQ39WBW1TQ`.
  - Identity `HackitzLabs.JustPages`.
  - Package family `HackitzLabs.JustPages_32ap6wdydkwra`.
  - Payhip is declared as third-party commerce, which is Store policy 10.8.1. That box must stay
    ticked in every submission's Properties.

## 2. Kev's rules (hard rules, never break them)

- **Never run a build.** No `build-msix.ps1`, no PyInstaller, no makeappx, not even to check your
  work. Put the command in its own fenced code block, and Kev runs it in his terminal.
- **Never commit to git.** Kev commits himself.
- **Never enter credentials** and never ask for a password.
- **Give commands one at a time.** Say which machine each runs on (usually "your Windows PC, in
  the pdf folder") and what it does. Wait for the result before giving the next one.
- **Anything to paste or run goes in its own fenced code block.**
- **Verify before claiming.** Read the live page, file or Partner Center screen before trusting a
  doc about it. Anything that depends on a build or test you didn't watch is reported as **UNVERIFIED**.
- **Tell Kev what you changed and where**, in plain words.
- **Update `HANDOFF.md` last.** Its session log is newest-first and append-only: never delete or
  rewrite an entry.
- **Customer-facing words belong to the branding chat.** That covers pricing wording, licence
  terms, store listing copy, website copy and privacy text. This chat builds the app. When copy
  needs to change, write a handoff file for the branding chat, unless Kev asks you directly.
- **Never write** "one-time", "permanent", "lifetime", "forever" or "buy it once" about the
  2-year licence.
- **Email addresses:** `support@hackitzlabs.net` is for help. `admin@hackitzlabs.net` is for
  privacy and legal.
- **No legal-entity name anywhere.** Kev is a sole proprietor.
- **The status board:** when something customers can see changes, rewrite only the JustPages row
  in `folder-for-branding\HackitzLabs-HQ\00-HQ\PRODUCT-STATUS-BOARD.md`, and add a dated log line
  at the bottom of that file.
- **Writing files through the cloud sandbox:** after copying a file back to Kev's disk, read it
  back (size plus a grep for something new) before believing it. A stale copy was written once.

## 3. Where things stand right now (checked 2026-09-20)

| Version | Where | What's in it |
|---|---|---|
| **1.0.6.0** | **Live in the Store** (submission 12) | Reader, forms, annotations, licensing. None of the editing batches. |
| **1.0.8.0** | **In certification**: submission 13, "Update in certification", publishes on pass | The editing batches 1–4 below, plus the bug fixes |
| **1.0.9.0** | **Built** (`dist\JustPages_1.0.9.0.msix`, about 156 MB), **not uploaded** | 1.0.8.0 plus exporting and "Open with" (batch 5) |
| Source (`main.py`) | Same as 1.0.9.0 | `APP_VERSION = "1.0.9"`, manifest `1.0.9.0` |

- The **Store listing, website app page and privacy page** were all updated on 09-20 to match
  **1.0.8.0**, by the branding/website chat.
- **Nothing customer-facing mentions exporting yet** (the 1.0.9.0 features).

## 4. What was built in this stretch (09-19 → 09-20)

Kev tested everything below from source and said it works. Only 1.0.8.0 and 1.0.9.0 have been
packaged.

- **Batch 1:**
  - Select Objects tool, to move and resize pictures, text boxes and marks
  - Properties panel
  - Add Text
  - Signatures: draw or import, saved as `signature.png` in the app's AppData folder
  - Initials, date and check-mark stamps
- **Batch 2:**
  - Highlight, underline and strike-through
  - Lines and arrows
  - Replace Image fixed: it used to delete text
  - Insert Blank Page
  - Combine Files, which now works from everything that is open
- **Batch 3:**
  - Edit Text rebuilt: edit a paragraph in place and keep the document's own font where possible
  - Find and Replace (Ctrl+H)
  - Page tools: crop, headers and footers, page numbers, Bates numbering, watermarks
  - Links: add, edit and follow. Following a link asks first, then opens the browser.
  - Bookmarks
  - Picture crop
- **Batch 4:** move, resize, rotate, crop or delete pictures that were already inside the PDF.
  Full-page scans are left alone.
- **Bugs fixed that exist in the live 1.0.6.0:**
  - The second Save after a Save As or an Undo failed.
  - Anything placed on a rotated page landed in the wrong spot.
  - Go to Page left the page half-way down the window.
- **Batch 5 (1.0.9.0 only):**
  - **File ▸ Export To:** Word (.docx) via pdf2docx, Pictures (PNG/JPG with pages and quality
    choices), and Plain Text.
  - **Save As** lists the same formats in "Save as type".
  - Exports include added marks and unsaved edits.
  - `AppxManifest.xml` adds **"Open with"** entries for pictures (png, jpg, jpeg, bmp, gif, tif,
    tiff, webp) and ebooks/XPS (xps, oxps, epub, mobi, fb2, cbz). The app already opened these
    from File ▸ Open.
  - Kev's verdict: PNG "perfect", text "ok", and Word "harsh" on a complex PDF but "perfect" on a
    work order.
- **Build fix for batch 5:** makeappx refused a `[Content_Types].xml` that python-docx ships.
  `build-msix.ps1` now deletes `_internal\docx\templates\default-docx-template` after PyInstaller.
- **Store and branding work:**
  - Submission 13 was prepared: description, 12 product features and What's new.
  - A handoff was written for the branding chat, and it finished the listing, website and
    privacy page.
  - `STORE-CERT-NOTE.txt` was refreshed from HQ's live certification notes.

## 5. What's left, in order

1. **Wait for submission 13 to pass.** Check Partner Center ▸ JustPages ▸ Application overview.
   When it publishes, set the status board row to "1.0.8.0 live". The website chat already set
   the website version field to 1.0.8.0.
2. **Check 1.0.9.0 before submitting it. It is UNVERIFIED as a package.**
   - Run `dist\JustPages\JustPages.exe` directly. Try File ▸ Export To ▸ Word. This proves
     PyInstaller bundled pdf2docx, OpenCV and NumPy.
   - "Open with" for a PNG or EPUB can only be checked once the package is installed: after the
     Store publishes it, or by registering the unpacked folder with Windows Developer Mode on.
     Ask Kev which he prefers. Don't assume.
3. **Submission 14 = 1.0.9.0**, created only after 13 publishes. Don't cancel 13.
   - Before Kev submits, the branding chat needs to add exporting to the listing's What's new and
     features, and to the certification notes' test steps (a line about File ▸ Export To). Write
     it a handoff file in `folder-for-branding\HackitzLabs-HQ\01-Products\JustPages for Windows\`,
     like `BRANDING-HANDOFF 2026-09-20 - JustPages 1.0.8.0 copy.md` there.
   - Kev uploads `dist\JustPages_1.0.9.0.msix` in Packages and submits. You can fill in forms in
     Partner Center if Kev asks, but he presses the final Submit.
4. **Logged for later: open Word, Excel and PowerPoint files** by converting them through
   Microsoft Office when it's installed. About a day of work, and it only works on PCs with Office.
5. **Decision for Kev, not yet raised with anyone else:** PyMuPDF is licensed AGPL-3.0, or
   commercially from Artifex. JustPages is paid and closed-source. Kev should decide between
   buying the Artifex licence and meeting AGPL terms. This is not legal advice: flag it, don't
   decide it.
6. **Small loose ends:**
   - Search keywords: the canonical listing file and Partner Center may still differ. The
     branding chat owns this.
   - The `HANDOFF.md` sections "Current state" and "Next up" hold older text under today's
     summary. The session log is the reliable record.

## 6. Traps (details in `CLAUDE.md` ▸ "Traps")

- **Two coordinate systems.** On-screen coordinates follow page rotation. Annotations, text and
  redactions use unrotated page coordinates. Use the existing helpers (`_scene_to_pdf`,
  `_pdf_rect_to_scene`, `PdfDocument._to_vis/_to_page`).
- **Text edits use hairline redactions** through character centres, with pictures and lines
  protected. Links touching a redaction are put back afterwards.
- **Saving:** an incremental save only works on the original file. Otherwise the app writes a
  full copy and swaps it in.
- **MuPDF is not thread-safe.** Exports run on the main thread with a progress dialog on purpose.
  No QThread and no pdf2docx multiprocessing.
- **Keep the Page object in a local variable** before changing its annotations. Otherwise you get
  "weakly-referenced object no longer exists".
- **The build auto-bumps the version** every run. Use `-NoBump` to rebuild the same version.

## 7. Useful commands (give them to Kev one at a time; all on his Windows PC, in the pdf folder)

Run from source:

```powershell
python main.py
```

Build the Store package (this bumps the version):

```powershell
powershell -ExecutionPolicy Bypass -File .\build-msix.ps1
```

Rebuild without bumping:

```powershell
powershell -ExecutionPolicy Bypass -File .\build-msix.ps1 -NoBump
```

Install what the app needs (only after `requirements.txt` changes):

```powershell
python -m pip install -r requirements.txt
```
