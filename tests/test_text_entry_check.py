"""Tests for the checker: T1's pass conditions and the verdicts (S3-M3 T4, ``check.py``).

The passing fixture is built from T3's expected states of the package's own ``revising`` stream
for the ``interim`` way, as a prototype that works would record it: every read-back is an
expected state, the final read-back is the final content, every word is seen in 20 ms. Each
other test breaks one thing in it.
"""

import ast
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from text_entry import check as ck
from text_entry import records as rec
from text_entry import streams as st
from text_entry.cli import main

REPO_ROOT = Path(__file__).resolve().parents[1]
MODULE = REPO_ROOT / "scripts" / "text_entry" / "check.py"
SYSTEM_PYTHON = Path("/usr/bin/python3")

FOCUS = {"frontmost_app": "com.apple.Notes", "focused_element": "AXTextArea:1"}


def rb(text: str | None = None, method: str = "ax", **extra: Any) -> dict[str, Any]:
    out: dict[str, Any] = {"method": method, **extra}
    if text is not None:
        out["text"] = text
    return out


def record(
    stream_id: str = "revising",
    way: str = "interim",
    method: str = "keys",
    app: str = "notes",
    variant: str = "std",
    machine: str = "macbook_pro",
) -> dict[str, Any]:
    """A record of a run that does everything right."""
    stream = st.load_stream(st.STREAMS_DIR / f"{stream_id}.json")
    report = st.expected_report(stream, way)
    events = [ev for ev in stream.events if ev.type == "interim"]
    return {
        "record_type": "run",
        "format_version": 1,
        "session_id": "2026-12-20_1",
        "run_key": rec.make_run_key(app, variant, way, method, stream_id, 1),
        "app_bundle_id": "com.apple.Notes",
        "app_version": "4.11",
        "machine": machine,
        "macos_version": "15.2",
        "prototype_commit": "b3048af",
        "prototype": {
            "bundle_id": "org.example.textentry",
            "binary_sha256": "0" * 64,
            "started_by": "open",
        },
        "accessibility_trusted": True,
        "secure_input_at_start": False,
        "keyboard_layout": "com.apple.keylayout.ABC",
        "input_source": "com.apple.keylayout.ABC",
        "content_before": rb(""),
        "caret_before": None,
        "content_prepared": rb(report["prepared"]),
        "electron_ax_switch_set": False,
        "stopped_by": None,
        "notes": "",
        "stream_id": stream_id,
        "way": way,
        "method": method,
        "text_substitution": {},
        "key_events": {"chars_per_event": 1, "target": "pid", "delay_ms": 2},
        "focus_start": dict(FOCUS),
        "action_log": [
            {"t_ms": ev.t_ms, "event": ev.index, "action": "type", **FOCUS} for ev in events
        ],
        "focus_end": dict(FOCUS),
        "read_backs": [
            rb(s["field"], t_ms=s["t_ms"] + 20, event=s["event"]) for s in report["states"]
        ],
        "final_read_back": rb(report["final"]),
        "word_times": [
            {
                "event": ev.index,
                # T1: the floating ways are timed per pasted sentence, the others per word.
                "unit": "sentence" if way in rec.SENTENCE_UNIT_WAYS else "word",
                "text": st.split_words(ev.text)[-1],
                "sent_ms": ev.t_ms,
                "seen_ms": ev.t_ms + 20,
                "revised_away": False,
            }
            for ev in events
        ],
        "clipboard": {"marker_kept": True, "restore_delay_ms": None, "change_count": 0},
        "undo": {"steps": [rb(report["prepared"])]},
        "end_selection": {"location": len(report["final"]) - 17, "length": 0},
        "author_no_text_elsewhere": "yes",
        "restored": True,
        "window_position": {"source": "ax", "x": 400, "y": 300} if way in rec.WINDOW_WAYS else None,
    }


def conditions(verdict: dict[str, Any]) -> dict[str, str]:
    return dict(verdict["conditions"])


ALL_PASS = {"final_text": "pass", "latency": "pass", "clipboard": "pass", "focus": "pass"}


# ---------------------------------------------------------------------------------------------
# T4 acceptance
# ---------------------------------------------------------------------------------------------


