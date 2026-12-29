"""Run keys, the run plan, session files, and run and probe records (S3-M3 T4).

Why: the prototypes (T5-T8) write one JSON record per run attempt, and the
checker, the redaction and the summary all read the same format. Keeping the format and its
validation in one module means a record the checker accepts is one the redaction can make safe:
every key is known, and only two keys ever hold free text (``TEXT_KEYS``), so ``redact`` knows
exactly which strings to clean.

Formats (``docs/tasks/S3-M3-text-entry.md``, T4):

- Run key ``<app>__<variant>__<way>__<method>__<stream>__a<attempt>``; the plan uses the key
  without ``__a<attempt>``. A probe run has way ``probe``, its route as method, stream ``probe``.
- Plan CSV, columns ``PLAN_COLUMNS``, ``yes``/``no`` flags.
- ``session.json``, keys ``SESSION_FIELDS``.
- Run record (``record_type`` ``run``) and probe record (``record_type`` ``probe``), keys
  ``COMMON_FIELDS`` plus ``RUN_FIELDS`` or ``PROBE_FIELDS``; no other key is allowed.

A read-back (``READ_BACK_KEYS``) is one look at the field: ``method`` ``ax``, ``copy`` or ``imk``
with ``text``; ``author`` with ``answer`` ``yes``/``no``; or ``none`` when nothing could read the
field (allowed so that a run of the field expected to fail, T1, can say so).

Free text can sit only under ``TEXT_KEYS``: every other string is an enum value or matches a
closed pattern (a bundle id, a hash, a version, or an identifier without spaces), so nothing an
app shows can hide in a field that ``redact`` does not clean. Error messages name the field and
the rule it breaks, never the value, so that printing them shows no text.

No record holds a filesystem path, a host name or a user name (T4). Every string outside
``TEXT_KEYS`` is checked for home and system paths, ``.local`` host names, and this machine's own
user and host name, read at run time so that no real name is written into the code. Strings
under ``TEXT_KEYS`` are what the field showed (a Terminal prompt shows the user and the host);
they are not rejected here, because the raw record must reach ``check-run``, but ``redact``
removes every word in them that is not test text before a record goes into git.

Standard library only and Python 3.9 syntax, as the rest of the package.
"""

from __future__ import annotations

import csv
import getpass
import json
import re
import socket
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Callable, NamedTuple

from . import streams as st

# T1 app ids, plus TextEdit, the smoke-test app on the Mac mini (T5).
APPS = ("notes", "slack", "notion", "vscode_claude_code", "terminal", "textedit")
VARIANTS = ("std", "zh_input", "secure")
PROBE = "probe"  # the way and the stream of a probe run
PROBE_ROUTES = ("ax", "keys", "imk")
MACHINES = ("macbook_pro", "mac_mini")

TEXT_METHODS = ("ax", "copy", "imk")
READ_METHODS = TEXT_METHODS + ("author", "none")
YES_NO = ("yes", "no")
PROBE_RESULTS = ("yes", "no", "not available")
READ_EXTENTS = ("all", "part", "none")
# Why a run stopped early: the focus check (T5 safety), the author's second hotkey press, or the
# app's own error. Each makes a run invalid (T1, "Invalid runs"), except an error on the field
# expected to fail.
STOPPED_BY = ("focus", "author", "error")
WORD_UNITS = ("word", "sentence")
# T1, latency: the unit is the pasted sentence for the floating ways, the word otherwise.
SENTENCE_UNIT_WAYS = ("floating_at_final", "floating_after_polish")
# T6: the window's screen position comes from Accessibility, else a fixed place.
WINDOW_WAYS = ("floating_at_final", "floating_after_polish", "confirmed_with_window")
WINDOW_SOURCES = ("ax", "fixed")
# T5: how the batch was started: ``open``, by the author (hotkey or menu); ``open_flag``, by the
# command-line flag with nobody asked, which makes it a smoke run (check.py);
# ``open_flag_asked``, by the flag with the author at the screen to answer (T10).
STARTED_BY = ("open", "open_flag", "open_flag_asked")
METHODS = ("keys", "ax", "paste", "imk")

