// LiveTarget.swift: the real field, clipboard, clock and system state (S3-M3 T5).
//
// Why these choices (results/S3-M3_text-entry/survey.md, platform topics):
// - Key events carry their text in the event's Unicode string (CGEventKeyboardSetUnicodeString),
//   one word per event (Typing.events in Target.swift: a word with the spaces before it, at
//   most 20 UTF-16 units, never a split grapheme cluster), so the keyboard layout cannot change
//   what is typed and a word appears at once, as dictation shows it (author, 2026-12-27). The
//   virtual key code is space for an event of one space and 0 for every other event, whole
//   words included; 0 is the ANSI A position, so an app that reads the key code instead of the
//   string would type "a" per word (a wrong final read-back, not something that goes
//   unnoticed).
// - Every event is created from a private event source and gets its modifier flags set
//   explicitly, so a key the author still holds can never turn a typed letter into a shortcut
//   (T5 safety). Events are posted to the target app's process (CGEventPostToPid), never to
//   the whole session, so a focus change cannot send them elsewhere. Line breaks, Tab, Escape
//   and other control characters are refused, and so are an empty or over-long text event and
//   a Cmd letter without a known key.
// - The field is pinned per batch: the element focused at the first run's start. A later run
//   that starts on another element stops the batch, as does any action while another element
//   has focus. It is read through kAXValueAttribute and written through
//   kAXSelectedTextRangeAttribute and kAXSelectedTextAttribute (method `ax`).
// - An Electron app builds its Accessibility tree only when asked: setting AXManualAccessibility
//   on the app element asks it (Electron's own documentation, survey). The switch stays on
//   until that app quits.
// - The clipboard marker has a plain-text type and a private type (T1 pass condition 3). The
//   author's clipboard is not saved or put back: the marker replaces it, or the field's text
//   where the harness reads by copy.
// - The Text Input Sources calls are made on the main thread, as that API requires.
//
// Nothing here prompts for or grants a permission; the menu offers the system prompt only when
// the author chooses it.

import AppKit
import ApplicationServices
import Carbon

final class LiveTarget: TargetField {
    let pid: pid_t
    let appBundleId: String
    let appVersion: String
    let isElectron: Bool
    private let source = CGEventSource(stateID: .privateState)
    private let systemWide = AXUIElementCreateSystemWide()
    private var element: AXUIElement?  // the batch's pinned element, from its first run
    // Element ids are numbered once per batch (this object lives for one batch), so the same
    // element keeps its id across the batch's records.
    private var seen: [(AXUIElement, String)] = []

    init(app: NSRunningApplication) {
        pid = app.processIdentifier
        appBundleId = bundleIdentifier(app.bundleIdentifier)
        let info = app.bundleURL.flatMap { Bundle(url: $0)?.infoDictionary }
        appVersion = identifier(info?["CFBundleShortVersionString"] as? String ?? "unknown")
        let electron = app.bundleURL?.appendingPathComponent(
            "Contents/Frameworks/Electron Framework.framework")
        isElectron = electron.map { FileManager.default.fileExists(atPath: $0.path) } ?? false
        // A field that hangs must not hang the run: a slow answer counts as no answer.
        AXUIElementSetMessagingTimeout(systemWide, 0.25)
    }

    private func focusedElement() -> AXUIElement? {
        var value: CFTypeRef?
        guard
            AXUIElementCopyAttributeValue(
                systemWide, kAXFocusedUIElementAttribute as CFString, &value) == .success,
            let v = value, CFGetTypeID(v) == AXUIElementGetTypeID()
        else { return nil }
        return (v as! AXUIElement)
    }

    /// `<AXRole>:<n>`: the role says what kind of element it is, n which one, without text.
    private func elementId(_ el: AXUIElement?) -> String {
        guard let el = el else { return "none:0" }
        if let hit = seen.first(where: { CFEqual($0.0, el) }) { return hit.1 }
        var role: CFTypeRef?
        AXUIElementCopyAttributeValue(el, kAXRoleAttribute as CFString, &role)
        let id = identifier(role as? String ?? "AXUnknown") + ":\(seen.count + 1)"
        seen.append((el, id))
        return id
    }

