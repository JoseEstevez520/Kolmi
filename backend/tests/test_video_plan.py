from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import HTTPException

from app.actions import get_action, video
from app.actions.registry import invoke
from app.auth import Context
from app.video import jobs

GOOD = (
    'root = Video("Map", [s])\n'
    's = Screen("Array.map", [a, b], code)\n'
    'code = Code(["[1, 2].map(x => x * 2)"])\n'
    'cells = Cells(["1", "2"], "in")\n'
    'a = Beat("Map transforms every element.", [cells], [0])\n'
    'b = Beat("Here each number is doubled.", [cells], [0], {"cells.0": "solid"})'
)
BAD = 'root = Video("Map", [s])\ns = Screen("x", [b])\nb = Beat("Hi.", [Image("x")])'


class Query:
    def __init__(self, store: "Store", table: str, op: str = "select", data: Any = None) -> None:
        self.store, self.table, self.op, self.data = store, table, op, data
        self.filters: list[tuple[str, str, Any]] = []
        self.count: int | None = None

    def select(self, *_): return self
    def eq(self, column, value): self.filters.append(("eq", column, value)); return self
    def in_(self, column, values): self.filters.append(("in", column, values)); return self
    def order(self, *_a, **_k): return self
    def limit(self, n): self.count = n; return self

    def _hit(self, row):
        return all((row.get(c) == v) if k == "eq" else (row.get(c) in v) for k, c, v in self.filters)

    def execute(self):
        rows = self.store.tables.setdefault(self.table, [])
        hit = [r for r in rows if self._hit(r)]
        if self.op == "insert":
            row = {"id": len(rows) + 1, **self.data}
            rows.append(row)
            hit = [row]
        elif self.op == "update":
            for r in hit:
                r.update(self.data)
        if self.count is not None:
            hit = hit[: self.count]
        return SimpleNamespace(data=[dict(r) for r in hit])


class Table:
    def __init__(self, store, name): self.store, self.name = store, name
    def select(self, *a): return Query(self.store, self.name).select(*a)
    def insert(self, data): return Query(self.store, self.name, "insert", data)
    def update(self, data): return Query(self.store, self.name, "update", data)


class Store:
    def __init__(self, nodes=None):
        self.tables: dict[str, list[dict[str, Any]]] = {"nodes": nodes or []}
        self.storage = SimpleNamespace(from_=lambda _bucket: SimpleNamespace(create_signed_url=lambda path, _s: {"signedURL": f"https://storage/{path}"}))

    def table(self, name): return Table(self, name)


class Model:
    def __init__(self, *replies):
        self.replies, self.prompts = list(replies), []
        self.usage = {"input": 0, "output": 0, "calls": 0}

    def complete_text(self, system, user):
        self.prompts.append((system, user))
        self.usage["input"] += 100
        self.usage["output"] += 40
        return self.replies.pop(0)


PAGE = [{"id": 1, "kind": "page", "title": "Map", "content_md": "map material"}]


def ctx(role="admin", store=None):
    return Context(user_id="u", email=None, profile={"role": role, "approved": True}, client=store or Store(list(PAGE)))


def run(name, context, args):
    return invoke(get_action(name), context, args)


def test_the_plan_is_checked_by_the_real_parser_and_saved_as_a_job(monkeypatch):
    model = Model(GOOD)
    monkeypatch.setattr(video, "get_llm", lambda: model)
    context = ctx()
    result = run("plan_educational_video", context, {"node_id": 1, "subject": "programming"})
    assert result["status"] == "planned" and result["title"] == "Map"
    assert result["narrations"] == ["Map transforms every element.", "Here each number is doubled."]
    assert result["usage"] == {"input": 100, "output": 40, "attempts": 1}
    assert context.client.tables["video_jobs"][0]["source"] == GOOD
    # The system prompt is the catalogue of the subject, generated from the same library.
    assert "Transform(input: string[]" in model.prompts[0][0] and "Beat(say: string" in model.prompts[0][0]


