from __future__ import annotations

import argparse
import json
from pathlib import Path

import pytest
from ncforms_core.cli import form as form_cli


class _DummyClient:
    """Simple marker object for monkeypatched CLI tests."""


def test_extract_form_hash_from_url_ignores_view_suffix() -> None:
    form_hash = form_cli._extract_form_hash_from_url(
        "https://nc.luisen.collox.de/apps/forms/aoTrZaXaDgayyCPg/results"
    )
    assert form_hash == "aoTrZaXaDgayyCPg"


def test_extract_form_hash_from_url_supports_index_php_prefix() -> None:
    form_hash = form_cli._extract_form_hash_from_url(
        "https://cloud.example/index.php/apps/forms/AbC123xyz/submit"
    )
    assert form_hash == "AbC123xyz"


def test_extract_form_hash_from_url_rejects_invalid_path() -> None:
    with pytest.raises(SystemExit, match="does not look like a Nextcloud Forms URL"):
        form_cli._extract_form_hash_from_url("https://cloud.example/apps/files/123")


def test_resolve_form_id_from_url_uses_hash_lookup(monkeypatch: pytest.MonkeyPatch) -> None:
    def _fake_list_forms(_client: object, owned: bool = True) -> list[dict[str, object]]:
        if owned:
            return [{"id": 10, "hash": "ownedHash"}]
        return [{"id": 42, "hash": "aoTrZaXaDgayyCPg"}]

    monkeypatch.setattr(form_cli, "list_forms", _fake_list_forms)

    resolved = form_cli._resolve_form_id(
        _DummyClient(),
        form_id=None,
        form_url="https://nc.luisen.collox.de/apps/forms/aoTrZaXaDgayyCPg/edit",
    )
    assert resolved == 42


def test_cmd_form_get_supports_form_url(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    out = tmp_path / "form.json"

    monkeypatch.setattr(form_cli, "create_nextcloud_client", lambda: _DummyClient())
    monkeypatch.setattr(
        form_cli,
        "list_forms",
        lambda _client, owned=True: [{"id": 77, "hash": "aoTrZaXaDgayyCPg"}] if owned else [],
    )
    monkeypatch.setattr(form_cli, "get_form", lambda _client, form_id: {"id": form_id, "title": "Demo"})

    args = argparse.Namespace(
        form_id=None,
        form_url="https://nc.luisen.collox.de/apps/forms/aoTrZaXaDgayyCPg/submit",
        submissions=False,
        csv=False,
        limit=None,
        offset=None,
        query=None,
        output=str(out),
    )
    exit_code = form_cli.cmd_form_get(args)

    assert exit_code == 0
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["id"] == 77
