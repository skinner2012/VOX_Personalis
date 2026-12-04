"""Paired bootstrap of the WER difference between two predictions tables (S3-M0 T14).

Implements the pass condition of T12 in ``docs/tasks/S3-M0-honest-baseline.md``:
D = WER(a) - WER(b), where a WER is summed errors over summed reference words. The 95%
interval of D is the 2.5th and 97.5th percentiles over 10,000 paired bootstrap resamples of
the clips, matched by ``file_name``, with seed 0. Both tables are resampled with the same
clip indices, so the interval reflects the sampling error of the clip set, not of either
system alone.

Usage:
    python -m scripts.fine_tuning.paired_bootstrap --a <csv> --b <csv> --out <json>

D above zero means ``--a`` made more errors than ``--b``. Resample count and seed are module
constants, not arguments, so the interval cannot be recomputed with other settings.
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd  # type: ignore[import-untyped]

from fine_tuning.run_record import repo_relative_path, sha256_file

N_RESAMPLES = 10_000
SEED = 0
# numpy.percentile's default method, named in the JSON so the interval can be reproduced.
PERCENTILE_METHOD = "linear"

_ERROR_COLUMNS = ["word_insertions", "word_deletions", "word_substitutions"]
_REQUIRED_COLUMNS = ["file_name", "reference", *_ERROR_COLUMNS]


def _per_clip(df: pd.DataFrame, label: str) -> pd.DataFrame:
    """Validate one table and return it indexed by ``file_name``, sorted."""
    missing = [c for c in _REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"{label} is missing columns: {', '.join(missing)}")
    if df["file_name"].duplicated().any():
        raise ValueError(f"{label} has a repeated file_name")
    # Sorted so that row order in the CSV cannot change which resample picks which clip.
    return df.set_index("file_name").sort_index()


def paired_bootstrap(a: pd.DataFrame, b: pd.DataFrame) -> dict:
    """Return counts, WERs, D and its bootstrap interval for ``a`` against ``b``.

    Raises ``ValueError`` when the tables do not hold the same ``file_name`` set, each once,
    with the same ``reference`` per clip.
    """
    ta = _per_clip(a, "a")
    tb = _per_clip(b, "b")
    if not ta.index.equals(tb.index):
        raise ValueError("a and b do not hold the same set of file_names")
    if not (ta["reference"].astype(str) == tb["reference"].astype(str)).all():
        raise ValueError("a and b differ in reference for at least one clip")

    n = len(ta)
    # Words are counted as in wordcount_report.py: split on whitespace in the reference.
    words = ta["reference"].astype(str).str.split().str.len().to_numpy(dtype=np.int64)
    errors_a = ta[_ERROR_COLUMNS].sum(axis=1).to_numpy(dtype=np.int64)
    errors_b = tb[_ERROR_COLUMNS].sum(axis=1).to_numpy(dtype=np.int64)
    n_words = int(words.sum())
    if n == 0 or n_words == 0:
        raise ValueError("tables hold no reference words")

    a_wer = int(errors_a.sum()) / n_words
    b_wer = int(errors_b.sum()) / n_words

    # One call draws every resample; row i is resample i, used on both sides (paired).
    idx = np.random.default_rng(SEED).integers(0, n, size=(N_RESAMPLES, n))
    # Fancy indexing gives (N_RESAMPLES, n) arrays; summing each row is the resample's totals.
    resample_words = words[idx].sum(axis=1)
    # Differences of per-clip errors are summed first so the same words divide both sides.
    d_resampled = (errors_a[idx].sum(axis=1) - errors_b[idx].sum(axis=1)) / resample_words
    ci_low, ci_high = (float(x) for x in np.percentile(d_resampled, [2.5, 97.5]))

    # Closed interval: an end equal to 0 counts as containing zero.
    if ci_low > 0:
        reading = "above zero"
    elif ci_high < 0:
        reading = "below zero"
    else:
        reading = "contains zero"
    return {
        "n_clips": n,
        "n_words": n_words,
        "a_errors": int(errors_a.sum()),
        "b_errors": int(errors_b.sum()),
        "a_wer": a_wer,
        "b_wer": b_wer,
        "d": a_wer - b_wer,
        "ci_low": ci_low,
        "ci_high": ci_high,
        "n_resamples": N_RESAMPLES,
        "seed": SEED,
        "percentile_method": PERCENTILE_METHOD,
        "reading": reading,
        "numpy_version": np.__version__,
    }


def _display_path(path: Path) -> str:
    """Repository-relative path for the JSON; the basename for a file outside the repository.

    ``repo_relative_path`` raises for such a file. The JSON must not hold a machine path, and
    only tests use outside files, so the basename is kept instead of failing.
    """
    try:
        return str(repo_relative_path(path))
    except ValueError:
        return path.name


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--a", required=True, type=Path)
    parser.add_argument("--b", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    if args.out.exists():
        print(f"Refusing to overwrite existing file: {args.out.name}", file=sys.stderr)
        return 1
    try:
        # keep_default_na=False so a reference such as "none" is not read as missing.
        df_a = pd.read_csv(args.a, keep_default_na=False)
        df_b = pd.read_csv(args.b, keep_default_na=False)
        result = paired_bootstrap(df_a, df_b)
    except (OSError, ValueError) as exc:
        print(f"Cannot compute bootstrap: {exc}", file=sys.stderr)
        return 1
    record = {
        "a": _display_path(args.a),
        "b": _display_path(args.b),
        "a_sha256": sha256_file(args.a),
        "b_sha256": sha256_file(args.b),
        **result,
    }
    ordered = [
        "a", "b", "a_sha256", "b_sha256", "n_clips", "n_words", "a_errors", "b_errors",
        "a_wer", "b_wer", "d", "ci_low", "ci_high", "n_resamples", "seed",
        "percentile_method", "reading", "numpy_version",
    ]  # fmt: skip
    try:
        # Mode "x" fails if the file appeared since the check above.
        with open(args.out, "x") as f:
            json.dump({k: record[k] for k in ordered}, f, indent=2)
            f.write("\n")
    except OSError as exc:
        print(f"Cannot write output: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
