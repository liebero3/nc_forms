from __future__ import annotations

from ncforms_core.api.forms import create_form_from_definition


class DummyClient:
    def __init__(self) -> None:
        self.calls = []
        self._next_form_id = 100
        self._next_question_id = 200

    def ocs(self, method, endpoint, **kwargs):
        self.calls.append((method, endpoint, kwargs))
        if method == "POST" and endpoint.endswith("/api/v3/forms"):
            self._next_form_id += 1
            return {"id": self._next_form_id}
        if method == "POST" and "/questions" in endpoint and "/options" not in endpoint:
            self._next_question_id += 1
            return {"id": self._next_question_id}
        if method == "GET":
            return []
        return {"ok": True}


def test_create_form_from_definition_creates_questions_and_options() -> None:
    client = DummyClient()
    definition = {
        "title": "Demo",
        "description": "Desc",
        "questions": [
            {"text": "Name", "type": "short", "isRequired": True},
            {
                "text": "Level",
                "type": "multiple_unique",
                "isRequired": False,
                "options": ["E1", "E2", "E3"],
            },
        ],
        "share_with_group": "teachers",
    }

    form_id = create_form_from_definition(client, definition)

    assert form_id == 101
    methods = [c[0] for c in client.calls]
    assert methods.count("POST") >= 4
    assert any("/shares" in endpoint for _, endpoint, _ in client.calls)
