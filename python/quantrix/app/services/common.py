"""Shared helpers for services."""

from __future__ import annotations

from quantrix.app.errors import VariableNotFound
from quantrix.core.dataset import Dataset
from quantrix.core.metadata import VariableMetadata


def resolve_variables(
    dataset: Dataset,
    dependent: str | None,
    independents: list[str],
) -> tuple[VariableMetadata | None, list[VariableMetadata]]:
    """Resolve requested variable names or raise VariableNotFound."""
    try:
        dv = dataset.get_variable(dependent) if dependent else None
        ivs = [dataset.get_variable(name) for name in independents]
    except KeyError as exc:
        raise VariableNotFound(str(exc)) from exc
    return dv, ivs
