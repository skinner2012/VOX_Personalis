// Window.swift: the small window of the window ways (S3-M3 T6).
//
// Why a window: `floating_at_final`, `floating_after_polish` and `confirmed_with_window` (T1)
// show, near the caret, the dictated text the field does not hold yet. While a sentence has its
// final text but not its polished one, the window also shows "Polishing…", so the author can
// tell when polish is done (author, 2026-12-27).
//
// It must never take focus: it is a non-activating panel that cannot become key, so the field
// under test keeps the keyboard, also while the author drags the window.
// It is placed once per run, above the caret where Accessibility gives the caret's rectangle
// (below it, the window hid the lines being written: author, 2026-12-27), else at a fixed
// place; the record says which. Once the author has dragged it, it stays where they put it
// until the app quits. Styling is out of scope (T6).

import AppKit

/// The window's top left corner in Accessibility's screen coordinates (origin at the top left
/// of the main display, y down).
struct WindowPlace {
    let source: String  // records.py WINDOW_SOURCES: ax or fixed
    let x: Double
    let y: Double
    var json: [String: Any] { ["source": source, "x": x, "y": y] }
}

protocol DictationWindow: AnyObject {
    /// Choose the place for a run: by the caret's rectangle, else the fixed place.
    func place(near caret: CGRect?) -> WindowPlace
    /// Show this text, and "Polishing…" while a sentence waits for its polish; hide when there
    /// is nothing to show.
    func update(text: String, polishing: Bool)
}

/// The panel's content: a drag anywhere on it moves the window, the labels included.
private final class DragView: NSView {
    override func hitTest(_ point: NSPoint) -> NSView? { frame.contains(point) ? self : nil }
    // The app is never the active one, so every click is a "first" click.
    override func acceptsFirstMouse(for event: NSEvent?) -> Bool { true }
    override func mouseDown(with event: NSEvent) {
        window?.performDrag(with: event)
    }
}

final class LiveWindow: DictationWindow {
    private static let size = NSSize(width: 460, height: 110)
    private static let gap = 6.0
    private let panel: NSPanel
    private let label = NSTextField(wrappingLabelWithString: "")
    private let status = NSTextField(labelWithString: "")
    /// Where place() last put the panel. It is elsewhere only if the author has dragged it;
    /// performDrag returns before the drag ends, so it cannot say so itself.
    private var placedAt: NSPoint?

    /// Made and kept by the menu app, on the main thread.
    init() {
        panel = NSPanel(
            contentRect: NSRect(origin: .zero, size: Self.size),
            styleMask: [.borderless, .nonactivatingPanel], backing: .buffered, defer: false)
        panel.level = .floating
        // The app is never the active one, and a panel hides by default when its app is not.
        panel.hidesOnDeactivate = false
        panel.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary]
        let w = Self.size.width - 20
        status.frame = NSRect(x: 10, y: 6, width: w, height: 18)
        status.textColor = .secondaryLabelColor
        label.frame = NSRect(x: 10, y: 28, width: w, height: Self.size.height - 36)
        label.font = .systemFont(ofSize: 15)
        let content = DragView(frame: NSRect(origin: .zero, size: Self.size))
        content.addSubview(label)
        content.addSubview(status)
        panel.contentView = content
    }

    func place(near caret: CGRect?) -> WindowPlace {
        onMain {
            // Cocoa's origin is the bottom left of the first screen; Accessibility's its top left.
            let top = NSScreen.screens.first?.frame.maxY ?? 0
            func flipped(_ r: NSRect) -> CGRect {
                CGRect(x: r.minX, y: top - r.maxY, width: r.width, height: r.height)
            }
            let screens = NSScreen.screens.map { flipped($0.visibleFrame) }
            let size = Self.size
            if let p = self.placedAt, self.panel.frame.origin != p {
                let f = flipped(self.panel.frame)
                return WindowPlace(source: "fixed", x: f.minX, y: f.minY)
            }
            var place: WindowPlace
            if let c = caret, let s = screens.first(where: { $0.contains(CGPoint(x: c.minX, y: c.midY)) }) {
                let above = c.minY - Self.gap - size.height
                place = WindowPlace(
                    source: "ax", x: max(s.minX, min(c.minX, s.maxX - size.width)),
                    y: above >= s.minY ? above : c.maxY + Self.gap)
            } else {
                let s = screens.first ?? .zero
                place = WindowPlace(
                    source: "fixed", x: s.midX - size.width / 2, y: s.maxY - size.height - 60)
            }
            self.panel.setFrameOrigin(NSPoint(x: place.x, y: top - place.y - size.height))
            self.placedAt = self.panel.frame.origin
            return place
        }
    }

    func update(text: String, polishing: Bool) {
        // Not waited for: the run's timing must not depend on drawing.
        DispatchQueue.main.async {
            self.label.stringValue = text
            self.status.stringValue = polishing ? "Polishing…" : ""
            if text.isEmpty && !polishing {
                self.panel.orderOut(nil)
            } else {
                self.panel.orderFrontRegardless()
            }
        }
    }
}

/// The dry run's window: it keeps what it was told to show, for the trace the tests read.
final class FakeWindow: DictationWindow {
    private(set) var shown: [[String: Any]] = []

    func place(near caret: CGRect?) -> WindowPlace {
        guard let c = caret else { return WindowPlace(source: "fixed", x: 0, y: 0) }
        return WindowPlace(source: "ax", x: c.minX, y: c.maxY)
    }

    func update(text: String, polishing: Bool) {
        shown.append(["text": text, "polishing": polishing])
    }
}
