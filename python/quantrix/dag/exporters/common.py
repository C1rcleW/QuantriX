"""Shared helpers for Python/R/SPSS code exporters."""

from __future__ import annotations

import json
from collections.abc import Mapping

from quantrix.dag.graph import AnalysisDAG, NodeKind


def py_str(value: str) -> str:
    """Python string literal (safely quoted)."""
    return repr(value)


def r_str(value: str) -> str:
    """R double-quoted string literal."""
    return json.dumps(value)


def r_ident(value: str) -> str:
    """R identifier quoted with backticks (safe for arbitrary column names)."""
    return "`" + value.replace("`", "\\`") + "`"


def spss_str(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def spss_value_token(value: str) -> str:
    """Numeric values stay bare; everything else is quoted as a string."""
    try:
        float(value)
    except ValueError:
        return spss_str(value)
    return value


def analysis_params(params: Mapping[str, object]) -> tuple[str, list[str]]:
    """Return (dv, ivs) from a DAG node's parameters."""
    dv_raw = params.get("dv")
    dv = str(dv_raw) if dv_raw is not None else "outcome"
    ivs_raw = params.get("ivs")
    if isinstance(ivs_raw, list) and ivs_raw:
        return dv, [str(v) for v in ivs_raw]
    iv_raw = params.get("iv")
    if iv_raw is not None:
        return dv, [str(iv_raw)]
    return dv, ["predictor"]


def iv_type(params: Mapping[str, object], index: int) -> str | None:
    types = params.get("iv_types")
    if isinstance(types, list) and index < len(types):
        value = types[index]
        if value is not None:
            return str(value)
    return None


def group_values(params: Mapping[str, object]) -> list[str]:
    values = params.get("group_values")
    if isinstance(values, list):
        return [str(v) for v in values]
    return []


def load_source(dag: AnalysisDAG, dataset_name: str) -> tuple[str, str]:
    """Return (path, format) for the DAG's import node, with a sane fallback."""
    for node in dag.topological_order():
        if node.kind == NodeKind.IMPORT:
            params = node.parameters
            path = params.get("file")
            fmt = params.get("format")
            if isinstance(path, str) and path:
                if isinstance(fmt, str) and fmt:
                    return path, fmt.lower()
                lowered = path.lower()
                if lowered.endswith((".sav", ".zsav")):
                    return path, "sav"
                return path, "csv"
    return f"{dataset_name}.csv", "csv"
