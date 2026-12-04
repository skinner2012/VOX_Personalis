# S3-M0 honest baseline: summary of the numbers

## Test split by word-count bucket

Source: `results/S3-M0_honest-baseline/test_greedy/metrics.json`. Decoding in that file is
greedy: beam size 1, temperature 0.0.

| Bucket  | Clips | Words | Errors |    WER | Fully correct | Fully-correct share |
| ------- | ----: | ----: | -----: | -----: | ------------: | ------------------: |
| 1-3     |   119 |   277 |    132 | 47.65% |            52 |              43.70% |
| 4-7     |   193 |   994 |    364 | 36.62% |            74 |              38.34% |
| 8-12    |    40 |   359 |    131 | 36.49% |             4 |              10.00% |
| 13+     |    13 |   204 |     57 | 27.94% |             1 |               7.69% |
| Overall |   365 | 1,834 |    684 | 37.30% |           131 |              35.89% |

## Val greedy beside val beam 5

Sources: `results/S3-M0_honest-baseline/val_greedy/metrics.json` (greedy) and
`results/S3-M0_honest-baseline/val_beam5/metrics.json` (beam 5).

| Decoding                         |          WER | Errors | Words |
| -------------------------------- | -----------: | -----: | ----: |
| Greedy (beam 1)                  |       34.05% |    615 | 1,806 |
| Beam 5                           |       30.84% |    557 | 1,806 |
| Difference (greedy minus beam 5) | +3.21 points |        |       |

## The no-corrections run

Sources: `results/S3-M0_honest-baseline/no_corrections/start_val_greedy/metrics.json`,
`results/S3-M0_honest-baseline/no_corrections/val_greedy/metrics.json`,
`results/S3-M0_honest-baseline/val_greedy/metrics.json` and
`results/S3-M0_honest-baseline/no_corrections/training_metrics.json`. All val WERs are
greedy.

| Model                |    WER | Errors / words |
| -------------------- | -----: | -------------: |
| S1-M5 starting point | 47.95% |    866 / 1,806 |
| No-corrections run   | 34.88% |    630 / 1,806 |
| S1-M7 (the Baseline) | 34.05% |    615 / 1,806 |

Val WER after each epoch of the no-corrections run, from `wer_history` in
`training_metrics.json`: epoch 1, 42.47%; epoch 2, 36.77%; epoch 3, 34.88%.

The rule, quoted word for word from the "Pass condition" line of the ticket for the
no-corrections run in `docs/tasks/S3-M0-honest-baseline.md`:

> author, 2026-12-03. D is the val WER of
> `results/S3-M0_honest-baseline/no_corrections/val_greedy/predictions.csv` minus that of
> `results/M7_feedback_finetune/predictions.csv`, each WER its summed errors over its
> summed reference words. Its 95% interval is the 2.5th and 97.5th percentiles of D over
> 10,000 paired bootstrap resamples of the 361 val clips, matched by `file_name`, with
> seed 0. If the interval contains zero, the run cannot tell, and nothing more is run. If
> it lies above or below zero, the with-corrections side is trained once more as S1-M7
> batch 2 was (same starting adapter, corrections and settings) and decoded greedily on
> val into
> `results/S3-M0_honest-baseline/with_corrections_retrain/val_greedy/predictions.csv`,
> and the same interval is computed with that file in place of S1-M7's. If both
> intervals lie above zero, the S1-M7 gain came at least in part from the correction
> clips; if both lie below zero, it came from the extra epochs; otherwise the run cannot
> tell. The intervals see the sampling error of val and, through the retraining, the
> difference between two trainings with corrections; not that between two trainings
> without.

The interval, from `results/S3-M0_honest-baseline/no_corrections/bootstrap_vs_s1m7.json`:

- D: +0.83 points.
- 95% interval: -0.92 points to +2.61 points.
- Resamples: 10000. Seed: 0.
- Reading: contains zero.

For an interval that contains zero the rule's outcome is: the run cannot tell, and
nothing more is run.

## Environment

Source: `results/S3-M0_honest-baseline/test_greedy/metrics.json`.

- Base model: `openai/whisper-small.en`
- Runtime: `hf-peft`
- Device: `cpu`
- Text normalization: `textnorm_v2`

Package versions (the `versions` object):

| Package           | Version  |
| ----------------- | -------- |
| `torch`           | 2.10.0   |
| `transformers`    | 5.2.0    |
| `peft`            | 0.18.1   |
| `datasets`        | 4.5.0    |
| `accelerate`      | 1.12.0   |
| `tokenizers`      | 0.22.2   |
| `safetensors`     | 0.7.0    |
| `huggingface_hub` | 1.4.1    |
| `jiwer`           | 4.0.0    |
| `RapidFuzz`       | 3.14.3   |
| `librosa`         | 0.11.0   |
| `soxr`            | 1.0.0    |
| `soundfile`       | 0.13.1   |
| `audioread`       | 3.1.0    |
| `numba`           | 0.63.1   |
| `numpy`           | 2.3.5    |
| `scipy`           | 1.17.0   |
| `pandas`          | 3.0.0    |
| `pyarrow`         | 23.0.1   |
| `openai-whisper`  | 20250625 |

## Test log

The Stage 3 test log is `results/S3_test_audit_log.csv`. It has one row for this run. The
earlier base.en test runs are in `results/M3_fine_tuning/test_audit_log.csv`.
