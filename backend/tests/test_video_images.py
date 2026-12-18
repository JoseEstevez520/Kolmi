"""Images for educational videos: sources, licences, downloading and choosing with context.

Everything here runs on fakes (httpx.MockTransport, an in-memory store) and touches no network.
"""

from __future__ import annotations

import json
import struct
import zlib
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest

from app.actions import get_action, video as video_action
from app.actions.registry import invoke
from app.agents import video as video_agent
from app.auth import Context
from app.video import images, jobs, render, validate, worker
from tests.test_video_plan import Store


# --- image bytes -------------------------------------------------------------------------


def _png(width, height):
    signature = b"\x89PNG\r\n\x1a\n"
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)

    def chunk(tag, payload):
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)

    return signature + chunk(b"IHDR", ihdr) + chunk(b"IEND", b"")


def _jpeg(width, height):
    def seg(marker, payload):
        return b"\xff" + bytes([marker]) + struct.pack(">H", len(payload) + 2) + payload

    data = b"\xff\xd8"
    data += seg(0xE0, b"JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00")
    data += seg(0xC0, struct.pack(">BHHB", 8, height, width, 3) + b"\x01\x11\x00\x02\x11\x01\x03\x11\x01")
    return data + b"\xff\xd9"


def _webp(width, height):
    payload = b"\x2f" + struct.pack("<I", (width - 1) | ((height - 1) << 14))
    chunk = b"VP8L" + struct.pack("<I", len(payload)) + payload
    body = b"WEBP" + chunk
    return b"RIFF" + struct.pack("<I", len(body)) + body


def _candidate(image_id, origin="commons", **overrides):
    base = dict(
        id=image_id, title="T", description="a thing", width=100, height=80, mime="image/jpeg",
        license="CC BY-SA 4.0", author="Ana", page_url="https://p", thumb_url="https://t.jpg",
        origin=origin,
    )
    base.update(overrides)
    return images.Candidate(**base)


# --- licences ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    "text, expected",
    [
        ("CC BY-SA 4.0", "CC BY-SA 4.0"),
        ("CC BY 3.0", "CC BY 3.0"),
        ("CC0", "CC0"),
        ("Public domain", "Public domain"),
        ("PD-old-100", "Public domain"),
        ("CC BY-NC", ""),
        ("CC BY-ND", ""),
        ("CC BY-NC-SA 4.0", ""),
        ("All rights reserved", ""),
        ("Copyright", ""),
        ("", ""),
    ],
)
def test_license_filtering(text, expected):
    assert images.normalize_license(text) == expected


def test_author_and_description_have_html_stripped():
    assert images._plain('<a href="u">Ana <i>M.</i></a> &amp; co') == "Ana M. & co"


# --- header sniffing and size limits -----------------------------------------------------


@pytest.mark.parametrize(
    "make, mime",
    [(_png, "image/png"), (_jpeg, "image/jpeg"), (_webp, "image/webp")],
)
def test_sniff_reads_the_dimensions_from_the_header(make, mime):
    assert images.sniff(make(320, 240)) == (mime, (320, 240))


def test_sniff_refuses_other_bytes():
    assert images.sniff(b"GIF89a" + b"x" * 100) is None
    assert images.sniff(b"<html>not an image</html>") is None
    assert images.sniff(b"") is None


def test_validate_image_enforces_size_and_pixels():
    assert images.validate_image(_png(10, 10)) == ("image/png", (10, 10))
    with pytest.raises(ValueError, match="not a JPEG"):
        images.validate_image(b"not an image")
    with pytest.raises(ValueError, match="at most 10"):
        images.validate_image(_png(10, 10), max_bytes=10)
    with pytest.raises(ValueError, match="too large"):
        images.validate_image(_png(10000, 5000))


# --- downloading -------------------------------------------------------------------------


