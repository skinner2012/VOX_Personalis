"""Tests for the test path of ``--eval_only``: Stage 3 log, refusal and val lock (S3-M0 T7).

Model loading and decoding are replaced by fakes, and the log is a temporary file that
``cli.DEFAULT_AUDIT_LOG`` is pointed at. The fake "test" table is the committed S1-M7 val
predictions relabelled as test, so no test reads a clip of the real test split, and
``results/S3_test_audit_log.csv`` is never written.

Every refusal case changes exactly one thing in an otherwise valid setup, so that removing
the check it targets makes the test fail.
"""

import argparse
import csv
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest
from fine_tuning import cli, run_record
from fine_tuning.audit import STAGE3_AUDIT_COLUMNS, FrozenTestError

REPO = Path(__file__).resolve().parent.parent
FIXED_INPUT = REPO / "results/M7_feedback_finetune/predictions.csv"
COMMITTED_VAL = REPO / "results/S3-M0_honest-baseline/val_greedy/metrics.json"
PINNED_ADAPTER = "db99a5974c74a2696dbb9ef14b527fb3c50f0630a00c17f09419cca2796dcfc6"
MANIFEST_SHA = hashlib.sha256(b"manifest").hexdigest()
WEIGHTS = b"weights"
ADAPTER_SHA = hashlib.sha256(WEIGHTS).hexdigest()
BASE_MODEL = "openai/whisper-small.en"
HEADER = ",".join(STAGE3_AUDIT_COLUMNS) + "\n"
VAL_WER = 0.3405
VERSIONS = {"torch": "2.10.0", "peft": "0.18.1", "missing-package": None}
ORIGINAL_CHECK_GIT_STATE = cli._check_git_state


def _val_record(**overrides) -> dict:
    record = {
        "split": "val",
        "n_clips": 361,
        "wer": VAL_WER,
        "beam_size": 1,
        "temperature": 0.0,
        "base_model": BASE_MODEL,
        "adapter_sha256": ADAPTER_SHA,
        "manifest_sha256": MANIFEST_SHA,
        "device": "cpu",
        "versions": dict(VERSIONS),
        "reproduction": {"n_compared": 361, "n_different": 0, "identical": True},
    }
    record.update(overrides)
    return record


def _repro(**overrides) -> dict:
    reproduction = {"n_compared": 361, "n_different": 0, "identical": True}
    reproduction.update(overrides)
    return reproduction


