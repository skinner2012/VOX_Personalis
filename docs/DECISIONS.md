# Decisions

Decisions for Stage 3, and every change to `specs/S3-personal-voice-dictation.md`, in the
form its Process section sets. Newest at the bottom.

## 2026-11-29 — Stage 3 spec declared v1 (commit ebfb767)

- Changed: `specs/S3-personal-voice-dictation.md` is v1, with `docs/tasks/TEMPLATE.md`.
  `ebfb767` is the repository state its Baseline describes. The drafts up to v0.6 were not
  committed; their change notes were removed from the spec, and the decisions later work
  depends on are kept here:
  - Whisper models are decoded greedily (beam 1, temperature 0) in Stage 3. S3-M0 also
    decodes val with beam 5.
  - Every run on the Dataset v1 frozen test goes into one log,
    `results/S3_test_audit_log.csv`, with at least the columns of the S1-M3 log.
  - Model-signal segmenting is its own milestone, S3-M13, split from S3-M4.
  - [R5] requires the behavior of Google Cloud Speech-to-Text's interim results, not only
    its feel. Open Question 1 and S3-M3 ask how shown text changes.
  - [R10] is checked in S3-M10, not in S3-M9.
  - S3-M5 trains on the current model's data and, once Dataset v2 exists, also compares on
    its val split. Dataset v2 is split into train, val and test by recording session.
  - Motivation and Concept put recognition first (accuracy, streaming), with text entry as
    its form.
  - The ticket template is adapted from the author's Dont-Say-Oyster project: no backlog
    file, and the spec is named `S<x>-<name>.md`.
  - The spec carries no version line. From v1 on, its changes are recorded here.
- Why:
  - Greedy decoding is what produced 34.05%. `configs/DECODE_V1.json` (beam 5) did not, so
    using it as the default would break the comparison with 34.05%.
  - The S1-M3 config hash stayed the same across two test runs with different decoding, so
    the log may carry more columns than the S1-M3 log.
  - Which signals a model gives depends on the model S3-M5 chooses. The VAD part does not
    have to wait for that.
  - The author wants to copy what Google's streaming does: text shown at once, possibly
    revised, final when the sentence ends.
  - S3-M9 works on the simplest text output. Replacing text on screen first happens in the
    app, and S3-M10 already depends on what S3-M3 finds about it.
  - Choosing the model should not wait for recording, but Dataset v1 is mostly short clips
    from 2019 (median 4 words), and [R6] is about long sentences. A val split lets long
    sentences be used for choosing without touching the test split.
  - As first written, Motivation and Concept did not tell Stage 3 apart from Stages 1
    and 2.
  - This repository has no `SPEC.md` and no backlog file.
  - Three audits, before v0.4, v0.5 and v0.6, checked the Baseline against the records.
- Rejected:
  - `configs/DECODE_V1.json` as the Stage 3 default.
  - Renumbering the milestones so that ids follow the order of work. Ids give identity;
    the Depends-on column decides what can start.
  - Merging S3-M7 into S3-M5, which would run the heavy training for every candidate, and
    making S3-M5 depend on S3-M1.
  - Moving [R7] under Text entry. It has its own heading, because half of it is automatic
    segmenting.
  - One word for word by word, streaming and interim. They name three different things,
    and the Glossary defines each.
  - Copying the ticket template unchanged.

## 2026-12-02 — S3-M0 tickets: how four lines of the spec are read (commit 5eb1c4e)

- Changed: no text of the spec. `docs/tasks/S3-M0-honest-baseline.md` reads four of its
  lines more narrowly than they are written:
  - "One run per model" (Evaluation Conventions): on the Dataset v1 frozen test, a model is
    the test set plus the sha256 of `adapter_model.safetensors`. Decoding settings are
    recorded in the log but are not part of that key, so the same adapter with another beam
    size is a second run.
  - "How a second run is prevented" (S3-M0): the command refuses before the model is
    loaded. No flag, argument or environment variable turns the refusal off.
  - "Every run on it is appended" (Evaluation Conventions): a run is one that finished
    decoding. Its row is written before its results. A run that dies earlier leaves no
    row, and the author is told before it is started again.
  - "Continue for three epochs with the same settings" (S3-M0): the no-corrections run
    reports the epoch with the lowest val WER of the three, as the S1-M7 code selects it,
    not the third epoch.
