"""Measure whether Monid's catalogue index and discovery filters find a fit tool better.

This extends `bench_discovery.py` (same 30 topics, same needs, same judge and criteria) with the
parts of Monid's API that experiment did not try: the `category` and `minScore` filters of
`POST /v1/discover/endpoints`, `POST /v1/discover/categories`, and the public Markdown catalogue
(`/tools.md` and `/tools/<category>.md`). `discover`, `inspect` and the catalogue pages are free;
only model tokens are spent.

Strategies (the baselines are re-run here, so every row is judged by the same judge on the same day):

    raw, typed, rewrite, multi, pick, fixed    as in bench_discovery.py
    cat_query    a model reads the catalogue index and answers a category and a query describing
                 the tool; `discover` runs that query inside the category.
    cat_pick     the first six of cat_query read with `inspect`, a model picks one (like `pick`).
    cat_page     no `discover`: the model reads the category page (every endpoint with what it
                 does and its price) and picks one; its card is then read with `inspect`.
    counts       the rewrite query goes to `POST /v1/discover/categories`; the model sees the
                 categories that matched, with their counts, and picks one for `discover`.

`minScore` is not a strategy: it only trims the tail of a ranking, so it is replayed offline over
the stored scores of the rewrite and cat_query rankings (`minscore` stage), and a few real calls
check the replay.

Run from backend/ with the usual `.env`:

    .venv/bin/python scripts/bench_catalog.py find --out /tmp/catalog
    .venv/bin/python scripts/bench_catalog.py judge --out /tmp/catalog
    .venv/bin/python scripts/bench_catalog.py report --out /tmp/catalog
    .venv/bin/python scripts/bench_catalog.py minscore --out /tmp/catalog
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bench_discovery as bd  # noqa: E402  (sets the env defaults and the import path)
from app.agents.client import get_explore_llm  # noqa: E402
from app.explore import catalog  # noqa: E402

STRATEGIES = ("raw", "typed", "rewrite", "multi", "pick", "fixed", "cat_query", "cat_pick", "cat_page", "counts")
bd.STRATEGIES = STRATEGIES  # the report of bench_discovery prints this list

CATEGORY_SYSTEM = """\
You choose tools from Monid, a catalogue of thousands of API endpoints grouped into categories. \
Below is the index of categories: `id | name (number of endpoints): what it covers`. \
`find_tools` searches the endpoints' own descriptions by meaning ("Search Google News for \
articles by keyword"), not the content you want back.

