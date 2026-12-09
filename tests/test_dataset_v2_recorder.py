"""Tests for the recorder, scripts/dataset_v2/recorder/ (S3-M1 T5), one per Acceptance item.

Uses FastAPI's TestClient, a fixture sheet and a temporary audio root; takes are synthetic
(tests/dataset_v2_synth.py). A sheet is built per test, so each test owns its session. The
browser side (page JavaScript, AudioWorklet) cannot be run here; see the report of T5.
"""

import csv
import json
import os
import re
import subprocess
import sys
import wave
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
from dataset_v2.recorder import session_store as ss  # noqa: E402
from dataset_v2.recorder.app import create_app  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
RATE = synth.SAMPLE_RATE

# Five-word prompts: the 5 s pass take is inside the 2.5-13 s window of the word-count check.
TEXTS = {
    "p00001": "the first prompt has five",
    "p00002": "the second prompt has five",
    "p00003": "the third prompt has five",
}
# 20 words: a 3 s take is short for it, which is a warning.
LONG_TEXT = " ".join(["word"] * 20)

TRACK = {
    "echoCancellation": False,
    "noiseSuppression": False,
    "autoGainControl": False,
    "channelCount": 1,
    "sampleRate": RATE,
    "label": "MacBook Pro Microphone (Built-in)",
}
OCTET = {"Content-Type": "application/octet-stream"}


class Clock:
    """A deterministic server clock; each call moves one second on."""

    def __init__(self, start: datetime | None = None) -> None:
        self.now = start or datetime(2026, 12, 7, 9, 30, 0, tzinfo=UTC)

    def __call__(self) -> datetime:
        self.now += timedelta(seconds=1)
        return self.now


def make_sheet(
    directory: Path, texts: dict[str, str] | None = None, name: str = "sheet.csv"
) -> Path:
    path = directory / name
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["order", "prompt_id", "text", "length_layer"])
        for i, (pid, text) in enumerate((texts or TEXTS).items(), start=1):
            w.writerow([i, pid, text, "w4_7"])
    return path


class Env:
    """A sheet, an audio root and a results directory in tmp_path, and apps built over them."""

    def __init__(self, tmp_path: Path, texts: dict[str, str] | None = None) -> None:
        self.sheet = make_sheet(tmp_path, texts)
        self.audio = tmp_path / "audio"
        self.results = tmp_path / "results"
        self.clock = Clock()

    def client(self, **kwargs: Any) -> TestClient:
        app = create_app(self.sheet, self.audio, self.results, clock=self.clock, **kwargs)
        return TestClient(app)

    def session_dir(self) -> Path:
        dirs = [d for d in self.audio.iterdir() if d.is_dir()]
        assert len(dirs) == 1
        return dirs[0]

    def session_json(self) -> dict[str, Any]:
        return json.loads((self.session_dir() / "session.json").read_text())

    def takes(self) -> list[dict[str, str]]:
        with open(self.session_dir() / "takes.csv", newline="") as f:
            return list(csv.DictReader(f))

    def wavs(self) -> list[Path]:
        return sorted(self.session_dir().glob("*.wav"))

    def sessions_rows(self) -> list[dict[str, str]]:
        with open(self.results / "sessions.csv", newline="") as f:
            return list(csv.DictReader(f))


@pytest.fixture
def env(tmp_path: Path) -> Env:
    return Env(tmp_path)


def start(client: TestClient, rate: int = RATE, track: dict[str, Any] | None = None) -> Any:
    # The page reports the track's own rate, so the default track follows ``rate``.
    settings = track if track is not None else {**TRACK, "sampleRate": rate}
    return client.post("/session/start", json={"track_settings": settings, "sample_rate": rate})


def end(client: TestClient) -> Any:
    return client.post("/session/end", json={})


def upload(
    client: TestClient,
    prompt_id: str,
    samples: npt.NDArray[np.float32] | None = None,
    elapsed_ms: float | None = None,
    rate: int = RATE,
) -> Any:
    x = synth.make_pass() if samples is None else samples
    if elapsed_ms is None:
        elapsed_ms = len(x) / rate * 1000.0
    return client.post(
        "/take",
        params={"prompt_id": prompt_id, "sample_rate": rate, "elapsed_ms": elapsed_ms},
        content=x.astype("<f4").tobytes(),
        headers=OCTET,
    )


def decide(client: TestClient, prompt_id: str, take: int, decision: str) -> Any:
    return client.post(
        "/decision", json={"prompt_id": prompt_id, "take": take, "decision": decision}
    )


# ---- Acceptance: the page --------------------------------------------------------------


def test_page_script_sets_the_three_constraints_to_false(env: Env) -> None:
    c = env.client()
    page = c.get("/")
    assert page.status_code == 200
    assert "text/html" in page.headers["content-type"]
    src = re.search(r'<script src="([^"]+)"', page.text)
    assert src is not None
    script = c.get(src.group(1))
    assert script.status_code == 200
    for flag in ("echoCancellation", "noiseSuppression", "autoGainControl"):
        assert re.search(rf"{flag}:\s*false", script.text), flag
    assert re.search(r"channelCount:\s*1\b", script.text)
    # Raw PCM from an AudioWorklet, not MediaRecorder.
    assert "MediaRecorder" not in script.text
    worklet = c.get("/static/recorder-worklet.js")
    assert worklet.status_code == 200
    assert "registerProcessor" in worklet.text


