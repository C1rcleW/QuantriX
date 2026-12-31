"""Provenance (DAG) service: retrieval and reproducible code export."""

from __future__ import annotations

from uuid import UUID

import quantrix.dag.exporters  # noqa: F401  (registers built-in languages/handlers)
from quantrix.app.errors import UnsupportedLanguage
from quantrix.app.state import SessionState
from quantrix.dag.graph import AnalysisDAG
from quantrix.spi import get_exporter


def get_dag(session: SessionState) -> dict[str, object]:
    return session.tracker.dag.to_dict()


def _subgraph(dag: AnalysisDAG, root_id: str) -> AnalysisDAG:
    """Nodes reachable from root_id (an import node), preserving edges."""
    try:
        root = UUID(root_id)
    except ValueError:
        return AnalysisDAG()
    if root not in dag.nodes:
        return AnalysisDAG()

    reachable: set[UUID] = {root}
    stack = [root]
    while stack:
        current = stack.pop()
        for edge in dag.edges:
            if edge.source_id == current and edge.target_id not in reachable:
                reachable.add(edge.target_id)
                stack.append(edge.target_id)

    sub = AnalysisDAG()
    for node_id, node in dag.nodes.items():
        if node_id in reachable:
            sub.add_node(node)
    for edge in dag.edges:
        if edge.source_id in reachable and edge.target_id in reachable:
            sub.add_edge(edge.source_id, edge.target_id, edge.label)
    return sub


def export_code(
    session: SessionState,
    language: str,
    dataset_id: str | None = None,
    dataset_name: str = "data",
) -> dict[str, str]:
    exporter = get_exporter(language)
    if exporter is None:
        raise UnsupportedLanguage(f"Unsupported language: {language}")

    dag = session.tracker.dag
    if dataset_id is not None:
        session.get_dataset(dataset_id)
        import_node_id = session.get_import_node(dataset_id)
        dag = _subgraph(dag, import_node_id) if import_node_id else AnalysisDAG()

    return {"language": language, "code": exporter(dag, dataset_name)}
