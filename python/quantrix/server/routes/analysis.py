"""Analysis plan routes.

POST   /api/analysis/plan           — Submit a research question, get method recommendations
POST   /api/analysis/plan-structured — Submit goal + variables, get method recommendations
POST   /api/analysis/execute        — Execute a statistical analysis
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from quantrix.core.dataset import Dataset
from quantrix.core.metadata import VariableMetadata
from quantrix.core.types import VariableType
from quantrix.dag.tracker import get_tracker
from quantrix.planner.recommendation import ResearchPlanner
from quantrix.safety.engine import create_default_safety_net
from quantrix.server.registry import get_dataset, get_import_node_id
from quantrix.stats.registry import execute_analysis

router = APIRouter(prefix="/api/analysis", tags=["analysis"])


def _group_values(dataset: Dataset, ivs: list[VariableMetadata]) -> list[str] | None:
    """Distinct sorted values of a categorical grouping variable, for export."""
    if not ivs or dataset.data is None:
        return None
    iv = ivs[0]
    if iv.variable_type == VariableType.CONTINUOUS or iv.name not in dataset.data.columns:
        return None
    values = dataset.data[iv.name].drop_nulls().unique().sort().to_list()
    if not values or len(values) > 10:
        return None
    return [str(v) for v in values]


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


@router.post("/plan", response_model=PlanResponse)
def get_analysis_plan(request: PlanRequest) -> PlanResponse:
    """Generate an analysis plan from a research question.

    Returns ranked method recommendations with rationale and assumptions.
    """
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    dataset = get_dataset(request.dataset_id)
    planner = ResearchPlanner()
    try:
        plan = planner.plan(request.question, dataset)
    except KeyError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e

    return PlanResponse(
        question=plan["question"],
        question_type=plan["question_type"],
        design=plan["design"],
        recommendations=plan["recommendations"],
        notes=plan["notes"],
    )


@router.post("/plan-structured", response_model=PlanResponse)
def get_analysis_plan_structured(request: PlanStructuredRequest) -> PlanResponse:
    """Generate an analysis plan from explicit goal + variable selections.

    No NLP required — the goal and variables are set directly by the frontend.
    """
    dataset = get_dataset(request.dataset_id)
    planner = ResearchPlanner()
    try:
        plan = planner.plan_structured(
            goal=request.goal,
            dv_name=request.dependent,
            iv_names=request.independents,
            dataset=dataset,
        )
    except KeyError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e

    return PlanResponse(
        question=plan["question"],
        question_type=plan["question_type"],
        design=plan["design"],
        recommendations=plan["recommendations"],
        notes=plan["notes"],
    )


class ExecuteRequest(BaseModel):
    dataset_id: str
    method_name: str
    dependent: str | None = None
    independents: list[str] = []


@router.post("/execute")
def execute_analysis_route(request: ExecuteRequest) -> dict[str, Any]:
    dataset = get_dataset(request.dataset_id)
    try:
        dv = dataset.get_variable(request.dependent) if request.dependent else None
        ivs = [dataset.get_variable(n) for n in request.independents]
    except KeyError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e

    safety = create_default_safety_net().check(request.method_name, dv, ivs, dataset)
    if safety.has_errors:
        details = "; ".join(
            f"{warning.message} {warning.suggestion}".strip()
            for warning in safety.errors
        )
        raise HTTPException(
            status_code=409,
            detail=f"Analysis blocked by safety check: {details}",
        )

    result = execute_analysis(request.method_name, dataset, dv, ivs)
    if result.get("errors"):
        if result.get("internal_error"):
            raise HTTPException(
                status_code=500,
                detail="Analysis failed due to an internal error.",
            )
        detail = "; ".join(str(error) for error in result["errors"])
        raise HTTPException(status_code=422, detail=detail)

    tracker = get_tracker()
    import_node_id = get_import_node_id(request.dataset_id)
    dv_name = dv.name if dv else None
    iv_names = [v.name for v in ivs]
    params: dict[str, object] = {
        "dv": dv_name,
        "ivs": iv_names,
        "dv_type": dv.variable_type.value if dv else None,
        "iv_types": [v.variable_type.value for v in ivs],
    }
    group_values = _group_values(dataset, ivs)
    if group_values is not None:
        params["group_values"] = group_values
    tracker.record_analysis(
        method_name=request.method_name,
        params=params,
        depends_on=import_node_id,
        label=f"{request.method_name}: {dv_name or '?'} ~ {' + '.join(iv_names) if iv_names else '?'}",
    )

    result["safety_report"] = safety.to_dict()
    return result
