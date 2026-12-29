"""Regression tests for statistical conventions fixed in Stage 0.5."""

from __future__ import annotations

import polars as pl
import pytest
from scipy import stats as sps

from quantrix.core.dataset import Dataset
from quantrix.core.metadata import VariableMetadata
from quantrix.core.numerics import (
    quantile_linear,
    sample_excess_kurtosis,
    sample_skewness,
)
from quantrix.core.types import VariableType
from quantrix.interpreter.engine import ResultInterpreter
from quantrix.stats.base import BaseStatMethod
from quantrix.stats.comparison import IndependentTTest, OneWayANOVA
from quantrix.stats.correlation import ChiSquare
from quantrix.stats.descriptive import Descriptives
from quantrix.stats.regression import LinearRegression
from quantrix.viz import box_plot, render_chart


def make_dataset(data: dict, variables: list[VariableMetadata]) -> Dataset:
    df = pl.DataFrame(data)
    return Dataset(
        name="conventions",
        n_rows=df.height,
        n_columns=df.width,
        variables=variables,
        data=df,
    )


def var(name: str, vtype: VariableType, **kwargs) -> VariableMetadata:
    return VariableMetadata(name=name, variable_type=vtype, **kwargs)


class TestNumericsHelpers:
    def test_quantile_linear_matches_numpy_type7(self):
        values = [float(v) for v in range(1, 11)]
        assert quantile_linear(values, 0.25) == pytest.approx(3.25)
        assert quantile_linear(values, 0.5) == pytest.approx(5.5)
        assert quantile_linear(values, 0.75) == pytest.approx(7.75)

    def test_skewness_matches_scipy_bias_false(self):
        values = [1.0, 2.0, 3.0, 4.0, 10.0]
        assert sample_skewness(values) == pytest.approx(
            float(sps.skew(values, bias=False))
        )

    def test_excess_kurtosis_matches_scipy_bias_false(self):
        values = [1.0, 2.0, 3.0, 4.0, 10.0]
        assert sample_excess_kurtosis(values) == pytest.approx(
            float(sps.kurtosis(values, bias=False))
        )

    def test_degenerate_inputs_return_zero(self):
        assert sample_skewness([1.0, 2.0]) == 0.0
        assert sample_excess_kurtosis([1.0, 2.0, 3.0]) == 0.0
        assert sample_skewness([5.0] * 10) == 0.0
        assert sample_excess_kurtosis([5.0] * 10) == 0.0


class TestDescriptivesConventions:
    def test_quartiles_and_skewness_follow_spss_r_conventions(self):
        values = [float(v) for v in range(1, 11)]
        ds = make_dataset({"x": values}, [var("x", VariableType.CONTINUOUS)])
        result = Descriptives().execute(ds, ds.variables[0], []).to_dict()
        stats = result["statistics"]
        assert stats["q1"] == pytest.approx(3.25)
        assert stats["q3"] == pytest.approx(7.75)
        assert stats["median"] == pytest.approx(5.5)
        assert stats["skewness"] == pytest.approx(
            float(sps.skew(values, bias=False))
        )

    def test_n_and_n_total_are_distinct_and_consistent(self):
        values: list[float | None] = [float(v) for v in range(1, 11)] + [None]
        ds = make_dataset({"x": values}, [var("x", VariableType.CONTINUOUS)])
        result = Descriptives().execute(ds, ds.variables[0], []).to_dict()
        stats = result["statistics"]
        assert stats["n"] == 10
        assert stats["n_valid"] == 10
        assert stats["n_total"] == 11
        assert stats["missing_count"] == 1
        assert result["misc"]["n"] == 10
        assert result["misc"]["n_total"] == 11

    def test_infinite_values_are_excluded_not_crashing(self):
        ds = make_dataset(
            {"x": [1.0, 2.0, 3.0, 4.0, float("inf")]},
            [var("x", VariableType.CONTINUOUS)],
        )
        result = Descriptives().execute(ds, ds.variables[0], []).to_dict()
        assert result["errors"] == []
        assert result["statistics"]["n_valid"] == 4
        assert result["statistics"]["mean"] == pytest.approx(2.5)
        assert result["statistics"]["missing_count"] == 1


class TestBoxPlotConventions:
    def test_even_n_median_and_linear_quartiles(self):
        chart = box_plot({"A": [1.0, 2.0, 3.0, 10.0]}, "t")
        row = chart["data"][0]
        assert row["q1"] == pytest.approx(1.75)
        assert row["median"] == pytest.approx(2.5)
        assert row["q3"] == pytest.approx(4.75)


