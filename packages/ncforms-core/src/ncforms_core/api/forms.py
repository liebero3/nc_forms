"""Form API helpers for Nextcloud Forms v3 endpoints."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ncforms_core.client.retry import ocs_with_retry

FORMS_BASE = "/ocs/v2.php/apps/forms/api/v3/forms"


def create_empty_form(client: Any) -> dict[str, Any]:
    """Create an empty form.

    Args:
        client: Initialized Nextcloud client.

    Returns:
        API payload of the created form.
    """
    return ocs_with_retry(client, "POST", FORMS_BASE)


def update_form(client: Any, form_id: int, key_value_pairs: dict[str, Any]) -> Any:
    """Update form properties.

    Args:
        client: Initialized Nextcloud client.
        form_id: Form ID.
        key_value_pairs: Key/value patch payload for the form.

    Returns:
        Raw API response.
    """
    endpoint = f"{FORMS_BASE}/{form_id}"
    return ocs_with_retry(client, "PATCH", endpoint, json={"keyValuePairs": key_value_pairs})


def get_form(client: Any, form_id: int) -> dict[str, Any]:
    """Fetch a form by ID.

    Args:
        client: Initialized Nextcloud client.
        form_id: Form ID.

    Returns:
        Form payload or an empty dictionary if the response is not a dictionary.
    """
    endpoint = f"{FORMS_BASE}/{form_id}"
    data = ocs_with_retry(client, "GET", endpoint)
    return data if isinstance(data, dict) else {}


def list_forms(client: Any, owned: bool = True) -> list[dict[str, Any]]:
    """List forms visible to the current user.

    Args:
        client: Initialized Nextcloud client.
        owned: If ``True``, request only owned forms.

    Returns:
        List of form payload objects.
    """
    suffix = "?type=owned" if owned else ""
    data = ocs_with_retry(client, "GET", f"{FORMS_BASE}{suffix}")
    return data if isinstance(data, list) else []


def list_questions(client: Any, form_id: int) -> list[dict[str, Any]]:
    """List all questions of a form.

    Args:
        client: Initialized Nextcloud client.
        form_id: Form ID.

    Returns:
        List of question payload objects.
    """
    endpoint = f"{FORMS_BASE}/{form_id}/questions"
    data = ocs_with_retry(client, "GET", endpoint)
    return data if isinstance(data, list) else []


def create_question(client: Any, form_id: int, text: str, qtype: str) -> dict[str, Any]:
    """Create a question on a form.

    Args:
        client: Initialized Nextcloud client.
        form_id: Form ID.
        text: Question text.
        qtype: Nextcloud Forms question type.

    Returns:
        Created question payload.
    """
    endpoint = f"{FORMS_BASE}/{form_id}/questions"
    data = ocs_with_retry(client, "POST", endpoint, json={"text": text, "type": qtype})
    return data if isinstance(data, dict) else {}


def update_question(client: Any, form_id: int, question_id: int, key_value_pairs: dict[str, Any]) -> Any:
    """Update a question.

    Args:
        client: Initialized Nextcloud client.
        form_id: Form ID.
        question_id: Question ID.
        key_value_pairs: Key/value patch payload for the question.

    Returns:
        Raw API response.
    """
    endpoint = f"{FORMS_BASE}/{form_id}/questions/{question_id}"
    return ocs_with_retry(client, "PATCH", endpoint, json={"keyValuePairs": key_value_pairs})


def delete_question(client: Any, form_id: int, question_id: int) -> Any:
    """Delete a question from a form.

    Args:
        client: Initialized Nextcloud client.
        form_id: Form ID.
        question_id: Question ID.

    Returns:
        Raw API response.
    """
    endpoint = f"{FORMS_BASE}/{form_id}/questions/{question_id}"
    return ocs_with_retry(client, "DELETE", endpoint)


def clear_questions(client: Any, form_id: int) -> None:
    """Delete all questions from a form.

    Args:
        client: Initialized Nextcloud client.
        form_id: Form ID.
    """
    for question in list_questions(client, form_id):
        delete_question(client, form_id, int(question["id"]))


def add_options(client: Any, form_id: int, question_id: int, options: list[str]) -> Any:
    """Add option texts to a multiple-choice question.

    Args:
        client: Initialized Nextcloud client.
        form_id: Form ID.
        question_id: Question ID.
        options: List of option labels.

    Returns:
        Raw API response.
    """
    endpoint = f"{FORMS_BASE}/{form_id}/questions/{question_id}/options"
    return ocs_with_retry(client, "POST", endpoint, json={"optionTexts": options})


def add_group_share(client: Any, form_id: int, group: str, permissions: list[str]) -> Any:
    """Grant permissions for a group on a form.

    Args:
        client: Initialized Nextcloud client.
        form_id: Form ID.
        group: Group ID.
        permissions: Permission set, for example ``["submit"]``.

    Returns:
        Raw API response.
    """
    endpoint = f"{FORMS_BASE}/{form_id}/shares"
    payload = {
        "shareType": 1,
        "shareWith": group,
        "permissions": sorted(set(permissions)),
    }
    return ocs_with_retry(client, "POST", endpoint, json=payload)


def clear_shares(client: Any, form_id: int) -> None:
    """Delete all existing shares of a form.

    Args:
        client: Initialized Nextcloud client.
        form_id: Form ID.
    """
    form = get_form(client, form_id)
    for share in form.get("shares", []):
        endpoint = f"{FORMS_BASE}/{form_id}/shares/{share['id']}"
        ocs_with_retry(client, "DELETE", endpoint)


def create_form_from_definition(client: Any, definition: dict[str, Any], share_group: str | None = None) -> int:
    """Create and configure a full form from JSON definition data.

    Args:
        client: Initialized Nextcloud client.
        definition: Form definition object.
        share_group: Optional override group that receives ``submit`` permission.

    Returns:
        Created form ID.
    """
    created = create_empty_form(client)
    form_id = int(created["id"])

    update_form(
        client,
        form_id,
        {
            "title": definition.get("title", ""),
            "description": definition.get("description", ""),
        },
    )

    for question in definition.get("questions", []):
        created_question = create_question(client, form_id, question["text"], question["type"])
        question_id = int(created_question["id"])

        kv: dict[str, Any] = {}
        if "isRequired" in question:
            kv["isRequired"] = question["isRequired"]
        if question.get("description"):
            kv["description"] = question["description"]
        if kv:
            update_question(client, form_id, question_id, kv)

        if question["type"] in {"multiple", "multiple_unique", "dropdown"}:
            options = question.get("options", [])
            if options:
                add_options(client, form_id, question_id, list(options))

    target_group = share_group or definition.get("share_with_group")
    if target_group:
        add_group_share(client, form_id, target_group, ["submit"])

    return form_id


def load_form_definition(path: str) -> dict[str, Any]:
    """Load a form definition JSON file.

    Args:
        path: Filesystem path to the JSON definition.

    Returns:
        Parsed JSON object.

    Raises:
        ValueError: If the top-level JSON value is not an object.
    """
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Form definition must be a JSON object")
    return data