# ---- Acceptance: takes and decisions ------------------------------------------------------


def test_pass_take_then_keep_writes_wav_and_keep_row(env: Env) -> None:
    c = env.client()
    rate = 44100  # not the synth default: the WAV must carry the posted rate
    assert start(c, rate=rate).status_code == 200
    r = upload(c, "p00001", synth.sine(5.0, rate=rate), rate=rate)
    assert r.status_code == 200
    body = r.json()
    assert body["check"]["check"] == "pass"
    assert body["take"] == 1
    # Undecided: the row is there with an empty decision, the audio is not on disk.
    assert env.takes()[0]["decision"] == ""
    assert env.wavs() == []

    d = decide(c, "p00001", 1, "keep")
    assert d.status_code == 200
    assert d.json()["next_prompt"]["prompt_id"] == "p00002"
    wav = env.wavs()
    sid = env.session_json()["session_id"]
    assert [w.name for w in wav] == [f"{sid}_p00001.wav"]
    with wave.open(str(wav[0]), "rb") as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, rate)
        assert w.getnframes() == 5 * rate
    row = env.takes()[0]
    assert (row["decision"], row["check"], row["prompt_id"], row["take"]) == (
        "keep",
        "pass",
        "p00001",
        "1",
    )


def test_clipped_take_fails_and_keep_is_refused(env: Env) -> None:
    c = env.client()
    start(c)
    r = upload(c, "p00001", synth.make_clipped())
    assert r.json()["check"]["check"] == "fail"
    assert r.json()["check"]["reasons"] == ["clipped"]
    assert decide(c, "p00001", 1, "keep").status_code == 409
    assert env.wavs() == []
    assert env.takes()[0]["decision"] == ""  # still undecided: rerecord or skip may follow
    assert decide(c, "p00001", 1, "skip").status_code == 200


def test_take_500ms_short_of_elapsed_fails_and_keep_is_refused(env: Env) -> None:
    c = env.client()
    start(c)
    r = upload(c, "p00001", synth.make_pass(), elapsed_ms=5500.0)
    check = r.json()["check"]
    assert (check["check"], check["reasons"]) == ("fail", ["dropped_audio"])
    assert decide(c, "p00001", 1, "keep").status_code == 409
    assert env.wavs() == []


def test_warn_take_can_be_kept_and_row_keeps_warning_and_reason(tmp_path: Path) -> None:
    e = Env(tmp_path, {"p00001": LONG_TEXT, "p00002": TEXTS["p00002"]})
    c = e.client()
    start(c)
    r = upload(c, "p00001", synth.sine(3.0))
    check = r.json()["check"]
    assert (check["check"], check["reasons"]) == ("warn", ["duration_short_for_words"])
    assert decide(c, "p00001", 1, "keep").status_code == 200
    assert len(e.wavs()) == 1
    row = e.takes()[0]
    assert (row["check"], row["reasons"], row["decision"]) == (
        "warn",
        "duration_short_for_words",
        "keep",
    )


def test_two_reasons_are_joined_with_semicolon(env: Env) -> None:
    c = env.client()
    start(c)
    # Clipped (failure) and dropped audio (failure): both reasons in one field.
    upload(c, "p00001", synth.make_clipped(), elapsed_ms=5500.0)
    assert env.takes()[0]["reasons"] == "clipped;dropped_audio"


def test_rerecord_leaves_no_wav_and_next_take_is_numbered(env: Env) -> None:
    c = env.client()
    start(c)
    upload(c, "p00001")
    d = decide(c, "p00001", 1, "rerecord")
    assert d.status_code == 200
    assert d.json()["next_prompt"]["prompt_id"] == "p00001"  # same prompt again
    assert env.wavs() == []
    assert upload(c, "p00001").json()["take"] == 2
    assert decide(c, "p00001", 2, "keep").status_code == 200
    assert len(env.wavs()) == 1
    assert [r["decision"] for r in env.takes()] == ["rerecord", "keep"]


def test_skip_leaves_no_wav(env: Env) -> None:
    c = env.client()
    start(c)
    upload(c, "p00001", synth.make_clipped())
    assert decide(c, "p00001", 1, "skip").json()["next_prompt"]["prompt_id"] == "p00002"
    assert env.wavs() == []


# ---- Acceptance: session.json, session end, sessions.csv -----------------------------------


def test_session_start_writes_open_session_json_with_sheet_sha256(env: Env) -> None:
    import hashlib

    c = env.client(environment=None, threshold_overrides={"max_gap_ms": 80.0})
    r = start(c)
    assert r.status_code == 200
    assert r.json()["resumed"] is False
    assert r.json()["session_id"] == "20261207-093001"
    # The page shows the take-length limit, so the reply carries the session's value.
    assert r.json()["max_duration_s"] == 30.0
    s = env.session_json()
    assert list(s) == [
        "session_id",
        "status",
        "start",
        "end",
        "resumes",
        "closed_early",
        "environment",
        "device",
        "track_settings",
        "sample_rate",
        "thresholds",
        "sheet_sha256",
    ]
    assert s["status"] == "open"
    assert s["end"] is None
    assert s["sheet_sha256"] == hashlib.sha256(env.sheet.read_bytes()).hexdigest()
    assert s["environment"] == "quiet-room"
    assert s["device"] == "macbook_pro_builtin"
    assert s["track_settings"] == TRACK
    assert s["sample_rate"] == RATE
    assert s["thresholds"]["max_gap_ms"] == 80.0
    assert s["thresholds"]["clip_level"] == 0.999
    assert s["resumes"] == []
    assert s["closed_early"] is False
    # The takes file exists with its columns before any take.
    assert (env.session_dir() / "takes.csv").read_text().splitlines() == [
        "prompt_id,take,start_ms,duration_s,elapsed_ms,gap_ms,peak,rms_dbfs,check,reasons,decision"
    ]


