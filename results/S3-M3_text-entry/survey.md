# S3-M3 survey: how dictation tools and macOS put text into a field

Desk research for T2 of `docs/tasks/S3-M3-text-entry.md`. Everything here was read on 2026-12-15.
No third-party app was installed or run; every statement about an app comes from its published
pages or its source code. The ways (`floating_at_final`, `floating_after_polish`, `confirmed`,
`interim`, `composing`, `confirmed_with_window`) and the methods (`keys`, `ax`, `paste`, `imk`)
are the ids defined in T1.

## Evidence rules and marks

- **Pinned source code.** A GitHub file is cited as `path Lstart-Lend` at the commit SHA given in
  the tool's entry. The permalink is `https://github.com/<owner>/<repo>/blob/<sha>/<path>`
  followed by `#Lstart-Lend`.
- **Pinned SDK header.** An Apple header is cited as a path under `System/Library/Frameworks/` in
  the macOS SDK 27.2 (`SDKSettings.json` reports version 27.2, canonical name `macosx27.2`),
  with line numbers. The header text was read on the machine that wrote this survey; no path of
  that machine is recorded.
- **`unversioned`.** A web page with no version. It is cited with its URL, the date read
  (2026-12-15) and a quote of at most three lines.
- **`claim`.** A vendor's description of its own product. A claim is evidence of what the vendor
  says, not of what the product does.
- **`inference`.** A conclusion drawn here from cited evidence, not stated by any source.
- **`not verified`.** No primary source was found, or the sources read do not say. Nothing is
  assumed in its place.
- **`via page reader`.** Apple Developer Forums pages refuse scripted download. Their text was read
  through a page-reading tool that returns excerpts, so those quotes are not byte-checked against
  the page. Every other quote was compared by script with the text of the page it cites.

## Summary

| Tool               | Text reaches the field                   | Nearest T1 way                  |
| ------------------ | ---------------------------------------- | ------------------------------- |
| Wispr Flow         | after the stop (claim); one paste (inf.) | `floating_after_polish`, paste  |
| macOS Dictation    | not verified                             | not verified                    |
| Hex                | one paste, after the key is released     | `floating_after_polish`, paste  |
| VoiceInk           | one paste, after the dictation ends      | `floating_after_polish`, paste  |
| FluidVoice         | one paste after the stop (inf.)          | `floating_after_polish`, paste  |
| OpenVox, Live mode | while talking, one paste per new suffix  | another; near `interim`, no rev |

In the table, "inf." means `inference`, and "paste" means paste step only. Paste step only
means that these tools paste once per dictation, after the stop, while T1's
`floating_after_polish` pastes once per sentence while the speaker continues. Only the paste
step matches; whether any of them shows interim text in a window is stated per entry.

No revision of text already in the field was found in the files read for the four open-source
tools; for Wispr Flow and macOS Dictation the pages read say nothing about it. The one tool that
puts text in the field while the speaker is still talking, OpenVox, stops typing partials when one
stops being an extension of the text already typed (see its entry).

## Tool entries

### Wispr Flow

Named in [R12]. Sources are Wispr's Help Center pages, all `unversioned` and all `claim`. The
pages show only a relative "Last updated" text, so no publication date is recorded. Short names:

- W-what: `https://docs.wisprflow.ai/articles/2772472373-what-is-flow`
- W-limits:
  `https://docs.wisprflow.ai/articles/4048537120-what-to-expect-from-flow-accuracy-and-known-limitations`
- W-paste: `https://docs.wisprflow.ai/articles/7971211038-fix-text-not-pasting-after-dictation`
- W-term:
  `https://docs.wisprflow.ai/articles/6478598909-using-flow-with-linux-wsl-and-terminal-applications`
- W-perm:
  `https://docs.wisprflow.ai/articles/5510622673-re-verify-wispr-flow-permissions-after-updating`
- W-layout:
  `https://docs.wisprflow.ai/articles/1621472516-flow-fails-to-detect-text-fields-or-inserts-incorrectly-on-non-qwerty-keyboard-layouts`
- W-ctx: `https://docs.wisprflow.ai/articles/4678293671-feature-context-awareness`

Found via: named in the ticket; its pages were found by S-02, S-06 and the index L-01.

- **Way.** A paste of the finished text after the speaker stops (`claim`). That it is exactly one
  paste per dictation is an `inference` from "inserts the finished text". Nearest T1 way:
  `floating_after_polish`, paste step only (see Summary), method `paste`. The same pages say the
  mechanism is the clipboard on Mac and Windows.

  W-what, read 2026-12-15, `unversioned`, `claim`:

  > Start dictation, speak, then stop: Flow transcribes your words, cleans up the result and
  > inserts it into the selected text field

  Also, same source:

  > Hold your dictation shortcut, speak, then release to insert text; hands-free dictation avoids
  > holding keys.

  W-limits, read 2026-12-15, `unversioned`, `claim`:

  > On Mac and Windows, Flow pastes text using the clipboard.

  Whether Flow shows interim text in a window while the speaker talks, and whether the paste is
  sent as Cmd+V key events or by another route, is not in the pages read: `not verified`. W-layout
  says "Pasting follows whichever keyboard layout is active, including right after you switch
  layouts" (`unversioned`, `claim`, 2026-12-15), which fits Cmd+V key events that depend on the
  layout (`inference`).

- **Text in the field while the speaker talks.** None, according to the vendor. W-what,
  `unversioned`, `claim`:

  > Stop and review. Flow inserts the finished text. Read it before sending or sharing.

  No independent check was made: `not verified` beyond the claim.

- **Revision.** Before insertion only. W-what, `unversioned`, `claim`:

  > Speak naturally. Flow can clean up filler words, punctuation and spoken self-corrections.

  A revision of text already in the field is not described on the desktop pages read:
  `not verified`. Flow does replace a selection that exists when it inserts. W-ctx,
  `unversioned`, `claim`:

  > Trailing “!” and “?” are removed only when continuing before existing text mid-sentence, or
  > replacing selected text that does not already end in punctuation.