def _transport(content, content_type="image/png", status=200):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, content=content, headers={"content-type": content_type})

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_download_writes_the_file_with_the_real_format(tmp_path):
    client = _transport(_png(64, 32), "image/png")
    path, width, height = images.download("https://example.invalid/a", tmp_path, client)
    assert (width, height) == (64, 32) and path.suffix == ".png" and path.read_bytes().startswith(b"\x89PNG")


def test_download_refuses_a_non_image_content_type(tmp_path):
    with pytest.raises(ValueError, match="not an image"):
        images.download("https://example.invalid/x", tmp_path, _transport(b"<html>", "text/html"))


def test_download_refuses_a_body_that_is_not_an_image(tmp_path):
    with pytest.raises(ValueError, match="not a JPEG"):
        images.download("https://example.invalid/x", tmp_path, _transport(b"GIF89a" + b"y" * 20, "image/gif"))


def test_download_refuses_an_oversized_body(tmp_path):
    client = _transport(_png(64, 32), "image/png")
    with pytest.raises(ValueError, match="at most 10"):
        images.download("https://example.invalid/x", tmp_path, client, max_bytes=10)


def test_download_takes_a_candidate_or_a_url(tmp_path):
    candidate = _candidate("commons:X", thumb_url="https://example.invalid/a")
    client = _transport(_png(8, 8), "image/png")
    path, _, _ = images.download(candidate, tmp_path, client)
    assert path.exists() and path.suffix == ".png"


# --- Commons and Openverse ---------------------------------------------------------------


def _commons_page(title, mime, license_short, artist, thumb, *, width=200, height=100, description=""):
    return {
        "title": title,
        "imageinfo": [{
            "url": f"https://upload.wikimedia.org/{title}",
            "descriptionurl": f"https://commons.wikimedia.org/wiki/{title}",
            "width": width,
            "height": height,
            "mime": mime,
            "thumburl": thumb,
            "extmetadata": {
                "Artist": {"value": artist},
                "LicenseShortName": {"value": license_short},
                "ImageDescription": {"value": description},
            },
        }],
    }


COMMONS = {
    "query": {"pages": [
        _commons_page("File:Map of Europe.svg", "image/svg+xml", "CC BY-SA 4.0", '<a href="u">Ana</a>', "https://upload/thumb/europe.png", description="A map of Europe."),
        _commons_page("File:Photo.jpg", "image/jpeg", "CC0", "Bea", "https://upload/thumb/photo.jpg"),
        _commons_page("File:Nonfree.jpg", "image/jpeg", "CC BY-NC", "Cy", "https://upload/thumb/nonfree.jpg"),
        _commons_page("File:Tiff.tiff", "image/tiff", "CC BY", "Dee", "https://upload/thumb/tiff.jpg"),
        _commons_page("File:Nolicence.jpg", "image/jpeg", "", "E", "https://upload/thumb/nolicence.jpg"),
    ]},
}


def _json_transport(payload):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=payload)

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_commons_parsing_keeps_only_free_raster_results():
    client = _json_transport(COMMONS)
    found = images.search_commons("map of europe", 10, client)
    ids = [c.id for c in found]
    assert "commons:Map of Europe.svg" in ids and "commons:Photo.jpg" in ids
    assert not any(c.id.endswith("Nonfree.jpg") or c.id.endswith("Tiff.tiff") or c.id.endswith("Nolicence.jpg") for c in found)
    svg = next(c for c in found if c.id == "commons:Map of Europe.svg")
    assert svg.mime == "image/png" and svg.thumb_url == "https://upload/thumb/europe.png"
    assert svg.author == "Ana" and svg.license == "CC BY-SA 4.0" and svg.description == "A map of Europe."
    assert svg.width == 200 and svg.height == 100


