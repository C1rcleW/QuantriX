"""Welch's t-test (unequal variances)."""

from __future__ import annotations

from scipy import stats as sps  # type: ignore[import-untyped]

from quantrix.core.dataset import Dataset
from quantrix.core.metadata import VariableMetadata
from quantrix.spi import AnalysisResult, ChartSpec
from quantrix.stats.base import BaseStatMethod


class WelchTTest(BaseStatMethod):
    method_name = "welch_ttest"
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
        group_col = self._get_column(dataset, ivs[0])
        mask = col.is_not_null() & group_col.is_not_null()
        groups = group_col.filter(mask).unique().sort().to_list()
        if len(groups) != 2:
            return AnalysisResult(
                method_name=self.method_name,
                method_family=self.method_family,
                n_samples=0,
                errors=["Need exactly 2 groups"],
            )
        g1 = col.filter(mask & (group_col == groups[0])).to_numpy()
        g2 = col.filter(mask & (group_col == groups[1])).to_numpy()
        n1, n2 = len(g1), len(g2)
        if n1 < 2 or n2 < 2:
            return AnalysisResult(
                method_name=self.method_name,
                method_family=self.method_family,
                n_samples=n1 + n2,
                errors=["Need at least 2 observations per group"],
            )
        result = sps.ttest_ind(g1, g2, equal_var=False)
        t = float(result.statistic)
        p = float(result.pvalue)
        m1, m2 = float(g1.mean()), float(g2.mean())
        s1, s2 = float(g1.std(ddof=1)), float(g2.std(ddof=1))
        v1, v2 = s1 * s1 / n1, s2 * s2 / n2
        denom = (v1 * v1) / (n1 - 1) + (v2 * v2) / (n2 - 1)
        df_val = float((v1 + v2) ** 2 / denom) if denom > 0 else float(n1 + n2 - 2)
        d = self._cohens_d(m1, m2, s1, s2, n1, n2)
        sig = self._format_p(p)
        g1_name, g2_name = str(groups[0]), str(groups[1])
        bp_data = {g1_name: g1.tolist(), g2_name: g2.tolist()}
        gb_data = [
            {"name": "Mean", "data": [round(m1, 2), round(m2, 2)]},
            {"name": "SD", "data": [round(s1, 2), round(s2, 2)]},
        ]
        return AnalysisResult(
            method_name=self.method_name,
            method_family=self.method_family,
            n_samples=n1 + n2,
            dv_label=dv.display_name,
            iv_label=ivs[0].display_name,
            group_labels=[g1_name, g2_name],
            statistics={
                "t_stat": t,
                "p_value": p,
                "df": df_val,
                "n1": n1,
                "n2": n2,
                "mean1": m1,
                "mean2": m2,
                "sd1": s1,
                "sd2": s2,
            },
            effect_sizes={"cohens_d": d},
            tables=[
                {
                    "title": f"Welch t-test: {dv.display_name}",
                    "columns": ["Group", "N", "Mean", "SD"],
                    "rows": [
                        [g1_name, n1, round(m1, 2), round(s1, 2)],
                        [g2_name, n2, round(m2, 2), round(s2, 2)],
                    ],
                }
            ],
            sig_text=f"t({df_val:.2f})={t:.3f}, {sig}",
            effect_size_text=f"Cohen's d={d:.3f}",
            misc={"means": [m1, m2], "sds": [s1, s2], "ns": [n1, n2]},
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
                    payload={"categories": [g1_name, g2_name], "series": gb_data},
                ),
            ],
        )
