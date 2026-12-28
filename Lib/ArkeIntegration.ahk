; Arke File Explorer Integration (Integration API v1 over WM_COPYDATA)
; Spec: https://github.com/Koimsurai/Arke/blob/main/docs/integration.md
#Requires AutoHotkey v2.0

class ArkeIntegration {
    static MAGIC_ARKE := 0x454B5241 ; "ARKE"
    static WM_COPYDATA := 0x4A

    ; Minimal RFC 8259 JSON parser (zero external dependencies) for Arke Integration API replies
    static ParseJson(jsonStr) {
        pos := 1
        len := StrLen(jsonStr)

        SkipWS() {
            while (pos <= len) {
                ch := SubStr(jsonStr, pos, 1)
                if (ch = " " || ch = "`t" || ch = "`r" || ch = "`n")
                    pos++
                else
                    break
            }
        }

        ParseValue() {
            SkipWS()
            if (pos > len)
                throw ValueError("Unexpected end of JSON")
            ch := SubStr(jsonStr, pos, 1)
            if (ch = "{")
                return ParseObject()
            if (ch = "[")
                return ParseArray()
            if (ch = '"')
                return ParseString()
            if (SubStr(jsonStr, pos, 4) == "true") {
                pos += 4
                return true
            }
            if (SubStr(jsonStr, pos, 5) == "false") {
                pos += 5
                return false
            }
            if (SubStr(jsonStr, pos, 4) == "null") {
                pos += 4
                return ""
            }
            if RegExMatch(jsonStr, "A)-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?", &m, pos) {
                pos += m.Len
                return Number(m[0])
            }
            throw ValueError("Unexpected JSON token at position " pos ": " ch)
        }

        ParseString() {
            pos++ ; skip opening quote
            out := ""
            while (pos <= len) {
                ch := SubStr(jsonStr, pos, 1)
                if (ch = '"') {
                    pos++
                    return out
                }
                if (ch = "\") {
                    pos++
                    if (pos > len)
                        throw ValueError("Unterminated escape in JSON string")
                    esc := SubStr(jsonStr, pos, 1)
                    pos++
                    switch esc {
                        case '"', "\", "/": out .= esc
                        case "b": out .= Chr(8)
                        case "f": out .= Chr(12)
                        case "n": out .= "`n"
                        case "r": out .= "`r"
                        case "t": out .= "`t"
                        case "u":
                            hex := SubStr(jsonStr, pos, 4)
                            if !RegExMatch(hex, "^[0-9A-Fa-f]{4}$")
                                throw ValueError("Invalid \u escape in JSON string")
                            code := Integer("0x" hex)
                            pos += 4
                            ; Handle UTF-16 surrogate pairs
                            if (code >= 0xD800 && code <= 0xDBFF && SubStr(jsonStr, pos, 2) == "\u") {
                                lowHex := SubStr(jsonStr, pos + 2, 4)
                                if RegExMatch(lowHex, "^[0-9A-Fa-f]{4}$") {
                                    low := Integer("0x" lowHex)
                                    if (low >= 0xDC00 && low <= 0xDFFF) {
                                        code := 0x10000 + ((code - 0xD800) << 10) + (low - 0xDC00)
                                        pos += 6
                                    }
                                }
                            }
                            out .= Chr(code)
                        default:
                            out .= esc
                    }
                } else {
                    out .= ch
                    pos++
                }
            }
            throw ValueError("Unterminated JSON string")
        }

        ParseArray() {
            pos++ ; skip '['
            arr := []
            SkipWS()
            if (pos <= len && SubStr(jsonStr, pos, 1) = "]") {
                pos++
                return arr
            }
            loop {
                arr.Push(ParseValue())
                SkipWS()
                if (pos > len)
                    throw ValueError("Unterminated JSON array")
                ch := SubStr(jsonStr, pos, 1)
                if (ch = "]") {
                    pos++
                    return arr
                }
                if (ch != ",")
                    throw ValueError("Expected ',' or ']' in JSON array at position " pos)
                pos++
            }
        }

        ParseObject() {
            pos++ ; skip '{'
            obj := Map()
            SkipWS()
            if (pos <= len && SubStr(jsonStr, pos, 1) = "}") {
                pos++
                return obj
            }
            loop {
                SkipWS()
                if (pos > len || SubStr(jsonStr, pos, 1) != '"')
                    throw ValueError("Expected string key in JSON object at position " pos)
                key := ParseString()
                SkipWS()
                if (pos > len || SubStr(jsonStr, pos, 1) != ":")
                    throw ValueError("Expected ':' in JSON object at position " pos)
                pos++
                obj[key] := ParseValue()
                SkipWS()
                if (pos > len)
                    throw ValueError("Unterminated JSON object")
                ch := SubStr(jsonStr, pos, 1)
                if (ch = "}") {
                    pos++
                    return obj
                }
                if (ch != ",")
                    throw ValueError("Expected ',' or '}' in JSON object at position " pos)
                pos++
            }
        }

        return ParseValue()
    }

