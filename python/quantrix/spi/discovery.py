"""Entry-point plugin discovery.

Each supported entry-point group has the same contract: the entry point
resolves to a zero-argument callable that registers capabilities through
``quantrix.spi`` (e.g. ``register_method``, ``register_template``,
``register_safety_rule``, ``register_reader``, ``register_export_handler``).

Supported groups:
    quantrix.methods, quantrix.safety_rules, quantrix.templates,
    quantrix.readers, quantrix.exporters
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

ENTRY_POINT_GROUPS = (
    "quantrix.methods",
    "quantrix.safety_rules",
    "quantrix.templates",
    "quantrix.readers",
    "quantrix.exporters",
)

_loaded: set[str] = set()


def _all_entry_points() -> list[Any]:
    from importlib import metadata

    entry_points = metadata.entry_points()
    selected: list[Any] = []
    for group in ENTRY_POINT_GROUPS:
        selected.extend(entry_points.select(group=group))
    return selected


def load_entry_point_plugins(*, force: bool = False) -> list[str]:
    """Load third-party plugins registered via entry points.

    Returns the list of entry point keys that were loaded in this call.
    """
    loaded: list[str] = []
    for entry_point in _all_entry_points():
        key = f"{entry_point.group}:{entry_point.name}:{entry_point.value}"
        if not force and key in _loaded:
            continue
        try:
            target = entry_point.load()
            if not callable(target):
                logger.warning("Plugin entry point %s is not callable", key)
                continue
            target()
        except Exception:
            logger.exception("Failed to load plugin entry point %s", key)
            continue
        _loaded.add(key)
        loaded.append(key)
    return loaded


def reset_loaded_plugins() -> None:
    _loaded.clear()
