"""Explore's agents: the orchestrator that plans a view and the UI agent that writes it in
OpenUI Lang. Also the Monid tool wrapper and the statement-level replacement used by gestures."""

from __future__ import annotations

import json
import logging
import queue
import re
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Iterator
from uuid import uuid4

from fastapi import HTTPException

from ..agents import openui
from ..agents.client import LLM, get_explore_fast_llm, get_explore_llm, get_explore_web_llm
from ..class_settings import FALLBACK_LANGUAGE, language_name
from ..config import get_settings
from . import catalog, ml, monid, playbook
from .monid import MonidError
from .sanitize import is_http_url, sanitize_markdown, strip_html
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
RELATED_LIMIT = 4
BLURB_LIMIT = 90
GESTURES = ("start", "deeper", "beside", "compare", "what_if", "rewrite", "asked", "ghost")

# Elicitive UI asks: one optional quiet question per view, attached to a top-level piece.
ASK_AXES = ("visual", "depth", "density", "pace")
ASK_VALUES = {
    "visual": (True, False),
    "depth": ("overview", "balanced", "deep"),
    "density": ("concise", "balanced", "rich"),
    "pace": ("calm", "steady", "fast"),
}
ASK_PROMPT_WORDS = 6
ASK_LABEL_WORDS = 2
_ASK_VALUE_SYNONYMS = {
    "depth": {"overview": "overview", "balanced": "balanced", "deep": "deep"},
    "density": {
        "concise": "concise", "less": "concise", "short": "concise", "light": "concise",
        "balanced": "balanced", "rich": "rich", "more": "rich", "dense": "rich",
        "detailed": "rich", "full": "rich",
    },
    "pace": {
        "calm": "calm", "slow": "calm", "steady": "steady", "normal": "steady",
        "fast": "fast", "quick": "fast",
    },
}
_ASK_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _ask_counts(session: dict[str, Any] | None) -> tuple[int, int]:
    asks = (session or {}).get("asks") or {}
    if not isinstance(asks, dict):
        return 0, 0
    try:
        shown = max(0, int(asks.get("asks_shown") or 0))
        answered = max(0, int(asks.get("asks_answered") or 0))
    except (TypeError, ValueError):
        return 0, 0
    return shown, answered


def ask_allowed(session: dict[str, Any] | None) -> bool:
    """Stop asking once two asks have been ignored (shown but never answered)."""
    shown, answered = _ask_counts(session)
    return max(0, shown - answered) < 2


def _ask_value(axis: str, raw: Any) -> Any:
    if axis == "visual":
        if isinstance(raw, bool):
            return raw
        text = str(raw or "").strip().lower()
        if text in ("true", "visual", "visual-first", "yes", "image", "figure", "diagram"):
            return True
        if text in ("false", "text", "text-first", "no", "words", "prose"):
            return False
        return None
    text = str(raw or "").strip().lower()
    return _ASK_VALUE_SYNONYMS.get(axis, {}).get(text)


def normalize_ask(raw: Any, *, session: dict[str, Any] | None, gesture: str) -> dict[str, Any] | None:
    """A valid ask from a plan, or None when it breaks the shape or the guard says no."""
    if not isinstance(raw, dict):
        return None
    if gesture in ("what_if", "rewrite"):
        return None
    if not ask_allowed(session):
        return None
    piece = str(raw.get("piece") or "").strip().lstrip("$")
    if not piece or piece == "root" or not _ASK_NAME.match(piece):
        return None
    axis = str(raw.get("axis") or "").strip().lower()
    if axis not in ASK_AXES:
        return None
    prompt = " ".join(str(raw.get("prompt") or "").split())
    if not prompt or len(prompt.split()) > ASK_PROMPT_WORDS:
        return None
    options = raw.get("options")
    if not isinstance(options, list) or len(options) != 2:
        return None
    clean: list[dict[str, Any]] = []
    for option in options:
        if not isinstance(option, dict):
            return None
        label = " ".join(str(option.get("label") or "").split())
        if not label or len(label.split()) > ASK_LABEL_WORDS:
            return None
        value = _ask_value(axis, option.get("value"))
        if value is None:
            return None
        clean.append({"label": label, "value": value})
    if clean[0]["label"].casefold() == clean[1]["label"].casefold():
        return None
    if clean[0]["value"] == clean[1]["value"]:
        return None
    return {"piece": piece, "axis": axis, "prompt": prompt, "options": clean, "answered": False}


def _same_ask_value(left: Any, right: Any) -> bool:
    if isinstance(left, bool) or isinstance(right, bool):
        return bool(left) == bool(right) and isinstance(left, bool) and isinstance(right, bool)
    return str(left) == str(right)


def _top_level_pieces(source: str) -> set[str]:
    """Statement names used as top-level blocks of the view's root Page."""
    statements, _ = openui.recover_statements(source)
    root = next((expr for name, expr, *_ in statements if name == "root"), None)
    if not isinstance(root, openui.Node) or root.name != openui.ROOT:
        return set()
    blocks = root.args[0] if root.args else None
    if not isinstance(blocks, list):
        return set()
    return {
        block.name
        for block in blocks
        if isinstance(block, openui.Ref) and block.name != "root"
    }


def _session_signals(session: dict[str, Any], views: list[dict[str, Any]]) -> dict[str, Any]:
    """A compact behaviour summary for the orchestrator: what the person did in this session."""
    counts = {"deeper": 0, "beside": 0, "compare": 0}
    known = 0
    for view in views:
        edge = str(view.get("edge") or "")
        if edge in counts:
            counts[edge] += 1
        if view.get("known"):
            known += 1
    for link in session.get("links") or []:
        if not isinstance(link, dict):
            continue
        kind = str(link.get("kind") or "")
        if kind in counts:
            counts[kind] += 1
    stored = session.get("signals") or {}
    if not isinstance(stored, dict):
        stored = {}
    dwell_total = 0
    dwell_count = 0
    try:
        dwell_total = max(0, int(stored.get("dwell_ms") or 0))
        dwell_count = max(0, int(stored.get("dwell_count") or 0))
    except (TypeError, ValueError):
        pass
    try:
        skipped = max(0, int(stored.get("skipped_by_back") or 0))
    except (TypeError, ValueError):
        skipped = 0
    return {
        **counts,
        "known": known,
        "skipped_by_back": skipped,
        "avg_dwell_ms": round(dwell_total / dwell_count) if dwell_count else None,
    }


def _record_ask_shown(run: "Run") -> None:
    asks = dict(run.session.get("asks") or {}) if isinstance(run.session.get("asks"), dict) else {}
    asks["asks_shown"] = int(asks.get("asks_shown") or 0) + 1
    asks.setdefault("asks_answered", 0)
    updated = run.store.update_session(run.session["id"], {"asks": asks})
    run.session = updated or {**run.session, "asks": asks}

# Context caps for prompts: a view source is OpenUI Lang, usually well under these.
SOURCE_CONTEXT = 9000
TOOL_RESULT_CHARS = 7000

# Plan speed: per view, a few runs that fetch something and a few lookups to choose them, each
# bounded, and discovery cached per process. Counted apart, so looking never uses up the runs.
MONID_MAX_LOOKUPS = 5
MONID_MAX_RUNS = 3
MONID_CALL_TIMEOUT = 12.0
# What of each run is kept for the pieces: the runs and the characters of each.
FETCHED_RUNS = 3
FETCHED_CHARS = 1800
DATASET_CHARS = 9000


class _DatasetReady:
    """Put on a step's event queue when a Monid run came back with a dataset."""


DATASET_READY = _DatasetReady()
FIND_TOOLS_TTL = 600.0
MAX_FIND_CACHE_ENTRIES = 128
_find_cache: dict[str, tuple[float, str]] = {}
_find_cache_lock = threading.Lock()


def clear_find_cache() -> None:
    with _find_cache_lock:
        _find_cache.clear()


def _purge_find_cache_locked(now: float, *, reserve: int = 0) -> None:
    expired = [
        key
        for key, (saved_at, _reply) in _find_cache.items()
        if now - saved_at >= FIND_TOOLS_TTL
    ]
    for key in expired:
        _find_cache.pop(key, None)
    limit = max(0, MAX_FIND_CACHE_ENTRIES - reserve)
    while len(_find_cache) > limit:
        oldest = min(_find_cache.items(), key=lambda item: item[1][0])[0]
        _find_cache.pop(oldest, None)


def _find_cache_get(key: str) -> str | None:
    now = time.monotonic()
    with _find_cache_lock:
        entry = _find_cache.get(key)
        if entry is None:
            return None
        saved_at, reply = entry
        if now - saved_at >= FIND_TOOLS_TTL:
            _find_cache.pop(key, None)
            return None
        return reply


def _find_cache_put(key: str, reply: str) -> None:
    now = time.monotonic()
    with _find_cache_lock:
        _purge_find_cache_locked(now, reserve=1)
        _find_cache[key] = (now, reply)


_COMPACT_MARKER = "…"


def _clone_json(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _clone_json(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_clone_json(item) for item in value]
    return value


def _longest_string(value: Any) -> tuple[int, tuple[Any, ...] | None]:
    best_len = 0
    best_path: tuple[Any, ...] | None = None

    def walk(node: Any, path: tuple[Any, ...]) -> None:
        nonlocal best_len, best_path
        if isinstance(node, str):
            if len(node) > best_len:
                best_len, best_path = len(node), path
        elif isinstance(node, dict):
            for key, item in node.items():
                walk(item, path + (key,))
        elif isinstance(node, list):
            for index, item in enumerate(node):
                walk(item, path + (index,))

    walk(value, ())
    return best_len, best_path


def _get_path(value: Any, path: tuple[Any, ...]) -> Any:
    node = value
    for part in path:
        node = node[part]
    return node


def _set_path(value: Any, path: tuple[Any, ...], replacement: Any) -> Any:
    if not path:
        return replacement
    node = value
    for part in path[:-1]:
        node = node[part]
    node[path[-1]] = replacement
    return value


_EPOCH_KEYS = frozenset({"timestamp", "time", "date", "datetime", "ts", "epoch"})


def _condense_data(value: Any, key: str = "") -> Any:
    """A dataset with its noise taken out: long floats rounded, unix times written as dates.

    Rows of a price series carry fifteen digits of float and an epoch; a model reading them
    drafts a chart just as well from `312.24` and `2022-01-01`, in a third of the characters.
    """
    if isinstance(value, dict):
        return {name: _condense_data(item, str(name).lower()) for name, item in value.items()}
    if isinstance(value, list):
        return [_condense_data(item, key) for item in value]
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and key in _EPOCH_KEYS and 10**9 <= value < 4 * 10**9:
        return time.strftime("%Y-%m-%d", time.gmtime(value))
    if isinstance(value, float):
        return round(value, 2) if abs(value) >= 1 else float(f"{value:.3g}")
    return value


def _compact(value: Any, limit: int = TOOL_RESULT_CHARS) -> str:
    text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    if len(text) <= limit:
        return text
    trimmed = _clone_json(value)
    for _ in range(256):
        text = json.dumps(trimmed, ensure_ascii=False, separators=(",", ":"))
        excess = len(text) - limit
        if excess <= 0:
            return text
        longest, path = _longest_string(trimmed)
        if path is None or longest <= len(_COMPACT_MARKER):
            break
        current = _get_path(trimmed, path)
        keep = max(0, len(current) - excess - len(_COMPACT_MARKER))
        trimmed = _set_path(trimmed, path, current[:keep] + _COMPACT_MARKER)
    text = json.dumps(trimmed, ensure_ascii=False, separators=(",", ":"))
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
            "video, and more. Returns ranked endpoint cards with provider, endpoint, description, "
            "price and metrics (status, runTimeMs.p50). Call this first to see what exists for the topic."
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
            "Returns the output and cost. Keep runs small and only call tools that help this view. "
            "If the schema has its own timeout parameter, set it to 10 seconds or less."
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

BROWSE_CATEGORY_TOOL = {
    "type": "function",
    "function": {
        "name": "browse_category",
        "description": (
            "List every endpoint of one Monid catalogue category, each with what it does and its "
            "price. Use an id from the category index in the instructions. Free and fast: read it "
            "to choose the endpoint, then call tool_input and run_tool."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "category": {"type": "string", "description": "A category id from the index."},
            },
            "required": ["category"],
        },
    },
}

MONID_TOOLS = [FIND_TOOLS_TOOL, TOOL_INPUT_TOOL, RUN_TOOL_TOOL]


def _catalog_tools() -> list[dict[str, Any]]:
    """The tool set when the catalogue is on: find_tools can search inside a category."""
    find = json.loads(json.dumps(FIND_TOOLS_TOOL))
    find["function"]["parameters"]["properties"]["category"] = {
        "type": "string",
        "description": "Optional category id from the index: search only inside that category.",
    }
    return [find, BROWSE_CATEGORY_TOOL, TOOL_INPUT_TOOL, RUN_TOOL_TOOL]


def catalog_on() -> bool:
    return get_settings().explore_monid_catalog


