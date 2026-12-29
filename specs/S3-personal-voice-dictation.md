# VOX Personalis Stage 3 — Personal Voice Dictation on macOS

This file is the only authority for Stage 3: requirements, the milestone list, and risks.
It does not specify any milestone in detail; that is written into `docs/tasks/` when the
milestone starts. Each change to it, with the reason and the alternatives that lost, is
recorded in `docs/DECISIONS.md`.

## Motivation

The author is Deaf and wants to dictate instead of type, every day, in any app on his
MacBook Pro. General-purpose ASR does not recognize his voice (Whisper small.en,
not fine-tuned: 205.8% val WER, normalized with `jiwer_standard`, the same steps as
`textnorm_v1`, not `textnorm_v2`), and dictation products built on such ASR do not either.

Stages 1 and 2 produced a personalized Whisper model (34.05% val WER) and a browser demo.
Stage 3 continues that work and closes three gaps. The first two are the core; the third
is the form that makes them usable every day.

- **Accuracy.** Of val clips with eight words or more, only 12% come out with no error.
  WER has to come down for short and long sentences alike ([R6]).
- **Streaming.** The recognizer left in the repository transcribes an utterance only after
  it has ended. Text has to appear word by word while the author speaks ([R5]).
- **Text entry.** The result has only been shown in a browser demo. Dictated text has to go
  into the focused field of any app, the way Wispr Flow does it ([R11], [R12]).

## Concept

A recognizer personalized to the author's voice, accurate on short and long sentences
alike, that outputs text word by word while he speaks: interim text appears at once, may
be revised as more audio arrives, and becomes final when the sentence ends, as Google
Cloud Speech-to-Text streaming does. Everything runs on the machine.

It is delivered as a dictation tool that stays running on the Mac. The author puts the
cursor in any text field and presses a hotkey once to start dictating, and the words
appear at the cursor. When a sentence ends, the text is polished into natural English.
When needed, he gives a spoken command to correct a word or a span.

The tool is built one step at a time, in this order: personalized streaming recognition →
polish → text entry into any app → voice-command correction. There is no MVP and no demo
date. The author is the only user and the only tester.

## Requirements

Later files cite these as `[R1]` … `[R14]` instead of restating them. Ids are append-only.

**Runtime and platform**

- **R1.** All inference runs locally on the MacBook Pro (M4 Pro, 48 GB). No network
  connection is needed at runtime.
- **R2.** Fine-tuning may use cloud GPUs; the platform is chosen by cost.

**Speech recognition**

- **R3.** The ASR model is publicly available, runs locally on the MacBook Pro, supports
  streaming, and can be fine-tuned (in the cloud or locally). All four are mandatory.
- **R4.** The model is fine-tuned on the author's own speech.
- **R5.** Text appears word by word while the author is speaking, not after the sentence
  is finished, and behaves as the interim results of Google Cloud Speech-to-Text streaming
  do: interim text is shown at once, may be revised as more audio arrives, and becomes
  final when the sentence ends.
- **R6.** WER improves significantly over the baseline, for short and long sentences
  alike. Long sentences are not clearly worse than short ones.

**Dictation session**

- **R7.** One hotkey press starts a dictation session. During the session the author does
  not start and stop each sentence by hand: segmenting is automatic. A second press, or
  an automatic stop, ends the session.

**Polish**

- **R8.** Recognized text is automatically rewritten into natural English. Cleanup
  (fillers, grammar) comes first; rewriting into written style comes second.
- **R9.** Polish is on by default and can be switched off by hand.
- **R10.** Polished text may replace text already shown on screen.

**Text entry**

- **R11.** Dictated text goes into the text field that has focus, in any app. There is no
  separate window the author has to switch to.
- **R12.** The accepted form is a resident app, triggered by a hotkey, holding Microphone
  and Accessibility permission (the way Wispr Flow works on macOS). A system input method
  is not required. Only Wispr Flow's way of putting text into a field is copied, not its
  interaction: text that appears only after the hotkey is released does not satisfy [R5].

