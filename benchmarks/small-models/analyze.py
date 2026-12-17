#!/usr/bin/env python3
"""Combine result rows, judgments and prices into the benchmark summary.

Reads `results/<label>.jsonl`, `results/<label>.meta.json` and
`judgments/<label>.json`, computes code-pass, judged-good and combined-good rates,
latency/token stats and cost per 1,000 responses / good responses, then writes
`results/summary.json` and `results/summary.md`.

  python3 analyze.py
  python3 analyze.py --labels deepseek-v4.1-flash-1017-nebius qwen38-27b-nebius
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
JUDGMENTS = HERE / "judgments"


def percentile(values: list[float], pct: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, round((pct / 100.0) * (len(ordered) - 1))))
    return round(ordered[index], 4)


def stats(values: list[float]) -> dict[str, Any]:
    if not values:
        return {"mean": None, "median": None, "p95": None, "max": None}
    return {
        "mean": round(statistics.fmean(values), 4),
        "median": round(statistics.median(values), 4),
        "p95": percentile(values, 95),
        "max": round(max(values), 4),
    }


def pct(part: int, whole: int) -> float | None:
    return round(100.0 * part / whole, 1) if whole else None


def load_run(label: str, cases: list[dict[str, Any]]) -> dict[str, Any]:
    rows_path = RESULTS / f"{label}.jsonl"
    meta_path = RESULTS / f"{label}.meta.json"
    judgment_path = JUDGMENTS / f"{label}.json"
    for path in (rows_path, meta_path, judgment_path):
        if not path.exists():
            raise FileNotFoundError(f"missing {path}")

    rows = [json.loads(line) for line in rows_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    judgment_doc = json.loads(judgment_path.read_text(encoding="utf-8"))
    judgments = judgment_doc["cases"]

    case_ids = [case["id"] for case in cases]
    row_by_id = {row["case_id"]: row for row in rows}
    missing_rows = [case_id for case_id in case_ids if case_id not in row_by_id]
    extra_rows = [row_id for row_id in row_by_id if row_id not in set(case_ids)]
    missing_judgments = [case_id for case_id in case_ids if case_id not in judgments]
    if missing_rows or extra_rows or missing_judgments or len(rows) != len(case_ids):
        raise ValueError(
            f"{label}: rows={len(rows)} cases={len(case_ids)} missing_rows={missing_rows} "
            f"extra_rows={extra_rows} missing_judgments={missing_judgments}"
        )

    code_failed: list[str] = []
    judgment_failed: list[str] = []
    good_ids: list[str] = []
    combined_failed: list[str] = []
    prompt_tokens = 0
    completion_tokens = 0
    reasoning_tokens = 0
    ttft_values: list[float] = []
    decode_tps_values: list[float] = []
    total_s_values: list[float] = []
    batch_cost = 0.0
    price_in = float(meta.get("prices_in_per_m") or 0.0)
    price_out = float(meta.get("prices_out_per_m") or 0.0)

    mode_order = ["note", "reader", "reader_detail"]
    per_mode: dict[str, dict[str, Any]] = {
        mode: {
            "cases": 0,
            "code_pass": 0,
            "good": 0,
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "ttft_s": [],
            "decode_tps": [],
        }
        for mode in mode_order
    }
    errors = 0
    for case in cases:
        case_id = case["id"]
        row = row_by_id[case_id]
        judgment = judgments[case_id]
        good_judgment = bool(judgment.get("judgment_good"))
        code_ok = bool(row.get("code_passed"))
        good = code_ok and good_judgment
        if not code_ok:
            code_failed.append(case_id)
        if not good_judgment:
            judgment_failed.append(case_id)
        if good:
            good_ids.append(case_id)
        else:
            combined_failed.append(case_id)
        if not row.get("ok"):
            errors += 1

        prompt = int(row.get("prompt_tokens") or 0)
        completion = int(row.get("completion_tokens") or 0)
        prompt_tokens += prompt
        completion_tokens += completion
        reasoning = row.get("reasoning_tokens")
        if isinstance(reasoning, int):
            reasoning_tokens += reasoning
        batch_cost += prompt / 1_000_000 * price_in + completion / 1_000_000 * price_out

        mode = case["mode"]
        bucket = per_mode[mode]
        bucket["cases"] += 1
        bucket["code_pass"] += int(code_ok)
        bucket["good"] += int(good)
        bucket["prompt_tokens"] += prompt
        bucket["completion_tokens"] += completion

        if row.get("ttft_s") is not None:
            ttft_values.append(float(row["ttft_s"]))
            bucket["ttft_s"].append(float(row["ttft_s"]))
        if row.get("decode_tps") is not None:
            decode_tps_values.append(float(row["decode_tps"]))
            bucket["decode_tps"].append(float(row["decode_tps"]))
        if row.get("total_s") is not None:
            total_s_values.append(float(row["total_s"]))

    n = len(cases)
    count_code = n - len(code_failed)
    count_judgment = n - len(judgment_failed)
    count_good = len(good_ids)
    cost_per_1000 = (batch_cost / n * 1000.0) if n else None
    cost_per_1000_good = (batch_cost / count_good * 1000.0) if count_good else None

    for mode, bucket in per_mode.items():
        bucket["code_pass_pct"] = pct(bucket["code_pass"], bucket["cases"])
        bucket["good_pct"] = pct(bucket["good"], bucket["cases"])
        bucket["ttft_s"] = stats(bucket["ttft_s"])
        bucket["decode_tps"] = stats(bucket["decode_tps"])
        bucket["completion_tokens_mean"] = (
            round(bucket["completion_tokens"] / bucket["cases"], 1) if bucket["cases"] else None
        )

    return {
        "label": label,
        "model": meta.get("model"),
        "base_url": meta.get("base_url"),
        "endpoint": meta.get("endpoint"),
        "extra": meta.get("extra"),
        "prices_in_per_m": price_in,
        "prices_out_per_m": price_out,
        "cases": n,
        "request_errors": errors,
        "code_passed": count_code,
        "code_pass_pct": pct(count_code, n),
        "judgment_good": count_judgment,
        "judgment_good_pct": pct(count_judgment, n),
        "combined_good": count_good,
        "combined_good_pct": pct(count_good, n),
        "code_failed_ids": code_failed,
        "judgment_failed_ids": judgment_failed,
        "combined_failed_ids": combined_failed,
        "tokens": {
            "prompt": prompt_tokens,
            "completion": completion_tokens,
            "reasoning_reported": reasoning_tokens or None,
            "usage_source": sorted({str(row.get("usage_source")) for row in rows}),
        },
        "latency": {
            "ttft_s": stats(ttft_values),
            "decode_tps": stats(decode_tps_values),
            "total_s": stats(total_s_values),
        },
        "cost": {
            "batch_list_price_usd": round(batch_cost, 6),
            "per_1000_responses_usd": round(cost_per_1000, 4) if cost_per_1000 is not None else None,
            "per_1000_good_responses_usd": round(cost_per_1000_good, 4) if cost_per_1000_good is not None else None,
            "formula": (
                "batch cost = sum(prompt_tokens * price_in/1e6 + completion_tokens * price_out/1e6); "
                "per 1000 responses = batch cost * 1000 / 30; "
                "per 1000 good responses = batch cost * 1000 / combined_good"
            ),
            "note": "API list-price equivalent of measured tokens; no GPU rental or provider overage included.",
        },
        "per_mode": per_mode,
        "reviewer": judgment_doc.get("reviewer"),
        "judgment_criteria": judgment_doc.get("criteria"),
    }


def fmt(value: Any, digits: int = 2, suffix: str = "") -> str:
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:.{digits}f}{suffix}"
    return f"{value}{suffix}"


def to_markdown(summaries: list[dict[str, Any]]) -> str:
    lines: list[str] = []
    lines.append("# Measured summary")
    lines.append("")
    lines.append("Generated by `analyze.py` from `results/*.jsonl`, `results/*.meta.json` and")
    lines.append("`judgments/*.json`. Prices are the endpoint list prices recorded in each meta file;")
    lines.append("costs are list-price equivalents of the measured 30-case token totals.")
    lines.append("")
    lines.append(
        "| Run | Model | Code pass | Judged good | Combined good | Prompt tok | Completion tok | "
        "TTFT median (s) | Decode median (tok/s) | $/1k responses | $/1k good responses |"
    )
    lines.append("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for s in summaries:
        lines.append(
            "| {label} | `{model}` | {code}/{n} ({code_pct}%) | {judg}/{n} ({judg_pct}%) | "
            "{good}/{n} ({good_pct}%) | {ptok} | {ctok} | {ttft} | {tps} | ${cost} | ${cost_good} |".format(
                label=s["label"],
                model=s["model"],
                n=s["cases"],
                code=s["code_passed"],
                code_pct=fmt(s["code_pass_pct"], 1),
                judg=s["judgment_good"],
                judg_pct=fmt(s["judgment_good_pct"], 1),
                good=s["combined_good"],
                good_pct=fmt(s["combined_good_pct"], 1),
                ptok=s["tokens"]["prompt"],
                ctok=s["tokens"]["completion"],
                ttft=fmt(s["latency"]["ttft_s"]["median"], 3),
                tps=fmt(s["latency"]["decode_tps"]["median"], 1),
                cost=fmt(s["cost"]["per_1000_responses_usd"], 4),
                cost_good=fmt(s["cost"]["per_1000_good_responses_usd"], 4),
            )
        )
    lines.append("")
    lines.append("## Per feature")
    lines.append("")
    lines.append("| Run | Mode | Cases | Code pass | Combined good | Completion tok mean | TTFT median (s) | Decode median (tok/s) |")
    lines.append("|---|---|---:|---:|---:|---:|---:|---:|")
    for s in summaries:
        for mode in ("note", "reader", "reader_detail"):
            bucket = s["per_mode"][mode]
            lines.append(
                f"| {s['label']} | {mode} | {bucket['cases']} | {bucket['code_pass']} "
                f"({fmt(bucket['code_pass_pct'], 1)}%) | {bucket['good']} ({fmt(bucket['good_pct'], 1)}%) | "
                f"{fmt(bucket['completion_tokens_mean'], 1)} | {fmt(bucket['ttft_s']['median'], 3)} | "
                f"{fmt(bucket['decode_tps']['median'], 1)} |"
            )
    lines.append("")
    lines.append("## Failures")
    lines.append("")
    for s in summaries:
        lines.append(f"### {s['label']}")
        lines.append("")
        lines.append(f"- Code failed ({len(s['code_failed_ids'])}): {', '.join(s['code_failed_ids']) or 'none'}")
        lines.append(
            f"- Judgment failed ({len(s['judgment_failed_ids'])}): "
            f"{', '.join(s['judgment_failed_ids']) or 'none'}"
        )
        lines.append(
            f"- Combined failed ({len(s['combined_failed_ids'])}): "
            f"{', '.join(s['combined_failed_ids']) or 'none'}"
        )
        lines.append("")
    lines.append("## Definitions")
    lines.append("")
    lines.append("- **Code pass**: every check in `checks.py` passed (request, format, limits, pieces, facts).")
    lines.append("- **Judged good**: the reviewer marked the answer good on `rubric.md`'s judgment criteria.")
    lines.append("- **Combined good**: both code and judgment pass. This is the headline rate.")
    lines.append("- **TTFT**: seconds from request send to first non-empty content token.")
    lines.append("- **Decode tok/s**: output tokens divided by time after first content token.")
    lines.append("- **Cost**: list-price equivalent of measured tokens, not an invoice; GPU rentals are pending.")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", default=str(HERE / "cases.json"))
    parser.add_argument("--labels", nargs="*", default=None)
    args = parser.parse_args(argv)

    cases = json.loads(Path(args.cases).read_text(encoding="utf-8"))["cases"]
    if args.labels:
        labels = args.labels
    else:
        labels = sorted(
            path.name[: -len(".jsonl")]
            for path in RESULTS.glob("*.jsonl")
            if (RESULTS / f"{path.name[:-len('.jsonl')]}.meta.json").exists()
            and (JUDGMENTS / f"{path.name[:-len('.jsonl')]}.json").exists()
        )
    if not labels:
        print("no runs with results, meta and judgment files found", file=sys.stderr)
        return 2

    summaries = [load_run(label, cases) for label in labels]
    (RESULTS / "summary.json").write_text(
        json.dumps({"runs": summaries}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    markdown = to_markdown(summaries)
    (RESULTS / "summary.md").write_text(markdown, encoding="utf-8")
    print(markdown)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
