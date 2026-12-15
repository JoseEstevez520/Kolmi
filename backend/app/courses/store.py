"""What the course chain reads and writes, in one place, so the tests can hand it a fake."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Protocol

from ..class_settings import class_language
from ..store import SupabaseStore

# How much of a student's own material Config reads: the latest, which is what they are on.
NOTES_READ = 30
QUESTIONS_READ = 30
NOTE_CHARS = 600


class CourseStore(Protocol):
    def language(self) -> str: ...

    def tree(self) -> list[dict[str, Any]]:
        """The class's notes tree (no Routes), without the pages' text."""
        ...

    def page(self, node_id: int) -> dict[str, Any] | None: ...

    def student_notes(self, user_id: str) -> list[dict[str, Any]]:
        """The student's latest notes, newest first: {content, node_id}."""
        ...

    def student_questions(self, user_id: str) -> list[str]:
        """What the student asked the chat lately, newest first."""
        ...

    def student_agent(self, user_id: str) -> bool:
        """Whether the student has an AI agent of their own on Kolmi's MCP: a token not revoked
        that has been used."""
        ...

    def update_run(self, run_id: int, **fields: Any) -> None: ...

    def save_course(
        self,
        *,
        run_id: int,
        user_id: str,
        title: str,
        description: str,
        pages: list[dict[str, Any]],
        exercises: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Write the course as a Route: {route_id, first_page_id}. Each page is
        {title, kind, data, text}; `exercises` are the long exercises' projects, by key."""
        ...

    def log(self, *, user_id: str, node_id: int | None, action: str, reason: str) -> None: ...


class SupabaseCourseStore:
    def __init__(self, client) -> None:
        self.client = client
        self._store = SupabaseStore(client)

    def language(self) -> str:
        return class_language(self.client)

    def tree(self) -> list[dict[str, Any]]:
        return self._store.nodes()

    def page(self, node_id: int) -> dict[str, Any] | None:
        return self._store.page(node_id)

    def student_notes(self, user_id: str) -> list[dict[str, Any]]:
        rows = (
            self.client.table("notes")
            .select("content, node_id")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .limit(NOTES_READ)
            .execute()
            .data
        )
        return [{**r, "content": (r.get("content") or "")[:NOTE_CHARS]} for r in rows if (r.get("content") or "").strip()]

    def student_questions(self, user_id: str) -> list[str]:
        rows = (
            self.client.table("chat_messages")
            .select("question")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .limit(QUESTIONS_READ)
            .execute()
            .data
        )
        return [r["question"][:NOTE_CHARS] for r in rows if (r.get("question") or "").strip()]

    def student_agent(self, user_id: str) -> bool:
        rows = (
            self.client.table("api_tokens")
            .select("id")
            .eq("user_id", user_id)
            .is_("revoked_at", "null")
            .not_.is_("last_used_at", "null")
            .limit(1)
            .execute()
            .data
        )
        return bool(rows)

    def update_run(self, run_id: int, **fields: Any) -> None:
        if fields.get("status") in ("done", "failed"):
            fields["finished_at"] = datetime.now(UTC).isoformat()
        self.client.table("course_runs").update(fields).eq("id", run_id).execute()

    def _insert(self, **fields: Any) -> int:
        return self.client.table("nodes").insert(fields).execute().data[0]["id"]

    def save_course(
        self,
        *,
        run_id: int,
        user_id: str,
        title: str,
        description: str,
        pages: list[dict[str, Any]],
        exercises: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        key = f"course-{run_id}"
        # The long exercises' projects live on the Route, where get_route_exercise reads them.
        extra = {"route_data": {"exercises": exercises}} if exercises else {}
        route_id = self._insert(
            parent_id=None, kind="section", route_kind="route", route_key=key, title=title,
            description=description, position=0, **extra,
        )
        first = None
        for n, page in enumerate(pages, start=1):
            topic_id = self._insert(
                parent_id=route_id, kind="section", route_kind="topic", route_key=f"{key}/s{n}",
                title=page["title"], position=n,
            )
            page_id = self._insert(
                parent_id=topic_id, kind="page", route_kind=page["kind"], route_key=f"{key}/{n}",
                title=page["title"], position=1, route_data=page["data"], content_md=page["text"],
            )
            first = first or page_id
        return {"route_id": route_id, "first_page_id": first}

    def log(self, *, user_id: str, node_id: int | None, action: str, reason: str) -> None:
        self.client.table("ai_log").insert(
            {"node_id": node_id, "action": action, "reason": reason, "user_id": user_id, "source": "web"}
        ).execute()
