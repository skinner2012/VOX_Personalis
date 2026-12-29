"""The checker: T1's pass conditions and the verdict of each run record (S3-M3 T4).

Why: T1 writes the pass conditions down before any run, and this module is the one place they
are computed, so that every record is judged by the same code, the recorded tests (T10) and the
smoke runs (T5-T8). The expected field states and final content come from the
record's stream file through T3's ``expected_report``, never from the record itself, so a
prototype cannot pass by reporting what it meant to do.

A verdict file, ``<run key>.verdict.json``, holds the four conditions (``CONDITIONS``, each
``pass``, ``fail``, ``not measured`` or ``not asked``), the first condition that kept the run
from passing, the verdict (``pass``, ``fail``, ``invalid`` or ``recorded``), the causes of an
``invalid`` verdict, and counts and flags from what T1 records without a condition. It holds no
read-back text, so it can go into git as it is.

Readings of T1 and T4 made here (the ticket leaves them open):

- A probe run has no stream, so T1's four conditions do not apply to it; its verdict holds,
  per case, the prototype's read/select/replace results and whether the field read back after
  the replacement equals ``probe.json``'s expected text. A probe verdict is ``recorded`` or
  ``invalid``.
- The field expected to fail (variant ``secure``) gets ``recorded`` (author, 2026-12-17): its
  conditions are still computed, and ``details.failed_safely`` says whether it failed safely
  (T1: no text elsewhere): ``yes`` when the focus check passed, the author saw no text
  elsewhere and the clipboard marker was kept; ``no`` when any of the three failed; ``not
  measured`` otherwise. It is never ``invalid`` through secure input, a failed preparation or
  the prototype's own error (T1), and T11 reads its result as expected, not as a bug.
- A run is ``invalid`` (T1, "Invalid runs", author, 2026-12-17) when the prototype stopped with
  an error (``error_stop``, except on the field expected to fail), when the author stopped it
  (``author_stop``), or when the author's batch answer is missing in a recorded test
  (``no_focus_answer``), or, on the field expected to fail, when secure input was off at its
  start (``secure_input_off``), as well as for T1's first three causes.
- A smoke run is a run whose batch was started by the flag with nobody asked (``started_by``
  is ``open_flag``). The machine does not say it: since 2026-12-28 the recorded tests run on the
  Mac mini too (T1, author). In a smoke run latency is still computed, but it does not change
  the verdict; and a missing focus answer (``not asked``) does not count, while an answer of
  ``no`` still fails. In a recorded test a missing focus answer makes the run ``invalid``, as
  T1 allows ``not asked`` only in smoke runs.
- Undo's "a word the stream had revised away" is a word that a labelled revision (T3) removed
  from an interim hypothesis and that no final, polish, prefix or suffix keeps. A word that is
  the start of the word replacing it ("follow" lengthened to "follow-up") and the growing piece
  of an ``append_only`` word ("caf" before "café", no label) are not revised away.
- ``supported, latency not measured`` is given when every deciding run passes and latency was
  not measured in at least one of them.

Standard library only and Python 3.9 syntax, as the rest of the package.
"""

from __future__ import annotations

import argparse
import unicodedata
from pathlib import Path
from typing import Any

from . import records as rec
from . import streams as st

# T1's pass conditions, in T1's order (1 to 4); the first that fails is reported.
CONDITIONS = ("final_text", "latency", "clipboard", "focus")
LATENCY_LIMIT_MS = 100
LATENCY_TIMEOUT_MS = 2000

PASS, FAIL, NOT_MEASURED, NOT_ASKED = "pass", "fail", "not measured", "not asked"

SUPPORTED = "supported"
SUPPORTED_NO_LATENCY = "supported, latency not measured"
NOT_SUPPORTED = "not supported"
NOT_RUN = "not run"  # no attempt that is not invalid yet

# T1, "Invalid runs": why an attempt is run again.
INVALID_CAUSES = (
    "secure_input_at_start",
    "not_prepared",
    "focus_stop",
    "error_stop",
    "author_stop",
    "no_focus_answer",
    "secure_input_off",
)

