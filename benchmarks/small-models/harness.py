#!/usr/bin/env python3
"""Run the 30 fixed cases against any OpenAI-compatible chat endpoint.

Stdlib only (no openai/pydantic needed). The key is read from an env file or an environment
variable and never printed. Streaming is on, with usage requested in the last chunk; if an
endpoint rejects `stream_options`, the harness retries without it and estimates tokens instead.

Examples:
  python3 harness.py --env-file /path/to/nebius.env --key-env NEBIUS_API_KEY \
    --base-url https://api.tokenfactory.nebius.com/v1 --model Qwen/Qwen3.8-27B \
    --label qwen38-27b-nebius --prices-in 0.45 --prices-out 3.00 \
    --extra-json '{"chat_template_kwargs":{"enable_thinking":false}}' \
    --out results/qwen38-27b-nebius.jsonl

  # self-hosted vLLM
  python3 harness.py --base-url http://127.0.0.1:8000/v1 --key-env BENCH_API_KEY \
    --model thinkingmachines/Inkling-2-Mini --label inkling2-mini-vllm \
    --out results/inkling2-mini-vllm.jsonl
"""

from __future__ import annotations

import argparse
import json
import math
import os
import socket
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from checks import check_case
from kolmi_prompts import build_messages, load_prompt_modules

HERE = Path(__file__).resolve().parent
UA = "kolmi-small-models-bench/1.0"


class RequestError(Exception):
    def __init__(self, message: str, *, status: int | None = None, retryable: bool = False, retry_after: float | None = None) -> None:
        super().__init__(message)
        self.status = status
        self.retryable = retryable
        self.retry_after = retry_after


def load_env_file(path: str) -> None:
    """Load KEY=VALUE lines into the process environment. Never prints values."""
    text = Path(path).read_text(encoding="utf-8")
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[len("export ") :].strip()
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        if key:
            os.environ[key] = value


def _retry_after(headers: Any) -> float | None:
    try:
        value = headers.get("Retry-After")
        return float(value) if value is not None else None
    except Exception:
        return None


def _estimate_tokens(text: str) -> int:
    return max(1, math.ceil(len(text) / 4)) if text else 0


