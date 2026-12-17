import hashlib
import sqlite3
import subprocess
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from app import store
from app.records import NewDocument, NewFact

SERVICE_DIR = Path(__file__).resolve().parents[1]


def make_doc(content: bytes = b"%PDF-1.4 sample", n_facts: int = 2) -> NewDocument:
    doc_id = store.new_id()
    facts = [
        NewFact(
            metric="nav", basis="point_in_time", entity_level="partner",
            as_of=date(2026, 9, 30), period_start=None,
            amount=Decimal("3410000"), unit="USD", as_printed="3,410,000", scale=1,
            citation={"kind": "pdf", "document_id": doc_id, "page": 1},
        ),
        NewFact(
            metric="distributions", basis="period", entity_level="partner",
            as_of=date(2026, 9, 30), period_start=date(2026, 7, 1),
            amount=Decimal("217500.5"), unit="USD", as_printed="(217,500.5)", scale=1,
            citation={"kind": "pdf", "document_id": doc_id, "page": 1},
        ),
    ][:n_facts]
    return NewDocument(
        id=doc_id, sha256=hashlib.sha256(content).hexdigest(), filename="s.pdf",
        media_type="application/pdf", content=content, fund_name="Fund", partner_name="Partner",
        as_of=date(2026, 9, 30), facts=facts,
        findings=[{"code": "instruction_like_text"}], supports={"fee": {"amount": "-37500"}},
    )


@pytest.fixture
def conn():
    c = store.connect()
    yield c
    c.close()


# ---------- where the database lives ----------

def test_default_path_does_not_depend_on_working_directory(tmp_path):
    code = "from app import store; print(store.db_path())"
    env = {"PATH": "/usr/bin:/bin"}  # HANDSHAKE_DB_PATH deliberately unset
    outputs = {
        subprocess.run([sys.executable, "-c", code], cwd=cwd, env=env, capture_output=True,
                       text=True, check=True).stdout.strip()
        for cwd in (SERVICE_DIR, SERVICE_DIR.parent, tmp_path)
    }
    assert outputs == {str(SERVICE_DIR / "data" / "handshake.sqlite3")}


def test_env_var_path_is_created_with_tables(fresh_db):
    assert not fresh_db.exists()
    c = store.connect()
    tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert {"documents", "facts", "decisions"} <= tables
    assert fresh_db.exists()


# ---------- documents and facts ----------

def test_document_and_facts_round_trip(conn):
    doc = make_doc()
    doc_id, created = store.insert_document(conn, doc)
    assert created and doc_id == doc.id

    stored = store.get_document(conn, doc_id)
    assert stored.size_bytes == len(doc.content)
    assert stored.as_of == date(2026, 9, 30)
    assert stored.findings == doc.findings and stored.supports == doc.supports
    assert store.get_content(conn, doc_id) == doc.content

    facts = store.facts_for_document(conn, doc_id)
    assert [f.metric for f in facts] == ["nav", "distributions"]  # document order kept
    assert facts[1].extracted_amount == Decimal("217500.5")
    assert facts[1].period_start == date(2026, 7, 1)
    assert facts[0].current_amount == facts[0].extracted_amount
    assert facts[0].review_status == "unreviewed"


def test_same_bytes_return_the_earlier_document(conn):
    first_id, created = store.insert_document(conn, make_doc(b"same bytes"))
    assert created
    second_id, created_again = store.insert_document(conn, make_doc(b"same bytes"))
    assert (second_id, created_again) == (first_id, False)
    assert len(store.list_documents(conn)) == 1
    assert len(store.all_facts(conn)) == 2


def test_list_documents_newest_first(conn):
    ids = [store.insert_document(conn, make_doc(bytes([i])))[0] for i in range(3)]
    assert [d.id for d in store.list_documents(conn)] == ids[::-1]


# ---------- decisions ----------

