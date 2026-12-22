"""Tests for safety rules."""

import polars as pl

from quantrix.core.dataset import Dataset
from quantrix.core.metadata import VariableMetadata
from quantrix.core.types import VariableType
from quantrix.safety.engine import SafetyNet
from quantrix.safety.rules.homogeneity import HomogeneityRule
from quantrix.safety.rules.multiple_comparison import MultipleComparisonRule
from quantrix.safety.rules.normality import NormalityRule
from quantrix.safety.rules.outliers import OutlierRule
from quantrix.safety.rules.sample_size import SampleSizeRule
from quantrix.safety.rules.type_match import TypeMatchRule


def make_dataset(variables: list[VariableMetadata], data: dict) -> Dataset:
    df = pl.DataFrame(data)
    return Dataset(
        name="test",
        n_rows=df.height,
        n_columns=df.width,
        variables=variables,
        data=df,
    )


def make_var(name: str, vtype: VariableType, n_unique: int | None = None) -> VariableMetadata:
    return VariableMetadata(name=name, variable_type=vtype, n_unique=n_unique)


class TestTypeMatchRule:
    def test_valid_types(self):
        rule = TypeMatchRule()
        dv = make_var("income", VariableType.CONTINUOUS)
        iv = make_var("gender", VariableType.NOMINAL)
        ds = make_dataset([dv, iv], {"income": [1.0], "gender": [0]})
        warnings = rule.check("independent_ttest", dv, [iv], ds)
        assert warnings == []

    def test_wrong_dv_type(self):
        rule = TypeMatchRule()
        dv = make_var("income", VariableType.NOMINAL)
        iv = make_var("gender", VariableType.NOMINAL)
        ds = make_dataset([dv, iv], {"income": [1], "gender": [0]})
        warnings = rule.check("independent_ttest", dv, [iv], ds)
        assert len(warnings) == 1
        assert warnings[0].severity == "error"

    def test_binary_logistic_needs_two_categories(self):
        rule = TypeMatchRule()
        dv = make_var("region", VariableType.NOMINAL, n_unique=5)
        ds = make_dataset([dv], {"region": [1, 2, 3, 4, 5]})
        warnings = rule.check("binary_logistic", dv, [], ds)
        assert any("exactly 2 categories" in w.message for w in warnings)


class TestSampleSizeRule:
    def test_small_sample(self):
        rule = SampleSizeRule()
        dv = make_var("x", VariableType.CONTINUOUS)
        ds = make_dataset([dv], {"x": [1, 2, 3, 4]})
        warnings = rule.check("pearson_correlation", dv, [], ds)
        assert len(warnings) == 1
        assert "below" in warnings[0].message

    def test_tiny_group(self):
        rule = SampleSizeRule()
        dv = make_var("score", VariableType.CONTINUOUS)
        iv = make_var("group", VariableType.NOMINAL)
        ds = make_dataset([dv, iv], {"score": [1, 2], "group": [0, 1]})
        warnings = rule.check("independent_ttest", dv, [iv], ds)
        assert any("below" in w.message for w in warnings)

    def test_chi_square_uses_expected_not_observed_frequencies(self):
        rule = SampleSizeRule()
        dv = make_var("cat", VariableType.NOMINAL, n_unique=2)
        iv = make_var("group", VariableType.NOMINAL, n_unique=2)
        # Observed cells 3 are below 5, but every expected cell is 16.5.
        ds = make_dataset(
            [dv, iv],
            {
                "group": ["A"] * 33 + ["B"] * 33,
                "cat": ["P"] * 30 + ["Q"] * 3 + ["P"] * 3 + ["Q"] * 30,
            },
        )
        warnings = rule.check("chi_square", dv, [iv], ds)
        assert warnings == []

    def test_chi_square_warns_when_expected_cell_is_small(self):
        rule = SampleSizeRule()
        dv = make_var("cat", VariableType.NOMINAL, n_unique=2)
        iv = make_var("group", VariableType.NOMINAL, n_unique=2)
        # All observed cells are >= 5, but one expected cell is ~0.95.
        ds = make_dataset(
            [dv, iv],
            {
                "group": ["A"] * 95 + ["B"] * 10,
                "cat": ["P"] * 90 + ["Q"] * 5 + ["P"] * 5 + ["Q"] * 5,
            },
        )
        warnings = rule.check("chi_square", dv, [iv], ds)
        assert any("expected frequency" in w.message for w in warnings)

    def test_null_group_is_ignored(self):
        rule = SampleSizeRule()
        dv = make_var("score", VariableType.CONTINUOUS)
        iv = make_var("group", VariableType.NOMINAL, n_unique=2)
        ds = make_dataset(
            [dv, iv],
            {
                "score": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, None, None],
                "group": ["A", "A", "A", "B", "B", "B", None, None],
            },
        )
        warnings = rule.check("independent_ttest", dv, [iv], ds)
        assert not any("None" in w.message for w in warnings)
        assert not any(w.severity == "error" for w in warnings)

    def test_group_counts_use_valid_dv_only(self):
        rule = SampleSizeRule()
        dv = make_var("score", VariableType.CONTINUOUS)
        iv = make_var("group", VariableType.NOMINAL, n_unique=2)
        ds = make_dataset(
            [dv, iv],
            {
                "score": [1.0, None, None, None, 2.0, 3.0, 4.0],
                "group": ["A", "A", "A", "A", "B", "B", "B"],
            },
        )
        warnings = rule.check("independent_ttest", dv, [iv], ds)
        assert any(
            "Group 'A' has only 1 valid observation" in w.message for w in warnings
        )


