"""Checks, flags and confidence, read back through the same path the API uses."""

import hashlib
from decimal import Decimal
from pathlib import Path

import pytest

from app import checks, read, store
from app.extract_pdf import extract_pdf
from app.extract_xlsx import extract_xlsx
from app.ingest import ingest
from app.records import NewDocument
from tests.pdfmaker import OTHER_LAYOUT, make_pdf
from tests.test_extract_xlsx import HEADER as XLSX_HEADER, workbook

SAMPLES = Path(__file__).resolve().parents[2] / "samples"
PDF = SAMPLES / "Capital_Account_Statement_Q3_2026.pdf"
XLSX = SAMPLES / "Investor_Report_Q3_2026.xlsx"


@pytest.fixture
def conn():
    c = store.connect()
    yield c
    c.close()


def upload(conn, path: Path) -> str:
    return ingest(conn, path.name, path.read_bytes())[0]


def upload_tweaked(conn, path: Path, tweak) -> str:
    """Store a sample with its extraction altered, to make one check fail on purpose."""
    content = path.read_bytes()
    doc_id = store.new_id()
    result = (extract_pdf if path.suffix == ".pdf" else extract_xlsx)(doc_id, content)
    tweak(result)
    return store.insert_document(conn, NewDocument(
        id=doc_id, sha256=hashlib.sha256(content + b"tweaked").hexdigest(), filename="tweaked" + path.suffix,
        media_type="application/pdf", content=content, fund_name=result.fund_name,
        partner_name=result.partner_name, as_of=result.as_of, facts=result.facts,
        findings=result.findings, supports=result.supports,
    ))[0]


def fact(detail, metric, basis, entity="partner"):
    [f] = [f for f in detail.facts if (f.metric, f.basis, f.entity_level) == (metric, basis, entity)]
    return f


def codes(f):
    return [fl.code for fl in f.flags]


def reasons(f):
    return " | ".join(r.text for r in f.confidence.reasons)


# ---------- the sign rule ----------

def test_roll_forward_sign_rule():
    D = Decimal
    # PDF: 3,150,000 + 180,000 + (37,500) + 250,000 - 132,500
    assert checks.roll_forward_expected(D(3150000), D(180000), D(-37500), D(250000), D(132500)) == D(3410000)
    # XLSX reports 3,401,000: the same arithmetic does not reach it
    assert checks.roll_forward_expected(D(3150000), D(180000), D(-37500), D(250000), D(132500)) != D(3401000)


# ---------- the PDF on its own ----------

def test_pdf_alone_every_partner_figure_is_high_with_reasons(conn):
    d = read.document_detail(conn, upload(conn, PDF))
    partner = [f for f in d.facts if f.entity_level == "partner"]
    assert {f.confidence.level for f in partner} == {"high"}
    assert all(f.flags == [] for f in d.facts)
    assert d.document.flagged_count == 0

    nav = fact(d, "nav", "point_in_time")
    assert "roll-forward adds up" in reasons(nav)
    assert "2% share of fund commitments" in reasons(nav) and "170,500,000" in reasons(nav)
    contrib = fact(d, "contributions", "inception_to_date")
    assert "Matches page 3" in reasons(contrib) and "Unfunded commitment checks out" in reasons(contrib)
    assert "fund capital called to date 162,500,000" in reasons(contrib)
    assert "Matches the Q3 2026 row on page 3 (132.5 thousand)" in reasons(fact(d, "distributions", "period"))


def test_pdf_reasons_cite_the_pages_they_rely_on(conn):
    d = read.document_detail(conn, upload(conn, PDF))
    nav = fact(d, "nav", "point_in_time")
    pro_rata = next(r for r in nav.confidence.reasons if "share" in r.text)
    assert {c.page for c in pro_rata.citations} == {1, 2}
    p3 = next(r for r in fact(d, "distributions", "inception_to_date").confidence.reasons if "page 3" in r.text)
    assert {c.page for c in p3.citations} == {1, 3}


def test_pdf_fund_figures_are_context_only(conn):
    d = read.document_detail(conn, upload(conn, PDF))
    fund = [f for f in d.facts if f.entity_level == "fund"]
    assert len(fund) == 3 and {f.confidence.level for f in fund} == {"medium"}
    assert all("never the partner's own" in reasons(f) for f in fund)


def test_pdf_findings_are_the_instruction_note_only(conn):
    d = read.document_detail(conn, upload(conn, PDF))
    assert [f.code for f in d.findings] == ["instruction_like_text"]


# ---------- the XLSX on its own ----------

