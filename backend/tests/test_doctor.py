"""The doctor: one check of the instance, with the database, the auth setting, the model and the
migrations all faked. Nothing here reaches the network, and no check may print a key."""

from __future__ import annotations

from typing import Any

import pytest
from fastapi import HTTPException

from app import doctor, migrate
from app.actions import get_registry, invoke
from app.auth import Context
from app.config import Settings
from tests.test_migrate import FakeDatabase

SECRET = "sk-very-secret-value"


class _Query:
    def __init__(self, rows: list[dict[str, Any]], broken: bool) -> None:
        self.rows, self.broken, self.filters = rows, broken, {}

    def select(self, _columns: str) -> "_Query":
        return self

    def eq(self, column: str, value: Any) -> "_Query":
        self.filters[column] = value
        return self

    def limit(self, _n: int) -> "_Query":
        return self

    def execute(self):
        if self.broken:
            raise ConnectionError(f"could not reach https://{SECRET}.example.co")
        data = [r for r in self.rows if all(r.get(k) == v for k, v in self.filters.items())]
        return type("Response", (), {"data": data})()


class _Client:
    def __init__(self, profiles: list[dict[str, Any]] | None = None, broken: bool = False) -> None:
        self.profiles, self.broken = profiles or [], broken

    def table(self, name: str) -> _Query:
        assert name == "profiles"
        return _Query(self.profiles, self.broken)


def _settings(**over: Any) -> Settings:
    base = {"supabase_url": "https://proj.supabase.co", "supabase_service_key": SECRET, "class_code": "c"}
    return Settings(_env_file=None, **{**base, **over})


def _run(client, settings=None, supabase_dir=None, get_json=None, probe=None) -> dict[str, doctor.Check]:
    checks = doctor.run_checks(
        client,
        settings or _settings(llm_api_key="k", llm_model="deepseek-v4-pro"),
        supabase_dir=supabase_dir,
        get_json=get_json or (lambda url, key: {"mailer_autoconfirm": True}),
        probe=probe or (lambda: "OK"),
    )
    return {c.name: c for c in checks}


ADMIN = [{"id": "a1", "role": "admin", "status": "active"}]


@pytest.fixture
def migrations(tmp_path):
    folder = tmp_path / "migrations"
    folder.mkdir()
    (folder / "20261001120000_first.sql").write_text("select 1;")
    (folder / "20261002120000_second.sql").write_text("select 2;")
    (tmp_path / "schema.sql").write_text("select 0;")
    return tmp_path


def _with_database(monkeypatch, db: FakeDatabase) -> None:
    monkeypatch.setattr(migrate, "PostgresDatabase", lambda url: db)


def test_a_healthy_instance_is_ok_everywhere_it_can_be(monkeypatch, migrations):
    _with_database(monkeypatch, FakeDatabase(tables={"profiles"}, ledger={"20261001120000", "20261002120000"}))
    settings = _settings(llm_api_key="k", supabase_db_url="postgresql://x", embedding_api_key="e")

    checks = _run(_Client(ADMIN), settings, migrations)

    assert {n: c.status for n, c in checks.items()} == {
        "database": "ok",
        "admin": "ok",
        "migrations": "ok",
        "confirm_email": "ok",
        "model": "ok",
        "search_by_meaning": "ok",
        "vision": "info",
        "web_model": "info",
        "bug_reports": "info",
    }


def test_an_unreachable_database_fails_and_says_only_the_type(migrations):
    checks = _run(_Client(broken=True), supabase_dir=migrations)

    assert checks["database"].status == "fail"
    assert "ConnectionError" in checks["database"].detail
    assert SECRET not in str(checks["database"]) and checks["admin"].status == "fail"


def test_no_admin_yet_is_a_warning_that_points_at_the_setup_link(migrations):
    assert _run(_Client([]), supabase_dir=migrations)["admin"].status == "warn"


def test_pending_migrations_fail_and_are_named(monkeypatch, migrations):
    _with_database(monkeypatch, FakeDatabase(tables={"profiles"}, ledger={"20261001120000"}))

    check = _run(_Client(ADMIN), _settings(supabase_db_url="postgresql://x"), migrations)["migrations"]

    assert check.status == "fail" and "1 pending (second)" in check.detail and "python -m app.migrate" in check.detail


