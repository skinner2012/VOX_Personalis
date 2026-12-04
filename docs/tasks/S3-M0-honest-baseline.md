# S3-M0 — Honest baseline

## Goal & exit criterion

See `specs/S3-personal-voice-dictation.md`, Milestones, S3-M0.

**Exit criterion:** Done when the bucketed test WER, the no-corrections run's val WER and
the beam-5 val WER are in `results/`, and `results/S3_test_audit_log.csv` has an entry for
this test run.

- **Real:** the current model's WER on the frozen test, by word count, measured once and
  logged; its beam-5 val WER; the no-corrections run's val WER; and a test log that refuses
  a second run of the same model.
- **Absent:** any better model, any new data, any converted runtime (S3-M5, S3-M7, S3-M1,
  S3-M6).

## How to use these tickets

One ticket, one commit; the Status line is updated in its own small commit. T1 and T2 start
at once. T3, T4, T5 and T11 need only T2 and can run in parallel; T6 follows T3 and T4. The order
after that is fixed, because the run on the frozen test cannot be repeated: T8 reproduces
34.05% on val, T7 then locks the test path, and only then T10 runs the test, after the
author says yes. T9 and T12 need T8 and can run beside T7 and T10; T12 also needs T1 and
T11. T14 follows T12; T15, a retraining, is added only if T14's interval excludes zero.
T13 is last. T2 is also the first ticket for S3-M1: its program tickets wait for T2
and use the `pytest` of the `dev` extra and the `tests/` directory that T2 creates (author,
2026-12-02). S3-M1's T10, the current model on the Dataset v2 val split, uses the tool
from T3 and the run record from T6, and waits until S3-M0 is finished (author,
2026-12-02). Every run (T8, T9, T10, T12) is made on the Mac mini with `--device cpu`
(author, 2026-11-30). The audio, the original manifest, the frozen test list and the two
adapters are not in the repository: the implementer asks the author where they are when a
ticket needs them, and writes no such location into any committed file.

## Tickets

### T1 — Decide how the no-corrections run is read

- **Status:** done 6822959
- **Produces:** the pass condition of the no-corrections run, written by the author into the
  "Pass condition" line of T12's Detail in this file.
- **Detail:**
  - From the bullet "Add the comparison that S1-M7 lacks": this ticket is its decision
    part; T11 builds the training mode and T12 runs it (a three-way split).
  - The rule says, before the run, which result means the S1-M7 gain came from the
    correction clips, which means it came from the extra epochs, and which means the run
    cannot tell; and it names the files each number is computed from.
  - Fixed numbers the rule can use, as counts behind the Baseline's two val WERs: 615 errors
    in 1,806 words with corrections, from `results/M7_feedback_finetune/predictions.csv`;
    866 errors at the S1-M5 starting point.
  - Candidates put to the author on 2026-11-30, none chosen yet: (a) a paired bootstrap over
    the 361 val clips of the WER difference between the no-corrections run and S1-M7, read
    three ways by whether the 95% interval lies above zero, below zero, or contains it;
    (b) the share of the 13.90-point gain that the extra epochs explain, with fixed
    thresholds; (c) candidate (a) plus one retraining of the with-corrections side, to
    measure how much two identical trainings differ.
  - Each side has one training run, so (a) and (b) see only the sampling error of val.
  - If the rule needs a computation that is not in the repository (a bootstrap), or another
    run (candidate (c)), the author adds the ticket for it to this file before T13 starts.
- **Acceptance:** T12's Detail holds the rule in place of "not yet written", in a commit
  older than the first commit of T12's results (`git log` on this file and on
  `results/S3-M0_honest-baseline/no_corrections/`).
- **Out of scope:** running anything; changing the spec; deciding whether later effort goes
  into corrections or into training (the author does that after T13).
- **Depends on:** —

### T2 — Environment: declared dependencies, version constraints, pytest

- **Status:** done cf2d58c
- **Produces:** `pyproject.toml` with `transformers` and `datasets` under `dependencies` and
  `pytest` under the `dev` extra; `constraints-s3-m0.txt` in the repository root;
  `tests/test_imports.py`, which imports `baseline_eval`, `dataset_versioning`,
  `fine_tuning` and `feedback_finetune`.
- **Detail:**
  - From no S3-M0 bullet. It is needed because the runs move to the Mac mini (Machines):
    `pyproject.toml` does not list `datasets`, gets `transformers` only through `peft`, and
    pins nothing, and T8 requires output identical to S1-M7's.
  - The three files are one ticket: the constraints file and the import test are how the
    dependency change is checked, and neither is of use without it.
  - The constraints file pins the versions read on 2026-11-30 from the machine that holds
    the assets: `torch==2.10.0`, `transformers==5.2.0`, `peft==0.18.1`, `datasets==4.5.0`,
    `accelerate==1.12.0`, `tokenizers==0.22.2`, `safetensors==0.7.0`,
    `huggingface_hub==1.4.1`, `jiwer==4.0.0`, `RapidFuzz==3.14.3`, `librosa==0.11.0`,
    `soxr==1.0.0`, `soundfile==0.13.1`, `audioread==3.1.0`, `numba==0.63.1`,
    `numpy==2.3.5`, `scipy==1.17.0`, `pandas==3.0.0`, `pyarrow==23.0.1`,
    `openai-whisper==20250625`. Python there is 3.13.7.
  - Each of these 20 packages is installed by the command in the Acceptance, directly or
    through a declared dependency. `torchaudio` is on that machine too, but nothing declared
    in `pyproject.toml` requires it, so it is not pinned.
  - If a pinned version cannot be installed on the Mac mini, the ticket is blocked and the
    author is asked; a pin is not loosened silently.
  - This is the repository's first test directory. Tests added by later tickets go in
    `tests/` and never load a model or read the author's audio.
  - Tests import the packages by their installed names (`fine_tuning`, not
    `scripts.fine_tuning`), as the code itself does. Commands in the Acceptances are run
    from the repository root as `python -m scripts.<package>`, as in `CLAUDE.md`.
