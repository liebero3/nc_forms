"""Client factory and environment loading for Nextcloud access."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv
from nc_py_api import Nextcloud

from ncforms_core.client.version_guard import assert_supported_nc_py_api


@dataclass(frozen=True)
class NcConfig:
    """Credentials and endpoint configuration for Nextcloud."""

    server_url: str
    username: str
    password: str


def load_env(dotenv_path: str | None = None) -> None:
    """Load environment variables from a dotenv file.

    Args:
        dotenv_path: Optional explicit dotenv path. If omitted, ``.env`` in the
            current working directory is loaded.
    """
    if dotenv_path:
        load_dotenv(dotenv_path)
        return

    cwd = Path.cwd()
    load_dotenv(cwd / ".env")


def config_from_env() -> NcConfig:
    """Build validated client configuration from environment variables.

    Returns:
        Parsed ``NcConfig``.

    Raises:
        ValueError: If one or more required environment variables are missing.
    """
    server_url = os.getenv("NEXTCLOUD_SERVER_URL", "").strip()
    username = os.getenv("NEXTCLOUD_USERNAME", "").strip()
    password = os.getenv("NEXTCLOUD_PASSWORD", "").strip()
    missing = [
        key
        for key, value in (
            ("NEXTCLOUD_SERVER_URL", server_url),
            ("NEXTCLOUD_USERNAME", username),
            ("NEXTCLOUD_PASSWORD", password),
        )
        if not value
    ]
    if missing:
        raise ValueError(f"Missing required env vars: {', '.join(missing)}")
    return NcConfig(server_url=server_url, username=username, password=password)


def create_nextcloud_client(config: NcConfig | None = None, dotenv_path: str | None = None) -> Nextcloud:
    """Create a configured ``nc_py_api.Nextcloud`` client.

    Args:
        config: Optional explicit configuration object.
        dotenv_path: Optional dotenv path loaded before reading config.

    Returns:
        Initialized Nextcloud client.

    Raises:
        UnsupportedNcPyApiVersionError: If the installed ``nc-py-api`` version
            does not match the supported range.
        ValueError: If required environment variables are missing.
    """
    load_env(dotenv_path)
    assert_supported_nc_py_api()
    cfg = config or config_from_env()
    return Nextcloud(
        nextcloud_url=cfg.server_url,
        nc_auth_user=cfg.username,
        nc_auth_pass=cfg.password,
    )