_URL_KEYS = ("url", "link", "source_page_url", "id", "href", "webUrl", "sourceUrl", "source_url")
_TITLE_KEYS = ("title", "name", "headline", "label")
_IMAGE_KEYS = (
    "image",
    "image_url",
    "imageUrl",
    "thumbnail",
    "thumbnail_url",
    "thumbnailUrl",
    "og:image",
    "og_image",
    "ogImage",
    "images",
    "photos",
    "src",
)
_SNIPPET_KEYS = (
    "snippet",
    "text",
    "summary",
    "publication_info",
    "description",
    "excerpt",
    "content",
)
_SNIPPET_LIMIT = 200
_CREDIT_KEYS = ("credit", "attribution", "author", "photographer", "creator", "artist")
_CREDIT_LIMIT = 200


def _norm_key(key: Any) -> str:
    return re.sub(r"[^a-z0-9]", "", str(key).lower())


_IMAGE_KEY_NORMS = frozenset(_norm_key(entry) for entry in _IMAGE_KEYS)


def _normalized_item(item: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in item.items():
        out.setdefault(_norm_key(key), value)
    return out


def _is_image_key(key: Any) -> bool:
    raw = str(key).strip().lower()
    if re.match(r"^(?:images?|photos?|thumbnails?)\[\d+\]$", raw):
        return True
    return _norm_key(key) in _IMAGE_KEY_NORMS


def source_key(source: dict[str, Any]) -> str:
    """A stable identity for a source, so the stream does not send the same one twice."""
    url = str(source.get("url") or "").strip().rstrip("/").lower()
    if url:
        return f"url:{url}"
    return f"title:{str(source.get('title') or '').strip().lower()}"


def _source_kind(item: dict[str, Any], provider: str, endpoint: str) -> str:
    raw = str(item.get("kind") or "").strip().lower()
    if raw in SOURCE_KINDS:
        return raw
    text = " ".join(
        [str(item.get(key) or "") for key in _TITLE_KEYS] + [provider, endpoint]
    ).lower()
    if any(word in text for word in ("paper", "arxiv", "scholar", "pubmed", "doi", "journal")):
        return "paper"
    if any(word in text for word in ("news", "headline")):
        return "news"
    if any(word in text for word in ("image", "img", "photo", "picture")):
        return "image"
    if any(word in text for word in ("video", "youtube", "vimeo")):
        return "video"
    if any(word in text for word in ("data", "dataset", "stat", "csv", "table")):
        return "data"
    return "web"


def _url_of(item: dict[str, Any]) -> str:
    normalized = _normalized_item(item)
    for key in _URL_KEYS:
        value = normalized.get(_norm_key(key))
        if isinstance(value, str) and is_http_url(value):
            return value.strip()
    return ""


def _title_of(item: dict[str, Any]) -> str:
    normalized = _normalized_item(item)
    for key in _TITLE_KEYS:
        candidate = normalized.get(_norm_key(key))
        if isinstance(candidate, str) and candidate.strip():
            return candidate.strip()
    return ""


def _is_https(value: str) -> bool:
    return value.strip().lower().startswith("https://")


def _https_url(value: Any) -> str:
    """A direct https image URL from a string or a small object with url/src/href."""
    if isinstance(value, dict):
        normalized = _normalized_item(value)
        for key in ("url", "src", "href", "imageUrl", "contentUrl", "image"):
            candidate = normalized.get(_norm_key(key))
            if isinstance(candidate, str) and _is_https(candidate):
                return candidate.strip()
        return ""
    if isinstance(value, str):
        candidate = value.strip()
        if _is_https(candidate):
            return candidate
    return ""


def _image_of(item: dict[str, Any], *, url: str = "", kind: str = "") -> str:
    """The item's direct https image URL, if it has one (or is itself an image)."""
    for key, value in item.items():
        if not _is_image_key(key):
            continue
        if isinstance(value, list):
            for entry in value:
                found = _https_url(entry)
                if found:
                    return found
        else:
            found = _https_url(value)
            if found:
                return found
    if kind == "image" and url.strip().lower().startswith("https://"):
        return url
    return ""


def _snippet_of(item: dict[str, Any]) -> str:
    """A short plain-text snippet, at most 200 characters."""
    normalized = _normalized_item(item)
    for key in _SNIPPET_KEYS:
        value = normalized.get(_norm_key(key))
        if isinstance(value, str) and value.strip():
            text = " ".join(strip_html(value).split())
            return text[:_SNIPPET_LIMIT]
    return ""


def _provider_from(item: dict[str, Any]) -> str:
    provider = str(item.get("provider") or "").strip()
    if provider:
        return provider
    via = str(item.get("via") or "").strip()
    parts = via.split("/")
    if len(parts) >= 3 and parts[0] == "monid":
        return parts[1].strip()
    return ""


def _credit_of(item: dict[str, Any]) -> str:
    normalized = _normalized_item(item)
    for key in _CREDIT_KEYS:
        value = normalized.get(_norm_key(key))
        if isinstance(value, dict):
            value = value.get("name") or value.get("text") or value.get("value")
        if isinstance(value, str) and value.strip():
            return " ".join(strip_html(value).split())[:_CREDIT_LIMIT]
    return ""


def _source_dict(
    *,
    title: str,
    url: str,
    kind: str,
    via: str,
    provider: str,
    image: str = "",
    snippet: str = "",
    credit: str = "",
) -> dict[str, Any]:
    source: dict[str, Any] = {
        "title": strip_html(title).strip(),
        "url": url,
        "kind": kind,
        "via": via,
        "provider": provider,
    }
    if image:
        source["image"] = image
    if snippet:
        source["snippet"] = strip_html(snippet).strip()[:_SNIPPET_LIMIT]
    if credit:
        source["credit"] = strip_html(credit).strip()[:_CREDIT_LIMIT]
    return source


def _sources_from_output(
    output: Any, *, provider: str, endpoint: str, limit: int = 8
) -> list[dict[str, Any]]:
    """The real sources found in a Monid run's output, as source dicts."""
    if isinstance(output, str):
        try:
            output = json.loads(output)
        except ValueError:
            return []
    found: list[dict[str, Any]] = []
    seen_urls: set[str] = set()
    seen_objects: set[int] = set()

    def walk(value: Any) -> None:
        if len(found) >= limit:
            return
        if isinstance(value, dict):
            ident = id(value)
            if ident in seen_objects:
                return
            seen_objects.add(ident)
            url = _url_of(value)
            if url:
                title = _title_of(value)
                if url not in seen_urls:
                    seen_urls.add(url)
                    endpoint_path = endpoint.strip("/")
                    via = f"monid/{provider}/{endpoint_path}" if provider and endpoint_path else ""
                    kind = _source_kind(value, provider, endpoint)
                    found.append(
                        _source_dict(
                            title=title or url,
                            url=url,
                            kind=kind,
                            via=via,
                            provider=provider.strip(),
                            image=_image_of(value, url=url, kind=kind),
                            snippet=_snippet_of(value),
                            credit=_credit_of(value),
                        )
                    )
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)

    walk(output)
    return found


def _endpoint_key(provider: str, endpoint: str) -> tuple[str, str]:
    return (
        str(provider or "").strip().lower(),
        str(endpoint or "").strip().lstrip("/").lower(),
    )


_IMAGE_HINTS = ("image", "photo", "picture", "thumbnail", "unsplash", "pexels", "pixabay")


def _is_image_tool(provider: str, endpoint: str, card: dict[str, Any] | None) -> bool:
    card = card or {}
    text = " ".join(
        [
            provider,
            endpoint,
            str(card.get("displayName") or ""),
            str(card.get("displayDescription") or ""),
            str(card.get("description") or ""),
            " ".join(str(tag) for tag in (card.get("tags") or []) if isinstance(tag, str)),
            " ".join(str(cat) for cat in (card.get("categories") or []) if isinstance(cat, str)),
        ]
    ).lower()
    return any(hint in text for hint in _IMAGE_HINTS)


def _monid_status(
    name: str, args: dict[str, Any], card: dict[str, Any] | None = None
) -> str:
    """A short, human line for the stream while a Monid tool runs (no endpoint paths)."""
    if name == "find_tools":
        query = str(args.get("query") or "").strip()
        return f"Searching {query} · Monid" if query else "Searching for tools · Monid"
    if name == "browse_category":
        wanted = str(args.get("category") or "").strip().lower()
        named = next((c.name for c in catalog.index() if c.id == wanted), "")
        return f"Browsing {named} · Monid" if named else "Browsing tools · Monid"
    provider = str(args.get("provider") or "").strip()
    endpoint = str(args.get("endpoint") or "").strip()
    display = str((card or {}).get("displayName") or "").strip()
    if name == "tool_input":
        label = display or provider
        return f"Checking {label} · Monid" if label else "Checking a tool · Monid"
    if name == "run_tool":
        if _is_image_tool(provider, endpoint, card):
            return "Fetching an image · Monid"
        label = display or provider
        return f"Reading {label} · Monid" if label else "Reading a tool · Monid"
    return f"Using {name} · Monid"


def _clamp_endpoint_timeout(raw: dict[str, Any]) -> dict[str, Any]:
    """Keep an endpoint's own timeout parameter at 10 seconds or less."""
    return monid.clamp_endpoint_timeout(raw)


