"""Print the exact Explore prompts for every gesture, built through the real Run preparation.

Uses in-memory fakes and no network: it is for reading and evaluating the system and user
prompts the orchestrator and the UI agent receive.

Run from backend/:

    SUPABASE_URL=http://localhost SUPABASE_SERVICE_KEY=test CLASS_CODE=test \
        .venv/bin/python scripts/explore_prompt_dump.py [--no-tools]
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("SUPABASE_URL", "http://localhost")
os.environ.setdefault("SUPABASE_SERVICE_KEY", "test")
os.environ.setdefault("CLASS_CODE", "test")

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from app.actions.explore import ExploreStepParams  # noqa: E402
from app.explore import agent  # noqa: E402
from app.explore import monid  # noqa: E402
from tests.fakes import FakeLLM  # noqa: E402
from tests.test_chat_tools import _Client, _ctx  # noqa: E402

TOPIC = "neuroscience"

REGIONS = [
    {"id": "molecules", "title": "Molecules", "icon": "flask"},
    {"id": "cells", "title": "Cells", "icon": "brain"},
    {"id": "circuits", "title": "Circuits", "icon": "network"},
    {"id": "behaviour", "title": "Behaviour", "icon": "users"},
]

START_SOURCE = (
    'root = Page([hero, t, c])\n'
    'hero = Figure("A neuron passes a signal to the next one.", [a, ar, b])\n'
    'a = Chip("Presynaptic neuron", "violet", "brain")\n'
    'ar = Arrow("neurotransmitter")\n'
    'b = Chip("Postsynaptic neuron", "cyan", "brain")\n'
    't = Text("**A synapse is a gap about 20 nanometres wide.**")\n'
    'c = Card("The synapse", "How neurons pass signals.", "https://example.com/synapse")'
)

START_PLAN = {
    "title": "How neurons talk",
    "icon": "brain",
    "region": "cells",
    "summary": "Signals cross the synapse.",
    "brief": "Lead with a Figure of a synapse; one bold line on its width.",
    "sources": [
        {
            "title": "Synaptic transmission",
            "url": "https://example.com/synapse",
            "kind": "paper",
            "via": "monid/exa/search",
            "provider": "exa",
            "snippet": "A review of chemical synaptic transmission.",
        }
    ],
    "related": [{"title": "Glia", "icon": "brain", "relation": "part_of"}],
    "ghosts": [{"title": "Dopamine", "icon": "flask", "region": "cells", "relation": "related"}],
    "regions": REGIONS,
}

DEEPER_PLAN = {
    "title": "Inside the synapse",
    "icon": "flask",
    "region": "cells",
    "summary": "Vesicles release neurotransmitter across the gap.",
    "brief": "Show the release steps with a Figure; one bold line on calcium.",
    "sources": [],
    "related": [],
    "ghosts": [],
}

WHAT_IF_PLAN = {
    "title": "How neurons talk",
    "icon": "brain",
    "region": "cells",
    "summary": "Signals cross the synapse.",
    "brief": "Replace the width line with what a 200 nm gap would change about diffusion time.",
    "sources": [],
    "related": [],
    "ghosts": [],
    "in_place": True,
}

ASKED_PLAN = {
    "title": "Synapse vs hormone signal",
    "icon": "network",
    "region": "molecules",
    "summary": "A synapse is fast and local; a hormone signal is slower and broadcast.",
    "brief": "Compare a synapse with a hormone signal in a Table and one bold line on speed.",
    "sources": [],
    "related": [],
    "ghosts": [],
}


def _prepare(ctx, store):
    run = agent.prepare_start(ctx, store, topic=TOPIC, prefs={"visual": True})
    return run


def _seed_view(ctx, store, run, plan_raw, source):
    plan = agent.normalize_plan(
        plan_raw,
        gesture="start",
        session=run.session,
        current_view=None,
        ghost=None,
        topic=run.topic,
        text="",
    )
    if plan.regions:
        updated = store.update_session(run.session["id"], {"regions": plan.regions})
        run.session = updated or {**run.session, "regions": plan.regions}
    target = agent.build_target(run, plan)
    row, _ = agent.save_full_view(run, target, source)
    run.plan = plan
    run.target = target
    return row


def _step(ctx, store, view, params, raw_plan):
    run = agent.prepare_step(ctx, store, params)
    plan = agent.normalize_plan(
        raw_plan,
        gesture=run.gesture,
        session=run.session,
        current_view=run.current_view,
        ghost=run.ghost,
        topic=run.topic,
        text=run.text,
    )
    run.plan = plan
    return run, plan


def _print_pair(label: str, system: str, user: str) -> None:
    print(f"\n{'=' * 78}\n{label}\n{'=' * 78}")
    print("--- SYSTEM ---")
    print(system)
    print("--- USER ---")
    print(user)


def main() -> None:
    tools = "--no-tools" not in sys.argv
    previous_monid = monid.get_monid
    if tools:
        class FakeMonid:
            pass

        monid.get_monid = lambda: FakeMonid()
    else:
        monid.get_monid = lambda: None
    try:
        client = _Client()
        ctx = _ctx(client)
        store = agent.ExploreStore(client, "u1")
        llm = FakeLLM()
        print(f"# Explore prompts for topic {TOPIC!r} (Monid tools: {tools})")

        start = _prepare(ctx, store)
        _print_pair(
            "ORCHESTRATOR · start",
            agent.ORCHESTRATOR_SYSTEM,
            agent._orchestrator_user(start, tools_enabled=tools),
        )
        _print_pair(
            "UI AGENT · full view (start)",
            agent.view_system(llm),
            agent._view_user(start, agent.normalize_plan(
                START_PLAN, gesture="start", session=start.session, current_view=None,
                ghost=None, topic=start.topic, text="",
            )),
        )

        start_view = _seed_view(ctx, store, start, START_PLAN, START_SOURCE)
        start.views = store.views_for(start.session["id"])
        start.current_view = start_view
        session_id = start.session["id"]
        view = start_view

        deeper, _ = _step(
            ctx,
            store,
            view,
            ExploreStepParams(
                session_id=session_id,
                from_view_id=view["id"],
                gesture="deeper",
                piece={"kind": "related", "ref": "Glia", "text": "Glia"},
            ),
            DEEPER_PLAN,
        )
        _print_pair(
            "ORCHESTRATOR · deeper (related piece)",
            agent.ORCHESTRATOR_SYSTEM,
            agent._orchestrator_user(deeper, tools_enabled=tools),
        )

        beside, _ = _step(
            ctx,
            store,
            view,
            ExploreStepParams(
                session_id=session_id,
                from_view_id=view["id"],
                gesture="beside",
                piece={"kind": "related", "ref": "Glia", "text": "Glia"},
            ),
            DEEPER_PLAN,
        )
        _print_pair(
            "ORCHESTRATOR · beside (related piece)",
            agent.ORCHESTRATOR_SYSTEM,
            agent._orchestrator_user(beside, tools_enabled=tools),
        )

        block_piece = {
            "kind": "block",
            "ref": "t",
            "text": "A synapse is a gap about 20 nanometres wide.",
        }
        what_if, what_if_plan = _step(
            ctx,
            store,
            view,
            ExploreStepParams(
                session_id=session_id,
                from_view_id=view["id"],
                gesture="what_if",
                piece=block_piece,
                text="What if the gap were ten times wider?",
            ),
            WHAT_IF_PLAN,
        )
        _print_pair(
            "ORCHESTRATOR · what_if (block piece)",
            agent.ORCHESTRATOR_SYSTEM,
            agent._orchestrator_user(what_if, tools_enabled=tools),
        )
        _print_pair(
            "UI AGENT · single statement (what_if)",
            agent.statement_system(llm),
            agent._statement_user(
                what_if,
                what_if_plan,
                "t",
                agent.statement_text(START_SOURCE, "t"),
            ),
        )

        asked, asked_plan = _step(
            ctx,
            store,
            view,
            ExploreStepParams(
                session_id=session_id,
                from_view_id=view["id"],
                gesture="asked",
                text="show me how it compares to a hormone signal",
            ),
            ASKED_PLAN,
        )
        _print_pair(
            "ORCHESTRATOR · asked (no selected piece)",
            agent.ORCHESTRATOR_SYSTEM,
            agent._orchestrator_user(asked, tools_enabled=tools),
        )
        _print_pair(
            "UI AGENT · full view (asked)",
            agent.view_system(llm),
            agent._view_user(asked, asked_plan),
        )
    finally:
        monid.get_monid = previous_monid


if __name__ == "__main__":
    main()