- **Acceptance:** in a new virtual environment on the Mac mini,
  `pip install -e ".[dev]" -c constraints-s3-m0.txt && pytest -q` exits 0 at this ticket's
  commit, and `pip freeze` shows every version listed above.
- **Out of scope:** adding pytest to `scripts/code_quality_check.sh` or to `CLAUDE.md`;
  tests for Stage 1 behavior that this milestone does not change; upgrading any package;
  CI.
- **Depends on:** —

### T3 — Local manifest tool with hash verification

- **Status:** done 1b0f5d6
- **Produces:** `scripts/dataset_versioning/localize.py`, run as
  `python -m scripts.dataset_versioning.localize`, and `tests/test_localize.py`.
- **Detail:**
  - From no S3-M0 bullet; from the Baseline line "The Dataset v1 audio has moved since its
    manifest was written". The original manifest and the Stage 1 loaders stay unchanged
    (author, 2026-11-30).
  - Arguments: `--manifest` (the original), `--audio_dir`, `--out` (the local copy),
    `--expect_manifest_sha256`, and optionally `--frozen_test` (the frozen test list).
  - Checks: the manifest file's sha256 equals the expected one; every row's audio file
    exists and its sha256, by `compute_audio_sha256`, equals the row's `audio_sha256`; with
    `--frozen_test`, the `pair_sha256` values of the test split equal those of the list.
  - A row's audio file is `<audio_dir>/<audio_relpath>` when the manifest has an
    `audio_relpath` column, and `<audio_dir>/<file_name>` when it has none, as in Dataset
    v1. The column is for the Dataset v2 manifest of S3-M1, whose audio is in one
    directory per session (author, 2026-12-02); Dataset v1 behaves as before.
  - Output when every check passes: the local copy (same rows and columns, only
    `audio_path_resolved` replaced; columns the tool does not know are copied unchanged)
    and `<out>.check.json` with the keys
    `source_manifest_sha256`, `clips_per_split`, `n_verified`, `n_mismatches`,
    `frozen_test_sha256` and `frozen_test_matches`; without `--frozen_test` the last two
    are null. The check file holds no filesystem path.
  - On any mismatch: exit 1, and neither file is written.
  - The local copy is written under `out/` and is never committed.
- **Acceptance:** `pytest tests/test_localize.py` passes. Its cases use a small manifest and
  short WAV files that the test generates, at least one clip per split: all hashes right
  gives exit 0, a local copy and zero mismatches; one changed byte in a WAV gives exit 1
  and no local copy; a wrong `--expect_manifest_sha256` gives exit 1; a manifest with an
  `audio_relpath` column that points into a subdirectory, and one more column the tool does
  not know, gives exit 0, paths resolved through `audio_relpath`, and that column unchanged
  in the local copy.
- **Out of scope:** changing `load_manifest`; an `--audio_root` flag; running on the real
  audio (T8); the correction clips; copying or moving audio.
- **Depends on:** T2.

### T4 — Word-count report module

- **Status:** done eb69272
- **Produces:** `scripts/fine_tuning/wordcount_report.py` (a function from a predictions
  table to overall and per-bucket numbers, a Markdown renderer, and
  `python -m scripts.fine_tuning.wordcount_report --predictions <csv>`), and
  `tests/test_wordcount_report.py`.
- **Detail:**
  - From the bullet "Run it once on the Dataset v1 frozen test": this ticket is its "report
    by word count" half; the run is T10 (a split).
  - Buckets and the fully-correct share are those of Evaluation Conventions. Input columns
    are those of the `--eval_only` predictions CSV.
  - Words are counted in the `reference` column. A bucket's WER is its errors over its
    words, as `compute_aggregate_metrics` does it, not the mean of clip WERs. A clip is
    fully correct when its insertions, deletions and substitutions are all zero.
  - Per bucket and overall: clips, words, errors, WER, fully-correct clips and share.
  - Fixed input: `results/M7_feedback_finetune/predictions.csv`. Expected: every cell of the
    Baseline table "Val WER by number of words in the reference", and 615 errors in 1,806
    words overall.
- **Acceptance:** `pytest tests/test_wordcount_report.py` passes, including one case that
  asserts, on the fixed input, the clips, WER and fully-correct counts of all four rows of
  that Baseline table and the overall 615 errors in 1,806 words; the command on the same
  file prints a table with those numbers.
- **Out of scope:** the duration and error-type slices in `slices.py`; calling the module
  from `--eval_only` (T6); any other normalization.
- **Depends on:** T2.

### T5 — Stage 3 test audit log: columns and one-run guard

- **Status:** done 60c0e86
- **Produces:** the Stage 3 log functions and the exception `FrozenTestError`, added to
  `scripts/fine_tuning/audit.py`; `results/S3_test_audit_log.csv` holding the header line
  only; `tests/test_audit.py`.