class MonidTools:
    """The function-tool runner for one Explore step, with the session budget checked here."""

    def __init__(
        self,
        client: monid.MonidClient,
        *,
        max_cost: float,
        budget_left: float | None = None,
        budget: float | None = None,
        store: ExploreStore,
        session_id: str,
        statuses: list[str],
        events: queue.Queue | None = None,
        call_timeout: float | None = None,
        max_lookups: int | None = None,
        max_runs: int | None = None,
        cancel: threading.Event | None = None,
    ) -> None:
        self.client = client
        self.max_cost = float(max_cost)
        # The budget is read fresh on every run and reserved atomically; `budget_left` is only
        # accepted for older direct callers and is not used as a snapshot.
        self.session_budget = float(
            budget if budget is not None else get_settings().explore_session_budget
        )
        self.store = store
        self.session_id = session_id
        self.statuses = statuses
        self.events = events
        self.call_timeout = MONID_CALL_TIMEOUT if call_timeout is None else call_timeout
        self.max_lookups = MONID_MAX_LOOKUPS if max_lookups is None else max_lookups
        self.max_runs = MONID_MAX_RUNS if max_runs is None else max_runs
        self.cancel = cancel or threading.Event()
        self.lookups_made = 0
        self.runs_made = 0
        self._count_lock = threading.Lock()
        # The model may ask for several calls in one turn; the client runs them at once.
        self.parallel_safe = True
        self.budget_logged = False
        self.cards: dict[tuple[str, str], dict[str, Any]] = {}
        # What this step's runs returned, kept short, for the pieces drawn from real numbers.
        self.fetched: list[dict[str, Any]] = []

    def _emit(self, event: dict[str, Any]) -> None:
        if self.events is not None:
            self.events.put(event)

    def _card(self, provider: str, endpoint: str) -> dict[str, Any] | None:
        return self.cards.get(_endpoint_key(provider, endpoint))

    def _remember_card(self, provider: str, endpoint: str, card: dict[str, Any]) -> None:
        if not provider or not endpoint:
            return
        key = _endpoint_key(provider, endpoint)
        existing = self.cards.get(key) or {}
        merged = {**existing, **{k: v for k, v in card.items() if v is not None}}
        self.cards[key] = merged

    def _status(self, name: str, args: dict[str, Any]) -> None:
        provider = str(args.get("provider") or "").strip()
        endpoint = str(args.get("endpoint") or "").strip()
        card = self._card(provider, endpoint) if name in ("tool_input", "run_tool") else None
        text = _monid_status(name, args, card)
        self.statuses.append(text)
        self._emit({"type": "status", "text": text})

    def _with_timeout(self, fn, *args, **kwargs):
        """Run one Monid request in a worker, bounded by the per-call timeout."""
        if not self.call_timeout or self.call_timeout <= 0:
            return fn(*args, **kwargs)
        result: dict[str, Any] = {}

        def call() -> None:
            try:
                result["value"] = fn(*args, **kwargs)
            except BaseException as exc:  # handed back to the calling thread
                result["error"] = exc

        worker = threading.Thread(target=call, daemon=True, name="explore-monid-call")
        worker.start()
        worker.join(self.call_timeout)
        if worker.is_alive():
            raise MonidError(
                "The tool call took too long, so Explore stopped waiting. "
                "Continue with what you have.",
                timed_out=True,
            )
        if "error" in result:
            raise result["error"]
        return result.get("value")

    def schemas(self) -> list[dict[str, Any]]:
        return _catalog_tools() if catalog_on() and catalog.index() else list(MONID_TOOLS)

    def _log_budget(self) -> None:
        if not self.budget_logged:
            self.budget_logged = True
            log.warning(
                "explore session %s reached its Monid budget; tools are off for the session",
                self.session_id,
            )

    def _cancelled(self) -> bool:
        return self.cancel.is_set()

    def _current_cost(self) -> float | None:
        try:
            session = self.store.get_session(self.session_id)
        except Exception as exc:
            log.warning("couldn't read Explore session cost: %s", exc)
            return None
        if session is None:
            return None
        return float(session.get("cost_usd") or 0)

    def _settle(self, reserved: float, actual: float | None, *, keep_reserved: bool = False) -> float | None:
        """Reconcile the amount reserved before a run with what Monid reported."""
        if actual is None:
            if keep_reserved:
                total = self._current_cost()
                if total is not None and self.session_budget - total <= 1e-9:
                    self._log_budget()
                return total
            actual = 0.0
        delta = round(float(actual) - float(reserved), 6)
        total: float | None = None
        if abs(delta) >= 1e-9:
            try:
                total = self.store.adjust_cost(self.session_id, delta)
            except Exception as exc:  # budget accounting must not break the stream
                log.warning("couldn't adjust Explore tool cost: %s", exc)
                total = self._current_cost()
        else:
            total = self._current_cost()
        if total is not None and self.session_budget - total <= 1e-9:
            self._log_budget()
        return total

    def __call__(self, name: str, args: dict[str, Any]) -> str:
        args = args if isinstance(args, dict) else {}
        known = {"find_tools", "tool_input", "run_tool"}
        if catalog_on():
            known.add("browse_category")
        if name not in known:
            return "There is no such tool. The tools you have are " + ", ".join(sorted(known)) + "."
        if self._cancelled():
            return "This step was cancelled. Continue with what you have."
        with self._count_lock:
            if name == "run_tool":
                self.runs_made += 1
                over_runs = self.runs_made > self.max_runs
            else:
                self.lookups_made += 1
                over_lookups = self.lookups_made > self.max_lookups
        if name == "run_tool":
            if over_runs:
                return (
                    f"This view has already used its {self.max_runs} tool runs. "
                    "Continue with what you have."
                )
        elif over_lookups:
            return (
                "This view has looked for tools enough. Run one of those you found, or "
                "continue with what you have."
            )
        self._status(name, args)
        spent = self._current_cost()
        if spent is None:
            return "The Monid budget could not be checked, so Explore skipped the tool call. Continue with what you have."
        remaining = round(self.session_budget - spent, 6)
        if remaining <= 0:
            self._log_budget()
            return "The Monid budget for this session is used up. Continue with what you have."
        try:
            if name == "find_tools":
                query = str(args.get("query") or "").strip()
                if not query:
                    return "find_tools needs a query."
                in_category = ""
                if catalog_on():
                    wanted = str(args.get("category") or "").strip().lower()
                    if wanted and any(c.id == wanted for c in catalog.index()):
                        in_category = wanted
                cache_key = " ".join(query.lower().split())
                if in_category:
                    cache_key = f"{in_category}:{cache_key}"
                cached = _find_cache_get(cache_key)
                if cached is not None:
                    try:
                        saved = json.loads(cached)
                        for item in saved.get("items") or []:
                            if isinstance(item, dict):
                                self._remember_card(
                                    str(item.get("provider") or ""),
                                    str(item.get("endpoint") or ""),
                                    item,
                                )
                    except (ValueError, TypeError):
                        pass
                    return cached
                if self._cancelled():
                    return "This step was cancelled. Continue with what you have."
                limit = args.get("limit", 5)
                try:
                    limit = int(limit)
                except (TypeError, ValueError):
                    limit = 5
                if in_category:
                    body = self._with_timeout(
                        self.client.discover, query, limit, category=in_category
                    )
                else:
                    body = self._with_timeout(self.client.discover, query, limit)
                items = body.get("items") or body.get("results") or []
                cards = []
                for item in items if isinstance(items, list) else []:
                    if not isinstance(item, dict):
                        continue
                    card = {
                        key: item[key]
                        for key in (
                            "provider", "providerName", "endpoint", "displayName",
                            "displayDescription", "description", "price", "tags",
                            "categories", "score",
                        )
                        if item.get(key) is not None
                    }
                    metrics = item.get("metrics")
                    if isinstance(metrics, dict):
                        compact_metrics: dict[str, Any] = {}
                        if metrics.get("status") is not None:
                            compact_metrics["status"] = metrics["status"]
                        run_time = metrics.get("runTimeMs")
                        if isinstance(run_time, dict):
                            if run_time.get("p50") is not None:
                                compact_metrics["runTimeMs"] = {"p50": run_time["p50"]}
                        elif run_time is not None:
                            compact_metrics["runTimeMs"] = run_time
                        if compact_metrics:
                            card["metrics"] = compact_metrics
                    cards.append(card)
                    self._remember_card(
                        str(item.get("provider") or ""),
                        str(item.get("endpoint") or ""),
                        card,
                    )
                reply = _compact({"items": cards, "total": body.get("total", len(cards))})
                _find_cache_put(cache_key, reply)
                return reply
            if name == "browse_category":
                wanted = str(args.get("category") or "").strip().lower()
                page = self._with_timeout(catalog.page, wanted) if wanted else []
                if not page:
                    return "That is not a category id from the index. Pick one from the index."
                for row in page:
                    self._remember_card(
                        row.provider, row.endpoint, {"displayName": row.name or None}
                    )
                return self._with_timeout(catalog.page_text, wanted)
            if name == "tool_input":
                provider = str(args.get("provider") or "").strip()
                endpoint = str(args.get("endpoint") or "").strip()
                if not provider or not endpoint:
                    return "tool_input needs provider and endpoint from find_tools."
                if self._cancelled():
                    return "This step was cancelled. Continue with what you have."
                # An endpoint's schema does not change from one view to the next: keep it.
                inspect_key = "inspect:%s:%s" % _endpoint_key(provider, endpoint)
                cached_schema = _find_cache_get(inspect_key)
                if cached_schema is not None:
                    return cached_schema
                inspected = self._with_timeout(self.client.inspect, provider, endpoint)
                if isinstance(inspected, dict):
                    self._remember_card(provider, endpoint, inspected)
                reply = _compact(inspected)
                if isinstance(inspected, dict) and inspected:
                    _find_cache_put(inspect_key, reply)
                return reply
            provider = str(args.get("provider") or "").strip()
            endpoint = str(args.get("endpoint") or "").strip()
            if not provider or not endpoint:
                return "run_tool needs provider and endpoint from find_tools."
            amount = round(min(self.max_cost, remaining), 6)
            if amount <= 0:
                self._log_budget()
                return "The Monid budget for this session is used up. Continue with what you have."
            try:
                reserved = self.store.reserve_cost(self.session_id, amount, self.session_budget)
            except Exception as exc:
                log.warning("couldn't reserve Explore tool cost: %s", exc)
                return (
                    "The Monid budget could not be reserved, so Explore skipped the tool call. "
                    "Continue with what you have."
                )
            if not reserved:
                self._log_budget()
                return "The Monid budget for this session is used up. Continue with what you have."
            if self._cancelled():
                self._settle(amount, 0.0)
                return "This step was cancelled. Continue with what you have."
            endpoint_input = args.get("input") if isinstance(args.get("input"), dict) else {}
            endpoint_input = _clamp_endpoint_timeout(endpoint_input)
            try:
                result = self._with_timeout(
                    self.client.run,
                    provider,
                    endpoint,
                    endpoint_input,
                    max_cost=amount,
                )
            except MonidError as exc:
                self._settle(amount, exc.cost, keep_reserved=exc.timed_out)
                return str(exc)
            except Exception:
                self._settle(amount, 0.0)
                raise
            cost = float(result.get("cost") or 0.0)
            session_total = self._settle(amount, cost)
            found = _sources_from_output(
                result.get("output"), provider=provider, endpoint=endpoint
            )
            for source in found:
                self._emit({"type": "source", "source": source})
            # A run that brought numbers rather than pages is a dataset: kept whole enough to
            # draw from, and announced so a view already written can be given its chart.
            dataset = not found and result.get("output") not in (None, "", [], {})
            if len(self.fetched) < FETCHED_RUNS and result.get("output") not in (None, "", [], {}):
                self.fetched.append(
                    {
                        "provider": provider,
                        "endpoint": endpoint,
                        "data": _compact(
                            _condense_data(result.get("output")) if dataset else result.get("output"),
                            DATASET_CHARS if dataset else FETCHED_CHARS,
                        ),
                        "dataset": dataset,
                    }
                )
                if dataset:
                    self._emit(DATASET_READY)
            if session_total is None:
                session_total = self._current_cost() or 0.0
            log.info(
                "explore monid run session_id=%s provider=%s endpoint=%s run_id=%s "
                "cost_usd=%.6f session_cost_usd=%.6f",
                self.session_id,
                provider,
                endpoint,
                result.get("runId") or "",
                cost,
                session_total,
            )
            reply = _compact(
                {
                    "status": result.get("status"),
                    "output": result.get("output"),
                    "cost": cost,
                    "httpStatus": result.get("httpStatus"),
                    "runId": result.get("runId"),
                }
            )
            if self.session_budget - float(session_total) <= 1e-9:
                reply += "\nThe session's Monid budget is used up. Continue with what you have."
            return reply
        except MonidError as exc:
            return str(exc)
        except Exception as exc:  # never let one tool failure break the view
            log.warning("Monid tool %s failed: %s", name, exc)
            return "The tool call failed. Continue with what you have."


def make_monid_tools(
    store: ExploreStore,
    session: dict[str, Any],
    statuses: list[str],
    *,
    events: queue.Queue | None = None,
    cancel: threading.Event | None = None,
) -> MonidTools | None:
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
        budget=budget,
        store=store,
        session_id=session["id"],
        statuses=statuses,
        events=events,
        cancel=cancel,
    )


# -- prompts -----------------------------------------------------------------------------------

ORCHESTRATOR_SYSTEM = """\
You plan one view of Explore, a space in Kolmi to wander through any topic. Exploration, not \
tutoring: no quizzes, exercises, learning objectives, scores or progress. The person moves by \
clicking pieces in the view or typing a request; every step is a fresh generated view on the map.

You get the session topic and regions, the person's preferences, the trail of views visited, the \
view in focus, the gesture, the selected piece, the person's text, and any compare or ghost \
context. You may call Monid tools to pull real external material (recent papers, web pages, \
news, images, data, video) when it makes this view better. Always consider fetching one real \
image or one real number/dataset through Monid when it makes the view better, especially when \
the person's preferences are visual-first. Decide freely which tool fits.

These endpoints were checked live and take the input shown, so run them straight away, without \
find_tools or tool_input (the list is a starting point, not a rule):
{PLAYBOOK}

Time is the cost that matters: put the runs that do not depend on each other in the same turn \
(they run at once), and give each its own query for this view's subject, not the session topic. \
Use find_tools and tool_input only when nothing above fits, then run what you found. Keep tool \
calls few and purposeful: usually one search plus one image or dataset. find_tools cards show \
each endpoint's price and metrics (status and runTimeMs.p50): prefer healthy/stable, fast and \
cheap endpoints and small result counts. When an endpoint's input schema has its own timeout \
parameter, pass 10 seconds or less.

Cite real sources only: each source is {title, url, kind, via, provider, image?, snippet?, credit?}, \
with kind one of paper, web, news, image, data, video, via like \
"monid/<provider>/<endpoint>", provider the Monid provider slug (for example "exa"), snippet \
at most 200 characters, credit the author/licence when the item carries one, and image a direct \
https image URL only when the item is an image or has one. When a fetched item has an image URL, \
include it in the source's "image" field so the UI can place it. Never invent a URL, a number or \
a fact. If no source was found, return an empty sources list.

Allowed values: icon must be one name from the app icon set listed in the user message; \
relation must be one of part_of, leads_to, causes, example_of, contrasts, precedes, used_in, \
related; region must be one of the session's region ids (on start, one of the regions you \
return); kind must be one of paper, web, news, image, data, video. Return 2 to 4 related topics \
(the view's next doors) and at most 4 ghosts.

Related items are the branches under the view: 2 to 4 next doors, each with a short title, an \
icon, a relation and a blurb. The blurb is one plain line of at most 90 characters that gives \
scent of what is behind that door (a concrete hook, not a restatement of the title); no trailing \
period needed.

Answer only with a JSON object in this shape:
{
  "title": "short view title, not repeating the session topic unless it is the start",
  "icon": "one name from the app icon set",
  "region": "id of one of the session's regions",
  "summary": "one sentence saying what this view shows",
  "brief": "rich, concrete plan for the UI agent: what to show, which facts/values to include, what structure or visual to lead with, what to emphasize",
  "sources": [{"title": "...", "url": "https://...", "kind": "paper", "via": "monid/provider/endpoint", "provider": "provider", "image": "https://...", "snippet": "..."}],
  "related": [{"title": "...", "icon": "...", "relation": "part_of|leads_to|causes|example_of|contrasts|precedes|used_in|related", "blurb": "one plain line, at most 90 characters"}],
  "ghosts": [{"title": "...", "icon": "...", "region": "...", "relation": "related"}],
  "regions": [{"id": "short-id", "title": "Region", "icon": "..."}]
}
Omit "from" on ghosts: the server anchors each ghost to the new view.

You may include one optional "ask" on a view: a quiet, low-assertiveness question attached to one top-level piece, only when the trail or the person's behaviour suggests a preference is unclear (for example they skipped text-heavy views, compared a lot, or their preferences are unset on that axis). Never include an ask when two or more asks were already ignored in this session (shown minus answered is 2 or more), and never on a single-statement replacement (what_if, rewrite, or asked on a piece). Omit "ask" when not asking. Its shape is:
"ask": {"piece": "statement name of a top-level block in this view", "axis": "visual|depth|density|pace", "prompt": "short proposition, at most 6 words, like Less text here?", "options": [{"label": "Less", "value": "concise"}, {"label": "More", "value": "rich"}]}
Exactly two options, each label at most 2 words. Allowed option values per axis: visual true or false; depth overview, balanced or deep; density concise, balanced or rich; pace calm, steady or fast. The ask never blocks the piece and disappears when the view is left.

On gesture "start", also return "regions": 4 to 7 broad regions that map the topic's territory \
(for example Molecules, Cells, Circuits, Brain, Behaviour, Disease for neuroscience). Each \
region has a short id, a title and an icon. Make the first view a breadth overview of the whole \
territory, with the regions as doors whose scent gives their relation word (part_of, leads_to, \
causes, example_of, contrasts, precedes, used_in, related); go depth-first only when the person's \
preferences clearly ask for depth or the query is narrow. On later gestures omit or ignore \
"regions" and put the view in one of the session's existing regions.

For gesture "asked" with no selected piece, add "in_place": true when the request belongs to the \
current view and should add to or adjust it; set "in_place": false to open a new view when it is \
a different topic. For "what_if", "rewrite", or "asked" on a selected block or span, keep the \
title, icon and region, leave related and ghosts empty, and write the brief for changing only \
the selected statement named by the selected piece's ref; sources may be empty so the current \
view's sources stay. The brief must describe the new content of that one statement, not a whole \
new view.

The view should feel like Explore, not a lesson. Ask in the brief for the shape that fits this \
subject (Steps for a process, Table for a comparison, a source image for a place or object, a \
Figure for a system of parts, short Text for an idea), not the same layout every time; use \
Diagram only for a real picture such as a molecule, an anatomy or a mechanism, and Artifact \
only when the person should touch or change something. \
Include one striking bold line for a key fact or number, and Steps, Cards or Table when useful. \
Respect prefs (visual vs text, overview/balanced/deep, known topics, pace) and avoid repeating \
what the person already knows or what nearby views covered."""
ORCHESTRATOR_SYSTEM = ORCHESTRATOR_SYSTEM.replace("{PLAYBOOK}", playbook.prompt_text())

