"""The summary tables of the S3-M3 text entry tests (S3-M3 T4, used by T10 and T11).

Why: T11's ``summary.md`` states what the records show, and T12's decision rests on it, so the
tables come from one program reading the verdicts, not from hand counting. ``summarize <runs
dir> --plan <runs_plan.csv>`` writes, into the runs directory's parent (``<results>/``) unless
``--out-dir`` says otherwise:

- ``support.csv``: one row per standard row of the plan, that is per app, way, method and stream
  kind (each such combination has one standard stream, so one run key). An `ax` fallback row is
  such a row too, for its one stream kind. ``status`` is T1's status of that row; ``way_status``
  is the way's status in that app for that stream kind by T1's "one of its methods" rule, so it
  counts the fallback row.
- ``other_runs.csv``: one row per other planned run (recorded-only streams, ``zh_input``,
  ``secure``), probe runs aside: its conditions, the first that kept it from passing, and for
  ``secure`` whether it failed safely (``check.py``).
- ``probe.csv``: one row per probe run and case.
- ``sessions.csv``: one row per ``session.json``, the pilot included and marked, since it is a
  session that was held; its runs are in no other file.
- ``summary_tables.md``: the tables of ``summary.md`` (T11), way by app for each stream kind,
  and the probe by app and route.

Readings made here (T4 leaves them open):

- Pilot sessions (id ending ``_pilot``) are left out of every count: their verdicts are skipped
  before anything is counted. So is every verdict whose machine is not ``macbook_pro``: Mac mini
  smoke runs (T5-T8) never count (T1, Machines); how many were skipped is printed.
- Every verdict is checked against ``check.check_verdict`` before it is read.
- The attempts that decide a run key are its non-``invalid`` attempts at the prototype commit of
  its latest non-``invalid`` attempt (T10: "the status uses the attempts at the last commit");
  ``attempts`` counts every attempt, ``invalid`` ones included.
- A run key with no deciding attempt is ``not run`` in every file (its status in
  ``support.csv``, its verdict in ``other_runs.csv`` and ``probe.csv``); ``invalid_attempts``
  says how many invalid attempts it has. A way's status is the best of its methods':
  ``supported``, then ``supported, latency not measured``, then ``not supported``, then
  ``not run``.
- ``support.csv`` and ``other_runs.csv`` also carry what T11 reports without a condition, from
  the last deciding attempt: ``latency_ms_max`` (the largest over the deciding attempts, or
  ``not measured``), the undo presses and whether undo showed a revised-away word, the end
  selection as ``location:length``, the count of unexpected read-backs, whether the Electron
  switch was set, and whether secure input was on at the start.
- Verdicts are read, never records: they hold no read-back text, and the conditions are
  already computed there by ``check-run``.

Standard library only and Python 3.9 syntax, as the rest of the package.
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path
from typing import Any, NamedTuple

from . import check as ck
from . import records as rec
from . import streams as st

# What a row shows of its last deciding attempt besides the conditions (T1, "Also recorded").
DETAIL_COLUMNS = (
    "latency_ms_max",
    "undo_presses",
    "undo_shows_revised_word",
    "end_selection",
    "unexpected_read_backs",
    "electron_ax_switch_set",
    "secure_input_at_start",
)
SUPPORT_COLUMNS = (
    "app",
    "way",
    "method",
    "stream_kind",
    "fallback",
    "run_key",
    "attempts",
    "invalid_attempts",
    "status",
    "first_failed",
    *DETAIL_COLUMNS,
    "way_status",
)
OTHER_COLUMNS = (
    "run_key",
    "app",
    "variant",
    "way",
    "method",
    "stream",
    "expected_failure",
    "recorded_only",
    "attempts",
    "invalid_attempts",
    "verdict",
    *ck.CONDITIONS,
    "first_failed",
    "failed_safely",
    *DETAIL_COLUMNS,
)
PROBE_COLUMNS = (
    "run_key",
    "app",
    "route",
    "attempts",
    "invalid_attempts",
    "verdict",
    "case_id",
    "read",
    "select",
    "replace",
    "read_extent",
    "replace_check",
)
SESSION_COLUMNS = (
    "session_id",
    "pilot",
    "machine",
    "macos_version",
    "prototype_commit",
    "app_sha256",
    "ime_sha256",
    "accessibility_granted",
)

# Best first: a way is supported in an app when one of its methods is (T1, "Status").
_STATUS_ORDER = (ck.SUPPORTED, ck.SUPPORTED_NO_LATENCY, ck.NOT_SUPPORTED, ck.NOT_RUN)


class SummaryError(ValueError):
    """Runs or a plan that cannot be summarized."""


def _yes(flag: bool) -> str:
    return "yes" if flag else "no"


class Runs(NamedTuple):
    """What ``read_runs`` found: sessions, counted verdicts by plan key, verdicts skipped."""

    sessions: list[dict[str, Any]]
    by_key: dict[str, list[dict[str, Any]]]
    not_macbook_pro: int


def read_runs(runs_dir: Path) -> Runs:
    """Every session file, and the verdicts of each plan key, pilot sessions left out.

    Verdicts of a plan key are sorted by attempt; the same run key twice is an error, since
    the attempt numbers are what orders them.
    """
    sessions = []
    by_key: dict[str, list[dict[str, Any]]] = {}
    seen: set[str] = set()
    skipped = 0
    for path in rec.json_files([runs_dir]):
        kind = rec.kind_of_file(path)
        if kind == "session":
            sessions.append(rec.load_session(path))
        elif kind == "verdict":
            verdict = rec.read_json(path)
            problems = ck.check_verdict(verdict)
            if problems:
                raise SummaryError(f"{path.name}: " + "; ".join(problems))
            if rec.is_pilot(verdict["session_id"]):
                continue
            if verdict["machine"] != "macbook_pro":
                skipped += 1
                continue
            run_key = verdict["run_key"]
            if run_key in seen:
                raise SummaryError(f"{run_key} has two verdicts")
            seen.add(run_key)
            plan_key = rec.parse_run_key(run_key).plan_key()
            by_key.setdefault(plan_key, []).append(verdict)
    for verdicts in by_key.values():
        verdicts.sort(key=lambda v: int(v["attempt"]))
    sessions.sort(key=lambda s: str(s["session_id"]))
    return Runs(sessions, by_key, skipped)


def deciding(verdicts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The attempts that decide a run key: not invalid, at the latest valid attempt's commit."""
    valid = [v for v in verdicts if v["verdict"] != "invalid"]
    if not valid:
        return []
    commit = valid[-1]["prototype_commit"]
    return [v for v in valid if v["prototype_commit"] == commit]


