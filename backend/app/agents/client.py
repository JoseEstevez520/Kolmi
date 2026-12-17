from __future__ import annotations

import json
import logging
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from typing import Any, Callable, Iterator, Protocol
from urllib.parse import urlparse

from ..config import get_settings

log = logging.getLogger(__name__)


class LLM(Protocol):
    """The bit of the model the pass needs. Swapped for a fake in tests."""

    def complete_json(self, system: str, user: str) -> dict[str, Any]: ...

    def complete_text(self, system: str, user: str) -> str: ...

    def complete_with_tools(
        self,
        system: str,
        user: str,
        tools: list[dict[str, Any]],
        run_tool: Callable[[str, dict[str, Any]], str],
    ) -> dict[str, Any]:
        """Let the model call `tools` (each answered by `run_tool`) until it answers JSON."""
        ...

    def stream_with_tools(
        self,
        system: str,
        user: str,
        tools: list[dict[str, Any]],
        run_tool: Callable[[str, dict[str, Any]], str],
        max_rounds: int = ...,
    ) -> Iterator[dict[str, str]]:
        """Like `complete_with_tools`, but the answer is plain text, streamed. Yields
        `{"type": "status", "text": ...}` when a tool runs and `{"type": "token", "text": ...}`
        for each piece of the answer."""
        ...


# A guard against a loop that never ends, not a budget: normal use never gets near it. Past it,
# the model is asked to answer with what it has.
MAX_TOOL_ROUNDS = 50
STOP_TOOLS = "No more tool calls. Answer now with the JSON, with what you have."
MAX_EMPTY_ANSWERS = 2
EMPTY_ANSWER = (
    "Your last message had no answer in it. Call a tool if you still need one, or answer now "
    "with the JSON object."
)
STOP_TOOLS_TEXT = "No more tool calls. Answer now, with what you have."
EMPTY_ANSWER_TEXT = (
    "Your last message had no answer in it. Call a tool if you still need one, or answer now."
)


def tool_status(name: str, args: dict[str, Any]) -> str:
    """A short line for the person about the tool the model is running."""
    if name == "read_page":
        return f"Reading page {args['node_id']}..." if "node_id" in args else "Reading a page..."
    if name == "search_web":
        return "Searching the web..."
    return f"Using {name.replace('_', ' ')}..."


def _run_tool_calls(calls: list[Any], run_tool: Callable[[str, dict[str, Any]], str]) -> list[str]:
    """The result of each tool call of one turn, in order.

    A runner that says it is safe (`parallel_safe`) gets the turn's calls at once, so two slow
    searches cost the longer one, not both; any other runner is called one after another.
    """

    def one(call: Any) -> str:
        try:
            args = json.loads(call.function.arguments or "{}")
        except ValueError:
            args = {}
        return run_tool(call.function.name, args if isinstance(args, dict) else {})

    if len(calls) > 1 and getattr(run_tool, "parallel_safe", False):
        with ThreadPoolExecutor(max_workers=len(calls)) as pool:
            return list(pool.map(one, calls))
    return [one(call) for call in calls]


def _json_object(content: str | None) -> dict[str, Any] | None:
    """The model's reply as a JSON object, or None when it is blank or isn't one."""
    try:
        value = json.loads(content or "")
    except ValueError:
        return None
    return value if isinstance(value, dict) else None


