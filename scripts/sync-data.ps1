# Copies the master vocabulary data into the dashboard's public folder.
$root = Split-Path -Parent $PSScriptRoot
$source = Join-Path $root "data\words.json"
$targetDir = Join-Path $root "dashboard\public\data"
$target = Join-Path $targetDir "words.json"

if (-not (Test-Path $source)) {
    Write-Error "Missing $source - run the pipeline merge first."
    exit 1
}

New-Item -ItemType Directory -Force -Path $targetDir | Out-Null
Copy-Item -Force $source $target
Write-Host "Synced $source -> $target"
