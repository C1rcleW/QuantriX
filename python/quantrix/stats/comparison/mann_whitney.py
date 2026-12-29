"""Mann-Whitney U test."""

from __future__ import annotations

from scipy import stats as sps  # type: ignore[import-untyped]

from quantrix.core.dataset import Dataset
from quantrix.core.metadata import VariableMetadata
from quantrix.spi import AnalysisResult, ChartSpec
from quantrix.stats.base import BaseStatMethod


class MannWhitney(BaseStatMethod):
    method_name = "mann_whitney"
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
        if len(groups) != 2:
            return AnalysisResult(
                method_name=self.method_name,
                method_family=self.method_family,
                n_samples=0,
                errors=["Need exactly 2 groups"],
            )
        g1 = col.filter(mask & (gc == groups[0])).to_numpy()
        g2 = col.filter(mask & (gc == groups[1])).to_numpy()
        u, p = sps.mannwhitneyu(g1, g2, alternative="two-sided")
        g1_name, g2_name = str(groups[0]), str(groups[1])
        bp_data = {g1_name: g1.tolist(), g2_name: g2.tolist()}
        return AnalysisResult(
            method_name=self.method_name,
            method_family=self.method_family,
            n_samples=len(g1) + len(g2),
            dv_label=dv.display_name,
            iv_label=ivs[0].display_name,
            group_labels=[g1_name, g2_name],
            statistics={"u_stat": u, "p_value": p, "n1": len(g1), "n2": len(g2)},
            sig_text=f"U={u:.1f}, {self._format_p(p)}",
            effect_size_text="",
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
