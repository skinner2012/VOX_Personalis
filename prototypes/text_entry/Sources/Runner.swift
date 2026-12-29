// Runner.swift: the run harness every way uses, and the batch (S3-M3 T5).
//
// Why one harness: T1's pass conditions are only comparable across ways if every way is run
// the same way. RunContext does everything that is not the way itself: the safety checks
// before every action, sending key events and Accessibility writes, polling the field every
// 5 ms for word latency, and logging each action and read-back for the record. Runner plays one
// plan row in the order of the T5 Detail; Batch plays one app's rows in plan order.
//
// Per run (T5 Detail): wait until no modifier is held; record secure input, layout and text
// settings; pin the field (the first run of a batch pins it, a later run must find the same
// element); refuse a run known to be invalid before its first key (secure input on in a
// standard run, off on the field expected to fail); check that the field is a text field; read
// it (it may already hold text: the run inserts at the caret and leaves that text alone);
// prepare it (the prefix, two spaces and the suffix, the caret moved back over one space and
// the suffix) and refuse it unless it reads back as prepared; put the clipboard
// marker; play the stream at its times; check the clipboard; read back the final content
// (Accessibility, else Cmd+A and Cmd+C, never in Terminal, with the marker put back, else the
// author's yes or no); walk undo; write the record; restore the field, and stop the batch if it
// does not read back as it was. Variant `secure` (the field expected to fail, T1) skips the
// text-field and preparation checks, records a failed step and goes on; the author clears the
// line and gives the go in the menu, so no undo walk and no restore are sent there.
//
// Safety rules kept in one place (RunContext.act and axAct): before every action and every
// key event the abort flag and the focus are checked; no Cmd key is ever sent when the plan's
// app is Terminal; after any stop (focus, the author, an error, a refusal) nothing more is
// sent: no copy read, no undo walk, no restore.
//
// Offsets: Accessibility ranges count UTF-16 units of the field's own text; the record's
// caret_before counts Unicode code points (what check.py indexes); key presses (Delete, the
// arrows) count grapheme clusters. Each is computed from the text it belongs to, never assumed
// equal (setCaret).
//
// Readings made here (all are listed in the ticket, T5 "Readings"):
// - A replacement (some shown text removed) is sent through the run's method: `keys` sends
//   Delete (backspace) events then types the new text; `ax` sets the selected range over the
//   removed text, sets the selected text to the new text, then sets the caret to the end of
//   the dictated text. Text that only adds at the end is typed with key events in both
//   methods. The replaced span runs from the first changed character to the end of the
//   dictated text (common prefix), as "Delete key events, then the new text typed" implies.
// - Typed text goes out one word per key event (Typing.events, Target.swift), the spaces
//   before a word with it, at most 20 UTF-16 units per event (author, 2026-12-27). Delete, the
//   arrows and Cmd keys stay one key per event. The record's chars_per_event is that maximum,
//   20; delay_ms is the configured pause after each event.
// - A word's seen time is the first poll whose field holds the dictated text up to the
//   word's end; its send time is that of its first event (WordUnit.markSent).
// - A read-back is recorded when the polled content differs from the previous one, and only
//   while the stream plays.
// - A field may already hold text (author, 2026-12-27). A field read only by copy gets the run's
//   text at its end: Cmd+A loses the caret's place and nothing can read it.
// - When Cmd+C leaves the clipboard unchanged, an empty field and a field that cannot be copied
//   look the same. Before preparation such a field, if it has a text role, counts as
//   provisionally empty: the preparation is typed and copied back, and only exactly the prefix,
//   two spaces and the suffix prove that it was empty. Anything else refuses the run, and the
//   preparation text may stay in the field. Everywhere else an unchanged clipboard means "could
//   not read", except after the restore of a field proven empty this way.
// - The restore selects the run's text through Accessibility where the field can be read. Else
//   it sends Cmd+A and Delete in a field that was empty, or one Delete per character of the
//   run's text, just read back, in a field that held text.
// - The floating ways (T6) paste a sentence that enters the field and time it as one unit; the
//   run waits pasteRestoreMs, then puts back what the clipboard held.
// - Undo is pressed at most as many times as the run logged actions before the walk.

import Foundation

enum RunStop: Error {
    case focus
    case author
    case error(String)
    /// A run refused before or during its setup: nothing more is sent and the batch stops.
    case refused(String)
}

/// What Cmd+A and Cmd+C gave. An unchanged clipboard is kept apart from content that is not
/// text (an image): only the first can mean an empty field.
enum CopyRead {
    case text(String)
    case unchanged
    case notText
}

/// An NSError's domain and code only: its description and userInfo can hold a path (F8).
func errorSummary(_ error: Error) -> String {
    if let p = error as? ProtoError { return p.description }
    let ns = error as NSError
    return "\(ns.domain) \(ns.code)"
}

/// The author's second hotkey press or the menu's Stop, seen by the run thread.
final class AbortFlag {
    private let lock = NSLock()
    private var value = false
    var isSet: Bool {
        lock.lock()
        defer { lock.unlock() }
        return value
    }
    func set() {
        lock.lock()
        value = true
        lock.unlock()
    }
}

struct HarnessOptions {
    var keyDelayMs = 3.0  // between key events (records.py key_events.delay_ms)
    var pollMs = 5.0  // T1: the field is polled every 5 ms
    var latencyTimeoutMs = 2000.0  // T1: a word not seen within 2,000 ms counts as 2,000
    var quietMs = 300.0  // the field is settled when unchanged this long
    var preparedWaitMs = 1000.0  // how long the prepared field may take to read back
    var caretWaitMs = 3000.0  // how long the arrow keys may take to put the caret in place
    var undoWaitMs = 1000.0  // how long one undo step may take to show
    var copyWaitMs = 1000.0  // how long Cmd+C may take to change the clipboard
    // T6: how long a pasted sentence stays on the clipboard. The app reads it some time after
    // Cmd+V and does not say when; 500 ms is what Hex uses (survey).
    var pasteRestoreMs = 500.0
    var electronWaitMs = 5000.0  // how long an Electron app may take to name a focused element
}

/// Everything a run touches outside itself (Target.swift).
struct RunEnvironment {
    let target: TargetField
    let clipboard: Clipboard
    let clock: Clock
    let system: SystemState
    let author: Author
    let abort: AbortFlag
    let options: HarnessOptions
    let log: EventLog
    let window: DictationWindow
    let inputMethod: InputMethodLink
}

/// The text-field check (T5 safety, before any destructive key).
enum FieldCheck {
    /// AppKit's text roles. Chromium and Electron expose <input>, <textarea> and
    /// contenteditable regions with these same roles; a web element with another role counts
    /// only when its value is a string.
    static let textRoles: Set<String> = ["AXTextArea", "AXTextField", "AXComboBox"]