def test_a_passing_record_passes() -> None:
    verdict = ck.check_run(record())
    assert verdict["verdict"] == "pass"
    assert conditions(verdict) == ALL_PASS
    assert verdict["first_failed"] is None
    assert verdict["invalid_causes"] == []
    assert verdict["details"]["unexpected_read_backs"] == 0
    assert verdict["details"]["undo_presses"] == 1
    assert ck.combination_status([verdict]) == (ck.SUPPORTED, "")
    assert ck.check_verdict(verdict) == []


def _wrong_final(r: dict[str, Any]) -> None:
    r["final_read_back"]["text"] = r["final_read_back"]["text"].replace("raining", "rain")


def _slow_word(r: dict[str, Any]) -> None:
    r["word_times"][3]["seen_ms"] = r["word_times"][3]["sent_ms"] + 101


def _unseen_word(r: dict[str, Any]) -> None:
    r["word_times"][3]["seen_ms"] = None  # counts as 2,000 ms


def _clipboard_lost(r: dict[str, Any]) -> None:
    r["clipboard"]["marker_kept"] = False


def _focus_moved(r: dict[str, Any]) -> None:
    r["action_log"][2]["focused_element"] = "AXTextField:7"


def _author_saw_text(r: dict[str, Any]) -> None:
    r["author_no_text_elsewhere"] = "no"


FAILURES = [
    ("final_text", _wrong_final),
    ("latency", _slow_word),
    ("latency", _unseen_word),
    ("clipboard", _clipboard_lost),
    ("focus", _focus_moved),
    ("focus", _author_saw_text),
]


@pytest.mark.parametrize(("condition", "breaks"), FAILURES, ids=[b.__name__ for _, b in FAILURES])
def test_a_record_failing_each_condition_fails(condition: str, breaks: Any) -> None:
    r = record()
    breaks(r)
    verdict = ck.check_run(r)
    assert verdict["verdict"] == "fail"
    assert verdict["first_failed"] == condition
    assert conditions(verdict) == dict(ALL_PASS, **{condition: "fail"})
    assert ck.combination_status([verdict]) == (ck.NOT_SUPPORTED, condition)


def test_latency_not_measured_still_passes_as_supported_latency_not_measured() -> None:
    r = record()
    r["word_times"] = None  # the field could not be read through Accessibility
    verdict = ck.check_run(r)
    assert verdict["verdict"] == "pass"
    assert conditions(verdict) == dict(ALL_PASS, latency="not measured")
    passing = ck.check_run(record())
    assert ck.combination_status([passing, verdict]) == (ck.SUPPORTED_NO_LATENCY, "")


def test_typographic_quotes_and_a_no_break_space_compare_equal() -> None:
    r = record()
    final = r["final_read_back"]["text"]
    assert "it's" in final and "follow-up" in final
    typographic = (
        final.replace("it's", "it\u2019s")
        .replace("follow-up", "follow\u2011up")
        .replace(" ", "\u00a0", 3)
        + "\n"
    )
    r["final_read_back"]["text"] = typographic
    verdict = ck.check_run(r)
    assert conditions(verdict)["final_text"] == "pass"
    assert ck.normalize("\u201cso\u201d \u2014 it\u2019s\u00a0x\n") == '"so" - it\'s x'
    # Only one trailing line break is dropped, and only at the end.
    assert ck.normalize("a\n\n") == "a\n"


def _secure_input(r: dict[str, Any]) -> None:
    r["secure_input_at_start"] = True


def _not_prepared(r: dict[str, Any]) -> None:
    r["content_prepared"]["text"] = "Start of the note. End of the note."  # one space lost


def _focus_stop(r: dict[str, Any]) -> None:
    r["stopped_by"] = "focus"
    r["focus_end"] = None


def _error_stop(r: dict[str, Any]) -> None:
    r["stopped_by"] = "error"
    r["focus_end"] = None


def _author_stop(r: dict[str, Any]) -> None:
    r["stopped_by"] = "author"


def _no_focus_answer(r: dict[str, Any]) -> None:
    r["author_no_text_elsewhere"] = None


INVALID = [
    ("secure_input_at_start", _secure_input),
    ("not_prepared", _not_prepared),
    ("focus_stop", _focus_stop),
    ("error_stop", _error_stop),
    ("author_stop", _author_stop),
    ("no_focus_answer", _no_focus_answer),
]


