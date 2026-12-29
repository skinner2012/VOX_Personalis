"""Tests for the summary tables (S3-M3 T4, ``summary.py``).

The fixture is a plan of two apps (Notes and Slack) with both stream kinds, one ``zh_input``
row, one ``secure`` row, one ``ax`` fallback row and one probe row, and a runs directory of
three sessions, one of them the pilot. Verdicts are written by hand in ``check-run``'s format,
so that each case the summary must handle is there once: an invalid attempt run again, a fix
between sessions, latency not measured, a failure rescued by the fallback, a planned run never
made, and a pilot verdict that must not count. The expected CSV files are written out below.
"""

import ast
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from text_entry import check as ck
from text_entry import records as rec
from text_entry.cli import main

REPO_ROOT = Path(__file__).resolve().parents[1]
MODULE = REPO_ROOT / "scripts" / "text_entry" / "summary.py"
SYSTEM_PYTHON = Path("/usr/bin/python3")

PLAN = [
    "notes__std__interim__keys__append_only,notes,std,interim,keys,append_only,no,no,no",
    "notes__std__interim__keys__revising,notes,std,interim,keys,revising,no,no,no",
    "notes__std__confirmed__keys__revising,notes,std,confirmed,keys,revising,no,no,no",
    "slack__std__interim__keys__append_only,slack,std,interim,keys,append_only,no,no,no",
    "slack__std__interim__keys__revising,slack,std,interim,keys,revising,no,no,no",
    "slack__std__interim__ax__revising,slack,std,interim,ax,revising,no,no,yes",
    "notes__zh_input__interim__keys__revising,notes,zh_input,interim,keys,revising,no,yes,no",
    "terminal__secure__interim__keys__revising,terminal,secure,interim,keys,revising,yes,no,no",
    "slack__std__probe__ax__probe,slack,std,probe,ax,probe,no,no,no",
]

PASS4 = {"final_text": "pass", "latency": "pass", "clipboard": "pass", "focus": "pass"}
PILOT, S2, S3 = "2026-12-20_1_pilot", "2026-12-20_2", "2026-12-21_1"


def header(session: str, run_key: str, result: str, commit: str, machine: str) -> dict[str, Any]:
    key = rec.parse_run_key(run_key)
    return {
        "record_type": "verdict",
        "format_version": 1,
        "run_key": run_key,
        "session_id": session,
        "app": key.app,
        "variant": key.variant,
        "way": key.way,
        "method": key.method,
        "stream": key.stream,
        "attempt": key.attempt,
        "machine": machine,
        "prototype_commit": commit,
        "verdict": result,
        "invalid_causes": ["focus_stop"] if result == "invalid" else [],
    }


def verdict(
    session: str,
    run_key: str,
    result: str,
    commit: str = "aaaaaaa",
    first_failed: str | None = None,
    latency_ms: float | None = 20,
    machine: str = "mac_mini",  # where the recorded tests run (T1, author, 2026-12-28)
    details: dict[str, Any] | None = None,
    **conditions: str,
) -> dict[str, Any]:
    """A verdict in check-run's format (``check.check_verdict`` accepts it)."""
    key = rec.parse_run_key(run_key)
    return {
        **header(session, run_key, result, commit, machine),
        "stream_kind": "append_only" if key.stream == "append_only" else "revising",
        "recorded_only": key.variant == "zh_input",
        "conditions": dict(PASS4, **conditions),
        "first_failed": first_failed,
        "details": {
            "prepared_as_expected": "yes",
            "focus_machine": "pass",
            "focus_author": "pass",
            "latency_judged": True,
            "latency_ms_max": latency_ms,
            "units_timed": 5,
            "units_revised_away": 0,
            "units_not_seen": 0,
            "read_backs": 5,
            "unexpected_read_backs": 0,
            "undo_presses": 1,
            "undo_shows_revised_word": False,
            "end_selection": {"location": 40, "length": 0},
            # Slack is an Electron app: the prototype sets its Accessibility switch (T5).
            "electron_ax_switch_set": key.app == "slack",
            "secure_input_at_start": False,
            "stopped_by": "focus" if result == "invalid" else None,
            "restored": True,
            "clipboard_change_count": 0,
            "clipboard_restore_delay_ms": None,
            "failed_safely": "yes" if key.variant == "secure" else None,
            **(details or {}),
        },
    }


