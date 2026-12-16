#!/usr/bin/env python3
"""Set up a Kolmi instance: ask for the few values that can't be made up, generate the rest, write
the .env files, and start the app. The migrations run first, as part of the start.

    python3 scripts/setup.py

It writes three files, all gitignored: backend/.env (the API's secrets), frontend/.env (the web's
build-time values, for `npm run dev`) and .env at the root (the same two web values, which
docker compose reads for the build). Standard library only, so it runs before anything is installed.
Nothing it prints is a secret except the setup link, which is meant to be opened once.
"""

from __future__ import annotations

import getpass
import secrets
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Without 0, O, 1, I or L: a class types it from a board.
CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
DEFAULT_LLM_URL = "https://api.deepseek.com"
DEFAULT_LLM_MODEL = "deepseek-v4-pro"
DEFAULT_PUBLIC_URL = "http://localhost:8080"


def generate_class_code() -> str:
    """Eight letters and digits in two groups, as a class says it: K7QF-29XM."""
    part = lambda: "".join(secrets.choice(CODE_ALPHABET) for _ in range(4))  # noqa: E731
    return f"{part()}-{part()}"


def generate_setup_token() -> str:
    return secrets.token_urlsafe(24)


def _line(key: str, value: str) -> str:
    if any(ch in value for ch in "\n\r"):
        raise ValueError(f"{key} must be one line")
    return f"{key}={value}"


def web_url(value: str) -> str:
    """The web app address, without the API base suffix PUBLIC_URL carries."""
    base = value.strip().rstrip("/")
    for suffix in ("/mcp", "/api"):
        if base.endswith(suffix):
            base = base[: -len(suffix)]
    return base


def api_url(value: str) -> str:
    """The public API base for PUBLIC_URL: the web address plus /api (the Docker proxy path)."""
    base = value.strip().rstrip("/")
    if base.endswith("/mcp"):
        return base[: -len("/mcp")]
    if base.endswith("/api"):
        return base
    return f"{web_url(base)}/api"


def cors_origins(value: str) -> str:
    web = web_url(value)
    origins = [web]
    if "http://localhost:5173" not in origins and "http://127.0.0.1:5173" not in origins:
        origins.append("http://localhost:5173")
    return ",".join(dict.fromkeys(origins))


def backend_env(v: dict[str, str]) -> str:
    return "\n".join(
        [
            "# Written by scripts/setup.py. Secrets: never commit this file.",
            _line("SUPABASE_URL", v["supabase_url"]),
            _line("SUPABASE_SERVICE_KEY", v["service_key"]),
            _line("SUPABASE_DB_URL", v["db_url"]),
            _line("CLASS_CODE", v["class_code"]),
            _line("SETUP_TOKEN", v["setup_token"]),
            _line("CORS_ORIGINS", cors_origins(v["public_url"])),
            _line("PUBLIC_URL", api_url(v["public_url"])),
            _line("LLM_API_KEY", v["llm_key"]),
            _line("LLM_BASE_URL", v["llm_url"]),
            _line("LLM_MODEL", v["llm_model"]),
            "",
        ]
    )


def web_env(v: dict[str, str], api_url: str | None) -> str:
    lines = [
        "# Written by scripts/setup.py. Public values: the anon key is what the browser uses anyway.",
        _line("VITE_SUPABASE_URL", v["supabase_url"]),
        _line("VITE_SUPABASE_ANON_KEY", v["anon_key"]),
    ]
    if api_url:
        lines.append(_line("VITE_API_URL", api_url))
    return "\n".join(lines) + "\n"


def _ask(prompt: str, default: str | None = None, secret: bool = False, check=None) -> str:
    while True:
        suffix = f" [{default}]" if default else ""
        raw = (getpass.getpass(f"{prompt}{suffix}: ") if secret else input(f"{prompt}{suffix}: ")).strip()
        value = raw or (default or "")
        if not value:
            print("  This one is needed.")
            continue
        if check and (problem := check(value)):
            print(f"  {problem}")
            continue
        return value


def _is_url(value: str) -> str | None:
    return None if value.startswith(("https://", "http://")) else "It starts with https:// (or http:// on this machine)."


def _is_pooler(value: str) -> str | None:
    return None if value.startswith(("postgresql://", "postgres://")) else "A postgresql:// URI, from Connect > Session pooler."


def ask_values() -> dict[str, str]:
    print("Kolmi setup. Find the values in your Supabase project (Project Settings > API, and Connect).")
    v = {
        "supabase_url": _ask("Supabase project URL (https://<ref>.supabase.co)", check=_is_url),
        "anon_key": _ask("Supabase anon public key"),
        "service_key": _ask("Supabase service role key (hidden)", secret=True),
        "db_url": _ask("Session pooler URI for the migrations (hidden)", secret=True, check=_is_pooler),
        "llm_key": _ask("Model API key, any OpenAI-compatible one (hidden)", secret=True),
        "llm_url": _ask("Model base URL", DEFAULT_LLM_URL, check=_is_url),
        "llm_model": _ask("Model name", DEFAULT_LLM_MODEL),
        "public_url": _ask("Address the class opens (the web)", DEFAULT_PUBLIC_URL, check=_is_url),
    }
    v["public_url"] = v["public_url"].rstrip("/")
    v["class_code"] = generate_class_code()
    v["setup_token"] = generate_setup_token()
    return v


def write_files(v: dict[str, str]) -> list[Path]:
    files = {
        ROOT / "backend" / ".env": backend_env(v),
        ROOT / "frontend" / ".env": web_env(v, "http://localhost:8000"),
        ROOT / ".env": web_env(v, None),
    }
    for path, text in files.items():
        path.write_text(text, encoding="utf-8")
        path.chmod(0o600)
    return list(files)


def _already_set_up() -> list[Path]:
    return [p for p in (ROOT / "backend" / ".env", ROOT / "frontend" / ".env", ROOT / ".env") if p.exists()]


def start_with_docker() -> bool:
    if not shutil.which("docker"):
        print("Docker is not installed here. Start the app another way (see backend/README.md).")
        return False
    print("Starting: the migrations run first, then the API and the web. The first build takes a while.")
    result = subprocess.run(["docker", "compose", "up", "-d", "--build"], cwd=ROOT, check=False)
    return result.returncode == 0


def main() -> int:
    existing = _already_set_up()
    if existing:
        names = ", ".join(str(p.relative_to(ROOT)) for p in existing)
        if _ask(f"{names} already exist. Replace them? (y/N)", "n").lower() not in ("y", "yes", "s", "si", "sí"):
            print("Nothing changed.")
            return 0

    values = ask_values()
    write_files(values)
    print("\nWritten: backend/.env, frontend/.env and .env (secrets in the first only; file mode 600).")
    print(f"Class code, to give the students: {values['class_code']}")
    setup_link = f"{web_url(values['public_url'])}/register?setup={values['setup_token']}"
    print(f"Setup link, to open once to become the admin (it stops working once there is one):\n  {setup_link}")

    if _ask("Start the app with Docker now? (Y/n)", "y").lower() in ("y", "yes", "s", "si", "sí"):
        if start_with_docker():
            print("\nNext: open the setup link above and sign up. That account becomes the admin.")
            print("Then check the instance in the admin's Class page, with the Check button.")
            return 0
        print("\nThe start did not finish. Run `docker compose up -d --build` again after reading the error above.")
        return 1
    print("\nNext, when you start it: docker compose up -d --build (the migrations run first).")
    print("Then open the setup link above and sign up. That account becomes the admin.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyboardInterrupt, EOFError):
        print("\nStopped. Nothing was written.")
        sys.exit(130)
