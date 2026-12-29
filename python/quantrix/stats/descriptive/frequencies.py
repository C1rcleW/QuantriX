"""Frequency analysis."""

from __future__ import annotations

from quantrix.core.dataset import Dataset
from quantrix.core.metadata import VariableMetadata
from quantrix.spi import AnalysisResult, ChartSpec
from quantrix.stats.base import BaseStatMethod


class Frequencies(BaseStatMethod):
    method_name = "frequencies"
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
        valid = self._get_valid(dataset, dv)
        n_total = len(self._get_column(dataset, dv))
        n_valid = len(valid)
        freq = valid.value_counts().sort("count", descending=True)
        n_cat = freq.height
        mode_cat = str(freq[0, 0]) if n_cat > 0 else "-"
        mode_count = freq[0, 1] if n_cat > 0 else 0
        rows = [
            [str(r[0]), r[1], round(r[1] / n_valid * 100, 1) if n_valid else 0]
            for r in freq.iter_rows()
        ]
        cat_sum = ", ".join(f"{r[0]} (n={r[1]}, {r[2]}%)" for r in rows[:8])
        cats = [str(r[0]) for r in rows[:12]]
        vals = [float(r[1]) for r in rows[:12]]
        return AnalysisResult(
            method_name=self.method_name,
            method_family=self.method_family,
            n_samples=n_total,
            dv_label=dv.display_name,
            statistics={
                "n_total": n_total,
                "n_valid": n_valid,
                "n_missing": n_total - n_valid,
                "n_categories": n_cat,
            },
            tables=[
                {
                    "title": f"Frequency: {dv.display_name}",
                    "columns": ["Category", "n", "%"],
                    "rows": rows,
                }
            ],
            sig_text=f"N={n_valid}, {n_cat} categories",
            effect_size_text=f"Mode: {mode_cat} ({mode_count})",
            misc={
                "category_summary": cat_sum,
                "mode_category": mode_cat,
                "mode_count": mode_count,
                "mode_pct": round(mode_count / n_valid * 100, 1) if n_valid else 0.0,
                "n_categories": n_cat,
                "n": n_valid,
                "n_total": n_total,
            },
            chart_specs=[
                ChartSpec(
                    kind="bar",
                    title=f"Frequency of {dv.display_name}",
                    x_label=dv.display_name,
                    y_label="Count",
                    payload={"categories": cats, "values": vals},
                )
            ],
        )
