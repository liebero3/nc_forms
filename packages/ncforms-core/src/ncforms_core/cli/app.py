"""Top-level CLI application wiring for ``ncforms``."""

from __future__ import annotations

import argparse
from collections.abc import Callable

from ncforms_core.cli.form import register_form_commands
from ncforms_core.cli.system import register_system_commands


def build_parser() -> argparse.ArgumentParser:
    """Build and return the root argument parser.

    Returns:
        Configured parser with all available subcommands.
    """
    parser = argparse.ArgumentParser(prog="ncforms", description="Nextcloud Forms toolkit")
    subparsers = parser.add_subparsers(dest="command", required=True)

    register_form_commands(subparsers)
    register_system_commands(subparsers)

    register_school_commands: Callable[[argparse._SubParsersAction[argparse.ArgumentParser]], None] | None
    try:
        from ncforms_school.cli.school import register_school_commands
    except ImportError:
        register_school_commands = None

    if register_school_commands is not None:
        register_school_commands(subparsers)

    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the CLI entry point.

    Args:
        argv: Optional argument vector. If omitted, ``sys.argv`` is used.

    Returns:
        Process exit code.
    """
    parser = build_parser()
    args = parser.parse_args(argv)
    func = getattr(args, "func", None)
    if func is None:
        parser.print_help()
        return 1
    return int(func(args) or 0)


if __name__ == "__main__":
    raise SystemExit(main())
