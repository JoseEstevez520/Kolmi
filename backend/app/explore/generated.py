"""A piece built from what a tool returned, after the view is saved.

The model is given the saved view and the playbook (`playbook.py`), picks tools for the topic with
its own judgment, runs them, and writes one piece of OpenUI for what came back: a Chart of real
numbers, the Voices of real people, or an illustration with a Narration. Because every playbook
entry has a known output shape, the piece is built from the result instead of guessed at.

The model chooses; the server only checks that the piece is honest, the way `pieces.py` checks a
drawing before it reaches the screen:

- a Chart's every value is a number a tool returned;
- a Voices quote is, word for word, something a tool returned, with the link to that very item
  and the name of its author;
- a Narration's picture and voice are the ones the runs produced, and its text is the text that
  was spoken (the app writes the links and the word timings, never the model).

A piece that fails a check is dropped and the view stays as it is. The whole pass is off unless
`EXPLORE_GENERATED_PIECES` is on and Monid is configured: without them nothing here runs and no
message says anything is missing.
"""

from __future__ import annotations

import html
import json
import logging
import re
from dataclasses import dataclass, field
from typing import Any

from ..agents import openui
from ..config import get_settings
from . import agent, monid, playbook
from .agent import language_name

log = logging.getLogger(__name__)

# The pass is a few tool runs and one answer; it never loops on its own.
MAX_RUNS = 5
CALL_TIMEOUT = 50.0
VIEW_CONTEXT = 6000
MIN_QUOTE = 12
MAX_QUOTES = 6
MIN_QUOTES = 2
MAX_WORDS = 500
PIECE_KINDS = ("Chart", "Voices", "Narration")


def enabled() -> bool:
    return bool(get_settings().explore_generated_pieces and monid.enabled())


@dataclass
class Piece:
    """What the pass made: the statement to add and the sources that go with it."""

    kind: str
    statement: str
    after: str | None
    sources: list[dict[str, Any]]
    receipts: list[dict[str, Any]] = field(default_factory=list)
    note: str = ""


# -- the model's side ------------------------------------------------------------------------


def _signature(name: str) -> str:
    return openui._spec()["components"][name]["signature"]


def system_prompt() -> str:
    return f"""\
You add ONE generated piece to an Explore view that is already written and saved. Explore is a \
space to wander through a topic; the piece must give the person something real the text cannot: \
numbers drawn, people's own words, or a picture with a voice. You may run tools from the list you \
are given (run_tool; no others), choosing them for this topic and this view with your own \
judgment, and then you write the piece from what they returned. A run costs money and takes \
seconds: run what the piece needs, not more. Independent runs can be asked in the same turn.

The pieces (OpenUI Lang, one expression):
1. {_signature("Chart")}
   {_signature("ChartSeries")}
   For numbers on axes: a price history, a forecast, search interest over time, a ranking, a table \
of counts. Every y value must be a number a tool returned in its own numeric field, as returned \
(rounding is fine). Never count, sum, derive or estimate values yourself, and never read numbers \
out of a text to chart them: a timeline you wrote is not data. The title says what it shows and \
its conclusion; caption names the source and period.
2. {_signature("Voices")}
   {_signature("Said")}
   For what people actually said about the subject (a forum, a comment thread, a video). Copy \
each quote exactly as the tool returned it: same words, same order, never reworded, translated \
or merged (you may take a whole sentence or two out of a longer text). `who` is the author as \
given, `href` the link of that very comment or post as given, `where` e.g. "Reddit · r/piano" or \
"Hacker News". Two to six quotes that differ, that carry a view, not "thanks" or a joke.
3. {_signature("Narration")}
   An illustration generated for the topic plus a short spoken narration over it. Run the \
illustration tool and the timed voice tool (the same turn), then write \
Narration("<what the picture shows>", "@image", "@audio", "<the text you had spoken>"): write \
"@image" and "@audio" exactly; the app puts the real links and the word timings. Prompt the \
picture for a flat editorial illustration of something the view's sources actually say, no text \
or letters in it, no real person's likeness, no invented detail presented as fact (no made-up \
dates, labels or numbers drawn in it); narrate 2 to 4 sentences taken from the view's own \
facts, in the language of the view.

Pick the kind that adds the most to THIS view, or none if nothing real fits; do not repeat what \
the view already shows. Labels and captions are in the person's language; quotes stay as written.
Answer with one JSON object: {{"piece": "<one OpenUI expression, no statement name>" or null, \
"after": "<the name of the statement it should follow, or null for the end>", "note": "<one \
line: what you ran and why>"}}."""


