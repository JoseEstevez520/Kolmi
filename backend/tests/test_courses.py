"""The course generator: its four agents in a row, with a fake model and a fake store."""

from __future__ import annotations

import copy
from typing import Any

import pytest
from fastapi import HTTPException

from app import route_store as rs
from app.actions import courses as course_actions
from app.actions import get_action, invoke
from app.auth import Context
from app.courses import Agents, CourseSettings, run_course
from app.courses.configure import run_config
from app.courses.content import normalize, plain_text, problems
from app.courses.skills import FOCUSES, SESSIONS, skills_for
from app.route_content import problems as route_problems

OPENUI = 'root = Page([h, t])\nh = Heading("What a bean is")\nt = Text("Spring makes **one** object and hands it to whoever asks.")'
TREE = [
    {"id": 1, "parent_id": None, "kind": "section", "title": "DAW2", "position": 1},
    {"id": 2, "parent_id": 1, "kind": "page", "title": "Spring Boot: beans", "position": 1},
    {"id": 3, "parent_id": 1, "kind": "page", "title": "Thymeleaf", "position": 2},
]
PAGES = {
    2: {"id": 2, "title": "Spring Boot: beans", "content_md": "A bean is an object Spring makes. @Service marks one."},
    3: {"id": 3, "title": "Thymeleaf", "content_md": "th:each walks a list."},
}


def theory_screen() -> dict[str, Any]:
    return {"blocks": [{"title": "Beans", "children": [{"type": "openui", "source": OPENUI}]}]}


def quiz_screen() -> dict[str, Any]:
    return {
        "blocks": [
            {
                "title": "Which one?",
                "children": [
                    {
                        "type": "quiz",
                        "question": "Which annotation makes a bean of your service?",
                        "options": [{"text": "@Service", "ok": True, "why": "It marks it."}, {"text": "@Data", "ok": False, "why": "Lombok."}],
                    }
                ],
            }
        ]
    }


class AgentLLM:
    """A model that answers as whichever agent is asking, told apart by its system prompt.

    `screens` is a list of answers for the Screens agent, taken in order (a step that runs out
    gets the last one); `review` is the reviewer's answer, or an exception to raise.
    """

    model = "fake"

    def __init__(self, *, config=None, plan=None, screens=None, review=None, reads=None):
        self.config = config or {
            "settings": {"subject": "DAW2", "topic": "Beans", "session": "exam", "focus": "practice"},
            "sources": [2, 99],
            "title": "Beans for Friday",
            "brief": "Exam on Friday; beans feel shaky.",
        }
        self.plan = plan or {
            "title": "Beans for Friday",
            "description": "Beans, then a check.",
            "steps": [{"title": "What a bean is", "brief": "Explain."}, {"title": "Check", "brief": "A quiz."}],
        }
        self.screens = list(screens) if screens is not None else [theory_screen(), quiz_screen()]
        self.review = review if review is not None else {"redo": [], "notes": "Fine."}
        self.reads = reads or [2]
        self.prompts: dict[str, list[str]] = {"config": [], "plan": [], "screens": [], "review": [], "draw": []}

    def _who(self, system: str) -> str:
        if system.startswith("You set up"):
            return "config"
        if system.startswith("You plan"):
            return "plan"
        if system.startswith("You write one screen"):
            return "screens"
        if system.startswith("You review"):
            return "review"
        return "draw"

    def complete_json(self, system: str, user: str) -> dict[str, Any]:
        who = self._who(system)
        self.prompts[who].append(user)
        if who == "config":
            return copy.deepcopy(self.config)
        if who == "screens":
            answer = self.screens.pop(0) if len(self.screens) > 1 else self.screens[0]
            if isinstance(answer, Exception):
                raise answer
            return copy.deepcopy(answer)
        if who == "review":
            if isinstance(self.review, Exception):
                raise self.review
            return copy.deepcopy(self.review)
        raise AssertionError(f"unexpected JSON call from {who}")

    def complete_with_tools(self, system, user, tools, run_tool) -> dict[str, Any]:
        if self._who(system) != "plan":
            return self.complete_json(system, user)
        self.prompts["plan"].append(user)
        for node_id in self.reads:
            run_tool("read_page", {"node_id": node_id})
        return copy.deepcopy(self.plan)

    def complete_text(self, system: str, user: str) -> str:
        self.prompts["draw"].append(user)
        return '<svg viewBox="0 0 10 10"><rect width="10" height="10"/></svg>'


