<#
  build-msix.ps1 - Build JustPages.msix for the Microsoft Store (PowerShell).

  Run from the pdf project folder:
      powershell -ExecutionPolicy Bypass -File .\build-msix.ps1

  By default it AUTO-INCREMENTS the version (third field: 0.9.5.0 -> 0.9.6.0),
  writes it back into AppxManifest.xml (and keeps APP_VERSION in main.py in sync),
  then builds  dist\JustPages_<version>.msix.

  Options:
      -Version 1.0.0.0   set an explicit version (must be 4 parts, ending in 0)
      -NoBump            rebuild the CURRENT version unchanged
#>
param(
  [string]$Version,
  [switch]$NoBump
)
$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

# --- Python (fall back to PATH) ---
$PY = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
if (-not (Test-Path $PY)) { $PY = "python" }

# --- work out the new version ---
$manifestPath = Join-Path $PSScriptRoot "AppxManifest.xml"
[xml]$xml = Get-Content -Raw $manifestPath
$cur = $xml.Package.Identity.Version
if ($Version)      { $new = $Version }
elseif ($NoBump)   { $new = $cur }
else {
    $p = $cur.Split('.')
    $p[2] = [string]([int]$p[2] + 1)   # bump 3rd field
    $p[3] = '0'                        # Store requires 4th field = 0
    $new = ($p -join '.')
}

# validate: four parts, last is 0
$parts = $new.Split('.')
if ($parts.Count -ne 4 -or $parts[3] -ne '0') {
    throw "Version '$new' must be four parts and end in 0 (e.g. 0.9.6.0)."
}

if ($new -ne $cur) {
    $xml.Package.Identity.Version = $new
    $xml.Save($manifestPath)
    # keep APP_VERSION = "x.y.z" in main.py (Help > About) in sync, no BOM / line-ending changes
    $short   = ($parts[0..2] -join '.')
    $mainPath = Join-Path $PSScriptRoot "main.py"
    $txt = [IO.File]::ReadAllText($mainPath)
    $txt = [regex]::Replace($txt, 'APP_VERSION = "[0-9.]+"', "APP_VERSION = `"$short`"")
    [IO.File]::WriteAllText($mainPath, $txt, (New-Object System.Text.UTF8Encoding($false)))
}
Write-Host "Building JustPages version $new  (was $cur)" -ForegroundColor Cyan

# --- 1. build the app (one-folder, required for MSIX) ---
& $PY -m pip install --upgrade pyinstaller | Out-Null
& $PY -m PyInstaller --noconfirm --windowed --onedir --name JustPages --icon icon.ico main.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed." }

# python-docx (pulled in by pdf2docx for Word export) ships the unpacked source of its
# template, including a file named [Content_Types].xml. makeappx refuses that name anywhere
# in a package. The app only uses templates\default.docx, so drop the unpacked folder.
$docxSrc = "dist\JustPages\_internal\docx\templates\default-docx-template"
if (Test-Path -LiteralPath $docxSrc) { Remove-Item -LiteralPath $docxSrc -Recurse -Force }

# --- 2. stage manifest + assets into the package layout ---
Copy-Item AppxManifest.xml "dist\JustPages\AppxManifest.xml" -Force
if (Test-Path "dist\JustPages\Assets") { Remove-Item "dist\JustPages\Assets" -Recurse -Force }
Copy-Item Assets "dist\JustPages\Assets" -Recurse -Force

# --- 3. locate makeappx.exe (Windows SDK) ---
$makeappx = (Get-Command makeappx.exe -ErrorAction SilentlyContinue).Source
if (-not $makeappx) {
    $roots = @("${env:ProgramFiles(x86)}\Windows Kits", "${env:ProgramFiles}\Windows Kits")
    $makeappx = Get-ChildItem -Path $roots -Recurse -Filter makeappx.exe -ErrorAction SilentlyContinue |
                Sort-Object FullName -Descending | Select-Object -First 1 -ExpandProperty FullName
}
if (-not $makeappx) {
    throw "makeappx.exe not found. Install the Windows SDK, then re-run:`n  winget install --id Microsoft.WindowsSDK.10.0.26100"
}
Write-Host "Using makeappx: $makeappx"

# --- 4. pack ---
$out = "dist\JustPages_${new}.msix"
& $makeappx pack /o /d "dist\JustPages" /p $out
if ($LASTEXITCODE -ne 0) { throw "makeappx pack failed." }

Write-Host ""
Write-Host "Done:  $out" -ForegroundColor Green
Write-Host "Upload it in Partner Center - the Store signs it for you (no certificate needed)."
