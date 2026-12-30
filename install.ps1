# AKITA 0.1-alpha.1 - Windows installer (current user, no administrator rights).
# Usage:  powershell -ExecutionPolicy Bypass -File .\install.ps1   [-Uninstall] [-SkipTests]
param([switch]$Uninstall, [switch]$SkipTests)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
function Step($t) { Write-Host "`n== $t" -ForegroundColor Yellow }

$py = (Get-Command python -ErrorAction SilentlyContinue).Source
if (-not $py) { throw "Python not found. Install Python 3.11+ (python.org, tick 'Add to PATH')." }
$ver = & python -c "import sys;print('%d.%d'%sys.version_info[:2])"
if ([version]$ver -lt [version]"3.11") { throw "Python 3.11+ required, found $ver" }

if ($Uninstall) {
    Step "Unregistering the host"
    & python -m akita.cli host uninstall
    & python -m pip uninstall -y akita-engine
    Write-Host "Case data in $env:LOCALAPPDATA\AKITA was left untouched." -ForegroundColor Cyan
    exit 0
}

Step "1/5 Installing the engine (Python $ver)"
& python -m pip install --disable-pip-version-check -q -e "$root\engine[tui]"
if ($LASTEXITCODE) { throw "pip install failed" }

if (-not $SkipTests) {
    Step "2/5 Engine tests"
    Push-Location "$root\engine"
    & python -m unittest discover -s tests
    $rc = $LASTEXITCODE
    Pop-Location
    if ($rc) { throw "Tests failed" }
} else { Step "2/5 Tests skipped" }

Step "3/5 Registering the native messaging host (HKCU)"
& python -m akita.cli host install

Step "4/5 Building the extension (TypeScript -> esbuild -> XPI)"
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) { throw "Node.js 20+ is required to build the extension: winget install OpenJS.NodeJS.LTS" }
& python "$root\tools\build_xpi.py"
if ($LASTEXITCODE) { throw "XPI build failed" }
$xpi = Get-ChildItem "$root\dist\akita-hub-*.xpi" | Sort-Object LastWriteTime | Select-Object -Last 1

Step "5/5 LibreWolf"
$lw = @("$env:ProgramFiles\LibreWolf\librewolf.exe", "$env:LOCALAPPDATA\Programs\LibreWolf\librewolf.exe", "${env:ProgramFiles(x86)}\LibreWolf\librewolf.exe") |
      Where-Object { Test-Path $_ } | Select-Object -First 1
if ($lw) { Write-Host "Found: $lw" } else { Write-Host "LibreWolf not found. Install it with: winget install LibreWolf.LibreWolf" -ForegroundColor Red }

Write-Host @"

DONE. Load the extension in LibreWolf (choose one way):

 A) Testing (until the browser is closed):
    about:debugging#/runtime/this-firefox -> "Load Temporary Add-on" ->
    $root\extension\hub\build\manifest.json

 B) Permanently (unsigned extension):
    about:config -> xpinstall.signatures.required = false
    about:addons -> gear icon -> "Install Add-on From File" -> $($xpi.FullName)

Then click the AKITA icon in the toolbar (or right-click a page -> "AKITA: open HUB").
Terminal console:  akita shell
"@ -ForegroundColor Green
if ($lw) { Start-Process $lw "about:debugging#/runtime/this-firefox" }
exit 0