def test_session_end_sets_ended_and_appends_one_sessions_row(env: Env) -> None:
    c = env.client()
    start(c)
    upload(c, "p00001")
    decide(c, "p00001", 1, "keep")
    upload(c, "p00002", synth.make_clipped())
    decide(c, "p00002", 1, "skip")
    r = end(c)
    assert r.status_code == 200
    s = env.session_json()
    assert s["status"] == "ended"
    assert s["end"] is not None
    assert s["closed_early"] is True  # p00003 was never reached
    rows = env.sessions_rows()
    assert len(rows) == 1
    row = rows[0]
    assert list(row) == ss.SESSIONS_COLUMNS
    assert row["session_id"] == s["session_id"]
    assert row["date"] == "2026-12-07"
    assert (row["environment"], row["device"], row["sample_rate"]) == (
        "quiet-room",
        "macbook_pro_builtin",
        str(RATE),
    )
    assert (row["echo_cancellation"], row["noise_suppression"], row["auto_gain_control"]) == (
        "false",
        "false",
        "false",
    )
    assert (row["prompts_planned"], row["kept"], row["kept_with_warning"]) == ("3", "1", "0")
    assert (row["skipped"], row["not_reached"], row["discarded_takes"]) == ("1", "1", "1")
    assert (row["interrupted_takes"], row["resumes"], row["closed_early"]) == ("0", "0", "true")
    assert float(row["kept_minutes"]) == pytest.approx(5 / 60, abs=1e-3)
    assert json.loads(row["thresholds"]) == s["thresholds"]
    # An ended session takes no more calls and adds no second row.
    assert end(c).status_code == 409
    assert upload(c, "p00003").status_code == 409
    assert len(env.sessions_rows()) == 1


def test_session_end_after_all_prompts_is_not_closed_early(tmp_path: Path) -> None:
    e = Env(tmp_path, {"p00001": TEXTS["p00001"]})
    c = e.client()
    start(c)
    upload(c, "p00001")
    reply = decide(c, "p00001", 1, "keep").json()
    assert reply["done"] is True and reply["next_prompt"] is None
    end(c)
    assert e.session_json()["closed_early"] is False
    assert e.sessions_rows()[0]["closed_early"] == "false"


# ---- Acceptance: resuming ----------------------------------------------------------------


def test_second_start_resumes_same_session_and_interrupts_undecided_take(env: Env) -> None:
    c = env.client()
    first = start(c).json()
    upload(c, "p00001")
    decide(c, "p00001", 1, "keep")
    upload(c, "p00002")  # uploaded, never decided
    second = start(c)
    assert second.status_code == 200
    body = second.json()
    assert body["session_id"] == first["session_id"]
    assert body["resumed"] is True
    assert body["next_prompt"]["prompt_id"] == "p00002"
    assert body["interrupted_takes"] == 1
    assert [r["decision"] for r in env.takes()] == ["keep", "interrupted"]
    assert [w.name.split("_")[-1] for w in env.wavs()] == ["p00001.wav"]
    s = env.session_json()
    assert len(s["resumes"]) == 1
    assert s["status"] == "open"
    # The interrupted take's number is not reused, and its decision cannot change afterwards.
    assert decide(c, "p00002", 1, "keep").status_code == 409
    assert upload(c, "p00002").json()["take"] == 2


def test_new_app_resumes_open_session_at_first_prompt_without_keep_or_skip(env: Env) -> None:
    c1 = env.client()
    sid = start(c1).json()["session_id"]
    upload(c1, "p00001")
    decide(c1, "p00001", 1, "keep")
    upload(c1, "p00002")
    decide(c1, "p00002", 1, "rerecord")  # decided, but neither keep nor skip
    upload(c1, "p00002")  # in flight when the "server" stops
    # A new app, as after a server restart: nothing is held in memory.
    c2 = env.client()
    r = start(c2)
    assert r.status_code == 200
    assert r.json()["session_id"] == sid
    assert r.json()["resumed"] is True
    assert r.json()["next_prompt"]["prompt_id"] == "p00002"
    assert [row["decision"] for row in env.takes()] == ["keep", "rerecord", "interrupted"]
    assert len(env.wavs()) == 1
    assert len(env.session_json()["resumes"]) == 1
    # The same app can go on: the kept take stays, the next one is numbered 3.
    assert upload(c2, "p00002").json()["take"] == 3
    assert len(list(env.audio.iterdir())) == 1  # no second session directory


def test_resume_with_another_sample_rate_or_flags_is_refused(env: Env) -> None:
    c = env.client()
    start(c)
    upload(c, "p00001")
    assert start(c, rate=44100).status_code == 409
    flags = dict(TRACK, echoCancellation=True)
    assert start(c, track=flags).status_code == 409
    # Refused means unchanged: no resume recorded, the undecided take is still undecided.
    assert env.session_json()["resumes"] == []
    assert env.takes()[0]["decision"] == ""
    # The same refusal after a "restart".
    assert start(env.client(), rate=44100).status_code == 409


