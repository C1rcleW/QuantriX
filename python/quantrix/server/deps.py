"""FastAPI dependencies."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request

from quantrix.app.state import SessionState


def get_session(request: Request) -> SessionState:
    session: SessionState = request.app.state.session
    return session


SessionDep = Annotated[SessionState, Depends(get_session)]
