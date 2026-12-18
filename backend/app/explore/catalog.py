"""Monid's public catalogue as Markdown: the index of categories and one page per category.

`https://monid.ai/tools.md` lists the groups and about a hundred categories (one line each), and
`https://monid.ai/tools/<category>.md` lists a category's endpoints with what each does and its
price. Both are public: no key is sent, so none can leak to that host. The model reads the index,
picks the category that fits the topic (its own judgment, no keyword rules), then either reads that
page or asks `discover` inside the category (`MonidClient.discover(..., category=...)`).

Everything is cached for an hour and every failure comes back as None or an empty list, so a
catalogue that cannot be reached only takes the feature away.
"""

from __future__ import annotations

import re
import threading
import time
from dataclasses import dataclass

import httpx

BASE_URL = "https://monid.ai"
CACHE_SECONDS = 3600.0
FETCH_TIMEOUT = 6.0
# A category page can list hundreds of endpoints; the model reads the head of the table.
PAGE_MAX_CHARS = 14000

_ID = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_CATEGORY_LINE = re.compile(
    r"^- \[(?P<name>[^\]]+)\]\(https://monid\.ai/tools/(?P<id>[a-z0-9-]+)\.md\)"
    r" \((?P<count>\d+) endpoints?\)(?::\s*(?P<summary>.*))?$"
)
_ROW = re.compile(
    r"^\|\s*`(?P<provider>[^\s`]+)\s+(?P<endpoint>[^`]+)`\s*(?P<name>[^|]*)\|"
    r"\s*(?P<what>[^|]*)\|\s*(?P<price>[^|]*)\|\s*$"
)


@dataclass(frozen=True)
class Category:
    id: str
    name: str
    endpoints: int
    summary: str


@dataclass(frozen=True)
class Row:
    provider: str
    endpoint: str
    name: str
    what: str
    price: str


_lock = threading.Lock()
_cache: dict[str, tuple[float, object]] = {}


def clear_cache() -> None:
    with _lock:
        _cache.clear()


def _get(path: str) -> str | None:
    try:
        response = httpx.get(
            f"{BASE_URL}{path}", timeout=FETCH_TIMEOUT, follow_redirects=False,
            headers={"Accept": "text/markdown"},
        )
    except httpx.HTTPError:
        return None
    if response.status_code != 200:
        return None
    return response.text


def _cached(key: str, load):
    now = time.monotonic()
    with _lock:
        hit = _cache.get(key)
        if hit and now - hit[0] < CACHE_SECONDS:
            return hit[1]
    value = load()
    if value:
        with _lock:
            _cache[key] = (now, value)
    return value


def parse_index(markdown: str) -> list[Category]:
    """The categories listed under `## Categories` (groups and providers are other sections)."""
    found: list[Category] = []
    inside = False
    for line in markdown.splitlines():
        if line.startswith("## "):
            inside = line.strip() == "## Categories"
            continue
        if not inside:
            continue
        match = _CATEGORY_LINE.match(line.strip())
        if match:
            found.append(
                Category(
                    id=match["id"],
                    name=match["name"],
                    endpoints=int(match["count"]),
                    summary=(match["summary"] or "").strip(),
                )
            )
    return found


def index() -> list[Category]:
    def load() -> list[Category]:
        text = _get("/tools.md")
        return parse_index(text) if text else []

    return _cached("index", load) or []


def index_text(categories: list[Category] | None = None) -> str:
    """The index as the model reads it: `id | Name (N): what it covers`, one line each."""
    rows = categories if categories is not None else index()
    return "\n".join(f"{c.id} | {c.name} ({c.endpoints}): {c.summary}" for c in rows)


def parse_page(markdown: str) -> list[Row]:
    rows: list[Row] = []
    for line in markdown.splitlines():
        match = _ROW.match(line.strip())
        if match:
            rows.append(
                Row(
                    provider=match["provider"],
                    endpoint=match["endpoint"].strip(),
                    name=match["name"].strip(),
                    what=match["what"].strip(),
                    price=match["price"].strip(),
                )
            )
    return rows


def page(category: str) -> list[Row]:
    """The endpoints a category lists, or [] when the id is not in the index or the page is down."""
    category = str(category or "").strip().lower()
    if not _ID.match(category) or category not in {c.id for c in index()}:
        return []

    def load() -> list[Row]:
        text = _get(f"/tools/{category}.md")
        return parse_page(text) if text else []

    return _cached(f"page:{category}", load) or []


def page_text(category: str) -> str:
    """A category page as the model reads it, cut at a size the prompt can carry."""
    lines: list[str] = []
    used = 0
    for row in page(category):
        line = f"{row.provider} {row.endpoint} | {row.name}: {row.what} | {row.price}"
        if used + len(line) > PAGE_MAX_CHARS:
            lines.append("… (more endpoints; narrow with find_tools and this category)")
            break
        lines.append(line)
        used += len(line) + 1
    return "\n".join(lines)
