"""All recording-session state for Dataset v2, in one place (S3-M1 T5).

Why: the recorder server, resuming a session cut short, and the ``close-session`` subcommand all
read and write the same three things, ``session.json``, ``takes.csv`` and the ``sessions.csv``
row. Keeping them in one module (and out of the HTTP layer) means there is one set of rules for
what a session is, and the server cannot drift from ``close-session``.

How: a ``SessionStore`` is built for one prompt sheet (``for_sheet``) or for one existing session
(``for_close``). A sheet has at most one session; it is found by the sha256 of the sheet's
bytes, which ``session.json`` stores as ``sheet_sha256``. The store keeps the ``takes.csv`` rows
in memory and rewrites the whole (small) file atomically after every change. Files:

- ``<audio_root>/<session_id>/session.json``: status ``open`` while the session can be resumed,
  ``ended`` once it cannot.
- ``<audio_root>/<session_id>/takes.csv``: one row per take; ``decision`` is empty until decided.
- ``<audio_root>/<session_id>/<session_id>_<prompt_id>.wav``: only kept takes.
- ``<audio_root>/<session_id>/planned_prompts.csv``: the sheet's prompt ids in order, no text.
  ``close-session`` has no sheet argument and the session.json keys are fixed by the ticket, so
  this is where "how many prompts were planned" survives a server restart.
- ``<results_dir>/sessions.csv``: one text-free row per ended session.
- ``<audio_root>/.recorder.lock``: held (``audio_root_lock``) by every ``record`` and
  ``close-session`` process for its whole life, so one process at a time changes any session.

None of these files holds prompt text. The audio of a take that has no decision yet lives only in
``self._pending`` (server memory) and is written to disk on ``keep``; ``rerecord``, ``skip`` and
``interrupted`` therefore leave no WAV.

State changes are written to disk first and applied to memory after the write succeeded, so a
failed write never leaves memory ahead of the files.

Errors are raised as ``SessionError`` subclasses that carry the HTTP status the server should
answer with; the CLI just prints the message and exits 1.
"""

import csv
import fcntl
import hashlib
import io
import json
import math
import os
import re
import threading
import wave
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import numpy.typing as npt

from ..exclusions import ExclusionError, read_excluded
from ..prompts import word_count
from ..take_checks import Thresholds, check_take

DEVICE = "macbook_pro_builtin"
DEFAULT_ENVIRONMENT = "quiet-room"

# A session starts only when the input's label contains this text (case-insensitive). Browsers
# expose the device name as ``track.label``; the MacBook Pro built-in microphone is listed as
# "MacBook Pro Microphone" (a browser may add a suffix, hence "contains"). The label is stored in
# ``track_settings``, so ``device`` is checked, not assumed (author, 2026-12-07).
MIC_LABEL_MATCH = "MacBook Pro Microphone"

SHEET_COLUMNS = ["order", "prompt_id", "text", "length_layer"]
TAKES_COLUMNS = [
    "prompt_id",
    "take",
    "start_ms",
    "duration_s",
    "elapsed_ms",
    "gap_ms",
    "peak",
    "rms_dbfs",
    "check",
    "reasons",
    "decision",
]
SESSIONS_COLUMNS = [
    "session_id",
    "date",
    "environment",
    "device",
    "sample_rate",
    "echo_cancellation",
    "noise_suppression",
    "auto_gain_control",
    "prompts_planned",
    "kept",
    "kept_with_warning",
    "skipped",
    "not_reached",
    "discarded_takes",
    "interrupted_takes",
    "resumes",
    "closed_early",
    "kept_minutes",
    "thresholds",
]
PLANNED_COLUMNS = ["order", "prompt_id"]

# The three processing flags the page switches off. A session needs all three reported false.
FLAG_KEYS = ("echoCancellation", "noiseSuppression", "autoGainControl")

# A take's reasons are short codes without ";" in them, so they are joined into the one CSV
# field "reasons" with ";" ("clipped;dropped_audio"); an empty field means no reasons.
REASON_SEP = ";"

DECISIONS = ("keep", "rerecord", "skip")

LOCK_FILE = ".recorder.lock"

_SESSION_ID_RE = re.compile(r"^\d{8}-\d{6}$")
# The prompt id is part of a file name, so it must not be able to leave the session directory.
_PROMPT_ID_RE = re.compile(r"^[A-Za-z0-9_-]+$")

Clock = Callable[[], datetime]


def default_clock() -> datetime:
    """Server time with its UTC offset, so stored times are unambiguous."""
    return datetime.now().astimezone()


class SessionError(Exception):
    """A refused operation. ``status`` is the HTTP status the server answers with."""

    status = 400