- Why:
  - The S1-M3 base.en model was run on the test twice with different decoding. A key that
    includes decoding would allow that again.
  - The Stage 1 check prints a warning and continues. A refusal that can be switched off
    protects no better.
  - A row written before decoding would use up the model's only run if the process died,
    and results written before the row could leave a test number with no log entry.
  - 34.05% is itself the best of three epochs. The no-corrections run is compared with it,
    so both sides are selected the same way.
- Rejected:
  - Decoding settings in the key.
  - An override flag with a required justification.
  - A row marked as started before decoding.
  - Reporting the third epoch whatever its val WER.

## 2026-12-02 — S3-M1 tickets: Dataset v2 scope and limits (commit f8a7148)

- Changed:
  - Dataset v2 holds only the recordings made in Stage 3. The rule in
    `specs/S1-M1-dataset-versioning.md`, "later versions keep the Dataset v1 test clips in
    their test split", does not apply to it. Dataset v1 and the 108 correction clips stay
    outside it.
  - S3-M1's program tickets wait for S3-M0's environment ticket (pytest and `tests/`), and
    its T10 for all of S3-M0, although the Milestones table gives S3-M1 no dependency.
    S3-M0 and S3-M1 run side by side.
  - "Up to passages of several sentences" becomes: no prompt over 25 words, and a passage
    has two or more sentences and 13–25 words.
  - The test split is frozen when the first batch is built. Every later session goes to
    train, so the new test set never grows.
  - The reference transcript of a clip is its prompt text. A take with a slip, restart or
    filler is recorded again, not transcribed.
  - All sessions are recorded in one quiet room with the MacBook Pro built-in microphone.
  - No prompt or transcript text of Dataset v2 goes into a path git would track. Files that
    hold such text stay outside the working tree or under the ignored `out/`; `results/`
    gets numbers and hashes of audio only.
- Why:
  - The spec calls the Dataset v2 test split "the new test set" and has S3-M7 report both
    test sets. The S1-M1 file cannot change (Non-goals of the Stage 3 spec).
  - Recording takes long and can start at once, but its code should use the test setup
    S3-M0 creates.
  - At the author's rate of about one word per second, takes over 25 words would pass
    Whisper's 30-second window.
  - A test set that changes cannot anchor the learning curve in S3-M7.
  - Re-recording keeps the verbatim reference of the Evaluation Conventions exact without
    hand-marking disfluencies.
  - The microphone is the one used for daily dictation. The quiet room limits what the new
    test set measures to quiet-room use.
  - The prompts are the author's own writing. A transcript hash beside an audio hash would
    let a guessed short transcript be confirmed, so those hashes stay out as well. S3-M5
    and S3-M7 will write predictions on Dataset v2 and follow the same rule.
- Rejected:
  - Dataset v2 as Dataset v1 plus new recordings, with the v1 test inside the v2 test.
  - Acceptance by commands and fixtures without pytest (the author's first choice on
    2026-11-30, replaced on 2026-12-02).
  - Passages with no word cap.
  - A test split that grows with every batch.
  - Transcribing slips as spoken.
  - An external microphone on the Mac mini.
  - Committing prompt lists and per-clip predictions for Dataset v2, as is done for
    Dataset v1.

## 2026-12-02 — S3-M2 tickets: how [R3] and [P1] are checked (commit e05977c)

