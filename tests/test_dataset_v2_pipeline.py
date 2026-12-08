"""End-to-end test of the Dataset v2 tools: T3 sheets -> T5 recorder -> T6 build and check.

Why: each tool's own tests use hand-written fixtures of the files the others write. This test
feeds T6 the files that T3 and T5 really write, so a drift in a file format (a column, a
decision value, a WAV name, the sheet hash) fails here even when every unit test passes.

Five sheets are drawn with ``plan-sessions``, each is recorded through the recorder's HTTP API
(FastAPI TestClient, synthetic takes), then ``build`` and ``check --frozen`` run on the result.
All prompt text is invented. Skipped without fastapi (the pinned S3-M0 venv has none).
"""

import csv
import hashlib
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import dataset_v2_synth as synth
import numpy as np
import numpy.typing as npt
import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from dataset_v2 import cli  # noqa: E402
from dataset_v2.recorder.app import create_app  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

RATE = synth.SAMPLE_RATE
TRACK = {
    "echoCancellation": False,
    "noiseSuppression": False,
    "autoGainControl": False,
    "channelCount": 1,
    "sampleRate": RATE,
    "label": "MacBook Pro Microphone (Built-in)",
}
# Invented prompts: 10 of w1_3 and 10 of w4_7, enough for five sheets of 2 + 2.
PROMPTS = [(f"p{i:05d}", f"Copper heron {i}.", "w1_3") for i in range(1, 11)] + [
    (f"p{i:05d}", "The quiet lantern hums, softly!", "w4_7") for i in range(11, 21)
]
TEXT_MARKERS = ("Copper heron", "quiet lantern")


class Clock:
    """A server clock starting on day ``day`` of 2026-12; each call moves one second on."""

    def __init__(self, day: int) -> None:
        self.now = datetime(2026, 12, day, 9, 0, 0, tzinfo=UTC)

    def __call__(self) -> datetime:
        self.now += timedelta(seconds=1)
        return self.now


def _unique(x: npt.NDArray[np.float32], rng: np.random.Generator) -> npt.NDArray[np.float32]:
    # The generator returns the same waveform every time; real takes never repeat, and T6
    # refuses two rows with the same audio sha256, so each take gets its own faint noise.
    return (x + rng.normal(0.0, 1e-3, len(x))).astype(np.float32)


def _record(sheet: Path, audio: Path, results: Path, day: int, rng: np.random.Generator) -> None:
    """Record one sheet: rerecord then keep the 1st prompt, skip the 2nd, keep the rest."""
    with open(sheet, newline="", encoding="utf-8") as f:
        ids = [r["prompt_id"] for r in csv.DictReader(f)]
    c = TestClient(create_app(sheet, audio, results, clock=Clock(day)))
    r = c.post("/session/start", json={"track_settings": TRACK, "sample_rate": RATE})
    assert r.status_code == 200, r.text

    def take(pid: str, x: npt.NDArray[np.float32]) -> int:
        r = c.post(
            "/take",
            params={"prompt_id": pid, "sample_rate": RATE, "elapsed_ms": len(x) / RATE * 1000},
            content=x.astype("<f4").tobytes(),
            headers={"Content-Type": "application/octet-stream"},
        )
        assert r.status_code == 200, r.text
        return int(r.json()["take"])

    def decide(pid: str, n: int, decision: str) -> None:
        r = c.post("/decision", json={"prompt_id": pid, "take": n, "decision": decision})
        assert r.status_code == 200, r.text

    decide(ids[0], take(ids[0], _unique(synth.make_pass(), rng)), "rerecord")
    decide(ids[0], take(ids[0], _unique(synth.make_pass(), rng)), "keep")
    decide(ids[1], take(ids[1], synth.make_clipped()), "skip")
    for pid in ids[2:]:
        decide(pid, take(pid, _unique(synth.make_pass(), rng)), "keep")
    assert c.post("/session/end", json={}).status_code == 200


def _snapshot(paths: list[Path]) -> dict[str, bytes]:
    return {str(p): p.read_bytes() for p in paths if p.is_file()}


