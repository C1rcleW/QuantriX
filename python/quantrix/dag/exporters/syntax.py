"""SPSS Syntax exporter."""

from __future__ import annotations

from quantrix.dag.exporters.common import (
    analysis_params,
    group_values,
    load_source,
    spss_value_token,
)
from quantrix.dag.graph import AnalysisDAG, NodeKind


def export_syntax(dag: AnalysisDAG, dataset_name: str = "data") -> str:
    source_path, source_format = load_source(dag, dataset_name)
    lines = ["* SPSS Syntax - Quantrix."]
    if source_format in ("sav", "zsav"):
        lines.append(f"GET FILE='{source_path}'.")
    else:
        lines.append(
            f"* Load data: import {source_path} into SPSS (File > Import Data), "
            "then run this syntax on the active dataset."
        )
    lines.append("")

    for node in dag.topological_order():
        if node.kind == NodeKind.IMPORT:
            lines.append(f"* Import: {node.description}")
        elif node.kind == NodeKind.ANALYSIS:
            params = dict(node.parameters)
            dv, ivs = analysis_params(params)
            iv = ivs[0]
            m = node.method

            if m == "independent_ttest":
                values = group_values(params)
                if len(values) == 2:
                    tokens = " ".join(spss_value_token(v) for v in values)
                    lines.append(f"T-TEST GROUPS={iv}({tokens}) /VARIABLES={dv}.")
                else:
                    lines.append(
                        f"* {m}: group values for {iv} were not recorded; "
                        f"run T-TEST GROUPS={iv}(<value1> <value2>) /VARIABLES={dv}."
                    )
            elif m == "oneway_anova":
                lines.append(f"ONEWAY {dv} BY {iv} /STATISTICS DESCRIPTIVES.")
            elif m == "chi_square":
                lines.append(f"CROSSTABS /TABLES={iv} BY {dv} /STATISTICS=CHISQ.")
            elif m == "pearson_correlation":
                lines.append(f"CORRELATIONS /VARIABLES={dv} {iv}.")
            elif m == "linear_regression":
                lines.append(
                    f"REGRESSION /DEPENDENT={dv} /METHOD=ENTER {' '.join(ivs)} /MISSING=LISTWISE."
                )
            elif m in ("descriptive_statistics", "descriptives"):
                lines.append(f"DESCRIPTIVES VARIABLES={dv} /STATISTICS=MEAN STDDEV MIN MAX.")
            elif m in ("frequency_analysis", "frequencies"):
                lines.append(f"FREQUENCIES VARIABLES={dv} /ORDER=ANALYSIS.")
            else:
                lines.append(f"* {m}: not supported by this exporter.")
            lines.append("")
    return "\n".join(lines)
