"""Analysis execution service: safety gate, run, provenance recording."""

from __future__ import annotations

from typing import Any

from quantrix.app.analysis import execute_analysis
from quantrix.app.errors import AnalysisBlocked, AnalysisFailed, AnalysisInternalError
from quantrix.app.services.common import resolve_variables
from quantrix.app.services.safety_service import blocked_detail, run_check
from quantrix.app.state import SessionState
from quantrix.core.dataset import Dataset
from quantrix.core.metadata import VariableMetadata
from quantrix.core.types import VariableType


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


def run_method(
    method_name: str,
    dataset: Dataset,
    dv: VariableMetadata | None,
    ivs: list[VariableMetadata],
) -> dict[str, Any]:
    """Run the method and convert its error payloads into domain exceptions."""
    result = execute_analysis(method_name, dataset, dv, ivs)
    if result.get("errors"):
        if result.get("internal_error"):
            raise AnalysisInternalError("Analysis failed due to an internal error.")
        raise AnalysisFailed("; ".join(str(error) for error in result["errors"]))
    return result


def execute(
    session: SessionState,
    dataset_id: str,
    method_name: str,
    dependent: str | None,
    independents: list[str],
) -> dict[str, Any]:
    """Safety-check, execute on the session dataset, record provenance."""
    dataset = session.get_dataset(dataset_id)
    dv, ivs = resolve_variables(dataset, dependent, independents)

    safety = run_check(dataset, method_name, dv, ivs)
    if safety.has_errors:
        raise AnalysisBlocked(blocked_detail(safety))

    result = run_method(method_name, dataset, dv, ivs)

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
    session.tracker.record_analysis(
        method_name=method_name,
        params=params,
        depends_on=session.get_import_node(dataset_id),
        label=f"{method_name}: {dv_name or '?'} ~ {' + '.join(iv_names) if iv_names else '?'}",
    )

    result["safety_report"] = safety.to_dict()
    return result


def build_interpretation_stats(result: dict[str, Any]) -> dict[str, Any]:
    """Flatten an execution result into the dict consumed by the interpreter."""
    stats: dict[str, Any] = {
        "dv_label": result.get("dv_label", ""),
        "iv_label": result.get("iv_label", ""),
    }
    stats.update(result.get("statistics") or {})
    effect_sizes = result.get("effect_sizes") or {}
    for key in ("cohens_d", "r", "rho", "r_squared", "eta_squared"):
        if key in effect_sizes:
            stats[key] = effect_sizes[key]
    if result.get("group_labels"):
        stats["group_labels"] = result["group_labels"]
    stats.update(result.get("misc") or {})
    if result.get("sig_text"):
        stats["sig_text"] = result["sig_text"]
    if result.get("effect_size_text"):
        stats["effect_size_text"] = result["effect_size_text"]
    return stats