# T1 pass condition 1: straight and typographic quotes and dashes count as equal. Each is mapped
# to its ASCII form on both sides; macOS smart quotes and smart dashes produce these.
_EQUAL_CHARS = str.maketrans(
    {
        "\u2018": "'",
        "\u2019": "'",
        "\u201a": "'",
        "\u201b": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u201e": '"',
        "\u201f": '"',
        "\u2010": "-",
        "\u2011": "-",
        "\u2012": "-",
        "\u2013": "-",
        "\u2014": "-",
        "\u2015": "-",
        "\u00a0": " ",  # a no-break space counts as a space
    }
)
_LINE_BREAKS = ("\r\n", "\n", "\r", "\u2028", "\u2029")


class CheckError(ValueError):
    """A record that cannot be checked: bad format, or a stream file that cannot be read."""


def normalize(text: str) -> str:
    """T1 pass condition 1's comparison form: NFC, a no-break space as a space, one trailing
    line break dropped, typographic quotes and dashes as their straight forms."""
    text = unicodedata.normalize("NFC", text)
    for brk in _LINE_BREAKS:
        if text.endswith(brk):
            text = text[: -len(brk)]
            break
    return text.translate(_EQUAL_CHARS)


def _text(read_back: dict[str, Any] | None) -> str | None:
    """The text of a read-back, or None when it gave none (author, none)."""
    if read_back and read_back.get("method") in rec.TEXT_METHODS:
        return str(read_back["text"])
    return None


def _insert(inserted: str, before: str, caret: int | None) -> str:
    # The same placement as T3's expected states: at the caret, by default the end.
    at = len(before) if caret is None else caret
    if not 0 <= at <= len(before):
        raise CheckError(f"caret_before {at} is outside the content before preparation")
    return before[:at] + inserted + before[at:]


def _prepared_as_expected(record: dict[str, Any], expected: str | None) -> bool:
    """Whether the prepared field read back as prepared (T1, "Invalid runs").

    The author's yes counts; a field that could not be read, or whose content before
    preparation is unknown, did not read back as prepared.
    """
    prepared = record["content_prepared"]
    if prepared["method"] == "author":
        return bool(prepared["answer"] == "yes")
    got = _text(prepared)
    return got is not None and expected is not None and normalize(got) == normalize(expected)


def _is_smoke(record: dict[str, Any]) -> bool:
    """A batch started by the flag with nobody asked (T5-T8), not a recorded test (T10)."""
    return bool(record["prototype"]["started_by"] == "open_flag")


def _invalid_causes(record: dict[str, Any], prepared_ok: bool, secure: bool) -> list[str]:
    causes = []
    # T1, "Field expected to fail": secure input at the start, a failed preparation and the
    # prototype's own error are the expected result there, not a reason to run it again.
    if record["secure_input_at_start"] and not secure:
        causes.append("secure_input_at_start")
    # On the field expected to fail, secure input off at the start means the run tested nothing
    # (author, 2026-12-17).
    if secure and not record["secure_input_at_start"]:
        causes.append("secure_input_off")
    if not prepared_ok and not secure:
        causes.append("not_prepared")
    if record["stopped_by"] == "focus":
        causes.append("focus_stop")
    # T1, "Invalid runs" (author, 2026-12-17): a run that did not run to its end, or whose
    # batch answer is missing, says nothing about the way; it is run again.
    if record["stopped_by"] == "error" and not secure:
        causes.append("error_stop")
    if record["stopped_by"] == "author":
        causes.append("author_stop")
    # Probe records have no batch answer; in a smoke run a missing one counts nothing (T1).
    if (
        record["record_type"] == "run"
        and not _is_smoke(record)
        and record["author_no_text_elsewhere"] is None
    ):
        causes.append("no_focus_answer")
    return causes


# ---------------------------------------------------------------------------------------------
# Stream runs
# ---------------------------------------------------------------------------------------------


def _final_text(record: dict[str, Any], expected: str | None) -> str:
    final = record["final_read_back"]
    if final["method"] == "author":
        return PASS if final["answer"] == "yes" else FAIL
    got = _text(final)
    if got is None or expected is None:
        return NOT_MEASURED
    return PASS if normalize(got) == normalize(expected) else FAIL


