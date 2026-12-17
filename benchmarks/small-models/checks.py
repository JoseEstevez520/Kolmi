"""Code-checkable part of the rubric (see rubric.md). No model judgment here."""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from kolmi_prompts import load_prompt_modules

FENCE_RE = re.compile(r"```kolmi-ai[^\n]*\n(.*?)```", re.S)
FENCE_OPEN_RE = re.compile(r"```kolmi-ai")
ROOT_RE = re.compile(r"^(\s*root\s*=\s*)Answer\(", re.M)

MODE_LIMITS = {"note": 2500, "reader": 400, "reader_detail": 3500}
MARKERS = ("%%ask", "%%complete")

ABBREVIATIONS = re.compile(
    r"\b(e\.g|i\.e|etc|vs|Mr|Mrs|Ms|Dr|Sr|Sra|St|No|p\.\s*ej|n\.º)\.", re.I
)
DECIMAL = re.compile(r"\b\d+\.\d+\b")
SENTENCE_END = re.compile(r"[.!?]+(?=(?:\s|$|[\"'»”’)\]]))")
PREAMBLE = re.compile(
    r"^(sure|of course|certainly|here is|here's|below is|good question|claro|por supuesto|"
    r"aquí está|aquí tienes|buena pregunta)\b\s*[,:!.;—–-]*",
    re.I,
)
MD_LINE = re.compile(r"^\s{0,3}(#{1,6}\s|[-*+]\s|\d+[.)]\s|>)", re.M)
MD_LINK = re.compile(r"\[[^\]]+\]\([^)]+\)")


def _norm(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text.casefold())
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")


def _contains(text: str, needle: str) -> bool:
    return _norm(needle) in _norm(text)


def extract_pieces(answer: str) -> tuple[list[str], list[str]]:
    """(`kolmi-ai` programs, structural problems such as an unclosed fence)."""
    problems: list[str] = []
    opens = len(FENCE_OPEN_RE.findall(answer))
    pieces = [m.group(1).strip() for m in FENCE_RE.finditer(answer)]
    if opens != len(pieces):
        problems.append(
            f"kolmi-ai fence opened {opens} time(s) but only {len(pieces)} closed; a piece is unclosed."
        )
    return pieces, problems


def piece_problems(program: str) -> list[str]:
    """The product's `note_pieces.piece_problems`, using the product's own parser/catalogue."""
    openui = load_prompt_modules()["openui"]
    as_page = ROOT_RE.sub(r"\1Page(", program.strip(), count=1)
    return [p.replace("Page(", "Answer(") for p in openui.problems(as_page)]


def artifact_nodes(program: str) -> list[Any]:
    openui = load_prompt_modules()["openui"]
    try:
        statements = openui.statements(program)
    except Exception:
        return []
    found: list[Any] = []

    def walk(value: Any) -> None:
        if isinstance(value, openui.Node):
            if value.name == "Artifact":
                found.append(value)
            for arg in value.args:
                walk(arg)
        elif isinstance(value, list):
            for item in value:
                walk(item)
        elif isinstance(value, dict):
            for item in value.values():
                walk(item)

    for _, expression in statements:
        walk(expression)
    return found


def _artifact_problems(node: Any) -> list[str]:
    out: list[str] = []
    args = list(node.args)
    brief = args[1] if len(args) > 1 else None
    if not isinstance(brief, str) or not brief.strip():
        out.append("Artifact has no brief (second argument must be a non-empty string).")
    if len(args) > 3 and args[3] is not None:
        out.append("Artifact passes `piece`; the product requires a brief only, with `piece` left out.")
    return out


def sentence_count(text: str) -> int:
    protected = ABBREVIATIONS.sub(lambda m: m.group(0).replace(".", "§"), text.strip())
    protected = DECIMAL.sub(lambda m: m.group(0).replace(".", "§"), protected)
    marks = SENTENCE_END.findall(protected)
    if not marks:
        return 1 if protected.strip() else 0
    return len(marks)


def _check_shared(answer: str, case: dict[str, Any]) -> list[str]:
    failures: list[str] = []
    mode = case["mode"]
    limit = case.get("max_chars") or MODE_LIMITS[mode]
    if len(answer) > limit:
        failures.append(f"length {len(answer)} exceeds {limit} chars")

    pieces, fence_problems = extract_pieces(answer)
    failures.extend(fence_problems)
    all_artifacts: list[Any] = []
    for index, program in enumerate(pieces):
        problems = piece_problems(program)
        if problems:
            failures.append(f"piece {index + 1} invalid: {'; '.join(problems)}")
        all_artifacts.extend(artifact_nodes(program))
    for node in all_artifacts:
        failures.extend(_artifact_problems(node))

    for group in case.get("must_include_any", []):
        if not any(_contains(answer, needle) for needle in group):
            failures.append(f"missing any of {group}")
    for forbidden in case.get("must_not_include", []):
        if _contains(answer, forbidden):
            failures.append(f"contains forbidden text {forbidden!r}")

    if mode == "note":
        failures.extend(_check_note(answer, case, pieces, all_artifacts))
    elif mode == "reader":
        failures.extend(_check_glance(answer, case))
    elif mode == "reader_detail":
        failures.extend(_check_detail(answer, case, pieces))
    else:
        failures.append(f"unknown mode {mode!r}")
    return failures