def test_resume_takes_stored_thresholds_and_refuses_a_differing_given_one(env: Env) -> None:
    start(env.client(threshold_overrides={"max_gap_ms": 80.0}, environment="quiet-room"))
    with pytest.raises(ss.SessionError, match="max_gap_ms"):
        env.client(threshold_overrides={"max_gap_ms": 200.0})
    with pytest.raises(ss.SessionError, match="environment"):
        env.client(environment="kitchen")
    # Equal values are accepted, and leaving them out takes the stored ones.
    env.client(threshold_overrides={"max_gap_ms": 80.0})
    c = env.client()
    start(c)
    assert env.session_json()["thresholds"]["max_gap_ms"] == 80.0
    # Applied, not only stored: a 50 ms gap would fail the default 30 but passes 80.
    r = upload(c, "p00001", synth.make_pass(), elapsed_ms=5050.0)
    assert r.json()["check"]["reasons"] == []


# ---- Acceptance: close-session and record on an ended session ------------------------------


def test_close_session_ends_open_session_early_and_appends_row(env: Env) -> None:
    c = env.client()
    sid = start(c).json()["session_id"]
    upload(c, "p00001")
    decide(c, "p00001", 1, "keep")
    upload(c, "p00002")  # undecided when the server dies
    argv = [
        "close-session",
        "--audio_root",
        str(env.audio),
        "--session_id",
        sid,
        "--results_dir",
        str(env.results),
    ]
    assert cli.main(argv) == 0
    s = env.session_json()
    assert (s["status"], s["closed_early"]) == ("ended", True)
    rows = env.sessions_rows()
    assert len(rows) == 1
    assert rows[0]["session_id"] == sid
    assert (rows[0]["kept"], rows[0]["not_reached"], rows[0]["prompts_planned"]) == ("1", "2", "3")
    assert rows[0]["interrupted_takes"] == "1"
    assert rows[0]["closed_early"] == "true"
    assert [r["decision"] for r in env.takes()] == ["keep", "interrupted"]
    assert len(env.wavs()) == 1
    # A second close is refused and adds no row.
    assert cli.main(argv) == 1
    assert len(env.sessions_rows()) == 1


def test_close_session_refuses_unknown_and_malformed_ids(env: Env, capsys: Any) -> None:
    base = ["close-session", "--audio_root", str(env.audio), "--results_dir", str(env.results)]
    assert cli.main([*base, "--session_id", "20990101-000000"]) == 1
    assert cli.main([*base, "--session_id", "../x"]) == 1
    assert "close-session:" in capsys.readouterr().err


def _record_argv(env: Env, *extra: str) -> list[str]:
    return [
        sys.executable,
        "-m",
        "scripts.dataset_v2",
        "record",
        "--sheet",
        str(env.sheet),
        "--audio_root",
        str(env.audio),
        "--results_dir",
        str(env.results),
        *extra,
    ]


def _run(argv: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        argv,
        cwd=REPO,
        capture_output=True,
        text=True,
        timeout=60,
        env={**os.environ, "PYTHONPATH": "scripts"},
    )


def test_record_on_sheet_with_ended_session_exits_1(env: Env) -> None:
    c = env.client()
    start(c)
    end(c)
    proc = _run(_record_argv(env))
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert "ended" in proc.stderr
    assert "Traceback" not in proc.stderr
    assert "Open http" not in proc.stdout  # refused before the server started


def test_record_on_open_session_with_differing_threshold_exits_1(env: Env) -> None:
    start(env.client())
    proc = _run(_record_argv(env, "--max_gap_ms", "250"))
    assert proc.returncode == 1
    assert "max_gap_ms" in proc.stderr
    proc = _run(_record_argv(env, "--environment", "kitchen"))
    assert proc.returncode == 1
    assert "environment" in proc.stderr


@pytest.mark.parametrize("sub", ["record", "close-session"])
def test_help_exits_0(sub: str) -> None:
    proc = _run([sys.executable, "-m", "scripts.dataset_v2", sub, "--help"])
    assert proc.returncode == 0, proc.stderr
    assert "--audio_root" in proc.stdout


# ---- Robustness and format -----------------------------------------------------------------


def test_requests_out_of_order_are_refused(env: Env) -> None:
    c = env.client()
    assert upload(c, "p00001").status_code == 409  # no session yet
    start(c)
    assert upload(c, "p00002").status_code == 409  # not the current prompt
    assert upload(c, "p99999").status_code == 404  # not in the sheet
    upload(c, "p00001")
    assert upload(c, "p00001").status_code == 409  # previous take undecided
    assert decide(c, "p00001", 7, "keep").status_code == 404
    assert decide(c, "p00001", 1, "bogus").status_code == 422
    assert decide(c, "p00001", 1, "keep").status_code == 200
    assert decide(c, "p00001", 1, "keep").status_code == 409  # already decided
    assert upload(c, "p00002", rate=44100).status_code == 409  # not the session's rate


def test_bad_bodies_are_client_errors(env: Env) -> None:
    c = env.client()
    start(c)
    p = {"prompt_id": "p00001", "sample_rate": RATE, "elapsed_ms": 1000.0}
    assert (
        c.post("/take", params=p, content=b"abc", headers=OCTET).status_code == 400
    )  # not whole samples
    nan = np.array([np.nan] * 10, dtype="<f4").tobytes()
    assert c.post("/take", params=p, content=nan, headers=OCTET).status_code == 400
    assert (
        c.post("/take", params={**p, "elapsed_ms": "nan"}, content=b"", headers=OCTET).status_code
        == 400
    )
    assert (
        c.post("/take", params={**p, "sample_rate": 0}, content=b"", headers=OCTET).status_code
        == 409
    )
    assert env.takes() == []  # none of these left a row


