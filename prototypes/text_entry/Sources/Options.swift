// Options.swift: the command line of TextEntry (S3-M3 T5).
//
// Why a command line on a menu-bar app: smoke runs on the Mac mini are started by Claude with
// `open ... --args`, and the app is started with `open`, so its working directory is not the
// repository: where records go must be said, not assumed. The flags:
//
//   --repo DIR          the repository root; records go to DIR/out/text_entry/runs/ (T5). The
//                       app remembers it, so later launches with a plain `open` use it too.
//                       Refused with --dry-run, so a dry run never writes into the repository.
//   --out-dir DIR       records go to DIR/runs/ instead (the dry run needs this).
//   --plan smoke|FILE   the plan to play: the smoke plan embedded at build time (default), or
//                       a plan CSV in records.py's format (T9's runs_plan.csv). Not remembered:
//                       each launch plays the smoke plan unless it names another.
//   --start-batch APP   start a batch of APP's plan rows after --delay seconds, only if the
//                       frontmost app is then APP (T5); records say started_by open_flag, and
//                       nobody is asked anything (the focus question stays `not asked`), so
//                       the checker reads them as smoke runs.
//   --ask-author        with --start-batch: the author is at the screen and is asked, as in a
//                       batch started by the hotkey; records say open_flag_asked, and count as
//                       recorded tests (T10).
//   --delay S           seconds before --start-batch starts (default 5).
//   --only KEYS         comma-separated plan keys: play only these rows.
//   --quit-when-done    quit after the --start-batch batch, so `open -W` returns.
//   --pilot             the session is the pilot (T10): its id ends _pilot.
//   --machine M         mac_mini or macbook_pro, overriding the battery check (Record.swift);
//                       needed when the check cannot read the power sources.
//   --key-delay-ms MS   pause after each key event (default 3).
//   --dry-run           play the plan into the in-memory fake field and exit (FakeTarget.swift).
//   --app APP           with --dry-run: only APP's rows.
//   --dry-run-fault K:N with --dry-run: after the Nth event the fake receives in each app's
//                       batch, focus moves to another app (K = focus) or the author stops the
//                       batch (K = author), so the stop paths can be tested without a real app.
//                       With K = lend the author stops it when the Nth sentence is on the
//                       clipboard and its Cmd+V has not been sent.
//   --dry-run-field F   with --dry-run: the fake is a text field (text, the default), a text
//                       area read only by copy (copyonly) or not at all (unreadable), a field
//                       whose selection cannot be read (noselection), one that accepts a
//                       selection and ignores it (stuckselection), one that gives no
//                       value while it is empty, as Notes does (emptyhidden), one whose
//                       text starts selected and that reports a selection change late
//                       (lateselection), one that handles the left arrow late and loses it
//                       when something else arrives first (latecaret), one that ignores
//                       Shift+Option+Right (noword), one like Slack's message field
//                       (electron), one that reads as its grey hint while it is empty
//                       (hint), one that shows the last text event late (latetext), or a
//                       list (list).
//   --dry-run-text T    with --dry-run: the fake already holds T when its batch starts.
//   --dry-run-caret N   with --dry-run-text: the caret is after N UTF-16 units (default: the end).
//   --dry-run-undo-merges T
//                       with --dry-run: undo takes the run's edits back in one step together
//                       with the last edit before the run, which had changed the content from T.
//   --dry-run-secure-input on|off
//                       with --dry-run: force the simulated secure input (default: on exactly
//                       for variant secure).
//   --dry-run-input-source ID
//                       with --dry-run: the selected input source (default: the Mac's).
//   --dry-run-answer yes|no
//                       with --dry-run: the author's answer to every question, the records then
//                       saying open_flag_asked (default: nobody is asked, open_flag).
//
// An unknown argument is an error, so a mistyped flag cannot silently change a batch. The
// one exception is the -psn_ argument older macOS versions add to a Finder launch.
//
// `open` hands --args only to an app it starts: when TextEntry already runs, `open ... --args`
// brings it forward and the arguments are dropped. Quit it first (menu, Quit).

import Foundation

struct Options {
    var dryRun = false
    var outDir: String?
    var repo: String?
    var plan: String?
    var startBatch: String?
    var delay = 5.0
    var only: [String] = []
    var askAuthor = false
    var quitWhenDone = false
    var pilot = false
    var machine: String?
    var keyDelayMs = 3.0
    var app: String?
    var fault: (kind: String, after: Int)?
    var fieldMode = FakeFieldMode.text
    var secureInput: Bool?
    var answer: String?
    var inputSource: String?
    var fieldText = ""
    var fieldCaret: Int?
    var mergedUndo: String?

