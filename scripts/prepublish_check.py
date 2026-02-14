#!/usr/bin/env python3
"""Pre-publish security and DSGVO guard checks for tracked repository content."""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

FORBIDDEN_TRACKED_PATTERNS = [
    re.compile(r"(^|/)\.env($|\.)"),
    re.compile(r"(^|/)local_data/"),
    re.compile(r"(^|/)artifacts/"),
    re.compile(r"(^|/)reports/"),
    re.compile(r"(^|/)form_submissions_"),
    re.compile(r"(^|/)form_details"),
    re.compile(r"(^|/)forms_list"),
    re.compile(r"(^|/)SchuelerLernabschnittsdaten\.dat$"),
]

DATA_FILE_EXTENSIONS = {".dat", ".csv", ".tsv", ".xlsx", ".xls", ".ods"}
PII_SCAN_EXTENSIONS = {".json", ".csv", ".dat", ".txt", ".tsv"}

PII_CONTENT_PATTERNS = [
    re.compile(r"Nachname\|Vorname\|Geburtsdatum", re.IGNORECASE),
    re.compile(r"Nachname.*Vorname|Vorname.*Nachname", re.IGNORECASE),
    re.compile(r"^[^|\n]{2,}\|[^|\n]{2,}\|\d{2}\.\d{2}\.\d{4}\|", re.MULTILINE),
    re.compile(r"\"(?:userDisplayName|userId|email|mail|vorname|nachname|geburtsdatum|klassenlehrer)\"\\s*:", re.IGNORECASE),
    re.compile(r"\b[A-ZÄÖÜ][a-zäöüß]{2,},\s+[A-ZÄÖÜ][a-zäöüß]{2,}\b"),
]

PII_ALLOWLIST_PATHS = ("fixtures/", "docs/", "tests/", "scripts/", "packages/", ".github/")
FIXTURE_ALLOWLIST_PREFIX = "fixtures/"
FIXTURE_FILE_HINTS = ("sample", "anonym", "demo", "fixture")


def run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    """Run a subprocess command with captured output.

    Args:
        cmd: Command argument list.

    Returns:
        Completed process object.
    """
    return subprocess.run(cmd, text=True, capture_output=True, check=False)


def tracked_files() -> list[str]:
    """Return all git-tracked files.

    Returns:
        List of tracked repository file paths.

    Raises:
        RuntimeError: If the current directory is not a git repository.
    """
    result = run(["git", "ls-files"])
    if result.returncode != 0:
        raise RuntimeError("Not a git repository or git ls-files failed")
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def check_tracked_paths(files: list[str]) -> list[str]:
    """Validate tracked file paths against forbidden patterns.

    Args:
        files: Tracked file paths.

    Returns:
        List of error messages for forbidden paths.
    """
    errors: list[str] = []
    for path in files:
        for pattern in FORBIDDEN_TRACKED_PATTERNS:
            if pattern.search(path):
                errors.append(f"Forbidden tracked path: {path}")
                break
        else:
            if _is_data_file(path) and not _is_allowed_fixture_data(path):
                errors.append(
                    "Forbidden tracked data file outside anonymized fixtures: "
                    f"{path}. Keep real data local or use fixtures/*sample*."
                )
    return errors


def _is_data_file(path: str) -> bool:
    """Return whether a path has a high-risk data file extension."""
    suffix = Path(path).suffix.lower()
    return suffix in DATA_FILE_EXTENSIONS


def _is_allowed_fixture_data(path: str) -> bool:
    """Return whether a data file path is an allowed anonymized fixture."""
    if not path.startswith(FIXTURE_ALLOWLIST_PREFIX):
        return False
    filename = Path(path).name.lower()
    return any(hint in filename for hint in FIXTURE_FILE_HINTS)


def is_text_candidate(path: str) -> bool:
    """Return whether file content should be scanned for PII patterns."""
    if path.startswith(PII_ALLOWLIST_PATHS):
        return False
    suffix = Path(path).suffix.lower()
    return suffix in PII_SCAN_EXTENSIONS


def check_pii_content(files: list[str]) -> list[str]:
    """Scan tracked text files for potential DSGVO-sensitive content.

    Args:
        files: Tracked file paths.

    Returns:
        List of error messages for PII pattern hits.
    """
    errors: list[str] = []
    for path in files:
        if not is_text_candidate(path):
            continue
        p = Path(path)
        if not p.exists() or p.is_dir():
            continue
        try:
            content = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue

        for pattern in PII_CONTENT_PATTERNS:
            if pattern.search(content):
                errors.append(
                    "Potential DSGVO-sensitive content in tracked file: "
                    f"{path} (pattern: {pattern.pattern})"
                )
                break
    return errors


def run_secret_scanner() -> list[str]:
    """Run gitleaks scan unless explicitly disabled.

    Returns:
        List of error messages if scanner is missing or reports findings.
    """
    if os.getenv("NCFORMS_SKIP_GITLEAKS", "").strip().lower() in {"1", "true", "yes"}:
        return []

    errors: list[str] = []
    gitleaks = run(["gitleaks", "detect", "--source", ".", "--no-git", "--redact", "--exit-code", "1"])
    if gitleaks.returncode == 127:
        errors.append("gitleaks is not installed. Install it before publishing.")
        return errors
    if gitleaks.returncode != 0:
        errors.append("gitleaks detected potential secrets. Review output and fix before publishing.")
        if gitleaks.stdout.strip():
            errors.append(gitleaks.stdout.strip())
        if gitleaks.stderr.strip():
            errors.append(gitleaks.stderr.strip())
    return errors


def main() -> int:
    """Execute all pre-publish checks.

    Returns:
        ``0`` on success, ``1`` on failure.
    """
    try:
        files = tracked_files()
    except RuntimeError as exc:
        print(f"ERROR: {exc}")
        return 1

    errors: list[str] = []
    errors.extend(check_tracked_paths(files))
    errors.extend(check_pii_content(files))
    errors.extend(run_secret_scanner())

    if errors:
        print("Pre-publish check FAILED:")
        for err in errors:
            print(f" - {err}")
        return 1

    print("Pre-publish check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
