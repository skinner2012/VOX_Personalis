"""Command-line interface for the S3-M3 text entry tooling.

Each domain module exposes ``register(subparsers)``, which adds its subcommands and sets a
``func`` default (a callable taking the parsed Namespace and returning an int exit code), as in
``dataset_v2``. T4 adds ``check`` (``check-run``), ``redact`` and ``summary`` (``summarize``);
``records`` has no subcommand of its own, only the format the other three read.
"""

from __future__ import annotations

import argparse

from . import check, redact, streams, summary

# One line per domain module.
_MODULES = [streams, check, redact, summary]


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level parser with every module's subcommands registered."""
    parser = argparse.ArgumentParser(
        prog="python -m scripts.text_entry",
        description="VOX Personalis S3-M3 text entry tooling",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    for module in _MODULES:
        module.register(subparsers)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Parse arguments and run the chosen subcommand; returns the process exit code."""
    args = build_parser().parse_args(argv)
    return int(args.func(args))
