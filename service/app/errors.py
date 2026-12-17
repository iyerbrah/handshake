"""Every error leaves the service in the contract's Problem shape: {code, message}.

FastAPI's own errors ({"detail": ...}) do not match the contract, so each kind of
failure is caught here and rewritten: our own ApiError, framework HTTP errors
(unknown path, wrong method), request validation errors, and anything unexpected.
"""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.contract import Problem

log = logging.getLogger(__name__)

# The contract's fixed set of codes, by HTTP status. Anything else in 4xx is a bad request.
CODE_BY_STATUS = {
    404: "not_found",
    413: "file_too_large",
    415: "unsupported_media_type",
    500: "internal_error",
}


class ApiError(Exception):
    """Raise this from service code to send a specific Problem."""

    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def problem(status: int, code: str, message: str, headers: dict | None = None) -> JSONResponse:
    body = Problem(code=code, message=message)  # validated against the contract
    return JSONResponse(body.model_dump(), status_code=status, headers=headers)


def install(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def on_api_error(request: Request, exc: ApiError):
        return problem(exc.status, exc.code, exc.message)

    @app.exception_handler(StarletteHTTPException)
    async def on_http_error(request: Request, exc: StarletteHTTPException):
        status = exc.status_code
        if status == 404:
            message = f"Nothing found at {request.url.path}."
        elif status == 405:
            message = f"{request.method} is not allowed on {request.url.path}."
        else:
            message = str(exc.detail)
        code = CODE_BY_STATUS.get(status, "internal_error" if status >= 500 else "invalid_request")
        return problem(status, code, message, headers=getattr(exc, "headers", None))

    @app.exception_handler(RequestValidationError)
    async def on_validation_error(request: Request, exc: RequestValidationError):
        parts = []
        for err in exc.errors()[:3]:
            where = ".".join(str(p) for p in err.get("loc", ()) if p != "body") or "request"
            parts.append(f"{where}: {err.get('msg', 'invalid')}")
        return problem(422, "invalid_request", "The request is not valid. " + "; ".join(parts) + ".")

    @app.exception_handler(Exception)
    async def on_unexpected(request: Request, exc: Exception):
        log.exception("Unhandled error on %s %s", request.method, request.url.path)
        return problem(500, "internal_error", "Something went wrong in the service. The error has been logged.")
