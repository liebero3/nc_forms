"""Load and normalize class/student data from Lernabschnitt `.dat` exports."""

from __future__ import annotations

import csv
import hashlib
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

REQUIRED_COLUMNS = (
    "Nachname",
    "Vorname",
    "Geburtsdatum",
    "Jahr",
    "Abschnitt",
    "Klasse",
    "Klassenlehrer",
    "Datum von",
    "Datum bis",
)


@dataclass(frozen=True)
class StudentIdentity:
    """Stable student identity key components."""

    nachname: str
    vorname: str
    geburtsdatum: str

    @property
    def key(self) -> str:
        """Return normalized identity key string."""
        return f"{self.nachname}|{self.vorname}|{self.geburtsdatum}"


@dataclass(frozen=True)
class StudentRecord:
    """Latest-known class placement record for one student."""

    identity: StudentIdentity
    klasse: str
    klassenlehrer: str
    jahr: int
    abschnitt: int
    datum_bis: datetime | None
    datum_von: datetime | None

    @property
    def recency_key(self) -> tuple[int, int, datetime, datetime]:
        """Return sorting key that defines record recency."""
        return (
            self.jahr,
            self.abschnitt,
            self.datum_bis or datetime.min,
            self.datum_von or datetime.min,
        )


@dataclass(frozen=True)
class ClassStudent:
    """Student entry prepared for form question generation."""

    number: str
    label: str
    display_name: str
    identity_key: str
    nachname: str
    vorname: str
    geburtsdatum: str


@dataclass(frozen=True)
class ClassRoster:
    """Class-level bundle of teacher and ordered students."""

    class_id: str
    class_teacher: str
    students: list[ClassStudent]


def _to_int(value: str) -> int:
    """Safely convert a value to integer.

    Args:
        value: Raw value.

    Returns:
        Parsed integer, or ``0`` if parsing fails.
    """
    try:
        return int(value.strip())
    except (ValueError, AttributeError):
        return 0


def _parse_dmy(value: str) -> datetime | None:
    """Parse ``dd.mm.yyyy`` dates.

    Args:
        value: Raw date string.

    Returns:
        Parsed datetime or ``None`` if empty/invalid.
    """
    raw = (value or "").strip()
    if not raw:
        return None
    try:
        return datetime.strptime(raw, "%d.%m.%Y")
    except ValueError:
        return None


def _normalize_token(token: str) -> str:
    """Normalize class scope token to uppercase and two-digit year form.

    Args:
        token: Raw token.

    Returns:
        Normalized token.
    """
    cleaned = token.strip().upper()
    if len(cleaned) == 1 and cleaned.isdigit():
        return f"0{cleaned}"
    return cleaned


def parse_class_scope(scope: str) -> list[str]:
    """Parse class scope string into normalized unique tokens.

    Args:
        scope: Comma-separated class scope.

    Returns:
        Ordered unique scope tokens.
    """
    tokens: list[str] = []
    seen = set()
    for raw in (scope or "").split(","):
        token = _normalize_token(raw)
        if not token or token in seen:
            continue
        tokens.append(token)
        seen.add(token)
    return tokens


def class_matches_scope(class_id: str, scope_tokens: Iterable[str]) -> bool:
    """Check if a class ID matches configured scope tokens.

    Args:
        class_id: Class identifier from source data.
        scope_tokens: Parsed scope tokens.

    Returns:
        ``True`` if class belongs to scope.
    """
    cid = class_id.strip().upper()
    for token in scope_tokens:
        if token in {"EF", "Q1", "Q2"} and cid == token:
            return True
        if token.isdigit() and len(token) == 2 and cid.startswith(token):
            return True
        if cid == token:
            return True
    return False


def class_sort_key(class_id: str) -> tuple[int, int, str]:
    """Provide stable sort key for classes.

    Args:
        class_id: Class identifier.

    Returns:
        Tuple usable as sort key.
    """
    cid = class_id.strip().upper()
    if len(cid) >= 2 and cid[:2].isdigit():
        return (0, int(cid[:2]), cid)
    order = {"EF": 200, "Q1": 210, "Q2": 220}
    return (1, order.get(cid, 999), cid)


def _row_to_record(row: dict[str, str]) -> StudentRecord:
    """Convert one CSV row into ``StudentRecord``.

    Args:
        row: Raw CSV row dictionary.

    Returns:
        Parsed record.
    """
    identity = StudentIdentity(
        nachname=(row.get("Nachname") or "").strip(),
        vorname=(row.get("Vorname") or "").strip(),
        geburtsdatum=(row.get("Geburtsdatum") or "").strip(),
    )
    return StudentRecord(
        identity=identity,
        klasse=(row.get("Klasse") or "").strip().upper(),
        klassenlehrer=(row.get("Klassenlehrer") or "").strip(),
        jahr=_to_int(row.get("Jahr") or ""),
        abschnitt=_to_int(row.get("Abschnitt") or ""),
        datum_bis=_parse_dmy(row.get("Datum bis") or ""),
        datum_von=_parse_dmy(row.get("Datum von") or ""),
    )


