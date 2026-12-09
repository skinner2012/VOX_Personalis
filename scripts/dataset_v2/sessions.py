"""Session sheets for Dataset v2 (S3-M1 T3): ``plan-sessions`` draws the next recording sheets.

Why: the author records in sittings of about 100 prompts. Each sheet must hold the quota of
prompts per length layer, interleaved, and a prompt may be kept in at most one session, so no
prompt text lands in two splits. Drawing by hand would break that rule across batches; this
module draws from what is still free, by looking at what recording has already kept.

How: ``plan-sessions`` reads the prompt list, then works out the free pool:

- A prompt is taken out of the pool when a take of it has decision ``keep`` in the ``takes.csv``
  of any session under ``--audio_root``.
- A prompt is also taken out when it is in a sheet of the sheets directory whose session has not
  ended: no ``session.json`` has the sheet's sha256 as ``sheet_sha256`` (not recorded yet), or
  the one that does has ``status`` ``open`` (it can still be resumed). A sheet whose session
  ``ended`` frees its prompts that were not kept, so they may be drawn again (author,
  2026-12-02).
- A prompt in the ``planned_prompts.csv`` of every ``open`` session is taken out too, so a
  sheet file that was moved or deleted cannot release a session that can still be resumed.

For each of ``--n`` sheets it samples, per layer, ``quota`` prompts without replacement, then
shuffles the whole sheet with the same seeded generator so layers are interleaved. All sheets
are drawn in memory first (under the audio-root lock, when one exists); if any layer is short,
nothing is written and the exit code is 1.

The T5 file formats are parsed here directly (``session.json``, ``takes.csv``), not by importing
the recorder package, so this works without the ``serving`` extra.

Sheet files are named ``sheet_NNN.csv`` (three digits, one more than the highest number already
in the sheets directory). The name holds no text and depends only on what the directory held, so
the same seed on a fresh directory gives byte-identical files. Sheets hold prompt text, so the
sheets directory must pass the text-location guard of T1.
"""

import argparse
import csv
import fcntl
import hashlib
import io
import json
import random
import re
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from .exclusions import ExclusionError, read_excluded
from .paths import check_text_output
from .prompts import LAYERS, parse_quota

# Per sheet, not the list-wide quota of prompts-check (author, 2026-11-30).
DEFAULT_SHEET_QUOTA = "10,15,25,30,20"
SHEET_COLUMNS = ["order", "prompt_id", "text", "length_layer"]
SHEET_RE = re.compile(r"sheet_(\d+)\.csv")
# Same name as the recorder's lock file (T5); only looked at here, never created.
LOCK_FILE = ".recorder.lock"


class PlanError(Exception):
    """A reason plan-sessions cannot draw; the message is printed and the exit code is 1."""


def _read_csv(path: Path, required: tuple[str, ...] = ()) -> list[dict[str, str]]:
    """Read a UTF-8 CSV; any I/O, decoding or shape problem becomes a PlanError (fail closed).

    ``required`` columns must be in the header. A row with fewer cells than the header is
    refused too, because ``DictReader`` would fill it with ``None`` and fail later with a
    traceback instead of a message.
    """
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            missing = [c for c in required if c not in (reader.fieldnames or [])]
            if missing:
                raise PlanError(f"{path} lacks columns: {', '.join(missing)}")
            rows = list(reader)
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        raise PlanError(f"cannot read {path}: {exc}") from exc
    for number, row in enumerate(rows, start=2):  # line 1 is the header
        if any(value is None for value in row.values()):
            raise PlanError(f"{path} line {number}: row has fewer cells than the header")
    return rows


def _ids(path: Path) -> set[str]:
    """The stripped, non-empty ``prompt_id`` values of a CSV (T5 strips them the same way)."""
    rows = _read_csv(path, ("prompt_id",))
    return {r["prompt_id"].strip() for r in rows if r["prompt_id"].strip()}


@contextmanager
def _recorder_idle(audio_root: Path) -> Iterator[None]:
    """Hold the audio-root lock for the whole of planning, or refuse to plan.

    Why: a live ``record`` or ``close-session`` changes ``takes.csv`` and ``session.json`` as it
    runs, so the pool read now could be stale a second later; and a second ``plan-sessions``
    could draw the same prompts. The lock covers reading the pool and writing the sheets. It is
    only used when the lock file exists; a missing one means no recorder ever ran here, and
    creating it is not our job.
    """
    lock = audio_root / LOCK_FILE
    if not lock.is_file():
        yield
        return
    with open(lock, "a+") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise PlanError(
                f"a recorder or another plan-sessions is running on {audio_root} "
                f"(it holds {LOCK_FILE}); stop it first"
            ) from exc
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def kept_prompt_ids(
    audio_root: Path, excluded: set[tuple[str, str]] | frozenset[tuple[str, str]] = frozenset()
) -> set[str]:
    """Prompt ids with a ``keep`` decision in the takes.csv of any session under the root.

    A take in ``excluded`` (session id, prompt id) does not count as kept: its prompt goes back
    to the pool, as a skipped prompt does (T14).
    """
    kept: set[str] = set()
    if audio_root.is_dir():
        for takes in sorted(audio_root.glob("*/takes.csv")):
            session = takes.parent.name
            rows = _read_csv(takes, ("prompt_id",))
            kept |= {
                r["prompt_id"].strip()
                for r in rows
                if r.get("decision") == "keep" and (session, r["prompt_id"].strip()) not in excluded
            }
    return kept


