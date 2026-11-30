param([ValidateSet('demo','zoo')][string]$Mode='demo')
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if ($Mode -eq 'demo' -and !(Test-Path 'results\dino_embeddings.npz')) { throw 'Run run.ps1 and complete the core review first.' }
if (!(Test-Path '.fo-venv\Scripts\python.exe')) {
    py -3.11 -m venv .fo-venv
    if ($LASTEXITCODE -ne 0) { throw 'Install Python 3.11 (64-bit) for optional FiftyOne.' }
}
$Python = Join-Path $PSScriptRoot '.fo-venv\Scripts\python.exe'
if (!(Test-Path '.fo-venv\day16-ready')) {
    & $Python -m pip install --upgrade pip
    if ($LASTEXITCODE -ne 0) { throw 'pip upgrade failed' }
    & $Python -m pip install 'fiftyone>=1.3,<2'
    if ($LASTEXITCODE -ne 0) { throw 'Optional FiftyOne install failed; main lab is unaffected.' }
    New-Item '.fo-venv\day16-ready' -ItemType File -Force | Out-Null
}
& $Python -m pip freeze | Set-Content -Encoding utf8 fiftyone_versions.txt
& $Python fo_demo.py $Mode
if ($LASTEXITCODE -ne 0) { throw 'FiftyOne failed; see log. Main results are unchanged.' }
