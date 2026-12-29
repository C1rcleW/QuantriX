"""Outlier rule — IQR-based univariate outlier detection.

Flags potential outliers in the dependent variable.
Does not remove them — only warns the researcher.
"""

from __future__ import annotations

import math
from typing import Any

import polars as pl

from quantrix.core.dataset import Dataset
from quantrix.core.metadata import VariableMetadata
from quantrix.core.numerics import quantile_linear
from quantrix.safety.engine import SafetyRule
from quantrix.spi import SafetyWarning

_IQR_MULTIPLIER: float = 1.5
_MIN_OUTLIER_PCT: float = 5.0  # Only warn if >5% of values are outliers


def _most_common_value(col: pl.Series) -> Any:
    """Most frequent value; ties are broken deterministically (smallest value)."""
    modes = col.mode().sort()
    return modes[0] if len(modes) > 0 else col[0]


class OutlierRule(SafetyRule):
    rule_name = "outliers"
    rule_description = "Detects univariate outliers using the IQR method."

    def check(
        self,
        method_name: str,
        dv: VariableMetadata | None,
        ivs: list[VariableMetadata],
        dataset: Dataset,
    ) -> list[SafetyWarning]:
        warnings: list[SafetyWarning] = []
        df = dataset.data
        if dv is None or df is None or dv.name not in df.columns:
            return warnings
        if not dv.is_continuous:
            # IQR outliers are meaningful for continuous measures; categorical
            # variables must not be cast to float here.
            return warnings

        col: Any = df[dv.name].drop_nulls().cast(pl.Float64)
        values = [float(v) for v in col.to_list() if math.isfinite(float(v))]
        if len(values) < 4:
            return warnings

        col = pl.Series(dv.name, values, dtype=pl.Float64)
        q1 = quantile_linear(values, 0.25)
        q3 = quantile_linear(values, 0.75)
        iqr = q3 - q1

        if iqr == 0:
            # All values identical or nearly so — flag anything different
            mode_val = _most_common_value(col)
            outlier_mask = col != mode_val
            n_outliers = int(outlier_mask.sum())
            if n_outliers > 0:
                outlier_pct = n_outliers / len(col) * 100
                if outlier_pct > _MIN_OUTLIER_PCT:
                    warnings.append(
                        SafetyWarning(
                            rule_name=self.rule_name,
                            severity="warning",
                            message=(
                                f"'{dv.name}' has {n_outliers} value(s) differing "
                                f"from the majority ({mode_val}). IQR is zero, "
                                f"so these are flagged as potential outliers."
                            ),
                            suggestion="Investigate these cases.",
                            variable_names=[dv.name],
                        )
                    )
            return warnings

        lower = q1 - _IQR_MULTIPLIER * iqr
        upper = q3 + _IQR_MULTIPLIER * iqr

        outlier_mask = (col < lower) | (col > upper)
        n_outliers = int(outlier_mask.sum())
        outlier_pct = n_outliers / len(col) * 100

        if outlier_pct > _MIN_OUTLIER_PCT:
            warnings.append(
                SafetyWarning(
                    rule_name=self.rule_name,
                    severity="warning",
                    message=(
                        f"'{dv.name}' has {n_outliers} potential outlier(s) "
                        f"({outlier_pct:.1f}% of valid values). "
                        f"Range: [{lower:.2f}, {upper:.2f}]."
                    ),
                    suggestion=(
                        "Investigate these cases. Consider: (1) verifying data entry, "
                        "(2) winsorizing, (3) using robust methods, or "
                        "(4) reporting results with and without outliers."
                    ),
                    variable_names=[dv.name],
                )
            )
        elif n_outliers > 0:
            warnings.append(
                SafetyWarning(
                    rule_name=self.rule_name,
                    severity="info",
                    message=(
                        f"'{dv.name}' has {n_outliers} potential outlier(s) "
                        f"({outlier_pct:.1f}% of valid values)."
                    ),
                )
            )

        return warnings
