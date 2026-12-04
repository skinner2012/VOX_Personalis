"""Run record for ``--eval_only``: metrics.json, report.md and a clip-by-clip check (S3-M0 T6).

``--eval_only`` used to leave only a predictions CSV, which is not a WER report in the sense of
Evaluation Conventions in ``specs/S3-personal-voice-dictation.md``. The S3-M0 runs (T8, T9, T10,
T12) and S3-M1 all need the same record, so it is built here, once.

Two constraints shape this module:

* ``metrics.json`` and ``report.md`` are committed (S3-M1 commits them for Dataset v2 while
  keeping ``predictions.csv`` out of the repository). They therefore hold numbers and
  identifiers only: no reference, no hypothesis, and no filesystem path of the machine. The
  manifest and the adapter are recorded by sha256 alone.
* The model's output is only trusted once it reproduces an earlier run, so the record can carry
  a ``reproduction`` block that compares normalized hypotheses clip by clip.

Nothing here loads a model or reads audio; ``cli.run_eval_only_pipeline`` does that and hands
the finished predictions table in.
"""

import hashlib
import json
import re
from datetime import UTC, datetime
from importlib import metadata
from pathlib import Path

import pandas as pd  # type: ignore[import-untyped]
from baseline_eval.normalization import create_normalizer

from fine_tuning.audit import get_git_commit_sha
from fine_tuning.evaluation import compute_aggregate_metrics
from fine_tuning.reporting import generate_predictions_csv
from fine_tuning.wordcount_report import render_markdown, wordcount_report

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
CONSTRAINTS_FILE = REPO_ROOT / "constraints-s3-m0.txt"

# Fixed by T6: this code path always normalizes with textnorm_v2 and decodes through Hugging
# Face transformers + PEFT. They are written into the record so a later runtime (S3-M5, S3-M7)
# cannot be mistaken for this one.
TEXTNORM = "textnorm_v2"
RUNTIME = "hf-peft"
ADAPTER_FILE = "adapter_model.safetensors"

# T4's report labels the last bucket "13 or more"; the record names it "13+" (T6).
_BUCKET_LABELS = {"13 or more": "13+"}


def sha256_file(path: str | Path) -> str:
    """Hash a file in chunks; adapters are too large to read in one go for no reason."""
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def adapter_sha256(checkpoint_path: str | Path) -> str:
    """sha256 of the adapter weights; this, not the directory name, identifies the model."""
    weights = Path(checkpoint_path) / ADAPTER_FILE
    if not weights.is_file():
        raise FileNotFoundError(f"{ADAPTER_FILE} not found in checkpoint: {checkpoint_path}")
    return sha256_file(weights)