class BadInputError(SessionError):
    status = 400


class NotFoundError(SessionError):
    status = 404


class ConflictError(SessionError):
    status = 409


@dataclass(frozen=True)
class Prompt:
    """One row of a session sheet, plus its word count (T1's count, after textnorm_v2)."""

    order: int
    prompt_id: str
    text: str
    length_layer: str
    word_count: int


@contextmanager
def audio_root_lock(audio_root: Path) -> Iterator[None]:
    """Hold an exclusive, non-blocking lock on an audio root for the life of the ``with``.

    Why: every session change must come from one process. Without it a second ``record`` would
    "resume" a session a live server still holds (interrupting its undecided take), and
    ``close-session`` would end a session under a running server. ``flock`` is released by the
    kernel when the process dies, so a crashed recorder never leaves a stale lock.
    """
    audio_root.mkdir(parents=True, exist_ok=True)
    with open(audio_root / LOCK_FILE, "a+") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as e:
            raise ConflictError(
                f"another record or close-session process holds {audio_root}; "
                "stop it first (one process at a time changes a session)"
            ) from e
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def _atomic_write_bytes(path: Path, data: bytes) -> None:
    """Write ``data`` to ``path`` so that a crash leaves the old file or the new one, never half.

    Written to a temporary file in the same directory (same filesystem, so the rename is
    atomic), flushed to disk, then renamed over the target.
    """
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def _atomic_write_text(path: Path, text: str) -> None:
    _atomic_write_bytes(path, text.encode("utf-8"))


def _csv_text(columns: list[str], rows: list[dict[str, Any]]) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


def _read_csv(path: Path) -> list[dict[str, str]]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def validate_thresholds(th: Thresholds) -> None:
    """Refuse thresholds that cannot mean anything (NaN, inf, a negative length, ...)."""
    for name, value in asdict(th).items():
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise BadInputError(f"threshold {name} must be a number, got {value!r}")
        if not math.isfinite(value):
            # NaN compares False with everything, so a NaN threshold would silently pass takes.
            raise BadInputError(f"threshold {name} must be finite, got {value!r}")
    problems = []
    if not 0 < th.clip_level <= 1:
        problems.append("clip_level must be in (0, 1]")
    if th.min_rms_dbfs > 0:
        problems.append("min_rms_dbfs must be at most 0 (dBFS)")
    if th.min_duration_s < 0:
        problems.append("min_duration_s must be >= 0")
    if th.max_duration_s <= 0 or th.max_duration_s < th.min_duration_s:
        problems.append("max_duration_s must be > 0 and >= min_duration_s")
    if th.max_gap_ms < 0:
        problems.append("max_gap_ms must be >= 0")
    if th.min_sec_per_word < 0:
        problems.append("min_sec_per_word must be >= 0")
    if th.max_sec_per_word <= 0 or th.max_sec_per_word < th.min_sec_per_word:
        problems.append("max_sec_per_word must be > 0 and >= min_sec_per_word")
    if th.allowance_sec < 0:
        problems.append("allowance_sec must be >= 0")
    if problems:
        raise BadInputError("; ".join(problems))


def validate_track(track_settings: dict[str, Any], sample_rate: int) -> None:
    """Refuse a start whose input is not the raw built-in microphone (409, reasons in text).

    A missing key counts as not satisfied: "unknown" is not "off". The track's reported
    ``sampleRate`` is only compared when the browser reports it.
    """
    problems = []
    for key in FLAG_KEYS:
        if track_settings.get(key) is not False:
            problems.append(f"{key} is {track_settings.get(key)!r}, it must be false")
    channels = track_settings.get("channelCount")
    if isinstance(channels, bool) or channels != 1:
        problems.append(f"channelCount is {channels!r}, it must be 1")
    label = track_settings.get("label")
    if not isinstance(label, str) or MIC_LABEL_MATCH.lower() not in label.lower():
        problems.append(f"the input is {label!r}, it must be the {MIC_LABEL_MATCH}")
    reported = track_settings.get("sampleRate")
    if reported is not None and reported != sample_rate:
        problems.append(
            f"the AudioContext runs at {sample_rate} Hz but the microphone reports {reported} Hz"
        )
    if problems:
        raise ConflictError("session not started: " + "; ".join(problems))


