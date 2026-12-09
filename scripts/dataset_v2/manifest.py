"""Dataset v2 manifest builder, split rule and check (S3-M1 T6).

``build`` turns the recording sessions under ``--audio_root`` (``session.json`` + ``takes.csv``
+ one WAV per kept take) and the sheets they were recorded from into the Dataset v2 manifest,
decides which sessions are train, val and test, and writes text-free records to
``--results_dir``. ``check`` re-validates a manifest against the audio. ``build`` ends by running
``check``, so the two can never disagree about the schema: both go through ``MANIFEST_COLUMNS``
and ``evaluate``.

Decisions here cannot be undone once they run on real data, so they are spelled out:

* **The transcript comes from the sheet, not from the prompt list** (author, 2026-12-07). The
  author read the sheet while recording; a later edit to the prompt list must not rewrite what
  was said. ``session.json`` stores the sha256 of its sheet's bytes, so ``build`` finds the sheet
  under ``--sheets_dir`` by that hash. A sheet that was edited no longer matches and ``build``
  refuses, instead of guessing which version was read aloud.
* **The split is by recording session, and the rule is a hash, not a choice.** Sessions are
  sorted by the hex sha256 of their id and ``--first_batch`` (default 3,1,1) takes train, val,
  test from the start of that sorted list. Nobody picks which session is the test set, so the
  test set cannot be chosen after hearing the audio. The result is written to
  ``split_assignment.json``; from then on that file is the only authority. A session it does
  not list goes to train, and a listed session never changes split.
* **The frozen test list holds only ``file_name`` and ``audio_sha256``**, and only the run that
  writes the assignment writes it. A transcript hash or pair hash beside the audio hash would let
  someone confirm a guessed short transcript, and the prompts are short. Writing it again on
  a later run could replace the frozen set, so an assignment without its frozen list, or a frozen
  list without its assignment, is refused.
* **Nothing written to ``--results_dir`` carries text or a text hash.** ``results/`` is
  committed; the prompt texts are the author's. The manifest, which has the text, is a
  text-bearing file and is refused unless it is outside the working tree or git-ignored
  (``paths.check_text_output``). The summary and report hold counts and minutes only, and a
  value read from a file is never printed or used as a key before it is validated, because a
  cell could hold text.
* **A rebuild may not change what was already built.** When ``--out_manifest`` exists, a row that
  would disappear or change its transcript hash, audio hash or split stops the build.
* **A failed build writes nothing.** Everything is validated in memory first; the manifest is
  then written to a temporary file and renamed into place, then the files of ``--results_dir``.

The session files are parsed here on purpose, not through the recorder package: the recorder
needs the ``serving`` extra and this module must run without it.
"""

import argparse
import csv
import hashlib
import json
import math
import os
import sys
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd  # type: ignore[import-untyped]
import soundfile as sf  # type: ignore[import-untyped]
from dataset_versioning.hashing import (
    compute_audio_sha256,
    compute_pair_sha256,
    compute_transcript_sha256,
)
from dataset_versioning.reporting import MANIFEST_COLUMNS as V1_COLUMNS
from dataset_versioning.splitting import assign_duration_bins

from .exclusions import EXCLUDED_FILE, ExclusionError, read_excluded
from .paths import check_text_output
from .prompts import LAYERS, PASSAGE_MIN_WORDS, layer_for, word_count

try:
    # The strings pandas.read_csv turns into missing values by default. fine_tuning/data.py
    # reads the manifest that way, so a transcript equal to one of them would silently become NaN.
    from pandas._libs.parsers import STR_NA_VALUES as _PANDAS_NA  # type: ignore[import-untyped]
except ImportError:  # pragma: no cover - private name moved; fall back to the pandas 3.0 list
    _PANDAS_NA = {
        "",
        "#N/A",
        "#N/A N/A",
        "#NA",
        "-1.#IND",
        "-1.#QNAN",
        "-NaN",
        "-nan",
        "1.#IND",
        "1.#QNAN",
        "<NA>",
        "N/A",
        "NA",
        "NULL",
        "NaN",
        "None",
        "n/a",
        "nan",
        "null",
    }
NA_VALUES = frozenset(_PANDAS_NA)

# Every Dataset v1 column, in v1 order, then the columns Dataset v2 adds. fine_tuning/data.py
# reads the v1 names unchanged; localize reads audio_relpath and the hashes.
ADDED_COLUMNS = [
    "audio_relpath",
    "session_id",
    "prompt_id",
    "length_layer",
    "word_count_v2",
    "word_bucket",
    "environment",
    "sample_rate",
]
MANIFEST_COLUMNS = [*V1_COLUMNS, *ADDED_COLUMNS]

