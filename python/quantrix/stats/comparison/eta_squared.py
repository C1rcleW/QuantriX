"""Eta-squared effect size for a continuous outcome by categorical groups."""

from __future__ import annotations

from scipy import stats as sps  # type: ignore[import-untyped]

from quantrix.core.dataset import Dataset
from quantrix.core.metadata import VariableMetadata
from quantrix.spi import AnalysisResult, ChartSpec
from quantrix.stats.base import BaseStatMethod


class EtaSquared(BaseStatMethod):
    method_name = "eta_squared"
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
        n_total = sum(len(g) for g in group_data)
        all_values = [float(v) for g in group_data for v in g]
        grand_mean = sum(all_values) / n_total
        ss_total = sum((v - grand_mean) ** 2 for v in all_values)
        ss_between = sum(
            len(group_data[i]) * (float(group_data[i].mean()) - grand_mean) ** 2
            for i in range(len(groups))
        )
        eta_sq = ss_between / ss_total if ss_total > 0 else 0.0
        f_stat, p = sps.f_oneway(*group_data)
        sig = self._format_p(p)
        bp_data = {str(groups[i]): group_data[i].tolist() for i in range(len(groups))}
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
                "eta_squared": eta_sq,
                "n_groups": len(groups),
                "n": n_total,
            },
            effect_sizes={"eta_squared": eta_sq},
            sig_text=f"F({len(groups) - 1},{n_total - len(groups)})={f_stat:.3f}, {sig}",
            effect_size_text=f"η²={eta_sq:.3f}",
            misc={"n_groups": len(groups), "eta_squared": eta_sq, "n": n_total},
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
