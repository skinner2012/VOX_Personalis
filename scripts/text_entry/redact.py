"""Redaction of run records before they leave the MacBook Pro (S3-M3 T4).

Why: a read-back is whatever the field showed, and a field can show more than test text: a
Terminal prompt with the user and host name, or text an app filled in by itself. Only test text
may reach ``results/`` (T4, ``docs/DECISIONS.md`` 2026-12-11), so every word of a free-text
field (``records.TEXT_KEYS``: read-backs, contents, word times and notes) that is not in T3's
``vocabulary.txt`` is replaced by ``[redacted N chars]``. Words are found with T3's own
tokenizer (``streams.word_spans``), so spaces and punctuation around them stay and a redacted
read-back still shows its shape.

Order on the MacBook Pro (T10): ``check-run`` on the raw records first, since a verdict needs
the read-back text; then ``redact`` writes redacted copies elsewhere. The raw records are never
changed in place: redaction affects only the stored copy.

``redact`` never overwrites a file: an output that exists already is refused, so a raw record
cannot be lost by pointing ``--out-dir`` at it, and a stored copy is never silently replaced.
Every file is checked before it is written: a record or ``session.json`` against
``records.py``, a verdict against ``check.check_verdict``, whose values hold no text.

``redact --check <dir>`` exits 1 if any JSON file under ``<dir>`` fails its format check, or if
any free-text field still holds a word that is not in the vocabulary, so a commit can be
checked before it is made.

Standard library only and Python 3.9 syntax, as the rest of the package.
"""

from __future__ import annotations

import argparse
import copy
import re
import shutil
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from . import check as ck
from . import records as rec
from . import streams as st

# What a redacted word becomes. It is recognized again, so that redacting a redacted record
# changes nothing and ``--check`` does not count the marker's own words.
MARKER_RE = re.compile(r"\[redacted \d+ chars\]")


def _marker(word: str) -> str:
    return f"[redacted {len(word)} chars]"


def _pieces(text: str) -> Iterator[tuple[bool, str]]:
    """The text cut into (is a marker, piece), in order."""
    pos = 0
    for m in MARKER_RE.finditer(text):
        if m.start() > pos:
            yield False, text[pos : m.start()]
        yield True, m.group(0)
        pos = m.end()
    if pos < len(text):
        yield False, text[pos:]


def redact_text(text: str, vocabulary: set[str]) -> tuple[str, int]:
    """The text with every word not in ``vocabulary`` replaced, and how many were replaced.

    A word is a whole token of ``streams.WORD_RE``. A read-back taken mid-word, such as
    "follo" while "follow" is being typed, is therefore redacted even though it is part of a
    test word: only whole vocabulary words are known to be test text, and a fragment could as
    well be the start of the author's own word. This is the safe side, kept on purpose; the
    verdict was computed from the raw record before redaction.
    """
    out: list[str] = []
    count = 0
    for is_marker, piece in _pieces(text):
        if is_marker:
            out.append(piece)
            continue
        pos = 0
        for start, end, word in st.word_spans(piece):
            out.append(piece[pos:start])
            if st.normalize_word(word) in vocabulary:
                out.append(word)
            else:
                out.append(_marker(word))
                count += 1
            pos = end
        out.append(piece[pos:])
    return "".join(out), count


def unknown_words(text: str, vocabulary: set[str]) -> int:
    """How many words of the text, markers aside, are not in the vocabulary."""
    return sum(
        1
        for is_marker, piece in _pieces(text)
        if not is_marker
        for word in st.vocabulary_words(piece)
        if word not in vocabulary
    )


