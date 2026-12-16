"""Explore's agents: the orchestrator that plans a view and the UI agent that writes it in
OpenUI Lang. Also the Monid tool wrapper and the statement-level replacement used by gestures."""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from typing import Any, Iterator
from uuid import uuid4

from fastapi import HTTPException

from ..agents import openui
from ..agents.client import LLM, get_explore_llm, get_explore_web_llm
from ..class_settings import FALLBACK_LANGUAGE, language_name
from ..config import get_settings
from . import monid
from .monid import MonidError
from .store import ExploreStore, merge_prefs

log = logging.getLogger(__name__)

# Components' icon names (OpenUI page prompt) and the relation/source vocabularies of the contract.
ICONS = {
    "user", "users", "brain", "bot", "file", "file-code", "file-text", "file-pen", "folder",
    "terminal", "code", "braces", "database", "server", "globe", "cloud", "route", "cog",
    "shield", "lock", "key", "search", "message", "mail", "book", "list-checks", "check", "x",
    "help", "plus", "clock", "calendar", "layers", "cpu", "monitor", "smartphone", "network",
    "package", "git-branch", "play", "zap", "link", "hammer", "graduation-cap", "eye", "cookie",
    "pencil", "flask", "image", "table", "repeat", "puzzle", "wrench", "bug", "send", "lightbulb",
}
RELATIONS = {
    "part_of", "leads_to", "causes", "example_of", "contrasts", "precedes", "used_in", "related",
}
SOURCE_KINDS = {"paper", "web", "news", "image", "data", "video"}
GESTURES = ("start", "deeper", "beside", "compare", "what_if", "rewrite", "asked", "ghost")

# Context caps for prompts: a view source is OpenUI Lang, usually well under these.
SOURCE_CONTEXT = 9000
TOOL_RESULT_CHARS = 7000


def _compact(value: Any, limit: int = TOOL_RESULT_CHARS) -> str:
    text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n[Cut: {len(text) - limit} more characters. Continue with what you have.]"


# -- Monid tools -------------------------------------------------------------------------------

FIND_TOOLS_TOOL = {
    "type": "function",
    "function": {
        "name": "find_tools",
        "description": (
            "Search Monid for external tools by meaning: papers, web search, news, images, data, "
            "video, and more. Returns ranked endpoint cards with provider, endpoint, description "
            "and price. Call this first to see what exists for the topic."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Plain-language description of what you need, e.g. 'recent papers on neuroscience'.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10,
                    "description": "How many endpoint cards to return (default 5).",
                },
            },
            "required": ["query"],
        },
    },
}

TOOL_INPUT_TOOL = {
    "type": "function",
    "function": {
        "name": "tool_input",
        "description": (
            "Inspect one Monid endpoint with provider and endpoint from find_tools. Returns its "
            "input schema, price and notes. Call this before run_tool so the input matches the schema."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "provider": {"type": "string", "description": "Provider slug from find_tools."},
                "endpoint": {"type": "string", "description": "Endpoint path from find_tools."},
            },
            "required": ["provider", "endpoint"],
        },
    },
}

RUN_TOOL_TOOL = {
    "type": "function",
    "function": {
        "name": "run_tool",
        "description": (
            "Run one Monid endpoint with an input that matches its schema from tool_input. "
            "Returns the output and cost. Keep runs small and only call tools that help this view."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "provider": {"type": "string", "description": "Provider slug from find_tools."},
                "endpoint": {"type": "string", "description": "Endpoint path from find_tools."},
                "input": {
                    "type": "object",
                    "description": (
                        "Composite endpoint input: {body, queryParams, pathParams}, each optional. "
                        "A flat object is treated as body."
                    ),
                    "additionalProperties": True,
                },
            },
            "required": ["provider", "endpoint", "input"],
        },
    },
}

MONID_TOOLS = [FIND_TOOLS_TOOL, TOOL_INPUT_TOOL, RUN_TOOL_TOOL]


def _monid_status(name: str, args: dict[str, Any]) -> str:
    """A short, human line for the stream while a Monid tool runs."""
    if name == "find_tools":
        query = str(args.get("query") or "").strip()
        return f"Searching {query}" if query else "Searching for tools"
    if name == "tool_input":
        provider = str(args.get("provider") or "").strip()
        endpoint = str(args.get("endpoint") or "").strip()
        return f"Checking {provider} {endpoint}".strip() or "Checking a tool"
    if name == "run_tool":
        provider = str(args.get("provider") or "").strip()
        endpoint = str(args.get("endpoint") or "").strip()
        return f"Running {provider} {endpoint}".strip() or "Running a tool"
    return f"Using {name}"


