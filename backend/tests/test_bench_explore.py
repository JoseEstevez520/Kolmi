"""The Explore benchmark script: prompt replay setup, target config and root check."""

from __future__ import annotations

import argparse
import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "bench_explore.py"


def _load():
    spec = importlib.util.spec_from_file_location("bench_explore", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_root_check_accepts_a_page_and_rejects_broken_sources():
    bench = _load()
    ok, problem = bench._root_ok('root = Page([t])\nt = Text("A neuron.")')
    assert ok is True and problem == ""
    ok, problem = bench._root_ok('root = Text("not a page")')
    assert ok is False and "Page" in problem
    ok, _ = bench._root_ok("root = Page([")
    assert ok is False


def test_nebius_preset_has_the_benchmarked_models_and_qwen_extra_body(monkeypatch):
    bench = _load()
    monkeypatch.delenv("NEBIUS_API_KEY", raising=False)
    args = argparse.Namespace(
        config=None,
        provider="nebius",
        model=None,
        extra_body=None,
        base_url=None,
        dry_run=True,
    )
    targets = bench._targets(args)
    names = {item["model"]: item for item in targets}
    assert "Qwen/Qwen3.8-27B" in names
    assert names["Qwen/Qwen3.8-27B"]["base_url"] == "https://api.tokenfactory.nebius.com/v1"
    assert names["Qwen/Qwen3.8-27B"]["extra_body"] == {
        "chat_template_kwargs": {"enable_thinking": False}
    }
    assert "nvidia/Nemotron-3_5-Lightning" in names
    assert names["openai/gpt-oss-120b"]["extra_body"] == {"reasoning_effort": "low"}
    assert "deepseek-ai/DeepSeek-V4.1-Flash-1017-fast" in names


def test_dry_run_builds_the_real_quick_plan_prompt_without_keys(capsys):
    bench = _load()
    assert bench.main(["--provider", "nebius", "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "Qwen/Qwen3.8-27B" in out and "quick_chars" in out
