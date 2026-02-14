from __future__ import annotations

from ncforms_school.ag.export_reports import process_class_submissions


def test_process_class_submissions_derives_n_and_latest_wins() -> None:
    payload = {
        "questions": [
            {"id": 1, "type": "short", "text": "AG-Name"},
            {"id": 2, "type": "multiple_unique", "text": "Bewertung fuer 01 - Mustermann, Max"},
            {"id": 3, "type": "multiple_unique", "text": "Bewertung fuer 02 - Beispiel, Eva"},
            {"id": 4, "type": "long", "text": "Kommentar"},
        ],
        "submissions": [
            {
                "id": 10,
                "timestamp": 100,
                "userDisplayName": "Lehrkraft A",
                "answers": [
                    {"id": 1, "questionId": 1, "text": "Robotik"},
                    {"id": 2, "questionId": 2, "text": "E1"},
                ],
            },
            {
                "id": 11,
                "timestamp": 200,
                "userDisplayName": "Lehrkraft A",
                "answers": [
                    {"id": 3, "questionId": 1, "text": "Robotik"},
                    {"id": 4, "questionId": 2, "text": "E3"},
                ],
            },
        ],
    }

    rows, errors, warnings = process_class_submissions("08A", "Wal", 999, payload)

    assert not errors
    assert not warnings
    status_map = {row["schueler"]: row["status"] for row in rows}
    assert status_map["01 - Mustermann, Max"] == "E3"
    assert status_map["02 - Beispiel, Eva"] == "N"
