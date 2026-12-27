"""Tests for the run key, plan, session and record formats (S3-M3 T4, ``records.py``).

The fixtures are small hand-written records, not prototype output: they show the format T5-T8
write, and each rejection test breaks one thing in an otherwise valid record. Fake paths use
``/Users/someone``, never a real machine's names.
"""

import ast
import copy
import sys
from pathlib import Path
from typing import Any

import pytest
from text_entry import records as rec

REPO_ROOT = Path(__file__).resolve().parents[1]
MODULE = REPO_ROOT / "scripts" / "text_entry" / "records.py"

SHA = "0" * 64
FIELD = "Start of the note.  End of the note."


def read_back(text: str | None = None, method: str = "ax", **extra: Any) -> dict[str, Any]:
    out: dict[str, Any] = {"method": method, **extra}
    if text is not None:
        out["text"] = text
    return out


def common(record_type: str, run_key: str) -> dict[str, Any]:
    return {
        "record_type": record_type,
        "format_version": 1,
        "session_id": "2026-12-20_1",
        "run_key": run_key,
        "app_bundle_id": "com.apple.Notes",
        "app_version": "4.11",
        "machine": "macbook_pro",
        "macos_version": "15.2",
        "prototype_commit": "b3048af",
        "prototype": {
            "bundle_id": "org.example.textentry",
            "binary_sha256": SHA,
            "started_by": "open",
        },
        "accessibility_trusted": True,
        "secure_input_at_start": False,
        "keyboard_layout": "com.apple.keylayout.ABC",
        "input_source": "com.apple.keylayout.ABC",
        "content_before": read_back(""),
        "caret_before": None,
        "content_prepared": read_back(FIELD),
        "electron_ax_switch_set": False,
        "stopped_by": None,
        "notes": "",
    }


FOCUS = {"frontmost_app": "com.apple.Notes", "focused_element": "AXTextArea:1"}


def run_record() -> dict[str, Any]:
    return {
        **common("run", "notes__std__interim__keys__append_only__a1"),
        "stream_id": "append_only",
        "way": "interim",
        "method": "keys",
        "text_substitution": {"NSAutomaticQuoteSubstitutionEnabled": True},
        "key_events": {"chars_per_event": 1, "target": "pid", "delay_ms": 2},
        "focus_start": dict(FOCUS),
        "action_log": [{"t_ms": 0, "event": 0, "action": "type", **FOCUS}],
        "focus_end": dict(FOCUS),
        "read_backs": [read_back("Start of the note. So End of the note.", t_ms=20, event=0)],
        "final_read_back": read_back("Start of the note. So. End of the note.", method="copy"),
        "word_times": [
            {
                "event": 0,
                "unit": "word",
                "text": "So",
                "sent_ms": 0,
                "seen_ms": 15,
                "revised_away": False,
            }
        ],
        "clipboard": {"marker_kept": True, "restore_delay_ms": None, "change_count": 0},
        "undo": {"steps": [read_back(FIELD)]},
        "end_selection": {"location": 40, "length": 0},
        "author_no_text_elsewhere": "yes",
        "restored": True,
        "window_position": None,
    }


def probe_op(result: str = "yes", text: str | None = None) -> dict[str, Any]:
    return {"result": result, "read_back": read_back(text) if text is not None else None}


def probe_record() -> dict[str, Any]:
    cases = [
        {
            "case_id": case_id,
            "read": probe_op(text="Start of the note."),
            "select": probe_op(text="note"),
            "replace": probe_op(text="Start of the draft."),
            "read_extent": "all",
        }
        for case_id in ("prefix_word", "prefix_span", "dictated_word")
    ]
    return {**common("probe", "notes__std__probe__ax__probe__a1"), "route": "ax", "cases": cases}


# ---------------------------------------------------------------------------------------------
# T4 acceptance
# ---------------------------------------------------------------------------------------------


def test_a_valid_run_record_is_accepted() -> None:
    assert rec.check_record(run_record()) == []


def test_a_valid_probe_record_is_accepted() -> None:
    assert rec.check_record(probe_record()) == []


