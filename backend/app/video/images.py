"""Images for educational videos, sourced legally and chosen with context.

A photo, map, diagram or screenshot helps a student understand many subjects, but it has to be
real (never AI-generated for facts), freely licensed and credited. Sources, in order: images
attached to the course material (files rows with an image mime, in the `files` bucket), Wikimedia
Commons, then Openverse. Only free licences are kept (CC0, public domain, CC BY, CC BY-SA);
anything NC, ND or unknown is rejected. The model never writes a URL: it writes an identifier it
was given, chosen from candidates found here.

The download side checks the content type, the magic bytes (JPEG/PNG/WebP), the byte size and the
pixel size from the header alone, so a hostile or broken file never reaches the renderer.
"""

from __future__ import annotations

import html as _html
import json
import time
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx

log = logging.getLogger(__name__)

COMMONS_API = "https://commons.wikimedia.org/w/api.php"
OPENVERSE_API = "https://api.openverse.org/v1/images/"
# A generic client name, with no personal data, repo or person names.
USER_AGENT = "VideoToolkit/1.0 (educational video generator)"

# The raster formats the renderer can show and `download` will accept.
IMAGE_MIMES = ("image/jpeg", "image/png", "image/webp")
MIME_TO_EXT = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
EXT_TO_MIME = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}

MAX_BYTES = 8_000_000  # 8 MB: a slide or diagram, never a video or a raw photo dump
MAX_DIMENSION = 16_000  # a side, decoded from the header alone
MAX_PIXELS = 40_000_000  # ~40 MP; enough for any photo we would show, not a decompression bomb
COURSE_IMAGE_URL_SECONDS = 3600  # the vision pass reads it within the planning call

SEARCH_LIMIT = 8  # per query, per source
SEARCH_TRIES = 4  # the same, for a search
DOWNLOAD_TRIES = 5  # a 429 or 503 is retried, waiting as the server says
CANDIDATE_CAP = 20  # the most candidates handed to the vision pass and then the model
RATE_LIMIT_PAUSE = 0.1  # seconds between requests to the public APIs
DOWNLOAD_PAUSE = 1.0  # between downloads of images (Wikimedia answers a burst with 429)

_TAGS = re.compile(r"<[^>]+>")
_VERSION = re.compile(r"(\d\.\d(?:\.\d)?)")

# The openverse licence codes that are free; anything else is dropped before it is offered.
_OPENVERSE_LICENSES = {"cc0": "CC0", "pdm": "Public domain", "by": "CC BY", "by-sa": "CC BY-SA"}


@dataclass
class Candidate:
    """One image the model may choose. `id` is what the model writes: `file:<id>`,
    `commons:<title>` or `openverse:<uuid>`. `thumb_url` is what is read or downloaded."""

    id: str
    title: str
    description: str
    width: int
    height: int
    mime: str
    license: str
    author: str
    page_url: str
    thumb_url: str
    origin: str  # "course" | "commons" | "openverse" | "page" (a figure the page already draws)
    svg: str = ""  # only for origin "page": the drawing itself, ready to show


def _plain(value: Any) -> str:
    # Tags become spaces: two adjacent elements ("<a>Unknown artist</a><a>Unknown artist</a>") are not one word.
    return " ".join(_html.unescape(_TAGS.sub(" ", str(value or ""))).split())


_LEAD = re.compile(r"^(this )?(photo|image|file|picture|work)( was| is)?( taken| created| made| uploaded| by)*( by)?( wikimedia commons user| the user)?\s*:?\s*", re.I)
_BOILER = re.compile(r"\s*\.\s+(?=(feel free|please|own work|photo|image|this|licen|if you|do not|see|source)\b).*$", re.I)
_TWICE = re.compile(r"^(.{3,}?)\s*\1$")
# "Alvaro qc by the original work of ..." (and its misspellings): the name is what comes before.
_ORIGINAL = re.compile(r"\s+(by\s+)?the\s+orig\w*\s+(work|file|image|photo|upload)\b.*$|\s+(derivative|modified|edited|cropped)\b.*$", re.I)