def test_latest_decision_wins_and_extracted_value_never_changes(conn):
    doc_id, _ = store.insert_document(conn, make_doc(n_facts=1))
    fact = store.facts_for_document(conn, doc_id)[0]

    store.add_decision(conn, fact.id, "correct", "ram", reason="Roll-forward adds up to 3,401,000",
                       corrected_amount=Decimal("3401000"), unit="USD")
    f = store.get_fact(conn, fact.id)
    assert (f.review_status, f.current_amount) == ("corrected", Decimal("3401000"))
    assert f.extracted_amount == Decimal("3410000")

    # A later accept confirms the extracted value: the latest decision wins.
    store.add_decision(conn, fact.id, "accept", "priya")
    f = store.get_fact(conn, fact.id)
    assert (f.review_status, f.current_amount) == ("accepted", Decimal("3410000"))
    assert f.extracted_amount == Decimal("3410000")

    history = store.decisions_for_fact(conn, fact.id)
    assert [d.action for d in history] == ["correct", "accept"]  # oldest first
    assert history[0].corrected_amount == Decimal("3401000") and history[0].unit == "USD"
    assert history[1].corrected_amount is None


@pytest.mark.parametrize(
    "sql",
    [
        "UPDATE facts SET amount = '4100000'",
        "DELETE FROM facts",
        "UPDATE decisions SET reviewer = 'someone else'",
        "DELETE FROM decisions",
    ],
)
def test_database_refuses_to_rewrite_history(conn, sql):
    doc_id, _ = store.insert_document(conn, make_doc(n_facts=1))
    fact = store.facts_for_document(conn, doc_id)[0]
    store.add_decision(conn, fact.id, "accept", "ram")
    with pytest.raises(sqlite3.DatabaseError, match="never|append-only"):
        with conn:
            conn.execute(sql)
    assert store.get_fact(conn, fact.id).extracted_amount == Decimal("3410000")
    assert len(store.decisions_for_fact(conn, fact.id)) == 1


@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM documents",
        "UPDATE documents SET content = x'00'",
        "UPDATE documents SET filename = 'renamed.pdf'",
        "DELETE FROM facts",
        "UPDATE facts SET amount = '4100000'",
        "DELETE FROM decisions",
    ],
)
def test_history_is_protected_even_with_foreign_keys_off(conn, fresh_db, sql):
    """A plain connection, as the sqlite3 CLI opens one: foreign keys are OFF there, so
    without triggers `DELETE FROM documents` would succeed and orphan the facts."""
    doc = make_doc(n_facts=1)
    doc_id, _ = store.insert_document(conn, doc)
    fact = store.facts_for_document(conn, doc_id)[0]
    store.add_decision(conn, fact.id, "accept", "ram")

    raw = sqlite3.connect(fresh_db)
    raw.execute("PRAGMA foreign_keys = OFF")
    assert raw.execute("PRAGMA foreign_keys").fetchone()[0] == 0
    with pytest.raises(sqlite3.DatabaseError, match="never|append-only"):
        with raw:
            raw.execute(sql)
    raw.close()

    stored = store.get_document(conn, doc_id)
    assert stored is not None and stored.filename == doc.filename
    assert store.get_content(conn, doc_id) == doc.content
    assert [f.id for f in store.facts_for_document(conn, doc_id)] == [fact.id]
    assert store.get_fact(conn, fact.id).extracted_amount == Decimal("3410000")
    assert len(store.decisions_for_fact(conn, fact.id)) == 1


def test_database_refuses_a_correction_without_amount_or_reason(conn):
    doc_id, _ = store.insert_document(conn, make_doc(n_facts=1))
    fact = store.facts_for_document(conn, doc_id)[0]
    with pytest.raises(sqlite3.IntegrityError):
        store.add_decision(conn, fact.id, "correct", "ram", reason="no amount")
    with pytest.raises(sqlite3.IntegrityError):
        store.add_decision(conn, fact.id, "correct", "ram", corrected_amount=Decimal("1"), unit="USD")


def test_decision_on_unknown_fact_is_refused(conn):
    with pytest.raises(sqlite3.IntegrityError):
        store.add_decision(conn, "no-such-fact", "accept", "ram")
