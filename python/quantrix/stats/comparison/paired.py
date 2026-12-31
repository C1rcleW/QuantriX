"""Paired-samples t-test."""

from __future__ import annotations

import polars as pl
from scipy import stats as sps  # type: ignore[import-untyped]

from quantrix.core.dataset import Dataset
from quantrix.core.metadata import VariableMetadata
from quantrix.spi import AnalysisResult, ChartSpec
from quantrix.stats.base import BaseStatMethod


class PairedTTest(BaseStatMethod):
    method_name = "paired_ttest"
    method_family = "comparison"

    def execute(
        self,
        dataset: Dataset,
        dv: VariableMetadata | None,
        ivs: list[VariableMetadata] | None = None,
        **params: object,
    ) -> AnalysisResult:
        if dv is None or not ivs:
            return AnalysisResult(
                method_name=self.method_name,
                method_family=self.method_family,
                n_samples=0,
                errors=["Two variables required"],
            )
        try:
            a_col = self._get_column(dataset, dv).cast(pl.Float64)
            b_col = self._get_column(dataset, ivs[0]).cast(pl.Float64)
        except Exception:
            return AnalysisResult(
                method_name=self.method_name,
                method_family=self.method_family,
                n_samples=0,
                errors=["Both variables must be numeric."],
            )
        mask = a_col.is_not_null() & b_col.is_not_null()
        a = a_col.filter(mask).to_numpy()
        b = b_col.filter(mask).to_numpy()
        n = len(a)
        if n < 2:
            return AnalysisResult(
                method_name=self.method_name,
                method_family=self.method_family,
                n_samples=n,
                errors=["Need at least 2 complete pairs"],
            )
        result = sps.ttest_rel(a, b)
        t = float(result.statistic)
        p = float(result.pvalue)
        diff = a - b
        mean_diff = float(diff.mean())
        sd_diff = float(diff.std(ddof=1))
        d = abs(mean_diff) / sd_diff if sd_diff > 0 else 0.0
        sig = self._format_p(p)
        return AnalysisResult(
            method_name=self.method_name,
            method_family=self.method_family,
            n_samples=n,
            dv_label=dv.display_name,
            iv_label=ivs[0].display_name,
            statistics={
                "t_stat": t,
                "p_value": p,
                "df": n - 1,
                "n": n,
                "mean_diff": mean_diff,
                "sd_diff": sd_diff,
            },
            effect_sizes={"cohens_d": d},
            tables=[
                {
                    "title": f"Paired t-test: {dv.display_name} vs {ivs[0].display_name}",
                    "columns": ["Comparison", "N", "Mean diff", "SD diff"],
                    "rows": [
                        [
                            f"{dv.display_name} - {ivs[0].display_name}",
                            n,
                            round(mean_diff, 2),
                            round(sd_diff, 2),
                        ]
                    ],
                }
            ],
            sig_text=f"t({n - 1})={t:.3f}, {sig}",
            effect_size_text=f"Cohen's d={d:.3f}",
            misc={"n": n, "mean_diff": mean_diff, "sd_diff": sd_diff},
            chart_specs=[
                ChartSpec(
                    kind="histogram",
                    title=f"Differences: {dv.display_name} - {ivs[0].display_name}",
                    x_label="Difference",
                    payload={"values": [float(v) for v in diff.tolist()]},
                )
            ],
        )
