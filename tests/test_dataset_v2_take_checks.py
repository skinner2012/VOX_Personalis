"""Tests for scripts/dataset_v2/take_checks.py (S3-M1 T4), one per Acceptance item.

Takes are synthetic (tests/dataset_v2_synth.py) and written to a temporary directory.
"""

import json
import subprocess
import sys
from pathlib import Path

import dataset_v2_synth as synth
import numpy as np
import numpy.typing as npt
import pytest
from dataset_v2 import take_checks as tc

REPO = Path(__file__).resolve().parents[1]


def _check(
    x: npt.NDArray[np.float32], elapsed_ms: float | None = None, word_count: int | None = None
) -> tc.TakeCheck:
    return tc.check_take(x, synth.SAMPLE_RATE, elapsed_ms=elapsed_ms, word_count=word_count)


def test_pass_take_passes() -> None:
    r = _check(synth.make_pass(), elapsed_ms=5000.0, word_count=5)
    assert r.check == "pass"
    assert r.reasons == []
    assert r.not_run == []


def test_clipped_take_fails_with_only_clipped() -> None:
    r = _check(synth.make_clipped(), elapsed_ms=5000.0, word_count=5)
    assert (r.check, r.reasons) == ("fail", [tc.CLIPPED])


def test_quiet_take_fails_with_only_too_quiet() -> None:
    r = _check(synth.make_quiet(), elapsed_ms=5000.0, word_count=5)
    assert (r.check, r.reasons) == ("fail", [tc.TOO_QUIET])


def test_short_take_fails_with_only_too_short() -> None:
    r = _check(synth.make_short(), elapsed_ms=500.0)
    assert (r.check, r.reasons) == ("fail", [tc.TOO_SHORT])


def test_long_take_fails_with_only_too_long() -> None:
    r = _check(synth.make_long(), elapsed_ms=31000.0)
    assert (r.check, r.reasons) == ("fail", [tc.TOO_LONG])


def test_audio_500ms_short_of_elapsed_fails_with_only_dropped_audio() -> None:
    r = _check(synth.make_pass(), elapsed_ms=5500.0)
    assert (r.check, r.reasons) == ("fail", [tc.DROPPED_AUDIO])
    assert r.gap_ms == pytest.approx(500.0)


def test_3s_take_with_20_words_warns_with_only_word_count_reason() -> None:
    r = _check(synth.sine(3.0), elapsed_ms=3000.0, word_count=20)
    assert (r.check, r.reasons) == ("warn", [tc.SHORT_FOR_WORDS])


def test_failure_plus_warning_fails_with_both_reasons() -> None:
    x = synth.sine(3.0)
    x[1000:1010] = 1.0
    r = _check(x, elapsed_ms=3000.0, word_count=20)
    assert r.check == "fail"
    assert r.reasons == [tc.CLIPPED, tc.SHORT_FOR_WORDS]


def test_without_elapsed_and_word_count_new_checks_are_not_run() -> None:
    r = _check(synth.make_pass())
    assert r.check == "pass"
    assert r.not_run == [tc.CHECK_DROPPED_AUDIO, tc.CHECK_WORD_COUNT]
    assert r.gap_ms is None


def test_cli_on_clipped_wav_exits_1_and_prints_json(tmp_path: Path) -> None:
    wavs = synth.write_all(tmp_path)
    proc = subprocess.run(
        [sys.executable, "-m", "scripts.dataset_v2", "check-take", str(wavs["clipped"])],
        cwd=REPO,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 1, proc.stderr
    out = json.loads(proc.stdout)
    assert out["check"] == "fail"
    assert out["reasons"] == [tc.CLIPPED]


def test_invalid_elapsed_or_sample_rate_raises_value_error() -> None:
    with pytest.raises(ValueError):
        _check(synth.make_pass(), elapsed_ms=float("nan"))
    with pytest.raises(ValueError):
        _check(synth.make_pass(), elapsed_ms=-1.0)
    with pytest.raises(ValueError):
        tc.check_take(synth.make_pass(), 0)


def test_cli_on_pass_wav_exits_0(tmp_path: Path) -> None:
    wavs = synth.write_all(tmp_path)
    proc = subprocess.run(
        [sys.executable, "-m", "scripts.dataset_v2", "check-take", str(wavs["pass"])],
        cwd=REPO,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert json.loads(proc.stdout)["check"] == "pass"


def test_cli_on_unreadable_wav_prints_one_line_and_exits_1(tmp_path: Path) -> None:
    bad = tmp_path / "bad.wav"
    bad.write_bytes(b"not a wav")
    proc = subprocess.run(
        [sys.executable, "-m", "scripts.dataset_v2", "check-take", str(bad)],
        cwd=REPO,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 1
    assert "Traceback" not in proc.stderr
    assert len(proc.stderr.strip().splitlines()) == 1
