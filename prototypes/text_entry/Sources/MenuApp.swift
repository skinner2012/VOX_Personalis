// MenuApp.swift: the menu-bar app around the run harness (S3-M3 T5).
//
// Why this form: [R12] accepts a resident app triggered by a hotkey, holding Accessibility
// permission. The menu chooses the plan, the app and the batch; the hotkey (Control-Option-
// Command-T) pressed in the focused field starts the batch, and a second press aborts it
// (`stopped_by` `author`). "Start batch in 5 s" does the same from the menu, for Terminal:
// whether Secure Keyboard Entry keeps the hotkey from arriving there is not verified (survey),
// so the menu path does not depend on it. `--start-batch` starts a batch after a delay
// (Options.swift), for Claude's smoke runs. A pending start can be cancelled from the menu or
// with the hotkey.
//
// Everything the author needs to see is visual: the menu-bar title says the state (idle, the
// countdown, run n of m, waiting for the go, stopped, refused, done), and the menu says why.
//
// The app refuses to run a batch without Accessibility (and without permission to post
// events), so a lost permission never looks like an unsupported app (T5). It also refuses a
// build from uncommitted changes, a binary that changed on disk since launch, and a Mac it
// cannot identify, so no record says something untrue about what made it. Questions to the
// author appear in a panel that never takes focus, so answering cannot move focus away from
// the field under test; batches started by the flag ask nothing. The clipboard is replaced by
// a test marker (T1 pass condition 3), or by the field's text where it is read by copy, and is
// not put back. The batch runs on its own thread;
// this file only starts it, shows its state, and passes the author's stop and go to it.

import AppKit
import ApplicationServices
import Carbon

/// The controller the hotkey's C callback reaches; it cannot capture context.
@MainActor private var hotKeyTarget: AppController?

/// The author's go between runs of the field expected to fail, and the stop, shared with the
/// batch thread.
final class BatchControl {
    let abort = AbortFlag()
    private let go = DispatchSemaphore(value: 0)
    private let lock = NSLock()
    private var waiting = false

    var isWaiting: Bool {
        lock.lock()
        defer { lock.unlock() }
        return waiting
    }

    /// Called on the batch thread; returns false when the author stopped the batch instead.
    func waitForGo(onWait: @escaping () -> Void) -> Bool {
        lock.lock()
        waiting = true
        lock.unlock()
        DispatchQueue.main.async(execute: onWait)
        go.wait()
        lock.lock()
        waiting = false
        lock.unlock()
        return !abort.isSet
    }

    func giveGo() {
        if isWaiting { go.signal() }
    }

    func stop() {
        abort.set()
        giveGo()
    }
}

/// The author's yes or no through a panel that never activates the app (T5).
final class PanelAuthor: Author {
    private final class Box { var answer: String? }

    func askYesNo(_ question: String) -> String? {
        let box = Box()
        let done = DispatchSemaphore(value: 0)
        DispatchQueue.main.async {
            QuestionPanel.show(question) { answer in
                box.answer = answer
                done.signal()
            }
        }
        done.wait()
        return box.answer
    }
}

@MainActor
final class QuestionPanel: NSObject {
    private static var current: QuestionPanel?
    private let panel: NSPanel
    private let done: (String) -> Void

    static func show(_ question: String, done: @escaping (String) -> Void) {
        current = QuestionPanel(question, done: done)
    }

