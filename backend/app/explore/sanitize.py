"""Sanitizing Explore content before it reaches the screen.

Explore views are drawn with elastic-ui's Markdown renderer. Content in Text, Callout, captions,
card text, table cells and similar string arguments is sanitized here: HTML comments and tags are
stripped (their text is kept), and Markdown links/images are kept only when they point at http(s)
URLs, plus internal `concept:` links in Markdown with a valid slug. Links with other targets lose
the link and keep their text. Images not in `allowed_images` (including reference-style images and
images nested in a link's label) are stripped too.
"""

from __future__ import annotations

import re

_HTTP_URL = re.compile(r"^https?://", re.I)
_CONCEPT_LINK = re.compile(
    r"^(?:<concept:[a-z0-9-]{1,60}>|concept:[a-z0-9-]{1,60})"
    r"(?:\s+(?:\"[^\"]*\"|'[^']*'|\([^)]*\)))?$"
)
_HTML_COMMENT = re.compile(r"<!--.*?(?:-->|$)", re.S)
_HTML_TAG = re.compile(
    r"</?[A-Za-z][A-Za-z0-9-]*(?:\s[^>]*|/[^>]*)?>"
    r"|<![A-Za-z][^>]*(?:>|$)"
    r"|<\?[^>]*(?:>|$)"
    r"|</?[A-Za-z][A-Za-z0-9-]*(?:\s[^>]*)?$",
    re.S,
)


def is_http_url(value: object) -> bool:
    return bool(_HTTP_URL.match(str(value or "").strip()))


def strip_html(text: str) -> str:
    """Remove HTML comments and tags from a string, keeping the text around them.

    Runs to a fixed point so tag fragments split by a removed tag cannot reassemble into a new
    one, and matches unclosed tags at the end of the text too.
    """
    cleaned = text
    while True:
        previous = cleaned
        cleaned = _HTML_COMMENT.sub("", cleaned)
        cleaned = _HTML_TAG.sub("", cleaned)
        if cleaned == previous:
            return cleaned


def _closing_bracket(text: str, start: int) -> int | None:
    depth = 0
    index = start
    while index < len(text):
        char = text[index]
        if char == "\\":
            index += 2
            continue
        if char == "[":
            depth += 1
        elif char == "]":
            if depth == 0:
                return index
            depth -= 1
        index += 1
    return None


def _closing_paren(text: str, start: int) -> int | None:
    depth = 0
    quote: str | None = None
    index = start
    while index < len(text):
        char = text[index]
        if char == "\\":
            index += 2
            continue
        if quote is not None:
            if char == quote:
                quote = None
            index += 1
            continue
        if char in "\"'":
            quote = char
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return index
        index += 1
    return None


def _markdown_target(inner: str) -> str:
    text = inner.strip()
    if text.startswith("<"):
        end = text.find(">")
        if end != -1:
            return text[1:end].strip()
    return text.split(None, 1)[0] if text else ""


def _sanitize_links(text: str, allowed_images: set[str] | None) -> str:
    out: list[str] = []
    index = 0
    size = len(text)
    while index < size:
        image = text.startswith("![", index)
        if not image and text[index] != "[":
            out.append(text[index])
            index += 1
            continue
        label_start = index + (2 if image else 1)
        close = _closing_bracket(text, label_start)
        if close is None:
            out.append(text[index])
            index += 1
            continue
        label = text[label_start:close]
        # A label may itself hold an image or a link; sanitize it before keeping or dropping it.
        clean_label = _sanitize_links(label, allowed_images)
        after = close + 1
        if after < size and text[after] == "(":
            end = _closing_paren(text, after)
            if end is None:
                out.append(text[index])
                index += 1
                continue
            inner = text[after + 1 : end].strip()
            target = _markdown_target(inner)
            if image:
                allowed = is_http_url(target)
                if allowed and allowed_images is not None:
                    allowed = target in allowed_images
            else:
                allowed = is_http_url(target) or bool(_CONCEPT_LINK.match(inner))
            if allowed:
                marker = "![" if image else "["
                out.append(f"{marker}{clean_label}]" + text[after : end + 1])
            else:
                out.append(clean_label)
            index = end + 1
            continue
        if image:
            # Reference-style (`![alt][ref]`, `![alt][]` or shortcut `![alt]`) images are always
            # stripped to their alt text: their target lives in a reference definition and could
            # bypass the allowed image list.
            if after < size and text[after] == "[":
                ref_close = _closing_bracket(text, after + 1)
                if ref_close is not None:
                    out.append(clean_label)
                    index = ref_close + 1
                    continue
            out.append(clean_label)
            index = after
            continue
        # Keep a bracketed link/label with its sanitized label; an inline link target was handled
        # above. Reference-style links still render text (and validate http(s) targets) later.
        if after < size and text[after] == "[":
            ref_close = _closing_bracket(text, after + 1)
            if ref_close is not None:
                out.append(f"[{clean_label}]" + text[after : ref_close + 1])
                index = ref_close + 1
                continue
        out.append(f"[{clean_label}]")
        index = after
    return "".join(out)


def sanitize_markdown(text: str, *, allowed_images: set[str] | None = None) -> str:
    """Strip raw HTML and invalid Markdown link/image targets from Markdown text.

    Links may point at http(s) URLs or internal `concept:` slugs (`[a-z0-9-]{1,60}`);
    images stay http(s) only. `allowed_images`, when provided, is the exact set of image URLs
    the text may keep.
    """
    cleaned = strip_html(text)
    if "[" in cleaned:
        cleaned = _sanitize_links(cleaned, allowed_images)
    return cleaned
