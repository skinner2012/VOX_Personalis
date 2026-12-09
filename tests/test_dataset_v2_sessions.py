"""Tests for scripts/dataset_v2/sessions.py (S3-M1 T3), ``plan-sessions``.

One test per item of the ticket's Acceptance list. Prompt lists are generated here with invented
text ("alpha 1", ...), so no author text is involved. Fixture sessions are written by hand in
the T5 on-disk format (``session.json`` with ``sheet_sha256`` and ``status``, ``takes.csv`` with a
``decision`` column), without importing the recorder.
"""

import csv
import fcntl
import hashlib
import json
import subprocess
from pathlib import Path

import pytest
from dataset_v2.cli import main
from dataset_v2.prompts import LAYERS

LIST_COLUMNS = [
    "prompt_id",
    "text",
    "kind",
    "length_layer",
    "word_count_v2",
    "flags",
    "sentence_ids",
]
TAKES_COLUMNS = [
    "prompt_id", "take", "start_ms", "duration_s", "elapsed_ms", "gap_ms", "peak", "rms_dbfs",
    "check", "reasons", "decision",
]  # fmt: skip
QUOTA_ONE = "1,1,1,1,1"

Rows = list[dict[str, str]]


def _list(path: Path, per_layer: int) -> Path:
    """Write a prompt list with ``per_layer`` invented prompts in each layer (ids p00001...)."""
    rows = []
    for i, layer in enumerate(LAYERS):
        for j in range(per_layer):
            n = len(rows) + 1
            rows.append(
                {
                    "prompt_id": f"p{n:05d}",
                    "text": f"invented text {i} {j}",
                    "kind": "sentence",
                    "length_layer": layer,
                }
            )
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=LIST_COLUMNS, restval="", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return path


def _plan(tmp_path: Path, *extra: str, list_path: Path | None = None, sheets: Path | None = None):  # type: ignore[no-untyped-def]
    return main(
        [
            "plan-sessions",
            "--prompt_list",
            str(list_path or tmp_path / "list.csv"),
            "--sheets_dir",
            str(sheets or tmp_path / "sheets"),
            "--audio_root",
            str(tmp_path / "audio"),
            *extra,
        ]
    )


def _read(path: Path) -> Rows:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _ids(path: Path) -> list[str]:
    return [r["prompt_id"] for r in _read(path)]


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_sheet(path: Path, rows: Rows) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f, fieldnames=["order", "prompt_id", "text", "length_layer"], lineterminator="\n"
        )
        w.writeheader()
        for order, r in enumerate(rows, start=1):
            w.writerow({"order": order, **r})
    return path