_FIND_ONLY_WHEN = "Use find_tools and tool_input only when nothing above fits, then run what you found. "

CATALOG_GUIDE = """\
The list holds general tools. When the subject belongs to a field of its own (markets, weather, \
patents, code, video, places, law, demographics, events, scholarly work) or the list has nothing \
for what this view needs, look in Monid's catalogue instead: pick, by your own judgment, the \
category below that fits the subject and the kind of material, read it with browse_category (every \
endpoint it holds, with what it does and its price) or search inside it with find_tools and its \
category, then tool_input and run what fits. Do not search the whole catalogue with the subject's \
own words: they find tools about unrelated things. Categories, as `id | name (endpoints): what it \
covers`:
{INDEX}

"""


def research_system() -> str:
    """The prompt of the research pass: the orchestrator prompt, plus the catalogue index when on."""
    if not catalog_on():
        return ORCHESTRATOR_SYSTEM
    index = catalog.index_text()
    if not index or _FIND_ONLY_WHEN not in ORCHESTRATOR_SYSTEM:
        return ORCHESTRATOR_SYSTEM
    guide = CATALOG_GUIDE.replace("{INDEX}", index)
    text = ORCHESTRATOR_SYSTEM.replace(_FIND_ONLY_WHEN, "", 1)
    return text.replace("Cite real sources only", guide + "Cite real sources only", 1)


EXPLORE_VIEW_GUIDE = """\
You are writing one generated view of Explore in Kolmi, a space to wander through any topic. \
It is exploration, not tutoring: no quizzes, exercises, tests, learning objectives, progress, \
scores or "check yourself" questions.

One view is in focus at a time. Its title, icon and source chips are drawn by the app from the \
plan; do not repeat the view title as a Heading.

Shape the view like this:
- Choose the shape from the subject, not from a fixed layout: a process can open with Steps, \
a comparison with a Table, a number with KeyFigures, a place or object with its image, a system \
of parts with a Figure, an idea with two or three sentences. Do not default to "figure, bold \
line, paragraph, cards".
- Open with something readable at once, usually one or two short sentences. A Figure is one \
option among others: use it only when the relations between parts are the point, and Chart \
only with real numbers from the brief or sources (axes, units, source and date).
- `Artifact(title, brief, height?)` is an interactive piece, for something better understood by \
touching it or seeing it live than by reading it. Whether a view has one, and where, is your \
call. Another model builds it from your brief while you write, so the brief says what the person \
touches, what changes and the real numbers or rules it follows. Do not write `piece`.
- Use Diagram only when a real picture is needed that neither Figure nor Chart can show (a \
molecule, an anatomy, a mechanism, a curve or timeline); it is drawn from a brief the same way. \
Neither replaces a Figure or Chart that already shows the idea.
- On gesture "start", give breadth: a short overview of the topic plus the session's regions as \
doors, so the person can pick a branch. Each door's text says in plain words, in the view's language, what is behind it and how \
it connects; never prefix it with a relation label such as "Part of:" or "Leads to:". Write no sentence that introduces or explains the cards, \
and never call them doors on screen. Use Cards or a Figure grid for those doors; go \
depth-first only when the brief or preferences clearly ask for depth.
- If there is one striking number or fact, give it one short standalone bold line (Text) near \
the top, like a stat. Do not repeat it elsewhere.
- Keep it short and scannable: one idea per block, little prose, concrete facts from the brief \
and sources.
- Use Steps for an ordered process, Cards for a few parallel things, Table to compare, Callout \
sparingly. Keep Diagram for a real picture and Artifact for interaction; neither replaces a \
Figure or Chart that already shows the idea.
- Respect the person's preferences: visual-first leads with visuals; text-first leads with text; \
overview means fewer blocks and regional doors; deep means more substance.
- Concept links: mark 3 to 6 key concepts of the view in Text/Markdown as \
`[word](concept:slug)` (slug lowercase letters, digits and hyphens, for example \
`[synapse](concept:synapse)`). Link only real concepts worth their own page, never more than \
one link per concept, and never in headings or inside Cards. Use no scheme other than https or \
concept:, and never put concept: links in images, Card href or sources.
- Cite sources where a fact comes from by naming the source or linking its URL in Text or a \
caption. Never invent URLs, numbers or facts not in the brief or sources.
- Source images: when a source has an image URL, use the real image and its credit. For the \
main image with parts worth explaining, use `ImageParts(image, alt, parts, caption?, credit?)` \
with `parts` as `ImagePart(title, text)` entries: the parts appear as buttons listed under the \
image, never as markers or numbers placed on the picture (the app does not know where an \
arbitrary image's parts are). For other real images use `ImageCards([card, ...])` with \
`ImageCard(image, title, text?, credit?)`. A single card may still use `Card(title, text?, \
href?, image?)` inside `Cards([card])`; never put a Card directly in Page's blocks. Use only \
image URLs and credits listed under sources; never invent or guess an image URL or credit.
- Reading column: keep the view scannable. Real numbers from the brief or sources may go in \
`KeyFigures([figure, ...])` with `KeyFigure(value, label, note?)` (no invented numbers). Do \
not repeat in prose what an image or figures already say.
- Use the catalogue's icon and colour names, one colour per concept across the view.

Three different shapes, only to show the range (never copy one):
root = Page([intro, steps, doors])
intro = Text("A [neuron](concept:neuron) passes a signal on by releasing [neurotransmitters](concept:neurotransmitter).")
steps = Steps([s1, s2])
s1 = StepItem("The pulse arrives", "An electrical spike reaches the end of the axon.")
s2 = StepItem("Molecules cross", "They travel the gap and bind the next cell.")
doors = Cards([d1, d2])
d1 = Card("Cells", "Neurons do the signalling, glia keep them going.")
d2 = Card("Circuits", "What neurons compute once they are wired together.")

root = Page([intro, compare, more])
intro = Text("A [base editor](concept:base-editor) changes one DNA letter without cutting both strands.")
compare = Table(["Approach", "Change"], [["Base editing", "One letter"], ["Prime editing", "Short rewrites"]])
more = Text("It relies on a [Cas9 nickase](concept:cas9-nickase) and a [deaminase](concept:deaminase).")

root = Page([stat, intro, flow])
stat = Text("**A [synapse](concept:synapse) is about 20 nanometres wide.**")
intro = Text("The gap is small enough for molecules to cross it by drifting.")
flow = Figure("A signal travels from one neuron to the next.", [a, arrow, b])
a = Chip("Presynaptic neuron", "violet", "brain")
arrow = Arrow("neurotransmitter")
b = Chip("Postsynaptic neuron", "cyan", "brain")"""

CATALOGUE_NOTE = """\
The catalogue reference below was written for Kolmi's page mode (turning class notes into a \
page). Use its component signatures, syntax rules, colour/icon vocabulary and examples for the \
catalogue's pieces, but ignore its instructions about notes, page sections, roles, "Where it \
comes from" and page content: in Explore the plan's brief and sources are the material, and the \
Explore guide above takes precedence."""

EXPLORE_VIEW_CLOSING = """\
Remember for this Explore view: follow the brief and the Explore guide above, not the page-notes \
rules from the catalogue reference. Let the subject decide the shape and open with something \
readable; one striking bold line at most; image \
URLs only from sources and only inside ImageParts, ImageCards or Cards([Card(..., image)]); \
concept links are `[word](concept:slug)` in Text/Markdown only, 3 to 6 per view. Answer with \
OpenUI Lang only: no prose, no code fence, starting with root = Page([...])."""

REPLACE_GUIDE = """\
You are replacing ONE statement of an existing Explore view, not writing or rewriting the whole \
view. The Explore guide and catalogue reference above are for component signatures, style and \
syntax only: ignore their whole-page, root, notes and hoisting instructions here.
Answer with exactly one line: `<statement name> = Component(args...)`, using the same statement \
name given as "Statement name to replace" (for example `s1 = Text("...")`). Keep the same \
component type and argument positions unless the request explicitly changes the form; reuse \
only component names in the catalogue and only names that already exist in the current view. \
Do not include root, other statements, prose or a code fence. Keep the Explore style: \
exploration not tutoring, concise, facts only from the brief and sources, cite sources already \
given, never invent facts or URLs. Only this statement changes; leave every other block of the \
view as it is."""

def _catalogue_prompt(llm: LLM) -> str:
    return openui.gateway_prompt() if getattr(llm, "gateway", False) else openui.full_prompt()


def view_system(llm: LLM) -> str:
    return (
        f"{EXPLORE_VIEW_GUIDE}\n\n{CATALOGUE_NOTE}\n\n{_catalogue_prompt(llm)}"
        f"\n\n{EXPLORE_VIEW_CLOSING}"
    )


def statement_system(llm: LLM) -> str:
    return (
        f"{EXPLORE_VIEW_GUIDE}\n\n{CATALOGUE_NOTE}\n\n{_catalogue_prompt(llm)}"
        f"\n\n{REPLACE_GUIDE}"
    )


def _icon_list() -> str:
    return ", ".join(sorted(ICONS))


def _orchestrator_user(run: "Run", *, tools_enabled: bool) -> str:
    session = run.session
    regions = session.get("regions") or []
    shown, answered = _ask_counts(session)
    ignored = max(0, shown - answered)
    signals = _session_signals(session, run.views)
    ask_line = f"Asks in this session: shown {shown}, answered {answered}, ignored {ignored}."
    if not ask_allowed(session):
        ask_line += " Two asks were already ignored: do not include an ask."
    parts: list[str] = [
        f"Class language: {language_name(run.language)}",
        f"Session topic: {session.get('topic') or run.topic}",
        f"Session regions: {json.dumps(regions, ensure_ascii=False)}",
        f"Person's preferences: {json.dumps(run.prefs or {}, ensure_ascii=False)}",
        "Behaviour in this session: " + json.dumps(signals, ensure_ascii=False),
        ask_line,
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
            "first view as a breadth overview of the whole territory, with the regions as doors "
            "whose scent gives their relation word."
        )
    elif run.gesture in ("what_if", "rewrite") and run.piece and run.piece.get("kind") in (
        "block",
        "span",
    ):
        parts.append(
            "This replaces one statement only: keep the current view's title, icon and region, "
            "leave related and ghosts empty, omit any ask, and write the brief for the new "
            "content of the statement named by the selected piece's ref."
        )
    elif run.gesture == "asked" and run.piece and run.piece.get("kind") in ("block", "span"):
        parts.append(
            "This replaces the selected statement only: keep the current view's title, icon and "
            "region, leave related and ghosts empty, and write the brief for the new content of "
            "the statement named by the selected piece's ref."
        )
    elif run.gesture == "asked":
        parts.append(
            "No piece is selected: set in_place true to add to or adjust the current view, or "
            "false to open a new view when the request is a different topic."
        )
    elif run.gesture == "deeper":
        parts.append("This view goes deeper into the selected piece or related topic.")
    elif run.gesture == "beside":
        parts.append("This view opens a related branch beside the current view.")
    elif run.gesture == "compare":
        parts.append("This view compares the current view with the view to compare with.")
    elif run.gesture == "ghost":
        parts.append("This view opens the ghost topic that was half-made on the map.")
    inherited = _inherited_text(run)
    if inherited:
        parts.append(inherited)
    if tools_enabled and run.monid is not None:
        visual_first = bool((run.prefs or {}).get("visual"))
        media_hint = (
            " The person prefers visual-first views, so always consider fetching one real image "
            "or one real number/dataset that makes the view better."
            if visual_first
            else " Consider fetching one real image or one real number/dataset when it makes "
            "the view better."
        )
        parts.append(
            "Monid tools are available: "
            + ("find_tools, browse_category, tool_input and run_tool" if catalog_on() else "find_tools, tool_input and run_tool")
            + ". Each run is capped "
            f"at ${run.monid.max_cost:.2f}. This pass exists to bring real external material, so "
            "run at least one endpoint for this view's subject (a search, a picture or a dataset) "
            "unless there is truly nothing to look up; then include its real sources with "
            "provider, image and snippet when present."
            + media_hint
        )
    else:
        parts.append(
            "Monid tools are not available for this step. Work from what you know and return an "
            "empty sources list rather than inventing URLs; the view still needs to be strong."
        )
    parts.append(
        "Icon names available: " + _icon_list() + "\n"
        "Source kinds: paper, web, news, image, data, video.\n"
        "Relations: part_of, leads_to, causes, example_of, contrasts, precedes, used_in, related.\n"
        "Return at most 4 ghosts."
    )
    return "\n\n".join(parts)


