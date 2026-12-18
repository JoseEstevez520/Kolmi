"""Measure how well Monid's own discovery finds a fit tool for an Explore topic.

`discover` (find_tools) and `inspect` (tool_input) are free; only running a tool costs. This
script has three stages, each writing JSON under `--out`, so a long run can be resumed:

    find    for each topic and need (facts, news, images, papers, video, data), try several ways
            of asking `discover` and keep the five cards each one returns, with timings.
    judge   a model reads each distinct card against the topic and the need and scores it
            2 (good fit), 1 (usable but weak) or 0 (unrelated), with the written criteria below.
            Read a sample by hand (`sample`) before trusting the numbers.
    report  the table: first-result and top-five accuracy per way of asking, time and cost.
    loop    the whole research pass (the model, its tool calls, real runs) on about a dozen
            topics, once with the prompt as it is and once with discovery first and the fixed
            list as examples. This stage costs real money: `--spend-limit` stops it.
    data-check  runs, for real, the data tools `pick` chose (one per distinct endpoint) with an
            input the model writes from the schema, and prints what came back and what it cost.
    judge-loop / report-loop  a model scores each source the passes brought back for the topic.

Run from backend/ with the usual `.env` (MONID_API_KEY and the model keys):

    .venv/bin/python scripts/bench_discovery.py find --out /tmp/discovery
    .venv/bin/python scripts/bench_discovery.py judge --out /tmp/discovery
    .venv/bin/python scripts/bench_discovery.py report --out /tmp/discovery
    .venv/bin/python scripts/bench_discovery.py sample --out /tmp/discovery -n 15

The ways of asking:

    raw       the topic as it is.
    typed     the need's name in front of the topic ("news the Roman aqueducts"): the cheapest
              reformulation there is, with no model.
    rewrite   a model writes one query for this topic and this need.
    multi     a model writes three different queries, run at once and merged by rank.
    pick      the merged candidates of rewrite and multi, each with its input schema from
              `inspect`, and a model chooses the one to run (or none).
    fixed     the endpoint the prompt's fixed list has for that need, for reference.

Nothing here runs a Monid tool, so this stage costs nothing but model tokens.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

os.environ.setdefault("SUPABASE_URL", "http://localhost")
os.environ.setdefault("SUPABASE_SERVICE_KEY", "test")
os.environ.setdefault("CLASS_CODE", "test")

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from app.agents.client import get_explore_llm, get_llm  # noqa: E402
from app.explore import monid, playbook  # noqa: E402

NEEDS = {
    "facts": "web pages, articles or reference text that explain the topic",
    "news": "recent news articles about the topic",
    "images": "real photos or diagrams of the topic, each with its source page",
    "papers": "scientific or scholarly papers about the topic",
    "video": "videos that explain or show the topic",
    "data": (
        "structured data about the topic's field: numbers, records or statistics a chart or a "
        "table could be drawn from (prices, results, filmography, nutrition, laws, counts)"
    ),
}

# 30 topics across the fields Jose named; two or three needs each, as someone exploring that
# topic would plausibly want. Facts and images are always asked for.
TOPICS: list[tuple[str, str, list[str]]] = [
    ("neuroplasticity", "science", ["papers", "video"]),
    ("CRISPR gene editing", "science", ["papers", "news"]),
    ("black holes", "science", ["papers", "video"]),
    ("the Roman aqueducts", "history", ["video", "data"]),
    ("the fall of Constantinople", "history", ["video", "papers"]),
    ("la Guerra Civil española", "history", ["video", "papers"]),
    ("Formula 1 championship standings", "sport", ["news", "data"]),
    ("FC Barcelona", "sport", ["news", "data"]),
    ("el Mundial de fútbol", "sport", ["news", "data"]),
    ("Blade Runner", "film", ["video", "data"]),
    ("Studio Ghibli films", "film", ["video", "data"]),
    ("el cine de Almodóvar", "film", ["video", "data"]),
    ("sourdough bread", "food", ["video", "data"]),
    ("la paella valenciana", "food", ["video", "data"]),
    ("the GDPR", "law", ["news", "data"]),
    ("el contrato de arrendamiento en España", "law", ["news", "data"]),
    ("Bitcoin price history", "finance", ["news", "data"]),
    ("Tesla stock", "finance", ["news", "data"]),
    ("Rust ownership and borrowing", "programming", ["video", "data"]),
    ("React Server Components", "programming", ["video", "data"]),
    ("Impressionism", "art", ["video", "data"]),
    ("la Sagrada Familia de Gaudí", "art", ["video", "news"]),
    ("intermittent fasting", "health", ["papers", "data"]),
    ("la diabetes tipo 2", "health", ["papers", "data"]),
    ("the EU AI Act", "current", ["news", "data"]),
    ("COP30 climate negotiations", "current", ["news", "data"]),
    ("Marie Curie", "people", ["video", "papers"]),
    ("Rosalía", "people", ["video", "news"]),
    ("Machu Picchu", "places", ["video", "data"]),
    ("el Camino de Santiago", "places", ["video", "data"]),
]

STRATEGIES = ("raw", "typed", "rewrite", "multi", "pick", "fixed")

# What the prompt's fixed list holds for each need (None where it holds nothing for it).
FIXED = {
    "facts": ("exa", "/search"),
    "news": ("exa", "/search"),
    "images": ("parallel", "/image-search"),
    "papers": ("crawl4ai", "/arxiv/search"),
    "video": ("litescrape", "/youtube/search"),
    "data": None,
}

REWRITE_SYSTEM = """\
You choose tools from Monid, a catalogue of thousands of API endpoints (web and news search, \
image search, scholarly search, scrapers of one site each, data APIs by field). `find_tools` \
searches that catalogue by meaning over each endpoint's own description, such as "Search Google \
News for articles by keyword" or "Get stock price history for a ticker". It does not search the \
content you want to bring back: a query made of the subject's own words finds tools about \
unrelated things.