    static func problem(_ info: FieldInfo) -> String? {
        if info.subrole == "AXSecureTextField" { return "the focused element is a password field" }
        // A string value alone is enough here, but not for a provisionally empty field
        // (readBefore), where nothing but the role says that it takes text.
        if textRoles.contains(info.role) || info.hasStringValue { return nil }
        return "the focused element is not a text field (\(identifier(info.role)))"
    }
}

/// One timed unit of T1's latency (records.py WORD_UNITS): a word sent into the field, or for
/// the floating ways a pasted sentence.
final class WordUnit {
    let event: Int
    let kind: String  // word or sentence
    let text: String
    let end: Int  // UTF-16 offset of the word's end in the dictated text
    let wantPrefix: String  // the dictated text up to that end, in comparison form
    let sendFrom: Int  // UTF-16 offset of the word's first character this edit writes
    private(set) var sentMs: Double?
    var seenMs: Double?
    var revisedAway = false
    var live = true

    init(
        event: Int, kind: String = "word", text: String, end: Int, wantPrefix: String, sendFrom: Int
    ) {
        self.event = event
        self.kind = kind
        self.text = text
        self.end = end
        self.wantPrefix = wantPrefix
        self.sendFrom = sendFrom
    }

    /// T1 latency, "from sending a word": the clock starts when the word's first key event
    /// (or the Accessibility write that carries it) is posted (author, 2026-12-27). A word
    /// is one event unless it is longer than 20 UTF-16 units.
    func markSent(at ms: Double) {
        if sentMs == nil { sentMs = ms }
    }

    var json: [String: Any] {
        [
            "event": event, "unit": kind, "text": text, "sent_ms": sentMs ?? 0,
            "seen_ms": seenMs.map { $0 as Any } ?? NSNull(), "revised_away": revisedAway,
        ]
    }
}

/// The state of one run, and the actions a way can take (Ways.swift).
final class RunContext {
    let env: RunEnvironment
    let row: PlanRow
    let stream: TestStream
    private let t0: Double

    var readable = false  // the field's value can be read through Accessibility
    // Polled only while the stream plays: words are timed only then, and read-backs taken
    // while the preparation is typed would only inflate the count of unexpected read-backs.
    var playing = false
    // Content before preparation, as the field gave it, or "" once awaitPrepared has shown that
    // the field was empty; nil if unknown. The
    // restore needs it, so a field that was only provisionally empty is never cleared.
    var before: String?
    private var provisionalReadMs: Double?  // when a copy left the clipboard unchanged
    var provenEmpty = false  // that field then read back as exactly the preparation
    private var emptyReads: String?  // what a field that turned out to be empty reads as
    var caret16: Int?  // caret in `before`, UTF-16 units (Accessibility's unit)
    var caretScalars: Int?  // the same caret in code points (the record's caret_before)
    var keysFromEnd = 0  // grapheme clusters between the caret and the end of the field
    private(set) var keysAfterCaret = 0  // the same before preparation
    /// What is typed into the field before the run (T1 "Every stream": the prefix, two spaces,
    /// the suffix; the probe its own field), and the caret's place in it, in UTF-16 units.
    var preparation: String
    var preparedCaret: Int
    var dictStartRaw = 0  // UTF-16 offset where dictated text starts, in the field's text
    var dictStartCmp = 0  // the same offset in the field's comparison form (polls)
    var shown = ""  // the dictated text the run has written so far
    private var shownCommitted = ""  // T7: the part of it that is no longer composing text
    var units: [WordUnit] = []
    var actionLog: [[String: Any]] = []
    var readBacks: [[String: Any]] = []
    var contentBefore: [String: Any]
    var contentPrepared: [String: Any]
    var currentEvent: Int?
    var stopFocus: FocusSnapshot?
    var windowPlace: WindowPlace?  // T6: null in the record for a way without a window
    var pasted = false
    private var lastPoll = -Double.greatestFiniteMagnitude
    private var lastRead: String?

    init(env: RunEnvironment, row: PlanRow, stream: TestStream) {
        self.env = env
        self.row = row
        self.stream = stream
        preparation = stream.prefix + "  " + stream.suffix
        preparedCaret = stream.prefix.utf16Count + 1
        t0 = env.clock.nowMs()
        contentBefore = ["t_ms": 0, "method": "none"]
        contentPrepared = ["t_ms": 0, "method": "none"]
    }

    /// Milliseconds since the run started, to 0.1 ms; every time in the record uses it.
    func t() -> Double { ((env.clock.nowMs() - t0) * 10).rounded() / 10 }

    /// Cmd+A and Cmd+C are allowed (never in Terminal, T1).
    var allowsCopy: Bool { TestApps.allowsCopy(row.app) }
    var secure: Bool { row.variant == "secure" }

    // MARK: Safety

    func checkAbort() throws {
        if env.abort.isSet { throw RunStop.author }
    }

    /// T5 safety: the frontmost app and focused element are those of the batch, or the run
    /// stops (and is invalid, T1).
    @discardableResult
    func checkFocus() throws -> FocusSnapshot {
        let (snap, same) = env.target.focus()
        if !same {
            stopFocus = snap
            throw RunStop.focus
        }
        return snap
    }

    private func logAction(_ name: String, event: Int?, snap: FocusSnapshot, result: Any? = nil) {
        var entry: [String: Any] = [
            "t_ms": t(), "event": event.map { $0 as Any } ?? NSNull(), "action": name,
        ]
        entry.merge(snap.json) { a, _ in a }
        if let r = result { entry["result"] = r }
        actionLog.append(entry)
    }

    /// One action of key events. Focus is checked before the action and before each further
    /// event in it; `onPost(i)` runs just before event i is posted.
    func act(_ name: String, event: Int?, keys: [Key], onPost: ((Int) -> Void)? = nil) throws {
        // No Cmd key in Terminal, on any path; this is the last line behind the callers. Cmd+V
        // is the exception: T1 runs the floating ways there too, and a paste holds no Return.
        if !allowsCopy && keys.contains(where: { $0.isCommand && $0 != .command("v") }) {
            throw RunStop.refused("a Cmd key in Terminal")
        }
        try checkAbort()
        let snap = try checkFocus()
        logAction(name, event: event, snap: snap)
        for (i, k) in keys.enumerated() {
            if i > 0 {
                try checkAbort()
                try checkFocus()
            }
            onPost?(i)
            guard env.target.post(k) else { throw RunStop.refused("a key event was refused") }
            idle(env.options.keyDelayMs)
        }
    }

    /// One action of Accessibility writes; `body` returns 0 or the first AXError code.
    func axAct(_ name: String, event: Int?, body: () -> Int) throws {
        try checkAbort()
        let snap = try checkFocus()
        let result = body()
        logAction(name, event: event, snap: snap, result: result)
        idle(env.options.keyDelayMs)
    }

    /// One request to the input method (T7); anything but `ok` ends the run, since the field no
    /// longer holds what the run believes.
    func imeAct(_ name: String, event: Int?, body: () -> String) throws {
        try checkAbort()
        let snap = try checkFocus()
        let result = body()
        logAction(name, event: event, snap: snap, result: identifier(result))
        if result != "ok" { throw RunStop.error("input method: \(name) \(result)") }
        idle(env.options.keyDelayMs)
    }

