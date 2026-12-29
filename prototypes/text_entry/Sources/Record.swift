// Record.swift: sessions, attempts, provenance and JSON writing for run records (S3-M3 T5).
//
// Why here and not in the runner: T6-T8 write records of the same session with the same
// provenance (T8 writes probe records, whose common fields are these). The format is the one
// scripts/text_entry/records.py checks (COMMON_FIELDS, RUN_FIELDS, SESSION_FIELDS); no key is
// written that records.py does not know, and no filesystem path, host name or user name is
// written at all: the output directory is chosen by the caller and never named in a record.
//
// Layout on disk (T4, T10): <out>/runs/<session id>/session.json and
// <out>/runs/<session id>/<run key>.json, the run key ending __a<attempt>.

import CryptoKit
import Foundation
import IOKit.ps

/// What every record of a session says about where it was made.
struct Provenance {
    let sessionId: String
    let machine: String  // macbook_pro or mac_mini (records.py MACHINES)
    let macosVersion: String
    let commit: String
    let binarySha256: String
    let startedBy: String  // open, open_flag or open_flag_asked (records.py STARTED_BY)

    var prototypeJSON: [String: Any] {
        ["bundle_id": "org.example.textentry", "binary_sha256": binarySha256, "started_by": startedBy]
    }
}

enum Host {
    static var macosVersion: String {
        let v = ProcessInfo.processInfo.operatingSystemVersion
        return v.patchVersion > 0
            ? "\(v.majorVersion).\(v.minorVersion).\(v.patchVersion)"
            : "\(v.majorVersion).\(v.minorVersion)"
    }

    /// The machine id of T4. The Mac mini has no internal battery and the MacBook Pro has one;
    /// the model identifier does not tell them apart on recent Macs ("MacNN,M" for both). nil
    /// when the power sources cannot be read: then a guess would make the record untrue, so
    /// the caller refuses unless --machine says which Mac it is.
    static func detectMachine() -> String? {
        guard let info = IOPSCopyPowerSourcesInfo()?.takeRetainedValue(),
            let list = IOPSCopyPowerSourcesList(info)?.takeRetainedValue() as? [CFTypeRef]
        else { return nil }
        for ps in list {
            if let d = IOPSGetPowerSourceDescription(info, ps)?.takeUnretainedValue()
                as? [String: Any],
                d[kIOPSTypeKey] as? String == kIOPSInternalBatteryType
            {
                return "macbook_pro"
            }
        }
        return "mac_mini"
    }

    /// The commit build.sh wrote into Info.plist; nil if it is not a commit id.
    static var commit: String? {
        guard let c = Bundle.main.object(forInfoDictionaryKey: "TEPrototypeCommit") as? String,
            c.count >= 7, c.count <= 40, c.allSatisfy({ "0123456789abcdef".contains($0) })
        else { return nil }
        return c
    }

    /// Whether build.sh built from a tree with uncommitted changes to the prototype or the
    /// streams: then the commit does not say what was built, and live batches refuse.
    static var buildDirty: Bool {
        (Bundle.main.object(forInfoDictionaryKey: "TEBuildDirty") as? String) != "no"
    }

    /// sha256 of the executable on disk now (T4: the prototype's binary sha256); nil when it
    /// cannot be read. build.sh embeds the streams in the binary, so it also pins the streams.
    static func currentBinarySha256() -> String? {
        guard let url = Bundle.main.executableURL, let data = try? Data(contentsOf: url) else {
            return nil
        }
        return SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
    }

    /// The sha256 at launch, before any batch: the binary that is running. A live batch
    /// refuses when the binary on disk no longer has it (a rebuild under a running app).
    static let launchBinarySha256: String? = currentBinarySha256()
}

enum Store {
    /// The local date a session id starts with. A session belongs to one day (T4's id), so the
    /// menu app starts a new session when a batch starts on a later day than its session.
    static func localDay(_ date: Date = Date()) -> String {
        let f = DateFormatter()
        f.locale = Locale(identifier: "en_US_POSIX")
        f.dateFormat = "yyyy-MM-dd"
        return f.string(from: date)
    }

    static func runsDir(_ out: URL) -> URL { out.appendingPathComponent("runs", isDirectory: true) }

