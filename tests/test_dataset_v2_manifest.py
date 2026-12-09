"""Tests for scripts/dataset_v2/manifest.py (S3-M1 T6), one per item of the ticket's Acceptance.

Five fixture sessions of two kept takes each are written in the recorder's on-disk format (T5:
``session.json``, ``takes.csv``, ``planned_prompts.csv``, one WAV per kept take) with WAVs from
the T4 generator, beside a prompt list of invented text. Nothing real is used; every path is a
temp dir. The format follows the recorder's session store and is parsed by hand, as the module
does, so these tests need neither the recorder package nor the serving extra.
"""

import csv
import hashlib
import json
import re
import subprocess
from collections.abc import Callable
from pathlib import Path

import dataset_v2_synth as synth
import pytest
from dataset_v2 import manifest as mf
from dataset_v2.cli import main
from dataset_v2.sessions import sheet_bytes

PROMPT_COLUMNS = [
    "prompt_id",
    "text",
    "kind",
    "length_layer",
    "word_count_v2",
    "flags",
    "sentence_ids",
]
TAKES_COLUMNS = [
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
# Invented text of 1 to 14 words, so every word bucket occurs. Prompt ids are p00001 onwards.
TEXTS = [
    "Quartz!",
    "Lanterns hum softly.",
    "Seven green kettles sing.",
    "Marmalade clouds drift slowly home.",
    "Ask the heron about copper rivers.",
    "Nobody paints the violet staircase on Tuesdays.",
    "A juggler counted forty velvet umbrellas by the harbor lamp.",
    "Seldom do walruses borrow lanterns from the sleepy museum guard.",
    "Pickled comets, said the baker, never rise before the fog has cleared.",
    "When the orchestra of kettles woke, the cartographer forgot every river.",
    "Tomorrow a quiet parade of origami herons will cross the glass bridge at dawn.",
    "The librarian taught seven marmalade clouds to whistle while the tide moved the lanterns.",
    "Copper umbrellas",
    "Violet kettles drift.",
]
SESSION_IDS = [f"2026120{d}-1{d}0000" for d in range(1, 6)]
SIXTH = "20261209-090000"


def _layer(count: int) -> str:
    if count <= 3:
        return "w1_3"
    if count <= 7:
        return "w4_7"
    if count <= 12:
        return "w8_12"
    return "w13_plus"


def _prompt_rows() -> list[dict[str, str]]:
    rows = []
    for i, text in enumerate(TEXTS, start=1):
        count = mf.word_count(text)
        rows.append(
            {
                "prompt_id": f"p{i:05d}",
                "text": text,
                "kind": "sentence",
                "length_layer": _layer(count),
                "word_count_v2": str(count),
                "flags": "",
                "sentence_ids": "",
            }
        )
    return rows


def _write_csv(path: Path, columns: list[str], rows: list[dict[str, str]]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columns, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def _take(
    prompt_id: str,
    start_ms: int,
    decision: str,
    take: int = 1,
    check: str = "pass",
    reasons: str = "",
) -> dict[str, str]:
    return {
        "prompt_id": prompt_id,
        "take": str(take),
        "start_ms": str(start_ms),
        "duration_s": "5.0",
        "elapsed_ms": "5000",
        "gap_ms": "0",
        "peak": "0.3",
        "rms_dbfs": "-13.5",
        "check": check,
        "reasons": reasons,
        "decision": decision,
    }


def sheet_rows_for(numbers: list[int]) -> list[dict[str, str]]:
    """Sheet rows (prompt_id, text, length_layer) for the given prompt numbers."""
    return [
        {
            "prompt_id": f"p{n:05d}",
            "text": TEXTS[n - 1],
            "length_layer": _layer(mf.word_count(TEXTS[n - 1])),
        }
        for n in numbers
    ]


def make_session(
    env: "Env",
    session_id: str,
    prompt_numbers: list[int],
    status: str = "ended",
    extra_decisions: tuple[str, ...] = (),
    same_audio: bool = False,
    sample_rate_in_json: int = synth.SAMPLE_RATE,
) -> None:
    """A session in the recorder's format, and the sheet it was recorded from.

    Every ``prompt_numbers`` take is kept; the first one is re-recorded once (take 1 decision
    ``rerecord``, take 2 ``keep``), as happens in a real session. ``extra_decisions`` adds takes
    of other prompts that were not kept (``rerecord``, ``skip``, ``interrupted``); a ``skip`` is
    a failed take, as the recorder only offers Skip for one. Non-kept takes get no WAV. The
    sheet is written with T3's own serializer, and ``session.json`` carries its sha256.
    """
    d = env.audio / session_id
    d.mkdir(parents=True)
    rows = []
    for k, n in enumerate(prompt_numbers):
        pid = f"p{n:05d}"
        # A different length and level per take, so no two fixture WAVs are byte-identical.
        samples = synth.sine(3.0, 0.2) if same_audio else synth.sine(2.0 + 0.25 * n, 0.1 + 0.01 * n)
        synth.write_wav(d / f"{session_id}_{pid}.wav", samples)
        start = 1_700_000_000_000 + 10_000 * k
        if k == 0:
            rows.append(_take(pid, start - 5_000, "rerecord", take=1))
            rows.append(_take(pid, start, "keep", take=2))
        else:
            rows.append(_take(pid, start, "keep"))
    extra_numbers = []
    for j, decision in enumerate(extra_decisions):
        n = 14 - j
        extra_numbers.append(n)
        failed = decision == "skip"
        rows.append(
            _take(
                f"p{n:05d}",
                1_700_000_500_000 + 10_000 * j,
                decision,
                check="fail" if failed else "pass",
                reasons="clipped" if failed else "",
            )
        )
    sheet = sheet_bytes(sheet_rows_for([*prompt_numbers, *extra_numbers]))
    (env.sheets / f"sheet_{session_id}.csv").write_bytes(sheet)
    _write_csv(d / "takes.csv", TAKES_COLUMNS, rows)
    _write_csv(
        d / "planned_prompts.csv",
        ["order", "prompt_id"],
        [
            {"order": str(i), "prompt_id": f"p{n:05d}"}
            for i, n in enumerate([*prompt_numbers, *extra_numbers], 1)
        ],
    )
    meta = {
        "session_id": session_id,
        "status": status,
        "start": "2026-12-01T10:00:00+08:00",
        "end": None if status == "open" else "2026-12-01T10:20:00+08:00",
        "resumes": [],
        "closed_early": False,
        "environment": "quiet-room",
        "device": "macbook_pro_builtin",
        "track_settings": {"label": "MacBook Pro Microphone"},
        "sample_rate": sample_rate_in_json,
        "thresholds": {},
        "sheet_sha256": hashlib.sha256(sheet).hexdigest(),
    }
    (d / "session.json").write_text(json.dumps(meta, indent=2) + "\n")


class Env:
    """Paths of one fixture dataset, and the two subcommands."""

    def __init__(self, root: Path) -> None:
        self.audio = root / "audio"
        self.sheets = root / "sheets"
        self.results = root / "results"
        self.manifest = root / "manifest.csv"
        self.prompts = root / "prompts.csv"
        self.audio.mkdir()
        self.sheets.mkdir()
        # A lock file in the audio root is not a session (T5); build must skip it.
        (self.audio / ".recorder.lock").write_text("")
        # The prompt list is not an input of build any more; it stays here so a test can edit it.
        _write_csv(self.prompts, PROMPT_COLUMNS, _prompt_rows())

    def build(self, *extra: str) -> int:
        return main(
            [
                "build",
                "--audio_root",
                str(self.audio),
                "--sheets_dir",
                str(self.sheets),
                "--out_manifest",
                str(self.manifest),
                "--results_dir",
                str(self.results),
                *extra,
            ]
        )

    def check(self, *extra: str) -> int:
        return main(
            ["check", "--manifest", str(self.manifest), "--audio_root", str(self.audio), *extra]
        )

    def rows(self) -> list[dict[str, str]]:
        return mf.read_manifest(self.manifest)[1]

    @property
    def frozen(self) -> Path:
        return self.results / "test_set_v2_frozen.csv"

    @property
    def assignment(self) -> Path:
        return self.results / "split_assignment.json"

    def sheet(self, session_id: str) -> Path:
        return self.sheets / f"sheet_{session_id}.csv"

    def point_session_at(self, session_id: str, sheet: bytes) -> None:
        """Replace a session's sheet and update ``sheet_sha256``: the sheet the author read."""
        self.sheet(session_id).write_bytes(sheet)
        meta_path = self.audio / session_id / "session.json"
        meta = json.loads(meta_path.read_text())
        meta["sheet_sha256"] = hashlib.sha256(sheet).hexdigest()
        meta_path.write_text(json.dumps(meta))

    def state(self) -> dict[str, bytes]:
        """Bytes of every output file that exists, to compare before and after a refusal."""
        paths = [self.manifest, *sorted(self.results.glob("*"))] if self.results.exists() else []
        if not self.results.exists() and self.manifest.exists():
            paths = [self.manifest]
        return {str(p): p.read_bytes() for p in paths}


@pytest.fixture
def env(tmp_path: Path) -> Env:
    e = Env(tmp_path)
    for i, sid in enumerate(SESSION_IDS):
        make_session(e, sid, [2 * i + 1, 2 * i + 2])
    return e


# ---- Acceptance items ---------------------------------------------------------------------


def test_build_writes_ten_rows_and_a_three_one_one_assignment(env: Env) -> None:
    assert env.build() == 0
    rows = env.rows()
    assert len(rows) == 10
    assert mf.read_manifest(env.manifest)[0] == mf.MANIFEST_COLUMNS
    assignment = json.loads((env.results / "split_assignment.json").read_text())
    assert sorted(assignment) == SESSION_IDS
    counts = {s: list(assignment.values()).count(s) for s in ("train", "val", "test")}
    assert counts == {"train": 3, "val": 1, "test": 1}
    # The rule itself: sorted by sha256 of the id, the first three train, then val, last test.
    # Literals worked out with hashlib, independently of the module's own sort key:
    # sha256 prefixes 0b20120b, 1178375c, 5641b37a, da27a202, fb72d08b.
    assert assignment == {
        "20261201-110000": "train",
        "20261205-150000": "train",
        "20261204-140000": "train",
        "20261202-120000": "val",
        "20261203-130000": "test",
    }
    # The v1 constants and the added columns of the first row.
    row = rows[0]
    assert (row["dataset_version"], row["source"], row["recording_device"]) == (
        "v2",
        "s3_recording",
        "macbook_pro_builtin",
    )
    assert row["timestamp_ms"] == "1700000000000"
    assert row["audio_relpath"] == f"{row['session_id']}/{row['file_name']}"
    assert Path(row["audio_path_resolved"]) == (env.audio / row["audio_relpath"]).resolve()
    assert row["word_bucket"] == mf.word_bucket(int(row["word_count_v2"]))
    assert row["duration_bin"] == "(1.0, 3]"
    frozen = env.frozen.read_text().splitlines()
    assert frozen[0] == "file_name,audio_sha256"
    assert len(frozen) == 3  # header and the one test session's two clips


def test_check_frozen_exits_0_with_every_report_key(env: Env, tmp_path: Path) -> None:
    assert env.build() == 0
    report = tmp_path / "check_report.json"
    assert env.check("--frozen", str(env.frozen), "--report_out", str(report)) == 0
    data = json.loads(report.read_text())
    assert set(data) == {
        "exit_code",
        "manifest_sha256",
        "rows_checked",
        "missing",
        "mismatched",
        "rows_per_split",
        "frozen_test_matches",
    }
    summary = json.loads((env.results / "dataset_v2_summary.json").read_text())
    assert data["exit_code"] == 0
    assert data["frozen_test_matches"] is True
    assert data["manifest_sha256"] == summary["manifest_sha256"]
    assert (data["rows_checked"], data["missing"], data["mismatched"]) == (10, 0, 0)
    assert data["rows_per_split"] == {"train": 6, "val": 2, "test": 2}


def test_check_without_frozen_reports_null(env: Env, tmp_path: Path) -> None:
    assert env.build() == 0
    report = tmp_path / "r.json"
    assert env.check("--report_out", str(report)) == 0
    assert json.loads(report.read_text())["frozen_test_matches"] is None


def test_sixth_session_goes_to_train_and_frozen_list_is_unchanged(env: Env) -> None:
    assert env.build() == 0
    frozen_before = env.frozen.read_bytes()
    make_session(env, SIXTH, [11, 12])
    assert env.build() == 0
    rows = env.rows()
    assert len(rows) == 12
    assert {r["split"] for r in rows if r["session_id"] == SIXTH} == {"train"}
    assert env.frozen.read_bytes() == frozen_before
    assert env.check("--frozen", str(env.frozen)) == 0


def test_changed_wav_byte_in_test_set_fails_check_with_one_mismatch(
    env: Env, tmp_path: Path
) -> None:
    assert env.build() == 0
    test_row = next(r for r in env.rows() if r["split"] == "test")
    wav = env.audio / test_row["audio_relpath"]
    data = bytearray(wav.read_bytes())
    data[-1] ^= 0x01  # inside the sample data, so the file still reads as audio
    wav.write_bytes(bytes(data))
    report = tmp_path / "r.json"
    assert env.check("--report_out", str(report)) == 1
    out = json.loads(report.read_text())
    assert (out["exit_code"], out["mismatched"], out["missing"]) == (1, 1, 0)


def test_changed_transcript_character_fails_check(env: Env) -> None:
    assert env.build() == 0
    assert env.check() == 0
    columns, rows = mf.read_manifest(env.manifest)
    original = rows[0]["transcript_raw"]
    rows[0]["transcript_raw"] = "Z" + original[1:]  # one character, still has words
    assert rows[0]["transcript_raw"] != original
    mf.write_csv(env.manifest, columns, rows)
    assert env.check() == 1


def test_no_results_file_holds_text_or_text_hashes(env: Env, tmp_path: Path) -> None:
    assert env.build() == 0
    assert env.check("--frozen", str(env.frozen), "--report_out", str(env.results / "c.json")) == 0
    rows = env.rows()
    forbidden = ["transcript_raw", "transcript_sha256", "pair_sha256", *TEXTS]
    forbidden += [r["transcript_sha256"] for r in rows] + [r["pair_sha256"] for r in rows]
    # Also every longer word of the prompts, so a text split over lines or cells is still caught.
    forbidden += sorted({w for t in TEXTS for w in re.findall(r"[A-Za-z]{6,}", t)})
    files = sorted(env.results.iterdir())
    assert len(files) == 5  # assignment, frozen list, summary, report, check report
    for f in files:
        content = f.read_text().lower()
        for bad in forbidden:
            assert bad.lower() not in content, f"{f.name} holds {bad[:12]!r}"
    summary = json.loads((env.results / "dataset_v2_summary.json").read_text())
    assert set(summary) == {
        "manifest_sha256",
        "total_rows",
        "total_minutes",
        "rows_per_split",
        "minutes_per_split",
        "rows_per_split_bucket",
        "rows_per_layer",
        "sessions_per_split",
        "excluded_rows",
    }
    assert summary["total_rows"] == 10
    for split in ("train", "val", "test"):
        assert list(summary["rows_per_split_bucket"][split]) == list(mf.WORD_BUCKETS)
    assert sum(summary["rows_per_layer"].values()) == 10


def test_manifest_path_git_would_track_exits_1(env: Env, tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    (repo / ".gitignore").write_text("out/\n")
    env.manifest = repo / "manifest.csv"
    assert env.build() == 1
    assert not env.manifest.exists()
    assert not env.results.exists()
    # Under the ignored out/ the same build is allowed.
    env.manifest = repo / "out" / "manifest.csv"
    assert env.build() == 0


def test_open_session_makes_build_exit_1_and_writes_nothing(env: Env) -> None:
    make_session(env, SIXTH, [11, 12], status="open")
    assert env.build() == 1
    assert not env.manifest.exists()
    assert not env.results.exists()


# ---- readings the Acceptance list does not cover, pinned so a change is deliberate ---------


def test_only_keep_takes_become_rows(tmp_path: Path) -> None:
    e = Env(tmp_path)
    for i, sid in enumerate(SESSION_IDS):
        extra = ("rerecord", "skip", "interrupted") if i == 0 else ()
        make_session(e, sid, [2 * i + 1, 2 * i + 2], extra_decisions=extra)
    assert e.build() == 0
    assert len(e.rows()) == 10
    assert not {"p00014", "p00013", "p00012"} & {r["prompt_id"] for r in e.rows()}


def test_first_batch_must_match_the_session_count_without_an_assignment(env: Env) -> None:
    assert env.build("--first_batch", "2,1,1") == 1
    assert not (env.results / "split_assignment.json").exists()
    assert env.build("--first_batch", "0,4,1") == 1


def test_existing_assignment_with_a_missing_session_exits_1(env: Env) -> None:
    assert env.build() == 0
    assignment = json.loads((env.results / "split_assignment.json").read_text())
    test_id = next(s for s, v in assignment.items() if v == "test")
    (env.audio / test_id / "session.json").unlink()
    assert env.build() == 1


def test_a_prompt_kept_in_two_sessions_exits_1(env: Env) -> None:
    make_session(env, SIXTH, [1, 12])  # p00001 is already kept in the first session
    assert env.build() == 1
    assert not env.results.exists()


def test_changed_frozen_list_exits_1_on_check_and_on_rebuild(env: Env) -> None:
    assert env.build() == 0
    lines = env.frozen.read_text().splitlines()
    env.frozen.write_text("\n".join(lines[:-1]) + "\n")  # drop one test clip
    assert env.check("--frozen", str(env.frozen)) == 1
    assert env.build() == 1


def _edit_manifest(env: Env, edit: Callable[[list[dict[str, str]]], None]) -> None:
    columns, rows = mf.read_manifest(env.manifest)
    edit(rows)
    mf.write_csv(env.manifest, columns, rows)


def _over_30s(rows: list[dict[str, str]]) -> None:
    rows[0]["duration_sec"] = "30.5"


def _unknown_split(rows: list[dict[str, str]]) -> None:
    rows[0]["split"] = "holdout"


def _duplicate_prompt_id(rows: list[dict[str, str]]) -> None:
    rows[1]["prompt_id"] = rows[0]["prompt_id"]


def _duplicate_file_name(rows: list[dict[str, str]]) -> None:
    rows[1]["file_name"] = rows[0]["file_name"]


def _session_in_two_splits(rows: list[dict[str, str]]) -> None:
    # Rows 0 and 1 are one session; move only row 0 to a split it is not in.
    rows[0]["split"] = "test" if rows[0]["split"] != "test" else "train"


def _no_words(rows: list[dict[str, str]]) -> None:
    # "..." has no tokens after textnorm_v2. The hashes are recomputed so that only the
    # no-words rule can fire.
    text = "..."
    t_sha = mf.compute_transcript_sha256(text)
    rows[0]["transcript_raw"] = text
    rows[0]["transcript_sha256"] = t_sha
    rows[0]["pair_sha256"] = mf.compute_pair_sha256(rows[0]["audio_sha256"], t_sha)


@pytest.mark.parametrize(
    "edit",
    [
        _over_30s,
        _unknown_split,
        _duplicate_prompt_id,
        _duplicate_file_name,
        _session_in_two_splits,
        _no_words,
    ],
)
def test_check_exits_1_for_each_remaining_row_rule(
    env: Env, edit: Callable[[list[dict[str, str]]], None]
) -> None:
    assert env.build() == 0
    assert env.check() == 0
    _edit_manifest(env, edit)
    assert env.check() == 1


@pytest.mark.parametrize("change", ["drop", "add"])
def test_check_exits_1_for_a_missing_or_unknown_column(env: Env, change: str) -> None:
    assert env.build() == 0
    columns, rows = mf.read_manifest(env.manifest)
    if change == "drop":
        columns = [c for c in columns if c != "word_bucket"]
    else:
        columns = [*columns, "extra"]
        for r in rows:
            r["extra"] = "x"
    mf.write_csv(env.manifest, columns, [{c: r.get(c, "") for c in columns} for r in rows])
    assert env.check() == 1


def test_manifest_loads_through_the_training_loader(env: Env) -> None:
    pytest.importorskip("fine_tuning.data")
    from fine_tuning.data import load_manifest

    assert env.build() == 0
    val = load_manifest(env.manifest, "val")
    assert len(val) == 2
    assert all(Path(p).is_file() and Path(p).is_absolute() for p in val["audio_path_resolved"])


def test_manifest_localizes_with_the_s3_m0_tool(env: Env, tmp_path: Path) -> None:
    from dataset_versioning.localize import main as localize

    assert env.build() == 0
    summary = json.loads((env.results / "dataset_v2_summary.json").read_text())
    out = tmp_path / "local.csv"
    argv = [
        "--manifest",
        str(env.manifest),
        "--audio_dir",
        str(env.audio),
        "--out",
        str(out),
        "--expect_manifest_sha256",
        summary["manifest_sha256"],
    ]
    assert localize(argv) == 0
    assert len(mf.read_manifest(out)[1]) == 10


@pytest.mark.parametrize("command", ["build", "check"])
def test_help_exits_0(command: str) -> None:
    with pytest.raises(SystemExit) as info:
        main([command, "--help"])
    assert info.value.code == 0


# ---- sheets, the author decision of 2026-12-07 ---------------------------------------------


def _change_one_character(data: bytes, text: str) -> bytes:
    """The sheet bytes with the first character of ``text`` replaced by another letter."""
    old = text.encode()
    new = (b"Z" if old[:1] != b"Z" else b"Y") + old[1:]
    assert old in data
    return data.replace(old, new, 1)


def _test_session(env: Env) -> str:
    return next(s for s, v in json.loads(env.assignment.read_text()).items() if v == "test")


def test_rebuild_after_a_prompt_list_edit_gives_the_same_manifest(env: Env) -> None:
    assert env.build() == 0
    before = env.state()
    test_text = next(r["transcript_raw"] for r in env.rows() if r["split"] == "test")
    rows = _prompt_rows()
    for row in rows:
        if row["text"] == test_text:
            row["text"] = "Z" + row["text"][1:]
    _write_csv(env.prompts, PROMPT_COLUMNS, rows)
    assert env.build() == 0
    assert env.state() == before


def test_rebuild_after_a_sheet_edit_exits_1_and_changes_nothing(env: Env) -> None:
    assert env.build() == 0
    before = env.state()
    session = _test_session(env)
    row = next(r for r in env.rows() if r["session_id"] == session)
    # The sheet is edited in place and session.json is left alone: its sha256 no longer fits.
    env.sheet(session).write_bytes(
        _change_one_character(env.sheet(session).read_bytes(), row["transcript_raw"])
    )
    assert env.build() == 1
    assert env.state() == before


def test_no_matching_sheet_exits_1_and_writes_nothing(env: Env) -> None:
    env.sheet(SESSION_IDS[0]).unlink()
    assert env.build() == 1
    assert not env.manifest.exists()
    assert not env.results.exists()


def test_transcript_comes_from_the_sheet_the_session_was_read_from(env: Env) -> None:
    assert env.build() == 0
    row = env.rows()[0]
    with open(env.sheet(row["session_id"]), newline="") as f:
        sheet_text = next(
            r["text"] for r in csv.DictReader(f) if r["prompt_id"] == row["prompt_id"]
        )
    assert row["transcript_raw"] == sheet_text


def test_sheet_with_a_byte_order_mark_is_read(env: Env) -> None:
    session = SESSION_IDS[0]
    env.point_session_at(session, b"\xef\xbb\xbf" + env.sheet(session).read_bytes())
    assert env.build() == 0


def _replace_in_sheet(env: Env, old: str, new: str) -> None:
    session = SESSION_IDS[0]
    data = env.sheet(session).read_bytes()
    assert old.encode() in data
    env.point_session_at(session, data.replace(old.encode(), new.encode()))


def test_sheet_row_with_too_few_cells_exits_1(env: Env) -> None:
    session = SESSION_IDS[0]
    env.point_session_at(session, env.sheet(session).read_bytes() + b"3,p00099\n")
    assert env.build() == 1


def test_sheet_row_with_too_many_cells_exits_1(env: Env) -> None:
    session = SESSION_IDS[0]
    env.point_session_at(session, env.sheet(session).read_bytes() + b"3,p00099,word,w1_3,extra\n")
    assert env.build() == 1


def test_sheet_layer_outside_the_five_exits_1(env: Env) -> None:
    _replace_in_sheet(env, ",w1_3\n", ",SECRET-LAYER\n")
    assert env.build() == 1
    assert not env.results.exists()


def test_sheet_layer_that_does_not_fit_the_word_count_exits_1(env: Env) -> None:
    _replace_in_sheet(env, ",w1_3\n", ",w13_plus\n")
    assert env.build() == 1


def test_sheet_passage_under_13_words_exits_1(env: Env) -> None:
    _replace_in_sheet(env, ",w1_3\n", ",passage\n")
    assert env.build() == 1


# ---- assignment and frozen list ------------------------------------------------------------


def test_assignment_without_frozen_list_exits_1_and_writes_no_frozen_list(env: Env) -> None:
    assert env.build() == 0
    env.frozen.unlink()
    assert env.build() == 1
    assert not env.frozen.exists()


def test_frozen_list_without_assignment_exits_1(env: Env) -> None:
    assert env.build() == 0
    env.assignment.unlink()
    frozen = env.frozen.read_bytes()
    assert env.build() == 1
    assert env.frozen.read_bytes() == frozen
    assert not env.assignment.exists()


def _assignment_with(env: Env, edit: Callable[[dict[str, str]], None]) -> None:
    data = json.loads(env.assignment.read_text())
    edit(data)
    env.assignment.write_text(json.dumps(data))


def test_assignment_without_a_val_session_exits_1(env: Env) -> None:
    assert env.build() == 0
    _assignment_with(env, lambda d: d.update({"20261202-120000": "train"}))
    before = env.state()
    assert env.build() == 1
    assert env.state() == before


def test_assignment_without_a_test_session_exits_1(env: Env) -> None:
    assert env.build() == 0
    _assignment_with(env, lambda d: d.update({"20261203-130000": "val"}))
    assert env.build() == 1


@pytest.mark.parametrize("decisions", [("rerecord",), ("rerecord", "skip")])
def test_assignment_naming_a_session_with_no_kept_take_exits_1(
    env: Env, decisions: tuple[str, ...]
) -> None:
    assert env.build() == 0
    # A train session that kept nothing has no rows, so the assignment may not name it.
    make_session(env, SIXTH, [], extra_decisions=decisions)
    _assignment_with(env, lambda d: d.update({SIXTH: "train"}))
    assert env.build() == 1


def test_assignment_naming_a_train_session_that_is_gone_exits_1(env: Env) -> None:
    assert env.build() == 0
    _assignment_with(env, lambda d: d.update({"20990101-000000": "train"}))
    assert env.build() == 1


def test_session_with_no_kept_take_is_not_counted_without_an_assignment(env: Env) -> None:
    make_session(env, SIXTH, [], extra_decisions=("rerecord",))
    assert env.build() == 0  # five sessions have kept takes; the empty one is not counted
    assert SIXTH not in json.loads(env.assignment.read_text())


def test_failed_rebuild_leaves_manifest_and_frozen_list_byte_identical(env: Env) -> None:
    assert env.build() == 0
    before = env.state()
    make_session(env, SIXTH, [11, 12])
    # The new session's sheet is damaged after recording: a layer outside the five.
    sheet = env.sheet(SIXTH).read_bytes()
    env.point_session_at(SIXTH, sheet.replace(b",w", b",x", 1))
    assert env.build() == 1
    assert env.state() == before


def test_rebuild_that_would_change_a_built_row_exits_1(env: Env) -> None:
    assert env.build() == 0
    columns, rows = mf.read_manifest(env.manifest)
    rows[0]["transcript_sha256"] = "0" * 64
    mf.write_csv(env.manifest, columns, rows)
    before = env.state()
    assert env.build() == 1
    assert env.state() == before


def test_rebuild_that_would_drop_a_built_row_exits_1(env: Env) -> None:
    assert env.build() == 0
    columns, rows = mf.read_manifest(env.manifest)
    ghost = dict(rows[0])
    ghost["file_name"] = "gone.wav"
    mf.write_csv(env.manifest, columns, [*rows, ghost])
    before = env.state()
    assert env.build() == 1
    assert env.state() == before


def test_results_dir_that_cannot_be_written_exits_1_without_a_temp_file(env: Env) -> None:
    env.results.write_text("a file, not a directory")
    assert env.build() == 1
    # Everything is staged before anything is renamed, so nothing of the build exists.
    assert not env.manifest.exists()
    assert not env.manifest.with_name("manifest.csv.tmp").exists()
    assert env.results.read_text() == "a file, not a directory"


# ---- build reads the session files defensively ---------------------------------------------


def _edit_takes(env: Env, session: str, edit: Callable[[str], str]) -> None:
    path = env.audio / session / "takes.csv"
    path.write_text(edit(path.read_text()))


def test_empty_start_ms_exits_1_cleanly(env: Env) -> None:
    _edit_takes(env, SESSION_IDS[0], lambda t: t.replace("1700000010000", "", 1))
    assert env.build() == 1


def test_short_takes_row_exits_1_cleanly(env: Env) -> None:
    _edit_takes(env, SESSION_IDS[0], lambda t: t + "p00001,3\n")
    assert env.build() == 1


def test_session_json_with_another_session_id_exits_1(env: Env) -> None:
    path = env.audio / SESSION_IDS[0] / "session.json"
    meta = json.loads(path.read_text())
    meta["session_id"] = "20990101-000000"
    path.write_text(json.dumps(meta))
    assert env.build() == 1


def test_sample_rate_in_session_json_differing_from_the_wav_exits_1(tmp_path: Path) -> None:
    e = Env(tmp_path)
    for i, sid in enumerate(SESSION_IDS):
        rate = 44100 if i == 0 else synth.SAMPLE_RATE
        make_session(e, sid, [2 * i + 1, 2 * i + 2], sample_rate_in_json=rate)
    assert e.build() == 1


def test_two_clips_with_the_same_audio_exit_1(tmp_path: Path) -> None:
    e = Env(tmp_path)
    for i, sid in enumerate(SESSION_IDS):
        make_session(e, sid, [2 * i + 1, 2 * i + 2], same_audio=(i == 0))
    assert e.build() == 1


def test_transcript_that_pandas_reads_as_missing_exits_1(env: Env) -> None:
    session = SESSION_IDS[0]
    sheet = env.sheet(session).read_bytes().replace(b"Quartz!", b"None")
    env.point_session_at(session, sheet)
    assert env.build() == 1
    assert not env.results.exists()


def test_the_na_set_is_pandas_own() -> None:
    assert {"NA", "None", "null", "nan", "N/A"} <= mf.NA_VALUES


# ---- check on damaged manifests ------------------------------------------------------------


def _na_transcript(rows: list[dict[str, str]]) -> None:
    text = "None"
    rows[0]["transcript_raw"] = text
    rows[0]["transcript_sha256"] = mf.compute_transcript_sha256(text)
    rows[0]["pair_sha256"] = mf.compute_pair_sha256(
        rows[0]["audio_sha256"], rows[0]["transcript_sha256"]
    )


def _bad_layer(rows: list[dict[str, str]]) -> None:
    rows[0]["length_layer"] = "SECRET-LAYER"


def _sample_rate_cell(rows: list[dict[str, str]]) -> None:
    rows[0]["sample_rate"] = "44100"


def _same_audio_hash(rows: list[dict[str, str]]) -> None:
    rows[1]["audio_sha256"] = rows[0]["audio_sha256"]


@pytest.mark.parametrize("edit", [_na_transcript, _bad_layer, _sample_rate_cell, _same_audio_hash])
def test_check_exits_1_for_each_new_rule(
    env: Env, edit: Callable[[list[dict[str, str]]], None]
) -> None:
    assert env.build() == 0
    _edit_manifest(env, edit)
    assert env.check() == 1


def test_check_exits_1_for_rows_with_the_wrong_number_of_cells_and_writes_the_report(
    env: Env, tmp_path: Path
) -> None:
    assert env.build() == 0
    lines = env.manifest.read_text().splitlines()
    lines[1] = ",".join(lines[1].split(",")[:5])  # too few cells
    lines[2] = lines[2] + ",extra"  # too many
    env.manifest.write_text("\n".join(lines) + "\n")
    report = tmp_path / "r.json"
    assert env.check("--report_out", str(report)) == 1
    assert json.loads(report.read_text())["exit_code"] == 1


def test_check_replaces_an_old_green_report_on_every_exit(env: Env, tmp_path: Path) -> None:
    assert env.build() == 0
    report = tmp_path / "r.json"
    assert env.check("--report_out", str(report)) == 0
    assert json.loads(report.read_text())["exit_code"] == 0
    env.manifest.unlink()  # unreadable manifest
    assert env.check("--report_out", str(report)) == 1
    assert json.loads(report.read_text())["exit_code"] == 1


def test_check_errors_do_not_echo_cell_values(env: Env, capsys: pytest.CaptureFixture[str]) -> None:
    assert env.build() == 0
    secret = TEXTS[3]
    columns, rows = mf.read_manifest(env.manifest)
    columns = [*columns, secret]  # a header that is text
    for r in rows:
        r[secret] = "x"
    rows[0]["length_layer"] = "SECRET-LAYER"
    mf.write_csv(env.manifest, columns, rows)
    capsys.readouterr()
    assert env.check() == 1
    assert secret not in capsys.readouterr().err
    # With the right columns, the bad layer cell is reported by row number, not echoed.
    columns = [c for c in columns if c != secret]
    mf.write_csv(env.manifest, columns, [{c: r[c] for c in columns} for r in rows])
    assert env.check() == 1
    assert "SECRET-LAYER" not in capsys.readouterr().err


def test_check_exits_1_when_audio_relpath_is_not_session_and_file_name(env: Env) -> None:
    assert env.build() == 0
    row = env.rows()[0]
    other = f"other_{row['file_name']}"
    # A byte-identical copy exists at the new path, so only the relpath rule can fire.
    (env.audio / row["session_id"] / other).write_bytes(
        (env.audio / row["audio_relpath"]).read_bytes()
    )
    _edit_manifest(env, lambda rows: rows[0].update(audio_relpath=f"{row['session_id']}/{other}"))
    assert env.check() == 1


def test_temp_manifest_path_that_vcs_would_track_exits_1_and_writes_nothing(
    env: Env, tmp_path: Path
) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    # The ignore rule names the manifest, not its ".tmp" sibling, which holds the same text.
    (repo / ".gitignore").write_text("manifest.csv\n")
    env.manifest = repo / "manifest.csv"
    assert env.build() == 1
    assert sorted(p.name for p in repo.iterdir() if p.name != ".git") == [".gitignore"]
    assert not env.results.exists()


def test_staged_files_are_gone_after_a_successful_build(env: Env) -> None:
    assert env.build() == 0
    assert not list(env.results.glob("*.tmp"))
    assert not env.manifest.with_name("manifest.csv.tmp").exists()


def test_new_sheet_file_repointed_in_session_json_cannot_rewrite_a_built_manifest(
    env: Env,
) -> None:
    """A corrected copy of the sheet, session.json repointed to it, then a rebuild.

    This is the way a built transcript could really change.
    """
    assert env.build() == 0
    before = env.state()
    session = _test_session(env)
    row = next(r for r in env.rows() if r["session_id"] == session)
    edited = _change_one_character(env.sheet(session).read_bytes(), row["transcript_raw"])
    (env.sheets / "sheet_corrected.csv").write_bytes(edited)
    meta_path = env.audio / session / "session.json"
    meta = json.loads(meta_path.read_text())
    meta["sheet_sha256"] = hashlib.sha256(edited).hexdigest()
    meta_path.write_text(json.dumps(meta))
    assert env.build() == 1
    assert env.state() == before


# ---- T14: the exclusion list -----------------------------------------------------------------


def _exclude(env: Env, *pairs: tuple[str, str], reason: str = "swap") -> None:
    """Write ``excluded_takes.csv`` in the results dir with the given (session, prompt) rows."""
    env.results.mkdir(exist_ok=True)
    _write_csv(
        env.results / "excluded_takes.csv",
        ["session_id", "prompt_id", "reason", "decided"],
        [
            {"session_id": s, "prompt_id": p, "reason": reason, "decided": "2026-12-10"}
            for s, p in pairs
        ],
    )


def _train_take(env: Env) -> tuple[str, str]:
    """A (session, prompt) of a train session, from the assignment the fixtures always get."""
    split = mf.assign_splits(SESSION_IDS, (3, 1, 1), None)
    sid = next(s for s in SESSION_IDS if split[s] == "train")
    return sid, f"p{2 * SESSION_IDS.index(sid) + 1:05d}"


def _test_take(env: Env) -> tuple[str, str]:
    split = mf.assign_splits(SESSION_IDS, (3, 1, 1), None)
    sid = next(s for s in SESSION_IDS if split[s] == "test")
    return sid, f"p{2 * SESSION_IDS.index(sid) + 1:05d}"


def test_an_excluded_train_take_is_left_out_and_counted(env: Env) -> None:
    sid, pid = _train_take(env)
    _exclude(env, (sid, pid))
    assert env.build() == 0
    rows = env.rows()
    assert len(rows) == 9
    assert (sid, pid) not in {(r["session_id"], r["prompt_id"]) for r in rows}
    summary = json.loads((env.results / "dataset_v2_summary.json").read_text())
    assert summary["excluded_rows"] == 1
    assert summary["total_rows"] == 9


def test_listing_a_take_that_is_not_kept_exits_1(env: Env) -> None:
    _exclude(env, (SESSION_IDS[0], "p00013"))  # in no session's kept takes
    assert env.build() == 1
    assert not env.manifest.exists()


def test_excluding_a_take_already_in_the_manifest_exits_1(env: Env) -> None:
    assert env.build() == 0
    before = env.state()
    _exclude(env, _train_take(env))
    before[str(env.results / "excluded_takes.csv")] = (
        env.results / "excluded_takes.csv"
    ).read_bytes()
    assert env.build() == 1
    assert env.state() == before


def test_removing_a_train_take_from_the_list_puts_it_back(env: Env) -> None:
    sid, pid = _train_take(env)
    _exclude(env, (sid, pid))
    assert env.build() == 0
    _exclude(env)  # header only: nothing excluded any more
    assert env.build() == 0
    assert (sid, pid) in {(r["session_id"], r["prompt_id"]) for r in env.rows()}
    summary = json.loads((env.results / "dataset_v2_summary.json").read_text())
    assert summary["excluded_rows"] == 0


def test_removing_a_test_take_from_the_list_exits_1_and_keeps_the_frozen_list(env: Env) -> None:
    # Each fixture session keeps two takes, so the test session still has a row without this one.
    _exclude(env, _test_take(env))
    assert env.build() == 0
    frozen = env.frozen.read_bytes()
    _exclude(env)  # try to put the test take back after the freeze
    assert env.build() == 1
    assert env.frozen.read_bytes() == frozen


def test_a_missing_list_after_a_build_that_excluded_exits_1(env: Env) -> None:
    _exclude(env, _train_take(env))
    assert env.build() == 0
    (env.results / "excluded_takes.csv").unlink()
    assert env.build() == 1


def test_an_unknown_reason_exits_1(env: Env) -> None:
    _exclude(env, _train_take(env), reason="sounded_odd")
    assert env.build() == 1