- **Clipboard.** Flow uses it and puts the previous content back, except some kinds of content
  on Mac (see the third W-paste quote). W-limits, `unversioned`, `claim`:

  > On Mac, Flow waits up to 1 second for the app to hand over what you had copied before, then
  > pastes the dictation either way.

  W-paste, `unversioned`, `claim`:

  > Flow temporarily uses the clipboard. Successful insertion restores supported contents, and
  > anything you copy yourself in the meantime is preserved.

  Also, same source:

  > A failed insertion can leave the dictation on the clipboard without restoring previous
  > contents until another dictation or your next copy.

  Also, same source (read again on 2026-12-17):

  > Mac does not preserve file contents, PDF, RTFD, or sound.

  On clipboard managers, W-paste says "Flow asks clipboard managers and Windows clipboard history
  to skip dictated text and preserves password-manager exclusion settings when restoring"
  (`unversioned`, `claim`, 2026-12-15). Which pasteboard types Flow sets on Mac is not stated:
  `not verified`.

- **Permissions.** Microphone and Accessibility on Mac. W-paste, `unversioned`, `claim`:

  > Wispr Flow requires Accessibility access to insert text; Windows does not require this
  > permission.

  W-perm, `unversioned`, `claim`:

  > Dictation requires both Microphone and Accessibility; Screen Recording isn't needed.

  A second setting is named. W-perm names no macOS version for it, and reads as two panes, not as a
  rename of one. `unversioned`, `claim`:

  > If Flow asks to "Allow Flow to paste text" or says "Flow needs permission to paste", use
  > System Settings → Privacy & Security → System & App Protection Override instead of
  > Accessibility.

  The same page's steps say (`unversioned`, `claim`):

  > Enable Wispr Flow under Privacy & Security → Accessibility, or System & App Protection Override
  > if directed.

  Flow also reads the field. W-ctx, `unversioned`, `claim`:

  > Flow uses on-screen names to recognize proper nouns and preserve capitalization, and matches
  > capitalization, spacing and punctuation to surrounding text.

- **Known failing apps or fields.** Terminals: W-term, `unversioned`, `claim`:

  > WSL windows, Linux VMs, remote SSH sessions: Direct paste: No. Flow transcribes, but you must
  > use Paste last transcript.

  The same page says "On Mac and Windows, Flow attempts to paste in terminals as it does in other
  apps; there is no terminal allow-list, and the target must accept the paste." Secure input:
  W-layout, `unversioned`, `claim`:

  > On Mac, secure input—for example, in a password field—can block shortcuts.

  That sentence is about Flow's shortcuts, not about its paste. W-term has a sentence about its
  recovery notices on Mac (`unversioned`, `claim`):

  > With Secure Input active, the input-method recovery card hides the transcript and shows only its
  > header.

  What the "input-method recovery card" is, and whether it means Flow uses an input method:
  `not verified`. W-layout also says "Flow only inserts into a focused editable field." Electron
  and VS Code fields on Mac: `not verified`.

### macOS Dictation

Apple's own feature. Source: Apple Support, "Dictate messages and documents on Mac",
`https://support.apple.com/guide/mac-help/mh40584`, read 2026-12-15, `unversioned`, `claim`. The
page has a version selector (macOS 27 Golden Gate down to Big Sur) and was served as the macOS 27
guide; the URL pins no version, so another reader could be served a different one. The SDK headers
are pinned (SDK 27.2).

- **Way.** How Dictation hands text to the focused field (`insertText`, `setMarkedText` or
  another route) is not documented in the sources read: `not verified`. The SDK shows that
  Dictation works with text input clients. `AppKit.framework/Headers/NSTextInputClient.h`
  L104-L116 tells custom text views to expose `unionRectInVisibleSelectedRange` and
  `documentVisibleRect` "to support dictation indicator on custom text view". That covers the
  indicator only, not the text.

- **Text in the field while the speaker talks.** Implied by the page, not stated. It says
  (`unversioned`, `claim`):

  > Dictation automatically inserts commas, periods, and question marks for you as you dictate.

  Also, same source:

  > The new line or new paragraph appear when you’re done dictating.

  Read together, other text appears before the end (`inference`). Whether it is shown as marked
  text: `not verified`.

- **Revision.** Ambiguous words are marked and can be replaced by the user. The page says
  (`unversioned`, `claim`):

  > Ambiguous text is underlined in blue.

  Also, same source:

  > If this is the case, click the underlined word and select an alternative.

  Revision of interim text by the engine while the speaker talks: `not verified`.

- **Clipboard.** Not documented in the sources read: `not verified`.

- **Permissions.** Dictation must be enabled in Keyboard settings (the page's privacy note says
  "Dictation must be enabled", `unversioned`, `claim`). Whether a target app needs anything:
  `not verified`. The page says the keyboard stays usable while dictating (`unversioned`,
  `claim`):

  > On a Mac with Apple silicon, you can still use the keyboard while you speak; there’s no need
  > to stop dictation.

- **Known failing apps or fields.** `not verified`; the page lists none.

### Hex

Open-source, Swift, press-and-hold dictation. Repository `kitlangton/Hex`, pinned at commit
`3e300721b8784ea19ede0359d8fbcca94cfb6a04` (default branch head on 2026-12-15, committed
2026-10-14). `README.md` means the README at the repository root. The README says Hex "has
moved" to another repository and "This Swift app is no longer maintained" (README.md L1-L5, L7);
the pinned code is that legacy app. Found via S-01.

- **Way.** One paste of the final text after the hotkey is released. The release stops the
  recording (`Hex/Features/Transcription/TranscriptionFeature.swift` L270-L272, L319-L320), and
  the result is pasted when the transcript is finalized (same file L534-L572, the paste at L571).
  The README says so for the user (README.md L31). Nearest T1 way: `floating_after_polish`, paste
  step only. The same file has no hit for `partial`, `stream` or `interim`; only
  that file was searched, not the whole repository.
- **Text in the field while the speaker talks.** No (see above).
- **Revision.** None. After the paste the text is not touched again in the files read.
- **Clipboard.** With the default setting it snapshots every type of every item, writes the text
  as plain text only, posts the paste, and puts the snapshot back after 500 ms if pasting
  succeeded and the user did not ask to keep the text on the clipboard
  (`Hex/Clients/PasteboardClient.swift` L52-L81, L204-L234). If the paste fails the text stays on
  the clipboard (same file L225-L233). The file sets no `org.nspasteboard.*` marker (searched
  that file and `TranscriptionFeature.swift`).
