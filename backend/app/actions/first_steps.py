"""The admin's first steps on an empty instance: where it stands, a class's starting structure
drafted from a line about it, and building it once the admin confirms.

The draft goes through the chat's proposal mechanism (a `chat_proposals` row, confirmed or
cancelled with `/chat/confirm` and `/chat/cancel`), so there is one way to propose a change and
the same card to decide on it.
"""

from __future__ import annotations


from fastapi import HTTPException
from pydantic import BaseModel, Field, field_validator, model_validator

from ..agents import get_chat_llm
from ..agents.structure import propose_structure
from ..auth import Context
from ..class_settings import class_language, read_settings
from ..config import get_settings
from .chat import _proposal
from .content import _next_position
from .registry import action
from .settings import TIME, UpdateSettingsParams, update_settings

MAX_SECTIONS = 12
MAX_PAGES = 12
MAX_SLOTS = 40


class StructurePage(BaseModel):
    title: str = Field(..., min_length=1, max_length=80, description="Short, as the sidebar shows it.")
    description: str = Field("", max_length=400, description="One line on what the page covers.")


class StructureSection(BaseModel):
    title: str = Field(..., min_length=1, max_length=80, description="Short, as the sidebar shows it.")
    description: str = Field("", max_length=400, description="One line on what the section covers. The AI reads it to decide where notes go.")
    pages: list[StructurePage] = Field(default_factory=list, max_length=MAX_PAGES, description="The topics inside it, in order.")


class StructureSlot(BaseModel):
    section: str = Field(..., description="The exact title of a section or page in this same call.")
    day: int = Field(..., ge=1, le=7, description="The weekday, 1 Monday to 7 Sunday.")
    start_time: str = Field(..., description="When it starts, HH:MM.")
    end_time: str = Field(..., description="When it ends, HH:MM.")

    @field_validator("start_time", "end_time")
    @classmethod
    def _time(cls, value: str) -> str:
        if not TIME.match(value):
            raise ValueError("times are HH:MM, from 00:00 to 23:59")
        return value

    @model_validator(mode="after")
    def _order(self):
        if self.end_time <= self.start_time:
            raise ValueError("a slot ends after it starts")
        return self


class BuildClassStructureParams(BaseModel):
    sections: list[StructureSection] = Field(..., min_length=1, max_length=MAX_SECTIONS, description="The top-level sections to add after the ones that exist, each with its pages.")
    slots: list[StructureSlot] = Field(default_factory=list, max_length=MAX_SLOTS, description="Weekly timetable slots for those sections or pages. Only when the hours are known.")

    @model_validator(mode="after")
    def _slots_point_at_the_tree(self):
        titles = {s.title.strip().lower() for s in self.sections}
        titles |= {p.title.strip().lower() for s in self.sections for p in s.pages}
        for slot in self.slots:
            if slot.section.strip().lower() not in titles:
                raise ValueError(f'the slot for "{slot.section}" names no section or page of this call')
        return self


class FirstStepsParams(BaseModel):
    pass


class SuggestStructureParams(BaseModel):
    description: str = Field(..., min_length=3, max_length=1500, description="What the class is: the subject, its units and, if known, its hours.")


def _count(client, table: str, **eq) -> int:
    query = client.table(table).select("id")
    for column, value in eq.items():
        query = query.eq(column, value)
    return len(query.execute().data)


@action(
    name="get_first_steps",
    read_only=True,
    description="Where a new instance stands for its admin: whether the class language was ever chosen, how many sections and timetable slots there are, how many people have joined, and the class code that lets someone join. Admin only.",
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
        "slots": _count(client, "schedule_events"),
        "members": _count(client, "profiles"),
        "class_code": get_settings().class_code,
    }


def _day_index(days: list[int], day: int) -> int:
    return days.index(day)