def test_empty_take_is_checked_not_crashed(env: Env) -> None:
    c = env.client()
    start(c)
    r = upload(c, "p00001", np.zeros(0, dtype=np.float32), elapsed_ms=0.0)
    assert r.status_code == 200
    assert r.json()["check"]["check"] == "fail"


def test_takes_csv_columns_and_text_free_files(env: Env) -> None:
    c = env.client()
    start(c)
    upload(c, "p00001")
    decide(c, "p00001", 1, "keep")
    end(c)
    assert list(env.takes()[0]) == ss.TAKES_COLUMNS
    assert ss.TAKES_COLUMNS == [
        "prompt_id",
        "take",
        "start_ms",
        "duration_s",
        "elapsed_ms",
        "gap_ms",
        "peak",
        "rms_dbfs",
        "check",
        "reasons",
        "decision",
    ]
    # No file the recorder wrote holds prompt text, and no temporary file is left behind.
    written = [p for p in [*env.audio.rglob("*"), *env.results.rglob("*")] if p.is_file()]
    assert written
    for p in written:
        assert not p.name.endswith(".tmp"), p
        if p.suffix != ".wav":
            for text in TEXTS.values():
                assert text not in p.read_text(), p
    row = env.takes()[0]
    # start_ms is the upload's arrival (the clock's 2nd call: 09:30:02, after the session start
    # at 09:30:01) minus the take's elapsed_ms (5000), i.e. 09:29:57.
    arrival = datetime(2026, 12, 7, 9, 30, 2, tzinfo=UTC)
    assert row["elapsed_ms"] == "5000.0"
    assert row["start_ms"] == str(round(arrival.timestamp() * 1000) - 5000)
    assert float(row["gap_ms"]) == pytest.approx(0.0)


def test_sheet_problems_are_refused_before_serving(tmp_path: Path) -> None:
    bad = tmp_path / "bad.csv"
    bad.write_text("order,prompt_id,text\n1,p1,hello\n")
    with pytest.raises(ss.BadInputError, match="length_layer"):
        create_app(bad, tmp_path / "a", tmp_path / "r")
    dup = make_sheet(tmp_path, name="dup.csv")
    dup.write_text(dup.read_text() + "4,p00001,again,w4_7\n")
    with pytest.raises(ss.BadInputError, match="twice"):
        create_app(dup, tmp_path / "a", tmp_path / "r")
    evil = tmp_path / "evil.csv"
    evil.write_text("order,prompt_id,text,length_layer\n1,../x,hello,w1_3\n")
    with pytest.raises(ss.BadInputError, match="prompt_id"):
        create_app(evil, tmp_path / "a", tmp_path / "r")


def test_orphan_wav_of_an_interrupted_take_is_removed_on_resume(env: Env) -> None:
    c = env.client()
    sid = start(c).json()["session_id"]
    upload(c, "p00001")
    # Simulate a crash between "write WAV" and "write takes.csv" of a keep.
    orphan = env.session_dir() / f"{sid}_p00001.wav"
    orphan.write_bytes(b"RIFF")
    start(env.client())
    assert not orphan.exists()


# ---- A start needs the raw built-in microphone (author, 2026-12-07) --------------------------


@pytest.mark.parametrize(
    "change, word",
    [
        ({"echoCancellation": True}, "echoCancellation"),
        ({"noiseSuppression": True}, "noiseSuppression"),
        ({"autoGainControl": True}, "autoGainControl"),
        ({"channelCount": 2}, "channelCount"),
        ({"label": "External USB Microphone"}, "must be the MacBook Pro Microphone"),
        ({"label": None}, "must be the MacBook Pro Microphone"),
        ({"sampleRate": 44100}, "AudioContext runs at"),  # context at 48000, track says 44100
    ],
)
def test_start_is_refused_for_flags_channels_label_or_rate_mismatch(
    env: Env, change: dict[str, Any], word: str
) -> None:
    c = env.client()
    r = start(c, track={**TRACK, **change})
    assert r.status_code == 409
    assert word in r.json()["detail"]
    assert not env.audio.exists() or list(env.audio.iterdir()) == []  # nothing was created


@pytest.mark.parametrize("missing", ["echoCancellation", "noiseSuppression", "autoGainControl"])
def test_a_missing_flag_counts_as_not_false(env: Env, missing: str) -> None:
    track = {k: v for k, v in TRACK.items() if k != missing}
    assert start(env.client(), track=track).status_code == 409


def test_label_match_is_case_insensitive_and_unreported_track_rate_is_allowed(env: Env) -> None:
    track = {k: v for k, v in TRACK.items() if k != "sampleRate"}
    track["label"] = "macbook pro MICROPHONE"
    assert start(env.client(), track=track).status_code == 200
    assert env.session_json()["track_settings"]["label"] == "macbook pro MICROPHONE"


def test_a_resume_is_refused_too_when_the_input_is_not_the_built_in_microphone(env: Env) -> None:
    c = env.client()
    start(c)
    assert start(c, track={**TRACK, "label": "AirPods"}).status_code == 409
    assert env.session_json()["resumes"] == []