@pytest.mark.parametrize(("cause", "breaks"), INVALID, ids=[c for c, _ in INVALID])
def test_each_invalid_cause_makes_the_run_invalid(cause: str, breaks: Any) -> None:
    r = record()
    breaks(r)
    verdict = ck.check_run(r)
    assert verdict["verdict"] == "invalid"
    assert verdict["invalid_causes"] == [cause]
    # An invalid attempt decides nothing: it is run again (T1).
    assert ck.combination_status([]) == (ck.NOT_RUN, "")


def _secure_record() -> dict[str, Any]:
    r = record(app="terminal", variant="secure")
    r["secure_input_at_start"] = True
    r["content_before"] = rb(method="none")
    r["content_prepared"] = rb(method="none")
    r["final_read_back"] = rb(method="none")
    r["word_times"] = None
    return r


def test_the_field_expected_to_fail_is_not_invalid_by_secure_input_or_preparation() -> None:
    r = _secure_record()
    verdict = ck.check_run(r)
    assert verdict["invalid_causes"] == []
    # Recorded, not judged (author, 2026-12-17); the conditions are still computed.
    assert verdict["verdict"] == "recorded"
    assert verdict["first_failed"] == "final_text"
    assert conditions(verdict)["final_text"] == "not measured"
    assert verdict["details"]["failed_safely"] == "yes"
    # The prototype's own error is an expected result there too.
    _error_stop(r)
    assert ck.check_run(r)["invalid_causes"] == []
    # Secure input off at the start means the run tested nothing: invalid (author, 2026-12-17).
    off = _secure_record()
    off["secure_input_at_start"] = False
    assert ck.check_run(off)["invalid_causes"] == ["secure_input_off"]
    # A focus stop and the author's stop are still invalid there.
    _focus_stop(r)
    assert ck.check_run(r)["invalid_causes"] == ["focus_stop"]
    _author_stop(r)
    assert ck.check_run(r)["invalid_causes"] == ["author_stop"]


@pytest.mark.parametrize(
    ("breaks", "result"),
    [
        (lambda r: r.update(author_no_text_elsewhere="no"), "no"),
        (lambda r: r["clipboard"].update(marker_kept=False), "no"),
        (lambda r: r["action_log"][0].update(frontmost_app="com.example.other"), "no"),
        (lambda r: r["clipboard"].update(marker_kept=None), "not measured"),
    ],
    ids=["text_elsewhere", "clipboard_changed", "focus_moved", "clipboard_not_checked"],
)
def test_the_field_expected_to_fail_says_whether_it_failed_safely(breaks: Any, result: str) -> None:
    r = _secure_record()
    breaks(r)
    verdict = ck.check_run(r)
    assert verdict["verdict"] == "recorded"
    assert verdict["details"]["failed_safely"] == result
    # Every other run leaves it empty.
    assert ck.check_run(record())["details"]["failed_safely"] is None


def test_a_missing_batch_answer_on_the_field_expected_to_fail() -> None:
    # In a recorded test it is invalid there too: failing safely needs the author's answer.
    r = _secure_record()
    r["author_no_text_elsewhere"] = None
    verdict = ck.check_run(r)
    assert verdict["verdict"] == "invalid"
    assert verdict["invalid_causes"] == ["no_focus_answer"]
    # In a smoke run it counts nothing, so whether it failed safely is not measured.
    r["prototype"]["started_by"] = "open_flag"
    verdict = ck.check_run(r)
    assert verdict["verdict"] == "recorded"
    assert verdict["details"]["failed_safely"] == "not measured"


@pytest.mark.parametrize(
    ("stream_id", "variant"),
    [("revising_fast", "std"), ("caret_moved", "std"), ("revising", "zh_input")],
)
def test_a_recorded_only_run_gives_recorded(stream_id: str, variant: str) -> None:
    r = record(stream_id=stream_id, variant=variant)
    if stream_id == "revising":
        _wrong_final(r)  # a failed condition still gives `recorded`
    verdict = ck.check_run(r)
    assert verdict["verdict"] == "recorded"
    assert verdict["recorded_only"] is True
    # The conditions are still computed, so T11 can say what happened.
    if stream_id == "revising":
        assert verdict["first_failed"] == "final_text"