    private var frontmost: NSRunningApplication? { NSWorkspace.shared.frontmostApplication }

    func captureFocus() -> FocusCapture {
        let front = frontmost
        let el = focusedElement()
        let snap = FocusSnapshot(app: bundleIdentifier(front?.bundleIdentifier), element: elementId(el))
        guard front?.processIdentifier == pid, let e = el else {
            return FocusCapture(snapshot: snap, problem: .focus)
        }
        var elPid: pid_t = 0
        guard AXUIElementGetPid(e, &elPid) == .success, elPid == pid else {
            return FocusCapture(snapshot: snap, problem: .focus)
        }
        if let pinned = element {
            // T5: one field per batch; a run that starts elsewhere stops the batch.
            if !CFEqual(pinned, e) { return FocusCapture(snapshot: snap, problem: .focus) }
        } else {
            AXUIElementSetMessagingTimeout(e, 0.25)
            element = e
        }
        return FocusCapture(snapshot: snap, problem: nil)
    }

    var hasFocusedElement: Bool {
        var elPid: pid_t = 0
        guard let el = focusedElement() else { return false }
        return AXUIElementGetPid(el, &elPid) == .success && elPid == pid
    }

    func focus() -> (snapshot: FocusSnapshot, same: Bool) {
        let front = frontmost
        let el = focusedElement()
        let snap = FocusSnapshot(app: bundleIdentifier(front?.bundleIdentifier), element: elementId(el))
        var same = front?.processIdentifier == pid
        if let a = el, let b = element { same = same && CFEqual(a, b) } else { same = false }
        return (snap, same)
    }

    func fieldInfo() -> FieldInfo {
        guard let el = element else { return FieldInfo(role: "none", subrole: "", hasStringValue: false) }
        func attr(_ name: String) -> CFTypeRef? {
            var v: CFTypeRef?
            return AXUIElementCopyAttributeValue(el, name as CFString, &v) == .success ? v : nil
        }
        return FieldInfo(
            role: attr(kAXRoleAttribute) as? String ?? "AXUnknown",
            subrole: attr(kAXSubroleAttribute) as? String ?? "",
            hasStringValue: attr(kAXValueAttribute) is String)
    }

    func frontmostIs(_ bundleIds: [String]) -> Bool {
        guard let f = frontmost else { return false }
        return f.processIdentifier == pid && bundleIds.contains(f.bundleIdentifier ?? "")
    }

    func readValue() -> String? {
        guard let el = element else { return nil }
        var value: CFTypeRef?
        guard AXUIElementCopyAttributeValue(el, kAXValueAttribute as CFString, &value) == .success
        else { return nil }
        return value as? String
    }

    func readSelection() -> NSRange? {
        guard let el = element else { return nil }
        var value: CFTypeRef?
        guard
            AXUIElementCopyAttributeValue(
                el, kAXSelectedTextRangeAttribute as CFString, &value) == .success,
            let v = value, CFGetTypeID(v) == AXValueGetTypeID()
        else { return nil }
        var range = CFRange()
        guard AXValueGetValue(v as! AXValue, .cfRange, &range) else { return nil }
        return NSRange(location: range.location, length: range.length)
    }

    func readSelectedText() -> String? {
        guard let el = element else { return nil }
        var value: CFTypeRef?
        guard
            AXUIElementCopyAttributeValue(el, kAXSelectedTextAttribute as CFString, &value)
                == .success
        else { return nil }
        return value as? String
    }

    private func bounds(_ location: Int, _ length: Int) -> CGRect? {
        guard let el = element, location >= 0 else { return nil }
        var cf = CFRange(location: location, length: length)
        var value: CFTypeRef?
        var rect = CGRect.zero
        guard let range = AXValueCreate(.cfRange, &cf),
            AXUIElementCopyParameterizedAttributeValue(
                el, kAXBoundsForRangeParameterizedAttribute as CFString, range, &value) == .success,
            let v = value, CFGetTypeID(v) == AXValueGetTypeID(),
            AXValueGetValue(v as! AXValue, .cgRect, &rect), rect.height > 0
        else { return nil }
        return rect
    }