class OpenAILLM:
    """Any OpenAI-compatible chat endpoint; DeepSeek is the default.

    `gateway` marks an endpoint that builds the page prompt from a short config block (the
    OpenUI Gateway) instead of being sent the whole catalogue.
    """

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str,
        model: str,
        gateway: bool = False,
        thinking: bool = True,
        reasoning_effort: str | None = None,
        extra_body: dict[str, Any] | None = None,
    ) -> None:
        from openai import OpenAI

        self.model = model
        self.gateway = gateway
        body = (
            {"thinking": {"type": "disabled"}} if not thinking and "deepseek" in base_url else None
        )
        if reasoning_effort is not None:
            body = {"reasoning_effort": reasoning_effort}
        if extra_body:
            body = {**(body or {}), **extra_body}
        self._no_thinking = body
        self._client = OpenAI(api_key=api_key, base_url=base_url)

    def complete_json(self, system: str, user: str) -> dict[str, Any]:
        response = self._client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            response_format={"type": "json_object"},
            temperature=0.2,
            extra_body=self._no_thinking,
        )
        content = response.choices[0].message.content or "{}"
        return json.loads(content)

    def complete_with_tools(
        self,
        system: str,
        user: str,
        tools: list[dict[str, Any]],
        run_tool: Callable[[str, dict[str, Any]], str],
    ) -> dict[str, Any]:
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]
        empty_answers = 0
        for _ in range(MAX_TOOL_ROUNDS):
            response = self._client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=tools,
                response_format={"type": "json_object"},
                temperature=0.2,
            )
            message = response.choices[0].message
            if not message.tool_calls:
                answer = _json_object(message.content)
                if answer is not None:
                    return answer
                # JSON mode sometimes answers with nothing but blanks after a tool's result: ask
                # again, a couple of times, before giving up.
                empty_answers += 1
                if empty_answers > MAX_EMPTY_ANSWERS:
                    raise ValueError("the model answered without a JSON object")
                messages.append({"role": "user", "content": EMPTY_ANSWER})
                continue
            messages.append(message.model_dump(exclude_none=True))
            for call, content in zip(
                message.tool_calls, _run_tool_calls(message.tool_calls, run_tool)
            ):
                messages.append({"role": "tool", "tool_call_id": call.id, "content": content})
        log.warning("still calling tools after %d rounds; asking for the answer", MAX_TOOL_ROUNDS)
        messages.append({"role": "user", "content": STOP_TOOLS})
        response = self._client.chat.completions.create(
            model=self.model,
            messages=messages,
            response_format={"type": "json_object"},
            temperature=0.2,
        )
        return json.loads(response.choices[0].message.content or "{}")

    def stream_with_tools(
        self,
        system: str,
        user: str,
        tools: list[dict[str, Any]],
        run_tool: Callable[[str, dict[str, Any]], str],
        max_rounds: int = MAX_TOOL_ROUNDS,
    ) -> Iterator[dict[str, str]]:
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]
        empty_answers = 0
        for _ in range(max_rounds):
            request: dict[str, Any] = {
                "model": self.model,
                "messages": messages,
                "temperature": 0.2,
                "stream": True,
                "extra_body": self._no_thinking,
            }
            if tools:
                request["tools"] = tools
            stream = self._client.chat.completions.create(**request)
            text = ""
            calls: dict[int, dict[str, Any]] = {}
            finish_reason: str | None = None
            for chunk in stream:
                if not chunk.choices:
                    continue
                choice = chunk.choices[0]
                if choice.finish_reason:
                    finish_reason = choice.finish_reason
                delta = choice.delta
                # Tool calls arrive in pieces, told apart by their index.
                for piece in getattr(delta, "tool_calls", None) or []:
                    call = calls.setdefault(piece.index, {"id": "", "name": "", "arguments": ""})
                    call["id"] = piece.id or call["id"]
                    # What a provider adds to a call has to go back with it: Gemini refuses the
                    # next round without its thought signature.
                    if extra := getattr(piece, "extra_content", None):
                        call["extra_content"] = extra
                    if piece.function:
                        if piece.function.name and not call["name"]:
                            # Said as soon as the model picks a tool, not when its round ends.
                            yield {"type": "status", "text": tool_status(piece.function.name, {})}
                        call["name"] += piece.function.name or ""
                        call["arguments"] += piece.function.arguments or ""
                if delta.content and not calls:
                    text += delta.content
                    yield {"type": "token", "text": delta.content}
            if not calls:
                if finish_reason != "stop":
                    raise ValueError(f"the model stopped early ({finish_reason or 'incomplete stream'})")
                if text.strip():
                    return
                empty_answers += 1
                if empty_answers > MAX_EMPTY_ANSWERS:
                    raise ValueError("the model answered with nothing")
                messages.append({"role": "user", "content": EMPTY_ANSWER_TEXT})
                continue
            if finish_reason not in ("tool_calls", "stop"):
                raise ValueError(f"the model stopped early ({finish_reason or 'incomplete stream'})")
            ordered = [calls[i] for i in sorted(calls)]
            messages.append(
                {
                    "role": "assistant",
                    "content": text or None,
                    "tool_calls": [
                        {
                            "id": c["id"],
                            "type": "function",
                            "function": {"name": c["name"], "arguments": c["arguments"]},
                            **({"extra_content": c["extra_content"]} if "extra_content" in c else {}),
                        }
                        for c in ordered
                    ],
                }
            )
            for call in ordered:
                try:
                    args = json.loads(call["arguments"] or "{}")
                except ValueError:
                    args = {}
                if not isinstance(args, dict):
                    args = {}
                yield {"type": "status", "text": tool_status(call["name"], args)}
                messages.append(
                    {"role": "tool", "tool_call_id": call["id"], "content": run_tool(call["name"], args)}
                )
        log.warning("still calling tools after %d rounds; asking for the answer", max_rounds)
        messages.append({"role": "user", "content": STOP_TOOLS_TEXT})
        final = self._client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.2,
            stream=True,
            extra_body=self._no_thinking,
        )
        finish_reason = None
        for chunk in final:
            if not chunk.choices:
                continue
            choice = chunk.choices[0]
            if choice.finish_reason:
                finish_reason = choice.finish_reason
            if choice.delta.content:
                yield {"type": "token", "text": choice.delta.content}
        if finish_reason != "stop":
            raise ValueError(f"the model stopped early ({finish_reason or 'incomplete stream'})")

    def complete_text(self, system: str, user: str) -> str:
        response = self._client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=0.2,
            extra_body=self._no_thinking,
        )
        choice = response.choices[0]
        if getattr(choice, "finish_reason", "stop") not in (None, "stop"):
            raise ValueError(f"the model stopped early ({choice.finish_reason})")
        return choice.message.content or ""


