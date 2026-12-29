// Target.swift: what the run harness needs from the outside world, as protocols (S3-M3 T5).
//
// Why protocols: the harness (Runner.swift) must be testable on a Mac without the
// Accessibility grant, and that grant must never be given to a terminal or editor. So every
// contact with the system goes through one of these: the field and its app (TargetField), the
// clipboard, the clock, the system state, and the author. LiveTarget.swift implements them with
// Accessibility, CGEvent and NSPasteboard; FakeTarget.swift with an in-memory field and a
// virtual clock for the dry run. The dry run then writes its record through the very same code
// path as a real run, and check-run judges it like any other record.

import Foundation

/// One key event the harness sends. Every case maps to explicit modifier flags in LiveTarget
/// (T5 safety: never inherit a held modifier).
enum Key: Equatable {
    case text(String)  // a word (or a piece of one), carried as the event's Unicode string
    case backspace
    case left
    case right
    case selectWordRight  // Shift+Option+Right (T8, the probe's `keys` route)
    case command(Character)  // Cmd plus a letter: "a", "c", "v", "z"

    var isCommand: Bool {
        if case .command = self { return true }
        return false
    }

    /// A text event that could do more than type: a line break (it would send a line to a
    /// shell or a message to a channel), Tab (it moves focus), Escape, or another control
    /// character. Every target refuses them; the streams hold none.
    var isControlText: Bool {
        if case .text(let t) = self {
            return t.unicodeScalars.contains { $0.properties.generalCategory == .control }
        }
        return false
    }

    /// A text event no target may send: empty, or longer than Typing.maxUnits.
    var isOversizedText: Bool {
        if case .text(let t) = self { return t.isEmpty || t.utf16.count > Typing.maxUnits }
        return false
    }
}

/// How typed text is cut into key events (author, 2026-12-27: dictation shows a word at a
/// time, never letter by letter).
enum Typing {
    /// UTF-16 units per event at most: VoiceInk's figure (survey, platform topics), and the
    /// length CGEventKeyboardSetUnicodeString is known to carry intact.
    static let maxUnits = 20

    /// One event per word. The spaces before a word travel with it, so a word appended to
    /// text already shown ("Hello" then " world") is one event, never a lone space and then
    /// the word; punctuation joined to a word is part of it. Spaces at the very end form a
    /// last event. A piece longer than maxUnits is cut into several events, never inside a
    /// grapheme cluster; a single cluster over maxUnits stays whole, and the targets refuse it.
    static func events(_ text: String) -> [String] {
        var words: [String] = []
        var current = ""
        var hasWord = false
        for c in text {
            if c == " " && hasWord {
                words.append(current)
                current = ""
                hasWord = false
            }
            current.append(c)
            if c != " " { hasWord = true }
        }
        if !current.isEmpty { words.append(current) }
        var out: [String] = []
        for w in words {
            var piece = ""
            for c in w {
                if !piece.isEmpty && piece.utf16.count + String(c).utf16.count > maxUnits {
                    out.append(piece)
                    piece = ""
                }
                piece.append(c)
            }
            if !piece.isEmpty { out.append(piece) }
        }
        return out
    }
}

/// The frontmost app and the focused element, as written in the record: a bundle id and an
/// element id of the form `<AXRole>:<n>` (n numbers the distinct elements seen in a batch, 1
/// for the element pinned at its first run), so no text the element shows ends up in the id.
struct FocusSnapshot: Equatable {
    let app: String
    let element: String
    var json: [String: Any] { ["frontmost_app": app, "focused_element": element] }
}

/// The focus at a run's start, and why the run cannot use it (nil when it can).
struct FocusCapture {
    let snapshot: FocusSnapshot
    let problem: RunStop?
}

/// What the pinned element is, for the text-field check before any destructive key.
struct FieldInfo {
    let role: String
    let subrole: String
    let hasStringValue: Bool
}

protocol TargetField: AnyObject {
    var appBundleId: String { get }
    var appVersion: String { get }
    var isElectron: Bool { get }

    /// The field's value through Accessibility, or nil when it cannot be read.
    func readValue() -> String?
    /// The selected range in UTF-16 units, or nil when it cannot be read.
    func readSelection() -> NSRange?
    /// The selected text, or nil when it cannot be read (T8).
    func readSelectedText() -> String?
    /// The caret's rectangle in Accessibility's screen coordinates, or nil (T6, the window).
    func caretRect() -> CGRect?
    /// Accessibility writes; 0 on success, else the AXError code (recorded as the result).
    func setSelection(_ range: NSRange) -> Int
    func setSelectedText(_ text: String) -> Int
    /// Post one key event (down and up) to the target app's process; false when refused.
    func post(_ key: Key) -> Bool
    /// Where focus is now, and whether it is the batch's app and pinned element.
    func focus() -> (snapshot: FocusSnapshot, same: Bool)
    /// The focus at a run's start. The first run of a batch pins the focused element; a later
    /// run whose focused element is another one gets a problem, and the batch stops.
    func captureFocus() -> FocusCapture
    /// Role, subrole and whether the value is a string, of the pinned element.
    func fieldInfo() -> FieldInfo
    /// Whether the frontmost app now is one of these bundle ids (the batch's app).
    func frontmostIs(_ bundleIds: [String]) -> Bool
    /// Whether the batch's app names a focused element yet; it is not pinned by this.
    var hasFocusedElement: Bool { get }
    /// Electron's AXManualAccessibility switch; true when the write succeeded.
    func setElectronSwitch() -> Bool
}

protocol Clipboard: AnyObject {
    var changeCount: Int { get }
    /// T1 pass condition 3: a marker with a plain-text and a private type.
    func putMarker(_ marker: String)
    /// Both types still there and equal to the marker.
    func markerKept(_ marker: String) -> Bool
    func readString() -> String?
    /// T6: put `text` on the clipboard for one paste, and return the call that puts back what
    /// was there. That call does nothing when the clipboard has changed since: the author has
    /// copied something, and it is theirs to keep.
    func lend(_ text: String) -> () -> Void
}

protocol Clock: AnyObject {
    func nowMs() -> Double
    func sleepMs(_ ms: Double)
}

/// The system state each record stores (T4: secure input, layout, text settings, trust).
protocol SystemState: AnyObject {
    var secureInputOn: Bool { get }
    var keyboardLayout: String { get }
    var inputSource: String { get }
    var textSubstitution: [String: Any] { get }
    var accessibilityTrusted: Bool { get }
    /// T5: wait until no modifier key is held (the hotkey's keys, typically); false on timeout.
    func waitForNoModifiers(timeoutMs: Double) -> Bool
    /// Told which row starts next; only the dry run's simulated secure input uses it.
    func willStart(_ row: PlanRow)
}

extension SystemState {
    func willStart(_ row: PlanRow) {}
}

/// The author's yes or no; nil when nobody can be asked (the dry run, flag-started batches).
protocol Author: AnyObject {
    func askYesNo(_ question: String) -> String?
}
