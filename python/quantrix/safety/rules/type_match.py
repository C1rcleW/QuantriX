"""Type match rule — checks variable type × method compatibility.

This is the most fundamental safety check. Every statistical method
requires specific variable types. This rule catches type mismatches
before any computation happens.
"""

from __future__ import annotations

from quantrix.core.dataset import Dataset
from quantrix.core.metadata import VariableMetadata
from quantrix.safety.engine import SafetyRule
from quantrix.spi import SafetyWarning, get_descriptor


class TypeMatchRule(SafetyRule):
    rule_name = "type_match"
    rule_description = "Checks that variable types are compatible with the selected method."

    def check(
        self,
        method_name: str,
        dv: VariableMetadata | None,
        ivs: list[VariableMetadata],
        dataset: Dataset,
    ) -> list[SafetyWarning]:
        warnings: list[SafetyWarning] = []

        descriptor = get_descriptor(method_name)
        if descriptor is None:
            # Unknown method → skip (the analysis service reports it separately)
            return []
        allowed_dv: set[str] | None = set(descriptor.dv_types) or None
        allowed_iv: set[str] | None = (
            set(descriptor.iv_types) or None if descriptor.requires_iv else None
        )

        # Check dependent variable
        if dv is not None and allowed_dv is not None and dv.variable_type.value not in allowed_dv:
            warnings.append(
                SafetyWarning(
                    rule_name=self.rule_name,
                    severity="error",
                    message=(
                        f"Method '{method_name}' requires a dependent variable "
                        f"of type {sorted(allowed_dv)}, but '{dv.name}' is "
                        f"'{dv.variable_type.value}'."
                    ),
                    suggestion=(
                        f"Consider using a method compatible with "
                        f"'{dv.variable_type.value}' variables, or "
                        "transforming the variable."
                    ),
                    variable_names=[dv.name],
                )
            )

        # Check independent variables
        if ivs and allowed_iv is not None:
            for iv in ivs:
                if iv.variable_type.value not in allowed_iv:
                    warnings.append(
                        SafetyWarning(
                            rule_name=self.rule_name,
                            severity="error",
                            message=(
                                f"Method '{method_name}' expects independent variables "
                                f"of type {sorted(allowed_iv)}, but '{iv.name}' is "
                                f"'{iv.variable_type.value}'."
                            ),
                            suggestion=f"Consider reclassifying '{iv.name}' or choosing a different method.",
                            variable_names=[iv.name],
                        )
                    )

        # Special case: binary logistic requires exactly 2 categories in DV
        if method_name == "binary_logistic" and dv is not None and dv.n_unique is not None and dv.n_unique != 2:
            warnings.append(
                SafetyWarning(
                    rule_name=self.rule_name,
                    severity="error",
                    message=(
                        f"Binary logistic regression requires exactly 2 categories "
                        f"in the dependent variable, but '{dv.name}' has "
                        f"{dv.n_unique} unique values."
                    ),
                    suggestion="Recode the dependent variable to exactly 2 categories.",
                    variable_names=[dv.name],
                )
            )

        return warnings
