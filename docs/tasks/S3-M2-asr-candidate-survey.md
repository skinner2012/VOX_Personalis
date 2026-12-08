# S3-M2 — ASR candidate survey

## Goal & exit criterion

See `specs/S3-personal-voice-dictation.md`, Milestones, S3-M2.

**Exit criterion:** Done when the shortlist, with reasons, and the list of rejected models
are in `docs/DECISIONS.md`.

- **Real:** a long list of English streaming ASR models, a record per candidate that checks
  [R3] and native streaming against primary sources, S3-M2's answer on [P2], and a
  shortlist with reasons plus the rejected models in `docs/DECISIONS.md`.
- **Absent:** downloading, running, converting or fine-tuning any model, and measuring
  latency (S3-M5); the final answer to Open Question 4 and the polish model (S3-M8).

## How to use these tickets

One ticket, one commit; the Status line is updated in its own small commit. T1 builds the
long list, T2 is the author's ruling on the flagged rows, T3 checks every remaining
candidate, and T4 widens the search once if fewer than two are eligible; these four run in
that order. T5 (ranking attributes) and T6 (the [P2] answer) both need T4 and can run in
parallel. T7 writes the decision and needs T5 and T6. If fewer than two are eligible after
T4, the author decides whether the search goes on, and how, or stops; a further round is a
ticket the author adds to this file, and the milestone ends only when the author says stop
(author, 2026-12-02). The ranking criteria in T7's Detail were approved by the author on
2026-12-02, and T7's Acceptance checks that they were committed before any file under
`<results>/`; a later change is made only by the author, in this file, in its own commit,
and T7's entry records it. This is desk research only. Web pages are searched and read with
the built-in web search and fetch tools; quotes are checked by re-fetching the page's text,
and no model file is downloaded. All files this milestone writes outside
`docs/DECISIONS.md` go under `results/S3-M2_asr-candidate-survey/` (written `<results>/`
below).

## Tickets

### T1 — Long list of candidates

- **Status:** done 9229b30
- **Produces:** `<results>/longlist.csv`, one row per checkpoint, and
  `<results>/search_log.md`, one entry per search made.
- **Detail:**
  - From the bullet "Starting point": this ticket enters
    `nvidia/nemotron-speech-streaming-en-0.6b` as a seed, with `found_via` set to
    `seed:specs/S3-personal-voice-dictation.md`, and leaves Whisper out; T3 checks the seed
    and T7 names Whisper as the control (a three-way split).
  - Seeds come only from repository records, not from memory: the model above; the NeMo
    cache-aware Conformer named in the Lessons of the postmortem in
    `specs/S2-sherpa-zipformer-gemma-pipeline.md`; the two Moonshine streaming checkpoints
    in `specs/S2-moonshine-gemma-pipeline.md`; the two streaming Zipformer checkpoints
    (Candidates A and B) in `specs/S2-sherpa-zipformer-gemma-pipeline.md`. The NeMo seed
    names no checkpoint; its English checkpoints are taken from NeMo's pretrained-model
    list, and each one found gets a row with `found_via` naming the spec file.
  - Search, first round: the Hugging Face Hub (task automatic speech recognition, English;
    terms `streaming`, `cache-aware`, `online`, `real-time`, `chunk`, `low-latency`); the
    published pretrained-model lists of NeMo, sherpa-onnx and icefall; arXiv, for papers on
    streaming English ASR that release weights. A source used only to find a model does not
    have to be primary; the evidence in T3 does.
  - Entry rule: the model transcribes English, its publisher says it streams, and it is a
    released model, not a hosted API. One row per released checkpoint, keyed by
    `model_id`.
  - Limit of the survey: an offline model that streams only through a wrapper someone
    else wrote does not enter, so `passes_r3` covers only models whose publisher says they
    stream, not every public model that could satisfy [R3].
  - OpenAI Whisper checkpoints and fine-tunes of them get no row. A model derived from
    Whisper that its publisher calls natively streaming gets a row with `whisper_flag` set,
    for the author to rule on in T2.
  - A row whose model or path overlaps a Known Dead End gets `dead_end` set to its number
    and `dead_end_difference` saying what differs from the dead end (for example another
    runtime or another training toolkit). The Moonshine and Zipformer seeds are flagged
    this way.
  - `longlist.csv` columns: `model_id`, `publisher`, `found_via` (`seed:<file>` or
    `search:<entry id in search_log.md>`), `streaming_claim_url`, `dead_end`,
    `dead_end_difference`, `whisper_flag`, `author_ruling` (left empty; T2 fills it).
  - Each `search_log.md` entry: an id, the date, the source, the exact query or list read,
    how many results were looked at, and the `model_id`s added.