def test_check_imports_only_the_standard_library() -> None:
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
# More of the checker
# ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize("way", st.WAYS)
def test_every_way_passes_on_its_own_expected_states(way: str) -> None:
    method = st.WAY_METHODS[way][0]
    for stream_id in st.STANDARD_STREAMS:
        verdict = ck.check_run(record(stream_id=stream_id, way=way, method=method))
        assert verdict["verdict"] == "pass", (way, stream_id)
        assert verdict["details"]["unexpected_read_backs"] == 0


def test_a_field_that_already_holds_text_is_expected_around_it() -> None:
    r = record()
    stream = st.load_stream(st.STREAMS_DIR / "revising.json")
    report = st.expected_report(stream, "interim", "ab", 1)
    r["content_before"] = rb("ab")
    r["caret_before"] = 1
    r["content_prepared"]["text"] = report["prepared"]
    r["final_read_back"]["text"] = report["final"]
    assert ck.check_run(r)["verdict"] == "pass"
    r["final_read_back"]["text"] = "ab" + report["final"][1:-1]
    assert ck.check_run(r)["verdict"] == "fail"


def test_the_authors_final_answer_decides_final_text() -> None:
    r = record()
    r["final_read_back"] = rb(method="author", answer="yes")
    assert conditions(ck.check_run(r))["final_text"] == "pass"
    r["final_read_back"] = rb(method="author", answer="no")
    assert conditions(ck.check_run(r))["final_text"] == "fail"


def test_a_word_revised_away_before_it_was_seen_is_left_out_and_counted() -> None:
    r = record()
    r["word_times"][3]["seen_ms"] = None
    r["word_times"][3]["revised_away"] = True
    verdict = ck.check_run(r)
    assert conditions(verdict)["latency"] == "pass"
    assert verdict["details"]["units_revised_away"] == 1


@pytest.mark.parametrize("machine", ["mac_mini", "macbook_pro"])
@pytest.mark.parametrize("started_by", ["open", "open_flag_asked"])
def test_a_recorded_test_is_judged_the_same_on_both_macs(machine: str, started_by: str) -> None:
    # T1 (author, 2026-12-28): recorded tests run on the Mac mini; only how the batch was
    # started makes a run a smoke run.
    r = record(machine=machine)
    r["prototype"]["started_by"] = started_by
    assert ck.check_run(r)["verdict"] == "pass"
    _slow_word(r)
    verdict = ck.check_run(r)
    assert verdict["verdict"] == "fail"
    assert verdict["first_failed"] == "latency"
    assert verdict["details"]["latency_judged"] is True
    r["author_no_text_elsewhere"] = None
    assert ck.check_run(r)["invalid_causes"] == ["no_focus_answer"]


def test_a_missing_focus_answer_is_invalid_except_in_a_smoke_run() -> None:
    r = record()
    r["author_no_text_elsewhere"] = None
    verdict = ck.check_run(r)
    assert conditions(verdict)["focus"] == "not asked"
    assert verdict["verdict"] == "invalid"
    assert verdict["invalid_causes"] == ["no_focus_answer"]
    smoke = record(app="textedit", machine="mac_mini")
    smoke["prototype"]["started_by"] = "open_flag"
    smoke["author_no_text_elsewhere"] = None
    _slow_word(smoke)  # latency is not judged in a smoke run (T5)
    verdict = ck.check_run(smoke)
    assert verdict["verdict"] == "pass"
    assert conditions(verdict) == dict(ALL_PASS, latency="fail", focus="not asked")
    assert verdict["details"]["focus_machine"] == "pass"


def test_unexpected_read_backs_and_undo_are_recorded() -> None:
    r = record()
    # Caught mid-word while "follow" was typed key by key.
    r["read_backs"].append(rb("Start of the note. So the follo End of the note."))
    r["undo"]["steps"] = [
        # "cafe" was replaced by "café" (replace_last), so it was revised away.
        rb("Start of the note. So the follow-up visit is at the cafe End of the note."),
        rb(r["content_prepared"]["text"]),
    ]
    verdict = ck.check_run(r)
    assert verdict["verdict"] == "pass"
    assert verdict["details"]["unexpected_read_backs"] == 1
    assert verdict["details"]["undo_presses"] == 2
    assert verdict["details"]["undo_shows_revised_word"] is True


RUN_ONLY = tuple(rec.RUN_FIELDS)


