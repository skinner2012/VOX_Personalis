// Model.swift: the stream files, the run plan and the run keys, read exactly as
// scripts/text_entry reads them (S3-M3 T5).
//
// Why a second reader in Swift: the app plays streams and writes records on a Mac where the
// Python checker runs only afterwards. The rules here are a subset of those in streams.py and
// records.py (named next to each): enough that the app refuses a plan or stream it cannot play
// faithfully. check-run applies all of them to the records afterwards. The streams
// and the smoke plan come from Embedded.swift, which build.sh generates from the repository's
// own files, so the app cannot play a stream other than the one check-run compares against.

import Foundation

struct ProtoError: Error, CustomStringConvertible {
    let description: String
    init(_ message: String) { description = message }
}

// MARK: - Streams (streams.py, "Files next to this module")

struct StreamEvent {
    let index: Int
    let tMs: Int
    let type: String  // interim, final, polish, caret_move
    let sentence: Int
    let text: String
    let confirmed: Int
    let charsLeft: Int
}

struct TestStream {
    let streamId: String
    let kind: String
    let prefix: String
    let suffix: String
    let events: [StreamEvent]

    static func parse(_ data: Data) throws -> TestStream {
        guard let obj = try JSONSerialization.jsonObject(with: data) as? [String: Any],
            let sid = obj["stream_id"] as? String, let kind = obj["kind"] as? String,
            let prefix = obj["prefix"] as? String, let suffix = obj["suffix"] as? String,
            let raw = obj["events"] as? [[String: Any]]
        else { throw ProtoError("stream: not the format of streams.py") }
        var events: [StreamEvent] = []
        for (i, e) in raw.enumerated() {
            guard let t = e["t_ms"] as? Int, let type = e["type"] as? String else {
                throw ProtoError("stream \(sid): event \(i) lacks t_ms or type")
            }
            events.append(
                StreamEvent(
                    index: i, tMs: t, type: type, sentence: e["sentence"] as? Int ?? -1,
                    text: e["text"] as? String ?? "", confirmed: e["confirmed"] as? Int ?? 0,
                    charsLeft: e["chars_left"] as? Int ?? 0))
        }
        return TestStream(streamId: sid, kind: kind, prefix: prefix, suffix: suffix, events: events)
    }

    /// The stream of this id, from the copy build.sh embedded.
    static func embedded(_ id: String) throws -> TestStream {
        guard let b64 = Embedded.streams[id], let data = Data(base64Encoded: b64) else {
            throw ProtoError("no embedded stream \(id)")
        }
        let s = try parse(data)
        // streams.py check_stream_file: a file named after a stream id holds that stream.
        guard s.streamId == id else { throw ProtoError("embedded \(id) holds another stream") }
        return s
    }
}

// MARK: - Plan (records.py PLAN_COLUMNS, read_plan)

/// T1's ways and their methods (streams.py WAY_METHODS); the probe (T8) uses its routes.
let wayMethods: [String: [String]] = [
    "floating_at_final": ["keys", "ax"],
    "floating_after_polish": ["paste"],
    "confirmed": ["keys", "ax"],
    "interim": ["keys", "ax"],
    "composing": ["imk"],
    "confirmed_with_window": ["keys", "ax"],
    "probe": ["ax", "keys", "imk"],
]

struct PlanRow {
    let runKey: String  // the plan key, without the attempt
    let app: String
    let variant: String
    let way: String
    let method: String
    let stream: String
    let expectedFailure: Bool
    let recordedOnly: Bool
    let fallback: Bool

    func runKey(attempt: Int) -> String { "\(runKey)__a\(attempt)" }
    /// `composing` and the probe's `imk` route.
    var usesInputMethod: Bool { method == "imk" }
}

enum Plan {
    static let variants = ["std", "zh_input", "secure"]

    static let columns = [
        "run_key", "app", "variant", "way", "method", "stream", "expected_failure",
        "recorded_only", "fallback",
    ]

    /// A plan CSV in records.py's format. Values hold no comma or quote (they are ids and
    /// yes/no), so a plain split is the whole CSV dialect needed.
    static func parse(_ text: String) throws -> [PlanRow] {
        var lines = text.split(whereSeparator: \.isNewline).map(String.init)
        guard !lines.isEmpty, lines.removeFirst().split(separator: ",").map(String.init) == columns
        else { throw ProtoError("plan: columns must be \(columns)") }
        var rows: [PlanRow] = []
        var seen: Set<String> = []
        for (n, line) in lines.enumerated() where !line.isEmpty {
            let f = line.split(separator: ",", omittingEmptySubsequences: false).map(String.init)
            guard f.count == columns.count else { throw ProtoError("plan line \(n + 2): bad row") }
            guard f[0] == [f[1], f[2], f[3], f[4], f[5]].joined(separator: "__") else {
                throw ProtoError("plan line \(n + 2): run_key does not match its columns")
            }
            guard TestApps.bundleIds[f[1]] != nil, wayMethods[f[3]]?.contains(f[4]) == true else {
                throw ProtoError("plan line \(n + 2): unknown app, way or method")
            }
            // records.py VARIANTS and streams.py STREAM_IDS (the embedded files), plus the probe.
            guard variants.contains(f[2]) else {
                throw ProtoError("plan line \(n + 2): variant is not one of \(variants)")
            }
            guard Embedded.streams[f[5]] != nil || (f[3] == "probe" && f[5] == "probe") else {
                throw ProtoError("plan line \(n + 2): unknown stream")
            }
            // T1: Terminal is only ever the field expected to fail; a standard row there would
            // type into a shell.
            guard f[1] != "terminal" || f[2] == "secure" else {
                throw ProtoError("plan line \(n + 2): a Terminal row must be variant secure")
            }
            guard !seen.contains(f[0]) else {
                throw ProtoError("plan line \(n + 2): run_key appears twice")
            }
            seen.insert(f[0])
            func flag(_ s: String) throws -> Bool {
                guard s == "yes" || s == "no" else { throw ProtoError("plan line \(n + 2): flag") }
                return s == "yes"
            }
            rows.append(
                PlanRow(
                    runKey: f[0], app: f[1], variant: f[2], way: f[3], method: f[4], stream: f[5],
                    expectedFailure: try flag(f[6]), recordedOnly: try flag(f[7]),
                    fallback: try flag(f[8])))
        }
        return rows
    }