- **Acceptance:** `longlist.csv` exists with exactly the columns above and no repeated
  `model_id`; it has rows for `nvidia/nemotron-speech-streaming-en-0.6b`,
  `UsefulSensors/moonshine-streaming-small`, `UsefulSensors/moonshine-streaming-medium`,
  `marcoyang/icefall-libri-giga-pruned-transducer-stateless7-streaming-2023-04-04` and
  `Zengwei/icefall-asr-librispeech-streaming-zipformer-2023-05-17`; it has at least one
  other row whose `found_via` is `seed:specs/S2-sherpa-zipformer-gemma-pipeline.md` and
  whose `model_id` starts with `nvidia/`, or else `search_log.md` has an entry recording
  that NeMo's list holds no English cache-aware checkpoint; every `found_via` of the form
  `search:<id>` names an entry in `search_log.md`; the two Moonshine and two Zipformer
  seed rows have `dead_end` set; every row with a non-empty `dead_end` has a non-empty
  `dead_end_difference`.
- **Out of scope:** checking any condition (T3); ruling on flagged rows (T2); adding names
  from memory or from second-hand lists without a search_log entry.
- **Depends on:** —

### T2 — Author ruling on flagged candidates

- **Status:** done 6287695
- **Produces:** the author's ruling, written into `author_ruling` of every row of
  `<results>/longlist.csv` that has `dead_end` or `whisper_flag` set; and, for each reopened
  dead end, an entry in `docs/DECISIONS.md`.
- **Detail:**
  - From no bullet of S3-M2: this ticket applies the spec's Known Dead Ends section to the
    long list and rules on the rows T1 gave `whisper_flag`; it is not part of the split of
    the bullet "Starting point".
  - The author decides; the implementer writes the ruling down and drafts any
    `docs/DECISIONS.md` entry for the author to approve.
  - For a `dead_end` row, one of: `not a reopening` (the path differs enough; the row stays
    a candidate, and T7's entry names it), `reopened: <DECISIONS entry title>` (the row
    stays a candidate; the entry is the one Known Dead Ends requires), or
    `excluded: Known Dead End <n>`.
  - For a `whisper_flag` row: `candidate` or `excluded: control`.
  - A row with both flags gets both rulings, the `dead_end` one first, separated by a semicolon;
    it is excluded if either ruling excludes it.
  - Excluded rows get no T3 check; T7 lists them as rejected with the ruling as reason.
  - Rows that T4 adds later are ruled on in T4, by the same rules.
- **Acceptance:** every row with `dead_end` or `whisper_flag` set has a non-empty
  `author_ruling` of one of the forms above, and every `reopened:` title matches an entry
  heading in `docs/DECISIONS.md`.
- **Out of scope:** editing the Known Dead Ends section of the spec; checking any condition
  (T3); ruling on rows that carry no flag.
- **Depends on:** T1

### T3 — [R3] and native-streaming records

- **Status:** done f5dfef4
- **Produces:** evidence records `<results>/candidates/<record_id>.md` (one record may
  cover several checkpoints that share every source), and `<results>/summary.csv`, one row
  per checkpoint.