    /// Select `span`, then read the selection back before anything replaces or deletes it: an
    /// app can answer success and ignore the write, or apply it late, and the next key would
    /// then hit text that is not the run's. 0 when the selection is in place.
    func selectAndCheck(_ span: NSRange) -> Int {
        let result = env.target.setSelection(span)
        if result != 0 { return result }
        for _ in 0..<20 {
            if env.target.readSelection() == span { return 0 }
            env.clock.sleepMs(env.options.pollMs)
        }
        return -1  // accepted, but not in place
    }

    // MARK: Time and polling

    /// Wait `ms`, polling the field when a poll is due.
    func idle(_ ms: Double) {
        let end = env.clock.nowMs() + ms
        while true {
            poll()
            let now = env.clock.nowMs()
            if now >= end { break }
            env.clock.sleepMs(min(end - now, env.options.pollMs))
        }
    }

    func idleUntil(runMs: Double) {
        let wait = runMs - t()
        if wait > 0 { idle(wait) } else { poll() }
    }

    /// T1 latency: read the field every 5 ms while the run plays.
    func poll() {
        guard readable && playing else { return }
        let now = env.clock.nowMs()
        if now - lastPoll < env.options.pollMs { return }
        lastPoll = now
        guard let value = env.target.readValue() else { return }
        let n = value.comparable
        if n != lastRead {
            readBacks.append(readBack("ax", value, event: currentEvent))
            lastRead = n
        }
        let ns = n as NSString
        let at = t()
        for u in units where u.live && u.sentMs != nil && u.seenMs == nil {
            let len = (u.wantPrefix as NSString).length
            if dictStartCmp + len <= ns.length,
                ns.substring(with: NSRange(location: dictStartCmp, length: len)) == u.wantPrefix
            {
                u.seenMs = max(at, u.sentMs ?? at)
            }
        }
    }

    /// Wait until the field stops changing and every live word was seen, at most the latency
    /// timeout, so the final read-back is not taken while the app still processes events.
    func settle() {
        guard readable else {
            idle(env.options.quietMs)
            return
        }
        let start = env.clock.nowMs()
        var last = lastRead
        var lastChange = start
        while env.clock.nowMs() - start < env.options.latencyTimeoutMs {
            idle(env.options.pollMs)
            if lastRead != last {
                last = lastRead
                lastChange = env.clock.nowMs()
            }
            let pending = units.contains { $0.live && $0.seenMs == nil }
            if !pending && env.clock.nowMs() - lastChange >= env.options.quietMs { break }
        }
    }

    func readBack(_ method: String, _ text: String, event: Int? = nil) -> [String: Any] {
        ["t_ms": t(), "event": event.map { $0 as Any } ?? NSNull(), "method": method, "text": text]
    }

    func noReadBack() -> [String: Any] { ["t_ms": t(), "method": "none"] }

    // MARK: Reading the field

    /// Cmd+A, Cmd+C, read the clipboard, then put the caret back where it was. Never in
    /// Terminal (act refuses the Cmd keys there).
    func readByCopy(event: Int?) throws -> CopyRead {
        try act("select_all", event: event, keys: [.command("a")])
        let got = try copySelection(event: event)
        // Right collapses the selection to its end, the end of the field; then back to the
        // caret's place.
        try act(
            "collapse", event: event,
            keys: [.right] + Array(repeating: Key.left, count: keysFromEnd))
        return got
    }

    /// Cmd+C, then what it put on the clipboard.
    func copySelection(event: Int?) throws -> CopyRead {
        let before = env.clipboard.changeCount
        try act("copy", event: event, keys: [.command("c")])
        let deadline = env.clock.nowMs() + env.options.copyWaitMs
        while env.clock.nowMs() < deadline {
            if env.clipboard.changeCount != before {
                return env.clipboard.readString().map { CopyRead.text($0) } ?? .notText
            }
            idle(10)
        }
        return .unchanged
    }

    /// Where the caret is in the content before preparation, in each unit that needs it.
    private func setCaret(utf16 location: Int) {
        let raw = (before ?? "") as NSString
        let at = min(max(location, 0), raw.length)
        let head = raw.substring(to: at)
        let tail = raw.substring(from: at)
        caret16 = at
        caretScalars = head.unicodeScalars.count
        keysAfterCaret = tail.count
        dictStartRaw = at + preparedCaret
        dictStartCmp = (head.comparable as NSString).length
            + (stream.prefix.comparable as NSString).length + 1
    }

    /// T5: read the field before preparation (Accessibility, else copy). A text field that
    /// copies nothing is provisionally empty: awaitPrepared proves it or refuses the run.
    func readBefore() throws {
        if let v = env.target.readValue() {
            readable = true
            before = v
            contentBefore = readBack("ax", v)
            var sel = env.target.readSelection()
            if let s = sel, s.length > 0 {
                // Typing would replace a selection; collapse it to its end first.
                try act("collapse", event: nil, keys: [.right])
                // The key arrives later than it is posted: read at once, Notes still gave the
                // old selection (2026-12-27), and the run recorded the wrong caret.
                let deadline = env.clock.nowMs() + env.options.preparedWaitMs
                repeat {
                    idle(env.options.pollMs)
                    sel = env.target.readSelection()
                } while (sel?.length ?? 0) > 0 && env.clock.nowMs() < deadline
                if (sel?.length ?? 0) > 0 && !secure {
                    throw RunStop.refused("the selected text did not deselect")
                }
            }
            guard let caret = sel else {
                // Without the caret the run cannot know where its text goes.
                if !secure { throw RunStop.refused("the field's selection cannot be read") }
                setCaret(utf16: (v as NSString).length)
                caretScalars = nil
                return
            }
            setCaret(utf16: caret.location)
            return
        }
        if allowsCopy {
            switch try readByCopy(event: nil) {
            case .text(let v):
                before = v
                setCaret(utf16: (v as NSString).length)  // readByCopy leaves it at the end
                caretScalars = nil  // the record's null: the end of the content
                contentBefore = readBack("copy", v)
            case .unchanged where !secure
                && FieldCheck.textRoles.contains(env.target.fieldInfo().role):
                setCaret(utf16: 0)
                caretScalars = nil  // as for every field read by copy
                provisionalReadMs = t()
                contentBefore = noReadBack()
            case .unchanged, .notText:
                contentBefore = noReadBack()
            }
        } else {
            contentBefore = noReadBack()
        }
        if before == nil && provisionalReadMs == nil && !secure {
            throw RunStop.refused("the field could not be read before preparation")
        }
    }

    /// The field as the run should leave it around `dictated` (streams.py _in_field).
    func fieldAround(_ dictated: String) -> String? {
        around(stream.prefix + " " + dictated + " " + stream.suffix)
    }

    /// The content before preparation with `text` inserted at the caret.
    func around(_ text: String) -> String? {
        guard let b = before, let at = caret16 else { return nil }
        let ns = b as NSString
        return ns.substring(to: at) + text + ns.substring(from: at)
    }