def stream_once(
    *,
    url: str,
    api_key: str,
    body: dict[str, Any],
    timeout: float,
) -> dict[str, Any]:
    """One streaming request. Returns parsed timings/content/usage or raises RequestError."""
    payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=payload,
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
            "User-Agent": UA,
        },
    )
    started = time.perf_counter()
    try:
        response = urllib.request.urlopen(request, timeout=timeout)
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            detail = exc.read().decode("utf-8", "replace")[:800]
        except Exception:
            pass
        retryable = exc.code in (408, 409, 425, 429, 500, 502, 503, 504)
        raise RequestError(
            f"HTTP {exc.code}: {detail.strip()[:500] or exc.reason}",
            status=exc.code,
            retryable=retryable,
            retry_after=_retry_after(exc.headers),
        ) from None
    except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError) as exc:
        reason = getattr(exc, "reason", exc)
        raise RequestError(f"network error: {reason}", retryable=True) from None

    content_parts: list[str] = []
    reasoning_chars = 0
    ttft: float | None = None
    finish_reason: str | None = None
    usage: dict[str, Any] | None = None
    tool_calls = 0
    done_marker = False
    saw_chunk = False
    try:
        with response:
            while True:
                raw = response.readline()
                if not raw:
                    break
                line = raw.decode("utf-8", "replace").strip()
                if not line or line.startswith(":"):
                    continue
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if not data:
                    continue
                if data == "[DONE]":
                    done_marker = True
                    break
                try:
                    chunk = json.loads(data)
                except ValueError:
                    continue
                saw_chunk = True
                if isinstance(chunk, dict) and chunk.get("error"):
                    error = chunk["error"]
                    message = error.get("message") if isinstance(error, dict) else str(error)
                    message = str(message or "stream error")[:500]
                    lowered = message.lower()
                    retryable = any(
                        word in lowered
                        for word in ("rate", "limit", "overload", "timeout", "temporar", "429", "503")
                    )
                    raise RequestError(f"stream error: {message}", retryable=retryable)
                if isinstance(chunk, dict) and isinstance(chunk.get("usage"), dict):
                    usage = chunk["usage"]
                choices = chunk.get("choices") if isinstance(chunk, dict) else None
                if not choices:
                    continue
                choice = choices[0] or {}
                if choice.get("finish_reason"):
                    finish_reason = choice["finish_reason"]
                delta = choice.get("delta") or choice.get("message") or {}
                if not isinstance(delta, dict):
                    delta = {}
                content = delta.get("content")
                if isinstance(content, str) and content:
                    if ttft is None:
                        ttft = time.perf_counter() - started
                    content_parts.append(content)
                reasoning = delta.get("reasoning_content")
                if isinstance(reasoning, str) and reasoning:
                    reasoning_chars += len(reasoning)
                if delta.get("tool_calls"):
                    tool_calls += len(delta["tool_calls"])
    except RequestError:
        raise
    except (socket.timeout, TimeoutError, ConnectionError, OSError) as exc:
        raise RequestError(f"stream read error: {exc}", retryable=True) from None
    finished = time.perf_counter()
    total_s = finished - started
    content = "".join(content_parts)
    if not saw_chunk and not content:
        raise RequestError("empty response stream", retryable=True)

    prompt_tokens = None
    completion_tokens = None
    reasoning_tokens = None
    usage_source = "estimated"
    if usage:
        pt = usage.get("prompt_tokens")
        ct = usage.get("completion_tokens")
        if isinstance(pt, int) and isinstance(ct, int):
            prompt_tokens, completion_tokens = pt, ct
            usage_source = "provider"
        details = usage.get("completion_tokens_details")
        if isinstance(details, dict) and isinstance(details.get("reasoning_tokens"), int):
            reasoning_tokens = details["reasoning_tokens"]
        elif isinstance(usage.get("reasoning_tokens"), int):
            reasoning_tokens = usage["reasoning_tokens"]
    if prompt_tokens is None:
        prompt_tokens = _estimate_tokens(body["messages"][0]["content"]) + _estimate_tokens(
            body["messages"][1]["content"]
        )
    if completion_tokens is None:
        completion_tokens = _estimate_tokens(content)
    decode_s = None
    decode_tps = None
    if ttft is not None:
        decode_s = max(0.0, total_s - ttft)
        if completion_tokens > 1 and decode_s > 0.01:
            decode_tps = (completion_tokens - 1) / decode_s
    return {
        "ok": True,
        "error": None,
        "finish_reason": finish_reason,
        "content": content,
        "ttft_s": round(ttft, 4) if ttft is not None else None,
        "decode_s": round(decode_s, 4) if decode_s is not None else None,
        "decode_tps": round(decode_tps, 2) if decode_tps is not None else None,
        "total_s": round(total_s, 4),
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": prompt_tokens + completion_tokens,
        "reasoning_tokens": reasoning_tokens,
        "reasoning_chars": reasoning_chars,
        "usage_source": usage_source,
        "finish": finish_reason,
        "done_marker": done_marker,
        "tool_calls": tool_calls,
    }