def user_prompt(run: Any, view: dict[str, Any]) -> str:
    sources = "\n".join(
        f"- {item.get('title')} ({item.get('kind')}) {item.get('url')}"
        for item in (view.get("sources") or [])[:10]
        if isinstance(item, dict)
    )
    statements = ", ".join(
        name for name, _ in _statements(str(view.get("source") or "")) if name != "root"
    )
    return (
        f"Write in {language_name(run.language)}.\n"
        f"Topic: {run.session.get('topic') or run.topic}\n"
        f"View title: {view.get('title')}\n"
        f"View summary: {view.get('summary')}\n"
        f"The view as it is now (OpenUI Lang; its statements are: {statements}):\n"
        f"<view>\n{str(view.get('source') or '')[:VIEW_CONTEXT]}\n</view>\n"
        f"Sources it already has:\n{sources or '(none)'}\n\n"
        f"Tools you may run (run_tool with provider, endpoint and an input like the one shown; "
        f"replace each <...> with real values for this topic):\n{playbook.pieces_text()}"
    )


# -- running ---------------------------------------------------------------------------------


def run_pass(run: Any, view: dict[str, Any], events: Any = None) -> Piece | None:
    """Let the model pick tools and write a piece for the saved `view`, then check it.

    Returns the checked piece or None (nothing fitted, a check failed, a tool failed). Runs on a
    worker thread; `events` takes the tool statuses to show while it works."""
    client = monid.get_monid()
    if client is None:
        return None
    if hasattr(client, "be_patient"):
        client.be_patient()
    settings = get_settings()
    tools = agent.MonidTools(
        client,
        max_cost=float(settings.explore_max_cost_per_run),
        budget=float(settings.explore_session_budget),
        store=run.store,
        session_id=run.session["id"],
        statuses=[],
        events=events,
        call_timeout=CALL_TIMEOUT,
        max_lookups=0,
        max_runs=MAX_RUNS,
        cancel=run.cancel,
        emit_sources=False,
        receipts_on=True,
        keep_runs=True,
    )

    def runner(name: str, args: dict[str, Any]) -> str:
        if name != "run_tool":
            return "Only run_tool is available in this step."
        args = args if isinstance(args, dict) else {}
        if not playbook.known(str(args.get("provider") or ""), str(args.get("endpoint") or ""), pieces=True):
            return "That tool is not on the list for this step. Run one of the listed tools."
        return tools(name, args)

    try:
        llm = agent.get_explore_llm()
        answer = llm.complete_with_tools(
            system_prompt(), user_prompt(run, view), [agent.RUN_TOOL_TOOL], runner
        )
    finally:
        if hasattr(client, "close"):
            client.close()
    piece = build_piece(answer, tools.runs, view)
    if piece is None:
        log.info("explore generated piece: nothing built (%s)", (answer or {}).get("note"))
    return piece


# -- the checks ------------------------------------------------------------------------------


def _statements(source: str) -> list[tuple[str, Any]]:
    try:
        return openui.statements(source)
    except Exception:
        return []


_TAG = re.compile(r"<[^>]+>")
_SPACE = re.compile(r"\s+")


def plain(text: str) -> str:
    """Text as a person reads it: tags gone, entities decoded, whitespace collapsed."""
    text = _TAG.sub(" ", text.replace("<br>", " ").replace("</p>", " "))
    return _SPACE.sub(" ", html.unescape(text)).strip()