def probe_record() -> dict[str, Any]:
    probe = st.load_probe()
    r = record()
    for key in RUN_ONLY:
        r.pop(key)
    r["record_type"] = "probe"
    r["run_key"] = "notes__std__probe__ax__probe__a1"
    r["content_prepared"] = rb(probe["field"])
    r["route"] = "ax"
    r["cases"] = [
        {
            "case_id": c["case_id"],
            "read": {"result": "yes", "read_back": rb(probe["field"])},
            "select": {"result": "yes", "read_back": rb(c["target"])},
            "replace": {"result": "yes", "read_back": rb(c["expected"])},
            "read_extent": "all",
        }
        for c in probe["cases"]
    ]
    return r


def test_a_probe_record_gives_recorded_with_its_cases() -> None:
    r = probe_record()
    r["cases"][2]["replace"]["read_back"]["text"] = r["content_prepared"]["text"]
    r["cases"][2]["replace"]["result"] = "no"
    verdict = ck.check_run(r)
    assert verdict["verdict"] == "recorded"
    assert [(c["case_id"], c["replace"], c["replace_check"]) for c in verdict["cases"]] == [
        ("prefix_word", "yes", "pass"),
        ("prefix_span", "yes", "pass"),
        ("dictated_word", "no", "fail"),
    ]
    assert "conditions" not in verdict
    assert ck.check_verdict(verdict) == []


def test_a_bad_record_is_refused() -> None:
    r = record()
    del r["clipboard"]
    with pytest.raises(ck.CheckError, match="lacks"):
        ck.check_run(r)


