"""Report generation routes."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from quantrix.app.services import report_service
from quantrix.server.deps import SessionDep

router = APIRouter(prefix="/api/report", tags=["report"])


class ReportRequest(BaseModel):
    title: str = "Quantrix Analysis Report"
    dataset_id: str
    method_name: str
    dependent: str | None = None
    independents: list[str] = []
    format: Literal["apa"] = "apa"


class ReportResponse(BaseModel):
    title: str
    format: str
    markdown: str
    html: str
    section_count: int


@router.post("/generate", response_model=ReportResponse)
def generate_report(session: SessionDep, request: ReportRequest) -> ReportResponse:
    payload = report_service.generate_report(
        session,
        title=request.title,
        dataset_id=request.dataset_id,
        method_name=request.method_name,
        dependent=request.dependent,
        independents=request.independents,
        fmt=request.format,
    )
    return ReportResponse.model_validate(payload)
