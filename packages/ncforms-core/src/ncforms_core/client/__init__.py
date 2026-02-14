"""Client helpers for ncforms-core."""

from ncforms_core.client.raw_http import RawHttpAdapterError, request_raw
from ncforms_core.client.version_guard import (
    SUPPORTED_NC_PY_API_SPEC,
    UnsupportedNcPyApiVersionError,
    assert_supported_nc_py_api,
    get_installed_nc_py_api_version,
    is_supported_nc_py_api,
)

__all__ = [
    "RawHttpAdapterError",
    "SUPPORTED_NC_PY_API_SPEC",
    "UnsupportedNcPyApiVersionError",
    "assert_supported_nc_py_api",
    "get_installed_nc_py_api_version",
    "is_supported_nc_py_api",
    "request_raw",
]