def test_xlsx_alone_nav_fails_its_own_roll_forward(conn):
    d = read.document_detail(conn, upload(conn, XLSX))
    nav = fact(d, "nav", "point_in_time")
    assert codes(nav) == ["arithmetic_mismatch"] and nav.flags[0].severity == "error"
    assert "3,410,000" in nav.flags[0].message and "a difference of 9,000" in nav.flags[0].message
    assert {c.cell for c in nav.flags[0].citations} == {"D12", "D15", "D16", "D17", "D18", "D19"}
    assert nav.confidence.level == "medium"
    # One problem, one flag: the period figures are medium with a reason, but not flagged.
    for basis_fact in (fact(d, "contributions", "period"), fact(d, "distributions", "period")):
        assert basis_fact.flags == [] and basis_fact.confidence.level == "medium"
        assert "does not add up" in reasons(basis_fact)
    assert fact(d, "distributions", "inception_to_date").confidence.level == "medium"  # nothing to check it
    assert d.document.flagged_count == 1


# ---------- both documents: the conflict ----------

def test_every_partner_fact_pairs_with_exactly_one_fact_in_the_other_document(conn):
    """A missed pairing looks exactly like agreement, so the conflict key is tested directly."""
    pdf_id, xlsx_id = upload(conn, PDF), upload(conn, XLSX)
    docs = {d.id: d for d in store.list_documents(conn)}
    keys = {
        doc_id: [checks.conflict_key(docs[doc_id], f) for f in store.facts_for_document(conn, doc_id)
                 if f.entity_level == "partner"]
        for doc_id in (pdf_id, xlsx_id)
    }
    assert len(keys[pdf_id]) == len(keys[xlsx_id]) == 7
    assert None not in keys[pdf_id] + keys[xlsx_id]
    for k in keys[pdf_id]:
        assert keys[xlsx_id].count(k) == 1, k
    for k in keys[xlsx_id]:
        assert keys[pdf_id].count(k) == 1, k


def test_nav_conflict_appears_on_both_sides_and_nowhere_else(conn):
    pdf_id, xlsx_id = upload(conn, PDF), upload(conn, XLSX)
    pdf, xlsx = read.document_detail(conn, pdf_id), read.document_detail(conn, xlsx_id)
    pdf_nav, xlsx_nav = fact(pdf, "nav", "point_in_time"), fact(xlsx, "nav", "point_in_time")

    [c] = [fl for fl in pdf_nav.flags if fl.code == "cross_document_conflict"]
    assert c.severity == "error" and c.related_fact_ids == [xlsx_nav.id]
    assert c.citations[0].document_id == xlsx_id and c.citations[0].cell == "D12"
    assert "reports 3,401,000 USD" in c.message
    assert "This document's own checks support its figure" in c.message
    assert "Investor_Report_Q3_2026.xlsx's own checks do not support its figure" in c.message
    assert "cross_document_conflict" in codes(xlsx_nav)

    others = [f for f in pdf.facts + xlsx.facts if f.id not in (pdf_nav.id, xlsx_nav.id)]
    assert all("cross_document_conflict" not in codes(f) for f in others)
    assert pdf_nav.confidence.level == "high"  # its own arithmetic holds; the conflict is a flag, not doubt


def test_correcting_the_xlsx_nav_clears_the_conflict_and_the_mismatch(conn):
    pdf_id, xlsx_id = upload(conn, PDF), upload(conn, XLSX)
    xlsx_nav = fact(read.document_detail(conn, xlsx_id), "nav", "point_in_time")
    store.add_decision(conn, xlsx_nav.id, "correct", "ram", reason="Roll-forward D15:D19 adds to 3,410,000",
                       corrected_amount=Decimal("3410000"), unit="USD")

    xlsx_nav = fact(read.document_detail(conn, xlsx_id), "nav", "point_in_time")
    assert xlsx_nav.flags == []
    assert (xlsx_nav.extracted_value.amount, xlsx_nav.current_value.amount) == ("3401000", "3410000")
    assert xlsx_nav.review_status == "corrected" and xlsx_nav.confidence.level == "high"
    assert fact(read.document_detail(conn, pdf_id), "nav", "point_in_time").flags == []


# ---------- page 3 disagreeing with page 1 ----------

def test_page_3_cumulative_disagreeing_flags_the_page_1_figure(conn):
    def tweak(r):
        r.supports["history"]["cumulative"]["contributions"]["amount"] = "3240000"
    d = read.document_detail(conn, upload_tweaked(conn, PDF, tweak))
    f = fact(d, "contributions", "inception_to_date")
    [flag] = f.flags
    assert flag.code == "arithmetic_mismatch" and flag.severity == "error"
    assert "quarters add up to 3,250,000, not the Cumulative row's 3,240,000" in flag.message
    assert "differs from this figure (3,250,000)" in flag.message
    assert {c.page for c in flag.citations} == {1, 3}
    assert f.confidence.level == "medium"


