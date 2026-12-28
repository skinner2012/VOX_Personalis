// main.swift: TextEntryIME, the test input method of the `composing` way (S3-M3 T7).
//
// Why an input method: `composing` (T1) shows interim text as composing (marked) text, which the
// app underlines and does not yet count as typed, and only an input method can set it. This one
// knows nothing about dictation: TextEntry (../Sources/InputMethod.swift) runs the batch and
// sends one request per change; this process makes the matching call on the text field's client
// and answers with a short result.
//
// Requests are JSON over a CFMessagePort, a local, synchronous channel: the answer arrives after
// the client call has returned, so TextEntry never races it. A request names the app it is for,
// and is refused when the active field belongs to another app. Outside such requests every key
// passes through untouched, so the author can type normally with this input source selected.
//
// Usage: launched by macOS when the input source is selected. `TextEntryIME --register` only
// registers the installed bundle with the system and prints whether it is enabled (build.sh).

import Carbon
import Cocoa
import InputMethodKit

let bundleId = Bundle.main.bundleIdentifier ?? ""
/// TextEntry uses the same name (InputMethod.swift).
let portName = bundleId + ".port"
/// IMKInputSession.h: at the current selection, or over the marked text while there is some.
let here = NSRange(location: NSNotFound, length: NSNotFound)

// The Objective-C name is the one Info.plist gives as InputMethodServerControllerClass.
@objc(TEInputController)
final class TEInputController: IMKInputController {
    /// The controller of the field that has focus; macOS makes one per input session.
    static weak var active: TEInputController?
    private var marked = ""

    override func activateServer(_ sender: Any!) {
        super.activateServer(sender)
        Self.active = self
    }

    override func deactivateServer(_ sender: Any!) {
        if Self.active === self { Self.active = nil }
        super.deactivateServer(sender)
    }

    override func handle(_ event: NSEvent!, client sender: Any!) -> Bool { false }

    /// The app ends the composition (a click elsewhere, another input source): keep the text.
    override func commitComposition(_ sender: Any!) {
        if !marked.isEmpty { insert(marked, at: here) }
    }

    func mark(_ text: String) {
        marked = text
        let end = NSRange(location: (text as NSString).length, length: 0)
        client()?.setMarkedText(text, selectionRange: end, replacementRange: here)
    }

    func insert(_ text: String, at range: NSRange) {
        marked = ""
        client()?.insertText(text, replacementRange: range)
    }

    /// The whole document as the client gives it, or nil.
    func read() -> String? {
        guard let c = client() else { return nil }
        let n = c.length()
        if n == 0 { return "" }
        guard n != NSNotFound, n > 0 else { return nil }
        // Never nil: InputMethodKit writes the range without a check, and crashes (2026-12-27).
        var actual = NSRange()
        return c.string(from: NSRange(location: 0, length: n), actualRange: &actual)
    }
}

/// One request. The result names: ok, no_field, other_app, no_text, bad_request.
func answer(_ request: [String: Any]) -> [String: Any] {
    let info = Bundle.main.infoDictionary
    var out: [String: Any] = [
        "commit": info?["TEPrototypeCommit"] as? String ?? "",
        "dirty": info?["TEBuildDirty"] as? String ?? "yes",
    ]
    guard let field = TEInputController.active, let client = field.client() else {
        out["result"] = "no_field"
        return out
    }
    guard client.bundleIdentifier() == request["app"] as? String else {
        out["result"] = "other_app"
        return out
    }
    out["result"] = "ok"
    switch (request["op"] as? String, request["text"] as? String) {
    case ("status", _): break
    case ("mark", let text?): field.mark(text)
    case ("insert", let text?):
        var range = here
        if let at = request["location"] as? Int, let n = request["length"] as? Int {
            range = NSRange(location: at, length: n)
        }
        field.insert(text, at: range)
    case ("read", _):
        if let text = field.read() { out["text"] = text } else { out["result"] = "no_text" }
    default: out["result"] = "bad_request"
    }
    return out
}

func register() -> Int32 {
    let status = TISRegisterInputSource(Bundle.main.bundleURL as CFURL)
    guard status == noErr else {
        print("register: failed (\(status))")
        return 1
    }
    let filter = [kTISPropertyInputSourceID as String: bundleId] as CFDictionary
    func count(_ all: Bool) -> Int {
        (TISCreateInputSourceList(filter, all)?.takeRetainedValue() as? [TISInputSource])?.count ?? 0
    }
    print("input source: registered \(count(true) > 0 ? "yes" : "no"), enabled \(count(false) > 0 ? "yes" : "no")")
    return 0
}

if CommandLine.arguments.contains("--register") { exit(register()) }

let server = IMKServer(
    name: Bundle.main.infoDictionary?["InputMethodConnectionName"] as? String,
    bundleIdentifier: bundleId)

// The callback runs on the main run loop, where IMK's client calls belong.
let port = CFMessagePortCreateLocal(
    nil, portName as CFString,
    { _, _, data, _ in
        let request = data.flatMap { try? JSONSerialization.jsonObject(with: $0 as Data) }
        let reply = answer(request as? [String: Any] ?? [:])
        guard let out = try? JSONSerialization.data(withJSONObject: reply) else { return nil }
        return Unmanaged.passRetained(out as CFData)
    }, nil, nil)
if let port = port {
    CFRunLoopAddSource(CFRunLoopGetMain(), CFMessagePortCreateRunLoopSource(nil, port, 0), .commonModes)
}
NSApplication.shared.run()
_ = server
