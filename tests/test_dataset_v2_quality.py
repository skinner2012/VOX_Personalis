"""Tests for the take quality scan (S3-M1 T13).

Fixture sessions use T4's WAV writer and a fake scorer, so no model is loaded. A take is a tone
between two near-silent stretches, which is how a spoken take looks to the signal measures; each
take has its own length, which lets the fake scorer tell the takes apart.
"""

import csv
import hashlib
import json
from pathlib import Path

import dataset_v2_synth as synth
import numpy as np
import numpy.typing as npt
import pytest
from dataset_v2 import quality as q
from dataset_v2.cli import build_parser
from dataset_v2.sessions import sheet_bytes

RATE = synth.SAMPLE_RATE
TEXTS = {
    "p00001": ("Blue cats sing at night.", "w4_7"),
    "p00002": ("Green dogs run very fast.", "w4_7"),
    "p00003": ("Red birds fly over hills.", "w4_7"),
    "p00004": ("Pink owls hum softly today.", "w4_7"),
    "p00005": ("Hello there.", "w1_3"),
}
TAKE_COLUMNS = ["prompt_id", "take", "decision"]


def quiet(seconds: float) -> npt.NDArray[np.float32]:
    """Near silence: a room at about -80 dBFS, never exact zeros."""
    rng = np.random.default_rng(int(seconds * 1000))
    return (rng.standard_normal(int(seconds * RATE)) * 1e-4).astype(np.float32)


def spoken(tone_s: float) -> npt.NDArray[np.float32]:
    """0.6 s quiet, a tone of ``tone_s`` seconds, 0.6 s quiet: a clean take."""
    return np.concatenate([quiet(0.6), synth.sine(tone_s), quiet(0.6)])


class FakeScorer:
    """The own prompt (first text) scores 0.5 and the others 3.0, unless a take says otherwise.

    ``by_length`` maps a take's 16 kHz sample count to the losses to return for it.
    """

    def __init__(self) -> None:
        self.by_length: dict[int, list[float]] = {}
        self.calls = 0

    def losses(self, audio: npt.NDArray[np.float32], texts: list[str]) -> list[float]:
        self.calls += 1
        return self.by_length.get(len(audio), [0.5] + [3.0] * (len(texts) - 1))

    def transcribe(self, audio: npt.NDArray[np.float32]) -> str:
        return "what the model heard"


