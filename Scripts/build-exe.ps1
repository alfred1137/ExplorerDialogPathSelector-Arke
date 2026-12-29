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

    $apiHeaders = @{ 'User-Agent' = 'ExplorerDialogPathSelector-Builder' }
    if ($env:GH_TOKEN) {
        $apiHeaders['Authorization'] = "Bearer $($env:GH_TOKEN)"
    } elseif ($env:GITHUB_TOKEN) {
        $apiHeaders['Authorization'] = "Bearer $($env:GITHUB_TOKEN)"
    }

    # Locate or download AutoHotkey v2 base binary
    $baseBin = @(
        "$env:ProgramFiles\AutoHotkey\v2\AutoHotkey64.exe",
        "$env:LocalAppData\Programs\AutoHotkey\v2\AutoHotkey64.exe"
    ) | Where-Object { Test-Path $_ } | Select-Object -First 1

    if (-not $baseBin) {
        $existing = Get-ChildItem -Path build_tools\ahk2 -Filter "AutoHotkey64.exe" -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1
        if (-not $existing) {
            Write-Host "Downloading AutoHotkey v2 portable zip..."
            $ahkZip = $null
            try {
                $ahkRelease = Invoke-RestMethod -Uri "https://api.github.com/repos/AutoHotkey/AutoHotkey/releases/latest" -Headers $apiHeaders
                $ahkZip = ($ahkRelease.assets | Where-Object { $_.name -match '^AutoHotkey_2\..*\.zip$' } | Select-Object -First 1).browser_download_url
            } catch {
                Write-Warning "GitHub API lookup for AutoHotkey failed ($($_.Exception.Message)); falling back to pinned v2.0.35."
            }
            if (-not $ahkZip) {
                $ahkZip = "https://github.com/AutoHotkey/AutoHotkey/releases/download/v2.0.35/AutoHotkey_2.0.35.zip"
            }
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
            Write-Host "Downloading Ahk2Exe release..."
            $a2eZip = $null
            try {
                $a2eRelease = Invoke-RestMethod -Uri "https://api.github.com/repos/AutoHotkey/Ahk2Exe/releases/latest" -Headers $apiHeaders
                $a2eZip = ($a2eRelease.assets | Where-Object { $_.name -match '\.zip$' } | Select-Object -First 1).browser_download_url
            } catch {
                Write-Warning "GitHub API lookup for Ahk2Exe failed ($($_.Exception.Message)); falling back to pinned Ahk2Exe1.1.37.02a2."
            }
            if (-not $a2eZip) {
                $a2eZip = "https://github.com/AutoHotkey/Ahk2Exe/releases/download/Ahk2Exe1.1.37.02a2/Ahk2Exe1.1.37.02a2.zip"
            }
            Invoke-WebRequest -Uri $a2eZip -OutFile build_tools\ahk2exe.zip
            Expand-Archive -Path build_tools\ahk2exe.zip -DestinationPath build_tools\ahk2exe -Force
            $existing = Get-ChildItem -Path build_tools\ahk2exe -Filter "Ahk2Exe.exe" -Recurse | Select-Object -First 1
        }
        $ahk2exe = $existing.FullName
    }

    $iconPath = Join-Path $RepoRoot "Assets\Build Tools\Explorer Dialog Path Selector\Resources\Explorer Dialog Path Selector Icon.ico"
    $outExe = Join-Path $RepoRoot "dist\ExplorerDialogPathSelector.exe"
    $inAhk = Join-Path $RepoRoot "Scripts\ExplorerDialogPathSelector.ahk"

    # Quote arguments explicitly and use Start-Process -Wait because Ahk2Exe.exe is a GUI-subsystem binary
    # (calling it with '&' in PowerShell returns immediately before compilation finishes).
    $argTokens = @(
        "/in",   "`"$inAhk`"",
        "/out",  "`"$outExe`"",
        "/base", "`"$baseBin`"",
        "/silent", "verbose"
    )
    if (Test-Path $iconPath) {
        $argTokens += @("/icon", "`"$iconPath`"")
    }
    $argString = $argTokens -join " "

    Write-Host "Compiling $inAhk -> $outExe ..."
    Write-Host "Command: `"$ahk2exe`" $argString"
    $proc = Start-Process -FilePath $ahk2exe -ArgumentList $argString -Wait -PassThru -NoNewWindow
    if ($proc.ExitCode -ne 0 -or -not (Test-Path $outExe)) {
        throw "Ahk2Exe compilation failed with exit code $($proc.ExitCode)"
    }

    Write-Host "Build succeeded: $outExe"
    Get-Item $outExe | Select-Object Name, Length, LastWriteTime
} finally {
    Pop-Location
}
