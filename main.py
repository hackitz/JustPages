"""
JustPages — A Simple PDF Reader
Open, view, navigate, search, annotate, and do basic page ops on PDFs.

Stack: PySide6 (Qt 6) + PyMuPDF (fitz).
Run:   python main.py [optional.pdf]

Copyright (C) 2026 HackitzLabs.

This program is free software: you can redistribute it and/or modify it
under the terms of the GNU Affero General Public License as published by
the Free Software Foundation, either version 3 of the License, or (at your
option) any later version.

This program is distributed in the hope that it will be useful, but WITHOUT
ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or
FITNESS FOR A PARTICULAR PURPOSE.  See the GNU Affero General Public License
for more details.

You should have received a copy of the GNU Affero General Public License
along with this program.  If not, see <https://www.gnu.org/licenses/>.

Source code: see SOURCE_URL below.  JustPages uses PyMuPDF, which is itself
AGPL-3.0 unless you hold an Artifex commercial licence; that is why this
program is AGPL too.

This single file is the runnable prototype. See DESIGN.md for the target
multi-module architecture it will grow into.
"""
import sys
import os
import re
import math
import json
import csv
import shutil
import threading
import time
import hmac
import hashlib
import base64
import uuid
import zlib
import ctypes
import urllib.request
import urllib.error

import fitz  # PyMuPDF
from PySide6.QtCore import (
    Qt, QRectF, QPointF, QLineF, Signal, QStandardPaths, QObject, QThread,
    QSettings, QUrl, QTimer, QPoint, QBuffer, QByteArray, QIODevice, QEvent,
    QDate, QLocale, QRect, QRunnable, QThreadPool, QDir, QStorageInfo
)
from PySide6.QtGui import (
    QAction, QActionGroup, QPixmap, QImage, QPainter, QColor, QKeySequence, QIcon,
    QFont, QPen, QDesktopServices, QPainterPath, QTransform, QFontDatabase,
    QFontMetrics, QTextCursor, QPolygonF
)
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QGraphicsView, QGraphicsScene,
    QGraphicsPixmapItem, QGraphicsRectItem, QFileDialog, QListWidget,
    QListWidgetItem, QDockWidget, QToolBar, QLineEdit, QLabel, QMessageBox,
    QWidget, QVBoxLayout, QStatusBar, QTabWidget, QInputDialog, QColorDialog,
    QScrollArea, QFormLayout, QCheckBox, QComboBox, QPushButton, QAbstractItemView,
    QToolButton, QMenu, QHBoxLayout, QTextEdit, QGraphicsLineItem, QGraphicsEllipseItem,
    QGraphicsPolygonItem, QGraphicsPathItem,
    QDialog, QPlainTextEdit, QSpinBox, QDoubleSpinBox, QDialogButtonBox,
    QTreeWidget, QTreeWidgetItem, QRadioButton, QButtonGroup, QProgressDialog
)
from PySide6.QtPrintSupport import QPrinter, QPrintDialog, QPrintPreviewDialog
from PySide6.QtNetwork import QLocalServer, QLocalSocket

APP_TITLE = "JustPages — PDF Reader and Editor"
APP_VERSION = "1.0.22"   # kept in sync with AppxManifest.xml by build-msix.ps1
# Where the Corresponding Source for THIS build is published. The AGPL requires
# that anyone who receives the program can get the matching source, so this must
# point at a public repository holding the tag for the shipped version.
SOURCE_URL  = "https://github.com/hackitz/JustPages"
PAGE_GAP = 16          # gap between pages in the scroll view (scene units at zoom 1)
THUMB_WIDTH = 160      # thumbnail render width in px
MAX_RECENT = 8         # recent-files list length

# file types JustPages can open (non-PDF ones are converted to PDF on open)
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".tif", ".tiff",
              ".webp", ".pnm", ".ppm", ".pgm"}
DOC_EXTS = {".xps", ".oxps", ".epub", ".cbz", ".fb2", ".svg", ".mobi"}
TEXT_EXTS = {".txt", ".md", ".markdown", ".log", ".csv", ".py", ".json"}
OPENABLE_EXTS = {".pdf"} | IMAGE_EXTS | DOC_EXTS | TEXT_EXTS

DARK_QSS = """
QMainWindow, QWidget { background: #2b2b2b; color: #e0e0e0; }
QToolBar, QMenuBar, QDockWidget::title { background: #333; color: #e0e0e0; }
QMenuBar::item:selected, QMenu::item:selected { background: #455; }
QMenu { background: #333; color: #e0e0e0; }
QLineEdit, QComboBox, QAbstractItemView { background: #3c3c3c; color: #e0e0e0;
    border: 1px solid #555; }
QPushButton, QToolButton { background: #444; color: #e0e0e0; border: 1px solid #555;
    padding: 3px 8px; }
QPushButton:hover, QToolButton:hover { background: #505050; }
QToolButton:checked { background: #3a6ea5; color: #fff; }
QTabBar::tab { background: #3c3c3c; color: #ccc; padding: 4px 10px; }
QTabBar::tab:selected { background: #3a6ea5; color: #fff; }
QStatusBar { background: #333; color: #cfcfcf; }
"""

HIGH_CONTRAST_QSS = """
QMainWindow, QWidget { background: #000000; color: #ffffff; }
QToolBar, QMenuBar, QDockWidget::title, QStatusBar { background: #000; color: #fff;
    border: 1px solid #fff; }
QMenuBar::item:selected, QMenu::item:selected { background: #ffdd00; color: #000; }
QMenu { background: #000; color: #fff; border: 1px solid #fff; }
QLineEdit, QComboBox, QAbstractItemView, QTextEdit { background: #000; color: #ffff00;
    border: 2px solid #ffff00; }
QPushButton, QToolButton { background: #000; color: #ffff00; border: 2px solid #ffff00;
    padding: 3px 8px; }
QPushButton:hover, QToolButton:hover { background: #333; }
QToolButton:checked { background: #ffdd00; color: #000; }
QTabBar::tab { background: #000; color: #fff; border: 1px solid #fff; padding: 4px 10px; }
QTabBar::tab:selected { background: #ffdd00; color: #000; }
*:focus { border: 2px solid #ffdd00; }
"""

LIGHT_QSS = """
QMainWindow, QWidget { background: #f5f6f8; color: #1f2329; }
QToolBar, QMenuBar, QDockWidget::title { background: #edeef1; color: #1f2329;
    border: 0; }
QMenuBar::item:selected, QMenu::item:selected { background: #d6e4ff; }
QMenu { background: #ffffff; color: #1f2329; border: 1px solid #d0d4da; }
QLineEdit, QComboBox, QAbstractItemView { background: #ffffff; color: #1f2329;
    border: 1px solid #c7ccd4; }
QPushButton, QToolButton { background: #ffffff; color: #1f2329;
    border: 1px solid #c7ccd4; padding: 3px 8px; }
QPushButton:hover, QToolButton:hover { background: #eef1f6; }
QToolButton:checked { background: #cfe0ff; border-color: #7aa7ff; }
QTabBar::tab { background: #e6e8ec; color: #333; padding: 4px 10px; }
QTabBar::tab:selected { background: #cfe0ff; color: #111; }
QStatusBar { background: #edeef1; color: #444; }
"""

TOOL_HINTS = {
    "pan": "Pan / scroll mode",
    "text": "Select Text: drag over text to copy it (Ctrl+C copies it again)",
    "highlight": "Highlight: drag across the words (Alt+drag for a box)",
    "underline": "Underline: drag across the words (Alt+drag for a box)",
    "strikeout": "Strikethrough: drag across the words (Alt+drag for a box)",
    "line": "Line: drag to draw. Hold Shift to keep it straight or at 45 degrees",
    "arrow": "Arrow: drag from the tail to the point. Hold Shift to keep it straight",
    "date": "Date: click to put today's date on the page",
    "initials": "Initials: click to put your initials on the page",
    "check": "Checkmark: click each box to tick it",
    "cross": "Cross: click each box to mark it",
    "pen": "Pen: drag to draw freehand",
    "note": "Note: click to place a sticky note",
    "rect": "Rectangle: drag to draw a box",
    "oval": "Oval: drag to draw an ellipse",
    "delete": "Delete: click an annotation to remove it",
    "edittext": "Edit Text: click a paragraph to change its words. Click away or "
                "Ctrl+Enter to finish, Esc to cancel",
    "replaceimg": "Replace Image: click an image to swap it",
    "redact": "Redact: drag over content to permanently remove it",
    "calibrate": "Calibrate: drag a line over a known distance, then enter its length",
    "measure": "Measure: drag a line to measure distance",
    "area": "Area: click each corner, double-click to finish",
    "pin": "Issue Pin: click to drop a numbered pin",
    "stamp": "Stamp: click to place the selected stamp",
    "photo": "Picture: click where it should go - you can move and resize it afterwards",
    "select": "Select Objects: click a picture, text box, signature, shape or note to "
              "move or resize it. Delete removes it; arrow keys nudge it",
    "addtext": "Add Text: click where the text should go and type. Click away or press "
               "Ctrl+Enter to finish, Esc to cancel",
    "signature": "Signature: click where your signature should go",
    "crop": "Crop: drag a box around what should stay visible",
    "link": "Link: drag a box to make a link, or click a link (outlined) to change it",
}


# ---------------------------------------------------------------------------
# Movable objects (pictures, text boxes, signatures)
# ---------------------------------------------------------------------------
# Pictures and signatures are placed as image *stamp annotations*, so they stay
# selectable, movable and resizable, and Final Copy bakes them into the page.
# PyMuPDF only accepts an image for a stamp from 1.26.0; on an older build a
# picture is burned straight into the page as before (it works, but can't move).
try:
    _PYMUPDF_VER = tuple(int(x) for x in fitz.VersionBind.split(".")[:2])
except Exception:
    _PYMUPDF_VER = (0, 0)
IMAGE_STAMPS = _PYMUPDF_VER >= (1, 26)

# Text boxes use the three standard PDF faces, which every PDF reader has.
# Bold/italic are deliberately not offered: MuPDF rewrites a bold face name
# back to the regular one when the box is updated (checked on 1.26 and 1.28).
TEXT_FONTS = [("Helvetica", "helv"), ("Times", "tiro"), ("Courier", "cour")]
_TEXT_FONT_QT = {"helv": "Arial", "tiro": "Times New Roman", "cour": "Courier New"}

_KEEP = object()    # "leave this property as it is" for the object setters

# scanned-signature cleanup: near-white becomes see-through, with a soft edge
_WHITEN_TABLE = bytes(0 if g >= 235 else (255 if g < 180 else int((235 - g) * 255 / 55))
                      for g in range(256))


def _rgb3(c):
    """A PDF colour list (gray, RGB or CMYK) as an (r, g, b) tuple, or None."""
    if not c:
        return None
    c = list(c)
    if len(c) == 1:
        return (c[0], c[0], c[0])
    if len(c) == 4:
        k = c[3]
        return tuple((1 - v) * (1 - k) for v in c[:3])
    return tuple(c[:3])


def _qimage_png_bytes(img):
    ba = QByteArray()
    buf = QBuffer(ba)
    buf.open(QIODevice.WriteOnly)
    img.save(buf, "PNG")
    buf.close()
    return bytes(ba.data())


def _image_bytes_from_path(path):
    """Bytes MuPDF can embed: the file itself if MuPDF can read it (keeps a JPEG
    a JPEG), otherwise the picture re-encoded as PNG through Qt. None if neither."""
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError:
        return None
    try:
        fitz.Pixmap(data)
        return data
    except Exception:
        pass
    img = QImage(path)
    if img.isNull():
        return None
    return _qimage_png_bytes(img)


def _whiten_png(png):
    """Make a white or near-white background see-through (scanned signatures)."""
    try:
        base = fitz.Pixmap(png)
        if base.alpha:
            base = fitz.Pixmap(base, 0)
        if base.colorspace is None or base.colorspace.n != 3:
            base = fitz.Pixmap(fitz.csRGB, base)
        gray = fitz.Pixmap(fitz.csGRAY, base)
        out = fitz.Pixmap(base, 1)
        out.set_alpha(gray.samples.translate(_WHITEN_TABLE))
        return out.tobytes("png")
    except Exception:
        return png


# ---------------------------------------------------------------------------
# Licensing / trial
# ---------------------------------------------------------------------------
# JustPages is free forever to read ONE document at a time. For the first
# TRIAL_DAYS everything is unlocked; after that, opening a SECOND document while
# one is already open needs a one-time Payhip licence, valid LICENSE_TERM_DAYS
# from activation.
#
# The app NEVER holds the Payhip product secret. It POSTs the key to the
# HackitzLabs Cloudflare Worker, which holds the secret and exposes verify only,
# never enable/disable. Source: "chrome extension/licence-proxy/".
#
# The app touches the network EXACTLY ONCE: when the user clicks Activate. There
# is no launch-time check, no periodic re-verification, no telemetry, no update
# ping. The published privacy policy must say precisely that and nothing more.

LICENSE_VERIFY_URL = "https://hackitzlabs-licence.hackitzlabs.workers.dev/v1/license/verify"
LICENSE_PRODUCT    = "justpages"
PAYHIP_BUY_URL     = "https://payhip.com/b/FfwEZ"
TRIAL_DAYS         = 30
LICENSE_TERM_DAYS  = 730     # 2 years from activation
FREE_TABS_LIMIT    = 1       # documents per WINDOW without a licence;
                             # windows themselves are unlimited and always free
VERIFY_TIMEOUT     = 15      # seconds

# Obfuscation only. This signs the local licence record so that hand-editing
# license.json to fake an activation date invalidates it. It is NOT a secret,
# NOT the Payhip secret, and it ships inside the app where anyone can read it.
# Honest-user friction for a $4.99 app, not DRM. Do not treat it as security.
_RECORD_KEY = b"JustPages-local-record-v1"


def _appdata_dir():
    base = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)
    d = os.path.join(base or os.path.expanduser("~"), "JustPages")
    os.makedirs(d, exist_ok=True)
    return d


def _recovery_dir():
    """Where recovery copies live. Never near the reader's own file."""
    d = os.path.join(_appdata_dir(), "recovery")
    os.makedirs(d, exist_ok=True)
    return d


def recovery_paths(rid):
    """(pdf, json) for one recovery id."""
    base = os.path.join(_recovery_dir(), rid)
    return base + ".pdf", base + ".json"


def _signature_path():
    """The saved signature. Kept on this computer only, beside settings.json."""
    return os.path.join(_appdata_dir(), "signature.png")


# ---------------------------------------------------------------------------
# Fonts for editing text that is part of the page
# ---------------------------------------------------------------------------
# Most PDFs carry only a *subset* of each font - the letters the document
# happened to use - and those can't be reused for new words. So an edit uses,
# in order: the document's own font if it is embedded whole and has every letter
# needed; the same font installed on this computer (Windows' Fonts folder); and
# last a standard PDF font of the same kind (serif / sans / mono, bold / italic).
_SUBSET_RE = re.compile(r"^[A-Z]{6}\+")
_STYLE_WORDS = ("bolditalic", "semibold", "demibold", "extrabold", "extralight",
                "bold", "italic", "light", "black", "medium", "heavy", "thin",
                "condensed", "narrow")


def _font_key(name):
    s = _SUBSET_RE.sub("", name or "").lower()
    s = re.sub(r"[^a-z0-9]", "", s).replace("oblique", "italic")
    s = re.sub(r"mt$", "", s)
    s = re.sub(r"ps(?=(bold|italic|bolditalic)?$)", "", s)
    return s.replace("regular", "")


def _family_key(key):
    changed = True
    while changed:
        changed = False
        for w in _STYLE_WORDS:
            if key.endswith(w) and len(key) > len(w):
                key = key[:-len(w)]
                changed = True
    return key


def _system_font_dirs():
    dirs = []
    win = os.environ.get("WINDIR") or os.environ.get("SystemRoot")
    if win:
        dirs.append(os.path.join(win, "Fonts"))
    local = os.environ.get("LOCALAPPDATA")
    if local:
        dirs.append(os.path.join(local, "Microsoft", "Windows", "Fonts"))
    if sys.platform != "win32":
        dirs += ["/usr/share/fonts", os.path.expanduser("~/.fonts"),
                 "/Library/Fonts", "/System/Library/Fonts"]
    return [d for d in dirs if os.path.isdir(d)]


_FONT_INDEX = None


def _font_index():
    """{font key: path} and {family key: [(path, bold, italic)]} for the fonts
    installed on this computer. Built once; cached in the settings folder."""
    global _FONT_INDEX
    if _FONT_INDEX is not None:
        return _FONT_INDEX
    cache_path = os.path.join(_appdata_dir(), "font-index.json")
    try:
        with open(cache_path, encoding="utf-8") as f:
            cache = json.load(f)
    except (OSError, ValueError):
        cache = {}
    exact, families, fresh = {}, {}, {}
    for d in _system_font_dirs():
        for root, _dirs, files in os.walk(d):
            for fn in files:
                if not fn.lower().endswith((".ttf", ".otf", ".ttc")):
                    continue
                p = os.path.join(root, fn)
                try:
                    st = os.stat(p)
                except OSError:
                    continue
                sig = [st.st_size, int(st.st_mtime)]
                ent = cache.get(p)
                if ent and ent[:2] == sig:
                    info = ent[2]
                else:
                    try:
                        f = fitz.Font(fontfile=p)
                        info = [f.name, bool(f.is_bold), bool(f.is_italic)]
                    except Exception:
                        info = None
                fresh[p] = sig + [info]
                if info:
                    k = _font_key(info[0])
                    exact.setdefault(k, p)
                    families.setdefault(_family_key(k), []).append((p, info[1], info[2]))
    try:
        with open(cache_path, "w", encoding="utf-8") as f:
            json.dump(fresh, f)
    except OSError:
        pass
    _FONT_INDEX = (exact, families)
    return _FONT_INDEX


class FontChoice:
    """How an edited run of text is written: kind is "original", "system" or
    "standard"; label is what to tell the user."""

    def __init__(self, kind, label, fontname, font, fontfile=None, buffer=None):
        self.kind, self.label, self.fontname, self.font = kind, label, fontname, font
        self.fontfile, self.buffer = fontfile, buffer

    def install(self, page):
        if self.fontfile:
            page.insert_font(fontname=self.fontname, fontfile=self.fontfile)
        elif self.buffer:
            page.insert_font(fontname=self.fontname, fontbuffer=self.buffer)

    def width(self, text, size):
        return self.font.text_length(text, fontsize=size)


def _standard_font(name, flags):
    low = (name or "").lower()
    mono = bool(flags & 8) or any(w in low for w in ("courier", "mono", "consol"))
    serif = bool(flags & 4) or any(w in low for w in (
        "times", "serif", "roman", "georgia", "garamond", "cambria", "book", "minion"))
    if "sans" in low:
        serif = False
    bold = bool(flags & 16) or any(w in low for w in ("bold", "black", "heavy", "semibold"))
    italic = bool(flags & 2) or any(w in low for w in ("italic", "oblique"))
    base = "co" if mono else ("ti" if serif else "he")
    codes = {"he": ("helv", "hebo", "heit", "hebi"), "ti": ("tiro", "tibo", "tiit", "tibi"),
             "co": ("cour", "cobo", "coit", "cobi")}[base]
    code = codes[(1 if bold else 0) + (2 if italic else 0)]
    labels = {"he": "Helvetica", "ti": "Times", "co": "Courier"}
    return code, labels[base] + (" Bold" if bold else "") + (" Italic" if italic else "")


def _qt_family_for(name, flags):
    code, _label = _standard_font(name, flags)
    return {"he": "Arial", "ti": "Times New Roman", "co": "Courier New"}[code[:2]]


def _initials_path():
    return os.path.join(_appdata_dir(), "initials.txt")


def _load_initials():
    try:
        with open(_initials_path(), encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


def _save_initials(text):
    try:
        with open(_initials_path(), "w", encoding="utf-8") as f:
            f.write(text.strip())
        return True
    except OSError:
        return False


def combine_pdfs(items, out_path):
    """Write the pages of every item, in order, to one new PDF. An item is a
    file path, or an open PdfDocument - which is taken as it is on screen,
    unsaved changes included. Pictures and other openable files are converted.
    Returns (pages, skipped) where skipped is [(name, reason)]. Raises if
    nothing could be read."""
    out = fitz.open()
    skipped = []
    for p in items:
        if not isinstance(p, str):
            try:
                out.insert_pdf(p.doc)       # the open document itself, in memory
            except Exception as e:
                skipped.append((p.path or "open document", str(e) or "it could not be read"))
            continue
        src = None
        try:
            src = fitz.open(p)
            if src.needs_pass:
                skipped.append((p, "it is password-protected"))
                continue
            if not src.is_pdf:
                conv = fitz.open("pdf", src.convert_to_pdf())
                src.close()
                src = conv
            out.insert_pdf(src)
        except Exception as e:
            skipped.append((p, str(e) or "it could not be read"))
        finally:
            if src is not None:
                try:
                    src.close()
                except Exception:
                    pass
    if out.page_count == 0:
        out.close()
        raise ValueError("None of the files could be read.")
    out.save(out_path, garbage=3, deflate=True)
    n = out.page_count
    out.close()
    return n, skipped


def _license_path():
    # Deliberately NOT settings.json. Each window holds its own in-memory copy
    # of settings, so two windows saving can clobber it (see CLAUDE.md traps).
    # Licence state is read and written on demand and never cached per window.
    return os.path.join(_appdata_dir(), "license.json")


# ---------------------------------------------------------------------------
# Takeoff metadata — what JustPages stores inside a PDF about measurement.
#
# Lives in the PDF catalog under /JustPages, NOT in document metadata: the
# Protect menu's "Remove Private Information" and "Private Copy" strip
# metadata, which would silently destroy a drawing's calibration.
#
# Shape: {"v": 1, "pins": <int>}. The pin counter and nothing else.
#
# Per-page calibration does NOT live here - it lives on the page object itself
# under /JustPagesScale, so it follows the page when pages are reordered,
# deleted or inserted. 1.0.15 and 1.0.16 also carried an always-empty "pages"
# map here, a second home for the same thing that was never written to; it is
# read and discarded rather than kept. The version stays 1 deliberately: the
# change is compatible both ways (1.0.16 reading a payload with no "pages"
# falls back to {}), and bumping it would make those builds discard the pin
# counter they can perfectly well read.
# ---------------------------------------------------------------------------
TAKEOFF_META_VERSION = 1


def empty_takeoff_meta():
    return {"v": TAKEOFF_META_VERSION, "pins": 0}


def encode_takeoff_meta(meta):
    """Pack takeoff metadata into an ASCII string safe for a PDF string object.

    JSON, then base64 - base64 so the payload can never contain a parenthesis,
    backslash or non-ASCII character that would need escaping where it is
    stored. A unit of 'm²' must survive the round trip intact.
    """
    raw = json.dumps(meta, sort_keys=True, separators=(",", ":"))
    return base64.b64encode(raw.encode("utf-8")).decode("ascii")


def takeoff_payload_readable(raw):
    """True when raw is absent or this build understands it.

    False means a newer JustPages (or something else) wrote it, so we must not
    flatten it back to our own defaults on the next save. The format ships
    inside customer documents; silently discarding a version we do not know is
    how a migration path gets destroyed.
    """
    if not raw:
        return True
    try:
        meta = json.loads(base64.b64decode(raw, validate=True).decode("utf-8"))
    except Exception:
        return False
    return isinstance(meta, dict) and meta.get("v") == TAKEOFF_META_VERSION


def decode_takeoff_meta(raw):
    """Unpack what encode_takeoff_meta wrote. Never raises.

    Anything unreadable - absent, corrupt, or written by a version this build
    does not know - comes back as empty metadata. An unrecognised payload may
    cost the reader their calibration; it must never cost them the document.
    """
    if not raw:
        return empty_takeoff_meta()
    try:
        meta = json.loads(base64.b64decode(raw, validate=True).decode("utf-8"))
        if not isinstance(meta, dict) or meta.get("v") != TAKEOFF_META_VERSION:
            return empty_takeoff_meta()
        return {"v": TAKEOFF_META_VERSION,
                "pins": int(meta.get("pins") or 0)}
    except Exception:
        return empty_takeoff_meta()


# ---------------------------------------------------------------------------
# Measurement maths. Module level and free of Qt and PyMuPDF so test_logic.py
# can exercise it directly: these are the numbers a takeoff is built from, and
# a wrong total is more expensive than an absent one.
# ---------------------------------------------------------------------------
def point_distance(p1, p2):
    """Straight-line distance between two (x, y) pairs, in PDF points."""
    return math.hypot(p2[0] - p1[0], p2[1] - p1[1])


def polygon_area(points):
    """Shoelace area of an (x, y) sequence, in square PDF points.

    Fewer than three vertices encloses nothing, so it is 0.0 rather than an
    error: a half-finished area measurement is a normal thing to have on screen.
    """
    if len(points) < 3:
        return 0.0
    total = 0.0
    n = len(points)
    for i in range(n):
        x1, y1 = points[i]
        x2, y2 = points[(i + 1) % n]
        total += x1 * y2 - x2 * y1
    return abs(total) / 2.0


MEASURE_END_STYLES = ("none", "open", "closed", "dots", "ticks")
MEASURE_WEIGHTS = ("thin", "normal", "thick", "extra")


def measure_line_ends(style):
    """(start, end) line-end symbols for a distance measurement.

    Arrows at both ends are the drafting convention for a dimension and read
    unambiguously as "this span". PDF has two of them: an OPEN arrow is a bare
    V of two strokes, a CLOSED arrow is a filled triangle. Dots show exactly
    where you clicked, which matters when snapping to a corner. Ticks are the
    architectural habit. Anything unknown falls back to a plain line.

    "arrows" is the name this setting used before the two were separated, and
    still means the open V it always wrote.
    """
    return {
        "open": (fitz.PDF_ANNOT_LE_OPEN_ARROW, fitz.PDF_ANNOT_LE_OPEN_ARROW),
        "arrows": (fitz.PDF_ANNOT_LE_OPEN_ARROW, fitz.PDF_ANNOT_LE_OPEN_ARROW),
        "closed": (fitz.PDF_ANNOT_LE_CLOSED_ARROW, fitz.PDF_ANNOT_LE_CLOSED_ARROW),
        "dots": (fitz.PDF_ANNOT_LE_CIRCLE, fitz.PDF_ANNOT_LE_CIRCLE),
        "ticks": (fitz.PDF_ANNOT_LE_SLASH, fitz.PDF_ANNOT_LE_SLASH),
    }.get(style, (fitz.PDF_ANNOT_LE_NONE, fitz.PDF_ANNOT_LE_NONE))


MEASURE_END_SIZES = ("small", "normal", "large", "huge")


def measure_end_size_pts(size):
    """Arrowhead length in PDF points, independent of the line weight.

    A PDF line-end symbol has no size of its own - viewers scale it from the
    border width, so a hairline can only ever have a tiny head. Drawing the
    head as geometry instead buys the thing a dimension actually wants: a
    thin, precise line with a head you can see.
    """
    return {"small": 4.0, "normal": 7.0, "large": 11.0, "huge": 16.0}.get(
        size, 7.0)


def arrow_polyline_points(p1, p2, head):
    """The vertices of a dimension line with a V head at each end.

    One polyline traces the whole thing - first head, shaft, second head -
    by retracing through each tip, so a measurement stays ONE annotation
    rather than a shaft plus two heads to keep in sync.

    The order is fixed and load-bearing: index 1 and index 4 are the measured
    points, and everything that reads a measurement's length relies on that.
    """
    x1, y1 = float(p1[0]), float(p1[1])
    x2, y2 = float(p2[0]), float(p2[1])
    dx, dy = x2 - x1, y2 - y1
    ln = math.hypot(dx, dy) or 1.0
    ux, uy = dx / ln, dy / ln
    px, py = -uy, ux
    w = head * 0.42
    a1 = (x1 + ux * head + px * w, y1 + uy * head + py * w)
    a2 = (x1 + ux * head - px * w, y1 + uy * head - py * w)
    b1 = (x2 - ux * head + px * w, y2 - uy * head + py * w)
    b2 = (x2 - ux * head - px * w, y2 - uy * head - py * w)
    return [a1, (x1, y1), a2, (x1, y1), (x2, y2), b1, (x2, y2), b2]


ARROW_SHAFT_INDICES = (1, 4)    # which vertices are the measured points


def measure_border_width(weight):
    """Line width for a measurement, in points.

    This is also what sizes the arrowhead: a PDF line-end symbol has no size
    of its own, so viewers scale it from the line's border width. "Bigger
    arrows" and "heavier line" are the same setting, and saying otherwise
    would promise a control PDF does not have.
    """
    return {"thin": 1.0, "normal": 1.5, "thick": 2.5, "extra": 4.0}.get(
        weight, 1.5)


def label_font_size(page_width, page_height, multiplier=1.0):
    """Font size for a measurement label, in points, sized to the sheet.

    A fixed 9pt is legible on a letter page and microscopic on an ARCH D
    drawing, which is the size that actually gets measured.

    Sized from the LONG edge, not the height: drawings are usually landscape,
    and keying off height would quietly shrink labels on exactly those sheets
    and resize every label again the moment a page was rotated. 792/88 = 9, so
    a letter page keeps what it had in either orientation; a 2592pt sheet gets
    ~29.5pt. Clamped so a thumbnail or a wall-sized page still gives something
    sane. The label is a real annotation, so this is what prints, too.
    """
    try:
        long_edge = max(float(page_width), float(page_height))
        fs = (long_edge / 88.0) * float(multiplier)
    except (TypeError, ValueError):
        return 9.0
    return max(6.0, min(72.0, fs))


FIT_PAGE_MARGIN = 24      # viewport pixels left around a page by View > Fit Page


def fit_page_zoom(page_w, page_h, view_w, view_h, margin=FIT_PAGE_MARGIN):
    """Zoom at which a whole page fits the view, or None if there is no answer.

    page_w/page_h are the page AS SHOWN (rotation and crop already applied), in
    points; view_w/view_h are viewport pixels. None for an empty page or a view
    too small to leave any room, so the caller keeps the zoom it has.
    """
    room_w, room_h = view_w - margin, view_h - margin
    if page_w <= 0 or page_h <= 0 or room_w <= 0 or room_h <= 0:
        return None
    return min(room_w / page_w, room_h / page_h)


def format_length(pts, scale, unit):
    """A length for display. Uncalibrated falls back to true PDF inches."""
    if scale:
        return "%.2f %s" % (pts * scale, unit)
    return "%.2f in" % (pts / 72.0)


def format_area(pts2, scale, unit):
    """An area for display. Uncalibrated falls back to true PDF inches."""
    if scale:
        return "%.2f %s²" % (pts2 * scale ** 2, unit)
    return "%.2f in²" % (pts2 / (72.0 ** 2))


def group_takeoff(rows):
    """Total takeoff rows by name, kind and unit. Returns a list of groups.

    Three rules, each here because breaking it produces a number nobody can
    justify:

    - KIND is part of the key, so a length is never added to an area.
    - UNIT is part of the key, so feet and millimetres under one name stay
      apart. Calibration is per page, and one drawing may well mix them.
    - A measurement with no name groups under "Unlabelled" and sorts LAST. It
      is the absence of a name, not a name, and it must never vanish into
      something the estimator did name.

    Names match without regard to case or surrounding space - typing "Wall"
    once and "wall" nine times is a typo, not two things - but the FIRST
    spelling seen is the one reported, so the totals read the way they were
    typed rather than in some normalised form nobody wrote.
    """
    groups, order = {}, []
    for r in rows:
        name = (r.get("label") or "").strip()
        kind = r.get("kind") or ""
        unit = r.get("unit") or ""
        key = (name.casefold(), kind, unit)
        g = groups.get(key)
        if g is None:
            g = {"label": name or "Unlabelled", "kind": kind, "unit": unit,
                 "total": 0.0, "count": 0, "rows": []}
            groups[key] = g
            order.append(key)
        try:
            g["total"] += float(r.get("value") or 0.0)
        except (TypeError, ValueError):
            pass        # a row we cannot read is still a row that exists
        g["count"] += 1
        g["rows"].append(r)
    # not key[0] is True for the unnamed group, and True sorts after False
    order.sort(key=lambda k: (not k[0], k[0], k[1], k[2]))
    return [groups[k] for k in order]


def display_unit(kind, unit):
    """How a unit READS for a given kind, wherever a person will see it.

    A takeoff row carries the LINEAR unit even for an area - `kind` is what
    says it is an area - so the squared sign is added here. One definition,
    used by the panel and by the CSV: "384.13 ft" against a floor area is not
    a cosmetic slip on a quote, and it would be worse to get it right in one
    place and wrong in the other.
    """
    return (unit + "\u00b2") if kind == "area" else unit


# ---------------------------------------------------------------------------
# Crash recovery — the pure decisions. Nothing here touches a file or a
# document; see docs/superpowers/specs/2026-12-08-crash-recovery-design.md.
# ---------------------------------------------------------------------------
RECOVERY_META_VERSION = 1
RECOVERY_INTERVAL_S = 180.0      # the default; the reader may choose 90
RECOVERY_TICK_MS = 30000         # how often we ASK; cheap, and usually does nothing

# Ids dropped while a write may still be in flight. drop_recovery() deletes two
# files BY NAME; if the worker has not written them yet it deletes nothing and
# returns happily, and the worker then lands them - leaving a recovery copy for
# a document that is already closed and clean, which the next launch would
# offer back. The writer checks this set before and after it lands anything.
_recovery_abandoned = set()

# Mirrors the `recovery_enabled` setting. A module global rather than a
# per-window flag because `recoverable()` lives on the document, which has no
# window to ask - and because every window must agree the moment it changes.
_recovery_enabled = True
_recovery_notice_shown = False
_protected_notice_shown = False


def encode_recovery_meta(meta):
    """What a recovery copy IS, as readable JSON.

    Plain text rather than base64, unlike the takeoff payload: that one lives
    inside a customer's PDF and must survive every escaping rule a PDF string
    has. This one is our own file in our own folder, and someone poking at
    %APPDATA% wondering what JustPages left there deserves to be able to read
    the answer.
    """
    return json.dumps(meta, sort_keys=True, indent=1)


def decode_recovery_meta(raw):
    """What encode_recovery_meta wrote, or None. Never raises.

    None for absent, corrupt, or a version this build does not know. Declining
    an unknown version matters more here than almost anywhere else: a recovery
    is read at the exact moment someone is counting on it, and handing them a
    half-understood one is worse than admitting we cannot read it.
    """
    if not raw:
        return None
    try:
        meta = json.loads(raw)
    except Exception:
        return None
    if not isinstance(meta, dict) or meta.get("v") != RECOVERY_META_VERSION:
        return None
    return meta


def recovery_is_due(dirty, last_write, now, interval=RECOVERY_INTERVAL_S):
    """Whether this document should be copied for recovery now.

    A clean document has nothing worth recovering - its work is already in the
    file the reader can see.
    """
    if not dirty:
        return False
    try:
        return (float(now) - float(last_write or 0.0)) >= float(interval)
    except (TypeError, ValueError):
        return False


def describe_recovery_age(when, now):
    """How long before the end that copy was taken, in words.

    A negative difference is clamped to zero rather than reported: a machine
    whose clock moved - a dead BIOS battery, a timezone change - must not be
    told its work is from the future, which would make the whole dialog look
    untrustworthy at the worst possible moment.
    """
    if when is None:
        return "time unknown"
    try:
        gap = max(0.0, float(now) - float(when))
    except (TypeError, ValueError):
        return "time unknown"
    mins = int(gap // 60)
    if mins < 1:
        return "less than a minute earlier"
    if mins < 60:
        return "%d minute%s earlier" % (mins, "" if mins == 1 else "s")
    hours = mins // 60
    if hours < 24:
        return "%d hour%s earlier" % (hours, "" if hours == 1 else "s")
    # Days, once there are any. Hours never stop counting on their own, and a
    # copy found a fortnight later reading "288 hours earlier" tells the reader
    # nothing at the one moment they need to judge whether it is worth having.
    days = hours // 24
    return "%d day%s earlier" % (days, "" if days == 1 else "s")


def _recovery_when(entry):
    """The timestamp on one scanned entry, or None when we cannot tell."""
    meta = entry.get("meta") if isinstance(entry, dict) else None
    if not isinstance(meta, dict):
        return None
    try:
        return float(meta.get("when"))
    except (TypeError, ValueError):
        return None


def sort_recoveries(entries):
    """What was found, newest first, with unknown times last.

    An entry whose description is missing or unreadable is still returned. The
    crash may have landed between the two writes, and the PDF is the half worth
    having; refusing to offer it because we cannot say WHEN it was taken would
    throw away the one thing the reader came back for. Entries with no time
    keep the order they arrived in - there is nothing to sort them by, and
    inventing one would imply knowledge we do not have.
    """
    known, unknown = [], []
    for entry in entries:
        (known if _recovery_when(entry) is not None else unknown).append(entry)
    known.sort(key=_recovery_when, reverse=True)
    return known + unknown


def scan_recoveries():
    """Every recovery copy left on this machine, newest first.

    Entries are built from the PDF, because the PDF is the work; its sibling
    JSON only describes it. A '.tmp' file is a write that was still in flight
    and is ignored entirely - it may be half a document, and half a document
    offered back as whole is worse than nothing.
    """
    try:
        names = sorted(os.listdir(_recovery_dir()))
    except Exception:
        return []
    found = []
    for name in names:
        if not name.lower().endswith(".pdf"):
            continue
        rid = name[:-4]
        pdf_path, json_path = recovery_paths(rid)
        if not os.path.isfile(pdf_path):
            continue
        raw = ""
        try:
            with open(json_path, "r", encoding="utf-8") as f:
                raw = f.read()
        except Exception:
            raw = ""
        found.append({"id": rid, "pdf": pdf_path,
                      "meta": decode_recovery_meta(raw)})
    return sort_recoveries(found)

def takeoff_csv_rows(groups):
    """The takeoff as spreadsheet rows: a header, then each group's
    measurements followed by its subtotal, then a grand total per kind and
    unit.

    Numbers go out at FULL precision and the spreadsheet does the rounding. A
    CSV is data, not a printed report: rounding here would throw away precision
    the reader cannot get back, and a column whose rows do not add up to their
    own subtotal is a file nobody trusts twice. Each subtotal is accumulated
    from the very values printed above it, in that order, so SUM() over those
    rows equals it to the last digit.

    The Row column exists so a subtotal is never mistaken for a measurement -
    every other column is filled in on both - and so the file can be filtered
    and SUMIF'd. A measurement drawn before labelling existed is marked
    `measurement-legacy`: it was recomputed at the page's current scale, which
    may not be the scale it was drawn at, and an unmarked number like that has
    no place in a file somebody builds a quote from.
    """
    out = [["Row", "Label", "Kind", "Value", "Unit", "Page"]]
    grand = {}
    for g in groups:
        unit_shown = display_unit(g["kind"], g["unit"])
        subtotal = 0.0
        for r in g["rows"]:
            try:
                value = float(r.get("value") or 0.0)
            except (TypeError, ValueError):
                value = 0.0
            subtotal += value      # the exact rows above, in the order printed
            out.append(["measurement-legacy" if r.get("legacy") else "measurement",
                        g["label"], g["kind"], value, unit_shown,
                        int(r.get("page") or 0) + 1])
        out.append(["subtotal", g["label"], g["kind"], subtotal, unit_shown, ""])
        key = (g["kind"], g["unit"])
        grand[key] = grand.get(key, 0.0) + subtotal
    for kind, unit in sorted(grand):
        out.append(["total",
                    "All areas" if kind == "area" else "All lengths",
                    kind, grand[(kind, unit)], display_unit(kind, unit), ""])
    return out


def encode_page_scale(scale, unit):
    """One page's calibration as a PDF string object, ready for xref_set_key.

    Base64 inside parentheses: the payload can then never contain a bracket or
    backslash that would break the surrounding PDF string, whatever the user
    typed as a unit.
    """
    raw = json.dumps({"s": float(scale), "u": unit or "in"},
                     sort_keys=True, separators=(",", ":"))
    return "(" + base64.b64encode(raw.encode("utf-8")).decode("ascii") + ")"


def decode_page_scale(raw):
    """{"scale": float, "unit": str} from what encode_page_scale wrote, else None.

    None for an absent, null, corrupt or non-positive scale. An unreadable
    calibration leaves the page uncalibrated, which the app states plainly,
    rather than producing a number nobody can justify.
    """
    if not raw:
        return None
    raw = raw.strip()
    if raw == "null":
        return None
    if raw.startswith("(") and raw.endswith(")"):
        raw = raw[1:-1]
    try:
        meta = json.loads(base64.b64decode(raw, validate=True).decode("utf-8"))
        scale = float(meta["s"])
        # json.loads accepts NaN and Infinity, and neither is <= 0, so without
        # this a corrupt payload prints "nan ft" on the drawing.
        if not math.isfinite(scale) or scale <= 0:
            return None
        return {"scale": scale, "unit": meta.get("u") or "in"}
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Measurement markers. A measurement is TWO annotations - the Line or Polygon
# holding the geometry, and the FreeText printing its value - and they have to
# move, update and delete together, or the drawing ends up showing a number
# the app no longer believes. Both halves carry a shared id on a private
# annotation key; Subject is left for the human label, because Subject is what
# other PDF readers print in their comment list.
# ---------------------------------------------------------------------------
MEASURE_SUBJECT_TAG = "JP1"


def encode_measure_subject(role, mid, label=""):
    """The OLD marker, as 1.0.15 and 1.0.16 wrote it into Subject.

    Nothing writes this any more - the marker lives on a private annotation
    key now, and Subject is left for the human label. It is kept only so
    parse_measure_subject and measure_identity can be tested against the real
    legacy format rather than a hand-typed imitation of it. Do not call it to
    write a measurement.

    role is "m" for the shape carrying the geometry, "l" for the label that
    prints its value. Both halves share mid, which is how the pair is found
    again later.
    """
    return "%s|%s|%s|%s" % (MEASURE_SUBJECT_TAG, role, mid, label or "")


def parse_measure_subject(subject):
    """(role, mid, label) for one of ours, None for anything else.

    Split with maxsplit=3 so a label containing the separator - "wall | north"
    - comes back whole.
    """
    if not subject:
        return None
    parts = subject.split("|", 3)
    if len(parts) != 4 or parts[0] != MEASURE_SUBJECT_TAG:
        return None
    if parts[1] not in ("m", "l"):
        return None
    return (parts[1], parts[2], parts[3])


MEASURE_KEY = "JustPagesMeasure"


def encode_measure_key(role, mid):
    """The measurement marker, as a PDF string for a private annotation key.

    It lives on its own key rather than in Subject because Subject is what
    Acrobat, Preview and every other reader SHOW in their comment list. With
    the marker there, each measurement reads "JP1|m|3f2a1b9c|" to anyone who
    opens the file elsewhere - and once labels ship it would read
    "JP1|m|3f2a1b9c|kitchen floor". Subject is for the human label alone.
    """
    raw = json.dumps({"r": role, "m": mid}, sort_keys=True,
                     separators=(",", ":"))
    return "(" + base64.b64encode(raw.encode("utf-8")).decode("ascii") + ")"


def parse_measure_key(raw):
    """(role, mid) from what encode_measure_key wrote, else None. Never raises."""
    if not raw:
        return None
    raw = raw.strip()
    if raw == "null":
        return None
    if raw.startswith("(") and raw.endswith(")"):
        raw = raw[1:-1]
    try:
        meta = json.loads(base64.b64decode(raw, validate=True).decode("utf-8"))
        role, mid = meta.get("r"), meta.get("m")
        if role in ("m", "l") and isinstance(mid, str) and mid:
            return (role, mid)
    except Exception:
        pass
    return None


def measure_identity(subject, key_raw):
    """(role, mid, label) for a measurement annotation, or None.

    Reads the private key first and takes Subject as the human label. Falls
    back to the old "JP1|role|mid|label" Subject written by 1.0.15 and 1.0.16,
    so those drawings keep working unchanged.

    The key wins when both are present: a measurement re-saved by this build
    carries the new key AND its old Subject, and the stale label baked into
    that Subject must not overwrite the real one.
    """
    parsed = parse_measure_key(key_raw)
    if parsed:
        legacy = parse_measure_subject(subject)
        # A measurement re-saved by this build carries the new key AND the old
        # marker still sitting in Subject. That marker is not a label - take
        # the label it carried (always empty in 1.0.15/1.0.16) rather than the
        # marker text itself.
        label = legacy[2] if legacy else (subject or "")
        return (parsed[0], parsed[1], label)
    return parse_measure_subject(subject)


def legacy_measure_kind(content):
    """Best-effort: spot a measurement made before markers existed.

    Older measurements are only distinguishable by the text measure_distance
    and measure_area wrote into their content, and the Line/Arrow tool makes
    the same annotation types. An annotation whose content was edited in
    another reader will be missed - which is why anything identified this way
    stays visible and relabellable rather than being silently totalled.
    """
    if not content:
        return None
    if content.startswith("Distance: "):
        return "length"
    if content.startswith("Area: "):
        return "area"
    return None


def _sign(rec):
    body = json.dumps({k: v for k, v in rec.items() if k != "sig"},
                      separators=(",", ":"), sort_keys=True)
    return hmac.new(_RECORD_KEY, body.encode("utf-8"), hashlib.sha256).hexdigest()


def load_license():
    """The stored record, or {} if missing, unreadable or tampered with."""
    try:
        with open(_license_path(), encoding="utf-8") as f:
            rec = json.load(f)
        if not isinstance(rec, dict):
            return {}
        if not hmac.compare_digest(str(rec.get("sig", "")), _sign(rec)):
            return {}
        return rec
    except Exception:
        return {}


def save_license(rec):
    rec = dict(rec)
    rec.pop("sig", None)
    rec["sig"] = _sign(rec)
    try:
        with open(_license_path(), "w", encoding="utf-8") as f:
            json.dump(rec, f)
    except Exception:
        pass
    return rec


def _first_run_ts():
    """
    Epoch seconds of first launch. Mirrored in the registry (QSettings) and in
    license.json, and the EARLIER of the two wins - so clearing one of them does
    not hand out a fresh trial.
    """
    now = int(time.time())
    st = QSettings("HackitzLabs", "JustPages")
    try:
        reg = int(st.value("firstRun", 0))
    except (TypeError, ValueError):
        reg = 0
    rec = load_license()
    try:
        loc = int(rec.get("first_run", 0))
    except (TypeError, ValueError):
        loc = 0

    known = [v for v in (reg, loc) if v > 0]
    ts = min(known) if known else now

    if reg != ts:
        st.setValue("firstRun", ts)
    if loc != ts:
        rec["first_run"] = ts
        save_license(rec)
    return ts


def _days_since(ts):
    return max(0, (int(time.time()) - int(ts)) // 86400)


def license_state():
    """
    dict(status, days_left, email, key).
    status is one of: 'licensed', 'expired', 'trial', 'trial_over'.
    """
    rec = load_license()
    if rec.get("valid") and rec.get("activated"):
        left = LICENSE_TERM_DAYS - _days_since(rec["activated"])
        return {"status": "licensed" if left > 0 else "expired",
                "days_left": max(0, left),
                "email": rec.get("email", ""),
                "key": rec.get("key", "")}

    left = TRIAL_DAYS - _days_since(_first_run_ts())
    return {"status": "trial" if left > 0 else "trial_over",
            "days_left": max(0, left), "email": "", "key": ""}


def license_unlocked():
    return license_state()["status"] in ("licensed", "trial")


def verify_license_key(key):
    """
    Ask the Worker about a key. Returns (ok, error, email) and never raises;
    a network failure comes back as ok=False with a plain-language message.
    """
    key = str(key or "").strip()
    if not key:
        return False, "Enter a licence key.", ""
    if len(key) < 6 or len(key) > 128:
        return False, "That does not look like a licence key.", ""

    body = json.dumps({"product": LICENSE_PRODUCT, "license_key": key}).encode("utf-8")
    req = urllib.request.Request(
        LICENSE_VERIFY_URL, data=body, method="POST",
        headers={"Content-Type": "application/json",
                 "User-Agent": "JustPages/" + APP_VERSION})
    try:
        with urllib.request.urlopen(req, timeout=VERIFY_TIMEOUT) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        # The Worker answers errors with a JSON body. A 5xx is our problem, not
        # a bad key - never tell a paying customer their licence is invalid
        # because the proxy is down or misconfigured.
        try:
            payload = json.loads(e.read().decode("utf-8"))
        except Exception:
            payload = {}
        return False, (payload.get("error")
                       or "The licence service returned an error (%s)." % e.code), ""
    except Exception:
        return False, ("Could not reach the licence service. Check your "
                       "connection and try again."), ""

    if not isinstance(payload, dict) or not isinstance(payload.get("valid"), bool):
        return False, "Unexpected response from the licence service.", ""
    if not payload["valid"]:
        return False, (payload.get("error")
                       or "Licence key not found or inactive. Please check it "
                          "and try again."), ""
    return True, "", str(payload.get("email") or "")


class _VerifyWorker(QObject):
    """One verify call, off the GUI thread, so activation never freezes the app."""
    done = Signal(bool, str, str)

    def __init__(self, key):
        super().__init__()
        self._key = key

    def run(self):
        ok, err, email = verify_license_key(self._key)
        self.done.emit(ok, err, email)


class LicenseDialog(QDialog):
    """Unlock / licence status. The only place in JustPages that uses the network."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("JustPages Licence")
        self.setModal(True)
        self.setMinimumWidth(460)
        lay = QVBoxLayout(self)

        self.status = QLabel()
        self.status.setWordWrap(True)
        lay.addWidget(self.status)

        form = QFormLayout()
        self.key_edit = QLineEdit()
        self.key_edit.setPlaceholderText("Paste the key from your Payhip email")
        form.addRow("Licence key:", self.key_edit)
        lay.addLayout(form)

        self.msg = QLabel()
        self.msg.setWordWrap(True)
        lay.addWidget(self.msg)

        row = QHBoxLayout()
        self.buy_btn = QPushButton("Buy a licence - $4.99 for 2 years")
        self.buy_btn.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl(PAYHIP_BUY_URL)))
        self.activate_btn = QPushButton("Activate")
        self.activate_btn.setDefault(True)
        self.activate_btn.clicked.connect(self._activate)
        self.close_btn = QPushButton("Close")
        self.close_btn.clicked.connect(self.reject)
        row.addWidget(self.buy_btn)
        row.addStretch(1)
        row.addWidget(self.activate_btn)
        row.addWidget(self.close_btn)
        lay.addLayout(row)

        self._thread = None
        self._worker = None
        self._refresh()

    def _refresh(self):
        st = license_state()
        free_line = ("JustPages still reads one document at a time, free, "
                     "forever.")
        if st["status"] == "licensed":
            self.status.setText(
                "<b>Licensed</b>%s.<br>%d days remaining on this licence."
                % ((" to " + st["email"]) if st["email"] else "", st["days_left"]))
            self.key_edit.setText(st["key"])
            self.activate_btn.setText("Re-activate")
        elif st["status"] == "expired":
            self.status.setText(
                "<b>Your licence has expired.</b><br>Licences run for 2 years, which is<br>"
                "what funds keeping JustPages updated. %s Buy again to reopen "
                "multiple documents at once." % free_line)
        elif st["status"] == "trial":
            self.status.setText(
                "<b>Trial - %d of %d days left.</b><br>Everything is unlocked "
                "during the trial." % (st["days_left"], TRIAL_DAYS))
        else:
            self.status.setText(
                "<b>Trial ended.</b><br>%s A licence reopens multiple documents "
                "at once: $4.99, valid 2 years from activation." % free_line)

    def _busy(self, on):
        self.activate_btn.setEnabled(not on)
        self.close_btn.setEnabled(not on)
        self.key_edit.setEnabled(not on)

    def _activate(self):
        key = self.key_edit.text().strip()
        if not key:
            self.msg.setText("Enter a licence key.")
            return
        self._busy(True)
        self.msg.setText("Checking your licence...")

        self._thread = QThread(self)
        self._worker = _VerifyWorker(key)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.done.connect(self._finished)
        self._thread.start()

    def _finished(self, ok, err, email):
        if self._thread is not None:
            self._thread.quit()
            self._thread.wait()
            self._thread = None
            self._worker = None
        self._busy(False)
        if not ok:
            self.msg.setText(err)
            return
        rec = load_license()
        rec.update({"key": self.key_edit.text().strip(), "valid": True,
                    "activated": int(time.time()), "email": email})
        save_license(rec)
        self.msg.setText("")
        self._refresh()
        QMessageBox.information(
            self, "JustPages",
            "Thank you - your licence is active.\n\n"
            "It is valid for %d years from today, and JustPages will not "
            "contact the licence service again." % (LICENSE_TERM_DAYS // 365))


# ---- exporting to other formats (Word, pictures, text) ----
EXPORT_DPI_CHOICES = [("Screen (96 dpi)", 96), ("Standard (150 dpi)", 150),
                      ("High (300 dpi)", 300)]


def _export_copy(fdoc):
    """A throw-away, unencrypted copy of what is on screen, with annotations and
    form fields drawn into the pages, so every export shows what the user sees
    (added text, signatures, highlights), unsaved edits included."""
    tmp = fitz.open("pdf", fdoc.tobytes(encryption=fitz.PDF_ENCRYPT_NONE))
    try:
        tmp.bake()
    except Exception:
        pass            # older MuPDF: export the pages without the marks
    return tmp


def _numbered_paths(path, count):
    """report.png + 3 pages -> report_page1.png, report_page2.png, ...
    A single page keeps the name the user chose."""
    if count <= 1:
        return [path]
    stem, ext = os.path.splitext(path)
    width = len(str(count))
    return ["%s_page%0*d%s" % (stem, width, i + 1, ext) for i in range(count)]


def export_text(fdoc, indices, path):
    """Write the text of the given pages as UTF-8 (with BOM, so Notepad on every
    Windows version reads accents right). Returns the number of characters."""
    src = _export_copy(fdoc)
    try:
        parts = [src[i].get_text("text", sort=True).rstrip() for i in indices]
    finally:
        src.close()
    text = "\n\n".join(parts).strip()
    with open(path, "w", encoding="utf-8-sig", newline="\r\n") as f:
        f.write(text + ("\n" if text else ""))
    return len(text)


def export_pictures(fdoc, indices, paths, dpi=150, fmt="png", progress=None):
    """Render pages to picture files. paths lines up with indices. progress(i)
    is called before each page and may return False to stop. Returns the number
    of files written."""
    src = _export_copy(fdoc)
    done = 0
    try:
        for n, (i, out) in enumerate(zip(indices, paths)):
            if progress and progress(n) is False:
                break
            pix = src[i].get_pixmap(dpi=dpi, alpha=False)
            if fmt == "jpg":
                pix.save(out, output="jpg", jpg_quality=90)
            else:
                pix.save(out, output="png")
            done += 1
    finally:
        src.close()
    return done


def word_export_available():
    try:
        import pdf2docx  # noqa: F401
        return True
    except Exception:
        return False


def export_word(fdoc, path, progress=None):
    """Convert to a Word document with pdf2docx (MIT). Runs on the calling
    thread - MuPDF is not thread-safe, so no worker thread - and calls
    progress(done, total) between pages; returning False stops it.
    Returns True when the file was written, False when stopped."""
    import logging
    from pdf2docx import Converter
    logging.getLogger().setLevel(logging.WARNING)   # pdf2docx logs every page
    tmp = _export_copy(fdoc)
    data = tmp.tobytes()
    tmp.close()
    cv = Converter(stream=data)
    try:
        settings = cv.default_settings
        settings["multi_processing"] = False
        total = len(cv.fitz_doc)
        if progress and progress(0, total) is False:
            return False
        cv.load_pages(0, None, None)
        cv.parse_document(**settings)     # whole-document pass (sections, margins)
        for n, page in enumerate(cv.pages):
            if progress and progress(n, total) is False:
                return False
            if page.skip_parsing:
                continue
            try:
                page.parse(**settings)
            except Exception:
                pass                       # like pdf2docx: skip a page it can't read
        if progress and progress(total, total) is False:
            return False
        cv.make_docx(path, **settings)
        return True
    finally:
        cv.close()


def parse_page_range(text, page_count):
    """Parse a 1-based page spec like '1-3,5,8' into ordered 0-based indices.

    Returns [] on any parse error or if nothing valid remains.
    """
    out = []
    try:
        for part in text.split(","):
            part = part.strip()
            if not part:
                continue
            if "-" in part:
                a, b = part.split("-", 1)
                a, b = int(a), int(b)
                if a > b:
                    a, b = b, a
                for x in range(a, b + 1):
                    if 1 <= x <= page_count:
                        out.append(x - 1)
            else:
                x = int(part)
                if 1 <= x <= page_count:
                    out.append(x - 1)
    except ValueError:
        return []
    seen, res = set(), []
    for x in out:
        if x not in seen:
            seen.add(x)
            res.append(x)
    return res


class PasswordRequired(Exception):
    """Raised by PdfDocument.open when a PDF needs a password we don't have."""


# ---------------------------------------------------------------------------
# Document model
# ---------------------------------------------------------------------------
class RecoveryWriter(QRunnable):
    """Write one recovery copy to disk, off the UI thread.

    The document was already turned into bytes on the thread that owns it -
    PyMuPDF is not thread-safe, so only the bytes come here. What is left is
    the slow part: pushing tens of megabytes at a disk, which is exactly what
    should not happen while someone is drawing.

    Both files are written to `.tmp` and moved into place with os.replace,
    which is atomic on Windows. **The PDF is moved first.** A crash between the
    two moves then leaves a document without its description - recoverable,
    just unlabelled - rather than a description pointing at a file that is not
    there. Nothing half-written is ever offered back to the reader.

    Every failure is swallowed. A full disk, a folder gone read-only, a
    scanner holding a handle: none of that may take down an app the reader is
    working in, and the next tick simply tries again.
    """

    def __init__(self, rid, pdf_bytes, meta_text, done):
        super().__init__()
        self.rid = rid
        self.pdf_bytes = pdf_bytes
        self.meta_text = meta_text
        # A plain set.discard, not a Qt signal: it touches no Qt object and is
        # atomic under the GIL, which is fewer moving parts than a signal in
        # code whose whole job is writing files safely.
        self.done = done

    def run(self):
        pdf_path, json_path = recovery_paths(self.rid)
        tmp_pdf, tmp_json = pdf_path + ".tmp", json_path + ".tmp"
        try:
            with open(tmp_pdf, "wb") as f:
                f.write(self.pdf_bytes)
                f.flush()
                os.fsync(f.fileno())
            with open(tmp_json, "w", encoding="utf-8") as f:
                f.write(self.meta_text)
                f.flush()
                os.fsync(f.fileno())
            if self.rid in _recovery_abandoned:
                raise RuntimeError("dropped while this copy was being written")
            os.replace(tmp_pdf, pdf_path)        # the document first,
            os.replace(tmp_json, json_path)      # then what it is
            if self.rid in _recovery_abandoned:
                # dropped while we were landing it - take it straight back out,
                # or the next launch offers a document that is already saved
                for landed in (pdf_path, json_path):
                    try:
                        os.remove(landed)
                    except Exception:
                        pass
        except Exception:
            for leftover in (tmp_pdf, tmp_json):
                try:
                    os.remove(leftover)
                except Exception:
                    pass
        finally:
            _recovery_abandoned.discard(self.rid)
            try:
                self.done(self.rid)
            except Exception:
                pass


class RecoveryDialog(QDialog):
    """What was found, and what the reader wants done with it.

    The heading never says the app crashed. Files can be sitting there because
    the reader chose "Not now" last time, and telling someone their app crashed
    when it did not is how a reader stops trusting the message that matters.

    Nothing here deletes anything. Leaving a row unticked keeps its files
    exactly where they are, to be offered again next launch; only Discard
    removes anything, and it asks first.
    """

    DISCARD = 2          # a third outcome, beside Accepted and Rejected

    def __init__(self, entries, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Unsaved work")
        self._rows = []
        lay = QVBoxLayout(self)

        head = QLabel("JustPages found unsaved work from an earlier session.")
        f = head.font()
        f.setBold(True)
        head.setFont(f)
        head.setWordWrap(True)
        lay.addWidget(head)
        sub = QLabel("Tick what you want back. Nothing is deleted unless you "
                     "choose Discard.")
        sub.setWordWrap(True)
        lay.addWidget(sub)

        inner = QWidget()
        rows = QVBoxLayout(inner)
        rows.setContentsMargins(0, 4, 0, 0)
        now = time.time()
        for entry in entries:
            meta = entry.get("meta") or {}
            cb = QCheckBox(self._headline(meta, now))
            cb.setChecked(True)
            cb.toggled.connect(self._sync_open)
            rows.addWidget(cb)
            detail = QLabel(self._detail(meta))
            detail.setWordWrap(True)
            detail.setIndent(22)
            rows.addWidget(detail)
            self._rows.append((cb, entry))
        rows.addStretch(1)
        area = QScrollArea()
        area.setWidget(inner)
        area.setWidgetResizable(True)
        area.setMinimumHeight(min(340, 64 * max(1, len(entries)) + 24))
        lay.addWidget(area, 1)

        # Said plainly rather than discovered later: the pages, the markup and
        # the measurements come back, but the undo stack does not.
        lay.addWidget(QLabel("Undo history is not recovered."))

        bb = QDialogButtonBox()
        self._open_btn = bb.addButton("Open selected", QDialogButtonBox.AcceptRole)
        bb.addButton("Not now", QDialogButtonBox.RejectRole)
        discard = bb.addButton("Discard…", QDialogButtonBox.DestructiveRole)
        self._discard_btn = discard
        self._open_btn.setDefault(True)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        discard.clicked.connect(lambda: self.done(self.DISCARD))
        lay.addWidget(bb)
        self.resize(560, self.sizeHint().height())

    @staticmethod
    def _headline(meta, now):
        """One row's first line: what it is, how big it is, and how old.

        Pages, not measurements: the page count is recorded with every copy
        and is always right, while the measurement count is only ever filled
        in by a caller that already had it. A figure that is sometimes stale
        is worse than no figure at all in the one dialog that has to be
        trusted.
        """
        bits = [str(meta.get("title") or "Recovered drawing")]
        pages = meta.get("pages")
        if isinstance(pages, int) and pages > 0:
            bits.append("%d page%s" % (pages, "" if pages == 1 else "s"))
        n = meta.get("measures")
        if isinstance(n, int) and n > 0:
            bits.append("%d measurement%s" % (n, "" if n == 1 else "s"))
        bits.append(describe_recovery_age(meta.get("when"), now))
        return "  —  ".join(bits)

    @staticmethod
    def _detail(meta):
        """Where it came from - or that there is nowhere else it exists."""
        if not meta:
            return "where this came from could not be read"
        if meta.get("path"):
            return "unsaved changes to %s" % os.path.normpath(meta["path"])
        return "never saved — this copy is the only one"

    def _sync_open(self):
        """Both buttons act on what is ticked, so neither offers to act on
        nothing - a click that visibly does nothing reads as a broken dialog."""
        any_ticked = bool(self.chosen())
        self._open_btn.setEnabled(any_ticked)
        self._discard_btn.setEnabled(any_ticked)

    def chosen(self):
        return [entry for cb, entry in self._rows if cb.isChecked()]


class PdfDocument:
    """Thin wrapper around fitz.Document tracking path and dirty state."""

    MAX_UNDO = 15

    def __init__(self):
        self.doc = None
        self.path = None
        self.encrypted = False      # was a password needed to open it?
        self.recovery_id = None     # set the first time a copy is written
        self.recovery_written = 0.0
        self.recovery_off = False   # set when the reader turns recovery off
        self.recovered_from = None  # the file a recovered copy came from
        self.recovered_title = None  # its name, when it has no path of its own
        self.original_path = None   # the file this was opened from (for safety)
        self.source_path = None    # original file when opened from a non-PDF
        self.converted = False
        self.dirty = False
        self._undo = []        # PDF-byte snapshots of pre-mutation states
        self._redo = []        # states undone, available to redo
        self.scale = None      # real-world units per PDF point (None = uncalibrated)
        self.unit = "in"       # measurement unit label
        self.pin_counter = 0   # numbered issue pins, restored from the document
        self._takeoff_meta = empty_takeoff_meta()
        self.meta_writable = True   # False when the catalog cannot be written
        self.label_scale = 1.0      # user multiplier for measurement label size
        self.measure_color = None   # None = each measurement's own default colour
        self.measure_ends = "none"  # line ends for a distance measurement
        self.measure_weight = "normal"   # line width, which also sizes the ends
        self.measure_end_size = "normal" # head length, for drawn (open V) heads
        self.show_measure_names = True   # print the human name above the number

    def open(self, path, password=None):
        ext = os.path.splitext(path)[1].lower()
        if ext == ".pdf":
            self.doc = fitz.open(path)
            if self.doc.needs_pass:
                # Record it HERE: after authenticate() succeeds, needs_pass
                # reads False and the fact is gone. Recovery depends on it.
                self.encrypted = True
                if not password or not self.doc.authenticate(password):
                    raise PasswordRequired()
            self._password = password   # to re-open after a full save
            self.path = path
            self.original_path = os.path.abspath(path)
            self.source_path = None
            self.converted = False
            self.dirty = False
            self._load_takeoff_meta()
        else:
            self.doc = fitz.open(stream=self._convert_to_pdf(path, ext),
                                 filetype="pdf")
            self.path = None            # force Save As — it's a new PDF
            self.original_path = None
            self.source_path = path
            self.converted = True
            self.dirty = True
            self._takeoff_meta = empty_takeoff_meta()
            self.meta_writable = True
            self.pin_counter = 0
        self._undo = []
        self._redo = []

    def open_recovered(self, pdf_path, origin, title=None):
        """Open a recovery copy WITHOUT holding its file open.

        Read into memory and opened from the bytes, not from the path. On
        Windows MuPDF keeps a handle on a file it opened, and Windows refuses
        to replace or delete a file that is still open - which would silently
        stop this document's own copy being refreshed while it is edited, and
        stop it being cleared once the work is finally saved, so the next
        launch would offer back work that is already in the reader's file.

        It opens DIRTY and with no path: those changes are in no file the
        reader can see, and the title marker, the close prompt and the first
        save all depend on that being told truthfully.
        """
        with open(pdf_path, "rb") as f:
            data = f.read()
        self.doc = fitz.open(stream=data, filetype="pdf")
        self._password = None
        self.path = None
        self.original_path = None
        self.source_path = None
        self.converted = False
        self.recovered_from = origin
        # Carried so a second crash can still say what this is: path and
        # source_path are both None here, and without this the next copy would
        # be offered back as an unnamed "Untitled".
        self.recovered_title = title
        self.dirty = True
        self._load_takeoff_meta()
        self._undo = []
        self._redo = []

    @staticmethod
    def _convert_to_pdf(path, ext):
        """Return PDF bytes for a non-PDF input (image, ebook/xps, or text)."""
        if ext in TEXT_EXTS:
            return PdfDocument._text_to_pdf(path)
        src = fitz.open(path)
        try:
            if src.is_pdf:
                return src.tobytes()
            return src.convert_to_pdf()
        finally:
            src.close()

    @staticmethod
    def _text_to_pdf(path, fontsize=11, margin=54):
        """Render a plain-text file into a paginated PDF (word-wrapped)."""
        with open(path, encoding="utf-8", errors="replace") as f:
            raw = f.read()
        W, H = fitz.paper_size("letter")
        font = fitz.Font("helv")
        max_w = W - 2 * margin
        line_h = fontsize * 1.35
        wrapped = []
        for line in raw.replace("\t", "    ").split("\n"):
            if line == "":
                wrapped.append("")
                continue
            cur = ""
            for word in line.split(" "):
                trial = word if not cur else cur + " " + word
                if font.text_length(trial, fontsize) <= max_w:
                    cur = trial
                    continue
                if cur:
                    wrapped.append(cur)
                    cur = ""
                while font.text_length(word, fontsize) > max_w and len(word) > 1:
                    cut = len(word)
                    while cut > 1 and font.text_length(word[:cut], fontsize) > max_w:
                        cut -= 1
                    wrapped.append(word[:cut])
                    word = word[cut:]
                cur = word
            wrapped.append(cur)
        per_page = max(1, int((H - 2 * margin) // line_h))
        doc = fitz.open()
        for i in range(0, max(len(wrapped), 1), per_page):
            page = doc.new_page(width=W, height=H)
            y = margin + fontsize
            for ln in wrapped[i:i + per_page]:
                if ln:
                    page.insert_text((margin, y), ln,
                                     fontsize=fontsize, fontname="helv")
                y += line_h
        return doc.tobytes()

    def _snapshot(self):
        """Record current bytes for undo; a fresh mutation clears the redo stack."""
        self._undo.append(self.doc.tobytes())
        if len(self._undo) > self.MAX_UNDO:
            self._undo.pop(0)
        self._redo = []

    def can_undo(self):
        return bool(self._undo)

    def can_redo(self):
        return bool(self._redo)

    def undo(self):
        """Restore the most recent pre-mutation snapshot. Returns True if it did."""
        if not self._undo:
            return False
        self._redo.append(self.doc.tobytes())
        self.doc = fitz.open(stream=self._undo.pop(), filetype="pdf")
        self.dirty = True
        return True

    def redo(self):
        """Re-apply the most recently undone state. Returns True if it did."""
        if not self._redo:
            return False
        self._undo.append(self.doc.tobytes())
        self.doc = fitz.open(stream=self._redo.pop(), filetype="pdf")
        self.dirty = True
        return True

    @property
    def page_count(self):
        return self.doc.page_count if self.doc else 0

    def render_page(self, index, zoom=1.0):
        """Return a QPixmap of page `index` at the given zoom."""
        page = self.doc[index]
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat, alpha=False)
        img = QImage(pix.samples, pix.width, pix.height,
                     pix.stride, QImage.Format_RGB888)
        # copy() so the buffer isn't freed under Qt
        return QPixmap.fromImage(img.copy())

    def render_page_qimage(self, index, dpi=300):
        """Return a QImage of page `index` rasterised at `dpi`, for printing.

        Renders with annotations (PyMuPDF draws them by default) so the print
        matches what is shown on screen."""
        page = self.doc[index]
        pix = page.get_pixmap(dpi=dpi, alpha=False)
        img = QImage(pix.samples, pix.width, pix.height,
                     pix.stride, QImage.Format_RGB888)
        return img.copy()

    def page_words(self, page_index):
        """Words on a page as (fitz.Rect, text, block, line, word_no), reading order."""
        page = self.doc[page_index]
        out = [(fitz.Rect(w[:4]), w[4], w[5], w[6], w[7])
               for w in page.get_text("words")]
        out.sort(key=lambda t: (t[2], t[3], t[4]))
        return out

    def page_size(self, index):
        r = self.doc[index].rect
        return r.width, r.height

    def search(self, text):
        """Return list of (page_index, fitz.Rect) for every hit."""
        hits = []
        if not text:
            return hits
        for i in range(self.page_count):
            for r in self.doc[i].search_for(text):
                hits.append((i, r))
        return hits

    def highlight_rect(self, index, rect_pdf, kind="highlight"):
        """Mark every word intersecting rect_pdf (PDF coords) on a page."""
        page = self.doc[index]
        quads = []
        for w in page.get_text("words"):
            wr = fitz.Rect(w[:4])
            if wr.intersects(rect_pdf):
                quads.append(wr)
        if quads:
            self.markup_runs(kind, {index: quads})
        return len(quads)

    MARKUP_COLORS = {"highlight": None,                  # MuPDF's own yellow
                     "underline": (0.0, 0.45, 0.85),
                     "strikeout": (0.85, 0.1, 0.1)}

    def markup_runs(self, kind, by_page):
        """Highlight, underline or strike through text. `by_page` maps a page
        index to a list of rectangles (one per line of text). One undo step,
        one annotation per page. Returns how many annotations were added."""
        adder = {"highlight": "add_highlight_annot", "underline": "add_underline_annot",
                 "strikeout": "add_strikeout_annot"}[kind]
        colour = self.MARKUP_COLORS.get(kind)
        self._snapshot()
        n = 0
        for p, rects in sorted(by_page.items()):
            if not rects:
                continue
            # keep the Page in a local: an annotation made from a Page that has
            # already been garbage-collected can't be changed afterwards
            page = self.doc[p]
            a = getattr(page, adder)([fitz.Rect(r) for r in rects])
            if colour:
                a.set_colors(stroke=colour)
                a.update()
            n += 1
        self.dirty = True
        return n

    def add_line(self, page_index, p1, p2, color=(1, 0, 0), width=1.5, arrow=False):
        """A straight line, or an arrow pointing at p2. Movable like any object."""
        self._snapshot()
        page = self.doc[page_index]
        a = page.add_line_annot(fitz.Point(p1), fitz.Point(p2))
        # the fill colours a closed arrowhead; keep it the same as the line
        a.set_colors(stroke=color, fill=color)
        a.set_border(width=width)
        if arrow:
            a.set_line_ends(fitz.PDF_ANNOT_LE_NONE, fitz.PDF_ANNOT_LE_CLOSED_ARROW)
        a.set_info(content="Arrow" if arrow else "Line")
        a.update()
        self.dirty = True
        return a.xref

    # ---- page geometry ----
    # Coordinates passed in and out of PdfDocument are *page* coordinates: the
    # unrotated page, which is what annotations, text extraction and insertion
    # all use. On a page turned with Rotate those differ from what is on screen,
    # so anything shaped by what the user sees (a picture's width, a text box
    # growing to the right, a tick mark) is laid out on screen first and then
    # turned back with the page's derotation matrix.
    def unrot_bounds(self, page_index):
        """The whole page, in page (unrotated) coordinates."""
        p = self.doc[page_index]
        return fitz.Rect(p.rect * p.derotation_matrix)

    @staticmethod
    def _to_page(page, vis):
        """A visible-orientation point or rect -> page coordinates."""
        if isinstance(vis, fitz.Rect):
            return fitz.Rect(vis * page.derotation_matrix).normalize()
        return fitz.Point(vis) * page.derotation_matrix

    @staticmethod
    def _to_vis(page, pt):
        if isinstance(pt, fitz.Rect):
            return fitz.Rect(pt * page.rotation_matrix).normalize()
        return fitz.Point(pt) * page.rotation_matrix

    def add_mark(self, page_index, center, kind="check", size=14.0,
                 color=(0, 0, 0), width=2.0):
        """A tick or a cross drawn as a pen stroke, so it can be moved, resized
        and recoloured like any other object."""
        page = self.doc[page_index]
        c = self._to_vis(page, fitz.Point(center))
        cx, cy = c.x, c.y
        sz = size
        if kind == "check":
            strokes = [[(cx - 0.45 * sz, cy), (cx - 0.1 * sz, cy + 0.35 * sz),
                        (cx + 0.5 * sz, cy - 0.4 * sz)]]
        else:
            strokes = [[(cx - 0.4 * sz, cy - 0.4 * sz), (cx + 0.4 * sz, cy + 0.4 * sz)],
                       [(cx - 0.4 * sz, cy + 0.4 * sz), (cx + 0.4 * sz, cy - 0.4 * sz)]]
        # drawn upright on screen, then stored in page coordinates
        strokes = [[tuple(self._to_page(page, fitz.Point(p))) for p in s] for s in strokes]
        self._snapshot()
        a = page.add_ink_annot(strokes)
        a.set_colors(stroke=color)
        a.set_border(width=width)
        a.set_info(content="Checkmark" if kind == "check" else "Cross")
        a.update()
        self.dirty = True
        return a.xref

    # ---- links ----
    # get_links() reports a link's box as the page is SHOWN; insert_link() takes
    # it in page coordinates. Everything here hands out page coordinates, like
    # the rest of PdfDocument.
    def page_links(self, page_index):
        p = self.doc[page_index]
        out = []
        for l in p.get_links():
            d = dict(l)
            d["rect"] = self._to_page(p, fitz.Rect(l["from"]))
            out.append(d)
        return out

    def link_at(self, page_index, point):
        pt = fitz.Point(point)
        hit = None
        for l in self.page_links(page_index):
            if (l["rect"] + (-1, -1, 1, 1)).contains(pt):
                hit = l
        return hit

    def _reload_from_memory(self):
        """MuPDF only lists a new or changed link after the file is re-read."""
        data = self.doc.tobytes()
        self.doc = fitz.open(stream=data, filetype="pdf")
        pw = getattr(self, "_password", None)
        if self.doc.needs_pass and pw:
            self.doc.authenticate(pw)

    @staticmethod
    def _link_dict(kind, target):
        if kind == "page":
            return {"kind": fitz.LINK_GOTO, "page": int(target), "to": fitz.Point(0, 0)}
        return {"kind": fitz.LINK_URI, "uri": target}

    def add_link(self, page_index, rect, kind, target):
        self._snapshot()
        d = self._link_dict(kind, target)
        d["from"] = fitz.Rect(rect)
        self.doc[page_index].insert_link(d)
        self._reload_from_memory()
        self.dirty = True

    def _find_link(self, page, xref):
        for l in page.get_links():
            if l.get("xref") == xref:
                return l
        return None

    def update_link(self, page_index, xref, kind, target):
        p = self.doc[page_index]
        old = self._find_link(p, xref)
        if old is None:
            return False
        self._snapshot()
        # replace rather than edit in place: kind can change (web <-> page)
        rect = fitz.Rect(old["from"]) * p.derotation_matrix
        p.delete_link(old)
        d = self._link_dict(kind, target)
        d["from"] = fitz.Rect(rect).normalize()
        p.insert_link(d)
        self._reload_from_memory()
        self.dirty = True
        return True

    def delete_link(self, page_index, xref):
        p = self.doc[page_index]
        old = self._find_link(p, xref)
        if old is None:
            return False
        self._snapshot()
        p.delete_link(old)
        self._reload_from_memory()
        self.dirty = True
        return True

    # ---- bookmarks (the document outline) ----
    def bookmarks(self):
        """[[level, title, page (1-based, -1 = none), dest-or-None], ...]"""
        try:
            toc = self.doc.get_toc(simple=False)
        except Exception:
            return []
        out = []
        for e in toc:
            dest = e[3] if len(e) > 3 and isinstance(e[3], dict) else None
            out.append([e[0], e[1], e[2], dest])
        return out

    def set_bookmarks(self, toc):
        clean = []
        for lvl, title, page, dest in toc:
            if dest and page >= 1:
                d = {k: v for k, v in dest.items() if k in ("kind", "to", "zoom", "collapse")}
                d["page"] = page - 1
                clean.append([lvl, title, page, d])
            else:
                clean.append([lvl, title, page])
        self._snapshot()
        self.doc.set_toc(clean)
        self.dirty = True

    # ---- picture crop ----
    def crop_image_object(self, page_index, xref, fracs):
        """Keep the part of a movable picture inside fracs=(x0, y0, x1, y1), given as
        fractions of the picture as the reader sees it. The kept part stays where it
        was on the page. Returns the new xref."""
        page, a = self._annot(page_index, xref)
        if a is None:
            return xref
        data = self._stamp_image_png(xref)
        img = QImage.fromData(data) if data else QImage()
        if img.isNull():
            return xref
        rot = page.rotation
        vis_img = img.transformed(QTransform().rotate(rot)) if rot else img
        fx0, fy0, fx1, fy1 = [min(1.0, max(0.0, f)) for f in fracs]
        if fx1 - fx0 < 0.01 or fy1 - fy0 < 0.01:
            return xref
        W, H = vis_img.width(), vis_img.height()
        part = vis_img.copy(QRect(int(fx0 * W), int(fy0 * H),
                                  max(1, int((fx1 - fx0) * W)), max(1, int((fy1 - fy0) * H))))
        store = part.transformed(QTransform().rotate(-rot)) if rot else part
        vb = self._to_vis(page, fitz.Rect(a.rect))
        nb = fitz.Rect(vb.x0 + fx0 * vb.width, vb.y0 + fy0 * vb.height,
                       vb.x0 + fx1 * vb.width, vb.y0 + fy1 * vb.height)
        op = a.opacity
        content = (a.info or {}).get("content", "") or "Picture"
        self._snapshot()
        page.delete_annot(a)
        n = page.add_stamp_annot(self._to_page(page, nb), stamp=_qimage_png_bytes(store))
        n.set_info(content=content)
        if op is not None and 0 <= op < 1:
            n.set_opacity(op)
        n.update()
        self.dirty = True
        return n.xref

    # ---- page tools: crop, headers/footers/Bates, watermark ----
    def crop_pages(self, indices, ref_index, vis_rect):
        """Crop pages to what is inside `vis_rect` (as seen on page `ref_index`).
        Other pages get the same margins, so pages of different sizes crop alike.
        Cropping hides the edges; the content is still in the file. Returns the
        number of pages cropped."""
        ref = self.doc[ref_index].rect
        v = fitz.Rect(vis_rect) & ref
        m = (v.x0 - ref.x0, v.y0 - ref.y0, ref.x1 - v.x1, ref.y1 - v.y1)
        self._snapshot()
        done = 0
        for i in indices:
            p = self.doc[i]
            r = p.rect
            tgt = fitz.Rect(r.x0 + m[0], r.y0 + m[1], r.x1 - m[2], r.y1 - m[3])
            if tgt.width < 36 or tgt.height < 36:
                continue                    # would leave less than half an inch
            un = fitz.Rect(tgt * p.derotation_matrix).normalize()
            cb = p.cropbox
            box = fitz.Rect(un.x0 + cb.x0, un.y0 + cb.y0, un.x1 + cb.x0, un.y1 + cb.y0)
            p.set_cropbox(box & p.mediabox)
            done += 1
        if not done:
            self._undo.pop()
            return 0
        self.dirty = True
        return done

    def remove_crop(self, indices):
        changed = [i for i in indices if self.doc[i].cropbox != self.doc[i].mediabox]
        if not changed:
            return 0
        self._snapshot()
        for i in changed:
            p = self.doc[i]
            p.set_cropbox(p.mediabox)
        self.dirty = True
        return len(changed)

    @staticmethod
    def fill_tokens(text, vals):
        for k, v in vals.items():
            text = text.replace("{%s}" % k, str(v))
        return text

    def add_headers_footers(self, indices, slots, fontname="helv", fontsize=10.0,
                            color=(0, 0, 0), margin=36.0, first_number=1,
                            bates=("", 1, 6), filename="", date=""):
        """Write header/footer text onto pages. `slots` maps hl, hc, hr, fl, fc, fr
        (header/footer x left/centre/right) to text with {page}, {pages}, {date},
        {file} and {bates}. Written into the page itself - Undo takes it back."""
        prefix, bstart, bdigits = bates
        total = first_number - 1 + len(indices)
        self._snapshot()
        for k, i in enumerate(indices):
            vals = {"page": first_number + k, "pages": total, "date": date,
                    "file": filename,
                    "bates": "%s%s" % (prefix, str(bstart + k).zfill(max(1, bdigits)))}
            p = self.doc[i]
            r = p.rect
            for slot, raw in slots.items():
                if not raw or not raw.strip():
                    continue
                t = self.fill_tokens(raw, vals)
                w = fitz.get_text_length(t, fontname=fontname, fontsize=fontsize)
                x = {"l": r.x0 + margin, "c": r.x0 + (r.width - w) / 2,
                     "r": r.x1 - margin - w}[slot[1]]
                y = (r.y0 + margin + fontsize * 0.8) if slot[0] == "h" else (r.y1 - margin)
                p.insert_text(fitz.Point(x, y) * p.derotation_matrix, t,
                              fontname=fontname, fontsize=fontsize, color=color,
                              rotate=p.rotation)
        self.dirty = True
        return len(indices)

    def add_watermark(self, indices, text, fontname="hebo", fontsize=None,
                      color=(0.5, 0.5, 0.5), opacity=0.25, diagonal=True,
                      behind=False):
        """Text across the middle of each page. fontsize=None fits it to the page."""
        self._snapshot()
        for i in indices:
            p = self.doc[i]
            r = p.rect
            c = fitz.Point(r.x0 + r.width / 2, r.y0 + r.height / 2)
            unit = fitz.get_text_length(text, fontname=fontname, fontsize=1) or 1
            if fontsize:
                fs = fontsize
            else:
                span = math.hypot(r.width, r.height) if diagonal else r.width
                fs = min(0.72 * span / unit, 400)
            w = unit * fs
            start = fitz.Point(c.x - w / 2, c.y + fs * 0.35)
            D = p.derotation_matrix
            kw = {}
            if diagonal:
                # rises from bottom-left to top-right as the reader sees it
                angle = math.degrees(math.atan2(r.height, r.width))
                kw["morph"] = (c * D, fitz.Matrix(angle))
            p.insert_text(start * D, text, fontname=fontname, fontsize=fs, color=color,
                          fill_opacity=opacity, rotate=p.rotation, overlay=not behind,
                          **kw)
        self.dirty = True
        return len(indices)

    def insert_blank_page(self, after_index):
        """A blank page after `after_index`, the same size as that page as it is
        shown. Returns the new page's index."""
        ref = self.doc[after_index].rect if self.page_count else fitz.paper_rect("letter")
        self._snapshot()
        self.doc.new_page(pno=after_index + 1, width=ref.width, height=ref.height)
        self.dirty = True
        return after_index + 1

    def rotate_page(self, index, degrees=90):
        self._snapshot()
        page = self.doc[index]
        page.set_rotation((page.rotation + degrees) % 360)
        self.dirty = True

    def delete_page(self, index):
        if self.page_count <= 1:
            raise ValueError("Cannot delete the only page.")
        self._snapshot()
        self.doc.delete_page(index)
        self.dirty = True

    def move_page(self, index, delta):
        """Move page up (delta=-1) or down (delta=+1). Returns new index."""
        target = index + delta
        if target < 0 or target >= self.page_count:
            return index
        self._snapshot()
        if delta < 0:
            to = target
        else:
            # insert after `target`; PyMuPDF uses -1 to mean "at the end"
            to = target + 1
            if to >= self.page_count:
                to = -1
        self.doc.move_page(index, to)
        self.dirty = True
        return target

    def insert_pdf_file(self, path, at_index):
        """Insert every page of another PDF at `at_index`. Returns pages added."""
        self._snapshot()
        src = fitz.open(path)
        n = src.page_count
        start = at_index if at_index < self.page_count else -1
        self.doc.insert_pdf(src, start_at=start)
        src.close()
        self.dirty = True
        return n

    def extract_to_doc(self, indices):
        """Return a NEW fitz.Document containing the given 0-based page indices."""
        new = fitz.open()
        for i in indices:
            new.insert_pdf(self.doc, from_page=i, to_page=i)
        return new

    def split_to_dir(self, outdir, basename):
        """Write one single-page PDF per page. Returns file count."""
        count = 0
        for i in range(self.page_count):
            new = fitz.open()
            new.insert_pdf(self.doc, from_page=i, to_page=i)
            new.save(os.path.join(outdir, f"{basename}_p{i + 1}.pdf"))
            new.close()
            count += 1
        return count

    # ---- annotations (M3) ----
    def add_ink(self, index, strokes, color=(1, 0, 0), width=1.5):
        """strokes: list of strokes, each a list of (x, y) PDF points."""
        self._snapshot()
        annot = self.doc[index].add_ink_annot(strokes)
        annot.set_colors(stroke=color)
        annot.set_border(width=width)
        annot.update()
        self.dirty = True

    def add_shape(self, index, rect, kind="rect", color=(1, 0, 0), width=1.5):
        self._snapshot()
        page = self.doc[index]
        r = fitz.Rect(rect)
        annot = page.add_circle_annot(r) if kind == "oval" else page.add_rect_annot(r)
        annot.set_colors(stroke=color)
        annot.set_border(width=width)
        annot.update()
        self.dirty = True

    def add_note(self, index, point, text, color=(1, 0.9, 0.2)):
        self._snapshot()
        annot = self.doc[index].add_text_annot(fitz.Point(point), text)
        annot.set_colors(stroke=color)
        annot.update()
        self.dirty = True

    def delete_annot_at(self, index, point):
        """Delete the top-most annotation whose rect contains `point`. True if any."""
        page = self.doc[index]
        p = fitz.Point(point)
        target = None
        for a in page.annots():
            if a.rect.contains(p):
                target = a          # later annots draw on top; keep the last match
        if target is None:
            return False
        self._snapshot()
        page.delete_annot(target)
        self.dirty = True
        return True

    # ---- movable objects (pictures, text boxes, signatures, shapes, notes) ----
    # Everything JustPages places is an annotation, so it can be selected, moved,
    # resized, restyled or deleted later. Final Copy bakes them all into the page.
    _NO_SELECT = {fitz.PDF_ANNOT_POPUP, fitz.PDF_ANNOT_LINK, fitz.PDF_ANNOT_WIDGET}
    _MARKUP = {fitz.PDF_ANNOT_HIGHLIGHT, fitz.PDF_ANNOT_UNDERLINE,
               fitz.PDF_ANNOT_STRIKE_OUT, fitz.PDF_ANNOT_SQUIGGLY}
    # set_rect() is refused for these ("no Rect property"); they are moved by
    # rebuilding them from transformed vertices instead
    _VERTEX = {fitz.PDF_ANNOT_INK, fitz.PDF_ANNOT_LINE,
               fitz.PDF_ANNOT_POLYGON, fitz.PDF_ANNOT_POLY_LINE}
    _LABELS = {
        fitz.PDF_ANNOT_FREE_TEXT: "Text box", fitz.PDF_ANNOT_SQUARE: "Rectangle",
        fitz.PDF_ANNOT_CIRCLE: "Oval", fitz.PDF_ANNOT_INK: "Pen drawing",
        fitz.PDF_ANNOT_LINE: "Line", fitz.PDF_ANNOT_POLYGON: "Area",
        fitz.PDF_ANNOT_POLY_LINE: "Lines", fitz.PDF_ANNOT_TEXT: "Note",
        fitz.PDF_ANNOT_STAMP: "Stamp", fitz.PDF_ANNOT_HIGHLIGHT: "Highlight",
        fitz.PDF_ANNOT_UNDERLINE: "Underline", fitz.PDF_ANNOT_STRIKE_OUT: "Strikethrough",
        fitz.PDF_ANNOT_SQUIGGLY: "Squiggle",
    }

    def _annot(self, page_index, xref):
        page = self.doc[page_index]
        for a in page.annots():
            if a.xref == xref:
                return page, a
        return page, None

    def object_at(self, page_index, point):
        """xref of the top-most selectable annotation under `point`, or None."""
        page = self.doc[page_index]
        p = fitz.Point(point)
        hit = None
        for a in page.annots():
            if a.type[0] in self._NO_SELECT:
                continue
            r = fitz.Rect(a.rect)
            if a.type[0] in self._VERTEX:
                r = r + (-4, -4, 4, 4)
            if r.contains(p):
                hit = a.xref        # later annotations draw on top; keep the last
        return hit

    def _parse_da(self, xref):
        """Font, size and text colour of a text box, from its /DA string."""
        out = {"fontname": "helv", "fontsize": 12.0, "text_color": (0.0, 0.0, 0.0)}
        da = self.doc.xref_get_key(xref, "DA")[1] or ""
        toks = da.replace("/", " /").split()
        for i, tk in enumerate(toks):
            try:
                if tk == "Tf" and i >= 2:
                    out["fontsize"] = float(toks[i - 1])
                    fn = toks[i - 2].lstrip("/").lower()
                    out["fontname"] = ("tiro" if fn.startswith("ti") else
                                       "cour" if fn.startswith("co") else "helv")
                elif tk == "rg" and i >= 3:
                    out["text_color"] = tuple(float(v) for v in toks[i - 3:i])
                elif tk == "g" and i >= 1:
                    g = float(toks[i - 1])
                    out["text_color"] = (g, g, g)
            except ValueError:
                pass
        return out

    def object_info(self, page_index, xref):
        """What the Select tool and the Properties panel need about one object."""
        if xref is None or not (0 <= page_index < self.page_count):
            return None
        page, a = self._annot(page_index, xref)
        if a is None:
            return None
        t = a.type[0]
        is_image = (t == fitz.PDF_ANNOT_STAMP and
                    self.doc.xref_get_key(xref, "Name")[1] == "/ImageStamp")
        content = (a.info or {}).get("content", "") or ""
        ends = tuple(a.line_ends or ()) if t == fitz.PDF_ANNOT_LINE else ()
        if is_image:
            label = "Signature" if content == "Signature" else "Picture"
        elif content in ("Checkmark", "Cross"):
            label = content
        elif t == fitz.PDF_ANNOT_LINE and any(ends):
            label = "Arrow"
        else:
            label = self._LABELS.get(t, a.type[1])
        op = a.opacity
        info = {
            "xref": xref, "page": page_index, "type": t, "label": label,
            "rect": fitz.Rect(a.rect), "is_image": is_image,
            "movable": t not in self._MARKUP,
            "resizable": t not in self._MARKUP and t != fitz.PDF_ANNOT_TEXT,
            "keep_aspect": is_image,
            "colors": a.colors or {}, "opacity": op if op is not None and op >= 0 else 1.0,
            "border": (a.border or {}).get("width", 0) or 0,
            "content": content, "line_ends": ends,
        }
        if t == fitz.PDF_ANNOT_FREE_TEXT:
            info.update(self._parse_da(xref))
        return info

    def fit_text_rect_on(self, page_index, rect, text, fontname, fontsize,
                         keep_width=False):
        """fit_text_rect for a box given in page coordinates: grown on screen
        (to the right and down as the reader sees it), returned in page ones."""
        page = self.doc[page_index]
        vis = self._to_vis(page, fitz.Rect(rect))
        return self._to_page(page, self.fit_text_rect(vis, text, fontname, fontsize,
                                                      keep_width))

    @staticmethod
    def fit_text_rect(rect, text, fontname, fontsize, keep_width=False):
        """A text-box rectangle anchored at rect's top-left that fits `text`
        without wrapping. Generous on purpose: a box that is too small clips."""
        lines = text.split("\n") or [""]
        w = max(fitz.get_text_length(ln, fontname=fontname, fontsize=fontsize)
                for ln in lines) + fontsize * 0.8 + 6
        h = len(lines) * fontsize * 1.25 + fontsize * 0.4 + 4
        r = fitz.Rect(rect)
        if keep_width:
            w = max(w, r.width)
        return fitz.Rect(r.x0, r.y0, r.x0 + w, r.y0 + h)

    @staticmethod
    def _copy_style(n, colors, width, opacity, info, line_ends=None):
        try:
            kw = {}
            if colors.get("stroke"):
                kw["stroke"] = colors["stroke"]
            if colors.get("fill"):
                kw["fill"] = colors["fill"]
            if kw:
                n.set_colors(**kw)
            if width is not None:
                n.set_border(width=width)
            if opacity is not None and 0 <= opacity < 1:
                n.set_opacity(opacity)
            if line_ends:
                n.set_line_ends(*line_ends)
            if info:
                n.set_info(info)
        except Exception:
            pass
        n.update()

    def _rebuild_vertex_annot(self, page, a, new):
        """Move/resize a pen drawing, line, area or polyline by rebuilding it.
        Returns the new xref (a rebuilt annotation gets a new one)."""
        t = a.type[0]
        old = fitz.Rect(a.rect)
        verts = a.vertices or []
        strokes = [list(s) for s in verts] if t == fitz.PDF_ANNOT_INK else [list(verts)]
        pts = [p for s in strokes for p in s]
        if not pts:
            return a.xref
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        vb = fitz.Rect(min(xs), min(ys), max(xs), max(ys))
        # the annotation rect is the vertex box plus a margin for the line width
        padx = max((old.width - vb.width) / 2, 0)
        pady = max((old.height - vb.height) / 2, 0)
        tgt = fitz.Rect(new.x0 + padx, new.y0 + pady, new.x1 - padx, new.y1 - pady)

        def tf(p):
            # a straight horizontal/vertical line has no extent on one axis: move it only
            x = (tgt.x0 + (p[0] - vb.x0) * tgt.width / vb.width) if vb.width > 0.5 \
                else p[0] + (new.x0 - old.x0)
            y = (tgt.y0 + (p[1] - vb.y0) * tgt.height / vb.height) if vb.height > 0.5 \
                else p[1] + (new.y0 - old.y0)
            return (x, y)

        ns = [[tf(p) for p in s] for s in strokes]
        colors = a.colors or {}
        width = (a.border or {}).get("width")
        op = a.opacity
        info = a.info
        ends = a.line_ends if t in (fitz.PDF_ANNOT_LINE, fitz.PDF_ANNOT_POLY_LINE) else None
        # Read the marker BEFORE the delete. _copy_style carries Subject over,
        # but the private key belongs to the object we are about to destroy,
        # and without it a dragged measurement orphans its own label.
        mark = parse_measure_key(self._measure_raw(a))
        page.delete_annot(a)
        if t == fitz.PDF_ANNOT_INK:
            n = page.add_ink_annot(ns)
        elif t == fitz.PDF_ANNOT_LINE:
            n = page.add_line_annot(ns[0][0], ns[0][-1])
        elif t == fitz.PDF_ANNOT_POLYGON:
            n = page.add_polygon_annot(ns[0])
        else:
            n = page.add_polyline_annot(ns[0])
        self._copy_style(n, colors, width, op, info, ends)
        if mark:
            self._mark_measure(n, mark[0], mark[1])
        return n.xref

    def move_resize_object(self, page_index, xref, new_rect, snapshot=True):
        """Move/resize an annotation to `new_rect` (PDF points). Returns its xref,
        which changes for the rebuilt kinds (pen, line, area, polyline)."""
        page, a = self._annot(page_index, xref)
        if a is None:
            return None
        new = fitz.Rect(new_rect).normalize()
        if new.width < 1 or new.height < 1:
            return xref
        if snapshot:
            self._snapshot()
        parsed = self._measure_of(a)
        if a.type[0] in self._VERTEX:
            xref = self._rebuild_vertex_annot(page, a, new)
        else:
            a.set_rect(new)
            a.update()      # a bare update keeps a text box's font and colours
        self.dirty = True
        if parsed and parsed[0] == "m":
            # the shape moved, so its printed value is now wrong
            self.refresh_measurement_labels(page_index)
        return xref

    def delete_object(self, page_index, xref, snapshot=True):
        page, a = self._annot(page_index, xref)
        if a is None:
            return False
        if snapshot:
            self._snapshot()
        page.delete_annot(a)
        self.dirty = True
        return True

    # ---- pictures that are part of the page ----
    # A picture printed into the page can't move. To move, resize, rotate, crop
    # or delete one, it is lifted out: the same image goes on top as a movable
    # picture in exactly the same place, and the original placement is removed
    # from this page only. Final Copy puts it back into the page.
    def page_image_at(self, page_index, point):
        """Selection info for the picture drawn in the page under `point`, or None.
        A picture covering (nearly) the whole page - a scan - is not offered."""
        page = self.doc[page_index]
        p = fitz.Point(point)
        pr = self.unrot_bounds(page_index)
        full = pr.width * pr.height * 0.85
        hit = None
        for info in page.get_image_info(xrefs=True):
            r = fitz.Rect(info["bbox"])
            if info.get("width", 2) <= 1 and info.get("height", 2) <= 1:
                continue                    # a picture already lifted out (left empty)
            if r.contains(p) and r.width * r.height < full:
                hit = info                  # drawing order: keep the top-most
        if hit is None:
            return None
        return {"xref": None, "page": page_index, "type": "pageimage",
                "label": "Picture (part of the page)", "rect": fitz.Rect(hit["bbox"]),
                "is_image": True, "movable": True, "resizable": True,
                "keep_aspect": True, "colors": {}, "opacity": 1.0, "border": 0,
                "content": "", "line_ends": (), "img_xref": hit.get("xref", 0) or 0,
                "transform": tuple(hit.get("transform") or ()), "point": tuple(p)}

    def _page_image_bytes(self, xref):
        """The image as bytes a stamp can take: the original JPEG/PNG when it has
        no separate transparency, else PNG with the transparency applied."""
        e = self.doc.extract_image(xref)
        if e and not e.get("smask") and e.get("ext") in ("jpeg", "jpg", "png") \
                and e.get("colorspace", 3) in (1, 3):
            return e["image"]
        pix = fitz.Pixmap(self.doc, xref)
        if e and e.get("smask"):
            pix = fitz.Pixmap(pix, fitz.Pixmap(self.doc, e["smask"]))
        if pix.colorspace is not None and pix.colorspace.n not in (1, 3):
            pix = fitz.Pixmap(fitz.csRGB, pix)
        return pix.tobytes("png")

    def _remove_placement(self, page, xref):
        """Remove one picture from this page without touching other pages that
        show the same image (a logo on every page)."""
        uses_here = sum(1 for i in page.get_image_info(xrefs=True) if i.get("xref") == xref)
        if uses_here != 1:
            raise ValueError("This picture is drawn more than once on the page, so it "
                             "can't be lifted out on its own.")
        name = None
        for img in page.get_images(full=True):
            if img[0] == xref:
                if img[9] not in (0, page.xref):
                    raise ValueError("This picture is inside a group in the PDF, so it "
                                     "can't be moved yet.")
                name = img[7]
        if name is None:
            raise ValueError("This picture can't be moved.")
        if self._image_uses(xref) == 1:
            page.delete_image(xref)
            return
        # used elsewhere too: point this page at a private copy, then empty the copy
        doc = self.doc
        res = doc.xref_get_key(page.xref, "Resources")
        if res[0] == "xref":
            doc.xref_set_key(page.xref, "Resources",
                             doc.xref_object(int(res[1].split()[0]), compressed=True))
        elif res[0] != "dict":
            raise ValueError("This picture's page borrows its resources, so it can't be "
                             "moved yet.")
        xo = doc.xref_get_key(page.xref, "Resources/XObject")
        if xo[0] == "xref":
            doc.xref_set_key(page.xref, "Resources/XObject",
                             doc.xref_object(int(xo[1].split()[0]), compressed=True))
        new = doc.get_new_xref()
        doc.update_object(new, doc.xref_object(xref, compressed=True))
        doc.update_stream(new, doc.xref_stream_raw(xref), new=True, compress=False)
        doc.xref_set_key(page.xref, "Resources/XObject/" + name, "%d 0 R" % new)
        page = self.doc[page.number]
        page.delete_image(new)

    def detach_page_image(self, page_index, info, snapshot=True):
        """Lift a page picture (from page_image_at) out into a movable picture in
        the same place. Returns the new xref; raises ValueError with a reason."""
        xref = info.get("img_xref") or 0
        if not xref:
            raise ValueError("This picture is stored inside the page's drawing "
                             "instructions, so it can't be moved.")
        t = info.get("transform") or (1, 0, 0, 1, 0, 0)
        a, b, c, dd = t[:4]
        n1, n2 = math.hypot(a, b), math.hypot(c, dd)
        if n1 == 0 or n2 == 0:
            raise ValueError("This picture can't be moved.")
        m = [v / n for v, n in ((a, n1), (b, n1), (c, n2), (dd, n2))]
        if any(0.02 < abs(v) < 0.98 for v in m):
            raise ValueError("This picture is tilted, so it can't be moved yet.")
        m = [round(v) for v in m]
        data = self._page_image_bytes(xref)
        if m != [1, 0, 0, 1]:
            # turned or mirrored in the page: bake that into the picture itself
            img = QImage.fromData(data)
            if img.isNull():
                raise ValueError("This picture can't be read.")
            data = _qimage_png_bytes(img.transformed(QTransform(m[0], m[1], m[2], m[3], 0, 0)))
        fitz.Pixmap(data)                   # refuse unreadable data before changing anything
        page = self.doc[page_index]
        box = fitz.Rect(info["rect"])
        if snapshot:
            self._snapshot()
        self._remove_placement(page, xref)
        page = self.doc[page_index]
        st = page.add_stamp_annot(box, stamp=data)
        st.set_info(content="Picture")
        st.set_rect(box)                    # exactly the old box, even if it was stretched
        st.update()
        self.dirty = True
        return st.xref

    def add_image_object(self, page_index, center, image_bytes, label="Picture",
                         width=None, rect=None, snapshot=True):
        """Place a picture centred on `center` (PDF points) at its natural size,
        capped to half the page, or at `width` points wide - or fitted inside
        `rect`, keeping its shape. Movable when IMAGE_STAMPS; returns its xref
        then, else None. Raises on unreadable data."""
        page = self.doc[page_index]
        pr = page.rect                          # what the reader sees
        pix = fitz.Pixmap(image_bytes)          # raises if MuPDF can't read it
        w = max(pix.width, 1) * 0.75            # 96 dpi pixels -> points
        h = max(pix.height, 1) * 0.75
        if center is not None:
            center = tuple(self._to_vis(page, fitz.Point(center)))
        if rect is not None:
            box = self._to_vis(page, fitz.Rect(rect))
            s = min(box.width / w, box.height / h)
            w, h = w * s, h * s
            x0 = box.x0 + (box.width - w) / 2
            y0 = box.y0 + (box.height - h) / 2
        else:
            s = (width / w) if width else min(1.0, pr.width * 0.5 / w)
            s = min(s, pr.height * 0.5 / h)
            w, h = w * s, h * s
            x0 = min(max(center[0] - w / 2, pr.x0), pr.x1 - w)
            y0 = min(max(center[1] - h / 2, pr.y0), pr.y1 - h)
        rect = self._to_page(page, fitz.Rect(x0, y0, x0 + w, y0 + h))
        if page.rotation:
            # an annotation turns with its page, so turn the picture back first
            img = QImage.fromData(image_bytes)
            if not img.isNull():
                image_bytes = _qimage_png_bytes(
                    img.transformed(QTransform().rotate(-page.rotation)))
        if snapshot:
            self._snapshot()
        xref = None
        if IMAGE_STAMPS:
            a = page.add_stamp_annot(rect, stamp=image_bytes)
            a.set_info(content=label)
            a.update()
            xref = a.xref
        else:
            page.insert_image(rect, stream=image_bytes)
        self.dirty = True
        return xref

    def _stamp_image_png(self, xref):
        """The picture inside an image stamp, as PNG bytes (alpha kept), or None."""
        ap = self.doc.xref_get_key(xref, "AP/N")
        if ap[0] != "xref":
            return None
        apx = int(ap[1].split()[0])
        xo = self.doc.xref_get_key(apx, "Resources/XObject")[1] or ""
        for ref in re.findall(r"(\d+) 0 R", xo):
            ix = int(ref)
            if self.doc.xref_get_key(ix, "Subtype")[1] != "/Image":
                continue
            pix = fitz.Pixmap(self.doc, ix)
            sm = self.doc.xref_get_key(ix, "SMask")
            if sm[0] == "xref":
                pix = fitz.Pixmap(pix, fitz.Pixmap(self.doc, int(sm[1].split()[0])))
            if pix.colorspace is not None and pix.colorspace.n not in (1, 3):
                pix = fitz.Pixmap(fitz.csRGB, pix)
            return pix.tobytes("png")
        return None

    def rotate_image_object(self, page_index, xref, degrees):
        """Turn a picture 90 degrees about its centre. Returns the new xref."""
        page, a = self._annot(page_index, xref)
        if a is None:
            return xref
        data = self._stamp_image_png(xref)
        if data is None:
            return xref
        img = QImage.fromData(data)
        if img.isNull():
            return xref
        png = _qimage_png_bytes(img.transformed(QTransform().rotate(degrees)))
        r = fitz.Rect(a.rect)
        cx, cy = (r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2
        nr = fitz.Rect(cx - r.height / 2, cy - r.width / 2, cx + r.height / 2, cy + r.width / 2)
        op = a.opacity
        content = (a.info or {}).get("content", "") or "Picture"
        self._snapshot()
        page.delete_annot(a)
        n = page.add_stamp_annot(nr, stamp=png)
        n.set_info(content=content)
        if op is not None and 0 <= op < 1:
            n.set_opacity(op)
        n.update()
        self.dirty = True
        return n.xref

    def add_textbox(self, page_index, rect, text, fontname="helv", fontsize=12.0,
                    color=(0, 0, 0)):
        """A movable text box (FreeText annotation), no border, no background."""
        page = self.doc[page_index]
        self._snapshot()
        a = page.add_freetext_annot(fitz.Rect(rect), text, fontsize=fontsize,
                                    fontname=fontname, text_color=color,
                                    rotate=page.rotation)   # upright on a turned page
        a.set_border(width=0)
        a.update(fontsize=fontsize, fontname=fontname, text_color=color)
        self.dirty = True
        return a.xref

    def update_textbox(self, page_index, xref, text=None, rect=None, fontname=None,
                       fontsize=None, color=None, fill=_KEEP, opacity=None):
        """Change a text box. fill=None removes its background."""
        page, a = self._annot(page_index, xref)
        if a is None:
            return None
        cur = self._parse_da(xref)
        fn = fontname or cur["fontname"]
        fs = fontsize or cur["fontsize"]
        tc = color or cur["text_color"]
        self._snapshot()
        if text is not None:
            a.set_info(content=text)
        if rect is None and (fontname or fontsize):
            # a new face or size needs a new box, or the text is clipped
            body = text if text is not None else ((a.info or {}).get("content", "") or "")
            rect = self.fit_text_rect_on(page_index, a.rect, body, fn, fs)
        if rect is not None:
            a.set_rect(fitz.Rect(rect))
        if opacity is not None:
            a.set_opacity(opacity)
        kw = dict(fontsize=fs, fontname=fn, text_color=tc)
        if fill is not _KEEP:
            if fill:
                kw["fill_color"] = fill
            else:
                # set_colors() refuses FreeText; clearing /C directly is what works
                self.doc.xref_set_key(xref, "C", "null")
                page, a = self._annot(page_index, xref)
        a.update(**kw)
        self.dirty = True
        return xref

    def set_object_style(self, page_index, xref, stroke=_KEEP, fill=_KEEP,
                         width=None, opacity=None, line_ends=None):
        """Colour / fill / line width / opacity / arrowheads of a non-text object.
        fill=None removes the fill."""
        page, a = self._annot(page_index, xref)
        if a is None:
            return None
        self._snapshot()
        kw = {}
        if stroke is not _KEEP and stroke:
            kw["stroke"] = stroke
            if a.type[0] == fitz.PDF_ANNOT_LINE:
                kw["fill"] = stroke         # a closed arrowhead follows the line colour
        if fill is not _KEEP:
            kw["fill"] = fill if fill else []
        if kw:
            a.set_colors(**kw)
        if line_ends is not None:
            a.set_line_ends(*line_ends)
        if width is not None:
            a.set_border(width=width)
        if opacity is not None:
            a.set_opacity(opacity)
        a.update()
        self.dirty = True
        return xref

    # ---- form fields (M4) ----
    def has_form(self):
        return bool(getattr(self.doc, "is_form_pdf", False))

    @staticmethod
    def _field_category(wtype):
        if wtype == fitz.PDF_WIDGET_TYPE_TEXT:
            return "text"
        if wtype == fitz.PDF_WIDGET_TYPE_CHECKBOX:
            return "checkbox"
        if wtype == fitz.PDF_WIDGET_TYPE_RADIOBUTTON:
            return "radio"
        if wtype in (fitz.PDF_WIDGET_TYPE_COMBOBOX, fitz.PDF_WIDGET_TYPE_LISTBOX):
            return "choice"
        if wtype == fitz.PDF_WIDGET_TYPE_SIGNATURE:
            return "signature"
        return "other"

    @staticmethod
    def _group_fields(raw):
        """Collapse per-widget entries into fields; radio buttons merge by name.

        Pure function over the raw dicts so it can be unit-tested without a PDF.
        """
        result, radio_groups = [], {}
        for e in raw:
            if e["category"] == "radio":
                g = radio_groups.get(e["name"])
                if g is None:
                    g = {"page": e["page"], "name": e["name"], "category": "radio",
                         "type_str": e["type_str"], "value": "", "options": [],
                         "checked": False}
                    radio_groups[e["name"]] = g
                    result.append(g)
                on = e.get("on_state")
                if on and on not in g["options"]:
                    g["options"].append(on)
                if e["value"] and str(e["value"]).lower() != "off":
                    g["value"] = e["value"]
            else:
                result.append(e)
        return result

    def list_fields(self):
        """Return one dict per fillable field (radio widgets grouped by name)."""
        raw = []
        for pno in range(self.page_count):
            for w in self.doc[pno].widgets():
                cat = self._field_category(w.field_type)
                opts = []
                if cat == "choice":
                    for o in (w.choice_values or []):
                        opts.append(o[-1] if isinstance(o, (list, tuple)) else o)
                on_state = None
                if cat == "radio":
                    try:
                        states = w.button_states() or {}
                        ons = [s for lst in states.values() for s in (lst or [])
                               if s != "Off"]
                        on_state = ons[0] if ons else None
                    except Exception:
                        on_state = None
                val = w.field_value
                raw.append({
                    "page": pno,
                    "name": w.field_name or "",
                    "category": cat,
                    "type_str": w.field_type_string,
                    "value": val,
                    "checked": bool(val) and str(val).lower() not in ("off", "false"),
                    "options": opts,
                    "on_state": on_state,
                })
        return self._group_fields(raw)

    def set_field(self, page_index, field_name, value):
        """Set every widget with `field_name` on a page. Returns True if changed."""
        self._snapshot()
        changed = False
        for w in self.doc[page_index].widgets():
            if w.field_name == field_name:
                w.field_value = value
                w.update()
                changed = True
        if not changed:
            self._undo.pop()       # nothing changed — drop the snapshot
            return False
        self.dirty = True
        return True

    def set_radio(self, field_name, on_state):
        """Select a radio group's button by its on-state. Searches all pages."""
        self._snapshot()
        for pno in range(self.page_count):
            for w in self.doc[pno].widgets():
                if (w.field_name == field_name
                        and w.field_type == fitz.PDF_WIDGET_TYPE_RADIOBUTTON):
                    w.field_value = on_state
                    w.update()
                    self.dirty = True
                    return True
        self._undo.pop()
        return False

    def flatten_forms(self):
        """Bake form field values into page content (fields become non-editable)."""
        if not hasattr(self.doc, "bake"):
            raise RuntimeError("Flatten requires a newer PyMuPDF (Document.bake).")
        self._snapshot()
        self.doc.bake(annots=False, widgets=True)
        self.dirty = True

    # ---- editing text that is part of the page ----
    _DIRS = {(1, 0): 0, (0, -1): 90, (-1, 0): 180, (0, 1): 270}

    def text_blocks(self, page_index):
        """Page text as blocks -> lines -> spans, with every character's box, in
        page coordinates. Lines not running along an axis are marked."""
        page = self.doc[page_index]
        out = []
        for b in page.get_text("rawdict").get("blocks", []):
            if b.get("type") != 0:
                continue
            lines = []
            for ln in b.get("lines", []):
                spans = []
                for s in ln.get("spans", []):
                    chars = s.get("chars") or []
                    if not chars:
                        continue
                    spans.append({
                        "text": "".join(c["c"] for c in chars),
                        "font": s.get("font", ""), "size": float(s.get("size", 10)),
                        "flags": int(s.get("flags", 0)), "color": s.get("color", 0),
                        "origin": fitz.Point(s["origin"]), "bbox": fitz.Rect(s["bbox"]),
                        "chars": [(c["c"], fitz.Rect(c["bbox"]), fitz.Point(c["origin"]))
                                  for c in chars]})
                if not spans:
                    continue
                d = (round(ln["dir"][0]), round(ln["dir"][1]))
                axis = d in self._DIRS and abs(abs(ln["dir"][0]) + abs(ln["dir"][1]) - 1) < 1e-3
                lines.append({"dir": d, "axis": axis, "bbox": fitz.Rect(ln["bbox"]),
                              "spans": spans})
            if lines:
                out.append({"bbox": fitz.Rect(b["bbox"]), "lines": lines})
        return out

    def text_block_at(self, page_index, point):
        """The paragraph (MuPDF's text block) under `point`, or None."""
        p = fitz.Point(point)
        hit = None
        for i, b in enumerate(self.text_blocks(page_index)):
            if (b["bbox"] + (-1, -1, 1, 1)).contains(p):
                hit = dict(b, page=page_index, index=i)
        if hit is None:
            return None
        hit["text"] = self._block_text(hit)
        hit["style"] = self._dominant_style(hit)
        return hit

    @staticmethod
    def _block_text(block):
        out = ""
        for i, ln in enumerate(block["lines"]):
            t = "".join(s["text"] for s in ln["spans"]).rstrip()
            if i and out and not out.endswith("-"):
                out += " "
            out += t.lstrip() if i else t
        return out

    @staticmethod
    def _dominant_style(block):
        best, n = None, -1
        for ln in block["lines"]:
            for s in ln["spans"]:
                k = len(s["text"].strip())
                if k > n:
                    best, n = s, k
        c = best["color"]
        rgb = ((c >> 16 & 255) / 255, (c >> 8 & 255) / 255, (c & 255) / 255) \
            if isinstance(c, int) else (0, 0, 0)
        return {"font": best["font"], "size": best["size"], "flags": best["flags"],
                "color": rgb}

    @staticmethod
    def _rgb(c):
        return ((c >> 16 & 255) / 255, (c >> 8 & 255) / 255, (c & 255) / 255) \
            if isinstance(c, int) else (0, 0, 0)

    def choose_font(self, page, name, flags, text):
        """A FontChoice able to write every character of `text` (see module notes)."""
        need = {ch for ch in text if not ch.isspace()}
        cache = self.__dict__.setdefault("_font_cache", {})
        key = (page.number, name, flags, "".join(sorted(need)))
        if key in cache:
            return cache[key]

        def has_all(f):
            try:
                return all(f.has_glyph(ord(ch)) for ch in need)
            except Exception:
                return False
        clean = _SUBSET_RE.sub("", name or "")
        choice = None
        # 1. the document's own font, when it is embedded whole
        if name and not _SUBSET_RE.match(name):
            try:
                for f in page.get_fonts(full=True):
                    if _font_key(f[3] or "") != _font_key(clean):
                        continue
                    _n, ext, _t, buf = self.doc.extract_font(f[0])
                    if buf and ext not in ("", "n/a"):
                        font = fitz.Font(fontbuffer=buf)
                        if has_all(font):
                            choice = FontChoice("original", clean, "JPo%x" % (
                                zlib.crc32(buf) & 0xffffff), font, buffer=buf)
                    break
            except Exception:
                choice = None
        # 2. the same font installed on this computer
        if choice is None and clean:
            try:
                exact, families = _font_index()
                k = _font_key(clean)
                path = exact.get(k)
                if path is None:
                    want_b = bool(flags & 16) or "bold" in k
                    want_i = bool(flags & 2) or "italic" in k
                    cands = families.get(_family_key(k), [])
                    for p, b, it in cands:
                        if b == want_b and it == want_i:
                            path = p
                            break
                if path:
                    font = fitz.Font(fontfile=path)
                    if has_all(font):
                        choice = FontChoice("system", font.name, "JPs%x" % (
                            zlib.crc32(path.encode("utf-8")) & 0xffffff), font,
                            fontfile=path)
            except Exception:
                choice = None
        # 3. a standard PDF font of the same kind - which IS the original when the
        #    document itself uses one of the standard fonts without embedding it
        if choice is None:
            code, label = _standard_font(clean, flags)
            font = fitz.Font(code)
            is_std = re.match(r"(helvetica|times|courier)", clean.lower().replace(" ", ""))
            choice = FontChoice("original" if is_std else "standard", label, code, font)
            if not has_all(font):
                # letters outside the standard fonts (not Western European): any
                # installed general-purpose font that has them
                exact, _fam = _font_index()
                for k in ("segoeui", "arial", "arialunicodems", "dejavusans", "notosans"):
                    p = exact.get(k)
                    if p:
                        f2 = fitz.Font(fontfile=p)
                        if has_all(f2):
                            choice = FontChoice("system", f2.name, "JPs%x" % (
                                zlib.crc32(p.encode("utf-8")) & 0xffffff), f2, fontfile=p)
                            break
        cache[key] = choice
        return choice

    @staticmethod
    def _proj(p, d):
        return p.x * d[0] + p.y * d[1]

    def _extent(self, rect, d):
        pts = (rect.tl, rect.tr, rect.bl, rect.br)
        vals = [self._proj(p, d) for p in pts]
        return min(vals), max(vals)

    @staticmethod
    def _erase_band(page, span):
        """Redact exactly one span's letters: a hairline through their centres, so
        a neighbouring line's letters (whose boxes may touch) are never caught."""
        cs = [c[1] for c in span["chars"] if not c[1].is_empty]
        if not cs:
            return
        xs = [(r.x0 + r.x1) / 2 for r in cs]
        ys = [(r.y0 + r.y1) / 2 for r in cs]
        band = fitz.Rect(min(xs) - 0.2, min(ys) - 0.2, max(xs) + 0.2, max(ys) + 0.2)
        page.add_redact_annot(band, fill=False)

    def _apply_text_erase(self, page):
        """Apply the hairline redactions - letters only. MuPDF also drops any link
        touching a redaction, so links are put back. Returns True if any were."""
        before = page.get_links()
        page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_NONE,
                              graphics=fitz.PDF_REDACT_LINE_ART_NONE,
                              text=fitz.PDF_REDACT_TEXT_REMOVE)
        after = {(round(l["from"].x0, 1), round(l["from"].y0, 1)) for l in page.get_links()}
        put_back = False
        for l in before:
            if (round(l["from"].x0, 1), round(l["from"].y0, 1)) in after:
                continue
            d = {k: v for k, v in l.items() if k in ("kind", "uri", "page", "to", "file",
                                                     "name", "zoom")}
            d["from"] = fitz.Rect(l["from"] * page.derotation_matrix).normalize()
            try:
                page.insert_link(d)
                put_back = True
            except Exception:
                pass
        return put_back

    @staticmethod
    def _wrap(text, width, measure):
        out = []
        for para in text.split("\n"):
            words = para.split(" ")
            line = ""
            for w in words:
                trial = w if not line else line + " " + w
                if not line or measure(trial) <= width:
                    line = trial
                else:
                    out.append(line)
                    line = w
            out.append(line)
        return out

    def replace_text_block(self, page_index, block, new_text):
        """Rewrite a paragraph: its letters are removed (nothing else - pictures,
        lines and other text stay) and the new words are written in the same
        place, style and alignment, wrapped to the same width. Returns a report
        dict, or raises ValueError for text that can't be edited here."""
        page = self.doc[page_index]
        lines = block["lines"]
        d = lines[0]["dir"]
        if not all(ln["axis"] and ln["dir"] == d for ln in lines):
            raise ValueError("This text is slanted or mixes directions, so it can't be "
                             "edited here.")
        nrm = (-d[1], d[0])
        st = block["style"]
        size = st["size"]
        font = self.choose_font(page, st["font"], st["flags"], new_text)
        starts, ends, bases = [], [], []
        for ln in lines:
            a, b = self._extent(ln["bbox"], d)
            starts.append(a)
            ends.append(b)
            bases.append(self._proj(ln["spans"][0]["origin"], nrm))
        left, right = min(starts), max(ends)
        width = right - left
        align = "left"
        if len(lines) >= 2:
            spread = lambda v: max(v) - min(v)
            if spread(starts) > 2:
                if spread(ends) < 2:
                    align = "right"
                elif spread([(a + b) / 2 for a, b in zip(starts, ends)]) < 2:
                    align = "center"
            pitches = sorted(bases[i + 1] - bases[i] for i in range(len(bases) - 1))
            pitch = pitches[len(pitches) // 2]
            if pitch <= 0:
                pitch = size * 1.2
            wrap_at = width * 1.02
        else:
            pitch = size * 1.2
            bounds = self.unrot_bounds(page_index)
            _lo, hi = self._extent(bounds, d)
            wrap_at = max(width, hi - left - 18)
        measure = lambda t: font.width(t, size)
        out_lines = self._wrap(new_text.strip(), wrap_at, measure)
        self._snapshot()
        for ln in lines:
            for s in ln["spans"]:
                self._erase_band(page, s)
        relinked = self._apply_text_erase(page)
        font.install(page)
        rot = self._DIRS[d]
        t0 = bases[0]
        for j, t in enumerate(out_lines):
            if not t:
                continue
            w = measure(t)
            s = {"left": left, "right": right - w,
                 "center": left + (width - w) / 2}[align]
            tt = t0 + j * pitch
            pt = fitz.Point(s * d[0] + tt * nrm[0], s * d[1] + tt * nrm[1])
            page.insert_text(pt, t, fontname=font.fontname, fontsize=size,
                             color=st["color"], rotate=rot)
        if relinked:
            self._reload_from_memory()      # so the restored links are listed again
        self.dirty = True
        return {"font_kind": font.kind, "font_label": font.label,
                "grew": len(out_lines) > len(lines), "lines": len(out_lines)}

    # ---- find and replace ----
    @staticmethod
    def _line_chars(ln):
        seq = []
        for si, s in enumerate(ln["spans"]):
            for ch in s["chars"]:
                seq.append((ch[0], si, ch[1]))
        return seq

    @staticmethod
    def _pattern(query, case, whole):
        pat = re.escape(query)
        if whole:
            pat = r"(?<!\w)" + pat + r"(?!\w)"
        return re.compile(pat, 0 if case else re.IGNORECASE)

    def find_text(self, query, case=False, whole=False, pages=None):
        """[(page, block_i, line_i, start, end, rect)] for every match inside a line."""
        if not query:
            return []
        rx = self._pattern(query, case, whole)
        out = []
        for p in (pages if pages is not None else range(self.page_count)):
            for bi, b in enumerate(self.text_blocks(p)):
                for li, ln in enumerate(b["lines"]):
                    seq = self._line_chars(ln)
                    text = "".join(c[0] for c in seq)
                    for m in rx.finditer(text):
                        if m.end() <= m.start():
                            continue
                        r = fitz.Rect(seq[m.start()][2])
                        for c in seq[m.start():m.end()]:
                            r |= c[2]
                        out.append((p, bi, li, m.start(), m.end(), r))
        return out

    def replace_matches(self, page_index, matches, replacement, snapshot=True):
        """Replace matches found by find_text on one page (same document state).
        Each affected line is rewritten span by span, each span in its own style,
        with later spans shifted to make room. Returns a report dict."""
        page = self.doc[page_index]
        blocks = self.text_blocks(page_index)
        by_line = {}
        for (_p, bi, li, a, b, _r) in matches:
            by_line.setdefault((bi, li), []).append((a, b))
        report = {"replaced": 0, "skipped": 0, "kinds": {}, "grew": 0}
        plans = []
        for (bi, li), spans_ab in by_line.items():
            try:
                ln = blocks[bi]["lines"][li]
            except IndexError:
                report["skipped"] += len(spans_ab)
                continue
            if not ln["axis"]:
                report["skipped"] += len(spans_ab)
                continue
            seq = [(c[0], c[1]) for c in self._line_chars(ln)]
            for a, b in sorted(spans_ab, reverse=True):
                si = seq[a][1] if a < len(seq) else len(ln["spans"]) - 1
                seq[a:b] = [(ch, si) for ch in replacement]
                report["replaced"] += 1
            texts = [""] * len(ln["spans"])
            for ch, si in seq:
                texts[si] += ch
            plans.append((ln, texts))
        if not plans:
            return report
        if snapshot:
            self._snapshot()
        for ln, _t in plans:
            for s in ln["spans"]:
                self._erase_band(page, s)
        report["relinked"] = self._apply_text_erase(page)
        for ln, texts in plans:
            d = ln["dir"]
            nrm = (-d[1], d[0])
            rot = self._DIRS[d]
            spans = ln["spans"]
            ext = [self._extent(s["bbox"], d) for s in spans]
            cursor = ext[0][0]
            old_end = ext[-1][1]
            for k, (s, t) in enumerate(zip(spans, texts)):
                if k:
                    cursor += max(0.0, ext[k][0] - ext[k - 1][1])   # the original gap
                if not t:
                    continue
                font = self.choose_font(page, s["font"], s["flags"], t)
                report["kinds"][font.kind] = report["kinds"].get(font.kind, 0) + 1
                font.install(page)
                base = self._proj(s["origin"], nrm)
                pt = fitz.Point(cursor * d[0] + base * nrm[0], cursor * d[1] + base * nrm[1])
                page.insert_text(pt, t, fontname=font.fontname, fontsize=s["size"],
                                 color=self._rgb(s["color"]), rotate=rot)
                cursor += font.width(t, s["size"])
            if cursor > old_end + 1:
                report["grew"] += 1
        if report.get("relinked") and snapshot:
            self._reload_from_memory()
        self.dirty = True
        return report

    def replace_all(self, query, replacement, case=False, whole=False):
        total = {"replaced": 0, "skipped": 0, "kinds": {}, "grew": 0, "pages": 0}
        first = True
        relinked = False
        for p in range(self.page_count):
            ms = self.find_text(query, case, whole, pages=[p])
            if not ms:
                continue
            if first:
                self._snapshot()
            r = self.replace_matches(p, ms, replacement, snapshot=False)
            relinked = relinked or r.get("relinked")
            first = False
            total["pages"] += 1
            for k in ("replaced", "skipped", "grew"):
                total[k] += r[k]
            for k, n in r["kinds"].items():
                total["kinds"][k] = total["kinds"].get(k, 0) + n
        if relinked:
            self._reload_from_memory()
        return total

    # ---- content editing (M5): redact + reinsert ----
    def text_span_at(self, page_index, point):
        """Return info about the text span under `point`, or None."""
        page = self.doc[page_index]
        p = fitz.Point(point)
        for block in page.get_text("dict").get("blocks", []):
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    if fitz.Rect(span["bbox"]).contains(p):
                        return {
                            "bbox": tuple(span["bbox"]),
                            "text": span["text"],
                            "size": span["size"],
                            "color": span["color"],
                            "origin": tuple(span["origin"]),
                        }
        return None

    def image_at(self, page_index, point):
        """(xref, box) of the top-most picture drawn on the page under `point`,
        or None. xref is 0 for a picture stored inline in the page."""
        page = self.doc[page_index]
        p = fitz.Point(point)
        hit = None
        for info in page.get_image_info(xrefs=True):
            r = fitz.Rect(info["bbox"])
            if info.get("width", 2) <= 1 and info.get("height", 2) <= 1:
                continue                    # removed earlier (left as an empty image)
            if r.contains(p):
                hit = (info.get("xref", 0) or 0, r)     # drawing order: keep the last
        return hit

    def image_rect_at(self, page_index, point):
        """Return the rect of the image under `point`, or None."""
        hit = self.image_at(page_index, point)
        return tuple(hit[1]) if hit else None

    def _image_uses(self, xref):
        n = 0
        for pg in self.doc:
            for info in pg.get_image_info(xrefs=True):
                if info.get("xref") == xref:
                    n += 1
        return n

    def replace_page_image(self, page_index, point, image_bytes):
        """Swap the picture under `point` for a new, movable one in the same box.
        Only that picture is removed - text, lines and other pictures stay.
        Returns the new picture's xref (None if nothing was there)."""
        hit = self.image_at(page_index, point)
        if hit is None:
            return None
        xref, box = hit
        fitz.Pixmap(image_bytes)            # refuse unreadable data before changing anything
        self._snapshot()
        page = self.doc[page_index]
        if xref and self._image_uses(xref) == 1:
            page.delete_image(xref)         # used once: remove it cleanly
        else:
            # used elsewhere too (a logo on every page) or stored inline: blank
            # only this placement's pixels, and nothing but pictures
            page.add_redact_annot(box, fill=False)
            page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_PIXELS,
                                  graphics=fitz.PDF_REDACT_LINE_ART_NONE,
                                  text=fitz.PDF_REDACT_TEXT_NONE)
        new = self.add_image_object(page_index, None, image_bytes, "Picture",
                                    rect=box, snapshot=False)
        self.dirty = True
        return new

    def replace_object_image(self, page_index, xref, image_bytes):
        """Swap the picture inside a movable picture, keeping its box."""
        page, a = self._annot(page_index, xref)
        if a is None:
            return None
        fitz.Pixmap(image_bytes)
        box = fitz.Rect(a.rect)
        label = (a.info or {}).get("content", "") or "Picture"
        self._snapshot()
        page.delete_annot(a)
        new = self.add_image_object(page_index, None, image_bytes, label,
                                    rect=box, snapshot=False)
        self.dirty = True
        return new

    def reorder_pages(self, new_order):
        """Reorder pages to `new_order` (a permutation of current indices)."""
        if sorted(new_order) != list(range(self.page_count)):
            return False
        if new_order == list(range(self.page_count)):
            return False       # no change
        self._snapshot()
        self.doc.select(new_order)
        self.dirty = True
        return True

    @staticmethod
    def ocr_available():
        return bool(shutil.which("tesseract"))

    def make_searchable(self, dpi=150, language="eng"):
        """Rebuild the document as an OCR'd, searchable PDF (rasterizes pages)."""
        if not self.ocr_available():
            raise RuntimeError(
                "Tesseract OCR is not installed or not on PATH.")
        self._snapshot()
        new = fitz.open()
        for pno in range(self.page_count):
            pix = self.doc[pno].get_pixmap(dpi=dpi)
            ocr_pdf = fitz.open("pdf", pix.pdfocr_tobytes(language=language))
            new.insert_pdf(ocr_pdf)
            ocr_pdf.close()
        self.doc = new
        self.dirty = True

    # ---- privacy & security ----
    def save_encrypted(self, path, user_pw, owner_pw=None):
        """Save a password-protected copy (AES-256)."""
        owner = owner_pw or user_pw
        self.doc.save(path, encryption=fitz.PDF_ENCRYPT_AES_256,
                      owner_pw=owner, user_pw=user_pw)

    def remove_password(self, path):
        """Save an unencrypted copy (the doc is already decrypted in memory)."""
        self.doc.save(path, encryption=fitz.PDF_ENCRYPT_NONE)

    # structural fields that aren't user-identifying metadata
    _META_IGNORE = {"format", "encryption"}

    def metadata_summary(self):
        md = self.doc.metadata or {}
        return {k: v for k, v in md.items()
                if v and k not in self._META_IGNORE}

    def scrub_metadata(self):
        """Remove document info and XML metadata."""
        self._snapshot()
        self.doc.set_metadata({})
        try:
            self.doc.del_xml_metadata()
        except Exception:
            pass
        self.dirty = True

    def page_text(self, page_index):
        """Plain text of a page (for Read Aloud and Reading Mode)."""
        try:
            return self.doc[page_index].get_text("text")
        except Exception:
            return ""

    def accessibility_report(self):
        """Check the document for common accessibility gaps (for creators)."""
        md = self.doc.metadata or {}
        title = bool(md.get("title"))
        tagged = self._has_key("/StructTreeRoot") or self._has_key("/MarkInfo")
        lang = False
        try:
            cat = self.doc.pdf_catalog()
            lang = self.doc.xref_get_key(cat, "Lang")[0] != "null"
        except Exception:
            pass
        scanned = 0
        for i in range(self.page_count):
            txt = self.doc[i].get_text("text").strip()
            if not txt and self.doc[i].get_images():
                scanned += 1
        return {
            "title": title,
            "language": lang,
            "tagged": tagged,
            "scanned_pages": scanned,
            "total_pages": self.page_count,
        }

    def text_under_rect(self, page_index, rect_pdf):
        """Words whose boxes intersect rect_pdf — used for redaction warnings."""
        page = self.doc[page_index]
        r = fitz.Rect(rect_pdf)
        return [w[4] for w in page.get_text("words") if fitz.Rect(w[:4]).intersects(r)]

    def selected_text(self, page_index, rect_pdf):
        """Reading-order text of the words intersecting rect_pdf (for Select Text)."""
        page = self.doc[page_index]
        sel = fitz.Rect(rect_pdf)
        hits = [w for w in page.get_text("words") if fitz.Rect(w[:4]).intersects(sel)]
        if not hits:
            return ""
        lines = {}
        for w in hits:
            lines.setdefault((w[5], w[6]), []).append(w)   # group by (block, line)
        out = []
        for key in sorted(lines):
            words = sorted(lines[key], key=lambda w: w[7])  # by word number
            out.append(" ".join(w[4] for w in words))
        return "\n".join(out)

    def redact_rect(self, page_index, rect_pdf, fill=(0, 0, 0)):
        """TRUE redaction: remove text/images under the rect, then fill it."""
        self._snapshot()
        page = self.doc[page_index]
        page.add_redact_annot(fitz.Rect(rect_pdf), fill=fill)
        page.apply_redactions()
        self.dirty = True

    def _has_javascript(self):
        try:
            for xref in range(1, self.doc.xref_length()):
                obj = self.doc.xref_object(xref, compressed=True)
                if "/JavaScript" in obj or "/JS" in obj:
                    return True
        except Exception:
            pass
        return False

    def _has_key(self, *keys):
        try:
            for xref in range(1, self.doc.xref_length()):
                obj = self.doc.xref_object(xref, compressed=True)
                if any(k in obj for k in keys):
                    return True
        except Exception:
            pass
        return False

    def external_links(self):
        out = []
        for i in range(self.page_count):
            for l in self.doc[i].get_links():
                if l.get("kind") == fitz.LINK_URI and l.get("uri"):
                    out.append((i, l["uri"]))
        return out

    def embedded_files(self):
        try:
            return list(self.doc.embfile_names())
        except Exception:
            return []

    def annotation_count(self):
        n = 0
        for i in range(self.page_count):
            for _ in self.doc[i].annots():
                n += 1
        return n

    def boxes_hiding_text(self):
        """Find opaque rectangle/redaction-looking annots that merely cover text.

        Returns list of (page, rect) — a fake-redaction risk (text still present).
        """
        risks = []
        for i in range(self.page_count):
            page = self.doc[i]
            for a in page.annots() or []:
                if a.type[0] in (fitz.PDF_ANNOT_SQUARE,):
                    fill = a.colors.get("fill")
                    if fill and max(fill) < 0.25:          # near-black fill
                        if self.text_under_rect(i, a.rect):
                            risks.append((i, tuple(a.rect)))
        return risks

    def security_report(self):
        return {
            "javascript": self._has_javascript(),
            "open_actions": self._has_key("/OpenAction", "/AA"),
            "launch_actions": self._has_key("/Launch"),
            "submit_forms": self._has_key("/SubmitForm"),
            "external_links": self.external_links(),
            "embedded_files": self.embedded_files(),
            "annotations": self.annotation_count(),
            "metadata": self.metadata_summary(),
            "hidden_boxes": self.boxes_hiding_text(),
            "encrypted": bool(self.doc.needs_pass) or self.doc.is_encrypted,
        }

    @staticmethod
    def _strip_catalog_actions(doc):
        """Remove document-level OpenAction / AA (auto-run) entries from the catalog."""
        try:
            cat = doc.pdf_catalog()
            for key in ("OpenAction", "AA"):
                try:
                    doc.xref_set_key(cat, key, "null")
                except Exception:
                    pass
        except Exception:
            pass

    def sanitize_active_content(self):
        """Safe Open: strip JavaScript, embedded files and links (keep content)."""
        self._snapshot()
        self.doc.scrub(
            javascript=True, embedded_files=True, attached_files=True,
            remove_links=True, metadata=False, xml_metadata=False,
            hidden_text=False, clean_pages=True, thumbnails=False,
            redactions=False, reset_fields=False, reset_responses=False)
        self._strip_catalog_actions(self.doc)
        self.dirty = True

    def create_safe_copy(self, path, flatten=True):
        """Sanitized copy: strip metadata, JS, attachments, links, and flatten."""
        tmp = fitz.open("pdf", self.doc.tobytes())
        self._strip_takeoff(tmp)
        tmp.scrub(
            javascript=True, embedded_files=True, attached_files=True,
            remove_links=True, metadata=True, xml_metadata=True,
            hidden_text=True, clean_pages=True, thumbnails=True,
            redactions=True, reset_fields=True, reset_responses=True)
        self._strip_catalog_actions(tmp)
        if flatten and hasattr(tmp, "bake"):
            try:
                tmp.bake(annots=True, widgets=True)
            except Exception:
                pass
        tmp.save(path, garbage=4, deflate=True)
        tmp.close()

    # ---- honest save variants (each writes a copy; current doc untouched) ----
    def save_flattened(self, path):
        """Final copy: bake annotations/form values into the page content."""
        tmp = fitz.open("pdf", self.doc.tobytes())
        self._strip_takeoff(tmp)
        if hasattr(tmp, "bake"):
            try:
                tmp.bake(annots=True, widgets=True)
            except Exception:
                pass
        tmp.save(path, garbage=4, deflate=True)
        tmp.close()

    def save_compressed(self, path):
        """Smaller copy: recompress streams and clean up unused objects."""
        tmp = fitz.open("pdf", self.doc.tobytes())
        tmp.save(path, garbage=4, deflate=True, deflate_images=True,
                 deflate_fonts=True, clean=True)
        tmp.close()

    @staticmethod
    def _strip_takeoff(doc):
        """Remove JustPages takeoff data from a copy of a document.

        A "remove private information" copy should not quietly keep telling
        the recipient what scale each sheet was drawn at.
        """
        try:
            doc.xref_set_key(doc.pdf_catalog(), PdfDocument.CATALOG_KEY, "null")
        except Exception:
            pass
        for i in range(doc.page_count):
            try:
                doc.xref_set_key(doc[i].xref, PdfDocument.PAGE_SCALE_KEY, "null")
            except Exception:
                pass

    def save_private(self, path):
        """Private copy: strip metadata but keep annotations editable."""
        tmp = fitz.open("pdf", self.doc.tobytes())
        self._strip_takeoff(tmp)
        tmp.set_metadata({})
        try:
            tmp.del_xml_metadata()
        except Exception:
            pass
        tmp.save(path, garbage=4, deflate=True)
        tmp.close()

    def save_pages(self, path, indices):
        """Save only the given 0-based page indices as a new PDF."""
        new = self.extract_to_doc(indices)
        new.save(path, garbage=4, deflate=True)
        new.close()

    # ---- construction / measurement tools ----
    CATALOG_KEY = "JustPages"

    def _load_takeoff_meta(self):
        """Read the document-level takeoff metadata. Never raises."""
        # Writable means "a save will land", not "the in-memory write works":
        # xref_set_key always succeeds in memory, so without this check the
        # read-only case is invisible until Ctrl+S fails an hour later.
        self.meta_writable = True
        try:
            if self.path and os.path.exists(self.path) \
                    and not os.access(self.path, os.W_OK):
                self.meta_writable = False
        except Exception:
            pass
        meta = empty_takeoff_meta()
        try:
            kind, raw = self.doc.xref_get_key(self.doc.pdf_catalog(),
                                              self.CATALOG_KEY)
            if kind not in (None, "null") and raw:
                v = raw.strip()
                if v.startswith("(") and v.endswith(")"):
                    v = v[1:-1]
                meta = decode_takeoff_meta(v)
        except Exception:
            self.meta_writable = False
        self._takeoff_meta = meta
        self.pin_counter = int(meta.get("pins") or 0)

    def _flush_takeoff_meta(self):
        """Write document-level takeoff metadata back before a save.

        Per-page calibration is NOT here - it lives on each page object, so it
        survives reordering and xref renumbering without a map to maintain.
        """
        if not self.doc:
            return
        try:
            kind, existing = self.doc.xref_get_key(self.doc.pdf_catalog(),
                                                   self.CATALOG_KEY)
            if kind not in (None, "null") and existing:
                v = existing.strip()
                if v.startswith("(") and v.endswith(")"):
                    v = v[1:-1]
                if not takeoff_payload_readable(v):
                    return      # written by a version we do not understand
        except Exception:
            pass
        if not self.pin_counter:
            return              # nothing of ours to store in this document
        meta = empty_takeoff_meta()
        meta["pins"] = int(self.pin_counter or 0)
        try:
            self.doc.xref_set_key(self.doc.pdf_catalog(), self.CATALOG_KEY,
                                  "(" + encode_takeoff_meta(meta) + ")")
            self._takeoff_meta = meta
        except Exception:
            self.meta_writable = False

    PAGE_SCALE_KEY = "JustPagesScale"

    def _page_obj(self, page_index):
        try:
            return self.doc[page_index].xref
        except Exception:
            return 0

    def page_scale(self, page_index):
        """(scale, unit) for one page. (None, "in") when it is uncalibrated.

        Stored ON THE PAGE, not in a central map keyed by page number or xref:
        a page's calibration has to survive reordering, insertion, deletion and
        the xref renumbering a full save can do. Keeping it on the page object
        makes all four free.
        """
        xref = self._page_obj(page_index)
        if not xref:
            return (None, "in")
        try:
            kind, raw = self.doc.xref_get_key(xref, self.PAGE_SCALE_KEY)
        except Exception:
            return (None, "in")
        if kind in (None, "null"):
            return (None, "in")
        meta = decode_page_scale(raw)
        if not meta:
            return (None, "in")
        return (meta.get("scale"), meta.get("unit") or "in")

    def set_calibration(self, page_index, pdf_distance_pts, real_length, unit):
        """Calibrate ONE page and write it into the document."""
        if pdf_distance_pts <= 0 or real_length <= 0:
            return False
        scale = real_length / pdf_distance_pts
        xref = self._page_obj(page_index)
        if xref:
            self._snapshot()    # recalibrating rewrites labels; undo must cover it
            try:
                self.doc.xref_set_key(xref, self.PAGE_SCALE_KEY,
                                      encode_page_scale(scale, unit))
                self.dirty = True
            except Exception:
                pass
        self.scale = scale        # the UI's "most recently calibrated" values
        self.unit = unit
        return True

    def clear_calibration(self, page_index=None):
        if page_index is not None:
            xref = self._page_obj(page_index)
            if xref:
                self._snapshot()
                try:
                    self.doc.xref_set_key(xref, self.PAGE_SCALE_KEY, "null")
                    self.dirty = True
                except Exception:
                    pass
        self.scale = None

    def _fmt_len(self, pts):
        return format_length(pts, self.scale, self.unit)

    def _fmt_area(self, pts2):
        return format_area(pts2, self.scale, self.unit)

    def recoverable(self):
        """Whether a recovery copy of this document may be written at all.

        The single gate. A PASSWORD-PROTECTED document is never copied: PyMuPDF
        writes the copy WITHOUT encryption, so the file would sit in AppData
        readable by anyone - demonstrated 2026-12-08, not assumed. Undoing a
        protection the sender deliberately applied is worse than the crash this
        feature exists to survive.
        """
        return (bool(self.doc) and _recovery_enabled
                and not self.encrypted and not self.recovery_off)

    def recovery_snapshot(self, measures=None):
        """(bytes, meta) for a recovery copy, or None if this must not be copied.

        `measures` is passed in only when the caller ALREADY has the count. This
        must never call takeoff_rows() to find out: that walks every annotation
        on every page, and a recovery write must not do work on behalf of a
        dialog that may never be shown.
        """
        if not self.recoverable():
            return None
        if not self.recovery_id:
            self.recovery_id = uuid.uuid4().hex[:12]
        # A recovered document has no path of its own, but it is still unsaved
        # changes TO something - saying so is what stops a second crash
        # claiming this copy is the only one when the original is right there.
        origin = self.path or self.recovered_from
        name = origin or self.source_path
        meta = {"v": RECOVERY_META_VERSION,
                "id": self.recovery_id,
                "path": origin,                    # None = never saved anywhere
                "title": (os.path.basename(name) if name
                          else self.recovered_title or "Untitled"),
                "when": time.time(),
                "pages": self.page_count,
                "measures": measures}
        return self.doc.tobytes(), meta

    def drop_recovery(self):
        """Delete THIS document's recovery files. Never raises.

        Deletes only the two names derived from its own id - it does not look
        at the folder. Another document, in another window, may still be dirty
        and relying on its own copy being there.
        """
        rid, self.recovery_id = self.recovery_id, None
        self.recovery_written = 0.0
        if not rid:
            return
        # Say so BEFORE deleting, so a write already running cannot land behind
        # us. Ids are random and never reused, so a stale entry is harmless;
        # the set is trimmed only to stop a very long session growing it.
        if len(_recovery_abandoned) > 64:
            _recovery_abandoned.clear()
        _recovery_abandoned.add(rid)
        for path in recovery_paths(rid):
            try:
                os.remove(path)
            except Exception:
                pass

    def _measure_raw(self, annot):
        """What the private marker key holds on this annotation, or None."""
        try:
            return self.doc.xref_get_key(annot.xref, MEASURE_KEY)[1]
        except Exception:
            return None

    def _measure_of(self, annot):
        """(role, mid, label) if this annotation is half of a measurement.

        One place that knows both storage shapes: the private key this build
        writes, and the Subject marker 1.0.15 and 1.0.16 wrote.
        """
        try:
            subject = (annot.info or {}).get("subject")
        except Exception:
            subject = None
        return measure_identity(subject, self._measure_raw(annot))

    def _mark_measure(self, annot, role, mid):
        """Stamp the machine marker onto the annotation's own private key.

        Call this AFTER every annotation-level write (set_info, set_rect,
        update): those go through PyMuPDF's own annotation writer, and a
        private key set before them can be lost when the object is rewritten.
        """
        try:
            self.doc.xref_set_key(annot.xref, MEASURE_KEY,
                                  encode_measure_key(role, mid))
        except Exception:
            pass

    @staticmethod
    def _measure_geometry(annot):
        """("length"|"area", the raw measure in points, centre point), or None.

        ONE place, so the number printed on the sheet and the number totalled
        in the panel can never come from different arithmetic. Returns points
        and point-squared - the caller applies that page's scale.
        """
        verts = [(v[0], v[1]) for v in (annot.vertices or [])]
        kind = annot.type[0]
        if kind == fitz.PDF_ANNOT_POLY_LINE and len(verts) == 8:
            # a drawn-head measurement: the measured points are fixed
            # positions in the traced path, not its first and last vertex
            i, j = ARROW_SHAFT_INDICES
            a_pt, b_pt = verts[i], verts[j]
            return ("length", point_distance(a_pt, b_pt),
                    ((a_pt[0] + b_pt[0]) / 2, (a_pt[1] + b_pt[1]) / 2))
        if kind == fitz.PDF_ANNOT_LINE and len(verts) >= 2:
            return ("length", point_distance(verts[0], verts[-1]),
                    ((verts[0][0] + verts[-1][0]) / 2,
                     (verts[0][1] + verts[-1][1]) / 2))
        if kind == fitz.PDF_ANNOT_POLYGON and len(verts) >= 3:
            return ("area", polygon_area(verts),
                    (sum(v[0] for v in verts) / len(verts),
                     sum(v[1] for v in verts) / len(verts)))
        return None

    def takeoff_rows(self):
        """Every measurement in the document, as rows ready for group_takeoff.

        Recomputed from each shape's own geometry and its own page's scale -
        never read back from the printed text. The number on the sheet is a
        rendering; a total has to come from the thing being measured.

        A measurement whose value box was deleted still has its shape, so it
        still produces a row. A measurement with no marker at all (drawn
        before 1.0.15) is included with legacy=True and recomputed at the
        page's CURRENT scale, which may not be the scale it was drawn at -
        the flag is there so the panel can say so rather than quietly folding
        an unknowable number into a total.
        """
        rows = []
        if not self.doc:
            return rows
        for i in range(self.page_count):
            try:
                page = self.doc[i]
                annots = list(page.annots())
            except Exception:
                continue
            scale, unit = self.page_scale(i)
            for a in annots:
                ident = self._measure_of(a)
                if ident:
                    role, _mid, name = ident
                    if role != "m":
                        continue        # the value box, not the measurement
                    legacy = False
                elif legacy_measure_kind((a.info or {}).get("content")):
                    name, legacy = "", True
                else:
                    continue
                geo = self._measure_geometry(a)
                if geo is None:
                    continue
                kind, raw, _centre = geo
                if scale:
                    value = raw * scale if kind == "length" else raw * scale ** 2
                else:
                    # uncalibrated falls back to true PDF inches, exactly as
                    # format_length and format_area do, and page_scale has
                    # already reported the unit as "in" - so these rows can
                    # never merge with a calibrated page's feet
                    value = raw / 72.0 if kind == "length" else raw / (72.0 ** 2)
                try:
                    xref = a.xref
                except Exception:
                    xref = 0
                rows.append({"page": i, "label": name, "kind": kind,
                             "value": value, "unit": unit, "xref": xref,
                             "legacy": legacy})
        return rows

    def refresh_measurement_labels(self, page_index):
        """Rewrite the printed value of every marked measurement on a page.

        Called after a page is recalibrated and after a measurement is moved,
        so the number drawn on the sheet never disagrees with the geometry it
        describes. Annotations with no marker - everything measured before
        this version - are left exactly as they are.

        Returns how many labels changed.
        """
        if not self.doc:
            return 0
        try:
            page = self.doc[page_index]
        except Exception:
            return 0
        scale, unit = self.page_scale(page_index)
        shapes, labels = {}, {}
        for a in page.annots():
            parsed = self._measure_of(a)
            if not parsed:
                continue
            role, mkey, human = parsed
            (shapes if role == "m" else labels)[mkey] = (a, human)
        legacy = 0
        for a in page.annots():
            if self._measure_of(a):
                continue
            if legacy_measure_kind((a.info or {}).get("content")):
                legacy += 1
        changed = 0
        for mkey, (shape, s_human) in shapes.items():
            # the shape is authoritative for the name as well as the geometry:
            # its label box follows it, so a rename can never half-apply
            label = labels.get(mkey, (None, ""))[0]
            geo = self._measure_geometry(shape)
            if geo is None:
                continue
            kind, raw, centre = geo
            if kind == "length":
                text = format_length(raw, scale, unit)
                content = "Distance: " + text
            else:
                text = format_area(raw, scale, unit)
                content = "Area: " + text
            # The label follows the shape, not just the shape's value: dragging
            # a measurement across the page must not leave its number behind.
            shown = self._label_text(text, s_human)
            try:
                fs, want = self._label_rect(page, centre, shown)
            except Exception:
                continue
            try:
                # The shape's own text is corrected whether or not its label
                # still exists: Export Annotation Summary reads it, so a
                # measurement whose label was deleted must not keep exporting
                # a number that is no longer true.
                sinfo = dict(shape.info or {})
                # A marker still sitting in Subject is a 1.0.15/1.0.16
                # measurement: other readers print "JP1|m|3f2a1b9c|" in their
                # comment list for it. Replace it with the human label it
                # carried, even when the number itself has not changed - this
                # is the only pass that walks every measurement, so it is
                # where an old drawing gets cleaned up.
                stale = parse_measure_subject(sinfo.get("subject")) is not None
                if sinfo.get("content") != content or stale:
                    sinfo["content"] = content
                    sinfo["subject"] = s_human
                    shape.set_info(sinfo)
                    shape.update()
                    self._mark_measure(shape, "m", mkey)
                    changed += 1
                if label is None:
                    continue
                linfo = dict(label.info or {})
                l_stale = parse_measure_subject(linfo.get("subject")) is not None
                same_text = linfo.get("content") == shown
                same_name = linfo.get("subject", "") == s_human
                if (same_text and same_name and not l_stale
                        and fitz.Rect(label.rect).round() == want.round()):
                    continue
                label.set_rect(want)
                try:
                    label.update(fontsize=fs)
                except Exception:
                    pass
                linfo["content"] = shown
                linfo["subject"] = s_human
                label.set_info(linfo)
                label.update()
                self._mark_measure(label, "l", mkey)
                changed += 1
            except Exception:
                continue
        if changed:
            self.dirty = True
        return (changed, legacy)

    def measure_distance(self, page_index, p1, p2, label=""):
        """Draw a distance measurement. `label` is the human name for it.

        Note the two senses of the word: `label` is what the user calls this
        thing ("kitchen floor"), `value` is the number drawn on the sheet.
        """
        self._snapshot()
        page = self.doc[page_index]
        a, b = fitz.Point(p1), fitz.Point(p2)
        dist = point_distance((a.x, a.y), (b.x, b.y))
        scale, unit = self.page_scale(page_index)
        value = format_length(dist, scale, unit)
        col = self.measure_color or (0.85, 0.1, 0.1)
        if self.measure_ends in ("open", "arrows"):
            # Heads drawn as geometry, so their size is ours to choose rather
            # than whatever the viewer derives from the line width.
            verts = arrow_polyline_points(
                (a.x, a.y), (b.x, b.y),
                measure_end_size_pts(self.measure_end_size))
            ln = page.add_polyline_annot([fitz.Point(v) for v in verts])
        else:
            ln = page.add_line_annot(a, b)
        ln.set_colors(stroke=col)
        ln.set_border(width=measure_border_width(self.measure_weight))
        if self.measure_ends and self.measure_ends not in ("none", "open",
                                                           "arrows"):
            try:
                ln.set_line_ends(*measure_line_ends(self.measure_ends))
            except Exception:
                pass
        mkey = os.urandom(4).hex()
        info = dict(ln.info or {})
        info["content"] = f"Distance: {value}"
        info["subject"] = label
        ln.set_info(info)
        ln.update()
        self._mark_measure(ln, "m", mkey)
        mid = fitz.Point((a.x + b.x) / 2, (a.y + b.y) / 2)
        self._label(page, mid, value, col, mkey, label)
        self.dirty = True
        return value

    def measure_area(self, page_index, points, label=""):
        """Draw an area measurement. `label` is the human name for it."""
        self._snapshot()
        page = self.doc[page_index]
        pts = [fitz.Point(p) for p in points]
        area = polygon_area([(p.x, p.y) for p in pts])
        scale, unit = self.page_scale(page_index)
        value = format_area(area, scale, unit)
        poly = page.add_polygon_annot(pts)
        col = self.measure_color or (0.1, 0.4, 0.8)
        poly.set_colors(stroke=col, fill=col)
        poly.set_opacity(0.25)
        poly.set_border(width=1.5)
        mkey = os.urandom(4).hex()
        info = dict(poly.info or {})
        info["content"] = f"Area: {value}"
        info["subject"] = label
        poly.set_info(info)
        poly.update()
        self._mark_measure(poly, "m", mkey)
        cx = sum(p.x for p in pts) / len(pts)
        cy = sum(p.y for p in pts) / len(pts)
        self._label(page, fitz.Point(cx, cy), value, col, mkey, label)
        self.dirty = True
        return value

    def _label_text(self, value, name):
        """What a label box prints: the number, with the name above it.

        One place, so a box drawn today and a box rewritten tomorrow read the
        same. An unnamed measurement, or names switched off, prints the number
        alone exactly as before.
        """
        if name and self.show_measure_names:
            return "%s\n%s" % (name, value)
        return value

    def _label_metrics(self, page, text):
        """(fontsize, half-width, half-height) for a label box, sized to the sheet.

        One place, so a label created today and a label rewritten tomorrow are
        the same size. At 9pt and one line this reproduces the original
        48/7-per-character box exactly. Width follows the LONGEST line, so a
        long name never clips the number underneath it.
        """
        fs = label_font_size(page.rect.width, page.rect.height,
                             self.label_scale)
        lines = (text or "").split("\n")
        longest = max((len(ln) for ln in lines), default=0)
        half_w = max(5.3 * fs, 0.78 * fs * longest) / 2
        return fs, half_w, fs * len(lines)

    def _label_rect(self, page, point, text):
        fs, half_w, half_h = self._label_metrics(page, text)
        v = self._to_vis(page, fitz.Point(point))
        return fs, self._to_page(page, fitz.Rect(v.x - half_w, v.y - half_h,
                                                 v.x + half_w, v.y + half_h))

    def _label(self, page, point, text, color, mkey=None, name=""):
        """The box printing a measurement's value. `name` is the human label,
        copied here so BOTH halves read "kitchen floor" in another reader's
        comment list. The shape stays authoritative - refresh_measurement_labels
        pushes the shape's name onto this box, never the other way round."""
        shown = self._label_text(text, name)
        fs, rect = self._label_rect(page, point, shown)
        ft = page.add_freetext_annot(rect, shown, fontsize=fs,
                                     text_color=(1, 1, 1), fill_color=color,
                                     align=1, rotate=page.rotation)
        if name:
            info = dict(ft.info or {})
            info["subject"] = name
            ft.set_info(info)
        ft.update()
        if mkey:
            self._mark_measure(ft, "l", mkey)

    def add_issue_pin(self, page_index, point, text):
        self._snapshot()
        self.pin_counter += 1
        num = self.pin_counter
        page = self.doc[page_index]
        p = fitz.Point(point)
        r = fitz.Rect(p.x - 12, p.y - 12, p.x + 12, p.y + 12)
        circ = page.add_circle_annot(r)
        circ.set_colors(stroke=(0.6, 0.05, 0.05), fill=(0.85, 0.15, 0.15))
        circ.set_border(width=1.5)
        circ.set_info(content=f"Issue #{num}: {text}")
        circ.update()
        v = self._to_vis(page, p)
        ft = page.add_freetext_annot(
            self._to_page(page, fitz.Rect(v.x - 12, v.y - 9, v.x + 12, v.y + 9)), str(num),
            fontsize=11, text_color=(1, 1, 1), align=1, rotate=page.rotation)
        ft.set_info(content=f"Issue #{num}: {text}")
        ft.update()
        self.dirty = True
        return num

    STAMP_COLORS = {
        "APPROVED": (0.13, 0.55, 0.13),
        "COMPLETED": (0.15, 0.4, 0.75),
        "DEFICIENCY": (0.8, 0.15, 0.15),
    }

    def add_stamp(self, page_index, point, text, color):
        self._snapshot()
        page = self.doc[page_index]
        p = self._to_vis(page, fitz.Point(point))
        w = max(90, 13 * len(text))
        rect = self._to_page(page, fitz.Rect(p.x, p.y, p.x + w, p.y + 30))
        ft = page.add_freetext_annot(rect, text, fontsize=15,
                                     text_color=(1, 1, 1), fill_color=color,
                                     align=1, rotate=page.rotation)
        ft.set_info(content=f"Stamp: {text}")
        ft.update()
        self.dirty = True

    def add_photo(self, page_index, point, image_path, width=None):
        """Kept for existing callers: now a movable picture centred on `point`."""
        data = _image_bytes_from_path(image_path)
        if data is None:
            raise ValueError("unreadable image: %s" % image_path)
        return self.add_image_object(page_index, point, data, "Picture", width)

    def annotation_summary(self):
        """List all annotations with page numbers for an export summary."""
        rows = []
        type_names = {
            fitz.PDF_ANNOT_HIGHLIGHT: "Highlight",
            fitz.PDF_ANNOT_INK: "Pen",
            fitz.PDF_ANNOT_TEXT: "Note",
            fitz.PDF_ANNOT_SQUARE: "Rectangle",
            fitz.PDF_ANNOT_CIRCLE: "Circle / Pin",
            fitz.PDF_ANNOT_LINE: "Measurement (line)",
            fitz.PDF_ANNOT_POLYGON: "Measurement (area)",
            fitz.PDF_ANNOT_FREE_TEXT: "Label / Stamp",
        }
        for i in range(self.page_count):
            for a in self.doc[i].annots() or []:
                t = a.type[0]
                name = type_names.get(t, a.type[1])
                content = (a.info.get("content") or "").strip()
                r = a.rect
                rows.append({
                    "page": i + 1,
                    "type": name,
                    "detail": content,
                    "location": f"({r.x0:.0f},{r.y0:.0f})",
                })
        return rows

    def _reopen(self, path):
        """Re-read the document from `path`, so later saves can be incremental."""
        try:
            self.doc.close()
        except Exception:
            pass
        self.doc = fitz.open(path)
        pw = getattr(self, "_password", None)
        if self.doc.needs_pass and pw:
            self.doc.authenticate(pw)

    def save(self, path=None):
        self._flush_takeoff_meta()
        if path and path != self.path:
            self.doc.save(path)
            self.path = path
            self._reopen(path)
        else:
            try:
                # quick: append only the changes to the file
                self.doc.save(self.path, incremental=True,
                              encryption=fitz.PDF_ENCRYPT_KEEP)
            except Exception:
                # MuPDF only appends to the very file the document was opened
                # from - not after Save As, an edited copy, or Undo (which reloads
                # from memory). Write a complete copy beside it and swap it in.
                tmp = self.path + ".justpages-saving"
                self.doc.save(tmp, garbage=1, encryption=fitz.PDF_ENCRYPT_KEEP)
                try:
                    self.doc.close()        # Windows won't replace a file still open
                except Exception:
                    pass
                try:
                    os.replace(tmp, self.path)
                except OSError as e:
                    self.doc = fitz.open(tmp)     # keep working from the saved copy
                    raise OSError(
                        "Couldn't replace %s (is it open in another program?). "
                        "Your changes are saved in %s." % (self.path, tmp)) from e
                self._reopen(self.path)
        self.dirty = False
        # The work is in the reader's own file now, so the recovery copy has
        # nothing left to protect. Reached only on SUCCESS: every failure above
        # raises, the document stays dirty, and its copy stays exactly where it
        # is - which is the whole point, because at that moment it may be the
        # only place those changes exist.
        self.drop_recovery()


# ---------------------------------------------------------------------------
# Page canvas
# ---------------------------------------------------------------------------
def _colour_button(rgb, title, parent=None):
    """A swatch button that picks a colour; the choice is in .property('rgb')."""
    b = QPushButton(parent)

    def paint(val):
        r, g, bb = [int(round(max(0.0, min(1.0, x)) * 255)) for x in val]
        b.setStyleSheet("background: rgb(%d,%d,%d); min-height: 20px; "
                        "border: 1px solid #8996a3;" % (r, g, bb))
        b.setProperty("rgb", list(val))

    def pick():
        cur = b.property("rgb") or [0, 0, 0]
        c = QColorDialog.getColor(QColor.fromRgbF(*cur), b.window(), title)
        if c.isValid():
            paint((c.redF(), c.greenF(), c.blueF()))
    paint(rgb)
    b.clicked.connect(pick)
    return b


class PageScope(QWidget):
    """All pages / this page / a page range, for the page-tool dialogs."""

    def __init__(self, page_count, current, parent=None, default="all"):
        super().__init__(parent)
        self.page_count = page_count
        self.current = current
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.combo = QComboBox()
        self.combo.addItem("All pages", "all")
        self.combo.addItem("This page (%d)" % (current + 1), "this")
        self.combo.addItem("Pages:", "range")
        self.range = QLineEdit()
        self.range.setPlaceholderText("e.g. 1-3, 5")
        self.range.setEnabled(False)
        lay.addWidget(self.combo)
        lay.addWidget(self.range, 1)
        self.combo.currentIndexChanged.connect(
            lambda i: self.range.setEnabled(self.combo.itemData(i) == "range"))
        self.combo.setCurrentIndex(max(0, self.combo.findData(default)))

    def indices(self):
        mode = self.combo.currentData()
        if mode == "all":
            return list(range(self.page_count))
        if mode == "this":
            return [self.current]
        return parse_page_range(self.range.text(), self.page_count)


class CropDialog(QDialog):
    def __init__(self, parent, page_count, current):
        super().__init__(parent)
        self.setWindowTitle("Crop Pages")
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Crop to the box you drew on:"))
        self.scope = PageScope(page_count, current, default="this")
        lay.addWidget(self.scope)
        note = QLabel("Other pages get the same margins. Cropping hides the edges - "
                      "what is outside the box is still in the file. To remove "
                      "something for good, use Redact.")
        note.setWordWrap(True)
        lay.addWidget(note)
        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.button(QDialogButtonBox.Ok).setText("Crop")
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        lay.addWidget(btns)


class HeaderFooterDialog(QDialog):
    """Headers, footers, page numbers and Bates numbers."""

    TOKENS = [("Page number", "{page}"), ("Total pages", "{pages}"),
              ("Date", "{date}"), ("File name", "{file}"), ("Bates number", "{bates}")]

    def __init__(self, parent, page_count, current, filename, date):
        super().__init__(parent)
        self.setWindowTitle("Headers, Footers & Page Numbers")
        self.filename, self.date = filename, date
        lay = QVBoxLayout(self)
        grid = QFormLayout()
        lay.addLayout(grid)
        self.edits = {}
        self._last = None
        for key, label in (("hl", "Header left:"), ("hc", "Header centre:"),
                           ("hr", "Header right:"), ("fl", "Footer left:"),
                           ("fc", "Footer centre:"), ("fr", "Footer right:")):
            e = QLineEdit()
            e.installEventFilter(self)
            e.textChanged.connect(self._preview)
            self.edits[key] = e
            grid.addRow(label, e)
        self.edits["fc"].setText("Page {page} of {pages}")
        self._last = self.edits["fc"]
        trow = QHBoxLayout()
        trow.addWidget(QLabel("Insert:"))
        for label, tok in self.TOKENS:
            b = QPushButton(label)
            b.setAutoDefault(False)
            b.clicked.connect(lambda checked=False, t=tok: self._insert(t))
            trow.addWidget(b)
        lay.addLayout(trow)

        opt = QFormLayout()
        lay.addLayout(opt)
        brow = QHBoxLayout()
        self.bates_prefix = QLineEdit()
        self.bates_prefix.setPlaceholderText("prefix, e.g. JNJ")
        self.bates_start = QSpinBox()
        self.bates_start.setRange(0, 999999999)
        self.bates_start.setValue(1)
        self.bates_digits = QSpinBox()
        self.bates_digits.setRange(1, 12)
        self.bates_digits.setValue(6)
        for w, t in ((self.bates_prefix, None), (QLabel("start"), None), (self.bates_start, None),
                     (QLabel("digits"), None), (self.bates_digits, None)):
            brow.addWidget(w)
        for w in (self.bates_prefix, self.bates_start, self.bates_digits):
            (w.textChanged if isinstance(w, QLineEdit) else w.valueChanged).connect(self._preview)
        opt.addRow("Bates number:", brow)
        self.first = QSpinBox()
        self.first.setRange(0, 99999)
        self.first.setValue(1)
        self.first.valueChanged.connect(self._preview)
        opt.addRow("First page number:", self.first)
        frow = QHBoxLayout()
        self.font = QComboBox()
        for label, code in TEXT_FONTS:
            self.font.addItem(label, code)
        self.size = QSpinBox()
        self.size.setRange(6, 36)
        self.size.setValue(10)
        self.colour = _colour_button((0, 0, 0), "Text colour")
        frow.addWidget(self.font)
        frow.addWidget(self.size)
        frow.addWidget(self.colour)
        opt.addRow("Font:", frow)
        self.margin = QDoubleSpinBox()
        self.margin.setRange(0.1, 3.0)
        self.margin.setSingleStep(0.1)
        self.margin.setValue(0.5)
        self.margin.setSuffix(" in")
        opt.addRow("Distance from edge:", self.margin)
        self.scope = PageScope(page_count, current)
        opt.addRow("Apply to:", self.scope)
        self.skip_first = QCheckBox("Leave the first page out (a cover page)")
        opt.addRow(self.skip_first)
        self.preview = QLabel()
        self.preview.setWordWrap(True)
        lay.addWidget(self.preview)
        note = QLabel("This is written into the pages themselves. Undo takes it back "
                      "until you close the document.")
        note.setWordWrap(True)
        lay.addWidget(note)
        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.button(QDialogButtonBox.Ok).setText("Add")
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        lay.addWidget(btns)
        self._preview()

    def eventFilter(self, obj, ev):
        if ev.type() == QEvent.FocusIn and obj in self.edits.values():
            self._last = obj
        return super().eventFilter(obj, ev)

    def _insert(self, tok):
        e = self._last or self.edits["fc"]
        e.insert(tok)
        e.setFocus()

    def spec(self):
        idx = self.scope.indices()
        if self.skip_first.isChecked() and idx and idx[0] == 0:
            idx = idx[1:]
        return {
            "indices": idx,
            "slots": {k: e.text() for k, e in self.edits.items()},
            "fontname": self.font.currentData(),
            "fontsize": float(self.size.value()),
            "color": tuple(self.colour.property("rgb")),
            "margin": self.margin.value() * 72.0,
            "first_number": self.first.value(),
            "bates": (self.bates_prefix.text(), self.bates_start.value(),
                      self.bates_digits.value()),
        }

    def _preview(self, *args):
        if not hasattr(self, "preview"):
            return                      # still being built
        s = self.spec()
        n = len(s["indices"])
        vals = {"page": s["first_number"], "pages": s["first_number"] - 1 + n,
                "date": self.date, "file": self.filename,
                "bates": "%s%s" % (s["bates"][0],
                                   str(s["bates"][1]).zfill(s["bates"][2]))}
        parts = []
        for k, label in (("hl", "header left"), ("hc", "header centre"),
                         ("hr", "header right"), ("fl", "footer left"),
                         ("fc", "footer centre"), ("fr", "footer right")):
            t = s["slots"][k].strip()
            if t:
                parts.append("%s: \"%s\"" % (label, PdfDocument.fill_tokens(t, vals)))
        self.preview.setText("First page will show - " + ("; ".join(parts) or "nothing"))


class WatermarkDialog(QDialog):
    FONTS = [("Helvetica Bold", "hebo"), ("Times Bold", "tibo"), ("Courier Bold", "cobo")]

    def __init__(self, parent, page_count, current):
        super().__init__(parent)
        self.setWindowTitle("Watermark")
        lay = QVBoxLayout(self)
        form = QFormLayout()
        lay.addLayout(form)
        self.text = QLineEdit("CONFIDENTIAL")
        form.addRow("Text:", self.text)
        self.font = QComboBox()
        for label, code in self.FONTS:
            self.font.addItem(label, code)
        form.addRow("Font:", self.font)
        srow = QHBoxLayout()
        self.fit = QCheckBox("Fit across the page")
        self.fit.setChecked(True)
        self.size = QSpinBox()
        self.size.setRange(8, 300)
        self.size.setValue(72)
        self.size.setEnabled(False)
        self.fit.toggled.connect(lambda on: self.size.setEnabled(not on))
        srow.addWidget(self.fit)
        srow.addWidget(self.size)
        form.addRow("Size:", srow)
        self.colour = _colour_button((0.55, 0.55, 0.55), "Watermark colour")
        form.addRow("Colour:", self.colour)
        self.opacity = QSpinBox()
        self.opacity.setRange(5, 100)
        self.opacity.setValue(25)
        self.opacity.setSuffix(" %")
        form.addRow("Opacity:", self.opacity)
        self.angle = QComboBox()
        self.angle.addItem("Diagonal", True)
        self.angle.addItem("Across", False)
        form.addRow("Direction:", self.angle)
        self.layer = QComboBox()
        self.layer.addItem("On top of the page", False)
        self.layer.addItem("Behind the page content", True)
        form.addRow("Layer:", self.layer)
        self.scope = PageScope(page_count, current)
        form.addRow("Apply to:", self.scope)
        note = QLabel("\"Behind\" can't be seen on scanned pages - a scan covers the "
                      "whole page. The watermark is written into the pages; Undo takes it "
                      "back until you close the document.")
        note.setWordWrap(True)
        lay.addWidget(note)
        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.button(QDialogButtonBox.Ok).setText("Add")
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        lay.addWidget(btns)

    def spec(self):
        return {"indices": self.scope.indices(), "text": self.text.text().strip(),
                "fontname": self.font.currentData(),
                "fontsize": None if self.fit.isChecked() else float(self.size.value()),
                "color": tuple(self.colour.property("rgb")),
                "opacity": self.opacity.value() / 100.0,
                "diagonal": bool(self.angle.currentData()),
                "behind": bool(self.layer.currentData())}


class FindReplaceDialog(QDialog):
    """Find and replace words that are part of the page."""

    def __init__(self, window):
        super().__init__(window)
        self.win = window
        self.setWindowTitle("Find and Replace")
        self.setModal(False)
        self.matches, self.pos, self._key = [], -1, None
        lay = QVBoxLayout(self)
        form = QFormLayout()
        lay.addLayout(form)
        self.find = QLineEdit()
        self.repl = QLineEdit()
        form.addRow("Find:", self.find)
        form.addRow("Replace with:", self.repl)
        self.case = QCheckBox("Match case")
        self.whole = QCheckBox("Whole words only")
        row = QHBoxLayout()
        row.addWidget(self.case)
        row.addWidget(self.whole)
        row.addStretch(1)
        lay.addLayout(row)
        self.info = QLabel(" ")
        self.info.setWordWrap(True)
        lay.addWidget(self.info)
        btns = QHBoxLayout()
        for label, slot in (("Find Next", self.find_next), ("Replace", self.replace_one),
                            ("Replace All", self.replace_all), ("Close", self.close)):
            b = QPushButton(label)
            b.setAutoDefault(label == "Find Next")
            b.clicked.connect(slot)
            btns.addWidget(b)
        lay.addLayout(btns)
        note = QLabel("Works on text that is part of the page, one line at a time. Words "
                      "split across two lines aren't found. The original font is kept "
                      "when the document or this computer has it.")
        note.setWordWrap(True)
        lay.addWidget(note)
        for w in (self.find, self.case, self.whole):
            (w.textChanged if isinstance(w, QLineEdit) else w.toggled).connect(self._reset)

    def _reset(self, *args):
        self.matches, self.pos, self._key = [], -1, None
        v = self.win.current_view()
        if v:
            v.clear_find_match()

    def _view(self):
        v = self.win.current_view()
        if not v or not v.doc.doc:
            self.info.setText("Open a document first.")
            return None
        return v

    def _search(self, v):
        key = (id(v), self.find.text(), self.case.isChecked(), self.whole.isChecked(),
               len(v.doc._undo))
        if key != self._key:
            self.matches = v.doc.find_text(self.find.text(), self.case.isChecked(),
                                           self.whole.isChecked())
            self._key = key
            # start from the page being read
            cur = v.current_page()
            self.pos = next((i - 1 for i, m in enumerate(self.matches) if m[0] >= cur),
                            len(self.matches) - 1)
        return self.matches

    def find_next(self):
        v = self._view()
        if v is None or not self.find.text():
            return
        ms = self._search(v)
        if not ms:
            v.clear_find_match()
            self.info.setText("Not found.")
            return
        self.pos = (self.pos + 1) % len(ms)
        m = ms[self.pos]
        v.show_find_match(m[0], m[5])
        self.info.setText("Match %d of %d, on page %d." % (self.pos + 1, len(ms), m[0] + 1))

    def replace_one(self):
        v = self._view()
        if v is None or not self.find.text():
            return
        ms = self._search(v)
        if not ms:
            self.info.setText("Not found.")
            return
        if not (0 <= self.pos < len(ms)):
            self.find_next()
            return
        m = ms[self.pos]
        rep = v.doc.replace_matches(m[0], [m], self.repl.text())
        v.clear_find_match()
        v._rerender_page(m[0])
        v.documentChanged.emit()
        self.win._update_undo_action()
        self._key = None
        # carry on from the same place: the next match is now at the same index
        ms = self._search(v)
        self.pos = next((i - 1 for i, n in enumerate(ms)
                         if (n[0], n[1], n[2], n[3]) > (m[0], m[1], m[2], m[3])),
                        len(ms) - 1)
        done = self._describe(rep)
        if ms:
            self.find_next()                # shows the next one
            self.info.setText(done + " Next: " + self.info.text())
        else:
            self.info.setText(done + " No more matches.")

    def replace_all(self):
        v = self._view()
        if v is None or not self.find.text():
            return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            rep = v.doc.replace_all(self.find.text(), self.repl.text(),
                                    self.case.isChecked(), self.whole.isChecked())
        finally:
            QApplication.restoreOverrideCursor()
        v.clear_find_match()
        if rep["replaced"]:
            page = v.current_page()
            v.relayout()
            v.goto_page(page)
            v.documentChanged.emit()
            self.win._update_undo_action()
            self.win._load_thumbnails()
        self._reset()
        self.info.setText(self._describe(rep, all_pages=True))

    @staticmethod
    def _describe(rep, all_pages=False):
        n = rep["replaced"]
        if not n:
            return "Nothing replaced." + (" %d match(es) were in slanted text and "
                                          "were left alone." % rep["skipped"]
                                          if rep["skipped"] else "")
        parts = ["Replaced %d." % n]
        k = rep["kinds"]
        if k.get("original"):
            parts.append("Kept the document's font in %d place(s)." % k["original"])
        if k.get("system"):
            parts.append("Used a font from this computer in %d place(s)." % k["system"])
        if k.get("standard"):
            parts.append("Used a standard font in %d place(s) (the original isn't "
                         "available)." % k["standard"])
        if rep["grew"]:
            parts.append("%d line(s) got longer - check they don't run into anything."
                         % rep["grew"])
        if rep["skipped"]:
            parts.append("%d in slanted text left alone." % rep["skipped"])
        return " ".join(parts)


class LinkDialog(QDialog):
    """Where a link goes: a web address, a page in this document, or an email."""

    def __init__(self, parent, page_count, current=None):
        super().__init__(parent)
        self.setWindowTitle("Edit Link" if current else "Add Link")
        self.deleted = False
        lay = QVBoxLayout(self)
        form = QFormLayout()
        lay.addLayout(form)
        self.r_web = QRadioButton("Web address")
        self.r_page = QRadioButton("Page in this document")
        self.r_mail = QRadioButton("Email address")
        grp = QButtonGroup(self)
        for r in (self.r_web, self.r_page, self.r_mail):
            grp.addButton(r)
        self.web = QLineEdit()
        self.web.setPlaceholderText("https://")
        self.page = QSpinBox()
        self.page.setRange(1, max(1, page_count))
        self.mail = QLineEdit()
        self.mail.setPlaceholderText("name@example.com")
        form.addRow(self.r_web, self.web)
        form.addRow(self.r_page, self.page)
        form.addRow(self.r_mail, self.mail)
        self.r_web.setChecked(True)
        if current:
            uri = current.get("uri") or ""
            if current.get("kind") == fitz.LINK_GOTO:
                self.r_page.setChecked(True)
                self.page.setValue(int(current.get("page", 0)) + 1)
            elif uri.lower().startswith("mailto:"):
                self.r_mail.setChecked(True)
                self.mail.setText(uri[7:])
            else:
                self.web.setText(uri)
        self.web.textEdited.connect(lambda _t: self.r_web.setChecked(True))
        self.page.valueChanged.connect(lambda _v: self.r_page.setChecked(True))
        self.mail.textEdited.connect(lambda _t: self.r_mail.setChecked(True))
        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        if current:
            db = btns.addButton("Delete Link", QDialogButtonBox.DestructiveRole)
            db.clicked.connect(self._delete)
        btns.accepted.connect(self._ok)
        btns.rejected.connect(self.reject)
        lay.addWidget(btns)

    def _delete(self):
        self.deleted = True
        self.accept()

    def _ok(self):
        if self.r_web.isChecked() and not self.web.text().strip():
            return
        if self.r_mail.isChecked() and "@" not in self.mail.text():
            return
        self.accept()

    def result_link(self):
        """(kind, target): ("uri", "https://...") or ("page", zero_based_index)."""
        if self.r_page.isChecked():
            return "page", self.page.value() - 1
        if self.r_mail.isChecked():
            return "uri", "mailto:" + self.mail.text().strip()
        url = self.web.text().strip()
        if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", url):
            url = "https://" + url
        return "uri", url


class CropCanvas(QWidget):
    """Shows a picture; drag a box on it to choose what to keep."""

    def __init__(self, image, parent=None):
        super().__init__(parent)
        self.pix = QPixmap.fromImage(image)
        self.setMinimumSize(360, 260)
        self.sel = QRectF(0, 0, 1, 1)       # fractions of the picture
        self._start = None
        self.setCursor(Qt.CrossCursor)

    def _img_rect(self):
        if self.pix.isNull():
            return QRectF()
        s = min(self.width() / self.pix.width(), self.height() / self.pix.height())
        w, h = self.pix.width() * s, self.pix.height() * s
        return QRectF((self.width() - w) / 2, (self.height() - h) / 2, w, h)

    def _frac(self, pos):
        r = self._img_rect()
        return QPointF(min(1, max(0, (pos.x() - r.x()) / r.width())),
                       min(1, max(0, (pos.y() - r.y()) / r.height())))

    def mousePressEvent(self, ev):
        self._start = self._frac(ev.position())

    def mouseMoveEvent(self, ev):
        if self._start is not None:
            self.sel = QRectF(self._start, self._frac(ev.position())).normalized()
            self.update()

    def mouseReleaseEvent(self, ev):
        self._start = None
        if self.sel.width() < 0.02 or self.sel.height() < 0.02:
            self.sel = QRectF(0, 0, 1, 1)
            self.update()

    def paintEvent(self, ev):
        p = QPainter(self)
        r = self._img_rect()
        p.drawPixmap(r.toRect(), self.pix)
        s = QRectF(r.x() + self.sel.x() * r.width(), r.y() + self.sel.y() * r.height(),
                   self.sel.width() * r.width(), self.sel.height() * r.height())
        shade = QColor(0, 0, 0, 120)
        p.fillRect(QRectF(r.left(), r.top(), r.width(), s.top() - r.top()), shade)
        p.fillRect(QRectF(r.left(), s.bottom(), r.width(), r.bottom() - s.bottom()), shade)
        p.fillRect(QRectF(r.left(), s.top(), s.left() - r.left(), s.height()), shade)
        p.fillRect(QRectF(s.right(), s.top(), r.right() - s.right(), s.height()), shade)
        p.setPen(QPen(QColor(51, 144, 255), 2, Qt.DashLine))
        p.drawRect(s)
        p.end()


class CropImageDialog(QDialog):
    def __init__(self, parent, image):
        super().__init__(parent)
        self.setWindowTitle("Crop Picture")
        self.resize(640, 520)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Drag a box around the part to keep."))
        self.canvas = CropCanvas(image)
        lay.addWidget(self.canvas, 1)
        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.button(QDialogButtonBox.Ok).setText("Crop")
        reset = btns.addButton("Reset", QDialogButtonBox.ResetRole)
        reset.clicked.connect(self._reset)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        lay.addWidget(btns)

    def _reset(self):
        self.canvas.sel = QRectF(0, 0, 1, 1)
        self.canvas.update()

    def fracs(self):
        s = self.canvas.sel
        return (s.left(), s.top(), s.right(), s.bottom())


class SignaturePad(QWidget):
    """Draw a signature with the mouse, a pen or a finger."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(440, 170)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet("background: white; border: 1px solid #8996a3;")
        self.setCursor(Qt.CrossCursor)
        self.strokes = []
        self._cur = None
        self.ink = QColor(20, 30, 90)

    def clear(self):
        self.strokes = []
        self.update()

    def is_empty(self):
        return not self.strokes

    def mousePressEvent(self, ev):
        if ev.button() == Qt.LeftButton:
            self._cur = [QPointF(ev.position())]
            self.strokes.append(self._cur)
            self.update()

    def mouseMoveEvent(self, ev):
        if self._cur is not None:
            self._cur.append(QPointF(ev.position()))
            self.update()

    def mouseReleaseEvent(self, ev):
        self._cur = None

    def _paint(self, p, scale=1.0):
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setPen(QPen(self.ink, 2.4 * scale, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        for st in self.strokes:
            if len(st) == 1:
                p.drawPoint(st[0] * scale)
                continue
            path = QPainterPath(st[0] * scale)
            for pt in st[1:]:
                path.lineTo(pt * scale)
            p.drawPath(path)

    def paintEvent(self, ev):
        super().paintEvent(ev)
        p = QPainter(self)
        self._paint(p)
        p.end()

    def to_image(self):
        """The drawing, trimmed to its ink, at 3x, on a transparent background."""
        pts = [pt for st in self.strokes for pt in st]
        if not pts:
            return None
        pad, scale = 6.0, 3.0
        x0 = min(pt.x() for pt in pts) - pad
        y0 = min(pt.y() for pt in pts) - pad
        w = max(pt.x() for pt in pts) - x0 + pad
        h = max(pt.y() for pt in pts) - y0 + pad
        img = QImage(max(1, int(w * scale)), max(1, int(h * scale)), QImage.Format_ARGB32)
        img.fill(Qt.transparent)
        p = QPainter(img)
        p.translate(-x0 * scale, -y0 * scale)
        self._paint(p, scale)
        p.end()
        return img


class SignatureDialog(QDialog):
    """Create the signature the Signature tool places. Saved as a PNG in
    JustPages' own settings folder on this computer; nothing is sent anywhere."""

    SCRIPT_FONTS = ("Segoe Script", "Lucida Handwriting", "Ink Free",
                    "Brush Script MT", "Segoe Print")

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Create Signature")
        lay = QVBoxLayout(self)
        self.tabs = QTabWidget()
        lay.addWidget(self.tabs)

        dw = QWidget()
        dl = QVBoxLayout(dw)
        self.pad = SignaturePad()
        dl.addWidget(self.pad)
        row = QHBoxLayout()
        row.addWidget(QLabel("Sign in the box above."))
        row.addStretch(1)
        clr = QPushButton("Clear")
        clr.clicked.connect(self.pad.clear)
        row.addWidget(clr)
        dl.addLayout(row)
        self.tabs.addTab(dw, "Draw")

        tw = QWidget()
        tl = QFormLayout(tw)
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Your name")
        self.font_combo = QComboBox()
        fams = set(QFontDatabase.families())
        for fam in self.SCRIPT_FONTS:
            if fam in fams:
                self.font_combo.addItem(fam)
        if self.font_combo.count() == 0:
            self.font_combo.addItem(QApplication.font().family())
        self.preview = QLabel()
        self.preview.setMinimumHeight(90)
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setStyleSheet("background: white; color: #141e5a; "
                                   "border: 1px solid #8996a3;")
        tl.addRow("Name:", self.name_edit)
        tl.addRow("Style:", self.font_combo)
        tl.addRow(self.preview)
        self.name_edit.textChanged.connect(self._update_preview)
        self.font_combo.currentIndexChanged.connect(self._update_preview)
        self.tabs.addTab(tw, "Type")

        iw = QWidget()
        il = QVBoxLayout(iw)
        self.import_path = None
        self.import_label = QLabel("Choose a photo or scan of your signature.")
        self.import_label.setWordWrap(True)
        pick = QPushButton("Choose Picture…")
        pick.clicked.connect(self._choose_import)
        self.whiten = QCheckBox("Make the white background see-through")
        self.whiten.setChecked(True)
        self.import_preview = QLabel()
        self.import_preview.setAlignment(Qt.AlignCenter)
        self.import_preview.setMinimumHeight(90)
        il.addWidget(self.import_label)
        il.addWidget(pick)
        il.addWidget(self.whiten)
        il.addWidget(self.import_preview)
        il.addStretch(1)
        self.tabs.addTab(iw, "Import")

        note = QLabel("Saved on this computer only.")
        note.setWordWrap(True)
        lay.addWidget(note)
        btns = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        btns.accepted.connect(self._save)
        btns.rejected.connect(self.reject)
        lay.addWidget(btns)
        self._update_preview()

    def _update_preview(self):
        f = QFont(self.font_combo.currentText())
        f.setPointSize(28)
        self.preview.setFont(f)
        self.preview.setText(self.name_edit.text())

    def _typed_image(self):
        text = self.name_edit.text().strip()
        if not text:
            return None
        f = QFont(self.font_combo.currentText())
        f.setPixelSize(120)
        fm = QFontMetrics(f)
        w = fm.horizontalAdvance(text) + 60
        h = fm.height() + 40
        img = QImage(w, h, QImage.Format_ARGB32)
        img.fill(Qt.transparent)
        p = QPainter(img)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.TextAntialiasing, True)
        p.setFont(f)
        p.setPen(QColor(20, 30, 90))
        p.drawText(QRectF(0, 0, w, h), Qt.AlignCenter, text)
        p.end()
        return img

    def _choose_import(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Choose your signature", "",
            "Images (*.png *.jpg *.jpeg *.bmp *.gif *.tif *.tiff *.webp)")
        if not path:
            return
        self.import_path = path
        self.import_label.setText(os.path.basename(path))
        pm = QPixmap(path)
        if not pm.isNull():
            self.import_preview.setPixmap(
                pm.scaled(380, 120, Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def _imported_png(self):
        if not self.import_path:
            return None
        img = QImage(self.import_path)
        if img.isNull():
            return None
        if img.width() > 1600:
            img = img.scaledToWidth(1600, Qt.SmoothTransformation)
        png = _qimage_png_bytes(img)
        return _whiten_png(png) if self.whiten.isChecked() else png

    def _save(self):
        i = self.tabs.currentIndex()
        png = None
        if i == 0:
            img = self.pad.to_image()
            png = _qimage_png_bytes(img) if img is not None else None
        elif i == 1:
            img = self._typed_image()
            png = _qimage_png_bytes(img) if img is not None else None
        else:
            png = self._imported_png()
        if not png:
            QMessageBox.information(self, "Create Signature",
                                    "Draw, type or choose your signature first.")
            return
        try:
            with open(_signature_path(), "wb") as f:
                f.write(png)
        except OSError as e:
            QMessageBox.warning(self, "Create Signature",
                                "Couldn't save the signature: %s" % e)
            return
        self.accept()


class CombineDialog(QDialog):
    """Pick the files to combine and put them in order."""

    FILTER = ("PDFs and pictures (*.pdf *.png *.jpg *.jpeg *.bmp *.gif *.tif *.tiff "
              "*.webp *.xps *.epub);;All files (*.*)")

    def __init__(self, parent=None, start=()):
        """start: [(label, item)] where item is a path or an open PdfDocument."""
        super().__init__(parent)
        self.setWindowTitle("Combine Files")
        self.resize(560, 400)
        lay = QVBoxLayout(self)
        intro = QLabel("Everything open in this window is listed. Add more files, "
                       "take out what you don't want, and drag to put them in order. "
                       "Open documents are combined exactly as they are now, "
                       "including changes you haven't saved.")
        intro.setWordWrap(True)
        lay.addWidget(intro)
        self.list = QListWidget()
        self.list.setDragDropMode(QAbstractItemView.InternalMove)
        lay.addWidget(self.list, 1)
        row = QHBoxLayout()
        for label, slot in (("Add Files…", self._add), ("Move Up", lambda: self._move(-1)),
                            ("Move Down", lambda: self._move(1)), ("Remove", self._remove)):
            b = QPushButton(label)
            b.clicked.connect(slot)
            row.addWidget(b)
        lay.addLayout(row)
        self.btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.btns.button(QDialogButtonBox.Ok).setText("Combine…")
        self.btns.accepted.connect(self.accept)
        self.btns.rejected.connect(self.reject)
        lay.addWidget(self.btns)
        self.list.model().rowsInserted.connect(self._refresh)
        self.list.model().rowsRemoved.connect(self._refresh)
        self._items = {}            # list row id -> path or open PdfDocument
        self._next_id = 0
        for label, item in start:
            self._append(label, item)
        self._refresh()

    def _append(self, label, item):
        it = QListWidgetItem(label)
        it.setToolTip(item if isinstance(item, str) else (item.path or label))
        self._next_id += 1
        self._items[self._next_id] = item
        it.setData(Qt.UserRole, self._next_id)
        self.list.addItem(it)

    def _add(self, *args):
        paths, _ = QFileDialog.getOpenFileNames(self, "Add files", "", self.FILTER)
        for p in paths:
            self._append(os.path.basename(p), p)

    def _move(self, delta):
        r = self.list.currentRow()
        n = r + delta
        if r < 0 or not (0 <= n < self.list.count()):
            return
        it = self.list.takeItem(r)
        self.list.insertItem(n, it)
        self.list.setCurrentRow(n)

    def _remove(self, *args):
        r = self.list.currentRow()
        if r >= 0:
            self.list.takeItem(r)

    def _refresh(self, *args):
        self.btns.button(QDialogButtonBox.Ok).setEnabled(self.list.count() >= 2)

    def items(self):
        return [self._items[self.list.item(i).data(Qt.UserRole)]
                for i in range(self.list.count())]


class PageView(QGraphicsView):
    """Scrollable canvas showing all pages stacked vertically.

    Supports zoom and a 'highlight' rubber-band tool that maps screen
    coordinates back to page/PDF coordinates.
    """
    pageChanged = Signal(int)      # emitted with the top-most visible page index
    documentChanged = Signal()     # emitted after an in-view mutation (e.g. highlight)
    objectSelected = Signal(object)  # object_info() dict of the selected object, or None
    requestTool = Signal(str)        # ask the window to switch tool (e.g. to "select")

    def __init__(self):
        super().__init__()
        self.setScene(QGraphicsScene(self))
        self.setRenderHint(QPainter.SmoothPixmapTransform)
        self.setAlignment(Qt.AlignHCenter | Qt.AlignTop)
        self.setBackgroundBrush(QColor(228, 230, 234))
        self.doc = None
        self.zoom = 1.0
        self.page_items = []       # QGraphicsPixmapItem per page
        self.page_tops = []        # y offset of each page in scene coords
        self._shown = None         # (page, scroll value) from show_page()
        self.tool = None           # None (pan) | highlight | pen | note | rect | oval | delete
        self.annot_color = (1, 0, 0)   # RGB floats 0–1 for new annotations
        self.annot_width = 1.5
        self._rubber = None
        self._rubber_origin = None
        self._last_selection = ""   # text of the last Select-Text drag (for Ctrl+C)
        # word-flow text selection (Select Text without Alt)
        self._selecting = False     # a flow-selection drag is in progress
        self._sel_anchor = None     # (page_idx, word_index) where the drag started
        self._sel_focus = None      # (page_idx, word_index) under the cursor now
        self._sel_items = []        # the blue bands drawn over the selected words
        self._words_cache = {}      # page_idx -> doc.page_words(), cleared on relayout
        # movable objects (Select Objects / Add Text / pictures / signatures)
        self._obj = None            # object_info() of the selected object
        self._obj_items = []        # its dashed frame and resize handles
        self._obj_drag = None       # an active move or resize
        self._text_editor = None    # inline editor while a text box is being typed
        self.text_style = {"fontname": "helv", "fontsize": 12.0,
                           "text_color": (0.0, 0.0, 0.0)}
        self.setAcceptDrops(True)
        self.viewport().setAcceptDrops(True)
        self._links_cache = {}      # page_idx -> page_links(), cleared with the page
        self._link_items = []       # outlines drawn while the Link tool is on
        self._pan_press = None      # where a Pan-mode click began (to follow links)
        self._link_hover = False
        self._ink_points = None    # active freehand stroke (PDF points)
        self._ink_page = None
        self._ink_item = None
        self.search_hits = []      # per-tab search state
        self.search_pos = -1
        # accessibility
        self.invert = False        # invert page colours at display (file unchanged)
        self.focus_ruler = False   # dim everything except the line under the cursor
        self.magnifier = False     # loupe following the cursor
        self._cursor_pos = None
        # construction tools
        self._line_item = None
        self._line_origin = None
        self._pending = None        # a calibrate/measure line awaiting confirmation
        self._pending_items = []    # its endpoint handles
        self._pending_drag = None   # "origin" or "end" while a handle is dragged
        self._area_pts = []
        self._area_items = []
        self._area_preview = None
        self._area_page = None
        self.stamp_spec = ("APPROVED", (0.13, 0.55, 0.13))
        self.setMouseTracking(True)
        self.viewport().setMouseTracking(True)
        self.verticalScrollBar().valueChanged.connect(self._emit_current_page)

    def set_document(self, doc):
        self.doc = doc
        self.relayout()

    def _dpr(self):
        """Device pixel ratio of the screen this view is on (1.0 at 100% scaling)."""
        try:
            return float(self.devicePixelRatioF()) or 1.0
        except Exception:
            return 1.0

    def _page_pixmap(self, index):
        """Rendered page pixmap, inverted if invert mode is on (display only).

        Rasterised at zoom x the device pixel ratio, so a display running at 125%
        or 150% gets real pixels instead of a 72-dpi bitmap stretched to fit. The
        ratio is stamped on the pixmap, so Qt keeps laying the page out in logical
        units and every scene<->PDF mapping below still works off self.zoom alone.
        """
        dpr = self._dpr()
        pix = self.doc.render_page(index, self.zoom * dpr)
        if self.invert:
            img = pix.toImage()
            img.invertPixels()
            pix = QPixmap.fromImage(img)
        pix.setDevicePixelRatio(dpr)
        return pix

    def _measure_qcolor(self, fallback):
        """Colour for a measurement preview, honouring the user's choice.

        The preview has to match what gets drawn, or picking a colour that
        stands out against the drawing still leaves you dragging an invisible
        line to place it.
        """
        col = getattr(self.doc, "measure_color", None) if self.doc else None
        return QColor.fromRgbF(*col) if col else QColor(*fallback)

    def relayout(self):
        """Render every page and stack them vertically in the scene."""
        if getattr(self, "_text_editor", None) is not None:
            self._commit_text_editor()
        keep_obj = getattr(self, "_obj", None)
        self._obj = None
        self._obj_items = []        # scene.clear() below deletes them
        self._obj_drag = None
        self._links_cache = {}
        self._link_items = []
        self._find_item = None
        scene = self.scene()
        scene.clear()
        self.page_items = []
        self.page_tops = []
        self._shown = None
        # scene.clear() destroyed any selection bands; page indices may have moved
        self._selecting = False
        self._sel_anchor = None
        self._sel_focus = None
        self._sel_items = []
        self._words_cache = {}
        if not self.doc or self.doc.page_count == 0:
            if keep_obj is not None:
                self.objectSelected.emit(None)
            return
        y = 0.0
        max_w = 0.0
        for i in range(self.doc.page_count):
            pix = self._page_pixmap(i)
            item = QGraphicsPixmapItem(pix)
            # without this the item scales its bitmap nearest-neighbour, which is
            # what made pages look grainy on a scaled display
            item.setTransformationMode(Qt.SmoothTransformation)
            item.setData(0, i)          # store page index
            item.setPos(0, y)
            scene.addItem(item)
            self.page_items.append(item)
            self.page_tops.append(y)
            # boundingRect is in logical units whatever the pixmap's device ratio
            br = item.boundingRect()
            max_w = max(max_w, br.width())
            y += br.height() + PAGE_GAP
        # center pages horizontally
        for item in self.page_items:
            w = item.boundingRect().width()
            item.setPos((max_w - w) / 2, item.y())
        scene.setSceneRect(0, 0, max_w, y)
        if self.tool == "link":
            self.refresh_link_boxes()
        if keep_obj is not None:
            # still there after a zoom; maybe gone after an undo
            if keep_obj.get("type") == "pageimage":
                self._obj = self.doc.page_image_at(keep_obj["page"], keep_obj["point"]) \
                    if keep_obj["page"] < self.doc.page_count else None
            else:
                self._obj = self.doc.object_info(keep_obj["page"], keep_obj["xref"])
            self._draw_obj_overlay()
            self.objectSelected.emit(self._obj)

    def set_zoom(self, zoom):
        self.zoom = max(0.2, min(zoom, 6.0))
        cur = self.current_page()
        self.relayout()
        self.goto_page(cur)

    def fit_width(self):
        if not self.doc or self.doc.page_count == 0:
            return
        w_pdf, _ = self.doc.page_size(self.current_page())
        avail = self.viewport().width() - 24
        self.set_zoom(avail / w_pdf)

    def fit_page(self):
        """Zoom so the whole current page is visible, and show it from the top."""
        if not self.doc or self.doc.page_count == 0:
            return
        page = self.shown_page()
        w_pdf, h_pdf = self.doc.page_size(page)
        zoom = fit_page_zoom(w_pdf, h_pdf,
                             self.viewport().width(), self.viewport().height())
        if zoom is None:
            return
        self.set_zoom(zoom)
        self.show_page(page)

    def show_page(self, index):
        """goto_page, remembering which page was asked for.

        At the end of a document the last pages cannot scroll up to the top of
        the window, so current_page() would still report an earlier one.
        """
        self.goto_page(index)
        self._shown = (index, self.verticalScrollBar().value())

    def shown_page(self):
        """The page from show_page() until the reader scrolls, else the top one."""
        if (self._shown is not None
                and self._shown[1] == self.verticalScrollBar().value()):
            return self._shown[0]
        return self.current_page()

    def step_page(self, delta):
        """Move one whole page (Page Up / Page Down in Full Screen)."""
        if self.page_items:
            last = len(self.page_items) - 1
            self.show_page(max(0, min(last, self.shown_page() + delta)))

    def drop_gestures(self):
        """Abandon anything half-drawn. Its screen coordinates die with a re-zoom."""
        try:
            self._clear_pending(silent=True)
            self._clear_area()
            for item in (self._rubber, self._line_item):
                if item is not None:
                    self.scene().removeItem(item)
        except RuntimeError:
            pass        # an earlier relayout already deleted the scene items
        self._pending_items = []
        self._area_items = []
        self._area_pts = []
        self._area_preview = None
        self._rubber = None
        self._line_item = None
        self._ink_points = None
        self._ink_item = None

    def current_page(self):
        """Top-most visible page index."""
        if not self.page_tops:
            return 0
        y = self.mapToScene(0, 0).y()
        idx = 0
        for i, top in enumerate(self.page_tops):
            if top <= y + 4:
                idx = i
        return idx

    def _emit_current_page(self):
        self.pageChanged.emit(self.current_page())

    def goto_page(self, index):
        if 0 <= index < len(self.page_items):
            item = self.page_items[index]
            # centerOn() centres the point, which left the page's top edge half-way
            # down the window (and the page counter one page behind). Aim half a
            # window lower so the page starts at the top.
            half = self.viewport().height() / 2.0
            self.centerOn(item.sceneBoundingRect().center().x(), item.y() - 4 + half)

    # ---- highlight tool: rubber band -> PDF rect -> highlight ----
    # ---- coordinate helpers ----
    def _page_at(self, scene_point):
        """Return (page_index, page_item) for the page under a scene point."""
        for item in self.page_items:
            if item.sceneBoundingRect().contains(scene_point):
                return item.data(0), item
        return None, None

    # What is on screen is the page *as shown*; PDF annotations, text and pictures
    # live in page coordinates, which differ on a page turned with Rotate. These
    # four helpers are the only place the two meet.
    def _scene_to_pdf(self, page_item, scene_point):
        o = page_item.pos()
        vis = fitz.Point((scene_point.x() - o.x()) / self.zoom,
                         (scene_point.y() - o.y()) / self.zoom)
        page = self.doc.doc[page_item.data(0)]
        return vis * page.derotation_matrix if page.rotation else vis

    def _scene_rect_to_pdf(self, page_item, rect_scene):
        o = page_item.pos()
        vis = fitz.Rect(
            (rect_scene.x() - o.x()) / self.zoom,
            (rect_scene.y() - o.y()) / self.zoom,
            (rect_scene.x() + rect_scene.width() - o.x()) / self.zoom,
            (rect_scene.y() + rect_scene.height() - o.y()) / self.zoom,
        )
        page = self.doc.doc[page_item.data(0)]
        return fitz.Rect(vis * page.derotation_matrix).normalize() if page.rotation else vis

    def _pdf_rect_to_scene(self, page_idx, r):
        page = self.doc.doc[page_idx]
        v = fitz.Rect(r)
        if page.rotation:
            v = fitz.Rect(v * page.rotation_matrix).normalize()
        o = self.page_items[page_idx].pos()
        z = self.zoom
        return QRectF(o.x() + v.x0 * z, o.y() + v.y0 * z, v.width * z, v.height * z)

    def _vis_delta_to_pdf(self, page_idx, dx, dy):
        """An on-screen nudge (right/down) as a move in page coordinates."""
        m = self.doc.doc[page_idx].derotation_matrix
        return dx * m.a + dy * m.c, dx * m.b + dy * m.d

    def _rerender_page(self, page_idx):
        self.page_items[page_idx].setPixmap(self._page_pixmap(page_idx))
        self._words_cache.pop(page_idx, None)
        self._links_cache.pop(page_idx, None)

    # ---- movable objects: selection, move/resize, delete, nudge ----
    _HANDLE_CURSORS = {"tl": Qt.SizeFDiagCursor, "br": Qt.SizeFDiagCursor,
                       "tr": Qt.SizeBDiagCursor, "bl": Qt.SizeBDiagCursor,
                       "t": Qt.SizeVerCursor, "b": Qt.SizeVerCursor,
                       "l": Qt.SizeHorCursor, "r": Qt.SizeHorCursor}

    def _obj_scene_rect(self, info=None):
        info = info or self._obj
        return self._pdf_rect_to_scene(info["page"], info["rect"])

    @staticmethod
    def _handle_points(sr):
        cx, cy = sr.center().x(), sr.center().y()
        return {"tl": (sr.left(), sr.top()), "t": (cx, sr.top()),
                "tr": (sr.right(), sr.top()), "r": (sr.right(), cy),
                "br": (sr.right(), sr.bottom()), "b": (cx, sr.bottom()),
                "bl": (sr.left(), sr.bottom()), "l": (sr.left(), cy)}

    def _clear_obj_overlay(self):
        for it in self._obj_items:
            try:
                self.scene().removeItem(it)
            except Exception:
                pass
        self._obj_items = []

    def _draw_obj_overlay(self, sr=None):
        self._clear_obj_overlay()
        if self._obj is None or self._obj["page"] >= len(self.page_items):
            return
        sr = sr if sr is not None else self._obj_scene_rect()
        blue = QColor(51, 144, 255)
        frame = QGraphicsRectItem(sr)
        frame.setPen(QPen(blue, 1, Qt.DashLine))
        frame.setZValue(30)
        self.scene().addItem(frame)
        self._obj_items.append(frame)
        if self._obj.get("resizable"):
            hs = 8.0
            for x, y in self._handle_points(sr).values():
                h = QGraphicsRectItem(QRectF(x - hs / 2, y - hs / 2, hs, hs))
                h.setPen(QPen(blue, 1))
                h.setBrush(QColor(255, 255, 255))
                h.setZValue(31)
                self.scene().addItem(h)
                self._obj_items.append(h)

    def select_object(self, page_idx, xref):
        self._obj = self.doc.object_info(page_idx, xref) if xref is not None else None
        self._draw_obj_overlay()
        self.objectSelected.emit(self._obj)

    def clear_object_selection(self):
        had = self._obj is not None
        self._obj = None
        self._obj_drag = None
        self._clear_obj_overlay()
        if had:
            self.objectSelected.emit(None)

    def _handle_at(self, sp):
        if self._obj is None or not self._obj.get("resizable"):
            return None
        for name, (x, y) in self._handle_points(self._obj_scene_rect()).items():
            if abs(sp.x() - x) <= 6 and abs(sp.y() - y) <= 6:
                return name
        return None

    def _update_select_cursor(self, sp):
        h = self._handle_at(sp)
        if h:
            self.viewport().setCursor(self._HANDLE_CURSORS[h])
        elif (self._obj is not None and self._obj.get("movable")
              and self._obj_scene_rect().contains(sp)):
            self.viewport().setCursor(Qt.SizeAllCursor)
        else:
            self.viewport().setCursor(Qt.ArrowCursor)

    def _make_ghost(self, sr):
        """A see-through copy of the object, cut from the rendered page, that
        follows the mouse while it is dragged."""
        try:
            item = self.page_items[self._obj["page"]]
            pm = item.pixmap()
            dpr = pm.devicePixelRatio() or 1.0
            o = item.pos()
            src = QRectF((sr.x() - o.x()) * dpr, (sr.y() - o.y()) * dpr,
                         sr.width() * dpr, sr.height() * dpr).toRect()
            crop = pm.copy(src)
            crop.setDevicePixelRatio(dpr)
            g = QGraphicsPixmapItem(crop)
            g.setTransformationMode(Qt.SmoothTransformation)
            g.setPos(sr.topLeft())
            g.setOpacity(0.65)
            g.setZValue(29)
            self.scene().addItem(g)
            return g
        except Exception:
            return None

    def _obj_press(self, sp):
        handle = self._handle_at(sp)
        if handle is None:
            inside = self._obj is not None and self._obj_scene_rect().contains(sp)
            if not inside:
                page_idx, item = self._page_at(sp)
                xref = None
                pinfo = None
                if page_idx is not None:
                    pt = self._scene_to_pdf(item, sp)
                    xref = self.doc.object_at(page_idx, (pt.x, pt.y))
                    if xref is None:
                        pinfo = self.doc.page_image_at(page_idx, (pt.x, pt.y))
                if xref is None and pinfo is None:
                    self.clear_object_selection()
                    return
                if pinfo is not None:
                    # nothing changes until it is actually moved, resized or edited
                    self._obj = pinfo
                    self._draw_obj_overlay()
                    self.objectSelected.emit(self._obj)
                else:
                    self.select_object(page_idx, xref)
                if self._obj is None:
                    return
            if not self._obj.get("movable"):
                return
        sr = self._obj_scene_rect()
        self._obj_drag = {"handle": handle, "start": QPointF(sp), "orig": QRectF(sr),
                          "cur": QRectF(sr), "ghost": None, "moved": False}

    def _obj_drag_to(self, sp, mods):
        d = self._obj_drag
        o = d["orig"]
        dx = sp.x() - d["start"].x()
        dy = sp.y() - d["start"].y()
        if not d["moved"]:
            if abs(dx) < 3 and abs(dy) < 3:
                return
            d["moved"] = True
            d["ghost"] = self._make_ghost(o)
        h = d["handle"]
        page_r = self.page_items[self._obj["page"]].sceneBoundingRect()
        if h is None:
            r = o.translated(dx, dy)
            r.moveLeft(min(max(r.left(), page_r.left()), page_r.right() - r.width()))
            r.moveTop(min(max(r.top(), page_r.top()), page_r.bottom() - r.height()))
        else:
            left, top, right, bottom = o.left(), o.top(), o.right(), o.bottom()
            if "l" in h:
                left += dx
            if "r" in h:
                right += dx
            if "t" in h:
                top += dy
            if "b" in h:
                bottom += dy
            keep = bool(self._obj.get("keep_aspect"))
            if mods & Qt.ShiftModifier:
                keep = not keep
            if keep and len(h) == 2 and o.width() > 0 and o.height() > 0:
                ratio = o.width() / o.height()
                w, hh = right - left, bottom - top
                if abs(w / o.width()) >= abs(hh / o.height()):
                    hh = w / ratio
                else:
                    w = hh * ratio
                if "l" in h:
                    left = right - w
                else:
                    right = left + w
                if "t" in h:
                    top = bottom - hh
                else:
                    bottom = top + hh
            r = QRectF(QPointF(min(left, right), min(top, bottom)),
                       QPointF(max(left, right), max(top, bottom))).intersected(page_r)
            if r.width() < 6 or r.height() < 6:
                return
        d["cur"] = r
        g = d["ghost"]
        if g is not None and o.width() > 0 and o.height() > 0:
            g.setTransform(QTransform.fromScale(r.width() / o.width(),
                                                r.height() / o.height()))
            g.setPos(r.topLeft())
        self._draw_obj_overlay(r)

    def ensure_movable(self, snapshot=True):
        """If the selection is a picture that is part of the page, lift it out
        into a movable picture first. Returns its xref, or None (with the reason
        in the status bar)."""
        info = self._obj
        if info is None:
            return None
        if info.get("type") != "pageimage":
            return info["xref"]
        try:
            xref = self.doc.detach_page_image(info["page"], info, snapshot=snapshot)
        except ValueError as e:
            self._status(str(e))
            self._draw_obj_overlay()
            return None
        self._obj = self.doc.object_info(info["page"], xref)
        return xref

    def _obj_release(self):
        d = self._obj_drag
        self._obj_drag = None
        if d.get("ghost") is not None:
            try:
                self.scene().removeItem(d["ghost"])
            except Exception:
                pass
        if not d["moved"] or self._obj is None:
            self._draw_obj_overlay()
            return
        info = self._obj
        item = self.page_items[info["page"]]
        new_rect = self._scene_rect_to_pdf(item, d["cur"])
        lifted = info.get("type") == "pageimage"
        if lifted:
            if self.ensure_movable() is None:
                self._rerender_page(info["page"])
                return
            info = self._obj
        # a lifted picture's move is part of the same Undo step as lifting it
        xref = self.doc.move_resize_object(info["page"], info["xref"], new_rect,
                                           snapshot=not lifted)
        self._rerender_page(info["page"])
        self.select_object(info["page"], xref)
        self.documentChanged.emit()

    def nudge_object(self, dx, dy):
        info = self._obj
        if info is None or not info.get("movable"):
            return
        pr = self.doc.unrot_bounds(info["page"])
        r = fitz.Rect(info["rect"])
        dx, dy = self._vis_delta_to_pdf(info["page"], dx, dy)
        dx = min(max(dx, pr.x0 - r.x0), pr.x1 - r.x1)
        dy = min(max(dy, pr.y0 - r.y0), pr.y1 - r.y1)
        if not dx and not dy:
            return
        lifted = info.get("type") == "pageimage"
        if lifted and self.ensure_movable() is None:
            return
        info = self._obj
        xref = self.doc.move_resize_object(info["page"], info["xref"],
                                           fitz.Rect(r.x0 + dx, r.y0 + dy, r.x1 + dx, r.y1 + dy),
                                           snapshot=not lifted)
        self._rerender_page(info["page"])
        self.select_object(info["page"], xref)
        self.documentChanged.emit()

    def delete_selected_object(self):
        info = self._obj
        if info is None:
            return
        lifted = info.get("type") == "pageimage"
        if lifted and self.ensure_movable() is None:
            return
        info = self._obj
        if self.doc.delete_object(info["page"], info["xref"], snapshot=not lifted):
            self.clear_object_selection()
            self._rerender_page(info["page"])
            self.documentChanged.emit()

    # ---- pictures and signatures ----
    def _place_image_bytes(self, page_idx, center, data, label, width=None):
        try:
            xref = self.doc.add_image_object(page_idx, center, data, label, width)
        except Exception:
            self._status("That picture couldn't be read")
            return
        self._rerender_page(page_idx)
        self.documentChanged.emit()
        if xref is None:
            self._status("Picture placed. This copy of JustPages can't make it movable "
                         "(it needs PyMuPDF 1.26 or newer).")
            return
        self.requestTool.emit("select")
        self.select_object(page_idx, xref)

    def _place_signature(self, sp):
        page_idx, item = self._page_at(sp)
        if page_idx is None:
            return
        path = _signature_path()
        if not os.path.exists(path):
            if SignatureDialog(self.window()).exec() != QDialog.Accepted:
                return
        try:
            with open(path, "rb") as f:
                data = f.read()
        except OSError:
            self._status("Couldn't read your saved signature")
            return
        pt = self._scene_to_pdf(item, sp)
        self._place_image_bytes(page_idx, (pt.x, pt.y), data, "Signature", width=150)

    @staticmethod
    def _image_paths(mime):
        out = []
        if mime is not None and mime.hasUrls():
            for u in mime.urls():
                p = u.toLocalFile()
                if p and os.path.splitext(p)[1].lower() in IMAGE_EXTS:
                    out.append(p)
        return out

    def _mime_image_bytes(self, mime):
        paths = self._image_paths(mime)
        if paths:
            return _image_bytes_from_path(paths[0])
        if mime is not None and mime.hasImage():
            img = mime.imageData()
            if isinstance(img, QPixmap):
                img = img.toImage()
            if isinstance(img, QImage) and not img.isNull():
                return _qimage_png_bytes(img)
        return None

    def paste_picture(self):
        """Ctrl+V: put a copied picture (or a copied image file) on the current page,
        in the middle of what is on screen. False if the clipboard has no picture."""
        if not self.doc or not self.page_items:
            return False
        data = self._mime_image_bytes(QApplication.clipboard().mimeData())
        if data is None:
            return False
        page_idx = self.current_page()
        item = self.page_items[page_idx]
        vis = self.mapToScene(self.viewport().rect()).boundingRect()
        area = vis.intersected(item.sceneBoundingRect())
        c = area.center() if not area.isEmpty() else item.sceneBoundingRect().center()
        pt = self._scene_to_pdf(item, c)
        self._place_image_bytes(page_idx, (pt.x, pt.y), data, "Picture")
        return True

    def _accepts_mime(self, mime):
        return bool(self.doc and self.page_items and mime is not None and
                    (self._image_paths(mime) or mime.hasImage()))

    def dragEnterEvent(self, ev):
        if self._accepts_mime(ev.mimeData()):
            ev.acceptProposedAction()
            return
        super().dragEnterEvent(ev)

    def dragMoveEvent(self, ev):
        if self._accepts_mime(ev.mimeData()):
            ev.acceptProposedAction()
            return
        super().dragMoveEvent(ev)

    def dropEvent(self, ev):
        if not self._accepts_mime(ev.mimeData()):
            super().dropEvent(ev)
            return
        sp = self.mapToScene(ev.position().toPoint())
        page_idx, item = self._page_at(sp)
        ev.acceptProposedAction()
        if page_idx is None:
            self._status("Drop the picture onto a page")
            return
        data = self._mime_image_bytes(ev.mimeData())
        if data is None:
            self._status("That picture couldn't be read")
            return
        pt = self._scene_to_pdf(item, sp)
        self._place_image_bytes(page_idx, (pt.x, pt.y), data, "Picture")

    # ---- text boxes: inline editor ----
    def _addtext_press(self, sp):
        if self._text_editor is not None:
            self._commit_text_editor()      # a click elsewhere finishes the box
            return
        page_idx, item = self._page_at(sp)
        if page_idx is None:
            return
        pt = self._scene_to_pdf(item, sp)
        xref = self.doc.object_at(page_idx, (pt.x, pt.y))
        if xref is not None:
            info = self.doc.object_info(page_idx, xref)
            if info and info["type"] == fitz.PDF_ANNOT_FREE_TEXT:
                self.edit_text_object(page_idx, xref)
                return
        fs = self.text_style["fontsize"]
        page = self.doc.doc[page_idx]
        v = self.doc._to_vis(page, pt)
        rect = self.doc._to_page(page, fitz.Rect(v.x, v.y, v.x + 160, v.y + fs * 1.6))
        self._open_text_editor(page_idx, rect, "", dict(self.text_style), None)

    def edit_text_object(self, page_idx, xref):
        info = self.doc.object_info(page_idx, xref)
        if not info or info["type"] != fitz.PDF_ANNOT_FREE_TEXT:
            return
        style = {"fontname": info["fontname"], "fontsize": info["fontsize"],
                 "text_color": info["text_color"]}
        self._open_text_editor(page_idx, info["rect"], info["content"], style, xref)

    def _open_text_editor(self, page_idx, pdf_rect, text, style, xref, block=None):
        self._commit_text_editor()
        z = self.zoom
        fs = style["fontsize"]
        sr = self._pdf_rect_to_scene(page_idx, pdf_rect)
        sr.setWidth(max(sr.width(), 120 * z))
        sr.setHeight(max(sr.height(), fs * 1.6 * z))
        ed = QPlainTextEdit(self.viewport())
        f = QFont(style.get("qt_family") or _TEXT_FONT_QT.get(style["fontname"], "Arial"))
        f.setBold(bool(style.get("bold")))
        f.setItalic(bool(style.get("italic")))
        f.setPixelSize(max(6, int(round(fs * z))))
        ed.setFont(f)
        r, g, b = [int(round(v * 255)) for v in (list(style["text_color"]) + [0, 0, 0])[:3]]
        ed.setStyleSheet("QPlainTextEdit { background: rgba(255,255,255,235); "
                         "color: rgb(%d,%d,%d); border: 1px dashed #3390ff; }" % (r, g, b))
        # a paragraph wraps to its own width, like the page will; a text box grows
        ed.setLineWrapMode(QPlainTextEdit.WidgetWidth if block is not None
                           else QPlainTextEdit.NoWrap)
        ed.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        ed.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        ed.setPlainText(text)
        geo = self.mapFromScene(sr).boundingRect()
        if block is not None:
            geo.adjust(-4, -4, 12, 8)       # room for the frame and a little growth
        ed.setGeometry(geo)
        ed._jp = {"page": page_idx, "rect": fitz.Rect(pdf_rect), "style": dict(style),
                  "xref": xref, "orig": text, "block": block}
        ed.installEventFilter(self)
        ed.textChanged.connect(self._grow_text_editor)
        self._text_editor = ed
        ed.show()
        ed.setFocus()
        ed.moveCursor(QTextCursor.End)
        self._grow_text_editor()

    def _grow_text_editor(self):
        ed = self._text_editor
        if ed is None:
            return
        if ed._jp.get("block") is not None:
            # paragraph: keep the width, grow downwards as lines are added
            h = int(ed.document().size().height() * ed.fontMetrics().lineSpacing()) + 14
            ed.resize(ed.width(), max(ed.height(), h))
            return
        fm = ed.fontMetrics()
        lines = ed.toPlainText().split("\n") or [""]
        w = max(fm.horizontalAdvance(ln) for ln in lines) + fm.averageCharWidth() * 3 + 12
        h = fm.lineSpacing() * len(lines) + 14
        ed.resize(max(ed.width(), int(w)), max(ed.height(), int(h)))

    def eventFilter(self, obj, ev):
        if obj is self._text_editor and self._text_editor is not None:
            et = ev.type()
            if et == QEvent.KeyPress:
                if ev.key() == Qt.Key_Escape:
                    self._commit_text_editor(cancel=True)
                    return True
                if (ev.key() in (Qt.Key_Return, Qt.Key_Enter)
                        and ev.modifiers() & Qt.ControlModifier):
                    self._commit_text_editor()
                    return True
            elif et == QEvent.FocusOut and ev.reason() != Qt.PopupFocusReason:
                # focus went elsewhere (the Find box, another panel): finish the box
                # but leave focus where the user put it
                QTimer.singleShot(0, lambda: self._commit_text_editor(refocus=False))
        return super().eventFilter(obj, ev)

    def scrollContentsBy(self, dx, dy):
        super().scrollContentsBy(dx, dy)
        # can run while QGraphicsView is still being constructed
        if getattr(self, "_text_editor", None) is not None:
            self._text_editor.move(self._text_editor.pos() + QPoint(dx, dy))

    def _commit_text_editor(self, cancel=False, refocus=True):
        ed = self._text_editor
        if ed is None:
            return
        self._text_editor = None
        meta = ed._jp
        text = ed.toPlainText().rstrip()
        ed.removeEventFilter(self)
        ed.hide()
        ed.deleteLater()
        if refocus:
            self.setFocus()
        if cancel:
            return
        page_idx, style, xref = meta["page"], meta["style"], meta["xref"]
        if page_idx >= len(self.page_items):
            return
        if meta.get("block") is not None:
            self._commit_block_edit(page_idx, meta["block"], meta["orig"], text)
            return
        if xref is not None and text == meta["orig"].rstrip():
            return                          # nothing changed: no undo step
        if not text:
            if xref is not None and self.doc.delete_object(page_idx, xref):
                if self._obj is not None and self._obj["xref"] == xref:
                    self.clear_object_selection()
                self._rerender_page(page_idx)
                self.documentChanged.emit()
            return
        rect = self.doc.fit_text_rect_on(page_idx, meta["rect"], text, style["fontname"],
                                         style["fontsize"], keep_width=xref is not None)
        if xref is None:
            xref = self.doc.add_textbox(page_idx, rect, text, style["fontname"],
                                        style["fontsize"], style["text_color"])
        else:
            xref = self.doc.update_textbox(page_idx, xref, text=text, rect=rect)
        self._rerender_page(page_idx)
        if self.tool == "select":
            self.select_object(page_idx, xref)
        self.documentChanged.emit()

    def _commit_block_edit(self, page_idx, block, orig, text):
        # the editor wraps visually; only Enter makes a real line break
        if text.strip() == orig.strip():
            return
        if not text.strip():
            text = " "
        try:
            rep = self.doc.replace_text_block(page_idx, block, text)
        except ValueError as e:
            self._status(str(e))
            return
        self._rerender_page(page_idx)
        self.documentChanged.emit()
        msg = {"original": "Edited - kept the document's own font (%s)",
               "system": "Edited - used %s from this computer (the document only "
                         "carries part of its font)",
               "standard": "Edited - %s used: the original font isn't on this "
                           "computer"}[rep["font_kind"]] % rep["font_label"]
        if rep["grew"]:
            msg += ". It's now longer than before - check it doesn't overlap what's below"
        self._status(msg)
        w = self.window()
        if hasattr(w, "statusBar"):
            w.statusBar().showMessage(msg, 9000)

    # ---- word-flow text selection ----
    def _page_words(self, page_idx):
        if page_idx not in self._words_cache:
            self._words_cache[page_idx] = self.doc.page_words(page_idx)
        return self._words_cache[page_idx]

    def _word_at(self, scene_point):
        """(page_idx, word_index) for the word under, or nearest to, a scene point."""
        page_idx, item = self._page_at(scene_point)
        if page_idx is None:
            return None
        p = self._scene_to_pdf(item, scene_point)
        words = self._page_words(page_idx)
        if not words:
            return None
        best, best_d = None, None
        for i, w in enumerate(words):
            r = w[0]
            if r.x0 <= p.x <= r.x1 and r.y0 <= p.y <= r.y1:
                return (page_idx, i)
            dx = max(r.x0 - p.x, 0.0, p.x - r.x1)
            dy = max(r.y0 - p.y, 0.0, p.y - r.y1)
            d = dx * dx + 4.0 * dy * dy      # weight vertical: prefer the same line
            if best_d is None or d < best_d:
                best, best_d = i, d
        return (page_idx, best)

    def _sel_words(self):
        """[(page_idx, word_tuple)] for everything currently selected, in order."""
        if self._sel_anchor is None or self._sel_focus is None:
            return []
        a, b = self._sel_anchor, self._sel_focus
        (p0, i0), (p1, i1) = (a, b) if a <= b else (b, a)
        out = []
        for p in range(p0, p1 + 1):
            if p >= len(self.page_items):
                break
            words = self._page_words(p)
            if not words:
                continue
            lo = i0 if p == p0 else 0
            hi = i1 if p == p1 else len(words) - 1
            for i in range(max(lo, 0), min(hi, len(words) - 1) + 1):
                out.append((p, words[i]))
        return out

    def _clear_selection_bands(self):
        for it in self._sel_items:
            try:
                self.scene().removeItem(it)
            except Exception:
                pass
        self._sel_items = []

    def clear_selection(self):
        self._clear_selection_bands()
        self._sel_anchor = None
        self._sel_focus = None

    def _draw_selection(self):
        """One band per (block, line) run, so a selection reads like a word processor."""
        self._clear_selection_bands()
        runs = {}
        for page_idx, w in self._sel_words():
            key = (page_idx, w[2], w[3])
            runs[key] = (runs[key] | w[0]) if key in runs else fitz.Rect(w[0])
        brush = QColor(51, 144, 255, 70)
        for (page_idx, _blk, _line), r in runs.items():
            band = QGraphicsRectItem(self._pdf_rect_to_scene(page_idx, r))
            band.setBrush(brush)
            band.setPen(Qt.NoPen)
            band.setZValue(10)
            self.scene().addItem(band)
            self._sel_items.append(band)

    def _selection_text(self):
        lines = {}
        for page_idx, w in self._sel_words():
            lines.setdefault((page_idx, w[2], w[3]), []).append((w[4], w[1]))
        out = []
        for key in sorted(lines):
            out.append(" ".join(t for _n, t in sorted(lines[key])))
        return "\n".join(out).strip()

    def _finish_selection(self, announce=True):
        txt = self._selection_text()
        self._last_selection = txt
        if txt:
            QApplication.clipboard().setText(txt)
            if announce:
                n = len(txt)
                self._status("Copied %d character%s to the clipboard"
                             % (n, "" if n == 1 else "s"))
        elif announce:
            self._status("No selectable text there "
                         "(a scanned page may need OCR first)")

    # ---- select text (copy to clipboard) ----
    def _status(self, msg):
        w = self.window()
        if w is not None and hasattr(w, "statusBar"):
            try:
                w.statusBar().showMessage(msg, 4000)
            except Exception:
                pass

    def _select_text(self, rect_scene):
        parts = []
        for item in self.page_items:
            inter = item.sceneBoundingRect().intersected(rect_scene)
            if inter.isEmpty():
                continue
            page_idx = item.data(0)
            pdf_rect = self._scene_rect_to_pdf(item, inter)
            txt = self.doc.selected_text(page_idx, pdf_rect)
            if txt:
                parts.append(txt)
        full = "\n".join(parts).strip()
        self._last_selection = full
        if full:
            QApplication.clipboard().setText(full)
            n = len(full)
            self._status(f"Copied {n} character{'s' if n != 1 else ''} to the clipboard")
        else:
            self._status("No selectable text there (a scanned page may need OCR first)")

    def keyPressEvent(self, ev):
        if (ev.key() in (Qt.Key_PageUp, Qt.Key_PageDown)
                and getattr(self.window(), "_fs", None) is not None
                and not ev.modifiers() & (Qt.ControlModifier | Qt.ShiftModifier
                                          | Qt.AltModifier)):
            self.step_page(1 if ev.key() == Qt.Key_PageDown else -1)
            return
        if self._pending:
            if ev.key() in (Qt.Key_Return, Qt.Key_Enter):
                self._accept_pending()
                return
            if ev.key() == Qt.Key_Escape:
                self._clear_pending()
                self._status("Cancelled")
                return
        if self._obj is not None and self.tool == "select":
            k = ev.key()
            if k in (Qt.Key_Delete, Qt.Key_Backspace):
                self.delete_selected_object()
                return
            if k == Qt.Key_Escape:
                self.clear_object_selection()
                return
            if k in (Qt.Key_Left, Qt.Key_Right, Qt.Key_Up, Qt.Key_Down):
                step = 10 if ev.modifiers() & Qt.ShiftModifier else 1     # PDF points
                self.nudge_object({Qt.Key_Left: -step, Qt.Key_Right: step}.get(k, 0),
                                  {Qt.Key_Up: -step, Qt.Key_Down: step}.get(k, 0))
                return
        if ev.matches(QKeySequence.Paste) and self.paste_picture():
            return
        if ev.matches(QKeySequence.Copy) and self._last_selection:
            QApplication.clipboard().setText(self._last_selection)
            self._status("Copied to the clipboard")
            return
        super().keyPressEvent(ev)

    # ---- mouse dispatch by tool ----
    def mousePressEvent(self, ev):
        if self.tool and ev.button() == Qt.LeftButton:
            sp = self.mapToScene(ev.pos())
            if self._pending:
                grabbed = self._pending_handle_at(sp)
                if grabbed:
                    self._pending_drag = grabbed
                    return
                # a press away from the handles means "forget that one"
                self._clear_pending()
            if self.tool == "select":
                self._obj_press(sp)
                return
            if self.tool == "addtext":
                self._addtext_press(sp)
                return
            if self.tool == "signature":
                self._place_signature(sp)
                return
            if self.tool in ("date", "initials", "check", "cross"):
                self._place_quick_mark(sp)
                return
            if (self.tool in ("text", "highlight", "underline", "strikeout")
                    and not (ev.modifiers() & Qt.AltModifier)):
                # word-flow selection; Alt falls through to the box marquee below
                self.clear_selection()
                hit = self._word_at(sp)
                if hit is not None:
                    self._sel_anchor = hit
                    self._sel_focus = hit
                    self._sel_press = QPointF(sp)
                    self._selecting = True
                    self._draw_selection()
                return
            if self.tool in ("highlight", "underline", "strikeout",
                             "rect", "oval", "redact", "text", "crop", "link"):
                self._rubber_origin = sp
                self._rubber = QGraphicsRectItem()
                if self.tool in ("crop", "link"):
                    self._rubber.setBrush(QColor(51, 144, 255, 30))
                    self._rubber.setPen(QPen(QColor(51, 144, 255), 1, Qt.DashLine))
                elif self.tool == "redact":
                    self._rubber.setBrush(QColor(0, 0, 0, 120))
                    self._rubber.setPen(QColor(200, 0, 0))
                elif self.tool == "text":
                    self._rubber.setBrush(QColor(60, 130, 246, 60))
                    self._rubber.setPen(QColor(60, 130, 246))
                else:
                    self._rubber.setBrush(QColor(255, 235, 60, 60))
                    self._rubber.setPen(QColor(230, 200, 0))
                self.scene().addItem(self._rubber)
                return
            if self.tool == "pen":
                page_idx, page_item = self._page_at(sp)
                if page_idx is not None:
                    self._ink_page = page_idx
                    self._ink_item = page_item
                    self._ink_points = [self._scene_to_pdf(page_item, sp)]
                return
            if self.tool == "note":
                self._place_note(sp)
                return
            if self.tool == "delete":
                self._delete_at(sp)
                return
            if self.tool == "edittext":
                self._edit_text(sp)
                return
            if self.tool == "replaceimg":
                self._replace_image(sp)
                return
            if self.tool in ("calibrate", "measure"):
                # Begin the pending line immediately, with the end handle already
                # under the cursor, so the chosen end style is on screen while
                # you place it rather than appearing once you let go.
                self._start_pending(sp)
                return
            if self.tool in ("line", "arrow"):
                self._line_origin = sp
                self._line_item = QGraphicsLineItem()
                self._line_item.setPen(QPen(QColor.fromRgbF(*self.annot_color),
                                            max(self.annot_width, 1.5) * self.zoom))
                self.scene().addItem(self._line_item)
                return
            if self.tool == "area":
                self._add_area_point(sp)
                return
            if self.tool == "pin":
                self._place_pin(sp)
                return
            if self.tool == "stamp":
                self._place_stamp(sp)
                return
            if self.tool == "photo":
                self._place_photo(sp)
                return
        if self.tool is None and ev.button() == Qt.LeftButton:
            self._pan_press = ev.position().toPoint()
        super().mousePressEvent(ev)

    def mouseDoubleClickEvent(self, ev):
        if self._pending and ev.button() == Qt.LeftButton:
            self._accept_pending()
            return
        if self.tool == "area" and len(self._area_pts) >= 3:
            self._finish_area()
            return
        if self.tool in ("select", "addtext") and ev.button() == Qt.LeftButton:
            sp = self.mapToScene(ev.pos())
            page_idx, item = self._page_at(sp)
            if page_idx is not None:
                pt = self._scene_to_pdf(item, sp)
                xref = self.doc.object_at(page_idx, (pt.x, pt.y))
                info = self.doc.object_info(page_idx, xref) if xref is not None else None
                if info and info["type"] == fitz.PDF_ANNOT_FREE_TEXT:
                    self.edit_text_object(page_idx, xref)
                    return
        if self.tool == "text" and not (ev.modifiers() & Qt.AltModifier):
            self.clear_selection()
            hit = self._word_at(self.mapToScene(ev.pos()))
            if hit is not None:
                self._sel_anchor = self._sel_focus = hit
                self._draw_selection()
                self._finish_selection()
            return
        super().mouseDoubleClickEvent(ev)

    def mouseMoveEvent(self, ev):
        self._cursor_pos = ev.pos()
        if self.focus_ruler or self.magnifier:
            self.viewport().update()
        if self._obj_drag is not None:
            self._obj_drag_to(self.mapToScene(ev.pos()), ev.modifiers())
            return
        if self.tool == "select":
            self._update_select_cursor(self.mapToScene(ev.pos()))
        elif self.tool is None and not (ev.buttons() & Qt.LeftButton) and self.doc:
            _pi, link = self._link_at_scene(self.mapToScene(ev.pos()))
            if (link is not None) != self._link_hover:
                self._link_hover = link is not None
                self.viewport().setCursor(Qt.PointingHandCursor if link is not None
                                          else Qt.OpenHandCursor)
        if self._pending_drag is not None:
            sp = self.mapToScene(ev.pos())
            if ev.modifiers() & Qt.ShiftModifier:
                other = "end" if self._pending_drag == "origin" else "origin"
                sp = self._constrain45(self._pending[other], sp)
            self._pending[self._pending_drag] = sp
            self._update_pending()
            return
        if self._selecting:
            hit = self._word_at(self.mapToScene(ev.pos()))
            if hit is not None and hit != self._sel_focus:
                self._sel_focus = hit
                self._draw_selection()
            return
        if self._rubber is not None:
            cur = self.mapToScene(ev.pos())
            self._rubber.setRect(QRectF(self._rubber_origin, cur).normalized())
            return
        if self._line_item is not None:
            end = self.mapToScene(ev.pos())
            if self.tool in ("line", "arrow") and ev.modifiers() & Qt.ShiftModifier:
                end = self._constrain45(self._line_origin, end)
            self._line_item.setLine(QLineF(self._line_origin, end))
            return
        if self.tool == "area" and self._area_preview is not None and self._area_pts:
            self._area_preview.setLine(
                QLineF(self._area_pts[-1], self.mapToScene(ev.pos())))
            return
        if self._ink_points is not None:
            self._ink_points.append(self._scene_to_pdf(self._ink_item,
                                                       self.mapToScene(ev.pos())))
            return
        super().mouseMoveEvent(ev)

    def drawForeground(self, painter, rect):
        """Overlay the focus ruler and/or magnifier loupe (view coordinates)."""
        super().drawForeground(painter, rect)
        if not (self.focus_ruler or self.magnifier) or self._cursor_pos is None:
            return
        painter.save()
        painter.resetTransform()          # draw in viewport pixels
        vp = self.viewport().rect()
        cy = self._cursor_pos.y()
        try:
            if self.focus_ruler:
                band = 30
                dim = QColor(0, 0, 0, 120)
                painter.fillRect(0, 0, vp.width(), max(0, cy - band), dim)
                painter.fillRect(0, cy + band, vp.width(),
                                 vp.height() - (cy + band), dim)
                painter.setPen(QColor(255, 200, 0, 200))
                painter.drawLine(0, cy - band, vp.width(), cy - band)
                painter.drawLine(0, cy + band, vp.width(), cy + band)
            if self.magnifier:
                self._draw_loupe(painter)
        finally:
            painter.restore()

    def _draw_loupe(self, painter):
        """Draw a magnified square of the content around the cursor."""
        cp = self._cursor_pos
        src = 80           # source half-size in viewport px
        factor = 2.2
        side = int(src * 2 * factor)
        target = QPixmap(side, side)
        target.fill(Qt.white)
        p2 = QPainter(target)
        top_left = self.mapToScene(cp.x() - src, cp.y() - src)
        bot_right = self.mapToScene(cp.x() + src, cp.y() + src)
        self.scene().render(p2, QRectF(0, 0, side, side),
                            QRectF(top_left, bot_right))
        p2.end()
        vp = self.viewport().rect()
        x = min(cp.x() + 20, vp.width() - side)
        y = max(cp.y() - side - 20, 0)
        painter.drawPixmap(x, y, target)
        painter.setPen(QColor(90, 90, 90))
        painter.drawRect(x, y, side, side)

    def mouseReleaseEvent(self, ev):
        if self._obj_drag is not None:
            self._obj_release()
            return
        if self._selecting:
            self._selecting = False
            if self.tool in ("highlight", "underline", "strikeout"):
                # _word_at snaps to the NEAREST word, which is right for a drag
                # but would mark a word on a stray click in the margin
                start = getattr(self, "_sel_press", None)
                end = self.mapToScene(ev.pos())
                dragged = start is None or (end - start).manhattanLength() > 3
                if not dragged and not self._on_word(end):
                    self.clear_selection()
                    return
                self._apply_markup_selection(self.tool)
            else:
                self._finish_selection()
            return
        if self._rubber is not None:
            rect_scene = self._rubber.rect()
            self.scene().removeItem(self._rubber)
            self._rubber = None
            if self.tool in ("highlight", "underline", "strikeout"):
                self._apply_highlight(rect_scene, self.tool)
            elif self.tool == "redact":
                self._apply_redact(rect_scene)
            elif self.tool == "text":
                self._select_text(rect_scene)
            elif self.tool == "crop":
                self._apply_crop(rect_scene)
            elif self.tool == "link":
                self._link_drawn(rect_scene)
            else:
                self._apply_shape(rect_scene, self.tool)
            return
        if self._pending_drag is not None:
            self._pending_drag = None
            if self._pending_too_short():
                self._clear_pending()
                return
            self._update_pending()
            return
        if self._line_item is not None:
            origin, end = self._line_origin, self.mapToScene(ev.pos())
            if self.tool in ("line", "arrow") and ev.modifiers() & Qt.ShiftModifier:
                end = self._constrain45(origin, end)
            self.scene().removeItem(self._line_item)
            self._line_item = None
            self._finish_line(origin, end)
            return
        if self._ink_points is not None:
            pts, page_idx = self._ink_points, self._ink_page
            self._ink_points = None
            if len(pts) >= 2:
                stroke = [(p.x, p.y) for p in pts]
                self.doc.add_ink(page_idx, [stroke],
                                 self.annot_color, self.annot_width)
                self._rerender_page(page_idx)
                self.documentChanged.emit()
            return
        start = self._pan_press
        self._pan_press = None
        super().mouseReleaseEvent(ev)
        if (self.tool is None and start is not None and ev.button() == Qt.LeftButton
                and (ev.position().toPoint() - start).manhattanLength() < 4):
            _pi, link = self._link_at_scene(self.mapToScene(ev.position().toPoint()))
            if link is not None:
                self.follow_link(link)

    # ---- construction tool handlers ----
    @staticmethod
    def _constrain45(origin, p):
        """Snap the line origin->p to the nearest 45-degree direction."""
        dx, dy = p.x() - origin.x(), p.y() - origin.y()
        ang = round(math.atan2(dy, dx) / (math.pi / 4)) * (math.pi / 4)
        d = math.hypot(dx, dy)
        return QPointF(origin.x() + d * math.cos(ang), origin.y() + d * math.sin(ang))

    _PENDING_R = 5.0        # handle radius, in screen pixels

    def _start_pending(self, origin):
        """Begin a calibrate/measure line, already dragging its far end."""
        page_idx, _item = self._page_at(origin)
        if page_idx is None:
            return
        self._clear_pending(silent=True)
        self._pending = {"origin": origin, "end": origin, "page": page_idx}
        col = self._measure_qcolor((200, 0, 0))
        line = QGraphicsLineItem(QLineF(origin, origin))
        line.setPen(QPen(col, 2))
        self.scene().addItem(line)
        self._pending_items = [line]
        self._pending_drag = "end"
        self._update_pending()

    def _begin_pending(self, origin, end):
        page_idx, page_item = self._page_at(origin)
        if page_idx is None:
            return
        p1 = self._scene_to_pdf(page_item, origin)
        p2 = self._scene_to_pdf(page_item, end)
        if point_distance((p1.x, p1.y), (p2.x, p2.y)) < 2:
            return
        self._clear_pending(silent=True)
        self._pending = {"origin": origin, "end": end, "page": page_idx}
        col = self._measure_qcolor((200, 0, 0))
        line = QGraphicsLineItem(QLineF(origin, end))
        line.setPen(QPen(col, 2))
        self.scene().addItem(line)
        self._pending_items = [line]
        self._update_pending()

    def _pending_too_short(self):
        """True when the pending line is a stray click rather than a drag."""
        if not self._pending:
            return True
        page_idx, page_item = self._page_at(self._pending["origin"])
        if page_idx is None:
            return True
        p1 = self._scene_to_pdf(page_item, self._pending["origin"])
        p2 = self._scene_to_pdf(page_item, self._pending["end"])
        return point_distance((p1.x, p1.y), (p2.x, p2.y)) < 2

    def _pending_length(self):
        """The live length of the pending line, formatted for this page."""
        if not self._pending:
            return ""
        page_idx, page_item = self._page_at(self._pending["origin"])
        if page_idx is None:
            return ""
        p1 = self._scene_to_pdf(page_item, self._pending["origin"])
        p2 = self._scene_to_pdf(page_item, self._pending["end"])
        dist = point_distance((p1.x, p1.y), (p2.x, p2.y))
        if self.tool == "calibrate":
            return "%.1f pt" % dist
        scale, unit = self.doc.page_scale(page_idx)
        return format_length(dist, scale, unit)

    def _end_style(self):
        """The end style this pending line should be drawn with.

        Calibration uses the same style as measuring. Lining a scale line up
        with a known dimension is the most precision-critical thing in the
        app - if arrows are what makes an endpoint easy to place, that is
        exactly where they are wanted.
        """
        return getattr(self.doc, "measure_ends", "none") or "none"

    def _make_end_item(self, pt, towards, style, col, r, lw=2.0):
        """One end marker, drawn the way the committed annotation will be.

        The handles ARE the preview: if you pick arrows because you are lining
        an endpoint up precisely, the arrow has to be on screen while you are
        still placing it, not only after you accept.
        """
        dx, dy = pt.x() - towards.x(), pt.y() - towards.y()
        ln = math.hypot(dx, dy) or 1.0
        ux, uy = dx / ln, dy / ln
        px, py = -uy, ux
        if style in ("open", "arrows", "closed"):
            # The TIP sits exactly on the measured point and the head runs BACK
            # along the line. An arrowhead that overshoots the endpoint is worse
            # than no arrowhead: it is the thing you align against.
            tip = QPointF(pt.x(), pt.y())
            b1 = QPointF(pt.x() - ux * r + px * r * 0.42,
                         pt.y() - uy * r + py * r * 0.42)
            b2 = QPointF(pt.x() - ux * r - px * r * 0.42,
                         pt.y() - uy * r - py * r * 0.42)
            if style == "closed":
                it = QGraphicsPolygonItem(QPolygonF([tip, b1, b2]))
                it.setBrush(col)
                it.setPen(QPen(col, lw))
                return it
            # open: a bare V. A polygon would close itself back across the
            # mouth and draw a triangle, so this is an explicitly open path.
            path = QPainterPath(b1)
            path.lineTo(tip)
            path.lineTo(b2)
            it = QGraphicsPathItem(path)
            it.setBrush(Qt.NoBrush)
            pen = QPen(col, lw)
            pen.setJoinStyle(Qt.MiterJoin)
            pen.setCapStyle(Qt.RoundCap)
            it.setPen(pen)
            return it
        if style == "ticks":
            t = r * 0.6
            a = QPointF(pt.x() + (px + ux) * t, pt.y() + (py + uy) * t)
            b = QPointF(pt.x() - (px + ux) * t, pt.y() - (py + uy) * t)
            it = QGraphicsLineItem(QLineF(a, b))
            it.setPen(QPen(col, lw))
            return it
        dr = r * 0.5
        it = QGraphicsEllipseItem(pt.x() - dr, pt.y() - dr, dr * 2, dr * 2)
        it.setBrush(col if style == "dots" else QColor(255, 255, 255))
        it.setPen(QPen(col, lw))
        return it

    def _update_pending(self):
        if not self._pending or not self._pending_items:
            return
        o, e = self._pending["origin"], self._pending["end"]
        line = self._pending_items[0]
        line.setLine(QLineF(o, e))
        for it in self._pending_items[1:]:
            try:
                self.scene().removeItem(it)
            except Exception:
                pass
        del self._pending_items[1:]
        weight = getattr(self.doc, "measure_weight", "normal")
        lw_pts = measure_border_width(weight)
        z = max(self.zoom, 0.05)
        # Scene units are screen pixels, so a width in PDF points is MULTIPLIED
        # by the zoom - the same conversion the Line/Arrow tool already uses.
        lw = lw_pts * z                      # pen width, in scene units
        # The head is drawn with the line's own pen width, so a thin line keeps
        # a thin head. Its LENGTH comes from the arrowhead-size setting for the
        # open V, which JustPages draws itself; the other styles are PDF symbols
        # sized by the viewer from the line weight, so the preview matches that.
        style_now = self._end_style()
        if style_now in ("open", "arrows"):
            r = measure_end_size_pts(
                getattr(self.doc, "measure_end_size", "normal")) * z
        else:
            r = lw_pts * 5.0 * z
        line.setPen(QPen(self._measure_qcolor((200, 0, 0)), lw))
        style = self._end_style()
        col = self._measure_qcolor((200, 0, 0))
        for pt, towards in ((o, e), (e, o)):
            it = self._make_end_item(pt, towards, style, col, r, lw)
            it.setZValue(line.zValue() + 1)
            self.scene().addItem(it)
            self._pending_items.append(it)
        what = "Scale line" if self.tool == "calibrate" else "Measurement"
        self._status(f"{what}: {self._pending_length()} \u2014 drag either end to "
                     "adjust, Enter or double-click to accept, Esc to cancel")

    def _pending_handle_at(self, sp):
        """Which endpoint, if any, the user is reaching for.

        Tested against the drawn glyph as well as the point itself: an arrow
        head sits BEHIND its endpoint, so a grab zone centred on the point
        alone misses the thing actually on screen.
        """
        if not self._pending:
            return None
        ends = self._pending_items[1:]
        for name, it in zip(("origin", "end"), ends):
            try:
                if it.contains(it.mapFromScene(sp)):
                    return name
            except Exception:
                pass
        # a grab zone of at least a few screen pixels, however thin the line
        r = max(10.0, measure_border_width(
            getattr(self.doc, "measure_weight", "normal")) * 6.0
            * max(self.zoom, 0.05))
        best, best_d = None, r * r
        for name in ("origin", "end"):
            pt = self._pending[name]
            d = (sp.x() - pt.x()) ** 2 + (sp.y() - pt.y()) ** 2
            if d <= best_d:
                best, best_d = name, d
        return best

    def _clear_pending(self, silent=False):
        for it in self._pending_items:
            try:
                self.scene().removeItem(it)
            except Exception:
                pass
        self._pending_items = []
        self._pending = None
        self._pending_drag = None
        if not silent:
            self._status("")

    def _accept_pending(self):
        if not self._pending:
            return False
        o, e = self._pending["origin"], self._pending["end"]
        self._clear_pending(silent=True)
        self._finish_line(o, e)
        return True

    def _finish_line(self, origin, end):
        page_idx, page_item = self._page_at(origin)
        if page_idx is None:
            return
        p1 = self._scene_to_pdf(page_item, origin)
        p2 = self._scene_to_pdf(page_item, end)
        dist = ((p1.x - p2.x) ** 2 + (p1.y - p2.y) ** 2) ** 0.5
        if dist < 2:
            return
        if self.tool in ("line", "arrow"):
            pr = self.doc.unrot_bounds(page_idx)    # keep the end on the same page
            p2 = fitz.Point(min(max(p2.x, pr.x0), pr.x1), min(max(p2.y, pr.y0), pr.y1))
            self.doc.add_line(page_idx, (p1.x, p1.y), (p2.x, p2.y), self.annot_color,
                              max(self.annot_width, 1.5), arrow=self.tool == "arrow")
            self._rerender_page(page_idx)
            self.documentChanged.emit()
            return
        if self.tool == "calibrate":
            length, ok = QInputDialog.getDouble(
                self, "Calibrate Scale",
                "Real length of the line you drew:", 10.0, 0.001, 1e6, 3)
            if not ok:
                return
            unit, ok = QInputDialog.getText(
                self, "Calibrate Scale", "Unit (e.g. ft, m, mm):", text=self.doc.unit)
            if not ok or not unit.strip():
                return
            self.doc.set_calibration(page_idx, dist, length, unit.strip())
            redrawn, legacy = self.doc.refresh_measurement_labels(page_idx)
            if redrawn:
                self._rerender_page(page_idx)
                self.documentChanged.emit()
            note = ("" if self.doc.meta_writable
                    else "  (this document can't be written, so the scale "
                         "applies to this session only)")
            updated = (f", {redrawn} measurement label"
                       f"{'' if redrawn == 1 else 's'} updated") if redrawn else ""
            if legacy:
                updated += (f", {legacy} older measurement"
                            f"{'' if legacy == 1 else 's'} left unchanged "
                            "(measured before this version)")
            self.window().statusBar().showMessage(
                f"Page {page_idx + 1} calibrated: 1 pt = "
                f"{self.doc.scale:.4f} {unit.strip()}{updated}{note}", 6000)
            if legacy:
                self.window()._maybe_legacy_notice(legacy)
        else:  # measure
            name = self.window()._ask_measure_label()
            value = self.doc.measure_distance(page_idx, (p1.x, p1.y),
                                              (p2.x, p2.y), name)
            self._rerender_page(page_idx)
            self.documentChanged.emit()
            said = f"Distance: {value}" + (f"   ({name})" if name else "")
            self.window().statusBar().showMessage(said, 4000)

    def _add_area_point(self, sp):
        page_idx, _ = self._page_at(sp)
        if page_idx is None:
            return
        if not self._area_pts:
            self._area_page = page_idx
        elif page_idx != self._area_page:
            return          # keep the polygon on one page
        self._area_pts.append(sp)
        dot = QGraphicsEllipseItem(sp.x() - 3, sp.y() - 3, 6, 6)
        dot.setBrush(self._measure_qcolor((0, 90, 200)))
        dot.setPen(QPen(QColor(255, 255, 255)))
        self.scene().addItem(dot)
        self._area_items.append(dot)
        if len(self._area_pts) >= 2:
            seg = QGraphicsLineItem(QLineF(self._area_pts[-2], self._area_pts[-1]))
            seg.setPen(QPen(self._measure_qcolor((0, 90, 200)), 2))
            self.scene().addItem(seg)
            self._area_items.append(seg)
        if self._area_preview is None:
            self._area_preview = QGraphicsLineItem()
            ghost = self._measure_qcolor((0, 90, 200))
            ghost.setAlpha(120)
            self._area_preview.setPen(QPen(ghost, 1, Qt.DashLine))
            self.scene().addItem(self._area_preview)

    def _finish_area(self):
        page_idx, page_item = self._page_at(self._area_pts[0])
        pts = [self._scene_to_pdf(page_item, p) for p in self._area_pts]
        self._clear_area()
        if page_idx is None:
            return
        name = self.window()._ask_measure_label()
        value = self.doc.measure_area(page_idx, [(p.x, p.y) for p in pts], name)
        self._rerender_page(page_idx)
        self.documentChanged.emit()
        said = f"Area: {value}" + (f"   ({name})" if name else "")
        self.window().statusBar().showMessage(said, 4000)

    def _clear_area(self):
        for it in self._area_items:
            self.scene().removeItem(it)
        if self._area_preview is not None:
            self.scene().removeItem(self._area_preview)
        self._area_items = []
        self._area_pts = []
        self._area_preview = None
        self._area_page = None

    def _place_pin(self, sp):
        page_idx, page_item = self._page_at(sp)
        if page_idx is None:
            return
        text, ok = QInputDialog.getText(self, "Issue Pin", "Describe the issue:")
        if not ok:
            return
        pt = self._scene_to_pdf(page_item, sp)
        num = self.doc.add_issue_pin(page_idx, (pt.x, pt.y), text)
        self._rerender_page(page_idx)
        self.documentChanged.emit()
        self.window().statusBar().showMessage(f"Added issue pin #{num}", 3000)

    def _place_stamp(self, sp):
        page_idx, page_item = self._page_at(sp)
        if page_idx is None:
            return
        text, color = self.stamp_spec
        pt = self._scene_to_pdf(page_item, sp)
        self.doc.add_stamp(page_idx, (pt.x, pt.y), text, color)
        self._rerender_page(page_idx)
        self.documentChanged.emit()

    def _place_photo(self, sp):
        page_idx, page_item = self._page_at(sp)
        if page_idx is None:
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Choose a photo", "",
            "Images (*.png *.jpg *.jpeg *.bmp *.gif *.tif *.tiff *.webp)")
        if not path:
            return
        data = _image_bytes_from_path(path)
        if data is None:
            self._status("That picture couldn't be opened")
            return
        pt = self._scene_to_pdf(page_item, sp)
        self._place_image_bytes(page_idx, (pt.x, pt.y), data, "Picture")

    def _apply_highlight(self, rect_scene, kind="highlight"):
        page_idx, page_item = self._page_at(rect_scene.center())
        if page_idx is None:
            return
        pdf_rect = self._scene_rect_to_pdf(page_item, rect_scene)
        if self.doc.highlight_rect(page_idx, pdf_rect, kind):
            self._rerender_page(page_idx)
            self.documentChanged.emit()

    def _selection_runs(self):
        """{page: [one rectangle per line]} for the current word selection."""
        runs = {}
        for page_idx, w in self._sel_words():
            key = (page_idx, w[2], w[3])
            runs[key] = (runs[key] | w[0]) if key in runs else fitz.Rect(w[0])
        by_page = {}
        for (p, _blk, _line), r in sorted(runs.items()):
            by_page.setdefault(p, []).append(r)
        return by_page

    def _on_word(self, sp):
        """True if the scene point is on (not merely near) a word."""
        page_idx, item = self._page_at(sp)
        if page_idx is None:
            return False
        p = self._scene_to_pdf(item, sp)
        for w in self._page_words(page_idx):
            r = w[0]
            if r.x0 - 1 <= p.x <= r.x1 + 1 and r.y0 - 1 <= p.y <= r.y1 + 1:
                return True
        return False

    # ---- links: follow in Pan mode, edit with the Link tool ----
    def _page_links(self, page_idx):
        if page_idx not in self._links_cache:
            self._links_cache[page_idx] = self.doc.page_links(page_idx)
        return self._links_cache[page_idx]

    def _link_at_scene(self, sp):
        page_idx, item = self._page_at(sp)
        if page_idx is None:
            return None, None
        pt = self._scene_to_pdf(item, sp)
        hit = None
        for l in self._page_links(page_idx):
            if (l["rect"] + (-1, -1, 1, 1)).contains(pt):
                hit = l
        return page_idx, hit

    def show_find_match(self, page_idx, rect):
        """Outline the current Find and Replace match."""
        self.clear_find_match()
        self.goto_page(page_idx)
        sr = self._pdf_rect_to_scene(page_idx, rect).adjusted(-2, -2, 2, 2)
        it = QGraphicsRectItem(sr)
        it.setPen(QPen(QColor(255, 138, 61), 2))
        it.setBrush(QColor(255, 138, 61, 50))
        it.setZValue(26)
        self.scene().addItem(it)
        self._find_item = it
        self.ensureVisible(sr, 40, 80)

    def clear_find_match(self):
        it = getattr(self, "_find_item", None)
        self._find_item = None
        if it is not None:
            try:
                self.scene().removeItem(it)
            except Exception:
                pass

    def clear_link_boxes(self):
        for it in self._link_items:
            try:
                self.scene().removeItem(it)
            except Exception:
                pass
        self._link_items = []

    def refresh_link_boxes(self):
        self.clear_link_boxes()
        if self.tool != "link" or not self.doc or not self.doc.doc:
            return
        pen = QPen(QColor(51, 144, 255), 1, Qt.DashLine)
        for i in range(len(self.page_items)):
            for l in self._page_links(i):
                it = QGraphicsRectItem(self._pdf_rect_to_scene(i, l["rect"]))
                it.setPen(pen)
                it.setBrush(QColor(51, 144, 255, 25))
                it.setZValue(25)
                self.scene().addItem(it)
                self._link_items.append(it)

    def _after_link_change(self):
        # links force the document to be re-read, so every page is redrawn
        self.relayout()
        self.documentChanged.emit()

    def _link_drawn(self, rect_scene):
        page_idx, item = self._page_at(rect_scene.center())
        if page_idx is None:
            return
        if rect_scene.width() < 6 and rect_scene.height() < 6:
            # a click, not a drag: change the link under it, if there is one
            p_idx, link = self._link_at_scene(rect_scene.center())
            if link is None:
                self._status("Drag a box over the words or area to link")
                return
            dlg = LinkDialog(self.window(), self.doc.page_count, link)
            if dlg.exec() != QDialog.Accepted:
                return
            if dlg.deleted:
                self.doc.delete_link(p_idx, link.get("xref"))
                self._status("Link deleted")
            else:
                kind, target = dlg.result_link()
                self.doc.update_link(p_idx, link.get("xref"), kind, target)
                self._status("Link changed")
            self._after_link_change()
            return
        rect = self._scene_rect_to_pdf(item, rect_scene) & self.doc.unrot_bounds(page_idx)
        dlg = LinkDialog(self.window(), self.doc.page_count)
        if dlg.exec() != QDialog.Accepted:
            return
        kind, target = dlg.result_link()
        self.doc.add_link(page_idx, rect, kind, target)
        self._after_link_change()
        self._status("Link added")

    def _ask_before_leaving(self, title, question, detail):
        """Same contract as following a link: nothing leaves JustPages unasked."""
        return QMessageBox.question(
            self.window(), title, "%s\n\n%s" % (question, detail)) == QMessageBox.Yes

    def _call_selection(self, number, shown):
        if self._ask_before_leaving(
                "Call", "Call this number?",
                "%s\n\nWindows hands this to whichever app makes calls, such as "
                "Phone Link. JustPages does not dial it itself, and if no app "
                "handles calls on this PC nothing will happen." % shown):
            QDesktopServices.openUrl(QUrl("tel:" + number))

    def _email_selection(self, addr):
        if self._ask_before_leaving(
                "Email", "Write an email to this address?", addr):
            QDesktopServices.openUrl(QUrl("mailto:" + addr))

    def _maps_selection(self, text):
        _key, label, url = maps_provider(
            getattr(self.window(), "_maps_provider", MAPS_DEFAULT))
        if self._ask_before_leaving(
                "Open in Maps", "Look this up in %s?" % label,
                "%s\n\nThis opens your browser at %s and sends the selected text to "
                "it. Nothing else about the document leaves your PC. You can choose a "
                "different maps site under File." % (text, label)):
            q = bytes(QUrl.toPercentEncoding(text)).decode("ascii")
            QDesktopServices.openUrl(QUrl(url % q))

    def follow_link(self, link):
        """Go where a link points. Web and email links are only opened after the
        reader says yes; links that open other files or programs are refused."""
        kind = link.get("kind")
        if kind == fitz.LINK_GOTO and link.get("page", -1) >= 0:
            self.goto_page(min(int(link["page"]), len(self.page_items) - 1))
            return
        if kind == fitz.LINK_NAMED:
            name = (link.get("name") or link.get("nameddest") or "").lower()
            cur = self.current_page()
            target = {"nextpage": cur + 1, "prevpage": cur - 1, "firstpage": 0,
                      "lastpage": len(self.page_items) - 1}.get(name)
            if target is not None:
                self.goto_page(max(0, min(target, len(self.page_items) - 1)))
            return
        if kind == fitz.LINK_URI:
            uri = (link.get("uri") or "").strip()
            if re.match(r"^(https?:|mailto:)", uri, re.I):
                what = "Write an email to" if uri.lower().startswith("mailto:") else "Open"
                shown = uri[7:] if uri.lower().startswith("mailto:") else uri
                if QMessageBox.question(
                        self.window(), "Link",
                        "%s this address?\n\n%s" % (what, shown)) == QMessageBox.Yes:
                    QDesktopServices.openUrl(QUrl(uri))
                return
            QMessageBox.information(self.window(), "Link",
                                    "JustPages doesn't open this kind of link:\n\n%s" % uri)
            return
        QMessageBox.information(
            self.window(), "Link",
            "This link opens another file or program, which JustPages doesn't do.")

    def _apply_crop(self, rect_scene):
        page_idx, item = self._page_at(rect_scene.center())
        if page_idx is None:
            return
        o = item.pos()
        z = self.zoom
        vis = fitz.Rect((rect_scene.left() - o.x()) / z, (rect_scene.top() - o.y()) / z,
                        (rect_scene.right() - o.x()) / z, (rect_scene.bottom() - o.y()) / z)
        if vis.width < 36 or vis.height < 36:
            self._status("Drag a bigger box - at least half an inch each way")
            return
        dlg = CropDialog(self.window(), self.doc.page_count, page_idx)
        if dlg.exec() != QDialog.Accepted:
            return
        idx = dlg.scope.indices()
        if not idx:
            self._status("No valid pages in that range")
            return
        n = self.doc.crop_pages(idx, page_idx, vis)
        self.relayout()
        self.goto_page(page_idx)
        self.documentChanged.emit()
        self._status("Cropped %d page%s" % (n, "" if n == 1 else "s") if n
                     else "Nothing cropped - the box would leave those pages too small")
        w = self.window()
        if hasattr(w, "_load_thumbnails"):
            w._load_thumbnails()

    def _apply_markup_selection(self, kind):
        by_page = self._selection_runs()
        self.clear_selection()
        if not by_page:
            self._status("No text there (a scanned page may need OCR first)")
            return
        self.doc.markup_runs(kind, by_page)
        for p in by_page:
            self._rerender_page(p)
        self.documentChanged.emit()

    def contextMenuEvent(self, ev):
        """Right-click on a Select Text selection: copy or mark it up."""
        if self.tool == "text" and self._sel_anchor is not None and self._sel_words():
            m = QMenu(self)
            entries = [("Copy", self._finish_selection), (None, None),
                       ("Highlight", lambda: self._apply_markup_selection("highlight")),
                       ("Underline", lambda: self._apply_markup_selection("underline")),
                       ("Strikethrough",
                        lambda: self._apply_markup_selection("strikeout"))]
            # what the selection can be handed to, if it looks like the right thing
            sel = " ".join((self._selection_text() or "").split())
            phone, email = _phone_number(sel), _email_address(sel)
            extras = []
            if phone:
                extras.append(("Call %s" % sel,
                               lambda n=phone, t=sel: self._call_selection(n, t)))
            if email:
                extras.append(("Write an email to %s" % email,
                               lambda a=email: self._email_selection(a)))
            elif sel and len(sel) <= 200:
                extras.append(("Open in %s" % maps_provider(
                                   getattr(self.window(), "_maps_provider",
                                           MAPS_DEFAULT))[1],
                               lambda t=sel: self._maps_selection(t)))
            if extras:
                entries.append((None, None))
                entries.extend(extras)
            for label, fn in entries:
                if label is None:
                    m.addSeparator()
                    continue
                act = QAction(label, m)
                act.triggered.connect(lambda checked=False, f=fn: f())
                m.addAction(act)
            m.exec(ev.globalPos())
            return
        super().contextMenuEvent(ev)

    def _place_quick_mark(self, sp):
        """Date, initials, tick or cross at the click - stays in the tool so a
        whole column of boxes can be ticked in a row."""
        page_idx, item = self._page_at(sp)
        if page_idx is None:
            return
        pt = self._scene_to_pdf(item, sp)
        st = self.text_style
        if self.tool in ("check", "cross"):
            self.doc.add_mark(page_idx, (pt.x, pt.y), self.tool,
                              max(10.0, st["fontsize"] * 1.2))
        else:
            if self.tool == "date":
                text = QLocale.system().toString(QDate.currentDate(), QLocale.ShortFormat)
            else:
                text = _load_initials()
                if not text:
                    text, ok = QInputDialog.getText(self.window(), "Initials",
                                                    "Your initials:")
                    text = (text or "").strip()
                    if not ok or not text:
                        return
                    _save_initials(text)
            page = self.doc.doc[page_idx]
            v = self.doc._to_vis(page, pt)          # laid out as the reader sees it
            box = self.doc.fit_text_rect(fitz.Rect(v.x, v.y, v.x + 1, v.y + 1), text,
                                         st["fontname"], st["fontsize"])
            w, h = box.width, box.height
            pr = page.rect
            x0 = min(max(v.x - w / 2, pr.x0), pr.x1 - w)
            y0 = min(max(v.y - h / 2, pr.y0), pr.y1 - h)
            self.doc.add_textbox(page_idx,
                                 self.doc._to_page(page, fitz.Rect(x0, y0, x0 + w, y0 + h)),
                                 text, st["fontname"], st["fontsize"], st["text_color"])
        self._rerender_page(page_idx)
        self.documentChanged.emit()

    def _apply_shape(self, rect_scene, kind):
        page_idx, page_item = self._page_at(rect_scene.center())
        if page_idx is None:
            return
        pdf_rect = self._scene_rect_to_pdf(page_item, rect_scene)
        if pdf_rect.width < 2 or pdf_rect.height < 2:
            return
        self.doc.add_shape(page_idx, pdf_rect,
                           "oval" if kind == "oval" else "rect",
                           self.annot_color, self.annot_width)
        self._rerender_page(page_idx)
        self.documentChanged.emit()
        # warn if a near-black rectangle merely covers real text (fake redaction)
        if kind == "rect" and max(self.annot_color) < 0.25 \
                and self.doc.text_under_rect(page_idx, pdf_rect):
            r = QMessageBox.warning(
                self, "This isn't real redaction",
                "You drew a black box over text, but the text underneath is still "
                "in the file and can be copied or recovered.\n\n"
                "Replace it with a permanent redaction?",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
            if r == QMessageBox.Yes:
                cx = (pdf_rect.x0 + pdf_rect.x1) / 2
                cy = (pdf_rect.y0 + pdf_rect.y1) / 2
                self.doc.delete_annot_at(page_idx, (cx, cy))   # remove the box
                self.doc.redact_rect(page_idx, pdf_rect)       # truly redact
                self._rerender_page(page_idx)
                self.documentChanged.emit()

    def _apply_redact(self, rect_scene):
        page_idx, page_item = self._page_at(rect_scene.center())
        if page_idx is None:
            return
        pdf_rect = self._scene_rect_to_pdf(page_item, rect_scene)
        if pdf_rect.width < 2 or pdf_rect.height < 2:
            return
        self.doc.redact_rect(page_idx, pdf_rect)
        self._rerender_page(page_idx)
        self.documentChanged.emit()

    def _place_note(self, scene_point):
        page_idx, page_item = self._page_at(scene_point)
        if page_idx is None:
            return
        text, ok = QInputDialog.getText(self, "Sticky Note", "Note text:")
        if not ok or not text:
            return
        pt = self._scene_to_pdf(page_item, scene_point)
        self.doc.add_note(page_idx, (pt.x, pt.y), text)
        self._rerender_page(page_idx)
        self.documentChanged.emit()

    def _delete_at(self, scene_point):
        page_idx, page_item = self._page_at(scene_point)
        if page_idx is None:
            return
        pt = self._scene_to_pdf(page_item, scene_point)
        if self.doc.delete_annot_at(page_idx, (pt.x, pt.y)):
            self._rerender_page(page_idx)
            self.documentChanged.emit()

    def _edit_text(self, scene_point):
        if self._text_editor is not None:
            self._commit_text_editor()      # a click elsewhere finishes the edit
            return
        page_idx, page_item = self._page_at(scene_point)
        if page_idx is None:
            return
        pt = self._scene_to_pdf(page_item, scene_point)
        block = self.doc.text_block_at(page_idx, (pt.x, pt.y))
        if not block:
            self._status("No text there. Scanned pages need Make Scanned Text "
                         "Searchable first; text boxes you added are edited with "
                         "Select Objects.")
            return
        if not all(ln["axis"] for ln in block["lines"]):
            self._status("This text is slanted, so it can't be edited here")
            return
        st = block["style"]
        style = {"fontname": "helv", "fontsize": st["size"], "text_color": st["color"],
                 "qt_family": _qt_family_for(st["font"], st["flags"]),
                 "bold": bool(st["flags"] & 16) or "bold" in st["font"].lower(),
                 "italic": bool(st["flags"] & 2) or "italic" in st["font"].lower()}
        self._open_text_editor(page_idx, block["bbox"], block["text"], style, None,
                               block=block)

    def _replace_image(self, scene_point):
        page_idx, page_item = self._page_at(scene_point)
        if page_idx is None:
            return
        pt = self._scene_to_pdf(page_item, scene_point)
        # a movable picture on top wins over one printed into the page
        obj = self.doc.object_at(page_idx, (pt.x, pt.y))
        info = self.doc.object_info(page_idx, obj) if obj is not None else None
        on_obj = bool(info and info["is_image"])
        if not on_obj and self.doc.image_at(page_idx, (pt.x, pt.y)) is None:
            QMessageBox.information(self, "Replace Image",
                                    "No picture under the cursor.")
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Choose replacement image", "",
            "Images (*.png *.jpg *.jpeg *.bmp *.gif *.tif *.tiff *.webp)")
        if not path:
            return
        data = _image_bytes_from_path(path)
        if data is None:
            self._status("That picture couldn't be opened")
            return
        try:
            if on_obj:
                xref = self.doc.replace_object_image(page_idx, obj, data)
            else:
                xref = self.doc.replace_page_image(page_idx, (pt.x, pt.y), data)
        except Exception as e:
            QMessageBox.warning(self, "Replace Image", "Couldn't replace it: %s" % e)
            return
        self._rerender_page(page_idx)
        self.documentChanged.emit()
        if xref is not None:
            self.requestTool.emit("select")
            self.select_object(page_idx, xref)

    def wheelEvent(self, ev):
        if ev.modifiers() & Qt.ControlModifier:
            self.set_zoom(self.zoom * (1.15 if ev.angleDelta().y() > 0 else 1 / 1.15))
            return
        super().wheelEvent(ev)


# ---------------------------------------------------------------------------
# Main window
# ---------------------------------------------------------------------------
# Every live MainWindow registers here so sibling windows aren't garbage
# collected and can be kept in step (e.g. the open-in-new-window preference).
_open_windows = []


# ---------------------------------------------------------------------------
# Shortcuts to synced folders (File > Open From, File > Save To)
# ---------------------------------------------------------------------------
# Read only, this computer only: nothing here signs in or goes online. It only
# finds folders that a sync program already keeps on this PC.

def _ini_unescape(text):
    """Undo the escaping Qt uses for values in its .ini style files."""
    def one(m):
        if m.group(1):
            return chr(int(m.group(1), 16) & 0xFFFF)
        return m.group(2) or ""             # a bare quote only wraps the value
    text = re.sub(r'\\x([0-9A-Fa-f]+)|\\(["\\])|"', one, text)
    # characters beyond U+FFFF are written as two halves
    return text.encode("utf-16-le", "surrogatepass").decode("utf-16-le", "replace")


def parse_nextcloud_folders(lines):
    """The synced folders named in nextcloud.cfg, given its lines as bytes.

    Only "localPath" values are decoded. The same file holds server and account
    names, so every other line is passed over and nothing else is ever returned.
    """
    out = []
    for raw in lines:
        key, eq, value = raw.partition(b"=")
        if not eq or key.strip().split(b"\\")[-1] != b"localPath":
            continue
        try:
            text = value.decode("utf-8")
        except UnicodeDecodeError:
            text = value.decode("latin-1")
        path = _ini_unescape(text.strip())
        if path and min(path) >= " ":       # control characters: a broken line
            out.append(path)
    return out


def folder_key(path):
    """Equal for two spellings of one folder: case, slashes, trailing slash."""
    return os.path.normcase(os.path.normpath(path)).rstrip("\\/")


def folder_name(path):
    """A folder's own name, or the whole path for the top of a drive."""
    path = os.path.normpath(path)
    return os.path.basename(path) or path


def label_folders(pairs):
    """(label, path) pairs for the menu: duplicates dropped, labels told apart.

    The first spelling of a folder wins. Folders sharing a label get their own
    name added, and the full path if even that does not tell them apart.
    """
    seen, rows = set(), []
    for label, path in pairs:
        key = folder_key(path)
        if key not in seen:
            seen.add(key)
            rows.append((label, os.path.normpath(path)))
    labels = [label for label, _path in rows]
    for extra in (folder_name, lambda path: path):
        low = [label.casefold() for label in labels]
        labels = ["%s (%s)" % (base, extra(path)) if low.count(low[i]) > 1
                  else labels[i]
                  for i, (base, path) in enumerate(rows)]
    return [(label, path) for label, (_base, path) in zip(labels, rows)]


def folders_present(paths, timeout=1.5):
    """The paths that are folders right now, in the order given.

    Windows can take many seconds to give up on a disconnected network drive,
    so each path is looked at on its own thread and one that has not answered in
    time counts as missing. The menu must open whatever state a drive is in.
    """
    found = set()

    def look(path):
        try:
            if os.path.isdir(path):
                found.add(path)
        except Exception:
            pass

    threads = [threading.Thread(target=look, args=(p,), daemon=True)
               for p in paths]
    for t in threads:
        t.start()
    deadline = time.monotonic() + timeout
    for t in threads:
        t.join(max(0.0, deadline - time.monotonic()))
    return [p for p in paths if p in found]


def _nextcloud_candidates():
    try:
        cfg = os.path.join(os.environ["APPDATA"], "Nextcloud", "nextcloud.cfg")
        with open(cfg, "rb") as f:
            return parse_nextcloud_folders(f)
    except Exception:
        return []               # not installed, or not readable


def _google_drive_candidates():
    out = []
    try:
        kernel32 = ctypes.WinDLL("kernel32")
        for d in QDir.drives():
            root = d.absoluteFilePath()
            # Google Drive appears as a local disk. Passing over missing (1),
            # network (4) and CD (5) drives avoids waiting on one that is
            # disconnected.
            if kernel32.GetDriveTypeW(
                    ctypes.c_wchar_p(root.replace("/", "\\"))) in (1, 4, 5):
                continue
            info = QStorageInfo(root)
            if info.isReady() and info.name().strip().casefold() == "google drive":
                out.append(os.path.join(root, "My Drive"))
    except Exception:
        pass
    out.append(os.path.join(os.path.expanduser("~"), "My Drive"))
    return out


def find_shortcut_folders(added):
    """(label, path) for every synced folder on this PC, then the reader's own."""
    pairs = [("Nextcloud", p) for p in _nextcloud_candidates()]
    pairs += [("Google Drive", p) for p in _google_drive_candidates()]
    pairs += [("OneDrive", os.environ.get(name, "")) for name in
              ("OneDriveConsumer", "OneDriveCommercial", "OneDrive")]
    pairs += [(folder_name(p), p) for p in added]
    pairs = [(label, p) for label, p in pairs if os.path.isabs(p)]
    present = set(folders_present([p for _label, p in pairs]))
    return label_folders([(label, p) for label, p in pairs if p in present])


# A selection only counts as a phone number or an email address when that is ALL
# it is. A paragraph that happens to contain a number is ambiguous - we would be
# guessing which part the reader meant - so it gets no Call entry.
_PHONE_RE = re.compile(r"^[+(]?\d[\d\s().+\-]{5,23}$")
_EMAIL_RE = re.compile(r"[^\s@]+@[^\s@]+\.[A-Za-z]{2,}")


# Where "Open in Maps" goes. Windows' own Maps app was retired in 2025, so there is
# no local map program to hand an address to - every one of these opens the
# reader's default browser.
MAPS_PROVIDERS = [
    ("google", "Google Maps", "https://www.google.com/maps/search/?api=1&query=%s"),
    ("bing", "Bing Maps", "https://www.bing.com/maps?q=%s"),
    ("osm", "OpenStreetMap", "https://www.openstreetmap.org/search?query=%s"),
]
MAPS_DEFAULT = "google"


def maps_provider(key):
    """(key, label, url template) for a stored key, falling back to the default."""
    for p in MAPS_PROVIDERS:
        if p[0] == key:
            return p
    return MAPS_PROVIDERS[0]


def _phone_number(text):
    """The selection as something dialable, or None."""
    t = " ".join(text.split())
    if not _PHONE_RE.match(t):
        return None
    digits = re.sub(r"\D", "", t)
    if not 7 <= len(digits) <= 15:
        return None
    return ("+" + digits) if t.startswith("+") else digits


def _email_address(text):
    t = " ".join(text.split())
    m = _EMAIL_RE.fullmatch(t)
    return m.group(0) if m else None


def _fit_on_screen(win, near=None):
    """Keep a window on a usable part of a real screen.

    Qt fixes a window's size before it knows which monitor it will appear on, so
    a default of 1100x800 can be taller than a laptop screen once Windows display
    scaling is applied, and the +40 cascade offset can start from a window on a
    different monitor. Either way the title bar ends up above the desktop or the
    left edge past it, and the window can only be rescued by dragging it.

    Call this AFTER show(): the frame margins are not known before that.
    """
    screen = near.screen() if near is not None else None
    if screen is None:
        screen = win.screen() or QApplication.primaryScreen()
    if screen is None:
        return
    avail = screen.availableGeometry()
    frame, inner = win.frameGeometry(), win.geometry()
    chrome_w = frame.width() - inner.width()        # left + right borders
    chrome_h = frame.height() - inner.height()      # title bar + borders
    w = max(400, min(inner.width(), avail.width() - chrome_w))
    h = max(300, min(inner.height(), avail.height() - chrome_h))
    if (w, h) != (inner.width(), inner.height()):
        win.resize(w, h)
    # win.x()/y() are the FRAME's top-left for a window, which is what move() sets
    fw, fh = w + chrome_w, h + chrome_h
    x = min(max(win.x(), avail.left()), max(avail.left(), avail.right() - fw + 1))
    y = min(max(win.y(), avail.top()), max(avail.top(), avail.bottom() - fh + 1))
    if (x, y) != (win.x(), win.y()):
        win.move(x, y)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        self.resize(1100, 800)

        self._tool_name = "pan"     # currently selected annotation tool
        self._loading_thumbs = False
        # Full Screen: _fs holds what to put back, and is None outside it. The
        # timers wait for the window to stop resizing before a view is zoomed.
        self._fs = None
        self._fs_pending = []
        self._fs_settle = QTimer(self)
        self._fs_restore = QTimer(self)
        self._fs_toast_timer = QTimer(self)
        for timer, ms, slot in ((self._fs_settle, 100, self._fs_fit_current),
                                (self._fs_restore, 100, self._fs_run_restore),
                                (self._fs_toast_timer, 3000, self._hide_fs_toast)):
            timer.setSingleShot(True)
            timer.setInterval(ms)
            timer.timeout.connect(slot)
        self._fs_toast = None
        self._recent = self._load_recent()
        self._settings = self._load_settings()
        self._theme = self._settings.get("theme")
        if self._theme not in ("light", "dark", "system"):
            # migrate the old boolean setting
            self._theme = "dark" if self._settings.get("dark") else "light"
        self._dark = False          # effective dark state, computed by _apply_theme
        self._safe_open = bool(self._settings.get("safe_open", False))
        self._protect_original = bool(self._settings.get("protect_original", True))
        self._open_in_new_window = bool(self._settings.get("open_in_new_window", False))
        self._confirm_close = bool(self._settings.get("confirm_close", True))
        self._print_in_tabbar = bool(self._settings.get("print_in_tabbar", False))
        self._measure_label_scale = float(
            self._settings.get("measure_label_scale", 1.0) or 1.0)
        self._last_measure_label = str(
            self._settings.get("last_measure_label", "") or "")
        self._measure_show_names = bool(
            self._settings.get("measure_show_names", True))
        self._measure_ends = self._settings.get("measure_ends", "none")
        if self._measure_ends == "arrows":
            self._measure_ends = "open"     # the name this setting used to use
        if self._measure_ends not in MEASURE_END_STYLES:
            self._measure_ends = "none"
        self._measure_weight = self._settings.get("measure_weight", "normal")
        if self._measure_weight not in MEASURE_WEIGHTS:
            self._measure_weight = "normal"
        self._measure_end_size = self._settings.get("measure_end_size", "normal")
        if self._measure_end_size not in MEASURE_END_SIZES:
            self._measure_end_size = "normal"
        mc = self._settings.get("measure_color")
        self._measure_color = tuple(mc) if isinstance(mc, (list, tuple)) \
            and len(mc) == 3 else None
        self._maps_provider = maps_provider(
            self._settings.get("maps_provider", MAPS_DEFAULT))[0]
        self._doc_state = self._settings.get("doc_state", {})
        if not isinstance(self._doc_state, dict):
            self._doc_state = {}
        # accessibility state
        self._invert = bool(self._settings.get("invert", False))
        self._focus_ruler = False
        self._magnifier = False
        self._tts = None
        self._tts_rate = float(self._settings.get("tts_rate", 0.0))
        self._reading_font = int(self._settings.get("reading_font", 14))
        self._stamp_spec = ("APPROVED", (0.13, 0.55, 0.13))

        # react to OS light/dark changes when in "Follow System" mode
        try:
            QApplication.instance().styleHints().colorSchemeChanged.connect(
                self._on_system_scheme)
        except Exception:
            pass

        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)
        self.tabs.setDocumentMode(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self.on_tab_changed)
        bar = self.tabs.tabBar()
        bar.setContextMenuPolicy(Qt.CustomContextMenu)
        bar.customContextMenuRequested.connect(self._tab_context_menu)
        # optional Print button at the right-hand end of the tab bar
        self.tabbar_print_btn = QToolButton(self.tabs)
        self.tabbar_print_btn.setText("Print")
        self.tabbar_print_btn.setToolTip("Print this document (Ctrl+P)")
        self.tabbar_print_btn.setAutoRaise(True)
        self.tabbar_print_btn.clicked.connect(self.print_document)
        self.tabs.setCornerWidget(self.tabbar_print_btn, Qt.TopRightCorner)
        self.tabbar_print_btn.setVisible(self._print_in_tabbar)
        self.setCentralWidget(self.tabs)

        self._build_thumbnails()
        self._build_forms_panel()
        self._build_takeoff_panel()
        self._build_recovery()
        self._build_properties_panel()
        self._build_reading_panel()
        self._build_toolbar()
        self._build_menubar()
        self.setStatusBar(QStatusBar())
        # Qt drops the shortcuts of actions that live only in a hidden menu bar,
        # which Full Screen has. Adding them to the window keeps them working.
        for a in self.findChildren(QAction):
            if not a.shortcut().isEmpty():
                self.addAction(a)
        # apply the saved theme explicitly (light is a real theme, not system default)
        self._apply_theme()
        self.on_tab_changed(-1)     # set initial enabled/title state
        _open_windows.append(self)

    # ---- current-tab helpers ----
    def current_view(self):
        return self.tabs.currentWidget()

    def current_doc(self):
        v = self.current_view()
        return v.doc if v else None

    # ---- recent files ----
    def _recent_path(self):
        base = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)
        d = os.path.join(base or os.path.expanduser("~"), "JustPages")
        os.makedirs(d, exist_ok=True)
        return os.path.join(d, "recent.json")

    def _load_recent(self):
        try:
            with open(self._recent_path(), encoding="utf-8") as f:
                data = json.load(f)
            return [p for p in data if isinstance(p, str)][:MAX_RECENT]
        except Exception:
            return []

    def _save_recent(self):
        try:
            with open(self._recent_path(), "w", encoding="utf-8") as f:
                json.dump(self._recent, f)
        except Exception:
            pass

    def _add_recent(self, path):
        path = os.path.abspath(path)
        if path in self._recent:
            self._recent.remove(path)
        self._recent.insert(0, path)
        self._recent = self._recent[:MAX_RECENT]
        self._save_recent()
        self._refresh_recent_menu()

    def _refresh_recent_menu(self):
        if not hasattr(self, "recent_menu"):
            return
        self.recent_menu.clear()
        if not self._recent:
            a = self.recent_menu.addAction("(none)")
            a.setEnabled(False)
            return
        for p in self._recent:
            a = self.recent_menu.addAction(os.path.basename(p))
            a.setToolTip(p)
            a.triggered.connect(lambda checked=False, p=p: self.open_file(p))
        self.recent_menu.addSeparator()
        self.recent_menu.addAction("Clear list", self._clear_recent)

    def _clear_recent(self):
        self._recent = []
        self._save_recent()
        self._refresh_recent_menu()

    # ---- settings (persisted) ----
    def _settings_path(self):
        base = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)
        d = os.path.join(base or os.path.expanduser("~"), "JustPages")
        os.makedirs(d, exist_ok=True)
        return os.path.join(d, "settings.json")

    def _load_settings(self):
        try:
            with open(self._settings_path(), encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _save_settings(self):
        try:
            with open(self._settings_path(), "w", encoding="utf-8") as f:
                json.dump(self._settings, f)
        except Exception:
            pass

    def _save_window_geometry(self):
        """Remember where this window was, for the next launch.

        Saves the FRAME position (what move() sets) with the CLIENT size (what
        resize() sets): mixing the two is what makes a remembered window creep
        down the screen by a title bar every time it is opened. A maximized
        window records only the flag and leaves the stored rect alone, so
        un-maximizing after a restore gives back the size you last chose.

        Writes by merging into the file on disk, not by dumping this window's
        copy: every window caches its own settings, so a plain _save_settings
        here could undo another window's change.
        """
        try:
            fresh = self._load_settings()
            fs = self._fs
            # In Full Screen, remember the window as it was before, never the
            # screen-sized one.
            if fs["maximized"] if fs else self.isMaximized():
                fresh["window_maximized"] = True
            else:
                fresh["window_maximized"] = False
                if fs:
                    fresh["window_rect"] = [fs["pos"][0], fs["pos"][1],
                                            fs["geom"].width(), fs["geom"].height()]
                else:
                    fresh["window_rect"] = [self.x(), self.y(),
                                            self.width(), self.height()]
            self._settings["window_maximized"] = fresh["window_maximized"]
            if "window_rect" in fresh:
                self._settings["window_rect"] = fresh["window_rect"]
            with open(self._settings_path(), "w", encoding="utf-8") as f:
                json.dump(fresh, f)
        except Exception:
            pass

    def restore_saved_geometry(self):
        """Put the window back where it was. Returns True if it should be shown
        maximized. Only the first window of the process uses this - siblings
        cascade from their parent instead, or they would all land in a stack.

        Call before show(); _fit_on_screen afterwards deals with a position that
        belonged to a monitor which is no longer attached.
        """
        rect = self._settings.get("window_rect")
        if (isinstance(rect, (list, tuple)) and len(rect) == 4
                and all(isinstance(v, int) for v in rect)
                and rect[2] >= 400 and rect[3] >= 300):
            self.resize(rect[2], rect[3])
            self.move(rect[0], rect[1])
        return bool(self._settings.get("window_maximized"))

    # ---- shortcuts to synced folders ----
    def _build_folder_menu(self, title, slot):
        """A File submenu listing the synced folders. `slot` gets the folder.

        Filled in each time it opens, never at startup.
        """
        menu = QMenu(title, self)
        menu.setToolTipsVisible(True)
        remove = QMenu("Remove a Folder", menu)
        remove.setToolTipsVisible(True)
        add = QAction("Add a Folder…", self)
        add.triggered.connect(lambda: self._add_shortcut_folder())
        menu.addAction(add)
        menu.aboutToShow.connect(
            lambda: self._fill_folder_menu(menu, add, remove, slot))
        return menu

    def _fill_folder_menu(self, menu, add, remove, slot):
        added = self._added_folders()
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            folders = find_shortcut_folders(added)
        except Exception:
            folders = []
        finally:
            QApplication.restoreOverrideCursor()
        menu.clear()
        for label, path in folders:
            a = menu.addAction(label.replace("&", "&&"))
            a.setToolTip(path)
            a.triggered.connect(
                lambda checked=False, p=path: self._use_shortcut_folder(p, slot))
        if not folders:
            menu.addAction("No synced folders found").setEnabled(False)
        menu.addSeparator()
        menu.addAction(add)
        # Lists every added folder, even one missing right now, or it could
        # never be taken off the list.
        remove.clear()
        for label, path in label_folders([(folder_name(p), p) for p in added]):
            a = remove.addAction(label.replace("&", "&&"))
            a.setToolTip(path)
            a.triggered.connect(
                lambda checked=False, p=path: self._remove_shortcut_folder(p))
        remove.menuAction().setEnabled(bool(added))
        menu.addMenu(remove)

    def _use_shortcut_folder(self, path, slot):
        if not folders_present([path]):
            QMessageBox.information(
                self, "Folder not found",
                f"JustPages can't find this folder now:\n{path}")
            return
        slot(path)

    def _added_folders(self):
        saved = self._settings.get("added_folders")
        if not isinstance(saved, list):
            return []
        return [p for p in saved if isinstance(p, str) and p]

    def _set_added_folders(self, folders):
        """Save the reader's list and give every open window the same one.

        Merged into the file on disk, like _save_window_geometry, so another
        window's settings are not undone.
        """
        for w in _open_windows:
            w._settings["added_folders"] = list(folders)
        self._settings["added_folders"] = list(folders)
        try:
            fresh = self._load_settings()
            fresh["added_folders"] = list(folders)
            with open(self._settings_path(), "w", encoding="utf-8") as f:
                json.dump(fresh, f)
        except Exception:
            pass

    def _add_shortcut_folder(self):
        path = QFileDialog.getExistingDirectory(self, "Add a Folder", "")
        if not path:
            return
        path = os.path.normpath(path)
        added = self._added_folders()
        listed = added + [p for _label, p in find_shortcut_folders(added)]
        if folder_key(path) in {folder_key(p) for p in listed}:
            self.statusBar().showMessage("That folder is already in the list.", 4000)
            return
        self._set_added_folders(added + [path])
        self.statusBar().showMessage(
            "Added to Open From and Save To: %s" % folder_name(path), 4000)

    def _remove_shortcut_folder(self, path):
        key = folder_key(path)
        self._set_added_folders(
            [p for p in self._added_folders() if folder_key(p) != key])
        self.statusBar().showMessage(
            "Removed from the list. The folder itself was not changed.", 4000)

    # ---- menubar / view ----
    def _build_menubar(self):
        mb = self.menuBar()

        filem = mb.addMenu("&File")
        a_open = QAction("Open…", self)
        a_open.setShortcut(QKeySequence("Ctrl+O"))
        a_open.triggered.connect(lambda: self.open_file())
        filem.addAction(a_open)
        self.open_from_menu = self._build_folder_menu(
            "Open From", lambda folder: self.open_file(start_dir=folder))
        filem.addMenu(self.open_from_menu)
        self.recent_menu = filem.addMenu("Open Recent")
        self._refresh_recent_menu()
        a_combine = QAction("Combine Files…", self)
        a_combine.triggered.connect(self.combine_files)
        filem.addAction(a_combine)
        filem.addSeparator()
        a_save = QAction("Save Changes", self)
        a_save.setShortcut(QKeySequence("Ctrl+S"))
        a_save.triggered.connect(self.save_file)
        filem.addAction(a_save)
        a_saveas = QAction("Save As…", self)
        a_saveas.setShortcut(QKeySequence("Ctrl+Shift+S"))
        a_saveas.triggered.connect(lambda: self.save_file_as())
        filem.addAction(a_saveas)
        self.save_to_menu = self._build_folder_menu(
            "Save To", lambda folder: self.save_file_as(start_dir=folder))
        filem.addMenu(self.save_to_menu)
        copym = filem.addMenu("Save a Copy")
        for label, slot in [
            ("Final Copy (make changes permanent)…", self.save_final_copy),
            ("Smaller Copy (reduce file size)…", self.save_smaller_copy),
            ("Private Copy (remove metadata)…", self.save_private_copy),
            ("Selected Pages…", self.save_selected_pages_cmd),
        ]:
            a = QAction(label, self)
            a.triggered.connect(slot)
            copym.addAction(a)
        exportm = filem.addMenu("Export To")
        for label, slot in [
            ("Word Document (.docx)…", self.export_word_cmd),
            ("Pictures (PNG or JPG)…", self.export_pictures_cmd),
            ("Plain Text (.txt)…", self.export_text_cmd),
        ]:
            a = QAction(label, self)
            a.triggered.connect(slot)
            exportm.addAction(a)
        filem.addSeparator()
        a_print = QAction("Print…", self)
        a_print.setShortcut(QKeySequence("Ctrl+P"))
        a_print.triggered.connect(self.print_document)
        filem.addAction(a_print)
        a_preview = QAction("Print Preview…", self)
        a_preview.setShortcut(QKeySequence("Ctrl+Shift+P"))
        a_preview.triggered.connect(self.print_preview)
        filem.addAction(a_preview)
        filem.addSeparator()
        self.protect_orig_act = QAction("Protect original (save edits to a copy)", self)
        self.protect_orig_act.setCheckable(True)
        self.protect_orig_act.setChecked(self._protect_original)
        self.protect_orig_act.toggled.connect(self._toggle_protect_original)
        filem.addAction(self.protect_orig_act)
        self.new_window_act = QAction("Open each file in a new window", self)
        self.new_window_act.setCheckable(True)
        self.new_window_act.setChecked(self._open_in_new_window)
        self.new_window_act.toggled.connect(self._toggle_open_in_new_window)
        filem.addAction(self.new_window_act)
        self._sync_new_window_act()
        self.confirm_close_act = QAction("Ask before closing with documents open", self)
        self.confirm_close_act.setCheckable(True)
        self.confirm_close_act.setChecked(self._confirm_close)
        self.confirm_close_act.toggled.connect(self._toggle_confirm_close)
        filem.addAction(self.confirm_close_act)
        self.recovery_act = QAction("Keep a recovery copy while editing", self)
        self.recovery_act.setCheckable(True)
        self.recovery_act.setChecked(_recovery_enabled)
        self.recovery_act.toggled.connect(self._toggle_recovery_enabled)
        filem.addAction(self.recovery_act)
        mapsm = filem.addMenu("Maps site for addresses")
        self.maps_group = QActionGroup(self)
        self.maps_group.setExclusive(True)
        for key, label, _url in MAPS_PROVIDERS:
            act = QAction(label, self)
            act.setCheckable(True)
            act.setData(key)
            act.setChecked(key == self._maps_provider)
            act.triggered.connect(
                lambda checked=False, k=key: self._set_maps_provider(k))
            self.maps_group.addAction(act)
            mapsm.addAction(act)
        filem.addSeparator()
        a_exit = QAction("Exit", self)
        a_exit.setShortcut(QKeySequence("Ctrl+Q"))
        a_exit.triggered.connect(self.close)
        filem.addAction(a_exit)

        editm = mb.addMenu("&Edit")
        editm.addAction(self.undo_act)
        editm.addAction(self.redo_act)
        editm.addSeparator()
        editm.addAction(self.act_select)
        editm.addAction(self.act_objselect)
        editm.addAction(self.act_pastepic)
        editm.addSeparator()
        a_find = QAction("Find…", self)
        a_find.setShortcut(QKeySequence("Ctrl+F"))
        a_find.triggered.connect(self._focus_find)
        editm.addAction(a_find)
        a_findnext = QAction("Find Next", self)
        a_findnext.setShortcut(QKeySequence("F3"))
        a_findnext.triggered.connect(self.search_next)
        editm.addAction(a_findnext)
        a_findprev = QAction("Find Previous", self)
        a_findprev.setShortcut(QKeySequence("Shift+F3"))
        a_findprev.triggered.connect(self.search_prev)
        editm.addAction(a_findprev)
        editm.addAction(self.act_findreplace)
        editm.addSeparator()
        editm.addAction(self.act_edittext)

        viewm = mb.addMenu("&View")
        a_zin = QAction("Zoom In", self)
        a_zin.setShortcut(QKeySequence("Ctrl++"))
        a_zin.triggered.connect(lambda: self._zoom(1.15))
        viewm.addAction(a_zin)
        a_zout = QAction("Zoom Out", self)
        a_zout.setShortcut(QKeySequence("Ctrl+-"))
        a_zout.triggered.connect(lambda: self._zoom(1 / 1.15))
        viewm.addAction(a_zout)
        a_fit = QAction("Fit Width", self)
        a_fit.setShortcut(QKeySequence("Ctrl+0"))
        a_fit.triggered.connect(self._fit_width)
        viewm.addAction(a_fit)
        a_fitpage = QAction("Fit Page", self)
        a_fitpage.setShortcut(QKeySequence("Ctrl+9"))
        a_fitpage.triggered.connect(self._fit_page)
        viewm.addAction(a_fitpage)
        self.fullscreen_act = QAction("Full Screen", self)
        self.fullscreen_act.setCheckable(True)
        self.fullscreen_act.setShortcut(QKeySequence("F11"))
        self.fullscreen_act.setAutoRepeat(False)
        self.fullscreen_act.toggled.connect(self._toggle_full_screen)
        viewm.addAction(self.fullscreen_act)
        viewm.addSeparator()
        self.print_tabbar_act = QAction("Show Print in the tab bar", self)
        self.print_tabbar_act.setCheckable(True)
        self.print_tabbar_act.setChecked(self._print_in_tabbar)
        self.print_tabbar_act.toggled.connect(self._toggle_print_in_tabbar)
        viewm.addAction(self.print_tabbar_act)
        viewm.addSeparator()
        # keyboard navigation
        a_goto = QAction("Go to Page…", self)
        a_goto.setShortcut(QKeySequence("Ctrl+G"))
        a_goto.triggered.connect(self.goto_page_dialog)
        viewm.addAction(a_goto)
        a_first = QAction("First Page", self)
        a_first.setShortcut(QKeySequence("Ctrl+Home"))
        a_first.triggered.connect(lambda: self._goto(0))
        viewm.addAction(a_first)
        a_last = QAction("Last Page", self)
        a_last.setShortcut(QKeySequence("Ctrl+End"))
        a_last.triggered.connect(lambda: self._goto(-1))
        viewm.addAction(a_last)
        viewm.addSeparator()
        theme_menu = viewm.addMenu("Theme")
        self._theme_group = QActionGroup(self)
        self._theme_group.setExclusive(True)
        self._theme_actions = {}
        for label, mode in [("Light", "light"), ("Dark", "dark"),
                            ("High Contrast", "contrast"),
                            ("Follow System", "system")]:
            a = QAction(label, self)
            a.setCheckable(True)
            a.triggered.connect(lambda checked=False, m=mode: self.set_theme(m))
            self._theme_group.addAction(a)
            theme_menu.addAction(a)
            self._theme_actions[mode] = a

        viewm.addSeparator()
        # Each dock's own toggleViewAction is already checkable and already kept in
        # step with the dock in both directions by Qt. Do NOT hand-roll this with
        # QAction.triggered -> dock.setVisible: triggered has a no-argument overload
        # and PySide6 binds to it, so setVisible is called with nothing at all.
        self.act_pages_panel = self.pages_dock.toggleViewAction()
        self.act_pages_panel.setText("Pages")
        self.act_pages_panel.setShortcut(QKeySequence("F4"))
        viewm.addAction(self.act_pages_panel)
        self.act_forms_panel = self.forms_dock.toggleViewAction()
        self.act_forms_panel.setText("Form Fields")
        self.act_forms_panel.setShortcut(QKeySequence("F6"))   # F5 is Read Aloud
        viewm.addAction(self.act_forms_panel)
        self.forms_dock.visibilityChanged.connect(self._on_forms_visibility)
        self.act_props_panel = self.props_dock.toggleViewAction()
        self.act_props_panel.setText("Properties")
        self.act_props_panel.setShortcut(QKeySequence("F7"))
        viewm.addAction(self.act_props_panel)
        self.act_bm_panel = self.bookmarks_dock.toggleViewAction()
        self.act_bm_panel.setText("Bookmarks")
        self.act_bm_panel.setShortcut(QKeySequence("F8"))
        viewm.addAction(self.act_bm_panel)
        self.act_takeoff_panel = self.takeoff_dock.toggleViewAction()
        self.act_takeoff_panel.setText("Takeoff")
        self.act_takeoff_panel.setShortcut(QKeySequence("F9"))
        viewm.addAction(self.act_takeoff_panel)

        toolsm = mb.addMenu("&Tools")
        toolsm.addAction(self.act_select)
        toolsm.addAction(self.act_objselect)
        toolsm.addAction(self.act_pan)
        toolsm.addSeparator()
        insert_sub = toolsm.addMenu("Insert")
        for a in (self.act_addtext, self.act_addpicture, self.act_pastepic,
                  self.act_link, None,
                  self.act_signature, self.act_newsig, self.act_delsig, None,
                  self.act_date, self.act_initials, self.act_check, self.act_cross,
                  self.act_setinitials):
            if a is None:
                insert_sub.addSeparator()
            else:
                insert_sub.addAction(a)
        toolsm.addSeparator()
        for a in (self.act_highlight, self.act_underline, self.act_strike,
                  self.act_pen, self.act_note, self.act_rect, self.act_oval,
                  self.act_line, self.act_arrow, self.act_delete):
            toolsm.addAction(a)
        toolsm.addAction(self.act_color)
        toolsm.addSeparator()
        for a in (self.act_edittext, self.act_replaceimg, self.act_redact):
            toolsm.addAction(a)
        toolsm.addSeparator()
        pages_sub = toolsm.addMenu("Pages")
        for text, slot in self._page_ops():
            if text is None:
                pages_sub.addSeparator()
            else:
                pa = QAction(text, self)
                pa.triggered.connect(slot)
                pages_sub.addAction(pa)
        toolsm.addSeparator()
        a_ocr = QAction("Make Scanned Text Searchable…", self)
        a_ocr.triggered.connect(self.run_ocr)
        toolsm.addAction(a_ocr)

        protectm = mb.addMenu("&Protect")
        for label, slot in [
            ("Add Password…", self.add_password),
            ("Remove Password…", self.remove_password_cmd),
            ("Remove Private Information (metadata)", self.remove_metadata_cmd),
            (None, None),
            ("Document Safety Report…", self.safety_report),
            ("Share-Safe Check…", self.share_safe_check),
        ]:
            if label is None:
                protectm.addSeparator()
                continue
            a = QAction(label, self)
            a.triggered.connect(slot)
            protectm.addAction(a)
        protectm.addSeparator()
        self.safe_open_act = QAction("Safe Open (block active content)", self)
        self.safe_open_act.setCheckable(True)
        self.safe_open_act.setChecked(self._safe_open)
        self.safe_open_act.toggled.connect(self._toggle_safe_open)
        protectm.addAction(self.safe_open_act)
        a_clear = QAction("Clear Recent History", self)
        a_clear.triggered.connect(self._clear_recent)
        protectm.addAction(a_clear)

        accm = mb.addMenu("&Accessibility")
        a_read = QAction("Read Current Page Aloud", self)
        a_read.setShortcut(QKeySequence("F5"))
        a_read.triggered.connect(self.read_aloud)
        accm.addAction(a_read)
        a_stop = QAction("Stop Reading", self)
        a_stop.setShortcut(QKeySequence("Shift+F5"))
        a_stop.triggered.connect(self.stop_reading)
        accm.addAction(a_stop)
        speed_menu = accm.addMenu("Reading Speed")
        sg = QActionGroup(self)
        sg.setExclusive(True)
        for label, rate in [("Slow", -0.4), ("Normal", 0.0), ("Fast", 0.5)]:
            a = QAction(label, self)
            a.setCheckable(True)
            a.setChecked(abs(rate - self._tts_rate) < 1e-6)
            a.triggered.connect(lambda checked=False, r=rate: self._set_tts_rate(r))
            sg.addAction(a)
            speed_menu.addAction(a)
        accm.addSeparator()
        self.reading_mode_act = QAction("Reading Mode (reflow text)", self)
        self.reading_mode_act.setCheckable(True)
        self.reading_mode_act.toggled.connect(self._toggle_reading_mode)
        accm.addAction(self.reading_mode_act)
        self.invert_act = QAction("Invert Page Colours", self)
        self.invert_act.setCheckable(True)
        self.invert_act.setShortcut(QKeySequence("Ctrl+I"))
        self.invert_act.setChecked(self._invert)
        self.invert_act.toggled.connect(self._toggle_invert)
        accm.addAction(self.invert_act)
        self.ruler_act = QAction("Focus Ruler", self)
        self.ruler_act.setCheckable(True)
        self.ruler_act.toggled.connect(self._toggle_ruler)
        accm.addAction(self.ruler_act)
        self.magnifier_act = QAction("Magnifier", self)
        self.magnifier_act.setCheckable(True)
        self.magnifier_act.toggled.connect(self._toggle_magnifier)
        accm.addAction(self.magnifier_act)
        accm.addSeparator()
        a_check = QAction("Check Accessibility…", self)
        a_check.triggered.connect(self.check_accessibility)
        accm.addAction(a_check)

        constrm = mb.addMenu("&Construction")

        def ctool(label, name):
            a = QAction(label, self)
            a.setCheckable(True)
            a.triggered.connect(lambda checked=False, n=name: self.set_tool(n))
            self.tool_group.addAction(a)
            constrm.addAction(a)
            return a

        ctool("Calibrate Scale…", "calibrate")
        ctool("Measure Distance", "measure")
        ctool("Measure Area", "area")
        constrm.addSeparator()
        ctool("Add Issue Pin", "pin")
        stampm = constrm.addMenu("Stamp")
        for label in ("APPROVED", "COMPLETED", "DEFICIENCY"):
            a = QAction(label.title(), self)
            a.setCheckable(True)
            a.triggered.connect(lambda checked=False, l=label: self._choose_stamp(l))
            self.tool_group.addAction(a)
            stampm.addAction(a)
        a_custom = QAction("Custom…", self)
        a_custom.triggered.connect(self._custom_stamp)
        stampm.addAction(a_custom)
        ctool("Add Photo", "photo")
        constrm.addSeparator()
        # the same action as the toolbar's Select Objects: moving a measurement
        # is part of this workflow, so it belongs in this menu too
        a_csel = QAction("Select / Move Objects", self)
        a_csel.setCheckable(True)
        a_csel.triggered.connect(lambda checked=False: self.set_tool("select"))
        self.tool_group.addAction(a_csel)
        constrm.addAction(a_csel)
        constrm.addSeparator()
        a_take = QAction("Export Takeoff (CSV)…", self)
        a_take.triggered.connect(self.export_takeoff)
        constrm.addAction(a_take)
        a_sum = QAction("Export Annotation Summary…", self)
        a_sum.triggered.connect(self.export_summary)
        constrm.addAction(a_sum)
        a_cal0 = QAction("Clear Calibration", self)
        a_cal0.triggered.connect(self.clear_calibration_cmd)
        constrm.addAction(a_cal0)
        constrm.addSeparator()
        sizem = constrm.addMenu("Measurement Label Size")
        self._label_size_group = QActionGroup(self)
        for lbl, mult in (("Small", 0.75), ("Normal", 1.0),
                          ("Large", 1.5), ("Extra Large", 2.0)):
            a = QAction(lbl, self)
            a.setCheckable(True)
            a.setChecked(abs(self._measure_label_scale - mult) < 0.01)
            a.triggered.connect(
                lambda checked=False, m=mult: self._set_measure_label_scale(m))
            self._label_size_group.addAction(a)
            sizem.addAction(a)
        a_names = QAction("Show Names on Measurements", self)
        a_names.setCheckable(True)
        a_names.setChecked(self._measure_show_names)
        a_names.triggered.connect(
            lambda checked: self._set_measure_show_names(checked))
        constrm.addAction(a_names)
        endm = constrm.addMenu("Measurement Line Ends")
        self._ends_group = QActionGroup(self)
        for lbl, key in (("Plain line", "none"),
                         ("Arrow (open V)", "open"),
                         ("Arrow (filled triangle)", "closed"),
                         ("Dots", "dots"), ("Ticks", "ticks")):
            a = QAction(lbl, self)
            a.setCheckable(True)
            a.setChecked(self._measure_ends == key)
            a.triggered.connect(
                lambda checked=False, k=key: self._set_measure_ends(k))
            self._ends_group.addAction(a)
            endm.addAction(a)
        esm = constrm.addMenu("Arrowhead Size")
        self._endsize_group = QActionGroup(self)
        for lbl, key in (("Small", "small"), ("Normal", "normal"),
                         ("Large", "large"), ("Huge", "huge")):
            a = QAction(lbl, self)
            a.setCheckable(True)
            a.setChecked(self._measure_end_size == key)
            a.triggered.connect(
                lambda checked=False, k=key: self._set_measure_end_size(k))
            self._endsize_group.addAction(a)
            esm.addAction(a)
        wm = constrm.addMenu("Measurement Line Weight")
        self._weight_group = QActionGroup(self)
        for lbl, key in (("Thin", "thin"), ("Normal", "normal"),
                         ("Thick", "thick"), ("Extra thick", "extra")):
            a = QAction(lbl, self)
            a.setCheckable(True)
            a.setChecked(self._measure_weight == key)
            a.triggered.connect(
                lambda checked=False, k=key: self._set_measure_weight(k))
            self._weight_group.addAction(a)
            wm.addAction(a)
        a_mcol = QAction("Measurement Colour\u2026", self)
        a_mcol.triggered.connect(self._choose_measure_color)
        constrm.addAction(a_mcol)
        a_mcol0 = QAction("Reset Measurement Colour", self)
        a_mcol0.triggered.connect(lambda: self._set_measure_color(None))
        constrm.addAction(a_mcol0)

        helpm = mb.addMenu("&Help")
        a_unlock = QAction("Unlock JustPages…", self)
        a_unlock.triggered.connect(self.show_license)
        helpm.addAction(a_unlock)
        a_licstat = QAction("Licence Status…", self)
        a_licstat.triggered.connect(self.show_license)
        helpm.addAction(a_licstat)
        helpm.addSeparator()
        a_about = QAction("About JustPages", self)
        a_about.triggered.connect(self.show_about)
        helpm.addAction(a_about)

    # ---- licensing ----
    def show_license(self):
        LicenseDialog(self).exec()

    def _tabs_unlocked(self):
        """Whether this window may hold more than one document at a time.

        Reading is never gated: without a licence every file simply opens in its
        own window, as many as the reader likes. What a licence buys is TABS -
        several documents inside one window. This replaced an earlier gate that
        counted documents across every window and refused to open a second one
        at all (changed 2026-11-05).
        """
        return license_unlocked() or self.tabs.count() < FREE_TABS_LIMIT

    def _offer_tabs_licence(self):
        """Explain what a licence buys when the reader asks for tabs. Returns
        True if they unlocked it here and now."""
        st = license_state()
        why = ("Your licence has expired." if st["status"] == "expired"
               else "Your %d-day trial has ended." % TRIAL_DAYS)
        box = QMessageBox(self)
        box.setWindowTitle("JustPages")
        box.setIcon(QMessageBox.Information)
        box.setText(
            "Opening documents is always free, and you can have as many open at "
            "once as you like - each one in its own window.\n\n%s\n\n"
            "A $4.99 licence, valid 2 years from activation, lets you keep several "
            "documents as tabs inside one window." % why)
        unlock = box.addButton("Unlock\u2026", QMessageBox.AcceptRole)
        box.addButton("Not now", QMessageBox.RejectRole)
        box.exec()
        if box.clickedButton() is unlock:
            self.show_license()
            for w in _open_windows:
                w._sync_new_window_act()
            return license_unlocked()
        return False

    def show_about(self):
        QMessageBox.about(
            self, "About JustPages",
            f"<b>JustPages</b> — PDF Reader and Editor<br>"
            f"Version {APP_VERSION}<br><br>"
            "A simple, privacy-first PDF reader and editor for Windows.<br>"
            "HackitzLabs<br><br>"
            "Free software under the "
            "<a href='https://www.gnu.org/licenses/agpl-3.0.html'>GNU AGPL v3</a>."
            "<br>Source code: "
            f"<a href='{SOURCE_URL}'>{SOURCE_URL}</a><br>"
            "Uses PyMuPDF (AGPL-3.0) and PySide6 (LGPL-3.0).")

    # ---- construction commands ----
    def _choose_stamp(self, label):
        color = PdfDocument.STAMP_COLORS.get(label, (0.9, 0.5, 0.1))
        self._stamp_spec = (label, color)
        for i in range(self.tabs.count()):
            self.tabs.widget(i).stamp_spec = (label, color)
        self.set_tool("stamp")
        self.statusBar().showMessage(f"Stamp: {label} — click to place", 4000)

    def _custom_stamp(self):
        text, ok = QInputDialog.getText(self, "Custom Stamp", "Stamp text:")
        if not ok or not text.strip():
            return
        self._choose_stamp(text.strip().upper())

    def _ask_measure_label(self):
        """Ask what this measurement IS. Returns the name, "" for none.

        Pre-filled with the last one used, so measuring a run of walls is a
        row of Enters rather than a row of decisions.

        Cancel means "no name", NOT "throw the measurement away". By the time
        this dialog appears the user has already accepted the line, and a
        dialog must never be able to destroy finished work. Pressing Escape
        BEFORE accepting is the way to abandon a measurement.
        """
        name, ok = QInputDialog.getText(
            self, "Label this measurement",
            "What is it?   (optional - leave blank for none)",
            text=self._last_measure_label)
        if not ok:
            return ""
        # one line, no runs of spaces, and bounded: this goes into a PDF
        # string and into a column of totals
        name = " ".join((name or "").split())[:80]
        if name != self._last_measure_label:
            self._last_measure_label = name
            self._settings["last_measure_label"] = name
            self._save_settings()
        return name

    def _apply_measure_prefs(self, doc=None):
        """Push the measurement appearance preferences onto open documents."""
        docs = [doc] if doc is not None else [
            self.tabs.widget(i).doc for i in range(self.tabs.count())]
        for d in docs:
            if d is None:
                continue
            d.label_scale = self._measure_label_scale
            d.measure_color = self._measure_color
            d.measure_ends = self._measure_ends
            d.measure_weight = self._measure_weight
            d.measure_end_size = self._measure_end_size
            d.show_measure_names = self._measure_show_names

    def _resweep_labels(self, what):
        """Rewrite every measurement label in the current document.

        A change to how labels LOOK has to be visible at once - waiting until
        the next edit would make the setting look broken. Shared by every such
        setting, so they all behave the same and all land in one undo step.
        """
        v = self.current_view()
        doc = self.current_doc()
        redrawn = 0
        if v and doc and doc.doc:
            doc._snapshot()     # the sweep rewrites labels; undo must cover it
            for i in range(doc.page_count):
                redrawn += doc.refresh_measurement_labels(i)[0]
            if redrawn:
                v.relayout()
                v.documentChanged.emit()
        self.statusBar().showMessage(
            what
            + (f" \u2014 {redrawn} label{'' if redrawn == 1 else 's'} updated"
               if redrawn else ""), 4000)
        return redrawn

    def _set_measure_show_names(self, on):
        self._measure_show_names = bool(on)
        self._settings["measure_show_names"] = self._measure_show_names
        self._save_settings()
        self._apply_measure_prefs()
        self._resweep_labels("Names on measurements "
                             + ("shown" if self._measure_show_names
                                else "hidden"))

    def _set_measure_label_scale(self, mult):
        self._measure_label_scale = float(mult)
        self._settings["measure_label_scale"] = self._measure_label_scale
        self._save_settings()
        self._apply_measure_prefs()
        self._resweep_labels("Measurement label size set")

    def _set_measure_ends(self, style):
        self._measure_ends = style if style in MEASURE_END_STYLES else "none"
        self._settings["measure_ends"] = self._measure_ends
        self._save_settings()
        self._apply_measure_prefs()
        self.statusBar().showMessage(
            "Measurement line ends set \u2014 applies to new distance measurements",
            4000)

    def _set_measure_end_size(self, size):
        self._measure_end_size = size if size in MEASURE_END_SIZES else "normal"
        self._settings["measure_end_size"] = self._measure_end_size
        self._save_settings()
        self._apply_measure_prefs()
        self.statusBar().showMessage(
            "Arrowhead size set \u2014 applies to the open-V style, which "
            "JustPages draws itself; the other styles are sized by the line "
            "weight, because PDF gives their symbols no size of their own",
            6000)

    def _set_measure_weight(self, weight):
        self._measure_weight = weight if weight in MEASURE_WEIGHTS else "normal"
        self._settings["measure_weight"] = self._measure_weight
        self._save_settings()
        self._apply_measure_prefs()
        self.statusBar().showMessage(
            "Measurement line weight set \u2014 this also sizes the arrowheads, "
            "since a PDF line end takes its size from the line", 5000)

    def _set_measure_color(self, rgb):
        self._measure_color = rgb
        self._settings["measure_color"] = list(rgb) if rgb else None
        self._save_settings()
        self._apply_measure_prefs()
        self.statusBar().showMessage(
            "Measurement colour set \u2014 it applies to new measurements"
            if rgb else
            "Measurement colour reset to the defaults (red for distance, "
            "blue for area)", 5000)

    def _choose_measure_color(self):
        cur = self._measure_color or (0.85, 0.1, 0.1)
        col = QColorDialog.getColor(QColor.fromRgbF(*cur), self,
                                    "Measurement colour")
        if col.isValid():
            self._set_measure_color((col.redF(), col.greenF(), col.blueF()))

    def clear_calibration_cmd(self):
        doc = self.current_doc()
        view = self.current_view()
        if doc and view:
            page = view.current_page()
            doc.clear_calibration(page)
            redrawn, legacy = doc.refresh_measurement_labels(page)
            if redrawn:
                view.relayout()
                view.documentChanged.emit()
            extra = (f", {redrawn} label{'' if redrawn == 1 else 's'} rewritten"
                     if redrawn else "")
            if legacy:
                extra += (f", {legacy} older measurement"
                          f"{'' if legacy == 1 else 's'} left unchanged")
            self.statusBar().showMessage(
                f"Calibration cleared on page {page + 1} — measurements "
                f"there are shown in inches{extra}", 5000)
            if legacy:
                self._maybe_legacy_notice(legacy)

    def export_takeoff(self):
        """Write the takeoff to a CSV a quote can be built from."""
        doc = self.current_doc()
        if not doc or not doc.doc:
            return False
        try:
            rows = doc.takeoff_rows()
        except Exception as e:
            QMessageBox.critical(self, "Export failed", str(e))
            return False
        if not rows:
            QMessageBox.information(
                self, "Export Takeoff",
                "Nothing measured on this drawing yet.\n\n"
                "Calibrate a page, then measure distances or areas.")
            return False
        groups = group_takeoff(rows)
        base = doc.path or doc.source_path
        default = (os.path.splitext(base)[0] + "_takeoff.csv") if base else ""
        path, _ = QFileDialog.getSaveFileName(
            self, "Export Takeoff", default, "CSV file (*.csv)")
        if not path:
            return False
        if not path.lower().endswith(".csv"):
            path += ".csv"
        try:
            # utf-8-SIG, not plain utf-8: Excel misreads a BOM-less UTF-8 CSV,
            # and a unit like m² comes out mangled. This file is opened in
            # Excel by definition.
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f)
                for row in takeoff_csv_rows(groups):
                    w.writerow(row)
        except Exception as e:
            QMessageBox.critical(self, "Export failed", str(e))
            return False
        legacy = sum(1 for r in rows if r.get("legacy"))
        note = ("" if not legacy else
                f"  {legacy} measurement{'' if legacy == 1 else 's'} predating "
                "labelling are marked in the file")
        self.statusBar().showMessage(
            f"Exported {len(rows)} measurement"
            f"{'' if len(rows) == 1 else 's'} in {len(groups)} group"
            f"{'' if len(groups) == 1 else 's'} to "
            f"{os.path.basename(path)}.{note}", 7000)
        return True

    def _confirm_takeoff_loss(self, doc, what):
        """Ask before a copy throws the takeoff away. True means go ahead.

        `what` is "flatten" - the measurements are baked into the page and
        stop being measurements - or "scale", where they survive but the page
        calibration does not, so JustPages reads them in paper inches.

        Both need saying out loud for the same reason: the numbers still LOOK
        right on the copy. Nothing on the page changes. That is exactly why
        losing the takeoff this way would go unnoticed until someone needed to
        rebuild a quote from it.
        """
        try:
            n = len(doc.takeoff_rows())
        except Exception:
            n = 0
        if not n:
            return True             # nothing to lose, so nothing to ask about
        many = "" if n == 1 else "s"
        if what == "flatten":
            body = (f"This copy will have the {n} measurement{many} on this "
                    "drawing baked into the page.\n\n"
                    "The numbers stay printed on the sheet, but they stop "
                    "being measurements: the Takeoff panel will be empty in "
                    "the copy, and the totals cannot be rebuilt from it.\n\n"
                    "Your open document is not changed.")
        else:
            body = (f"This copy keeps the {n} measurement{many} on this "
                    "drawing, but removes each page's scale along with the "
                    "other private information.\n\n"
                    "Opened in JustPages, the copy reads those measurements "
                    "in paper inches rather than real units, until someone "
                    "calibrates it again.\n\n"
                    "Your open document is not changed.")
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Warning)
        box.setWindowTitle("The takeoff will not survive this copy")
        box.setText(body)
        export = box.addButton("Export the takeoff first…",
                               QMessageBox.ActionRole)
        go = box.addButton("Continue", QMessageBox.AcceptRole)
        box.addButton("Cancel", QMessageBox.RejectRole)
        box.setDefaultButton(export)
        box.exec()
        clicked = box.clickedButton()
        if clicked is export:
            # If the export did not actually happen - they cancelled the file
            # dialog, or it failed - do NOT then go on to destroy the takeoff.
            # Losing it while believing you had saved it is the worst outcome
            # available here.
            return bool(self.export_takeoff())
        return clicked is go

    def export_summary(self):
        doc = self.current_doc()
        if not doc or not doc.doc:
            return
        rows = doc.annotation_summary()
        if not rows:
            QMessageBox.information(self, "Annotation Summary",
                                   "This document has no annotations.")
            return
        base = doc.path or doc.source_path
        default = (os.path.splitext(base)[0] + "_annotations.csv") if base else ""
        path, _ = QFileDialog.getSaveFileName(
            self, "Export Annotation Summary", default,
            "CSV file (*.csv);;Text file (*.txt)")
        if not path:
            return
        try:
            if path.lower().endswith(".txt"):
                with open(path, "w", encoding="utf-8") as f:
                    for r in rows:
                        f.write(f"Page {r['page']}\t{r['type']}\t"
                                f"{r['detail']}\t{r['location']}\n")
            else:
                if not path.lower().endswith(".csv"):
                    path += ".csv"
                with open(path, "w", newline="", encoding="utf-8") as f:
                    w = csv.writer(f)
                    w.writerow(["Page", "Type", "Detail", "Location"])
                    for r in rows:
                        w.writerow([r["page"], r["type"], r["detail"], r["location"]])
        except Exception as e:
            QMessageBox.critical(self, "Export failed", str(e))
            return
        self.statusBar().showMessage(
            f"Exported {len(rows)} annotation(s) to {os.path.basename(path)}", 5000)

    # ---- keyboard navigation ----
    def _goto(self, index):
        v = self.current_view()
        if not v or not v.doc.doc:
            return
        if index < 0:
            index = v.doc.page_count - 1
        v.goto_page(index)

    def goto_page_dialog(self):
        v = self.current_view()
        if not v or not v.doc.doc:
            return
        n, ok = QInputDialog.getInt(
            self, "Go to Page", f"Page (1–{v.doc.page_count}):",
            v.current_page() + 1, 1, v.doc.page_count)
        if ok:
            v.goto_page(n - 1)

    # ---- accessibility toggles ----
    def _apply_view_a11y(self, view):
        view.invert = self._invert
        view.focus_ruler = self._focus_ruler
        view.magnifier = self._magnifier

    def _toggle_invert(self, on):
        self._invert = bool(on)
        self._settings["invert"] = self._invert
        self._save_settings()
        for i in range(self.tabs.count()):
            v = self.tabs.widget(i)
            v.invert = self._invert
            v.relayout()

    def _toggle_ruler(self, on):
        self._focus_ruler = bool(on)
        for i in range(self.tabs.count()):
            self.tabs.widget(i).focus_ruler = self._focus_ruler
            self.tabs.widget(i).viewport().update()

    def _toggle_magnifier(self, on):
        self._magnifier = bool(on)
        for i in range(self.tabs.count()):
            self.tabs.widget(i).magnifier = self._magnifier
            self.tabs.widget(i).viewport().update()

    # ---- read aloud ----
    def _ensure_tts(self):
        if self._tts is None:
            try:
                from PySide6.QtTextToSpeech import QTextToSpeech
                engines = QTextToSpeech.availableEngines()
                self._tts = QTextToSpeech(self) if engines else False
                if self._tts:
                    self._tts.setRate(self._tts_rate)
            except Exception:
                self._tts = False
        return self._tts

    def _set_tts_rate(self, rate):
        self._tts_rate = float(rate)
        self._settings["tts_rate"] = self._tts_rate
        self._save_settings()
        if self._tts:
            self._tts.setRate(self._tts_rate)

    def read_aloud(self):
        tts = self._ensure_tts()
        if not tts:
            QMessageBox.information(
                self, "Read Aloud",
                "No text-to-speech voice is available on this system.")
            return
        doc = self.current_doc()
        v = self.current_view()
        if not doc or not v:
            return
        text = doc.page_text(v.current_page())
        if not text.strip():
            self.statusBar().showMessage(
                "No readable text on this page (it may be scanned).", 4000)
            return
        tts.setRate(self._tts_rate)
        tts.say(text)
        self.statusBar().showMessage("Reading current page…", 3000)

    def stop_reading(self):
        if self._tts:
            self._tts.stop()

    def check_accessibility(self):
        doc = self.current_doc()
        if not doc or not doc.doc:
            return
        r = doc.accessibility_report()
        def ok(x):
            return "✓" if x else "✗"
        lines = [
            f"{ok(r['title'])} Document title set",
            f"{ok(r['language'])} Language specified",
            f"{ok(r['tagged'])} Tagged / structured (screen-reader friendly)",
            f"{'✗' if r['scanned_pages'] else '✓'} Text layer present "
            f"({r['scanned_pages']} of {r['total_pages']} page(s) look scanned)",
        ]
        tips = []
        if not r["title"]:
            tips.append("• Add a title (Protect ▸ … or your authoring tool).")
        if not r["language"]:
            tips.append("• Set a document language so screen readers pronounce it right.")
        if not r["tagged"]:
            tips.append("• Tag the document structure for full screen-reader support.")
        if r["scanned_pages"]:
            tips.append("• Run Tools ▸ Make Scanned Text Searchable for scanned pages.")
        box = QMessageBox(self)
        box.setWindowTitle("Accessibility Check")
        box.setIcon(QMessageBox.Information)
        box.setText("Accessibility of this document:")
        box.setInformativeText("\n".join(lines)
                               + (("\n\nSuggestions:\n" + "\n".join(tips)) if tips else
                                  "\n\nNo issues found."))
        box.exec()

    def _toggle_safe_open(self, on):
        self._safe_open = bool(on)
        self._settings["safe_open"] = self._safe_open
        self._save_settings()
        self.statusBar().showMessage(
            "Safe Open is ON — new documents open with active content blocked."
            if on else "Safe Open is off.", 4000)

    def _canvas_color(self):
        if self._theme == "contrast":
            return QColor(0, 0, 0)
        return QColor(43, 43, 43) if self._dark else QColor(228, 230, 234)

    # ---- reading mode (reflow) ----
    def _build_reading_panel(self):
        self.reading_dock = QDockWidget("Reading Mode", self)
        w = QWidget()
        lay = QVBoxLayout(w)
        bar = QHBoxLayout()
        aminus = QPushButton("A−")
        aplus = QPushButton("A+")
        aminus.setFixedWidth(40)
        aplus.setFixedWidth(40)
        aminus.clicked.connect(lambda: self._reading_font_delta(-2))
        aplus.clicked.connect(lambda: self._reading_font_delta(2))
        bar.addWidget(QLabel("Text size:"))
        bar.addWidget(aminus)
        bar.addWidget(aplus)
        bar.addStretch(1)
        lay.addLayout(bar)
        self.reading_text = QTextEdit()
        self.reading_text.setReadOnly(True)
        self.reading_text.setAccessibleName("Reflowed page text")
        lay.addWidget(self.reading_text)
        self.reading_dock.setWidget(w)
        self.reading_dock.setFeatures(
            QDockWidget.DockWidgetMovable | QDockWidget.DockWidgetClosable)
        self.addDockWidget(Qt.RightDockWidgetArea, self.reading_dock)
        self.reading_dock.hide()
        self.reading_dock.visibilityChanged.connect(self._on_reading_visibility)

    def _on_reading_visibility(self, visible):
        if hasattr(self, "reading_mode_act"):
            self.reading_mode_act.blockSignals(True)
            self.reading_mode_act.setChecked(visible)
            self.reading_mode_act.blockSignals(False)
        if visible:
            self._update_reading()

    def _toggle_reading_mode(self, on):
        self.reading_dock.setVisible(on)
        if on:
            self._update_reading()

    def _reading_font_delta(self, d):
        self._reading_font = max(8, min(48, self._reading_font + d))
        self._settings["reading_font"] = self._reading_font
        self._save_settings()
        self._update_reading()

    def _update_reading(self):
        if not self.reading_dock.isVisible():
            return
        doc = self.current_doc()
        v = self.current_view()
        f = QFont()
        f.setPointSize(self._reading_font)
        self.reading_text.setFont(f)
        if doc and v and doc.doc:
            self.reading_text.setPlainText(doc.page_text(v.current_page()))
        else:
            self.reading_text.setPlainText("")

    def _system_is_dark(self):
        try:
            return (QApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark)
        except Exception:
            return False

    def _effective_dark(self):
        if self._theme == "dark":
            return True
        if self._theme == "light":
            return False
        return self._system_is_dark()      # "system"

    def set_theme(self, mode):
        self._theme = mode
        self._settings["theme"] = mode
        self._settings.pop("dark", None)   # drop the legacy key
        self._save_settings()
        self._apply_theme()

    def _apply_theme(self):
        if self._theme == "contrast":
            self._dark = True
            qss = HIGH_CONTRAST_QSS
        else:
            self._dark = self._effective_dark()
            qss = DARK_QSS if self._dark else LIGHT_QSS
        QApplication.instance().setStyleSheet(qss)
        for i in range(self.tabs.count()):
            self.tabs.widget(i).setBackgroundBrush(self._canvas_color())
        for mode, act in getattr(self, "_theme_actions", {}).items():
            act.blockSignals(True)
            act.setChecked(mode == self._theme)
            act.blockSignals(False)

    def _on_system_scheme(self, *args):
        if self._theme == "system":
            self._apply_theme()

    def run_ocr(self):
        doc = self.current_doc()
        v = self.current_view()
        if not doc or not doc.doc:
            return
        if not doc.ocr_available():
            QMessageBox.warning(
                self, "OCR unavailable",
                "Tesseract OCR isn't installed or isn't on your PATH.\n\n"
                "Install it (on Windows, the UB-Mannheim Tesseract build is the "
                "usual choice), make sure the 'tesseract' command works in a new "
                "terminal, then try again.")
            return
        if QMessageBox.question(
                self, "Make Searchable (OCR)",
                "This rasterizes every page and adds a searchable text layer via "
                "OCR. It's meant for scanned PDFs and may take a while. Continue?"
        ) != QMessageBox.Yes:
            return
        self.statusBar().showMessage("Running OCR… please wait", 0)
        QApplication.processEvents()
        try:
            doc.make_searchable()
        except Exception as e:
            QMessageBox.critical(self, "OCR failed", str(e))
            self.statusBar().clearMessage()
            return
        v.relayout()
        self._load_thumbnails()
        self._update_undo_action()
        self.statusBar().showMessage("OCR complete — the document is now searchable", 4000)

    # ---- privacy & security commands ----
    def add_password(self):
        doc = self.current_doc()
        if not doc or not doc.doc:
            return
        pw, ok = QInputDialog.getText(
            self, "Add Password", "Set a password to open this PDF:",
            QLineEdit.Password)
        if not ok or not pw:
            return
        pw2, ok = QInputDialog.getText(
            self, "Add Password", "Confirm password:", QLineEdit.Password)
        if not ok:
            return
        if pw != pw2:
            QMessageBox.warning(self, "Add Password", "Passwords didn't match.")
            return
        default = ""
        base = doc.path or doc.source_path
        if base:
            default = os.path.splitext(base)[0] + "_protected.pdf"
        path, _ = QFileDialog.getSaveFileName(
            self, "Save Protected Copy As", default, "PDF files (*.pdf)")
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        try:
            doc.save_encrypted(path, user_pw=pw)
        except Exception as e:
            QMessageBox.critical(self, "Add Password failed", str(e))
            return
        self._add_recent(path)
        self.statusBar().showMessage("Saved a password-protected copy", 4000)

    def remove_password_cmd(self):
        doc = self.current_doc()
        if not doc or not doc.doc:
            return
        # the open document is already decrypted in memory
        default = ""
        base = doc.path or doc.source_path
        if base:
            default = os.path.splitext(base)[0] + "_unlocked.pdf"
        path, _ = QFileDialog.getSaveFileName(
            self, "Save Unlocked Copy As", default, "PDF files (*.pdf)")
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        try:
            doc.remove_password(path)
        except Exception as e:
            QMessageBox.critical(self, "Remove Password failed", str(e))
            return
        self._add_recent(path)
        self.statusBar().showMessage("Saved a copy with no password", 4000)

    def remove_metadata_cmd(self):
        doc = self.current_doc()
        if not doc or not doc.doc:
            return
        before = doc.metadata_summary()
        if not before:
            QMessageBox.information(self, "Remove Private Information",
                                   "No document metadata found.")
            return
        doc.scrub_metadata()
        self._update_undo_action()
        self.statusBar().showMessage(
            f"Removed {len(before)} metadata field(s)", 4000)

    def safety_report(self):
        doc = self.current_doc()
        if not doc or not doc.doc:
            return
        r = doc.security_report()
        def yn(x):
            return "⚠ Yes" if x else "No"
        lines = [
            f"JavaScript: {yn(r['javascript'])}",
            f"Auto-run actions (OpenAction/AA): {yn(r['open_actions'])}",
            f"Launch actions: {yn(r['launch_actions'])}",
            f"Form submits online: {yn(r['submit_forms'])}",
            f"External links: {len(r['external_links'])}",
            f"Embedded/attached files: {len(r['embedded_files'])}"
            + (f"  {r['embedded_files']}" if r['embedded_files'] else ""),
            f"Annotations/comments: {r['annotations']}",
            f"Black boxes hiding live text: {len(r['hidden_boxes'])}"
            + ("  ⚠" if r['hidden_boxes'] else ""),
            f"Document metadata fields: {len(r['metadata'])}",
            f"Password-protected: {yn(r['encrypted'])}",
        ]
        box = QMessageBox(self)
        box.setWindowTitle("Document Safety Report")
        box.setText("What this PDF contains:")
        box.setInformativeText("\n".join(lines))
        box.setIcon(QMessageBox.Information)
        box.exec()

    def share_safe_check(self):
        doc = self.current_doc()
        v = self.current_view()
        if not doc or not doc.doc:
            return
        r = doc.security_report()
        findings = []
        if r["metadata"]:
            findings.append(f"• {len(r['metadata'])} metadata field(s) "
                            f"(e.g. {', '.join(list(r['metadata'])[:3])})")
        if r["annotations"]:
            findings.append(f"• {r['annotations']} annotation(s)/comment(s) "
                            "(will be flattened)")
        if r["embedded_files"]:
            findings.append(f"• {len(r['embedded_files'])} attached file(s)")
        if r["external_links"]:
            findings.append(f"• {len(r['external_links'])} external link(s)")
        if r["javascript"] or r["open_actions"]:
            findings.append("• JavaScript / auto-run actions")
        if r["hidden_boxes"]:
            findings.append(f"• {len(r['hidden_boxes'])} black box(es) with LIVE "
                            "text underneath (not truly redacted!)")
        if not findings:
            QMessageBox.information(
                self, "Share-Safe Check",
                "Looks clean — no metadata, attachments, links, scripts, "
                "comments, or fake redactions found.")
            return
        box = QMessageBox(self)
        box.setWindowTitle("Share-Safe Check")
        box.setIcon(QMessageBox.Warning)
        box.setText("Before sharing, note these items:")
        box.setInformativeText(
            "\n".join(findings)
            + "\n\nCreate a Safe Copy? It removes metadata, scripts, attachments "
            "and links, and flattens comments into the page. "
            "(Black boxes over text are flattened but the text under them is "
            "removed only by a real Redact.)")
        make = box.addButton("Create Safe Copy…", QMessageBox.AcceptRole)
        box.addButton("Cancel", QMessageBox.RejectRole)
        box.exec()
        if box.clickedButton() is not make:
            return
        if not self._confirm_takeoff_loss(doc, "flatten"):
            return
        default = ""
        base = doc.path or doc.source_path
        if base:
            default = os.path.splitext(base)[0] + "_safe.pdf"
        path, _ = QFileDialog.getSaveFileName(
            self, "Save Safe Copy As", default, "PDF files (*.pdf)")
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        try:
            doc.create_safe_copy(path)
        except Exception as e:
            QMessageBox.critical(self, "Safe Copy failed", str(e))
            return
        self._add_recent(path)
        self.statusBar().showMessage("Saved a sanitized Safe Copy", 5000)

    # ---- honest save UX ----
    def _toggle_protect_original(self, on):
        self._protect_original = bool(on)
        self._settings["protect_original"] = self._protect_original
        self._save_settings()
        self.statusBar().showMessage(
            "Protect original is ON — edits save to a copy."
            if on else "Protect original is off — Save overwrites the file.", 4000)

    def _toggle_recovery_enabled(self, on):
        """Turn crash recovery on or off for every window.

        Turning it OFF clears what is already on disk. Leaving copies behind
        after the reader has said they do not want them would be the opposite
        of what they asked for, and the next launch would offer them back.
        """
        global _recovery_enabled
        _recovery_enabled = bool(on)
        if not _recovery_enabled:
            for w in _open_windows:
                for i in range(w.tabs.count()):
                    try:
                        w.tabs.widget(i).doc.drop_recovery()
                    except Exception:
                        pass
        for w in _open_windows:
            w._settings["recovery_enabled"] = _recovery_enabled
            act = getattr(w, "recovery_act", None)
            if act is None or w is self:
                continue
            act.blockSignals(True)
            act.setChecked(_recovery_enabled)
            act.blockSignals(False)
        self._save_settings()
        self.statusBar().showMessage(
            "Crash recovery is on — unsaved work is copied while you edit."
            if on else
            "Crash recovery is off — copies already made have been removed.",
            5000)

    def _ask_save_path(self, title, suffix):
        doc = self.current_doc()
        base = (doc.path or doc.source_path) if doc else None
        default = (os.path.splitext(base)[0] + suffix) if base else ""
        path, _ = QFileDialog.getSaveFileName(self, title, default,
                                              "PDF files (*.pdf)")
        if path and not path.lower().endswith(".pdf"):
            path += ".pdf"
        return path

    def save_final_copy(self):
        doc = self.current_doc()
        if not doc or not doc.doc:
            return
        if not self._confirm_takeoff_loss(doc, "flatten"):
            return
        path = self._ask_save_path("Save Final Copy As", "_final.pdf")
        if not path:
            return
        try:
            doc.save_flattened(path)
        except Exception as e:
            QMessageBox.critical(self, "Save failed", str(e))
            return
        self._add_recent(path)
        self.statusBar().showMessage("Saved a flattened final copy", 4000)

    def save_smaller_copy(self):
        doc = self.current_doc()
        if not doc or not doc.doc:
            return
        path = self._ask_save_path("Save Smaller Copy As", "_smaller.pdf")
        if not path:
            return
        try:
            doc.save_compressed(path)
            before = os.path.getsize(doc.path) if doc.path and os.path.exists(doc.path) else 0
            after = os.path.getsize(path)
        except Exception as e:
            QMessageBox.critical(self, "Save failed", str(e))
            return
        self._add_recent(path)
        msg = "Saved a smaller copy"
        if before:
            msg += f" ({before//1024} KB → {after//1024} KB)"
        self.statusBar().showMessage(msg, 5000)

    def save_private_copy(self):
        doc = self.current_doc()
        if not doc or not doc.doc:
            return
        if not self._confirm_takeoff_loss(doc, "scale"):
            return
        path = self._ask_save_path("Save Private Copy As", "_private.pdf")
        if not path:
            return
        try:
            doc.save_private(path)
        except Exception as e:
            QMessageBox.critical(self, "Save failed", str(e))
            return
        self._add_recent(path)
        self.statusBar().showMessage("Saved a private copy (metadata removed)", 4000)

    def save_selected_pages_cmd(self):
        doc = self.current_doc()
        if not doc or not doc.doc:
            return
        text, ok = QInputDialog.getText(
            self, "Save Selected Pages",
            f"Pages to save (1–{doc.page_count}), e.g. 1-3,5:")
        if not ok or not text.strip():
            return
        indices = parse_page_range(text, doc.page_count)
        if not indices:
            QMessageBox.warning(self, "Save Selected Pages",
                                "No valid pages in that range.")
            return
        path = self._ask_save_path("Save Selected Pages As", "_pages.pdf")
        if not path:
            return
        try:
            doc.save_pages(path, indices)
        except Exception as e:
            QMessageBox.critical(self, "Save failed", str(e))
            return
        self._add_recent(path)
        self.statusBar().showMessage(f"Saved {len(indices)} page(s)", 4000)

    # ---- export to other formats ----
    _SAVE_AS_FILTERS = ["PDF files (*.pdf)",
                        "Word document (*.docx)",
                        "PNG pictures, one per page (*.png)",
                        "JPG pictures, one per page (*.jpg *.jpeg)",
                        "Plain text (*.txt)"]
    _SAVE_AS_KIND_BY_FILTER = dict(zip(_SAVE_AS_FILTERS,
                                       ["pdf", "docx", "png", "jpg", "txt"]))
    _SAVE_AS_KIND = {".pdf": "pdf", ".docx": "docx", ".png": "png",
                     ".jpg": "jpg", ".jpeg": "jpg", ".txt": "txt"}

    def _export_default(self, suffix):
        doc = self.current_doc()
        base = (doc.path or doc.source_path) if doc else None
        return (os.path.splitext(base)[0] + suffix) if base else ""

    def _ask_export_path(self, title, suffix, filt):
        path, _ = QFileDialog.getSaveFileName(
            self, title, self._export_default(suffix), filt)
        if path and not os.path.splitext(path)[1]:
            path += suffix
        return path

    def _export_progress(self, title, label, total):
        dlg = QProgressDialog(label, "Stop", 0, max(1, total), self)
        dlg.setWindowTitle(title)
        dlg.setWindowModality(Qt.WindowModal)
        dlg.setMinimumDuration(0)
        dlg.setAutoClose(False)
        dlg.setAutoReset(False)
        dlg.setValue(0)
        QApplication.processEvents()
        return dlg

    def export_word_cmd(self, path=None):
        doc = self.current_doc()
        if not doc or not doc.doc:
            return
        if not word_export_available():
            QMessageBox.warning(
                self, "Export to Word",
                "Word export isn't included in this copy of JustPages.")
            return
        if not path:
            path = self._ask_export_path("Export to Word", ".docx",
                                         "Word document (*.docx)")
            if not path:
                return
        total = doc.page_count
        dlg = self._export_progress("Export to Word",
                                    "Reading the document…", total)

        def progress(done, n):
            if dlg.wasCanceled():
                return False
            dlg.setMaximum(max(1, n))
            dlg.setValue(min(done, n))
            dlg.setLabelText("Reading the document…" if done == 0 else
                             "Building the Word document… page %d of %d"
                             % (min(done + 1, n), n) if done < n else
                             "Writing the Word file…")
            QApplication.processEvents()
            return True

        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            ok = export_word(doc.doc, path, progress)
        except PermissionError:
            ok = None
            QMessageBox.critical(
                self, "Export to Word",
                "Couldn't write %s.\n\nIf it's open in Word, close it and try "
                "again." % os.path.basename(path))
        except Exception as e:
            ok = None
            QMessageBox.critical(self, "Export to Word",
                                 "The conversion failed:\n\n%s" % e)
        finally:
            QApplication.restoreOverrideCursor()
            dlg.close()
        if ok:
            self.statusBar().showMessage(
                "Saved %s — layouts may need a little tidying in Word"
                % os.path.basename(path), 6000)
        elif ok is False:
            self.statusBar().showMessage("Word export stopped", 4000)

    def _pick_export_pages(self, title, with_picture_options):
        """Pages (and, for pictures, format and resolution). None if cancelled."""
        doc = self.current_doc()
        v = self.current_view()
        dlg = QDialog(self)
        dlg.setWindowTitle(title)
        form = QFormLayout(dlg)
        r_all = QRadioButton("All %d pages" % doc.page_count)
        r_cur = QRadioButton("This page")
        r_rng = QRadioButton("Pages:")
        rng = QLineEdit()
        rng.setPlaceholderText("e.g. 1-3,5")
        r_all.setChecked(True)
        rng.textEdited.connect(lambda _t: r_rng.setChecked(True))
        form.addRow(r_all)
        form.addRow(r_cur)
        form.addRow(r_rng, rng)
        fmt = res = None
        if with_picture_options:
            fmt = QComboBox()
            fmt.addItems(["PNG (sharpest, larger files)",
                          "JPG (smaller files, best for photos)"])
            res = QComboBox()
            for label, _dpi in EXPORT_DPI_CHOICES:
                res.addItem(label)
            res.setCurrentIndex(1)
            form.addRow("Format:", fmt)
            form.addRow("Quality:", res)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.accepted.connect(dlg.accept)
        bb.rejected.connect(dlg.reject)
        form.addRow(bb)
        while True:
            if not dlg.exec():
                return None
            if r_all.isChecked():
                indices = list(range(doc.page_count))
            elif r_cur.isChecked():
                indices = [v.current_page()] if v else [0]
            else:
                indices = parse_page_range(rng.text(), doc.page_count)
            if indices:
                break
            QMessageBox.warning(self, title, "No valid pages in that range.")
        out = {"indices": indices}
        if with_picture_options:
            out["fmt"] = "jpg" if fmt.currentIndex() == 1 else "png"
            out["dpi"] = EXPORT_DPI_CHOICES[res.currentIndex()][1]
        return out

    def export_pictures_cmd(self, path=None, fmt=None):
        doc = self.current_doc()
        if not doc or not doc.doc:
            return
        opts = self._pick_export_pages("Export Pages as Pictures", True)
        if not opts:
            return
        if fmt:                       # the format picked in Save As wins
            opts["fmt"] = fmt
        ext = "." + opts["fmt"]
        if not path:
            filt = ("JPG pictures (*.jpg *.jpeg)" if opts["fmt"] == "jpg"
                    else "PNG pictures (*.png)")
            path = self._ask_export_path("Export Pages as Pictures", ext, filt)
            if not path:
                return
        if os.path.splitext(path)[1].lower() not in (".png", ".jpg", ".jpeg"):
            path += ext
        indices = opts["indices"]
        paths = _numbered_paths(path, len(indices))
        if len(paths) > 1:
            clash = [q for q in paths if os.path.exists(q)]
            if clash and QMessageBox.question(
                    self, "Export Pages as Pictures",
                    "%d of these files already exist, starting with %s.\n\n"
                    "Replace them?" % (len(clash), os.path.basename(clash[0]))
            ) != QMessageBox.Yes:
                return
        dlg = self._export_progress("Export Pages as Pictures",
                                    "Saving pictures…", len(indices))

        def progress(n):
            if dlg.wasCanceled():
                return False
            dlg.setValue(n)
            dlg.setLabelText("Saving page %d of %d…" % (n + 1, len(indices)))
            QApplication.processEvents()
            return True

        try:
            done = export_pictures(doc.doc, indices, paths, opts["dpi"],
                                   opts["fmt"], progress)
        except Exception as e:
            dlg.close()
            QMessageBox.critical(self, "Export failed", str(e))
            return
        dlg.close()
        where = os.path.dirname(paths[0])
        self.statusBar().showMessage(
            "Saved %d picture%s to %s" % (done, "" if done == 1 else "s", where),
            6000)

    def export_text_cmd(self, path=None):
        doc = self.current_doc()
        if not doc or not doc.doc:
            return
        opts = self._pick_export_pages("Export as Text", False)
        if not opts:
            return
        if not path:
            path = self._ask_export_path("Export as Text", ".txt",
                                         "Plain text (*.txt)")
            if not path:
                return
        try:
            n = export_text(doc.doc, opts["indices"], path)
        except Exception as e:
            QMessageBox.critical(self, "Export failed", str(e))
            return
        if n == 0:
            QMessageBox.information(
                self, "Export as Text",
                "These pages have no text JustPages can read. They're probably "
                "scanned pictures of text.\n\nTools ▸ Make Scanned Text "
                "Searchable adds real text first, then export again.")
            return
        self.statusBar().showMessage("Saved %s" % os.path.basename(path), 5000)

    def _maybe_legacy_notice(self, count):
        """Tell the user once when a page holds measurements we cannot update.

        Worth interrupting for, unlike a routine calibration: the sheet now
        carries numbers from two different scales and nothing else on screen
        says so. Dismissible for good, because someone working through a stack
        of old drawings should not be told twice.
        """
        if not count or self._settings.get("legacy_measure_notice_seen"):
            return
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Information)
        box.setWindowTitle("Older measurements on this page")
        box.setText(
            f"{count} measurement{'' if count == 1 else 's'} on this page "
            f"{'was' if count == 1 else 'were'} made by an earlier version of "
            "JustPages.")
        box.setInformativeText(
            "Those keep the number they were drawn with, so this page now "
            "shows measurements from two different scales.\n\n"
            "Measure them again to bring them up to date. Anything you "
            "measure from now on updates by itself.")
        cb = QCheckBox("Don't tell me about this again")
        box.setCheckBox(cb)
        box.exec()
        if cb.isChecked():
            self._settings["legacy_measure_notice_seen"] = True
            self._save_settings()

    def _maybe_recovery_notice(self, view):
        """On the first change to a document, say what recovery is doing to it.

        Routed from here rather than from opening: a reader who only reads is
        never interrupted, because nothing is being copied for them. A
        password-protected document gets the opposite message - that recovery
        is NOT running - because silence there would be read as cover.
        """
        global _recovery_notice_shown, _protected_notice_shown
        doc = getattr(view, "doc", None)
        if doc is None or not doc.dirty:
            return
        if doc.encrypted:
            if _protected_notice_shown or self._settings.get(
                    "recovery_protected_notice_seen"):
                return
            _protected_notice_shown = True
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Information)
            box.setWindowTitle("No recovery copy for this document")
            box.setText("This document is password-protected, so JustPages is "
                        "not keeping a recovery copy of it.")
            box.setInformativeText(
                "The copy could not be protected the way the original is: it "
                "would sit unprotected on this computer, readable by anyone "
                "who uses it. Undoing the protection whoever sent it applied "
                "would be worse than the crash this guards against.\n\n"
                "Save often while you work on this one.")
            cb = QCheckBox("Don't tell me about this again")
            box.setCheckBox(cb)
            box.exec()
            if cb.isChecked():
                self._settings["recovery_protected_notice_seen"] = True
                self._save_settings()
            return
        if (not _recovery_enabled or _recovery_notice_shown
                or self._settings.get("recovery_notice_seen")):
            return
        _recovery_notice_shown = True
        self._recovery_notice()

    def _recovery_notice(self):
        """What recovery does, and how often - asked together, deliberately.

        This is the one moment the reader is being told the feature exists,
        which makes it the one moment "how much could I lose?" is a live
        question for them. Buried in a menu it would never be answered.
        """
        dlg = QDialog(self)
        dlg.setWindowTitle("If JustPages ever closes unexpectedly")
        lay = QVBoxLayout(dlg)
        msg = QLabel(
            "While a document has unsaved changes, JustPages keeps a copy of "
            "it on this computer, so the work can be offered back if the app "
            "ever closes unexpectedly.\n\n"
            "Your own file is never touched, and the copy is removed as soon "
            "as you save or close the document.")
        msg.setWordWrap(True)
        lay.addWidget(msg)
        lay.addWidget(QLabel("How often should that copy be made?"))
        # A dropdown, not radio buttons: the chosen one is spelled out in
        # words instead of shown as a dot, which is unreadable in a dark theme.
        how_often = QComboBox()
        how_often.addItem("Every 3 minutes (recommended)", 180.0)
        how_often.addItem("Every 90 seconds", 90.0)
        how_often.setCurrentIndex(1 if self._recovery_interval() <= 90 else 0)
        lay.addWidget(how_often)
        again = QCheckBox("Don't show this again")
        lay.addWidget(again)
        bb = QDialogButtonBox(QDialogButtonBox.Ok)
        bb.accepted.connect(dlg.accept)
        lay.addWidget(bb)
        dlg.resize(460, dlg.sizeHint().height())
        dlg.exec()
        # The interval is kept whatever they do with the dialog: it is an
        # answer they gave, not something to confirm.
        chosen = how_often.currentData()
        for w in _open_windows:
            w._settings["recovery_interval_s"] = chosen
            if again.isChecked():
                w._settings["recovery_notice_seen"] = True
        self._save_settings()

    def _maybe_original_notice(self, view):
        if (self._protect_original
                and not self._settings.get("original_notice_seen")
                and getattr(view.doc, "original_path", None)):
            QMessageBox.information(
                self, "Your original is safe",
                "Your original file will stay untouched. When you save, JustPages "
                "creates an edited copy instead.\n\n"
                "You can change this in File → “Protect original”.")
            self._settings["original_notice_seen"] = True
            self._save_settings()

    # ---- UI construction ----
    def _build_thumbnails(self):
        self.thumbs = QListWidget()
        self.thumbs.setAccessibleName("Page thumbnails")
        self.thumbs.setIconSize(QPixmap(THUMB_WIDTH, int(THUMB_WIDTH * 1.4)).size())
        self.thumbs.setFixedWidth(THUMB_WIDTH + 40)
        self.thumbs.currentRowChanged.connect(self._thumb_clicked)
        self.thumbs.setDragDropMode(QAbstractItemView.InternalMove)
        self.thumbs.setDefaultDropAction(Qt.MoveAction)
        self.thumbs.model().rowsMoved.connect(self._thumbs_reordered)
        self.pages_dock = QDockWidget("Pages", self)
        self.pages_dock.setWidget(self.thumbs)
        self.pages_dock.setFeatures(
            QDockWidget.DockWidgetMovable | QDockWidget.DockWidgetClosable)
        self.addDockWidget(Qt.LeftDockWidgetArea, self.pages_dock)
        self._build_bookmarks_panel()

    # ---- bookmarks panel ----
    def _build_bookmarks_panel(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(2, 2, 2, 2)
        self.bm_tree = QTreeWidget()
        self.bm_tree.setHeaderHidden(True)
        self.bm_tree.setAccessibleName("Bookmarks")
        self.bm_tree.itemClicked.connect(self._bm_clicked)
        self.bm_tree.itemChanged.connect(self._bm_renamed)
        lay.addWidget(self.bm_tree, 1)
        row1 = QHBoxLayout()
        row2 = QHBoxLayout()
        for row, label, tip, slot in (
                (row1, "Add", "Add a bookmark for the page you're on", self._bm_add),
                (row1, "Rename", "Rename the selected bookmark", self._bm_rename),
                (row1, "Delete", "Delete the selected bookmark", self._bm_delete),
                (row2, "\u2191", "Move up", lambda: self._bm_move(-1)),
                (row2, "\u2193", "Move down", lambda: self._bm_move(1)),
                (row2, "\u2192", "Make it part of the one above", lambda: self._bm_indent(1)),
                (row2, "\u2190", "Move it out one level", lambda: self._bm_indent(-1))):
            b = QPushButton(label)
            b.setToolTip(tip)
            b.clicked.connect(lambda checked=False, s=slot: s())
            row.addWidget(b)
        lay.addLayout(row1)
        lay.addLayout(row2)
        self.bookmarks_dock = QDockWidget("Bookmarks", self)
        self.bookmarks_dock.setWidget(w)
        self.bookmarks_dock.setFeatures(
            QDockWidget.DockWidgetMovable | QDockWidget.DockWidgetClosable)
        self.addDockWidget(Qt.LeftDockWidgetArea, self.bookmarks_dock)
        self.tabifyDockWidget(self.pages_dock, self.bookmarks_dock)
        self.pages_dock.raise_()
        self._bm_loading = False

    def _load_bookmarks(self):
        if not hasattr(self, "bm_tree"):
            return
        self._bm_loading = True
        try:
            self.bm_tree.clear()
            doc = self.current_doc()
            if not doc or not doc.doc:
                return
            stack = [self.bm_tree.invisibleRootItem()]
            for lvl, title, page, dest in doc.bookmarks():
                lvl = max(1, min(lvl, len(stack)))
                del stack[lvl:]
                it = QTreeWidgetItem([title])
                it.setData(0, Qt.UserRole, [page, dest])
                it.setFlags(it.flags() | Qt.ItemIsEditable)
                if page and page > 0:
                    it.setToolTip(0, "Page %d" % page)
                stack[-1].addChild(it)
                stack.append(it)
            self.bm_tree.expandAll()
        finally:
            self._bm_loading = False

    def _bm_collect(self):
        out = []

        def walk(parent, lvl):
            for i in range(parent.childCount()):
                it = parent.child(i)
                page, dest = it.data(0, Qt.UserRole) or [-1, None]
                out.append([lvl, it.text(0), page, dest])
                walk(it, lvl + 1)
        walk(self.bm_tree.invisibleRootItem(), 1)
        return out

    def _bm_commit(self, select_title=None):
        v = self.current_view()
        if not v or not v.doc.doc:
            return
        v.doc.set_bookmarks(self._bm_collect())
        self._update_undo_action()
        self._on_doc_changed(v)

    def _bm_clicked(self, it, _col=0):
        v = self.current_view()
        page = (it.data(0, Qt.UserRole) or [-1])[0]
        if v and page and page > 0:
            v.goto_page(min(page - 1, v.doc.page_count - 1))

    def _bm_renamed(self, it, _col=0):
        if not self._bm_loading:
            self._bm_commit()

    def _bm_add(self):
        v = self.current_view()
        if not v or not v.doc.doc:
            return
        page = v.current_page() + 1
        it = QTreeWidgetItem(["Page %d" % page])
        it.setData(0, Qt.UserRole, [page, None])
        it.setFlags(it.flags() | Qt.ItemIsEditable)
        cur = self.bm_tree.currentItem()
        self._bm_loading = True
        if cur is not None and cur.parent() is not None:
            cur.parent().insertChild(cur.parent().indexOfChild(cur) + 1, it)
        elif cur is not None:
            self.bm_tree.insertTopLevelItem(self.bm_tree.indexOfTopLevelItem(cur) + 1, it)
        else:
            self.bm_tree.addTopLevelItem(it)
        self._bm_loading = False
        self.bm_tree.setCurrentItem(it)
        self._bm_commit()
        self.bookmarks_dock.show()
        self.bookmarks_dock.raise_()
        self.bm_tree.editItem(it, 0)        # type a name straight away

    def _bm_rename(self):
        it = self.bm_tree.currentItem()
        if it is not None:
            self.bm_tree.editItem(it, 0)

    def _bm_delete(self):
        it = self.bm_tree.currentItem()
        if it is None:
            return
        self._bm_loading = True
        parent = it.parent() or self.bm_tree.invisibleRootItem()
        idx = parent.indexOfChild(it)
        # children move up to where the deleted entry was
        kids = it.takeChildren()
        parent.removeChild(it)
        for k, kid in enumerate(kids):
            parent.insertChild(idx + k, kid)
        self._bm_loading = False
        self._bm_commit()

    def _bm_move(self, delta):
        it = self.bm_tree.currentItem()
        if it is None:
            return
        parent = it.parent() or self.bm_tree.invisibleRootItem()
        i = parent.indexOfChild(it)
        j = i + delta
        if not (0 <= j < parent.childCount()):
            return
        self._bm_loading = True
        parent.takeChild(i)
        parent.insertChild(j, it)
        self._bm_loading = False
        self.bm_tree.setCurrentItem(it)
        self._bm_commit()

    def _bm_indent(self, delta):
        it = self.bm_tree.currentItem()
        if it is None:
            return
        parent = it.parent() or self.bm_tree.invisibleRootItem()
        i = parent.indexOfChild(it)
        self._bm_loading = True
        try:
            if delta > 0:
                if i == 0:
                    return
                above = parent.child(i - 1)
                parent.takeChild(i)
                above.addChild(it)
                above.setExpanded(True)
            else:
                if it.parent() is None:
                    return
                grand = it.parent().parent() or self.bm_tree.invisibleRootItem()
                gi = grand.indexOfChild(it.parent())
                parent.takeChild(i)
                grand.insertChild(gi + 1, it)
        finally:
            self._bm_loading = False
        self.bm_tree.setCurrentItem(it)
        self._bm_commit()

    def _thumb_clicked(self, i):
        v = self.current_view()
        if v and i >= 0:
            v.goto_page(i)

    def _thumbs_reordered(self, *args):
        if self._loading_thumbs:
            return
        doc = self.current_doc()
        v = self.current_view()
        if not doc or not v:
            return
        order = [self.thumbs.item(r).data(Qt.UserRole)
                 for r in range(self.thumbs.count())]
        if None in order:
            return
        if doc.reorder_pages(order):
            v.relayout()
            self._load_thumbnails()
            self._update_undo_action()
            self.statusBar().showMessage("Pages reordered", 2000)

    # ---- crash recovery ----
    def _build_recovery(self):
        global _recovery_enabled
        _recovery_enabled = bool(self._settings.get("recovery_enabled", True))
        self._recovery_busy = set()
        self._recovery_timer = QTimer(self)
        self._recovery_timer.setInterval(RECOVERY_TICK_MS)
        self._recovery_timer.timeout.connect(self._recovery_tick)
        self._recovery_timer.start()

    def _recovery_interval(self):
        """How long between copies. The reader may have chosen 90 instead."""
        try:
            return float(self._settings.get("recovery_interval_s",
                                            RECOVERY_INTERVAL_S))
        except (TypeError, ValueError):
            return RECOVERY_INTERVAL_S

    def _mid_gesture(self):
        """True while the reader is in the middle of something.

        `mouseButtons()` is the broad one and catches every drag there is,
        including ones added later that nobody remembered to list here. The
        rest cover gestures that persist with the button UP: a measurement
        waiting to be accepted, an area polygon part-placed, a rubber band.
        """
        if QApplication.activeModalWidget() is not None:
            return True
        if QApplication.mouseButtons() != Qt.NoButton:
            return True
        v = self.current_view()
        if v is None:
            return False
        return bool(getattr(v, "_pending", None) or getattr(v, "_pending_drag", None)
                    or getattr(v, "_area_pts", None) or getattr(v, "_rubber", None))

    def _recovery_tick(self):
        """Copy any document that is due. Usually does nothing at all."""
        if not _recovery_enabled:
            return
        if self._mid_gesture():
            return          # try again in 30 seconds; never interrupt a drag
        now = time.time()
        interval = self._recovery_interval()
        for i in range(self.tabs.count()):
            doc = getattr(self.tabs.widget(i), "doc", None)
            if doc is None or not doc.recoverable():
                continue
            if not recovery_is_due(doc.dirty, doc.recovery_written, now, interval):
                continue
            if doc.recovery_id and doc.recovery_id in self._recovery_busy:
                continue        # a write for this document is still running
            try:
                snap = doc.recovery_snapshot()
            except Exception:
                continue        # a document we cannot serialise is not a crash
            if snap is None:
                continue
            # Stamped when the SNAPSHOT is taken, not when the write lands: a
            # slow disk must not turn into a tick-by-tick retry loop.
            doc.recovery_written = now
            self._recovery_busy.add(doc.recovery_id)
            QThreadPool.globalInstance().start(
                RecoveryWriter(doc.recovery_id, snap[0],
                               encode_recovery_meta(snap[1]),
                               self._recovery_busy.discard))

    # ---- takeoff panel ----
    def _build_takeoff_panel(self):
        self.takeoff_dock = QDockWidget("Takeoff", self)
        self.takeoff_dock.setFeatures(
            QDockWidget.DockWidgetMovable | QDockWidget.DockWidgetClosable)
        self.takeoff_dock.setMinimumWidth(300)
        self.takeoff_dock.setWidget(QWidget())
        self.addDockWidget(Qt.RightDockWidgetArea, self.takeoff_dock)
        # Walking every annotation on every page is not free, so the panel
        # only rebuilds while it is actually on screen.
        self.takeoff_dock.visibilityChanged.connect(
            lambda shown: self._load_takeoff() if shown else None)
        self.takeoff_dock.hide()

    _takeoff_unit = staticmethod(display_unit)

    def _load_takeoff(self):
        if not getattr(self, "takeoff_dock", None):
            return
        if not self.takeoff_dock.isVisible():
            return
        container = QWidget()
        lay = QVBoxLayout(container)

        doc = self.current_doc()
        rows = []
        if doc and doc.doc:
            try:
                rows = doc.takeoff_rows()
            except Exception:
                rows = []

        if not doc or not doc.doc:
            lay.addWidget(QLabel("No document open."))
            lay.addStretch(1)
            self.takeoff_dock.setWidget(container)
            return
        if not rows:
            none_yet = QLabel("Nothing measured on this drawing yet.\n\n"
                              "Construction \u25b8 Calibrate Scale, then "
                              "Measure Distance or Measure Area.")
            none_yet.setWordWrap(True)
            lay.addWidget(none_yet)
            lay.addStretch(1)
            self.takeoff_dock.setWidget(container)
            return

        tree = QTreeWidget()
        tree.setColumnCount(3)
        tree.setHeaderLabels(["What", "Total", "No."])
        tree.setAlternatingRowColors(True)
        for g in group_takeoff(rows):
            unit = self._takeoff_unit(g["kind"], g["unit"])
            top = QTreeWidgetItem([g["label"],
                                   "%s %s" % (f"{g['total']:,.2f}", unit),
                                   str(g["count"])])
            bold = top.font(0)
            bold.setBold(True)
            for c in range(3):
                top.setFont(c, bold)
            for r in g["rows"]:
                where = "page %d" % (r["page"] + 1)
                if r["legacy"]:
                    where += "   (before labelling)"
                top.addChild(QTreeWidgetItem(
                    [where, "%s %s" % (f"{r['value']:,.2f}", unit), ""]))
            tree.addTopLevelItem(top)
        tree.expandAll()
        for c in range(3):
            tree.resizeColumnToContents(c)
        lay.addWidget(tree, 1)

        # Grand totals per (kind, unit). Units are NEVER summed across groups:
        # a drawing may be calibrated in feet on the plan and millimetres on
        # the detail, and one figure spanning both would be meaningless.
        grand = {}
        for r in rows:
            k = (r["kind"], r["unit"])
            grand[k] = grand.get(k, 0.0) + r["value"]
        lines = []
        for kind, unit in sorted(grand):
            what = "All areas" if kind == "area" else "All lengths"
            lines.append("%s %s %s"
                         % (what.ljust(12),
                            f"{grand[(kind, unit)]:,.2f}".rjust(12),
                            self._takeoff_unit(kind, unit)))
        totals = QLabel("\n".join(lines))
        # plain text, never rich text: the unit comes from whatever the user
        # typed when calibrating, and that must not be able to render as markup
        totals.setTextFormat(Qt.PlainText)
        # fixed pitch so the figures line up under each other
        mono = totals.font()
        mono.setFamily("Consolas")
        mono.setFixedPitch(True)
        totals.setFont(mono)
        lay.addWidget(QLabel("<b>Totals</b>"))
        lay.addWidget(totals)
        # the panel is where someone is looking at these numbers, so the way
        # to get them out belongs here as well as in the menu
        out = QPushButton("Export to CSV…")
        out.clicked.connect(self.export_takeoff)
        lay.addWidget(out)

        notes = []
        n_legacy = sum(1 for r in rows if r["legacy"])
        if n_legacy:
            notes.append(
                "%d measurement%s predate%s labelling, so %s listed under "
                "Unlabelled. %s recomputed at the page's CURRENT scale, which "
                "may not be the scale %s drawn at."
                % (n_legacy, "" if n_legacy == 1 else "s",
                   "s" if n_legacy == 1 else "",
                   "it is" if n_legacy == 1 else "they are",
                   "It is" if n_legacy == 1 else "They are",
                   "it was" if n_legacy == 1 else "they were"))
        raw = sorted(set(r["page"] + 1 for r in rows if r["unit"] == "in"))
        if raw:
            notes.append(
                "Page%s %s %s not calibrated, so %s measurements are in PAPER "
                "inches, not real distances. Calibrate %s page to get real "
                "figures."
                % ("" if len(raw) == 1 else "s",
                   ", ".join(str(n) for n in raw),
                   "is" if len(raw) == 1 else "are",
                   "its" if len(raw) == 1 else "their",
                   "that" if len(raw) == 1 else "each"))
        for text in notes:
            note = QLabel(text)
            note.setWordWrap(True)
            note.setTextFormat(Qt.PlainText)
            lay.addWidget(note)

        self.takeoff_dock.setWidget(container)

    # ---- forms panel (M4) ----
    def _build_forms_panel(self):
        self.forms_dock = QDockWidget("Form Fields", self)
        self.forms_dock.setFeatures(
            QDockWidget.DockWidgetMovable | QDockWidget.DockWidgetClosable)
        self.forms_dock.setWidget(QWidget())
        self.forms_dock.setMinimumWidth(240)
        self.addDockWidget(Qt.RightDockWidgetArea, self.forms_dock)
        # the panel follows the document: hidden until one actually has fields,
        # unless the user has hidden it themselves, which sticks
        self._forms_user_hidden = False
        self._loading_forms = False
        self.forms_dock.hide()

    def _load_forms(self):
        container = QWidget()
        lay = QVBoxLayout(container)
        doc = self.current_doc()
        fields = doc.list_fields() if (doc and doc.doc) else []
        if not fields:
            lay.addWidget(QLabel("No fillable form fields in this document."))
            lay.addStretch(1)
        else:
            lay.addWidget(QLabel(f"{len(fields)} field(s)"))
            flatten = QPushButton("Flatten form (bake values in)")
            flatten.clicked.connect(self.flatten_form)
            lay.addWidget(flatten)
            form = QWidget()
            fl = QFormLayout(form)
            for fld in fields:
                editor = self._make_field_editor(fld)
                label = fld["name"] or "(unnamed)"
                if editor is not None:
                    fl.addRow(label, editor)
                else:
                    fl.addRow(label,
                              QLabel(f"[{fld['type_str']}] {fld['value']}"))
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setWidget(form)
            lay.addWidget(scroll, 1)
        self.forms_dock.setWidget(container)
        show = bool(fields) and not self._forms_user_hidden
        if self._fs is not None:
            self._fs["panels"][self.forms_dock] = show    # show it on leaving
            return
        self._loading_forms = True
        try:
            self.forms_dock.setVisible(show)
        finally:
            self._loading_forms = False

    # ---- movable objects: tool requests, signatures, paste ----
    def _on_request_tool(self, name):
        a = getattr(self, "_tool_actions", {}).get(name)
        if a is not None:
            a.setChecked(True)
        self.set_tool(name)

    def create_signature(self):
        if SignatureDialog(self).exec() == QDialog.Accepted:
            self._on_request_tool("signature")
            self.statusBar().showMessage(
                "Signature saved. Click on the page where it should go.", 5000)

    def delete_signature(self):
        p = _signature_path()
        if not os.path.exists(p):
            self.statusBar().showMessage("There is no saved signature.", 3000)
            return
        if QMessageBox.question(
                self, "Delete Saved Signature",
                "Delete the signature saved on this computer? Signatures already "
                "placed in documents are not affected.") != QMessageBox.Yes:
            return
        try:
            os.remove(p)
            self.statusBar().showMessage("Saved signature deleted.", 3000)
        except OSError as e:
            QMessageBox.warning(self, "Delete Saved Signature", str(e))

    def paste_picture(self):
        v = self.current_view()
        if v is None or not v.paste_picture():
            self.statusBar().showMessage(
                "Copy a picture first (from a browser, Paint or File Explorer).", 4000)

    def change_initials(self):
        cur = _load_initials()
        text, ok = QInputDialog.getText(self, "Initials", "Your initials:", text=cur)
        if not ok:
            return
        text = text.strip()
        if not text:
            return
        if _save_initials(text):
            self.statusBar().showMessage("Initials saved.", 3000)

    def _after_page_content_change(self, v, msg):
        page = v.current_page()
        v.relayout()
        self._load_thumbnails()
        v.goto_page(min(page, v.doc.page_count - 1))
        self._update_undo_action()
        self._on_doc_changed(v)
        self.statusBar().showMessage(msg, 4000)

    def find_replace(self):
        dlg = getattr(self, "_fr_dialog", None)
        if dlg is None:
            dlg = self._fr_dialog = FindReplaceDialog(self)
        sel = ""
        v = self.current_view()
        if v is not None and getattr(v, "_last_selection", ""):
            sel = v._last_selection.split("\n")[0][:80]
        if sel and not dlg.isVisible():
            dlg.find.setText(sel)
        dlg.show()
        dlg.raise_()
        dlg.activateWindow()
        dlg.find.setFocus()
        dlg.find.selectAll()

    def remove_crop_cmd(self):
        v = self.current_view()
        if not v or not v.doc.doc:
            return
        dlg = QDialog(self)
        dlg.setWindowTitle("Remove Crop")
        lay = QVBoxLayout(dlg)
        lay.addWidget(QLabel("Show the whole page again on:"))
        scope = PageScope(v.doc.page_count, v.current_page())
        lay.addWidget(scope)
        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        lay.addWidget(btns)
        if dlg.exec() != QDialog.Accepted:
            return
        n = v.doc.remove_crop(scope.indices())
        self._after_page_content_change(
            v, "Crop removed from %d page(s)" % n if n else "Those pages weren't cropped")

    def headers_footers_cmd(self):
        v = self.current_view()
        if not v or not v.doc.doc:
            return
        src = v.doc.path or v.doc.source_path or ""
        date = QLocale.system().toString(QDate.currentDate(), QLocale.ShortFormat)
        dlg = HeaderFooterDialog(self, v.doc.page_count, v.current_page(),
                                 os.path.basename(src), date)
        if dlg.exec() != QDialog.Accepted:
            return
        s = dlg.spec()
        if not s["indices"]:
            QMessageBox.information(self, "Headers & Footers", "No pages to add them to.")
            return
        if not any(t.strip() for t in s["slots"].values()):
            return
        n = v.doc.add_headers_footers(
            s["indices"], s["slots"], s["fontname"], s["fontsize"], s["color"],
            s["margin"], s["first_number"], s["bates"],
            os.path.basename(src), date)
        self._after_page_content_change(v, "Added to %d page(s)" % n)

    def watermark_cmd(self):
        v = self.current_view()
        if not v or not v.doc.doc:
            return
        dlg = WatermarkDialog(self, v.doc.page_count, v.current_page())
        if dlg.exec() != QDialog.Accepted:
            return
        s = dlg.spec()
        if not s["text"] or not s["indices"]:
            return
        n = v.doc.add_watermark(s["indices"], s["text"], s["fontname"], s["fontsize"],
                                s["color"], s["opacity"], s["diagonal"], s["behind"])
        self._after_page_content_change(v, "Watermark added to %d page(s)" % n)

    def insert_blank_page(self):
        v = self.current_view()
        if not v or not v.doc.doc:
            return
        n = v.doc.insert_blank_page(v.current_page())
        v.relayout()
        self._load_thumbnails()
        v.goto_page(n)
        self._update_undo_action()
        self.statusBar().showMessage("Blank page added", 3000)

    def combine_files(self):
        # every document open in this window, in tab order, as it is right now
        start = []
        for i in range(self.tabs.count()):
            view = self.tabs.widget(i)
            doc = getattr(view, "doc", None)
            if doc is None or doc.doc is None:
                continue
            label = self.tabs.tabText(i).strip()
            if doc.dirty:
                label += "   (open - includes unsaved changes)"
            else:
                label += "   (open)"
            start.append((label, doc))
        dlg = CombineDialog(self, start)
        if dlg.exec() != QDialog.Accepted:
            return
        items = dlg.items()
        first = next((it if isinstance(it, str) else it.path for it in items
                      if (it if isinstance(it, str) else it.path)), None)
        folder = os.path.dirname(first) if first else os.path.expanduser("~")
        stem = os.path.splitext(os.path.basename(first))[0] if first else "Combined"
        out, _ = QFileDialog.getSaveFileName(
            self, "Save combined PDF", os.path.join(folder, stem + " combined.pdf"),
            "PDF files (*.pdf)")
        if not out:
            return
        if not out.lower().endswith(".pdf"):
            out += ".pdf"
        taken = set()
        for it in items:
            p = it if isinstance(it, str) else it.path
            if p:
                taken.add(os.path.normcase(os.path.abspath(p)))
        if os.path.normcase(os.path.abspath(out)) in taken:
            QMessageBox.warning(self, "Combine Files",
                                "Choose a new name - that file is one of the ones "
                                "being combined.")
            return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            n, skipped = combine_pdfs(items, out)
        except Exception as e:
            QApplication.restoreOverrideCursor()
            QMessageBox.critical(self, "Combine Files", str(e))
            return
        QApplication.restoreOverrideCursor()
        if skipped:
            QMessageBox.information(
                self, "Combine Files",
                "Combined %d page(s). Left out:\n\n" % n +
                "\n".join("%s - %s" % (os.path.basename(p), why) for p, why in skipped))
        self.statusBar().showMessage("Combined %d page(s) into %s" % (n, os.path.basename(out)), 5000)
        self.open_file(out)

    # ---- properties panel ----
    def _build_properties_panel(self):
        self.props_dock = QDockWidget("Properties", self)
        self.props_dock.setFeatures(
            QDockWidget.DockWidgetMovable | QDockWidget.DockWidgetClosable)
        self.props_dock.setMinimumWidth(230)
        self.props_dock.setWidget(QWidget())
        self.addDockWidget(Qt.RightDockWidgetArea, self.props_dock)
        # shown the first time something is selected, unless the user has hidden it
        self._props_user_hidden = False
        self._props_auto = False
        self._props_busy = False
        self.props_dock.hide()
        self.props_dock.visibilityChanged.connect(self._on_props_visibility)
        self._load_properties()

    def _on_props_visibility(self, visible):
        if not self._props_auto and self.isVisible() and self._fs is None:
            self._props_user_hidden = not visible

    def _on_object_selected(self, view, info):
        if view is not self.current_view() or self._props_busy:
            return
        self._load_properties(view)
        if (info is not None and not self.props_dock.isVisible()
                and not self._props_user_hidden and self._fs is None):
            self._props_auto = True
            try:
                self.props_dock.show()
            finally:
                self._props_auto = False

    @staticmethod
    def _paint_swatch(btn, rgb):
        if rgb is None:
            btn.setText("None")
            btn.setStyleSheet("")
        else:
            r, g, b = [int(round(max(0.0, min(1.0, v)) * 255)) for v in rgb]
            btn.setText("")
            btn.setStyleSheet("background: rgb(%d,%d,%d); min-height: 20px; "
                              "border: 1px solid #8996a3;" % (r, g, b))

    def _crop_picture(self, view):
        info = view._obj
        if not info or not info.get("is_image"):
            return
        if info.get("type") == "pageimage":
            data = view.doc._page_image_bytes(info["img_xref"]) if info.get("img_xref") else None
            img0 = QImage.fromData(data) if data else QImage()
            t = info.get("transform") or ()
            if not img0.isNull() and len(t) >= 4:
                n1, n2 = math.hypot(t[0], t[1]) or 1, math.hypot(t[2], t[3]) or 1
                img0 = img0.transformed(QTransform(round(t[0] / n1), round(t[1] / n1),
                                                   round(t[2] / n2), round(t[3] / n2), 0, 0))
            data = _qimage_png_bytes(img0) if not img0.isNull() else None
        else:
            data = view.doc._stamp_image_png(info["xref"])
        img = QImage.fromData(data) if data else QImage()
        if img.isNull():
            return
        rot = view.doc.doc[info["page"]].rotation
        if rot:
            img = img.transformed(QTransform().rotate(rot))    # as the reader sees it
        dlg = CropImageDialog(self, img)
        if dlg.exec() != QDialog.Accepted:
            return
        fr = dlg.fracs()
        if fr == (0.0, 0.0, 1.0, 1.0):
            return
        self._props_apply(view, lambda d, p, x: d.crop_image_object(p, x, fr))

    def _props_apply(self, view, fn):
        info = view._obj
        if not info:
            return
        self._props_busy = True
        try:
            if info.get("type") == "pageimage":
                if view.ensure_movable() is None:
                    return
                info = view._obj
            new = fn(view.doc, info["page"], info["xref"])
            view._rerender_page(info["page"])
            view.select_object(info["page"], new if new is not None else info["xref"])
        finally:
            self._props_busy = False
        view.documentChanged.emit()
        if view._obj is None:
            self._load_properties(view)

    def _load_properties(self, view=None):
        view = view if view is not None else self.current_view()
        info = getattr(view, "_obj", None) if view is not None else None
        w = QWidget()
        lay = QVBoxLayout(w)
        if not info:
            lab = QLabel("Choose Select Objects on the toolbar, then click a picture, "
                         "text box, signature, shape or note to change it here.")
            lab.setWordWrap(True)
            lay.addWidget(lab)
            lay.addStretch(1)
        else:
            self._fill_properties(view, info, lay)
        old = self.props_dock.widget()
        self.props_dock.setWidget(w)
        if old is not None:
            old.deleteLater()

    def _fill_properties(self, view, info, lay):
        t = info["type"]
        lay.addWidget(QLabel("<b>%s</b> · page %d" % (info["label"], info["page"] + 1)))
        form = QFormLayout()
        lay.addLayout(form)

        def apply(fn):
            self._props_apply(view, fn)

        def colour_button(rgb, on_pick, title):
            b = QPushButton()
            self._paint_swatch(b, rgb)

            def pick():
                cur = b.property("rgb")
                init = QColor.fromRgbF(*cur) if cur else QColor(0, 0, 0)
                c = QColorDialog.getColor(init, self, title)
                if c.isValid():
                    val = (c.redF(), c.greenF(), c.blueF())
                    b.setProperty("rgb", list(val))
                    self._paint_swatch(b, val)
                    on_pick(val)
            b.setProperty("rgb", list(rgb) if rgb else None)
            b.clicked.connect(pick)
            return b

        def with_none(btn, on_none):
            row = QHBoxLayout()
            row.addWidget(btn, 1)
            nb = QPushButton("None")

            def clear():
                btn.setProperty("rgb", None)
                self._paint_swatch(btn, None)
                on_none()
            nb.clicked.connect(clear)
            row.addWidget(nb)
            return row

        def opacity_spin(on_set):
            sp = QSpinBox()
            sp.setRange(10, 100)
            sp.setSuffix(" %")
            sp.setKeyboardTracking(False)
            sp.setValue(int(round(info["opacity"] * 100)))
            sp.valueChanged.connect(lambda v: on_set(v / 100.0))
            return sp

        if t == fitz.PDF_ANNOT_FREE_TEXT:
            eb = QPushButton("Edit Text")
            eb.clicked.connect(lambda: view.edit_text_object(view._obj["page"], view._obj["xref"])
                               if view._obj else None)
            form.addRow(eb)
            fc = QComboBox()
            for label, code in TEXT_FONTS:
                fc.addItem(label, code)
            fc.setCurrentIndex(max(0, fc.findData(info.get("fontname", "helv"))))
            fc.currentIndexChanged.connect(
                lambda i: apply(lambda d, p, x: d.update_textbox(p, x, fontname=fc.itemData(i))))
            form.addRow("Font:", fc)
            sz = QSpinBox()
            sz.setRange(6, 96)
            sz.setKeyboardTracking(False)
            sz.setValue(int(round(info.get("fontsize", 12))))
            sz.valueChanged.connect(
                lambda v: apply(lambda d, p, x: d.update_textbox(p, x, fontsize=float(v))))
            form.addRow("Size:", sz)
            form.addRow("Text colour:", colour_button(
                info.get("text_color"),
                lambda c: apply(lambda d, p, x: d.update_textbox(p, x, color=c)), "Text colour"))
            bg = colour_button(_rgb3(info["colors"].get("stroke")),
                               lambda c: apply(lambda d, p, x: d.update_textbox(p, x, fill=c)),
                               "Background")
            form.addRow("Background:", with_none(
                bg, lambda: apply(lambda d, p, x: d.update_textbox(p, x, fill=None))))
            form.addRow("Opacity:", opacity_spin(
                lambda o: apply(lambda d, p, x: d.update_textbox(p, x, opacity=o))))
        elif info["is_image"]:
            row = QHBoxLayout()
            rl = QPushButton("Rotate Left")
            rr = QPushButton("Rotate Right")
            rl.clicked.connect(lambda: apply(lambda d, p, x: d.rotate_image_object(p, x, -90)))
            rr.clicked.connect(lambda: apply(lambda d, p, x: d.rotate_image_object(p, x, 90)))
            row.addWidget(rl)
            row.addWidget(rr)
            form.addRow(row)
            cb = QPushButton("Crop…")
            cb.clicked.connect(lambda: self._crop_picture(view))
            form.addRow(cb)
            form.addRow("Opacity:", opacity_spin(
                lambda o: apply(lambda d, p, x: d.set_object_style(p, x, opacity=o))))
            tip = QLabel("Corner handles keep the shape. Hold Shift to stretch it.")
            tip.setWordWrap(True)
            form.addRow(tip)
        else:
            if t != fitz.PDF_ANNOT_STAMP:
                form.addRow("Colour:", colour_button(
                    _rgb3(info["colors"].get("stroke")),
                    lambda c: apply(lambda d, p, x: d.set_object_style(p, x, stroke=c)),
                    "Colour"))
            if t in (fitz.PDF_ANNOT_SQUARE, fitz.PDF_ANNOT_CIRCLE, fitz.PDF_ANNOT_POLYGON):
                fb = colour_button(_rgb3(info["colors"].get("fill")),
                                   lambda c: apply(lambda d, p, x: d.set_object_style(p, x, fill=c)),
                                   "Fill")
                form.addRow("Fill:", with_none(
                    fb, lambda: apply(lambda d, p, x: d.set_object_style(p, x, fill=None))))
            if t == fitz.PDF_ANNOT_LINE:
                ec = QComboBox()
                choices = [("None", (0, 0)), ("Arrow at the end", (0, 5)),
                           ("Arrows at both ends", (5, 5))]
                for label, val in choices:
                    ec.addItem(label, val)
                cur = tuple(info.get("line_ends") or (0, 0))
                ec.setCurrentIndex(next((i for i, (_l, v) in enumerate(choices) if v == cur), 0))
                ec.currentIndexChanged.connect(
                    lambda i: apply(lambda d, p, x: d.set_object_style(
                        p, x, line_ends=tuple(ec.itemData(i)))))
                form.addRow("Ends:", ec)
            if t in (fitz.PDF_ANNOT_SQUARE, fitz.PDF_ANNOT_CIRCLE, fitz.PDF_ANNOT_POLYGON,
                     fitz.PDF_ANNOT_INK, fitz.PDF_ANNOT_LINE, fitz.PDF_ANNOT_POLY_LINE):
                ws = QDoubleSpinBox()
                ws.setRange(0.5, 20.0)
                ws.setSingleStep(0.5)
                ws.setKeyboardTracking(False)
                ws.setValue(float(info["border"] or 1.0))
                ws.valueChanged.connect(
                    lambda v: apply(lambda d, p, x: d.set_object_style(p, x, width=v)))
                form.addRow("Line width:", ws)
            form.addRow("Opacity:", opacity_spin(
                lambda o: apply(lambda d, p, x: d.set_object_style(p, x, opacity=o))))
        if info.get("type") == "pageimage":
            note = QLabel("This picture is part of the page. Moving or changing it lifts it "
                          "out as a movable picture; Final Copy puts it back into the page.")
            note.setWordWrap(True)
            lay.addWidget(note)
        if not info.get("movable"):
            note = QLabel("Highlights follow the text they mark, so they can't be moved.")
            note.setWordWrap(True)
            lay.addWidget(note)
        lay.addStretch(1)
        db = QPushButton("Delete")
        db.clicked.connect(view.delete_selected_object)
        lay.addWidget(db)

    def _on_forms_visibility(self, visible):
        """Remember that the user hid the panel, so loading a form does not reopen it.

        The View-menu tick is handled by the dock's own toggleViewAction, not here.
        """
        if not self._loading_forms and self.isVisible() and self._fs is None:
            self._forms_user_hidden = not visible

    def _make_field_editor(self, fld):
        page, name, cat = fld["page"], fld["name"], fld["category"]
        if cat == "text":
            e = QLineEdit(str(fld["value"] or ""))
            e.editingFinished.connect(
                lambda e=e, page=page, name=name: self._set_field(page, name, e.text()))
            return e
        if cat == "checkbox":
            c = QCheckBox()
            c.setChecked(fld["checked"])
            c.stateChanged.connect(
                lambda st, page=page, name=name: self._set_field(page, name, st == 2))
            return c
        if cat == "choice":
            cb = QComboBox()
            cb.addItems([str(o) for o in (fld["options"] or [])])
            cur = str(fld["value"] or "")
            if cur:
                i = cb.findText(cur)
                if i >= 0:
                    cb.setCurrentIndex(i)
            cb.currentTextChanged.connect(
                lambda txt, page=page, name=name: self._set_field(page, name, txt))
            return cb
        if cat == "radio":
            cb = QComboBox()
            cb.addItem("(none)")
            cb.addItems([str(o) for o in (fld["options"] or [])])
            cur = str(fld["value"] or "")
            if cur:
                i = cb.findText(cur)
                if i >= 0:
                    cb.setCurrentIndex(i)
            cb.currentTextChanged.connect(
                lambda txt, name=name: self._set_radio(name, txt))
            return cb
        return None

    def _set_field(self, page, name, value):
        doc = self.current_doc()
        v = self.current_view()
        if not doc:
            return
        if doc.set_field(page, name, value):
            if v:
                v._rerender_page(page)
            self._update_undo_action()
            self.statusBar().showMessage(f"Set “{name}”", 2000)

    def _set_radio(self, name, on_state):
        if not on_state or on_state == "(none)":
            return
        doc = self.current_doc()
        v = self.current_view()
        if not doc:
            return
        if doc.set_radio(name, on_state):
            if v:
                v.relayout()      # radio widgets may sit on any page
            self._update_undo_action()
            self.statusBar().showMessage(f"Set “{name}”", 2000)

    def flatten_form(self):
        doc = self.current_doc()
        v = self.current_view()
        if not doc or not doc.doc:
            return
        try:
            doc.flatten_forms()
        except Exception as e:
            QMessageBox.warning(self, "Flatten", str(e))
            return
        if v:
            v.relayout()
        self._load_forms()
        self._load_thumbnails()
        self._update_undo_action()
        self.statusBar().showMessage("Form flattened", 3000)

    def _page_ops(self):
        """(label, slot) list for page operations — shared by the toolbar and menu."""
        return [
            ("Rotate", self.rotate_current),
            ("Delete Page", self.delete_current),
            ("Move Up", lambda: self.move_current(-1)),
            ("Move Down", lambda: self.move_current(1)),
            (None, None),
            ("Insert Blank Page", self.insert_blank_page),
            ("Insert PDF…", self.insert_pdf),
            ("Extract Pages…", self.extract_pages),
            ("Split to Single Pages…", self.split_pages),
            (None, None),
            ("Crop Pages (drag a box)", lambda: self._on_request_tool("crop")),
            ("Remove Crop…", self.remove_crop_cmd),
            ("Headers, Footers & Page Numbers…", self.headers_footers_cmd),
            ("Watermark…", self.watermark_cmd),
        ]

    def _build_toolbar(self):
        tb = QToolBar("Toolbar")
        tb.setObjectName("MainToolbar")
        tb.setMovable(False)
        self.toolbar = tb
        self.addToolBar(tb)

        def cmd(text, slot, shortcut=None, tip=None):
            a = QAction(text, self)
            a.triggered.connect(slot)
            if shortcut:
                a.setShortcut(QKeySequence(shortcut))
            a.setToolTip(tip or text)
            return a

        # annotation / selection tools share one exclusive group
        self.tool_group = QActionGroup(self)
        self.tool_group.setExclusive(True)

        self._tool_actions = {}     # tool name -> its toolbar action (for requestTool)

        def tool_act(text, name):
            a = QAction(text, self)
            a.setCheckable(True)
            a.triggered.connect(lambda: self.set_tool(name))
            self.tool_group.addAction(a)
            self._tool_actions.setdefault(name, a)
            return a

        # --- create every action once; shared by the toolbar and the menus ---
        self.undo_act = cmd("Undo", self.undo, "Ctrl+Z")
        self.undo_act.setEnabled(False)
        self.redo_act = cmd("Redo", self.redo, "Ctrl+Y")
        self.redo_act.setEnabled(False)

        self.act_select = tool_act("Select Text", "text")
        self.act_objselect = tool_act("Select Objects", "select")
        self.act_objselect.setToolTip("Select Objects: click a picture, text box, "
                                      "signature, shape or note to move, resize or change it")
        self.act_addtext = tool_act("Add Text", "addtext")
        self.act_addpicture = tool_act("Add Picture…", "photo")
        self.act_signature = tool_act("Place Signature", "signature")
        self.act_link = tool_act("Link", "link")
        self.act_link.setToolTip("Link: drag a box to make a link; click a link to change it")
        self.act_newsig = cmd("Create Signature…", self.create_signature)
        self.act_delsig = cmd("Delete Saved Signature", self.delete_signature)
        # Ctrl+V is handled by the page view itself so it never steals paste from
        # the Find box or a form field; the text after the tab only displays it
        self.act_pastepic = cmd("Paste Picture\tCtrl+V", self.paste_picture,
                                tip="Put a copied picture on the current page")
        self.act_pan = tool_act("Pan", "pan")
        self.act_pan.setChecked(True)

        self.act_highlight = tool_act("Highlight", "highlight")
        self.act_underline = tool_act("Underline", "underline")
        self.act_strike = tool_act("Strikethrough", "strikeout")
        self.act_line = tool_act("Line", "line")
        self.act_arrow = tool_act("Arrow", "arrow")
        self.act_date = tool_act("Date", "date")
        self.act_initials = tool_act("Initials", "initials")
        self.act_check = tool_act("Checkmark \u2713", "check")
        self.act_cross = tool_act("Cross \u2717", "cross")
        self.act_setinitials = cmd("Change Initials…", self.change_initials)
        self.act_pen = tool_act("Pen", "pen")
        self.act_note = tool_act("Note", "note")
        self.act_rect = tool_act("Rectangle", "rect")
        self.act_oval = tool_act("Oval", "oval")
        self.act_delete = tool_act("Delete Annotation", "delete")
        self.act_color = cmd("Color…", self.pick_color, tip="Annotation colour")

        self.act_edittext = tool_act("Edit Text", "edittext")
        self.act_edittext.setToolTip("Edit Text: click a paragraph that is part of the "
                                     "page to change its words")
        self.act_findreplace = cmd("Find and Replace…", self.find_replace, "Ctrl+H")
        self.act_replaceimg = tool_act("Replace Image", "replaceimg")
        self.act_redact = tool_act("Redact (permanent)", "redact")

        def dropdown(label, actions):
            btn = QToolButton(self)
            btn.setText(label)
            btn.setPopupMode(QToolButton.InstantPopup)
            menu = QMenu(btn)
            for a in actions:
                if a is None:
                    menu.addSeparator()
                else:
                    menu.addAction(a)
            btn.setMenu(menu)
            tb.addWidget(btn)
            return btn

        # --- lay the bar out in tidy groups ---
        tb.addAction(self.undo_act)
        tb.addAction(self.redo_act)
        tb.addSeparator()
        tb.addAction(self.act_select)
        tb.addAction(self.act_objselect)
        tb.addAction(self.act_pan)
        tb.addSeparator()
        dropdown("Insert ▾", [self.act_addtext, self.act_addpicture, self.act_pastepic,
                              self.act_link,
                              None, self.act_signature, self.act_newsig, self.act_delsig,
                              None, self.act_date, self.act_initials, self.act_check,
                              self.act_cross, self.act_setinitials])
        dropdown("Annotate ▾", [self.act_highlight, self.act_underline, self.act_strike,
                                None, self.act_pen, self.act_note, self.act_rect,
                                self.act_oval, self.act_line, self.act_arrow,
                                None, self.act_delete, self.act_color])
        dropdown("Edit ▾", [self.act_edittext, self.act_findreplace, self.act_replaceimg,
                            None, self.act_redact])

        # page-operation actions, mirrored into Tools ▸ Pages (own actions, same slots)
        page_actions = []
        for text, slot in self._page_ops():
            if text is None:
                page_actions.append(None)
            else:
                pa = QAction(text, self)
                pa.triggered.connect(slot)
                page_actions.append(pa)
        dropdown("Pages ▾", page_actions)
        tb.addSeparator()

        # search
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Find…")
        self.search_box.setAccessibleName("Find in document")
        self.search_box.setFixedWidth(180)
        self.search_box.returnPressed.connect(self.do_search)
        tb.addWidget(self.search_box)
        tb.addAction(cmd("◀", self.search_prev, tip="Previous match"))
        tb.addAction(cmd("▶", self.search_next, tip="Next match"))

    # ---- tab lifecycle ----
    _OPEN_FILTER = (
        "All supported (*.pdf *.png *.jpg *.jpeg *.bmp *.gif *.tif *.tiff *.webp "
        "*.xps *.oxps *.epub *.cbz *.fb2 *.svg *.mobi *.txt *.md *.markdown *.log "
        "*.csv *.py *.json);;"
        "PDF (*.pdf);;"
        "Images (*.png *.jpg *.jpeg *.bmp *.gif *.tif *.tiff *.webp);;"
        "Documents (*.xps *.oxps *.epub *.cbz *.fb2 *.svg *.mobi);;"
        "Text (*.txt *.md *.markdown *.log *.csv *.py *.json);;"
        "All files (*)")

    def open_file(self, path=None, force_here=False, start_dir=""):
        if not path:
            path, _ = QFileDialog.getOpenFileName(
                self, "Open file", start_dir, self._OPEN_FILTER)
        if not path:
            return
        # A new window is used when the reader asked for one (the File-menu
        # preference) OR when this window already holds a document and tabs are
        # not unlocked. Opening is never refused: the licence buys tabs, not the
        # right to read. Skip when this window is still empty (open here rather
        # than spawn an empty one) or when the caller explicitly asks to open
        # here (e.g. the freshly spawned window).
        wants_new_window = self._open_in_new_window or not self._tabs_unlocked()
        if wants_new_window and not force_here and self.tabs.count() > 0:
            # Did the reader ask for this, or did the licence decide it? Only
            # the second one needs explaining.
            forced = not self._open_in_new_window
            win = self._spawn_window()
            win.open_file(path, force_here=True)
            if forced:
                self._maybe_tabs_locked_notice()
            return
        doc = PdfDocument()
        self._apply_measure_prefs(doc)
        password = None
        while True:
            try:
                doc.open(path, password)
                break
            except PasswordRequired:
                password, ok = QInputDialog.getText(
                    self, "Password required",
                    f"“{os.path.basename(path)}” is protected.\nEnter password:",
                    QLineEdit.Password)
                if not ok:
                    return
            except Exception as e:
                QMessageBox.critical(self, "Open failed", str(e))
                return
        if self._safe_open:
            try:
                doc.sanitize_active_content()
            except Exception:
                pass
        view = PageView()
        view._src_path = os.path.abspath(path)
        view.setAccessibleName("Document view")
        view.stamp_spec = self._stamp_spec
        self._apply_view_a11y(view)          # invert / ruler / magnifier state
        view.set_document(doc)
        view.setBackgroundBrush(self._canvas_color())
        view.pageChanged.connect(self._on_page_changed)
        view.documentChanged.connect(lambda v=view: self._on_doc_changed(v))
        view.objectSelected.connect(lambda info, v=view: self._on_object_selected(v, info))
        view.requestTool.connect(self._on_request_tool)
        label = os.path.basename(path)
        if doc.converted:
            label += "  (→ PDF)"
        idx = self.tabs.addTab(view, label)
        self.tabs.setCurrentIndex(idx)
        self._add_recent(path)
        # restore last page / zoom for this file, if remembered
        st = self._doc_state.get(os.path.abspath(path))
        if st:
            try:
                view.set_zoom(float(st.get("zoom", view.zoom)))
                view.goto_page(int(st.get("page", 0)))
            except Exception:
                pass
        if self._safe_open:
            self.statusBar().showMessage(
                "Safe Open: active content blocked — this document has not "
                "connected to the internet.", 8000)
        elif doc.converted:
            self.statusBar().showMessage(
                "Converted to PDF — use Save As to keep it", 5000)
        else:
            self.statusBar().showMessage(f"{doc.page_count} pages", 4000)

    # ---- crash recovery: offering back what an earlier session left ----
    def offer_recoveries(self):
        """Show the chooser if anything was left behind. Never raises.

        Called once, from the primary instance only, after the window is up: a
        second launch hands its files over and exits, so it must never also
        offer the recoveries the first one is already showing.
        """
        try:
            entries = scan_recoveries()
        except Exception:
            return
        if not entries:
            return
        dlg = RecoveryDialog(entries, self)
        result = dlg.exec()
        chosen = dlg.chosen()
        if result == RecoveryDialog.DISCARD:
            self._discard_recoveries(chosen)
        elif result == QDialog.Accepted:
            for entry in chosen:
                self._open_recovered(entry)

    def _open_recovered(self, entry):
        """Open one recovery copy as an unsaved document.

        It opens DIRTY and with no path of its own, which is the truth: the
        changes in it are not in any file the reader can see. That is what makes
        the title marker and the close prompt honest, and it is what stops the
        first Ctrl+S quietly overwriting an original the reader may have crashed
        while deciding against.
        """
        # Tabs are the licensed part; recovery is not. Rather than refuse, hand
        # it to a window of its own, exactly as opening a file does.
        if self.tabs.count() > 0 and not self._tabs_unlocked():
            win = self._spawn_window()
            win._open_recovered(entry)
            return
        meta = entry.get("meta") or {}
        doc = PdfDocument()
        self._apply_measure_prefs(doc)
        try:
            doc.open_recovered(entry["pdf"], meta.get("path"),
                               meta.get("title"))
        except Exception as e:
            QMessageBox.critical(
                self, "Couldn't recover",
                "That recovered copy could not be opened:\n\n%s\n\nIt has been "
                "left where it is, so you can try again." % e)
            return
        # Adopt the id, so this document's own save or close clears exactly the
        # two files it came from - and so the timer refreshes that same copy
        # rather than starting a second one beside it.
        doc.recovery_id = entry.get("id")
        doc.recovery_written = time.time()
        view = PageView()
        view._src_path = None            # nothing to remember page/zoom against
        view.setAccessibleName("Document view")
        view.stamp_spec = self._stamp_spec
        self._apply_view_a11y(view)
        view.set_document(doc)
        view.setBackgroundBrush(self._canvas_color())
        view.pageChanged.connect(self._on_page_changed)
        view.documentChanged.connect(lambda v=view: self._on_doc_changed(v))
        view.objectSelected.connect(lambda info, v=view: self._on_object_selected(v, info))
        view.requestTool.connect(self._on_request_tool)
        label = "%s  (recovered)" % (meta.get("title") or "Recovered drawing")
        idx = self.tabs.addTab(view, label)
        self.tabs.setCurrentIndex(idx)
        self.statusBar().showMessage(
            "Recovered — not saved anywhere yet. Save it where you want it.",
            8000)

    def _discard_recoveries(self, entries):
        """Delete the chosen copies, after saying what that means.

        The default button is Cancel, and a copy that exists nowhere else is
        called out by name: this is the only irreversible thing the chooser can
        do, and the reader has just been told these files are their safety net.
        """
        if not entries:
            return
        n = len(entries)
        orphans = [e for e in entries if not (e.get("meta") or {}).get("path")]
        text = ("Discard this recovered drawing?" if n == 1 else
                "Discard these %d recovered drawings?" % n)
        info = "This cannot be undone."
        if orphans and n == 1:
            info += ("\n\nIt was never saved anywhere else, so its changes "
                     "are gone for good.")
        elif len(orphans) == 1:
            info += ("\n\nOne of them was never saved anywhere else, so its "
                     "changes are gone for good.")
        elif orphans:
            info += ("\n\n%d of them were never saved anywhere else, so their "
                     "changes are gone for good." % len(orphans))
        box = QMessageBox(self)
        box.setWindowTitle("Discard recovered work")
        box.setIcon(QMessageBox.Warning)
        box.setText(text)
        box.setInformativeText(info)
        box.setStandardButtons(QMessageBox.Discard | QMessageBox.Cancel)
        box.setDefaultButton(QMessageBox.Cancel)
        if box.exec() != QMessageBox.Discard:
            return
        gone = 0
        for entry in entries:
            rid = entry.get("id")
            if not rid:
                continue
            removed = False
            for path in recovery_paths(rid):
                try:
                    os.remove(path)
                    removed = True
                except Exception:
                    pass
            gone += 1 if removed else 0
        self.statusBar().showMessage(
            "Discarded %d recovered %s" % (gone, "drawing" if gone == 1 else "drawings"),
            5000)

    def _save_recovered(self, view):
        """The first save of a recovered document asks where it should go.

        It does NOT pick for the reader. The original on disk is still whatever
        they last saved, and they may well have crashed just after deciding they
        did not want these changes - so writing over it unasked could destroy
        the very version they meant to keep. Offering both is also what makes
        comparing them possible at all.
        """
        doc = view.doc
        orig = doc.recovered_from
        if not orig:
            self.save_file_as()          # never had a file; nothing to replace
            return
        box = QMessageBox(self)
        box.setWindowTitle("Recovered drawing")
        box.setIcon(QMessageBox.Question)
        box.setText("This drawing was recovered. Where should it go?")
        shown = os.path.normpath(orig)
        if os.path.isfile(orig):
            box.setInformativeText(
                "The original %s is still as you last saved it." % shown)
        else:
            box.setInformativeText(
                "Its original file, %s, is no longer there." % shown)
        as_new = box.addButton("Save as a new file…", QMessageBox.AcceptRole)
        replace = box.addButton("Replace the original", QMessageBox.DestructiveRole)
        cancel = box.addButton("Cancel", QMessageBox.RejectRole)
        box.setDefaultButton(as_new)
        box.exec()
        clicked = box.clickedButton()
        if clicked is cancel or clicked is None:
            return
        if clicked is replace:
            path = orig
        else:
            stem, ext = os.path.splitext(orig)
            path, _ = QFileDialog.getSaveFileName(
                self, "Save recovered drawing",
                "%s (recovered)%s" % (stem, ext or ".pdf"),
                "PDF files (*.pdf)")
            if not path:
                return
            if not path.lower().endswith(".pdf"):
                path += ".pdf"
        try:
            doc.save(path)               # clears dirty and drops the copy
        except Exception as e:
            QMessageBox.critical(self, "Save failed", str(e))
            return
        doc.recovered_from = None
        view._src_path = os.path.abspath(path)
        idx = self.tabs.indexOf(view)
        if idx >= 0:
            self.tabs.setTabText(idx, os.path.basename(path))
        self.setWindowTitle("JustPages — %s" % os.path.basename(path))
        self._add_recent(path)
        self.statusBar().showMessage("Saved", 3000)

    def _on_doc_changed(self, view):
        self._update_undo_action()
        self._maybe_original_notice(view)
        self._maybe_recovery_notice(view)
        # a measurement added, moved or undone changes the totals
        self._load_takeoff()

    def _remember_doc(self, view):
        p = getattr(view, "_src_path", None)
        if not p:
            return
        try:
            self._fs_run_restore()      # if Full Screen was only just left
            page, zoom = view.current_page(), view.zoom
            st = self._fs["views"].get(view) if self._fs else None
            if st:
                # remember the zoom from before Full Screen, not the fitted one
                page, zoom = view.shown_page(), st["zoom"]
                if page == st["entry"]:
                    page = st["page"]
            self._doc_state[p] = {"page": page, "zoom": round(zoom, 4)}
            # keep the map from growing without bound
            if len(self._doc_state) > 200:
                for k in list(self._doc_state)[:-200]:
                    self._doc_state.pop(k, None)
            self._settings["doc_state"] = self._doc_state
            self._save_settings()
        except Exception:
            pass

    def close_tab(self, index):
        view = self.tabs.widget(index)
        if view and view.doc.dirty:
            r = QMessageBox.question(
                self, "Unsaved changes",
                f"Save changes to {self.tabs.tabText(index)} before closing?",
                QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel)
            if r == QMessageBox.Save:
                self._save(view)
                # Still dirty means the save did not happen - cancelled, or it
                # failed. Closing anyway would drop this document's recovery
                # copy, which may be the only place those changes exist.
                if view.doc.dirty:
                    return
            elif r == QMessageBox.Cancel:
                return
        if view:
            self._remember_doc(view)
            # Closing deliberately - saved, or discarded on purpose - means
            # this document no longer needs recovering. Only THIS document:
            # another window may still be holding unsaved work of its own.
            try:
                view.doc.drop_recovery()
            except Exception:
                pass
        self.tabs.removeTab(index)
        if view:
            view.deleteLater()

    # ---- multiple windows ----
    def _spawn_window(self):
        """Create, register (via its __init__) and show a sibling window."""
        win = MainWindow()
        win.move(self.x() + 40, self.y() + 40)
        win.show()
        _fit_on_screen(win, near=self)
        return win

    def _set_maps_provider(self, key):
        """Which maps site 'Open in Maps' uses. Kept in step across windows, like
        the other File-menu preferences."""
        self._maps_provider = maps_provider(key)[0]
        self._settings["maps_provider"] = self._maps_provider
        self._save_settings()
        for w in _open_windows:
            if w is self or not hasattr(w, "maps_group"):
                continue
            w._maps_provider = self._maps_provider
            w._settings["maps_provider"] = self._maps_provider
            for act in w.maps_group.actions():
                act.blockSignals(True)
                act.setChecked(act.data() == self._maps_provider)
                act.blockSignals(False)
        self.statusBar().showMessage(
            "Addresses will open in %s." % maps_provider(self._maps_provider)[1], 4000)

    def _toggle_print_in_tabbar(self, on):
        self._print_in_tabbar = bool(on)
        self._settings["print_in_tabbar"] = self._print_in_tabbar
        self._save_settings()
        self.tabbar_print_btn.setVisible(self._print_in_tabbar)
        for w in _open_windows:
            if w is self or not hasattr(w, "print_tabbar_act"):
                continue
            w._print_in_tabbar = self._print_in_tabbar
            w._settings["print_in_tabbar"] = self._print_in_tabbar
            w.tabbar_print_btn.setVisible(self._print_in_tabbar and w._fs is None)
            w.print_tabbar_act.blockSignals(True)
            w.print_tabbar_act.setChecked(self._print_in_tabbar)
            w.print_tabbar_act.blockSignals(False)

    def _toggle_confirm_close(self, on):
        self._confirm_close = bool(on)
        self._settings["confirm_close"] = self._confirm_close
        self._save_settings()
        for w in _open_windows:
            if w is self or not hasattr(w, "confirm_close_act"):
                continue
            w._confirm_close = self._confirm_close
            w._settings["confirm_close"] = self._confirm_close
            w.confirm_close_act.blockSignals(True)
            w.confirm_close_act.setChecked(self._confirm_close)
            w.confirm_close_act.blockSignals(False)

    def _sync_new_window_act(self):
        """Make the menu item tell the truth about what the app will do.

        `_toggle_open_in_new_window` already refuses to turn this OFF without a
        licence - but that guard only runs when the user clicks. The checkbox is
        restored from settings at startup with no re-check, so a preference saved
        while licensed survives the licence lapsing, and the menu then shows
        UNCHECKED while `open_file` does the opposite. That is how an unchecked
        box came to be ignored, and why it read as a bug rather than as a
        licence limit (see HANDOFF 2026-12-15).

        The stored preference is left alone. It is still what the reader asked
        for, and it comes back the moment a licence does.
        """
        if not hasattr(self, "new_window_act"):
            return
        locked = not license_unlocked()
        self.new_window_act.blockSignals(True)
        self.new_window_act.setChecked(True if locked else self._open_in_new_window)
        self.new_window_act.blockSignals(False)
        self.new_window_act.setEnabled(not locked)
        self.new_window_act.setText(
            "Open each file in a new window (a licence is needed for tabs)"
            if locked else "Open each file in a new window")

    def _maybe_tabs_locked_notice(self):
        """Say why a file just opened in its own window, once.

        Only when the licence forced it, never when the reader asked for it.
        This is the moment the limit is actually felt, which is the fair moment
        to mention that there is something to buy - and without it the app looks
        broken rather than limited, which is worse for everybody.
        """
        if self._settings.get("tabs_locked_notice_seen"):
            return
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Information)
        box.setWindowTitle("Opened in a new window")
        box.setText("This document opened in its own window because tabs need "
                    "a licence.")
        box.setInformativeText(
            "Reading is always free, with as many documents open at once as you "
            "like \u2014 each in its own window.\n\n"
            "A licence lets you keep several documents as tabs inside one "
            "window instead.")
        cb = QCheckBox("Don't tell me about this again")
        box.setCheckBox(cb)
        unlock = box.addButton("Unlock…", QMessageBox.AcceptRole)
        box.addButton("Not now", QMessageBox.RejectRole)
        box.exec()
        if cb.isChecked():
            self._settings["tabs_locked_notice_seen"] = True
            self._save_settings()
        if box.clickedButton() is unlock:
            self.show_license()
            for w in _open_windows:
                w._sync_new_window_act()

    def _toggle_open_in_new_window(self, on):
        # Turning this OFF asks for tabs, which is the licensed feature. Turning
        # it ON is always allowed.
        if not on and not license_unlocked():
            unlocked = self._offer_tabs_licence()
            if not unlocked:
                self.new_window_act.blockSignals(True)
                self.new_window_act.setChecked(True)
                self.new_window_act.blockSignals(False)
                return
        self._open_in_new_window = bool(on)
        self._settings["open_in_new_window"] = self._open_in_new_window
        self._save_settings()
        # keep every open window in step for the rest of the session
        for w in _open_windows:
            if w is self or not hasattr(w, "new_window_act"):
                continue
            w._open_in_new_window = self._open_in_new_window
            w._settings["open_in_new_window"] = self._open_in_new_window
            w._sync_new_window_act()
        self._sync_new_window_act()
        self.statusBar().showMessage(
            "New files will now open in their own window."
            if on else "New files will now open as tabs in this window.", 4000)

    def _tab_context_menu(self, pos):
        bar = self.tabs.tabBar()
        index = bar.tabAt(pos)
        if index < 0:
            return
        menu = QMenu(self)
        a_new = menu.addAction("Open in New Window")
        a_new.setEnabled(self.tabs.count() > 1)   # popping the only tab is a no-op
        menu.addSeparator()
        a_close = menu.addAction("Close Tab")
        a_others = menu.addAction("Close Other Tabs")
        a_others.setEnabled(self.tabs.count() > 1)
        chosen = menu.exec(bar.mapToGlobal(pos))
        if chosen is None:
            return
        if chosen == a_new:
            self._move_tab_to_new_window(index)
        elif chosen == a_close:
            self.close_tab(index)
        elif chosen == a_others:
            self._close_other_tabs(index)

    def _move_tab_to_new_window(self, index):
        """Pop a tab out into a fresh window, keeping its document and edits."""
        view = self.tabs.widget(index)
        if view is None:
            return
        label = self.tabs.tabText(index)
        self.tabs.removeTab(index)
        view.setParent(None)
        # its signals point at this window — drop them; the new window rewires
        for sig in (view.pageChanged, view.documentChanged):
            try:
                sig.disconnect()
            except Exception:
                pass
        win = self._spawn_window()
        win._attach_view(view, label)

    def _attach_view(self, view, label):
        """Adopt a PageView moved from another window into a new tab here."""
        cur_page = view.current_page()
        idx = self.tabs.addTab(view, label)
        self.tabs.setCurrentIndex(idx)
        view.pageChanged.connect(self._on_page_changed)
        view.documentChanged.connect(lambda v=view: self._on_doc_changed(v))
        view.objectSelected.connect(lambda info, v=view: self._on_object_selected(v, info))
        view.requestTool.connect(self._on_request_tool)
        view.setBackgroundBrush(self._canvas_color())
        if view.invert != self._invert:
            view.invert = self._invert
            view.relayout()
        view.focus_ruler = self._focus_ruler
        view.magnifier = self._magnifier
        view.stamp_spec = self._stamp_spec
        self.on_tab_changed(idx)
        view.goto_page(cur_page)

    def _close_other_tabs(self, keep_index):
        keep = self.tabs.widget(keep_index)
        for i in range(self.tabs.count() - 1, -1, -1):
            if self.tabs.widget(i) is not keep:
                self.close_tab(i)

    def on_tab_changed(self, index):
        self._load_thumbnails()
        self._load_forms()
        self._load_takeoff()
        # the tab-bar Print button is pointless with nothing open
        if hasattr(self, "tabbar_print_btn"):
            self.tabbar_print_btn.setEnabled(self.tabs.count() > 0)
        if hasattr(self, "save_to_menu"):
            self.save_to_menu.menuAction().setEnabled(self.tabs.count() > 0)
        v = self.current_view()
        if v is not None:
            self.setWindowTitle(f"JustPages — {self.tabs.tabText(self.tabs.currentIndex())}")
            self._apply_tool_to_current()
        else:
            self.setWindowTitle(APP_TITLE)
        self._update_undo_action()
        self._update_reading()
        self._load_properties()
        if self._fs is not None:
            if v is None:
                self._leave_full_screen()       # last tab closed
            else:
                self._fs_settle.start()         # a tab not yet fitted

    # ---- thumbnails ----
    def _load_thumbnails(self):
        self._loading_thumbs = True
        self.thumbs.blockSignals(True)
        self.thumbs.clear()
        doc = self.current_doc()
        if doc and doc.doc:
            for i in range(doc.page_count):
                pix = doc.render_page(i, THUMB_WIDTH / doc.page_size(i)[0])
                it = QListWidgetItem(QIcon(pix), f"{i + 1}")
                it.setData(Qt.UserRole, i)
                self.thumbs.addItem(it)
        self.thumbs.blockSignals(False)
        self._loading_thumbs = False
        self._load_bookmarks()      # page changes and undo can move bookmarks too

    def _on_page_changed(self, idx):
        if self.sender() is self.current_view():
            self.thumbs.blockSignals(True)
            self.thumbs.setCurrentRow(idx)
            self.thumbs.blockSignals(False)
            if self.reading_dock.isVisible():
                self._update_reading()

    # ---- zoom ----
    def _zoom(self, factor):
        v = self.current_view()
        if v:
            v.set_zoom(v.zoom * factor)

    def _fit_width(self):
        v = self.current_view()
        if v:
            v.fit_width()

    def _fit_page(self):
        v = self.current_view()
        if v:
            v.fit_page()

    # ---- full screen ----
    def _set_full_screen_tick(self, on):
        self.fullscreen_act.blockSignals(True)
        self.fullscreen_act.setChecked(on)
        self.fullscreen_act.blockSignals(False)

    def _toggle_full_screen(self, on):
        if on:
            self._enter_full_screen()
            self._set_full_screen_tick(self._fs is not None)
        else:
            self._leave_full_screen()

    def _enter_full_screen(self):
        v = self.current_view()
        if v is None or self._fs is not None:
            return
        self._fs_run_restore()          # finish a leave still in progress
        v._commit_text_editor()
        v.drop_gestures()
        bars = [(w, not w.isHidden()) for w in
                (self.menuBar(), self.toolbar, self.tabs.tabBar(), self.statusBar())]
        panels = {d: not d.isHidden() for d in self.findChildren(QDockWidget)}
        self._fs = {"maximized": self.isMaximized(), "pos": (self.x(), self.y()),
                    "geom": self.geometry(), "normal": self.normalGeometry(),
                    "bars": bars, "panels": panels, "views": {}}
        self._fs_capture(v)
        for w, _was in bars:
            w.hide()
        self.tabbar_print_btn.hide()
        for d in panels:
            d.hide()
        self.showFullScreen()
        v.setFocus()
        self._show_fs_toast()
        self._fs_settle.start()

    def _fs_capture(self, view):
        """Note a view's zoom and position before Full Screen changes them."""
        self._fs["views"][view] = {
            "zoom": view.zoom, "page": view.current_page(),
            "h": view.horizontalScrollBar().value(),
            "v": view.verticalScrollBar().value(),
            "entry": None}              # page shown once fitted

    def _fs_fit_current(self):
        v = self.current_view()
        if self._fs is None or v is None:
            return
        if v not in self._fs["views"]:
            self._fs_capture(v)
        st = self._fs["views"][v]
        if st["entry"] is None:
            v.drop_gestures()
            # going full screen can clamp the scroll near the end of a document,
            # so say which page was wanted instead of reading it back
            v.show_page(st["page"])
            v.fit_page()
            st["entry"] = v.shown_page()
            v.setFocus()

    def _leave_full_screen(self):
        fs = self._fs
        if fs is None:
            return
        self._fs_settle.stop()
        self._hide_fs_toast()
        v = self.current_view()
        if v is not None:
            v._commit_text_editor()
            v.drop_gestures()
        # read each view's page BEFORE the window shrinks and moves the scroll
        plan = []
        for i in range(self.tabs.count()):
            view = self.tabs.widget(i)
            st = fs["views"].get(view)
            if st:
                plan.append((view, st, view.shown_page()))
        # _fs stays set until everything is shown again, so the panels' own
        # visibility handlers do not mistake this for the reader's choice
        for w, was in fs["bars"]:
            w.setVisible(was)
        self.tabbar_print_btn.setVisible(self._print_in_tabbar)
        for d, was in fs["panels"].items():
            d.setVisible(was)
        self.showNormal()
        if fs["maximized"]:
            # set the normal size first, or un-maximizing later gives back the
            # full screen size
            self.setGeometry(fs["normal"])
            self.showMaximized()
        else:
            self.setGeometry(fs["geom"])
        self._fs = None
        self._set_full_screen_tick(False)
        self._fs_pending = plan
        self._fs_restore.start()

    def _fs_run_restore(self):
        """Put each view's zoom back, once the window has its old size again."""
        self._fs_restore.stop()
        plan, self._fs_pending = self._fs_pending, []
        for view, st, page in plan:
            if self.tabs.indexOf(view) < 0:
                continue
            view.set_zoom(st["zoom"])
            if st["entry"] is None or page == st["entry"]:
                view.horizontalScrollBar().setValue(st["h"])
                view.verticalScrollBar().setValue(st["v"])
            else:
                view.show_page(page)    # the reader moved on: stay there

    def _show_fs_toast(self):
        """The status bar is hidden, so the way out is said on the page."""
        if self._fs_toast is None:
            self._fs_toast = QLabel("Press Esc or F11 to leave full screen", self)
            self._fs_toast.setAttribute(Qt.WA_TransparentForMouseEvents)
            self._fs_toast.setStyleSheet(
                "background: rgba(0, 0, 0, 200); color: white;"
                "border-radius: 8px; padding: 10px 18px; font-size: 14px;")
        self._fs_toast.adjustSize()
        self._place_fs_toast()
        self._fs_toast.show()
        self._fs_toast.raise_()
        self._fs_toast_timer.start()

    def _place_fs_toast(self):
        if self._fs_toast is not None:
            self._fs_toast.move((self.width() - self._fs_toast.width()) // 2, 32)

    def _hide_fs_toast(self):
        self._fs_toast_timer.stop()
        if self._fs_toast is not None:
            self._fs_toast.hide()

    def resizeEvent(self, ev):
        super().resizeEvent(ev)
        self._place_fs_toast()
        for timer in (self._fs_settle, self._fs_restore):
            if timer.isActive():
                timer.start()           # still resizing: wait a little longer

    def keyPressEvent(self, ev):
        # Esc arrives here only when the view had nothing of its own to cancel
        if ev.key() == Qt.Key_Escape and self._fs is not None:
            self._leave_full_screen()
            return
        super().keyPressEvent(ev)

    # ---- save ----
    def save_file(self):
        v = self.current_view()
        if v:
            self._save(v)

    def _save(self, view):
        doc = view.doc
        if not doc.doc:
            return
        if not doc.path:               # untitled (e.g. a converted file)
            if doc.recovered_from:
                self._save_recovered(view)
            else:
                self.save_file_as()
            return
        # Protect original: first save of edits goes to a copy, never the source
        if self._protect_original and doc.path == getattr(doc, "original_path", None):
            default = os.path.splitext(doc.original_path)[0] + "_edited.pdf"
            path, _ = QFileDialog.getSaveFileName(
                self, "Save edited copy (your original stays untouched)",
                default, "PDF files (*.pdf)")
            if not path:
                return
            if not path.lower().endswith(".pdf"):
                path += ".pdf"
            try:
                doc.save(path)         # sets doc.path to the copy
            except Exception as e:
                QMessageBox.critical(self, "Save failed", str(e))
                return
            view._src_path = os.path.abspath(path)
            self.tabs.setTabText(self.tabs.currentIndex(), os.path.basename(path))
            self.setWindowTitle(f"JustPages — {os.path.basename(path)}")
            self._add_recent(path)
            self.statusBar().showMessage("Saved an edited copy — original untouched", 4000)
            return
        try:
            doc.save()
            self.statusBar().showMessage("Saved", 3000)
        except Exception as e:
            QMessageBox.critical(self, "Save failed", str(e))

    def save_file_as(self, start_dir=""):
        v = self.current_view()
        if not v or not v.doc.doc:
            return
        default = v.doc.path or ""
        if not default and v.doc.source_path:
            default = os.path.splitext(v.doc.source_path)[0] + ".pdf"
        if not default and v.doc.recovered_title:
            # A recovered never-saved document: offer the name it had before
            # the crash rather than an empty box.
            default = os.path.splitext(v.doc.recovered_title)[0] + ".pdf"
        if start_dir:
            default = os.path.join(start_dir, os.path.basename(default))
        path, chosen = QFileDialog.getSaveFileName(
            self, "Save As", default, ";;".join(self._SAVE_AS_FILTERS))
        if not path:
            return
        # Another format picked in the "Save as type" list (or typed as the
        # extension): export a copy instead. The open document stays a PDF.
        ext = os.path.splitext(path)[1].lower()
        kind = self._SAVE_AS_KIND.get(ext)
        if kind is None:
            kind = self._SAVE_AS_KIND_BY_FILTER.get(chosen, "pdf")
            if kind != "pdf" or not ext:
                path += {"pdf": ".pdf", "docx": ".docx", "png": ".png",
                         "jpg": ".jpg", "txt": ".txt"}[kind]
            elif ext != ".pdf":
                path += ".pdf"
        if kind == "docx":
            self.export_word_cmd(path)
            return
        if kind in ("png", "jpg"):
            self.export_pictures_cmd(path, kind)
            return
        if kind == "txt":
            self.export_text_cmd(path)
            return
        try:
            v.doc.save(path)
            v.doc.converted = False
            self.tabs.setTabText(self.tabs.currentIndex(), os.path.basename(path))
            self.setWindowTitle(f"JustPages — {os.path.basename(path)}")
            self._add_recent(path)
            self.statusBar().showMessage("Saved", 3000)
        except Exception as e:
            QMessageBox.critical(self, "Save failed", str(e))

    # ---- print ----
    def print_document(self):
        doc = self.current_doc()
        if not doc or not doc.doc:
            return
        printer = QPrinter(QPrinter.HighResolution)
        v = self.current_view()
        name = (v.doc.path or v.doc.source_path or "JustPages") if v else "JustPages"
        printer.setDocName(os.path.basename(name) or "JustPages")
        n = doc.page_count
        printer.setFromTo(1, n)          # enables the page-range picker in the dialog
        dlg = QPrintDialog(printer, self)
        dlg.setWindowTitle("Print")
        if not dlg.exec():
            return
        if printer.printRange() == QPrinter.PageRange:
            first = max(1, printer.fromPage())
            last = printer.toPage() or n
            pages = range(first - 1, min(last, n))
        else:
            pages = range(0, n)
        self._paint_to_printer(printer, doc, pages)
        self.statusBar().showMessage("Sent to printer", 4000)

    def print_preview(self):
        """Show the pages as they will print. Windows' own print UI tells the
        reader this app does not support preview, because that needs the app to
        implement it - so JustPages implements it here, with Qt's preview
        dialog driving the same painting code as Print."""
        doc = self.current_doc()
        if not doc or not doc.doc:
            return
        printer = QPrinter(QPrinter.HighResolution)
        v = self.current_view()
        name = (v.doc.path or v.doc.source_path or "JustPages") if v else "JustPages"
        printer.setDocName(os.path.basename(name) or "JustPages")
        dlg = QPrintPreviewDialog(printer, self)
        dlg.setWindowTitle("Print preview")
        dlg.resize(900, 700)
        # paintRequested fires on open and again on every zoom, page-layout or
        # orientation change, so the painting must be repeatable - it is.
        dlg.paintRequested.connect(
            lambda pr, d=doc: self._paint_to_printer(pr, d, range(0, d.page_count),
                                                     announce=False))
        dlg.exec()

    def _paint_to_printer(self, printer, doc, pages, announce=True):
        """Render `pages` of `doc` onto `printer`. Shared by Print and Print
        preview - keep it free of dialogs that assume one or the other."""
        dpi = min(printer.resolution() or 300, 300)
        painter = QPainter()
        if not painter.begin(printer):
            if announce:
                QMessageBox.warning(self, "Print",
                                    "Couldn't start the print job. Is a printer available?")
            return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
            rect = painter.viewport()    # printable area, in device pixels
            first_page = True
            for idx in pages:
                if not first_page:
                    printer.newPage()
                first_page = False
                img = doc.render_page_qimage(idx, dpi)
                iw, ih = img.width(), img.height()
                if iw <= 0 or ih <= 0:
                    continue
                # fit to the printable area, preserving aspect; scale during the
                # blit (drawImage target/source rects) so we never build a huge
                # intermediate bitmap on a high-DPI printer
                scale = min(rect.width() / iw, rect.height() / ih)
                tw, th = iw * scale, ih * scale
                tx = rect.x() + (rect.width() - tw) / 2
                ty = rect.y() + (rect.height() - th) / 2
                painter.drawImage(QRectF(tx, ty, tw, th), img,
                                  QRectF(0, 0, iw, ih))
        except Exception as e:
            if announce:
                QMessageBox.critical(self, "Print failed", str(e))
        finally:
            painter.end()
            QApplication.restoreOverrideCursor()

    # ---- undo ----
    def _update_undo_action(self):
        doc = self.current_doc()
        self.undo_act.setEnabled(bool(doc and doc.can_undo()))
        self.redo_act.setEnabled(bool(doc and doc.can_redo()))

    def undo(self):
        v = self.current_view()
        if not v or not v.doc.can_undo():
            return
        i = v.current_page()
        v.doc.undo()
        v.relayout()
        self._load_thumbnails()
        self._load_forms()
        v.goto_page(min(i, v.doc.page_count - 1))
        self._update_undo_action()
        self.statusBar().showMessage("Undone", 2000)

    def redo(self):
        v = self.current_view()
        if not v or not v.doc.can_redo():
            return
        i = v.current_page()
        v.doc.redo()
        v.relayout()
        self._load_thumbnails()
        self._load_forms()
        v.goto_page(min(i, v.doc.page_count - 1))
        self._update_undo_action()
        self.statusBar().showMessage("Redone", 2000)

    # ---- page ops ----
    def rotate_current(self):
        v = self.current_view()
        if not v or not v.doc.doc:
            return
        i = v.current_page()
        v.doc.rotate_page(i)
        v.relayout()
        self._load_thumbnails()
        v.goto_page(i)
        self._update_undo_action()

    def delete_current(self):
        v = self.current_view()
        if not v or not v.doc.doc:
            return
        i = v.current_page()
        try:
            v.doc.delete_page(i)
        except ValueError as e:
            QMessageBox.warning(self, "Delete", str(e))
            return
        v.relayout()
        self._load_thumbnails()
        v.goto_page(min(i, v.doc.page_count - 1))
        self._update_undo_action()

    def move_current(self, delta):
        v = self.current_view()
        if not v or not v.doc.doc:
            return
        i = v.current_page()
        new_i = v.doc.move_page(i, delta)
        v.relayout()
        self._load_thumbnails()
        v.goto_page(new_i)
        self._update_undo_action()

    # ---- multi-file page ops (M2) ----
    def insert_pdf(self):
        v = self.current_view()
        if not v or not v.doc.doc:
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Insert PDF after current page", "", "PDF files (*.pdf)")
        if not path:
            return
        i = v.current_page()
        try:
            n = v.doc.insert_pdf_file(path, i + 1)
        except Exception as e:
            QMessageBox.critical(self, "Insert failed", str(e))
            return
        v.relayout()
        self._load_thumbnails()
        v.goto_page(i + 1)
        self._update_undo_action()
        self.statusBar().showMessage(f"Inserted {n} page(s)", 4000)

    def extract_pages(self):
        v = self.current_view()
        if not v or not v.doc.doc:
            return
        text, ok = QInputDialog.getText(
            self, "Extract Pages",
            f"Pages to extract (1–{v.doc.page_count}), e.g. 1-3,5:")
        if not ok or not text.strip():
            return
        indices = parse_page_range(text, v.doc.page_count)
        if not indices:
            QMessageBox.warning(self, "Extract",
                                "No valid pages in that range.")
            return
        default = ""
        if v.doc.path:
            base, _ = os.path.splitext(v.doc.path)
            default = base + "_extract.pdf"
        path, _ = QFileDialog.getSaveFileName(
            self, "Save Extracted Pages As", default, "PDF files (*.pdf)")
        if not path:
            return
        try:
            newdoc = v.doc.extract_to_doc(indices)
            newdoc.save(path)
            newdoc.close()
        except Exception as e:
            QMessageBox.critical(self, "Extract failed", str(e))
            return
        self.open_file(path)   # open the result in a new tab
        self.statusBar().showMessage(f"Extracted {len(indices)} page(s)", 4000)

    def split_pages(self):
        v = self.current_view()
        if not v or not v.doc.doc:
            return
        outdir = QFileDialog.getExistingDirectory(
            self, "Choose a folder for the single-page PDFs")
        if not outdir:
            return
        base = "page"
        if v.doc.path:
            base = os.path.splitext(os.path.basename(v.doc.path))[0]
        try:
            count = v.doc.split_to_dir(outdir, base)
        except Exception as e:
            QMessageBox.critical(self, "Split failed", str(e))
            return
        self.statusBar().showMessage(
            f"Wrote {count} single-page files to {outdir}", 5000)

    def set_tool(self, name):
        for i in range(self.tabs.count()):
            v = self.tabs.widget(i)
            if getattr(v, "_pending", None):
                v._clear_pending()

        self._tool_name = name
        self._apply_tool_to_current()
        self.statusBar().showMessage(TOOL_HINTS.get(name, ""), 3000)

    def _apply_tool_to_current(self):
        v = self.current_view()
        if not v:
            return
        v._commit_text_editor()
        v.tool = None if self._tool_name == "pan" else self._tool_name
        v.setDragMode(QGraphicsView.ScrollHandDrag if v.tool is None
                      else QGraphicsView.NoDrag)
        if v.tool in ("text", "addtext", "highlight", "underline", "strikeout"):
            v.viewport().setCursor(Qt.IBeamCursor)
        elif v.tool in ("select", "signature", "photo", "line", "arrow",
                        "date", "initials", "check", "cross", "crop", "link"):
            v.viewport().setCursor(Qt.ArrowCursor if v.tool == "select"
                                   else Qt.CrossCursor)
        else:
            v.viewport().unsetCursor()
        if v.tool != "select":
            v.clear_object_selection()
        v.refresh_link_boxes()
        v._link_hover = False
        if v.tool != "area":
            v._clear_area()

    def pick_color(self):
        col = QColorDialog.getColor(parent=self, title="Annotation color")
        if not col.isValid():
            return
        v = self.current_view()
        if v:
            v.annot_color = (col.redF(), col.greenF(), col.blueF())
            self.statusBar().showMessage(f"Annotation color: {col.name()}", 3000)

    def _focus_find(self):
        """Focus the Find box (show the toolbar first if it's hidden)."""
        self._leave_full_screen()       # the Find box needs the toolbar
        if hasattr(self, "toolbar") and not self.toolbar.isVisible():
            self.toolbar.show()
        self.search_box.setFocus()
        self.search_box.selectAll()

    # ---- search (per tab) ----
    def do_search(self):
        v = self.current_view()
        if not v or not v.doc.doc:
            return
        v.search_hits = v.doc.search(self.search_box.text())
        v.search_pos = -1
        self.statusBar().showMessage(f"{len(v.search_hits)} matches", 4000)
        self.search_next()

    def search_next(self):
        v = self.current_view()
        if not v or not v.search_hits:
            return
        v.search_pos = (v.search_pos + 1) % len(v.search_hits)
        self._goto_hit(v)

    def search_prev(self):
        v = self.current_view()
        if not v or not v.search_hits:
            return
        v.search_pos = (v.search_pos - 1) % len(v.search_hits)
        self._goto_hit(v)

    def _goto_hit(self, v):
        page_idx, _rect = v.search_hits[v.search_pos]
        v.goto_page(page_idx)
        self.statusBar().showMessage(
            f"Match {v.search_pos + 1}/{len(v.search_hits)} "
            f"on page {page_idx + 1}", 4000)

    def closeEvent(self, ev):
        open_docs = self.tabs.count()
        if self._confirm_close and open_docs:
            word = "document is" if open_docs == 1 else "documents are"
            if QMessageBox.question(
                    self, "Close JustPages?",
                    f"{open_docs} {word} still open. Close this window?",
                    QMessageBox.Close | QMessageBox.Cancel,
                    QMessageBox.Cancel) != QMessageBox.Close:
                ev.ignore()
                return
        for i in range(self.tabs.count()):
            v = self.tabs.widget(i)
            if v and v.doc.dirty:
                self.tabs.setCurrentIndex(i)
                r = QMessageBox.question(
                    self, "Unsaved changes",
                    f"Save changes to {self.tabs.tabText(i)} before closing?",
                    QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel)
                if r == QMessageBox.Save:
                    self._save(v)
                    if v.doc.dirty:      # cancelled or failed - see close_tab
                        ev.ignore()
                        return
                elif r == QMessageBox.Cancel:
                    ev.ignore()
                    return
        # remember last page / zoom for every open document
        for i in range(self.tabs.count()):
            self._remember_doc(self.tabs.widget(i))
        # Each document clears up after itself. NOTHING sweeps the folder: with
        # two windows open, closing one must leave the other's recovery copies
        # untouched, and a sweep from here would have destroyed them.
        for i in range(self.tabs.count()):
            try:
                self.tabs.widget(i).doc.drop_recovery()
            except Exception:
                pass
        try:
            _open_windows.remove(self)
        except ValueError:
            pass
        if not _open_windows:
            # the last window closing is the one worth remembering; a sibling
            # would record its +40 cascade offset instead
            self._save_window_geometry()
        ev.accept()


def resource_path(rel):
    """Path to a bundled resource (works both in dev and in a PyInstaller build)."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)


def app_icon():
    for name in ("icon.ico", "icon.png"):
        p = resource_path(name)
        if os.path.exists(p):
            return QIcon(p)
    return QIcon()


# ---------------------------------------------------------------------------
# Single instance
# ---------------------------------------------------------------------------
# Windows starts a NEW PROCESS every time a .pdf is opened from Explorer or
# dropped on the app. Without this, a file opened from outside JustPages could
# never land in a tab: the fresh process has no window to add a tab to, so
# File > "Open each file in a new window" was never even consulted - the
# separate window came from it being a separate program.
#
# One copy per Windows user owns a named pipe; every later launch hands its file
# paths over that pipe and exits. open_file then decides - honouring the
# preference - whether the file becomes a tab or a window. View > New Window and
# tab tear-off are unaffected; those are windows inside the one process.
#
# Until 2026-11-05 this also closed a licence-gate hole, back when the gate
# counted documents across windows. That gate is gone - reading is free in as
# many windows as the reader likes - so the handshake is now about behaviour,
# not licensing: it is what lets an Explorer open land in a TAB of the running
# copy for a licensed reader, rather than starting a second process.
#
# WHO IS THE MAIN COPY IS DECIDED BY A NAMED MUTEX, NOT BY listen().
# Kev tested this on Qt 6.11.1: on Windows a second QLocalServer.listen() on a
# name already in use returns TRUE. QLocalServer does not pass
# FILE_FLAG_FIRST_PIPE_INSTANCE, so CreateNamedPipe simply makes another
# instance of the same pipe and two servers end up sharing one name, with
# connections landing on whichever happens to be free. So listen() cannot
# arbitrate here and anything built on it being able to is broken: opening three
# PDFs at once with JustPages closed gave three processes, three windows and
# three separate licence counts. CreateMutexW is the arbiter instead - the
# kernel object exists exactly while a handle is open, so it also cannot go
# stale if a process is killed. Do not go back to listen().

IPC_CONNECT_MS      = 1500   # one attempt to reach the main copy
IPC_HANDOFF_SECONDS = 10.0   # keep retrying this long - it may still be loading
IPC_RETRY_SECONDS   = 0.2    # gap between attempts
IPC_MODAL_RETRY_MS  = 500    # re-check delay while a modal dialog is up
ERROR_ALREADY_EXISTS = 183
ASFW_ANY = 0xFFFFFFFF        # AllowSetForegroundWindow: any process may take it

_primary_mutex = None        # held open for the life of the main copy


def _ipc_server_name():
    """Pipe name unique to this Windows user - never shared between accounts.

    Called after QApplication.setApplicationName, because AppDataLocation only
    ends in the application name once that is set.
    """
    seed = (QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)
            or os.path.expanduser("~"))
    digest = hashlib.sha256(seed.lower().encode("utf-8")).hexdigest()
    return "JustPages-" + digest[:12]


def _claim_primary(name):
    """Try to become the main copy.

    True  - this process owns the name and should listen.
    False - another live process owns it.
    None  - no mutex available (not Windows); the caller falls back to listen(),
            which DOES arbitrate correctly on a Unix domain socket.
    """
    global _primary_mutex
    if sys.platform != "win32":
        return None
    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateMutexW.argtypes = (ctypes.c_void_p, ctypes.c_int,
                                          ctypes.c_wchar_p)
        kernel32.CreateMutexW.restype = ctypes.c_void_p
        # "Local\" keeps it inside this login session, which is what we want.
        handle = kernel32.CreateMutexW(None, 0, "Local\\" + name)
        err = ctypes.get_last_error()
    except Exception:
        return None
    if not handle:
        return None
    if err == ERROR_ALREADY_EXISTS:
        try:
            kernel32.CloseHandle(ctypes.c_void_p(handle))
        except Exception:
            pass
        return False
    _primary_mutex = handle
    return True


def _allow_foreground_handoff():
    """Let the main copy take the foreground on our behalf.

    Windows refuses a background process the foreground, so raise_() and
    activateWindow() in the main copy would only flash its taskbar button. This
    process was started by the user's own click, so it still holds the right to
    give focus away - AllowSetForegroundWindow passes it on. Must be called in
    the NEW launch, before the handoff.
    """
    if sys.platform != "win32":
        return
    try:
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        user32.AllowSetForegroundWindow.argtypes = (ctypes.c_uint,)
        user32.AllowSetForegroundWindow(ASFW_ANY)
    except Exception:
        pass


def _paths_from_argv(argv):
    """Every existing file named on the command line, in order."""
    out = []
    for a in argv[1:]:
        if a.startswith("-"):
            continue
        if os.path.isfile(a):
            out.append(os.path.abspath(a))
    return out


def _hand_off_to_running_instance(name, paths):
    """One attempt. True if a running JustPages took our paths."""
    sock = QLocalSocket()
    sock.connectToServer(name)
    if not sock.waitForConnected(IPC_CONNECT_MS):
        return False
    try:
        sock.write((json.dumps(paths) + "\n").encode("utf-8"))
        sock.flush()
        sock.waitForBytesWritten(IPC_CONNECT_MS)
        sock.disconnectFromServer()
        sock.waitForDisconnected(IPC_CONNECT_MS)
    except Exception:
        return False
    return True


def _be_primary_or_hand_off(name, paths):
    """True if this process should run as the main copy; False if it handed its
    paths over and should exit."""
    claimed = _claim_primary(name)
    if claimed is None or claimed:
        return True
    # Someone else owns the name. It may still be importing PySide6 and not be
    # listening yet, so keep trying rather than giving up after one go - and
    # keep re-claiming, in case it dies while we wait.
    _allow_foreground_handoff()
    deadline = time.time() + IPC_HANDOFF_SECONDS
    while True:
        if _hand_off_to_running_instance(name, paths):
            return False
        if _claim_primary(name):
            return True          # it went away; take over
        if time.time() >= deadline:
            return True          # never answered - open our own window rather
                                 # than leave the user's double-click doing
                                 # nothing. Logged nowhere; it should not happen.
        time.sleep(IPC_RETRY_SECONDS)


def _receiving_window():
    """The window an externally opened file should go to."""
    win = QApplication.activeWindow()
    if isinstance(win, MainWindow):
        return win
    for win in reversed(_open_windows):
        if isinstance(win, MainWindow):
            return win
    return None


_pending_paths = []
_pending_poll = False


def _deliver_paths(paths):
    """Queue paths that arrived over the pipe, and open what can be opened now."""
    _pending_paths.extend(paths)
    _flush_pending_paths()


def _flush_pending_paths():
    """Open queued paths unless a modal dialog is up, in which case wait it out.

    Nothing is dropped: re-entering open_file underneath a password prompt, the
    licence dialog or an unsaved-changes question is not safe, so the paths stay
    queued until the dialog is dismissed, however long that takes.
    """
    global _pending_poll
    if not _pending_paths:
        return
    win = _receiving_window()
    if win is None or QApplication.activeModalWidget() is not None:
        if not _pending_poll:
            _pending_poll = True
            QTimer.singleShot(IPC_MODAL_RETRY_MS, _poll_pending_paths)
        return
    paths = list(_pending_paths)
    del _pending_paths[:]
    win._leave_full_screen()    # first, so nothing is left hidden
    if win.isMinimized():
        win.showNormal()
    win.raise_()
    win.activateWindow()
    for path in paths:
        win.open_file(path)


def _poll_pending_paths():
    global _pending_poll
    _pending_poll = False
    _flush_pending_paths()


class _SingleInstance(QObject):
    """Holds the named pipe for the main copy and delivers what arrives."""

    def __init__(self, name, parent=None):
        super().__init__(parent)
        self._buffers = {}
        self._server = QLocalServer(self)
        self._server.newConnection.connect(self._on_connection)
        try:
            # Limit the pipe to this Windows account. The hashed name only makes
            # collisions unlikely; this is what makes it private.
            self._server.setSocketOptions(QLocalServer.UserAccessOption)
        except Exception:
            pass
        ok = self._server.listen(name)
        if not ok:
            # Only reachable where listen() actually arbitrates (not Windows,
            # where it always succeeds - see the note at the top of this
            # section). A leftover socket file is the likely cause there.
            QLocalServer.removeServer(name)
            ok = self._server.listen(name)
        self._listening = bool(ok)

    def is_listening(self):
        return self._listening

    def _on_connection(self):
        sock = self._server.nextPendingConnection()
        if sock is None:
            return
        self._buffers[sock] = b""
        sock.readyRead.connect(lambda s=sock: self._on_ready(s))
        sock.disconnected.connect(lambda s=sock: self._on_closed(s))
        self._on_ready(sock)     # data may already be waiting

    def _on_ready(self, sock):
        buf = self._buffers.get(sock, b"") + sock.readAll().data()
        while b"\n" in buf:
            line, _, buf = buf.partition(b"\n")
            self._handle(line)
        self._buffers[sock] = buf

    def _on_closed(self, sock):
        self._buffers.pop(sock, None)
        sock.deleteLater()

    def _handle(self, line):
        try:
            paths = json.loads(line.decode("utf-8"))
        except Exception:
            return
        if not isinstance(paths, list):
            return
        _deliver_paths([p for p in paths if isinstance(p, str)])


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("JustPages")
    app.setApplicationDisplayName("JustPages")
    app.setWindowIcon(app_icon())

    # One JustPages per user. A second launch - a PDF from Explorer, the Start
    # menu, the taskbar - hands its files over and exits.
    ipc_name = _ipc_server_name()
    paths = _paths_from_argv(sys.argv)
    if not _be_primary_or_hand_off(ipc_name, paths):
        return 0
    server = _SingleInstance(ipc_name, app)
    if not server.is_listening():
        # Nothing to listen on, so we cannot be handed anything; carry on as an
        # ordinary window rather than refusing to start.
        pass

    win = MainWindow()
    win.setWindowIcon(app_icon())
    if win.restore_saved_geometry():
        win.showMaximized()
    else:
        win.show()
        _fit_on_screen(win)
    for path in paths:
        win.open_file(path)
    # After the window is painted, not before: the chooser is a message
    # about work that already survived, not a gate in front of the app.
    QTimer.singleShot(0, win.offer_recoveries)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
