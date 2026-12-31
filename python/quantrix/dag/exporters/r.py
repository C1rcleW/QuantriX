"""R code exporter."""

from __future__ import annotations

from collections.abc import Mapping

from quantrix.dag.exporters.common import (
    analysis_params,
    load_source,
    r_ident,
    r_str,
)
from quantrix.dag.graph import AnalysisDAG, NodeKind
from quantrix.spi import ExportHandler, get_export_handler, register_export_handler


def _h_ttest(dv: str, ivs: list[str], params: Mapping[str, object]) -> list[str]:
    return [
        f"result <- t.test({r_ident(dv)} ~ {r_ident(ivs[0])}, data = df, var.equal = TRUE)",
        "print(result)",
    ]


def _h_anova(dv: str, ivs: list[str], params: Mapping[str, object]) -> list[str]:
    return [
        f"result <- aov({r_ident(dv)} ~ factor({r_ident(ivs[0])}), data = df, na.action = na.omit)",
        "print(summary(result))",
    ]


def _h_pearson(dv: str, ivs: list[str], params: Mapping[str, object]) -> list[str]:
    return [
        f"result <- cor.test(df[[{r_str(dv)}]], df[[{r_str(ivs[0])}]], "
        "method = 'pearson', use = 'complete.obs')",
        "print(result)",
    ]


def _h_chi_square(dv: str, ivs: list[str], params: Mapping[str, object]) -> list[str]:
    return [
        f"tab <- table(df[[{r_str(ivs[0])}]], df[[{r_str(dv)}]])",
        "result <- chisq.test(tab, correct = FALSE)",
        "print(result)",
        "if (all(dim(tab) == 2)) print(chisq.test(tab, correct = TRUE))",
    ]


def _h_regression(dv: str, ivs: list[str], params: Mapping[str, object]) -> list[str]:
    formula = f"{r_ident(dv)} ~ " + " + ".join(r_ident(name) for name in ivs)
    return [
        f"model <- lm({formula}, data = df, na.action = na.omit)",
        "print(summary(model))",
    ]


_R_HANDLERS: dict[str, ExportHandler] = {
    "independent_ttest": _h_ttest,
    "oneway_anova": _h_anova,
    "pearson_correlation": _h_pearson,
    "chi_square": _h_chi_square,
    "linear_regression": _h_regression,
}
for _method, _handler in _R_HANDLERS.items():
    register_export_handler("r", _method, _handler)


def export_r(dag: AnalysisDAG, dataset_name: str = "data") -> str:
    source_path, source_format = load_source(dag, dataset_name)
    lines = ["# Reproducible R script - Quantrix", ""]
    if source_format == "sav":
        lines += [f"df <- haven::read_sav({r_str(source_path)})", ""]
    else:
        lines += [
            f"df <- readr::read_csv({r_str(source_path)}, show_col_types = FALSE)",
            "",
        ]

    for node in dag.topological_order():
        if node.kind == NodeKind.IMPORT:
            lines.append(f"# Import: {node.description}")
        elif node.kind == NodeKind.ANALYSIS:
            params = dict(node.parameters)
            dv, ivs = analysis_params(params)
            m = node.method
            handler = get_export_handler("r", m)
            if handler is None:
                lines.append(f"# {m}: not supported by this exporter")
            else:
                lines += handler(dv, ivs, params)
            lines.append("")
    return "\n".join(lines)
