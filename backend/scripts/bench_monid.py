"""Time Explore's tool-backed research pass against the real Monid and the configured model.

For each topic it builds a fresh session on an in-memory fake database, runs the same research
plan the Explore stream runs (`run_plan` with the Monid tools), and prints what the model did:
how many lookups it spent before the first run, how long each call took, what the runs cost and
how many real sources (and images) came back. Nothing is written to a real database.

Run from backend/ with the usual `.env` (it needs `MONID_API_KEY` and the Explore model keys):

    .venv/bin/python scripts/bench_monid.py "neuroplasticity" "the Roman aqueducts"
    .venv/bin/python scripts/bench_monid.py --gesture deeper --title "Synaptic pruning" "neuroplasticity"

Monid runs cost real money (a fraction of a cent each); the session budget caps them.
"""

from __future__ import annotations

import argparse
import json
import os
import queue
import sys
import time
from pathlib import Path

os.environ.setdefault("SUPABASE_URL", "http://localhost")
os.environ.setdefault("SUPABASE_SERVICE_KEY", "test")
os.environ.setdefault("CLASS_CODE", "test")

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from app.explore import agent  # noqa: E402
from tests.test_chat_tools import _Client, _ctx  # noqa: E402


def bench(
    topic: str, *, gesture: str, title: str, parent_sources: list[dict], system: str | None = None
) -> dict:
    """One research pass. `system` replaces the orchestrator prompt, to try a variant of it."""
    client = _Client()
    ctx = _ctx(client)
    store = agent.ExploreStore(client, "u1")
    run = agent.prepare_start(ctx, store, topic=topic, prefs={"visual": True})
    if gesture != "start":
        # A second view: a saved first view in focus, and the click that opens `title`.
        view = store.create_view(
            run.session["id"],
            view_id="v1",
            parent_id=None,
            edge="start",
            title=topic,
            icon="lightbulb",
            region="",
            summary="",
            source='root = Page([Text("x")])',
            sources=parent_sources,
            related=[],
            ghosts=[],
            ask=None,
        )
        run.current_view = view
        run.views = [view]
        run.gesture = gesture
        run.text = title
    assert run.monid is not None, "MONID_API_KEY is not set"
    calls: list[dict] = []
    real = run.monid
    run.monid.events = live = queue.Queue()
    arrivals: list[tuple[float, int]] = []

    def timed(name, args):
        started = time.monotonic()
        out = real(name, args)
        ok = name == "run_tool" and out.startswith('{"status":"COMPLETED"')
        arrivals.append((time.monotonic() - t0, live.qsize()))
        calls.append(
            {
                "name": name,
                "at": round(started - t0, 1),
                "took": round(time.monotonic() - started, 1),
                "arg": str(args.get("query") or args.get("endpoint") or "")[:50],
                "provider": args.get("provider") or "",
                "endpoint": args.get("endpoint") or "",
                "ok": ok,
            }
        )
        return out

    llm = agent.get_explore_llm()
    user = agent._orchestrator_user(run, tools_enabled=True)
    t0 = time.monotonic()
    raw = llm.complete_with_tools(system or agent.ORCHESTRATOR_SYSTEM, user, run.monid.schemas(), timed)
    total = round(time.monotonic() - t0, 1)
    plan = agent.normalize_plan(
        raw,
        gesture=run.gesture,
        session=run.session,
        current_view=run.current_view,
        ghost=None,
        topic=run.topic,
        text=run.text,
    )
    session = store.get_session(run.session["id"]) or {}
    events = []
    while not live.empty():
        events.append(live.get_nowait())
    events = [e for e in events if isinstance(e, dict)]
    live_sources = [e["source"] for e in events if e.get("type") == "source"]
    first_source = next((round(at, 1) for at, size in arrivals if any(
        e.get("type") == "source" for e in events[:size])), None)
    runs = [c for c in calls if c["name"] == "run_tool"]
    first_run = runs[0]["at"] if runs else None
    return {
        "topic": topic,
        "gesture": gesture,
        "total_s": total,
        "first_run_at_s": first_run,
        "lookups": sum(1 for c in calls if c["name"] != "run_tool"),
        "runs": len(runs),
        "cost_usd": round(float(session.get("cost_usd") or 0), 5),
        "first_live_source_at_s": first_source,
        "live_sources": len(live_sources),
        "live_with_image": sum(1 for s in live_sources if s.get("image")),
        "sources": len(plan.sources),
        "with_image": sum(1 for s in plan.sources if s.get("image")),
        "calls": calls,
        "source_list": [
            {
                key: source.get(key)
                for key in ("title", "url", "kind", "via", "image", "snippet")
                if source.get(key)
            }
            for source in plan.sources
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("topics", nargs="+")
    parser.add_argument("--gesture", default="start")
    parser.add_argument("--title", default="")
    args = parser.parse_args()
    for topic in args.topics:
        result = bench(topic, gesture=args.gesture, title=args.title, parent_sources=[])
        print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
