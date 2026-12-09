"""Command-line interface for Dataset v2 tooling (S3-M1).

Each domain module exposes ``register(subparsers)``, which adds its subcommands and sets a
``func`` default (a callable taking the parsed Namespace and returning an int exit code). This
file only wires the modules together, so adding a module is a one-line change.
"""

import argparse

from . import manifest, prompts, quality, sessions, take_checks
from .recorder import commands as recorder

# One line per domain module.
_MODULES = [
    prompts,
    sessions,
    take_checks,
    recorder,
    manifest,
    quality,
]


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level parser with every module's subcommands registered."""
    parser = argparse.ArgumentParser(
        prog="python -m scripts.dataset_v2",
        description="VOX Personalis S3-M1 Dataset v2 tooling",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    for module in _MODULES:
        module.register(subparsers)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Parse arguments and run the chosen subcommand; returns the process exit code."""
    args = build_parser().parse_args(argv)
    return int(args.func(args))
