$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
function Run-Python { & $script:Python @args; if ($LASTEXITCODE -ne 0) { throw "Python failed (exit $LASTEXITCODE)" } }
if (!(Test-Path '.venv\Scripts\python.exe')) {
    py -3 -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Install Python 3.10-3.12 and retry.' }
}
$script:Python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (!(Test-Path '.venv\day16-ready')) {
    Run-Python -m pip install --upgrade pip
    Run-Python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
    Run-Python -m pip install -r requirements.txt
    New-Item '.venv\day16-ready' -ItemType File -Force | Out-Null
}
if (!(Test-Path 'review\scenes.csv')) { Run-Python prepare.py prepare }
if (!(Test-Path 'results\model_run.json')) {
    Write-Host 'DINOv3 license: https://huggingface.co/timm/vit_small_patch16_dinov3.lvd1689m/blob/main/LICENSE.md'
    $answer = Read-Host 'After reading and accepting the model license, type YES to proceed'
    if ($answer -ne 'YES') { throw 'Model license not confirmed.' }
    Run-Python compare.py compare
}
Run-Python -m pip freeze | Set-Content -Encoding utf8 versions.txt
Run-Python review.py