- Changed: `docs/tasks/S3-M2-asr-candidate-survey.md` reads the spec as follows when it
  checks ASR candidates:
  - A candidate is shortlisted only if it satisfies [R3] and also streams natively ([P1]).
    The record gives the two verdicts separately. A model that satisfies [R3] without
    native streaming is listed as rejected for [P1].
  - "Publicly available" ([R3]): the weights can be downloaded, and a gated download
    counts. The license must allow fine-tuning and the author's private use of the
    fine-tuned weights. Non-commercial terms are accepted. Commercial and redistribution
    terms are recorded but not required.
  - "Runs locally on the MacBook Pro": a runtime on Apple Silicon does streaming inference
    of the model, shown by source code or official documentation. Third-party code counts
    if it is marked as third-party.
  - "Can be fine-tuned": training code published by the model's owner trains the model in
    the configuration the local runtime streams, fully or parameter-efficiently.
  - A condition that the primary sources leave unclear counts as not satisfied ("not
    verified").
  - "Done when the shortlist ... [is] in `docs/DECISIONS.md`": with fewer than two eligible
    models after the expanded search round, S3-M2 is done only when the author stops the
    search. The entry then records the shortfall and that decision.
- Why:
  - The S3-M2 Question asks which models satisfy [R3], and [P1] is a preference. Keeping
    the two verdicts apart answers the Question and keeps the Risks-table fallback
    visible. Requiring [P1] for the shortlist applies to every candidate the reason
    Whisper is the control.
  - The fine-tuned model is neither published nor made into a product, so only the
    author's private use matters.
  - Known Dead End 2: a model that runs locally only one-shot gives no streaming.
  - Known Dead End 1: icefall's parameter-efficient recipes cannot stream. A training path
    for a configuration that does not stream does not give a model that meets [R3].
  - [R3] requires each condition to be checked against primary sources. A condition that
    cannot be checked has not been shown to hold.
  - The Question asks for two to four models and the Risks table gives Whisper as the
    fallback, but the spec does not say when a search that finds fewer than two ends.
- Rejected:
  - Using [P1] only to rank candidates. That would shortlist models that stream only
    through a policy around an offline model.
  - Accepting only OSI-permissive licenses, or only licenses that allow commercial use.
  - A runtime that runs on macOS without streaming inference.
  - Accepting only hardware-accelerated runtimes (MLX, CoreML, Metal).
  - Requiring a parameter-efficient path in the streaming configuration.
  - Accepting fine-tuning code from anyone other than the owner.
  - Leaving each `unclear` condition to a case-by-case ruling by the author.
  - Closing S3-M2 as soon as the shortfall is recorded, and holding it open until two
    eligible models exist.

## 2026-12-04 — S3-M0: the Stage 3 test policy replaces S1-M3's (commit 7c65ba1)

- Changed: no text of either spec. From S3-M0 T7 on, `scripts/fine_tuning` follows the
  frozen-test rule of `specs/S3-personal-voice-dictation.md` (one run per model, recorded in
  `results/S3_test_audit_log.csv`, a second run refused), not the Test Set Usage Policy of
  `specs/S1-M3-personalization-fine-tuning.md` (every run logged to `test_audit_log.csv`, a
  second run flagged and disclosed). The S1-M3 spec stays as the record of Stage 1.
- Why:
  - A test number is fair only if nothing was chosen by looking at it. A second run that is
    flagged still lets its result steer a choice; a refused one cannot.
  - Stage 1 specs are not edited after their stage; this entry is where the change is
    recorded, and `CLAUDE.md` points agents to it.
- Rejected:
  - Editing the S1-M3 spec to the new policy.
  - Keeping the S1-M3 flag-and-disclose behavior next to the refusal.
- Not covered: `scripts.baseline_eval` still decodes the frozen test without the log
  (S3-M0 Open question 12); until a milestone fixes it, the refusal holds only in
  `scripts/fine_tuning`.

## 2026-12-04 — S3-M0 result: where later effort goes (commit d66d345)

- Changed: no text of the spec. The S3-M0 Why says the no-corrections run "decides whether
  later effort goes into collecting corrections or into training itself". By T1's rule the
  run cannot tell (`results/S3-M0_honest-baseline/README.md`), so the author decides from
  what its numbers do show:
  - Later effort goes first into choosing and training the model (S3-M5: the candidates and
    the Whisper control, each trained to convergence) and into more data (S3-M1, Dataset
    v2).
  - Collecting corrections is not a priority. Whether corrections help is asked again only
    after S3-M5 has chosen the model, on that model, in a new experiment with its pass
    condition written before the run, more correction clips than 108, and a val split
    larger than Dataset v1's 361 clips.
  - S3-M5 still trains on the Dataset v1 train split and the 108 correction clips, as the
    spec says.
  - What S3-M0 measured holds for Whisper small.en with its LoRA adapter on Dataset v1
    only. It is not carried over to another model S3-M5 may choose.
- Why:
  - The 95% interval of D, -0.92 to +2.61 points, bounds what the 108 correction clips added
    to S1-M7 at about 2.6 points on val, and allows a small loss. Three more epochs on the
    original 2,897 clips alone took val from 47.95% to 34.88%, about 13 points.
  - The dose was small: 108 clips, 17 minutes, 3.6% of the training clips. The run tested
    this batch, not collecting corrections as a strategy.
  - The interval is about 3.5 points wide, so the 361 val clips of Dataset v1 cannot tell
    apart models less than about 2 points apart. S3-M5 compares candidates on that split,
    and the Dataset v2 val split matters more for it.
  - The no-corrections run's val WER was still falling at its last epoch (42.47%, 36.77%,
    34.88%), so three epochs did not reach convergence, which S3-M5 already requires of the
    control.
  - The interval sees the sampling error of val only; each side was trained once.
  - S3-M2 shortlists other models and S3-M5 chooses by measurement, so the model may not be
    Whisper. A corrections experiment run now would measure a model that may be replaced.
