"""One check of an instance's state: the database, the migrations, the admin, the sign-up setting,
the model key and the optional keys. It is read-only and it spends one short model call.

    python -m app.doctor              print the checks; exit 1 if one fails
    GET /doctor (admin only)          the same checks, as JSON, for the admin's page

A check's status is "ok", "warn" (it works, but something is off), "fail" (the instance can't do its
job) or "info" (an optional feature is off, which is fine). Nothing a check reports includes a key.
"""

from __future__ import annotations

import logging
import sys
from dataclasses import asdict, dataclass
from typing import Any, Callable

from .config import Settings, get_settings
from .first_run import has_admin
from .migrate import default_supabase_dir

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Check:
    name: str
    status: str  # ok | warn | fail | info
    detail: str

    def as_dict(self) -> dict[str, str]:
        return asdict(self)


def _database(client) -> Check:
    try:
        client.table("profiles").select("id").limit(1).execute()
    except Exception as error:  # the message can carry the URL: the type is enough
        return Check("database", "fail", f"Cannot read Supabase ({type(error).__name__}). Check SUPABASE_URL and SUPABASE_SERVICE_KEY.")
    return Check("database", "ok", "Supabase answers.")


def _admin(client) -> Check:
    try:
        if has_admin(client):
            return Check("admin", "ok", "An admin exists.")
    except Exception as error:
        return Check("admin", "fail", f"Cannot look for an admin ({type(error).__name__}).")
    return Check("admin", "warn", "No admin yet. The setup link in the backend log makes one.")


def _migrations(settings: Settings, supabase_dir) -> Check:
    if not settings.supabase_db_url:
        return Check("migrations", "warn", "SUPABASE_DB_URL is not set, so the migrations are not checked.")
    from . import migrate  # the runner; psycopg is imported only when the database is reached

    try:
        files = migrate.migration_files(supabase_dir)
    except (OSError, ValueError) as error:
        return Check("migrations", "fail", f"Cannot read the migrations: {error}")
    try:
        db = migrate.PostgresDatabase(settings.supabase_db_url)
    except ImportError:
        return Check("migrations", "warn", "psycopg is not installed here, so the migrations are not checked.")
    except Exception as error:
        return Check("migrations", "fail", f"Cannot reach the database ({type(error).__name__}).")
    try:
        current = migrate.status(db, files)
    except Exception as error:
        return Check("migrations", "fail", f"Cannot read the migration record ({type(error).__name__}).")
    finally:
        db.close()
    if not current.ledger:
        return Check("migrations", "fail", "Not recorded yet. Run: python -m app.migrate baseline")
    if current.pending:
        names = ", ".join(m.name for m in current.pending)
        return Check("migrations", "fail", f"{len(current.pending)} pending ({names}). Run: python -m app.migrate")
    return Check("migrations", "ok", f"All {len(current.applied)} applied.")


def _sign_up_setting(settings: Settings, get_json: Callable[[str, str], dict[str, Any]]) -> Check:
    try:
        auth = get_json(f"{settings.supabase_url.rstrip('/')}/auth/v1/settings", settings.supabase_service_key)
    except Exception:
        return Check("confirm_email", "info", "Could not read the sign-up setting from Supabase Auth.")
    if "mailer_autoconfirm" not in auth:
        return Check("confirm_email", "info", "Supabase Auth did not say whether Confirm email is on.")
    if auth["mailer_autoconfirm"]:
        return Check("confirm_email", "ok", "Confirm email is off.")
    return Check("confirm_email", "warn", "Confirm email is on: a new account must confirm by email first. Turn it off in Supabase Auth.")


def _model(settings: Settings, probe: Callable[[], str]) -> Check:
    if not settings.llm_api_key:
        return Check("model", "fail", "LLM_API_KEY is not set: nothing can write notes or pages.")
    try:
        probe()
    except Exception as error:
        return Check("model", "fail", f"{settings.llm_model} did not answer ({type(error).__name__}). Check LLM_API_KEY and LLM_BASE_URL.")
    return Check("model", "ok", f"{settings.llm_model} answers.")


def _optional(settings: Settings) -> list[Check]:
    def on(ok: bool, name: str, yes: str, no: str) -> Check:
        return Check(name, "ok" if ok else "info", yes if ok else no)

    return [
        on(bool(settings.embedding_api_key), "search_by_meaning", "On.", "Off: the chat and search match words."),
        on(bool(settings.vision_model and settings.vision_base_url), "vision", "On.", "Off: attached photos stay unread."),
        on(bool(settings.web_model and settings.web_base_url), "web_model", "On.", "Off: the main model writes the pages."),
        on(bool(settings.github_token and settings.github_repo), "bug_reports", "On: genuine reports become issues.", "Off: judged reports wait for an admin."),
    ]


def _probe_model() -> str:
    from .agents.client import get_llm  # the same client the pass uses

    return get_llm().complete_text("Answer with one word.", "Say OK.")


def _get_json(url: str, service_key: str) -> dict[str, Any]:
    import httpx

    response = httpx.get(url, headers={"apikey": service_key}, timeout=10)
    response.raise_for_status()
    return response.json()


def run_checks(
    client,
    settings: Settings | None = None,
    *,
    supabase_dir=None,
    get_json: Callable[[str, str], dict[str, Any]] = _get_json,
    probe: Callable[[], str] = _probe_model,
) -> list[Check]:
    """The checks, in the order the admin reads them. The arguments after `settings` are for tests."""
    settings = settings or get_settings()
    supabase_dir = supabase_dir or default_supabase_dir()
    return [
        _database(client),
        _admin(client),
        _migrations(settings, supabase_dir),
        _sign_up_setting(settings, get_json),
        _model(settings, probe),
        *_optional(settings),
    ]


def main() -> int:
    from .supabase_client import get_client

    checks = run_checks(get_client())
    for check in checks:
        print(f"{check.status:5} {check.name}: {check.detail}")
    return 1 if any(c.status == "fail" for c in checks) else 0


if __name__ == "__main__":
    sys.exit(main())