- **Detail:**
  - From the bullet "`python -m scripts.fine_tuning --eval_only` writes its audit log":
    this ticket is the half on how a second run is prevented; how the entry reaches the log
    from the CLI is T7 (a split).
  - The columns and the guard are one ticket: the guard's key is two of the columns, and
    its tests need rows of the new shape.
  - Columns, in order (author, 2026-11-30): `run_id`, `model`, `test_run_timestamp`,
    `git_commit_sha`, `config_hash`, `val_wer`, `test_wer`, `justification`, `base_model`,
    `adapter_sha256`, `runtime`, `beam_size`, `temperature`, `textnorm`, `test_set`,
    `manifest_sha256`, `n_clips`, `milestone`, `results_dir`.
  - `adapter_sha256` is the sha256 of the bytes of `adapter_model.safetensors`. For the runs
    of this milestone `runtime` is `hf-peft`, `test_set` is `dataset_v1_test`, `textnorm`
    is `textnorm_v2`, and `base_model` is `openai/whisper-small.en`, the Hugging Face id
    that `--model small.en` resolves to.
  - Same model means same `test_set` and same `adapter_sha256`. Decoding is not part of that
    key: a second run with another beam size is still a second run (author, 2026-12-02).
  - `config_hash` is the sha256 of `base_model`, `adapter_sha256`, `runtime`, `beam_size`,
    `temperature`, `textnorm`, `test_set` and `manifest_sha256`, with no path in it.
  - The guard raises `FrozenTestError` when the log already has a row with the same key. No
    argument, flag or environment variable turns it off (author, 2026-11-30).
  - The functions `cli.py` imports today (`enforce_test_policy`, `create_audit_entry`,
    `append_test_audit_log`), the constant `AUDIT_LOG_COLUMNS` and the helpers they call
    (`get_git_commit_sha`, `compute_config_hash`, `check_test_contamination`) stay as they
    are in this ticket, so the CLI keeps working until T7 switches it over. The new
    functions and the new column list have their own names; none reuses a name that
    `audit.py` defines today, and none calls `compute_config_hash` or reads
    `AUDIT_LOG_COLUMNS`, which T7 removes.
  - `FrozenTestError` derives from `Exception` directly, not from `ValueError` or
    `RuntimeError`, which `main()` already maps to other exit codes.
  - The header-only log is committed here so that the columns can be reviewed before any
    row exists.
  - Appending adds one line and leaves earlier lines byte for byte as they were. A log whose
    header differs from the column list is refused, also with `FrozenTestError`.
  - `val_wer` is given by the caller; the module does not look it up.
  - The two S1-M3 rows are not copied; `results/M3_fine_tuning/test_audit_log.csv` stays as
    it is (Non-goals).
- **Acceptance:** `pytest tests/test_audit.py` passes with these cases on a temporary log:
  a first append writes one row of 19 fields; the same key raises, also when `beam_size`
  and `temperature` differ; another `adapter_sha256` is allowed; earlier lines are unchanged
  after an append; a file with another header is refused. And the first line of
  `results/S3_test_audit_log.csv` equals the column list; at this ticket's commit the file
  has no other line.
- **Out of scope:** the CLI (T7); an override; rows written before a run has finished;
  rules for any other test set (Open Question 8).
- **Depends on:** T2.

### T6 — `--eval_only` leaves a run record and compares with earlier predictions

- **Status:** done 0f04235
- **Produces:** `scripts/fine_tuning/run_record.py`; in `scripts/fine_tuning/cli.py`, the
  arguments `--results_dir` and `--expect_predictions` of the eval-only mode;
  `tests/test_run_record.py`.
- **Consumes:** the report module from T4; the check file T3 writes beside a local manifest.
- **Detail:**
  - From no single S3-M0 bullet. `--eval_only` writes only a predictions CSV, which is not
    a WER report in the sense of Evaluation Conventions. T8, T9, T10 and T12 all need the
    same record.
  - The record and the comparison are one ticket: the comparison's result is a block of
    `metrics.json`, written by the same function.
  - With `--results_dir`, the run writes `predictions.csv`, `metrics.json` and `report.md`
    there.
  - Keys of `metrics.json`: `split`; `n_clips`, `n_words`, `n_errors`, `insertions`,
    `deletions`, `substitutions`, `wer`, `n_fully_correct`, `fully_correct_share`;
    `buckets`, a list of four entries in the order of Evaluation Conventions, each with
    `bucket` (`1-3`, `4-7`, `8-12`, `13+`), `n_clips`, `n_words`, `n_errors`, `wer`,
    `n_fully_correct` and `fully_correct_share`;
    `beam_size`, `temperature`; `textnorm`; `base_model`, `adapter_sha256`, `runtime`;
    `manifest_sha256`, taken from the check file beside the manifest; `device`; `versions`,
    for the packages pinned in T2; `git_commit_sha`; `timestamp`. The Acceptances of T8,
    T9, T10 and T12 read these keys.
  - Fixed values: `textnorm` is `textnorm_v2`; `runtime` is `hf-peft`; `base_model` is the
    Hugging Face id that `--model` resolves to, `openai/whisper-small.en` for `small.en`.
  - None of the three files holds a filesystem path of the machine: the manifest and the
    adapter are recorded by sha256 only, and no key holds the manifest path, the checkpoint
    path or the results directory.
  - `metrics.json` and `report.md` hold numbers and identifiers only, no reference and no
    hypothesis text; of the three files only `predictions.csv` holds text. S3-M1 relies on
    this: it commits those two files for Dataset v2 and keeps `predictions.csv` out of the
    repository.
  - `--results_dir` is refused when the manifest has no check file from T3: a `ValueError`,
    which `main()` already maps to exit code 2, raised before the model is loaded. On the
    test branch T7 checks the same file earlier and exits 3.
  - `git_commit_sha` comes from `get_git_commit_sha` in `audit.py`, which stays in place
    through T5 and T7.
  - `--expect_predictions <csv>` compares the normalized `hypothesis` of each clip, matched
    by `file_name`, and adds one more key to `metrics.json`, `reproduction`, a block with
    the keys `compared_with` (the
    file, by its repository-relative path), `n_compared`, `n_different` and `identical`.
    Different clip sets give `identical: false`.
  - `--baseline_metrics` stays a required argument; the runs pass
    `results/M2_baseline_eval/small_en/baseline_metrics.json`. Its comparison is not
    written into the record.
  - Without `--results_dir`, a val run behaves as before. The test branch is T7.
