"""Safety net service."""

from __future__ import annotations

from typing import Any

from quantrix.app.services.common import resolve_variables
from quantrix.app.state import SessionState
from quantrix.core.dataset import Dataset
from quantrix.core.metadata import VariableMetadata
from quantrix.safety.engine import create_default_safety_net
from quantrix.spi import SafetyReport


def run_check(
    dataset: Dataset,
    method_name: str,
    dv: VariableMetadata | None,
    ivs: list[VariableMetadata],
) -> SafetyReport:
    return create_default_safety_net().check(method_name, dv, ivs, dataset)


def blocked_detail(report: SafetyReport) -> str:
    details = "; ".join(
        f"{warning.message} {warning.suggestion}".strip()
        for warning in report.errors
    )
    return f"Analysis blocked by safety check: {details}"


def check_safety(
    session: SessionState,
    dataset_id: str,
    method_name: str,
    dependent: str | None,
    independents: list[str],
) -> dict[str, Any]:
    dataset = session.get_dataset(dataset_id)
    dv, ivs = resolve_variables(dataset, dependent, independents)
    return run_check(dataset, method_name, dv, ivs).to_dict()
