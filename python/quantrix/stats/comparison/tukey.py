"""Tukey HSD post-hoc pairwise comparisons."""

from __future__ import annotations

from typing import Any

from statsmodels.stats.multicomp import pairwise_tukeyhsd  # type: ignore[import-untyped]

from quantrix.core.dataset import Dataset
from quantrix.core.metadata import VariableMetadata
from quantrix.spi import AnalysisResult, ChartSpec
from quantrix.stats.base import BaseStatMethod


class TukeyHSD(BaseStatMethod):
    method_name = "tukey_hsd"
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
                errors=["Need DV and IV"],
            )
        col = self._get_column(dataset, dv)
        gc = self._get_column(dataset, ivs[0])
        mask = col.is_not_null() & gc.is_not_null()
        groups = gc.filter(mask).unique().sort().to_list()
        group_data = [col.filter(mask & (gc == g)).to_numpy() for g in groups]
        if len(group_data) < 2:
            return AnalysisResult(
                method_name=self.method_name,
                method_family=self.method_family,
                n_samples=0,
                errors=["Need >=2 groups"],
            )
        values = [float(v) for v in col.filter(mask).to_list()]
        labels = [str(v) for v in gc.filter(mask).to_list()]
        n_total = len(values)
        try:
            result: Any = pairwise_tukeyhsd(endog=values, groups=labels)
            table_data = result.summary().data[1:]
        except Exception:
            return AnalysisResult(
                method_name=self.method_name,
                method_family=self.method_family,
                n_samples=n_total,
                errors=["Tukey HSD failed."],
            )
        rows: list[list[object]] = []
        n_sig = 0
        for row in table_data:
            rejected = bool(row[6])
            if rejected:
                n_sig += 1
            rows.append(
                [
                    str(row[0]),
                    str(row[1]),
                    round(float(row[2]), 4),
                    round(float(row[3]), 4),
                    round(float(row[4]), 4),
                    round(float(row[5]), 4),
                    "yes" if rejected else "no",
                ]
            )
        n_pairs = len(rows)
        sig_text = f"{n_sig}/{n_pairs} pairwise comparisons significant at α = .05"
        bp_data = {str(groups[i]): group_data[i].tolist() for i in range(len(groups))}
        return AnalysisResult(
            method_name=self.method_name,
            method_family=self.method_family,
            n_samples=n_total,
            dv_label=dv.display_name,
            iv_label=ivs[0].display_name,
            statistics={
                "n": n_total,
                "n_groups": len(groups),
                "n_pairs": n_pairs,
                "n_significant": n_sig,
            },
            tables=[
                {
                    "title": f"Tukey HSD: {dv.display_name} by {ivs[0].display_name}",
                    "columns": [
                        "Group 1",
                        "Group 2",
                        "Mean diff",
                        "p-adj",
                        "CI low",
                        "CI high",
                        "Reject",
                    ],
                    "rows": rows,
                }
            ],
            sig_text=sig_text,
            effect_size_text="",
            misc={
                "n": n_total,
                "n_groups": len(groups),
                "n_pairs": n_pairs,
                "n_significant": n_sig,
            },
            chart_specs=[
                ChartSpec(
                    kind="box",
                    title=f"{dv.display_name} by {ivs[0].display_name}",
                    x_label=ivs[0].display_name,
                    y_label=dv.display_name,
                    payload={"groups": bp_data},
                )
            ],
        )
