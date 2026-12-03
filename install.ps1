# One-line installer for CheatGear on Windows.
#
#   irm https://raw.githubusercontent.com/CheatGear/cg/main/install.ps1 | iex
#
# Downloads the latest NSIS installer and runs it silently.
$ErrorActionPreference = "Stop"

$repo = "CheatGear/cg"
$dryRun = $env:CHEATGEAR_DRY_RUN -eq "1"

$release = Invoke-RestMethod `
    -Uri "https://api.github.com/repos/$repo/releases/latest" `
    -Headers @{ "User-Agent" = "cheatgear-installer" }
$version = $release.tag_name.TrimStart("v")
$name = "cheatgear_${version}_x64-setup.exe"
$asset = $release.assets | Where-Object { $_.name -eq $name } | Select-Object -First 1
if (-not $asset) {
    throw "the $version release has no $name"
}

$temp = if ($env:TEMP) { $env:TEMP } else { [System.IO.Path]::GetTempPath() }
$installer = Join-Path $temp $name
if ($dryRun) {
    Write-Host "would download: $($asset.browser_download_url)"
    Write-Host "would run: $installer /S"
    return
}

Invoke-WebRequest -Uri $asset.browser_download_url -OutFile $installer -UseBasicParsing
Start-Process -FilePath $installer -ArgumentList "/S" -Wait
Remove-Item -Path $installer -Force -ErrorAction SilentlyContinue
Write-Host "cheatgear: $version installed"
