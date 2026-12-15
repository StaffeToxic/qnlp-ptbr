"""Command-line interface for qnlp-ptbr."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from qnlp_ptbr import __version__


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="qnlp",
        description=(
            "Compositional quantum NLP (DisCoCat / lambeq) "
            "for Brazilian Portuguese."
        ),
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    subparsers = parser.add_subparsers(dest="command")
    for name, help_text in (
        ("parse", "Parse a Portuguese sentence into a pregroup diagram."),
        ("generate", "Generate the contrastive dataset and splits."),
        ("train", "Train quantum and classical models."),
        ("evaluate", "Evaluate trained models and ablations."),
        ("freeze", "Freeze shallow circuits for hardware demonstration."),
        ("report", "Generate figures and update the README results block."),
    ):
        subparsers.add_parser(name, help=help_text)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point for the `qnlp` CLI."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0
    raise NotImplementedError(
        f"Subcommand '{args.command}' is not implemented yet."
    )


if __name__ == "__main__":
    raise SystemExit(main())