def _best(statuses: list[str]) -> str:
    return min(statuses, key=_STATUS_ORDER.index) if statuses else ck.NOT_RUN


def _cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return _yes(value)
    if isinstance(value, dict):  # end_selection
        return f"{value['location']}:{value['length']}"
    return str(value)


def _details(decide: list[dict[str, Any]]) -> dict[str, str]:
    """The detail columns of a row from its deciding attempts; blank when there are none."""
    if not decide:
        return dict.fromkeys(DETAIL_COLUMNS, "")
    last = decide[-1]["details"]
    out = {c: _cell(last.get(c)) for c in DETAIL_COLUMNS}
    values = [v["details"]["latency_ms_max"] for v in decide]
    measured = [x for x in values if x is not None]
    out["latency_ms_max"] = f"{max(measured):g}" if measured else ck.NOT_MEASURED
    return out


def _invalid(verdicts: list[dict[str, Any]]) -> str:
    return str(sum(1 for v in verdicts if v["verdict"] == "invalid"))


def support_rows(
    plan: list[rec.PlanRow], by_key: dict[str, list[dict[str, Any]]]
) -> list[dict[str, str]]:
    rows = []
    for p in plan:
        if not p.is_standard():
            continue
        verdicts = by_key.get(p.run_key, [])
        decide = deciding(verdicts)
        status, first_failed = ck.combination_status(decide)
        rows.append(
            {
                "app": p.app,
                "way": p.way,
                "method": p.method,
                "stream_kind": st.STREAM_KINDS[p.stream],
                "fallback": _yes(p.fallback),
                "run_key": p.run_key,
                "attempts": str(len(verdicts)),
                "invalid_attempts": _invalid(verdicts),
                "status": status,
                "first_failed": first_failed,
                **_details(decide),
                "way_status": "",
            }
        )
    ways: dict[tuple[str, str, str], list[str]] = {}
    for r in rows:
        ways.setdefault((r["app"], r["way"], r["stream_kind"]), []).append(r["status"])
    for r in rows:
        r["way_status"] = _best(ways[(r["app"], r["way"], r["stream_kind"])])
    return rows