- **Methods.** Cmd+V as four CGEvent key events posted at `.cghidEventTap`
  (`PasteboardClient.swift` L302-L319). The code lists two more routes, the menu item Edit > Paste
  through AppleScript System Events (L156-L201) and setting `kAXSelectedTextAttribute` on the
  focused element (L350-L379), tried in order by `performPaste` (L270-L297). But `postCmdV`
  returns `true` unconditionally (L302-L318), so `performPaste` stops after the first route and
  the other two are unreachable in this version (reading of the code, `inference`). With the
  clipboard setting off it types the whole string through an AppleScript `keystroke`
  (L83-L90, L333-L341).
- **Permissions.** Microphone and Accessibility (README.md L27).
- **Known failing apps or fields.** None documented in the README (L1-L53): `not verified`.

### VoiceInk

Open-source, Swift, with a recording panel. Repository `Beingpax/VoiceInk`, pinned at commit
`baf4556c6d62d70d2f85d4526f39bca26d362c0f` (head on 2026-12-15, committed 2026-12-08). Found via
S-03. Paths below start at `VoiceInk/`.

- **Way.** Interim text is shown in the recorder panel, not in the field; the text is delivered
  once at the end. The streaming service hands partial text to the engine
  (`Features/Recording/Workflows/VoiceInkEngine.swift` L363-L373, the `partialTranscript`
  property), the recorder view shows it (`Features/Recording/Views/MiniRecorderView.swift` L76),
  and the delivery step pastes the final text once
  (`Features/Recording/Workflows/TranscriptionDelivery.swift` L179-L185). The panel is a
  non-activating floating panel (`Features/Recording/Presentation/MiniRecorderPanel.swift`
  L12, L22). Nearest T1 way: `floating_after_polish`, paste step only; the
  AI-enhancement step, when on, runs before the paste. No step that pastes the raw final text first
  and replaces it later was found (only the delivery file was read).
- **Methods.** Four, chosen by the user (`Infrastructure/SystemIntegration/Paste/PasteMethod.swift`
  L3-L34): `default` (clipboard and Cmd+V key events, `CursorPaster.swift` L411-L446),
  `appleScript` (clipboard and a scripted paste), `directTyping` and `remoteTyping`, which use no
  clipboard. `directTyping` posts Unicode key events on a neutral key code, in chunks of 20
  UTF-16 units with 10 ms between chunks (`DirectTextTyper.swift` L14-L17, L24-L60, L62-L97).
  `remoteTyping` uses physical key codes for receivers that discard Unicode payloads
  (`RemoteTextTyper.swift` L5-L8). These match T1's `keys` for typing; no Delete-key revision
  exists (`not verified` beyond the files read).
- **Text in the field while the speaker talks.** No for the default path (see Way).
- **Revision.** The panel's partial text is replaced as the provider revises it
  (`Features/Recording/Streaming/StreamingTranscriptionService.swift` L383-L431: committed
  segments and cumulative partials). The field is not revised.
- **Clipboard.** When "restore clipboard after paste" is on (`CursorPaster.swift` L115-L116;
  default value `not verified`), it snapshots every type, writes the text with
  `org.nspasteboard.TransientType` and `org.nspasteboard.AutoGeneratedType` and its own source
  and session types (`ClipboardManager.swift` L5-L8, L21-L24), and restores after a delay of at
  least 0.25 s and at most 5 s, unless the clipboard changed meanwhile (`CursorPaster.swift`
  L264-L300). It does not set `ConcealedType` (`ClipboardManager.swift`, whole file read).
- **Permissions.** The control permission. The developer's source comment (`claim`, the only
  source for these names and versions:
  `Infrastructure/SystemIntegration/Accessibility/ControlPermission.swift` L4-L10) says macOS 26
  and earlier call it Accessibility, macOS 27.0 to 27.2 call it "Device Control and Data Access",
  and macOS 27.3 calls it "System & App Protection Override" with an option to limit it to chosen
  apps. The comment also says a limited grant still passes `AXIsProcessTrusted()` while macOS
  drops the posted key events (L7-L10). Apple's forum thread on 27.3 (see the permission topic)
  talks about beta seeds. Every paste method checks the permission before touching the clipboard
  (`CursorPaster.swift` L84-L90). The microphone permission is not covered in the files read:
  `not verified`.
- **Known failing apps or fields.** `DirectTextTyper.swift` L4-L5 says posting events "does not
  establish that the receiving editor accepted them"; L14-L16 says other injectors use the 20-unit
  limit "for compatibility with receivers that truncate longer Unicode event payloads" (the
  developer's `claim`, and the reason for the 20-unit chunks). The file rejects control
  characters other than tab and line feed (L62-L72). When its smart-punctuation setting is on, it
  reads the field through Accessibility before pasting (`CursorPaster.swift` L93-L109); that reader
  skips secure text fields and sets `AXManualAccessibility` on the app
  (`Accessibility/AccessibilityTextReader.swift` L42, L98, L103-L107).

### FluidVoice

Open-source, Swift, with a live-preview overlay. Repository `altic-dev/FluidVoice`, pinned at
commit `493c30b4cef853c76ce894436610623d813939f5` (head on 2026-12-15, committed 2026-12-15). Found
via S-01 (the forks `xinqiyang/fluidvoice` and `hberends2/fluidvoice` were in the results, and
the upstream repository was identified from S-02 and S-03 results). Source paths below start at
`Sources/Fluid/`; `README.md` means the README at the repository root.

- **Way.** Interim text is shown in an overlay, not in the field (README.md L179, L191, L196,
  `claim`). The text is delivered after the stop: the stop snapshot is made "before awaiting ASR
  finalization" with a target captured at the start (`Services/DictationStopSnapshot.swift` L3,
  L11, L134-L138), and the delivery call carries the stop time (`Services/ASRService.swift`
  L7476-L7484). Only these files were read, so "no delivery before the stop" is an `inference`.
  Nearest T1 way: `floating_after_polish`, paste step only.
