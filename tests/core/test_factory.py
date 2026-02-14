from __future__ import annotations

from typing import Any

import ncforms_core.client.factory as factory_module
from ncforms_core.client.factory import NcConfig, create_nextcloud_client


def test_create_nextcloud_client_checks_supported_version(monkeypatch: Any) -> None:
    calls: dict[str, Any] = {}

    class DummyNextcloud:
        def __init__(self, **kwargs: Any) -> None:
            calls["kwargs"] = kwargs

    def fake_guard() -> None:
        calls["guard_called"] = True

    monkeypatch.setattr(factory_module, "load_env", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(factory_module, "assert_supported_nc_py_api", fake_guard)
    monkeypatch.setattr(factory_module, "Nextcloud", DummyNextcloud)

    cfg = NcConfig(server_url="https://nc.example.org", username="alice", password="secret")
    create_nextcloud_client(config=cfg)

    assert calls.get("guard_called") is True
    assert calls["kwargs"] == {
        "nextcloud_url": "https://nc.example.org",
        "nc_auth_user": "alice",
        "nc_auth_pass": "secret",
    }
