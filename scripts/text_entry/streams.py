"""Scripted recognition streams and the field states they should produce (S3-M3 T3).

Why: S3-M3 compares ways of putting dictated text into a field before any ASR model is chosen
(S3-M5). A scripted stream stands in for recognition, so every way is driven by the same input
and its limits are known for both kinds of model output: `append_only` (shown text only grows)
and `revising` (interim words are later replaced). The streams, their rules and the expected
field states live in one module because each is checked against the others.

What was read from S3-M2 (``results/S3-M2_asr-candidate-survey/summary.csv`` and the shortlist
in ``docs/DECISIONS.md``, 2026-12-08): the shortlisted models' decoder type (A3) and whether
their output has punctuation and capitals (A5). Place 1 is `hybrid-decodable` with A5 `yes`;
place 2 is `hybrid` with A5 `no`; place 3 is a `transducer` with A5 `yes`; place 4 is
`hybrid-decodable` with A5 `unclear`; the control, Whisper, decodes whole windows of audio. The
survey records neither whether a model revises interim words nor whether it reports confirmed
words, so both kinds are kept: `append_only` covers a decoder that only adds tokens (a word
may still grow in pieces, "caf" then "café"), and `revising` one whose hypothesis is decoded
again and changes (expected of the control and of any rescoring decoder; not verified for the
shortlisted models). A model without punctuation and capitals (A5 `no`) shows lower-case,
unpunctuated interim text; `no_confirmed` covers the final result changing capitals and
punctuation across the whole sentence.

Files next to this module:

- ``streams/<stream_id>.json``: one stream. Keys ``stream_id``, ``kind`` (``append_only`` or
  ``revising``), ``prefix``, ``suffix`` and ``events`` in time order. Each event has ``t_ms``
  and ``type``, and by type:

  - ``interim``: ``sentence`` (index from 0), ``text`` (the sentence's whole current
    hypothesis), ``confirmed`` (how many of its leading words are confirmed) and, in a
    ``revising`` stream only, ``revision`` (the label of the change from the previous
    hypothesis of the same sentence, see ``classify_revision``);
  - ``final`` and ``polish``: ``sentence`` and ``text``;
  - ``caret_move``: ``chars_left``, how far the prototype moves the caret to the left.

- ``streams/probe.json``: the field and the three cases of the [R13] probe (T8).
- ``vocabulary.txt``: every word of the streams, the prefix, the suffix and the probe, one per
  line, normalized by ``normalize_word``. T4's ``redact`` replaces any other word.

Subcommands: ``streams-check`` (exit 1 on any rule broken) and ``expected`` (the field and
window content a way should show after each event).

Standard library only and Python 3.9 syntax (T4): the package also runs on the MacBook Pro with
the system ``python3``, outside the project's environment. ``from __future__ import
annotations`` keeps the ``X | None`` annotations unevaluated, so they are valid on 3.9.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any, NamedTuple

PACKAGE_DIR = Path(__file__).resolve().parent
STREAMS_DIR = PACKAGE_DIR / "streams"
PROBE_PATH = STREAMS_DIR / "probe.json"
VOCABULARY_PATH = PACKAGE_DIR / "vocabulary.txt"

# T1, "Every stream".
PREFIX = "Start of the note."
SUFFIX = "End of the note."

STANDARD_STREAMS = ("append_only", "revising")
RECORDED_ONLY_STREAMS = ("revising_fast", "caret_moved", "no_confirmed", "slow_polish")
STREAM_IDS = STANDARD_STREAMS + RECORDED_ONLY_STREAMS

# The change rules each stream follows. T1 defines revising_fast and caret_moved as `revising`
# with other timing or a caret move. no_confirmed revises its whole sentence at the final
# result, so it cannot be append_only. slow_polish is append_only, so that the only thing it
# adds over the standard streams is the late polish (a reading recorded in T3 of
# docs/tasks/S3-M3-text-entry.md).
STREAM_KINDS = {
    "append_only": "append_only",
    "revising": "revising",
    "revising_fast": "revising",
    "caret_moved": "revising",
    "no_confirmed": "revising",
    "slow_polish": "append_only",
}
KINDS = ("append_only", "revising")

# T1, "Ways"; the order of the ticket.
WAYS = (
    "floating_at_final",
    "floating_after_polish",
    "confirmed",
    "interim",
    "composing",
    "confirmed_with_window",
)
_WINDOW_WAYS = ("floating_at_final", "floating_after_polish", "confirmed_with_window")

# T1, "Ways": the methods each way is tested with when it replaces text already in the field.
WAY_METHODS = {
    "floating_at_final": ("keys", "ax"),
    "floating_after_polish": ("paste",),
    "confirmed": ("keys", "ax"),
    "interim": ("keys", "ax"),
    "composing": ("imk",),
    "confirmed_with_window": ("keys", "ax"),
}

# T1's six kinds of change in `revising`. `append` labels an update that adds one word and
# changes nothing, so that every interim of a revising stream carries a label that can be
# checked; `several_words` is T1's "one update that brings several words", where "one" is
# read as at least one: `revising` has three such updates.
REVISION_KINDS = (
    "replace_last",
    "replace_two_back",
    "shorten",
    "lengthen",
    "drop",
    "several_words",
)
REVISION_LABELS = ("append",) + REVISION_KINDS

# Characters T1 excludes: they open pickers or apply formatting in Slack, Notion and the Claude
# Code input. Line breaks and tabs are excluded because the prototypes never send Return or Tab.
EXCLUDED_CHARS = "@#/:*_>`"
LINE_BREAKS = "\n\r\t\v\f\x85\u2028\u2029"

# T1, `caret_moved`.
CARET_MOVE_CHARS = 5

# T1, "Normal pace" and `revising_fast`.
NORMAL_GAP_MS = (300, 1000)
FAST_GAP_MS = 30

EVENT_TYPES = ("interim", "final", "polish", "caret_move")
_EVENT_KEYS = {
    "interim": ({"t_ms", "type", "sentence", "text", "confirmed"}, {"revision"}),
    "final": ({"t_ms", "type", "sentence", "text"}, set()),
    "polish": ({"t_ms", "type", "sentence", "text"}, set()),
    "caret_move": ({"t_ms", "type", "chars_left"}, set()),
}

# A word for the vocabulary: letters and digits, joined by inner apostrophes or hyphens, so
# "it's", "follow-up" and "café" are one word each and punctuation is left out.
# The typographic apostrophe is written as an escape so it cannot be mistaken for a straight one.
WORD_RE = re.compile("[^\\W_]+(?:['\u2019-][^\\W_]+)*")

PROBE_CASES = ("prefix_word", "prefix_span", "dictated_word")
_PROBE_WORDS = {"prefix_word": 1, "prefix_span": 2, "dictated_word": 1}


class StreamFormatError(ValueError):
    """A stream or probe file that cannot be read as the format above."""


class Finding(NamedTuple):
    """One broken rule: the rule id printed in brackets, and what broke it."""

    rule: str
    message: str


@dataclass(frozen=True)
class Event:
    """One stream event. Fields a type does not use keep their empty defaults."""

    index: int
    t_ms: int
    type: str
    sentence: int = -1
    text: str = ""
    confirmed: int = 0
    revision: str = ""
    chars_left: int = 0


@dataclass(frozen=True)
class Stream:
    """A parsed stream file."""

    stream_id: str
    kind: str
    prefix: str
    suffix: str
    events: tuple[Event, ...]


# ---------------------------------------------------------------------------------------------
# Reading files
# ---------------------------------------------------------------------------------------------


def _is_int(value: Any) -> bool:
    # bool is a subclass of int; a `true` in the JSON is a typo, not a count.
    return isinstance(value, int) and not isinstance(value, bool)


def _parse_event(index: int, raw: Any) -> Event:
    if not isinstance(raw, dict):
        raise StreamFormatError(f"event {index} is not an object")
    etype = raw.get("type")
    if etype not in _EVENT_KEYS:
        raise StreamFormatError(f"event {index} has unknown type {etype!r}")
    required, optional = _EVENT_KEYS[etype]
    missing = required - set(raw)
    extra = set(raw) - required - optional
    if missing:
        raise StreamFormatError(f"event {index} ({etype}) lacks {sorted(missing)}")
    if extra:
        raise StreamFormatError(f"event {index} ({etype}) has unknown keys {sorted(extra)}")
    for key in ("t_ms", "sentence", "confirmed", "chars_left"):
        if key in raw and not _is_int(raw[key]):
            raise StreamFormatError(f"event {index}: {key} is not an integer")
    for key in ("text", "revision"):
        if key in raw and not isinstance(raw[key], str):
            raise StreamFormatError(f"event {index}: {key} is not a string")
    return Event(
        index=index,
        t_ms=raw["t_ms"],
        type=etype,
        sentence=raw.get("sentence", -1),
        text=raw.get("text", ""),
        confirmed=raw.get("confirmed", 0),
        revision=raw.get("revision", ""),
        chars_left=raw.get("chars_left", 0),
    )


def parse_stream(data: Any) -> Stream:
    """Turn a stream file's JSON into a ``Stream``; raises ``StreamFormatError``.

    Only the shape is checked here, so that ``expected`` also works on small fixture streams;
    the rules are in ``check_stream``.
    """
    if not isinstance(data, dict):
        raise StreamFormatError("the stream is not a JSON object")
    keys = {"stream_id", "kind", "prefix", "suffix", "events"}
    if set(data) != keys:
        raise StreamFormatError(f"stream keys must be {sorted(keys)}, got {sorted(data)}")
    for key in ("stream_id", "kind", "prefix", "suffix"):
        if not isinstance(data[key], str):
            raise StreamFormatError(f"{key} is not a string")
    if not isinstance(data["events"], list) or not data["events"]:
        raise StreamFormatError("events is not a non-empty list")
    events = tuple(_parse_event(i, raw) for i, raw in enumerate(data["events"]))
    return Stream(data["stream_id"], data["kind"], data["prefix"], data["suffix"], events)


def load_stream(path: Path) -> Stream:
    """Read and parse one stream file."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise StreamFormatError(f"cannot read {path.name}: {exc}") from exc
    return parse_stream(data)


