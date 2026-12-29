"""Method catalog contracts and registration hook.

The catalog describes which statistical methods are available without
importing their implementations. Capability packages publish their catalog
on import; consumers (planner, API) only depend on this module.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class MethodDescriptor:
    """Metadata describing one registered statistical method."""

    name: str
    family: str


@dataclass(frozen=True)
class MethodCatalog:
    """Immutable descriptor catalog (implements ``CatalogProtocol``)."""

    _descriptors: tuple[MethodDescriptor, ...]

    def __init__(self, descriptors: Iterable[MethodDescriptor]) -> None:
        object.__setattr__(self, "_descriptors", tuple(descriptors))

    def names(self) -> list[str]:
        return [descriptor.name for descriptor in self._descriptors]

    def descriptors(self) -> list[MethodDescriptor]:
        return list(self._descriptors)

    def get(self, name: str) -> MethodDescriptor | None:
        for descriptor in self._descriptors:
            if descriptor.name == name:
                return descriptor
        return None

    def __contains__(self, name: object) -> bool:
        return isinstance(name, str) and self.get(name) is not None


_catalog: MethodCatalog | None = None


def set_catalog(catalog: MethodCatalog) -> None:
    """Register the active method catalog (called by the stats package)."""
    global _catalog
    _catalog = catalog


def get_catalog() -> MethodCatalog:
    """Return the active method catalog.

    Raises RuntimeError if no capability package has registered a catalog yet.
    """
    if _catalog is None:
        raise RuntimeError(
            "No method catalog registered. Import quantrix.stats.registry "
            "or call quantrix.spi.set_catalog() first."
        )
    return _catalog


def reset_catalog() -> None:
    global _catalog
    _catalog = None


class CatalogProtocol(Protocol):
    """Structural contract for method catalogs."""

    def names(self) -> list[str]: ...

    def descriptors(self) -> list[MethodDescriptor]: ...

    def get(self, name: str) -> MethodDescriptor | None: ...
