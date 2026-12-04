"""Tests for the eval-only run record (S3-M0 T6).

No model is loaded and no real audio is read: the model loader and the decoding steps are
replaced by fakes, and tables are either small generated ones or the committed S1-M7
predictions.
"""

import json
import sys
from pathlib import Path

import pandas as pd
import pytest
from fine_tuning import cli
from fine_tuning.run_record import (
    build_run_record,
    compare_predictions,
    installed_versions,
    pinned_package_names,
    read_check_file,
    repo_relative_path,
    write_run_record,
)

REPO = Path(__file__).resolve().parent.parent
FIXED_INPUT = REPO / "results/M7_feedback_finetune/predictions.csv"
MANIFEST_SHA = "m" * 64
ADAPTER_SHA = "a" * 64
ALLOWED_KEYS = {
    "split",
    "n_clips",
    "n_words",
    "n_errors",
    "insertions",
    "deletions",
    "substitutions",
    "wer",
    "n_fully_correct",
    "fully_correct_share",
    "buckets",
    "beam_size",
    "temperature",
    "textnorm",
    "base_model",
    "adapter_sha256",
    "runtime",
    "manifest_sha256",
    "device",
    "versions",
    "git_commit_sha",
    "timestamp",
    "reproduction",
}
BUCKET_KEYS = {
    "bucket",
    "n_clips",
    "n_words",
    "n_errors",
    "wer",
    "n_fully_correct",
    "fully_correct_share",
}


def _fixed() -> pd.DataFrame:
    return pd.read_csv(FIXED_INPUT, keep_default_na=False)


def _record(df: pd.DataFrame, **overrides) -> dict:
    kwargs = {
        "split": "val",
        "beam_size": 1,
        "temperature": 0.0,
        "base_model": "openai/whisper-small.en",
        "adapter_sha256": ADAPTER_SHA,
        "manifest_sha256": MANIFEST_SHA,
        "device": "cpu",
        "git_commit_sha": "g" * 40,
        "timestamp": "2026-12-03T00:00:00Z",
    }
    kwargs.update(overrides)
    return build_run_record(df, **kwargs)


def _walk(value):
    """Yield every scalar in a nested JSON value."""
    if isinstance(value, dict):
        for v in value.values():
            yield from _walk(v)
    elif isinstance(value, list):
        for v in value:
            yield from _walk(v)
    else:
        yield value


def test_record_from_fixed_input() -> None:
    record = _record(_fixed())
    assert record["n_errors"] == 615
    assert record["n_words"] == 1806
    assert record["n_clips"] == 361
    assert record["insertions"] + record["deletions"] + record["substitutions"] == 615
    assert [b["bucket"] for b in record["buckets"]] == ["1-3", "4-7", "8-12", "13+"]
    assert all(set(b) == BUCKET_KEYS for b in record["buckets"])
    assert sum(b["n_clips"] for b in record["buckets"]) == 361
    assert record["textnorm"] == "textnorm_v2"
    assert record["runtime"] == "hf-peft"
    assert set(record) <= ALLOWED_KEYS - {"reproduction"}


def test_versions_cover_the_twenty_pinned_packages() -> None:
    names = pinned_package_names()
    assert len(names) == 20
    assert set(installed_versions()) == set(names)


def test_compare_with_itself_is_identical() -> None:
    df = _fixed()
    block = compare_predictions(df, df.copy(), "results/M7_feedback_finetune/predictions.csv")
    assert block == {
        "compared_with": "results/M7_feedback_finetune/predictions.csv",
        "n_compared": 361,
        "n_different": 0,
        "identical": True,
    }


def test_one_altered_hypothesis_is_one_difference() -> None:
    df = _fixed()
    altered = df.copy()
    altered.loc[0, "hypothesis"] = altered.loc[0, "hypothesis"] + " extra"
    block = compare_predictions(df, altered, "x.csv")
    assert (block["n_compared"], block["n_different"], block["identical"]) == (361, 1, False)


def test_different_clip_sets_are_not_identical() -> None:
    df = _fixed()
    block = compare_predictions(df, df.iloc[1:].copy(), "x.csv")
    assert block["n_compared"] == 360
    assert block["n_different"] == 0
    assert block["identical"] is False


