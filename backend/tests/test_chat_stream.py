"""The streaming chat: server-sent events, the same checks and proposals as ask_chat."""

from __future__ import annotations

import json
import threading
import time

import pytest
from fastapi import HTTPException

from app.actions.chat import PING, AskChatParams, _open_page, stream_chat, with_heartbeat
from tests.fakes import FakeLLM
from tests.test_chat_tools import _Client, _ctx

PROGRAM = ['root = Answer([a, b])\n', 'a = Text("Use `git stash`.")\n', "b = Sources([20])"]


def _events(raw: list[str]) -> list[tuple[str, dict]]:
    out = []
    for chunk in raw:
        assert chunk.endswith("\n\n")
        head, data = chunk.strip().split("\n")
        assert head.startswith("event: ") and data.startswith("data: ")
        out.append((head[7:], json.loads(data[6:])))
    return out


def _stream(monkeypatch, client, llm, question="help me", role="student"):
    monkeypatch.setattr("app.actions.chat.get_chat_llm", lambda: llm)
    monkeypatch.setattr("app.agents.search.web_search", lambda q: "")
    return _events(list(stream_chat(_ctx(client, role), AskChatParams(question=question))))


def test_tokens_stream_then_done(monkeypatch):
    client = _Client()
    llm = FakeLLM()
    llm.stream_tokens = PROGRAM
    events = _stream(monkeypatch, client, llm)

    assert [name for name, _ in events] == ["status"] + ["token"] * 3 + ["done"]
    assert events[1][1] == {"text": PROGRAM[0]}
    assert events[-1] == ("done", {})
    [message] = client.rows("chat_messages")
    assert message["answer"] == "".join(PROGRAM)
    assert message["sources"] == [20]
    assert llm.calls[0][0] == "stream"
    assert "Answer([" in llm.calls[0][1]


def test_a_write_is_proposed_with_its_id_and_never_run(monkeypatch):
    client = _Client()
    llm = FakeLLM(tool_rounds=[[("create_note", {"content": "git stash keeps my changes"})]])
    llm.stream_tokens = ["root = Answer([Proposal(1)])"]
    events = _stream(monkeypatch, client, llm)

    names = [name for name, _ in events]
    assert names == ["status", "status", "token", "proposal", "done"]
    [row] = client.rows("chat_proposals")
    assert row["status"] == "pending"
    assert client.rows("notes") == []
    assert events[3][1] == {
        "id": row["id"],
        "tool": "create_note",
        "args": {"content": "git stash keeps my changes"},
        "status": "pending",
        "destructive": False,
        "result": None,
    }
    assert f"Proposal({row['id']})" in llm.tool_results[0]


def test_a_failure_ends_with_error_and_keeps_what_was_written(monkeypatch):
    client = _Client()
    llm = FakeLLM()
    llm.stream_tokens = ["root = Answer(["]
    llm.stream_error = RuntimeError("boom")
    events = _stream(monkeypatch, client, llm)

    assert [name for name, _ in events] == ["status", "token", "error"]
    assert "message" in events[-1][1]
    assert "boom" not in events[-1][1]["message"]
    assert client.rows("chat_messages")[0]["answer"] == "root = Answer(["


def test_an_empty_answer_is_an_error(monkeypatch):
    events = _stream(monkeypatch, _Client(), FakeLLM())
    assert [name for name, _ in events] == ["status", "error"]


def test_the_checks_fail_before_anything_streams(monkeypatch):
    client = _Client()
    client.rows("settings")[0]["chat_daily_limit"] = 0
    with pytest.raises(HTTPException) as limit:
        _stream(monkeypatch, client, FakeLLM())
    assert limit.value.status_code == 429

    # An admin has no limit.
    client = _Client()
    client.rows("settings")[0]["chat_daily_limit"] = 0
    admin = _stream(monkeypatch, client, FakeLLM(), role="admin")
    assert admin[-1][0] in ("done", "error")

    client = _Client()
    client.rows("settings")[0]["chat_enabled"] = False
    with pytest.raises(HTTPException) as off:
        _stream(monkeypatch, client, FakeLLM())
    assert off.value.status_code == 403

    with pytest.raises(HTTPException) as empty:
        _stream(monkeypatch, _Client(), FakeLLM(), question="  ")
    assert empty.value.status_code == 422


