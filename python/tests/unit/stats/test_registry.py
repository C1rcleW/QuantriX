"""Tests for error handling in the stats registry."""

from __future__ import annotations

from quantrix.stats import registry


def test_execute_analysis_hides_internal_exception(monkeypatch):
    class Boom:
        method_name = "boom"

        def execute(self, *args, **kwargs):
            raise RuntimeError("secret internal detail")

    monkeypatch.setattr(registry, "get_registry", lambda: {"boom": Boom()})
    result = registry.execute_analysis("boom", None, None, [])
    assert result["errors"] == ["Analysis failed due to an internal error."]
    assert result["internal_error"] is True
    assert "secret" not in result["errors"][0]
