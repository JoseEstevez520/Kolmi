"""Run every candidate endpoint of Explore's playbook for real and keep what came back.

For each candidate the script runs the exact input the playbook would hand a model, with `maxCost`,
and records the latency, what Monid billed, the shape of the output and a short sample. A run that
completes with an empty output counts as a failure, not a success. Results land in one JSON file
per endpoint under `--out` (by default `tests/fixtures/playbook/`), so the shapes the pieces rely on
are written down next to the code that reads them.

Monid allows two runs at once; a 429 waits the time it asks for and tries again.

Run from backend/ with the usual `.env` (it needs `MONID_API_KEY`):

    .venv/bin/python scripts/bench_playbook.py                 # every candidate
    .venv/bin/python scripts/bench_playbook.py hn_search voice # only these ids
    .venv/bin/python scripts/bench_playbook.py --budget 0.25   # stop when the spend passes this

Every run costs real money (most a fraction of a cent, an image $0.03).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import time
from pathlib import Path
from typing import Any

os.environ.setdefault("SUPABASE_URL", "http://localhost")
os.environ.setdefault("SUPABASE_SERVICE_KEY", "test")
os.environ.setdefault("CLASS_CODE", "test")

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from app.explore import monid  # noqa: E402

DEFAULT_OUT = BACKEND / "tests" / "fixtures" / "playbook"
SLOTS = threading.BoundedSemaphore(2)
SAMPLE_ITEMS = 3
SAMPLE_TEXT = 360


def shape(value: Any, depth: int = 0) -> Any:
    """The structure of an output: keys and types, a list as one item plus its length."""
    if isinstance(value, dict):
        if depth >= 4:
            return "{...}"
        return {key: shape(item, depth + 1) for key, item in list(value.items())[:24]}
    if isinstance(value, list):
        if not value:
            return []
        return [shape(value[0], depth + 1), f"x{len(value)}"]
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, (int, float)):
        return "number"
    if value is None:
        return "null"
    return "str"


def sample(value: Any) -> Any:
    """The output cut down to a few items and short strings, still real data."""
    if isinstance(value, dict):
        return {key: sample(item) for key, item in list(value.items())[:30]}
    if isinstance(value, list):
        return [sample(item) for item in value[:SAMPLE_ITEMS]]
    if isinstance(value, str) and value.startswith("https://") and any(
        mark in value for mark in ("Signature=", "sfs.monid.ai", "Expires=")
    ):
        return value.split("?")[0][:60] + "…(signed link, cut)"
    if isinstance(value, str) and len(value) > SAMPLE_TEXT:
        return value[:SAMPLE_TEXT] + "…"
    return value


def has_content(value: Any) -> bool:
    """Whether an output carries something: a non-empty list, a real string or a number."""
    if isinstance(value, str):
        return len(value.strip()) > 20
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return True
    if isinstance(value, list):
        return any(has_content(item) for item in value)
    if isinstance(value, dict):
        return any(has_content(item) for item in value.values())
    return False


def find(value: Any, *keys: str) -> Any:
    """The first value stored under any of `keys` anywhere in a nested output."""
    if isinstance(value, dict):
        for key in keys:
            if value.get(key):
                return value[key]
        for item in value.values():
            found = find(item, *keys)
            if found:
                return found
    if isinstance(value, list):
        for item in value:
            found = find(item, *keys)
            if found:
                return found
    return None


# id: (provider, endpoint, input, what the output is, the step that needs an earlier output)
# The shape word is what a piece is chosen from: pages (links with titles), images, text, series
# (numbers over time), table (rows), voices (what people said), audio (a file to play).
CANDIDATES: list[dict[str, Any]] = [
    {"id": "web_search", "provider": "exa", "endpoint": "/search", "shape": "pages",
     "input": {"body": {"query": "history of the Roman aqueducts", "type": "lite", "numResults": 5}}},
    {"id": "web_answer", "provider": "exa", "endpoint": "/answer", "shape": "text",
     "input": {"body": {"query": "When did the Sagrada Família's construction begin, and who designed it?", "model": "exa-fast"}}},
    {"id": "image_search", "provider": "parallel", "endpoint": "/image-search", "shape": "images",
     "input": {"body": {"search_queries": ["Roman aqueduct Pont du Gard"], "mode": "fast"}}},
    {"id": "wikipedia_article", "provider": "litescrape", "endpoint": "/wikipedia/article", "shape": "text",
     "input": {"queryParams": {"title": "Pont du Gard"}}},
    {"id": "wikipedia_search", "provider": "litescrape", "endpoint": "/wikipedia/search", "shape": "pages",
     "input": {"queryParams": {"q": "Roman aqueduct", "limit": 5}}},
    {"id": "arxiv", "provider": "crawl4ai", "endpoint": "/arxiv/search", "shape": "pages",
     "input": {"body": {"query": "sparse autoencoders interpretability", "limit": 5}}},
    {"id": "scholar", "provider": "litescrape", "endpoint": "/google/scholar", "shape": "pages",
     "input": {"queryParams": {"q": "synaptic pruning adolescence", "limit": 5}}},
    {"id": "youtube_search", "provider": "litescrape", "endpoint": "/youtube/search", "shape": "pages",
     "input": {"queryParams": {"q": "how aqueducts work", "type": "video"}}},
    {"id": "google_images", "provider": "litescrape", "endpoint": "/google/images", "shape": "images",
     "input": {"queryParams": {"q": "Pont du Gard", "num": 5, "license": "creative_commons"}}},
    {"id": "price_history", "provider": "litescrape", "endpoint": "/yahoo/finance-history", "shape": "series",
     "input": {"queryParams": {"symbol": "NVDA", "interval": "1mo", "range": "5y"}}},
    # Voices of people.
    {"id": "hn_search", "provider": "anyapi", "endpoint": "/hackernews.search", "shape": "voices",
     "input": {"body": {"query": "rust programming language"}}},
    {"id": "hn_stories", "provider": "litescrape", "endpoint": "/hackernews/stories", "shape": "pages",
     "input": {"queryParams": {"feed": "top", "limit": 10}}},
    {"id": "hn_comments", "provider": "anyapi", "endpoint": "/hackernews.story_comments", "shape": "voices",
     "after": "hn_search", "input": {"body": {"id": "<id of the first story found by hn_search>"}}},
    {"id": "reddit_search", "provider": "scrapecreators", "endpoint": "/reddit/search", "shape": "voices",
     "input": {"queryParams": {"query": "learning piano as an adult", "sort": "relevance", "timeframe": "year", "trim": True}}},
    {"id": "reddit_search_lite", "provider": "litescrape", "endpoint": "/reddit/search", "shape": "voices",
     "input": {"queryParams": {"q": "learning piano as an adult", "sort": "relevance", "time": "year", "limit": 8}}},
    {"id": "reddit_comments", "provider": "scrapecreators", "endpoint": "/reddit/post-comments", "shape": "voices",
     "after": "reddit_search", "input": {"queryParams": {"url": "<permalink of the first post found by reddit_search>", "trim": True, "sort": "top"}}},
    {"id": "reddit_comments_free", "provider": "sft", "endpoint": "/free/reddit/comments", "shape": "voices",
     "after": "reddit_search", "input": {"body": {"post": "<permalink of the first post found by reddit_search>", "limit": 15}}},
    {"id": "youtube_comments", "provider": "crawl4ai", "endpoint": "/youtube/comments", "shape": "voices",
     "after": "youtube_search", "input": {"body": {"video": "<url of the first video found by youtube_search>", "limit": 12}}},
    {"id": "youtube_comments_sc", "provider": "scrapecreators", "endpoint": "/youtube/video-comments", "shape": "voices",
     "after": "youtube_search", "input": {"queryParams": {"url": "<url of the first video found by youtube_search>", "order": "top"}}},
    {"id": "stackoverflow", "provider": "litescrape", "endpoint": "/stackoverflow/search", "shape": "voices",
     "input": {"queryParams": {"q": "python asyncio gather exceptions", "sort": "votes", "limit": 5}}},
    # Data and facts.
    {"id": "github_repos", "provider": "litescrape", "endpoint": "/github/search", "shape": "table",
     "input": {"queryParams": {"q": "vector database", "sort": "stars", "order": "desc", "limit": 8}}},
    {"id": "github_repo", "provider": "crawl4ai", "endpoint": "/github/repo", "shape": "table",
     "input": {"body": {"repo": "pgvector/pgvector", "releases": 5}}},
    {"id": "patents", "provider": "litescrape", "endpoint": "/google/patents", "shape": "pages",
     "input": {"queryParams": {"q": "solid state battery electrolyte", "sort": "newest"}}},
    {"id": "census", "provider": "censusdata.xyz", "endpoint": "/query", "shape": "table",
     "input": {"queryParams": {"q": "median household income by county in Texas"}}},
    {"id": "weather", "provider": "crawl4ai", "endpoint": "/open-meteo/forecast", "shape": "series",
     "input": {"body": {"place": "Madrid", "days": 7}}},
    {"id": "news", "provider": "litescrape", "endpoint": "/google/news", "shape": "pages",
     "input": {"queryParams": {"q": "James Webb Space Telescope", "hl": "en", "limit": 8}}},
    {"id": "search_trends", "provider": "everyinfra", "endpoint": "/google_trends/interest_over_time", "shape": "series",
     "input": {"body": {"keywords": ["rust language", "golang"], "time_window": "five_years"}}},
    {"id": "earthquakes", "provider": "api.kadec0.xyz", "endpoint": "/v1/usgs-quakes", "shape": "table",
     "input": {"queryParams": {"minmagnitude": "5", "limit": "10"}}},
    {"id": "tech_growth", "provider": "velabreakout", "endpoint": "/breakouts", "shape": "table",
     "input": {"queryParams": {"group": "open_models", "window_days": 30, "limit": 8}}},
    {"id": "verify", "provider": "parallel", "endpoint": "/decisions", "shape": "table",
     "input": {"body": {"state": {"task": "Fact-check the statement against reliable sources."},
                        "questions": {"q": {"type": "noul", "instructions": "Machu Picchu was rediscovered by Hiram Bingham in 1921."}}}}},
    # Making things.
    {"id": "illustration", "provider": "alibaba", "endpoint": "/v1/image/wan2.7-image", "shape": "images",
     "input": {"body": {"prompt": "A Roman aqueduct crossing a green valley at golden hour, flat editorial illustration, no text", "n": 1}}},
    {"id": "voice", "provider": "fishaudio", "endpoint": "/text-to-speech", "shape": "audio",
     "input": {"body": {"text": "The aqueducts of Rome carried water for miles using nothing but gravity."}}},
    {"id": "voice_timed", "provider": "fishaudio", "endpoint": "/text-to-speech/timestamps", "shape": "audio",
     "input": {"body": {"text": "The aqueducts of Rome carried water for miles using nothing but gravity."}}},
]


def _retry(call, tries: int = 5):
    for attempt in range(tries):
        try:
            return call()
        except monid.MonidError as exc:
            if "rate limited" not in str(exc) or attempt == tries - 1:
                raise
            time.sleep(4 + 4 * attempt)


def _resolve(candidate: dict[str, Any], done: dict[str, dict[str, Any]]) -> dict[str, Any] | None:
    """The candidate's input with the value an earlier run supplies, or None if it did not."""
    after = candidate.get("after")
    if not after:
        return candidate["input"]
    earlier = (done.get(after) or {}).get("output")
    if earlier is None:
        return None
    if after == "hn_search":
        picked = find(earlier, "id")
    else:
        picked = find(earlier, "permalink", "link", "url")
        if isinstance(picked, str) and picked.startswith("/"):
            picked = "https://www.reddit.com" + picked
        if not isinstance(picked, str) or not picked.startswith("http"):
            return None
    if not picked:
        return None
    text = json.dumps(candidate["input"])
    placeholder = next(v for part in candidate["input"].values() for v in part.values() if isinstance(v, str) and v.startswith("<"))
    return json.loads(text.replace(placeholder, str(picked)))