- **Methods.** Two modes, "Clipboard Paste (Recommended)" and "Direct Paste"
  (`Persistence/SettingsStore.swift` L6608-L6631). A migration sets Clipboard Paste as the mode
  (L6602-L6606); the default of a new install was not read: `not verified`. Clipboard Paste uses a
  temporary clipboard entry and Cmd+V. Direct Paste posts Unicode key events in chunks of 200
  UTF-16 units with no delay, to the preferred or focused process
  (`Services/TypingService.swift` L1205-L1212, L1239-L1247, L1318, L1444-L1498), then falls back
  to the Accessibility route: set `kAXSelectedTextRangeAttribute` and `kAXValueAttribute`, then
  `kAXValueAttribute` alone, then `kAXSelectedTextAttribute` (L1508-L1530, L1635-L1654); the HID
  tap is used only when no focused process is found (L1256-L1262). A Ghostty target forces the
  clipboard route (L860-L861). The README's "direct insertion into any
  app via accessibility APIs" (README.md L187, `claim`) does not match this order.
- **Text in the field while the speaker talks.** No (see Way).
- **Revision.** None found in the field.
- **Clipboard.** The temporary entry carries `TransientType`, `AutoGeneratedType` and
  `ConcealedType` markers plus a source and session type
  (`Services/PasteDeliveryCoordinator.swift` L140-L142, L293-L301) and is restored after paste
  (`SettingsStore.swift` L6630, `claim`). The developer's own setting text says Direct Paste posts
  text "directly without changing the clipboard. Some editors may reject or truncate it"
  (`SettingsStore.swift` L6625-L6631, `claim`).
- **Permissions.** Microphone and Accessibility (README.md L44, `claim`). It sets
  `AXManualAccessibility` on any app that contains `Electron Framework.framework`, with a 0.15 s
  messaging timeout, before a dictation starts
  (`Services/DictationAccessibilityPreparation.swift` L4-L5, L63, L70-L71). For rebuilds, the
  README says unsigned builds "may require" the permissions to be removed and granted again
  (README.md L294-L295, `claim`; unsigned builds only), and tells signed-build users to keep
  launching the same product so the grant is preserved (L282-L283).
- **Known failing apps or fields.** Its `AXSecureTextField` test (`Services/TypingService.swift`
  L17-L24) is used only on the path that sends a post-insertion key such as Return. On that path,
  a secure text field target suppresses both the insertion (L998-L1008) and the key
  (L1056-L1065); the same check covers focus and held modifiers (L60-L87). Whether a plain
  insertion with no key checks the field was not found in the files read. Its
  failure causes are listed, among them `accessibility_not_trusted`, `no_editable_target`,
  `paste_not_landed` (`Services/PasteDeliveryCoordinator.swift` L6-L29). Which apps fail is not
  listed: `not verified`.

### OpenVox

Open-source, Swift, with a "Live" mode that types while the speaker talks. Repository
`0xAnto/openvox`, pinned at commit `abfde1a805fd4daeca84ee51deabde60c2551527` (head on
2026-12-15, committed 2026-10-16). Found via S-03. Source paths below start at
`mac/Sources/OpenVox/`; `README.md` means the README at the repository root.

- **Way.** The "Live" mode types the words as they arrive; the other two modes type at key
  release (`README.md` L26-L30, `claim`). In the source, each streamed partial is a full
  transcript; only the part after what is already shown is inserted, and each insertion is its
  own paste (`TextInserter.swift` L1-L5, L111-L139; `AppDelegate.swift` L598-L604). The partials
  are append only and are not revised. In T1's terms it is another way: nearest `interim`,
  but without revision, and with the method `paste`, not `keys` or `ax`.
- **Text in the field while the speaker talks.** Yes, in Live mode, one paste per new suffix
  (`TextInserter.swift` L131-L139).
- **Revision.** None. If a partial is not an extension of what was already typed, the typer stops
  typing partials and lets the final result supply the rest (`TextInserter.swift` L22-L32,
  L131-L146). The source calls this case "never-observed" (L23).
- **Clipboard.** One lease covers a whole utterance: the first paste snapshots every type of every
  item, each paste writes the suffix as plain text, and the snapshot is restored one second after
  the last paste, unless the user copied something meanwhile (`TextInserter.swift` L14-L21,
  L43-L83). The file sets no `org.nspasteboard.*` marker (whole file searched). The paste is Cmd+V
  key events posted at `.cgSessionEventTap` from a `.hidSystemState` source (L99-L108).
- **Permissions.** Microphone and Accessibility (`README.md` L46, `claim`). After each update the
  user must remove the app from the Accessibility list and add it again, because "the toggle alone
  does not work" (`README.md` L48-L49, `claim`).
- **Known failing apps or fields.** The developer's comment says Accessibility "cannot see into
  Chromium web content reliably (Chrome/Arc/Electron build their AX tree lazily, and Slack/X
  composers came back as 'no text field')", so the app inserts into whatever has focus with no
  field check (`TextInserter.swift` L7-L12, `claim`). Per-app failures: `not verified`.

## Check of the Risks row about Wispr Flow

The Risks row "Word-by-word text at the cursor is unreliable without an input method" in
`specs/S3-personal-voice-dictation.md` says, as an inference, that "Wispr Flow itself pastes after
the speaker stops". The evidence read agrees with it, and none disagrees:

- Wispr's own pages say Flow inserts "the finished text" after the speaker stops, and that on Mac
  and Windows it pastes through the clipboard (quotes in the Wispr Flow entry, all `unversioned`,
  `claim`).
- No page read describes interim text typed into the field or a floating window with interim text
  (`not verified` for each: absence in the pages read is not proof). One W-term sentence mentions
  an "input-method recovery card" under Secure Input; what it means is `not verified`, so the
  pages do not rule out that Flow uses an input method for something.

The evidence class differs from the row's. The row says "inference"; what exists now is the
vendor's description of its own product (`claim`), with no independent check, because no app was
run. That is a note for the author, not a disagreement, so it is listed under Open questions only
as a question about wording.

## Platform topics

### Secure event input and what it blocks

