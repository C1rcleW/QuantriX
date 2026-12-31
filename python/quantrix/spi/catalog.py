"""Method descriptor catalog and registration.

The registry stores ``(MethodDescriptor, method)`` pairs. Built-in methods
and third-party plugins both register through :func:`register_method`; the
catalog exposes descriptors without importing implementations.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Protocol

from quantrix.spi.protocols import StatMethodProtocol


@dataclass(frozen=True)
class MethodDescriptor:
    """Metadata describing one registered statistical method."""

    name: str
    family: str
    display_name: str = ""
    dv_types: tuple[str, ...] = ()
    iv_types: tuple[str, ...] = ()
    requires_iv: bool = True

    def __post_init__(self) -> None:
        object.__setattr__(self, "dv_types", tuple(self.dv_types))
        object.__setattr__(self, "iv_types", tuple(self.iv_types))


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


class CatalogProtocol(Protocol):
    """Structural contract for method catalogs."""

    def names(self) -> list[str]: ...

    def descriptors(self) -> list[MethodDescriptor]: ...

    def get(self, name: str) -> MethodDescriptor | None: ...


_entries: dict[str, tuple[MethodDescriptor, StatMethodProtocol]] = {}


def register_method(descriptor: MethodDescriptor, method: StatMethodProtocol) -> None:
    """Register a statistical method under its descriptor name."""
    if descriptor.name != method.method_name:
        raise ValueError(
            f"Descriptor name '{descriptor.name}' does not match method name "
            f"'{method.method_name}'"
        )
    _entries[descriptor.name] = (descriptor, method)


def get_method(name: str) -> StatMethodProtocol | None:
    entry = _entries.get(name)
    return entry[1] if entry is not None else None


def get_methods() -> dict[str, StatMethodProtocol]:
    return {name: entry[1] for name, entry in _entries.items()}


def get_descriptor(name: str) -> MethodDescriptor | None:
    entry = _entries.get(name)
    return entry[0] if entry is not None else None


def get_catalog() -> MethodCatalog:
    """Return the catalog of all currently registered methods."""
    return MethodCatalog(entry[0] for entry in _entries.values())


def clear_methods() -> None:
    """Remove all registered methods (used by isolated tests)."""
    _entries.clear()