class Env:
    """A fake repository: manifest with check file, adapter, val record, log, fake model."""

    def __init__(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        self.root = tmp_path
        self.monkeypatch = monkeypatch
        self.calls: list[str] = []
        self.eval_kwargs: list[dict] = []
        self.log = tmp_path / "log.csv"
        self.log.write_text(HEADER)
        self.results = tmp_path / "results" / "test_greedy"
        self.val_path = tmp_path / "val_metrics.json"
        self.val_path.write_text(json.dumps(_val_record()))
        self.manifest = tmp_path / "manifest.csv"
        self.manifest.write_text("x")
        self.check_path = tmp_path / "manifest.csv.check.json"
        self.set_check()
        self.baseline = tmp_path / "baseline_metrics.json"
        self.baseline.write_text("{}")
        self.checkpoint = tmp_path / "adapter"
        self.checkpoint.mkdir()
        (self.checkpoint / "adapter_model.safetensors").write_bytes(WEIGHTS)

        self.preds = pd.read_csv(FIXED_INPUT, keep_default_na=False)
        self.preds["split"] = "test"
        # The "repository" is tmp_path, so results_dir is repository-relative there. The log
        # constant is pointed at a temporary file: no bug here can reach the real log.
        monkeypatch.setattr(run_record, "REPO_ROOT", tmp_path)
        monkeypatch.setattr(cli, "DEFAULT_AUDIT_LOG", self.log)
        # Tests of the git checks put the real function back; every other test sees "clean".
        monkeypatch.setattr(cli, "_check_git_state", lambda: None)
        monkeypatch.setattr(cli, "installed_versions", lambda: dict(VERSIONS))
        monkeypatch.setattr(cli, "load_checkpoint", self._load_checkpoint)
        monkeypatch.setattr(cli, "load_manifest", self._load_manifest)
        monkeypatch.setattr(cli, "create_hf_dataset", lambda df: None)
        monkeypatch.setattr(cli, "prepare_dataset", lambda *a, **kw: None)
        monkeypatch.setattr(cli, "run_full_evaluation", self._evaluate)

    def _load_checkpoint(self, **kw):
        self.calls.append("load_checkpoint")
        return None, None, "cpu"

    def _load_manifest(self, path, split):
        self.calls.append("load_manifest")
        return self.preds

    def _evaluate(self, **kw):
        self.eval_kwargs.append(kw)
        if kw["verbose"]:
            print("VERBOSE WER LINE")
        return self.preds, {"comparison": {}}

    def set_check(self, **overrides) -> None:
        check = {
            "source_manifest_sha256": MANIFEST_SHA,
            "n_mismatches": 0,
            "frozen_test_matches": True,
            "clips_per_split": {"train": 1, "val": 361, "test": 361},
        }
        check.update(overrides)
        self.check_path.write_text(json.dumps(check))

    def argv(self, results: Path | None = None) -> list[str]:
        return [
            "fine_tuning",
            "--eval_only",
            "--model",
            "small.en",
            "--eval_split",
            "test",
            "--manifest_path",
            str(self.manifest),
            "--baseline_metrics",
            str(self.baseline),
            "--checkpoint_path",
            str(self.checkpoint),
            "--out_dir",
            str(self.root / "out"),
            "--results_dir",
            str(results or self.results),
            "--val_record",
            str(self.val_path),
            "--milestone",
            "S3-M0",
            "--justification",
            "a reason, with a comma",
        ]

    def run(self, *extra: str, results: Path | None = None) -> int:
        self.monkeypatch.setattr(sys, "argv", [*self.argv(results), *extra])
        return cli.main()

    def rows(self) -> list[dict[str, str]]:
        with self.log.open(newline="") as f:
            return list(csv.DictReader(f))

    def assert_refused_before_loading(self, capsys: pytest.CaptureFixture[str]) -> None:
        before = self.log.read_bytes()
        assert self.run() == 3
        assert self.calls == []
        assert not self.results.exists()
        assert self.log.read_bytes() == before
        assert "EVALUATION COMPLETE" not in capsys.readouterr().out

    def add_row(self, adapter: str = ADAPTER_SHA) -> None:
        row = dict.fromkeys(STAGE3_AUDIT_COLUMNS, "x")
        row.update(test_set=cli.TEST_SET, adapter_sha256=adapter, run_id="earlier")
        with self.log.open("a", newline="") as f:
            csv.writer(f, lineterminator="\n").writerow([row[c] for c in STAGE3_AUDIT_COLUMNS])


@pytest.fixture
def env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Env:
    return Env(tmp_path, monkeypatch)


# --- the log ------------------------------------------------------------------------------------


def test_default_audit_log_is_the_committed_stage3_log() -> None:
    # No --audit_log: the one log is a constant, and this pins where it is.
    assert cli.DEFAULT_AUDIT_LOG == REPO / "results" / "S3_test_audit_log.csv"


def test_audit_log_argument_is_gone(env: Env) -> None:
    with pytest.raises(SystemExit):
        env.run("--audit_log", str(env.log))


def test_log_that_already_has_the_key_exits_3(env: Env, capsys: pytest.CaptureFixture[str]) -> None:
    env.add_row()
    env.assert_refused_before_loading(capsys)


def test_missing_log_exits_3(env: Env) -> None:
    env.log.unlink()
    assert env.run() == 3
    assert env.calls == []
    assert not env.log.exists()


# --- the val lock -------------------------------------------------------------------------------


def test_missing_val_record_exits_3(env: Env, capsys: pytest.CaptureFixture[str]) -> None:
    env.val_path.unlink()
    env.assert_refused_before_loading(capsys)


@pytest.mark.parametrize(
    "overrides",
    [
        {"split": "test"},
        {"reproduction": None},
        {"reproduction": _repro(identical=False)},
        {"reproduction": _repro(identical=None)},
        # Truthy but not True: only `is True` refuses these.
        {"reproduction": _repro(identical=1)},
        {"reproduction": _repro(identical="true")},
        # identical says true over differing or fewer clips.
        {"reproduction": _repro(n_different=1)},
        {"reproduction": _repro(n_different=True)},
        {"reproduction": _repro(n_different=None)},
        {"reproduction": _repro(n_compared=360)},
        {"reproduction": _repro(n_compared=None)},
        {"n_clips": 360},
        {"adapter_sha256": "b" * 64},
        {"manifest_sha256": "f" * 64},
        {"base_model": "openai/whisper-base.en"},
        {"device": "mps"},
        {"device": None},
        {"beam_size": 5},
        {"beam_size": True},
        {"temperature": 0.2},
        {"versions": {**VERSIONS, "torch": "9.9.9"}},
        {"versions": {k: v for k, v in VERSIONS.items() if k != "torch"}},
        {"versions": None},
        {"wer": None},
    ],
    ids=lambda o: json.dumps(o, sort_keys=True)[:60],
)
def test_val_record_that_does_not_vouch_exits_3(
    env: Env, capsys: pytest.CaptureFixture[str], overrides: dict
) -> None:
    env.val_path.write_text(json.dumps(_val_record(**overrides)))
    env.assert_refused_before_loading(capsys)


def test_val_record_that_is_not_json_exits_3(env: Env, capsys: pytest.CaptureFixture[str]) -> None:
    env.val_path.write_text("not json")
    env.assert_refused_before_loading(capsys)


def test_record_without_reproduction_key_exits_3(
    env: Env, capsys: pytest.CaptureFixture[str]
) -> None:
    record = _val_record()
    del record["reproduction"]
    env.val_path.write_text(json.dumps(record))
    env.assert_refused_before_loading(capsys)


# --- the manifest check file --------------------------------------------------------------------


def test_manifest_without_check_file_exits_3_not_2(
    env: Env, capsys: pytest.CaptureFixture[str]
) -> None:
    env.check_path.unlink()
    env.assert_refused_before_loading(capsys)


@pytest.mark.parametrize(
    "overrides",
    [
        {"frozen_test_matches": None},
        {"frozen_test_matches": False},
        {"frozen_test_matches": 1},
        {"frozen_test_matches": "yes"},
        {"n_mismatches": 1},
        # False == 0 in Python: only the bool guard refuses it.
        {"n_mismatches": False},
        {"n_mismatches": None},
        {"clips_per_split": None},
        {"clips_per_split": {"train": 1}},
        {"clips_per_split": {"test": True}},
    ],
    ids=lambda o: json.dumps(o, sort_keys=True)[:60],
)
def test_check_file_that_does_not_show_the_frozen_test_exits_3(
    env: Env, capsys: pytest.CaptureFixture[str], overrides: dict
) -> None:
    env.set_check(**overrides)
    env.assert_refused_before_loading(capsys)


def test_check_file_without_frozen_key_exits_3(env: Env) -> None:
    # localize without --frozen_test writes null; a file with no key at all is no better.
    env.check_path.write_text(
        json.dumps({"source_manifest_sha256": MANIFEST_SHA, "n_mismatches": 0})
    )
    assert env.run() == 3
    assert env.calls == []


@pytest.mark.parametrize("bad_sha", [MANIFEST_SHA.upper(), MANIFEST_SHA[:-1], "g" * 64, 7, None])
def test_manifest_sha_must_be_64_lowercase_hex(env: Env, bad_sha: object) -> None:
    # The val record carries the same value, so the val lock cannot be what refuses.
    env.set_check(source_manifest_sha256=bad_sha)
    env.val_path.write_text(json.dumps(_val_record(manifest_sha256=bad_sha)))
    assert env.run() == 3
    assert env.calls == []


def test_manifest_with_another_number_of_test_clips_exits_3(env: Env) -> None:
    env.set_check(clips_per_split={"test": 360})
    assert env.run() == 3
    # The manifest table is read (no audio), but the model never loads.
    assert "load_checkpoint" not in env.calls
    assert env.eval_kwargs == []
    assert not env.results.exists()
    assert env.rows() == []


def test_log_refusal_comes_before_the_other_checks(env: Env) -> None:
    # Key present AND no check file AND no val record: still 3, from the first check.
    env.add_row()
    env.check_path.unlink()
    env.val_path.unlink()
    assert env.run() == 3
    assert env.calls == []


# --- the checkout -------------------------------------------------------------------------------


def _fake_git(toplevel: str, status: str):
    def fake(*git_args: str, cwd=None) -> str:
        return toplevel if git_args[0] == "rev-parse" else status

    return fake


@pytest.mark.parametrize(
    ("sha", "toplevel", "status"),
    [
        ("unknown", "ROOT", ""),
        ("a" * 40, "/somewhere/else", ""),
        ("a" * 40, "ROOT", " M scripts/fine_tuning/cli.py"),
    ],
    ids=["unknown-sha", "other-toplevel", "tracked-changes"],
)
def test_unproven_checkout_exits_3_before_the_model_loads(
    env: Env, sha: str, toplevel: str, status: str
) -> None:
    env.monkeypatch.setattr(cli, "_check_git_state", ORIGINAL_CHECK_GIT_STATE)
    env.monkeypatch.setattr(cli, "get_git_commit_sha", lambda: sha)
    env.monkeypatch.setattr(
        cli, "_git_output", _fake_git(str(env.root) if toplevel == "ROOT" else toplevel, status)
    )
    assert env.run() == 3
    assert env.calls == []
    assert env.rows() == []


def test_clean_checkout_passes_the_git_check(env: Env) -> None:
    env.monkeypatch.setattr(cli, "_check_git_state", ORIGINAL_CHECK_GIT_STATE)
    env.monkeypatch.setattr(cli, "get_git_commit_sha", lambda: "a" * 40)
    env.monkeypatch.setattr(cli, "_git_output", _fake_git(str(env.root), ""))
    assert env.run() == 0


def _git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
        check=True,
        capture_output=True,
    )


