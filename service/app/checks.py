"""Checks, flags and confidence. Pure functions over the stored facts' CURRENT values.

Run every time facts are read (DECISIONS 13), so a reviewer's correction is
re-checked at once and a conflict clears as soon as two documents agree.

Rules:
- A passed check adds a reason (with citations) to every fact it involves.
- A failed check adds a reason to every fact it involves, and ONE flag, on the
  figure the arithmetic produces (NAV for the roll-forward, unfunded commitment
  for commitment − contributions, the page 1 figure for page 3). One problem,
  one flag.
- Confidence: low for LLM-proposed facts; high if at least one check ran and all
  passed; otherwise medium.
- The pro-rata check only corroborates: a match is a passed check with a reason,
  a miss adds nothing (a partner's share of NAV can legitimately differ).
"""

import re
from collections import defaultdict
from dataclasses import dataclass, field
from decimal import Decimal

from app import findings, registry
from app.money import display
from app.records import StoredDocument, StoredFact
from app.text import quarter_start

SEVERITY_ORDER = {"error": 0, "warning": 1, "info": 2}


@dataclass
class FactResult:
    reasons: list[dict] = field(default_factory=list)
    flags: list[dict] = field(default_factory=list)
    passed: int = 0
    failed: int = 0


@dataclass
class Assessment:
    facts: dict[str, FactResult]
    findings: dict[str, list[dict]]  # document id -> document-level findings

    def level(self, fact: StoredFact) -> str:
        r = self.facts[fact.id]
        if fact.method == "llm":
            return "low"
        return "high" if r.passed and not r.failed else "medium"


def _evidence(text: str, citations: list[dict]) -> dict:
    return {"text": text, "citations": citations}


def _flag(code: str, severity: str, message: str, citations: list[dict], related: list[str] = ()) -> dict:
    return {"code": code, "metric": None, "severity": severity, "message": message,
            "citations": citations, "related_fact_ids": list(related)}


def _get(facts: list[StoredFact], metric: str, basis: str, entity: str = "partner") -> StoredFact | None:
    return next((f for f in facts if (f.metric, f.basis, f.entity_level) == (metric, basis, entity)), None)


def _where(citation: dict) -> str:
    if citation["kind"] == "xlsx":
        return f"{citation['sheet']}!{citation['cell']}"
    return f"page {citation['page']}"


# ---------- in-document checks ----------

def roll_forward_expected(opening: Decimal, gain: Decimal, fee: Decimal,
                          contributions: Decimal, distributions: Decimal) -> Decimal:
    """The sign rule: supporting figures keep their printed sign and are ADDED (a fee printed
    as (37,500) is -37,500 and lowers the balance). Facts are positive magnitudes, so they
    are added or subtracted by meaning: contributions in, distributions out."""
    return opening + gain + fee + contributions - distributions


def _roll_forward(doc: StoredDocument, facts: list[StoredFact], out: dict[str, FactResult]) -> None:
    nav = _get(facts, "nav", "point_in_time")
    contrib = _get(facts, "contributions", "period")
    dist = _get(facts, "distributions", "period")
    supports = [doc.supports.get(k) for k in ("opening", "gain", "fee")]
    if not (nav and contrib and dist and all(supports)):
        return
    opening, gain, fee = (Decimal(s["amount"]) for s in supports)
    expected = roll_forward_expected(opening, gain, fee, contrib.current_amount, dist.current_amount)
    sum_text = (f"opening {display(opening)} + contributions {display(contrib.current_amount)} "
                f"+ gain {display(gain)} + fee {display(fee)} − distributions {display(dist.current_amount)} "
                f"= {display(expected)}")
    cites = [supports[0]["citation"], contrib.citation, supports[1]["citation"], supports[2]["citation"],
             dist.citation, nav.citation]
    involved = (nav, contrib, dist)
    if expected == nav.current_amount:
        for f in involved:
            out[f.id].passed += 1
            out[f.id].reasons.append(_evidence(f"The period's roll-forward adds up: {sum_text}.", cites))
        return
    diff = display(abs(expected - nav.current_amount))
    for f in involved:
        out[f.id].failed += 1
        out[f.id].reasons.append(_evidence(
            f"The period's roll-forward does not add up: {sum_text}, but the ending balance is "
            f"{display(nav.current_amount)}.", cites))
    out[nav.id].flags.append(_flag(
        "arithmetic_mismatch", "error",
        f"The document's own figures do not add up. Its roll-forward gives {sum_text}, but it reports "
        f"an ending balance of {display(nav.current_amount)} (a difference of {diff}).",
        cites, [contrib.id, dist.id]))


