"""Tests for the redaction of run records (S3-M3 T4, ``redact.py``).

The fixture is a valid run record whose note and read-backs hold words that are not test text:
a made-up name and a shell prompt, as a Terminal read-back would. ``redact`` must replace those
words and nothing else, write copies without touching the raw files, and ``redact --check``
must tell the two apart.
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
from text_entry import redact as rd
from text_entry import streams as st
from text_entry.cli import main

REPO_ROOT = Path(__file__).resolve().parents[1]
MODULE = REPO_ROOT / "scripts" / "text_entry" / "redact.py"
SYSTEM_PYTHON = Path("/usr/bin/python3")

FOCUS = {"frontmost_app": "com.apple.Notes", "focused_element": "AXTextArea:1"}
FIELD = "Start of the note.  End of the note."
VOCABULARY = st.load_vocabulary()


def rb(text: str) -> dict[str, Any]:
    return {"method": "ax", "text": text}


def record() -> dict[str, Any]:
    return {
        "record_type": "run",
        "format_version": 1,
        "session_id": "2026-12-20_1",
        "run_key": "notes__std__interim__keys__append_only__a1",
        "app_bundle_id": "com.apple.Notes",
        "app_version": "4.11",
        "machine": "macbook_pro",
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
        "content_prepared": rb(FIELD),
        "electron_ax_switch_set": False,
        "stopped_by": None,
        "notes": "Zelda's phone rang at 3, café closed.",
        "stream_id": "append_only",
        "way": "interim",
        "method": "keys",
        "text_substitution": {},
        "key_events": None,
        "focus_start": dict(FOCUS),
        "action_log": [],
        "focus_end": dict(FOCUS),
        "read_backs": [
            rb("Start of the note. So the follo End of the note."),
            rb("someone@laptop ~ % Start of the note."),
        ],
        "final_read_back": rb("Start of the note. So. End of the note."),
        "word_times": None,
        "clipboard": {"marker_kept": True, "restore_delay_ms": None, "change_count": 0},
        "undo": None,
        "end_selection": None,
        "author_no_text_elsewhere": "yes",
        "restored": True,
        "window_position": None,
    }


SESSION = {
    "session_id": "2026-12-20_1",
    "machine": "macbook_pro",
    "macos_version": "15.2",
    "prototype_commit": "b3048af",
    "app_sha256": "0" * 64,
    "ime_sha256": "0" * 64,
    "accessibility_granted": True,
}


def raw_dir(tmp_path: Path) -> Path:
    raw = tmp_path / "raw" / "2026-12-20_1"
    raw.mkdir(parents=True)
    r = record()
    rec.write_json(raw / f"{r['run_key']}.json", r)
    rec.write_json(raw / "session.json", SESSION)
    rec.write_json(raw / f"{r['run_key']}.verdict.json", ck.check_run(r))
    return raw


# ---------------------------------------------------------------------------------------------
# T4 acceptance
# ---------------------------------------------------------------------------------------------


def test_redact_replaces_unknown_words_in_a_note_and_a_read_back() -> None:
    out, count = rd.redact_record(record(), VOCABULARY)
    # "Zelda's" is one word, its apostrophe included (T3's WORD_RE).
    assert out["notes"] == (
        "[redacted 7 chars] [redacted 5 chars] [redacted 4 chars] at 3, café [redacted 6 chars]."
    )
    # "follo" is part of "follow", caught mid-word: only whole vocabulary words are kept.
    assert out["read_backs"][0]["text"] == (
        "Start of the note. So the [redacted 5 chars] End of the note."
    )
    assert out["read_backs"][1]["text"] == (
        "[redacted 7 chars]@[redacted 6 chars] ~ % Start of the note."
    )
    assert out["final_read_back"]["text"] == "Start of the note. So. End of the note."
    assert count == 7
    # Every field outside the free text is unchanged, and the input record too.
    assert {k: v for k, v in out.items() if k not in ("notes", "read_backs")} == {
        k: v for k, v in record().items() if k not in ("notes", "read_backs")
    }
    assert record()["notes"].startswith("Zelda")


def test_redact_check_exits_1_before_and_0_after(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    raw = raw_dir(tmp_path)
    stored = tmp_path / "results" / "runs" / "2026-12-20_1"
    assert main(["redact", "--check", str(raw)]) == 1
    out = capsys.readouterr().out
    assert "record.notes: 4 word(s) not in the vocabulary" in out
    assert "Zelda" not in out and "laptop" not in out  # the check names fields, not words
    assert main(["redact", str(raw), "--out-dir", str(stored)]) == 0
    assert main(["redact", "--check", str(stored)]) == 0
    assert sorted(p.name for p in stored.iterdir()) == sorted(p.name for p in raw.iterdir())
    # The raw record is unchanged: redaction affects only the stored copy.
    assert json.loads((raw / "notes__std__interim__keys__append_only__a1.json").read_text())[
        "notes"
    ].startswith("Zelda")


def test_redact_imports_only_the_standard_library() -> None:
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
# More of the redaction
# ---------------------------------------------------------------------------------------------


def test_redacting_twice_changes_nothing() -> None:
    once, _ = rd.redact_record(record(), VOCABULARY)
    twice, count = rd.redact_record(once, VOCABULARY)
    assert twice == once and count == 0
    assert rd.check_redacted(once, VOCABULARY) == []


def test_vocabulary_words_are_kept_whatever_their_case_and_apostrophe() -> None:
    text, count = rd.redact_text("IT\u2019S the Follow-Up, Café? 你好", VOCABULARY)
    assert text == "IT\u2019S the Follow-Up, Café? [redacted 2 chars]"
    assert count == 1


def test_redact_never_overwrites_a_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    raw = raw_dir(tmp_path)
    assert main(["redact", str(raw), "--out-dir", str(raw)]) == 1
    assert "the output exists already; not overwritten" in capsys.readouterr().out
    assert main(["redact", "--check", str(raw)]) == 1  # still the raw text
    # Nor an earlier stored copy.
    stored = tmp_path / "stored"
    assert main(["redact", str(raw), "--out-dir", str(stored)]) == 0
    capsys.readouterr()
    assert main(["redact", str(raw), "--out-dir", str(stored)]) == 1
    assert capsys.readouterr().out.count("not overwritten") == 3


def test_a_record_outside_the_format_is_not_written(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # An unknown key could carry text that redact does not know to clean.
    r = record()
    r["window_text"] = "Zelda"
    src = tmp_path / "r.json"
    rec.write_json(src, r)
    out_dir = tmp_path / "out"
    assert main(["redact", str(src), "--out-dir", str(out_dir)]) == 1
    assert "unknown keys" in capsys.readouterr().out
    assert not (out_dir / "r.json").exists()


def test_redact_needs_an_out_dir(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["redact", str(raw_dir(tmp_path))]) == 1
    assert "--out-dir is required" in capsys.readouterr().out


@pytest.mark.skipif(not SYSTEM_PYTHON.exists(), reason="no system python3 on this machine")
def test_redact_runs_on_the_system_python(tmp_path: Path) -> None:
    # T10: redact runs on the MacBook Pro with the system python3 (3.9).
    raw = raw_dir(tmp_path)
    stored = tmp_path / "stored"
    for argv in (
        ["redact", str(raw), "--out-dir", str(stored)],
        ["redact", "--check", str(stored)],
    ):
        proc = subprocess.run(
            [str(SYSTEM_PYTHON), "-s", "-m", "scripts.text_entry", *argv],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
            env={"PATH": "/usr/bin:/bin"},
        )
        assert proc.returncode == 0, proc.stdout + proc.stderr


def test_a_fake_verdict_is_not_copied_and_fails_the_check(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    raw = raw_dir(tmp_path)
    fake = raw / "notes__std__interim__keys__revising__a1.verdict.json"
    rec.write_json(fake, {"run_key": "notes__std__interim__keys__revising__a1", "x": "Zelda"})
    stored = tmp_path / "stored"
    assert main(["redact", str(raw), "--out-dir", str(stored)]) == 1
    assert not (stored / fake.name).exists()
    shutil.copyfile(fake, stored / fake.name)
    capsys.readouterr()
    assert main(["redact", "--check", str(stored)]) == 1
    out = capsys.readouterr().out
    assert f"{fake.name}: verdict: lacks" in out
    assert "Zelda" not in out


def test_the_check_refuses_text_under_an_unknown_key(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # The vocabulary check reads only TEXT_KEYS; the format check catches any other key.
    stored = tmp_path / "stored"
    stored.mkdir()
    r, _ = rd.redact_record(record(), VOCABULARY)
    r["window_text"] = "Zelda"
    rec.write_json(stored / f"{r['run_key']}.json", r)
    assert main(["redact", "--check", str(stored)]) == 1
    assert "record: unknown keys ['window_text']" in capsys.readouterr().out


def test_a_session_file_outside_the_format_is_not_copied(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    raw = raw_dir(tmp_path)
    rec.write_json(raw / "session.json", dict(SESSION, machine="Zelda's laptop"))
    stored = tmp_path / "stored"
    assert main(["redact", str(raw), "--out-dir", str(stored)]) == 1
    assert "session.json: [session] session.machine: not one of" in capsys.readouterr().out
    assert not (stored / "session.json").exists()
