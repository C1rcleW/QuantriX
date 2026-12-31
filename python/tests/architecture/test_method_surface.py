"""Guardrail: every registered method has a complete built-in surface."""

from __future__ import annotations

from quantrix.interpreter.template_registry import get as get_template
from quantrix.spi import get_catalog, get_export_handler
from quantrix.stats.registry import get_registry
from tests.golden.data import METHOD_CASES


def test_registered_methods_have_template_type_rules_and_golden_cases() -> None:
    registry = get_registry()
    catalog = get_catalog()

    missing_templates = sorted(name for name in registry if get_template(name) is None)
    missing_descriptors = sorted(name for name in registry if catalog.get(name) is None)
    missing_dv_types = sorted(
        name
        for name in registry
        if catalog.get(name) is not None and not catalog.get(name).dv_types  # type: ignore[union-attr]
    )
    missing_iv_rules = sorted(
        name
        for name in registry
        if catalog.get(name) is not None
        and catalog.get(name).requires_iv  # type: ignore[union-attr]
        and not catalog.get(name).iv_types  # type: ignore[union-attr]
    )
    missing_export_declaration = sorted(
        name for name in registry if get_export_handler("python", name) is None
    )
    missing_golden_cases = sorted(set(registry) - {case.method for case in METHOD_CASES})

    assert not missing_templates, f"Missing templates: {missing_templates}"
    assert not missing_descriptors, f"Missing descriptors: {missing_descriptors}"
    assert not missing_dv_types, f"Descriptors without dv_types: {missing_dv_types}"
    assert not missing_iv_rules, f"Descriptors requiring IV without iv_types: {missing_iv_rules}"
    assert not missing_export_declaration, (
        f"Missing python export handler: {missing_export_declaration}"
    )
    assert not missing_golden_cases, f"Missing golden cases: {missing_golden_cases}"


def test_registered_method_metadata_is_consistent() -> None:
    registry = get_registry()
    catalog = get_catalog()
    for name, method in registry.items():
        assert method.method_name == name
        assert method.method_family
        descriptor = catalog.get(name)
        assert descriptor is not None
        assert descriptor.name == name
        assert descriptor.family == method.method_family


def test_registered_methods_have_catalog_descriptors() -> None:
    registry = get_registry()
    catalog = get_catalog()
    descriptors = {descriptor.name: descriptor for descriptor in catalog.descriptors()}
    assert set(descriptors) == set(registry) == set(catalog.names())
    for name, method in registry.items():
        assert descriptors[name].family == method.method_family
        assert catalog.get(name) == descriptors[name]
        assert name in catalog
