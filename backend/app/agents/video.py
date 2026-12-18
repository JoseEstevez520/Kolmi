"""The video planner: a course page in, a lesson plan in OpenUI Lang out.

The model writes the whole lesson (narration and what is drawn) as one OpenUI Lang program from
the catalogue of the page's subject. The plan is checked by OpenUI's own parser and the
catalogue's limits (app/video/validate.py) before anything is paid for, and the errors, written for
a model, go back to it for another try. Nothing here renders, speaks or stores.
"""

from __future__ import annotations

import logging
import re
import time
from typing import Any

from pydantic import BaseModel

from ..video import images
from ..video.validate import SUBJECTS, prompt_for, validate_plan

log = logging.getLogger(__name__)

MAX_ATTEMPTS = 3  # the first try and up to two corrections
_FENCE = re.compile(r"^```[a-zA-Z]*\n(.*?)\n```\s*$", re.DOTALL)
# A picture is named by Image("id") and also by a piece that shows one (Figure("id", ...)): its id is the
# piece's first string, so any call whose first argument is one of the ids it was given counts.
_IMAGE_USE = re.compile(r'\b[A-Z]\w*\(\s*"([^"]+)"')


class Plan(BaseModel):
    title: str
    subject: str
    source: str
    narrations: list[str]
    seconds: int
    attempts: int
    usage: dict[str, int]
    # the images the plan actually uses, in the order they first appear in the source
    images: list[Any] = []
    # what each failed attempt was told, in order: how the model gets it wrong before it gets it right
    corrections: list[list[str]] = []


def _program(text: str) -> str:
    """The model's reply as OpenUI Lang: a code fence around it is dropped."""
    text = text.strip()
    fenced = _FENCE.match(text)
    return (fenced.group(1) if fenced else text).strip()


class PlanFailed(ValueError):
    def __init__(self, errors: list[dict[str, str]], attempts: int) -> None:
        super().__init__("the model's plan did not pass the checks")
        self.errors = errors
        self.attempts = attempts


def _topic(title: str, content: str) -> str:
    head = " ".join(str(content or "").split())[:200]
    return f"{title}: {head}".strip()


# Subjects the engine already draws itself (code, equations, plots): a photo is rarely the point.
TECHNICAL = ("programming", "maths")


def _image_queries(llm, title: str, content: str, subject: str = "educational") -> tuple[list[str], str]:
    """Search queries for images that help: up to 5, one per thing worth showing (the subject, each
    period, person, place, species or object the page talks about). For a technical subject the
    model may answer none; for any other it is asked to find at least two."""
    technical = subject in TECHNICAL
    system = (
        "You choose image search queries for a short lesson video. An image (a photo, a map, a "
        "diagram) is worth showing when it helps a student see THIS material, never as decoration."
    )
    want = (
        "If no image would help (a programming or maths page the engine already draws), answer with "
        "an empty list. "
        if technical
        else "A page about people, places, history, nature, science, health, economy or culture almost always "
        "has images that help: name at least two, one to open the topic and one for each main period, "
        "person, place, species or object the page covers. Include one query for the real thing as a clear, "
        "well-lit photograph (a living thing or an object in its own setting: \"green leaf sunlight\"), "
        "not only microscope pictures and diagrams, which a beginner cannot read at a glance. "
    )
    user = (
        f"Page title: {title}\n\n{content[:2500]}\n\n"
        "Name up to 5 search queries. A query is the name of ONE concrete thing as a photo, map or "
        "diagram would be titled on Wikimedia Commons: two to four words, a place, a person, an object, "
        "a species, a monument or a map (\"Roman Forum\", \"Augustus of Prima Porta\", \"Roman Empire map\", "
        "\"plant cell\"), preferably in English. Never a sentence, never a comparison, never several "
        f"things. {want}"
        'Also say the language the page is written in, as a two-letter code. '
        'Answer JSON: {"queries": ["..."], "language": "es"}.'
    )
    try:
        data = llm.complete_json(system, user)
        queries = data.get("queries") or []
        language = str(data.get("language") or "").strip().lower()[:2]
    except Exception:
        log.warning("the model could not choose image queries", exc_info=True)
        return [], ""
    return [str(q).strip() for q in queries[:5] if str(q).strip()], language


