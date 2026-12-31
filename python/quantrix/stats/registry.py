"""Built-in statistical methods registered through the SPI registry.

All methods — built-in and plugin — live in the same registry in
``quantrix.spi.catalog``; this module only publishes the built-in entries.
"""

from __future__ import annotations

from quantrix.spi import (
    MethodDescriptor,
    StatMethodProtocol,
    get_methods,
    register_method,
)
from quantrix.stats.base import BaseStatMethod
from quantrix.stats.comparison import (
    EtaSquared,
    IndependentTTest,
    KruskalWallis,
    MannWhitney,
    OneWayANOVA,
    PairedTTest,
    TukeyHSD,
    WelchTTest,
)
from quantrix.stats.correlation import ChiSquare, PearsonCorrelation, SpearmanCorrelation
from quantrix.stats.descriptive import Crosstab, Descriptives, Frequencies
from quantrix.stats.regression import BinaryLogisticRegression, LinearRegression

_BUILTINS: list[tuple[MethodDescriptor, BaseStatMethod]] = [
    (
        MethodDescriptor(
            name="frequencies",
            family="descriptive",
            display_name="Frequency Analysis",
            dv_types=("nominal", "ordinal", "string"),
            requires_iv=False,
        ),
        Frequencies(),
    ),
    (
        MethodDescriptor(
            name="descriptives",
            family="descriptive",
            display_name="Descriptive Statistics",
            dv_types=("continuous",),
            requires_iv=False,
        ),
        Descriptives(),
    ),
    (
        MethodDescriptor(
            name="independent_ttest",
            family="comparison",
            display_name="Independent Samples t-test",
            dv_types=("continuous",),
            iv_types=("nominal", "ordinal"),
        ),
        IndependentTTest(),
    ),
    (
        MethodDescriptor(
            name="oneway_anova",
            family="comparison",
            display_name="One-Way ANOVA",
            dv_types=("continuous",),
            iv_types=("nominal", "ordinal"),
        ),
        OneWayANOVA(),
    ),
    (
        MethodDescriptor(
            name="mann_whitney",
            family="comparison",
            display_name="Mann-Whitney U Test",
            dv_types=("continuous", "ordinal"),
            iv_types=("nominal", "ordinal"),
        ),
        MannWhitney(),
    ),
    (
        MethodDescriptor(
            name="kruskal_wallis",
            family="comparison",
            display_name="Kruskal-Wallis H Test",
            dv_types=("continuous", "ordinal"),
            iv_types=("nominal", "ordinal"),
        ),
        KruskalWallis(),
    ),
    (
        MethodDescriptor(
            name="pearson_correlation",
            family="correlation",
            display_name="Pearson Correlation",
            dv_types=("continuous",),
            iv_types=("continuous",),
        ),
        PearsonCorrelation(),
    ),
    (
        MethodDescriptor(
            name="spearman_correlation",
            family="correlation",
            display_name="Spearman Rank Correlation",
            dv_types=("continuous", "ordinal"),
            iv_types=("continuous", "ordinal"),
        ),
        SpearmanCorrelation(),
    ),
    (
        MethodDescriptor(
            name="chi_square",
            family="correlation",
            display_name="Chi-Square Test of Independence",
            dv_types=("nominal", "ordinal"),
            iv_types=("nominal", "ordinal"),
        ),
        ChiSquare(),
    ),
    (
        MethodDescriptor(
            name="linear_regression",
            family="regression",
            display_name="Linear Regression",
            dv_types=("continuous",),
            iv_types=("continuous", "nominal", "ordinal"),
        ),
        LinearRegression(),
    ),
    (
        MethodDescriptor(
            name="welch_ttest",
            family="comparison",
            display_name="Welch's t-test",
            dv_types=("continuous",),
            iv_types=("nominal", "ordinal"),
        ),
        WelchTTest(),
    ),
    (
        MethodDescriptor(
            name="paired_ttest",
            family="comparison",
            display_name="Paired Samples t-test",
            dv_types=("continuous",),
            iv_types=("continuous",),
        ),
        PairedTTest(),
    ),
    (
        MethodDescriptor(
            name="eta_squared",
            family="comparison",
            display_name="Eta-Squared (η²)",
            dv_types=("continuous",),
            iv_types=("nominal", "ordinal"),
        ),
        EtaSquared(),
    ),
    (
        MethodDescriptor(
            name="tukey_hsd",
            family="comparison",
            display_name="Tukey HSD Post-hoc",
            dv_types=("continuous",),
            iv_types=("nominal", "ordinal"),
        ),
        TukeyHSD(),
    ),
    (
        MethodDescriptor(
            name="crosstab",
            family="descriptive",
            display_name="Crosstabulation",
            dv_types=("nominal", "ordinal", "string"),
            iv_types=("nominal", "ordinal", "string"),
        ),
        Crosstab(),
    ),
    (
        MethodDescriptor(
            name="binary_logistic",
            family="regression",
            display_name="Binary Logistic Regression",
            dv_types=("nominal",),
            iv_types=("continuous", "nominal", "ordinal"),
        ),
        BinaryLogisticRegression(),
    ),
]


def _register_builtins() -> None:
    for descriptor, method in _BUILTINS:
        register_method(descriptor, method)


def get_registry() -> dict[str, StatMethodProtocol]:
    """Return all registered methods (built-ins plus loaded plugins)."""
    _register_builtins()
    return get_methods()


_register_builtins()
