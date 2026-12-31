"""Analysis plan and execution routes."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from quantrix.app.services import analysis_service, plan_service
from quantrix.server.deps import SessionDep

router = APIRouter(prefix="/api/analysis", tags=["analysis"])


class PlanRequest(BaseModel):
    dataset_id: str
    question: str


class PlanStructuredRequest(BaseModel):
    dataset_id: str
    goal: str
    dependent: str | None = None
    independents: list[str] = []


class PlanResponse(BaseModel):
    question: str
    question_type: str
    design: str
    recommendations: list[dict[str, Any]]
    notes: list[str] = Field(default_factory=list)


class ExecuteRequest(BaseModel):
    dataset_id: str
    method_name: str
    dependent: str | None = None
    independents: list[str] = []


class ExecuteResponse(BaseModel):
    method_name: str = ""
    method_family: str = ""
    n_samples: int = 0
    statistics: dict[str, float] = Field(default_factory=dict)
    effect_sizes: dict[str, float] = Field(default_factory=dict)
    tables: list[dict[str, Any]] = Field(default_factory=list)
    dv_label: str = ""
    iv_label: str = ""
    group_labels: list[str] = Field(default_factory=list)
    sig_text: str = ""
    effect_size_text: str = ""
    errors: list[str] = Field(default_factory=list)
    misc: dict[str, Any] = Field(default_factory=dict)
    charts: list[dict[str, Any]] = Field(default_factory=list)
    safety_report: dict[str, Any] | None = None


def _to_plan_response(plan: dict[str, Any]) -> PlanResponse:
    return PlanResponse(
        question=plan["question"],
        question_type=plan["question_type"],
        design=plan["design"],
        recommendations=plan["recommendations"],
        notes=plan["notes"],
    )


@router.post("/plan", response_model=PlanResponse)
def get_analysis_plan(session: SessionDep, request: PlanRequest) -> PlanResponse:
    plan = plan_service.plan_from_question(session, request.dataset_id, request.question)
    return _to_plan_response(plan)


@router.post("/plan-structured", response_model=PlanResponse)
def get_analysis_plan_structured(
    session: SessionDep, request: PlanStructuredRequest
) -> PlanResponse:
    plan = plan_service.plan_structured(
        session,
        dataset_id=request.dataset_id,
        goal=request.goal,
        dependent=request.dependent,
        independents=request.independents,
    )
    return _to_plan_response(plan)


@router.post("/execute", response_model=ExecuteResponse)
def execute_analysis_route(session: SessionDep, request: ExecuteRequest) -> ExecuteResponse:
    result = analysis_service.execute(
        session,
        dataset_id=request.dataset_id,
        method_name=request.method_name,
        dependent=request.dependent,
        independents=request.independents,
    )
    return ExecuteResponse.model_validate(result)
