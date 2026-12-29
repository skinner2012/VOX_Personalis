// Probe.swift: the [R13] probe (S3-M3 T8): can the tool read, select and change text that is
// already in the field?
//
// Why: a voice command ("change morning to afternoon") needs that access, and each way of
// entering text comes with its own. No command exists yet; only the access is tried, over the
// three routes of T1: `ax` (Accessibility), `keys` (key events and the clipboard) and `imk`
// (the input method's client, T7). It runs on the same harness as the ways (Runner.swift):
// the same checks before the first key, the same preparation, restore and safety rules.
//
// Per case of probe.json (T3): prepare the field (prefix, one finished sentence, suffix, the
// caret after the sentence, where dictation leaves it), read it, select the target, replace it,
// read the field back, and restore it, so that every case starts from the same field.
//
// Readings made here (listed in the ticket, T8 "Readings"):
// - `yes`: the route did it and a read-back shows it. `no`: the route answered or sent its keys
//   and the field shows otherwise. `not available`: the route has no such call, the app does not
//   support it, or an earlier step rules it out.
// - Nothing is replaced unless the selection read back as the target: the next key would
//   change other text. `imk` names the range in the replacing call instead; an input method
//   has no call that selects, so its `select` is `not available`. It first finds the target at
//   that range in the client's text; where the client gives none, it replaces nothing (author,
//   2026-12-28).
// - `keys` moves the caret with one Left per character, since apps differ on where Option+Left
//   stops ("follow-up"), then selects with Shift+Option+Right, once per word. Its read is
//   Cmd+A and Cmd+C, and it reads the selection back with Cmd+C.
// - The read-back after a replacement comes from Accessibility where it can read the field,
//   whatever the route: it is the evidence, not part of the route.

import Foundation

/// probe.json, from the copy build.sh embedded (streams.py load_probe).
struct ProbeFile {
    struct Case {
        let id: String
        let start: Int  // UTF-16 units into `field`, which holds only BMP characters
        let target: String
        let replacement: String
        let expected: String
    }

    let prefix: String
    let sentence: String
    let suffix: String
    let field: String
    let cases: [Case]

    /// Where dictation leaves the caret: after the finished sentence.
    var caret: Int { (prefix + " " + sentence).utf16Count }

    static func embedded() throws -> ProbeFile {
        guard let data = Data(base64Encoded: Embedded.probe),
            let obj = try JSONSerialization.jsonObject(with: data) as? [String: Any],
            let prefix = obj["prefix"] as? String, let sentence = obj["sentence"] as? String,
            let suffix = obj["suffix"] as? String, let field = obj["field"] as? String,
            let raw = obj["cases"] as? [[String: Any]]
        else { throw ProtoError("probe: not the format of streams.py") }
        let cases = try raw.map { c -> Case in
            guard let id = c["case_id"] as? String, let start = c["start"] as? Int,
                let target = c["target"] as? String, let new = c["replacement"] as? String,
                let expected = c["expected"] as? String,
                start >= 0, start + target.utf16Count <= field.utf16Count,
                (field as NSString).substring(
                    with: NSRange(location: start, length: target.utf16Count)) == target
            else { throw ProtoError("probe: a case does not fit the field") }
            return Case(id: id, start: start, target: target, replacement: new, expected: expected)
        }
        return ProbeFile(
            prefix: prefix, sentence: sentence, suffix: suffix, field: field, cases: cases)
    }
}

/// What one case found (records.py _PROBE_CASE). A case the run never reached stays
/// `not available`: the record must hold all three.
private struct ProbeResult {
    struct Op {
        var result = "not available"
        var readBack: [String: Any]?
        var json: [String: Any] {
            ["result": result, "read_back": readBack.map { $0 as Any } ?? NSNull()]
        }
    }

    let id: String
    var read = Op()
    var select = Op()
    var replace = Op()
    var extent = "none"

    var json: [String: Any] {
        [
            "case_id": id, "read": read.json, "select": select.json, "replace": replace.json,
            "read_extent": extent,
        ]
    }
}

extension Runner {
    func runProbe(_ row: PlanRow) -> RunOutcome {
        let runKey = row.runKey(attempt: Store.nextAttempt(out: out, planKey: row.runKey))
        env.log.line("run started \(runKey)")
        guard let probe = try? ProbeFile.embedded() else {
            env.log.line("\(runKey): not run, no probe file")
            return RunOutcome(
                recordURL: nil, stoppedBy: nil, stopBatch: true, problem: "no probe file")
        }
        let ctx = RunContext(
            env: env, row: row,
            stream: TestStream(
                streamId: "probe", kind: "probe", prefix: probe.prefix, suffix: probe.suffix,
                events: []))
        ctx.preparation = probe.field
        ctx.preparedCaret = probe.caret
        var start = startState(row)
        var results = probe.cases.map { ProbeResult(id: $0.id) }
        var stop: RunStop?
        do {
            try checkStart(ctx, &start)
            try ctx.readBefore()
            for (i, c) in probe.cases.enumerated() {
                if i > 0 {
                    guard try restore(ctx) == true else {
                        throw RunStop.error("the field was not restored after a case")
                    }
                }
                try ctx.prepare()
                try ctx.awaitPrepared()
                try play(c, of: probe, ctx: ctx, into: &results[i])
            }
            try ctx.checkAbort()
        } catch let s as RunStop {
            stop = s
        } catch {
            stop = .error(errorSummary(error))
        }
        var record = commonRecord(ctx, start, type: "probe", runKey: runKey, stop: stop)
        record["route"] = row.method
        record["cases"] = results.map { $0.json }
        for r in results {
            env.log.line(
                "\(runKey): \(r.id): read \(r.read.result) (\(r.extent)), select "
                    + "\(r.select.result), replace \(r.replace.result)")
        }
        return finish(record, ctx: ctx, runKey: runKey, stop: stop)
    }

