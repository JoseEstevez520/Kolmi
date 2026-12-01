from app import route_store as rs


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