def probe_verdict(session: str, run_key: str, result: str = "recorded") -> dict[str, Any]:
    cases = [
        ("prefix_word", "yes", "yes", "yes", "all", "pass"),
        ("prefix_span", "yes", "yes", "no", "all", "fail"),
        ("dictated_word", "yes", "not available", "not available", "part", "not measured"),
    ]
    keys = ("case_id", "read", "select", "replace", "read_extent", "replace_check")
    return {
        **header(session, run_key, result, "bbbbbbb", "macbook_pro"),
        "cases": [dict(zip(keys, c, strict=True)) for c in cases],
        "details": {
            "prepared_as_expected": "yes",
            "electron_ax_switch_set": True,
            "secure_input_at_start": False,
            "stopped_by": "focus" if result == "invalid" else None,
        },
    }


VERDICTS = [
    # The pilot: left out of every count, though its keys are planned.
    verdict(PILOT, "notes__std__interim__keys__append_only__a1", "fail", first_failed="focus"),
    probe_verdict(PILOT, "slack__std__probe__ax__probe__a1", "invalid"),
    # Latency not measured.
    verdict(
        S2,
        "notes__std__interim__keys__append_only__a2",
        "pass",
        latency_ms=None,
        latency="not measured",
    ),
    # An invalid attempt, run again.
    verdict(S2, "notes__std__interim__keys__revising__a1", "invalid"),
    verdict(S2, "notes__std__interim__keys__revising__a2", "pass"),
    # Only an invalid attempt: not run, with one invalid attempt.
    verdict(S2, "notes__std__confirmed__keys__revising__a1", "invalid"),
    # A fix between sessions: only the attempts at the last commit decide.
    verdict(
        S2,
        "slack__std__interim__keys__append_only__a1",
        "fail",
        first_failed="latency",
        latency_ms=240,
        latency="fail",
    ),
    verdict(S3, "slack__std__interim__keys__append_only__a2", "pass", commit="bbbbbbb"),
    # `keys` fails, and the `ax` fallback rescues the way.
    verdict(
        S2,
        "slack__std__interim__keys__revising__a1",
        "fail",
        first_failed="final_text",
        final_text="fail",
    ),
    verdict(S3, "slack__std__interim__ax__revising__a1", "pass", commit="bbbbbbb"),
    verdict(
        S2,
        "notes__zh_input__interim__keys__revising__a1",
        "recorded",
        first_failed="final_text",
        final_text="fail",
    ),
    verdict(
        S2,
        "terminal__secure__interim__keys__revising__a1",
        "recorded",
        first_failed="final_text",
        latency_ms=None,
        final_text="not measured",
        latency="not measured",
        details={
            "secure_input_at_start": True,
            "electron_ax_switch_set": False,
            "unexpected_read_backs": None,
            "undo_presses": None,
            "undo_shows_revised_word": None,
            "end_selection": None,
        },
    ),
    probe_verdict(S3, "slack__std__probe__ax__probe__a1"),
]

# A smoke verdict copied in by mistake: it must not make the key supported.
SMOKE = verdict(
    S3,
    "notes__std__confirmed__keys__revising__a2",
    "pass",
    commit="bbbbbbb",
    details={"latency_judged": False},
)


def session(session_id: str, commit: str) -> dict[str, Any]:
    return {
        "session_id": session_id,
        "machine": "macbook_pro",
        "macos_version": "15.2",
        "prototype_commit": commit,
        "app_sha256": "1" * 64,
        "ime_sha256": "2" * 64,
        "accessibility_granted": True,
    }