def _author(value: Any, limit: int = 44) -> str:
    """The creator for the on-screen credit: plain text on one line, boilerplate dropped ("This photo
    was taken by ..."), a name repeated by two page elements said once, and cut at a word if it still
    runs long (Commons' Artist field is sometimes a whole paragraph)."""
    text = _plain(value)
    text = _LEAD.sub("", text).strip()
    text = _BOILER.sub("", text).strip()
    text = _ORIGINAL.sub("", text).strip(" ,;:-")
    # Commons' Artist field sometimes starts with the file's own name ("Chloroplast-new.jpg : User:Ollin").
    text = re.sub(r"^\S+\.(?:jpe?g|png|svg|webp|gif|tiff?)\s*:\s*", "", text, flags=re.I)
    text = re.sub(r"^User\s*:\s*", "", text, flags=re.I).strip()
    text = re.sub(r"\s*(\.{3}|…)+\s*$", "", text).strip()
    twice = _TWICE.match(text)
    if twice:
        text = twice.group(1).strip()
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0].rstrip(",;:.-– ")


def _meta_value(meta: dict[str, Any] | None, key: str) -> str:
    value = (meta or {}).get(key)
    if isinstance(value, dict):
        return str(value.get("value") or "")
    return str(value or "")


def normalize_license(value: str) -> str:
    """A free licence as a short name, or '' for anything NC/ND/unknown.

    The version is kept ("CC BY-SA 4.0") for the on-screen credit; the family is what the
    filter accepts. CC0 and public-domain marks are kept as-is.
    """
    text = _plain(value)
    if not text:
        return ""
    low = text.lower()
    for bad in (
        "-nc", "-nd", "noncommercial", "non-commercial", "noderivs", "no derivatives",
        "all rights reserved", "copyright",
    ):
        if bad in low:
            return ""
    version = ""
    match = _VERSION.search(text)
    if match:
        version = " " + match.group(1)
    if "cc0" in low or "public domain" in low or low.startswith("pd"):
        return "Public domain" if ("public domain" in low or low.startswith("pd")) else "CC0"
    if "by-sa" in low or "by sa" in low or "share alike" in low:
        return "CC BY-SA" + version
    if "cc" in low and "by" in low:
        return "CC BY" + version
    return ""


def _mime_from_url(url: str, fallback: str = "") -> str:
    lower = (url or "").lower().split("?")[0]
    for ext, mime in EXT_TO_MIME.items():
        if lower.endswith(ext):
            return mime
    return fallback


def http_client() -> httpx.Client:
    """One HTTP client for the image searches and downloads."""
    return httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=30, follow_redirects=True)


def search_commons(query: str, limit: int, client: httpx.Client | None = None) -> list[Candidate]:
    """Images for `query` on Wikimedia Commons, licence-filtered and JPEG/PNG/WebP only.

    Uses the MediaWiki API; the `thumburl` (a JPEG/PNG rendering up to 1600 px, which also turns
    SVG maps into PNG) is the download URL, while the original size is kept for the aspect ratio.
    """
    params = {
        "action": "query",
        "format": "json",
        "formatversion": "2",
        "generator": "search",
        "gsrsearch": query,
        "gsrnamespace": 6,
        "gsrlimit": limit,
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": 1280,  # a rendering the frame can use; Wikimedia asks for thumbnails, not originals
    }
    own = client is None
    client = client or http_client()
    try:
        try:
            # Wikimedia answers a burst of searches with 429: wait as it says (at most a few seconds) and try again.
            for attempt in range(SEARCH_TRIES):
                response = client.get(COMMONS_API, params=params)
                if response.status_code in (429, 503) and attempt + 1 < SEARCH_TRIES:
                    time.sleep(min(float(response.headers.get("retry-after") or 2 * (attempt + 1)), 8))
                    continue
                break
            response.raise_for_status()
            data = response.json()
        finally:
            if own:
                client.close()
    except Exception as exc:  # a failed search never breaks the plan
        log.warning("Commons search for %r failed: %s", query, exc)
        return []
    out: list[Candidate] = []
    for page in (data.get("query") or {}).get("pages") or []:
        info = (page.get("imageinfo") or [None])[0]
        if not info:
            continue
        mime = str(info.get("mime") or "").lower()
        if mime not in IMAGE_MIMES and mime != "image/svg+xml":
            continue
        license_name = normalize_license(
            _meta_value(info.get("extmetadata"), "LicenseShortName")
            or _meta_value(info.get("extmetadata"), "UsageTerms")
        )
        if not license_name:
            continue
        thumb = info.get("thumburl") or info.get("url")
        if not thumb:
            continue
        width, height = int(info.get("width") or 0), int(info.get("height") or 0)
        if width <= 0 or height <= 0:
            continue
        title = str(page.get("title") or "")
        file_title = title[5:] if title.startswith("File:") else title
        out.append(
            Candidate(
                id=f"commons:{file_title}",
                title=file_title,
                description=_plain(_meta_value(info.get("extmetadata"), "ImageDescription")),
                width=width,
                height=height,
                mime=_mime_from_url(thumb, mime if mime in IMAGE_MIMES else "image/png"),
                license=license_name,
                author=_author(_meta_value(info.get("extmetadata"), "Artist")),
                page_url=str(info.get("descriptionurl") or ""),
                thumb_url=str(thumb),
                origin="commons",
            )
        )
    return out


