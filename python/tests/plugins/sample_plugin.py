"""Example third-party plugin.

This module intentionally imports only ``quantrix.spi`` and ``quantrix.core``
types (never ``quantrix.stats`` internals). It registers a method, its
template and a Python export handler through the public SPI registry.
"""

from __future__ import annotations

from quantrix.core.dataset import Dataset
from quantrix.core.metadata import VariableMetadata
from quantrix.spi import (
    AnalysisResult,
    MethodDescriptor,
    register_export_handler,
    register_method,
    register_template,
)


class MidpointStat:
    """Simple midpoint statistic used as a plugin example."""

    method_name = "sample_midpoint"
    method_family = "descriptive"

    def execute(
        self,
        dataset: Dataset,
        dv: VariableMetadata | None,
        ivs: list[VariableMetadata] | None = None,
        **params: object,
    ) -> AnalysisResult:
        if dv is None or dataset.data is None or dv.name not in dataset.data.columns:
            return AnalysisResult(
                method_name=self.method_name,
                method_family=self.method_family,
                n_samples=0,
                errors=["No variable"],
            )
        col = dataset.data[dv.name].drop_nulls()
        if len(col) == 0:
            return AnalysisResult(
                method_name=self.method_name,
                method_family=self.method_family,
                n_samples=0,
                errors=["No valid data"],
            )
        values = [float(v) for v in col.to_list()]
        midpoint = (min(values) + max(values)) / 2
        return AnalysisResult(
            method_name=self.method_name,
            method_family=self.method_family,
            n_samples=len(values),
            dv_label=dv.display_name,
            statistics={"midpoint": midpoint, "n": len(values)},
            sig_text=f"Midpoint={midpoint:.2f}",
            misc={"midpoint": midpoint, "n": len(values)},
        )


def register() -> None:
    """Entry-point callback: register all plugin capabilities via the SPI."""
    register_method(
        MethodDescriptor(
            name="sample_midpoint",
            family="descriptive",
            display_name="Sample Midpoint",
            dv_types=("continuous",),
            requires_iv=False,
        ),
        MidpointStat(),
    )
    register_template(
        "sample_midpoint",
        "## Midpoint of {dv_label}\n\nThe midpoint was {midpoint:.2f} (N = {n}).\n",
    )
    register_export_handler(
        "python",
        "sample_midpoint",
        lambda dv, ivs, params: [
            f"print(df[{dv!r}].drop_nulls().pipe(lambda s: (s.min() + s.max()) / 2))"
        ],
    )
