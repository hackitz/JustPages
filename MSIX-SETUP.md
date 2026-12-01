# JustPages → Microsoft Store (MSIX)

You've shipped JustMail for Windows already (Store product `9N6C54QW40LH`), so the
account, publisher identity, and process are the same.

## ✅ Already done (in Partner Center, this session)
- Reserved the name **JustPages** — Store product ID **9NBQ39WBW1TQ**.
- Identity is already written into `AppxManifest.xml`:
  - Package/Identity Name: `HackitzLabs.JustPages`
  - Publisher: `CN=50DC1B50-6D40-4808-9085-B7D77351BBF8`
  - PublisherDisplayName: `HackitzLabs`
  - Package Family Name: `HackitzLabs.JustPages_32ap6wdydkwra`

So you can skip straight to **Step 3 (build)**. Steps 1–2 below are kept for
reference / next time. Reminder: you must submit to the Store within **3 months**
of the reservation or the name is released.

## Files in this repo for packaging
- `AppxManifest.xml` — the package manifest (FullTrust + `.pdf` association wired up).
- `Assets/` — all tile/logo/splash images (generated from `icon.png`).
- `build-msix.bat` — builds the app one-folder and packs `dist\JustPages.msix`.

## Step 1 — Reserve the app name (one time)
Partner Center → **Apps and games → New product → MSIX or PWA app** → reserve the
name **JustPages** (or "JustPages for Windows" to match your JustMail listing).

## Step 2 — Copy your identity values
Open the new product → **Product management → Product identity**. Copy these three:

| Partner Center field   | Paste into AppxManifest.xml    | Notes |
|------------------------|--------------------------------|-------|
| Package/Identity **Name** | `Identity Name="…"`         | **Unique to JustPages** |
| **Publisher** (`CN=…`) | `Identity Publisher="…"`       | Same string as JustMail |
| **Publisher display name** | `<PublisherDisplayName>`   | Same as JustMail (e.g. HackitzLabs) |

Replace the three `<<PLACEHOLDER>>` markers in `AppxManifest.xml`. Leave
`Version="0.9.0.0"` (must be 4 parts ending in `0`; bump the 3rd field each
submission).

## Step 3 — Build the package
Run **`build-msix.bat`** on Windows. It:
1. builds the app with PyInstaller in **one-folder** mode (required for MSIX —
   one-file misbehaves inside MSIX's read-only install),
2. stages `AppxManifest.xml` + `Assets/` into the layout,
3. finds `makeappx.exe` in the Windows 10/11 SDK and packs `dist\JustPages.msix`.

If it can't find `makeappx`, install the **Windows SDK** or run the script from a
**Developer Command Prompt for VS**. (Same toolchain you'd have used for JustMail;
if you built JustMail with **Advanced Installer** instead, you can do the same here —
point it at `dist\JustPages\`, set the identity from Step 2, and use `Assets/`.)

## Step 4 — Upload
In Partner Center, create a submission for JustPages → **Packages** → upload
`dist\JustPages.msix`. **The Store signs it for you — no certificate needed.** Fill
the listing (you can mirror the JustMail one), set age rating/privacy, and submit
for certification.

### Optional — test locally before uploading
Self-sign and sideload:
```
signtool sign /fd SHA256 /a /f MyTest.pfx /p PASSWORD dist\JustPages.msix
```
The signing certificate's subject must equal the `Identity Publisher` in the
manifest. Install that cert into **Trusted People**, then double-click the `.msix`.
(Store submission doesn't need this — it's only for trying the package yourself.)

## Notes specific to JustPages
- **FullTrust:** declared (`runFullTrust` + `Windows.FullTrustApplication`) — needed
  for a PySide6/Win32 exe inside MSIX.
- **PDF association:** the manifest registers JustPages as a `.pdf` handler (the
  Store-proper version of `associate.bat`). Users still pick it as default via
  Windows' "Open with" the first time.
- **Settings:** JustPages writes to `%AppData%` via Qt standard paths, which is
  MSIX-safe (packaged apps can't write to their install folder).
- **Icon:** `icon.ico` is used for the exe; the `Assets/` PNGs are the Store tiles.