# ---- One process per audio root; no duplicate sessions ---------------------------------------


def test_second_record_and_close_session_on_a_held_audio_root_exit_1(env: Env) -> None:
    sid = start(env.client()).json()["session_id"]
    close = [
        "close-session",
        "--audio_root",
        str(env.audio),
        "--session_id",
        sid,
        "--results_dir",
        str(env.results),
    ]
    with ss.audio_root_lock(env.audio):
        proc = _run(_record_argv(env))
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "another record or close-session" in proc.stderr
        assert "Traceback" not in proc.stderr
        assert cli.main(close) == 1
        with pytest.raises(ss.ConflictError), ss.audio_root_lock(env.audio):
            pass
    # Nothing was changed by the refused processes, and the lock is free again afterwards.
    assert env.session_json()["status"] == "open"
    assert not (env.results / "sessions.csv").exists()
    with ss.audio_root_lock(env.audio):
        pass
    assert cli.main(close) == 0


def test_a_resaved_sheet_cannot_start_a_duplicate_session(tmp_path: Path) -> None:
    e = Env(tmp_path)
    first = e.client()
    start(first)
    upload(first, "p00001")
    decide(first, "p00001", 1, "keep")
    # The same prompts in a re-saved sheet (new sha256): refused at construction ...
    resaved = make_sheet(tmp_path, name="resaved.csv")
    resaved.write_text(resaved.read_text() + "\n")
    assert resaved.read_bytes() != e.sheet.read_bytes()
    sid = e.session_json()["session_id"]
    with pytest.raises(ss.ConflictError, match="already kept") as refused:
        create_app(resaved, e.audio, e.results, clock=e.clock)
    # The message names the open session and what to do with it.
    assert f"open session {sid}" in str(refused.value)
    assert "original sheet file" in str(refused.value)
    assert "close-session" in str(refused.value)
    # ... also after the session has ended (a kept prompt is kept for good) ...
    end(first)
    with pytest.raises(ss.ConflictError, match="already kept"):
        create_app(resaved, e.audio, e.results, clock=e.clock)
    # ... but prompts that were not kept are back in the pool.
    pool = make_sheet(tmp_path, {"p00002": TEXTS["p00002"], "p00003": TEXTS["p00003"]}, "pool.csv")
    assert start(TestClient(create_app(pool, e.audio, e.results, clock=e.clock))).status_code == 200


def test_an_excluded_prompt_can_be_recorded_again_and_only_then(tmp_path: Path) -> None:
    """T14: a kept take on the exclusion list frees its prompt for a later session's sheet."""
    e = Env(tmp_path)
    first = e.client()
    start(first)
    upload(first, "p00001")
    decide(first, "p00001", 1, "keep")
    end(first)
    sid = e.session_json()["session_id"]
    again = make_sheet(tmp_path, {"p00001": TEXTS["p00001"]}, "again.csv")
    # No exclusion list: the prompt is kept, so the new sheet is refused.
    with pytest.raises(ss.ConflictError, match="already kept"):
        create_app(again, e.audio, e.results, clock=e.clock)
    # With the take on the list, the same sheet starts a session.
    with open(e.results / "excluded_takes.csv", "w", newline="") as f:
        f.write("session_id,prompt_id,reason,decided\n")
        f.write(f"{sid},p00001,swap,2026-12-10\n")
    assert (
        start(TestClient(create_app(again, e.audio, e.results, clock=e.clock))).status_code == 200
    )


def test_two_fresh_servers_cannot_both_start_a_session_for_one_sheet(tmp_path: Path) -> None:
    e = Env(tmp_path)
    a, b = e.client(), e.client()  # both built before either session exists
    assert start(a).status_code == 200
    r = start(b)  # the re-scan at start time refuses it
    assert r.status_code == 409
    assert "planned in an open one" in r.json()["detail"]
    assert len([d for d in e.audio.iterdir() if d.is_dir()]) == 1


# ---- sessions.csv is written after ended, and repaired -----------------------------------------