def resolve_stream_path(name: str) -> Path:
    """A stream id names the package's file; anything else is a path."""
    if name in STREAM_IDS and not Path(name).exists():
        return STREAMS_DIR / f"{name}.json"
    return Path(name)


def load_vocabulary(path: Path = VOCABULARY_PATH) -> set[str]:
    """The vocabulary file's words; blank lines are ignored."""
    lines = path.read_text(encoding="utf-8").splitlines()
    return {line.strip() for line in lines if line.strip()}


def load_probe(path: Path = PROBE_PATH) -> dict[str, Any]:
    """Read the probe file; its rules are in ``check_probe``."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise StreamFormatError(f"cannot read {path.name}: {exc}") from exc
    if not isinstance(data, dict):
        raise StreamFormatError("the probe file is not a JSON object")
    return data


# ---------------------------------------------------------------------------------------------
# Words
# ---------------------------------------------------------------------------------------------


def split_words(text: str) -> list[str]:
    """A hypothesis's words, with their punctuation attached, as the recognizer shows them."""
    return text.split(" ") if text else []


def normalize_word(word: str) -> str:
    """The vocabulary form of a word: NFC, lower case, typographic apostrophe made straight.

    Lower case because an app's autocorrect may capitalize a word; the apostrophe because smart
    quotes may turn "it's" into "it’s". Either way the word is still test text.
    """
    return unicodedata.normalize("NFC", word).lower().replace("\u2019", "'")


