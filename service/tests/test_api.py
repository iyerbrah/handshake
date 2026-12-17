"""Every endpoint in the contract, through the app. Every body is checked with the generated models."""

import io
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.contract import Decision, DocumentDetail, DocumentSummary, Fact, Problem, SheetGrid
from app.main import create_app

SAMPLES = Path(__file__).resolve().parents[2] / "samples"
PDF = SAMPLES / "Capital_Account_Statement_Q3_2026.pdf"
XLSX = SAMPLES / "Investor_Report_Q3_2026.xlsx"
PDF_TYPE = "application/pdf"
XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@pytest.fixture
def client():
    return TestClient(create_app(), raise_server_exceptions=False)


def upload(client, path: Path, name: str | None = None, content: bytes | None = None):
    data = content if content is not None else path.read_bytes()
    return client.post("/documents", files={"file": (name or path.name, data)})


def problem(resp, status: int, code: str) -> Problem:
    assert resp.status_code == status, resp.text
    body = Problem.model_validate(resp.json())
    assert body.code == code and body.message
    return body


def nav_of(detail: DocumentDetail) -> Fact:
    return next(f for f in detail.facts if (f.metric, f.basis, f.entity_level) == ("nav", "point_in_time", "partner"))


# ---------- upload ----------

def test_upload_is_201_then_200_for_the_same_bytes(client):
    first = upload(client, PDF)
    assert first.status_code == 201
    detail = DocumentDetail.model_validate(first.json())
    assert detail.document.media_type == PDF_TYPE and detail.document.fact_count == 10
    assert detail.document.as_of.isoformat() == "2026-09-30"

    again = upload(client, PDF, name="renamed.pdf")
    assert again.status_code == 200
    assert DocumentDetail.model_validate(again.json()).document.id == detail.document.id


def test_media_type_comes_from_the_bytes_not_the_name(client):
    resp = upload(client, XLSX, name="looks_like.pdf")
    assert resp.status_code == 201
    assert DocumentDetail.model_validate(resp.json()).document.media_type == XLSX_TYPE
    problem(upload(client, PDF, name="notes.txt", content=b"just some text"), 415, "unsupported_media_type")


def test_a_zip_that_is_not_a_workbook_is_unsupported(client):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml", "<w/>")
    problem(upload(client, PDF, name="x.docx", content=buf.getvalue()), 415, "unsupported_media_type")


def test_damaged_pdf_is_unreadable(client):
    problem(upload(client, PDF, name="broken.pdf", content=b"%PDF-1.4\nnot really a pdf"), 422, "unreadable_document")


def test_over_10_mb_is_too_large(client):
    problem(upload(client, PDF, name="big.pdf", content=b"%PDF-" + b"0" * (10 * 1024 * 1024)), 413, "file_too_large")


def test_no_file_is_invalid_request(client):
    body = problem(client.post("/documents", data={"note": "no file"}), 422, "invalid_request")
    assert "'file'" in body.message


# ---------- reading documents ----------

def test_list_is_newest_first_with_counts(client):
    pdf_id = upload(client, PDF).json()["document"]["id"]
    xlsx_id = upload(client, XLSX).json()["document"]["id"]
    resp = client.get("/documents")
    assert resp.status_code == 200
    docs = [DocumentSummary.model_validate(d) for d in resp.json()]
    assert [d.id for d in docs] == [xlsx_id, pdf_id]
    assert [(d.fact_count, d.flagged_count) for d in docs] == [(7, 1), (10, 1)]  # NAV on each: conflict


def test_get_document_and_unknown_document(client):
    doc_id = upload(client, XLSX).json()["document"]["id"]
    detail = DocumentDetail.model_validate(client.get(f"/documents/{doc_id}").json())
    assert [f.citation.cell for f in detail.facts] == ["D8", "D9", "D10", "D11", "D12", "D16", "D19"]
    problem(client.get("/documents/nope"), 404, "not_found")


def test_original_file_comes_back_byte_for_byte(client):
    doc_id = upload(client, PDF).json()["document"]["id"]
    resp = client.get(f"/documents/{doc_id}/file")
    assert resp.status_code == 200 and resp.content == PDF.read_bytes()
    assert resp.headers["content-type"] == PDF_TYPE
    assert "Capital_Account_Statement_Q3_2026.pdf" in resp.headers["content-disposition"]
    problem(client.get("/documents/nope/file"), 404, "not_found")


# ---------- the source views ----------

def test_page_image_is_a_png_of_the_whole_page(client):
    detail = DocumentDetail.model_validate(upload(client, PDF).json())
    citation = nav_of(detail).citation
    resp = client.get(f"/documents/{detail.document.id}/pages/{citation.page}/image")
    assert resp.status_code == 200 and resp.headers["content-type"] == "image/png"
    image = Image.open(io.BytesIO(resp.content))
    # The desk scales a bbox by image width / page_width: 2 pixels per point here.
    assert image.width / citation.page_width == pytest.approx(2, abs=0.01)
    assert image.height / citation.page_height == pytest.approx(2, abs=0.01)


