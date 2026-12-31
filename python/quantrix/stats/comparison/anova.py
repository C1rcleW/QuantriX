"""One-way ANOVA."""

from __future__ import annotations

from scipy import stats as sps  # type: ignore[import-untyped]

from quantrix.core.dataset import Dataset
from quantrix.core.metadata import VariableMetadata
from quantrix.spi import AnalysisResult, ChartSpec
from quantrix.stats.base import BaseStatMethod


class OneWayANOVA(BaseStatMethod):
    method_name = "oneway_anova"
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
        f_stat, p = sps.f_oneway(*group_data)
        n_total = sum(len(g) for g in group_data)
        all_values = [float(v) for g in group_data for v in g]
        grand_mean = sum(all_values) / n_total
        ss_total = sum((v - grand_mean) ** 2 for v in all_values)
        ss_between = sum(
            len(group_data[i]) * (float(group_data[i].mean()) - grand_mean) ** 2
            for i in range(len(groups))
        )
        eta_sq = ss_between / ss_total if ss_total > 0 else 0.0
        sig = self._format_p(p)
        rows = [
            [
                str(groups[i]),
                len(group_data[i]),
                round(group_data[i].mean(), 2),
                round(group_data[i].std(ddof=1), 2),
            ]
            for i in range(len(groups))
        ]
        bp_data = {str(groups[i]): group_data[i].tolist() for i in range(len(groups))}
        gb_cats = [str(g) for g in groups]
        gb_data = [
            {"name": "Mean", "data": [round(float(gd.mean()), 2) for gd in group_data]},
            {"name": "SD", "data": [round(float(gd.std(ddof=1)), 2) for gd in group_data]},
        ]
        return AnalysisResult(
            method_name=self.method_name,
            method_family=self.method_family,
            n_samples=n_total,
            dv_label=dv.display_name,
            iv_label=ivs[0].display_name,
            statistics={
                "f_stat": f_stat,
                "p_value": p,
                "df_between": len(groups) - 1,
                "df_within": n_total - len(groups),
                "n_groups": len(groups),
                "eta_squared": eta_sq,
            },
            effect_sizes={"eta_squared": eta_sq},
            tables=[
                {
                    "title": f"ANOVA: {dv.display_name}",
                    "columns": ["Group", "N", "Mean", "SD"],
                    "rows": rows,
                }
            ],
            sig_text=f"F({len(groups) - 1},{n_total - len(groups)})={f_stat:.3f}, {sig}",
            effect_size_text=f"η²={eta_sq:.3f}",
            misc={
                "n_groups": len(groups),
                "eta_squared": eta_sq,
                "group_table": self._markdown_table(
                    ["Group", "N", "Mean", "SD"], rows
                ),
            },
            chart_specs=[
                ChartSpec(
                    kind="box",
                    title=f"{dv.display_name} by {ivs[0].display_name}",
                    x_label=ivs[0].display_name,
                    y_label=dv.display_name,
                    payload={"groups": bp_data},
                ),
                ChartSpec(
                    kind="grouped_bar",
                    title=f"Mean {dv.display_name} by {ivs[0].display_name}",
                    x_label=ivs[0].display_name,
                    y_label=dv.display_name,
                    payload={"categories": gb_cats, "series": gb_data},
                ),
            ],
        )