def read_sheet(path: Path) -> tuple[str, list[Prompt]]:
    """Return the sha256 of the sheet file's bytes and its prompts in file order."""
    try:
        raw = Path(path).read_bytes()
    except OSError as e:
        raise BadInputError(f"cannot read sheet {path}: {e}") from e
    digest = hashlib.sha256(raw).hexdigest()
    try:
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8"), newline=""))
        fields = reader.fieldnames or []
        missing = [c for c in SHEET_COLUMNS if c not in fields]
        if missing:
            raise BadInputError(f"sheet {path} lacks columns: {', '.join(missing)}")
        prompts: list[Prompt] = []
        seen: set[str] = set()
        for i, row in enumerate(reader, start=1):
            pid = (row["prompt_id"] or "").strip()
            text = row["text"] or ""
            if not _PROMPT_ID_RE.match(pid):
                raise BadInputError(f"sheet {path} row {i}: bad prompt_id {pid!r}")
            if pid in seen:
                raise BadInputError(f"sheet {path}: prompt_id {pid} appears twice")
            if not text.strip():
                raise BadInputError(f"sheet {path} row {i}: empty text")
            seen.add(pid)
            prompts.append(Prompt(i, pid, text, row["length_layer"], word_count(text)))
    except UnicodeDecodeError as e:
        raise BadInputError(f"sheet {path} is not UTF-8: {e}") from e
    except csv.Error as e:
        raise BadInputError(f"sheet {path} is not valid CSV: {e}") from e
    if not prompts:
        raise BadInputError(f"sheet {path} has no prompts")
    return digest, prompts


def _scan_sessions(audio_root: Path) -> list[tuple[Path, dict[str, Any]]]:
    """Every ``<audio_root>/*/session.json``, parsed. An unreadable one is an error (fail
    closed): it could be the session of any sheet."""
    found: list[tuple[Path, dict[str, Any]]] = []
    if audio_root.is_dir():
        for d in sorted(audio_root.iterdir()):
            f = d / "session.json"
            if not (d.is_dir() and f.is_file()):
                continue
            try:
                found.append((d, json.loads(f.read_text(encoding="utf-8"))))
            except (OSError, ValueError) as e:
                raise ConflictError(f"cannot read {f}: {e}") from e
    return found


def _find_session(audio_root: Path, sheet_sha256: str) -> tuple[Path, dict[str, Any]] | None:
    """The session of a sheet: scan ``<audio_root>/*/session.json`` for its sha256.

    Refuses (ConflictError) when the session has ended, because a sheet has at most one session
    and an ended one cannot be resumed; the author draws a new sheet instead.
    """
    found = [(d, s) for d, s in _scan_sessions(audio_root) if s.get("sheet_sha256") == sheet_sha256]
    for _, data in found:
        if data.get("status") == "ended":
            raise ConflictError(
                f"this sheet's session {data.get('session_id')} has ended and cannot be "
                "resumed; draw a new sheet"
            )
    if len(found) > 1:
        raise ConflictError(
            "more than one open session names this sheet: " + ", ".join(d.name for d, _ in found)
        )
    return found[0] if found else None


def _check_prompts_free(audio_root: Path, prompt_ids: list[str], results_dir: Path) -> None:
    """Refuse a new session whose sheet holds a prompt that was kept in any session, or is
    planned in an open one (a prompt is kept at most once, T3).

    A kept take on the exclusion list (T14) does not count: its prompt is back in the pool, so
    a later batch can record it again.

    This also catches a sheet that was re-saved (new sha256) after its session started: the
    sha256 lookup misses it, the prompt ids do not.
    """
    # Read here, at every check, so a list written while the server runs is honoured (T14).
    try:
        excluded = read_excluded(results_dir, audio_root)
    except ExclusionError as exc:
        raise BadInputError(str(exc)) from exc
    wanted = set(prompt_ids)
    clash: set[str] = set()
    open_sessions: list[str] = []  # open sessions that plan some of these prompts
    for d, data in _scan_sessions(audio_root):
        takes = d / "takes.csv"
        if takes.is_file():
            clash |= {
                r["prompt_id"]
                for r in _read_csv(takes)
                if r["decision"] == "keep" and (d.name, r["prompt_id"]) not in excluded
            } & wanted
        planned = d / "planned_prompts.csv"
        if data.get("status") == "open" and planned.is_file():
            planned_clash = {r["prompt_id"] for r in _read_csv(planned)} & wanted
            if planned_clash:
                clash |= planned_clash
                open_sessions.append(d.name)
    if clash:
        shown = ", ".join(sorted(clash)[:5]) + (" ..." if len(clash) > 5 else "")
        hint = "draw a new sheet"
        if open_sessions:
            # The usual cause is a re-saved sheet: say what to do with the session it duplicates.
            hint = (
                f"open session {', '.join(open_sessions)} plans some of them: resume it with its "
                "original sheet file, or close it with close-session; otherwise draw a new sheet"
            )
        raise ConflictError(
            f"{len(clash)} prompt(s) of this sheet are already kept in a session or planned in "
            f"an open one ({shown}); {hint}"
        )


