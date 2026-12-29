# Explorer Dialog Path Selector — Arke Edition

A streamlined fork of [ThioJoe/ThioJoe-AHK-Scripts](https://github.com/ThioJoe/ThioJoe-AHK-Scripts) focused solely on **Explorer Dialog Path Selector (EDPS)** with native **[Arke](https://github.com/Koimsurai/Arke)** file explorer integration and automated Windows AutoHotkey v2 `.exe` builds.

Press your hotkey (default: **Middle Mouse Button**) inside any Windows Open or Save dialog to jump directly to any folder open in your **Arke** windows, tabs, and split panes—or open the dialog's current folder in a new Arke tab.

## Features Added for Arke

- **Fast, zero-process IPC**: Reads open Arke windows, tabs, and split panes via Arke's official Integration API v1 (`WM_COPYDATA`, `dwData = 0x454B5241`) with `"selection": false` so large selections never stall the menu.
- **Arke 0.15+ Split View & Multi-Window Support**: Iterates `ahk_class ArkeWindow` handles in Z-order (`AskAny`), tracks `"beside": true` tabs, and deduplicates normalized folder paths.
- **Open Path in Arke**: Opens the current dialog's directory in a new Arke tab when an Arke window is open, falls back to launching the running `arke.exe` when Arke is minimized to the system tray, and falls back to shell `Run()` otherwise.
- **UIAccess & Unsigned EXE Ready**: Calls `ChangeWindowMessageFilterEx` so normal-integrity Arke can reply to UIAccess-elevated scripts, and sets `UIAccess=0` in the `Ahk2Exe` manifest so unsigned compiled `.exe` binaries launch without Windows blocking them.
- **Settings GUI Integration**: Includes an **Enable Arke Integration** toggle (persisted in `ExplorerDialogPathSelector-Settings.ini`) and fixes an upstream `ResetSettings` `.Value` bug.

## Repository Structure

```text
.
├── Lib/
│   ├── ArkeIntegration.ahk          # Arke Integration API v1 client + RFC 8259 JSON parser
│   └── RemoteTreeView.ahk           # Required dependency for legacy folder dialogs
├── Scripts/
│   ├── ExplorerDialogPathSelector.ahk  # Main AHK v2 script (patched by apply_arke_patch.py)
│   ├── apply_arke_patch.py             # Idempotent patcher wiring ArkeIntegration into EDPS
│   └── build-exe.ps1                   # One-command Windows x64 AHK v2 EXE build script
├── Assets/Build Tools/Explorer Dialog Path Selector/
│   ├── build-exe.workflow.yml          # GitHub Actions workflow template (windows-latest)
│   └── Resources/
│       └── Explorer Dialog Path Selector Icon.ico
├── docs/
│   └── ARKE_INTEGRATION.md          # Technical protocol & troubleshooting notes
└── LICENSE                          # MIT License (upstream ThioJoe)
```

## Quick Start (Windows)

### Option 1: Build the Windows x64 `.exe` Locally

Requires Windows 10/11 and Python 3 (AutoHotkey v2 and `Ahk2Exe` are auto-detected or downloaded automatically):

```powershell
powershell -ExecutionPolicy Bypass -File Scripts\build-exe.ps1
```

The compiled executable is written to `dist\ExplorerDialogPathSelector.exe`.

### Option 2: Automated Cloud `.exe` Build via GitHub Actions

1. Copy `Assets/Build Tools/Explorer Dialog Path Selector/build-exe.workflow.yml` to `.github/workflows/build-exe.yml` in this repository.
2. Open the **Actions** tab and run **Build ExplorerDialogPathSelector (Arke + AHK v2 EXE)**.
3. Download the `ExplorerDialogPathSelector-Arke-Windows-x64` artifact.

### Option 3: Run Directly with AutoHotkey v2

```powershell
python Scripts\apply_arke_patch.py
```

Then double-click `Scripts\ExplorerDialogPathSelector.ahk` with AutoHotkey v2 installed.

## Documentation & Credits

- Technical integration details: [`docs/ARKE_INTEGRATION.md`](docs/ARKE_INTEGRATION.md)
- Upstream script: [ThioJoe/ThioJoe-AHK-Scripts](https://github.com/ThioJoe/ThioJoe-AHK-Scripts) (MIT License)
- Target file explorer: [Koimsurai/Arke](https://github.com/Koimsurai/Arke) ([Integration API docs](https://github.com/Koimsurai/Arke/blob/main/docs/integration.md))