class MonidTools:
    """The function-tool runner for one Explore step, with the session budget checked here."""

    def __init__(
        self,
        client: monid.MonidClient,
        *,
        max_cost: float,
        budget_left: float,
        store: ExploreStore,
        session_id: str,
        statuses: list[str],
    ) -> None:
        self.client = client
        self.max_cost = max_cost
        self.budget_left = max(0.0, float(budget_left))
        self.store = store
        self.session_id = session_id
        self.statuses = statuses
        self.budget_logged = False

    def schemas(self) -> list[dict[str, Any]]:
        return list(MONID_TOOLS)

    def _log_budget(self) -> None:
        if not self.budget_logged:
            self.budget_logged = True
            log.warning(
                "explore session %s reached its Monid budget; tools are off for the session",
                self.session_id,
            )

    def __call__(self, name: str, args: dict[str, Any]) -> str:
        args = args if isinstance(args, dict) else {}
        self.statuses.append(_monid_status(name, args))
        if name not in {"find_tools", "tool_input", "run_tool"}:
            return "There is no such tool. The tools you have are find_tools, tool_input and run_tool."
        if self.budget_left <= 0:
            self._log_budget()
            return "The Monid budget for this session is used up. Continue with what you have."
        try:
            if name == "find_tools":
                query = str(args.get("query") or "").strip()
                if not query:
                    return "find_tools needs a query."
                limit = args.get("limit", 5)
                try:
                    limit = int(limit)
                except (TypeError, ValueError):
                    limit = 5
                body = self.client.discover(query, limit)
                items = body.get("items") or body.get("results") or []
                cards = []
                for item in items if isinstance(items, list) else []:
                    if not isinstance(item, dict):
                        continue
                    cards.append(
                        {
                            key: item[key]
                            for key in (
                                "provider", "providerName", "endpoint", "displayName",
                                "displayDescription", "description", "price", "tags",
                                "categories", "score", "metrics",
                            )
                            if item.get(key) is not None
                        }
                    )
                return _compact({"items": cards, "total": body.get("total", len(cards))})
            if name == "tool_input":
                provider = str(args.get("provider") or "").strip()
                endpoint = str(args.get("endpoint") or "").strip()
                if not provider or not endpoint:
                    return "tool_input needs provider and endpoint from find_tools."
                return _compact(self.client.inspect(provider, endpoint))
            provider = str(args.get("provider") or "").strip()
            endpoint = str(args.get("endpoint") or "").strip()
            if not provider or not endpoint:
                return "run_tool needs provider and endpoint from find_tools."
            result = self.client.run(
                provider,
                endpoint,
                args.get("input") if isinstance(args.get("input"), dict) else {},
                max_cost=self.max_cost,
            )
            cost = float(result.get("cost") or 0.0)
            if cost > 0:
                self.budget_left = round(max(0.0, self.budget_left - cost), 6)
                try:
                    self.store.add_cost(self.session_id, cost)
                except Exception as exc:  # budget accounting must not break the stream
                    log.warning("couldn't record Explore tool cost: %s", exc)
                if self.budget_left <= 0:
                    self._log_budget()
            reply = _compact(
                {
                    "status": result.get("status"),
                    "output": result.get("output"),
                    "cost": cost,
                    "httpStatus": result.get("httpStatus"),
                    "runId": result.get("runId"),
                }
            )
            if self.budget_left <= 0:
                reply += "\nThe session's Monid budget is used up. Continue with what you have."
            return reply
        except MonidError as exc:
            return str(exc)
        except Exception as exc:  # never let one tool failure break the view
            log.warning("Monid tool %s failed: %s", name, exc)
            return "The tool call failed. Continue with what you have."


def make_monid_tools(store: ExploreStore, session: dict[str, Any], statuses: list[str]) -> MonidTools | None:
    settings = get_settings()
    client = monid.get_monid()
    if client is None:
        return None
    spent = float(session.get("cost_usd") or 0)
    budget = float(settings.explore_session_budget)
    if spent >= budget:
        log.warning(
            "explore session %s reached its budget ($%.2f of $%.2f); Monid tools are off",
            session.get("id"),
            spent,
            budget,
        )
        return None
    return MonidTools(
        client,
        max_cost=float(settings.explore_max_cost_per_run),
        budget_left=budget - spent,
        store=store,
        session_id=session["id"],
        statuses=statuses,
    )


# -- prompts -----------------------------------------------------------------------------------

ORCHESTRATOR_SYSTEM = """\
You plan one view of Explore, a space in Kolmi to wander through any topic. Exploration, not \
tutoring: no quizzes, exercises, learning objectives, scores or progress. The person moves by \
clicking pieces in the view or typing a request; every step is a fresh generated view on the map.

You get the session topic and regions, the person's preferences, the trail of views visited, the \
view in focus, the gesture, the selected piece, the person's text, and any compare or ghost \
context. You may call Monid tools to pull real external material (recent papers, web pages, \
news, images, data, video) when it makes this view better. Decide freely which tool fits; call \
find_tools to discover endpoints and tool_input to learn an endpoint's input schema before \
run_tool. Keep tool calls few and purposeful.

Cite real sources only: each source is {title, url, kind, via}, with kind one of paper, web, \
news, image, data, video and via like "monid/<provider>/<endpoint>". Never invent a URL, a \
number or a fact. If no source was found, return an empty sources list.

Answer only with a JSON object in this shape:
{
  "title": "short view title, not repeating the session topic unless it is the start",
  "icon": "one name from the app icon set",
  "region": "id of one of the session's regions",
  "summary": "one sentence saying what this view shows",
  "brief": "rich, concrete plan for the UI agent: what to show, which facts/values to include, what structure or visual to lead with, what to emphasize",
  "sources": [{"title": "...", "url": "https://...", "kind": "paper", "via": "monid/provider/endpoint"}],
  "related": [{"title": "...", "icon": "...", "relation": "part_of|leads_to|causes|example_of|contrasts|precedes|used_in|related"}],
  "ghosts": [{"title": "...", "icon": "...", "region": "...", "relation": "related", "from": "view id"}],
  "regions": [{"id": "short-id", "title": "Region", "icon": "..."}]
}

On gesture "start", also return "regions": 4 to 7 broad regions that map the topic's territory \
(for example Molecules, Cells, Circuits, Brain, Behaviour, Disease for neuroscience). Each \
region has a short id, a title and an icon. On later gestures omit or ignore "regions" and put \
the view in one of the session's existing regions.

For gesture "asked" with no selected piece, add "in_place": true when the request belongs to the \
current view and should add to or adjust it; set "in_place": false to open a new view when it \
is a different topic. For "what_if" or "rewrite" on a selected block, keep the title, icon and \
region, and write the brief for changing only that statement.

The view should feel like Explore, not a lesson: visual-first when the plan or the person's \
preferences ask for it (a hero Figure, Diagram or Chart), short Text otherwise, one striking \
bold line for a key fact or number, Steps or Cards when useful. Respect prefs (visual vs text, \
overview/balanced/deep, known topics, pace) and avoid repeating what the person already knows \
or what nearby views covered."""