- **Acceptance:** `pytest tests/test_run_record.py` passes: the record built from
  `results/M7_feedback_finetune/predictions.csv` has 615 errors, 1,806 words and four
  buckets; comparing that file with itself gives `identical: true` for 361 clips; with one
  hypothesis altered it gives `identical: false` and one differing clip; in a record
  written by the test into a temporary directory, no value of `metrics.json` and no line
  of `report.md` contains that directory's path, and `metrics.json` has no key other than
  those listed in Detail; in a record built from a small table whose references and
  hypotheses all contain one marker word, neither `metrics.json` nor `report.md` contains
  that word; a val run with `--results_dir` on a manifest that has no check
  file exits 2, and the fake the test puts in place of the model loader is never called.
- **Out of scope:** the test branch (T7); the training pipeline and the controlled
  experiments in the same file; reading `--decode_config` in eval-only mode; any comparison
  with the S1-M2 baseline.
- **Depends on:** T3, T4.

### T7 — Test path of `--eval_only`: Stage 3 log, refusal, val lock

- **Status:** done 7c65ba1
- **Produces:** the `--eval_split test` branch of `run_eval_only_pipeline` in
  `scripts/fine_tuning/cli.py`, with the arguments `--val_record` and `--milestone`, and
  the mapping of `FrozenTestError` to exit code 3 in `main()` of the
  same file; `scripts/fine_tuning/audit.py` without `enforce_test_policy`,
  `create_audit_entry`, `append_test_audit_log`, `AUDIT_LOG_COLUMNS`, `compute_config_hash`
  and `check_test_contamination`; `tests/test_test_policy.py`.
- **Consumes:** the audit module from T5; the run record from T6;
  `results/S3-M0_honest-baseline/val_greedy/metrics.json` from T8.
- **Detail:**
  - From the bullet "`python -m scripts.fine_tuning --eval_only` writes its audit log":
    this ticket is the half on how the entry reaches the Stage 3 log (a split with T5).
  - It comes after T8 so that the lock is built against the real val record, and so that
    the order val, then guard, then test holds.
  - Writing to the log, the refusal and the val lock are one ticket: they are one branch of
    one function, and a test path with only some of them would be less safe than today's.
  - A test run needs `--results_dir`, `--val_record`, `--justification` and `--milestone`.
    The log is always `results/S3_test_audit_log.csv`; no argument names another file, since
    a header-only copy would let a second run through (author, 2026-12-03).
  - Before the model or any audio is loaded, the run stops with exit code 3 when: the log
    has a row with the same key (T5); the val record is missing, is not a val record, does
    not say `identical: true`, names another `adapter_sha256`, or was decoded with another
    `beam_size` or `temperature`; or the manifest has no check file from T3 with
    `n_mismatches` 0 and `frozen_test_matches` true. A null `frozen_test_matches` (a local
    manifest made without `--frozen_test`) is refused.
  - Each of these raises `FrozenTestError` (T5), which `main()` maps to exit code 3.
    `main()` maps no exception to 3 today. The `--experiment_id` path returns 3 on a stop
    condition (`experiments.py`), but an `--eval_only` run never takes that path, so on a
    test run 3 means a refusal. They run before T6's own check of the check file, so on
    the test branch a missing check file exits 3, not 2.
  - After decoding, the order is: compute the metrics, append the log row (`val_wer` from
    the val record), write the run record, print the WER. If the append fails, the run
    exits non-zero and writes and prints nothing (author, 2026-11-30: a run counts once it
    has finished). Today the predictions CSV is written before the audit step; on the test
    branch that write moves after the append.
  - In the row, `run_id` is the run's timestamp and `model` is the `--model` value, as in
    the S1-M3 log. `test_run_timestamp` is the UTC time of the append. `test_set` is a
    constant of this code path, `dataset_v1_test`. `git_commit_sha`, `base_model`,
    `adapter_sha256`, `runtime`, `textnorm`, `manifest_sha256`, `n_clips`, `beam_size` and
    `temperature` are the values computed for the run record, and `test_wer` is its `wer`;
    they are taken from memory, since the record's files are written after the append.
    `milestone` and `justification` are the arguments. `results_dir` is the `--results_dir`
    value as a repository-relative path. `config_hash` comes from T5's function.
  - The old behavior goes, in `cli.py` and in what T5 left in place in `audit.py`
    (`enforce_test_policy`, `create_audit_entry`, `append_test_audit_log`,
    `AUDIT_LOG_COLUMNS`, `compute_config_hash` and `check_test_contamination`;
    `get_git_commit_sha` stays, T6 uses it): the log under
    `--out_dir`, the warning that did not stop the run, the hash of
    `{model, checkpoint_path}`, and the `val_wer` lookup in `experiment_log.csv`, which
    matched on the directory name `checkpoint` that every checkpoint has. No way is left to
    run the test split without the Stage 3 log.
  - The tests replace model loading and decoding with fakes. No test in this ticket reads a
    clip of the test split.
- **Acceptance:** `pytest tests/test_test_policy.py` passes with these cases, each on a
  temporary log: a log that already has the key gives exit 3 and the fake loader is never
  called; a val record that is missing, is the record of another split, has
  `identical: false`, names another adapter, or was decoded with another `beam_size` or
  another `temperature`, each gives exit 3 and the loader is never called; a manifest with
  no check file, and one whose check file has a null `frozen_test_matches`, each give exit
  3 and the loader is never called; a full run with fakes appends one row whose `val_wer`
  equals the val record's and writes the three record files; an unwritable log
  gives a non-zero exit and no `predictions.csv`; the lock accepts the committed
  `val_greedy/metrics.json` with the adapter hash pinned in T8.
- **Out of scope:** running the test (T10); an override; the val branch; rules for the
  Dataset v2 test split (Open Question 8).
- **Depends on:** T5, T6, T8.

### T8 — Run: verify the assets and reproduce 34.05% on val

- **Status:** done 691c8fa
- **Produces:** `results/S3-M0_honest-baseline/assets_check.json` and
  `results/S3-M0_honest-baseline/val_greedy/` (`predictions.csv`, `metrics.json`,
  `report.md`).
