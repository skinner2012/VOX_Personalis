"""Tests for the word-count report (S3-M0 T4). No model is loaded and no audio is read."""

from pathlib import Path

import pandas as pd
import pytest
from fine_tuning.wordcount_report import render_markdown, wordcount_report

FIXED_INPUT = (
    Path(__file__).resolve().parent.parent / "results/M7_feedback_finetune/predictions.csv"
)


def _row(reference: str, ins: int = 0, dele: int = 0, sub: int = 0) -> dict:
    return {
        "reference": reference,
        "word_insertions": ins,
        "word_deletions": dele,
        "word_substitutions": sub,
    }


def test_bucket_edges_and_wer_is_pooled() -> None:
    df = pd.DataFrame(
        [
            _row("a b c"),  # 3 words -> 1-3, correct
            _row("a b c d", sub=1),  # 4 -> 4-7
            _row("a b c d e f g", dele=1),  # 7 -> 4-7
            _row("a b c d e f g h", ins=2),  # 8 -> 8-12
            _row(" ".join(["x"] * 12)),  # 12 -> 8-12, correct
            _row(" ".join(["x"] * 13), sub=3),  # 13 -> 13 or more
        ]
    )
    rep = wordcount_report(df)
    by = {b["bucket"]: b for b in rep["buckets"]}
    assert [by[k]["clips"] for k in ("1-3", "4-7", "8-12", "13 or more")] == [1, 2, 2, 1]
    assert by["4-7"]["errors"] == 2 and by["4-7"]["words"] == 11
    assert by["4-7"]["wer"] == pytest.approx(2 / 11)  # pooled, not mean of 0.25 and 0.14
    assert by["8-12"]["fully_correct"] == 1
    assert rep["overall"]["errors"] == 7
    assert "| All |" in render_markdown(rep)


def test_fixed_input_matches_baseline_table() -> None:
    df = pd.read_csv(FIXED_INPUT, keep_default_na=False)
    rep = wordcount_report(df)
    got = {
        b["bucket"]: (b["clips"], round(b["wer"], 3), b["fully_correct"]) for b in rep["buckets"]
    }
    assert got == {
        "1-3": (112, 0.490, 54),
        "4-7": (191, 0.282, 91),
        "8-12": (48, 0.379, 7),
        "13 or more": (10, 0.355, 0),
    }
    assert rep["overall"]["errors"] == 615
    assert rep["overall"]["words"] == 1806