class TestNormalityRule:
    def test_normal_data_passes(self):
        rule = NormalityRule()
        dv = make_var("x", VariableType.CONTINUOUS)
        ds = make_dataset([dv], {"x": [1.0, 2.0, 3.0, 2.0, 1.0, 2.0, 3.0, 2.0]})
        warnings = rule.check("independent_ttest", dv, [], ds)
        assert not any("skewed" in w.message for w in warnings)
        # Rules are read-only: metadata is never mutated by a safety check.
        assert dv.skewness is None
        assert dv.kurtosis is None

    def test_skewed_data_warns(self):
        rule = NormalityRule()
        dv = make_var("x", VariableType.CONTINUOUS)
        # Very extreme: 19 ones and one 1000 → skewness > 2
        ds = make_dataset([dv], {"x": [1] * 19 + [1000]})
        warnings = rule.check("independent_ttest", dv, [], ds)
        assert len(warnings) >= 1
        assert dv.skewness is None


class TestHomogeneityRule:
    def test_equal_variance_passes(self):
        rule = HomogeneityRule()
        dv = make_var("x", VariableType.CONTINUOUS)
        iv = make_var("g", VariableType.NOMINAL)
        ds = make_dataset(
            [dv, iv],
            {
                "x": [1.0, 2.0, 3.0, 2.0, 3.0, 4.0],
                "g": [0, 0, 0, 1, 1, 1],
            },
        )
        warnings = rule.check("independent_ttest", dv, [iv], ds)
        # Similar SDs → no warning
        severity_errors = [w for w in warnings if w.severity == "error"]
        assert severity_errors == []

    def test_unequal_variance_warns(self):
        rule = HomogeneityRule()
        dv = make_var("x", VariableType.CONTINUOUS)
        iv = make_var("g", VariableType.NOMINAL)
        # Group 0: all 1.0 (sd=0), Group 1: extreme spread → SD ratio > 2
        ds = make_dataset(
            [dv, iv],
            {
                "x": [1] * 10 + [1, 10, 100, 200, 500],
                "g": [0] * 10 + [1] * 5,
            },
        )
        warnings = rule.check("independent_ttest", dv, [iv], ds)
        assert any(
            "vary" in w.message.lower() or "zero variance" in w.message.lower() for w in warnings
        )

    def test_null_group_values_are_excluded(self):
        rule = HomogeneityRule()
        dv = make_var("x", VariableType.CONTINUOUS)
        iv = make_var("g", VariableType.NOMINAL)
        ds = make_dataset(
            [dv, iv],
            {
                "x": [1.0, 2.0, 3.0, 2.0, 3.0, 4.0, 100.0, 200.0],
                "g": [0, 0, 0, 1, 1, 1, None, None],
            },
        )
        warnings = rule.check("independent_ttest", dv, [iv], ds)
        # The null-keyed rows (100, 200) must not be treated as a third group.
        assert not any("variance" in w.message.lower() for w in warnings)


