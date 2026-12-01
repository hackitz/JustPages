# Register JustPages as a handler for .pdf so you can double-click to open.
# Runs per-user (no admin needed). Re-run after building the .exe to point at it.
$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path

# Prefer the built exe; fall back to pythonw + main.py so it works before packaging.
$exe = Join-Path $here "dist\JustPages.exe"
if (Test-Path $exe) {
    $command = "`"$exe`" `"%1`""
    $iconSrc = "$exe,0"
} else {
    $pyw = "$env:LOCALAPPDATA\Programs\Python\Python312\pythonw.exe"
    if (-not (Test-Path $pyw)) { $pyw = "pythonw.exe" }
    $main = Join-Path $here "main.py"
    $command = "`"$pyw`" `"$main`" `"%1`""
    $ico = Join-Path $here "icon.ico"
    if (Test-Path $ico) { $iconSrc = "$ico,0" } else { $iconSrc = "" }
}

$progId = "JustPages.Document"
$classes = "HKCU:\Software\Classes"

New-Item -Path "$classes\$progId\shell\open\command" -Force | Out-Null
Set-ItemProperty -Path "$classes\$progId" -Name "(default)" -Value "PDF Document"
Set-ItemProperty -Path "$classes\$progId" -Name "FriendlyTypeName" -Value "JustPages PDF Document"
Set-ItemProperty -Path "$classes\$progId\shell\open\command" -Name "(default)" -Value $command
if ($iconSrc) {
    New-Item -Path "$classes\$progId\DefaultIcon" -Force | Out-Null
    Set-ItemProperty -Path "$classes\$progId\DefaultIcon" -Name "(default)" -Value $iconSrc
}

# Make JustPages appear in the "Open with" list for PDFs.
New-Item -Path "$classes\.pdf\OpenWithProgids" -Force | Out-Null
New-ItemProperty -Path "$classes\.pdf\OpenWithProgids" -Name $progId -Value "" -PropertyType String -Force | Out-Null

Write-Host ""
Write-Host "Registered JustPages for PDFs." -ForegroundColor Green
Write-Host "Command: $command"
Write-Host ""
Write-Host "To make it the DEFAULT PDF app (Windows blocks doing this silently):"
Write-Host "  Right-click any .pdf > Open with > Choose another app > JustPages > Always"
Write-Host ""