# The only keys whose strings are free text: what the field showed, and notes.
TEXT_KEYS = ("text", "notes")

PLAN_COLUMNS = (
    "run_key",
    "app",
    "variant",
    "way",
    "method",
    "stream",
    "expected_failure",
    "recorded_only",
    "fallback",
)

SESSION_FILE = "session.json"
VERDICT_SUFFIX = ".verdict.json"
FORMAT_VERSION = 1

_SESSION_ID_RE = re.compile(r"^\d{4}-\d{2}-\d{2}_\d+(_pilot)?$")
_ATTEMPT_RE = re.compile(r"^a([1-9]\d*)$")
_BUNDLE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.-]*$")
_VERSION_RE = re.compile(r"^\d+(\.\d+)*$")
_COMMIT_RE = re.compile(r"^[0-9a-f]{7,40}$")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
# An identifier: no space, so no sentence of free text fits in a field that holds one (an
# element id, an action name, an input source id, a version string).
_ID_RE = re.compile(r"^[A-Za-z0-9_.:-]+$")

# Paths that name a user or a machine's layout, and Bonjour host names. A field that is not
# free text has no reason to hold either.
_PATH_RE = re.compile(
    r"/Users/|/home/|/private/|/var/folders/|/Volumes/|~/|file:|\b[\w-]+\.local\b",
    re.IGNORECASE,
)


class RecordError(ValueError):
    """A record, session file, plan or run key that does not follow the format."""


class RunKey(NamedTuple):
    """The parts of a run key; ``attempt`` is None in a plan key."""

    app: str
    variant: str
    way: str
    method: str
    stream: str
    attempt: int | None

    def plan_key(self) -> str:
        return "__".join((self.app, self.variant, self.way, self.method, self.stream))

    def key(self) -> str:
        if self.attempt is None:
            return self.plan_key()
        return f"{self.plan_key()}__a{self.attempt}"


class PlanRow(NamedTuple):
    """One row of the run plan CSV, flags as booleans."""

    run_key: str
    app: str
    variant: str
    way: str
    method: str
    stream: str
    expected_failure: bool
    recorded_only: bool
    fallback: bool

    def is_standard(self) -> bool:
        """A standard run (T1): a standard stream, the standard variant, not a probe."""
        return self.variant == "std" and self.way != PROBE and self.stream in st.STANDARD_STREAMS


# ---------------------------------------------------------------------------------------------
# Run keys
# ---------------------------------------------------------------------------------------------


def make_run_key(
    app: str, variant: str, way: str, method: str, stream: str, attempt: int | None = None
) -> str:
    """Build a run key, checking each part; without ``attempt`` it is the plan key."""
    key = RunKey(app, variant, way, method, stream, attempt)
    problems = _run_key_problems(key)
    if problems:
        raise RecordError("; ".join(problems))
    return key.key()


def _run_key_problems(key: RunKey) -> list[str]:
    out = []
    if key.app not in APPS:
        out.append(f"app is not one of {list(APPS)}")
    if key.variant not in VARIANTS:
        out.append(f"variant is not one of {list(VARIANTS)}")
    if key.way == PROBE:
        if key.method not in PROBE_ROUTES:
            out.append(f"probe route is not one of {list(PROBE_ROUTES)}")
        if key.stream != PROBE:
            out.append("a probe run has stream 'probe'")
    elif key.way in st.WAY_METHODS:
        if key.method not in st.WAY_METHODS[key.way]:
            out.append(f"method is not one of {list(st.WAY_METHODS[key.way])}")
        if key.stream not in st.STREAM_IDS:
            out.append(f"stream is not one of {list(st.STREAM_IDS)}")
    else:
        out.append(f"way is not one of {list(st.WAYS) + [PROBE]}")
    if key.attempt is not None and key.attempt < 1:
        out.append("the attempt counts from 1")
    return out