class FakeCourseStore:
    def __init__(self, notes=None, questions=None, agent=False):
        self.agent = agent
        self.runs: dict[int, dict[str, Any]] = {}
        self.saved: list[dict[str, Any]] = []
        self.logs: list[dict[str, Any]] = []
        self.notes = notes or [{"content": "No entiendo @Autowired", "node_id": 2}]
        self.questions = questions or ["¿Qué es un bean?"]

    def language(self):
        return "es"

    def tree(self):
        return list(TREE)

    def page(self, node_id):
        return PAGES.get(node_id)

    def student_notes(self, user_id):
        return self.notes

    def student_questions(self, user_id):
        return self.questions

    def student_agent(self, user_id):
        return self.agent

    def update_run(self, run_id, **fields):
        self.runs.setdefault(run_id, {}).update(copy.deepcopy(fields))

    def save_course(self, *, run_id, user_id, title, description, pages, exercises=None):
        self.saved.append({"title": title, "description": description, "pages": pages, "exercises": exercises or {}})
        return {"route_id": 100, "first_page_id": 102}

    def log(self, **entry):
        self.logs.append(entry)


def agents(llm) -> Agents:
    return Agents(config=llm, plan=llm, screens=llm, review=llm, draw=llm)


def run(llm, store=None, **kwargs):
    store = store or FakeCourseStore()
    final = run_course(
        store, agents(llm), run_id=7, user_id="u1",
        request=kwargs.get("request", "tema 3 flojillo, examen el viernes"),
        settings=kwargs.get("settings", CourseSettings()), workers=1,
    )
    return final, store


# -- the screen as data -----------------------------------------------------------------------


def test_normalize_fills_ids_gates_and_counts():
    screen = normalize(
        {
            "blocks": [
                {"title": "Intro", "children": [{"type": "text", "text": "Hi"}]},
                {
                    "title": "Sort them",
                    "children": [
                        {"type": "text", "text": "Each one:"},
                        {"type": "sort", "choices": [{"id": "a", "label": "A"}, {"id": "b", "label": "B"}], "items": [{"text": "x", "answer": "a"}, {"text": "y", "answer": "b"}]},
                        {"type": "quiz", "question": "Q?", "options": [{"text": "1", "ok": True}, {"text": "2"}]},
                    ],
                },
            ]
        }
    )
    blocks = screen["blocks"]
    assert [b["id"] for b in blocks] == ["b1", "b2", "b3"]
    # The two exercises of one block are split so each closes what follows on its own.
    assert [b.get("gate") for b in blocks] == [None, "e1", "e2"]
    assert [b.get("total") for b in blocks] == [None, 2, 1]
    assert blocks[1]["heading"] == "Sort them" and blocks[2]["title"] == "Sort them (2)"
    assert problems(screen) == [] and route_problems(screen) == []


def test_normalize_reads_a_scene_with_nothing_to_show_as_text():
    screen = normalize({"blocks": [{"type": "scene", "title": "Why", "says": ["One.", "Two."]}]})
    assert screen["blocks"][0]["children"] == [{"type": "text", "text": "One."}, {"type": "text", "text": "Two."}]


