"""CLI extension registration for school-specific commands."""

from __future__ import annotations

import argparse

from ncforms_school.ag.build_forms import add_build_forms_parser
from ncforms_school.ag.export_reports import add_export_reports_parser


def register_school_commands(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Register ``school`` and ``school ag`` command trees.

    Args:
        subparsers: Root subparser container.
    """
    school = subparsers.add_parser("school", help="School-specific workflows")
    school_sub = school.add_subparsers(dest="school_command", required=True)

    ag = school_sub.add_parser("ag", help="AG workflows")
    ag_sub = ag.add_subparsers(dest="ag_command", required=True)

    add_build_forms_parser(ag_sub)
    add_export_reports_parser(ag_sub)