    func caretRect() -> CGRect? {
        guard let sel = readSelection() else { return nil }
        if let r = bounds(sel.location, 0) { return r }
        // Some apps give no rectangle for an empty range: take the character before the caret.
        return bounds(sel.location - 1, 1).map {
            CGRect(x: $0.maxX, y: $0.minY, width: 0, height: $0.height)
        }
    }

    func setSelection(_ range: NSRange) -> Int {
        guard let el = element else { return Int(AXError.invalidUIElement.rawValue) }
        var cf = CFRange(location: range.location, length: range.length)
        guard let v = AXValueCreate(.cfRange, &cf) else { return Int(AXError.failure.rawValue) }
        return Int(
            AXUIElementSetAttributeValue(el, kAXSelectedTextRangeAttribute as CFString, v).rawValue)
    }

    func setSelectedText(_ text: String) -> Int {
        guard let el = element else { return Int(AXError.invalidUIElement.rawValue) }
        return Int(
            AXUIElementSetAttributeValue(
                el, kAXSelectedTextAttribute as CFString, text as CFString
            ).rawValue)
    }

    func post(_ key: Key) -> Bool {
        if key.isControlText || key.isOversizedText { return false }
        // Arrow keys carry the function and numeric-pad flags, as from a real keyboard; all
        // other events carry exactly the flags named here and nothing else.
        let arrow: CGEventFlags = [.maskSecondaryFn, .maskNumericPad]
        switch key {
        case .text(let t):
            send(t == " " ? CGKeyCode(kVK_Space) : 0, [], t)
        case .backspace:
            send(CGKeyCode(kVK_Delete), [], nil)
        case .left:
            send(CGKeyCode(kVK_LeftArrow), arrow, nil)
        case .right:
            send(CGKeyCode(kVK_RightArrow), arrow, nil)
        case .selectWordRight:
            send(CGKeyCode(kVK_RightArrow), arrow.union([.maskShift, .maskAlternate]), nil)
        case .command(let c):
            // ANSI positions; T1's standard runs use the U.S. or ABC layout (recorded). A
            // letter without a key here sends nothing: a guessed key could be another command.
            let codes: [Character: Int] = [
                "a": kVK_ANSI_A, "c": kVK_ANSI_C, "v": kVK_ANSI_V, "z": kVK_ANSI_Z,
            ]
            guard let code = codes[c] else { return false }
            // No Unicode string: with one, TextEdit ignored the shortcut (tried 2026-12-27).
            send(CGKeyCode(code), .maskCommand, nil)
        }
        return true
    }

    private func send(_ code: CGKeyCode, _ flags: CGEventFlags, _ text: String?) {
        for down in [true, false] {
            guard let e = CGEvent(keyboardEventSource: source, virtualKey: code, keyDown: down)
            else { continue }
            e.flags = flags
            if let t = text {
                let units = Array(t.utf16)
                e.keyboardSetUnicodeString(stringLength: units.count, unicodeString: units)
            }
            e.postToPid(pid)
        }
    }

    func setElectronSwitch() -> Bool {
        let app = AXUIElementCreateApplication(pid)
        return AXUIElementSetAttributeValue(
            app, "AXManualAccessibility" as CFString, kCFBooleanTrue) == .success
    }
}

final class LiveClipboard: Clipboard {
    private let pb = NSPasteboard.general
    static let privateType = NSPasteboard.PasteboardType("org.example.textentry.marker")

    var changeCount: Int { pb.changeCount }

    func putMarker(_ marker: String) {
        pb.clearContents()
        let item = NSPasteboardItem()
        item.setString(marker, forType: .string)
        item.setString(marker, forType: Self.privateType)
        pb.writeObjects([item])
    }

    func markerKept(_ marker: String) -> Bool {
        pb.string(forType: .string) == marker && pb.string(forType: Self.privateType) == marker
    }

    func readString() -> String? { pb.string(forType: .string) }