def test_a_record_holding_a_home_directory_path_is_rejected(tmp_path: Path) -> None:
    data = run_record()
    data["focus_start"]["focused_element"] = "/Users/someone/Documents"
    problems = rec.check_record(data)
    # The closed pattern refuses it, and the path check names it as a path.
    assert problems == [
        "record.focus_start.focused_element: does not have the expected form",
        "record.focus_start.focused_element: holds a filesystem path or a host name",
    ]
    path = tmp_path / "record.json"
    rec.write_json(path, data)
    with pytest.raises(rec.RecordError, match="filesystem path"):
        rec.load_record(path)


def test_records_imports_only_the_standard_library() -> None:
    tree = ast.parse(MODULE.read_text(encoding="utf-8"), feature_version=(3, 9))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names = [node.module]
        else:
            continue
        for name in names:
            assert name.split(".")[0] in sys.stdlib_module_names | {"__future__"}, name


# ---------------------------------------------------------------------------------------------
# More of the format
# ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize("value", ["file:x", "someones-macbook.local", "Someones-MacBook.LOCAL"])
def test_paths_and_host_names_that_fit_an_identifier_are_rejected(value: str) -> None:
    data = run_record()
    data["action_log"][0]["focused_element"] = value
    assert rec.check_record(data) == [
        "record.action_log[0].focused_element: holds a filesystem path or a host name"
    ]


def _set(path: tuple[Any, ...], value: Any) -> Any:
    def mutate(d: dict[str, Any]) -> None:
        target: Any = d
        for k in path[:-1]:
            target = target[k]
        target[path[-1]] = value

    return mutate


FREE_TEXT = "Dear Zelda, see you"
CLOSED_FIELDS = [
    ("focus_start", "focused_element"),
    ("focus_end", "frontmost_app"),
    ("action_log", 0, "action"),
    ("action_log", 0, "frontmost_app"),
    ("action_log", 0, "focused_element"),
    ("key_events", "target"),
    ("app_version",),
    ("keyboard_layout",),
    ("input_source",),
    ("prototype", "started_by"),
]


@pytest.mark.parametrize("path", CLOSED_FIELDS, ids=[".".join(map(str, p)) for p in CLOSED_FIELDS])
def test_fields_outside_the_free_text_hold_no_free_text(path: tuple[Any, ...]) -> None:
    # Only TEXT_KEYS are redacted, so every other string has a closed form (records.py).
    data = run_record()
    _set(path, FREE_TEXT)(data)
    problems = rec.check_record(data)
    assert len(problems) == 1, problems
    assert problems[0].startswith("record." + ".".join(map(str, path)).replace(".0", "[0]"))
    assert "Zelda" not in problems[0]  # the message names the field, not the value


def test_text_substitution_names_hold_no_free_text() -> None:
    data = run_record()
    data["text_substitution"] = {FREE_TEXT: True}
    assert rec.check_record(data) == ["record.text_substitution key 0: not a setting name"]


def test_window_position_and_action_results_validate() -> None:
    data = run_record()
    data["run_key"] = "notes__std__confirmed_with_window__keys__append_only__a1"
    data["way"] = "confirmed_with_window"
    data["window_position"] = {"source": "ax", "x": -120.5, "y": 300}
    data["action_log"][0]["result"] = "ok"
    data["action_log"].append(dict(data["action_log"][0], result=0))
    data["action_log"].append(dict(data["action_log"][0], result=None))
    assert rec.check_record(data) == []
    data["window_position"]["source"] = "guess"
    data["action_log"][0]["result"] = "two words"
    assert rec.check_record(data) == [
        "record.action_log[0].result: not an integer or an identifier",
        "record.window_position.source: not one of ['ax', 'fixed']",
    ]
    data = run_record()
    data["window_position"] = {"source": "fixed", "x": 0, "y": 0}
    assert rec.check_record(data) == [
        "record.window_position: given exactly for the ways with a window"
    ]


def _word(**changes: Any) -> Any:
    def mutate(d: dict[str, Any]) -> None:
        d["word_times"][0].update(changes)

    return mutate


