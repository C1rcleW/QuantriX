"""Binary logistic regression."""

from __future__ import annotations

import math
from typing import Any

import polars as pl
import statsmodels.api as sm  # type: ignore[import-untyped]

from quantrix.core.dataset import Dataset
from quantrix.core.metadata import VariableMetadata
from quantrix.core.types import VariableType
from quantrix.spi import AnalysisResult
from quantrix.stats.base import BaseStatMethod


def _finite_float(value: Any, default: float) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return default
    return result if math.isfinite(result) else default


class BinaryLogisticRegression(BaseStatMethod):
    method_name = "binary_logistic"
    method_family = "regression"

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
                errors=["Need DV and at least one IV"],
            )
        df = dataset.data
        if df is None:
            return AnalysisResult(
                method_name=self.method_name,
                method_family=self.method_family,
                n_samples=0,
                errors=["No data loaded"],
            )
        missing_columns = [v.name for v in [dv, *ivs] if v.name not in df.columns]
        if missing_columns:
            return AnalysisResult(
                method_name=self.method_name,
                method_family=self.method_family,
                n_samples=0,
                errors=[f"Variables not found: {', '.join(missing_columns)}"],
            )

        iv_names = [v.name for v in ivs]
        duplicates = sorted({name for name in iv_names if iv_names.count(name) > 1})
        if duplicates:
            return AnalysisResult(
                method_name=self.method_name,
                method_family=self.method_family,
                n_samples=0,
                errors=[
                    f"Duplicate predictor(s) selected: {', '.join(duplicates)}. "
                    "Each variable can appear only once."
                ],
            )

        mask = df[dv.name].is_not_null()
        for iv in ivs:
            mask = mask & df[iv.name].is_not_null()
        frame = df.filter(mask)
        n = frame.height
        if n == 0:
            return AnalysisResult(
                method_name=self.method_name,
                method_family=self.method_family,
                n_samples=0,
                errors=["No complete cases for the selected variables"],
            )

        categories = frame[dv.name].unique().sort().to_list()
        if len(categories) != 2:
            return AnalysisResult(
                method_name=self.method_name,
                method_family=self.method_family,
                n_samples=n,
                errors=[
                    "Binary logistic regression requires exactly 2 categories "
                    "in the dependent variable"
                ],
            )
        event_label = str(categories[1])
        y = (
            frame.select((pl.col(dv.name) == categories[1]).cast(pl.Float64).alias("y"))["y"]
            .to_numpy()
        )

        design_exprs: list[pl.Expr] = []
        design_names: list[str] = []
        try:
            for i, iv in enumerate(ivs):
                if iv.variable_type == VariableType.STRING:
                    return AnalysisResult(
                        method_name=self.method_name,
                        method_family=self.method_family,
                        n_samples=n,
                        errors=[
                            f"Predictor '{iv.display_name}' is free text and cannot be used "
                            "in binary logistic regression"
                        ],
                    )
                numeric_ordinal = (
                    iv.variable_type == VariableType.ORDINAL
                    and frame[iv.name].dtype.is_numeric()
                )
                if iv.is_continuous or numeric_ordinal:
                    design_exprs.append(pl.col(iv.name).cast(pl.Float64).alias(f"x{i}"))
                    design_names.append(iv.display_name)
                    continue
                levels = frame[iv.name].unique().sort().to_list()
                if len(levels) < 2:
                    return AnalysisResult(
                        method_name=self.method_name,
                        method_family=self.method_family,
                        n_samples=n,
                        errors=[f"Predictor '{iv.display_name}' needs at least 2 categories"],
                    )
                for j, level in enumerate(levels[1:]):
                    design_exprs.append(
                        (pl.col(iv.name) == level).cast(pl.Float64).alias(f"x{i}_{j}")
                    )
                    design_names.append(f"{iv.display_name} [{level}]")
            design = frame.select(design_exprs).to_numpy()
        except Exception:
            return AnalysisResult(
                method_name=self.method_name,
                method_family=self.method_family,
                n_samples=n,
                errors=["Failed to build design matrix."],
            )

        coef_names = ["(Intercept)", *design_names]
        if n <= len(coef_names):
            return AnalysisResult(
                method_name=self.method_name,
                method_family=self.method_family,
                n_samples=n,
                errors=[
                    f"Not enough observations: {n} cases for {len(coef_names)} coefficients"
                ],
            )

        try:
            X = sm.add_constant(design)
            model: Any = sm.Logit(y, X).fit(disp=False)
        except Exception:
            return AnalysisResult(
                method_name=self.method_name,
                method_family=self.method_family,
                n_samples=n,
                errors=["Logistic regression failed."],
            )

        params_values = [float(v) for v in model.params]
        bse_values = [float(v) for v in model.bse]
        z_values = [float(v) for v in model.tvalues]
        p_values = [float(v) for v in model.pvalues]
        rows: list[list[object]] = []
        for j, name in enumerate(coef_names):
            b = params_values[j]
            try:
                odds = math.exp(b)
            except OverflowError:
                odds = float("inf")
            rows.append(
                [
                    name,
                    round(b, 4),
                    round(bse_values[j], 4),
                    f"z={z_values[j]:.2f}",
                    self._format_p(p_values[j]),
                    round(odds, 4),
                ]
            )
        pseudo_r2 = _finite_float(model.prsquared, 0.0)
        llr = _finite_float(model.llr, 0.0)
        llr_p = _finite_float(model.llr_pvalue, 1.0)
        df_model = len(coef_names) - 1
        df_residual = n - len(coef_names)
        predictor_list = ", ".join(design_names)
        sig = self._format_p(llr_p)
        return AnalysisResult(
            method_name=self.method_name,
            method_family=self.method_family,
            n_samples=n,
            dv_label=dv.display_name,
            iv_label=ivs[0].display_name,
            statistics={
                "pseudo_r2": pseudo_r2,
                "llr": llr,
                "p_value": llr_p,
                "df_model": df_model,
                "df_residual": df_residual,
                "n": n,
            },
            effect_sizes={"pseudo_r2": pseudo_r2},
            tables=[
                {
                    "title": "Logistic Regression Coefficients",
                    "columns": ["Predictor", "B", "SE", "z", "p", "OR"],
                    "rows": rows,
                }
            ],
            sig_text=f"LLR χ²({df_model})={llr:.2f}, {sig}",
            effect_size_text=f"Pseudo R²={pseudo_r2:.3f}",
            misc={
                "n": n,
                "event_label": event_label,
                "predictor_list": predictor_list,
                "pseudo_r2": pseudo_r2,
                "coefficient_table": self._markdown_table(
                    ["Predictor", "B", "SE", "z", "p", "OR"], rows
                ),
            },
        )
