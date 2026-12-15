"""The admin's first steps on an empty instance: where it stands, read from the instance itself."""

from __future__ import annotations

from ..auth import Context
from ..class_settings import read_settings
from ..config import get_settings
from .registry import action


def _count(client, table: str, **eq) -> int:
    query = client.table(table).select("id")
    for column, value in eq.items():
        query = query.eq(column, value)
    return len(query.execute().data)


@action(
    name="get_first_steps",
    read_only=True,
    description="Where a new instance stands for its admin: whether the class language was ever chosen, how many sections there are, how many people have joined, and the class code that lets someone join. Admin only.",
    method="GET",
    path="/first-steps",
    min_role="admin",
)
def get_first_steps(ctx: Context, params: None):
    client = ctx.client
    settings = read_settings(client)
    top_level = (
        client.table("nodes").select("id").is_("route_kind", "null").is_("parent_id", "null").execute().data
    )
    return {
        # A settings row exists once the admin has saved anything; the language is part of it.
        "language": bool(settings.get("updated_at")),
        "sections": len(top_level),
        "members": _count(client, "profiles"),
        "class_code": get_settings().class_code,
    }
