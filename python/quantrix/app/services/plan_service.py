"""Research planning service."""

from __future__ import annotations

from typing import Any

from quantrix.app.errors import InvalidRequest, VariableNotFound
from quantrix.app.state import SessionState
from quantrix.planner.recommendation import ResearchPlanner


def plan_from_question(session: SessionState, dataset_id: str, question: str) -> dict[str, Any]:
    if not question.strip():
        raise InvalidRequest("Question cannot be empty")
    dataset = session.get_dataset(dataset_id)
    try:
        return ResearchPlanner().plan(question, dataset)
    except KeyError as exc:
        raise VariableNotFound(str(exc)) from exc


def plan_structured(
    session: SessionState,
    dataset_id: str,
    goal: str,
    dependent: str | None,
    independents: list[str],
) -> dict[str, Any]:
    dataset = session.get_dataset(dataset_id)
    try:
        return ResearchPlanner().plan_structured(
            goal=goal,
            dv_name=dependent,
            iv_names=independents,
            dataset=dataset,
        )
    except KeyError as exc:
        raise VariableNotFound(str(exc)) from exc
