"""Quantrix service-provider interface (SPI).

Single home for cross-layer contracts, plugin protocols, registries and
entry-point discovery. Only depends on ``quantrix.core``.
"""

from quantrix.spi.catalog import (
    CatalogProtocol,
    MethodCatalog,
    MethodDescriptor,
    clear_methods,
    get_catalog,
    get_descriptor,
    get_method,
    get_methods,
    register_method,
)
from quantrix.spi.discovery import (
    ENTRY_POINT_GROUPS,
    load_entry_point_plugins,
    reset_loaded_plugins,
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
from quantrix.spi.registry import (
    Exporter,
    ExportHandler,
    get_export_handler,
    get_export_handlers,
    get_export_languages,
    get_exporter,
    get_reader,
    get_safety_rules,
    get_template,
    register_export_handler,
    register_exporter,
    register_reader,
    register_safety_rule,
    register_template,
    register_template_alias,
)
from quantrix.spi.result import AnalysisResult, ChartSpec
from quantrix.spi.safety import SafetyReport, SafetyWarning

__all__ = [
    "AnalysisResult",
    "CatalogProtocol",
    "ChartSpec",
    "ENTRY_POINT_GROUPS",
    "ExportHandler",
    "Exporter",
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
    "clear_methods",
    "get_catalog",
    "get_descriptor",
    "get_export_handler",
    "get_export_handlers",
    "get_export_languages",
    "get_exporter",
    "get_method",
    "get_methods",
    "get_reader",
    "get_safety_rules",
    "get_template",
    "load_entry_point_plugins",
    "register_export_handler",
    "register_exporter",
    "register_method",
    "register_reader",
    "register_safety_rule",
    "register_template",
    "register_template_alias",
    "reset_loaded_plugins",
]
