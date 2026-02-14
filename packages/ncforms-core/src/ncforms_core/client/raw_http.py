"""Centralized access to the private raw HTTP adapter of ``nc_py_api``."""

from __future__ import annotations

from typing import Any


class RawHttpAdapterError(RuntimeError):
    """Raised when the expected nc-py-api raw adapter path is unavailable."""


def request_raw(client: Any, method: str, endpoint: str, **kwargs: Any) -> Any:
    """Perform a raw HTTP request through the underlying adapter.

    Args:
        client: Initialized Nextcloud client.
        method: HTTP method.
        endpoint: Endpoint path.
        **kwargs: Request keyword arguments forwarded to the adapter.

    Returns:
        Raw response object returned by the adapter.

    Raises:
        RawHttpAdapterError: If the expected adapter contract is unavailable.
    """
    session = getattr(client, "_session", None)
    adapter = getattr(session, "adapter", None)
    request = getattr(adapter, "request", None)
    if request is None:
        raise RawHttpAdapterError(
            "nc_py_api adapter contract changed: expected client._session.adapter.request"
        )
    return request(method, endpoint, **kwargs)
