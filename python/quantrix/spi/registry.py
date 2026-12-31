"""Capability registries shared by built-ins and third-party plugins.

Every capability (method, template, safety rule, reader, exporter) registers
through these functions. Built-ins call the same functions at import time,
so plugins and built-ins follow one registration path.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from typing import Any

from quantrix.spi.protocols import ReaderProtocol, SafetyRuleProtocol

ExportHandler = Callable[[str, list[str], Mapping[str, object]], list[str]]
Exporter = Callable[[Any, str], str]

_templates: dict[str, str] = {}
_template_aliases: dict[str, str] = {}
_safety_rules: dict[str, SafetyRuleProtocol] = {}
_readers: dict[str, ReaderProtocol] = {}
_exporters: dict[str, Exporter] = {}
_export_handlers: dict[tuple[str, str], ExportHandler] = {}


# ── Interpretation templates ───────────────────────────────────────────


def register_template(method_name: str, template: str) -> None:
    _templates[method_name] = template


def register_template_alias(alias: str, target: str) -> None:
    _template_aliases[alias] = target


def get_template(method_name: str) -> str | None:
    if method_name in _templates:
        return _templates[method_name]
    target = _template_aliases.get(method_name)
    if target is not None:
        return _templates.get(target)
    return None


# ── Safety rules ───────────────────────────────────────────────────────


def register_safety_rule(rule: SafetyRuleProtocol) -> None:
    _safety_rules[rule.rule_name] = rule


def get_safety_rules() -> list[SafetyRuleProtocol]:
    return list(_safety_rules.values())


# ── Readers ────────────────────────────────────────────────────────────


def register_reader(extensions: Iterable[str], reader: ReaderProtocol) -> None:
    for extension in extensions:
        _readers[extension.lower()] = reader


def get_reader(extension: str) -> ReaderProtocol | None:
    return _readers.get(extension.lower())


# ── Exporters ──────────────────────────────────────────────────────────


def register_exporter(language: str, exporter: Exporter) -> None:
    _exporters[language.lower()] = exporter


def get_exporter(language: str) -> Exporter | None:
    return _exporters.get(language.lower())


def get_export_languages() -> list[str]:
    return list(_exporters)


def register_export_handler(
    language: str, method_name: str, handler: ExportHandler
) -> None:
    _export_handlers[(language.lower(), method_name)] = handler


def get_export_handler(language: str, method_name: str) -> ExportHandler | None:
    return _export_handlers.get((language.lower(), method_name))


def get_export_handlers() -> dict[tuple[str, str], ExportHandler]:
    return dict(_export_handlers)
