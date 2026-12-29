"""Group comparison methods."""

from quantrix.stats.comparison.anova import OneWayANOVA
from quantrix.stats.comparison.kruskal_wallis import KruskalWallis
from quantrix.stats.comparison.mann_whitney import MannWhitney
from quantrix.stats.comparison.ttest import IndependentTTest

__all__ = ["IndependentTTest", "KruskalWallis", "MannWhitney", "OneWayANOVA"]