def test_problems_name_what_cannot_be_drawn():
    screen = normalize(
        {
            "blocks": [
                {"title": "A", "children": [{"type": "sort", "choices": [{"id": "a", "label": "A"}, {"id": "b", "label": "B"}], "items": [{"text": "x", "answer": "c"}]}]},
                {"title": "B", "children": [{"type": "gaps", "code": "int x = [[a]];", "gaps": {}}]},
                {"title": "C", "children": [{"type": "video", "url": "x"}]},
                {"title": "D", "children": [{"type": "openui", "source": "root = Page([x])\nx = Nope(1)"}]},
            ]
        }
    )
    found = " | ".join(problems(screen))
    assert "not one of the choices" in found
    assert "[[a]] needs \"accept\"" in found
    assert "no node of type 'video'" in found
    assert "block 4, node 1 (openui)" in found


def test_plain_text_takes_the_openui_strings():
    text = plain_text(normalize(theory_screen()))
    assert "Spring makes **one** object" in text


# -- the agents -------------------------------------------------------------------------------


def test_config_keeps_what_the_student_chose_and_says_what_it_filled():
    llm = AgentLLM(config={"settings": {"subject": "X", "topic": "Beans", "session": "nonsense", "focus": "theory"}, "sources": [3, 2, 1, 3], "title": "T", "brief": "B"})
    config = run_config(
        llm, request="", chosen=CourseSettings(subject="DAW2", focus="practice"), tree=TREE,
        notes=[{"content": "my note", "node_id": 2}], questions=["why?"], language="es",
    )
    assert config.settings.model_dump() == {"subject": "DAW2", "topic": "Beans", "session": "review", "focus": "practice"}
    assert config.filled == ["topic", "session"]
    # Only pages of the tree, once each; a section is not a source.
    assert config.sources == [3, 2]
    prompt = llm.prompts["config"][0]
    assert "my note" in prompt and "why?" in prompt and "[on Spring Boot: beans]" in prompt


def test_skills_have_a_file_for_every_session_and_focus():
    for session in SESSIONS:
        for focus in FOCUSES:
            text = skills_for(session, focus)
            assert text.startswith("# How a Kolmi course teaches")
            assert "# Session:" in text and "# Focus:" in text


# -- the chain --------------------------------------------------------------------------------


def test_the_chain_makes_a_course_and_keeps_each_stage():
    llm = AgentLLM()
    final, store = run(llm)
    assert final == {"status": "done", "route_id": 100}
    stages = store.runs[7]["stages"]
    assert store.runs[7]["status"] == "done" and store.runs[7]["stage"] == "done"
    assert stages["config"]["filled"] == ["subject", "topic", "session", "focus"]
    assert stages["config"]["sources"] == [2]
    assert stages["plan"]["read"] == [2]
    assert [s["status"] for s in stages["screens"]] == ["done", "done"]
    assert stages["review"]["notes"] == "Fine."
    saved = store.saved[0]
    assert saved["title"] == "Beans for Friday"
    assert [(p["title"], p["kind"]) for p in saved["pages"]] == [("What a bean is", "theory"), ("Check", "practice")]
    assert all(route_problems(p["data"]) == [] for p in saved["pages"])
    assert store.logs[0]["action"] == "created" and store.logs[0]["node_id"] == 100
    assert "Spring Boot: beans" in llm.prompts["screens"][0]


def test_the_skills_follow_the_settings():
    seen = []

    class Spy(AgentLLM):
        def complete_json(self, system, user):
            seen.append(system)
            return super().complete_json(system, user)

    run(Spy())
    screens_system = next(s for s in seen if s.startswith("You write one screen"))
    assert "# Session: an exam is coming" in screens_system and "# Focus: more practice" in screens_system
    assert "## The OpenUI catalogue" in screens_system


def test_a_screen_that_cannot_be_drawn_goes_back_once_with_the_error():
    bad = {"blocks": [{"title": "Q", "children": [{"type": "quiz", "question": "Q?", "options": [{"text": "a"}, {"text": "b"}]}]}]}
    llm = AgentLLM(plan={"title": "T", "steps": [{"title": "Q", "brief": ""}]}, screens=[bad, quiz_screen()])
    final, store = run(llm)
    assert final["status"] == "done"
    assert store.runs[7]["stages"]["screens"][0]["tries"] == 2
    assert 'no option with "ok": true' in llm.prompts["screens"][1]


