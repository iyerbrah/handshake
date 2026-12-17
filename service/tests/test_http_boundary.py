"""The boundary over real HTTP: a real uvicorn process, a real socket, a fresh database.

Upload, extract, correct, read back, and read back again after a restart. Every
response is checked against the models generated from the contract, so this is
the contract test from the outside.
"""

import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest
import yaml

from app.contract import Decision, DocumentDetail, DocumentSummary, Fact, Health, Problem

SERVICE_DIR = Path(__file__).resolve().parents[1]
REPO_DIR = SERVICE_DIR.parent
PDF = REPO_DIR / "samples" / "Capital_Account_Statement_Q3_2026.pdf"
XLSX = REPO_DIR / "samples" / "Investor_Report_Q3_2026.xlsx"
SPEC = yaml.safe_load((REPO_DIR / "contract" / "openapi.yaml").read_text())


class Server:
    """uvicorn app.main:app on a free port, against the database file it is given."""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.proc = None
        self.url = None

    def start(self) -> None:
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        self.url = f"http://127.0.0.1:{port}"
        env = {**os.environ, "HANDSHAKE_DB_PATH": str(self.db_path)}
        log = self.db_path.with_suffix(".log").open("ab")  # a file, not a pipe: a full pipe would stall the server
        self.proc = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)],
            cwd=SERVICE_DIR, env=env, stdout=log, stderr=subprocess.STDOUT,
        )
        log.close()  # the child keeps its own handle
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            if self.proc.poll() is not None:
                raise RuntimeError("uvicorn exited:\n" + self.db_path.with_suffix(".log").read_text())
            try:
                if httpx.get(f"{self.url}/health", timeout=0.5).status_code == 200:
                    return
            except httpx.TransportError:
                time.sleep(0.1)
        raise RuntimeError("uvicorn did not start in 20 seconds")

    def stop(self) -> None:
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            self.proc.wait(timeout=10)


@pytest.fixture
def server(tmp_path):
    srv = Server(tmp_path / "boundary.sqlite3")  # a new, empty database: never leftover data
    srv.start()
    yield srv
    srv.stop()


def problem(resp: httpx.Response, status: int, code: str) -> Problem:
    assert resp.status_code == status, resp.text
    assert resp.headers["content-type"].startswith("application/json")
    body = Problem.model_validate(resp.json())
    assert body.code == code
    return body


def nav(detail: DocumentDetail) -> Fact:
    return next(f for f in detail.facts if (f.metric, f.basis, f.entity_level) == ("nav", "point_in_time", "partner"))


def upload(http: httpx.Client, path: Path) -> httpx.Response:
    return http.post("/documents", files={"file": (path.name, path.read_bytes())})


def test_upload_extract_correct_read_back(server):
    with httpx.Client(base_url=server.url, timeout=30) as http:
        # The service says which contract it implements, and serves that contract.
        assert Health.model_validate(http.get("/health").json()).contract_version == SPEC["info"]["version"]
        assert http.get("/openapi.json").json() == SPEC

        # Upload the administrator's PDF: extracted, no conflict yet (nothing to disagree with).
        resp = upload(http, PDF)
        assert resp.status_code == 201
        pdf = DocumentDetail.model_validate(resp.json())
        assert nav(pdf).extracted_value.amount == "3410000" and nav(pdf).flags == []
        assert [f.code for f in pdf.findings] == ["instruction_like_text"]

        # The same bytes again: the earlier document, nothing new.
        again = upload(http, PDF)
        assert again.status_code == 200
        assert DocumentDetail.model_validate(again.json()).document.id == pdf.document.id

        # Upload the manager's spreadsheet: its NAV fails its own roll-forward and disagrees with the PDF.
        resp = upload(http, XLSX)
        assert resp.status_code == 201
        xlsx = DocumentDetail.model_validate(resp.json())
        xlsx_nav = nav(xlsx)
        assert xlsx_nav.extracted_value.amount == "3401000"
        assert {f.code for f in xlsx_nav.flags} == {"arithmetic_mismatch", "cross_document_conflict"}

        # Reading the PDF again now shows the conflict, pointing at the spreadsheet's cell.
        pdf = DocumentDetail.model_validate(http.get(f"/documents/{pdf.document.id}").json())
        [conflict] = nav(pdf).flags
        assert conflict.code == "cross_document_conflict" and conflict.related_fact_ids == [xlsx_nav.id]
        assert (conflict.citations[0].document_id, conflict.citations[0].cell) == (xlsx.document.id, "D12")

        # A reviewer corrects the spreadsheet's NAV.
        resp = http.post(f"/facts/{xlsx_nav.id}/decisions", json={
            "action": "correct", "reviewer": "ram", "corrected_amount": "3410000",
            "reason": "Movement rows D15:D19 add up to 3,410,000, matching the administrator's statement",
        })
        assert resp.status_code == 201
        corrected = Fact.model_validate(resp.json())
        assert corrected.review_status == "corrected" and corrected.flags == []

        # Read back: the stored state, as anyone else would now see it.
        assert_corrected_state(http, pdf.document.id, xlsx.document.id, xlsx_nav.id)

        # Errors at the boundary are Problems with the contract's codes.
        problem(http.post("/documents", files={"file": ("notes.txt", b"plain text")}), 415, "unsupported_media_type")
        problem(http.get("/documents/no-such-id"), 404, "not_found")
        problem(http.get("/no/such/path"), 404, "not_found")
        problem(http.delete(f"/documents/{pdf.document.id}"), 405, "invalid_request")
        problem(http.post(f"/facts/{xlsx_nav.id}/decisions", json={"action": "correct", "reviewer": "ram"}),
                422, "invalid_request")

    # Restart the service on the same database: the decision and the derived state survive.
    server.stop()
    server.start()
    with httpx.Client(base_url=server.url, timeout=30) as http:
        assert_corrected_state(http, pdf.document.id, xlsx.document.id, xlsx_nav.id)


def assert_corrected_state(http: httpx.Client, pdf_id: str, xlsx_id: str, nav_id: str) -> None:
    xlsx = DocumentDetail.model_validate(http.get(f"/documents/{xlsx_id}").json())
    stored = nav(xlsx)
    assert stored.id == nav_id
    assert stored.extracted_value.amount == "3401000"  # what the document said, never changed
    assert stored.current_value.amount == "3410000"  # what the reviewer decided
    assert stored.review_status == "corrected" and stored.flags == []
    assert stored.latest_decision.reviewer == "ram"

    pdf = DocumentDetail.model_validate(http.get(f"/documents/{pdf_id}").json())
    assert nav(pdf).flags == []  # the two documents now agree, so the conflict is gone

    history = [Decision.model_validate(d) for d in http.get(f"/facts/{nav_id}/decisions").json()]
    assert [(d.action, d.corrected_value.amount) for d in history] == [("correct", "3410000")]

    summaries = [DocumentSummary.model_validate(d) for d in http.get("/documents").json()]
    assert [(s.id, s.flagged_count, s.reviewed_count) for s in summaries] == [(xlsx_id, 0, 1), (pdf_id, 0, 0)]
