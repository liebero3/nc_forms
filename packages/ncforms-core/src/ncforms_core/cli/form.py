"""CLI commands for generic form operations."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from ncforms_core.api.forms import (
    create_form_from_definition,
    get_form,
    list_forms,
    load_form_definition,
)
from ncforms_core.api.submissions import get_submissions, get_submissions_csv
from ncforms_core.client.factory import create_nextcloud_client


def register_form_commands(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Register ``form`` command tree.

    Args:
        subparsers: Root subparser container.
    """
    form_parser = subparsers.add_parser("form", help="Form operations")
    form_sub = form_parser.add_subparsers(dest="form_command", required=True)

    create = form_sub.add_parser("create", help="Create form from JSON definition")
    create.add_argument("--from-json", required=True, dest="json_path", help="Path to JSON form definition")
    create.add_argument("--submit-group", help="Optional group to receive submit permission")
    create.set_defaults(func=cmd_form_create)

    get = form_sub.add_parser("get", help="Get a form or submissions")
    form_selector = get.add_mutually_exclusive_group(required=True)
    form_selector.add_argument("--form-id", type=int, help="Numeric form ID")
    form_selector.add_argument(
        "--form-url",
        help="Nextcloud Forms URL, e.g. https://cloud.example/apps/forms/<hash>/results",
    )
    get.add_argument("--submissions", action="store_true")
    get.add_argument("--csv", action="store_true", help="Download submissions as CSV")
    get.add_argument("--limit", type=int)
    get.add_argument("--offset", type=int)
    get.add_argument("--query")
    get.add_argument("--output", help="Output file path")
    get.set_defaults(func=cmd_form_get)

    list_cmd = form_sub.add_parser("list", help="List forms")
    list_cmd.add_argument("--all", action="store_true", help="List all visible forms")
    list_cmd.set_defaults(func=cmd_form_list)


def cmd_form_create(args: argparse.Namespace) -> int:
    """Handle ``ncforms form create``.

    Args:
        args: Parsed CLI arguments.

    Returns:
        Exit code.
    """
    client = create_nextcloud_client()
    definition = load_form_definition(args.json_path)
    form_id = create_form_from_definition(client, definition, share_group=args.submit_group)
    print(f"Form created: {form_id}")
    return 0


def _default_output(form_id: int, submissions: bool, csv_mode: bool) -> str:
    """Return default output filename for a get command.

    Args:
        form_id: Form ID.
        submissions: Whether submission payload is requested.
        csv_mode: Whether CSV mode is active.

    Returns:
        Default output filename.
    """
    if csv_mode:
        return f"form_submissions_{form_id}.csv"
    if submissions:
        return f"form_submissions_{form_id}.json"
    return f"form_details_{form_id}.json"


def _extract_form_hash_from_url(form_url: str) -> str:
    """Extract the forms hash segment from a Nextcloud Forms URL.

    Args:
        form_url: Full form URL, for example
            ``https://cloud.example/apps/forms/aoTrZaXaDgayyCPg/results``.

    Returns:
        Hash segment from the URL path.

    Raises:
        SystemExit: If the URL path does not contain a recognizable
            ``/apps/forms/<hash>`` segment.
    """
    parts = [segment for segment in urlparse(form_url).path.split("/") if segment]
    for idx in range(len(parts) - 2):
        if parts[idx] == "apps" and parts[idx + 1] == "forms":
            form_hash = parts[idx + 2].strip()
            if form_hash and re.fullmatch(r"[A-Za-z0-9]+", form_hash):
                return form_hash
            break
    raise SystemExit(f"--form-url does not look like a Nextcloud Forms URL: {form_url}")


def _resolve_form_id(
    client: Any,
    *,
    form_id: int | None,
    form_url: str | None,
) -> int:
    """Resolve the target form ID from either direct ID or form URL.

    Args:
        client: Initialized Nextcloud client.
        form_id: Direct numeric form ID from CLI.
        form_url: Optional form URL from CLI.

    Returns:
        Resolved numeric form ID.

    Raises:
        SystemExit: If URL-based lookup fails or the form is not visible to the
            authenticated user.
    """
    if form_id is not None:
        return form_id
    if not form_url:
        raise SystemExit("Either --form-id or --form-url is required.")

    form_hash = _extract_form_hash_from_url(form_url)
    candidates: dict[int, dict[str, Any]] = {}
    for owned in (True, False):
        for form in list_forms(client, owned=owned):
            candidate_id = form.get("id")
            if isinstance(candidate_id, int):
                candidates[candidate_id] = form

    for candidate in candidates.values():
        if str(candidate.get("hash", "")).strip() == form_hash:
            return int(candidate["id"])

    raise SystemExit(f"No accessible form found for hash '{form_hash}'.")


def cmd_form_get(args: argparse.Namespace) -> int:
    """Handle ``ncforms form get``.

    Args:
        args: Parsed CLI arguments.

    Returns:
        Exit code.

    Raises:
        SystemExit: If incompatible options are provided.
    """
    if args.csv and (args.limit is not None or args.offset is not None or args.query):
        raise SystemExit("--csv does not support --limit/--offset/--query")

    client = create_nextcloud_client()
    resolved_form_id = _resolve_form_id(client, form_id=args.form_id, form_url=args.form_url)
    output = args.output or _default_output(resolved_form_id, args.submissions or args.csv, args.csv)

    if args.csv:
        csv_data = get_submissions_csv(client, resolved_form_id)
        Path(output).write_bytes(csv_data)
        print(f"Submissions CSV for form {resolved_form_id} saved to {output}")
        return 0

    payload: dict[str, Any]
    if args.submissions:
        payload = get_submissions(client, resolved_form_id, limit=args.limit, offset=args.offset, query=args.query)
    else:
        payload = get_form(client, resolved_form_id)

    Path(output).write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    if args.submissions:
        count = len(payload.get("submissions", []))
        print(f"Submissions for form {resolved_form_id} saved to {output} ({count} entries)")
    else:
        print(f"Form {resolved_form_id} saved to {output}")
    return 0


def cmd_form_list(args: argparse.Namespace) -> int:
    """Handle ``ncforms form list``.

    Args:
        args: Parsed CLI arguments.

    Returns:
        Exit code.
    """
    client = create_nextcloud_client()
    data = list_forms(client, owned=not args.all)
    print(json.dumps(data, indent=2, ensure_ascii=False))
    return 0