def test_page_image_errors(client):
    pdf_id = upload(client, PDF).json()["document"]["id"]
    xlsx_id = upload(client, XLSX).json()["document"]["id"]
    problem(client.get(f"/documents/{pdf_id}/pages/4/image"), 404, "not_found")
    problem(client.get(f"/documents/{pdf_id}/pages/0/image"), 422, "invalid_request")
    problem(client.get(f"/documents/{xlsx_id}/pages/1/image"), 404, "not_found")


def test_sheet_grid_shows_cells_as_stored_and_merges(client):
    detail = DocumentDetail.model_validate(upload(client, XLSX).json())
    sheet = nav_of(detail).citation.sheet
    resp = client.get(f"/documents/{detail.document.id}/sheets/{sheet}")  # "Investor Statement": has a space
    assert resp.status_code == 200
    grid = SheetGrid.model_validate(resp.json())
    assert grid.sheet == "Investor Statement"
    assert len(grid.rows) == 21 and {len(r) for r in grid.rows} == {4}
    cells = {c.ref: c.value for row in grid.rows for c in row}
    assert cells["D12"] == "3401000" and cells["D19"] == "-132500" and cells["A12"] == "Closing balance"
    assert cells["B12"] is None  # inside a merge: empty, as stored
    assert "A12:C12" in grid.merged_ranges and grid.merged_ranges[0] == "A1:D1"


def test_sheet_errors(client):
    pdf_id = upload(client, PDF).json()["document"]["id"]
    xlsx_id = upload(client, XLSX).json()["document"]["id"]
    problem(client.get(f"/documents/{xlsx_id}/sheets/Nope"), 404, "not_found")
    problem(client.get(f"/documents/{pdf_id}/sheets/Investor Statement"), 404, "not_found")


# ---------- decisions ----------

def test_accept_then_correct_then_history(client):
    upload(client, PDF)
    xlsx = DocumentDetail.model_validate(upload(client, XLSX).json())
    nav = nav_of(xlsx)
    assert client.get(f"/facts/{nav.id}/decisions").json() == []

    resp = client.post(f"/facts/{nav.id}/decisions", json={"action": "accept", "reviewer": "ram"})
    assert resp.status_code == 201
    accepted = Fact.model_validate(resp.json())
    assert accepted.review_status == "accepted" and accepted.current_value.amount == "3401000"
    assert accepted.latest_decision.action == "accept" and accepted.latest_decision.corrected_value is None

    resp = client.post(f"/facts/{nav.id}/decisions", json={
        "action": "correct", "reviewer": "ram", "corrected_amount": "3410000",
        "reason": "Movement rows D15:D19 add up to 3,410,000, matching the administrator's statement"})
    assert resp.status_code == 201
    corrected = Fact.model_validate(resp.json())
    assert (corrected.review_status, corrected.current_value.amount, corrected.extracted_value.amount) == (
        "corrected", "3410000", "3401000")
    assert corrected.latest_decision.corrected_value.unit == "USD"
    assert corrected.flags == []  # the returned fact is already re-checked: conflict and mismatch gone

    history = [Decision.model_validate(d) for d in client.get(f"/facts/{nav.id}/decisions").json()]
    assert [d.action for d in history] == ["accept", "correct"]
    assert history[1].decided_at.tzinfo is not None


@pytest.mark.parametrize(
    "body, words",
    [
        ({"action": "correct", "reviewer": "ram", "reason": "x"}, "'corrected_amount' is required"),
        ({"action": "correct", "reviewer": "ram", "corrected_amount": "1"}, "'reason' is required"),
        ({"action": "correct", "reviewer": "ram", "corrected_amount": "1", "reason": ""}, "'reason' must not be empty"),
        ({"action": "correct", "reviewer": "ram", "corrected_amount": "3,410,000", "reason": "x"}, "plain amount"),
        ({"action": "correct", "reviewer": "ram", "corrected_amount": "-1", "reason": "x"}, "plain amount"),
        ({"action": "accept", "reviewer": "ram", "corrected_amount": "1"}, "'corrected_amount' is not an accepted"),
        ({"action": "maybe", "reviewer": "ram"}, "'action' must be one of"),
        ({"reviewer": "ram"}, "'action' is required"),
        ({"action": "accept", "reviewer": ""}, "'reviewer' must not be empty"),
    ],
)
def test_bad_decisions_are_refused_in_plain_words(client, body, words):
    fact_id = upload(client, XLSX).json()["facts"][0]["id"]
    resp = client.post(f"/facts/{fact_id}/decisions", json=body)
    assert words in problem(resp, 422, "invalid_request").message
    assert client.get(f"/facts/{fact_id}/decisions").json() == []  # nothing was stored


def test_decisions_on_an_unknown_fact(client):
    problem(client.get("/facts/nope/decisions"), 404, "not_found")
    problem(client.post("/facts/nope/decisions", json={"action": "accept", "reviewer": "ram"}), 404, "not_found")
