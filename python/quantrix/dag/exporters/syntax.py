"""SPSS Syntax exporter."""

from __future__ import annotations

from collections.abc import Mapping

from quantrix.dag.exporters.common import (
    analysis_params,
    group_values,
    load_source,
    spss_value_token,
)
from quantrix.dag.graph import AnalysisDAG, NodeKind
from quantrix.spi import ExportHandler, get_export_handler, register_export_handler


def _h_ttest(dv: str, ivs: list[str], params: Mapping[str, object]) -> list[str]:
    iv = ivs[0]
    values = group_values(params)
    if len(values) == 2:
        tokens = " ".join(spss_value_token(v) for v in values)
        return [f"T-TEST GROUPS={iv}({tokens}) /VARIABLES={dv}."]
    return [
        f"* independent_ttest: group values for {iv} were not recorded; "
        f"run T-TEST GROUPS={iv}(<value1> <value2>) /VARIABLES={dv}."
    ]


def _h_anova(dv: str, ivs: list[str], params: Mapping[str, object]) -> list[str]:
    return [f"ONEWAY {dv} BY {ivs[0]} /STATISTICS DESCRIPTIVES."]


def _h_chi_square(dv: str, ivs: list[str], params: Mapping[str, object]) -> list[str]:
    return [f"CROSSTABS /TABLES={ivs[0]} BY {dv} /STATISTICS=CHISQ."]


def _h_pearson(dv: str, ivs: list[str], params: Mapping[str, object]) -> list[str]:
    return [f"CORRELATIONS /VARIABLES={dv} {ivs[0]}."]


def _h_regression(dv: str, ivs: list[str], params: Mapping[str, object]) -> list[str]:
    return [f"REGRESSION /DEPENDENT={dv} /METHOD=ENTER {' '.join(ivs)} /MISSING=LISTWISE."]


def _h_descriptives(dv: str, ivs: list[str], params: Mapping[str, object]) -> list[str]:
    return [f"DESCRIPTIVES VARIABLES={dv} /STATISTICS=MEAN STDDEV MIN MAX."]


def _h_frequencies(dv: str, ivs: list[str], params: Mapping[str, object]) -> list[str]:
    return [f"FREQUENCIES VARIABLES={dv} /ORDER=ANALYSIS."]


_SPSS_HANDLERS: dict[str, ExportHandler] = {
    "independent_ttest": _h_ttest,
    "oneway_anova": _h_anova,
    "chi_square": _h_chi_square,
    "pearson_correlation": _h_pearson,
    "linear_regression": _h_regression,
    "descriptive_statistics": _h_descriptives,
    "descriptives": _h_descriptives,
    "frequency_analysis": _h_frequencies,
    "frequencies": _h_frequencies,
}
for _method, _handler in _SPSS_HANDLERS.items():
    register_export_handler("syntax", _method, _handler)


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
            m = node.method
            handler = get_export_handler("syntax", m)
            if handler is None:
                lines.append(f"* {m}: not supported by this exporter.")
            else:
                lines += handler(dv, ivs, params)
            lines.append("")
    return "\n".join(lines)
