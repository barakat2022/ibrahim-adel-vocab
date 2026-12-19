# Rebuilds the dashboard and publishes it to GitHub Pages (docs/ on main).
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

& "$PSScriptRoot\sync-data.ps1"
if ($LASTEXITCODE -ne 0) { exit 1 }

Push-Location (Join-Path $root "dashboard")
pnpm build
if ($LASTEXITCODE -ne 0) { Pop-Location; exit 1 }
Pop-Location

Remove-Item -Recurse -Force (Join-Path $root "docs") -ErrorAction SilentlyContinue
Copy-Item -Recurse (Join-Path $root "dashboard\dist") (Join-Path $root "docs")

git add -A
git commit -m "Deploy dashboard update"
git push
Write-Host "Deployed: https://barakat2022.github.io/ibrahim-adel-vocab/"