class TestChiSquareConventions:
    def _two_by_two(self) -> tuple[Dataset, list[VariableMetadata]]:
        data = {
            "cat": ["P"] * 10 + ["Q"] * 2 + ["P"] * 8 + ["Q"] * 4,
            "g": ["A"] * 12 + ["B"] * 12,
        }
        variables = [
            var("cat", VariableType.NOMINAL, n_unique=2),
            var("g", VariableType.NOMINAL, n_unique=2),
        ]
        return make_dataset(data, variables), variables

    def test_uncorrected_primary_with_yates_secondary(self):
        ds, variables = self._two_by_two()
        result = ChiSquare().execute(ds, variables[0], [variables[1]]).to_dict()
        observed = [[10, 2], [8, 4]]
        chi2_unc, p_unc, _, _ = sps.chi2_contingency(observed, correction=False)
        chi2_yates, p_yates, _, _ = sps.chi2_contingency(observed, correction=True)
        stats = result["statistics"]
        assert stats["chi_squared"] == pytest.approx(chi2_unc)
        assert stats["p_value"] == pytest.approx(p_unc)
        assert stats["chi_squared_yates"] == pytest.approx(chi2_yates)
        assert stats["p_value_yates"] == pytest.approx(p_yates)
        expected_v = (chi2_unc / (24 * 1)) ** 0.5
        assert result["effect_sizes"]["cramers_v"] == pytest.approx(expected_v)

    def test_non_two_by_two_has_no_yates_keys(self):
        data = {
            "cat": ["P"] * 4 + ["Q"] * 4 + ["P"] * 4 + ["Q"] * 4 + ["P"] * 4 + ["Q"] * 4,
            "g": ["A"] * 8 + ["B"] * 8 + ["C"] * 8,
        }
        variables = [
            var("cat", VariableType.NOMINAL, n_unique=2),
            var("g", VariableType.NOMINAL, n_unique=3),
        ]
        ds = make_dataset(data, variables)
        result = ChiSquare().execute(ds, variables[0], [variables[1]]).to_dict()
        assert "chi_squared_yates" not in result["statistics"]
        assert "p_value_yates" not in result["statistics"]

    def test_chart_is_aligned_with_crosstab(self):
        ds, variables = self._two_by_two()
        raw = ChiSquare().execute(ds, variables[0], [variables[1]])
        result = raw.to_dict()
        assert result["tables"][0]["columns"] == ["g", "P", "Q"]
        assert result["tables"][0]["rows"] == [["A", "10", "2"], ["B", "8", "4"]]
        chart = render_chart(raw.chart_specs[0])
        assert chart["chart_type"] == "grouped_bar"
        assert chart["data"] == ["A", "B"]
        assert chart["series"] == [
            {"name": "P", "data": [10, 8]},
            {"name": "Q", "data": [2, 4]},
        ]


class TestComparisonAndRegressionConventions:
    def test_ttest_is_student_with_pooled_df(self):
        data = {
            "score": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0],
            "g": ["A"] * 4 + ["B"] * 4,
        }
        variables = [
            var("score", VariableType.CONTINUOUS),
            var("g", VariableType.NOMINAL, n_unique=2),
        ]
        ds = make_dataset(data, variables)
        result = IndependentTTest().execute(ds, variables[0], [variables[1]]).to_dict()
        expected = sps.ttest_ind([1, 2, 3, 4], [5, 6, 7, 8], equal_var=True)
        assert result["statistics"]["t_stat"] == pytest.approx(expected.statistic)
        assert result["statistics"]["df"] == 6

    def test_cohens_d_guard_for_degenerate_sample(self):
        assert BaseStatMethod._cohens_d(1.0, 2.0, 1.0, 1.0, 1, 1) == 0.0

    def test_anova_populates_group_table(self):
        data = {
            "score": [float(v) for v in range(1, 13)],
            "g": ["A"] * 4 + ["B"] * 4 + ["C"] * 4,
        }
        variables = [
            var("score", VariableType.CONTINUOUS),
            var("g", VariableType.NOMINAL, n_unique=3),
        ]
        ds = make_dataset(data, variables)
        result = OneWayANOVA().execute(ds, variables[0], [variables[1]]).to_dict()
        assert result["misc"]["group_table"].startswith("| Group | N | Mean | SD |")
        assert "| A | 4 |" in result["misc"]["group_table"]

    def test_regression_rejects_duplicate_predictor(self):
        data = {"y": [1.0, 2.0, 3.0, 4.0, 5.0], "x": [1.0, 2.0, 3.0, 4.0, 5.0]}
        variables = [
            var("y", VariableType.CONTINUOUS),
            var("x", VariableType.CONTINUOUS),
        ]
        ds = make_dataset(data, variables)
        result = LinearRegression().execute(
            ds, variables[0], [variables[1], variables[1]]
        ).to_dict()
        assert result["errors"]
        assert "Duplicate predictor" in result["errors"][0]

    def test_regression_populates_coefficient_table(self):
        data = {
            "y": [1.0, 2.1, 2.9, 4.2, 5.0, 6.1],
            "x": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0],
        }
        variables = [
            var("y", VariableType.CONTINUOUS),
            var("x", VariableType.CONTINUOUS),
        ]
        ds = make_dataset(data, variables)
        result = LinearRegression().execute(ds, variables[0], [variables[1]]).to_dict()
        assert result["misc"]["coefficient_table"].startswith(
            "| Predictor | B | SE | t | p |"
        )


class TestInterpreterTemplates:
    def test_mann_whitney_summary_branch(self):
        result = ResultInterpreter().interpret(
            "mann_whitney",
            {
                "dv_label": "score",
                "iv_label": "group",
                "u_stat": 12.5,
                "p_value": 0.03,
            },
        )
        assert "difference in score" in result.summary
        assert "U = 12.5" in result.summary
        assert result.summary != "Analysis of score completed."

    def test_pearson_does_not_duplicate_apa_string(self):
        result = ResultInterpreter().interpret(
            "pearson_correlation",
            {
                "dv_label": "x",
                "iv_label": "y",
                "strength": "strong",
                "direction": "positive",
                "r": 0.7,
                "df": 28,
                "n": 30,
                "p_value": 0.0005,
                "sig_text": "r(28)=0.700, p < .001",
            },
        )
        assert result.detailed.count("r(28)") == 1

    def test_spearman_does_not_duplicate_apa_string(self):
        result = ResultInterpreter().interpret(
            "spearman_correlation",
            {
                "dv_label": "x",
                "iv_label": "y",
                "strength": "strong",
                "direction": "positive",
                "rho": 0.7,
                "n": 30,
                "p_value": 0.001,
                "sig_text": "rho=0.700, p = 0.001",
            },
        )
        assert result.detailed.count("rho=") == 1
