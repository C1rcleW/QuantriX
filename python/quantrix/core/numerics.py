"""Shared statistical convention helpers.

Single source of truth for the descriptive conventions reported by
Descriptives, safety rules and box-plot charts:

- Quantiles use linear interpolation (R type 7 / numpy default).
- Skewness and excess kurtosis use the bias-corrected sample estimators
  (SPSS/R ``G1`` and ``G2``; equivalent to scipy ``bias=False``).

Pure stdlib so every layer (core, stats, safety, viz) can use it.
"""

from __future__ import annotations

import math
from collections.abc import Sequence


def quantile_linear(values: Sequence[float], q: float) -> float:
    """Quantile of ``values`` with linear interpolation (R type 7)."""
    if not values:
        raise ValueError("quantile of empty sequence")
    ordered = sorted(float(v) for v in values)
    if len(ordered) == 1:
        return ordered[0]
    h = (len(ordered) - 1) * q
    lo = math.floor(h)
    hi = math.ceil(h)
    if lo == hi:
        return ordered[lo]
    return ordered[lo] + (h - lo) * (ordered[hi] - ordered[lo])


def sample_skewness(values: Sequence[float]) -> float:
    """Bias-corrected sample skewness G1 (SPSS/R, scipy ``bias=False``).

    Returns 0.0 when the estimate is undefined (n < 3 or zero variance).
    """
    n = len(values)
    if n < 3:
        return 0.0
    mean = sum(values) / n
    deviations = [v - mean for v in values]
    m2 = sum(d * d for d in deviations) / n
    if m2 <= 0:
        return 0.0
    m3 = sum(d**3 for d in deviations) / n
    g1 = m3 / (m2 * math.sqrt(m2))
    return math.sqrt(n * (n - 1)) / (n - 2) * g1


def sample_excess_kurtosis(values: Sequence[float]) -> float:
    """Bias-corrected sample excess kurtosis G2 (SPSS/R, scipy ``bias=False``).

    Returns 0.0 when the estimate is undefined (n < 4 or zero variance).
    """
    n = len(values)
    if n < 4:
        return 0.0
    mean = sum(values) / n
    deviations = [v - mean for v in values]
    m2 = sum(d * d for d in deviations) / n
    if m2 <= 0:
        return 0.0
    m4 = sum(d**4 for d in deviations) / n
    g2 = m4 / (m2 * m2) - 3.0
    corrected = (n - 1) / ((n - 2) * (n - 3)) * ((n + 1) * g2 + 6.0)
    return corrected
