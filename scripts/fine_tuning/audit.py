"""Test audit log management for single-shot test evaluation policy.

Two generations live here. The Stage 1 functions (``enforce_test_policy`` and friends) only
warn on a repeat. The Stage 3 functions (``STAGE3_AUDIT_COLUMNS``, ``FrozenTestError``,
``stage3_config_hash``, ``assert_test_not_run``, ``append_stage3_audit_row``) refuse a
second run on the same model and test set, with no switch to turn the refusal off. The
Stage 1 names stay until S3-M0 T7 switches the CLI over and removes them.
"""

import csv
import hashlib
import io
import json
import re
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

# Audit log schema - consistent column ordering
AUDIT_LOG_COLUMNS: list[str] = [
    "run_id",
    "model",
    "test_run_timestamp",
    "git_commit_sha",
    "config_hash",
    "val_wer",
    "test_wer",
    "justification",
]


def get_git_commit_sha() -> str:
    """
    Get current git commit SHA.

    Returns:
        40-character git SHA or 'unknown' if not in a git repo
    """
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            cwd=Path(__file__).parent.parent.parent,  # Project root
        )
        if result.returncode == 0:
            return result.stdout.strip()[:40]
    except (FileNotFoundError, OSError):
        # git not installed or permission issues - fallback to unknown
        pass
    return "unknown"


def compute_config_hash(config: dict) -> str:
    """
    Compute SHA256 hash of training configuration.

    Args:
        config: Configuration dictionary

    Returns:
        64-character hex SHA256 hash
    """
    # Sort keys for deterministic hashing
    config_json = json.dumps(config, sort_keys=True, default=str)
    return hashlib.sha256(config_json.encode()).hexdigest()


def create_audit_entry(
    run_id: str,
    model: str,
    val_wer: float,
    test_wer: float,
    config: dict,
    justification: str,
) -> dict:
    """
    Create test audit log entry.

    Args:
        run_id: Unique run identifier (timestamp)
        model: Model name (e.g., whisper-base.en)
        val_wer: Validation WER that justified test evaluation
        test_wer: Final test WER
        config: Training configuration
        justification: Reason for test evaluation

    Returns:
        Dictionary with audit entry fields
    """
    return {
        "run_id": run_id,
        "model": model,
        "test_run_timestamp": datetime.now(UTC).isoformat(),
        "git_commit_sha": get_git_commit_sha(),
        "config_hash": compute_config_hash(config),
        "val_wer": val_wer,
        "test_wer": test_wer,
        "justification": justification,
    }


def check_test_contamination(
    audit_log_path: str | Path,
    config_hash: str,
) -> tuple[bool, list[dict]]:
    """
    Check if configuration has already been evaluated on test set.

    Args:
        audit_log_path: Path to test_audit_log.csv
        config_hash: Hash of current configuration

    Returns:
        Tuple of (is_contaminated, previous_entries)
        where previous_entries are rows with matching config_hash
    """
    audit_log_path = Path(audit_log_path)

    if not audit_log_path.exists():
        return False, []

    df = pd.read_csv(audit_log_path)

    if "config_hash" not in df.columns:
        return False, []

    matches = df[df["config_hash"] == config_hash]

    if len(matches) > 0:
        return True, matches.to_dict("records")

    return False, []


def append_test_audit_log(
    audit_log_path: str | Path,
    entry: dict,
) -> None:
    """
    Append entry to test audit log.

    Args:
        audit_log_path: Path to test_audit_log.csv
        entry: Audit entry dictionary
    """
    audit_log_path = Path(audit_log_path)

    # Create or append
    if audit_log_path.exists():
        df = pd.read_csv(audit_log_path)
        new_row = pd.DataFrame([entry])
        df = pd.concat([df, new_row], ignore_index=True)
    else:
        df = pd.DataFrame([entry])

    # Ensure columns exist
    for col in AUDIT_LOG_COLUMNS:
        if col not in df.columns:
            df[col] = ""

    # Save with consistent column order
    df[AUDIT_LOG_COLUMNS].to_csv(audit_log_path, index=False)


def enforce_test_policy(
    audit_log_path: str | Path,
    config: dict,
    verbose: bool = True,
) -> bool:
    """
    Enforce single-shot test policy.

    Checks if configuration has been tested before and warns user.
    Does NOT block - just warns and logs.

    Args:
        audit_log_path: Path to test_audit_log.csv
        config: Training configuration
        verbose: Print warnings

    Returns:
        True if this is first test for this config, False if repeat
    """
    config_hash = compute_config_hash(config)
    is_contaminated, previous = check_test_contamination(audit_log_path, config_hash)

    if is_contaminated:
        if verbose:
            print("\n" + "=" * 60)
            print("WARNING: TEST SET POLICY VIOLATION DETECTED")
            print("=" * 60)
            print("This configuration has been evaluated on test set before!")
            print(f"Config hash: {config_hash[:16]}...")
            print(f"Previous evaluations: {len(previous)}")
            for prev in previous:
                print(
                    f"  - {prev.get('test_run_timestamp', 'unknown')}: "
                    f"WER={prev.get('test_wer', 'N/A')}"
                )
            print("\nThis evaluation will be logged but results may be contaminated.")
            print("=" * 60 + "\n")
        return False

    return True


