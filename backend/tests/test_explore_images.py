"""Explore's openly licensed image fallback and source attribution."""

from __future__ import annotations

import json
import time
from types import SimpleNamespace

import httpx
import pytest

from app.actions.explore import ExploreStreamParams, stream_explore
from app.explore import agent, images, monid
from app.explore import stream as explore_stream_module
from tests.test_chat_tools import _Client, _ctx
from tests.test_explore import START_PLAN, _orch
from tests.test_explore_speed import DelayedLLM


def _settings(enabled: bool = True, timeout: float = 2.0):
    return SimpleNamespace(explore_open_images=enabled, explore_open_images_timeout=timeout)


def test_wikimedia_search_returns_an_https_photo_with_attribution(monkeypatch):
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(
            200,
            json={
                "query": {
                    "pages": [
                        {
                            "index": 1,
                            "title": "File:Diagram.svg",
                            "imageinfo": [
                                {
                                    "thumburl": "https://upload.wikimedia.org/a.svg",
                                    "descriptionurl": "https://commons.wikimedia.org/wiki/File:Diagram.svg",
                                }
                            ],
                        },
                        {
                            "index": 2,
                            "title": "File:Neuron photo.jpg",
                            "imageinfo": [
                                {
                                    "thumburl": "https://upload.wikimedia.org/neuron.jpg",
                                    "descriptionurl": "https://commons.wikimedia.org/wiki/File:Neuron_photo.jpg",
                                    "extmetadata": {
                                        "Artist": {"value": "<a href='/u'>Ada Lovelace</a>"},
                                        "LicenseShortName": {"value": "CC BY-SA 4.0"},
                                        "ImageDescription": {"value": "<p>A real neuron.</p>"},
                                    },
                                }
                            ],
                        },
                    ]
                }
            },
        )

    monkeypatch.setattr(images, "get_settings", lambda: _settings())
    client = httpx.Client(transport=httpx.MockTransport(handler))
    source = images.search("neuroscience", client=client)
    assert source is not None
    assert source["image"] == "https://upload.wikimedia.org/neuron.jpg"
    assert source["url"] == "https://commons.wikimedia.org/wiki/File:Neuron_photo.jpg"
    assert source["kind"] == "image" and source["provider"] == "wikimedia"
    assert source["credit"] == "Ada Lovelace · CC BY-SA 4.0"
    assert source["snippet"] == "A real neuron."
    assert seen[0].headers["user-agent"].startswith("KolmiExplore/")
    assert "filetype:bitmap" in seen[0].url.params["gsrsearch"]


def test_wikimedia_search_is_off_when_disabled(monkeypatch):
    monkeypatch.setattr(images, "get_settings", lambda: _settings(enabled=False))
    assert images.search("neuroscience") is None


def test_sources_keep_credit_from_monid_and_normalization():
    found = agent._sources_from_output(
        {
            "results": [
                {
                    "title": "Photo",
                    "url": "https://example.com/photo",
                    "image_url": "https://cdn.example.com/photo.jpg",
                    "author": "Grace Hopper",
                }
            ]
        },
        provider="parallel",
        endpoint="/image-search",
    )
    assert found[0]["credit"] == "Grace Hopper"
    normalized = agent._normalize_sources(
        [
            {
                "title": "Photo",
                "url": "https://example.com/photo",
                "kind": "image",
                "image": "https://cdn.example.com/photo.jpg",
                "credit": "Grace Hopper · CC BY",
            }
        ]
    )
    assert normalized[0]["credit"] == "Grace Hopper · CC BY"


