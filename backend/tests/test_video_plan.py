import pytest
from fastapi import HTTPException

from app.actions.registry import invoke, get_action
from app.actions import video
from app.auth import Context


class Query:
    def __init__(self, rows):
        self.rows = rows

    def select(self, *_): return self
    def eq(self, *_): return self
    def limit(self, *_): return self
    def execute(self): return self
    @property
    def data(self): return self.rows


class Client:
    def __init__(self, rows): self.rows = rows
    def table(self, _): return Query(self.rows)


class Model:
    def complete_json(self, system, user):
        assert 'map material' in user
        return {"title": "Map", "scenes": [{"narration": "Transform values.", "visual": 'root = Page([Code("map")])'}]}


def context(role, rows):
    return Context(user_id="u", email=None, profile={"role": role, "approved": True}, client=Client(rows))


def test_action_reads_page_and_enforces_admin(monkeypatch):
    monkeypatch.setattr(video, 'get_llm', lambda: Model())
    rows = [{"id": 1, "kind": "page", "title": "Map", "content_md": "map material"}]
    result = invoke(get_action("plan_educational_video"), context("admin", rows), {"node_id": 1})
    assert result["scenes"][0]["narration"] == "Transform values."
    with pytest.raises(HTTPException) as error:
        invoke(get_action("plan_educational_video"), context("student", rows), {"node_id": 1})
    assert error.value.status_code == 403


def test_rejects_bad_visual_and_missing_material(monkeypatch):
    class BadModel(Model):
        def complete_json(self, *_):
            return {"title": "x", "scenes": [{"narration": "x", "visual": 'root = Page([Image("x")])'}]}
    monkeypatch.setattr(video, 'get_llm', lambda: BadModel())
    rows = [{"id": 1, "kind": "page", "title": "Map", "content_md": "map material"}]
    with pytest.raises(HTTPException) as error:
        invoke(get_action("plan_educational_video"), context("admin", rows), {"node_id": 1})
    assert error.value.status_code == 502
    rows[0]["content_md"] = ""
    with pytest.raises(HTTPException) as error:
        invoke(get_action("plan_educational_video"), context("admin", rows), {"node_id": 1})
    assert error.value.status_code == 422
