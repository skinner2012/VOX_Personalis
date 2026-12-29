// main.swift: TextEntry's entry point (S3-M3 T5).
//
// Two modes. With --dry-run the app plays the plan into the in-memory fake field, writes its
// records and session.json through the same code as a live run, prints one line per record
// and exits; it needs no window server permission and sends no event to any app. Without it,
// the app runs as a menu-bar app (LSUIElement; MenuApp.swift).

import AppKit
import ApplicationServices

enum DryRun {
    /// Exit codes: 0 every row has its record; 3 a batch stopped early (a fault, a refusal or
    /// a stop: its last record says why); 1 nothing could be played; 2 bad arguments.
    static func main(_ o: Options) -> Int32 {
        guard let out = o.outURL(rememberedRepo: nil) else {
            print("dry run: give --out-dir")
            return 2
        }
        do {
            var rows = try Plan.load(o.plan ?? "smoke")
            if let app = o.app { rows = rows.filter { $0.app == app } }
            if !o.only.isEmpty { rows = rows.filter { o.only.contains($0.runKey) } }
            let bad = Batch.unplayable(rows)
            guard bad.isEmpty, !rows.isEmpty else {
                print("dry run: nothing to play, or rows of ways not built yet: \(bad)")
                return 1
            }
            guard let commit = Host.commit else {
                print("dry run: Info.plist holds no commit; build with build.sh")
                return 1
            }
            guard let machine = o.machine ?? Host.detectMachine() else {
                print("dry run: cannot tell which Mac this is; give --machine")
                return 1
            }
            guard let sha = Host.launchBinarySha256 else {
                print("dry run: cannot read the app's own binary")
                return 1
            }
            let (sid, dir) = try Store.newSession(out: out, pilot: o.pilot)
            let prov = Provenance(
                sessionId: sid, machine: machine, macosVersion: Host.macosVersion,
                commit: commit, binarySha256: sha,
                startedBy: o.answer == nil ? "open_flag" : "open_flag_asked")
            try Store.writeJSON(
                Store.sessionJSON(
                    prov, accessibilityGranted: AXIsProcessTrusted(), imeSha256: nil),
                to: dir.appendingPathComponent("session.json"))
            let log = EventLog(out: out, echo: false)
            var urls: [URL] = []
            var stopped = false
            // One batch per app, in the order the plan first names each app.
            var apps: [String] = []
            for r in rows where !apps.contains(r.app) { apps.append(r.app) }
            for app in apps {
                let clipboard = FakeClipboard()
                var options = HarnessOptions()
                options.keyDelayMs = o.keyDelayMs
                let field = FakeField(
                    clipboard: clipboard, mode: o.fieldMode, content: o.fieldText,
                    caret: o.fieldCaret, mergedUndo: o.mergedUndo)
                let inputMethod = FakeInputMethod(field: field)
                let abort = AbortFlag()
                let window = FakeWindow()
                if let fault = o.fault {
                    clipboard.onLend = { n in
                        if fault.kind == "lend" && n == fault.after { abort.set() }
                    }
                    field.onPost = { [unowned field] n in
                        guard fault.kind != "lend", n == fault.after else { return }
                        field.faultAt = n
                        if fault.kind == "focus" { field.focusLost = true } else { abort.set() }
                    }
                }
                let env = RunEnvironment(
                    target: field, clipboard: clipboard,
                    clock: VirtualClock(), system: DryRunSystem(forced: o.secureInput, source: o.inputSource),
                    author: o.answer.map { FakeAuthor(answer: $0) } ?? NoAuthor(), abort: abort, options: options, log: log,
                    window: window, inputMethod: inputMethod)
                let runner = Runner(env: env, provenance: prov, out: out, sessionDir: dir)
                let batch = Batch(
                    env: env, rows: rows.filter { $0.app == app }, runner: runner,
                    askFocusQuestion: o.answer != nil, waitForGo: { true })
                let result = batch.run()
                urls += result.urls
                // What the fake received, by kind, and the text left in it, for the tests of
                // "nothing after a stop" and "restored exactly".
                var trace = field.traceJSON
                trace["app"] = app
                trace["window"] = window.shown
                trace["ime"] = inputMethod.calls
                try Store.writeJSON(trace, to: out.appendingPathComponent("dryrun_trace_\(app).json"))
                if let p = result.problem {
                    stopped = true
                    FileHandle.standardError.write("dry run: \(app) batch stopped: \(p)\n".data(using: .utf8)!)
                }
            }
            for u in urls { print("\(sid)/\(u.lastPathComponent)") }
            return stopped ? 3 : (urls.count == rows.count ? 0 : 1)
        } catch {
            print("dry run: \(errorSummary(error))")
            return 1
        }
    }
}

let parsed: Options
do {
    parsed = try Options.parse(Array(CommandLine.arguments.dropFirst()))
} catch {
    FileHandle.standardError.write("TextEntry: \(error)\n".data(using: .utf8)!)
    exit(2)
}

if parsed.dryRun {
    exit(DryRun.main(parsed))
}

// Top-level code runs on the main thread; say so, since the controller is main-actor bound.
MainActor.assumeIsolated {
    let application = NSApplication.shared
    // The delegate property is weak; this local keeps the controller alive while run() runs.
    let controller = AppController(options: parsed)
    application.delegate = controller
    // A menu-bar app: no Dock icon, and it never takes focus from the field under test.
    application.setActivationPolicy(.accessory)
    application.run()
    _ = controller
}
