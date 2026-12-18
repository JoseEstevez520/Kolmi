"""The playbook's recorded outputs and the pieces built from them.

`tests/fixtures/playbook/<id>.json` holds, for every endpoint on the playbook, the input it was run
with, what it took and cost, the shape of its output and a real sample (written by
`scripts/bench_playbook.py`). The checks here use those samples, so a piece is tested against what
the tools really return and nothing touches the network.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.agents import openui
from app.explore import agent, generated, monid, playbook

FIXTURES = Path(__file__).parent / "fixtures" / "playbook"


def fixture(name: str) -> dict:
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


def run_of(name: str) -> dict:
    record = fixture(name)
    return {
        "provider": record["provider"],
        "endpoint": record["endpoint"],
        "input": record["input"],
        "output": record["sample"],
        "seconds": record["seconds"],
        "cost": record["cost"],
    }


VIEW = {"source": 'root = Page([a, b])\na = Text("intro")\nb = Text("more")', "sources": []}


def test_every_playbook_entry_was_run_for_real_and_recorded():
    entries = playbook.everything()
    assert 25 <= len(entries) <= 32
    assert len({entry.id for entry in entries}) == len(entries)
    for entry in entries:
        record = fixture(entry.id)
        assert record["ok"] is True, entry.id
        assert (record["provider"], record["endpoint"]) == (entry.provider, entry.endpoint)
        assert record["sample"] not in (None, "", [], {}), entry.id
        assert record["shape"], entry.id
        assert set(entry.input) <= {"body", "queryParams", "pathParams"}
        assert monid.normalize_input(entry.input) == entry.input
        json.dumps(entry.input)
        # The price and time on the list are what the run recorded, give or take a retry.
        assert entry.usd == pytest.approx(record["cost"], rel=0.5, abs=0.002), entry.id


def test_the_first_pass_still_sees_only_its_own_list():
    text = agent.ORCHESTRATOR_SYSTEM
    for entry in playbook.PIECES:
        assert f"{entry.provider} {entry.endpoint}" not in text
    assert playbook.known("exa", "/search")
    assert not playbook.known("anyapi", "/hackernews.search")
    assert playbook.known("anyapi", "/hackernews.search", pieces=True)
    assert "fills a voices piece" in playbook.pieces_text()


def test_the_generated_pieces_are_known_to_the_catalogue_but_not_to_the_writer():
    assert {"Voices", "Said", "Narration"} <= openui.component_names()
    assert "Voices" not in openui.full_prompt()
    assert "Narration" not in openui.gateway_prompt()


def test_the_pass_is_off_by_default(monkeypatch):
    monkeypatch.delenv("EXPLORE_GENERATED_PIECES", raising=False)
    from app.config import get_settings

    get_settings.cache_clear()
    assert generated.enabled() is False


# -- charts ----------------------------------------------------------------------------------


def _chart(values: list[float]) -> str:
    points = ", ".join('{x: "d%d", y: %s}' % (index, value) for index, value in enumerate(values))
    return f'Chart("Madrid stays mild", [ChartSeries("Max °C", [{points}])], "line", null, {{title: "°C"}}, "Open-Meteo")'


def test_a_chart_of_returned_numbers_is_built_and_placed():
    runs = [run_of("weather")]
    highs = [row["temp_max"] for row in runs[0]["output"]["rows"]]
    piece = generated.build_piece({"piece": _chart(highs), "after": "a"}, runs, VIEW)
    assert piece is not None and piece.kind == "Chart" and piece.after == "a"
    assert piece.sources[0]["receipt"]["tool"] == "crawl4ai /open-meteo/forecast"
    source = generated.place(VIEW["source"], piece)
    assert source is not None
    names = [name for name, _ in openui.statements(source)]
    assert names == ["root", "a", "b", "gen_chart"]
    root = dict(openui.statements(source))["root"]
    assert [ref.name for ref in root.args[0]] == ["a", "gen_chart", "b"]
    assert not openui.problems(source)


def test_a_chart_with_an_invented_number_is_dropped():
    runs = [run_of("weather")]
    highs = [row["temp_max"] for row in runs[0]["output"]["rows"]]
    highs[1] = 31.7
    assert generated.build_piece({"piece": _chart(highs)}, runs, VIEW) is None


def test_a_count_read_out_of_prose_is_not_data():
    article = {
        "output": {"article": {"text": "Rome built eleven aqueducts. The first, in 312 BC, ran 16 km; the last in 226 AD."}},
        "provider": "litescrape", "endpoint": "/wikipedia/article", "input": {}, "seconds": 5.0, "cost": 0.00015,
    }
    assert generated.build_piece({"piece": _chart([11, 16, 312])}, [article], VIEW) is None


def test_a_chart_needs_a_few_points_and_a_series():
    runs = [run_of("weather")]
    assert generated.build_piece({"piece": _chart([10.9, 13.3])}, runs, VIEW) is None
    assert generated.build_piece({"piece": 'Chart("x", [])'}, runs, VIEW) is None


def test_nothing_runs_nothing_is_built():
    assert generated.build_piece({"piece": _chart([1, 2, 3])}, [], VIEW) is None
    assert generated.build_piece({"piece": None}, [run_of("weather")], VIEW) is None
    assert generated.build_piece({"piece": 'Text("x")'}, [run_of("weather")], VIEW) is None
    assert generated.build_piece(None, [run_of("weather")], VIEW) is None


# -- voices ----------------------------------------------------------------------------------


def _said(text: str, who: str, href: str, where: str = "Hacker News", score: int | None = None) -> str:
    extra = f", {score}" if score is not None else ""
    return f"Said({json.dumps(text)}, {json.dumps(who)}, {json.dumps(href)}, {json.dumps(where)}{extra})"


def _voices(*said: str) -> str:
    return f'Voices("What people said", [{", ".join(said)}], "Hacker News")'


def hn_quotes() -> tuple[dict, list[dict]]:
    run = run_of("hn_comments")
    return run, run["output"]["data"]["comments"]


def test_voices_are_quoted_exactly_with_the_link_of_that_comment():
    run, comments = hn_quotes()
    first, second = comments[0], comments[1]
    answer = {
        "piece": _voices(
            _said(first["text"], first["author"], first["permalink"]),
            _said(second["text"], second["author"], second["permalink"]),
        )
    }
    piece = generated.build_piece(answer, [run], VIEW)
    assert piece is not None and piece.kind == "Voices"
    assert [source["url"] for source in piece.sources] == [first["permalink"], second["permalink"]]
    assert piece.sources[0]["receipt"]["cost"] == pytest.approx(run["cost"])
    voices = dict(openui.statements(f"v = {piece.statement}"))["v"]
    assert voices.args[1][0].args[0] == first["text"]


def test_a_quote_may_be_a_whole_sentence_out_of_a_longer_text():
    run, comments = hn_quotes()
    first = comments[0]
    sentence = "This book has been hugely helpful for me to get started in Rust."
    answer = {
        "piece": _voices(
            _said(sentence, first["author"], first["permalink"]),
            _said(comments[1]["text"], comments[1]["author"], comments[1]["permalink"]),
        )
    }
    piece = generated.build_piece(answer, [run], VIEW)
    assert piece is not None and sentence in piece.statement


def test_a_reworded_quote_is_dropped_and_too_few_left_drops_the_piece():
    run, comments = hn_quotes()
    ok = _said(comments[0]["text"], comments[0]["author"], comments[0]["permalink"])
    reworded = _said("This book helped me a lot learning Rust", comments[1]["author"], comments[1]["permalink"])
    assert generated.build_piece({"piece": _voices(ok, reworded)}, [run], VIEW) is None
    third = _said(comments[2]["text"], comments[2]["author"], comments[2]["permalink"])
    piece = generated.build_piece({"piece": _voices(ok, reworded, third)}, [run], VIEW)
    assert piece is not None and "helped me a lot" not in piece.statement


def test_a_quote_with_another_link_or_another_author_is_dropped():
    run, comments = hn_quotes()
    a, b, c = comments
    good = _said(a["text"], a["author"], a["permalink"])
    wrong_link = _said(b["text"], b["author"], a["permalink"])
    wrong_author = _said(c["text"], "someone_else", c["permalink"])
    invented_link = _said(b["text"], b["author"], "https://news.ycombinator.com/item?id=1")
    assert generated.build_piece({"piece": _voices(good, wrong_link, wrong_author, invented_link)}, [run], VIEW) is None


def test_voices_from_youtube_and_reddit_carry_their_own_links():
    youtube = run_of("youtube_comments")
    rows = youtube["output"]["rows"]
    long_rows = [row for row in rows if len(row["text"]) > 20][:2]
    answer = {
        "piece": _voices(*[_said(row["text"], row["author"]["handle"], row["url"], "YouTube") for row in long_rows])
    }
    assert generated.build_piece(answer, [youtube], VIEW) is not None
    reddit = run_of("reddit_comments")
    comment = reddit["output"]["comments"][0]
    nested = comment["replies"]["items"][0]
    answer = {
        "piece": _voices(
            _said("sightreading.training is a good website.", comment["author"], comment["url"], "Reddit · r/pianolearning"),
            _said(nested["body"].split("\n")[0] + " " + nested["body"].split("\n")[-1].strip(), nested["author"], nested["url"], "Reddit"),
        )
    }
    piece = generated.build_piece(answer, [reddit], VIEW)
    assert piece is not None
    assert comment["url"] in [source["url"] for source in piece.sources]


def test_html_in_a_comment_is_read_as_the_text_it_shows():
    assert generated.plain("<p>It&#x27;s <i>fast</i>.<p>Really") == "It's fast . Really"


# -- narration -------------------------------------------------------------------------------


def _narration_runs():
    picture = run_of("illustration")
    voice = run_of("voice_timed")
    voice["input"] = {"body": {"text": "The aqueducts of Rome carried water using nothing but gravity."}}
    return picture, voice


def test_a_narration_gets_its_links_and_word_timings_from_the_runs():
    picture, voice = _narration_runs()
    answer = {"piece": 'Narration("An aqueduct over a valley", "@image", "@audio", "whatever the model typed")'}
    piece = generated.build_piece(answer, [picture, voice], VIEW)
    assert piece is not None and piece.kind == "Narration"
    node = dict(openui.statements(f"n = {piece.statement}"))["n"]
    assert node.args[1].startswith("https://dashscope")
    assert node.args[2].startswith("https://sfs.monid.ai")
    assert node.args[3] == "The aqueducts of Rome carried water using nothing but gravity."
    assert node.args[4][0] == {"t": "The", "s": 0, "e": 0.24}
    source = piece.sources[0]
    assert source["image"] == node.args[1] and source["kind"] == "image"
    assert source["credit"] == "AI-generated"
    assert source["receipt"]["cost"] == pytest.approx(0.03 + voice["cost"])
    assert source["receipt"]["tool"].count("+") == 1


def test_a_narration_needs_both_the_picture_and_the_voice():
    picture, voice = _narration_runs()
    answer = {"piece": 'Narration("x", "@image", "@audio", "y")'}
    assert generated.build_piece(answer, [picture], VIEW) is None
    assert generated.build_piece(answer, [voice], VIEW) is None


# -- placing ---------------------------------------------------------------------------------


def test_a_piece_goes_to_the_end_when_the_named_statement_is_not_there():
    runs = [run_of("weather")]
    highs = [row["temp_max"] for row in runs[0]["output"]["rows"]]
    piece = generated.build_piece({"piece": _chart(highs), "after": "nope"}, runs, VIEW)
    assert piece is not None and piece.after is None
    source = generated.place(VIEW["source"], piece)
    root = dict(openui.statements(source))["root"]
    assert [ref.name for ref in root.args[0]] == ["a", "b", "gen_chart"]


def test_sources_are_merged_one_line_per_link():
    added = [{"url": "https://a.test/1", "title": "a"}, {"url": "https://a.test/2", "title": "b"}]
    merged = generated.merge_sources([{"url": "https://a.test/1", "title": "old"}], added)
    assert [item["title"] for item in merged] == ["old", "b"]


# -- the receipt -----------------------------------------------------------------------------


class _Weather:
    def run(self, provider, endpoint, input, max_cost=None):
        return {"status": "COMPLETED", "output": {"rows": [{"url": "https://x.test/a", "title": "A"}]}, "cost": 0.004}


def test_a_run_stamps_its_tool_time_and_cost_on_its_sources_when_asked():
    from tests.test_chat_tools import _Client

    store = agent.ExploreStore(_Client(), "u1")
    session_id = store.create_session(topic="t")["id"]
    for receipts_on in (False, True):
        events = __import__("queue").Queue()
        tools = agent.MonidTools(
            _Weather(), max_cost=0.05, budget=1.0, store=store, session_id=session_id,
            statuses=[], events=events, receipts_on=receipts_on, keep_runs=True,
        )
        tools("run_tool", {"provider": "exa", "endpoint": "/search", "input": {"body": {"query": "x"}}})
        source = next(event["source"] for event in list(events.queue) if event.get("type") == "source")
        if receipts_on:
            assert source["receipt"]["tool"] == "exa /search"
            assert source["receipt"]["cost"] == 0.004
            assert isinstance(source["receipt"]["seconds"], float)
            assert tools.runs[0]["output"]["rows"][0]["title"] == "A"
        else:
            assert "receipt" not in source


# -- the pass in the stream ------------------------------------------------------------------


class _Weather2:
    """Monid with one run: the recorded forecast."""

    def __init__(self):
        self.runs = []

    def discover(self, query, limit=5):
        return {"items": []}

    def run(self, provider, endpoint, input, max_cost=None):
        self.runs.append((provider, endpoint))
        return {"status": "COMPLETED", "output": fixture("weather")["sample"], "cost": 0.00095}


def _stream(monkeypatch, *, on: bool, piece: str | None):
    from app.actions.explore import ExploreStreamParams, stream_explore
    from app.config import get_settings
    from tests.test_chat_tools import _Client, _ctx
    from tests.test_explore_speed import DelayedLLM, _events

    monkeypatch.setenv("MONID_API_KEY", "key")
    monkeypatch.setenv("EXPLORE_GENERATED_PIECES", "true" if on else "false")
    get_settings.cache_clear()

    class Llm(DelayedLLM):
        def complete_with_tools(self, system, user, tools, run_tool):
            if "You add ONE generated piece" not in system:
                return super().complete_with_tools(system, user, tools, run_tool)
            self.piece_system, self.piece_user = system, user
            # What the model sees offered: only run_tool, and only the playbook's tools.
            self.piece_tools = [tool["function"]["name"] for tool in tools]
            refused = run_tool("run_tool", {"provider": "dataforseo", "endpoint": "/backlinks/summary", "input": {}})
            self.refusal = refused
            run_tool(
                "run_tool",
                {"provider": "crawl4ai", "endpoint": "/open-meteo/forecast", "input": {"body": {"place": "Madrid"}}},
            )
            return {"piece": piece, "after": None, "note": "weather"}

    client = _Client()
    llm = Llm(token_delay=0.01, tools_delay=0.05, tool_rounds=[])
    llm.text_response = 'root = Page([t, s])\nt = Text("**Fast.** Neurons signal fast.")\ns = Text("Old idea.")'
    fake = _Weather2()
    monkeypatch.setattr(agent, "get_explore_llm", lambda: llm)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: llm)
    monkeypatch.setattr(monid, "get_monid", lambda: fake)
    events = [
        event
        for _, event in _events(
            stream_explore(_ctx(client), ExploreStreamParams(gesture="start", topic="Madrid weather"))
        )
    ]
    get_settings.cache_clear()
    return client, llm, fake, events


def test_a_generated_chart_arrives_after_the_view_with_its_receipt(monkeypatch):
    highs = [row["temp_max"] for row in fixture("weather")["sample"]["rows"]]
    client, llm, fake, events = _stream(monkeypatch, on=True, piece=_chart(highs))
    types = [event["type"] for event in events]
    assert types.index("done") < len(types) - 1
    updated = [e["view"] for e in events if e["type"] == "update" and "Chart(" in e["view"]["source"]]
    assert updated, types
    assert llm.piece_tools == ["run_tool"]
    assert "not on the list" in llm.refusal
    assert ("crawl4ai", "/open-meteo/forecast") in fake.runs
    saved = client.rows("explore_views")[0]
    assert "Chart(" in saved["source"]
    receipt = next(s["receipt"] for s in saved["sources"] if s.get("kind") == "data")
    assert receipt["tool"] == "crawl4ai /open-meteo/forecast" and receipt["cost"] == pytest.approx(0.00095)
    assert not openui.problems(saved["source"])


def test_an_invented_number_never_reaches_the_view(monkeypatch):
    client, _, _, events = _stream(monkeypatch, on=True, piece=_chart([10.9, 99.9, 11.8]))
    assert "Chart(" not in client.rows("explore_views")[0]["source"]
    assert not any(e["type"] == "update" and "Chart(" in e["view"]["source"] for e in events)


def test_with_the_flag_off_nothing_is_added_and_no_tool_is_offered_the_piece_pass(monkeypatch):
    highs = [row["temp_max"] for row in fixture("weather")["sample"]["rows"]]
    client, llm, fake, events = _stream(monkeypatch, on=False, piece=_chart(highs))
    assert not hasattr(llm, "piece_system")
    assert "Chart(" not in client.rows("explore_views")[0]["source"]
    # And no source carries a receipt: the popover is exactly what it was.
    assert not any("receipt" in s for s in client.rows("explore_views")[0]["sources"])


def test_a_source_the_model_wrote_gets_the_receipt_of_the_run_it_came_from():
    tools = agent.MonidTools.__new__(agent.MonidTools)
    tools.receipts_by_via = {"monid/exa/search": agent.make_receipt("exa /search", 2.5, 0.004)}
    sources = [
        {"title": "a", "url": "https://a.test/", "via": "monid/exa/search"},
        {"title": "b", "url": "https://b.test/", "via": "monid/exa/search", "receipt": {"tool": "x /y", "seconds": 1.0, "cost": 0.0}},
        {"title": "c", "url": "https://c.test/", "via": ""},
    ]
    stamped = agent.stamp_receipts(sources, tools)
    assert stamped[0]["receipt"]["tool"] == "exa /search"
    assert stamped[1]["receipt"]["tool"] == "x /y"
    assert "receipt" not in stamped[2]
    assert agent.stamp_receipts(sources, None) is sources