def make_results(tmp_path: Path, extra: tuple[dict[str, Any], ...] = ()) -> tuple[Path, Path]:
    results = tmp_path / "results"
    runs = results / "runs"
    for sid, commit in ((PILOT, "aaaaaaa"), (S2, "aaaaaaa"), (S3, "bbbbbbb")):
        (runs / sid).mkdir(parents=True)
        rec.write_json(runs / sid / "session.json", session(sid, commit))
    for v in VERDICTS + list(extra):
        assert ck.check_verdict(v) == [], v["run_key"]
        rec.write_json(runs / v["session_id"] / f"{v['run_key']}.verdict.json", v)
    plan = results / "runs_plan.csv"
    plan.write_text("\n".join([",".join(rec.PLAN_COLUMNS), *PLAN]) + "\n", encoding="utf-8")
    return runs, plan


SUPPORT = """\
app,way,method,stream_kind,fallback,run_key,attempts,invalid_attempts,status,first_failed,latency_ms_max,undo_presses,undo_shows_revised_word,end_selection,unexpected_read_backs,electron_ax_switch_set,secure_input_at_start,way_status
notes,interim,keys,append_only,no,notes__std__interim__keys__append_only,1,0,"supported, latency not measured",,not measured,1,no,40:0,0,no,no,"supported, latency not measured"
notes,interim,keys,revising,no,notes__std__interim__keys__revising,2,1,supported,,20,1,no,40:0,0,no,no,supported
notes,confirmed,keys,revising,no,notes__std__confirmed__keys__revising,1,1,not run,,,,,,,,,not run
slack,interim,keys,append_only,no,slack__std__interim__keys__append_only,2,0,supported,,20,1,no,40:0,0,yes,no,supported
slack,interim,keys,revising,no,slack__std__interim__keys__revising,1,0,not supported,final_text,20,1,no,40:0,0,yes,no,supported
slack,interim,ax,revising,yes,slack__std__interim__ax__revising,1,0,supported,,20,1,no,40:0,0,yes,no,supported
"""  # noqa: E501 - CSV rows as written

OTHER = """\
run_key,app,variant,way,method,stream,expected_failure,recorded_only,attempts,invalid_attempts,verdict,final_text,latency,clipboard,focus,first_failed,failed_safely,latency_ms_max,undo_presses,undo_shows_revised_word,end_selection,unexpected_read_backs,electron_ax_switch_set,secure_input_at_start
notes__zh_input__interim__keys__revising,notes,zh_input,interim,keys,revising,no,yes,1,0,recorded,fail,pass,pass,pass,final_text,,20,1,no,40:0,0,no,no
terminal__secure__interim__keys__revising,terminal,secure,interim,keys,revising,yes,no,1,0,recorded,not measured,not measured,pass,pass,final_text,yes,not measured,,,,,no,yes
"""  # noqa: E501 - CSV rows as written

PROBE = """\
run_key,app,route,attempts,invalid_attempts,verdict,case_id,read,select,replace,read_extent,replace_check
slack__std__probe__ax__probe,slack,ax,1,0,recorded,prefix_word,yes,yes,yes,all,pass
slack__std__probe__ax__probe,slack,ax,1,0,recorded,prefix_span,yes,yes,no,all,fail
slack__std__probe__ax__probe,slack,ax,1,0,recorded,dictated_word,yes,not available,not available,part,not measured
"""  # noqa: E501 - CSV rows as written

SESSIONS = (
    "session_id,pilot,machine,macos_version,prototype_commit,app_sha256,ime_sha256,"
    "accessibility_granted\n"
    + "".join(
        f"{sid},{pilot},macbook_pro,15.2,{commit},{'1' * 64},{'2' * 64},yes\n"
        for sid, pilot, commit in (
            (PILOT, "yes", "aaaaaaa"),
            (S2, "no", "aaaaaaa"),
            (S3, "no", "bbbbbbb"),
        )
    )
)


