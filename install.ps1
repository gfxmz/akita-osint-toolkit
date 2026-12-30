# AKITA 0.1-alpha.1 — instalator dla Windows (bieżący użytkownik, bez uprawnień administratora).
# Użycie:  powershell -ExecutionPolicy Bypass -File .\install.ps1   [-Uninstall] [-SkipTests]
param([switch]$Uninstall, [switch]$SkipTests)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
function Step($t) { Write-Host "`n== $t" -ForegroundColor Yellow }

$py = (Get-Command python -ErrorAction SilentlyContinue).Source
if (-not $py) { throw "Nie znaleziono Pythona. Zainstaluj Python 3.11+ (python.org, zaznacz 'Add to PATH')." }
$ver = & python -c "import sys;print('%d.%d'%sys.version_info[:2])"
if ([version]$ver -lt [version]"3.11") { throw "Wymagany Python 3.11+, jest $ver" }

if ($Uninstall) {
    Step "Wyrejestrowanie hosta"
    & python -m akita.cli host uninstall
    & python -m pip uninstall -y akita-engine
    Write-Host "Dane spraw w $env:LOCALAPPDATA\AKITA pozostawiono nienaruszone." -ForegroundColor Cyan
    exit 0
}

Step "1/5 Instalacja silnika (Python $ver)"
& python -m pip install --disable-pip-version-check -q -e "$root\engine[tui]"
if ($LASTEXITCODE) { throw "pip install nie powiódł się" }

if (-not $SkipTests) {
    Step "2/5 Testy silnika"
    Push-Location "$root\engine"
    & python -m unittest discover -s tests
    $rc = $LASTEXITCODE
    Pop-Location
    if ($rc) { throw "Testy nie przeszły" }
} else { Step "2/5 Testy pominięte" }

Step "3/5 Rejestracja hosta native messaging (HKCU)"
& python -m akita.cli host install

Step "4/5 Budowanie rozszerzenia (TypeScript -> esbuild -> XPI)"
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) { throw "Wymagany Node.js 20+ do zbudowania rozszerzenia: winget install OpenJS.NodeJS.LTS" }
& python "$root\tools\build_xpi.py"
if ($LASTEXITCODE) { throw "Budowanie XPI nie powiodło się" }
$xpi = Get-ChildItem "$root\dist\akita-hub-*.xpi" | Sort-Object LastWriteTime | Select-Object -Last 1

Step "5/5 LibreWolf"
$lw = @("$env:ProgramFiles\LibreWolf\librewolf.exe", "$env:LOCALAPPDATA\Programs\LibreWolf\librewolf.exe", "${env:ProgramFiles(x86)}\LibreWolf\librewolf.exe") |
      Where-Object { Test-Path $_ } | Select-Object -First 1
if ($lw) { Write-Host "Znaleziono: $lw" } else { Write-Host "LibreWolf nie znaleziono. Instalacja: winget install LibreWolf.LibreWolf" -ForegroundColor Red }

Write-Host @"

GOTOWE. Wczytanie rozszerzenia w LibreWolf (wybierz jedną drogę):

 A) Test (do zamknięcia przeglądarki):
    about:debugging#/runtime/this-firefox -> "Załaduj tymczasowy dodatek" ->
    $root\extension\hub\build\manifest.json

 B) Na stałe (rozszerzenie niepodpisane):
    about:config -> xpinstall.signatures.required = false
    about:addons -> koło zębate -> "Zainstaluj dodatek z pliku" -> $($xpi.FullName)

Potem kliknij ikonę AKITA na pasku (lub prawy przycisk na stronie -> "AKITA: otwórz HUB").
Konsola w terminalu:  akita shell
"@ -ForegroundColor Green
if ($lw) { Start-Process $lw "about:debugging#/runtime/this-firefox" }
exit 0