def find_images(llm, vision, client, node_id: int, title: str, content: str, *, limit: int = 8, subject: str = "educational") -> list[Any]:
    """The images the model may use for a page, chosen with context.

    The model names up to 3 queries (or none); candidates come from the course's own files first,
    then Commons and Openverse; the optional vision pass keeps only the accurate and useful ones,
    at most `limit`. The list is empty when no image would help or none could be found, and a
    failure at any point returns what was found rather than breaking the plan.
    """
    queries, language = _image_queries(llm, title, content, subject)
    if not queries:
        return []
    topic = _topic(title, content)
    candidates: list[Any] = []
    seen: set[str] = set()

    def add(batch: list[Any]) -> None:
        for candidate in batch:
            if candidate.id and candidate.id not in seen:
                seen.add(candidate.id)
                candidates.append(candidate)

    add(images.course_images(client, images.descendant_ids(client, node_id)))
    http = images.http_client()
    try:
        for query in queries:
            add(images.search_commons(query, images.SEARCH_LIMIT, http))
            time.sleep(images.RATE_LIMIT_PAUSE)
            add(images.search_openverse(query, images.SEARCH_LIMIT, http))
            time.sleep(images.RATE_LIMIT_PAUSE)
            if len(candidates) >= images.CANDIDATE_CAP:
                break
    finally:
        http.close()
    candidates = candidates[: images.CANDIDATE_CAP]
    if not candidates:
        return []
    # The frame is wide: pictures wider than tall are looked at first, so they take the places of a short list.
    candidates.sort(key=lambda c: 0 if c.width >= 1.15 * c.height else 1)
    if vision is None:
        log.info("no vision pass; keeping %d candidates by licence and title", len(candidates))
        return candidates[:limit]
    kept: list[Any] = []
    for candidate in candidates:
        time.sleep(images.DOWNLOAD_PAUSE)  # each look downloads the image: not in a burst
        verdict = vision(topic, candidate, language) if language else vision(topic, candidate)
        if verdict.get("ok"):
            kept.append(candidate)
            if len(kept) >= limit:
                break
    # A tall picture would be a narrow strip in a wide frame: with wide ones to choose from, leave it out.
    if any(c.width >= 1.15 * c.height for c in kept):
        kept = [c for c in kept if c.width >= 0.8 * c.height]
    return kept


def _image_line(candidate: Any) -> str:
    what = (candidate.description or "").strip() or candidate.title
    return f"{candidate.id} | {candidate.title} | {what} | {candidate.license} | {candidate.width}x{candidate.height}"


def _used_image_ids(source: str) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for image_id in _IMAGE_USE.findall(source):
        if image_id not in seen:
            seen.add(image_id)
            out.append(image_id)
    return out


def plan_video(llm, *, title: str, content: str, instruction: str, subject: str = "general", images: list[Any] | None = None) -> Plan:
    if subject not in SUBJECTS:
        raise ValueError(f"Unknown subject {subject!r}")
    system = prompt_for(subject)
    brief = f"Page title: {title}\nRequest: {instruction or 'Explain this page as a short lesson.'}\nCourse material:\n{content}"
    ids = None
    if images:
        listing = "\n".join(_image_line(c) for c in images)
        brief += (
            f"\n\nImages you may use:\n{listing}\n\n"
            'Use Image("<id>", "<short caption>") with an id from the list. An image is drawn LARGE and slowly '
            "zoomed, with its credit under it: open the video with the best picture of the subject, and give "
            "each period, person, place or object its own screen with its own picture, written as the first "
            "thing in the beat that speaks of it; one Image per screen, never an id not in the list, never "
            "as filler, and a screen with no good picture simply has none. What stands beside a picture "
            "is large only when it is short: list items and notes of about 20 characters at most. A caption says "
            "only what the picture's description says or what anyone can see: never name a species, place or "
            "person the description does not name."
        )
        if any(c.id.startswith("diagram:") for c in images):
            brief += (
                '\nIds that start with "diagram:" are figures the course page already draws, with their words '
                "on them: show one, whole and large, on the screen that explains the same idea, instead of "
                "drawing it again with a Diagram of your own."
            )
        ids = [c.id for c in images]
    user, errors, corrections = brief, [], []
    for attempt in range(1, MAX_ATTEMPTS + 1):
        source = _program(llm.complete_text(system, user))
        result = validate_plan(source, subject, images=ids)
        if result["ok"]:
            usage: dict[str, Any] = getattr(llm, "usage", {}) or {}
            used = [c for c in (images or []) if c.id in _used_image_ids(source)]
            return Plan(
                title=result["title"],
                subject=subject,
                source=source,
                narrations=result["says"],
                seconds=result["seconds"],
                attempts=attempt,
                usage={"input": usage.get("input", 0), "output": usage.get("output", 0)},
                images=used,
                corrections=corrections,
            )
        errors = result["errors"]
        corrections.append([f"{e['where']}: {e['message']}" for e in errors])
        listing = "\n".join(f"- {e['where']}: {e['message']}" for e in errors[:12])
        user = f"{brief}\n\nYour previous plan:\n{source}\n\nIt has these problems; write the whole plan again with them fixed:\n{listing}"
    raise PlanFailed(errors, MAX_ATTEMPTS)
