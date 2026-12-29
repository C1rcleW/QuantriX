"""Stage 1 guardrail: cross-layer contracts are defined once, in quantrix.spi."""

from __future__ import annotations

import ast
import importlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "quantrix"

CONTRACTS: dict[str, str] = {
    "AnalysisResult": "quantrix.spi.result",
    "ChartSpec": "quantrix.spi.result",
    "SafetyWarning": "quantrix.spi.safety",
    "SafetyReport": "quantrix.spi.safety",
    "NodeKind": "quantrix.spi.provenance",
    "NodeStatus": "quantrix.spi.provenance",
    "ProvenanceNode": "quantrix.spi.provenance",
    "ProvenanceEdge": "quantrix.spi.provenance",
    "MethodDescriptor": "quantrix.spi.catalog",
    "MethodCatalog": "quantrix.spi.catalog",
    "ReaderProtocol": "quantrix.spi.protocols",
    "WriterProtocol": "quantrix.spi.protocols",
    "StatMethodProtocol": "quantrix.spi.protocols",
    "SafetyRuleProtocol": "quantrix.spi.protocols",
}


def _class_definitions() -> dict[str, list[str]]:
    found: dict[str, list[str]] = {name: [] for name in CONTRACTS}
    for path in ROOT.rglob("*.py"):
        if "__pycache__" in path.parts:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        parts = list(path.relative_to(ROOT).with_suffix("").parts)
        if parts and parts[-1] == "__init__":
            parts.pop()
        module = "quantrix" + ("." + ".".join(parts) if parts else "")
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef) and node.name in CONTRACTS:
                found[node.name].append(module)
    return found


def test_contract_classes_are_defined_once_in_spi() -> None:
    definitions = _class_definitions()
    duplicates: list[str] = []
    misplaced: list[str] = []
    for name, expected in CONTRACTS.items():
        modules = definitions[name]
        if not modules:
            misplaced.append(f"{name}: not defined")
        elif modules != [expected]:
            if expected in modules and len(modules) > 1:
                duplicates.append(f"{name}: {modules}")
            else:
                misplaced.append(f"{name}: {modules} (expected {expected})")
    assert not duplicates, f"Duplicate contract definitions: {duplicates}"
    assert not misplaced, f"Misplaced contract definitions: {misplaced}"


def test_contract_classes_resolve_to_spi_modules() -> None:
    for name, expected in CONTRACTS.items():
        module = importlib.import_module(expected)
        cls = getattr(module, name)
        assert cls.__module__ == expected, f"{name}.__module__ = {cls.__module__}"
