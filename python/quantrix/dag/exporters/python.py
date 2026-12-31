"""Python code exporter for reproducibility."""

from __future__ import annotations

from collections.abc import Mapping

from quantrix.dag.exporters.common import (
    analysis_params,
    iv_type,
    load_source,
    py_str,
)
from quantrix.dag.graph import AnalysisDAG, NodeKind
from quantrix.spi import ExportHandler, get_export_handler, register_export_handler


def _two_group_lines(dv: str, iv: str) -> list[str]:
    qdv, qiv = py_str(dv), py_str(iv)
    return [
        f"mask = df[{qdv}].is_not_null() & df[{qiv}].is_not_null()",
        f"groups_raw = df.filter(mask)[{qiv}].unique().sort().to_list()",
        "assert len(groups_raw) == 2, 'Need exactly 2 groups'",
        f"g1 = df.filter(mask & (pl.col({qiv}) == groups_raw[0]))[{qdv}].to_numpy()",
        f"g2 = df.filter(mask & (pl.col({qiv}) == groups_raw[1]))[{qdv}].to_numpy()",
    ]


def _group_arrays_lines(dv: str, iv: str) -> list[str]:
    qdv, qiv = py_str(dv), py_str(iv)
    return [
        f"sub = df.filter(pl.col({qdv}).is_not_null() & pl.col({qiv}).is_not_null())",
        f"groups = [g[{qdv}].to_numpy() for _, g in sub.group_by({qiv})]",
    ]


def _regression_lines(params: Mapping[str, object], dv: str, ivs: list[str]) -> list[str]:
    continuous: list[str] = []
    categorical: list[str] = []
    for index, name in enumerate(ivs):
        kind = iv_type(params, index)
        if kind in ("nominal", "string"):
            categorical.append(name)
        else:
            continuous.append(name)
    cols = [dv, *ivs]
    return [
        f"cols = {cols!r}",
        "sub = df.select(cols).drop_nulls()",
        f"y = sub[{py_str(dv)}].to_numpy()",
        f"continuous = {continuous!r}",
        f"categorical = {categorical!r}",
        "exprs = [pl.col(c).cast(pl.Float64).alias(c) for c in continuous]",
        "for c in categorical:",
        "    cats = sub[c].unique().sort().to_list()",
        "    exprs += [(pl.col(c) == k).cast(pl.Float64).alias(f'{c} [{k}]') for k in cats[1:]]",
        "design = sub.select(exprs)",
        "X = sm.add_constant(design.to_numpy())",
        "model = sm.OLS(y, X).fit()",
        "print(model.summary())",
    ]


def _h_ttest(dv: str, ivs: list[str], params: Mapping[str, object]) -> list[str]:
    iv = ivs[0]
    return [
        *_two_group_lines(dv, iv),
        "t, p = stats.ttest_ind(g1, g2, equal_var=True)",
        "print(f't={t:.3f}, p={p:.4f}')",
    ]


def _h_mann_whitney(dv: str, ivs: list[str], params: Mapping[str, object]) -> list[str]:
    iv = ivs[0]
    return [
        *_two_group_lines(dv, iv),
        "u, p = stats.mannwhitneyu(g1, g2, alternative='two-sided')",
        "print(f'U={u:.1f}, p={p:.4f}')",
    ]


def _h_anova(dv: str, ivs: list[str], params: Mapping[str, object]) -> list[str]:
    return [
        *_group_arrays_lines(dv, ivs[0]),
        "f, p = stats.f_oneway(*groups)",
        "print(f'F={f:.3f}, p={p:.4f}')",
    ]


def _h_kruskal(dv: str, ivs: list[str], params: Mapping[str, object]) -> list[str]:
    return [
        *_group_arrays_lines(dv, ivs[0]),
        "h, p = stats.kruskal(*groups)",
        "print(f'H={h:.3f}, p={p:.4f}')",
    ]


def _h_pearson(dv: str, ivs: list[str], params: Mapping[str, object]) -> list[str]:
    qdv, qiv = py_str(dv), py_str(ivs[0])
    return [
        f"pair = df.select([{qdv}, {qiv}]).drop_nulls()",
        f"r, p = stats.pearsonr(pair[{qdv}], pair[{qiv}])",
        "print(f'r={r:.3f}, p={p:.4f}')",
    ]


