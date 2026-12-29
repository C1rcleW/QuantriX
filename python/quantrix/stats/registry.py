"""Stat method registry — maps method names to implementations.

Usage:
    registry = get_registry()
    result = registry["independent_ttest"].execute(dataset, dv, ivs)
"""

from __future__ import annotations

from quantrix.spi import MethodCatalog, MethodDescriptor, set_catalog
from quantrix.stats.base import BaseStatMethod
from quantrix.stats.comparison import (
    IndependentTTest,
    KruskalWallis,
    MannWhitney,
    OneWayANOVA,
)
from quantrix.stats.correlation import ChiSquare, PearsonCorrelation, SpearmanCorrelation
from quantrix.stats.descriptive import Descriptives, Frequencies
from quantrix.stats.regression import LinearRegression

_registry: dict[str, BaseStatMethod] = {}


def get_registry() -> dict[str, BaseStatMethod]:
    if not _registry:
        _register_all()
    return _registry


def _register_all() -> None:
    methods = [
        Frequencies(),
        Descriptives(),
        IndependentTTest(),
        OneWayANOVA(),
        MannWhitney(),
        KruskalWallis(),
        PearsonCorrelation(),
        SpearmanCorrelation(),
        ChiSquare(),
        LinearRegression(),
    ]
    for m in methods:
        _registry[m.method_name] = m


def _publish_catalog() -> None:
    set_catalog(
        MethodCatalog(
            MethodDescriptor(name=name, family=method.method_family)
            for name, method in get_registry().items()
        )
    )


_publish_catalog()