def word_spans(text: str) -> list[tuple[int, int, str]]:
    """Each vocabulary word of a text as (start, end, word as written), in order.

    The one tokenizer for the vocabulary: T4's ``redact`` uses the spans to replace only the
    words not in ``vocabulary.txt`` and keep the text around them.
    """
    return [(m.start(), m.end(), m.group(0)) for m in WORD_RE.finditer(text)]


def vocabulary_words(text: str) -> list[str]:
    """The normalized vocabulary words of a text, in order, repeats kept."""
    return [normalize_word(word) for _, _, word in word_spans(text)]


def stream_texts(stream: Stream) -> list[tuple[str, str]]:
    """Every text a stream holds, each with a label naming where it is."""
    texts = [("prefix", stream.prefix), ("suffix", stream.suffix)]
    for ev in stream.events:
        if ev.type != "caret_move":
            texts.append((f"event {ev.index} ({ev.type})", ev.text))
    return texts


def probe_texts(probe: dict[str, Any]) -> list[tuple[str, str]]:
    """Every text of the probe file that ends up in a field."""
    texts = []
    for key in ("prefix", "sentence", "suffix", "field"):
        if isinstance(probe.get(key), str):
            texts.append((key, probe[key]))
    cases = probe.get("cases")
    for i, case in enumerate(cases if isinstance(cases, list) else []):
        if isinstance(case, dict):
            for key in ("target", "replacement", "expected"):
                if isinstance(case.get(key), str):
                    texts.append((f"case {i} {key}", case[key]))
    return texts


def collect_vocabulary(streams: list[Stream], probe: dict[str, Any]) -> set[str]:
    """The words ``vocabulary.txt`` must hold: those of the streams and of the probe."""
    words: set[str] = set()
    for stream in streams:
        for _, text in stream_texts(stream):
            words.update(vocabulary_words(text))
    for _, text in probe_texts(probe):
        words.update(vocabulary_words(text))
    return words


# ---------------------------------------------------------------------------------------------
# Revisions
# ---------------------------------------------------------------------------------------------


def classify_revision(prev: list[str], cur: list[str]) -> str | None:
    """Name the change from one hypothesis of a sentence to the next, or None if it has none.

    Each label is a single change, so that a stream's labels show exactly which kinds it
    exercises: words added at the end (`append` for one, `several_words` for more); one word
    removed (`drop`); or one word changed in place, where a word that only grows is
    `lengthen`, one that only loses its end is `shorten`, and any other change is
    `replace_last` on the last word or `replace_two_back` on the word two before the last.
    A change elsewhere, or two changes at once, has no label.
    """
    n, m = len(prev), len(cur)
    if m > n and cur[:n] == prev:
        return "append" if m == n + 1 else "several_words"
    if m == n - 1 and any(prev[:i] + prev[i + 1 :] == cur for i in range(n)):
        return "drop"
    if m == n and n > 0:
        diffs = [i for i in range(n) if prev[i] != cur[i]]
        if len(diffs) == 1:
            i = diffs[0]
            old, new = prev[i], cur[i]
            if new.startswith(old):
                return "lengthen"
            if old.startswith(new):
                return "shorten"
            if i == n - 1:
                return "replace_last"
            if i == n - 3:
                return "replace_two_back"
    return None