def read_check_file(manifest_path: str | Path) -> dict:
    """Read the ``<manifest>.check.json`` that T3's tool writes beside a local manifest.

    Raises ``ValueError`` (exit code 2 in ``main()``) when it is missing or unusable. A run on
    a manifest nobody has verified against the audio would produce a record that looks
    authoritative and is not.
    """
    manifest_path = Path(manifest_path)
    check_path = manifest_path.with_name(manifest_path.name + ".check.json")
    if not check_path.is_file():
        raise ValueError(
            "--results_dir needs a manifest made by scripts.dataset_versioning.localize; "
            "its check file is missing"
        )
    try:
        check = json.loads(check_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Manifest check file is not valid JSON: {exc}") from exc
    if not isinstance(check, dict) or not isinstance(check.get("source_manifest_sha256"), str):
        raise ValueError("Manifest check file has no source_manifest_sha256")
    return check


def pinned_package_names(constraints_file: str | Path = CONSTRAINTS_FILE) -> list[str]:
    """Package names pinned in ``constraints-s3-m0.txt``.

    The file is parsed rather than copied into a list here so the record can never name a
    different set of packages than the one T2 pinned.
    """
    names = []
    for line in Path(constraints_file).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        match = re.match(r"^([A-Za-z0-9_.\-]+)\s*==", line)
        if match:
            names.append(match.group(1))
    return names


def installed_versions(constraints_file: str | Path = CONSTRAINTS_FILE) -> dict[str, str | None]:
    """Installed version of each pinned package; ``None`` when it is not installed.

    Recording ``None`` instead of raising keeps the record honest: T8 compares these with the
    pins when a reproduction fails, and a missing package is then visible, not a crash.
    """
    versions: dict[str, str | None] = {}
    for name in pinned_package_names(constraints_file):
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            versions[name] = None
    return versions


def repo_relative_path(path: str | Path) -> str:
    """Path of ``path`` relative to the repository root, with forward slashes.

    ``reproduction.compared_with`` must not be a machine path. A file outside the repository
    has no repository-relative name, so it is refused rather than written as an absolute path.
    """
    resolved = Path(path).resolve()
    try:
        return resolved.relative_to(REPO_ROOT).as_posix()
    except ValueError as exc:
        raise ValueError(
            "--expect_predictions must be a file inside the repository so the record can name it"
        ) from exc


def validate_predictions_table(df: pd.DataFrame, label: str) -> None:
    """Raise ``ValueError`` unless ``df`` can be matched by ``file_name`` and compared.

    The CLI calls this on ``--expect_predictions`` before the model loads, so a malformed
    file costs seconds, not a finished decoding run.
    """
    for col in ("file_name", "hypothesis"):
        if col not in df.columns:
            raise ValueError(f"{label} predictions have no {col} column")
    if df["file_name"].duplicated().any():
        raise ValueError(f"{label} predictions repeat a file_name")


def refuse_existing_record(results_dir: str | Path) -> None:
    """Raise ``ValueError`` when ``results_dir`` already holds a ``metrics.json``.

    A committed record must never be overwritten by a later run; the author deletes it on
    purpose if a rerun is wanted.
    """
    if (Path(results_dir) / "metrics.json").exists():
        raise ValueError("--results_dir already holds a metrics.json; it is not overwritten")


def compare_predictions(
    predictions: pd.DataFrame, earlier: pd.DataFrame, compared_with: str
) -> dict:
    """Compare normalized hypotheses of two predictions tables, matched by ``file_name``.

    ``n_compared`` counts clips present in both tables and ``n_different`` those among them
    whose normalized hypothesis differs. ``identical`` is true only when the two clip sets are
    equal as well, so a run that dropped or added clips cannot pass as a reproduction.
    """
    # Normalize both sides again: the column is already textnorm_v2 in current files, but an
    # older file normalized differently must not make an identical decoding look different.
    normalizer = create_normalizer(version=2)

    def _hypotheses(df: pd.DataFrame, label: str) -> dict[str, str]:
        validate_predictions_table(df, label)
        return {
            str(name): normalizer(str(hyp) if pd.notna(hyp) else "")
            for name, hyp in zip(df["file_name"], df["hypothesis"], strict=True)
        }

    now = _hypotheses(predictions, "This run's")
    before = _hypotheses(earlier, "Earlier")
    common = now.keys() & before.keys()
    n_different = sum(1 for name in common if now[name] != before[name])
    return {
        "compared_with": compared_with,
        "n_compared": len(common),
        "n_different": n_different,
        "identical": now.keys() == before.keys() and n_different == 0,
    }


def build_run_record(
    predictions: pd.DataFrame,
    *,
    split: str,
    beam_size: int,
    temperature: float,
    base_model: str,
    adapter_sha256: str,
    manifest_sha256: str,
    device: str,
    reproduction: dict | None = None,
    versions: dict[str, str | None] | None = None,
    git_commit_sha: str | None = None,
    timestamp: str | None = None,
) -> dict:
    """Build the ``metrics.json`` content from a predictions table.

    ``predictions`` has the ``--eval_only`` columns. Environment values default to the live
    ones; tests pass fixed ones. Only numbers and identifiers go in: no clip text.
    """
    df = predictions[predictions["split"] == split]
    # Pooled error counts come from compute_aggregate_metrics and the bucket split from T4, so
    # the record cannot disagree with either on how a WER is formed.
    agg = compute_aggregate_metrics(predictions, split)
    if not agg:
        raise ValueError(f"No {split} clips in predictions; cannot build a run record")
    report = wordcount_report(df)
    overall = report["overall"]

    record: dict = {
        "split": split,
        "n_clips": overall["clips"],
        "n_words": overall["words"],
        "n_errors": overall["errors"],
        "insertions": int(agg["insertions"]),
        "deletions": int(agg["deletions"]),
        "substitutions": int(agg["substitutions"]),
        "wer": float(agg["wer"]),
        "n_fully_correct": overall["fully_correct"],
        "fully_correct_share": overall["fully_correct_share"],
        "buckets": [
            {
                "bucket": _BUCKET_LABELS.get(b["bucket"], b["bucket"]),
                "n_clips": b["clips"],
                "n_words": b["words"],
                "n_errors": b["errors"],
                "wer": b["wer"],
                "n_fully_correct": b["fully_correct"],
                "fully_correct_share": b["fully_correct_share"],
            }
            for b in report["buckets"]
        ],
        "beam_size": beam_size,
        "temperature": temperature,
        "textnorm": TEXTNORM,
        "base_model": base_model,
        "adapter_sha256": adapter_sha256,
        "runtime": RUNTIME,
        "manifest_sha256": manifest_sha256,
        "device": device,
        "versions": installed_versions() if versions is None else versions,
        "git_commit_sha": get_git_commit_sha() if git_commit_sha is None else git_commit_sha,
        "timestamp": timestamp or datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    if reproduction is not None:
        record["reproduction"] = reproduction
    return record


def render_report(record: dict, report_table: str) -> str:
    """Render ``report.md``: the numbers of the record and T4's table, with no clip text."""
    lines = [
        f"# {record['split'].capitalize()} run record",
        "",
        f"- WER: {record['wer']:.2%} ({record['n_errors']} errors in {record['n_words']} words, "
        f"{record['n_clips']} clips)",
        f"- Insertions / deletions / substitutions: {record['insertions']} / "
        f"{record['deletions']} / {record['substitutions']}",
        f"- Fully correct clips: {record['n_fully_correct']} ({record['fully_correct_share']:.0%})",
        "",
        "## By words in the reference",
        "",
        report_table,
        "",
        "## Run",
        "",
        f"- Decoding: beam {record['beam_size']}, temperature {record['temperature']}",
        f"- Text normalization: {record['textnorm']}",
        f"- Base model: {record['base_model']}",
        f"- Adapter sha256: {record['adapter_sha256']}",
        f"- Runtime: {record['runtime']} on {record['device']}",
        f"- Manifest sha256: {record['manifest_sha256']}",
        f"- Git commit: {record['git_commit_sha']}",
        f"- Timestamp: {record['timestamp']}",
    ]
    repro = record.get("reproduction")
    if repro is not None:
        lines += [
            "",
            "## Reproduction",
            "",
            f"- Compared with: {repro['compared_with']}",
            f"- Clips compared: {repro['n_compared']}, different: {repro['n_different']}",
            f"- Identical: {'yes' if repro['identical'] else 'no'}",
        ]
    return "\n".join(lines) + "\n"


def write_run_record(
    results_dir: str | Path,
    predictions: pd.DataFrame,
    record: dict,
) -> None:
    """Write ``predictions.csv``, ``metrics.json`` and ``report.md`` into ``results_dir``.

    ``predictions.csv`` is the only file with clip text. It goes through the Stage 1 writer so
    its columns stay those of the Stage 1 predictions files.
    """
    results_dir = Path(results_dir)
    results_dir.mkdir(parents=True, exist_ok=True)
    df = predictions[predictions["split"] == record["split"]]
    generate_predictions_csv(df, results_dir / "predictions.csv")
    (results_dir / "metrics.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    table = render_markdown(wordcount_report(df))
    (results_dir / "report.md").write_text(render_report(record, table), encoding="utf-8")