    static func parse(_ args: [String]) throws -> Options {
        var o = Options()
        var i = 0
        func value(_ flag: String) throws -> String {
            i += 1
            guard i < args.count else { throw ProtoError("\(flag) needs a value") }
            return args[i]
        }
        while i < args.count {
            let a = args[i]
            switch a {
            case "--dry-run": o.dryRun = true
            case "--out-dir": o.outDir = try value(a)
            case "--repo": o.repo = try value(a)
            case "--plan": o.plan = try value(a)
            case "--start-batch": o.startBatch = try value(a)
            case "--delay":
                guard let d = Double(try value(a)), d >= 0 else { throw ProtoError("--delay") }
                o.delay = d
            case "--only":
                o.only = try value(a).split(separator: ",").map(String.init)
            case "--ask-author": o.askAuthor = true
            case "--quit-when-done": o.quitWhenDone = true
            case "--pilot": o.pilot = true
            case "--machine":
                let m = try value(a)
                guard m == "mac_mini" || m == "macbook_pro" else { throw ProtoError("--machine") }
                o.machine = m
            case "--key-delay-ms":
                guard let d = Double(try value(a)), d >= 0 else { throw ProtoError("--key-delay-ms") }
                o.keyDelayMs = d
            case "--app": o.app = try value(a)
            case "--dry-run-fault":
                let parts = try value(a).split(separator: ":").map(String.init)
                guard parts.count == 2, ["focus", "author", "lend"].contains(parts[0]),
                    let n = Int(parts[1]), n > 0
                else { throw ProtoError("--dry-run-fault focus:N, author:N or lend:N") }
                o.fault = (parts[0], n)
            case "--dry-run-field":
                guard let m = FakeFieldMode(rawValue: try value(a)) else {
                    throw ProtoError(
                        "--dry-run-field "
                            + "text|copyonly|unreadable|noselection|stuckselection|emptyhidden|lateselection|latecaret|noword|electron|hint|latetext|list")
                }
                o.fieldMode = m
            case "--dry-run-text": o.fieldText = try value(a)
            case "--dry-run-caret":
                guard let n = Int(try value(a)), n >= 0 else { throw ProtoError("--dry-run-caret") }
                o.fieldCaret = n
            case "--dry-run-undo-merges": o.mergedUndo = try value(a)
            case "--dry-run-secure-input":
                let v = try value(a)
                guard v == "on" || v == "off" else { throw ProtoError("--dry-run-secure-input on|off") }
                o.secureInput = v == "on"
            case "--dry-run-input-source": o.inputSource = try value(a)
            case "--dry-run-answer":
                let v = try value(a)
                guard v == "yes" || v == "no" else { throw ProtoError("--dry-run-answer yes|no") }
                o.answer = v
            default:
                guard a.hasPrefix("-psn_") else { throw ProtoError("unknown argument \(a)") }
            }
            i += 1
        }
        if let app = o.startBatch ?? o.app, TestApps.bundleIds[app] == nil {
            throw ProtoError("unknown app id \(app)")
        }
        if o.askAuthor && o.startBatch == nil {
            // Alone it would change nothing, and the batch would look asked for but not be.
            throw ProtoError("--ask-author needs --start-batch")
        }
        if o.dryRun && o.repo != nil {
            throw ProtoError("--dry-run takes --out-dir, not --repo")
        }
        if let n = o.fieldCaret, n > o.fieldText.utf16.count {
            throw ProtoError("--dry-run-caret is past the end of --dry-run-text")
        }
        let dryOnly = o.app != nil || o.answer != nil || o.inputSource != nil || o.fault != nil || o.fieldMode != .text || o.secureInput != nil
            || !o.fieldText.isEmpty || o.fieldCaret != nil || o.mergedUndo != nil
        if !o.dryRun && dryOnly {
            throw ProtoError("--app and the --dry-run-* flags need --dry-run")
        }
        return o
    }

    /// The records directory: --out-dir, else <repo>/out/text_entry.
    func outURL(rememberedRepo: String?) -> URL? {
        if let d = outDir { return URL(fileURLWithPath: d, isDirectory: true) }
        guard let r = repo ?? rememberedRepo else { return nil }
        return URL(fileURLWithPath: r, isDirectory: true).appendingPathComponent("out/text_entry")
    }
}