def _sources_text(sources: list[dict[str, Any]]) -> str:
    if not sources:
        return "Sources: none found. Do not invent URLs or facts outside the brief."
    lines = ["Sources (real; cite a source by name or URL where its facts appear):"]
    for source in sources:
        via = f" (via {source['via']})" if source.get("via") else ""
        snippet = f" — {source['snippet']}" if source.get("snippet") else ""
        credit = f" — {source['credit']}" if source.get("credit") else ""
        lines.append(f"- [{source.get('kind', 'web')}] {source.get('title')} — {source.get('url')}{via}{credit}{snippet}")
        if source.get("image"):
            lines.append(f"  image: {source['image']}")
    return "\n".join(lines)


INHERITED_LIMIT = 6


def inherited_sources(run: "Run") -> list[dict[str, Any]]:
    """The real sources the view in focus (and the ghost's parent) already carry.

    A new view is written from what Monid brought for the one before it, without waiting for new
    searches. Nothing here is fetched: these are the rows already saved on those views. A
    statement rewrite keeps the view it edits, so it has nothing to inherit.
    """
    if run.gesture == "start":
        return []
    if run.piece and run.piece.get("kind") in ("block", "span") and run.gesture in (
        "what_if",
        "rewrite",
        "asked",
    ):
        return []
    views: list[dict[str, Any]] = []
    if run.current_view:
        views.append(run.current_view)
    ghost_from = str((run.ghost or {}).get("from") or "")
    if ghost_from:
        views.extend(view for view in run.views if view.get("id") == ghost_from)
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for view in views:
        for source in view.get("sources") or []:
            if not isinstance(source, dict) or not source.get("url"):
                continue
            key = source_key(source)
            if key in seen:
                continue
            seen.add(key)
            out.append(source)
            if len(out) >= INHERITED_LIMIT:
                return out
    return out


def _inherited_text(run: "Run") -> str:
    sources = inherited_sources(run)
    if not sources:
        return ""
    lines = [
        "Material already gathered for the view in focus (real, found with Monid tools; use "
        "what helps this view and cite it by name, without fetching it again):"
    ]
    for source in sources:
        snippet = f" — {source['snippet']}" if source.get("snippet") else ""
        credit = f" — {source['credit']}" if source.get("credit") else ""
        lines.append(
            f"- [{source.get('kind', 'web')}] {source.get('title')} — {source.get('url')}{credit}{snippet}"
        )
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
    inherited = _inherited_text(run)
    if inherited:
        parts.extend(["", inherited])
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
        if not add_to_current and run.gesture != "compare":
            parts.append(
                "The current view is context, not a template: do not copy its charts, tables, "
                "images or blocks into this new view; what is new here has to be its own."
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
            "\nInstruction: Write the first view for this session. Give breadth: a short "
            "overview and the session's regions as doors (Cards or a Figure "
            "grid). Open with something readable at once and pick the shape that fits the "
            "subject."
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
    if any(source.get("image") for source in plan.sources):
        parts.append(
            "\nImage placement: real images are listed above with their URLs and credits. Use "
            "the main source image in `ImageParts(image, alt, parts, caption?, credit?)` with "
            "2 to 4 `ImagePart(title, text)` parts listed as buttons under the image (never "
            "place markers or numbers on the picture); use other source images in "
            "`ImageCards([card, ...])` with `ImageCard(image, title, text?, credit?)`, or a "
            "single `Cards([card])` with `card = Card(title, text?, href?, image?)`. Use only "
            "image URLs and credits listed in sources; never add any other image URL or invent "
            "a credit."
        )
    else:
        parts.append(
            "\nImage placement: no image is listed in sources. Write no ImageParts, ImageCards "
            "or Card with an image; never add an image URL."
        )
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
        grain = str(run.piece.get("grain") or "").strip()
        locator = str(run.piece.get("locator") or "").strip()
        if grain and grain not in ("block", "text"):
            where = f" at {locator}" if locator else ""
            piece_note += (
                f"\nThe person selected the {grain}{where} inside `{ref}`. Keep the statement's "
                "component and change only that selected part, leaving the rest of the statement as it is."
            )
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
            (
                f"Return exactly one statement line for `{ref}` only, with the same statement "
                f"name and component signature: `{ref} = Text(\"...\")` (or the component the "
                "statement uses). No root, no other statements, no code fence, no prose. The "
                f"statement-only rule: only `{ref}` changes; every other block stays as it is."
            ),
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
    ask: dict[str, Any] | None = None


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
        title = strip_html(str(item.get("title") or "").strip())
        url = str(item.get("url") or "").strip()
        if not is_http_url(url):
            continue
        kind = str(item.get("kind") or "web").strip().lower()
        if kind not in SOURCE_KINDS:
            kind = "web"
        via = str(item.get("via") or "").strip()
        image = _https_url(item.get("image"))
        if not image and kind == "image" and url.startswith("https://"):
            image = url
        snippet = ""
        if isinstance(item.get("snippet"), str):
            snippet = " ".join(strip_html(item["snippet"]).split())[:_SNIPPET_LIMIT]
        credit = ""
        for key in ("credit", "attribution"):
            if isinstance(item.get(key), str) and item[key].strip():
                credit = " ".join(strip_html(item[key]).split())[:_CREDIT_LIMIT]
                break
        out.append(
            _source_dict(
                title=title or url,
                url=url,
                kind=kind,
                via=via,
                provider=_provider_from(item),
                image=image,
                snippet=snippet,
                credit=credit,
            )
        )
    return out


def _normalize_blurb(raw: Any) -> str:
    """One plain line, trimmed and capped at 90 characters."""
    text = " ".join(strip_html(str(raw or "")).split())
    return text[:BLURB_LIMIT].rstrip()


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
                "blurb": _normalize_blurb(item.get("blurb")),
            }
        )
        if len(out) >= RELATED_LIMIT:
            break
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
                "title": strip_html(title),
                "icon": str(item.get("icon") or "lightbulb").strip() or "lightbulb",
                "region": str(item.get("region") or default_region).strip() or default_region,
                "relation": relation,
                "from": from_view,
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
        ask=normalize_ask(raw.get("ask"), session=session, gesture=gesture),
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
    events: queue.Queue | None = None
    cancel: threading.Event = field(default_factory=threading.Event)
    view_id: str = field(default_factory=lambda: str(uuid4()))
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
    ask: dict[str, Any] | None = None

    def plan_view(self, *, provisional: bool = False) -> dict[str, Any]:
        return {
            "id": self.view_id,
            "title": self.title,
            "icon": self.icon,
            "region": self.region,
            "parent_id": self.parent_id,
            "edge": self.edge,
            "provisional": bool(provisional),
        }

    def meta(self) -> dict[str, Any]:
        return {
            "related": self.related,
            "ghosts": self.ghosts,
            "summary": self.summary,
            "ask": self.ask,
        }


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
    out = {
        "kind": str(piece.get("kind") or "block"),
        "ref": str(piece.get("ref") or ""),
        "text": str(piece.get("text") or ""),
    }
    for key in ("grain", "locator", "label"):
        value = str(piece.get(key) or "").strip()
        if value:
            out[key] = value[:240]
    return out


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
    events: queue.Queue = queue.Queue()
    cancel = threading.Event()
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
        monid=make_monid_tools(store, session, statuses, events=events, cancel=cancel),
        statuses=statuses,
        events=events,
        cancel=cancel,
    )


def _record_step_signals(
    store: ExploreStore, session: dict[str, Any], params: Any
) -> dict[str, Any]:
    """Accumulate implicit behaviour sent with a step (dwell of the view left, back skips)."""
    stored = session.get("signals") or {}
    signals = dict(stored) if isinstance(stored, dict) else {}
    original = dict(signals)
    dwell = getattr(params, "dwell_ms", None)
    if dwell is not None:
        try:
            dwell_ms = max(0, int(dwell))
        except (TypeError, ValueError):
            dwell_ms = 0
        if dwell_ms:
            signals["dwell_ms"] = int(signals.get("dwell_ms") or 0) + dwell_ms
            signals["dwell_count"] = int(signals.get("dwell_count") or 0) + 1
    skipped = getattr(params, "skipped_by_back", None)
    if skipped is not None:
        try:
            skipped_count = max(0, int(skipped))
        except (TypeError, ValueError):
            skipped_count = 0
        if skipped_count:
            signals["skipped_by_back"] = max(int(signals.get("skipped_by_back") or 0), skipped_count)
    if signals == original:
        return session
    updated = store.update_session(session["id"], {"signals": signals})
    return updated or {**session, "signals": signals}


def _apply_answer(
    store: ExploreStore,
    session: dict[str, Any],
    current: dict[str, Any] | None,
    answer: Any,
) -> tuple[dict[str, Any], dict[str, Any], str, dict[str, Any], str]:
    """Apply an answer to a view's ask: prefs, session counters and the view's ask flag.

    Returns `(session, current_view, gesture, piece, text)` to continue as a rewrite of that piece.
    """
    raw_value = answer.get("value") if isinstance(answer, dict) else getattr(answer, "value", None)
    if current is None:
        raise HTTPException(422, "There is no open question on this view")
    raw_ask = current.get("ask")
    if not isinstance(raw_ask, dict) or raw_ask.get("answered"):
        raise HTTPException(422, "There is no open question on this view")
    options = [item for item in (raw_ask.get("options") or []) if isinstance(item, dict)]
    chosen = next(
        (item for item in options if _same_ask_value(item.get("value"), raw_value)),
        None,
    )
    if chosen is None:
        raise HTTPException(422, "That is not one of the options for this question")
    axis = str(raw_ask.get("axis") or "")
    if axis not in ASK_AXES:
        raise HTTPException(422, "The question cannot be answered")
    value = _ask_value(axis, chosen.get("value"))
    if value is None:
        raise HTTPException(422, "The question cannot be answered")
    patch = {axis: value}
    store.save_prefs(merge_prefs(store.get_prefs(), patch))
    session_prefs = merge_prefs(session.get("prefs"), patch)
    asks = dict(session.get("asks") or {}) if isinstance(session.get("asks"), dict) else {}
    asks["asks_shown"] = int(asks.get("asks_shown") or 0)
    asks["asks_answered"] = int(asks.get("asks_answered") or 0) + 1
    updated_session = store.update_session(
        session["id"], {"prefs": session_prefs, "asks": asks}
    )
    session = updated_session or {**session, "prefs": session_prefs, "asks": asks}
    answered_ask = {**raw_ask, "answered": True}
    updated_view = store.update_view(str(current["id"]), {"ask": answered_ask})
    current = updated_view or {**current, "ask": answered_ask}
    gesture = "rewrite"
    piece = {
        "kind": "block",
        "ref": str(raw_ask.get("piece") or ""),
        "text": str(raw_ask.get("prompt") or ""),
    }
    label = str(chosen.get("label") or chosen.get("value"))
    text = f"New preference from the ask: {axis} = {label} ({value}). Rewrite this piece to match it."
    return session, current, gesture, piece, text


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
    session = _record_step_signals(store, session, params)
    compare_view = None
    compare_with = getattr(params, "compare_with", None)
    if compare_with:
        compare_view = store.get_view(str(compare_with))
        if compare_view is None:
            raise HTTPException(404, "There is no such view to compare with")
        if compare_view.get("session_id") != session["id"]:
            raise HTTPException(404, "There is no such view to compare with")
    piece = _piece_dict(getattr(params, "piece", None))
    ghost = _ghost_dict(getattr(params, "ghost", None))
    if ghost is not None and ghost.get("from"):
        source_view = store.get_view(str(ghost["from"]))
        if source_view is None or source_view.get("session_id") != session["id"]:
            ghost["from"] = ""
        else:
            ghost["from"] = str(source_view["id"])
    text = str(getattr(params, "text", None) or "")
    answer = getattr(params, "answer", None)
    if answer is not None:
        session, current, gesture, piece, text = _apply_answer(store, session, current, answer)
        views = [
            current if view.get("id") == current.get("id") else view
            for view in views
        ]
    if gesture in ("what_if", "rewrite") and piece and piece.get("kind") == "block":
        ref = piece.get("ref") or ""
        if not current or not ref or not has_statement(current.get("source") or "", ref):
            raise HTTPException(422, "The selected piece is not in the current view")
    if gesture == "asked" and piece and piece.get("kind") == "block":
        ref = piece.get("ref") or ""
        if ref and (not current or not has_statement(current.get("source") or "", ref)):
            raise HTTPException(422, "The selected piece is not in the current view")
    statuses: list[str] = []
    events: queue.Queue = queue.Queue()
    cancel = threading.Event()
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
        monid=make_monid_tools(store, session, statuses, events=events, cancel=cancel),
        statuses=statuses,
        events=events,
        cancel=cancel,
    )