def test_page_3_quarter_row_disagreeing_flags_the_period_figure(conn):
    def tweak(r):
        r.supports["history"]["quarters"][-1]["distributions"]["amount"] = "123500"
    d = read.document_detail(conn, upload_tweaked(conn, PDF, tweak))
    f = fact(d, "distributions", "period")
    assert codes(f) == ["arithmetic_mismatch"]
    assert "Q3 2026 row" in f.flags[0].message
    # The to-date figure is flagged too: the quarters no longer add up to Cumulative.
    assert codes(fact(d, "distributions", "inception_to_date")) == ["arithmetic_mismatch"]


# ---------- pro-rata only corroborates ----------

def test_pro_rata_miss_adds_nothing_and_costs_nothing(conn):
    d = read.document_detail(conn, upload(conn, PDF))
    fund_nav = fact(d, "nav", "point_in_time", "fund")
    store.add_decision(conn, fund_nav.id, "correct", "ram", reason="test", corrected_amount=Decimal("180000000"),
                       unit="USD")
    nav = fact(read.document_detail(conn, d.document.id), "nav", "point_in_time")
    assert "share" not in reasons(nav)  # no reason at all on a miss
    assert nav.flags == [] and nav.confidence.level == "high"


def test_pro_rata_is_not_applied_to_commitment(conn):
    d = read.document_detail(conn, upload(conn, PDF))
    assert "share" not in reasons(fact(d, "commitment", "point_in_time"))


# ---------- missing and undated figures ----------

def test_undated_statement_says_found_but_not_dated_with_the_cell(conn):
    rows = [r for r in XLSX_HEADER if r[:1] != ["Reporting date"]] + [
        ["CAPITAL POSITION"],
        ["Capital committed", None, None, 5000000],
    ]
    doc_id, _ = ingest(conn, "undated.xlsx", workbook(rows))
    d = read.document_detail(conn, doc_id)
    assert d.facts == []
    [undated] = [f for f in d.findings if f.metric == "commitment"]
    assert undated.code == "metric_not_found" and undated.severity == "warning"
    assert undated.message == ("Commitment was found in D6 but not extracted, because the statement's "
                               "reporting date could not be found.")
    assert (undated.citations[0].cell, undated.citations[0].label_cell) == ("D6", "A6")
    # The figures that really are absent still say so, and commitment is not reported twice.
    missing = {f.metric for f in d.findings if f.message.endswith("was not found in this document.")}
    assert missing == {"contributions", "unfunded_commitment", "distributions", "nav"}


def test_missing_figure_is_a_finding_and_its_check_cannot_run(conn):
    rows = XLSX_HEADER + [
        ["CAPITAL POSITION"],
        ["Capital committed", None, None, 5000000],
        ["Paid-in capital", None, None, 3250000],
    ]
    d = read.document_detail(conn, ingest(conn, "partial.xlsx", workbook(rows))[0])
    assert {f.metric for f in d.findings} == {"unfunded_commitment", "distributions", "nav"}
    assert next(f for f in d.findings if f.metric == "unfunded_commitment").message == \
        "Unfunded commitment was not found in this document."
    assert fact(d, "commitment", "point_in_time").confidence.level == "medium"
    assert "No check could be run" in reasons(fact(d, "commitment", "point_in_time"))


def test_unrecognised_layout_says_so_instead_of_not_found(conn):
    d = read.document_detail(conn, ingest(conn, "other.pdf", make_pdf([OTHER_LAYOUT]))[0])
    assert d.facts == []
    assert [(f.code, f.metric) for f in d.findings] == [
        ("metric_not_found", m) for m in ("commitment", "contributions", "unfunded_commitment", "distributions", "nav")]
    assert d.findings[0].message == (
        "Commitment could not be read: this document's layout was not recognised, so no figures were "
        "read from it. A person should check the document.")
    assert not any("not found in this document" in f.message for f in d.findings)


def test_samples_have_recognised_layouts(conn):
    assert extract_pdf("d", PDF.read_bytes()).sections_found > 0
    assert extract_xlsx("d", XLSX.read_bytes()).sections_found > 0


def test_scale_conversion_is_an_info_flag_that_does_not_count_as_flagged(conn):
    rows = [r if r[:1] != ["Amounts in"] else ["Amounts in", None, None, "USD thousands"] for r in XLSX_HEADER]
    d = read.document_detail(conn, ingest(conn, "k.xlsx", workbook(rows + [
        ["CAPITAL POSITION"], ["Closing balance", None, None, 3410.5]]))[0])
    nav = fact(d, "nav", "point_in_time")
    assert [(fl.code, fl.severity) for fl in nav.flags] == [("scale_converted", "info")]
    assert "Printed in thousands (3410.5) and converted to 3,410,500" in nav.flags[0].message
    assert d.document.flagged_count == 0