def test_compare_ignores_case_and_punctuation_in_older_files() -> None:
    df = _fixed()
    older = df.copy()
    older["hypothesis"] = older["hypothesis"].str.upper() + "."
    assert compare_predictions(df, older, "x.csv")["identical"] is True


def test_repo_relative_path_refuses_outside_the_repo(tmp_path: Path) -> None:
    assert repo_relative_path(FIXED_INPUT) == "results/M7_feedback_finetune/predictions.csv"
    outside = tmp_path / "p.csv"
    outside.write_text("x")
    with pytest.raises(ValueError):
        repo_relative_path(outside)


def test_written_record_holds_no_path(tmp_path: Path) -> None:
    df = _fixed()
    results = tmp_path / "records" / "val_greedy"
    reproduction = compare_predictions(df, df.copy(), repo_relative_path(FIXED_INPUT))
    record = _record(df, reproduction=reproduction)
    write_run_record(results, df, record)

    assert sorted(p.name for p in results.iterdir()) == [
        "metrics.json",
        "predictions.csv",
        "report.md",
    ]
    metrics = json.loads((results / "metrics.json").read_text())
    assert set(metrics) <= ALLOWED_KEYS
    assert metrics["reproduction"]["identical"] is True
    for value in _walk(metrics):
        assert str(tmp_path) not in str(value)
    for line in (results / "report.md").read_text().splitlines():
        assert str(tmp_path) not in line
    # The compared file is named by a relative path.
    assert not Path(metrics["reproduction"]["compared_with"]).is_absolute()


def test_metrics_and_report_hold_no_clip_text(tmp_path: Path) -> None:
    marker = "zxqmarkerword"
    df = pd.DataFrame(
        {
            "file_name": ["a.wav", "b.wav"],
            "split": ["val", "val"],
            "duration_sec": [1.0, 2.0],
            "cer": [0.1, 0.1],
            "reference": [f"{marker} one two", f"three {marker}"],
            "hypothesis": [f"{marker} one", f"three {marker} four"],
            "word_insertions": [0, 1],
            "word_deletions": [1, 0],
            "word_substitutions": [0, 0],
        }
    )
    reproduction = compare_predictions(df, df.copy(), "x.csv")
    record = _record(df, reproduction=reproduction)
    write_run_record(tmp_path, df, record)
    assert marker not in (tmp_path / "metrics.json").read_text()
    assert marker not in (tmp_path / "report.md").read_text()
    assert marker in (tmp_path / "predictions.csv").read_text()


def test_read_check_file(tmp_path: Path) -> None:
    manifest = tmp_path / "m.csv"
    manifest.write_text("x")
    with pytest.raises(ValueError):
        read_check_file(manifest)
    (tmp_path / "m.csv.check.json").write_text(json.dumps({"source_manifest_sha256": "s" * 64}))
    assert read_check_file(manifest)["source_manifest_sha256"] == "s" * 64


# --- CLI wiring: the model loader is a fake --------------------------------------------------


def _cli_files(tmp_path: Path, with_check: bool) -> dict[str, Path]:
    manifest = tmp_path / "manifest.csv"
    # All columns load_manifest requires, so a failure can only come from the check file.
    manifest.write_text(
        "file_name,audio_path_resolved,transcript_raw,split,duration_sec,duration_bin,"
        "pair_sha256\n"
        'a.wav,/x/a.wav,hello,val,1.0,"(0.0, 3.0]",p1\n'
    )
    if with_check:
        (tmp_path / "manifest.csv.check.json").write_text(
            json.dumps({"source_manifest_sha256": MANIFEST_SHA})
        )
    baseline = tmp_path / "baseline_metrics.json"
    baseline.write_text("{}")
    checkpoint = tmp_path / "adapter"
    checkpoint.mkdir()
    (checkpoint / "adapter_model.safetensors").write_bytes(b"weights")
    return {"manifest": manifest, "baseline": baseline, "checkpoint": checkpoint}


def _argv(files: dict[str, Path], results: Path, *extra: str) -> list[str]:
    return [
        "fine_tuning",
        "--eval_only",
        "--model",
        "small.en",
        "--manifest_path",
        str(files["manifest"]),
        "--baseline_metrics",
        str(files["baseline"]),
        "--checkpoint_path",
        str(files["checkpoint"]),
        "--out_dir",
        str(files["manifest"].parent / "out"),
        "--results_dir",
        str(results),
        *extra,
    ]