- Rejected:
  - Re-running the bootstrap with other seeds, more resamples or per-bucket intervals until
    one excludes zero.
  - Retraining either side now. T1's rule runs nothing more when the interval contains
    zero.
  - Reading the result as "corrections do not help".
  - Reading the result as a reason to keep tuning Whisper small.en.
  - Dropping the 108 correction clips from S3-M5's training data.

## 2026-12-04 — S3-M2 tickets: four further readings of the spec (commit e05977c)

- Changed: no text of the spec. `docs/tasks/S3-M2-asr-candidate-survey.md` also reads the
  spec as follows; the entry of 2026-12-02 on S3-M2 does not record these:
  - The long list takes only models whose publisher says they stream. An offline model
    that streams only through a wrapper someone else wrote gets no row. The survey's answer
    to "which public models satisfy [R3]" therefore covers only models their publishers call
    streaming, not every public model that could satisfy [R3].
  - Primary sources are the publisher's own model card, the publisher's own paper and
    official documentation, and source code. Blogs, forums, leaderboards, READMEs by anyone
    but the owner, and summaries are not evidence. A source used only to find a model need
    not be primary.
  - The 2026-12-02 entry accepts third-party code marked as third-party; it counts only for
    the local streaming runtime, and the record cites the lines that load the model and
    decode it in streaming.
  - OpenAI Whisper checkpoints and fine-tunes of them get no row. A model derived from
    Whisper that its publisher calls natively streaming is not ruled out as a candidate by
    default; the author rules on it.
- Why:
  - A model that streams only through a wrapper around an offline model fails [P1] and
    cannot be shortlisted, so leaving it out changes only which [R3] models are listed.
  - The S3-M2 milestone asks for desk research from primary sources. A secondary source
    repeats a claim without the evidence for it.
  - Code shows what it does whoever wrote it, so a third-party runtime can show that the
    model streams on Apple Silicon, and the cited lines are what show it. Fine-tuning code
    must come from the owner (entry of 2026-12-02). Native streaming is a property of the
    published model, and a third-party runtime may itself be a policy wrapped around it.
  - The spec makes Whisper the control because of [P1]. A Whisper-derived model that
    streams natively does not carry that reason, so the call is the author's.
- Rejected:
  - Entering every offline model that a third party has wrapped for streaming.
  - Accepting a secondary source as evidence when no primary source exists.
  - Accepting third-party code as evidence for the fine-tuning path or native streaming.
  - Excluding every Whisper-derived model as the control.

## 2026-12-07 — S3-M2 T3: readings of P1, G5 and family (commit f5dfef4)

- Changed: no text of the spec. The T3 records in `results/S3-M2_asr-candidate-survey/candidates/`
  read these phrases of the spec and the tickets as follows (author, 2026-12-07):
  - "Without decoding the same audio again" (Glossary, Native streaming; [P1]): a model streams
    natively when each piece of its output is produced once. An encoder that recomputes a fixed-size
    overlap or left context for each chunk, at a constant cost, still streams natively. A model that
    produces again output it has already emitted, by decoding a growing buffer again, does not.
  - The same phrase, for a decoder that rolls back one step per block: such a rollback still streams
    natively only if the redone step runs at a constant cost and shown text cannot change beyond the
    newest token. ESPnet's online beam search redoes its step over the whole encoder buffer, and
    with beam 20 its shown interim hypothesis can change older tokens, so
    `espnet/tedlium2_streaming_transformer` is `unclear` on [P1]. The author first ruled `yes` on a
    constant-cost premise, then `unclear` the same day after an audit showed the premise did not
    hold.
  - "Can be fine-tuned" ([R3]; G5 in the tickets): an owner's recipe that trains the model from scratch
    in the configuration the local runtime streams counts, even when no owner document starts from the
    published checkpoint. One owner fine-tuning entry point that accepts any checkpoint of the
    model's size range (Moonshine's LoRA script reads the size from the config) counts for each
    size, without a documented run per size.
  - "Family" (T7: at most one checkpoint per family): a family is one publisher's streaming mechanism.
    All NVIDIA cache-aware FastConformer checkpoints (RNNT, hybrid, end-of-utterance, multitalker) are
    one family; NVIDIA's unified (buffered) FastConformer checkpoints are another. Other publishers'
    families are unchanged.