def _check_given_args(
    stored: dict[str, Any],
    overrides: dict[str, float],
    environment: str | None,
    stored_env: str,
) -> None:
    """On a resume the stored values win; a value given on the command line must equal it."""
    for key, given in overrides.items():
        if stored.get(key) != given:
            raise ConflictError(
                f"--{key} {given} differs from the stored value {stored.get(key)} of the open "
                "session; leave it out to resume"
            )
    if environment is not None and environment != stored_env:
        raise ConflictError(
            f"--environment {environment} differs from the stored value {stored_env} of the "
            "open session; leave it out to resume"
        )


def _wav_bytes(samples: npt.NDArray[np.float32], rate: int) -> bytes:
    """Mono 16-bit PCM WAV at ``rate``, same float-to-int16 conversion as the test generator."""
    ints = np.round(np.clip(samples, -1.0, 1.0) * 32767).astype("<i2")
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(ints.tobytes())
    return buf.getvalue()


def summary_row(
    s: dict[str, Any],
    rows: list[dict[str, str]],
    planned_ids: list[str],
    closed_early: bool,
) -> dict[str, Any]:
    """The text-free ``sessions.csv`` row of a session, from its files' contents.

    ``kept`` and ``skipped`` count prompts; ``not_reached`` = planned - kept - skipped, so a
    prompt recorded but neither kept nor skipped is not reached; ``discarded_takes`` counts takes
    decided ``rerecord`` or ``skip`` (the audio the author threw away).
    """
    kept_rows = [r for r in rows if r["decision"] == "keep"]
    kept_ids = {r["prompt_id"] for r in kept_rows}
    skipped_ids = {r["prompt_id"] for r in rows if r["decision"] == "skip"} - kept_ids
    planned = len(planned_ids)

    def flag(key: str) -> str:
        v = s["track_settings"].get(key)
        return str(v).lower() if v is not None else ""

    return {
        "session_id": s["session_id"],
        "date": s["start"][:10],
        "environment": s["environment"],
        "device": s["device"],
        "sample_rate": s["sample_rate"],
        "echo_cancellation": flag("echoCancellation"),
        "noise_suppression": flag("noiseSuppression"),
        "auto_gain_control": flag("autoGainControl"),
        "prompts_planned": planned,
        "kept": len(kept_ids),
        "kept_with_warning": sum(1 for r in kept_rows if r["check"] == "warn"),
        "skipped": len(skipped_ids),
        "not_reached": planned - len(kept_ids) - len(skipped_ids),
        "discarded_takes": sum(1 for r in rows if r["decision"] in ("rerecord", "skip")),
        "interrupted_takes": sum(1 for r in rows if r["decision"] == "interrupted"),
        "resumes": len(s["resumes"]),
        "closed_early": str(closed_early).lower(),
        "kept_minutes": round(sum(float(r["duration_s"]) for r in kept_rows) / 60.0, 3),
        "thresholds": json.dumps(s["thresholds"]),
    }


def append_sessions_row(results_dir: Path, row: dict[str, Any]) -> bool:
    """Append ``row`` to ``<results_dir>/sessions.csv`` unless its session id is already there.

    Returns True when a row was added. Once per session id, so a repair after a crash and a
    normal end can never both add one.
    """
    results_dir.mkdir(parents=True, exist_ok=True)
    path = results_dir / "sessions.csv"
    rows: list[dict[str, Any]] = list(_read_csv(path)) if path.is_file() else []
    if any(r["session_id"] == row["session_id"] for r in rows):
        return False
    rows.append(row)
    _atomic_write_text(path, _csv_text(SESSIONS_COLUMNS, rows))
    return True


def repair_sessions_csv(audio_root: Path, results_dir: Path) -> list[str]:
    """Add the missing ``sessions.csv`` row of every ended session; return their ids.

    An end writes ``session.json`` ``ended`` first and the row second, so a crash between them
    leaves an ended session without a row. ``record`` and ``close-session`` call this at start,
    under the audio-root lock.

    It refuses to create ``sessions.csv``: when ended sessions exist but the file does not, the
    ``--results_dir`` is probably mistyped, and repairing would start a second, wrong record.
    """
    ended = [(d, data) for d, data in _scan_sessions(audio_root) if data.get("status") == "ended"]
    if ended and not (results_dir / "sessions.csv").is_file():
        raise ConflictError(
            f"{len(ended)} ended session(s) exist under {audio_root} but "
            f"{results_dir / 'sessions.csv'} does not: the results dir may be wrong. Pass the "
            "right --results_dir, or, if this really is the first sessions.csv, create it empty "
            "with the header line: " + ",".join(SESSIONS_COLUMNS)
        )
    added = []
    for d, data in ended:
        takes, planned = d / "takes.csv", d / "planned_prompts.csv"
        if not (takes.is_file() and planned.is_file()):
            raise BadInputError(f"{d} is ended but lacks takes.csv or planned_prompts.csv")
        row = summary_row(
            data,
            _read_csv(takes),
            [r["prompt_id"] for r in _read_csv(planned)],
            bool(data.get("closed_early")),
        )
        if append_sessions_row(results_dir, row):
            added.append(data["session_id"])
    return added