def other_rows(
    plan: list[rec.PlanRow], by_key: dict[str, list[dict[str, Any]]]
) -> list[dict[str, str]]:
    rows = []
    for p in plan:
        if p.is_standard() or p.way == rec.PROBE:
            continue
        verdicts = by_key.get(p.run_key, [])
        decide = deciding(verdicts)
        row = {
            "run_key": p.run_key,
            "app": p.app,
            "variant": p.variant,
            "way": p.way,
            "method": p.method,
            "stream": p.stream,
            "expected_failure": _yes(p.expected_failure),
            "recorded_only": _yes(p.recorded_only),
            "attempts": str(len(verdicts)),
            "invalid_attempts": _invalid(verdicts),
            "verdict": ck.NOT_RUN,
            "first_failed": "",
            "failed_safely": "",
            **dict.fromkeys(ck.CONDITIONS, ""),
            **_details(decide),
        }
        if decide:
            last = decide[-1]
            row.update(last["conditions"])
            row["verdict"] = last["verdict"]
            row["first_failed"] = last["first_failed"] or ""
            row["failed_safely"] = last["details"].get("failed_safely") or ""
        rows.append(row)
    return rows


def probe_rows(
    plan: list[rec.PlanRow], by_key: dict[str, list[dict[str, Any]]]
) -> list[dict[str, str]]:
    rows = []
    for p in plan:
        if p.way != rec.PROBE:
            continue
        verdicts = by_key.get(p.run_key, [])
        decide = deciding(verdicts)
        cases = {c["case_id"]: c for c in decide[-1]["cases"]} if decide else {}
        verdict = decide[-1]["verdict"] if decide else ck.NOT_RUN
        for case_id in st.PROBE_CASES:
            case = cases.get(case_id, {})
            rows.append(
                {
                    "run_key": p.run_key,
                    "app": p.app,
                    "route": p.method,
                    "attempts": str(len(verdicts)),
                    "invalid_attempts": _invalid(verdicts),
                    "verdict": verdict,
                    "case_id": case_id,
                    **{
                        k: str(case.get(k, ""))
                        for k in ("read", "select", "replace", "read_extent", "replace_check")
                    },
                }
            )
    return rows


def session_rows(sessions: list[dict[str, Any]]) -> list[dict[str, str]]:
    return [
        {
            "session_id": s["session_id"],
            "pilot": _yes(rec.is_pilot(s["session_id"])),
            "machine": s["machine"],
            "macos_version": s["macos_version"],
            "prototype_commit": s["prototype_commit"],
            "app_sha256": s["app_sha256"],
            "ime_sha256": s["ime_sha256"] or "",
            "accessibility_granted": _yes(s["accessibility_granted"]),
        }
        for s in sessions
    ]


def _ordered(values: list[str]) -> list[str]:
    """The distinct values in order of first appearance."""
    return list(dict.fromkeys(values))


