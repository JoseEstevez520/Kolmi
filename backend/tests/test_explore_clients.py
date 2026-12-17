"""Explore's own endpoint/key settings and host-safe fallbacks."""

from __future__ import annotations

from urllib.parse import urlparse

import pytest

from app.agents import client
from app.config import Settings


def _llm_for(monkeypatch, **values):
    settings = Settings(
        _env_file=None,
        supabase_url="http://localhost",
        supabase_service_key="test",
        class_code="test",
        **values,
    )
    monkeypatch.setattr(client, "get_settings", lambda: settings)
    client.get_explore_llm.cache_clear()
    client.get_explore_web_llm.cache_clear()
    return settings


def _host(llm) -> str:
    return urlparse(str(llm._client.base_url)).hostname or ""


def test_fast_plan_uses_its_own_endpoint_key_and_extra_body(monkeypatch):
    _llm_for(
        monkeypatch,
        llm_api_key="gemini-key",
        llm_base_url="https://generativelanguage.googleapis.com/v1beta/openai",
        explore_model="gemini-3.7-flash",
        explore_fast_model="Qwen/Qwen3.8-27B",
        explore_fast_base_url="https://api.tokenfactory.nebius.com/v1",
        explore_fast_api_key="nebius-key",
        explore_fast_extra_body='{"chat_template_kwargs": {"enable_thinking": false}}',
    )
    fast = client.get_explore_fast_llm()
    assert fast.model == "Qwen/Qwen3.8-27B"
    assert _host(fast) == "api.tokenfactory.nebius.com"
    assert fast._client.api_key == "nebius-key"
    assert fast._no_thinking == {"chat_template_kwargs": {"enable_thinking": False}}


def test_fast_plan_without_own_settings_stays_on_the_planner_endpoint(monkeypatch):
    _llm_for(
        monkeypatch,
        llm_api_key="gemini-key",
        llm_base_url="https://generativelanguage.googleapis.com/v1beta/openai",
        explore_model="gemini-3.7-flash",
        explore_fast_model="gemini-3.7-flash",
    )
    fast = client.get_explore_fast_llm()
    assert _host(fast) == "generativelanguage.googleapis.com"
    assert fast._client.api_key == "gemini-key"
    assert fast._no_thinking == {"reasoning_effort": "low"}


def test_web_writer_uses_its_own_nebius_endpoint_and_extra_body(monkeypatch):
    _llm_for(
        monkeypatch,
        llm_api_key="gemini-key",
        llm_base_url="https://generativelanguage.googleapis.com/v1beta/openai",
        explore_web_model="Qwen/Qwen3.8-27B",
        explore_web_base_url="https://api.tokenfactory.nebius.com/v1",
        explore_web_api_key="nebius-key",
        explore_web_extra_body='{"chat_template_kwargs":{"enable_thinking":false}}',
    )
    web = client.get_explore_web_llm()
    assert web.model == "Qwen/Qwen3.8-27B"
    assert _host(web) == "api.tokenfactory.nebius.com"
    assert web._client.api_key == "nebius-key"
    assert web.gateway is False
    assert web._no_thinking == {"chat_template_kwargs": {"enable_thinking": False}}


def test_web_model_without_web_key_never_sends_the_llm_key_to_the_web_host(monkeypatch):
    _llm_for(
        monkeypatch,
        llm_api_key="llm-key",
        llm_base_url="https://api.deepseek.com",
        explore_web_model="google/gemini-3.7-flash",
        web_base_url="https://api.thesys.dev/v1/embed",
        web_prompt="gateway",
    )
    web = client.get_explore_web_llm()
    assert _host(web) == "api.deepseek.com"
    assert web._client.api_key == "llm-key"
    assert web.gateway is False


def test_web_endpoint_without_a_key_for_its_host_falls_back_to_the_planner(monkeypatch):
    _llm_for(
        monkeypatch,
        llm_api_key="llm-key",
        llm_base_url="https://api.deepseek.com",
        explore_web_model="Qwen/Qwen3.8-27B",
        explore_web_base_url="https://api.tokenfactory.nebius.com/v1",
        web_base_url="https://api.thesys.dev/v1/embed",
        web_api_key="web-key",
        web_model="google/gemini-3.7-flash",
    )
    web = client.get_explore_web_llm()
    # No explore web key and the web key belongs to thesys, not Nebius: use the planner's model.
    assert web.model == "deepseek-flash"
    assert _host(web) == "api.deepseek.com"
    assert web._client.api_key == "llm-key"


def test_project_web_model_still_works_with_its_own_key(monkeypatch):
    _llm_for(
        monkeypatch,
        llm_api_key="llm-key",
        llm_base_url="https://api.deepseek.com",
        web_base_url="https://api.thesys.dev/v1/embed",
        web_api_key="web-key",
        web_model="google/gemini-3.7-flash",
        web_prompt="gateway",
    )
    web = client.get_explore_web_llm()
    assert web.model == "google/gemini-3.7-flash"
    assert _host(web) == "api.thesys.dev"
    assert web._client.api_key == "web-key"
    assert web.gateway is True


def test_malformed_extra_body_is_ignored(monkeypatch):
    _llm_for(
        monkeypatch,
        llm_api_key="k",
        llm_base_url="https://api.deepseek.com",
        explore_fast_model="qwen",
        explore_fast_extra_body="not json",
    )
    assert client.get_explore_fast_llm()._no_thinking == {"thinking": {"type": "disabled"}}


def test_explore_defaults_stay_gemini_when_no_nebius_settings_exist(monkeypatch):
    _llm_for(
        monkeypatch,
        llm_api_key="gemini-key",
        llm_base_url="https://generativelanguage.googleapis.com/v1beta/openai",
        explore_model="gemini-3.7-flash",
        llm_model="gemini-3.7-flash",
    )
    for llm in (client.get_explore_llm(), client.get_explore_fast_llm(), client.get_explore_web_llm()):
        assert llm.model == "gemini-3.7-flash"
        assert _host(llm) == "generativelanguage.googleapis.com"
