"""The ``record`` and ``close-session`` subcommands (S3-M1 T5).

``record`` serves the recording page for one sheet. Everything that can be refused is checked
before the server starts (an ended session for the sheet, a threshold that differs from the
stored one on a resume), so a refusal is an exit code 1 and one line on stderr, not a page that
fails later. The server binds 127.0.0.1 only and has no host argument: the author reaches it
through ``ssh -L`` and the browser treats ``localhost`` as a secure context, which
``getUserMedia`` needs.

``close-session`` ends an open session as it stands (a session cut short that will not be
resumed): it completes ``session.json`` and appends the ``sessions.csv`` row with
``closed_early`` true. It needs no FastAPI, so it runs in an environment with only ``dev``.

Both hold an exclusive lock on the audio root for their whole life, so a session is never changed
by two processes, and both first add the ``sessions.csv`` row of any ended session that lacks one
(a crash between ``ended`` and the row).
"""

import argparse
import sys
from dataclasses import fields
from pathlib import Path
from typing import Any

from ..take_checks import Thresholds
from .session_store import (
    SessionError,
    SessionStore,
    audio_root_lock,
    repair_sessions_csv,
)

HOST = "127.0.0.1"  # never configurable: the page must not be reachable from the network
DEFAULT_PORT = 8765


def _run_record(args: argparse.Namespace) -> int:
    # A threshold argument left out is None, which means "T4's default for a new session, the
    # stored value for a resume". Only the ones given are overrides.
    overrides = {
        f.name: getattr(args, f.name)
        for f in fields(Thresholds)
        if getattr(args, f.name) is not None
    }
    audio_root, results_dir = Path(args.audio_root), Path(args.results_dir)
    try:
        # One process at a time per audio root, for the whole life of the server.
        with audio_root_lock(audio_root):
            _report_repairs(audio_root, results_dir)
            # Building the store does every refusal: unreadable sheet, ended session, invalid
            # thresholds, differing thresholds or environment on a resume, a prompt already kept.
            SessionStore.for_sheet(
                Path(args.sheet), audio_root, results_dir, args.environment, overrides
            )
            try:
                import uvicorn

                from .app import create_app
            except ImportError as e:
                print(
                    f"record: {e}; install the serving extra: pip install -e '.[dev,serving]'",
                    file=sys.stderr,
                )
                return 1
            app = create_app(Path(args.sheet), audio_root, results_dir, args.environment, overrides)
            print(
                f"Open http://localhost:{args.port}/ "
                f"(through ssh -L {args.port}:localhost:{args.port})"
            )
            uvicorn.run(app, host=HOST, port=args.port, log_level="warning")
            return 0
    except SessionError as e:
        print(f"record: {e}", file=sys.stderr)
        return 1


def _report_repairs(audio_root: Path, results_dir: Path) -> None:
    """Add the sessions.csv row that a crash left missing for an ended session, and say so."""
    for session_id in repair_sessions_csv(audio_root, results_dir):
        print(f"added the missing sessions.csv row of ended session {session_id}")


def _run_close_session(args: argparse.Namespace) -> int:
    audio_root, results_dir = Path(args.audio_root), Path(args.results_dir)
    try:
        with audio_root_lock(audio_root):
            _report_repairs(audio_root, results_dir)
            store = SessionStore.for_close(audio_root, args.session_id, results_dir)
            # closed_early is true by definition here: the author closes a session that stopped.
            row = store.end(closed_early=True)
    except SessionError as e:
        print(f"close-session: {e}", file=sys.stderr)
        return 1
    print(
        f"closed session {row['session_id']}: kept {row['kept']}, skipped {row['skipped']}, "
        f"not reached {row['not_reached']}"
    )
    return 0


def register(subparsers: Any) -> None:
    """Add the ``record`` and ``close-session`` subcommands."""
    d = Thresholds()
    p = subparsers.add_parser("record", help="Serve the recording page for one sheet (S3-M1 T5)")
    p.add_argument("--sheet", required=True, help="Session sheet CSV (T3)")
    p.add_argument("--audio_root", required=True, help="Directory holding the sessions")
    p.add_argument("--results_dir", required=True, help="Directory for sessions.csv")
    p.add_argument(
        "--environment",
        default=None,
        help="Recording environment (new session default: quiet-room; a resume uses the "
        "stored value and refuses a different one)",
    )
    p.add_argument("--port", type=int, default=DEFAULT_PORT, help="Port on 127.0.0.1")
    # Defaults are shown in the help but not applied: None lets a resume tell "not given" from
    # "given and equal to the default".
    for name, default in [
        ("clip_level", d.clip_level),
        ("min_rms_dbfs", d.min_rms_dbfs),
        ("min_duration_s", d.min_duration_s),
        ("max_duration_s", d.max_duration_s),
        ("max_gap_ms", d.max_gap_ms),
        ("min_sec_per_word", d.min_sec_per_word),
        ("max_sec_per_word", d.max_sec_per_word),
        ("allowance_sec", d.allowance_sec),
    ]:
        p.add_argument(
            f"--{name}",
            type=float,
            default=None,
            help=f"Take-check threshold (new session default: {default}; a resume uses the "
            "stored value and refuses a different one)",
        )
    p.set_defaults(func=_run_record)

    c = subparsers.add_parser("close-session", help="End an open session as it stands (S3-M1 T5)")
    c.add_argument("--audio_root", required=True, help="Directory holding the sessions")
    c.add_argument("--session_id", required=True, help="Session id, YYYYMMDD-HHMMSS")
    c.add_argument("--results_dir", required=True, help="Directory for sessions.csv")
    c.set_defaults(func=_run_close_session)
