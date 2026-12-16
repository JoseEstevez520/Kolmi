"""The streaming Explore route: SSE events as one JSON object per data line."""

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from .actions.explore import ExploreStreamParams, stream_explore
from .auth import Context, get_context

router = APIRouter()


@router.post("/explore/stream")
def explore_stream(params: ExploreStreamParams, ctx: Context = Depends(get_context)):
    return StreamingResponse(
        stream_explore(ctx, params),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
