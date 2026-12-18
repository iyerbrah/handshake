"""From uploaded bytes to a stored document: check, identify, extract, store."""

import hashlib
import sqlite3
import zipfile
from io import BytesIO

from app import findings, registry, store
from app.errors import ApiError
from app.extract_pdf import extract_pdf
from app.extract_xlsx import extract_xlsx
from app.records import Extraction, NewDocument

MAX_BYTES = 10 * 1024 * 1024
PDF = "application/pdf"
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def detect_media_type(content: bytes) -> str | None:
    """From the bytes, never the filename or the browser's Content-Type."""
    if content.startswith(b"%PDF-"):
        return PDF
    try:
        with zipfile.ZipFile(BytesIO(content)) as z:
            if "xl/workbook.xml" in z.namelist():
                return XLSX
    except zipfile.BadZipFile:
        pass
    return None


def ingest(conn: sqlite3.Connection, filename: str, content: bytes) -> tuple[str, bool]:
    """Returns (document id, created). The same bytes again return the earlier document."""
    if len(content) > MAX_BYTES:
        raise ApiError(413, "file_too_large", "The file is larger than 10 MB.")
    media_type = detect_media_type(content)
    if media_type is None:
        raise ApiError(415, "unsupported_media_type", "Only PDF and XLSX files can be read.")

    sha256 = hashlib.sha256(content).hexdigest()
    existing = store.find_by_sha256(conn, sha256)
    if existing:
        return existing, False

    doc_id = store.new_id()
    extract = extract_pdf if media_type == PDF else extract_xlsx
    try:
        result = extract(doc_id, content)
    except Exception as exc:  # a damaged or encrypted file: say so plainly
        raise ApiError(422, "unreadable_document",
                       f"The file looks like a {'PDF' if media_type == PDF else 'spreadsheet'} "
                       "but could not be opened.") from exc

    result.findings += _unread_layout(result)
    return store.insert_document(conn, NewDocument(
        id=doc_id, sha256=sha256, filename=filename or "upload", media_type=media_type, content=content,
        fund_name=result.fund_name, partner_name=result.partner_name, as_of=result.as_of,
        facts=result.facts, findings=result.findings, supports=result.supports,
    ))


def _unread_layout(result: Extraction) -> list[dict]:
    """When no known section was found, a missing figure was not looked for, so it must not be
    reported as "not found". Stored at upload: it depends only on the text (DECISIONS 34).
    The read side skips any metric that already has a stored metric_not_found."""
    if result.sections_found:
        return []
    have = {(f.metric, f.basis) for f in result.facts if f.entity_level == "partner"}
    already = {f["metric"] for f in result.findings if f["code"] == "metric_not_found"}
    return [
        findings.layout_not_recognised(metric, registry.figure_name(metric, basis))
        for metric, basis in registry.EXPECTED_PARTNER_FIGURES
        if (metric, basis) not in have and metric not in already
    ]
