"""Group comparison methods."""

from quantrix.stats.comparison.anova import OneWayANOVA
from quantrix.stats.comparison.eta_squared import EtaSquared
from quantrix.stats.comparison.kruskal_wallis import KruskalWallis
from quantrix.stats.comparison.mann_whitney import MannWhitney
from quantrix.stats.comparison.paired import PairedTTest
from quantrix.stats.comparison.ttest import IndependentTTest
from quantrix.stats.comparison.tukey import TukeyHSD
from quantrix.stats.comparison.welch import WelchTTest

__all__ = [
    "EtaSquared",
    "IndependentTTest",
    "KruskalWallis",
    "MannWhitney",
    "OneWayANOVA",
    "PairedTTest",
    "TukeyHSD",
    "WelchTTest",
]
