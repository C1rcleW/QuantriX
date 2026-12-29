"""Kruskal-Wallis H test."""

from __future__ import annotations

from scipy import stats as sps  # type: ignore[import-untyped]

from quantrix.core.dataset import Dataset
from quantrix.core.metadata import VariableMetadata
from quantrix.spi import AnalysisResult, ChartSpec
from quantrix.stats.base import BaseStatMethod


class KruskalWallis(BaseStatMethod):
    method_name = "kruskal_wallis"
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
        h, p = sps.kruskal(*group_data)
        bp_data = {str(groups[i]): group_data[i].tolist() for i in range(len(groups))}
        return AnalysisResult(
            method_name=self.method_name,
            method_family=self.method_family,
            n_samples=sum(len(g) for g in group_data),
            dv_label=dv.display_name,
            iv_label=ivs[0].display_name,
            statistics={"h_stat": h, "p_value": p, "n_groups": len(groups)},
            sig_text=f"H({len(groups) - 1})={h:.3f}, {self._format_p(p)}",
            effect_size_text="",
            misc={"n_groups": len(groups)},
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