def _leaves(value: Any, chain: tuple[dict[str, Any], ...] = ()):
    """Every string in an output with the dicts around it, innermost last."""
    if isinstance(value, dict):
        for item in value.values():
            yield from _leaves(item, chain + (value,))
    elif isinstance(value, list):
        for item in value:
            yield from _leaves(item, chain)
    elif isinstance(value, str):
        yield value, chain


def _strings_of(item: dict[str, Any]) -> list[str]:
    """What one item says about itself: its strings, through nested dicts but not into lists
    (a comment's replies are other people's)."""
    found: list[str] = []
    for value in item.values():
        if isinstance(value, str):
            found.append(value)
        elif isinstance(value, dict):
            found.extend(_strings_of(value))
    return found


def _numbers(value: Any):
    """The numbers a tool returned as numbers. A figure that only appears inside a sentence is not
    one: a chart drawn from prose is a count the model made, not data a tool gave."""
    if isinstance(value, bool):
        return
    if isinstance(value, (int, float)):
        yield float(value)
    elif isinstance(value, dict):
        for item in value.values():
            yield from _numbers(item)
    elif isinstance(value, list):
        for item in value:
            yield from _numbers(item)


def _number_known(y: float, known: set[float]) -> bool:
    if y in known:
        return True
    for number in known:
        if abs(number - y) <= max(1e-9, abs(number) * 1e-3):
            return True
        for digits in range(0, 4):
            if round(number, digits) == y:
                return True
    return False


def _receipt_of(runs: list[dict[str, Any]]) -> dict[str, Any]:
    tools = " + ".join(f"{item['provider']} {item['endpoint']}" for item in runs)
    return agent.make_receipt(
        tools,
        sum(float(item.get("seconds") or 0) for item in runs),
        sum(float(item.get("cost") or 0) for item in runs),
    )


def _only_https(url: Any) -> str | None:
    return url if isinstance(url, str) and url.startswith("https://") else None


def _expression(piece: Any) -> Any | None:
    """The one component expression the model wrote, parsed, or None."""
    if not isinstance(piece, str) or not piece.strip():
        return None
    text = piece.strip()
    if re.match(r"^\w+\s*=\s", text):
        text = text.split("=", 1)[1].strip()
    parsed = _statements(f"p = {text}")
    if len(parsed) != 1:
        return None
    node = parsed[0][1]
    return node if isinstance(node, openui.Node) and node.name in PIECE_KINDS else None


def build_piece(answer: dict[str, Any] | None, runs: list[dict[str, Any]], view: dict[str, Any]) -> Piece | None:
    """Check the model's piece against what the runs returned, and complete it from them."""
    answer = answer if isinstance(answer, dict) else {}
    node = _expression(answer.get("piece"))
    if node is None or not runs:
        return None
    checked = {"Chart": _check_chart, "Voices": _check_voices, "Narration": _check_narration}[node.name]
    try:
        built = checked(node, runs)
    except Exception as exc:  # a malformed piece is a dropped piece, never an error
        log.info("explore generated %s did not check out: %s", node.name, exc)
        return None
    if built is None:
        return None
    node, sources, used = built
    statement = openui.dump([("gen", node)]).split(" = ", 1)[1]
    root = openui.statements(f"root = Page([gen])\ngen = {statement}")
    problems = openui.problems(openui.dump([(name, expr) for name, expr in root]))
    if problems:
        log.info("explore generated %s breaks the catalogue: %s", node.name, problems[:2])
        return None
    after = answer.get("after")
    names = {name for name, _ in _statements(str(view.get("source") or ""))}
    return Piece(
        kind=node.name,
        statement=statement,
        after=after if isinstance(after, str) and after in names and after != "root" else None,
        sources=sources,
        receipts=[agent.make_receipt(f"{r['provider']} {r['endpoint']}", r["seconds"], r["cost"]) for r in used],
        note=str(answer.get("note") or "")[:200],
    )