OPENVERSE = {
    "results": [
        {"id": "abc-123", "title": "A photo", "url": "https://example.invalid/a.jpg", "creator": "Zed", "license": "by-sa", "license_version": "4.0", "foreign_landing_url": "https://openverse.org/a", "width": 800, "height": 600},
        {"id": "def-456", "title": "Public domain", "url": "https://example.invalid/b.png", "creator": "Wye", "license": "pdm", "license_version": None, "foreign_landing_url": "https://openverse.org/b", "width": 100, "height": 100},
        {"id": "ghi-789", "title": "Non-commercial", "url": "https://example.invalid/c.jpg", "creator": "X", "license": "by-nc", "license_version": "4.0", "foreign_landing_url": "https://openverse.org/c", "width": 10, "height": 10},
    ],
}


def test_openverse_parsing_maps_licenses_and_ids():
    found = images.search_openverse("photo", 10, _json_transport(OPENVERSE))
    assert [c.id for c in found] == ["openverse:abc-123", "openverse:def-456"]
    assert found[0].license == "CC BY-SA 4.0" and found[0].author == "Zed" and found[0].page_url == "https://openverse.org/a"
    assert found[1].license == "Public domain"


# --- course images -----------------------------------------------------------------------


class _FilesBucket:
    def __init__(self, objects=None):
        self.objects = dict(objects or {})
        self.signed = []

    def download(self, path):
        return self.objects[path]

    def create_signed_url(self, path, seconds, options=None):
        self.signed.append(path)
        return {"signedURL": f"https://storage/{path}"}


class _CourseClient:
    def __init__(self, files, objects):
        self.files = files
        self.bucket = _FilesBucket(objects)
        self.storage = SimpleNamespace(from_=lambda _name: self.bucket)

    def table(self, name):
        assert name == "files"
        return self

    def select(self, *a):
        return self

    def in_(self, column, values):
        return self

    def order(self, *a):
        return self

    def execute(self):
        return SimpleNamespace(data=[dict(r) for r in self.files])


def test_course_images_reads_files_and_sniffs_dimensions():
    png = _png(30, 20)
    client = _CourseClient(
        files=[
            {"id": 7, "name": "photo.png", "size": len(png), "mime": "image/png", "path": "nodes/1/photo.png"},
            {"id": 8, "name": "notes.pdf", "size": 100, "mime": "application/pdf", "path": "nodes/1/notes.pdf"},
        ],
        objects={"nodes/1/photo.png": png},
    )
    found = images.course_images(client, [1])
    assert [c.id for c in found] == ["file:7"]
    assert found[0].license == "course material" and found[0].author == "course material"
    assert (found[0].width, found[0].height) == (30, 20)
    assert found[0].page_url == "nodes/1/photo.png"
    assert found[0].thumb_url == "https://storage/nodes/1/photo.png"


# --- choosing with context ---------------------------------------------------------------


class _LLM:
    def __init__(self, queries):
        self.queries = queries
        self.calls = []

    def complete_json(self, system, user):
        self.calls.append(user)
        return {"queries": self.queries}


def test_find_images_queries_sources_and_the_vision_pass_rejects_one(monkeypatch):
    llm = _LLM(["photosynthesis", "fotosíntesis"])
    seen = []

    def vision(topic, candidate):
        seen.append(candidate.id)
        return {"ok": candidate.id != "commons:bad", "note": ""}

    monkeypatch.setattr(images, "RATE_LIMIT_PAUSE", 0)
    monkeypatch.setattr(images, "DOWNLOAD_PAUSE", 0)
    monkeypatch.setattr(images, "descendant_ids", lambda client, nid: [nid])
    monkeypatch.setattr(images, "course_images", lambda client, node_ids: [])
    monkeypatch.setattr(images, "search_commons", lambda q, lim, c=None: [_candidate("commons:a"), _candidate("commons:bad"), _candidate("commons:c")])
    monkeypatch.setattr(images, "search_openverse", lambda q, lim, c=None: [])

    found = video_agent.find_images(llm, vision, None, 1, "Photosynthesis", "plants make food")
    assert [c.id for c in found] == ["commons:a", "commons:c"]
    assert seen == ["commons:a", "commons:bad", "commons:c"]


