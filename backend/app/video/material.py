"""The material a lesson video is planned from: one node's text.

A page gives its Markdown. A course, a group or a topic gives the text of every page under it
in tree order, read from the page's data (`route_data.blocks`) or, for a page without data,
from its own Markdown. The result is bounded to `MAX_CHARS` characters: a whole course is
longer than any one lesson, so the first pages that fit are used.
"""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException

from .. import route_store as rs
from ..route_content import SKIP_KEYS, TEXT_KEYS

MAX_CHARS = 50000
ROUTE_KINDS = ("route", "group", "topic")
NODE_COLUMNS = "id, parent_id, kind, title, route_kind, position"
LABELS = {"route": "course", "group": "group", "topic": "topic", "page": "page"}


def _lines(items: Any) -> list[str]:
    return [str(i) for i in items or [] if isinstance(i, (str, int, float))]


def _generic(value: Any, key: str = "") -> list[str]:
    """Strings under text-bearing keys, for a node whose type is not named here."""
    out: list[str] = []
    if isinstance(value, str):
        if key in TEXT_KEYS:
            out.append(value)
    elif isinstance(value, list):
        for item in value:
            out.extend(_generic(item, key))
    elif isinstance(value, dict):
        for k, v in value.items():
            if k not in SKIP_KEYS:
                out.extend(_generic(v, k))
    return out


def _node_text(node: dict[str, Any]) -> str:
    """One block of a page as Markdown-like text."""
    kind = node.get("type")
    if kind == "heading":
        text = node.get("text")
        if not text:
            return ""
        level = int(node.get("level") or 2)
        return f"{'#' * max(1, min(level, 6))} {text}"
    if kind in ("text", "name", "label"):
        return str(node.get("text") or "").strip()
    if kind == "list":
        return "\n".join(f"- {item}" for item in _lines(node.get("items")))
    if kind == "terminal":
        rows = [line.get("text", "") for line in node.get("lines") or [] if isinstance(line, dict)]
        return "```\n" + "\n".join(rows) + "\n```" if any(rows) else ""
    if kind == "scene":
        said = "\n\n".join(_lines(node.get("says")))
        return said
    if kind == "quiz":
        parts = [str(node.get("question") or "")]
        parts += [str(o.get("text") or "") for o in node.get("options") or [] if isinstance(o, dict)]
        return "\n".join(p for p in parts if p)
    if kind == "sort":
        parts = [str(c.get("label") or "") for c in node.get("choices") or [] if isinstance(c, dict)]
        parts += [str(i.get("text") or "") for i in node.get("items") or [] if isinstance(i, dict)]
        return "\n".join(p for p in parts if p)
    if kind == "relate":
        parts = []
        for p in node.get("pairs") or []:
            if isinstance(p, dict):
                term, desc = str(p.get("term") or ""), str(p.get("desc") or "")
                if term or desc:
                    parts.append(f"{term}: {desc}" if term and desc else term or desc)
        return "\n".join(parts)
    if kind == "order":
        return "\n".join(
            f"{i + 1}. {s.get('text') or ''}" for i, s in enumerate(node.get("steps") or []) if isinstance(s, dict)
        )
    if kind in ("predict", "blocks"):
        parts = []
        for r in node.get("rounds") or []:
            if not isinstance(r, dict):
                continue
            parts.append(str(r.get("ask") or ""))
            if kind == "predict" and r.get("code"):
                parts.append(str(r["code"]))
            parts += [str(o.get("text") or "") for o in r.get("options") or [] if isinstance(o, dict)]
        return "\n".join(p for p in parts if p)
    if kind == "gaps":
        parts = [str(node.get("ask") or "")]
        if node.get("code"):
            parts.append(str(node["code"]))
        return "\n".join(p for p in parts if p)
    if kind == "long":
        parts = [str(node.get("statement") or "")]
        parts += [f"- {t}" for t in _lines(node.get("todos"))]
        return "\n".join(p for p in parts if p)
    if kind == "openui":
        return ""  # a drawing's source, not prose
    return "\n".join(_generic(node))


def _blocks_text(blocks: list[Any]) -> str:
    """A page's blocks as Markdown-like text: each block's title, then its children."""
    sections: list[str] = []
    for block in blocks:
        if not isinstance(block, dict):
            continue
        lines: list[str] = []
        title = str(block.get("title") or "").strip()
        if title:
            lines.append(f"### {title}")
        if block.get("type") == "scene":
            said = _node_text(block)
            if said:
                lines.append(said)
        if block.get("visual"):
            lines.append(str(block["visual"]))
        for child in block.get("children") or []:
            if isinstance(child, dict):
                text = _node_text(child)
                if text:
                    lines.append(text)
            elif isinstance(child, str) and child.strip():
                lines.append(child.strip())
        if lines:
            sections.append("\n\n".join(lines))
    return "\n\n".join(sections).strip()


def _page_text(client, page_id: int) -> str:
    """One page's text: its data's blocks, or its own Markdown when it has none."""
    blocks = rs.page_blocks(client, page_id)
    if blocks:
        return _blocks_text(blocks)
    rows = (
        client.table("nodes").select("content_md").eq("id", page_id).limit(1).execute().data
    )
    return ((rows[0].get("content_md") if rows else "") or "").strip()


def _pages_under(kids: dict[int | None, list[dict[str, Any]]], node_id: int) -> list[dict[str, Any]]:
    """Every page below a course, group or topic, depth first in tree order."""
    out: list[dict[str, Any]] = []

    def walk(parent_id: int) -> None:
        for child in kids.get(parent_id, []):
            if child.get("kind") == "page":
                out.append(child)
            else:
                walk(child["id"])

    walk(node_id)
    return out


def material_of(client, node_id: int) -> dict[str, str]:
    """The title and Markdown-like text a video is planned from, for a page or a Route node.

    Raises 404 for a missing node and 422 for a node without material or of another kind.
    """
    rows = client.table("nodes").select(NODE_COLUMNS).execute().data
    node = next((r for r in rows if r["id"] == node_id), None)
    if not node:
        raise HTTPException(404, "There is no such node; use list_nodes to find it")
    route_kind = node.get("route_kind")
    if route_kind in ROUTE_KINDS:
        pages = _pages_under(rs.by_parent(rows), node_id)
        parts: list[str] = []
        total = 0
        for page in pages:
            text = _page_text(client, page["id"])
            title = page.get("title") or "Page"
            heading = f"## {title}"
            part = f"{heading}\n\n{text}" if text else ""
            if not part:
                continue
            room = MAX_CHARS - total
            if room <= len(heading) + 4:
                break
            if len(part) > room:
                part = part[:room].rstrip()
            parts.append(part)
            total += len(part) + 2
            if total >= MAX_CHARS:
                break
        if not parts:
            label = LABELS.get(route_kind, "node")
            raise HTTPException(422, f"This {label} has no written pages to make a video from")
        return {"title": node["title"], "text": "\n\n".join(parts)[:MAX_CHARS]}
    if node.get("kind") != "page":
        raise HTTPException(
            422, "Choose a page, a course, a group or a topic to make a video from"
        )
    rows = (
        client.table("nodes").select("content_md").eq("id", node_id).limit(1).execute().data
    )
    content = ((rows[0].get("content_md") if rows else "") or "").strip()
    if not content:
        raise HTTPException(422, "Choose a page with Markdown course material")
    if len(content) > MAX_CHARS:
        raise HTTPException(422, "The page is too long to draft a video; choose a shorter page")
    return {"title": node["title"], "text": content}