def parse_run_key(text: str, with_attempt: bool = True) -> RunKey:
    """Split a run key (``with_attempt``) or a plan key into its parts; raises RecordError."""
    parts = text.split("__")
    want = 6 if with_attempt else 5
    if len(parts) != want:
        raise RecordError(f"the run key does not have {want} parts joined by '__'")
    attempt = None
    if with_attempt:
        m = _ATTEMPT_RE.match(parts[5])
        if not m:
            raise RecordError("the run key does not end with __a<attempt>")
        attempt = int(m.group(1))
    key = RunKey(parts[0], parts[1], parts[2], parts[3], parts[4], attempt)
    problems = _run_key_problems(key)
    if problems:
        raise RecordError("the run key: " + "; ".join(problems))
    return key


# ---------------------------------------------------------------------------------------------
# Plan
# ---------------------------------------------------------------------------------------------


def _flag(value: str, where: str) -> bool:
    if value not in YES_NO:
        raise RecordError(f"{where}: not yes or no")
    return value == "yes"


def read_plan(path: Path) -> list[PlanRow]:
    """Read and check the run plan CSV (T9 fills it, T10 adds fallback rows)."""
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if tuple(reader.fieldnames or ()) != PLAN_COLUMNS:
            raise RecordError(f"{path.name}: columns must be {list(PLAN_COLUMNS)}")
        rows = []
        seen = set()
        for n, raw in enumerate(reader, start=2):
            where = f"{path.name} line {n}"
            try:
                key = parse_run_key(raw["run_key"], with_attempt=False)
            except RecordError as exc:
                raise RecordError(f"{where}: {exc}") from exc
            parts = (raw["app"], raw["variant"], raw["way"], raw["method"], raw["stream"])
            if parts != key[:5]:
                raise RecordError(f"{where}: run_key does not match its columns")
            if raw["run_key"] in seen:
                raise RecordError(f"{where}: run_key {raw['run_key']} appears twice")
            seen.add(raw["run_key"])
            row = PlanRow(
                raw["run_key"],
                *parts,
                expected_failure=_flag(raw["expected_failure"], f"{where} expected_failure"),
                recorded_only=_flag(raw["recorded_only"], f"{where} recorded_only"),
                fallback=_flag(raw["fallback"], f"{where} fallback"),
            )
            _check_plan_row(row, where)
            rows.append(row)
    return rows


def _check_plan_row(row: PlanRow, where: str) -> None:
    # The flags follow from the key (T1); a row whose flags disagree would put a run in the
    # wrong table of the summary.
    if row.expected_failure != (row.variant == "secure"):
        raise RecordError(f"{where}: expected_failure is yes exactly for variant secure")
    if row.way != PROBE:
        recorded = row.variant == "zh_input" or row.stream in st.RECORDED_ONLY_STREAMS
        if row.recorded_only != recorded:
            raise RecordError(
                f"{where}: recorded_only is yes exactly for zh_input and the recorded-only streams"
            )
    # T1's fallback rule: standard runs only, the `ax` method.
    if row.fallback and not (row.is_standard() and row.method == "ax"):
        raise RecordError(f"{where}: a fallback row is a standard run with method ax")


# ---------------------------------------------------------------------------------------------
# Field checks
# ---------------------------------------------------------------------------------------------

Check = Callable[[Any, str, list], None]


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _str(pattern: re.Pattern[str] | None = None) -> Check:
    def check(value: Any, where: str, out: list) -> None:
        if not isinstance(value, str) or not value:
            out.append(f"{where}: not a non-empty string")
        elif pattern is not None and not pattern.match(value):
            out.append(f"{where}: does not have the expected form")

    return check


