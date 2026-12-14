"""What a Route page written as data must hold to be drawn, and its plain text.

Shared by the seed (`scripts/seed_routes.py`), its checker (`scripts/check_route_content.py`) and
the course generator (`app/courses`), so a page passes the same check however it was written.
"""

from __future__ import annotations

from typing import Any

NOT_WRITTEN = "Esta página aún no está escrita."
TEXT_KEYS = {"text", "heading", "title", "question", "statement", "why", "label", "name", "what", "term", "desc", "says"}
SKIP_KEYS = {"piece", "code", "figure", "icon", "color", "layout", "gate", "id", "type"}


def problems(data: Any) -> list[str]:
    """What is wrong with a page's data, in terms a person can fix. Empty if it holds up."""
    if not isinstance(data, dict) or not isinstance(data.get("blocks"), list) or not data["blocks"]:
        return ['the page needs {"blocks": [...]} with at least one block']
    found: list[str] = []
    ids: set[str] = set()
    gates: set[str] = set()
    for i, block in enumerate(data["blocks"]):
        where = f"block {i + 1}"
        if not isinstance(block, dict):
            found.append(f"{where} is not an object")
            continue
        bid = block.get("id")
        if not isinstance(bid, str) or not bid:
            found.append(f"{where} has no id")
        elif bid in ids:
            found.append(f"{where}: the id {bid!r} is repeated")
        else:
            ids.add(bid)
        if not isinstance(block.get("title"), str) or not block["title"]:
            found.append(f"{where} has no title")
        if block.get("type") == "scene":
            says = block.get("says")
            if not isinstance(says, list) or not says or not all(isinstance(s, str) for s in says):
                found.append(f"{where}: a scene needs a list of sentences in `says`")
            if not block.get("figure") and not block.get("piece"):
                found.append(f"{where}: a scene needs a `figure` or a `piece`")
        elif block.get("type") == "block":
            if "optional" in block and not isinstance(block["optional"], bool):
                found.append(f"{where}: `optional` must be true or false")
            if block.get("gate"):
                if block["gate"] in gates:
                    found.append(f"{where}: the exercise {block['gate']!r} is repeated")
                gates.add(block["gate"])
                total = block.get("total", 1)
                if not isinstance(total, int) or total < 1:
                    found.append(f"{where}: `total` must be a whole number from 1")
            if not isinstance(block.get("children", []), list):
                found.append(f"{where}: `children` must be a list")
        else:
            found.append(f"{where}: its type must be 'block' or 'scene'")
    return found


def derive_text(data: dict[str, Any]) -> str:
    """The plain text of a page's data, for when it has no `.md` of its own."""
    lines: list[str] = []

    def walk(value: Any, key: str = "") -> None:
        if isinstance(value, str):
            if key in TEXT_KEYS:
                lines.append(value)
        elif isinstance(value, list):
            for item in value:
                walk(item, key)
        elif isinstance(value, dict):
            for k, v in value.items():
                if k not in SKIP_KEYS:
                    walk(v, k)

    walk(data["blocks"])
    return "\n\n".join(lines)