- **Consumes:** the tool from T3; the run record from T6; from the author, on the Mac mini:
  the audio directory, the original manifest, the frozen test list, and the S1-M7 batch 2
  adapter directory.
- **Detail:**
  - From the bullet that starts `"The current model" is the checkpoint`: this ticket shows
    that the adapter, the audio, the decoding and the environment on the Mac mini are that
    model; T10 runs it on the test (a split).

  - The check file exists only to feed the decoding and is committed with it, so the two
    steps are one ticket.

  - Pinned identities (read on 2026-11-30 from the machine that holds the assets):

    - manifest sha256
      `4f101755c94ed9a16b7cb5706e29cde6573aecd521ecc9b09fb811110d8e0f23`
    - frozen test list sha256
      `611e9d290e62b7b5833e016b5245c98e827300b496824856bd19a2715dbab958`
    - S1-M7 batch 2 `adapter_model.safetensors` sha256
      `db99a5974c74a2696dbb9ef14b527fb3c50f0630a00c17f09419cca2796dcfc6`

  - Step 1, the local manifest (placeholders in angle brackets come from the author):

    ```bash
    python -m scripts.dataset_versioning.localize \
      --manifest <original manifest> --audio_dir <audio directory> \
      --frozen_test <frozen test list> --out <local manifest under out/> \
      --expect_manifest_sha256 4f101755c94ed9a16b7cb5706e29cde6573aecd521ecc9b09fb811110d8e0f23
    ```

    The check file is copied to `assets_check.json`.

  - Step 2, greedy decoding of val:

    ```bash
    python -m scripts.fine_tuning --eval_only --model small.en --device cpu \
      --checkpoint_path <S1-M7 batch 2 adapter> --manifest_path <local manifest> \
      --baseline_metrics results/M2_baseline_eval/small_en/baseline_metrics.json \
      --eval_split val --beam_size 1 --temperature 0.0 \
      --results_dir results/S3-M0_honest-baseline/val_greedy \
      --expect_predictions results/M7_feedback_finetune/predictions.csv
    ```

  - Pass condition (author, 2026-11-30): the normalized hypothesis is identical to S1-M7's
    for all 361 clips. An equal WER with differing clips does not pass.

  - If it does not pass: Status becomes blocked, naming how many clips differ; the installed
    versions are compared with `constraints-s3-m0.txt` first; nothing that depends on this
    ticket starts until the author decides.
- **Acceptance:** `assets_check.json` shows the pinned manifest sha256, 3,623 clips
  verified, zero mismatches, the pinned frozen test list sha256 and `frozen_test_matches`
  true. `val_greedy/metrics.json` shows the pinned adapter sha256, `beam_size` 1,
  `temperature` 0.0, 361 clips, 615 errors in 1,806 words, and a `reproduction` block with
  361 clips compared and `identical: true`.
- **Out of scope:** the test split; the S1-M5 adapter (T12); beam 5 (T9); changing package
  versions to force a match without asking the author; committing the local manifest or any
  location.
- **Depends on:** T3, T6.

### T9 — Run: val with beam 5

- **Status:** done b8956c6
- **Produces:** `results/S3-M0_honest-baseline/val_beam5/` (`predictions.csv`,
  `metrics.json`, `report.md`).
- **Consumes:** the local manifest and the adapter verified in T8.
- **Detail:**
  - From the bullet "Also decode val with beam 5".
  - The command is T8's step 2 with `--beam_size 5 --temperature 0.0`,
    `--results_dir results/S3-M0_honest-baseline/val_beam5`, and no
    `--expect_predictions`.
  - The two numbers are given as flags because eval-only mode does not read
    `--decode_config`. The other fields of `configs/DECODE_V1.json` are null or false, or
    (language, task) fixed in an English-only model, so nothing else is passed.
  - This is a measurement, not an experiment: there is no pass condition, and the gap is
    recorded whatever it is.
- **Acceptance:** `val_beam5/metrics.json` exists and shows 361 clips, `beam_size` 5,
  `temperature` 0.0, the adapter sha256 pinned in T8, 1,806 words, and four buckets each
  with WER and fully-correct share.
- **Out of scope:** beam 5 on the test split; other beam sizes or temperatures; editing
  `configs/DECODE_V1.json`; computing the gap to greedy (T13).
- **Depends on:** T8.

### T10 — Run: the frozen test, once

- **Status:** done 763bb11
- **Produces:** one row in `results/S3_test_audit_log.csv` and
  `results/S3-M0_honest-baseline/test_greedy/` (`predictions.csv`, `metrics.json`,
  `report.md`), in one commit.
- **Consumes:** the test path from T7; `val_greedy/metrics.json`, the local manifest and the
  adapter from T8.
- **Detail:**
  - From the bullet "Run it once on the Dataset v1 frozen test": this ticket is the run;
    the report by word count is built in T4 (a split). Also from the bullet that starts
    `"The current model" is the checkpoint`: T8 proved the model, this ticket runs it (a
    split).

  - Before the command is started, the implementer shows the author the `reproduction`
    block of `val_greedy/metrics.json` and the full command, and waits for the author's
    explicit yes in that session (author, 2026-11-30). The yes leaves no file, so the
    Acceptance below cannot check it; this step rests on the implementer.

  - The working tree is clean and T7 is committed, so `git_commit_sha` names the code that
    ran.

  - The command:

    ```bash
    python -m scripts.fine_tuning --eval_only --model small.en --device cpu \
      --checkpoint_path <S1-M7 batch 2 adapter> --manifest_path <local manifest> \
      --baseline_metrics results/M2_baseline_eval/small_en/baseline_metrics.json \
      --eval_split test --beam_size 1 --temperature 0.0 \
      --results_dir results/S3-M0_honest-baseline/test_greedy \
      --val_record results/S3-M0_honest-baseline/val_greedy/metrics.json \
      --milestone S3-M0 \
      --justification "S3-M0: only run of the S1-M7 batch 2 model on the frozen test"
    ```

  - This is a measurement, not an experiment: there is no pass condition.

  - If the process dies before the log row is written, nothing is recorded; the
    implementer tells the author what happened before starting it again. Once the row
    exists, the command is never run again for this adapter.

  - The per-clip predictions are committed (author, 2026-11-30) so that later models can be
    compared clip by clip on the same test.
