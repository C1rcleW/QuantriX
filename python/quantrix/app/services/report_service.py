"""Server-side report generation service.

The report is built exclusively from server-held data (dataset metadata,
re-executed analysis result and safety check); client-supplied numbers or
interpretations are never trusted.
"""

from __future__ import annotations

from typing import Any

from quantrix.app.errors import AnalysisBlocked
from quantrix.app.services.analysis_service import (
    build_interpretation_stats,
    run_method,
)
from quantrix.app.services.common import resolve_variables
from quantrix.app.services.safety_service import blocked_detail, run_check
from quantrix.app.state import SessionState
from quantrix.interpreter.engine import ResultInterpreter
from quantrix.report.generator import ReportGenerator, ReportSection


def generate_report(
    session: SessionState,
    title: str,
    dataset_id: str,
    method_name: str,
    dependent: str | None,
    independents: list[str],
    fmt: str = "apa",
) -> dict[str, Any]:
    dataset = session.get_dataset(dataset_id)
    dv, ivs = resolve_variables(dataset, dependent, independents)

    safety = run_check(dataset, method_name, dv, ivs)
    if safety.has_errors:
        raise AnalysisBlocked(blocked_detail(safety))

    result = run_method(method_name, dataset, dv, ivs)
    stats = build_interpretation_stats(result)
    safety_payload = safety.to_dict()
    safety_warnings = [*safety_payload["errors"], *safety_payload["warnings"]]
    interpretation = ResultInterpreter().interpret(method_name, stats, safety_warnings)

    section = ReportSection(
        heading=method_name,
        subheading=stats.get("dv_label", ""),
        interpretation=interpretation.detailed,
        tables=list(result.get("tables") or []),
        safety_notes=interpretation.limitations,
    )
    generator = ReportGenerator()
    report = generator.create_report(
        title=title,
        dataset_info={
            "name": dataset.name,
            "n_rows": dataset.n_rows,
            "n_columns": dataset.n_columns,
            "source_format": dataset.source_format,
        },
        sections=[section],
        fmt=fmt,
    )
    markdown = generator.render_markdown(report)
    html = generator.render_html(report)
    return {
        "title": report.title,
        "format": report.format,
        "markdown": markdown,
        "html": html,
        "section_count": len(report.sections),
    }
