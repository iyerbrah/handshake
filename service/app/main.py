"""The HTTP app. Run with: uvicorn app.main:app --port 8000 (from service/).

The committed contract is served at /openapi.json, not a schema FastAPI generates
from this code: the contract is the source of truth, and the code is checked
against it (generated models, tests), never the other way round.

Every response body is built as a generated contract model, then sent as JSON.
"""

import sqlite3
from decimal import Decimal
from pathlib import Path
from urllib.parse import quote

import yaml
from fastapi import Depends, FastAPI, File, Path as PathParam, UploadFile
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel

from app import errors, ingest, read, sources, store
from app.contract import CorrectDecisionCreate, DecisionCreate, Health
from app.errors import ApiError

CONTRACT_PATH = Path(__file__).resolve().parents[2] / "contract" / "openapi.yaml"
SPEC = yaml.safe_load(CONTRACT_PATH.read_text())
CONTRACT_VERSION: str = SPEC["info"]["version"]

# Documents never change (DECISIONS 25), so their bytes and renderings can be cached for good.
IMMUTABLE = {"Cache-Control": "private, max-age=31536000, immutable"}


def get_conn():
    conn = store.connect()
    try:
        yield conn
    finally:
        conn.close()


def _json(body: BaseModel | list[BaseModel], status: int = 200) -> JSONResponse:
    if isinstance(body, list):
        return JSONResponse([b.model_dump(mode="json") for b in body], status_code=status)
    return JSONResponse(body.model_dump(mode="json"), status_code=status)


def _not_found(what: str, ident: str) -> ApiError:
    return ApiError(404, "not_found", f"No {what} with id {ident}.")


def create_app() -> FastAPI:
    app = FastAPI(
        title=SPEC["info"]["title"],
        version=CONTRACT_VERSION,
        openapi_url=None,  # don't serve FastAPI's own schema
        docs_url=None,
        redoc_url=None,
    )
    errors.install(app)

    @app.get("/openapi.json", include_in_schema=False)
    def openapi() -> dict:
        return SPEC

    @app.get("/docs", include_in_schema=False)
    def docs():
        return get_swagger_ui_html(openapi_url="/openapi.json", title=SPEC["info"]["title"])

    @app.get("/health")
    def health():
        return _json(Health(status="ok", contract_version=CONTRACT_VERSION))

    # ---------- documents ----------

    @app.post("/documents")
    def upload_document(file: UploadFile | None = File(None), conn: sqlite3.Connection = Depends(get_conn)):
        if file is None:
            raise ApiError(422, "invalid_request", "Send the document as a multipart form field named 'file'.")
        content = file.file.read(ingest.MAX_BYTES + 1)  # never read more than the limit + 1 byte
        doc_id, created = ingest.ingest(conn, file.filename or "upload", content)
        return _json(read.document_detail(conn, doc_id), status=201 if created else 200)

    @app.get("/documents")
    def list_documents(conn: sqlite3.Connection = Depends(get_conn)):
        return _json(read.document_summaries(conn))

    @app.get("/documents/{document_id}")
    def get_document(document_id: str, conn: sqlite3.Connection = Depends(get_conn)):
        detail = read.document_detail(conn, document_id)
        if detail is None:
            raise _not_found("document", document_id)
        return _json(detail)

    def _stored(conn, document_id: str):
        doc = store.get_document(conn, document_id)
        if doc is None:
            raise _not_found("document", document_id)
        return doc, store.get_content(conn, document_id)

    @app.get("/documents/{document_id}/file")
    def get_document_file(document_id: str, conn: sqlite3.Connection = Depends(get_conn)):
        doc, content = _stored(conn, document_id)
        headers = {**IMMUTABLE, "Content-Disposition": f"inline; filename*=UTF-8''{quote(doc.filename)}"}
        return Response(content, media_type=doc.media_type, headers=headers)

    @app.get("/documents/{document_id}/pages/{page}/image")
    def get_page_image(document_id: str, page: int = PathParam(ge=1), conn: sqlite3.Connection = Depends(get_conn)):
        doc, content = _stored(conn, document_id)
        if doc.media_type != ingest.PDF:
            raise ApiError(404, "not_found", f"Document {document_id} is a spreadsheet; it has no pages.")
        png = sources.page_png(content, page)
        if png is None:
            raise ApiError(404, "not_found", f"Document {document_id} has no page {page}.")
        return Response(png, media_type="image/png", headers=IMMUTABLE)

    @app.get("/documents/{document_id}/sheets/{sheet}")
    def get_sheet(document_id: str, sheet: str, conn: sqlite3.Connection = Depends(get_conn)):
        doc, content = _stored(conn, document_id)
        if doc.media_type != ingest.XLSX:
            raise ApiError(404, "not_found", f"Document {document_id} is a PDF; it has no sheets.")
        grid = sources.sheet_grid(content, sheet)
        if grid is None:
            raise ApiError(404, "not_found", f"Document {document_id} has no sheet named {sheet!r}.")
        return _json(grid)

    # ---------- decisions ----------

    @app.get("/facts/{fact_id}/decisions")
    def list_decisions(fact_id: str, conn: sqlite3.Connection = Depends(get_conn)):
        if store.get_fact(conn, fact_id) is None:
            raise _not_found("fact", fact_id)
        return _json([read.decision_view(d) for d in store.decisions_for_fact(conn, fact_id)])

    @app.post("/facts/{fact_id}/decisions")
    def create_decision(fact_id: str, body: DecisionCreate, conn: sqlite3.Connection = Depends(get_conn)):
        fact = store.get_fact(conn, fact_id)
        if fact is None:
            raise _not_found("fact", fact_id)
        d = body.root  # already checked against the contract: accept, or correct with amount and reason
        if isinstance(d, CorrectDecisionCreate):
            store.add_decision(conn, fact_id, "correct", d.reviewer, reason=d.reason,
                               corrected_amount=Decimal(d.corrected_amount), unit=fact.unit)
        else:
            store.add_decision(conn, fact_id, "accept", d.reviewer, reason=d.reason)
        return _json(read.fact_view(conn, fact_id), status=201)

    return app


app = create_app()
