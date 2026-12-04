"""Tests for scripts/dataset_versioning/localize.py (S3-M0 T3).

Each test builds its own tiny manifest and WAV files in a temp dir; no real audio is read and
no model is loaded.
"""

import hashlib
import json
import wave
from pathlib import Path
from typing import Any

import pandas as pd
from dataset_versioning.hashing import compute_pair_sha256, compute_transcript_sha256
from dataset_versioning.localize import main

SPLITS = ["train", "val", "test"]


def _write_wav(path: Path, seed: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        # Different bytes per clip so every audio hash is distinct.
        w.writeframes(bytes([seed % 256, 1]) * 100)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _make(tmp_path: Path, relpath: bool = False) -> dict[str, Any]:
    audio_dir = tmp_path / "audio"
    rows = []
    for i, split in enumerate(SPLITS):
        name = f"clip{i}.wav"
        rel = f"sess{i}/{name}"
        wav = audio_dir / (rel if relpath else name)
        _write_wav(wav, i)
        a = _sha(wav)
        t = compute_transcript_sha256(f"text {i}")
        row = {
            "file_name": name,
            "audio_path_resolved": f"/old/place/{name}",
            "split": split,
            "audio_sha256": a,
            "pair_sha256": compute_pair_sha256(a, t),
        }
        if relpath:
            row["audio_relpath"] = rel
            row["extra_note"] = f"keep{i}"
        rows.append(row)
    manifest = tmp_path / "manifest.csv"
    pd.DataFrame(rows).to_csv(manifest, index=False)
    frozen = tmp_path / "frozen.csv"
    pd.DataFrame({"pair_sha256": [rows[2]["pair_sha256"]]}).to_csv(frozen, index=False)
    return {
        "audio_dir": audio_dir,
        "manifest": manifest,
        "frozen": frozen,
        "out": tmp_path / "local" / "manifest_local.csv",
        "sha": _sha(manifest),
    }


def _run(m: dict[str, Any], sha: str | None = None, frozen: bool = False) -> int:
    argv = [
        "--manifest",
        str(m["manifest"]),
        "--audio_dir",
        str(m["audio_dir"]),
        "--out",
        str(m["out"]),
        "--expect_manifest_sha256",
        sha or m["sha"],
    ]
    if frozen:
        argv += ["--frozen_test", str(m["frozen"])]
    return main(argv)


def _assert_copy_faithful(m: dict[str, Any]) -> None:
    """Local copy equals the source in rows, column order and all values but the path column."""
    src = pd.read_csv(m["manifest"], dtype=str, keep_default_na=False)
    local = pd.read_csv(m["out"], dtype=str, keep_default_na=False)
    assert list(local.columns) == list(src.columns)
    keep = [c for c in src.columns if c != "audio_path_resolved"]
    pd.testing.assert_frame_equal(local[keep], src[keep])


def _assert_nothing_written(m: dict[str, Any]) -> None:
    assert not m["out"].exists()
    assert not Path(str(m["out"]) + ".check.json").exists()


def test_all_hashes_right(tmp_path: Path) -> None:
    m = _make(tmp_path)
    assert _run(m, frozen=True) == 0
    _assert_copy_faithful(m)
    local = pd.read_csv(m["out"], dtype=str, keep_default_na=False)
    assert list(local["audio_path_resolved"]) == [
        str(m["audio_dir"] / f"clip{i}.wav") for i in range(3)
    ]
    check = json.loads(Path(str(m["out"]) + ".check.json").read_text())
    assert check["n_verified"] == 3
    assert check["n_mismatches"] == 0
    assert check["clips_per_split"] == {"train": 1, "val": 1, "test": 1}
    assert check["frozen_test_matches"] is True
    assert check["frozen_test_sha256"] == _sha(m["frozen"])
    assert str(tmp_path) not in json.dumps(check)


def test_no_frozen_gives_nulls(tmp_path: Path) -> None:
    m = _make(tmp_path)
    assert _run(m) == 0
    _assert_copy_faithful(m)
    check = json.loads(Path(str(m["out"]) + ".check.json").read_text())
    assert check["frozen_test_sha256"] is None
    assert check["frozen_test_matches"] is None


def test_changed_byte_writes_nothing(tmp_path: Path) -> None:
    m = _make(tmp_path)
    wav = m["audio_dir"] / "clip1.wav"
    data = bytearray(wav.read_bytes())
    data[-1] ^= 0xFF
    wav.write_bytes(bytes(data))
    assert _run(m) == 1
    _assert_nothing_written(m)


def test_wrong_expected_manifest_sha(tmp_path: Path) -> None:
    m = _make(tmp_path)
    assert _run(m, sha="0" * 64) == 1
    _assert_nothing_written(m)


def test_frozen_test_mismatch(tmp_path: Path) -> None:
    m = _make(tmp_path)
    pd.DataFrame({"pair_sha256": ["f" * 64]}).to_csv(m["frozen"], index=False)
    assert _run(m, frozen=True) == 1
    _assert_nothing_written(m)


def test_missing_file_is_mismatch(tmp_path: Path) -> None:
    m = _make(tmp_path)
    (m["audio_dir"] / "clip0.wav").unlink()
    assert _run(m) == 1
    _assert_nothing_written(m)


def test_audio_relpath_and_unknown_column(tmp_path: Path) -> None:
    m = _make(tmp_path, relpath=True)
    assert _run(m) == 0
    _assert_copy_faithful(m)
    local = pd.read_csv(m["out"], dtype=str, keep_default_na=False)
    assert list(local["audio_path_resolved"]) == [
        str(m["audio_dir"] / f"sess{i}" / f"clip{i}.wav") for i in range(3)
    ]
    assert list(local["extra_note"]) == ["keep0", "keep1", "keep2"]