- **What it is.** `EnableSecureEventInput` makes keyboard input go "only to the application with
  keyboard focus", and it is not echoed "to other applications that might be using the event
  monitor target to watch keyboard input" (`Carbon.framework/Versions/A/Frameworks/HIToolbox.framework/Versions/A/Headers/CarbonEventsCore.h`
  L2977-L2980). The header says the `EditText` and `EditUnicodeText` controls turn it on
  automatically while a password control has focus (L2980-L2984). It is counted, and ends when
  every enable has a disable, or when the app that enabled it crashes and no other app has it on
  (L2986-L2994). `IsSecureEventInputEnabled` reports whether any process has
  it on, not only the caller (L3044-L3052).

- **Terminal's Secure Keyboard Entry.** Apple Support, "Use secure keyboard entry in Terminal on
  Mac", `https://support.apple.com/guide/terminal/use-secure-keyboard-entry-trml109/mac`, read
  2026-12-15, `unversioned`, `claim`:

  > Secure keyboard entry can prevent other apps on your computer or the network from detecting
  > and recording what you type in Terminal.

  Also, same source:

  > Before you turn on secure keyboard entry, make sure other apps don’t require keystrokes from
  > Terminal.

- **What it blocks.** The header and the Terminal page describe blocking of apps that observe
  keystrokes (event monitoring, event taps). Neither says whether key events that another app
  posts to the focused field are delivered or dropped. No primary source found (search S-07):
  `not verified`. So no source read supports T1's expectation that the Terminal runs fail; they
  may type text. The runs themselves are the only evidence this milestone will have.

- **Reports from tools.** Wispr says another app's secure input "can be responsible" when its
  push-to-talk shortcuts stop working, naming 1Password as a known cause (W-perm,
  `unversioned`, `claim`, 2026-12-15). Wispr also says secure input "can block shortcuts" (W-layout,
  quote above). Those two are about hotkeys, not about inserting text. The third report, in W-term
  (quote in the Wispr Flow entry), is about a recovery card; its meaning is `not verified`.

- **App-level avoidance.** FluidVoice tests for the Accessibility subrole `AXSecureTextField`
  only on its post-insertion-key path (`Services/TypingService.swift` L17-L24, L998-L1008,
  L1056-L1065; see its entry); VoiceInk skips such fields when reading
  (`AccessibilityTextReader.swift` L104). The constant is in
  `ApplicationServices.framework/Versions/A/Frameworks/HIServices.framework/Versions/A/Headers/AXRoleConstants.h`
  L408. That is the apps' choice, not evidence of what the system blocks.

### Key events that carry Unicode text

- **The call.** `CGEventKeyboardSetUnicodeString` overrides the string that goes with a keyboard
  event, "Note that application frameworks may ignore the Unicode string in a keyboard event and do
  their own translation based on the virtual keycode and perceived event state"
  (`CoreGraphics.framework/Versions/A/Headers/CGEvent.h` L196-L203, declaration L205-L208).

