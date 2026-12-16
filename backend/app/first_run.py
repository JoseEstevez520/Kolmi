"""The first admin, by a setup token instead of by being first to sign up.

While an instance has no admin, the backend logs a setup link that carries the token (SETUP_TOKEN,
which the installer writes; without one, a token made for this run). Signing up with the token makes
the account the admin; signing up without it makes a student. Once an admin exists the link is no
longer printed and the token does nothing, so an instance with an admin is unaffected.
"""

from __future__ import annotations

import hmac
import logging
import secrets
from functools import lru_cache

from .config import get_settings, web_public_url

log = logging.getLogger(__name__)


@lru_cache
def _run_token() -> str:
    # Made once per process, when SETUP_TOKEN is not set: the link logged at start is the one that works.
    return secrets.token_urlsafe(16)


def setup_token() -> str:
    return get_settings().setup_token or _run_token()


def token_matches(given: str | None) -> bool:
    """Whether a presented token is the setup token. Compared in constant time."""
    return bool(given) and hmac.compare_digest(given.encode(), setup_token().encode())


def has_admin(client) -> bool:
    rows = client.table("profiles").select("id").eq("role", "admin").limit(1).execute().data
    return bool(rows)


def announce(client) -> bool:
    """Log the setup link while no admin exists. Returns whether it did."""
    if has_admin(client):
        return False
    settings = get_settings()
    base = web_public_url(settings.public_url) or "<the web address>"
    log.warning("No admin yet. Open %s/register?setup=%s and sign up there to become the admin.", base, setup_token())
    return True
