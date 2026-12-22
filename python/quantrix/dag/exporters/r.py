"""R code exporter."""

from __future__ import annotations

from quantrix.dag.exporters.common import (
    analysis_params,
    load_source,
    r_ident,
    r_str,
)
from quantrix.dag.graph import AnalysisDAG, NodeKind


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
            iv = ivs[0]
            dvi, ivi = r_ident(dv), r_ident(iv)
            m = node.method

            if m == "independent_ttest":
                lines.append(f"result <- t.test({dvi} ~ {ivi}, data = df, var.equal = TRUE)")
                lines.append("print(result)")
            elif m == "oneway_anova":
                lines.append(
                    f"result <- aov({dvi} ~ factor({ivi}), data = df, na.action = na.omit)"
                )
                lines.append("print(summary(result))")
            elif m == "pearson_correlation":
                lines.append(
                    f"result <- cor.test(df[[{r_str(dv)}]], df[[{r_str(iv)}]], "
                    "method = 'pearson', use = 'complete.obs')"
                )
                lines.append("print(result)")
            elif m == "chi_square":
                lines += [
                    f"tab <- table(df[[{r_str(iv)}]], df[[{r_str(dv)}]])",
                    "result <- chisq.test(tab, correct = FALSE)",
                    "print(result)",
                    "if (all(dim(tab) == 2)) print(chisq.test(tab, correct = TRUE))",
                ]
            elif m == "linear_regression":
                formula = f"{dvi} ~ " + " + ".join(r_ident(name) for name in ivs)
                lines.append(f"model <- lm({formula}, data = df, na.action = na.omit)")
                lines.append("print(summary(model))")
            else:
                lines.append(f"# {m}: not supported by this exporter")
            lines.append("")
    return "\n".join(lines)