    /// A new session id `<date>_<n>` (with `_pilot` for the pilot, T10) and its directory.
    /// n is one more than the largest n of that date already under runs/, so sessions of a day
    /// never collide, pilot or not.
    static func newSession(out: URL, pilot: Bool, date: Date = Date()) throws -> (String, URL) {
        let day = localDay(date)
        let runs = runsDir(out)
        try FileManager.default.createDirectory(at: runs, withIntermediateDirectories: true)
        let names = (try? FileManager.default.contentsOfDirectory(atPath: runs.path)) ?? []
        var n = 0
        for name in names where name.hasPrefix(day + "_") {
            let rest = name.dropFirst(day.count + 1).split(separator: "_").first ?? ""
            n = max(n, Int(rest) ?? 0)
        }
        let id = "\(day)_\(n + 1)" + (pilot ? "_pilot" : "")
        let dir = runs.appendingPathComponent(id, isDirectory: true)
        try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        return (id, dir)
    }

    /// T4: the attempt counts from 1 over every session, so a run again is attempt n+1.
    static func nextAttempt(out: URL, planKey: String) -> Int {
        let runs = runsDir(out)
        var n = 0
        let fm = FileManager.default
        for session in (try? fm.contentsOfDirectory(atPath: runs.path)) ?? [] {
            let dir = runs.appendingPathComponent(session).path
            for file in (try? fm.contentsOfDirectory(atPath: dir)) ?? []
            where file.hasPrefix(planKey + "__a") && file.hasSuffix(".json")
                && !file.hasSuffix(".verdict.json")
            {
                let num = file.dropFirst(planKey.count + 3).dropLast(5)
                n = max(n, Int(num) ?? 0)
            }
        }
        return n + 1
    }

    static func writeJSON(_ obj: Any, to url: URL) throws {
        // Sorted keys for stable diffs; slashes and non-ASCII as written ("café").
        var data = try JSONSerialization.data(
            withJSONObject: obj, options: [.prettyPrinted, .sortedKeys, .withoutEscapingSlashes])
        data.append(0x0A)
        try data.write(to: url, options: .atomic)
    }

    static func readJSON(_ url: URL) throws -> [String: Any] {
        guard let obj = try JSONSerialization.jsonObject(with: Data(contentsOf: url)) as? [String: Any]
        else { throw ProtoError("not a JSON object") }
        return obj
    }

    /// records.py SESSION_FIELDS. ime_sha256 is null when no test input method is installed.
    static func sessionJSON(
        _ p: Provenance, accessibilityGranted: Bool, imeSha256: String?
    ) -> [String: Any] {
        [
            "session_id": p.sessionId, "machine": p.machine, "macos_version": p.macosVersion,
            "prototype_commit": p.commit, "app_sha256": p.binarySha256, 
            "ime_sha256": imeSha256.map { $0 as Any } ?? NSNull(),
            "accessibility_granted": accessibilityGranted,
        ]
    }
}

/// A line-per-event log of the app, next to the runs, for whoever started a batch to see what
/// happened. It holds ids, counts and reasons only, never text read from a field.
final class EventLog {
    private let url: URL?
    private let lock = NSLock()
    let echo: Bool

    init(out: URL?, echo: Bool) {
        self.echo = echo
        if let out = out {
            try? FileManager.default.createDirectory(at: out, withIntermediateDirectories: true)
            url = out.appendingPathComponent("app.log")
        } else {
            url = nil
        }
    }

    /// Local time with its offset, as the author reads the clock while watching a batch.
    private static let stamp: DateFormatter = {
        let f = DateFormatter()
        f.locale = Locale(identifier: "en_US_POSIX")
        f.dateFormat = "yyyy-MM-dd'T'HH:mm:ss.SSSxxx"
        return f
    }()

    /// Lines that could not be written: the menu shows the count.
    private var failed = 0
    var failures: Int {
        lock.lock()
        defer { lock.unlock() }
        return failed
    }

    func line(_ s: String) {
        lock.lock()
        defer { lock.unlock() }
        let stamp = Self.stamp.string(from: Date())
        let text = "\(stamp) \(s)\n"
        if echo { FileHandle.standardError.write(text.data(using: .utf8)!) }
        guard let url = url, let data = text.data(using: .utf8) else { return }
        do {
            if let h = try? FileHandle(forWritingTo: url) {
                defer { try? h.close() }
                try h.seekToEnd()
                try h.write(contentsOf: data)
            } else {
                try data.write(to: url)
            }
        } catch {
            failed += 1
        }
    }
}