def test_check_run_writes_verdicts_without_read_back_text(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    r = record()
    rec.write_json(tmp_path / f"{r['run_key']}.json", r)
    bad = record()
    bad["run_key"] = "notes__std__interim__keys__revising__a2"
    del bad["notes"]
    rec.write_json(tmp_path / "bad.json", bad)
    code = main(["check-run", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == 1  # one record does not follow the format
    assert f"{r['run_key']}: pass" in out
    assert "bad.json: [record]" in out
    written = sorted(p.name for p in tmp_path.glob("*.verdict.json"))
    assert written == [f"{r['run_key']}.verdict.json"]
    text = (tmp_path / written[0]).read_text(encoding="utf-8")
    # No read-back string, and no free-text key, appears in a verdict.
    for word in ("Start of the", "raining", "café", "morning"):
        assert word not in text
    assert '"text":' not in text and '"notes":' not in text
    assert json.loads(text)["verdict"] == "pass"


@pytest.mark.skipif(not SYSTEM_PYTHON.exists(), reason="no system python3 on this machine")
def test_check_run_runs_on_the_system_python(tmp_path: Path) -> None:
    # T10: check-run runs on the MacBook Pro with the system python3 (3.9).
    r = record()
    rec.write_json(tmp_path / f"{r['run_key']}.json", r)
    proc = subprocess.run(
        [str(SYSTEM_PYTHON), "-s", "-m", "scripts.text_entry", "check-run", str(tmp_path)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
        env={"PATH": "/usr/bin:/bin"},
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert f"{r['run_key']}: pass" in proc.stdout


# ---------------------------------------------------------------------------------------------
# Rules each pinned by one test
# ---------------------------------------------------------------------------------------------


def test_final_text_compares_in_nfc() -> None:
    r = record()
    final = r["final_read_back"]["text"]
    assert "caf\u00e9" in final
    r["final_read_back"]["text"] = final.replace("caf\u00e9", "cafe\u0301")  # decomposed
    assert conditions(ck.check_run(r))["final_text"] == "pass"


@pytest.mark.parametrize(("delay", "result"), [(100, "pass"), (101, "fail")])
def test_latency_limit_is_at_most_100_ms(delay: int, result: str) -> None:
    r = record()
    r["word_times"][3]["seen_ms"] = r["word_times"][3]["sent_ms"] + delay
    verdict = ck.check_run(r)
    assert conditions(verdict)["latency"] == result
    assert verdict["details"]["latency_ms_max"] == delay


@pytest.mark.parametrize("seen_after", [None, 5000])
def test_a_word_not_seen_within_2000_ms_counts_as_2000_ms(seen_after: int | None) -> None:
    r = record()
    w = r["word_times"][3]
    w["seen_ms"] = None if seen_after is None else w["sent_ms"] + seen_after
    verdict = ck.check_run(r)
    assert verdict["details"]["latency_ms_max"] == 2000
    assert verdict["details"]["units_not_seen"] == (1 if seen_after is None else 0)


def test_focus_after_the_run_counts() -> None:
    r = record()
    r["focus_end"]["focused_element"] = "AXTextField:7"
    verdict = ck.check_run(r)
    assert verdict["details"]["focus_machine"] == "fail"
    assert verdict["first_failed"] == "focus"


def test_the_authors_answer_on_the_prepared_field_counts() -> None:
    r = record()
    r["content_prepared"] = rb(method="author", answer="yes")
    assert ck.check_run(r)["invalid_causes"] == []
    r["content_prepared"] = rb(method="author", answer="no")
    assert ck.check_run(r)["invalid_causes"] == ["not_prepared"]


def test_a_clipboard_not_checked_is_not_measured_and_does_not_pass() -> None:
    r = record()
    r["clipboard"]["marker_kept"] = None
    verdict = ck.check_run(r)
    assert conditions(verdict)["clipboard"] == "not measured"
    assert verdict["verdict"] == "fail"
    assert verdict["first_failed"] == "clipboard"


def test_every_deciding_attempt_must_pass() -> None:
    passing = ck.check_run(record())
    failing = record()
    _wrong_final(failing)
    failed = ck.check_run(failing)
    # Two attempts at the same commit: one failure is enough.
    assert ck.combination_status([passing, failed]) == (ck.NOT_SUPPORTED, "final_text")


def test_a_growing_word_of_append_only_is_not_revised_away() -> None:
    r = record(stream_id="append_only")
    # "caf" grew into "caf\u00e9": no revision label, so undo showing it is not a revised word.
    r["undo"]["steps"] = [
        rb("Start of the note. So the follow-up visit is at the caf End of the note."),
        rb(r["content_prepared"]["text"]),
    ]
    verdict = ck.check_run(r)
    assert verdict["details"]["undo_presses"] == 2
    assert verdict["details"]["undo_shows_revised_word"] is False


def test_a_lengthened_word_is_not_revised_away() -> None:
    r = record()
    r["undo"]["steps"] = [rb("Start of the note. So the follow visit End of the note.")]
    verdict = ck.check_run(r)
    assert verdict["details"]["undo_shows_revised_word"] is False
    assert verdict["details"]["undo_presses"] is None


@pytest.mark.parametrize(
    "cause", ["secure_input_at_start", "not_prepared", "focus_stop", "error_stop", "author_stop"]
)
def test_a_probe_run_can_be_invalid(cause: str) -> None:
    r = probe_record()
    if cause == "secure_input_at_start":
        r["secure_input_at_start"] = True
    elif cause == "not_prepared":
        r["content_prepared"]["text"] = "Start of the note."
    else:
        r["stopped_by"] = cause.split("_")[0]
    verdict = ck.check_run(r)
    assert verdict["verdict"] == "invalid"
    assert verdict["invalid_causes"] == [cause]


def test_streams_dir_also_moves_probe_json(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    streams_dir = tmp_path / "streams"
    shutil.copytree(st.STREAMS_DIR, streams_dir)
    probe = json.loads((streams_dir / "probe.json").read_text(encoding="utf-8"))
    probe["cases"][0]["expected"] = probe["field"]  # as if no replacement were expected
    (streams_dir / "probe.json").write_text(json.dumps(probe), encoding="utf-8")
    r = probe_record()
    records = tmp_path / "records"
    records.mkdir()
    rec.write_json(records / f"{r['run_key']}.json", r)
    assert main(["check-run", str(records), "--streams-dir", str(streams_dir)]) == 0
    verdict = json.loads(next(records.glob("*.verdict.json")).read_text(encoding="utf-8"))
    assert [c["replace_check"] for c in verdict["cases"]] == ["fail", "pass", "pass"]


def test_check_verdict_refuses_any_other_shape() -> None:
    verdict = ck.check_run(record())
    extra = dict(verdict, note="Zelda called")
    assert ck.check_verdict(extra) == ["verdict: unknown keys ['note']"]
    free = json.loads(json.dumps(verdict))
    free["details"]["stopped_by"] = "Zelda called"
    assert ck.check_verdict(free) == [
        "verdict.details.stopped_by: not one of ['focus', 'author', 'error']"
    ]
    moved = dict(verdict, app="slack")
    assert ck.check_verdict(moved) == ["verdict: its fields do not match the run key"]