def _unfunded(facts: list[StoredFact], out: dict[str, FactResult]) -> None:
    commitment = _get(facts, "commitment", "point_in_time")
    contrib = _get(facts, "contributions", "inception_to_date")
    unfunded = _get(facts, "unfunded_commitment", "point_in_time")
    if not (commitment and contrib and unfunded):
        return
    expected = commitment.current_amount - contrib.current_amount
    text = (f"commitment {display(commitment.current_amount)} − contributions to date "
            f"{display(contrib.current_amount)} = {display(expected)}")
    cites = [commitment.citation, contrib.citation, unfunded.citation]
    involved = (commitment, contrib, unfunded)
    if expected == unfunded.current_amount:
        for f in involved:
            out[f.id].passed += 1
            out[f.id].reasons.append(_evidence(f"Unfunded commitment checks out: {text}.", cites))
        return
    for f in involved:
        out[f.id].failed += 1
        out[f.id].reasons.append(_evidence(
            f"Unfunded commitment does not check out: {text}, but the document reports "
            f"{display(unfunded.current_amount)}.", cites))
    out[unfunded.id].flags.append(_flag(
        "arithmetic_mismatch", "error",
        f"The document's own figures do not add up: {text}, but it reports an unfunded commitment of "
        f"{display(unfunded.current_amount)}.",
        cites, [commitment.id, contrib.id]))


def _printed(entry: dict) -> str:
    """'3,250 thousand' for a figure printed in thousands, else the printed text."""
    unit = {1000: " thousand", 1_000_000: " million"}.get(entry.get("scale", 1), "")
    return f"{entry['as_printed']}{unit}"


def _history(doc: StoredDocument, facts: list[StoredFact], out: dict[str, FactResult]) -> None:
    """Page 3 cross-checks page 1. Never a source of facts itself (DECISIONS 29)."""
    h = doc.supports.get("history")
    if not h:
        return
    for column in ("contributions", "distributions"):
        name = column.capitalize()
        cum = h["cumulative"].get(column)
        entries = [q[column] for q in h["quarters"] if column in q]  # empty cells are simply absent

        itd = _get(facts, column, "inception_to_date")
        if itd and cum:
            cum_amount = Decimal(cum["amount"])
            total = sum((Decimal(e["amount"]) for e in entries), Decimal(0))
            cites = [itd.citation, cum["citation"]]
            problems = []
            if entries and total != cum_amount:
                problems.append(f"the page {cum['citation']['page']} quarters add up to {display(total)}, "
                                f"not the Cumulative row's {display(cum_amount)}")
            if cum_amount != itd.current_amount:
                problems.append(f"the page {cum['citation']['page']} Cumulative row ({_printed(cum)} = "
                                f"{display(cum_amount)}) differs from this figure ({display(itd.current_amount)})")
            _record(out, itd, problems, cites, related=[],
                    ok_text=f"Matches page {cum['citation']['page']}: the quarters add up to the Cumulative "
                            f"row ({_printed(cum)}), which equals this figure.",
                    name=f"{name} to date")

        period = _get(facts, column, "period")
        if period:
            row = next((q for q in h["quarters"]
                        if q["quarter_end"] == period.as_of.isoformat() and column in q), None)
            if row and period.period_start in (None, quarter_start(period.as_of)):
                entry = row[column]
                amount = abs(Decimal(entry["amount"]))  # a history row may print distributions as negative
                cites = [period.citation, entry["citation"]]
                problems = []
                if amount != period.current_amount:
                    problems.append(f"the page {entry['citation']['page']} {row['quarter']} row "
                                    f"({_printed(entry)} = {display(amount)}) differs from this figure "
                                    f"({display(period.current_amount)})")
                _record(out, period, problems, cites, related=[],
                        ok_text=f"Matches the {row['quarter']} row on page {entry['citation']['page']} "
                                f"({_printed(entry)}).",
                        name=f"{name} for the period")


def _record(out, fact, problems, cites, related, ok_text, name) -> None:
    r = out[fact.id]
    if not problems:
        r.passed += 1
        r.reasons.append(_evidence(ok_text, cites))
        return
    text = "; ".join(problems)
    r.failed += 1
    r.reasons.append(_evidence(f"Page 3 disagrees: {text}.", cites))
    r.flags.append(_flag("arithmetic_mismatch", "error",
                         f"{name} disagrees with the document's own history table: {text}.", cites, related))


