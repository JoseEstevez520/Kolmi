"""The tools Explore knows work, by what they give (a capability), with the input each one takes.

Explore thinks in capabilities: facts and pages, pictures, papers, numbers, what people say, a
checked claim, a generated picture, a spoken voice. Monid is the adapter that provides them today;
a class that deploys without it loses the capabilities, not the app, and the rest of Explore never
names a provider outside this file.

`find_tools` ranks by meaning over thousands of endpoints and often puts something unrelated
first (a backlink checker for "wikipedia summary"). Every entry here was run live against Monid
with exactly this input and returned usable output; the model gets the list in its prompt, so it
can run these at once and keeps `find_tools` for what the list does not cover.

There are two lists. `PLAYBOOK` is what the first research pass is offered, unchanged. `PIECES`
adds what only the generated-piece pass may use (voices of people, data, a verdict, an image, a
spoken voice): that pass is off unless `EXPLORE_GENERATED_PIECES` is on. Each entry has a known
output shape, written down in `tests/fixtures/playbook/<id>.json` with a real sample, so a piece
can be built from what comes back instead of guessing at it.

An entry's `input` is the composite `{body, queryParams, pathParams}` object `run_tool` takes.
Times are measured for one call (Monid scrapes some sources live); prices come from `inspect`.
`scripts/bench_playbook.py` runs every entry for real and refreshes the fixtures: re-run an entry
there before changing its input.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Entry:
    provider: str
    endpoint: str
    use: str
    input: dict[str, Any]
    seconds: int
    usd: float
    # What the rest of Explore calls it, what it gives, and the piece its output can fill.
    id: str = ""
    capability: str = ""
    feeds: str = ""


PLAYBOOK: tuple[Entry, ...] = (
    Entry(
        "exa",
        "/search",
        "recent web pages, articles and papers; add category 'research paper' or 'news' to narrow",
        {"body": {"query": "<what to find>", "type": "lite", "numResults": 5}},
        4,
        0.004,
        id="web_search",
        capability="web",
    ),
    Entry(
        "parallel",
        "/image-search",
        "real photos and diagrams, each with its source page",
        {"body": {"search_queries": ["<what to show>"], "mode": "fast"}},
        3,
        0.001,
        id="image_search",
        capability="images",
    ),
    Entry(
        "litescrape",
        "/wikipedia/article",
        "the full text of one article, to ground facts and figures (title must match the article)",
        {"queryParams": {"title": "<Article title>"}},
        7,
        0.00015,
        id="wikipedia_article",
        capability="reference",
    ),
    Entry(
        "litescrape",
        "/wikipedia/search",
        "find the right article title first when unsure",
        {"queryParams": {"q": "<what to find>", "limit": 5}},
        4,
        0.00015,
        id="wikipedia_search",
        capability="reference",
    ),
    Entry(
        "crawl4ai",
        "/arxiv/search",
        "preprints with authors and abstracts",
        {"body": {"query": "<what to find>", "limit": 5}},
        5,
        0.00013,
        id="arxiv",
        capability="papers",
    ),
    Entry(
        "litescrape",
        "/google/scholar",
        "papers with citation counts (slow)",
        {"queryParams": {"q": "<what to find>", "limit": 5}},
        11,
        0.00015,
        id="scholar",
        capability="papers",
    ),
    Entry(
        "litescrape",
        "/youtube/search",
        "videos that explain the topic",
        {"queryParams": {"q": "<what to find>", "type": "video"}},
        4,
        0.00015,
        id="youtube_search",
        capability="video",
    ),
    Entry(
        "litescrape",
        "/google/images",
        "openly licensed images when parallel has none",
        {"queryParams": {"q": "<what to show>", "num": 5, "license": "creative_commons"}},
        6,
        0.00015,
        id="google_images",
        capability="images",
    ),
    Entry(
        "litescrape",
        "/yahoo/finance-history",
        "a real price series for a market symbol: the one fit for a chart of numbers",
        {"queryParams": {"symbol": "AAPL", "interval": "1mo", "range": "5y"}},
        6,
        0.00015,
        id="price_history",
        capability="data",
        feeds="chart",
    ),

)


# What only the piece pass is offered. `feeds` names the piece the output can fill: a `chart` of
# numbers, `voices` (what people wrote, with a link to each), or the two halves of a `narration`
# (a picture and a spoken voice). An entry that feeds nothing is material to read and cite.
PIECES: tuple[Entry, ...] = (
    Entry(
        "exa",
        "/answer",
        "a direct answer to a factual question with the pages it came from",
        {"body": {"query": "<a factual question>", "model": "exa-fast"}},
        4,
        0.005,
        id="web_answer",
        capability="facts",
    ),
    Entry(
        "litescrape",
        "/google/news",
        "recent news articles with source and date",
        {"queryParams": {"q": "<what to find>", "hl": "en", "limit": 8}},
        11,
        0.00015,
        id="news",
        capability="news",
    ),
    Entry(
        "litescrape",
        "/google/patents",
        "patent filings with inventor, assignee and priority date",
        {"queryParams": {"q": "<what to find>", "sort": "newest"}},
        12,
        0.00015,
        id="patents",
        capability="papers",
    ),
    Entry(
        "anyapi",
        "/hackernews.search",
        "Hacker News stories by keyword, with points, comment counts and each story's id",
        {"body": {"query": "<what to find>"}},
        3,
        0.0015,
        id="hn_search",
        capability="voices",
        feeds="voices",
    ),
    Entry(
        "anyapi",
        "/hackernews.story_comments",
        "the comments on one Hacker News story (id from hn_search): what people said, with author and link",
        {"body": {"id": "<story id from hn_search>"}},
        16,
        0.0015,
        id="hn_comments",
        capability="voices",
        feeds="voices",
    ),
    Entry(
        "litescrape",
        "/hackernews/stories",
        "what is on Hacker News right now (feed top, new, best, ask or show)",
        {"queryParams": {"feed": "top", "limit": 10}},
        8,
        0.00015,
        id="hn_stories",
        capability="voices",
    ),
    Entry(
        "scrapecreators",
        "/reddit/search",
        "Reddit posts across all subreddits, with text, score and subreddit",
        {"queryParams": {"query": "<what to find>", "sort": "relevance", "timeframe": "year", "trim": True}},
        3,
        0.00188,
        id="reddit_search",
        capability="voices",
        feeds="voices",
    ),
    Entry(
        "scrapecreators",
        "/reddit/post-comments",
        "one Reddit post's comment thread (url from reddit_search): what people answered, with score and link",
        {"queryParams": {"url": "<post permalink from reddit_search>", "trim": True, "sort": "top"}},
        10,
        0.00188,
        id="reddit_comments",
        capability="voices",
        feeds="voices",
    ),
    Entry(
        "crawl4ai",
        "/youtube/comments",
        "the comments on one YouTube video (url from youtube_search), with likes",
        {"body": {"video": "<video url from youtube_search>", "limit": 12}},
        8,
        0.0001,
        id="youtube_comments",
        capability="voices",
        feeds="voices",
    ),
    Entry(
        "litescrape",
        "/stackoverflow/search",
        "Stack Overflow questions with score and answer counts, for programming topics",
        {"queryParams": {"q": "<what to find>", "sort": "votes", "limit": 5}},
        5,
        0.00015,
        id="stackoverflow",
        capability="voices",
    ),
    Entry(
        "litescrape",
        "/github/search",
        "GitHub repositories by keyword with stars, language and description",
        {"queryParams": {"q": "<what to find>", "sort": "stars", "order": "desc", "limit": 8}},
        7,
        0.00015,
        id="github_repos",
        capability="data",
        feeds="chart",
    ),
    Entry(
        "crawl4ai",
        "/github/repo",
        "one GitHub repository (owner/name): stars, forks, issues, license, latest releases",
        {"body": {"repo": "<owner/name>", "releases": 5}},
        4,
        0.00014,
        id="github_repo",
        capability="data",
    ),
    Entry(
        "censusdata.xyz",
        "/query",
        "US Census figures (income, population, age, housing) for a state, county, city or ZIP, asked in plain English",
        {"queryParams": {"q": "<question about US demographics>"}},
        12,
        0.01,
        id="census",
        capability="data",
        feeds="chart",
    ),
    Entry(
        "crawl4ai",
        "/open-meteo/forecast",
        "a daily weather forecast for a place: highs, lows, rain, wind",
        {"body": {"place": "<city>", "days": 7}},
        6,
        0.00095,
        id="weather",
        capability="data",
        feeds="chart",
    ),
    Entry(
        "everyinfra",
        "/google_trends/interest_over_time",
        "how interest in up to 5 search terms moved over time (0-100, relative)",
        {"body": {"keywords": ["<term>", "<term>"], "time_window": "five_years"}},
        12,
        0.0088,
        id="search_trends",
        capability="data",
        feeds="chart",
    ),
    Entry(
        "api.kadec0.xyz",
        "/v1/usgs-quakes",
        "recent earthquakes worldwide from USGS with magnitude, place, depth, time",
        {"queryParams": {"minmagnitude": "5", "limit": "10"}},
        6,
        0.01,
        id="earthquakes",
        capability="data",
        feeds="chart",
    ),
    Entry(
        "velabreakout",
        "/breakouts",
        "the fastest-growing AI models, apps, dev tools or software by measured growth "
        "(group one of ai_apps, ai_models, open_models, agent_tools, company_packages, web_technologies)",
        {"queryParams": {"group": "open_models", "window_days": 30, "limit": 8}},
        5,
        0.02,
        id="tech_growth",
        capability="data",
        feeds="chart",
    ),
    Entry(
        "parallel",
        "/decisions",
        "check one claim against the web: a probability that it is true and the pages it read",
        {
            "body": {
                "state": {"task": "Fact-check the statement against reliable sources."},
                "questions": {"q": {"type": "noul", "instructions": "<the statement to check>"}},
            }
        },
        5,
        0.001,
        id="verify",
        capability="checking",
    ),
    Entry(
        "alibaba",
        "/v1/image/wan2.7-image",
        "generate one illustration from a text prompt (a picture that did not exist; never a photo or a "
        "likeness of a real person; no text in it)",
        {"body": {"prompt": "<what to draw, in a sentence or two>", "n": 1}},
        20,
        0.03,
        id="illustration",
        capability="image_generation",
        feeds="narration",
    ),
    Entry(
        "fishaudio",
        "/text-to-speech/timestamps",
        "speak a text aloud (an MP3 link) with the start and end of every word, so the text can follow the voice",
        {"body": {"text": "<what to say, one short paragraph>"}},
        7,
        0.0011,
        id="voice_timed",
        capability="speech",
        feeds="narration",
    ),
)


def everything() -> tuple[Entry, ...]:
    """Both lists: what the piece pass may run."""
    return PLAYBOOK + PIECES


def known(provider: str, endpoint: str, *, pieces: bool = False) -> bool:
    """Whether an endpoint is on the list (comparison ignores case and a leading slash).

    With `pieces` the piece pass's list counts too."""
    return find(provider, endpoint, pieces=pieces) is not None


