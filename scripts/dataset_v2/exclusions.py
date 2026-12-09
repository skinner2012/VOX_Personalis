"""The exclusion list of Dataset v2 (S3-M1 T14): kept takes left out of every split.

Why: the quality scan (T13) flags takes, and the author decides in T15 which flagged takes do
not belong in Dataset v2. Those decisions live in ``<results_dir>/excluded_takes.csv``, which
three commands read: ``build`` leaves the takes out of the manifest, and ``plan-sessions`` and
``record`` treat their prompts as not kept, so a later batch records them again. The audio stays
where it is, so a take can be put back if a later model scores it better.

How: one reader, used by all three, so they cannot disagree on what the file means. It checks
the file against the audio root: every row must name a kept take, once, with a known reason.
The file is text-free (ids, a flag name, a date).
"""

import csv
from pathlib import Path

EXCLUDED_FILE = "excluded_takes.csv"
COLUMNS = ["session_id", "prompt_id", "reason", "decided"]

Pair = tuple[str, str]  # (session_id, prompt_id)


class ExclusionError(ValueError):
    """The exclusion list cannot be used; each command turns this into its own refusal."""


def reasons() -> list[str]:
    """T13's flag names, plus ``author`` for a take excluded with no flag."""
    # Imported here, not at the top: quality imports manifest, which imports this module.
    from .quality import FLAGS

    return [*FLAGS, "author"]


def kept_pairs(audio_root: Path) -> set[Pair]:
    """(session, prompt) of every ``keep`` take in the takes.csv of any session under the root."""
    pairs: set[Pair] = set()
    if not audio_root.is_dir():
        return pairs
    for takes in sorted(audio_root.glob("*/takes.csv")):
        try:
            with open(takes, newline="", encoding="utf-8-sig") as f:
                rows = list(csv.DictReader(f))
        except (OSError, UnicodeDecodeError, csv.Error) as exc:
            raise ExclusionError(f"cannot read {takes.parent.name}/takes.csv: {exc}") from exc
        session = takes.parent.name
        pairs |= {(session, r["prompt_id"].strip()) for r in rows if r.get("decision") == "keep"}
    return pairs


def read_excluded(results_dir: Path | None, audio_root: Path) -> set[Pair]:
    """The excluded (session, prompt) pairs; none when there is no results dir or no file.

    Refused: other columns, a row that names no kept take under ``audio_root``, a pair listed
    twice, or a reason that is not one of ``reasons()``.
    """
    if results_dir is None:
        return set()
    path = Path(results_dir) / EXCLUDED_FILE
    if not path.is_file():
        return set()
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            header = list(reader.fieldnames or [])
            rows = list(reader)
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        raise ExclusionError(f"cannot read {EXCLUDED_FILE}: {exc}") from exc
    if header != COLUMNS:
        raise ExclusionError(f"{EXCLUDED_FILE} must have the columns {', '.join(COLUMNS)}")
    kept = kept_pairs(audio_root)
    known = set(reasons())
    pairs: set[Pair] = set()
    for line, row in enumerate(rows, start=2):  # line 1 is the header
        if any(v is None for v in row.values()):
            raise ExclusionError(f"{EXCLUDED_FILE} line {line}: fewer cells than the header")
        pair = (row["session_id"].strip(), row["prompt_id"].strip())
        if pair in pairs:
            raise ExclusionError(f"{EXCLUDED_FILE} line {line}: this take is listed twice")
        if row["reason"].strip() not in known:
            raise ExclusionError(f"{EXCLUDED_FILE} line {line}: unknown reason")
        if pair not in kept:
            raise ExclusionError(f"{EXCLUDED_FILE} line {line}: no kept take {pair[0]} {pair[1]}")
        pairs.add(pair)
    return pairs