def _text_fields(obj: Any, where: str) -> Iterator[tuple[str, Any, Any]]:
    """Each free-text string as (where, container, key), for reading or replacing it."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in rec.TEXT_KEYS and isinstance(v, str):
                yield f"{where}.{k}", obj, k
            else:
                yield from _text_fields(v, f"{where}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _text_fields(v, f"{where}[{i}]")


def redact_record(record: Any, vocabulary: set[str]) -> tuple[Any, int]:
    """A redacted copy of a record, and how many words were replaced; the record is unchanged."""
    out = copy.deepcopy(record)
    total = 0
    for _, container, key in _text_fields(out, "record"):
        container[key], n = redact_text(container[key], vocabulary)
        total += n
    return out, total


def check_redacted(data: Any, vocabulary: set[str]) -> list[str]:
    """The free-text fields that still hold a word not in the vocabulary, by place and count.

    The message never repeats the word, so that the check itself prints no private text.
    """
    out = []
    for where, container, key in _text_fields(data, "record"):
        n = unknown_words(container[key], vocabulary)
        if n:
            out.append(f"{where}: {n} word(s) not in the vocabulary")
    return out


def format_problems(path: Path, data: Any) -> list[str]:
    """The format check of a JSON file of a runs directory, by its kind."""
    kind = rec.kind_of_file(path)
    if kind == "record":
        return rec.check_record(data)
    if kind == "session":
        return rec.check_session(data)
    return ck.check_verdict(data)


# ---------------------------------------------------------------------------------------------
# Subcommand
# ---------------------------------------------------------------------------------------------


def _targets(paths: list[Path], out_dir: Path) -> Iterator[tuple[Path, Path]]:
    """Each JSON file to copy, with its place under ``out_dir`` (a directory keeps its tree)."""
    for p in paths:
        if p.is_dir():
            for q in rec.json_files([p]):
                yield q, out_dir / q.relative_to(p)
        else:
            yield p, out_dir / p.name


def _redact_files(paths: list[Path], out_dir: Path, vocabulary: set[str]) -> int:
    problems = 0
    written = 0
    for src, dst in _targets(paths, out_dir):
        if dst.exists():
            # The raw record must survive (it is the only copy with the read-back text), and a
            # stored copy is replaced only by deleting it first, on purpose.
            print(f"{src.name}: [redact] the output exists already; not overwritten")
            problems += 1
            continue
        kind = rec.kind_of_file(src)
        try:
            raw = rec.read_json(src)
        except rec.RecordError as exc:
            print(f"{src.name}: [read] {exc}")
            problems += 1
            continue
        # Only a file that follows its format is written: an unknown key, or free text in a
        # verdict or session file, could hold text that this module does not know to redact.
        found = format_problems(src, raw)
        if found:
            print(f"{src.name}: [{kind}] " + "; ".join(found))
            problems += 1
            continue
        data, n = redact_record(raw, vocabulary) if kind == "record" else (None, 0)
        dst.parent.mkdir(parents=True, exist_ok=True)
        if data is None:
            shutil.copyfile(src, dst)
        else:
            rec.write_json(dst, data)
        written += 1
        print(f"{src.name}: {n} word(s) redacted" if kind == "record" else f"{src.name}: copied")
    print(f"redact: {written} file(s) written, {problems} problem(s)")
    return 1 if problems else 0


def _check_files(paths: list[Path], vocabulary: set[str]) -> int:
    files = rec.json_files(paths)
    problems = 0
    for path in files:
        try:
            data = rec.read_json(path)
        except rec.RecordError as exc:
            print(f"{path.name}: [read] {exc}")
            problems += 1
            continue
        for message in format_problems(path, data) + check_redacted(data, vocabulary):
            print(f"{path.name}: {message}")
            problems += 1
    print(f"redact --check: {len(files)} file(s), {problems} problem(s)")
    return 1 if problems else 0


def _run_redact(args: argparse.Namespace) -> int:
    try:
        vocabulary = st.load_vocabulary(Path(args.vocabulary))
    except (OSError, ValueError) as exc:
        print(f"redact: cannot read the vocabulary: {exc}")
        return 1
    paths = [Path(p) for p in args.paths]
    if args.check:
        return _check_files(paths, vocabulary)
    if not args.out_dir:
        print("redact: --out-dir is required unless --check is given")
        return 1
    return _redact_files(paths, Path(args.out_dir), vocabulary)


def register(subparsers: Any) -> None:
    """Add the ``redact`` subcommand."""
    p = subparsers.add_parser(
        "redact",
        help="Write redacted copies of run records, or check that records are redacted",
        description="Replace every word not in vocabulary.txt with [redacted N chars] in the "
        "free-text fields of each record, writing copies into --out-dir (verdicts and "
        "session.json are copied as they are). With --check, exit 1 if any free-text field "
        "under the paths still holds such a word.",
    )
    p.add_argument("paths", nargs="+", help="Record files, or directories searched for them")
    p.add_argument("--out-dir", default=None, help="Where to write the redacted copies")
    p.add_argument("--check", action="store_true", help="Only check; write nothing")
    p.add_argument("--vocabulary", default=str(st.VOCABULARY_PATH), help="Vocabulary file")
    p.set_defaults(func=_run_redact)