def run_one(client: monid.MonidClient, candidate: dict[str, Any], run_input: dict[str, Any], cap: float) -> dict[str, Any]:
    started = time.monotonic()  # reset once a slot is free: the wait is not the endpoint's time
    result: dict[str, Any] = {
        "id": candidate["id"],
        "provider": candidate["provider"],
        "endpoint": candidate["endpoint"],
        "shape_word": candidate["shape"],
        "input": run_input,
    }
    try:
        with SLOTS:
            started = time.monotonic()
            run = _retry(lambda: client.run(candidate["provider"], candidate["endpoint"], run_input, max_cost=cap))
    except monid.MonidError as exc:
        result.update(ok=False, error=str(exc)[:240], seconds=round(time.monotonic() - started, 1), cost=exc.cost or 0.0)
        return result
    except Exception as exc:  # a bench never stops on one endpoint
        result.update(ok=False, error=f"{type(exc).__name__}: {str(exc)[:200]}", seconds=round(time.monotonic() - started, 1), cost=0.0)
        return result
    output = run.get("output")
    result.update(
        seconds=round(time.monotonic() - started, 1),
        cost=run["cost"],
        status=run["status"],
        http_status=run.get("httpStatus"),
        output=output,
    )
    if output is None:
        result.update(ok=False, error="COMPLETED with no output")
    elif not has_content(output):
        result.update(ok=False, error="COMPLETED with an empty output")
    else:
        result.update(ok=True)
    return result


