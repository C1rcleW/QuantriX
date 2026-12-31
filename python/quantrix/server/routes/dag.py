"""DAG / provenance routes."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, Field

from quantrix.app.services import provenance_service
from quantrix.server.deps import SessionDep

router = APIRouter(prefix="/api/dag", tags=["dag"])


class ExportRequest(BaseModel):
    language: str = "python"  # "python", "r", "syntax", "spss"
    dataset_name: str = "data"
    dataset_id: str | None = None


class ExportResponse(BaseModel):
    language: str
    code: str


class DagNodeOut(BaseModel):
    id: str
    kind: str
    label: str
    status: str
    method: str
    description: str


class DagEdgeOut(BaseModel):
    source: str
    target: str
    label: str


class DagResponse(BaseModel):
    nodes: list[DagNodeOut] = Field(default_factory=list)
    edges: list[DagEdgeOut] = Field(default_factory=list)


@router.get("", response_model=DagResponse)
def get_dag(session: SessionDep) -> DagResponse:
    return DagResponse.model_validate(provenance_service.get_dag(session))


@router.post("/export", response_model=ExportResponse)
def export_dag(session: SessionDep, request: ExportRequest) -> ExportResponse:
    payload = provenance_service.export_code(
        session,
        language=request.language,
        dataset_id=request.dataset_id,
        dataset_name=request.dataset_name,
    )
    return ExportResponse.model_validate(payload)