RECORD_RULES = [
    (_word(unit="sentence"), "record.word_times[0].unit: word for way interim (T1, latency)"),
    (_word(sent_ms=30), "record.word_times[0]: seen before it was sent"),  # seen at 15 ms
    (
        _word(revised_away=True),
        "record.word_times[0]: revised away before seen, so seen_ms is null",
    ),
    (_set(("word_times",), []), "record.word_times: empty; null when the field could not be read"),
    (_set(("focus_end",), None), "record.focus_end: null only when the run stopped early"),
    (
        _set(("read_backs", 0), {"method": "ax"}),
        "record.read_backs[0]: method ax gives text and no answer",
    ),
    (
        _set(("read_backs", 0), {"method": "none", "text": "x"}),
        "record.read_backs[0]: method none gives neither text nor answer",
    ),
]


@pytest.mark.parametrize(("mutate", "message"), RECORD_RULES, ids=[m for _, m in RECORD_RULES])
def test_each_consistency_rule_rejects(mutate: Any, message: str) -> None:
    data = run_record()
    mutate(data)
    assert rec.check_record(data) == [message]


def test_a_floating_way_times_sentences() -> None:
    data = run_record()
    data["run_key"] = "notes__std__floating_at_final__keys__append_only__a1"
    data["way"] = "floating_at_final"
    data["window_position"] = {"source": "fixed", "x": 0, "y": 0}
    assert rec.check_record(data) == [
        "record.word_times[0].unit: sentence for way floating_at_final (T1, latency)"
    ]
    data["word_times"][0]["unit"] = "sentence"
    assert rec.check_record(data) == []


def test_a_probe_route_must_match_the_run_key() -> None:
    data = probe_record()
    data["route"] = "keys"
    assert rec.check_record(data) == ["record.route: does not match the run key"]


def test_this_machines_names_are_found_as_whole_tokens_only() -> None:
    data = {"bundle": "org.someone.app", "machine": "mac_mini", "macos_version": "15.2"}
    assert rec.identity_problems(data, names=["someone", "mac"]) == [
        "record.bundle: holds this machine's user or host name"
    ]


def test_free_text_fields_are_left_to_redact() -> None:
    # A Terminal prompt shows the user and host; the raw record must still reach check-run.
    data = run_record()
    data["notes"] = "/Users/someone saw nothing odd"
    data["read_backs"][0]["text"] = "someone@host.local ~ %"
    assert rec.check_record(data) == []


def test_an_unknown_key_is_rejected() -> None:
    # Only TEXT_KEYS are redacted, so a key outside the format could carry text out.
    data = run_record()
    data["window_text"] = "anything"
    assert rec.check_record(data) == ["record: unknown keys ['window_text']"]


def test_run_key_must_match_the_record() -> None:
    data = run_record()
    data["method"] = "ax"
    assert rec.check_record(data) == ["record: way, method and stream_id do not match the run key"]


def test_read_back_methods_carry_text_or_an_answer() -> None:
    data = run_record()
    data["final_read_back"] = {"method": "author", "text": "x"}
    assert rec.check_record(data) == [
        "record.final_read_back: method author gives an answer and no text"
    ]
    data["final_read_back"] = {"method": "none"}
    assert rec.check_record(data) == [
        "record.final_read_back: method none only on the field expected to fail"
        " or in a run that stopped early"
    ]
    # A run that stopped early may end unread (the prototype refuses a field it cannot read).
    data["stopped_by"] = "error"
    assert rec.check_record(data) == []


def test_run_keys_round_trip() -> None:
    key = rec.make_run_key("slack", "std", "confirmed", "keys", "revising", 2)
    assert key == "slack__std__confirmed__keys__revising__a2"
    parsed = rec.parse_run_key(key)
    assert parsed.attempt == 2
    assert parsed.plan_key() == "slack__std__confirmed__keys__revising"
    assert (
        rec.make_run_key("notes", "std", "probe", "imk", "probe") == "notes__std__probe__imk__probe"
    )


