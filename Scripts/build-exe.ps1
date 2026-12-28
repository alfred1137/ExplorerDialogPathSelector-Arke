<#
.SYNOPSIS
    Patches ExplorerDialogPathSelector.ahk with Arke integration and compiles it into a Windows x64 AHK v2 EXE.
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File Scripts\build-exe.ps1
#>
$ErrorActionPreference = 'Stop'
$RepoRoot = Split-Path -Parent $PSScriptRoot
Push-Location $RepoRoot

try {
    if (Get-Command python -ErrorAction SilentlyContinue) {
        python Scripts\apply_arke_patch.py
    } else {
        Write-Warning "Python not found in PATH; skipping apply_arke_patch.py (ensure Scripts\ExplorerDialogPathSelector.ahk is already patched)."
    }

    New-Item -ItemType Directory -Force -Path build_tools, dist | Out-Null

    # Locate or download AutoHotkey v2 base binary
    $baseBin = @(
        "$env:ProgramFiles\AutoHotkey\v2\AutoHotkey64.exe",
        "$env:LocalAppData\Programs\AutoHotkey\v2\AutoHotkey64.exe"
    ) | Where-Object { Test-Path $_ } | Select-Object -First 1

    if (-not $baseBin) {
        $existing = Get-ChildItem -Path build_tools\ahk2 -Filter "AutoHotkey64.exe" -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1
        if (-not $existing) {
            Write-Host "Downloading latest AutoHotkey v2 portable zip..."
            $ahkRelease = Invoke-RestMethod -Uri "https://api.github.com/repos/AutoHotkey/AutoHotkey/releases/latest"
            $ahkZip = ($ahkRelease.assets | Where-Object { $_.name -match '^AutoHotkey_2\..*\.zip$' } | Select-Object -First 1).browser_download_url
            Invoke-WebRequest -Uri $ahkZip -OutFile build_tools\ahk2.zip
            Expand-Archive -Path build_tools\ahk2.zip -DestinationPath build_tools\ahk2 -Force
            $existing = Get-ChildItem -Path build_tools\ahk2 -Filter "AutoHotkey64.exe" -Recurse | Select-Object -First 1
        }
        $baseBin = $existing.FullName
    }

    # Locate or download Ahk2Exe compiler
    $ahk2exe = @(
        "$env:ProgramFiles\AutoHotkey\Compiler\Ahk2Exe.exe",
        "$env:LocalAppData\Programs\AutoHotkey\Compiler\Ahk2Exe.exe"
    ) | Where-Object { Test-Path $_ } | Select-Object -First 1

    if (-not $ahk2exe) {
        $existing = Get-ChildItem -Path build_tools\ahk2exe -Filter "Ahk2Exe.exe" -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1
        if (-not $existing) {
            Write-Host "Downloading latest Ahk2Exe release..."
            $a2eRelease = Invoke-RestMethod -Uri "https://api.github.com/repos/AutoHotkey/Ahk2Exe/releases/latest"
            $a2eZip = ($a2eRelease.assets | Where-Object { $_.name -match '\.zip$' } | Select-Object -First 1).browser_download_url
            Invoke-WebRequest -Uri $a2eZip -OutFile build_tools\ahk2exe.zip
            Expand-Archive -Path build_tools\ahk2exe.zip -DestinationPath build_tools\ahk2exe -Force
            $existing = Get-ChildItem -Path build_tools\ahk2exe -Filter "Ahk2Exe.exe" -Recurse | Select-Object -First 1
        }
        $ahk2exe = $existing.FullName
    }

    $iconPath = Join-Path $RepoRoot "Assets\Build Tools\Explorer Dialog Path Selector\Resources\Explorer Dialog Path Selector Icon.ico"
    $outExe = Join-Path $RepoRoot "dist\ExplorerDialogPathSelector.exe"
    $inAhk = Join-Path $RepoRoot "Scripts\ExplorerDialogPathSelector.ahk"

    $argsList = @("/in", $inAhk, "/out", $outExe, "/base", $baseBin)
    if (Test-Path $iconPath) {
        $argsList += @("/icon", $iconPath)
    }

    Write-Host "Compiling $inAhk -> $outExe ..."
    & $ahk2exe @argsList
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path $outExe)) {
        throw "Ahk2Exe compilation failed with exit code $LASTEXITCODE"
    }

    Write-Host "Build succeeded: $outExe"
    Get-Item $outExe | Select-Object Name, Length, LastWriteTime
} finally {
    Pop-Location
}
