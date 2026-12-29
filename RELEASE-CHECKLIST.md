# JustPages for Windows — release checklist

Cheapest check first. Every step here exists because skipping it cost a release:
1.0.10.0 was built and thrown away, 1.0.11.0 went to certification with features
nobody had clicked, 1.0.12.0's pack lost a race with its own build, and the
listing has twice described behaviour the package no longer had.

Tick these in order. Stop at the first failure — later steps are wasted otherwise.

---

## 1. Run from source

```powershell
cd "D:\Nextcloud\0-Apps i'm working on\Windows apps\pdf"; python main.py
```

Click the things that changed this release. Not "it starts" — the actual
feature, the way a customer would reach it.

## 2. Run the logic tests

```powershell
cd "D:\Nextcloud\0-Apps i'm working on\Windows apps\pdf"; python test_logic.py
```

Must print `all passed`. It exits 1 on failure. If this release fixed a bug that
lived in a plain function, add a case for it first.

## 3. Pin the folder, pause Nextcloud sync, then build

A build writes ~1,300 files into `dist\` in seconds. The sync client chasing that
is what made makeappx see a half-written folder on 2026-11-30 (332 files, no
Assets) and fail with manifest validation errors.

On the desktop, Nextcloud runs in **Virtual Files (files-on-demand)** mode, where a
file can be a placeholder that only downloads when something opens it. PyInstaller
and makeappx walk thousands of files fast, and an unhydrated placeholder looks like
a missing or truncated file — the same symptom as above, and the likelier cause of
it. Before building, in Explorer right-click the project folder and choose
**"Always keep on this device"** (`0-Apps i'm working on`, or just `Windows apps\pdf`).
With the tree pinned, pausing sync is belt-and-braces rather than load-bearing.

```powershell
cd "D:\Nextcloud\0-Apps i'm working on\Windows apps\pdf"; powershell -ExecutionPolicy Bypass -File .\build-msix.ps1
```

The script auto-bumps the third version field and keeps `AppxManifest.xml` and
`APP_VERSION` in `main.py` in step. Do not hand-edit either.

**Never use `-NoBump` for anything that might reach the Store.** Partner Center
rejects a package whose full name matches one it has seen before with different
contents, and it remembers versions from submissions that were never published. On
2026-12-01 a `-NoBump` rebuild of 1.0.13.0 was refused on exactly that and had to be
rebuilt as 1.0.14.0. `-NoBump` is a local-testing flag only.

**Git runs on the LAPTOP only — never the desktop.** Commits, pushes and tags all happen
there, whichever machine did the work or the build. The version bump edits `main.py`, so
when you build on the desktop that change reaches the laptop by Nextcloud sync and is
committed from there. Step 7's push and tag are laptop commands too.

## 4. Run the BUILT app, not the source

```powershell
cd "D:\Nextcloud\0-Apps i'm working on\Windows apps\pdf"; .\dist\JustPages\JustPages.exe
```

PyInstaller can miss a dependency that works fine from source — that is exactly
how Word export could have shipped broken in 1.0.9.0. Click the new features
again here.

## 5. Make the listing match the package

Before uploading anything, read the listing and ask: does this describe what the
package actually does? Check each one that the release touched:

- **What's new** — rewrite it. It carries over from the previous submission, so
  leaving it describes the last release's changes again.
- **Description** and **Product features**
- **Short title** and **short description**
- **Additional licence terms** — if the licence model changed, this is the field
  that matters most. It is what a reviewer and a refund dispute read.
- **Certification notes** (Supplemental info ▸ Additional Testing Information) —
  a tester who is not told to try the new feature will not try it. **Read the whole field,
  not just the end.** It is product-level, not per-submission: it carries over silently and
  nothing in the submission flow shows it to you. On 2026-12-07 it was found still describing
  the licence model that died on 2026-11-05, and still introducing exporting as "new in this
  version" — that was 1.0.9.0. It is what a reviewer reads, and what a refund dispute is
  argued from.
  **The field caps at 6000 characters and is currently at 5995.** Anything added has to
  displace something old, so condense a previous release's test steps rather than appending.
  Partner Center truncates silently at the cap: on 2026-12-28 an edit cut off the NETWORK USE
  section and the end of the privacy-policy URL, and nothing on the page said so. Check the
  length and read the tail back after saving.
  Setting the field by script does not stick, either - the page saved its own unchanged state
  and reported success. Put the text in through the field itself and reload to confirm.