def test_migrations_not_recorded_at_all_fail(monkeypatch, migrations):
    _with_database(monkeypatch, FakeDatabase(tables={"profiles"}))

    check = _run(_Client(ADMIN), _settings(supabase_db_url="postgresql://x"), migrations)["migrations"]

    assert check.status == "fail" and "Not recorded" in check.detail
    assert "baseline" in check.detail


def test_a_missing_migrations_folder_fails_instead_of_saying_all_applied(monkeypatch, tmp_path):
    _with_database(monkeypatch, FakeDatabase(tables={"profiles"}, ledger={"20261001120000"}))

    check = _run(_Client(ADMIN), _settings(supabase_db_url="postgresql://x"), tmp_path)["migrations"]

    assert check.status == "fail" and "Cannot read the migrations" in check.detail


def test_without_a_database_url_the_migrations_are_not_checked(migrations):
    assert _run(_Client(ADMIN), supabase_dir=migrations)["migrations"].status == "warn"


def test_confirm_email_on_is_a_warning_and_off_is_fine(migrations):
    on = _run(_Client(ADMIN), supabase_dir=migrations, get_json=lambda u, k: {"mailer_autoconfirm": False})
    off = _run(_Client(ADMIN), supabase_dir=migrations, get_json=lambda u, k: {"mailer_autoconfirm": True})

    assert on["confirm_email"].status == "warn" and "Confirm email is on" in on["confirm_email"].detail
    assert off["confirm_email"].status == "ok"


def test_an_unreadable_auth_setting_is_information_not_a_failure(migrations):
    def broken(url, key):
        raise ConnectionError("no route")

    check = _run(_Client(ADMIN), supabase_dir=migrations, get_json=broken)["confirm_email"]

    assert check.status == "info"


def test_the_service_key_is_sent_to_auth_settings_but_never_shown(migrations):
    seen = {}

    def get(url, key):
        seen.update(url=url, key=key)
        return {"mailer_autoconfirm": True}

    checks = _run(_Client(ADMIN), supabase_dir=migrations, get_json=get)

    assert seen == {"url": "https://proj.supabase.co/auth/v1/settings", "key": SECRET}
    assert all(SECRET not in c.detail for c in checks.values())


def test_no_model_key_fails_without_calling_the_model(migrations):
    def probe():
        raise AssertionError("no key, no call")

    check = _run(_Client(ADMIN), _settings(llm_api_key=""), migrations, probe=probe)["model"]

    assert check.status == "fail" and "LLM_API_KEY" in check.detail


def test_a_model_that_does_not_answer_fails_with_the_type_only(migrations):
    def probe():
        raise RuntimeError(f"401 for {SECRET}")

    check = _run(_Client(ADMIN), supabase_dir=migrations, probe=probe)["model"]

    assert check.status == "fail" and "RuntimeError" in check.detail and SECRET not in check.detail


def test_optional_keys_are_information_when_off_and_ok_when_on(migrations):
    off = _run(_Client(ADMIN), supabase_dir=migrations)
    on = _run(_Client(ADMIN), _settings(llm_api_key="k", github_token="t", github_repo="a/b"), migrations)

    assert off["search_by_meaning"].status == "info" and off["bug_reports"].status == "info"
    assert on["bug_reports"].status == "ok"


def test_the_action_is_for_admins_only(monkeypatch):
    monkeypatch.setattr("app.actions.doctor.run_checks", lambda client: [doctor.Check("database", "ok", "fine")])
    student = Context(user_id="u2", email=None, profile={"id": "u2", "role": "student", "status": "active"}, client=_Client())
    admin = Context(user_id="a1", email=None, profile={"id": "a1", "role": "admin", "status": "active"}, client=_Client())
    action = get_registry()["doctor"]

    with pytest.raises(HTTPException) as err:
        invoke(action, student, None)
    assert err.value.status_code == 403
    assert invoke(action, admin, None) == [{"name": "database", "status": "ok", "detail": "fine"}]
    assert not action.tool and not action.mcp and action.read_only
