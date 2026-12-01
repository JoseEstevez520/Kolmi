import json

import pytest
from fastapi import HTTPException

from app import route_store as rs
from app.actions import get_action, invoke
from app.actions.tools import TOOL_ANSWER_CHARS, run_tool
from app.auth import Context


def _page(i, route_kind="theory"):
    return {"id": i, "kind": "page", "route_kind": route_kind, "parent_id": 1, "position": i}


def test_first_page_is_open_and_the_rest_locked():
    pages = [_page(10), _page(11, "practice"), _page(12)]
    assert rs.page_states(pages, set()) == {10: "open", 11: "locked", 12: "locked"}


def test_a_page_opens_when_the_one_before_is_done():
    pages = [_page(10), _page(11, "practice"), _page(12)]
    assert rs.page_states(pages, {10}) == {10: "done", 11: "open", 12: "locked"}
    assert rs.page_states(pages, {10, 11}) == {10: "done", 11: "done", 12: "open"}


def test_pages_are_walked_in_tree_order():
    nodes = [
        {"id": 1, "parent_id": None, "kind": "section", "route_kind": "route", "position": 0},
        {"id": 2, "parent_id": 1, "kind": "section", "route_kind": "group", "position": 1},
        {"id": 3, "parent_id": 2, "kind": "section", "route_kind": "topic", "position": 1},
        {"id": 4, "parent_id": 3, "kind": "page", "route_kind": "practice", "position": 2},
        {"id": 5, "parent_id": 3, "kind": "page", "route_kind": "theory", "position": 1},
        {"id": 6, "parent_id": 1, "kind": "section", "route_kind": "topic", "position": 2},
        {"id": 7, "parent_id": 6, "kind": "page", "route_kind": "theory", "position": 1},
    ]
    kids = rs.by_parent(nodes)
    assert [p["id"] for p in rs.route_pages(kids, 1)] == [5, 4, 7]
    assert rs.route_of({n["id"]: n for n in nodes}, 7)["id"] == 1


# -- the long exercises' starter projects -----------------------------------------------------

DEMO = {
    "statement": "A small project.",
    "todos": ["TODO 1: do the thing."],
    "setup": ["Write each file."],
    "check": "It is done when ./mvnw test passes.",
    "files": [
        {"path": "pom.xml", "content": "<project/>"},
        {"path": "src/main/java/Demo.java", "content": "class Demo { }"},
    ],
}


class _Rows:
    def __init__(self, rows):
        self.rows = rows

    def select(self, *_):
        return self

    def eq(self, *_):
        return self

    def execute(self):
        return type("Result", (), {"data": self.rows})()


class _Client:
    """A database that only knows the Route node holding the exercises."""

    def __init__(self, exercises):
        self.rows = [{"route_data": {"exercises": exercises}}]

    def table(self, _name):
        return _Rows(self.rows)


def _member(exercises=None) -> Context:
    client = _Client({"demo/hello": DEMO} if exercises is None else exercises)
    return Context(user_id="u1", email=None, profile={"id": "u1", "role": "student", "approved": True}, client=client)  # type: ignore[arg-type]


def test_an_exercise_comes_with_every_file_of_its_project():
    found = invoke(get_action("get_route_exercise"), _member(), {"exercise": "demo/hello"})
    assert {f["path"] for f in found["files"]} == {"pom.xml", "src/main/java/Demo.java"}
    assert found["exercise"] == "demo/hello"
    assert found["statement"] and found["todos"] and found["setup"] and found["check"]


def test_an_exercise_fits_in_one_tool_answer():
    # A cut answer would leave the project half written.
    text = run_tool(_member(), "get_route_exercise", {"exercise": "demo/hello"}, "mcp")
    assert len(text) < TOOL_ANSWER_CHARS
    assert json.loads(text)["exercise"] == "demo/hello"


@pytest.mark.parametrize("key", ["demo/nope", "../..", "demo/hello/files", "/etc"])
def test_an_unknown_exercise_says_which_there_are(key):
    with pytest.raises(HTTPException) as error:
        invoke(get_action("get_route_exercise"), _member(), {"exercise": key})
    assert error.value.status_code == 404
    assert "demo/hello" in error.value.detail
