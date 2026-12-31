"""In-memory application session state (datasets, import nodes, DAG).

One SessionState belongs to one FastAPI application instance; there are no
module-level mutable globals.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from quantrix.app.errors import DatasetNotFound
from quantrix.core.dataset import Dataset
from quantrix.dag.tracker import OperationTracker


@dataclass
class SessionState:
    """Everything a single analysis session holds in memory."""

    datasets: dict[str, Dataset] = field(default_factory=dict)
    import_nodes: dict[str, str] = field(default_factory=dict)
    tracker: OperationTracker = field(default_factory=OperationTracker)
    _counter: int = 0

    def register_dataset(self, dataset: Dataset) -> str:
        self._counter += 1
        dataset_id = str(self._counter)
        self.datasets[dataset_id] = dataset
        return dataset_id

    def get_dataset(self, dataset_id: str) -> Dataset:
        dataset = self.datasets.get(dataset_id)
        if dataset is None:
            raise DatasetNotFound("Dataset not found")
        return dataset

    def set_import_node(self, dataset_id: str, node_id: str) -> None:
        self.import_nodes[dataset_id] = node_id

    def get_import_node(self, dataset_id: str) -> str | None:
        return self.import_nodes.get(dataset_id)