- Why:
  - [P1] excludes a streaming policy wrapped around an offline model. Such a policy's cost grows with
    the utterance, and text it has shown can change. A fixed overlap has neither property.
  - Read the other way, ESPnet's contextual-block encoder, which feeds 24 of every 40 frames again,
    would fail [P1] although its output is emitted once.
  - The two properties above, a cost that does not grow with the utterance and shown text that does
    not change, are what separate native streaming from a policy around an offline model. ESPnet's
    sources show neither for its decoder.
  - The recipe gives what G5 is for: training in the configuration the runtime streams. Whether a run
    started from the published weights works is measured in S3-M5.
  - Families by streaming mechanism keep one mechanism from filling the shortlist, while a publisher
    with two mechanisms can still place one checkpoint of each.
- Rejected:
  - Counting any reprocessing of audio, an encoder overlap included, as decoding the same audio again.
  - Leaving [P1] `unclear` for models whose encoder recomputes left context.
  - ESPnet [P1] `yes` on a one-token rollback, and ESPnet [P1] `yes` limited to greedy decoding
    (beam 1), where only the newest token can change.
  - Requiring an owner document that fine-tunes the published checkpoint itself.
  - Requiring a documented fine-tuning run for each Moonshine size.
  - One family per publisher; one family per checkpoint lineage (decoder type or size).

## 2026-12-08 — S3-M2 T5, T6 readings (commits a947b87, 14b1a18)

- Changed: no text of the spec. The T5 ranking attributes in the records under
  `results/S3-M2_asr-candidate-survey/candidates/` and T6's
  `results/S3-M2_asr-candidate-survey/p2_single_model.md` read the tickets as follows:
  - A1, "parameter-efficient fine-tuning available, in the owner's code, for the configuration the
    G4 runtime streams": the configuration is the streaming encoder configuration the runtime
    streams, not the runtime itself. Whether a runtime can run the adapted model belongs to A2 and
    its note. For the two Nemotron checkpoints, A1 and A2 are both `yes` but do not hold for the
    same checkpoint: NeMo documents no way to merge its adapters into the base weights, and
    NeMo-Speech.cpp has no adapter code, so only a full fine-tune reaches that runtime.
  - A3: a checkpoint that keeps an auxiliary CTC head its streaming decoder never uses is `hybrid`
    (SpeechBrain's two streaming Conformer-Transducers), not `transducer`. Both rank the same in T7.
  - T6, `no` (author, 2026-12-08): the model's documented input and output count as evidence of
    the negative. Command is `no` when the publisher documents audio-only input and a transcript
    as output; polish is `no` when the publisher documents the output as a transcription of the
    speech; a card that says only "speech recognition" leaves polish `unclear`. A text input of
    any kind (a prompt or context) makes command `unclear`, not `no`.
- Why:
  - A1 measures whether a small-data fine-tune exists for the configuration that streams (Known
    Dead End 1); deployment is what A2 measures. Reading A1 through the runtime would count the
    same gap twice.
  - The ticket defines `hybrid-decodable` by a second head that decodes alone, so a second head
    that does not is `hybrid`.
  - A model that takes only audio cannot receive the text already shown, so it cannot do what
    [R13] asks; a card that calls its output a transcription documents that it does not rewrite.
    Requiring the publisher to state "does not polish" would leave every pure ASR model `unclear`.
- Rejected:
  - A1 `unclear` for the Nemotron pair because their Mac runtime has no adapter code.
  - SpeechBrain A3 `transducer` because the CTC loss is called auxiliary.
  - T6 `no` only on an explicit statement that the model cannot polish or take commands (author's
    choice of 2026-12-08).