- **Acceptance:** `results/S3_test_audit_log.csv` has exactly one row with the adapter
  sha256 pinned in T8, and at this ticket's commit no other data row. That row has
  `test_set` `dataset_v1_test`, `beam_size` 1,
  `temperature` 0.0, `n_clips` 365, `milestone` `S3-M0`, and `val_wer` equal to the WER in
  `val_greedy/metrics.json`. `test_greedy/metrics.json` shows 365 clips, 1,834 words, and
  buckets of 119 / 193 / 40 / 13 clips (known from the references alone), each with WER and
  fully-correct share; its WER equals the row's `test_wer`.
- **Out of scope:** a second decoding of the test split under any setting, beam 5
  included; reading or analysing individual test errors; running `scripts.error_analysis`
  on the test predictions; tuning anything on this result; editing or deleting a log row.
- **Depends on:** T7, T8.

### T11 — No-corrections mode in `feedback_finetune`

- **Status:** done f3700f2
- **Produces:** the flag `--no_corrections` in `scripts/feedback_finetune/cli.py`, a
  function in `scripts/feedback_finetune/manifest.py` that returns the training table and
  the corrections to mark, and `tests/test_no_corrections.py`.
- **Detail:**
  - From the bullet "Add the comparison that S1-M7 lacks": this ticket builds the training
    mode; T1 sets the pass condition and T12 runs it (a three-way split).
  - Today the CLI exits when no correction is pending. A normal run would also train on the
    unused clips of the Baseline's "Correction clips" row and mark them consumed.
  - With the flag: `--feedback_dir` is not required; no correction is scanned, merged or
    marked; the training table is the original train split. Everything after that (loading
    the adapter from `--checkpoint_path`, `TrainingConfig`, training, saving, the val
    evaluation) is the code path S1-M7 batch 2 ran, unchanged.
  - The saved `training_config.json` records `n_corrections` 0.
- **Acceptance:** `pytest tests/test_no_corrections.py` passes with a temporary feedback
  directory holding one unconsumed correction: with the flag, the function returns the
  original train rows and an empty list of corrections to mark; without it, the table has
  one row more and the list holds that correction. A second case calls the CLI's marking
  step with the list from the flag case and finds no `consumed.marker` in the directory.
  `python -m scripts.feedback_finetune --help` lists `--no_corrections`.
- **Out of scope:** any value in `TrainingConfig`; seeds; the 44.02% written into the
  comparison report; the 9 unused clips; the training run (T12).
- **Depends on:** T2.

### T12 — Run: the no-corrections run

- **Status:** done 0c31906
- **Produces:** under `results/S3-M0_honest-baseline/no_corrections/`: `start_val_greedy/`
  and `val_greedy/` (each `predictions.csv`, `metrics.json`, `report.md`),
  `training_metrics.json` and `training_config.json`.
- **Consumes:** the mode from T11; the run record from T6; the local manifest and the
  environment verified in T8; the pass condition from T1; from the author, the S1-M5
  adapter directory.
- **Detail:**
  - From the bullet "Add the comparison that S1-M7 lacks": this ticket is the run; T1 sets
    its pass condition and T11 builds the mode (a three-way split).

  - **Pass condition (written by T1 before this run):** author, 2026-12-03. D is the val WER
    of `results/S3-M0_honest-baseline/no_corrections/val_greedy/predictions.csv` minus that
    of `results/M7_feedback_finetune/predictions.csv`, each WER its summed errors over its
    summed reference words. Its 95% interval is the 2.5th and 97.5th percentiles of D over
    10,000 paired bootstrap resamples of the 361 val clips, matched by `file_name`, with
    seed 0. If the interval contains zero, the run cannot tell, and nothing more is run. If
    it lies above or below zero, the with-corrections side is trained once more as S1-M7
    batch 2 was (same starting adapter, corrections and settings) and decoded greedily on
    val into
    `results/S3-M0_honest-baseline/with_corrections_retrain/val_greedy/predictions.csv`,
    and the same interval is computed with that file in place of S1-M7's. If both
    intervals lie above zero, the S1-M7 gain came at least in part from the correction
    clips; if both lie below zero, it came from the extra epochs; otherwise the run cannot
    tell. The intervals see the sampling error of val and, through the retraining, the
    difference between two trainings with corrections; not that between two trainings
    without.

  - The check of the starting point is useless without the training, and the last decoding
    is how the run's number is read, so the three steps are one ticket.

  - Pinned: the S1-M5 `adapter_model.safetensors` has sha256
    `b8207e07a784b282d9d234a213bf2703d9f5995d5a3fb8cafa9b7d7def33d40f`.

  - Step 1, the starting point: T8's step 2 with the S1-M5 adapter,
    `--results_dir results/S3-M0_honest-baseline/no_corrections/start_val_greedy`, and no
    `--expect_predictions`. It must show 866 errors in 1,806 words, the count behind the
    Baseline's "S1-M5 starting point" (author, 2026-11-30). If it does not, Status becomes
    blocked and the training does not start. The repository has no per-clip predictions for
    that number, so the error count is the check.

  - Step 2, the training, with the values of
    `results/M7_feedback_finetune/training_config.json`:

    ```bash
    python -m scripts.feedback_finetune --no_corrections \
      --original_manifest <local manifest> --checkpoint_path <S1-M5 adapter> \
      --output_dir <a directory under out/> --model small.en --lora_rank 16 \
      --dropout 0.15 --epochs 3 --batch_size 4 --lr 1e-4 --device cpu
    ```

  - At an effective batch of 16 the run has 182 optimizer steps per epoch, 546 in all.

  - The model kept is the epoch with the lowest val WER of the three, as the S1-M7 code
    loads it at the end (author, 2026-11-30; the spec does not say which epoch). The val
    WER of all three epochs is in `training_metrics.json`.

  - Step 3, the number: T8's step 2 with the new adapter,
    `--results_dir results/S3-M0_honest-baseline/no_corrections/val_greedy`, and no
    `--expect_predictions`.

  - `training_metrics.json` and the adapter's `training_config.json` are copied into the
    results directory. In the copy of `training_config.json` the key `source_checkpoint`
    is removed: the code writes the `--checkpoint_path` value there, which is a location
    on the machine. The starting adapter is named by its sha256 in
    `start_val_greedy/metrics.json`. The run's `comparison_report.md` (it compares with
    44.02%, a sampled number) and `merged_manifest.csv` (machine paths) are not copied. The
    new adapter stays under `out/`; its sha256 is in the record.
