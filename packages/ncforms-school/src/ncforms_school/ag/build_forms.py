"""Build class-specific AG feedback forms from student master data."""

from __future__ import annotations

import argparse
import json
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ncforms_core.api.forms import (
    add_group_share,
    add_options,
    clear_questions,
    clear_shares,
    create_empty_form,
    create_question,
    get_form,
    update_form,
    update_question,
)
from ncforms_core.client.factory import create_nextcloud_client

from ncforms_school.ag.data_loader import (
    ClassRoster,
    build_rosters,
    class_matches_scope,
    class_sort_key,
    load_latest_student_records,
    parse_class_scope,
    snapshot_file,
)

DEFAULT_SCOPE = "05,06,07,08,09,10,EF,Q1,Q2"
DEFAULT_REGISTRY = "forms_registry.json"
DEFAULT_SOURCE = "local_data/SchuelerLernabschnittsdaten.dat"


def parse_csv_arg(raw: str) -> list[str]:
    """Parse and deduplicate comma-separated values.

    Args:
        raw: Raw CSV-style argument string.

    Returns:
        Ordered list without empty values and duplicates.
    """
    if not raw:
        return []
    parts: list[str] = []
    seen = set()
    for token in raw.split(","):
        cleaned = token.strip()
        if not cleaned or cleaned in seen:
            continue
        parts.append(cleaned)
        seen.add(cleaned)
    return parts


def load_registry(path: str) -> dict[str, Any]:
    """Load existing forms registry.

    Args:
        path: Registry JSON path.

    Returns:
        Registry dictionary or empty dictionary if file does not exist.

    Raises:
        ValueError: If the file does not contain a JSON object.
    """
    p = Path(path)
    if not p.exists():
        return {}
    data = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Registry file {path} does not contain a JSON object")
    return data


def save_registry(path: str, registry: dict[str, Any]) -> None:
    """Persist forms registry as JSON.

    Args:
        path: Output path.
        registry: Registry payload.
    """
    Path(path).write_text(json.dumps(registry, indent=2, ensure_ascii=False), encoding="utf-8")


def build_form_description(class_id: str, halfyear: str) -> str:
    """Build localized description text for a class form.

    Args:
        class_id: Class identifier.
        halfyear: Halfyear label.

    Returns:
        Human-readable form description.
    """
    return (
        f"AG-Rueckmeldung {halfyear} fuer Klasse {class_id}.\n"
        "Bitte pro AG einen eigenen Eintrag absenden.\n"
        "Leere Bewertungsfelder gelten als 'nicht teilgenommen'."
    )


def create_form(client: Any, title: str, description: str) -> int:
    """Create a base form and apply standard settings.

    Args:
        client: Initialized Nextcloud client.
        title: Form title.
        description: Form description.

    Returns:
        Created form ID.
    """
    created = create_empty_form(client)
    form_id = int(created["id"])
    update_form(
        client,
        form_id,
        {
            "title": title,
            "description": description,
            "isAnonymous": False,
            "submitMultiple": True,
            "allowEditSubmissions": False,
        },
    )
    return form_id


def apply_question_layout(client: Any, form_id: int, roster: ClassRoster) -> None:
    """Create AG name, student rating, and comment questions.

    Args:
        client: Initialized Nextcloud client.
        form_id: Form ID.
        roster: Class roster with students to create questions for.
    """
    ag_q = create_question(client, form_id, "AG-Name", "short")
    update_question(client, form_id, int(ag_q["id"]), {"isRequired": True})

    for student in roster.students:
        text = f"Bewertung fuer {student.label}"
        question = create_question(client, form_id, text, "multiple_unique")
        qid = int(question["id"])
        update_question(client, form_id, qid, {"isRequired": False})
        add_options(client, form_id, qid, ["E1", "E2", "E3"])

    comment = create_question(client, form_id, "Kommentar", "long")
    update_question(client, form_id, int(comment["id"]), {"isRequired": False})


def ensure_form_for_class(
    client: Any,
    class_id: str,
    roster: ClassRoster,
    halfyear: str,
    submit_groups: Iterable[str],
    results_groups: Iterable[str],
    previous_entry: dict[str, Any] | None,
    update_existing: bool,
) -> tuple[int, str]:
    """Create or rebuild one class form and shares.

    Args:
        client: Initialized Nextcloud client.
        class_id: Class identifier.
        roster: Class roster.
        halfyear: Halfyear label for title/description.
        submit_groups: Groups receiving ``submit`` permission.
        results_groups: Groups receiving ``results`` permission.
        previous_entry: Existing registry entry if available.
        update_existing: Whether existing form IDs should be updated in place.

    Returns:
        Tuple of ``(form_id, action)`` where action is ``created``, ``updated``,
        or ``recreated``.
    """
    title = f"AG-Rueckmeldung {halfyear} - Klasse {class_id}"
    description = build_form_description(class_id, halfyear)

    existing_form_id: int | None = None
    if previous_entry and isinstance(previous_entry.get("form_id"), int):
        existing_form_id = int(previous_entry["form_id"])

    if existing_form_id and update_existing:
        try:
            get_form(client, existing_form_id)
            update_form(
                client,
                existing_form_id,
                {
                    "title": title,
                    "description": description,
                    "isAnonymous": False,
                    "submitMultiple": True,
                    "allowEditSubmissions": False,
                },
            )
            clear_questions(client, existing_form_id)
            clear_shares(client, existing_form_id)
            form_id = existing_form_id
            action = "updated"
        except Exception:
            form_id = create_form(client, title, description)
            action = "recreated"
    else:
        form_id = create_form(client, title, description)
        action = "created"

    apply_question_layout(client, form_id, roster)

    permission_map: dict[str, set[str]] = {}
    for group in submit_groups:
        permission_map.setdefault(group, set()).add("submit")
    for group in results_groups:
        permission_map.setdefault(group, set()).add("results")

    for group, permissions in sorted(permission_map.items()):
        add_group_share(client, form_id, group, sorted(permissions))

    return form_id, action


