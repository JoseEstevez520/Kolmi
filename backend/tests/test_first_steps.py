"""An admin's first steps: where the instance stands, a class drafted from a line, and built
once the admin confirms, through the chat's proposal mechanism."""

from __future__ import annotations

from typing import Any

import pytest
from fastapi import HTTPException

from app.actions.registry import get_action, invoke
from tests.fakes import FakeLLM
from tests.test_chat_tools import _Client as _BaseClient
from tests.test_chat_tools import _ctx, _confirm, _Table


class _Settings(_Table):
    """The settings row is one row: an upsert changes the columns it names, as Postgres does."""

    def upsert(self, data: Any, **_kwargs: Any):
        data = {**(self.rows[0] if self.rows else {}), **data}
        self.rows = []
        return super().upsert(data)


class _Client(_BaseClient):
    def __init__(self) -> None:
        super().__init__()
        self.tables["nodes"] = _Table("nodes", [])
        self.tables["settings"] = _Settings("settings", [])


DRAFT = {
    "sections": [
        {
            "title": "Kubernetes",
            "description": "Orchestrating containers.",
            "pages": [{"title": "Pods", "description": "The smallest unit."}, {"title": "Services"}],
        },
        {"title": "Docker", "pages": []},
    ],
    "slots": [
        {"section": "Kubernetes", "day": 1, "start_time": "08:10", "end_time": "09:50"},
        {"section": "pods", "day": 3, "start_time": "10:00", "end_time": "10:50"},
    ],
}


def _build(client, args, role="admin"):
    return invoke(get_action("build_class_structure"), _ctx(client, role), args)


def test_the_first_steps_say_where_the_instance_stands():
    client = _Client()
    state = invoke(get_action("get_first_steps"), _ctx(client, "admin"), None)
    assert state == {"language": False, "sections": 0, "slots": 0, "members": 0, "class_code": "test"}

    client.table("settings").add({"id": 1, "class_language": "es", "updated_at": "2026-12-01"})
    client.table("nodes").add({"parent_id": None, "kind": "section", "title": "A"})
    client.table("nodes").add({"parent_id": 1, "kind": "page", "title": "B"})
    client.table("profiles").add({"role": "admin"})
    state = invoke(get_action("get_first_steps"), _ctx(client, "admin"), None)
    assert state["language"] is True
    assert state["sections"] == 1  # only the top level counts
    assert state["members"] == 1


def test_a_student_cannot_see_the_first_steps_or_the_class_code():
    with pytest.raises(HTTPException) as err:
        invoke(get_action("get_first_steps"), _ctx(_Client(), "student"), None)
    assert err.value.status_code == 403


def test_building_adds_sections_pages_and_slots():
    client = _Client()
    result = _build(client, DRAFT)

    assert result == {"sections": 2, "pages": 2, "slots": 2}
    sections = [n for n in client.rows("nodes") if n["kind"] == "section"]
    assert [(n["title"], n["position"], n["on_home"]) for n in sections] == [
        ("Kubernetes", 0, True),
        ("Docker", 1, True),
    ]
    pages = [n for n in client.rows("nodes") if n["kind"] == "page"]
    assert [(n["title"], n["parent_id"], n["position"]) for n in pages] == [
        ("Pods", sections[0]["id"], 0),
        ("Services", sections[0]["id"], 1),
    ]
    first, second = client.rows("schedule_events")
    # Slots point at the node made for their title, whichever the case.
    assert first["node_id"] == sections[0]["id"]
    assert second["node_id"] == pages[0]["id"]
    # The default days are Monday to Friday: day is an index into them.
    assert (first["day"], second["day"]) == (0, 2)
    assert client.rows("settings")[0]["schedule_enabled"] is True


def test_sections_go_after_the_ones_that_exist():
    client = _Client()
    client.table("nodes").add({"parent_id": None, "kind": "section", "title": "Old", "position": 4})
    _build(client, {"sections": [{"title": "New"}]})
    assert client.rows("nodes")[-1]["position"] == 5


def test_a_day_off_the_timetable_widens_it_and_keeps_the_slots_that_exist():
    client = _Client()
    client.table("settings").add({"id": 1, "class_language": "en", "schedule_days": [2, 4], "schedule_start": "09:00", "schedule_end": "14:00"})
    client.table("schedule_events").add({"day": 1, "start_time": "09:00", "end_time": "10:00"})  # Friday

    _build(client, {"sections": [{"title": "Math"}], "slots": [{"section": "Math", "day": 1, "start_time": "08:00", "end_time": "09:00"}]})

    settings = client.rows("settings")[0]
    assert settings["schedule_days"] == [1, 2, 4]
    assert (settings["schedule_start"], settings["schedule_end"]) == ("08:00", "14:00")
    old, new = client.rows("schedule_events")
    assert old["day"] == 2  # still Friday
    assert new["day"] == 0  # Monday


