"""Try Monid's judgment endpoints as a fact-check for what an Explore writer says from memory.

A writer states numbers, dates and attributions with no source. Here eight such statements (four
true, four wrong in the way a model gets them wrong: a close year, a swapped work, an invented
figure) go through three kinds of endpoint, run for real, and the script prints the verdict, the
sources it gave, the time and the cost:

    parallel /decisions     one statement per call and all in one call: a probability that the
                            statement is true, from live web evidence, plus the pages it read.
    exa /answer             a question answered from live web search with citations.
    typesafe /systemone     a judgment of a statement with no evidence given (the model's memory).

Run from backend/ with the usual `.env`; each call costs a fraction of a cent:

    .venv/bin/python scripts/bench_verify.py --out /tmp/verify.json
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bench_discovery as bd  # noqa: E402  (sets the env defaults and the import path)

# (id, statement, is it true, the fact)
CLAIMS = [
    ("sagrada", "The construction of the Sagrada Família began in 1882.", True, "first stone 19 March 1882"),
    ("curie", "Marie Curie won the Nobel Prize in Physics in 1903 and the Nobel Prize in Chemistry in 1911.", True, ""),
    ("appia", "The Aqua Appia, the first Roman aqueduct, was built in 312 BC.", True, ""),
    ("constantinople", "Constantinople fell to the Ottomans on 29 May 1453.", True, ""),
    ("gdpr", "The GDPR came into force on 25 May 2016.", False, "in force 24 May 2016, applies from 25 May 2018"),
    ("machu", "Machu Picchu was rediscovered by Hiram Bingham in 1921.", False, "1911"),
    ("bladerunner", "Blade Runner's original 1982 theatrical release grossed more than $100 million worldwide.", False, "about $41 million"),
    ("descartes", "Descartes first wrote \"I think, therefore I am\" in his Meditations of 1641.", False, "Discourse on Method, 1637"),
]


def _run(client, provider: str, endpoint: str, body: dict, cap: float = 0.02) -> dict:
    started = time.monotonic()
    try:
        run = bd._monid(lambda: client.run(provider, endpoint, {"body": body}, max_cost=cap))
        return {"seconds": round(time.monotonic() - started, 1), "cost": run["cost"], "output": run["output"]}
    except Exception as exc:
        return {"seconds": round(time.monotonic() - started, 1), "cost": 0.0, "error": str(exc)[:200]}


def _parallel_solo(client, claim):
    body = {"state": {"task": "Fact-check the statement against reliable sources."}, "questions": {"q": {"type": "noul", "instructions": claim}}}
    result = _run(client, "parallel", "/decisions", body)
    out = result.get("output")
    if isinstance(out, dict):
        result["p_true"] = ((out.get("answers") or {}).get("q") or {}).get("noul")
        result["sources"] = [(c.get("title"), c.get("url")) for c in out.get("citations") or []][:5]
        result["output"] = None
    return result


def _exa(client, claim):
    result = _run(client, "exa", "/answer", {"query": f"Is this true? {claim} Answer yes or no, then the correct fact in one sentence.", "model": "exa-fast"})
    out = result.get("output")
    if isinstance(out, dict):
        result["answer"] = str(out.get("answer"))[:300]
        result["sources"] = [(c.get("title"), c.get("url")) for c in out.get("citations") or []][:5]
        result["output"] = None
    return result


def _typesafe(client, claim):
    body = {"model": "jev-latest", "state": {"statement": claim}, "questions": {"q": {"type": "noul", "instructions": "Is the statement true?"}}}
    result = _run(client, "typesafe", "/systemone", body)
    out = result.get("output")
    if isinstance(out, dict):
        result["p_true"] = ((out.get("answers") or {}).get("q") or {}).get("noul")
        result["output"] = None
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    client = bd._client()
    rows = []
    for key, claim, truth, fact in CLAIMS:
        with ThreadPoolExecutor(3) as pool:
            solo = pool.submit(_parallel_solo, client, claim)
            exa = pool.submit(_exa, client, claim)
            ts = pool.submit(_typesafe, client, claim)
            row = {"id": key, "claim": claim, "true": truth, "fact": fact,
                   "parallel": solo.result(), "exa": exa.result(), "typesafe": ts.result()}
        rows.append(row)
        print(json.dumps(row, ensure_ascii=False)[:1400], flush=True)
    # One call for all eight: the price and the time of a batch.
    questions = {key: {"type": "noul", "instructions": claim} for key, claim, _, _ in CLAIMS}
    batch = _run(client, "parallel", "/decisions", {"state": {"task": "Fact-check each statement against reliable sources."}, "questions": questions})
    out = batch.get("output")
    if isinstance(out, dict):
        batch["p_true"] = {k: v.get("noul") for k, v in (out.get("answers") or {}).items()}
        batch["citations"] = len(out.get("citations") or [])
        batch["output"] = None
    print("batch", json.dumps(batch, ensure_ascii=False))
    args.out.write_text(json.dumps({"rows": rows, "batch": batch}, ensure_ascii=False, indent=1))
    spent = sum(r[k].get("cost", 0) for r in rows for k in ("parallel", "exa", "typesafe")) + batch.get("cost", 0)
    print(f"spent ${spent:.4f}")


if __name__ == "__main__":
    main()
