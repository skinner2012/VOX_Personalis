// FakeTarget.swift: an in-memory field, clipboard and clock for the dry run (S3-M3 T5).
//
// Why: the Mac mini where the prototype is built has no Accessibility grant for the tools
// Claude runs, and must not get one (T5). The dry run (`--dry-run`) plays the plan against
// this fake through the same Runner, RunContext and record writer as a live run, so the
// harness, the ways and the record format are tested end to end, and check-run judges the
// records like any other. It says nothing about real apps: that is what the smoke runs are for.
//
// The fake behaves like a plain AppKit text view where the harness relies on it: a text event
// inserts its whole string, replacing the selection; Delete removes the selection or one
// character before the caret; the arrows collapse a selection or move one character, and
// Shift+Option+Right selects to the end of the next word; Cmd+A,
// Cmd+C, Cmd+V and Cmd+Z do what the menu items do; consecutive typing (or consecutive deletes) is one
// undo group, as AppKit coalesces it. A dry-run record is marked by its app bundle id,
// org.example.textentry.fakefield.
//
// Test switches (Options.swift): the field can be a text field (`text`), a text area without
// Accessibility text that still copies (`copyonly`) or that does not (`unreadable`), a text
// field whose selection cannot be read (`noselection`), one that accepts a selection and
// ignores it (`stuckselection`), one that gives no value while it is empty, as Notes does
// (`emptyhidden`), one whose text starts selected and that reports a selection change late
// (`lateselection`), one that handles the left arrow late and loses it when something else
// arrives first (`latecaret`), one that ignores Shift+Option+Right (`noword`), one like
// Slack's message field (`electron`: it reads as one line break while it is empty, says yes to
// an Accessibility text write and ignores it, and names no focused element at first, then
// another one), one that reads as its grey hint while it is empty (`hint`),
// one that shows the last text event some reads late (`latetext`), or a list
// (`list`). It can hold text before the first run, with the caret anywhere in it, and its undo can merge a whole run with
// the last edit made before it. Every event and Accessibility write the fake receives is
// traced, with the count after a fault, and main.swift writes the trace and the text left in
// the fake next to the records, so a test can check that nothing was sent after a stop and
// that the text is as it was.

import Foundation

final class VirtualClock: Clock {
    private var now = 0.0
    func nowMs() -> Double { now }
    // Time moves only when someone waits, so a dry run of a 22 s stream takes milliseconds.
    func sleepMs(_ ms: Double) { now += max(ms, 0.01) }
}

final class FakeClipboard: Clipboard {
    private var plain: String?
    private var privateMarker: String?
    private(set) var changeCount = 0
    /// Dry-run fault injection: called with the count of texts lent for a paste.
    var onLend: ((Int) -> Void)?
    private var lends = 0

    func putMarker(_ marker: String) {
        plain = marker
        privateMarker = marker
        changeCount += 1
    }

    func copy(_ text: String) {
        plain = text
        privateMarker = nil
        changeCount += 1
    }

    func lend(_ text: String) -> () -> Void {
        let saved = (plain, privateMarker)
        copy(text)
        let count = changeCount
        lends += 1
        onLend?(lends)
        return { [unowned self] in
            guard self.changeCount == count else { return }
            (self.plain, self.privateMarker) = saved
            self.changeCount += 1
        }
    }

    func markerKept(_ marker: String) -> Bool { plain == marker && privateMarker == marker }
    func readString() -> String? { plain }
}

/// What kind of element the fake is (--dry-run-field).
enum FakeFieldMode: String {
    case text, copyonly, unreadable, noselection, stuckselection, emptyhidden, lateselection, latecaret,
        noword, electron, hint, latetext, list
}

