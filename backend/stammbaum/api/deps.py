from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from stammbaum.workspace import Workspace


def get_workspace(request: Request) -> Workspace:
    """Der geöffnete Baum – einmal pro Anfrage gelesen und in request.state gemerkt. Session
    und Pfade einer Anfrage gehören so immer zum selben Baum, auch wenn währenddessen
    gewechselt wird – auch bei direktem Aufruf aus Hilfsfunktionen (z. B. _photo_dir)."""
    workspace = getattr(request.state, "workspace", None)
    if workspace is None:
        workspace = request.state.workspace = request.app.state.trees.current
    return workspace


WorkspaceDep = Annotated[Workspace, Depends(get_workspace)]


def get_session(workspace: WorkspaceDep) -> Iterator[Session]:
    with workspace.sessionmaker() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]