def _h_spearman(dv: str, ivs: list[str], params: Mapping[str, object]) -> list[str]:
    qdv, qiv = py_str(dv), py_str(ivs[0])
    return [
        f"pair = df.select([{qdv}, {qiv}]).drop_nulls()",
        f"rho, p = stats.spearmanr(pair[{qdv}], pair[{qiv}])",
        "print(f'rho={rho:.3f}, p={p:.4f}')",
    ]


def _h_chi_square(dv: str, ivs: list[str], params: Mapping[str, object]) -> list[str]:
    qdv, qiv = py_str(dv), py_str(ivs[0])
    return [
        f"sub = df.filter(pl.col({qiv}).is_not_null() & pl.col({qdv}).is_not_null())",
        f"ct = sub.group_by([{qiv}, {qdv}]).len().pivot(values='len', index={qiv}, on={qdv}).fill_null(0)",
        "observed = ct.select(ct.columns[1:]).to_numpy()",
        "chi2, p, dof, _ = stats.chi2_contingency(observed, correction=False)",
        "print(f'chi2={chi2:.3f}, df={dof}, p={p:.4f}')",
        "if observed.shape == (2, 2):",
        "    chi2_yates, p_yates, _, _ = stats.chi2_contingency(observed, correction=True)",
        "    print(f'Yates chi2={chi2_yates:.3f}, p={p_yates:.4f}')",
    ]


def _h_regression(dv: str, ivs: list[str], params: Mapping[str, object]) -> list[str]:
    return _regression_lines(params, dv, ivs)


def _h_descriptives(dv: str, ivs: list[str], params: Mapping[str, object]) -> list[str]:
    qdv = py_str(dv)
    return [
        f"col = df[{qdv}].drop_nulls().cast(pl.Float64)",
        "print(f'N={len(col)}, M={col.mean():.2f}, SD={col.std():.2f}')",
    ]


def _h_frequencies(dv: str, ivs: list[str], params: Mapping[str, object]) -> list[str]:
    qdv = py_str(dv)
    return [f"print(df[{qdv}].drop_nulls().value_counts().sort('count', descending=True))"]


def _design_lines(params: Mapping[str, object], dv: str, ivs: list[str]) -> list[str]:
    continuous: list[str] = []
    categorical: list[str] = []
    for index, name in enumerate(ivs):
        kind = iv_type(params, index)
        if kind in ("nominal", "string"):
            categorical.append(name)
        else:
            continuous.append(name)
    cols = [dv, *ivs]
    return [
        f"cols = {cols!r}",
        "sub = df.select(cols).drop_nulls()",
        f"continuous = {continuous!r}",
        f"categorical = {categorical!r}",
        "exprs = [pl.col(c).cast(pl.Float64).alias(c) for c in continuous]",
        "for c in categorical:",
        "    cats = sub[c].unique().sort().to_list()",
        "    exprs += [(pl.col(c) == k).cast(pl.Float64).alias(f'{c} [{k}]') for k in cats[1:]]",
        "design = sub.select(exprs)",
    ]


def _h_welch(dv: str, ivs: list[str], params: Mapping[str, object]) -> list[str]:
    iv = ivs[0]
    return [
        *_two_group_lines(dv, iv),
        "t, p = stats.ttest_ind(g1, g2, equal_var=False)",
        "print(f't={t:.3f}, p={p:.4f}')",
    ]


def _h_paired(dv: str, ivs: list[str], params: Mapping[str, object]) -> list[str]:
    qdv, qiv = py_str(dv), py_str(ivs[0])
    return [
        f"pair = df.select([{qdv}, {qiv}]).drop_nulls()",
        f"t, p = stats.ttest_rel(pair[{qdv}], pair[{qiv}])",
        "print(f't={t:.3f}, p={p:.4f}')",
    ]