class SessionStore:
    """State of one recording session; every public method takes the lock, so one page's
    concurrent requests (for example a double click) are applied one at a time."""

    def __init__(
        self,
        audio_root: Path,
        results_dir: Path,
        clock: Clock,
        prompts: list[Prompt] | None,
        sheet_sha256: str | None,
        environment: str,
        thresholds: Thresholds,
        session_dir: Path | None = None,
        session: dict[str, Any] | None = None,
        needs_start: bool = False,
    ) -> None:
        self.audio_root = audio_root
        self.results_dir = results_dir
        self._clock = clock
        self._prompts = prompts
        self._by_id = {p.prompt_id: p for p in prompts or []}
        self._sheet_sha256 = sheet_sha256
        self._environment = environment
        self._thresholds = thresholds
        self._dir = session_dir
        self._session = session
        # True for a store built over an open session found on disk (a server restart): until
        # this process has run /session/start, takes and decisions are refused, so a restart is
        # always a recorded resume that interrupts the rows left undecided.
        self._needs_start = needs_start
        self._rows: list[dict[str, str]] = []
        self._planned_ids: list[str] = [p.prompt_id for p in prompts or []]
        # Audio of takes that have no decision yet, by (prompt_id, take). Memory only: it is
        # written on "keep" and otherwise never stored.
        self._pending: dict[tuple[str, int], npt.NDArray[np.float32]] = {}
        self._lock = threading.RLock()
        if session_dir is not None:
            takes = session_dir / "takes.csv"
            self._rows = _read_csv(takes) if takes.is_file() else []
            planned = session_dir / "planned_prompts.csv"
            if planned.is_file():
                self._planned_ids = [r["prompt_id"] for r in _read_csv(planned)]

    # ---- construction ------------------------------------------------------------------

    @classmethod
    def for_sheet(
        cls,
        sheet: Path,
        audio_root: Path,
        results_dir: Path,
        environment: str | None = None,
        threshold_overrides: dict[str, float] | None = None,
        clock: Clock = default_clock,
    ) -> "SessionStore":
        """Store for a sheet: resumes its open session, refuses an ended one, else is fresh.

        ``environment`` and ``threshold_overrides`` are what was given on the command line
        (None / empty when left out). A new session takes them over T4's defaults and
        ``quiet-room``; a resume takes the stored values and refuses a differing given one.
        """
        overrides = dict(threshold_overrides or {})
        unknown = set(overrides) - set(asdict(Thresholds()))
        if unknown:
            raise BadInputError(f"unknown threshold: {', '.join(sorted(unknown))}")
        given = Thresholds(**overrides)
        validate_thresholds(given)
        digest, prompts = read_sheet(sheet)
        existing = _find_session(Path(audio_root), digest)
        if existing is None:
            _check_prompts_free(Path(audio_root), [p.prompt_id for p in prompts], Path(results_dir))
            return cls(
                Path(audio_root),
                Path(results_dir),
                clock,
                prompts,
                digest,
                environment or DEFAULT_ENVIRONMENT,
                given,
            )
        directory, data = existing
        _check_given_args(data["thresholds"], overrides, environment, data["environment"])
        return cls(
            Path(audio_root),
            Path(results_dir),
            clock,
            prompts,
            digest,
            data["environment"],
            Thresholds(**data["thresholds"]),
            session_dir=directory,
            session=data,
            needs_start=True,
        )

    @classmethod
    def for_close(
        cls,
        audio_root: Path,
        session_id: str,
        results_dir: Path,
        clock: Clock = default_clock,
    ) -> "SessionStore":
        """Store for ``close-session``: an existing session, found by id, without its sheet."""
        if not _SESSION_ID_RE.match(session_id):
            raise BadInputError(f"bad session id {session_id!r} (expected YYYYMMDD-HHMMSS)")
        directory = Path(audio_root) / session_id
        f = directory / "session.json"
        if not f.is_file():
            raise NotFoundError(f"no session {session_id} under {audio_root}")
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            raise BadInputError(f"cannot read {f}: {e}") from e
        if not (directory / "planned_prompts.csv").is_file():
            raise BadInputError(f"{directory} has no planned_prompts.csv; cannot close it")
        return cls(
            Path(audio_root),
            Path(results_dir),
            clock,
            None,
            data.get("sheet_sha256"),
            data["environment"],
            Thresholds(**data["thresholds"]),
            session_dir=directory,
            session=data,
        )

    # ---- helpers (call with the lock held) -----------------------------------------------

    def now(self) -> datetime:
        """Server time from this store's clock (the app stamps a take's arrival with it)."""
        return self._clock()

    def _require_open(self) -> dict[str, Any]:
        if self._session is None:
            raise ConflictError("no session is running; start one first")
        if self._session["status"] != "open":
            raise ConflictError(f"session {self._session['session_id']} has ended")
        return self._session

    def _require_live(self) -> dict[str, Any]:
        """Open, and (for a restarted server) already resumed by this process."""
        s = self._require_open()
        if self._needs_start:
            raise ConflictError(
                "this server has not resumed the session yet; reload the page and press "
                "Start session (a restart is recorded as a resume)"
            )
        return s

    def _write_session(self, data: dict[str, Any]) -> None:
        assert self._dir is not None
        _atomic_write_text(self._dir / "session.json", json.dumps(data, indent=2) + "\n")

    def _write_takes(self, rows: list[dict[str, str]]) -> None:
        """Write ``rows`` as takes.csv. Callers pass the new rows and replace ``self._rows``
        only after this returns, so a failed write leaves memory as it was (and a retry works)."""
        assert self._dir is not None
        _atomic_write_text(self._dir / "takes.csv", _csv_text(TAKES_COLUMNS, rows))

    def _wav_path(self, prompt_id: str) -> Path:
        assert self._dir is not None and self._session is not None
        return self._dir / f"{self._session['session_id']}_{prompt_id}.wav"

    def _decided(self, prompt_id: str, decision: str) -> bool:
        return any(r["prompt_id"] == prompt_id and r["decision"] == decision for r in self._rows)

    def _next_prompt(self) -> Prompt | None:
        """First prompt in sheet order with neither a ``keep`` nor a ``skip`` decision."""
        assert self._prompts is not None
        for p in self._prompts:
            if not (self._decided(p.prompt_id, "keep") or self._decided(p.prompt_id, "skip")):
                return p
        return None

    def _state(self) -> dict[str, Any]:
        """What the page needs after any change: progress and the prompt to record next."""
        nxt = self._next_prompt()
        return {
            "session_id": self._session["session_id"] if self._session else None,
            "next_prompt": (
                None
                if nxt is None
                else {
                    "prompt_id": nxt.prompt_id,
                    "text": nxt.text,
                    "order": nxt.order,
                    "length_layer": nxt.length_layer,
                    "word_count": nxt.word_count,
                }
            ),
            "done": nxt is None,
            "total": len(self._planned_ids),
            "kept": sum(1 for r in self._rows if r["decision"] == "keep"),
            "skipped": sum(1 for r in self._rows if r["decision"] == "skip"),
            # The page shows this limit beside its timer and in the "too long" message, so it
            # comes from the session's thresholds rather than a number written into the page.
            "max_duration_s": self._thresholds.max_duration_s,
        }

    def _interrupt_undecided(self) -> int:
        """Give every take without a decision the decision ``interrupted``.

        Its audio was only ever in memory, so it is dropped here; a WAV that a crash between
        "write WAV" and "write takes.csv" may have left behind is removed too, so that an
        interrupted take never leaves a WAV.
        """
        undecided = [r for r in self._rows if r["decision"] == ""]
        if undecided:
            new_rows = [
                {**r, "decision": "interrupted"} if r["decision"] == "" else r for r in self._rows
            ]
            self._write_takes(new_rows)  # memory and WAVs change only after this succeeded
            stale = [r["prompt_id"] for r in undecided if not self._decided(r["prompt_id"], "keep")]
            self._rows = new_rows
            for prompt_id in stale:
                self._wav_path(prompt_id).unlink(missing_ok=True)
        self._pending.clear()
        return len(undecided)

    # ---- session lifecycle ---------------------------------------------------------------

    def start(self, track_settings: dict[str, Any], sample_rate: int) -> dict[str, Any]:
        """Start the session, or resume it when it is open (same server or restarted)."""
        if not isinstance(sample_rate, int) or isinstance(sample_rate, bool) or sample_rate <= 0:
            raise BadInputError(f"sample_rate must be a positive integer, got {sample_rate!r}")
        # Every start, new or resume, must come from the raw built-in microphone.
        validate_track(track_settings, sample_rate)
        with self._lock:
            if self._session is None:
                return self._create(track_settings, sample_rate)
            s = self._require_open()
            # One session has one setting: a different rate or different processing flags would
            # make its takes incomparable, so the resume is refused and nothing is changed.
            if sample_rate != s["sample_rate"]:
                raise ConflictError(
                    f"sample rate {sample_rate} differs from the session's {s['sample_rate']}"
                )
            for key in FLAG_KEYS:
                if track_settings.get(key) != s["track_settings"].get(key):
                    raise ConflictError(
                        f"{key} {track_settings.get(key)!r} differs from the session's "
                        f"{s['track_settings'].get(key)!r}"
                    )
            interrupted = self._interrupt_undecided()
            resumed = {**s, "resumes": [*s["resumes"], self._clock().isoformat(timespec="seconds")]}
            self._write_session(resumed)
            self._session = resumed
            self._needs_start = False
            out = self._state()
            out.update(resumed=True, interrupted_takes=interrupted, sample_rate=s["sample_rate"])
            return out

    def _create(self, track_settings: dict[str, Any], sample_rate: int) -> dict[str, Any]:
        assert self._prompts is not None and self._sheet_sha256 is not None
        # Re-scan now, not only at construction: another session may have been created since
        # (a re-saved sheet has a new sha256 but the same prompts).
        _check_prompts_free(self.audio_root, [p.prompt_id for p in self._prompts], self.results_dir)
        now = self._clock()
        session_id = now.strftime("%Y%m%d-%H%M%S")
        directory = self.audio_root / session_id
        if directory.exists():
            # Two sessions in one second would share a directory; make the author retry.
            raise ConflictError(f"{directory} already exists; try again in a second")
        directory.mkdir(parents=True)
        session: dict[str, Any] = {
            "session_id": session_id,
            "status": "open",
            "start": now.isoformat(timespec="seconds"),
            "end": None,
            "resumes": [],
            "closed_early": False,
            "environment": self._environment,
            "device": DEVICE,
            "track_settings": track_settings,
            "sample_rate": sample_rate,
            "thresholds": asdict(self._thresholds),
            "sheet_sha256": self._sheet_sha256,
        }
        self._dir = directory
        # Sidecar first, session.json last: a directory without session.json is not a session,
        # so a crash in between leaves nothing that a later scan would mistake for one.
        planned = [{"order": p.order, "prompt_id": p.prompt_id} for p in self._prompts]
        _atomic_write_text(directory / "planned_prompts.csv", _csv_text(PLANNED_COLUMNS, planned))
        try:
            self._write_takes([])
            self._write_session(session)
        except BaseException:
            self._dir = None  # nothing was started; memory stays as it was
            raise
        self._session = session
        out = self._state()
        out.update(resumed=False, interrupted_takes=0, sample_rate=sample_rate)
        return out

    def end(self, closed_early: bool | None = None) -> dict[str, Any]:
        """End the session: write ``session.json`` ``ended``, then append its ``sessions.csv`` row.

        ``closed_early`` is True when some prompt has neither a keep nor a skip (it is passed
        explicitly by ``close-session``). Order matters: ``ended`` is the fact that a session
        can no longer be resumed, so it is written first; the row follows, once per session id.
        A crash between the two leaves an ended session without a row, which ``record`` and
        ``close-session`` repair at their next start (``repair_sessions_csv``). Memory is set
        only after the write succeeded.
        """
        with self._lock:
            s = self._require_live()
            self._interrupt_undecided()
            if closed_early is None:
                closed_early = self._next_prompt() is not None
            ended = {
                **s,
                "status": "ended",
                "end": self._clock().isoformat(timespec="seconds"),
                "closed_early": closed_early,
            }
            self._write_session(ended)
            self._session = ended
            row = summary_row(ended, self._rows, self._planned_ids, closed_early)
            append_sessions_row(self.results_dir, row)
            return row

    # ---- takes and decisions -------------------------------------------------------------

    def add_take(
        self,
        prompt_id: str,
        sample_rate: int,
        elapsed_ms: float,
        body: bytes,
        arrived: datetime | None = None,
    ) -> dict[str, Any]:
        """Check an uploaded take, record its row (no decision yet) and hold its audio.

        ``arrived`` is the server time at which the upload arrived; ``start_ms`` is that time
        minus ``elapsed_ms``, the server-clock moment the author pressed Record.
        """
        with self._lock:
            s = self._require_live()
            if prompt_id not in self._by_id:
                raise NotFoundError(f"prompt {prompt_id} is not in the sheet")
            if any(r["decision"] == "" for r in self._rows):
                # One take at a time. This also happens when the reply to a take was lost: the
                # row exists but the page never saw it. Reloading marks it interrupted.
                raise ConflictError(
                    "the previous take has no decision yet; reload the page, which marks it "
                    "interrupted and continues"
                )
            nxt = self._next_prompt()
            if nxt is None or nxt.prompt_id != prompt_id:
                raise ConflictError(
                    f"{prompt_id} is not the current prompt "
                    f"({nxt.prompt_id if nxt else 'none left'})"
                )
            if sample_rate != s["sample_rate"]:
                raise ConflictError(
                    f"sample rate {sample_rate} differs from the session's {s['sample_rate']}"
                )
            if len(body) % 4:
                raise BadInputError("body is not a whole number of float32 samples")
            samples = np.frombuffer(body, dtype="<f4").astype(np.float32)
            if not np.isfinite(samples).all():
                raise BadInputError("body holds NaN or infinite samples")
            try:
                result = check_take(
                    samples, sample_rate, elapsed_ms, nxt.word_count, self._thresholds
                )
            except ValueError as e:  # bad sample rate or elapsed_ms
                raise BadInputError(str(e)) from e
            arrival = arrived or self._clock()
            take = 1 + sum(1 for r in self._rows if r["prompt_id"] == prompt_id)
            new_row = {
                "prompt_id": prompt_id,
                "take": str(take),
                "start_ms": str(round(arrival.timestamp() * 1000 - elapsed_ms)),
                "duration_s": f"{result.duration_s:.3f}",
                "elapsed_ms": f"{elapsed_ms:.1f}",
                "gap_ms": f"{result.gap_ms:.1f}" if result.gap_ms is not None else "",
                "peak": f"{result.peak:.5f}",
                "rms_dbfs": f"{result.rms_dbfs:.2f}",
                "check": result.check,
                "reasons": REASON_SEP.join(result.reasons),
                "decision": "",
            }
            # Write first, update memory after: a failed write leaves no row and no held audio.
            new_rows = [*self._rows, new_row]
            self._write_takes(new_rows)
            self._rows = new_rows
            self._pending[(prompt_id, take)] = samples
            return {"take": take, "check": result.to_dict()}

    def decide(self, prompt_id: str, take: int, decision: str) -> dict[str, Any]:
        """Apply the author's decision on an undecided take and return the next prompt."""
        if decision not in DECISIONS:
            raise BadInputError(f"decision must be one of {', '.join(DECISIONS)}")
        with self._lock:
            self._require_live()
            row = next(
                (r for r in self._rows if r["prompt_id"] == prompt_id and r["take"] == str(take)),
                None,
            )
            if row is None:
                raise NotFoundError(f"no take {take} of {prompt_id}")
            if row["decision"] != "":
                raise ConflictError(f"take {take} of {prompt_id} is already {row['decision']}")
            # pass and warn: keep or re-record. fail: re-record or skip. The row stays
            # undecided after a refusal, so the author can still choose a permitted option.
            if decision == "keep" and row["check"] == "fail":
                raise ConflictError("a take that failed its checks cannot be kept")
            if decision == "skip" and row["check"] != "fail":
                raise ConflictError("only a take that failed its checks can be skipped")
            if decision == "keep":
                samples = self._pending.get((prompt_id, take))
                if samples is None:
                    raise ConflictError("the audio of this take is no longer held")
                # WAV first, row second: a crash in between leaves an orphan WAV (removed when
                # the take is marked interrupted), never a "keep" row without audio.
                assert self._session is not None
                _atomic_write_bytes(
                    self._wav_path(prompt_id), _wav_bytes(samples, self._session["sample_rate"])
                )
            # Write first, update memory after: build the new rows, write them, then replace
            # ``self._rows``. A failed write leaves the take undecided and the audio held, so
            # the author can retry; a WAV written for a failed keep is removed again.
            new_rows = [{**r, "decision": decision} if r is row else r for r in self._rows]
            try:
                self._write_takes(new_rows)
            except BaseException:
                if decision == "keep":
                    self._wav_path(prompt_id).unlink(missing_ok=True)
                raise
            self._rows = new_rows
            self._pending.pop((prompt_id, take), None)
            return self._state()

    # ---- read-only views -----------------------------------------------------------------

    def status(self) -> dict[str, Any]:
        with self._lock:
            out = self._state()
            out["status"] = self._session["status"] if self._session else "not_started"
            return out

    @property
    def session_dir(self) -> Path | None:
        return self._dir