def test_find_images_returns_nothing_when_no_image_would_help(monkeypatch):
    llm = _LLM([])
    called = []
    monkeypatch.setattr(images, "search_commons", lambda *a, **k: called.append("commons"))
    assert video_agent.find_images(llm, None, None, 1, "T", "a programming page") == []
    assert called == []


# --- validate_plan passes images through -------------------------------------------------


class _MiniCtx:
    def __init__(self):
        self.calls = []

    def eval(self, code, timeout=None):
        self.calls.append(code)
        if "videoKit.validate" in code:
            return json.dumps({"ok": True, "title": "T", "says": [], "seconds": 0, "errors": []})
        return None

    def close(self):
        pass


def test_validate_plan_passes_images_as_a_third_argument(monkeypatch):
    ctx = _MiniCtx()
    monkeypatch.setattr("py_mini_racer.MiniRacer", lambda: ctx)
    validate.validate_plan("root = Video()", "general", images=["commons:X"])
    call = [c for c in ctx.calls if "videoKit.validate" in c][0]
    # the bundle JSON.parses its third argument, so it has to reach it as a string, not an object
    assert '"{\\"images\\": [\\"commons:X\\"]}"' in call


def test_validate_plan_without_images_keeps_two_arguments(monkeypatch):
    ctx = _MiniCtx()
    monkeypatch.setattr("py_mini_racer.MiniRacer", lambda: ctx)
    validate.validate_plan("root = Video()", "general")
    call = [c for c in ctx.calls if "videoKit.validate" in c][0]
    assert '"images"' not in call


# --- plan_video with images --------------------------------------------------------------


def _good_plan(image_id="commons:X"):
    return (
        'root = Video("T", [s])\n'
        's = Screen("S", [b])\n'
        f'b = Beat("Hi.", [Image("{image_id}", "the picture")])'
    )


def test_plan_video_lists_the_images_and_records_the_ones_used(monkeypatch):
    candidate = _candidate("commons:X", description="a map")
    prompts = []

    def complete_text(system, user):
        prompts.append(user)
        return _good_plan()

    seen_images = None

    def fake_validate(source, subject, images=None):
        nonlocal seen_images
        seen_images = images
        return {"ok": True, "title": "T", "says": ["Hi."], "seconds": 10, "errors": []}

    monkeypatch.setattr(video_agent, "validate_plan", fake_validate)
    llm = SimpleNamespace(complete_text=complete_text, usage={"input": 1, "output": 2})
    result = video_agent.plan_video(llm, title="T", content="c", instruction="", subject="general", images=[candidate])
    assert seen_images == ["commons:X"]
    assert [c.id for c in result.images] == ["commons:X"]
    assert "Images you may use:" in prompts[0]
    assert "commons:X | T | a map | CC BY-SA 4.0 | 100x80" in prompts[0]


def test_plan_video_corrects_an_invented_id(monkeypatch):
    candidate = _candidate("commons:X")
    responses = [_good_plan("commons:madeup"), _good_plan("commons:X")]
    results = [
        {"ok": False, "errors": [{"where": "plan", "message": 'Unknown image "commons:madeup"; use one of: commons:X'}], "says": [], "seconds": 0, "title": ""},
        {"ok": True, "title": "T", "says": ["Hi."], "seconds": 10, "errors": []},
    ]

    def fake_validate(source, subject, images=None):
        return results.pop(0)

    monkeypatch.setattr(video_agent, "validate_plan", fake_validate)
    llm = SimpleNamespace(complete_text=lambda s, u: responses.pop(0), usage={"input": 1, "output": 2})
    result = video_agent.plan_video(llm, title="T", content="c", instruction="", subject="general", images=[candidate])
    assert result.attempts == 2 and [c.id for c in result.images] == ["commons:X"]


def test_plan_video_without_images_keeps_the_old_flow(monkeypatch):
    monkeypatch.setattr(video_agent, "validate_plan", lambda source, subject, images=None: {"ok": True, "title": "T", "says": [], "seconds": 5, "errors": []})
    llm = SimpleNamespace(complete_text=lambda s, u: 'root = Video("T", [])', usage={})
    result = video_agent.plan_video(llm, title="T", content="c", instruction="", subject="general")
    assert result.images == []


