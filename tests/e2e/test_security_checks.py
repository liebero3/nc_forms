from __future__ import annotations

from pathlib import Path

from scripts.prepublish_check import check_pii_content, check_tracked_paths, run_secret_scanner


def test_check_tracked_paths_flags_sensitive_files() -> None:
    files = [".env", "local_data/runtime/form_submissions_1.json", "fixtures/forms/sample_form.json"]
    errors = check_tracked_paths(files)
    assert any(".env" in err for err in errors)
    assert any("local_data" in err for err in errors)


def test_check_tracked_paths_allows_only_sample_data_fixtures() -> None:
    files = [
        "fixtures/school/SchuelerLernabschnittsdaten.sample.dat",
        "reports/klasse_08A.csv",
        "school_roster.dat",
    ]
    errors = check_tracked_paths(files)

    assert any("reports/klasse_08A.csv" in err for err in errors)
    assert any("school_roster.dat" in err for err in errors)
    assert not any("SchuelerLernabschnittsdaten.sample.dat" in err for err in errors)


def test_check_pii_content_flags_dat_style_rows(tmp_path: Path, monkeypatch) -> None:
    file = tmp_path / "payload.txt"
    file.write_text("Alpha|Beta|01.01.2012|x\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    errors = check_pii_content(["payload.txt"])
    assert errors


def test_check_pii_content_flags_name_like_text(tmp_path: Path, monkeypatch) -> None:
    file = tmp_path / "payload.json"
    file.write_text('{"line": "Mustermann, Max"}', encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    errors = check_pii_content(["payload.json"])
    assert errors


def test_run_secret_scanner_can_be_skipped(monkeypatch) -> None:
    monkeypatch.setenv("NCFORMS_SKIP_GITLEAKS", "1")
    assert run_secret_scanner() == []