    /// Type the preparation, then move the caret back to its place in it.
    func prepare() throws {
        // Sent per word like the dictated text, so preparation is not slower than a run.
        try act("prepare_type", event: nil, keys: Typing.events(preparation).map { Key.text($0) })
        let back = (preparation as NSString).substring(from: preparedCaret).count
        try act("prepare_caret", event: nil, keys: Array(repeating: Key.left, count: back))
        keysFromEnd = keysAfterCaret + back
    }

    /// Read the prepared field once it has settled: poll up to preparedWaitMs for it to read
    /// back as prepared. A field that does not stops the run before anything else is sent
    /// (not on the field expected to fail, T1). A provisionally empty field that does was empty.
    func awaitPrepared() throws {
        let provisional = provisionalReadMs != nil
        let want = (provisional ? preparation : around(preparation))?.equalForm
        var matched = false
        if provisional {
            // Notes gives no value for an empty note, but does once the note holds text.
            idle(env.options.quietMs)
            readable = env.target.readValue() != nil && env.target.readSelection() != nil
        }
        if readable {
            let deadline = env.clock.nowMs() + env.options.preparedWaitMs
            var last: String?
            var since = env.clock.nowMs()
            repeat {
                if let v = env.target.readValue() {
                    if v != last { since = env.clock.nowMs() }
                    last = v
                    let steady = env.clock.nowMs() - since >= env.options.quietMs
                    if v.equalForm == want && !readsAsPreparation(v) || steady && countsAsEmpty(v) {
                        matched = true
                        break
                    }
                }
                env.clock.sleepMs(env.options.pollMs)
            } while env.clock.nowMs() < deadline
            contentPrepared = last.map { readBack("ax", $0) } ?? noReadBack()
        } else if allowsCopy {
            idle(env.options.quietMs)
            switch try readByCopy(event: nil) {
            case .text(let v):
                matched = v.equalForm == want
                contentPrepared = readBack("copy", v)
            case .unchanged, .notText:
                contentPrepared = noReadBack()
            }
        } else {
            contentPrepared = noReadBack()
        }
        if matched && readable { try awaitCaret() }
        if matched, let ms = provisionalReadMs {
            before = ""
            provenEmpty = true
            contentBefore = ["t_ms": ms, "event": NSNull(), "method": "copy", "text": ""]
        }
        if !matched && !secure {
            // Nothing more is sent, so the author has to look at the field.
            throw RunStop.refused(
                "the prepared field did not read back as prepared; the preparation text may "
                    + "remain in the field, please delete it")
        }
    }

    /// The field reads as the preparation alone although it read as something before.
    private func readsAsPreparation(_ prepared: String) -> Bool {
        before?.isEmpty == false && prepared.comparable == preparation.comparable
    }

    /// Some empty fields do not read as empty: Slack's message field gives one line break, Claude
    /// Code's input its grey hint (2026-12-28). Either is gone once the field holds text. So a
    /// field that then reads as the preparation alone was empty, and is recorded so. A restore
    /// must still bring back exactly what the empty field gave.
    ///
    /// Only for a field that has stopped changing: while the last words are still on their way,
    /// text the field really holds can stand in for them (" note." at its end), and the restore
    /// would then delete it.
    private func countsAsEmpty(_ prepared: String) -> Bool {
        guard readsAsPreparation(prepared), let b = before else { return false }
        env.log.line("the empty field read as \(b.count) character(s)")
        emptyReads = b
        before = ""
        contentBefore["text"] = ""
        keysFromEnd -= keysAfterCaret
        setCaret(utf16: 0)
        return true
    }

    /// The arrow keys are handled later than they are posted. Text sent before the last of them
    /// went to the wrong place in TextEdit, and one arrow became a character (2026-12-27).
    /// Notion had not reported the right place after 1 s (2026-12-28): the log says how long it
    /// took, or where the caret was instead.
    private func awaitCaret() throws {
        let start = env.clock.nowMs()
        while let s = env.target.readSelection() {
            let waited = env.clock.nowMs() - start
            if s.location == dictStartRaw && s.length == 0 {
                if waited > 200 { env.log.line("caret in place after \(Int(waited)) ms") }
                return
            }
            if waited >= env.options.caretWaitMs {
                if secure { return }
                env.log.line(
                    "caret at \(s.location), length \(s.length), not at \(dictStartRaw), "
                        + "after \(Int(waited)) ms")
                throw RunStop.refused(
                    "the caret did not reach its place; the preparation text may remain in the "
                        + "field, please delete it")
            }
            env.clock.sleepMs(env.options.pollMs)
        }
    }

    // MARK: Actions the ways use

    /// T6: paste `text` at the caret, then put back what the clipboard held, also when the run
    /// stops here. The run waits meanwhile; the field is still polled.
    private func paste(_ text: String, event: Int, onPost: @escaping () -> Void) throws {
        if Key.text(text).isControlText { throw RunStop.refused("a control character in a paste") }
        try checkAbort()
        try checkFocus()
        let putBack = env.clipboard.lend(text)
        defer { putBack() }
        pasted = true
        try act("paste", event: event, keys: [.command("v")]) { _ in onPost() }
        idle(env.options.pasteRestoreMs)
    }

    /// Bring the dictated text in the field from `shown` to `want` through `method`. With
    /// `pastes` (the floating ways), text that only adds at the end is pasted, not typed.
    func setDictated(_ want: String, method: String, event: Int, pastes: Bool) throws {
        guard let (common, removed, insert) = change(to: want) else { return }
        if pastes {
            // T1: the unit is the pasted sentence; the polished text that replaces it later is
            // no paste and is not timed.
            guard removed.isEmpty else {
                try replace(
                    removed, with: insert, at: common, want: want, method: method, event: event,
                    fresh: [])
                shown = want
                return
            }
            let unit = WordUnit(
                event: event, kind: "sentence", text: insert.trimmingCharacters(in: .whitespaces),
                end: want.utf16Count, wantPrefix: want.comparable, sendFrom: common)
            units.append(unit)
            try paste(insert, event: event) { unit.markSent(at: self.t()) }
            shown = want
            return
        }
        let fresh = wordUnits(want, from: common, event: event)
        units += fresh
        try replace(
            removed, with: insert, at: common, want: want, method: method, event: event,
            fresh: fresh)
        shown = want
    }

