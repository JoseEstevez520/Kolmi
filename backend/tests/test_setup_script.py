"""The installer's pure parts: the generated values and the files it writes. Nothing is asked or written."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "setup.py"


def _load():
    spec = importlib.util.spec_from_file_location("kolmi_setup", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


setup = _load()

VALUES = {
    "supabase_url": "https://abc.supabase.co",
    "anon_key": "anon-public",
    "service_key": "service-secret",
    "db_url": "postgresql://postgres.abc:pw@pooler:5432/postgres",
    "llm_key": "llm-secret",
    "llm_url": "https://api.deepseek.com",
    "llm_model": "deepseek-v4-pro",
    "public_url": "http://localhost:8080",
    "class_code": "K7QF-29XM",
    "setup_token": "token-123",
}


def test_the_class_code_is_two_groups_without_look_alikes():
    for _ in range(50):
        code = setup.generate_class_code()
        assert re.fullmatch(r"[ABCDEFGHJKMNPQRSTUVWXYZ23456789]{4}-[ABCDEFGHJKMNPQRSTUVWXYZ23456789]{4}", code)


def test_the_setup_token_is_long_and_different_each_time():
    assert len(setup.generate_setup_token()) >= 32
    assert setup.generate_setup_token() != setup.generate_setup_token()


def test_the_backend_file_holds_what_the_api_reads_and_nothing_else():
    text = setup.backend_env(VALUES)

    keys = [line.split("=", 1)[0] for line in text.splitlines() if line and not line.startswith("#")]
    assert keys == [
        "SUPABASE_URL", "SUPABASE_SERVICE_KEY", "SUPABASE_DB_URL", "CLASS_CODE", "SETUP_TOKEN",
        "CORS_ORIGINS", "PUBLIC_URL", "LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL",
    ]
    assert "SETUP_TOKEN=token-123" in text
    assert "PUBLIC_URL=http://localhost:8080/api" in text
    assert "CORS_ORIGINS=http://localhost:8080,http://localhost:5173" in text


def test_public_url_is_the_api_base_and_the_setup_link_uses_the_web_address():
    assert setup.api_url("https://class.example.com") == "https://class.example.com/api"
    assert setup.api_url("https://class.example.com/api/") == "https://class.example.com/api"
    assert setup.web_url("https://class.example.com/api") == "https://class.example.com"
    assert setup.web_url("https://class.example.com/api/") == "https://class.example.com"
    assert "CORS_ORIGINS=http://localhost:5173" in setup.backend_env({**VALUES, "public_url": "http://localhost:5173"})
    assert "PUBLIC_URL=http://localhost:5173/api" in setup.backend_env({**VALUES, "public_url": "http://localhost:5173"})


def test_the_web_files_carry_only_public_values():
    with_api = setup.web_env(VALUES, "http://localhost:8000")
    root = setup.web_env(VALUES, None)

    assert "VITE_SUPABASE_ANON_KEY=anon-public" in with_api and "VITE_API_URL=http://localhost:8000" in with_api
    assert "service-secret" not in with_api + root and "VITE_API_URL" not in root


def test_a_value_with_a_line_break_is_refused():
    with pytest.raises(ValueError):
        setup.backend_env({**VALUES, "llm_key": "a\nSUPABASE_SERVICE_KEY=evil"})