# --- render.prepare writes the images into video-data.js ---------------------------------


def test_prepare_writes_images_into_video_data(tmp_path, monkeypatch):
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<!--AUDIO-->", encoding="utf-8")
    monkeypatch.setattr(render, "dist_dir", lambda: dist)
    source = tmp_path / "src.jpg"
    source.write_bytes(b"jpeg-bytes")
    work = tmp_path / "work"
    render.prepare(
        work, source="root = Video()", subject="general", starts=[0.0], total=1.0,
        images={"commons:X": {"path": source, "credit": "Image: Ana, CC BY-SA 4.0, Wikimedia Commons", "width": 100, "height": 50}},
    )
    raw = (work / "video-data.js").read_text(encoding="utf-8")
    data = json.loads(raw[len("window.__VIDEO__ = ") : -1])
    assert data["images"] == {"commons:X": {"src": "images/1.jpg", "credit": "Image: Ana, CC BY-SA 4.0, Wikimedia Commons", "width": 100, "height": 50}}
    assert (work / "images" / "1.jpg").read_bytes() == b"jpeg-bytes"


# --- the worker's image handling ---------------------------------------------------------


class _Bucket:
    def __init__(self, objects=None):
        self.objects = dict(objects or {})
        self.uploaded = {}
        self.downloads = []

    def upload(self, path, data, options=None):
        self.objects[path] = data
        self.uploaded[path] = options or {}

    def download(self, path):
        self.downloads.append(path)
        return self.objects[path]

    def create_signed_url(self, path, seconds, options=None):
        return {"signedURL": f"https://storage/{path}"}


class _Storage:
    def __init__(self, files_objects=None):
        self.buckets = {"videos": _Bucket(), "files": _Bucket(files_objects)}

    def from_(self, name):
        return self.buckets[name]


def _image_store(png, meta):
    store = Store()
    store.tables["settings"] = [{"id": 1, "class_language": "en"}]
    store.storage = _Storage(files_objects={"nodes/1/photo.png": png})
    job = jobs.create(
        store, user_id="u", node_id=1, subject="general", title="T", source="root = Video()",
        status="queued", stage="queued", queued_at="2026-12-17T00:00:00+00:00", stages={"images": meta},
    )
    return store, jobs.claim(store)


def test_images_for_render_downloads_a_course_image_and_stores_it(tmp_path):
    png = _png(20, 10)
    meta = {"file:7": {"origin": "course", "download_url": "nodes/1/photo.png", "width": 20, "height": 10, "license": "course material", "author": "course material"}}
    store, job = _image_store(png, meta)
    local = worker._images_for_render(store, job["id"], meta, tmp_path / "work")
    assert local["file:7"]["path"].suffix == ".png" and local["file:7"]["credit"] == "From the course material"
    assert local["file:7"]["width"] == 20 and local["file:7"]["height"] == 10
    assert meta["file:7"]["ext"] == "png"
    videos = store.storage.buckets["videos"]
    assert videos.objects[f"jobs/{job['id']}/images/1.png"] == png
    assert videos.uploaded[f"jobs/{job['id']}/images/1.png"]["content-type"] == "image/png"


def test_images_for_render_prefers_the_stored_copy(tmp_path):
    png = _png(20, 10)
    meta = {"file:7": {"origin": "course", "download_url": "nodes/1/photo.png", "width": 20, "height": 10, "ext": "png", "license": "course material", "author": "course material"}}
    store, job = _image_store(png, meta)
    store.storage.buckets["videos"].objects[f"jobs/{job['id']}/images/1.png"] = png
    store.storage.buckets["files"].objects.clear()  # a re-download would now fail
    local = worker._images_for_render(store, job["id"], meta, tmp_path / "work")
    assert local["file:7"]["path"].read_bytes() == png
    assert store.storage.buckets["files"].downloads == []  # the stored copy was used