@pytest.mark.parametrize(
    "args",
    [
        {"sections": []},
        {"sections": [{"title": ""}]},
        {"sections": [{"title": "A"}], "slots": [{"section": "B", "day": 1, "start_time": "08:00", "end_time": "09:00"}]},
        {"sections": [{"title": "A"}], "slots": [{"section": "A", "day": 8, "start_time": "08:00", "end_time": "09:00"}]},
        {"sections": [{"title": "A"}], "slots": [{"section": "A", "day": 1, "start_time": "09:00", "end_time": "08:00"}]},
        {"sections": [{"title": "A"}], "slots": [{"section": "A", "day": 1, "start_time": "8am", "end_time": "9am"}]},
    ],
)
def test_a_draft_that_does_not_hold_together_is_refused(args):
    client = _Client()
    with pytest.raises(HTTPException) as err:
        _build(client, args)
    assert err.value.status_code == 422
    assert client.rows("nodes") == []


def test_a_student_cannot_build():
    with pytest.raises(HTTPException) as err:
        _build(_Client(), DRAFT, role="student")
    assert err.value.status_code == 403


def test_building_is_a_chat_tool_for_admins_only():
    from app.actions.tools import offered

    names = lambda role: {a.name for a in offered(_ctx(_Client(), role), "chat")}
    assert "build_class_structure" in names("admin")
    assert "build_class_structure" not in names("student")
    # Over the MCP it isn't offered: the timetable's days are the app's to widen.
    assert "build_class_structure" not in {a.name for a in offered(_ctx(_Client(), "admin"), "mcp")}
    # Drafting spends a model call and is never a tool.
    assert not get_action("suggest_class_structure").tool


def test_a_draft_is_kept_as_a_proposal_and_nothing_is_built_until_confirmed(monkeypatch):
    client = _Client()
    llm = FakeLLM(json_response=DRAFT)
    monkeypatch.setattr("app.actions.first_steps.get_chat_llm", lambda: llm)

    proposal = invoke(get_action("suggest_class_structure"), _ctx(client, "admin"), {"description": "Kubernetes, two units"})

    assert proposal["tool"] == "build_class_structure"
    assert proposal["status"] == "pending"
    assert [s["title"] for s in proposal["args"]["sections"]] == ["Kubernetes", "Docker"]
    assert client.rows("nodes") == []
    assert client.rows("chat_messages")[0]["question"] == "Kubernetes, two units"

    done = _confirm(client, proposal["id"], role="admin")
    assert done["status"] == "done"
    assert len(client.rows("nodes")) == 4


def test_an_edited_draft_is_what_gets_built(monkeypatch):
    client = _Client()
    monkeypatch.setattr("app.actions.first_steps.get_chat_llm", lambda: FakeLLM(json_response=DRAFT))
    proposal = invoke(get_action("suggest_class_structure"), _ctx(client, "admin"), {"description": "Kubernetes"})

    _confirm(client, proposal["id"], args={"sections": [{"title": "Only this"}]}, role="admin")

    assert [n["title"] for n in client.rows("nodes")] == ["Only this"]


def test_a_draft_the_model_gets_wrong_is_an_error_not_a_proposal(monkeypatch):
    client = _Client()
    monkeypatch.setattr("app.actions.first_steps.get_chat_llm", lambda: FakeLLM(json_response={"sections": []}))
    with pytest.raises(HTTPException) as err:
        invoke(get_action("suggest_class_structure"), _ctx(client, "admin"), {"description": "Kubernetes"})
    assert err.value.status_code == 502
    assert client.rows("chat_proposals") == []


def test_the_model_is_told_what_the_class_already_has(monkeypatch):
    client = _Client()
    client.table("nodes").add({"parent_id": None, "kind": "section", "title": "Networks"})
    llm = FakeLLM(json_response=DRAFT)
    monkeypatch.setattr("app.actions.first_steps.get_chat_llm", lambda: llm)
    invoke(get_action("suggest_class_structure"), _ctx(client, "admin"), {"description": "Kubernetes"})
    assert "Networks" in llm.calls[0][2]
