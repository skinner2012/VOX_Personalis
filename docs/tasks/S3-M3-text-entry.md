# S3-M3 — Text entry research

## Goal & exit criterion

See `specs/S3-personal-voice-dictation.md`, Milestones, S3-M3.

**Exit criterion:** Done when the chosen way is in `docs/DECISIONS.md` together with its limits
(which apps were tested and which of them are supported, which fields fail, how interim text is
revised, how polished text replaces what is shown, what it allows for [R13]), and the test records
are in `results/`.

- **Real:** a desk survey of how existing dictation tools put text into a field; throwaway
  prototypes of the four ways and one hybrid, driven by scripted recognition streams instead of
  a model; test records from the author's Mac mini; a summary per way, app and stream kind;
  and the way the author chooses, with its limits, in `docs/DECISIONS.md`.
- **Absent:** any ASR model (S3-M5, S3-M6); polish (S3-M8, S3-M9), which is only simulated by
  scripted text here; voice commands (S3-M11, S3-M12), of which only the field access they need
  is probed; segmenting (S3-M4, S3-M13); the dictation app itself (S3-M10).

## How to use these tickets

One ticket, one commit; a Status change is its own small docs commit. T1 (the test plan and pass
conditions, the author's decision) and T2 (desk survey) start at once. T3 follows T1, and T4
follows T1 and T3. T5 needs T3 and T4; T6 and T7 each need T5 and can run side by side; T8 needs
T5 and T7. T9 needs T1, T5, T6, T7 and T8; then T10 (which also needs T1) → T11 (which also
needs T2 and T4) → T12 (which also needs T2). S3-M3 depends on no other milestone. Machines:
the prototypes are built, smoke-tested and, since 2026-12-28 (author), put through the recorded
tests on the Mac mini, with the author at the screen (T9, T10); nothing of S3-M3 runs on the
MacBook Pro. No ticket uses audio or a model. Every file this milestone writes under
`results/` goes in `results/S3-M3_text-entry/` (written `<results>/` below). A choice marked
"(author, date)" was made by the author; unmarked Detail is the ticket writer's naming and
mechanics.

## Tickets

### T1 — Test plan and pass conditions (author)

- **Status:** done bd7d3c4
- **Produces:** the test plan and pass conditions, written down in this ticket's Detail.
- **Detail:**
  - From the Process rule "Pass conditions are written before the experiment runs", and the
    decision part of the bullet "Read how existing dictation apps do it; test on the author's
    Mac" (a four-way split: T2 reads, T9 writes the checklist, T10 tests). Also the plan for the
    bullet "Compare at least these four" (split with T5, T6 and T7, which build the ways).
  - **Ways**, with the ids used in files:
    - `floating_at_final`: interim text in a window that never takes focus, near the caret; at
      the sentence's final result the text is pasted into the field, and the polished sentence
      later replaces it in the field.
    - `floating_after_polish`: the same window; the sentence is pasted once, when its polished
      text arrives. Both readings of "paste on finalize" are tested (author, 2026-12-09).
    - `confirmed`: only confirmed words (Glossary) are typed into the field.
    - `interim`: interim text is typed into the field and corrected in place when recognition
      revises it.
    - `composing`: an input method shows interim text as composing (marked) text, commits it at
      the final result, and replaces committed text through the input client.
    - `confirmed_with_window`: confirmed words are typed into the field and the words not yet
      confirmed are shown in the window next to the caret. A fifth way, added beyond the
      spec's four (author, 2026-12-09).
    - **Ways in the recorded tests** (author, 2026-12-27, after watching the smoke runs of T6):
      `floating_after_polish`, `confirmed`, `interim` and `composing`. `floating_at_final` and
      `confirmed_with_window` keep their smoke records and run no further: they show
      one sentence partly in the window and partly in the field, or first unpolished and then
      polished, and the author found the two texts at odds. "Every way" in the run bullets
      below means these four.
    - `floating_after_polish` does not depend on polish working, which is not certain (author,
      2026-12-27): with polish off ([R9]), or if S3-M8 and S3-M9 give no usable polish, the
      sentence is pasted once with its final text. That is the same paste, so it has no run of
      its own.
    - Replacing text already in the field (a revision, a polished sentence) uses one of two
      methods, each tested where the way types into the field: `keys` (Delete key events, then
      the new text typed) and `ax` (the Accessibility API sets the selected range, then the
      selected text). Methods per way: `floating_at_final`, `confirmed`, `interim` and
      `confirmed_with_window` each have `keys` and `ax`; `floating_after_polish` has `paste`;
      `composing` has `imk`. Ten combinations of way and method in all, six of them in the
      recorded tests. `keys` comes first
      (author, 2026-12-15): it is the path every app takes for typing, so it says best whether
      a way works in an app; `ax` runs in Notes for a comparison and elsewhere as a fallback
      ("Where each stream runs"). The probe (T8) tests the `ax` route in every app except Terminal.
    - The input method gets a minimal prototype and runs on every app below, like the other
      ways (author, 2026-12-09).
  - **Machine** (author, 2026-12-28): the recorded tests run on the Mac mini, not on the MacBook
    Pro. Both have an M4 Pro and macOS 27.3.1, and how text gets into a field depends on macOS
    and on each app's version, which every record holds; a problem found on the Mac mini can be
    fixed and rebuilt at once. Not covered: the app versions and text settings the author uses
    daily on the MacBook Pro. A short check there is left to S3-M10, which builds the app for
    that Mac. Runs already made on the Mac mini stay smoke runs and count nowhere.
  - **No model.** S3-M5 has not chosen one. Scripted streams (T3) stand in for recognition in
    two standard kinds, and every result is reported per kind, so that each way's limits are
    known whichever model S3-M5 picks:
    - `append_only`: shown text only grows at its end; no character once shown changes. It
      includes a word that grows in pieces ("dic", then "dictation") and updates that bring
      several words at once. Complete words are confirmed at once.
    - `revising`: interim words are later replaced. It replaces the last word, replaces a word
      two back, shortens one word, lengthens one, drops a word, and has one update that brings
      several words. Only unconfirmed words change, including at the final result.
  - **Every stream**: a field prepared with the prefix `Start of the note.` and the suffix
    `End of the note.`, each separated from the dictated text by one space, the caret between
    them; two sentences; polish on ([R10] simulated by a scripted polished sentence), with the
    polished first sentence arriving while the second sentence's interim text is shown. Normal
    pace: one update every 300 to 1,000 ms, near the author's rate of about one word per second
    (`docs/DECISIONS.md`, 2026-12-02, S3-M1 tickets).
  - **Recorded-only streams**, which pass or fail nothing: `revising_fast` (`revising` with
    updates 30 ms apart; cut on 2026-12-29, "Where each stream runs"); `caret_moved`
    (`revising`, with the caret moved five characters left by the prototype in the middle of the
    second sentence, as if the author had clicked); `no_confirmed` (no word is confirmed before
    the final result, which changes capitals and punctuation across the whole sentence);
    `slow_polish` (three sentences, the first one's polished text arriving during the third).
  - **Test text** is neutral sample text written for these tests, never the author's own
    writing, by analogy with the Dataset v2 text rule (`docs/DECISIONS.md`, 2026-12-02). It
    contains an apostrophe, capitals, a comma, a period, a question mark, a hyphen, a digit and
    one non-ASCII letter, and none of `@ # / : * _ >` or a backtick, which open pickers or
    apply formatting in Slack, Notion and the Claude Code input. No stream contains a line
    break; the prototypes never send Return, Tab or Escape. Neutral text may be stored by the
    services the apps sync to (Notion, Slack, iCloud Notes).
  - **Apps** (author, 2026-12-15, narrowed from seven chosen on 2026-12-09 to the four the
    author dictates into most; one field each, so an app and its field coincide; app ids in
    brackets): Notes (`notes`; a new note); Slack desktop (`slack`; a draft in the author's
    direct message to themself, or in a channel only the author is in); Notion desktop
    (`notion`; a new empty page, its first text block, not the title); the Claude Code input box
    in VS Code (`vscode_claude_code`; a separate VS Code window opened on an empty test folder,
    in a new Claude Code session, so that a prompt sent by mistake reaches no project). Terminal
    (`terminal`) is used only for the field expected to fail. TextEdit, Mail and the VS Code
    editor are not in the recorded tests (author, 2026-12-15); TextEdit stays a smoke-test app.
    Browsers are not tested (author, 2026-12-09).
  - **Field expected to fail** (kept, author, 2026-12-15): Terminal at a shell prompt with
    Secure Keyboard Entry on, scrollback cleared with Cmd+K first, the line cleared with Ctrl+C
    after, never Return; for every way, method `keys` where a way has methods, stream
    `revising`. Secure input is expected to stop it, and the run shows whether the prototype
    fails safely (no text elsewhere, secure input recorded); T2 finds the mechanism. Its
    result is recorded as expected, not as a bug: its verdict is `recorded`, with whether it
    failed safely (author, 2026-12-17), and neither secure input on at the start, nor a
    preparation, read-back or restore that fails, nor the prototype's own error (author,
    2026-12-17) makes these runs `invalid` or stops the batch. The author turns Secure
    Keyboard Entry on before the batch and off after it, clears the scrollback with Cmd+K
    before the batch and the line with Ctrl+C after each run (the prototype waits for the
    author's go in its menu between runs); the prototype sends neither.
  - **Input source**: standard runs use the U.S. or ABC layout, recorded in each run record.
    The author also uses the macOS built-in Zhuyin input method (Traditional Chinese) daily
    (author, 2026-12-09; named 2026-12-11), so one recorded-only set runs `revising` in Notes
    with Zhuyin active, for `floating_after_polish`, and `confirmed` and `interim` with `keys`
    (author, 2026-12-29). These ways leave the author's input method selected; `composing`
    selects its own input source, so it has no such run.
  - **Where each stream runs** (author, 2026-12-15; the recorded-only streams 2026-12-29):
    - Both standard streams on every app except Terminal, for every way: in Notes with both methods (six
      combinations), elsewhere with `keys` for the ways that have methods (four combinations).
    - Fallback, for standard runs only: where a way with `keys` is `not supported` in an app
      for a stream kind, and that app's probe replaced the dictated-word case through the `ax`
      route, the way runs again in that app for that stream kind with `ax`. A fallback run
      adds no further fallback, so the rule ends after one more session at most.
    - `caret_moved`, `no_confirmed` and `slow_polish` in Notes, for every way, with `keys` for
      the ways that have methods (four combinations); `caret_moved`, whose result depends on the
      app, also in Slack and the Claude Code input for the same four, and in Notion for all but
      `composing`.
    - Cut on 2026-12-29 (author), after the standard runs: `revising_fast` everywhere, since its
      pace is far from the author's one word per second and a real model will show whether it
      matters; `ax` in the recorded-only and Zhuyin runs, since the probe found that an `ax`
      write changes nothing in Slack, Notion and the Claude Code input; and `composing` in
      Notion, which failed both standard runs there.
    - The [R13] probe (T8) on every app except Terminal, over the routes `ax` and `keys` (the
      ways whose app holds Accessibility) and `imk` (`composing`); it runs first in each app's
      batch.
  - **Run volume** (author, 2026-12-29): 36 standard runs (Notes 12, the other three apps 8
    each), 23 recorded-only (Notes 12, Slack 4, Notion 3, the Claude Code input 4), 3 with
    Zhuyin, 4 on the field expected to fail and 12 probe runs: 78 in all, plus any fallback
    runs. The plan of 2026-12-27 came to 105; that of 2026-12-15, with all six ways, to 159;
    that of 2026-12-09 to about 256 (seven apps, both methods everywhere).
  - **Pass conditions** (ticket writer; the latency limit and the undo rule are the author's,
    2026-12-09). A run of a standard stream passes when all hold:
    1. Final text: the field's content read back after the run equals its content before
       preparation, with the prefix, the polished sentences joined by one space, and the suffix
       inserted at the caret. Before comparing, both sides are put in Unicode NFC, a no-break
       space counts as a space, one trailing line break is dropped, and straight and
       typographic quotes and dashes count as equal. This catches lost, duplicated and
       reordered characters, damage to text around the dictation, wrong revisions, wrong
       polish replacement, and words that the app's autocorrect or autocomplete changed.
    1. Latency: where the field can be read through Accessibility while the run plays, the
       largest time over the run's words from sending a word to reading it back in the field is
       at most 100 ms (author, 2026-12-09). The field is polled every 5 ms; a word not seen
       within 2,000 ms counts as 2,000 ms; a word revised away before it was seen is left out and
       counted. For the `floating` ways the unit is the pasted sentence; for `confirmed` and
       `confirmed_with_window` the clock starts when the word is confirmed and sent. A word is
       typed as one key event carrying its text (a word longer than 20 UTF-16 units as
       several), and the clock starts at its first event (author, 2026-12-27). Where the field
       cannot be read, latency is `not measured` and the run can still pass. Expected to bind
       mainly in native fields: Electron apps expose little through Accessibility.
    1. Clipboard: a marker put on the clipboard before the run, with a plain-text and a private
       type, is still there, both types equal, after it.
    1. Focus: the frontmost app and focused element are the same before every action and after
       the run (machine check), and the author saw no text appear anywhere else (the author's
       yes or no, asked after each batch; `not asked` in smoke runs, where it fails nothing).
  - **Undo** is recorded, not a pass condition (author, 2026-12-09): where the field can be read,
    the number of Cmd+Z presses that bring it back to its prepared content, and whether any step
    shows a word the stream had revised away.
  - **Also recorded, no pass condition:** read-backs during the run that match no expected
    state; whether text is selected at the end and where the caret is; whether the prototype
    set an Accessibility switch on an Electron app to read it.
  - **Status** per app, way, method and stream kind: `supported` when every standard run of
    that combination passes; `supported, latency not measured` when that holds and latency
    could not be measured; otherwise `not supported`, with the first condition that failed. A
    way is supported in an app for a stream kind when one of its methods is.
  - **Invalid runs.** A run is `invalid`, and is run again, when secure input was on at its
    start (except on the field expected to fail), when the prepared field did not read back as
    prepared, or when the focus check stopped it; also (author, 2026-12-17) when the prototype
    stopped with its own error (except on the field expected to fail), when the author stopped
    it, when the author's batch answer is missing (except in smoke runs), or when secure input was
    off at the start of a run on the field expected to fail. The checklist says why for each.
    Every attempt keeps its record.
  - Verdicts are computed by T4's checker from the records. Whether the milestone passes is the
    author's call (Process).
  - Changes: after this ticket is committed, only the author changes this plan, in this file, in
    a commit that touches only this file, before the first recorded run it affects; T11 lists
    each change with its date and reason.
- **Acceptance:** `git log` shows this Detail in a commit older than the first commit that adds
  a file under `<results>/runs/`; every later commit that changes it touches only this file.
- **Out of scope:** writing the streams (T3) or the checklist (T9); choosing a way (T12);
  the ASR's own latency target (Open Question 7, S3-M5).
- **Depends on:** —

### T2 — Survey: how existing dictation tools and macOS put text into a field

- **Status:** done 22172ec
- **Produces:** `<results>/survey.md`, one entry per tool, one section per platform topic, and a
  search log.
- **Detail:**
  - From the bullet "Read how existing dictation apps do it; test on the author's Mac": the
    reading part (a four-way split with T1, T9 and T10).
  - Tools: Wispr Flow (named in [R12]), macOS Dictation, and open-source macOS dictation apps
    whose source shows how they insert text, found by search. Each search gets a log entry
    (id, date, source, query, results looked at, tools added), and each open-source entry names
    the log entry that found it.
  - Per tool: which of T1's ways it uses, or another; whether text appears in the field while
    the speaker is still talking; how shown text is revised; what it does to the clipboard;
    which permissions it holds; known failing apps or fields.
  - The Risks row "Word-by-word text at the cursor is unreliable without an input method" says
    "Wispr Flow itself pastes after the speaker stops" on inference. This ticket checks it; if
    the evidence disagrees, it goes under Open questions for the author.
  - Platform topics: secure event input and what it blocks; key events that carry Unicode text,
    their length limit and where they can be posted; the Accessibility attributes for a field's
    value, selected text and selected range, and when they are settable; how Chromium and
    Electron apps turn their Accessibility tree on; InputMethodKit marked text, commit and
    replacement range, and selecting an input source from code; how Accessibility permission is
    tied to an app's code signature and to the process that started it; clipboard conventions
    for transient and concealed items.
  - Evidence: a primary source for each claim (Apple's documentation, an SDK header, source
    code, the vendor's own pages). A versioned source is pinned (a commit SHA and line range,
    an SDK header path with the SDK version); an unversioned page gets its URL, the date read
    and a quote of at most three lines, marked `unversioned`. A vendor's description of its own
    product is marked as a claim. A claim without such evidence is marked `not verified`.
  - No third-party app is installed or run.
- **Acceptance:** `survey.md` has an entry for Wispr Flow, one for macOS Dictation and at least
  two for open-source apps, each with every field above filled or marked `not verified`; it has
  a section for each platform topic above; every claim not marked `not verified` has a source
  with either a pin or a date and quote; every open-source entry names a log entry that exists.
- **Out of scope:** running Wispr Flow or any other tool; choosing a way (T12); voice-command
  design (S3-M11); editing the spec's Risks table (the author).
- **Depends on:** —

### T3 — Scripted streams and expected field states

- **Status:** done 03f9a8a
- **Produces:** package `scripts/text_entry/` (CLI pattern of `CLAUDE.md`), added to the
  `include` list in `pyproject.toml`, with `streams.py`; the stream files in
  `scripts/text_entry/streams/` (`append_only`, `revising`, `revising_fast`, `caret_moved`,
  `no_confirmed`, `slow_polish`) and `probe.json` (the T8 targets and replacements);
  `scripts/text_entry/vocabulary.txt` (every word of the streams, the prefix, the suffix and the
  probe); subcommands `streams-check` and `expected`; `tests/test_text_entry_streams.py`.
- **Consumes:** `results/S3-M2_asr-candidate-survey/summary.csv` and the shortlist entry in
  `docs/DECISIONS.md` (2026-12-08), read for how the shortlisted models emit text, so that the
  stream kinds cover them.
- **Detail:**
  - The model-free input every way is tested with (T1, "No model"). One ticket for the format,
    the files and the expected states, because each is checked against the others.
  - Stream file: `stream_id`, `kind`, `prefix`, `suffix`, and `events` in time order, each with
    `t_ms` and one of: `interim` (sentence index, the sentence's whole current hypothesis, the
    number of its leading words that are confirmed, and in `revising` a `revision` label naming
    the kind of change), `final` (sentence index, text), `polish` (sentence index, text),
    `caret_move` (characters to the left).
  - `streams-check` exits 1 when: any text has a line break or a tab, or a character T1
    excludes; a confirmed word changes, or the confirmed count falls, in a later event of the
    same sentence; `final` does not start with the confirmed words, except in `no_confirmed`;
    events are out of time order; an `append_only` stream changes a shown character; a
    `revision` label does not match the change it labels; `revising` lacks one of T1's six
    kinds of change; a standard stream does not have two sentences with the first one's polish
    between the second one's first interim and its final; a gap between updates of a
    normal-pace stream (every stream but `revising_fast`) is outside 300–1,000 ms, or of
    `revising_fast` is not 30 ms; the text
    lacks one of T1's character classes; a stream word is not in `vocabulary.txt`.
  - `expected --way <way> <stream>` prints, for each event, the field content and the window
    content the way should show after it, and the final field content (T1, pass condition 1).
  - Readings that `expected` makes and T5–T7 follow (implementer, 2026-12-15, checked by the
    audit of that date):
    - The prepared field is the prefix, one space, the caret, one space and the suffix; a way
      inserts only dictated text, and sentences are joined by one space.
    - The window shows the dictated text the field does not hold yet. So `floating_after_polish`
      keeps a sentence's final text in the window until its polished text is pasted (author,
      2026-12-15).
    - The field content of `composing` is that of `interim`; the marked text is the open
      sentence's interim text.
    - `caret_move` changes no expected state: a way is expected to keep writing where the
      dictation started (`caret_moved` is recorded-only).
    - "A word two back" is the third word from the end; "one update that brings several words"
      is read as at least one.
    - `slow_polish` is an `append_only` stream, so the late polish is its only new factor.
    - Every character class of T1 appears both in the finals and in the polished texts.
- **Acceptance:** `pytest -q tests/test_text_entry_streams.py` exits 0, with one test each for:
  `streams-check` exit 0 on the six stream files; exit 1 for each rule above on a fixture
  stream; `expected` giving the hand-written states of a three-event fixture stream for each of
  the six ways. `python -m scripts.text_entry streams-check --help` exits 0.
- **Out of scope:** anything that touches macOS (T5–T8); records and verdicts (T4); streams
  taken from real recognition output.
- **Depends on:** T1

### T4 — Run records, checker, redaction and summary

- **Status:** done 8a38717
- **Produces:** in `scripts/text_entry/`: `records.py`, `check.py`, `redact.py`, `summary.py`,
  and subcommands `check-run`, `redact` and `summarize`; one test file per module:
  `tests/test_text_entry_records.py`, `tests/test_text_entry_check.py`,
  `tests/test_text_entry_redact.py`, `tests/test_text_entry_summary.py`.
  All of `scripts/text_entry/` uses only the Python standard library and no syntax newer than
  Python 3.9, the version the Command Line Tools ship, so that it runs
  without the project's environment.
- **Detail:**
  - From the Done-when line, "the test records are in `results/`": the format of those records
    and the program that turns them into verdicts (split with T10, which makes them, and T11,
    which summarizes them). One ticket, because the checker, the redaction and the summary all
    read the same record format and are tested on the same fixtures. It lands in four commits,
    one per module with its test file, in the order `records.py`, `check.py`, `redact.py`,
    `summary.py` (author, 2026-12-11).
  - Run key: `<app>__<variant>__<way>__<method>__<stream>__a<attempt>`, the attempt counting
    from 1; `variant` is `std`, `zh_input` (the Chinese input method set) or `secure` (the field
    expected to fail). A probe run has way `probe`, its route as method and stream `probe`. The
    prototypes and T9 build the key the same way.
  - Plan CSV columns (T9 fills them): `run_key` without the attempt, `app`, `variant`, `way`,
    `method`, `stream`, `expected_failure`, `recorded_only`, `fallback` (`yes` for a row added
    by T1's fallback rule).
  - Session file: the T5 app writes `session.json` when a session starts: session id
    (`<date>_<n>`, with `_pilot` added for the pilot), machine, macOS version, prototype commit,
    the sha256 of the app and of the input method, Accessibility granted. Every record names its
    session id.
  - Run record (JSON, one per attempt): run key; stream id; way; method; app bundle id and
    version; machine (`macbook_pro` or `mac_mini`); macOS version; prototype commit; app bundle
    id and binary sha256 of the prototype, and how it was started; Accessibility trusted; secure
    input at start; keyboard layout and input source; the global text-substitution settings;
    the per-event key event size, target and delay; the content before and after preparation;
    the action log (time, event index, action, frontmost app, focused element); every read-back
    (time, method `ax`, `copy`, `imk` or `author`, text, or for `author` yes or no); per-word
    send and appearance times; clipboard marker kept, restore delay and change count; the undo
    walk; end selection; Electron Accessibility switch set; the author's batch answer; notes.
    No filesystem path, host name or user name.
  - Probe record (T8): app, route, and for each probe case read, select and replace as `yes`,
    `no` or `not available`, with the read-back that shows it, and how much of the field the
    read returned (`all`, `part`, `none`).
  - `check-run` validates a record, takes the expected states and final content from the
    record's stream file through T3's `expected`, and writes `<run key>.verdict.json`: each T1
    pass condition, computed for every run, as
    `pass`, `fail`, `not measured` or `not asked`, and the run's verdict (`pass`, `fail`,
    `invalid`, or `recorded` for anything that passes or fails nothing). A verdict file holds no
    read-back text.
  - `redact` replaces every word not in `vocabulary.txt` (T3) with `[redacted N chars]`, in every
    text-bearing field of a record (the content fields, read-backs, notes), so that no text other
    than test text reaches `<results>/`. `redact --check <dir>` exits 1 if any text-bearing field
    there holds such a word.
  - `summarize <runs dir> --plan <csv>` writes `support.csv` (one row per app, way, method and
    stream kind of the plan's standard rows: the T1 status, the first failed condition, the
    attempts made; an `ax` fallback row is its own row, for its one stream kind, and counts in
    the way's status by T1's "one of its methods" rule); `other_runs.csv` (one row per other
    planned run, probe runs aside: its
    conditions and the first that failed); `probe.csv` (one row per probe run and case);
    `sessions.csv` (one row per `session.json`); and the tables of `summary.md` (T11). Pilot
    sessions are left out of every count.
- **Acceptance:** each of the four test files exits 0 under `pytest -q`, and each module imports
  nothing outside the standard library (one test per file). One test each for:
  - `test_text_entry_records.py`: a valid run record; a valid probe record; a record holding a
    home-directory path rejected.
  - `test_text_entry_check.py`: a passing fixture record; a record failing each of the four
    pass conditions; `not measured` latency still passing as `supported, latency not measured`;
    typographic quotes and a no-break space comparing equal; each `invalid` cause of T1;
    the field expected to fail not made `invalid` by secure input or by a failed preparation,
    and giving `recorded` with whether it failed safely; a recorded-only run giving
    `recorded`.
  - `test_text_entry_redact.py`: `redact` replacing an unknown word in a note and a read-back,
    and `redact --check` exiting 1 before and 0 after.
  - `test_text_entry_summary.py`: `summarize` giving the expected `support.csv`,
    `other_runs.csv`, `probe.csv` and `sessions.csv` for a fixture plan of two apps, both stream
    kinds, one `zh_input`, one `secure`, one fallback and one probe row, with distinct run
    keys, and a pilot session left out.
- **Readings** that T4 makes and T5–T10 follow (implementer, 2026-12-17, checked by the
  post-edit check of that date):
  - App id `textedit` is allowed besides T1's five apps, for the smoke runs (T5); a TextEdit
    run counts nowhere.
  - A final read-back of method `none` (nothing could read the field) is allowed only in a run
    of the field expected to fail, or in a run that stopped early (`stopped_by` set; such a run
    is `invalid` anyway, 2026-12-27).
  - A record says why a run stopped early in `stopped_by`: `focus` (the focus check), `author`
    (the author's stop) or `error` (the prototype's own error); null when it ran to its end.
    Each makes the run `invalid` (T1, "Invalid runs"), except `error` on the field expected to
    fail. That field's run is also `invalid` when secure input was off at its start.
  - The field expected to fail gets the verdict `recorded`; its verdict also says whether it
    failed safely: `yes` when the focus check passed, the author saw no text elsewhere and the
    clipboard marker was kept; `no` when one of them failed; `not measured` otherwise.
  - A smoke run is a run whose batch was started by the command-line flag with nobody asked
    (`started_by` is `open_flag`), whichever Mac it ran on (2026-12-28; until then, any run on
    the Mac mini). In it a missing batch answer fails nothing, an answer of `no` still fails,
    and latency is not judged (T5). In a recorded test, started by the author (`open`) or by
    the flag with the author asked (`open_flag_asked`), latency is judged and a missing batch
    answer makes the run `invalid`.
  - A record of a way with a window (the two floating ways and `confirmed_with_window`) holds
    `window_position`, from Accessibility or a fixed place (T6); others hold null. An action
    log entry may hold `result`, the input client's return code or a short name (T7), never
    text.
  - The deciding attempts of a run key are its attempts that are not `invalid`, at the
    prototype commit of the latest of them; with none, the run key is `not run` (T10).
  - A way's status in an app is the best of its methods', in this order: `supported`,
    `supported, latency not measured`, `not supported`, `not run`.
  - `sessions.csv` lists the pilot session, with `pilot` set to `yes`; its runs are in no other
    file. Verdicts of smoke runs are left out of every count; a probe verdict does not say that
    it is one, so smoke records stay in `<results>/smoke/`, never in `<results>/runs/`.
  - `summarize` also writes `summary_tables.md`, the tables T11 puts in `summary.md`.
  - `redact` replaces a word cut mid-way (a read-back taken while "follow" is typed shows
    "follo"): only whole vocabulary words are known to be test text.
  - T1's fallback rule reads "that app's probe replaced the dictated-word case through the `ax`
    route" as: `replace_check` is `pass` in `probe.csv` for case `dictated_word`, route `ax`.
    The checker's comparison decides, not the prototype's own `replace` answer (author,
    2026-12-17).
- **Out of scope:** writing records (T5–T8); choosing the plan (T1, T9); the text of
  `summary.md` beyond its tables (T11).
- **Depends on:** T1, T3

### T5 — Prototype app: the `confirmed` and `interim` ways

- **Status:** done b938d2d
- **Produces:** `prototypes/text_entry/` with the Swift sources of a menu-bar app and
  `prototypes/text_entry/build.sh`, which assembles a signed `.app` bundle; smoke records in
  `<results>/smoke/`.
- **Detail:**
  - From the bullet "Compare at least these four": `confirmed` and `interim`, both methods, and
    the run harness every way uses; T6 adds the window ways, T7 `composing` (a four-way split
    with T1). One ticket, because the two ways cannot be tested without the harness.
  - The app has the form [R12] sets. The menu chooses the app and batch; a hotkey in the focused
    field starts the batch, and a second press aborts it. A command-line flag starts a batch
    after a delay for smoke runs, only if the frontmost app is then the one named.
  - Permission: the menu shows whether Accessibility is granted, each record stores it, and the
    app refuses to run without it, so a lost permission never looks like an unsupported app.
    `build.sh` signs with a local self-signed certificate, so a rebuild keeps the grant; the app
    is started with `open`, never from a terminal, so the grant is its own.
  - A batch plays the plan's runs for one app in order. Each run: wait until no modifier key is
    held; record secure input, layout and text settings; read the field; prepare it (type the
    prefix and suffix, move the caret back over the suffix) and read it back; put the clipboard
    marker; play the stream at its times; read back the final content (Accessibility, else Cmd+A
    and Cmd+C after the clipboard check, never in Terminal, then the marker restored, else the
    author's yes or no); walk undo; write the record under `out/text_entry/runs/`; restore the
    field to its content before preparation by deleting what the run added, and stop the batch
    if it does not read back so. After the batch, ask the author the focus question. Runs of
    variant `secure` follow T1's "Field expected to fail" instead: a failed step is recorded,
    the batch goes on after the author's go in the menu.
  - Safety: every key event has its modifier flags set explicitly and is posted to the target
    app's process; before every action the frontmost app and focused element are compared with
    those at the start, and on a difference the run stops and is `invalid`. The undo walk stops
    at the prepared content, at the content before preparation, when a step changes nothing, or
    on a focus difference, and presses Cmd+Z at most as many times as the run sent actions.
  - For an Electron app the app may set its Accessibility switch to read it, and records that it
    did.
  - Swift code gets a header comment and comments that say why, as Python modules do.
  - When a smoke run fails, Claude first reads the run's record (read-backs, focused element).
    If that does not tell an app's limit from a prototype bug, the author checks the field with
    Xcode's Accessibility Inspector on the Mac mini (the author installs Xcode and uses the
    Inspector, 2026-12-11): Claude names the field and the attributes to look at (whether the
    value can be read, whether the selected range can be set), and the author reports what it
    shows, as a screenshot or in words. Accessibility is never granted to the terminal or the
    editor Claude runs in. The build stays `build.sh` with `swiftc` and needs no Xcode project;
    what the Inspector shows is a lead, not a result.
  - Human steps on the Mac mini: the author grants Accessibility once to the signed app. Smoke
    runs are then made by Claude through the command-line flag in TextEdit and Notes. Latency
    and the author's focus answer are not judged in smoke runs. Smoke records are
    redacted before they are written to `<results>/smoke/`.
- **Acceptance:** `prototypes/text_entry/build.sh` exits 0 on the Mac mini; `<results>/smoke/`
  holds records of `confirmed` and `interim`, each method, each standard stream, in TextEdit and
  in Notes, whose verdicts show final text, clipboard and the machine focus check as `pass`;
  `redact --check <results>/smoke` exits 0.
- **Readings** that T5 makes and T6–T10 follow (implementer, 2026-12-27, checked by the
  post-edit check of that date):
  - Typing:
    - A replacement goes through the run's method: `keys` sends one Delete per character, then
      types; `ax` sets the selected range, the selected text, then the caret. It runs from the
      first changed character to the end of the dictated text. Text that only adds at the end
      is typed in both methods.
    - The spaces before a word go in the word's key event. A word over 20 UTF-16 units never
      splits inside a character. The preparation is typed the same way; Delete, arrows and Cmd
      keys are one key per event. A record's `chars_per_event` is that maximum, 20.
    - A word is seen at the first poll whose field holds the dictated text up to the word's end.
      Read-backs are logged only when the content changes, while the stream plays.
  - The field:
    - It may already hold text (author, 2026-12-27): the run inserts at the caret and restores
      by deleting only what it added. In a field read only by copy the text goes at the end,
      since Cmd+A loses the caret's place, and `caret_before` is null.
    - A text field is AXTextArea, AXTextField, AXComboBox or an element whose value is a
      string, never a password field. Any other element is refused before the first key.
    - When Cmd+C leaves the clipboard unchanged at the first read, the field may be empty or
      unreadable. Only a preparation that reads back exactly proves it was empty; else the run
      is refused, and the preparation text may stay in the field. A field that gives its value
      once it holds text, as Notes does, is read through Accessibility from then on.
    - Some empty fields do not read as empty: Slack's message field gives one line break, Claude
      Code's input its grey hint. Either is gone once the field holds text. When the prepared
      field, read through Accessibility, stays the preparation alone for 0.3 s, the field counts
      as empty: `content_before` is the empty text, and `app.log` says how long the text it read
      as was (2026-12-28; until 0882b28, records of Slack hold the line break).
    - The first run of a batch pins the field; a later run on another element stops the batch.
  - Stops and refusals:
    - A refused run has `stopped_by` `error` and stops the batch; the menu and `app.log` say
      why. Nothing is sent after any stop: no copy, no undo, no restore.
    - A run known to be `invalid` is refused before its first key: secure input on, or off on
      the field expected to fail. That field gets no text-field check, undo walk or restore.
    - The restore deletes nothing, and the batch stops, when the text around the run's own is
      not intact or its place is not certain. Its actions are not in the action log.
    - The undo walk runs only in fields readable through Accessibility. An app that groups the
      run's typing with an earlier edit can undo that edit too. For this reason, and because
      records hold what the field held, a test uses a new draft (T9).
  - Records and batches:
    - The author's clipboard is replaced by the marker, or by the field's text where it is read
      by copy, and is not put back.
    - On macOS 27.3 a grant limited to chosen apps is enough: Accessibility and key events
      posted to a chosen app's process work, though `CGPreflightPostEventAccess` answers no and
      events posted to the whole system had no effect (TextEdit, 2026-12-27).
    - `electron_ax_switch_set` means the switch was written; it stays on until that app quits.
      After setting it, a batch waits, for at most 5 s, until one element has had focus for half
      a second. The first time, Slack named none after 0.5 s, and VS Code named one after 2 s
      and another right after it (2026-12-28).
    - A build from uncommitted changes refuses live batches, so a record's commit is true. A
      live batch also needs the app to be started with `open`.
    - A session is one launch on one local date. A battery means `macbook_pro`, none means
      `mac_mini`; `--machine` overrides.
    - A batch started by the flag asks the author nothing, and those answers stay null, unless
      `--ask-author` is given too: then the author is asked as in a batch started by the hotkey,
      and the records say `open_flag_asked` (2026-12-28, for T10).
    - The app refuses a Terminal row whose variant is not `secure`, which `records.py` allows.
    - The dry run plays into a field in memory. Its records say so in the app bundle id and go
      only to the folder given with `--out-dir`, which must not be `out/text_entry/`.
- **Out of scope:** the window ways (T6) and `composing` (T7); the [R13] probe (T8); microphone
  input, a model, polish or voice commands; anything of the S3-M10 app beyond what the test
  needs.
- **Depends on:** T3, T4

### T6 — Prototype: the window ways

- **Status:** done 786ed46
- **Produces:** `floating_at_final`, `floating_after_polish` and `confirmed_with_window` in the
  T5 app; their smoke records in `<results>/smoke/`.
- **Detail:**
  - From the bullet "Compare at least these four" (a four-way split with T1, T5 and T7), and
    the fifth way T1 adds. One ticket, because the three ways share the window.
  - A window that never takes focus shows the text not in the field near the caret (its screen
    position from Accessibility, else a fixed place, recorded).
  - Paste: Cmd+V with the pasted item marked transient and concealed (the nspasteboard.org
    convention), the clipboard restored after a delay that is recorded.
- **Acceptance:** `<results>/smoke/` holds records of the three ways, each method, each standard
  stream, in TextEdit and in Notes, whose verdicts show final text, clipboard and the machine
  focus check as `pass`; `redact --check <results>/smoke` exits 0.
- **Readings** that T6 makes and T9–T10 follow (implementer, 2026-12-27):
  - While a sentence has its final text but not its polished text, the window also shows
    "Polishing…", so the author can tell when polish is done (author asked, 2026-12-27).
  - The sentence ends when the stream says so. Whether the author or the tool ends it does not
    change how text gets into the field; S3-M4 and S3-M10 decide that.
  - The floating ways paste a sentence when it enters the field. In `floating_at_final` the
    polished text then replaces it by typing or through Accessibility (T1); that replacement is
    not timed, since T1's unit is the pasted sentence.
  - The clipboard is put back 500 ms after the paste (Hex's figure, T2), also when the run
    stops there, unless it has changed meanwhile. The run waits those 500 ms, so the window can
    lag behind the stream.
  - The window is placed once per run, above the caret, or below it at the top of the screen;
    without a caret rectangle it goes to a fixed place near the bottom of the screen. The author
    can drag it (author, 2026-12-27); it then stays there until the app quits, and later records
    call that place `fixed`.
  - What the window shows is not in the records; the dry-run tests compare it with `expected`.
  - Cmd+V is the one Cmd key sent in Terminal, since T1 runs the floating ways there.
  - The smoke runs are in `prototypes/text_entry/smoke_plan_windows.csv` (`--plan`).
- **Out of scope:** styling the window; the other ways; deciding when the real app pastes
  (S3-M10).
- **Depends on:** T5

### T7 — Prototype: the `composing` way (input method)

- **Status:** done 1763826
- **Produces:** `prototypes/text_entry/ime/` with an InputMethodKit input method and its
  `build.sh` (build, sign, install for the current user); `composing` in the T5 app; its smoke
  records in `<results>/smoke/`.
- **Detail:**
  - From the bullet "Compare at least these four" (a four-way split with T1, T5 and T6).
  - The T5 app runs the batch: it selects the input method as input source at run start and
    restores the previous one at run end, prepares the field, reads back, checks the clipboard
    and focus, walks undo and writes the record. The input method only sets marked text,
    commits it, replaces committed text through the client's replacement range, and reports
    each call's result and what the client returns when read (read-back method `imk`). Outside
    a run it passes every key through untouched.
  - Human steps on the Mac mini: the author enables the input source once (a logout may be
    needed).
- **Acceptance:** `prototypes/text_entry/ime/build.sh` exits 0 on the Mac mini; `<results>/smoke/`
  holds `composing` records of each standard stream in TextEdit and in Notes, whose verdicts
  show final text, clipboard and the machine focus check as `pass`; the subcommand
  `redact --check <results>/smoke` exits 0.
- **Readings** that T7 makes and T8–T10 follow (implementer, 2026-12-27):
  - The composing text is the open sentence, with the space before it. At its final result the
    sentence is committed over the composing text.
  - A polished sentence replaces committed text from the first changed character to the end of
    the committed text. If another sentence is composing then, its composing text is taken away,
    the replacement is made, and the composing text is set again.
  - The input method is selected after the checks that send nothing, and before the field is
    read, so the preparation, the undo walk and the restore also go through it; the record's
    `input_source` names it. After a stop in the middle of a sentence, putting the author's
    input source back may make the app commit the composing text it already shows; TextEntry
    itself sends nothing.
  - The input method stays selected from one `composing` run to the next, and the author's input
    source is put back before a run of another way and at the end of the batch (Detail above
    says at every run end). Tried in Notes on 2026-12-27 (macOS 27.3.1): when a background app
    changes the input source, the app with focus often misses the change until it loses focus.
    In 14 tries the input method was not taken once, even after six attempts; after switching
    back, Notes often still held it. macism, an open-source switcher, describes the same
    problem and either takes focus for a moment or uses a private interface; this prototype
    does neither. T11 names this as a cost of the way.
  - So TextEntry selects again until the field stays taken for 300 ms, for at most about 5 s,
    and then refuses the run; the author can select the input method by hand and start again.
    A run is also refused when the input method is not enabled or was built from another
    commit than the app.
  - A run that does not use the input method is refused while it is selected: it passes every
    key through, so the run would look normal. It was selected during all of 27 smoke runs on
    2026-12-28; whether macOS or the author's input-source key had chosen it is not known.
  - T9 puts the `composing` runs last in each app's batch, because the app may keep the input
    method after the switch back. It passes every key through, but Zhuyin works again only
    once the app has lost focus.
  - Every way now waits for the caret to be in place before the first event. In TextEdit an
    arrow key of the preparation was still waiting when the first composing text was set, and
    became a character in the text (2026-12-27).
  - A client call has no return value; `ok` means that the call was made on a field of the
    test's app. Whether the text arrived is what the read-backs show. The field is read once
    through the input method after the stream (read-back method `imk`), and at the end of the
    run where Accessibility cannot read it.
  - Any program of the same user could send the input method a request. It holds no text of its
    own and is removed after the tests (T9).
  - The smoke runs are in `prototypes/text_entry/smoke_plan_ime.csv` (`--plan`).
- **Out of scope:** microphone input; a candidate window; the other ways; distributing or
  notarizing it.
- **Depends on:** T5

### T8 — The [R13] probe: reading, selecting and changing text already in the field

- **Status:** done 6dcb184
- **Produces:** a probe mode in the T5 app (routes `ax` and `keys`) and in the T7 input method
  (route `imk`), writing probe records (T4); their smoke records in `<results>/smoke/`.
- **Detail:**
  - From the Done-when line, "what it allows for [R13]": whether the tool can read, select and
    change text already in the field. Voice commands do not exist yet; only this access is
    probed.
  - On a field prepared with T1's prefix and suffix and one finished sentence, three cases from
    `probe.json` (T3): a word of the prefix, a two-word span of the prefix, a word of the
    dictated sentence. Each: read the field; select the target; replace it; read back to check.
    `keys` selects with Shift and Option and the arrow keys from the caret, so it reaches only
    text near the caret; that is recorded as found.
  - Where a probe smoke result is unclear, the author checks the field with the Accessibility
    Inspector on the Mac mini, as in T5: Claude names what to look at, the author reports it.
    Only probe records count as results.
- **Readings** that T8 makes and T9–T11 follow (implementer, 2026-12-28):
  - `yes` means that the route did it and a read-back shows it; `no`, that the route answered or
    sent its keys and the field shows otherwise; `not available`, that the route has no such
    call, the app does not support it, an earlier step rules it out, or nothing could read
    the field afterwards.
  - The field is restored and prepared again before each case, so every case starts from the
    field of `probe.json`, with the caret after the sentence, where dictation leaves it.
  - `ax` and `keys` replace nothing unless the selection read back as the target, because the
    next key would change other text.
  - An input method has no call that selects text, so `select` on `imk` is always
    `not available`. Its replacing call names the range, as in `composing` (T7), after the
    target was found at that range in the client's text; where the client gives no text, it
    replaces nothing (author, 2026-12-28). The T7 input method already has the calls the probe
    needs and is not changed.
  - `keys` reads with Cmd+A and Cmd+C and reads its selection back with Cmd+C. It moves the
    caret with one Left per character, because apps may differ on where Option+Left stops in
    "follow-up", then selects with Shift+Option+Right, once per word.
  - The read-back after a replacement comes from Accessibility where it can read the field, on
    every route: it is the evidence, not part of the route.
  - The probe is refused in Terminal. A probe record says nothing about the restore; when it
    fails, the batch stops and `app.log` says so.
  - In each app's batch T9 puts the `ax` and `keys` probes first (T1), and the `imk` probe last,
    next to the `composing` runs, so that the input method is selected once (T7 Readings).
  - The smoke runs are in `prototypes/text_entry/smoke_plan_probe.csv` (`--plan`).
- **Acceptance:** `<results>/smoke/` holds probe records of the three routes in TextEdit that
  `check-run` accepts as valid; `redact --check <results>/smoke` exits 0.
- **Out of scope:** any command grammar or recognition (S3-M11); fixing what the probe finds.
- **Depends on:** T5, T7

### T9 — Checklist and run plan

- **Status:** done be54c02
- **Produces:** `<results>/checklist.md` and `<results>/runs_plan.csv`.
- **Detail:**
  - From the bullet "Read how existing dictation apps do it; test on the author's Mac" (a
    four-way split with T1, T2 and T10): the author is at the screen for every batch (Process),
    so what the author sets up, watches and answers is written as a checklist.
  - `runs_plan.csv`: one row per planned run of T1 (standard, recorded-only, expected to fail,
    the Chinese input method set, probe), in T4's columns. Fallback rows are not known yet; T10
    adds them. Within an app the order is: the `ax` and `keys` probes, the runs of the other
    ways, and last the runs that use the input method, its probe included (T7; author,
    2026-12-28).
  - The runs come in three parts (author, 2026-12-28): a pilot of a few runs in each of the
    four apps; then the 36 standard and 12 probe runs, with the fallback runs they call for;
    then the other 57 (recorded-only, Zhuyin, the field expected to fail). After the second part
    the author may cut the third, by a change to T1; on 2026-12-29 it was cut to 30. Fallback
    runs are never cut, since they can make a way `supported`; the 4 Terminal runs are the only
    planned field that fails, which the exit criterion asks about.
  - `checklist.md`, session header: date; macOS version; prototype commit and the sha256 of the
    app and input method; Accessibility granted in the app's menu before the first run, and the
    apps the grant covers (Notes, Slack, Notion, VS Code, Terminal), each on Always Allow; the
    test input method enabled but not selected; secure input off (except during the Terminal
    batch, as in T1); Do Not Disturb on; keyboard layout; text options in System Settings and in
    each app (correct spelling, capitalize words, smart quotes and dashes, period with
    double-space, inline predictive text, text replacements); editor assistants active.
  - Then one section per app: how to open the new draft and put the caret in it, the run keys
    of its batches, the command that starts each, and per batch the author's answers (focus
    question; anything odd seen, such as flicker or a scroll jump) and `ok` or what went wrong.
  - Safety lines: never in a chat or mail with a recipient; Slack only in the author's direct
    message to themself or a channel only the author is in; one new draft per app and part,
    deleted after; nothing of the author's own in any field used; hands off keyboard and mouse
    while a batch runs. Terminal, as in T1: Secure Keyboard Entry on before the batch and off
    after, Cmd+K before the batch, Ctrl+C by the author after each run, the go in the menu,
    never Return. The Claude Code input, as in T1: a separate VS Code window on an empty test
    folder, a new session, never Return; a Claude Code session working in another window stays
    idle while the batch runs, so that it does not take the focus.
  - A closing section: after the last session, the author removes the app, the input method
    (Input Sources, then the file), the Accessibility grant and the signing certificate, or
    keeps them, and writes which.
- **Acceptance:** both files exist; `runs_plan.csv` has a row for every combination T1's "Where
  each stream runs", "Field expected to fail" and "Input source" bullets name, probe rows
  included; every row's run key appears in `checklist.md`; the header and the closing section
  have every item above.
- **Out of scope:** running anything (T10); changing T1's plan, which only the author does.
- **Depends on:** T1, T5, T6, T7, T8

### T10 — Run: recorded test sessions (with the author)

- **Status:** done efa1871
- **Produces:** `<results>/runs/<session id>/` (redacted records and their verdicts),
  `<results>/sessions.csv` (written by `summarize` from each session's `session.json`), the
  fallback rows added to `<results>/runs_plan.csv`, and the filled `<results>/checklist.md`.
- **Consumes:** the app and input method built and signed on the Mac mini at one commit;
  `runs_plan.csv` and `checklist.md` from T9.
- **Detail:**
  - From the bullet "Read how existing dictation apps do it; test on the author's Mac" (a
    four-way split with T1, T2 and T9). Pass conditions: T1, fixed before the first recorded
    run.
  - Only on the Mac mini (T1, Machine). The author opens each draft, puts the caret in it,
    watches the batch and answers its question; Claude starts the batch with `--start-batch`
    and `--ask-author`, checks the records and fills in the checklist from what the author
    says. The author does by hand what Claude cannot: selecting Zhuyin for its set, and the
    Terminal steps of T1 (author, 2026-12-28).
  - The first part is a pilot in Notes, Slack, Notion and the Claude Code input, in sessions
    whose id ends `_pilot`, kept under `<results>/runs/` and not counted. A problem it shows is
    fixed before the second part. Its first records must say `open_flag_asked`, or the batches
    would count as smoke runs.
  - After each session, Claude adds to `runs_plan.csv` the fallback rows that T1's rule gives
    from that session's verdicts and probe records, with `fallback` set to `yes`, in the
    session's commit; they run in a later session, and a last session runs any left after the
    planned ones.
  - Raw records stay in `out/`, which git ignores; only redacted records and verdicts go into
    `<results>/`. One commit per session.
  - A prototype fixed between sessions is a new commit and sha256 in `sessions.csv`, and a fix is
    a commit of its own under the ticket that built that part. A run is repeated only if the fix
    touches its way; every attempt stays in `<results>/runs/`, and the status uses the attempts
    at the last commit.
- **Acceptance:** every fallback row that T1's rule gives from the verdicts and probe records
  is in `runs_plan.csv`; every run key of `runs_plan.csv` has at least one record and verdict in
  `<results>/runs/` whose latest attempt is neither `invalid` nor a smoke run,
  or a checklist row saying why not;
  every row of `sessions.csv` has a macOS version, a commit, both sha256 and Accessibility granted
  `yes`; `redact --check <results>/runs` exits 0; the checklist's closing section is filled.
- **Out of scope:** fixing a prototype during a session; runs on the MacBook Pro (S3-M10);
  choosing a way.
- **Depends on:** T1, T9

### T11 — Summary of the test records

- **Status:** done 240ffa8
- **Produces:** `<results>/support.csv`, `<results>/other_runs.csv`, `<results>/probe.csv` and
  `<results>/summary.md`.
- **Detail:**
  - From the Done-when line: one section of `summary.md` for each limit it names, per way and per
    stream kind: apps tested and supported; fields that fail (expected and not); how interim
    text is revised; how polished text replaces what is shown; what it allows for [R13] (the
    probe routes `ax` and `keys` for the ways whose app holds Accessibility, `imk` for
    `composing`). Plus a section for each question that the Question's "what does each way
    cost" raises: what each way needs (permissions, input-source switching, install steps); side
    effects (undo, clipboard, end selection, autocorrect); latency; the recorded-only streams and
    the Chinese input method set; `keys` against `ax` in Notes, and the fallback runs; attempts
    per run key; any change to T1's plan.
  - Tables come from `summarize` (T4); the text only states what the records show, and cites
    `survey.md` (T2) where a tool or platform fact explains a result.
- **Acceptance:** the four files exist; `support.csv` has one row per app, way, method and
  stream kind of the standard rows of `runs_plan.csv`, and `other_runs.csv` and `probe.csv` one
  row per other planned run; `summary.md` has the five Done-when sections and the sections
  above, each covering the four ways of the recorded tests (T1) and, where runs have one, both
  stream kinds.
- **Out of scope:** choosing a way (T12); new runs.
- **Depends on:** T2, T4, T10

### T12 — Decision: the chosen way and its limits (author; Open Question 1)

- **Status:** done c8c2d33
- **Produces:** the chosen way, written down in an entry of `docs/DECISIONS.md`.
- **Detail:**
  - From the Done-when line, and Open Question 1, which the spec sends to S3-M3 for the author
    to choose. This file collects the evidence; it does not choose.
  - The choice may be one way, or one way per stated condition, such as per stream kind or a
    fallback way for apps where the first is not supported (author, 2026-12-09).
  - Changed: the chosen way or ways, with their conditions; their limits, the five items of the
    Done-when line, from `summary.md`, for both stream kinds; and what the choice requires of
    S3-M6 (for example, a confirmed-word count from the recognizer), S3-M9 (how late polished
    text may arrive) and S3-M11 (what a command can read and change).
  - Why: the author's reasons, and where the choice stands between [P3] and showing every
    revisable word at once (Open Question 1).
  - Rejected: every other way, with the limit that ruled it out.
- **Acceptance:** `docs/DECISIONS.md` has an entry with date, title, commit, Changed, Why and
  Rejected; Changed names one way, or one way per stated condition, with the five limits (for
  both stream kinds where the limit has them) and the items for S3-M6, S3-M9 and S3-M11;
  Rejected names every other way
  of T1; the entry links `<results>/summary.md`.
- **Out of scope:** building the chosen way (S3-M10); voice-command design (S3-M11); editing the
  spec (the author), which is needed to mark Open Question 1 answered, and to drop [P3] or
  change [R5] or [R10] if the choice requires it.
- **Depends on:** T2, T11

## Open questions for the author

1. **Prototype language and place.** T5–T8 are in Swift under `prototypes/text_entry/`, built
   with the Command Line Tools; the streams, checker and summary are in Python under
   `scripts/text_entry/` (ticket writer). The repository's checks cover Python and Markdown
   only, so the Swift code is not linted.
1. **Readings of the spec for `docs/DECISIONS.md`.** One entry for this file, drafted by Claude
   and committed after this file: the model is replaced by two kinds of scripted stream and
   polish by scripted text; "supported" is T1's four pass conditions, per stream kind; "paste
   on finalize" is tested in two readings; a fifth, hybrid way is added; the decision may be
   conditional; quotes and dashes compare equal; text entry has its own latency limit, apart
   from Open Question 7; "what it allows for [R13]" is read as field access (read, select,
   replace); browsers are not tested. A second entry (2026-12-15) records the narrowed apps,
   `keys` first and the run volume.
1. **Spec edits after T12.** Marking Open Question 1 answered, and any change to [P3], [R5] or
   [R10] the choice needs, are spec edits by the author with a `docs/DECISIONS.md` entry. If T2
   finds that Wispr Flow does not paste only after the speaker stops, the Risks row is the
   author's to correct.

## Audit findings

- T1–T12: audit of 2026-12-09 (36 findings: stream kinds collapsed into one status, the input
  method unable to write records, unsafe undo walk and key events, pass conditions not
  measurable as written, missing dependencies, the plan not enumerable, and wording); fixed in
  the commit that adds this file.
