"""Tests for scripts/dataset_v2/prompts.py and paths.py (S3-M1 T1).

One test per item of the ticket's Acceptance list (rule 9 has one test per sub-case). All text
comes from invented fixtures under tests/fixtures/dataset_v2/; no model, no author audio. A
throwaway git repository in a temp dir (with `out/` ignored) stands in for "a path git would
track" vs "under out/", so nothing is left in this repository.
"""

import csv
import json
import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest
from dataset_v2.cli import main

FIXTURES = Path(__file__).parent / "fixtures" / "dataset_v2"
EXPORT = FIXTURES / "export"
FINAL_LIST = FIXTURES / "final_list.csv"
QUOTA_ONE = "1,1,1,1,1"
NO_QUOTA = "0,0,0,0,0"
COLUMNS = ["prompt_id", "text", "kind", "length_layer", "word_count_v2", "flags", "sentence_ids"]

Rows = list[dict[str, str]]


def _read(path: Path) -> Rows:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _write(path: Path, rows: Rows) -> Path:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return path


def _check(path: Path, *extra: str, quota: str = QUOTA_ONE) -> int:
    return main(["prompts-check", "--prompt_list", str(path), "--quota", quota, *extra])


def _mutated(tmp_path: Path, mutate: Callable[[Rows], None]) -> Path:
    """Copy the fixture final list, let ``mutate`` change its rows, write it to tmp_path."""
    rows = _read(FINAL_LIST)
    mutate(rows)
    return _write(tmp_path / "list.csv", rows)


def _violations(
    capsys: pytest.CaptureFixture[str], path: Path, *extra: str, quota: str = NO_QUOTA
) -> list[str]:
    """Run prompts-check with the quota off and return its stderr lines.

    Quota 0 keeps the layer-quota rule from firing when a test empties a layer, so each rule
    test sees exactly its own violation and fails if that rule is removed.
    """
    capsys.readouterr()
    code = _check(path, *extra, quota=quota)
    lines = capsys.readouterr().err.splitlines()
    assert code == (1 if lines else 0)
    return lines


def test_extract_matches_expected_csv(tmp_path: Path) -> None:
    """prompts-extract output equals the expected CSV byte for byte."""
    out = tmp_path / "cands.csv"
    assert main(["prompts-extract", "--export_dir", str(EXPORT), "--out_csv", str(out)]) == 0
    expected = (FIXTURES / "expected_candidates.csv").read_text(encoding="utf-8")
    assert out.read_text(encoding="utf-8") == expected


def test_extract_existing_list_continues_numbering_and_skips_repeats(tmp_path: Path) -> None:
    """New candidates start after the list's highest id; known sentences are not output again."""
    out = tmp_path / "cands.csv"
    argv = ["prompts-extract", "--export_dir", str(EXPORT), "--out_csv", str(out)]
    assert main([*argv, "--existing_list", str(FINAL_LIST)]) == 0
    rows = _read(out)
    known_texts = {r["text"] for r in _read(FINAL_LIST)}
    assert not known_texts & {r["text"] for r in rows}  # repeated sentences are gone
    assert rows[0]["prompt_id"] == "p00043"  # the list's highest is p00042
    assert [r["prompt_id"] for r in rows] == [f"p{n:05d}" for n in range(43, 43 + len(rows))]
    # The passage "old shed" + "I will fix it" takes its first sentence id from the list.
    passage = next(r for r in rows if r["kind"] == "passage" and "old shed" in r["text"])
    new_sentence = next(r for r in rows if r["text"] == "I will fix it.")
    assert passage["sentence_ids"] == f"p00007;{new_sentence['prompt_id']}"


def test_check_passes_on_fixture_final_list() -> None:
    """prompts-check exits 0 on the fixture final list with --quota 1,1,1,1,1."""
    assert _check(FINAL_LIST) == 0