@lru_cache
def get_llm() -> LLM:
    settings = get_settings()
    return OpenAILLM(
        api_key=settings.llm_api_key,
        base_url=settings.llm_base_url,
        model=settings.llm_model,
        thinking=settings.llm_thinking,
    )


@lru_cache
def get_chat_llm() -> LLM:
    """The model the chat answers with: `chat_model` when it is set, else the main one."""
    settings = get_settings()
    return OpenAILLM(
        api_key=settings.llm_api_key,
        base_url=settings.llm_base_url,
        model=settings.chat_model or settings.llm_model,
        thinking=settings.chat_thinking,
    )


@lru_cache
def get_note_llm() -> LLM | None:
    settings = get_settings()
    if not settings.note_model:
        return None
    return OpenAILLM(
        api_key=settings.llm_api_key,
        base_url=settings.llm_base_url,
        model=settings.note_model,
        thinking=settings.chat_thinking,
        reasoning_effort=settings.note_reasoning_effort,
    )


COURSE_AGENTS = ("config", "plan", "screens", "review", "draw")


@lru_cache
def get_course_llm(agent: str) -> LLM:
    """The model of one of the course generator's agents (see `COURSE_AGENTS`): its own when it is
    set, else the course's, else the chat's, which is the fast one, else the main one."""
    settings = get_settings()
    model = (
        getattr(settings, f"course_{agent}_model")
        or settings.course_model
        or settings.chat_model
        or settings.llm_model
    )
    return OpenAILLM(
        api_key=settings.llm_api_key,
        base_url=settings.llm_base_url,
        model=model,
        thinking=settings.course_thinking,
    )


@lru_cache
def get_web_llm() -> LLM | None:
    """The web model, when one is set; otherwise the main model writes the pages."""
    settings = get_settings()
    if not (settings.web_api_key and settings.web_model):
        return None
    return OpenAILLM(
        api_key=settings.web_api_key,
        base_url=settings.web_base_url or settings.llm_base_url,
        model=settings.web_model,
        gateway=settings.web_prompt == "gateway",
    )


def _explore_effort(base_url: str) -> str | None:
    """Gemini thinks before answering unless told otherwise, and `thinking` is DeepSeek's switch
    only. Explore's views are watched as they appear, so ask for the lowest effort it accepts."""
    if get_settings().explore_thinking or "generativelanguage.googleapis.com" not in base_url:
        return None
    return "low"


def _host(url: str) -> str:
    return (urlparse((url or "").strip()).hostname or "").lower()


def _same_host(left: str, right: str) -> bool:
    host = _host(left)
    return bool(host) and host == _host(right)


def _key_for_host(base_url: str, settings: Any, own_key: str = "") -> str:
    """A key for `base_url`'s host: its own, else a configured key whose base is the same host.
    A key is never sent to a host other than the one it was configured for."""
    if own_key:
        return own_key
    host = _host(base_url)
    if not host:
        return ""
    pairs = (
        (settings.explore_web_api_key, settings.explore_web_base_url),
        (settings.explore_fast_api_key, settings.explore_fast_base_url),
        (settings.web_api_key, settings.web_base_url or settings.llm_base_url),
        (settings.llm_api_key, settings.llm_base_url),
    )
    for key, key_base in pairs:
        if key and _host(key_base) == host:
            return key
    return ""