def test_sheets_recorded_by_the_recorder_build_and_check(tmp_path: Path) -> None:
    prompt_list = tmp_path / "prompts.csv"
    with open(prompt_list, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["prompt_id", "text", "length_layer"])
        w.writerows(PROMPTS)
    sheets, audio = tmp_path / "sheets", tmp_path / "audio"
    results, manifest = tmp_path / "results", tmp_path / "manifest.csv"
    results.mkdir()

    # T3: five sheets of 2 + 2 prompts.
    plan = ["plan-sessions", "--prompt_list", str(prompt_list), "--sheets_dir", str(sheets)]
    plan += ["--audio_root", str(audio), "--n", "5", "--quota", "2,2,0,0,0"]
    assert cli.main(plan) == 0

    # T5: each sheet recorded on its own day, so session ids differ.
    rng = np.random.default_rng(0)
    for day in range(1, 6):
        _record(sheets / f"sheet_{day:03d}.csv", audio, results, day, rng)

    # T6: build, then check against the frozen list.
    build = ["build", "--audio_root", str(audio), "--sheets_dir", str(sheets)]
    build += ["--out_manifest", str(manifest), "--results_dir", str(results)]
    assert cli.main(build) == 0
    report_path = results / "check_report.json"
    check = ["check", "--manifest", str(manifest), "--audio_root", str(audio)]
    check += ["--frozen", str(results / "test_set_v2_frozen.csv"), "--report_out", str(report_path)]
    assert cli.main(check) == 0
    report: dict[str, Any] = json.loads(report_path.read_text())
    assert report["frozen_test_matches"] is True

    with open(manifest, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    with open(results / "sessions.csv", newline="", encoding="utf-8") as f:
        sessions = list(csv.DictReader(f))
    summary = json.loads((results / "dataset_v2_summary.json").read_text())

    # Rows: three kept per session; the summary agrees with the recorder's own counts.
    assert len(rows) == 15
    assert summary["total_rows"] == sum(int(s["kept"]) for s in sessions) == 15
    assert report["manifest_sha256"] == summary["manifest_sha256"]

    # The split, worked out here independently of T6's code: ascending sha256, 3/1/1.
    ids = sorted(s["session_id"] for s in sessions)
    ordered = sorted(ids, key=lambda s: hashlib.sha256(s.encode("utf-8")).hexdigest())
    expected = dict(zip(ordered, ["train"] * 3 + ["val", "test"], strict=True))
    assert json.loads((results / "split_assignment.json").read_text()) == expected
    assert {r["session_id"]: r["split"] for r in rows} == expected

    # Transcripts are the sheet's text, and each row's WAV is the recorder's file.
    sheet_text = {pid: text for pid, text, _ in PROMPTS}
    for r in rows:
        assert r["transcript_raw"] == sheet_text[r["prompt_id"]]
        assert (audio / r["audio_relpath"]).is_file()

    # No results file holds text or a text hash.
    for path in results.iterdir():
        body = path.read_text(encoding="utf-8")
        for marker in (*TEXT_MARKERS, "transcript_raw", "transcript_sha256", "pair_sha256"):
            assert marker not in body, (path.name, marker)
        for r in rows:
            assert r["transcript_sha256"] not in body and r["pair_sha256"] not in body

    # A rebuild on the same inputs changes nothing.
    outputs = [manifest, *sorted(results.iterdir())]
    before = _snapshot(outputs)
    assert cli.main(build) == 0
    assert _snapshot(outputs) == before

    # T3 again: a kept prompt is never drawn again; the skipped ones return to the pool.
    kept = {r["prompt_id"] for r in rows}
    skipped = set(sheet_text) - kept
    assert len(skipped) == 5
    # All five sessions ended, so the free pool is exactly the skipped prompts; a quota equal
    # to their count per layer must draw all of them and nothing else.
    layers = {pid: layer for pid, _, layer in PROMPTS}
    n1 = sum(1 for p in skipped if layers[p] == "w1_3")
    more = ["plan-sessions", "--prompt_list", str(prompt_list), "--sheets_dir", str(sheets)]
    more += ["--audio_root", str(audio), "--n", "1", "--quota", f"{n1},{5 - n1},0,0,0"]
    assert cli.main(more) == 0
    with open(sheets / "sheet_006.csv", newline="", encoding="utf-8") as f:
        drawn = {r["prompt_id"] for r in csv.DictReader(f)}
    assert drawn == skipped