def test_check_fails_when_a_row_has_a_flag(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Rule 1: a row that still has a flag (a number here)."""

    def mutate(rows: Rows) -> None:
        rows[0].update(text="Call 555 now!", word_count_v2="3", length_layer="w1_3")

    assert _violations(capsys, _mutated(tmp_path, mutate)) == ["p00002: row still has a flag"]


def test_check_fails_on_duplicate_prompt_id(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Rule 2: two rows share a prompt_id."""
    path = _mutated(tmp_path, lambda rows: rows[1].update(prompt_id="p00002"))
    assert _violations(capsys, path) == ["duplicate prompt_id p00002"]


def test_check_fails_on_malformed_prompt_id(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Rule 3: a prompt_id that is not p and five numerals."""
    path = _mutated(tmp_path, lambda rows: rows[0].update(prompt_id="p2"))
    assert _violations(capsys, path) == ["prompt_id 'p2' is not p and five digits"]


def test_check_fails_on_same_normalized_text(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Rule 4: two rows share the same text after normalization (case and punctuation differ)."""

    def mutate(rows: Rows) -> None:
        rows[1].update(text="tomatoes NEED full sun", length_layer="w4_7", word_count_v2="4")

    assert _violations(capsys, _mutated(tmp_path, mutate)) == [
        "same normalized text in p00002, p00006"
    ]


def test_check_fails_on_word_count_zero(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Rule 5, first case: a row with no word left after textnorm_v2."""
    path = _mutated(tmp_path, lambda rows: rows[0].update(text="!!!", word_count_v2="0"))
    assert _violations(capsys, path) == ["p00002: no word left after textnorm_v2"]


def test_check_fails_on_word_count_layer_mismatch(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Rule 5, second case: a word count that does not match the row's layer."""
    path = _mutated(tmp_path, lambda rows: rows[0].update(length_layer="w8_12"))
    assert _violations(capsys, path) == ["p00002: word count 4 does not match layer w8_12"]


def test_check_fails_on_26_word_w13_plus_row(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Rule 6: a row over 25 words, here a 26-word w13_plus row."""
    text = " ".join(["word"] * 26) + "."

    def mutate(rows: Rows) -> None:
        rows[2].update(text=text, word_count_v2="26", length_layer="w13_plus")

    assert _violations(capsys, _mutated(tmp_path, mutate)) == ["p00007: 26 words, over 25"]


def test_check_fails_when_passage_and_its_sentence_are_both_listed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Rule 7: a passage and one of its own sentences both in the list."""
    # The passage's sentence_ids now name p00002, which is a row of the list.
    path = _mutated(tmp_path, lambda rows: rows[4].update(sentence_ids="p00002;p00041"))
    assert _violations(capsys, path) == ["p00042: passage and its sentence p00002 both listed"]


def test_check_fails_when_a_layer_is_below_quota(capsys: pytest.CaptureFixture[str]) -> None:
    """Rule 8: a layer has fewer rows than --quota."""
    assert _violations(capsys, FINAL_LIST, quota="1,1,1,1,2") == [
        "layer passage has 1 rows, quota 2"
    ]


def test_check_fails_when_two_passages_share_a_sentence(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Rule 10: two passage rows have a prompt_id in common in their sentence_ids."""

    def mutate(rows: Rows) -> None:
        # P1 = s40+s41 (fixture row); P2 = s41+s44 shares s41.
        rows.append(
            {
                "prompt_id": "p00043",
                "text": "The river rose above the old stone bridge by morning. Boats stayed home.",
                "kind": "passage",
                "length_layer": "passage",
                "word_count_v2": "13",
                "flags": "",
                "sentence_ids": "p00041;p00044",
            }
        )

    assert _violations(capsys, _mutated(tmp_path, mutate)) == [
        "passages p00042 and p00043 share a sentence (rule 10)"
    ]


def test_check_previous_list_missing_row(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Rule 9a: a row of the previous list is missing from the list."""
    current = _write(tmp_path / "cur.csv", _read(FINAL_LIST)[1:])
    assert _violations(capsys, current, "--previous_list", str(FINAL_LIST)) == [
        "p00002: row of the previous list is missing"
    ]


def test_check_previous_list_changed_text(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Rule 9b: a row of the previous list has changed text."""
    previous = _mutated(tmp_path, lambda rows: rows[0].update(text="Tomatoes need warm sun."))
    assert _violations(capsys, FINAL_LIST, "--previous_list", str(previous)) == [
        "p00002: text changed since the previous list"
    ]


def test_check_previous_list_new_id_below_old_highest(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Rule 9c: a new id that is not above the previous list's highest id."""
    previous = _write(tmp_path / "prev.csv", _read(FINAL_LIST)[:4])  # highest is p00010
    assert _violations(capsys, FINAL_LIST, "--previous_list", str(previous)) == []  # p00042 ok
    rows = _read(FINAL_LIST)
    rows[4]["prompt_id"] = "p00005"  # new id below the old highest
    current = _write(tmp_path / "cur.csv", rows)
    assert _violations(capsys, current, "--previous_list", str(previous)) == [
        "p00005: new id is not above the previous highest p00010"
    ]


def test_check_and_extract_exit_1_on_missing_columns_in_other_lists(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A column missing from --previous_list or --existing_list exits 1 with one message line."""
    bad = tmp_path / "bad.csv"
    bad.write_text("prompt_id\np00001\n")
    assert _violations(capsys, FINAL_LIST, "--previous_list", str(bad)) == [
        "cannot read input: bad.csv lacks columns: text"
    ]
    capsys.readouterr()
    out = tmp_path / "c.csv"
    argv = ["prompts-extract", "--export_dir", str(EXPORT), "--out_csv", str(out)]
    assert main([*argv, "--existing_list", str(bad)]) == 1
    assert capsys.readouterr().err.splitlines() == [
        "cannot read --existing_list: bad.csv lacks columns: text"
    ]


def test_extract_ignores_utf8_bom(tmp_path: Path) -> None:
    """A Markdown export with a BOM gives the same candidates as one without."""
    plain = tmp_path / "plain"
    bom = tmp_path / "bom"
    plain.mkdir()
    bom.mkdir()
    (plain / "n.md").write_text("# Garden plans\n\nTomatoes need full sun.\n", encoding="utf-8")
    (bom / "n.md").write_text("# Garden plans\n\nTomatoes need full sun.\n", encoding="utf-8-sig")
    for d in (plain, bom):
        assert main(["prompts-extract", "--export_dir", str(d), "--out_csv", str(d / "o.csv")]) == 0
    assert (plain / "o.csv").read_bytes() == (bom / "o.csv").read_bytes()
    assert _read(bom / "o.csv")[0]["text"] == "Garden plans"


def test_summary_json_has_exactly_the_four_keys(tmp_path: Path) -> None:
    """--summary_out writes JSON with exactly the four keys of the ticket."""
    summary = tmp_path / "summary.json"
    assert _check(FINAL_LIST, "--summary_out", str(summary)) == 0
    data = json.loads(summary.read_text())
    assert set(data) == {"exit_code", "list_sha256", "rows_per_layer", "flagged_rows"}
    assert data["exit_code"] == 0
    assert sum(data["rows_per_layer"].values()) == 5
    assert isinstance(data["flagged_rows"], int)  # a count, not a list of ids
    assert data["flagged_rows"] == 0


def _git_repo(root: Path) -> Path:
    """A throwaway repository that ignores out/, like this one."""
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    (root / ".gitignore").write_text("out/\n")
    return root


def test_extract_refuses_tracked_path_and_accepts_out(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Exit 1 for an output path git would track; exit 0 for one under out/ (not yet existing)."""
    repo = _git_repo(tmp_path / "repo")
    args = ["prompts-extract", "--export_dir", str(EXPORT), "--out_csv"]
    assert main([*args, str(repo / "cands.csv")]) == 1
    assert not (repo / "cands.csv").exists()
    assert main([*args, str(repo / "out" / "deep" / "cands.csv")]) == 0
    # Relative paths are judged from the current directory, not the repository root.
    monkeypatch.chdir(repo / "out")
    assert main([*args, "rel.csv"]) == 0
    monkeypatch.chdir(repo)
    assert main([*args, "rel.csv"]) == 1
    # Outside any repository: allowed (tmp_path itself is not in a repo).
    assert main([*args, str(tmp_path / "plain" / "cands.csv")]) == 0


def test_cli_check_help_exits_zero() -> None:
    """`prompts-check --help` exits 0."""
    with pytest.raises(SystemExit) as exc:
        main(["prompts-check", "--help"])
    assert exc.value.code == 0


def _extract_texts(tmp_path: Path, export: Path) -> list[dict[str, str]]:
    out = tmp_path / "cands.csv"
    assert main(["prompts-extract", "--export_dir", str(export), "--out_csv", str(out)]) == 0
    return _read(out)


def test_extract_skips_property_block(tmp_path: Path) -> None:
    """A page's Key: value block after the title gives no candidate, non-ASCII values included."""
    rows = _extract_texts(tmp_path, EXPORT)
    joined = "\n".join(r["text"] for r in rows)
    for gone in ("Answer Format", "Category", "Stages", "Status", "簡短說明"):
        assert gone not in joined
    assert "Why do plants lean toward windows?" in joined  # a two-question title still counts


def test_extract_keeps_first_block_that_is_not_all_key_value(tmp_path: Path) -> None:
    """A first block with any line that is not Key: value is kept as text."""
    export = tmp_path / "export"
    export.mkdir()
    (export / "p.md").write_text("# Title\n\nCategory: Garden\nThis line is plain.\n")
    texts = [r["text"] for r in _extract_texts(tmp_path, export)]
    assert "Category: Garden This line is plain." in texts


def test_extract_keeps_prose_paragraph_starting_with_a_label(tmp_path: Path) -> None:
    """A later paragraph starting with `Something: ...` is not mistaken for a property block."""
    texts = [r["text"] for r in _extract_texts(tmp_path, EXPORT)]
    assert "Note on soil: clay holds water for many days." in texts


def test_extract_reads_multi_sentence_list_item_as_paragraph(tmp_path: Path) -> None:
    """A two-sentence list item gives its sentences and a passage, and no whole-item fragment."""
    rows = _extract_texts(tmp_path, EXPORT)
    by_text = {r["text"]: r for r in rows}
    first = "Light: Plants bend toward the brightest light."  # label kept, emphasis removed
    second = "They grow longer on the dark side."
    assert by_text[first]["kind"] == by_text[second]["kind"] == "sentence"
    passage = by_text[f"{first} {second}"]
    assert passage["kind"] == "passage"
    ids = f"{by_text[first]['prompt_id']};{by_text[second]['prompt_id']}"
    assert passage["sentence_ids"] == ids
    # Not a fragment: no fragment row starts with the item's label sentence.
    assert not any(r["kind"] == "fragment" and r["text"].startswith("Light:") for r in rows)
    # One-sentence items stay fragments, and no passage spans two list items.
    assert by_text["Roots go down."]["kind"] == "fragment"
    assert by_text["Water: Leaves stay green with steady water."]["kind"] == "fragment"
    assert not any(r["kind"] == "passage" and "Roots go down" in r["text"] for r in rows)


def test_extract_reads_multi_sentence_heading_as_paragraph(tmp_path: Path) -> None:
    """A two-question heading gives its sentences and a passage, and no whole-heading fragment."""
    rows = _extract_texts(tmp_path, EXPORT)
    by_text = {r["text"]: r for r in rows}
    first = "Why do plants lean toward windows?"
    second = "Do they follow the sun all day?"
    assert by_text[first]["kind"] == by_text[second]["kind"] == "sentence"
    assert by_text[f"{first} {second}"]["kind"] == "passage"
    assert not any(r["kind"] == "fragment" and r["text"].startswith("Why do plants") for r in rows)
    # A one-sentence heading stays a fragment (the older fixture page's "Garden plans").
    assert by_text["Garden plans"]["kind"] == "fragment"
