"""Tests for the prototype app, through its dry run (S3-M3 T5 to T8, ``prototypes/text_entry``).

The app builds with ``build.sh --adhoc`` (no keychain change) and, with ``--dry-run``, plays a
plan into its in-memory fake field through the same harness and record writer as a live run.
These tests check that what it writes is what T4's tools accept: every record passes
``records.check_record``, ``check-run`` judges the smoke plan's runs ``pass`` (final text,
clipboard and the machine focus check), and the stop paths write records judged ``invalid``.
They also check the safety refusals: a field that is not a text field, cannot be read, or is
under the wrong secure-input state gets no destructive key (the fake's trace of what it
received shows it), nothing is sent after a stop, and a bad plan or argument is refused.
Nothing here sends an event to a real app or needs the Accessibility grant.

The whole module is skipped where ``swiftc`` is absent (it is part of the Command Line Tools).
"""

import json
import plistlib
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from text_entry import check as ck
from text_entry import records as rec
from text_entry import streams as st

REPO_ROOT = Path(__file__).resolve().parents[1]
PROTO = REPO_ROOT / "prototypes" / "text_entry"
SMOKE_PLAN = PROTO / "smoke_plan.csv"
WINDOW_PLAN = PROTO / "smoke_plan_windows.csv"
IME_PLAN = PROTO / "smoke_plan_ime.csv"
PROBE_PLAN = PROTO / "smoke_plan_probe.csv"
SYSTEM_PYTHON = Path("/usr/bin/python3")

pytestmark = pytest.mark.skipif(
    sys.platform != "darwin" or shutil.which("swiftc") is None,
    reason="needs macOS with swiftc (Command Line Tools)",
)


