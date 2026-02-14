"""System-level helpers around app availability."""

from __future__ import annotations

from typing import Any


def get_enabled_apps(client: Any) -> list[str]:
    """Return enabled app IDs.

    Args:
        client: Initialized Nextcloud client.

    Returns:
        List of enabled app IDs.
    """
    apps = client.apps.get_list(enabled=True)
    return list(apps)


def is_app_enabled(client: Any, app_name: str) -> bool:
    """Check whether an app is enabled.

    Args:
        client: Initialized Nextcloud client.
        app_name: App ID, for example ``forms``.

    Returns:
        ``True`` if enabled, otherwise ``False``.
    """
    return app_name in set(get_enabled_apps(client))
