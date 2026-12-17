"""Stored rows + checks -> the contract's response models.

Every response is built as an instance of a generated model, so anything that
doesn't match the contract fails here, in the service, not in the desk.
"""

import sqlite3

from app import checks, store
from app.contract import (
    Confidence, Decision, DocumentDetail, DocumentSummary, Fact, Value,
)
from app.money import canonical
from app.records import StoredDecision, StoredDocument, StoredFact


def decision_view(d: StoredDecision) -> Decision:
    return Decision(
        id=d.id, fact_id=d.fact_id, action=d.action,
        corrected_value=Value(amount=canonical(d.corrected_amount), unit=d.unit) if d.corrected_amount is not None else None,
        reason=d.reason, reviewer=d.reviewer, decided_at=d.decided_at,
    )


def _fact_view(f: StoredFact, a: checks.Assessment) -> Fact:
    r = a.facts[f.id]
    return Fact(
        id=f.id, document_id=f.document_id, metric=f.metric, basis=f.basis, entity_level=f.entity_level,
        as_of=f.as_of, period_start=f.period_start,
        extracted_value=Value(amount=canonical(f.extracted_amount), unit=f.unit),
        current_value=Value(amount=canonical(f.current_amount), unit=f.unit),
        as_printed=f.as_printed, scale=f.scale, citation=f.citation,
        confidence=Confidence(level=a.level(f), reasons=r.reasons),
        flags=r.flags, method=f.method, review_status=f.review_status,
        latest_decision=decision_view(f.latest_decision) if f.latest_decision else None,
    )


def _summary(doc: StoredDocument, facts: list[Fact]) -> DocumentSummary:
    return DocumentSummary(
        id=doc.id, filename=doc.filename, media_type=doc.media_type, sha256=doc.sha256,
        size_bytes=doc.size_bytes, uploaded_at=doc.uploaded_at, fund_name=doc.fund_name,
        partner_name=doc.partner_name, as_of=doc.as_of, fact_count=len(facts),
        flagged_count=sum(any(fl.severity in ("error", "warning") for fl in f.flags) for f in facts),
        reviewed_count=sum(f.review_status != "unreviewed" for f in facts),
    )


def _assess(conn: sqlite3.Connection):
    """Flags depend on every document (conflicts), so all are checked on each read.
    Fine at this size; at scale, load only the documents that share a conflict key."""
    documents = store.list_documents(conn)
    facts = store.all_facts(conn)
    return documents, facts, checks.assess(documents, facts)


def document_detail(conn: sqlite3.Connection, document_id: str) -> DocumentDetail | None:
    documents, facts, a = _assess(conn)
    doc = next((d for d in documents if d.id == document_id), None)
    if doc is None:
        return None
    views = [_fact_view(f, a) for f in facts if f.document_id == document_id]  # already in document order
    return DocumentDetail(document=_summary(doc, views), findings=a.findings[doc.id], facts=views)


def document_summaries(conn: sqlite3.Connection) -> list[DocumentSummary]:
    documents, facts, a = _assess(conn)
    return [_summary(d, [_fact_view(f, a) for f in facts if f.document_id == d.id]) for d in documents]


def fact_view(conn: sqlite3.Connection, fact_id: str) -> Fact | None:
    _, facts, a = _assess(conn)
    f = next((f for f in facts if f.id == fact_id), None)
    return _fact_view(f, a) if f else None