SPLITS = ("train", "val", "test")
WORD_BUCKETS = ("1-3", "4-7", "8-12", "13+")
FROZEN_COLUMNS = ["file_name", "audio_sha256"]
MAX_DURATION_S = 30.0
# Same edges and labels as the Dataset v1 pipeline (its CLI passes floats after the first 0), so
# "(1.0, 3]" means the same in both manifests.
_BIN_EDGES = [0, 1.0, 3.0, 10.0, 30.0, float("inf")]

# Files the recorder (T5) and plan-sessions (T3) write; only these columns are read.
_TAKES_REQUIRED = ["prompt_id", "start_ms", "decision"]
_SESSION_REQUIRED = ["session_id", "status", "device", "environment", "sample_rate", "sheet_sha256"]
_SHEET_REQUIRED = ["prompt_id", "text", "length_layer"]

ASSIGNMENT_FILE = "split_assignment.json"
FROZEN_FILE = "test_set_v2_frozen.csv"
SUMMARY_FILE = "dataset_v2_summary.json"
REPORT_FILE = "dataset_v2_report.md"

Row = dict[str, str]


class BuildError(Exception):
    """A reason ``build`` refuses to go on. The message never contains prompt text."""


def word_bucket(count: int) -> str:
    """Bucket of a word count (the buckets of the spec's evaluation tables)."""
    if count < 1:
        raise ValueError("word count must be at least 1")
    if count <= 3:
        return "1-3"
    if count <= 7:
        return "4-7"
    if count <= 12:
        return "8-12"
    return "13+"


def session_hash(session_id: str) -> str:
    """The sort key of the split rule: hex sha256 of the session id."""
    return hashlib.sha256(session_id.encode("utf-8")).hexdigest()


def _bad_cells(row: dict[Any, Any]) -> bool:
    """True when a csv.DictReader row had too few cells (None value) or too many (None key)."""
    return None in row or None in row.values()


# ---------------------------------------------------------------------------
# Check (shared by `check` and by `build`, which validates before writing anything)
# ---------------------------------------------------------------------------


@dataclass
class Evaluation:
    """Outcome of validating manifest rows against the audio; ``errors`` empty means exit 0."""

    errors: list[str] = field(default_factory=list)
    rows_checked: int = 0
    missing: int = 0
    mismatched: int = 0
    rows_per_split: dict[str, int] = field(default_factory=lambda: dict.fromkeys(SPLITS, 0))
    frozen_test_matches: bool | None = None


def read_frozen(path: Path) -> tuple[set[tuple[str, str]] | None, str | None]:
    """Read a frozen test list as a set of (file_name, audio_sha256); or (None, why not)."""
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames != FROZEN_COLUMNS:
                return None, "the frozen list must have exactly the columns file_name, audio_sha256"
            pairs: set[tuple[str, str]] = set()
            for row in reader:
                if _bad_cells(row):
                    return None, "the frozen list has a row with the wrong number of cells"
                pairs.add((row["file_name"], row["audio_sha256"]))
            return pairs, None
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        return None, f"cannot read the frozen list: {type(exc).__name__}"


