"""Quantrix service-provider interface (SPI).

Single home for cross-layer contracts: analysis results, chart specs,
safety warnings, provenance models, plugin protocols and the method catalog.
Only depends on ``quantrix.core``.
"""

from quantrix.spi.catalog import (
    MethodCatalog,
    MethodDescriptor,
    get_catalog,
    reset_catalog,
    set_catalog,
)
from quantrix.spi.protocols import (
    ReaderProtocol,
    SafetyRuleProtocol,
    StatMethodProtocol,
    WriterProtocol,
)
from quantrix.spi.provenance import (
    NodeKind,
    NodeStatus,
    ProvenanceEdge,
    ProvenanceNode,
)
from quantrix.spi.result import AnalysisResult, ChartSpec
from quantrix.spi.safety import SafetyReport, SafetyWarning

__all__ = [
    "AnalysisResult",
    "ChartSpec",
    "MethodCatalog",
    "MethodDescriptor",
    "NodeKind",
    "NodeStatus",
    "ProvenanceEdge",
    "ProvenanceNode",
    "ReaderProtocol",
    "SafetyReport",
    "SafetyRuleProtocol",
    "SafetyWarning",
    "StatMethodProtocol",
    "WriterProtocol",
    "get_catalog",
    "reset_catalog",
    "set_catalog",
]