def _fit_timetable(ctx: Context, slots: list[StructureSlot]) -> list[int]:
    """Switch the timetable on and make it hold the slots' days and hours. Slots already there
    keep their weekday when a day is added before theirs. Returns the days now in use."""
    settings = read_settings(ctx.client)
    old_days = settings["schedule_days"]
    days = sorted(set(old_days) | {s.day for s in slots})
    if days != old_days:
        events = ctx.client.table("schedule_events").select("id, day").execute().data
        for event in events:
            if 0 <= event["day"] < len(old_days):
                new = days.index(old_days[event["day"]])
                if new != event["day"]:
                    ctx.client.table("schedule_events").update({"day": new}).eq("id", event["id"]).execute()
    patch: dict = {"schedule_enabled": True, "schedule_days": days}
    start = min([settings["schedule_start"], *(s.start_time for s in slots)])
    end = max([settings["schedule_end"], *(s.end_time for s in slots)])
    if start != settings["schedule_start"]:
        patch["schedule_start"] = start
    if end != settings["schedule_end"]:
        patch["schedule_end"] = end
    update_settings(ctx, UpdateSettingsParams(**patch))
    return days


@action(
    name="build_class_structure",
    tool=True,
    description=(
        "Create a class's starting structure in one go: several top-level sections, each with its "
        "pages, and optionally the weekly timetable slots for them. Use it to set up a whole "
        "subject or a new class, not for one section or page (create_node does that). Admin "
        "only. The sections are added after the ones that exist and show on the home screen; "
        "pages start empty. A slot names a section or page of this same call by its title and "
        "the weekday (1 Monday to 7 Sunday); the timetable is switched on and widened to fit it."
    ),
    params=BuildClassStructureParams,
    path="/first-steps/build",
    min_role="admin",
)
def build_class_structure(ctx: Context, params: BuildClassStructureParams):
    client = ctx.client
    position = _next_position(client, None)
    made: dict[str, int] = {}
    pages = 0
    for index, section in enumerate(params.sections):
        row = client.table("nodes").insert(
            {
                "parent_id": None,
                "kind": "section",
                "title": section.title.strip(),
                "description": section.description.strip(),
                "position": position + index,
                "on_home": True,
            }
        ).execute().data[0]
        made.setdefault(section.title.strip().lower(), row["id"])
        for place, page in enumerate(section.pages):
            made_page = client.table("nodes").insert(
                {
                    "parent_id": row["id"],
                    "kind": "page",
                    "title": page.title.strip(),
                    "description": page.description.strip(),
                    "position": place,
                }
            ).execute().data[0]
            made.setdefault(page.title.strip().lower(), made_page["id"])
            pages += 1

    if params.slots:
        days = _fit_timetable(ctx, params.slots)
        for slot in params.slots:
            client.table("schedule_events").insert(
                {
                    "node_id": made[slot.section.strip().lower()],
                    "day": _day_index(days, slot.day),
                    "start_time": slot.start_time,
                    "end_time": slot.end_time,
                }
            ).execute()
    return {"sections": len(params.sections), "pages": pages, "slots": len(params.slots)}


@action(
    name="suggest_class_structure",
    description=(
        "Draft a class's sections, pages and timetable from a line about it, and keep the draft as "
        "a proposal for the admin to edit, confirm or cancel. Nothing is created until they "
        "confirm. Admin only; it spends a model call."
    ),
    params=SuggestStructureParams,
    path="/first-steps/suggest",
    min_role="admin",
)
def suggest_class_structure(ctx: Context, params: SuggestStructureParams):
    client = ctx.client
    description = params.description.strip()
    existing = [
        n["title"]
        for n in client.table("nodes").select("title").is_("route_kind", "null").is_("parent_id", "null").execute().data
    ]
    try:
        draft = propose_structure(
            get_chat_llm(),
            description,
            params_model=BuildClassStructureParams,
            language=class_language(client),
            existing=existing,
            schedule=read_settings(client),
        )
    except Exception as exc:
        raise HTTPException(502, "The AI couldn't draft the class. Try again, or say more about it.") from exc

    # A proposal hangs from a chat message; this one keeps what the admin asked.
    message = (
        client.table("chat_messages")
        .insert({"user_id": ctx.user_id, "question": description, "answer": "", "sources": []})
        .execute()
        .data[0]
    )
    row = (
        client.table("chat_proposals")
        .insert(
            {
                "message_id": message["id"],
                "user_id": ctx.user_id,
                "tool": "build_class_structure",
                "args": draft.model_dump(mode="json"),
            }
        )
        .execute()
        .data[0]
    )
    return _proposal(row)
