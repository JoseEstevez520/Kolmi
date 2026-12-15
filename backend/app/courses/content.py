"""A screen as the reader draws it: tidying what a model wrote, checking it can be drawn and
reading it back as text.

The model writes blocks and the nodes in them; the ids, the gates and how many things each
exercise counts are filled in here, so it never has to keep them consistent by hand.
"""

from __future__ import annotations

import json
import re
from typing import Any

from ..agents import openui
from ..agents.web import page_problems
from ..route_content import derive_text
from ..route_content import problems as page_data_problems
from .scenes import as_text, pending

TEXT_NODES = {"heading", "text", "list", "terminal", "center", "openui"}
EXERCISES = {"quiz", "sort", "relate", "order", "predict", "gaps", "blocks", "long"}
COLORS = ("blue", "amber", "green", "violet", "cyan", "pink", "red")
# The starter project of a long exercise, all its files together: small enough to read in a turn.
LONG_FILES_CHARS = 20000
_GAP = re.compile(r"\[\[(\w+)\]\]")
_STRING = re.compile(r'"((?:[^"\\]|\\.)*)"')
# LaTeX the reader would show as it is: a command or a braced power inside dollars.
_LATEX = re.compile(r"\$[^$\n]*(?:\\[a-zA-Z]+|[\^_]\{)[^$\n]*\$")


def _total(node: dict[str, Any]) -> int:
    """How many things the exercise counts before it is solved, as its component reports them."""
    kind = node.get("type")
    if kind == "sort":
        return len(node.get("items") or []) or 1
    if kind == "relate":
        return len(node.get("pairs") or []) or 1
    if kind in ("predict", "blocks"):
        return len(node.get("rounds") or []) or 1
    if kind == "gaps":
        return len(set(_GAP.findall(str(node.get("code") or "")))) or 1
    return 1


def _colored(items: Any) -> Any:
    if not isinstance(items, list):
        return items
    return [
        {**item, "color": item.get("color") or COLORS[i % len(COLORS)]} if isinstance(item, dict) else item
        for i, item in enumerate(items)
    ]


def _node(raw: Any) -> dict[str, Any] | None:
    if not isinstance(raw, dict) or not isinstance(raw.get("type"), str):
        return None
    node = dict(raw)
    if node["type"] == "openui":
        node["source"] = openui.strip_fence(str(node.get("source") or ""))
    if node["type"] == "relate":
        node["pairs"] = _colored(node.get("pairs"))
    if node["type"] == "order":
        node["steps"] = _colored(node.get("steps"))
    return node


def _lift_scenes(blocks: list[Any]) -> list[Any]:
    """A scene written inside a block becomes a block of its own, where the reader draws it."""
    out: list[Any] = []
    for raw in blocks:
        children = raw.get("children") if isinstance(raw, dict) else None
        if not isinstance(children, list) or not any(isinstance(n, dict) and n.get("type") == "scene" for n in children):
            out.append(raw)
            continue
        rest: list[Any] = []
        for node in children:
            if isinstance(node, dict) and node.get("type") == "scene":
                if rest:
                    out.append({**raw, "children": rest})
                    rest = []
                out.append({**node, "title": node.get("title") or raw.get("title")})
            else:
                rest.append(node)
        if rest:
            out.append({**raw, "children": rest})
    return out


