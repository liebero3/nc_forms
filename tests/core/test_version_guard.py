from __future__ import annotations

import pytest
from ncforms_core.client.version_guard import (
    SUPPORTED_NC_PY_API_SPEC,
    UnsupportedNcPyApiVersionError,
    assert_supported_nc_py_api,
    is_supported_nc_py_api,
)


@pytest.mark.parametrize(
    ("version", "expected"),
    [
        ("0.24.0", True),
        ("0.24.9", True),
        ("0.23.9", False),
        ("0.25.0", False),
    ],
)
def test_is_supported_nc_py_api(version: str, expected: bool) -> None:
    assert is_supported_nc_py_api(version, SUPPORTED_NC_PY_API_SPEC) is expected


def test_assert_supported_nc_py_api_passes_for_supported_version() -> None:
    assert assert_supported_nc_py_api(installed_version="0.24.0") == "0.24.0"


def test_assert_supported_nc_py_api_raises_for_unsupported_version() -> None:
    with pytest.raises(UnsupportedNcPyApiVersionError):
        assert_supported_nc_py_api(installed_version="0.25.0")
