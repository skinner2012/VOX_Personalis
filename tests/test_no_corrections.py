"""Tests for the ``--no_corrections`` training mode (S3-M0 T11).

The function that builds the training table is checked with a temporary feedback directory
holding one unconsumed correction and a small generated manifest. No model is loaded, no
training runs and no real audio is read (the correction's WAV is one generated second of
silence).
"""

import json
import wave
from pathlib import Path

import pandas as pd
import pytest
from feedback_finetune.manifest import build_training_table, mark_consumed


def _original_train_df() -> pd.DataFrame:
    # Only the columns the table code touches; values are arbitrary.
    return pd.DataFrame(
        {
            "file_name": [f"orig_{i}" for i in range(3)],
            "audio_path_resolved": [f"/nonexistent/orig_{i}.wav" for i in range(3)],
            "transcript_raw": ["a", "b", "c"],
            "split": ["train"] * 3,
            "duration_sec": [1.0] * 3,
            "duration_bin": ["1-3s"] * 3,
            "pair_sha256": [f"sha{i}" for i in range(3)],
        }
    )


@pytest.fixture
def feedback_dir(tmp_path: Path) -> Path:
    """A feedback directory with one unconsumed correction."""
    correction = tmp_path / "corr_1"
    correction.mkdir()
    with wave.open(str(correction / "audio.wav"), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        wf.writeframes(b"\x00\x00" * 16000)
    (correction / "correction.json").write_text(
        json.dumps({"corrected_text": "hello there"}), encoding="utf-8"
    )
    return tmp_path


def test_flag_returns_original_rows_and_nothing_to_mark(feedback_dir: Path) -> None:
    original = _original_train_df()
    table, to_mark = build_training_table(original, feedback_dir, no_corrections=True)
    assert list(table["file_name"]) == list(original["file_name"])
    assert to_mark == []


def test_without_flag_adds_the_correction(feedback_dir: Path) -> None:
    original = _original_train_df()
    table, to_mark = build_training_table(original, feedback_dir, no_corrections=False)
    assert len(table) == len(original) + 1
    assert to_mark == [feedback_dir / "corr_1"]


def test_flag_needs_no_feedback_dir_but_normal_mode_does() -> None:
    table, to_mark = build_training_table(_original_train_df(), None, no_corrections=True)
    assert len(table) == 3
    assert to_mark == []
    with pytest.raises(ValueError):
        build_training_table(_original_train_df(), None)


def test_marking_the_flag_list_writes_no_marker(feedback_dir: Path) -> None:
    _, to_mark = build_training_table(_original_train_df(), feedback_dir, no_corrections=True)
    mark_consumed(
        correction_dirs=to_mark, batch_id="b", output_checkpoint="c", eval_status="improved"
    )
    assert list(feedback_dir.rglob("consumed.marker")) == []


# --- CLI layer: argument parsing only; main() is never called ------------------------


def _parse(monkeypatch: pytest.MonkeyPatch, *argv: str):  # noqa: ANN202
    from feedback_finetune.cli import parse_args

    monkeypatch.setattr("sys.argv", ["feedback_finetune", *argv])
    return parse_args()


_BASE = ["--original_manifest", "m.csv", "--output_dir", "o"]


def test_parser_accepts_flag_without_feedback_dir(monkeypatch: pytest.MonkeyPatch) -> None:
    args = _parse(monkeypatch, "--no_corrections", *_BASE)
    assert args.no_corrections is True
    assert args.feedback_dir is None


def test_parser_requires_feedback_dir_without_flag(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(SystemExit) as exc:
        _parse(monkeypatch, *_BASE)
    assert exc.value.code == 2


def test_parser_rejects_flag_with_include_consumed(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(SystemExit) as exc:
        _parse(monkeypatch, "--no_corrections", "--include_consumed", *_BASE)
    assert exc.value.code == 2


def test_help_lists_the_flag(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    # --help goes through the real parser, so removing the flag from the CLI fails this.
    with pytest.raises(SystemExit) as exc:
        _parse(monkeypatch, "--help")
    assert exc.value.code == 0
    assert "--no_corrections" in capsys.readouterr().out
