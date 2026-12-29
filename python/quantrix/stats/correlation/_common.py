"""Shared helpers for correlation and association methods."""

from __future__ import annotations

from typing import Any

import polars as pl


def _paired_numeric(
    xcol: pl.Series, ycol: pl.Series
) -> tuple[Any, Any]:
    """Return pairwise-complete numeric values, preserving row alignment."""
    x = xcol.cast(pl.Float64)
    y = ycol.cast(pl.Float64)
    mask = x.is_not_null() & y.is_not_null()
    return x.filter(mask).to_numpy(), y.filter(mask).to_numpy()