    /// T7: bring the field to `committed`, then `open` as composing text. A change inside the
    /// committed text (a polished sentence) replaces it from the first changed character to its
    /// end, as in the other ways; the composing text is taken away for that and set again,
    /// since a client may end a composition when text elsewhere is replaced.
    func compose(committed: String, open: String, event: Int) throws {
        let tail = open.isEmpty ? "" : (committed.isEmpty ? open : " " + open)
        let want = committed + tail
        let ime = env.inputMethod
        let old = shownCommitted
        let samePlace = committed.hasPrefix(old)
        let changed = change(to: want)
        if changed == nil && committed == old { return }
        let fresh = changed.map { wordUnits(want, from: $0.common, event: event) } ?? []
        units += fresh
        let at = t()
        for u in fresh { u.markSent(at: at) }
        if committed != old {
            if samePlace {
                try imeAct("ime_commit", event: event) {
                    ime.insert(String(committed.dropFirst(old.count)), over: nil)
                }
            } else {
                if shown != old { try imeAct("ime_unmark", event: event) { ime.mark("") } }
                let keep = old.commonPrefix(with: committed, options: .literal)
                let from = keep.utf16Count
                let range = NSRange(location: dictStartRaw + from, length: old.utf16Count - from)
                try imeAct("ime_replace", event: event) {
                    ime.insert(String(committed.dropFirst(keep.count)), over: range)
                }
            }
            shownCommitted = committed
            if !tail.isEmpty { try imeAct("ime_mark", event: event) { ime.mark(tail) } }
        } else {
            try imeAct("ime_mark", event: event) { ime.mark(tail) }
        }
        shown = want
    }

    /// What must change to get from `shown` to `want`: the text from the first changed character
    /// on. nil when nothing changes. Words in the changed part are no longer live.
    private func change(to want: String) -> (common: Int, removed: String, insert: String)? {
        let old = shown
        var oi = old.startIndex
        var wi = want.startIndex
        while oi < old.endIndex, wi < want.endIndex, old[oi] == want[wi] {
            oi = old.index(after: oi)
            wi = want.index(after: wi)
        }
        let removed = String(old[oi...])
        let insert = String(want[wi...])
        if removed.isEmpty && insert.isEmpty { return nil }
        let common = (String(old[..<oi]) as NSString).length

        // Words the edit removes or rewrites; one not seen by now was revised away unseen.
        for u in units where u.live && u.end > common {
            u.live = false
            if u.seenMs == nil { u.revisedAway = true }
        }
        return (common, removed, insert)
    }

    /// Replace `removed`, which starts at `common` in the dictated text and runs to its end,
    /// with `insert`, through `method`; type it when nothing is removed.
    private func replace(
        _ removed: String, with insert: String, at common: Int, want: String, method: String,
        event: Int, fresh: [WordUnit]
    ) throws {
        if method == "ax" && !removed.isEmpty {
            let start = dictStartRaw + common
            let end = dictStartRaw + (want as NSString).length
            try axAct("ax_replace", event: event) {
                let at = self.t()
                for u in fresh { u.markSent(at: at) }
                var r = self.selectAndCheck(
                    NSRange(location: start, length: (removed as NSString).length))
                if r == 0 { r = env.target.setSelectedText(insert) }
                // Leave the caret at the end of the dictated text, where typing goes on.
                let r2 = env.target.setSelection(NSRange(location: end, length: 0))
                return r != 0 ? r : r2
            }
        } else {
            if !removed.isEmpty {
                // One Delete per grapheme cluster, as the key removes one.
                try act(
                    "delete", event: event,
                    keys: Array(repeating: Key.backspace, count: removed.count))
            }
            if !insert.isEmpty {
                // One event per word (Typing.events). A word is sent by the first event that
                // carries its first character; its clock starts there (markSent).
                let pieces = Typing.events(insert)
                var ends: [Int] = []
                var o = common
                for piece in pieces {
                    o += piece.utf16.count
                    ends.append(o)
                }
                try act("type", event: event, keys: pieces.map { Key.text($0) }) { i in
                    let at = self.t()
                    for u in fresh where u.sendFrom < ends[i] { u.markSent(at: at) }
                }
            }
        }
    }

    /// The words of `want` that end after `from`: those this edit writes, in part or whole.
    private func wordUnits(_ want: String, from: Int, event: Int) -> [WordUnit] {
        var out: [WordUnit] = []
        var a = 0
        for word in want.components(separatedBy: " ") {
            let b = a + (word as NSString).length
            if b > from && !word.isEmpty {
                out.append(
                    WordUnit(
                        event: event, text: word, end: b,
                        wantPrefix: want.utf16Prefix(b).comparable, sendFrom: max(a, from)))
            }
            a = b + 1
        }
        return out
    }

    func moveCaretLeft(_ n: Int, event: Int) throws {
        try act("caret_move", event: event, keys: Array(repeating: Key.left, count: n))
        keysFromEnd += n
    }

    /// Whether `text` is the content before preparation again.
    func isBefore(_ text: String) -> Bool {
        text.comparable == (emptyReads ?? before)?.comparable
    }

    /// Whether `text` still holds the content before preparation, unchanged, around the run's
    /// insertion point (the undo walk's last stop rule).
    func keepsBefore(_ text: String) -> Bool {
        guard let b = before, let at = caret16 else { return false }
        let ns = b as NSString
        let head = ns.substring(to: at).comparable
        let tail = ns.substring(from: at).comparable
        let t = text.comparable
        return (t as NSString).length >= (head as NSString).length + (tail as NSString).length
            && t.hasPrefix(head) && t.hasSuffix(tail)
    }
}

/// The result of one run, for the batch.
struct RunOutcome {
    let recordURL: URL?
    let stoppedBy: String?
    let stopBatch: Bool
    let problem: String?  // shown in the menu when the batch stops for it
}

final class Runner {
    let env: RunEnvironment
    let provenance: Provenance
    let out: URL
    let sessionDir: URL
    var electronSwitchSet = false  // set by the batch for an Electron app (T5)

    init(env: RunEnvironment, provenance: Provenance, out: URL, sessionDir: URL) {
        self.env = env
        self.provenance = provenance
        self.out = out
        self.sessionDir = sessionDir
    }

    static func describe(_ stop: RunStop) -> (String, String) {
        switch stop {
        case .focus: return ("focus", "focus changed")
        case .author: return ("author", "stopped by the author")
        case .error(let why): return ("error", why)
        case .refused(let why): return ("error", "refused: \(why)")
        }
    }

    /// The system state at a run's start, as its record stores it.
    struct StartState {
        let modifiersFree: Bool
        let secure: Bool
        var layout: String
        var source: String
        let substitution: [String: Any]
        let trusted: Bool
        var focus: FocusSnapshot
    }

    /// T5: wait until no modifier is held, then read the system state.
    func startState(_ row: PlanRow) -> StartState {
        env.system.willStart(row)
        let modifiersFree = env.system.waitForNoModifiers(timeoutMs: 10_000)
        return StartState(
            modifiersFree: modifiersFree, secure: env.system.secureInputOn,
            layout: env.system.keyboardLayout, source: env.system.inputSource,
            substitution: env.system.textSubstitution, trusted: env.system.accessibilityTrusted,
            focus: FocusSnapshot(app: env.target.appBundleId, element: "none:0"))
    }