def tables_markdown(support: list[dict[str, str]], probe: list[dict[str, str]]) -> str:
    """The tables of ``summary.md``: way by app per stream kind, then the probe."""
    lines = ["# S3-M3 summary tables", ""]
    apps = _ordered([r["app"] for r in support])
    for kind in st.KINDS:
        status = {
            (r["way"], r["app"]): r["way_status"] for r in support if r["stream_kind"] == kind
        }
        lines += [f"## Way support, `{kind}`", ""]
        lines.append("| way | " + " | ".join(apps) + " |")
        lines.append("|---|" + "---|" * len(apps))
        for way in st.WAYS:
            row = [status.get((way, app), "-") for app in apps]
            lines.append(f"| {way} | " + " | ".join(row) + " |")
        lines.append("")
    lines += ["## Probe: read / select / replace", ""]
    lines.append("| app | route | " + " | ".join(st.PROBE_CASES) + " |")
    lines.append("|---|---|" + "---|" * len(st.PROBE_CASES))
    keys = _ordered([r["run_key"] for r in probe])
    for key in keys:
        rows = {r["case_id"]: r for r in probe if r["run_key"] == key}
        first = next(iter(rows.values()))
        if first["verdict"] == ck.NOT_RUN:
            # No deciding attempt: the cell says why instead of three blanks.
            cells = [first["verdict"]] * len(st.PROBE_CASES)
        else:
            cells = [
                " / ".join(rows[c][k] for k in ("read", "select", "replace"))
                for c in st.PROBE_CASES
            ]
        lines.append(f"| {first['app']} | {first['route']} | " + " | ".join(cells) + " |")
    lines.append("")
    return "\n".join(lines)


def _write_csv(path: Path, columns: tuple[str, ...], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(columns), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def summarize(runs_dir: Path, plan_path: Path, out_dir: Path) -> dict[str, int]:
    """Write the four CSV files and the tables; returns the row count of each file."""
    plan = rec.read_plan(plan_path)
    sessions, by_key, not_macbook_pro = read_runs(runs_dir)
    if not_macbook_pro:
        # Smoke verdicts from the Mac mini never count (T1, Machines); named so a misplaced
        # file is noticed.
        print(
            f"summarize: skipped {not_macbook_pro} verdict(s) not from the MacBook Pro",
            file=sys.stderr,
        )
    unplanned = sorted(set(by_key) - {p.run_key for p in plan})
    if unplanned:
        # Not an error: a smoke run or a key of an older plan. Named so it is not missed.
        print(
            f"summarize: {len(unplanned)} run key(s) not in the plan: {unplanned}", file=sys.stderr
        )
    support = support_rows(plan, by_key)
    other = other_rows(plan, by_key)
    probe = probe_rows(plan, by_key)
    sess = session_rows(sessions)
    out_dir.mkdir(parents=True, exist_ok=True)
    _write_csv(out_dir / "support.csv", SUPPORT_COLUMNS, support)
    _write_csv(out_dir / "other_runs.csv", OTHER_COLUMNS, other)
    _write_csv(out_dir / "probe.csv", PROBE_COLUMNS, probe)
    _write_csv(out_dir / "sessions.csv", SESSION_COLUMNS, sess)
    (out_dir / "summary_tables.md").write_text(tables_markdown(support, probe), encoding="utf-8")
    return {
        "support.csv": len(support),
        "other_runs.csv": len(other),
        "probe.csv": len(probe),
        "sessions.csv": len(sess),
    }


def _run_summarize(args: argparse.Namespace) -> int:
    runs_dir = Path(args.runs_dir)
    out_dir = Path(args.out_dir) if args.out_dir else runs_dir.resolve().parent
    try:
        counts = summarize(runs_dir, Path(args.plan), out_dir)
    except (rec.RecordError, SummaryError, KeyError, OSError) as exc:
        print(f"summarize: {exc}")
        return 1
    for name, n in counts.items():
        print(f"{name}: {n} row(s)")
    return 0


def register(subparsers: Any) -> None:
    """Add the ``summarize`` subcommand."""
    p = subparsers.add_parser(
        "summarize",
        help="Write support.csv, other_runs.csv, probe.csv, sessions.csv and the summary tables",
        description="Read every session.json and verdict under the runs directory (pilot "
        "sessions left out of every count) and the run plan, and write the summary files "
        "into the runs directory's parent, or --out-dir.",
    )
    p.add_argument("runs_dir", help="The runs directory, <results>/runs")
    p.add_argument("--plan", required=True, help="The run plan CSV, runs_plan.csv")
    p.add_argument("--out-dir", default=None, help="Where to write (default: runs dir's parent)")
    p.set_defaults(func=_run_summarize)