def _asked(monkeypatch, node_id):
    client = _Client()
    llm = FakeLLM()
    llm.stream_tokens = PROGRAM
    monkeypatch.setattr("app.actions.chat.get_chat_llm", lambda: llm)
    monkeypatch.setattr("app.agents.search.web_search", lambda q: "")
    params = AskChatParams(question="explain this", node_id=node_id)
    list(stream_chat(_ctx(client), params))
    return llm.calls[0][2]


def test_the_open_page_is_named_not_inlined(monkeypatch):
    user = _asked(monkeypatch, 20)
    assert "The person has this page open: Tools › Git (id 20, route /node/20)" in user
    assert "read_page(20)" in user
    assert "# Git" not in user


def test_the_prompt_says_the_open_page_is_part_of_what_it_gets(monkeypatch):
    client = _Client()
    llm = FakeLLM()
    llm.stream_tokens = PROGRAM
    monkeypatch.setattr("app.actions.chat.get_chat_llm", lambda: llm)
    monkeypatch.setattr("app.agents.search.web_search", lambda q: "")
    list(stream_chat(_ctx(client), AskChatParams(question="what page am I on?", node_id=20)))

    system = llm.calls[0][1]
    assert "the page the person has open when they are on one" in system
    assert "\"the page I'm on\"" in system


def test_a_page_is_named_by_its_place_in_the_tree():
    nodes = [
        {"id": 1, "parent_id": None, "title": "Tools", "description": "Developer tools and workflows"},
        {"id": 2, "parent_id": 1, "title": "Git", "description": "Version control"},
        {"id": 3, "parent_id": 99, "title": "Orphan"},
    ]
    assert _open_page(nodes, 2)["path"] == "Tools › Git"
    assert _open_page(nodes, 2)["route"] == "/node/2"
    assert _open_page(nodes, 2)["about"] == "Tools: Developer tools and workflows\nGit: Version control"
    # A parent that isn't in the tree stops the walk instead of losing the page.
    assert _open_page(nodes, 3)["path"] == "Orphan"
    assert _open_page(nodes, 3)["about"] == ""


def test_an_unknown_page_is_ignored(monkeypatch):
    assert "has this page open" not in _asked(monkeypatch, 999)
    assert "has this page open" not in _asked(monkeypatch, None)


def _asked_live(monkeypatch, live_id, node_id=None, user_id="u1"):
    client = _Client()
    client.table("live_notes").rows.extend(
        [
            {"id": 1, "title": "DAW class", "shared": True, "author_id": "u2", "profiles": {"name": "Ana"}},
            {"id": 2, "title": "Secret", "shared": False, "author_id": "u2", "profiles": {"name": "Ana"}},
            {"id": 3, "title": "Mine", "shared": False, "author_id": "u1", "profiles": {"name": "Me"}},
        ]
    )
    llm = FakeLLM()
    llm.stream_tokens = PROGRAM
    monkeypatch.setattr("app.actions.chat.get_chat_llm", lambda: llm)
    monkeypatch.setattr("app.agents.search.web_search", lambda q: "")
    params = AskChatParams(question="what did I miss?", live_id=live_id, node_id=node_id)
    list(stream_chat(_ctx(client, user_id=user_id), params))
    return llm.calls[0][2]


def test_a_shared_live_note_is_named_and_marked_unchecked(monkeypatch):
    user = _asked_live(monkeypatch, 1)
    assert "watching this live note: DAW class (id 1) by Ana" in user
    assert "read_live_note" in user and "not checked" in user and "still being written" in user


def test_own_unshared_live_note_is_named_but_not_a_hidden_one(monkeypatch):
    assert "(id 3)" in _asked_live(monkeypatch, 3)
    assert "live note" not in _asked_live(monkeypatch, 2)
    assert "live note" not in _asked_live(monkeypatch, 99)
    assert "live note" not in _asked_live(monkeypatch, None)


