"""Built-in safety rules registered through the SPI registry."""

from __future__ import annotations

from quantrix.safety.rules.homogeneity import HomogeneityRule
from quantrix.safety.rules.multiple_comparison import MultipleComparisonRule
from quantrix.safety.rules.normality import NormalityRule
from quantrix.safety.rules.outliers import OutlierRule
from quantrix.safety.rules.sample_size import SampleSizeRule
from quantrix.safety.rules.type_match import TypeMatchRule
from quantrix.spi import register_safety_rule


def register_builtin_rules() -> None:
    for rule in (
        TypeMatchRule(),
        SampleSizeRule(),
        NormalityRule(),
        HomogeneityRule(),
        OutlierRule(),
        MultipleComparisonRule(),
    ):
        register_safety_rule(rule)


__all__ = ["register_builtin_rules"]