final class FakeField: TargetField {
    let appBundleId = "org.example.textentry.fakefield"
    let appVersion = "1"
    var isElectron: Bool { mode == .electron }
    let mode: FakeFieldMode
    private let clipboard: FakeClipboard
    private var text = NSMutableString()
    private var sel = NSRange(location: 0, length: 0)
    private var undoStack: [(String, NSRange)] = []
    private var lastKind = ""
    /// lateselection: the selection still reported, and for how many more reads.
    private var stale: (range: NSRange, reads: Int)?
    /// latecaret: the left arrows not handled yet, and after how many more reads they are.
    private var late = (lefts: 0, reads: 0)
    /// latetext: the text event not handled yet, and after how many more reads it is.
    private var lateText: (text: String, reads: Int)?
    private func handleLateText() {
        guard let l = lateText else { return }
        lateText = nil
        if lastKind != "type" { pushUndo() }
        replaceSelection(with: l.text)
        lastKind = "type"
    }
    private let undoMerges: Bool
    /// Dry-run fault injection (--dry-run-fault): called with the count of key events posted.
    var onPost: ((Int) -> Void)?
    private var posts = 0
    /// Set by a fault: from then on focus is in another app, as if the author had clicked away.
    var focusLost = false
    /// Every event and write received, by kind only (no text), and the count when a fault
    /// fired; main.swift writes them to dryrun_trace_<app>.json.
    private(set) var trace: [String] = []
    var faultAt: Int?

    /// `caret` is in UTF-16 units, the end by default. `mergedUndo` is the content before the
    /// last edit made before the run: undo then takes that edit back together with the run's,
    /// as an editor that groups edits by time can.
    init(
        clipboard: FakeClipboard, mode: FakeFieldMode, content: String, caret: Int?,
        mergedUndo: String?
    ) {
        self.clipboard = clipboard
        self.mode = mode
        text = NSMutableString(string: content)
        sel = NSRange(location: caret ?? text.length, length: 0)
        if mode == .lateselection { sel = NSRange(location: 0, length: text.length) }
        undoMerges = mergedUndo != nil
        // The field's own history: it must survive a run (the undo walk stops before it).
        let start = NSRange(location: 0, length: 0)
        if !content.isEmpty { undoStack.append(("", start)) }
        if let m = mergedUndo { undoStack.append((m, start)) }
    }

    var traceJSON: [String: Any] {
        let after = faultAt.map { trace.count - $0 }
        return [
            "field_mode": mode.rawValue, "received": trace,
            "fault_at": faultAt.map { $0 as Any } ?? NSNull(),
            "received_after_fault": after.map { $0 as Any } ?? NSNull(),
            "final_text": text as String,
        ]
    }

    private var role: String {
        switch mode {
        case .text, .noselection, .stuckselection, .lateselection, .latecaret, .latetext, .noword:
            return "AXTextField"
        case .copyonly, .unreadable, .emptyhidden, .electron, .hint: return "AXTextArea"
        case .list: return "AXList"
        }
    }

    private var snapshot: FocusSnapshot { FocusSnapshot(app: appBundleId, element: "\(role):1") }
    private var away: FocusSnapshot {
        FocusSnapshot(app: "org.example.textentry.otherapp", element: "AXTextField:2")
    }

    /// electron: how often focus has been asked for; at first the answer is no element, then
    /// one that is not the field.
    private var asks = 0
    private var early: FocusSnapshot? {
        guard mode == .electron else { return nil }
        asks += 1
        if asks > 15 { return nil }
        return FocusSnapshot(app: appBundleId, element: asks > 10 ? "AXGroup:3" : "none:0")
    }
    func captureFocus() -> FocusCapture {
        if let e = early { return FocusCapture(snapshot: e, problem: .focus) }
        return focusLost ? FocusCapture(snapshot: away, problem: .focus)
            : FocusCapture(snapshot: snapshot, problem: nil)
    }
    func focus() -> (snapshot: FocusSnapshot, same: Bool) {
        if let e = early { return (e, false) }
        return focusLost ? (away, false) : (snapshot, true)
    }
    func fieldInfo() -> FieldInfo {
        FieldInfo(role: role, subrole: "", hasStringValue: readValue() != nil)
    }
    func frontmostIs(_ bundleIds: [String]) -> Bool { true }
    func setElectronSwitch() -> Bool { mode == .electron }

