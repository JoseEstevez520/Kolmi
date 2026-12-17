"""Does a cheap model write a video that passes the gates from the catalogue prompt alone?

For each source page, ask the model for a plan N times with the app's own planner (`plan_video`: the
catalogue prompt, the real parser, up to two corrections) and record whether the FIRST attempt passed
the validator, the tokens the API billed, and whether the plan also fits the frame in a real browser
(the worker's layout gate). Nothing is edited by hand. Plans are saved for rendering.

    NEBIUS_API_KEY=... python scripts/gen_check.py OUT_DIR --reps 5 page.md:subject [page2.md:subject ...]

Also reads GEN_API_KEY, GEN_BASE_URL, GEN_MODEL (any OpenAI-compatible endpoint) and GEN_PRICE_IN/OUT (USD per 1M
tokens; unset means DeepSeek flash's list price, so set them or ignore the cost for another model). `--workers N` runs N
generations at once (mind a provider's rate limit).
"""

import argparse
import json
import os
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("SUPABASE_URL", "http://localhost")
os.environ.setdefault("SUPABASE_SERVICE_KEY", "x")
os.environ.setdefault("CLASS_CODE", "x")

from app.agents.client import OpenAILLM  # noqa: E402
from app.agents.video import PlanFailed, plan_video  # noqa: E402
from app.video import audio, render  # noqa: E402
from app.video.validate import validate_plan  # noqa: E402

MODEL = os.environ.get("GEN_MODEL", "deepseek-ai/DeepSeek-V4.1-Flash-1017")
BASE = os.environ.get("GEN_BASE_URL", "https://api.tokenfactory.nebius.com/v1")
# DeepSeek's list price for its flash model, USD per 1M tokens (api-docs.deepseek.com/quick_start/pricing, checked 2026-12-17)
PRICE_IN, PRICE_OUT = float(os.environ.get("GEN_PRICE_IN", 0.30)), float(os.environ.get("GEN_PRICE_OUT", 1.20))


def one(path: Path, subject: str, rep: int, out: Path) -> dict:
    llm = OpenAILLM(api_key=os.environ.get("GEN_API_KEY") or os.environ["NEBIUS_API_KEY"], base_url=BASE, model=MODEL)
    title = path.stem.replace("-", " ")
    row = {"page": path.stem, "subject": subject, "rep": rep}
    try:
        plan = plan_video(llm, title=title, content=path.read_text(encoding="utf-8"), instruction="Explain this page as a short video.", subject=subject)
    except PlanFailed as exc:
        row.update(ok=False, first_try=False, attempts=exc.attempts, usage=dict(llm.usage), errors=exc.errors[:5])
        return row
    (out / f"{path.stem}-{rep}.oui").write_text(plan.source, encoding="utf-8")
    checked = validate_plan(plan.source, subject)
    # The worker's layout gate: the page laid out in a real browser, with beat times estimated from the text.
    with tempfile.TemporaryDirectory() as tmp:
        at, starts = audio.LEAD, []
        for say in checked["says"]:
            starts.append(at)
            at += len(say) / 15 + audio.PAUSE
        render.prepare(Path(tmp) / "w", source=plan.source, subject=subject, starts=render.visual_starts(starts), total=at, subtitles=checked["subtitles"])
        report = render.layout(Path(tmp) / "w")
    problems = render.overflow_lines(report)
    u = llm.usage
    row.update(ok=True, first_try=plan.attempts == 1, corrections=plan.corrections, attempts=plan.attempts, layout_clean=not problems, layout_problems=problems[:5],
               beats=checked["beats"], seconds_estimated=checked["seconds"], usage={"input": u["input"], "output": u["output"], "calls": u["calls"]},
               cost_usd=round(u["input"] / 1e6 * PRICE_IN + u["output"] / 1e6 * PRICE_OUT, 5))
    return row


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("pages", nargs="+", help="path.md:subject"); ap.add_argument("--reps", type=int, default=5); ap.add_argument("--workers", type=int, default=3)
    args = ap.parse_args()
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    jobs = [(Path(p.split(":")[0]), p.split(":")[1], r) for p in args.pages for r in range(1, args.reps + 1)]
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        rows = list(pool.map(lambda j: one(*j, out), jobs))
    (out / "results.json").write_text(json.dumps({"model": MODEL, "rows": rows}, indent=1, ensure_ascii=False))
    import collections, re
    first_errors = collections.Counter()
    for r in rows:
        if r.get("first_try"):
            continue
        for m in (r.get("corrections") or [[]])[0] or [str(e) for e in r.get("errors", [])]:
            first_errors[re.sub(r"\d+", "N", re.sub(r'"[^"]*"', '"…"', m.split(": ", 1)[-1]))[:110]] += 1
    n = len(rows); ft = sum(1 for r in rows if r.get("first_try")); fc = sum(1 for r in rows if r.get("first_try") and r.get("layout_clean"))
    print(f"ALL: {n} runs, first try {ft}/{n} ({100*ft//max(n,1)}%), with a clean browser layout {fc}/{n}, eventually valid {sum(1 for r in rows if r['ok'])}/{n}")
    for k, v in first_errors.most_common(12):
        print(f"  {v:3d}  {k}")
    for page in dict.fromkeys(r["page"] for r in rows):
        rs = [r for r in rows if r["page"] == page]
        first = sum(1 for r in rs if r["first_try"]); clean = sum(1 for r in rs if r.get("first_try") and r.get("layout_clean"))
        tok = sum(r["usage"]["input"] + r["usage"]["output"] for r in rs) / len(rs)
        cost = sum(r.get("cost_usd", 0) for r in rs) / len(rs)
        print(f"{page}: {len(rs)} runs, passed the validator first try {first}/{len(rs)}, and the browser layout too {clean}/{len(rs)}, mean {tok:.0f} tokens, ${cost:.4f}")


if __name__ == "__main__":
    main()
