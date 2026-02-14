"""Retry helpers for transient OCS request failures."""

from __future__ import annotations

import random
import time
from typing import Any


class RetryError(RuntimeError):
    """Raised when retries are exhausted."""


def ocs_with_retry(client: Any, method: str, endpoint: str, retries: int = 3, **kwargs: Any) -> Any:
    """Execute an OCS request with bounded retries.

    Args:
        client: Initialized Nextcloud client.
        method: HTTP method passed to ``client.ocs``.
        endpoint: OCS endpoint path.
        retries: Maximum number of attempts.
        **kwargs: Additional keyword arguments passed to ``client.ocs``.

    Returns:
        Raw response payload from ``client.ocs``.

    Raises:
        RetryError: If all retry attempts fail.
    """
    last_error: Exception | None = None
    for attempt in range(retries):
        try:
            return client.ocs(method, endpoint, **kwargs)
        except Exception as exc:  # pragma: no cover - real transport exceptions are integration-tested
            last_error = exc
            if attempt == retries - 1:
                break
            time.sleep(1.0 + random.random())
    raise RetryError(f"Request failed after {retries} attempts: {method} {endpoint}") from last_error
