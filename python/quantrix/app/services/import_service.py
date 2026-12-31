"""Data import service: parsing, inference and session registration."""

from __future__ import annotations

import logging
import tempfile
from pathlib import Path
from typing import Any

from quantrix.app.errors import ImportFailed, UnsupportedFormat
from quantrix.app.state import SessionState
from quantrix.data.inference.missing_detector import MissingDetector
from quantrix.data.inference.type_detector import TypeDetector
from quantrix.data.readers.csv import CsvReader
from quantrix.data.readers.sav import SpssReader

logger = logging.getLogger(__name__)

READERS: dict[str, SpssReader | CsvReader] = {
    ".sav": SpssReader(),
    ".zsav": SpssReader(),
    ".csv": CsvReader(),
    ".tsv": CsvReader(),
    ".txt": CsvReader(),
}


def import_upload(session: SessionState, filename: str, content: bytes) -> dict[str, Any]:
    """Parse an uploaded file, run inference, register it and record provenance."""
    suffix = Path(filename).suffix.lower()
    reader = READERS.get(suffix)
    if reader is None:
        raise UnsupportedFormat(f"Unsupported format: {suffix}")

    original_name = Path(filename).stem
    with tempfile.NamedTemporaryFile(
        prefix=f"{original_name}_", suffix=suffix, delete=False
    ) as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    try:
        dataset = reader.read(tmp_path)
        dataset.name = original_name
    except Exception:
        logger.exception("Failed to parse uploaded %s file", suffix)
        raise ImportFailed(
            "Failed to parse the uploaded file. Check the file format and contents."
        ) from None
    finally:
        Path(tmp_path).unlink(missing_ok=True)

    if dataset.data is not None:
        TypeDetector().refine(dataset.variables, dataset.data)
        MissingDetector().analyze(dataset.variables, dataset.data)

    dataset_id = session.register_dataset(dataset)
    node_id = session.tracker.record_import(dataset, filename)
    session.set_import_node(dataset_id, node_id)

    return {
        "dataset_id": dataset_id,
        "name": dataset.name,
        "source_format": dataset.source_format,
        "n_rows": dataset.n_rows,
        "n_columns": dataset.n_columns,
        "variables": [
            {
                "name": v.name,
                "label": v.label,
                "display_name": v.display_name,
                "variable_type": v.variable_type.value,
                "n_valid": v.n_valid,
                "missing_count": v.missing_count,
                "missing_percentage": round(v.missing_percentage, 1),
                "n_unique": v.n_unique,
            }
            for v in dataset.variables
        ],
    }