def _no_tools(name: str, args: dict[str, Any]) -> str:
    return "There is no tool available in this session. Answer with the JSON plan."


def _record_regions(run: Run, plan: Plan) -> None:
    if run.gesture != "start" or not plan.regions:
        return
    updated = run.store.update_session(run.session["id"], {"regions": plan.regions})
    run.session = updated or {**run.session, "regions": plan.regions}


def run_quick_plan(run: Run) -> Plan:
    """The fast, tool-free first plan: enough to start drawing the view right away.

    The tool-backed research pass runs at the same time and adds real sources, related topics and
    ghosts when it answers. Sources are left empty here: a tool-free answer must never invent
    URLs, and real sources arrive as live `source` events.
    """
    # When no faster model is configured, use the same planner the tests and callers swap in;
    # the client's own fallback would bypass a patched get_explore_llm.
    llm = get_explore_fast_llm() if get_settings().explore_fast_model else get_explore_llm()
    user = _orchestrator_user(run, tools_enabled=False)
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
    plan.sources = []
    _record_regions(run, plan)
    return plan


def run_plan(run: Run, *, update_regions: bool = True) -> Plan:
    llm = get_explore_llm()
    tools = run.monid.schemas() if run.monid is not None else []
    user = _orchestrator_user(run, tools_enabled=bool(tools))
    if tools and run.monid is not None:
        try:
            raw = llm.complete_with_tools(research_system(), user, tools, run.monid)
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
    plan = ml.rank_plan(run, plan)
    if update_regions:
        _record_regions(run, plan)
    run.plan = plan
    return plan


def merge_plan(base: Plan, extra: Plan) -> Plan:
    """The fast plan's shape, with whatever real material the research pass added."""
    sources: list[dict[str, Any]] = []
    seen: set[str] = set()
    for source in [*(base.sources or []), *(extra.sources or [])]:
        key = source_key(source)
        if key in seen:
            continue
        seen.add(key)
        sources.append(source)
    return Plan(
        title=base.title,
        icon=base.icon,
        region=base.region,
        summary=extra.summary or base.summary,
        brief=extra.brief or base.brief,
        sources=sources,
        related=list(extra.related or base.related or []),
        ghosts=list(extra.ghosts or base.ghosts or []),
        regions=list(base.regions or extra.regions or []),
        in_place=base.in_place,
        ask=base.ask if base.ask is not None else extra.ask,
    )