**Correction**

- **R13.** After text has appeared, the author can give a spoken command through the same
  tool to correct a word or a span of it.

**Quality**

- **R14.** For the author, dictating is faster than typing, counting the time spent
  fixing errors.

## Preferences

Not mandatory; they can be traded away.

- **P1.** The model streams natively, not through a streaming policy wrapped around an
  offline model.
- **P2.** One model does recognition, polish and command understanding. Several models
  are acceptable if one cannot; the main concern is latency.
- **P3.** Streaming text is shown at the cursor, not in a floating window.
- **P4.** Punctuation and capitalization come from the ASR model, not from the polish
  step.

## Non-goals

- Android and iOS. Android may come back after macOS is settled.
- Languages other than English.
- Users other than the author.
- Estimates of hours or dates.
- Changing the existing `specs/` and `results/` (the history of Stages 1 and 2).

## Definition of Done

Stage 3 is done when the author, in daily use, judges that [R1]–[R14] all hold.
Each milestone has its own Done-when line under Milestones.

## Machines

| Machine                     | Use                                                   |
| --------------------------- | ----------------------------------------------------- |
| MacBook Pro (M4 Pro, 48 GB) | real testing and daily use; the runtime meant by [R1] |
| Mac mini (M4 Pro, 64 GB)    | development, local training and evaluation            |
| Cloud GPU                   | fine-tuning ([R2])                                    |

Streaming latency and local-runtime accuracy are always measured on the MacBook Pro.

## Baseline

Facts from this repository at commit `ebfb767`. The numbers have sources under `results/`,
except where a line names another source; descriptions without a number are not all
recorded there. `trainer_state.json` and `out/feedback/` are in the local `out/`
directory, which is not in the repository; that the audio has moved is the author's
report.

**Data**

| Item             | Value                                                                                                                                                                  |
| ---------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Dataset v1       | 3,623 clips, 4.68 h; train 2,897 / val 361 / test 365                                                                                                                  |
| Correction clips | 108 clips, 17 min, recorded March 2026, added to train in S1-M7; 9 more were recorded later and have not been used in training (`out/feedback/`: no `consumed.marker`) |
| Recording dates  | 99.4% of the v1 train split was recorded August–November 2019                                                                                                          |
| Clip length      | median 4 words, maximum 22 words; 43 train clips have 15 words or more                                                                                                 |
| Content          | mostly voice-assistant commands and read sentences                                                                                                                     |
| Split            | by hash within duration bins; 38 temporal session clusters were detected crossing the splits                                                                           |
| Training labels  | normalized text: lowercase, no punctuation, contractions expanded                                                                                                      |

**Model**

| Item                   | Value                                                                                                                                                                                                                                          |
| ---------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Model                  | Whisper small.en + LoRA (`q_proj`, `v_proj`; r=16, alpha=32)                                                                                                                                                                                   |
| Checkpoint             | S1-M7 batch 2: `out/feedback_finetune/batch_20260317_110057/checkpoint/` (PEFT adapter), continued from the S1-M5 checkpoint `out/capacity_scaling/20260304-103236/checkpoint`                                                                 |
| Training               | 1,110 optimizer steps in total (S1-M5: 546, S1-M7: 564; from `trainer_state.json` under `out/`), on CPU, no data augmentation                                                                                                                  |
| Val WER                | 34.05%, greedy decoding: beam 1, temperature 0 (`results/S2-M3_whisper_merged_baseline/`; the same 361 predictions as `results/M7_feedback_finetune/`; the decoding is set in the S1-M7 evaluation code, not recorded in these files)          |
| S1-M5 starting point   | 47.95% val WER, greedy (`results/M5_capacity_scaling/`, per the report text; its `frozen_config.json` still names `configs/DECODE_V1.json`); the 44.02% used as the baseline in the S1-M7 report was measured with sampling at temperature 1.0 |
| Test WER               | never measured for this model; the S1-M3 base.en model was run on the frozen test twice, with different decoding (`results/M3_fine_tuning/test_audit_log.csv`)                                                                                 |
| Same model as MLX fp16 | 35.55% (Stage A, the MLX model alone, in `results/S2-M4_gemma_correction_eval/`)                                                                                                                                                               |

