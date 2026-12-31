"""Stage 3 plugin architecture tests.

A sample plugin that only imports ``quantrix.spi`` / ``quantrix.core`` is
loaded through an entry-point group and exercised end-to-end (analysis,
safety typing, interpretation, report and reproducible export).
"""

from __future__ import annotations

import ast
import subprocess
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLUGIN_PATH = ROOT / "tests" / "plugins" / "sample_plugin.py"


def test_sample_plugin_only_imports_spi_and_core() -> None:
    tree = ast.parse(PLUGIN_PATH.read_text(encoding="utf-8"))
    modules: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.append(node.module)
    quantrix_modules = [module for module in modules if module.startswith("quantrix")]
    assert quantrix_modules, "sample plugin should use the public SPI"
    assert all(
        module.startswith(("quantrix.spi", "quantrix.core"))
        for module in quantrix_modules
    ), f"plugin must not import quantrix internals: {quantrix_modules}"


def test_builtin_capabilities_register_through_spi() -> None:
    import quantrix.dag.exporters  # noqa: F401
    import quantrix.interpreter.template_registry  # noqa: F401
    from quantrix.data.readers import register_builtin_readers
    from quantrix.safety.rules import register_builtin_rules
    from quantrix.spi import (
        get_catalog,
        get_export_languages,
        get_reader,
        get_safety_rules,
        get_template,
    )
    from quantrix.stats.registry import get_registry

    get_registry()
    register_builtin_readers()
    register_builtin_rules()

    assert get_catalog().get("independent_ttest") is not None
    assert get_template("independent_ttest") is not None
    assert get_reader(".csv") is not None
    assert {"python", "r", "syntax", "spss"} <= set(get_export_languages())
    rule_names = {rule.rule_name for rule in get_safety_rules()}
    assert {"type_match", "sample_size", "normality"} <= rule_names


def test_entry_point_plugin_runs_end_to_end() -> None:
    script = textwrap.dedent(
        f"""
        import sys

        sys.path.insert(0, {str(ROOT)!r})

        from quantrix.spi import discovery


        class FakeEntryPoint:
            group = "quantrix.methods"
            name = "sample_midpoint"
            value = "tests.plugins.sample_plugin:register"

            def load(self):
                from tests.plugins.sample_plugin import register

                return register


        discovery._all_entry_points = lambda: [FakeEntryPoint()]

        from fastapi.testclient import TestClient

        from quantrix.server.app import create_app

        app = create_app()
        client = TestClient(app)

        imported = client.post(
            "/api/data/import",
            files={{"file": ("plugin.csv", b"x\\n1\\n2\\n3\\n10\\n", "text/csv")}},
        )
        assert imported.status_code == 200, imported.text
        did = imported.json()["dataset_id"]

        executed = client.post(
            "/api/analysis/execute",
            json={{
                "dataset_id": did,
                "method_name": "sample_midpoint",
                "dependent": "x",
                "independents": [],
            }},
        )
        assert executed.status_code == 200, executed.text
        result = executed.json()
        assert result["errors"] == []
        assert abs(result["statistics"]["midpoint"] - 5.5) < 1e-9

        report = client.post(
            "/api/report/generate",
            json={{
                "dataset_id": did,
                "method_name": "sample_midpoint",
                "dependent": "x",
                "independents": [],
            }},
        )
        assert report.status_code == 200, report.text
        assert "Midpoint" in report.json()["markdown"]

        exported = client.post(
            "/api/dag/export",
            json={{"language": "python", "dataset_id": did}},
        )
        assert exported.status_code == 200, exported.text
        assert "drop_nulls().pipe" in exported.json()["code"]
        print("PLUGIN_E2E_OK")
        """
    )
    proc = subprocess.run(
        [sys.executable, "-c", script],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert proc.returncode == 0, proc.stderr
    assert "PLUGIN_E2E_OK" in proc.stdout