def evaluate(
    columns: list[str],
    rows: list[dict[str, Any]],
    audio_root: Path,
    frozen: set[tuple[str, str]] | None = None,
    frozen_error: str | None = None,
) -> Evaluation:
    """Apply every exit-1 rule of ``check`` to ``rows`` (string cells, as read from the CSV).

    Messages name rows by number and columns by name, never by cell value: a cell of a damaged
    manifest could be anything, including prompt text.
    """
    ev = Evaluation()
    if frozen_error:
        ev.errors.append(frozen_error)
        ev.frozen_test_matches = False

    unknown = [c for c in columns if c not in MANIFEST_COLUMNS]
    absent = [c for c in MANIFEST_COLUMNS if c not in columns]
    if unknown or absent or len(set(columns)) != len(columns):
        # Without the right columns no row can be read, so stop here. Only known column names
        # are printed; an unknown header could itself be text.
        ev.errors.append(
            f"columns differ from the manifest schema: missing {absent}, "
            f"{len(unknown)} unknown"
            + (", duplicated names" if len(set(columns)) != len(columns) else "")
        )
        if frozen is not None and ev.frozen_test_matches is None:
            ev.frozen_test_matches = False
        return ev

    ev.rows_checked = len(rows)
    root = audio_root.resolve()
    good_rows: list[dict[str, str]] = []
    for i, row in enumerate(rows, start=1):
        if _bad_cells(row):
            ev.errors.append(f"row {i} has the wrong number of cells")
            continue
        good_rows.append(row)
    for name in ("file_name", "prompt_id", "audio_sha256"):
        counts = Counter(r[name] for r in good_rows)
        n_dupes = sum(1 for n in counts.values() if n > 1)
        if n_dupes:
            ev.errors.append(f"{n_dupes} {name} value(s) appear in more than one row")

    sessions_splits: dict[str, set[str]] = {}
    for i, row in enumerate(rows, start=1):
        if _bad_cells(row):
            continue
        label = f"row {i}"
        split = row["split"]
        if split in SPLITS:
            ev.rows_per_split[split] += 1
        else:
            ev.errors.append(f"{label}: split is not train, val or test")
        sessions_splits.setdefault(row["session_id"], set()).add(split)

        if row["length_layer"] not in LAYERS:
            ev.errors.append(f"{label}: length_layer is not one of the five layers")
        if row["transcript_raw"] in NA_VALUES:
            ev.errors.append(f"{label}: transcript is a string pandas reads as missing")
        elif word_count(row["transcript_raw"]) == 0:
            ev.errors.append(f"{label}: transcript has no words after textnorm_v2")
        try:
            duration = float(row["duration_sec"])
        except ValueError:
            duration = math.nan
        if not duration <= MAX_DURATION_S:  # NaN fails this too
            ev.errors.append(f"{label}: duration_sec is not a number up to 30 s")
        if row["audio_relpath"] != f"{row['session_id']}/{row['file_name']}":
            ev.errors.append(f"{label}: audio_relpath is not session_id/file_name")

        # A relative path that leaves the audio root is refused, not followed.
        path = (root / row["audio_relpath"]).resolve()
        if root not in path.parents or not path.is_file():
            ev.missing += 1
            ev.errors.append(f"{label}: audio file missing under the audio root")
            continue
        actual = compute_audio_sha256(path)
        transcript_sha = compute_transcript_sha256(row["transcript_raw"])
        expected_pair = compute_pair_sha256(actual, transcript_sha) if actual else None
        # One mismatched row, however many of its three hashes are wrong.
        if (
            actual != row["audio_sha256"]
            or transcript_sha != row["transcript_sha256"]
            or expected_pair != row["pair_sha256"]
        ):
            ev.mismatched += 1
            ev.errors.append(f"{label}: hashes do not match the audio and transcript")
        try:
            rate = sf.info(str(path)).samplerate
        except (RuntimeError, OSError):
            ev.errors.append(f"{label}: audio file is not readable audio")
        else:
            if str(rate) != row["sample_rate"]:
                ev.errors.append(f"{label}: sample_rate differs from the WAV header")

    for splits in sessions_splits.values():
        if len(splits) > 1:
            ev.errors.append("a session is in more than one split")
            break

    if frozen is not None:
        test_rows = {(r["file_name"], r["audio_sha256"]) for r in good_rows if r["split"] == "test"}
        n_test = sum(1 for r in good_rows if r["split"] == "test")
        ev.frozen_test_matches = test_rows == frozen and n_test == len(frozen)
        if not ev.frozen_test_matches:
            ev.errors.append("test rows differ from the frozen list")
    return ev


def read_manifest(path: Path) -> tuple[list[str], list[dict[str, Any]]]:
    """Read a manifest with every cell as text, so "nan" or "None" in a transcript survives.

    A row with too few cells has None values and one with too many has a None key; callers must
    test ``_bad_cells`` before using a row.
    """
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        columns = list(reader.fieldnames or [])
        return columns, [dict(r) for r in reader]


def file_sha256(path: Path) -> str:
    """sha256 of a whole file."""
    sha = compute_audio_sha256(path)
    if sha is None:
        raise OSError(f"cannot read {path.name}")
    return sha


def run_check(
    manifest: Path, audio_root: Path, frozen_path: Path | None, report_out: Path | None
) -> int:
    """Validate ``manifest``; print each error, write the report, return the exit code.

    The report is written on every exit, also after an unexpected error, so a report from an
    earlier green run can never be mistaken for this run's.
    """
    frozen: set[tuple[str, str]] | None = None
    frozen_error: str | None = None
    if frozen_path is not None:
        frozen, frozen_error = read_frozen(frozen_path)
    manifest_sha = ""
    try:
        columns, rows = read_manifest(manifest)
        manifest_sha = file_sha256(manifest)
        ev = evaluate(columns, rows, audio_root, frozen, frozen_error)
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        ev = Evaluation(errors=[f"cannot read the manifest: {type(exc).__name__}"])
    except Exception as exc:  # noqa: BLE001 - any failure must still replace the old report
        ev = Evaluation(errors=[f"check failed unexpectedly: {type(exc).__name__}"])
    if frozen_path is not None and ev.errors and ev.frozen_test_matches is None:
        ev.frozen_test_matches = False
    for error in ev.errors:
        print(error, file=sys.stderr)
    exit_code = 1 if ev.errors else 0
    if report_out is not None:
        report = {
            "exit_code": exit_code,
            "manifest_sha256": manifest_sha,
            "rows_checked": ev.rows_checked,
            "missing": ev.missing,
            "mismatched": ev.mismatched,
            "rows_per_split": ev.rows_per_split,
            "frozen_test_matches": ev.frozen_test_matches if frozen_path is not None else None,
        }
        try:
            report_out.parent.mkdir(parents=True, exist_ok=True)
            report_out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        except OSError as exc:
            print(f"cannot write the report: {type(exc).__name__}", file=sys.stderr)
            exit_code = 1
    print("OK" if exit_code == 0 else f"{len(ev.errors)} problem(s)")
    return exit_code