def test_a_step_that_fails_twice_is_left_out_and_the_rest_is_saved():
    bad = {"blocks": [{"title": "X", "children": [{"type": "video"}]}]}
    llm = AgentLLM(screens=[theory_screen(), bad, bad])
    final, store = run(llm)
    assert final["status"] == "done"
    assert [s["status"] for s in store.runs[7]["stages"]["screens"]] == ["done", "failed"]
    assert [p["title"] for p in store.saved[0]["pages"]] == ["What a bean is"]


def test_the_reviewer_sends_a_screen_back_once_with_its_note():
    llm = AgentLLM(
        screens=[theory_screen(), quiz_screen(), quiz_screen()],
        review={"redo": [{"step": 2, "note": "Ask about their own service."}, {"step": 9, "note": "no such step"}], "notes": "Step 2 is generic."},
    )
    final, store = run(llm)
    assert final["status"] == "done"
    assert len(llm.prompts["screens"]) == 3
    assert "Ask about their own service." in llm.prompts["screens"][2]
    assert store.runs[7]["stages"]["screens"][1]["note"] == "Ask about their own service."
    assert len(store.runs[7]["stages"]["review"]["redo"]) == 1


def test_the_reviewer_may_leave_a_screen_out():
    llm = AgentLLM(review={"redo": [{"step": 2, "note": "x"}], "drop": [2], "notes": "Step 2 is off topic."})
    final, store = run(llm)
    assert final["status"] == "done"
    assert len(llm.prompts["screens"]) == 2  # a dropped screen is not rewritten
    assert [s["status"] for s in store.runs[7]["stages"]["screens"]] == ["done", "dropped"]
    assert [p["title"] for p in store.saved[0]["pages"]] == ["What a bean is"]


def test_the_reviewer_cannot_leave_the_course_empty():
    final, store = run(AgentLLM(review={"redo": [], "drop": [1, 2], "notes": "No."}))
    assert final["status"] == "done"
    assert len(store.saved[0]["pages"]) == 2


def test_a_failed_review_still_saves_the_course():
    final, store = run(AgentLLM(review=ValueError("boom")))
    assert final["status"] == "done"
    assert "boom" in store.runs[7]["stages"]["review"]["error"]


def test_a_run_with_no_screen_fails_and_says_why():
    bad = {"blocks": []}
    final, store = run(AgentLLM(screens=[bad]))
    assert final["status"] == "failed"
    assert store.runs[7]["status"] == "failed" and "no screen" in store.runs[7]["error"]
    assert store.logs[-1]["action"] == "flagged"


def test_the_openui_visuals_are_drawn():
    source = 'root = Page([d])\nd = Diagram("Cycle", "A bean\'s life: made, used, gone.")'
    llm = AgentLLM(plan={"title": "T", "steps": [{"title": "Life", "brief": ""}]}, screens=[{"blocks": [{"title": "Life", "children": [{"type": "openui", "source": source}]}]}])
    final, store = run(llm)
    assert final["status"] == "done"
    saved = store.saved[0]["pages"][0]["data"]["blocks"][0]["children"][0]["source"]
    assert "<svg" in saved and llm.prompts["draw"]


# -- the actions ------------------------------------------------------------------------------