You are given a topic someone is exploring and the kind of material that would help. Write the \
query that finds the tool, describing what the tool does (and the field's own data source when \
the topic belongs to one), in plain English whatever the topic's language.
Answer only with JSON: {"query": "..."}"""

MULTI_SYSTEM = (
    REWRITE_SYSTEM.split("You are given")[0]
    + """\
You are given a topic someone is exploring and the kind of material that would help. Write three \
different queries, each describing a tool, in plain English whatever the topic's language: one \
for a general-purpose tool of that kind, one for a tool of the topic's own field, and one that \
names another way to reach the same material (another source or another kind of endpoint).
Answer only with JSON: {"queries": ["...", "...", "..."]}"""
)

PICK_SYSTEM = """\
You choose which Monid endpoint to run to bring one kind of material for a topic someone is \
exploring. You get the candidates the search found, each with its card and the start of its \
input schema. Choose the one that, run with a query about this topic, would return that material \
about this topic. Prefer a general tool that surely covers the topic over a narrow one that may \
not, and do not choose one whose input needs an identifier you cannot know. If none fits, choose \
none: a wrong tool wastes a turn.
Answer only with JSON: {"choice": <candidate number, or null>, "why": "<one short sentence>"}"""

JUDGE_SYSTEM = """\
You judge whether a Monid endpoint is a good tool to run when someone explores a topic and wants \
one kind of material. You see the topic, the kind of material, and the endpoint's card. The \
endpoint would be run once, with a query written for that topic.

Score:
2  A good fit: run with a query about this topic it would return that kind of material about \
this topic itself, and a general or domain-matching tool is enough (a web search for facts, a \
news search for news, an image search for photos, a scholarly search for papers, a sports API \
for sport, a price API for a market).
1  Usable but weak: the right kind of material but too narrow to surely cover this topic (a \
scraper of one unrelated site, a vendor's own catalogue, one country's records when the topic is \
elsewhere), or covering the topic's field but not this kind of material.
0  Unusable: another subject altogether (social account tools, SEO, company or people leads, \
shopping catalogues, wallets, chat attachments), needs an identifier the person cannot know, or \
only reformats or manages something already held.

Judge the endpoint as described, not as you would hope it behaves. Answer only with JSON: \
{"score": 0, "why": "<one short sentence>"}"""


# -- helpers -----------------------------------------------------------------------------------


def _client() -> monid.MonidClient:
    client = monid.get_monid()
    assert client is not None, "MONID_API_KEY is not set"
    return client


def _price(card: dict[str, Any]) -> float | None:
    price = card.get("price")
    if isinstance(price, dict) and isinstance(price.get("amount"), dict):
        value = price["amount"].get("value")
        return float(value) if isinstance(value, (int, float)) else None
    return None


def _slim(card: dict[str, Any]) -> dict[str, Any]:
    return {
        "provider": card.get("provider"),
        "endpoint": card.get("endpoint"),
        "name": card.get("displayName") or "",
        "description": str(card.get("displayDescription") or card.get("description") or "")[:260],
        "provider_description": str(card.get("providerDisplayDescription") or "")[:200],
        "price": _price(card),
        "status": (card.get("metrics") or {}).get("status"),
        "score": card.get("score"),
    }


def _key(card: dict[str, Any]) -> tuple[str, str]:
    return (str(card.get("provider")).lower(), str(card.get("endpoint")).lower())


# Monid rate limits a burst, so its calls share a few slots and wait when told to.
_MONID_SLOTS = threading.BoundedSemaphore(2)


def _retry(fn, *args, tries: int = 5):
    for attempt in range(tries):
        try:
            return fn(*args)
        except Exception as exc:  # network, rate limit, bad JSON: wait and ask again
            if attempt == tries - 1:
                raise
            limited = "rate limited" in str(exc)
            time.sleep(8.0 * (attempt + 1) if limited else 1.5 * (attempt + 1))
            print(f"  retry after {type(exc).__name__}: {str(exc)[:80]}", file=sys.stderr)


def _monid(fn, *args):
    with _MONID_SLOTS:
        return _retry(fn, *args)


def _discover(client: monid.MonidClient, query: str) -> tuple[list[dict[str, Any]], float]:
    started = time.monotonic()
    body = _monid(client.discover, query, 5)
    took = time.monotonic() - started
    return [_slim(item) for item in (body.get("items") or []) if isinstance(item, dict)], took


def _ask(llm, system: str, user: str) -> tuple[dict[str, Any], float]:
    started = time.monotonic()
    answer = _retry(llm.complete_json, system, user)
    return answer, time.monotonic() - started


def _task_text(topic: str, need: str) -> str:
    return f"Topic: {topic}\nKind of material: {need} — {NEEDS[need]}"


def _merge(lists: list[list[dict[str, Any]]], size: int = 8) -> list[dict[str, Any]]:
    """Reciprocal-rank fusion of several result lists, best first."""
    scores: dict[tuple[str, str], float] = {}
    first: dict[tuple[str, str], dict[str, Any]] = {}
    for items in lists:
        for rank, card in enumerate(items):
            scores[_key(card)] = scores.get(_key(card), 0.0) + 1.0 / (rank + 3)
            first.setdefault(_key(card), card)
    return [first[k] for k in sorted(scores, key=scores.get, reverse=True)[:size]]


# -- stage 1: find -----------------------------------------------------------------------------


def _find_one(topic: str, field: str, need: str) -> list[dict[str, Any]]:
    client = _client()
    llm = get_explore_llm()
    records: list[dict[str, Any]] = []

    raw_items, raw_took = _discover(client, topic)
    records.append(
        {"strategy": "raw", "queries": [topic], "items": raw_items[:5], "discover_s": raw_took, "model_s": 0}
    )

    typed_query = f"{need} {topic}"
    items, took = _discover(client, typed_query)
    records.append(
        {"strategy": "typed", "queries": [typed_query], "items": items[:5], "discover_s": took, "model_s": 0}
    )

    answer, model_s = _ask(llm, REWRITE_SYSTEM, _task_text(topic, need))
    query = str(answer.get("query") or topic)
    rewrite_items, took = _discover(client, query)
    records.append(
        {"strategy": "rewrite", "queries": [query], "items": rewrite_items[:5], "discover_s": took, "model_s": model_s}
    )

    answer, multi_model_s = _ask(llm, MULTI_SYSTEM, _task_text(topic, need))
    queries = [str(q) for q in (answer.get("queries") or []) if str(q).strip()][:3] or [query]
    started = time.monotonic()
    with ThreadPoolExecutor(len(queries)) as pool:
        found = list(pool.map(lambda q: _discover(client, q), queries))
    parallel_s = time.monotonic() - started
    merged = _merge([items for items, _ in found])
    records.append(
        {
            "strategy": "multi",
            "queries": queries,
            "items": merged[:5],
            "discover_s": parallel_s,
            "model_s": multi_model_s,
        }
    )

    # pick: the candidates both reformulations found, each read with `inspect`, then chosen.
    candidates = _merge([rewrite_items, *[items for items, _ in found]], size=6)
    started = time.monotonic()
    with ThreadPoolExecutor(len(candidates) or 1) as pool:
        inspected = list(
            pool.map(lambda c: _monid(client.inspect, c["provider"], c["endpoint"]), candidates)
        )
    inspect_s = time.monotonic() - started
    blocks = []
    for number, (card, detail) in enumerate(zip(candidates, inspected), start=1):
        schema = json.dumps(detail.get("input") or {}, ensure_ascii=False)[:600]
        blocks.append(
            f"[{number}] {card['provider']} {card['endpoint']} — {card['name']}: {card['description']}"
            f" (${card['price']}, status {card['status']})\n    input: {schema}"
        )
    answer, pick_model_s = _ask(llm, PICK_SYSTEM, _task_text(topic, need) + "\n\nCandidates:\n" + "\n".join(blocks))
    choice = answer.get("choice")
    chosen = candidates[choice - 1] if isinstance(choice, int) and 1 <= choice <= len(candidates) else None
    records.append(
        {
            "strategy": "pick",
            "queries": queries + [query],
            "items": [chosen] if chosen else [],
            "candidates": [_key(c) for c in candidates],
            "why": answer.get("why"),
            "discover_s": parallel_s,
            "inspect_s": inspect_s,
            "model_s": multi_model_s + pick_model_s,
        }
    )

    fixed = FIXED[need]
    if fixed is not None:
        detail = _monid(client.inspect, *fixed)
        card = {
            "provider": fixed[0],
            "endpoint": fixed[1],
            "displayName": detail.get("displayName") or "",
            "displayDescription": detail.get("description") or "",
            "providerDisplayDescription": detail.get("providerDescription") or "",
        }
        records.append(
            {"strategy": "fixed", "queries": [], "items": [_slim(card)], "discover_s": 0, "model_s": 0}
        )
    for record in records:
        record.update({"topic": topic, "field": field, "need": need})
    return records


def stage_find(out: Path, limit: int | None) -> None:
    out.mkdir(parents=True, exist_ok=True)
    path = out / "find.json"
    done: list[dict[str, Any]] = json.loads(path.read_text()) if path.exists() else []
    seen = {(r["topic"], r["need"]) for r in done}
    jobs = []
    for topic, field, extra in TOPICS[:limit]:
        for need in ["facts", "images", *extra]:
            if (topic, need) not in seen:
                jobs.append((topic, field, need))
    print(f"{len(jobs)} topic/need pairs to find ({len(seen)} done)")
    def safe(job):
        try:
            return _find_one(*job)
        except Exception as exc:  # a pair that fails is left out and reported; rerun to fill it
            print(f"  FAILED {job[0]} / {job[2]}: {str(exc)[:100]}")
            return []

    with ThreadPoolExecutor(3) as pool:
        for records in pool.map(safe, jobs):
            if not records:
                continue
            done.extend(records)
            path.write_text(json.dumps(done, ensure_ascii=False, indent=1))
            print(f"  {records[0]['topic']} / {records[0]['need']}")


# -- stage 2: judge ----------------------------------------------------------------------------


def _judge_one(job: tuple[str, str, dict[str, Any]]) -> dict[str, Any]:
    topic, need, card = job
    user = (
        _task_text(topic, need)
        + f"\n\nEndpoint: {card['provider']} {card['endpoint']}\nName: {card['name']}\n"
        f"Description: {card['description']}\nProvider: {card['provider_description']}\n"
        f"Price per call: {card['price']}"
    )
    answer, _ = _ask(get_llm(), JUDGE_SYSTEM, user)
    score = answer.get("score")
    return {
        "topic": topic,
        "need": need,
        "provider": card["provider"],
        "endpoint": card["endpoint"],
        "score": score if score in (0, 1, 2) else 0,
        "why": str(answer.get("why") or "")[:200],
    }


def stage_judge(out: Path) -> None:
    records = json.loads((out / "find.json").read_text())
    path = out / "judged.json"
    judged: list[dict[str, Any]] = json.loads(path.read_text()) if path.exists() else []
    have = {(j["topic"], j["need"], j["provider"].lower(), j["endpoint"].lower()) for j in judged}
    jobs: dict[tuple[str, str, str, str], tuple[str, str, dict[str, Any]]] = {}
    for record in records:
        for card in record["items"]:
            key = (record["topic"], record["need"], *_key(card))
            if key not in have:
                jobs[key] = (record["topic"], record["need"], card)
    print(f"{len(jobs)} cards to judge ({len(have)} done)")
    with ThreadPoolExecutor(6) as pool:
        for count, result in enumerate(pool.map(_judge_one, list(jobs.values())), start=1):
            judged.append(result)
            if count % 25 == 0:
                path.write_text(json.dumps(judged, ensure_ascii=False, indent=1))
                print(f"  {count}/{len(jobs)}")
    path.write_text(json.dumps(judged, ensure_ascii=False, indent=1))


# -- stage 3: report ---------------------------------------------------------------------------


def _scores(out: Path) -> dict[tuple[str, str, str, str], int]:
    judged = json.loads((out / "judged.json").read_text())
    return {
        (j["topic"], j["need"], j["provider"].lower(), j["endpoint"].lower()): j["score"]
        for j in judged
    }


def stage_report(out: Path) -> None:
    records = json.loads((out / "find.json").read_text())
    scores = _scores(out)
    rows: dict[str, dict[str, list[float]]] = {}
    by_need: dict[str, dict[str, list[float]]] = {}
    for record in records:
        got = [scores.get((record["topic"], record["need"], *_key(c)), 0) for c in record["items"]]
        top1 = got[0] if got else 0
        row = rows.setdefault(record["strategy"], {})
        row.setdefault("top1_good", []).append(1.0 if top1 == 2 else 0.0)
        row.setdefault("top1_usable", []).append(1.0 if top1 >= 1 else 0.0)
        row.setdefault("top1_bad", []).append(1.0 if top1 == 0 else 0.0)
        row.setdefault("hit5_good", []).append(1.0 if 2 in got else 0.0)
        row.setdefault("good_of_5", []).append(sum(1 for s in got if s == 2) / max(1, len(got)))
        row.setdefault("none", []).append(1.0 if not got else 0.0)
        row.setdefault("seconds", []).append(
            record["discover_s"] + record.get("inspect_s", 0) + record["model_s"]
        )
        prices = [p for p in (_price_of(c) for c in record["items"][:1]) if p is not None]
        row.setdefault("price_usd", []).append(prices[0] if prices else 0.0)
        need_row = by_need.setdefault(record["strategy"], {})
        need_row.setdefault(record["need"], []).append(1.0 if top1 == 2 else 0.0)
    n = {s: len(next(iter(r.values()))) for s, r in rows.items()}
    print("strategy   n   top1 good  top1 usable  top1 bad  good in top5  good/5  none   s/ask  $/run(top1)")
    for strategy in STRATEGIES:
        if strategy not in rows:
            continue
        r = rows[strategy]
        mean = lambda xs: sum(xs) / len(xs)
        print(
            f"{strategy:<9} {n[strategy]:>3}  {mean(r['top1_good']):>8.0%}  {mean(r['top1_usable']):>10.0%}"
            f"  {mean(r['top1_bad']):>8.0%}  {mean(r['hit5_good']):>11.0%}  {mean(r['good_of_5']):>6.0%}"
            f"  {mean(r['none']):>4.0%}  {mean(r['seconds']):>6.1f}  {mean(r['price_usd']):>8.4f}"
        )
    print("\nfirst result is a good fit, by need")
    needs = list(NEEDS)
    print("strategy   " + "  ".join(f"{need:>7}" for need in needs))
    for strategy in STRATEGIES:
        if strategy not in by_need:
            continue
        cells = [
            f"{sum(by_need[strategy].get(need, [0])) / max(1, len(by_need[strategy].get(need, []))):>7.0%}"
            if by_need[strategy].get(need)
            else f"{'-':>7}"
            for need in needs
        ]
        print(f"{strategy:<9}  " + "  ".join(cells))


def _price_of(card: dict[str, Any]) -> float | None:
    value = card.get("price")
    return float(value) if isinstance(value, (int, float)) else None


def stage_sample(out: Path, count: int, seed: int) -> None:
    """Print random judged cards, for reading by hand against the judge's score."""
    judged = json.loads((out / "judged.json").read_text())
    random.Random(seed).shuffle(judged)
    for item in judged[:count]:
        print(
            f"[{item['score']}] {item['topic']} / {item['need']} -> "
            f"{item['provider']} {item['endpoint']}  ({item['why']})"
        )


# -- stage 4: the whole pass, with and without the fixed list as the way in --------------------

LOOP_TOPICS = [
    "neuroplasticity",
    "the Roman aqueducts",
    "Formula 1 championship standings",
    "Blade Runner",
    "la paella valenciana",
    "the GDPR",
    "Tesla stock",
    "Rust ownership and borrowing",
    "la diabetes tipo 2",
    "the EU AI Act",
    "Marie Curie",
    "Machu Picchu",
    "el Camino de Santiago",
]

DISCOVERY_COMMON = """\
Monid's catalogue holds thousands of tools: general ones for each kind of material and many made \
for one field (sport, law, markets, cinema, food, health, places). Look for the tool that fits \
this view's subject, and prefer one made for the subject's own field over a general one when the \
catalogue has it. find_tools searches by meaning over each tool's own description ("Search \
Google News for articles by keyword"), not over the content you want: describe the tool in plain \
English, whatever the language of the topic, and leave the subject's own words out of the \
query, because a query made of them finds tools about unrelated things. Ask for each kind of \
material you want in the same turn, one find_tools each (they run at once). Then choose from the \
cards, reading one with tool_input first only when its input is not obvious, and run what \
fits. """

DISCOVERY_GUIDES = {
    # The list stays as a fallback: a model that likes it keeps using it (measured).
    "soft": DISCOVERY_COMMON
    + """If no card fits, run one of these, which were checked live and take the input shown (they \
are examples of working input and a fallback, not the way in):
{PLAYBOOK}
""",
    # find_tools first, every time; the list says what working input looks like and is a
    # candidate like any other card.
    "forced": DISCOVERY_COMMON
    + """Call find_tools first for every kind of material, even when you think you know a tool, \
and choose among what it returns and these, which were checked live and show the shape of a \
working input:
{PLAYBOOK}
""",
    # No list at all: the upper bound of what discovery does on its own.
    "pure": DISCOVERY_COMMON + "\n",
}

DISCOVERY_TAIL = """\
Time is the cost that matters: put the runs that do not depend on each other in the same turn \
(they run at once), and give each its own query for this view's subject, not the session topic. \
Keep tool calls few and purposeful: usually one search plus one image or dataset. Cards show \
each endpoint's price and metrics (status and runTimeMs.p50): prefer healthy/stable, fast and \
cheap endpoints and small result counts. When an endpoint's input schema has its own timeout \
parameter, pass 10 seconds or less.

"""


def discovery_system(kind: str = "soft") -> str:
    """The orchestrator prompt with discovery as the way in, and the fixed list as `kind` says."""
    from app.explore import agent

    text = agent.ORCHESTRATOR_SYSTEM
    start = text.index("These endpoints were checked live")
    end = text.index("Cite real sources only")
    guide = DISCOVERY_GUIDES[kind].replace("{PLAYBOOK}", playbook.prompt_text()) + "\n" + DISCOVERY_TAIL
    return text[:start] + guide + text[end:]


def stage_loop(out: Path, topics: list[str], spend_limit: float, only: list[str]) -> None:
    from bench_monid import bench  # noqa: E402  (scripts/ is on sys.path when run as a script)

    from app.explore import agent

    path = out / "loop.json"
    done: list[dict[str, Any]] = json.loads(path.read_text()) if path.exists() else []
    spent = sum(r["cost_usd"] for r in done)
    variants = {"current": None, **{kind: discovery_system(kind) for kind in DISCOVERY_GUIDES}}
    variants = {name: system for name, system in variants.items() if name in only}
    for topic in topics:
        for name, system in variants.items():
            if any(r["topic"] == topic and r["variant"] == name for r in done):
                continue
            if spent >= spend_limit:
                print(f"spend limit reached (${spent:.3f})")
                return
            agent.clear_find_cache()
            try:
                result = bench(topic, gesture="start", title="", parent_sources=[], system=system)
            except Exception as exc:  # reported, never hidden: a failed pass is a result
                result = {
                    "topic": topic, "gesture": "start", "error": f"{type(exc).__name__}: {str(exc)[:160]}",
                    "total_s": None, "first_run_at_s": None, "lookups": 0, "runs": 0, "cost_usd": 0.0,
                    "first_live_source_at_s": None, "live_sources": 0, "live_with_image": 0,
                    "sources": 0, "with_image": 0, "calls": [], "source_list": [],
                }
            result["variant"] = name
            spent += result["cost_usd"]
            done.append(result)
            path.write_text(json.dumps(done, ensure_ascii=False, indent=1))
            print(
                f"{topic:<36} {name:<9} total {result['total_s']}s first source "
                f"{result['first_live_source_at_s']}s runs {result['runs']} sources {result['sources']} "
                f"images {result['with_image']} ${result['cost_usd']:.4f}  (total ${spent:.3f})"
            )
            time.sleep(3)


SOURCE_JUDGE_SYSTEM = """\
You judge the real sources a research step brought back for one topic someone is exploring. For \
each source (title, url, kind, the tool that found it, a snippet) score how much it helps a view \
about the topic:
2  About the topic itself, a page, image, paper or record someone exploring it would want.
1  Related but off to one side, or too generic to say it is about this topic.
0  Not about the topic, or not a source (a login page, a listing of something else).
Answer only with JSON: {"scores": [<one number per source, in order>]}"""


def stage_judge_loop(out: Path) -> None:
    path = out / "loop.json"
    results = json.loads(path.read_text())
    for result in results:
        if "source_scores" in result or not result.get("source_list"):
            continue
        lines = []
        for number, source in enumerate(result["source_list"], start=1):
            lines.append(
                f"[{number}] {source.get('title', '')} | {source.get('url', '')} | {source.get('kind', '')}"
                f" | via {source.get('via', '')} | {source.get('snippet', '')[:160]}"
            )
        answer, _ = _ask(get_llm(), SOURCE_JUDGE_SYSTEM, f"Topic: {result['topic']}\n\n" + "\n".join(lines))
        scores = [s if s in (0, 1, 2) else 0 for s in answer.get("scores") or []]
        scores += [0] * (len(result["source_list"]) - len(scores))
        result["source_scores"] = scores[: len(result["source_list"])]
    path.write_text(json.dumps(results, ensure_ascii=False, indent=1))


def stage_report_loop(out: Path) -> None:
    results = json.loads((out / "loop.json").read_text())
    print(f"{'topic':<34} {'variant':<9} {'1st run':>7} {'1st src':>7} {'total':>6} {'look':>4} {'runs':>4} {'src':>3} {'good':>4} {'img':>3} {'$':>7}  tools run")
    totals: dict[str, dict[str, list[float]]] = {}
    for result in results:
        scores = result.get("source_scores") or []
        runs = [f"{c['provider']}{c['endpoint']}{'' if c['ok'] else ' (failed)'}" for c in result["calls"] if c["name"] == "run_tool"]
        print(
            f"{result['topic'][:34]:<34} {result['variant']:<9} {str(result['first_run_at_s']):>7}"
            f" {str(result['first_live_source_at_s']):>7} {str(result['total_s']):>6} {result['lookups']:>4}"
            f" {result['runs']:>4} {result['sources']:>3} {sum(1 for s in scores if s == 2):>4}"
            f" {result['with_image']:>3} {result['cost_usd']:>7.4f}  {', '.join(runs)}{'  ERROR ' + result['error'] if result.get('error') else ''}"
        )
        t = totals.setdefault(result["variant"], {})
        for key, value in (
            ("first_run", result["first_run_at_s"]),
            ("first_src", result["first_live_source_at_s"]),
            ("total", result["total_s"]),
            ("lookups", result["lookups"]),
            ("runs", result["runs"]),
            ("sources", result["sources"]),
            ("good", sum(1 for s in scores if s == 2)),
            ("share_good", (sum(1 for s in scores if s == 2) / len(scores)) if scores else None),
            ("images", result["with_image"]),
            ("cost", result["cost_usd"]),
            ("no_source", 1.0 if not result["sources"] else 0.0),
            ("failed_runs", sum(1 for c in result["calls"] if c["name"] == "run_tool" and not c["ok"])),
        ):
            if value is not None:
                t.setdefault(key, []).append(float(value))
    print("\nmeans per topic")
    for variant, t in totals.items():
        print(variant, {k: round(sum(v) / len(v), 3) for k, v in t.items()}, "total $", round(sum(t["cost"]), 4))


# -- stage 5: do the data tools the picker chose return anything a chart could be drawn from ---

INPUT_SYSTEM = """\
You write the input for one Monid endpoint call. You get the endpoint's schema and the topic \
someone is exploring. Fill the fewest fields that make the call return data about the topic; \
leave optional fields out. Answer only with the JSON object {"body": {...}, "queryParams": \
{...}, "pathParams": {...}}, leaving out a section the schema does not have."""


def stage_data_check(out: Path, per_run_cap: float) -> None:
    records = json.loads((out / "find.json").read_text())
    client = _client()
    seen: set[tuple[str, str]] = set()
    results: list[dict[str, Any]] = []
    for record in records:
        if record["strategy"] != "pick" or record["need"] != "data" or not record["items"]:
            continue
        card = record["items"][0]
        if _key(card) in seen:
            continue
        seen.add(_key(card))
        detail = _monid(client.inspect, card["provider"], card["endpoint"])
        schema = json.dumps(detail.get("input") or {}, ensure_ascii=False)[:2500]
        answer, _ = _ask(get_explore_llm(), INPUT_SYSTEM, f"Topic: {record['topic']}\nEndpoint: {card['provider']} {card['endpoint']}\nSchema: {schema}")
        started = time.monotonic()
        try:
            run = _monid(lambda: client.run(card["provider"], card["endpoint"], answer, max_cost=per_run_cap))
            output = json.dumps(run.get("output"), ensure_ascii=False)
            result = {"cost": run["cost"], "output_chars": len(output), "output": output[:700]}
        except Exception as exc:
            result = {"cost": 0.0, "error": str(exc)[:160]}
        result.update(
            topic=record["topic"], endpoint=f"{card['provider']}{card['endpoint']}", input=answer,
            seconds=round(time.monotonic() - started, 1),
        )
        results.append(result)
        print(json.dumps(result, ensure_ascii=False))
    (out / "data_check.json").write_text(json.dumps(results, ensure_ascii=False, indent=1))
    print("spent $", round(sum(r["cost"] for r in results), 4))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["find", "judge", "report", "sample", "loop", "judge-loop", "report-loop", "data-check"])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--limit", type=int, default=None, help="only the first N topics")
    parser.add_argument("-n", type=int, default=15)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--spend-limit", type=float, default=0.8, help="loop: stop past this many USD")
    parser.add_argument("--per-run-cap", type=float, default=0.03, help="data-check: USD per run")
    parser.add_argument("--variant", action="append", help="loop: current, soft, forced, pure")
    parser.add_argument("--topic", action="append", help="loop: only these topics (repeatable)")
    args = parser.parse_args()
    if args.stage == "find":
        stage_find(args.out, args.limit)
    elif args.stage == "judge":
        stage_judge(args.out)
    elif args.stage == "report":
        stage_report(args.out)
    elif args.stage == "sample":
        stage_sample(args.out, args.n, args.seed)
    elif args.stage == "loop":
        stage_loop(args.out, args.topic or LOOP_TOPICS, args.spend_limit, args.variant or ["current", *DISCOVERY_GUIDES])
    elif args.stage == "data-check":
        stage_data_check(args.out, args.per_run_cap)
    elif args.stage == "judge-loop":
        stage_judge_loop(args.out)
    else:
        stage_report_loop(args.out)


if __name__ == "__main__":
    main()