    /// Everything checked before a run's first key; throws when the run must not start.
    func checkStart(_ ctx: RunContext, _ start: inout StartState) throws {
        // Pinning the field sends nothing; it comes first so that even a refused run's
        // record can say where focus was and what the field held.
        let capture = env.target.captureFocus()
        start.focus = capture.snapshot
        if let p = capture.problem {
            if case .focus = p { ctx.stopFocus = capture.snapshot }
            throw p
        }
        guard start.modifiersFree else { throw RunStop.refused("a modifier key stayed held") }
        // T1 "Invalid runs": a run that would be invalid from its start sends nothing.
        if !ctx.secure && start.secure { throw RunStop.refused("secure input is on") }
        if ctx.secure && !start.secure {
            throw RunStop.refused("Secure Keyboard Entry is off on the field expected to fail")
        }
        // Selected before the batch, the test input method would pass every key through and
        // the run would look like any other (27 runs did, 2026-12-28).
        if !ctx.row.usesInputMethod && start.source == InputMethodFile.bundleId {
            throw RunStop.refused(
                "the test input method is selected; choose your own in the input menu")
        }
        if !ctx.secure, let why = FieldCheck.problem(env.target.fieldInfo()) {
            throw RunStop.refused(why)
        }
        if ctx.row.usesInputMethod {
            if let why = env.inputMethod.begin(app: env.target.appBundleId) {
                throw RunStop.refused(why)
            }
            start.layout = env.system.keyboardLayout
            start.source = env.system.inputSource
        }
    }

    /// records.py COMMON_FIELDS.
    func commonRecord(
        _ ctx: RunContext, _ start: StartState, type: String, runKey: String, stop: RunStop?
    ) -> [String: Any] {
        [
            "record_type": type, "format_version": 1,
            "session_id": provenance.sessionId, "run_key": runKey,
            "app_bundle_id": env.target.appBundleId, "app_version": env.target.appVersion,
            "machine": provenance.machine, "macos_version": provenance.macosVersion,
            "prototype_commit": provenance.commit, "prototype": provenance.prototypeJSON,
            "accessibility_trusted": start.trusted, "secure_input_at_start": start.secure,
            "keyboard_layout": start.layout, "input_source": start.source,
            "content_before": ctx.contentBefore,
            "caret_before": ctx.caretScalars.map { $0 as Any } ?? NSNull(),
            "content_prepared": ctx.contentPrepared,
            "electron_ax_switch_set": electronSwitchSet,
            "stopped_by": stop.map { Runner.describe($0).0 as Any } ?? NSNull(),
            // Free text is redacted to test words (T4), so the reason goes to app.log instead.
            "notes": "",
        ]
    }

    func run(_ row: PlanRow) -> RunOutcome {
        if row.way == "probe" { return runProbe(row) }
        let attempt = Store.nextAttempt(out: out, planKey: row.runKey)
        let runKey = row.runKey(attempt: attempt)
        env.log.line("run started \(runKey)")
        guard let stream = try? TestStream.embedded(row.stream),
            let driver = WayRegistry.driver(way: row.way, method: row.method)
        else {
            env.log.line("\(runKey): not run, no stream or way driver")
            return RunOutcome(
                recordURL: nil, stoppedBy: nil, stopBatch: true, problem: "no way driver")
        }
        let secure = row.variant == "secure"
        let hasWindow = WayRegistry.hasWindow(row.way)
        let ctx = RunContext(env: env, row: row, stream: stream)
        var stop: RunStop?
        var marker: String?
        var markerCount = 0

        var start = startState(row)

        do {
            try checkStart(ctx, &start)
            try ctx.readBefore()
            try ctx.prepare()
            try ctx.awaitPrepared()
            if hasWindow { ctx.windowPlace = env.window.place(near: env.target.caretRect()) }
            let m = "org.example.textentry marker \(UUID().uuidString)"
            env.clipboard.putMarker(m)
            marker = m
            markerCount = env.clipboard.changeCount
            let streamStart = ctx.t()
            ctx.playing = true
            for ev in stream.events {
                ctx.idleUntil(runMs: streamStart + Double(ev.tMs))
                try ctx.checkAbort()
                ctx.currentEvent = ev.index
                try driver.handle(ev, ctx: ctx)
            }
            ctx.settle()
            // T7: what the input method's client gives when read, next to the other read-backs.
            if row.way == "composing", let v = env.inputMethod.read() {
                ctx.readBacks.append(ctx.readBack("imk", v, event: ctx.currentEvent))
            }
            // A stop pressed while settling: a run with no later action would miss it.
            try ctx.checkAbort()
        } catch let s as RunStop {
            stop = s
        } catch {
            stop = .error(errorSummary(error))
        }
        ctx.playing = false
        if hasWindow {
            env.window.update(text: "", polishing: false)
            // A run refused before its window was placed: records.py wants a place all the same.
            if ctx.windowPlace == nil { ctx.windowPlace = env.window.place(near: nil) }
        }

        // What can be read without sending anything is read even after a stop.
        let endSelection: Any = ctx.readable
            ? (env.target.readSelection().map {
                ["location": $0.location, "length": $0.length] as [String: Any]
            } ?? NSNull()) : NSNull()
        let markerKept: Any = marker.map { env.clipboard.markerKept($0) } ?? NSNull()
        let changeCount = marker == nil ? 0 : max(env.clipboard.changeCount - markerCount, 0)

        var finalRead: [String: Any]
        if stop == nil {
            do {
                finalRead = try readFinal(ctx, marker: marker)
            } catch let s as RunStop {
                stop = s
                finalRead = passiveRead(ctx)
            } catch {
                stop = .error(errorSummary(error))
                finalRead = passiveRead(ctx)
            }
        } else {
            finalRead = passiveRead(ctx)
        }
        var undo: Any = NSNull()
        if stop == nil && !secure && ctx.readable && ctx.allowsCopy {
            do {
                undo = ["steps": try walkUndo(ctx)]
            } catch let s as RunStop {
                stop = s
            } catch {
                stop = .error(errorSummary(error))
            }
        }
        let focusEnd = ctx.stopFocus ?? env.target.focus().snapshot

        var record = commonRecord(ctx, start, type: "run", runKey: runKey, stop: stop)
        let own: [String: Any] = [
            "stream_id": stream.streamId, "way": row.way, "method": row.method,
            "text_substitution": start.substitution,
            "key_events": [
                // The most UTF-16 units one event carries (a word is one event, a longer one
                // several); delay_ms is the configured pause after each event.
                "chars_per_event": Typing.maxUnits, "target": "pid",
                "delay_ms": env.options.keyDelayMs,
            ],
            "focus_start": start.focus.json,
            "action_log": ctx.actionLog,
            "focus_end": focusEnd.json,
            "read_backs": ctx.readBacks,
            "final_read_back": finalRead,
            // A word whose first event was never posted (a stop mid-action) was never sent.
            "word_times": ctx.readable
                ? ctx.units.filter { $0.sentMs != nil }.map { $0.json } as Any : NSNull(),
            "clipboard": [
                "marker_kept": markerKept, "change_count": changeCount,
                "restore_delay_ms": ctx.pasted ? env.options.pasteRestoreMs as Any : NSNull(),
            ],
            "undo": undo,
            "end_selection": endSelection,
            "author_no_text_elsewhere": NSNull(),
            "restored": NSNull(),
            "window_position": ctx.windowPlace.map { $0.json as Any } ?? NSNull(),
        ]
        record.merge(own) { _, new in new }
        // records.py: an empty list is not allowed; null when nothing could be timed.
        if (record["word_times"] as? [Any])?.isEmpty == true { record["word_times"] = NSNull() }
        return finish(record, ctx: ctx, runKey: runKey, stop: stop)
    }