def save(out: Path, result: dict[str, Any]) -> None:
    out.mkdir(parents=True, exist_ok=True)
    target = out / f"{result['id']}.json"
    if not result.get("ok") and target.exists() and json.loads(target.read_text(encoding="utf-8")).get("ok"):
        print(f"  kept the earlier good record of {result['id']}: this run failed ({result.get('error')})")
        return
    kept = {key: value for key, value in result.items() if key != "output"}
    output = result.get("output")
    if output is not None:
        kept["shape"] = shape(output)
        kept["sample"] = sample(output)
    target.write_text(json.dumps(kept, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("ids", nargs="*", help="only these candidate ids")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--budget", type=float, default=0.30, help="stop when this much is spent (USD)")
    parser.add_argument("--cap", type=float, default=0.06, help="maxCost for one run (USD)")
    args = parser.parse_args()

    client = monid.get_monid()
    assert client is not None, "MONID_API_KEY is not set"
    client.poll_timeout = 60.0
    client._client.timeout = 40.0
    wanted = [c for c in CANDIDATES if not args.ids or c["id"] in args.ids]
    # Candidates that need an earlier output run after it: first those without, then the rest.
    wanted.sort(key=lambda c: bool(c.get("after")))
    done: dict[str, dict[str, Any]] = {}
    for candidate in CANDIDATES:  # outputs saved by an earlier run feed the ones that follow
        path = args.out / f"{candidate['id']}.json"
        if candidate["id"] not in {c["id"] for c in wanted} and path.exists():
            saved = json.loads(path.read_text(encoding="utf-8"))
            done[candidate["id"]] = {"output": saved.get("sample")}
    spent = 0.0
    lock = threading.Lock()
    threads: list[threading.Thread] = []

    def work(candidate: dict[str, Any]) -> None:
        nonlocal spent
        run_input = _resolve(candidate, done)
        if run_input is None:
            result = {"id": candidate["id"], "provider": candidate["provider"], "endpoint": candidate["endpoint"],
                      "ok": False, "error": "needed output from an earlier run was missing", "cost": 0.0, "seconds": 0.0}
        else:
            with lock:
                if spent >= args.budget:
                    print(f"{candidate['id']:22} skipped: budget reached")
                    return
            result = run_one(client, candidate, run_input, args.cap)
        with lock:
            spent += float(result.get("cost") or 0.0)
            done[candidate["id"]] = result
        save(args.out, result)
        flag = "ok  " if result.get("ok") else "FAIL"
        print(f"{flag} {candidate['id']:22} {result.get('seconds', 0):5.1f}s ${float(result.get('cost') or 0):.5f} {result.get('error', '')}", flush=True)

    first = [c for c in wanted if not c.get("after")]
    second = [c for c in wanted if c.get("after")]
    for batch in (first, second):
        for candidate in batch:
            thread = threading.Thread(target=work, args=(candidate,))
            threads.append(thread)
            thread.start()
        for thread in threads:
            thread.join()
        threads.clear()
    print(f"spent ${spent:.4f}")


if __name__ == "__main__":
    main()