def _check_chart(node: Any, runs: list[dict[str, Any]]):
    args = list(node.args) + [None] * 6
    label, series = str(args[0] or ""), args[1]
    if not label.strip() or not isinstance(series, list) or not series:
        return None
    known: set[float] = set()
    for item in runs:
        known.update(_numbers(item["output"]))
    points = 0
    for entry in series:
        if not isinstance(entry, openui.Node) or entry.name != "ChartSeries" or len(entry.args) < 2:
            return None
        values = entry.args[1]
        if not isinstance(values, list) or len(values) < 3:
            return None
        for point in values:
            y = point.get("y") if isinstance(point, dict) else None
            if isinstance(y, bool) or not isinstance(y, (int, float)) or not _number_known(float(y), known):
                raise ValueError(f"the value {y!r} is not in what the tools returned")
            points += 1
    if points < 3:
        return None
    # The runs the numbers came from: those whose output holds the first values.
    used = [item for item in runs if item["provider"] != "alibaba"] or runs
    url = next((u for item in used for u, _ in _leaves(item["output"]) if _only_https(u) and "://" in u), None)
    provider = used[0]["provider"]
    source = {
        "title": label[:120],
        "url": url if url and len(url) < 400 else f"https://monid.ai/tools/{provider}",
        "kind": "data",
        "via": f"monid/{provider}/{used[0]['endpoint'].strip('/')}",
        "provider": provider,
        "receipt": _receipt_of(used),
    }
    return node, [source], used


def _check_voices(node: Any, runs: list[dict[str, Any]]):
    args = list(node.args) + [None] * 3
    label, said = str(args[0] or ""), args[1]
    if not label.strip() or not isinstance(said, list):
        return None
    kept: list[openui.Node] = []
    sources: list[dict[str, Any]] = []
    used: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in said:
        if not isinstance(item, openui.Node) or item.name != "Said":
            continue
        found = _find_quote(item, runs)
        if found is None or found["href"] in seen:
            continue
        seen.add(found["href"])
        entry = found["run"]
        if entry not in used:
            used.append(entry)
        kept.append(openui.Node("Said", found["args"]))
        sources.append(
            {
                "title": f"{found['who']} · {found['where']}"[:120] if found["where"] else found["who"][:120],
                "url": found["href"],
                "kind": "web",
                "via": f"monid/{entry['provider']}/{entry['endpoint'].strip('/')}",
                "provider": entry["provider"],
                "snippet": found["text"][:200],
                "receipt": agent.make_receipt(
                    f"{entry['provider']} {entry['endpoint']}", entry["seconds"], entry["cost"]
                ),
            }
        )
        if len(kept) >= MAX_QUOTES:
            break
    if len(kept) < MIN_QUOTES:
        return None
    caption = args[2] if isinstance(args[2], str) else None
    rebuilt = openui.Node("Voices", [label, kept] + ([caption] if caption else []))
    return rebuilt, sources, used


def _find_quote(item: Any, runs: list[dict[str, Any]]) -> dict[str, Any] | None:
    """The tool output a `Said` quotes, or None. The quote must be, word for word, text from one
    item of an output, the link one that item carries and the author one it names."""
    args = list(item.args) + [None] * 5
    text, who, href = args[0], args[1], args[2]
    if not all(isinstance(value, str) and value.strip() for value in (text, who, href)):
        return None
    quote = re.sub(r"(\.\.\.|…)$", "", _SPACE.sub(" ", plain(text))).strip()
    if len(quote) < MIN_QUOTE:
        return None
    wanted = quote.casefold()
    handle = who.strip().lstrip("@").removeprefix("u/").casefold()
    for entry in runs:
        for leaf, chain in _leaves(entry["output"]):
            if not chain:
                continue
            clean = plain(leaf)
            at = clean.casefold().find(wanted)
            if at < 0:
                continue
            item_dict = chain[-1]
            urls = {value.rstrip("/") for value in item_dict.values() if _only_https(value)}
            if href.strip().rstrip("/") not in urls:
                continue
            if handle not in " ".join(_strings_of(item_dict)).casefold():
                continue
            exact = clean[at : at + len(quote)]
            where = args[3] if isinstance(args[3], str) and args[3].strip() else ""
            score = args[4] if isinstance(args[4], (int, float)) and not isinstance(args[4], bool) else None
            if score is not None and not _number_known(float(score), set(_numbers(chain[-1]))):
                score = None
            node_args: list[Any] = [exact, who.strip(), href.strip()]
            if where or score is not None:
                node_args.append(where)
            if score is not None:
                node_args.append(score)
            return {"args": node_args, "text": exact, "who": who.strip(), "href": href.strip(), "where": where, "run": entry}
    return None


