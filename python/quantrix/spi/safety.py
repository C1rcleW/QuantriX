"""Safety contracts shared between safety rules, routes and interpretation."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class SafetyWarning:
    """A single warning or error raised by a safety rule."""

    rule_name: str
    severity: str  # "error" (blocks), "warning" (advisory), "info"
    message: str
    suggestion: str = ""
    variable_names: list[str] = field(default_factory=list)


@dataclass
class SafetyReport:
    """Aggregated safety check results."""

    method_name: str
    passed: list[SafetyWarning] = field(default_factory=list)  # severity = info
    warnings: list[SafetyWarning] = field(default_factory=list)  # severity = warning
    errors: list[SafetyWarning] = field(default_factory=list)  # severity = error

    @property
    def has_errors(self) -> bool:
        return len(self.errors) > 0

    @property
    def has_warnings(self) -> bool:
        return len(self.warnings) > 0

    @property
    def is_clean(self) -> bool:
        return not self.has_errors and not self.has_warnings

    def to_dict(self) -> dict[str, Any]:
        return {
            "method_name": self.method_name,
            "is_clean": self.is_clean,
            "has_errors": self.has_errors,
            "has_warnings": self.has_warnings,
            "errors": [
                {
                    "rule": w.rule_name,
                    "severity": w.severity,
                    "message": w.message,
                    "suggestion": w.suggestion,
                    "variables": w.variable_names,
                }
                for w in self.errors
            ],
            "warnings": [
                {
                    "rule": w.rule_name,
                    "severity": w.severity,
                    "message": w.message,
                    "suggestion": w.suggestion,
                    "variables": w.variable_names,
                }
                for w in self.warnings
            ],
            "info": [
                {"rule": w.rule_name, "severity": w.severity, "message": w.message}
                for w in self.passed
            ],
        }