def cmd_check(args: argparse.Namespace) -> int:
    """``check``: manifest + audio root -> exit code and an optional report JSON."""
    return run_check(
        Path(args.manifest),
        Path(args.audio_root),
        Path(args.frozen) if args.frozen else None,
        Path(args.report_out) if args.report_out else None,
    )


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------


def parse_first_batch(value: str) -> tuple[int, int, int]:
    """``--first_batch`` "3,1,1" -> (train, val, test) counts; each at least 1."""
    try:
        parts = [int(x) for x in value.split(",")]
    except ValueError:
        parts = []
    if len(parts) != 3 or min(parts, default=0) < 1:
        raise BuildError("--first_batch needs three whole numbers of at least 1, e.g. 3,1,1")
    return parts[0], parts[1], parts[2]


def _read_csv(path: Path, required: list[str]) -> list[Row]:
    """Read a CSV the author's tools wrote (utf-8-sig tolerates a BOM from a spreadsheet)."""
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            missing = [c for c in required if c not in (reader.fieldnames or [])]
            if missing:
                raise BuildError(f"{path.name} lacks columns: {', '.join(missing)}")
            rows = []
            for i, row in enumerate(reader, start=1):
                if _bad_cells(row):
                    raise BuildError(f"{path.name} row {i} has the wrong number of cells")
                rows.append(dict(row))
            return rows
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        raise BuildError(f"cannot read {path.name}: {type(exc).__name__}") from exc


def load_sheets(sheets_dir: Path) -> dict[str, Path]:
    """Map the sha256 of each ``*.csv`` under ``sheets_dir`` to its path (bytes, as T5 hashes)."""
    if not sheets_dir.is_dir():
        raise BuildError("--sheets_dir is not a directory")
    out: dict[str, Path] = {}
    for path in sorted(sheets_dir.glob("*.csv")):
        out[hashlib.sha256(path.read_bytes()).hexdigest()] = path
    return out


def read_sheet_rows(path: Path) -> dict[str, Row]:
    """Parse one sheet into prompt_id -> row, refusing any row that breaks T1's layer rules.

    The layer comes from the sheet, so it is checked here: a ``length_layer`` that is not one of
    the five, or that does not fit the row's word count, would otherwise be copied into the
    manifest and later used as a key in a file that goes to ``results/``.
    """
    rows: dict[str, Row] = {}
    for i, row in enumerate(_read_csv(path, _SHEET_REQUIRED), start=1):
        label = f"{path.name} row {i}"
        if row["prompt_id"] in rows:
            raise BuildError(f"{label}: prompt_id appears twice in the sheet")
        layer = row["length_layer"]
        if layer not in LAYERS:
            raise BuildError(f"{label}: length_layer is not one of the five layers")
        count = word_count(row["text"])
        kind = "passage" if layer == "passage" else "sentence"
        if count < 1 or layer_for(count, kind) != layer:
            raise BuildError(f"{label}: length_layer does not match the word count")
        if kind == "passage" and count < PASSAGE_MIN_WORDS:
            raise BuildError(f"{label}: a passage needs at least {PASSAGE_MIN_WORDS} words")
        rows[row["prompt_id"]] = row
    return rows


@dataclass
class Session:
    """One session directory: its ``session.json`` and the ``keep`` rows of its ``takes.csv``."""

    session_id: str
    meta: dict[str, Any]
    kept: list[Row]


