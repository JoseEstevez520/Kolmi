from fastapi import HTTPException
from pydantic import BaseModel, Field, ValidationError

from ..agents.client import get_llm
from ..agents.video import plan_video
from ..auth import Context
from .registry import action


class PlanVideoParams(BaseModel):
    node_id: int = Field(..., description="ID of the page whose material the video should explain.")
    instruction: str = Field("", max_length=1000, description="Optional teaching goal or emphasis for the video.")


@action(
    name="plan_educational_video",
    description="Draft a narrated video plan from a page's course material. Returns scenes and OpenUI visuals, not a rendered video. Admin only; uses the configured model.",
    params=PlanVideoParams,
    min_role="admin",
    read_only=True,
    tool=True,
    mcp=True,
)
def plan_educational_video(ctx: Context, params: PlanVideoParams):
    rows = ctx.client.table("nodes").select("id, kind, title, content_md").eq("id", params.node_id).limit(1).execute().data
    if not rows:
        raise HTTPException(404, "Page not found; use list_nodes to find it")
    row = rows[0]
    content = row.get("content_md") or ""
    if row.get("kind") != "page" or not content.strip():
        raise HTTPException(422, "Choose a page with Markdown course material")
    if len(content) > 50000:
        raise HTTPException(422, "The page is too long to draft a video; choose a shorter page")
    try:
        return plan_video(get_llm(), title=row["title"], content=content, instruction=params.instruction).model_dump()
    except (ValidationError, ValueError) as exc:
        raise HTTPException(502, "The video model returned an invalid plan; try again") from exc