    func lend(_ text: String) -> () -> Void {
        let saved = (pb.pasteboardItems ?? []).map { item in
            item.types.compactMap { t in item.data(forType: t).map { (t, $0) } }
        }
        pb.clearContents()
        let item = NSPasteboardItem()
        item.setString(text, forType: .string)
        // nspasteboard.org: clipboard managers skip an item marked with these.
        for t in ["org.nspasteboard.TransientType", "org.nspasteboard.ConcealedType"] {
            item.setString("", forType: NSPasteboard.PasteboardType(t))
        }
        pb.writeObjects([item])
        let count = pb.changeCount
        return { [pb] in
            guard pb.changeCount == count else { return }
            pb.clearContents()
            let items = saved.map { types in
                let item = NSPasteboardItem()
                for (t, data) in types { item.setData(data, forType: t) }
                return item
            }
            if !items.isEmpty { pb.writeObjects(items) }
        }
    }
}

final class RealClock: Clock {
    func nowMs() -> Double { Double(DispatchTime.now().uptimeNanoseconds) / 1_000_000 }
    func sleepMs(_ ms: Double) {
        if ms > 0 { usleep(useconds_t(ms * 1000)) }
    }
}

/// The body on the main thread: the Text Input Sources API must be called there, and the
/// batch runs on its own thread. The main thread never waits for the batch thread, so this
/// cannot deadlock.
func onMain<T>(_ body: () -> T) -> T {
    Thread.isMainThread ? body() : DispatchQueue.main.sync(execute: body)
}

final class LiveSystem: SystemState {
    var secureInputOn: Bool { onMain { IsSecureEventInputEnabled() } }

    private static func sourceId(_ src: TISInputSource?) -> String {
        guard let s = src, let p = TISGetInputSourceProperty(s, kTISPropertyInputSourceID) else {
            return "unknown"
        }
        return identifier(Unmanaged<CFString>.fromOpaque(p).takeUnretainedValue() as String)
    }

    var keyboardLayout: String {
        onMain { Self.sourceId(TISCopyCurrentKeyboardLayoutInputSource()?.takeRetainedValue()) }
    }

    var inputSource: String {
        onMain { Self.sourceId(TISCopyCurrentKeyboardInputSource()?.takeRetainedValue()) }
    }

    /// The global text settings (T4: switches and counts only, never the replacements' text).
    /// Null means the key is not set, so the system default applies.
    var textSubstitution: [String: Any] {
        let keys = [
            "NSAutomaticSpellingCorrectionEnabled", "NSAutomaticCapitalizationEnabled",
            "NSAutomaticPeriodSubstitutionEnabled", "NSAutomaticQuoteSubstitutionEnabled",
            "NSAutomaticDashSubstitutionEnabled", "NSAutomaticTextCompletionEnabled",
            "NSAutomaticInlinePredictionEnabled", "WebAutomaticSpellingCorrectionEnabled",
        ]
        var out: [String: Any] = [:]
        for k in keys {
            let v = CFPreferencesCopyAppValue(k as CFString, kCFPreferencesAnyApplication)
            if let n = v as? NSNumber {
                out[k] = CFGetTypeID(n) == CFBooleanGetTypeID() ? (n.boolValue as Any) : n.intValue
            } else {
                out[k] = NSNull()
            }
        }
        let items = CFPreferencesCopyAppValue(
            "NSUserDictionaryReplacementItems" as CFString, kCFPreferencesAnyApplication)
        out["NSUserDictionaryReplacementItems_count"] = (items as? [Any])?.count ?? NSNull()
        return out
    }

    var accessibilityTrusted: Bool { AXIsProcessTrusted() }

    func waitForNoModifiers(timeoutMs: Double) -> Bool {
        let held: CGEventFlags = [.maskCommand, .maskShift, .maskAlternate, .maskControl]
        let clock = RealClock()
        let end = clock.nowMs() + timeoutMs
        while clock.nowMs() < end {
            if CGEventSource.flagsState(.combinedSessionState).intersection(held).isEmpty {
                return true
            }
            clock.sleepMs(20)
        }
        return false
    }
}
