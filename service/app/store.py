"""SQLite through the standard library, with plain SQL.

Three tables: documents, facts, decisions. The rules that matter for an audit
are enforced by the database itself, not only by this code:
- documents (the original bytes) are never updated or deleted (triggers);
- facts are never updated or deleted, so an extracted value never changes (triggers);
- decisions are append-only: no update, no delete (triggers);
- the same bytes are stored once (UNIQUE sha256).
current_value and review_status are not stored: they come from the latest decision.
"""

import json
import os
import sqlite3
import uuid
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

from app.money import canonical
from app.records import NewDocument, StoredDecision, StoredDocument, StoredFact

# Resolved from this file, not the working directory: always service/data/handshake.sqlite3.
DEFAULT_DB_PATH = Path(__file__).resolve().parents[1] / "data" / "handshake.sqlite3"

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    id            TEXT PRIMARY KEY,
    sha256        TEXT NOT NULL UNIQUE,
    filename      TEXT NOT NULL,
    media_type    TEXT NOT NULL,
    size_bytes    INTEGER NOT NULL,
    uploaded_at   TEXT NOT NULL,
    fund_name     TEXT,
    partner_name  TEXT,
    as_of         TEXT,
    content       BLOB NOT NULL,
    findings_json TEXT NOT NULL,
    supports_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS facts (
    id            TEXT PRIMARY KEY,
    document_id   TEXT NOT NULL REFERENCES documents(id),
    seq           INTEGER NOT NULL,
    metric        TEXT NOT NULL,
    basis         TEXT NOT NULL,
    entity_level  TEXT NOT NULL,
    as_of         TEXT NOT NULL,
    period_start  TEXT,
    amount        TEXT NOT NULL,
    unit          TEXT NOT NULL,
    as_printed    TEXT NOT NULL,
    scale         INTEGER NOT NULL,
    citation_json TEXT NOT NULL,
    method        TEXT NOT NULL,
    UNIQUE (document_id, seq)
);

CREATE TABLE IF NOT EXISTS decisions (
    seq              INTEGER PRIMARY KEY AUTOINCREMENT,
    id               TEXT NOT NULL UNIQUE,
    fact_id          TEXT NOT NULL REFERENCES facts(id),
    action           TEXT NOT NULL CHECK (action IN ('accept', 'correct')),
    corrected_amount TEXT,
    unit             TEXT,
    reason           TEXT,
    reviewer         TEXT NOT NULL,
    decided_at       TEXT NOT NULL,
    CHECK (
        (action = 'accept'  AND corrected_amount IS NULL) OR
        (action = 'correct' AND corrected_amount IS NOT NULL AND reason IS NOT NULL)
    )
);

CREATE TRIGGER IF NOT EXISTS documents_never_updated BEFORE UPDATE ON documents
BEGIN SELECT RAISE(ABORT, 'documents are never modified'); END;

CREATE TRIGGER IF NOT EXISTS documents_never_deleted BEFORE DELETE ON documents
BEGIN SELECT RAISE(ABORT, 'documents are never deleted'); END;

CREATE TRIGGER IF NOT EXISTS facts_never_updated BEFORE UPDATE ON facts
BEGIN SELECT RAISE(ABORT, 'facts are never modified'); END;

CREATE TRIGGER IF NOT EXISTS facts_never_deleted BEFORE DELETE ON facts
BEGIN SELECT RAISE(ABORT, 'facts are never deleted'); END;

CREATE TRIGGER IF NOT EXISTS decisions_never_updated BEFORE UPDATE ON decisions
BEGIN SELECT RAISE(ABORT, 'decisions are append-only'); END;

