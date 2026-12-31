"""Data import and exploration routes."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from pydantic import BaseModel

from quantrix.app.services import dataset_service, import_service
from quantrix.server.deps import SessionDep

router = APIRouter(prefix="/api/data", tags=["data"])

MAX_UPLOAD_BYTES = 50 * 1024 * 1024


class VariableSummaryOut(BaseModel):
    name: str
    label: str
    display_name: str
    variable_type: str
    n_valid: int
    missing_count: int
    missing_percentage: float
    n_unique: int | None = None


class ImportResponse(BaseModel):
    dataset_id: str
    name: str
    source_format: str
    n_rows: int
    n_columns: int
    variables: list[VariableSummaryOut]


class DatasetResponse(BaseModel):
    dataset_id: str
    name: str
    source_format: str
    n_rows: int
    n_columns: int
    variable_count: int


class ValueLabelOut(BaseModel):
    value: int | float | str
    label: str


class VariableStatsOut(BaseModel):
    min: float | None = None
    max: float | None = None
    mean: float | None = None
    std_dev: float | None = None


class VariableDetailOut(VariableSummaryOut):
    measure_level: str
    missing_pattern: str
    is_complete: bool
    is_categorical: bool
    is_continuous: bool
    value_labels: list[ValueLabelOut]
    has_more_labels: bool
    stats: VariableStatsOut | None = None


class VariablesResponse(BaseModel):
    dataset_id: str
    variables: list[VariableDetailOut]


class TableResponse(BaseModel):
    dataset_id: str
    total_rows: int
    offset: int
    limit: int
    columns: list[str]
    rows: list[list[str | None]]


@router.post("/import", response_model=ImportResponse)
async def import_file(
    session: SessionDep,
    file: UploadFile = File(description="Data file to import"),  # noqa: B008
) -> ImportResponse:
    """Upload a data file and return parsed Dataset metadata."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail="File too large. Maximum upload size is 50 MB.",
        )

    payload = import_service.import_upload(session, file.filename, content)
    return ImportResponse.model_validate(payload)


@router.get("/{dataset_id}", response_model=DatasetResponse)
def get_dataset_summary(session: SessionDep, dataset_id: str) -> DatasetResponse:
    payload = dataset_service.dataset_summary(session, dataset_id)
    return DatasetResponse.model_validate(payload)


@router.get("/{dataset_id}/variables", response_model=VariablesResponse)
def get_variables(session: SessionDep, dataset_id: str) -> VariablesResponse:
    payload = dataset_service.variables_payload(session, dataset_id)
    return VariablesResponse.model_validate(payload)


@router.get("/{dataset_id}/profile", response_model=None)
def get_profile(
    session: SessionDep,
    dataset_id: str,
    format: str = Query(default="json"),
) -> dict[str, Any] | str:
    return dataset_service.profile_payload(session, dataset_id, format)


@router.get("/{dataset_id}/table", response_model=TableResponse)
def get_table(
    session: SessionDep,
    dataset_id: str,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=1000),
) -> TableResponse:
    payload = dataset_service.table_payload(session, dataset_id, offset, limit)
    return TableResponse.model_validate(payload)