- The canonical copy in
  `folder-for-branding\HackitzLabs-HQ\01-Products\JustPages for Windows\Store Listing\`
  — update it in the same pass or the two drift.

**Re-read every field after saving.** Partner Center has silently discarded a
save twice: the keywords chips (2026-09-20) and What's new (2026-10-07, four
attempts). Saving is not the same as saved.

## 6. Check Properties ▸ Product declarations

**"This product allows users to make purchases, but does not use the Microsoft
Store commerce system" must stay ticked** on every submission. It is Store policy
10.8.1 and an unticked box failed certification on 2026-09-19.

**"Windows can include this product's data in automatic backups to OneDrive" must be
UNTICKED on the next submission, and stay unticked.** Recovery copies are unencrypted
documents and must not end up in a cloud backup. It was still ticked for 1.0.21.0.

## 7. Publish the source for this version (AGPL — not optional)

JustPages is licensed under the GNU AGPL v3, because PyMuPDF is. Anyone who receives the
app is entitled to the source that built it, so the repo must carry a tag matching the
version in the package before that version reaches customers.

```powershell
cd "D:\Nextcloud\0-Apps i'm working on\Windows apps\pdf"; git push origin main; git tag -a v<VERSION> -m "JustPages <VERSION>"; git push origin v<VERSION>
```

Use the full four-part version, as in `v1.0.14.0`, matching `AppxManifest.xml`.

Check before tagging: `SOURCE_URL` in `main.py` still points at
https://github.com/hackitz/JustPages, the licence notice is still in the module docstring,
and Help > About still shows the licence and the source link. A release that quietly drops
those puts the app back out of compliance.

Skipping this step is not a cosmetic miss. Shipping a build whose source is not published
is exactly the position the AGPL decision of 2026-12-03 was taken to get out of.

## 8. Upload, then submit

**One person in Partner Center at a time.** On 2026-12-05 the assistant and Kev both had
submission 21 open and were saving pages; afterwards "Submit for certification" stayed
greyed out through reloads, re-saves and a fresh sign-in, with every section reporting
Unchanged / Complete / Updated / Validated and no field-level error anywhere. Nothing in
the page said why. Do not edit a submission from two browsers or two sessions at once -
hand the whole submission to one of them.

**When Submit is greyed with no error, in this order:**

1. Close every Partner Center tab, wait a minute, reopen the product, hard-reload (Ctrl+F5).
2. Sign out of Partner Center and back in - the saves keep rebuilding stale client state.
3. Check the dashboard HOME for an account-level banner. An unaccepted Developer Agreement
   or Store Terms update disables submission on every product and shows exactly this way:
   dead button, no explanation on the submission itself.
4. **Remove the package from the submission, then upload it again.** This is what actually
   unstuck it on 2026-12-05, after a machine restart, re-saves and a fresh sign-in had all
   failed. The button went blue immediately. Try this BEFORE anything destructive.
5. Last resort: delete the submission and start a fresh update. This DISCARDS the listing
   edits, so have `Store Listing\Microsoft Store Listing.md` open to re-apply them.

**Never paste copy you have not read as a field value.** Product feature 15 shipped in
1.0.14.0 reading `(new, add it) -> Print preview - check the pages before you print them` -
instruction text that travelled with the copy and went in verbatim. It was public for days.
Whoever hands over listing text gives the field's exact final value and nothing else; and
whoever enters it reads the field back after saving.



Upload the `.msix` in Packages and confirm the version shown is the one you just
built — not the previous package carried over. If the app was renamed, the
**Product name** dropdown only appears once a package carrying the new name is
uploaded; pick the name there.

## 9. Log it

Add a dated entry to `HANDOFF.md` (newest first, append only): what shipped, what
is verified, what is not. Then rewrite the JustPages row and add a log line in
`folder-for-branding\HackitzLabs-HQ\00-HQ\PRODUCT-STATUS-BOARD.md`.

---

**Verified means someone watched it happen.** Anything else is UNVERIFIED, and
says so in the log.
