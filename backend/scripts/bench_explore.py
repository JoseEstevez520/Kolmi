"""Benchmark Explore's quick-plan and view writer against OpenAI-compatible models.

Replays the same two requests the Explore screen sends for a fresh session: the tool-free
quick plan (`ORCHESTRATOR_SYSTEM` + `_orchestrator_user(..., tools_enabled=False)`) and the
streamed view (`view_system` + `_view_user`). For each target it reports:

  - quick_ms        time until the quick plan JSON arrives
  - first_token_ms  time until the first streamed view token arrives
  - total_ms        time until the view stream ends
  - root_ok         whether the finished source parses to an OpenUI `Page` root

No database or network is touched except the model endpoint. Run from backend/:

    NEBIUS_API_KEY=... .venv/bin/python scripts/bench_explore.py --provider nebius

    NEBIUS_API_KEY=... .venv/bin/python scripts/bench_explore.py --provider nebius \\
        --model Qwen/Qwen3.8-27B \\
        --extra-body '{"chat_template_kwargs":{"enable_thinking":false}}'

    .venv/bin/python scripts/bench_explore.py --config targets.json --topic neuroscience

A config file is a JSON list of targets:

    [{"name": "qwen", "provider": "nebius", "model": "Qwen/Qwen3.8-27B",
      "extra_body": {"chat_template_kwargs": {"enable_thinking": false}}}]
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

os.environ.setdefault("SUPABASE_URL", "http://localhost")
os.environ.setdefault("SUPABASE_SERVICE_KEY", "test")
os.environ.setdefault("CLASS_CODE", "test")
os.environ.setdefault("EXPLORE_OPEN_IMAGES", "false")

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from app.agents import openui  # noqa: E402
from app.agents.client import OpenAILLM  # noqa: E402
from app.explore import agent  # noqa: E402
from app.explore import monid  # noqa: E402
from tests.test_chat_tools import _Client, _ctx  # noqa: E402

PROVIDERS: dict[str, dict[str, Any]] = {
    "nebius": {
        "base_url": "https://api.tokenfactory.nebius.com/v1",
        "api_key_env": "NEBIUS_API_KEY",
        "models": [
            {
                "name": "nebius/qwen3.8-27b",
                "model": "Qwen/Qwen3.8-27B",
                "extra_body": {"chat_template_kwargs": {"enable_thinking": False}},
            },
            {
                "name": "nebius/nemotron-3.5-lightning",
                "model": "nvidia/Nemotron-3_5-Lightning",
                "extra_body": {},
            },
            {
                "name": "nebius/gpt-oss-120b",
                "model": "openai/gpt-oss-120b",
                "extra_body": {"reasoning_effort": "low"},
            },
            {
                "name": "nebius/deepseek-v4.1-flash-fast",
                "model": "deepseek-ai/DeepSeek-V4.1-Flash-1017-fast",
                "extra_body": {},
            },
        ],
    },
    "gemini": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "api_key_env": "GEMINI_API_KEY",
        "fallback_key_envs": ("LLM_API_KEY",),
        "models": [
            {
                "name": "gemini-3.7-flash",
                "model": "gemini-3.7-flash",
                "extra_body": {"reasoning_effort": "low"},
            }
        ],
    },
    "deepseek": {
        "base_url": "https://api.deepseek.com",
        "api_key_env": "DEEPSEEK_API_KEY",
        "fallback_key_envs": ("LLM_API_KEY",),
        "models": [
            {
                "name": "deepseek-flash",
                "model": "deepseek-flash",
                "extra_body": {"thinking": {"type": "disabled"}},
            }
        ],
    },
    "openai": {
        "base_url": "https://api.openai.com/v1",
        "api_key_env": "OPENAI_API_KEY",
        "models": [{"name": "gpt-4.1-mini", "model": "gpt-4.1-mini", "extra_body": {}}],
    },
}


def _key_for(provider: str) -> str:
    preset = PROVIDERS.get(provider, {})
    names = [preset.get("api_key_env", ""), *preset.get("fallback_key_envs", ())]
    for name in names:
        if name and os.environ.get(name, "").strip():
            return os.environ[name].strip()
    return ""


def _targets(args: argparse.Namespace) -> list[dict[str, Any]]:
    if args.config:
        loaded = json.loads(Path(args.config).read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            loaded = loaded.get("targets") or [loaded]
        if not isinstance(loaded, list):
            raise SystemExit("config must be a JSON list of targets")
        out = []
        for index, item in enumerate(loaded):
            if not isinstance(item, dict) or not item.get("model"):
                raise SystemExit(f"target {index} needs a model")
            provider = str(item.get("provider") or "nebius")
            preset = PROVIDERS.get(provider, {})
            base_url = item.get("base_url") or preset.get("base_url") or ""
            api_key_env = item.get("api_key_env") or preset.get("api_key_env") or ""
            key = item.get("api_key") or (os.environ.get(api_key_env, "").strip() if api_key_env else "")
            if not key:
                key = _key_for(provider)
            out.append(
                {
                    "name": str(item.get("name") or item["model"]),
                    "provider": provider,
                    "base_url": base_url,
                    "api_key": key,
                    "model": str(item["model"]),
                    "extra_body": item.get("extra_body") or {},
                }
            )
        return out

    provider = args.provider
    preset = PROVIDERS.get(provider)
    if preset is None:
        raise SystemExit(f"unknown provider {provider!r}; choices: {', '.join(PROVIDERS)}")
    base_url = args.base_url or preset["base_url"]
    key = _key_for(provider)
    if not key and not args.dry_run:
        raise SystemExit(
            f"no API key for {provider}; set {preset.get('api_key_env') or 'the provider key'}"
        )
    if args.model:
        models = []
        for model in args.model:
            extra = {}
            if args.extra_body:
                extra = json.loads(args.extra_body)
            models.append(
                {
                    "name": f"{provider}/{model}",
                    "model": model,
                    "extra_body": extra,
                }
            )
    else:
        models = list(preset["models"])
    if args.extra_body and args.model is None:
        extra = json.loads(args.extra_body)
        models = [{**item, "extra_body": extra} for item in models]
    return [
        {
            "name": item.get("name") or f"{provider}/{item['model']}",
            "provider": provider,
            "base_url": base_url,
            "api_key": key,
            "model": item["model"],
            "extra_body": item.get("extra_body") or {},
        }
        for item in models
    ]


def _prompts(topic: str, language: str = "en") -> tuple[Any, str, str]:
    """Build the quick-plan and view requests exactly as the Explore stream does."""
    previous_monid = monid.get_monid
    monid.get_monid = lambda: None
    try:
        client = _Client()
        ctx = _ctx(client)
        store = agent.ExploreStore(client, "u1")
        if language != "en":
            client.table("settings").rows[0]["class_language"] = language
        run = agent.prepare_start(ctx, store, topic=topic, prefs={"visual": True})
        quick_user = agent._orchestrator_user(run, tools_enabled=False)
        return run, agent.ORCHESTRATOR_SYSTEM, quick_user
    finally:
        monid.get_monid = previous_monid


def _view_prompts(run: Any, raw_plan: dict[str, Any]) -> tuple[str, str]:
    plan = agent.normalize_plan(
        raw_plan,
        gesture="start",
        session=run.session,
        current_view=None,
        ghost=None,
        topic=run.topic,
        text="",
    )
    run.plan = plan
    return agent.view_system(_view_llm()), agent._view_user(run, plan)


def _view_llm() -> OpenAILLM:
    """The catalogue prompt only needs a client with `gateway` false."""
    llm = OpenAILLM.__new__(OpenAILLM)
    llm.gateway = False
    return llm


def _root_ok(source: str) -> tuple[bool, str]:
    try:
        root = openui.parse(source)
    except Exception as exc:
        return False, str(exc)
    if not isinstance(root, openui.Node) or root.name != openui.ROOT:
        return False, "the root is not a Page"
    blocks = root.args[0] if root.args else None
    if not isinstance(blocks, list) or not blocks:
        return False, "the root Page has no blocks"
    return True, ""


def _bench_target(target: dict[str, Any], run: Any, quick_system: str, quick_user: str) -> dict[str, Any]:
    result: dict[str, Any] = {
        "name": target["name"],
        "model": target["model"],
        "quick_ms": None,
        "first_token_ms": None,
        "total_ms": None,
        "root_ok": False,
        "title": "",
        "error": "",
    }
    llm = OpenAILLM(
        api_key=target["api_key"],
        base_url=target["base_url"],
        model=target["model"],
        thinking=True,
        extra_body=target.get("extra_body") or None,
    )
    started = time.perf_counter()
    try:
        raw_plan = llm.complete_json(quick_system, quick_user)
    except Exception as exc:
        result["error"] = f"quick plan: {exc}"
        return result
    result["quick_ms"] = (time.perf_counter() - started) * 1000
    try:
        view_system, view_user = _view_prompts(run, raw_plan)
    except Exception as exc:
        result["error"] = f"plan: {exc}"
        return result
    result["title"] = str(raw_plan.get("title") or "")
    started = time.perf_counter()
    pieces: list[str] = []
    first_token_at: float | None = None
    try:
        for event in llm.stream_with_tools(view_system, view_user, [], agent._no_tools):
            if event.get("type") != "token":
                continue
            text = event.get("text") or ""
            if not text:
                continue
            if first_token_at is None:
                first_token_at = time.perf_counter()
                result["first_token_ms"] = (first_token_at - started) * 1000
            pieces.append(text)
    except Exception as exc:
        result["error"] = f"view: {exc}"
        if first_token_at is not None:
            result["total_ms"] = (time.perf_counter() - started) * 1000
        return result
    result["total_ms"] = (time.perf_counter() - started) * 1000
    source = "".join(pieces)
    result["root_ok"], problem = _root_ok(source)
    if not result["root_ok"]:
        result["error"] = problem
    return result


def _ms(value: float | None) -> str:
    return "—" if value is None else f"{value:.0f}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--provider", default="nebius", choices=sorted(PROVIDERS))
    parser.add_argument("--model", action="append", help="model id (repeatable); defaults to the provider preset")
    parser.add_argument("--extra-body", help="JSON object merged into every request body")
    parser.add_argument("--base-url", help="override the provider base URL")
    parser.add_argument("--config", help="JSON file with a list of targets")
    parser.add_argument("--topic", default="neuroscience")
    parser.add_argument("--language", default="en")
    parser.add_argument("--json", action="store_true", help="print JSON instead of a table")
    parser.add_argument("--dry-run", action="store_true", help="build the prompts and print their sizes only")
    args = parser.parse_args(argv)

    targets = _targets(args)
    run, quick_system, quick_user = _prompts(args.topic, args.language)
    if args.dry_run:
        print(
            json.dumps(
                [
                    {
                        "name": target["name"],
                        "model": target["model"],
                        "base_url": target["base_url"],
                        "extra_body": target["extra_body"],
                        "quick_chars": len(quick_system) + len(quick_user),
                    }
                    for target in targets
                ],
                indent=2,
            )
        )
        return 0

    results = [_bench_target(target, run, quick_system, quick_user) for target in targets]
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        print(f"{'target':34} {'quick_ms':>9} {'first_tok':>10} {'total_ms':>9} {'root':>5}  title / error")
        for item in results:
            note = item["title"] if item["root_ok"] else (item["error"] or "root broken")
            print(
                f"{item['name'][:34]:34} {_ms(item['quick_ms']):>9} "
                f"{_ms(item['first_token_ms']):>10} {_ms(item['total_ms']):>9} "
                f"{'ok' if item['root_ok'] else 'no':>5}  {note[:70]}"
            )
    return 0 if all(item["root_ok"] for item in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
