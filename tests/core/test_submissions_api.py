from __future__ import annotations

import pytest
from ncforms_core.api.submissions import get_submissions_csv
from ncforms_core.client.raw_http import RawHttpAdapterError


class DummyResponse:
    def __init__(self, status_code: int, content: bytes = b"", text: str = "") -> None:
        self.status_code = status_code
        self.content = content
        self.text = text


class DummyAdapter:
    def __init__(self, response: DummyResponse) -> None:
        self.response = response
        self.calls: list[tuple[str, str, dict[str, object]]] = []

    def request(self, method: str, endpoint: str, **kwargs: object) -> DummyResponse:
        self.calls.append((method, endpoint, dict(kwargs)))
        return self.response


class DummySession:
    def __init__(self, adapter: DummyAdapter) -> None:
        self.adapter = adapter


class DummyClient:
    def __init__(self, adapter: DummyAdapter) -> None:
        self._session = DummySession(adapter)


def test_get_submissions_csv_returns_content_and_uses_expected_endpoint() -> None:
    adapter = DummyAdapter(DummyResponse(status_code=200, content=b"header\nv1\n"))
    client = DummyClient(adapter)

    payload = get_submissions_csv(client, form_id=123)

    assert payload == b"header\nv1\n"
    assert adapter.calls == [
        ("GET", "/ocs/v2.php/apps/forms/api/v3/forms/123/submissions", {"params": {"fileFormat": "csv"}})
    ]


def test_get_submissions_csv_raises_on_http_error() -> None:
    adapter = DummyAdapter(DummyResponse(status_code=500, text="boom"))
    client = DummyClient(adapter)

    with pytest.raises(RuntimeError, match="HTTP 500"):
        get_submissions_csv(client, form_id=123)


def test_get_submissions_csv_raises_when_raw_adapter_contract_changes() -> None:
    class BadClient:
        pass

    with pytest.raises(RawHttpAdapterError):
        get_submissions_csv(BadClient(), form_id=1)