def _any_str(value: Any, where: str, out: list) -> None:
    if not isinstance(value, str):
        out.append(f"{where}: not a string")


def _enum(*values: Any) -> Check:
    def check(value: Any, where: str, out: list) -> None:
        if value not in values:
            out.append(f"{where}: not one of {list(values)}")

    return check


def _bool(value: Any, where: str, out: list) -> None:
    if not isinstance(value, bool):
        out.append(f"{where}: not true or false")


def _int(minimum: int = 0) -> Check:
    def check(value: Any, where: str, out: list) -> None:
        if not _is_int(value) or value < minimum:
            out.append(f"{where}: not an integer >= {minimum}")

    return check


def _number(value: Any, where: str, out: list) -> None:
    if not _is_number(value) or value < 0:
        out.append(f"{where}: not a number >= 0")


def _signed(value: Any, where: str, out: list) -> None:
    # Screen coordinates may be negative on a display left of or above the main one.
    if not _is_number(value):
        out.append(f"{where}: not a number")


def _result(value: Any, where: str, out: list) -> None:
    # An OSStatus-like code, or a short name such as "ok"; never text.
    if not (_is_int(value) or (isinstance(value, str) and _ID_RE.match(value))):
        out.append(f"{where}: not an integer or an identifier")


def _nullable(check: Check) -> Check:
    def wrapped(value: Any, where: str, out: list) -> None:
        if value is not None:
            check(value, where, out)

    return wrapped


def _object(fields: dict[str, Check], optional: tuple[str, ...] = ()) -> Check:
    """An object with exactly ``fields``; keys in ``optional`` may be left out (read as null)."""

    def check(value: Any, where: str, out: list) -> None:
        if not isinstance(value, dict):
            out.append(f"{where}: not an object")
            return
        missing = [k for k in fields if k not in value and k not in optional]
        extra = sorted(set(value) - set(fields))
        if missing:
            out.append(f"{where}: lacks {missing}")
        if extra:
            # An unknown key could hold text that redact does not know to clean.
            out.append(f"{where}: unknown keys {extra}")
        for k, sub in fields.items():
            if k in value:
                sub(value[k], f"{where}.{k}", out)

    return check


def _list(item: Check) -> Check:
    def check(value: Any, where: str, out: list) -> None:
        if not isinstance(value, list):
            out.append(f"{where}: not a list")
            return
        for i, v in enumerate(value):
            item(v, f"{where}[{i}]", out)

    return check


READ_BACK_KEYS = ("t_ms", "event", "method", "text", "answer")


def _read_back(value: Any, where: str, out: list) -> None:
    _object(
        {
            "t_ms": _nullable(_number),
            "event": _nullable(_int()),
            "method": _enum(*READ_METHODS),
            "text": _nullable(_any_str),
            "answer": _nullable(_enum(*YES_NO)),
        },
        optional=("t_ms", "event", "text", "answer"),
    )(value, where, out)
    if not isinstance(value, dict):
        return
    method, text, answer = value.get("method"), value.get("text"), value.get("answer")
    if method in TEXT_METHODS and (text is None or answer is not None):
        out.append(f"{where}: method {method} gives text and no answer")
    if method == "author" and (answer is None or text is not None):
        out.append(f"{where}: method author gives an answer and no text")
    if method == "none" and (text is not None or answer is not None):
        out.append(f"{where}: method none gives neither text nor answer")


def _text_substitution(value: Any, where: str, out: list) -> None:
    # Only switches and counts: the global text replacements themselves would be the author's
    # own text, so they are not recorded, only whether the feature is on.
    if not isinstance(value, dict):
        out.append(f"{where}: not an object")
        return
    for i, (k, v) in enumerate(value.items()):
        if not _ID_RE.match(str(k)):
            out.append(f"{where} key {i}: not a setting name")
        elif not (v is None or isinstance(v, bool) or _is_int(v)):
            out.append(f"{where}.{k}: not true, false, an integer or null")


