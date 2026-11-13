"""Mehrere Stammbäume: auflisten, anlegen, umbenennen, öffnen (Plan 10, Schritt 4)."""

from fastapi import APIRouter, Request

from stammbaum.schemas import TreeInfoOut, TreeNameIn
from stammbaum.trees import TreeInfo, create_tree, list_trees
from stammbaum.workspace import TreeManager

router = APIRouter(prefix="/api/trees", tags=["Stammbäume"])


def _manager(request: Request) -> TreeManager:
    return request.app.state.trees


def _out(tree: TreeInfo, manager: TreeManager) -> TreeInfoOut:
    return TreeInfoOut(id=tree.id, name=tree.name, current=tree.id == manager.current.tree.id)


@router.get("")
def get_trees(request: Request) -> list[TreeInfoOut]:
    manager = _manager(request)
    return [_out(tree, manager) for tree in list_trees(request.app.state.settings)]


@router.post("", status_code=201)
def post_tree(data: TreeNameIn, request: Request) -> TreeInfoOut:
    """Legt einen leeren Baum an, öffnet ihn aber nicht – das macht die Oberfläche danach."""
    return _out(create_tree(request.app.state.settings, data.name), _manager(request))


@router.put("/{tree_id}")
def put_tree(tree_id: str, data: TreeNameIn, request: Request) -> TreeInfoOut:
    manager = _manager(request)
    return _out(manager.rename(tree_id, data.name), manager)


@router.post("/{tree_id}/open")
def open_tree(tree_id: str, request: Request) -> TreeInfoOut:
    manager = _manager(request)
    return _out(manager.switch(tree_id).tree, manager)