    /// Write the record, restore the field, and say whether the batch goes on.
    func finish(
        _ first: [String: Any], ctx: RunContext, runKey: String, stop: RunStop?
    ) -> RunOutcome {
        var record = first
        let secure = ctx.secure
        let (stoppedBy, reason) = stop.map(Runner.describe) ?? (nil, "")
        let url = sessionDir.appendingPathComponent("\(runKey).json")
        do {
            try Store.writeJSON(record, to: url)
        } catch {
            env.log.line("\(runKey): cannot write the record (\(errorSummary(error))); batch stops")
            return RunOutcome(
                recordURL: nil, stoppedBy: stoppedBy, stopBatch: true,
                problem: "record not written")
        }
        env.log.line(
            "\(runKey): recorded" + (stoppedBy.map { ", stopped by \($0)" } ?? "")
                + (reason.isEmpty ? "" : " (\(reason))")
                // A probe record has no focus fields; the log says what had focus instead.
                + (ctx.stopFocus.map { ", focus on \($0.app) \($0.element)" } ?? ""))

        if let s = stop {
            // A refusal, a focus difference and the author's stop end the batch on every
            // field; on the field expected to fail an error does not (T1).
            var stopsBatch = true
            if secure, case .error = s { stopsBatch = false }
            return RunOutcome(
                recordURL: url, stoppedBy: stoppedBy, stopBatch: stopsBatch,
                problem: stopsBatch ? reason : nil)
        }
        // T5: restore the field, and stop the batch if it does not read back as it was. Not
        // in Terminal: the author clears the line there.
        if secure {
            return RunOutcome(recordURL: url, stoppedBy: nil, stopBatch: false, problem: nil)
        }
        var restored: Bool?
        do {
            restored = try restore(ctx)
        } catch let s as RunStop {
            // A stop during the restore is the run's stop too; nothing more is sent.
            let (by, why) = Runner.describe(s)
            record["stopped_by"] = by
            env.log.line("\(runKey): stopped during the restore (\(why))")
            restored = nil
        } catch {
            record["stopped_by"] = "error"
            restored = nil
        }
        // A probe record has no such field; there a failed restore only stops the batch.
        if record["restored"] != nil { record["restored"] = restored.map { $0 as Any } ?? NSNull() }
        do {
            try Store.writeJSON(record, to: url)
        } catch {
            env.log.line("\(runKey): cannot rewrite the record (\(errorSummary(error)))")
        }
        if restored != true {
            env.log.line("\(runKey): the field was not restored; batch stops")
            return RunOutcome(
                recordURL: url, stoppedBy: record["stopped_by"] as? String, stopBatch: true,
                problem: "field not restored")
        }
        return RunOutcome(recordURL: url, stoppedBy: nil, stopBatch: false, problem: nil)
    }

    /// After a stop or a refusal: Accessibility only (it sends nothing), else no read-back.
    private func passiveRead(_ ctx: RunContext) -> [String: Any] {
        if let v = env.target.readValue() { return ctx.readBack("ax", v) }
        return ctx.noReadBack()
    }

    /// T5: the final content through Accessibility, else copy (never in Terminal, and the
    /// marker put back), else the author's yes or no; `none` when nobody can answer. A stop
    /// during the copy read is thrown, not swallowed.
    private func readFinal(_ ctx: RunContext, marker: String?) throws -> [String: Any] {
        if ctx.readable, let v = env.target.readValue() { return ctx.readBack("ax", v) }
        if ctx.row.way == "composing", let v = env.inputMethod.read() { return ctx.readBack("imk", v) }
        if ctx.allowsCopy {
            let got = try ctx.readByCopy(event: nil)
            if let m = marker { env.clipboard.putMarker(m) }
            if case .text(let v) = got { return ctx.readBack("copy", v) }
        }
        let expected = ctx.fieldAround(ctx.shown) ?? "(the prefix, the dictated text, the suffix)"
        if let answer = env.author.askYesNo(
            "Does the test field now read exactly as follows?\n\n\(expected)")
        {
            try ctx.checkAbort()  // the author may have stopped while the question was up
            return ["t_ms": ctx.t(), "method": "author", "answer": answer]
        }
        return ctx.noReadBack()
    }

    /// T1 "Undo" and T5's stop rules: stop at the prepared content, at the content before
    /// preparation, when a step changes nothing, when a step no longer keeps the content before
    /// preparation intact around the insertion, or on a focus difference (thrown); at most as
    /// many presses as the run logged actions.
    private func walkUndo(_ ctx: RunContext) throws -> [[String: Any]] {
        let preparedText = ctx.fieldAround("")?.comparable
        let cap = ctx.actionLog.count
        var steps: [[String: Any]] = []
        // A field that hides only its empty value (Notes) gives nothing once undo empties it.
        func value() -> String? { env.target.readValue() ?? (ctx.provenEmpty ? "" : nil) }
        guard var previousRaw = value() else { return steps }
        var previous = previousRaw.comparable
        for _ in 0..<cap {
            try ctx.act("undo", event: nil, keys: [.command("z")])
            // `raw` is what the field shows (stored), `now` its comparison form (for the stops).
            var raw = previousRaw
            let deadline = env.clock.nowMs() + env.options.undoWaitMs
            while env.clock.nowMs() < deadline {
                if let v = value(), v.comparable != previous {
                    // One more short wait: an app may apply an undo group in pieces.
                    ctx.idle(50)
                    raw = value() ?? v
                    break
                }
                ctx.idle(env.options.pollMs)
            }
            let now = raw.comparable
            steps.append(ctx.readBack("ax", raw))
            if now == previous || now == preparedText || ctx.isBefore(raw) { break }
            if !ctx.keepsBefore(raw) { break }
            previous = now
            previousRaw = raw
        }
        return steps
    }