- **Length limit.** The header comment states no maximum, and the Apple documentation page for the
  call, read 2026-12-15 (`unversioned`, the JSON behind
  `https://developer.apple.com/documentation/coregraphics/cgevent/keyboardsetunicodestring(stringlength:unicodestring:)`),
  states none either. The limit is therefore `not verified` as a rule of the system. What apps do:
  VoiceInk uses 20 UTF-16 units per event with 10 ms between events and never splits a surrogate
  pair (`DirectTextTyper.swift` L14-L17, L86-L93; the developer's reason is in its entry);
  FluidVoice uses 200 units with no delay and also avoids splitting a surrogate pair
  (`Services/TypingService.swift` L1318, L1488-L1498).

- **Where events can be posted.** `CGEventPost(tap, event)` posts "immediately before any event
  taps instantiated for that location" (`CGEvent.h` L347-L353); `CGEventPostToPid` posts for one
  process (L356-L373). Apps read here use `.cghidEventTap` (Hex, VoiceInk), `.cgSessionEventTap`
  (OpenVox) and `postToPid` (FluidVoice, `TypingService.swift` L1312-L1314). Whether a receiver
  behaves the same for each location: `not verified`.

- **Permission to post.** `CGPreflightPostEventAccess` and `CGRequestPostEventAccess` check and
  request "event synthesizing access" (`CGEvent.h` L404-L408). For a 27.3 beta seed, an Apple DTS
  engineer answers a developer about a prompt for keyboard-event APIs on the Apple Developer
  Forums, thread 859368, read 2026-12-15, `via page reader`, `unversioned`:

  > Have you tried this on 27.3b3? That seed includes a number of changes in this space, specially
  > related to both posting keyboard events and apps that request access showing up in System
  > Settings.

  What exactly changed: `not verified`. See the permission topic below.

### Accessibility attributes for value, selected text and selected range

All from `ApplicationServices.framework/Versions/A/Frameworks/HIServices.framework/Versions/A/Headers/`
in SDK 27.2.

- **Value.** `kAXValueAttribute`, "the contents of an editable text field" among its uses, is
  writable "Generally yes" (`AXAttributeConstants.h` L314-L337).

- **Selected text.** `kAXSelectedTextAttribute` is documented "Writable? No." and "Required for all
  editable text elements" (`AXAttributeConstants.h` L684-L694; the no is at L690). FluidVoice sets it
  anyway as its last Accessibility route (`TypingService.swift` L1646-L1649); Hex has code that
  sets it, but that code is unreachable (see the Hex entry). So whether it works is decided by the
  app, not by the header: `not verified` per app. T8 tests it. A third-party report, from the
  opening post of Apple Developer Forums thread 859368 (read 2026-12-15, `via page reader`,
  `unversioned`, a developer's report, not Apple's statement):

  > I tried AXUIElementSetAttributeValue(kAXSelectedTextAttribute) instead, but it handles only
  > plain text and fails in browsers, Electron apps and web editors.

- **Selected range.** `kAXSelectedTextRangeAttribute` is documented "Writable? Yes." (L698-L709, the
  yes at L705); `kAXSelectedTextRangesAttribute` also (L712-L723).

- **Other attributes.** `kAXNumberOfCharactersAttribute` (L744-L754) and
  `kAXVisibleCharacterRangeAttribute` (L727-L740) are read-only. VoiceInk reads text with the
  string-for-range parameterized attribute plus the character count
  (`AccessibilityTextReader.swift` L109-L125).

- **When settable.** `AXUIElementIsAttributeSettable` returns whether an attribute "can be
  modified"; it can fail with `kAXErrorCannotComplete`, "often due to a timeout"
  (`AXUIElement.h` L188-L204). `AXUIElementSetAttributeValue` is at L207-L223, and
  `AXUIElementSetMessagingTimeout` at L387-L402 (FluidVoice uses 0.15 s,
  `DictationAccessibilityPreparation.swift` L70). Which fields in the four test apps are settable
  is not known from sources: `not verified`.

- **Trust check.** `AXIsProcessTrustedWithOptions` and `kAXTrustedCheckOptionPrompt`
  (`AXUIElement.h` L55-L66). The SDK has no per-app option; VoiceInk says the 27.3 per-app check
  uses keys that "aren't in the 27.2 SDK" (`ControlPermission.swift` L27-L32, `claim`). A text
  search of the 27.2 `AXUIElement.h` for such keys found none (0 matches).

### How Chromium and Electron apps turn their Accessibility tree on

- **Chromium.** The Chromium project's accessibility page, `https://www.chromium.org/developers/design-documents/accessibility/`,
  read 2026-12-15, `unversioned`, `claim` (a legacy design page that still says "Mac OS X"; the
  Electron source below shows current behavior):

  > Mac OS X: Chromium turns on or off accessibility support based on whether it sees a client,
  > such as VoiceOver, has set the AXEnhancedUserInterface attribute on the main application
  > window.

  Also, same source:

  > For performance reasons Chromium waits until it detects the presence of assistive technology
  > before enabling full support for accessibility APIs.

  The same page names the switch `--force-renderer-accessibility` and the page `chrome://accessibility`.

- **Electron.** Electron's documentation, `docs/tutorial/accessibility.md` L27-L29 at commit
  `fb5aa93de0f75bba6066189bcb8fdd67b8c8a799` of `electron/electron` (head of the default branch
  `main` when read on 2026-12-15, committed 2026-12-16 00:15 UTC), says third-party assistive
  technology can toggle the features in an Electron app "by setting the `AXManualAccessibility`
  attribute programmatically". The same file says the user's system assistive utilities have
  priority over `app.setAccessibilitySupportEnabled` (L18-L21). In the source,
  `shell/browser/mac/electron_application.mm` L221-L268 lists `AXManualAccessibility`, makes it
  settable, and turns the complete accessibility mode on when it, or `AXEnhancedUserInterface`, is
  set; the comment at L250-L253 says Electron "specifically allows third-party apps to use" it.

- **Apps that do it.** FluidVoice (`DictationAccessibilityPreparation.swift` L63, L71) and VoiceInk
  (`AccessibilityTextReader.swift` L42, L98). OpenVox does not, and reports that Slack and X
  composers "came back as 'no text field'" (`TextInserter.swift` L7-L12, `claim`).

- **What is not known.** Whether the Slack, Notion and VS Code Claude Code input fields expose
  their value and selection after the switch is set: `not verified`. T1 records whether the
  prototype set the switch; T8 reads the result.

### InputMethodKit: marked text, commit, replacement range, selecting an input source

All from SDK 27.2 headers under `System/Library/Frameworks/`.

- **What the client receives.** The client of an input method implements `IMKTextInput`
  (`Carbon.framework/Versions/A/Frameworks/HIToolbox.framework/Versions/A/Headers/IMKInputSession.h`).
  `insertText:replacementRange:` sends "text that has been fully converted" (L62-L74).
  `setMarkedText:selectionRange:replacementRange:` inserts text "and mark it to indicate that it is
  part of an active input session"; a plain string gets the default marking, a 2-pixel underline
  at 72 dpi (L76-L89). In an AppKit text view the same roles are `insertText:replacementRange:`,
  `setMarkedText:selectedRange:replacementRange:`, `unmarkText`, `markedRange` and `hasMarkedText`
  (`AppKit.framework/Headers/NSTextInputClient.h` L35-L61).
- **Replacement range.** For `insertText` the range is relative to the start of the client
  document, `{NSNotFound, NSNotFound}` means the current selection, and "If the client does not
  support the TSMDocumentAccess protocol the replacementRange string will be ignored" (L66-L72).
  The note for `setMarkedText` repeats this for marked text (L84-L89). Which of the four test apps
  support it: `not verified`.
- **Commit and update.** In `InputMethodKit.framework/Headers/IMKInputController.h`,
  `updateComposition` sends the current composition to the client with `setMarkedText:`
  (L233-L237); `commitComposition:` is called "when the client wishes to end the composition
  session immediately", and a typical response is to call the client's `insertText` (L100-L105);
  `cancelComposition` replaces the marked text with the original string (L241-L246);
  `replacementRange` defaults to "NSNotFound", meaning the current insertion point (L262-L269).
- **Selecting an input source from code.** `TISSelectInputSource` needs the source to be
  select-capable and enabled; for an input mode its parent must be enabled
  (`Carbon.framework/Versions/A/Frameworks/HIToolbox.framework/Versions/A/Headers/TextInputSources.h`
  L952-L985; the select-capable property L248-L285). `TISEnableInputSource` "makes the specified
  input source available in UI for selection" and needs the source to be enable-capable
  (L1020-L1043). `TISRegisterInputSource` registers input method bundles from the input-methods
  folders of the system or of the user (L1199-L1254). Whether the user must still confirm a newly
  added input source in System Settings on macOS 27: `not verified`.
- **Existing tools.** No open-source dictation app that is an input method was found, but that
  rests on one search (S-04) whose results were not opened. No Wispr page read says Flow is an
  input method, and one W-term sentence mentions an "input-method recovery card" whose meaning is
  `not verified`. The `composing` way therefore rests on the headers above, not on a reference
  implementation.

### Accessibility permission, code signature and the process that started it

- **Stable signature.** From the Apple Developer Forums, "On File System Permissions" by Apple's
  DTS engineer, thread 678819, read 2026-12-15, `via page reader`, `unversioned`:

  > This relies on your code having a stable code signing identity.

  Also, same source:

  > If your code is unsigned, or signed ad hoc (Signed to Run Locally in Xcode parlance), the
  > system can't tell that version N+1 of your code is the same as version N, and thus you'll
  > encounter excessive prompts.

  The quote is about the alert for file system privacy; Accessibility is not named: that it
  behaves the same is an `inference`.

- **Designated requirement.** Apple's TN3127 "Inside Code Signing: Requirements",
  `https://developer.apple.com/documentation/technotes/tn3127-inside-code-signing-requirements`,
  read 2026-12-15 from Apple's documentation data, `unversioned`. It names the microphone and
  the keychain, not Accessibility; applying it to Accessibility is an `inference`:

  > When working with privacy-protected resources on macOS, like the microphone, you might find
  > that the system fails to remember your choices during development.

  Also, same source:

  > If these apps have mutually compatible DRs then they share access to privacy-protected
  > resources.

- **The process that started it.** Apple Developer Forums, thread 756510, DTS engineer, read
  2026-12-15, `via page reader`, `unversioned`:

  > Run by the user from Terminal — The tool’s responsible code is Terminal.

  Also, same source:

  > Spawned as a child process (a helper tool) by an app — The system treats the app as the
  > responsible code.

  So a prototype started from Terminal or from an editor is judged by the permission of that
  launcher (`inference` for Accessibility; the quote is about TCC privacy permissions in general).
  The Wispr page says its Terminal needs no permission when Flow pastes into it: "On Mac, only
  Flow needs Microphone and Accessibility permissions; your terminal needs none." (W-term,
  `unversioned`, `claim`).

