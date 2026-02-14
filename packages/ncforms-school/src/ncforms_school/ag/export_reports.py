"""Export class-wise AG feedback reports as CSV and PDF."""

from __future__ import annotations

import argparse
import csv
import json
import re
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ncforms_core.api.submissions import get_submissions
from ncforms_core.client.factory import create_nextcloud_client

from ncforms_school.ag.data_loader import class_sort_key

DEFAULT_REGISTRY = "forms_registry.json"
ALLOWED_STATUSES = {"E1", "E2", "E3"}
STATUS_ORDER = ["E1", "E2", "E3", "N"]


def parse_registry(path: str) -> dict[str, dict[str, Any]]:
    """Load class registry entries from JSON.

    Args:
        path: Registry JSON path.

    Returns:
        Mapping of class ID to registry entry.

    Raises:
        ValueError: If registry JSON is not an object.
    """
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("Registry JSON must be an object")
    return {k: v for k, v in raw.items() if not k.startswith("_") and isinstance(v, dict)}


def identify_question_roles(questions: list[dict[str, Any]]) -> tuple[int | None, int | None, dict[int, str]]:
    """Identify AG field, comment field, and student rating questions.

    Args:
        questions: Question payload list from submissions endpoint.

    Returns:
        Tuple ``(ag_qid, comment_qid, student_question_map)``.
    """
    ag_qid = None
    comment_qid = None
    student_questions: dict[int, str] = {}

    for question in questions:
        qid = int(question.get("id", 0))
        text = str(question.get("text", "")).strip()
        qtype = str(question.get("type", "")).strip()
        text_norm = re.sub(r"[^a-z0-9]", "", text.lower())

        if ag_qid is None and text_norm == "agname":
            ag_qid = qid
            continue
        if comment_qid is None and text_norm.startswith("kommentar"):
            comment_qid = qid
            continue
        if qtype == "multiple_unique" and text.lower().startswith("bewertung fuer "):
            student_questions[qid] = text[len("Bewertung fuer ") :].strip()

    if ag_qid is None:
        for question in questions:
            if str(question.get("type", "")) == "short":
                ag_qid = int(question.get("id", 0))
                break

    if comment_qid is None:
        for question in questions:
            if str(question.get("type", "")) == "long":
                comment_qid = int(question.get("id", 0))
                break

    return ag_qid, comment_qid, student_questions


def _timestamp_to_iso(value: int) -> str:
    """Convert unix timestamp to UTC ISO format.

    Args:
        value: Timestamp in seconds.

    Returns:
        ISO datetime string or empty string for non-positive values.
    """
    if value <= 0:
        return ""
    return datetime.fromtimestamp(value, UTC).isoformat(timespec="seconds")


def _pick_latest_answer_text(answers: list[dict[str, Any]]) -> str:
    """Pick latest textual answer by answer ID.

    Args:
        answers: Answer payload list.

    Returns:
        Latest answer text or empty string if no answers exist.
    """
    if not answers:
        return ""
    ordered = sorted(answers, key=lambda item: int(item.get("id", 0)))
    return str(ordered[-1].get("text", "")).strip()


def _wrap_line(text: str, width: int = 110) -> list[str]:
    """Wrap a line to a fixed width for PDF rendering.

    Args:
        text: Input text.
        width: Maximum line width.

    Returns:
        Wrapped text lines.
    """
    if len(text) <= width:
        return [text]
    lines: list[str] = []
    remaining = text
    while len(remaining) > width:
        cut = remaining.rfind(" ", 0, width + 1)
        if cut <= 0:
            cut = width
        lines.append(remaining[:cut].rstrip())
        remaining = remaining[cut:].lstrip()
    if remaining:
        lines.append(remaining)
    return lines


def _pdf_literal_bytes(text: str) -> bytes:
    """Escape a text string for PDF literal syntax.

    Args:
        text: Input text.

    Returns:
        Escaped bytes.
    """
    result = bytearray()
    encoded = text.encode("cp1252", errors="replace")
    for value in encoded:
        if value in (40, 41, 92):
            result.extend(b"\\")
            result.append(value)
        elif value < 32 or value > 126:
            result.extend(f"\\{value:03o}".encode("ascii"))
        else:
            result.append(value)
    return bytes(result)