def normalize(data: Any) -> dict[str, Any]:
    """The screen with ids, gates and counts filled in, and one exercise per block.

    A block with several exercises is split before each one, so each closes what follows on its
    own. A scene with nothing to show is read as a block of text.
    """
    raw_blocks = data.get("blocks") if isinstance(data, dict) else data
    out: list[dict[str, Any]] = []
    for raw in _lift_scenes(raw_blocks if isinstance(raw_blocks, list) else []):
        if not isinstance(raw, dict):
            continue
        title = str(raw.get("title") or raw.get("heading") or "").strip()
        visual = raw.get("visual")
        if raw.get("type") == "scene" and (raw.get("piece") or raw.get("figure") or (isinstance(visual, str) and visual.strip())):
            # Drawn by now, or to be drawn from its brief (scenes.py).
            out.append({**raw, "title": title or "·"})
            continue
        children = raw.get("children")
        if raw.get("type") == "scene":
            children = [{"type": "text", "text": s} for s in raw.get("says") or [] if isinstance(s, str)]
        nodes = [n for n in map(_node, children if isinstance(children, list) else []) if n]
        if not nodes:
            continue
        # Cut before each exercise but the first, so each block holds one.
        groups: list[list[dict[str, Any]]] = [[]]
        for node in nodes:
            if node["type"] in EXERCISES and any(n["type"] in EXERCISES for n in groups[-1]):
                groups.append([])
            groups[-1].append(node)
        for part, group in enumerate(groups):
            block: dict[str, Any] = {
                "type": "block",
                "title": title if part == 0 or not title else f"{title} ({part + 1})",
                "children": group,
            }
            exercise = next((n for n in group if n["type"] in EXERCISES), None)
            if exercise:
                block.update(layout="ex", heading=block["title"], total=_total(exercise))
                # A project on the student's computer never holds the screen back.
                if raw.get("optional") is True or exercise["type"] == "long":
                    block["optional"] = True
            else:
                block["layout"] = "wide" if any(n["type"] == "openui" for n in group) else "center"
            out.append(block)
    gates = 0
    for i, block in enumerate(out, start=1):
        block["id"] = f"b{i}"
        if block.get("layout") == "ex":
            gates += 1
            block["gate"] = f"e{gates}"
        if not block["title"]:
            block["title"] = f"{i}"
    return {"blocks": out}


def _texts(value: Any) -> bool:
    return isinstance(value, list) and bool(value) and all(isinstance(v, str) for v in value)


def _options(options: Any, where: str) -> list[str]:
    if not isinstance(options, list) or len(options) < 2 or not all(isinstance(o, dict) and o.get("text") for o in options):
        return [f"{where} needs at least two options, each with a text"]
    if not any(o.get("ok") is True for o in options):
        return [f"{where} has no option with \"ok\": true"]
    return []


def node_problems(node: dict[str, Any], where: str, *, drawn: bool) -> list[str]:
    """What stops one node from being drawn. `drawn` says whether an OpenUI source must already
    have its figures (after the drawing model) or may still hold briefs."""
    kind = node.get("type")
    where = f"{where} ({kind})"
    if not drawn and kind not in ("openui", "long") and _LATEX.search(json.dumps(node, ensure_ascii=False).replace("\\\\", "\\")):
        # Not a reason to drop the node later: raw LaTeX reads worse, but it still reads.
        return [f"{where}: nothing draws LaTeX here; write the formula as plain text (x², √(x+1), ½, 3·x)"]
    if kind in ("heading", "text"):
        return [] if isinstance(node.get("text"), str) and node["text"].strip() else [f"{where} needs a text"]
    if kind == "list":
        return [] if _texts(node.get("items")) else [f"{where} needs items, a list of texts"]
    if kind == "terminal":
        lines = node.get("lines")
        ok = isinstance(lines, list) and lines and all(isinstance(line, dict) and isinstance(line.get("text"), str) for line in lines)
        return [] if ok else [f"{where} needs lines, each with a text"]
    if kind == "center":
        return []
    if kind == "openui":
        source = node.get("source")
        if not isinstance(source, str) or not source.strip():
            return [f"{where} needs a source in OpenUI Lang"]
        found = page_problems(source) if drawn else openui.problems(source)
        if not found:
            course = openui.course_component_names()
            found = [f"{name} is not one of a course's parts; use one of {', '.join(sorted(course))}" for name in openui.outside(source, course)]
        return [f"{where}: {p}" for p in found]
    if kind == "quiz":
        if not isinstance(node.get("question"), str) or not node["question"].strip():
            return [f"{where} needs a question"]
        return _options(node.get("options"), where)
    if kind == "sort":
        choices = node.get("choices")
        if not isinstance(choices, list) or len(choices) < 2 or not all(isinstance(c, dict) and c.get("id") and c.get("label") for c in choices):
            return [f"{where} needs at least two choices, each with an id and a label"]
        ids = {c["id"] for c in choices}
        items = node.get("items")
        if not isinstance(items, list) or not items or not all(isinstance(i, dict) and i.get("text") for i in items):
            return [f"{where} needs items, each with a text and an answer"]
        wrong = [i["text"] for i in items if i.get("answer") not in ids]
        return [f"{where}: the answer of {wrong[0]!r} is not one of the choices' ids"] if wrong else []
    if kind == "relate":
        pairs = node.get("pairs")
        if not isinstance(pairs, list) or len(pairs) < 2 or not all(isinstance(p, dict) and p.get("id") and p.get("term") and p.get("desc") for p in pairs):
            return [f"{where} needs at least two pairs, each with an id, a term and a desc"]
        return [] if len({p["id"] for p in pairs}) == len(pairs) else [f"{where}: two pairs share an id"]
    if kind == "order":
        steps = node.get("steps")
        ok = isinstance(steps, list) and len(steps) >= 2 and all(isinstance(s, dict) and s.get("text") for s in steps)
        return [] if ok else [f"{where} needs at least two steps, each with a text"]
    if kind == "predict":
        rounds = node.get("rounds")
        if not isinstance(rounds, list) or not rounds or not all(isinstance(r, dict) and r.get("ask") for r in rounds):
            return [f"{where} needs rounds, each with an ask and options"]
        found = []
        for n, round_ in enumerate(rounds, start=1):
            output = round_.get("output")
            if output is not None and not (isinstance(output, list) and all(isinstance(o, dict) and "text" in o for o in output)):
                found.append(f"{where}, round {n}: output is a list of lines, each {{\"text\": ...}}")
            found += _options(round_.get("options"), f"{where}, round {n}")
        return found
    if kind == "gaps":
        code = node.get("code")
        gaps = node.get("gaps")
        ids = _GAP.findall(code) if isinstance(code, str) else []
        if not ids:
            return [f"{where} needs code with at least one [[id]] gap"]
        if not isinstance(gaps, dict):
            return [f"{where} needs gaps, an object from each gap's id to its accepted answers"]
        found = []
        for gap in dict.fromkeys(ids):
            accept = (gaps.get(gap) or {}).get("accept") if isinstance(gaps.get(gap), dict) else None
            if not _texts(accept):
                found.append(f"{where}: the gap [[{gap}]] needs \"accept\", a list of the answers that count")
        return found
    if kind == "long":
        return _long_problems(node, where)
    if kind == "blocks":
        rounds = node.get("rounds")
        ok = isinstance(rounds, list) and rounds and all(
            isinstance(r, dict) and r.get("ask") and _texts(r.get("answer")) for r in rounds
        )
        return [] if ok else [f"{where} needs rounds, each with an ask and an answer (a list of pieces)"]
    known = ", ".join(sorted(TEXT_NODES | EXERCISES))
    return [f"{where}: there is no node of type {kind!r} (a block's nodes are {known}; a scene is a block of its own)"]