    private init(_ question: String, done: @escaping (String) -> Void) {
        self.done = done
        // Non-activating: clicking its buttons leaves the frontmost app and its focused
        // element as they were (T1 pass condition 4 is checked before every action).
        panel = NSPanel(
            contentRect: NSRect(x: 0, y: 0, width: 560, height: 220),
            styleMask: [.titled, .nonactivatingPanel, .utilityWindow],
            backing: .buffered, defer: false)
        super.init()
        panel.title = "TextEntry: a question"
        panel.level = .floating
        panel.hidesOnDeactivate = false
        panel.becomesKeyOnlyIfNeeded = true
        let label = NSTextField(wrappingLabelWithString: question)
        label.frame = NSRect(x: 20, y: 60, width: 520, height: 140)
        let yes = NSButton(title: "Yes", target: self, action: #selector(answerYes))
        yes.frame = NSRect(x: 360, y: 16, width: 80, height: 30)
        let no = NSButton(title: "No", target: self, action: #selector(answerNo))
        no.frame = NSRect(x: 460, y: 16, width: 80, height: 30)
        panel.contentView?.addSubview(label)
        panel.contentView?.addSubview(yes)
        panel.contentView?.addSubview(no)
        panel.center()
        panel.orderFrontRegardless()
    }

    @objc private func answerYes() { finish("yes") }
    @objc private func answerNo() { finish("no") }

    private func finish(_ answer: String) {
        panel.orderOut(nil)
        done(answer)
        QuestionPanel.current = nil
    }
}

/// What the menu-bar title shows, so the state can be seen without opening the menu.
enum UIState {
    case idle
    case countdown(Int)
    case running(Int, Int)
    case waiting
    case stopped
    case refused
    case done

    var title: String {
        switch self {
        case .idle: return "TE"
        case .countdown(let s): return "TE start in \(s)"
        case .running(let n, let m): return "TE run \(n)/\(m)"
        case .waiting: return "TE waiting for go"
        case .stopped: return "TE stopped"
        case .refused: return "TE refused"
        case .done: return "TE done"
        }
    }
}

@MainActor
final class AppController: NSObject, NSApplicationDelegate, NSMenuDelegate {
    private let options: Options
    private let defaults = UserDefaults.standard
    private var statusItem: NSStatusItem?
    private var hotKeyRef: EventHotKeyRef?
    private var hotKeyRegistered = false
    private var log = EventLog(out: nil, echo: false)
    private var control = BatchControl()
    private var running = false
    /// One window for every batch, kept here: AppKit wants a window released on the main thread,
    /// and a batch ends on its own.
    private let window = LiveWindow()
    private var status = "idle"
    private var pilot: Bool
    private var session: (id: String, dir: URL)?
    private var chosenApp: String?
    private var chosenGroup = "all"
    private var planChoice: String
    private var pendingStart: DispatchWorkItem?
    private var countdown: Timer?
    private var lastBatchEnd = Date.distantPast

    init(options: Options) {
        self.options = options
        pilot = options.pilot
        // The plan is chosen per launch (default: smoke), never remembered, so a later launch
        // cannot play a plan nobody named.
        planChoice = options.plan ?? "smoke"
        super.init()
        // A path is remembered in the app's own preferences, never written into a record.
        if let r = options.repo { defaults.set(r, forKey: "repoPath") }
        defaults.removeObject(forKey: "plan")  // remembered by earlier builds
    }

    private var outDir: URL? { options.outURL(rememberedRepo: defaults.string(forKey: "repoPath")) }

    /// T9's plan in the remembered repository, if it exists yet.
    private var repoPlanPath: String? {
        guard let r = options.repo ?? defaults.string(forKey: "repoPath") else { return nil }
        let p = URL(fileURLWithPath: r).appendingPathComponent(
            "results/S3-M3_text-entry/runs_plan.csv"
        ).path
        return FileManager.default.fileExists(atPath: p) ? p : nil
    }

    private func show(_ state: UIState, _ why: String? = nil) {
        statusItem?.button?.title = state.title
        if let w = why { status = w }
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        log = EventLog(out: outDir, echo: false)
        let item = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
        let menu = NSMenu()
        menu.delegate = self
        item.menu = menu
        statusItem = item
        show(.idle)
        registerHotKey()
        log.line(
            "started; accessibility trusted: \(AXIsProcessTrusted()); hotkey registered: "
                + "\(hotKeyRegistered); build dirty: \(Host.buildDirty)")
        if let app = options.startBatch {
            chosenApp = app
            scheduleStart(
                app: app, group: "all",
                startedBy: options.askAuthor ? "open_flag_asked" : "open_flag",
                after: options.delay)
        }
    }

    // MARK: Hotkey

    private func registerHotKey() {
        hotKeyTarget = self
        var spec = EventTypeSpec(
            eventClass: OSType(kEventClassKeyboard), eventKind: UInt32(kEventHotKeyPressed))
        let installed = InstallEventHandler(
            GetApplicationEventTarget(),
            { _, _, _ in
                DispatchQueue.main.async { hotKeyTarget?.hotKeyPressed() }
                return noErr
            }, 1, &spec, nil, nil)
        let id = EventHotKeyID(signature: OSType(0x5458_4E54), id: 1)  // "TXNT"
        let registered = RegisterEventHotKey(
            UInt32(kVK_ANSI_T), UInt32(cmdKey | optionKey | controlKey), id,
            GetApplicationEventTarget(), 0, &hotKeyRef)
        // Another app may hold the same combination; then the menu says so, and batches start
        // and stop from the menu only.
        hotKeyRegistered = installed == noErr && registered == noErr && hotKeyRef != nil
        if !hotKeyRegistered {
            log.line("hotkey not registered (install \(installed), register \(registered))")
        }
    }

    func hotKeyPressed() {
        guard hotKeyRegistered else { return }
        if running {
            log.line("hotkey: stop")
            control.stop()
        } else if pendingStart != nil {
            log.line("hotkey: start cancelled")
            cancelStart()
        } else if Date().timeIntervalSince(lastBatchEnd) < 2 {
            // A stop press that arrives just after the batch ended must not start a new one.
            log.line("hotkey ignored: a batch ended less than 2 s ago")
        } else if let app = chosenApp {
            startBatch(app: app, group: chosenGroup, startedBy: "open")
        } else {
            show(.refused, "choose an app in the menu first")
        }
    }

    // MARK: Batch

    private func groupKey(_ r: PlanRow) -> String {
        "\(r.variant), \(r.recordedOnly ? "recorded-only" : "standard")"
    }

    private func refuse(_ why: String, startedBy: String) {
        show(.refused, "refused: \(why)")
        log.line("batch refused: \(why)")
        if startedBy != "open" && options.quitWhenDone { NSApp.terminate(nil) }
    }

    /// A start after `after` seconds, with a countdown in the title; cancellable.
    private func scheduleStart(app: String, group: String, startedBy: String, after: Double) {
        cancelStart()
        let item = DispatchWorkItem { [weak self] in
            guard let self = self else { return }
            self.pendingStart = nil
            self.countdown?.invalidate()
            self.countdown = nil
            self.startBatch(app: app, group: group, startedBy: startedBy)
        }
        pendingStart = item
        var left = Int(after.rounded(.up))
        show(.countdown(left), "starting in \(left) s: click into the test field")
        countdown = Timer.scheduledTimer(withTimeInterval: 1, repeats: true) { _ in
            DispatchQueue.main.async {
                left -= 1
                hotKeyTarget?.show(.countdown(max(left, 0)))
            }
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + after, execute: item)
    }

    private func cancelStart() {
        pendingStart?.cancel()
        pendingStart = nil
        countdown?.invalidate()
        countdown = nil
        show(.idle, "start cancelled")
    }

    private func startBatch(app: String, group: String, startedBy: String) {
        guard !running else { return }
        // T5: started with `open`, never from a terminal, so the grant is the app's own: an app
        // that launchd started has launchd (pid 1) as its parent; one started from a shell
        // would be judged by the shell's terminal instead.
        guard getppid() == 1 else {
            return refuse("not started with open", startedBy: startedBy)
        }
        // T5: no run without the permission, so a lost grant never looks like a failing app.
        guard AXIsProcessTrusted() else {
            return refuse("Accessibility is not granted", startedBy: startedBy)
        }
        // Not a refusal: on macOS 27.3 a grant limited to chosen apps gives Accessibility but
        // answers false here (seen 2026-12-27), and Apple's headers do not say whether events
        // posted to a chosen app's process still arrive. If they are dropped, the preparation
        // does not read back and the run stops there.
        if !CGPreflightPostEventAccess() {
            log.line("posting events: not allowed by the system's check, trying anyway")
        }
        guard let out = outDir else {
            return refuse("no records folder (start with --repo)", startedBy: startedBy)
        }
        guard let commit = Host.commit else {
            return refuse("Info.plist holds no commit", startedBy: startedBy)
        }
        // The record's commit must say what was built (T4 provenance).
        guard !Host.buildDirty else {
            return refuse("built from uncommitted changes", startedBy: startedBy)
        }
        guard let sha = Host.launchBinarySha256, Host.currentBinarySha256() == sha else {
            return refuse("the app's binary changed since launch; quit and open it again",
                startedBy: startedBy)
        }
        guard let machine = options.machine ?? Host.detectMachine() else {
            return refuse("cannot tell which Mac this is (start with --machine)", startedBy: startedBy)
        }
        var rows: [PlanRow]
        do {
            rows = try Plan.load(planChoice).filter { $0.app == app }
        } catch {
            return refuse("the plan cannot be read: \(errorSummary(error))", startedBy: startedBy)
        }
        if group != "all" { rows = rows.filter { groupKey($0) == group } }
        if !options.only.isEmpty { rows = rows.filter { options.only.contains($0.runKey) } }
        let bad = Batch.unplayable(rows)
        guard !rows.isEmpty, bad.isEmpty else {
            return refuse("no rows, or ways not built yet (\(bad.count))", startedBy: startedBy)
        }
        // T5: only if the frontmost app is the one named.
        guard let front = NSWorkspace.shared.frontmostApplication,
            TestApps.bundleIds[app]?.contains(front.bundleIdentifier ?? "") == true
        else {
            return refuse("the frontmost app is not \(app)", startedBy: startedBy)
        }
        // A session belongs to one local day (its id starts with the date).
        if let s = session, !s.id.hasPrefix(Store.localDay() + "_") { session = nil }
        if session == nil {
            do {
                let s = try Store.newSession(out: out, pilot: pilot)
                session = (s.0, s.1)
            } catch {
                return refuse("cannot create the session folder", startedBy: startedBy)
            }
        }
        guard let session = session else { return }
        let prov = Provenance(
            sessionId: session.id, machine: machine, macosVersion: Host.macosVersion,
            commit: commit, binarySha256: sha, startedBy: startedBy)
        let sessionFile = session.dir.appendingPathComponent("session.json")
        if !FileManager.default.fileExists(atPath: sessionFile.path) {
            do {
                try Store.writeJSON(
                    Store.sessionJSON(
                        prov, accessibilityGranted: AXIsProcessTrusted(),
                        imeSha256: InputMethodFile.sha256),
                    to: sessionFile)
            } catch {
                return refuse("cannot write session.json", startedBy: startedBy)
            }
        }

        control = BatchControl()
        var harness = HarnessOptions()
        harness.keyDelayMs = options.keyDelayMs
        // Smoke runs have nobody to ask: no panel, answers stay null.
        let byAuthor = startedBy != "open_flag"
        let env = RunEnvironment(
            target: LiveTarget(app: front), clipboard: LiveClipboard(), clock: RealClock(),
            system: LiveSystem(), author: byAuthor ? PanelAuthor() : NoAuthor(),
            abort: control.abort, options: harness, log: log, window: window,
            inputMethod: LiveInputMethod())
        let runner = Runner(env: env, provenance: prov, out: out, sessionDir: session.dir)
        let control = self.control
        let batch = Batch(
            env: env, rows: rows, runner: runner, askFocusQuestion: byAuthor,
            waitForGo: {
                control.waitForGo {
                    hotKeyTarget?.show(.waiting, "waiting for your go (menu: Continue)")
                }
            })
        batch.onProgress = { n, m, _ in
            DispatchQueue.main.async { hotKeyTarget?.show(.running(n, m), "running \(n) of \(m) in \(app)") }
        }
        running = true
        show(.running(0, rows.count), "running \(rows.count) run(s) in \(app)")
        log.line("batch: \(app), \(rows.count) run(s), session \(session.id), \(startedBy)")
        let quit = startedBy != "open" && options.quitWhenDone
        Thread.detachNewThread {
            let result = batch.run()
            let records = result.urls.count
            let problem = result.problem
            DispatchQueue.main.async {
                hotKeyTarget?.batchFinished(records: records, problem: problem, quit: quit)
            }
        }
    }

    func batchFinished(records: Int, problem: String?, quit: Bool) {
        running = false
        lastBatchEnd = Date()
        if let p = problem {
            show(.stopped, "stopped after \(records) record(s): \(p)")
            log.line("batch stopped: \(records) record(s): \(p)")
        } else {
            show(.done, "done: \(records) record(s)")
            log.line("batch done: \(records) record(s)")
        }
        if quit { NSApp.terminate(nil) }
    }

    // MARK: Menu

    func menuNeedsUpdate(_ menu: NSMenu) {
        menu.removeAllItems()
        func info(_ title: String) {
            let i = NSMenuItem(title: title, action: nil, keyEquivalent: "")
            i.isEnabled = false
            menu.addItem(i)
        }
        func action(_ title: String, _ sel: Selector, enabled: Bool = true) {
            let i = NSMenuItem(title: title, action: enabled ? sel : nil, keyEquivalent: "")
            i.target = self
            menu.addItem(i)
        }
        info("TextEntry, S3-M3 prototype")
        info("Accessibility: " + (AXIsProcessTrusted() ? "granted" : "NOT granted, runs refused"))
        info("Posting events: " + (CGPreflightPostEventAccess() ? "allowed" : "NOT allowed"))
        info("Machine: " + (options.machine ?? Host.detectMachine() ?? "unknown, runs refused"))
        info(
            "Build: " + (Host.buildDirty
                ? "uncommitted changes, runs refused" : "commit \(Host.commit ?? "none")"))
        info(
            "Hotkey: " + (hotKeyRegistered
                ? "Control-Option-Command-T (again to stop)" : "NOT registered, use the menu"))
        info("Clipboard: replaced by a test marker or the field's text, not restored")
        info("Status: \(status)")
        if log.failures > 0 { info("Log: \(log.failures) line(s) could not be written") }
        menu.addItem(.separator())

        let rows = (try? Plan.load(planChoice)) ?? []
        let planMenu = NSMenu()
        for (title, value) in [("Smoke plan (built in)", "smoke")]
            + (repoPlanPath.map { [("Run plan (runs_plan.csv)", $0)] } ?? [])
        {
            let i = NSMenuItem(title: title, action: #selector(choosePlan(_:)), keyEquivalent: "")
            i.target = self
            i.representedObject = value
            i.state = planChoice == value ? .on : .off
            i.isEnabled = !running
            planMenu.addItem(i)
        }
        let planItem = NSMenuItem(
            title: "Plan: " + (planChoice == "smoke" ? "smoke" : "runs_plan.csv"), action: nil,
            keyEquivalent: "")
        planItem.submenu = planMenu
        menu.addItem(planItem)

        var apps: [String] = []
        for r in rows where !apps.contains(r.app) { apps.append(r.app) }
        let appMenu = NSMenu()
        for a in apps {
            let i = NSMenuItem(title: a, action: #selector(chooseApp(_:)), keyEquivalent: "")
            i.target = self
            i.representedObject = a
            i.state = chosenApp == a ? .on : .off
            appMenu.addItem(i)
        }
        let appItem = NSMenuItem(title: "App: \(chosenApp ?? "none")", action: nil, keyEquivalent: "")
        appItem.submenu = appMenu
        menu.addItem(appItem)

        var groups = ["all"]
        for r in rows where r.app == chosenApp && !groups.contains(groupKey(r)) {
            groups.append(groupKey(r))
        }
        let groupMenu = NSMenu()
        for g in groups {
            let n = rows.filter { $0.app == chosenApp && (g == "all" || groupKey($0) == g) }.count
            let i = NSMenuItem(
                title: "\(g) (\(n) runs)", action: #selector(chooseGroup(_:)), keyEquivalent: "")
            i.target = self
            i.representedObject = g
            i.state = chosenGroup == g ? .on : .off
            groupMenu.addItem(i)
        }
        let groupItem = NSMenuItem(title: "Batch: \(chosenGroup)", action: nil, keyEquivalent: "")
        groupItem.submenu = groupMenu
        menu.addItem(groupItem)

        let pilotItem = NSMenuItem(
            title: "Pilot session", action: session == nil ? #selector(togglePilot) : nil,
            keyEquivalent: "")
        pilotItem.target = self
        pilotItem.state = pilot ? .on : .off
        menu.addItem(pilotItem)
        menu.addItem(.separator())

        if pendingStart != nil {
            action("Cancel the start", #selector(cancelStartAction))
        } else {
            action("Start batch in 5 s", #selector(startSoon), enabled: !running && chosenApp != nil)
        }
        action("Stop batch", #selector(stopBatch), enabled: running)
        action("Continue (go)", #selector(giveGo), enabled: control.isWaiting)
        menu.addItem(.separator())
        info("Records folder: " + (outDir == nil ? "not set" : "set"))
        action("Choose the repository folder...", #selector(chooseRepo), enabled: !running)
        action("Ask for Accessibility permission...", #selector(askPermission))
        action("Quit", #selector(quit), enabled: !running)
    }

    @objc private func choosePlan(_ sender: NSMenuItem) {
        if let v = sender.representedObject as? String { planChoice = v }
    }

    @objc private func chooseApp(_ sender: NSMenuItem) {
        chosenApp = sender.representedObject as? String
        chosenGroup = "all"
    }

    @objc private func chooseGroup(_ sender: NSMenuItem) {
        chosenGroup = sender.representedObject as? String ?? "all"
    }

    @objc private func togglePilot() { pilot.toggle() }

    @objc private func startSoon() {
        guard let app = chosenApp, !running else { return }
        scheduleStart(app: app, group: chosenGroup, startedBy: "open", after: 5)
    }

    @objc private func cancelStartAction() { cancelStart() }
    @objc private func stopBatch() { control.stop() }
    @objc private func giveGo() {
        control.giveGo()
        status = "go given"
    }

    @objc private func chooseRepo() {
        let panel = NSOpenPanel()
        panel.canChooseDirectories = true
        panel.canChooseFiles = false
        panel.message = "Choose the VOX Personalis repository folder (records go to out/text_entry)"
        NSApp.activate(ignoringOtherApps: true)
        if panel.runModal() == .OK, let url = panel.url {
            defaults.set(url.path, forKey: "repoPath")
            session = nil  // a session's records stay in one folder
            log = EventLog(out: outDir, echo: false)
        }
    }

    @objc private func askPermission() {
        let key = kAXTrustedCheckOptionPrompt.takeUnretainedValue() as String
        _ = AXIsProcessTrustedWithOptions([key: true] as CFDictionary)
    }

    @objc private func quit() { NSApp.terminate(nil) }
}