def test_a_broken_image_fails_the_job_naming_the_id(monkeypatch, tmp_path):
    meta = {"file:7": {"origin": "course", "download_url": "nodes/1/photo.png", "width": 20, "height": 10, "license": "course material", "author": "course material"}}
    store, job = _image_store(b"not an image", meta)
    monkeypatch.setattr(worker, "validate_plan", lambda source, subject, images=None: {"ok": True, "says": ["Hi."], "subtitles": False})
    worker.run_job(store, job, None, tmp_path)
    row = jobs.get(store, job["id"])
    assert row["status"] == "failed" and "file:7" in row["error"]


# --- the action stores the images the plan uses ------------------------------------------


def test_the_action_stores_the_images_the_plan_uses(monkeypatch):
    candidate = _candidate("commons:X", origin="commons")
    monkeypatch.setattr(video_action, "find_images", lambda llm, vision, client, node_id, title, content, **kw: [candidate])

    class Model:
        usage = {"input": 0, "output": 0}

        def complete_text(self, system, user):
            return 'root = Video("T", [s])\ns = Screen("S", [b])\nb = Beat("Hi.", [Image("commons:X", "x")])'

    monkeypatch.setattr(video_action, "get_llm", lambda: Model())
    monkeypatch.setattr(video_agent, "validate_plan", lambda source, subject, images=None: {"ok": True, "title": "T", "says": ["Hi."], "seconds": 5, "errors": []})

    store = Store([{"id": 1, "kind": "page", "title": "T", "content_md": "material"}])
    context = Context(user_id="u", email=None, profile={"role": "admin", "approved": True}, client=store)
    result = invoke(get_action("plan_educational_video"), context, {"node_id": 1})
    assert result["status"] == "planned"
    stored = store.tables["video_jobs"][0]["stages"]["images"]["commons:X"]
    assert stored == {
        "title": "T", "description": "a thing", "width": 100, "height": 80, "mime": "image/jpeg",
        "license": "CC BY-SA 4.0", "author": "Ana", "page_url": "https://p",
        "download_url": "https://t.jpg", "origin": "commons",
    }


def test_validate_plan_accepts_the_image_list_through_the_real_bundle():
    source = (
        'root = Video("The Forum", [s])\n'
        's = Screen("The Forum", [b1])\n'
        'photo = Image("commons:Roman Forum.jpg", "The Forum")\n'
        'b1 = Beat("The Forum was the heart of Rome.", [photo])\n'
    )
    ok = validate.validate_plan(source, "educational", images=["commons:Roman Forum.jpg"])
    assert ok["ok"], ok["errors"]
    bad = validate.validate_plan(source, "educational", images=["commons:Other.jpg"])
    assert not bad["ok"] and "Other.jpg" in json.dumps(bad["errors"])


def test_a_long_creator_is_cut_to_fit_the_credit_line():
    long = "<b>This photo</b> was taken by a Wikimedia Commons user " + "who wrote a lot " * 20
    cut = images._author(long)
    assert len(cut) <= 44 and "…" not in cut and "<" not in cut
    assert images._author("Ana Pérez") == "Ana Pérez"
    assert images._author("Alvaro qc by the origonal work of…") == "Alvaro qc"
    assert images._author("Chloroplast-new.jpg : User:Ollin") == "Ollin"
    assert images._author("Ana Pérez, derivative work: Luis…") == "Ana Pérez,"[:-1]


