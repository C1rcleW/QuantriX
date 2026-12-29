"""Base class for all statistical methods.

Every stat method inherits from BaseStatMethod and implements execute().
The base class handles common patterns: data extraction, null handling,
and result formatting.
"""

from __future__ import annotations

import polars as pl

from quantrix.core.dataset import Dataset
from quantrix.core.metadata import VariableMetadata
from quantrix.spi import AnalysisResult


class BaseStatMethod:
    """Base for all statistical methods."""

    method_name: str = "base"
    method_family: str = "base"

    def execute(
        self,
        dataset: Dataset,
        dv: VariableMetadata | None,
        ivs: list[VariableMetadata] | None = None,
        **params: object,
    ) -> AnalysisResult:
        raise NotImplementedError

    def _get_column(self, dataset: Dataset, var: VariableMetadata) -> pl.Series:
        """Extract a valid column, dropping nulls for the variable."""
        if dataset.data is None or var.name not in dataset.data.columns:
            raise ValueError(f"Variable '{var.name}' not found in dataset")
        col = dataset.data[var.name]
        return col

    def _get_valid(self, dataset: Dataset, var: VariableMetadata) -> pl.Series:
        """Get valid (non-null) values for a variable."""
        return self._get_column(dataset, var).drop_nulls()

    @staticmethod
    def _format_p(p_value: float, alpha: float = 0.05) -> str:
        """Format p-value for display."""
        if p_value < 0.001:
            return "p < .001"
        return f"p = {p_value:.3f}"

    @staticmethod
    def _is_significant(p_value: float, alpha: float = 0.05) -> bool:
        return p_value < alpha

    @staticmethod
    def _cohens_d(mean1: float, mean2: float, sd1: float, sd2: float, n1: int, n2: int) -> float:
        """Cohen's d for independent groups with pooled SD."""
        if n1 + n2 - 2 <= 0:
            return 0.0
        pooled_sd = float((((n1 - 1) * sd1**2 + (n2 - 1) * sd2**2) / (n1 + n2 - 2)) ** 0.5)
        if pooled_sd == 0:
            return 0.0
        return float(abs(mean1 - mean2) / pooled_sd)

    @staticmethod
    def _markdown_table(columns: list[str], rows: list[list[object]]) -> str:
        """Render a simple GitHub-flavoured markdown table."""
        header = "| " + " | ".join(str(c) for c in columns) + " |"
        divider = "|" + "|".join("---" for _ in columns) + "|"
        body = ["| " + " | ".join(str(cell) for cell in row) + " |" for row in rows]
        return "\n".join([header, divider, *body])

    @staticmethod
    def _cohens_d_interpretation(d: float) -> str:
        d_abs = abs(d)
        if d_abs < 0.2:
            return "negligible"
        elif d_abs < 0.5:
            return "small"
        elif d_abs < 0.8:
            return "medium"
        else:
            return "large"
