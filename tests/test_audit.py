"""Tests for the Stage 3 test audit log (S3-M0 T5): columns and the one-run guard.

Temporary files only; no model is loaded and no audio is read.
"""

from pathlib import Path

import pytest
from fine_tuning.audit import (
    STAGE3_AUDIT_COLUMNS,
    FrozenTestError,
    append_stage3_audit_row,
    assert_test_not_run,
    stage3_config_hash,
)

REPO_LOG = Path(__file__).resolve().parent.parent / "results" / "S3_test_audit_log.csv"
HEADER = ",".join(STAGE3_AUDIT_COLUMNS) + "\n"
A, B = "a" * 64, "b" * 64
TEST_SET = "dataset_v1_test"


@pytest.fixture
def log(tmp_path: Path) -> Path:
    # The committed file is the log, so the code never creates it; tests start from the
    # same header-only shape.
    path = tmp_path / "log.csv"
    path.write_text(HEADER)
    return path


def _entry(adapter: str = A, beam: int = 1, temp: float = 0.0, run_id: str = "r1") -> dict:
    entry = dict.fromkeys(STAGE3_AUDIT_COLUMNS, "x")
    entry.update(
        run_id=run_id,
        test_set=TEST_SET,
        adapter_sha256=adapter,
        beam_size=beam,
        temperature=temp,
        justification="reason, with a comma",
    )
    return entry


def test_first_append_writes_one_row_of_19_fields(log: Path) -> None:
    append_stage3_audit_row(log, _entry())
    lines = log.read_text().splitlines()
    assert len(STAGE3_AUDIT_COLUMNS) == 19
    assert lines[0] == HEADER.strip()
    assert len(lines) == 2


def test_same_key_raises_even_with_other_decoding_and_leaves_bytes(log: Path) -> None:
    append_stage3_audit_row(log, _entry())
    before = log.read_bytes()
    with pytest.raises(FrozenTestError):
        append_stage3_audit_row(log, _entry(beam=5, temp=0.2, run_id="r2"))
    assert log.read_bytes() == before


def test_other_adapter_is_allowed(log: Path) -> None:
    append_stage3_audit_row(log, _entry())
    append_stage3_audit_row(log, _entry(adapter=B, run_id="r2"))
    assert len(log.read_text().splitlines()) == 3


def test_earlier_bytes_unchanged_after_append(log: Path) -> None:
    append_stage3_audit_row(log, _entry())
    before = log.read_bytes()
    append_stage3_audit_row(log, _entry(adapter=B, run_id="r2"))
    after = log.read_bytes()
    assert after.startswith(before)
    assert after[len(before) :].count(b"\n") == 1


def test_other_header_is_refused(log: Path) -> None:
    log.write_text("run_id,model\n")
    with pytest.raises(FrozenTestError):
        append_stage3_audit_row(log, _entry())
    assert log.read_text() == "run_id,model\n"


def test_missing_trailing_newline_is_refused(log: Path) -> None:
    log.write_text(HEADER.rstrip("\n"))
    with pytest.raises(FrozenTestError):
        append_stage3_audit_row(log, _entry())
    assert log.read_text() == HEADER.rstrip("\n")


def test_missing_log_is_refused_by_both_functions(tmp_path: Path) -> None:
    missing = tmp_path / "nope.csv"
    with pytest.raises(FrozenTestError):
        append_stage3_audit_row(missing, _entry())
    with pytest.raises(FrozenTestError):
        assert_test_not_run(missing, TEST_SET, A)
    assert not missing.exists()


@pytest.mark.parametrize("bad", ["A" * 64, "a" * 63, "a" * 65, "g" * 64, ""])
def test_bad_adapter_hash_is_refused(log: Path, bad: str) -> None:
    with pytest.raises(FrozenTestError):
        append_stage3_audit_row(log, _entry(adapter=bad))
    with pytest.raises(FrozenTestError):
        assert_test_not_run(log, TEST_SET, bad)
    assert log.read_text() == HEADER


def test_empty_test_set_is_refused(log: Path) -> None:
    with pytest.raises(FrozenTestError):
        assert_test_not_run(log, "", A)


def test_malformed_row_raises_frozen_test_error(log: Path) -> None:
    log.write_text(HEADER + "r0,only,three\n")
    with pytest.raises(FrozenTestError):
        assert_test_not_run(log, TEST_SET, A)
    with pytest.raises(FrozenTestError):
        append_stage3_audit_row(log, _entry())


def test_assert_test_not_run_alone(log: Path) -> None:
    assert_test_not_run(log, TEST_SET, A)  # header-only: passes
    append_stage3_audit_row(log, _entry())
    with pytest.raises(FrozenTestError):
        assert_test_not_run(log, TEST_SET, A)
    assert_test_not_run(log, TEST_SET, B)


def test_frozen_test_error_derives_from_exception_only() -> None:
    assert FrozenTestError.__bases__ == (Exception,)


def test_config_hash_is_deterministic_and_sees_decoding() -> None:
    args = ("m", A, "hf-peft", 1, 0.0, "textnorm_v2", TEST_SET, "c" * 64)
    assert stage3_config_hash(*args) == stage3_config_hash(*args)
    assert stage3_config_hash(*args) != stage3_config_hash(*args[:3], 5, *args[4:])


def test_config_hash_equal_for_int_and_float_zero() -> None:
    base = ("m", A, "hf-peft")
    rest = ("textnorm_v2", TEST_SET, "c" * 64)
    assert stage3_config_hash(*base, 1, 0, *rest) == stage3_config_hash(*base, 1, 0.0, *rest)


def test_committed_log_has_header_and_blocks_s1m7() -> None:
    # Header-only until T10 (763bb11) appended the S1-M7 run; from then on the committed log
    # must keep the header and refuse that adapter a second test run.
    assert REPO_LOG.read_text().startswith(HEADER)
    s1m7_adapter = "db99a5974c74a2696dbb9ef14b527fb3c50f0630a00c17f09419cca2796dcfc6"
    with pytest.raises(FrozenTestError):
        assert_test_not_run(REPO_LOG, "dataset_v1_test", s1m7_adapter)