# ---------------------------------------------------------------------------------------------
# streams-check rules
# ---------------------------------------------------------------------------------------------


def _sentences(stream: Stream) -> dict[int, list[Event]]:
    """Events of each sentence, in file order."""
    out: dict[int, list[Event]] = {}
    for ev in stream.events:
        if ev.type != "caret_move":
            out.setdefault(ev.sentence, []).append(ev)
    return out


def _of_type(events: list[Event], etype: str) -> list[Event]:
    return [ev for ev in events if ev.type == etype]


def _check_format(stream: Stream) -> list[Finding]:
    """The shape every rule below relies on; T1 and T3 imply it without listing it."""
    out: list[Finding] = []

    def bad(message: str) -> None:
        out.append(Finding("format", message))

    if stream.stream_id not in STREAM_IDS:
        bad(f"stream_id {stream.stream_id!r} is not one of {list(STREAM_IDS)}")
    elif stream.kind != STREAM_KINDS[stream.stream_id]:
        bad(f"kind {stream.kind!r}, but {stream.stream_id} is {STREAM_KINDS[stream.stream_id]}")
    if stream.kind not in KINDS:
        bad(f"kind {stream.kind!r} is not one of {list(KINDS)}")
    if stream.prefix != PREFIX:
        bad(f"prefix is not {PREFIX!r}")
    if stream.suffix != SUFFIX:
        bad(f"suffix is not {SUFFIX!r}")
    for where, text in stream_texts(stream):
        # Words are split on single spaces, and the expected states join texts with one space,
        # so a text must be non-empty with no extra space; NFC so "é" is one character
        # everywhere (the pass condition compares in NFC too).
        if not text or text != text.strip(" ") or "  " in text:
            bad(f"{where}: empty, or extra spaces in {text!r}")
        if unicodedata.normalize("NFC", text) != text:
            bad(f"{where}: not in Unicode NFC")
    for ev in stream.events:
        if ev.type == "caret_move" and ev.chars_left <= 0:
            bad(f"event {ev.index}: chars_left must be positive")
        if ev.type == "interim" and not 0 <= ev.confirmed <= len(split_words(ev.text)):
            bad(f"event {ev.index}: confirmed {ev.confirmed} is outside 0..word count")
        if ev.type == "interim" and stream.stream_id == "no_confirmed" and ev.confirmed:
            bad(f"event {ev.index}: no_confirmed confirms no word before the final result")
    moves = _of_type(list(stream.events), "caret_move")
    if stream.stream_id == "caret_moved":
        # T1: five characters left, in the middle of the second sentence (index 1), that is
        # between two of its interim events.
        if len(moves) != 1:
            bad("caret_moved has exactly one caret_move event")
        for move in moves:
            if move.chars_left != CARET_MOVE_CHARS:
                bad(f"event {move.index}: the caret moves {CARET_MOVE_CHARS} characters left")
            before = [ev for ev in stream.events[: move.index] if ev.type == "interim"]
            after = [ev for ev in stream.events[move.index + 1 :] if ev.type == "interim"]
            if not (before and after and before[-1].sentence == 1 and after[0].sentence == 1):
                bad(f"event {move.index}: the caret move is not between sentence 1's interims")
    elif moves:
        bad("only caret_moved has a caret_move event")

    by_sentence = _sentences(stream)
    ids = sorted(by_sentence)
    if ids != list(range(len(ids))):
        bad(f"sentences must be numbered 0, 1, ...; got {ids}")
        return out
    prev_final = -1
    prev_polish = -1
    for s in ids:
        events = by_sentence[s]
        interims = _of_type(events, "interim")
        finals = _of_type(events, "final")
        polishes = _of_type(events, "polish")
        if not interims or len(finals) != 1 or len(polishes) != 1:
            bad(f"sentence {s} needs interims, one final and one polish")
            continue
        if not interims[-1].index < finals[0].index < polishes[0].index:
            bad(f"sentence {s}: its interims, final and polish are out of order")
        # Recognition is one sentence at a time; polish may lag, but in sentence order, so a
        # way never has to place a sentence before one already shown.
        if interims[0].index < prev_final:
            bad(f"sentence {s} starts before sentence {s - 1}'s final")
        if polishes[0].index < prev_polish:
            bad(f"sentence {s}'s polish comes before sentence {s - 1}'s")
        prev_final = finals[0].index
        prev_polish = polishes[0].index
    return out


def _check_characters(stream: Stream) -> list[Finding]:
    out = []
    for where, text in stream_texts(stream):
        if any(c in LINE_BREAKS for c in text):
            out.append(Finding("line_break", f"{where} has a line break or a tab"))
        found = sorted({c for c in text if c in EXCLUDED_CHARS})
        if found:
            out.append(Finding("excluded_char", f"{where} has {''.join(found)!r}"))
    return out


