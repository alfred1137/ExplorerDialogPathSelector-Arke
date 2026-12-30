"""Idempotent patcher that integrates Lib/ArkeIntegration.ahk and Arke Edition branding/UI updates into Scripts/ExplorerDialogPathSelector.ahk."""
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

# 3. Update script header comments with Arke Edition scope and upstream credits
text = replace_once(
    text,
    "; This script lets you press a key (default middle mouse) within an Explorer Save/Open dialog window, and it will show a list of paths from any currently open Directory Opus and/or Windows Explorer windows.\n"
    "; Source Repo: https://github.com/ThioJoe/AHK-Scripts",
    "; This script lets you press a key (default middle mouse) within an Explorer Save/Open dialog window, and it will show a list of paths from any currently open Arke, Directory Opus, and/or Windows Explorer windows.\n"
    "; Fork Repo (Arke Edition): https://github.com/alfred1137/ExplorerDialogPathSelector-Arke\n"
    "; Upstream Original (ThioJoe): https://github.com/ThioJoe/ThioJoe-AHK-Scripts | Arke (Koimsurai): https://github.com/Koimsurai/Arke",
    "header comments and credits",
)

# 4. Bump version (4-part numeric for Windows PE FileVersion / manifest) and program name
# Keep each variable line immediately above its ;@Ahk2Exe-Let directive (A_PriorLine regex).
text = replace_once(
    text,
    'global g_pathSelector_version := "1.8.1.0"',
    'global g_pathSelector_version := "1.8.1.1"',
    "version bump to 1.8.1.1",
)
text = replace_once(
    text,
    'global g_pathSelector_programName := "Explorer Dialog Path Selector"',
    'global g_pathSelector_programName := "Explorer Dialog Path Selector (Arke Edition)"',
    "programName update",
)
text = replace_once(
    text,
    ";@Ahk2Exe-SetCopyright ThioJoe",
    ";@Ahk2Exe-SetCopyright Original by ThioJoe (MIT); Arke fork contributors",
    "SetCopyright metadata",
)
text = replace_once(
    text,
    ";@Ahk2Exe-SetDescription Explorer Dialog Path Selector",
    ";@Ahk2Exe-SetDescription Explorer Dialog Path Selector with Arke integration (fork of ThioJoe's EDPS)",
    "SetDescription metadata",
)

# 5. Add enableArkeIntegration setting to Settings class
text = replace_once(
    text,
    '        ; Path to dopusrt.exe',
    '        ; Enable Arke file explorer integration via Arke\'s built-in WM_COPYDATA Integration API (v1)\n        enableArkeIntegration := true\n        ; Path to dopusrt.exe',
    "enableArkeIntegration setting",
)

# 6. Update debug tooltip condition and wording to cover ArkeWindow and CabinetWClass
text = replace_once(
    text,
    'if (windowClass = "CabinetWClass") {\n'
    '                    tooltipText .= "`n`nIs this a regular Windows Explorer window? This tool is only meant for \'Save As\' and \'Open\' type windows."',
    'if (windowClass = "CabinetWClass" || windowClass = "ArkeWindow") {\n'
    '                    tooltipText .= "`n`nIs this a regular file manager window (Arke / Windows Explorer)? This tool is only meant for \'Save As\' and \'Open\' dialog windows."',
    "debug tooltip condition and wording",
)

# 7. Insert Arke paths into DisplayDialogPathMenu right before GetAllExplorerPaths()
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

# 8. Route "Open Path in Explorer" to Arke when Arke is running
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

# 9. Update "Group Paths By Window" label and tooltip
text = replace_once(
    text,
    '        groupByWindowCheck := settingsGui.AddCheckbox("xm y+5", "Group Explorer Paths By Window")\n'
    '        groupByWindowCheck.Value := this.g_pth_Settings.groupPathsByWindow\n'
    '        labelGroupByWindowCheckTooltipText := "If disabled, paths from Windows Explorer will all be listed together without grouping by window.`nIdeal for Windows 10 which does not have tabs."',
    '        groupByWindowCheck := settingsGui.AddCheckbox("xm y+5", "Group Open Paths By Window")\n'
    '        groupByWindowCheck.Value := this.g_pth_Settings.groupPathsByWindow\n'
    '        labelGroupByWindowCheckTooltipText := "If disabled, paths from Arke, Windows Explorer, and Directory Opus will all be listed together without window headers."',
    "Group Open Paths By Window label and tooltip",
)

# 10. Add Enable Arke Integration checkbox in Settings GUI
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

# 11. Update openCurrentPathCheckTooltipText
text = replace_once(
    text,
    'openCurrentPathCheckTooltipText := "Adds a menu option to open the current dialog\'s path in a new Explorer window/tab. (Or the default file explorer)"',
    'openCurrentPathCheckTooltipText := "Adds a menu option to open the current dialog\'s path in a new Arke tab (when Arke is running) or the default file explorer."',
    "openCurrentPathCheckTooltipText wording",
)

# 12. Update compiled UI Access tooltip in Settings GUI
text = replace_once(
    text,
    '            if A_IsCompiled {\n'
    '                labelUIAccessCheckTooltipText := "UI Access allows the script to work on dialogs run by elevated processes, without having to run as Admin itself."\n'
    '                labelUIAccessCheckTooltipText .= "`nHowever this setting does not apply for the compiled Exe version of the script."\n'
    '                labelUIAccessCheckTooltipText .= "`n`nInstead, you must put the exe in a `"trusted`" Windows location such as the `"C:\\Program Files\\...`" directory."\n'
    '                labelUIAccessCheckTooltipText .= "`nYou do NOT need to run the exe as Admin for this to work."\n'
    '            }',
    '            if A_IsCompiled {\n'
    '                labelUIAccessCheckTooltipText := "UI Access allows the script to work on dialogs run by elevated processes, without having to run as Admin itself."\n'
    '                labelUIAccessCheckTooltipText .= "`nHowever this unsigned compiled build does not enable UI Access (UIAccess=0)."\n'
    '                labelUIAccessCheckTooltipText .= "`n`nTo interact with elevated (Admin) dialogs, run Scripts\\ExplorerDialogPathSelector.ahk from source with AutoHotkey v2 UI Access enabled, or self-sign the executable with UIAccess=1."\n'
    '            }',
    "Settings GUI compiled UIAccess tooltip",
)

