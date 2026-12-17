from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Backend configuration, read from the environment (or backend/.env)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    supabase_url: str
    supabase_service_key: str
    class_code: str
    cors_origins: str = "http://localhost:5173"
    # The session pooler URI of the database, for the migrations (app/migrate.py) and the doctor's
    # migration check. Empty, the migrations must be run another way and the doctor can't check them.
    supabase_db_url: str = ""
    # The first admin's key (app/first_run.py): while no admin exists, whoever signs up with it becomes
    # the admin. The installer writes one; empty, the backend makes one for the run and logs it.
    setup_token: str = ""

    # The language the AI writes the shared notes and pages in, until an admin sets it in the
    # admin panel (stored in the `settings` table). A code from app/class_settings.LANGUAGES.
    class_language: str = "en"

    # The daily pass. Any OpenAI-compatible endpoint works; DeepSeek is the default.
    llm_api_key: str = ""
    llm_base_url: str = "https://api.deepseek.com"
    llm_model: str = "deepseek-flash"
    # Optional vision endpoint for images attached to notes. Without it images remain unread.
    vision_model: str = ""
    vision_base_url: str = ""
    vision_api_key: str = ""
    # The chat's own model, optional: a student waits on it, so a faster one may suit it better
    # than the pass's. Same endpoint and key as above; empty, the chat uses `llm_model`.
    chat_model: str = ""
    # Inline note assistance can use a faster model on the same endpoint.
    note_model: str = ""
    note_reasoning_effort: str | None = None
    # Whether the chat's model reasons before it answers (DeepSeek's `thinking`). Off by default:
    # most of a 10 to 25 second answer was reasoning, and the chat's answers are short.
    chat_thinking: bool = False

    # Whether the main model reasons before it writes a page, a note or a verdict. On by default,
    # as it always was; off, DeepSeek answers without the reasoning it bills as output.
    llm_thinking: bool = True

    # The course generator (app/courses): a model for each of its four agents, on the same
    # endpoint and key, and the one that draws its visuals. Each empty one falls back to
    # `course_model`, then to the chat's model (the fast one), then to `llm_model`.
    course_model: str = ""
    course_config_model: str = ""
    course_plan_model: str = ""
    course_screens_model: str = ""
    course_review_model: str = ""
    course_draw_model: str = ""
    # Whether those models reason first (DeepSeek's `thinking`). Off: cheaper and faster.
    course_thinking: bool = False

    # The web model, optional: it writes the pages as OpenUI Lang, and when it fails, or isn't
    # set, the model above writes them instead. Any OpenAI-compatible endpoint. web_prompt is
    # "full" (the whole catalogue) or "gateway" for an endpoint that builds the prompt from a
    # short config block, as the OpenUI Gateway does.
    web_api_key: str = ""
    web_base_url: str = ""
    web_model: str = ""
    web_prompt: Literal["full", "gateway"] = "full"

    # Search by meaning (app/rag), optional: without a key the chat and search_pages match words,
    # as they always have. Any OpenAI-compatible embeddings endpoint; DeepSeek has none.
    embedding_api_key: str = ""
    embedding_base_url: str = "https://api.openai.com/v1"
    embedding_model: str = "text-embedding-3-small"

    # The voice that narrates generated videos (app/video/voice.py). `video_voice_provider`
    # picks "piper" (local, default), "google" (Google Cloud Text-to-Speech), "monid" (a Monid
    # speech tool) or "fake" (tests). Each provider's keys are optional; an empty one leaves the
    # provider unconfigured, and picking it raises a clear error naming the missing setting.
    video_voice_provider: str = "piper"

    # Piper: a local neural voice. `piper_voice_dir` is the directory that holds the voice's
    # .onnx model and its .onnx.json config (scripts/fetch_voice.py downloads it). The engine is
    # GPL-3.0 and the es_ES-davefx-medium voice is CC0; see docs/video-voice.md.
    piper_voice_dir: str = ""
    piper_voice_name: str = "es_ES-davefx-medium"

    # Google Cloud Text-to-Speech: an API key for the REST API. `google_tts_voice` names a
    # Standard or Neural2 voice; empty, one is picked from the narration language.
    google_tts_api_key: str = ""
    google_tts_voice: str = ""

    # Monid (https://monid.ai): one speech tool through its REST API. `monid_api_key` is the
    # Bearer key; `monid_provider` and `monid_endpoint` name the tool, `monid_voice_id` the voice
    # it should use (empty for the tool's default).
    monid_api_key: str = ""
    monid_provider: str = "elevenlabs"
    monid_endpoint: str = "text-to-speech"
    monid_voice_id: str = ""

    # Bug reports (app/bugs.py), optional: a token that may write issues on one repo (nothing
    # else), and that repo as owner/name. Without them a judged report waits for an admin.
    # Dedicated checkout of an operator-owned private repository; empty disables backups.
    backup_repo_path: str = ""

    github_token: str = ""
    github_repo: str = ""

    # When on, every page of a route is open, instead of each one opening when the one before is done.
    routes_unlock_all: bool = False

    # Sign in over OAuth for chat apps on /mcp (app/mcp_server.py, docs/mcp.md), off by default.
    # When on, /mcp accepts Supabase OAuth 2.1 access tokens alongside personal `kolmi_...` tokens
    # and serves RFC 9728 protected-resource metadata. PUBLIC_URL is the canonical public API base
    # (e.g. https://class.example.com/api behind the Docker proxy, or http://localhost:8000
    # directly); the MCP URL is PUBLIC_URL + "/mcp". Empty, the request's origin is used.
    mcp_oauth_enabled: bool = False
    public_url: str = ""

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


def web_public_url(public_url: str) -> str:
    """The web app address from PUBLIC_URL, which is the public API base (often ending in /api)."""
    base = public_url.strip().rstrip("/")
    for suffix in ("/mcp", "/api"):
        if base.endswith(suffix):
            base = base[: -len(suffix)]
    return base


@lru_cache
def get_settings() -> Settings:
    return Settings()
