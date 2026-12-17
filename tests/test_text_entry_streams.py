"""Tests for the scripted streams and expected field states (S3-M3 T3).

Each rule of ``streams-check`` is tested on a fixture stream made by copying one of the package's
own stream files and breaking that one rule, so the fixture passes every other rule's
preconditions (vocabulary, timing, sentence shape) without a second hand-made stream to keep in
step. ``expected`` is tested on two small hand-written streams, whose states for each way are
written out by hand below rather than computed.
"""

import ast
import copy
import json
import subprocess
import sys
import tomllib
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from text_entry import streams as st
from text_entry.cli import main

REPO_ROOT = Path(__file__).resolve().parents[1]
PACKAGE_DIR = REPO_ROOT / "scripts" / "text_entry"

Stream = dict[str, Any]
Mutation = Callable[[Stream], None]


def load_raw(stream_id: str) -> Stream:
    data: Stream = json.loads((st.STREAMS_DIR / f"{stream_id}.json").read_text(encoding="utf-8"))
    return data


def event(data: Stream, etype: str, sentence: int, text: str | None = None) -> dict[str, Any]:
    """The first event of a type and sentence, optionally with an exact text."""
    events: list[dict[str, Any]] = data["events"]
    for ev in events:
        if ev["type"] == etype and ev.get("sentence") == sentence:
            if text is None or ev["text"] == text:
                return ev
    raise LookupError((etype, sentence, text))


def run_cli(argv: list[str], capsys: pytest.CaptureFixture[str]) -> tuple[int, str]:
    code = main(argv)
    return code, capsys.readouterr().out