# 13. Fix ResetSettings (.Value bug + add arkeCheck)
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

# 14. SaveSettings arkeCheck
text = replace_once(
    text,
    '            this.g_pth_Settings.groupPathsByWindow := groupByWindowCheck.Value\n            this.g_pth_Settings.enableUIAccess := UIAccessCheck.Value',
    '            this.g_pth_Settings.groupPathsByWindow := groupByWindowCheck.Value\n            this.g_pth_Settings.enableArkeIntegration := arkeCheck.Value\n            this.g_pth_Settings.enableUIAccess := UIAccessCheck.Value',
    "SaveSettings arkeCheck",
)

# 15. Update Help & Tips window size, unsigned UIAccess tip, Arke tip, and links
text = replace_once(
    text,
    'helpGui := Gui("+Resize +MinSize400x400", g_pathSelector_programName " - Help & Tips")',
    'helpGui := Gui("+Resize +MinSize460x500", g_pathSelector_programName " - Help & Tips")',
    "Help GUI min size",
)
text = replace_once(
    text,
    '        if A_IsCompiled {\n'
    '            elevatedTipText := "• To make this program work with dialogs launched by elevated processes without having to run it as admin, place the executable in a trusted location such as `"C:\\Program Files\\...`""\n'
    '            elevatedTipText .= "  (You do NOT need to run this exe itself as Admin for this to work.)"\n'
    '        }',
    '        if A_IsCompiled {\n'
    '            elevatedTipText := "• This unsigned compiled build does not enable UI Access. To interact with dialogs from elevated (Admin) apps, run Scripts\\ExplorerDialogPathSelector.ahk from source with AutoHotkey v2 UI Access enabled, or self-sign the executable with UIAccess=1."\n'
    '        }',
    "Help GUI compiled UIAccess tip",
)
text = replace_once(
    text,
    '        ; Display clickable link to source repo\n'
    '        projectPageText := \'Check for updates on the project page: `n <a href="https://github.com/ThioJoe/ThioJoe-AHK-Scripts">https://github.com/ThioJoe/ThioJoe-AHK-Scripts</a>\'\n'
    '        labelProjectPage := helpGui.AddLink("xm y+0 w300", projectPageText)\n'
    '        labelProjectPage.SetFont("s10 bold")',
    '        labelArkeTip := helpGui.AddText("xm y+5 w300",\n'
    '            "• Arke integration reads open tabs and split panes via Arke\'s built-in Integration API while Arke is running. You can toggle it in Settings."\n'
    '            )\n\n'
    '        ; Display clickable links to fork releases and upstream credits\n'
    '        projectPageText := \'Fork releases & updates:`n <a href="https://github.com/alfred1137/ExplorerDialogPathSelector-Arke">https://github.com/alfred1137/ExplorerDialogPathSelector-Arke</a>\'\n'
    '        labelProjectPage := helpGui.AddLink("xm y+10 w300", projectPageText)\n'
    '        labelProjectPage.SetFont("s10 bold")\n\n'
    '        creditsPageText := \'Credits: Original script by <a href="https://github.com/ThioJoe/ThioJoe-AHK-Scripts">ThioJoe</a> • Arke by <a href="https://github.com/Koimsurai/Arke">Koimsurai</a>\'\n'
    '        labelCreditsPage := helpGui.AddLink("xm y+5 w300", creditsPageText)',
    "Help GUI Arke tip and links",
)
text = replace_once(
    text,
    'helpGui.Show("w500 h360")',
    'helpGui.Show("w520 h500")',
    "Help GUI initial size",
)

# 16. Update About dialog with Arke Edition version and full credits
old_about = (
    '    static ShowPathSelectorAboutWindow(*) {\n'
    '        MsgBox(g_pathSelector_programName "`nVersion: " g_pathSelector_version "`n`nAuthor: ThioJoe`n`nProject Repository: https://github.com/ThioJoe/AHK-Scripts", "About", "Iconi")\n'
    '    }'
)
new_about = (
    '    static ShowPathSelectorAboutWindow(*) {\n'
    '        aboutText := g_pathSelector_programName\n'
    '            . "`nVersion: v" g_pathSelector_version " (based on upstream v1.8.1.0)"\n'
    '            . "`n`nCredits:"\n'
    '            . "`n• Original Explorer Dialog Path Selector by ThioJoe (MIT)"\n'
    '            . "`n  https://github.com/ThioJoe/ThioJoe-AHK-Scripts"\n'
    '            . "`n• Arke File Manager & Integration API by Koimsurai"\n'
    '            . "`n  https://github.com/Koimsurai/Arke"\n'
    '            . "`n`nFork & Releases:"\n'
    '            . "`nhttps://github.com/alfred1137/ExplorerDialogPathSelector-Arke"\n'
    '        MsgBox(aboutText, "About", "Iconi")\n'
    '    }'
)
text = replace_once(text, old_about, new_about, "About dialog credits and repo")

if text != original:
    TARGET.write_text(text, encoding="utf-8")
    print("Patched Scripts/ExplorerDialogPathSelector.ahk successfully.")
else:
    print("Scripts/ExplorerDialogPathSelector.ahk already up to date.")
