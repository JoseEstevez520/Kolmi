from datetime import datetime, timezone

from fastapi import HTTPException
from postgrest.exceptions import APIError
from pydantic import BaseModel

from ..auth import Context, forget_profile
from ..avatars import with_avatar
from ..config import get_settings
from ..first_run import has_admin, token_matches
from .registry import action


class RegisterProfileParams(BaseModel):
    code: str
    name: str
    # Only while the instance has no admin: the token from the setup link makes this sign-up the admin.
    setup_token: str | None = None


@action(
    name="get_profile",
    read_only=True,
    any_status=True,
    description="Get the current user's profile. 404 if it doesn't exist yet.",
    method="GET",
    path="/profile",
)
def get_profile(ctx: Context, params: None):
    if not ctx.profile:
        raise HTTPException(404, "Profile not found")
    return with_avatar(ctx.profile)


@action(
    name="register_profile",
    description="Create the current user's profile using the class code.",
    params=RegisterProfileParams,
    path="/register",
    any_status=True,
)
def register_profile(ctx: Context, params: RegisterProfileParams):
    if ctx.profile:
        raise HTTPException(409, "Profile already exists")
    if params.code != get_settings().class_code:
        raise HTTPException(403, "Wrong class code")

    # The setup token makes the first admin. Given wrong while there is no admin, it says so; once
    # an admin exists a stale link is just a sign-up as a student.
    admin = token_matches(params.setup_token)
    if params.setup_token and not admin and not has_admin(ctx.client):
        raise HTTPException(403, "Wrong setup token")

    # The database decides the role and status, in one step under a lock: with the setup token and no
    # admin, this sign-up becomes the admin, let in at once; anyone else is a student, pending while
    # the class asks for approval. Two sign-ups at once can't both be the admin.
    try:
        created = (
            ctx.client.rpc(
                "sign_up_profile",
                {"p_id": ctx.user_id, "p_name": params.name, "p_admin": admin},
            )
            .execute()
            .data
        )
    except APIError as exc:
        if exc.code == "23505":  # the same account signing up twice at once
            raise HTTPException(409, "Profile already exists") from exc
        raise
    return created[0] if isinstance(created, list) else created


@action(
    name="finish_first_run",
    description="Mark the current user's first steps (their first note and connecting their AI) as done or skipped, so the app doesn't offer them again.",
    method="PUT",
    path="/profile/first-run",
)
def finish_first_run(ctx: Context, params: None):
    done_at = (ctx.profile or {}).get("first_run_done_at")
    if not done_at:
        done_at = datetime.now(timezone.utc).isoformat()
        ctx.client.table("profiles").update({"first_run_done_at": done_at}).eq("id", ctx.user_id).execute()
        # The cached profile carries it: forget it so the next read shows the change.
        forget_profile(ctx.user_id)
    return {"first_run_done_at": done_at}


@action(
    name="get_mcp_connection",
    read_only=True,
    description="How the member's own AI connects to this instance: the address of its MCP, and whether chat apps can sign in over OAuth instead of using a personal token.",
    method="GET",
    path="/mcp-connection",
)
def get_mcp_connection(ctx: Context, params: None):
    settings = get_settings()
    public = settings.public_url.strip().rstrip("/")
    oauth = bool(settings.mcp_oauth_enabled and public)
    url = None
    if public:
        url = public if public.endswith("/mcp") else f"{public}/mcp"
    return {"oauth": oauth, "url": url}