# --- Stage 3 log -----------------------------------------------------------------------

# 19 columns, in this order (S3-M0 T5). The log file is committed header-only, so a review
# of the columns can happen before any row exists.
STAGE3_AUDIT_COLUMNS: list[str] = [
    "run_id",
    "model",
    "test_run_timestamp",
    "git_commit_sha",
    "config_hash",
    "val_wer",
    "test_wer",
    "justification",
    "base_model",
    "adapter_sha256",
    "runtime",
    "beam_size",
    "temperature",
    "textnorm",
    "test_set",
    "manifest_sha256",
    "n_clips",
    "milestone",
    "results_dir",
]

# "Same model" means these two columns match. Decoding is deliberately not part of the key:
# a second run with another beam size is still a second look at the frozen test set.
_STAGE3_KEY = ("test_set", "adapter_sha256")
_SHA256_RE = re.compile(r"[0-9a-f]{64}")


class FrozenTestError(Exception):
    """The frozen test set must not be run again, or the log is not safe to append to.

    Derives from Exception directly: main() already maps ValueError and RuntimeError to
    other exit codes, and a refusal must not be caught by those handlers.
    """


def stage3_config_hash(
    base_model: str,
    adapter_sha256: str,
    runtime: str,
    beam_size: int,
    temperature: float,
    textnorm: str,
    test_set: str,
    manifest_sha256: str,
) -> str:
    """SHA256 over the run's identity. No path goes in, so the hash survives a move."""
    payload = {
        "base_model": base_model,
        "adapter_sha256": adapter_sha256,
        "runtime": runtime,
        # Coerced so that 0 and 0.0 (or 1 and 1.0) describe the same decoding.
        "beam_size": int(beam_size),
        "temperature": float(temperature),
        "textnorm": textnorm,
        "test_set": test_set,
        "manifest_sha256": manifest_sha256,
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def _read_stage3_rows(log_path: Path) -> list[dict[str, str]]:
    """Read the log rows, refusing a file whose header is not the Stage 3 column list."""
    with log_path.open(newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader, None)
        if header != STAGE3_AUDIT_COLUMNS:
            raise FrozenTestError(
                f"{log_path} has a header that differs from the Stage 3 column list"
            )
        rows = []
        for row in reader:
            # A short or long row cannot be matched against the key reliably; refuse
            # instead of guessing (and instead of a KeyError further down).
            if len(row) != len(STAGE3_AUDIT_COLUMNS):
                raise FrozenTestError(
                    f"{log_path} line {reader.line_num} has {len(row)} fields, "
                    f"expected {len(STAGE3_AUDIT_COLUMNS)}"
                )
            rows.append(dict(zip(STAGE3_AUDIT_COLUMNS, row, strict=True)))
        return rows


def _check_key(log_path: Path, test_set: str, adapter_sha256: str) -> None:
    """Refuse a malformed key or a missing log. The committed file is the log: no auto-create."""
    # Strict on purpose: a key that is not canonical could dodge the equality match.
    if not test_set:
        raise FrozenTestError("test_set is empty")
    if not _SHA256_RE.fullmatch(adapter_sha256):
        raise FrozenTestError("adapter_sha256 must be 64 lowercase hex characters")
    if not log_path.exists():
        raise FrozenTestError(f"audit log {log_path} does not exist")


def assert_test_not_run(log_path: str | Path, test_set: str, adapter_sha256: str) -> None:
    """Raise FrozenTestError if the log already has a row for this test set and adapter.

    A missing log is refused. There is no argument, flag or environment variable that
    skips this check.
    """
    log_path = Path(log_path)
    _check_key(log_path, test_set, adapter_sha256)
    key = {"test_set": test_set, "adapter_sha256": adapter_sha256}
    for row in _read_stage3_rows(log_path):
        if all(row[k] == key[k] for k in _STAGE3_KEY):
            raise FrozenTestError(
                f"{test_set} was already run for adapter {adapter_sha256[:16]}... "
                f"(run_id {row['run_id']})"
            )


def append_stage3_audit_row(log_path: str | Path, entry: dict) -> None:
    """Append one row to the Stage 3 log after the guard has passed.

    The file is opened in append mode and only the new line is written, so earlier bytes
    stay as they were (pandas would rewrite the whole file and may reformat values).
    """
    log_path = Path(log_path)
    if set(entry) != set(STAGE3_AUDIT_COLUMNS):
        raise FrozenTestError("audit entry does not have exactly the Stage 3 columns")

    assert_test_not_run(log_path, str(entry["test_set"]), str(entry["adapter_sha256"]))

    line_buf = io.StringIO()
    csv.writer(line_buf, lineterminator="\n").writerow([entry[c] for c in STAGE3_AUDIT_COLUMNS])

    if not log_path.read_bytes().endswith(b"\n"):
        # Appending would glue the new row onto the last line and change an earlier one.
        raise FrozenTestError(f"{log_path} does not end with a newline")

    with log_path.open("a", encoding="utf-8", newline="") as f:
        f.write(line_buf.getvalue())
