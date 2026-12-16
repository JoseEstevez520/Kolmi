"""A student's first steps are marked done once, and the MCP connection tells chat apps how to sign in."""

from __future__ import annotations

from typing import Any

from app.actions import get_registry, invoke
from app.auth import Context
from app.config import get_settings


class _Query:
    def __init__(self, table: "_Table", data: dict[str, Any]) -> None:
        self.table = table
        self.data = data

    def eq(self, *_a: Any) -> "_Query":
        return self

    def execute(self) -> Any:
        self.table.updates.append(self.data)
        return None


class _Table:
    def __init__(self) -> None:
        self.updates: list[dict[str, Any]] = []

    def update(self, data: dict[str, Any]) -> _Query:
        return _Query(self, data)


class _Client:
    def __init__(self) -> None:
        self.profiles = _Table()

    def table(self, name: str) -> _Table:
        assert name == "profiles"
        return self.profiles


def _ctx(client: _Client, **profile: Any) -> Context:
    return Context(user_id="u1", email=None, profile={"id": "u1", "role": "student", "approved": True, **profile}, client=client)  # type: ignore[arg-type]


def test_finishing_the_first_run_stamps_the_profile_once():
    client = _Client()
    answer = invoke(get_registry()["finish_first_run"], _ctx(client), {})
    assert answer["first_run_done_at"]
    assert client.profiles.updates == [{"first_run_done_at": answer["first_run_done_at"]}]


def test_finishing_it_again_changes_nothing():
    client = _Client()
    answer = invoke(get_registry()["finish_first_run"], _ctx(client, first_run_done_at="2026-12-01T10:00:00+00:00"), {})
    assert answer == {"first_run_done_at": "2026-12-01T10:00:00+00:00"}
    assert client.profiles.updates == []


def test_the_first_run_is_not_offered_to_a_model():
    assert not get_registry()["finish_first_run"].mcp
    assert not get_registry()["get_mcp_connection"].mcp


def test_oauth_needs_the_flag_and_a_public_address(monkeypatch):
    settings = get_settings()
    ctx = _ctx(_Client())
    action = get_registry()["get_mcp_connection"]

    monkeypatch.setattr(settings, "mcp_oauth_enabled", False)
    monkeypatch.setattr(settings, "public_url", "")
    assert invoke(action, ctx, None) == {"oauth": False, "url": None}

    monkeypatch.setattr(settings, "mcp_oauth_enabled", True)
    assert invoke(action, ctx, None)["oauth"] is False

    monkeypatch.setattr(settings, "public_url", "https://class.example.com/api/")
    assert invoke(action, ctx, None) == {"oauth": True, "url": "https://class.example.com/api/mcp"}