def scan_sessions(audio_root: Path) -> list[Session]:
    """Read every ``<audio_root>/<id>/session.json``; refuse if any session is still open.

    A directory without ``session.json`` is not a session (the recorder writes that file last),
    and ``.recorder.lock`` is a file, so neither is read. An open session can still gain takes,
    so building from it would freeze a split that later changes (T5).
    """
    if not audio_root.is_dir():
        raise BuildError("--audio_root is not a directory")
    sessions: list[Session] = []
    for directory in sorted(audio_root.iterdir()):
        meta_path = directory / "session.json"
        if not directory.is_dir() or not meta_path.is_file():
            continue
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise BuildError(f"cannot read {directory.name}/session.json: {exc}") from exc
        if not isinstance(meta, dict):
            raise BuildError(f"{directory.name}/session.json is not an object")
        missing = [k for k in _SESSION_REQUIRED if k not in meta]
        if missing:
            raise BuildError(f"{directory.name}/session.json lacks {', '.join(missing)}")
        if meta["session_id"] != directory.name:
            raise BuildError(f"{directory.name}/session.json names a different session_id")
        if meta["status"] == "open":
            raise BuildError(f"session {directory.name} is open; end or close it first")
        if meta["status"] != "ended":
            raise BuildError(f"session {directory.name} has an unknown status")
        takes = _read_csv(directory / "takes.csv", _TAKES_REQUIRED)
        kept = [t for t in takes if t["decision"] == "keep"]
        sessions.append(Session(directory.name, meta, kept))
    return sessions


def assign_splits(
    session_ids: list[str], first_batch: tuple[int, int, int], existing: dict[str, str] | None
) -> dict[str, str]:
    """Map every session id to a split.

    No assignment file: the sessions are sorted by ``session_hash`` ascending and the first
    ``train`` go to train, the next ``val`` to val, the last ``test`` to test. The count must
    be exactly the sum of ``first_batch``: with more sessions "the last" would be ambiguous,
    and a wrong guess here would freeze the wrong test set.

    With an assignment file, listed sessions keep their split and any other goes to train. The
    file must name at least one val and one test session, and every session it names must have
    a kept take here, so a test session cannot vanish or be an empty shell.
    """
    if existing is not None:
        unknown = [s for s in existing if s not in session_ids]
        if unknown:
            raise BuildError(f"the assignment names {len(unknown)} session(s) with no kept take")
        for needed in ("val", "test"):
            if needed not in existing.values():
                raise BuildError(f"the assignment names no {needed} session")
        return {s: existing.get(s, "train") for s in sorted(session_ids)}
    n_train, n_val, n_test = first_batch
    if len(session_ids) != n_train + n_val + n_test:
        raise BuildError(
            f"{len(session_ids)} sessions with kept takes, but --first_batch needs exactly "
            f"{n_train + n_val + n_test}"
        )
    ordered = sorted(session_ids, key=session_hash)
    labels = ["train"] * n_train + ["val"] * n_val + ["test"] * n_test
    return dict(zip(ordered, labels, strict=True))


