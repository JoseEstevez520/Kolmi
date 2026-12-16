import json
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app import route_store as rs
from app.actions import get_action, invoke
from app.actions.tools import TOOL_ANSWER_CHARS, run_tool
from app.actions import routes as route_actions
from app.auth import Context


@pytest.fixture(autouse=True)
def _locked_routes(monkeypatch):
    monkeypatch.setattr(route_actions, "get_settings", lambda: SimpleNamespace(routes_unlock_all=False))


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


# -- extra groups -----------------------------------------------------------------------------

def _node(i, parent, route_kind, position, data=None):
    kind = "page" if route_kind in rs.PAGE_KINDS else "section"
    return {"id": i, "parent_id": parent, "kind": kind, "route_kind": route_kind, "title": f"n{i}", "position": position, "route_data": data}


def _course():
    """A Route with a group on the path, an extra one in the middle and another path group after it."""
    nodes = [_node(1, None, "route", 0)]
    for g, (group, extra) in enumerate([(2, False), (3, True), (4, False)]):
        topic = group * 10
        nodes.append(_node(group, 1, "group", g, {"extra": True} if extra else None))
        nodes.append(_node(topic, group, "topic", 1))
        nodes.append(_node(topic + 1, topic, "theory", 1))
        nodes.append(_node(topic + 2, topic, "practice", 2))
    return nodes


class _Query:
    def __init__(self, rows):
        self.rows = rows
        self.not_ = self

    def select(self, *_):
        return self

    def order(self, *_):
        return self

    def limit(self, *_):
        return self

    def is_(self, column, _null):
        return self

    def eq(self, column, value):
        self.rows = [r for r in self.rows if r.get(column) == value]
        return self

    def in_(self, column, values):
        self.rows = [r for r in self.rows if r.get(column) in values]
        return self

    def insert(self, row):
        stored = {"id": len(self.table_rows) + 1, **row}
        self.table_rows.append(stored)
        self.rows = [stored]
        return self

    def execute(self):
        return type("Result", (), {"data": [dict(r) for r in self.rows]})()


class _Db:
    def __init__(self, done=(), files=(), route_videos=()):
        self.files = list(files)
        self.route_videos = list(route_videos)
        self.tables = {
            "nodes": _course(),
            "route_page_progress": [{"user_id": "u1", "page_id": p, "completed_at": f"2026-01-{i + 1:02}"} for i, p in enumerate(done)],
            "route_exercise_results": [],
            "files": self.files,
            "route_videos": self.route_videos,
        }

    def table(self, name):
        query = _Query(self.tables[name])
        query.table_rows = self.tables[name]
        return query


def _call(name, db, **params):
    ctx = Context(user_id="u1", email=None, profile={"id": "u1", "role": "student", "approved": True}, client=db)  # type: ignore[arg-type]
    return invoke(get_action(name), ctx, params)


def test_extra_pages_are_open_and_the_path_goes_on_without_them():
    pages = [_page(10), {**_page(11), "extra": True}, _page(12)]
    assert rs.page_states(pages, set()) == {10: "open", 11: "open", 12: "locked"}
    assert rs.page_states(pages, {10}) == {10: "done", 11: "open", 12: "open"}
    # Finishing an extra page opens nothing on the path.
    assert rs.page_states(pages, {11}) == {10: "open", 11: "done", 12: "locked"}


def test_the_pages_of_an_extra_group_come_marked():
    nodes = rs.route_nodes(_Db())
    pages = rs.route_pages(rs.by_parent(nodes), 1)
    assert [(p["id"], bool(p.get("extra"))) for p in pages] == [(21, False), (22, False), (31, True), (32, True), (41, False), (42, False)]


def test_extras_count_for_no_progress():
    [route] = _call("list_routes", _Db(done=[21, 31, 32]))["routes"]
    assert (route["pages_total"], route["pages_done"], route["topics"]) == (4, 1, 2)
    assert (route["next_page_id"], route["last_page_id"]) == (22, 21)


def test_a_route_says_when_it_was_last_worked_on():
    db = _Db(done=[21])
    db.tables["route_exercise_results"] = [
        {"user_id": "u1", "page_id": 22, "solved_at": "2026-02-01T10:00:00+00:00"},
        {"user_id": "u2", "page_id": 22, "solved_at": "2026-03-01T10:00:00+00:00"},
    ]
    [route] = _call("list_routes", db)["routes"]
    # A solved exercise on the next page is later activity than completing the page before it.
    assert route["last_activity_at"] == "2026-02-01T10:00:00+00:00"


def test_an_untouched_route_has_no_last_activity():
    [route] = _call("list_routes", _Db())["routes"]
    assert route["last_activity_at"] is None


def test_a_route_says_which_topics_are_extra():
    topics = _call("get_route", _Db(), route_id=1)["topics"]
    assert [t["extra"] for t in topics] == [False, True, False]
    assert [p["state"] for t in topics for p in t["pages"]] == ["open", "locked", "open", "open", "locked", "locked"]