    private func play(
        _ c: ProbeFile.Case, of probe: ProbeFile, ctx: RunContext, into r: inout ProbeResult
    ) throws {
        guard let whole = ctx.around(probe.field), let want = ctx.around(c.expected),
            let base = ctx.caret16
        else { throw RunStop.error("the content before preparation is unknown") }
        let route = ctx.row.method
        let span = NSRange(location: base + c.start, length: c.target.utf16Count)

        // Read.
        var got: String?
        switch route {
        case "ax": got = env.target.readValue()
        case "imk": got = env.inputMethod.read()
        default: if case .text(let v) = try ctx.readByCopy(event: nil) { got = v }
        }
        if let v = got {
            r.read.readBack = ctx.readBack(route == "keys" ? "copy" : route, v)
            r.read.result = v.comparable.contains(c.target.comparable) ? "yes" : "no"
            r.extent = v.equalForm == whole.equalForm ? "all" : (v.isEmpty ? "none" : "part")
        }

        // Select, and replace only what is known to be the target.
        switch route {
        case "ax":
            var code = 0
            try ctx.axAct("probe_select", event: nil) {
                code = ctx.selectAndCheck(span)
                return code
            }
            if code != 0 {
                r.select.result = Self.axResult(code)
            } else if let t = env.target.readSelectedText() {
                r.select.readBack = ctx.readBack("ax", t)
                r.select.result = t.comparable == c.target.comparable ? "yes" : "no"
            }
            guard r.select.result == "yes" else { return }
            try ctx.axAct("probe_replace", event: nil) {
                code = env.target.setSelectedText(c.replacement)
                return code
            }
            if code != 0 {
                r.replace.result = Self.axResult(code)
                r.replace.readBack = try readField(ctx, until: nil, after: c, in: probe)
                return
            }
        case "imk":
            // The client's text says whether its offsets are the ones counted here; without it
            // nothing is replaced (author, 2026-12-28).
            guard let v = got as NSString?, NSMaxRange(span) <= v.length,
                v.substring(with: span) == c.target
            else { return }
            try ctx.imeAct("probe_replace", event: nil) {
                env.inputMethod.insert(c.replacement, over: span)
            }
        default:
            let field = probe.field as NSString
            let back = field.substring(
                with: NSRange(location: c.start, length: probe.caret - c.start)).count
            try ctx.act("probe_move", event: nil, keys: Array(repeating: .left, count: back))
            ctx.keysFromEnd += back
            let words = c.target.components(separatedBy: " ").count
            try ctx.act(
                "probe_select", event: nil, keys: Array(repeating: .selectWordRight, count: words))
            let copied = try ctx.copySelection(event: nil)
            r.select.result = "no"
            if case .text(let t) = copied {
                r.select.readBack = ctx.readBack("copy", t)
                // The same word can stand elsewhere in the field: where the range can be read,
                // it must be the target's too.
                let place = ctx.readable ? env.target.readSelection() : nil
                if t.comparable == c.target.comparable && (place ?? span) == span {
                    r.select.result = "yes"
                }
            }
            guard r.select.result == "yes" else { return }
            try ctx.act(
                "probe_replace", event: nil,
                keys: Typing.events(c.replacement).map { Key.text($0) })
        }
        let after = try readField(ctx, until: want, after: c, in: probe)
        r.replace.readBack = after
        if let t = after?["text"] as? String {
            r.replace.result = t.equalForm == want.equalForm ? "yes" : "no"
        }
    }

    /// The field after a replacement: through Accessibility, waiting for `want` to show, else
    /// the input method's client on its own route, else a copy.
    private func readField(
        _ ctx: RunContext, until want: String?, after c: ProbeFile.Case, in probe: ProbeFile
    ) throws -> [String: Any]? {
        // A replacement leaves the caret at its end; a copy read puts it back there.
        let end = c.start + c.target.utf16Count
        ctx.keysFromEnd =
            ctx.keysAfterCaret + (probe.field as NSString).substring(from: end).count
        if ctx.readable {
            let deadline = env.clock.nowMs() + env.options.preparedWaitMs
            var last = env.target.readValue()
            while let w = want, last?.equalForm != w.equalForm, env.clock.nowMs() < deadline {
                env.clock.sleepMs(env.options.pollMs)
                last = env.target.readValue()
            }
            if let v = last { return ctx.readBack("ax", v) }
        }
        ctx.idle(env.options.quietMs)
        if ctx.row.method == "imk", let v = env.inputMethod.read() { return ctx.readBack("imk", v) }
        if case .text(let v) = try ctx.readByCopy(event: nil) { return ctx.readBack("copy", v) }
        return nil
    }

    /// An Accessibility write's answer as a probe result: kAXErrorAttributeUnsupported and
    /// kAXErrorNotImplemented mean that the app has no such access.
    private static func axResult(_ code: Int) -> String {
        if code == 0 { return "yes" }
        return [-25205, -25208].contains(code) ? "not available" : "no"
    }
}