class _Query:
    def __init__(self, db, table):
        self.db, self.table, self.filters, self.payload, self.op = db, table, [], None, "select"

    def select(self, *_):
        return self

    def eq(self, key, value):
        self.filters.append(lambda r: r.get(key) == value)
        return self

    def neq(self, key, value):
        self.filters.append(lambda r: r.get(key) != value)
        return self

    @property
    def not_(self):
        return self

    def is_(self, key, _):
        self.filters.append(lambda r: r.get(key) is not None)
        return self

    def limit(self, _):
        return self

    def order(self, *_ , **__):
        return self

    def insert(self, row):
        self.op, self.payload = "insert", row
        return self

    def execute(self):
        rows = self.db.setdefault(self.table, [])
        if self.op == "insert":
            row = {"id": len(rows) + 1, **self.payload}
            rows.append(row)
            return type("R", (), {"data": [row]})()
        return type("R", (), {"data": [r for r in rows if all(f(r) for f in self.filters)]})()


class _Client:
    def __init__(self, **tables):
        self.db = {k: list(v) for k, v in tables.items()}

    def table(self, name):
        return _Query(self.db, name)


def _ctx(client, user="u1", role="student") -> Context:
    return Context(user_id=user, email=None, profile={"id": user, "role": role, "status": "active"}, client=client)


def test_create_course_starts_a_run_in_the_background(monkeypatch):
    started = []
    monkeypatch.setattr(course_actions, "start_course", lambda client, **kw: started.append(kw))
    client = _Client()
    answer = invoke(get_action("create_course"), _ctx(client), {"request": "quiero ejercicios", "settings": {"session": "exam"}})
    assert answer == {"run_id": 1, "status": "running"}
    assert started[0]["settings"].session == "exam" and started[0]["request"] == "quiero ejercicios"
    assert client.db["course_runs"][0]["settings"]["topic"] is None


def test_create_course_refuses_a_second_one_while_the_first_runs(monkeypatch):
    monkeypatch.setattr(course_actions, "start_course", lambda client, **kw: None)
    client = _Client(course_runs=[{"id": 1, "user_id": "u1", "status": "running", "started_at": None}])
    with pytest.raises(HTTPException) as error:
        invoke(get_action("create_course"), _ctx(client), {})
    assert error.value.status_code == 409


def test_create_course_checks_the_settings():
    with pytest.raises(HTTPException) as error:
        invoke(get_action("create_course"), _ctx(_Client()), {"settings": {"focus": "lots"}})
    assert error.value.status_code == 422


def test_a_run_is_seen_only_by_its_author_or_an_admin():
    stages = {
        "config": {"settings": {"subject": "DAW2", "topic": None, "session": "exam", "focus": "practice"}, "filled": ["subject", "focus"]},
        "plan": {"title": "Beans", "steps": [{"title": "A"}, {"title": "B"}]},
        "screens": [{"title": "A", "status": "done", "data": {}}, {"title": "B", "status": "writing"}],
    }
    client = _Client(course_runs=[{"id": 1, "user_id": "u1", "status": "running", "stage": "screens", "stages": stages}])
    view = invoke(get_action("get_course_run"), _ctx(client), {"run_id": 1})
    assert view["filled"] == ["subject", "focus"] and view["title"] == "Beans"
    assert [s["status"] for s in view["steps"]] == ["done", "writing"]
    assert "stages" not in view
    with pytest.raises(HTTPException) as error:
        invoke(get_action("get_course_run"), _ctx(client, user="u2"), {"run_id": 1})
    assert error.value.status_code == 404
    assert "stages" in invoke(get_action("get_course_run"), _ctx(client, user="u2", role="admin"), {"run_id": 1})


def test_without_an_id_a_run_is_the_one_still_being_made():
    client = _Client(course_runs=[
        {"id": 1, "user_id": "u1", "status": "done", "started_at": None},
        {"id": 2, "user_id": "u1", "status": "running", "started_at": None},
        {"id": 3, "user_id": "u2", "status": "running", "started_at": None},
    ])
    assert invoke(get_action("get_course_run"), _ctx(client), {})["id"] == 2
    with pytest.raises(HTTPException) as error:
        invoke(get_action("get_course_run"), _ctx(client, user="u3"), {})
    assert error.value.status_code == 404


