"""Analysis execution facade.

Runs a registered statistical method and renders its declarative chart
specs into the payload shape consumed by the API and report layers.
"""

from __future__ import annotations

import logging
from typing import Any

from quantrix.core.dataset import Dataset
from quantrix.core.metadata import VariableMetadata
from quantrix.stats.registry import get_registry
from quantrix.viz import render_chart

logger = logging.getLogger(__name__)


def execute_analysis(
    method_name: str,
    dataset: Dataset,
    dv: VariableMetadata | None,
    ivs: list[VariableMetadata] | None,
    **params: object,
) -> dict[str, Any]:
    """Execute one method and return its JSON-safe payload with charts."""
    registry = get_registry()
    method = registry.get(method_name)
    if method is None:
        return {"errors": [f"Unknown method: {method_name}"]}

    try:
        result = method.execute(dataset, dv, ivs, **params)
    except Exception:
        logger.exception("Analysis method %s failed unexpectedly", method_name)
        return {
            "errors": ["Analysis failed due to an internal error."],
            "internal_error": True,
        }

    payload = result.to_dict()
    payload["charts"] = [render_chart(spec) for spec in result.chart_specs]
    return payload