def run_build_forms(args: argparse.Namespace) -> int:
    """Execute form generation for all classes in scope.

    Args:
        args: Parsed CLI arguments.

    Returns:
        Exit code.
    """
    class_scope = parse_class_scope(args.classes)
    if not class_scope:
        print("Error: class scope is empty")
        return 1

    latest_records, record_warnings = load_latest_student_records(args.source)
    rosters, roster_warnings, missing_scope = build_rosters(latest_records, class_scope)
    source_snapshot = snapshot_file(args.source)

    for warning in record_warnings:
        print(f"WARN: {warning}")
    for warning in roster_warnings:
        print(f"WARN: {warning}")
    for token in missing_scope:
        print(f"WARN: scope token '{token}' has no matching classes in source data.")

    print(f"Loaded {len(latest_records)} latest student records.")
    print(f"Preparing forms for {len(rosters)} classes.")
    for class_id in sorted(rosters.keys(), key=class_sort_key):
        roster = rosters[class_id]
        print(f"  - {class_id}: {len(roster.students)} students, Klassenlehrer='{roster.class_teacher}'")

    if args.dry_run:
        print("Dry-run complete. No forms created.")
        return 0

    client = create_nextcloud_client()
    registry = load_registry(args.registry)

    submit_groups = parse_csv_arg(args.submit_groups)
    results_groups = parse_csv_arg(args.results_groups)

    stale_keys = [
        key
        for key in registry
        if not key.startswith("_") and class_matches_scope(key, class_scope) and key not in rosters
    ]
    for key in stale_keys:
        print(f"INFO: removing stale registry entry for class {key}")
        registry.pop(key, None)

    failures = 0
    for class_id in sorted(rosters.keys(), key=class_sort_key):
        roster = rosters[class_id]
        previous = registry.get(class_id) if isinstance(registry.get(class_id), dict) else None
        try:
            form_id, action = ensure_form_for_class(
                client=client,
                class_id=class_id,
                roster=roster,
                halfyear=args.halfyear,
                submit_groups=submit_groups,
                results_groups=results_groups,
                previous_entry=previous,
                update_existing=args.update_existing,
            )
            registry[class_id] = {
                "form_id": form_id,
                "klassenlehrer_kuerzel": roster.class_teacher,
                "student_count": len(roster.students),
                "source_snapshot": source_snapshot,
                "halfyear": args.halfyear,
                "students": [
                    {
                        "number": student.number,
                        "label": student.label,
                        "display_name": student.display_name,
                        "identity_key": student.identity_key,
                    }
                    for student in roster.students
                ],
            }
            print(f"OK: {action} form for class {class_id} (form_id={form_id})")
        except Exception as exc:
            failures += 1
            print(f"ERROR: class {class_id} failed: {exc}")

    registry["_meta"] = {
        "generated_at_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "source": str(Path(args.source).resolve()),
        "classes_scope": class_scope,
        "halfyear": args.halfyear,
        "submit_groups": submit_groups,
        "results_groups": results_groups,
        "update_existing": args.update_existing,
    }
    save_registry(args.registry, registry)
    print(f"Registry written to {args.registry}")

    if failures:
        print(f"Completed with {failures} class failure(s).")
        return 1
    return 0


def add_build_forms_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Register ``build-forms`` subcommand.

    Args:
        subparsers: AG command subparser container.
    """
    parser = subparsers.add_parser("build-forms", help="Create/update class-based AG feedback forms")
    parser.add_argument("--source", default=DEFAULT_SOURCE, help="Path to SchuelerLernabschnittsdaten.dat")
    parser.add_argument("--classes", default=DEFAULT_SCOPE, help="Comma-separated class scope")
    parser.add_argument("--halfyear", required=True, help="Label used in form titles, e.g. 2026-H1")
    parser.add_argument("--registry", default=DEFAULT_REGISTRY, help="Path to forms registry JSON")
    parser.add_argument("--submit-groups", default="", help="Comma-separated group IDs with submit permission")
    parser.add_argument("--results-groups", default="", help="Comma-separated group IDs with results permission")
    parser.add_argument("--update-existing", action="store_true", help="Rebuild existing form IDs from registry")
    parser.add_argument("--dry-run", action="store_true", help="Parse and plan without API writes")
    parser.set_defaults(func=run_build_forms)