EXPLORE_VIEW_GUIDE = """\
You are writing one generated view of Explore in Kolmi, a space to wander through any topic. \
It is exploration, not tutoring: no quizzes, exercises, tests, learning objectives, progress, \
scores or "check yourself" questions.

One view is in focus at a time. Its title, icon and source chips are drawn by the app from the \
plan; do not repeat the view title as a Heading.

Shape the view like this:
- Visual-first when the plan or the person's preferences call for it: open with a hero Figure, \
Diagram or Chart that carries the main idea. Otherwise open with one or two short Text blocks \
that get to the point.
- If there is one striking number or fact, give it one short standalone bold line (Text) near \
the top, like a stat. Do not repeat it elsewhere.
- Keep it short and scannable: one idea per block, little prose, concrete facts from the brief \
and sources.
- Use Steps for an ordered process, Cards for a few parallel things, Table to compare, Callout \
sparingly, Diagram/Artifact only when the catalogue expects a brief and it adds something the \
other parts cannot.
- Respect the person's preferences: visual-first leads with visuals; text-first leads with \
text; overview means fewer blocks, deep means more substance; skip or go quickly past topics \
they already know.
- Cite sources where a fact comes from by naming the source or linking its URL in Text or a \
caption. Never invent URLs, numbers or facts not in the brief or sources.
- Use the catalogue's icon and colour names, one colour per concept across the view.

Catalog reference follows. Follow its syntax and signatures, and answer with OpenUI Lang only: \
no prose before or after, no code fence, starting with root = Page([...])."""

REPLACE_GUIDE = """\
You are replacing ONE statement of an existing Explore view, not writing the whole view. \
Answer with exactly one OpenUI Lang statement: the same statement name and the same component \
signature, for example `s1 = Text("...")`. Do not include root, other statements, prose or a \
code fence. Keep the same component type and argument positions unless the request explicitly \
changes the form; reuse only names that exist in the current view. Keep the explore style: \
exploration not tutoring, concise, visual-first when it fits, cite sources already given, never \
invent facts or URLs."""


def _catalogue_prompt(llm: LLM) -> str:
    return openui.gateway_prompt() if getattr(llm, "gateway", False) else openui.full_prompt()


def view_system(llm: LLM) -> str:
    return f"{EXPLORE_VIEW_GUIDE}\n\n{_catalogue_prompt(llm)}"


def statement_system(llm: LLM) -> str:
    return f"{view_system(llm)}\n\n{REPLACE_GUIDE}"


def _icon_list() -> str:
    return ", ".join(sorted(ICONS))


def _orchestrator_user(run: "Run", *, tools_enabled: bool) -> str:
    session = run.session
    regions = session.get("regions") or []
    parts: list[str] = [
        f"Class language: {language_name(run.language)}",
        f"Session topic: {session.get('topic') or run.topic}",
        f"Session regions: {json.dumps(regions, ensure_ascii=False)}",
        f"Person's preferences: {json.dumps(run.prefs or {}, ensure_ascii=False)}",
    ]
    by_id = {view.get("id"): view for view in run.views}
    trail_lines = []
    for view_id in session.get("trail") or []:
        view = by_id.get(view_id)
        if view:
            trail_lines.append(
                f"- {view.get('id')}: {view.get('title')} ({view.get('region')}, edge {view.get('edge')})"
            )
    if trail_lines:
        parts.append("Trail (oldest to newest):\n" + "\n".join(trail_lines))
    if run.current_view:
        current = run.current_view
        parts.append(
            "View in focus:\n"
            f"id: {current.get('id')}\n"
            f"title: {current.get('title')}\n"
            f"icon: {current.get('icon')}\n"
            f"region: {current.get('region')}\n"
            f"summary: {current.get('summary')}\n"
            f"known: {bool(current.get('known'))}\n"
            f"source:\n<view>\n{(current.get('source') or '')[:SOURCE_CONTEXT]}\n</view>"
        )
    if run.compare_view:
        other = run.compare_view
        parts.append(
            "View to compare with:\n"
            f"id: {other.get('id')}\n"
            f"title: {other.get('title')}\n"
            f"summary: {other.get('summary')}\n"
            f"source:\n<compare>\n{(other.get('source') or '')[:SOURCE_CONTEXT]}\n</compare>"
        )
    parts.append(f"Gesture: {run.gesture}")
    if run.piece:
        parts.append(f"Selected piece: {json.dumps(run.piece, ensure_ascii=False)}")
    if run.text.strip():
        parts.append(f"Person's text: {run.text.strip()}")
    if run.ghost:
        parts.append(f"Ghost being opened: {json.dumps(run.ghost, ensure_ascii=False)}")
    if run.gesture == "start":
        parts.append(
            "This is the start of a new session: set the topic's regions (4 to 7) and plan the "
            "first view."
        )
    if tools_enabled and run.monid is not None:
        parts.append(
            "Monid tools are available: find_tools, tool_input and run_tool. Each run is capped "
            f"at ${run.monid.max_cost:.2f}. Use them only when real external material makes this "
            "view better, then include its real sources."
        )
    else:
        parts.append(
            "Monid tools are not available for this step. Work from what you know and return an "
            "empty sources list rather than inventing URLs; the view still needs to be strong."
        )
    parts.append(
        "Icon names available: " + _icon_list() + "\n"
        "Relations: part_of, leads_to, causes, example_of, contrasts, precedes, used_in, related."
    )
    return "\n\n".join(parts)


