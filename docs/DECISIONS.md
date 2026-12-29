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

## 2026-12-07 — Open Question 8: test runs on both test sets (commit dcbbbdd)

- Changed: `specs/S3-personal-voice-dictation.md`, Evaluation Conventions and Open Question
  8, which S3-M1 T11 answers:
  - The Dataset v2 test split, like the Dataset v1 frozen test, allows one run per model. A
    second run of the same model is refused, with no override.
  - A model is the sha256 of its trained weights: the LoRA adapter, or the full checkpoint
    when the whole model is trained. Training again with other settings gives another model.
  - On either test set, a model runs only when it was chosen on val and named, with its pass
    condition, in its milestone's tickets before the run.
  - Every run on the Dataset v2 test split is appended to `results/S3_test_audit_log.csv`,
    the log the Dataset v1 runs use, with its own `test_set` value.
- Why:
  - A result that is only flagged can still steer a choice (the entry of 2026-12-04 on the
    Stage 3 test policy).
  - With the weights hash as the only key, many variants could each run once and the best
    be picked by its test number: the test split would do the choosing that val should do.
    Choosing on val and naming the model in advance closes that.
  - S3-M7's learning curve stays possible: each of its points is a model named in advance.
  - The spec calls the log "the one log shared by milestones", and its one-run check is
    already keyed on `test_set` and `adapter_sha256`.
- Rejected:
  - Flag-and-disclose (S1-M3) for the Dataset v2 test split.
  - The weights hash as the only condition.
  - One run per base model, which would stop S3-M7's learning curve.
  - A separate log for Dataset v2.
- Not covered: the code that enforces this on the Dataset v2 test split is left to the
  milestone that first runs on it. `--eval_only` writes `dataset_v1_test` as a constant, and
  its `--frozen_test` check matches `pair_sha256`, which `test_set_v2_frozen.csv` does not
  hold (S3-M1 T6).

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

## 2026-12-08 — S3-M2 T7: shortlist decision (commit 72a7b15)

- Changed: the S3-M5 shortlist, in this order:
  - Place 1: `nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms_pc`
  - Place 2: `speechbrain/asr-streaming-conformer-gigaspeech`
  - Place 3: `nvidia/nemotron-speech-streaming-en-0.6b`
  - Place 4: `nvidia/stt_en_fastconformer_hybrid_large_streaming_multi`
  - Control: OpenAI Whisper, as the spec's Starting point says; it has no `longlist.csv` row and is
    not a rejected model.
