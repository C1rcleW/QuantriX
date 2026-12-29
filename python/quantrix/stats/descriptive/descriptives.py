"""Descriptive statistics."""

from __future__ import annotations

import math
from typing import Any

import polars as pl

from quantrix.core.dataset import Dataset
from quantrix.core.metadata import VariableMetadata
from quantrix.core.numerics import quantile_linear, sample_skewness
from quantrix.spi import AnalysisResult, ChartSpec
from quantrix.stats.base import BaseStatMethod


class Descriptives(BaseStatMethod):
    method_name = "descriptives"
    method_family = "descriptive"

    def execute(
        self,
        dataset: Dataset,
        dv: VariableMetadata | None,
        ivs: list[VariableMetadata] | None = None,
        **params: object,
    ) -> AnalysisResult:
        if dv is None:
            return AnalysisResult(
                method_name=self.method_name,
                method_family=self.method_family,
                n_samples=0,
                errors=["No variable"],
            )
        col = self._get_column(dataset, dv)
        valid = self._get_valid(dataset, dv)
        numeric: Any = valid.cast(pl.Float64)
        values = [float(v) for v in numeric.to_list() if math.isfinite(float(v))]
        n = len(values)
        if n == 0:
            return AnalysisResult(
                method_name=self.method_name,
                method_family=self.method_family,
                n_samples=len(col),
                errors=["No valid data"],
            )
        m = sum(values) / n
        variance = sum((v - m) ** 2 for v in values) / (n - 1) if n > 1 else 0.0
        s = math.sqrt(variance)
        mn = min(values)
        mx = max(values)
        md = quantile_linear(values, 0.5)
        q1 = quantile_linear(values, 0.25)
        q3 = quantile_linear(values, 0.75)
        sk = sample_skewness(values)
        sk_txt = f"Skewed (skewness={sk:.2f})" if abs(sk) > 1 else ""
        rows = [
            ["N", n],
            ["Mean", round(m, 2)],
            ["SD", round(s, 2)],
            ["Min", round(mn, 2)],
            ["Q1", round(q1, 2)],
            ["Median", round(md, 2)],
            ["Q3", round(q3, 2)],
            ["Max", round(mx, 2)],
        ]
        raw_values = values
        return AnalysisResult(
            method_name=self.method_name,
            method_family=self.method_family,
            n_samples=n,
            dv_label=dv.display_name,
            statistics={
                "n": n,
                "n_total": len(col),
                "n_valid": n,
                "mean": m,
                "std_dev": s,
                "min": mn,
                "max": mx,
                "median": md,
                "q1": q1,
                "q3": q3,
                "skewness": sk,
                "missing_count": len(col) - n,
            },
            tables=[
                {
                    "title": f"Descriptives: {dv.display_name}",
                    "columns": ["Stat", "Value"],
                    "rows": rows,
                }
            ],
            sig_text=f"N={n}",
            misc={
                "n": n,
                "n_total": len(col),
                "n_valid": n,
                "missing_count": len(col) - n,
                "mean": m,
                "std_dev": s,
                "min_val": mn,
                "max_val": mx,
                "skewness_text": sk_txt,
                "missing_pct": round((len(col) - n) / len(col) * 100, 1) if len(col) > 0 else 0,
            },
            chart_specs=[
                ChartSpec(
                    kind="histogram",
                    title=f"Distribution of {dv.display_name}",
                    x_label=dv.display_name,
                    payload={"values": raw_values},
                )
            ],
        )