def _read_sessions(audio_root: Path) -> list[tuple[Path, dict[str, Any]]]:
    """Every ``<audio_root>/*/session.json``, parsed, as (session directory, content)."""
    found: list[tuple[Path, dict[str, Any]]] = []
    if audio_root.is_dir():
        for path in sorted(audio_root.glob("*/session.json")):
            try:
                data: Any = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                # Fail closed: an unreadable session.json could be the session of any sheet.
                raise PlanError(f"cannot read {path}: {exc}") from exc
            if not isinstance(data, dict):
                raise PlanError(f"{path} is not a JSON object")
            found.append((path.parent, data))
    return found


def open_session_prompt_ids(sessions: list[tuple[Path, dict[str, Any]]]) -> set[str]:
    """Prompt ids planned in every ``open`` session, from its ``planned_prompts.csv``.

    Why: the sheet file of an open session may have been moved or deleted, but the session can
    still be resumed, so its prompts must stay out of the pool. Without the sidecar the plan of
    the session is unknown, so planning stops rather than guess.
    """
    blocked: set[str] = set()
    for directory, data in sessions:
        if data.get("status") != "open":
            continue
        planned = directory / "planned_prompts.csv"
        if not planned.is_file():
            raise PlanError(f"open session {directory.name} has no planned_prompts.csv")
        blocked |= _ids(planned)
    return blocked


def unfinished_sheet_prompt_ids(
    sheets_dir: Path, sessions: list[tuple[Path, dict[str, Any]]]
) -> set[str]:
    """Prompt ids of sheets whose session is absent or still open (they are not free)."""
    blocked: set[str] = set()
    if not sheets_dir.is_dir():
        return blocked
    statuses: dict[str, list[str]] = {}
    for _, data in sessions:
        if data.get("sheet_sha256"):
            statuses.setdefault(str(data["sheet_sha256"]), []).append(str(data.get("status")))
    for sheet in sorted(sheets_dir.glob("*.csv")):
        digest = hashlib.sha256(sheet.read_bytes()).hexdigest()
        found = statuses.get(digest, [])
        # "ended" is the only state that frees a sheet. If several sessions name one sheet,
        # any one that is not ended keeps it blocked.
        if not found or any(status != "ended" for status in found):
            blocked |= _ids(sheet)
    return blocked


def next_sheet_number(sheets_dir: Path) -> int:
    """One more than the highest ``sheet_NNN.csv`` number in the directory (1 when none)."""
    numbers = [
        int(m.group(1))
        for p in (sheets_dir.iterdir() if sheets_dir.is_dir() else [])
        if (m := SHEET_RE.fullmatch(p.name))
    ]
    return max(numbers, default=0) + 1


def _pid(row: dict[str, str]) -> str:
    return row["prompt_id"]


def draw_sheets(
    rows: list[dict[str, str]], quota: dict[str, int], n: int, seed: int
) -> list[list[dict[str, str]]]:
    """Draw ``n`` sheets from ``rows`` (the free pool), or raise PlanError if a layer is short.

    Rows are sorted by ``prompt_id`` first so the draw depends on the seed and the pool only,
    not on the order of the list file. One generator serves all sheets, so ``--n 2`` is the
    same as drawing sheet 1 and then sheet 2 from what is left.
    """
    rng = random.Random(seed)
    pool = {
        layer: sorted((r for r in rows if r["length_layer"] == layer), key=_pid) for layer in LAYERS
    }
    short = [
        f"layer {layer}: need {quota[layer] * n}, only {len(pool[layer])} free"
        for layer in LAYERS
        if quota[layer] * n > len(pool[layer])
    ]
    if short:
        raise PlanError(f"not enough prompts for {n} sheet(s): " + "; ".join(short))
    sheets = []
    for _ in range(n):
        sheet: list[dict[str, str]] = []
        for layer in LAYERS:
            drawn = rng.sample(pool[layer], quota[layer])
            taken = {_pid(r) for r in drawn}
            pool[layer] = [r for r in pool[layer] if _pid(r) not in taken]
            sheet += drawn
        rng.shuffle(sheet)  # layers are drawn in blocks; the shuffle interleaves them
        sheets.append(sheet)
    return sheets