@pytest.fixture
def real_repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    (repo / "tracked.txt").write_text("one")
    _git(repo, "add", "tracked.txt")
    _git(repo, "commit", "-q", "-m", "init")
    monkeypatch.setattr(run_record, "REPO_ROOT", repo)
    monkeypatch.setattr(cli, "get_git_commit_sha", lambda: "a" * 40)
    monkeypatch.chdir(repo)
    return repo


def test_real_git_clean_tree_and_untracked_files_are_allowed(real_repo: Path) -> None:
    cli._check_git_state()
    (real_repo / "untracked-results.csv").write_text("a training run wrote this")
    cli._check_git_state()


def test_real_git_tracked_change_is_refused(real_repo: Path) -> None:
    (real_repo / "tracked.txt").write_text("two")
    with pytest.raises(FrozenTestError, match="uncommitted"):
        cli._check_git_state()


def test_real_git_other_working_directory_is_refused(
    real_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    other = tmp_path / "other"
    other.mkdir()
    _git(other, "init", "-q")
    monkeypatch.chdir(other)
    with pytest.raises(FrozenTestError, match="not inside this repository"):
        cli._check_git_state()


def test_real_git_directory_outside_any_repository_is_refused(
    real_repo: Path, tmp_path_factory, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path_factory.mktemp("not_a_repo"))
    with pytest.raises(FrozenTestError):
        cli._check_git_state()


def test_unknown_commit_sha_is_refused(real_repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "get_git_commit_sha", lambda: "unknown")
    with pytest.raises(FrozenTestError, match="unknown"):
        cli._check_git_state()


# --- usage errors stay exit 2 -------------------------------------------------------------------


@pytest.mark.parametrize("flag", ["--results_dir", "--val_record", "--milestone"])
def test_test_run_needs_its_arguments(env: Env, flag: str) -> None:
    argv = env.argv()
    i = argv.index(flag)
    del argv[i : i + 2]
    env.monkeypatch.setattr(sys, "argv", argv)
    assert cli.main() == 2
    assert env.calls == []


def test_expect_predictions_is_still_refused_on_test(env: Env) -> None:
    assert env.run("--expect_predictions", str(FIXED_INPUT)) == 2
    assert env.calls == []


def test_results_dir_outside_the_repository_exits_2(env: Env, tmp_path_factory) -> None:
    outside = tmp_path_factory.mktemp("elsewhere") / "res"
    assert env.run(results=outside) == 2
    assert env.calls == []
    assert env.rows() == []


def test_existing_record_in_results_dir_exits_2_on_test(env: Env) -> None:
    env.results.mkdir(parents=True)
    (env.results / "metrics.json").write_text("{}")
    assert env.run() == 2
    assert env.calls == []
    assert (env.results / "metrics.json").read_text() == "{}"
    assert env.rows() == []


def test_val_run_refuses_test_only_arguments(env: Env) -> None:
    assert env.run("--eval_split", "val") == 2
    assert env.calls == []


def test_eval_only_with_experiment_id_exits_2(env: Env, capsys: pytest.CaptureFixture[str]) -> None:
    assert env.run("--experiment_id", "inference_1") == 2
    assert env.calls == []
    # The message matters: the experiment pipeline would also stop with 2, for other reasons.
    assert "cannot be combined" in capsys.readouterr().err


def test_test_split_without_eval_only_exits_2(env: Env, capsys: pytest.CaptureFixture[str]) -> None:
    argv = env.argv()
    argv.remove("--eval_only")
    env.monkeypatch.setattr(sys, "argv", argv)
    assert cli.main() == 2
    assert env.calls == []
    assert "--eval_split test needs --eval_only" in capsys.readouterr().err


# --- the results directory ----------------------------------------------------------------------


@pytest.mark.skipif(os.geteuid() == 0, reason="root ignores file modes")
def test_unwritable_results_ancestor_exits_3_before_loading(env: Env) -> None:
    locked = env.root / "locked"
    locked.mkdir()
    locked.chmod(0o555)
    try:
        # The nearest existing ancestor of the results directory is `locked`.
        assert env.run(results=locked / "deeper" / "res") == 3
    finally:
        locked.chmod(0o755)
    assert env.calls == []
    assert env.rows() == []


# --- the full run -------------------------------------------------------------------------------


def test_full_run_appends_one_row_and_writes_the_record(
    env: Env, capsys: pytest.CaptureFixture[str]
) -> None:
    assert env.run() == 0
    rows = env.rows()
    assert len(rows) == 1
    row = rows[0]
    metrics = json.loads((env.results / "metrics.json").read_text())

    assert list(row) == STAGE3_AUDIT_COLUMNS
    assert float(row["val_wer"]) == VAL_WER
    assert float(row["test_wer"]) == metrics["wer"]
    assert row["test_set"] == "dataset_v1_test"
    assert row["adapter_sha256"] == ADAPTER_SHA
    assert row["manifest_sha256"] == MANIFEST_SHA
    assert row["model"] == "small.en"
    assert row["base_model"] == BASE_MODEL
    assert row["runtime"] == "hf-peft" and row["textnorm"] == "textnorm_v2"
    assert row["beam_size"] == "1" and float(row["temperature"]) == 0.0
    assert int(row["n_clips"]) == metrics["n_clips"] == 361
    assert row["milestone"] == "S3-M0"
    assert row["justification"] == "a reason, with a comma"
    assert row["git_commit_sha"] == metrics["git_commit_sha"]
    # Repository-relative: no machine path may reach a committed log.
    assert row["results_dir"] == "results/test_greedy"
    assert str(env.root) not in env.log.read_text()
    assert len(row["config_hash"]) == 64
    assert row["test_run_timestamp"].endswith("+00:00")

    for name in ("predictions.csv", "metrics.json", "report.md"):
        assert (env.results / name).is_file()
    assert metrics["split"] == "test" and "reproduction" not in metrics
    assert "TEST EVALUATION COMPLETE" in capsys.readouterr().out
    # The Stage 1 log under --out_dir is gone, and the eval_<timestamp> directory too.
    assert not (env.root / "out").exists()


def test_test_split_decodes_silently_even_with_verbose(
    env: Env, capsys: pytest.CaptureFixture[str]
) -> None:
    assert env.run("-v") == 0
    (kwargs,) = env.eval_kwargs
    assert kwargs["verbose"] is False
    assert "VERBOSE WER LINE" not in capsys.readouterr().out


def test_val_split_still_passes_verbose_through(env: Env) -> None:
    # The silence is a property of the test branch, not of eval-only in general.
    argv = env.argv()
    for flag in ("--val_record", "--milestone"):
        i = argv.index(flag)
        del argv[i : i + 2]
    argv[argv.index("test")] = "val"
    env.preds["split"] = "val"
    env.set_check()
    env.monkeypatch.setattr(sys, "argv", [*argv, "-v"])
    assert cli.main() == 0
    assert env.eval_kwargs[0]["verbose"] is True


def test_a_second_run_of_the_same_adapter_is_refused(env: Env) -> None:
    assert env.run() == 0
    before = env.log.read_bytes()
    env.calls.clear()
    assert env.run(results=env.root / "results" / "again") == 3
    assert env.calls == []
    assert env.log.read_bytes() == before


def test_existing_header_and_lines_stay_as_they_were(env: Env) -> None:
    env.add_row(adapter="c" * 64)
    before = env.log.read_bytes()
    assert env.run() == 0
    assert env.log.read_bytes().startswith(before)
    assert len(env.rows()) == 2


@pytest.mark.skipif(os.geteuid() == 0, reason="root ignores file modes")
def test_unwritable_log_gives_nonzero_exit_and_no_files(
    env: Env, capsys: pytest.CaptureFixture[str]
) -> None:
    env.log.chmod(0o444)
    try:
        code = env.run()
    finally:
        env.log.chmod(0o644)
    assert code != 0
    assert not env.results.exists()
    assert not (env.root / "out").exists()
    assert "EVALUATION COMPLETE" not in capsys.readouterr().out
    assert env.log.read_text() == HEADER


def test_failing_append_writes_and_prints_nothing(
    env: Env, capsys: pytest.CaptureFixture[str]
) -> None:
    def boom(*a, **kw):
        raise OSError("disk full")

    env.monkeypatch.setattr(cli, "append_stage3_audit_row", boom)
    assert env.run("-v") != 0
    assert not env.results.exists()
    out = capsys.readouterr().out
    assert "COMPLETE" not in out and "WER" not in out
    assert env.log.read_text() == HEADER


def test_rendering_failure_comes_before_the_append(env: Env) -> None:
    def boom(*a, **kw):
        raise ValueError("cannot render")

    env.monkeypatch.setattr(cli, "_render_record_files", boom)
    assert env.run() != 0
    assert env.log.read_text() == HEADER
    assert not env.results.exists()


def test_write_failure_after_the_append_saves_predictions_and_exits_nonzero(
    env: Env, capsys: pytest.CaptureFixture[str]
) -> None:
    def boom(*a, **kw):
        raise OSError("disk full")

    env.monkeypatch.setattr(cli, "_write_record_files", boom)
    assert env.run() == 1
    assert len(env.rows()) == 1  # the run counts: the row stays
    (fallback,) = (env.root / "out").glob("eval_*_test_predictions.csv")
    assert str(fallback) in capsys.readouterr().err
    saved = pd.read_csv(fallback, keep_default_na=False)
    assert len(saved) == 361
    assert not env.results.exists()


def test_rendered_files_equal_what_write_run_record_writes(tmp_path: Path) -> None:
    preds = pd.read_csv(FIXED_INPUT, keep_default_na=False)
    record = run_record.build_run_record(
        preds,
        split="val",
        beam_size=1,
        temperature=0.0,
        base_model=BASE_MODEL,
        adapter_sha256=ADAPTER_SHA,
        manifest_sha256=MANIFEST_SHA,
        device="cpu",
        versions=dict(VERSIONS),
        git_commit_sha="g" * 40,
        timestamp="2026-12-03T00:00:00Z",
    )
    run_record.write_run_record(tmp_path / "written", preds, record)
    rendered = cli._render_record_files(preds, record)
    assert set(rendered) == {"predictions.csv", "metrics.json", "report.md"}
    for name, content in rendered.items():
        assert content == (tmp_path / "written" / name).read_bytes()


# --- the val lock against the committed record --------------------------------------------------


def _args(**kw) -> argparse.Namespace:
    base = {
        "val_record": str(COMMITTED_VAL),
        "beam_size": 1,
        "temperature": 0.0,
        "device": "cpu",
    }
    base.update(kw)
    return argparse.Namespace(**base)


@pytest.fixture
def committed(monkeypatch: pytest.MonkeyPatch) -> dict:
    record = json.loads(COMMITTED_VAL.read_text())
    # The packages installed here are not necessarily those of the Mac mini run, so the
    # live versions are replaced by the committed ones; every other field is compared as is.
    monkeypatch.setattr(cli, "installed_versions", lambda: record["versions"])
    return record


def _lock(committed: dict, adapter: str | None = None, **kw) -> float:
    return cli._check_val_lock(
        _args(**kw),
        adapter or committed["adapter_sha256"],
        committed["manifest_sha256"],
        committed["base_model"],
    )


def test_lock_accepts_the_committed_val_greedy_record(committed: dict) -> None:
    assert committed["adapter_sha256"] == PINNED_ADAPTER
    assert _lock(committed, PINNED_ADAPTER) == committed["wer"]


@pytest.mark.parametrize(
    ("adapter", "kw"),
    [
        ("e" * 64, {}),
        (PINNED_ADAPTER, {"beam_size": 5}),
        (PINNED_ADAPTER, {"temperature": 0.5}),
        (PINNED_ADAPTER, {"device": "mps"}),
    ],
)
def test_lock_refuses_the_committed_record_for_other_adapter_or_run(
    committed: dict, adapter: str, kw: dict
) -> None:
    with pytest.raises(FrozenTestError):
        _lock(committed, adapter, **kw)


def test_full_run_with_the_committed_val_record(env: Env, committed: dict) -> None:
    # The adapter hash of the fake checkpoint cannot equal the real one, so the lookup is
    # replaced; everything else is the real lock reading the real committed record.
    env.monkeypatch.setattr(cli, "adapter_sha256", lambda path: PINNED_ADAPTER)
    env.monkeypatch.setattr(cli, "installed_versions", lambda: committed["versions"])
    env.set_check(source_manifest_sha256=committed["manifest_sha256"])
    env.val_path = COMMITTED_VAL
    assert env.run() == 0
    (row,) = env.rows()
    assert row["adapter_sha256"] == PINNED_ADAPTER
    assert float(row["val_wer"]) == committed["wer"]
