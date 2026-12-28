// InputMethod.swift: TextEntry's side of the `composing` way (S3-M3 T7).
//
// Why a link and not direct calls: only the input method process can set composing text in
// another app's field (ime/main.swift). TextEntry selects that input method as the input source
// for a run, asks it for each change, and puts the author's own input source back at the run's
// end, whatever ended the run. A run is refused when the input method is not enabled, does not
// take the field within startWaitMs, or was built from another commit than TextEntry.

import Carbon
import CryptoKit
import Foundation

protocol InputMethodLink: AnyObject {
    /// Select the input method and wait until it serves a field of `app`; else why not.
    func begin(app: String) -> String?
    /// Show `text` as the composing text, replacing what is composing now; "" removes it.
    func mark(_ text: String) -> String
    /// Commit `text`: over the composing text, or over `range` (UTF-16, from the field's start).
    func insert(_ text: String, over range: NSRange?) -> String
    /// The field's content as the input method's client gives it.
    func read() -> String?
    /// Put the author's input source back. The app with focus may keep the input method, which
    /// passes every key through, until it loses focus.
    func end()
}

enum InputMethodFile {
    static let bundleId = "org.example.inputmethod.TextEntryIME"
    /// sha256 of the installed input method (session.json); nil when it is not installed.
    static var sha256: String? {
        let url = FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent(
            "Library/Input Methods/TextEntryIME.app/Contents/MacOS/TextEntryIME")
        guard let data = try? Data(contentsOf: url) else { return nil }
        return SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
    }
}

final class LiveInputMethod: InputMethodLink {
    private static let startWaitMs = 5000.0
    private static let tryMs = 1000.0
    private static let steadyMs = 300.0
    private static let pauseMs = 500.0
    private var previous: TISInputSource?
    private var app = ""

    func begin(app: String) -> String? {
        self.app = app
        let clock = RealClock()
        let deadline = clock.nowMs() + Self.startWaitMs
        var last = "no_answer"
        // When a background app changes the input source, the app with focus can miss it, or
        // take the input method and drop it 2 ms later (2026-12-27). So the field must stay
        // taken for a moment, and a failed try starts again.
        repeat {
            let selected: Bool? = onMain {
                let filter = [kTISPropertyInputSourceID as String: InputMethodFile.bundleId]
                guard
                    let list = TISCreateInputSourceList(filter as CFDictionary, false)?
                        .takeRetainedValue() as? [TISInputSource], let source = list.first
                else { return nil }
                if self.previous == nil {
                    self.previous = TISCopyCurrentKeyboardInputSource()?.takeRetainedValue()
                }
                return TISSelectInputSource(source) == noErr
            }
            guard let ok = selected else {
                return "the test input method is not enabled in Input Sources"
            }
            if !ok { return "the test input method could not be selected" }
            let tryEnd = clock.nowMs() + Self.tryMs
            var okSince: Double?
            repeat {
                if let r = request(["op": "status"]) {
                    guard r["commit"] as? String == Host.commit, r["dirty"] as? String == "no" else {
                        return "the test input method was built from another commit"
                    }
                    last = r["result"] as? String ?? "no_answer"
                } else {
                    last = "no_answer"
                }
                let now = clock.nowMs()
                if last != "ok" { okSince = nil } else if okSince == nil { okSince = now }
                if let since = okSince, now - since >= Self.steadyMs { return nil }
                clock.sleepMs(20)
            } while clock.nowMs() < tryEnd
            if let p = previous { _ = onMain { TISSelectInputSource(p) } }
            clock.sleepMs(Self.pauseMs)
        } while clock.nowMs() < deadline
        return "the test input method did not take the field (\(last)); select it in the input "
            + "menu by hand and start the batch again"
    }

    func mark(_ text: String) -> String { result(["op": "mark", "text": text]) }

    func insert(_ text: String, over range: NSRange?) -> String {
        var r: [String: Any] = ["op": "insert", "text": text]
        if let range = range {
            r["location"] = range.location
            r["length"] = range.length
        }
        return result(r)
    }

    func read() -> String? { request(["op": "read"])?["text"] as? String }

    func end() {
        guard let p = previous else { return }
        previous = nil
        _ = onMain { TISSelectInputSource(p) }
    }

    private func result(_ r: [String: Any]) -> String {
        request(r)?["result"] as? String ?? "no_answer"
    }

    private func request(_ r: [String: Any]) -> [String: Any]? {
        var r = r
        r["app"] = app
        let name = InputMethodFile.bundleId + ".port"
        guard let port = CFMessagePortCreateRemote(nil, name as CFString),
            let data = try? JSONSerialization.data(withJSONObject: r)
        else { return nil }
        var reply: Unmanaged<CFData>?
        let status = CFMessagePortSendRequest(
            port, 0, data as CFData, 1, 1, CFRunLoopMode.defaultMode.rawValue, &reply)
        guard status == kCFMessagePortSuccess, let out = reply?.takeRetainedValue() else { return nil }
        return try? JSONSerialization.jsonObject(with: out as Data) as? [String: Any]
    }
}

/// The dry run's input method: it works on the fake field and keeps its calls for the trace.
final class FakeInputMethod: InputMethodLink {
    private let field: FakeField
    private(set) var calls: [[String]] = []
    init(field: FakeField) { self.field = field }

    func begin(app: String) -> String? {
        calls.append(["begin"])
        return nil
    }
    func mark(_ text: String) -> String {
        calls.append(["mark", text])
        field.compose(text)
        return "ok"
    }
    func insert(_ text: String, over range: NSRange?) -> String {
        calls.append([range == nil ? "commit" : "replace", text])
        field.commit(text, over: range)
        return "ok"
    }
    func read() -> String? { field.readValue() }
    func end() { calls.append(["end"]) }
}
