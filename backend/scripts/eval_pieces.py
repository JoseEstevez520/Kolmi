"""Run Explore's whole stream for each topic, with the real models and the real Monid, and keep what
the generated-piece pass chose, built, took and cost.

Each topic gets a fresh in-memory database (nothing is written to a real one) and the stream is
read to its end with `EXPLORE_GENERATED_PIECES` on. The script prints one line per topic and writes
`<out>/<slug>.json` with the timeline (when the view was done, when the piece arrived), the tools the
piece pass ran with their time and cost, the sources with their receipts and the final view source,
so a person can read what was built and judge it.

Run from backend/ with the usual `.env` (Monid and the Explore model keys):

    .venv/bin/python scripts/eval_pieces.py --out /tmp/eval "the Roman aqueducts" "Rust vs Go"
    .venv/bin/python scripts/eval_pieces.py --out /tmp/eval --budget 0.40 --topics-file topics.txt

Monid runs cost real money; `--budget` stops the whole evaluation when the spend passes it.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

os.environ.setdefault("SUPABASE_URL", "http://localhost")
os.environ.setdefault("SUPABASE_SERVICE_KEY", "test")
os.environ.setdefault("CLASS_CODE", "test")
os.environ["EXPLORE_GENERATED_PIECES"] = "true"

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from app.actions.explore import ExploreStreamParams, stream_explore  # noqa: E402
from app.explore import generated  # noqa: E402
from tests.test_chat_tools import _Client, _ctx  # noqa: E402

PIECE_KINDS = ("Chart(", "Voices(", "Narration(")


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40]


def run_topic(topic: str, out: Path) -> dict:
    client = _Client()
    # What the piece pass ran: wrap run_pass so its tools and the model's note are kept.
    seen: dict = {}
    original = generated.run_pass

    def spy(run, view, events=None):
        started = time.monotonic()
        piece = original(run, view, events)
        seen["pass_seconds"] = round(time.monotonic() - started, 1)
        seen["piece"] = None if piece is None else {
            "kind": piece.kind,
            "note": piece.note,
            "receipts": piece.receipts,
            "statement": piece.statement,
        }
        return piece

    generated.run_pass = spy
    # Also keep every run, built or not.
    from app.explore import agent

    runs: list = []
    original_tools = agent.MonidTools.__call__

    def traced(self, name, args):
        started = time.monotonic()
        out_text = original_tools(self, name, args)
        if name == "run_tool" and self.keep_runs:
            runs.append(
                {
                    "tool": f"{args.get('provider')} {args.get('endpoint')}",
                    "seconds": round(time.monotonic() - started, 1),
                    "reply": out_text[:160],
                }
            )
        return out_text

    agent.MonidTools.__call__ = traced
    t0 = time.monotonic()
    timeline: list = []
    view = None
    error = ""
    try:
        for chunk in stream_explore(_ctx(client), ExploreStreamParams(gesture="start", topic=topic)):
            if chunk.startswith(":"):
                continue
            event = json.loads(chunk[6:].strip())
            timeline.append((round(time.monotonic() - t0, 1), event["type"]))
            if event["type"] in ("done", "update", "visual") and event.get("view"):
                view = event["view"]
            if event["type"] == "error":
                error = event.get("message", "")
    finally:
        generated.run_pass = original
        agent.MonidTools.__call__ = original_tools
    session = (client.rows("explore_sessions") or [{}])[0]
    saved = (client.rows("explore_views") or [{}])[0]
    source = str(saved.get("source") or (view or {}).get("source") or "")
    result = {
        "topic": topic,
        "seconds": round(time.monotonic() - t0, 1),
        "done_at": next((at for at, kind in timeline if kind == "done"), None),
        "piece_at": next((at for at, kind in reversed(timeline) if kind == "update"), None),
        "cost_usd": round(float(session.get("cost_usd") or 0), 5),
        "pieces": [kind[:-1] for kind in PIECE_KINDS if kind in source],
        "piece_pass": seen,
        "runs_in_piece_pass": runs,
        "sources": [
            {k: item.get(k) for k in ("title", "url", "kind", "receipt")} for item in (saved.get("sources") or [])
        ],
        "title": saved.get("title"),
        "error": error,
        "source": source,
    }
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug(topic)}.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("topics", nargs="*")
    parser.add_argument("--topics-file", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--budget", type=float, default=0.40)
    args = parser.parse_args()
    topics = list(args.topics)
    if args.topics_file:
        topics += [line.strip() for line in args.topics_file.read_text(encoding="utf-8").splitlines() if line.strip()]
    spent = 0.0
    for topic in topics:
        if spent >= args.budget:
            print(f"stopped: ${spent:.3f} spent (budget {args.budget})")
            break
        result = run_topic(topic, args.out)
        spent += result["cost_usd"]
        tools = ", ".join(f"{r['tool']} {r['seconds']}s" for r in result["runs_in_piece_pass"]) or "-"
        print(
            f"{topic[:34]:34} view {result['done_at']}s piece {result['piece_at']}s "
            f"${result['cost_usd']:.4f} pieces={result['pieces'] or '-'} | {tools} {result['error']}",
            flush=True,
        )
    print(f"spent ${spent:.4f}")


if __name__ == "__main__":
    main()