    static func smoke() throws -> [PlanRow] {
        guard let data = Data(base64Encoded: Embedded.smokePlan),
            let text = String(data: data, encoding: .utf8)
        else { throw ProtoError("no embedded smoke plan") }
        return try parse(text)
    }

    static func load(_ choice: String) throws -> [PlanRow] {
        if choice == "smoke" { return try smoke() }
        return try parse(String(contentsOfFile: choice, encoding: .utf8))
    }
}

// MARK: - Apps (records.py APPS)

enum TestApps {
    /// The bundle ids each T1 app id may have; the batch runs only when the frontmost app has
    /// one of them, so a batch can never type into an app it was not chosen for.
    static let bundleIds: [String: [String]] = [
        "textedit": ["com.apple.TextEdit"],
        "notes": ["com.apple.Notes"],
        "slack": ["com.tinyspeck.slackmacgap"],
        "notion": ["notion.id"],
        "vscode_claude_code": ["com.microsoft.VSCode"],
        "terminal": ["com.apple.Terminal"],
    ]

    /// T5: Cmd+A and Cmd+C are never sent in Terminal (T1, "Field expected to fail").
    static func allowsCopy(_ app: String) -> Bool { app != "terminal" }
}

// MARK: - Text helpers

/// check.py `_EQUAL_CHARS`: typographic quotes and dashes and the no-break space, each mapped
/// to its plain form. Every mapping is one UTF-16 unit to one, so offsets do not move.
private let equalChars: [Character: Character] = [
    "\u{2018}": "'", "\u{2019}": "'", "\u{201A}": "'", "\u{201B}": "'",
    "\u{201C}": "\"", "\u{201D}": "\"", "\u{201E}": "\"", "\u{201F}": "\"",
    "\u{2010}": "-", "\u{2011}": "-", "\u{2012}": "-", "\u{2013}": "-", "\u{2014}": "-",
    "\u{2015}": "-", "\u{00A0}": " ",
]

extension String {
    /// The NFC form; text the app writes and compares is NFC, as T1's comparison is.
    var nfc: String { precomposedStringWithCanonicalMapping }
    /// T1 pass condition 1's comparison form (check.py `normalize`, except that a trailing
    /// line break is kept, so offsets stay valid): an app's smart quotes do not make a word
    /// that check-run counts as right look unseen, unrestored or unchanged here.
    var comparable: String { String(nfc.map { equalChars[$0] ?? $0 }) }
    /// check.py `normalize` whole, with one trailing line break dropped: for comparing two
    /// complete texts (the prepared field), never for offsets.
    var equalForm: String {
        var c = comparable
        // "\r\n" is one Character in Swift, as it is one line break in check.py.
        if let last = c.last, ["\n", "\r", "\r\n", "\u{2028}", "\u{2029}"].contains(last) { c.removeLast() }
        return c
    }
    /// Nothing but one line break, as some editors give for an empty field.
    var isOneLineBreak: Bool { count == 1 && equalForm.isEmpty }
    var utf16Count: Int { utf16.count }
    func utf16Prefix(_ n: Int) -> String {
        let ns = self as NSString
        return ns.substring(to: min(max(n, 0), ns.length))
    }
}

/// Characters an identifier field may hold (records.py _ID_RE); anything else becomes "_",
/// so an app's version string or an element's role never breaks the record format.
func identifier(_ s: String) -> String {
    let allowed = Set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_.:-")
    let out = String(s.map { allowed.contains($0) ? $0 : "_" })
    return out.isEmpty ? "unknown" : out
}

/// A bundle id in the form records.py _BUNDLE_RE accepts: letters, digits, dots and hyphens,
/// starting with a letter or digit. Another character becomes "-", so an odd bundle id is
/// still recorded (recognisably) instead of breaking the record.
func bundleIdentifier(_ s: String?) -> String {
    let allowed = Set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.-")
    var out = String((s ?? "").map { allowed.contains($0) ? $0 : "-" })
    if out.isEmpty { return "unknown" }
    if let f = out.first, f == "." || f == "-" { out = "x" + out }
    return out
}
