"""Build the exact system and user messages Kolmi sends for the two fast features.

Loads the product's own `backend/app/agents/prompts.py` (and its OpenUI parser) without any
third-party dependency: only the two small names `prompts.py` needs from `class_settings` are
stubbed. This keeps the benchmark from drifting from the prompts students actually get.

The user message mirrors `backend/app/actions/chat.py` (`_note`, `_gate`, `stream_chat`) and
`backend/app/agents/chat.py` (`_prompt`):
- note: no page tree, no timetable, no web search or tools; today, subject, note, question.
- reader: same plus `<note>` with the reading context, history with the glance for detail.

`today` is frozen so repeated runs see the same prompt. It matches the product's localized
`_today_text(language)`.
"""

from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
AGENTS = REPO / "backend" / "app" / "agents"

TODAY = {
    "en": "Thursday, 2026-12-17",
    "es": "Jueves, 2026-12-17",
}

_MODULES: dict[str, Any] | None = None


def load_prompt_modules() -> dict[str, Any]:
    """Import the pure-Python pieces of `backend/app/agents` under stubbed package names."""
    global _MODULES
    if _MODULES is not None:
        return _MODULES

    app_pkg = types.ModuleType("kolmi_bench_app")
    app_pkg.__path__ = [str(REPO / "backend" / "app")]
    agents_pkg = types.ModuleType("kolmi_bench_app.agents")
    agents_pkg.__path__ = [str(AGENTS)]

    class_settings = types.ModuleType("kolmi_bench_app.class_settings")
    class_settings.LANGUAGES = {"en": "English", "es": "Spanish"}
    class_settings.FALLBACK_LANGUAGE = "en"
    class_settings.language_name = lambda code: class_settings.LANGUAGES.get(
        code, class_settings.LANGUAGES["en"]
    )

    sys.modules["kolmi_bench_app"] = app_pkg
    sys.modules["kolmi_bench_app.agents"] = agents_pkg
    sys.modules["kolmi_bench_app.class_settings"] = class_settings

    def load(name: str, path: Path, *, package: bool = False) -> Any:
        spec = importlib.util.spec_from_file_location(
            name,
            path,
            submodule_search_locations=[str(path.parent)] if package else None,
        )
        if spec is None or spec.loader is None:
            raise ImportError(f"cannot load {path}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        return module

    openui = load(
        "kolmi_bench_app.agents.openui",
        AGENTS / "openui" / "__init__.py",
        package=True,
    )
    prompts = load("kolmi_bench_app.agents.prompts", AGENTS / "prompts.py")
    _MODULES = {"prompts": prompts, "openui": openui}
    return _MODULES


def language(case: dict[str, Any]) -> str:
    lang = case.get("language", "en")
    return lang if lang in TODAY else "en"


def build_messages(case: dict[str, Any], *, today: str | None = None) -> dict[str, str]:
    """Return `{mode, language, system, user}` exactly as the backend would build them."""
    modules = load_prompt_modules()
    prompts = modules["prompts"]

    lang = language(case)
    day = today if today is not None else TODAY[lang]
    mode = case["mode"]
    question = case["question"].strip()

    if mode == "note":
        system = prompts.note_system(lang)
        subject = case.get("subject") or {}
        where = subject.get("path") or subject.get("title") or ""
        about = (subject.get("about") or "").strip()
        open_page = f"\n\nSubject for this note: {where}" + (f"\n{about}" if about else "")
        note_text = case["note"].strip()[-6000:]
        writing = f"\n\nThe note the student is writing:\n<note>\n{note_text}\n</note>"
        user = f"\n\nToday: {day}{open_page}{writing}\n\nQuestion: {question}"
        return {"mode": mode, "language": lang, "system": system, "user": user}

    detailed = mode == "reader_detail"
    if mode not in ("reader", "reader_detail"):
        raise ValueError(f"unknown mode: {mode}")
    system = prompts.reader_system(lang, detailed=detailed)
    said = ""
    if detailed and case.get("glance"):
        glance = case["glance"].strip()[:1200]
        said = (
            "\n\nThe conversation so far, last message at the end:\n"
            f"You: {glance}"
        )
    context = case["context"].strip()[-6000:]
    writing = f"\n\nSource passage being read:\n<note>\n{context}\n</note>"
    user = f"\n\nToday: {day}{said}{writing}\n\nQuestion: {question}"
    return {"mode": mode, "language": lang, "system": system, "user": user}


if __name__ == "__main__":
    import json

    cases = json.loads((Path(__file__).parent / "cases.json").read_text())["cases"]
    for case in cases[:1] + [c for c in cases if c["mode"] == "reader_detail"][:1]:
        built = build_messages(case)
        print(case["id"], built["mode"], "system", len(built["system"]), "user", len(built["user"]))
        print(repr(built["user"][:260]))
