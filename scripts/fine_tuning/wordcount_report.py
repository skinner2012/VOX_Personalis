"""Word-count report: WER and fully-correct share by words in the reference (S3-M0 T4).

Results are bucketed by the number of words in the reference, not by duration, because short
clips behave very differently from long ones for this speaker (Evaluation Conventions in
``specs/S3-personal-voice-dictation.md``). Input is the predictions CSV that ``--eval_only``
and the Stage 1 runs write. Its ``reference`` column is already normalized (``textnorm_v2``),
so no normalizer is applied here; normalizing twice would change word counts.

Usage:
    python -m scripts.fine_tuning.wordcount_report --predictions <predictions.csv>
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

# (label, min words, max words inclusive; None = no upper bound). Fixed by the spec.
BUCKETS: list[tuple[str, int, int | None]] = [
    ("1-3", 1, 3),
    ("4-7", 4, 7),
    ("8-12", 8, 12),
    ("13 or more", 13, None),
]

_ERROR_COLUMNS = ["word_insertions", "word_deletions", "word_substitutions"]


def _summarize(df: pd.DataFrame) -> dict:
    """Count clips, words, errors and fully-correct clips for one group of rows."""
    words = int(df["reference"].str.split().str.len().sum())
    # Errors are summed over clips and divided by summed words, as compute_aggregate_metrics
    # does; the mean of per-clip WERs would over-weight short clips.
    per_clip_errors = df[_ERROR_COLUMNS].sum(axis=1)
    errors = int(per_clip_errors.sum())
    clips = len(df)
    # Fully correct means all three error counts are zero, not "WER rounds to zero".
    correct = int((per_clip_errors == 0).sum())
    return {
        "clips": clips,
        "words": words,
        "errors": errors,
        "wer": errors / words if words > 0 else 0.0,
        "fully_correct": correct,
        "fully_correct_share": correct / clips if clips > 0 else 0.0,
    }


def wordcount_report(predictions: pd.DataFrame) -> dict:
    """Return ``{"overall": {...}, "buckets": [{"bucket": label, ...}, ...]}``."""
    counts = predictions["reference"].str.split().str.len()
    rows = []
    for label, low, high in BUCKETS:
        mask = counts >= low if high is None else (counts >= low) & (counts <= high)
        rows.append({"bucket": label, **_summarize(predictions[mask])})
    return {"overall": _summarize(predictions), "buckets": rows}


def render_markdown(report: dict) -> str:
    """Render the report as a Markdown table, overall row last."""
    lines = [
        "| Words in reference | Clips | Words | Errors | WER | Clips fully correct |",
        "| ------------------ | ----- | ----- | ------ | --- | ------------------- |",
    ]
    rows = [*report["buckets"], {"bucket": "All", **report["overall"]}]
    for r in rows:
        lines.append(
            f"| {r['bucket']} | {r['clips']} | {r['words']} | {r['errors']} "
            f"| {r['wer']:.1%} "
            f"| {r['fully_correct_share']:.0%} ({r['fully_correct']} of {r['clips']}) |"
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--predictions", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        df = pd.read_csv(args.predictions, keep_default_na=False)
    except OSError as exc:
        print(f"Cannot read predictions: {exc}", file=sys.stderr)
        return 1
    print(render_markdown(wordcount_report(df)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