You are given a topic someone is exploring and the kind of material that would help. Choose the \
category whose endpoints would bring that kind of material about that topic (a general one such \
as web search, news search, image search, academic search or video search when the topic has no \
field of its own for it; a field's own category when the topic belongs to one and it has the data), \
and write the query that finds the endpoint inside it, describing what the endpoint does, in \
plain English whatever the topic's language. If no category fits, answer null for the category.
Answer only with JSON: {"category": "<id from the index, or null>", "query": "..."}

Index:
"""

PAGE_PICK_SYSTEM = """\
You choose which Monid endpoint to run to bring one kind of material for a topic someone is \
exploring. You get the endpoints of one category, each as `provider endpoint | name: what it \
does | price`. Choose the one that, run with a query about this topic, would return that material \
about this topic. Prefer a general endpoint that surely covers the topic over a narrow one that \
may not, and do not choose one whose input needs an identifier you cannot know. If none fits, \
choose none: a wrong tool wastes a turn.
Answer only with JSON: {"provider": "<provider>", "endpoint": "<endpoint path>", "why": "<one short sentence>"} \
or {"provider": null} when none fits."""

COUNTS_SYSTEM = """\
You choose the category of Monid tools to search in. You are given a topic someone is exploring, \
the kind of material that would help, a query that describes the tool, and the categories where \
that query matched, each with how many endpoints matched. A count says how much of the category \
the query touches, not whether the category suits the topic. Choose the category whose endpoints \
would bring that kind of material about that topic, or null if none does.
Answer only with JSON: {"category": "<id>", "why": "<one short sentence>"}"""


def _card_from_inspect(client, provider: str, endpoint: str) -> dict[str, Any]:
    detail = bd._monid(client.inspect, provider, endpoint)
    return bd._slim(
        {
            "provider": provider,
            "endpoint": endpoint,
            "displayName": detail.get("displayName") or "",
            "displayDescription": detail.get("description") or "",
            "providerDisplayDescription": detail.get("providerDescription") or "",
        }
    )


def _discover(client, query: str, *, category: str | None = None, min_score: float | None = None):
    started = time.monotonic()
    body = bd._monid(lambda: client.discover(query, 5, category=category, min_score=min_score))
    took = time.monotonic() - started
    return [bd._slim(i) for i in body.get("items") or [] if isinstance(i, dict)], took, body.get("total")


def _find_catalog(topic: str, field: str, need: str, rewrite_query: str) -> list[dict[str, Any]]:
    client = bd._client()
    llm = get_explore_llm()
    valid = {c.id for c in catalog.index()}
    task = bd._task_text(topic, need)
    records: list[dict[str, Any]] = []

    # One model call picks the category and writes the query; cat_query, cat_pick and cat_page share it.
    answer, choose_s = bd._ask(llm, CATEGORY_SYSTEM + catalog.index_text(), task)
    category = str(answer.get("category") or "").strip().lower()
    category = category if category in valid else None
    query = str(answer.get("query") or topic)

    items, took, total = _discover(client, query, category=category)
    fell_back = False
    if not items and category:  # an empty category: the same query on the whole catalogue
        items, took2, total = _discover(client, query)
        took += took2
        fell_back = True
    records.append(
        {"strategy": "cat_query", "queries": [query], "category": category, "fell_back": fell_back,
         "total": total, "items": items[:5], "discover_s": took, "model_s": choose_s}
    )

    candidates = items[:6]
    started = time.monotonic()
    with ThreadPoolExecutor(len(candidates) or 1) as pool:
        inspected = list(pool.map(lambda c: bd._monid(client.inspect, c["provider"], c["endpoint"]), candidates))
    inspect_s = time.monotonic() - started
    blocks = []
    for number, (card, detail) in enumerate(zip(candidates, inspected), start=1):
        schema = json.dumps(detail.get("input") or {}, ensure_ascii=False)[:600]
        blocks.append(
            f"[{number}] {card['provider']} {card['endpoint']} — {card['name']}: {card['description']}"
            f" (${card['price']}, status {card['status']})\n    input: {schema}"
        )
    answer, pick_s = bd._ask(llm, bd.PICK_SYSTEM, task + "\n\nCandidates:\n" + "\n".join(blocks))
    choice = answer.get("choice")
    chosen = candidates[choice - 1] if isinstance(choice, int) and 1 <= choice <= len(candidates) else None
    records.append(
        {"strategy": "cat_pick", "queries": [query], "category": category, "items": [chosen] if chosen else [],
         "why": answer.get("why"), "discover_s": took, "inspect_s": inspect_s, "model_s": choose_s + pick_s}
    )

    # cat_page: the page of the chosen category, no discover.
    chosen_card = None
    page_s = 0.0
    why = None
    if category:
        started = time.monotonic()
        text = catalog.page_text(category)
        fetch_s = time.monotonic() - started
        if text:
            answer, page_s = bd._ask(llm, PAGE_PICK_SYSTEM, task + f"\n\nCategory: {category}\n\n" + text)
            provider, endpoint = answer.get("provider"), answer.get("endpoint")
            why = answer.get("why")
            rows = {(r.provider.lower(), r.endpoint.lower()): r for r in catalog.page(category)}
            if provider and endpoint and (str(provider).lower(), str(endpoint).lower()) in rows:
                row = rows[(str(provider).lower(), str(endpoint).lower())]
                chosen_card = _card_from_inspect(client, row.provider, row.endpoint)
        page_s += fetch_s
    records.append(
        {"strategy": "cat_page", "queries": [], "category": category, "items": [chosen_card] if chosen_card else [],
         "why": why, "discover_s": 0, "model_s": choose_s + page_s}
    )

    # counts: the rewrite query grouped by category, the model chooses among the ones that matched.
    started = time.monotonic()
    grouped = bd._monid(lambda: client.discover_categories(rewrite_query))
    group_s = time.monotonic() - started
    matched = [
        n for n in grouped.get("items") or []
        if n.get("kind") != "top" and n.get("endpointCount") and n.get("id") in valid
    ]
    matched.sort(key=lambda n: -n["endpointCount"])
    lines = "\n".join(f"{n['id']} | {n.get('displayName')} | {n['endpointCount']} matched" for n in matched[:10])
    answer, counts_s = bd._ask(
        llm, COUNTS_SYSTEM, task + f"\nQuery: {rewrite_query}\n\nCategories that matched:\n{lines}"
    )
    counted = str(answer.get("category") or "").strip().lower()
    counted = counted if counted in valid else None
    items, took, total = _discover(client, rewrite_query, category=counted)
    records.append(
        {"strategy": "counts", "queries": [rewrite_query], "category": counted, "total": total,
         "items": items[:5], "discover_s": took + group_s, "model_s": counts_s}
    )
    for record in records:
        record.update({"topic": topic, "field": field, "need": need})
    return records


def stage_find(out: Path, limit: int | None) -> None:
    out.mkdir(parents=True, exist_ok=True)
    path = out / "find.json"
    done: list[dict[str, Any]] = json.loads(path.read_text()) if path.exists() else []
    seen = {(r["topic"], r["need"]) for r in done if r["strategy"] == "counts"}
    jobs = [
        (topic, field, need)
        for topic, field, extra in bd.TOPICS[:limit]
        for need in ["facts", "images", *extra]
        if (topic, need) not in seen
    ]
    print(f"{len(jobs)} topic/need pairs to find ({len(seen)} done)", flush=True)

    def one(job):
        topic, field, need = job
        try:
            base = bd._find_one(topic, field, need)
            rewrite = next(r for r in base if r["strategy"] == "rewrite")["queries"][0]
            return base + _find_catalog(topic, field, need, rewrite)
        except Exception as exc:  # reported; rerun fills the gap
            print(f"  FAILED {topic} / {need}: {type(exc).__name__} {str(exc)[:100]}", flush=True)
            return []

    with ThreadPoolExecutor(3) as pool:
        for records in pool.map(one, jobs):
            if records:
                done.extend(records)
                path.write_text(json.dumps(done, ensure_ascii=False, indent=1))
                print(f"  {records[0]['topic']} / {records[0]['need']}", flush=True)


def stage_minscore(out: Path) -> None:
    """Replay a score floor over the stored rankings: what it removes, and what is left."""
    records = json.loads((out / "find.json").read_text())
    scores = bd._scores(out)
    good, bad = [], []
    for r in records:
        if r["strategy"] not in ("rewrite", "cat_query", "raw"):
            continue
        for rank, c in enumerate(r["items"]):
            s = scores.get((r["topic"], r["need"], *bd._key(c)), 0)
            (good if s == 2 else bad if s == 0 else []).append((r["strategy"], rank, c.get("score") or 0.0))
    for strategy in ("raw", "rewrite", "cat_query"):
        g = sorted(x[2] for x in good if x[0] == strategy)
        b = sorted(x[2] for x in bad if x[0] == strategy)
        med = lambda xs: xs[len(xs) // 2] if xs else float("nan")
        print(f"{strategy:<10} cards good {len(g):>3} (median score {med(g):.3f})  bad {len(b):>3} (median {med(b):.3f})")
    print("\nfloor  strategy    top1 good  top1 empty  top1 bad(kept)  good in top5  empty  cards kept")
    for floor in (0.0, 0.5, 0.6, 0.65, 0.7, 0.72, 0.74, 0.76, 0.78, 0.8):
        for strategy in ("raw", "rewrite", "cat_query"):
            rows = [r for r in records if r["strategy"] == strategy]
            n = len(rows)
            t1g = t1e = t1b = hit = empty = kept = total = 0
            for r in rows:
                items = [c for c in r["items"] if (c.get("score") or 0.0) >= floor]
                got = [scores.get((r["topic"], r["need"], *bd._key(c)), 0) for c in items]
                total += len(r["items"])
                kept += len(items)
                if not items:
                    empty += 1
                    t1e += 1
                    continue
                t1g += got[0] == 2
                t1b += got[0] == 0
                hit += 2 in got
            print(
                f"{floor:<6} {strategy:<10} {t1g / n:>9.0%} {t1e / n:>11.0%} {t1b / n:>15.0%} {hit / n:>13.0%}"
                f" {empty / n:>6.0%} {kept / max(1, total):>11.0%}"
            )


ONLY_GUIDE = """\
Monid's catalogue holds the tools, grouped into categories: general ones for each kind of \
material and many made for one field. Pick, by your own judgment, the category below that fits \
the subject and the kind of material (the field's own when it has one, a general one otherwise), \
read it with browse_category (every endpoint it holds, with what it does and its price) or search \
inside it with find_tools and its category, then tool_input if the input is not obvious, and run \
what fits. Ask for each kind of material you want in the same turn. Categories, as `id | name \
(endpoints): what it covers`:
{INDEX}

