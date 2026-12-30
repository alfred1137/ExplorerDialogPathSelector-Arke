# Explorer Dialog Path Selector — Arke Edition

A streamlined fork of [ThioJoe/ThioJoe-AHK-Scripts](https://github.com/ThioJoe/ThioJoe-AHK-Scripts) focused on **Explorer Dialog Path Selector (EDPS)** with native **[Arke](https://github.com/Koimsurai/Arke)** file explorer integration and automated Windows AutoHotkey v2 `.exe` releases.

Press your hotkey (default: **Middle Mouse Button**) inside any Windows Open or Save dialog to jump directly to any folder open in your **Arke** windows, tabs, and split panes—or open the dialog's current folder in a new Arke tab.

## Download

Grab the pre-compiled Windows x64 executable (`ExplorerDialogPathSelector.exe`) and its SHA-256 checksum from the latest release:

- **[Latest Release (`v1.8.1-arke-r1` — v1.8.1.1, based on upstream v1.8.1.0)](https://github.com/alfred1137/ExplorerDialogPathSelector-Arke/releases/tag/v1.8.1-arke-r1)**

Verify the checksum in PowerShell before running:

```powershell
Get-FileHash .\ExplorerDialogPathSelector.exe -Algorithm SHA256
```

> **Note:** The release `.exe` is compiled with `UIAccess=0` so unsigned builds run without Windows blocking them. Because UI Access is disabled in this unsigned build, it cannot interact with dialogs launched by elevated (Admin) apps—run `Scripts\ExplorerDialogPathSelector.ahk` from source with AutoHotkey v2 UI Access enabled (or self-sign the `.exe` with `UIAccess=1`) if you need elevated dialog support. SmartScreen may prompt on first launch because the binary is not code-signed.

## Features Added for Arke

- **Fast, zero-process IPC**: Reads open Arke windows, tabs, and split panes via Arke's official Integration API v1 (`WM_COPYDATA`, `dwData = 0x454B5241`) with `"selection": false` so large selections never stall the menu.
- **Arke 0.15+ Split View & Multi-Window Support**: Iterates `ahk_class ArkeWindow` handles in Z-order (`AskAny`), tracks `"beside": true` tabs, and deduplicates normalized folder paths.
- **Open Path in Arke**: Opens the current dialog's directory in a new Arke tab when an Arke window is open, falls back to launching the running `arke.exe` when Arke is minimized to the system tray, and falls back to shell `Run()` otherwise.
- **UIAccess & Unsigned EXE Ready**: Calls `ChangeWindowMessageFilterEx` so normal-integrity Arke can reply to UIAccess-elevated scripts, and sets `UIAccess=0` in the `Ahk2Exe` manifest for unsigned `.exe` builds.
- **Settings GUI Integration**: Adds an **Enable Arke Integration** toggle (persisted in `ExplorerDialogPathSelector-Settings.ini`) and fixes an upstream `ResetSettings` `.Value` bug.

## Repository Structure

```text
.
├── .github/
│   └── workflows/
│       └── build-exe.yml                     # Automated Windows x64 AHK v2 EXE build & release workflow
├── Assets/
│   └── Build Tools/
│       └── Explorer Dialog Path Selector/
│           └── Resources/
│               └── Explorer Dialog Path Selector Icon.ico
├── Lib/
│   ├── ArkeIntegration.ahk                   # Arke Integration API v1 client + RFC 8259 JSON parser
│   └── RemoteTreeView.ahk                    # Required dependency for legacy folder dialogs
├── Scripts/
│   ├── ExplorerDialogPathSelector.ahk        # Main AHK v2 script (patched with Arke integration)
│   ├── apply_arke_patch.py                   # Idempotent patcher for Arke hooks, branding, credits, and UI copy
│   └── build-exe.ps1                         # One-command Windows x64 AHK v2 EXE build script
├── docs/
│   └── ARKE_INTEGRATION.md                   # Technical protocol, CI build, & troubleshooting notes
├── .gitignore
├── LICENSE                                   # MIT License (upstream ThioJoe)
└── README.md
```

## Running from Source or Building Locally

### Run Directly with AutoHotkey v2

1. Install [AutoHotkey v2](https://www.autohotkey.com/).
2. Clone or download the full repository so `Lib\` sits alongside `Scripts\` — `Scripts\ExplorerDialogPathSelector.ahk` `#Include`s both `..\Lib\ArkeIntegration.ahk` and `..\Lib\RemoteTreeView.ahk` and will not run as a standalone file.
3. Double-click `Scripts\ExplorerDialogPathSelector.ahk`.

### Build the Windows x64 `.exe` Locally

Requires Windows 10/11 (AutoHotkey v2 and `Ahk2Exe` are auto-detected or downloaded automatically):

```powershell
powershell -ExecutionPolicy Bypass -File Scripts\build-exe.ps1
```

Output: `dist\ExplorerDialogPathSelector.exe` (bundles both `Lib\*.ahk` dependencies).

### Automated Cloud Builds & Releases

`.github/workflows/build-exe.yml` runs on `windows-latest` whenever you push to `main`, push a `v*` tag, or trigger **Run workflow** in the **Actions** tab. It applies `Scripts/apply_arke_patch.py` if needed, compiles `ExplorerDialogPathSelector.exe` with its SHA-256 checksum, uploads both as workflow artifacts, and creates or updates the corresponding GitHub Release.

## Documentation & Credits

- Technical integration & build notes: [`docs/ARKE_INTEGRATION.md`](docs/ARKE_INTEGRATION.md)
- Upstream script: [ThioJoe/ThioJoe-AHK-Scripts](https://github.com/ThioJoe/ThioJoe-AHK-Scripts) by ThioJoe (MIT License)
- Target file explorer: [Koimsurai/Arke](https://github.com/Koimsurai/Arke) by Koimsurai ([Integration API docs](https://github.com/Koimsurai/Arke/blob/main/docs/integration.md))