- **Detail:**
  - From the bullet "Desk research from primary sources": this ticket checks the
    first-round candidates; T4 checks the candidates its round adds, and T5 records the
    fine-tuning details used for ranking (a three-way split). From the bullet "Starting
    point": this ticket checks `nvidia/nemotron-speech-streaming-en-0.6b` (a three-way
    split with T1 and T7).
  - Candidates: every `longlist.csv` row that is not `excluded` in T2.
  - Five gates check the four conditions of [R3], in the order [R3] lists them: G1 and G2
    the first, G4 the second, G3 the third, G5 the fourth. A sixth verdict, P1, checks
    native streaming; it is not part of [R3] (author, 2026-12-02).
  - Every candidate gets all six verdicts; checking does not stop at the first failure. A
    verdict is `yes`, `no` or `unclear`; `unclear` counts as failing and is reported as
    `not verified`, with the missing evidence named (author, 2026-11-30).
  - G1, publicly available: the weights can be downloaded; a gated download that needs
    accepting terms counts (author, 2026-11-30).
  - G2, license: it allows fine-tuning and the author's private use of the fine-tuned
    weights. Non-commercial terms are acceptable, because the fine-tuned model is neither
    published nor made into a product (author, 2026-11-30). Commercial and redistribution
    terms are recorded, not gated. The record names the license in full.
  - G3, streaming, as the spec's Glossary defines "Streaming", natively or through a
    policy around an offline model.
  - G4, local streaming runtime: a runtime that runs on Apple Silicon and does streaming
    inference of this model, shown by source code or official documentation. MLX, CoreML,
    ONNX Runtime or sherpa-onnx, and PyTorch on MPS or CPU all count. A runtime that runs
    the model only one-shot does not (Known Dead End 2) (author, 2026-11-30).
  - G5, fine-tuning path: training or fine-tuning code published by the model's owner that
    trains the model in the configuration the G4 runtime streams, full or
    parameter-efficient (author, 2026-11-30).
  - P1, native streaming, as the spec's Glossary defines "Native streaming".
  - Primary sources: the model card in the publisher's own repository or organization; the
    publisher's paper; the publisher's official documentation; source code. Source code is
    primary for what it does whoever wrote it, but third-party code counts only for G4,
    marked as third-party, and the record cites the lines that load the model and decode it
    in streaming (author, 2026-11-30). Blogs, forums, leaderboards, non-owner READMEs and
    summaries are not evidence.
  - Each piece of evidence in a record: the verdict it supports, the source type, a URL
    pinned to a version (a Hugging Face revision hash, a GitHub URL at a commit SHA with a
    line range, an arXiv `vN`, or a documentation version), the date read, and a verbatim
    quote of at most three lines. No page snapshots are stored.
  - `summary.csv` columns: `model_id`, `record_id`, `publisher`, `family` (publisher and
    architecture name; checkpoints sharing a record share a family), `g1` … `g5`,
    `passes_r3`, `p1`, `eligible`, `failed`, `date_checked`.
  - `passes_r3` is `yes` when `g1` … `g5` are all `yes`; `eligible` is `yes` when
    `passes_r3` and `p1` are both `yes` (author, 2026-12-02); `failed` lists the column
    names (`g1` … `g5`, `p1`) of every verdict that is not `yes`, separated by `;`, and is
    empty otherwise. `record_id` is lowercase letters, digits and hyphens, and is the
    record's file name without `.md`.
  - No model is downloaded, installed or run.
- **Acceptance:** every `longlist.csv` `model_id` that is not `excluded` has exactly one
  `summary.csv` row, and that row's `candidates/<record_id>.md` exists; every `g1` … `g5`
  and `p1` cell is `yes`, `no` or `unclear`; `passes_r3`, `eligible` and `failed` follow
  the rules above; every `yes` or `no` verdict in a record has at least one evidence entry
  with a pinned URL, a date and a quote; every `unclear` verdict in a record is marked
  `not verified` and names the missing evidence.
- **Out of scope:** running, downloading or converting any model (S3-M5); ranking
  attributes (T5); ranking or choosing (T7); the [P2] answer (T6); verifying the spec's
  description of Google Cloud Speech-to-Text's interim results (see Open questions for the
  author).
- **Depends on:** T2

### T4 — Expanded search round

- **Status:** done 419f2c6
- **Produces:** an `Expanded round` section in `<results>/search_log.md`, and, if the round
  runs, new rows in `longlist.csv`, the author's ruling on any flagged new row (with a
  `docs/DECISIONS.md` entry for each reopening), and new records and `summary.csv` rows.