- **What tools report.** FluidVoice's README says unsigned builds "may require" the permissions
  to be granted again after rebuilding (README.md L294-L295, `claim`; unsigned builds only).
  OpenVox's README says that after each update the user must remove the app and add it again
  (README.md L48-L49, `claim`). Wispr's re-verify page tells the user to toggle the permission off
  and on and to quit and relaunch (W-paste, W-perm, `claim`).

- **The permission's name and macOS 27.3.** Three sources, none of them settling it:
  VoiceInk's source comment is the only one that gives versions and names: Accessibility up to
  macOS 26, "Device Control and Data Access" on 27.0 to 27.2, "System & App Protection Override"
  on 27.3 and later, plus the limited-grant behavior (`ControlPermission.swift` L4-L10, `claim`).
  Wispr's permission page names no macOS version and reads as two settings (see its entry).
  Apple Developer Forums thread 859368 (`via page reader`, `unversioned`, 2026-12-15) is about
  27.3 beta seeds; its opening post asks:

  > Which of these puts an app under System & App Protection Override rather than the new
  > Accessibility setting?

  and reports a dialog "under macOS 27.3 beta 2". The Apple DTS reply quoted above refers to
  "27.3b3". So the 27.3 behavior is from beta seeds, two settings may exist side by side, and
  the limited-grant behavior is known only from VoiceInk's comment: `not verified` against
  Apple. For macOS 27.2, which the SDK read here matches, the pane name is `not verified`
  beyond VoiceInk's comment, so this survey does not call it "the Accessibility switch".

### Clipboard conventions for transient and concealed items

- **The convention.** `https://nspasteboard.org/`, a community specification, not Apple's, read
  2026-12-15, `unversioned`:

  > org.nspasteboard.TransientType : This marker’s presence indicates content will be on the
  > pasteboard only momentarily.

  Also, same source:

  > org.nspasteboard.ConcealedType : This marker’s presence indicates content that should be
  > treated as confidential.

  Also, same source:

  > This marker’s presence indicates content was generated by an application; the user had no
  > intention to Copy this content and may not expect to find it on the pasteboard.

  The last quote is the page's description of `org.nspasteboard.AutoGeneratedType`. That Apple
  documents these markers: `not verified`.

- **Who uses them.** FluidVoice sets all three, VoiceInk sets Transient and AutoGenerated, and
  Hex and OpenVox set none (entries above, with line numbers).

- **Reading the clipboard can prompt.** The SDK documents a pasteboard access behavior since macOS
  15.4: the general pasteboard "ask[s] upon programmatic access", an app that has triggered the
  alert is listed in System Settings, and "access that is both user originated and paste related
  will always be allowed" (`AppKit.framework/Headers/NSPasteboard.h` L50-L70, L169-L170). A
  dictation app that saves and restores the clipboard reads it programmatically. Whether the
  save-and-restore step triggers the alert on the test Mac: `not verified`.

## Open questions for the author

