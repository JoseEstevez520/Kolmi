"""One call to a course agent: JSON in its schema, with one retry that shows it the error."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from ..agents.client import LLM
from ..class_settings import language_name

T = TypeVar("T", bound=BaseModel)


def language_line(language: str) -> str:
    return f"Everything the student reads is written in {language_name(language)}."


def ask(
    llm: LLM,
    system: str,
    user: str,
    schema: type[T],
    *,
    tools: list[dict[str, Any]] | None = None,
    run_tool: Callable[[str, dict[str, Any]], str] | None = None,
    fix: Callable[[dict[str, Any]], dict[str, Any]] = lambda answer: answer,
) -> T:
    """The model's answer as `schema`. If it doesn't fit, it is asked once more with the error;
    `fix` tidies an answer before it is checked."""
    error = ""
    for attempt in range(2):
        prompt = user if not error else f"{user}\n\nYour previous answer could not be used: {error}\nAnswer again with the whole JSON object."
        try:
            if tools and run_tool:
                answer = llm.complete_with_tools(system, prompt, tools, run_tool)
            else:
                answer = llm.complete_json(system, prompt)
            return schema.model_validate(fix(answer))
        except (ValidationError, ValueError, json.JSONDecodeError) as exc:
            error = str(exc)[:1500]
            if attempt:
                raise ValueError(f"the answer did not fit: {error}") from exc
    raise AssertionError("unreachable")
