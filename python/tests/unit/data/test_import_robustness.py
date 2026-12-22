"""Regression tests for CSV/SAV import robustness (Stage 0.5)."""

from __future__ import annotations

import polars as pl

from quantrix.data.readers.csv import CsvReader


def _write(tmp_path, name: str, text: str) -> str:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return str(path)


def test_text_after_inference_window_does_not_crash(tmp_path):
    rows = "\n".join(f"{i},1" for i in range(150))
    path = _write(tmp_path, "late_text.csv", "a,b\n" + rows + "\nabc,1\n")
    ds = CsvReader().read(path)
    assert ds.data is not None
    assert ds.data.height == 151
    assert ds.data["a"].dtype == pl.String
    assert ds.variables[0].variable_type.value == "string"


def test_lowercase_null_tokens_become_nulls(tmp_path):
    path = _write(tmp_path, "nulls.csv", "a\n1\n2\nnan\n4\nnull\n6\n")
    ds = CsvReader().read(path)
    assert ds.data is not None
    col = ds.data["a"]
    assert col.dtype in (pl.Int64, pl.Float64)
    assert col.null_count() == 2
    assert ds.variables[0].variable_type.value == "continuous"


def test_infinity_is_treated_as_missing(tmp_path):
    path = _write(tmp_path, "inf.csv", "x\n1.0\n2.0\ninf\n-inf\n4.0\n")
    ds = CsvReader().read(path)
    assert ds.data is not None
    col = ds.data["x"]
    assert col.null_count() == 2
    assert col.max() == 4.0