def _h_eta_squared(dv: str, ivs: list[str], params: Mapping[str, object]) -> list[str]:
    return [
        *_group_arrays_lines(dv, ivs[0]),
        f"vals = sub[{py_str(dv)}].to_numpy()",
        "grand = vals.mean()",
        "ss_total = ((vals - grand) ** 2).sum()",
        "ss_between = sum(len(g) * (g.mean() - grand) ** 2 for g in groups)",
        "eta2 = ss_between / ss_total",
        "f, p = stats.f_oneway(*groups)",
        "print(f'F={f:.3f}, p={p:.4f}, eta2={eta2:.3f}')",
    ]


def _h_tukey(dv: str, ivs: list[str], params: Mapping[str, object]) -> list[str]:
    qdv, qiv = py_str(dv), py_str(ivs[0])
    return [
        f"sub = df.filter(pl.col({qdv}).is_not_null() & pl.col({qiv}).is_not_null())",
        "from statsmodels.stats.multicomp import pairwise_tukeyhsd",
        f"print(pairwise_tukeyhsd(endog=sub[{qdv}].to_numpy(), groups=sub[{qiv}].to_list()).summary())",
    ]


def _h_crosstab(dv: str, ivs: list[str], params: Mapping[str, object]) -> list[str]:
    qdv, qiv = py_str(dv), py_str(ivs[0])
    return [
        f"sub = df.filter(pl.col({qdv}).is_not_null() & pl.col({qiv}).is_not_null())",
        f"print(sub.group_by([{qiv}, {qdv}]).len().sort([{qiv}, {qdv}]))",
    ]


def _h_binary_logistic(dv: str, ivs: list[str], params: Mapping[str, object]) -> list[str]:
    return [
        *_design_lines(params, dv, ivs),
        "categories = sub[" + py_str(dv) + "].unique().sort().to_list()",
        f"y = (sub[{py_str(dv)}] == categories[1]).cast(pl.Float64).to_numpy()",
        "X = sm.add_constant(design.to_numpy())",
        "model = sm.Logit(y, X).fit(disp=False)",
        "print(model.summary())",
    ]


_PYTHON_HANDLERS: dict[str, ExportHandler] = {
    "independent_ttest": _h_ttest,
    "mann_whitney": _h_mann_whitney,
    "oneway_anova": _h_anova,
    "kruskal_wallis": _h_kruskal,
    "pearson_correlation": _h_pearson,
    "spearman_correlation": _h_spearman,
    "chi_square": _h_chi_square,
    "linear_regression": _h_regression,
    "descriptive_statistics": _h_descriptives,
    "descriptives": _h_descriptives,
    "frequency_analysis": _h_frequencies,
    "frequencies": _h_frequencies,
    "welch_ttest": _h_welch,
    "paired_ttest": _h_paired,
    "eta_squared": _h_eta_squared,
    "tukey_hsd": _h_tukey,
    "crosstab": _h_crosstab,
    "binary_logistic": _h_binary_logistic,
}
for _method, _handler in _PYTHON_HANDLERS.items():
    register_export_handler("python", _method, _handler)


def export_python(dag: AnalysisDAG, dataset_name: str = "data") -> str:
    source_path, source_format = load_source(dag, dataset_name)
    lines = [
        '"""Reproducible analysis script generated by Quantrix."""',
        "",
        "import polars as pl",
        "from scipy import stats",
        "import statsmodels.api as sm",
        "",
    ]
    if source_format == "sav":
        lines += [
            "import pyreadstat",
            "",
            f"# Load data: {source_path}",
            f"_pdf, _ = pyreadstat.read_sav({py_str(source_path)})",
            "df = pl.from_pandas(_pdf)",
            "",
        ]
    else:
        lines += [
            f"# Load data: {source_path}",
            f"df = pl.read_csv({py_str(source_path)})",
            "",
        ]

    for node in dag.topological_order():
        if node.kind == NodeKind.IMPORT:
            lines.append(f"# Import: {node.description}")
        elif node.kind == NodeKind.ANALYSIS:
            lines.append(f"# {node.label}")
            params = dict(node.parameters)
            dv, ivs = analysis_params(params)
            m = node.method
            handler = get_export_handler("python", m)
            if handler is None:
                lines.append(f"# {m}: not supported by this exporter")
            else:
                lines += handler(dv, ivs, params)
            lines.append("")

    return "\n".join(lines)
