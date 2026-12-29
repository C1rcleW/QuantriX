"""Pearson correlation."""

from __future__ import annotations

from scipy import stats as sps  # type: ignore[import-untyped]

from quantrix.core.dataset import Dataset
from quantrix.core.metadata import VariableMetadata
from quantrix.spi import AnalysisResult, ChartSpec
from quantrix.stats.base import BaseStatMethod
from quantrix.stats.correlation._common import _paired_numeric


class PearsonCorrelation(BaseStatMethod):
    method_name = "pearson_correlation"
    method_family = "correlation"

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
            x, y = _paired_numeric(
                self._get_column(dataset, dv), self._get_column(dataset, ivs[0])
            )
        except Exception:
            return AnalysisResult(
                method_name=self.method_name,
                method_family=self.method_family,
                n_samples=0,
                errors=["Both variables must be numeric."],
            )
        n = len(x)
        if n < 3:
            return AnalysisResult(
                method_name=self.method_name,
                method_family=self.method_family,
                n_samples=n,
                errors=["Not enough valid pairs"],
            )
        r, p = sps.pearsonr(x, y)
        r2 = r**2
        ra = abs(r)
        strength = (
            "negligible"
            if ra < 0.1
            else ("weak" if ra < 0.3 else ("moderate" if ra < 0.5 else "strong"))
        )
        direction = "positive" if r >= 0 else "negative"
        sig = self._format_p(p)
        x_list = x.tolist()
        y_list = y.tolist()
        x_mean = float(x.mean())
        y_mean = float(y.mean())
        sx = float(x.std(ddof=1))
        sy = float(y.std(ddof=1))
        slope = r * sy / sx if sx > 0 else 0
        intercept = y_mean - slope * x_mean
        x_range = [float(x.min()), float(x.max())]
        line_y = [intercept + slope * xr for xr in x_range]
        return AnalysisResult(
            method_name=self.method_name,
            method_family=self.method_family,
            n_samples=n,
            dv_label=dv.display_name,
            iv_label=ivs[0].display_name,
            statistics={"r": r, "r_squared": r2, "p_value": p, "n": n, "df": n - 2},
            effect_sizes={"r": r, "r_squared": r2},
            sig_text=f"r({n - 2})={r:.3f}, {sig}",
            effect_size_text=f"{strength} {direction} correlation",
            misc={"r": r, "df": n - 2, "n": n, "strength": strength, "direction": direction},
            chart_specs=[
                ChartSpec(
                    kind="scatter",
                    title=f"{dv.display_name} vs {ivs[0].display_name}",
                    x_label=ivs[0].display_name,
                    y_label=dv.display_name,
                    payload={
                        "x": x_list,
                        "y": y_list,
                        "line_x": x_range,
                        "line_y": line_y,
                    },
                )
            ],
        )