- **Acceptance:** `start_val_greedy/metrics.json` shows the pinned S1-M5 adapter sha256 and
  866 errors in 1,806 words. `training_metrics.json` has three `wer_history` entries, at
  steps 182, 364 and 546. `training_config.json` has `n_corrections` 0 and
  no `source_checkpoint` key, and no value in it or in `training_metrics.json` is a
  filesystem path.
  `val_greedy/metrics.json` shows 361 clips, `beam_size` 1, `temperature` 0.0, an adapter
  sha256 different from both pinned ones, and four buckets. The "Pass condition" line above
  no longer says "not yet written".
- **Out of scope:** retraining the with-corrections side; other seeds, epochs or learning
  rates; the test split; reading the result (T13); backing up the new adapter (Risks).
- **Depends on:** T1, T6, T8, T11.

### T13 — Summary of the milestone's numbers

- **Status:** done d66d345
- **Produces:** `results/S3-M0_honest-baseline/README.md`.
- **Consumes:** the `metrics.json` files of T8, T9, T10 and T12; the rule from T1; the
  interval file of T14.
- **Detail:**
  - From no bullet: it puts the three numbers of the Done-when line in one place.
  - Five parts: (1) the test table by bucket, with the overall row; (2) val greedy beside
    val beam 5, with the difference; (3) the no-corrections val WER beside the Baseline's
    val WER and its S1-M5 starting point, and what T1's rule says about it, stated as the
    rule's outcome; (4) the environment of the runs; (5) where the test log is, and that
    the earlier base.en test runs are in `results/M3_fine_tuning/test_audit_log.csv`.
  - Every number names the `metrics.json` it comes from.
  - The summary records what the rule says. Whether that becomes an entry in
    `docs/DECISIONS.md` is the author's call after reading it (author, 2026-11-30).
- **Acceptance:** the file exists with five headings, one per part and in that order; each
  number in it equals the value in the `metrics.json` it names; part 3 quotes the "Pass
  condition" line of T12 word for word and names one of the outcomes that line defines;
  part 4 lists the `versions` of `test_greedy/metrics.json`; `mdformat --check` and
  `pymarkdown --config .pymarkdown.json scan` pass on it.
- **Out of scope:** `docs/DECISIONS.md`; the spec's Baseline table; the current-state lines
  of `CLAUDE.md` and `README.md`; advice for S3-M5; anything about individual test clips.
- **Depends on:** T9, T10, T12, T14.

### T14 — Paired bootstrap of the no-corrections run against S1-M7

- **Status:** done 55a8ea1
- **Produces:** `scripts/fine_tuning/paired_bootstrap.py` (a function from two predictions
  tables to the interval of T1's rule, and
  `python -m scripts.fine_tuning.paired_bootstrap --a <csv> --b <csv> --out <json>`),
  `tests/test_paired_bootstrap.py`, and
  `results/S3-M0_honest-baseline/no_corrections/bootstrap_vs_s1m7.json`.
