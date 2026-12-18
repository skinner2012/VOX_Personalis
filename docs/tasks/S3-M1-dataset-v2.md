# S3-M1 — Dataset v2: new recordings

## Goal & exit criterion

See `specs/S3-personal-voice-dictation.md`, Milestones, S3-M1.

**Exit criterion:** Done when the first batch is recorded and the Dataset v2 manifest exists with
its train, val and test splits. Later recording batches do not reopen the milestone.

- **Real:** five recorded sessions of 100 prompts each from the author's Notion text, the tools
  to record more, a Dataset v2 manifest split by session whose test split is frozen, and a
  verified backup.
- **Absent:** training or comparing candidate models on Dataset v2 (S3-M5, S3-M7; T10 only
  measures the current model on its val split); the continuous dictation
  recording for pause measurement (S3-M4), which may later reuse the recorder but is not built
  for here; the command phrases the Risks table puts in Dataset v2, which no milestone covers
  yet (Open questions); later recording batches.

## How to use these tickets

S3-M0 and S3-M1 run side by side (author, 2026-12-02). The program tickets (T1, T3, T4, T5, T6)
start only after S3-M0's environment ticket has landed the pytest setup named in their Consumes;
the spec's table gives S3-M1 no dependency, and the template cannot name one ticket of an unfinished
milestone (Open questions). Within this file: T1, T4 and T11 have no dependencies; T1 → T2;
T1 and T4 → T5; T1 and T5 → T3; T1, T4 and T5 → T6; T2, T3 and T5 → T12 → T7; T3, T4, T5
and T6 → T13; T3, T5, T6 and T13 → T14; T7, T13 and T14 → T15; T6, T7, T14 and T15 → T8 →
T9; T8 → T10. One ticket, one commit; a Status change is its own small docs commit. Run
tickets (T7–T10, T12, T15) commit only their record under `results/S3-M1_dataset-v2/`. A choice
marked "(author, date)" was made by the author; unmarked Detail is the ticket writer's module,
file and column naming.

## Tickets

### T1 — Prompt tooling: extract candidates from the Notion export and check a list

- **Status:** done c02d52e
- **Produces:** package `scripts/dataset_v2/` (CLI pattern of `CLAUDE.md`), added to the
  `include` list in `pyproject.toml`, with `prompts.py` and two subcommands: `prompts-extract`
  (Markdown export directory → candidate CSV) and `prompts-check` (prompt list CSV → exit code
  and, at the path `--summary_out`, a summary JSON with keys `exit_code`, `list_sha256`,
  `rows_per_layer`, `flagged_rows`).
  `tests/test_dataset_v2_prompts.py` with a fixture export and its expected candidate CSV under
  `tests/fixtures/dataset_v2/`.
- **Consumes:** the pytest setup of S3-M0's environment ticket: `pytest` in the `dev` extra,
  the `tests/` directory and its conventions (no model, no author audio, installed package names).
- **Detail:**
  - From the bullet "Build prompt lists from text the author has written (Notion)": this
    ticket builds the tools; T2 is the list itself. Split, and T2 says so.
  - From the bullet "Transcripts keep punctuation and capitalization": the text of a candidate
    is kept as written, apart from removing Markdown syntax. Split with T6, which says so.
    `check` reuses the flagging functions of `extract`, so the two land as one commit.
  - Input: a Markdown export the author makes by hand; the program does not read Notion
    (author, 2026-11-30).
  - Candidates: each sentence; each heading or list item as a fragment, which short layers need
    (author, 2026-11-30); each run of two or more consecutive sentences in one paragraph as a
    passage.
  - A list item or heading with two or more sentences is read as a paragraph: its sentences
    and passages are candidates, and the item or heading as a whole is not a fragment.
    Emphasis markers are removed and a leading label such as `**Label**:` stays in the first
    sentence (author, 2026-12-07), because the author's Notion pages write lists and some
    titles this way.
  - The Notion property block is skipped: the first block of lines after a page's `#` title,
    when every line of it has the form `Key: value`. It is page metadata, not the author's
    text (author, 2026-12-07).
  - Word count: tokens after `create_normalizer(version=2)`. Layers: `w1_3`, `w4_7`, `w8_12`,
    `w13_plus` for one sentence or fragment by word count, and `passage` (author, 2026-11-30).
    No prompt over 25 words (author, 2026-11-30). A passage has 13–25 words (author,
    2026-12-02); a run of sentences under 13 words is not a passage, but each of its sentences
    is still a candidate.
  - Flags: digits, URLs, symbols other than `. , ? ! ' " - : ; ( )`, non-ASCII characters. The
    program flags; it does not rewrite (author, 2026-11-30).
  - Columns: `prompt_id`, `text`, `kind`, `length_layer`, `word_count_v2`, `flags`,
    `sentence_ids`. `prompt_id` must not reveal the text, because it appears in file names that
    reach the repository.
  - `prompt_id`: sequential ids that are only ever added, never renumbered; the final prompt
    list is the only authority for them (author, 2026-12-02). Form: `p` and five digits, from
    `p00001` (ticket writer). `prompts-extract` gives ids in the order candidates appear (files
    sorted by path, then position in the file; a passage right after its last sentence).
  - Extending a list: with `--existing_list <csv>` (the final list, or an earlier candidate
    file), numbering starts after the highest id in that file, and a candidate whose normalized
    text equals a row of that file is not output again. An id that was only ever in a candidate
    file and never in the final list may be given again; it never named a recording.
  - `sentence_ids`: for a passage, the `prompt_id`s of its sentences, taken from this output or,
    for a sentence already in the `--existing_list` file, from that file; empty otherwise.
  - `prompts-check` exits 1 when: a row still has a flag; two rows share a `prompt_id`; a
    `prompt_id` is not `p` and five digits; two rows share the same normalized text; a row's
    word count is 0 or does not match its layer, so every prompt keeps at least one word after
    `textnorm_v2`; a row has more than 25 words; a passage and one of its own sentences are both
    in the list; two passages share a sentence, so that sentence cannot be spoken in two splits
    (author, 2026-12-07); a layer has fewer rows than `--quota` (default `50,75,125,150,100`,
    the first batch of T7); with `--previous_list <csv>` (the list before an extension), a row of
    that list is missing or its text changed, or a new id is not above that list's highest id.
  - Text location (author, 2026-11-30 and 2026-12-02): no prompt or transcript text in a path
    git could track. Text-bearing files (the export, candidates, the prompt list, sheets, the
    manifest, predictions) live outside the working tree or under the ignored `out/`. Every
    subcommand in `scripts/dataset_v2/` that writes a text-bearing file exits 1 when its output
    path is inside the working tree and not ignored by git (`git check-ignore`). Committed
    fixtures hold only text written for them.
- **Acceptance:** `pytest -q tests/test_dataset_v2_prompts.py` exits 0, with one test each for:
  `prompts-extract` output equal to the expected CSV; a page's property block giving no
  candidate; a list item and a heading of two sentences each giving its sentences and no fragment;
  `prompts-extract --existing_list` with the fixture final list on a fixture export that
  repeats one of its sentences and adds new ones
  numbers the new candidates from the id after the list's highest and outputs no repeated
  sentence; `prompts-check` exit 0 on the fixture final list with `--quota 1,1,1,1,1`; exit 1
  for each of the ten rules above, including a 26-word `w13_plus` row, and for
  `--previous_list` each of a missing row, a changed text and a new id below the old highest;
  the summary JSON at
  `--summary_out` having exactly the four keys; exit 1 for an output path that git would track
  and exit 0 for one under `out/`.
  `python -m scripts.dataset_v2 prompts-check --help` exits 0.
