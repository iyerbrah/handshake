"""The HTTP app. Run with: uvicorn app.main:app --port 8000 (from service/).

The committed contract is served at /openapi.json, not a schema FastAPI generates
from this code: the contract is the source of truth, and the code is checked
against it (generated models, tests), never the other way round.
"""

from pathlib import Path

import yaml
from fastapi import FastAPI
from fastapi.openapi.docs import get_swagger_ui_html

from app import errors
from app.contract import Health

CONTRACT_PATH = Path(__file__).resolve().parents[2] / "contract" / "openapi.yaml"
SPEC = yaml.safe_load(CONTRACT_PATH.read_text())
CONTRACT_VERSION: str = SPEC["info"]["version"]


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
    def health() -> Health:
        return Health(status="ok", contract_version=CONTRACT_VERSION)

    return app


app = create_app()