def read_assignment(path: Path) -> dict[str, str]:
    """Read ``split_assignment.json`` (session id -> split) and check its values."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise BuildError(f"cannot read {path.name}: {type(exc).__name__}") from exc
    if not isinstance(data, dict) or any(v not in SPLITS for v in data.values()):
        raise BuildError(f"{path.name} must map session ids to train, val or test")
    return {str(k): str(v) for k, v in data.items()}


def build_rows(
    audio_root: Path,
    sessions: list[Session],
    sheets: dict[str, dict[str, Row]],
    splits: dict[str, str],
) -> list[Row]:
    """One manifest row per kept take, sessions in id order, takes in ``takes.csv`` order.

    ``sheets`` maps session id to that session's sheet rows (by prompt_id).
    """
    rows: list[Row] = []
    for session in sorted(sessions, key=lambda s: s.session_id):
        sheet = sheets[session.session_id]
        for n, take in enumerate(session.kept, start=1):
            where = f"session {session.session_id}, kept take {n}"
            prompt = sheet.get(take["prompt_id"])
            if prompt is None:
                raise BuildError(f"{where}: its prompt_id is not in the session's sheet")
            try:
                start_ms = int(float(take["start_ms"]))
                sample_rate = int(session.meta["sample_rate"])
            except (ValueError, TypeError, OverflowError) as exc:
                raise BuildError(f"{where}: start_ms or sample_rate is not a number") from exc
            file_name = f"{session.session_id}_{take['prompt_id']}.wav"
            relpath = f"{session.session_id}/{file_name}"
            path = audio_root / relpath
            audio_sha = compute_audio_sha256(path)
            if audio_sha is None:
                raise BuildError(f"{where}: its WAV is missing or unreadable")
            try:
                info = sf.info(str(path))
            except (RuntimeError, OSError) as exc:
                raise BuildError(f"{where}: its WAV is not readable audio") from exc
            if info.samplerate != sample_rate:
                raise BuildError(f"{where}: the WAV sample rate differs from session.json")
            duration = round(float(info.duration), 3)
            text = prompt["text"]
            transcript_sha = compute_transcript_sha256(text)
            count = word_count(text)
            if count < 1:
                raise BuildError(f"{where}: its prompt has no words after textnorm_v2")
            rows.append(
                {
                    "dataset_version": "v2",
                    "file_name": file_name,
                    "source": "s3_recording",
                    "manifest_row_index": str(len(rows)),
                    "audio_path_resolved": str(path.resolve()),
                    "duration_sec": repr(duration),
                    "duration_bin": "",  # filled in below, in one call, from the v1 helper
                    "transcript_raw": text,
                    "transcript_len_chars": str(len(text)),
                    "transcript_len_words": str(len(text.split())),
                    "timestamp_ms": str(start_ms),
                    "recording_device": str(session.meta["device"]),
                    "audio_sha256": audio_sha,
                    "transcript_sha256": transcript_sha,
                    "pair_sha256": compute_pair_sha256(audio_sha, transcript_sha),
                    "split": splits[session.session_id],
                    "duplicate_audio_flag": "False",
                    "audio_relpath": relpath,
                    "session_id": session.session_id,
                    "prompt_id": take["prompt_id"],
                    "length_layer": prompt["length_layer"],
                    "word_count_v2": str(count),
                    "word_bucket": word_bucket(count),
                    "environment": str(session.meta["environment"]),
                    "sample_rate": str(sample_rate),
                }
            )
    if rows:
        frame = assign_duration_bins(
            pd.DataFrame({"duration_sec": [float(r["duration_sec"]) for r in rows]}), _BIN_EDGES
        )
        for row, label in zip(rows, frame["duration_bin"], strict=True):
            row["duration_bin"] = str(label)
    return rows


def guard_existing_manifest(path: Path, rows: list[Row]) -> None:
    """Refuse a rebuild that would drop a built row or change its transcript, audio or split.

    The manifest is what training and the frozen test were built on; a rebuild after a sheet or
    audio edit must not quietly replace it.
    """
    try:
        _, old_rows = read_manifest(path)
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        raise BuildError(f"the existing manifest is unreadable: {type(exc).__name__}") from exc
    new_by_file = {r["file_name"]: r for r in rows}
    for i, old in enumerate(old_rows, start=1):
        if _bad_cells(old):
            raise BuildError(f"the existing manifest row {i} has the wrong number of cells")
        new = new_by_file.get(old.get("file_name", ""))
        if new is None:
            raise BuildError(f"the existing manifest row {i} would disappear")
        for column in ("transcript_sha256", "audio_sha256", "split"):
            if old.get(column) != new[column]:
                raise BuildError(f"the existing manifest row {i} would change its {column}")


def write_csv(path: Path, columns: list[str], rows: Iterable[dict[str, Any]]) -> None:
    """Write rows with a fixed column order and "\\n" line ends, so the bytes are repeatable."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def summarize(rows: list[Row], manifest_sha256: str, excluded_rows: int = 0) -> dict[str, Any]:
    """The text-free summary: counts and minutes, never a transcript or a hash of one.

    Every key comes from a fixed list: layers were validated against ``LAYERS`` before this.
    """
    minutes = dict.fromkeys(SPLITS, 0.0)
    per_split = dict.fromkeys(SPLITS, 0)
    per_bucket = {s: dict.fromkeys(WORD_BUCKETS, 0) for s in SPLITS}
    per_layer = dict.fromkeys(LAYERS, 0)
    sessions: dict[str, set[str]] = {s: set() for s in SPLITS}
    for r in rows:
        s = r["split"]
        per_split[s] += 1
        minutes[s] += float(r["duration_sec"]) / 60
        per_bucket[s][r["word_bucket"]] += 1
        per_layer[r["length_layer"]] += 1
        sessions[s].add(r["session_id"])
    return {
        "manifest_sha256": manifest_sha256,
        "total_rows": len(rows),
        "total_minutes": round(sum(minutes.values()), 3),
        "rows_per_split": per_split,
        "minutes_per_split": {s: round(m, 3) for s, m in minutes.items()},
        "rows_per_split_bucket": per_bucket,
        "rows_per_layer": per_layer,
        "sessions_per_split": {s: len(v) for s, v in sessions.items()},
        # Kept takes left out by T15's exclusion list (T14).
        "excluded_rows": excluded_rows,
    }


def _table(header: list[str], body: list[list[str]]) -> list[str]:
    """A Markdown table with padded cells, so mdformat leaves it as written."""
    widths = [max(len(c) for c in col) for col in zip(header, *body, strict=True)]

    def line(cells: list[str]) -> str:
        return "| " + " | ".join(c.ljust(w) for c, w in zip(cells, widths, strict=True)) + " |"

    return [line(header), "| " + " | ".join("-" * w for w in widths) + " |"] + [
        line(r) for r in body
    ]


