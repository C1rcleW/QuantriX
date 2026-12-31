"""Dataset exploration service (summary, variables, profile, table)."""

from __future__ import annotations

from typing import Any

from quantrix.app.errors import DatasetNotFound
from quantrix.app.state import SessionState
from quantrix.data.profile import ProfileGenerator


def dataset_summary(session: SessionState, dataset_id: str) -> dict[str, Any]:
    ds = session.get_dataset(dataset_id)
    return {
        "dataset_id": dataset_id,
        "name": ds.name,
        "source_format": ds.source_format,
        "n_rows": ds.n_rows,
        "n_columns": ds.n_columns,
        "variable_count": len(ds.variables),
    }


def variables_payload(session: SessionState, dataset_id: str) -> dict[str, Any]:
    ds = session.get_dataset(dataset_id)
    return {
        "dataset_id": dataset_id,
        "variables": [
            {
                "name": v.name,
                "label": v.label,
                "display_name": v.display_name,
                "variable_type": v.variable_type.value,
                "measure_level": v.measure_level.value,
                "n_valid": v.n_valid,
                "missing_count": v.missing_count,
                "missing_percentage": round(v.missing_percentage, 1),
                "missing_pattern": v.missing_pattern.value,
                "n_unique": v.n_unique,
                "is_complete": v.is_complete,
                "is_categorical": v.is_categorical,
                "is_continuous": v.is_continuous,
                "value_labels": [
                    {"value": vl.value, "label": vl.label} for vl in v.value_labels[:20]
                ],
                "has_more_labels": len(v.value_labels) > 20,
                "stats": (
                    {
                        "min": v.min_value,
                        "max": v.max_value,
                        "mean": v.mean,
                        "std_dev": v.std_dev,
                    }
                    if v.is_continuous
                    else None
                ),
            }
            for v in ds.variables
        ],
    }


def profile_payload(session: SessionState, dataset_id: str, fmt: str) -> dict[str, Any] | str:
    ds = session.get_dataset(dataset_id)
    profile = ProfileGenerator().generate(ds)

    if fmt == "markdown":
        return profile.to_markdown()

    return {
        "dataset_id": dataset_id,
        "dataset_name": profile.dataset_name,
        "n_rows": profile.n_rows,
        "n_columns": profile.n_columns,
        "total_missing_cells": profile.total_missing_cells,
        "overall_missing_rate": profile.overall_missing_rate,
        "n_complete_cases": profile.n_complete_cases,
        "n_incomplete_cases": profile.n_incomplete_cases,
        "quality_flags": {
            "has_high_missing": profile.has_high_missing,
            "has_constant_variables": profile.has_constant_variables,
        },
        "variable_profiles": [
            {
                "name": vp.name,
                "display_name": vp.display_name,
                "variable_type": vp.variable_type,
                "completeness_pct": vp.completeness_pct,
                "n_valid": vp.n_valid,
                "n_unique": vp.n_unique,
                "quality_note": vp.quality_note,
            }
            for vp in profile.variable_profiles
        ],
    }


def table_payload(
    session: SessionState, dataset_id: str, offset: int, limit: int
) -> dict[str, Any]:
    ds = session.get_dataset(dataset_id)
    df = ds.data
    if df is None:
        raise DatasetNotFound("No data loaded")

    total = df.height
    slice_df = df.slice(offset, limit)
    rows = slice_df.rows()
    return {
        "dataset_id": dataset_id,
        "total_rows": total,
        "offset": offset,
        "limit": limit,
        "columns": df.columns,
        "rows": [[str(v) if v is not None else None for v in row] for row in rows],
    }
