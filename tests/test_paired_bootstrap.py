"""Tests for the paired bootstrap tool (S3-M0 T14), on small hand-written tables."""

import json
from pathlib import Path

import pandas as pd
import pytest
from fine_tuning.paired_bootstrap import main, paired_bootstrap

REPO = Path(__file__).resolve().parent.parent
REFS = ["a b c d", "e f", "g h i", "j", "k l m n o", "p q"]


def _table(errors=None, refs=REFS, names=None) -> pd.DataFrame:
    """One row per clip; ``errors`` are substitutions per clip (default 0)."""
    errors = errors if errors is not None else [0] * len(refs)
    names = names or [f"clip{i}.wav" for i in range(len(refs))]
    return pd.DataFrame(
        {
            "file_name": names,
            "reference": refs,
            "word_insertions": 0,
            "word_deletions": 0,
            "word_substitutions": errors,
        }
    )


def _run(tmp_path, a: pd.DataFrame, b: pd.DataFrame, out_name="out.json"):
    pa, pb, out = tmp_path / "a.csv", tmp_path / "b.csv", tmp_path / out_name
    a.to_csv(pa, index=False)
    b.to_csv(pb, index=False)
    code = main(["--a", str(pa), "--b", str(pb), "--out", str(out)])
    return code, out


def test_equal_tables(tmp_path):
    code, out = _run(tmp_path, _table([1, 0, 1, 0, 1, 0]), _table([1, 0, 1, 0, 1, 0]))
    assert code == 0
    r = json.loads(out.read_text())
    assert r["d"] == 0 and r["ci_low"] == 0 and r["ci_high"] == 0
    assert r["reading"] == "contains zero"
    assert r["a"] == "a.csv" and r["b"] == "b.csv"  # outside the repo: basename only
    assert str(tmp_path) not in out.read_text()
    assert r["n_resamples"] == 10000 and r["seed"] == 0


def test_one_more_error_per_clip_and_swap(tmp_path):
    more, base = _table([1] * 6), _table([0] * 6)
    code, out = _run(tmp_path, more, base)
    assert code == 0 and json.loads(out.read_text())["reading"] == "above zero"
    code, out = _run(tmp_path, base, more, "swap.json")
    assert code == 0 and json.loads(out.read_text())["reading"] == "below zero"


def test_shuffled_rows_same_result():
    a, b = _table([1, 0, 2, 0, 1, 0]), _table([0, 1, 0, 0, 2, 1])
    r1 = paired_bootstrap(a, b)
    r2 = paired_bootstrap(a.sample(frac=1, random_state=1), b.iloc[::-1])
    assert r1 == r2


def test_closed_interval_end_at_zero():
    # One clip worse in a, the rest equal: many resamples miss it, so the low end is 0.
    a = _table([1] + [0] * 5)
    r = paired_bootstrap(a, _table([0] * 6))
    assert r["ci_low"] == 0 and r["ci_high"] > 0
    assert r["reading"] == "contains zero"


@pytest.mark.parametrize(
    "mutate",
    [
        lambda t: t.iloc[:-1],  # missing file_name
        lambda t: pd.concat([t, _table(names=["extra.wav"] * 6).iloc[:1]]),  # extra
        lambda t: pd.concat([t, t.iloc[:1]]),  # repeated
        lambda t: t.assign(reference=t["reference"].str.replace("a", "z")),  # reference
    ],
    ids=["missing", "extra", "repeated", "reference"],
)
def test_mismatch_exits_1_and_writes_nothing(tmp_path, mutate):
    code, out = _run(tmp_path, _table(), mutate(_table()))
    assert code == 1 and not out.exists()
    code, out = _run(tmp_path, mutate(_table()), _table(), "swap.json")
    assert code == 1 and not out.exists()


def test_existing_out_refused(tmp_path):
    out = tmp_path / "out.json"
    out.write_text("keep")
    pa = tmp_path / "a.csv"
    _table().to_csv(pa, index=False)
    assert main(["--a", str(pa), "--b", str(pa), "--out", str(out)]) == 1
    assert out.read_text() == "keep"


def test_reference_none_is_not_missing(tmp_path):
    refs = ["none", "b c"]
    code, out = _run(tmp_path, _table(refs=refs), _table(refs=refs))
    assert code == 0 and json.loads(out.read_text())["n_words"] == 3


def test_real_files():
    a = pd.read_csv(
        REPO / "results/S3-M0_honest-baseline/no_corrections/val_greedy/predictions.csv",
        keep_default_na=False,
    )
    b = pd.read_csv(REPO / "results/M7_feedback_finetune/predictions.csv", keep_default_na=False)
    r = paired_bootstrap(a, b)
    assert (r["n_clips"], r["n_words"]) == (361, 1806)
    assert (r["a_errors"], r["b_errors"]) == (630, 615)
    assert (r["n_resamples"], r["seed"]) == (10000, 0)
    assert r["reading"] in {"above zero", "below zero", "contains zero"}
