from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import HTTPException
from postgrest.exceptions import APIError

from app.actions import get_action, video
from app.actions.registry import invoke
from app.auth import Context
from app.files import BUCKET as FILES_BUCKET, MAX_FILE_BYTES
from app.video import jobs
from app.video.jobs import BUCKET as VIDEOS_BUCKET

DATA = b"\x00\x00\x00\x18ftypmp42" + b"x" * 200


class Query:
    def __init__(self, client, table, op="select", data=None):
        self.client, self.table, self.op, self.data = client, table, op, data
        self.filters: list[tuple[str, str, Any]] = []
        self.limit_n: int | None = None
        self.order_by: str | None = None

    def select(self, *_a):
        return self

    def eq(self, column, value):
        self.filters.append(("eq", column, value))
        return self

    def in_(self, column, values):
        self.filters.append(("in", column, list(values)))
        return self

    def order(self, column, *_a, **_k):
        self.order_by = column
        return self

    def limit(self, n):
        self.limit_n = n
        return self

    def delete(self):
        self.op = "delete"
        return self

    def _rows(self):
        return self.client.tables.setdefault(self.table, [])

    def _hit(self, row):
        return all(
            (row.get(c) == v) if k == "eq" else (row.get(c) in v) for k, c, v in self.filters
        )

    def execute(self):
        rows = self._rows()
        if self.op == "insert":
            saved = {"id": max((r.get("id") or 0 for r in rows), default=0) + 1, **self.data}
            rows.append(saved)
            return SimpleNamespace(data=[dict(saved)])
        hit = [r for r in rows if self._hit(r)]
        if self.order_by:
            hit.sort(key=lambda r: (r.get(self.order_by) or 0, r.get("id") or 0))
        if self.limit_n is not None:
            hit = hit[: self.limit_n]
        if self.op == "update":
            for row in hit:
                row.update(self.data)
            return SimpleNamespace(data=[dict(r) for r in hit])
        if self.op == "delete":
            for row in hit:
                rows.remove(row)
            return SimpleNamespace(data=[dict(r) for r in hit])
        return SimpleNamespace(data=[dict(r) for r in hit])


class Table:
    def __init__(self, client, name):
        self.client, self.name = client, name

    def select(self, *a):
        return Query(self.client, self.name).select(*a)

    def insert(self, data):
        return Query(self.client, self.name, "insert", data)

    def update(self, data):
        return Query(self.client, self.name, "update", data)

    def delete(self):
        return Query(self.client, self.name, "delete")


class Bucket:
    def __init__(self):
        self.objects: dict[str, bytes] = {}
        self.removed: list[str] = []
        self.options: dict[str, dict[str, Any]] = {}

    def upload(self, path, data, options=None):
        self.objects[path] = data
        self.options[path] = options or {}

    def download(self, path):
        if path not in self.objects:
            raise Exception("Object not found")
        return self.objects[path]

    def remove(self, paths):
        self.removed.extend(paths)
        for path in paths:
            self.objects.pop(path, None)

    def create_signed_url(self, path, seconds, options=None):
        return {"signedURL": f"https://storage/{path}"}


NODES = [
    {"id": 1, "parent_id": None, "kind": "section", "route_kind": "route", "title": "Course", "position": 0},
    {"id": 2, "parent_id": 1, "kind": "section", "route_kind": "group", "title": "Group", "position": 0},
    {"id": 3, "parent_id": 2, "kind": "section", "route_kind": "topic", "title": "Topic", "position": 0},
    {"id": 4, "parent_id": None, "kind": "page", "route_kind": None, "title": "Page", "position": 0},
]


class Client:
    def __init__(self, *, objects=None, missing: set[str] | None = None):
        self.tables: dict[str, list[dict[str, Any]]] = {
            "nodes": [dict(n) for n in NODES],
            "files": [],
            "route_videos": [],
            "video_jobs": [],
        }
        self.buckets = {FILES_BUCKET: Bucket(), VIDEOS_BUCKET: Bucket()}
        self.buckets[VIDEOS_BUCKET].objects.update(objects or {})
        self.missing = missing or set()
        self.storage = SimpleNamespace(from_=self._bucket)

    def _bucket(self, name):
        return self.buckets[name]

    def table(self, name):
        if name in self.missing:
            raise APIError({"code": "PGRST205", "message": f"Could not find the table '{name}' in the schema cache"})
        return Table(self, name)


def _done_job(client, **overrides):
    job = jobs.create(
        client,
        user_id="u",
        node_id=3,
        subject="general",
        title="Map transforms",
        instruction="",
        source="root = Video()",
        status="planned",
        stage="plan",
        usage={},
    )
    values = {
        "status": "done",
        "stage": "done",
        "video_path": f"jobs/{job['id']}/lesson.mp4",
        "duration_seconds": 42.5,
        "size_bytes": len(DATA),
    }
    values.update(overrides)
    if "video_path" in values and values["video_path"]:
        client.buckets[VIDEOS_BUCKET].objects.setdefault(values["video_path"], DATA)
    client.table("video_jobs").update(values).eq("id", job["id"]).execute()
    return jobs.get(client, job["id"])


def ctx(client, role="admin"):
    return Context(
        user_id="a1", email=None, profile={"id": "a1", "role": role, "approved": True}, client=client
    )


def publish(client, job, node_id=3, role="admin"):
    return invoke(get_action("publish_educational_video"), ctx(client, role), {"job_id": job["id"], "node_id": node_id})