- **Consumes:** the pass condition from T1 (in T12's Detail);
  `results/S3-M0_honest-baseline/no_corrections/val_greedy/predictions.csv` from T12;
  `results/M7_feedback_finetune/predictions.csv`.
- **Detail:**
  - From the bullet "Add the comparison that S1-M7 lacks": T1 wrote the rule and said that
    a computation the repository lacks gets its own ticket; this is that ticket. The tool
    and its one run are one ticket: the run takes seconds, and the seed fixes its output.
  - D is WER(`--a`) minus WER(`--b`). For the run, `--a` is the no-corrections file and
    `--b` is S1-M7's, so D above zero means the no-corrections run made more errors.
  - Per clip, errors are insertions plus deletions plus substitutions, and words are the
    words of the `reference` column, as in `wordcount_report.py`. A WER is summed errors
    over summed words, in the full table and in every resample.
  - The CSVs are read with `keep_default_na=False`, as in `wordcount_report.py`, so a
    reference such as "none" is not read as missing. The two tables must hold the same set
    of `file_name`s, each once, with the same `reference` for each clip. Otherwise the
    command exits 1 and writes nothing.
  - Rows are sorted by `file_name` before resampling, so row order does not change the
    result. All resamples are drawn in one call,
    `numpy.random.default_rng(0).integers(0, n, size=(10000, n))`; row i holds the clip
    indices of resample i, used on both sides (paired).
  - 10,000 resamples and seed 0 are constants in the module, not arguments, so the interval
    cannot be recomputed with other settings. The interval is the 2.5th and 97.5th
    percentiles of D from `numpy.percentile` with its default method.
  - The reading is "above zero" when the lower end is above 0, "below zero" when the upper
    end is below 0, and "contains zero" otherwise.
  - The JSON keys: `a`, `b` (repository-relative paths), `a_sha256`, `b_sha256`,
    `n_clips`, `n_words`, `a_errors`, `b_errors`, `a_wer`, `b_wer`, `d`, `ci_low`,
    `ci_high`, `n_resamples`, `seed`, `percentile_method`, `reading`, `numpy_version`. No
    machine path and no transcript text. An existing `--out` file is refused.
- **Acceptance:** `pytest tests/test_paired_bootstrap.py` passes with these cases: two equal
  tables give D 0, the interval [0, 0] and "contains zero"; a table with one more error on
  every clip than the other gives "above zero", and swapping `--a` and `--b` gives "below
  zero"; shuffled rows give the same result; a missing or extra `file_name`, a repeated
  `file_name`, or a differing `reference` makes the command exit 1 with no file written;
  an existing `--out` is refused. On the real files the JSON shows `n_clips` 361, `n_words`
  1806, `a_errors` 630, `b_errors` 615, `n_resamples` 10000, `seed` 0, and a `reading`
  that is one of the three.
- **Out of scope:** retraining the with-corrections side (T15, added to this file only if
  the reading is "above zero" or "below zero"); what the reading means for later effort
  (the author, after T13); intervals per word-count bucket; the test split; other seeds or
  resample counts.
- **Depends on:** T1, T12.

## Open questions for the author

Each item starts with **Open** (it needs the author's answer) or **Decided** (the author
has answered; it is kept for the record).

1. **Decided: "one run per model" and the config hash.** The S3-M0 bullet on the audit log
   reads as if the fault were that the hash could not see the decoding. Under one run per
   model, a key that includes decoding would let a second run through whenever the beam
   size changes. The tickets key on `test_set` and `adapter_sha256`, and record the
   decoding in its own columns and in `config_hash` (author, 2026-12-02). The spec does
   not say this.
1. **Open: what is "a model" after conversion?** Evaluation Conventions say a converted model is
   evaluated again. A converted file has another hash, so the guard in T5 would let it run
   on the frozen test. Whether that is wanted is not settled here; it matters from S3-M5
   on.
1. **Decided: which epoch the no-corrections run reports.** The bullet says "continue for three
   epochs with the same settings". The S1-M7 code keeps the epoch with the lowest val WER.
   T12 follows the code (author, 2026-11-30); the spec does not say it.
1. **Open: one training run per side.** The Why of S3-M0 expects the no-corrections run to decide
   where later effort goes. With one run on each side, the difference between two identical
   trainings is not measured. T1 is where the author decides whether that is enough.
1. **Open: Baseline, "Not in the repository".** The list names the audio and the checkpoint. The
   Dataset v1 manifest and the frozen test list are also only under the local `out/`; the
   repository has only the first 16 hex digits of the manifest's sha256, in
   `results/M3_fine_tuning/step5_frozen_config.json`.
1. **Decided: when a run counts.** Evaluation Conventions say every run on the frozen test is
   appended to the log. The tickets count a run once it has finished (T7); a run that dies
   earlier leaves no row (author, 2026-11-30). The spec does not say this.
1. **Decided: decisions taken while these tickets were written.** The author decided on
   2026-12-02 that a decision goes into `docs/DECISIONS.md` only when it interprets or
   tightens the spec's wording, in one entry per ticket file. In this file four do: the
   guard's key leaves out decoding (T5; question 1), nothing turns the guard off (T5), a
   run counts once it has finished (T7; question 6), and the no-corrections run reports
   the best of its three epochs (T12; question 3). The entry is written after the author
   has reviewed the ticket files; the ticket writer does not edit `docs/DECISIONS.md`. The
   other lines marked "author, 2026-11-30" (log columns, the val gate, the machine and
   device) are choices of implementation and get no entry.
1. **Decided: template, target count.** The dispatch asked for about 8 tickets; the cutting rules
   and the decisions above give 13 (author agreed, 2026-11-30).
1. **Decided: `CLAUDE.md` after T2.** Its Setup and Commands sections knew neither the
   constraints file nor pytest. T2 left `CLAUDE.md` alone; the orchestrator added both
   (author, 2026-12-04).
1. **Decided: the S1-M3 spec after T7.** `specs/S1-M3-personalization-fine-tuning.md`, Test Set Usage
   Policy, says that all test evaluations are logged to `test_audit_log.csv`, and that a
   second use of the test set is flagged, documented and disclosed; it does not say the
   run is stopped. T7 removes the code that did this and puts the Stage 3 log and a hard
   refusal in its place, as the S3-M0 bullet asks. From then on `scripts/fine_tuning` no
   longer does what the S1-M3 spec says, and `CLAUDE.md` says code conforms to its spec.
   These tickets may not edit the S1-M3 spec. Decided: the Stage 3 policy is the fairer
   one and stands; `docs/DECISIONS.md` (2026-12-04) records that it replaces S1-M3's, and
   `CLAUDE.md` points to that entry. The S1-M3 spec is not edited (author, 2026-12-04).
1. **Decided for S3-M0, open for later milestones: the val lock.** T7 lets the test run
   start only when the val record says `identical: true`, which needs earlier predictions
   to compare with.
   A new model from S3-M5 or S3-M7 has none, so the test path as built here refuses it.
   The lock stays strict for S3-M0 (author, 2026-12-02); the first milestone that tests a
   new model has to say in its own tickets what the lock checks for that model, and change
   this code.
1. **Open: `scripts.baseline_eval` decodes the frozen test without the log.** Its `--splits`
   defaults to `test,val`, so a plain run decodes the Dataset v1 test split with stock
   Whisper and writes no row to `results/S3_test_audit_log.csv`. Evaluation Conventions
   say every run on the frozen test is appended to that log. It cannot touch the S1-M7
   number and no S3-M0 ticket covers it; a later milestone has to decide (author,
   2026-12-03).

## Audit findings