def test_page_and_live_note_are_both_mentioned(monkeypatch):
    user = _asked_live(monkeypatch, 1, node_id=20)
    assert "has this page open: Tools › Git" in user and "watching this live note" in user


def test_the_first_event_is_a_status_before_the_model_is_called(monkeypatch):
    client = _Client()
    llm = FakeLLM()
    llm.stream_tokens = PROGRAM
    monkeypatch.setattr("app.actions.chat.get_chat_llm", lambda: llm)
    monkeypatch.setattr("app.agents.search.web_search", lambda q: "")
    stream = stream_chat(_ctx(client), AskChatParams(question="help me"))

    name, data = _events([next(stream)])[0]
    assert name == "status" and data["text"]
    assert llm.calls == []
    assert client.rows("chat_messages") == []
    stream.close()
    # The worker finishes its current step after the reader leaves: wait for it, or it resolves
    # get_chat_llm with the next test's fake and that test sees a call it never made.
    for worker in [t for t in threading.enumerate() if t.name == "chat-stream"]:
        worker.join(timeout=5)


def test_a_failed_preparation_is_an_error_event_and_leaves_no_row(monkeypatch):
    client = _Client()
    llm = FakeLLM()
    llm.stream_tokens = PROGRAM

    def boom(*args, **kwargs):
        raise RuntimeError("embedding down")

    monkeypatch.setattr("app.actions.chat.search", boom)
    events = _stream(monkeypatch, client, llm)

    assert [name for name, _ in events] == ["status", "error"]
    assert "embedding down" not in events[-1][1]["message"]
    assert client.rows("chat_messages") == []
    assert llm.calls == []


def test_the_chat_is_not_offered_the_tools_its_prompt_already_covers(monkeypatch):
    client = _Client()
    llm = FakeLLM()
    llm.stream_tokens = PROGRAM
    _stream(monkeypatch, client, llm)
    assert "list_nodes" not in llm.offered_tools[0]
    assert "search_pages" not in llm.offered_tools[0]
    assert "read_page" in llm.offered_tools[0]


def test_the_heartbeat_pings_on_silence_and_passes_the_rest():
    def slow():
        yield "a"
        time.sleep(0.25)
        yield "b"

    out = list(with_heartbeat(slow(), interval=0.05))
    assert out[0] == "a" and out[-1] == "b"
    assert PING in out
    assert set(out) <= {"a", "b", PING}


def test_the_heartbeat_closes_the_source_when_the_reader_leaves():
    closed = threading.Event()

    def source():
        try:
            for i in range(1000):
                yield f"{i}"
                time.sleep(0.01)
        finally:
            closed.set()

    stream = with_heartbeat(source(), interval=0.05)
    assert next(stream) == "0"
    stream.close()
    assert closed.wait(2)


def _from_note(monkeypatch, mode, question, note):
    client = _Client()
    llm = FakeLLM()
    llm.stream_tokens = PROGRAM
    monkeypatch.setattr("app.actions.chat.get_chat_llm", lambda: llm)
    monkeypatch.setattr("app.agents.search.web_search", lambda q: "")
    params = AskChatParams(question=question, mode=mode, note=note)
    events = _events(list(stream_chat(_ctx(client), params)))
    return client, llm, events


def test_the_ai_in_a_note_reads_the_note_and_offers_no_tools(monkeypatch):
    client, llm, events = _from_note(monkeypatch, "note", "what was @Bean?", "Spring: beans\n\nsingleton by default")

    assert events[-1] == ("done", {})
    _, system, user = llm.calls[0]
    assert "in a student's note" in system
    assert "<note>\nSpring: beans\n\nsingleton by default\n</note>" in user
    assert user.endswith("Question: what was @Bean?")
    # A class's notes are on what is new: it doesn't read the class's pages (no tree, no pages)
    # nor search the web, and it acts on nothing. Its one tool finds a photo on Commons.
    assert "Tree:" not in user
    assert llm.offered_tools[0] == ["search_images"]
    assert events[0] == ("status", {"text": "Thinking..."})
    # It counts against the daily limit like any question.
    assert len(client.rows("chat_messages")) == 1


