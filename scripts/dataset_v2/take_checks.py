"""Per-take quality checks for Dataset v2 recordings (S3-M1 T4).

Why: a take may be clipped, too quiet, cut short or lose audio without the speaker noticing.
The recorder (T5) calls ``check_take`` on every take, in memory, and stores the result in
``takes.csv``; the tests of T5 and T6 reuse the WAV generator. The ``check-take`` subcommand
runs the same function on a WAV file.

How: ``check_take`` takes mono float32 samples in [-1, 1] and the sample rate, plus two optional
inputs, the recording's elapsed time and the prompt's word count. It returns a ``TakeCheck``:
``fail`` if any failure reason, else ``warn`` if any warning, else ``pass``. All reasons are
reported. A check whose input is missing is listed in ``not_run`` rather than silently passed.
"""

import argparse
import json
import math
import sys
import wave
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import numpy.typing as npt

# Reason codes. Failures first, then warnings.
CLIPPED = "clipped"
TOO_QUIET = "too_quiet"
TOO_SHORT = "too_short"
TOO_LONG = "too_long"
DROPPED_AUDIO = "dropped_audio"
SHORT_FOR_WORDS = "duration_short_for_words"
LONG_FOR_WORDS = "duration_long_for_words"

# Check names used in ``not_run``.
CHECK_DROPPED_AUDIO = "dropped_audio"
CHECK_WORD_COUNT = "word_count"

# RMS of silence or an empty take is -inf dBFS, which JSON and CSV cannot hold; report this
# floor instead (well below any threshold, so the take is still "too quiet").
RMS_FLOOR_DBFS = -120.0


@dataclass(frozen=True)
class Thresholds:
    """Every threshold of the take checks; each is also a CLI argument of ``check-take``."""

    # Author, 2026-11-30: clipped if any sample reaches +-0.999 of full scale. Just under 1.0
    # because a 16-bit sample at +32767 is 0.99997 and a converter may stop a hair short.
    clip_level: float = 0.999
    # Author, 2026-11-30: whole-take RMS below -40 dBFS means the mic was off or far away.
    min_rms_dbfs: float = -40.0
    # Author, 2026-11-30: shorter than 1.0 s cannot hold a prompt; longer than 30 s is a ramble.
    min_duration_s: float = 1.0
    max_duration_s: float = 30.0
    # Author, 2026-12-09, from the T12 pilot (Open question 11): every pilot take had a gap within
    # -4.6..6.7 ms, so 30 ms stays well clear of timing jitter yet catches a loss of a few dozen
    # ms, a part of a syllable that 100 ms would let through.
    max_gap_ms: float = 30.0
    # About one word per second (author, 2026-12-02): faster than 0.5 s/word or slower than
    # 2.0 s/word (plus the allowance) is suspicious but only a warning, since the author
    # judges the take.
    min_sec_per_word: float = 0.5
    max_sec_per_word: float = 2.0
    # Silence before and after the speech, added to the slow bound only.
    allowance_sec: float = 3.0


@dataclass
class TakeCheck:
    """Result of checking one take; ``to_dict`` gives the flat form T5 writes to takes.csv."""

    check: str  # "pass" | "warn" | "fail"
    failures: list[str]
    warnings: list[str]
    not_run: list[str]
    duration_s: float
    peak: float
    rms_dbfs: float
    elapsed_ms: float | None = None
    gap_ms: float | None = None
    word_count: int | None = None
    reasons: list[str] = field(default_factory=list)  # failures then warnings

    def to_dict(self) -> dict[str, Any]:
        """Plain dict (JSON-ready); ``check`` is the pass/warn/fail verdict."""
        return asdict(self)


def read_wav(path: Path) -> tuple[npt.NDArray[np.float32], int]:
    """Read a 16-bit WAV as float32 in [-1, 1) (mono kept, multi-channel averaged)."""
    try:
        with wave.open(str(path), "rb") as w:
            if w.getsampwidth() != 2:
                raise ValueError(f"{path}: only 16-bit PCM WAV is supported")
            rate = w.getframerate()
            channels = w.getnchannels()
            raw = w.readframes(w.getnframes())
    except (wave.Error, EOFError) as e:
        # The stdlib raises its own error types; one type lets callers handle bad files once.
        raise ValueError(f"{path}: not a readable PCM WAV ({e})") from e
    data = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    if channels > 1:
        data = data.reshape(-1, channels).mean(axis=1)
    return data.astype(np.float32), rate