@pytest.mark.parametrize(
    "key",
    [
        "notes__std__composing__keys__revising__a1",  # composing has only imk
        "notes__std__interim__keys__probe__a1",  # stream probe needs way probe
        "notes__std__interim__keys__revising__a0",  # attempts count from 1
        "notes__std__interim__keys__revising",  # no attempt
        "mail__std__interim__keys__revising__a1",  # not a T1 app
    ],
)
def test_bad_run_keys_are_rejected(key: str) -> None:
    with pytest.raises(rec.RecordError):
        rec.parse_run_key(key)


def test_probe_cases_must_be_the_three_in_order() -> None:
    data = probe_record()
    data["cases"] = list(reversed(data["cases"]))
    assert rec.check_record(data) == [
        "record.cases: must be, in order, ['prefix_word', 'prefix_span', 'dictated_word']"
    ]


def session() -> dict[str, Any]:
    return {
        "session_id": "2026-12-20_1_pilot",
        "machine": "macbook_pro",
        "macos_version": "15.2",
        "prototype_commit": "b3048af",
        "app_sha256": SHA,
        "ime_sha256": SHA,
        "accessibility_granted": True,
    }


def test_session_files_are_checked() -> None:
    assert rec.check_session(session()) == []
    assert rec.is_pilot(session()["session_id"])
    bad = dict(session(), session_id="20 December")
    assert rec.check_session(bad) == ["session.session_id: does not have the expected form"]


PLAN_HEADER = ",".join(rec.PLAN_COLUMNS)


def write_plan(tmp_path: Path, *rows: str) -> Path:
    path = tmp_path / "runs_plan.csv"
    path.write_text("\n".join((PLAN_HEADER,) + rows) + "\n", encoding="utf-8")
    return path


def test_the_plan_is_read_and_its_flags_follow_the_key(tmp_path: Path) -> None:
    path = write_plan(
        tmp_path,
        "notes__std__interim__keys__revising,notes,std,interim,keys,revising,no,no,no",
        "slack__std__interim__ax__revising,slack,std,interim,ax,revising,no,no,yes",
        "terminal__secure__interim__keys__revising,terminal,secure,interim,keys,revising,yes,no,no",
        "notes__zh_input__interim__keys__revising,notes,zh_input,interim,keys,revising,no,yes,no",
        "notes__std__probe__ax__probe,notes,std,probe,ax,probe,no,no,no",
    )
    rows = rec.read_plan(path)
    assert [r.is_standard() for r in rows] == [True, True, False, False, False]
    assert rows[1].fallback and rows[2].expected_failure and rows[3].recorded_only


@pytest.mark.parametrize(
    ("row", "message"),
    [
        ("notes__std__interim__keys__revising,notes,std,interim,ax,revising,no,no,no", "match"),
        ("notes__std__interim__keys__revising,notes,std,interim,keys,revising,no,no,yes", "fall"),
        (
            "notes__std__interim__keys__caret_moved,notes,std,interim,keys,caret_moved,no,no,no",
            "rec",
        ),
        ("notes__std__interim__keys__revising,notes,std,interim,keys,revising,no,no,maybe", "yes"),
        ("notes__std__interim__keys__revising,notes,std,interim,keys,revising,yes,no,no", "secure"),
        (
            "terminal__secure__interim__keys__revising,terminal,secure,interim,keys,revising,no,no,no",
            "secure",
        ),
    ],
)
def test_bad_plan_rows_are_rejected(tmp_path: Path, row: str, message: str) -> None:
    with pytest.raises(rec.RecordError, match=message):
        rec.read_plan(write_plan(tmp_path, row))


def test_a_plan_key_twice_is_rejected(tmp_path: Path) -> None:
    row = "notes__std__interim__keys__revising,notes,std,interim,keys,revising,no,no,no"
    with pytest.raises(rec.RecordError, match="twice"):
        rec.read_plan(write_plan(tmp_path, row, row))


def test_check_record_does_not_change_the_record() -> None:
    data = run_record()
    before = copy.deepcopy(data)
    rec.check_record(data)
    assert data == before