- Why:
  - The ranking criteria changed twice after they were first committed (e05977c):
    - 2026-12-08, b28e830, by the author: A2 now asks for a documented export of a fine-tuned
      checkpoint to a runtime that runs on Apple Silicon without Python and streams the model
      (NeMo-Speech.cpp, ONNX Runtime or sherpa-onnx, CoreML, MLX), third-party code counting as for
      G4; it first asked for an export to the runtime the G4 verdict cites. Why: under the first
      wording a model whose Mac runtime is its own Python training toolkit needs no export and
      scores `yes`, while the Nemotron pair, which has a native Mac engine, had to pass a
      conversion; A2 rests on the conversion risk in the spec's Risks table.
    - 2026-12-08, 72a7b15, by the author: the third and fourth places the author adds are exempt
      from the one-checkpoint-per-family constraint. Why: the only eligible model with a verified
      non-Python Mac runtime, and the larger CTC-decodable hedge, are both in the family of the
      first place.
    - With the criteria as first committed, the shortlist would have been the same first two places
      (the second after the same tie-break) and no third or fourth place: under the first A2 every
      eligible row has A2 `yes`, so A2 orders nothing, and the ranking is otherwise unchanged.
  - `nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms_pc` (rank 1 of 9): A1 `yes` and A3
    `hybrid-decodable` place it with the two other hybrids; A5 `yes` (punctuation and
    capitalization, [P4]) places it above `nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms`
    (rank 2), the best candidate left off. Record:
    `results/S3-M2_asr-candidate-survey/candidates/nvidia-stt-en-fastconformer-hybrid-medium-streaming-80ms-pc.md`.
  - `speechbrain/asr-streaming-conformer-gigaspeech` (rank 8, tied): placed by the family
    constraint, since every row ranked above it is in the first place's family. It ties with
    `speechbrain/asr-streaming-conformer-librispeech` after the fifth criterion; the author broke
    the tie for GigaSpeech (author, 2026-12-08). Fine-tuning from the released weights is not
    documented by the owner for this streaming model. Record:
    `results/S3-M2_asr-candidate-survey/candidates/speechbrain-asr-streaming-conformer-gigaspeech.md`.
  - `nvidia/nemotron-speech-streaming-en-0.6b` (rank 4, tied), third place added by the author: A2
    `yes`, the only eligible checkpoint pair with a verified non-Python Mac runtime (NVIDIA
    NeMo-Speech.cpp, Metal, `--live` mode); the author added it for that runtime, with the resident
    app of [R12] in mind. It ties with `nvidia/nemotron-3.5-asr-streaming-0.6b`; the author chose
    the English-only checkpoint, the spec's starting point, over the multilingual one. Finding for
    S3-M5: NeMo's adapters (A1) cannot reach NeMo-Speech.cpp, since NeMo documents no way to merge
    them and the runtime has no adapter code, so only a full fine-tune of this checkpoint can run in
    that runtime. Record:
    `results/S3-M2_asr-candidate-survey/candidates/nvidia-nemotron-speech-streaming-en.md`.
  - `nvidia/stt_en_fastconformer_hybrid_large_streaming_multi` (rank 3), fourth place added by the
    author: A3 `hybrid-decodable` at 114M, between the 32M first place and the 600M third place, in
    case the first is too small and the third, a transducer, collapses on small data (Known Dead End
    1). It ranks below `nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms` (rank 2) on A4
    only, and that checkpoint is the non-`_pc` variant of the first place. Its A5 is `unclear`.
    Record:
    `results/S3-M2_asr-candidate-survey/candidates/nvidia-stt-en-fastconformer-hybrid-large-streaming-multi.md`.
  - Rows ruled `not a reopening` in T2:
    - `UsefulSensors/moonshine-streaming-small`: Known Dead End 2; difference: Publisher also ships
      a non-Transformers runtime: the medium card says 'Moonshine Streaming is supported by the
      Moonshine Voice framework (https://github.com/moonshine-ai/moonshine) for edge devices and in
      Hugging Face Transformers', and that repo README says 'Optimized for live streaming, with low
      latency by doing work while the user is still talking.' Both cards also say the Transformers
      path 'does not yet implement fully efficient streaming'. The small card read does not name the
      Moonshine Voice framework; whether the framework supports the small checkpoint is not shown by
      sources read.
    - `UsefulSensors/moonshine-streaming-medium`: Known Dead End 2; difference: Publisher also ships
      a non-Transformers runtime: the medium card says 'Moonshine Streaming is supported by the
      Moonshine Voice framework (https://github.com/moonshine-ai/moonshine) for edge devices and in
      Hugging Face Transformers', and that repo README says 'Optimized for live streaming, with low
      latency by doing work while the user is still talking.' Both cards also say the Transformers
      path 'does not yet implement fully efficient streaming'. Whether the Moonshine Voice framework
      streams this checkpoint end to end was not verified from its docs.
    - `moonshine-ai/moonshine-streaming-tiny`: Known Dead End 2; difference: none found: the card
      read documents only the Hugging Face Transformers path and says it does not yet implement
      fully efficient streaming; no other runtime is documented on the card
    - `lmcu000/zipformer-streaming-zh-en-vi-v4`: Known Dead End 1; difference: none found: card
      names its own train_v4.py code on top of v1 code, does not name icefall
    - `Banafo/Kroko-ASR/Kroko-EN-Community-64-L-Streaming-001`: Known Dead End 1; difference:
      another publisher and runtime (Kroko ONNX/WASM, WebSockets for streaming); the card names no
      training toolkit, only 'our training guides'; not checked further in T1
    - `Banafo/Kroko-ASR/Kroko-EN-Community-128-L-Streaming-001`: Known Dead End 1; difference:
      another publisher and runtime (Kroko ONNX/WASM, WebSockets for streaming); the card names no
      training toolkit, only 'our training guides'; not checked further in T1
  - S3-M2's answer on [P2], quoted from `results/S3-M2_asr-candidate-survey/p2_single_model.md`
    ([file](../results/S3-M2_asr-candidate-survey/p2_single_model.md)): "S3-M2 answer: no".
  - Backups (author, 2026-12-08): if the four places all fail in S3-M5, the author may try one or
    two rejected models. The eligible ones are listed under Rejected by rank; the SAPC2 rows are
    noted there too.
- Rejected:
  - `nvidia/stt_en_fastconformer_hybrid_medium_streaming_80ms`: eligible, rank 2 of 9 (the non-`_pc`
    variant of the first place).
  - `nvidia/nemotron-3.5-asr-streaming-0.6b`: eligible, rank 4 of 9 (tied with the third place;
    multilingual).
  - `nvidia/parakeet_realtime_eou_120m-v1`: eligible, rank 6 of 9 (stops emitting after the first
    end-of-utterance token by default).
  - `nvidia/multitalker-parakeet-streaming-0.6b-v1`: eligible, rank 7 of 9 (fine-tuning needs a
    lhotse data config).
  - `speechbrain/asr-streaming-conformer-librispeech`: eligible, rank 8 of 9 (tied with the second
    place; tie broken by the author).
  - `UsefulSensors/moonshine-streaming-small`: failed [P1].
  - `UsefulSensors/moonshine-streaming-medium`: failed [P1].
  - `marcoyang/icefall-libri-giga-pruned-transducer-stateless7-streaming-2023-04-04`: excluded:
    Known Dead End 1 (T2).
  - `Zengwei/icefall-asr-librispeech-streaming-zipformer-2023-05-17`: excluded: Known Dead End 1
    (T2).
  - `nvidia/parakeet-unified-en-0.6b`: failed g5 no.
  - `nvidia/nemotron-labs-unified-asr-0.6b`: failed g5 no.
  - `moonshine-ai/moonshine-streaming-tiny`: failed [P1].
  - `microsoft/VibeVoice-ASR-Streaming-7B`: failed g4 not verified, g5 no.
  - `microsoft/VibeVoice-ASR-Streaming-1.5B`: failed g4 not verified, g5 no.
  - `mistralai/Voxtral-Mini-4B-Realtime-2602`: failed g5 not verified.
  - `espnet/tedlium2_streaming_transformer`: failed [P1] (not verified).
  - `MLSpeech/WhisperRT-Streaming`: failed g2 not verified, g4 not verified, p1 not verified.
  - `qfuxa/qwen3-asr-0.6b-streaming`: failed [P1].
  - `Steveeeeeeen/cohere-streaming`: failed [P1].
  - `lelegu/omni-router-speechcrawl-streaming-asr-0.6b-v1`: failed g2 not verified, g4 not verified,
    g5 not verified, p1 not verified.
  - `Akshatkasera007/STT-streaming-zipformer-indian-en`: excluded: Known Dead End 1 (T2).
  - `GilgameshWind/X-ASR-zh-en`: excluded: Known Dead End 1 (T2).
  - `Luigi/x-asr-zh-en-streaming-ntuml2021-ft-demo`: excluded: Known Dead End 1 (T2).
  - `lmcu000/zipformer-streaming-zh-en-vi-v4`: failed g2 not verified, g5 not verified.
  - `lowdown-labs/fela-streaming-asr`: failed g3 not verified, g4 not verified, p1 not verified.
  - `vanshnawander/sapc2-streaming-fastconformer-114m`: failed g5 not verified. Note: trained for
    dysarthric speech (Speech Accessibility Project Challenge, Track 2), the only candidate built
    for atypical speech; whether that helps a Deaf speaker is unknown, and the terms of its training
    data were not checked.
  - `vanshnawander/sapc2-streaming-fastconformer-114m-accurate`: failed g5 not verified. Note:
    trained for dysarthric speech (Speech Accessibility Project Challenge, Track 2), the only
    candidate built for atypical speech; whether that helps a Deaf speaker is unknown, and the terms
    of its training data were not checked.
  - `vanshnawander/sapc2-streaming-fastconformer-114m-low-latency`: failed g5 not verified. Note:
    trained for dysarthric speech (Speech Accessibility Project Challenge, Track 2), the only
    candidate built for atypical speech; whether that helps a Deaf speaker is unknown, and the terms
    of its training data were not checked.
  - `Zengwei/icefall-asr-librispeech-pruned-transducer-stateless7-streaming-2022-12-29`: excluded:
    Known Dead End 1 (T2).
  - `desh2608/icefall-asr-librispeech-pruned-transducer-stateless7-streaming-small`: excluded: Known
    Dead End 1 (T2).
  - `pfluo/k2fsa-zipformer-chinese-english-mixed`: excluded: Known Dead End 1 (T2).
  - `csukuangfj/k2fsa-zipformer-bilingual-zh-en-t`: excluded: Known Dead End 1 (T2).
  - `csukuangfj/icefall-asr-librispeech-lstm-transducer-stateless2-2022-09-03`: excluded: Known Dead
    End 1 (T2).
  - `dengcunqin/speech_paraformer-large_asr_nat-zh-cantonese-en-16k-vocab8501-online`: failed g5 not
    verified.
  - `marcoyang/icefall-libri-giga-pruned-transducer-stateless7-streaming-6M-2023-04-03`: excluded:
    Known Dead End 1 (T2).
  - `Zengwei/icefall-asr-librispeech-lstm-transducer-stateless3-2022-09-28`: excluded: Known Dead
    End 1 (T2).
  - `Zengwei/icefall-asr-librispeech-lstm-transducer-stateless-2022-08-18`: excluded: Known Dead End
    1 (T2).
  - `Zengwei/icefall-asr-librispeech-conv-emformer-transducer-stateless2-2022-07-05`: excluded:
    Known Dead End 1 (T2).
  - `Zengwei/icefall-asr-librispeech-conv-emformer-transducer-stateless2-larger-latency-2022-07-06`:
    excluded: Known Dead End 1 (T2).
  - `Zengwei/icefall-asr-librispeech-conv-emformer-transducer-stateless-2022-06-11`: excluded: Known
    Dead End 1 (T2).
  - `csukuangfj/icefall-asr-librispeech-pruned-stateless-emformer-rnnt2-2022-06-01`: excluded: Known
    Dead End 1 (T2).
  - `pkufool/icefall_librispeech_streaming_pruned_transducer_stateless_20220625`: excluded: Known
    Dead End 1 (T2).
  - `pkufool/icefall_librispeech_streaming_pruned_transducer_stateless2_20220625`: excluded: Known
    Dead End 1 (T2).
  - `pkufool/icefall_librispeech_streaming_pruned_transducer_stateless3_giga_0.5_20220625`:
    excluded: Known Dead End 1 (T2).
  - `pkufool/icefall_librispeech_streaming_pruned_transducer_stateless3_giga_0.9_20220625`:
    excluded: Known Dead End 1 (T2).
  - `pkufool/icefall_librispeech_streaming_pruned_transducer_stateless4_20220625`: excluded: Known
    Dead End 1 (T2).
  - `pkufool/icefall_librispeech_streaming_pruned_transducer_stateless5_20220729`: excluded: Known
    Dead End 1 (T2).
  - `VISAI-AI/visai-openspeech-streaming-flash-preview`: failed g1 not verified, g4 not verified, g5
    not verified.
  - `kyutai/stt-2.6b-en`: failed g5 no.
  - `netease-youdao/Confucius4-R2T2`: failed g4 not verified, g5 not verified, p1 no.
  - `lokutor-ai/oido-ctc-small-stream-int8`: failed g5 not verified.
  - `lokutor-ai/oido-v2-realtime-int4`: failed g5 not verified.
  - `x-square-robot/X2Streaming-ASR-4B-1009`: failed g4 not verified, g5 no.
  - `Banafo/Kroko-ASR/Kroko-EN-Community-64-L-Streaming-001`: failed g5 not verified.
  - `Banafo/Kroko-ASR/Kroko-EN-Community-128-L-Streaming-001`: failed g5 not verified.

## 2026-12-08 — S3-M1 T2: the final prompt list

- Decided: the final prompt list is the one whose `list_sha256` is in
  `results/S3-M1_dataset-v2/prompt_list_summary.json`: 544 rows, `w1_3` 58, `w4_7` 81, `w8_12`
  127, `w13_plus` 171, `passage` 107, no flagged rows. Every layer meets the first-batch quota
  `50,75,125,150,100`. The list and every candidate stay outside the repository (2026-12-02).
- Sources:
  - The author's Notion pages: 287 rows.
  - An essay the author wrote, given as a further source on 2026-12-08: 46 rows.
  - Sentences Claude drafted in the author's style, each kept, edited or deleted by the author
    in review: 211 rows.
- Differs from T2's Detail, which says the author writes the sentences when a layer is short:
  - Claude drafted them and the author reviewed every one. The author found the short Notion
    candidates to be labels with no meaning, and reviewing drafts is faster than writing
    several hundred sentences.
  - The ids of the drafted rows are kept with the list, outside the repository, so a later
    analysis can tell them apart.
  - The last 45 drafts, written after the merge to fill `w4_7` and `passage`, were numbered
    after the last extractor id instead of going through `prompts-extract`. Their counts,
    layers and flags come from the same T1 functions.
- Rules the author set in review, applied to all three sources:
  - Every prompt stands alone. Fragments, headings, label lines and sentences whose reference
    is outside the prompt are rewritten when the meaning is certain, otherwise deleted.
  - No names of people, schools, or companies the author worked at or applied to. The former
    company is "my previous startup". Tool names stay.
  - Numbers are spelled as spoken. No colons or semicolons, which a speech recognizer does not
    write. Unnatural or technically wrong English is fixed.
- Duplicates were removed after merging the three sources: the same wording, and a short row
  contained in a longer one. Why: recordings are split by session, so the same text in a train
  session and a test session would make the test result look better than it is. Paraphrases
  with different wording were kept.
- Checked by Claude's own string comparison and by a separate review agent that did not see
  Claude's findings. Claude decided each finding, as the author asked, and the author read the
  final list.
- Coverage: Dataset v1 transcripts average 4.8 words, mostly everyday phrases and commands,
  with no technical vocabulary. Dataset v2 adds long sentences and the author's technical
  domain, so the two complement each other and no everyday topic was added.
- Rejected:
  - Keeping some duplicates for more takes of the same text: a leak risk, and new sentences
    cover more words.
  - Lowering the `w4_7` and `passage` quotas when the deletions left them short.

## 2026-12-09 — S3-M1 T12: pilot recording and Open question 11

- Changed:
  - Open question 11 answered by the author from the pilot: `--max_gap_ms` 30 (was 100); the
    word-count bounds keep their defaults, `--min_sec_per_word` 0.5, `--max_sec_per_word` 2.0
    and `--allowance_sec` 3.0. T4's default changes with it.
  - The recording page shows the take-length limit beside its timer, and the "too long"
    message names the limit and says to re-record a little faster or Skip (T5). The server
    sends the limit, so the page holds no number of its own.
  - T12's listening step is replaced: Claude checks every kept take with a waveform plot and
    with the S1-M7 model's output beside the prompt. Both stay outside the repository.
  - The pilot used three pilot sheets instead of one: 15 prompts, then 5 for the warning,
    reload and skip cases the first session had not reached, then 1 for Skip itself. All three
    are outside Dataset v2, as T12 sets for the pilot.
  - Results: `results/S3-M1_dataset-v2/pilot/pilot_summary.json` and `pilot_checklist.md`.
    Every checklist item is `ok`. T7 is no longer blocked.
- Why:
  - Every one of the 29 pilot takes had a `gap_ms` within −4.6..6.7 ms, including the first
    take after each start and reload. 30 ms is more than four times that, so a good take is not
    failed, while a loss of 30–100 ms, part of a syllable, is caught instead of entering the
    dataset with a prompt that no longer matches its audio.
  - Kept takes ran at 0.72–1.51 s per word (median 0.97), apart from one held long on purpose
    to show a warning. That is inside the word-count bounds.
  - The longest prompts have 25 words; at the pilot's 1.04–1.09 s per word on 22- and 23-word
    prompts they take about 27 s, close to the 30 s limit. The limit stays, because Whisper,
    the control model of S3-M5 and the model of T10, reads at most 30 s; the page now shows how
    close a take is and what to do when it is over.
  - The author is Deaf, so a step that asks the author to listen cannot be done. The waveform
    shows a cut, a gap or clipping; the model's output shows that the speech is there.
- Rejected:
  - Keeping `--max_gap_ms` at 100: it lets losses of up to a tenth of a second through.
  - Raising the 30 s limit: a longer take would be cut by Whisper while its prompt stays whole.
  - Splitting the longest passages now: it changes the final prompt list (T2). Revisited after
    the first batch if more than about five takes fail as too long.
  - A Skip button before recording: it would add a takes row with no audio to the format T5
    and T6 share, for a step that costs two seconds today (Record, Stop, Skip). The author
    keeps Skip after a failed take only.

## 2026-12-09 — S3-M1: take quality scan and exclusion list (T13, T14, T15)

- Changed:
  - Three tickets added to `docs/tasks/S3-M1-dataset-v2.md` at the author's request: T13, a
    scan of every kept take by signal and by the S1-M7 model; T14, an exclusion list that
    `build`, `plan-sessions` and the recorder read; T15, the run that scans the first batch and
    records the author's decisions. T8 now depends on T14 and T15.
  - A kept take can be left out of Dataset v2. The author decides each take the scan flags;
    the scan only proposes.
  - An excluded take is in no split. Its audio stays in the audio root and is backed up with it
    (T9). Its prompt goes back to the pool and is recorded again in a later batch. It may be put
    back in a train or val session if a later model scores it better, never in the test session
    once frozen. It is never given another prompt's text.
  - The scan skips every session already assigned to a split, so no model is run here on the
    frozen test session. The first batch is scanned before T8 assigns its splits, when no one
    knows which session will be test; a test take can be excluded only then.
- Why:
  - The author is Deaf and nobody can check the takes by ear, as is usual for recorded speech.
    T4 checks each take's signal while recording; nothing checked that a take says its prompt.
  - On the 20 kept pilot takes (T12), the S1-M7 model gave each take's own prompt a lower loss
    than every other pilot prompt, by at least 0.87, even for a take whose greedy output had
    every word wrong. A take that fits another prompt better than its own is therefore a strong
    sign of a misread or a mix-up.
  - A take is not excluded for a bad score alone: unclear speech is what the model has to learn,
    and dropping the takes it scores worst would leave the ones it already recognizes.
  - Keeping the audio lets a later model re-score it and gives known bad cases to test the scan.
  - The spec's Evaluation Conventions allow one run per model on a test split. Scoring the
    frozen test session in a later scan would be a second, unlogged run of the S1-M7 model.
- Rejected:
  - Excluding flagged takes automatically: it would bias Dataset v2 towards speech the current
    model already recognizes.
  - Relabeling a take with the prompt it fits best: the fit is a model's score, not the author's
    confirmation, and T8 forbids editing transcripts after recording.
  - Deleting excluded audio.

## 2026-12-11 — S3-M3 tickets: how text entry is tested without a model (commit 527fd5c)

- Changed: no text of the spec. `docs/tasks/S3-M3-text-entry.md` reads the S3-M3 milestone as
  follows:
  - No ASR model is used. Scripted streams stand in for recognition in two kinds: one whose
    shown text only grows, and one that replaces interim words later. Every limit is reported
    for both kinds. Polish ([R10]) is simulated by a scripted polished sentence.
  - An app is "supported" for a way when every run of a standard stream passes four conditions
    written before any run: the final text in the field is exact (after Unicode NFC, with
    straight and typographic quotes and dashes counted as equal); no word takes more than 100 ms
    from being sent to appearing, where the field can be read; the clipboard is unchanged;
    focus never moves. The status is given per stream kind. Undo is recorded, not a condition.
  - "A floating window, with paste on finalize" is tested in two readings: paste at the final
    result and replace with the polished text later, and paste once when the polished text
    arrives.
  - A fifth way is tested beside the four the spec names: confirmed words typed into the field,
    with the words not yet confirmed shown in a window next to the caret.
  - The input method gets a minimal prototype and is tested on every app, like the other ways.
  - The chosen way may be one way, or one way per stated condition (per stream kind, or a
    fallback for apps where the first is not supported).
  - "What it allows for [R13]" is read as field access: whether the tool can read, select and
    replace a word or a span already in the field. No command is built.
  - The apps are TextEdit, Notes, Mail, Slack, Notion, VS Code and Terminal; browsers are not
    tested. One recorded set runs with the author's daily input method, the macOS Zhuyin input
    method, active.
  - Recorded tests run only on the MacBook Pro. Raw records stay there and only redacted
    records, holding nothing but the test text, reach `results/S3-M3_text-entry/`.
- Why:
  - S3-M5 has not chosen a model, so whether recognition revises shown words is unknown. The
    shortlisted models stream natively, which suggests text that only grows; the Whisper control
    revises. Testing both kinds lets the conclusion hold whichever model is picked.
  - Process requires pass conditions before the experiment runs. Exact final text catches lost,
    duplicated and reordered characters, wrong revisions, wrong polish replacement and the app's
    own autocorrect; typographic quotes are the author's own setting, not an error of the way.
    The latency limit is for text entry alone and is small beside the recognizer's, whose target
    stays with Open Question 7.
  - The spec does not say whether "finalize" means the recognizer's final result or the
    polished text; the two give different costs for [R5] and [R10].
  - Open Question 1 names the tension between [P3] and showing revisable words. The hybrid way
    is the middle option and costs little once the window and typing prototypes exist.
  - The input method is the Risks table's fallback; without a prototype there is no evidence
    for it in the apps where typing fails.
  - A typing way may work in native apps and fail in others; a single forced choice would lose
    that.
  - Voice commands do not exist until S3-M11, which depends on what S3-M3 finds a command can
    reach.
  - The author chose the apps he dictates into every day (2026-12-09).
  - The Machines table reserves real testing for the MacBook Pro. Field read-backs can hold
    text that is not test text (a signature, a terminal prompt).
- Rejected:
  - Waiting for S3-M5's model before testing text entry.
  - Testing only the reading of "paste on finalize" that pastes after polish, which would leave
    polished text replacing shown text untested for that way.
  - Desk research only for the input method.
  - Undo behavior as a pass condition.
  - A requirement that the decision name exactly one way.
  - Safari and Chrome on a local test page (offered; not chosen by the author).

## 2026-12-15 — S3-M3 test plan narrowed: four apps, `keys` first (commit bd7d3c4)

- Changed: no text of the spec. T1 of `docs/tasks/S3-M3-text-entry.md` replaces part of the plan
  recorded in the entry of 2026-12-11 (commit 527fd5c):
  - The apps tested on the MacBook Pro are Notes, Slack, Notion and the Claude Code input box in
    VS Code. Terminal is kept only for the field expected to fail (Secure Keyboard Entry on).
    TextEdit, Mail and the VS Code editor are no longer tested there; TextEdit stays the
    smoke-test app on the Mac mini.
  - Text already in the field is replaced with `keys` (Delete key events, then the new text
    typed) first. `ax` (the Accessibility API) runs in Notes beside `keys` for a comparison,
    and elsewhere only as a fallback, where `keys` fails and the app's probe shows that `ax`
    can replace a word.
  - The four recorded-only streams run in Notes; `caret_moved` and `revising_fast`, whose result
    depends on the app, also run in Slack, Notion and the Claude Code input box. The set with
    the Zhuyin input method active runs in Notes.
  - The plan comes to 159 runs plus any fallback runs, down from about 256.
- Why:
  - The author dictates most into these four apps: Notes for face-to-face talk such as
    interviews, the Claude Code input box to speed up development, Slack for later work and
    Notion for notes. Runs in apps the author does not use cost sitting time and decide
    nothing.
  - The spec asks which ways work in which apps, not which replace method is better. `keys` is
    the path every app takes for typing, so a `keys` result says best whether a way works in an
    app; the probe still tests `ax` access in every app.
  - Whether the prototype keeps up with fast revisions, and what happens when the caret moves
    during dictation, depends on the app, so those two streams cannot be read from Notes alone.
  - The field expected to fail costs six short runs and shows whether a way fails safely when
    secure input is on.
- Rejected:
  - Both methods in every app (about 256 runs).
  - `ax` first, chosen per app from the probe: it would tie the plan to probe results and risks
    text shown in a web-based field that the app's own content does not hold.
  - The recorded-only streams in one app only: the two app-dependent streams would say nothing
    about the Electron apps.
  - TextEdit on the MacBook Pro as a control: the Mac mini smoke runs already show the
    prototypes work there.
  - Dropping Terminal entirely, or using a password field in the prototype's own window, which
    may not behave like another app's field.

## 2026-12-18 — S3-M1 result: the first batch and Dataset v2 (commit cd68442)

- Changed: no text of the spec. S3-M1 is done by its Done-when line: the first batch is
  recorded and the Dataset v2 manifest exists with its three splits. All fifteen tickets of
  `docs/tasks/S3-M1-dataset-v2.md` are done. The records are in `results/S3-M1_dataset-v2/`.
  - First batch: five sessions, 2026-12-14 to 2026-12-18, 499 kept takes, 105.3 minutes. One
    prompt was skipped by mistake in the third session. Its take had failed as clipped, so
    the author meant to record it again. The prompt went back to the pool, and no make-up
    session was recorded.
  - Quality scan (T15): 27 of 499 takes flagged, none with `swap` or `low_snr`. The author
    kept all 27, so `excluded_takes.csv` is empty. T4's thresholds and the scan's were not
    changed after any session.
  - Splits by T6's rule: train three sessions (299 clips), val one (100), test one (100), the
    first session recorded. The test split is frozen in `test_set_v2_frozen.csv`.
  - The Revisit left open by the T12 entry ("Splitting the longest passages ... if more than
    about five takes fail as too long") is closed: 2 of 717 takes failed as too long, and
    both were recorded again within 30 s. The longest passages stay as they are.
  - Open Question 5 is measured, not answered: the S1-M7 model has 40.20% WER on the Dataset
    v2 val split, 12 of 100 clips fully correct (T10). Reading it is left to S3-M7, as the
    spec sends the question to S3-M1 and S3-M7.
  - Before a second batch, the final prompt list needs more prompts: after the first batch,
    the `w8_12` layer has 2 prompts left against a quota of 25 per session; the other layers
    have 6 to 21 left, plus the one skipped prompt.
- Why:
  - A take with a misread or a mix-up would fit another prompt better than its own. No take
    did; the closest, a two-word prompt, by a margin of 0.06. No flag pointed to a wrong label. The other
    flags were short ends of a take, an early start, and prompts the model does not know.
  - A take is not excluded for a bad score alone (entry of 2026-12-09 on the quality scan).
  - Which session became test was fixed by the sha256 of the session ids, so no one chose it.
    The test session is the first one recorded, before the author's tip of waiting half a
    second before Stop, so its takes end closer to the last word than later sessions' do.
  - Dataset v1 val and Dataset v2 val hold different text: v1 averages 4.8 words of everyday
    phrases, v2 has half its clips over 12 words and many technical words. The two WERs do
    not compare as a measure of change in the author's voice.
  - Recording the second batch from a layer with too few prompts would fail in
    `plan-sessions` (T3), which writes no partial sheet.
- Rejected:
  - Excluding the takes the scan flagged for a high loss.
  - A make-up session for the skipped prompt: one short prompt, and it stays in the pool.
  - Choosing the test session by hand, for example a later session with more practised
    takes: the rule was set before recording so the choice could not depend on the takes.
  - Splitting the longest passages now.

## 2026-12-28 — S3-M3: the recorded tests run on the Mac mini (commit 62ef435)

- Changed: no text of the spec. T1, T9 and T10 of `docs/tasks/S3-M3-text-entry.md`, with the
  readings of T4 and T5 that follow from them, replace one point of the entry of 2026-12-11
  (commit 527fd5c), "Recorded tests run only on the MacBook Pro", and the machine named in the
  entry of 2026-12-15:
  - The recorded tests run on the Mac mini. The apps, ways, streams and pass conditions stay the
    same, latency included.
  - The author is at the screen for every batch, sets up the field, watches, and answers
    whether text appeared anywhere else. Claude starts the batches.
  - What makes a run a smoke run is that nobody was asked, not the machine. The smoke runs made
    so far still count nowhere.
  - The runs come in three parts: a pilot of a few runs in each app; then the 48 standard and
    probe runs, with any fallback runs, which decide support and field access; then the other 57.
    The author may cut the last part after seeing the second.
  - A short check on the MacBook Pro is left to S3-M10, which builds the app for that Mac.
- Why:
  - The Machines table gives real testing to the MacBook Pro, and says that streaming latency and
    local-runtime accuracy are always measured there. S3-M3 runs no model, so it measures
    neither the recognizer's latency nor its accuracy. How text gets into a field depends on
    macOS and on each app's version; both Macs have an M4 Pro and macOS 27.3.1.
  - The prototype is built on the Mac mini, so a problem found there can be fixed at once. On
    the MacBook Pro each fix would mean another copy, and the setup (permissions, input method,
    a certificate that Mac does not trust) would be done twice.
  - The reason that kept Slack and Notion off the Mac mini no longer holds (author).
  - Slack, Notion and the Claude Code input have not been tried with the prototype yet, and they
    are the likeliest to fail, so each gets a few runs first.
- Limits: the app versions and text settings the author uses daily on the MacBook Pro are not
  covered until S3-M10.
- Rejected:
  - Running all 105 runs on the MacBook Pro, as planned on 2026-12-11.
  - A pilot in Notes only, where the smoke runs already pass.
  - Changing the Machines table: it still holds for the recognizer and for daily use.

## 2026-12-29 — S3-M3: the recorded-only runs cut from 57 to 30 (commit b93153a)

- Changed: no text of the spec. T1 of `docs/tasks/S3-M3-text-entry.md` replaces the
  recorded-only part of the plan in the entry of 2026-12-15 and the last part named in the entry
  of 2026-12-28. The 48 standard and probe runs were done by then; nothing in them changes.
  - `revising_fast` (updates 30 ms apart) is not run: 18 runs.
  - `ax` is not run with the other recorded-only streams or with Zhuyin active: 8 runs.
  - `composing` is not run with `caret_moved` in Notion: 1 run.
  - Kept: `caret_moved` in the four apps (15), `no_confirmed` (4) and `slow_polish` (4) in
    Notes, Zhuyin active in Notes (3), and Terminal with Secure Keyboard Entry on (4).
- Why:
  - These runs pass or fail nothing; they show what a way does in a case the author can meet.
    The kept cases are likely: a caret moved while dictating, polish that arrives late, a model
    that confirms nothing before the final result, and dictation while Zhuyin is active.
  - Updates 30 ms apart are far from the author's pace of about one word per second.
  - In the standard runs an `ax` write changed nothing in Slack, Notion and the Claude Code
    input, so `ax` is unlikely to be chosen. `composing` failed both standard runs in Notion.
- Limits: if the model S3-M5 picks sends updates in fast bursts, how each way copes is not known
  from these tests and has to be tried then.
- Rejected:
  - All 57 runs, which cost sitting time and mostly repeat cases already decided.
  - Dropping the Zhuyin runs: only `composing` needs another input source. The other three ways
    type or paste while Zhuyin stays selected.

## 2026-12-29 — S3-M3 result: text goes in as composing text (commit 240ffa8)

- Changed: Open Question 1 of the spec is marked answered; nothing else in it changes. S3-M3 is
  done by its Done-when line. The way is `composing`, in every app: an input method shows the
  open sentence in the field, at the caret and underlined, while the author speaks. The underline
  means "not final yet". The author switches to this input method to dictate and back to Zhuyin
  to type. The test records are in `results/S3-M3_text-entry/runs/`; the numbers are in
  [summary.md](../results/S3-M3_text-entry/summary.md).
  - Limits. They hold for both kinds of scripted stream, text that only grows and text that is
    revised, unless a line says otherwise:
    - Apps tested: Notes, Slack, Notion and the Claude Code input in VS Code. Supported: all but
      Notion.
    - Fields that fail: Notion, when a polished sentence replaces one that is already committed.
      Until that step the text was right. Terminal with Secure Keyboard Entry on takes no text
      (one kind of stream, revised text). Password fields and browsers were not tested.
    - Interim text: the underlined text is set again at each update. Every word showed
      within about 30 ms in the three supported apps.
    - Polished text: in the prototype a sentence loses its underline at its final result and is
      replaced when polish arrives, in 16 to 28 ms in the three supported apps.
    - Voice commands ([R13]): through the input method, a command can read and change text only
      in Notes, and cannot select it. Key events could do all three in the four apps, but that
      was not tried with the input method selected.
  - To fix or settle later, none of it a reason to choose another way (author):
    - Notion (S3-M10): keep a sentence underlined until its polished text arrives, and only then
      commit it, so that committed text is never replaced. This was not tried. Two sentences can
      then be underlined at once. If Notion still fails, `interim` passed there, and the author
      decides.
    - How a session starts (S3-M10): [R7] asks for one hotkey press, and the author also switches
      the input source. Whether the switch itself starts the session is open. The app must not
      count on switching by itself: from the background it was not reliable.
    - A caret moved during dictation damages the text. The author does not do this.
    - Cmd+Z came back to the text before dictation only in Notes. The author corrects by editing
      or by saying it again, not by undoing.
  - What this asks of later milestones:
    - S3-M6: the whole text of the open sentence at each update, and a clear signal when it is
      final. No count of confirmed words is needed.
    - S3-M9: for each sentence, the polished text or a signal that there is none (polish off,
      failed or too late), so that the sentence can be committed. How long to wait is not set
      here. In the tests polish that came during the third sentence still went in correctly, in
      Notes.
    - S3-M11: the [R13] limit above. The author sees voice commands as a bonus that may not be
      built, depending on what S3-M11 finds. [R13] stays a requirement in the spec until the
      author changes it.
- Why:
  - The text is where the author looks and types, with nothing extra on the screen, and the
    underline shows what is still open. The author finds this the best to use of all the ways.
  - It answers Open Question 1 with no trade: every word shows at once and may be revised ([R5]),
    polished text takes its place ([R10]), and it stays at the cursor ([P3]). [R12] does not
    require an input method, and does not rule one out.
  - Switching the input source is natural for the author, who already does it for Zhuyin.
  - The aim of S3-M3 is to choose a way and know its problems, not to solve them first. No more
    tests are run (author).
- Rejected:
  - `floating_after_polish`, although it passed in all four apps and changes the field least: the
    window is one thing too many and distracts the author, and it gives up [P3].
  - `floating_at_final` and `confirmed_with_window`: a window as well, and the text in it and the
    text in the field disagree (author, 2026-12-27).
  - `confirmed`: words show late, and with a model that confirms nothing before the final result,
    not until the sentence ends, which does not meet [R5].
  - `interim`: nothing shows which words are still open, and a polished sentence is deleted and
    typed again, for 0.5 to 0.7 s in three apps and over 2 s in Notion.