    ; Escape a string for safe embedding in a JSON string literal
    static JsonEscape(str) {
        str := StrReplace(str, "\", "\\")
        str := StrReplace(str, '"', '\"')
        str := StrReplace(str, "`b", "\b")
        str := StrReplace(str, "`f", "\f")
        str := StrReplace(str, "`n", "\n")
        str := StrReplace(str, "`r", "\r")
        str := StrReplace(str, "`t", "\t")
        return str
    }

    ; Normalize a Windows path key for deduplication (strip trailing backslash except drive roots like C:\)
    static NormalizePathKey(path) {
        norm := StrLower(path)
        if (StrLen(norm) > 3 && SubStr(norm, -1) = "\")
            norm := SubStr(norm, 1, -1)
        return norm
    }

    ; Returns true if an Arke window exists or arke.exe is running (including in system tray)
    static IsRunning() {
        return !!(WinExist("ahk_class ArkeWindow") || ProcessExist("arke.exe"))
    }

    ; Send a JSON request to an Arke window via WM_COPYDATA and return the UTF-8 JSON reply
    static Ask(hwnd, request) {
        ; Allow normal-integrity Arke to send its WM_COPYDATA reply back when this script runs with UIAccess
        static filterSet := false
        if !filterSet {
            DllCall("User32\ChangeWindowMessageFilterEx", "Ptr", A_ScriptHwnd, "UInt", ArkeIntegration.WM_COPYDATA, "UInt", 1, "Ptr", 0)
            filterSet := true
        }

        replyText := ""
        replyHandler(wParam, lParam, msg, msgHwnd) {
            if NumGet(lParam, 0, "UPtr") != ArkeIntegration.MAGIC_ARKE
                return
            size := NumGet(lParam, A_PtrSize, "UInt")
            if (size > 0)
                replyText := StrGet(NumGet(lParam, A_PtrSize * 2, "Ptr"), size, "UTF-8")
            return true
        }

        size := StrPut(request, "UTF-8") - 1
        data := Buffer(size + 1)
        StrPut(request, data, "UTF-8")

        cds := Buffer(A_PtrSize * 3, 0)
        NumPut("UPtr", ArkeIntegration.MAGIC_ARKE, cds, 0)
        NumPut("UInt", size, cds, A_PtrSize)
        NumPut("Ptr", data.Ptr, cds, A_PtrSize * 2)

        OnMessage(ArkeIntegration.WM_COPYDATA, replyHandler)
        try {
            ; SMTO_ABORTIFHUNG (0x2), 1500 ms timeout so a busy window never stalls the menu
            DllCall("User32\SendMessageTimeoutW", "Ptr", hwnd, "UInt", ArkeIntegration.WM_COPYDATA, "Ptr", A_ScriptHwnd
                , "Ptr", cds.Ptr, "UInt", 0x2, "UInt", 1500, "Ptr*", &result := 0)
        } finally {
            OnMessage(ArkeIntegration.WM_COPYDATA, replyHandler, 0)
        }
        return replyText
    }

    ; Send a JSON request to the first responsive Arke window in Z-order
    static AskAny(request) {
        for hwnd in WinGetList("ahk_class ArkeWindow") {
            reply := ArkeIntegration.Ask(hwnd, request)
            if (reply != "")
                return reply
        }
        return ""
    }

    ; Open a folder path in Arke (WM_COPYDATA new tab if a window is open, running arke.exe if in tray, else shell Run())
    static OpenPath(path, newTab := true) {
        escaped := ArkeIntegration.JsonEscape(path)
        req := '{"v":1,"cmd":"open","path":"' escaped '","new_tab":' (newTab ? "true" : "false") '}'
        reply := ArkeIntegration.AskAny(req)
        if (reply != "") {
            try {
                parsed := ArkeIntegration.ParseJson(reply)
                if (IsObject(parsed) && (parsed is Map) && parsed.Has("ok") && parsed["ok"])
                    return
            } catch as err {
                OutputDebug("`nError parsing Arke open reply JSON: " err.Message)
            }
        }
        if (ProcessExist("arke.exe")) {
            try {
                arkeExe := ProcessGetPath("arke.exe")
                if (arkeExe != "") {
                    Run('"' arkeExe '" "' path '"')
                    return
                }
            }
        }
        Run('"' path '"')
    }

    ; Get open folder paths from all running Arke windows (ordered front-to-back by Arke)
    static GetPaths() {
        raw := ArkeIntegration.AskAny('{"v":1,"cmd":"state","selection":false}')
        if (raw = "")
            return []

        try {
            state := ArkeIntegration.ParseJson(raw)
        } catch as err {
            OutputDebug("`nError parsing Arke state JSON: " err.Message)
            return []
        }

        arkeWindows := []
        if (!IsObject(state) || !(state is Map) || !state.Has("windows"))
            return arkeWindows

        for w in state["windows"] {
            if (!w.Has("tabs"))
                continue

            winPaths := []
            seen := Map() ; Avoid duplicate paths if split panes or tabs show the same folder

            for t in w["tabs"] {
                if (!t.Has("panes"))
                    continue
                isTabActive := t.Has("active") && t["active"]
                ; Since Arke 0.15, tabs-on-top split view marks the visible tab on the other side with "beside": true
                isTabBeside := t.Has("beside") && t["beside"]

                for p in t["panes"] {
                    if (!p.Has("location"))
                        continue
                    loc := p["location"]
                    if (!loc.Has("kind") || loc["kind"] != "folder" || !loc.Has("path") || loc["path"] = "")
                        continue

                    folderPath := loc["path"]
                    isActive := isTabActive && p.Has("active") && p["active"]
                    isBeside := isTabBeside && p.Has("active") && p["active"]

                    key := ArkeIntegration.NormalizePathKey(folderPath)
                    if (seen.Has(key)) {
                        if (isActive)
                            seen[key].IsActive := true
                        if (isBeside)
                            seen[key].IsBeside := true
                        continue
                    }

                    entry := { Path: folderPath, IsActive: isActive, IsBeside: isBeside }
                    seen[key] := entry
                    winPaths.Push(entry)
                }
            }

            if (winPaths.Length > 0)
                arkeWindows.Push(winPaths)
        }
        return arkeWindows
    }
}
