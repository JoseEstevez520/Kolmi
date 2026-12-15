"""The instance's check (app/doctor.py), for the admin's page. Admins only, and never a tool: it
spends a model call and says things about the server that a chat has no use for."""

from ..auth import Context
from ..doctor import run_checks
from ..supabase_client import get_client
from .registry import action


@action(
    name="doctor",
    read_only=True,
    min_role="admin",
    description="Check the instance: Supabase, the migrations, an admin, the sign-up setting, the model key and the optional keys.",
    method="GET",
    path="/doctor",
)
def doctor(ctx: Context, params: None):
    return [check.as_dict() for check in run_checks(ctx.client or get_client())]
