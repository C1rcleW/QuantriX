"""Result contracts shared between capabilities and orchestration."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ChartSpec:
    """Declarative chart description produced by a statistical method.

    Payload holds raw data; rendering (binning, KDE, rounding) happens in the
    presentation layer via ``quantrix.viz.render_chart``.
    """

    kind: str  # "histogram", "bar", "grouped_bar", "scatter", "box"
    title: str
    x_label: str = ""
    y_label: str = ""
    payload: dict[str, Any] = field(default_factory=dict)


@dataclass
class AnalysisResult:
    """Structured output from any statistical method.

    Contract between the stats engine and the orchestration / presentation
    layers. ``to_dict`` returns the JSON-safe payload without rendered charts;
    the app layer renders ``chart_specs`` into the ``charts`` payload field.
    """

    method_name: str
    method_family: str
    n_samples: int

    statistics: dict[str, float] = field(default_factory=dict)
    effect_sizes: dict[str, float] = field(default_factory=dict)
    tables: list[dict[str, Any]] = field(default_factory=list)

    dv_label: str = ""
    iv_label: str = ""
    group_labels: list[str] = field(default_factory=list)
    sig_text: str = ""
    effect_size_text: str = ""

    errors: list[str] = field(default_factory=list)
    misc: dict[str, object] = field(default_factory=dict)
    chart_specs: list[ChartSpec] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "method_name": self.method_name,
            "method_family": self.method_family,
            "n_samples": self.n_samples,
            "statistics": self.statistics,
            "effect_sizes": self.effect_sizes,
            "tables": self.tables,
            "dv_label": self.dv_label,
            "iv_label": self.iv_label,
            "group_labels": self.group_labels,
            "sig_text": self.sig_text,
            "effect_size_text": self.effect_size_text,
            "errors": self.errors,
            "misc": self.misc,
        }