def check_take(
    samples: npt.ArrayLike,
    sample_rate: int,
    elapsed_ms: float | None = None,
    word_count: int | None = None,
    thresholds: Thresholds | None = None,
) -> TakeCheck:
    """Check one take. ``elapsed_ms`` and ``word_count`` are optional; without one, its check is
    reported in ``not_run`` and cannot fail or warn."""
    if not isinstance(sample_rate, int) or isinstance(sample_rate, bool) or sample_rate <= 0:
        raise ValueError(f"sample_rate must be a positive int, got {sample_rate!r}")
    if elapsed_ms is not None and (not math.isfinite(elapsed_ms) or elapsed_ms < 0):
        # NaN would compare False against the threshold and silently pass the check.
        raise ValueError(f"elapsed_ms must be finite and >= 0, got {elapsed_ms!r}")
    th = thresholds or Thresholds()
    x = np.asarray(samples, dtype=np.float64)
    n = int(x.size)
    duration_s = n / sample_rate
    peak = float(np.max(np.abs(x))) if n else 0.0
    rms = float(np.sqrt(np.mean(x**2))) if n else 0.0
    rms_dbfs = max(20.0 * math.log10(rms), RMS_FLOOR_DBFS) if rms > 0 else RMS_FLOOR_DBFS

    failures: list[str] = []
    warnings: list[str] = []
    not_run: list[str] = []

    if peak >= th.clip_level:
        failures.append(CLIPPED)
    if rms_dbfs < th.min_rms_dbfs:
        failures.append(TOO_QUIET)
    if duration_s < th.min_duration_s:
        failures.append(TOO_SHORT)
    if duration_s > th.max_duration_s:
        failures.append(TOO_LONG)

    gap_ms: float | None = None
    if elapsed_ms is None:
        not_run.append(CHECK_DROPPED_AUDIO)
    else:
        # Wall-clock time of the recording minus the audio actually received: positive means
        # audio was dropped, negative means more audio than time (a clock fault). Either way
        # the take cannot be trusted, hence the absolute value.
        gap_ms = elapsed_ms - n / sample_rate * 1000.0
        if abs(gap_ms) > th.max_gap_ms:
            failures.append(DROPPED_AUDIO)

    if word_count is None:
        not_run.append(CHECK_WORD_COUNT)
    else:
        if duration_s < word_count * th.min_sec_per_word:
            warnings.append(SHORT_FOR_WORDS)
        if duration_s > word_count * th.max_sec_per_word + th.allowance_sec:
            warnings.append(LONG_FOR_WORDS)

    verdict = "fail" if failures else "warn" if warnings else "pass"
    return TakeCheck(
        check=verdict,
        failures=failures,
        warnings=warnings,
        not_run=not_run,
        duration_s=duration_s,
        peak=peak,
        rms_dbfs=rms_dbfs,
        elapsed_ms=elapsed_ms,
        gap_ms=gap_ms,
        word_count=word_count,
        reasons=failures + warnings,
    )


def _run_check_take(args: argparse.Namespace) -> int:
    """``check-take``: check one WAV, print the result as JSON, exit 1 on fail."""
    try:
        samples, rate = read_wav(Path(args.wav))
    except (ValueError, OSError) as e:
        print(f"check-take: {e}", file=sys.stderr)
        return 1
    th = Thresholds(
        clip_level=args.clip_level,
        min_rms_dbfs=args.min_rms_dbfs,
        min_duration_s=args.min_duration_s,
        max_duration_s=args.max_duration_s,
        max_gap_ms=args.max_gap_ms,
        min_sec_per_word=args.min_sec_per_word,
        max_sec_per_word=args.max_sec_per_word,
        allowance_sec=args.allowance_sec,
    )
    try:
        result = check_take(samples, rate, args.elapsed_ms, args.word_count, th)
    except ValueError as e:
        print(f"check-take: {e}", file=sys.stderr)
        return 1
    print(json.dumps(result.to_dict(), indent=2))
    return 1 if result.check == "fail" else 0


def register(subparsers: Any) -> None:
    """Add the ``check-take`` subcommand."""
    d = Thresholds()
    p = subparsers.add_parser("check-take", help="Check one take's WAV (S3-M1 T4)")
    p.add_argument("wav", help="Path to a 16-bit PCM WAV")
    p.add_argument("--elapsed_ms", type=float, default=None, help="Recording's elapsed time, ms")
    p.add_argument("--word_count", type=int, default=None, help="Words in the prompt")
    p.add_argument("--clip_level", type=float, default=d.clip_level)
    p.add_argument("--min_rms_dbfs", type=float, default=d.min_rms_dbfs)
    p.add_argument("--min_duration_s", type=float, default=d.min_duration_s)
    p.add_argument("--max_duration_s", type=float, default=d.max_duration_s)
    p.add_argument("--max_gap_ms", type=float, default=d.max_gap_ms)
    p.add_argument("--min_sec_per_word", type=float, default=d.min_sec_per_word)
    p.add_argument("--max_sec_per_word", type=float, default=d.max_sec_per_word)
    p.add_argument("--allowance_sec", type=float, default=d.allowance_sec)
    p.set_defaults(func=_run_check_take)