def sheet_bytes(sheet: list[dict[str, str]]) -> bytes:
    """Serialize a sheet; fixed columns and ``\\n`` line ends make equal draws byte-equal."""
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(SHEET_COLUMNS)
    for order, row in enumerate(sheet, start=1):
        writer.writerow([order, row["prompt_id"], row["text"], row["length_layer"]])
    return buf.getvalue().encode("utf-8")


def plan(
    prompt_list: Path,
    sheets_dir: Path,
    audio_root: Path,
    n: int,
    quota: dict[str, int],
    seed: int,
    results_dir: Path | None = None,
) -> list[Path]:
    """Draw and write ``n`` sheets; return their paths. Raises PlanError, writing nothing.

    With ``results_dir``, a prompt whose kept take is on its exclusion list (T14) is back in
    the pool; without it, that prompt stays out, which only leaves the pool smaller.
    """
    if n < 1:
        raise PlanError("--n must be at least 1")
    message = check_text_output(sheets_dir)
    if message:
        raise PlanError(message)
    rows = _read_csv(prompt_list, ("prompt_id", "text", "length_layer"))
    for row in rows:
        row["prompt_id"] = row["prompt_id"].strip()
    ids = [r["prompt_id"] for r in rows]
    duplicates = sorted({i for i in ids if ids.count(i) > 1})
    if duplicates:
        raise PlanError(f"duplicate prompt_id in the list: {', '.join(duplicates[:5])}")
    unknown = sorted({r["length_layer"] for r in rows} - set(LAYERS))
    if unknown:
        raise PlanError(f"unknown length_layer in the list: {', '.join(unknown)}")

    # The lock (when a recorder ever ran here) is held from reading the pool to the last
    # sheet written, so nothing changes in between.
    with _recorder_idle(audio_root):
        sessions = _read_sessions(audio_root)
        try:
            excluded = read_excluded(results_dir, audio_root)
        except ExclusionError as exc:
            raise PlanError(str(exc)) from exc
        blocked = (
            kept_prompt_ids(audio_root, excluded)
            | open_session_prompt_ids(sessions)
            | unfinished_sheet_prompt_ids(sheets_dir, sessions)
        )
        free = [r for r in rows if r["prompt_id"] not in blocked]
        sheets = draw_sheets(free, quota, n, seed)
        return _write_sheets(sheets_dir, sheets)


def _write_sheets(sheets_dir: Path, sheets: list[list[dict[str, str]]]) -> list[Path]:
    """Write the drawn sheets under the next free numbers; returns their paths.

    Everything is drawn before the first write, so a shortage leaves no partial batch behind.
    """
    start = next_sheet_number(sheets_dir)
    sheets_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for offset, sheet in enumerate(sheets):
        path = sheets_dir / f"sheet_{start + offset:03d}.csv"
        # "xb" refuses to overwrite: a sheet may already be recorded against by its sha256.
        with open(path, "xb") as f:
            f.write(sheet_bytes(sheet))
        paths.append(path)
    return paths


def cmd_plan(args: argparse.Namespace) -> int:
    """plan-sessions: prompt list + sheets directory + audio root -> the next ``--n`` sheets."""
    try:
        quota = parse_quota(args.quota)
        paths = plan(
            Path(args.prompt_list),
            Path(args.sheets_dir),
            Path(args.audio_root),
            args.n,
            quota,
            args.seed,
            Path(args.results_dir) if args.results_dir else None,
        )
    except (PlanError, ValueError, OSError) as exc:
        print(f"plan-sessions: {exc}", file=sys.stderr)
        return 1
    for path in paths:
        print(path.name)  # names only: sheets hold text but their names do not
    return 0


def register(subparsers: Any) -> None:
    """Add ``plan-sessions`` to the dataset_v2 CLI."""
    p = subparsers.add_parser("plan-sessions", help="Draw the next recording session sheets")
    p.add_argument("--prompt_list", required=True, help="Final prompt list CSV (T2)")
    p.add_argument("--sheets_dir", required=True, help="Directory for sheets (holds text)")
    p.add_argument("--audio_root", required=True, help="Root of the recorded sessions (T5)")
    p.add_argument("--n", type=int, required=True, help="Number of sheets to draw")
    p.add_argument(
        "--quota",
        default=DEFAULT_SHEET_QUOTA,
        help=f"Prompts per sheet for {','.join(LAYERS)} (default: {DEFAULT_SHEET_QUOTA})",
    )
    p.add_argument("--seed", type=int, default=0, help="Seed for the draw and the order")
    p.add_argument(
        "--results_dir",
        default=None,
        help="Directory of excluded_takes.csv (T14): its prompts go back to the pool",
    )
    p.set_defaults(func=cmd_plan)