def run_case(
    *,
    url: str,
    api_key: str,
    model: str,
    case: dict[str, Any],
    extra: dict[str, Any],
    temperature: float,
    max_tokens: int,
    timeout: float,
    retries: int,
    use_stream_options: bool,
    label: str,
) -> tuple[dict[str, Any], bool]:
    """Run one case with retries. Returns (row, use_stream_options_for_next_call)."""
    built = build_messages(case)
    attempts = 0
    row: dict[str, Any] | None = None
    last_error: str | None = None
    stream_options = use_stream_options

    for attempt in range(retries + 2):
        attempts += 1
        body: dict[str, Any] = {
            "model": model,
            "messages": [
                {"role": "system", "content": built["system"]},
                {"role": "user", "content": built["user"]},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": True,
            **extra,
        }
        if stream_options:
            body["stream_options"] = {"include_usage": True}
        try:
            result = stream_once(url=url, api_key=api_key, body=body, timeout=timeout)
            result.update(
                {
                    "label": label,
                    "model": model,
                    "case_id": case["id"],
                    "feature": case["feature"],
                    "mode": case["mode"],
                    "language": case.get("language", "en"),
                    "input_chars": len(built["system"]) + len(built["user"]),
                    "prompt_sha256": __import__("hashlib").sha256(
                        (built["system"] + "\0" + built["user"]).encode()
                    ).hexdigest()[:16],
                    "attempts": attempts,
                }
            )
            checked = check_case(case, result)
            result["code_passed"] = checked["passed"]
            result["checks"] = checked["checks"]
            result["failures"] = checked["failures"]
            row = result
            break
        except RequestError as exc:
            last_error = str(exc)
            if exc.status == 400 and "stream_options" in last_error.lower() and stream_options:
                stream_options = False
                continue
            if not exc.retryable or attempt >= retries + 1:
                break
            wait = exc.retry_after if exc.retry_after is not None else min(20.0, 1.5 * (2**attempt))
            time.sleep(max(0.5, min(30.0, wait)))

    if row is None:
        row = {
            "ok": False,
            "error": last_error or "request failed",
            "finish_reason": None,
            "content": "",
            "ttft_s": None,
            "decode_s": None,
            "decode_tps": None,
            "total_s": None,
            "prompt_tokens": None,
            "completion_tokens": None,
            "total_tokens": None,
            "reasoning_tokens": None,
            "reasoning_chars": 0,
            "usage_source": None,
            "label": label,
            "model": model,
            "case_id": case["id"],
            "feature": case["feature"],
            "mode": case["mode"],
            "language": case.get("language", "en"),
            "input_chars": len(built["system"]) + len(built["user"]),
            "prompt_sha256": __import__("hashlib").sha256(
                (built["system"] + "\0" + built["user"]).encode()
            ).hexdigest()[:16],
            "attempts": attempts,
        }
        checked = check_case(case, row)
        row["code_passed"] = checked["passed"]
        row["checks"] = checked["checks"]
        row["failures"] = checked["failures"]
    return row, stream_options


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cases", default=str(HERE / "cases.json"))
    parser.add_argument("--out", required=True, help="JSONL results file")
    parser.add_argument("--label", required=True, help="run name, e.g. qwen38-27b-nebius")
    parser.add_argument("--model", required=True)
    parser.add_argument("--base-url", default=os.environ.get("BENCH_BASE_URL", ""))
    parser.add_argument("--env-file", default=None, help="KEY=VALUE file loaded into the process; values are never printed")
    parser.add_argument("--key-env", default="BENCH_API_KEY", help="environment variable holding the API key")
    parser.add_argument("--prices-in", type=float, default=0.0, help="USD per 1M input tokens (API runs)")
    parser.add_argument("--prices-out", type=float, default=0.0, help="USD per 1M output tokens (API runs)")
    parser.add_argument("--extra-json", default="{}", help="extra JSON fields merged into the request body")
    parser.add_argument("--temperature", type=float, default=0.2)
    parser.add_argument("--max-tokens", type=int, default=2048)
    parser.add_argument("--timeout", type=float, default=120.0)
    parser.add_argument("--retries", type=int, default=2)
    parser.add_argument("--resume", action="store_true", help="skip case ids already present in --out")
    parser.add_argument("--only", default="", help="comma-separated case ids to run")
    parser.add_argument("--limit", type=int, default=0, help="run only the first N selected cases")
    parser.add_argument("--no-stream-options", action="store_true", help="do not request usage in the stream")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.env_file:
        load_env_file(args.env_file)
    api_key = os.environ.get(args.key_env, "")
    if not api_key:
        print(f"missing API key: set --env-file or ${args.key_env}", file=sys.stderr)
        return 2
    if not args.base_url:
        print("missing --base-url (or BENCH_BASE_URL)", file=sys.stderr)
        return 2
    base = args.base_url.rstrip("/")
    url = base if base.endswith("/chat/completions") else base + "/chat/completions"
    extra = json.loads(args.extra_json or "{}")
    if not isinstance(extra, dict):
        print("--extra-json must be a JSON object", file=sys.stderr)
        return 2

    cases = json.loads(Path(args.cases).read_text(encoding="utf-8"))["cases"]
    if args.only:
        wanted = [part.strip() for part in args.only.split(",") if part.strip()]
        cases = [c for c in cases if c["id"] in wanted]
    if args.limit:
        cases = cases[: args.limit]

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done_ids: set[str] = set()
    if args.resume and out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                done_ids.add(json.loads(line)["case_id"])
            except Exception:
                continue
        print(f"resuming: {len(done_ids)} case(s) already in {out}")
    else:
        out.write_text("", encoding="utf-8")

    meta = {
        "label": args.label,
        "model": args.model,
        "base_url": base,
        "endpoint": url,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "prices_in_per_m": args.prices_in,
        "prices_out_per_m": args.prices_out,
        "extra": extra,
        "temperature": args.temperature,
        "max_tokens": args.max_tokens,
        "stream": True,
        "tools": None,
        "timeout_s": args.timeout,
        "cases": Path(args.cases).name
        if Path(args.cases).resolve().parent == HERE
        else str(args.cases),
        "case_count": len(cases),
        "prompt_today": "Thursday, 2026-12-17 / Jueves, 2026-12-17",
        "notes": "Prompt text comes from backend/app/agents/prompts.py; user message mirrors actions/chat.py.",
    }
    meta_path = out.with_suffix(".meta.json")
    meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    load_prompt_modules()
    stream_options = not args.no_stream_options
    total = len([c for c in cases if c["id"] not in done_ids])
    index = 0
    passed = failed = errors = 0
    prompt_tokens_sum = completion_tokens_sum = 0
    started_all = time.perf_counter()

    with out.open("a", encoding="utf-8") as handle:
        for case in cases:
            if case["id"] in done_ids:
                continue
            index += 1
            row, stream_options = run_case(
                url=url,
                api_key=api_key,
                model=args.model,
                case=case,
                extra=extra,
                temperature=args.temperature,
                max_tokens=args.max_tokens,
                timeout=args.timeout,
                retries=args.retries,
                use_stream_options=stream_options,
                label=args.label,
            )
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
            if row["ok"]:
                if row.get("code_passed"):
                    passed += 1
                else:
                    failed += 1
                prompt_tokens_sum += row.get("prompt_tokens") or 0
                completion_tokens_sum += row.get("completion_tokens") or 0
            else:
                errors += 1
            ttft = row.get("ttft_s")
            tps = row.get("decode_tps")
            flag = "PASS" if row.get("code_passed") else ("ERROR" if not row["ok"] else "FAIL")
            reason = "" if row.get("code_passed") else f" | {('; '.join(row.get('failures') or []))[:160]}"
            print(
                f"[{index}/{total}] {case['id']} {flag} "
                f"tokens={row.get('completion_tokens')} ttft={ttft} tps={tps} "
                f"chars={len(row.get('content') or '')}{reason}",
                flush=True,
            )

    elapsed = time.perf_counter() - started_all
    print(
        json.dumps(
            {
                "label": args.label,
                "ran": index,
                "code_passed": passed,
                "code_failed": failed,
                "errors": errors,
                "prompt_tokens": prompt_tokens_sum,
                "completion_tokens": completion_tokens_sum,
                "elapsed_s": round(elapsed, 1),
                "out": str(out),
            },
            ensure_ascii=False,
        )
    )
    return 0 if errors == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