def _long_problems(node: dict[str, Any], where: str) -> list[str]:
    found = []
    if not isinstance(node.get("statement"), str) or not node["statement"].strip():
        found.append(f"{where} needs a statement")
    if not _texts(node.get("todos")):
        found.append(f"{where} needs todos, the list of what the student writes")
    if not _texts(node.get("setup")):
        found.append(f"{where} needs setup, the steps to get the project running")
    if not isinstance(node.get("check"), str) or not node["check"].strip():
        found.append(f"{where} needs check, how the agent knows a TODO is done")
    files = node.get("files")
    if not isinstance(files, list) or not files or not all(
        isinstance(f, dict) and isinstance(f.get("path"), str) and isinstance(f.get("content"), str) for f in files
    ):
        return found + [f"{where} needs files, each with a path and a content"]
    paths = [f["path"].strip() for f in files]
    bad = [p for p in paths if not p or p.startswith(("/", "~")) or ".." in p.split("/") or "\\" in p]
    if bad:
        found.append(f"{where}: {bad[0]!r} is not a path inside the project (relative, with /, no ..)")
    if len(set(paths)) != len(paths):
        found.append(f"{where}: two files share a path")
    if sum(len(f["content"]) for f in files) > LONG_FILES_CHARS:
        found.append(f"{where}: the files are too long; a starter project is small, keep it under {LONG_FILES_CHARS} characters")
    return found


def problems(screen: dict[str, Any], *, drawn: bool = False) -> list[str]:
    """What stops a screen from being drawn: the seed's checks, then each node's. Before the
    drawing, a scene may still hold only the brief of its figure."""
    blocks = screen.get("blocks") if isinstance(screen.get("blocks"), list) else None
    if blocks is not None and not drawn:
        screen = {**screen, "blocks": [{**b, "piece": "…"} if isinstance(b, dict) and pending(b) and b.get("visual") else b for b in blocks]}
    found = page_data_problems(screen)
    for i, block in enumerate(screen.get("blocks") or [], start=1):
        if not isinstance(block, dict):
            continue
        for j, node in enumerate(block.get("children") or [], start=1):
            if isinstance(node, dict):
                found += node_problems(node, f"block {i}, node {j}", drawn=drawn)
    return found


