"""An admin's first steps: where the instance stands, read from the instance itself."""

from __future__ import annotations

import pytest
from fastapi import HTTPException

from app.actions.registry import get_action, invoke
from tests.test_chat_tools import _Client as _BaseClient
from tests.test_chat_tools import _ctx, _Table


class _Client(_BaseClient):
    def __init__(self) -> None:
        super().__init__()
        self.tables["nodes"] = _Table("nodes", [])
        self.tables["settings"] = _Table("settings", [])


def test_the_first_steps_say_where_the_instance_stands():
    client = _Client()
    state = invoke(get_action("get_first_steps"), _ctx(client, "admin"), None)
    assert state == {"language": False, "sections": 0, "members": 0, "class_code": "test"}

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
