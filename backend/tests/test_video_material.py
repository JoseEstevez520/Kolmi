from __future__ import annotations

import pytest
from fastapi import HTTPException

from app.actions import get_action, video
from app.actions.registry import invoke
from app.auth import Context
from app.video.material import MAX_CHARS, material_of
from tests.test_routes import _Db


def _client(nodes):
    db = _Db()
    db.tables["nodes"] = nodes
    db.tables["video_jobs"] = []
    return db


def _page(i, parent, route_kind, title, *, data=None, content_md=""):
    return {
        "id": i,
        "parent_id": parent,
        "kind": "page",
        "route_kind": route_kind,
        "title": title,
        "position": i,
        "route_data": data,
        "content_md": content_md,
    }


def _blocks(*blocks):
    return {"blocks": list(blocks)}


def _blocks_page(i, parent, route_kind, title, *blocks):
    return _page(i, parent, route_kind, title, data=_blocks(*blocks))


COURSE = [
    {"id": 1, "parent_id": None, "kind": "section", "route_kind": "route", "title": "Spring Boot", "position": 0, "route_data": None},
    {"id": 2, "parent_id": 1, "kind": "section", "route_kind": "group", "title": "Beans", "position": 0, "route_data": None},
    {"id": 3, "parent_id": 2, "kind": "section", "route_kind": "topic", "title": "Wiring", "position": 0, "route_data": None},
    _blocks_page(
        4, 3, "theory", "What a bean is",
        {"title": "Intro", "children": [
            {"type": "text", "text": "A bean is a managed object."},
            {"type": "list", "items": ["Singleton by default", "Made by the container"]},
        ]},
        {"title": "Check", "children": [
            {"type": "quiz", "question": "Which annotation makes a bean?", "options": [{"text": "@Service"}, {"text": "@Data"}]},
            {"type": "openui", "source": "root = Page([Text('ignored')])"},
        ]},
    ),
    _page(5, 3, "practice", "Wiring practice", content_md="Write the constructor."),
    {"id": 6, "parent_id": 3, "kind": "page", "route_kind": "theory", "title": "Blank", "position": 2, "route_data": None},
    _blocks_page(
        7, 2, "theory", "Why it matters",
        {"type": "scene", "title": "The container", "says": ["It creates the objects.", "It injects them where they are asked for."], "visual": "A box holding beans"},
    ),
]


def test_an_ordinary_page_gives_its_title_and_markdown():
    client = _client([_page(10, None, None, "Notes", content_md="  Markdown body.  ")])
    assert material_of(client, 10) == {"title": "Notes", "text": "Markdown body."}


def test_an_ordinary_page_needs_content_and_stays_under_the_cap():
    client = _client([
        _page(10, None, None, "Empty"),
        _page(11, None, None, "Long", content_md="x" * (MAX_CHARS + 1)),
        {"id": 12, "parent_id": None, "kind": "section", "route_kind": None, "title": "Section", "position": 0},
    ])
    for node_id in (10, 11, 12):
        with pytest.raises(HTTPException) as error:
            material_of(client, node_id)
        assert error.value.status_code == 422
    with pytest.raises(HTTPException) as error:
        material_of(client, 99)
    assert error.value.status_code == 404


def test_a_course_gives_the_text_of_its_pages_in_tree_order():
    material = material_of(_client(COURSE), 1)
    assert material["title"] == "Spring Boot"
    text = material["text"]
    # Two pages with text, in order, each with its title as a heading.
    assert text.index("## What a bean is") < text.index("## Wiring practice") < text.index("## Why it matters")
    # The blocks become readable lines: text, lists, questions and options; scenes keep their sentences.
    assert "A bean is a managed object." in text
    assert "- Singleton by default\n- Made by the container" in text
    assert "Which annotation makes a bean?\n@Service\n@Data" in text
    assert "It creates the objects." in text and "It injects them" in text
    # OpenUI source is a drawing, not prose; a page without text is skipped.
    assert "ignored" not in text
    assert "Blank" not in text


def test_a_group_or_topic_gives_only_its_own_pages():
    client = _client(COURSE)
    topic = material_of(client, 3)
    assert [line for line in topic["text"].splitlines() if line.startswith("## ")] == ["## What a bean is", "## Wiring practice"]
    assert "Why it matters" not in topic["text"]
    group = material_of(client, 2)
    assert group["title"] == "Beans" and "Why it matters" in group["text"]
    assert "## Why it matters" in group["text"]


def test_a_course_without_written_pages_is_a_422():
    client = _client([
        {"id": 1, "parent_id": None, "kind": "section", "route_kind": "route", "title": "Empty", "position": 0},
        {"id": 2, "parent_id": 1, "kind": "section", "route_kind": "topic", "title": "T", "position": 0},
        _page(3, 2, "theory", "Blank"),
    ])
    with pytest.raises(HTTPException) as error:
        material_of(client, 1)
    assert error.value.status_code == 422 and "no written pages" in error.value.detail


def test_course_material_stops_at_the_cap():
    pages = [
        _page(2, 1, "theory", f"Page {i}", content_md=("word " * 2000).strip())
        for i in range(1, 30)
    ]
    client = _client([{"id": 1, "parent_id": None, "kind": "section", "route_kind": "route", "title": "Big", "position": 0}, *pages])
    text = material_of(client, 1)["text"]
    assert len(text) <= MAX_CHARS
    assert text.startswith("## Page 1") and "## Page 29" not in text


GOOD = (
    'root = Video("Map", [s])\n'
    's = Screen("Array.map", [a, b], code)\n'
    'code = Code(["[1, 2].map(x => x * 2)"])\n'
    'cells = Cells(["1", "2"], "in")\n'
    'a = Beat("Map transforms every element.", [cells], [0])\n'
    'b = Beat("Here each number is doubled.", [cells], [0], {"cells.0": "solid"})'
)


class Model:
    def __init__(self, reply):
        self.reply, self.prompts = reply, []
        self.usage = {"input": 0, "output": 0}

    def complete_text(self, system, user):
        self.prompts.append((system, user))
        return self.reply


def _admin(client):
    return Context(user_id="u", email=None, profile={"role": "admin", "approved": True}, client=client)


def test_a_course_node_can_be_planned_into_a_video(monkeypatch):
    model = Model(GOOD)
    monkeypatch.setattr(video, "get_llm", lambda: model)
    client = _client(COURSE)
    result = invoke(get_action("plan_educational_video"), _admin(client), {"node_id": 1, "subject": "programming"})
    assert result["node_id"] == 1 and result["status"] == "planned"
    assert result["narrations"] == ["Map transforms every element.", "Here each number is doubled."]
    prompt = model.prompts[0][1]
    assert "Page title: Spring Boot" in prompt
    assert "What a bean is" in prompt and "It injects them" in prompt
    assert "ignored" not in prompt.split("Course material:", 1)[1]