def render_report(summary: dict[str, Any]) -> str:
    """The Markdown report: the same numbers as the summary, nothing else."""
    s = summary
    lines = ["# Dataset v2 report", ""]
    lines += [f"Manifest sha256: `{s['manifest_sha256']}`", ""]
    lines += [f"Total: {s['total_rows']} clips, {s['total_minutes']} minutes.", ""]
    lines += [f"Kept takes excluded after the quality scan: {s['excluded_rows']}.", ""]
    lines += ["## Per split", ""]
    lines += _table(
        ["split", "sessions", "clips", "minutes"],
        [
            [
                sp,
                str(s["sessions_per_split"][sp]),
                str(s["rows_per_split"][sp]),
                str(s["minutes_per_split"][sp]),
            ]
            for sp in SPLITS
        ],
    )
    lines += ["", "## Clips per split and word bucket", ""]
    lines += _table(
        ["split", *WORD_BUCKETS],
        [[sp, *(str(s["rows_per_split_bucket"][sp][b]) for b in WORD_BUCKETS)] for sp in SPLITS],
    )
    lines += ["", "## Clips per length layer", ""]
    lines += _table(
        ["layer", "clips"], [[layer, str(n)] for layer, n in s["rows_per_layer"].items()]
    )
    return "\n".join(lines) + "\n"