def _check_confirmed(stream: Stream) -> list[Finding]:
    """Confirmed words never change and their count never falls; the final keeps them."""
    out = []
    for s, events in _sentences(stream).items():
        prev_words: list[str] = []
        prev_c = 0
        for ev in _of_type(events, "interim"):
            words = split_words(ev.text)
            if ev.confirmed < prev_c:
                out.append(
                    Finding(
                        "confirmed_fell",
                        f"event {ev.index}: confirmed falls from {prev_c} to {ev.confirmed}",
                    )
                )
            if words[:prev_c] != prev_words[:prev_c]:
                out.append(
                    Finding(
                        "confirmed_changed",
                        f"event {ev.index}: a confirmed word of sentence {s} changes",
                    )
                )
            prev_words, prev_c = words, max(prev_c, ev.confirmed)
        finals = _of_type(events, "final")
        # no_confirmed confirms nothing, so its final may change every word (T3). The
        # exception is a safeguard only: _check_format holds no_confirmed's confirmed counts
        # at 0, so with the current file this rule could not fire there anyway.
        if finals and stream.stream_id != "no_confirmed":
            words = split_words(finals[0].text)
            if words[:prev_c] != prev_words[:prev_c]:
                out.append(
                    Finding(
                        "final_confirmed",
                        f"event {finals[0].index}: the final of sentence {s} does not start "
                        "with its confirmed words",
                    )
                )
    return out


def _check_timing(stream: Stream) -> list[Finding]:
    out = []
    fast = stream.stream_id == "revising_fast"
    lo, hi = NORMAL_GAP_MS
    # Index pairs rather than zip(strict=...), which Python 3.9 lacks.
    for i in range(1, len(stream.events)):
        prev, ev = stream.events[i - 1], stream.events[i]
        gap = ev.t_ms - prev.t_ms
        if gap < 0:
            out.append(Finding("time_order", f"event {ev.index} is earlier than {prev.index}"))
        if fast and gap != FAST_GAP_MS:
            out.append(Finding("gap", f"event {ev.index}: gap {gap} ms, not {FAST_GAP_MS} ms"))
        if not fast and not lo <= gap <= hi:
            out.append(Finding("gap", f"event {ev.index}: gap {gap} ms, not within {lo}-{hi} ms"))
    if stream.events[0].t_ms < 0:
        out.append(Finding("time_order", "the first event is before 0 ms"))
    return out


def _check_append_only(stream: Stream) -> list[Finding]:
    """T1's `append_only`: no shown character changes; complete words confirmed at once."""
    if stream.kind != "append_only":
        return []
    out = []
    grows = False
    several = False
    for events in _sentences(stream).values():
        shown = [ev for ev in events if ev.type in ("interim", "final")]
        for i in range(1, len(shown)):
            prev, ev = shown[i - 1], shown[i]
            if not ev.text.startswith(prev.text):
                out.append(Finding("append_only_changed", f"event {ev.index} changes shown text"))
        interims = _of_type(events, "interim")
        prev_count = 0
        for k, ev in enumerate(interims):
            words = split_words(ev.text)
            if not words:
                continue  # an empty text is a [format] finding; nothing to measure here
            nxt = shown[k + 1] if k + 1 < len(shown) else None
            nxt_words = split_words(nxt.text) if nxt else words
            # The last word is still growing when the next text has another word there.
            partial = len(nxt_words) >= len(words) and nxt_words[len(words) - 1] != words[-1]
            grows = grows or partial
            several = several or len(words) - prev_count >= 2
            prev_count = len(words)
            want = len(words) - 1 if partial else len(words)
            if ev.confirmed != want:
                out.append(
                    Finding(
                        "append_only_shape",
                        f"event {ev.index}: complete words are confirmed at once, so "
                        f"confirmed is {want}, not {ev.confirmed}",
                    )
                )
    if not grows:
        out.append(Finding("append_only_shape", "no word grows in pieces"))
    if not several:
        out.append(Finding("append_only_shape", "no update brings several words"))
    return out


def _check_revisions(stream: Stream) -> list[Finding]:
    """Every interim label matches its change; a revising stream has all six kinds."""
    out = []
    if stream.kind != "revising":
        for ev in stream.events:
            if ev.revision:
                message = f"event {ev.index}: a label in an {stream.kind} stream"
                out.append(Finding("revision_label", message))
        return out
    matched = set()
    for events in _sentences(stream).values():
        prev: list[str] = []
        for ev in _of_type(events, "interim"):
            cur = split_words(ev.text)
            actual = classify_revision(prev, cur)
            if ev.revision not in REVISION_LABELS:
                out.append(
                    Finding("revision_label", f"event {ev.index}: label {ev.revision!r} unknown")
                )
            elif ev.revision != actual:
                out.append(
                    Finding(
                        "revision_label",
                        f"event {ev.index}: labelled {ev.revision!r}, but the change is "
                        f"{actual or 'none of the labels'}",
                    )
                )
            else:
                matched.add(ev.revision)
            prev = cur
    missing = [k for k in REVISION_KINDS if k not in matched]
    if missing:
        out.append(Finding("revision_kinds", f"no correctly labelled {', '.join(missing)}"))
    return out


