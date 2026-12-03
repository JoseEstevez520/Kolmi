"""Create (or update) a Route in an instance from a folder of course data kept outside the repo.

Run it against an instance on purpose, with the credentials and the folder in the environment:

    SUPABASE_URL=... SUPABASE_SERVICE_KEY=... ROUTE_CONTENT_DIR=/path/to/course \
        .venv/bin/python scripts/seed_routes.py [route-key]

The folder has one subfolder per Route (`<dir>/spring-boot/`) with:

- `course.json`: the Route's title and description, its groups and their topics (title and
  description), in order. The order here is the order of the Route. A group with `"extra": true` is
  off the path: always open and outside the progress.
- `t<N>.json` and `p<N>.json`: the page of topic N (theory, practice) as data, `{"blocks": [...]}`.
- `t<N>.md` and `p<N>.md` (optional): the page's plain text, which the assistant and the search
  read. Without it the text is taken from the data.
- `exercises/<name>/`: a long exercise, `exercise.json` and a `files/` folder with the project.

It is idempotent: nodes are found by their `route_key` and updated in place. A page with no data, or
whose data does not hold up (see `problems`), says it is not written yet. `SEED_ONLY=t4,p4` loads
just those pages and leaves the others as they are. Nothing of the course is in the repository.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

NOT_WRITTEN = "Esta página aún no está escrita."
TEXT_KEYS = {"text", "heading", "title", "question", "statement", "why", "label", "name", "what", "term", "desc", "says"}
SKIP_KEYS = {"piece", "code", "figure", "icon", "color", "layout", "gate", "id", "type"}

# SEED_ONLY=t4,p4 loads the data of just those pages: the others keep what they have.
ONLY = {k for k in os.environ.get("SEED_ONLY", "").split(",") if k}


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


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def exercises(folder: Path, route_key: str) -> dict[str, Any]:
    """The long exercises of a Route: each one's statement and every file of its project."""
    found: dict[str, Any] = {}
    for spec in sorted((folder / "exercises").glob("*/exercise.json")):
        base = spec.parent / "files"
        files = [
            {"path": f.relative_to(base).as_posix(), "content": f.read_text(encoding="utf-8")}
            for f in sorted(base.rglob("*"))
            if f.is_file()
        ]
        found[f"{route_key}/{spec.parent.name}"] = {**read_json(spec), "files": files}
    return found


def group_data(group: dict[str, Any]) -> dict[str, Any] | None:
    """What a group's node keeps: whether it is off the path. A wrong value stops the seed, rather
    than silently putting the group back on it."""
    extra = group.get("extra", False)
    if not isinstance(extra, bool):
        sys.exit(f"Group «{group.get('title')}»: `extra` must be true or false.")
    return {"extra": True} if extra else None


def main() -> None:
    from supabase import create_client

    url, key = os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_SERVICE_KEY")
    root = os.environ.get("ROUTE_CONTENT_DIR")
    if not url or not key or not root:
        sys.exit("Set SUPABASE_URL, SUPABASE_SERVICE_KEY and ROUTE_CONTENT_DIR explicitly: this writes to that instance.")
    routes = [a for a in sys.argv[1:] if not a.startswith("-")] or [
        p.name for p in sorted(Path(root).iterdir()) if (p / "course.json").exists()
    ]
    client = create_client(url, key)

    def upsert(key_: str, parent_id: int | None, kind: str, route_kind: str, title: str, position: int, **extra) -> int:
        fields = {
            "parent_id": parent_id,
            "kind": kind,
            "route_kind": route_kind,
            "route_key": key_,
            "title": title,
            "position": position,
            "description": extra.pop("description", ""),
            **extra,
        }
        found = client.table("nodes").select("id").eq("route_key", key_).limit(1).execute().data
        if found:
            client.table("nodes").update(fields).eq("id", found[0]["id"]).execute()
            return found[0]["id"]
        return client.table("nodes").insert(fields).execute().data[0]["id"]

    for route_key in routes:
        folder = Path(root) / route_key
        head = read_json(folder / "course.json")
        route_id = upsert(
            route_key, None, "section", "route", head["route"]["title"], 0,
            description=head["route"].get("description", ""),
            route_data={"exercises": exercises(folder, route_key)},
        )
        n = written = 0
        for g, group in enumerate(head["groups"], start=1):
            group_id = upsert(
                f"{route_key}/g{g}", route_id, "section", "group", group["title"], g, route_data=group_data(group)
            )
            for topic in group["topics"]:
                n += 1
                topic_id = upsert(
                    f"{route_key}/s{n}", group_id, "section", "topic", topic["title"], n,
                    description=topic.get("description", ""),
                )
                for kind, letter, position in (("theory", "t", 1), ("practice", "p", 2)):
                    name = f"{letter}{n}"
                    label = "teoría" if kind == "theory" else "práctica"
                    extra: dict[str, Any] = {}
                    path = folder / f"{name}.json"
                    if not ONLY or name in ONLY:
                        data = read_json(path) if path.exists() else None
                        bad = problems(data) if data is not None else []
                        if bad:
                            print(f"  skipped {name}: " + "; ".join(bad))
                        if data is not None and not bad:
                            md = folder / f"{name}.md"
                            extra["route_data"] = data
                            extra["content_md"] = md.read_text(encoding="utf-8") if md.exists() else derive_text(data)
                            written += 1
                        else:
                            extra["route_data"] = None
                            extra["content_md"] = NOT_WRITTEN
                    upsert(f"{route_key}/{name}", topic_id, "page", kind, f"{topic['title']}: {label}", position, **extra)
        print(f"Route «{head['route']['title']}» ready: id {route_id}, {n} topics, {n * 2} pages, {written} written.")


if __name__ == "__main__":
    main()