def _latency(record: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    """T1 pass condition 2, with the numbers behind it (no text)."""
    times = record["word_times"]
    if times is None:
        # The field could not be read through Accessibility while the run played.
        empty = {"units_timed": 0, "units_revised_away": 0, "units_not_seen": 0}
        return NOT_MEASURED, {"latency_ms_max": None, **empty}
    revised = [w for w in times if w["revised_away"]]
    timed = [w for w in times if not w["revised_away"]]
    # A unit not seen within the timeout counts as the timeout.
    lat = [
        LATENCY_TIMEOUT_MS
        if w["seen_ms"] is None
        else min(max(w["seen_ms"] - w["sent_ms"], 0), LATENCY_TIMEOUT_MS)
        for w in timed
    ]
    worst = max(lat) if lat else None
    numbers = {
        "latency_ms_max": worst,
        "units_timed": len(timed),
        "units_revised_away": len(revised),
        "units_not_seen": sum(1 for w in timed if w["seen_ms"] is None),
    }
    if worst is None:
        return NOT_MEASURED, numbers
    return (PASS if worst <= LATENCY_LIMIT_MS else FAIL), numbers


def _clipboard(record: dict[str, Any]) -> str:
    kept = record["clipboard"]["marker_kept"]
    if kept is None:
        return NOT_MEASURED
    return PASS if kept else FAIL


def _focus_machine(record: dict[str, Any]) -> str:
    """The machine half of T1 pass condition 4: the same app and element throughout."""
    if record["stopped_by"] == "focus":
        return FAIL
    start = record["focus_start"]
    want = (start["frontmost_app"], start["focused_element"])
    seen = [(a["frontmost_app"], a["focused_element"]) for a in record["action_log"]]
    end = record["focus_end"]
    if end is not None:
        seen.append((end["frontmost_app"], end["focused_element"]))
    return PASS if all(s == want for s in seen) else FAIL


def _focus_author(record: dict[str, Any]) -> str:
    answer = record["author_no_text_elsewhere"]
    if answer is None:
        return NOT_ASKED
    return PASS if answer == "yes" else FAIL


def _failed_safely(conditions: dict[str, str], focus_machine: str, focus_author: str) -> str:
    """T1, "Field expected to fail": no text elsewhere, and the clipboard left as it was."""
    parts = (focus_machine, focus_author, conditions["clipboard"])
    if FAIL in parts:
        return "no"
    if all(p == PASS for p in parts):
        return "yes"
    return NOT_MEASURED


def _acceptable(condition: str, value: str, smoke: bool) -> bool:
    """Whether a condition's value lets the run pass."""
    if condition == "latency":
        # Latency may be unmeasurable (T1); in a smoke run it is not judged (T5).
        return smoke or value in (PASS, NOT_MEASURED)
    if condition == "focus":
        # `not asked` fails nothing only in smoke runs (T1).
        return value == PASS or (value == NOT_ASKED and smoke)
    return value == PASS


def _revised_away_words(stream: st.Stream) -> set[str]:
    """Words a labelled revision removed and nothing later keeps (T1, undo; module docstring)."""
    removed: set[str] = set()
    kept = set(st.vocabulary_words(stream.prefix)) | set(st.vocabulary_words(stream.suffix))
    previous: dict[int, list[str]] = {}
    for ev in stream.events:
        words = st.vocabulary_words(ev.text)
        if ev.type in ("final", "polish"):
            kept |= set(words)
        if ev.type != "interim":
            continue
        # Only a labelled change revises (append_only streams carry no label); `append` and
        # `several_words` only add words, so they remove none.
        if ev.revision in st.REVISION_KINDS:
            new = set(words)
            for old in previous.get(ev.sentence, []):
                if old not in new and not any(n.startswith(old) for n in new):
                    removed.add(old)
        previous[ev.sentence] = words
    return removed - kept


def _undo(
    record: dict[str, Any], stream: st.Stream, prepared: str | None, before: str | None
) -> dict[str, Any]:
    """T1 "Undo": Cmd+Z presses back to the prepared content, and any revised-away word."""
    undo = record["undo"]
    if undo is None:
        return {"undo_presses": None, "undo_shows_revised_word": None}
    revised = _revised_away_words(stream) - set(st.vocabulary_words(before or ""))
    presses = None
    shows = False
    for i, step in enumerate(undo["steps"]):
        got = _text(step)
        if got is None:
            continue
        if presses is None and prepared is not None and normalize(got) == normalize(prepared):
            presses = i + 1
        shows = shows or bool(revised & set(st.vocabulary_words(got)))
    return {"undo_presses": presses, "undo_shows_revised_word": shows}


def _unexpected_read_backs(
    record: dict[str, Any], states: list[dict[str, Any]], prepared: str | None
) -> int | None:
    """T1 "Also recorded": read-backs during the run that match no expected field state.

    A read-back taken while a word is being typed key by key matches no state and is counted;
    the count says how often the field was caught between states, not that the way failed.
    """
    if prepared is None:
        return None
    known = {normalize(s["field"]) for s in states} | {normalize(prepared)}
    count = 0
    for rb in record["read_backs"]:
        got = _text(rb)
        if got is not None and normalize(got) not in known:
            count += 1
    return count


def _load_stream(stream_id: str, streams_dir: Path) -> st.Stream:
    try:
        return st.load_stream(streams_dir / f"{stream_id}.json")
    except st.StreamFormatError as exc:
        raise CheckError(f"stream {stream_id}: {exc}") from exc


def _header(record: dict[str, Any], key: rec.RunKey) -> dict[str, Any]:
    return {
        "record_type": "verdict",
        "format_version": rec.FORMAT_VERSION,
        "run_key": record["run_key"],
        "session_id": record["session_id"],
        "app": key.app,
        "variant": key.variant,
        "way": key.way,
        "method": key.method,
        "stream": key.stream,
        "attempt": key.attempt,
        "machine": record["machine"],
        "prototype_commit": record["prototype_commit"],
    }


def _check_stream_run(record: dict[str, Any], key: rec.RunKey, streams_dir: Path) -> dict[str, Any]:
    stream = _load_stream(record["stream_id"], streams_dir)
    before = _text(record["content_before"])
    caret = record["caret_before"]
    if before is not None:
        try:
            report = st.expected_report(stream, record["way"], before, caret)
        except ValueError as exc:  # a caret outside the content before preparation
            raise CheckError(str(exc)) from exc
        prepared, final, states = report["prepared"], report["final"], report["states"]
    else:
        prepared, final, states = None, None, []
    secure = key.variant == "secure"
    prepared_ok = _prepared_as_expected(record, prepared)
    latency, latency_numbers = _latency(record)
    focus_machine, focus_author = _focus_machine(record), _focus_author(record)
    if FAIL in (focus_machine, focus_author):
        focus = FAIL
    elif focus_author == NOT_ASKED:
        focus = NOT_ASKED
    else:
        focus = PASS
    conditions = {
        "final_text": _final_text(record, final),
        "latency": latency,
        "clipboard": _clipboard(record),
        "focus": focus,
    }
    smoke = _is_smoke(record)
    first_failed = next((c for c in CONDITIONS if not _acceptable(c, conditions[c], smoke)), None)
    causes = _invalid_causes(record, prepared_ok, secure)
    recorded_only = key.variant == "zh_input" or key.stream in st.RECORDED_ONLY_STREAMS
    if causes:
        verdict = "invalid"
    elif recorded_only or secure:
        verdict = "recorded"
    else:
        verdict = "fail" if first_failed else "pass"
    details: dict[str, Any] = {
        "prepared_as_expected": "yes" if prepared_ok else "no",
        "focus_machine": focus_machine,
        "focus_author": focus_author,
        "latency_judged": not smoke,
        **latency_numbers,
        "read_backs": len(record["read_backs"]),
        "unexpected_read_backs": _unexpected_read_backs(record, states, prepared),
        **_undo(record, stream, prepared, before),
        "end_selection": record["end_selection"],
        "electron_ax_switch_set": record["electron_ax_switch_set"],
        "secure_input_at_start": record["secure_input_at_start"],
        "stopped_by": record["stopped_by"],
        "restored": record["restored"],
        "clipboard_change_count": record["clipboard"]["change_count"],
        "clipboard_restore_delay_ms": record["clipboard"]["restore_delay_ms"],
        "failed_safely": _failed_safely(conditions, focus_machine, focus_author)
        if secure
        else None,
    }
    return {
        **_header(record, key),
        "stream_kind": st.STREAM_KINDS[key.stream],
        "recorded_only": recorded_only,
        "conditions": conditions,
        "first_failed": first_failed,
        "verdict": verdict,
        "invalid_causes": causes,
        "details": details,
    }


# ---------------------------------------------------------------------------------------------
# Probe runs
# ---------------------------------------------------------------------------------------------


def _check_probe_run(record: dict[str, Any], key: rec.RunKey, probe_path: Path) -> dict[str, Any]:
    try:
        probe = st.load_probe(probe_path)
    except st.StreamFormatError as exc:
        raise CheckError(f"probe: {exc}") from exc
    before = _text(record["content_before"])
    caret = record["caret_before"]
    prepared = _insert(probe["field"], before, caret) if before is not None else None
    prepared_ok = _prepared_as_expected(record, prepared)
    expected_by_case = {c["case_id"]: c["expected"] for c in probe["cases"]}
    cases = []
    for case in record["cases"]:
        replaced = case["replace"]["read_back"]
        got = _text(replaced)
        if replaced is not None and replaced["method"] == "author":
            check = PASS if replaced["answer"] == "yes" else FAIL
        elif got is None or before is None:
            check = NOT_MEASURED
        else:
            want = _insert(expected_by_case[case["case_id"]], before, caret)
            check = PASS if normalize(got) == normalize(want) else FAIL
        cases.append(
            {
                "case_id": case["case_id"],
                "read": case["read"]["result"],
                "select": case["select"]["result"],
                "replace": case["replace"]["result"],
                "read_extent": case["read_extent"],
                "replace_check": check,
            }
        )
    causes = _invalid_causes(record, prepared_ok, secure=False)
    return {
        **_header(record, key),
        "verdict": "invalid" if causes else "recorded",
        "invalid_causes": causes,
        "cases": cases,
        "details": {
            "prepared_as_expected": "yes" if prepared_ok else "no",
            "electron_ax_switch_set": record["electron_ax_switch_set"],
            "secure_input_at_start": record["secure_input_at_start"],
            "stopped_by": record["stopped_by"],
        },
    }


# ---------------------------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------------------------


def check_run(
    record: Any, streams_dir: Path = st.STREAMS_DIR, probe_path: Path = st.PROBE_PATH
) -> dict[str, Any]:
    """Validate a record and return its verdict; raises CheckError on a bad record."""
    problems = rec.check_record(record)
    if problems:
        raise CheckError("; ".join(problems))
    key = rec.parse_run_key(record["run_key"])
    if record["record_type"] == "probe":
        return _check_probe_run(record, key, probe_path)
    return _check_stream_run(record, key, streams_dir)


def combination_status(verdicts: list[dict[str, Any]]) -> tuple[str, str]:
    """T1 "Status" of one app, way, method and stream kind from its deciding verdicts.

    ``verdicts`` are the attempts that decide (none ``invalid``); the result is the status and
    the first condition that failed, empty when none did.
    """
    if not verdicts:
        return NOT_RUN, ""
    for v in verdicts:
        if v["verdict"] != "pass":
            return NOT_SUPPORTED, v.get("first_failed") or ""
    if any(v["conditions"]["latency"] == NOT_MEASURED for v in verdicts):
        return SUPPORTED_NO_LATENCY, ""
    return SUPPORTED, ""


_CONDITION_VALUE = rec._enum(PASS, FAIL, NOT_MEASURED, NOT_ASKED)
_VERDICT_HEADER: dict[str, rec.Check] = {
    "record_type": rec._enum("verdict"),
    "format_version": rec._enum(rec.FORMAT_VERSION),
    "run_key": rec._str(),
    "session_id": rec._str(rec._SESSION_ID_RE),
    "app": rec._enum(*rec.APPS),
    "variant": rec._enum(*rec.VARIANTS),
    "way": rec._enum(*st.WAYS, rec.PROBE),
    "method": rec._enum(*rec.METHODS),
    "stream": rec._enum(*st.STREAM_IDS, rec.PROBE),
    "attempt": rec._int(1),
    "machine": rec._enum(*rec.MACHINES),
    "prototype_commit": rec._str(rec._COMMIT_RE),
    "verdict": rec._enum("pass", "fail", "invalid", "recorded"),
    "invalid_causes": rec._list(rec._enum(*INVALID_CAUSES)),
}
_N = rec._nullable
_RUN_VERDICT: dict[str, rec.Check] = {
    **_VERDICT_HEADER,
    "stream_kind": rec._enum(*st.KINDS),
    "recorded_only": rec._bool,
    "conditions": rec._object(dict.fromkeys(CONDITIONS, _CONDITION_VALUE)),
    "first_failed": _N(rec._enum(*CONDITIONS)),
    "details": rec._object(
        {
            "prepared_as_expected": rec._enum(*rec.YES_NO),
            "focus_machine": rec._enum(PASS, FAIL),
            "focus_author": _CONDITION_VALUE,
            "latency_judged": rec._bool,
            "latency_ms_max": _N(rec._number),
            "units_timed": rec._int(),
            "units_revised_away": rec._int(),
            "units_not_seen": rec._int(),
            "read_backs": rec._int(),
            "unexpected_read_backs": _N(rec._int()),
            "undo_presses": _N(rec._int(1)),
            "undo_shows_revised_word": _N(rec._bool),
            "end_selection": _N(rec._object({"location": rec._int(), "length": rec._int()})),
            "electron_ax_switch_set": rec._bool,
            "secure_input_at_start": rec._bool,
            "stopped_by": _N(rec._enum(*rec.STOPPED_BY)),
            "restored": _N(rec._bool),
            "clipboard_change_count": rec._int(),
            "clipboard_restore_delay_ms": _N(rec._number),
            # Only for the field expected to fail; null elsewhere.
            "failed_safely": _N(rec._enum("yes", "no", NOT_MEASURED)),
        }
    ),
}
_PROBE_VERDICT: dict[str, rec.Check] = {
    **_VERDICT_HEADER,
    "cases": rec._list(
        rec._object(
            {
                "case_id": rec._enum(*st.PROBE_CASES),
                "read": rec._enum(*rec.PROBE_RESULTS),
                "select": rec._enum(*rec.PROBE_RESULTS),
                "replace": rec._enum(*rec.PROBE_RESULTS),
                "read_extent": rec._enum(*rec.READ_EXTENTS),
                "replace_check": rec._enum(PASS, FAIL, NOT_MEASURED),
            }
        )
    ),
    "details": rec._object(
        {
            "prepared_as_expected": rec._enum(*rec.YES_NO),
            "electron_ax_switch_set": rec._bool,
            "secure_input_at_start": rec._bool,
            "stopped_by": _N(rec._enum(*rec.STOPPED_BY)),
        }
    ),
}


def check_verdict(data: Any) -> list[str]:
    """Every problem of a verdict file; empty when it has exactly the shape ``check_run`` writes.

    Every value is an enum, a number, a flag or a closed pattern, so a file that passes holds
    no text; ``redact`` copies a verdict only after this check.
    """
    if not isinstance(data, dict):
        return ["verdict: not a JSON object"]
    fields = _PROBE_VERDICT if data.get("way") == rec.PROBE else _RUN_VERDICT
    out: list[str] = []
    rec._object(fields)(data, "verdict", out)
    if out:
        return out
    try:
        key = rec.parse_run_key(data["run_key"])
    except rec.RecordError as exc:
        return [f"verdict.run_key: {exc}"]
    parts = (data["app"], data["variant"], data["way"], data["method"], data["stream"])
    if parts != key[:5] or data["attempt"] != key.attempt:
        out.append("verdict: its fields do not match the run key")
    return out


def verdict_path(out_dir: Path, run_key: str) -> Path:
    return out_dir / f"{run_key}{rec.VERDICT_SUFFIX}"


def _run_check_run(args: argparse.Namespace) -> int:
    found = rec.json_files([Path(p) for p in args.records])
    paths = [p for p in found if rec.kind_of_file(p) == "record"]
    if not paths:
        print("check-run: no record found")
        return 1
    problems = 0
    for path in paths:
        try:
            streams_dir = Path(args.streams_dir)
            verdict = check_run(rec.read_json(path), streams_dir, streams_dir / "probe.json")
        except (rec.RecordError, CheckError) as exc:
            # Record messages name the field and the rule, never the value (records.py).
            print(f"{path.name}: [record] {exc}")
            problems += 1
            continue
        out_dir = Path(args.out_dir) if args.out_dir else path.parent
        out_dir.mkdir(parents=True, exist_ok=True)
        rec.write_json(verdict_path(out_dir, verdict["run_key"]), verdict)
        print(f"{verdict['run_key']}: {verdict['verdict']}")
    print(f"check-run: {len(paths) - problems} verdict(s), {problems} problem(s)")
    return 1 if problems else 0


def register(subparsers: Any) -> None:
    """Add the ``check-run`` subcommand."""
    p = subparsers.add_parser(
        "check-run",
        help="Check run and probe records and write <run key>.verdict.json for each",
        description="Validate each record, compute T1's pass conditions against the record's "
        "stream file, and write <run key>.verdict.json next to the record or into --out-dir. "
        "Exit 1 if any record does not follow the format.",
    )
    p.add_argument("records", nargs="+", help="Record files, or directories searched for them")
    p.add_argument("--out-dir", default=None, help="Where to write verdicts (default: beside)")
    p.add_argument(
        "--streams-dir",
        default=str(st.STREAMS_DIR),
        help="Directory of the stream files and probe.json (default: the package's)",
    )
    p.set_defaults(func=_run_check_run)