def find(provider: str, endpoint: str, *, pieces: bool = True) -> Entry | None:
    """The entry for an endpoint, or None."""
    wanted = (provider.strip().lower(), endpoint.strip().lstrip("/").lower())
    for entry in everything() if pieces else PLAYBOOK:
        if (entry.provider.lower(), entry.endpoint.lstrip("/").lower()) == wanted:
            return entry
    return None


def _line(entry: Entry) -> str:
    return (
        f"- {entry.provider} {entry.endpoint}: {entry.use}. "
        f"run_tool input {json.dumps(entry.input, ensure_ascii=False)} "
        f"(~{entry.seconds} s, ${entry.usd:g})"
    )


def prompt_text() -> str:
    """The first pass's list as the lines the orchestrator prompt carries."""
    return "\n".join(_line(entry) for entry in PLAYBOOK)


def pieces_text() -> str:
    """Everything the piece pass is offered, grouped by what it gives, one line per tool."""
    groups: dict[str, list[Entry]] = {}
    for entry in everything():
        groups.setdefault(entry.capability or "other", []).append(entry)
    blocks = []
    for capability, entries in groups.items():
        lines = [f"{capability}:"]
        for entry in entries:
            feeds = f" [fills a {entry.feeds} piece]" if entry.feeds else ""
            lines.append("  " + _line(entry)[2:] + feeds)
        blocks.append("\n".join(lines))
    return "\n".join(blocks)