def test_errors_go_back_to_the_model_and_a_fixed_plan_is_accepted(monkeypatch):
    model = Model(BAD, GOOD)
    monkeypatch.setattr(video, "get_llm", lambda: model)
    result = run("plan_educational_video", ctx(), {"node_id": 1, "subject": "programming"})
    assert result["usage"]["attempts"] == 2
    second_user = model.prompts[1][1]
    assert "cannot keep its place between beats" in second_user and BAD in second_user


def test_a_plan_that_never_passes_is_a_502_naming_the_problem(monkeypatch):
    monkeypatch.setattr(video, "get_llm", lambda: Model(BAD, BAD, BAD))
    with pytest.raises(HTTPException) as error:
        run("plan_educational_video", ctx(), {"node_id": 1})
    assert error.value.status_code == 502 and "Image" in error.value.detail and "3 tries" in error.value.detail


def test_only_an_admin_plans_and_the_page_needs_material(monkeypatch):
    monkeypatch.setattr(video, "get_llm", lambda: Model(GOOD))
    with pytest.raises(HTTPException) as error:
        run("plan_educational_video", ctx("student"), {"node_id": 1})
    assert error.value.status_code == 403
    empty = Store([{"id": 1, "kind": "page", "title": "x", "content_md": ""}])
    with pytest.raises(HTTPException) as error:
        run("plan_educational_video", ctx(store=empty), {"node_id": 1})
    assert error.value.status_code == 422


def _planned(store):
    return jobs.create(store, user_id="u", node_id=1, subject="general", title="T", source=GOOD, status="planned", stage="plan")


def test_render_queues_once_and_follows_the_state():
    store = Store(list(PAGE))
    job = _planned(store)
    context = ctx(store=store)
    assert run("render_educational_video", context, {"job_id": job["id"]})["status"] == "queued"
    with pytest.raises(HTTPException) as error:  # already queued
        run("render_educational_video", context, {"job_id": job["id"]})
    assert error.value.status_code == 409
    assert run("get_video_job", context, {"job_id": job["id"]})["status"] == "queued"


def test_the_line_is_bounded(monkeypatch):
    store = Store(list(PAGE))
    for _ in range(jobs.MAX_QUEUE):
        row = _planned(store)
        jobs.queue(store, row["id"])
    extra = _planned(store)
    with pytest.raises(HTTPException) as error:
        run("render_educational_video", ctx(store=store), {"job_id": extra["id"]})
    assert error.value.status_code == 409 and "full line" in error.value.detail


def test_the_worker_takes_the_oldest_queued_job_once():
    store = Store(list(PAGE))
    first, second = _planned(store), _planned(store)
    jobs.queue(store, first["id"])
    jobs.queue(store, second["id"])
    taken = jobs.claim(store)
    assert taken["id"] == first["id"] and taken["status"] == "rendering"
    assert jobs.claim(store)["id"] == second["id"]
    assert jobs.claim(store) is None


def test_a_done_job_carries_a_link_and_a_failed_one_can_be_queued_again():
    store = Store(list(PAGE))
    job = _planned(store)
    jobs.queue(store, job["id"])
    jobs.claim(store)
    jobs.finish(store, job["id"], video_path="jobs/1.mp4", duration=12.5, size=1000, stages={"voice": {}})
    assert run("get_video_job", ctx(store=store), {"job_id": job["id"]})["url"] == "https://storage/jobs/1.mp4"
    other = _planned(store)
    jobs.queue(store, other["id"])
    jobs.claim(store)
    jobs.fail(store, other["id"], "no voice")
    assert run("get_video_job", ctx(store=store), {"job_id": other["id"]})["error"] == "no voice"
    assert run("render_educational_video", ctx(store=store), {"job_id": other["id"]})["status"] == "queued"