def test_val_run_without_check_file_exits_2_and_never_loads_the_model(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    files = _cli_files(tmp_path, with_check=False)
    calls: list[str] = []
    monkeypatch.setattr(cli, "load_checkpoint", lambda **kw: calls.append("loaded"))
    monkeypatch.setattr(sys, "argv", _argv(files, tmp_path / "res"))
    assert cli.main() == 2
    assert calls == []
    assert not (tmp_path / "res").exists()
    # The message must name the check file, so removing read_check_file fails this test.
    assert "check file is missing" in capsys.readouterr().err


def test_val_run_with_results_dir_writes_the_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    files = _cli_files(tmp_path, with_check=True)
    preds = _fixed()
    monkeypatch.setattr(cli, "load_checkpoint", lambda **kw: (None, None, "cpu"))
    monkeypatch.setattr(cli, "load_manifest", lambda path, split: preds)
    monkeypatch.setattr(cli, "create_hf_dataset", lambda df: None)
    monkeypatch.setattr(cli, "prepare_dataset", lambda *a, **kw: None)
    monkeypatch.setattr(cli, "run_full_evaluation", lambda **kw: (preds, {"comparison": {}}))
    results = tmp_path / "res"
    monkeypatch.setattr(
        sys, "argv", _argv(files, results, "--expect_predictions", str(FIXED_INPUT))
    )
    assert cli.main() == 0
    metrics = json.loads((results / "metrics.json").read_text())
    assert metrics["adapter_sha256"] != ADAPTER_SHA and len(metrics["adapter_sha256"]) == 64
    assert metrics["manifest_sha256"] == MANIFEST_SHA
    assert metrics["beam_size"] == 1 and type(metrics["beam_size"]) is int
    assert metrics["temperature"] == 0.0 and type(metrics["temperature"]) is float
    assert metrics["base_model"] == "openai/whisper-small.en"
    assert metrics["reproduction"]["n_compared"] == 361
    assert metrics["reproduction"]["identical"] is True
    assert (results / "predictions.csv").is_file() and (results / "report.md").is_file()
    assert not (tmp_path / "out").exists()


def test_expect_predictions_is_refused_on_the_test_split(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    files = _cli_files(tmp_path, with_check=True)
    calls: list[str] = []
    monkeypatch.setattr(cli, "load_checkpoint", lambda **kw: calls.append("loaded"))
    monkeypatch.setattr(
        sys,
        "argv",
        _argv(
            files,
            tmp_path / "res",
            "--eval_split",
            "test",
            "--justification",
            "j",
            "--val_record",
            str(tmp_path / "val.json"),
            "--milestone",
            "S3-M0",
            "--expect_predictions",
            str(FIXED_INPUT),
        ),
    )
    assert cli.main() == 2
    assert calls == []


def test_existing_metrics_json_is_never_overwritten(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    files = _cli_files(tmp_path, with_check=True)
    results = tmp_path / "res"
    results.mkdir()
    (results / "metrics.json").write_text("{}")
    calls: list[str] = []
    monkeypatch.setattr(cli, "load_checkpoint", lambda **kw: calls.append("loaded"))
    monkeypatch.setattr(sys, "argv", _argv(files, results))
    assert cli.main() == 2
    assert calls == []
    assert "already holds a metrics.json" in capsys.readouterr().err
    assert (results / "metrics.json").read_text() == "{}"


@pytest.mark.parametrize(
    "content", ["file_name,other\na.wav,x\n", "file_name,hypothesis\na.wav,x\na.wav,y\n"]
)
def test_malformed_expect_predictions_exits_2_before_the_model_loads(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, content: str
) -> None:
    files = _cli_files(tmp_path, with_check=True)
    # The file has to be inside the repository to get past the relative-path check, so
    # it is created beside the tests and removed again.
    bad = REPO / "tests" / "_tmp_bad_expect.csv"
    bad.write_text(content)
    try:
        calls: list[str] = []
        monkeypatch.setattr(cli, "load_checkpoint", lambda **kw: calls.append("loaded"))
        monkeypatch.setattr(
            sys, "argv", _argv(files, tmp_path / "res", "--expect_predictions", str(bad))
        )
        assert cli.main() == 2
        assert calls == []
    finally:
        bad.unlink()
