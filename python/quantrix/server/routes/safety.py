"""Safety check routes."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, Field

from quantrix.app.services import safety_service
from quantrix.server.deps import SessionDep

router = APIRouter(prefix="/api/safety", tags=["safety"])


class SafetyCheckRequest(BaseModel):
    dataset_id: str
    method_name: str
    dependent: str | None = None
    independents: list[str] = []


class SafetyWarningOut(BaseModel):
    rule: str
    severity: str
    message: str
    suggestion: str = ""
    variables: list[str] = Field(default_factory=list)


class SafetyInfoOut(BaseModel):
    rule: str
    severity: str = ""
    message: str


class SafetyReportResponse(BaseModel):
    method_name: str
    is_clean: bool
    has_errors: bool
    has_warnings: bool
    errors: list[SafetyWarningOut]
    warnings: list[SafetyWarningOut]
    info: list[SafetyInfoOut]


@router.post("/check", response_model=SafetyReportResponse)
def run_safety_check(session: SessionDep, request: SafetyCheckRequest) -> SafetyReportResponse:
    payload = safety_service.check_safety(
        session,
        dataset_id=request.dataset_id,
        method_name=request.method_name,
        dependent=request.dependent,
        independents=request.independents,
    )
    return SafetyReportResponse.model_validate(payload)