def _check_polish_timing(stream: Stream) -> list[Finding]:
    """T1's "Every stream": the first polish arrives while the last sentence's interim shows.

    T3 states the rule for the standard streams (two sentences). It is applied to every stream
    because T1 sets it for every stream, with slow_polish's own count: three sentences, the
    first one's polish arriving during the third.
    """
    want = 3 if stream.stream_id == "slow_polish" else 2
    by_sentence = _sentences(stream)
    if len(by_sentence) != want:
        return [Finding("polish_timing", f"{len(by_sentence)} sentences, not {want}")]
    last = by_sentence.get(want - 1, [])
    first_interims = _of_type(last, "interim")
    last_finals = _of_type(last, "final")
    polishes = _of_type(by_sentence.get(0, []), "polish")
    if not (first_interims and last_finals and polishes):
        return [Finding("polish_timing", "a sentence lacks its interim, final or polish")]
    if not first_interims[0].index < polishes[0].index < last_finals[0].index:
        return [
            Finding(
                "polish_timing",
                f"sentence 0's polish is not between sentence {want - 1}'s first interim "
                "and its final",
            )
        ]
    return []


def _has_class(name: str, text: str) -> bool:
    if name == "apostrophe":
        return "'" in text or "\u2019" in text
    if name == "capital":
        return any(c.isupper() for c in text)
    if name == "digit":
        return any(c in "0123456789" for c in text)
    if name == "non-ASCII letter":
        return any(c.isalpha() and not c.isascii() for c in text)
    return {"comma": ",", "period": ".", "question mark": "?", "hyphen": "-"}[name] in text


CHAR_CLASSES = (
    "apostrophe",
    "capital",
    "comma",
    "period",
    "question mark",
    "hyphen",
    "digit",
    "non-ASCII letter",
)


def _check_char_classes(stream: Stream) -> list[Finding]:
    """T1's character classes, in what recognition gives (finals) and what stays (polish)."""
    out = []
    for etype in ("final", "polish"):
        text = " ".join(ev.text for ev in stream.events if ev.type == etype)
        missing = [name for name in CHAR_CLASSES if not _has_class(name, text)]
        if missing:
            out.append(Finding("char_classes", f"the {etype} texts lack: {', '.join(missing)}"))
    return out


def _check_vocabulary(texts: list[tuple[str, str]], vocabulary: set[str]) -> list[Finding]:
    out = []
    for where, text in texts:
        unknown = sorted({w for w in vocabulary_words(text) if w not in vocabulary})
        if unknown:
            out.append(Finding("vocabulary", f"{where}: not in vocabulary.txt: {unknown}"))
    return out


def check_stream(stream: Stream, vocabulary: set[str]) -> list[Finding]:
    """Every rule of T3's ``streams-check`` for one stream; empty when it passes."""
    return (
        _check_format(stream)
        + _check_characters(stream)
        + _check_confirmed(stream)
        + _check_timing(stream)
        + _check_append_only(stream)
        + _check_revisions(stream)
        + _check_polish_timing(stream)
        + _check_char_classes(stream)
        + _check_vocabulary(stream_texts(stream), vocabulary)
    )


def check_probe(probe: dict[str, Any], vocabulary: set[str]) -> list[Finding]:
    """The probe file's rules (T8 cases); rule id ``probe`` plus the shared text rules.

    Offsets count characters of ``field``. Every character is in the Basic Multilingual Plane,
    so they are also the UTF-16 offsets that the Accessibility API's ranges use.
    """
    out: list[Finding] = []

    def bad(message: str) -> None:
        out.append(Finding("probe", message))

    for key in ("prefix", "sentence", "suffix", "field"):
        if not isinstance(probe.get(key), str):
            bad(f"{key} is not a string")
            return out
    if probe["prefix"] != PREFIX or probe["suffix"] != SUFFIX:
        bad("prefix or suffix differs from T1's")
    field = probe["field"]
    if field != f"{probe['prefix']} {probe['sentence']} {probe['suffix']}":
        bad("field is not prefix, sentence and suffix joined by one space")
    cases = probe.get("cases")
    if not isinstance(cases, list) or [
        c.get("case_id") if isinstance(c, dict) else None for c in cases
    ] != list(PROBE_CASES):
        bad(f"cases must be, in order, {list(PROBE_CASES)}")
        return out
    sentence_start = len(probe["prefix"]) + 1
    sentence_end = sentence_start + len(probe["sentence"])
    for case in cases:
        cid = case["case_id"]
        start, target, repl = case.get("start"), case.get("target"), case.get("replacement")
        if not (_is_int(start) and isinstance(target, str) and isinstance(repl, str)):
            bad(f"{cid}: start, target or replacement missing")
            continue
        end = start + len(target)
        if field[start:end] != target:
            bad(f"{cid}: field[{start}:{end}] is not {target!r}")
        in_prefix = 0 <= start and end <= len(probe["prefix"])
        in_sentence = sentence_start <= start and end <= sentence_end
        if (cid.startswith("prefix") and not in_prefix) or (
            cid == "dictated_word" and not in_sentence
        ):
            bad(f"{cid}: target is not in the part the case names")
        if len(split_words(target)) != _PROBE_WORDS[cid]:
            bad(f"{cid}: target must have {_PROBE_WORDS[cid]} word(s)")
        if case.get("expected") != field[:start] + repl + field[end:]:
            bad(f"{cid}: expected is not the field with the target replaced")
    texts = probe_texts(probe)
    for where, text in texts:
        if any(c in LINE_BREAKS for c in text):
            out.append(Finding("line_break", f"probe {where} has a line break or a tab"))
        if any(c in EXCLUDED_CHARS for c in text):
            out.append(Finding("excluded_char", f"probe {where} has an excluded character"))
        if any(ord(c) > 0xFFFF for c in text):
            bad(f"{where} has a character outside the Basic Multilingual Plane")
    return out + _check_vocabulary([(f"probe {w}", t) for w, t in texts], vocabulary)


