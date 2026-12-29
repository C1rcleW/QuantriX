"""Spearman rank correlation."""

from __future__ import annotations

from scipy import stats as sps  # type: ignore[import-untyped]

from quantrix.core.dataset import Dataset
from quantrix.core.metadata import VariableMetadata
from quantrix.spi import AnalysisResult, ChartSpec
from quantrix.stats.base import BaseStatMethod
from quantrix.stats.correlation._common import _paired_numeric


class SpearmanCorrelation(BaseStatMethod):
    method_name = "spearman_correlation"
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
        rho, p = sps.spearmanr(x, y)
        ra = abs(float(rho))
        strength = (
            "negligible"
            if ra < 0.1
            else ("weak" if ra < 0.3 else ("moderate" if ra < 0.5 else "strong"))
        )
        direction = "positive" if rho >= 0 else "negative"
        sig = self._format_p(p)
        return AnalysisResult(
            method_name=self.method_name,
            method_family=self.method_family,
            n_samples=n,
            dv_label=dv.display_name,
            iv_label=ivs[0].display_name,
            statistics={"rho": rho, "p_value": p, "n": n},
            effect_sizes={"rho": rho},
            sig_text=f"rho={rho:.3f}, {sig}",
            effect_size_text=f"{strength} {direction} correlation",
            misc={
                "rho": rho,
                "n": n,
                "strength": strength,
                "direction": direction,
            },
            chart_specs=[
                ChartSpec(
                    kind="scatter",
                    title=f"{dv.display_name} vs {ivs[0].display_name}",
                    x_label=ivs[0].display_name,
                    y_label=dv.display_name,
                    payload={"x": x.tolist(), "y": y.tolist()},
                )
            ],
        )
