"""
dev-trial.py - developer tool for testing the JustPages licence gate.

NOT SHIPPED. JustPages.spec analyses main.py only and nothing imports this file,
so PyInstaller never sees it. Safe to keep in the project folder.

    python dev-trial.py show      where the record lives and what it currently says
    python dev-trial.py expire    backdate first run so the trial is over
    python dev-trial.py reset     clear the record and the registry mirror
    python dev-trial.py tamper    corrupt the signature, to test that it is rejected

WHY THIS EXISTS, AND THE TRAP IT AVOIDS
The app finds its data folder by asking Qt for AppDataLocation and then joining
"JustPages" onto it. On Windows, Qt's AppDataLocation ALREADY ends in the
application name, so the real folder is one level deeper than "%AppData%\\JustPages"
- which is what a hand-written test command would guess. Backdating the wrong file
looks like it worked and changes nothing: the app still reports a full 30-day trial.

So this script derives the folder exactly the way the app does, by creating a
QApplication and setting the SAME application name main() sets. Never hardcode
the path here. Run `show` first and trust what it prints.
"""

import json
import os
import sys
import time
import hmac
import hashlib

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QStandardPaths, QSettings

# Must match main.py.
RECORD_KEY = b"JustPages-local-record-v1"
TRIAL_DAYS = 30

# Same order as main(): the name must be set before AppDataLocation is read.
_app = QApplication([])
_app.setApplicationName("JustPages")
_app.setApplicationDisplayName("JustPages")

BASE = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)
DIR = os.path.join(BASE or os.path.expanduser("~"), "JustPages")
PATH = os.path.join(DIR, "license.json")


def sign(rec):
    body = json.dumps({k: v for k, v in rec.items() if k != "sig"},
                      separators=(",", ":"), sort_keys=True)
    return hmac.new(RECORD_KEY, body.encode("utf-8"), hashlib.sha256).hexdigest()


def load_raw():
    try:
        with open(PATH, encoding="utf-8") as f:
            rec = json.load(f)
        return rec if isinstance(rec, dict) else {}
    except Exception:
        return {}


def save(rec):
    os.makedirs(DIR, exist_ok=True)
    rec = dict(rec)
    rec.pop("sig", None)
    rec["sig"] = sign(rec)
    with open(PATH, "w", encoding="utf-8") as f:
        json.dump(rec, f)
    return rec


def registry():
    return QSettings("HackitzLabs", "JustPages")


def _masked(rec):
    """The record with the licence key hidden.

    `show` is the command you run while someone is watching, or whose output
    you paste to ask for help. A licence key is a secret and has no business
    scrolling past in either case - last four characters is enough to tell two
    keys apart, which is all this view is for.
    """
    out = dict(rec)
    k = str(out.get("key") or "")
    if k:
        out["key"] = ("*" * max(0, len(k) - 4)) + k[-4:]
    return out


def show():
    print("Qt AppDataLocation : %s" % BASE)
    print("app's data folder  : %s" % DIR)
    print("licence record     : %s" % PATH)
    print("  record exists    : %s" % os.path.exists(PATH))
    print("  settings.json    : %s   <- proves this is the folder the app uses"
          % os.path.exists(os.path.join(DIR, "settings.json")))
    rec = load_raw()
    if rec:
        valid = hmac.compare_digest(str(rec.get("sig", "")), sign(rec))
        print("  signature valid  : %s" % valid)
        if not valid:
            print("                     (the app will ignore this record entirely)")
        fr = rec.get("first_run")
        if fr:
            days = (int(time.time()) - int(fr)) // 86400
            left = TRIAL_DAYS - days
            print("  first run        : %d days ago -> trial %s"
                  % (days, "OVER" if left <= 0 else "%d of %d days left" % (left, TRIAL_DAYS)))
        if rec.get("valid") and rec.get("activated"):
            used = (int(time.time()) - int(rec["activated"])) // 86400
            print("  activated        : %d days ago (%s)"
                  % (used, rec.get("email") or "no email recorded"))
        print("  raw              : %s" % _masked(rec))
    else:
        print("  (no readable record - the app will treat this as a fresh trial)")
    print("registry firstRun  : %s" % registry().value("firstRun", "(absent)"))


def expire():
    rec = load_raw()
    if not hmac.compare_digest(str(rec.get("sig", "")), sign(rec)):
        rec = {}
    rec.pop("valid", None)
    rec.pop("activated", None)
    rec.pop("email", None)
    rec.pop("key", None)
    rec["first_run"] = int(time.time()) - (TRIAL_DAYS + 10) * 86400
    save(rec)
    # The app takes the EARLIER of the registry mirror and the record, so a stale
    # registry value cannot un-expire this - but clear it anyway so the test is
    # about one thing only.
    r = registry()
    r.remove("firstRun")
    r.sync()
    print("Trial backdated %d days and the registry mirror cleared." % (TRIAL_DAYS + 10))
    print("Start JustPages: Help > Licence Status should say 'Trial ended'.")


def reset():
    try:
        os.remove(PATH)
        print("Removed %s" % PATH)
    except FileNotFoundError:
        print("No record to remove at %s" % PATH)
    r = registry()
    r.remove("firstRun")
    r.sync()
    print("Registry mirror cleared. Next launch starts a fresh 30-day trial.")


def tamper():
    rec = load_raw()
    if not rec:
        print("No record to tamper with. Run 'expire' or start the app first.")
        return
    rec["first_run"] = int(time.time())          # try to buy back a full trial
    rec["sig"] = "0" * 64                         # with a signature that cannot match
    os.makedirs(DIR, exist_ok=True)
    with open(PATH, "w", encoding="utf-8") as f:
        json.dump(rec, f)
    print("Record rewritten with a bogus signature.")
    print("The app must IGNORE it and fall back to a fresh trial, not honour it.")


COMMANDS = {"show": show, "expire": expire, "reset": reset, "tamper": tamper}

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "show"
    fn = COMMANDS.get(cmd)
    if not fn:
        print(__doc__)
        sys.exit(2)
    fn()