**Val WER by number of words in the reference** (recomputed from the S2-M3 predictions)

| Words in reference | Clips | WER   | Clips fully correct |
| ------------------ | ----- | ----- | ------------------- |
| 1–3                | 112   | 49.0% | 48% (54 of 112)     |
| 4–7                | 191   | 28.2% | 48% (91 of 191)     |
| 8–12               | 48    | 37.9% | 15% (7 of 48)       |
| 13 or more         | 10    | 35.5% | 0% (0 of 10)        |

Eight words or more together: 12% fully correct (7 of 58). The 13-or-more bucket has only
10 clips.

**Not in the repository:** the audio, the LoRA checkpoint (`out/` is ignored), and the
scripts for LoRA merge, merged-model evaluation and MLX conversion (removed in `caf4997`;
recoverable from git history). The script that produced the S2-M4 numbers (MLX Stage A,
Gemma Stage B), `scripts/vox_daemon/eval_offline.py`, was removed in `1b2a353`, also
recoverable from git history. Evaluating the PEFT adapter in HF format is still in the
repository: `python -m scripts.fine_tuning --eval_only`, on the val or the test split.
The Stage 2 serving code was removed on 2026-11-23. The repository has no recognizer that
outputs word by word: the S1-M6 server in `scripts/serving/` is still there, but it
transcribes each utterance only after VAD has cut it off.
The Dataset v1 audio has moved since its manifest was written, so the audio paths in the
manifest no longer resolve. The current location is not recorded here; ask the author when
the audio is needed.

## Known Dead Ends

One of these may be reopened only on new evidence, recorded in `docs/DECISIONS.md`.

1. **Fine-tuning a streaming Zipformer through icefall.** A pretrained 66M model, fully
   fine-tuned on 3.7 h, reached a low validation loss and 97.90% WER (it emits one token,
   then only blanks). The training schedule was designed for far more data, and icefall
   has no recipe that is both streaming and parameter-efficient. This class of risk
   (transducer collapse on small data) applies to every transducer candidate in Stage 3.
   These numbers are from the postmortem in `specs/S2-sherpa-zipformer-gemma-pipeline.md`;
   the run's artifacts were not committed.
1. **Moonshine through HF Transformers.** No true streaming inference as of May 2026.
1. **mlx-whisper inside WhisperLiveKit 0.2.20.** MLX streams are thread-local, and
   WhisperLiveKit dispatches work to worker threads.
1. **A text-only LLM correcting ASR errors.** Gemma 4 26B left 334 of 361 outputs
   unchanged after `textnorm_v2` (188 unchanged as raw text) and raised WER from 35.55% to
   36.77%. Both counts compare text in `predictions.csv`; the `n_unchanged` of 345 in
   `metrics.json` counts clips whose WER did not change. Substitutions caused by acoustics
   cannot be recovered from text alone, and WER cannot see correct polish.

## Process