    /// Delete what the run added, then read the field back: true when it reads as before,
    /// false when it does not, nil when it cannot be read. A stop is thrown. Text the field held
    /// before the run is never deleted: if it is not all there around one insertion, or the
    /// place of that insertion is not certain, nothing is sent.
    func restore(_ ctx: RunContext) throws -> Bool? {
        // Read, or proven empty: a field whose content before is unknown is left as it is.
        guard let before = ctx.before else { return nil }
        func read() throws -> String? {
            if ctx.readable, let v = env.target.readValue() { return v }
            guard ctx.allowsCopy && (!ctx.readable || ctx.provenEmpty) else { return nil }
            switch try ctx.readByCopy(event: nil) {
            case .text(let v): return v
            // Empty again, by the same sign as before the run: a copy changed nothing.
            case .unchanged: return ctx.provenEmpty ? "" : nil
            case .notText: return nil  // could not read: never counted as restored
            }
        }
        guard let current = try read() else { return nil }
        if ctx.isBefore(current) { return true }
        // The run's text is one contiguous insertion into the content before preparation;
        // the span is in UTF-16 units of the field's own text, as Accessibility counts.
        let c = current as NSString
        let b = before as NSString
        var p = 0
        while p < b.length, p < c.length, c.character(at: p) == b.character(at: p) { p += 1 }
        var s = 0
        while s < b.length - p, s < c.length - p,
            c.character(at: c.length - 1 - s) == b.character(at: b.length - 1 - s)
        {
            s += 1
        }
        guard p + s == b.length else { return false }
        let span = NSRange(location: p, length: c.length - p - s)
        var selected = 1
        if ctx.readable {
            try ctx.axAct("restore_select", event: nil) {
                selected = ctx.selectAndCheck(span)
                return selected
            }
        }
        if selected == 0 {
            try ctx.act("restore_delete", event: nil, keys: [.backspace])
        } else if b.length == 0 && ctx.allowsCopy {
            // Only for a field that held nothing: everything in it is the run's.
            try ctx.act("restore_select_all", event: nil, keys: [.command("a")])
            try ctx.act("restore_delete", event: nil, keys: [.backspace])
        } else if !ctx.readable && NSMaxRange(span) == c.length {
            // A field read by copy got the run's text at its end (readBefore), and the read
            // above left the caret keysFromEnd before that end: go there, then one Delete per
            // character of the text just read. Elsewhere in the field the caret's place could
            // not be checked, so nothing is deleted.
            if ctx.keysFromEnd > 0 {
                try ctx.act(
                    "restore_caret", event: nil,
                    keys: Array(repeating: Key.right, count: ctx.keysFromEnd))
                ctx.keysFromEnd = 0
            }
            try ctx.act(
                "restore_delete", event: nil,
                keys: Array(repeating: Key.backspace, count: c.substring(with: span).count))
        } else {
            return false
        }
        ctx.idle(env.options.quietMs)
        if ctx.provenEmpty { ctx.keysFromEnd = 0 }
        guard let after = try read() else { return nil }
        return ctx.isBefore(after)
    }
}

/// What a batch did, for the menu.
struct BatchResult {
    let urls: [URL]
    let problem: String?  // why it stopped early, if it did
}

/// One batch: one app's plan rows, in plan order (T5). It is handed to its own thread once and
/// used only there, hence unchecked Sendable.
final class Batch: @unchecked Sendable {
    let env: RunEnvironment
    let rows: [PlanRow]
    let runner: Runner
    /// Waits for the author's go in the menu (variant `secure`); false when stopped.
    let waitForGo: () -> Bool
    let askFocusQuestion: Bool
    /// Called on the batch thread before each run: (run number from 1, runs, plan key).
    var onProgress: ((Int, Int, String) -> Void)?

    init(
        env: RunEnvironment, rows: [PlanRow], runner: Runner, askFocusQuestion: Bool,
        waitForGo: @escaping () -> Bool
    ) {
        self.env = env
        self.rows = rows
        self.runner = runner
        self.askFocusQuestion = askFocusQuestion
        self.waitForGo = waitForGo
    }

    /// Rows of a plan the batch cannot play: a way not built yet, or a stream not embedded.
    static func unplayable(_ rows: [PlanRow]) -> [String] {
        rows.filter {
            // T1: the probe runs on every app except Terminal, in the standard variant.
            if $0.way == "probe" {
                return $0.variant != "std" || (try? ProbeFile.embedded()) == nil
            }
            return !WayRegistry.isBuilt(way: $0.way, method: $0.method)
                || (try? TestStream.embedded($0.stream)) == nil
        }.map { $0.runKey }
    }

    func run() -> BatchResult {
        // T7: the input method stays selected from one run that uses it to the next, because an
        // app can miss a quick switch (InputMethod.swift). The author's comes back before a run
        // without it and however the batch ends.
        var selected = false
        defer { if selected { env.inputMethod.end() } }
        var urls: [URL] = []
        var problem: String?
        if env.target.isElectron {
            // T5: an Electron app may get its Accessibility switch set so it can be read; the
            // record's flag means the write succeeded.
            runner.electronSwitchSet = env.target.setElectronSwitch()
            env.log.line("electron switch set: \(runner.electronSwitchSet)")
            // The first time, the app needs a while before it names the focused element: Slack
            // had none after 0.5 s, and VS Code named one after 2 s and another right after that
            // (2026-12-28). So wait until the same one has had focus for half a second.
            let start = env.clock.nowMs()
            var element = env.target.focus().snapshot.element
            var since = start
            while !env.abort.isSet && env.clock.nowMs() - start < env.options.electronWaitMs
                && (element == "none:0" || env.clock.nowMs() - since < 500)
            {
                env.clock.sleepMs(50)
                let now = env.target.focus().snapshot.element
                if now != element { (element, since) = (now, env.clock.nowMs()) }
            }
            env.log.line("focus on \(element) after \(Int(env.clock.nowMs() - start)) ms")
        }
        for (i, row) in rows.enumerated() {
            if env.abort.isSet {
                problem = "stopped by the author"
                break
            }
            if row.variant == "secure" && i > 0 {
                env.log.line("waiting for the author's go before \(row.runKey)")
                if !waitForGo() {
                    problem = "stopped by the author"
                    break
                }
            }
            // The batch's app must still be the frontmost one before a run starts.
            guard env.target.frontmostIs(TestApps.bundleIds[row.app] ?? []) else {
                env.log.line("\(row.runKey): frontmost app is not \(row.app); batch stops")
                problem = "frontmost app changed"
                break
            }
            onProgress?(i + 1, rows.count, row.runKey)
            if selected && !row.usesInputMethod { env.inputMethod.end() }
            selected = row.usesInputMethod
            let outcome = runner.run(row)
            if let u = outcome.recordURL { urls.append(u) }
            if outcome.stopBatch {
                env.log.line("batch stops after \(row.runKey)")
                problem = outcome.problem ?? "stopped"
                break
            }
        }
        // T1 pass condition 4: the author's yes or no, once per batch, into each record.
        if askFocusQuestion, !urls.isEmpty,
            let answer = env.author.askYesNo(
                "Batch finished. Did text appear ONLY in the test field, and nowhere else?")
        {
            for u in urls {
                do {
                    var r = try Store.readJSON(u)
                    // A probe record has no such field (records.py PROBE_FIELDS).
                    guard r["record_type"] as? String == "run" else { continue }
                    r["author_no_text_elsewhere"] = answer
                    try Store.writeJSON(r, to: u)
                } catch {
                    env.log.line("cannot add the focus answer (\(errorSummary(error)))")
                }
            }
        }
        return BatchResult(urls: urls, problem: problem)
    }
}