def test_a_generated_course_is_hidden_from_everyone_but_its_author():
    client = _Client(course_runs=[{"id": 1, "user_id": "u1", "route_id": 10}, {"id": 2, "user_id": "u2", "route_id": None}])
    assert rs.others_courses(client, "u2") == {10}
    assert rs.others_courses(client, "u1") == set()


def test_others_courses_is_empty_before_the_migration():
    class Broken:
        def table(self, _):
            raise RuntimeError("relation course_runs does not exist")

    assert rs.others_courses(Broken(), "u1") == set()


def test_the_reviewer_reads_an_exercise_with_its_ids():
    from app.courses.content import readable

    screen = normalize({"blocks": [{"title": "S", "children": [{"type": "sort", "choices": [{"id": "a", "label": "A"}, {"id": "b", "label": "B"}], "items": [{"text": "x", "answer": "a"}]}]}]})
    text = readable(screen)
    assert '"id": "a"' in text and '"gate"' not in text


class ReadingLLM(AgentLLM):
    """Reads page 2 before answering, whichever agent it is, and keeps what the tool said."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.read: dict[str, str] = {}

    def complete_with_tools(self, system, user, tools, run_tool):
        who = self._who(system)
        if who != "plan":
            self.read[who] = run_tool("read_page", {"node_id": 2})
        return super().complete_with_tools(system, user, tools, run_tool)


def test_every_agent_may_read_the_class_notes():
    llm = ReadingLLM()
    store = FakeCourseStore()
    run_course(store, Agents(llm, llm, llm, llm, llm), run_id=1, user_id="u1", request="beans", settings=CourseSettings())
    assert store.runs[1]["status"] == "done"
    assert set(llm.read) == {"config", "screens", "review"}
    assert all(PAGES[2]["content_md"].split()[0] in text for text in llm.read.values())
    assert "read_page reads any of them" in llm.prompts["screens"][0]


def test_a_scene_written_inside_a_block_becomes_its_own_block():
    screen = normalize({"blocks": [{"title": "Hook", "children": [
        {"type": "text", "text": "Before."},
        {"type": "scene", "says": ["A plain line."]},
        {"type": "text", "text": "After."},
    ]}]})
    assert [[n["text"] for n in b["children"]] for b in screen["blocks"]] == [["Before."], ["A plain line."], ["After."]]
    assert not problems(screen)


def test_latex_sends_a_screen_back_but_does_not_drop_it():
    screen = normalize({"blocks": [{"title": "Chain", "children": [{"type": "text", "text": "So $u^{1/2} \\to \\tfrac{1}{2}u^{-1/2}$."}]}]})
    assert any("LaTeX" in p for p in problems(screen))
    assert not problems(screen, drawn=True)
    plain = normalize({"blocks": [{"title": "Price", "children": [{"type": "text", "text": "It costs $5 and $6."}]}]})
    assert not problems(plain)


SCENE = {"type": "scene", "title": "A request", "says": ["The browser asks.", "The server answers."], "visual": "A browser, then an arrow back."}
PIECE = (
    "<template><div>{{ step }}</div></template><script>import { ref, onMounted } from 'vue'\n"
    "export default { setup() { const step = ref(0); return { step } } }</script>"
)


class SceneLLM(AgentLLM):
    def complete_text(self, system, user):
        self.prompts["draw"].append(user)
        return PIECE if "figure of a scene" in user else super().complete_text(system, user)


def test_a_scene_with_a_brief_gets_its_figure_drawn():
    llm = SceneLLM(screens=[{"blocks": [SCENE]}])
    store = FakeCourseStore()
    run_course(store, Agents(llm, llm, llm, llm, llm), run_id=1, user_id="u1", request="x", settings=CourseSettings())
    page = store.saved[0]["pages"][0]["data"]["blocks"][0]
    assert page["type"] == "scene" and page["piece"] == PIECE and page["says"] == SCENE["says"]
    assert "kolmi:props" in llm.prompts["draw"][0] and "1. The server answers." in llm.prompts["draw"][0]
    assert not route_problems(store.saved[0]["pages"][0]["data"])


def test_a_scene_that_cannot_be_drawn_is_read_as_text():
    llm = AgentLLM(screens=[{"blocks": [SCENE]}])  # its drawing model only answers with an svg
    store = FakeCourseStore()
    run_course(store, Agents(llm, llm, llm, llm, llm), run_id=1, user_id="u1", request="x", settings=CourseSettings())
    block = store.saved[0]["pages"][0]["data"]["blocks"][0]
    assert block["type"] == "block" and [n["text"] for n in block["children"]] == SCENE["says"]


def test_a_course_block_keeps_to_the_course_parts():
    from app.agents import openui

    course = openui.course_component_names()
    assert {"Figure", "Table", "Artifact", "Diagram"} <= course
    assert "AgentReplay" not in course
    source = 'root = Page([t, l])\nt = Text("Hi")\nl = Logos(["Java"])'
    assert openui.outside(source, course) == ["Logos"]


# -- a project on the student's computer ------------------------------------------------------

LONG = {
    "type": "long",
    "statement": "Sum a cart's prices with `reduce`.",
    "todos": ["Write `total`.", "Return 0 for an empty cart."],
    "setup": ["Need Node 18: `node --version`.", "Run `node --test`: it fails at first."],
    "check": "Run `node --test` and read which test fails.",
    "files": [
        {"path": "cart.js", "content": "export const total = (items) => {\n  // TODO\n}\nconsole.log(`${a}\\n${b}`)"},
        {"path": "cart.test.js", "content": "import { total } from './cart.js'"},
    ],
}


def long_screen() -> dict[str, Any]:
    return {"blocks": [{"title": "Your cart", "children": [copy.deepcopy(LONG)]}]}


def test_a_long_exercise_is_an_optional_exercise_that_closes_nothing():
    blocks = normalize(long_screen())["blocks"]
    assert blocks[0]["layout"] == "ex" and blocks[0]["optional"] is True and blocks[0]["total"] == 1
    assert problems(normalize(long_screen())) == []


def test_a_long_exercise_needs_a_project_inside_its_folder():
    for path in ("/etc/passwd", "../up.js", "a\\b.js", ""):
        screen = long_screen()
        screen["blocks"][0]["children"][0]["files"][0]["path"] = path
        assert any("not a path inside the project" in p for p in problems(normalize(screen))), path
    screen = long_screen()
    del screen["blocks"][0]["children"][0]["files"]
    assert any("needs files" in p for p in problems(normalize(screen)))


def test_the_project_goes_on_the_route_and_the_page_keeps_its_key():
    llm = AgentLLM(screens=[theory_screen(), long_screen()])
    final, store = run(llm, FakeCourseStore(agent=True))
    assert final["status"] == "done"
    saved = store.saved[0]
    assert list(saved["exercises"]) == ["course-7/2-1"]
    project = saved["exercises"]["course-7/2-1"]
    assert project["files"][0]["path"] == "cart.js" and project["setup"] and project["check"]
    node = saved["pages"][1]["data"]["blocks"][0]["children"][0]
    assert node == {"type": "long", "statement": LONG["statement"], "todos": LONG["todos"], "topic": "Check", "exercise": "course-7/2-1"}
    assert saved["pages"][1]["kind"] == "practice"
    assert "TODO" not in saved["pages"][1]["text"]


def test_the_planner_and_the_writers_know_whether_the_student_has_an_agent():
    llm = AgentLLM()
    _, store = run(llm, FakeCourseStore(agent=True))
    assert store.runs[7]["stages"]["agent"] is True
    assert "has their own AI agent connected" in llm.prompts["plan"][0]
    assert all("has their own AI agent connected" in p for p in llm.prompts["screens"])
    llm = AgentLLM()
    run(llm, FakeCourseStore(agent=False))
    assert "has not connected an AI agent" in llm.prompts["plan"][0]