def test_open_image_arrives_late_without_delaying_first_content(monkeypatch):
    client = _Client()
    llm = DelayedLLM()
    monkeypatch.setattr(agent, "get_explore_llm", lambda: llm)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: llm)
    monkeypatch.setattr(monid, "get_monid", lambda: None)
    monkeypatch.setattr(explore_stream_module, "get_settings", lambda: _settings())

    finished: dict[str, float] = {}

    def slow_image(query: str, **_):
        time.sleep(0.35)
        finished["at"] = time.monotonic()
        return {
            "title": "Neuron",
            "url": "https://commons.wikimedia.org/wiki/File:Neuron.jpg",
            "kind": "image",
            "via": "wikimedia/commons",
            "provider": "wikimedia",
            "image": "https://upload.wikimedia.org/neuron.jpg",
            "snippet": "A neuron.",
            "credit": "Ada · CC BY-SA 4.0",
        }

    monkeypatch.setattr(explore_stream_module.explore_images, "search", slow_image)
    received = []
    for chunk in stream_explore(
        _ctx(client), ExploreStreamParams(gesture="start", topic="neuroscience")
    ):
        if chunk.startswith(":"):
            continue
        received.append((time.monotonic(), json.loads(chunk[6:].strip())))
    events = [event for _, event in received]
    first_token_at = next(at for at, event in received if event["type"] == "token")
    done_at = next(at for at, event in received if event["type"] == "done")
    assert done_at < finished["at"]
    assert first_token_at < finished["at"]
    update = next(event for event in events if event["type"] == "update")["view"]
    assert any(source.get("image") == "https://upload.wikimedia.org/neuron.jpg" for source in update["sources"])
    assert update["sources"][-1]["credit"] == "Ada · CC BY-SA 4.0"


def test_an_image_the_session_already_showed_is_passed_over(monkeypatch):
    monkeypatch.setattr(images, "get_settings", lambda: _settings())
    page = {
        "index": 1,
        "title": "File:Neuron.jpg",
        "imageinfo": [
            {
                "thumburl": "https://upload.wikimedia.org/neuron.jpg",
                "descriptionurl": "https://commons.wikimedia.org/wiki/File:Neuron.jpg",
            }
        ],
    }
    client = httpx.Client(
        transport=httpx.MockTransport(lambda _: httpx.Response(200, json={"query": {"pages": [page]}}))
    )
    assert images.search("neuron", client=client)["image"] == "https://upload.wikimedia.org/neuron.jpg"
    assert images.search("neuron", client=client, exclude={"https://upload.wikimedia.org/neuron.jpg"}) is None


class _Pictures:
    """A Monid that answers an image search, or a text search without any picture."""

    def __init__(self, image: str | None) -> None:
        self.image = image

    def discover(self, query: str, limit: int = 5):
        return {"items": []}

    def run(self, provider, endpoint, input, max_cost=None):
        row = {"title": "A neuron", "url": "https://example.com/neuron"}
        if self.image:
            row["image_url"] = self.image
        return {"status": "COMPLETED", "output": {"results": [row]}, "cost": 0.001, "httpStatus": 200}


def _research_with_pictures(monkeypatch, image: str | None):
    client = _Client()
    llm = DelayedLLM(
        tool_rounds=[
            [("run_tool", {"provider": "exa", "endpoint": "/search", "input": {"body": {}}})]
        ],
        tools_delay=0.3,
    )
    monkeypatch.setattr(agent, "get_explore_llm", lambda: llm)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: llm)
    monkeypatch.setattr(monid, "get_monid", lambda: _Pictures(image))
    monkeypatch.setattr(explore_stream_module, "get_settings", lambda: _settings())
    searched: list[float] = []

    def commons(query: str, **_):
        searched.append(time.monotonic())
        return None

    monkeypatch.setattr(explore_stream_module.explore_images, "search", commons)
    events = []
    for chunk in stream_explore(
        _ctx(client), ExploreStreamParams(gesture="start", topic="neuroscience")
    ):
        if not chunk.startswith(":"):
            events.append((time.monotonic(), json.loads(chunk[6:].strip())))
    return events, searched


def test_commons_waits_for_monid_research_and_steps_aside_when_it_brings_a_picture(monkeypatch):
    # No picture from Monid: Commons is asked only once the research has ended.
    events, searched = _research_with_pictures(monkeypatch, None)
    done_at = next(at for at, event in events if event["type"] == "done")
    assert len(searched) >= 1 and searched[0] > done_at

    # A picture from Monid: Commons is never asked.
    events, searched = _research_with_pictures(monkeypatch, "https://example.com/neuron.jpg")
    assert searched == []
