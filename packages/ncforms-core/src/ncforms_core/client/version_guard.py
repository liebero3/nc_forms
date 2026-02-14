"""Runtime version guard for ``nc-py-api`` compatibility."""

from __future__ import annotations

import re
from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as package_version

SUPPORTED_NC_PY_API_SPEC = ">=0.24,<0.25"
PACKAGE_NAME = "nc-py-api"
_SPEC_RE = re.compile(r"^\s*>=\s*([0-9]+(?:\.[0-9]+){1,2})\s*,\s*<\s*([0-9]+(?:\.[0-9]+){1,2})\s*$")
_VERSION_RE = re.compile(r"^\s*([0-9]+)\.([0-9]+)(?:\.([0-9]+))?")


class UnsupportedNcPyApiVersionError(RuntimeError):
    """Raised when the installed nc-py-api version is outside the supported range."""


def _parse_version(raw: str) -> tuple[int, int, int]:
    """Parse a semantic version string into an integer tuple.

    Args:
        raw: Version string.

    Returns:
        ``(major, minor, patch)`` tuple.

    Raises:
        UnsupportedNcPyApiVersionError: If the string cannot be parsed.
    """
    match = _VERSION_RE.match(raw)
    if not match:
        raise UnsupportedNcPyApiVersionError(f"Cannot parse version: '{raw}'")
    major, minor, patch = match.groups()
    return int(major), int(minor), int(patch or 0)


def _parse_spec(spec: str) -> tuple[tuple[int, int, int], tuple[int, int, int]]:
    """Parse a supported range specifier.

    Args:
        spec: Spec string in the format ``>=x.y,<a.b``.

    Returns:
        Lower and upper version tuples.

    Raises:
        UnsupportedNcPyApiVersionError: If the spec format is unsupported.
    """
    match = _SPEC_RE.match(spec)
    if not match:
        raise UnsupportedNcPyApiVersionError(
            f"Unsupported spec format '{spec}'. Expected format like '>=0.24,<0.25'."
        )
    lower_raw, upper_raw = match.groups()
    return _parse_version(lower_raw), _parse_version(upper_raw)


def is_supported_nc_py_api(version: str, spec: str = SUPPORTED_NC_PY_API_SPEC) -> bool:
    """Return whether a version satisfies the supported spec.

    Args:
        version: Installed package version.
        spec: Supported range specifier.

    Returns:
        ``True`` if the version is in range, otherwise ``False``.
    """
    lower, upper = _parse_spec(spec)
    current = _parse_version(version)
    return lower <= current < upper


def get_installed_nc_py_api_version() -> str:
    """Get installed ``nc-py-api`` version from package metadata.

    Returns:
        Installed version string.

    Raises:
        UnsupportedNcPyApiVersionError: If the package is not installed.
    """
    try:
        return package_version(PACKAGE_NAME)
    except PackageNotFoundError as exc:
        raise UnsupportedNcPyApiVersionError(
            f"Required dependency '{PACKAGE_NAME}' is not installed."
        ) from exc


def assert_supported_nc_py_api(
    installed_version: str | None = None,
    spec: str = SUPPORTED_NC_PY_API_SPEC,
) -> str:
    """Validate installed version against the supported range.

    Args:
        installed_version: Optional explicit version for testing.
        spec: Supported range specifier.

    Returns:
        The validated version string.

    Raises:
        UnsupportedNcPyApiVersionError: If the version is outside the supported
            range.
    """
    current = installed_version or get_installed_nc_py_api_version()
    if not is_supported_nc_py_api(current, spec):
        raise UnsupportedNcPyApiVersionError(
            "Unsupported nc-py-api version "
            f"'{current}'. Required: {spec}. "
            "Update constraints/ and pyproject range together."
        )
    return current
