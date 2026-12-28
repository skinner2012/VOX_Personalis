// Ways.swift: the ways of putting dictated text into the field, and the registry the batch
// asks for them (S3-M3 T5: `confirmed` and `interim`; T6: the three ways with a window; T7:
// `composing`).
//
// Why a registry of drivers: T8 adds the probe, on the same harness.
// A way is a WayDriver that turns each stream event into calls on the RunContext
// (Runner.swift), which does the sending, the safety checks and the timing. The batch refuses
// a plan row whose way has no driver yet, so an unbuilt way can never look like an unsupported
// one.
//
// The field text each way should hold follows T3's `_view` in scripts/text_entry/streams.py
// exactly: what the prototype aims for is what check-run expects, so a failure is the app's
// (or the method's), not a different reading of the way.

import Foundation

/// A sentence-by-sentence view of the stream so far (streams.py `expected_states`).
final class StreamState {
    private(set) var hyp: [Int: (text: String, confirmed: Int)] = [:]
    private(set) var final: [Int: String] = [:]
    private(set) var polish: [Int: String] = [:]

    func apply(_ ev: StreamEvent) {
        switch ev.type {
        case "interim": hyp[ev.sentence] = (ev.text, ev.confirmed)
        case "final": final[ev.sentence] = ev.text
        case "polish": polish[ev.sentence] = ev.text
        default: break
        }
    }

    var sentences: [Int] { Array(Set(hyp.keys).union(final.keys).union(polish.keys)).sorted() }

    /// A sentence has its final text and its polished text has not come yet.
    var awaitsPolish: Bool { final.keys.contains { polish[$0] == nil } }

    /// A sentence's text once recognition ended: the polish, else the final.
    func done(_ s: Int) -> String? { polish[s] ?? final[s] }
}

/// What the field and the window hold (streams.py `_view`).
enum FieldRule {
    case interim  // the whole current hypothesis, corrected in place
    case confirmed  // only the confirmed words, until the final result
    case atFinal  // nothing until the final result
    case afterPolish  // nothing until the polished text

    /// The dictated part of the field, and the dictated text the field does not hold yet,
    /// which the window ways show; sentences joined by one space, empty parts left out.
    func view(_ st: StreamState) -> (field: String, window: String) {
        var field: [String] = []
        var window: [String] = []
        for s in st.sentences {
            let (text, confirmed) = st.hyp[s] ?? ("", 0)
            if self == .afterPolish {
                if let p = st.polish[s] { field.append(p) } else { window.append(st.final[s] ?? text) }
            } else if let done = st.done(s) {
                field.append(done)
            } else {
                switch self {
                case .interim: field.append(text)
                case .confirmed:
                    // streams.py split_words splits on single spaces.
                    let words = text.isEmpty ? [] : text.components(separatedBy: " ")
                    field.append(words.prefix(confirmed).joined(separator: " "))
                    window.append(words.dropFirst(confirmed).joined(separator: " "))
                case .atFinal, .afterPolish: window.append(text)
                }
            }
        }
        func joined(_ parts: [String]) -> String {
            parts.filter { !$0.isEmpty }.joined(separator: " ")
        }
        return (joined(field), joined(window))
    }
}

protocol WayDriver: AnyObject {
    /// Apply one stream event; throws RunStop to end the run early.
    func handle(_ ev: StreamEvent, ctx: RunContext) throws
}

/// Every way but `composing`: after every event the field is brought to the rule's dictated text
/// through the run's method (RunContext.setDictated), and the window, where the way has one, to
/// the rest.
final class FieldDriver: WayDriver {
    let rule: FieldRule
    let method: String
    let hasWindow: Bool
    private let state = StreamState()

    init(rule: FieldRule, method: String, hasWindow: Bool) {
        self.rule = rule
        self.method = method
        self.hasWindow = hasWindow
    }

    func handle(_ ev: StreamEvent, ctx: RunContext) throws {
        if ev.type == "caret_move" {
            // T1 `caret_moved`: the prototype moves the caret, as if the author had clicked;
            // the way itself does not know, so it keeps its own idea of where the text is.
            try ctx.moveCaretLeft(ev.charsLeft, event: ev.index)
            return
        }
        state.apply(ev)
        let v = rule.view(state)
        // The window first: a paste waits for the clipboard, and the text would show twice.
        if hasWindow { ctx.env.window.update(text: v.window, polishing: state.awaitsPolish) }
        // The floating ways paste a sentence that enters the field; the polished text that
        // later replaces it in `floating_at_final` goes through the method (T1).
        let pastes = rule == .atFinal || rule == .afterPolish
        try ctx.setDictated(v.field, method: method, event: ev.index, pastes: pastes)
    }
}

/// `composing` (T7): the open sentence is the input method's composing text, a sentence that has
/// ended is committed, and a polished one replaces it through the input method.
final class ComposingDriver: WayDriver {
    private let state = StreamState()

    func handle(_ ev: StreamEvent, ctx: RunContext) throws {
        if ev.type == "caret_move" {
            try ctx.moveCaretLeft(ev.charsLeft, event: ev.index)
            return
        }
        state.apply(ev)
        let committed = state.sentences.compactMap { state.done($0) }.joined(separator: " ")
        let open = state.sentences.filter { state.done($0) == nil }
            .compactMap { state.hyp[$0]?.text }.joined(separator: " ")
        try ctx.compose(committed: committed, open: open, event: ev.index)
    }
}

enum WayRegistry {
    /// The ways with a window (streams.py _WINDOW_WAYS).
    static func hasWindow(_ way: String) -> Bool {
        ["floating_at_final", "floating_after_polish", "confirmed_with_window"].contains(way)
    }

    /// The driver for a plan row's way and method, or nil while that way is not built.
    static func driver(way: String, method: String) -> WayDriver? {
        let rules: [String: FieldRule] = [
            "interim": .interim, "confirmed": .confirmed, "confirmed_with_window": .confirmed,
            "floating_at_final": .atFinal, "floating_after_polish": .afterPolish,
        ]
        if way == "composing" && method == "imk" { return ComposingDriver() }
        // T8 adds the probe, which writes a probe record instead of a run record.
        guard let rule = rules[way], wayMethods[way]?.contains(method) == true else { return nil }
        return FieldDriver(rule: rule, method: method, hasWindow: hasWindow(way))
    }

    static func isBuilt(way: String, method: String) -> Bool {
        driver(way: way, method: method) != nil
    }
}