CREATE TRIGGER IF NOT EXISTS decisions_never_deleted BEFORE DELETE ON decisions
BEGIN SELECT RAISE(ABORT, 'decisions are append-only'); END;
"""


def db_path() -> Path:
    return Path(os.environ.get("HANDSHAKE_DB_PATH") or DEFAULT_DB_PATH)


def connect() -> sqlite3.Connection:
    """Open the database, creating the folder, file and tables if they are missing."""
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    # One connection per request. FastAPI may open it in one worker thread and use it in
    # another (same request, never at the same time), so the same-thread guard is off.
    conn = sqlite3.connect(path, timeout=5, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    return conn


def new_id() -> str:
    return uuid.uuid4().hex


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _date(text: str | None) -> date | None:
    return date.fromisoformat(text) if text else None


# ---------- documents ----------

def find_by_sha256(conn: sqlite3.Connection, sha256: str) -> str | None:
    row = conn.execute("SELECT id FROM documents WHERE sha256 = ?", (sha256,)).fetchone()
    return row["id"] if row else None


def insert_document(conn: sqlite3.Connection, doc: NewDocument) -> tuple[str, bool]:
    """Store a document and its facts in one transaction.

    Returns (document id, created). The same bytes uploaded twice return the
    earlier document's id and create nothing.
    """
    existing = find_by_sha256(conn, doc.sha256)
    if existing:
        return existing, False
    try:
        with conn:
            conn.execute(
                "INSERT INTO documents (id, sha256, filename, media_type, size_bytes, uploaded_at,"
                " fund_name, partner_name, as_of, content, findings_json, supports_json)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    doc.id, doc.sha256, doc.filename, doc.media_type, len(doc.content), _now(),
                    doc.fund_name, doc.partner_name, doc.as_of.isoformat() if doc.as_of else None,
                    doc.content, json.dumps(doc.findings), json.dumps(doc.supports),
                ),
            )
            for seq, f in enumerate(doc.facts):
                conn.execute(
                    "INSERT INTO facts (id, document_id, seq, metric, basis, entity_level, as_of,"
                    " period_start, amount, unit, as_printed, scale, citation_json, method)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        new_id(), doc.id, seq, f.metric, f.basis, f.entity_level, f.as_of.isoformat(),
                        f.period_start.isoformat() if f.period_start else None,
                        canonical(f.amount), f.unit, f.as_printed, f.scale,
                        json.dumps(f.citation), f.method,
                    ),
                )
    except sqlite3.IntegrityError:
        # Two uploads of the same bytes at the same moment: the other one won.
        existing = find_by_sha256(conn, doc.sha256)
        if existing:
            return existing, False
        raise
    return doc.id, True


def _document(row: sqlite3.Row) -> StoredDocument:
    return StoredDocument(
        id=row["id"], sha256=row["sha256"], filename=row["filename"], media_type=row["media_type"],
        size_bytes=row["size_bytes"], uploaded_at=row["uploaded_at"], fund_name=row["fund_name"],
        partner_name=row["partner_name"], as_of=_date(row["as_of"]),
        findings=json.loads(row["findings_json"]), supports=json.loads(row["supports_json"]),
    )


_DOC_COLUMNS = ("id, sha256, filename, media_type, size_bytes, uploaded_at, fund_name,"
                " partner_name, as_of, findings_json, supports_json")


def get_document(conn: sqlite3.Connection, document_id: str) -> StoredDocument | None:
    row = conn.execute(f"SELECT {_DOC_COLUMNS} FROM documents WHERE id = ?", (document_id,)).fetchone()
    return _document(row) if row else None


def list_documents(conn: sqlite3.Connection) -> list[StoredDocument]:
    """Newest first."""
    rows = conn.execute(f"SELECT {_DOC_COLUMNS} FROM documents ORDER BY uploaded_at DESC, rowid DESC")
    return [_document(r) for r in rows]


def get_content(conn: sqlite3.Connection, document_id: str) -> bytes | None:
    row = conn.execute("SELECT content FROM documents WHERE id = ?", (document_id,)).fetchone()
    return row["content"] if row else None


# ---------- facts ----------

def _decision(row: sqlite3.Row) -> StoredDecision:
    amount = row["corrected_amount"]
    return StoredDecision(
        id=row["id"], fact_id=row["fact_id"], action=row["action"],
        corrected_amount=Decimal(amount) if amount is not None else None,
        unit=row["unit"], reason=row["reason"], reviewer=row["reviewer"], decided_at=row["decided_at"],
    )


def _latest_decision(conn: sqlite3.Connection, fact_id: str) -> StoredDecision | None:
    row = conn.execute(
        "SELECT * FROM decisions WHERE fact_id = ? ORDER BY seq DESC LIMIT 1", (fact_id,)
    ).fetchone()
    return _decision(row) if row else None


def _fact(conn: sqlite3.Connection, row: sqlite3.Row) -> StoredFact:
    return StoredFact(
        id=row["id"], document_id=row["document_id"], seq=row["seq"], metric=row["metric"],
        basis=row["basis"], entity_level=row["entity_level"], as_of=_date(row["as_of"]),
        period_start=_date(row["period_start"]), extracted_amount=Decimal(row["amount"]),
        unit=row["unit"], as_printed=row["as_printed"], scale=row["scale"],
        citation=json.loads(row["citation_json"]), method=row["method"],
        latest_decision=_latest_decision(conn, row["id"]),
    )


def facts_for_document(conn: sqlite3.Connection, document_id: str) -> list[StoredFact]:
    """In the order the figures appear in the document."""
    rows = conn.execute("SELECT * FROM facts WHERE document_id = ? ORDER BY seq", (document_id,))
    return [_fact(conn, r) for r in rows.fetchall()]


def all_facts(conn: sqlite3.Connection) -> list[StoredFact]:
    """Every fact in every document: the cross-document checks compare them."""
    rows = conn.execute("SELECT * FROM facts ORDER BY document_id, seq")
    return [_fact(conn, r) for r in rows.fetchall()]


def get_fact(conn: sqlite3.Connection, fact_id: str) -> StoredFact | None:
    row = conn.execute("SELECT * FROM facts WHERE id = ?", (fact_id,)).fetchone()
    return _fact(conn, row) if row else None


# ---------- decisions ----------

def add_decision(
    conn: sqlite3.Connection,
    fact_id: str,
    action: str,
    reviewer: str,
    reason: str | None = None,
    corrected_amount: Decimal | None = None,
    unit: str | None = None,
) -> StoredDecision:
    """Append a decision. Nothing earlier is changed."""
    decision_id = new_id()
    with conn:
        conn.execute(
            "INSERT INTO decisions (id, fact_id, action, corrected_amount, unit, reason, reviewer, decided_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                decision_id, fact_id, action,
                canonical(corrected_amount) if corrected_amount is not None else None,
                unit, reason, reviewer, _now(),
            ),
        )
    row = conn.execute("SELECT * FROM decisions WHERE id = ?", (decision_id,)).fetchone()
    return _decision(row)


def decisions_for_fact(conn: sqlite3.Connection, fact_id: str) -> list[StoredDecision]:
    """Oldest first."""
    rows = conn.execute("SELECT * FROM decisions WHERE fact_id = ? ORDER BY seq", (fact_id,))
    return [_decision(r) for r in rows]
