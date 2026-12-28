param(
    [string]$Python = "python",
    [string]$OutputDirectory = (Join-Path $PSScriptRoot "dist"),
    [string]$WorkDirectory = (Join-Path $PSScriptRoot "build")
)
$ErrorActionPreference = "Stop"
Push-Location $PSScriptRoot
try {
    foreach ($f in @("forest.npz", "fields.npz", "field_ids.txt", "overview_ids.txt")) {
        if (-not (Test-Path -LiteralPath "tianhao/assets/$f")) { throw "Missing asset $f" }
    }
    & $Python -B -m PyInstaller --noconfirm --onedir --noupx --name Tianhao --hide-console hide-early `
        --icon "$PSScriptRoot/tianhao/web/Tianhao.ico" --add-data "$PSScriptRoot/tianhao/assets;tianhao/assets" `
        --add-data "$PSScriptRoot/tianhao/web;tianhao/web" --distpath $OutputDirectory --workpath $WorkDirectory `
        --specpath $WorkDirectory --paths $PSScriptRoot --exclude-module scipy --exclude-module sklearn `
        --exclude-module matplotlib --exclude-module pandas --exclude-module IPython --exclude-module pytest `
        --exclude-module PIL.ImageQt --exclude-module PIL.ImageTk --exclude-module PIL.ImageShow `
        --exclude-module torch --exclude-module lxml --exclude-module PyQt5 --exclude-module PySide6 `
        "$PSScriptRoot/start.py"
    if ($LASTEXITCODE) { throw "The build failed." }
    $out = Join-Path $OutputDirectory 'Tianhao'
    foreach ($file in @('LICENSE','DATA_NOTICE.md','CITATION.cff','START_HERE.txt','CHANGELOG.md')) {
        Copy-Item -LiteralPath $file -Destination $out -Force
    }
    New-Item -ItemType Directory -Path (Join-Path $out 'docs') -Force | Out-Null
    Copy-Item -LiteralPath 'docs/methods.md' -Destination (Join-Path $out 'docs') -Force
    Copy-Item -LiteralPath 'docs/workflow.md' -Destination (Join-Path $out 'docs') -Force
    Copy-Item -LiteralPath 'docs/transfer.md' -Destination (Join-Path $out 'docs') -Force
    & $Python -B methods/notices.py $out
    if ($LASTEXITCODE) { throw "Check dependency licences." }
} finally {
    Pop-Location
}