1. Which macOS version is the MacBook Pro on, and which name does its System Settings show for the
   permission (Accessibility, "Device Control and Data Access" or "System & App Protection
   Override")? Only VoiceInk's source comment gives names by version and a limited-grant
   behavior (`claim`); the 27.3 sources are beta seeds, and two settings may exist side by side.
   T5 and T9 should read the pane name from the Mac, not from this survey. Answered in part
   (author, 2026-12-15): the MacBook Pro runs macOS 27.2.1, the same as the Mac mini; the pane
   name is still read from the Mac.
1. The Risks row calls "Wispr Flow itself pastes after the speaker stops" an inference. The
   evidence read agrees, but it is Wispr's description of its own product (`claim`) and no app
   was run. Does the row stay as written, or should its evidence column say "vendor
   documentation" (the spec is the author's to change)? Answered (author, 2026-12-17): the row
   stays as written.
1. No source read says that key events posted by another app are blocked while Secure Keyboard
   Entry is on; Apple's pages cover only apps that observe keystrokes. So nothing supports T1's
   "expected to fail" for Terminal, and the six Terminal runs may type text. Are those runs the
   only evidence you accept, or should T10 add one run in another field with secure input (a
   password field) to separate "secure input" from "Terminal"? Answered (author, 2026-12-17): no
   other run; the six Terminal runs record what happens.
1. "No open-source dictation app that is an input method was found" rests on one search (S-04)
   whose results were not opened. Should T7 treat the lack of a reference as a reason to expect
   `composing` to fail in some apps (the replacement range is ignored by clients without
   TSMDocumentAccess), or only record it? Answered (author, 2026-12-17): only record it; no
   failure is expected in advance.

## Search log

One entry per search made or list read. Searches were made with the session's web search tool;
it does not name its engine. `Tools added` lists the tools in this survey that the entry found.

### S-01

- Date: 2026-12-15

- Source: web search

- Query:

  ```text
  open source macOS dictation app Swift hotkey inserts text into focused field Accessibility paste Whisper
  ```

- Results looked at: 18 repository addresses came back. Opened: `kitlangton/Hex`. Fork names seen:
  `xinqiyang/fluidvoice` and `hberends2/fluidvoice` (forks of `altic-dev/FluidVoice`; the upstream
  repository was read, not the forks). Not opened: `sam-pop/WhisperDictation`, `durul/dictly`, `writingmate/aidictation`,
  `lcretan/OpenWhisper.openwhispr`, `tnfssc/OpenWispr`, `egsok/openwhispr-custom`,
  `Draxo-io/spit`, `apopen/echo`, `sebsto/wispr`, `TypeWhisper`, `desgnspace/mop`,
  `larryxiao/openquack`, `davidcv5/VoxScript`, `hwrok/dictpaste`, `moona3k/macparakeet`.

- Tools added: Hex, FluidVoice.

### S-02

- Date: 2026-12-15
- Source: web search
- Query: `Wispr Flow how it inserts text paste clipboard Accessibility permission macOS help center`
- Results looked at: about 19 results. Opened, on `docs.wisprflow.ai`: W-what, W-limits, W-paste,
  W-term, W-perm, W-layout, the hands-free page
  (`https://docs.wisprflow.ai/articles/6391241694-use-flow-hands-free`) and the setup guide
  (`https://docs.wisprflow.ai/articles/3152211871-setup-guide`). Not opened: third-party pages
  (Wikipedia, a design reference, `mintlify.com/SlasshyOverhere`, `waimakers.com`,
  `sourceforge.net`, `docs.openwhispr.com`) and a Greptile page about FluidVoice whose address
  named the upstream repository `altic-dev/fluidvoice`.
- Tools added: none (Wispr Flow is named in the ticket).

### S-03

- Date: 2026-12-15

- Source: web search

- Query:

  ```text
  open source macOS voice typing app types words live into the focused text field as you speak (streaming insertion, not paste after release) GitHub
  ```

- Results looked at: about 19 results. Opened: `0xAnto/openvox`, `Beingpax/VoiceInk`, the
  `altic-dev/FluidVoice` README. Not opened: `FrigadeHQ/yap`, `gergomiklos/speech2type`,
  `Draxo-io/spit`, `TypeWhisper`, `kureinmaxim/voiceink`, `orionis/typeflux` (gitee),
  `dmmulroy/hex`, `ideaplexa/voicetypr`, `wei/VoiceInk`.

- Tools added: OpenVox, VoiceInk.

### S-04

- Date: 2026-12-15

- Source: web search

- Query:

  ```text
  macOS input method speech recognition dictation InputMethodKit open source setMarkedText voice input GitHub
  ```

- Results looked at: about 19 results, summaries only; no page was opened. Not opened:
  Apple's InputMethodKit documentation index, `writingmate/aidictation`, `uk0/typeformic`,
  `vChewing/IMKSwift` (gitee),
  `Kuberwastaken/megaphone`, `moona3k/macparakeet`, a winit pull request and Apple forum threads
  on SpeechAnalyzer.

- Tools added: none. No open-source dictation app that is an input method was found.

### S-05

- Date: 2026-12-15

- Source: web search

- Query:

  ```text
  Apple Developer Forums eskimo TCC "responsible process" Terminal launched tool privacy permission code signing designated requirement
  ```

- Results looked at: about 19 results. Opened, through the page reader: Apple Developer Forums
  threads 731504, 741622, 756510 and 678819 (the last is linked from the first two). Not opened:
  the Qt blog, Eclectic Light articles, Objective-See, MITRE.

- Tools added: none. Platform topic only.

### S-06

- Date: 2026-12-15

- Source: web search

- Query:

  ```text
  Wispr Flow help center "context awareness" Accessibility reads text field content nearby text what data does Flow capture
  ```

- Results looked at: about 17 results. Opened: W-ctx. Not opened: Wispr blog pages, FluidVoice and
  SlasshyWispr pages.

- Tools added: none.

### S-07

- Date: 2026-12-15

- Source: web search

- Query:

  ```text
  secure event input enabled CGEventPost synthetic keyboard events blocked or delivered to focused app Secure Keyboard Entry Terminal automation
  ```

- Results looked at: about 20 results. Opened: Apple Developer Forums thread 859368. The page
  reader refused thread 28605 (HTTP 429), so nothing from it was used. Not opened: the other forum
  threads, Objective-See and Jamf posts, a dev.to article, cocoa-dev archive posts.

- Tools added: none. No primary source on posted events under secure input was found.

### L-01

- Date: 2026-12-15
- Source: list read, Wispr Flow Help Center index
- Query or list: `https://docs.wisprflow.ai/llms.txt`
- Results looked at: the index of help article titles, searched for the words paste, insert,
  clipboard, real-time, stream and live. It led to W-ctx. No title is about interim or live text in
  the field; the only title with "live" is about Notetaker. Titles only; the pages behind
  them were not read, except those named in this survey.
- Tools added: none.

### L-02

- Date: 2026-12-15
- Source: list read, GitHub repository metadata and file trees
- Query or list: for each of four repositories, `kitlangton/Hex`, `Beingpax/VoiceInk`,
  `altic-dev/FluidVoice` and `0xAnto/openvox`, the head commit of the default branch and the
  recursive file tree at that commit, filtered for file names about paste, insert, clipboard,
  typing, accessibility and hotkeys. For `electron/electron` and `chromium/chromium` only the head
  commit was read (L-03 lists the files).
- Results looked at: the source files named in each entry. Files outside those were not read, which
  is why several statements above are limited to "the files read".
- Tools added: none.

### L-03

- Date: 2026-12-15
- Source: direct reads of known pages and files; no search found them
- Query or list: Apple Support, "Dictate messages and documents on Mac" and "Use secure keyboard
  entry in Terminal on Mac"; `https://www.chromium.org/developers/design-documents/accessibility/`;
  `https://nspasteboard.org/`; Apple's TN3127 and the Apple documentation data for
  `CGEvent.keyboardSetUnicodeString`; `docs/tutorial/accessibility.md` and
  `shell/browser/mac/electron_application.mm` in `electron/electron`; and the SDK 27.2 headers
  cited above. Four `chromium/chromium` source files were read and not cited.
- Results looked at: each page or file named. Each was found from the ticket's topic list or from
  a link on another page read; none came from a search.
- Tools added: none.
