"""Plugin protocol definitions.

Every extension point in Quantrix is defined as a Protocol, not an ABC.
This allows third-party packages to implement plugins without depending
on Quantrix internals — they only need to match the structural contract.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from quantrix.core.dataset import Dataset
from quantrix.core.metadata import VariableMetadata
from quantrix.spi.result import AnalysisResult
from quantrix.spi.safety import SafetyWarning


@runtime_checkable
class ReaderProtocol(Protocol):
    """Read a data file and produce a Dataset."""

    format_name: str
    format_extensions: list[str]

    def read(self, path: str) -> Dataset:
        """Read a file and return a Dataset with metadata."""
        ...


@runtime_checkable
class WriterProtocol(Protocol):
    """Write a Dataset to a file format."""

    format_name: str
    format_extensions: list[str]

    def write(self, dataset: Dataset, path: str) -> None:
        """Write dataset to the given path."""
        ...


@runtime_checkable
class StatMethodProtocol(Protocol):
    """A statistical analysis method."""

    method_name: str
    method_family: str  # "descriptive", "comparison", "correlation", "regression"

    def execute(
        self,
        dataset: Dataset,
        dv: VariableMetadata | None,
        ivs: list[VariableMetadata] | None = None,
        **params: object,
    ) -> AnalysisResult:
        """Run the analysis and return a structured result."""
        ...


@runtime_checkable
class SafetyRuleProtocol(Protocol):
    """A single statistical assumption check."""

    rule_name: str
    rule_description: str

    def check(
        self,
        method_name: str,
        dv: VariableMetadata | None,
        ivs: list[VariableMetadata],
        dataset: Dataset,
    ) -> list[SafetyWarning]:
        """Check the assumption. Returns empty list if passed."""
        ...
