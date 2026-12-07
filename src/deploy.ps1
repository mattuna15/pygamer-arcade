# Copies the Pixel Arcade to the PyGamer's CIRCUITPY drive.
# It NEVER formats or erases anything. Existing files are backed up first,
# and only the files listed below are overwritten.
#   .\deploy.ps1 -Drive D:             # copy games
#   .\deploy.ps1 -Drive D: -WithSaving # also install boot.py for score saving
param(
  [Parameter(Mandatory=$true)][string]$Drive,
  [switch]$WithSaving
)
$ErrorActionPreference = "Stop"
$src = Join-Path $PSScriptRoot "board"
if (-not (Test-Path (Join-Path $Drive "boot_out.txt"))) {
  throw "$Drive does not look like a CIRCUITPY drive (no boot_out.txt). Stopping."
}
$stamp = Get-Date -Format "yyyy-MM-dd_HHmmss"
$bak = Join-Path $PSScriptRoot "drive_backup_$stamp"
New-Item -ItemType Directory -Path $bak | Out-Null
foreach ($f in "code.py","boot.py","arcade_save.json") {
  $p = Join-Path $Drive $f
  if (Test-Path $p) { Copy-Item $p $bak }
}
foreach ($d in "arcade","games","voice") {
  $p = Join-Path $Drive $d
  if (Test-Path $p) { Copy-Item $p $bak -Recurse }
}
Write-Host "Backed up to $bak"
Copy-Item (Join-Path $src "code.py") $Drive -Force
Copy-Item (Join-Path $src "arcade") $Drive -Recurse -Force
Copy-Item (Join-Path $src "games") $Drive -Recurse -Force
Copy-Item (Join-Path $src "voice") $Drive -Recurse -Force
if ($WithSaving) { Copy-Item (Join-Path $src "boot_optional.py") (Join-Path $Drive "boot.py") -Force }
Write-Host "Done. The board restarts by itself."