- **Detail:**
  - From the bullet "Desk research from primary sources": this ticket checks the
    candidates its round adds, for the case where too few models are eligible (author,
    2026-11-30); T3 checks the first round and T5 records the ranking attributes (a
    three-way split). Merged into one ticket: finding, ruling and checking the new
    candidates cannot land separately, because the round is useless without all three.
  - Runs only if `summary.csv` has fewer than two rows with `eligible = yes` after T3.
    Otherwise the section says `not run` and gives the count.
  - Sources for the round, fixed now: GitHub repository search (`streaming ASR`,
    `streaming speech recognition`, `cache-aware`, `simultaneous`); the Hugging Face Hub
    again with the terms `transducer`, `RNN-T`, `CTC`, `incremental`; papers citing the
    papers of T3 candidates that failed exactly one verdict; the pretrained-model lists of
    any other ASR toolkit that appears in the first round's search log.
  - New rows follow T1's entry rule and columns, flagged rows get the author's ruling as in
    T2 (any reopening entry is written in this ticket), and the remaining ones are checked
    as in T3.
  - This ticket is one round. If fewer than two candidates are eligible after it, the
    author decides whether the search goes on, and how, or stops (author, 2026-12-02). A
    further round is a ticket the author adds to this file, and T5 and T6 then also depend
    on it.
- **Acceptance:** `search_log.md` has an `Expanded round` section that either says
  `not run` with the T3 count of `eligible = yes` rows, or lists entries in the format of
  T1; every row added by the round satisfies T1's and T3's acceptance and, if flagged,
  T2's.
- **Out of scope:** a further round, unless the author adds it as its own ticket; relaxing
  any verdict to reach two candidates;
  changing the spec's shortlist size; ranking attributes (T5).
- **Depends on:** T3

### T5 — Ranking attributes

- **Status:** done a947b87
- **Produces:** a `Ranking attributes` section in the record of every checkpoint with
  `eligible = yes`, and columns `a1` … `a5` added to `<results>/summary.csv`.
- **Detail:**
  - From the bullet "Desk research from primary sources", its part "the fine-tuning path
    and its evidence" beyond the G5 gate (a three-way split with T3 and T4).
  - Under T3's evidence rules: A1 parameter-efficient fine-tuning available, in the owner's
    code, for the configuration the G4 runtime streams; A2 a documented way to export a
    fine-tuned checkpoint to a runtime that runs on Apple Silicon without Python and does
    streaming inference of this model, such as NeMo-Speech.cpp, ONNX Runtime or
    sherpa-onnx, CoreML or MLX (author, 2026-12-08; the G4 runtime when it is one of
    these). For A2, as for G4, third-party code counts, marked as third-party, when the
    record cites the lines that convert a fine-tuned checkpoint and the lines that load it
    for streaming (author, 2026-12-08); A3 decoder type, one of `transducer`, `CTC`,
    `hybrid-decodable` (a hybrid whose non-transducer head can decode on its own),
    `hybrid`, `attention`, `other`; A4 parameter count; A5 punctuation and capitalization
    in the output ([P4]).
  - A1, A2 and A5 are `yes`, `no` or `unclear`; A3 and A4 are `unclear` when not
    published. An `unclear` value is marked `not verified` with the missing evidence named.
  - Where one record covers several checkpoints, its `Ranking attributes` section gives
    each attribute per `model_id` wherever the checkpoints differ (A4 at least).
  - Rows with `eligible = no` leave `a1` … `a5` empty.
- **Acceptance:** `summary.csv` has columns `a1` … `a5`; every `eligible = yes` row has all
  five filled and every other row has them empty; `a3` holds one of the values above or
  `unclear`; every `unclear` value is marked `not verified` in the record; every other
  filled value except A4 has, in the record's `Ranking attributes` section, an
  evidence entry with a pinned URL, a date and a quote, and A4 has one with a pinned URL
  and a date.
- **Out of scope:** changing any verdict from T3 or T4; ranking or choosing (T7);
  attributes for rows that are not eligible.
- **Depends on:** T4

### T6 — S3-M2's answer on a single model for [P2]