def test_a_route_lists_videos_by_course_group_and_topic_in_order():
    files = [
        {"id": 1, "node_id": 1, "name": "welcome.mp4", "size": 900, "mime": "video/mp4"},
        {"id": 2, "node_id": 20, "name": "scope.webm", "size": 700, "mime": "video/webm"},
        {"id": 3, "node_id": 2, "name": "math.mp4", "size": 800, "mime": "video/mp4"},
        {"id": 4, "node_id": 20, "name": "scope-2.mp4", "size": 500, "mime": "video/mp4"},
        {"id": 5, "node_id": 20, "name": "notes.pdf", "size": 10, "mime": "application/pdf"},
    ]
    rows = [
        {"id": 1, "node_id": 1, "file_id": 1, "title": None, "duration_seconds": 42.0, "position": 0, "created_at": "2026-12-16T10:00:00Z"},
        {"id": 2, "node_id": 20, "file_id": 2, "title": "Scope", "duration_seconds": 15.0, "position": 1, "created_at": "2026-12-16T10:00:00Z"},
        {"id": 3, "node_id": 2, "file_id": 3, "title": None, "duration_seconds": 60.0, "position": 0, "created_at": "2026-12-16T10:00:00Z"},
        {"id": 4, "node_id": 20, "file_id": 4, "title": None, "duration_seconds": 7.5, "position": 0, "created_at": "2026-12-16T10:00:00Z"},
    ]
    data = _call("get_route", _Db(files=files, route_videos=rows), route_id=1)
    assert [v["name"] for v in data["videos"][1]] == ["welcome.mp4"]
    assert [v["name"] for v in data["videos"][2]] == ["math.mp4"]
    assert [v["name"] for v in data["videos"][20]] == ["scope-2.mp4", "scope.webm"]
    assert data["videos"][20][1]["title"] == "Scope"
    assert data["videos"][20][1]["duration_seconds"] == 15.0
    assert "path" not in data["videos"][1][0]
    assert [g["title"] for g in data["groups"]] == ["n2", "n3", "n4"]
    assert [t["group_id"] for t in data["topics"]] == [2, 3, 4]


def test_an_admin_places_a_video_on_a_route_node_and_others_cannot():
    files = [{"id": 9, "node_id": 20, "name": "scope.mp4", "size": 900, "mime": "video/mp4", "path": "nodes/20/x.mp4", "user_id": "a1"}]
    db = _Db(files=files)
    with pytest.raises(HTTPException) as error:
        _call("add_route_video", db, node_id=20, file_id=9, duration_seconds=12.5)
    assert error.value.status_code == 403
    admin = Context(user_id="a1", email=None, profile={"id": "a1", "role": "admin", "status": "active"}, client=db)  # type: ignore[arg-type]
    placed = invoke(get_action("add_route_video"), admin, {"node_id": 20, "file_id": 9, "duration_seconds": 12.5})
    assert placed["name"] == "scope.mp4" and placed["duration_seconds"] == 12.5
    assert placed["position"] == 0 and placed["file_id"] == 9 and placed["node_id"] == 20
    second = invoke(get_action("add_route_video"), admin, {"node_id": 20, "file_id": 9})
    assert second["position"] == 1


@pytest.mark.parametrize(
    "page_id, prev, nxt",
    [(22, 21, 41), (41, 22, 42), (31, None, 32), (32, 31, None)],
)
def test_previous_and_next_never_cross_between_the_path_and_the_extras(page_id, prev, nxt):
    page = _call("get_route_page", _Db(done=[21, 22, 41]), page_id=page_id)
    assert (page["prev_page_id"], page["next_page_id"]) == (prev, nxt)


def test_finishing_the_page_before_the_extras_leads_past_them():
    db = _Db(done=[21])
    assert _call("complete_route_page", db, page_id=22)["next_page_id"] == 41
    assert _call("get_route_page", db, page_id=41)["state"] == "open"


def test_the_leaderboard_adds_up_the_path_alone():
    db = _Db(done=[21, 22, 31, 32])
    db.tables["profiles"] = [{"id": "u1", "name": "Ana", "avatar_path": None, "leaderboard_enabled": True, "status": "active"}]
    db.tables["route_exercise_results"] = [
        {"user_id": "u1", "page_id": page, "first_try": True, "solved_at": "2026-01-01"} for page in (22, 32)
    ]
    ctx = Context(user_id="u1", email=None, profile={"id": "u1", "role": "student", "approved": True, "leaderboard_enabled": True}, client=db)  # type: ignore[arg-type]
    [entry] = invoke(get_action("get_route_leaderboard"), ctx, {"route_id": 1})["entries"]
    assert (entry["topics_done"], entry["pages_done"], entry["exercise_count"], entry["first_try_count"]) == (1, 2, 1, 1)


def test_unlock_all_opens_every_undone_page():
    pages = [_page(10), _page(11, "practice"), _page(12)]
    assert rs.page_states(pages, {10}, unlock_all=True) == {10: "done", 11: "open", 12: "open"}
