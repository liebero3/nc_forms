"""Submission API helpers for Nextcloud Forms v3 endpoints."""

from __future__ import annotations

from typing import Any

from ncforms_core.client.raw_http import request_raw
from ncforms_core.client.retry import ocs_with_retry

FORMS_BASE = "/ocs/v2.php/apps/forms/api/v3/forms"


def get_submissions(
    client: Any,
    form_id: int,
    limit: int | None = None,
    offset: int | None = None,
    query: str | None = None,
) -> dict[str, Any]:
    """Fetch submissions for a form.

    Args:
        client: Initialized Nextcloud client.
        form_id: Form ID.
        limit: Optional maximum number of submissions.
        offset: Optional pagination offset.
        query: Optional free-text search query.

    Returns:
        A payload with at least ``submissions`` and ``questions`` keys.
    """
    endpoint = f"{FORMS_BASE}/{form_id}/submissions"
    params: dict[str, Any] = {}
    if limit is not None:
        params["limit"] = limit
    if offset is not None:
        params["offset"] = offset
    if query:
        params["query"] = query
    if params:
        data = ocs_with_retry(client, "GET", endpoint, params=params)
    else:
        data = ocs_with_retry(client, "GET", endpoint)
    return data if isinstance(data, dict) else {"submissions": [], "questions": []}


def get_submissions_csv(client: Any, form_id: int) -> bytes:
    """Download submissions as CSV bytes.

    Args:
        client: Initialized Nextcloud client.
        form_id: Form ID.

    Returns:
        CSV payload bytes.

    Raises:
        RuntimeError: If the API response is missing required attributes or
            signals an HTTP error.
    """
    endpoint = f"{FORMS_BASE}/{form_id}/submissions"
    response = request_raw(client, "GET", endpoint, params={"fileFormat": "csv"})
    status_code = getattr(response, "status_code", None)
    if status_code is None:
        raise RuntimeError("CSV download failed: missing response.status_code")
    if status_code >= 400:
        text = str(getattr(response, "text", ""))
        raise RuntimeError(f"CSV download failed with HTTP {status_code}: {text}")
    content = getattr(response, "content", None)
    if isinstance(content, bytearray):
        return bytes(content)
    if isinstance(content, bytes):
        return content
    raise RuntimeError("CSV download failed: response.content is not bytes")