_FOCUS = _object({"frontmost_app": _str(_BUNDLE_RE), "focused_element": _str(_ID_RE)})

_WORD_TIME = _object(
    {
        "event": _int(),
        "unit": _enum(*WORD_UNITS),
        "text": _any_str,
        "sent_ms": _number,
        "seen_ms": _nullable(_number),
        "revised_away": _bool,
    }
)


def _probe_op(value: Any, where: str, out: list) -> None:
    _object({"result": _enum(*PROBE_RESULTS), "read_back": _nullable(_read_back)})(
        value, where, out
    )


_PROBE_CASE = _object(
    {
        "case_id": _enum(*st.PROBE_CASES),
        "read": _probe_op,
        "select": _probe_op,
        "replace": _probe_op,
        "read_extent": _enum(*READ_EXTENTS),
    }
)

COMMON_FIELDS: dict[str, Check] = {
    "record_type": _enum("run", "probe"),
    "format_version": _enum(FORMAT_VERSION),
    "session_id": _str(_SESSION_ID_RE),
    "run_key": _str(),
    "app_bundle_id": _str(_BUNDLE_RE),
    "app_version": _str(_ID_RE),
    "machine": _enum(*MACHINES),
    "macos_version": _str(_VERSION_RE),
    "prototype_commit": _str(_COMMIT_RE),
    "prototype": _object(
        {
            "bundle_id": _str(_BUNDLE_RE),
            "binary_sha256": _str(_SHA256_RE),
            "started_by": _enum(*STARTED_BY),
        }
    ),
    "accessibility_trusted": _bool,
    "secure_input_at_start": _bool,
    "keyboard_layout": _str(_ID_RE),
    "input_source": _str(_ID_RE),
    "content_before": _read_back,
    "caret_before": _nullable(_int()),
    "content_prepared": _read_back,
    "electron_ax_switch_set": _bool,
    "stopped_by": _nullable(_enum(*STOPPED_BY)),
    "notes": _any_str,
}

RUN_FIELDS: dict[str, Check] = {
    "stream_id": _enum(*st.STREAM_IDS),
    "way": _enum(*st.WAYS),
    "method": _enum(*METHODS),
    "text_substitution": _text_substitution,
    "key_events": _nullable(
        _object({"chars_per_event": _int(1), "target": _str(_ID_RE), "delay_ms": _number})
    ),
    "focus_start": _FOCUS,
    "action_log": _list(
        _object(
            {
                "t_ms": _number,
                "event": _nullable(_int()),
                "action": _str(_ID_RE),
                "frontmost_app": _str(_BUNDLE_RE),
                "focused_element": _str(_ID_RE),
                # T7: what the input client returned for the call, where there is one.
                "result": _nullable(_result),
            },
            optional=("result",),
        )
    ),
    "focus_end": _nullable(_FOCUS),
    "read_backs": _list(_read_back),
    "final_read_back": _read_back,
    "word_times": _nullable(_list(_WORD_TIME)),
    "clipboard": _object(
        {
            # T1 pass condition 3 in one value: true only when the marker's plain-text and
            # private types are both still there and equal after the run.
            "marker_kept": _nullable(_bool),
            "restore_delay_ms": _nullable(_number),
            "change_count": _int(),
        }
    ),
    "undo": _nullable(_object({"steps": _list(_read_back)})),
    "end_selection": _nullable(_object({"location": _int(), "length": _int()})),
    "author_no_text_elsewhere": _nullable(_enum(*YES_NO)),
    "restored": _nullable(_bool),
    # T6: where the window was shown; null for the ways without a window.
    "window_position": _nullable(
        _object({"source": _enum(*WINDOW_SOURCES), "x": _signed, "y": _signed})
    ),
}

PROBE_FIELDS: dict[str, Check] = {
    "route": _enum(*PROBE_ROUTES),
    "cases": _list(_PROBE_CASE),
}

