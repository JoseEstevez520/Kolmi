"""The figures a page already draws, offered to a lesson video as pictures.

A page's `Diagram` carries an SVG made for the notebook: classes (`diagram-part`, `diagram-label`...)
and CSS variables that the app's stylesheet resolves. Shown alone it would be black on nothing, so
the SVG is stored with those classes written out (`themed`), on a white card, and then it travels
like a picture: an id (`diagram:<page>:<n>`), a caption, composed by the engine, no credit.

Only a Diagram whose drawing exists is offered. A Figure or a Chart is not: they are Vue parts of
the app, and the video draws its own Diagram and Chart pieces from the plan's words instead.
"""

from __future__ import annotations

import logging
import re
from typing import Any

from .. import route_store as rs
from ..agents import openui
from ..agents.openui import Node
from .images import Candidate
from .material import _pages_under

log = logging.getLogger(__name__)

MAX_DRAWINGS = 4
_VIEWBOX = re.compile(r"viewBox\s*=\s*[\"']\s*([-\d.]+)[ ,]+([-\d.]+)[ ,]+([\d.]+)[ ,]+([\d.]+)\s*[\"']", re.I)

# The app's own tokens (light theme) and the classes elastic-ui's diagrams use, written out. The type is about a
# quarter larger than on the page (16 and 15 instead of 13 and 12): a video is read from further away.
_CSS = """
svg{--color-bg:#fff;--color-fg:#171717;--color-fg-secondary:#52525b;--color-fg-muted:#71717a;--color-fg-faint:#a1a1aa;
--color-border:#e4e4e7;--color-border-strong:#a1a1aa;--color-accent:#2563eb;--color-success:#16a34a;--color-warning:#d97706;
--color-danger:#dc2626;--radius-md:8px;font-family:system-ui,-apple-system,"Segoe UI",sans-serif}
.diagram-part{fill:color-mix(in oklab,var(--diagram-color,var(--color-accent)) 14%,#fff);stroke:none;rx:var(--radius-md);ry:var(--radius-md)}
.diagram-label{fill:color-mix(in oklab,var(--diagram-color,var(--color-accent)) 75%,var(--color-fg));font-size:16px;font-weight:600}
.diagram-text{fill:var(--color-fg-secondary);font-size:15px}
.diagram-line{fill:none;stroke:var(--color-border-strong);stroke-width:1;stroke-linecap:round;stroke-linejoin:round;vector-effect:non-scaling-stroke}
.diagram-quiet{fill:none;stroke:var(--color-fg-faint);stroke-width:1;stroke-dasharray:4 4;stroke-linecap:round;vector-effect:non-scaling-stroke}
.diagram-emphasis{fill:none;stroke:var(--diagram-color,var(--color-accent));stroke-width:2.75;stroke-linecap:round;stroke-linejoin:round;vector-effect:non-scaling-stroke}
.diagram-grid{fill:none;stroke:var(--color-border);stroke-width:.75;stroke-dasharray:2 6;vector-effect:non-scaling-stroke}
text{fill:currentColor}
"""


def themed(svg: str) -> tuple[str, int, int]:
    """The SVG with the app's diagram classes written out, on a white card, plus its size.

    Raises ValueError when it has no viewBox (the page's checks require one, so it is rare).
    """
    match = _VIEWBOX.search(svg)
    if not match:
        raise ValueError("the drawing has no viewBox")
    x, y, w, h = (float(v) for v in match.groups())
    opening = re.match(r"<svg\b[^>]*>", svg, re.I)
    assert opening
    head = opening.group(0)
    head = re.sub(r"\s(width|height)\s*=\s*[\"'][^\"']*[\"']", "", head, flags=re.I)
    if "xmlns=" not in head:
        head = head[:-1] + ' xmlns="http://www.w3.org/2000/svg">'
    head = head[:-1] + f' width="{round(w)}" height="{round(h)}" color="#171717">'
    body = svg[opening.end():]
    card = f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="#ffffff"/>'
    return f"{head}<style>{_CSS}</style>{card}{body}", round(w), round(h)


def _diagrams(value: Any) -> list[Node]:
    out: list[Node] = []
    if isinstance(value, Node):
        if value.name == "Diagram":
            out.append(value)
        for arg in value.args:
            out.extend(_diagrams(arg))
    elif isinstance(value, list):
        for item in value:
            out.extend(_diagrams(item))
    elif isinstance(value, dict):
        for item in value.values():
            out.extend(_diagrams(item))
    return out


def _sources(client, page_id: int) -> list[str]:
    """Every OpenUI source a page keeps: its web and the `openui` blocks of its data."""
    sources: list[str] = []
    rows = client.table("nodes").select("content_web").eq("id", page_id).limit(1).execute().data
    web = (rows[0].get("content_web") if rows else "") or ""
    if web.strip():
        sources.append(web)
    for block in rs.page_blocks(client, page_id) or []:
        for child in (block.get("children") or []) if isinstance(block, dict) else []:
            if isinstance(child, dict) and child.get("type") == "openui" and child.get("source"):
                sources.append(str(child["source"]))
    return sources


def page_drawings(client, node_id: int, limit: int = MAX_DRAWINGS) -> list[Candidate]:
    """The Diagram figures of a page (or of every page under a course, group or topic), as picture
    candidates. A page that draws nothing, or a source that does not parse, gives none."""
    rows = client.table("nodes").select("id, parent_id, kind, title, route_kind, position").execute().data
    node = next((r for r in rows if r["id"] == node_id), None)
    if not node:
        return []
    pages = [node] if node.get("kind") == "page" else _pages_under(rs.by_parent(rows), node_id)
    out: list[Candidate] = []
    for page in pages:
        n = 0
        for source in _sources(client, page["id"]):
            try:
                tree = [value for _name, value in openui.statements(source)]
            except Exception:  # a source that does not parse offers nothing
                continue
            for diagram in _diagrams(tree):
                args = diagram.args
                label = str(args[0] if args and args[0] else "").strip()
                caption = str(args[2] if len(args) > 2 and args[2] else "").strip()
                svg = str(args[3] if len(args) > 3 and args[3] else "").strip()
                if not svg.lower().startswith("<svg") or not svg.lower().rstrip().endswith("</svg>"):
                    continue
                try:
                    drawn, width, height = themed(svg)
                except ValueError:
                    continue
                n += 1
                out.append(Candidate(
                    id=f"diagram:{page['id']}:{n}", title=label or page.get("title") or "Figure",
                    description=caption or label, width=width, height=height, mime="image/svg+xml",
                    license="the course's own", author="", page_url="", thumb_url="", origin="page", svg=drawn,
                ))
                if len(out) >= limit:
                    return out
    return out