def write_simple_pdf(path: str, lines: list[str]) -> None:
    """Write a minimal one-font PDF with text lines.

    Args:
        path: Output PDF path.
        lines: Content lines.
    """
    pages = [lines[idx : idx + 50] for idx in range(0, max(len(lines), 1), 50)]
    if not pages:
        pages = [["Keine Daten."]]

    objects: dict[int, bytes] = {
        1: b"<< /Type /Catalog /Pages 2 0 R >>",
        3: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    }
    page_ids: list[int] = []
    next_obj = 4

    for page_lines in pages:
        content_id = next_obj
        page_id = next_obj + 1
        next_obj += 2
        page_ids.append(page_id)

        stream = bytearray()
        stream.extend(b"BT\n/F1 10 Tf\n50 800 Td\n")
        for line in page_lines:
            stream.extend(b"(" + _pdf_literal_bytes(line) + b") Tj\n")
            stream.extend(b"0 -14 Td\n")
        stream.extend(b"ET\n")

        stream_bytes = bytes(stream)
        objects[content_id] = (
            b"<< /Length " + str(len(stream_bytes)).encode("ascii") + b" >>\nstream\n" + stream_bytes + b"endstream"
        )
        objects[page_id] = (
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> >> /Contents "
            + str(content_id).encode("ascii")
            + b" 0 R >>"
        )

    kids = " ".join(f"{pid} 0 R" for pid in page_ids).encode("ascii")
    objects[2] = b"<< /Type /Pages /Kids [" + kids + b"] /Count " + str(len(page_ids)).encode("ascii") + b" >>"

    max_id = max(objects.keys())
    with open(path, "wb") as handle:
        handle.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = [0] * (max_id + 1)
        for obj_id in range(1, max_id + 1):
            offsets[obj_id] = handle.tell()
            handle.write(f"{obj_id} 0 obj\n".encode("ascii"))
            handle.write(objects[obj_id])
            handle.write(b"\nendobj\n")
        xref = handle.tell()
        handle.write(f"xref\n0 {max_id + 1}\n".encode("ascii"))
        handle.write(b"0000000000 65535 f \n")
        for obj_id in range(1, max_id + 1):
            handle.write(f"{offsets[obj_id]:010d} 00000 n \n".encode("ascii"))
        handle.write(b"trailer\n")
        handle.write(f"<< /Size {max_id + 1} /Root 1 0 R >>\n".encode("ascii"))
        handle.write(b"startxref\n")
        handle.write(f"{xref}\n".encode("ascii"))
        handle.write(b"%%EOF\n")


