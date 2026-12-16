"""The first admin by setup token: the link the backend logs while there is no admin, and the token."""

from __future__ import annotations

import logging
from typing import Any

from app import first_run
from app.config import get_settings


class _Client:
    def __init__(self, profiles: list[dict[str, Any]]) -> None:
        self.profiles = profiles

    def table(self, name: str):
        assert name == "profiles"
        profiles = self.profiles

        class Query:
            filters: dict[str, Any] = {}

            def select(self, _columns):
                return self

            def eq(self, column, value):
                self.filters[column] = value
                return self

            def limit(self, _n):
                return self

            def execute(self):
                rows = [p for p in profiles if all(p.get(k) == v for k, v in self.filters.items())]
                return type("Response", (), {"data": rows})()

        return Query()


def test_the_link_is_logged_while_there_is_no_admin(caplog):
    with caplog.at_level(logging.WARNING, logger="app.first_run"):
        logged = first_run.announce(_Client([{"id": "s1", "role": "student"}]))

    assert logged is True
    assert f"/register?setup={first_run.setup_token()}" in caplog.text


def test_the_link_uses_the_web_address_not_the_api_base(monkeypatch, caplog):
    settings = get_settings()
    monkeypatch.setattr(settings, "public_url", "https://class.example.com/api/")
    with caplog.at_level(logging.WARNING, logger="app.first_run"):
        assert first_run.announce(_Client([{"id": "s1", "role": "student"}]))
    assert "https://class.example.com/register?setup=" in caplog.text
    assert "/api/register" not in caplog.text


def test_nothing_is_logged_once_an_admin_exists(caplog):
    with caplog.at_level(logging.WARNING, logger="app.first_run"):
        logged = first_run.announce(_Client([{"id": "a1", "role": "admin"}]))

    assert logged is False and caplog.text == ""


def test_the_token_is_the_one_that_matches_and_no_other():
    token = first_run.setup_token()

    assert first_run.token_matches(token)
    assert not first_run.token_matches(token + "x")
    assert not first_run.token_matches("")
    assert not first_run.token_matches(None)


def test_without_a_setup_token_setting_one_is_made_for_the_run_and_kept():
    assert get_settings().setup_token == ""
    assert first_run.setup_token() == first_run.setup_token() and len(first_run.setup_token()) >= 16