    func readValue() -> String? {
        if let l = lateText {
            lateText = (l.text, l.reads - 1)
            if l.reads == 1 { handleLateText() }
        }
        if mode == .emptyhidden { return text.length > 0 ? text as String : nil }
        if mode == .electron { return text.length > 0 ? text as String : "\n" }
        if mode == .hint { return text.length > 0 ? text as String : Self.hint }
        return [.text, .noselection, .stuckselection, .lateselection, .latecaret, .latetext, .noword].contains(mode)
            ? text as String : nil
    }
    /// Claude Code's input in VS Code, which also gives the caret at the hint's end (2026-12-28).
    static let hint = "⌘ Esc to focus or unfocus Claude"
    func readSelection() -> NSRange? {
        if mode == .hint && text.length == 0 {
            return NSRange(location: (Self.hint as NSString).length, length: 0)
        }
        if let s = stale {
            stale = s.reads > 1 ? (s.range, s.reads - 1) : nil
            return s.range
        }
        if late.lefts > 0 {
            late.reads -= 1
            if late.reads == 0 {
                sel.location -= late.lefts
                late.lefts = 0
            }
        }
        return [.text, .stuckselection, .emptyhidden, .lateselection, .latecaret, .latetext, .noword, .electron, .hint]
            .contains(mode) ? sel : nil
    }

    func readSelectedText() -> String? {
        readValue() == nil ? nil : readSelection().map { text.substring(with: $0) }
    }

    /// Any rectangle will do: the tests only check which source the record names.
    func caretRect() -> CGRect? {
        readSelection() == nil ? nil : CGRect(x: 100, y: 200, width: 0, height: 16)
    }

    /// Composing text (T7), as an AppKit view keeps it: one marked range, replaced by the next
    /// composing text or by what is committed. A composition is one undo step.
    private var marked: NSRange?

    func compose(_ s: String) {
        received("ime_mark")
        if let m = marked { sel = m } else { pushUndo() }
        let at = sel.location
        replaceSelection(with: s)
        marked = s.isEmpty ? nil : NSRange(location: at, length: (s as NSString).length)
        lastKind = "ime"
    }

    func commit(_ s: String, over range: NSRange?) {
        received(range == nil ? "ime_commit" : "ime_replace")
        if let r = range {
            pushUndo()
            sel = r
        } else if let m = marked {
            sel = m
        } else {
            pushUndo()
        }
        replaceSelection(with: s)
        marked = nil
        lastKind = "ime"
    }

    /// The count of everything received so far: the fault hook's index.
    private func received(_ kind: String) {
        if kind != "left" { late.lefts = 0 }
        if kind == "text" { handleLateText() }
        trace.append(kind)
        posts += 1
        onPost?(posts)
    }

    func setSelection(_ range: NSRange) -> Int {
        received("ax_set_selection")
        if mode == .stuckselection { return 0 }  // says yes, does nothing
        // kAXErrorAttributeUnsupported
        guard [.text, .emptyhidden, .lateselection, .latecaret, .latetext, .noword, .electron, .hint].contains(mode) else { return -25205 }
        // kAXErrorIllegalArgument, as a real field answers a range outside its text.
        guard range.location >= 0, NSMaxRange(range) <= text.length else { return -25201 }
        sel = range
        lastKind = "select"
        return 0
    }

    func setSelectedText(_ s: String) -> Int {
        received("ax_set_text")
        if mode == .electron { return 0 }  // Slack says yes and does nothing (2026-12-28)
        guard [.text, .emptyhidden, .lateselection, .latecaret, .latetext, .noword].contains(mode) else { return -25205 }
        pushUndo()
        replaceSelection(with: s)
        lastKind = "ax"
        return 0
    }

    private func pushUndo() {
        if !undoMerges { undoStack.append((text as String, sel)) }
    }

    private func replaceSelection(with s: String) {
        text.replaceCharacters(in: sel, with: s)
        sel = NSRange(location: sel.location + (s as NSString).length, length: 0)
    }