def _check_note(
    answer: str, case: dict[str, Any], pieces: list[str], artifacts: list[Any]
) -> list[str]:
    failures: list[str] = []
    lines = answer.splitlines()
    non_empty = [(i, line) for i, line in enumerate(lines) if line.strip()]
    if not non_empty:
        return ["empty answer"]
    first_index, first_line = non_empty[0]
    expected = case.get("expected_tag")
    if expected and first_line.strip() != expected:
        failures.append(f"first non-empty line is {first_line.strip()!r}, expected {expected!r}")
    marker_lines = [line.strip() for line in lines if line.strip() in MARKERS]
    if len(marker_lines) > 1:
        failures.append(f"marker repeated {len(marker_lines)} times")
    rest = "\n".join(lines[first_index + 1 :])
    if "%%ask" in rest or "%%complete" in rest:
        failures.append("marker appears again in the body")
    body = [line for line in lines[first_index + 1 :] if line.strip()]
    if body and body[0].lstrip().startswith("```") and not body[0].lstrip().startswith("```kolmi-ai"):
        failures.append("answer body starts with a Markdown code fence")
    min_pieces = int(case.get("min_pieces", 0))
    if len(pieces) < min_pieces:
        failures.append(f"has {len(pieces)} piece(s), needs at least {min_pieces}")
    if case.get("require_artifact") and not artifacts:
        failures.append("asks for an Artifact piece but none is present")
    return failures


def _check_glance(answer: str, case: dict[str, Any]) -> list[str]:
    failures: list[str] = []
    stripped = answer.strip()
    if "`" in stripped:
        failures.append("glance contains backticks/code fence")
    if "**" in stripped or "__" in stripped:
        failures.append("glance contains Markdown bold")
    if "%%" in stripped:
        failures.append("glance contains a %% marker")
    if MD_LINE.search(stripped):
        failures.append("glance contains Markdown heading/list/quote")
    if MD_LINK.search(stripped):
        failures.append("glance contains a Markdown link")
    if PREAMBLE.match(stripped):
        failures.append("glance starts with a preamble/greeting")
    max_sentences = int(case.get("max_sentences", 2))
    sentences = sentence_count(stripped)
    if sentences > max_sentences:
        failures.append(f"glance has {sentences} sentences, max {max_sentences}")
    return failures


def _check_detail(answer: str, case: dict[str, Any], pieces: list[str]) -> list[str]:
    failures: list[str] = []
    if "%%ask" in answer or "%%complete" in answer:
        failures.append("reader_detail contains %%ask/%%complete")
    min_pieces = int(case.get("min_pieces", 1))
    if len(pieces) < min_pieces:
        failures.append(f"has {len(pieces)} piece(s), needs at least {min_pieces}")
    return failures


def check_case(case: dict[str, Any], row: dict[str, Any]) -> dict[str, Any]:
    """Run all code checks for one result row. Returns `{passed, failures, checks}`."""
    failures: list[str] = []
    checks: dict[str, bool] = {}

    request_ok = bool(row.get("ok")) and row.get("error") in (None, "")
    checks["request_ok"] = request_ok
    if not request_ok:
        failures.append(f"request failed: {row.get('error') or 'unknown error'}")

    finish = row.get("finish_reason")
    stop_ok = finish == "stop"
    checks["finish_stop"] = stop_ok
    if request_ok and not stop_ok:
        failures.append(f"finish_reason is {finish!r}, expected 'stop'")

    answer = (row.get("content") or "").strip()
    nonempty = bool(answer)
    checks["non_empty"] = nonempty
    if not nonempty:
        failures.append("empty answer")
        return {"passed": False, "failures": failures, "checks": checks}

    content_failures = _check_shared(answer, case)
    by_area = {
        "length_ok": not any(f.startswith("length ") for f in content_failures),
        "pieces_valid": not any(
            f.startswith(("piece ", "kolmi-ai fence")) for f in content_failures
        ),
        "artifact_ok": not any(f.startswith("Artifact ") for f in content_failures),
        "facts_ok": not any(
            f.startswith(("missing any of", "contains forbidden")) for f in content_failures
        ),
        "format_ok": not any(
            f.startswith(
                (
                    "first non-empty",
                    "marker ",
                    "answer body",
                    "has ",
                    "asks for an Artifact",
                    "glance ",
                    "reader_detail ",
                )
            )
            for f in content_failures
        ),
    }
    checks.update(by_area)
    failures.extend(content_failures)
    return {"passed": not failures, "failures": failures, "checks": checks}


if __name__ == "__main__":
    import json

    cases = json.loads((__import__("pathlib").Path(__file__).parent / "cases.json").read_text())[
        "cases"
    ]
    print("cases", len(cases), "sentence check", sentence_count("One. Two. e.g. three."))
    for case in cases:
        if case["id"] == "note-ask-git-amend":
            print(case["id"], check_case(case, {"ok": True, "finish_reason": "stop", "content": "%%ask\n## Amend\n`git commit --amend` replaces the last commit."}))