- **This file only lists milestones.** When a milestone is about to start, its tickets are
  written in `docs/tasks/S3-M<n>-<short-name>.md`, following `docs/tasks/TEMPLATE.md`
  (adapted from the author's Dont-Say-Oyster project). Where this file and a ticket
  disagree, this file wins.
- **Two kinds of milestone.** A *research* milestone compares options and ends in a
  decision. An *implementation* milestone builds or produces something: what a decision
  selected, or, for S3-M0 and S3-M1, the baseline and the data.
- **Decisions go to `docs/DECISIONS.md`**, each with date, title, commit, and
  Changed / Why / Rejected. Measured numbers stay in `results/S3-M<n>_<short-name>/`; the
  one log shared by milestones, `results/S3_test_audit_log.csv`, is the exception.
- **Dropping or changing any requirement, preference or milestone needs an entry in
  `docs/DECISIONS.md`.** This file changes only through an edit plus an entry.
- **Pass conditions are written before the experiment runs**, in the milestone's tickets.
- **The author tests every milestone himself** and decides whether it passes.
- **Existing structure stays as it is.** The Stage 1 and 2 content in `specs/` and
  `results/` is kept unchanged; new material follows the structure above.

## Evaluation Conventions

- WER uses `textnorm_v2`, so Stage 3 numbers compare with Stages 1 and 2.
- Whisper models are decoded greedily (beam 1, temperature 0), as for 34.05%, unless a
  milestone says otherwise (S3-M0 also decodes val with beam 5).
  `configs/DECODE_V1.json` (beam 5) stays as the Stage 1 record and is not the Stage 3
  default.
- Results are bucketed by the number of words in the reference after `textnorm_v2`
  (1–3, 4–7, 8–12, 13 or more), not by duration.
- Every WER report also gives the share of clips that are fully correct.
- The Dataset v1 frozen test and the Dataset v2 test split each allow one run per model. A
  model is the sha256 of its trained weights. A model runs on a test split only when it was
  chosen on val and named, with its pass condition, in its milestone's tickets before the
  run. Every run on either test set is appended to `results/S3_test_audit_log.csv`, with at
  least the columns of the S1-M3 audit log and the test set it ran on.
- New test data is split by recording session, not by clip.
- A model converted to another runtime is evaluated again, and the difference is reported.
- WER compares what the author actually said (the verbatim reference) with the model's
  raw recognition output, taken as final text when the model streams. Text after polish,
  or after a voice-command edit, is never scored with WER.
- Polish has its own evaluation method, set in S3-M8.

## Milestones

`R` = research, `I` = implementation. Ids give identity, not a strict order; the
Depends-on column decides what can start.

| ID     | Type | Milestone                               | Depends on          |
| ------ | ---- | --------------------------------------- | ------------------- |
| S3-M0  | I    | Honest baseline                         | —                   |
| S3-M1  | I    | Dataset v2: new recordings              | —                   |
| S3-M2  | R    | ASR candidate survey                    | —                   |
| S3-M3  | R    | Text entry research                     | —                   |
| S3-M4  | R    | VAD segmenting research                 | —                   |
| S3-M5  | R    | Fine-tuning and latency comparison      | S3-M0, S3-M2        |
| S3-M6  | I    | Local streaming recognizer              | S3-M5, S3-M13       |
| S3-M7  | I    | WER improvement with Dataset v2         | S3-M1, S3-M5        |
| S3-M8  | R    | Polish research                         | —                   |
| S3-M9  | I    | Polish                                  | S3-M6, S3-M8        |
| S3-M10 | I    | Dictation app: text entry at the cursor | S3-M3, S3-M6, S3-M9 |
| S3-M11 | R    | Voice-command correction research       | S3-M3               |
| S3-M12 | I    | Voice-command correction                | S3-M10, S3-M11      |
| S3-M13 | R    | Model-signal segmenting research        | S3-M4, S3-M5        |

S3-M0 to S3-M4 and S3-M8 have no dependencies and can run in parallel.
S3-M1 continues in the background for as long as new data still helps.

### S3-M0 Honest baseline (I)

- Why: 34.05% is a val number, and val was used to pick the checkpoint; this model has
  never been run on test. Every later comparison starts from it, so if the starting point
  is wrong, every conclusion after it is wrong. The no-corrections run is added to learn
  whether the S1-M7 gain came from the correction clips or from the extra epochs, which
  decides whether later effort goes into collecting corrections or into training itself.
- "The current model" is the checkpoint in the Baseline table: Whisper small.en plus the
  LoRA adapter from S1-M7 batch 2, evaluated in HF format with greedy decoding (beam 1,
  temperature 0), the same as for 34.05%. Not the MLX or CTranslate2 conversions.
- Run it once on the Dataset v1 frozen test (365 clips), with greedy decoding only, and
  report by word count.
- `python -m scripts.fine_tuning --eval_only` writes its audit log into its own output
  directory, not into `results/S3_test_audit_log.csv`, and its rerun check compares a
  config hash that stayed the same across the two S1-M3 test runs although their decoding
  differed. The ticket says how the entry reaches the Stage 3 log and how a second run is
  prevented.
- Also decode val with beam 5 (the settings in `configs/DECODE_V1.json`), to measure the
  gap between greedy decoding and beam search without using the test set.
- Add the comparison that S1-M7 lacks, the no-corrections run: start from the same S1-M5
  checkpoint, continue for three epochs with the same settings, on the original 2,897
  clips only, without the 108 correction clips. Its val WER is measured with greedy
  decoding.
- Done when the bucketed test WER, the no-corrections run's val WER and the beam-5 val
  WER are in `results/`, and `results/S3_test_audit_log.csv` has an entry for this test
  run.

### S3-M1 Dataset v2: new recordings (I)

- Why: the existing data was recorded in 2019, has a median of 4 words per clip, and is
  mostly commands, while the target is everyday dictation in 2026. Unless this gap is
  filled, long sentences can be neither learned nor measured. Recording has the longest
  lead time and is needed whichever model is chosen, so it starts first.
- Set up a recording workflow.
- Build prompt lists from text the author has written (Notion), layered by length, up to
  passages of several sentences.
- Transcripts keep punctuation and capitalization.
- Dataset v2 is split into train, val and test by recording session (one sitting of
  recording), in proportions set in the ticket, so the first batch has at least three
  sessions. Its test split holds short and long sentences and is the new test set; the
  Dataset v1 test is left untouched.
- Done when the first batch is recorded and the Dataset v2 manifest exists with its train,
  val and test splits. Later recording batches do not reopen the milestone.

### S3-M2 ASR candidate survey (R)

- Why: the model is not decided in advance. The four conditions of [R3] have to be
  checked one by one against primary sources, so that fine-tuning cost is not spent on a
  candidate that does not qualify.
- Question: which public models satisfy [R3], and which two to four are worth
  fine-tuning?
- Desk research from primary sources (model cards, source code, papers). For each
  candidate: license, native streaming or not, the fine-tuning path and its evidence, a
  local runtime on Apple Silicon.
- Also answer whether any single model could satisfy [P2].
- Starting point:
  [`nvidia/nemotron-speech-streaming-en-0.6b`](https://huggingface.co/nvidia/nemotron-speech-streaming-en-0.6b)
  is one known candidate; whether it satisfies [R3] is checked in this milestone.
  Because of [P1], Whisper is the control, not a candidate.
- Done when the shortlist, with reasons, and the list of rejected models are in
  `docs/DECISIONS.md`.

### S3-M3 Text entry research (R)

- Why: how text gets into a field decides how far word-by-word display can go, how
  polished text replaces what is shown, and what a voice command can change. These limits
  feed back into the design of S3-M6, S3-M9 and S3-M11, so the research comes first even
  though the implementation comes later.
- Question: under the form in [R12], how does word-by-word text get into the focused
  field, and what does each way cost?
- Read how existing dictation apps do it; test on the author's Mac.
- Compare at least these four: a floating window, with paste on finalize; typing each
  confirmed word into the field; typing interim text into the field and correcting it in
  place; the composing text of a system input method.
- Done when the chosen way is in `docs/DECISIONS.md` together with its limits (which apps
  were tested and which of them are supported, which fields fail, how interim text is
  revised, how polished text replaces what is shown, what it allows for [R13]), and the
  test records are in `results/`.

### S3-M4 VAD segmenting research (R)

- Why: [R7] requires automatic segmenting. In 1,394 of the 3,623 Dataset v1 clips the
  longest silence exceeds 1 second, but that includes silence at the start and end of a
  clip; how long the author pauses in the middle of a sentence has not been measured.
  Whether a VAD with default settings cuts mid-sentence is unknown until it is. Segmenting
  also decides when polish runs.
- Question: inside a dictation session, which VAD method decides where a sentence ends
  ([R7])?
- First measure the author's pause distribution, from the existing audio plus a new
  recording of continuous dictation.
- Compare the options on the author's audio: Silero VAD with default settings, and a VAD
  adjusted to the author's pauses. Signals from the ASR model itself are compared in
  S3-M13, once S3-M5 has chosen the model.
- Done when the chosen VAD method is in `docs/DECISIONS.md` and the comparison numbers are
  in `results/`.

### S3-M5 Fine-tuning and latency comparison (R)

- Why: the model has to be chosen by measurement on the same data, not from the
  literature: no published work covers this amount of data and this kind of speech. The
  Whisper control has to be trained to convergence before anyone can say what changing
  the model is worth. Latency is one of the criteria for choosing, so it is measured here.
- Question: on the author's data, which model has the lowest WER with acceptable
  streaming latency?
- Train the Whisper control to convergence, by a stopping rule written in the ticket
  before the run.
- Fine-tune each shortlisted candidate on the same data, with the same augmentation, and
  evaluate on the same splits. The data is what the current model was trained on: the
  Dataset v1 train split and the 108 correction clips. If the first batch of Dataset v2
  has been recorded by then, the candidates and the control are also compared on its val
  split, never on its test split.
- Every epoch decodes real validation clips; a run that emits a single token is stopped
  at once (Known Dead End 1).
- Measure the streaming latency of each candidate and of the control on the MacBook Pro,
  against the interim results of Google Cloud Speech-to-Text ([R5]).
- Convert the not-yet-fine-tuned weights to the local runtime once, to confirm that a
  conversion path exists.
- Done when the chosen model is in `docs/DECISIONS.md`, and the bucketed WER and
  streaming latency of every candidate and of the control are in `results/`, and the
  control has met its stopping rule.

### S3-M6 Local streaming recognizer (I)

- Why: accuracy in the training environment is not accuracy in the local runtime
  (measured once: converting to MLX cost 1.5 points). This is also the first thing the
  author can actually use, and every later step is built on it.
- Convert the chosen, fine-tuned model to the local runtime on the MacBook Pro.
- Take microphone input and write text word by word to the simplest possible text
  output, segmented the way S3-M13 chose.
- Done when the author speaks into the microphone and text appears word by word as [R5]
  describes, fully offline, and the WER after conversion is reported against S3-M5.

### S3-M7 WER improvement with Dataset v2 (I)

- Why: heavy training is worth it only once the model is chosen. Whether [R6] and [R14]
  can be met becomes visible here.
- Retrain with the new recordings; add augmentation for long sentences.
- Plot a learning curve to judge whether more recording still pays.
- This is the continue-or-stop point: on the result, decide to continue, to narrow the
  use, or to stop.
- Done when the new model's numbers on both test sets and the learning curve are in
  `results/`, and the continue-or-stop decision and the decision on further recording are
  in `docs/DECISIONS.md`.

### S3-M8 Polish research (R)

- Why: polish departs from the verbatim transcript on purpose, so WER cannot evaluate it.
  Stage 2 scored Gemma with WER, and correct polish was counted as error. The evaluation
  method has to exist before the implementation.
- Question: how is polish evaluated, and which local model does it within an acceptable
  delay?
- Define an evaluation method that does not use WER; evaluate polish itself on correct
  transcripts first.
- Use Wispr Flow's output as one reference for what good polish looks like.
- The author writes a gold set by hand.
- Measure candidate local LLMs on the MacBook Pro.
- Done when the evaluation method, the location of the gold set, and the chosen model are
  in `docs/DECISIONS.md`.

### S3-M9 Polish (I)

- Why: the order set by the author is recognition → polish → text entry → voice commands.
  Polish is made to work on the simplest text output first; replacing text on screen is
  handled afterwards.
- Attach the model chosen in S3-M8 after the output of S3-M6, to meet [R8] and [R9].
- Done when polish can be switched on and off and has been evaluated with the S3-M8
  method, with the results in `results/`.

### S3-M10 Dictation app: text entry at the cursor (I)

- Why: the tool is usable every day only when text reaches any app ([R11]). It comes late
  because it depends on recognition, on polish, and on what S3-M3 concluded.
- Use the way chosen in S3-M3, with recognition from S3-M6 and polish from S3-M9.
- Done when the author presses the hotkey in a text field of every app that S3-M3
  recorded as supported and dictates, and text appears word by word and is polished,
  meeting [R5], [R7], [R10], [R12], and [R11] for those apps. Whether [R11] holds in any
  app is judged under the Definition of Done.

### S3-M11 Voice-command correction research (R)

- Why: commands are short sentences, and short clips are the weakest bucket today
  (49.0% WER at 1–3 words); what a command can do is also limited by what S3-M3 found.
  Both limits have to be in the design before anything is built.
- Question: given what S3-M3 found the app can read and change, how does the author
  correct text by voice?
- Done when the command design is in `docs/DECISIONS.md`, including how a command is told
  apart from dictated content.

### S3-M12 Voice-command correction (I)

- Why: [R13], the last piece. It needs the dictation app itself to exist.
- Build what S3-M11 designed.
- Done when the author can correct text that has already appeared with a spoken command,
  meeting [R13].

### S3-M13 Model-signal segmenting research (R)

- Why: the ASR model's own output may mark sentence ends better than a VAD, but which
  signals exist depends on the model, so this can only be measured once S3-M5 has chosen
  it. It is split from S3-M4 so that the VAD part can be decided without waiting for
  S3-M5.
- Question: do signals from the model chosen in S3-M5 segment the author's speech better
  than the VAD chosen in S3-M4?
- Compare on the same audio and with the same measures as S3-M4. If the chosen model gives
  no usable signal, that is recorded and the S3-M4 VAD is kept.
- Done when the segmenting method that S3-M6 uses is in `docs/DECISIONS.md` and the
  comparison numbers are in `results/`.

## Risks

No probabilities are given, because there is no basis for them. Two groups: risks that
would put the goal out of reach, and risks with a fallback.

**Would put the goal out of reach**

| Risk                                         | Basis                                                                                                             | Seen first in                       | Response                                            |
| -------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- | ----------------------------------- | --------------------------------------------------- |
| WER after fine-tuning stays far above usable | 34% now, 206% not fine-tuned (`jiwer_standard`, not `textnorm_v2`); no published work covers this data and speech | S3-M5, S3-M7                        | learning curve; the continue-or-stop point in S3-M7 |
| "Faster than typing" is not reached ([R14])  | depends on WER and on the cost of fixing errors; neither is measured                                              | the author's own tests, at any time | same                                                |

**With a fallback**

| Risk                                                                  | Basis                                                                                | Seen first in | Response or fallback                                               |
| --------------------------------------------------------------------- | ------------------------------------------------------------------------------------ | ------------- | ------------------------------------------------------------------ |
| Transducer collapse on small data                                     | the Zipformer postmortem                                                             | S3-M5         | decode every epoch; fallback is Whisper (gives up [P1])            |
| Too few natively streaming candidates satisfy [R3]                    | only one candidate is known, and it is not yet verified                              | S3-M2         | same                                                               |
| The 2019 data does not predict real use                               | 99.4% recorded in 2019; the split has temporal session leakage                       | S3-M0, S3-M1  | new test set split by session                                      |
| Fine-tuned weights cannot be converted, or lose accuracy              | MLX cost 1.5 points once; the conversion path is unverified                          | S3-M5         | convert the not-yet-fine-tuned weights first, in S3-M5             |
| Word-by-word text at the cursor is unreliable without an input method | inference; Wispr Flow itself pastes after the speaker stops                          | S3-M3         | floating window (gives up [P3]), or go back to an input method     |
| Automatic segmenting cuts in the wrong place                          | longest silence exceeds 1 s in 1,394 of 3,623 clips (start and end silence included) | S3-M4, S3-M13 | a hotkey ends the sentence (weakens [R7])                          |
| Polish rewrites a recognition error into a fluent wrong sentence      | the Gemma evaluation                                                                 | S3-M8         | evaluate polish on correct transcripts first; the switch ([R9])    |
| Voice commands are recognized unreliably                              | 49% WER on clips of 1–3 words                                                        | S3-M11        | closed vocabulary; record command phrases repeatedly in Dataset v2 |
| The assets exist only on the author's machines                        | neither checkpoint nor audio is in the repository                                    | now           | back up                                                            |
| Fourteen milestones for one person; text entry is never reached       | scope                                                                                | along the way | every implementation milestone leaves something usable alone       |

## Open Questions

Each is answered by the milestone named, or by the author before that milestone starts.

1. **How does text that is already shown change in the focused field?** That it may
   change is decided: interim text may be revised ([R5]) and polished text may replace
   what is shown ([R10]). If the chosen model revises its words, typing only confirmed
   words into the field leaves out the words still open to revision; composing text or a
   floating window can show them. Preference [P3] pulls against [R5] and [R10] here.
   → S3-M3. Answered 2026-12-29 (`docs/DECISIONS.md`): as underlined composing text, through
   an input method.
1. **How much is "significantly" in [R6]?** No number is fixed. Each milestone's tickets
   set a pass condition relative to S3-M0. → S3-M5 and S3-M7.
1. **How is [R14] measured?** Proposed: the author dictates and types the same passages,
   timed, corrections included. → the author.
1. **Is a single model possible ([P2])?** There is no evidence either way yet. → S3-M2
   and S3-M8.
1. **How far does the 2019 data still represent the author's voice today?** → S3-M1 and
   S3-M7.
1. **Can a fine-tuned transducer be converted to a local Apple Silicon runtime without
   losing streaming?** → S3-M5 and S3-M6.
1. **What is the latency target for [R5]?** The reference is the interim results of
   Google Cloud Speech-to-Text, but there is no number yet and nothing has been measured.
   The author decides after seeing the S3-M5 measurements. → S3-M5.
1. **Does the Dataset v2 test split follow the one-run-per-model rule and the same audit
   log?** → S3-M1. Answered 2026-12-07 (`docs/DECISIONS.md`): yes to both.

## Glossary

- **Clip**: one recording in a dataset, with its reference transcript. Baseline numbers
  count clips, not sentences.
- **Dictation session**: from the hotkey press until a second press or an automatic stop.
- **Sentence (utterance)**: one unit cut out of a dictation session by segmenting. Polish
  works one sentence at a time.
- **Segmenting**: deciding where a sentence ends.
- **Word by word**: text that appears one word at a time while the author is still
  speaking, not after the sentence ends ([R5]).
- **Interim text**: text shown before its sentence has ended; recognition may still revise
  it. Google Cloud Speech-to-Text calls it an interim result.
- **Confirmed word**: a word of interim text that recognition will no longer revise.
- **Final text**: text that no longer changes through recognition once its sentence has
  ended. Polish or a voice command may still change it ([R10], [R13]).
- **Control**: a model trained for comparison that is not a candidate. In Stage 3 it is
  Whisper.
- **Streaming**: how a recognizer produces word-by-word text: it takes audio as it arrives
  and keeps emitting output. See *Native streaming*.
- **Native streaming**: the model itself processes audio piece by piece and keeps
  emitting output, without decoding the same audio again.
