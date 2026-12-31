"""Crosstabulation (contingency table counts)."""

from __future__ import annotations

from quantrix.core.dataset import Dataset
from quantrix.core.metadata import VariableMetadata
from quantrix.spi import AnalysisResult, ChartSpec
from quantrix.stats.base import BaseStatMethod


class Crosstab(BaseStatMethod):
    method_name = "crosstab"
    method_family = "descriptive"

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
        if dv.is_continuous or ivs[0].is_continuous:
            return AnalysisResult(
                method_name=self.method_name,
                method_family=self.method_family,
                n_samples=0,
                errors=["Crosstab requires categorical variables"],
            )
        c1 = self._get_column(dataset, dv)
        c2 = self._get_column(dataset, ivs[0])
        mask = c1.is_not_null() & c2.is_not_null()
        fdf = dataset.data.filter(mask) if dataset.data is not None else None
        if fdf is None or fdf.height == 0:
            return AnalysisResult(
                method_name=self.method_name,
                method_family=self.method_family,
                n_samples=0,
                errors=["Not enough valid data"],
            )
        n = fdf.height
        pivot = (
            fdf.group_by([ivs[0].name, dv.name])
            .len()
            .pivot(values="len", index=ivs[0].name, on=dv.name)
            .fill_null(0)
        )
        index_col = pivot.columns[0]
        ordered_cols = [index_col, *sorted(pivot.columns[1:])]
        pivot = pivot.sort(index_col).select(ordered_cols)
        raw_rows = [list(row) for row in pivot.iter_rows()]
        rows = [[str(v) for v in row] for row in raw_rows]
        iv_cats = [str(row[0]) for row in raw_rows]
        dv_cats = [str(c) for c in pivot.columns[1:]]
        series = [
            {"name": dv_cats[j], "data": [int(row[1 + j]) for row in raw_rows]}
            for j in range(len(dv_cats))
        ]
        n_rows = len(iv_cats)
        n_columns = len(dv_cats)
        return AnalysisResult(
            method_name=self.method_name,
            method_family=self.method_family,
            n_samples=n,
            dv_label=dv.display_name,
            iv_label=ivs[0].display_name,
            statistics={"n": n, "n_rows": n_rows, "n_columns": n_columns},
            tables=[
                {
                    "title": f"Crosstab: {dv.display_name} x {ivs[0].display_name}",
                    "columns": [ivs[0].name, *dv_cats],
                    "rows": rows,
                }
            ],
            sig_text=f"N={n}, {n_rows} x {n_columns} table",
            effect_size_text="",
            misc={"n": n, "n_rows": n_rows, "n_columns": n_columns},
            chart_specs=[
                ChartSpec(
                    kind="grouped_bar",
                    title=f"{dv.display_name} by {ivs[0].display_name}",
                    x_label=ivs[0].display_name,
                    y_label="Count",
                    payload={"categories": iv_cats, "series": series},
                )
            ],
        )
