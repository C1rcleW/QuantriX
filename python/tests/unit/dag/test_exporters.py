"""Regression tests for reproducible code exporters (Stage 0.5)."""

from __future__ import annotations

import ast
import contextlib
import io

from quantrix.dag.exporters.python import export_python
from quantrix.dag.exporters.r import export_r
from quantrix.dag.exporters.syntax import export_syntax
from quantrix.dag.graph import AnalysisDAG, NodeKind, ProvenanceNode
from tests.golden.data import make_dataset


def _dag(
    method: str,
    params: dict,
    *,
    path: str = "golden.csv",
    fmt: str = "csv",
) -> AnalysisDAG:
    dag = AnalysisDAG()
    dag.add_node(
        ProvenanceNode(
            kind=NodeKind.IMPORT,
            label="Import golden",
            method="import",
            parameters={"file": path, "format": fmt},
            description="import",
        )
    )
    dag.add_node(
        ProvenanceNode(
            kind=NodeKind.ANALYSIS,
            label=method,
            method=method,
            parameters=params,
            description=f"Ran {method}",
        )
    )
    return dag


def test_python_export_is_valid_python_and_loads_data():
    code = export_python(
        _dag(
            "independent_ttest",
            {"dv": "y", "ivs": ["g2"], "iv_types": ["nominal"], "group_values": ["A", "B"]},
        )
    )
    ast.parse(code)
    assert "df = pl.read_csv('golden.csv')" in code
    assert "# df = " not in code
    assert "stats.ttest_ind(g1, g2, equal_var=True)" in code


def test_python_export_sav_uses_pyreadstat():
    code = export_python(
        _dag("descriptives", {"dv": "y", "ivs": []}, path="data.sav", fmt="sav")
    )
    ast.parse(code)
    assert "pyreadstat.read_sav('data.sav')" in code
    assert "df = pl.from_pandas(_pdf)" in code
    assert ".csv" not in code


def test_python_export_chi_square_uses_current_polars_api():
    code = export_python(_dag("chi_square", {"dv": "cat", "ivs": ["g"]}))
    ast.parse(code)
    assert "on='cat'" in code
    assert "columns=" not in code
    assert "chi2_contingency(observed, correction=False)" in code
    assert "chi2_contingency(observed, correction=True)" in code


def test_python_export_frequencies_emits_code():
    code = export_python(_dag("frequencies", {"dv": "cat", "ivs": []}))
    ast.parse(code)
    assert "value_counts()" in code
    assert "not supported" not in code


def test_python_export_escapes_quotes_in_names():
    code = export_python(_dag("descriptives", {"dv": "o'hare", "ivs": []}))
    ast.parse(code)
    assert "df[\"o'hare\"]" in code or "df['o\\'hare']" in code


def test_r_export_uses_student_t_and_quoted_names():
    code = export_r(_dag("independent_ttest", {"dv": "y", "ivs": ["g2"]}))
    assert 'readr::read_csv("golden.csv", show_col_types = FALSE)' in code
    assert "var.equal = TRUE" in code
    assert "not supported" not in code


def test_r_export_unsupported_method_is_explicit():
    code = export_r(_dag("frequencies", {"dv": "cat", "ivs": []}))
    assert "not supported by this exporter" in code


def test_r_export_chi_square_matches_uncorrected_primary():
    code = export_r(_dag("chi_square", {"dv": "cat", "ivs": ["g"]}))
    assert "chisq.test(tab, correct = FALSE)" in code
    assert "chisq.test(tab, correct = TRUE)" in code


def test_spss_export_uses_recorded_string_group_values():
    code = export_syntax(
        _dag("independent_ttest", {"dv": "y", "ivs": ["g"], "group_values": ["A", "B"]})
    )
    assert "T-TEST GROUPS=g('A' 'B') /VARIABLES=y." in code


def test_spss_export_uses_recorded_numeric_group_values():
    code = export_syntax(
        _dag("independent_ttest", {"dv": "y", "ivs": ["g"], "group_values": ["1", "2"]})
    )
    assert "T-TEST GROUPS=g(1 2) /VARIABLES=y." in code


def test_spss_export_does_not_invent_group_values():
    code = export_syntax(_dag("independent_ttest", {"dv": "y", "ivs": ["g"]}))
    assert "T-TEST GROUPS=g(1 2)" not in code
    assert "group values" in code


def test_spss_export_does_not_invent_sav_file_for_csv():
    code = export_syntax(_dag("oneway_anova", {"dv": "y", "ivs": ["g"]}))
    assert "GET FILE" not in code
    assert "golden.csv" in code


def test_spss_export_uses_get_file_for_sav():
    code = export_syntax(
        _dag("oneway_anova", {"dv": "y", "ivs": ["g"]}, path="data.sav", fmt="sav")
    )
    assert "GET FILE='data.sav'." in code


def test_python_export_runs_for_all_golden_methods(tmp_path, monkeypatch):
    from tests.golden.test_export_snapshots import _build_dag

    golden = make_dataset()
    assert golden.data is not None
    golden.data.write_csv(tmp_path / "golden.csv")
    monkeypatch.chdir(tmp_path)

    code = export_python(_build_dag(), "golden")
    ast.parse(code)
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        exec(compile(code, "export.py", "exec"), {})
    output = buffer.getvalue()
    assert "t=" in output
    assert "F=" in output
    assert "chi2=" in output
    assert "R-squared" in output or "R²" in output