@pytest.fixture(scope="module")
def executable(tmp_path_factory: pytest.TempPathFactory) -> Path:
    build = tmp_path_factory.mktemp("build")
    proc = subprocess.run(
        ["bash", str(PROTO / "build.sh"), "--adhoc", "--build-dir", str(build)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
        timeout=900,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    exe = build / "TextEntry.app" / "Contents" / "MacOS" / "TextEntry"
    assert exe.exists()
    return exe


def dry_run(exe: Path, out: Path, *args: str) -> subprocess.CompletedProcess[str]:
    # --machine mac_mini: the records look the same whichever Mac runs this test. A dry run
    # without --dry-run-answer is a smoke run to the checker (latency not judged, the focus
    # question `not asked`).
    return subprocess.run(
        [str(exe), "--dry-run", "--out-dir", str(out), "--machine", "mac_mini", *args],
        capture_output=True,
        text=True,
        check=False,
        timeout=300,
    )


def records_in(out: Path) -> list[dict[str, Any]]:
    paths = [p for p in rec.json_files([out / "runs"]) if rec.kind_of_file(p) == "record"]
    return [rec.read_json(p) for p in paths]


def trace_of(out: Path, app: str) -> dict[str, Any]:
    # What the fake field received, by kind only (FakeTarget.swift).
    return json.loads((out / f"dryrun_trace_{app}.json").read_text(encoding="utf-8"))


# Exit code of a dry run whose batch stopped early (main.swift).
STOPPED = 3
# Events that change the field's content.
DESTRUCTIVE = {"text", "backspace", "cmd_z", "ax_set_selection", "ax_set_text"}
# The fault's event number: inside the first run's stream, after its preparation.
FAULT_AT = 40


def write_plan(path: Path, *rows: str) -> Path:
    path.write_text("\n".join([",".join(rec.PLAN_COLUMNS), *rows]) + "\n", encoding="utf-8")
    return path


def test_the_smoke_plan_is_a_plan_records_reads() -> None:
    # T5: TextEdit and Notes, both ways, both methods, both standard streams.
    rows = rec.read_plan(SMOKE_PLAN)
    combos = {(r.app, r.way, r.method, r.stream) for r in rows}
    want = {
        (a, w, m, s)
        for a in ("textedit", "notes")
        for w in ("confirmed", "interim")
        for m in ("keys", "ax")
        for s in ("append_only", "revising")
    }
    assert combos == want and len(rows) == len(want)
    assert all(r.is_standard() and not r.fallback for r in rows)


def test_dry_run_records_of_the_smoke_plan_pass(executable: Path, tmp_path: Path) -> None:
    proc = dry_run(executable, tmp_path)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    records = records_in(tmp_path)
    assert len(records) == 16
    sessions = list((tmp_path / "runs").glob("*/session.json"))
    assert len(sessions) == 1 and rec.check_session(rec.read_json(sessions[0])) == []
    seen = set()
    for r in records:
        assert rec.check_record(r) == [], r["run_key"]
        verdict = ck.check_run(r)
        assert ck.check_verdict(verdict) == []
        assert verdict["verdict"] == "pass", (r["run_key"], verdict["conditions"])
        assert verdict["conditions"]["final_text"] == "pass"
        assert verdict["conditions"]["clipboard"] == "pass"
        assert verdict["details"]["focus_machine"] == "pass"
        assert verdict["conditions"]["focus"] == "not asked"
        # The run restored the field, walked undo and timed its words.
        assert r["restored"] is True
        assert r["undo"] is not None and r["word_times"]
        assert r["app_bundle_id"] == "org.example.textentry.fakefield"
        # One key event per word, at most 20 UTF-16 units (author, 2026-12-27), so on the
        # virtual clock every word is seen well under 100 ms after its first event.
        assert r["key_events"]["chars_per_event"] == 20
        latencies = [w["seen_ms"] - w["sent_ms"] for w in r["word_times"]]
        assert all(0 <= ms < 100 for ms in latencies), (r["run_key"], max(latencies))
        seen.add((r["way"], r["method"], r["stream_id"]))
    assert len(seen) == 8


def test_a_second_dry_run_counts_the_next_attempt(executable: Path, tmp_path: Path) -> None:
    key = "textedit__std__interim__ax__revising"
    for _ in range(2):
        proc = dry_run(executable, tmp_path, "--only", key)
        assert proc.returncode == 0, proc.stdout + proc.stderr
    keys = sorted(r["run_key"] for r in records_in(tmp_path))
    assert keys == [f"{key}__a1", f"{key}__a2"]
    sessions = sorted(p.name for p in (tmp_path / "runs").iterdir())
    assert len(sessions) == 2 and sessions[0] != sessions[1]


@pytest.mark.parametrize(("fault", "cause"), [("focus", "focus_stop"), ("author", "author_stop")])
def test_a_stopped_run_writes_a_valid_invalid_record(
    executable: Path, tmp_path: Path, fault: str, cause: str
) -> None:
    proc = dry_run(
        executable, tmp_path, "--app", "textedit", "--dry-run-fault", f"{fault}:{FAULT_AT}"
    )
    assert proc.returncode == STOPPED, proc.stdout + proc.stderr
    records = records_in(tmp_path)
    # The batch stops after the stopped run.
    assert len(records) == 1
    r = records[0]
    assert rec.check_record(r) == []
    assert r["stopped_by"] == fault
    # No key is sent after a stop: no undo walk, no restore, and the fake received nothing
    # after the fault's event.
    assert r["undo"] is None and r["restored"] is None
    trace = trace_of(tmp_path, "textedit")
    assert trace["fault_at"] == FAULT_AT and trace["received_after_fault"] == 0
    verdict = ck.check_run(r)
    assert verdict["verdict"] == "invalid" and cause in verdict["invalid_causes"]
    log = (tmp_path / "app.log").read_text(encoding="utf-8")
    assert log.count("run started ") == 1


@pytest.mark.parametrize(
    ("args", "received"),
    [
        # A list is not a text field: refused before anything is sent.
        (("--dry-run-field", "list"), []),
        # A readable value whose caret cannot be read: refused before anything is sent.
        (("--dry-run-field", "noselection"), []),
        # Secure input on in a standard run: the run would be invalid, so nothing is sent.
        (("--dry-run-secure-input", "on"), []),
    ],
)
def test_a_run_is_refused_before_any_destructive_key(
    executable: Path, tmp_path: Path, args: tuple[str, ...], received: list[str]
) -> None:
    proc = dry_run(executable, tmp_path, "--app", "notes", *args)
    assert proc.returncode == STOPPED, proc.stdout + proc.stderr
    records = records_in(tmp_path)
    # The refusal stops the batch after its record.
    assert len(records) == 1
    r = records[0]
    assert r["stopped_by"] == "error"
    assert r["undo"] is None and r["restored"] is None
    trace = trace_of(tmp_path, "notes")
    assert trace["received"] == received
    assert not DESTRUCTIVE & set(trace["received"])
    # A run that stopped early may end without a read-back (records.py, 2026-12-27), so
    # even a field that cannot be read at all gives a valid record, judged invalid.
    assert rec.check_record(r) == []
    assert ck.check_run(r)["verdict"] == "invalid"


# Text the author had written: a decomposed accent and an emoji, so that UTF-16 units, code
# points and grapheme clusters all differ, and typographic quotes, which must come back as such.
OWN_TEXT = "Cafe\u0301 notes \U0001f600 \u201cdraft\u201d. More to say"


@pytest.mark.parametrize("before_caret", ["", "Cafe\u0301 notes \U0001f600 ", OWN_TEXT])
def test_a_field_that_holds_text_is_continued_and_restored(
    executable: Path, tmp_path: Path, before_caret: str
) -> None:
    # Author, 2026-12-27: a field that already holds text is not refused.
    caret = len(before_caret.encode("utf-16-le")) // 2
    args = ("--app", "notes", "--dry-run-text", OWN_TEXT, "--dry-run-caret", str(caret))
    proc = dry_run(executable, tmp_path, *args)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    records = records_in(tmp_path)
    assert len(records) == 8
    for r in records:
        assert rec.check_record(r) == []
        assert r["content_before"]["text"] == OWN_TEXT
        assert ck.check_run(r)["verdict"] == "pass", r["run_key"]
        assert r["restored"] is True
    assert records[0]["caret_before"] == len(before_caret)
    assert trace_of(tmp_path, "notes")["final_text"] == OWN_TEXT


def test_selected_text_is_kept_and_the_caret_is_read_after_it_deselects(
    executable: Path, tmp_path: Path
) -> None:
    # Notes, 2026-12-27: the selection read right after the key was still the old one, so the
    # record had the caret at 0 and a correct run was judged fail.
    args = ("--app", "notes", "--dry-run-text", OWN_TEXT, "--dry-run-field", "lateselection")
    proc = dry_run(executable, tmp_path, *args)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    records = records_in(tmp_path)
    assert len(records) == 8
    for r in records:
        assert r["caret_before"] == len(OWN_TEXT)
        assert ck.check_run(r)["verdict"] == "pass", r["run_key"]
        assert r["restored"] is True
    assert trace_of(tmp_path, "notes")["final_text"] == OWN_TEXT


@pytest.mark.parametrize("content", ["", OWN_TEXT])
def test_a_field_read_only_by_copy_passes_and_is_restored(
    executable: Path, tmp_path: Path, content: str
) -> None:
    keys = [
        f"notes__std__{way}__keys__{stream}"
        for way in ("confirmed", "interim")
        for stream in ("append_only", "revising")
    ]
    args = ["--only", ",".join(keys), "--dry-run-field", "copyonly"]
    if content:
        args += ["--dry-run-text", content]
    proc = dry_run(executable, tmp_path, *args)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    records = records_in(tmp_path)
    assert len(records) == 4
    for r in records:
        assert rec.check_record(r) == []
        # An empty field copies nothing; the preparation read back alone proves it was empty.
        assert (r["content_before"]["method"], r["content_before"]["text"]) == ("copy", content)
        verdict = ck.check_run(r)
        assert verdict["verdict"] == "pass", r["run_key"]
        assert verdict["conditions"]["final_text"] == "pass"
        assert verdict["conditions"]["latency"] == "not measured"
        assert r["restored"] is True and r["undo"] is None
    trace = trace_of(tmp_path, "notes")
    assert trace["final_text"] == content
    # Cmd+A then Delete is only for a field that was empty.
    clears = list(zip(trace["received"], trace["received"][1:], strict=False)).count(
        ("cmd_a", "backspace")
    )
    assert clears == (0 if content else 4)


def test_a_field_that_hides_only_its_empty_value_is_read_once_it_holds_text(
    executable: Path, tmp_path: Path
) -> None:
    # Notes, 2026-12-27: an empty note has no Accessibility value, a note with text has one.
    proc = dry_run(executable, tmp_path, "--app", "notes", "--dry-run-field", "emptyhidden")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    records = records_in(tmp_path)
    assert len(records) == 8
    for r in records:
        assert rec.check_record(r) == []
        assert (r["content_before"]["method"], r["content_before"]["text"]) == ("copy", "")
        assert r["content_prepared"]["method"] == "ax"
        verdict = ck.check_run(r)
        assert verdict["verdict"] == "pass", r["run_key"]
        assert verdict["conditions"]["latency"] == "pass"
        assert r["restored"] is True and r["undo"] is not None
    assert trace_of(tmp_path, "notes")["final_text"] == ""


@pytest.mark.parametrize("field", ["electron", "hint"])
@pytest.mark.parametrize("plan", [SMOKE_PLAN, WINDOW_PLAN, IME_PLAN])
def test_an_empty_field_that_does_not_read_as_empty_is_restored(
    executable: Path, tmp_path: Path, plan: Path, field: str
) -> None:
    # Slack's message field gives a line break, Claude Code's input its grey hint (2026-12-28);
    # both are gone once the field holds text.
    keys = [r.run_key for r in rec.read_plan(plan) if r.app == "notes" and r.method != "ax"]
    args = ("--plan", str(plan), "--only", ",".join(keys), "--dry-run-field", field)
    proc = dry_run(executable, tmp_path, *args)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    records = records_in(tmp_path)
    assert len(records) == len(keys) > 0
    for r in records:
        assert rec.check_record(r) == []
        assert (r["content_before"]["text"], r["caret_before"]) == ("", 0)
        assert ck.check_run(r)["verdict"] == "pass", r["run_key"]
        assert r["restored"] is True and r["undo"]["steps"]
    assert trace_of(tmp_path, "notes")["final_text"] == ""


def test_a_selection_the_app_ignores_deletes_nothing(executable: Path, tmp_path: Path) -> None:
    # The app answers success but does not select: the restore must not send Delete.
    args = ("--app", "notes", "--dry-run-field", "stuckselection", "--dry-run-text", OWN_TEXT)
    proc = dry_run(executable, tmp_path, *args)
    assert proc.returncode == STOPPED, proc.stdout + proc.stderr
    (r,) = records_in(tmp_path)
    assert r["restored"] is False and rec.check_record(r) == []
    trace = trace_of(tmp_path, "notes")
    assert trace["received"][-1] == "ax_set_selection"
    assert trace["final_text"].startswith(OWN_TEXT)


def test_a_stop_after_the_last_key_is_recorded(executable: Path, tmp_path: Path) -> None:
    # A secure row has no undo walk or restore, so no later action would notice the stop.
    key = "terminal__secure__confirmed__keys__revising"
    plan = write_plan(
        tmp_path / "plan.csv", f"{key},terminal,secure,confirmed,keys,revising,yes,no,no"
    )
    free = dry_run(executable, tmp_path / "free", "--plan", str(plan))
    assert free.returncode == 0, free.stdout + free.stderr
    last = len(trace_of(tmp_path / "free", "terminal")["received"])
    out = tmp_path / "stopped"
    proc = dry_run(executable, out, "--plan", str(plan), "--dry-run-fault", f"author:{last}")
    assert proc.returncode == STOPPED, proc.stdout + proc.stderr
    (r,) = records_in(out)
    assert r["stopped_by"] == "author"
    assert ck.check_run(r)["invalid_causes"] == ["author_stop"]


@pytest.mark.parametrize("content", ["", OWN_TEXT])
def test_a_field_neither_readable_nor_copyable_is_refused_after_preparation(
    executable: Path, tmp_path: Path, content: str
) -> None:
    args = ["--app", "notes", "--dry-run-field", "unreadable"]
    if content:
        args += ["--dry-run-text", content]
    proc = dry_run(executable, tmp_path, *args)
    assert proc.returncode == STOPPED, proc.stdout + proc.stderr
    (r,) = records_in(tmp_path)
    assert r["stopped_by"] == "error" and r["content_before"]["method"] == "none"
    assert r["undo"] is None and r["restored"] is None
    assert rec.check_record(r) == [] and ck.check_run(r)["verdict"] == "invalid"
    # Only typed text, caret moves and the two copy reads: nothing deleted, nothing undone.
    trace = trace_of(tmp_path, "notes")
    assert set(trace["received"]) == {"text", "left", "right", "cmd_a", "cmd_c"}
    assert trace["received"][-1] == "left"
    assert trace["final_text"].startswith(content)
    # The author is told where to look, in the log and in what the menu shows.
    for said in (proc.stderr, (tmp_path / "app.log").read_text(encoding="utf-8")):
        assert "the preparation text may remain in the field" in said


@pytest.mark.parametrize(
    ("earlier", "presses", "left"),
    [
        # The author's last edit typed " world": the first step already breaks the text.
        ("Hello", 1, "Hello"),
        # It deleted " again": that text comes back at the caret, where it looks like the
        # run's own, so the walk goes on into the edit before it.
        ("Hello world again", 2, ""),
    ],
)
def test_an_undo_that_merges_edits_can_reach_the_authors_text(
    executable: Path, tmp_path: Path, earlier: str, presses: int, left: str
) -> None:
    # A known limit, pinned: the batch must stop and send nothing after the walk.
    key = "notes__std__confirmed__keys__append_only"
    args = ("--dry-run-text", "Hello world", "--dry-run-undo-merges", earlier)
    proc = dry_run(executable, tmp_path, "--app", "notes", *args)
    assert proc.returncode == STOPPED, proc.stdout + proc.stderr
    (r,) = records_in(tmp_path)
    assert r["run_key"] == f"{key}__a1" and r["restored"] is False
    trace = trace_of(tmp_path, "notes")
    assert trace["received"].count("cmd_z") == presses
    assert trace["received"][-presses:] == ["cmd_z"] * presses
    assert trace["final_text"] == left


def test_the_field_expected_to_fail_is_refused_without_secure_input(
    executable: Path, tmp_path: Path
) -> None:
    plan = write_plan(
        tmp_path / "plan.csv",
        "terminal__secure__interim__keys__revising,terminal,secure,interim,keys,revising,yes,no,no",
    )
    out = tmp_path / "out"
    proc = dry_run(executable, out, "--plan", str(plan), "--dry-run-secure-input", "off")
    assert proc.returncode == STOPPED, proc.stdout + proc.stderr
    (r,) = records_in(out)
    assert r["stopped_by"] == "error" and r["secure_input_at_start"] is False
    assert rec.check_record(r) == []
    assert trace_of(out, "terminal")["received"] == []


@pytest.mark.parametrize(
    "row",
    [
        # Terminal is only ever the field expected to fail.
        "terminal__std__interim__keys__revising,terminal,std,interim,keys,revising,no,no,no",
        "notes__big__interim__keys__revising,notes,big,interim,keys,revising,no,no,no",
        "notes__std__interim__keys__nope,notes,std,interim,keys,nope,no,no,no",
    ],
)
def test_a_plan_the_app_cannot_play_faithfully_is_refused(
    executable: Path, tmp_path: Path, row: str
) -> None:
    plan = write_plan(tmp_path / "plan.csv", row)
    proc = dry_run(executable, tmp_path / "out", "--plan", str(plan))
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert "plan line 2" in proc.stdout
    assert not (tmp_path / "out" / "runs").exists()


@pytest.mark.parametrize(
    "args",
    [
        ("--bogus",),
        ("--repo", "."),
        ("--dry-run-field", "button"),
        ("--dry-run-text", "ab", "--dry-run-caret", "3"),
    ],
)
def test_bad_arguments_are_refused(executable: Path, tmp_path: Path, args: tuple[str, ...]) -> None:
    proc = dry_run(executable, tmp_path / "out", *args)
    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert not (tmp_path / "out").exists()


def test_recorded_only_and_secure_rows_write_valid_records(
    executable: Path, tmp_path: Path
) -> None:
    lines = []
    for stream in ("revising_fast", "caret_moved", "no_confirmed", "slow_polish"):
        lines.append(
            f"notes__std__interim__keys__{stream},notes,std,interim,keys,{stream},no,yes,no"
        )
    lines.append(
        "notes__zh_input__confirmed__ax__revising,notes,zh_input,confirmed,ax,revising,no,yes,no"
    )
    lines.append(
        "terminal__secure__interim__keys__revising,terminal,secure,interim,keys,revising,yes,no,no"
    )
    plan = write_plan(tmp_path / "plan.csv", *lines)
    assert len(rec.read_plan(plan)) == 6
    proc = dry_run(executable, tmp_path / "out", "--plan", str(plan))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    records = records_in(tmp_path / "out")
    assert len(records) == 6
    verdicts = {r["run_key"]: ck.check_run(r) for r in records if rec.check_record(r) == []}
    assert len(verdicts) == 6
    for key, v in verdicts.items():
        if key.startswith("terminal"):
            # The dry run simulates secure input on for variant secure; the author clears the
            # line there, so no undo walk and no restore are sent.
            secure = next(r for r in records if r["run_key"] == key)
            assert secure["secure_input_at_start"] is True
            assert secure["undo"] is None and secure["restored"] is None
        assert v["verdict"] == "recorded", (key, v)


@pytest.mark.skipif(not SYSTEM_PYTHON.exists(), reason="no system python3 on this machine")
def test_check_run_on_the_system_python_passes_the_dry_run(
    executable: Path, tmp_path: Path
) -> None:
    # T5 acceptance runs check-run with the system python3, as on the MacBook Pro (T10).
    proc = dry_run(executable, tmp_path / "out", "--app", "notes")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = subprocess.run(
        [
            str(SYSTEM_PYTHON),
            "-s",
            "-m",
            "scripts.text_entry",
            "check-run",
            "--out-dir",
            str(tmp_path / "verdicts"),
            str(tmp_path / "out" / "runs"),
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
        env={"PATH": "/usr/bin:/bin"},
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert proc.stdout.count(": pass") == 8
    verdicts = list((tmp_path / "verdicts").glob("*.verdict.json"))
    assert len(verdicts) == 8
    for p in verdicts:
        assert json.loads(p.read_text(encoding="utf-8"))["verdict"] == "pass"


# T6: the ways with a window -----------------------------------------------------------------


@pytest.mark.parametrize("app", ["textedit", "notes"])
def test_the_window_ways_pass_and_show_what_the_field_lacks(
    executable: Path, tmp_path: Path, app: str
) -> None:
    proc = dry_run(executable, tmp_path, "--plan", str(WINDOW_PLAN), "--app", app)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    records = {r["run_key"].rsplit("__", 1)[0]: r for r in records_in(tmp_path)}
    rows = [r for r in rec.read_plan(WINDOW_PLAN) if r.app == app]
    assert len(records) == len(rows) == 10
    want_window = []
    for row in rows:
        r = records["__".join([app, "std", row.way, row.method, row.stream])]
        assert rec.check_record(r) == []
        verdict = ck.check_run(r)
        assert verdict["verdict"] == "pass", (r["run_key"], verdict)
        assert verdict["conditions"]["clipboard"] == "pass" and r["restored"] is True
        assert r["window_position"]["source"] == "ax"
        # A floating way pastes each of the two sentences once; the other way pastes nothing.
        floating = row.way.startswith("floating")
        actions = [a["action"] for a in r["action_log"]]
        assert actions.count("paste") == (2 if floating else 0)
        assert (r["clipboard"]["restore_delay_ms"] is not None) == floating
        assert {w["unit"] for w in r["word_times"]} == {"sentence" if floating else "word"}
        stream = st.load_stream(st.resolve_stream_path(row.stream))
        finals: set[int] = set()
        polished: set[int] = set()
        for ev, state in zip(stream.events, st.expected_states(stream, row.way), strict=True):
            if ev.type == "final":
                finals.add(ev.sentence)
            elif ev.type == "polish":
                polished.add(ev.sentence)
            want_window.append({"text": state["window"], "polishing": bool(finals - polished)})
        want_window.append({"text": "", "polishing": False})  # hidden when the run ends
    assert trace_of(tmp_path, app)["window"] == want_window


@pytest.mark.parametrize("fault", ["focus", "author"])
def test_a_stop_right_after_cmd_v_puts_the_clipboard_back(
    executable: Path, tmp_path: Path, fault: str
) -> None:
    args = ("--plan", str(WINDOW_PLAN), "--only")
    key = "notes__std__floating_after_polish__paste__append_only"
    free = dry_run(executable, tmp_path / "free", *args, key)
    assert free.returncode == 0, free.stdout + free.stderr
    first = trace_of(tmp_path / "free", "notes")["received"].index("cmd_v") + 1
    out = tmp_path / "stopped"
    proc = dry_run(executable, out, *args, key, "--dry-run-fault", f"{fault}:{first}")
    assert proc.returncode == STOPPED, proc.stdout + proc.stderr
    (r,) = records_in(out)
    assert r["stopped_by"] == fault and rec.check_record(r) == []
    assert r["clipboard"]["marker_kept"] is True
    trace = trace_of(out, "notes")
    assert trace["received_after_fault"] == 0
    assert trace["window"][-1] == {"text": "", "polishing": False}


def test_a_stop_between_the_clipboard_and_cmd_v_puts_the_clipboard_back(
    executable: Path, tmp_path: Path
) -> None:
    key = "notes__std__floating_after_polish__paste__append_only"
    args = ("--plan", str(WINDOW_PLAN), "--only", key, "--dry-run-fault", "lend:1")
    proc = dry_run(executable, tmp_path, *args)
    assert proc.returncode == STOPPED, proc.stdout + proc.stderr
    (r,) = records_in(tmp_path)
    assert r["stopped_by"] == "author" and rec.check_record(r) == []
    assert r["clipboard"]["marker_kept"] is True
    assert "cmd_v" not in trace_of(tmp_path, "notes")["received"]


def test_a_window_without_a_caret_uses_the_fixed_place(executable: Path, tmp_path: Path) -> None:
    key = "notes__std__floating_after_polish__paste__revising"
    args = ("--plan", str(WINDOW_PLAN), "--only", key, "--dry-run-field", "copyonly")
    proc = dry_run(executable, tmp_path, *args)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    (r,) = records_in(tmp_path)
    assert rec.check_record(r) == [] and ck.check_run(r)["verdict"] == "pass"
    assert r["window_position"]["source"] == "fixed"


def test_every_window_way_plays_on_the_field_expected_to_fail(
    executable: Path, tmp_path: Path
) -> None:
    # T1 runs every way there, so the paste must be sent in Terminal; no other Cmd key is.
    rows = []
    for way, method in (
        ("floating_at_final", "keys"),
        ("floating_after_polish", "paste"),
        ("confirmed_with_window", "keys"),
    ):
        key = f"terminal__secure__{way}__{method}__revising"
        rows.append(f"{key},terminal,secure,{way},{method},revising,yes,no,no")
    plan = write_plan(tmp_path / "plan.csv", *rows)
    proc = dry_run(executable, tmp_path / "out", "--plan", str(plan))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    records = records_in(tmp_path / "out")
    assert len(records) == 3
    for r in records:
        assert rec.check_record(r) == [] and r["stopped_by"] is None
        assert ck.check_run(r)["verdict"] == "recorded"
    commands = [k for k in trace_of(tmp_path / "out", "terminal")["received"] if k[:4] == "cmd_"]
    assert commands == ["cmd_v"] * 4


# T7: composing text through the input method ------------------------------------------------


@pytest.mark.parametrize("before", ["", OWN_TEXT])
def test_composing_passes_and_composes_only_the_open_sentence(
    executable: Path, tmp_path: Path, before: str
) -> None:
    args = ["--plan", str(IME_PLAN), "--app", "notes"]
    if before:
        args += ["--dry-run-text", before, "--dry-run-caret", "5"]
    proc = dry_run(executable, tmp_path, *args)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    records = {r["stream_id"]: r for r in records_in(tmp_path)}
    assert set(records) == {"append_only", "revising"}
    calls = trace_of(tmp_path, "notes")["ime"]
    want: list[list[str]] = []
    for name in ("append_only", "revising"):
        r = records[name]
        assert rec.check_record(r) == []
        verdict = ck.check_run(r)
        assert verdict["verdict"] == "pass", (r["run_key"], verdict)
        assert r["restored"] is True and r["undo"] is not None
        assert {w["unit"] for w in r["word_times"]} == {"word"}
        # The input method's client is read once too, and holds the final text.
        assert [b["text"] for b in r["read_backs"] if b["method"] == "imk"] == [
            r["final_read_back"]["text"]
        ]
        results = {a["result"] for a in r["action_log"] if a["action"].startswith("ime_")}
        assert results == {"ok"}
        # What is composing after each event, from T3's expected states.
        want.append(["begin"])
        stream = st.load_stream(st.resolve_stream_path(name))
        marked = ""
        for ev, state in zip(stream.events, st.expected_states(stream, "composing"), strict=True):
            now = state["marked"]
            if ev.type == "polish":
                # Taken away while the polished text goes in, then set again.
                want += [["mark", ""]] if marked else []
                want.append(["replace", ""])
                want += [["mark", now]] if now else []
            elif ev.type == "final":
                want.append(["commit", ev.text])
            elif now != marked:
                want.append(["mark", now])
            marked = now
    want.append(["end"])  # once, after the last run
    got = [[c[0], *(t.strip() for t in c[1:])] for c in calls]
    # How much of the polished sentence is new text is the replacement rule's business.
    assert [["replace", ""] if c[0] == "replace" else c for c in got] == want
    assert trace_of(tmp_path, "notes")["final_text"] == before


@pytest.mark.parametrize("fault", ["focus", "author"])
def test_a_stop_while_composing_gives_the_input_source_back(
    executable: Path, tmp_path: Path, fault: str
) -> None:
    key = "notes__std__composing__imk__append_only"
    args = ("--plan", str(IME_PLAN), "--only", key)
    free = dry_run(executable, tmp_path / "free", *args)
    assert free.returncode == 0, free.stdout + free.stderr
    first = trace_of(tmp_path / "free", "notes")["received"].index("ime_mark") + 1
    out = tmp_path / "stopped"
    proc = dry_run(executable, out, *args, "--dry-run-fault", f"{fault}:{first}")
    assert proc.returncode == STOPPED, proc.stdout + proc.stderr
    (r,) = records_in(out)
    assert r["stopped_by"] == fault and rec.check_record(r) == []
    trace = trace_of(out, "notes")
    assert trace["received_after_fault"] == 0
    assert [c[0] for c in trace["ime"]] == ["begin", "mark", "end"]


def test_the_input_source_comes_back_before_a_run_of_another_way(
    executable: Path, tmp_path: Path
) -> None:
    plan = write_plan(
        tmp_path / "plan.csv",
        "notes__std__composing__imk__append_only,notes,std,composing,imk,append_only,no,no,no",
        "notes__std__confirmed__ax__append_only,notes,std,confirmed,ax,append_only,no,no,no",
    )
    proc = dry_run(executable, tmp_path / "out", "--plan", str(plan))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    names = [c[0] for c in trace_of(tmp_path / "out", "notes")["ime"]]
    assert names.count("begin") == names.count("end") == 1 and names[-1] == "end"


def test_only_a_run_through_the_input_method_starts_with_it_selected(
    executable: Path, tmp_path: Path
) -> None:
    ime = plistlib.loads((PROTO / "ime" / "Info.plist").read_bytes())["CFBundleIdentifier"]
    source = ("--dry-run-input-source", ime, "--app", "textedit")
    other = dry_run(executable, tmp_path / "other", *source)
    assert other.returncode == STOPPED, other.stdout + other.stderr
    (r,) = records_in(tmp_path / "other")
    assert r["stopped_by"] == "error" and rec.check_record(r) == []
    assert trace_of(tmp_path / "other", "textedit")["received"] == []
    own = dry_run(executable, tmp_path / "own", "--plan", str(IME_PLAN), *source)
    assert own.returncode == 0, own.stdout + own.stderr


@pytest.mark.parametrize("before", ["", OWN_TEXT])
def test_nothing_is_dictated_before_the_caret_is_in_place(
    executable: Path, tmp_path: Path, before: str
) -> None:
    args = ["--plan", str(IME_PLAN), "--app", "textedit", "--dry-run-field", "latecaret"]
    if before:
        args += ["--dry-run-text", before, "--dry-run-caret", "5"]
    proc = dry_run(executable, tmp_path, *args)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    records = records_in(tmp_path)
    assert [ck.check_run(r)["verdict"] for r in records] == ["pass", "pass"]
    assert trace_of(tmp_path, "textedit")["final_text"] == before


def test_the_input_method_builds_and_matches_its_info_plist(tmp_path: Path) -> None:
    # Built but never installed here: installing changes the user's input methods.
    proc = subprocess.run(
        ["bash", str(PROTO / "ime" / "build.sh"), "--no-install", "--build-dir", str(tmp_path)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
        timeout=300,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    info = plistlib.loads((tmp_path / "TextEntryIME.app/Contents/Info.plist").read_bytes())
    link = (PROTO / "Sources" / "InputMethod.swift").read_text(encoding="utf-8")
    assert f'bundleId = "{info["CFBundleIdentifier"]}"' in link
    main = (PROTO / "ime" / "main.swift").read_text(encoding="utf-8")
    assert f"@objc({info['InputMethodServerControllerClass']})" in main


# T8: the probe of text already in the field --------------------------------------------------


def probe_results(record: dict[str, Any]) -> list[tuple[str, str, str, str]]:
    """Per case: read, select and replace as the app found them, and check-run's comparison."""
    assert rec.check_record(record) == []
    verdict = ck.check_run(record)
    assert verdict["verdict"] == "recorded", verdict
    return [(c["read"], c["select"], c["replace"], c["replace_check"]) for c in verdict["cases"]]


@pytest.mark.parametrize("before", ["", OWN_TEXT])
def test_the_probe_changes_only_its_target_on_every_route(
    executable: Path, tmp_path: Path, before: str
) -> None:
    assert [r.method for r in rec.read_plan(PROBE_PLAN)] == ["ax", "keys", "imk"]
    args = ["--plan", str(PROBE_PLAN)]
    if before:
        args += ["--dry-run-text", before, "--dry-run-caret", "5"]
    proc = dry_run(executable, tmp_path, *args)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    records = {r["route"]: r for r in records_in(tmp_path)}
    all_yes = ("yes", "yes", "yes", "pass")
    assert probe_results(records["ax"]) == [all_yes] * 3
    assert probe_results(records["keys"]) == [all_yes] * 3
    # An input method has no call that selects.
    assert probe_results(records["imk"]) == [("yes", "not available", "yes", "pass")] * 3
    for route, method in {"ax": "ax", "keys": "copy"}.items():
        selected = [c["select"]["read_back"] for c in records[route]["cases"]]
        assert [(s["method"], s["text"]) for s in selected] == [
            (method, c["target"]) for c in st.load_probe()["cases"]
        ]
    trace = trace_of(tmp_path, "textedit")
    assert trace["final_text"] == before
    assert [c[0] for c in trace["ime"]] == ["begin", *["replace"] * 3, "end"]


@pytest.mark.parametrize("before", ["", OWN_TEXT])
def test_the_probe_on_a_field_read_only_by_copy(
    executable: Path, tmp_path: Path, before: str
) -> None:
    args = ["--plan", str(PROBE_PLAN), "--dry-run-field", "copyonly"]
    proc = dry_run(executable, tmp_path, *args, "--dry-run-text", before)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    records = {r["route"]: r for r in records_in(tmp_path)}
    none = "not available"
    assert probe_results(records["ax"]) == [(none, none, none, "not measured")] * 3
    assert probe_results(records["keys"]) == [("yes", "yes", "yes", "pass")] * 3
    # The input method cannot read here, so it cannot check its range and replaces nothing.
    assert probe_results(records["imk"]) == [(none, none, none, "not measured")] * 3
    assert trace_of(tmp_path, "textedit")["final_text"] == before


def test_text_like_the_preparations_end_is_kept(executable: Path, tmp_path: Path) -> None:
    # While the last word is still on its way, the field reads as the preparation alone: its own
    # " note." stands in for that word. It must not count as empty.
    args = ("--plan", str(PROBE_PLAN), "--only", "textedit__std__probe__ax__probe")
    own = ("--dry-run-field", "latetext", "--dry-run-text", " note.", "--dry-run-caret", "0")
    dry_run(executable, tmp_path, *args, *own)
    (r,) = records_in(tmp_path)
    assert r["content_before"]["text"] == " note."
    assert trace_of(tmp_path, "textedit")["final_text"].endswith(" note.")


def test_the_probe_on_a_field_with_a_hint(executable: Path, tmp_path: Path) -> None:
    # Claude Code's input in VS Code: the caret is at the hint's end, not at 0.
    args = ("--plan", str(PROBE_PLAN), "--only", "textedit__std__probe__keys__probe")
    proc = dry_run(executable, tmp_path, *args, "--dry-run-field", "hint")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    (r,) = records_in(tmp_path)
    assert probe_results(r) == [("yes", "yes", "yes", "pass")] * 3
    assert trace_of(tmp_path, "textedit")["final_text"] == ""


def test_the_probe_on_a_field_like_slacks_message_field(executable: Path, tmp_path: Path) -> None:
    # Slack, 2026-12-28: an Accessibility write that says yes and changes nothing, an empty
    # field that reads as a line break, and at first no focused element, then a wrong one.
    args = ("--plan", str(PROBE_PLAN), "--dry-run-field", "electron")
    proc = dry_run(executable, tmp_path, *args)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    records = {r["route"]: r for r in records_in(tmp_path)}
    assert {r["content_before"]["text"] for r in records.values()} == {""}
    assert probe_results(records["ax"]) == [("yes", "yes", "no", "fail")] * 3
    assert probe_results(records["keys"]) == [("yes", "yes", "yes", "pass")] * 3
    assert probe_results(records["imk"]) == [("yes", "not available", "yes", "pass")] * 3
    assert trace_of(tmp_path, "textedit")["final_text"] == ""


def test_a_line_break_the_field_really_holds_is_kept(executable: Path, tmp_path: Path) -> None:
    # An ordinary field still shows its own line break after the run's text: it is content. The
    # probe has no undo walk, so only the restore stands between the run and that line break.
    args = ("--plan", str(PROBE_PLAN), "--dry-run-text", "\n", "--dry-run-caret", "0")
    proc = dry_run(executable, tmp_path, *args)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert len(records_in(tmp_path)) == 3
    assert trace_of(tmp_path, "textedit")["final_text"] == "\n"


@pytest.mark.parametrize(("route", "field"), [("ax", "stuckselection"), ("keys", "noword")])
def test_the_probe_replaces_nothing_it_did_not_select(
    executable: Path, tmp_path: Path, route: str, field: str
) -> None:
    key = f"textedit__std__probe__{route}__probe"
    args = ("--plan", str(PROBE_PLAN), "--only", key, "--dry-run-field", field)
    proc = dry_run(executable, tmp_path, *args)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    (r,) = records_in(tmp_path)
    assert probe_results(r) == [("yes", "no", "not available", "not measured")] * 3
    received = trace_of(tmp_path, "textedit")["received"]
    prepared = len(st.load_probe()["field"].split())
    assert "ax_set_text" not in received and received.count("text") == 3 * prepared


@pytest.mark.parametrize("fault", ["focus", "author"])
def test_a_stopped_probe_still_records_every_case(
    executable: Path, tmp_path: Path, fault: str
) -> None:
    key = "textedit__std__probe__keys__probe"
    args = ("--plan", str(PROBE_PLAN), "--only", key)
    free = dry_run(executable, tmp_path / "free", *args)
    assert free.returncode == 0, free.stdout + free.stderr
    # The first case has its target selected; nothing may replace it after the stop.
    at = trace_of(tmp_path / "free", "textedit")["received"].index("select_word_right") + 1
    out = tmp_path / "stopped"
    proc = dry_run(executable, out, *args, "--dry-run-fault", f"{fault}:{at}")
    assert proc.returncode == STOPPED, proc.stdout + proc.stderr
    (r,) = records_in(out)
    assert r["stopped_by"] == fault and rec.check_record(r) == []
    assert ck.check_run(r)["verdict"] == "invalid"
    assert [c["read"]["result"] for c in r["cases"]] == ["yes", "not available", "not available"]
    assert {c["replace"]["result"] for c in r["cases"]} == {"not available"}
    assert trace_of(out, "textedit")["received_after_fault"] == 0


def test_a_probe_that_cannot_restore_the_field_stops_after_that_case(
    executable: Path, tmp_path: Path
) -> None:
    # The field holds text and ignores selections, so the run's text cannot be deleted safely.
    key = "textedit__std__probe__ax__probe"
    args = ("--plan", str(PROBE_PLAN), "--only", key, "--dry-run-field", "stuckselection")
    proc = dry_run(executable, tmp_path, *args, "--dry-run-text", OWN_TEXT)
    assert proc.returncode == STOPPED, proc.stdout + proc.stderr
    (r,) = records_in(tmp_path)
    assert r["stopped_by"] == "error" and rec.check_record(r) == []
    assert [c["read"]["result"] for c in r["cases"]] == ["yes", "not available", "not available"]
    trace = trace_of(tmp_path, "textedit")
    assert trace["final_text"] == OWN_TEXT + st.load_probe()["field"]
    assert not {"backspace", "ax_set_text"} & set(trace["received"])


def test_the_authors_batch_answer_goes_into_run_records_only(
    executable: Path, tmp_path: Path
) -> None:
    plan = write_plan(
        tmp_path / "plan.csv",
        "notes__std__probe__ax__probe,notes,std,probe,ax,probe,no,no,no",
        "notes__std__confirmed__ax__append_only,notes,std,confirmed,ax,append_only,no,no,no",
    )
    proc = dry_run(executable, tmp_path / "out", "--plan", str(plan), "--dry-run-answer", "yes")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    records = {r["record_type"]: r for r in records_in(tmp_path / "out")}
    assert [rec.check_record(r) for r in records.values()] == [[], []]
    assert records["run"]["author_no_text_elsewhere"] == "yes"
    assert "author_no_text_elsewhere" not in records["probe"]
    # Asked, so a recorded test to the checker (T10), not a smoke run.
    assert records["run"]["prototype"]["started_by"] == "open_flag_asked"
    assert ck.check_run(records["run"])["details"]["latency_judged"] is True


def test_ask_author_without_a_batch_is_an_error(executable: Path) -> None:
    # Alone it would do nothing, and a later batch would look asked for but not be.
    proc = subprocess.run(
        [str(executable), "--ask-author"], capture_output=True, text=True, check=False, timeout=60
    )
    assert proc.returncode != 0
    assert "--ask-author needs --start-batch" in proc.stdout + proc.stderr


def test_the_probe_is_refused_on_the_field_expected_to_fail(
    executable: Path, tmp_path: Path
) -> None:
    row = "terminal__secure__probe__keys__probe,terminal,secure,probe,keys,probe,yes,no,no"
    proc = dry_run(
        executable, tmp_path / "out", "--plan", str(write_plan(tmp_path / "plan.csv", row))
    )
    assert proc.returncode not in (0, STOPPED)
    assert not list((tmp_path / "out").rglob("*__a1.json"))