"""


def catalog_only_system() -> str:
    """The prompt with no fixed list: the catalogue index is the only way in."""
    from app.explore import agent

    text = agent.ORCHESTRATOR_SYSTEM
    start = text.index("These endpoints were checked live")
    end = text.index("Cite real sources only")
    guide = ONLY_GUIDE.replace("{INDEX}", catalog.index_text()) + bd.DISCOVERY_TAIL
    return text[:start] + guide + text[end:]


def stage_loop(out: Path, topics: list[str], spend_limit: float, variants: tuple[str, ...]) -> None:
    """The whole research pass (model, tool loop, real runs) with the catalogue off and on."""
    from bench_monid import bench  # scripts/ is on sys.path

    from app.config import get_settings
    from app.explore import agent

    settings = get_settings()
    path = out / "loop.json"
    done: list[dict[str, Any]] = json.loads(path.read_text()) if path.exists() else []
    spent = sum(r["cost_usd"] for r in done)
    for topic in topics:
        for variant in variants:
            if any(r["topic"] == topic and r["variant"] == variant for r in done):
                continue
            if spent >= spend_limit:
                print(f"spend limit reached (${spent:.3f})")
                return
            settings.explore_monid_catalog = variant != "current"
            system = catalog_only_system() if variant == "catalog_only" else agent.research_system()
            agent.clear_find_cache()
            try:
                result = bench(topic, gesture="start", title="", parent_sources=[], system=system)
            except Exception as exc:  # a failed pass is a result
                result = {
                    "topic": topic, "gesture": "start", "error": f"{type(exc).__name__}: {str(exc)[:160]}",
                    "total_s": None, "first_run_at_s": None, "lookups": 0, "runs": 0, "cost_usd": 0.0,
                    "first_live_source_at_s": None, "live_sources": 0, "live_with_image": 0,
                    "sources": 0, "with_image": 0, "calls": [], "source_list": [],
                }
            finally:
                settings.explore_monid_catalog = False
            result["variant"] = variant
            spent += result["cost_usd"]
            done.append(result)
            path.write_text(json.dumps(done, ensure_ascii=False, indent=1))
            print(
                f"{topic:<34} {variant:<8} total {result['total_s']}s first source "
                f"{result['first_live_source_at_s']}s lookups {result['lookups']} runs {result['runs']} "
                f"sources {result['sources']} ${result['cost_usd']:.4f} (total ${spent:.3f})",
                flush=True,
            )
            time.sleep(3)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["find", "judge", "report", "sample", "minscore", "loop", "judge-loop", "report-loop"])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("-n", type=int, default=15)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--spend-limit", type=float, default=0.4, help="loop: stop past this many USD")
    parser.add_argument("--variant", action="append", help="loop: current, catalog, catalog_only")
    parser.add_argument("--topic", action="append", help="loop: only these topics (repeatable)")
    args = parser.parse_args()
    if args.stage == "find":
        stage_find(args.out, args.limit)
    elif args.stage == "judge":
        bd.stage_judge(args.out)
    elif args.stage == "report":
        bd.stage_report(args.out)
    elif args.stage == "loop":
        stage_loop(args.out, args.topic or bd.LOOP_TOPICS, args.spend_limit, tuple(args.variant or ("current", "catalog", "catalog_only")))
    elif args.stage == "judge-loop":
        bd.stage_judge_loop(args.out)
    elif args.stage == "report-loop":
        bd.stage_report_loop(args.out)
    elif args.stage == "sample":
        bd.stage_sample(args.out, args.n, args.seed)
    else:
        stage_minscore(args.out)


if __name__ == "__main__":
    main()