- **Status:** done 14b1a18
- **Produces:** `<results>/p2_single_model.md`, ending in S3-M2's answer.
- **Detail:**
  - From the bullet "Also answer whether any single model could satisfy [P2]". Open
    Question 4 is sent to S3-M2 and S3-M8; this ticket gives S3-M2's answer on its own
    evidence, and the final answer to Open Question 4 stays with S3-M8.
  - Rows covered: every `summary.csv` row with `passes_r3 = yes`, native or not, with its
    `p1` shown (author, 2026-12-02).
  - For each, under T3's evidence rules: P2-polish, the publisher documents that the model
    does what [R8] asks of polish; P2-command, the publisher documents that it does what
    [R13] asks of a spoken command. Each is `yes`, `no` or `unclear`.
  - The file ends with a line `S3-M2 answer:` followed by exactly one of: `yes` (at least
    one covered row has `yes` on both, named), `no` (at least one row is covered and every
    covered row has `no` on at least one), or `no evidence` (otherwise, including when no
    row has `passes_r3 = yes`). One sentence after it says that S3-M8 gives the
    final answer to Open Question 4.
- **Acceptance:** `p2_single_model.md` has one entry per `passes_r3 = yes` row of
  `summary.csv`, each with its `p1`, both verdicts and, for every `yes` or `no`, a pinned
  URL, a date and a quote; its last section has the `S3-M2 answer:` line with one of the
  three values, consistent with the verdicts by the rule above.
- **Out of scope:** searching for speech-input language models that are not ASR
  candidates; testing any model; choosing a polish model or giving the final answer to
  Open Question 4 (S3-M8).
- **Depends on:** T4

### T7 — Shortlist decision

- **Status:** done 93c90d8
- **Produces:** the shortlist and the list of rejected models, written down in an entry of
  `docs/DECISIONS.md`.
- **Detail:**
  - From the bullet "Starting point": this ticket names Whisper as the control in the
    entry (a three-way split with T1 and T3).
  - Ranking criteria, drafted by the ticket writer at the author's request and approved by
    the author on 2026-12-02. They apply only to rows with `eligible = yes`, in this
    order; a later criterion only breaks ties left by the earlier ones; `unclear` in A1, A2
    or A5 ranks as `no`, in A3 as `transducer`, and in A4 below every published count:
    1. A1 `yes` ranks above `no`. Basis: Known Dead End 1, and the size of the data S3-M5
       trains on.
    1. A3 `CTC`, `hybrid-decodable`, `attention` or `other` ranks above `transducer` or
       `hybrid`. Basis: Known Dead End 1.
    1. A2 `yes` ranks above `no`. Basis: the Risks table, fallback group.
    1. A5 `yes` ranks above `no`. Basis: [P4].
    1. Smaller A4 ranks above larger, as a stand-in for latency, which S3-M5 measures.
  - A tie left after the fifth criterion is broken by the author, and the entry says so.
  - The author may still change the criteria before or during this ticket (author,
    2026-12-02). Only the author changes them, in this file, in a commit that touches only
    this file. The entry then lists each change (date, what changed, why) and names the
    shortlist the criteria as first committed would have given.
  - Constraint after ranking: at most one checkpoint per `family` on the shortlist; a place
    that would go to a second checkpoint of the same family goes to the next-ranked
    candidate of another family, so that S3-M5 compares different models. Exception
    (author, 2026-12-08): the third and fourth places the author adds,
    `nvidia/nemotron-speech-streaming-en-0.6b` and
    `nvidia/stt_en_fastconformer_hybrid_large_streaming_multi`, are exempt from this
    constraint; the first two places still follow it.
  - Not a criterion: published WER on public benchmarks (see the S3-M5 Why).
  - Shortlist size: two (author, 2026-11-30). The author may add a third or fourth; the
    entry gives the reason.
  - If fewer than two rows are eligible after T4 and any round the author added, this
    ticket waits until the author says stop (author, 2026-12-02). The entry then says so,
    lists the eligible rows and the rows with `passes_r3 = yes` and `p1` not `yes`, and
    records the author's decision to stop, with its date.
  - The entry has the fields the spec's Process sets. Changed: the shortlist, by
    `model_id`. Why: for each shortlisted model, the criterion (or the family constraint)
    that placed it above the best candidate left off the shortlist, and its record path.
    Rejected: every other `longlist.csv` `model_id`, with what it failed (`not verified`
    where a verdict was `unclear`; `[P1]` where only `p1` failed), its rank if it was
    eligible, or its ruling if it was excluded (an `excluded: control` row included).
    OpenAI Whisper, which has no row, is named once as the control and is not counted as
    rejected.
  - Also under Why: every row ruled `not a reopening`, with its `dead_end` and
    `dead_end_difference`; and the `S3-M2 answer:` line of `<results>/p2_single_model.md`,
    quoted, with a link to the file.