def test_publishing_copies_the_mp4_and_places_it_on_the_node():
    client = Client()
    job = _done_job(client)
    placed = publish(client, job)
    assert placed["node_id"] == 3 and placed["file_id"] == 1
    assert placed["title"] == "Map transforms" and placed["name"] == "Map transforms.mp4"
    assert placed["duration_seconds"] == 42.5 and placed["size"] == len(DATA)
    assert placed["mime"] == "video/mp4" and placed["position"] == 0

    [file] = client.tables["files"]
    assert file["node_id"] == 3 and file["note_id"] is None and file["user_id"] == "a1"
    assert file["name"] == "Map transforms.mp4" and file["mime"] == "video/mp4" and file["size"] == len(DATA)
    assert file["path"].startswith("nodes/3/") and file["path"].endswith(".mp4")

    files_bucket = client.buckets[FILES_BUCKET]
    assert files_bucket.objects[file["path"]] == DATA
    upload_options = files_bucket.options[file["path"]]
    assert upload_options["content-type"] == "video/mp4" and upload_options["upsert"] == "false"
    # The original stays in the private videos bucket.
    assert client.buckets[VIDEOS_BUCKET].objects[job["video_path"]] == DATA

    [link] = client.tables["route_videos"]
    assert link == {
        **link,
        "node_id": 3,
        "file_id": 1,
        "title": "Map transforms",
        "duration_seconds": 42.5,
        "position": 0,
    }
    # A second publish of another job goes after the first on the node.
    other = _done_job(client, title="Second", video_path="jobs/2/lesson.mp4")
    second = publish(client, other)
    assert second["position"] == 1 and second["file_id"] == 2


def test_publishing_is_an_admin_action_that_needs_confirmation_and_is_offered_to_models():
    action = get_action("publish_educational_video")
    assert action.min_role == "admin" and action.requires_confirmation
    assert action.tool and action.mcp and not action.read_only
    client = Client()
    job = _done_job(client)
    with pytest.raises(HTTPException) as error:
        publish(client, job, role="student")
    assert error.value.status_code == 403
    assert client.tables["files"] == [] and client.tables["route_videos"] == []


def test_only_a_done_job_can_be_published():
    client = Client()
    planned = jobs.create(
        client, user_id="u", node_id=3, subject="general", title="T", source="x",
        status="planned", stage="plan", usage={},
    )
    failed = jobs.create(
        client, user_id="u", node_id=3, subject="general", title="F", source="x",
        status="failed", stage="render", error="no voice", usage={},
    )
    for job in (planned, failed):
        with pytest.raises(HTTPException) as error:
            publish(client, job)
        assert error.value.status_code == 409 and "finished" in error.value.detail
    with pytest.raises(HTTPException) as error:
        publish(client, {"id": 999})
    assert error.value.status_code == 404
    assert client.tables["files"] == [] and client.buckets[FILES_BUCKET].objects == {}


def test_the_target_must_be_a_course_group_or_topic():
    client = Client()
    job = _done_job(client)
    for node_id in (4, 999):
        with pytest.raises(HTTPException) as error:
            publish(client, job, node_id=node_id)
        assert error.value.status_code == 422 and "course, a group or a topic" in error.value.detail
    assert client.tables["files"] == []


def test_a_video_over_the_files_limit_is_refused_before_anything_is_copied():
    client = Client()
    job = _done_job(client, size_bytes=MAX_FILE_BYTES + 1)
    with pytest.raises(HTTPException) as error:
        publish(client, job)
    assert error.value.status_code == 413 and "20 MB" in error.value.detail
    assert client.buckets[FILES_BUCKET].objects == {} and client.tables["files"] == []

    big = Client()
    big_job = _done_job(big, size_bytes=10)
    big.buckets[VIDEOS_BUCKET].objects[big_job["video_path"]] = b"x" * (MAX_FILE_BYTES + 1)
    with pytest.raises(HTTPException) as error:
        publish(big, big_job)
    assert error.value.status_code == 413
    assert big.buckets[FILES_BUCKET].objects == {}


def test_a_missing_rendered_file_is_a_clear_502():
    client = Client()
    job = _done_job(client)
    client.buckets[VIDEOS_BUCKET].objects.clear()
    with pytest.raises(HTTPException) as error:
        publish(client, job)
    assert error.value.status_code == 502 and "render it again" in error.value.detail


def test_a_failed_placement_leaves_no_file_behind():
    client = Client(missing={"route_videos"})
    job = _done_job(client)
    with pytest.raises(HTTPException) as error:
        publish(client, job)
    assert error.value.status_code == 503
    assert client.tables["files"] == []
    assert client.buckets[FILES_BUCKET].objects == {}
    assert job["video_path"] in client.buckets[VIDEOS_BUCKET].objects


def test_the_file_name_is_clean_and_the_title_defaults_to_the_file_name():
    client = Client()
    job = _done_job(client, title="A/B: what? <beans>")
    placed = publish(client, job)
    assert placed["name"].endswith(".mp4") and "/" not in placed["name"] and "<" not in placed["name"]
    assert client.tables["files"][0]["name"] == placed["name"]

    unnamed = Client()
    empty = _done_job(unnamed, title="   ")
    for node in unnamed.tables["nodes"]:
        if node["id"] == 3:
            node["route_kind"] = "topic"
    placed = publish(unnamed, empty)
    assert placed["name"] == f"lesson-{empty['id']}.mp4"
    assert placed["title"] == f"lesson-{empty['id']}.mp4"