def _sources_text(sources: list[dict[str, Any]]) -> str:
    if not sources:
        return "Sources: none found. Do not invent URLs or facts outside the brief."
    lines = ["Sources (real; cite a source by name or URL where its facts appear):"]
    for source in sources:
        via = f" (via {source['via']})" if source.get("via") else ""
        lines.append(f"- [{source.get('kind', 'web')}] {source.get('title')} — {source.get('url')}{via}")
    return "\n".join(lines)


def _view_user(run: "Run", plan: "Plan", *, add_to_current: bool = False) -> str:
    session = run.session
    parts = [
        f"Write this Explore view in {language_name(run.language)}.",
        f"Topic: {session.get('topic') or run.topic}",
        f"Preferences: {json.dumps(run.prefs or {}, ensure_ascii=False)}",
        f"Gesture: {run.gesture}",
        "",
        "Plan from the orchestrator:",
        f"Title: {plan.title}",
        f"Icon: {plan.icon}",
        f"Region: {plan.region}",
        f"Summary: {plan.summary}",
        f"Brief:\n{plan.brief}",
        "",
        _sources_text(plan.sources),
    ]
    if run.piece:
        parts.append(f"\nSelected piece: {json.dumps(run.piece, ensure_ascii=False)}")
    if run.text.strip():
        parts.append(f"\nRequest from the person: {run.text.strip()}")
    if run.ghost:
        parts.append(f"\nGhost topic: {json.dumps(run.ghost, ensure_ascii=False)}")
    if run.current_view and run.gesture != "start":
        current = run.current_view
        parts.append(
            "\nCurrent view in focus:\n"
            f"Title: {current.get('title')}\nRegion: {current.get('region')}\n"
            f"Summary: {current.get('summary')}\n"
            f"OpenUI Lang source:\n<current>\n{(current.get('source') or '')[:SOURCE_CONTEXT]}\n</current>"
        )
    if run.compare_view:
        other = run.compare_view
        parts.append(
            "\nView to compare with:\n"
            f"Title: {other.get('title')}\nSummary: {other.get('summary')}\n"
            f"Sources: {json.dumps(other.get('sources') or [], ensure_ascii=False)}\n"
            f"OpenUI Lang source:\n<compare>\n{(other.get('source') or '')[:SOURCE_CONTEXT]}\n</compare>"
        )
    if add_to_current:
        parts.append(
            "\nInstruction: Add to the current view. Start from its source, keep the blocks that "
            "still fit and statement names when they still work, and change or add only what the "
            "request needs. Return the complete updated view."
        )
    elif run.gesture == "start":
        parts.append(
            "\nInstruction: Write the first view for this session. A visual-first hero (Figure, "
            "Diagram or Chart) when the plan or preferences call for it; one short bold line for "
            "a striking fact; short supporting blocks."
        )
    elif run.gesture == "deeper":
        parts.append(
            "\nInstruction: Write a new view that goes deeper into the selected piece, making it "
            "clearer and more concrete with the material in the brief."
        )
    elif run.gesture == "beside":
        parts.append(
            "\nInstruction: Write a new view for the related path beside the current view."
        )
    elif run.gesture == "compare":
        parts.append(
            "\nInstruction: Write a new view that compares the current view with the compare view: "
            "the points where they differ and what each is better at."
        )
    elif run.gesture == "ghost":
        parts.append(
            "\nInstruction: Write the view for the ghost topic that was half-made on the map and "
            "is now being opened."
        )
    elif run.gesture == "asked":
        parts.append(
            "\nInstruction: Write a new view around what the person asked, as an Explore view "
            "rather than a chat answer."
        )
    else:
        parts.append("\nInstruction: Write a new Explore view for this step.")
    parts.append("Answer with OpenUI Lang only, starting with root = Page([...]).")
    return "\n".join(parts)


def _statement_user(run: "Run", plan: "Plan", ref: str, statement: str) -> str:
    current = run.current_view or {}
    instruction = run.text.strip()
    if not instruction and run.piece:
        instruction = str(run.piece.get("text") or "").strip()
    if not instruction:
        instruction = "Rewrite this piece so it is clearer and sharper."
    piece_note = ""
    if run.piece:
        piece_note = f"\nSelected piece: {json.dumps(run.piece, ensure_ascii=False)}"
    return "\n".join(
        [
            f"Rewrite one statement of an Explore view in {language_name(run.language)}.",
            f"Session topic: {run.session.get('topic') or run.topic}",
            f"View title: {current.get('title') or plan.title}",
            f"View region: {current.get('region') or plan.region}",
            f"View summary: {current.get('summary') or plan.summary}",
            f"Preferences: {json.dumps(run.prefs or {}, ensure_ascii=False)}",
            f"Statement name to replace: {ref}",
            f"Current statement: {statement}",
            f"Gesture: {run.gesture}",
            f"Requested change: {instruction}",
            piece_note,
            f"Plan brief:\n{plan.brief}",
            _sources_text(list(current.get("sources") or plan.sources or [])),
            "Full current view source for context (do not rewrite it):\n"
            f"<current>\n{(current.get('source') or '')[:SOURCE_CONTEXT]}\n</current>",
            f"Return only the replacement statement for `{ref}`, for example `{ref} = Text(\"...\")`.",
        ]
    )