def _check_narration(node: Any, runs: list[dict[str, Any]]):
    args = list(node.args) + [None] * 6
    label = str(args[0] or "")
    if not label.strip():
        return None
    picture = next((item for item in runs if item["endpoint"].endswith("wan2.7-image")), None)
    voice = next((item for item in runs if "text-to-speech" in item["endpoint"]), None)
    if picture is None or voice is None:
        return None
    image = _only_https(_first(picture["output"], "image"))
    audio = _only_https(((voice["output"] or {}).get("audio") or {}).get("download_link"))
    spoken = str((voice["input"].get("body") or {}).get("text") or "").strip()
    if not image or not audio or not spoken:
        return None
    segments = (voice["output"] or {}).get("segments")
    words = []
    if isinstance(segments, list):
        for segment in segments[:MAX_WORDS]:
            if isinstance(segment, dict) and isinstance(segment.get("text"), str):
                words.append({"t": segment["text"], "s": float(segment.get("start") or 0), "e": float(segment.get("end") or 0)})
    used = [picture, voice]
    node_args: list[Any] = [label, image, audio, spoken]
    if words:
        node_args.append(words)
        node_args.append("AI-generated")
    else:
        node_args.extend([[], "AI-generated"])
    source = {
        "title": label[:120],
        "url": image,
        "kind": "image",
        "image": image,
        "via": f"monid/{picture['provider']}/{picture['endpoint'].strip('/')}",
        "provider": picture["provider"],
        "credit": "AI-generated",
        "receipt": _receipt_of(used),
    }
    return openui.Node("Narration", node_args), [source], used


def _first(value: Any, key: str) -> Any:
    if isinstance(value, dict):
        if isinstance(value.get(key), str):
            return value[key]
        for item in value.values():
            found = _first(item, key)
            if found:
                return found
    if isinstance(value, list):
        for item in value:
            found = _first(item, key)
            if found:
                return found
    return None


# -- putting it in the view ------------------------------------------------------------------


def place(source: str, piece: Piece) -> str | None:
    """`source` with the piece added as a new statement, after the one the model named or at the
    end of the page; None when the view cannot take it."""
    statements = _statements(source)
    if not statements:
        return None
    names = {name for name, _ in statements}
    name = f"gen_{piece.kind.lower()}"
    while name in names:
        name += "_2"
    parsed = _statements(f"{name} = {piece.statement}")
    if len(parsed) != 1:
        return None
    root_name = "root" if "root" in names else statements[0][0]
    root = dict(statements)[root_name]
    if not isinstance(root, openui.Node) or root.name != openui.ROOT or not root.args or not isinstance(root.args[0], list):
        return None
    blocks = root.args[0]
    at = len(blocks)
    if piece.after:
        for index, block in enumerate(blocks):
            if isinstance(block, openui.Ref) and block.name == piece.after:
                at = index + 1
                break
    blocks.insert(at, openui.Ref(name))
    placed = [(n, e) for n, e in statements] + [(name, parsed[0][1])]
    text = openui.dump(placed)
    return None if openui.problems(text) else text


def merge_sources(existing: list[dict[str, Any]] | None, added: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The view's sources with the piece's added, one line per link."""
    out = list(existing or [])
    seen = {str(item.get("url") or "") for item in out if isinstance(item, dict)}
    for item in added:
        if item["url"] not in seen:
            seen.add(item["url"])
            out.append(item)
    return out
