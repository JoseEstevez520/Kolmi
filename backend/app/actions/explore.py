"""Explore mode's actions and its streamed path.

Every action is registered once and checked through `invoke` like the rest; the stream route
uses the same action params so role and params are checked once before events start.
"""

from __future__ import annotations

from typing import Any, Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

from ..auth import Context
from ..explore import agent
from ..explore import prefetch
from ..explore import stream as explore_stream
from ..explore.store import ExploreStore, merge_prefs, session_to_web, view_to_web
from .registry import action, check, get_action

Gesture = Literal["start", "deeper", "beside", "compare", "what_if", "rewrite", "asked", "ghost"]


class Piece(BaseModel):
    kind: Literal["block", "related", "span"] = Field(
        "block", description="What was selected: a top-level block, a related item or a text span."
    )
    ref: str = Field("", description="OpenUI statement name or related item title.")
    text: str = Field("", description="The selected text.")
    grain: str = Field(
        "", max_length=40, description="The fine part clicked inside a block: cell, item, node, bar, card, step, text…"
    )
    locator: str = Field("", max_length=240, description="Where that part sits in the statement, such as r0:c1 or item 2.")
    label: str = Field("", max_length=160, description="A short label for the selected part.")


class GhostInput(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    title: str = ""
    icon: str = ""
    region: str = ""
    relation: str = "related"
    from_view: str | None = Field(default=None, alias="from")


class AskAnswer(BaseModel):
    value: str | bool = Field(..., description="The value of the chosen ask option.")


class ExploreSessionParams(BaseModel):
    session_id: str = Field(..., description="An Explore session id.")


class ExploreStartParams(BaseModel):
    topic: str = Field(..., min_length=1, max_length=500, description="What the person wants to explore.")
    prefs: dict[str, Any] | None = Field(
        default=None, description="Optional preferences from the first setup, merged with their default."
    )


class ExploreStepParams(BaseModel):
    session_id: str = Field(..., description="The Explore session.")
    from_view_id: str | None = Field(
        default=None, description="The view in focus; left out, the latest one in the trail."
    )
    gesture: Gesture = Field(..., description="How the next view grows from the current one.")
    piece: Piece | None = Field(default=None, description="The selected piece, when a gesture acts on one.")
    text: str | None = Field(default=None, max_length=4000, description="What the person typed.")
    compare_with: str | None = Field(default=None, description="The other view id to compare with.")
    ghost: GhostInput | None = Field(default=None, description="The ghost topic being opened.")
    answer: AskAnswer | None = Field(
        default=None, description="Answer to the current view's ask, one of its option values."
    )
    dwell_ms: int | None = Field(
        default=None, ge=0, description="Time spent on the view being left, in milliseconds."
    )
    skipped_by_back: int | None = Field(
        default=None, ge=0, description="Views left with Back so far in this session."
    )


class ExplorePrefetchParams(BaseModel):
    session_id: str = Field(..., description="The Explore session.")
    from_view_id: str | None = Field(
        default=None, description="The view in focus; left out, the latest one in the trail."
    )
    gesture: Literal["deeper", "beside", "ghost"] = Field(
        ..., description="The likely next gesture to warm."
    )
    piece: Piece | None = Field(default=None, description="The selected piece, when one is involved.")
    ghost: GhostInput | None = Field(default=None, description="The ghost topic being warm-opened.")


class ExploreCardParams(BaseModel):
    session_id: str = Field(..., description="The Explore session.")
    view_id: str = Field(..., description="The view whose concept was clicked.")
    concept: str = Field(..., max_length=120, description="The concept slug or title clicked.")
    context: str = Field(default="", max_length=4000, description="The paragraph around the concept.")


class ExploreClickParams(BaseModel):
    session_id: str = Field(..., description="The Explore session.")
    view_id: str = Field(..., description="The view where the click happened.")
    key: str = Field(..., max_length=240, description="The offered key that was clicked.")
    kind: str = Field(default="", max_length=40, description="concept, related, ghost or piece.")
    label: str = Field(default="", max_length=200, description="A readable label for the click.")


class ExplorePredictStatsParams(BaseModel):
    session_id: str | None = Field(default=None, description="Limit the hit rate to one session.")


class ExploreKnownParams(BaseModel):
    view_id: str = Field(..., description="The Explore view.")
    known: bool = Field(..., description="Whether the person already knows this branch.")


class ExplorePrefsParams(BaseModel):
    prefs: dict[str, Any] = Field(..., description="Partial preferences to merge into the person's defaults.")


class ExploreDeleteParams(BaseModel):
    session_id: str = Field(..., description="The Explore session to delete.")


class ExploreStreamParams(BaseModel):
    session_id: str | None = Field(default=None, description="Required unless gesture is start.")
    from_view_id: str | None = Field(default=None, description="The view in focus.")
    gesture: Gesture = Field(..., description="How the next view grows from the current one.")
    piece: Piece | None = Field(default=None, description="The selected piece.")
    text: str | None = Field(default=None, max_length=4000, description="What the person typed.")
    compare_with: str | None = Field(default=None, description="The other view id to compare with.")
    ghost: GhostInput | None = Field(default=None, description="The ghost topic being opened.")
    answer: AskAnswer | None = Field(
        default=None, description="Answer to the current view's ask, one of its option values."
    )
    dwell_ms: int | None = Field(
        default=None, ge=0, description="Time spent on the view being left, in milliseconds."
    )
    skipped_by_back: int | None = Field(
        default=None, ge=0, description="Views left with Back so far in this session."
    )
    topic: str | None = Field(default=None, max_length=500, description="Required when gesture is start.")
    prefs: dict[str, Any] | None = Field(default=None, description="Preferences sent with a start.")


def _owned_session(ctx: Context, session_id: str):
    store = ExploreStore(ctx.client, ctx.user_id)
    session = store.get_session(session_id)
    if session is None:
        raise HTTPException(404, "There is no Explore session with that id")
    return store, session


@action(
    name="explore_sessions",
    description="The person's Explore sessions, newest first: id, topic, when they started and how many views each has.",
    method="GET",
    read_only=True,
)
def explore_sessions(ctx: Context, params: None):
    return ExploreStore(ctx.client, ctx.user_id).list_sessions()


@action(
    name="explore_session",
    description="One of the person's Explore sessions with all of its views, for the map and trail. Private to its author.",
    params=ExploreSessionParams,
    method="GET",
    read_only=True,
)
def explore_session(ctx: Context, params: ExploreSessionParams):
    store, session = _owned_session(ctx, params.session_id)
    views = store.views_for(session["id"])
    return {
        "session": session_to_web(session),
        "views": [view_to_web(view) for view in views],
    }


@action(
    name="explore_start",
    description="Start an Explore session from a topic and generate its first view (non-streaming path).",
    params=ExploreStartParams,
)
def explore_start(ctx: Context, params: ExploreStartParams):
    store = ExploreStore(ctx.client, ctx.user_id)
    result = agent.start(ctx, store, topic=params.topic, prefs=params.prefs)
    return {
        "session": session_to_web(result.session),
        "view": view_to_web(result.view),
    }


@action(
    name="explore_step",
    description="Grow or change an Explore view with a gesture, piece, text, comparison or ghost (non-streaming path).",
    params=ExploreStepParams,
)
def explore_step(ctx: Context, params: ExploreStepParams):
    store = ExploreStore(ctx.client, ctx.user_id)
    result = agent.step(ctx, store, params)
    out: dict[str, Any] = {"view": view_to_web(result.view)}
    if result.replaced:
        out["replaced"] = True
    return out


@action(
    name="explore_prefetch",
    description="Warm the plan for a likely next Explore view (a hovered related item or ghost) in the background.",
    params=ExplorePrefetchParams,
)
def explore_prefetch(ctx: Context, params: ExplorePrefetchParams):
    store = ExploreStore(ctx.client, ctx.user_id)
    run = agent.prepare_step(ctx, store, params)
    return prefetch.start(run)


@action(
    name="explore_card",
    description="Read a concept's pre-warmed Explore card, when the predictor already built it; otherwise null and the normal stream answers.",
    params=ExploreCardParams,
)
def explore_card(ctx: Context, params: ExploreCardParams):
    store, session = _owned_session(ctx, params.session_id)
    view = store.get_view(params.view_id)
    if view is None or str(view.get("session_id")) != str(session["id"]):
        raise HTTPException(404, "There is no such view in this Explore session")
    text = prefetch.take_card(
        str(ctx.user_id), str(session["id"]), str(params.view_id), params.concept
    )
    return {"text": text}


@action(
    name="explore_click",
    description="Log that the person clicked an offered Explore concept, related card or ghost, and return the hit rate.",
    params=ExploreClickParams,
)
def explore_click(ctx: Context, params: ExploreClickParams):
    store, session = _owned_session(ctx, params.session_id)
    view = store.get_view(params.view_id)
    if view is None or str(view.get("session_id")) != str(session["id"]):
        raise HTTPException(404, "There is no such view in this Explore session")
    stats = store.record_click(
        str(session["id"]),
        str(params.view_id),
        params.key,
        kind=params.kind,
        label=params.label,
    )
    return {"ok": True, **stats}


@action(
    name="explore_predict_stats",
    description="How many Explore candidates were offered and clicked for this person (and hit rate).",
    params=ExplorePredictStatsParams,
    method="GET",
    read_only=True,
)
def explore_predict_stats(ctx: Context, params: ExplorePredictStatsParams):
    store = ExploreStore(ctx.client, ctx.user_id)
    return store.click_stats(params.session_id)


@action(
    name="explore_known",
    description="Mark one of the person's Explore views as already known (or not), dimming its branch on the map.",
    params=ExploreKnownParams,
)
def explore_known(ctx: Context, params: ExploreKnownParams):
    store = ExploreStore(ctx.client, ctx.user_id)
    existing = store.get_view(params.view_id)
    if existing is None:
        raise HTTPException(404, "There is no Explore view with that id")
    row = store.update_view(params.view_id, {"known": params.known})
    if row is None:
        raise HTTPException(404, "There is no Explore view with that id")
    return {"view": view_to_web(row)}


@action(
    name="explore_prefs",
    description="Merge partial preferences into the person's Explore defaults, used for new sessions.",
    params=ExplorePrefsParams,
)
def explore_prefs(ctx: Context, params: ExplorePrefsParams):
    store = ExploreStore(ctx.client, ctx.user_id)
    merged = merge_prefs(store.get_prefs(), params.prefs)
    store.save_prefs(merged)
    return {"prefs": merged}


@action(
    name="explore_profile",
    description="The person's saved Explore preferences, and whether they have set them yet.",
    method="GET",
    read_only=True,
)
def explore_profile(ctx: Context, params: None):
    store = ExploreStore(ctx.client, ctx.user_id)
    prefs = store.get_prefs()
    return {"prefs": prefs, "has_prefs": store.has_prefs()}


@action(
    name="explore_delete",
    description="Delete one of the person's Explore sessions and all of its views.",
    params=ExploreDeleteParams,
)
def explore_delete(ctx: Context, params: ExploreDeleteParams):
    store, _session = _owned_session(ctx, params.session_id)
    store.delete_session(params.session_id)
    prefetch.purge_session(params.session_id)
    return {"ok": True}


def stream_explore(ctx: Context, params: ExploreStreamParams):
    """Validate as the matching action and return the SSE stream (same params as explore_step,
    plus topic and prefs when gesture is start)."""
    if params.gesture == "start":
        checked = check(
            get_action("explore_start"),
            ctx,
            {"topic": params.topic or "", "prefs": params.prefs},
        )
        params = params.model_copy(update={"topic": checked.topic, "prefs": checked.prefs})
    else:
        args = params.model_dump(exclude_none=True, by_alias=True)
        args.pop("topic", None)
        args.pop("prefs", None)
        check(get_action("explore_step"), ctx, args)
    return explore_stream.stream_explore(ctx, params)
