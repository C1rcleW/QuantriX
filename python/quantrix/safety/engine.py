"""Statistical Safety Net — engine and rule base.

The SafetyNet runs all registered safety rules against a proposed analysis
and collects warnings. Rules are deterministic — no LLM involvement.

Contract types (SafetyWarning, SafetyReport) live in ``quantrix.spi.safety``.
"""

from __future__ import annotations

import logging

from quantrix.core.dataset import Dataset
from quantrix.core.metadata import VariableMetadata
from quantrix.spi import SafetyReport, SafetyWarning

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
        self.rules: list[SafetyRule] = []

    def register(self, rule: SafetyRule) -> None:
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
    """Factory: build a SafetyNet with all standard rules registered."""
    from quantrix.safety.rules.homogeneity import HomogeneityRule
    from quantrix.safety.rules.multiple_comparison import MultipleComparisonRule
    from quantrix.safety.rules.normality import NormalityRule
    from quantrix.safety.rules.outliers import OutlierRule
    from quantrix.safety.rules.sample_size import SampleSizeRule
    from quantrix.safety.rules.type_match import TypeMatchRule

    net = SafetyNet()
    net.register(TypeMatchRule())
    net.register(SampleSizeRule())
    net.register(NormalityRule())
    net.register(HomogeneityRule())
    net.register(OutlierRule())
    net.register(MultipleComparisonRule())
    return net
