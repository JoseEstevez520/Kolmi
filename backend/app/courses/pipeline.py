"""The course chain: Config, Plan, Screens and Review, then the course saved as a Route.

Each stage's output is kept on the run (`course_runs.stages`) as soon as it is there, so the
screen can follow it and a person can see what each agent did.
"""

from __future__ import annotations

import logging
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any

from ..agents.client import LLM
from ..agents.tree import build_index
from ..route_content import problems as route_problems
from .configure import run_config
from .content import plain_text, take_projects
from .plan import run_plan
from .review import run_review
from .schemas import Config, CourseSettings, Plan
from .screens import sources_text, system, write_screen
from .skills import skills_for
from .store import CourseStore

log = logging.getLogger(__name__)

WORKERS = 4


@dataclass
class Agents:
    """A model for each agent; `draw` draws the OpenUI visuals."""

    config: LLM
    plan: LLM
    screens: LLM
    review: LLM
    draw: LLM


def _model(llm: LLM) -> str:
    return getattr(llm, "model", None) or "unknown"


def run_course(
    store: CourseStore,
    agents: Agents,
    *,
    run_id: int,
    user_id: str,
    request: str,
    settings: CourseSettings,
    workers: int = WORKERS,
) -> dict[str, Any]:
    """Make the course and save it; never raises. Returns the run's final fields."""
    stages: dict[str, Any] = {
        "models": {name: _model(getattr(agents, name)) for name in ("config", "plan", "screens", "review", "draw")}
    }
    lock = threading.Lock()

    def save(stage: str, **fields: Any) -> None:
        with lock:
            store.update_run(run_id, stage=stage, stages=stages, **fields)

    try:
        language = store.language()
        tree = store.tree()
        # Whether the student's own AI agent reaches Kolmi over the MCP: what a project on their
        # computer needs. The writers weigh it; it closes nothing by itself.
        agent = store.student_agent(user_id)
        stages["agent"] = agent

        save("config")
        config = run_config(
            agents.config,
            request=request,
            chosen=settings,
            tree=tree,
            notes=store.student_notes(user_id),
            questions=store.student_questions(user_id),
            language=language,
            read_page=store.page,
        )
        stages["config"] = config.model_dump()
        skills = skills_for(config.settings.session, config.settings.focus)

        save("plan")
        plan, reads = run_plan(
            agents.plan, config=config, tree=tree, read_page=store.page, skills=skills, language=language,
            agent=agent,
        )
        stages["plan"] = {**plan.model_dump(), "read": reads}

        pages = [p for p in (store.page(s) for s in dict.fromkeys([*config.sources, *reads])) if p]
        sources = sources_text(pages)
        prompt = system(skills)
        index = build_index(tree)
        screens: list[dict[str, Any] | None] = [None] * len(plan.steps)
        stages["screens"] = [{"title": s.title, "status": "writing"} for s in plan.steps]
        save("screens")

        def write(at: int, note: str = "") -> None:
            try:
                screen = write_screen(
                    agents.screens, agents.draw, system_prompt=prompt, config=config, plan=plan, at=at,
                    sources=sources, language=language, note=note, previous=(screens[at] or {}).get("data"),
                    tree=tree, read_page=store.page, index=index, agent=agent,
                )
                screens[at] = screen
                entry = {"title": plan.steps[at].title, "status": "done", "tries": screen["tries"], "dropped": screen["dropped"], "data": screen["data"]}
            except Exception as exc:  # one screen failing leaves the others
                log.warning("course run %s: step %s failed: %s", run_id, at + 1, exc)
                if screens[at] is None:
                    entry = {"title": plan.steps[at].title, "status": "failed", "error": str(exc)[:500]}
                else:
                    entry = {**stages["screens"][at], "redo_error": str(exc)[:500]}
            if note:
                entry["note"] = note
            stages["screens"][at] = entry
            save("screens")

        with ThreadPoolExecutor(max_workers=workers) as pool:
            list(pool.map(write, range(len(plan.steps))))
        if not any(screens):
            raise ValueError("no screen could be written")

        save("review")
        try:
            review = run_review(
                agents.review, config=config, plan=plan, screens=screens, skills=skills, language=language,
                tree=tree, read_page=store.page,
            )
            stages["review"] = review.model_dump()
            # Leaving a screen out is the reviewer's call, but the course always keeps one.
            drop = {d - 1 for d in review.drop if 0 < d <= len(screens) and screens[d - 1]}
            if len([s for s in screens if s]) > len(drop):
                for at in drop:
                    screens[at] = None
                    stages["screens"][at] = {**stages["screens"][at], "status": "dropped"}
            else:
                drop = set()
            redo = [r for r in review.redo if r.step - 1 not in drop]
            if redo:
                save("review")
                with ThreadPoolExecutor(max_workers=workers) as pool:
                    list(pool.map(lambda r: write(r.step - 1, r.note or "Make it better."), redo))
        except Exception as exc:  # the course goes out without a review rather than not at all
            log.warning("course run %s: the review failed: %s", run_id, exc)
            stages["review"] = {"error": str(exc)[:500]}

        save("save")
        saved = _save(store, run_id=run_id, user_id=user_id, config=config, plan=plan, screens=screens)
        stages["saved"] = saved
        store.log(
            user_id=user_id,
            node_id=saved["route_id"],
            action="created",
            reason=f"Course «{plan.title}» generated (run {run_id}, {len(saved['pages'])} screens)",
        )
        final = {"status": "done", "route_id": saved["route_id"]}
        save("done", **final)
        return final
    except Exception as exc:  # it runs in a thread: the run and the log say what failed
        log.exception("course run %s failed", run_id)
        stages["error"] = str(exc)[:1000]
        final = {"status": "failed", "error": str(exc)[:1000]}
        try:
            save("failed", **final)
            store.log(user_id=user_id, node_id=None, action="flagged", reason=f"Could not make the course (run {run_id}): {exc}")
        except Exception:
            log.exception("could not record the failure of course run %s", run_id)
        return final


def _save(
    store: CourseStore, *, run_id: int, user_id: str, config: Config, plan: Plan, screens: list[dict[str, Any] | None]
) -> dict[str, Any]:
    pages = []
    exercises: dict[str, Any] = {}
    for step, screen in zip(plan.steps, screens):
        if not screen:
            continue
        data, projects = take_projects(screen["data"], key=f"course-{run_id}/{len(pages) + 1}", topic=step.title)
        # The same check the seed makes (scripts/check_route_content.py): a page that fails it
        # would be saved as not written.
        if route_problems(data):
            log.warning("course run %s: step %r left out: %s", run_id, step.title, route_problems(data))
            continue
        exercises.update(projects)
        gated = any(b.get("gate") for b in data["blocks"])
        pages.append({"title": step.title, "kind": "practice" if gated else "theory", "data": data, "text": plain_text(data)})
    if not pages:
        raise ValueError("no screen holds up as a Route page")
    saved = store.save_course(
        run_id=run_id, user_id=user_id, title=plan.title or config.title, description=plan.description, pages=pages,
        exercises=exercises,
    )
    return {**saved, "pages": [p["title"] for p in pages], "exercises": sorted(exercises)}
