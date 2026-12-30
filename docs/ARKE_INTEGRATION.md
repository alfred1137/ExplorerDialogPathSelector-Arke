# Arke Integration & Build Technical Notes

This document describes how `Lib/ArkeIntegration.ahk`, `Scripts/apply_arke_patch.py`, and `.github/workflows/build-exe.yml` integrate **Explorer Dialog Path Selector (EDPS)** with **[Arke](https://github.com/Koimsurai/Arke)** and build Windows x64 executables.

## Protocol Overview

Arke exposes a synchronous, local-only JSON API over Win32 `WM_COPYDATA` on windows of class `ArkeWindow` (excluding popups/tooltips, which use `ArkeWindow.Popup`):

- **Message**: `WM_COPYDATA` (`0x4A`) sent via `SendMessageTimeoutW` with `SMTO_ABORTIFHUNG` (`0x2`, 1500 ms timeout).
- **Magic (`dwData`)**: `0x454B5241` (`"ARKE"`).
- **Payload (`lpData` / `cbData`)**: UTF-8 JSON request; Arke replies synchronously with `WM_COPYDATA` back to `A_ScriptHwnd` using the same `dwData` and a UTF-8 JSON body (no NUL terminator).

### Queries Used

1. **Reading Open Folders (`ArkeIntegration.GetPaths`)**:
   ```json
   {"v":1,"cmd":"state","selection":false}
   ```
   - Passing `"selection": false` omits selected file lists, preventing multi-megabyte replies when thousands of files are selected.
   - Iterates `windows -> tabs -> panes` in Arke's front-to-back Z-order.
   - Keeps only panes where `location.kind == "folder"` and `location.path` is non-empty (ignoring `home`, `recycle_bin`, `search`, `archive`, `remote`, and `other` views per Arke's spec).
   - Tracks both `active: true` and Arke 0.15+'s `beside: true` (tabs-on-top split view).
   - Deduplicates per-window paths using `NormalizePathKey()` (case-insensitive, strips trailing `\` except drive roots such as `C:\`).

2. **Opening the Current Dialog Path (`ArkeIntegration.OpenPath`)**:
   ```json
   {"v":1,"cmd":"open","path":"D:\\Work","new_tab":true}
   ```
   - Verifies that Arke's JSON reply contains `"ok": true`.
   - If no `ArkeWindow` is open (for example, Arke is minimized to the system tray) or `WM_COPYDATA` returns an error, checks `ProcessExist("arke.exe")` and launches the path via `ProcessGetPath("arke.exe")`.
   - Falls back to Windows shell `Run()` if Arke is not running.

## Reliability & Windows Security Considerations

- **UIAccess / UIPI**: When EDPS runs with UIAccess enabled, Windows UIPI blocks `WM_COPYDATA` replies from normal-integrity Arke windows unless permitted. `ArkeIntegration.Ask()` calls `ChangeWindowMessageFilterEx(A_ScriptHwnd, 0x4A, MSGFLT_ALLOW=1, 0)` once before sending.
- **Multi-Window Resilience**: `ArkeIntegration.AskAny()` iterates `WinGetList("ahk_class ArkeWindow")` in Z-order and returns the first valid reply, avoiding failures if the topmost window is closing or unresponsive.
- **Unsigned Compiled `.exe` Manifest**: `Scripts/ExplorerDialogPathSelector.ahk` uses `;@Ahk2Exe-UpdateManifest 0, %U_ProgramName%, %U_ProgramVersion%, 0`. Windows refuses to run an unsigned `.exe` compiled with `UIAccess=1`. Only change the final argument back to `1` if you sign the compiled `.exe` with a trusted certificate and place it in a trusted folder (e.g., `C:\Program Files\...`).
- **Administrator Elevation**: Per Windows UIPI rules, if Arke itself is run as Administrator, a non-elevated EDPS process cannot send `WM_COPYDATA` to it. Keep Arke running at standard user integrity (its default).

## Windows EXE Build & CI Architecture

- **`Scripts/build-exe.ps1`**:
  - Runs `Scripts/apply_arke_patch.py` idempotently (applying both Arke Integration hooks and Arke Edition UI/metadata/version `1.8.1.1` updates for release `v1.8.1-arke-r1`).
  - Auto-detects local AutoHotkey v2 (`AutoHotkey64.exe`) and `Ahk2Exe.exe`, or downloads them from GitHub Releases with pinned fallback URLs (`AutoHotkey v2.0.35` and `Ahk2Exe 1.1.37.02a2`) to avoid GitHub API rate limits.
  - Invokes `Ahk2Exe.exe` via `Start-Process ... -Wait -PassThru` with `/silent verbose` because `Ahk2Exe.exe` is a Windows GUI-subsystem binary (invoking it directly with `&` in PowerShell returns immediately before compilation completes).
- **`.github/workflows/build-exe.yml`**:
  - Runs on `windows-latest` using Node 24 actions (`actions/checkout@v6`, `actions/upload-artifact@v7`).
  - Generates `dist/ExplorerDialogPathSelector.exe.sha256`, uploads both files as workflow artifacts on every run, and creates or updates the GitHub Release via `gh release` on `v*` tag pushes or manual `workflow_dispatch` runs.