def _openverse_license(license_code: Any, version: Any) -> str:
    name = _OPENVERSE_LICENSES.get(str(license_code or "").lower())
    if not name:
        return ""
    return f"{name} {version}" if version else name


def search_openverse(query: str, limit: int, client: httpx.Client | None = None) -> list[Candidate]:
    """Images for `query` on Openverse, filtered to the free licence codes at the source."""
    params = {
        "q": query,
        "page_size": limit,
        "license": "cc0,pdm,by,by-sa",
        "fields": "id,title,url,creator,license,license_version,foreign_landing_url,width,height",
    }
    own = client is None
    client = client or http_client()
    try:
        try:
            response = client.get(OPENVERSE_API, params=params)
            response.raise_for_status()
            data = response.json()
        finally:
            if own:
                client.close()
    except Exception as exc:
        log.warning("Openverse search for %r failed: %s", query, exc)
        return []
    out: list[Candidate] = []
    for row in data.get("results") or []:
        license_name = _openverse_license(row.get("license"), row.get("license_version"))
        if not license_name:
            continue
        url = str(row.get("url") or "")
        mime = _mime_from_url(url)
        if mime not in IMAGE_MIMES:
            continue
        width, height = int(row.get("width") or 0), int(row.get("height") or 0)
        if width <= 0 or height <= 0:
            continue
        out.append(
            Candidate(
                id=f"openverse:{row['id']}",
                title=str(row.get("title") or ""),
                description="",
                width=width,
                height=height,
                mime=mime,
                license=license_name,
                author=_author(row.get("creator")),
                page_url=str(row.get("foreign_landing_url") or ""),
                thumb_url=url,
                origin="openverse",
            )
        )
    return out


def descendant_ids(client: Any, node_id: int) -> list[int]:
    """`node_id` and every node below it, so course images on its pages are found too."""
    try:
        rows = client.table("nodes").select("id, parent_id").execute().data
    except Exception as exc:
        log.warning("could not read the node tree: %s", exc)
        return [node_id]
    kids: dict[int | None, list[int]] = {}
    for row in rows:
        kids.setdefault(row.get("parent_id"), []).append(row["id"])
    out: list[int] = []
    stack = [node_id]
    while stack:
        current = stack.pop()
        out.append(current)
        stack.extend(kids.get(current, []))
    return out


def _mime_for_file(name: str, mime: str) -> str:
    mime = (mime or "").split(";")[0].strip().lower()
    if mime.startswith("image/"):
        return mime if mime in IMAGE_MIMES else ""
    return _mime_from_url(name)


def course_images(client: Any, node_ids: list[int]) -> list[Candidate]:
    """The course's own image files under the given nodes, each with a signed URL for reading.

    The uploader's name is deliberately not shown: the credit is "course material". The file's
    dimensions are read from its header (the `files` table stores no size), and `page_url` holds
    the object key so the worker can read the file again later.
    """
    if not node_ids:
        return []
    try:
        rows = (
            client.table("files")
            .select("id, name, size, mime, path")
            .in_("node_id", list(node_ids))
            .order("id")
            .execute()
            .data
        )
    except Exception as exc:
        log.warning("could not read the course's files: %s", exc)
        return []
    storage = client.storage.from_("files")
    out: list[Candidate] = []
    for row in rows:
        if _mime_for_file(str(row.get("name") or ""), str(row.get("mime") or "")) not in IMAGE_MIMES:
            continue
        path = str(row.get("path") or "")
        if not path:
            continue
        try:
            data = storage.download(path)
        except Exception as exc:
            log.warning("could not read the course image %s: %s", path, exc)
            continue
        sniffed = sniff(data)
        if sniffed is None:
            continue
        mime, (width, height) = sniffed
        signed = None
        try:
            signed = storage.create_signed_url(path, COURSE_IMAGE_URL_SECONDS)
        except Exception as exc:
            log.warning("could not sign the course image %s: %s", path, exc)
        url = (signed or {}).get("signedURL") or (signed or {}).get("signedUrl") or ""
        out.append(
            Candidate(
                id=f"file:{row['id']}",
                title=str(row.get("name") or ""),
                description="",
                width=width,
                height=height,
                mime=mime,
                license="course material",
                author="course material",
                page_url=path,
                thumb_url=url,
                origin="course",
            )
        )
    return out


