"""Prompt tooling for Dataset v2 (S3-M1 T1): extract candidates, check a prompt list.

Why: the author records prompts taken from text they wrote. Choosing prompts is a human task
(T2); this module only builds the candidate pool and then enforces the list's rules, so a bad
list is caught before any recording session.

How:
- ``prompts-extract`` reads a hand-made Markdown export (a directory of ``.md`` files), strips
  Markdown syntax, and emits candidates: each sentence, each heading or list item as a fragment,
  and each run of two or more consecutive sentences of one paragraph as a passage (13-25 words).
  Text is kept as written; the program flags digits, URLs, symbols and non-ASCII characters but
  never rewrites them.
- ``prompts-check`` verifies a prompt list against the rules in the T1 ticket and exits 1 on any
  violation. It reuses the flagging and word-count functions of ``extract`` so the two cannot
  disagree.

Word count (``word_count``) is the number of tokens after ``create_normalizer(version=2)``;
T5 and T6 import it from here. Both subcommands only ever print prompt ids, never prompt text.
"""

import argparse
import csv
import hashlib
import json
import re
import sys
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from baseline_eval.normalization import create_normalizer

from .paths import check_text_output

COLUMNS = ["prompt_id", "text", "kind", "length_layer", "word_count_v2", "flags", "sentence_ids"]
# Order matters: it is the order of the numbers in --quota.
LAYERS = ["w1_3", "w4_7", "w8_12", "w13_plus", "passage"]
DEFAULT_QUOTA = "50,75,125,150,100"
MAX_WORDS = 25
PASSAGE_MIN_WORDS = 13
ID_RE = re.compile(r"p\d{5}")

_normalize = create_normalizer(version=2)


# ---------------------------------------------------------------------------
# Word count, layers, flags (shared by extract, check and later tickets)
# ---------------------------------------------------------------------------


def normalized_text(text: str) -> str:
    """Return ``text`` after textnorm_v2 (used for duplicate detection and word count)."""
    return _normalize(text)


def word_count(text: str) -> int:
    """Number of tokens of ``text`` after textnorm_v2. Public: T5 and T6 reuse it."""
    return len(_normalize(text).split())


def layer_for(count: int, kind: str) -> str:
    """Length layer of a candidate with ``count`` words; passages have their own layer."""
    if kind == "passage":
        return "passage"
    if count <= 3:
        return "w1_3"
    if count <= 7:
        return "w4_7"
    if count <= 12:
        return "w8_12"
    return "w13_plus"


# Symbols allowed in a prompt; anything else ASCII (and not alphanumeric/space) is flagged.
_ALLOWED_SYMBOLS = set(".,?!'\"-:;()")
_URL_RE = re.compile(r"https?://|www\.", re.IGNORECASE)


def flags_for(text: str) -> list[str]:
    """Flags a human must resolve before the text may be a prompt. Never rewrites the text."""
    flags = []
    if any(c.isdigit() for c in text):
        flags.append("digits")
    if _URL_RE.search(text):
        flags.append("url")
    # Non-ASCII is its own flag, so it is excluded here to avoid flagging it twice.
    if any(
        c.isascii() and not c.isalnum() and not c.isspace() and c not in _ALLOWED_SYMBOLS
        for c in text
    ):
        flags.append("symbol")
    if not text.isascii():
        flags.append("non_ascii")
    return flags


# ---------------------------------------------------------------------------
# Markdown -> units (paragraph of sentences, or a fragment)
# ---------------------------------------------------------------------------

_HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+(.*)$")
_LIST_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(.*)$")
_RULE_RE = re.compile(r"^\s*([-*_])(\s*\1){2,}\s*$")
_IMAGE_RE = re.compile(r"!\[([^\]]*)\]\([^)]*\)")
_LINK_RE = re.compile(r"\[([^\]]*)\]\([^)]*\)")
# Underscore emphasis only at word edges, so snake_case words are left alone.
_UNDERSCORE_RE = re.compile(r"(?<!\w)_+|_+(?!\w)")
# Split after . ! ? (optionally followed by a closing quote or bracket) and whitespace.
# Abbreviations such as "e.g. " split wrongly; the author reviews candidates anyway.
_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+|(?<=[.!?][\"')\]])\s+")


def strip_markdown(text: str) -> str:
    """Remove inline Markdown syntax (links, emphasis, code ticks), keeping the words."""
    text = _IMAGE_RE.sub(r"\1", text)
    text = _LINK_RE.sub(r"\1", text)
    text = re.sub(r"^\[[ xX]\]\s+", "", text)  # task-list checkbox
    for marker in ("**", "~~", "`", "*"):
        text = text.replace(marker, "")
    text = _UNDERSCORE_RE.sub("", text)
    return " ".join(text.split())


def split_sentences(paragraph: str) -> list[str]:
    """Split a paragraph into sentences."""
    return [s.strip() for s in _SENTENCE_RE.split(paragraph) if s.strip()]


# A property line: a short label (a few words, no Markdown or sentence punctuation), a colon,
# then nothing or a space and a value. Keys are not hardcoded; "short label" is the test.
_PROPERTY_RE = re.compile(r"^\w[\w ]{0,39}:(?:\s.*)?$")


def drop_property_block(lines: list[str]) -> list[str]:
    """Remove a Notion property block: the first block of lines after the page's ``#`` title.

    The block is skipped only if every line of it looks like ``Key: value``; it is page
    metadata, not the author's text. A first block with any other line is kept, and so is a
    later paragraph that merely starts with ``Something: ...`` (only the first block counts).
    """
    first = next((i for i, line in enumerate(lines) if line.strip()), None)
    if first is None or not re.match(r"^#\s", lines[first]):
        return lines
    start = first + 1
    while start < len(lines) and not lines[start].strip():  # blank line(s) after the title
        start += 1
    end = start
    while end < len(lines) and lines[end].strip():  # the block ends at the first blank line
        end += 1
    block = lines[start:end]
    if block and all(_PROPERTY_RE.match(line) for line in block):
        return lines[:start] + lines[end:]
    return lines


def parse_markdown(markdown: str) -> list[tuple[str, list[str]]]:
    """Return units in file order: ("fragment", [text]) or ("paragraph", [sentences...])."""
    units: list[tuple[str, list[str]]] = []
    paragraph: list[str] = []
    item: list[str] | None = None  # lines of the list item being read

    def flush_paragraph() -> None:
        if paragraph:
            sentences = split_sentences(strip_markdown(" ".join(paragraph)))
            if sentences:
                units.append(("paragraph", sentences))
            paragraph.clear()

    def flush_item() -> None:
        nonlocal item
        if item is not None:
            text = strip_markdown(" ".join(item))
            sentences = split_sentences(text)
            if len(sentences) >= 2:
                # The author's lists hold prose ("**Label**: Sentence. Sentence."), so such an
                # item is read like a paragraph; the item as a whole is not a fragment. Being
                # its own unit, its passages cannot span two items.
                units.append(("paragraph", sentences))
            elif text:
                units.append(("fragment", [text]))
            item = None

    in_fence = False
    for raw in drop_property_block(markdown.splitlines()):
        if raw.lstrip().startswith(("```", "~~~")):
            flush_paragraph()
            flush_item()
            in_fence = not in_fence
            continue
        if in_fence:  # code is not prose
            continue
        if not raw.strip():
            flush_paragraph()
            flush_item()
            continue
        if _RULE_RE.match(raw) or raw.lstrip().startswith("|"):  # rules and tables
            flush_paragraph()
            flush_item()
            continue
        heading = _HEADING_RE.match(raw)
        if heading:
            flush_paragraph()
            flush_item()
            text = strip_markdown(heading.group(1).rstrip("# ").strip())
            sentences = split_sentences(text)
            if len(sentences) >= 2:
                # Titles such as "Question? Follow-up question?" are read like paragraphs.
                units.append(("paragraph", sentences))
            elif text:
                units.append(("fragment", [text]))
            continue
        bullet = _LIST_RE.match(raw)
        if bullet:
            flush_paragraph()
            flush_item()
            item = [bullet.group(1)]
            continue
        line = raw.strip().removeprefix(">").strip()
        if item is not None and raw[:1].isspace():  # indented continuation of a list item
            item.append(line)
        else:
            flush_item()
            paragraph.append(line)
    flush_paragraph()
    flush_item()
    return units


# ---------------------------------------------------------------------------
# Extract
# ---------------------------------------------------------------------------


def _read_rows(path: Path, required: list[str]) -> list[dict[str, str]]:
    """Read a CSV, raising ValueError when a ``required`` column is absent.

    ``utf-8-sig`` drops a BOM that Excel or Notion tools may add; otherwise it would glue itself
    to the first column name.
    """
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = [c for c in required if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"{path.name} lacks columns: {', '.join(missing)}")
        return list(reader)


def _highest_id(rows: Iterable[dict[str, str]]) -> int:
    """Highest well-formed ``pNNNNN`` id among ``rows``; 0 when there is none."""
    numbers = [int(r["prompt_id"][1:]) for r in rows if ID_RE.fullmatch(r.get("prompt_id", ""))]
    return max(numbers, default=0)


def extract_candidates(
    export_dir: Path, existing_rows: list[dict[str, str]] | None = None
) -> list[dict[str, str]]:
    """Build candidate rows from every ``.md`` file under ``export_dir``.

    Ids continue after the highest id in ``existing_rows`` and a candidate whose normalized text
    equals an existing row is not output again (its existing id still serves ``sentence_ids``).
    """
    existing_rows = existing_rows or []
    known: dict[str, str] = {normalized_text(r["text"]): r["prompt_id"] for r in existing_rows}
    next_id = _highest_id(existing_rows) + 1
    out: list[dict[str, str]] = []

    def emit(text: str, kind: str, sentence_ids: list[str]) -> str | None:
        """Add a candidate unless it is empty or already known; return its id (new or old)."""
        nonlocal next_id
        count = word_count(text)
        if count == 0:  # nothing left after normalization: cannot be a prompt
            return None
        key = normalized_text(text)
        if key in known:
            return known[key]
        if next_id > 99999:
            raise ValueError("prompt ids exhausted (p99999)")
        prompt_id = f"p{next_id:05d}"
        next_id += 1
        known[key] = prompt_id
        out.append(
            {
                "prompt_id": prompt_id,
                "text": text,
                "kind": kind,
                "length_layer": layer_for(count, kind),
                "word_count_v2": str(count),
                "flags": ";".join(flags_for(text)),
                "sentence_ids": ";".join(sentence_ids),
            }
        )
        return prompt_id

    # Sorted by path so ids are stable for the same export.
    for md_path in sorted(export_dir.rglob("*.md"), key=lambda p: p.relative_to(export_dir).parts):
        for unit_kind, texts in parse_markdown(md_path.read_text(encoding="utf-8-sig")):
            if unit_kind == "fragment":
                emit(texts[0], "fragment", [])
                continue
            ids: list[str | None] = []
            for end, sentence in enumerate(texts):
                ids.append(emit(sentence, "sentence", []))
                # A passage comes right after its last sentence. Every run of >= 2 consecutive
                # sentences is a window; longest first. Under 13 words it is not a passage but
                # its sentences stay candidates; over 25 it breaks the prompt length limit.
                for start in range(end):
                    passage = " ".join(texts[start : end + 1])
                    if PASSAGE_MIN_WORDS <= word_count(passage) <= MAX_WORDS:
                        members = [i for i in ids[start : end + 1] if i is not None]
                        emit(passage, "passage", members)
    return out


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    """Write ``rows`` with the standard columns, creating parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def cmd_extract(args: argparse.Namespace) -> int:
    """prompts-extract: Markdown export directory -> candidate CSV."""
    problem = check_text_output(args.out_csv)
    if problem:
        print(problem, file=sys.stderr)
        return 1
    export_dir = Path(args.export_dir)
    if not export_dir.is_dir():
        print(f"export directory not found: {export_dir}", file=sys.stderr)
        return 1
    try:
        existing = (
            _read_rows(Path(args.existing_list), ["prompt_id", "text"])
            if args.existing_list
            else None
        )
    except (OSError, ValueError) as exc:
        print(f"cannot read --existing_list: {exc}", file=sys.stderr)
        return 1
    rows = extract_candidates(export_dir, existing)
    write_csv(Path(args.out_csv), rows)
    print(f"wrote {len(rows)} candidates to {args.out_csv}")
    return 0


# ---------------------------------------------------------------------------
# Check
# ---------------------------------------------------------------------------


def parse_quota(value: str) -> dict[str, int]:
    """Parse ``--quota`` ("50,75,125,150,100") into rows needed per layer."""
    parts = [p.strip() for p in value.split(",")]
    if len(parts) != len(LAYERS) or not all(p.isdigit() for p in parts):
        raise ValueError(f"--quota needs {len(LAYERS)} comma-separated integers: {value!r}")
    return dict(zip(LAYERS, (int(p) for p in parts), strict=True))


def _split_ids(value: str) -> list[str]:
    return [p for p in value.split(";") if p]


def check_rows(
    rows: list[dict[str, str]],
    quota: dict[str, int],
    previous_rows: list[dict[str, str]] | None = None,
) -> tuple[list[str], int]:
    """Return (violations, number of flagged rows). Violations name rules and ids, never text."""
    violations: list[str] = []
    flagged = 0
    ids = [r["prompt_id"] for r in rows]

    seen: set[str] = set()
    for pid in ids:
        if pid in seen:
            violations.append(f"duplicate prompt_id {pid}")
        seen.add(pid)

    by_text: dict[str, list[str]] = {}
    for r in rows:
        pid, text, layer = r["prompt_id"], r["text"], r["length_layer"]
        if not ID_RE.fullmatch(pid):
            violations.append(f"prompt_id {pid!r} is not p and five digits")
        # Recompute flags from the text: a hand-edited row must not hide a flag.
        if flags_for(text) or r.get("flags", "").strip():
            flagged += 1
            violations.append(f"{pid}: row still has a flag")
        by_text.setdefault(normalized_text(text), []).append(pid)

        count = word_count(text)
        stated = r.get("word_count_v2", "")
        if count == 0:
            violations.append(f"{pid}: no word left after textnorm_v2")
        elif stated != str(count):
            violations.append(f"{pid}: word_count_v2 {stated!r} does not match text ({count})")
        elif layer != ("passage" if layer == "passage" else layer_for(count, "sentence")):
            violations.append(f"{pid}: word count {count} does not match layer {layer}")
        elif layer == "passage" and count < PASSAGE_MIN_WORDS:
            violations.append(f"{pid}: passage has {count} words, needs {PASSAGE_MIN_WORDS}+")
        if count > MAX_WORDS:
            violations.append(f"{pid}: {count} words, over {MAX_WORDS}")

    for key, group in by_text.items():
        if key and len(group) > 1:
            violations.append(f"same normalized text in {', '.join(group)}")

    id_set = set(ids)
    for r in rows:
        if r["length_layer"] == "passage":
            for sid in _split_ids(r.get("sentence_ids", "")):
                if sid in id_set:
                    violations.append(
                        f"{r['prompt_id']}: passage and its sentence {sid} both listed"
                    )

    # Rule 10 (author, 2026-12-07): two passages must not share a sentence. A sentence recorded
    # inside two prompts could land in train via one and in test via the other, so the model
    # would be tested on speech it was trained on.
    owner: dict[str, str] = {}  # sentence id -> first passage that uses it
    for r in rows:
        if r["length_layer"] == "passage":
            for sid in _split_ids(r.get("sentence_ids", "")):
                first = owner.setdefault(sid, r["prompt_id"])
                if first != r["prompt_id"]:
                    violations.append(
                        f"passages {first} and {r['prompt_id']} share a sentence (rule 10)"
                    )

    per_layer = rows_per_layer(rows)
    for layer, needed in quota.items():
        if per_layer[layer] < needed:
            violations.append(f"layer {layer} has {per_layer[layer]} rows, quota {needed}")

    if previous_rows is not None:
        current = {r["prompt_id"]: r for r in rows}
        for old in previous_rows:
            row = current.get(old["prompt_id"])
            if row is None:
                violations.append(f"{old['prompt_id']}: row of the previous list is missing")
            elif row["text"] != old["text"]:
                violations.append(f"{old['prompt_id']}: text changed since the previous list")
        previous_ids = {r["prompt_id"] for r in previous_rows}
        highest = _highest_id(previous_rows)
        for r in rows:
            pid = r["prompt_id"]
            if pid not in previous_ids and ID_RE.fullmatch(pid) and int(pid[1:]) <= highest:
                violations.append(f"{pid}: new id is not above the previous highest p{highest:05d}")
    return violations, flagged


def rows_per_layer(rows: list[dict[str, str]]) -> dict[str, int]:
    """Row count for each known layer (zero when absent)."""
    counts = dict.fromkeys(LAYERS, 0)
    for r in rows:
        if r["length_layer"] in counts:
            counts[r["length_layer"]] += 1
    return counts


def cmd_check(args: argparse.Namespace) -> int:
    """prompts-check: prompt list CSV -> exit code and optional summary JSON."""
    path = Path(args.prompt_list)
    try:
        quota = parse_quota(args.quota)
        rows = _read_rows(path, COLUMNS)
        previous = (
            _read_rows(Path(args.previous_list), ["prompt_id", "text"])
            if args.previous_list
            else None
        )
    except (OSError, ValueError) as exc:
        print(f"cannot read input: {exc}", file=sys.stderr)
        return 1

    violations, flagged = check_rows(rows, quota, previous)
    for v in violations:
        print(v, file=sys.stderr)
    exit_code = 1 if violations else 0

    if args.summary_out:
        summary: dict[str, Any] = {
            "exit_code": exit_code,
            "list_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "rows_per_layer": rows_per_layer(rows),
            "flagged_rows": flagged,
        }
        out = Path(args.summary_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print("OK" if exit_code == 0 else f"{len(violations)} violation(s)")
    return exit_code


# ---------------------------------------------------------------------------
# CLI registration
# ---------------------------------------------------------------------------


def register(subparsers: Any) -> None:
    """Add ``prompts-extract`` and ``prompts-check`` to the dataset_v2 CLI."""
    extract = subparsers.add_parser(
        "prompts-extract", help="Markdown export directory -> candidate CSV"
    )
    extract.add_argument("--export_dir", required=True, help="Directory of .md files")
    extract.add_argument("--out_csv", required=True, help="Candidate CSV to write")
    extract.add_argument(
        "--existing_list",
        help="Final list or earlier candidate CSV: numbering continues after its highest id "
        "and candidates whose normalized text is already in it are skipped",
    )
    extract.set_defaults(func=cmd_extract)

    check = subparsers.add_parser("prompts-check", help="Check a prompt list against the rules")
    check.add_argument("--prompt_list", required=True, help="Prompt list CSV")
    check.add_argument(
        "--quota",
        default=DEFAULT_QUOTA,
        help=f"Minimum rows for {','.join(LAYERS)} (default: {DEFAULT_QUOTA})",
    )
    check.add_argument("--previous_list", help="The list before an extension")
    check.add_argument("--summary_out", help="Write a summary JSON here")
    check.set_defaults(func=cmd_check)