def test_crash_between_ended_and_the_row_is_repaired_by_the_next_record(
    env: Env, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    c = env.client()
    start(c)
    upload(c, "p00001")
    decide(c, "p00001", 1, "keep")

    def crash(*args: Any, **kwargs: Any) -> bool:
        raise OSError("disk went away")

    monkeypatch.setattr(ss, "append_sessions_row", crash)
    with pytest.raises(OSError):
        c.app.state.store.end()  # type: ignore[attr-defined]
    monkeypatch.undo()
    # ended is written first, so the session is ended and cannot be resumed, but has no row.
    assert env.session_json()["status"] == "ended"
    assert not (env.results / "sessions.csv").exists()

    # The next record (here on another sheet; uvicorn is stubbed so it returns) adds the row.
    # Repair only appends to an existing file (see the mistyped-dir test), so the author has
    # created the empty one with its header.
    env.results.mkdir()
    (env.results / "sessions.csv").write_text(",".join(ss.SESSIONS_COLUMNS) + "\n")
    other = make_sheet(tmp_path, {"p00101": "another sheet entirely here"}, "other.csv")
    monkeypatch.setattr("uvicorn.run", lambda *a, **k: None)
    argv = [
        "record",
        "--sheet",
        str(other),
        "--audio_root",
        str(env.audio),
        "--results_dir",
        str(env.results),
    ]
    assert cli.main(argv) == 0
    rows = env.sessions_rows()
    assert [r["session_id"] for r in rows] == [env.session_json()["session_id"]]
    assert rows[0]["kept"] == "1"
    # Idempotent: another record adds nothing.
    assert cli.main(argv) == 0
    assert len(env.sessions_rows()) == 1


def test_ended_is_written_before_the_row(env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    c = env.client()
    start(c)
    seen: list[str] = []
    real = ss.append_sessions_row

    def spy(results_dir: Path, row: dict[str, Any]) -> bool:
        seen.append(env.session_json()["status"])  # what is on disk when the row is written
        return real(results_dir, row)

    monkeypatch.setattr(ss, "append_sessions_row", spy)
    end(c)
    assert seen == ["ended"]


# ---- Thresholds are validated ------------------------------------------------------------------


@pytest.mark.parametrize(
    "flag, value",
    [
        ("--max_gap_ms", "nan"),
        ("--max_gap_ms", "-1"),
        ("--clip_level", "inf"),
        ("--clip_level", "0"),
        ("--min_rms_dbfs", "5"),
        ("--max_duration_s", "0.5"),  # below the default minimum of 1.0 s
        ("--allowance_sec", "-3"),
    ],
)
def test_invalid_thresholds_exit_1_before_serving(
    env: Env, monkeypatch: pytest.MonkeyPatch, flag: str, value: str
) -> None:
    def must_not_run(*a: Any, **k: Any) -> None:
        raise AssertionError("the server must not start")

    monkeypatch.setattr("uvicorn.run", must_not_run)
    argv = [
        "record",
        "--sheet",
        str(env.sheet),
        "--audio_root",
        str(env.audio),
        "--results_dir",
        str(env.results),
        f"{flag}={value}",
    ]
    assert cli.main(argv) == 1
    assert not env.audio.exists() or [d for d in env.audio.iterdir() if d.is_dir()] == []


# ---- A restarted server must resume first ------------------------------------------------------


def test_a_fresh_app_refuses_take_decision_and_end_until_session_start(env: Env) -> None:
    c1 = env.client()
    start(c1)
    upload(c1, "p00001")
    c2 = env.client()  # a restarted server: the session is open on disk
    assert upload(c2, "p00001").status_code == 409
    assert decide(c2, "p00001", 1, "rerecord").status_code == 409
    assert end(c2).status_code == 409
    assert env.takes()[0]["decision"] == ""  # untouched
    assert start(c2).status_code == 200  # the recorded resume ...
    assert env.takes()[0]["decision"] == "interrupted"  # ... interrupts the undecided row
    assert upload(c2, "p00001").status_code == 200


# ---- Decisions by check ------------------------------------------------------------------------


def test_skip_is_refused_on_pass_and_warn_takes(tmp_path: Path) -> None:
    e = Env(tmp_path, {"p00001": TEXTS["p00001"], "p00002": LONG_TEXT})
    c = e.client()
    start(c)
    upload(c, "p00001")  # pass
    assert decide(c, "p00001", 1, "skip").status_code == 409
    assert e.takes()[0]["decision"] == ""
    assert decide(c, "p00001", 1, "keep").status_code == 200
    upload(c, "p00002", synth.sine(3.0))  # warn
    assert decide(c, "p00002", 1, "skip").status_code == 409
    assert decide(c, "p00002", 1, "rerecord").status_code == 200


def test_lost_take_reply_tells_the_author_to_reload(env: Env) -> None:
    c = env.client()
    start(c)
    upload(c, "p00001")  # the page never saw this reply
    r = upload(c, "p00001")
    assert r.status_code == 409
    assert "reload the page" in r.json()["detail"]
    # Reloading is a resume: the take is interrupted and the prompt can be recorded again.
    assert start(c).json()["interrupted_takes"] == 1
    assert upload(c, "p00001").status_code == 200


# ---- Origin, content types, size, OpenAPI ------------------------------------------------------


def test_foreign_origin_is_refused_and_own_origin_is_accepted(env: Env) -> None:
    c = TestClient(
        create_app(env.sheet, env.audio, env.results, clock=env.clock),
        base_url="http://localhost:8765",
    )
    body = {"track_settings": TRACK, "sample_rate": RATE}
    for origin in [
        "http://evil.example",
        "http://localhost:9999",
        "null",
        "https://localhost:8765",
    ]:
        r = c.post("/session/start", json=body, headers={"Origin": origin})
        assert r.status_code == 403, origin
    assert not env.audio.exists() or list(env.audio.iterdir()) == []
    ok = c.post("/session/start", json=body, headers={"Origin": "http://localhost:8765"})
    assert ok.status_code == 200
    # A request without an Origin header (curl, same-origin GET) is allowed.
    assert c.get("/").status_code == 200
    # 127.0.0.1 as the name the browser used is accepted when Host says the same.
    d = TestClient(create_app(env.sheet, env.audio, env.results), base_url="http://127.0.0.1:1")
    assert d.get("/", headers={"Origin": "http://127.0.0.1:1"}).status_code == 200


def test_post_endpoints_require_their_content_type(env: Env) -> None:
    c = env.client()
    body = json.dumps({"track_settings": TRACK, "sample_rate": RATE})
    plain = {"Content-Type": "text/plain"}
    assert c.post("/session/start", content=body, headers=plain).status_code == 415
    assert c.post("/session/start", content=body).status_code == 415  # no type at all
    assert c.post("/session/end", content="{}", headers=plain).status_code == 415
    assert c.post("/decision", content="{}", headers=plain).status_code == 415
    json_type = {"Content-Type": "application/json"}
    assert c.post("/take", content=b"", headers=json_type).status_code == 415
    assert not env.audio.exists() or list(env.audio.iterdir()) == []
    # A JSON type with a charset parameter is still JSON.
    ok = c.post(
        "/session/start", content=body, headers={"Content-Type": "application/json; charset=utf-8"}
    )
    assert ok.status_code == 200
    assert env.session_json()["status"] == "open"


def test_upload_cap_is_enforced_while_streaming(env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    from dataset_v2.recorder import app as app_module

    c = env.client()
    start(c)
    monkeypatch.setattr(app_module, "MAX_BODY_BYTES", 1000)
    p = {"prompt_id": "p00001", "sample_rate": RATE, "elapsed_ms": 1.0}
    # Declared too large: refused from the header alone.
    assert c.post("/take", params=p, content=b"\0" * 2000, headers=OCTET).status_code == 413
    # No Content-Length (chunked): refused as soon as the stream passes the cap.
    chunks = (b"\0" * 400 for _ in range(10))
    assert c.post("/take", params=p, content=chunks, headers=OCTET).status_code == 413
    assert env.takes() == []


def test_openapi_and_docs_are_not_served(env: Env) -> None:
    c = env.client()
    for path in ["/openapi.json", "/docs", "/redoc"]:
        assert c.get(path).status_code == 404, path


# ---- A mistyped results dir is not repaired into --------------------------------------------


def test_mistyped_results_dir_exits_1_for_record_and_close_session(
    env: Env, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    c = env.client()
    sid = start(c).json()["session_id"]
    end(c)  # writes <results>/sessions.csv
    wrong = tmp_path / "typo_results"

    def must_not_run(*a: Any, **k: Any) -> None:
        raise AssertionError("the server must not start")

    monkeypatch.setattr("uvicorn.run", must_not_run)
    other = make_sheet(tmp_path, {"p00101": "another sheet entirely here"}, "other.csv")
    record = ["record", "--sheet", str(other), "--audio_root", str(env.audio)]
    assert cli.main([*record, "--results_dir", str(wrong)]) == 1
    err = capsys.readouterr().err
    assert "results dir may be wrong" in err
    assert "create it empty" in err
    close = ["close-session", "--audio_root", str(env.audio), "--session_id", sid]
    assert cli.main([*close, "--results_dir", str(wrong)]) == 1
    assert "results dir may be wrong" in capsys.readouterr().err
    assert not wrong.exists()  # nothing was created there
    assert len(env.sessions_rows()) == 1  # and the real file is untouched
    # With an empty sessions.csv (header only) in the new dir, the author's way out works.
    wrong.mkdir()
    (wrong / "sessions.csv").write_text(",".join(ss.SESSIONS_COLUMNS) + "\n")
    monkeypatch.setattr("uvicorn.run", lambda *a, **k: None)
    assert cli.main([*record, "--results_dir", str(wrong)]) == 0
    assert (wrong / "sessions.csv").read_text().count("\n") == 2  # header + the repaired row


# ---- A failed takes.csv write leaves memory unchanged ----------------------------------------


class _FailTakesWrite:
    """Make writes of takes.csv fail while ``armed``; other files are written normally."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.armed = False
        real = ss._atomic_write_text

        def write(path: Path, text: str) -> None:
            if self.armed and path.name == "takes.csv":
                raise OSError("disk full")
            real(path, text)

        monkeypatch.setattr(ss, "_atomic_write_text", write)


def test_failed_write_of_a_new_take_row_leaves_memory_unchanged(
    env: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    fail = _FailTakesWrite(monkeypatch)
    c = env.client()
    start(c)
    fail.armed = True
    with pytest.raises(OSError):
        upload(c, "p00001")
    fail.armed = False
    assert env.takes() == []
    # Memory has no row and no held audio: a retry is take 1, not blocked by an undecided row.
    r = upload(c, "p00001")
    assert (r.status_code, r.json()["take"]) == (200, 1)
    assert decide(c, "p00001", 1, "keep").status_code == 200


def test_failed_write_of_a_decision_leaves_the_take_undecided_and_retry_works(
    env: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    fail = _FailTakesWrite(monkeypatch)
    c = env.client()
    start(c)
    upload(c, "p00001")
    fail.armed = True
    with pytest.raises(OSError):
        decide(c, "p00001", 1, "keep")
    fail.armed = False
    assert env.wavs() == []  # the WAV written for the failed keep was removed again
    assert env.takes()[0]["decision"] == ""
    # Still undecided in memory (not "already decided") and its audio is still held.
    assert decide(c, "p00001", 1, "keep").status_code == 200
    assert [r["decision"] for r in env.takes()] == ["keep"]
    assert len(env.wavs()) == 1


def test_failed_write_when_resuming_leaves_rows_unchanged_and_retry_works(
    env: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    fail = _FailTakesWrite(monkeypatch)
    c = env.client()
    start(c)
    upload(c, "p00001")
    fail.armed = True
    with pytest.raises(OSError):
        start(c)
    fail.armed = False
    assert env.takes()[0]["decision"] == ""
    assert env.session_json()["resumes"] == []
    r = start(c)
    assert (r.status_code, r.json()["interrupted_takes"]) == (200, 1)
    assert [x["decision"] for x in env.takes()] == ["interrupted"]
    assert len(env.session_json()["resumes"]) == 1