# ---------------------------------------------------------------------------------------------
# T4 acceptance
# ---------------------------------------------------------------------------------------------


def test_summarize_gives_the_expected_files(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    runs, plan = make_results(tmp_path)
    assert main(["summarize", str(runs), "--plan", str(plan)]) == 0
    results = runs.parent  # the default: the runs directory's parent
    assert (results / "support.csv").read_text(encoding="utf-8") == SUPPORT
    assert (results / "other_runs.csv").read_text(encoding="utf-8") == OTHER
    assert (results / "probe.csv").read_text(encoding="utf-8") == PROBE
    assert (results / "sessions.csv").read_text(encoding="utf-8") == SESSIONS
    assert "support.csv: 6 row(s)" in capsys.readouterr().out


def test_summary_imports_only_the_standard_library() -> None:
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
# More of the summary
# ---------------------------------------------------------------------------------------------


def test_the_tables_show_way_status_by_app(tmp_path: Path) -> None:
    runs, plan = make_results(tmp_path)
    out_dir = tmp_path / "elsewhere"
    assert main(["summarize", str(runs), "--plan", str(plan), "--out-dir", str(out_dir)]) == 0
    tables = (out_dir / "summary_tables.md").read_text(encoding="utf-8")
    assert "| way | notes | slack |" in tables
    assert "| interim | supported, latency not measured | supported |" in tables
    assert "| interim | supported | supported |" in tables
    assert "| confirmed | - | - |" in tables  # not planned for append_only
    assert "| confirmed | not run | - |" in tables
    assert "| slack | ax | yes / yes / yes | yes / yes / no |" in tables


def test_the_pilot_alone_counts_nothing(tmp_path: Path) -> None:
    runs, plan = make_results(tmp_path)
    for sid in (S2, S3):
        for p in (runs / sid).glob("*.verdict.json"):
            p.unlink()
    assert main(["summarize", str(runs), "--plan", str(plan)]) == 0
    support = (runs.parent / "support.csv").read_text(encoding="utf-8").splitlines()[1:]
    assert all(",0,0,not run," in line for line in support)


def test_a_run_key_twice_is_an_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    runs, plan = make_results(tmp_path)
    v = VERDICTS[4]
    assert v["run_key"] == "notes__std__interim__keys__revising__a2"
    rec.write_json(runs / S3 / f"{v['run_key']}.verdict.json", dict(v, session_id=S3))
    assert main(["summarize", str(runs), "--plan", str(plan)]) == 1
    assert "has two verdicts" in capsys.readouterr().out


def test_smoke_verdicts_are_skipped(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    runs, plan = make_results(tmp_path, extra=(SMOKE,))
    assert main(["summarize", str(runs), "--plan", str(plan)]) == 0
    assert (runs.parent / "support.csv").read_text(encoding="utf-8") == SUPPORT
    assert "skipped 1 smoke verdict(s)" in capsys.readouterr().err


def test_a_verdict_outside_the_format_stops_the_summary(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    runs, plan = make_results(tmp_path)
    bad = dict(VERDICTS[4], note="Zelda")
    rec.write_json(runs / S2 / f"{bad['run_key']}.verdict.json", bad)
    assert main(["summarize", str(runs), "--plan", str(plan)]) == 1
    assert "unknown keys ['note']" in capsys.readouterr().out


@pytest.mark.skipif(not SYSTEM_PYTHON.exists(), reason="no system python3 on this machine")
def test_summarize_runs_on_the_system_python(tmp_path: Path) -> None:
    runs, plan = make_results(tmp_path)
    proc = subprocess.run(
        [str(SYSTEM_PYTHON), "-s", "-m", "scripts.text_entry", "summarize", str(runs)]
        + ["--plan", str(plan)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
        env={"PATH": "/usr/bin:/bin"},
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert (runs.parent / "support.csv").read_text(encoding="utf-8") == SUPPORT