    func post(_ key: Key) -> Bool {
        // The same refusals as LiveTarget.post, so the dry run shows them.
        if key.isControlText || key.isOversizedText { return false }
        if case .command(let c) = key, !"acvz".contains(c) { return false }
        switch key {
        case .text: received("text")
        case .backspace: received("backspace")
        case .left: received("left")
        case .right: received("right")
        case .selectWordRight: received("select_word_right")
        case .command(let c): received("cmd_\(c)")
        }
        switch key {
        case .text(let t):
            if mode == .latetext {
                lateText = (t, 20)
                break
            }
            // A multi-character event inserts its whole string at once, as AppKit's insertText
            // does; consecutive typing stays one undo group.
            if lastKind != "type" { pushUndo() }
            replaceSelection(with: t)
            lastKind = "type"
        case .backspace:
            if lastKind != "delete" { pushUndo() }
            if sel.length > 0 {
                replaceSelection(with: "")
            } else if sel.location > 0 {
                let r = text.rangeOfComposedCharacterSequence(at: sel.location - 1)
                text.deleteCharacters(in: r)
                sel = NSRange(location: r.location, length: 0)
            }
            lastKind = "delete"
        case .left:
            if mode == .latecaret {
                late = (late.lefts + 1, 3)
            } else if sel.length > 0 {
                sel.length = 0
            } else if sel.location > 0 {
                sel.location = text.rangeOfComposedCharacterSequence(at: sel.location - 1).location
            }
            lastKind = "move"
        case .right:
            if sel.length > 0 {
                if mode == .lateselection { stale = (sel, 3) }
                sel = NSRange(location: NSMaxRange(sel), length: 0)
            } else if sel.location < text.length {
                sel.location = NSMaxRange(text.rangeOfComposedCharacterSequence(at: sel.location))
            }
            lastKind = "move"
        case .selectWordRight where mode == .noword:
            break
        case .selectWordRight:
            var end = NSMaxRange(sel)
            func inWord() -> Bool {
                Character(text.substring(with: NSRange(location: end, length: 1))).isLetter
            }
            while end < text.length, !inWord() { end += 1 }
            while end < text.length, inWord() { end += 1 }
            sel.length = end - sel.location
            lastKind = "move"
        case .command("a"):
            sel = NSRange(location: 0, length: text.length)
            lastKind = "move"
        case .command("c"):
            // An empty selection copies nothing, as in AppKit (the menu item is disabled).
            if sel.length > 0 && mode != .unreadable {
                clipboard.copy(text.substring(with: sel))
            }
        case .command("v"):
            pushUndo()
            replaceSelection(with: clipboard.readString() ?? "")
            lastKind = "paste"
        case .command("z"):
            if let (t, s) = undoStack.popLast() {
                text = NSMutableString(string: t)
                sel = s
            }
            lastKind = "undo"
        case .command:
            break
        }
        return true
    }
}

/// The system state of a dry run: the real layout, input source, text settings and trust,
/// which only read. Secure input is simulated, since the fake field's events never pass through
/// the window server that secure input guards: by default it is on exactly for the rows of
/// variant `secure`, as the author sets it; --dry-run-secure-input on|off forces it, to show
/// the refusals of a run known to be invalid.
final class DryRunSystem: SystemState {
    private let live = LiveSystem()
    let forced: Bool?
    private let source: String?
    private var rowSecure = false
    init(forced: Bool?, source: String?) {
        self.forced = forced
        self.source = source
    }
    func willStart(_ row: PlanRow) { rowSecure = row.variant == "secure" }
    var secureInputOn: Bool { forced ?? rowSecure }
    var keyboardLayout: String { live.keyboardLayout }
    var inputSource: String { source ?? live.inputSource }
    var textSubstitution: [String: Any] { live.textSubstitution }
    var accessibilityTrusted: Bool { live.accessibilityTrusted }
    func waitForNoModifiers(timeoutMs: Double) -> Bool { true }
}

/// Nobody to ask: the focus question stays `not asked`.
final class NoAuthor: Author {
    func askYesNo(_ question: String) -> String? { nil }
}

/// A dry run's author, who gives every question the same answer (--dry-run-answer).
final class FakeAuthor: Author {
    private let answer: String
    init(answer: String) { self.answer = answer }
    func askYesNo(_ question: String) -> String? { answer }
}