def _union_sources(*groups: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Sources from several lists, the first occurrence of each kept."""
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for group in groups:
        for source in group or []:
            key = source_key(source)
            if key in seen:
                continue
            seen.add(key)
            out.append(source)
    return out


def _anchor_ghosts(ghosts: list[dict[str, Any]], view_id: str) -> list[dict[str, Any]]:
    """Store every ghost under the view that carries it; never trust a supplied `from`."""
    return [{**ghost, "from": view_id} for ghost in ghosts]


def _provisional_title(
    run: Run, *, piece: dict[str, Any], ghost: dict[str, Any], current: dict[str, Any] | None
) -> str:
    gesture = run.gesture
    current_title = str((current or {}).get("title") or "").strip()
    if gesture == "start":
        return run.topic
    if gesture == "ghost":
        return str(ghost.get("title") or "").strip() or current_title or run.topic
    if gesture in ("deeper", "beside"):
        kind = piece.get("kind")
        if kind == "related":
            related = str(piece.get("ref") or piece.get("text") or "").strip()
            if related:
                return related
        if gesture == "deeper" and kind == "span":
            if piece.get("grain") == "text":
                selected = str(piece.get("label") or piece.get("text") or "").strip()
                if selected:
                    return selected[:80]
            concept = str(piece.get("ref") or piece.get("text") or "").strip()
            if concept:
                return concept
        # A card opened as its own view is named after the card, not the view it sits in.
        if gesture == "deeper" and piece.get("grain") == "card":
            card = str(piece.get("label") or "").strip()
            if card:
                return card[:80]
        return current_title or run.topic
    if gesture == "compare":
        left = current_title
        right = str((run.compare_view or {}).get("title") or "").strip()
        if left or right:
            return f"{left} · {right}"
        return run.topic
    if gesture == "asked":
        return run.text.strip() or current_title or run.topic
    if gesture in ("what_if", "rewrite"):
        return current_title or run.topic
    return current_title or run.topic


def provisional_target(run: Run) -> Target:
    """The view header known before any model call: id and title up front, icon/region maybe empty."""
    current = run.current_view
    piece = run.piece or {}
    ghost = run.ghost or {}
    gesture = run.gesture
    ref = str(piece.get("ref") or "").strip()
    if (
        current
        and ref
        and piece.get("kind") in ("block", "span")
        and gesture in ("what_if", "rewrite", "asked")
        and has_statement(current.get("source") or "", ref)
    ):
        return Target(
            view_id=current["id"],
            parent_id=current.get("parent_id"),
            edge=current.get("edge") or gesture,
            title=str(current.get("title") or ""),
            icon=str(current.get("icon") or ""),
            region=str(current.get("region") or ""),
            summary="",
            sources=[],
            related=[],
            ghosts=[],
            replaced=True,
            in_place=True,
            one_statement=ref,
            existing_view=current,
        )
    regions = run.session.get("regions") or []
    first_region = str(regions[0].get("id") or "") if regions and isinstance(regions[0], dict) else ""
    title = _provisional_title(run, piece=piece, ghost=ghost, current=current)
    if gesture == "start":
        icon, region = "", ""
        parent: str | None = None
    elif gesture == "ghost":
        icon = str(ghost.get("icon") or (current or {}).get("icon") or "")
        region = str(ghost.get("region") or (current or {}).get("region") or "") or first_region
        parent = str(ghost.get("from") or "").strip() or ((current or {}).get("id"))
    else:
        icon = str((current or {}).get("icon") or ghost.get("icon") or "")
        region = str((current or {}).get("region") or ghost.get("region") or "") or first_region
        parent = (current or {}).get("id")
    return Target(
        view_id=run.view_id,
        parent_id=parent,
        edge=gesture,
        title=title,
        icon=icon,
        region=region,
        summary="",
        sources=[],
        related=[],
        ghosts=[],
    )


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
            ask=current.get("ask") if isinstance(current.get("ask"), dict) else None,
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
            sources=_union_sources(current.get("sources") or [], plan.sources),
            related=plan.related,
            ghosts=_anchor_ghosts(plan.ghosts, current["id"]),
            replaced=True,
            in_place=True,
            one_statement=None,
            existing_view=current,
            ask=plan.ask,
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
            title = f"{current.get('title') or ''} · {run.compare_view.get('title') or ''}".strip()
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
    new_id = run.view_id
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
        ask=plan.ask,
    )
    run.target = target
    return target


def save_full_view(run: Run, target: Target, source: str) -> tuple[dict[str, Any], bool]:
    ask = target.ask
    if ask is not None:
        if not ask_allowed(run.session):
            ask = None
        elif str(ask.get("piece") or "") not in _top_level_pieces(source):
            log.warning(
                "dropping the Explore ask: piece %r is not a top-level block of the view",
                ask.get("piece"),
            )
            ask = None
        else:
            ask = {**ask, "answered": False}
    target.ask = ask
    fields = {
        "title": target.title,
        "icon": target.icon,
        "region": target.region,
        "summary": target.summary,
        "source": source,
        "sources": target.sources,
        "related": target.related,
        "ghosts": target.ghosts,
        "ask": ask,
    }
    if target.in_place and target.existing_view is not None:
        row = run.store.update_view(target.view_id, fields)
        if row is None:
            raise ValueError("the view to replace disappeared")
    else:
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
            ask=ask,
        )
        updated = run.store.append_trail(run.session["id"], row["id"])
        if updated:
            run.session = updated
    if ask is not None:
        _record_ask_shown(run)
    return ml.enrich_view(run.store, row), target.in_place and target.existing_view is not None


def save_statement_view(run: Run, target: Target, source: str) -> dict[str, Any]:
    row = run.store.update_view(target.view_id, {"source": source})
    if row is None:
        raise ValueError("the view to replace disappeared")
    if isinstance(row.get("ask"), dict):
        target.ask = row.get("ask")
    return row


def _data_user(run: Run, view: dict[str, Any], datasets: list[dict[str, Any]]) -> str:
    lines = [
        f"Add real data to this Explore view, in {language_name(run.language)}.",
        f"Topic: {run.session.get('topic') or run.topic}",
        f"View title: {view.get('title')}",
        f"View summary: {view.get('summary')}",
        "The view as it is now (OpenUI Lang):",
        f"<current>\n{(view.get('source') or '')[:SOURCE_CONTEXT]}\n</current>",
        "",
        "Real data Monid returned after the view was written (use only numbers found here):",
    ]
    for item in datasets:
        lines.append(f"- {item['provider']}{item['endpoint']}: {item['data']}")
    lines.append(
        "\nInstruction: if a Chart (or KeyFigures or Table) drawn from these real numbers would "
        "make the view better, return the complete view with exactly one new block added where "
        "it fits best, every statement already there kept exactly as it is, and a new "
        "statement name that does not clash. Give the axes, units, the period and where the "
        "numbers come from. If the data does not help this view, answer exactly NO_CHANGE. "
        "Answer with OpenUI Lang only (starting with root = Page([...])), or NO_CHANGE."
    )
    return "\n".join(lines)


def write_with_data(run: Run, view: dict[str, Any], datasets: list[dict[str, Any]]) -> str | None:
    """The saved view's source with one block drawn from real fetched data, or None.

    None when the model finds nothing worth adding, or when what it returns would change or lose
    a statement the view already had: the view stays exactly as the person is reading it.
    """
    old_source = str(view.get("source") or "")
    llm = get_explore_web_llm()
    raw = llm.complete_text(view_system(llm), _data_user(run, view, datasets))
    text = openui.strip_fence(raw or "").strip()
    if not text or text.upper().startswith("NO_CHANGE"):
        return None
    try:
        new_source = finalize_source(text, view.get("sources"))
        new_source, problems = _strict_repair(new_source)
    except RootBrokenError as exc:
        log.info("explore data pass wrote an unusable view: %s", exc)
        return None
    if problems:
        log.info("explore data pass broke the catalogue: %s", problems)
        return None
    before = dict(openui.statements(old_source))
    after = dict(openui.statements(new_source))
    kept = all(name in after and openui.dump([(name, expr)]) == openui.dump([(name, after[name])])
               for name, expr in before.items() if name != "root")
    if not kept or new_source.strip() == old_source.strip():
        log.info("explore data pass changed what the view already had; dropped")
        return None
    return new_source


def piece_notes(run: Run) -> str:
    """What a drawing may use as data: the plan's summary, brief and sources."""
    plan = run.plan
    parts: list[str] = []
    if plan is not None:
        if plan.summary:
            parts.append(plan.summary)
        if plan.brief:
            parts.append(plan.brief)
        if plan.sources:
            parts.append(_sources_text(plan.sources))
    inherited = _inherited_text(run)
    if inherited:
        parts.append(inherited)
    if run.monid is not None and run.monid.fetched:
        lines = ["Data fetched with Monid for this view (real; draw numbers only from it):"]
        for item in list(run.monid.fetched):
            lines.append(f"- {item['provider']}{item['endpoint']}: {item['data']}")
        parts.append("\n".join(lines))
    return "\n\n".join(parts)


def draw_view_visuals(run: Run, view: dict[str, Any]) -> dict[str, Any] | None:
    """Draw the saved view's Diagram/Artifact briefs, reusing the page visual pass.

    Returns the updated view when something was drawn and saved; None when there was nothing to
    draw or drawing failed (the saved view then stays exactly as it was).
    """
    source = str(view.get("source") or "")
    if not source.strip():
        return None
    from ..agents.web import draw_visuals

    notes = piece_notes(run)

    tried: list[Any] = []
    for get_llm in (get_explore_web_llm, get_explore_llm):
        try:
            llm = get_llm()
        except Exception as exc:
            log.warning("couldn't get a model to draw Explore visuals: %s", exc)
            continue
        if llm is None or any(llm is other for other in tried):
            continue
        tried.append(llm)
        try:
            updated_source, report = draw_visuals(
                llm, source, language=run.language, notes=notes
            )
        except Exception as exc:
            log.warning("could not draw Explore view visuals: %s", exc)
            continue
        if not report:
            return None
        failed = [entry for entry in report if not entry.get("drawn")]
        if failed:
            for entry in failed:
                log.warning(
                    "Explore %s %r was not drawn: %s",
                    entry.get("kind"),
                    entry.get("label"),
                    entry.get("reason"),
                )
            continue
        if updated_source == source:
            return None
        try:
            row = run.store.update_view(str(view["id"]), {"source": updated_source})
        except Exception as exc:
            log.warning("couldn't save the drawn Explore visuals: %s", exc)
            return None
        if row is None:
            log.warning("Explore view %s disappeared before its drawings could be saved", view.get("id"))
            return None
        return row
    return None


class RootBrokenError(ValueError):
    """The generated view's root itself is missing, unparseable or not Page([...])."""


def _expr_components_ok(value: Any, known: frozenset[str]) -> bool:
    if isinstance(value, openui.Node):
        if value.name not in known:
            return False
        return all(_expr_components_ok(arg, known) for arg in value.args)
    if isinstance(value, list):
        return all(_expr_components_ok(item, known) for item in value)
    if isinstance(value, dict):
        return all(_expr_components_ok(item, known) for item in value.values())
    return True


def _collect_refs(value: Any, out: set[str]) -> None:
    if isinstance(value, openui.Ref):
        out.add(value.name)
    elif isinstance(value, openui.Node):
        for arg in value.args:
            _collect_refs(arg, out)
    elif isinstance(value, list):
        for item in value:
            _collect_refs(item, out)
    elif isinstance(value, dict):
        for item in value.values():
            _collect_refs(item, out)


def _image_props(name: str) -> list[int]:
    spec = openui._spec()
    schema = spec.get("schema", {}).get("$defs", {}).get(name, {})
    props = list(schema.get("properties", {}).keys())
    hints = ("image", "img", "photo", "thumbnail", "cover", "poster", "src")
    return [index for index, prop in enumerate(props) if any(hint in prop.lower() for hint in hints)]


_MD_IMAGE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
# Props whose strings are identifiers, code or URLs rather than rendered Markdown.
_NON_MARKDOWN_PROPS = {
    "image",
    "href",
    "code",
    "before",
    "after",
    "svg",
    "piece",
    "file",
    "language",
    "highlight",
}


def _sanitize_markdown_images(text: str, allowed: set[str], state: dict[str, bool]) -> str:
    cleaned = sanitize_markdown(text, allowed_images=allowed)
    if cleaned != text:
        state["changed"] = True
    return cleaned


def _prop_names(component: str) -> list[str]:
    schema = openui._spec().get("schema", {}).get("$defs", {}).get(component, {})
    return list(schema.get("properties", {}).keys())


def _filter_image_arg(value: Any, allowed: set[str], table: dict[str, Any], state: dict[str, bool]) -> Any:
    if isinstance(value, openui.Ref):
        target = table.get(value.name)
        if isinstance(target, str):
            if target.strip() in allowed:
                return value
            state["changed"] = True
            return None
        return value
    if isinstance(value, str):
        if value.strip() in allowed:
            return value
        state["changed"] = True
        return None
    if isinstance(value, list):
        kept = [
            item
            for item in value
            if isinstance(item, str) and item.strip() in allowed
        ]
        if len(kept) != len(value):
            state["changed"] = True
        return kept or None
    return value


def _filter_href_arg(value: Any, table: dict[str, Any], state: dict[str, bool]) -> Any:
    if isinstance(value, openui.Ref):
        target = table.get(value.name)
        if isinstance(target, str):
            if is_http_url(target):
                return value
            state["changed"] = True
            return None
        return value
    if value is None:
        return None
    if isinstance(value, str) and is_http_url(value):
        return value
    state["changed"] = True
    return None


def _sanitize_value(
    value: Any,
    allowed: set[str],
    table: dict[str, Any],
    state: dict[str, bool],
    *,
    markdown: bool = True,
) -> None:
    if isinstance(value, openui.Node):
        image_indexes = set(_image_props(value.name))
        props = _prop_names(value.name)
        for index, arg in enumerate(value.args):
            prop = props[index] if index < len(props) else ""
            if index in image_indexes:
                value.args[index] = _filter_image_arg(arg, allowed, table, state)
            elif value.name == "Card" and prop == "href":
                value.args[index] = _filter_href_arg(arg, table, state)
            elif isinstance(arg, str):
                if markdown and prop not in _NON_MARKDOWN_PROPS:
                    value.args[index] = _sanitize_markdown_images(arg, allowed, state)
            else:
                _sanitize_value(
                    arg,
                    allowed,
                    table,
                    state,
                    markdown=markdown and prop not in _NON_MARKDOWN_PROPS,
                )
    elif isinstance(value, list):
        for index, item in enumerate(value):
            if isinstance(item, str):
                if markdown:
                    value[index] = _sanitize_markdown_images(item, allowed, state)
            else:
                _sanitize_value(item, allowed, table, state, markdown=markdown)
    elif isinstance(value, dict):
        for key, item in value.items():
            if isinstance(item, str):
                if markdown:
                    value[key] = _sanitize_markdown_images(item, allowed, state)
            else:
                _sanitize_value(item, allowed, table, state, markdown=markdown)


def _sanitize_statement_images(
    expr: Any,
    allowed: set[str],
    table: dict[str, Any],
    state: dict[str, bool],
    *,
    markdown: bool = True,
) -> Any:
    if isinstance(expr, openui.Node):
        _sanitize_value(expr, allowed, table, state, markdown=markdown)
        return expr
    if isinstance(expr, str):
        return _sanitize_markdown_images(expr, allowed, state) if markdown else expr
    if isinstance(expr, list):
        _sanitize_value(expr, allowed, table, state, markdown=markdown)
        return expr
    if isinstance(expr, dict):
        _sanitize_value(expr, allowed, table, state, markdown=markdown)
        return expr
    return expr


def _clean_source(source: str, sources: list[dict[str, Any]] | None) -> str:
    statements, parse_failed = openui.recover_statements(source)
    if not statements:
        raise RootBrokenError("the model wrote an empty view")
    modified = parse_failed
    root_index = next((i for i, item in enumerate(statements) if item[0] == "root"), 0)
    root_name, root_expr, _, _ = statements[root_index]
    if not isinstance(root_expr, openui.Node) or root_expr.name != openui.ROOT:
        raise RootBrokenError("the root is not a Page")
    blocks = root_expr.args[0] if root_expr.args else None
    if not isinstance(blocks, list):
        raise RootBrokenError("the root Page has no blocks list")

    known = openui.component_names()
    kept: dict[str, Any] = {}
    order: list[str] = []
    for index, (name, expr, _, _) in enumerate(statements):
        if index == root_index:
            continue
        if not _expr_components_ok(expr, known):
            modified = True
            log.warning("dropping Explore statement %r: component outside the catalogue", name)
            if name in kept:
                kept.pop(name, None)
                order = [item for item in order if item != name]
            continue
        if name not in kept:
            order.append(name)
        kept[name] = expr

    changed = True
    while changed:
        changed = False
        for name in list(order):
            if name not in kept:
                continue
            refs: set[str] = set()
            _collect_refs(kept[name], refs)
            missing = [ref for ref in refs if ref not in kept and ref != "root"]
            if missing:
                modified = True
                changed = True
                kept.pop(name, None)
                order = [item for item in order if item != name]
                log.warning("dropping Explore statement %r: unknown reference %s", name, sorted(missing))

    new_blocks: list[Any] = []
    for block in blocks:
        valid = False
        if isinstance(block, openui.Ref):
            valid = block.name in kept
        elif isinstance(block, openui.Node):
            refs: set[str] = set()
            _collect_refs(block, refs)
            valid = block.name in known and _expr_components_ok(block, known) and all(
                ref in kept or ref == "root" for ref in refs
            )
        if valid:
            new_blocks.append(block)
        else:
            modified = True
            log.warning("dropping an invalid block from the Explore view root")
    root_expr.args[0] = new_blocks
    if not new_blocks:
        raise RootBrokenError("the view has no valid blocks")

    allowed = {
        str(source_item.get("image") or "").strip()
        for source_item in (sources or [])
        if isinstance(source_item, dict)
        and str(source_item.get("image") or "").strip().startswith("https://")
    }
    table: dict[str, Any] = {root_name: root_expr, **kept}
    sanitize_state = {"changed": False}
    root_expr = _sanitize_statement_images(root_expr, allowed, table, sanitize_state)
    for name in order:
        kept[name] = _sanitize_statement_images(kept[name], allowed, table, sanitize_state)
    if sanitize_state["changed"]:
        modified = True
        log.warning("sanitized HTML, links or images in the Explore view")

    if not modified:
        return source
    rebuilt = [(root_name, root_expr)] + [(name, kept[name]) for name in order]
    return openui.dump(rebuilt)


def finalize_source(raw: str, sources: list[dict[str, Any]] | None = None) -> str:
    source = openui.strip_fence(raw or "").strip()
    if not source:
        raise RootBrokenError("the model wrote an empty view")
    return _clean_source(source, sources)


_LINE_PROBLEM = re.compile(r"^Line (\d+):")
_ROOT_BLOCK_ITEM = re.compile(r"^Page's blocks, item (\d+) ")


def _prune_refs(value: Any, dropped: set[str]) -> Any:
    """A value without references to dropped statements: refs in lists go, other refs become None."""
    if isinstance(value, openui.Node):
        return openui.Node(value.name, [_prune_refs(arg, dropped) for arg in value.args])
    if isinstance(value, openui.Ref):
        return None if value.name in dropped else value
    if isinstance(value, list):
        return [
            _prune_refs(item, dropped)
            for item in value
            if not (isinstance(item, openui.Ref) and item.name in dropped)
        ]
    if isinstance(value, dict):
        return {key: _prune_refs(item, dropped) for key, item in value.items()}
    return value


def _statement_lines(source: str) -> tuple[dict[int, str], str | None, list[tuple[str, Any]]]:
    """Maps a source line to the statement beginning there, with the root's statement name."""
    text = openui.strip_fence(source or "")
    parsed, _ = openui.recover_statements(text)
    by_line: dict[int, str] = {}
    names: list[str] = []
    for name, _expr, start, _end in parsed:
        line = text.count("\n", 0, start) + 1
        by_line.setdefault(line, name)
        names.append(name)
    root_name = "root" if "root" in names else (names[0] if names else None)
    return by_line, root_name, [(name, expr) for name, expr, _, _ in parsed]


def _rebuild_without(
    source: str,
    drop: set[str],
    root_items: set[int] = frozenset(),
) -> str | None:
    """Source without the dropped statements, dropped root block items and refs to them."""
    text = openui.strip_fence(source or "")
    parsed, _ = openui.recover_statements(text)
    if not parsed:
        return None
    names = [name for name, *_ in parsed]
    root_name = "root" if "root" in names else names[0]
    kept: list[tuple[str, Any]] = []
    for name, expr, _, _ in parsed:
        if name in drop:
            continue
        if name == root_name and root_items and isinstance(expr, openui.Node):
            blocks = expr.args[0] if expr.args else None
            if isinstance(blocks, list):
                kept_blocks = [block for index, block in enumerate(blocks) if index not in root_items]
                args = list(expr.args)
                args[0] = kept_blocks
                expr = openui.Node(expr.name, args)
        kept.append((name, _prune_refs(expr, drop)))
    return openui.dump(kept)


def _strict_repair(source: str) -> tuple[str, list[str]]:
    """Run the strict catalogue check (`openui.problems`) and drop what it blames.

    A statement with schema problems is dropped along with references to it. A root block that
    the check rejects (for example a top-level `Card`) is dropped too, keeping the root valid.
    Returns the repaired source and any problems left at the root: empty when the view holds up.
    A non-empty list means the root itself needs the model's one retry.
    """
    text = source
    for _ in range(64):
        found = openui.problems(text)
        if not found:
            return text, []
        lines, root_name, _parsed = _statement_lines(text)
        parsed, _ = openui.recover_statements(openui.strip_fence(text))
        root_expr = next((expr for name, expr, _, _ in parsed if name == root_name), None)
        root_blocks = (
            root_expr.args[0]
            if isinstance(root_expr, openui.Node) and root_expr.args and isinstance(root_expr.args[0], list)
            else []
        )
        drop: set[str] = set()
        drop_root_items: set[int] = set()
        root_problems: list[str] = []
        for problem in found:
            match = _LINE_PROBLEM.match(problem)
            name = lines.get(int(match.group(1))) if match else None
            if not match or name is None:
                root_problems.append(problem)
                continue
            if name != root_name:
                drop.add(name)
                continue
            item = _ROOT_BLOCK_ITEM.match(problem[match.end() :].lstrip())
            if item:
                index = int(item.group(1)) - 1
                block = root_blocks[index] if 0 <= index < len(root_blocks) else None
                if isinstance(block, openui.Ref) and block.name != root_name:
                    drop.add(block.name)
                    continue
                if isinstance(block, openui.Node):
                    drop_root_items.add(index)
                    continue
            root_problems.append(problem)
        if drop or drop_root_items:
            rebuilt = _rebuild_without(text, drop, drop_root_items)
            if rebuilt is not None:
                if drop:
                    log.warning("dropping Explore statements blamed by the catalogue check: %s", sorted(drop))
                text = rebuilt
                continue
        return text, root_problems or found
    return text, openui.problems(text)


def _retry_user(user: str, answer: str, problems: list[str], *, whole_view: bool) -> str:
    """The brief again with the model's previous answer and the problems the check found."""
    listed = "\n".join(f"- {problem}" for problem in problems)
    ask = (
        "Answer again with the whole view, fixing only what the problems point at. "
        "Keep Diagram and Artifact briefs without a drawing."
        if whole_view
        else "Answer again with the corrected statement only."
    )
    return (
        f"{user}\n\nYour previous answer:\n{answer}\n\n"
        f"It cannot be used because the catalogue check found problems:\n{listed}\n{ask}"
    )


def _root_partial_ok(raw: str) -> bool:
    try:
        statements, _ = openui.recover_statements(raw)
    except Exception:
        return False
    for name, expr, _, _ in statements:
        if name == "root":
            if not isinstance(expr, openui.Node) or expr.name != openui.ROOT:
                return False
            blocks = expr.args[0] if expr.args else None
            return isinstance(blocks, list)
    return False


def write_full_source(llm: LLM, run: Run, plan: Plan, *, add_to_current: bool = False) -> str:
    base_user = _view_user(run, plan, add_to_current=add_to_current)
    user = base_user
    system = view_system(llm)
    for attempt in range(2):
        raw = llm.complete_text(system, user)
        problems: list[str]
        try:
            source = finalize_source(raw, plan.sources)
        except RootBrokenError as exc:
            source = None
            problems = [str(exc)]
        else:
            source, problems = _strict_repair(source)
            if not problems and source is not None:
                return source
        if attempt == 0:
            log.warning("explore view did not hold up the catalogue check; retrying once: %s", problems)
            user = _retry_user(base_user, raw, problems, whole_view=True)
            continue
        log.warning("explore view still breaks the catalogue after retry: %s", problems)
        raise ValueError("the model wrote a view that breaks the catalogue")


def _same_statements(streamed: str, source: str) -> bool:
    """Whether the screen already holds the saved view. The model's blank lines are only layout:
    resetting over them would blank the view and draw it again."""
    def lines(text: str) -> list[str]:
        return [line.rstrip() for line in text.splitlines() if line.strip()]

    return lines(streamed) == lines(source)


def _source_chunks(source: str) -> list[str]:
    lines = source.splitlines(keepends=True)
    return lines or [source]


# Yielded by the streaming agents to ask the SSE layer for a `{"type": "reset"}` event before a
# retry's statements arrive; never part of a model's source.
STREAM_RESET = "\x00explore-reset\x00"


def _allowed_images(sources: list[dict[str, Any]] | None) -> set[str]:
    return {
        str(source_item.get("image") or "").strip()
        for source_item in (sources or [])
        if isinstance(source_item, dict)
        and str(source_item.get("image") or "").strip().startswith("https://")
    }


def _parse_statement_span(span_text: str, expected: str) -> tuple[bool, Any]:
    try:
        parsed = openui.statements(span_text)
    except Exception:
        return False, None
    if len(parsed) != 1 or parsed[0][0] != expected:
        return False, None
    return True, parsed[0][1]


def _statement_passes(name: str, expr: Any) -> bool:
    """Whether one statement's component and arguments fit the catalogue on their own."""
    known = openui.component_names()
    if not _expr_components_ok(expr, known):
        return False
    if name == "root" and not (
        isinstance(expr, openui.Node) and expr.name == openui.ROOT
    ):
        return False
    if not isinstance(expr, openui.Node):
        return True
    refs: set[str] = set()
    _collect_refs(expr, refs)
    # References may be defined later (the root line can arrive first or last): check the
    # component and its arguments now, and let the final full check settle the references.
    table = {ref: openui.Ref(ref) for ref in refs}
    try:
        checker = openui._Checker(table, {})
        checker.node(expr, 1)
    except Exception:
        return False
    return not checker.found


def _stream_statement_line(
    name: str,
    expr: Any,
    table: dict[str, Any],
    allowed: set[str],
) -> tuple[str | None, Any]:
    """Sanitize and check one statement; returns its canonical line when it passes."""
    clean_table = dict(table)
    clean_table[name] = expr
    state = {"changed": False}
    try:
        sanitized = _sanitize_statement_images(expr, allowed, clean_table, state)
    except Exception:
        return None, expr
    table[name] = sanitized
    if not _statement_passes(name, sanitized):
        return None, sanitized
    return openui.dump([(name, sanitized)]), sanitized


def _statement_complete(
    text: str,
    spans: list[tuple[str, int, int]],
    index: int,
    *,
    final: bool,
) -> bool:
    if final:
        return True
    if index < len(spans) - 1:
        return True
    end = spans[index][2]
    after = text[end:]
    return "\n" in after or bool(after.strip())


def _streaming_source(raw: str) -> str:
    """`strip_fence` for an answer still arriving: a fence that hasn't closed yet would otherwise
    hide every statement until the end."""
    text = raw.lstrip()
    if text.startswith("```"):
        _, newline, body = text.partition("\n")
        if not newline:
            return ""
        if "```" not in body:
            return body.strip()
    return openui.strip_fence(raw)


def stream_full_source(
    llm: LLM, run: Run, plan: Plan, *, add_to_current: bool = False
) -> Iterator[str]:
    base_user = _view_user(run, plan, add_to_current=add_to_current)
    user = base_user
    system = view_system(llm)
    allowed = _allowed_images(plan.sources)
    for attempt in range(2):
        raw = ""
        processed = 0
        expr_table: dict[str, Any] = {}
        emitted: list[str] = []

        def emit_ready(*, final: bool) -> Iterator[str]:
            nonlocal processed
            text = _streaming_source(raw)
            spans = _statement_spans(text)
            while processed < len(spans):
                index = processed
                if not _statement_complete(text, spans, index, final=final):
                    break
                processed += 1
                name, start, end = spans[index]
                ok, expr = _parse_statement_span(text[start:end], name)
                if not ok:
                    continue
                line, _sanitized = _stream_statement_line(name, expr, expr_table, allowed)
                if line is None:
                    continue
                after = text[end:]
                suffix = "\n" if (index < len(spans) - 1 or "\n" in after) else ""
                chunk = line + suffix
                emitted.append(chunk)
                yield chunk

        for event in llm.stream_with_tools(system, user, [], _no_tools):
            if event.get("type") != "token":
                continue
            text = event.get("text") or ""
            if not text:
                continue
            raw += text
            yield from emit_ready(final=False)
        yield from emit_ready(final=True)
        if not _root_partial_ok(raw):
            problems = ["the view root is missing, unparseable or not Page([...])."]
            if attempt == 0:
                log.warning("explore view root was broken while streaming; retrying once")
                yield STREAM_RESET
                user = _retry_user(base_user, raw, problems, whole_view=True)
                continue
            raise ValueError("the model wrote a broken view root")
        try:
            source = finalize_source(raw, plan.sources)
        except RootBrokenError as exc:
            source = None
            problems = [str(exc)]
        else:
            source, problems = _strict_repair(source)
            if not problems and source is not None:
                if not _same_statements("".join(emitted), source):
                    yield STREAM_RESET
                    for chunk in _source_chunks(source):
                        if chunk:
                            yield chunk
                return source
        if attempt == 0:
            log.warning("explore view did not hold up the catalogue check; retrying once: %s", problems)
            yield STREAM_RESET
            user = _retry_user(base_user, raw, problems, whole_view=True)
            continue
        log.warning("explore view still breaks the catalogue after retry: %s", problems)
        raise ValueError("the model wrote a view that breaks the catalogue")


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


def _statement_update(
    source: str,
    name: str,
    new_statement: str,
    sources: list[dict[str, Any]] | None = None,
) -> tuple[str | None, list[str]]:
    """Try one replacement statement: returns `(updated_source, [])`, or `(None, problems)`."""
    text = openui.strip_fence(source or "")
    raw = openui.strip_fence(new_statement or "")
    if not raw.strip():
        return None, [f"There is no replacement statement for {name}."]
    try:
        parsed = openui.statements(raw)
    except openui.ParseError as exc:
        return None, [f"The replacement statement doesn't parse ({exc})."]
    if not parsed:
        return None, [f"There is no replacement statement for {name}."]
    matching = next((expr for found, expr in parsed if found == name), None)
    if matching is None:
        matching = parsed[0][1]
    replacement = openui.dump([(name, matching)])
    for found, start, end in _statement_spans(text):
        if found == name:
            updated = text[:start] + replacement + text[end:]
            problems = openui.problems(updated)
            if problems:
                return None, problems
            try:
                cleaned = _clean_source(updated, sources)
            except RootBrokenError as exc:
                return None, [f"The updated view would have a broken root: {exc}."]
            problems = openui.problems(cleaned)
            if problems:
                return None, problems
            return cleaned, []
    raise ValueError(f"statement {name!r} is not in the view")


def apply_statement(
    source: str,
    name: str,
    new_statement: str,
    sources: list[dict[str, Any]] | None = None,
) -> str:
    text = openui.strip_fence(source or "")
    updated, problems = _statement_update(text, name, new_statement, sources)
    if updated is None:
        log.warning("keeping the existing Explore statement: %s", "; ".join(problems))
        return text
    return updated


def write_statement(
    llm: LLM,
    run: Run,
    plan: Plan,
    ref: str,
    sources: list[dict[str, Any]] | None = None,
) -> str:
    """Write one replacement statement with one retry; keeps the old view source when it fails."""
    source = (run.current_view or {}).get("source") or ""
    base_user = _statement_user(run, plan, ref, statement_text(source, ref))
    user = base_user
    system = statement_system(llm)
    for attempt in range(2):
        raw = llm.complete_text(system, user)
        updated, problems = _statement_update(source, ref, raw, sources)
        if updated is not None:
            return updated
        if attempt == 0:
            log.warning("Explore statement for %r had problems; retrying once: %s", ref, problems)
            user = _retry_user(base_user, raw, problems, whole_view=False)
            continue
        log.warning("keeping the existing Explore statement: %s", "; ".join(problems))
    return source


def stream_statement(
    llm: LLM,
    run: Run,
    plan: Plan,
    ref: str,
    sources: list[dict[str, Any]] | None = None,
) -> Iterator[str]:
    source = (run.current_view or {}).get("source") or ""
    base_user = _statement_user(run, plan, ref, statement_text(source, ref))
    user = base_user
    system = statement_system(llm)
    for attempt in range(2):
        raw = ""
        processed = 0
        emitted: str | None = None

        def emit_ready(*, final: bool) -> Iterator[str]:
            nonlocal processed, emitted
            text = _streaming_source(raw)
            spans = _statement_spans(text)
            while processed < len(spans):
                index = processed
                if not _statement_complete(text, spans, index, final=final):
                    break
                processed += 1
                name, start, end = spans[index]
                updated, _problems = _statement_update(source, ref, text[start:end], sources)
                if updated is None:
                    continue
                statement = statement_text(updated, ref)
                if not statement or emitted == statement:
                    continue
                if emitted is not None:
                    yield STREAM_RESET
                emitted = statement
                yield statement

        for event in llm.stream_with_tools(system, user, [], _no_tools):
            if event.get("type") != "token":
                continue
            text = event.get("text") or ""
            if not text:
                continue
            raw += text
            yield from emit_ready(final=False)
        yield from emit_ready(final=True)
        updated, problems = _statement_update(source, ref, raw, sources)
        if updated is not None:
            statement = statement_text(updated, ref)
            if statement and emitted is None:
                yield statement
            elif statement and emitted != statement:
                if emitted is not None:
                    yield STREAM_RESET
                yield statement
            return updated
        if attempt == 0:
            log.warning("Explore statement for %r had problems; retrying once: %s", ref, problems)
            yield STREAM_RESET
            user = _retry_user(base_user, raw, problems, whole_view=False)
            continue
        log.warning("keeping the existing Explore statement: %s", "; ".join(problems))
        if emitted is not None and emitted != statement_text(source, ref):
            yield STREAM_RESET
        return source


# -- non-streaming paths -----------------------------------------------------------------------


def _execute_once(ctx: Any, store: ExploreStore, run: Run) -> Result:
    preview = provisional_target(run)
    revisit = ml.find_revisit(run, preview)
    if revisit is not None:
        view = ml.record_revisit(run, revisit)
        return Result(session=run.session, view=view, replaced=False)
    plan = run_plan(run)
    target = build_target(run, plan)
    ui = get_explore_web_llm()
    if target.one_statement:
        assert target.existing_view is not None
        statement_sources = list(target.existing_view.get("sources") or target.sources or [])
        source = write_statement(ui, run, plan, target.one_statement, statement_sources)
        view = save_statement_view(run, target, source)
        drawn = draw_view_visuals(run, view)
        if drawn is not None:
            view = drawn
        return Result(session=run.session, view=view, replaced=True)
    source = write_full_source(ui, run, plan, add_to_current=target.in_place)
    view, replaced = save_full_view(run, target, source)
    drawn = draw_view_visuals(run, view)
    if drawn is not None:
        view = drawn
    return Result(session=run.session, view=view, replaced=replaced)


def start(
    ctx: Any, store: ExploreStore, *, topic: str, prefs: dict[str, Any] | None = None
) -> Result:
    run = prepare_start(ctx, store, topic=topic, prefs=prefs)
    try:
        return _execute_once(ctx, store, run)
    except BaseException:
        try:
            if not store.views_for(run.session["id"]):
                store.delete_session(run.session["id"])
        except Exception as exc:
            log.warning("couldn't clean up a failed Explore start: %s", exc)
        raise


def step(ctx: Any, store: ExploreStore, params: Any) -> Result:
    run = prepare_step(ctx, store, params)
    return _execute_once(ctx, store, run)