def read_exclusions(results_dir: Path, audio_root: Path) -> set[tuple[str, str]]:
    """The excluded takes (T14), refusing a list that has gone missing since the last build.

    Why the second check: the list is read from ``--results_dir``, and a mistyped or emptied
    directory would otherwise put excluded takes back into train or val without a word.
    """
    try:
        excluded = read_excluded(results_dir, audio_root)
    except ExclusionError as exc:
        raise BuildError(str(exc)) from exc
    summary_path = results_dir / SUMMARY_FILE
    if not (results_dir / EXCLUDED_FILE).is_file() and summary_path.is_file():
        try:
            previous = json.loads(summary_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise BuildError(f"cannot read {SUMMARY_FILE}: {type(exc).__name__}") from exc
        if isinstance(previous, dict) and int(previous.get("excluded_rows", 0)) > 0:
            raise BuildError(
                f"{EXCLUDED_FILE} is missing, but the last build excluded "
                f"{previous['excluded_rows']} take(s); is --results_dir right?"
            )
    return excluded


def _plan_build(args: argparse.Namespace) -> tuple[list[Row], dict[str, str], bool, int]:
    """Everything ``build`` decides, in memory; raises BuildError. Writes nothing.

    Returns the rows, the session -> split map, whether this run writes the assignment (and
    with it the frozen list), and how many kept takes the exclusion list left out.
    """
    manifest_path = Path(args.out_manifest)
    results_dir = Path(args.results_dir)
    assignment_path = results_dir / ASSIGNMENT_FILE
    frozen_path = results_dir / FROZEN_FILE
    audio_root = Path(args.audio_root)

    first_batch = parse_first_batch(args.first_batch)
    has_assignment, has_frozen = assignment_path.is_file(), frozen_path.is_file()
    if has_assignment != has_frozen:
        # The frozen list is written only together with the assignment; one without the other
        # means a half-finished or tampered state, and a rebuild must not paper over it.
        raise BuildError(
            "the assignment file and the frozen list must exist together or not at all"
        )
    excluded = read_exclusions(results_dir, audio_root)
    sessions = scan_sessions(audio_root)
    for session in sessions:
        session.kept = [
            t for t in session.kept if (session.session_id, t["prompt_id"]) not in excluded
        ]
    # A session whose every kept take is excluded has nothing to build, like one with none.
    sessions = [s for s in sessions if s.kept]
    by_sha = load_sheets(Path(args.sheets_dir))
    sheets: dict[str, dict[str, Row]] = {}
    parsed: dict[str, dict[str, Row]] = {}
    for session in sessions:
        sha = str(session.meta["sheet_sha256"])
        if sha not in by_sha:
            raise BuildError(f"no sheet under --sheets_dir matches session {session.session_id}")
        if sha not in parsed:
            parsed[sha] = read_sheet_rows(by_sha[sha])
        sheets[session.session_id] = parsed[sha]
    existing = read_assignment(assignment_path) if has_assignment else None
    splits = assign_splits([s.session_id for s in sessions], first_batch, existing)
    rows = build_rows(audio_root, sessions, sheets, splits)
    for needed in ("val", "test"):
        if not any(r["split"] == needed for r in rows):
            raise BuildError(f"the {needed} split would get no rows")
    frozen: set[tuple[str, str]] | None = None
    if has_frozen:
        frozen, why = read_frozen(frozen_path)
        if why:
            raise BuildError(why)
    # Validate in memory first: nothing is written unless the rows pass.
    ev = evaluate(MANIFEST_COLUMNS, rows, audio_root, frozen)
    if ev.errors:
        for error in ev.errors:
            print(error, file=sys.stderr)
        raise BuildError(f"{len(ev.errors)} validation problem(s)")
    if manifest_path.exists():
        guard_existing_manifest(manifest_path, rows)
    return rows, splits, existing is None, len(excluded)


def cmd_build(args: argparse.Namespace) -> int:
    """``build``: sessions + sheets -> manifest, split files and text-free records."""
    manifest_path = Path(args.out_manifest)
    # The manifest holds the author's text: refuse a path git could track, before any work.
    # The temporary file holds the full transcripts too, so it is checked as well: an ignore rule
    # may name the manifest file and not its ".tmp" sibling.
    refusal = check_text_output(manifest_path) or check_text_output(
        manifest_path.with_name(manifest_path.name + ".tmp")
    )
    if refusal:
        print(refusal, file=sys.stderr)
        return 1
    results_dir = Path(args.results_dir)
    try:
        rows, splits, first_run, excluded_rows = _plan_build(args)
    except BuildError as exc:
        print(f"build refused: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # noqa: BLE001 - a surprise must be a clean refusal, not a traceback
        print(f"build refused: unexpected {type(exc).__name__}", file=sys.stderr)
        return 1

    # Stage everything under temporary names first, then rename. Any failure while staging (a
    # results dir that cannot be written, a full disk) removes the temporaries and leaves the
    # old state untouched, so a refused build writes nothing. Only the renames are left to go
    # wrong, and they run in a fixed order: manifest, frozen list, then the assignment, so a
    # crash between two renames leaves a frozen list without its assignment (refused by the
    # next build, never the other way round).
    staged: list[tuple[Path, Path]] = []  # (temporary, final), in rename order
    created_results_dir = not results_dir.exists()
    try:
        results_dir.mkdir(parents=True, exist_ok=True)

        def stage(final: Path) -> Path:
            tmp = final.with_name(final.name + ".tmp")
            staged.append((tmp, final))
            return tmp

        write_csv(stage(manifest_path), MANIFEST_COLUMNS, rows)
        if first_run:
            write_csv(
                stage(results_dir / FROZEN_FILE),
                FROZEN_COLUMNS,
                ({c: r[c] for c in FROZEN_COLUMNS} for r in rows if r["split"] == "test"),
            )
            stage(results_dir / ASSIGNMENT_FILE).write_text(
                json.dumps(splits, indent=2) + "\n", encoding="utf-8"
            )
        # The summary needs the manifest's hash; the temporary file has the final bytes.
        summary = summarize(rows, file_sha256(staged[0][0]), excluded_rows)
        stage(results_dir / SUMMARY_FILE).write_text(
            json.dumps(summary, indent=2) + "\n", encoding="utf-8"
        )
        stage(results_dir / REPORT_FILE).write_text(render_report(summary), encoding="utf-8")
        for tmp, final in staged:
            os.replace(tmp, final)
    except OSError as exc:
        print(f"build failed while writing: {type(exc).__name__}", file=sys.stderr)
        return 1
    finally:
        for tmp, _ in staged:
            tmp.unlink(missing_ok=True)
        if created_results_dir:
            try:
                results_dir.rmdir()  # only succeeds when nothing was renamed into it
            except OSError:
                pass
    print(f"wrote {len(rows)} rows to {manifest_path.name}")
    # The same code path as `check`, now on the files as written.
    return run_check(manifest_path, Path(args.audio_root), results_dir / FROZEN_FILE, None)


def register(subparsers: Any) -> None:
    """Add ``build`` and ``check`` to the dataset_v2 CLI."""
    build = subparsers.add_parser("build", help="Sessions + sheets -> Dataset v2 manifest")
    build.add_argument("--audio_root", required=True, help="Directory of session directories")
    build.add_argument(
        "--sheets_dir",
        required=True,
        help="Directory of the sheets the sessions were recorded from",
    )
    build.add_argument("--out_manifest", required=True, help="Manifest CSV to write (has text)")
    build.add_argument(
        "--results_dir",
        required=True,
        help=f"Text-free records ({ASSIGNMENT_FILE} is read here if it exists)",
    )
    build.add_argument(
        "--first_batch",
        default="3,1,1",
        help="Sessions for train,val,test when no assignment file exists (default: 3,1,1)",
    )
    build.set_defaults(func=cmd_build)

    check = subparsers.add_parser("check", help="Validate a Dataset v2 manifest against audio")
    check.add_argument("--manifest", required=True, help="Manifest CSV")
    check.add_argument("--audio_root", required=True, help="Root that audio_relpath is under")
    check.add_argument("--frozen", help="Frozen test list CSV to compare the test rows with")
    check.add_argument("--report_out", help="Write the check report JSON here")
    check.set_defaults(func=cmd_check)
