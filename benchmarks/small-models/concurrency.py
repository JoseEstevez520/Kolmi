#!/usr/bin/env python3
"""Measure throughput and tail latency of a served endpoint under concurrent requests.

Run this after the model is being served (e.g. the vLLM scripts in scripts/). It mixes the 30
benchmark cases round-robin across N workers for a fixed duration. With a GPU hourly rate it
reports the saturated cost per 1,000 requests; combine with the judged good rate from
analyze.py for cost per 1,000 good requests.

  python3 concurrency.py --base-url http://127.0.0.1:8000/v1 --key-env BENCH_API_KEY \
    --model thinkingmachines/Inkling-2-Mini --concurrency 8 --duration 30 \
    --gpu-usd-hr 2.69 --out results/concurrency-inkling2-mini-n8.json
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from harness import RequestError, load_env_file, stream_once
from kolmi_prompts import build_messages

HERE = Path(__file__).resolve().parent


def percentile(values: list[float], pct: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, round((pct / 100.0) * (len(ordered) - 1))))
    return round(ordered[index], 4)


def summarize(values: list[float]) -> dict[str, Any]:
    if not values:
        return {"mean": None, "p50": None, "p95": None, "max": None}
    return {
        "mean": round(statistics.fmean(values), 4),
        "p50": percentile(values, 50),
        "p95": percentile(values, 95),
        "max": round(max(values), 4),
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cases", default=str(HERE / "cases.json"))
    parser.add_argument("--base-url", default=os.environ.get("BENCH_BASE_URL", ""))
    parser.add_argument("--env-file", default=None)
    parser.add_argument("--key-env", default="BENCH_API_KEY")
    parser.add_argument("--model", required=True)
    parser.add_argument("--extra-json", default="{}")
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument("--duration", type=float, default=30.0, help="seconds after all workers start")
    parser.add_argument("--timeout", type=float, default=180.0)
    parser.add_argument("--temperature", type=float, default=0.2)
    parser.add_argument("--max-tokens", type=int, default=2048)
    parser.add_argument("--gpu-usd-hr", type=float, default=0.0)
    parser.add_argument("--out", required=True)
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
    cases = json.loads(Path(args.cases).read_text(encoding="utf-8"))["cases"]
    built = [build_messages(c) for c in cases]
    if args.concurrency < 1:
        print("--concurrency must be >= 1", file=sys.stderr)
        return 2

    records: list[dict[str, Any]] = []
    lock = threading.Lock()
    barrier = threading.Barrier(args.concurrency)
    errors: list[str] = []

    def worker(index: int) -> None:
        cursor = index
        barrier.wait()
        while time.perf_counter() < deadline:
            case_index = cursor % len(cases)
            cursor += args.concurrency
            prompt = built[case_index]
            body = {
                "model": args.model,
                "messages": [
                    {"role": "system", "content": prompt["system"]},
                    {"role": "user", "content": prompt["user"]},
                ],
                "temperature": args.temperature,
                "max_tokens": args.max_tokens,
                "stream": True,
                "stream_options": {"include_usage": True},
                **extra,
            }
            started = time.perf_counter()
            try:
                result = stream_once(url=url, api_key=api_key, body=body, timeout=args.timeout)
                record = {
                    "case_id": cases[case_index]["id"],
                    "ok": True,
                    "latency_s": result["total_s"],
                    "ttft_s": result["ttft_s"],
                    "completion_tokens": result["completion_tokens"],
                    "prompt_tokens": result["prompt_tokens"],
                }
            except RequestError as exc:
                record = {
                    "case_id": cases[case_index]["id"],
                    "ok": False,
                    "error": str(exc)[:300],
                    "latency_s": round(time.perf_counter() - started, 4),
                }
                with lock:
                    errors.append(record["error"])
            with lock:
                records.append(record)

    global deadline
    start = time.perf_counter()
    deadline = start + args.duration
    threads = [threading.Thread(target=worker, args=(i,), daemon=True) for i in range(args.concurrency)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    wall = time.perf_counter() - start

    ok = [r for r in records if r["ok"]]
    failed = [r for r in records if not r["ok"]]
    latencies = [r["latency_s"] for r in ok]
    ttfts = [r["ttft_s"] for r in ok if r.get("ttft_s") is not None]
    completion_tokens = sum(r.get("completion_tokens") or 0 for r in ok)
    prompt_tokens = sum(r.get("prompt_tokens") or 0 for r in ok)
    requests_per_min = len(ok) / (wall / 60.0) if wall > 0 else 0.0
    summary = {
        "model": args.model,
        "base_url": base,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "concurrency": args.concurrency,
        "duration_requested_s": args.duration,
        "wall_s": round(wall, 3),
        "requests_ok": len(ok),
        "requests_failed": len(failed),
        "error_rate": round(len(failed) / len(records), 4) if records else None,
        "sample_errors": errors[:5],
        "latency_s": summarize(latencies),
        "ttft_s": summarize(ttfts),
        "requests_per_min": round(requests_per_min, 2),
        "output_tokens": completion_tokens,
        "prompt_tokens": prompt_tokens,
        "aggregate_output_tps": round(completion_tokens / wall, 2) if wall > 0 else None,
        "gpu_usd_hr": args.gpu_usd_hr,
        "cost_per_1000_requests_usd": round(
            args.gpu_usd_hr * 1000.0 * wall / (len(ok) * 3600.0), 4
        )
        if ok and args.gpu_usd_hr > 0
        else None,
        "notes": "Saturated throughput on the 30-case mix; multiply by 1/good_rate for cost per 1000 good answers.",
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