def test_a_diagram_labelled_in_another_language_is_left_out(monkeypatch):
    llm = _LLM(["animal cell"])
    llm.complete_json = lambda system, user: {"queries": ["animal cell"], "language": "es"}
    asked = []

    def vision(topic, candidate, language=""):
        asked.append(language)
        return {"ok": candidate.id != "commons:english", "note": "labels are in en"}

    monkeypatch.setattr(images, "RATE_LIMIT_PAUSE", 0)
    monkeypatch.setattr(images, "DOWNLOAD_PAUSE", 0)
    monkeypatch.setattr(images, "descendant_ids", lambda client, nid: [nid])
    monkeypatch.setattr(images, "course_images", lambda client, node_ids: [])
    monkeypatch.setattr(images, "search_commons", lambda q, lim, c=None: [_candidate("commons:english"), _candidate("commons:photo")])
    monkeypatch.setattr(images, "search_openverse", lambda q, lim, c=None: [])
    found = video_agent.find_images(llm, vision, None, 1, "La célula", "texto")
    assert [c.id for c in found] == ["commons:photo"] and asked == ["es", "es"]


def test_the_judge_rejects_words_in_another_language_but_keeps_a_wordless_photo(monkeypatch):
    class Settings:
        vision_model, vision_base_url, vision_api_key, llm_api_key, llm_base_url = "m", "http://x", "k", "k", "http://x"

    monkeypatch.setattr("app.config.get_settings", lambda: Settings())
    monkeypatch.setattr(images, "download", lambda c, d: (_write(d), 1, 1))

    def reply(text_language):
        class Resp:
            choices = [type("C", (), {"message": type("M", (), {"content": json.dumps({"ok": True, "note": "fine", "text_language": text_language})})()})()]

        class Completions:
            def create(self, **kw):
                return Resp()

        class Client:
            def __init__(self, **kw):
                self.chat = type("Chat", (), {"completions": Completions()})()

        return Client

    for lang, expected in (("en", False), ("none", True), ("es", True)):
        monkeypatch.setattr("openai.OpenAI", reply(lang))
        assert images.judge_image("t", _candidate("commons:x"), "es")["ok"] is expected, lang


def _write(directory):
    path = directory / "x.png"
    path.write_bytes(b"\x89PNG\r\n\x1a\n")
    return path


def test_a_429_from_the_image_host_is_retried_after_the_wait_it_asks_for(monkeypatch, tmp_path):
    slept = []
    monkeypatch.setattr(images.time, "sleep", lambda s: slept.append(s))
    calls = {"n": 0}

    def handler(request):
        calls["n"] += 1
        if calls["n"] < 3:
            return httpx.Response(429, headers={"retry-after": "2"})
        return httpx.Response(200, headers={"content-type": "image/png"}, content=_png(8, 8))

    http = httpx.Client(transport=httpx.MockTransport(handler))
    path, w, h = images.download("https://example.org/a.png", tmp_path, http)
    assert (w, h) == (8, 8) and slept == [2.0, 2.0] and path.exists()


def test_credits_drop_boilerplate_repeats_and_empty_parts():
    assert images._author("<a>This Photo was taken by Wolfgang Moroder</a>") == "Wolfgang Moroder"
    assert images._author("<span>Unknown artist</span><span>Unknown artist</span>") == "Unknown artist"
    meta = {"origin": "commons", "author": "", "license": "CC BY 2.5"}
    assert images.credit(meta) == "Image: CC BY 2.5, Wikimedia Commons"
    assert images.credit({"origin": "openverse", "author": "Ana", "license": "CC0"}) == "Image: Ana, CC0, Openverse"


def test_a_lossy_webp_header_is_read():
    # the real header of a Commons file: RIFF, size, WEBP, "VP8 ", chunk size, 3-byte frame tag, start code, 16-bit width and height
    data = b"RIFF\x9a/\x00\x00WEBPVP8 \x8e/\x00\x00\x10\xd2\x00\x9d\x01*E\x02\xe8\x01>m6\x97I$\"\xa2!!"
    assert images.sniff(data) == ("image/webp", (581, 488))


def test_a_credit_stops_where_the_boilerplate_starts():
    assert images._author("Wolfgang Moroder . Feel free to use my images with credit") == "Wolfgang Moroder"
    assert images._author("J. R. Smith") == "J. R. Smith"


# --- the page's own figures ---------------------------------------------------------------