- **Out of scope:** choosing or rewriting prompts (T2); assigning prompts to sessions (T3);
  reading Notion through a connector; automatic rewriting of digits into words; renumbering
  the final list; committing any real prompt text.
- **Depends on:** —

### T2 — The final prompt list (author)

- **Status:** done 8f76fad
- **Produces:** the decision, written down in `results/S3-M1_dataset-v2/prompt_list_summary.json`
  (written by `prompts-check --summary_out`), whose `list_sha256` identifies the final prompt
  list; the list itself stays outside the repository (Open questions: "A decision ticket whose
  artifact is outside the repository").
- **Consumes:** candidate CSV from T1, run on the author's own Notion export.
- **Detail:**
  - From the bullet "Build prompt lists from text the author has written (Notion)": the list
    itself; T1 builds the tools. Split, and T1 says so.
  - The author removes sentences that are not English or carry personal information, and
    rewrites every flagged item into the words he says, for example "3 pm" → "three p.m."
    (author, 2026-11-30). The written text is the transcript.
  - Where a layer is short of its quota, fragments of the author's text come first; if still
    short, the author writes sentences he would say. The layer shares do not change (author,
    2026-11-30). Sentences the author writes go into a Markdown file run through
    `prompts-extract --existing_list` (T1), so they get ids like every other candidate.
  - At least the first-batch quota `50,75,125,150,100`, which follows from five sessions of 100
    prompts at 10/15/25/30/20 per layer (author, 2026-11-30); more is allowed and serves later
    batches.
- **Acceptance:** `prompt_list_summary.json` exists with `exit_code` 0, `flagged_rows` 0, and
  each value of `rows_per_layer` at or above its quota.
- **Out of scope:** committing the list or any of its text; drawing session sheets (T3);
  command phrases.
- **Depends on:** T1

### T3 — Session sheets

- **Status:** done 5d448cc
- **Produces:** `scripts/dataset_v2/sessions.py` and the subcommand `plan-sessions`: from the
  prompt list, the sheets directory and `--audio_root`, writes the next `--n` session sheets
  (CSV: order, `prompt_id`, `text`, `length_layer`) into the sheets directory.
  `tests/test_dataset_v2_sessions.py`.
- **Consumes:** the `takes.csv` and `session.json` format from T5; the pytest setup from
  S3-M0's environment ticket (see T1).
- **Detail:**
  - From the bullet "Set up a recording workflow": the per-session prompt sheets. Split with T4
    and T5, which say so.
  - Per sheet, `--quota` per layer, default `10,15,25,30,20`, 100 prompts (author, 2026-11-30);
    a quota of 0 is allowed. Drawn without replacement with `--seed`; order shuffled with the
    same seed so that layers are interleaved.
  - Each prompt is kept in at most one session, also across later batches (author,
    2026-11-30). A prompt skipped during recording, or not reached before its session ended,
    goes back to the pool and may be drawn for a later session (author, 2026-12-02).
  - So a `prompt_id` is excluded when a take of it was kept (decision `keep` in the `takes.csv`
    of any session under `--audio_root`), or when it is in a sheet of the directory whose
    session has not ended: no `session.json` under `--audio_root` has the sheet's sha256 as its
    `sheet_sha256`, or
    the one that does has `status` `open` (T5), because that session can still be resumed. A
    prompt of a sheet whose session has `status` `ended` and that was not kept is back in the
    pool. No prompt is kept in two sessions, so no prompt text is in two splits.
  - Exits 1 if any layer has too few available prompts; no partial sheet is written. The text
    location rule of T1 applies to the sheets directory.
- **Acceptance:** `pytest -q tests/test_dataset_v2_sessions.py` exits 0, with one test each for,
  on fixture lists with an empty audio root unless stated: `--n 2 --quota 1,1,1,1,1` writes two
  sheets with no shared `prompt_id`; a second call with `--n 1` writes a third sheet disjoint
  from both; the same seed on a fresh directory gives sheets with the same sha256; a list too
  small for the request exits 1 and writes nothing; a sheets directory git would track exits 1;
  with every prompt of one layer in sheet 1 and the other layers in sheet 2, a fixture session
  for sheet 1 (`session.json` naming its sha256 with `status` `ended`, `takes.csv` keeping all
  but one prompt of that layer, which is skipped) and none for sheet 2, a call with a quota of 1
  for that layer and 0 for the others writes a sheet holding exactly the skipped prompt, and the
  same call exits 1 without the fixture session and with it set to `status` `open`.
- **Out of scope:** recording (T5); deciding which session goes to which split (T6); reusing a
  prompt on purpose (command phrases); drawing a prompt that was kept.
- **Depends on:** T1, T5

### T4 — Take checks

- **Status:** done 6fbdb1c
- **Produces:** `scripts/dataset_v2/take_checks.py` (one take's samples and sample rate, and
  optionally the recording's elapsed time and the prompt's word count → `pass`, `warn` or
  `fail`, with reasons and measured values), the subcommand
  `check-take <wav> [--elapsed_ms] [--word_count]` printing that result as JSON and taking every
  threshold below as an argument,
  `tests/dataset_v2_synth.py` (writes synthetic WAVs: a pass take and one per reason) and
  `tests/test_dataset_v2_take_checks.py`.
- **Consumes:** the pytest setup from S3-M0's environment ticket (see T1).
- **Detail:**
  - From the bullet "Set up a recording workflow": the checks that run on every take. Split with
    T3 and T5, which say so.
  - Thresholds (author, 2026-11-30), each a CLI argument: clipped if any sample reaches ±0.999
    of full scale; too quiet if the RMS of the whole take is below −40 dBFS; too short under
    1.0 s; too long over 30 s.
  - Two more checks (author, 2026-12-02), because a take may be cut or lose audio without the
    author noticing. Their thresholds are CLI arguments; the author set their defaults on
    2026-12-09 from the T12 pilot (Open questions: "Defaults of the two new take checks").
    - Dropped audio, a failure: `gap_ms` = `elapsed_ms` − samples / sample rate × 1000; the take
      fails when the absolute `gap_ms` exceeds `--max_gap_ms` (default 30; 100 until
      2026-12-09).
    - Duration against word count, a warning: at the author's rate of about one word per second
      (author, 2026-12-02), the take warns when its duration is under `word_count` ×
      `--min_sec_per_word` (default 0.5) or over `word_count` × `--max_sec_per_word` (default
      2.0) + `--allowance_sec` (default 3.0, for the silence before and after).
  - Both live in this module, not in T5, because they are checks on one take like the other
    four: the elapsed time and the word count are inputs, so every check is tested here on
    synthetic data, and T5 only supplies the two values. Without an input, its check is
    reported as not run.
  - Result: `fail` if any failure reason; otherwise `warn` if any warning; otherwise `pass`. All
    reasons are reported. `check-take` exits 1 on `fail` and 0 otherwise.
  - No WAV is committed; the tests generate them in a temporary directory.
- **Acceptance:** `pytest -q tests/test_dataset_v2_take_checks.py` exits 0, with one test each
  for: the pass take passes; each of the five failure takes (clipped, quiet, short, long, a
  sample count 500 ms short of `elapsed_ms`) fails with exactly its own reason; a 3 s take with
  a word count of 20 gets `warn` with only the word-count reason; a take with one failure and
  that warning gets `fail` with both reasons; without `elapsed_ms` and `word_count` the two new
  checks are reported as not run; `python -m scripts.dataset_v2 check-take` on the generated
  clipped WAV exits 1 and prints its JSON.
- **Out of scope:** the server and page (T5); measuring the elapsed time (T5's page); trimming,
  resampling or denoising audio; checks on what was said.
- **Depends on:** —

### T5 — Recording server and page

- **Status:** done b1028ff
- **Produces:** `scripts/dataset_v2/recorder/` (FastAPI app, one static page and its script),
  the subcommand `record --sheet <csv> --audio_root <dir> --results_dir <dir>`, which also takes
  `--environment` and every threshold argument of T4, the subcommand
  `close-session --audio_root <dir> --session_id <id> --results_dir <dir>`,
  `tests/test_dataset_v2_recorder.py`, and `httpx` added to the `serving` extra for FastAPI's
  test client. FastAPI and uvicorn come from the existing `serving` extra; the upload takes the
  raw request body, so no multipart package is added.
- **Consumes:** take checks and the WAV generator from T4; the word count of T1 (tokens after
  `textnorm_v2`); the pytest setup of S3-M0's environment ticket (see T1).
- **Detail:**
  - From the bullet "Set up a recording workflow": the recorder. Split with T3 and T4, which say
    so. The recorder, resuming and `close-session` are one ticket: all three read and write the
    same session state (`session.json`, `takes.csv`, the `sessions.csv` row) through one module,
    and a recorder without them would leave every session cut short open, which T3 and T6
    refuse.
  - A local web page and a small server (author, 2026-11-30). The server runs on the Mac mini
    and binds `127.0.0.1` only; the author opens the page in a browser on the MacBook Pro
    through `ssh -L`, at `localhost`, which the browser treats as secure, and records with the
    MacBook Pro built-in microphone (author, 2026-11-30).
  - All sessions are recorded in one fixed quiet room (author, 2026-11-30), so the new test set
    measures quiet-room use only.
  - The page calls `getUserMedia` with `echoCancellation`, `noiseSuppression` and
    `autoGainControl` false and one channel, and captures raw PCM with an AudioWorklet, not
    MediaRecorder; the server writes mono 16-bit WAV at the microphone's native sample rate
    (author, 2026-11-30). The AudioContext runs at the track's reported sample rate, and a
    session does not start when the two differ.
  - A session does not start unless the browser reports `echoCancellation`,
    `noiseSuppression` and `autoGainControl` all false and one channel, and the input's label
    names the MacBook Pro built-in microphone; the page says why in text (author,
    2026-12-07). The label is stored in `track_settings`, so `device` is checked, not assumed.
  - The AudioContext runs for the whole session. The page measures `elapsed_ms` with
    `performance.now()` from the Record press to the Stop press and sends the blocks that arrive
    between the two, so a cut or a lost block shows as a gap in T4's dropped-audio check.
  - Endpoints: `GET /` (the page); `POST /session/start` (JSON: the track settings and sample
    rate the browser reports → session id and first prompt);
    `POST /take?prompt_id=&sample_rate=&elapsed_ms=` (raw little-endian float32 PCM → T4's
    check JSON and a take number); `POST /decision` (JSON: `prompt_id`, take number, `keep` |
    `rerecord` | `skip` → next prompt); `POST /session/end`. The server computes the prompt's
    word count from the sheet's `text` with T1's word count and passes it, with `elapsed_ms`,
    to T4's checks.
  - Session id: the start time on the server, `YYYYMMDD-HHMMSS`. Files go to
    `<audio_root>/<session_id>/<session_id>_<prompt_id>.wav`. Beside them,
    `planned_prompts.csv` (`order`, `prompt_id`, no text) keeps the sheet's order, so
    `close-session` can count `prompts_planned` and `not_reached` without the sheet.
  - One recorder or `close-session` at a time per audio root, held by a lock for the life of the
    process, so no session is changed by two processes. A new session is refused when one of
    its sheet's prompts was kept in any session or is planned in an open one (T3).
  - A sheet has at most one session, so no prompt is kept twice (T3). `record` exits 1 before
    starting the server when a `session.json` under the audio root names the sheet's sha256
    with `status` `ended`; when that `session.json` has `status` `open`, `record` resumes that
    session instead of starting one.
  - Resuming (author, 2026-12-02): a session cut short, by a page crash or a dropped
    connection, continues as the same session, with the same id and directory, and its kept
    takes stay. It continues at the first prompt in sheet order with neither a `keep` nor a
    `skip` decision. Two ways in:
    - The page is reloaded while the server still runs: `POST /session/start` on a server whose
      session is open returns that session and its next prompt, not a new one.
    - The server was restarted: `record` on the same sheet finds the open `session.json` and
      resumes it, with the thresholds stored there.
  - Each resume appends its server time to `resumes` in `session.json`. A resume whose reported
    sample rate or processing flags differ from `session.json` is refused (HTTP 409), so one
    session has one setting. The threshold arguments and `--environment` are optional: a new
    session takes T4's defaults and `quiet-room` when they are left out, a resume takes the
    stored values, and `record` exits 1 when one given for a resume differs from the stored
    value.
  - A take under way when the session is cut short has no decision, so it counts as not
    recorded (author, 2026-12-02). `POST /take` appends its `takes.csv` row with an empty
    decision, and `POST /decision` fills it in. The audio of an undecided take is held only in
    the server's memory, so it is never stored; on resume, every row still without a decision
    gets the decision `interrupted`, and its prompt is recorded again.
  - Whether a resume is still the same sitting, as the spec's session is, is the author's
    judgement; the recorder sets no time limit (Open questions: "A session cut short"). If it
    is not, the author closes the session and draws a new sheet.
  - Closing a session never resumed: `close-session` ends an open session as it stands (ticket
    writer's reading, Open questions: "A session cut short"). It completes `session.json` and
    appends the `sessions.csv` row as session end does, with `closed_early` true; the kept takes
    form a session of fewer clips, and its prompts not kept go back to the pool (T3).
  - One prompt at a time, in sheet order. After each take the page shows T4's result. On `pass`
    the author chooses Keep or Re-record; on `warn` the page shows the warning and the author
    still chooses Keep or Re-record (author, 2026-12-02); on `fail` only Re-record or Skip. The
    author alone judges whether the take matches the prompt; slips, restarts and fillers are
    re-recorded, not transcribed (author, 2026-11-30).
  - While recording, the page shows the elapsed time with the session's `max_duration_s` as
    its limit, and the `too_long` message names that limit and says to re-record a little
    faster or Skip. The server sends `max_duration_s` with every progress reply, so the page
    holds no number of its own (author, 2026-12-09, after the T12 pilot).
  - Only the kept take's audio is stored (author, 2026-11-30). Every take is a row in
    `<audio_root>/<session_id>/takes.csv`, with the columns `prompt_id`, `take`, `start_ms`
    (Unix time in milliseconds, server clock: the upload's arrival minus `elapsed_ms`),
    `duration_s`, `elapsed_ms`, `gap_ms`, `peak`, `rms_dbfs`, `check` (`pass` | `warn` |
    `fail`), `reasons`, `decision` (`keep` | `rerecord` | `skip` | `interrupted`, empty while
    undecided). A warning is thus recorded with its take
    (author, 2026-12-02).
  - `session.json`, written at session start with `status` `open` and completed at session end
    with `status` `ended`, so that a session cut short still names its sheet. Keys:
    `session_id`, `status`, `start`, `end`, `resumes` (server times only), `closed_early`,
    `environment` (`--environment`, default `quiet-room`), `device` (`macbook_pro_builtin`),
    `track_settings` (as reported), `sample_rate`, `thresholds` (every threshold of T4),
    `sheet_sha256`. A session has ended once `POST /session/end` or `close-session` has set
    `status` `ended`; only then can it not be resumed.
  - At session end, one text-free row is appended to `<results_dir>/sessions.csv`, with the
    columns `session_id`, `date`, `environment`, `device`, `sample_rate`, `echo_cancellation`,
    `noise_suppression`, `auto_gain_control` (as reported), `prompts_planned`, `kept`,
    `kept_with_warning`, `skipped`, `not_reached`, `discarded_takes`, `interrupted_takes`,
    `resumes`, `closed_early`, `kept_minutes`, `thresholds` (JSON). `kept` and `skipped` count
    prompts; `not_reached` = `prompts_planned` − `kept` − `skipped`, so a prompt recorded but
    neither kept nor skipped is not reached; `discarded_takes` counts takes decided `rerecord`
    or `skip` (author, 2026-12-07). The row is written after `status` `ended`, once per
    session id, and `record` and `close-session` add a missing row for an ended session.
  - The test module starts with `pytest.importorskip("fastapi")`, so `pytest -q` in an
    environment with only the `dev` extra skips it instead of failing at import.
- **Acceptance:** in an environment installed with `pip install -e ".[dev,serving]"`,
  `pytest -q -rs tests/test_dataset_v2_recorder.py` exits 0 with no test skipped, using FastAPI's
  test client, a fixture sheet and a temporary audio root, one test each for: `GET /` returns a page
  whose script sets the three constraints to `false`; `POST /take` with a pass take returns a
  passing check, and `POST /decision` with `keep` writes a WAV with the posted sample rate and a
  `keep` row in `takes.csv`; `POST /take` with a clipped take, and with a take whose samples
  fall 500 ms short of `elapsed_ms`, returns a failed check and `POST /decision` with `keep` for
  it is refused (HTTP 409); a take with the word-count warning returns `warn`, `keep` for it is
  accepted, and its `takes.csv` row has `warn` and the reason; after `rerecord`, no WAV of that
  take remains; `POST /session/start` writes `session.json` with the sheet's sha256 and
  `status` `open`; `POST /session/end` sets `status` `ended` and appends one row to
  `sessions.csv`; after one kept take and one uploaded but undecided take, a second
  `POST /session/start` returns the same session id and the undecided take's prompt, that take's
  row has decision `interrupted`, no WAV of it exists, and `resumes` has one entry; a new app
  built for a sheet whose `session.json` is open, as after a server restart, resumes the same
  session at the first prompt with neither `keep` nor `skip`; a resume reporting another sample
  rate is refused (HTTP 409); `close-session` on an open session sets `status` `ended` and
  `closed_early` true and appends one row; `python -m scripts.dataset_v2 record` on a sheet whose
  `session.json` has `status` `ended` exits 1; a start reporting
  a processing flag true, two channels, a label that does not name the built-in microphone, or
  a context rate that differs from the track's is refused (HTTP 409); a second `record` or a
  `close-session` on an audio root another recorder holds exits 1; a crash between
  `session.json` `ended` and the `sessions.csv` row is repaired by the next `record` with one
  row.
- **Out of scope:** playback or waveform display; free dictation without prompts (S3-M4); any
  use from outside `localhost`; a time limit on resuming; resuming a session that has ended;
  the manifest (T6).
- **Depends on:** T1, T4

### T6 — Manifest builder, split rule and check

- **Status:** done 738dea2
- **Produces:** `scripts/dataset_v2/manifest.py` and two subcommands. `build` (session
  directories + `--sheets_dir` + `--audio_root` → manifest CSV, and text-free records in
  `--results_dir`). `check` (manifest + `--audio_root`, optional `--frozen` → exit code and a
  `--report_out` JSON with keys `exit_code`, `manifest_sha256`, `rows_checked`, `missing`,
  `mismatched`, `rows_per_split`, `frozen_test_matches`, which is null without `--frozen`).
  `tests/test_dataset_v2_manifest.py`, which builds five fixture sessions of two takes each
  (WAVs from T4's generator, `takes.csv`, `session.json`) and their sheets.
- **Consumes:** the `takes.csv` and `session.json` format from T5; the sheets from T3; layers
  and word counts from T1; the WAV generator from T4; the pytest setup from S3-M0's environment
  ticket (see T1).
- **Detail:**
  - From the bullet "Transcripts keep punctuation and capitalization": `transcript_raw` is the
    prompt text exactly as recorded. Split with T1, which says so.
  - The text comes from the sheet the session was recorded from, not from the prompt list
    (author, 2026-12-07): for each session, `build` finds the sheet under `--sheets_dir` whose
    sha256 equals `sheet_sha256` in `session.json`, and exits 1 when none does. A later edit to
    the prompt list cannot change a recorded transcript. A sheet row with the wrong number of
    cells, a `length_layer` outside T1's five, or a layer that does not match its word count
    exits 1. Sheets are read as `utf-8-sig`.
  - When `--out_manifest` already exists, `build` exits 1 if a row of it would disappear or
    change its `transcript_sha256`, `audio_sha256` or `split`.
  - From the bullet "Dataset v2 is split into train, val and test by recording session": this
    ticket implements the rule; T7 records the sessions and T8 applies the rule. Split, and both
    say so.
  - `check` validates the schema that `build` writes, through the same column list, and `build`
    ends by running it; the two land as one commit.
  - Dataset v2 holds only the new recordings (author, 2026-11-30). Dataset v1 and the 108
    correction clips (the `feedback` rows of `results/M7_feedback_finetune/merged_manifest.csv`)
    are not in it.
  - Columns: every Dataset v1 manifest column, so that `scripts/fine_tuning/data.py` reads the
    manifest unchanged (author, 2026-11-30): `dataset_version` = `v2`, `source` =
    `s3_recording`, `recording_device` from `session.json`, `timestamp_ms` = the take's start,
    duration bins and hashes from `scripts/dataset_versioning/`. Added: `audio_relpath`
    (`<session_id>/<file_name>`, relative to the audio root), `session_id`, `prompt_id`,
    `length_layer`, `word_count_v2`, `word_bucket` (`1-3`, `4-7`, `8-12`, `13+`), `environment`,
    `sample_rate`. Rows are the `keep` takes of `takes.csv`. `build` exits 1 when a
    `session.json` under `--audio_root` has `status` `open`, because that session can still
    change (T5); a session closed early is built like any other. `file_name` is unique and no
    `prompt_id` is in two rows, because each prompt is kept in at most one session (T3, T5).
  - `audio_path_resolved` is absolute, built from `--audio_root`, because the training loader
    opens it as is. `audio_relpath` lets `check` and a later `build` work from another root.
  - The assignment file is `<results_dir>/split_assignment.json`: `build` reads it when it
    exists and writes it when it does not; there is no other way to pass one.
  - Split rule (author, 2026-11-30 and 2026-12-02). Without an assignment file, the sessions
    are sorted in ascending order of the hex sha256 of the session id, and `--first_batch`
    (default `3,1,1`) gives how many go to train, val and test, taken in that order from the
    start of the sorted list: the first three to train, the next to val, the last to test. The
    result goes to `split_assignment.json` (session id → split),
    and the test rows to `test_set_v2_frozen.csv` with `file_name` and `audio_sha256` only
    (author, 2026-12-02): `pair_sha256` or `transcript_sha256` beside `audio_sha256` would let a
    guessed short transcript be confirmed. With an assignment file, listed sessions keep their
    split and every new session goes to train; the test split never changes.
  - The frozen list is written only by the run that writes the assignment file. `build` exits 1
    when the assignment file exists without the frozen list, when it names no val or no test
    session, or when it names a session that has no kept take; and when val or test would get
    no rows.
  - A failed `build` writes nothing: the manifest is written first, to a temporary file renamed
    into place, then the files in `--results_dir`; an `OSError` is exit 1.
  - `check` exits 1 when: a column is missing or unknown; an audio file is missing under
    `--audio_root` or its sha256 differs; a row's `pair_sha256` does not match its audio and
    `transcript_raw`; a `transcript_raw` has no words after `textnorm_v2`; a session is in two
    splits; a `prompt_id` is in two rows; a duration exceeds 30 s; with `--frozen`, the test
    rows differ from the frozen list. Also when: a row has the wrong number of cells; a
    `length_layer` is not one of T1's five; a `transcript_raw` is one of pandas' default
    missing-value strings (`NA`, `None`, `null`, `nan` and the rest), which
    `scripts/fine_tuning/data.py` would read as missing; two rows share an `audio_sha256`; a
    row's `sample_rate` differs from its WAV header. `check` writes `--report_out` on every
    exit, so an old report is never left in place.
  - `build` also writes `dataset_v2_summary.json` and `dataset_v2_report.md`. The summary's
    keys: `manifest_sha256`, `total_rows`, `total_minutes`, `rows_per_split` and
    `minutes_per_split` (keys `train`, `val`, `test`), `rows_per_split_bucket` (split → word
    bucket → rows, every bucket present, 0 when empty), `rows_per_layer`, `sessions_per_split`.
    The report shows the same numbers. No text, and no `pair_sha256` or `transcript_sha256`.
    The manifest falls under T1's text location rule.
- **Acceptance:** `pytest -q tests/test_dataset_v2_manifest.py` exits 0, with one test each for:
  `build` on the fixtures exits 0, writes 10 rows and a `split_assignment.json` with 3/1/1
  sessions; `check --frozen` exits 0 and its report has every key above with
  `frozen_test_matches` true; a sixth session built afterwards goes to train and leaves
  `test_set_v2_frozen.csv` byte-identical; one changed byte in a test WAV makes `check` exit 1
  with `mismatched` 1; one changed character in a `transcript_raw` makes `check` exit 1; no file
  written to `--results_dir` contains `transcript_raw`, `transcript_sha256`, `pair_sha256` or a
  fixture prompt's text; a manifest path git would track exits 1; a fixture session with
  `status` `open` makes `build` exit 1; a rebuild after one character of a test prompt changes
  in the prompt list gives the same manifest; a rebuild after one character changes in a
  sheet exits 1 and leaves the manifest and the frozen list unchanged; an assignment file
  without the frozen list makes `build` exit 1 and writes no frozen list.
- **Out of scope:** including Dataset v1 or the correction clips; merging manifests for training
  (S3-M5, S3-M7); a manual choice of splits; changing `scripts/dataset_versioning/` or
  `scripts/fine_tuning/`.
- **Depends on:** T1, T3, T4, T5

### T7 — Run: record the first batch

- **Status:** done b1ab52c
- **Produces:** five recorded sessions under the author's audio root, and their five rows in
  `results/S3-M1_dataset-v2/sessions.csv`.
- **Consumes:** the final prompt list from T2; `plan-sessions` from T3; the recorder from T5.
- **Detail:**
  - From the bullet "Dataset v2 is split into train, val and test by recording session": the
    five sessions of the first batch (author, 2026-11-30). Split with T6 and T8, which say so.
  - Five sheets from `plan-sessions --n 5` (T3), one per sitting, each recorded with T5. Which
    session is test is decided only afterwards, in T8, so the author does not know it while
    recording (author, 2026-11-30).
  - If a threshold is changed after a session, the change is in that session's row; earlier
    sessions are not recorded again.
  - A session cut short is resumed or closed as T5 says. One closed early still counts as one
    of the five; its rows show it (`closed_early`, `not_reached`), and its prompts not kept go
    back to the pool (T3).
- **Acceptance:** `results/S3-M1_dataset-v2/sessions.csv` has five rows, each with
  `prompts_planned` 100, `device` `macbook_pro_builtin`, `environment` `quiet-room`, and
  `echo_cancellation`, `noise_suppression` and `auto_gain_control` all `false`. A row is
  written only when a session ends (T5), so five rows mean five ended sessions.
- **Out of scope:** recording more than five sessions in this ticket; command phrases; the
  continuous dictation recording (S3-M4); listening to or judging takes after the session.
- **Depends on:** T2, T3, T5, T12

### T8 — Run: build Dataset v2 and freeze its test split

- **Status:** done cd68442
- **Produces:** the Dataset v2 manifest outside the repository, and in
  `results/S3-M1_dataset-v2/`: `dataset_v2_summary.json`, `dataset_v2_report.md`,
  `split_assignment.json`, `test_set_v2_frozen.csv`, `check_report.json`.
- **Consumes:** `build` and `check` from T6 with T14's exclusion list; the sessions of T7;
  T15's `excluded_takes.csv`.
- **Detail:**
  - From the bullet "Dataset v2 is split into train, val and test by recording session": applies
    T6's rule to the five sessions of T7. Split with T6 and T7, which say so.
  - `build` with the default `--first_batch 3,1,1`, then `check --frozen` with `--report_out`.
  - `build` reads T15's `excluded_takes.csv` from `--results_dir` (T14).
- **Acceptance:** the five files exist; `check_report.json` has `exit_code` 0,
  `frozen_test_matches` true, and the same `manifest_sha256` as the summary;
  `split_assignment.json` lists the five session ids of `sessions.csv`, three train, one val,
  one test; the summary's `total_rows` equals the sum of `kept` in `sessions.csv` minus the rows of
  `excluded_takes.csv`, and `excluded_rows` equals those rows; every value
  of the summary's `rows_per_split_bucket.test` is at least 1;
  `grep -lE 'transcript_raw|transcript_sha256|pair_sha256|"text"' results/S3-M1_dataset-v2/*`
  prints nothing.
- **Out of scope:** any model run on the new splits (T10, S3-M5, S3-M7); later batches; editing
  takes or transcripts after recording.
- **Depends on:** T6, T7, T14, T15

### T9 — Run: back up Dataset v2 and verify the copy

- **Status:** done 3864419
- **Produces:** a copy of the audio root (audio, `takes.csv`, `session.json`), the prompt list,
  the sheets and the manifest at a second location the author chooses (author, 2026-11-30), and
  `results/S3-M1_dataset-v2/backup_check.json` and `results/S3-M1_dataset-v2/backup_files.json`.
- **Detail:**
  - From the Risks row "The assets exist only on the author's machines"; not from a milestone
    bullet.
  - The location is not written in the repository.
  - `check --audio_root <copy> --report_out` (T6) on the manifest recomputes every
    `audio_sha256` from the copy and writes `backup_check.json`.
  - The audio check does not cover the other files (`takes.csv`, `session.json`, the prompt
    list, the sheets, the manifest), and the manifest cannot be rebuilt without them. They are
    compared byte for byte with `diff -rq` between each original directory and its copy;
    `backup_files.json` records `files_compared` and `diff_exit_code`, with no names or paths.
- **Acceptance:** `backup_check.json` has `exit_code` 0, `rows_checked` equal to the summary's
  `total_rows`, and `missing` and `mismatched` both 0; `backup_files.json` has `diff_exit_code` 0
  and `files_compared` greater than 0.
- **Out of scope:** backing up Dataset v1, checkpoints or `out/`; automating backups of later
  batches.
- **Depends on:** T8

### T10 — Run: current model on the Dataset v2 val split (Open Question 5)

- **Status:** done 4d88761
- **Produces:** `results/S3-M1_dataset-v2/oq5_v2_val/metrics.json` and
  `results/S3-M1_dataset-v2/oq5_v2_val/report.md`, copied from the run's `--results_dir`.
- **Consumes:** the Dataset v2 manifest and the `manifest_sha256` in `dataset_v2_summary.json`
  (T8). From S3-M0: `python -m scripts.dataset_versioning.localize`, which checks
  `<audio_dir>/<audio_relpath>` when the manifest has that column; `--eval_only --results_dir`,
  which writes `predictions.csv`, `metrics.json` and `report.md`, of which only
  `predictions.csv` holds text; the environment of `constraints-s3-m0.txt`; the S1-M7 batch 2
  adapter named in the Baseline table.
- **Detail:**
  - From Open Question 5, which the spec sends to S3-M1 and S3-M7. This ticket measures; reading
    the result is left to S3-M7. Only the val split (author, 2026-11-30).
  - On the Mac mini, in the environment of `constraints-s3-m0.txt`. First `localize` with
    `--manifest` (the Dataset v2 manifest), `--audio_dir` (the audio root),
    `--expect_manifest_sha256` (from `dataset_v2_summary.json`), `--out` under `out/`, and no
    `--frozen_test`. Then `python -m scripts.fine_tuning --eval_only --eval_split val` on the
    local manifest, with `--model small.en` (the CLI default is `whisper-base.en`), the S1-M7
    batch 2 adapter, `--device cpu`, `--beam_size 1`, `--temperature 0.0`, and
    `--baseline_metrics` set to
    `results/M2_baseline_eval/small_en/baseline_metrics.json` (required by the CLI; the
    comparison it prints is against Dataset v1 val and is not part of the record), and
    `--results_dir` and `--out_dir` both under `out/`.
  - Only `metrics.json` and `report.md` are copied into `results/`. The local manifest and
    `predictions.csv` hold text and stay under `out/` (T1's text location rule).
  - This path decodes one 30-second Whisper window per clip. Every Dataset v2 clip is at most
    30 s (T4, T6), so no clip is cut.
  - Pass condition: none. The run decides nothing.
- **Acceptance:** both files exist; in `metrics.json`, `split` is `val`, `n_clips` equals
  `rows_per_split.val` in `dataset_v2_summary.json`, `manifest_sha256` equals the summary's,
  `adapter_sha256` is `db99a5974c74a2696dbb9ef14b527fb3c50f0630a00c17f09419cca2796dcfc6`,
  `beam_size` is 1, `temperature` is 0.0, `base_model` and `textnorm` equal the literal values
  S3-M0's ticket file defines for `small.en` and `textnorm_v2`, and `buckets` has the entries
  `1-3`, `4-7`, `8-12`, `13+` in that order.
- **Out of scope:** the Dataset v2 test split; the train split; changing `--eval_only` or
  `localize`; training; any conclusion on Open Question 5; the comparison against Dataset v1
  val that the CLI prints.
- **Depends on:** T8

### T11 — Decide how the Dataset v2 test split is run (Open Question 8)

- **Status:** done 8832bf2
- **Produces:** the decision, written down in `docs/DECISIONS.md`: the author's answer to Open
  Question 8.
- **Detail:**
  - From Open Question 8, which the spec sends to S3-M1. No answer is proposed here.
  - Facts the decision touches, as S3-M0's tickets define them: the Stage 3 log is
    `results/S3_test_audit_log.csv`; its columns include `test_set` (`dataset_v1_test` for
    S3-M0's run), and its one-run guard is keyed on `test_set` and `adapter_sha256`. S3-M0's
    test path of `--eval_only` requires a check file with `frozen_test_matches` true and writes
    `dataset_v1_test` as a constant, so a run on the Dataset v2 test split needs a code change
    in a later milestone, whatever the answer. S3-M0's `--frozen_test` check also matches
    `pair_sha256` values, while `test_set_v2_frozen.csv` holds only `file_name` and
    `audio_sha256` (T6), so that check cannot verify the Dataset v2 list as it stands.
  - It has to exist before any model is run on the Dataset v2 test split. Nothing in this file
    runs on it.
- **Acceptance:** `docs/DECISIONS.md` has an entry in the form the spec's Process section sets
  (date, title, commit, Changed / Why / Rejected), whose title names Open Question 8 and whose
  Changed states an answer to each part: one run per model or not; the same audit log or not.
- **Out of scope:** running anything on the Dataset v2 test split; code that enforces the answer
  (whichever milestone first runs on that split); the spec edit, if any (see Open questions).
- **Depends on:** —

### T12 — Run: pilot recording before the first batch

- **Status:** done 7c9d1cd
- **Produces:** one pilot session under a pilot audio root outside the repository, and in
  `results/S3-M1_dataset-v2/pilot/`: `pilot_summary.json` and `pilot_checklist.md`, both
  text-free. The author's answer to Open question 11, written into T4 and that question, and
  T4's defaults changed in a separate commit if the answer differs from them.
- **Consumes:** the final prompt list from T2; `plan-sessions` from T3; the recorder from T5.
- **Detail:**
  - Not from a milestone bullet: the author asked for it (2026-12-07), so that recording
    quality and the whole procedure are checked on a few prompts before any session of the
    first batch, and so that Open question 11 is answered from measured takes.
  - One sheet from `plan-sessions --n 1 --quota 3,3,3,3,3` (15 prompts) drawn from the final
    list (author, 2026-12-07), written to a pilot sheets directory with a pilot audio root and
    results directory, all separate from the first batch. The pilot audio is not in Dataset
    v2, and because T3 reads only the first batch's audio root, the pilot prompts stay in the
    pool. The author reads them once before the first batch; the author accepted that.
  - Recorded as T5 describes, on the machines of T5, with T4's current defaults. During it
    the author also: forces one `fail` and one `warn`; uses Re-record and Skip; reloads the
    page mid-session and continues; ends the session.
  - After it, Claude checks every kept take without listening, since the author is Deaf
    (author, 2026-12-09): a waveform plot of each take, and the S1-M7 model's output for each
    take beside its prompt. Both stay outside the repository; the model's output holds text.
  - `pilot_checklist.md` records, for each item of the manual browser checks of T5 (settings
    shown and all false, mono, microphone label, AudioWorklet capture, check results and
    buttons, decisions, resume, ending, text-only feedback, a long take) and for the recordings,
    `ok` or what went wrong, in the author's words or Claude's from the author's report.
  - `pilot_summary.json` keys: `takes`, `kept`, `sample_rate`, `label_ok`, `flags_all_false`,
    and for kept and all takes the minimum, median, 95th percentile and maximum of `gap_ms`
    and of duration per word (`duration_s` / word count), and the first-take `gap_ms` of each
    start or resume. Computed from the pilot's `takes.csv`, `session.json` and the pilot
    sheet's word counts; no text.
  - Pass condition: the author judges the checklist and the recordings. If something fails,
    the fix goes to the ticket that owns it and the pilot is repeated with a new sheet.
- **Acceptance:** both files exist; every checklist item has `ok`; `pilot_summary.json` has
  every key above with `label_ok` and `flags_all_false` true; Open question 11 states the four
  values the author chose; `grep -lE 'transcript|"text"' results/S3-M1_dataset-v2/pilot/*`
  prints nothing.
- **Out of scope:** keeping the pilot audio in Dataset v2; changing the procedure of T5 beyond
  fixing what the pilot finds; the first batch (T7).
- **Depends on:** T2, T3, T5

### T13 — Take quality scan

- **Status:** done af72338
- **Produces:** `scripts/dataset_v2/quality.py` and the subcommand `scan-takes`: from
  `--audio_root`, `--sheets_dir` and `--checkpoint`, scores every kept take of the ended sessions
  under the audio root that are not yet scanned and not yet assigned to a split, and writes, in
  `--results_dir`, `quality_scan.csv` and
  `quality_scan_summary.json` (text-free), and to `--review_out` a review file of the flagged
  takes (holds text). `tests/test_dataset_v2_quality.py`.
- **Consumes:** the `takes.csv`, `session.json` and WAV format from T5; the sheets from T3 and
  T6's sheet reader, which checks their layers; the WAV generator from T4; `load_checkpoint`
  in `scripts/fine_tuning/models.py` and the S1-M7 batch 2 adapter named in the spec's Baseline
  table; `textnorm_v2`.
- **Detail:**
  - Not from a milestone bullet: the author asked for it (2026-12-09). The author is Deaf and
    nobody can check the takes by ear, so every kept take is checked by measurement before
    Dataset v2 is built. Split with T14 and T15, which say so.
  - Signal measures, per kept take, on 20 ms frames of RMS in dBFS, after the first and last
    150 ms are dropped (the Record and Stop presses are audible, T12): `snr_db` = 90th minus
    10th percentile; `start_rel_db` and `end_rel_db` = the mean of the first, and of the last,
    three frames minus the 90th percentile.
  - Model measures: the model is loaded as `--eval_only` loads it (`load_checkpoint`, base
    `small.en`). `own_loss` is the mean token cross-entropy of the take's prompt, normalized
    with `textnorm_v2` and tokenized as `scripts/fine_tuning/data.py` builds training labels,
    teacher-forced on the take's audio at 16 kHz. The same loss is computed for every other
    prompt of the take's sheet in the same length layer; `swap_rank` is the own prompt's rank
    among them (1 = lowest loss), with `best_other_prompt_id` and `best_other_margin` (best
    other loss minus `own_loss`). `loss_z` = (`own_loss` − median) / (1.4826 × MAD) over the
    takes of the same layer in `quality_scan.csv`, the earlier rows and this run's together.
  - Flags, each threshold a CLI argument with the ticket writer's default, set from the T12
    pilot (20 kept takes: `snr_db` 30.8–43.7, `end_rel_db` up to −10.2, `swap_rank` 1 for all
    with a margin of at least 0.87): `low_snr` when `snr_db` < 20; `speech_at_start` when
    `start_rel_db` > −15; `speech_at_end` when `end_rel_db` > −15; `swap` when `swap_rank` > 1;
    `loss_outlier` when `loss_z` > 3. One pilot take (`end_rel_db` −10.2, its last word
    recognized) would be flagged `speech_at_end`; a flag is for review only, and nothing is
    excluded here.
  - Which sessions are scanned: a session already in `quality_scan.csv` is not scanned again,
    and its rows, flags and decisions stay as they are; new sessions are appended. A session
    named in `<results_dir>/split_assignment.json` (T6) is not scanned, so the frozen test
    session is never scored by any model here (the spec's Evaluation Conventions). The first
    batch is scanned before T8 assigns its splits, when no one knows which session is test.
  - `quality_scan.csv`: one row per kept take, sorted by session and sheet order, with
    `session_id`, `prompt_id`, `length_layer`, the measures above, `flags` (`;`-joined, empty
    when none) and `decision` (empty; T15 fills it, for every flagged row and for any other row
    the author decides on). No text and no column named `text`.
  - `quality_scan_summary.json` keys: `takes_scanned`, `flagged`, `per_flag` (every flag, 0
    when none), `thresholds`, `base_model`, `adapter_sha256` (as S3-M0 computes it), `textnorm`.
  - The review file lists each flagged take with its prompt text, the model's greedy output
    (beam 1, temperature 0), the best other prompt's text, its flags and measures, and a
    proposed decision: `exclude` for `swap` or `low_snr`, `keep` otherwise (ticket writer's
    proposal; the author decides in T15). It falls under T1's text location rule.
  - Scoring goes through one function that takes the audio and the prompt texts and returns
    losses, so the tests pass a fake scorer and load no model.
- **Acceptance:** `pytest -q tests/test_dataset_v2_quality.py` exits 0, with one test each for,
  on fixture sessions from T4's generator and a fake scorer: a pass take has no flag; noise
  added to a take raises `low_snr`; a tone at full level in its first 300 ms raises
  `speech_at_start`, and in its last 300 ms `speech_at_end`; a scorer that gives another prompt
  of the layer the lowest loss raises `swap` and names that prompt in `best_other_prompt_id`; a
  loss far above the layer's others raises `loss_outlier`; takes not kept and sessions still
  `open` are not scanned; a second run after a new session appends only its rows and keeps a
  `decision` written into an earlier row; a session named in `split_assignment.json` is not
  scanned; no file in `--results_dir` contains a fixture prompt's text; a
  `--review_out` path git would track exits 1. And `scan-takes` on the T12 pilot audio root
  writes 20 rows, none flagged `swap`.
- **Out of scope:** excluding takes (T14, T15); scanning takes not kept; changing T4's checks or
  the recorder; any model but the S1-M7 adapter; trimming or editing audio.
- **Depends on:** T3, T4, T5, T6

### T14 — Exclusion list in `build`, `plan-sessions` and the recorder

- **Status:** done 6bcabdf
- **Produces:** `scripts/dataset_v2/exclusions.py`, one reader of
  `<results_dir>/excluded_takes.csv` used by three commands: `build` in
  `scripts/dataset_v2/manifest.py`; `plan-sessions` in `scripts/dataset_v2/sessions.py`, which
  gains an optional `--results_dir`; and `record` in `scripts/dataset_v2/recorder/`, which
  already takes `--results_dir`. Tests added to `tests/test_dataset_v2_manifest.py`,
  `tests/test_dataset_v2_sessions.py` and `tests/test_dataset_v2_recorder.py`.
- **Consumes:** T6's `build`, T3's `plan-sessions` and T5's recorder; the flag names of T13.
- **Detail:**
  - Not from a milestone bullet: the author asked for it (2026-12-09). Split with T13 and T15,
    which say so. T3, T5 and T6 stay done; this ticket changes their modules.
  - `excluded_takes.csv`: `session_id`, `prompt_id`, `reason` (one of T13's flag names, imported
    from its module, or `author`), `decided` (date). Text-free. A row that names no kept take
    under the audio root, a repeated pair or an unknown reason exits 1. A missing file means no
    exclusions.
  - `build` leaves a listed take out of the manifest; `dataset_v2_summary.json` gains
    `excluded_rows`. `build` exits 1 when the file is missing but the summary already in
    `--results_dir` has `excluded_rows` above 0, so a wrong or emptied directory cannot put
    excluded takes back unnoticed.
  - The frozen test split never changes (T6). Listing a take that is already a row of the
    existing manifest makes a row disappear, which T6 refuses. Removing a row from the list puts
    its take back on the next `build` when its session is train or val. When its session is
    test, `build` exits 1, because the frozen list was written without it. `build` also exits 1
    when the prompt has since been kept in another session, as no `prompt_id` may be in two
    rows (T6). So a test take can be excluded only before T8 freezes the split.
  - The audio of an excluded take stays where it is (author, 2026-12-09): it can be put back
    if a later model scores it better, and it is a known bad case for testing the scan. It is
    never given another prompt's text.
  - A prompt whose kept take is listed goes back to the pool, as a skipped prompt does (T3), so
    a later batch records it again (author, 2026-12-09). `plan-sessions --results_dir` draws it;
    without `--results_dir` it does not, which only leaves the pool smaller. `record` reads the
    list from its `--results_dir`, so its check that no sheet prompt was kept before (T5) lets
    an excluded prompt through.
- **Acceptance:** `pytest -q tests/test_dataset_v2_manifest.py tests/test_dataset_v2_sessions.py`
  exits 0, with one test each for: a fixture list naming one train take gives a manifest one
  row shorter and `excluded_rows` 1; a list naming a take that is not kept exits 1; adding a row
  for a take already in the manifest exits 1 and leaves the manifest unchanged; removing the
  row of a train take after a build puts it back; removing the row of a test take after a build
  exits 1 and leaves `test_set_v2_frozen.csv` byte-identical; a missing list after a build with
  `excluded_rows` 1 exits 1; `plan-sessions --results_dir` draws the prompt of an excluded take
  and, without it, does not; `record` starts a session on a sheet holding an excluded prompt
  and refuses the same sheet when the list is absent.
- **Out of scope:** scanning or flagging takes (T13); deciding which takes are excluded (T15);
  deleting or moving audio; relabeling a take with another prompt's text; scanning sessions.
- **Depends on:** T3, T5, T6, T13

### T15 — Run: scan the first batch and decide the exclusion list

- **Status:** done 43a08fd
- **Produces:** in `results/S3-M1_dataset-v2/`: `quality_scan.csv` with a `decision` for every
  flagged row, `quality_scan_summary.json`, and `excluded_takes.csv` (header only when nothing is
  excluded); the review file outside the repository.
- **Consumes:** `scan-takes` from T13; the five sessions of T7; the list format of T14; the
  first batch's sheets, for the text check below.
- **Detail:**
  - Not from a milestone bullet: the author asked for it (2026-12-09). Split with T13 and T14,
    which say so.
  - `scan-takes` on the first batch's audio root, in the environment of
    `constraints-s3-m0.txt`. It may also run after each session of T7, so that a problem shows
    before the next session; the record is the run over all five.
  - A per-session run computes `loss_z` against the takes scanned so far, and a later run keeps
    earlier rows as they are, so per-session files differ from one run over all five. For the
    record, the per-session files are moved out of `results/`, one run over the five sessions
    writes new files, and the author's decisions carry over to the same takes; a take flagged
    only by the new run is decided by the author like any other. In the first batch, every
    other column matched; five takes lost `loss_outlier` and two gained it (2026-12-18).
  - Claude writes the review file; the author decides each flagged take, `keep` or `exclude`
    (author, 2026-12-09). Claude enters the decisions in `quality_scan.csv` and the excluded
    takes, with their first flag as `reason` (or `author` for an exclusion with no flag), in
    `excluded_takes.csv`.
  - A take is not excluded only because the model scores it badly: unclear speech is what the
    model must learn, and dropping it would leave the takes the model already recognizes.
  - Pass condition: none. The run decides nothing about model quality.
- **Acceptance:** the three files exist; `quality_scan.csv` has one row per kept take of the
  five sessions (the sum of `kept` in `sessions.csv`), and every row with a flag has a
  `decision`; `excluded_takes.csv` lists exactly the rows whose `decision` is `exclude`; no
  header of the three files has a column named `text`; with every `text` value of the first
  batch's sheets written one per line to a file under `out/`, `grep -F -f <that file>` on the
  three files prints nothing.
- **Out of scope:** building Dataset v2 (T8); re-recording excluded prompts (a later batch);
  changing the scan's thresholds after seeing the flags without a DECISIONS entry.
- **Depends on:** T7, T13, T14

## Open questions for the author

1. **Which of this file's decisions go to `docs/DECISIONS.md`.** By the author's rule of
   2026-12-02, decisions made while the tickets were written go there only when they interpret
   or tighten the spec's wording, in one entry for this file, written after the author reviews
   it. Proposed for that entry:
   - The rule in `specs/S1-M1-dataset-versioning.md` that every later version keeps the v1 test
     clips in its test split does not apply to Dataset v2, which holds only new recordings
     (T6). The S1-M1 file cannot change (the Stage 3 spec's Non-goals), and its "Creating
     Future Versions" points to the out-of-date `DATASET-VERSIONING-STRATEGY.md`.
   - The program tickets wait for S3-M0's environment ticket and T10 for all of S3-M0, against
     the Milestones table, which gives S3-M1 no dependency ("How to use these tickets").
   - No prompt over 25 words, and a passage has 13–25 words (T1), against "up to passages of
     several sentences".
   - The test split is frozen when the first batch is built, and later sessions all go to
     train (T6).
   - A clip's reference is its prompt text; takes with slips are recorded again (T5), which
     reads the Evaluation Conventions' verbatim reference.
   - One quiet room and the MacBook Pro built-in microphone (T5), which limit what the new test
     set measures (author, 2026-12-02: in the entry).
   - The text location rule (T1), which adds a rule rather than tightening wording (author,
     2026-12-02: in the entry).
1. **`CLAUDE.md` says "Future dataset versions get new specs".** Stage 3 puts Dataset v2 in this
   ticket file, not in a dataset spec. The spec wins, but `CLAUDE.md` still reads otherwise.
1. **Open Question 5 is sent to S3-M1 and S3-M7.** The spec does not say what S3-M1 owes it.
   T10 only measures. Is that enough for S3-M1's share?
1. **Depending on an unfinished milestone.** The author keeps T10 in S3-M1, blocked until S3-M0
   is finished (2026-12-02), and has the program tickets wait for S3-M0's environment ticket.
   The template's Depends on allows only tickets in this file or finished milestones, so neither
   wait can be written there; both are in Consumes, Status and "How to use these tickets".
   Should the template gain a way to name a ticket of a milestone still in progress?
1. **Answering an Open Question.** The Evaluation Conventions say "Whether other test sets
   follow the same rules is Open Question 8". Does the answer in T11 also need the spec edit
   that the Process section requires for spec changes, or only a `docs/DECISIONS.md` entry?
1. **Text outside the repository in later milestones.** This milestone keeps all prompt and
   transcript text out of tracked paths. S3-M5 and S3-M7 will write predictions on Dataset v2
   that contain text, and the spec sends measured numbers to `results/`. Their tickets need the
   same rule; the spec does not state it.
1. **Command phrases.** The Risks table answers "voice commands recognized unreliably" with
   "record command phrases repeatedly in Dataset v2", but no milestone records them: S3-M11 is
   research. Here each prompt is kept once. Which milestone records them, with what exception
   to that rule, and into which split?
1. **The form of `prompt_id`.** Decided by the author on 2026-12-02: sequential ids that are
   only ever added, never renumbered, with the final prompt list as their only authority. The
   prefix `p` and the width of five digits are the ticket writer's. Folded into T1, which is
   no longer blocked.
1. **Prompts skipped during recording.** Decided by the author on 2026-12-02, replacing the
   ticket writer's proposal that they are never drawn again: a skipped prompt goes back to the
   pool and may be drawn for a later session. Folded into T3, which is no longer blocked. A
   prompt not reached before its session ended goes back too: first the ticket writer's
   reading, then decided by the author on 2026-12-02.
1. **A decision ticket whose artifact is outside the repository.** The template says a decision
   ticket produces "the decision, written down in `<file>`". The final prompt list (T2) may not
   enter the repository, so T2 points to its summary and sha256 instead. Is that enough?
1. **Defaults of the two new take checks.** Answered by the author on 2026-12-09 from the
   T12 pilot (`results/S3-M1_dataset-v2/pilot/`): `--max_gap_ms 30`, `--min_sec_per_word 0.5`,
   `--max_sec_per_word 2.0` and `--allowance_sec 3.0`. Every pilot take had a `gap_ms` within
   −4.6..6.7 ms, so 30 ms stays clear of timing jitter and catches a loss that 100 ms, the
   ticket writer's first default, let through. Kept takes, other than the one held long on
   purpose to show a warning, ran at 0.72–1.51 s per word, inside the word-count bounds, which
   stay as the ticket writer proposed.
1. **A session cut short.** The author decided on 2026-12-02 that it can be resumed as the same
   session, its kept takes stay, and a take with no decision counts as not recorded (T5). Two
   points were not put to the author:
   - Closing a session that is never resumed (T5's `close-session`, ticket writer's reading):
     it ends as it stands, its kept takes form a session of fewer clips that `build` takes like
     any other (T6), and its prompts not kept go back to the pool. Is that right, or should
     such a session be dropped or completed some other way?
   - How long after an interruption a resume is still the same sitting, which is what the spec
     calls a session. No time limit is written; the author judges each case, and `resumes` in
     `session.json` and `sessions.csv` shows that a session was interrupted.

## Audit findings