def check_mutated(
    base: str, mutate: Mutation, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> tuple[int, str]:
    """Run streams-check on a copy of a package stream after ``mutate``."""
    data = copy.deepcopy(load_raw(base))
    mutate(data)
    path = tmp_path / f"{base}.json"
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return run_cli(["streams-check", str(path)], capsys)


def set_text(etype: str, sentence: int, old: str, new: str) -> Mutation:
    def mutate(d: Stream) -> None:
        ev = event(d, etype, sentence)
        assert old in ev["text"]
        ev["text"] = ev["text"].replace(old, new, 1)

    return mutate


def _set(key: str, value: Any) -> Mutation:
    def mutate(d: Stream) -> None:
        d[key] = value

    return mutate


def _set_event(
    etype: str, sentence: int, key: str, value: Any, text: str | None = None
) -> Mutation:
    def mutate(d: Stream) -> None:
        event(d, etype, sentence, text)[key] = value

    return mutate


# ---------------------------------------------------------------------------------------------
# streams-check: the package files and T3's rules
# ---------------------------------------------------------------------------------------------


def test_streams_check_passes_on_the_package_files(capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run_cli(["streams-check"], capsys)
    assert code == 0, out
    for stream_id in st.STREAM_IDS:
        assert f"{stream_id}.json: ok" in out
    assert "probe.json: ok" in out


def _confirmed_changed(d: Stream) -> None:
    # "So" is confirmed by the next event; changing it here makes that event change it.
    event(d, "interim", 0, "So the")["text"] = "Oh the"


def _confirmed_fell(d: Stream) -> None:
    event(d, "interim", 0, "So the follow-up visit")["confirmed"] = 1


def _time_order(d: Stream) -> None:
    a, b = d["events"][3], d["events"][4]
    a["t_ms"], b["t_ms"] = b["t_ms"], a["t_ms"]


def _revision_label(d: Stream) -> None:
    event(d, "interim", 1, "Can we move it to the morning if")["revision"] = "lengthen"


def _polish_count(d: Stream) -> None:
    d["events"] = [ev for ev in d["events"] if ev.get("sentence") == 0]


def _polish_early(d: Stream) -> None:
    # Polish 0 right after final 0, before sentence 1 starts: two sentences, wrong place.
    events = d["events"]
    polish = event(d, "polish", 0)
    events.remove(polish)
    at = events.index(event(d, "final", 0)) + 1
    polish["t_ms"] = events[at - 1]["t_ms"] + 300
    events.insert(at, polish)


def _gap_after_last(gap: int) -> Mutation:
    def mutate(d: Stream) -> None:
        d["events"][-1]["t_ms"] = d["events"][-2]["t_ms"] + gap

    return mutate


def _keep_sentences_0_1(d: Stream) -> None:
    # slow_polish needs three sentences; with two its polish rule must fail.
    d["events"] = [ev for ev in d["events"] if ev.get("sentence") in (0, 1)]


RULE_CASES: list[tuple[str, str, Mutation]] = [
    ("confirmed_changed", "revising", _confirmed_changed),
    ("confirmed_fell", "revising", _confirmed_fell),
    ("final_confirmed", "revising", set_text("final", 0, "So the", "Oh the")),
    ("time_order", "revising", _time_order),
    ("append_only_changed", "append_only", _set_event("interim", 0, "text", "So thee", "So the")),
    ("revision_label", "revising", _revision_label),
    ("polish_timing", "revising", _polish_count),
    ("polish_timing", "revising", _polish_early),
    ("gap", "revising", _gap_after_last(299)),
    ("gap", "revising", _gap_after_last(1001)),
    ("gap", "revising_fast", _gap_after_last(31)),
    ("vocabulary", "revising", set_text("polish", 1, "raining", "snowing")),
    ("polish_timing", "slow_polish", _keep_sentences_0_1),
    ("time_order", "revising", _set_event("interim", 0, "t_ms", -1, "So")),
]


@pytest.mark.parametrize(
    ("rule", "base", "mutate"),
    RULE_CASES,
    ids=[f"{i}-{rule}-{base}" for i, (rule, base, _) in enumerate(RULE_CASES)],
)
def test_streams_check_fails_each_rule(
    rule: str, base: str, mutate: Mutation, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = check_mutated(base, mutate, tmp_path, capsys)
    assert code == 1
    assert f"[{rule}]" in out, out


@pytest.mark.parametrize("char", list(st.LINE_BREAKS), ids=[hex(ord(c)) for c in st.LINE_BREAKS])
def test_streams_check_fails_each_line_break(
    char: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = check_mutated("revising", set_text("polish", 1, " ", char), tmp_path, capsys)
    assert code == 1
    assert "[line_break]" in out, out


@pytest.mark.parametrize("char", list(st.EXCLUDED_CHARS))
def test_streams_check_fails_each_excluded_char(
    char: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    mutate = set_text("polish", 1, "Can we", f"Can we{char}")
    code, out = check_mutated("revising", mutate, tmp_path, capsys)
    assert code == 1
    assert "[excluded_char] event" in out and repr(char) in out, out


@pytest.mark.parametrize("kind", st.REVISION_KINDS)
def test_streams_check_fails_each_missing_revision_kind(
    kind: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Relabel every update of this kind, so the stream no longer shows it correctly labelled.
    def mutate(d: Stream) -> None:
        for ev in d["events"]:
            if ev.get("revision") == kind:
                ev["revision"] = "append"

    code, out = check_mutated("revising", mutate, tmp_path, capsys)
    assert code == 1
    assert f"[revision_kinds] no correctly labelled {kind}\n" in out, out


# How to take each character class out of a text of the package streams.
CLASS_REMOVERS: dict[str, Callable[[str], str]] = {
    "apostrophe": lambda t: t.replace("it's", "it is"),
    "capital": lambda t: t.lower(),
    "comma": lambda t: t.replace(",", ""),
    "period": lambda t: t.replace(".", "!"),
    "question mark": lambda t: t.replace("?", "!"),
    "hyphen": lambda t: t.replace("follow-up", "follow up"),
    "digit": lambda t: t.replace("3", "three"),
    "non-ASCII letter": lambda t: t.replace("é", "e"),
}


def test_class_removers_cover_every_class() -> None:
    assert set(CLASS_REMOVERS) == set(st.CHAR_CLASSES)


@pytest.mark.parametrize("etype", ["final", "polish"])
@pytest.mark.parametrize("name", st.CHAR_CLASSES)
def test_streams_check_fails_each_missing_char_class(
    name: str, etype: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    def mutate(d: Stream) -> None:
        for ev in d["events"]:
            if ev["type"] == etype:
                ev["text"] = CLASS_REMOVERS[name](ev["text"])

    code, out = check_mutated("revising", mutate, tmp_path, capsys)
    assert code == 1
    assert f"[char_classes] the {etype} texts lack: {name}\n" in out, out


# ---------------------------------------------------------------------------------------------
# streams-check: shape, append_only shape, caret_moved, file names, probe
# ---------------------------------------------------------------------------------------------


def _renumber_sentence_1(d: Stream) -> None:
    for ev in d["events"]:
        if ev.get("sentence") == 1:
            ev["sentence"] = 2


def _drop_polish_1(d: Stream) -> None:
    d["events"].remove(event(d, "polish", 1))


def _swap_final_polish_0(d: Stream) -> None:
    final, polish = event(d, "final", 0), event(d, "polish", 0)
    final["type"], polish["type"] = "polish", "final"


def _sentence_1_before_final_0(d: Stream) -> None:
    events = d["events"]
    i, j = events.index(event(d, "final", 0)), events.index(event(d, "interim", 1))
    events[i], events[j] = events[j], events[i]
    events[i]["t_ms"], events[j]["t_ms"] = events[j]["t_ms"], events[i]["t_ms"]


def _swap_polish_1_2(d: Stream) -> None:
    events = d["events"]
    i, j = events.index(event(d, "polish", 1)), events.index(event(d, "polish", 2))
    events[i]["sentence"], events[j]["sentence"] = 2, 1
    events[i]["text"], events[j]["text"] = events[j]["text"], events[i]["text"]


def _add_caret_move(d: Stream) -> None:
    d["events"][3]["type"] = "caret_move"
    for key in ("sentence", "text", "confirmed", "revision"):
        d["events"][3].pop(key, None)
    d["events"][3]["chars_left"] = 5


def _caret_move(key: str, value: Any) -> Mutation:
    def mutate(d: Stream) -> None:
        for ev in d["events"]:
            if ev["type"] == "caret_move":
                ev[key] = value

    return mutate


def _caret_move_in_sentence_0(d: Stream) -> None:
    events = d["events"]
    move = next(ev for ev in events if ev["type"] == "caret_move")
    events.remove(move)
    events.insert(3, move)


def _delete_key(key: str) -> Mutation:
    def mutate(d: Stream) -> None:
        del d["events"][0][key]

    return mutate


def _decomposed(d: Stream) -> None:
    ev = event(d, "polish", 0)
    ev["text"] = ev["text"].replace("é", "é")


def _duplicate_caret_move(d: Stream) -> None:
    events = d["events"]
    i = next(i for i, ev in enumerate(events) if ev["type"] == "caret_move")
    events.insert(i + 1, dict(events[i]))


def _remove_caret_move(d: Stream) -> None:
    d["events"] = [ev for ev in d["events"] if ev["type"] != "caret_move"]


FORMAT_CASES: list[tuple[str, Mutation, str]] = [
    ("revising", _set("stream_id", "other"), "is not one of"),
    ("revising", _set("kind", "append_only"), "but revising is revising"),
    ("revising", _set("kind", "other"), "kind 'other' is not one of"),
    ("revising", _set("prefix", "Start of a note."), "prefix is not"),
    ("revising", _set("suffix", "End of a note."), "suffix is not"),
    ("revising", set_text("polish", 1, "Can we", "Can  we"), "extra spaces"),
    ("revising", _decomposed, "not in Unicode NFC"),
    ("revising", _set_event("interim", 0, "confirmed", 5, "So"), "outside 0..word count"),
    ("no_confirmed", _set_event("interim", 0, "confirmed", 1, "so"), "confirms no word"),
    ("revising", _add_caret_move, "only caret_moved has a caret_move"),
    ("caret_moved", _caret_move("chars_left", 4), "moves 5 characters left"),
    ("caret_moved", _caret_move("chars_left", -1), "chars_left must be positive"),
    ("caret_moved", _caret_move_in_sentence_0, "not between sentence 1's interims"),
    ("revising", _renumber_sentence_1, "sentences must be numbered"),
    ("revising", _drop_polish_1, "needs interims, one final and one polish"),
    ("revising", _swap_final_polish_0, "out of order"),
    ("revising", _sentence_1_before_final_0, "starts before sentence 0's final"),
    ("slow_polish", _swap_polish_1_2, "sentence 2's polish comes before sentence 1's"),
    ("revising", _set_event("final", 0, "type", "bogus"), "unknown type"),
    ("revising", _delete_key("confirmed"), "lacks ['confirmed']"),
    ("revising", _set_event("interim", 0, "extra", 1, "So"), "unknown keys"),
    ("revising", _set_event("interim", 0, "t_ms", "0", "So"), "t_ms is not an integer"),
    ("revising", _set_event("interim", 0, "confirmed", True, "So"), "not an integer"),
    ("revising", _set("events", []), "non-empty list"),
    ("caret_moved", _duplicate_caret_move, "exactly one caret_move"),
    ("caret_moved", _remove_caret_move, "exactly one caret_move"),
]


@pytest.mark.parametrize(
    ("base", "mutate", "message"),
    FORMAT_CASES,
    ids=[f"{i}-{m}" for i, (_, _, m) in enumerate(FORMAT_CASES)],
)
def test_streams_check_fails_each_format_rule(
    base: str, mutate: Mutation, message: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = check_mutated(base, mutate, tmp_path, capsys)
    assert code == 1
    assert "[format]" in out and message in out, out


def test_streams_check_reports_an_empty_append_only_text(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # An empty text once made the append_only shape check index an empty word list.
    mutate = _set_event("interim", 0, "text", "", "So")
    code, out = check_mutated("append_only", mutate, tmp_path, capsys)
    assert code == 1
    assert "[format] event 0 (interim): empty" in out, out


def _word_by_word(d: Stream) -> None:
    """Rebuild every interim to add one complete word at a time, polish 0 kept mid-sentence 1."""
    finals = {ev["sentence"]: ev["text"] for ev in d["events"] if ev["type"] == "final"}
    polishes = {ev["sentence"]: ev["text"] for ev in d["events"] if ev["type"] == "polish"}
    events: list[dict[str, Any]] = []
    for s in sorted(finals):
        words = finals[s].split(" ")
        for k in range(1, len(words) + 1):
            text = " ".join(words[:k])
            events.append({"type": "interim", "sentence": s, "text": text, "confirmed": k})
            if s == 1 and k == 1:
                events.append({"type": "polish", "sentence": 0, "text": polishes[0]})
        events.append({"type": "final", "sentence": s, "text": finals[s]})
    events.append({"type": "polish", "sentence": 1, "text": polishes[1]})
    for i, ev in enumerate(events):
        ev["t_ms"] = 500 * i
    d["events"] = events


APPEND_ONLY_CASES: list[tuple[Mutation, str]] = [
    (
        lambda d: d["events"].remove(
            event(d, "interim", 0, "So the follow-up visit is at the caf")
        ),
        "no word grows in pieces",
    ),
    (_word_by_word, "no update brings several words"),
    (
        _set_event("interim", 0, "confirmed", 1, "So the"),
        "complete words are confirmed at once, so confirmed is 2, not 1",
    ),
]


@pytest.mark.parametrize(("mutate", "message"), APPEND_ONLY_CASES)
def test_streams_check_fails_each_append_only_shape_rule(
    mutate: Mutation, message: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = check_mutated("append_only", mutate, tmp_path, capsys)
    assert code == 1
    assert "[append_only_shape]" in out and message in out, out


def test_streams_check_fails_a_file_holding_another_stream(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "revising.json"
    path.write_text(json.dumps(load_raw("append_only")), encoding="utf-8")
    code, out = run_cli(["streams-check", str(path)], capsys)
    assert code == 1
    assert "[format] file revising.json holds stream_id 'append_only'" in out, out


def test_streams_check_fails_on_a_missing_vocabulary(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "vocabulary.txt"
    code, out = run_cli(["streams-check", "--vocabulary", str(missing)], capsys)
    assert code == 1
    assert "vocabulary.txt: [format] cannot read the vocabulary" in out, out


def _probe_case(case_id: str, key: str, value: Any) -> Callable[[dict[str, Any]], None]:
    def mutate(p: dict[str, Any]) -> None:
        next(c for c in p["cases"] if c["case_id"] == case_id)[key] = value

    return mutate


def _probe_shift_start(p: dict[str, Any]) -> None:
    p["cases"][2]["start"] += 1


def _probe_swap_cases(p: dict[str, Any]) -> None:
    p["cases"][0], p["cases"][1] = p["cases"][1], p["cases"][0]


def _probe_target_in_prefix(p: dict[str, Any]) -> None:
    case = p["cases"][2]
    case["start"], case["target"] = 13, "note"
    case["expected"] = p["field"][:13] + case["replacement"] + p["field"][17:]


def _probe_one_word_span(p: dict[str, Any]) -> None:
    case = p["cases"][1]
    case["target"] = "Start"
    case["expected"] = case["replacement"] + p["field"][5:]


def _probe_set(key: str, value: Any) -> Callable[[dict[str, Any]], None]:
    def mutate(p: dict[str, Any]) -> None:
        p[key] = value

    return mutate


def _probe_replacement(value: str) -> Callable[[dict[str, Any]], None]:
    def mutate(p: dict[str, Any]) -> None:
        case = p["cases"][2]
        case["replacement"] = value
        end = case["start"] + len(case["target"])
        case["expected"] = p["field"][: case["start"]] + value + p["field"][end:]

    return mutate


def _probe_delete(key: str) -> Callable[[dict[str, Any]], None]:
    def mutate(p: dict[str, Any]) -> None:
        del p["cases"][2][key]

    return mutate


PROBE_CASES: list[tuple[Callable[[dict[str, Any]], None], str, str]] = [
    (_probe_shift_start, "probe", "is not 'visit'"),
    (_probe_case("prefix_word", "expected", "x"), "probe", "expected is not the field"),
    (_probe_swap_cases, "probe", "cases must be, in order"),
    (_probe_target_in_prefix, "probe", "not in the part the case names"),
    (_probe_one_word_span, "probe", "must have 2 word(s)"),
    (_probe_set("prefix", "Start of a note."), "probe", "prefix or suffix differs"),
    (_probe_set("field", "Start of the note."), "probe", "field is not prefix"),
    (_probe_set("sentence", 5), "probe", "sentence is not a string"),
    (_probe_replacement("meet\U0001f600ing"), "probe", "Basic Multilingual Plane"),
    (_probe_replacement("meeting#"), "excluded_char", "has an excluded character"),
    (_probe_replacement("gathering"), "vocabulary", "gathering"),
    (_probe_replacement("meet\ning"), "line_break", "has a line break or a tab"),
    (_probe_delete("start"), "probe", "start, target or replacement missing"),
    (_probe_delete("target"), "probe", "start, target or replacement missing"),
    (_probe_delete("replacement"), "probe", "start, target or replacement missing"),
]


@pytest.mark.parametrize(
    ("mutate", "rule", "message"),
    PROBE_CASES,
    ids=[f"{i}-{rule}" for i, (_, rule, _) in enumerate(PROBE_CASES)],
)
def test_streams_check_fails_each_probe_rule(
    mutate: Callable[[dict[str, Any]], None],
    rule: str,
    message: str,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    probe = copy.deepcopy(st.load_probe())
    mutate(probe)
    path = tmp_path / "probe.json"
    path.write_text(json.dumps(probe, ensure_ascii=False), encoding="utf-8")
    code, out = run_cli(["streams-check", "revising", "--probe", str(path)], capsys)
    assert code == 1
    assert f"probe.json: [{rule}]" in out and message in out, out


def test_vocabulary_holds_exactly_the_stream_and_probe_words() -> None:
    # Exactly, so that no word other than test text can slip into the list redact trusts.
    streams = [st.load_stream(st.STREAMS_DIR / f"{i}.json") for i in st.STREAM_IDS]
    assert st.load_vocabulary() == st.collect_vocabulary(streams, st.load_probe())


# ---------------------------------------------------------------------------------------------
# expected
# ---------------------------------------------------------------------------------------------

P = "Start of the note."
S = "End of the note."


def F(dictated: str) -> str:
    return f"{P} {dictated} {S}"


EMPTY = f"{P}  {S}"

FIXTURE_ONE: Stream = {
    "stream_id": "fixture",
    "kind": "append_only",
    "prefix": P,
    "suffix": S,
    "events": [
        {"t_ms": 0, "type": "interim", "sentence": 0, "text": "We met at", "confirmed": 2},
        {"t_ms": 500, "type": "final", "sentence": 0, "text": "We met at noon."},
        {"t_ms": 1000, "type": "polish", "sentence": 0, "text": "We met at noon today."},
    ],
}

# Per way: (field, window, marked) after each of the three events.
HAND_ONE: dict[str, list[tuple[str, str, str]]] = {
    "interim": [
        (F("We met at"), "", ""),
        (F("We met at noon."), "", ""),
        (F("We met at noon today."), "", ""),
    ],
    "composing": [
        (F("We met at"), "", "We met at"),
        (F("We met at noon."), "", ""),
        (F("We met at noon today."), "", ""),
    ],
    "confirmed": [
        (F("We met"), "", ""),
        (F("We met at noon."), "", ""),
        (F("We met at noon today."), "", ""),
    ],
    "confirmed_with_window": [
        (F("We met"), "at", ""),
        (F("We met at noon."), "", ""),
        (F("We met at noon today."), "", ""),
    ],
    "floating_at_final": [
        (EMPTY, "We met at", ""),
        (F("We met at noon."), "", ""),
        (F("We met at noon today."), "", ""),
    ],
    "floating_after_polish": [
        (EMPTY, "We met at", ""),
        (EMPTY, "We met at noon.", ""),
        (F("We met at noon today."), "", ""),
    ],
}

# Two sentences, the first one's polish arriving while the second's interim text is shown.
FIXTURE_TWO: Stream = {
    "stream_id": "fixture",
    "kind": "append_only",
    "prefix": P,
    "suffix": S,
    "events": [
        {"t_ms": 0, "type": "interim", "sentence": 0, "text": "We met", "confirmed": 1},
        {"t_ms": 500, "type": "final", "sentence": 0, "text": "We met."},
        {"t_ms": 1000, "type": "interim", "sentence": 1, "text": "It was", "confirmed": 1},
        {"t_ms": 1500, "type": "polish", "sentence": 0, "text": "We met today."},
        {"t_ms": 2000, "type": "final", "sentence": 1, "text": "It was fun."},
        {"t_ms": 2500, "type": "polish", "sentence": 1, "text": "It was great fun."},
    ],
}

DONE_ONE = F("We met today. It was fun.")
DONE_TWO = F("We met today. It was great fun.")
HAND_TWO: dict[str, list[tuple[str, str, str]]] = {
    "interim": [
        (F("We met"), "", ""),
        (F("We met."), "", ""),
        (F("We met. It was"), "", ""),
        (F("We met today. It was"), "", ""),
        (DONE_ONE, "", ""),
        (DONE_TWO, "", ""),
    ],
    "composing": [
        (F("We met"), "", "We met"),
        (F("We met."), "", ""),
        (F("We met. It was"), "", "It was"),
        (F("We met today. It was"), "", "It was"),
        (DONE_ONE, "", ""),
        (DONE_TWO, "", ""),
    ],
    "confirmed": [
        (F("We"), "", ""),
        (F("We met."), "", ""),
        (F("We met. It"), "", ""),
        (F("We met today. It"), "", ""),
        (DONE_ONE, "", ""),
        (DONE_TWO, "", ""),
    ],
    "confirmed_with_window": [
        (F("We"), "met", ""),
        (F("We met."), "", ""),
        (F("We met. It"), "was", ""),
        (F("We met today. It"), "was", ""),
        (DONE_ONE, "", ""),
        (DONE_TWO, "", ""),
    ],
    "floating_at_final": [
        (EMPTY, "We met", ""),
        (F("We met."), "", ""),
        (F("We met."), "It was", ""),
        (F("We met today."), "It was", ""),
        (DONE_ONE, "", ""),
        (DONE_TWO, "", ""),
    ],
    "floating_after_polish": [
        (EMPTY, "We met", ""),
        (EMPTY, "We met.", ""),
        (EMPTY, "We met. It was", ""),
        (F("We met today."), "It was", ""),
        (F("We met today."), "It was fun.", ""),
        (DONE_TWO, "", ""),
    ],
}


def test_hand_states_cover_every_way() -> None:
    assert set(HAND_ONE) == set(st.WAYS) == set(HAND_TWO)


@pytest.mark.parametrize("way", st.WAYS)
@pytest.mark.parametrize(
    ("fixture", "hand", "final"),
    [
        (FIXTURE_ONE, HAND_ONE, F("We met at noon today.")),
        (FIXTURE_TWO, HAND_TWO, DONE_TWO),
    ],
    ids=["one_sentence", "two_sentences"],
)
def test_expected_gives_the_hand_written_states(
    way: str,
    fixture: Stream,
    hand: dict[str, list[tuple[str, str, str]]],
    final: str,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    path = tmp_path / "fixture.json"
    path.write_text(json.dumps(fixture), encoding="utf-8")
    code, out = run_cli(["expected", "--way", way, str(path)], capsys)
    assert code == 0
    report = json.loads(out)
    got = [(s["field"], s["window"], s["marked"]) for s in report["states"]]
    assert got == hand[way]
    assert report["prepared"] == EMPTY
    assert report["final"] == final


def test_expected_places_the_states_in_a_field_that_holds_text() -> None:
    stream = st.parse_stream(FIXTURE_ONE)
    states = st.expected_states(stream, "interim", before="ab", caret=1)
    assert [s["field"] for s in states] == [
        "a" + F("We met at") + "b",
        "a" + F("We met at noon.") + "b",
        "a" + F("We met at noon today.") + "b",
    ]
    assert st.final_content(stream, "ab", 1) == states[-1]["field"]
    assert st.expected_states(stream, "interim", before="ab")[0]["field"] == "ab" + F("We met at")


# ---------------------------------------------------------------------------------------------
# Public helpers for T4
# ---------------------------------------------------------------------------------------------


def test_word_spans_give_each_word_with_its_place() -> None:
    text = "It’s the follow-up at 3, café?"
    assert st.word_spans(text) == [
        (0, 4, "It’s"),
        (5, 8, "the"),
        (9, 18, "follow-up"),
        (19, 21, "at"),
        (22, 23, "3"),
        (25, 29, "café"),
    ]
    assert st.vocabulary_words(text)[0] == "it's"


def test_way_methods_follow_t1() -> None:
    assert st.WAY_METHODS == {
        "floating_at_final": ("keys", "ax"),
        "floating_after_polish": ("paste",),
        "confirmed": ("keys", "ax"),
        "interim": ("keys", "ax"),
        "composing": ("imk",),
        "confirmed_with_window": ("keys", "ax"),
    }
    # T1: ten combinations of way and method in all.
    assert sum(len(m) for m in st.WAY_METHODS.values()) == 10


# ---------------------------------------------------------------------------------------------
# Command line and portability
# ---------------------------------------------------------------------------------------------


def test_streams_check_help_exits_zero() -> None:
    # As the author runs it: from the repository root, by module path.
    proc = subprocess.run(
        [sys.executable, "-m", "scripts.text_entry", "streams-check", "--help"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr


SYSTEM_PYTHON = Path("/usr/bin/python3")


@pytest.mark.skipif(not SYSTEM_PYTHON.exists(), reason="no system python3 on this machine")
def test_streams_check_runs_on_the_system_python() -> None:
    # T4: the MacBook Pro runs this package with the system python3 (3.9 with the Command Line
    # Tools), outside the project's environment, so no PYTHONPATH and isolated user site.
    proc = subprocess.run(
        [str(SYSTEM_PYTHON), "-s", "-m", "scripts.text_entry", "streams-check"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
        env={"PATH": "/usr/bin:/bin"},
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "streams-check: 0 problem(s)" in proc.stdout


def test_package_is_python39_standard_library_only() -> None:
    # T4: the package runs on the MacBook Pro's system python3 (3.9) without the project's
    # environment, so no newer syntax and no third-party import.
    for path in sorted(PACKAGE_DIR.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), feature_version=(3, 9))
        for node in ast.walk(tree):
            names: list[str] = []
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names = [node.module]
            for name in names:
                top = name.split(".")[0]
                assert top in sys.stdlib_module_names or top == "__future__", (path.name, name)


def test_package_data_ships_the_stream_files() -> None:
    # A non-editable install copies only the data files pyproject.toml lists; every data file
    # the package reads must match one of its patterns.
    config = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    patterns = config["tool"]["setuptools"]["package-data"]["text_entry"]
    data_files = [st.VOCABULARY_PATH, st.PROBE_PATH] + [
        st.STREAMS_DIR / f"{i}.json" for i in st.STREAM_IDS
    ]
    for path in data_files:
        relative = path.relative_to(PACKAGE_DIR)
        assert any(relative.match(pattern) for pattern in patterns), relative


def test_streams_check_fails_on_a_vocabulary_that_is_not_utf8(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    bad = tmp_path / "vocabulary.txt"
    bad.write_bytes(b"caf\xe9\n")  # Latin-1, not UTF-8
    code, out = run_cli(["streams-check", "--vocabulary", str(bad)], capsys)
    assert code == 1
    assert "vocabulary.txt: [format] cannot read the vocabulary: " in out, out