def test_a_note_passage_reads_no_pages_and_keeps_the_notes_end(monkeypatch):
    def no_search(*args, **kwargs):
        raise AssertionError("a note doesn't search the class's pages")

    monkeypatch.setattr("app.actions.chat.search", no_search)
    note = "x" * 7000 + "THE END"
    _, llm, _ = _from_note(monkeypatch, "note", "request: browser -> controller -> service", note)

    _, system, user = llm.calls[0]
    assert "%%ask" in system and "%%complete" in system
    assert "Figure(" in system
    assert "THE END" in user and "x" * 7000 not in user


def test_a_chat_question_ignores_a_note(monkeypatch):
    _, llm, _ = _from_note(monkeypatch, "chat", "help me", "my private note")
    _, system, user = llm.calls[0]
    assert "<note>" not in user
    assert "in a student's note" not in system


def test_the_ai_in_a_note_gets_the_picked_subject_and_its_description(monkeypatch):
    client = _Client()
    client.rows("nodes")[0]["description"] = "Client-side web development in JavaScript and Vue"
    client.rows("nodes")[1]["description"] = "DOM events, bubbling and delegation"
    llm = FakeLLM()
    llm.stream_tokens = PROGRAM
    monkeypatch.setattr("app.actions.chat.get_chat_llm", lambda: llm)
    monkeypatch.setattr("app.agents.search.web_search", lambda q: "")
    params = AskChatParams(
        question="addEventListener",
        mode="note",
        note="# Eventos\n\naddEventListener",
        node_id=20,
    )
    events = _events(list(stream_chat(_ctx(client), params)))

    assert events[-1] == ("done", {})
    _, _, user = llm.calls[0]
    assert "Subject for this note: Tools › Git" in user
    assert "Tools: Client-side web development in JavaScript and Vue" in user
    assert "Git: DOM events, bubbling and delegation" in user
    assert "read_page" not in user
    assert "Tree:" not in user


def _stream_llm(chunks):
    from types import SimpleNamespace
    from app.agents.client import OpenAILLM

    llm = OpenAILLM.__new__(OpenAILLM)
    llm.model = "fake"
    llm._no_thinking = None
    llm._client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=lambda **_: iter(chunks)))
    )
    return llm


def _chunk(content=None, finish_reason=None, tool_calls=None):
    from types import SimpleNamespace

    delta = SimpleNamespace(content=content, tool_calls=tool_calls)
    return SimpleNamespace(choices=[SimpleNamespace(delta=delta, finish_reason=finish_reason)])


def test_openai_stream_requires_stop_finish_reason():
    llm = _stream_llm([_chunk("hello "), _chunk("world", finish_reason="stop")])
    events = list(llm.stream_with_tools("sys", "user", [], lambda n, a: ""))
    assert events == [{"type": "token", "text": "hello "}, {"type": "token", "text": "world"}]

    for bad_reason in ("length", "content_filter", None):
        truncated = _stream_llm([_chunk("partial answer", finish_reason=bad_reason)])
        with pytest.raises(ValueError, match="stopped early"):
            list(truncated.stream_with_tools("sys", "user", [], lambda n, a: ""))



def test_a_streamed_tool_call_goes_back_with_what_the_provider_added():
    from types import SimpleNamespace

    signature = {"google": {"thought_signature": "abc"}}
    piece = SimpleNamespace(
        index=0,
        id="call_1",
        function=SimpleNamespace(name="read_page", arguments="{}"),
        extra_content=signature,
    )
    rounds = iter([
        [_chunk(tool_calls=[piece], finish_reason="tool_calls")],
        [_chunk("done", finish_reason="stop")],
    ])
    sent = []
    llm = _stream_llm([])

    def create(**kwargs):
        sent.append(list(kwargs["messages"]))
        return iter(next(rounds))

    llm._client.chat.completions.create = create
    list(llm.stream_with_tools("sys", "user", [], lambda n, a: "page"))

    assert sent[1][2]["tool_calls"][0]["extra_content"] == signature