def load_latest_student_records(source_path: str) -> tuple[dict[str, StudentRecord], list[str]]:
    """Load records and keep only latest entry per student identity.

    Args:
        source_path: Path to ``SchuelerLernabschnittsdaten.dat``.

    Returns:
        Tuple ``(records, warnings)``.

    Raises:
        ValueError: If header is missing or required columns are absent.
    """
    records: dict[str, StudentRecord] = {}
    warnings: list[str] = []
    with open(source_path, encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="|")
        if not reader.fieldnames:
            raise ValueError("Input file has no header row.")
        missing = [col for col in REQUIRED_COLUMNS if col not in reader.fieldnames]
        if missing:
            raise ValueError(f"Input file missing required columns: {', '.join(missing)}")

        for row_number, row in enumerate(reader, start=2):
            record = _row_to_record(row)
            if not record.identity.nachname or not record.identity.vorname or not record.identity.geburtsdatum:
                warnings.append(f"Row {row_number}: skipped record with incomplete student key.")
                continue
            if not record.klasse:
                warnings.append(f"Row {row_number}: skipped record without class.")
                continue

            key = record.identity.key
            current = records.get(key)
            if current is None or record.recency_key > current.recency_key:
                records[key] = record
                continue

            if record.recency_key == current.recency_key and (
                (record.klasse != current.klasse) or (record.klassenlehrer != current.klassenlehrer)
            ):
                warnings.append(
                    "Collision on identical recency key for "
                    f"{key}: keeping class '{current.klasse}', discarding '{record.klasse}'."
                )

    return records, warnings


def build_rosters(
    latest_records: dict[str, StudentRecord],
    class_scope: list[str],
) -> tuple[dict[str, ClassRoster], list[str], list[str]]:
    """Build class rosters from latest records.

    Args:
        latest_records: Latest record per student identity.
        class_scope: Normalized scope tokens.

    Returns:
        Tuple ``(rosters, warnings, missing_scope_tokens)``.
    """
    grouped: dict[str, list[StudentRecord]] = {}
    for record in latest_records.values():
        if class_scope and not class_matches_scope(record.klasse, class_scope):
            continue
        grouped.setdefault(record.klasse, []).append(record)

    rosters: dict[str, ClassRoster] = {}
    warnings: list[str] = []

    for class_id in sorted(grouped.keys(), key=class_sort_key):
        class_records = grouped[class_id]
        teacher_counter = Counter([record.klassenlehrer for record in class_records if record.klassenlehrer])
        class_teacher = ""
        if teacher_counter:
            class_teacher = teacher_counter.most_common(1)[0][0]
            if len(teacher_counter) > 1:
                warnings.append(
                    f"Class {class_id}: multiple class teacher abbreviations found {dict(teacher_counter)}; "
                    f"using '{class_teacher}'."
                )

        ordered_records = sorted(
            class_records,
            key=lambda rec: (
                rec.identity.nachname.lower(),
                rec.identity.vorname.lower(),
                rec.identity.geburtsdatum,
            ),
        )
        students: list[ClassStudent] = []
        for idx, record in enumerate(ordered_records, start=1):
            number = f"{idx:02d}"
            display_name = f"{record.identity.nachname}, {record.identity.vorname}"
            label = f"{number} - {display_name}"
            students.append(
                ClassStudent(
                    number=number,
                    label=label,
                    display_name=display_name,
                    identity_key=record.identity.key,
                    nachname=record.identity.nachname,
                    vorname=record.identity.vorname,
                    geburtsdatum=record.identity.geburtsdatum,
                )
            )
        rosters[class_id] = ClassRoster(
            class_id=class_id,
            class_teacher=class_teacher,
            students=students,
        )

    missing_scope_tokens: list[str] = []
    for token in class_scope:
        matched = any(class_matches_scope(class_id, [token]) for class_id in rosters)
        if not matched:
            missing_scope_tokens.append(token)

    return rosters, warnings, missing_scope_tokens


def snapshot_file(source_path: str) -> dict[str, str]:
    """Create file metadata snapshot for registry traceability.

    Args:
        source_path: Path to source file.

    Returns:
        Snapshot dictionary including size, mtime, and SHA256 hash.
    """
    path = Path(source_path)
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            block = handle.read(65536)
            if not block:
                break
            digest.update(block)
    stat = path.stat()
    return {
        "source_file": str(path.resolve()),
        "source_size_bytes": str(stat.st_size),
        "source_mtime_utc": datetime.fromtimestamp(stat.st_mtime, UTC).isoformat(timespec="seconds"),
        "source_sha256": digest.hexdigest(),
    }
