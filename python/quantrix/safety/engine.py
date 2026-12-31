"""Statistical Safety Net — engine and rule base.

The SafetyNet runs all registered safety rules against a proposed analysis
and collects warnings. Rules are deterministic — no LLM involvement.

Contract types (SafetyWarning, SafetyReport) live in ``quantrix.spi.safety``.
"""

from __future__ import annotations

import logging

from quantrix.core.dataset import Dataset
from quantrix.core.metadata import VariableMetadata
from quantrix.spi import SafetyReport, SafetyRuleProtocol, SafetyWarning, get_safety_rules

logger = logging.getLogger(__name__)


class SafetyRule:
    """Base class for safety rules.

    Each rule implements check() and returns a list of SafetyWarning.
    Empty list means the check passed.
    """

    rule_name: str = "base"
    rule_description: str = ""

    def check(
        self,
        method_name: str,
        dv: VariableMetadata | None,
        ivs: list[VariableMetadata],
        dataset: Dataset,
    ) -> list[SafetyWarning]:
        raise NotImplementedError


class SafetyNet:
    """Runs all safety rules and produces a SafetyReport."""

    def __init__(self) -> None:
        self.rules: list[SafetyRuleProtocol] = []

    def register(self, rule: SafetyRuleProtocol) -> None:
        self.rules.append(rule)

    def check(
        self,
        method_name: str,
        dv: VariableMetadata | None,
        ivs: list[VariableMetadata],
        dataset: Dataset,
    ) -> SafetyReport:
        report = SafetyReport(method_name=method_name)

        for rule in self.rules:
            try:
                results = rule.check(method_name, dv, ivs, dataset)
                for w in results:
                    if w.severity == "error":
                        report.errors.append(w)
                    elif w.severity == "warning":
                        report.warnings.append(w)
                    else:
                        report.passed.append(w)
            except Exception:
                logger.exception("Safety rule %s failed", rule.rule_name)
                report.errors.append(
                    SafetyWarning(
                        rule_name=rule.rule_name,
                        severity="error",
                        message=(
                            f"Safety rule '{rule.rule_name}' could not evaluate this "
                            "analysis; analysis is blocked until the check succeeds."
                        ),
                    )
                )

        return report


def create_default_safety_net() -> SafetyNet:
    """Build a SafetyNet with all registered rules (built-in and plugin)."""
    from quantrix.safety.rules import register_builtin_rules

    register_builtin_rules()
    net = SafetyNet()
    for rule in get_safety_rules():
        net.register(rule)
    return net