def _extra_body(raw: str, label: str) -> dict[str, Any] | None:
    """A JSON object from an env var, ignored with a warning when it is malformed."""
    text = (raw or "").strip()
    if not text:
        return None
    try:
        value = json.loads(text)
    except ValueError:
        log.warning("%s is not valid JSON; ignoring it", label)
        return None
    if not isinstance(value, dict):
        log.warning("%s must be a JSON object; ignoring it", label)
        return None
    return value


@lru_cache
def get_explore_llm() -> LLM:
    """Explore's planner: `explore_model`, else the chat's fast model, else the main one."""
    settings = get_settings()
    return OpenAILLM(
        api_key=settings.llm_api_key,
        base_url=settings.llm_base_url,
        model=settings.explore_model or settings.chat_model or settings.llm_model,
        thinking=settings.explore_thinking,
        reasoning_effort=_explore_effort(settings.llm_base_url),
    )


def get_explore_fast_llm() -> LLM:
    """Explore's fast first pass: `explore_fast_model` when set, else the planner's model.
    With `explore_fast_base_url`/`explore_fast_api_key` it can use its own endpoint and extra
    request body; if that endpoint has no key for its host, the planner's model is used instead."""
    settings = get_settings()
    if not settings.explore_fast_model:
        return get_explore_llm()
    base_url = settings.explore_fast_base_url.strip()
    own_key = settings.explore_fast_api_key.strip()
    if base_url:
        api_key = _key_for_host(base_url, settings, own_key)
        if not api_key:
            log.warning(
                "Explore fast endpoint %s has no API key for its host; using the planner model",
                base_url,
            )
            return get_explore_llm()
    else:
        base_url = settings.llm_base_url
        api_key = own_key or settings.llm_api_key
    return OpenAILLM(
        api_key=api_key,
        base_url=base_url,
        model=settings.explore_fast_model,
        thinking=settings.explore_thinking,
        reasoning_effort=_explore_effort(base_url),
        extra_body=_extra_body(settings.explore_fast_extra_body, "EXPLORE_FAST_EXTRA_BODY"),
    )


@lru_cache
def get_explore_web_llm() -> LLM:
    """Explore's view writer: `explore_web_model`, else the project's web model, else the main
    model, on the web endpoint when there is one. It may use its own endpoint, key and extra
    request body. Never reasoning first unless `explore_thinking` says so: the person watches the
    view appear piece by piece."""
    settings = get_settings()
    project_base = settings.web_base_url.strip()
    project_key = settings.web_api_key.strip()
    model = settings.explore_web_model.strip()
    own_base = settings.explore_web_base_url.strip()
    own_key = settings.explore_web_api_key.strip()
    extra_body = _extra_body(settings.explore_web_extra_body, "EXPLORE_WEB_EXTRA_BODY")
    if not model and settings.web_model:
        candidate = project_base or settings.llm_base_url
        key = _key_for_host(candidate, settings, project_key)
        if key:
            model = settings.web_model
            own_base = project_base
            own_key = key
            extra_body = None
    if model:
        base_url = own_base
        if not base_url:
            # A project web base is only used when a key exists for its host; otherwise the
            # project's web base is ignored (never send the LLM key to another host).
            if project_base and _key_for_host(project_base, settings, own_key or project_key):
                base_url = project_base
            else:
                base_url = settings.llm_base_url
        api_key = _key_for_host(
            base_url,
            settings,
            own_key or (project_key if _same_host(base_url, project_base) else ""),
        )
        if not api_key:
            log.warning(
                "Explore web endpoint %s has no API key for its host; using the planner model",
                base_url,
            )
            return get_explore_llm()
        return OpenAILLM(
            api_key=api_key,
            base_url=base_url,
            model=model,
            gateway=settings.web_prompt == "gateway" and _same_host(base_url, project_base),
            thinking=settings.explore_thinking,
            reasoning_effort=_explore_effort(base_url),
            extra_body=extra_body,
        )
    return OpenAILLM(
        api_key=settings.llm_api_key,
        base_url=settings.llm_base_url,
        model=settings.llm_model,
        thinking=settings.explore_thinking,
        reasoning_effort=_explore_effort(settings.llm_base_url),
    )


def model_name() -> str:
    return get_settings().llm_model
