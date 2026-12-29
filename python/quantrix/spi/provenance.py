"""Provenance DAG data contracts."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class NodeKind(StrEnum):
    IMPORT = "import"
    TRANSFORM = "transform"
    ANALYSIS = "analysis"
    VISUALIZATION = "visualization"
    REPORT = "report"


class NodeStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    STALE = "stale"
    FAILED = "failed"


class ProvenanceNode(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    kind: NodeKind
    label: str
    status: NodeStatus = NodeStatus.COMPLETED
    method: str = ""
    parameters: dict[str, object] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    input_hash: str = ""
    output_hash: str = ""
    description: str = ""


class ProvenanceEdge(BaseModel):
    source_id: UUID
    target_id: UUID
    label: str = ""