class Env:
    def __init__(self, root: Path) -> None:
        self.audio = root / "audio"
        self.sheets = root / "sheets"
        self.results = root / "results"
        self.audio.mkdir()
        self.sheets.mkdir()
        self.scorer = FakeScorer()
        self.reviews = 0
        self.last_review = root / "review_0.md"

    def session(
        self, session_id: str, takes: dict[str, npt.NDArray[np.float32]], status: str = "ended"
    ) -> None:
        """A session whose sheet holds every fixture prompt; ``takes`` are kept, p00004 not."""
        d = self.audio / session_id
        d.mkdir()
        rows = [{"prompt_id": p, "text": t, "length_layer": lay} for p, (t, lay) in TEXTS.items()]
        sheet = sheet_bytes(rows)
        (self.sheets / f"sheet_{session_id}.csv").write_bytes(sheet)
        take_rows = []
        for pid, samples in takes.items():
            synth.write_wav(d / f"{session_id}_{pid}.wav", samples)
            take_rows.append({"prompt_id": pid, "take": "1", "decision": "keep"})
        take_rows.append({"prompt_id": "p00004", "take": "1", "decision": "rerecord"})
        with open(d / "takes.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=TAKE_COLUMNS)
            w.writeheader()
            w.writerows(take_rows)
        meta = {
            "session_id": session_id,
            "status": status,
            "sheet_sha256": hashlib.sha256(sheet).hexdigest(),
        }
        (d / "session.json").write_text(json.dumps(meta))

    def scan(self, *extra: str, review: Path | None = None) -> int:
        self.reviews += 1
        self.last_review = review or self.audio.parent / f"review_{self.reviews}.md"
        args = build_parser().parse_args(
            [
                "scan-takes",
                "--audio_root",
                str(self.audio),
                "--sheets_dir",
                str(self.sheets),
                "--checkpoint",
                "unused",
                "--results_dir",
                str(self.results),
                "--review_out",
                str(self.last_review),
                *extra,
            ]
        )
        return q.run(args, lambda: self.scorer, lambda _: "f" * 64)

    def rows(self) -> list[dict[str, str]]:
        with open(self.results / q.SCAN_FILE, newline="") as f:
            return list(csv.DictReader(f))

    def row(self, prompt_id: str) -> dict[str, str]:
        return next(r for r in self.rows() if r["prompt_id"] == prompt_id)


def n16(samples: npt.NDArray[np.float32]) -> int:
    """The sample count the scorer sees for a take after resampling to 16 kHz."""
    return len(q.to_model_rate(samples, RATE))


@pytest.fixture
def env(tmp_path: Path) -> Env:
    return Env(tmp_path)


def clean_takes() -> dict[str, npt.NDArray[np.float32]]:
    return {"p00001": spoken(2.0), "p00002": spoken(2.2), "p00003": spoken(2.4)}


def test_a_pass_take_has_no_flag(env: Env) -> None:
    env.session("20261210-100000", clean_takes())
    assert env.scan() == 0
    rows = env.rows()
    assert [r["prompt_id"] for r in rows] == ["p00001", "p00002", "p00003"]
    assert all(r["flags"] == "" and r["swap_rank"] == "1" for r in rows)
    assert not env.last_review.exists()  # nothing flagged, so no review file


def test_noise_raises_low_snr(env: Env) -> None:
    takes = clean_takes()
    noisy = spoken(2.6)
    noisy += (np.random.default_rng(1).standard_normal(len(noisy)) * 0.05).astype(np.float32)
    takes["p00003"] = noisy
    env.session("20261210-100000", takes)
    assert env.scan() == 0
    # The edges of a noisy take are as loud as its noise, so the edge flags come with it.
    assert env.row("p00003")["flags"].split(";")[0] == "low_snr"
    assert env.row("p00001")["flags"] == ""


def test_tone_at_the_edges_raises_speech_at_start_and_end(env: Env) -> None:
    takes = clean_takes()
    takes["p00002"] = np.concatenate([synth.sine(0.3), quiet(0.4), synth.sine(2.0), quiet(0.6)])
    takes["p00003"] = np.concatenate([quiet(0.6), synth.sine(2.0), quiet(0.4), synth.sine(0.3)])
    env.session("20261210-100000", takes)
    assert env.scan() == 0
    assert env.row("p00002")["flags"] == "speech_at_start"
    assert env.row("p00003")["flags"] == "speech_at_end"


def test_another_prompt_fitting_better_raises_swap(env: Env) -> None:
    takes = clean_takes()
    env.session("20261210-100000", takes)
    # p00002's take is compared with p00001, p00003 and p00004 (same layer): p00003 fits best.
    env.scorer.by_length[n16(takes["p00002"])] = [1.0, 2.0, 0.4, 3.0]
    assert env.scan() == 0
    row = env.row("p00002")
    assert row["flags"] == "swap"
    assert row["swap_rank"] == "2"
    assert row["best_other_prompt_id"] == "p00003"
    review = env.last_review.read_text()
    assert "p00002" in review and "Proposed: exclude" in review


def test_a_loss_far_above_the_layer_raises_loss_outlier(env: Env) -> None:
    takes = clean_takes()
    takes["p00004"] = spoken(2.8)
    env.session("20261210-100000", takes)
    for pid, loss in [("p00001", 0.5), ("p00002", 0.6), ("p00003", 0.7)]:
        env.scorer.by_length[n16(takes[pid])] = [loss, 9.0, 9.0, 9.0]
    env.scorer.by_length[n16(takes["p00004"])] = [5.0, 9.0, 9.0, 9.0]
    assert env.scan() == 0
    assert env.row("p00004")["flags"] == "loss_outlier"
    assert all(env.row(p)["flags"] == "" for p in ("p00001", "p00002", "p00003"))
    assert "Proposed: keep" in env.last_review.read_text()


def test_takes_not_kept_and_open_sessions_are_not_scanned(env: Env) -> None:
    env.session("20261210-100000", clean_takes())
    env.session("20261210-110000", {"p00005": spoken(1.5)}, status="open")
    assert env.scan() == 0
    rows = env.rows()
    assert {r["session_id"] for r in rows} == {"20261210-100000"}
    assert "p00004" not in {r["prompt_id"] for r in rows}  # re-recorded, never kept


def test_a_second_run_appends_new_sessions_and_keeps_decisions(env: Env) -> None:
    env.session("20261210-100000", clean_takes())
    assert env.scan() == 0
    rows = env.rows()
    rows[0]["decision"] = "keep"
    with open(env.results / q.SCAN_FILE, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=q.COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    calls = env.scorer.calls
    env.session("20261210-110000", {"p00005": spoken(1.5)})
    assert env.scan() == 0
    after = env.rows()
    assert after[:3] == rows
    assert [r["session_id"] for r in after[3:]] == ["20261210-110000"]
    assert env.scorer.calls == calls + 1  # only the new take was scored


def test_a_session_in_the_split_assignment_is_not_scanned(env: Env) -> None:
    env.session("20261210-100000", clean_takes())
    env.session("20261210-110000", {"p00005": spoken(1.5)})
    env.results.mkdir()
    (env.results / "split_assignment.json").write_text(json.dumps({"20261210-100000": "test"}))
    assert env.scan() == 0
    assert {r["session_id"] for r in env.rows()} == {"20261210-110000"}


def test_no_results_file_holds_prompt_text(env: Env) -> None:
    takes = clean_takes()
    env.session("20261210-100000", takes)
    env.scorer.by_length[n16(takes["p00002"])] = [1.0, 2.0, 0.4, 3.0]  # a flag, so a review
    assert env.scan() == 0
    assert env.last_review.exists()
    for path in env.results.iterdir():
        content = path.read_text()
        assert not any(text in content for text, _ in TEXTS.values()), path.name
    header = (env.results / q.SCAN_FILE).read_text().splitlines()[0].split(",")
    assert "text" not in header


def test_a_review_path_git_would_track_exits_1(env: Env) -> None:
    env.session("20261210-100000", clean_takes())
    tracked = Path(__file__).resolve().parent / "quality_review_should_not_exist.md"
    assert env.scan(review=tracked) == 1
    assert not tracked.exists()
    assert not env.results.exists()


def test_an_existing_review_file_is_not_overwritten(env: Env, tmp_path: Path) -> None:
    env.session("20261210-100000", clean_takes())
    old = tmp_path / "old_review.md"
    old.write_text("the author's decisions")
    assert env.scan(review=old) == 1
    assert old.read_text() == "the author's decisions"


def test_a_failed_review_write_leaves_the_sessions_unscanned(env: Env, tmp_path: Path) -> None:
    takes = clean_takes()
    env.session("20261210-100000", takes)
    env.scorer.by_length[n16(takes["p00002"])] = [1.0, 2.0, 0.4, 3.0]  # a flag, so a review
    blocker = tmp_path / "not_a_directory"
    blocker.write_text("")
    assert env.scan(review=blocker / "review.md") == 1  # its parent is a file: cannot write
    assert not (env.results / q.SCAN_FILE).exists()
    assert env.scan() == 0  # the rerun scans the session again and writes its review
    assert env.last_review.exists()
    assert env.row("p00002")["flags"] == "swap"