def write_csv(path: str, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    """Write rows to UTF-8 CSV.

    Args:
        path: Output CSV path.
        rows: Row dictionaries.
        fieldnames: CSV header order.
    """
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def build_pdf_lines(class_id: str, class_teacher: str, records: list[dict[str, str]]) -> list[str]:
    """Build human-readable report lines for PDF export.

    Args:
        class_id: Class identifier.
        class_teacher: Class teacher abbreviation.
        records: Aggregated export records.

    Returns:
        Ordered report lines.
    """
    lines: list[str] = []
    lines.extend(_wrap_line(f"AG-Bericht Klasse {class_id}"))
    lines.extend(_wrap_line(f"Klassenlehrer-Kuerzel: {class_teacher or '-'}"))
    lines.extend(_wrap_line(f"Erstellt (UTC): {datetime.now(UTC).isoformat(timespec='seconds')}"))
    lines.append("")

    if not records:
        lines.append("Keine gueltigen Rueckmeldungen vorhanden.")
        return lines

    counts_by_ag: dict[str, dict[str, int]] = defaultdict(lambda: {status: 0 for status in STATUS_ORDER})
    by_student: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for row in records:
        ag = row["ag_name"]
        status = row["status"]
        student = row["schueler"]
        counts_by_ag[ag][status] = counts_by_ag[ag].get(status, 0) + 1
        by_student[student].append((ag, status))

    lines.append("Summen je AG und Status:")
    for ag in sorted(counts_by_ag.keys()):
        stats = " ".join(f"{status}={counts_by_ag[ag].get(status, 0)}" for status in STATUS_ORDER)
        lines.extend(_wrap_line(f"- {ag}: {stats}"))
    lines.append("")

    lines.append("Schueleruebersicht:")
    for student in sorted(by_student.keys()):
        entries = ", ".join(f"{ag}:{status}" for ag, status in sorted(by_student[student]))
        lines.extend(_wrap_line(f"- {student}: {entries}"))

    return lines


def process_class_submissions(
    class_id: str,
    class_teacher: str,
    form_id: int,
    submissions_payload: dict[str, Any],
) -> tuple[list[dict[str, str]], list[dict[str, str]], list[str]]:
    """Transform raw submissions payload into normalized report rows.

    Args:
        class_id: Class identifier.
        class_teacher: Class teacher abbreviation.
        form_id: Form ID.
        submissions_payload: Submissions endpoint payload.

    Returns:
        Tuple ``(records, errors, warnings)``.
    """
    questions = submissions_payload.get("questions", [])
    submissions = submissions_payload.get("submissions", [])
    if not isinstance(questions, list):
        questions = []
    if not isinstance(submissions, list):
        submissions = []

    ag_qid, comment_qid, student_questions = identify_question_roles(questions)
    warnings: list[str] = []
    errors: list[dict[str, str]] = []
    deduped: dict[tuple[str, str, str, str], dict[str, str]] = {}

    if ag_qid is None:
        warnings.append(f"class {class_id}: AG-Name field not found, submissions cannot be evaluated.")
        return [], errors, warnings

    for submission in submissions:
        submission_id = int(submission.get("id", 0))
        timestamp = int(submission.get("timestamp", 0))
        reporter = str(submission.get("userDisplayName") or submission.get("userId") or "").strip()

        answers_by_question: dict[int, list[dict[str, Any]]] = defaultdict(list)
        for answer in submission.get("answers", []):
            qid = int(answer.get("questionId", 0))
            answers_by_question[qid].append(answer)

        ag_name = _pick_latest_answer_text(answers_by_question.get(ag_qid, []))
        if not ag_name.strip():
            errors.append(
                {
                    "class_id": class_id,
                    "form_id": str(form_id),
                    "submission_id": str(submission_id),
                    "reporter": reporter,
                    "error_type": "missing_ag_name",
                    "detail": "Submission skipped because AG-Name is empty.",
                }
            )
            continue

        comment = ""
        if comment_qid is not None:
            comment = _pick_latest_answer_text(answers_by_question.get(comment_qid, []))

        for qid, student_label in sorted(student_questions.items(), key=lambda item: item[1]):
            status = "N"
            raw_answers = answers_by_question.get(qid, [])
            if raw_answers:
                picked = _pick_latest_answer_text(raw_answers).upper()
                if picked not in ALLOWED_STATUSES:
                    errors.append(
                        {
                            "class_id": class_id,
                            "form_id": str(form_id),
                            "submission_id": str(submission_id),
                            "reporter": reporter,
                            "error_type": "invalid_status",
                            "detail": f"Question '{student_label}' has invalid status '{picked}'.",
                        }
                    )
                    continue
                status = picked

            key = (class_id, ag_name.strip(), student_label, reporter)
            candidate = {
                "klasse": class_id,
                "klassenlehrer": class_teacher,
                "schueler": student_label,
                "ag_name": ag_name.strip(),
                "status": status,
                "meldende_lehrkraft": reporter,
                "timestamp": str(timestamp),
                "timestamp_utc": _timestamp_to_iso(timestamp),
                "submission_id": str(submission_id),
                "kommentar": comment,
            }
            previous = deduped.get(key)
            if previous is None:
                deduped[key] = candidate
                continue
            prev_rank = (int(previous["timestamp"]), int(previous["submission_id"]))
            current_rank = (timestamp, submission_id)
            if current_rank >= prev_rank:
                deduped[key] = candidate

    records = list(deduped.values())
    records.sort(key=lambda row: (row["schueler"], row["ag_name"].lower(), row["meldende_lehrkraft"].lower()))
    return records, errors, warnings


def run_export_reports(args: argparse.Namespace) -> int:
    """Execute report export for all classes in registry.

    Args:
        args: Parsed CLI arguments.

    Returns:
        Exit code.
    """
    classes = parse_registry(args.registry)
    if not classes:
        print("No class entries found in registry")
        return 1

    output_dir = Path(args.out)
    output_dir.mkdir(parents=True, exist_ok=True)

    client = create_nextcloud_client()
    all_errors: list[dict[str, str]] = []
    summary_rows: list[dict[str, str]] = []
    failures = 0

    for class_id in sorted(classes.keys(), key=class_sort_key):
        entry = classes[class_id]
        form_id = entry.get("form_id")
        if not isinstance(form_id, int):
            failures += 1
            all_errors.append(
                {
                    "class_id": class_id,
                    "form_id": "",
                    "submission_id": "",
                    "reporter": "",
                    "error_type": "missing_form_id",
                    "detail": "Registry entry has no integer form_id.",
                }
            )
            continue

        class_teacher = str(entry.get("klassenlehrer_kuerzel") or "")
        try:
            payload = get_submissions(client, form_id)
            records, errors, warnings = process_class_submissions(class_id, class_teacher, form_id, payload)
        except Exception as exc:
            failures += 1
            all_errors.append(
                {
                    "class_id": class_id,
                    "form_id": str(form_id),
                    "submission_id": "",
                    "reporter": "",
                    "error_type": "fetch_failed",
                    "detail": str(exc),
                }
            )
            print(f"ERROR: class {class_id}: failed to fetch submissions ({exc})")
            continue

        for warning in warnings:
            print(f"WARN: {warning}")

        all_errors.extend(errors)

        safe_class = re.sub(r"[^A-Za-z0-9_-]", "_", class_id)
        csv_path = output_dir / f"klasse_{safe_class}.csv"
        pdf_path = output_dir / f"klasse_{safe_class}.pdf"

        csv_fields = [
            "klasse",
            "klassenlehrer",
            "schueler",
            "ag_name",
            "status",
            "meldende_lehrkraft",
            "timestamp",
            "timestamp_utc",
            "submission_id",
            "kommentar",
        ]
        write_csv(str(csv_path), records, csv_fields)
        write_simple_pdf(str(pdf_path), build_pdf_lines(class_id, class_teacher, records))

        summary_rows.append(
            {
                "class_id": class_id,
                "form_id": str(form_id),
                "record_count": str(len(records)),
                "error_count": str(len([err for err in errors if err["class_id"] == class_id])),
                "csv_path": str(csv_path),
                "pdf_path": str(pdf_path),
            }
        )
        print(f"OK: class {class_id} -> {csv_path.name}, {pdf_path.name} ({len(records)} rows)")

    write_csv(
        str(output_dir / "errors.csv"),
        all_errors,
        ["class_id", "form_id", "submission_id", "reporter", "error_type", "detail"],
    )
    write_csv(
        str(output_dir / "summary.csv"),
        summary_rows,
        ["class_id", "form_id", "record_count", "error_count", "csv_path", "pdf_path"],
    )

    print(f"Wrote global error log: {output_dir / 'errors.csv'}")
    print(f"Wrote summary log: {output_dir / 'summary.csv'}")
    if failures:
        print(f"Completed with {failures} class fetch failure(s).")
        return 1
    return 0


def add_export_reports_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Register ``export`` subcommand.

    Args:
        subparsers: AG command subparser container.
    """
    parser = subparsers.add_parser("export", help="Export class-wise AG reports")
    parser.add_argument("--registry", default=DEFAULT_REGISTRY, help="Path to forms registry JSON")
    parser.add_argument("--out", required=True, help="Output directory for reports")
    parser.set_defaults(func=run_export_reports)
