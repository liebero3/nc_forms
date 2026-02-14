from __future__ import annotations

from pathlib import Path

from ncforms_school.ag.data_loader import (
    build_rosters,
    load_latest_student_records,
    parse_class_scope,
)


def test_latest_record_wins_and_missing_scope_is_reported(tmp_path: Path) -> None:
    data = (
        "Nachname|Vorname|Geburtsdatum|Jahr|Abschnitt|Jahrgang|Klasse|Schulgliederung|OrgForm|Klassenart|Fachklasse|Förderschwerpunkt|2. Förderschwerpunkt|Schwerstbehinderung|Wertung|Wiederholung|Klassenlehrer|Versetzung|Abschluss|Schwerpunkt|Konferenzdatum|Zeugnisdatum|SummeFehlstd|SummeFehlstd_unentschuldigt|allg.-bildender Abschluss|berufsbez. Abschluss|Zeugnisart|Fehlstunden-Grenzwert|Datum von|Datum bis\n"
        "Test|Anna|01.01.2012|2025|1|08|08A|***|1|RK||||N|J|N|AAA||||||||||||01.08.2025|31.01.2026\n"
        "Test|Anna|01.01.2012|2025|2|08|08B|***|1|RK||||N|J|N|BBB||||||||||||01.02.2026|31.07.2026\n"
    )
    source = tmp_path / "sample.dat"
    source.write_text(data, encoding="utf-8")

    records, warnings = load_latest_student_records(str(source))
    assert not warnings
    assert len(records) == 1

    rosters, _, missing = build_rosters(records, parse_class_scope("08,Q2"))
    assert "08B" in rosters
    assert "Q2" in missing