# ---------------------------------------------------------------------------------------------
# Expected states
# ---------------------------------------------------------------------------------------------


def field_content(stream: Stream, dictated: str) -> str:
    """The field after preparation, with ``dictated`` at the caret.

    The preparation types the prefix, one space, one space and the suffix, and leaves the caret
    between the two spaces (the reading of T1's "each separated from the dictated text by one
    space, the caret between them" recorded in T3 of docs/tasks/S3-M3-text-entry.md). Each
    way then inserts only dictated text, so the field holds two spaces until the first word is
    shown. This is the text the run adds; ``_in_field`` places it in the field's own content.
    """
    return f"{stream.prefix} {dictated} {stream.suffix}"


def _in_field(inserted: str, before: str, caret: int | None) -> str:
    """``inserted`` placed in ``before`` (the field's content before preparation) at
    ``caret`` (default: the end of ``before``), as the prototypes prepare a field that already
    holds text."""
    at = len(before) if caret is None else caret
    if not 0 <= at <= len(before):
        raise ValueError(f"caret {at} is outside the field's content ({len(before)} characters)")
    return before[:at] + inserted + before[at:]


def final_content(stream: Stream, before: str = "", caret: int | None = None) -> str:
    """T1 pass condition 1: ``before`` with the prefix, the polished sentences joined by one
    space, and the suffix inserted at ``caret`` (default: the end of ``before``)."""
    texts: dict[int, str] = {}
    for ev in stream.events:
        # A polish replaces its sentence's final; a sentence never polished keeps its final.
        if ev.type == "final":
            texts.setdefault(ev.sentence, ev.text)
        elif ev.type == "polish":
            texts[ev.sentence] = ev.text
    dictated = " ".join(texts[s] for s in sorted(texts))
    return _in_field(field_content(stream, dictated), before, caret)


def _view(
    way: str, hyp: dict[int, tuple[str, int]], final: dict[int, str], polish: dict[int, str]
) -> tuple[str, str, str]:
    """The dictated part of the field, the window and the marked text after one event.

    Every window way follows one rule: the window shows, in sentence order, the dictated text
    that the field does not hold yet. The ways without a window show nothing outside the field.
    """
    field_parts: list[str] = []
    window_parts: list[str] = []
    marked = ""
    for s in sorted(set(hyp) | set(final) | set(polish)):
        text, confirmed = hyp.get(s, ("", 0))
        words = split_words(text)
        done = polish.get(s, final.get(s))  # the sentence's text once recognition ended
        if way in ("interim", "composing"):
            field_parts.append(done if done is not None else text)
            if way == "composing" and done is None:
                # The input method holds the open sentence as composing text until its final.
                marked = text
        elif way in ("confirmed", "confirmed_with_window"):
            if done is not None:
                field_parts.append(done)
            else:
                field_parts.append(" ".join(words[:confirmed]))
                window_parts.append(" ".join(words[confirmed:]))
        elif way == "floating_at_final":
            if done is not None:
                field_parts.append(done)
            else:
                window_parts.append(text)
        elif way == "floating_after_polish":
            # Pasted once, at polish; until then the final text, or the interim, waits in the
            # window.
            if s in polish:
                field_parts.append(polish[s])
            else:
                window_parts.append(final.get(s, text))
        else:
            raise ValueError(f"unknown way {way!r}")
    window = " ".join(p for p in window_parts if p) if way in _WINDOW_WAYS else ""
    return " ".join(p for p in field_parts if p), window, marked