# -- plan normalization ------------------------------------------------------------------------


@dataclass
class Plan:
    title: str
    icon: str
    region: str
    summary: str
    brief: str
    sources: list[dict[str, Any]] = field(default_factory=list)
    related: list[dict[str, Any]] = field(default_factory=list)
    ghosts: list[dict[str, Any]] = field(default_factory=list)
    regions: list[dict[str, Any]] = field(default_factory=list)
    in_place: bool = False


def _slug(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "region"


def _clean_regions(raw: Any, *, ensure_count: bool = False) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    seen: set[str] = set()
    if isinstance(raw, list):
        for index, item in enumerate(raw):
            if isinstance(item, str):
                item = {"title": item}
            if not isinstance(item, dict):
                continue
            title = str(item.get("title") or item.get("name") or "").strip()
            region_id = str(item.get("id") or "").strip()
            if not title and not region_id:
                continue
            if not title:
                title = region_id.replace("-", " ").replace("_", " ").title()
            if not region_id:
                region_id = _slug(title)
            base = region_id
            suffix = 2
            while region_id in seen:
                region_id = f"{base}-{suffix}"
                suffix += 1
            seen.add(region_id)
            icon = str(item.get("icon") or "book").strip() or "book"
            items.append({"id": region_id, "title": title, "icon": icon})
            if len(items) >= 7:
                break
    if ensure_count and len(items) < 4:
        defaults = [
            ("foundations", "Foundations", "book"),
            ("mechanisms", "Mechanisms", "cog"),
            ("evidence", "Evidence", "flask"),
            ("frontier", "Frontier", "lightbulb"),
        ]
        for region_id, title, icon in defaults:
            if len(items) >= 4:
                break
            if region_id in seen:
                continue
            seen.add(region_id)
            items.append({"id": region_id, "title": title, "icon": icon})
    return items


def _match_region(raw: Any, regions: list[dict[str, Any]]) -> str:
    text = str(raw or "").strip()
    if not regions:
        return text
    if text:
        lowered = text.lower()
        for region in regions:
            if lowered in (str(region.get("id", "")).lower(), str(region.get("title", "")).lower()):
                return str(region["id"])
        for region in regions:
            title = str(region.get("title", "")).lower()
            region_id = str(region.get("id", "")).lower()
            if lowered in title or title in lowered or lowered in region_id:
                return str(region["id"])
    return str(regions[0]["id"])


def _as_dicts(value: Any) -> list[dict[str, Any]]:
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def _normalize_sources(raw: Any) -> list[dict[str, Any]]:
    out = []
    for item in _as_dicts(raw):
        title = str(item.get("title") or "").strip()
        url = str(item.get("url") or "").strip()
        if not title and not url:
            continue
        kind = str(item.get("kind") or "web").strip().lower()
        if kind not in SOURCE_KINDS:
            kind = "web"
        out.append(
            {
                "title": title or url,
                "url": url,
                "kind": kind,
                "via": str(item.get("via") or "").strip(),
            }
        )
    return out


def _normalize_related(raw: Any) -> list[dict[str, Any]]:
    out = []
    for item in _as_dicts(raw):
        title = str(item.get("title") or "").strip()
        if not title:
            continue
        relation = str(item.get("relation") or "related").strip()
        if relation not in RELATIONS:
            relation = "related"
        out.append(
            {
                "title": title,
                "icon": str(item.get("icon") or "lightbulb").strip() or "lightbulb",
                "relation": relation,
            }
        )
    return out


def _normalize_ghosts(raw: Any, *, default_region: str, from_view: str) -> list[dict[str, Any]]:
    out = []
    for item in _as_dicts(raw):
        title = str(item.get("title") or "").strip()
        if not title:
            continue
        relation = str(item.get("relation") or "related").strip()
        if relation not in RELATIONS:
            relation = "related"
        out.append(
            {
                "title": title,
                "icon": str(item.get("icon") or "lightbulb").strip() or "lightbulb",
                "region": str(item.get("region") or default_region).strip() or default_region,
                "relation": relation,
                "from": str(item.get("from") or item.get("from_view") or from_view or "").strip(),
            }
        )
    return out


def normalize_plan(
    raw: Any,
    *,
    gesture: str,
    session: dict[str, Any],
    current_view: dict[str, Any] | None,
    ghost: dict[str, Any] | None,
    topic: str,
    text: str,
) -> Plan:
    raw = raw if isinstance(raw, dict) else {}
    if gesture == "start":
        regions = _clean_regions(raw.get("regions"), ensure_count=True)
    else:
        regions = _clean_regions(session.get("regions"))
    default_region = regions[0]["id"] if regions else ""
    raw_region = raw.get("region") or (ghost or {}).get("region") or ""
    region = _match_region(raw_region, regions) or default_region
    title = str(raw.get("title") or "").strip()
    if not title:
        if gesture == "start":
            title = topic
        elif ghost and ghost.get("title"):
            title = str(ghost["title"])
        elif current_view and current_view.get("title"):
            title = str(current_view["title"])
        elif text.strip():
            title = text.strip()[:80]
        else:
            title = topic
    icon = str(raw.get("icon") or "").strip()
    if not icon:
        icon = str((current_view or {}).get("icon") or "").strip() or "lightbulb"
    summary = str(raw.get("summary") or "").strip()
    brief = str(raw.get("brief") or "").strip() or summary or f"Explain {title}."
    return Plan(
        title=title,
        icon=icon,
        region=region,
        summary=summary,
        brief=brief,
        sources=_normalize_sources(raw.get("sources")),
        related=_normalize_related(raw.get("related")),
        ghosts=_normalize_ghosts(
            raw.get("ghosts"), default_region=region or default_region, from_view=""
        ),
        regions=regions if gesture == "start" else [],
        in_place=bool(raw.get("in_place")) if isinstance(raw.get("in_place"), bool) else False,
    )


# -- run preparation, planning and target ------------------------------------------------------


@dataclass
class Run:
    ctx: Any
    store: ExploreStore
    gesture: str
    session: dict[str, Any]
    views: list[dict[str, Any]]
    current_view: dict[str, Any] | None
    compare_view: dict[str, Any] | None
    piece: dict[str, Any] | None
    text: str
    ghost: dict[str, Any] | None
    topic: str
    prefs: dict[str, Any]
    language: str
    monid: MonidTools | None
    statuses: list[str] = field(default_factory=list)
    plan: Plan | None = None
    target: "Target | None" = None


@dataclass
class Target:
    view_id: str
    parent_id: str | None
    edge: str
    title: str
    icon: str
    region: str
    summary: str
    sources: list[dict[str, Any]]
    related: list[dict[str, Any]]
    ghosts: list[dict[str, Any]]
    replaced: bool = False
    in_place: bool = False
    one_statement: str | None = None
    existing_view: dict[str, Any] | None = None

    def plan_view(self) -> dict[str, Any]:
        return {
            "id": self.view_id,
            "title": self.title,
            "icon": self.icon,
            "region": self.region,
            "parent_id": self.parent_id,
            "edge": self.edge,
        }

    def meta(self) -> dict[str, Any]:
        return {"related": self.related, "ghosts": self.ghosts, "summary": self.summary}


@dataclass
class Result:
    session: dict[str, Any]
    view: dict[str, Any]
    replaced: bool = False


def _piece_dict(piece: Any) -> dict[str, Any] | None:
    if piece is None:
        return None
    if hasattr(piece, "model_dump"):
        piece = piece.model_dump()
    if not isinstance(piece, dict):
        return None
    return {
        "kind": str(piece.get("kind") or "block"),
        "ref": str(piece.get("ref") or ""),
        "text": str(piece.get("text") or ""),
    }


def _ghost_dict(ghost: Any) -> dict[str, Any] | None:
    if ghost is None:
        return None
    if hasattr(ghost, "model_dump"):
        ghost = ghost.model_dump(by_alias=True)
    if not isinstance(ghost, dict):
        return None
    return {
        "title": str(ghost.get("title") or ""),
        "icon": str(ghost.get("icon") or ""),
        "region": str(ghost.get("region") or ""),
        "relation": str(ghost.get("relation") or "related"),
        "from": str(ghost.get("from") or ghost.get("from_view") or ""),
    }


def _language(client) -> str:
    try:
        from ..class_settings import class_language

        return class_language(client)
    except Exception:
        return FALLBACK_LANGUAGE


def prepare_start(
    ctx: Any, store: ExploreStore, *, topic: str, prefs: dict[str, Any] | None = None
) -> Run:
    topic = (topic or "").strip()
    if not topic:
        raise HTTPException(422, "What do you want to learn today?")
    merged = merge_prefs(store.get_prefs(), prefs or {})
    session = store.create_session(topic=topic, prefs=merged)
    statuses: list[str] = []
    return Run(
        ctx=ctx,
        store=store,
        gesture="start",
        session=session,
        views=[],
        current_view=None,
        compare_view=None,
        piece=None,
        text="",
        ghost=None,
        topic=topic,
        prefs=merged,
        language=_language(ctx.client),
        monid=make_monid_tools(store, session, statuses),
        statuses=statuses,
    )


def prepare_step(ctx: Any, store: ExploreStore, params: Any) -> Run:
    gesture = str(params.gesture)
    session = store.get_session(str(params.session_id))
    if session is None:
        raise HTTPException(404, "There is no Explore session with that id")
    views = store.views_for(session["id"])
    current: dict[str, Any] | None = None
    from_view_id = getattr(params, "from_view_id", None)
    if from_view_id:
        candidate = store.get_view(str(from_view_id))
        if candidate is None or candidate.get("session_id") != session["id"]:
            raise HTTPException(404, "There is no such view in this Explore session")
        current = candidate
    else:
        trail = session.get("trail") or []
        by_id = {view["id"]: view for view in views}
        for view_id in reversed(trail):
            if view_id in by_id:
                current = by_id[view_id]
                break
        if current is None and views:
            current = views[-1]
    compare_view = None
    compare_with = getattr(params, "compare_with", None)
    if compare_with:
        compare_view = store.get_view(str(compare_with))
        if compare_view is None:
            raise HTTPException(404, "There is no such view to compare with")
    piece = _piece_dict(getattr(params, "piece", None))
    ghost = _ghost_dict(getattr(params, "ghost", None))
    text = str(getattr(params, "text", None) or "")
    if gesture in ("what_if", "rewrite") and piece and piece.get("kind") == "block":
        ref = piece.get("ref") or ""
        if not current or not ref or not has_statement(current.get("source") or "", ref):
            raise HTTPException(422, "The selected piece is not in the current view")
    if gesture == "asked" and piece and piece.get("kind") == "block":
        ref = piece.get("ref") or ""
        if ref and (not current or not has_statement(current.get("source") or "", ref)):
            raise HTTPException(422, "The selected piece is not in the current view")
    statuses: list[str] = []
    prefs = dict(session.get("prefs") or {})
    return Run(
        ctx=ctx,
        store=store,
        gesture=gesture,
        session=session,
        views=views,
        current_view=current,
        compare_view=compare_view,
        piece=piece,
        text=text,
        ghost=ghost,
        topic=str(session.get("topic") or ""),
        prefs=prefs,
        language=_language(ctx.client),
        monid=make_monid_tools(store, session, statuses),
        statuses=statuses,
    )


def _no_tools(name: str, args: dict[str, Any]) -> str:
    return "There is no tool available in this session. Answer with the JSON plan."


def run_plan(run: Run) -> Plan:
    llm = get_explore_llm()
    tools = run.monid.schemas() if run.monid is not None else []
    user = _orchestrator_user(run, tools_enabled=bool(tools))
    if tools and run.monid is not None:
        try:
            raw = llm.complete_with_tools(ORCHESTRATOR_SYSTEM, user, tools, run.monid)
        except Exception as exc:
            log.warning("explore orchestrator tool loop failed, answering without tools: %s", exc)
            raw = llm.complete_json(ORCHESTRATOR_SYSTEM, user)
    else:
        # Without a Monid key (or over budget) no tools are offered: the model answers alone.
        raw = llm.complete_json(ORCHESTRATOR_SYSTEM, user)
    plan = normalize_plan(
        raw,
        gesture=run.gesture,
        session=run.session,
        current_view=run.current_view,
        ghost=run.ghost,
        topic=run.topic,
        text=run.text,
    )
    if run.gesture == "start":
        updated = run.store.update_session(run.session["id"], {"regions": plan.regions})
        run.session = updated or {**run.session, "regions": plan.regions}
    run.plan = plan
    return plan


def _anchor_ghosts(ghosts: list[dict[str, Any]], view_id: str) -> list[dict[str, Any]]:
    return [{**ghost, "from": ghost.get("from") or view_id} for ghost in ghosts]


def build_target(run: Run, plan: Plan) -> Target:
    current = run.current_view
    piece = run.piece or {}
    gesture = run.gesture
    regions = run.session.get("regions") or []

    ref = str(piece.get("ref") or "").strip()
    if (
        current
        and ref
        and piece.get("kind") in ("block", "span")
        and gesture in ("what_if", "rewrite", "asked")
        and has_statement(current.get("source") or "", ref)
    ):
        target = Target(
            view_id=current["id"],
            parent_id=current.get("parent_id"),
            edge=current.get("edge") or "start",
            title=str(current.get("title") or plan.title),
            icon=str(current.get("icon") or plan.icon),
            region=str(current.get("region") or plan.region),
            summary=str(current.get("summary") or ""),
            sources=list(current.get("sources") or []),
            related=list(current.get("related") or []),
            ghosts=list(current.get("ghosts") or []),
            replaced=True,
            in_place=True,
            one_statement=ref,
            existing_view=current,
        )
        run.target = target
        return target

    if gesture == "asked" and not run.piece and current and plan.in_place:
        target = Target(
            view_id=current["id"],
            parent_id=current.get("parent_id"),
            edge=current.get("edge") or "asked",
            title=plan.title or str(current.get("title") or run.topic),
            icon=plan.icon or str(current.get("icon") or ""),
            region=plan.region or str(current.get("region") or ""),
            summary=plan.summary,
            sources=plan.sources,
            related=plan.related,
            ghosts=_anchor_ghosts(plan.ghosts, current["id"]),
            replaced=True,
            in_place=True,
            one_statement=None,
            existing_view=current,
        )
        run.target = target
        return target

    ghost = run.ghost or {}
    title = plan.title
    icon = plan.icon
    region = plan.region
    if gesture == "ghost":
        if not title:
            title = str(ghost.get("title") or "")
        if not icon:
            icon = str(ghost.get("icon") or "")
        if not region:
            region = str(ghost.get("region") or "")
    if not title:
        if gesture == "start":
            title = run.topic
        elif gesture == "compare" and current and run.compare_view:
            title = f"{current.get('title') or ''} vs {run.compare_view.get('title') or ''}".strip()
        elif ghost:
            title = str(ghost.get("title") or run.topic)
        elif current:
            title = str(current.get("title") or run.topic)
        elif run.text.strip():
            title = run.text.strip()[:80]
        else:
            title = run.topic
    if not icon:
        icon = str((current or {}).get("icon") or ghost.get("icon") or "lightbulb")
    if not region:
        region = str(
            ghost.get("region")
            or (regions[0]["id"] if regions and isinstance(regions[0], dict) else "")
            or ""
        )
    parent: str | None
    if gesture == "start":
        parent = None
    elif gesture == "ghost":
        parent = str(ghost.get("from") or "").strip() or (current.get("id") if current else None)
    else:
        parent = (current or {}).get("id")
    new_id = str(uuid4())
    target = Target(
        view_id=new_id,
        parent_id=parent,
        edge=gesture,
        title=title,
        icon=icon,
        region=region,
        summary=plan.summary,
        sources=plan.sources,
        related=plan.related,
        ghosts=_anchor_ghosts(plan.ghosts, new_id),
        replaced=False,
        in_place=False,
        one_statement=None,
        existing_view=None,
    )
    run.target = target
    return target


def save_full_view(run: Run, target: Target, source: str) -> tuple[dict[str, Any], bool]:
    fields = {
        "title": target.title,
        "icon": target.icon,
        "region": target.region,
        "summary": target.summary,
        "source": source,
        "sources": target.sources,
        "related": target.related,
        "ghosts": target.ghosts,
    }
    if target.in_place and target.existing_view is not None:
        row = run.store.update_view(target.view_id, fields)
        if row is None:
            raise ValueError("the view to replace disappeared")
        return row, True
    row = run.store.create_view(
        run.session["id"],
        view_id=target.view_id,
        parent_id=target.parent_id,
        edge=target.edge,
        title=target.title,
        icon=target.icon,
        region=target.region,
        summary=target.summary,
        source=source,
        sources=target.sources,
        related=target.related,
        ghosts=target.ghosts,
    )
    updated = run.store.append_trail(run.session["id"], row["id"])
    if updated:
        run.session = updated
    return row, False


def save_statement_view(run: Run, target: Target, source: str) -> dict[str, Any]:
    row = run.store.update_view(target.view_id, {"source": source})
    if row is None:
        raise ValueError("the view to replace disappeared")
    return row


def finalize_source(raw: str) -> str:
    source = openui.strip_fence(raw or "").strip()
    if not source:
        raise ValueError("the model wrote an empty view")
    root = openui.parse(source)
    unknown = openui.unknown_components(root)
    if unknown:
        log.warning("explore view uses components outside the catalogue: %s", sorted(unknown))
    return source


def write_full_source(llm: LLM, run: Run, plan: Plan, *, add_to_current: bool = False) -> str:
    return finalize_source(llm.complete_text(view_system(llm), _view_user(run, plan, add_to_current=add_to_current)))


def stream_full_source(
    llm: LLM, run: Run, plan: Plan, *, add_to_current: bool = False
) -> Iterator[str]:
    user = _view_user(run, plan, add_to_current=add_to_current)
    for event in llm.stream_with_tools(view_system(llm), user, [], _no_tools):
        if event.get("type") == "token":
            text = event.get("text") or ""
            if text:
                yield text


def _statement_spans(source: str) -> list[tuple[str, int, int]]:
    text = openui.strip_fence(source or "")
    parser = openui._Parser(text)
    spans: list[tuple[str, int, int]] = []
    try:
        parser._skip()
        while parser.pos < len(text):
            start = parser.pos
            if parser._peek() == "$":
                parser.pos += 1
            name = parser._ident()
            parser._expect("=")
            parser.expr()
            end = parser.pos
            parser._skip()
            spans.append((name, start, end))
    except Exception:
        return spans
    return spans


def has_statement(source: str, name: str) -> bool:
    return any(found == name for found, _, _ in _statement_spans(source))


def statement_text(source: str, name: str) -> str:
    text = openui.strip_fence(source or "")
    for found, start, end in _statement_spans(text):
        if found == name:
            return text[start:end].strip()
    return ""


def apply_statement(source: str, name: str, new_statement: str) -> str:
    text = openui.strip_fence(source or "")
    parsed = openui.statements(openui.strip_fence(new_statement or ""))
    if not parsed:
        raise ValueError("the model wrote no statement to replace it with")
    matching = next((expr for found, expr in parsed if found == name), None)
    if matching is None:
        matching = parsed[0][1]
    replacement = openui.dump([(name, matching)])
    for found, start, end in _statement_spans(text):
        if found == name:
            updated = text[:start] + replacement + text[end:]
            root = openui.parse(updated)
            unknown = openui.unknown_components(root)
            if unknown:
                log.warning(
                    "explore view uses components outside the catalogue: %s", sorted(unknown)
                )
            return updated
    raise ValueError(f"statement {name!r} is not in the view")


def write_statement(llm: LLM, run: Run, plan: Plan, ref: str) -> str:
    source = (run.current_view or {}).get("source") or ""
    user = _statement_user(run, plan, ref, statement_text(source, ref))
    return llm.complete_text(statement_system(llm), user)


def stream_statement(llm: LLM, run: Run, plan: Plan, ref: str) -> Iterator[str]:
    source = (run.current_view or {}).get("source") or ""
    user = _statement_user(run, plan, ref, statement_text(source, ref))
    for event in llm.stream_with_tools(statement_system(llm), user, [], _no_tools):
        if event.get("type") == "token":
            text = event.get("text") or ""
            if text:
                yield text


# -- non-streaming paths -----------------------------------------------------------------------


def _execute_once(ctx: Any, store: ExploreStore, run: Run) -> Result:
    plan = run_plan(run)
    target = build_target(run, plan)
    ui = get_explore_web_llm()
    if target.one_statement:
        assert target.existing_view is not None
        raw = write_statement(ui, run, plan, target.one_statement)
        source = apply_statement(target.existing_view.get("source") or "", target.one_statement, raw)
        view = save_statement_view(run, target, source)
        return Result(session=run.session, view=view, replaced=True)
    source = write_full_source(ui, run, plan, add_to_current=target.in_place)
    view, replaced = save_full_view(run, target, source)
    return Result(session=run.session, view=view, replaced=replaced)


def start(
    ctx: Any, store: ExploreStore, *, topic: str, prefs: dict[str, Any] | None = None
) -> Result:
    run = prepare_start(ctx, store, topic=topic, prefs=prefs)
    return _execute_once(ctx, store, run)


def step(ctx: Any, store: ExploreStore, params: Any) -> Result:
    run = prepare_step(ctx, store, params)
    return _execute_once(ctx, store, run)