def _session(
    audio: Path, name: str, sheet: Path, status: str, takes: list[tuple[str, str]]
) -> None:
    """A fixture session in the T5 format; ``takes`` is (prompt_id, decision) rows."""
    d = audio / name
    d.mkdir(parents=True)
    (d / "session.json").write_text(
        json.dumps({"session_id": name, "status": status, "sheet_sha256": _sha(sheet)}),
        encoding="utf-8",
    )
    with open(d / "takes.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=TAKES_COLUMNS, restval="", lineterminator="\n")
        w.writeheader()
        for take, (pid, decision) in enumerate(takes, start=1):
            w.writerow({"prompt_id": pid, "take": take, "decision": decision})


def test_two_sheets_share_no_prompt(tmp_path: Path) -> None:
    """`--n 2 --quota 1,1,1,1,1` writes two sheets with no shared prompt_id."""
    _list(tmp_path / "list.csv", 2)
    assert _plan(tmp_path, "--n", "2", "--quota", QUOTA_ONE) == 0
    sheets = sorted((tmp_path / "sheets").iterdir())
    assert [p.name for p in sheets] == ["sheet_001.csv", "sheet_002.csv"]
    first, second = (_ids(p) for p in sheets)
    assert len(first) == len(second) == 5
    assert not set(first) & set(second)
    assert list(_read(sheets[0])[0]) == ["order", "prompt_id", "text", "length_layer"]


def test_later_call_draws_a_disjoint_third_sheet(tmp_path: Path) -> None:
    """A second call with `--n 1` writes a third sheet disjoint from both earlier ones."""
    _list(tmp_path / "list.csv", 3)
    assert _plan(tmp_path, "--n", "2", "--quota", QUOTA_ONE) == 0
    assert _plan(tmp_path, "--n", "1", "--quota", QUOTA_ONE) == 0
    sheets = sorted((tmp_path / "sheets").iterdir())
    assert [p.name for p in sheets] == ["sheet_001.csv", "sheet_002.csv", "sheet_003.csv"]
    earlier = set(_ids(sheets[0])) | set(_ids(sheets[1]))
    assert len(_ids(sheets[2])) == 5
    assert not set(_ids(sheets[2])) & earlier


def test_same_seed_on_fresh_directory_gives_same_sha256(tmp_path: Path) -> None:
    """The same seed on a fresh directory gives byte-identical sheets; another seed differs."""
    _list(tmp_path / "list.csv", 6)
    digests = {}
    for name, seed in (("a", "7"), ("b", "7"), ("c", "8")):
        assert (
            _plan(
                tmp_path, "--n", "2", "--quota", "2,2,2,2,2", "--seed", seed, sheets=tmp_path / name
            )
            == 0
        )
        digests[name] = [_sha(p) for p in sorted((tmp_path / name).iterdir())]
    assert digests["a"] == digests["b"]
    assert digests["a"] != digests["c"]
    # The order is shuffled across layers, not left in blocks of one layer.
    layers = [r["length_layer"] for r in _read(tmp_path / "a" / "sheet_001.csv")]
    assert layers != sorted(layers, key=LAYERS.index)


def test_list_too_small_exits_one_and_writes_nothing(tmp_path: Path) -> None:
    """Two sheets of 2 per layer from a list of 3 per layer: exit 1, no sheets directory files."""
    _list(tmp_path / "list.csv", 3)
    assert _plan(tmp_path, "--n", "2", "--quota", "2,2,2,2,2") == 1
    sheets = tmp_path / "sheets"
    assert not sheets.exists() or not list(sheets.iterdir())


def test_tracked_sheets_directory_exits_one(tmp_path: Path) -> None:
    """A sheets directory git would track exits 1; one under out/ is accepted."""
    repo = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    (repo / ".gitignore").write_text("out/\n")
    lst = _list(tmp_path / "list.csv", 2)
    assert (
        _plan(tmp_path, "--n", "1", "--quota", QUOTA_ONE, list_path=lst, sheets=repo / "sheets")
        == 1
    )
    assert not (repo / "sheets").exists()
    assert (
        _plan(tmp_path, "--n", "1", "--quota", QUOTA_ONE, list_path=lst, sheets=repo / "out" / "s")
        == 0
    )


def _skipped_prompt_setup(tmp_path: Path, session_status: str | None) -> int:
    """The ticket's scenario; returns the exit code of a call drawing 1 of layer w1_3 only.

    Sheet 1 holds every prompt of layer w1_3 (p00001..p00003); sheet 2 holds prompts of the other
    layers. The session of sheet 1 (if any) keeps p00002 and p00003 and skips p00001, so its
    takes.csv names only prompts of its own sheet; sheet 2 has no session.
    """
    tmp_path.mkdir(exist_ok=True)
    _list(tmp_path / "list.csv", 3)
    by_id = {r["prompt_id"]: r for r in _read(tmp_path / "list.csv")}
    pick = lambda *ids: [  # noqa: E731
        {k: by_id[i][k] for k in ("prompt_id", "text", "length_layer")} for i in ids
    ]
    sheets = tmp_path / "sheets"
    sheet1 = _write_sheet(sheets / "sheet_001.csv", pick("p00001", "p00002", "p00003"))
    _write_sheet(sheets / "sheet_002.csv", pick("p00004", "p00005", "p00006"))
    if session_status is not None:
        _session(
            tmp_path / "audio",
            "20261201-100000",
            sheet1,
            session_status,
            [("p00002", "keep"), ("p00003", "keep"), ("p00001", "skip")],
        )
    return _plan(tmp_path, "--n", "1", "--quota", "1,0,0,0,0")


def test_skipped_prompt_of_ended_session_returns_to_pool(tmp_path: Path) -> None:
    """With sheet 1's session ended, the new sheet holds exactly the skipped prompt."""
    assert _skipped_prompt_setup(tmp_path, "ended") == 0
    new = tmp_path / "sheets" / "sheet_003.csv"
    assert _ids(new) == ["p00001"]


def test_skipped_prompt_stays_out_without_session_or_while_open(tmp_path: Path) -> None:
    """The same call exits 1 with no session for sheet 1, and with its session `open`."""
    assert _skipped_prompt_setup(tmp_path / "none", None) == 1
    assert _skipped_prompt_setup(tmp_path / "open", "open") == 1
    for case in ("none", "open"):
        assert not (tmp_path / case / "sheets" / "sheet_003.csv").exists()


def test_kept_prompt_is_never_drawn_again(tmp_path: Path) -> None:
    """A prompt kept in any session is excluded even when its sheet's session has ended."""
    _list(tmp_path / "list.csv", 1)
    rows = _read(tmp_path / "list.csv")
    sheet = _write_sheet(
        tmp_path / "sheets" / "sheet_001.csv",
        [{k: r[k] for k in ("prompt_id", "text", "length_layer")} for r in rows],
    )
    _session(tmp_path / "audio", "20261201-100000", sheet, "ended", [("p00001", "keep")])
    assert _plan(tmp_path, "--n", "1", "--quota", "1,0,0,0,0") == 1


def _open_session_with_deleted_sheet(tmp_path: Path, with_sidecar: bool) -> None:
    """Layer w1_3 (p00001, p00002) is planned in an open session whose sheet file is gone."""
    _list(tmp_path / "list.csv", 2)
    sheet = _write_sheet(
        tmp_path / "keep_sheet.csv",
        [
            {"prompt_id": "p00001", "text": "x", "length_layer": "w1_3"},
            {"prompt_id": "p00002", "text": "x", "length_layer": "w1_3"},
        ],
    )
    _session(tmp_path / "audio", "20261201-100000", sheet, "open", [])
    sheet.unlink()  # the sheets directory no longer holds it
    if with_sidecar:
        planned = tmp_path / "audio" / "20261201-100000" / "planned_prompts.csv"
        planned.write_text("order,prompt_id\n1, p00001 \n2,p00002\n", encoding="utf-8")


def test_open_session_blocks_its_prompts_without_its_sheet_file(tmp_path: Path) -> None:
    """planned_prompts.csv of an open session keeps its prompts out, sheet file or not."""
    _open_session_with_deleted_sheet(tmp_path, with_sidecar=True)
    assert _plan(tmp_path, "--n", "1", "--quota", "1,0,0,0,0") == 1
    assert _plan(tmp_path, "--n", "1", "--quota", "0,1,0,0,0") == 0  # other layers stay free


def test_open_session_without_planned_prompts_exits_one(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """An open session lacking planned_prompts.csv stops planning with a clear message."""
    _open_session_with_deleted_sheet(tmp_path, with_sidecar=False)
    assert _plan(tmp_path, "--n", "1", "--quota", "0,1,0,0,0") == 1
    assert "planned_prompts.csv" in capsys.readouterr().err


def test_duplicate_prompt_id_in_list_exits_one(tmp_path: Path) -> None:
    """A repeated prompt_id in the list exits 1 before any write."""
    lst = _list(tmp_path / "list.csv", 2)
    with open(lst, "a", encoding="utf-8") as f:
        f.write("p00001,again,sentence,w1_3,1,,\n")
    assert _plan(tmp_path, "--n", "1", "--quota", QUOTA_ONE) == 1
    assert not (tmp_path / "sheets").exists()


def test_malformed_rows_exit_one_with_a_message(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A short list row and a takes.csv without prompt_id give one-line errors, no traceback."""
    lst = _list(tmp_path / "list.csv", 2)
    with open(lst, "a", encoding="utf-8") as f:
        f.write("p00099,short\n")
    assert _plan(tmp_path, "--n", "1", "--quota", QUOTA_ONE) == 1
    assert "fewer cells" in capsys.readouterr().err

    _list(lst, 2)
    d = tmp_path / "audio" / "20261201-100000"
    d.mkdir(parents=True)
    (d / "takes.csv").write_text("take,decision\n1,keep\n", encoding="utf-8")
    assert _plan(tmp_path, "--n", "1", "--quota", QUOTA_ONE) == 1
    err = capsys.readouterr().err
    assert "lacks columns: prompt_id" in err
    assert "Traceback" not in err


def test_ids_are_stripped_when_read(tmp_path: Path) -> None:
    """Whitespace around a prompt_id in takes.csv does not hide a kept prompt."""
    _list(tmp_path / "list.csv", 1)
    d = tmp_path / "audio" / "20261201-100000"
    d.mkdir(parents=True)
    (d / "takes.csv").write_text("prompt_id,take,decision\n p00001 ,1,keep\n", encoding="utf-8")
    assert _plan(tmp_path, "--n", "1", "--quota", "1,0,0,0,0") == 1


def test_held_recorder_lock_exits_one(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """While another process holds .recorder.lock, plan-sessions exits 1 and writes nothing."""
    _list(tmp_path / "list.csv", 2)
    audio = tmp_path / "audio"
    audio.mkdir()
    with open(audio / ".recorder.lock", "a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        assert _plan(tmp_path, "--n", "1", "--quota", QUOTA_ONE) == 1
        assert "recorder or another plan-sessions" in capsys.readouterr().err
        assert not (tmp_path / "sheets").exists()
    assert _plan(tmp_path, "--n", "1", "--quota", QUOTA_ONE) == 0  # released: it plans again


def _excluded_prompt_setup(tmp_path: Path, with_list: bool) -> int:
    """p00001 kept in an ended session; with ``with_list`` its take is on the exclusion list."""
    _list(tmp_path / "list.csv", 1)
    rows = _read(tmp_path / "list.csv")
    sheet = _write_sheet(
        tmp_path / "sheets" / "sheet_001.csv",
        [{k: r[k] for k in ("prompt_id", "text", "length_layer")} for r in rows],
    )
    _session(tmp_path / "audio", "20261201-100000", sheet, "ended", [("p00001", "keep")])
    results = tmp_path / "results"
    results.mkdir()
    with open(results / "excluded_takes.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["session_id", "prompt_id", "reason", "decided"])
        if with_list:
            w.writerow(["20261201-100000", "p00001", "swap", "2026-12-10"])
    return int(_plan(tmp_path, "--n", "1", "--quota", "1,0,0,0,0", "--results_dir", str(results)))


def test_an_excluded_take_returns_its_prompt_to_the_pool(tmp_path: Path) -> None:
    assert _excluded_prompt_setup(tmp_path, with_list=True) == 0
    assert _ids(tmp_path / "sheets" / "sheet_002.csv") == ["p00001"]


def test_without_results_dir_an_excluded_prompt_stays_out(tmp_path: Path) -> None:
    assert _excluded_prompt_setup(tmp_path, with_list=True) == 0
    (tmp_path / "sheets" / "sheet_002.csv").unlink()
    assert _plan(tmp_path, "--n", "1", "--quota", "1,0,0,0,0") == 1


def test_an_empty_exclusion_list_returns_nothing_to_the_pool(tmp_path: Path) -> None:
    assert _excluded_prompt_setup(tmp_path, with_list=False) == 1
