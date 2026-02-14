"""CLI commands for system checks."""

from __future__ import annotations

import argparse

from ncforms_core.api.system import get_enabled_apps, is_app_enabled
from ncforms_core.client.factory import create_nextcloud_client


def register_system_commands(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Register ``system`` command tree.

    Args:
        subparsers: Root subparser container.
    """
    system = subparsers.add_parser("system", help="System checks")
    system_sub = system.add_subparsers(dest="system_command", required=True)

    check_app = system_sub.add_parser("check-app", help="Check whether an app is enabled")
    check_app.add_argument("app_name", help="App ID, e.g. forms")
    check_app.set_defaults(func=cmd_check_app)


def cmd_check_app(args: argparse.Namespace) -> int:
    """Handle ``ncforms system check-app``.

    Args:
        args: Parsed CLI arguments.

    Returns:
        Exit code, where ``0`` means enabled and ``1`` means not enabled.
    """
    client = create_nextcloud_client()
    apps = get_enabled_apps(client)
    print("Enabled apps:", apps)
    if is_app_enabled(client, args.app_name):
        print(f"{args.app_name} app is enabled.")
        return 0
    print(f"{args.app_name} app is NOT enabled.")
    return 1