# --- downloading -------------------------------------------------------------------------


def _jpeg_dimensions(data: bytes) -> tuple[int, int] | None:
    i, n = 2, len(data)
    while i + 9 < n:
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
            return (int.from_bytes(data[i + 7 : i + 9], "big"), int.from_bytes(data[i + 5 : i + 7], "big"))
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:  # standalone markers
            i += 2
            continue
        segment = int.from_bytes(data[i + 2 : i + 4], "big")
        i += 2 + segment
    return None


def _webp_dimensions(data: bytes) -> tuple[int, int] | None:
    chunk = data[12:16]
    if chunk == b"VP8X":  # extended: 24-bit width-1 and height-1
        return (1 + int.from_bytes(data[24:27], "little"), 1 + int.from_bytes(data[27:30], "little"))
    if chunk == b"VP8L":  # lossless: a signature byte then a 28-bit size
        if data[20] != 0x2F:
            return None
        bits = int.from_bytes(data[21:25], "little")
        return ((bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1)
    if chunk == b"VP8 ":  # lossy: a frame tag then a 14-bit size
        if data[23:26] != b"\x9d\x01\x2a":  # after the 3-byte frame tag
            return None
        return (int.from_bytes(data[26:28], "little") & 0x3FFF, int.from_bytes(data[28:30], "little") & 0x3FFF)
    return None


def sniff(data: bytes) -> tuple[str, tuple[int, int]] | None:
    """The (mime, (width, height)) of a JPEG/PNG/WebP from its header, or None."""
    if data.startswith(b"\xff\xd8"):
        dims = _jpeg_dimensions(data)
        return ("image/jpeg", dims) if dims else None
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        if len(data) < 24:
            return None
        width = int.from_bytes(data[16:20], "big")
        height = int.from_bytes(data[20:24], "big")
        return ("image/png", (width, height)) if width > 0 and height > 0 else None
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        dims = _webp_dimensions(data)
        return ("image/webp", dims) if dims else None
    return None


def validate_image(data: bytes, max_bytes: int = MAX_BYTES) -> tuple[str, tuple[int, int]]:
    """The (mime, (width, height)) of a valid image, raising ValueError otherwise."""
    if not data:
        raise ValueError("the image is empty")
    if len(data) > max_bytes:
        raise ValueError(f"the image is {len(data)} bytes; at most {max_bytes}")
    sniffed = sniff(data)
    if sniffed is None:
        raise ValueError("the file is not a JPEG, PNG or WebP image")
    mime, (width, height) = sniffed
    if width <= 0 or height <= 0:
        raise ValueError("the image has no readable size")
    if width > MAX_DIMENSION or height > MAX_DIMENSION or width * height > MAX_PIXELS:
        raise ValueError(f"the image is {width}x{height} pixels; it is too large")
    return mime, (width, height)


def download(candidate_or_url: Candidate | str, dest_dir: Path, http: httpx.Client | None = None, max_bytes: int = MAX_BYTES) -> tuple[Path, int, int]:
    """Fetch the image into `dest_dir`, checking the content type, size, magic bytes and pixels.

    Returns (path, width, height); the path's extension matches the real format, not the URL's.
    """
    url = candidate_or_url if isinstance(candidate_or_url, str) else (candidate_or_url.thumb_url or "")
    if not url:
        raise ValueError("the image has no download URL")
    own = http is None
    http = http or http_client()
    try:
        # Wikimedia answers 429 when images are fetched in a burst; it says how long to wait.
        for attempt in range(DOWNLOAD_TRIES):
            with http.stream("GET", url) as response:
                if response.status_code in (429, 503) and attempt + 1 < DOWNLOAD_TRIES:
                    wait = response.headers.get("retry-after", "")
                    time.sleep(min(float(wait) if wait.isdigit() else 3 * 2**attempt, 30))
                    continue
                response.raise_for_status()
                content_type = (response.headers.get("content-type") or "").split(";")[0].strip().lower()
                if content_type and not content_type.startswith("image/"):
                    raise ValueError(f"{url} is not an image (content type {content_type!r})")
                data = response.read()
                break
    finally:
        if own:
            http.close()
    mime, (width, height) = validate_image(data, max_bytes)
    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    path = dest_dir / f"{uuid4().hex}{MIME_TO_EXT[mime]}"
    path.write_bytes(data)
    return path, width, height


def credit(meta: dict[str, Any]) -> str:
    """The on-screen credit line for an image's stored metadata."""
    origin = meta.get("origin") or ""
    author = _author(meta.get("author"))
    license_name = str(meta.get("license") or "").strip()
    if origin == "course":
        return "From the course material"
    if origin == "page":
        return ""  # the course's own drawing: nothing to credit
    source = {"commons": "Wikimedia Commons", "openverse": "Openverse"}.get(origin, "")
    parts = [p for p in (author, license_name, source) if p]
    return "Image: " + ", ".join(parts) if parts else ""


def judge_image(topic: str, candidate: Candidate, language: str = "") -> dict[str, Any]:
    """Ask the configured vision model whether the image is accurate and useful for `topic`.

    Returns {ok, note}. Without a vision model (or when it fails) the image is kept and the note
    says so: a legally sourced, on-topic image is better than none, and an image never fails the
    plan.
    """
    from ..config import get_settings

    settings = get_settings()
    if not settings.vision_model:
        return {"ok": True, "note": "no vision model configured; kept by licence and title"}
    try:
        from openai import OpenAI

        client = OpenAI(
            api_key=settings.vision_api_key or settings.llm_api_key,
            base_url=settings.vision_base_url or settings.llm_base_url,
            timeout=60,
            max_retries=1,
        )
        # The model's provider often cannot fetch a Commons URL itself (400), so the bytes go inline.
        import base64
        import tempfile

        with tempfile.TemporaryDirectory(prefix="kolmi-judge-") as tmp:
            path, _w, _h = download(candidate, Path(tmp))
            data_url = f"data:{EXT_TO_MIME[path.suffix]};base64,{base64.b64encode(path.read_bytes()).decode()}"
        response = client.chat.completions.create(
            model=settings.vision_model,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": (
                    "You decide whether an image is accurate and useful for a short lesson video. "
                    "Answer JSON: {\"ok\": true, \"note\": \"one short sentence\", \"text_language\": \"xx\"}, "
                    "where text_language is the two-letter code of the language of the words written IN the image "
                    "(labels, captions) or \"none\" when it has no words. The picture will fill most of the screen "
                    "for a learner on a phone, so reject it when it is wrong, misleading or irrelevant, and also "
                    "when it is dark, murky, blurry, an abstract close-up or microscopy a beginner cannot read "
                    "at a glance, tiny or cluttered, or when its subject is not obvious without a caption. "
                    "A clear, well-lit picture of the real subject is useful; when in doubt, reject: "
                    "a lesson without a photo is better than one with a confusing photo."
                )},
                {"role": "user", "content": [
                    {"type": "text", "text": (
                        f"Topic: {topic}\nImage: {candidate.title}\n{candidate.description}\n"
                        "Is this image accurate and useful for the topic?"
                    )},
                    {"type": "image_url", "image_url": {"url": data_url}},
                ]},
            ],
            max_tokens=1000,
        )
        content = response.choices[0].message.content or "{}"
        value = json.loads(content)
        ok = bool(value.get("ok"))
        note = str(value.get("note") or "")
        text_language = str(value.get("text_language") or "none").strip().lower()[:4]
        # A video in Spanish should not show a diagram labelled in English: the words on the image
        # cannot be changed, so it is left out (a photo without words is fine in any language).
        if ok and language and text_language not in ("none", "", language, "n/a", "un"):
            ok, note = False, f"its labels are in {text_language}, the video is in {language}"
        return {"ok": ok, "note": note}
    except Exception:
        log.warning("vision check failed for %s", candidate.id, exc_info=True)
        return {"ok": True, "note": "vision check failed; kept by licence and title"}
