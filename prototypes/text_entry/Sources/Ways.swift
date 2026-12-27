// Ways.swift: the ways of putting dictated text into the field, and the registry the batch
// asks for them (S3-M3 T5: `confirmed` and `interim`).
//
// Why a registry of drivers: T6 adds the window ways, T7 `composing` and T8 the probe, each on
// the same harness. A way is a WayDriver that turns each stream event into calls on the
// RunContext (Runner.swift), which does the sending, the safety checks and the timing. The
// batch refuses a plan row whose way has no driver yet, so an unbuilt way can never look like
// an unsupported one.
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

    /// A sentence's text once recognition ended: the polish, else the final.
    func done(_ s: Int) -> String? { polish[s] ?? final[s] }
}

/// What the field holds for the ways that only type (no window, no composing text).
enum FieldRule {
    case interim  // the whole current hypothesis, corrected in place
    case confirmed  // only the confirmed words, until the final result

    /// The dictated part of the field (streams.py `_view`, its `field_parts` joined by one
    /// space with empty parts left out).
    func dictated(_ st: StreamState) -> String {
        var parts: [String] = []
        for s in st.sentences {
            let (text, confirmed) = st.hyp[s] ?? ("", 0)
            if let done = st.done(s) {
                parts.append(done)
            } else {
                switch self {
                case .interim: parts.append(text)
                case .confirmed:
                    // streams.py split_words splits on single spaces.
                    let words = text.isEmpty ? [] : text.components(separatedBy: " ")
                    parts.append(words.prefix(confirmed).joined(separator: " "))
                }
            }
        }
        return parts.filter { !$0.isEmpty }.joined(separator: " ")
    }
}

protocol WayDriver: AnyObject {
    /// Apply one stream event; throws RunStop to end the run early.
    func handle(_ ev: StreamEvent, ctx: RunContext) throws
}

/// `confirmed` and `interim`: the field is brought to the rule's dictated text after every
/// event through the run's method (`keys` or `ax`, RunContext.setDictated).
final class TypingDriver: WayDriver {
    let rule: FieldRule
    let method: String
    private let state = StreamState()

    init(rule: FieldRule, method: String) {
        self.rule = rule
        self.method = method
    }

    func handle(_ ev: StreamEvent, ctx: RunContext) throws {
        if ev.type == "caret_move" {
            // T1 `caret_moved`: the prototype moves the caret, as if the author had clicked;
            // the way itself does not know, so it keeps its own idea of where the text is.
            try ctx.moveCaretLeft(ev.charsLeft, event: ev.index)
            return
        }
        state.apply(ev)
        try ctx.setDictated(rule.dictated(state), method: method, event: ev.index)
    }
}

enum WayRegistry {
    /// The driver for a plan row's way and method, or nil while that way is not built.
    static func driver(way: String, method: String) -> WayDriver? {
        switch (way, method) {
        case ("interim", "keys"), ("interim", "ax"):
            return TypingDriver(rule: .interim, method: method)
        case ("confirmed", "keys"), ("confirmed", "ax"):
            return TypingDriver(rule: .confirmed, method: method)
        // T6: floating_at_final, floating_after_polish, confirmed_with_window (a window that
        // never takes focus, and paste); T7: composing (the input method); T8: the probe,
        // which writes a probe record instead of a run record.
        default:
            return nil
        }
    }

    static func isBuilt(way: String, method: String) -> Bool {
        driver(way: way, method: method) != nil
    }
}