def drop_broken(screen: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """The screen without the nodes that still can't be drawn (and the blocks left empty), and
    what was dropped. The last resort, after the writer's retry."""
    dropped: list[str] = []
    blocks = []
    for i, block in enumerate(screen.get("blocks") or [], start=1):
        if block.get("type") == "scene" and pending(block):
            block = as_text(block)
        if block.get("type") != "block":
            blocks.append(block)
            continue
        kept = []
        for j, node in enumerate(block.get("children") or [], start=1):
            found = node_problems(node, f"block {i}, node {j}", drawn=True)
            if found:
                dropped += found
            else:
                kept.append(node)
        if kept:
            blocks.append({**block, "children": kept})
    return normalize({"blocks": blocks}) if blocks else {"blocks": []}, dropped


def _without_drawings(source: str) -> str:
    """An OpenUI source with each drawing cut to a mark, as the reviewer reads it."""
    source = re.sub(r"<svg\b.*?</svg>", "<svg …>", source, flags=re.DOTALL | re.IGNORECASE)
    return re.sub(r"<template\b.*?</(?:script|style)>(?!.*</(?:script|style)>)", "<piece …>", source, flags=re.DOTALL | re.IGNORECASE)


def readable(screen: dict[str, Any]) -> str:
    """A screen as the reviewer reads it: its data, without the drawings' markup."""

    def clean(node: dict[str, Any]) -> dict[str, Any]:
        if node.get("type") == "openui":
            return {**node, "source": _without_drawings(str(node.get("source") or ""))}
        return node

    # What the app fills in on a block (its id, gate, count, layout) is left out; a node keeps
    # all of its fields, an exercise's ids included, as they decide what counts as right.
    blocks = [
        {"title": b.get("title"), "children": [clean(n) for n in b.get("children") or [] if isinstance(n, dict)]}
        if b.get("type") == "block"
        else {k: v for k, v in b.items() if k in ("type", "title", "says", "visual")}
        for b in screen.get("blocks") or []
    ]
    return json.dumps(blocks, ensure_ascii=False, indent=1)


def plain_text(screen: dict[str, Any]) -> str:
    """The page's plain text, for the chat and the search: the seed's, plus the strings of each
    OpenUI source."""
    parts = [derive_text(screen)] if screen.get("blocks") else []
    for block in screen.get("blocks") or []:
        for node in block.get("children") or []:
            if isinstance(node, dict) and node.get("type") == "openui":
                source = re.sub(r"<svg\b.*?</svg>|<template\b.*</(?:script|style)>", "", str(node.get("source") or ""), flags=re.DOTALL | re.IGNORECASE)
                parts += [s.replace('\\"', '"').replace("\\n", "\n") for s in _STRING.findall(source) if len(s.split()) > 2]
    return "\n\n".join(p for p in parts if p.strip())


def take_projects(screen: dict[str, Any], *, key: str, topic: str) -> tuple[dict[str, Any], dict[str, Any]]:
    """The screen with each long exercise's project taken out, and those projects by key.

    The page keeps what the reader shows (the statement, the TODOs and the key its prompt names);
    the project goes on the Route, where `get_route_exercise` hands it to the student's agent.
    """
    projects: dict[str, Any] = {}
    blocks = []
    for block in screen.get("blocks") or []:
        children = []
        for node in block.get("children") or []:
            if isinstance(node, dict) and node.get("type") == "long":
                exercise = f"{key}-{len(projects) + 1}"
                projects[exercise] = {
                    "title": block.get("title") or topic,
                    "statement": node["statement"],
                    "todos": node["todos"],
                    "setup": node["setup"],
                    "check": node["check"],
                    "files": [{"path": f["path"].strip(), "content": f["content"]} for f in node["files"]],
                }
                node = {"type": "long", "statement": node["statement"], "todos": node["todos"], "topic": topic, "exercise": exercise}
            children.append(node)
        blocks.append({**block, "children": children} if block.get("type") == "block" else block)
    return {**screen, "blocks": blocks}, projects