SESSION_FIELDS: dict[str, Check] = {
    "session_id": _str(_SESSION_ID_RE),
    "machine": _enum(*MACHINES),
    "macos_version": _str(_VERSION_RE),
    "prototype_commit": _str(_COMMIT_RE),
    "app_sha256": _str(_SHA256_RE),
    # Null until T7 builds the input method (smoke sessions of T5 and T6).
    "ime_sha256": _nullable(_str(_SHA256_RE)),
    "accessibility_granted": _bool,
}


# ---------------------------------------------------------------------------------------------
# No path, host name or user name
# ---------------------------------------------------------------------------------------------


def _own_names() -> list[str]:
    """This machine's user and host name, lower case, to look for in records.

    Read at run time, so that the real names are never written into the repository; names
    shorter than three characters would match ordinary words and are left out.
    """
    names = []
    try:
        names.append(getpass.getuser())
    except Exception:
        # getpass raises different errors by version when no name is set; none is not an error.
        pass
    try:
        # The first label of the host name: "Someones-MacBook-Pro" of "Someones-MacBook-Pro.local".
        names.append(socket.gethostname().split(".")[0])
    except OSError:
        pass
    return sorted({n.lower() for n in names if len(n) >= 3})


def _strings(obj: Any, where: str) -> Iterator[tuple[str, str]]:
    """Every string of a JSON value outside ``TEXT_KEYS``, object keys included."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield f"{where}.{k} (key)", str(k)
            if k in TEXT_KEYS and isinstance(v, str):
                continue
            yield from _strings(v, f"{where}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _strings(v, f"{where}[{i}]")
    elif isinstance(obj, str):
        yield where, obj


def identity_problems(data: Any, names: list[str] | None = None) -> list[str]:
    """Paths, host names and this machine's names found outside the free-text fields.

    The message names the field, not the string, so that it never prints the name it found.
    """
    own = _own_names() if names is None else names
    # A name counts only as a whole token, so that a host called "mac" does not match the key
    # "macos_version" or the value "mac_mini".
    own_res = [re.compile(rf"(?<![a-z0-9_]){re.escape(n.lower())}(?![a-z0-9_])") for n in own]
    out = []
    for where, text in _strings(data, "record"):
        lower = text.lower()
        if _PATH_RE.search(text):
            out.append(f"{where}: holds a filesystem path or a host name")
        elif any(r.search(lower) for r in own_res):
            out.append(f"{where}: holds this machine's user or host name")
    return out


# ---------------------------------------------------------------------------------------------
# Records and sessions
# ---------------------------------------------------------------------------------------------


def check_record(data: Any) -> list[str]:
    """Every problem of a run or probe record; empty when it follows the format."""
    if not isinstance(data, dict):
        return ["record: not a JSON object"]
    kind = data.get("record_type")
    if kind not in ("run", "probe"):
        return ["record.record_type: not 'run' or 'probe'"]
    fields = dict(COMMON_FIELDS, **(RUN_FIELDS if kind == "run" else PROBE_FIELDS))
    out: list[str] = []
    _object(fields)(data, "record", out)
    if not out:
        try:
            key = parse_run_key(data["run_key"])
        except RecordError as exc:
            out.append(f"record.run_key: {exc}")
        else:
            out += _run_consistency(data, key) if kind == "run" else _probe_consistency(data, key)
    # Always, so that a path is named even in a record with other problems.
    return out + identity_problems(data)


def _run_consistency(data: dict[str, Any], key: RunKey) -> list[str]:
    out = []
    if key.way == PROBE:
        out.append("record.run_key: a probe key in a run record")
        return out
    if (key.way, key.method, key.stream) != (data["way"], data["method"], data["stream_id"]):
        out.append("record: way, method and stream_id do not match the run key")
    if data["focus_end"] is None and data["stopped_by"] is None:
        out.append("record.focus_end: null only when the run stopped early")
    # T5: the final content is read through Accessibility, else copy, else the author's answer;
    # only a run on the field expected to fail may end with no read-back at all, and a run that
    # stopped early, which is invalid anyway: the prototype stops before it can read a field
    # that is not a text field, so such a record must still be accepted and judged.
    final_none = data["final_read_back"]["method"] == "none"
    if final_none and key.variant != "secure" and data["stopped_by"] is None:
        out.append(
            "record.final_read_back: method none only on the field expected to fail"
            " or in a run that stopped early"
        )
    times = data["word_times"]
    if times is not None and not times:
        # A measurable latency needs units to measure; an unreadable field gives null.
        out.append("record.word_times: empty; null when the field could not be read")
    unit = "sentence" if key.way in SENTENCE_UNIT_WAYS else "word"
    for i, w in enumerate(times or []):
        # "Revised away before it was seen" (T1, latency): such a word has no seen time.
        if w["revised_away"] and w["seen_ms"] is not None:
            out.append(f"record.word_times[{i}]: revised away before seen, so seen_ms is null")
        if w["seen_ms"] is not None and w["seen_ms"] < w["sent_ms"]:
            out.append(f"record.word_times[{i}]: seen before it was sent")
        if w["unit"] != unit:
            out.append(f"record.word_times[{i}].unit: {unit} for way {key.way} (T1, latency)")
    if (data["window_position"] is None) == (key.way in WINDOW_WAYS):
        out.append("record.window_position: given exactly for the ways with a window")
    return out


def _probe_consistency(data: dict[str, Any], key: RunKey) -> list[str]:
    out = []
    if key.way != PROBE:
        out.append("record.run_key: a probe record needs way and stream 'probe'")
    elif key.method != data["route"]:
        out.append("record.route: does not match the run key")
    ids = [c["case_id"] for c in data["cases"]]
    if ids != list(st.PROBE_CASES):
        out.append(f"record.cases: must be, in order, {list(st.PROBE_CASES)}")
    return out


def check_session(data: Any) -> list[str]:
    """Every problem of a ``session.json``; empty when it follows the format."""
    # Every field is an enum, a flag or a closed pattern, so no path or name fits in one.
    out: list[str] = []
    _object(SESSION_FIELDS)(data, "session", out)
    return out


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise RecordError(f"{path.name}: cannot read: {exc}") from exc


def load_record(path: Path) -> dict[str, Any]:
    """Read a record and raise RecordError listing every problem."""
    data = read_json(path)
    problems = check_record(data)
    if problems:
        raise RecordError(f"{path.name}: " + "; ".join(problems))
    return dict(data)


def load_session(path: Path) -> dict[str, Any]:
    """Read a ``session.json`` and raise RecordError listing every problem."""
    data = read_json(path)
    problems = check_session(data)
    if problems:
        raise RecordError(f"{path.name}: " + "; ".join(problems))
    return dict(data)


def write_json(path: Path, data: Any) -> None:
    # ensure_ascii off so "café" stays readable; one trailing newline for diffs.
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def is_pilot(session_id: str) -> bool:
    """T10: the pilot session's id ends ``_pilot``; it is kept but never counted."""
    return session_id.endswith("_pilot")


# ---------------------------------------------------------------------------------------------
# Finding files
# ---------------------------------------------------------------------------------------------


def kind_of_file(path: Path) -> str:
    """``session``, ``verdict`` or ``record`` for a JSON file of a runs directory."""
    if path.name == SESSION_FILE:
        return "session"
    if path.name.endswith(VERDICT_SUFFIX):
        return "verdict"
    return "record"


def json_files(paths: list[Path]) -> list[Path]:
    """The JSON files named, and those under the directories named, in a stable order."""
    out: list[Path] = []
    for p in paths:
        if p.is_dir():
            out.extend(sorted(q for q in p.rglob("*.json") if q.is_file()))
        else:
            out.append(p)
    return out