def _pro_rata(facts: list[StoredFact], out: dict[str, FactResult]) -> None:
    """Corroboration only. Commitment is skipped: the share is derived from it (circular)."""
    pc = _get(facts, "commitment", "point_in_time")
    fc = _get(facts, "commitment", "point_in_time", "fund")
    if not (pc and fc and fc.current_amount > 0):
        return
    share = pc.current_amount / fc.current_amount
    pct = f"{(share * 100).normalize():f}%"
    for metric, basis, what in (("nav", "point_in_time", "net asset value"),
                                ("contributions", "inception_to_date", "capital called to date")):
        partner, fund = _get(facts, metric, basis), _get(facts, metric, basis, "fund")
        if not (partner and fund):
            continue
        if abs(share * fund.current_amount - partner.current_amount) < 1:  # to the nearest unit
            out[partner.id].passed += 1
            out[partner.id].reasons.append(_evidence(
                f"Consistent with the partner's {pct} share of fund commitments "
                f"({display(pc.current_amount)} of {display(fc.current_amount)}): {pct} × fund {what} "
                f"{display(fund.current_amount)} = {display(partner.current_amount)}.",
                [partner.citation, fund.citation, pc.citation, fc.citation]))
        # A miss adds nothing: a partner's share of NAV can legitimately differ from its commitment share.


def _scale(facts: list[StoredFact], out: dict[str, FactResult]) -> None:
    for f in facts:
        if f.scale != 1:
            word = {1000: "thousands", 1_000_000: "millions"}.get(f.scale, f"units of {f.scale}")
            out[f.id].flags.append(_flag(
                "scale_converted", "info",
                f"Printed in {word} ({f.as_printed}) and converted to {display(f.extracted_amount)}.",
                [f.citation]))


def _missing(doc: StoredDocument, facts: list[StoredFact]) -> list[dict]:
    already = {f["metric"] for f in doc.findings if f["code"] == "metric_not_found"}  # found but undated
    return [
        findings.not_found(metric, registry.figure_name(metric, basis))
        for metric, basis in registry.EXPECTED_PARTNER_FIGURES
        if not _get(facts, metric, basis) and metric not in already
    ]


# ---------- across documents ----------

def _norm(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", name.casefold()).strip()


def conflict_key(doc: StoredDocument, fact: StoredFact) -> tuple | None:
    """Two facts describe the same figure when all of these match. None if the document
    does not say whose statement it is: such a fact cannot be compared."""
    if not (doc.partner_name and doc.fund_name):
        return None
    return (_norm(doc.partner_name), _norm(doc.fund_name), fact.metric, fact.basis,
            fact.entity_level, fact.as_of, fact.period_start)


def _status(r: FactResult) -> str:
    if r.failed:
        return "do not support its figure"
    if r.passed:
        return "support its figure"
    return "could not test its figure"


def _conflicts(documents: list[StoredDocument], facts: list[StoredFact], out: dict[str, FactResult]) -> None:
    docs = {d.id: d for d in documents}
    groups: dict[tuple, list[StoredFact]] = defaultdict(list)
    for f in facts:
        key = conflict_key(docs[f.document_id], f)
        if key:
            groups[key].append(f)
    # Snapshot the in-document results first, so the order facts are visited in can't matter.
    status = {f.id: _status(out[f.id]) for f in facts}
    for group in groups.values():
        for f in group:
            for other in group:
                if other.document_id == f.document_id:
                    continue
                if (other.current_amount, other.unit) == (f.current_amount, f.unit):
                    continue
                other_doc = docs[other.document_id]
                out[f.id].flags.append(_flag(
                    "cross_document_conflict", "error",
                    f"{other_doc.filename} reports {display(other.current_amount)} {other.unit} for this "
                    f"figure ({_where(other.citation)}); this document reports {display(f.current_amount)} "
                    f"{f.unit}. This document's own checks {status[f.id]}; {other_doc.filename}'s own checks "
                    f"{status[other.id]}. A person must decide which is right.",
                    [other.citation, f.citation], [other.id]))


# ---------- everything ----------

def assess(documents: list[StoredDocument], facts: list[StoredFact]) -> Assessment:
    out = {f.id: FactResult() for f in facts}
    by_doc: dict[str, list[StoredFact]] = defaultdict(list)
    for f in facts:
        by_doc[f.document_id].append(f)

    doc_findings = {}
    for doc in documents:
        doc_facts = by_doc.get(doc.id, [])
        for f in doc_facts:
            label = f.citation.get("label_text") or f.citation.get("line_text")
            out[f.id].reasons.append(_evidence(
                f'Read by rule from a known label ("{label}", {_where(f.citation)}).', [f.citation]))
        _roll_forward(doc, doc_facts, out)
        _unfunded(doc_facts, out)
        _history(doc, doc_facts, out)
        _pro_rata(doc_facts, out)
        _scale(doc_facts, out)
        doc_findings[doc.id] = doc.findings + _missing(doc, doc_facts)

    _conflicts(documents, facts, out)

    for f in facts:
        r = out[f.id]
        if not (r.passed or r.failed):
            r.reasons.append(_evidence(
                "No check applies to this fund-level figure; it is context, never the partner's own."
                if f.entity_level == "fund" else "No check could be run on this figure.", []))
        r.flags.sort(key=lambda fl: SEVERITY_ORDER[fl["severity"]])
    return Assessment(out, doc_findings)