_FIGURE = '<svg viewBox="0 0 640 300"><rect class="diagram-part" x="10" y="10" width="200" height="80" style="--diagram-color: #7c3aed"/><text class="diagram-label" x="20" y="50">Stack</text></svg>'


def _figure_source(svg=_FIGURE):
    return f'root = Page([d])\nd = Diagram("The stack", "a brief", "How calls pile up", {json.dumps(svg)})'


def test_a_diagram_of_the_page_is_offered_as_a_picture_with_its_classes_written_out():
    from app.video import drawings
    from tests.test_video_material import _client, _page

    page = _page(5, None, None, "Calls")
    page["content_web"] = _figure_source()
    found = drawings.page_drawings(_client([page]), 5)
    assert [c.id for c in found] == ["diagram:5:1"]
    drawn = found[0]
    assert drawn.origin == "page" and drawn.title == "The stack" and drawn.description == "How calls pile up"
    assert (drawn.width, drawn.height) == (640, 300)
    assert 'width="640"' in drawn.svg and ".diagram-part{" in drawn.svg and "<script" not in drawn.svg
    assert images.credit({"origin": "page"}) == ""  # the course's own drawing needs no credit


def test_a_page_without_a_drawing_or_with_a_bare_diagram_offers_nothing():
    from app.video import drawings
    from tests.test_video_material import _client, _page

    bare = _page(6, None, None, "Bare")
    bare["content_web"] = 'root = Page([d])\nd = Diagram("The stack", "a brief")'
    broken = _page(7, None, None, "Broken")
    broken["content_web"] = "root = Page(["
    assert drawings.page_drawings(_client([bare, broken]), 6) == []
    assert drawings.page_drawings(_client([bare, broken]), 7) == []


def test_images_for_render_writes_a_page_figure_as_an_svg(tmp_path):
    from app.video import drawings

    svg, w, h = drawings.themed(_FIGURE)
    meta = {"diagram:5:1": {"origin": "page", "svg": svg, "width": w, "height": h}}
    store, job = _image_store(b"", meta)
    local = worker._images_for_render(store, job["id"], meta, tmp_path / "work")
    assert local["diagram:5:1"]["path"].suffix == ".svg" and local["diagram:5:1"]["credit"] == ""
    assert store.storage.buckets["videos"].uploaded[f"jobs/{job['id']}/images/1.svg"]["content-type"] == "image/svg+xml"


def test_an_image_used_by_a_figure_card_counts_as_used():
    source = 'root = Video("T", [s])\nfig = Figure("commons:A.jpg", "Ana", "Role", "1-2")\nimg = Image("file:3", "x")'
    used = video_agent._used_image_ids(source)
    assert "commons:A.jpg" in used and "file:3" in used


def test_wide_pictures_come_first_and_tall_ones_are_left_out_when_wide_ones_exist():
    def cand(id_, w, h):
        return images.Candidate(id=id_, title=id_, description="", width=w, height=h, mime="image/jpeg", license="CC0", author="", page_url="", thumb_url="u", origin="commons")

    pool = [cand("tall", 600, 900), cand("wide", 1600, 900), cand("square", 800, 800)]
    llm = SimpleNamespace(complete_json=lambda *a, **k: {"queries": ["x"], "language": "es"})
    monkey = pytest.MonkeyPatch()
    monkey.setattr(images, "course_images", lambda *a, **k: pool)
    monkey.setattr(images, "descendant_ids", lambda *a, **k: [])
    monkey.setattr(images, "search_commons", lambda *a, **k: [])
    monkey.setattr(images, "search_openverse", lambda *a, **k: [])
    monkey.setattr(images, "RATE_LIMIT_PAUSE", 0)
    monkey.setattr(images, "DOWNLOAD_PAUSE", 0)
    try:
        kept = video_agent.find_images(llm, lambda topic, c, *a: {"ok": True}, None, 1, "T", "text")
    finally:
        monkey.undo()
    assert [c.id for c in kept] == ["wide", "square"]