- **Acceptance:** `docs/DECISIONS.md` has an entry with date, title, commit, Changed, Why
  and Rejected; every `model_id` in `longlist.csv` appears exactly once across the
  Changed and Rejected lists; every shortlisted `model_id` has `eligible = yes` and, under
  Why, a criterion id (A1 … A5 or the family constraint) and its record path; every
  rejected `model_id` has a failed verdict, a rank or a ruling next to it; OpenAI Whisper
  is named as the control and does not appear under Rejected; if `summary.csv` has two or
  more `eligible = yes` rows, applying the criteria and the family constraint above to it
  gives the same first two shortlisted models as the entry (or the entry states the
  author's tie-break), and the shortlist has two entries, or three or four with a stated
  reason; if it has fewer, the entry states the shortfall, lists the rows named above and
  records the author's dated decision to stop; under Why, every `not a reopening` row is
  listed with its difference and the `S3-M2 answer:` line is quoted; `git log` shows that
  the ranking criteria were in this file in a commit older than the first commit that
  touched `results/S3-M2_asr-candidate-survey/`; and if the criteria now in this file
  differ from those first committed, every commit that changed them touched only this
  file, and the entry lists each change with its date, what changed and why, and names the
  shortlist the criteria as first committed would have given.
- **Out of scope:** fine-tuning, converting or measuring any candidate (S3-M5); writing
  S3-M5 tickets; editing the spec (its Risks table or Open Question 4); giving the final
  answer to Open Question 4 (S3-M8); changing the ranking criteria (the author only).
- **Depends on:** T5, T6

## Open questions for the author

1. **Google Cloud Speech-to-Text interim behavior is unverified.** [R5], the Concept and
   the Glossary describe how Google's interim results behave, but that description has
   never been checked against Google's official documentation. It is not an S3-M2 work
   item and no ticket here covers it; the author decides how to handle it.
1. **The interpretations of the spec in T3 and T7 go into `docs/DECISIONS.md`.** The
   author decided on 2026-12-02 that one entry records them for this file: native
   streaming ([P1]) required for the shortlist, G1 counting a gated download, G2's license
   floor, G4's streaming in the Apple Silicon runtime with third-party code accepted as
   evidence, G5's evidence bar, `unclear` counting as failing, and when S3-M2 is done with
   fewer than two eligible models (open question 4 below). The entry text was
   drafted for the cross-file review; no ticket here writes it. It is written in
   `docs/DECISIONS.md` after the author reviews the ticket files and before any ticket
   starts.
1. **T2's rulings are written into a results file.** The template places a decision
   either in `docs/DECISIONS.md` or in the ticket file. T2 writes the author's rulings on
   flagged rows into `author_ruling` of `<results>/longlist.csv`; only a reopening also
   gets a `docs/DECISIONS.md` entry, and T7's entry lists the `not a reopening` rows.
   Should the rulings be written elsewhere?
1. **The milestone with fewer than two eligible models.** The Question asks for "two to
   four", the Risks table gives Whisper as the fallback, and the Done-when line requires
   "the shortlist". The spec does not say whether S3-M2 is done when, after T4, fewer than
   two are eligible. Answered by the author on 2026-12-02: the milestone ends only when the
   author says stop. It neither closes because T7 has recorded the shortfall nor stays open
   until two are eligible; after T4 the author decides whether the search goes on, and
   how, or stops. "How to use these tickets", T4 and T7 follow this.
1. **The ranking criteria are not their own ticket.** The template puts decisions the
   author must make into their own tickets. At the author's request the ticket writer
   drafted the criteria in T7's Detail instead. The author approved them on 2026-12-02 and
   may still change them before or during T7. T7's Acceptance checks by commit order that
   the criteria as first committed came before any result, and that any later change was
   made in its own commit and recorded in the entry with the shortlist the first criteria
   would have given.
1. **The template has no status for a ticket that turns out not to be needed.** T4 runs
   only if fewer than two candidates are eligible. It is accepted by a `not run` line in
   `search_log.md` and then marked `done <hash>` like any other ticket.

## Audit findings
