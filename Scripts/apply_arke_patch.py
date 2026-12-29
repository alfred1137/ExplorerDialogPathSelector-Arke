"""Idempotent patcher that integrates Lib/ArkeIntegration.ahk into Scripts/ExplorerDialogPathSelector.ahk."""
from pathlib import Path
import re

TARGET = Path("Scripts/ExplorerDialogPathSelector.ahk")
text = TARGET.read_text(encoding="utf-8")
original = text

def replace_once(src: str, old: str, new: str, label: str) -> str:
    if new in src:
        return src
    if old not in src:
        raise RuntimeError(f"Anchor not found for step: {label}")
    return src.replace(old, new, 1)

# 1. Include Lib/ArkeIntegration.ahk
text = replace_once(
    text,
    '#Include "..\\Lib\\RemoteTreeView.ahk"',
    '#Include "..\\Lib\\RemoteTreeView.ahk"\n#Include "..\\Lib\\ArkeIntegration.ahk"',
    "include ArkeIntegration",
)

# 2. Disable UIAccess=1 in Ahk2Exe manifest so unsigned compiled EXEs launch on Windows
text = text.replace(
    ";@Ahk2Exe-UpdateManifest 0, %U_ProgramName%, %U_ProgramVersion%, 1",
    ";@Ahk2Exe-UpdateManifest 0, %U_ProgramName%, %U_ProgramVersion%, 0",
)

# 3. Add enableArkeIntegration setting to Settings class
text = replace_once(
    text,
    '        ; Path to dopusrt.exe',
    '        ; Enable Arke file explorer integration via Arke\'s built-in WM_COPYDATA Integration API (v1)\n        enableArkeIntegration := true\n        ; Path to dopusrt.exe',
    "enableArkeIntegration setting",
)

# 4. Insert Arke paths into DisplayDialogPathMenu right before GetAllExplorerPaths()
arke_menu_block = '''        ; Add Arke paths if Arke integration is enabled and any Arke windows are open
        if (this.g_pth_Settings.enableArkeIntegration) {
            arkeWindows := ArkeIntegration.GetPaths()
            if (arkeWindows.Length > 0) {
                if (hasItems)
                    InsertMenuItem(CurrentLocations, "", unset, unset, unset, unset) ; Separator

                windowNum := 1
                for winPaths in arkeWindows {
                    if (this.g_pth_Settings.groupPathsByWindow) {
                        InsertMenuItem(CurrentLocations, "Arke Window " windowNum, unset, unset, unset, unset) ; Header
                    }

                    for pathObj in winPaths {
                        menuText := pathObj.Path
                        if (pathObj.IsActive)
                            menuText := this.g_pth_Settings.activeTabPrefix menuText this.g_pth_Settings.activeTabSuffix
                        else
                            menuText := this.g_pth_Settings.standardEntryPrefix menuText

                        InsertMenuItem(CurrentLocations, menuText, pathObj.Path, A_WinDir . "\\system32\\imageres.dll", "4", pathObj.IsActive) ; Path
                        hasItems := true
                    }

                    windowNum++
                }
            }
        }

        explorerPaths := this.GetAllExplorerPaths()'''

text = replace_once(
    text,
    "        explorerPaths := this.GetAllExplorerPaths()",
    arke_menu_block,
    "Arke menu items",
)

# 5. Route "Open Path in Explorer" to Arke when Arke is running
old_open_pattern = re.compile(
    r'menuText := this\.g_pth_Settings\.standardEntryPrefix "Open Path in Explorer"\r?\n'
    r'(?:[ \t]*(?:;[^\r\n]*)?\r?\n)*'
    r'[ \t]*CurrentLocations\.Insert\(unset, menuText, \(iName, iPos, mObj\) => Run\(\'"\' windowPath \'"\'\), unset\)'
)
new_open_block = (
    'useArkeOpen := this.g_pth_Settings.enableArkeIntegration && ArkeIntegration.IsRunning()\n'
    '            menuText := this.g_pth_Settings.standardEntryPrefix (useArkeOpen ? "Open Path in Arke" : "Open Path in Explorer")\n'
    '            CurrentLocations.Insert(unset, menuText, (iName, iPos, mObj) => (useArkeOpen ? ArkeIntegration.OpenPath(windowPath, true) : Run(\'"\' windowPath \'"\')), unset)'
)
if "useArkeOpen :=" not in text:
    text, count = old_open_pattern.subn(new_open_block, text, count=1)
    if count != 1:
        raise RuntimeError("Anchor not found for step: Open Path in Arke")

# 6. Add Enable Arke Integration checkbox in Settings GUI
text = replace_once(
    text,
    '        ; Option to open current dialog path in Explorer\n        openCurrentPathCheck := settingsGui.AddCheckbox("xm y+5", "Show `"Open Path in Explorer`" Option")',
    '        ; Enable Arke Integration - Checkbox\n'
    '        arkeCheck := settingsGui.AddCheckbox("xm y+5", "Enable Arke Integration")\n'
    '        arkeCheck.Value := this.g_pth_Settings.enableArkeIntegration\n'
    '        labelArkeCheckTooltipText := "Read open windows, tabs, and split panes from Arke via its built-in WM_COPYDATA Integration API.`nAlso opens the current dialog path in a new Arke tab when Arke is running."\n'
    '        ExplorerDialogPathSelector.AddTooltipToControl(hTT, arkeCheck.Hwnd, labelArkeCheckTooltipText)\n\n'
    '        ; Option to open current dialog path in Explorer / Arke\n'
    '        openCurrentPathCheck := settingsGui.AddCheckbox("xm y+5", "Show `"Open Path in Explorer / Arke`" Option")',
    "Settings GUI Arke checkbox",
)

# 7. Fix ResetSettings (.Value bug + add arkeCheck)
text = replace_once(
    text,
    '            useBoldTextActiveCheck := this.DefaultSettings.useBoldTextActive\n            openCurrentPathCheck := this.DefaultSettings.openCurrentPath',
    '            useBoldTextActiveCheck.Value := this.DefaultSettings.useBoldTextActive\n            openCurrentPathCheck.Value := this.DefaultSettings.openCurrentPath',
    "Fix ResetSettings .Value",
)
text = replace_once(
    text,
    '            groupByWindowCheck.Value := this.DefaultSettings.groupPathsByWindow\n            UIAccessCheck.Value := this.DefaultSettings.enableUIAccess',
    '            groupByWindowCheck.Value := this.DefaultSettings.groupPathsByWindow\n            arkeCheck.Value := this.DefaultSettings.enableArkeIntegration\n            UIAccessCheck.Value := this.DefaultSettings.enableUIAccess',
    "ResetSettings arkeCheck",
)

# 8. SaveSettings arkeCheck
text = replace_once(
    text,
    '            this.g_pth_Settings.groupPathsByWindow := groupByWindowCheck.Value\n            this.g_pth_Settings.enableUIAccess := UIAccessCheck.Value',
    '            this.g_pth_Settings.groupPathsByWindow := groupByWindowCheck.Value\n            this.g_pth_Settings.enableArkeIntegration := arkeCheck.Value\n            this.g_pth_Settings.enableUIAccess := UIAccessCheck.Value',
    "SaveSettings arkeCheck",
)

if text != original:
    TARGET.write_text(text, encoding="utf-8")
    print("Patched Scripts/ExplorerDialogPathSelector.ahk successfully.")
else:
    print("Scripts/ExplorerDialogPathSelector.ahk already up to date.")
