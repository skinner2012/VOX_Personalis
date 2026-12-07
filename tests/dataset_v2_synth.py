"""Synthetic WAV generator for Dataset v2 tests (S3-M1 T4; reused by T5 and T6).

Why: no real audio is committed, and every take check needs a take that triggers exactly one
reason. How: a 220 Hz sine stands in for speech; each ``make_*`` variant changes one property
(level, length, clipping). Takes are mono 16-bit at 48 kHz, as the recorder writes them.
"""

import wave
from pathlib import Path

import numpy as np
import numpy.typing as npt

SAMPLE_RATE = 48000


def sine(
    duration_s: float, amplitude: float = 0.3, rate: int = SAMPLE_RATE
) -> npt.NDArray[np.float32]:
    """A 220 Hz sine of the given length; RMS is amplitude / sqrt(2)."""
    t = np.arange(int(duration_s * rate)) / rate
    return (amplitude * np.sin(2 * np.pi * 220.0 * t)).astype(np.float32)


def write_wav(path: Path, samples: npt.ArrayLike, rate: int = SAMPLE_RATE) -> Path:
    """Write float samples in [-1, 1] as mono 16-bit PCM."""
    ints = np.round(np.clip(np.asarray(samples), -1.0, 1.0) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(ints.tobytes())
    return path


def make_pass() -> npt.NDArray[np.float32]:
    """5 s at -13.5 dBFS RMS, peak 0.3: passes every check."""
    return sine(5.0)


def make_clipped() -> npt.NDArray[np.float32]:
    """A pass take with a short run of full-scale samples (and nothing else wrong)."""
    x = make_pass()
    x[1000:1010] = 1.0
    return x


def make_quiet() -> npt.NDArray[np.float32]:
    """5 s at about -76 dBFS RMS."""
    return sine(5.0, amplitude=0.0003)


def make_short() -> npt.NDArray[np.float32]:
    """0.5 s, under the 1.0 s minimum."""
    return sine(0.5)


def make_long() -> npt.NDArray[np.float32]:
    """31 s, over the 30 s maximum."""
    return sine(31.0)


def write_all(directory: Path) -> dict[str, Path]:
    """Write one WAV per kind into ``directory``; keys: pass, clipped, quiet, short, long.

    The dropped-audio take is the pass take with ``elapsed_ms`` 500 ms longer than its audio, so
    it needs no file of its own.
    """
    kinds = {
        "pass": make_pass(),
        "clipped": make_clipped(),
        "quiet": make_quiet(),
        "short": make_short(),
        "long": make_long(),
    }
    return {name: write_wav(directory / f"{name}.wav", x) for name, x in kinds.items()}