def expected_states(
    stream: Stream, way: str, before: str = "", caret: int | None = None
) -> list[dict[str, Any]]:
    """For each event, the field and window content ``way`` should show after it.

    ``before`` and ``caret`` are the field's content before preparation and the caret in it,
    as for ``final_content``; by default the field starts empty.

    A `caret_move` changes no expected state: the ways should keep writing where the dictation
    started, whatever the caret does (a reading recorded in T3 of
    docs/tasks/S3-M3-text-entry.md; caret_moved is recorded-only and shows what each way
    actually does).
    """
    if way not in WAYS:
        raise ValueError(f"unknown way {way!r}")
    hyp: dict[int, tuple[str, int]] = {}
    final: dict[int, str] = {}
    polish: dict[int, str] = {}
    states = []
    for ev in stream.events:
        if ev.type == "interim":
            hyp[ev.sentence] = (ev.text, ev.confirmed)
        elif ev.type == "final":
            final[ev.sentence] = ev.text
        elif ev.type == "polish":
            polish[ev.sentence] = ev.text
        dictated, window, marked = _view(way, hyp, final, polish)
        states.append(
            {
                "event": ev.index,
                "t_ms": ev.t_ms,
                "type": ev.type,
                "field": _in_field(field_content(stream, dictated), before, caret),
                "window": window,
                "marked": marked,
            }
        )
    return states


def expected_report(
    stream: Stream, way: str, before: str = "", caret: int | None = None
) -> dict[str, Any]:
    """What ``expected`` prints: the prepared field, the states and the final content."""
    return {
        "stream_id": stream.stream_id,
        "way": way,
        "prepared": _in_field(field_content(stream, ""), before, caret),
        "states": expected_states(stream, way, before, caret),
        "final": final_content(stream, before, caret),
    }


# ---------------------------------------------------------------------------------------------
# Subcommands
# ---------------------------------------------------------------------------------------------


def check_stream_file(path: Path, vocabulary: set[str]) -> list[Finding]:
    """``check_stream`` on a file, plus: a file named after a stream id holds that stream.

    The prototypes and T4 find a stream by its id through ``resolve_stream_path``, so a file
    holding another stream would silently drive the wrong test.
    """
    try:
        stream = load_stream(path)
    except StreamFormatError as exc:
        return [Finding("format", str(exc))]
    findings = check_stream(stream, vocabulary)
    if path.stem in STREAM_IDS and stream.stream_id != path.stem:
        message = f"file {path.name} holds stream_id {stream.stream_id!r}"
        findings.insert(0, Finding("format", message))
    return findings


def _run_streams_check(args: argparse.Namespace) -> int:
    try:
        vocabulary = load_vocabulary(Path(args.vocabulary))
    except (OSError, ValueError) as exc:
        # A missing file has a strerror; a file that is not UTF-8 raises UnicodeDecodeError,
        # a ValueError without one.
        reason = getattr(exc, "strerror", None) or str(exc)
        print(f"{Path(args.vocabulary).name}: [format] cannot read the vocabulary: {reason}")
        return 1
    names = args.streams or list(STREAM_IDS)
    # With no stream named, check the whole package, the probe file included.
    probe_path = Path(args.probe) if args.probe else (None if args.streams else PROBE_PATH)
    problems = 0
    for name in names:
        path = resolve_stream_path(name)
        findings = check_stream_file(path, vocabulary)
        for f in findings:
            print(f"{path.name}: [{f.rule}] {f.message}")
        if not findings:
            print(f"{path.name}: ok")
        problems += len(findings)
    if probe_path is not None:
        try:
            findings = check_probe(load_probe(probe_path), vocabulary)
        except StreamFormatError as exc:
            findings = [Finding("probe", str(exc))]
        for f in findings:
            print(f"{probe_path.name}: [{f.rule}] {f.message}")
        if not findings:
            print(f"{probe_path.name}: ok")
        problems += len(findings)
    print(f"streams-check: {problems} problem(s)")
    return 1 if problems else 0


def _run_expected(args: argparse.Namespace) -> int:
    path = resolve_stream_path(args.stream)
    try:
        stream = load_stream(path)
    except StreamFormatError as exc:
        print(f"{path.name}: [format] {exc}", file=sys.stderr)
        return 1
    # ensure_ascii off so "café" reads as written.
    print(json.dumps(expected_report(stream, args.way), ensure_ascii=False, indent=2))
    return 0


def register(subparsers: Any) -> None:
    """Add the ``streams-check`` and ``expected`` subcommands."""
    p = subparsers.add_parser(
        "streams-check",
        help="Check stream files against T3's rules (exit 1 on any problem)",
        description="Check stream files against T3's rules. With no stream named, checks the "
        "six package streams and probe.json.",
    )
    p.add_argument("streams", nargs="*", help="Stream ids or paths to stream files")
    p.add_argument("--vocabulary", default=str(VOCABULARY_PATH), help="Vocabulary file")
    p.add_argument("--probe", default=None, help="Also check this probe file")
    p.set_defaults(func=_run_streams_check)

    p = subparsers.add_parser(
        "expected",
        help="Print the field and window content a way should show after each event",
    )
    p.add_argument("--way", required=True, choices=WAYS)
    p.add_argument("stream", help="Stream id or path to a stream file")
    p.set_defaults(func=_run_expected)
