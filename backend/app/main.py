import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .actions import get_registry  # noqa: F401  (imports the action modules)
from .api import register_routes
from .chat_api import router as chat_router
from .config import get_settings
from .explore_api import router as explore_router
from .first_run import announce
from .supabase_client import get_client
from .export_api import router as export_router
from .avatar_api import router as avatar_router
from .files_api import router as files_router
from .mcp_server import metadata_routes as mcp_metadata_routes
from .mcp_server import route as mcp_route
from .mcp_server import running as mcp_running


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # While the instance has no admin, the setup link goes to the log. A database that can't be
    # reached now doesn't stop the API: it says so, as the doctor does.
    try:
        announce(get_client())
    except Exception:
        log.warning("Could not check for an admin at start", exc_info=True)
    # The MCP transport's task group runs for as long as the app does.
    async with mcp_running():
        yield


log = logging.getLogger(__name__)

app = FastAPI(title="Kolmi API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_routes(app)
app.include_router(chat_router)
app.include_router(explore_router)
app.include_router(avatar_router)
app.include_router(files_router)
app.include_router(export_router)
# Anyone's own AI, with a personal token or (when enabled) OAuth: see app/mcp_server.py and docs/mcp.md.
app.router.routes.extend(mcp_metadata_routes())
app.router.routes.append(mcp_route())


@app.get("/health")
def health() -> dict[str, bool]:
    return {"ok": True}