class TestOutlierRule:
    def test_no_outliers(self):
        rule = OutlierRule()
        dv = make_var("x", VariableType.CONTINUOUS)
        ds = make_dataset([dv], {"x": [5.0] * 20})
        warnings = rule.check("independent_ttest", dv, [], ds)
        assert warnings == []
        assert dv.outlier_count == 0

    def test_outliers_detected(self):
        rule = OutlierRule()
        dv = make_var("x", VariableType.CONTINUOUS)
        # IQR = 0; two of twelve values differ from the majority (> 5%).
        ds = make_dataset([dv], {"x": [1] * 10 + [1000] * 2})
        warnings = rule.check("independent_ttest", dv, [], ds)
        assert any("outlier" in w.message for w in warnings)
        # Rules are read-only: no metadata mutation.
        assert dv.outlier_count == 0

    def test_tied_modes_do_not_crash(self):
        import polars as pl

        from quantrix.safety.rules.outliers import _most_common_value

        assert _most_common_value(pl.Series("x", [2.0, 2.0, 1.0, 1.0], dtype=pl.Float64)) == 1.0

    def test_categorical_dv_is_not_cast_to_float(self):
        rule = OutlierRule()
        dv = make_var("cat", VariableType.NOMINAL, n_unique=2)
        iv = make_var("group", VariableType.NOMINAL, n_unique=2)
        ds = make_dataset(
            [dv, iv],
            {
                "cat": ["P", "Q", "P", "Q", "P", "Q"],
                "group": ["A", "A", "A", "B", "B", "B"],
            },
        )
        warnings = rule.check("chi_square", dv, [iv], ds)
        assert warnings == []
        assert dv.outlier_count == 0

    def test_infinite_values_do_not_crash(self):
        rule = OutlierRule()
        dv = make_var("x", VariableType.CONTINUOUS)
        ds = make_dataset([dv], {"x": [1.0, 2.0, 3.0, float("inf"), 4.0, 5.0]})
        warnings = rule.check("independent_ttest", dv, [], ds)
        assert isinstance(warnings, list)


class TestMultipleComparisonRule:
    def test_multi_predictors_info(self):
        rule = MultipleComparisonRule()
        dv = make_var("y", VariableType.CONTINUOUS)
        iv1 = make_var("x1", VariableType.CONTINUOUS)
        iv2 = make_var("x2", VariableType.CONTINUOUS)
        ds = make_dataset([dv, iv1, iv2], {"y": [1], "x1": [2], "x2": [3]})
        warnings = rule.check("linear_regression", dv, [iv1, iv2], ds)
        assert len(warnings) >= 1

    def test_posthoc_reminder(self):
        rule = MultipleComparisonRule()
        dv = make_var("y", VariableType.CONTINUOUS)
        iv = make_var("g", VariableType.NOMINAL, n_unique=4)
        ds = make_dataset([dv, iv], {"y": [1, 2, 3, 4], "g": [0, 1, 2, 3]})
        warnings = rule.check("oneway_anova", dv, [iv], ds)
        assert any("correction" in w.message.lower() for w in warnings)


class TestSafetyNet:
    def test_collects_all_rules(self):
        net = SafetyNet()
        net.register(TypeMatchRule())
        net.register(SampleSizeRule())

        dv = make_var("income", VariableType.NOMINAL)  # Wrong type for ttest
        iv = make_var("gender", VariableType.NOMINAL)
        ds = make_dataset([dv, iv], {"income": [1], "gender": [0]})

        report = net.check("independent_ttest", dv, [iv], ds)
        assert report.has_errors
        assert len(report.errors) >= 1

    def test_report_to_dict(self):
        net = SafetyNet()
        net.register(TypeMatchRule())
        dv = make_var("income", VariableType.CONTINUOUS)
        iv = make_var("gender", VariableType.NOMINAL)
        ds = make_dataset([dv, iv], {"income": [1.0], "gender": [0]})
        report = net.check("independent_ttest", dv, [iv], ds)
        d = report.to_dict()
        assert "errors" in d
        assert "warnings" in d

    def test_rule_exception_is_sanitized(self):
        from quantrix.safety.engine import SafetyRule

        class Boom(SafetyRule):
            rule_name = "boom"

            def check(self, method_name, dv, ivs, dataset):
                raise RuntimeError("secret internal detail")

        net = SafetyNet()
        net.register(Boom())
        dv = make_var("x", VariableType.CONTINUOUS)
        ds = make_dataset([dv], {"x": [1.0]})
        report = net.check("descriptives", dv, [], ds)
        assert report.has_errors
        assert "secret" not in report.errors[0].message
        assert report.errors[0].rule_name == "boom"
