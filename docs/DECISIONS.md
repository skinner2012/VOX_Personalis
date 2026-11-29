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
