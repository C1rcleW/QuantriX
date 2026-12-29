"""Core abstractions for the Quantrix platform.

This package defines the foundational types and domain models that all
other modules depend on. It has zero external dependencies beyond the
Python standard library and Pydantic. Cross-layer contracts and plugin
protocols live in ``quantrix.spi``.
"""

from quantrix.core.dataset import Dataset
from quantrix.core.metadata import MissingDefinition, ValueLabel, VariableMetadata
from quantrix.core.types import MeasureLevel, MissingPattern, VariableType

__all__ = [
    # types
    "VariableType",
    "MeasureLevel",
    "MissingPattern",
    # metadata
    "VariableMetadata",
    "ValueLabel",
    "MissingDefinition",
    # dataset
    "Dataset",
]
