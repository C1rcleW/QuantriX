"""FastAPI application — Quantrix backend server."""

from __future__ import annotations

import os

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from quantrix.app.errors import (
    AnalysisBlocked,
    AnalysisFailed,
    AnalysisInternalError,
    AppError,
    DatasetNotFound,
    ImportFailed,
    InvalidRequest,
    UnsupportedFormat,
    UnsupportedLanguage,
    VariableNotFound,
)
from quantrix.app.state import SessionState
from quantrix.server.routes.analysis import router as analysis_router
from quantrix.server.routes.chat import router as chat_router
from quantrix.server.routes.dag import router as dag_router
from quantrix.server.routes.data import router as data_router
from quantrix.server.routes.report import router as report_router
from quantrix.server.routes.safety import router as safety_router
from quantrix.spi import load_entry_point_plugins

_DEFAULT_ORIGINS = ["http://127.0.0.1:5173", "http://localhost:5173"]

_ERROR_STATUS: dict[type[AppError], int] = {
    DatasetNotFound: 404,
    VariableNotFound: 422,
    UnsupportedFormat: 400,
    ImportFailed: 422,
    InvalidRequest: 400,
    AnalysisBlocked: 409,
    AnalysisFailed: 422,
    AnalysisInternalError: 500,
    UnsupportedLanguage: 400,
}


def _allowed_origins() -> list[str]:
    raw = os.environ.get("QUANTRIX_ALLOWED_ORIGINS", "")
    configured = [origin.strip() for origin in raw.split(",") if origin.strip()]
    return configured or _DEFAULT_ORIGINS


async def _handle_app_error(_request: Request, exc: Exception) -> JSONResponse:
    status = 500
    for error_type, code in _ERROR_STATUS.items():
        if isinstance(exc, error_type):
            status = code
            break
    detail = str(exc) or "Request failed"
    return JSONResponse(status_code=status, content={"detail": detail})


def create_app() -> FastAPI:
    load_entry_point_plugins()
    application = FastAPI(title="Quantrix", version="0.1.0")
    application.state.session = SessionState()

    application.add_middleware(
        CORSMiddleware,
        allow_origins=_allowed_origins(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    for error_type in _ERROR_STATUS:
        application.add_exception_handler(error_type, _handle_app_error)

    application.include_router(data_router)
    application.include_router(analysis_router)
    application.include_router(safety_router)
    application.include_router(chat_router)
    application.include_router(report_router)
    application.include_router(dag_router)

    @application.get("/api/health")
    async def health_check() -> dict[str, str]:
        return {"status": "ok", "version": "0.1.0"}

    return application


def reset_session(application: FastAPI) -> SessionState:
    """Replace the application session (used by tests and future multi-session)."""
    session = SessionState()
    application.state.session = session
    return session


app = create_app()
